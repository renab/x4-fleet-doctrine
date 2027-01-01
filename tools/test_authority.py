"""Contract checks for the unified build. No source dependencies on the standalone project."""
import re
from pathlib import Path
import xml.etree.ElementTree as ET
root=Path('fleet_doctrine')
orders={}
for file in root.rglob('*.xml'):
    raw=file.read_text(encoding='utf-8-sig')
    assert not re.search(r'@[\w.$\{\}]+\?',raw),file
    doc=ET.fromstring(raw)
    if doc.tag=='aiscript':
        for order in doc.findall('order'):
            assert order.get('id') not in orders
            orders[order.get('id')]=doc
        for branch in doc.findall('attention'):
            if branch.get('min')=='unknown':
                assert not branch.findall('.//shoot_at'),file
    assert 'JFK_' not in raw and 'JFR_' not in raw
assert {'KaelithEnforce','KaelithPrivateer','RenabSectorDefense','RenabSectorLogistics','RenabFieldRepair'} <= orders.keys()
for order,actor in [('KaelithPrivateer','w'),('KaelithPrivateer','runner'),('KaelithPrivateer','fresh'),('KaelithEnforce','w'),('RenabSectorDefense','wing'),('RenabSectorLogistics','tech')]:
    loops=[v for v in orders[order].iter('do_for_each') if v.get('name')=='$'+actor and v.get('in','').endswith('.subordinates')]
    assert loops and all('$JFD_DutyByShip.{$'+actor+'}' in v[0].get('value','') and v[0].find('continue') is not None for v in loops),(order,actor)
score=orders['KaelithPrivateer'].find(".//set_value[@name='$quality']").get('exact')
assert all(term in score for term in ('$beamPower','$survival','$secondsOut'))
assert 'shiptype' not in score and 'isclass' not in score
combat=(root/'md/JFD_Combat.xml').read_text()
assert 'renabPrizes.{$target}' in combat and 'renabPrizes.{$foe}' in combat
assert 'JFD_Response.{1} == $parentShip.order' in combat
assert 'JFD_Duty' in combat
print('PASS unified order identities, authority reservations, repair attention and capture policy')

for order in ('KaelithPrivateer','KaelithEnforce'):
    text=ET.tostring(orders[order],encoding='unicode')
    assert '$JFD_MissionCandidates' in text and 'lib.jfd.task' in text
assert 'JFD_Task' in combat and 'missionJob' in combat
handoff=ET.parse(root/'aiscripts/lib.jfd.task.xml')
cancel=handoff.findall('.//cancel_order')
assert len(cancel)==1 and cancel[0].get('order')=='$offer.{4}'
assert not handoff.findall('.//cancel_orders')
assert not ET.parse(root/'md/renab_demands.xml').findall('.//conditions/set_value')
assert {i.get('name') for i in ET.parse(root/'libraries/icons.xml').iter('icon')}=={'order_'+k.lower() for k in orders}
print('PASS task transfer, instance scope and map icon coverage')

assert '$JFD_Offers" exact="table' not in combat
assert '$JFD_Offers.' not in combat and '$JFD_MissionCandidates.' in combat
assert '$JFD_Offers" exact="$offers"' in combat

assert '$JFD_DutyByShip.{$pilotShip}' in combat
assert '$JFD_DutyByShip.{$unit}' in (root/'md/JFD_Groups.xml').read_text()
for script in [*root.glob('aiscripts/*.xml'),root/'md/renab_boarding.xml']:
    assert '$JFD_Duty.indexof' not in script.read_text(encoding='utf-8-sig'),script
print('PASS mission availability by individual ship')

pool=orders['KaelithPrivateer'].find(".//do_for_each[@name='$runner']")
guard=pool[0].get('value')
assert all(k in guard for k in ('$JFD_Task.{4} == $mark','$routes.{$runner}.$job == @$runner.pilot.$renabCourse','$JFD_MissionCandidates.{$runner}'))
print('PASS active pursuit identity and candidate refresh')

