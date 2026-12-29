"""Check the empire order wiring and exercise the actual selection guards."""
from pathlib import Path
from xml.etree import ElementTree as ET
from test_corvette_lasers import evaluate

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
ai = ET.parse(root / "aiscripts/order.renab.crew.xml")
md = ET.parse(root / "md/JFD_Crew.xml")
source = ET.tostring(md.getroot(), encoding="unicode")
order = ai.find("order")
assert order.get("infinite") == "true" and order.get("id") == "JFDCrew"
assert ai.find(".//signal_objects").get("param") == md.find(".//event_object_signalled").get("param")
params = {p.get("name"):p.get("default") for p in order.findall("params/param[@text]")}
assert params["budget"] == "1000" and params["marineshare"] == "50" and params["civilshare"] == "0"
labels = ET.parse(root / "t/0001.xml").find(".//page[@id='794617']")
for ref in [order.get("name"),order.get("description"),*[p.get("text") for p in order.findall("params/param[@text]")]]:
    assert labels.find("t[@id='%s']" % ref[1:-1].split(",")[1]) is not None
for name in params:
    assert "$o.$"+name in source
assert all(n.get("order") == "$job" for n in md.iter("cancel_order"))
assert all(n.get("object") == "$ship" for n in md.iter("create_order"))
assert not md.findall(".//cancel_orders")
def gate(prefix):
    expr, = [n.get("value") for n in md.iter("do_if") if n.get("value").startswith(prefix)]
    return expr
area = gate("($limited")
state = {"$limited":False, "$areas.indexof.{$c.sector}":0,
         "$o.$excluded.indexof.{$c.sector}":0, "$excludedShips.indexof.{$c}":0}
for kind in ("sectoractivity","sectortravel"):
    state["$c.sector.isblacklisted.{blacklisttype."+kind+"}.{blacklistgroup.civilian}.{$ship}"] = False
assert not evaluate(area,state)
allowed = {**state,"$limited":True,"$areas.indexof.{$c.sector}":7}
assert not evaluate(area,allowed)
assert evaluate(area,{**state,"$limited":True})
for key in list(state)[2:]:
    assert evaluate(area,{**allowed,key:True}), key
assert "$excludedShip.allsubordinates" in source
assert "$o.$excluded.indexof.{$station.sector}" in source
assert "not $o.$excluded.indexof.{$yard.sector}" in source
# Interpret the small subset of X4 conditionals used by the legacy slot import.
import itertools
import re
def migrate(expr, present):
    tokens = iter(re.findall(r"\$\w+|\w+|[][(),]",expr))
    def parse():
        token = next(tokens)
        if token == "(":
            result = parse()
            assert next(tokens) == ")"
            return result
        if token == "[":
            result = []
            for item in tokens:
                if item == "]": return result
                if item != ",": result.append(item)
        assert token == "if"
        test = next(tokens)
        assert next(tokens) == "then"
        yes = parse()
        assert next(tokens) == "else"
        no = parse()
        return yes if test in present else no
    result = parse()
    assert next(tokens,None) is None
    return result

for key, old, kind in [("serve",["$first","$second","$third"],"sector"),
                       ("excluded",["$avoid"],"sector"),("skipships",["$skip","$skipmore"],"object")]:
    item = order.find("params/param[@name='%s']" % key)
    assert params[key] == "[]" and item.get("type") == "list"
    assert item.find("input_param[@name='type']").get("value") == repr(kind)
    patch = item.find("patch[@sinceversion='2']").get("value")
    for mask in itertools.product([True,False],repeat=len(old)):
        present = [name for name,on in zip(old,mask) if on]
        assert migrate(patch,present)==present
handoff = gate("$ship.sector !=")
ready = {"$ship.sector":"A", "$dest.sector":"A","$ship.bboxdistanceto.{$dest}":5000,"5km":5000,
         "$ship.dock":False,"$ship.travel.active":False,"$dest.travel.active":False,
         "$ship.travel.charging":False,"$dest.travel.charging":False}
assert not evaluate(handoff,ready)
for key in ready:
    if key=="5km": continue
    assert evaluate(handoff,{**ready,key:5001 if "bbox" in key else True})
for token in ("$r.$spent", "$o.$budget * 1000Cr - $r.$spent", "($remaining / $price)i",
              "$n * $price + $totalFee gt $remaining", "$price * $hires.count", "$ship.dock.container != $yard",
              "$ship.defaultorder != $o", "$ship.order != $job", "$c.boardingoperation", "RenabMarineReturns",
              "$routes.{$other}.$dest == $c", "$ship.people.{$person}.istransferscheduled",
              "[$dest.people.free, $stock.$available].min", "$dest.people.capacity * $share", "$retained lt 5"):
    assert token in source, token
# Mixed crew and last-marine losses. New hires are service crew until handoff.
pool = md.find(".//set_value[@name='$pool']").get("exact")
for tech, marine, free, goal, aboard, expected in [
    (20,20,40,20,0,(15,20)),(5,10,6,0,0,(6,0)),(15,0,8,4,0,(4,4)),
    (5,0,10,10,0,(0,0)),(0,8,12,6,4,(1,2)),(12,1,2,5,7,(2,0))]:
    service, marines = max(0,tech-5), marine
    assigned = [0,0]
    for i in range(min(free,max(0,tech+marine-5))):
        want = i < max(0,goal-aboard)
        use = evaluate(pool, {"$wantMarine":want,"$stock.$marines.count":marines,
                       "$stock.$service.count":service,"$stock.$marines":1,"$stock.$service":0})
        if use: marines -= 1
        else: service -= 1
        assert min(service,marines) >= 0
        assigned[int(want)] += 1
    assert tuple(assigned)==expected
    assert marines + min(tech,5) >= 5
assert md.find(".//set_value[@name='$r.$spent'][@operation='add']").get("exact") == "$totalFee"
assert len(md.findall(".//transfer_money")) == 1
# Exercise the final pre-purchase check across races and against both caps.
check = gate("$n le 0")
for funds, spent, n, owned, deny in [(100,0,2,False,False), (99,0,2,False,True),
                                    (500,50,2,False,True), (0,100,2,True,False),
                                    (500,50,1,False,False), (500,0,0,True,True)]:
    env = {"$n":n, "$yard.isplayerowned":owned, "$n * $price + $totalFee":n*50+spent,
           "$n * $price + $reserve":n*50+500, "player.money":funds+500, "$remaining":100}
    assert evaluate(check,env) == deny
print("PASS empire shuttle registration, sector and fleet exclusions, travel guards, mixed roles and budget wiring")
