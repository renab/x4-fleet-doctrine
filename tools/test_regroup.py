"""Check the 1.65 regroup change against the 1.64 baseline decision."""
from pathlib import Path
from itertools import product
from zipfile import ZipFile
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[1]
name = 'fleet_doctrine/aiscripts/interrupt.attacked.xml'
with ZipFile(root/'Fleet-Doctrine-1.64.zip') as z:
    old = ET.fromstring(z.read(name))
new = ET.parse(root/name).getroot()

def rules(doc):
    assert len(doc.findall('.//remove_value')) == 1
    assert doc.find('.//remove_value').get('name') == '$attackrespond'
    assert doc.find('.//cancel_order') is None
    return [n.get('value') for n in doc.iter('do_if')]

before = rules(old)
after = rules(new)
assert before[0] == after[0] and before[2:] == after[2:]
assert "response.id == 'auto'" in after[0]
assert "event.object.orders.count == 1" in after[0]
assert "$jfdRecall.{4} == event.object.order" in after[1]
assert "$jfdRecall.{3} == 'rejoin'" in after[1]
assert before[1].rsplit(' and (',1)[0] == after[1].rsplit(' and (',1)[0]

def decision(rule,role,moving,repair):
    scope,tail = rule.rsplit(' and (',1)
    roles = scope.split('(@$jfdRecall.{24} == ',1)[1].split(')',1)[0]
    allowed = roles.replace("@$jfdRecall.{24} == ","").replace("'","").split(" or ")
    facts = {"@$jfdRecall.{24} == 'CAP'": role == 'CAP',
             "@$jfdRecall.{1}.order.id == 'MoveWait'": moving,
             "@$jfdRecall.{26}": repair}
    tests = [facts[key] for key in tail.removesuffix(')').split(' or ')]
    return role in allowed and any(tests)

changes = []
for args in product(['CAP','Strike','Screen','Line'],[False,True],[False,True]):
    role,moving,repair = args
    current = decision(after[1],*args)
    assert current == (role=='CAP' or (role=='Strike' and (moving or repair)))
    if current != decision(before[1],*args):
        changes.append(args)
assert changes == [('CAP',False,False)]
print('16 regroup decisions passed. Only CAP before withdrawal and outside recovery changed.')
