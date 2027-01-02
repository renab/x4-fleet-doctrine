"""Check the movement ownership expression and combat offer data boundaries."""
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
combat = ET.parse(root / "md/JFD_Combat.xml")
guard, = [n for n in combat.iter("do_if") if n.get("value", "").startswith("($closingStep and ")]
assert [(n.get("name"), n.get("exact")) for n in guard] == [("$valid","false"), ("$job","null")]
# Evaluate the expression actually shipped. The XML schema accepts unmatched parentheses.
expr = guard.get("value").replace("@", "").replace("$job.", "").replace("$", "")
expr = compile(expr.replace("60s","60").replace("45s","45"), "<screen ownership>", "eval")
for closing, returning, kind, timeout, boost, response in product(
        (False,True), (False,True), ("MoveWait","Attack"), (None,45,60,90), (False,True), (False,True)):
    rejected = eval(expr, {"__builtins__":{}}, dict(closingStep=closing, returning=returning,
                    id=kind, timeout=timeout, noboost=boost, noattackresponse=response))
    assert rejected == ((closing and not (timeout==60 and boost and response)) or
                        (returning and not (kind=="MoveWait" and timeout==45)))

ui = "player.entity.$JFD_Offers"
ledger = "player.entity.$JFD_ResupplyOffers"
watch = ET.parse(root / "md/JFD_Resupply.xml")
trade = ET.parse(root / "aiscripts/trade.find.commander.xml")
groups = ET.parse(root / "md/JFD_Groups.xml")
for tree in (watch,trade):
    assert ui not in ET.tostring(tree.getroot(), encoding="unicode")
for tree in (combat,groups):
    assert ledger not in ET.tostring(tree.getroot(), encoding="unicode")
assert groups.find(f".//set_value[@name='{ui}']").get("exact") == "''"
assert combat.find(f".//set_value[@name='{ui}']").get("exact") == "$offers"
assert ledger+".keys.count" in watch.find(".//conditions/check_value").get("value")
actions = watch.find(".//actions")
init, = [n for n in actions.findall("do_if") if n.find(f"set_value[@name='{ledger}']") is not None]
assert init.get("value")==f"not {ledger}? or typeof {ledger} != datatype.table"
assert init[0].get("exact")=="table[]"
book = actions.find("set_value[@name='$book']")
assert book.get("exact")==ledger and list(actions).index(init)<list(actions).index(book)
assert trade.find(".//do_for_each[@name='$jfdWare']").get("in")==ledger+".{$homebase}"
assert any("not @$manualwarebasket.count" in n.get("value","") and
           ledger+".{$homebase}.keys.count" in n.get("value","") for n in trade.iter("do_if"))
# Old buys without a saved handle remain external to our ledger and reduce demand.
assert watch.find(".//find_buy_offer[@result='$buys']").get("buyer")=="$aux"
assert watch.find(".//do_if[@value='$ware and @$ours.{$ware} != $trade']/set_value[@name='$covered.{$ware}']") is not None
assert any(
    "- @$covered.{$ware}" in n.get("exact","") for n in watch.findall(".//set_value[@name='$qty']"))
print("PASS screen guard truth table, UI isolation, offer persistence and trader handoff")
