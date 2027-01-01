"""Offline regression for the two confirmed losses in the beacon engagement."""
from pathlib import Path
from xml.etree import ElementTree as ET
from types import SimpleNamespace as Obj

md = ET.parse(Path(__file__).resolve().parents[1] / "fleet_doctrine/md/JFD_Replacements.xml")
for name, event, source, method in [
    ("Loss", "event_player_owned_destroyed", "event.param", "event.param3"),
    ("Killed", "event_object_destroyed", "event.object", "event.param2"),
]:
    cue = md.find(f".//cue[@name='{name}']")
    assert cue.find("conditions/" + event) is not None
    condition = cue.find("conditions/check_value").get("value")
    for kind in ("removed", "collected"):
        assert f"{method} != killmethod.{kind}" in condition
    assert cue.find("actions/set_value").get("exact") == source
    assert cue.find("actions/include_actions").get("ref") == "QueueLoss"
assert md.find(".//cue[@name='Load']//include_actions[@ref='Roster']") is not None
for cue in ('Load', 'Watch', 'Configure'):
    assert md.find(f".//cue[@name='{cue}']//include_actions[@ref='FleetDefaults']") is not None
defaults = md.find(".//library[@name='FleetDefaults']")
members = defaults.find(".//do_for_each[@in='$flag.allsubordinates']")
assert members.find("set_value[@name='$parent']").get('exact') == '$member.commander'
assert members.find("set_value[@name='$gid']").get('exact') == '$member.subordinategroupid'
assert members.find("do_if[@value='$byGroup.{$groupKey}?']/continue") is not None
plan = members.find("set_value[@name='$policy']").get('exact')
for field in ('$cmd=$parent', '$slot=$gid', '$mode=$source.$mode', '$supplier=@$source.$supplier', '$inherited=$source'):
    assert field in plan
cleanup = defaults.find(".//do_for_each[@in='$db.$jobs'][@name='$pending']/do_if").get('value')
for field in ('not $pending.$ticket?', 'not $pending.$yardCode?', 'not $pending.$task?', '$pending.$paid'):
    assert field in cleanup
queue = md.find(".//library[@name='QueueLoss']/actions")
assert len(queue.findall(".//append_to_list[@name='$db.$jobs']")) == 1
assert queue.find(".//set_value[@name='$r.$role']") is None
assert not queue.findall(".//return")
live = queue.find("./do_if[@value='@$lost.exists']")
assert live.find("./set_value[@name='$alreadyQueued']").get('exact') == 'false'
duplicate = live.find("./do_for_each/do_if[@value='$pending.$code == $lost.idcode']")
assert duplicate.find("set_value[@name='$alreadyQueued']").get('exact') == 'true'
assert duplicate.find("break") is not None
unique = live.find("./do_if[@value='not $alreadyQueued']")
assert unique.find(".//append_to_list[@name='$db.$jobs']") is not None
assert queue.find(".//set_value[@name='$r.$queued']").get("exact") == "true"
assert queue.find(".//include_actions[@ref='RecordIncident']") is not None
assert not queue.findall(".//set_value[@name='$db.$losses.{$zone}']")
assert not queue.findall(".//build_ship")

# Evaluate the actual MD continue guards with a populated current or prior record.
guards = []
for branch in unique.findall("./do_for_each[@name='$p']/do_if"):
    if branch.find("continue") is None:
        continue
    expr = branch.get("value").replace("$r.$seen?", "r.seen is not None")
    expr = expr.replace("$p.$inherited?", "p.inherited").replace("$", "").replace("@", "").replace("12s", "12")
    for op, py in [(" gt ", " > "), (" le ", " <= ")]:
        expr = expr.replace(op, py)
    guards.append(compile(expr, "QueueLoss", "eval"))
assert len(guards) == 6
cmd = Obj(fleetunits=Obj(count=0))
p = Obj(cmd=cmd, inherited=None, slot=5, mode="Prefer")
currentPlan = p
player = Obj(age=0)
jobs = []
def notify(code, age=8, commander=None, slot=0, native=False, queued=False):
    if code in jobs:
        return False
    lost = Obj(idcode=code, commander=commander, subordinategroupid=slot,
               fleetunit=native, fleetunits=Obj(count=0))
    r = Obj(leader=cmd, slot=5, code=code, seen=player.age-age, queued=queued)
    interim = None
    context = dict(globals(), **locals())
    if any(eval(g, context) for g in guards):
        return False
    jobs.append(code)
    return True

for code, when in [("EOP-550", 299149.464), ("KKR-611", 299353.265)]:
    player.age = when
    assert notify(code)
    assert not notify(code)
assert not notify("stale", age=12.1)
assert not notify("moved", commander="other", slot=5)
assert not notify("group", commander=cmd, slot=4)
assert not notify("native", native=True)
assert not notify("duplicate", queued=True)
p.mode = "Off"
assert not notify("off")
assert len(jobs) == 2
p.mode = "Prefer"
root = Obj(isoperational=True, commander=None, fleetunits=Obj(count=0))
cmd.isoperational = True
cmd.toplevelcommander = root
p.inherited = Obj(cmd=root)
assert notify("inherited")
cmd.toplevelcommander = None
assert not notify("detached")
cmd.toplevelcommander = root
root.fleetunits.count = 1
assert not notify("native-root")
print("PASS destruction events, snapshot age, duplicate, transfer and replacement policy guards")

# During succession a fresh, confirmed promotion may change group numbering.
watch = md.find(".//library[@name='WatchSuccession']")
for cue in ('Load','Watch'):
    assert md.find(f".//cue[@name='{cue}']//include_actions[@ref='WatchSuccession']") is not None
for token in ('$unit.commander != $standIn', '$unit.assignment != $peer.{2}',
              '$host.$slot != $peer.{3}', '$host.$code != $flagJob.$code',
              '$record.$leader != $host.$cmd', '$record.$macro != $unit.macro',
              '$standIn.commander', '$standIn.fleetunit', '$byGroup.', 'not $knownPeer'):
    assert token in ET.tostring(watch,encoding='unicode')
assert not any(list(watch.iter(action)) for action in ('create_order','transfer_money','append_to_list'))
branch = unique.find(".//do_if[@value='$r.$interim?']/do_if")
condition = branch.get('value').replace('@','').replace('$','').replace('12s','12').replace(' gt ',' > ')
interim=Obj(isoperational=True,isplayerowned=True,commander=None,fleetunit=False,fleetunits=Obj(count=0))
cmd.isoperational=False
p.inherited=None
r=Obj(seen=player.age-10,interimSlot=2,leader=cmd,slot=5,code='capital',queued=False)
lost=Obj(commander=interim,subordinategroupid=2,idcode='capital',fleetunit=False,fleetunits=Obj(count=0))
def blocked():
    return bool(eval(condition) or any(eval(g,globals()) for g in guards))
assert not blocked()
lost.subordinategroupid=4
assert blocked()
lost.commander='reassigned'
assert blocked()
lost.commander=None
assert not blocked()
r.seen=player.age-13
assert blocked()
r.seen=player.age
interim.commander='another fleet'
assert blocked()
print('PASS verified interim commander, native renumbering, stale record and reassignment guards')
