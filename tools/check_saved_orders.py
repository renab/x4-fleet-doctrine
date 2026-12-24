"""Read-only pre-removal check for Fleet Doctrine combat slots in X4 saves."""
import argparse
import gzip
import zlib
from pathlib import Path
from xml.parsers import expat


def inspect_save(path):
    # Read XML once. Keep only typed list links, the first four slot fields,
    # and enough ship and order metadata to identify outstanding work.
    lists, fields, ships, orders = {}, {}, {}, {}
    refs = row = None
    stack = []
    saw_game = False

    def start(tag, a):
        nonlocal refs, row, saw_game
        if tag == 'game' and stack == ['savegame', 'info']:
            saw_game = True
        elif tag == 'component' and a.get('class', '').startswith('ship_'):
            ships[a.get('id')] = (a.get('code', '?'), a.get('owner'))
        elif tag == 'order' and 'id' in a and 'order' in a:
            orders[a['id']] = a['order']
        elif tag == 'refs':
            refs = a.get('type')
        elif tag == 'ref' and refs == 'list':
            if a['id'] in lists:
                raise ValueError('Duplicate list reference')
            row = []
            lists[a['id']] = row
        elif tag == 'value':
            kind, key = a.get('type'), a.get('value')
            if row is not None and stack[-1] == 'ref':
                if len(row) < 4 or row[0][0] == 'list':
                    row.append((kind, key))
            name = a.get('name')
            if name in ('$JFD_Slots', '$JFD_Returns', '$JFD_Groups'):
                if kind != 'list' or name in fields:
                    raise ValueError('Ambiguous registry '+name)
                fields[name] = key
        stack.append(tag)

    def end(tag):
        nonlocal refs, row
        if tag == 'refs':
            refs = None
        if tag == 'ref':
            row = None
        stack.pop()

    def reject_doctype(*args):
        raise ValueError('Unexpected XML document type')

    parser = expat.ParserCreate()
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.StartDoctypeDeclHandler = reject_doctype
    with (gzip.open if path.suffix.lower() == '.gz' else open)(path, 'rb') as src:
        parser.ParseFile(src)
    if not saw_game or not {'$JFD_Slots', '$JFD_Returns'} <= fields.keys():
        raise ValueError('No supported X4 combat registry found')
    slots = lists[fields['$JFD_Slots']]
    pending = []
    for kind, key in slots:
        if kind != 'list':
            raise ValueError('Unknown slot format')
        leader, ship, _, order = lists[key][:4]
        if ship[0] != 'component' or leader[0] != 'component':
            raise ValueError('Unknown slot members')
        if order == (None, None):
            continue
        if order[0] != 'order':
            raise ValueError('Unknown order reference')
        unit, owner = ships.get(ship[1], ('?', None))
        home = ships.get(leader[1], ('?', None))[0]
        label = orders.get(order[1], 'unresolved')
        pending.append((unit if owner == 'player' else '?', home, label))
    return len(slots), len(lists[fields['$JFD_Returns']]), pending


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('save', type=Path)
    args = cli.parse_args()
    try:
        count, transfers, pending = inspect_save(args.save)
    except (OSError, EOFError, zlib.error, KeyError, ValueError, expat.ExpatError) as exc:
        cli.exit(2, f'Cannot verify combat state. {exc}\n')
    print(f'Combat slots {count}, transit tickets {transfers}, order references {len(pending)}')
    for ship, home, order in pending:
        print(f'{ship} under {home}  {order}')
    if count or transfers:
        cli.exit(1, 'Review with Fleet Doctrine enabled. Stop groups and save separately before removal.\n')
    print('No combat slots or transit tickets. Check service orders and default behaviors separately.')


if __name__ == '__main__':
    main()
