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
        if node.find('create_order') is not None:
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
assert stage() == 'Awaiting safe delivery'
new.orders.count = 1
assert stage() == 'Awaiting idle ship'
new.orders.count = 0
unsafe = False
assert stage() == 'Awaiting succession'
gate = lib('HandBack').find('do_if').get('value')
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
assert stage() == 'Awaiting safe delivery'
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
