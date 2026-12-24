"""Offline regressions for the read-only combat registry check."""
import gzip
from pathlib import Path
from tempfile import TemporaryDirectory
from check_saved_orders import inspect_save

xml = """<savegame><info><game/></info>
<component class="ship_l" owner="player" code="AAA-111" id="lead"/>
<component class="ship_s" owner="player" code="BBB-222" id="wing">
<order id="o" order="Follow"/><order id="new" order="Attack"/></component>
<value name="$JFD_Slots" type="list" value="1"/>
<value name="$JFD_Returns" type="list" value="2"/>
<refs type="list"><ref id="1">{links}</ref><ref id="2">{returns}</ref>
<ref id="3"><value type="component" value="lead"/><value type="component" value="wing"/>
<value type="string" value="state"/><value type="order" value="o"/></ref>
</refs></savegame>"""
link = '<value type="list" value="3"/>'
with TemporaryDirectory() as tmp:
    for suffix in ('.xml', '.xml.gz'):
        path = Path(tmp)/('test'+suffix)
        def read(text):
            raw = text.encode()
            data = gzip.compress(raw) if suffix.endswith('gz') else raw
            path.write_bytes(data)
            try:
                return inspect_save(path)
            finally:
                assert path.read_bytes() == data
        active = xml.format(links=link, returns='')
        assert read(active) == (1, 0, [('BBB-222','AAA-111','Follow')])
        assert read(xml.format(links='', returns=link)) == (0,1,[])
        assert read(xml.format(links='', returns='')) == (0,0,[])
        assert read(active.replace('value="o"', 'value="missing"'))[2][0][2]=='unresolved'
        assert read(active.replace('type="order" value="o"', '')) == (1,0,[])
        for bad in (active.replace('$JFD_Slots','other'), active.replace('id="3"','id="4"'),
                    '<!DOCTYPE savegame>'+active, active.replace('id="2"','id="1"')):
            try:
                read(bad)
            except (ValueError,KeyError):
                continue
            raise AssertionError('Unrecognized data must fail closed')
print('PASS read-only saved combat references, transit, empty, missing and ambiguous registries')
