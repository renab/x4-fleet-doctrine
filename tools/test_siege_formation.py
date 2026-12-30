"""Replay lane spacing and siege admission using the shipped MD expressions."""
from pathlib import Path
import xml.etree.ElementTree as ET

md = ET.parse(Path(__file__).resolve().parents[1] / 'fleet_doctrine/md/JFD_Combat.xml')
lane = md.find(".//library[@name='SiegeLane']")
wing = md.find(".//library[@name='CombatWing']")
parents = {child: node for node in md.iter() for child in node}


def expr(section, key):
    return section.find(f".//set_value[@name='${key}']").get("exact")


def check(text, **values):
    return eval(text.replace('$', '').replace('0.5f', '0.5'), {'__builtins__': {}}, values)


# Left-to-right order, with roster index resolving coincident projections.
shift = expr(lane, 'shift').replace('$line.count', 'count')
def formation(offsets, pitch=2000):
    goals = [None] * len(offsets)
    for rank, index in enumerate(sorted(range(len(offsets)), key=offsets.__getitem__)):
        delta = check(shift, count=len(offsets), offset=offsets[index], pitch=pitch, rank=rank)
        goals[index] = offsets[index] + delta
    return goals


assert formation([0, 0]) == [-1000, 1000]
assert formation([800, -500, 10]) == [2000, -2000, 0]
assert formation([-1000, 1000]) == [-1000, 1000]
assert formation([-1000, 1000], 2500) == [-1250, 1250]
call = wing.find(".//include_actions[@ref='SiegeLane']")
assert all(g in parents[call].get('value') for g in ('$canFire', '$siege ', '$fleetSiege', "'Artillery'", 'count gt 1'))
assert lane.find('.//get_safe_pos') is not None
assert '$stationClear' in expr(lane, 'room')
assert all(g in expr(lane, 'rangePost') for g in ('$aimPos', '$homePos', '$leash', '$room'))
assert lane.find(".//do_if[@value='$rangePost']/set_value[@name='$canFire']").get('exact') == 'false'

# CAP scoring affects only candidates that survived normal exposure checks.
screen = next(n for n in wing.iter('do_if') if n.get('value', '').startswith('$siegeRoot and'))
assert 'not $exposed' in screen.get('value') and '$intruder.mayattack' in screen.get('value')
assert not screen.findall('.//create_order')
weight = expr(screen, 'assigned')
assert check(weight, assigned=0) == 0 < check(weight, assigned=1) < 1
assert check(expr(screen,'cost'), cost=3900, leash=4500) < 1000

reserve = next(n.get('exact') for n in md.iter('set_value') if n.get('name') == '$reserveDeck' and n.get('exact') != 'false')
reserve = reserve.replace('$row.{10}', 'mode')
for role, mode, manual, expected in [('Strike','FleetAttack',True,True), ('Strike','Autonomous',True,True),
                                    ('Strike','Manual',True,False), ('CAP','Auto',False,False)]:
    assert check(reserve, policy=role, mode=mode, authorized=manual) == expected

dock = expr(wing, 'dockRun')
for src, dst in [('$escort.distanceto.{$parentShip}', 'distance'),
                 ('[5km,$stationClear - $parentShip.size * 0.5f - 500m].min','limit'),
                 ('@$parentShip.dock.{$escort.docksize}', 'bay'), ('@$escort.dock.container == $parentShip','home'),
                 (' lt ', ' < '), ('.','_')]:
    dock = dock.replace(src, dst)
baseline = dict(reserveDeck=True, valid=True, state='watch', launching=False, escort_hasorderloop=False,
                escort_subordinategroupdockoverride=False, parentShip_dock=False, onDeck=False, home=True,
                postDeck=True, nearThreat=False, wingTravel=False, escort_travel_charging=False,
                parentShip_travel_charging=False, distance=1900, limit=2500, bay=True)
assert check(dock, **baseline)
for key in baseline.keys() - {'state','distance','limit','postDeck','home'}:
    assert not check(dock, **{**baseline, key: not baseline[key]}), key
assert not check(dock, **dict(baseline, distance=2500))
assert not check(dock, **dict(baseline, state='release'))
assert check(dock, **dict(baseline, onDeck=True, postDeck=False))
job = next(n for n in wing.iter('create_order') if n.get('id') == "'DockAndWait'")
assert {n.get('name'):n.get('value') for n in job} == dict(destination='$parentShip',timeout='120s',waittime='120s',dockfollowers='false')
assert '$escort.order == $escort.defaultorder' in parents[job].get('value')
edited = next(n for n in wing.iter('do_if') if n.get('value','').startswith('$oldDeck and ('))
assert '$job.$destination' in edited.get('value') and '$job.$timeout' in edited.get('value')
assert edited.find("set_value[@name='$job']").get('exact') == 'null'
assert wing.find(".//do_if[@value='$oldDeck and not $dockRun and @$job.exists']/set_value[@name='$retire']").get('exact') == '$job'
print('PASS siege lanes, CAP coverage, manual releases, safe docking, order ownership and cleanup')
