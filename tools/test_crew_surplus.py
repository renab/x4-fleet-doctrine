"""Check the saved Nova/CSS-1 handoff and model transfer limits without X4."""
from pathlib import Path
from xml.etree import ElementTree as ET
from test_corvette_lasers import evaluate

root = Path(__file__).resolve().parents[1] / "fleet_doctrine" / "md"
crew = ET.parse(root / "renab_crew.xml")
combat = ET.parse(root / "JFD_Combat.xml")
assert crew.find(".//cue[@name='CrewRuns083']").get("checkinterval") == "10s"

def gate(tree, prefix):
    result, = [node.get('value') for node in tree.iter('do_if')
               if node.get('value', '').startswith(prefix)]
    return result

# PKB-571 was already following FSV-708, with a Fleet Doctrine screen MoveWait.
# Use the actual saved group, revision, assignment and order references.
offer = {"@$offer.{4}.exists":True, "$ship.orders.count":1, "$ship.order":"cf0f4",
         "$offer.{4}":"cf0f4", "['MoveWait','Follow'].indexof.{$ship.order.id}":1,
         "['screen','watch','rejoin'].indexof.{$offer.{3}}":1,
         "$offer.{1}":"6c34d", "$ship.commander":"6c34d", "$offer.{2}":"6c439",
         "$ship":"6c439", "$offer.{19}":1, "$ship.subordinategroupid":1,
         "$offer.{20}":4374234, "@player.entity.$JFD_Session":4374234,
         "$offer.{25}":"follow", "$ship.assignment":"follow", "$offer.{26}":False,
         "$offer.{24}":"Heavy", "@player.entity.$JFD_DutyByShip.{$ship}":"6c34d",
         "$binding.{1}":"6c34d", "$binding.{2}":1, "$binding.{4}.indexof.{$ship}":2,
         "$binding.{7}":1, "$offer.{6}":1, "$binding.{9}":"Heavy"}
owned = gate(crew, "@$offer.{4}.exists")
bound = gate(crew, "$binding.{1} ==")
def releases(**changes):
    state = {**offer, **changes}
    return evaluate(owned, state) and evaluate(bound, state)
assert releases()
for key, val in [("$ship.order","manual"), ("$ship.orders.count",2), ("$offer.{20}",0),
                 ("$offer.{26}",True), ("$offer.{24}","Strike"), ("$binding.{7}",2),
                 ("$binding.{4}.indexof.{$ship}",0), ("$ship.commander","other"),
                 ("$ship.assignment","attack"), ("$ship.subordinategroupid",2)]:
    assert not releases(**{key:val}), key
assert combat.find(".//set_value[@name='player.entity.$JFD_CrewOffers.{$pilotShip}']").get("exact") == "$duty"
assert "RenabCrewJobs" in gate(combat,"$valid and $native == assignment.follow and $slotData.{3} == 'pending'")
text = ET.tostring(crew.getroot(),encoding="unicode")
assert text.index("not $dest and not $yard") < text.index('cancel_order order="$offer.{4}"')
assert text.count("$ship.people.{$person}.istransferscheduled") == 2
assert text.count("$ship.people.{$person}.isbusy") == 2
assert "[$dest.people.free, $stock.$available].min" in text
assert "$ship.bboxdistanceto.{$dest} gt 5km" in text
assert "[0, $service.count + $marines.count + $retained - 5].max" in text
assert "[0, $vacancies - $aboard].max" in text
assert "$team.indexof.{$candidate}" in text and "$returning.indexof.{$candidate}" in text
assert "$ship.subordinategroupdockoverride" in text and "$ship == player.occupiedship" in text
assert "entityrole.pilot" not in text and "$manifest" not in text
assert crew.find(".//transfer_people[@object='$dest']/existing_people").get("people") == "$people"

# A transfer uses only available service staff and marines. Neither the pilot
# nor busy or scheduled personnel are members of either source list.
def transfer(service, marines, vacancies, need, locked=()):
    staff = [f"s{i}" for i in range(service) if f"s{i}" not in locked]
    troops = [f"m{i}" for i in range(marines) if f"m{i}" not in locked]
    spare = staff[5:]
    available = max(0,len(staff)+len(troops)-5)
    moves = {}
    for i in range(min(available,vacancies)):
        pool = troops if (i < need and troops) or not spare else spare
        person = pool.pop()
        assert person not in moves and person not in locked
        moves[person] = "marine" if i < need else "service"
    if moves:
        assert len(troops) >= max(0,5-service)
        assert not set(moves).intersection(staff[:5])
    return moves

assert transfer(20,20,0,0) == {}
assert transfer(20,20,1,0) == {"s19":"service"}
assert transfer(20,20,1,1) == {"m19":"marine"}
assert len(transfer(20,20,40,20)) == 35
assert len(transfer(20,20,40,10,{"s19","m19"})) == 33
assert transfer(5,0,30,10) == {}
assert len(transfer(2,10,20,10)) == 7
assert len(transfer(0,40,40,0)) == 35
assert len(transfer(40,0,40,35)) == 35
print("PASS: PKB-571 formation handoff, existing crew, protected reserve and vacancy limits")
