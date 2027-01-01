"""Exercise replacement delivery gates from the shipping MD, without X4."""
from pathlib import Path
from types import SimpleNamespace as Obj
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parents[1] / 'fleet_doctrine/md'
doc = ET.parse(base / 'JFD_Replacements.xml')
def lib(name):
    return doc.find(f".//library[@name='{name}']/actions")

dispatch = doc.find(".//cue[@name='Dispatch']/actions/do_for_each")
delivery = dispatch[0]
assert delivery.get('value') == '@$j.$delivering'
assert delivery.find('continue') is not None
assert delivery.find('do_if/include_actions').get('ref') == 'TryDelivery'
assert '$JFD_Enabled == 1' in delivery.find('do_if').get('value')
assert dispatch[1].get('value') == '$j.$retiring?'
assert dispatch[1].find("include_actions").get("ref") == "SettleRedirect"
assert dispatch[1].find("continue") is not None
assert dispatch[2].get('value') == '$j.$yardCode?'
finished = doc.find(".//cue[@name='Finished']/actions/do_for_each/do_if")
assert finished.find("do_else/include_actions").get('ref') == 'AwaitDelivery'
assert finished.find("remove_value") is None
assert finished.find("do_if/remove_value").get('name') == '$db.$jobs.{$i}'
assert finished.find("do_if").get('value') == '$j.$ticket?'
awaiting = lib("AwaitDelivery")
assert awaiting.find("set_value[@name='$j.$builtShip']").get("exact") == "$new"
assert awaiting.find("set_value[@name='$j.$delivering']").get("exact") == "true"
assert awaiting.find("remove_value").get("name") == "$j.$task"
retry = lib("TryDelivery")
assert retry.find("set_value[@name='$j.$next']").get("exact") == "player.age + 10s"
assert retry.find("do_if[@value='$done']/remove_value").get("name") == "$db.$jobs.{$idx}"
for stage in [awaiting, retry, lib('DeliverySafety'), lib('HandBack'), lib('Deliver')]:
    for tag in ['cancel_order','cancel_orders','add_build_to_construct_ship','transfer_money']:
        assert stage.find('.//'+tag) is None
    for order in stage.findall(".//create_order[@id=\"'AssignCommander'\"]"):
        assert order.find("param[@name='cancelorders']").get('value') == 'false'
assert '$deliveryJob.$builtShip' in (base/'JFD_Templates.xml').read_text()

# Run the top-level MD conditions in document order. Replace engine lookups
# with boolean fixtures. Stop at the first selected branch.
new = Obj(exists=True, isoperational=True, isplayerowned=True, macro='design',
          assignedpilot=False, fleetunit=False, fleetunits=Obj(count=0), ismission=False,
          boardingoperation=False, boardingoperations=Obj(count=0), hasorderloop=False,
          subordinategroupdockoverride=False, commander=None, orders=Obj(count=0),
          defaultorder=Obj(id='Wait'), assigneddock=False, dock=None, allowed=True)
new.order = new.defaultorder
player = Obj(ship=None, controlled=None, occupiedship=None)
p = Obj(slot=0, mode='Prefer', inherited=None)
j = Obj(macro='design', children=Obj(count=3), returnRequested=False, joining=False,
        role='attack', joinOrder=Obj(exists=False), returnOrder=Obj(exists=False))
acting = Obj(commander=None, orders=Obj(count=0))
cmd = Obj(isoperational=True, isplayerowned=True, fleetunit=False,
          fleetunits=Obj(count=0), members=Obj(count=0), role='attack')

unsafe = False
def check(node):
    text = node.get('value','True').replace('$','').replace('@','')
    text = text.replace('p.inherited?', 'p.inherited').replace('new.canuseassignment.{j.role}.{cmd}', 'new.allowed')
    text = text.replace('cmd.subordinatesingroup.{p.slot}', 'cmd.members')
    text = text.replace('cmd.subordinategroupassignment.{p.slot}', 'cmd.role')
    return eval(text, {'__builtins__': {}}, dict(player=player, p=p, new=new, j=j, acting=acting, cmd=cmd, unsafe=unsafe))

def stage():
    for node in retry:
        if node.find("include_actions[@ref='DeliverySafety']") is not None:
            continue  # preflight supplies the unsafe fixture, not a dispatch branch
        if node.tag not in ('do_if','do_elseif','do_else') or not check(node):
            continue
        if node.get('value') == '$new.commander':
            return 'Deliver' if check(node.find('do_if')) else 'Already assigned'
        if node.find('include_actions') is not None:
            return 'Deliver'
        if node.find("do_else/create_order[@id=\"'AssignCommander'\"]") is not None:
            if getattr(j,'reconciled',False) and not gap:
                return 'Group filled'
            return 'Join'
        if node.find('write_to_logbook') is not None:
            return 'Stop'
        return node.find("set_value[@name='$j.$state']").get('exact').strip("'")
    raise AssertionError("no branch")

