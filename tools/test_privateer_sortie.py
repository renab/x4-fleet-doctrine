"""Offline checks of the privateer predicates and the Uyter formation."""
from pathlib import Path
from xml.etree import ElementTree as ET
import itertools

base = Path(__file__).resolve().parents[1] / 'fleet_doctrine'
ai = (base/'aiscripts/order.kaelith.privateer.xml').read_text(encoding='utf-8')
root = ET.fromstring(ai)
task = ET.parse(base/'aiscripts/lib.jfd.task.xml')
md = (base/'md/JFD_Combat.xml').read_text(encoding='utf-8')
idle = task.find(".//set_value[@name='$idlePrivateer']").get('exact')
# The publisher and receiver must agree on the idle branch.
published = idle.replace('$unit', '$pilotShip').replace('$offer', '$duty').replace('$leader', '$duty.{1}')
assert published in md
assert 'not $idlePrivateer' in task.find(".//cancel_order[@order='$offer.{4}']/..").get('value')
def check(expr, substitutions):
    for key in sorted(substitutions, key=len, reverse=True):
        expr = expr.replace(key, repr(substitutions[key]))
    # Only a boolean expression with literal values is expected.
    import ast
    tree = ast.parse(expr,mode='eval')
    assert all(isinstance(n,(ast.Expression,ast.BoolOp,ast.And,ast.Or,ast.Compare,ast.Eq,ast.UnaryOp,ast.Not,ast.Constant)) for n in ast.walk(tree)),expr
    return bool(eval(compile(tree,'predicate','eval'),{'__builtins__':{}}))

common = {'$leader.defaultorder.id':'KaelithPrivateer','@$offer.{4}.exists':False,
          '$unit.orders.count':0,'$unit.order == $unit.defaultorder':True,
          "['Escort','Follow'].indexof.{@$unit.order.id}":True,
          '@$unit.order.$target == $leader':True,'$unit.hasorderloop':False,
          '$unit.subordinategroupdockoverride':False,'$unit.boardingoperation':False,
          '@$unit.pilot.$renabRepairJob.exists':False}
for state,role in [('deck','CAP')]*12+[('pending','Heavy')]:
    case = {**common,'$offer.{3}':state,'$offer.{24}':role}
    assert check(idle,case)
    for k,v in common.items():
        assert not check(idle,{**case,k:'KaelithEnforce' if isinstance(v,str) else not v}),k

gate = next(n.get('value') for n in root.iter('do_if') if n.get('value','').startswith('@$sortiePlan and'))
for flags in itertools.product([False,True],repeat=7):
    assert check(gate,dict(zip(['@$sortiePlan','@$tracking','@$confirm','@$afterCut','$survey','$target','@$deckPool.count'],flags))) == (flags==(True,False,False,False,False,True,True))
for pilot in ('w','runner','escort'):
    for distance in ('20km','32km'):
        assert f'${pilot}.distanceto.{{$lead}} gt {distance}' not in ai
assert 'outside 20 km' not in ai
assert '$w.sector == $area' in ai and '$runner.sector != $area' in ai
assert '$runner.distanceto.{$mark} le 32km' in ai and '$c.dock or $c.assigneddock' in ai
assert '$sortie.count ge (if $target.primarypurpose == purpose.trade then $desiredFlight else 2)' in ai
goal = root.find(".//actions[@name='JFD_FlightGoal']/set_value[@name='$desiredFlight']").get("exact")
assert 'dps.all le 0 then 2' in goal and 'then 4 else 3' in goal
assert '$flight.count ge $desiredFlight' in ai and 'not $inDrive or $flight.count ge 2' in ai
launch = ai.split('<label name="rally"/>')[1].split('<resume label="assemble"/>')[0]
assert all(x in launch for x in ['$fighter.orders.count','$fighter.subordinategroupdockoverride',
    '$fighter.order != $fighter.defaultorder', 'id="\'Undock\'"', '$sortieChecking', 'label="sortieCheck"'])
assert 'cancel_order order="$fighter' not in launch
print('PASS: Uyter duty offers, idle guards, 128 launch conditions, recruitment, combat and reassembly checks')

# A sweep used to bypass assembly whenever dwell time expired. Check the
# actual XML branch predicates in both travel states and at waypoint dwell.
scan = ai.index('<label name="scan"/>')
assemble = ai.index('<label name="assemble"/>', scan)
radar = ai.index('<find_ship name="$contacts"', assemble)
release = ai.index('<set_value name="$sortie" exact="[]"/>', radar)
assert '<resume label="sweep"/>' not in ai[scan:radar]
assert '$lead.travel.' not in ai[assemble:radar]
assert '<set_value name="$area" exact="$lead.sector"/>' in ai[assemble:radar]
assert 'JFD_RadarSources' in ai[radar:release]
assert 'not $lead.isplayerowned' in ai[scan:assemble]
assert '$lead.order != $lead.defaultorder' in ai[assemble:radar]
brake = next(n for n in root.iter('do_if') if n.get('value','').startswith('($lead.travel.active or $lead.travel.charging) and $target'))
assert brake.find('stop_moving') is not None and brake.find('resume').get('label') == 'scan'
assert ai.index('name="$target" exact="$c"',radar) < ai.index(brake.get('value')) < release
sweep = next(n for n in root.iter('do_if') if n.find("resume[@label='sweep']") is not None and 'not $target' in n.get('value',''))
for active, charging, prize, survey, expired, stops in itertools.product([False,True],repeat=6):
    args = {'$lead.travel.active':active,'$lead.travel.charging':charging,
            '$target':prize,'$survey':survey,'player.age ge $depart':expired,'$stops.count':stops}
    assert check(brake.get('value'),args) == (prize and (active or charging) and not survey)
    assert check(sweep.get('value'),args) == (not prize and not survey and expired and stops)
movement = ai.split('<label name="sweep"/>')[1].split('<label name="advance"/>')[0]
assert '<interrupt_after_time time="4s"/>' in movement
assert 'name="$scanDelay" exact="100ms"' in movement
assert 'player.age + 45s' in movement and '$stalls lt 2' in movement
assert '<resume label="scan"/>' in movement and '<resume label="sweep"/>' not in movement
print('PASS: radar before waypoint movement, 64 travel and sweep decisions, braking and progress window')

# Immediate reassembly, then poll only if no safe airborne pairing has passed.
assert launch.index('<resume label="sortieCheck"/>') < launch.index('<wait exact="500ms"/>')
assert '<resume label="sortieWait"/>' not in launch
retry=next(n for n in root.iter('do_if') if n.get('value','').endswith('player.age lt $sortieUntil'))
assert retry.find(".//do_if[@value='@$launchJob.exists']/resume[@label='sortieWait']") is not None
for airborne,timeout in itertools.product([False,True],repeat=2):
    assert check(retry.get('value'),{'$target':airborne,'player.age lt $sortieUntil':not timeout}) == (not airborne and not timeout)
assert 'not @$sortieChecking and not @$confirm' in ai and 'exact="[$sortieMark]"' in ai
assert 'not $mark.iscapitalship and not $qualified.indexof.{$runner}' in ai
assert '$nearReserve ge $mark.dps.all * 4' in ai
print('PASS: immediate airborne handoff, bounded retries and local support')
