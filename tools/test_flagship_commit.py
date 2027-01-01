"""Exercise the actual Mission Director commit predicates with simulated fleet links."""
from pathlib import Path
from xml.etree import ElementTree as ET

doc = ET.parse(Path(__file__).resolve().parents[1] / 'fleet_doctrine/md/JFD_Replacements.xml')
def actions(name):
    return doc.find(f".//library[@name='{name}']/actions")

verify = actions('VerifySuccession')
assert actions('TryDelivery').find("./do_else/include_actions[@ref='VerifySuccession']") is not None
assert verify.find("./do_if[@value='$confirmed']/include_actions[@ref='Deliver']") is not None
assert verify.find("./do_else/set_value[@name='$j.$state']").get('exact') == "'Awaiting succession'"
assert not verify.findall('.//create_order')
assert not verify.findall('.//remove_order')
assert actions('HandBack').find(".//set_value[@name='$j.$confirmedLink']") is not None
assert '$childCodes' in ET.tostring(actions('ResolveActing'), encoding='unicode')
assert actions('FleetDefaults').find(".//do_if[@value='$unsettled']/continue") is not None

# Every term in the explicit transfer gate must be independently necessary.
gate = verify.find('do_if').get('value')
vacant = verify.find('do_elseif').get('value')
def evaluate(expr, facts):
    for field in sorted(facts, key=len, reverse=True):
        expr = expr.replace(field, repr(facts[field]))
    assert '$' not in expr
    return eval(expr, {"__builtins__": {}})

linked = {'$acting': 'escort', '@$j.$returnRequested': True, '@$seat.{1}': 'escort',
          '$acting.isoperational': True, '$acting.isplayerowned': True,
          '$acting.commander': 'flagship', '$new': 'flagship',
          '$acting.assignment': 'follow', '$seat.{2}': 'follow',
          '$acting.subordinategroupid': 3, '$seat.{3}': 3,
          '$new.commander': None, '$new.fleetunit': False, '@$new.fleetunits.count': 0}
assert evaluate(gate, linked)
for key, value in linked.items():
    assert not evaluate(gate, {**linked, key: not value}), key
empty = dict.fromkeys(('$survivors', '$acting', '@$j.$returnRequested',
                       'Events.$successors.{$key}?', 'Events.$promotionCodes.{$key}?'), False)
assert evaluate(vacant, empty)
for key in empty:
    assert not evaluate(vacant, {**empty, key: True}), key
branch = verify.find('./do_if/do_for_each/do_if').get('value')
assert '$branch.$cmd.toplevelcommander != $new' in branch
assert verify.find("./do_if/do_for_each/do_if/set_value[@name='$confirmed']").get('exact') == 'false'
