"""Offline Combat Resupply policy and payload checks. No game profile required."""
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
restock = ET.parse(root / "aiscripts/interrupt.restock.xml")
watch = ET.parse(root / "md/JFD_Resupply.xml")
supply = ET.parse(root / "aiscripts/order.supply.xml")
hooks = restock.findall("add")[2:]
assert len(hooks) == 2 and all(h.get("pos") == "before" for h in hooks)
assert "$resupply_ammo" in hooks[0].get("sel")
assert "$evalunittable" in hooks[1].get("sel")
for hook in hooks:
    gate = hook.find("do_if").get("value")
    for check in ("$internalorder_interrupt", "assignment.supplyfleet", "isplayerowned",
                  "toplevelcommander", "player.controlled", "player.occupiedship",
                  "subordinategroupdockoverride", "hasorderloop", "$JFD_Enabled"):
        assert check in gate
    assert hook.find(".//create_order") is None
    assert hook.find(".//cancel_order") is None
    assert hook.find(".//set_value[@name='$jfdAux.pilot.$JFD_Needs.{this.ship}']") is not None

# Check the guards actually enclosing the sole order cancellation.
parents = {c:p for p in watch.iter() for c in p}
def conditions(node):
    guards = []
    while node in parents:
        node = parents[node]
        if node.tag == "do_if":
            guards.append(node.get("value"))
    return " ".join(guards)

cancel, = watch.iter("cancel_order")
assert cancel.get("order") == "$order"
for check in ("$active", "$job.isrestock", "not $job.isprocessing", "$order.istemporary",
              "$order.state == orderstate.started", "$order.$internalorder", "$order.$build == $job",
              "$job.price == 0Cr", "$order.id == 'Equip'", "not $aux.builds.inprogress",
              "$ship.order == $order", "$repair or", "60s", "not $ship.hasorderloop",
              "not $ship.subordinategroupdockoverride", "$ship != player.controlled"):
    assert check in conditions(cancel), check
for tag in ("cancel_orders", "remove_build", "abort_build", "create_order", "add_cargo", "add_money"):
    assert watch.find(".//" + tag) is None
offer, = watch.iter("create_trade_offer")
assert "$safe" in conditions(offer)
assert offer.get("playeronly") == "true" and offer.get("virtual") == "false"
assert offer.get("buyer") == "$aux" and offer.get("virtualmoney") == "false"
assert watch.find(".//find_buy_offer").get("excludeempty") == "false"
toggle = supply.find("replace/do_if").get("value")
for gate in ("$JFD_HoldOrder", "$JFD_HoldUntil", "$JFD_DemandUntil", "lastattacktime",
             "not this.ship.orders.count", "subordinategroupdockoverride"):
    assert gate in toggle
assert any("hasresourcesfor.{$jfdBasket}" in x.get("value","") for x in hooks[1].iter())

def refill(request, stock, costs):
    used = [0] * len(stock)
    result = []
    for qty, recipe in zip(request, costs):
        low, high = 0, qty
        while low < high:
            mid = (high + low + 1) // 2
            if all(u + mid * n <= have for u,n,have in zip(used,recipe,stock)):
                low = mid
            else:
                high = mid - 1
        used = [u + low*n for u,n in zip(used,recipe)]
        result.append(low)
    return result

assert refill([112], [5353,7772,181], [[150,50,25]]) == [7]
assert refill([9,5], [40,12], [[5,2],[4,0]]) == [6,2]
for available in range(65):
    assert refill([43],[available],[[1]]) == [min(43,available)]

def release(samples):
    best = None
    for now, metrics, repair, processing in samples:
        if best is None or now - previous > 25:
            best, stamp = metrics, now
        if any(x < b for x,b in zip(metrics,best)):
            stamp = now
            best = tuple(map(min, metrics, best))
        previous = now
        if not processing and (repair or now - stamp >= 60):
            return now

idle = [(t,(9,2,10),False,False) for t in range(0,140,10)]
assert release(idle) == 60
assert release([(0,(9,2,10),True,False)]) == 0
assert release([(0,(9,2,10),True,True)]) is None
for change in ((8,2,10),(9,1,10),(9,2,9)):
    assert release(idle[:5]+[(50,change,False,False)]+idle[6:]) == 110
assert release(idle[:3]+idle[7:]) == 130
print("PASS Combat Resupply admission, demand, order ownership and watchdog")

# Only the assigned tender's inbound purchase path may use transit fallback.
finder = ET.parse(root / 'aiscripts/trade.find.commander.xml')
routine = ET.parse(root / 'aiscripts/order.trade.routine.xml')
dock = ET.parse(root / 'aiscripts/order.dock.xml')
route = dock.find('replace')
assert route.get('sel').endswith("param[@name='strictblacklist']/@value")
assert route.text.startswith('$internalorder and not ($trading')
for gate in [route.text, finder.find('add/do_if').get('value'),
             *[e.get('value') for e in routine.findall('add/do_if')]]:
    # Stations can command traders but do not expose ship-only properties.
    # Require the type check on every path, including the dock exception.
    assert ('@this.ship.commander.isoperational and this.ship.commander.isclass.ship and '
            'this.ship.commander.isplayerowned and this.ship.commander.issupplyship') in gate
    assert gate.count('this.ship.commander.issupplyship') == 1
    for key in ('assignment.trade', 'assignment.supplyfleet', 'TradeRoutine',
                'SupplyFleet', 'player.controlled', 'hasorderloop', 'isplayerowned'):
        assert key in gate
for key in ('blacklisttype.sectoractivity', 'blacklisttype.sectortravel'):
    assert key in route.text
    assert any(key in e.get('value','') for e in finder.iter('do_if'))
assert 'blacklisttype.objectactivity' in route.text
assert 'this.$JFD_FleetRun.{1} == $callerid' in route.text
assert 'this.$JFD_FleetRun.{2}.$tradedeal.owner == this.ship.commander' in route.text
assert finder.find('.//find_sector_in_range').get('known') == 'true'
assert 'not @$manualwarebasket.count' in finder.find('add/do_if/do_if').get('value')
assert finder.find('.//edit_order_param') is None
assert routine.find('.//create_trade_order') is None

def short(target, stock, advertised, held, incoming):
    return max(0, target-stock-advertised-max(0,incoming-held))
assert short(20,20,0,0,0) == 0
assert short(20,4,6,4,4) == 10
assert short(20,4,6,4,7) == 7
assert short(20,4,0,0,16) == 0
print("PASS tender route scope, supplier restrictions and inbound coverage")
