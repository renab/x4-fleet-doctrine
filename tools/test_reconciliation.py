"""Replay actual start and occupancy gates with closely spaced yard builds."""
from pathlib import Path
from types import SimpleNamespace as Obj
from xml.etree import ElementTree as ET

doc=ET.parse(Path(__file__).resolve().parents[1]/'fleet_doctrine/md/JFD_Replacements.xml')
cue=doc.find(".//cue[@name='ReconcileDeliveries']")
window=doc.find(".//library[@name='DeliveryWindow']/actions")
capacity=doc.find(".//library[@name='DeliveryGap']/actions")
assert cue.get('checkinterval')=='30s'
assert cue.find(".//include_actions[@ref='AwaitDelivery']") is not None
assert cue.find(".//do_if[@value='$matches.count != 1']/continue") is not None
assert cue.find(".//do_if[@value='$claimed']/continue") is not None
assert cue.find(".//do_if[@value='not $gap']/continue") is not None
free_check=doc.find(".//library[@name='CheckFreeDelivery']/actions")
assert len(cue.findall(".//include_actions[@ref='CheckFreeDelivery']"))==2
for node in (cue,window,capacity,free_check):
    assert not any(e.tag in ('transfer_money','create_order','cancel_order','add_build_to_construct_ship','remove_build','create_ship') for e in node.iter())
for prop in ('$buildCancelled','$retiring','$ticket','$task.exists','$startSignal','$tiedStart','$new.commander','$new.orders.count','$new.defaultorder.id','$new.subordinategroupdockoverride','player.occupiedship','$new.ismission','$new.boardingoperation'):
    assert prop in ET.tostring(cue,encoding='unicode')+ET.tostring(free_check,encoding='unicode')
def gate(node,**fields):
    expr=node.get('value').replace('$','').replace('@','')
    for md,op in ((' ge ',' >= '),(' gt ',' > '),(' le ',' <= '),(' lt ',' < ')):
        expr=expr.replace(md,op)
    return eval(expr,{'__builtins__':{}},fields)

lower_gate=window.find(".//do_elseif")
candidate_gate=cue.find(".//do_for_each[@name='$candidate']/do_if")
def pick(start,signals,ships,ordered=10,yard=1,macro='model'):
    j=Obj(tiedStart=False,startedAt=start,orderedAt=ordered,macro=macro)
    if signals.count(start)!=1:return None
    lower=start-1
    for other in signals:
        if gate(lower_gate,peer=Obj(startedAt=other),j=j,lower=lower):
            lower=other
    eligible=[ship for ship in ships if gate(candidate_gate,candidate=ship,lower=lower,j=j,yard=yard)
              and gate(candidate_gate.find('do_if'),candidate=ship,lower=lower,j=j)]
    return eligible[0] if len(eligible)==1 else None

def hull(t,yard=1,macro='model'):
    return Obj(isoperational=True,isplayerowned=True,iswreck=False,spawntime=t,macro=macro,dock=Obj(container=yard))
signals=[100+i*.073 for i in range(9)]
ships=[hull(t-.039) for t in signals]
assert [pick(t,signals,ships) for t in signals]==ships
assert pick(100,[100,100],ships) is None
assert pick(100,signals,ships+[hull(99.98)]) is None
assert pick(100,signals,[hull(98),hull(99.99,2),hull(99.98,1,'other')]) is None
assert pick(100,signals,ships,ordered=99.99) is None
# A queued notification coincides with the next hull's spawn.
starts=[100.19,100.33,100.48,100.77,100.91,101.10,101.40]
batch_ships=[hull(t) for t in [100,*starts[:-1]]]
assert [pick(t,starts,batch_ships) for t in starts]==batch_ships
# The first and fifth hull remain after other jobs have already joined.
bounds=candidate_gate.findall('do_if')[1]
pool_gate=next(e for e in cue.iter('do_if') if '$free == $needed' in e.get('value'))
def reconcile(ships,occupied=8,pool=True):
    available=list(ships)
    deliveries=[]
    for needed in (2,1):
        eligible=[h for h in available if not gate(bounds,pool=pool,candidate=h,j=Obj(lastQueued=100),end=starts[-1])]
        if not gate(pool_gate,pool=pool,batch=True,free=len(eligible),needed=needed,occupied=occupied,p=Obj(groupSize=10)):
            break
        first=min(eligible,key=lambda h:h.spawntime)
        deliveries.append(first)
        available.remove(first)
        occupied+=1
    return deliveries
left=[batch_ships[0],batch_ships[4]]
assert reconcile(left[::-1]+[hull(99),hull(102)])==left
assert not reconcile(left,9) and not reconcile(left,pool=False)
assert not reconcile(left[:1]) and not reconcile(left+[hull(100.6)])
assert '.keys.list.count' not in ET.tostring(doc.getroot(),encoding='unicode')
gap=capacity.find(".//set_value[@name='$gap'][@exact='$occupied lt $p.$groupSize']")
assert gap is not None
assert '$reserved.$task.exists' in ET.tostring(capacity,encoding='unicode')
assert '$reserved.$delivering' in ET.tostring(capacity,encoding='unicode')
assert doc.find(".//library[@name='TryDelivery']//include_actions[@ref='DeliveryGap']") is not None
print('PASS simultaneous delivery windows, ambiguous or unrelated ships, protected orders and group reservations')
