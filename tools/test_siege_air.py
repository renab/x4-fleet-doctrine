"""Check the shipped siege air planner and its integration with native jobs."""
from pathlib import Path
from xml.etree import ElementTree as ET
import re

doc = ET.parse(Path(__file__).resolve().parents[1] / 'fleet_doctrine/md/JFD_Combat.xml')
parent = {c: p for p in doc.iter() for c in p}
budget = doc.find(".//library[@name='SiegeAirBudget']")
wing = doc.find(".//library[@name='CombatWing']")
offer = doc.find(".//library[@name='SiegeAirOffer']")


def expr(tree, key):
    return tree.find(f".//set_value[@name='${key}']").get('exact')


def guard(tree, prefix):
    return next(n.get('value') for n in tree.iter() if n.get('value', '').startswith(prefix))


def require(value, *terms):
    for term in terms:
        assert term in value, (term, value)


def percent(name):
    curve = expr(budget, name)
    assert curve.endswith('.{$airTier + 1}')
    return list(map(int, curve[1:curve.index(']')].split(',')))


cap, bomb = percent('airPercent'), percent('bombPercent')
assert cap == [0, 25, 50, 75, 90] and bomb == [0, 0, 25, 50, 75]
rules = re.findall(r'if (.*?) then (\d) else ', expr(budget, 'airTier'))
assert len(rules) == 4
assert expr(budget, 'airSlots') == '[0,($airCAP * $airPercent / 100)i - $airLoan].max'
assert expr(budget, 'bombSlots') == 'if $bombPercent and $airStrike then [1,($airStrike * $bombPercent / 100)i].max else 0'
assert budget.find(".//do_if[@value='$airRescue']/set_value").get('exact') == '[$airPercent,50].min'


def plan(support, danger, fighters=20, bombers=12, rescue=False, away=0):
    tier = 0
    for rule, value in rules:
        condition = rule.replace('$airSupport', 'support').replace('$airDanger', 'danger').replace(' ge ', ' >= ')
        if eval(condition, {'__builtins__': {}}, dict(support=support, danger=danger)):
            tier = int(value)
            break
    limit = min(cap[tier], 50) if rescue else cap[tier]
    return max(0, fighters * limit // 100 - away), (max(1, bombers * bomb[tier] // 100) if bomb[tier] and bombers else 0)


assert [plan(40, d) for d in [41, 40, 20, 10, 0]] == [(0, 0), (5, 0), (10, 3), (15, 6), (18, 9)]
assert plan(40, 10, 1, 1) == (0, 1)
assert plan(40, 0, 0, 0) == (0, 0)
for size in range(1, 64):
    for away in range(size // 2 + 1):
        assert plan(40, 0, size, rescue=True, away=away)[0] + away <= size // 2
        assert plan(40, 0, size)[0] < size

gate = parent[doc.find(".//include_actions[@ref='SiegeAirOffer']")].get('value')
require(gate, '$valid', '$siegeRoot', 'not $recovering', 'not $denySiege', 'not $manualOnly',
        'not $escort.subordinategroupdockoverride', 'not $escort.hasorderloop', '$postDeck',
        "$capRule != 'DirectCAP'", "$airStrikeMode == 'FleetAttack'", "$airStrikeMode == 'Autonomous'",
        "$airStrikeMode == 'Auto' and $siegeRoot == $parentShip", '$escort.ammostorage.missile.count')
assert "'Manual'" not in gate
require(guard(offer, '@$airReady'), '$airOrder', '$airTarget', 'gt player.age', 'mayattack',
        '$airTarget.canbeattacked', '$airRadius', 'not $escort.travel.active')
require(guard(wing, '$airPermit and'), 'not $nearThreat', 'not $rescueRun', 'not $oldRescue',
        '$contacts.indexof.{$airTarget}', '$fewest ge 1', 'not $urgent', 'not $boardWatch')
require(expr(offer, 'airPermit'), '$relief', 'WingWatch.$rescues')
require(guard(wing, '$oldAir and ('), '$JFD_AirJob', '$job.$minrange', '$job.$pursuedistance',
        '$job.$checkrelation', '$job.$allowothertargets', '$job.$secondarytargets')
require(expr(wing, 'airLeg'), 'bboxdistanceto', '$inner')
assert wing.find(".//set_value[@name='$canFire'][@exact='($aggressive or $airLeg lt $stationClear) and (not $safeOnly or not $target.turrets.operational.count)']") is not None
for key in ('cap', 'bomb'):
    assert wing.find(f".//set_value[@name='$airPlan.${key}'][@operation='subtract']") is not None
assert not budget.findall('.//create_order') and not offer.findall('.//cancel_order')
assert len([n for n in wing.iter('create_order') if n.get('id') == "'Attack'"]) == 1
print('PASS siege threat tiers, progressive recall, rescue reserve, engagement and ownership gates')