# A detached operation with launched marines stays in native hands.
boarding=ET.parse(root/'md/renab_boarding.xml')
watch=boarding.find(".//cue[@name='WatchBoarding']")
parents={child:node for node in boarding.iter() for child in node}
ends=list(boarding.iter('end_boarding_operation'))
assert len(ends)==1
assert parents[ends[0]].get('value')=='not $committed and $op.boardingphase == boardingphase.pre_approach'
for cancel in watch.iter('cancel_order'):
    condition=parents[cancel].get('value','')
    if "'Board'" in condition:
        assert 'not $committed' in condition and '$job.$boardingoperation == $op' in condition
breach=watch.find(".//set_value[@name='$breached']").get('exact')
assert 'boardingphase.internalfight' in breach and 'marines.fighting.count gt 0' in breach
assert 'infiltration' not in breach and 'approachingpods' not in breach
assert 'not $breached' in watch.find(".//set_value[@name='$escaping']").get('exact')
assert '$breached' in boarding.find(".//library[@name='RenabGuardPrize']//set_value[@name='$repair']").get('exact')
combat=ET.parse(root/'md/JFD_Combat.xml')
cover= combat.find(".//set_value[@name='$boardWatch']").get('exact')
assert '$row.' not in cover
for key,field,option in [('postWithdraw',26,'WithdrawCAP'),('postDeck',20,'AlertDeck')]:
    expr=[e.get('exact') for e in combat.findall(f".//do_for_each[@name='$row']//set_value[@name='${key}']")]
    assert expr==[f"@$row.{{{field}}} == '{option}'"],expr
assert len(boarding.findall(".//include_actions[@ref='RenabWingRecovery']"))==2
assert '$sentry.shieldpercentage lt 40' in boarding.find(".//set_value[@name='$guardTired']").get('exact')
for token in ('not $watchInfo.{4} or not $postWithdraw','$postDeck','$watchInfo.{1}.boardee == $watchInfo.{2}','$watchInfo.{3} == $parentShip.defaultorder','$parentShip.pilot.$renabBoardOp == $watchInfo.{1}','$parentShip.order.$boardingoperation == $watchInfo.{1}','not $recovering'):
    assert token in cover
print("PASS deployed operation ownership, breach signals and CAP binding")

pursuit=ET.parse(root/'aiscripts/order.kaelith.privateer.xml')
assert pursuit.find(".//set_value[@name='$shadowOnly']") is not None
assert 'maxcombatrange.all' in pursuit.find(".//set_value[@name='$safeBand']").get('exact')
estimate=pursuit.find(".//set_value[@name='$laserBudget']").get('exact')
assert 'fortarget' in estimate and '$leadBattery' in estimate
assert '$lead.turrets.operational.count' in pursuit.find(".//set_value[@name='$leadBattery']").get('exact')
print("PASS provisional battery estimate and armed pursuit checks")

credit=pursuit.find(".//set_value[@name='$laserBudget'][@operation='add']").get('exact')
assert '$escort.shield + $escort.hull * 0.2' in credit and '$c.dps.all * 2' in credit
assert 'gt 0 then' in estimate and 'else $leadBattery * 0.25' in estimate
assert pursuit.find(".//set_value[@name='$deferred.{$mark}']").get('exact')=='player.age + 2min'
assert pursuit.find(".//get_safe_pos[@value='$brakePoint']") is not None
print('PASS escort endurance, local deferral and reconnaissance braking')

for source in ('md/renab_boarding.xml','aiscripts/order.kaelith.privateer.xml'):
    script=(Path('fleet_doctrine')/source).read_text(encoding='utf8')
    assert not any('hullpercentage' in line and any(key in line for key in ('$baseValue','$prizeValue','$gross')) for line in script.splitlines())
assert pursuit.find(".//set_value[@name='$prizeValue']").get('exact')=='$c.value'
print('PASS recoverable value independent of hull percentage')

