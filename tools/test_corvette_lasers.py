"""Exercise the XML laser gate against the ORN-747 / WXE-157 case, offline."""
import ast
import re
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

base = Path(__file__).resolve().parents[1]
path = 'fleet_doctrine/aiscripts/fight.attack.object.medium.xml'
doc = ET.parse(base/path).getroot()
hook, brake = list(doc)[-2:]
assert "attention[@min='visible']" in hook.get('sel')
assert "@$primarytarget.canbeattacked" in hook.get('sel')
assert "[@name='$preferredtarget' and @exact='null']" in hook.get('sel')
assert hook.get('pos') == 'after'
shot, = hook.iter('shoot_at')
assert shot.attrib == dict(object='this.assignedcontrolled', target='$primarytarget',
                           fixedtarget='true', missiles='false')
assert brake.find('.//event_object_attacked_object').get('object') == 'this.assignedcontrolled'
assert brake.find('.//stop_shooting') is not None
assert hook.find('.//stop_shooting') is not None
for node in (hook, brake):
    assert not any(n.tag in ('apply_attackstrength', 'set_relation_boost', 'set_order_failed',
                             'cancel_order', 'wait', 'set_turret_targets') for n in node.iter())
    assert all(n.get('name').startswith('$jfd') for n in node.iter('set_value'))

# Only the off-screen recovery gate may differ in the pre-1.77 hooks.
with ZipFile(base/'Fleet-Doctrine-1.76.zip') as old:
    before = ET.fromstring(old.read(path))
    assert len(doc) == len(before)+2
    for n, original in zip(doc, before):
        current = ET.tostring(n).strip()
        prior = ET.tostring(original).strip()
        if n.find(".//set_value[@name='$renabBudget']") is not None:
            current = current.replace(b"($target.hullpercentage le 45 and (@this.assignedcontrolled.pilot.$renabRecoveryOrder != this.assignedcontrolled.order or not $target.maxshield or $target.shieldpercentage lt 15))", b"$target.hullpercentage le 38")
        assert current == prior
    for rel in ('aiscripts/order.fight.attack.object.xml',
                'md/renab_boarding.xml'):
        current = (base/'fleet_doctrine'/rel).read_bytes()
        previous = old.read('fleet_doctrine/'+rel)
        if rel.startswith("md/"):
            # test_abandonment checks the new focus and retry scope separately.
            def outside_focus(raw):
                start, rest = raw.split(b'<library name="RenabAssignFocus">')
                return start + rest.split(b'</library>', 1)[1]
            current = outside_focus(current).replace(b'player.age + (if $staging then 1s else 4s)', b'player.age + 4s')
            previous = outside_focus(previous)
        assert current == previous

# Substitute object properties into the actual gate. Keep the evaluator limited
# to literal comparisons, boolean logic and the ordered if/then/else expression.
def evaluate(expr, values):
    while expr.startswith('if '):
        cond, rest = expr[3:].split(' then ', 1)
        yes, no = rest.split(' else ', 1)
        expr = yes if evaluate(cond, values) else no
    tokens = re.compile('|'.join(re.escape(k) for k in sorted(values, key=len, reverse=True)))
    expr = tokens.sub(lambda m: repr(values[m.group()]), expr)
    for word, op in [('gt','>'),('ge','>='),('lt','<'),('le','<=')]:
        expr = expr.replace(' '+word+' ', ' '+op+' ')
    tree = ast.parse(expr, mode='eval')
    allowed = (ast.Expression, ast.BoolOp, ast.Compare, ast.Constant, ast.Eq, ast.NotEq,
               ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.UnaryOp, ast.Not, ast.Or, ast.And)
    assert all(isinstance(n, allowed) for n in ast.walk(tree)), expr
    return eval(compile(tree, 'laser guard', 'eval'), {'__builtins__': {}})

actor, leader, attack, prize = 'ORN-747', 'FSV-708', '40158', 'WXE-157'
state = {
    'this.assignedcontrolled': actor, 'this.assignedcontrolled.type': 'corvette',
    'shiptype.corvette': 'corvette', 'player.controlled': 'other', 'player.occupiedship': 'other',
    'this.assignedcontrolled.order': attack, '@this.assignedcontrolled.pilot.$renabDryOrder': attack,
    'this.assignedcontrolled.pilot.$renabBailOrder': attack, '$jfdShot': attack,
    '$jfdShot.id': 'Attack', '$jfdGunner.orders.count': 1, '@$jfdShot.$primarytarget': prize,
    '$primarytarget': prize, '@$jfdPilot.$renabPass': attack, '$jfdLeader': leader,
    '$jfdLeader.defaultorder': '2ac1', '@$jfdPilot.$renabCaptain': '2ac1',
    '$jfdLeader.order': '2ac1', '@$jfdLeader.defaultorder.id': 'KaelithPrivateer',
    '$jfdGunner.sector': 'Uyter', '$primarytarget.sector': 'Uyter', '$jfdLeader.sector': 'Uyter',
    '@$jfdPilot.$renabPassArea': 'Uyter', '$primarytarget.trueowner': 'twinsuns',
    '$primarytarget.owner': 'twinsuns', '@$jfdPilot.$renabPassOwner': 'twinsuns',
    '$jfdGunner.dps.lasers.all': 1, '$jfdGunner.maxcombatrange.lasers.all': 6417.6,
    '$jfdGunner.bboxdistanceto.{$primarytarget}': 4637, '0m': 0,
    '$primarytarget.hullpercentage': 100, '$primarytarget.shieldpercentage': 60,
    '@$primarytarget.order.state': 'started', 'orderstate.critical': 'critical',
    '$primarytarget.pilot.$nextcapturechance': 0, 'player.age': 126931.385,
    '@$jfdSpentShot': None, '$jfdFloor': 74,
}
for term in """this.assignedcontrolled.isplayerowned @this.assignedcontrolled.pilot.$renabBailOrder.exists
@$jfdShot.$disable @$jfdLeader.isoperational $jfdLeader.isplayerowned $jfdGunner.isoperational
@$primarytarget.isoperational $primarytarget.isclass.ship_m $disabletargets.indexof.{$primarytarget}
$primarytarget.iscapturable $primarytarget.pilot $primarytarget.canbeattacked $primarytarget.isinliveview
$jfdGunner.cansee.{$primarytarget} $jfdPilot.mayattack.{$primarytarget} $primarytarget.maxshield""".split():
    state[term] = True
