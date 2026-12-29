"""Saved-order compatibility, contested marks and same-tick retry gates."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from test_corvette_lasers import evaluate

repo = Path(__file__).resolve().parents[1]
folder = 'fleet_doctrine/aiscripts/'
raid = folder + 'order.kaelith.privateer.xml'
crew = folder + 'order.renab.crew.xml'

def positions(root):
    blocking = {'wait', 'label', 'move_to', 'move_undock', 'run_script', 'wait_for_event'}
    return [(x.tag, x.get('name')) for x in root.iter() if x.tag in blocking]

with ZipFile(repo/'Fleet-Doctrine-1.88.zip') as old:
    for file in (raid, crew):
        current = ET.parse(repo/file).getroot()
        previous = ET.fromstring(old.read(file))
        assert positions(current) == positions(previous)
        assert ET.tostring(current.find('order')) == ET.tostring(previous.find('order'))

c = ET.parse(repo/crew)
gate = c.find('attention/actions/do_if')
assert 'this.ship.order == this.ship.defaultorder' in gate.get('value')
assert gate[0].tag == 'set_order_syncpoint_reached' and gate[0].get('order') == 'this.ship.defaultorder'
assert gate[1].tag == 'signal_objects'
assert c.find('attention/actions/wait').get('exact') == '30s'

ai = ET.parse(repo/raid)
def block(name):
    return ai.find(f".//actions[@name='{name}']")

read = block('JFD_ReadPursuits')
claim = block('JFD_ClaimPursuit')
assert not positions(read) and not positions(claim)
assert read.find(".//do_for_each[@in='global.$RenabBoardRuns']") is not None
assert 'not $survey' in claim.find('do_if').get('value')
assert claim.find(".//set_value[@name='$jfdLease.$until']").get('exact') == 'player.age + 30s'
expired = read.find('do_for_each/do_if').get('value')
live = {'@$jfdKey.isoperational':True, '$jfdKey.isplayerowned':False,
        '@$jfdEntry.$lead.isoperational':True, '$jfdEntry.$lead.isplayerowned':True,
        '@$jfdEntry.$order.exists':True, '$jfdEntry.$lead.defaultorder':'order1',
        '$jfdEntry.$order':'order1', '$jfdEntry.$lead.sector':'Uyter',
        '$jfdKey.sector':'Uyter', '$jfdEntry.$until':30, 'player.age':29}
assert not evaluate(expired,live)
for field,value in [('player.age',30),('$jfdEntry.$lead.defaultorder','order2'),
                    ('$jfdKey.sector','Nazzri'),('$jfdKey.isplayerowned',True),
                    ('@$jfdEntry.$lead.isoperational',False),('@$jfdEntry.$order.exists',False)]:
    assert evaluate(expired,{**live,field:value})
other = read.find('do_for_each/do_elseif').get('value')
for lead in ('FSV-708','SFZ-375'):
    for incumbent in ('FSV-708','SFZ-375'):
        assert evaluate(other,{'$jfdEntry.$lead':incumbent,'$lead':lead}) == (lead != incumbent)
drop = block('JFD_DropPursuit').find('do_if').get('value')
for token in (1,2):
    assert evaluate(drop,{'@$jfdLease':1,'$jfdLease':1,
                          '@global.$JFDPursuits.{$jfdLease.$mark}':token}) == (token == 1)
assert ai.find("on_abort/include_interrupt_actions[@ref='JFD_DropPursuit']") is not None
actions = ai.find('attention/actions')
steps = list(actions)
labels = {n.get('name'):i for i,n in enumerate(steps) if n.tag=='label'}
def section(start, end):
    return ''.join(ET.tostring(n,encoding='unicode') for n in steps[labels[start]:labels[end]])
evaluation = section('evaluate','commitCapture')
assert evaluation.index('JFD_ReadPursuits') < evaluation.index('@$jfdTaken.{$c}') < evaluation.index('name="$target" exact="$c"')
assert evaluation.index('JFD_ClaimPursuit') < evaluation.index('resume label="rally"')
for start,end in [('shadow','replot'),('replot','dropcontact'),('commitCapture','watch'),
                  ('checkBailout','withdraw'),('cutwatch','closeBailout')]:
    assert 'JFD_ClaimPursuit' in section(start,end) and '$jfdConflict' in section(start,end)
for name,route in [('Combat','watch'),('Balance','watch'),('Evaluate','release')]:
    key = '$jfd'+name+'Passes'
    condition = actions.find(f"do_if[@value='{key} gt 4']")
    assert condition.find('resume').get('label') == route
    reset = actions.find(f"do_if[@value='@$jfd{name}At != player.age']")
    assert reset.find(f"set_value[@name='{key}']").get('exact') == '0'
    assert [evaluate(condition.get('value'),{key:i}) for i in range(1,6)] == [False]*4+[True]
assert 'resume label="scan"' in section('release','rally')
assert '<wait ' in section('watch','checkBailout') and '<wait ' in section('closeBailout','recoverLarge')
print('PASS saved positions, crew sync, ownership, expiry, stale abort, live rechecks and retry limits')
