"""Exercise the XML predicates over repeated recovery cycles."""
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from test_corvette_lasers import base, evaluate, permits, attack

folder = base/'fleet_doctrine'/'aiscripts'
path = folder/'order.kaelith.privateer.xml'
src = path.read_text(encoding='utf8')
doc = ET.fromstring(src)


def expr(name):
    node = doc.findall(".//set_value[@name='$"+name+"']")
    return node[-1].get('exact')


def pause(hull, shield, prior=True, clock=0, now=1, capacity=True, at_floor=True, **flags):
    env = {'$target.hullpercentage':hull, '$target.maxshield':capacity,
           '$target.shieldpercentage':shield, '@$bailProgress.$recovering':prior,
           '@$bailProgress.$atFloor':at_floor,
           '$target.pilot.$nextcapturechance?':bool(clock),
           '$target.pilot.$nextcapturechance':clock, 'player.age':now,
           '$critical':False, '$pulseHit':False, '$askNow':False,
           '@$shot.exists':False, '@$opening':False}
    env.update(flags)
    for key in ('belowHull','recovering','enterRecovery','crossedFloor','cooling','shieldWait','pauseFire'):
        env['$'+key] = evaluate(expr(key), env)
    return env['$pauseFire']


assert pause(45, 80, prior=False)
assert not pause(46, 8)
assert pause(38, 14.99)
assert pause(38, 50, at_floor=False)
assert pause(20, 0, capacity=False)
for flag in ('$critical','$askNow','$pulseHit'):
    assert pause(31, 19, **{flag:True})
for hp in (45, 38, 37.5, 20):
    for n in range(1, 121):
        clock = n*60
        assert pause(hp, 16, clock=clock, now=clock)
        assert pause(hp, 6, clock=clock, now=clock+1)
        assert not pause(hp, 15, clock=clock, now=clock+2)
    case = {'$primarytarget.hullpercentage':hp, '$primarytarget.shieldpercentage':15,
            '$jfdFloor':max(38,hp), '$jfdShot.$disablehullpercentagethreshold':hp,
            '@$jfdPilot.$renabRecoveryOrder':attack}
    assert permits(case)
    for k, v in [('@$jfdPilot.$renabRecoveryOrder','wrong'), ('$primarytarget.maxshield',False),
                 ('$primarytarget.shieldpercentage',14), ('$jfdGunner.subordinategroupdockoverride',True),
                 ('$jfdGunner.orders.count',2), ('@$jfdSpentShot',attack)]:
        assert not permits({**case, k:v}), k

assert 'Bailout stalled' not in src and 'Bailout hull limit' not in src
assert '$bailProgress.$time' not in src
assert src.count('$bailProgress.$abandonedAt + 10min') == 2
assert 'name="$target.pilot.$nextcapturechance"' not in src
assert '@$shadow.$job.exists' in expr('checkHold')
assert 'renabCourse' in expr('shadowOwned') and 'orders.count == 1' in expr('shadowOwned')
assert doc.find(".//actions[@name='JFD_ReleaseAll']/include_interrupt_actions[@ref='JFD_EndShadow']") is not None
assert 'order="$shadow.$job"' in src and '$guardAttack" exact="$shadow.$job"' in src
assert 'not $raider.subordinategroupdockoverride' in expr('flightSafe')

with ZipFile(base/'Fleet-Doctrine-1.77.zip') as old:
    def before(p):
        return ET.fromstring(old.read(p.relative_to(base).as_posix()))

    def conditions(tree):
        guard = tree.find(".//actions[@name='JFD_MaintainInterdiction']")
        return [x.get('value') for x in guard.iter('do_if')]
    assert conditions(before(path)) == conditions(doc)
    for kind in ('fighter','medium'):
        p = folder/f'fight.attack.object.{kind}.xml'
        patch = ET.parse(p).getroot()
        for a, b in zip(before(p), patch, strict=True):
            assert a.attrib == b.attrib
            if 'missiles=' in a.get('sel',''):
                assert ET.tostring(a) == ET.tostring(b)
        safety, = [x.get('value') for x in patch.iter('do_if')
                   if 'or ($target.hullpercentage le 45' in x.get('value','')]
        env = {'@$target.pilot':True, '$target.isownerless':False, '$target.isplayerowned':False,
               '$target.assigneddock':False, '$target.dock':False, '$target.hullpercentage':34,
               '@this.assignedcontrolled.pilot.$renabRecoveryOrder':attack,
               'this.assignedcontrolled.order':attack, '$target.maxshield':True,
               '$target.shieldpercentage':16, '@$target.order.state':'active',
               'orderstate.critical':'critical', '$target.pilot.$nextcapturechance?':True,
               '$target.pilot.$nextcapturechance':10, 'player.age':11}
        assert not evaluate(safety,env)
        for k,v in [('player.age',10),('$target.shieldpercentage',14),('$target.maxshield',False),
                    ('this.assignedcontrolled.order','manual'),('$target.assigneddock',True)]:
            assert evaluate(safety,{**env,k:v}), k
        assert any(n.get('exact','').startswith('if $target.maxshield then 0 else')
                   for n in patch.findall(".//set_value[@name='$renabBudget']"))
print('PASS: repeated shield recovery, no active timer, owned solo movement, fire and range guards')