assert stage() == 'Awaiting captain'
new.assignedpilot = True
new.orders.count = 1
assert stage() == 'Awaiting idle ship'
new.orders.count = 0
new.defaultorder.id = 'Patrol'
assert stage() == 'Awaiting idle ship'
new.defaultorder.id = 'Wait'
player.occupiedship = new
assert stage() == 'Ship in use'
player.occupiedship = None
new.commander = cmd
assert stage() == 'Already assigned'
new.commander = None
unsafe = True
assert stage() == 'Check sector or boarding'
new.orders.count = 1
assert stage() == 'Awaiting idle ship'
new.orders.count = 0
unsafe = False
assert stage() == 'Awaiting succession'
gate = next(e.get('value') for e in lib('HandBack').findall('do_if') if e.find('.//create_order') is not None)
assert 'not $acting.orders.count' in gate and "defaultorder.id == 'Wait'" in gate
j.returnRequested = True
assert stage() == 'Awaiting succession'
acting.commander = new
assert stage() == 'Deliver'
acting = None
p.slot = 3
cmd.members.count = 1
cmd.role = 'follow'
assert stage() == 'Check commander'
cmd.role = 'attack'
unsafe = True
assert stage() == 'Check sector or boarding'
unsafe = False
assert stage() == 'Join'
# A promoted pilot already reassigned to another ship stays there.
acting = Obj(commander=cmd, orders=Obj(count=1))
j.returnRequested = False
assert stage() == 'Join'
acting = None
p.cmd = cmd
root = Obj(isoperational=True, isplayerowned=True, commander=None, fleetunits=Obj(count=0))
p.inherited = Obj(cmd=root)
cmd.toplevelcommander = None
assert stage() == 'Delivery paused'
cmd.toplevelcommander = root
assert stage() == 'Join'
new.commander = cmd
new.subordinategroupid = 3
new.assignment = 'attack'
assert stage() == 'Already assigned'
j.joining = True
assert stage() == 'Deliver'
p.mode = 'Off'
assert stage() == 'Stop'
print("PASS delivery ownership, retry, captain, manual orders, handback, slot confirmation and no repurchase")

# Replay missing completion notifications and deleted successor handles.
from itertools import product

remember = lib('RememberBuild')
for cue in ('Load','BuildStarted','Dispatch','WatchConstruction'):
    assert doc.find(f".//cue[@name='{cue}']//include_actions[@ref='RememberBuild']") is not None
assert lib('Purchase').find(".//include_actions[@ref='RememberBuild']") is not None
assert [x.get('exact') for x in remember.findall(".//set_value[@name='$hull']")] == ['@$j.$task.construction','@$j.$task.buildobject','$part']
assert remember.find(".//set_value[@name='$j.$constructionHull']").get("exact") == '$hull'
assert awaiting.find(".//remove_value[@name='$j.$constructionHull']") is not None
release = dispatch[2].find("do_if[@value='@$j.$buildCancelled or not @$j.$task.exists or $j.$task.iscancelled']")
recovery = release.find('do_if')
same = recovery.find('do_if')
ready = same.find('do_if')
assert recovery.find("set_value[@name='$new']").get('exact') == '$j.$constructionHull'
assert ready.find("include_actions").get('ref') == 'AwaitDelivery'
assert ready.find("continue") is not None
for branch in (remember, recovery, awaiting):
    assert not any(n.tag in ('find_ship','create_ship','add_build_to_construct_ship',
                             'transfer_money','create_order','cancel_order') for n in branch.iter())

def guard(node, **data):
    s = node.get('value').replace('$','').replace('@','').replace('?','')
    return eval(s, {'__builtins__':{}},data)

for active, cancelled, ticket, exists, owned, fits, wreck, operational, building in product((False,True),repeat=9):
    hull = Obj(exists=exists,isclass=Obj(ship=True),macro='fit' if fits else 'other',
               iswreck=wreck,isoperational=operational,isplayerowned=owned,build=Obj(exists=building))
    job = Obj(ticket=ticket,buildCancelled=False,task=Obj(exists=active,iscancelled=cancelled),macro='fit',constructionHull=hull)
    accept = all(guard(node,j=job,new=hull) for node in (release,recovery,same,ready))
    assert accept == (not active and not ticket and exists and owned and fits and not wreck
                      and operational and not building)

