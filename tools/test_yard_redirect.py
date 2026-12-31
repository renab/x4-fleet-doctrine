"""Evaluate the shipped MD yard and cancellation predicates without starting X4."""
from pathlib import Path
from xml.etree import ElementTree as ET
from types import SimpleNamespace as Obj
from itertools import product
import re

doc = ET.parse(Path(__file__).resolve().parents[1]/"fleet_doctrine/md/JFD_Replacements.xml")
lib = {e.get('name'):e.find('actions') for e in doc.findall('cues/library')}
purchase = lib['Purchase']
access = lib['YardAccess']
dispatch = doc.find(".//cue[@name='Dispatch']/actions/do_for_each")
assert dispatch[2].find("include_actions[@ref='YardAccess']") is not None
assert dispatch[2].find("do_if[@value='not $blocked']/continue") is not None
assert purchase.find("do_for_each/include_actions[@ref='YardAccess']") is not None
assert len(doc.findall(".//remove_build")) == 1
assert len(doc.findall(".//add_build_to_construct_ship")) == 1
assert purchase.find(".//do_if[@value='$j.$yardCode?']//remove_build") is not None
assert purchase.find(".//do_if[@value='$j.$yardCode?']//add_build_to_construct_ship") is None
assert purchase.find(".//do_else/add_build_to_construct_ship") is not None
assert len([n for n in purchase.iter('do_if') if '$db.$reserve' in n.get('value')]) == 2
assert 'blacklistgroup.civilian' in ET.tostring(purchase, encoding='unicode')
for policy in ('$group', 'blacklistgroup.civilian'):
    for kind in ('sectoractivity','sectortravel','objectactivity'):
        assert '{blacklisttype.'+kind+'}.{'+policy+'}' in ET.tostring(access,encoding='unicode')

def evaluate(expr, **values):
    expr = re.sub(r'\$sourceYard.builds\.(\w+).indexof\.\{\$(old|j.\$task)\}',r'\1',expr)
    expr = expr.replace('$','').replace('@','').replace(' le ',' <= ').replace(' ge ',' >= ').replace('0Cr','0')
    return eval(expr, {'__builtins__':{}}, values)

same, queued = (purchase.find(f".//set_value[@name='${key}']").get('exact') for key in ('sameBuild','queuedOnly'))
cancel = next(n.get('value') for n in purchase.iter('do_if') if n.find('remove_build') is not None)
def eligible(**changes):
    old = Obj(exists=True, iscancelled=False, isshipbuild=True, faction=1, macro='a',
              isprocessing=False, buildobject=None, buildprocessor=None, price=0, transferredamount=0)
    env = dict(old=old, sourceYard=Obj(idcode='origin'), best=Obj(idcode='destination'),
               j=Obj(macro='a',yardCode='origin'), faction=Obj(player=1),queued=True,inprogress=False,todelete=False)
    for key,val in changes.items():
        if hasattr(old,key): setattr(old,key,val)
        else: env[key]=val
    env['sameBuild']=evaluate(same,**env)
    env['queuedOnly']=evaluate(queued,**env)
    return evaluate(cancel,**env)
assert eligible()
for key,val in dict(exists=False, iscancelled=True, isshipbuild=False, faction=2, macro='b',
                    isprocessing=True,buildobject=1,buildprocessor=1,price=1,transferredamount=1,
                    queued=False,inprogress=True,todelete=True,sourceYard=Obj(idcode='other')).items():
    assert not eligible(**{key:val}),key
settle=lib['SettleRedirect'].find('do_if')
assert settle.find('transfer_money').get('amount')=='$j.$paid'
assert settle.find('transfer_money').get('result')=='$returnedFee'
assert settle.find("do_if/set_value[@name='$j.$paid']").get('operation')=='subtract'
assert settle.find("do_if[@value='$j.$paid gt 0Cr']") is not None
assert settle.find("do_else/remove_value[@name='$j.$yardCode']") is not None
for cancelled, processing, hull, queued, inprogress in product((False,True),repeat=5):
    task=Obj(exists=True,iscancelled=cancelled,isprocessing=processing,buildobject=hull)
    result=evaluate(settle.get('value'),player=Obj(age=20),sourceYard=Obj(isoperational=True,
        isplayerowned=False,owner=2,idcode='origin'),j=Obj(task=task,next=10,payee=2,yardCode='origin'),
        queued=queued,inprogress=inprogress)
    assert result == (cancelled and not any((processing,hull,queued,inprogress)))
print('PASS yard restrictions, purchase separation, build identity, queue state, refund guards')
