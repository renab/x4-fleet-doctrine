"""Exercise Fleet Doctrine's shipped navigation-independent replacement guards offline."""
import re
import test_orphan_branches as md
from test_orphan_branches import Ref, library, run, doc

# Extend the existing MD interpreter only for times and ware membership.
original = md.ev
def evaluate(expr):
    expr = re.sub(r'(\d+)s\b', r'\1', expr)
    if expr == 'not $fit.wares.{$part}.exists':
        return md.env['$part'] not in md.env['$fit']['wares']['list']
    return original(expr)
md.ev = evaluate

def simulate(delay=7.7, extra=None, equipment=None, manual=False, other=False, busy=False):
    yard, cmd = Ref(), Ref()
    def loadout(wares):
        return Ref(wares=Ref(list=wares, count=len(wares)))
    job = Ref({'$startedAt':100, '$orderedAt':50, '$macro':'fighter',
               '$yardCode':'yard', '$load':loadout(['shield','engine']), '$role':'defence'})
    def ship():
        obj = Ref(isoperational=True, isplayerowned=True, isclass=Ref(ship_s=True),
                  dock=Ref(container=yard), macro='fighter', spawntime=100+delay,
                  assignedpilot=True, orders=[], loadout=loadout(equipment or ['engine','shield']))
        obj['order'] = obj['defaultorder'] = Ref(id='Wait')
        return obj
    hull = ship()
    if manual:
        hull['orders'] = ['DockAt']
    if busy:
        hull['commander'] = cmd
    ships = [hull]
    if extra:
        ships.append(ship())
    jobs = [job]
    if other:
        jobs.append(Ref({'$macro':'fighter', '$originYard':yard, '$startedAt':105, '$startSignal':1}))
    md.env = {'$j':job, '$db':Ref({'$jobs':jobs}), '$yard':yard, '$cmd':cmd,
              '$yardsChecked':{yard:ships}, '$matches':[], 'player':Ref()}
    run(library('LateFighter'))
    return len(md.env['$matches'])

assert simulate() == simulate(0) == simulate(10) == 1
assert simulate(-0.01) == simulate(10.01) == 0
assert simulate(extra=True) == 2  # uniqueness gate rejects this
assert simulate(manual=True) == simulate(busy=True) == simulate(other=True) == 0
assert simulate(equipment=['engine','gun']) == simulate(equipment=['engine']) == 0
cue = doc.find(".//cue[@name='ReconcileDeliveries']/actions")
steps = [a.get('value','') or a.get('ref','') for a in cue.iter()]
assert steps.index('DeliveryGap') < steps.index('LateFighter') < steps.index('$matches.count != 1')
assert any('not $matches.count and not $batch and not @$j.$tiedStart' in s for s in steps)
assert not any(a.tag in ('create_order','cancel_order','transfer_money','add_build_to_construct_ship')
               for a in library('LateFighter').iter())

purchase = library('Purchase')
shelf = next(a for a in purchase if a.find(".//set_value[@name='$j.$shelved']") is not None)
def dormant(**props):
    job = Ref({'$state':'No exact yard','$queued':True,'$paid':0})
    for key in ('task','ticket','builtShip','yardCode','constructionHull','retiring','delivering','paid','buildCancelled'):
        if key in props:
            job['$'+key] = props[key]
    md.env = {'$j':job,'$best':props.get('best'), '$hullOwned':props.get('owned'),
              '$hullOffered':props.get('offered')}
    return bool(evaluate(shelf.get('value')) and evaluate(shelf.find('do_if').get('value')))
assert dormant()
for key in ('task','ticket','builtShip','yardCode','constructionHull','retiring','delivering','paid',
            'buildCancelled','owned','offered','best'):
    assert not dormant(**{key:1}), key
assert '900s' in shelf.find(".//set_value[@name='$j.$next']").get('exact')
wake = doc.find(".//cue[@name='RefreshSuppliers']//do_for_each[@name='$waiting']/do_if")
assert '$changed' in wake.get('value') and 'player.blueprints.' in wake.get('value')
assert wake.find('set_value').get('exact') == 'player.age'
assert not any(a.tag=='add_build_to_construct_ship' for a in wake.iter())
print('PASS delayed unique hull, competing claims, order safety, parked records and supplier refresh')