for term in """@$jfdPilot.$renabBlocked @$jfdPilot.$renabCancelled @$jfdLeader.defaultorder.$survey
$jfdGunner.dock $jfdGunner.assigneddock $jfdGunner.subordinategroupdockoverride $jfdGunner.hasorderloop
$jfdGunner.boardingoperation @$jfdPilot.$renabRepairJob.exists $jfdGunner.travel.active $jfdGunner.travel.charging
$primarytarget.isclass.ship_s $primarytarget.isownerless $primarytarget.isplayerowned
$primarytarget.pilot.ismissionactor $primarytarget.ismission $primarytarget.isinvulnerable
$primarytarget.isindestructible $primarytarget.dock $primarytarget.assigneddock
$primarytarget.boardingoperations.count $primarytarget.zone.isclass.highway $primarytarget.pilot.$nextcapturechance?""".split():
    state[term] = False

def permits(changes=None):
    env = dict(state, **(changes or {}))
    env.setdefault('@$jfdPilot.$renabRecoveryOrder', None)
    env.setdefault('$jfdShot.$disablehullpercentagethreshold', env['$jfdFloor'])
    if not evaluate(hook.find('do_if').get('value'), env):
        return False
    for prop in hook.iter('set_value'):
        name = prop.get('name')
        if name.startswith('$jfdBail'):
            env[name] = evaluate(prop.get('exact'), env)
            if not env[name]:
                return False
    return env['$jfdBailReady']

assert permits()
assert permits({'$primarytarget.isclass.ship_m':False, '$primarytarget.isclass.ship_s':True})
for key, value in state.items():
    if type(value) is bool and key not in ('$primarytarget.isclass.ship_s', '$primarytarget.maxshield',
                                            '$primarytarget.pilot.$nextcapturechance?'):
        assert not permits({key:not value}), key
for key, value in [('this.assignedcontrolled.type','fighter'), ('player.controlled', actor),
                   ('player.occupiedship',actor), ('$jfdGunner.orders.count',2),
                   ('@this.assignedcontrolled.pilot.$renabDryOrder','manual'),
                   ('@$jfdShot.$primarytarget','another'), ('@$jfdPilot.$renabPassOwner','other'),
                   ('@$jfdLeader.defaultorder.id','Escort'), ('$primarytarget.sector','Hapes'),
                   ('$jfdGunner.bboxdistanceto.{$primarytarget}',6418),
                   ('@$primarytarget.order.state','critical'), ('@$jfdSpentShot',attack)]:
    assert not permits({key:value}), key
for delta in (-1,0,1):
    assert permits({'$primarytarget.pilot.$nextcapturechance?':True,
                    '$primarytarget.pilot.$nextcapturechance':state['player.age']+delta}) == (delta < 0)
for hp, shield, floor, result in [(100,60,90,True),(90,80,90,False),(98,30,90,False),
                                  (38,19,38,False),(64,7,64,False),(64,8,64,True),
                                  (64,18,65,False),(75,0,74,True)]:
    assert permits({'$primarytarget.hullpercentage':hp, '$primarytarget.shieldpercentage':shield,
                    '$jfdFloor':floor}) == result
assert permits({'$primarytarget.hullpercentage':60, '$primarytarget.maxshield':False, '$jfdFloor':59.75})
stop = brake.findall('.//check_value')[-1].get('value')
for hp, shield, floor, opening, result in [(100,65,74,True,False),(74.9,50,74,True,True),
        (96,30,90,True,True),(90,60,90,True,True),(64,35,64,False,False),
        (64,19,64,False,True),(38,45,38,False,True)]:
    assert evaluate(stop, {'event.param.isownerless':False,'event.param.isplayerowned':False,
        'event.param.pilot':True,'event.param.hullpercentage':hp,'event.param.shieldpercentage':shield,
        'event.param.maxshield':True, '$jfdOpeningBurst':opening, '$jfdFloor':floor,
        '@event.param.pilot.$nextcapturechance':0, 'player.age':126931}) == result
print("PASS: Dominion visible laser gate, order isolation, impact brakes, cooldown and 1.76 parity")
