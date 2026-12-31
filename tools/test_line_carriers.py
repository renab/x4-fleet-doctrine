"""Verify the movement override against the actual attack and group contracts."""
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
combat = ET.parse(root / "md/JFD_Combat.xml")
wing = combat.find(".//library[@name='CombatWing']")
key = "$escort.pilot.$JFD_LineCarrier"
issue, = combat.findall(f".//set_value[@name='{key}']")
owner = next(n for n in wing.iter("do_if") if issue in list(n))
assert "$variant == 'Line'" in owner.get("value")
assert "$escort.type == shiptype.carrier" in owner.get("value")
parent = next(n for n in wing.iter() if owner in list(n))
attack, = [n for n in list(parent)[:list(parent).index(owner)] if n.tag == "create_order"]
assert attack.tag == "create_order" and attack.get("id") == "'Attack'"
assert attack.get("name") == "$job"
assert attack.find("param[@name='maintaindistance']").get("value") == "false"
assert issue.get("exact") == "[$job,$target,$parentShip,player.entity.$JFD_Session,$slotData.{19},$slotData.{6},$parentShip.order,$native,$inner,$outer]"
cleanup, = [n for n in combat.iter("do_if") if n.find(f"remove_value[@name='{key}']") is not None]
for term in ("not $valid", "$policy != 'Line'", "$slotData.{4} !=", "$parentShip.order !="):
    assert term in cleanup.get("value")

movement = ET.parse(root / "aiscripts/move.attack.object.capital.xml")
hook, = [n for n in movement.findall("add") if "$jfdLineOverride" in ET.tostring(n, encoding="unicode")]
assert hook.get("pos") == "before" and "$iscarrier" in hook.get("sel")
restore, checks = list(hook)
assert restore.get("value") == "@$jfdLineOverride"
assert [(x.get("name"), x.get("exact")) for x in restore] == [
    ("$iscarrier","true"), ("$jfdLineOverride","false")]
# Require each guard on the path to the actual movement change.
ancestors = {child: n for n in checks.iter() for child in n}
node, = checks.findall(".//set_value[@name='$iscarrier']")
assert node.get("exact") == "false"
guards = []
while node in ancestors:
    node = ancestors[node]
    if node.tag == "do_if":
        guards.append(node.get("value"))
path = " ".join(guards)
for term in ("this.ship.order == this.$JFD_LineCarrier.{1}", "this.ship.orders.count == 1",
             "this.ship.order.id == 'Attack'", "not this.ship.hasorderloop",
             "this.ship != player.controlled", "this.ship != player.occupiedship",
             "not this.ship.subordinategroupdockoverride", "this.ship.isplayerowned",
             "this.ship.type == shiptype.carrier", "this.ship.dps.lasers.all gt 0 or this.ship.dps.turrets.all gt 0",
             "this.ship.assignment == assignment.attack or this.ship.assignment == assignment.defence",
             "this.ship.commander.order == this.$JFD_LineCarrier.{7}", "this.ship.mayattack.{$target}",
             "$target == @this.ship.order.$primarytarget", "$jfdLineGroup.{4}.indexof.{this.ship}",
             "$jfdLineGroup.{7} == this.$JFD_LineCarrier.{6}", "$jfdLineGroup.{9} == 'Line'",
             "$JFD_Enabled == 1", "$JFD_Session", "$minrange", "$maxrange"):
    assert term in path, term
assert "assignment.supplyfleet" not in path
assert {n.tag for n in hook.iter()} <= {"add","do_if","set_value","do_for_each","break"}
assert {n.get("name") for n in hook.iter("set_value")} == {"$iscarrier","$jfdLineOverride"}
print("PASS Battle Line ticket, ownership, manual order and supply exclusions, native restoration")
