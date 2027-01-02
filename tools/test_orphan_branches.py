"""Offline branch scenarios against the packaged Mission Director actions.

Only the subset used by ReconcileBranches and its two helper libraries is
interpreted. Native feasibility is mocked. The tests exercise queue mutation,
not in-engine navigation or the native assignment order.
"""
import re
from pathlib import Path
from xml.etree import ElementTree as ET
doc = ET.parse(Path(__file__).resolve().parents[1] / 'fleet_doctrine/md/JFD_Replacements.xml')

def library(n):
    return doc.find(f".//library[@name='{n}']/actions")

class Ref(dict):

    def __eq__(self, v):
        return self is v

    def __ne__(self, v):
        return self is not v

    def __bool__(self):
        return True
    __hash__ = object.__hash__

class Skip(Exception):
    pass

class Stop(Exception):
    pass

def lookup(path):
    """Resolve an MD field or existence check against the synthetic fleet."""
    if path.startswith('['):
        a, b = path.split('].indexof.')
        return ev(b[1:-1]) in [ev(t) for t in a[1:].split(',')]
    if path.startswith('assignment.'):
        return path[11:]
    if path == 'player.age':
        return 1
    v = env
    for field in re.findall('\\{[^}]+\\}|[^.{}]+', path.rstrip('?')):
        if field.startswith('{'):
            if path.endswith('}?'):
                return ev(field[1:-1]) in v
            field = ev(field[1:-1])
        if field == 'indexof':
            continue
        if field == 'count':
            return len(v or [])
        if field == 'canuseassignment':
            return True
        if isinstance(v, list):
            return field in v
        if v is None:
            return False if path.endswith('?') else 0
        if path.endswith('?') and path.endswith('.' + str(field) + '?'):
            return field in v
        v = v.get(field)
    return v

def ev(x):
    """Translate conditions from the trusted local MD file only."""
    if x.startswith('table['):
        return Ref(((k, ev(v)) for k, v in (a.split('=', 1) for a in x[6:-1].split(',')))) if x != 'table[]' else Ref()
    if x == '[]':
        return []
    if x == "'$' + $claim.$code":
        return '$' + env['$claim']['$code']
    if x == "'$' + $sourceCode":
        return '$' + env['$sourceCode']
    if x.startswith('if $j.$ticket?'):
        return None if '$ticket' in env['$j'] else env['Events']['$successors'].get('$' + env['$j']['$code'])
    x = x.replace("$duplicates.{'$' + $claim.$code}?", 'true' if '$' + env.get('$claim', {}).get('$code', '') in env.get('$duplicates', {}) else 'false')
    x = x.replace('@', '').replace('0Cr', '0').replace(' gt ', ' > ').replace(' lt ', ' < ').replace(' le ', ' <= ').replace(' ge ', ' >= ')
    x = x.replace("['Check commander','Delivery paused'].indexof.{$claim.$state}", "($claim.$state == 'Check commander' or $claim.$state == 'Delivery paused')")
    x = re.sub("'[^']*'|\\[assignment[^]]+\\]\\.indexof\\.\\{[^}]+\\}|(?:\\$\\w+|Events|global|assignment|player)(?:\\.(?:\\$?\\w+|\\{[^}]+\\}))*\\??", lambda m: m[0] if m[0][0] == "'" else 'L(' + repr(m[0]) + ')', x)
    return eval(x, {'__builtins__': {}, 'L': lookup, 'true': True, 'false': False, 'null': None})

def run(nodes):
    """Run actions in document order and fail on unknown action types."""
    matched = False
    for a in nodes:
        t = a.tag
        n = a.get('name')
        v = a.get('value')
        if t in ('do_if', 'do_elseif', 'do_else'):
            if t == 'do_if':
                matched = False
            if not matched and (not v or ev(v)):
                matched = True
                run(a)
        elif t == 'set_value':
            h = env
            for k in n.split('.')[:-1]:
                h = h[k]
            key = n.split('.')[-1]
            val = ev(a.get('exact'))
            if key == '{$claimKey}':
                key = env['$claimKey']
            h[key] = val if not a.get('operation') else h[key] + val
        elif t == 'append_to_list':
            ev(n).append(ev(a.get('exact')))
        elif t == 'include_actions':
            run(library(a.get('ref')))
        elif t == 'write_to_logbook':
            events.append((env['$old']['$code'], env['$gid'], len(env['$batch'])))
        elif t in ('do_all', 'do_for_each', 'do_while'):
            seq = ev(a.get('in')) if t == 'do_for_each' else range(1, 1 + (int(a.get('exact')) if t == 'do_all' else 33))
            for item in list(seq):
                if t == 'do_while' and (not ev(v)):
                    break
                env[n or a.get('counter')] = item
                if a.get('valuename'):
                    env[a.get('valuename')] = seq[item]
                try:
                    run(a)
                except Skip:
                    continue
                except Stop:
                    break
        elif t == 'continue':
            raise Skip
        elif t == 'break':
            raise Stop
        else:
            raise Exception(t)

