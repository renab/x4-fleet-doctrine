"""Offline controller checks. These do not simulate X4 weapon accuracy or AI scheduling."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

repo = Path(__file__).resolve().parents[1]
fd = repo / "fleet_doctrine"
ai = fd / "aiscripts/order.kaelith.privateer.xml"
tree = ET.parse(ai)
source = ai.read_text(encoding="utf8")
hold = tree.find(".//actions[@name='JFD_MaintainInterdiction']")
rules = ET.tostring(hold, encoding="unicode")
for guard in ("$guardPilot.order == $guardJob", "$guardPilot.orders.count == 1",
              "$guardPilot != player.controlled", "$guardPilot != player.occupiedship",
              "not $guardPilot.subordinategroupdockoverride", "$guardPilot.cansee.{$target}",
              "$guardPilot.bboxdistanceto.{$target} le $guardPilot.maxcombatrange.lasers.all",
              "$guardPilot.dps.lasers.all gt 0", "$guardJob.$primarytarget == $target",
              "$heldOrder == $lead.defaultorder", "$guardPrize == $target",
              "$renabCourse == $guardJob", "not $survey", "not $cooling",
              "player.age + 3s", "player.age + 5s"):
    assert guard in rules, guard
assert len(hold.findall(".//apply_influencelist")) == 1
assert not hold.findall(".//create_order")
md = (fd / "md/renab_boarding.xml").read_text(encoding="utf8")
stage = md.split("During pre-boarding suppression")[1].split("Keep Board")[0]
for term in ("not $committed", "$holdPilot.order == $run.$wingJobs.{$holdPilot}",
             "$holdPilot.bboxdistanceto.{$target} le $holdPilot.maxcombatrange.lasers.all",
             "not $holdPilot.subordinategroupdockoverride", "player.age + 3s"):
    assert term in stage, term

def blocking(doc):
    return [(e.tag, e.get("name")) for e in doc.iter() if e.tag in
            ("wait", "move_to", "move_undock", "run_script", "label", "wait_for_event")]

with ZipFile(repo / "Fleet-Doctrine-1.72.zip") as z:
    before = blocking(ET.fromstring(z.read(ai.relative_to(repo).as_posix())))
    assert blocking(tree)[:len(before)] == before

balance = source.split('<label name="balanceShieldFire"/>')[1].split("</attention>")[0]
for guard in ("$massOpening", "$queueCover", "$replacePower",
              "$fresh.subordinategroupdockoverride", "$fresh.assigneddock",
              "$JFD_MissionCandidates", "lib.jfd.task", "not $aidGranted",
              "$risk gt", "$reserve lt", "$target.maxhull * 0.12", "$target.shield / 4",
              'name="disablehullpercentagethreshold" value="90"', "$renabBailOrder"):
    assert guard in balance, guard
assert 'ref="JFD_ReleaseAll"' in source.split('<actions name="RenabStandDown">')[1].split('</actions>')[0]
assert tree.find(".//on_abort/include_interrupt_actions[@ref='RenabStandDown']") is not None
assert 'cancel_order order="$aid.$job"' in source
assert "$target.shieldpercentage gt 30" in source

# A 5 s initial hit, followed by range-limited refreshes and normal expiry.
def model(eligible):
    due, expires, hits = 3, 5, []
    for tick in range(16):
        if due <= tick < expires and eligible(tick):
            due, expires = tick + 3, tick + 5
            hits.append(tick)
    return hits, expires

assert model(lambda t: True) == ([3, 6, 9, 12, 15], 20)
assert model(lambda t: t < 7) == ([3, 6], 11)
assert model(lambda t: t >= 5) == ([], 5)
assert model(lambda t: t != 3)[0][0] == 4

# Model a 75k hull CSS-1 with illustrative laser + turret DPS.
assert "$assistants.count lt" not in balance and "$drain" not in balance
limit = "[$target.maxhull * 0.12, $target.shield / 4].min"
assert balance.count(limit) >= 4 and "$battery + $mate.dps.lasers.all" in source
assert "$target.shieldpercentage gt 40" in source and "$target.hullpercentage le 90" in balance
assert balance.index('ref="JFD_ReleaseAssist"') < balance.index('ref="JFD_SendTail"') < balance.index('name="$aidJob"')
assert "$aid.$since + 8s" in balance and "$battery - $oldPower + $replacePower" in balance
assert "$wingman.bboxdistanceto.{$target} gt $wingman.maxcombatrange.lasers.all" in balance
assert "$gunner != $run.$point and $assignedAim == $aim and $choices.count gt 1" in md
assert "$motors.count and $weapons.count and not $escaping" in md

def pressure(shield, helpers, candidates, hull=100):
    if shield <= .30 * 113123 or hull <= 90:
        return []
    if shield <= .40 * 113123:
        helpers = helpers[:1]
    active = []
    for power in helpers + (candidates if shield > .40 * 113123 else []):
        if 1500 + sum(active) + power <= min(75000 * .12, shield / 4):
            active.append(power)
    return active

opening = pressure(113123, [], [1500]*9)
assert opening == [1500]*5
assert pressure(41000, [1500], [1500]*4) == [1500]
assert pressure(34000, opening, []) == [1500]
assert "$target.shieldpercentage le 40 and $aiIndex gt 1" in source
from test_corvette_lasers import evaluate
mass = tree.find(".//set_value[@name='$massOpening']").get("exact")
for shield, owned, friendly, expected in [(41, True, True, True), (40, True, True, False),
                                          (90, False, True, False), (95, True, False, False)]:
    assert evaluate(mass, {"$target.shieldpercentage":shield, "$canAssist":owned,
                          "$target.lastattacktime":42, "$started":20, "$friendlyHit":friendly}) == expected
swap, = [n.get("value") for n in tree.iter("do_if") if "$battery - $oldPower" in n.get("value", "")]
for replacement, remaining, blocked in [(1500, 90000, False), (1501, 90000, True),
                                         (1500, 35000, True), (1250, 35000, False)]:
    assert evaluate(swap, {"$battery - $oldPower + $replacePower":9000-1500+replacement,
                           limit:min(9000, remaining/4)}) == blocked
assert pressure(32000, opening, []) == []
assert pressure(113123, opening, [], hull=90) == []
assert pressure(113123, [], [7600]) == []
print("PASS: interdiction expiry, save compatibility, opening fire, rotation and taper")