census=boarding.find(".//library[@name='RenabCensus']")
assert census.find(".//find_object_component[@name='$builtIns'][@integrated='true']") is not None
assert any('$builtIns.indexof.{$gun}' in e.get('value','') for e in census.iter())
launch=boarding.find(".//library[@name='RenabLaunchDisabled']")
gates='not $motors.count and not $weapons.count and not $miningGuns.count'
assert gates in watch.find(".//set_value[@name='$ready']").get('exact')
assert any(gates in e.get('value','') for e in launch.iter('do_elseif'))
for subtree in (launch,watch,census):
    assert not any('ammostorage.missile' in v or '$fixedArmed' in v for e in subtree.iter() for v in e.attrib.values())
print('PASS integrated mount handling and launch recheck')

assert '$pass == 3 and $laserBudget' not in (Path('fleet_doctrine/aiscripts/order.kaelith.privateer.xml').read_text(encoding='utf8'))
for kind in ('capital','medium','bigtarget','fighter'):
    diff=Path(f'fleet_doctrine/aiscripts/fight.attack.object.{kind}.xml').read_text(encoding='utf8')
    assert '$renabRoom' in diff and '$renabPart.maxhull' in diff and 'renabFocusJob' in diff
assert any('renabWithdrawing' in e.get('name','') for e in boarding.iter('set_value'))
print('PASS uncapped suppression, scoped low-attention burst limits and withdrawal tracking')

# Keep the spent boarding window separate from an active launch.
withdraw=next(e for e in boarding.iter('set_value') if e.get('name')=='$lead.pilot.$renabWithdrawing.{$target}')
gate=parents[withdraw].get('value')
assert "Native boarding operation ended" in gate and 'not @$op.exists and not $target.boardingoperations.count' in gate
assert '$staging and not $committed' in gate and 'not $target.isplayerowned' in gate
pressure=boarding.find(".//set_value[@name='$expectedFire']").get('exact')
assert 'fortarget.{$spare}' in pressure and '$pressureShare' in pressure and '$builtIns' not in pressure

assert not any('$gun.ismining and' in e.get('value','') for e in census.iter())
assert census.find(".//do_elseif[@value='$gun.ismining']/append_to_list[@name='$miningGuns']") is not None
recovery=boarding.find(".//library[@name='RenabWingRecovery']")
assert recovery.find(".//create_order/param[@name='noattackresponse'][@value='true']") is not None
assert not any('isclass.ship_s' in e.get('value','') for e in recovery.iter())

assert recovery.find(".//include_actions[@ref='RenabEscapePoint']") is not None
reroute=next(e for e in boarding.iter('do_if') if '$rec.{2}.isparameditable.destination' in e.get('value',''))
assert '$resting.orders.count == 1' in reroute.get('value') and '$resting.order == $rec.{2}' in reroute.get('value')
assert reroute.find('.//create_order') is None and reroute.find('.//edit_order_param').get('order')=='$rec.{2}'
recovery=boarding.find(".//library[@name='RenabEscapePoint']")
assert recovery.find(".//do_if[@value='$relieved.distanceto.{$target} ge 1m']") is not None
assert recovery.find(".//get_safe_pos[@object='$target'][@min='$safetyBand']") is not None

restock=ET.parse(root/'aiscripts/interrupt.restock.xml')
repairs=[e for e in restock.findall('add') if 'Repair' in e.get('sel')]
assert len(repairs)==2
assert all('Repair' in e.get('sel') and 'create_order' in e.get('sel') for e in repairs)
assert 'renabCaptain' in restock.find('add/do_if').get('value')
assert 'jfdRepairUntil' in (root/'md/renab_boarding.xml').read_text(encoding='utf8')

captain=orders['KaelithPrivateer']
muster=next(e for e in captain.iter('do_if') if 'or @$waitForBattery' in e.get('value',''))
assert all(test in muster.get('value') for test in ('player.age lt $depart','player.age lt $huntEnd','$mark.owner == $markOwner','not $mark.boardingoperations.count','$lead.cansee.{$mark}'))
assert muster.find("resume[@label='assemble']") is not None and muster.find('.//create_order') is None

