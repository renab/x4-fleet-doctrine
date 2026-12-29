"""Check the scope and read-only consumers of the combat radar snapshot."""
from pathlib import Path
from xml.etree import ElementTree as ET

root = ET.parse(Path(__file__).resolve().parents[1]/'fleet_doctrine/md/JFD_Combat.xml')
review = root.find(".//cue[@name='ScreenControl']/actions")
init = review.find("set_value[@name='$radarCache']")
assert init.get('exact') == 'table[]'
assert list(review).index(init) < list(review).index(review.find('include_actions'))
guard = root.find(".//library[@name='ReadRadar']/actions/do_if")
assert guard.get('value') == 'not $radarCache.{$scanner}?'
scan, save = guard
assert root.findall('.//find_gravidar_contact') == [scan]
assert scan.get('object') == '$scanner' and scan.get('multiple') == 'true'
assert save.get('name') == '$radarCache.{$scanner}' and save.get('exact') == scan.get('name')
sites = {}
for library in root.iter('library'):
    for block in library.iter():
        for i, call in enumerate(block):
            if call.get('ref') in ('ReadRadar','md.JFD_Combat.ReadRadar'):
                before, after = block[i-1], block[i+1]
                assert before.get('name') == '$scanner'
                assert after.get('exact') == '$radarCache.{$scanner}'
                sites[library.get('name')] = (before.get('exact'), after.get('name'))
direct = review.find(".//include_actions[@ref='ReadRadar']/..")
assert direct.find("set_value[@name='$scanner']").get('exact') == '$parentShip'
assert direct.find("do_for_each[@in='$radarCache.{$scanner}']") is not None
assert sites == {
    'HeavyCover': ('$escort', '$visible'),
    'ScreenClearance': ('$escort', '$contacts'),
    'CombatWing': ('if $onDeck then $parentShip else $escort', '$contacts'),
    'StrikeOffers': ('$leader', '$localShips'),
}
for action in root.iter():
    if action.tag in ('append_to_list','remove_from_list','clear_list','sort_list'):
        assert action.get('name') not in {v for _,v in sites.values()}
print('PASS radar review lifetime, scanner selection and list ownership')

