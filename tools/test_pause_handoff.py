"""Check the privateering, formation and transfer XML together using the Uyter pause."""
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from test_corvette_lasers import base, evaluate

fd = base/'fleet_doctrine'
ai = ET.parse(fd/'aiscripts/order.kaelith.privateer.xml')
md = ET.parse(fd/'md/JFD_Combat.xml')
task = ET.parse(fd/'aiscripts/lib.jfd.task.xml')


def expression(doc, name):
    node, = doc.findall(".//set_value[@name='$"+name+"']")
    return node.get('exact')


# BSG-270, game time 129507.378. The prior firing delay has already passed.
pause = {'$enterRecovery':False, '$crossedFloor':False, '$cooling':False,
         '$critical':False, '$shieldWait':False, '$pulseHit':False, '$askNow':False,
         '$belowHull':True, '@$shot.exists':False, '@$opening':True,
         'player.age':129507.378, '$fireafter':129486.848, '@$pauseOwner':'69f68',
         '$raider':'69f68', '@$shadow.$job.exists':False, '$recovering':False}


def holds(**flags):
    env = {'$chasing':False, **pause, **flags}
    env['$pauseFire'] = evaluate(expression(ai,'pauseFire'),env)
    return evaluate(expression(ai,'holdContact'), env)


for reason in ('$shieldWait','$cooling','$pulseHit','$askNow','$enterRecovery','$crossedFloor'):
    assert holds(**{reason:True})
    assert not holds(**{reason:True, '$critical':True})
assert holds(**{'@$shot.exists':True})
assert holds(**{'$fireafter':129508})
assert not holds()
assert holds(**{'$chasing':True})
assert not holds(**{'$chasing':True, '$critical':True})
assert not holds(**{'$fireafter':129508,'@$pauseOwner':None})

# MissionCandidates[Dominion] was list 140200, belonging to Vindication.
offer = {'@$pauseOffer.{4}.exists':True, '$pauseOffer.{4}':'c93a5',
         '$raider.order':'c93a5', '$pauseOffer.{1}':'69513', '$lead':'69513',
         '$pauseOffer.{2}':'69f68','$raider':'69f68', '$pauseOffer.{20}':9787762,
         '@player.entity.$JFD_Session':9787762,
         "['screen','watch','rejoin'].indexof.{$pauseOffer.{3}}":1,
         '@player.entity.$JFD_DutyByShip.{$raider}':'69513'}
gate = expression(ai,'formationOffered')
assert evaluate(gate,offer)
for k in offer:
    assert not evaluate(gate,{**offer,k:None}), k

reject, = [n.get('value') for n in task.iter('do_if') if n.get('value','').startswith('$expectedFormation and')]
binding = {'$expectedFormation':True, '@$expectedFormation.{1}.exists':True,
           '$expectedFormation.{1}':'c93a5', '@$offer.{4}':'c93a5', '$unit.order':'c93a5',
           '$leader.defaultorder':'2b65', '$expectedFormation.{2}':'2b65',
           '$leader.defaultorder.id':'KaelithPrivateer', '$unit.assigneddock':False,
           '@$unit.pilot.$renabRepairJob.exists':False, '@$objective.pilot':True,
           '$objective.isownerless':False, '$objective.isplayerowned':False,
           '$objective.sector':'6926f', '$leader.sector':'6926f',
           '$objective.trueowner':'tagge', '$objective.owner':'tagge',
           '$expectedFormation.{3}':'tagge', '$objective.dock':False,
           '$objective.assigneddock':False, '$objective.boardingoperations.count':0}
assert not evaluate(reject,binding)
for k,v in binding.items():
    if k != '$expectedFormation':
        assert evaluate(reject,{**binding,k:not v}), k

# The formation review must recognize the actual non-firing mission course.
mission = expression(md,'missionJob')
state = {'$sameTask':True, '$escort.orders.count':1, '$escort.order':'shadow',
         '@$escort.pilot.$renabDryOrder':'old attack', '@$escort.pilot.$renabSecurityOrder':None,
         '@$escort.pilot.$renabCourse':'shadow', '@$escort.order.$boardingoperation.boardee':None,
         '$task.{4}':'b9809','$escort.order.id':'MoveWait'}
assert evaluate(mission,state)
for k,v in [('$sameTask',False),('$escort.orders.count',2),('$escort.order','manual')]:
    assert not evaluate(mission,{**state,k:v})
assert ai.find(".//do_if[@value='$holdContact and not $shot']//include_interrupt_actions[@ref='JFD_SendTail']") is not None
assert ai.find(".//do_if[@value='$checkHold and @$shadow.$job.exists and not $shot and $holdContact']/include_interrupt_actions[@ref='JFD_MaintainInterdiction']") is not None
assert expression(ai,'raider.pilot.$JFD_Task.{6}') == '$shadow.$job'
assert task.find(".//cancel_order").get('order') == '$offer.{4}'
assert ai.find(".//run_script[@result='$pauseGranted']/param[@name='expectedFormation']").get('value') == '$pauseBinding'
with ZipFile(base/'Fleet-Doctrine-1.78.zip') as old:
    original = ET.fromstring(old.read('fleet_doctrine/aiscripts/order.kaelith.privateer.xml'))
    grant = ai.find(".//set_value[@name='$canAssist']").get("exact")
    shared = ai.find(".//set_value[@name='$supportSafe']").get("exact")
    before = original.find(".//set_value[@name='$canAssist']").get("exact")
    assert sorted(grant.replace("$supportSafe",shared).split(" and ")) == sorted(before.split(" and "))
    for name in ('shieldWait','cooling','pauseFire','recovering'):
        selector = ".//set_value[@name='$"+name+"']"
        assert ai.findall(selector)
        assert [n.attrib for n in ai.findall(selector)] == [n.attrib for n in original.findall(selector)]
    for name in ('JFD_MaintainInterdiction','JFD_SendTail','JFD_CheckTail','JFD_ReleaseAll'):
        selector = ".//actions[@name='"+name+"']"
        expected = original.find(selector)
        if name == 'JFD_SendTail':
            # Fleet radar can only guide the designated shooter's unarmed course.
            rule = expected.find('do_if')
            rule.set('value', rule.get('value').replace('$wingman.cansee.{$target}',
                '($wingman.cansee.{$target} or (@$chasing and $wingman == $raider and $tail == $shadow and $target.isinliveview and $target.sector == $area))'))
        assert ET.tostring(ai.find(selector)) == ET.tostring(expected)
print('PASS: BSG-270 shield pause, formation handoff, mission ownership and safety exits')
