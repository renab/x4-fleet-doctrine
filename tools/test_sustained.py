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
for guard in ("$assistants.count lt 2", "$target.maxshield * 0.06", "$target.maxshield * 0.20",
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

def pressure(helpers, start, end, guns=2500, available=True):
    # CSS-1 VCE-650, 75,000 hull and 113,123 shields. DPS is illustrative.
    loss = start - end
    if end <= 0.30 * 113123:
        return 0
    if loss >= 0.20 * 113123:
        return max(0, helpers - 1)
    if (available and loss < 0.06 * 113123 and end > 0.40 * 113123 and
            helpers < 2 and (helpers + 2) * guns <= min(75000 * 0.12, end / 4)):
        return helpers + 1
    return helpers

assert pressure(0, 91752, 91752) == 1
assert pressure(1, 91752, 95000) == 2
assert pressure(2, 95000, 95000) == 2
assert pressure(2, 95000, 68000) == 1
assert pressure(1, 68000, 32000) == 0
assert pressure(0, 91752, 91752, available=False) == 0
assert pressure(0, 91752, 91752, guns=5000) == 0
print("PASS: hold ownership, expiry, save compatibility and shield support model")
