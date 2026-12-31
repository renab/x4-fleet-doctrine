"""Exercise the Rescue CAP allocator and live gates without starting X4."""
from pathlib import Path
from collections import Counter
from xml.etree import ElementTree as ET

root = ET.parse(Path(__file__).resolve().parents[1] / "fleet_doctrine/md/JFD_Combat.xml")
plan = root.find(".//library[@name='PlanRescue']")
wing = root.find(".//library[@name='CombatWing']")
parent = {c: p for p in root.iter() for c in p}


def expression(section, name):
    return section.find(f".//set_value[@name='{name}']").get("exact")


def predicate(section, prefix):
    return next(n.get("value") for n in section.iter("do_if") if n.get("value").startswith(prefix))


def translate(text, mapping):
    for key, value in mapping.items():
        assert key in text, key
        text = text.replace(key, value)
    return compile(text.replace(" gt ", " > ").replace(" le ", " <= ").replace(" ge ", " >= "), "MD", "eval")


budget = translate(predicate(plan, "($pool.$sent"), {
    "$pool.$sent": "sent", "$pool.$total": "total", "$pool.$away": "out",
    "$away": "away", "@$covered.{$hunter}": "covered", "$pass": "wave"})
assert expression(plan, "$pool") == "$pools.{$fleet}.{$unit.sector}"
assert expression(plan, "$fleet") == "$unit.toplevelcommander"
assert root.find(".//sort_list[@list='$rescueBids']").get("sortbyvalue") == "loop.element.{4}"
assert plan.find(".//do_all[@counter='$pass']").get("exact") == "2"
assert not plan.findall(".//create_order") and not plan.findall(".//cancel_order")


def dispatch(total, bids, outside=()):
    chosen, counts, out = {}, Counter(), len(outside)
    for wave in (1, 2):
        for _, pilot, hunter in sorted(bids):
            if pilot in chosen:
                continue
            context = dict(total=total, sent=len(chosen), away=pilot in outside,
                           out=out, wave=wave, covered=counts[hunter])
            if eval(budget, {"__builtins__": {}}, context):
                continue
            chosen[pilot] = hunter
            counts[hunter] += 1
            out += pilot not in outside
    return chosen


for n in range(1, 32):
    offers = [(p, p, h) for p in range(n) for h in range(n)]
    result = dispatch(n, offers)
    assert len(result) == n // 2
    assert len(set(result.values())) == len(result)
    single = [(p, p, 1) for p in range(n)]
    assert len(dispatch(n, single)) == min(2, n // 2)
assert dispatch(5, [(4, 1, 1), (1, 2, 1), (2, 3, 1)]) == {2: 1, 3: 1}
assert dispatch(4, [(4, 2, 1), (5, 3, 1)], (0, 1)) == {}
assert dispatch(4, [(1, 0, 1), (4, 2, 1)], (0, 1)) == {0: 1}
assert dispatch(8, [(d, p, h) for d, p in enumerate(range(8)) for h in (1, 2)]) == {0: 1, 1: 2, 2: 1, 3: 2}

chase = translate(expression(wing, "$chase"), {
    "$rescueOpen": "opened", "$carrierThreat": "attacked", "$nearThreat": "unsafe", "$aggressive": "aggressive",
    "@$victim.isoperational": "alive", "$victim.dock": "docked",
    "$victim.sector == $parentShip.sector": "local", "$retreats.{$victim}?": "returning",
    "$retreats.{$victim}.{1} == $escort.toplevelcommander": "same_fleet",
    "$retreats.{$victim}.{2} == $victim.order": "same_job", "$victim.orders.count": "orders",
    "$intruder.isclass.[class.ship_s,class.ship_m]": "small",
    "$intruder.mayattack.{$victim}": "pursuit", "$escort.hasrelation.enemy.{$intruder}": "hostile",
    "$intruder.isownerless": "abandoned", "$intruder.distanceto.{$parentShip}": "hunter",
    "$victim.distanceto.{$parentShip}": "bomber", "20km": "20000",
    "@$escort.toplevelcommander.pilot.$renabPrizes.{$intruder} gt player.age": "protected"})
safe = dict(aggressive=False, opened=True, attacked=False, unsafe=False, alive=True, docked=False, local=True,
            returning=True, same_fleet=True, same_job=True, orders=1, small=True, pursuit=True,
            hostile=True, abandoned=False, hunter=20000, bomber=20000, protected=False)
assert eval(chase, {"__builtins__": {}}, safe)
assert eval(chase, {"__builtins__": {}}, dict(safe, aggressive=True, unsafe=True))
for field, value in safe.items():
    if field == "aggressive":
        continue
    bad = not value if isinstance(value, bool) else value + 1
    assert not eval(chase, {"__builtins__": {}}, {**safe, field: bad}), field

# X4 tables are keyed maps. A list-style count on the retreat map failed
# at runtime on every CAP review, even without a returning bomber.
assert '$retreats.count' not in ET.tostring(root.getroot(), encoding='unicode')
assert plan.find("./actions/set_value[@name='$hasRetreat']").get('exact') == 'false'
record = plan.find(".//set_value[@name='$retreats.{$bomber}']")
assert parent[record].find("set_value[@name='$hasRetreat']").get('exact') == 'true'
assert '$hasRetreat' in predicate(plan, '$hasRetreat and')
admit = expression(wing, "$rescueOpen")
assert '$hasRetreat' in admit
assert '$hasRetreat' in parent[wing.find(".//set_value[@name='$capReady.{$escort}']")].get('value')
for rule in ("not $boardWatch", "!= 'DirectCAP'", "$rangeScale ge 1.0f", "not $recall",
             "not $recovering", "not $escort.hasorderloop", "not $escort.travel.active"):
    assert rule in admit
assert "not $exposed" in parent[wing.find(".//append_to_list[@name='$rescueBids']")].get("value")
assert "$stationClear" in expression(wing, "$exposed")
assert "$oldRescue and $rescuePick then 20km" in expression(wing, "$recall")
assert "WingWatch.$rescues.{$escort} == $job" in expression(wing, "$oldRescue")
assert "not $unit.orders.count" in predicate(plan, "not ((not $unit.orders")
assert "$unit.nextorder == $ticket.{4}" in predicate(plan, "not ((not $unit.orders")
assert "$unit.subordinategroupdockoverride" in predicate(plan, "not $ready or")
assert "$hunter.order.$primarytarget != $bomber" in predicate(plan, "not $members.")
assert "not $boardWatch" in next(e.get("value") for e in wing.iter("do_elseif") if e.get("value").startswith("$oldRescue and"))
print("PASS Rescue CAP fleet budgets, distance, coverage, retreat, exposure, deck and player order gates")
