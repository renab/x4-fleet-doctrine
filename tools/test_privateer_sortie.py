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
assert '$sortie.count ge 2' in ai
launch = ai.split('<label name="rally"/>')[1].split('<resume label="assemble"/>')[0]
assert all(x in launch for x in ['$fighter.orders.count','$fighter.subordinategroupdockoverride',
    '$fighter.order != $fighter.defaultorder', 'id="\'Undock\'"', '$launchJob.exists', 'player.age lt $sortieUntil'])
assert 'cancel_order order="$fighter' not in launch
print('PASS: Uyter duty offers, idle guards, 128 launch conditions, recruitment, combat and reassembly checks')
