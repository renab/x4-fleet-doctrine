"""Rolling hiring limits. GTT-650 values from the pre-upgrade Fallen House save."""
from pathlib import Path
from xml.etree import ElementTree as ET
from test_corvette_lasers import evaluate

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
ai = ET.parse(root / "aiscripts/order.renab.crew.xml").getroot()
md = ET.parse(root / "md/JFD_Crew.xml")
assert ai.get("version") == "4"
for path in ("init", "patch[@sinceversion='4']"):
    assert ai.find(path + "/set_value[@name='$debugchance']").get("exact") == "0"
params = {p.get("name"):p for p in ai.findall("order/params/param")}
for name, default in (("cashreserve","5000"), ("unlimited","false")):
    assert params[name].get("default") == default
    assert params[name].find("patch[@sinceversion='3']").get("value") == default
assert params["budget"].find("patch") is None  # preserve zero and nonzero existing caps

def expression(name):
    return md.find(".//set_value[@name='$"+name+"']").get("exact")

assert expression("fees") == "global.$JFDCrewFees"
assert expression("r.$spent") == "if $totals.{$ship}? then $totals.{$ship} else 0Cr"
assert expression("reserve") == "$o.$cashreserve * 1000Cr"
assert expression("available") == "[0Cr, player.money - $reserve].max"
assert expression("remaining") == ("if $o.$unlimited then $available else "
                                   "[0Cr, [$available, $o.$budget * 1000Cr - $r.$spent].min].max")
assert expression("limit") == "if $yard.isplayerowned then $seats else [$seats, ($remaining / $price)i].min"
charge = md.find(".//do_if[@value='$totalFee gt 0Cr']/append_to_list[@name='$fees']")
assert charge.get("exact") == "table[$ship = $ship, $expires = player.age + 60min, $cost = $totalFee]"
expire = md.find(".//do_all[@counter='$feeIndex'][@reverse='true']/do_if")
assert expire.find("remove_value").get("name") == "$fees.{$feeIndex}"
assert md.find(".//set_value[@name='$totals.{$batch.$ship}']").get("exact").endswith("+ $batch.$cost")
assert any("not $station.isplayerowned and $remaining lt $price" in x.get("value","")
           for x in md.iter("do_if"))
guard, = [x.get("value") for x in md.iter("do_if") if x.get("value","").startswith("$n le 0")]
assert md.find(".//do_if[@value='$count gt 0']/create_order").get("id") == "'Follow'"

def allowance(now, ledger, ship="GTT-650", cash=8279814, budget=1000, reserve=5000, unlimited=False):
    spent = 0
    for payer, time, cost in ledger:
        stale = evaluate(expire.get("value"), {"player.age":now, "$batch.$expires":time+3600,
                                               "@$batch.$ship.exists":True})
        if not stale and payer == ship:
            spent += cost
    available = max(0,cash-reserve*1000)
    limited = max(0,min(available,budget*1000-spent))
    return evaluate(expression("remaining"), {"$o.$unlimited":unlimited,"$available":available,
                    expression("remaining").split(" else ")[1]:limited})

# The old 997,500 Cr lifetime counter has no timestamp and never enters this ledger.
t = 177778.563
assert allowance(t,[]) == 1000000
ledger = [("GTT-650",t,52500), ("GTT-650",t+1200,945000), ("other",t+1300,52500)]
assert allowance(t+3599,ledger)==2500
assert allowance(t+3600,ledger)==55000
assert allowance(t+4799,ledger)==55000
assert allowance(t+4800,ledger)==1000000
assert allowance(t+3600,ledger,"other")==947500
assert allowance(t+3599,ledger,unlimited=True)==3279814
assert allowance(t+3599,ledger,budget=0)==0
assert allowance(t+3599,ledger,budget=0,unlimited=True,cash=4999999)==0
assert allowance(t,[],reserve=0,cash=7500)==7500

def denied(cash, remaining, n=1, previous=0, free=False):
    return evaluate(guard, {"$n":n, "$yard.isplayerowned":free,
                    "$n * $price + $reserve":n*7500+5000000, "player.money":cash,
                    "$n * $price + $totalFee":n*7500+previous, "$remaining":remaining})
assert denied(5007499,1000000) and not denied(5007500,7500)
assert denied(9000000,52500,2,45000) and not denied(9000000,52500,1,45000)
assert not denied(0,0,7,free=True)
print("PASS: Relief upgrade, rolling expiry, independent shuttles, unlimited, reserve and free hires")