def scenario(block=None):
    """One vacant group follows a used, disabled and player-configured group."""
    global env, events
    flagship = Ref(idcode='root', isoperational=True, isclass={'ship': True}, isplayerowned=True, subordinatesingroup={1: [1]})
    oldship = Ref(isoperational=False)
    authority = Ref({'$cmd': flagship, '$mode': 'Own', '$slot': 0})
    old = Ref({'$code': 'missing', '$cmd': oldship, '$mode': 'Own', '$slot': 4, '$inherited': authority, '$groupSize': 2, '$ships': {}})
    oldplan = Ref({'$cmd': flagship, '$slot': 2, '$mode': 'Off'})
    job = Ref({'$code': 'first', '$state': 'Check commander', '$queued': 1, '$leader': oldship, '$plan': old, '$slot': 4, '$role': 'attack', '$military': 1, '$macro': 'test', '$paid': 0})
    other = Ref(job)
    other['$code'] = 'second'
    hull = Ref(isoperational=True, isplayerowned=True, orders=[], macro='test')
    hull['order'] = hull['defaultorder'] = Ref(id='Wait')
    other.update({'$delivering': True, '$builtShip': hull, '$paid': 435})
    book = {'$jobs': [job, other], '$plans': [authority, oldplan, old]}
    rules = [{1: flagship, 2: 3}]
    env = {'$db': book, 'global': {'$JFDRebuild': book}, 'Events': {'$successors': {}, '$promotionCodes': {}}, 'player': {'entity': {'$JFD_Groups': rules}}}
    events = []
    if block == 'duplicate':
        other['$code'] = 'first'
    if block == 'paid':
        job['$paid'] = 1
    if block == 'ordered':
        job['$task'] = 1
    if block == 'manual':
        hull['orders'] = ['DockAndWait']
    if block == 'assigned':
        hull['commander'] = flagship
    if block == 'ownership':
        flagship['isplayerowned'] = False
    if block == 'paused':
        authority['$mode'] = 'Paused'
    if block == 'off':
        old['$mode'] = 'Off'
    if block == 'live':
        oldship['isoperational'] = True
    if block == 'mixed':
        job['$role'] = 'defence'
    if block == 'pending':
        book['$jobs'].append(Ref({'$code': 'missing', '$state': 'Building'}))
    if block == 'unverified':
        old.pop('$inherited')
    if block == 'no slot':
        rules.extend(({1: flagship, 2: i} for i in range(4, 11)))
    if block == 'overflow':
        old['$groupSize'] = 1
    expected, slot = flagship, 4
    explicit = block in ('explicit', 'explicit follow', 'different mode', 'different supplier',
                         'missing authority', 'duplicate authority', 'no promotion evidence')
    if explicit or block in ('deputy', 'unverified deputy', 'peer', 'explicit destination', 'outside fleet'):
        promoted = Ref(idcode='acting', isoperational=True, isplayerowned=True,
                       isclass={'ship': True}, commander=flagship, assignment='follow',
                       subordinategroupid=1, toplevelcommander=flagship, subordinatesingroup={})
        env['Events']['$successors']['$missing'] = promoted
        old.pop('$inherited')
        if explicit or block in ('deputy', 'unverified deputy'):
            parent_plan = Ref({'$cmd': flagship, '$mode': 'Own', '$slot': 1, '$inherited': authority})
            if explicit:
                parent_plan.pop('$inherited')
                book['$plans'].append(parent_plan)
                if block == 'explicit follow':
                    job['$role'] = other['$role'] = 'follow'
                    old['$inherited'] = authority
                if block == 'different mode':
                    parent_plan['$mode'] = 'Ally'
                if block == 'different supplier':
                    parent_plan['$supplier'] = 'unrelated'
                if block == 'missing authority':
                    book['$plans'].remove(authority)
                if block == 'duplicate authority':
                    book['$plans'].append(Ref(authority))
            children = [] if block in ('unverified deputy', 'no promotion evidence') else [{1: promoted, 2: 'follow', 3: 1}]
            book['$jobs'].append(Ref({'$code': 'missing', '$state': 'No exact yard',
                                      '$plan': parent_plan, '$role': 'follow', '$children': children, '$paid': 0}))
            slot = 1
        else:
            peer = Ref(idcode='witness', isoperational=True, isplayerowned=True,
                       commander=promoted, assignment='attack', subordinategroupid=5)
            old['$ships'][peer] = Ref({'$code': 'witness', '$leader': oldship, '$slot': 4, '$role': 'attack'})
            old['$groupSize'] = 3
            promoted['subordinatesingroup'][5] = [peer]
            promoted['subordinategroupassignment'] = {5: 'attack'}
            group = Ref({'$cmd': promoted, '$mode': 'Own', '$slot': 5, '$groupSize': 1})
            if block != 'explicit destination':
                group['$inherited'] = authority
            if block == 'outside fleet':
                promoted['toplevelcommander'] = Ref()
            book['$plans'].append(group)
            slot = 5
        expected = promoted
    rejected = block not in (None, 'deputy', 'peer', 'explicit', 'explicit follow')
    size = len(book['$jobs'])
    for _ in range(2):
        run(library('ReconcileBranches'))
    assert events == ([] if rejected else [('missing', slot, 2)]), (block, events)
    assert len(book['$jobs']) == size and other['$paid'] == 435 and (other['$builtShip'] == hull)
    assert job['$leader'] == (oldship if rejected else expected)


for case in ['explicit', 'explicit follow', 'different mode', 'different supplier', 'missing authority',
             'duplicate authority', 'no promotion evidence', None, 'deputy', 'unverified deputy', 'peer', 'explicit destination', 'outside fleet', 'duplicate', 'paid', 'ordered', 'manual', 'assigned', 'ownership', 'paused', 'off', 'live', 'mixed', 'pending', 'unverified', 'no slot', 'overflow']:
    scenario(case)
assert doc.find(".//cue[@name='ReconcileDeliveries']/actions/include_actions[@ref='ReconcileBranches']") is not None
print('27 orphan branch scenarios passed')
