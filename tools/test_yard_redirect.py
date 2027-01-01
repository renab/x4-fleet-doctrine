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
assert purchase.find(".//do_elseif/add_build_to_construct_ship") is not None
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
assert settle.find('transfer_money').get('result') is None
assert settle.find("set_value[@name='$returnedFee']").get('exact')=='player.money - $beforeRefund'
assert settle.find("set_value[@name='$beforeRefund']").get('exact')=='player.money'
actions = list(settle)
sent = actions.index(settle.find("set_value[@name='$j.$refundSent']"))
transfer = actions.index(settle.find('transfer_money'))
assert sent < transfer < actions.index(settle.find("set_value[@name='$returnedFee']"))
gate = dispatch[1].find('do_if')
assert gate.find('continue') is not None
assert gate.get('value') == "$j.$state == 'Awaiting refund' or @$j.$refundSent"
assert settle.find('do_if').find("remove_value[@name='$j.$refundSent']") is not None
valid_delta = settle.find('do_if').get('value').replace(' gt ',' > ')
for amount in (0, -100, 1, 19618882, 19618883):
    delta = evaluate(settle.find("set_value[@name='$returnedFee']").get('exact'),
                     player=Obj(money=100000000+amount),beforeRefund=100000000)
    assert evaluate(valid_delta,returnedFee=delta,j=Obj(paid=19618882)) == (0 < amount <= 19618882)
for state,sent,stop in [('Awaiting refund',False,True),('Verify refund',True,True),
                        ('Partial refund',False,False),('Confirming cancellation',False,False)]:
    assert evaluate(gate.get('value'),j=Obj(state=state,refundSent=sent)) == stop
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

# A player entity isn't a controllable. Test all route and blacklist expressions.
context = lib['YardContext']
for block in (context, access, purchase):
    assert 'player.entity' not in ET.tostring(block, encoding='unicode')
for query in list(access.iter('set_value')) + list(purchase.iter('set_value')) + list(purchase.iter('do_if')):
    expr = query.get('exact',query.get('value',''))
    if '.isblacklisted.' in expr or '.gatedistance.' in expr:
        assert expr.count('}.{$reference}') == expr.count('.isblacklisted.') + expr.count('.gatedistance.')
valid = context.find("set_value[@name='$canCheckYard']").get('exact')
for live,owned,ship in product((True,False),repeat=3):
    assert evaluate(valid,anchor=Obj(exists=True),reference=Obj(isoperational=live,
        isplayerowned=owned,isclass=Obj(ship=ship))) == (live and owned and ship)
assert dispatch[2].find("do_if[@value='not $canCheckYard']/continue") is not None
assert purchase.find("do_if[@value='not $canCheckYard']/set_value[@name='$yards']").get('exact') == '[]'

# Evaluate actual preflight and cash-only thresholds in credits.
credit = next(x.get('value') for x in purchase.findall('do_if')
              if x.find("set_value[@name='$recoverable']") is not None)
assert purchase.find("set_value[@name='$recoverable']").get('exact') == '0Cr'
assert purchase.find("do_if/set_value[@name='$recoverable']").get('exact') == '$j.$paid'
quote, redirect = [x.get('value') for x in purchase.iter('do_if') if '$db.$reserve' in x.get('value')]
charge = next(x.get('value') for x in purchase.iter('do_elseif') if x.find('add_build_to_construct_ship') is not None)
assert 'recoverable' not in charge
def gate(expr, **env):
    return evaluate(expr.replace('?','').replace(' lt ',' < ').replace(' gt ',' > '),**env)

paid = 19618882
for yard,ticket,retiring,slot,exists,cancelled in product((False,True),repeat=6):
    job=Obj(yardCode=yard,ticket=ticket,retiring=retiring,plan=Obj(slot=slot),
            task=Obj(exists=exists,iscancelled=cancelled),paid=paid)
    assert gate(credit,j=job) == (yard and exists and not any((ticket,retiring,slot,cancelled)))
for cash, refund, price, allowed, settled in [
    (3238730,paid,12857612,True,False), (3238730,paid,12857613,False,False),
    (9999999,paid,paid,False,False), (10000000,paid,paid,True,False),
    (10000000+paid-1,0,paid,False,False), (10000000+paid,0,paid,True,True),
    (0,0,0,True,True)]:
    env=dict(player=Obj(money=cash),recoverable=refund,price=price,fee=price,
             db=Obj(reserve=10),best=True,own=price==0)
    assert gate(quote,**env) == (not allowed)
    assert gate(redirect,**env) == allowed
    assert gate(charge,**env) == settled
print('PASS live ship references, isolated prepayment, exact reserve boundaries and settled cash')
