"""Apply the SWI and Fleet Doctrine combat diffs to extracted game files in memory.
Usage: python tools/check_native_fire.py PATH_TO_STOCK_AISCRIPTS PATH_TO_SWI_AISCRIPTS
Requires lxml. Never deploys scripts or includes extracted game content.
"""
from pathlib import Path
import sys
from lxml import etree as ET

ROOT = Path(__file__).resolve().parents[1]
PARSER = ET.XMLParser(remove_comments=True, resolve_entities=False, no_network=True)


def apply(tree, path):
    patch = ET.parse(str(path), PARSER).getroot()
    if patch.tag != 'diff':
        raise ValueError(path)
    for op in patch:
        sel = op.get('sel')
        hits = tree.xpath(sel)
        if len(hits) != 1:
            raise ValueError(f'{path.name} {sel} matched {len(hits)} nodes')
        target = hits[0]
        attr = op.get('type', '')
        if op.tag == 'add' and attr.startswith('@'):
            if attr[1:] in target.attrib:
                raise ValueError(f'{sel} already has {attr}')
            target.set(attr[1:], op.text.strip())
        elif op.tag == 'replace' and len(op)==1:
            target.getparent().replace(target, op[0])
        elif op.tag == 'add' and op.get('pos') in ('before','after'):
            parent = target.getparent()
            index = parent.index(target) + int(op.get('pos')=='after')
            for i, node in enumerate(list(op)):
                parent.insert(index+i, node)
        else:
            raise ValueError(f'Unsupported operation at {sel}')
    return len(patch)


def timeline(tree):
    events = []
    for e in tree.iter():
        if e.tag in ('shoot_at','apply_attackstrength','get_attackstrength',
                     'apply_damage','wait','wait_for_event','delay') or any(
                k in str(e.attrib).lower() for k in ('cooldown','obstructiondelay','waittime','maxtargets')):
            attrs = dict(e.attrib)
            # Existing shot permissions and subsystem routing may change.
            if e.tag=='shoot_at':
                attrs.pop('chance',None)
            if e.tag=='apply_attackstrength':
                attrs.pop('surfaceelement',None)
            events.append((e.tag,attrs))
    return events


def check(stock,swi):
    for role in ('capital','fighter','medium','bigtarget'):
        name = f'fight.attack.object.{role}.xml'
        tree = ET.parse(str(stock/name),PARSER)
        if (swi/name).exists():
            apply(tree,swi/name)
        if role=='capital':
            cap = tree.xpath("//set_value[@name='$maxtargets']/@exact")
            if '[this.ship.turrets.operational.count, $targets_defensibles_list.count, 5].min' not in cap:
                raise ValueError('Recheck capital target selection on this game build')
            if not tree.xpath("//set_value[@name='$waittime' and @min='1s' and @max='4s']"):
                raise ValueError('Recheck capital volley timing')
        before = timeline(tree)
        n = apply(tree,ROOT/'fleet_doctrine'/'aiscripts'/name)
        if before != timeline(tree):
            raise ValueError(f'{name} changed native firing, wait or cooldown sequence')
        types = [tag for tag,_ in before]
        if 'apply_attackstrength' not in types or 'shoot_at' not in types:
            raise ValueError('Expected both native attention paths in '+name)
        print(role, n, 'selectors, native shots', types.count('shoot_at'),
              'applications', types.count('apply_attackstrength'), 'waits', types.count('wait'))


if __name__=='__main__':
    check(Path(sys.argv[1]),Path(sys.argv[2]))
