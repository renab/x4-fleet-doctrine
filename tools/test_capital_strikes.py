"""Offline checks of the shipped Close CAP planner and pass lifecycle."""
from itertools import product
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
doc = ET.parse(root / "md/JFD_Combat.xml")
groups = ET.parse(root / "md/JFD_Groups.xml")
plan, pick, wing = [doc.find(f".//library[@name='{n}']") for n in
                    ("PlanCapitalCAP", "ChooseCapitalCAP", "CombatWing")]


def guards(tree, prefix):
    return next(x.get("value") for x in tree.iter("do_if") if x.get("value").startswith(prefix))


def exact(tree, name):
    return next(x.get("exact") for x in tree.iter("set_value") if x.get("name") == name)


def requires(s, *parts):
    for part in parts:
        assert part in s, part


# A reserve can answer only a recent aggressor within its own laser range.
requires(exact(pick, "$recentGuns"), "not $onDeck", "lastattacktime ge 0s", "lastattacktime + 6s gt player.age", "lastattacker.exists")
requires(exact(pick, "$returnFire"), "$recentGuns", "$escort.lastattacker == $capitalFoe", "$escort.lastattacker.container == $capitalFoe", "$gapToGun le $escort.maxcombatrange.lasers.all")
assert guards(pick, "not $returnFire and $runPool") == "not $returnFire and $runPool.$sent ge $runLimit"
exposure = guards(pick, "not $returnFire and $capitalFoe")
assert exposure == "not $returnFire and $capitalFoe.maxcombatrange.all gt 0m and ($safeOnly or (not $commit and not $insideGuns))"
for armed, safe, commit, exposed, hit in product((False, True), repeat=5):
    blocked = not hit and armed and (safe or (not commit and not exposed))
    assert (not blocked) == (hit or not armed or (not safe and (commit or exposed)))
requires(exact(pick, "$insideGuns"), "$gapToGun le", "$onDeck", "$primarytarget == $parentShip")
requires(guards(pick, "$capitalFoe.bboxdistanceto"), "$localBand", "$stationClear",
         "$renabHold", "$renabPrizes", "boardingoperation")
requires(guards(pick, "$batteryShip !="), "$capitalFoe", "$escort", "$buffer")
requires(guards(pick, "$runPool and"), "not $target", "not $recall", "not $rescueRun",
         "$relief", "$recoveringFleets", "$JFD_RunAfter", "$slotData.{6}")
requires(guards(plan, "$offer.{3}"), "$JFD_Session", "$unit.pilot", "$unit.commander",
         "subordinategroupdockoverride", "$unit.hasorderloop", "player.controlled",
         "player.occupiedship", "$unit.shieldpercentage", "$unit.hullpercentage", "$relief")
requires(guards(plan, "not ((not $unit.orders.count"), "$unit.order == $offer.{8}",
         "$unit.nextorder == $offer.{8}", "$unit.order == $unit.defaultorder")
assert exact(plan, "$pool") == "$runPools.{$base}.{$offer.{5}}"
assert exact(pick, "$runLimit") == "if $capitalMode == 'FullCAP' then $runPool.$total else ($runPool.$total * 3 / 4)i"
assert guards(pick, "$runPool.$sent") == "$runPool.$sent lt $runLimit or $recentGuns"
assert wing.find(".//set_value[@name='$runPool.$sent'][@operation='add']") is not None
for size in range(1, 301):
    slots = size * 3 // 4
    assert size - slots == (size + 3) // 4
    assert slots <= size * .75
assert [n*3//4 for n in (1,2,4,5,8,11,12)] == [0,1,3,3,6,8,9]
ready = next(x.get("exact") for x in wing.iter("set_value") if x.get("name") == "$runReady" and x.get("exact") != "false")
requires(ready, "'CAP'", "'FightersOnly'", "'DirectCAP'", "$manualOnly", "$boardWatch",
         "$recovering", "$low", "$postDeck", "$JFD_Task", "KaelithPrivateer")
requires(guards(wing, "$oldCapital and ("), "$JFD_CapPass.{1} != $job", "$minrange", "$pursuedistance", "$secondarytargets")
requires(exact(wing, "$urgentCover"), "$oldCapital", "not $target.iscapitalship")
assert exact(wing, "$escort.pilot.$JFD_CapPass").endswith("player.age + 45s]")
assert "player.age + 12s" in exact(wing, "$escort.pilot.$JFD_CapPass.{4}")
assert exact(wing, "$escort.pilot.$JFD_RunAfter") == "player.age + 12s"
assert not any(x.tag in ("create_order", "cancel_order") for t in (plan, pick) for x in t.iter())
xml = ET.tostring(wing, encoding="unicode")
assert xml.index('name="$target" exact="$rescueTarget"') < xml.index('ref="ChooseCapitalCAP"') < xml.index('name="$target" exact="$airTarget"')
requires(xml, "not $capitalRun and not $recall", "$evadeRadius", "$clearStep", "$SubTargetPref")
assert exact(doc,"$capitalMode").endswith("else 'OpportunisticCAP'")
cfg = ET.tostring(groups.getroot(), encoding="unicode")
requires(cfg, "$capitalEdit", "$prior.{35}", "$c.{25}", "$row.{35}", "$strikeRow.{35}", "$JFD_CAPCapital")
print("PASS Close CAP allocation, protection, precedence, timers, reserve movement and settings")
