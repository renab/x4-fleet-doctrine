"""Check the shipped MD against the current Fleet Doctrine order definitions."""
from pathlib import Path
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
md = ET.parse(root / "md" / "JFD_Replacements.xml")
library = {item.get("name"): item for item in md.findall("cues/library")}
orders = {}
for path in (root / "aiscripts").glob("order.*.xml"):
    order = ET.parse(path).find("order")
    if order is not None and order.get("infinite") == "true":
        orders[order.get("id")] = {p.get("name") for p in order.findall("params/param")}

restored = {}
for action in library["RestoreOrder"].iter("create_order"):
    key = action.get("id").strip("'")
    assert action.get("default") == "true" and action.get("object") == "$new"
    restored[key] = {p.get("name") for p in action.findall("param")}
    for param in action.findall("param"):
        assert param.get("value") == "@$j.$args.$" + param.get("name")
assert restored == orders
for branch in library["RememberOrder"].find("actions"):
    key = branch.get("value").split("'")[1]
    record = branch.find("set_value").get("exact")
    for param in orders[key]:
        assert f"${param}=@$o.${param}" in record

purchase = library["Purchase"]
assert len(list(md.iter("add_build_to_construct_ship"))) == 1
assert next(purchase.iter("add_build_to_construct_ship")).get("loadout") == "$j.$load"
assert len(list(md.iter("transfer_money"))) == 1
assert purchase.find(".//do_if[@value='@$task.exists']//transfer_money") is not None
assert not list(md.iter("create_ship"))
assert not list(md.iter("destroy_object"))
assert not list(md.iter("cancel_orders"))
assert not list(md.iter("set_object_commander"))
assert not list(md.iter("add_build_to_rebuild_fleet_ship"))
print("PASS", len(orders), "default behaviours,", sum(map(len, orders.values())), "parameters, one guarded purchase path")
