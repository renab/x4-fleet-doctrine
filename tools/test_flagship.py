"""Exercise both actual AI hooks with the order state of an autonomous carrier."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

diff = ET.parse(Path(__file__).resolve().parents[1]/'fleet_doctrine/aiscripts/move.attack.object.capital.xml')
restore, apply = [n for n in diff.findall('add') if '$jfdFlagSaved' in ET.tostring(n, encoding='unicode')]
assert 'following-sibling' in apply.get('sel')
assert {n.tag for hook in (restore,apply) for n in hook.iter()} <= {
    'add','do_if','do_elseif','set_value','remove_value','debug_text'}
base = dict.fromkeys(('this.ship.isplayerowned','this.ship.isoperational','this.ship.subordinates.count',
    'player.entity.$JFD_Enabled','player.entity.$JFD_Schema','player.entity.$JFD_Session',
    '$target.isoperational','$target.isclass.ship','this.ship.mayattack.{$target}',
    'this.ship.dps.turrets.all','this.ship.maxshield'),1)
base.update({'this.ship.type':'carrier','shiptype.carrier':'carrier','this.ship':'ship',
    'this.ship.primarypurpose':'fight','purpose.fight':'fight','this.ship.pilot':'pilot','this':'pilot',
    'this.ship.order':'default','this.ship.defaultorder':'default','this.ship.order.id':'RenabSectorDefense',
    'this.ship.sector':'here','$target.sector':'here','this.ship.idcode':'lead',
    'this.ship.hullpercentage':100,'this.ship.shieldpercentage':100,'$iscarrier':True,
    '$minoperationalrange':24000,'$maxoperationalrange':36000,'$minrange':6000,'$maxrange':9000,
    '$pursuedistance':50000,'this.ship.maxradarrange':40000,'this.ship.maxcombatrange.lasers.all':8000})

def evaluate(expr, data):
    # Keep the X4 field names intact and evaluate only the subset used by these hooks.
    def lookup(key):
        if key.endswith('?'):
            return key[:-1] in data
        if key.endswith('.indexof.{this.ship.idcode}'):
            values=data.get('player.entity.$JFD_Flagships',[])
            return values.index(data['this.ship.idcode'])+1 if data['this.ship.idcode'] in values else 0
        if key.endswith('.{$jfdFlagIndex + 1}'):
            return data['player.entity.$JFD_Flagships'][data['$jfdFlagIndex']]
        if key.startswith('$jfdFlagSaved.'):
            return data['$jfdFlagSaved'][int(key[-2])-1]
        return data.get(key,0)
    expr=expr.replace('@','').replace(' gt ',' > ').replace(' ge ',' >= ').replace('0m','0')
    expr=re.sub(r"\[('[^]]+')\]\.indexof\.\{([^}]+)\}",r"(\2 in [\1])",expr)
    expr=re.sub(r'\[([^\]]+)\]\.min',r'min(\1)',expr)
    if expr.startswith('if '):
        cond, branches=expr[3:].split(' then ')
        yes,no=branches.split(' else ')
        return evaluate(yes if evaluate(cond,data) else no,data)
    expr=re.sub(r"'[^']*'|(?:\$\w+|this|player|shiptype|purpose)(?:\.(?:\$?\w+|\{[^}]+\}))*\??",
        lambda m:m[0] if m[0].startswith("'") else 'L('+repr(m[0])+')',expr)
    return eval(expr,{'__builtins__':{}, 'L':lookup,'min':min,'true':True,'false':False,'null':None})

def run(hook,d):
    taken=False
    for n in hook:
        if n.tag in ('do_if','do_elseif'):
            if n.tag=='do_elseif' and taken:
                continue
            taken=bool(evaluate(n.get('value'),d))
            if taken:
                run(n,d)
        elif n.tag=='set_value':
            d[n.get('name')]=evaluate(n.get('exact'),d)
        elif n.tag=='remove_value':
            del d[n.get('name')]

def check(fields, expected=None):
    d={**base,**fields}
    keys=('$iscarrier','$minoperationalrange','$maxoperationalrange','$frontweapon')
    state=lambda:tuple(d.get(k) for k in keys)
    before=state()
    run(apply,d)
    assert state()==(expected or before), (fields,state())
    assert ('$jfdFlagSaved' in d)==bool(expected)
    d['this.ship.orders.count']=1
    run(restore,d)
    run(apply,d)
    assert state()==before and '$jfdFlagSaved' not in d

for order in ('RenabSectorDefense','Patrol','ProtectStation','ProtectShip','ProtectPosition'):
    check({'this.ship.order.id':order},(False,6000,9000,None))
check({'$frontweapon':1},(False,4800,7200,1))
check({'player.entity.$JFD_Flagships':['other','Rear','lead','Carrier']})
check({'$iscarrier':False,'$frontweapon':2,'$pursuedistance':20000,
       'player.entity.$JFD_Flagships':['lead','Rear']},(True,12000,18000,None))
for field in ('this.ship.commander','this.ship.orders.count','this.ship.hasorderloop','this.ship.dock',
              'this.ship.ismission','this.ship.assigneddock','this.ship.subordinategroupdockoverride',
              'this.ship.boardingoperation','this.ship.boardingoperations.count','$disable','$jfdGuard',
              '$target.isplayerowned','$target.boardingoperation','$target.boardingoperations.count'):
    check({field:1})
for field in ('this.ship.isplayerowned','this.ship.subordinates.count','this.ship.mayattack.{$target}',
              'this.ship.dps.turrets.all','this.ship.hullpercentage','this.ship.shieldpercentage',
              'player.entity.$JFD_Enabled','$target.isoperational','$target.isclass.ship'):
    check({field:0})
for order in ('Attack','SupplyFleet','MoveWait','Dock','SiegeStation','Wait'):
    check({'this.ship.order.id':order})
for field in ('player.controlled','player.occupiedship'):
    check({field:'ship'})
for field in ('this.ship.order','this.ship.type','this.ship.primarypurpose','$target.sector','this.ship.pilot'):
    check({field:'other'})
print('PASS autonomous flagship modes, native restoration and order protection')
