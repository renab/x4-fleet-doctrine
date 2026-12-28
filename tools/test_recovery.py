"""Offline threat checks for the shared derelict discovery and launch guard."""
from pathlib import Path
import xml.etree.ElementTree as ET

fd = Path(__file__).resolve().parents[1] / 'fleet_doctrine'
ai = ET.parse(fd / 'aiscripts/order.kaelith.privateer.xml')
md = ET.parse(fd / 'md/renab_boarding.xml')
check = ai.find(".//actions[@name='CheckDerelict']")
search = check.find(".//find_ship[@name='$claimContacts']")
assert search.get("isinliveview") == "true" and search.get("multiple") == "true"
assert search.find("match_relation_to") is None
assert search.find("match_distance").get("max") == "15km"
assert len(ai.findall(".//include_interrupt_actions[@ref='CheckDerelict']")) >= 2
terms = ET.tostring(check, encoding="unicode")
for rule in ("$contactShip.mayattack.{$claimMember}", "$contactShip.order.$primarytarget",
             "$claimMember.lastattacktime + 30s", "$claimMember.lastattacker",
             "$contactShip.dps.all le 0", "$contactShip.isplayerowned", "$contactShip.dock",
             "$lead.allsubordinates.clone", "$contactShip.trueowner == $claimOwner",
             "renabPendingPrize == $hulk", "renabPrizeUntil gt player.age",
             "$contactShip.bboxdistanceto.{$hulk} le $contactShip.maxcombatrange.all",
             "not $claimArea.hashazardousregionat", "not $hulk.people.count"):
    assert rule in terms, rule
assert ai.find(".//set_value[@name='this.$renabPrizeOwner']").get("exact") == "$owner"
assert md.find(".//set_value[@name='$lead.pilot.$renabPrizeOwner']").get("exact") == "$run.$owner"

def blocks(*, armed=True, active=True, targeted=False, authorized=False, hit_age=None,
           collision=False, faction="newrepublic", fresh=True, combat=True,
           relation=-0.05, in_range=True, escort=False):
    hit = hit_age is not None and 0 <= hit_age < 30 and not collision
    guard = fresh and faction == "tst" and (escort or (combat and relation <= -0.01 and in_range))
    return active and armed and (targeted or authorized or hit or guard)

assert not blocks()  # FVL-907 guarding its position near the former TST freighter
assert blocks(authorized=True)
assert blocks(targeted=True, relation=0)
assert blocks(hit_age=5)
assert not blocks(hit_age=5, collision=True)
assert not blocks(hit_age=30)
assert not blocks(armed=False, authorized=True)
assert not blocks(active=False, authorized=True)
assert blocks(faction="tst")
assert blocks(faction="tst", escort=True, in_range=False)
assert not blocks(faction="tst", in_range=False)
assert not blocks(faction="tst", fresh=False)
assert not blocks(faction="tst", combat=False)
assert not blocks(faction="tst", relation=0)
assert any(blocks(**c) for c in [dict(armed=False), {}, dict(targeted=True)])
print("PASS: recovery authorization, aggression, former guards and Pelta model")
