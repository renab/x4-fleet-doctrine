"""Construction order contract and boundary cases. Run with Python 3."""
from pathlib import Path
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
order = ET.parse(root / "aiscripts/order.jfd.construction.xml").find("order")
assert order.get("id") == "JFDConstruction" and order.get("infinite") == "true"
defaults = {p.get("name"): p.get("default") for p in order.findall("params/param")}
assert defaults["serve"] == defaults["excluded"] == "[]"
assert (defaults["reserve"], defaults["ceiling"]) == ("5000", "100")
doc = ET.parse(root / "md/JFD_Construction.xml")
cue = doc.find(".//cue[@name='Dispatch']")
body = ET.tostring(cue, encoding="unicode")
assert cue.get("checkinterval") == "10s"
stores = cue.find(".//find_object[@class='class.buildstorage']")
assert stores.get("owner") == "faction.player" and stores.get("space") == "player.galaxy"
assert "$store.base" in body and "$next.buildobject" in body
for rule in (
    "$wing.assignment == assignment.follow", "$wing.defaultorder.$target == $lead",
    "$ship.orders.count", "$ship.subordinategroupdockoverride", "$ship.cargo.list.count",
    "$ship.order != $ship.defaultorder", "$ship == player.occupiedship",
    "$o.$excluded.indexof.{$seller.sector}", "$o.$serve.indexof.{$store.sector}",
    "$trip.$store == $store and $trip.$ware == $ware", "$sent ge 4",
    "$KaelithStations_v1", "'_keep'", "$seller.cargo.{$ware}.count - $keep",
    "$sale.offeramount - $sale.amount", "$bid.offeramount - $bid.amount",
    "$sale.unitprice gt $need.$bid.unitprice", "player.money - $o.$reserve * 1000Cr - $pending",
    "$cap * $sale.unitprice gt $available", "$need.$bid.amount", "player.age + 15s",
    "$ware.averageprice * $o.$ceiling", "global.$JFDConstructionFirst",
):
    assert rule in body, rule
assert [n.get("name") for n in cue.iter("create_trade_order")] == ["$delivery", "$pickup"]
assert not any(n.tag in ("add_cargo", "remove_cargo", "transfer_money", "cancel_all_orders")
               for n in cue.iter())


def load(stock, keep, outbound, desired, inbound, hold, offer):
    return max(0, min(stock - keep - outbound, desired - inbound, hold, offer))


assert load(36000, 35000, 300, 5000, 50, 2000, 900) == 700
assert load(35000, 35000, 0, 5000, 0, 2000, 900) == 0
assert load(36000, 35000, 0, 5000, 4998, 2000, 900) == 2
assert load(36000, 35000, 0, 5000, 5000, 2000, 900) == 0


assert "budget" not in defaults and "$budget" not in body and "ConstructionFees" not in body
assert cue.find(".//create_trade_offer/..").get("value").startswith("$cost == 0Cr and")


def afford(bid_units, cash, floor, pending, price):
    return max(0, min(bid_units, (cash - floor - pending) // price))


assert afford(50000, 30000000, 5000000, 103428, 1014) > 20000
assert afford(20, 30000000, 5000000, 103428, 1014) == 20
assert afford(200, 5103428, 5000000, 103428, 1014) == 0
assert afford(200, 5001013, 5000000, 0, 1014) == 0
assert afford(200, 5001014, 5000000, 0, 1014) == 1
print("PASS construction order, fleet safety, reservations, project bids and credit floor")
