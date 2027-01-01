"""Succession contracts. Optionally replay a pending flagship job from a gzip save."""
from pathlib import Path
from xml.etree import ElementTree as ET
import gzip
import re
import sys

doc = ET.parse(Path(__file__).resolve().parents[1] / "fleet_doctrine/md/JFD_Replacements.xml")
def library(name):
    return doc.find(f".//library[@name='{name}']/actions")

promoted = doc.find(".//cue[@name='Promoted']/actions/set_value")
assert promoted.get("name") == "Events.$successors.{'$' + event.object.idcode}"
assert promoted.get("exact") == "event.param"
deliver = library("Deliver")
assert library("TryDelivery").find(".//set_value[@name='$key']").get("exact") == "'$' + $j.$code"
assert deliver.find(".//remove_value[@name='Events.$successors.{$key}']") is not None
assert library("TryDelivery").find("include_actions[@ref='ResolveActing']") is not None
assert "else @$j.$acting" in library("ResolveActing").find(".//set_value[@name='$acting']").get("exact")
assert doc.find(".//cue[@name='Load']//do_if[@value='not $db.$successionReady?']/include_actions[@ref='RecoverSuccession']") is not None
recover = library("RecoverSuccession")
assert not recover.findall(".//create_order") and not recover.findall(".//add_build_to_construct_ship")
guards = " ".join(x.get("value") for x in recover.iter("do_if"))
for condition in ("$job.$ticket?", "not @$job.$queued", "@$job.$plan.$slot",
                  "$unit.commander != $candidate", "$unit.assignment != $link.{2}",
                  "not $split and $peers ge 2"):
    assert condition in guards
hand = library("HandBack")
orders = list(hand.iter("create_order"))
assert len(orders) == 1 and orders[0].get("id") == "'AssignCommander'"
params = {n.get("name"): n.get("value") for n in orders[0]}
assert params == dict(commander="$new", assignment="$link.{2}", subordinategroup="$link.{3}", cancelorders="false")
guards = " ".join(x.get("value") for x in hand.iter("do_if"))
for condition in ("not $acting.commander", "not $acting.orders.count", "$unit.orders.count",
                  "$unit.commander != $acting", "$unit.assignment != $link.{2}",
                  "$unit.subordinategroupdockoverride", "$unit.hasorderloop", "$unit.fleetunit",
                  "player.occupiedship", "$unit.canuseassignment", "$unit.boardingoperation"):
    assert condition in guards
assert [n.get("exact") for n in hand.iter("append_to_list")] == ["$peerLink", "$leaderLink"]

# Independent model: the promoted commander is the sole root among saved
# direct children. Its native group numbers can differ after promotion.
def resolve(links, live):
    roots = [u for u in links if u in live and not live[u][0]]
    if len(roots) != 1 or live[roots[0]][1] != "Wait":
        return
    root = roots[0]
    peers = [u for u in links if u in live and u != root]
    if len(peers) >= 2 and all(live[u] == (root, links[u][0]) for u in peers):
        return root

roles = {1: ("attack", 1), 2: ("follow", 2), 3: ("supplyfleet", 3)}
roster = {1: (None, "Wait"), 2: (1, "follow"), 3: (1, "supplyfleet"), 4: (1, "follow")}
assert resolve(roles, roster) == 1
for change in ({1: (None, "Patrol")}, {2: (None, "Wait")}, {2: (4, "follow")}, {3: (1, "follow")}):
    assert resolve(roles, {**roster, **change}) is None
assert resolve(roles, {1: roster[1], 2: roster[2], 4: roster[4]}) is None
print("PASS promotion keys, recovery quorum, split fleets, original assignments and order guards")


def replay(path, code):
    with gzip.open(path) as stream:
        data = stream.read()
    refs = data[data.index(b'</tickercache>'):]
    def block(kind):
        start = refs.index(b'<refs type="' + kind + b'">')
        return refs[start:refs.index(b'</refs>', start)]
    tables, lists = block(b'table'), block(b'list')
    strings = dict(re.findall(rb'<ref id="(\d+)" string="([^"]*)"', block(b'string')))
    def raw(source, key):
        marker = b'<ref id="' + key + b'"'
        start = source.index(marker) + len(marker)
        if source[start:start+1] == b'/':
            return b''
        return source[start:source.index(b'</ref>', start)]
    def attrs(tag):
        return dict(re.findall(rb'(\w+)="([^"]*)"', tag))
    def val(tag):
        a = attrs(tag)
        v = a.get(b'value', b'')
        return strings.get(v, v) if a.get(b'type') == b'string' else v
    def table(n):
        return {val(k): val(v) for k,v in re.findall(rb'(<key [^>]+>)\s*(<value [^>]+>)', raw(tables,n))}
    def items(n):
        return [val(v) for v in re.findall(rb'<value [^>]+>',raw(lists,n))]
    db = table(re.search(rb'name="\$JFDRebuild" type="table" value="(\d+)"', refs)[1])
    jobs = [table(n) for n in items(db[b'$jobs'])]
    job, = [j for j in jobs if j[b'$code'] == code.encode()]
    plan = table(job[b'$plan'])
    assert job[b'$queued'] and not plan[b'$slot'] and job[b'$code'] == plan[b'$code']
    links = {unit: (role.decode(), int(slot)) for unit, role, slot in map(items,items(job[b'$children']))}
    ships = {}
    for m in re.finditer(rb'<component class="ship_\w+" [^>]*owner="player"[^>]*>', data):
        a = attrs(m[0])
        if a[b'id'] in links:
            ships[a[b'id']] = (a[b'code'], data[m.end():m.end()+100000].split(b'<component ',1)[0])
    live = {}
    for unit, (_, xml) in ships.items():
        default = re.search(rb'<order [^>]*default="1" order="([^"]+)"[^>]*>(.*?)</order>',xml,re.S)
        group = re.search(rb'<subordinate group="(\d+)"', xml)
        if not group:
            live[unit] = (None, default[1].decode())
            continue
        parent = re.search(rb'<param name="target" type="component" value="([^"]+)"',default[2])[1]
        groups = dict(re.findall(rb'<group index="(\d+)" assignm+ent="([^"]+)"',ships[parent][1]))
        live[unit] = (parent,groups[group[1]].decode())
    acting = resolve(links,live)
    if job.get(b'$delivering'):
        assert b'$task' not in job and job[b'$yardCode']
        assert job[b'$acting'] == acting and job[b'$builtShip'] not in links
        built = re.search(rb'<component class="ship_\w+" [^>]* id="' + re.escape(job[b'$builtShip']) + rb'">', data)
        hull = attrs(built[0])
        assert hull[b'owner'] == b'player' and hull[b'macro'] == job[b'$macro']
        print('PASS paid delivery', hull[b'code'].decode(), 'linked to', job[b'$name'].decode())
    assert acting and ships[acting][1].count(b'<order ') == 1
    print(f"PASS {code} -> {ships[acting][0].decode()} corroborated by {len(live)-1} peers, "
          f"{len(links)} archived links, {len(jobs)} queued jobs, reserve {db[b'$reserve'].decode()}M")


if __name__ == "__main__" and len(sys.argv) > 1:
    replay(*sys.argv[1:])
