"""Exercise the installed MD timing expressions and replay legacy replacement queues."""
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
import gzip
import re
import sys

root = Path(__file__).resolve().parents[1]
md = ET.parse(root/'fleet_doctrine/md/JFD_Replacements.xml')
def lib(name):
    return md.find(f".//library[@name='{name}']/actions")

def expression(node, name):
    return node.find(f".//set_value[@name='${name}']").get('exact')

def calc(expr, **values):
    expr = expr.replace('player.age', 'now').replace('$', '').replace('@', '')
    expr = re.sub(r'\.\{(\d+)\}', lambda m: f'[{int(m[1])-1}]', expr)
    expr = re.sub(r'(\d+)s\b', r'\1', expr).replace(' gt ', ' > ').replace(' le ', ' <= ')
    if expr.startswith('if '):
        test, options = expr[3:].split(' then ')
        yes, no = options.split(' else ')
        expr = yes if calc(test, **values) else no
    if expr.endswith('.min'):
        expr = 'min(' + expr[:-4] + ')'
    return eval(expr, {'__builtins__': {}, 'min': min}, values)

incident, migrate = lib('RecordIncident'), lib('MigrateCooldowns')
assert md.find(".//cue[@name='Load']/actions/do_if[@value='not $db.$rolling?']/include_actions").get('ref') == 'MigrateCooldowns'
assert incident.find(".//do_elseif/set_value[@name='$incident']").get('exact') == '$r.$carrier'
assert md.find(".//cue[@name='DeckChanged']//event_object_undocked") is not None
assert md.find(".//cue[@name='DeckChanged']//event_object_docked") is not None
assert incident.find(".//do_if[@value='not $shared']/set_value[@name='$db.$losses.{$zone}']") is not None
window = incident.find(".//do_for_each[@name='$eventPair']/do_if").get('value')

def loss(old, now, code, deck=None):
    host = deck or code
    recent = [x for x in old[3] if calc(window, now=now, eventPair=x)]
    if any(x[0] == host for x in recent):
        return old
    delay = calc(expression(incident,'delay'), previous=old, now=now)
    return calc(expression(incident,'db.$losses.{$zone}'), now=now, delay=delay, recent=recent+[(host,now)])

for first in (True, False):
    state = [0,0,0,[]]
    deck = [(f'wing{i}', 'host') for i in range(4)]
    for hull,carrier in ([('host',None)]+deck if first else deck+[('host',None)]):
        state=loss(state,100,hull,carrier)
    assert state[1:3] == [160,60]
    state=loss(state,100,'airborne')
    assert state[1:3] == [190,90]
    state=loss(state,100,'second-deck','another-host')
    assert state[1:3] == [220,120]
    for i in range(10):
        state=loss(state,101+i,str(i))
    assert state[1:3] == [410,300]
    assert loss(state,410,'after')[1:3] == [470,60]

def convert(old):
    if len(old)!=2:
        return old
    last=calc(expression(migrate,'last'),old=old)
    delay=calc(expression(migrate,'delay'),old=old,last=last)
    return calc(expression(migrate,'db.$losses.{$zone}'),last=last,delay=delay)

assert convert([1000,160]) == [400,160,60,[]]
assert convert([1000,1900]) == [400,400,300,[]]
assert convert(state) == state
dispatch = md.find(".//cue[@name='Dispatch']")
purchase = lib('Purchase')
assert dispatch.find(".//do_if[@value='$j.$task?']/set_value[@name='$db.$purchaseAfter']") is not None
assert 'lastattacktime' not in ET.tostring(dispatch,encoding='unicode')
assert 'yard.lastattacktime' in ET.tostring(purchase,encoding='unicode')
assert ET.tostring(purchase,encoding='unicode').count('$db.$reserve * 1000000Cr') == 3
assert purchase.find(".//do_elseif[@value='$fee == 0Cr or player.money ge $fee + $db.$reserve * 1000000Cr']/add_build_to_construct_ship") is not None
assert dispatch.find(".//do_elseif[@value='@$db.$losses.{$j.$sector}.{2} gt player.age']/set_value[@name='$j.$next']") is not None
gate=next(n.get('value') for n in dispatch.iter('do_if') if '$purchaseAfter' in n.get('value'))
assert '$scanAfter' in gate and 'JFD_Enabled' in gate
orders=[]
scan=buy=0
for now in range(0,60,int(dispatch.get('checkinterval')[:-1])):
    if now < scan or now < buy:
        continue
    scan=calc(expression(dispatch,'db.$scanAfter'),now=now)
    if now == 0:  # failed search consumes no purchase slot
        continue
    orders.append(now)
    buy=calc(expression(dispatch,'db.$purchaseAfter'),now=now)
