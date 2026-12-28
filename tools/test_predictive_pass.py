"""Offline tests for privateer passes, collision evidence and script boundaries."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from ast import literal_eval
from math import hypot

base = Path(__file__).resolve().parents[1]
order = 'fleet_doctrine/aiscripts/order.kaelith.privateer.xml'
source = (base/order).read_text(encoding='utf-8')
root = ET.fromstring(source)

def value(name):
    return root.find(f".//set_value[@name='${name}']").attrib['exact']

# Exact action ownership is essential. Losing any individual guard must veto a pass.
ownership = value('passOwned').split(' and ')
window = value('passInRange').split(' and ')
assert all(term in ownership for term in (
    'not $survey', "$lead.order == $lead.defaultorder", "@$lead.defaultorder.id == 'KaelithPrivateer'",
    '$raider.order == $shot', '$raider.commander == $lead', '$raider.orders.count == 1',
    '$raider != player.controlled', 'not $raider.subordinategroupdockoverride',
    '@$shot.$primarytarget == $target', '@$raider.pilot.$renabPass == $shot',
    '@$raider.pilot.$renabDryOrder == $shot', 'player.age lt @$raider.pilot.$renabPassUntil'))
assert all(term in window for term in (
    '$passOwned', '($target.travel.active or $target.travel.charging)',
    'not $target.travel.disabled', '$raider.dps.lasers.all gt 0',
    '$raider.bboxdistanceto.{$target} le $raider.maxcombatrange.lasers.all',
    '$target.lastattacktime lt $cutStart','not $target.ismission','not $target.isinvulnerable'))
assert 'isclass.ship_' not in value('passInRange')
assert 'not $target.isinliveview or not $raider.cansee.{$target}' in source
cut = source.split('<label name="cutwatch"/>')[1].split('<resume label="cutwatch"/>')[0]
assert cut.index('$passInRange or player.age ge $cutCheck') < cut.index('max="20km"') < cut.index('ref="RenabAssess"') < cut.index('Third party struck') < cut.index('<apply_influencelist')
assert 'disable_travel_mode' not in source and source.count('<apply_influencelist')==2
cfg = ET.parse(base/'fleet_doctrine/libraries/influenceconfigurations.xml')
assert [x.get('type') for x in cfg.iter('influence')]==['disabletravel']
assert cfg.find('.//profile').attrib=={'type':'continuous','duration':'5'}
assert cfg.find('.//influencelist').get('id')=='jfd_privateer_travel_hit'
print('PASS: script ownership, actual laser range, safety order and five-second travel only')

# Use the sampled times from the real order. Coordinates below are metres.
times = literal_eval(root.find(".//do_for_each[@name='$seconds'][@in]").get('in'))
def crossing(x,y,speed,active,exit_m=1e6,slot=1):
    for sec in times:
        t=min(sec,max(0,exit_m-10000)/5000)
        distance=hypot(x-5000*t,y)
        if distance <= speed*max(0,t-(3 if active else 7))+1000 or (
                not active and distance <= 300*max(0,t-1)+1000):
            return min(t+4*(slot-1),max(0,exit_m-10000)/5000)
    return None
assert crossing(60000,0,6000,True)<crossing(60000,0,6000,False)
assert crossing(60000,0,6000,True,slot=2)==crossing(60000,0,6000,True)+4
assert crossing(-30000,0,4000,True) is None
assert crossing(60000,0,6000,True,60000,2)<=10
assert '$drift.length le 4km' in source and 'name="lookat" value="if $passAt' in source
assert 'not $keepPass' in source and 'name="$finalStations"' in source
print('PASS: modeled rolling and cold approaches, misses, stagger and gate cutoff')

# Reciprocal last-attacker records from Uyter are insufficient without an actual event.
assert root.find(".//handler/conditions/event_object_collided[@object='this.ship']") is not None
bump=value('prizeBump')
assert all(x in bump for x in ('$lead.lastattacker == $bumpMark','$bumpMark.lastattacker == $lead',
    '$lead.lastattacktime == $bumpMark.lastattacktime','$bumpMark == @$mark','$bumpTime - 500ms'))
assert 'not ($prizeBump and $c == @$bumpMark)' in source
def collision(event, lead, other, same=True):
    return event is not None and same and lead==other and event-.5<=lead<=event and lead+60>115899.073
assert collision(115865.696,115865.696,115865.696)
assert not collision(None,115865.696,115865.696)
assert not collision(115865.696,115865.696,115865.8)
assert not collision(115865.696,115865.696,115865.696,False)
def blocking(tree):
    return [(e.tag,e.get('name')) for e in tree.iter() if e.tag in
            ('wait','move_to','move_undock','run_script','label','wait_for_event')]
with ZipFile(base/'Fleet-Doctrine-1.71.zip') as z:
    original=blocking(ET.fromstring(z.read(order)))
    original += [('label','balanceShieldFire'),('run_script',"'lib.jfd.task'")]
    assert blocking(root) == original + [('label','resumeCaptureTask'),('run_script',"'lib.jfd.task'")]
print('PASS: collision vs combat model and saved order sequence')