for script in ('capital','medium','fighter','bigtarget'):
    combatPatch=ET.parse(root/('aiscripts/fight.attack.object.'+script+'.xml'))
    cap=combatPatch.find(".//set_value[@name='$renabBurst']").get('exact')
    assert '$renabRoom' in cap and '$jfdMultiplier' in cap and cap.endswith('.min')
    mult=combatPatch.find(".//set_value[@name='$jfdMultiplier']").get('exact')
    assert 'hullpercentage lt 55' in mult and '10s' in mult and '20s' in mult

motion=ET.parse(root/'aiscripts/fight.attack.object.bigtarget.xml')
entry=motion.find(".//set_value[@name='$jfdRun']").get('exact')
for term in ('this.ship.order == this.$renabFocusJob','this.ship.order == @this.$renabDryOrder','@this.$renabAim.container == $bigtarget','this.ship != player.controlled','this.ship != player.occupiedship','this.ship.maxcombatrange.lasers.all gt 0m'):
    assert term in entry
assert motion.find(".//set_value[@name='$jfdRange']").get('exact').startswith('this.ship.maxcombatrange.lasers.all *')
assert motion.find(".//create_position[@name='$locpos']") is not None
assert all(node.tag not in ('move_to','move_docking','wait','run_script','shoot_at') for node in motion.iter())
assert not any(e.get('type')=='@chance' and '$jfdRun' in (e.text or '') for e in motion.findall('add'))
escort=ET.parse(root/'aiscripts/order.fight.escort.xml')
skips=[e for e in escort.findall('add') if 'cannotdock' in e.get('sel','')]
assert len(skips)==2
for e in skips:
    gate=e.find('do_if').get('value')
    assert all(k in gate for k in ('this.ship.order == this.ship.defaultorder','this.ship.commander == $target','not this.ship.subordinategroupdockoverride','@this.$renabRepairFleet == $target.defaultorder','@this.$renabYard == $target','@this.$jfdRepairCommander == $target.defaultorder'))
    assert e.find('.//create_order') is None
print('PASS scoped approach and automatic carrier retry guards')

dock=ET.parse(root/'aiscripts/order.dock.xml')
assert [op.tag for op in dock.getroot()]==['add','replace']
assert dock.find('replace').get('sel').endswith("param[@name='strictblacklist']/@value")
assert all(a.tag in ('add','do_if','set_value','debug_text') for a in dock.find('add').iter())
gate=dock.find('add/do_if').get('value')
assert all(t in gate for t in ('$thisship.commander == $destination',"$destination.order.id == 'Attack'",'@this.$renabCaptain == $destination.defaultorder','@$callerid.$internalorder','$callerid == $thisship.defaultorder','not $thisship.subordinategroupdockoverride'))
for tree in (restock,escort,boarding):
    checks=[str(v) for item in tree.iter() for v in item.attrib.values() if '$jfdDockRetry' in v]
    assert checks and all('$jfdDockAttack.exists' in v and '$jfdDockCaptain ==' in v and '$renabStage ==' in v for v in checks)
print('PASS automatic docking failure scoped to commander and current attack')

# Settings-only templates may not retain live orders or launch authorization.
groups=ET.parse(root/'md/JFD_Groups.xml')
profile=groups.find(".//library[@name='Profile']")
assert not any(node.tag in ('create_order','cancel_order','set_subordinate_group_assignment','set_object_commander') for node in profile.iter())
templates=profile.findall(".//set_value[@name='$config']")
copied=next(n.get('exact') for n in templates if n.get('exact').startswith('[$prior'))
assert all('$prior.{'+str(n)+'}' not in copied for n in (1,2,4,7,8,11,12,13,14))
assert all('$prior.{'+str(n)+'}' in copied for n in (5,6,9,10,*range(15,32)))
binding=next(n for n in profile.iter('append_to_list') if n.get('name')=='$next' and n.get('exact').startswith('[$change'))
assert 'false,$change.{4},$c.{4},null,null,false,0' in binding.get('exact')
assert all('$c.{'+str(n)+'}' in binding.get('exact') for n in range(1,22) if n!=3)
for name in ('$native','$action','$roster','$owner.commander'):
    assert name in profile.find(".//append_to_list[@name='$changes']").get('exact')
