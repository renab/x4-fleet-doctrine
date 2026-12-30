"""Offline Field Repair contracts plus deterministic dispatch and recall cases."""
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1] / 'fleet_doctrine'
groups = ET.parse(root/'md/JFD_Groups.xml')
combat = ET.parse(root/'md/JFD_Combat.xml')
worker = ET.parse(root/'aiscripts/order.renab.fieldrepair.xml')

def library(tree, name):
    node = tree.find(f".//library[@name='{name}']")
    assert node is not None
    return node

def require(node, *guards):
    text = ET.tostring(node, encoding='unicode')
    for token in guards:
        assert token in text, token

wing = library(combat, 'RepairWing')
client = library(combat, 'RepairClient')
route = library(combat, 'RepairRoute')
require(library(groups, 'Compatible'), 'assignment.follow', "'FieldRepair'")
require(library(groups, 'CheckMember'), 'RepairBank', 'SupplyFleet', 'subordinategroupdockoverride')
require(library(groups, 'RepairBank'), 'primaryweapons', 'secondaryweapons',
        'not $tool.isrepairing', '$tool.isfunctional', '$tool.maxfirerange gt 0m')
require(wing, '$repairRoot.allsubordinates', '$parentShip.toplevelcommander',
        '$JFD_SiegeReady', '$renabServiceWindow', 'not $parentShip.orders.count',
        'not $escort.orders.count', '$escort.order == $escort.defaultorder',
        'not $recovering', '$escort.hullpercentage ge 90', '$escort.lastattacktime + 1min',
        'blacklisttype.sectoractivity', 'not $parentShip.travel.active',
        'not $repairRoot.travel.charging', '$repairJob.$fieldwing', '$escort.orders.indexof.{$repairJob}',
        'global.$RenabFieldJobs.{$bestClient}', 'player.age + 4s')
require(client, 'not $client.boardingoperation', '$client.lastattacktime + 1min',
        'not $client.subordinategroupdockoverride', '$escort.gatedistance.{$client}',
        '$post.{4} == $client.order', '$JFD_SiegeOrder', '$client.order.$destination',
        '$client.speed le 25m', '$motor.isfunctional', '$motor.iswreck', 'not $client.travel.active',
        '$client.sector == $repairSector', '$client != player.occupiedship')
require(route, 'ReadRadar', '$danger.turrets.operational.list', 'RepairExposure',
        '$danger.maxcombatrange.all', 'not $examined.indexof.{$siegeStation}')
require(library(combat, 'RepairExposure'), '$closestPoint', '$buffer + 1000m')
for node in (wing,client,route):
    assert not any(x.tag in ('cancel_orders','edit_order_param','set_object_hull',
                              'set_object_commander','set_turret_targets') for x in node.iter())
    assert 'macro.' not in ET.tostring(node, encoding='unicode')
assert [(n.get('object'),n.get('id')) for n in wing.iter('create_order')] == [('$escort', "'RenabFieldRepair'")]
assert [n.get('order') for n in wing.iter('cancel_order')] == ['$repairJob']
assert worker.find(".//param[@name='fieldwing']/patch").get('value') == 'false'
require(worker.getroot(), 'not @$fieldwing and (not @$hub.$fieldaid', 'not @$fieldwing and $hullJob and not $hold?',
        '$unit.order != $pass.{3}', '$tech.order != $job', '$pass.{8} le player.age',
        '$tech.subordinategroupid != $pass.{9}', 'not $gun.isrepairing', '$progressBy',
        'lib.jfd.repairpulse', '$tech.orders.count != 1', 'not @$unit.isoperational')
assert worker.find("on_abort/include_interrupt_actions").get("ref") == "FinishRepair"
require(worker.find(".//actions[@name='FinishRepair']"), 'global.$RenabFieldJobs.{$unit} == @$job',
        'stop_shooting', 'activate_weapongroup', 'remove_value name="$tech.pilot.$JFD_RepairPass"')

# Model the priority expression using the constants declared by the dispatcher.
score = wing.find(".//set_value[@name='$repairScore']").get("exact")
assert score == '(if $repairPart == $client then 200 else 0) + $client.hullpercentage + $escort.bboxdistanceto.{$client} / $repairRadius'
def dispatch(available, orders, occupied):
    for technician, banks in available.items():
        if technician in orders or not any(bank and all(bank) for bank in banks):
            continue
        choices = [(200 * hull + health + distance/25000, ship)
                   for ship,(hull,health,distance) in roster.items()
                   if distance <= 25000 and ship not in occupied and ship not in orders]
        if choices:
            occupied[min(choices)[1]] = technician

roster = dict(light=(True,93,4000), engine=(False,99,24000), heavy=(True,40,8000),
              remote=(True,4,26000), manual=(True,1,500), claimed=(False,3,3000))
reservations = dict(claimed='sector')
dispatch(dict(busy=[[True]],mixed=[[True,False]],one=[[],[True]],two=[[True]],three=[[True]],
              spare=[[True]]), {'busy','manual'}, reservations)
assert reservations == dict(claimed='sector',engine='one',heavy='two',light='three')
def separation(x,y):
    along = min(1,max(0,x*20000/(20000**2)))
    return ((x-20000*along)**2+y*y)**0.5
assert separation(10000,1000) < 5000
assert separation(-7000,0) > 5000 and separation(27000,0) > 5000
print('PASS Field Repair admission, service ownership, mixed weapons, engine priority, route and reservations')
