"""Offline checks for independent support and overlapping interdiction."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from test_corvette_lasers import evaluate

repo = Path(__file__).resolve().parents[1]
script = 'fleet_doctrine/aiscripts/order.kaelith.privateer.xml'
ai = ET.parse(repo / script).getroot()
with ZipFile(repo / 'Fleet-Doctrine-1.87.zip') as archive:
    prior = ET.fromstring(archive.read(script))

def expr(name):
    return ai.find(f".//set_value[@name='${name}']").get('exact')

def blocking(doc):
    return [(n.tag, n.get('name')) for n in doc.iter()
            if n.tag in ('wait','move_to','move_undock','run_script','label','wait_for_event')]

assert blocking(ai) == blocking(prior)
for key in ('JFD_MaintainInterdiction', 'JFD_CheckRelief', 'JFD_CheckTail', 'JFD_SendTail'):
    selector = f".//actions[@name='{key}']"
    assert ET.tostring(ai.find(selector)) == ET.tostring(prior.find(selector))
# A cancelled attack can leave the pilot on a verified non-firing course.
# The other ships retain their own jobs only during safe opening fire.
state = {'$supportSafe':True, '$chasing':True, '$pauseFire':False, '$recovering':False,
         '$shot':None, '@$pauseOwner':'KMA', '$raider':'KMA', '$shadowOwned':True,
         '$raider.orders.count':1, '$raider.order':'move', '$raider.defaultorder':'follow',
         '$target.shieldpercentage':78}
retain = expr('retainSupport')
assert evaluate(retain, state)
for key, value in [('$supportSafe',False), ('$chasing',False), ('$pauseFire',True),
                   ('$recovering',True), ('@$pauseOwner','other'), ('$shadowOwned',False),
                   ('$target.shieldpercentage',40)]:
    assert not evaluate(retain, {**state,key:value}), key
assert evaluate(retain, {**state, '$shadowOwned':False, '$raider.orders.count':0, '$raider.order':'follow'})
assert ai.find(".//do_if[@value='not $canAssist and not $retainSupport']/include_interrupt_actions").get('ref') == 'JFD_ReleaseFire'
for medium in (False, True):
    assert evaluate(expr('coverGoal'), {'$target.isclass.ship_m':medium}) == (2 if medium else 1)
# LMG-670. When the shooter drifts past laser reach, allow even the pursuit
# pilot to relieve it. Cooldown, safety and pilot ownership still take priority.
lost = {'$flightSafe':True,'@$shot.exists':False,'$shot':None,'$chasing':True,
        '@$pauseOwner':'KMA','$raider':'KMA','@$shadow.$job.exists':True,
        '$raider.order':'course','$shadow.$job':'course','@$raider.pilot.$renabCourse':'course',
        '$raider.bboxdistanceto.{$target}':3000,'$raider.maxcombatrange.lasers.all':2500}
assert evaluate(expr('needRelief'),lost)
for key,value in [('$flightSafe',False),('$raider.order','recall'),('@$pauseOwner','other'),
                  ('$raider.bboxdistanceto.{$target}',2500),('$chasing',False)]:
    assert not evaluate(expr('needRelief'),{**lost,key:value})
relief = ai.find(".//do_if[@value='$needRelief']")
gate = relief.find("do_if[2]").get('value')
for guard in ('not $cooling','not $shieldWait','not $askNow','not $pulseHit','not $pauseFire','not $recovering','player.age ge $fireafter'):
    assert guard in gate
scan = relief.find(".//do_for_each[@in='$tails']")
assert scan.find("include_interrupt_actions[@ref='JFD_CheckRelief']") is not None
assert '$wingman.maxcombatrange.lasers.all' in scan.find('do_if').get('value')
assert not any('$pursuit' in n.get('value','') for n in scan.findall('do_if'))
assert relief.find(".//remove_value[@name='$bailProgress.$pursuer']") is not None
assert ai.find(".//actions[@name='JFD_PlotTail']//include_interrupt_actions[@ref='JFD_PredictPursuit']/..").get('value') == '$wingman.bboxdistanceto.{$target} gt $wingman.maxcombatrange.lasers.all and $bailProgress?'
print('PASS flight continuity, manual override, safe relief, unchanged interdiction and save compatibility')
