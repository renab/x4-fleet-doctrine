"""Offline contracts and geometry checks for Rear Echelon."""
from pathlib import Path
from xml.etree import ElementTree as ET
from math import dist
import gzip
import re
import sys

base = Path(__file__).resolve().parents[1] / 'fleet_doctrine'
patch = ET.parse(base / 'aiscripts/order.supply.xml')
rear = ET.parse(base / 'aiscripts/jfd.rear.xml')
groups = ET.parse(base / 'md/JFD_Groups.xml')
guard = patch.find('./add/handler/conditions/check_value').get('value')
assert patch.find('./add[@pos="before"]/do_if').get('value') == guard
for token in ('isplayerowned', 'assignment.supplyfleet', 'this.ship.commander == $target',
              'this.ship.order == this.ship.defaultorder', 'not this.ship.orders.count',
              'not this.ship.subordinategroupdockoverride', 'not this.ship.hasorderloop',
              'not this.ship.boardingoperation', 'player.controlled', 'player.occupiedship',
              'not this.ship.assigneddock', 'not $timeout', 'this.ship.sector == $target.sector'):
    assert token in guard
for script in (patch, rear):
    for tag in ('create_order', 'cancel_order', 'cancel_orders', 'set_object_commander',
                'set_turret_targets', 'shoot_at'):
        assert script.find('.//' + tag) is None
assert rear.find('.//set_tradeoffers_enabled') is None
assert patch.find('add//set_tradeoffers_enabled') is None
assert [x.get('enabled') for x in patch.findall('replace//set_tradeoffers_enabled')] == ['true','false']
assert patch.find('.//event_game_loaded') is not None
assert groups.find(".//set_value[@name='player.entity.$JFD_RearNative']") is not None
assert rear.find('.//move_to/interrupt_after_time') is not None
for key, km in dict(trail=10, combat=30, clear=25, escape=15, guns=20).items():
    expr = rear.find(".//set_value[@name='$%s']" % key).get('exact')
    assert 'else %d) * 1km' % km in expr
assert any('$gun.maxfirerange + $guns' in item.get('exact','') for item in rear.iter())
assert any('$memo.{4}' == item.get('exact') for item in rear.iter('set_value'))

# Independent closest-approach checks in km.
def safe(a, b, p, radius):
    delta = [y-x for x,y in zip(a,b)]
    t = sum((z-x)*v for x,z,v in zip(a,p,delta))/sum(v*v for v in delta)
    closest = [x+min(1,max(0,t))*v for x,v in zip(a,delta)]
    return dist(closest,p) >= radius or (t <= 0 and dist(b,p) > dist(a,p))

assert safe((0,0,10),(0,0,35),(0,0,0),25)  # exit a breached perimeter
assert not safe((0,0,10),(0,0,-35),(0,0,0),25)
assert not safe((40,0,0),(-40,0,0),(0,0,5),25)
assert not safe((40,0,0),(-40,0,0),(0,0,35),19+20)
assert safe((40,0,0),(-40,0,0),(0,0,40),19+20)
print("PASS supply ownership, default ranges, native opt-out, anchoring and route guards")

if len(sys.argv) > 1:
    with gzip.open(sys.argv[1]) as stream:
        data = stream.read()
    assert b'name="$JFD_Enabled" type="integer" value="1"' in data
    ships = {}
    for m in re.finditer(rb'<component class="ship_\w+" [^>]*owner="player"[^>]*>',data):
        attrs = dict(re.findall(rb'(\w+)="([^"]*)"',m[0]))
        ships[attrs[b'id']] = attrs.get(b'code',b'?')
    found = 0
    for m in re.finditer(rb'<order [^>]*default="1" order="SupplyFleet"[^>]*>.*?</order>',data,re.S):
        i = data.rfind(b'<component class="ship_',0,m.start())
        tag = data[i:data.index(b'>',i)]
        if b'owner="player"' not in tag:
            continue
        commander = re.search(rb'name="target" type="component" value="([^"]+)"',m[0])
        if not commander or commander[1] not in ships:
            continue
        found += 1
        orders = data[data.rfind(b'<orders>',i,m.start()):data.index(b'</orders>',m.end())]
        print('Saved Supply Fleet',re.search(rb'code="([^"]+)"',tag)[1].decode(),
              'commander',ships[commander[1]].decode(),'other orders',orders.count(b'<order ')-1)
    assert found
