"""Release, promotion and duplicate-order regressions without starting X4."""
from pathlib import Path
from xml.etree import ElementTree as ET
from types import SimpleNamespace as NS

md = ET.parse(Path(__file__).resolve().parents[1] / 'fleet_doctrine/md/JFD_Replacements.xml')
def lib(name):
    return md.find(f".//library[@name='{name}']/actions")

for name in ('MatchReleased','ResolvePromotion','ResolveActing','ResolveDeliveryGroup','CheckCommitments'):
    assert not any(n.tag in {'add_build_to_construct_ship','transfer_money','cancel_order','create_order','remove_build'} for n in lib(name).iter())
match = lib('MatchReleased')
assert match.find('.//find_ship').get('space') == '$yard.zone'
assert match.find('.//find_ship').get('docked') is None
assert match.find(".//include_actions[@ref='CheckFreeDelivery']") is not None
assert match.find(".//include_actions[@ref='AwaitDelivery']") is not None
assert 'not $unit.iscapitalship' in ET.tostring(match,encoding='unicode')
gate = next(x.get('value') for x in match.iter('do_if') if '$unit.spawntime' in x.get('value'))
expr = gate.replace('@','').replace('$','').replace(' ge ',' >= ').replace(' lt ',' < ').replace(' gt ',' > ')
def resolve(start, last, others, births):
    j = NS(startedAt=start, macro='A', orderedAt=80)
    if start in others or start-last>5: return None
    fromTime=max([last,j.orderedAt]+[s for s in others if s<start])
    found=[]
    for birth in births:
        unit=NS(spawntime=birth,isoperational=True,isplayerowned=True,iswreck=False,macro='A',iscapitalship=False)
        if not eval(expr,{'__builtins__':{}},locals()): found.append(birth)
    return found[0] if len(found)==1 else None

# One order's start event can be the next hull's birth time.
starts=[102.6,104.1,105.4]
births=[101.2,102.6,104.1]
for i,last in enumerate([100,102.6,102.6]):
    assert resolve(starts[i],last,starts[:i]+starts[i+1:],births)==births[i]
assert resolve(102,99,[],[100,101]) is None
assert resolve(102,99,[102],[100]) is None
assert resolve(110,99,[],[109]) is None
assert resolve(103,100,[],[99]) is None

def follow(edges,live,seen=None):
    seen=[] if seen is None else seen
    key='first'
    while len(seen)<32 and key not in seen:
        seen.append(key)
        key=edges.get(key)
        if key in live: return key
        if not key: break
assert follow(dict(first='second',second='third',third='acting'),{'acting'})=='acting'
assert not follow(dict(first='second',second='first'),set())
assert not follow(dict(first='lost'),set())
assert 'not $trail.indexof' in lib('ResolvePromotion').find('do_while').get('value')
assert '$saved.{1}.commander == $acting' in ET.tostring(lib('ResolveActing'),encoding='unicode')
bridge=ET.tostring(lib('ResolveDeliveryGroup'),encoding='unicode')
for flag in ('not $p.$inherited?', '$pending.$code == $p.$code', '$peer.commander != $promoted',
             '$slotFound != $peer.subordinategroupid', '$policy.$cmd == $promoted'):
    assert flag in bridge
assert 'name="$j.$plan"' not in bridge
guard=lib('CheckCommitments').find('set_value').get('exact')
for case,expect in [({},False),({'task':1,'yardCode':1},False),({'builtShip':1},True),
                    ({'constructionHull':1},True),({'task':1},True),({'delivering':1},True)]:
    import re
    rewrite=re.sub(r'@?\$j\.\$(\w+)\??',lambda m:str(bool(case.get(m[1]))),guard)
    assert eval(rewrite,{'__builtins__':{}})==expect
dispatch=ET.tostring(md.find(".//cue[@name='Dispatch']"),encoding='unicode')
assert dispatch.index('CheckCommitments') < dispatch.index('$holdPurchase') < dispatch.index('ref="Purchase"')
assert '$committed ge $p.$groupSize' in ET.tostring(lib('CheckCommitments'),encoding='unicode')
print('PASS released hulls, split batches, successor chains, redirects and purchase holds')

seat=ET.tostring(lib('CheckPromotedSeat'),encoding='unicode')
for guard in ('Events.$successors', '$deputy.commander == $cmd', '$deputy.assignment == $j.$role',
              '$deputy.subordinategroupid == $p.$slot', '$seat.{1} == $deputy'):
    assert guard in seat
for name in ('CheckCommitments','DeliveryGap','ReturnDeputy'):
    assert lib(name).find(".//include_actions[@ref='CheckPromotedSeat']") is not None
give=lib('ReturnDeputy').find('do_if')
for guard in ('@$j.$joining', '$new.commander == $cmd', 'not $deputy.orders.count',
              'not $deputy.boardingoperation','not $deputy.subordinategroupdockoverride',
              'not $deputy.hasorderloop', '$deputy != player.controlled'):
    assert guard in give.get('value')
assert give.find("create_order/param[@name='cancelorders']").get('value') == 'false'
assert lib('ReturnDeputy').find('.//cancel_order') is None
print('PASS promoted seats require recorded child and exact current assignment')