combatTree=ET.parse(root/'md/JFD_Combat.xml')
gate=combatTree.find(".//set_value[@name='$siege']").get('exact')
assert all(t in gate for t in ("'SiegeBattery'","$advance","isclass.station","'Attack'","$parentShip.order.$primarytarget == $target","!= assignment.bombardment"))
siege=next(n for n in combatTree.iter('do_if') if n.get('value','').startswith('$siege and @$target.isoperational'))
assert all(s in siege.get('value') for s in ('$contacts.indexof','$escort.mayattack','not $target.isplayerowned','not $nearThreat','not $recall','$stationClear'))
assert siege.find(".//do_for_each[@in='$target.turrets.operational.list']") is not None
assert combatTree.find(".//create_order[@name='$job']/param[@name='allowboost'][@value='not $siege and not $rangeGuard and not $airRun and not $capitalRun']") is not None
print("PASS profile projection, plan-only application, station authority and travel veto")

# Execute the small expression subset used by the actual MD range selector.
# Refuse unfamiliar grammar instead of guessing a result or evaluating code.
def range_expression(expr, values):
    if expr.startswith("if "):
        condition, choices = expr[3:].split(" then ",1)
        yes,no=choices.split(" else ",1)
        result=condition.removesuffix(" gt 0m")
        return range_expression(yes if values[result]>0 else no,values)
    if expr.startswith("[") and expr.endswith("].max"):
        return max(values[x] for x in expr[1:-5].split(","))
    if expr=="0m":
        return 0
    return values[expr]

def equipment(primary, secondary, missile, ammo, turret, mounts):
    values={
        "$escort.maxcombatrange.lasers.primary":primary,
        "$escort.maxcombatrange.lasers.secondary":secondary,
        "$escort.maxcombatrange.missiles.all":missile,
        "$escort.ammostorage.missile.count":ammo,
        "$escort.maxcombatrange.turrets":turret,
        "$escort.turrets.operational.count":mounts,
    }
    for node in combatTree.find(".//library[@name='BatteryReach']/actions"):
        assert node.tag=="set_value"
        values[node.get('name')]=range_expression(node.get('exact'),values)
    return values["$mainReach"],values["$coverReach"]

assert equipment(2200,3100,17000,30,6000,2)==(2200,6000)
assert equipment(0,3100,17000,30,6000,2)==(3100,6000)
assert equipment(0,0,17000,30,6000,2)==(6000,6000)
assert equipment(0,0,17000,30,6000,0)==(17000,17000)
assert equipment(0,0,17000,0,6000,0)==(0,0)
assert equipment(2200,0,17000,0,0,0)==(2200,2200)
print("PASS MD range expressions for mixed gun and missile fits, empty magazines and damaged turrets")

movement=ET.parse(root/'aiscripts/move.attack.object.capital.xml')
for change in movement.getroot():
    assert change.tag=='add' and change.get('pos')=='before'
    assert not any(action.tag in ('wait','move_to','run_script','apply_damage','get_attackstrength','set_weapon_mode') for action in change.iter())
    if change.find(".//set_value[@name='$bestquadrant']") is not None:
        gate=change.find('do_if').get('value')
        for key in ('this.ship.order == this.$JFD_Align.{1}','this.ship.orders.count == 1','this.$JFD_Align.{4} == player.entity.$JFD_Session','this.ship.commander == this.$JFD_Align.{3}','this.ship.dps.lasers.all gt 0','this.ship.mayattack.{$target}'):
            assert key in gate
        assert 'MainBattery' in change.find('.//do_for_each/do_if').get('value')
print('PASS alignment only under matching pilot order, designation, group revision and session')

