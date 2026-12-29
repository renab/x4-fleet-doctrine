"""Offline privateer flight contracts and a time-stepped Uyter handoff model."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import itertools

base = Path(__file__).resolve().parents[1]
path = "fleet_doctrine/aiscripts/order.kaelith.privateer.xml"
source = (base/path).read_text(encoding="utf8")
root = ET.fromstring(source)

def actions(name):
    return ET.tostring(root.find(f".//actions[@name='{name}']"), encoding="unicode")

def blocking(doc):
    return [(n.tag, n.get("name")) for n in doc.iter()
            if n.tag in ("wait", "move_to", "move_undock", "run_script", "label", "wait_for_event")]

with ZipFile(base/"Fleet-Doctrine-1.74.zip") as z:
    original = blocking(ET.fromstring(z.read(path)))
    assert blocking(root) == original + [('label','resumeCaptureTask'),('run_script',"'lib.jfd.task'")]

# Verify that the actual order logic never requires a minimum complement.
goal = actions("JFD_FlightGoal")
assert "dps.all le 0 then 2" in goal
assert "dps.turrets.all gt 0" in goal and "dps.all * 12 gt $flightPrize.maxhull * 0.15 then 4 else 3" in goal
assert source.count('ref="JFD_FlightGoal"') == 2
assert '$hasCorvette and $desiredFlight gt 2' in source
assert '$tails.count lt $coverGoal or 1 + $tails.count + $assistants.count lt $desiredFlight' in source
assert 'not $reinforce"><resume label="watch"' in source
assert 'not $aidGranted"><resume label="watch"' in source
assert '$sortie.count ge' not in source
assert "$recruitTail or $massOpening" in source
assert '$target.primarypurpose == purpose.trade' in source

def roster(dps, turrets, hull, available, corvette):
    goal = 2 if dps <= 0 else 4 if turrets and dps*12 > 0.15*hull else 3
    if corvette and goal > 2:
        goal -= 1
    return min(max(3, goal), available)  # M flight with two pursuit pilots

for dps, armed, n, corv in itertools.product((0, 100, 2000), (False, True), range(1, 7), (False, True)):
    result = roster(dps, armed, 75000, n, corv)
    assert 1 <= result <= min(4, n)
    if n == 1 or not dps:
        assert result == min(3, n)
assert roster(2000, True, 75000, 6, False) == 4
assert roster(2000, True, 75000, 6, True) == 3
assert roster(100, True, 75000, 6, False) == 3
assert roster(100, True, 75000, 6, True) == 3
assert "$flight.count == 1 and $routeCorvette" in source
assert "$candidate.type == shiptype.corvette and $scores.{$candidate}?" in source
assert "$target.isclass.ship_m and not $hasCorvette and $fresh.type == shiptype.corvette" in source
assert "not $recruitTail and not $hasCorvette and $target.isclass.ship_m" in source
assert "$recruitTail and $corvetteOnly and $fresh.type != shiptype.corvette" in source
assert '$rowM.$ship.bboxdistanceto.{$target} le $rowM.$ship.maxcombatrange.lasers.all' in source
assert 'name="$keepTail" exact="$rowM"' in source and '$tails.{$tailIndex} == $keepTail' in source
assert "not @$raider.pilot.$renabCancelled or (not $shot and @$pauseOwner == $raider)" in source
assert "$raider.pilot.$JFD_Task.{4} == $target" in source

def select_support(in_range, corvette, distance, shooter_close, has_tail=False):
    priority = 100 if in_range else 0
    if corvette:
        priority += 150 if (has_tail or shooter_close) else 40
    return priority - distance

# Close backup takes priority if the shooter is far away. A corvette can
# join later without recalling the existing fighter en route.
assert select_support(True, False, 2, False) > select_support(False, True, 25, False)
assert select_support(True, False, 2, True) < select_support(False, True, 25, True)
assert select_support(True, False, 2, False, True) < select_support(False, True, 25, False, True)

validate = actions("JFD_CheckTail")
for rule in ("$wingman.order == $tail.$job", "$wingman.orders.count == 1",
             "$wingman != player.occupiedship", "$wingman != player.controlled",
             "not $wingman.assigneddock", "not $wingman.subordinategroupdockoverride",
             "not $wingman.dock", "$wingman.commander == $lead", "$tail.$target == $target",
             "$wingman.cansee.{$target}", "$wingman.shieldpercentage ge 70",
             "$wingman.pilot.$renabCourse == $tail.$job", "$wingman.sector == $area",
             "$JFD_Task.{4} == $target", "$wingman.hull ge $wingman.maxhull"):
    assert rule in validate, rule
send = actions("JFD_SendTail")
assert "MoveWait" in send and "id=\"'Attack'\"" not in send
assert "not $wingman.orders.count" in send and "not $wingman.subordinategroupdockoverride" in send
plot = actions("JFD_PlotTail")
assert "hashazardousregionat" in plot and 'max="20km"' in plot and "get_safe_pos" in plot
assert "JFD_ReleaseTails" in actions("JFD_ReleaseAll")
assert "JFD_ReleaseTails" not in actions("JFD_ReleaseFire")
assert '$oldTail.$job' in actions("JFD_ReleaseTail")
assert 'JFD_ReleaseAll' in actions("RenabStandDown")
hold = actions("JFD_MaintainInterdiction")
assert "$guardRecord.$job == $guardJob" in hold
assert "$guardPilot.bboxdistanceto.{$target} le $guardPilot.maxcombatrange.lasers.all" in hold
assert "$guardPilot.order == $guardJob" in hold
safe = root.find(".//set_value[@name='$flightSafe']").get("exact")
assert 'not $critical' in safe and '$cooling' not in safe and '$shieldWait' not in safe
assert 'player.age ge $apartSince + 3s' in source and 'player.age + 8s' in source
assert 'player.age ge $aid.$since + 12s' in source and 'player.age + 24s' in source
assert '$target.maxhull * 0.12, $target.shield / 4' in source
assert '$swapRisk le' in actions("JFD_CheckRelief")
assert 'not $cooling and not $shieldWait and not $askNow and not $pulseHit' in source

# Model a breakaway after an initial interruption. A 3 s renewal requires
# a controlled ship within its own laser range even on the pilot's cooldown.
def hold_case(distance, recall=99, cooldown=False, spare=False):
    expires, renew, switched = 5, 3, False
    for t in range(1, 13):
        escort = (t < recall or spare) and distance <= 2500
        if not cooldown and escort:
            switched = True
        if t >= renew and t < expires and escort:
            renew, expires = t + 3, t + 5
    return expires, switched

assert hold_case(2282) == (17, True)  # sole escort can take over
assert hold_case(2282, recall=3, spare=True) == (17, True)
assert hold_case(2282, cooldown=True) == (17, False)
assert hold_case(2501) == (5, False)
assert hold_case(2282, recall=3) == (5, True)
assert hold_case(2282, recall=6) == (8, True)
print("PASS: coordinated flights, role guards, VIE-138 model and saved action sequence")
