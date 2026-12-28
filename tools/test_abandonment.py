"""Offline checks of the compiled privateering abandonment guard and patch scope."""
import ast
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

base = Path(__file__).resolve().parents[1]
files = ["fleet_doctrine/aiscripts/order.fight.attack.object.xml",
         "fleet_doctrine/aiscripts/order.kaelith.privateer.xml",
         "fleet_doctrine/md/renab_boarding.xml"]
patch = ET.parse(base/files[0]).getroot()
hook, = [node for node in patch if node.find(".//event_object_abandoned") is not None]
assert hook.tag == "add" and hook.get("pos") == "before"
assert hook.get("sel") == "/aiscript/interrupts/handler[@ref='TargetInvalidHandler']"
handler = hook.find("handler")
events = handler.find("conditions/check_any")
assert {n.tag for n in events} == {"event_object_abandoned", "event_object_changed_true_owner"}
assert all(n.get("object") == "$primarytarget" for n in events)
actions = handler.find("actions")
assert [x.tag for x in actions] == ["set_value", "set_value", "set_value", "do_if",
                                  "stop_shooting", "cancel_order"]
assert actions[0].get("exact") == "this.assignedcontrolled.order"
assert actions[-1].get("order") == actions[0].get("name")
assert actions.find("set_value[@name='$renabFinished']").get("exact") == "true"

# Compare the unchanged attack and boarding patches, and the cover-order block
# in the privateer controller, which now also handles shield recovery.
def canonical(node):
    return ET.canonicalize(ET.tostring(node, encoding="unicode"), strip_text=True)

patch.remove(hook)
with ZipFile(base/"Fleet-Doctrine-1.75.zip") as previous:
    assert canonical(patch) == canonical(ET.fromstring(previous.read(files[0])))
    for path in files[1:]:
        doc = ET.parse(base/path).getroot()
        parent, = doc.findall(".//set_value[@name='$helper.pilot.$renabPrivateerCover']/..")
        tag = parent.find("set_value[@name='$helper.pilot.$renabPrivateerCover']")
        assert tag.get("exact") == "$coverOrder"
        assert parent.find("set_value[@name='$helper.pilot.$renabSecurityOrder']").get("exact") == tag.get("exact")
        parent.remove(tag)
        old = ET.fromstring(previous.read(path))
        if path.endswith('privateer.xml'):
            old_parent, = old.findall(".//set_value[@name='$helper.pilot.$renabSecurityOrder']/..")
            assert canonical(parent) == canonical(old_parent)
        else:
            # Only focus allocation and the staging retry interval may differ.
            for tree in (doc, old):
                libraries, = tree.findall(".//library[@name='RenabAssignFocus']/..")
                libraries.remove(libraries.find("library[@name='RenabAssignFocus']"))
            retry, = doc.findall(".//set_value[@name='$run.$retryWing'][@exact='player.age + (if $staging then 1s else 4s)']")
            retry.set("exact", "player.age + 4s")
            assert canonical(doc) == canonical(old)

# Evaluate the actual boolean comparisons with fixture values for X4 object
# properties. No simulator for engine event scheduling or order removal.
def cancels(ship="RAC-867", prize="[0x8ae72]", **changes):
    attack = "Attack/" + ship
    state = {
        "event.object.isclass.ship": True, "event.object": prize,
        "event.name": "event_object_abandoned", "event.param": None,
        "faction.ownerless": "ownerless", "@$primarytarget.exists": True,
        "@$primarytarget": prize, "$primarytarget.isplayerowned": False,
        "$primarytarget": prize, "this.assignedcontrolled.isplayerowned": True,
        "this.assignedcontrolled.pilot": ship, "this": ship,
        "this.assignedcontrolled": "actor/" + ship, "player.controlled": "other",
        "player.occupiedship": "other", "@this.assignedcontrolled.order.id": "Attack",
        "@this.assignedcontrolled.order.$primarytarget": prize,
        "this.assignedcontrolled.order": attack, "@this.$renabDryOrder.exists": True,
        "this.$renabDryOrder": attack, "@this.$renabPrivateerCover.exists": False,
        "this.$renabPrivateerCover": None, "@this.$renabSecurityOrder": None,
    }
    state.update(changes)
    import re
    tokens = re.compile("|".join(re.escape(k) for k in sorted(state, key=len, reverse=True)))
    for condition in handler.findall("conditions/check_value"):
        expr = tokens.sub(lambda m: repr(state[m.group()]), condition.get("value"))
        tree = ast.parse(expr, mode="eval")
        assert all(isinstance(n, (ast.Expression, ast.BoolOp, ast.Compare, ast.Constant,
                                  ast.Eq, ast.NotEq, ast.And, ast.Or, ast.Not, ast.UnaryOp))
                   for n in ast.walk(tree))
        if not eval(compile(tree, "abandonment condition", "eval"), {"__builtins__": {}}):
            return False
    return True

for pilot in ("RAC-867", "ORN-747", "PHF-703", "MSA-026"):
    assert cancels(pilot)
    assert cancels(pilot, **{"event.name": "event_object_changed_true_owner", "event.param": "ownerless"})
    assert not cancels(pilot, **{"event.name": "event_object_changed_true_owner", "event.param": "newrepublic"})
for key, value in [("event.object", "elsewhere"), ("@this.assignedcontrolled.order.id", "Board"),
                   ("this.assignedcontrolled.order", "Manual"), ("this.assignedcontrolled.order", "DockAt"),
                   ("@this.assignedcontrolled.order.$primarytarget", "another target"),
                   ("@this.$renabDryOrder.exists", False), ("this.assignedcontrolled.pilot", "other"),
                   ("this.assignedcontrolled.isplayerowned", False), ("$primarytarget.isplayerowned", True),
                   ("player.controlled", "actor/RAC-867"), ("player.occupiedship", "actor/RAC-867")]:
    assert not cancels(**{key: value}), key
cover = {"@this.$renabDryOrder.exists": False, "@this.$renabSecurityOrder": "Attack/RAC-867"}
assert not cancels(**cover)
cover.update({"@this.$renabPrivateerCover.exists": True, "this.$renabPrivateerCover": "Attack/RAC-867"})
assert cancels(**cover)
assert not cancels(**cover, **{"this.assignedcontrolled.order": "Manual"})
print("PASS: AHA-125 conditions, attack ownership, cover isolation and authorization parity")
