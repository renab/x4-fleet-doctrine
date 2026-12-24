"""Install a fresh disabled preview. Never replace an existing extension."""
from pathlib import Path
import argparse
import hashlib
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
NAME='fleet_doctrine'
IDENT='josh_fleet_doctrine'

def inspect_package(root=ROOT):
    source=root/NAME
    manifest=ET.parse(source/'content.xml').getroot()
    version=manifest.get('version','')
    if (manifest.get('id')!=IDENT or manifest.get('enabled') not in ('0','false')
            or len(version)!=3 or not version.isdecimal()):
        raise ValueError('Unexpected preview manifest')
    archive=root/f'Fleet-Doctrine-{version[0]}.{version[1:]}.zip'
    files={p.relative_to(root).as_posix():p.read_bytes() for p in source.rglob('*') if p.is_file()}
    with ZipFile(archive) as z:
        entries=[item for item in z.infolist() if not item.is_dir()]
        if len(entries)!=42 or sorted(item.filename for item in entries)!=sorted(files):
            raise ValueError('Unexpected file list')
        for item in entries:
            if z.read(item)!=files[item.filename]:
                raise ValueError('Source and archive differ at '+item.filename)
    return files,hashlib.sha256(archive.read_bytes()).hexdigest()

def preflight(directory,extra=()):
    directory=directory.resolve(strict=True)
    if directory.name.lower()!='extensions' or not directory.is_dir():
        raise ValueError('Choose an existing extensions directory')
    target=directory/NAME
    for parent in (directory,*extra):
        for folder in parent.iterdir():
            if folder.name.casefold()==NAME:
                raise FileExistsError('Existing folder reserved: '+str(folder))
            meta=folder/'content.xml'
            if not meta.is_file():continue
            node=ET.parse(meta).getroot()
            if node.get('id','').strip().casefold()==IDENT:
                raise FileExistsError('Existing extension ID: '+str(meta))
    return target

def install(directory,extra=(),write=False,root=ROOT):
    files,digest=inspect_package(root)
    target=preflight(directory,extra)
    if write:
        # A sibling staging directory is outside the extension scan and on
        # the same volume. Windows rename fails if the target already exists.
        with tempfile.TemporaryDirectory(dir=target.parent.parent,prefix='jfd-stage-') as tmp:
            for rel,data in files.items():
                dest=Path(tmp)/rel
                dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('xb') as stream:stream.write(data)
                if dest.read_bytes()!=data:raise OSError('Staged file mismatch')
            preflight(target.parent,extra)
            (Path(tmp)/NAME).rename(target)
    return target,digest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('extensions',type=Path)
    p.add_argument('--also-check',type=Path,action='append',default=[])
    p.add_argument('--install',action='store_true')
    args=p.parse_args()
    target,digest=install(args.extensions,args.also_check,args.install)
    print('Installed disabled preview' if args.install else 'Checked only',target,digest)

