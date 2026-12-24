"""Exercise fresh installs and refusal paths outside the running game."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from install_preview import install,inspect_package,NAME,IDENT

class Preview(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ext=Path(tmp.name)/'extensions'
        self.ext.mkdir()

    def test_install(self):
        dest,digest=install(self.ext)
        self.assertFalse(dest.exists())
        self.assertEqual(install(self.ext,write=True),(dest,digest))
        self.assertEqual({p.relative_to(self.ext).as_posix():p.read_bytes()
                          for p in dest.rglob('*') if p.is_file()},inspect_package()[0])
        with self.assertRaises(FileExistsError):install(self.ext,write=True)

    def test_reserved(self):
        (self.ext/NAME).mkdir()
        note=self.ext/NAME/'other.txt'
        note.write_text('unchanged')
        with self.assertRaises(FileExistsError):install(self.ext,write=True)
        self.assertEqual(note.read_text(),'unchanged')

    def test_duplicate(self):
        other=self.ext.parent/'alternate'
        other.mkdir()
        mod=other/'unrelated'
        mod.mkdir()
        meta=mod/'content.xml'
        meta.write_text(f'<content id="{IDENT}" author="unrelated"/>')
        with self.assertRaises(FileExistsError):install(self.ext,[other],True)
        self.assertFalse((self.ext/NAME).exists())
        self.assertIn('unrelated',meta.read_text())

    def test_mismatch(self):
        from zipfile import ZipFile
        from shutil import copytree
        from install_preview import ROOT
        root=self.ext.parent
        copytree(ROOT/NAME,root/NAME)
        with ZipFile(next(ROOT.glob('Fleet-Doctrine-'+self.version()+'.zip'))) as source:
            with ZipFile(root/Path(source.filename).name,'w') as bad:
                for item in source.infolist():
                    bad.writestr(item,b'changed' if item.filename.endswith('groups.lua') else source.read(item))
        with self.assertRaises(ValueError):install(self.ext,write=True,root=root)
        self.assertFalse((self.ext/NAME).exists())

    def version(self):
        from install_preview import ET,ROOT
        v=ET.parse(ROOT/NAME/'content.xml').getroot().get('version')
        return v[0]+'.'+v[1:]

if __name__=='__main__':unittest.main()