assert orders == [10,25,40,55],orders
safety=ET.tostring(lib('DeliverySafety'),encoding='unicode')
for check in ('lastattacktime lt 120s','isenemylockingon','toplevelcommander','mayattack','maxcombatrange.turrets','JFDSiege','Flee'):
    assert check in safety
# Evaluate the actual handover gate at the quiet-time boundary.
from types import SimpleNamespace
at=SimpleNamespace(sector=1, lastattacktime=10, isenemylockingon=False, boardingoperation=False,
                   boardingoperations=SimpleNamespace(count=0), order=SimpleNamespace(id='Wait'))
guard=lib('DeliverySafety').find(".//do_for_each[@name='$at']/do_if").get('value')
def held(now, deadline=0):
    exp=guard.replace('player.age','now').replace('$','').replace('@','')
    exp=exp.replace('db.losses.{at.sector}.{2}','deadline').replace('.indexof.{at.order.id}','')
    exp=exp.replace("['Attack'", "at.order.id in ['Attack'")
    for mdop,pyop in [(' ge ',' >= '),(' lt ',' < '),(' gt ',' > ')]:
        exp=exp.replace(mdop,pyop)
    return eval(re.sub(r'(\d+)s\b',r'\1',exp),{'__builtins__':{}},dict(at=at,now=now,new=None,deadline=deadline))
assert held(129) and not held(130) and held(130,131)
at.order.id='Flee'
assert held(300)
at.order.id='Wait'
at.isenemylockingon=True
assert held(300)
assert not any(x.tag in ('create_order','cancel_order','transfer_money') for x in lib('DeliverySafety').iter())
print('PASS deck loss in either order, independent incidents, cap, reset, migration, stagger, reserve and delivery guards')

def replay(path):
    with gzip.open(path) as f:
        data=f.read()
    now=float(re.search(rb'<game [^>]* time="([^"]+)"',data)[1])
    refs=data[data.index(b'</tickercache>'):]
    def block(kind):
        i=refs.index(b'<refs type="'+kind+b'">')
        return refs[i:refs.index(b'</refs>',i)]
    strings=dict(re.findall(rb'<ref id="(\d+)" string="([^"]*)"',block(b'string')))
    tables,lists=block(b'table'),block(b'list')
    def row(src,key):
        i=src.index(b'<ref id="'+key+b'"')
        return src[i:src.index(b'</ref>',i)]
    def value(tag):
        attrs=dict(re.findall(rb'(\w+)="([^"]*)"',tag))
        v=attrs.get(b'value',b'')
        return strings[v] if attrs.get(b'type')==b'string' else v
    def table(key):
        return {value(k):value(v) for k,v in re.findall(rb'(<key [^>]+>)\s*(<value [^>]+>)',row(tables,key))}
    def items(key):
        return [value(v) for v in re.findall(rb'<value [^>]+>',row(lists,key))]
    db=table(re.search(rb'name="\$JFDRebuild" type="table" value="(\d+)"',refs)[1])
    jobs=[table(n) for n in items(db[b'$jobs'])]
    holds=table(db[b'$losses'])
    for sector,key in holds.items():
        old=items(key)
        if len(old)==2:
            before=list(map(float,old))
            after=convert(before)
            assert after[1] <= before[1] and after[1] <= before[0]-600
            print('sector',sector,'seconds remaining',max(0,before[1]-now),'->',max(0,after[1]-now))
    protected=[j for j in jobs if any(k in j for k in (b'$ticket',b'$yardCode',b'$task',b'$delivering')) or int(j.get(b'$paid') or 0)]
    guard=migrate.find("do_for_each[@name='$pending']/do_if").get('value')
    assert all('$pending.'+s in guard for s in ('$ticket?', '$yardCode?', '$task?', '$delivering', '$paid'))
    assert {e.get('name') for e in migrate.iter('set_value') if e.get('name').startswith('$pending.')} == {'$pending.$state','$pending.$next'}
    print(Path(path).name,Counter(j[b'$state'] for j in jobs),'protected',len(protected),'reserve M',db[b'$reserve'])
for path in sys.argv[1:]:
    replay(path)