assert retry.find("include_actions[@ref='ResolveActing']") is not None
normalise = retry.find("set_value[@name='$acting']").get('exact')
condition = normalise.split(' then ')[0][3:].replace('$','').replace('@','')
assert normalise.endswith(' then $acting else null')
p.mode='Prefer'
p.inherited=None
new.commander=None
j.joining=False
for live,ship,wreck in product((False,True),repeat=3):
    candidate=Obj(exists=live,isclass=Obj(ship=ship),iswreck=wreck,commander=None)
    acting=candidate if eval(condition,{'__builtins__':{}},dict(acting=candidate)) else None
    assert stage() == ('Awaiting succession' if live and ship and not wreck else 'Join')
    new.orders.count=1
    assert stage() == 'Awaiting idle ship'
    new.orders.count=0
print('PASS exact-hull recovery, pending construction and stale succession with order protection')

# Race the ship-built signal against dispatch with identical parallel builds.
signal = doc.find(".//cue[@name='OperationalShip']")
assert signal.find('conditions/check_any/event_player_built_ship') is not None
assert signal.find("actions/set_value[@name='$new']").get('exact') == 'event.param'
outer = signal.find('actions/do_for_each/do_if')
match = outer.find('do_if')
assert match.find('include_actions').get('ref') == 'AwaitDelivery'
grace = release.findall('do_if')[1]
assert grace.find('do_if/set_value').get('exact') == 'player.age + 60s'
assert grace.find("do_if[@value='player.age lt $j.$handoffDeadline']/continue") is not None
assert doc.find(".//cue[@name='CancelledBuild']//set_value[@name='$j.$buildCancelled']") is not None
for active, cancelled, retiring, ticket, delivered, same_task in product((False,True),repeat=6):
    task = Obj(exists=active,iscancelled=False)
    job = Obj(task=task, yardCode='yard', ticket=ticket, retiring=retiring,
              delivering=delivered, buildCancelled=cancelled, macro='fit',constructionHull=Obj(exists=False))
    ship = Obj(exists=True, macro='fit')
    event = Obj(param2=task if same_task else None)
    def matches():
        data = dict(j=job,new=ship,event=event,null=None)
        return guard(outer,**data) and guard(match,**data)
    eligible = not (cancelled or retiring or ticket or delivered)
    assert guard(grace,j=job) == (not cancelled and not ticket)
    assert matches() == (eligible and same_task)
    job.constructionHull = Obj(exists=True,macro='fit',other=True)
    assert not matches()
    job.constructionHull = ship
    assert matches() == (eligible and (same_task or not active))
    task.iscancelled = True
    assert not matches()
for node in (signal,grace):
    assert not any(n.tag in ('find_ship','create_order','transfer_money','add_build_to_construct_ship') for n in node.iter())
print('PASS delayed ship-built event, conflicting hull, cancellation and duplicate protections')

# Lost task with no cached hull must not fall through to removal or purchase.
assert grace[-1].tag == 'continue'
assert grace.find("do_if/write_to_logbook") is not None
assert grace.find(".//remove_value") is None
assert signal.find("conditions/check_any/event_object_built_ship") is not None
watch = doc.find(".//cue[@name='WatchConstruction']")
assert watch.find('.//break') is None
assert watch.find('.//include_actions').get('ref') == 'RememberBuild'
processor = remember.find(".//do_if[@value='@$processor.exists and $processor.build == $j.$task']")
part_gate = processor.find('do_for_each/do_if')
save_gate = remember.find(".//set_value[@name='$j.$constructionHull']/..")
for same, fits, ship, wreck in product((False,True),repeat=4):
    task = Obj(exists=True, serial=1)
    other = Obj(exists=True, serial=2)
    job = Obj(task=task,macro='wing')
    part = Obj(exists=True,isclass=Obj(ship=ship),macro='wing' if fits else 'other',
               build=task if same else other,iswreck=wreck)
    assert guard(processor,j=job,processor=Obj(exists=True,build=part.build)) == same
    assert guard(part_gate,j=job,part=part) == (same and fits and ship)
    assert guard(save_gate,j=job,hull=part) == (same and fits and ship and not wreck)
print('PASS independent task watcher, parallel bay isolation and retained unresolved jobs')


