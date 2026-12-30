"""Package the disabled source tree without requiring the developer's X4 audit."""
import json
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from install_preview import ROOT, NAME, IDENT, inspect_package

def package(root=ROOT):
    folder=root/NAME
    meta=ET.parse(folder/'content.xml').getroot()
    version=meta.get('version','')
    if meta.get('id')!=IDENT or meta.get('enabled')!='0' or len(version)!=3 or not version.isdecimal():
        raise ValueError('Expected a disabled Fleet Doctrine manifest')
    expected=['content.xml','ui.xml','md/JFD_Observer.xml','md/JFD_Groups.xml','md/JFD_Combat.xml','md/JFD_Replacements.xml',
              'ui/groups.lua','aiscripts/fight.attack.object.capital.xml',
              'aiscripts/interrupt.attacked.xml','aiscripts/order.fight.escort.xml','libraries/influenceconfigurations.xml']
    expected+=json.loads((root/'tools/authority.json').read_text(encoding='utf-8-sig'))
    found=[p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()]
    if len(expected)!=50 or sorted(found)!=sorted(expected):
        raise ValueError('Unexpected payload')
    payload={}
    for rel in sorted(found):
        path=folder/rel
        if path.is_symlink() or not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError('External file '+rel)
        data=path.read_bytes()
        if path.suffix=='.xml':ET.fromstring(data)
        if any(marker in data for marker in (b'JFR_',b'renab_jfr',b'JFK_',b'[PanelAudit]')):
            raise ValueError('Test driver in '+rel)
        payload[NAME+'/'+rel]=data
    archive=root/f'Fleet-Doctrine-{version[0]}.{version[1:]}.zip'
    if not archive.exists():
        with ZipFile(archive,'x') as z:
            for name,data in payload.items():
                entry=ZipInfo(name)
                entry.create_system=3
                entry.external_attr=0o100644 << 16
                z.writestr(entry,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    inspect_package(root)
    return archive

if __name__=='__main__':
    print('Verified',package().name)

