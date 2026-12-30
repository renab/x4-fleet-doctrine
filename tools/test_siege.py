"""Offline contracts for the commander, actual XML band math and motion gates."""
from pathlib import Path
from xml.etree import ElementTree as ET
import math
import re

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
ai = ET.parse(root / "aiscripts/order.jfd.siege.xml")
md = ET.parse(root / "md/JFD_Combat.xml")
movement = ET.parse(root / "aiscripts/move.attack.object.capital.xml")
order = ai.find("order")
assert order.get("id") == "JFDSiege" and order.get("category") == "combat"
assert order.find("params/param[@name='primarytarget']/input_param").get("value") == "[class.station]"
assert order.find("params/param[@name='standoff']").get("default") == "20"
assert not any(n.tag in ("cancel_order", "cancel_orders", "create_order", "set_turret_targets") for n in ai.iter())
gate = ai.find(".//do_while").get("value")
for guard in ("$leader.orders.count == 1", "$leader.order == $mission", "$leader.hasrelation.enemy", "$leader.mayattack", "$primarytarget.sector == $leader.sector", "player.occupiedship"):
    assert guard in gate
move = ai.find(".//move_to")
assert move.get("travel") == move.get("boost") == "false" and move.find("interrupt_after_time") is not None
assert ai.find(".//do_while/wait") is not None
wing = md.find(".//library[@name='CombatWing']")
station = next(n for n in wing.iter("do_if") if n.get("value","").startswith("$siege and @$target.isoperational"))
for test in ("$contacts.indexof", "not $nearThreat", "not $recall", "$escort.mayattack", "$stationClear", "$outer + $leash", "$JFD_SiegeReady.{4} gt player.age", "not $target.turrets.operational.count"):
    assert test in station.get("value"), test
assert "!= assignment.bombardment" in wing.find(".//set_value[@name='$siege']").get("exact")
guns = ET.tostring(station.find("do_for_each"), encoding="unicode")
assert "$gun.bboxdistanceto.{$escort} - $gun.maxfirerange - $buffer - 1000m" in guns
assert "$gunMargin le [$escort.maxspeed * 5m,500m].max" in guns
assert "$safetyInner" not in guns and "not @$gun.module.isoperational" in guns
assert "$gun.bboxdistanceto.{$leader} - $gun.maxfirerange - 6km" in ai.find(".//set_value[@name='$margin']").get("exact")
assert "$gunGap gt 0m" in ai.find(".//set_value[@name='this.$JFD_SiegeReady']").get("exact")
assert any("$gap lt $inner" in n.get("value","") and "$gap gt $outer" in n.get("value","") for n in wing.iter("do_if"))
assert any("$job.$minrange" in n.get("value","") and "$job.$secondarytargets" in n.get("value","") for n in wing.iter("do_if"))
assert any("$oldRange" in n.get("value","") and "$job.$destination" in n.get("value","") for n in wing.iter("do_if"))
step = md.find(".//library[@name='RangeStep']")
assert "$stationClear" in step.find(".//set_value[@name='$legSize']").get("exact")
assert "$leash" in step.find(".//set_value[@name='$rangePost']").get("exact")
for hook in [n for n in movement.findall("add") if "$JFD_Band" in ET.tostring(n,encoding="unicode")]:
    cond = next(n.get("value") for n in hook.iter("do_if") if "$JFD_Band" in n.get("value",""))
    for guard in ("this.ship.order == this.$JFD_Band.{1}", "this.ship.orders.count == 1", "this.ship.commander.order == this.$JFD_Band.{9}", "this.ship.subordinategroupid", "$JFD_Session", "player.occupiedship", "$target == this.$JFD_Band.{2}", "$checkrelation"):
        assert guard in cond
assert movement.find(".//set_value[@name='$minrange']").get("exact") == "this.$JFD_Band.{3}"
assert movement.find(".//set_value[@name='$maxrange']").get("exact") == "this.$JFD_Band.{4}"
assert movement.find(".//create_position[@name='$pos'][@object='this.ship']") is not None

# Extract numeric factors from the authored expressions, fail on grammar changes.
band = next(n for n in wing.iter("do_if") if n.get("value","").startswith("$batteryMode == 'SiegeBattery' or"))
inner = float(re.search(r"then ([0-9.]+)f", band[0].get("exact"))[1]) * 19000
outer = float(re.search(r"\* ([0-9.]+)f", band[1].get("exact"))[1]) * 19000
risk = next(n for n in wing.iter("set_value") if n.get("exact","").startswith("$inner + ($outer - $inner)"))
careful = inner + (outer-inner)*float(risk.get("exact").split()[-1].rstrip("f"))
assert (round(inner),round(careful),round(outer)) == (16720,17404,18240)
def clearance(guns, speed=100, buffer=1500):
    return min((distance-reach-buffer-1000 for distance,reach in guns), default=1e6) - max(speed*5,500)
assert clearance([(22500,18000),(15000,10000)]) == 1500
assert clearance([(21000,18000)]) == 0
assert clearance([(21001,18000)]) > 0
assert clearance([(22500,18000),(12999,10000)]) < 0
assert clearance([(21300,18000)], speed=300) < 0
assert clearance([(22500,18000)], buffer=4000) < 0
assert clearance([(math.hypot(18240,4900),18000)]) < 0
assert clearance([]) > 0
for start in (16500, 17350, 18000, 18241, 21500, 23500):
    gap = start
    for _ in range(6):
        if careful <= gap <= outer:
            break
        error = gap - (careful+outer)/2
        gap -= math.copysign(min(2000,abs(error)),error)
        assert abs(20000 - gap) < 4700
    assert careful <= gap <= outer
print("PASS Siege Station authority, Deleo range, conservative clearance and bounded corrections")
