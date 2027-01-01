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
assert md.find(".//cue[@name='Load']/actions/do_if[@value='not $db.$immediate?']/include_actions").get('ref') == 'MigrateCooldowns'
assert expression(incident,'r.$next') == 'player.age'
assert expression(migrate,'db.$losses') == 'table[]'
assert expression(migrate,'db.$immediate') == 'true'
assert '$losses' not in ET.tostring(incident,encoding='unicode')
assert md.find(".//cue[@name='DeckChanged']//event_object_undocked") is not None
assert md.find(".//cue[@name='DeckChanged']//event_object_docked") is not None
# Re-evaluate the migration branches from the shipped MD against old job records.
def migrate_job(job,now):
    row=job.copy()
    for node in migrate.find('do_for_each'):
        expr=node.get('value').replace(' gt 0Cr',' > 0').replace('@','')
        expr=expr.replace(".indexof.{$pending.$state}","")
        if '[' in expr:
            expr=expr.replace('[', '$pending.$state in [')
        expr=re.sub(r'\$pending\.\$(\w+)(\??)',lambda m:repr(('$'+m[1] in row) if m[2] else row.get('$'+m[1],0)),expr)
        if eval(expr,{'__builtins__':{}}):
            for change in node.findall('set_value'):
                key=change.get('name').split('.')[-1]
                assert key in ('$state','$next')
                row[key]=calc(change.get('exact'),now=now)
            break
    return row

for state in ('Cooling down','Sector hold','Under attack'):
    old={'$state':state,'$next':501,'$paid':0}
    assert migrate_job(old,2)==dict(old,**{'$state':'Queued','$next':2})
    for key in ('ticket','yardCode','task','paid','delivering','retiring'):
        protected=dict(old,**{'$'+key:1})
        assert migrate_job(protected,2)==protected
held={'$state':'Awaiting safe delivery','$delivering':1,'$yardCode':'yard','$builtShip':22,'$paid':500,'$next':501}
assert migrate_job(held,2)==dict(held,**{'$state':'Awaiting delivery','$next':2})
for state in ('Awaiting idle ship','Joining commander','Check delivery','Check cancellation','Already assigned'):
    job=dict(held,**{'$state':state})
    assert migrate_job(job,2)==job
dispatch = md.find(".//cue[@name='Dispatch']")
purchase = lib('Purchase')
assert dispatch.find(".//do_if[@value='$j.$task?']/set_value[@name='$db.$purchaseAfter']") is not None
assert 'lastattacktime' not in ET.tostring(dispatch,encoding='unicode')
assert '$j.$ticket? and $yard.lastattacktime' in ET.tostring(purchase,encoding='unicode')
assert ET.tostring(purchase,encoding='unicode').count('$db.$reserve * 1000000Cr') == 3
assert purchase.find(".//do_elseif[@value='$fee == 0Cr or player.money ge $fee + $db.$reserve * 1000000Cr']/add_build_to_construct_ship") is not None
assert '$losses' not in ET.tostring(dispatch,encoding='unicode')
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
from types import SimpleNamespace
for term in ('lastattacktime','isenemylockingon','mayattack','maxcombatrange','JFDSiege','Flee','$losses'):
    assert term not in safety
guard=lib('DeliverySafety').find(".//do_for_each[@name='$at']/do_if").get('value')
at=SimpleNamespace(sector=1, lastattacktime=100, isenemylockingon=True, boardingoperation=False,
                   boardingoperations=SimpleNamespace(count=0), order=SimpleNamespace(id='Attack'))
assert not calc(guard,at=at)
at.boardingoperation=True
assert calc(guard,at=at)
at.boardingoperation=False
at.sector=None
assert calc(guard,at=at)
assert not any(x.tag in ('create_order','cancel_order','transfer_money') for x in lib('DeliverySafety').iter())
print('PASS immediate reinforcement, migration, stagger, reserve and delivery guards')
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
    changed=Counter()
    for job in jobs:
        orig={k.decode():v.decode() for k,v in job.items()}
        for key in ('$paid','$delivering'):
            if key in orig:orig[key]=int(orig[key] or 0)
        updated=migrate_job(orig,now)
        if updated!=orig:
            assert updated['$next']==now
            changed[orig['$state']]+=1
            assert migrate_job(updated,now+1)==updated
        elif orig['$state'] in ('Cooling down','Sector hold','Awaiting safe delivery'):
            raise AssertionError(orig)
    print(Path(path).name,Counter(j[b'$state'] for j in jobs),'released',changed,'reserve M',db[b'$reserve'])
for path in sys.argv[1:]:
    replay(path)