combat_tree=ET.parse(root/'md/JFD_Combat.xml')
posture=combat_tree.find(".//library[@name='ReviewPosture']")
assert posture.find(".//set_value[@name='$returnScreen']").get('exact').startswith('not $incoming and ')
assert not any(a.tag in ('create_order','cancel_order','set_weapon_mode') for a in posture.iter())
edit=next(a for a in posture.iter('edit_order_param') if a.get('param')=="'destination'")
assert edit is not None and edit.get('order')=='$job'
parents={c:a for a in combat_tree.iter() for c in a}
def gate_for(node):
    terms=[]
    while node in parents:
        node=parents[node]
        if node.tag=='do_if':terms.append(node.get('value',''))
    return ' '.join(terms)
route=gate_for(edit)
assert all(s in route for s in ('$returnScreen','$room ge 400m','$safe','$minimum ge 0m','$escort.maxcombatrange.turrets'))
for call in combat_tree.findall(".//include_actions[@ref='ReviewPosture']"):
    assert all(s in gate_for(call) for s in ('$escort.order == $job','$escort.orders.count == 1','$job.isparameditable.destination','not $slotData.{7}.count'))
print('PASS quiet Screen return uses the same owned order and current clearance checks')

observer=ET.parse(root/'md/JFD_Observer.xml').find(".//cue[@name='SampleGroup']")
assert observer.get('checkinterval')=='5s'
assert {node.tag for node in observer.find('actions').iter()} <= {
    'actions','set_value','do_if','remove_value','do_else','do_for_each','do_all','debug_text'}
assert all(not a.get('name').startswith('player.') for a in observer.iter('set_value'))
assert all(a.get('name') in ('player.entity.$JFD_Sampling','player.entity.$JFD_SampleGroup') for a in observer.iter('remove_value'))
assert observer.find('.//do_all').get('exact')=='[(if @player.entity.$JFD_ReduceUntil gt player.age then 4 else 16),$roster.count].min'
assert 'player.age ge $watch.{4}' in observer.find('actions/do_if').get('value')
groupControl=ET.parse(root/'md/JFD_Groups.xml')
assert 'player.age + 120s' in groupControl.find(".//set_value[@name='player.entity.$JFD_SampleGroup']").get('exact')
print('PASS timed observer has no order actions and bounds samples per review')

# Both attention paths must yield to an explicit subsystem override or a changed order.
capital = ET.parse(root/'aiscripts/fight.attack.object.capital.xml')
low = next(e.text for e in capital.iter('add') if e.get('type')=='@surfaceelement' and '$JFD_BatteryAim' in (e.text or ''))
high = next(e.get('value') for e in capital.iter('do_if') if '$JFD_BatteryAim' in e.get('value',''))
for expr, target in ((low,'$target'),(high,'$preferredtarget')):
    for condition in ('not @this.assignedcontrolled.pilot.$SubTargetPref',
                      'this.assignedcontrolled.order == this.assignedcontrolled.pilot.$JFD_BatteryAim.{1}',
                      'this.assignedcontrolled.orders.count == 1',
                      '$JFD_BatteryAim.{4} == @player.entity.$JFD_Session',
                      '$JFD_BatteryAim.{5} gt player.age',
                      'commander.order.$primarytarget == '+target,
                      '$JFD_BatteryAim.{2}.container == '+target):
        assert condition in expr, condition
control = ET.parse(root/'md/JFD_Combat.xml')
service = [e for e in control.iter('create_order') if e.get('id')=="'Resupply'"]
assert len(service)==1 and service[0].find("param[@name='repair']").get('value')=='$repairTrip'
criteria = [node.get('exact') for node in control.findall(".//set_value[@name='$repairTrip']")]
assert 'false' in criteria
for rule in criteria:
    if rule!='false':
        assert all(field in rule for field in ("$supplyMode == 'FleetCare'", "$variant == 'Strike'", 'not $onDeck', 'lt 5km', 'not $parentShip.travel.active'))
print('PASS both capital aim guards and opt-in strike maintenance')
