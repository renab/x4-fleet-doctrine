"""Regression checks on the actual MD navigation predicates and saved-slot migration."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1] / 'fleet_doctrine/md'
combat = ET.parse(root / 'JFD_Combat.xml')
groups = ET.parse(root / 'JFD_Groups.xml')
wing = combat.find(".//library[@name='CombatWing']")
hold = combat.find(".//library[@name='RenewHold']")
load = groups.find(".//do_for_each[@name='$oldSlot']")
guards = ' '.join(e.get('value') for e in load.iter('do_if'))
for check in ['orders.count == 1', 'order == $legOnLoad', '$oldSlot.{20} == @player.entity.$JFD_Session',
              'subordinategroupdockoverride', 'hasorderloop', 'player.controlled', 'player.occupiedship',
              'commander == $oldSlot.{1}', 'assignment == $oldSlot.{25}', 'subordinategroupid == $oldSlot.{19}',
              'distanceto.{$oldSlot.{5}} le 1m', 'not @$legOnLoad.$waitforatgate', '$legOnLoad.$playerprecise',
              '45s', '60s', '260s', 'defaultorder.$target == $oldSlot.{1}']:
    assert check in guards, check
assert [e.get('order') for e in load.iter('cancel_order')] == ['$legOnLoad']
assert not wing.findall(".//do_elseif[@value=\"$state == 'rejoin'\"]//create_order")
assert wing.find("./actions/set_value[@name='$needScreen'][@exact='false']") is not None
assert len(wing.findall(".//set_value[@name='$victim'][@exact='$victim.ship']")) == 2
for node in wing.iter():
    condition = node.get('exact', node.get('value', ''))
    if '$victim.toplevelcommander' in condition:
        assert condition.index('$victim.isclass.ship') < condition.index('$victim.toplevelcommander')
assert '$canFire' in wing.find(".//set_value[@name='$urgentCover']").get('exact')
assert wing.find(".//create_order[@name='$job']/param[@name='noattackresponse']").get('value').startswith('$rangePost or $boardWatch')
checks = ' '.join(e.get('value','') for e in hold.iter())
for check in ['$escort.orders.count == 1', '$escort.order == $hold', '$hold.$destination.{2}.distanceto.{$slotData.{5}} le 1m',
              '$arrived and player.age ge', 'player.age ge $sample.{4}', '$remaining + 150m lt',
              'not $escort.subordinategroupdockoverride', '$escort.travel.charging']:
    assert check in checks, check
assert 'player.age + 30s' in hold.find(".//set_value[@name='$escort.pilot.$JFD_HoldProgress']").get('exact')
assert hold.find(".//do_if[@value='$blocked']/cancel_order[@order='$hold']") is not None
print('PASS native regroup, movement progress, threat and load-time ownership guards')
