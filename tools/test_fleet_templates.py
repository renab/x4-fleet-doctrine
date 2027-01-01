"""Offline template contracts and optional read-only campaign hierarchy replay."""
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import argparse
import gzip
import re

base = Path(__file__).resolve().parents[1] / 'fleet_doctrine'
md = ET.parse(base / 'md/JFD_Templates.xml')
replacement = ET.parse(base / 'md/JFD_Replacements.xml').getroot()
lib = {n.get('name'): n for n in md.iter('library')}


def xml(node):
    return ET.tostring(node, encoding='unicode')


def expr(node, key):
    return node.find(f".//set_value[@name='{key}']").get('exact')


# Never transact during migration, capture or preview.
for stage in [md.find(".//cue[@name='Load']"), lib['Preview'], lib['Capture'], lib['Design']]:
    assert not any(list(stage.iter(tag)) for tag in ('create_order', 'transfer_money', 'transfer_people', 'add_build_to_construct_ship'))
    assert 'Purchase' not in xml(stage)
assert not list(md.iter('return'))
assert not list(md.iter('cancel_order'))
assert not list(md.iter('add_build_to_construct_ship'))
assert 'md.JFD_Replacements.Purchase' in xml(lib['Commission'])
assert expr(lib['Design'], '$fit').count('$source.loadout') == 1
assert expr(lib['Capture'], '$rule.{4}') == '[]'
for n, v in ((8,'false'),(11,'null'),(12,'null'),(13,'false'),(14,'0')):
    assert expr(lib['Capture'], '$rule.{' + str(n) + '}') == v
assert 'player.entity.$JFD_Session' in xml(md.find(".//cue[@name='Request']"))
assert not re.search(r'\bfaction\.(?!player\b)\w+|(?<![.$])\bmacro\.\w+', xml(md.getroot()))
assert '$item.$joining?' in xml(lib['Advance'])
assert 'not $base.$complete' in xml(lib['Advance'])
assert 'not $fleet.$tree.indexof.{$other.$ticket}' in xml(lib['Commission'])
assert '$db.$reserve * 1000000Cr' in xml(lib['Crew'])
assert 'player.money + $recoverable lt $price + $db.$reserve * 1000000Cr' in xml(replacement)
assert 'md.JFD_Replacements.Events.$yards' in xml(replacement)
assert '$j.$task == event.param3' in xml(replacement)
assert 'name="$j.$ticket.$built" exact="true"' in xml(replacement)
assert all(key in xml(lib['Idle']) for key in ('not $candidate.commander', 'not $candidate.orders.count', 'not $candidate.subordinates.count', 'not $candidate.hasorderloop', 'not $candidate.subordinategroupdockoverride', '$candidate.defaultorder.id', '$fit.$load.wares.list'))
assert all(key in expr(lib['Advance'], '$rank') for key in ('Capital','Economy','Custom','$fleet.$turn'))

# Independent replay of the ordered parent index and one-use match rules.
def expand(lines):
    rows = [(1, 0, lines[0][1])]
    for i, (up, hull, copies) in enumerate(lines[1:], 2):
        assert 0 < up < i
        for parent, (source, _, _) in enumerate(rows.copy(), 1):
            if source == up:
                rows.extend([(i, parent, hull)] * copies)
    return rows


def reconcile(rows, root, kids, designs, idle=()):
    live, used = {1: root}, {root}
    for i, (_, parent, hull) in enumerate(rows[1:], 2):
        for candidate in list(kids.get(live.get(parent), ())) + list(idle):
            if candidate not in used and designs[candidate] == hull:
                live[i] = candidate
                used.add(candidate)
                break
    return len(rows) - len(live)


example = [(0,'flag',1),(1,'escort',2),(2,'wing',4),(1,'support',0)]
assert len(expand(example)) == 11
assert reconcile(expand(example), 1, {1:[2]}, {2:'escort',3:'wing'}, [3]) == 8
assert reconcile(expand(example), 1, {}, {}) == 10
assert len(expand(example[:1]+[(1,'escort',0)]+example[2:])) == 1


def replay(path, flagship):
    with gzip.open(path, 'rb') as stream:
        data = stream.read()
    ships, stack, edges, kids = {}, [], {}, defaultdict(list)
    components = re.compile(rb'<component class="ship_\w+" [^>]*owner="player"[^>]*>')
    for m in components.finditer(data):
        attrs = dict(re.findall(rb'(\w+)="([^"]*)"', m[0]))
        if b'code' in attrs:
            ships[m.start()] = (attrs[b'code'].decode(), attrs[b'macro'])
    designs = dict(ships.values())
    assert flagship in designs
    pattern = rb'<component |</component>|<connection connection="(commander|subordinates)" id="([^"]+)"\s*>\s*<connected connection="([^"]+)"'
    for m in re.finditer(pattern, data):
        if m[0] == b'<component ':
            stack.append(ships.get(m.start()))
        elif m[0] == b'</component>':
            if stack:
                stack.pop()
        elif stack and stack[-1]:
            edges[m[2]] = (stack[-1][0],m[1],m[3])
    for ship, role, other in edges.values():
        if role == b'subordinates' and other in edges:
            kids[ship].append(edges[other][0])
    source = [(flagship,0)]
    seen = set()
    for index, (ship, _) in enumerate(source,1):
        assert ship not in seen
        seen.add(ship)
        source.extend((child,index) for child in kids[ship])
    rows = expand([(up,designs[ship],1) for ship,up in source])
    assert len(rows) == len(source)
    assert reconcile(rows, flagship, kids, designs) == 0
    assert reconcile(rows, 'fresh', {}, designs) == len(rows)-1
    assert b'name="$JFDRebuild"' in data and b'name="$JFD_Groups"' in data
    print(f'PASS {flagship}: {len(rows)} hulls, {len(kids[flagship])} direct, {len(rows)-1-len(kids[flagship])} nested, 0 same-fleet deficits, {len(rows)-1} bare-flagship deficits')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--save', type=Path)
    parser.add_argument('--flagship')
    args = parser.parse_args()
    if args.save:
        replay(args.save, args.flagship)
    print('PASS template contracts, nested copies, omission, one-use adoption and purchase gates')
