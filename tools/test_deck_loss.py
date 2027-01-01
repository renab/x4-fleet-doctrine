"""Evaluate the carrier witness guards and coordinated arrival clock offline."""
from pathlib import Path
from types import SimpleNamespace as Obj
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parents[1] / 'fleet_doctrine/md'
doc = ET.parse(base / 'JFD_Replacements.xml')
check = doc.find(".//library[@name='CheckDeckLoss']")
for cue in ('Promoted','Killed','Loss','Watch'):
    assert doc.find(f".//cue[@name='{cue}']//include_actions[@ref='CheckDeckLoss']") is not None
assert check.find(".//include_actions[@ref='QueueLoss']") is not None
assert check.find(".//add_build_to_construct_ship") is None
assert check.find(".//create_order") is None
assert check.find(".//do_if[@value='$memberLink.{1} == $successor']") is not None
guards = []
for branch in check.iter('do_if'):
    if branch.find('continue') is None or '$examined' in branch.get('value'):
        continue
    code = branch.get('value').replace('@','').replace('$','').replace('ticket?', 'ticket')
    code = code.replace(' gt 12s',' > 12')
    guards.append(compile(code,'MD','eval'))
assert len(guards) == 6

def accepts(**changes):
    pilot = Obj(isoperational=True,isplayerowned=True,fleetunit=False,fleetunits=Obj(count=0))
    parent = Obj(isoperational=True,isplayerowned=True,fleetunits=Obj(count=0))
    wreck = Obj(iswreck=True,idcode='hull',sector='here',macro='class')
    casualty = Obj(ticket=False,queued=True,seen=90,carrier='hull',sector='here',plan=Obj(cmd=wreck,mode='Prefer'))
    host = Obj(slot=6,mode='Prefer',cmd=parent)
    record = Obj(interim=Obj(isoperational=False),leader=parent,macro='class',code='hull',slot=6,queued=False,seen=90)
    vals = dict(parent=parent,player=Obj(age=100),casualty=casualty,successor=pilot,record=record,host=host,wreck=wreck)
    for key, value in changes.items():
        obj, field = key.split('_')
        setattr(vals[obj],field,value)
    return not any(eval(rule,{'__builtins__':{}},vals) for rule in guards)

assert accepts()
for key, value in dict(casualty_ticket=True,casualty_queued=False,casualty_seen=87,
                       casualty_carrier='other',wreck_iswreck=False,wreck_sector='other',
                       successor_isplayerowned=False,successor_fleetunit=True,host_mode='Off',
                       record_leader=None,record_queued=True,record_slot=3,record_seen=87,
                       record_macro='other',record_code='other').items():
    assert not accepts(**{key:value}), key
combat = ET.parse(base / 'JFD_Combat.xml')
clock = combat.find(".//set_value[@name='$approachTime']").get('exact')
assert '[$escort.maxspeed,1m].max)s,0s].max,5s].min' in clock
assert any('player.age + $approachTime lt $flight.{6}' in n.get('value') for n in combat.iter('do_if'))
assert not any('$approachTime *' in n.get('value') for n in combat.iter('do_if'))
print('PASS deck loss corroboration, transfer and duplicate vetoes, native time conversion')
