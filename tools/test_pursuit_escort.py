"""Exercise saved BFF exit conditions and builder policy against the shipped XML."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from test_corvette_lasers import evaluate

repo = Path(__file__).resolve().parents[1]
script = "fleet_doctrine/aiscripts/order.kaelith.privateer.xml"
source = (repo / script).read_text(encoding="utf8")
ai = ET.fromstring(source)
with ZipFile(repo / "Fleet-Doctrine-1.80.zip") as z:
    previous = ET.fromstring(z.read(script))

def steps(root):
    return [(x.tag, x.get('name')) for x in root.iter()
            if x.tag in ('wait','move_to','move_undock','run_script','label','wait_for_event')]

def value(key):
    return ai.find(f".//set_value[@name='${key}']").get("exact")

assert steps(previous) == steps(ai)
def grant_terms(root):
    grant = root.find(".//set_value[@name='$canAssist']").get("exact")
    if "$supportSafe" in grant:
        grant = grant.replace("$supportSafe", root.find(".//set_value[@name='$supportSafe']").get("exact"))
    return sorted(grant.split(" and "))
assert grant_terms(previous) == grant_terms(ai)
for key in ("floor", "shieldWait", "pauseFire", "critical", "cooling", "recovering"):
    path = f".//set_value[@name='${key}']"
    assert [n.attrib for n in ai.findall(path)] == [n.attrib for n in previous.findall(path)]
for action in ("JFD_MaintainInterdiction", "JFD_CheckTail", "JFD_CheckRelief"):
    path = f".//actions[@name='{action}']"
    assert ET.tostring(ai.find(path)).strip() == ET.tostring(previous.find(path)).strip(), action

# A finished, unblocked, uncancelled native attack reverting to default Escort.
exit_state = {"$shot":True, "$shot.exists":False,
              "@$raider.pilot.$renabExit":"Native pursuit range exceeded",
              "@$raider.pilot.$renabCancelled":False, "@$raider.pilot.$renabBlocked":False,
              "$raider.orders.count":0, "$raider.order":"escort", "$raider.defaultorder":"escort",
              "['Escort','Follow'].indexof.{@$raider.order.id}":1}
# KMA-940 on NKF-663. Saved attack times and approximate gap, illustrative laser reach.
miss = {"$capital":False, "$pod":False, "@$raider.pilot.$renabPassArea":"Uyter",
        "$area":"Uyter", "@$raider.pilot.$renabPassOwner":"TST", "$owner":"TST",
        "$target.isinliveview":True, "$target.isownerless":False, "$target.isplayerowned":False,
        "$target.boardingoperations.count":0, "$target.lastattacktime":152357.095,
        "$fireafter":154090.898, "$raider.bboxdistanceto.{$target}":13000,
        "$raider.maxcombatrange.lasers.all":2500}

def recover(state, contact):
    missed = evaluate(value("missedPass"), {**state, **contact})
    return evaluate(value("recoverExit"), {**state, "$missedPass":missed})

finished = {**exit_state, "@$raider.pilot.$renabExit":"Native combat pass finished"}
for state in (exit_state, finished):
    assert recover(state, miss)
    for key in state:
        assert not recover({**state, key:not state[key]}, miss), key
    assert not recover({**state, "@$raider.pilot.$renabExit":"Native attack aborted"}, miss)
for key, change in (("$capital",True), ("$pod",True), ("$area","other"), ("$owner","other"),
                    ("$target.isinliveview",False), ("$target.isownerless",True),
                    ("$target.isplayerowned",True), ("$target.boardingoperations.count",1),
                    ("$target.lastattacktime",154090.898), ("$target.lastattacktime",154091),
                    ("$raider.bboxdistanceto.{$target}",2500)):
    assert not recover(finished, {**miss, key:change}), key

branch = ai.find(".//do_if[@value='$recoverExit or $breakingAway or $chasing']")
stop = branch.find("do_if").get("value")
assert branch.find("do_if/resume").get("label") == "withdraw"
for guard in ("$raider.subordinategroupdockoverride", "$raider.hasorderloop",
              "$raider.assigneddock", "$lead.orders.count", "$raider == player.controlled",
              "$target.ismission", "$target.zone.isclass.highway", "$raider.pilot.$renabRepairJob"):
    assert guard in stop
restore = branch.find("do_elseif").get("value")
laser = {"$raider.cansee.{$target}":True, "$raider.travel.active":False,
         "$raider.travel.charging":False, "$raider.bboxdistanceto.{$target}":817,
         "$raider.maxcombatrange.lasers.all":2500, "$target.travel.active":False,
         "$target.travel.charging":False}
for prize, gap in (("SCQ-309",42000), ("QXW-590",43000)):
    assert not evaluate(restore,{**laser, "$raider.bboxdistanceto.{$target}":gap}), prize
    assert evaluate(restore,laser)
    # Illustrative receding target. The rendezvous must be ahead of it.
    samples = ai.find(".//actions[@name='JFD_PredictPursuit']//do_for_each[@name='$stepTime']")
    seconds = next(t for t in map(int,samples.get('in').strip('[]').split(','))
                   if gap+3000*t <= 7500*max(0,t-7)+1000)
    assert seconds == 22
for k in laser:
    if k.endswith('all') or k.startswith('$raider.bbox'): continue
    assert not evaluate(restore,{**laser,k:not laser[k]})
assert ai.find(".//do_if[@value='$pauseFire or $chasing']/set_value[@name='$shot']").get("exact") == "null"
assert "($chasing and not $shot and $target.isinliveview)" in value("flightSafe")
assert "$pursuit and $covered" in source and "$closestTail != $pursuit" in source
assert "$tails.{$tailIndex} == $keepTail or $tails.{$tailIndex} == $pursuit" in source
assert '$tail == $pursuit"><continue/>' in source and '$tail == $pursuit or (' in source
assert 'name="$pursuit" exact="$tail"' in source
assert '$massOpening and $pursuit and' in source

param = ai.find(".//param[@name='builderpriority']")
assert param.get("default") == "3" and param.find("patch").attrib == {"sinceversion":"8","value":"3"}
assert ai.get("version") == "8"
labels = ET.parse(repo / "fleet_doctrine/t/0001.xml")
assert "Builder priority" in labels.find(".//page[@id='794617']/t[@id='16']").text
for key, ship in (("rank","$c"), ("priority","$hulk")):
    env = {ship+".primarypurpose":"build", ship+".type":"builder", "shiptype.builder":"builder",
           "$builderpriority":3, "$rank0":4, "$rank1":5, "$rank2":1, "$rank3":0,
           **{"purpose."+k:k for k in ("build","trade","mine","fight")}}
    assert evaluate(value(key),env) == 3
    assert evaluate(value(key),{**env, "$builderpriority":0}) == 0
    for role, rank in (("trade",4),("mine",5),("fight",1),("other",0),("build",3)):
        assert evaluate(value(key),{**env, ship+".type":"other",ship+".primarypurpose":role}) == rank
assert "($large and $c.isclass.ship_l) or ($extra and $c.isclass.ship_xl)" in source
print("PASS: BFF range recovery, NKF-663 missed pass, reserved escort, save migration and builder priority")
