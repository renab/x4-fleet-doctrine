"""Exercise shipped formation branches and optionally inspect native save inputs."""
import gzip
import math
import re
import sys
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1]
doc = ET.parse(root/'fleet_doctrine/md/JFD_Combat.xml')
intent = doc.find(".//library[@name='FormationIntent']")
geometry = doc.find(".//library[@name='FormationOffset']")
watch = doc.find(".//library[@name='ShapeWatch']")
keys = re.findall(r'formationshape\.(\w+)',intent.find(".//set_value[@name='$formShapes']").get('exact'))
names = re.findall(r"'(\w+)'",intent.find(".//set_value[@name='$formNames']").get('exact'))
assert keys == names and len(set(keys)) == 25
assert not any(node.tag in ('create_order','cancel_order') for lib in (intent,geometry,watch) for node in lib.iter())
parents = {child:parent for parent in doc.iter() for child in parent}
def guards(node):
    values=[]
    while node in parents:
        node=parents[node]
        values.append(node.get('value',''))
    return ' '.join(values)

checks = guards(doc.find(".//include_actions[@ref='ShapeWatch']"))
for guard in ('not $boardWatch','not $rangePost','not $oldRange','not $rangeGuard','not $fleetSiege',
              'not $recovering','not $recall','not $launching','not $escort.dock','not $escort.subordinategroupdockoverride',
              '$escort != player.occupiedship','$job == $slotData.{4}','$escort.orders.count == 1',
              '$job.isparameditable.destination','$job.$destination.{2}.distanceto.{$slotData.{5}} lt 1m'):
    assert guard in checks,guard
assert '$safe and $minimum ge 0m and $endMargin ge 0m' in guards(watch.find('.//edit_order_param'))
assert watch.find(".//include_actions[@ref='ScreenClearance']") is not None

def offset(shape,rank,count):
    env=dict(formShape=shape,formRank=rank,formCount=count,fx=0,fy=0,fz=0,
             cos=lambda v:math.cos(math.radians(v)),sin=lambda v:math.sin(math.radians(v)))
    def calc(expr):
        expr=re.sub(r'(?<=\d)(?:deg|f)|\$', '',expr)
        expr=expr.replace(' gt ',' > ')
        # Resolve the two nested conditionals from the inside out.
        expr=expr.replace('else if formShape','else (if formShape')
        if 'else (if' in expr:
            expr=expr[:-1]+'))'
        while ' then ' in expr:
            if expr.startswith('if '):
                test,rest=expr[3:].split(' then ',1)
                a,b=rest.split(' else ',1)
                return calc(a if calc(test) else b)
            match=re.search(r'\(if ([^()]+?) then ([^()]+?) else ([^()]+?)\)',expr)
            assert match,expr
            expr=expr[:match.start()]+str(calc(match[2] if calc(match[1]) else match[3]))+expr[match.end():]
        while ')i' in expr:
            cast=re.search(r'\(\(([^()]+)\) / (\d+)\)i',expr)
            assert cast,expr
            expr=expr[:cast.start()]+str(int(calc(cast[1])/int(cast[2])))+expr[cast.end():]
        return eval(expr,{'__builtins__':{}},env)
    def apply(node):
        key=node.get('name')[1:]
        value=calc(node.get('exact'))
        env[key]=int(value) if node.get('exact').endswith(')i') else value
    for key in ('fs','fr','fa'):
        apply(geometry.find(".//set_value[@name='$"+key+"']"))
    branches=[b for b in geometry.iter() if b.get('value','').startswith('$formShape == ')]
    branch,=[b for b in branches if calc(b.get('value'))]
    for n in branch: apply(n)
    return tuple(round(env[k],5) for k in ('fx','fy','fz'))

for shape in names:
    for size in (1,2,3,6,12):
        slots=[offset(shape,n,size) for n in range(1,size+1)]
        assert all(any(s) for s in slots), (shape,size,slots)
        assert len(set(slots))==size,(shape,size,slots)
assert offset('vshape',1,2)==(-1,0,-0.8) and offset('vshape',2,2)==(1,0,-0.8)
assert offset('invvshape',2,2)==(1,0,0.8)
print('PASS 25 shapes, 600 local offsets, watch ownership, clearance and retreat guards')

if len(sys.argv)>1:
    with gzip.open(sys.argv[1]) as f:
        data=f.read()
    leader,=[t for t in re.findall(rb'<component class="ship_\w+" [^>]*owner="player"[^>]*>',data)
             if b'code="'+sys.argv[2].encode()+b'"' in t]
    uid=re.search(rb' id="([^"]+)"',leader)[1]
    votes=Counter(re.findall(rb'<order [^>]*default="1" order="Escort"[^>]*>\s*<param name="target" type="component" value="'
                             +re.escape(uid)+rb'"/>\s*<param name="formation" type="formationshape" value="(\w+)"',data))
    assert votes and votes.most_common(1)[0][0].decode() in names,votes
    print('PASS native Escort inputs',sys.argv[2],votes)