# Replay exact order / spawn coincidences at both types of yard. Evaluate
# the shipped matching expressions, including an unrelated docked ship.
trace = lib('TraceYardHull')
assert trace.find('do_if/find_ship').get('space') == '$origin.zone'
assert trace.find('do_if/find_ship').get('checkoperational') == 'false'
assert release[0].get('ref') == 'TraceYardHull'
assert watch.find(".//include_actions[@ref='TraceYardHull']") is not None
assert lib('Purchase').find(".//set_value[@name='$j.$orderedAt']").get('exact') == '$task.time'
assert lib('Purchase').find(".//set_value[@name='$j.$originYard']").get('exact') == '$best'
assert not any(n.tag in ('add_build_to_construct_ship','transfer_money','create_order','cancel_order','remove_build') for n in trace.iter())
outer_gate = trace.find('do_if')
yard_gate = outer_gate.find('do_for_each/do_if')
identity = yard_gate.find('do_if')
duplicate = identity.find('do_if')
claim = outer_gate.findall('do_if')[-1]
conflict = claim.findall('do_for_each/do_if')[-1]
cache = claim.find('do_if')
assert cache.find('set_value').get('name') == '$j.$constructionHull'
assert duplicate.find('set_value').get('name') == conflict.find('set_value').get('name') == '$j.$ambiguous'
assert 'not @$j.$buildCancelled' in outer_gate.get('value')
assert 'not $j.$ticket?' in outer_gate.get('value') and 'not $j.$retiring?' in outer_gate.get('value')
for stamp, price in ((435870.486,0),(435855.470,82232700)):
    origin = Obj(idcode='yard')
    task = Obj(exists=False,iscancelled=False)
    job = Obj(macro='fighter',task=task,orderedAt=stamp,startSignal=False,ambiguous=False,paid=price,
              ticket=False,buildCancelled=False,constructionHull=None)
    fighter = Obj(dock=Obj(container=origin),macro='fighter',iswreck=False,
                  build=Obj(exists=False),isplayerowned=True,spawntime=stamp,isoperational=True)
    def valid():
        context = dict(origin=origin,shipAtYard=fighter,j=job,candidate=fighter)
        return all(guard(g,**context) for g in (yard_gate,identity,cache))
    assert valid()
    for key,value in [('dock',Obj(container=None)),('macro','other'),('iswreck',True),
                      ('isplayerowned',False),('spawntime',stamp+.001),('isoperational',False),
                      ('build',Obj(exists=True))]:
        before = getattr(fighter,key)
        setattr(fighter,key,value)
        assert not valid()
        setattr(fighter,key,before)
    assert guard(duplicate,candidate=fighter,shipAtYard=Obj(id=2))
    other = Obj(builtShip=fighter,constructionHull=None,originYard=None)
    assert guard(conflict,j=job,otherJob=other,candidate=fighter,origin=origin)
    job.ambiguous=True
    assert not valid()
    job.ambiguous=False
    task.exists=True
    task.iscancelled=True
    assert guard(release,j=job) and guard(grace,j=job) and not valid()
    task.iscancelled=False
    assert not valid()
    fighter.spawntime += 23
    fighter.build=task
    assert valid()
    task.exists=False
    job.buildCancelled=True
    assert not guard(grace,j=job) and not guard(recovery,j=job)
print('PASS paid and internal yard reconciliation, cancellation, competing claims and unrelated ships')

cancel_review = release.findall('do_if')[2]
assert cancel_review.get('value') == 'not $j.$ticket? and @$j.$buildCancelled'
assert cancel_review.find('.//include_actions') is None
assert cancel_review.find('.//create_order') is None
assert cancel_review.find(".//set_value[@name='$j.$builtShip']") is None
assert cancel_review.find('do_if/write_to_logbook/../continue') is not None

# Waiting several minutes in the queue is different from clock jitter at spawn.
window = yard_gate.find('do_elseif')
overlap = claim.find('do_for_each/do_if/do_if')
job.orderedAt=100
job.task=Obj(exists=False)
job.startSignal=True
start=600
fighter.spawntime=start
assert not guard(identity,j=job,shipAtYard=fighter,start=start)
for stamp,ok in ((99,False),(594.9,False),(595,True),(601.2,True),(605,True),(605.1,False)):
    fighter.spawntime=stamp
    for gate in (window,overlap):
        exp=gate.get('value').replace(' ge ',' >= ').replace(' le ',' <= ').replace('5s','5')
        assert guard(ET.Element('check',value=exp),j=job,otherJob=job,start=start,otherStart=start,
                     shipAtYard=fighter,candidate=fighter)==ok
assert window.find("do_if/set_value[@name='$graceConflict']") is not None
assert outer_gate.find("do_if/do_if[@value='$graceConflict']/set_value[@name='$j.$ambiguous']") is not None
assert 'event_player_build_started' in ET.tostring(doc.find(".//cue[@name='BuildStarted']"),encoding='unicode')
print('PASS queued start, bounded clock grace, overlapping windows and duplicate hulls')

p.mode='Prefer'
new.commander=None
acting=None
new.orders.count=0
j.reconciled=True
gap=False
assert stage() == 'Group filled'
gap=True
assert stage() == 'Join'
new.orders.count=1
assert stage() == 'Awaiting idle ship'
print('PASS reassignment race and explicit player priority')
