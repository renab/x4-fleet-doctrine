"""Exercise shipped wing predicates with Kessel distances and synthetic battery overlap."""
from pathlib import Path
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parents[1] / "fleet_doctrine"
doc = ET.parse(base / 'md/JFD_Combat.xml')
wing = doc.find(".//library[@name='CombatWing']")
parents = {n: p for p in doc.iter() for n in p}


def expr(tree, name):
    return tree.find(f".//set_value[@name='${name}']").get('exact')


def translate(s, replacements):
    for old, new in replacements.items():
        assert old in s, old
        s = s.replace(old, new)
    assert '$' not in s and '@' not in s
    return compile(s.replace(' ge ', ' >= ').replace(' gt ', ' > ').replace(' le ', ' <= ').replace(' lt ', ' < '), 'MD', 'eval')


def run(rule, **values):
    return eval(rule, {'__builtins__': {}}, values)


mode = translate(expr(doc, 'wingExposure'), {'@$row.{24}': 'choice', '$policy': 'policy'})
for policy in ('Strike', 'CAP'):
    assert run(mode, policy=policy, choice='GuardWing')
    assert run(mode, policy=policy, choice='CommitWing')
    assert not run(mode, policy=policy, choice='CautiousWing')
assert not run(mode, policy='Artillery', choice='GuardWing')
assert "'GuardWing'" in expr(doc, 'waveEnabled')
assert 'CautiousWing' in (base / 'md/JFD_Groups.xml').read_text(encoding='utf8')
active = translate(expr(wing, 'aggressive'), {
    '$commit': 'commit', '$variant': 'role', '$boardWatch': 'boarding', '$safeOnly': 'safe'})
for role in ('CAP', 'Strike'):
    for boarding in (False, True):
        for safe in (False, True):
            assert run(active, role=role, boarding=boarding, safe=safe, commit=True) == (not boarding and not safe)
for name in ('localRecall', 'leash'):
    assert expr(wing, name).startswith('if $fleetPatrol then 15km else ')
assert "!= 'DirectCAP'" in expr(wing, 'fleetPatrol') and 'ge 1.0f' in expr(wing, 'fleetPatrol')
exposure = translate(expr(wing, 'exposed'), {
    '$aggressive': 'active', '$nearThreat': 'capital', '$closeDefence': 'close',
    '$intruder.distanceto.{$escort}': 'distance', '$stationClear': 'clearance',
    '$intruder.bboxdistanceto.{$escort}': 'distance', '$candidateBand': 'radius',
    '$reach': 'reach', '0.86f': '0.86'})
for distance in (4276, 11496, 10212, 5161, 3833, 3346, 3729, 2921, 2264, 18000):
    for active in (False, True):
        blocked = run(exposure, active=active, capital=True, close=False, clearance=-2000,
                      distance=distance, radius=15000, reach=2500)
        assert blocked == (not active or distance > 17150)
post = doc.find(".//set_value[@name='$combatPosts.{$prior.{2}}']")
checks = parents[post].get('value') + parents[parents[post]].get('value')
for term in ('45s', '60s', '260s', '$prior.{34} == $prior.{4}', '$prior.{2}.order == $prior.{4}',
             'orders.count == 1', 'JFD_Session', 'distanceto.{$prior.{5}} le 1m'):
    assert term in checks
assert 'not $ownPost' in expr(wing, 'recall')
assert 'not $recovering' in next(n.get('value') for n in wing.iter('do_if') if n.get('value').startswith('$airRun and $reach'))
assert '$victim.toplevelcommander == $fleetKey' in expr(wing, 'fleetAttack')
assert '$fleetCoverage' in expr(wing, 'priorityContact')
assert any('not $needScreen' in n.get('value') and n.find("set_value[@name='$target'][@exact='null']") is not None for n in wing.iter('do_if'))
assert not doc.find(".//library[@name='SiegeAirBudget']").findall(".//do_for_each[@name='$airGun']")
air = doc.find(".//library[@name='SiegeAirOffer']/actions/do_if").get('value')
for term in ('$airReady.{3} or', '$airReady.{5}', '$airReady.{4} gt player.age', '$airOrder',
             'not $safeOnly', '$escort.mayattack', 'not $airTarget.isplayerowned'):
    assert term in air
ai = ET.parse(base / 'aiscripts/order.jfd.siege.xml')
assert expr(ai,'wingReady') == 'not $blocked'
assert any(n.get('exact','').endswith('player.age + 8s,$wingReady]') for n in ai.iter('set_value'))
print('PASS Kessel range and exposure, fleet coverage, orders, station and boarding guards')
