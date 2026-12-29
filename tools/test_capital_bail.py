"""Exercise synchronous capital bailout guards against the two Uyter incidents."""
from pathlib import Path
from xml.etree import ElementTree as ET
from test_corvette_lasers import evaluate

root = Path(__file__).resolve().parents[1] / "fleet_doctrine"
diff = ET.parse(root / "md/notifications.xml")
md = ET.parse(root / "md/renab_demands.xml")
prepare, finish = [md.find(".//cue[@name='%s']" % name) for name in
                   ("PrepareCapitalBail", "FinishCapitalBail")]
for cue, pos, element in [(prepare,"before","create_order"),(finish,"after","eject_npcs")]:
    hook, = [node for node in diff.findall("add") if node.find(
        ".//signal_cue_instantly[@cue='md.RenabDemands.%s']" % cue.get("name")) is not None]
    assert hook.get("pos") == pos and element in hook.get("sel") and "$pilotbail?" in hook.get("sel")
    assert not cue.findall(".//delay") and not cue.findall(".//cancel_all_orders")
assert prepare.find(".//cancel_order").get("order") == "$attack"
assert prepare.find(".//do_if[@value='$owned']/cancel_order") is not None
assert not finish.findall(".//cancel_order")
order, = finish.findall(".//create_order")
assert order.get("default")=="true" and order.get("id")=="'KaelithPrivateer'"
params = ET.parse(root/"aiscripts/order.kaelith.privateer.xml").findall("./order/params/param")
assert len(params)==len(order.findall("param"))
for param in params:
    k=param.get("name")
    path=".//set_value[@name='$snapshot.$%s']" % k
    assert prepare.find(path).get("exact")=="@$capture.$"+k
    assert order.find("param[@name='%s']"%k).get("value")=="@$snapshot.$"+k
for key in ("$run.$order","$lead.pilot.$renabStage","$lead.pilot.$renabCaptain"):
    assert finish.find(".//set_value[@name='%s']"%key).get("exact")=="$replacement"

def accepted(cue, values):
    return not any(evaluate(node.get("value"),values)
                   for node in cue.findall(".//do_if") if node.find("continue") is not None)

for ship,prize in [("FSV-708","WHA-204"),("SFZ-375","UBR-420")]:
    common={"$run.$target":prize,"$target":prize,"@$run.$staging":True,"@$run.$committed":False,
            "@$run.$op.exists":False,"@$target.isoperational":True,"$target.isplayerowned":False,
            "$target.sector":"Uyter","$run.$area":"Uyter","$target.boardingoperations.count":0,
            "@$lead.isoperational":True,"$lead.isplayerowned":True,"$lead.pilot":"pilot",
            "$lead":ship,"player.controlled":"other","player.occupiedship":"other",
            "$lead.sector":"Uyter","$lead.commander":None,"$lead.hasorderloop":False,
            "$lead.dock":None,"$lead.assigneddock":None,"$lead.boardingoperation":None,
            "$lead.subordinategroupdockoverride":False}
    before={**common,"$target.iscapitalship":True,"$target.isownerless":False,
            "$target.trueowner":"original","$run.$owner":"original","@$capture.exists":True,
            "$capture.id":"KaelithPrivateer","$capture.$survey":False,"$lead.defaultorder":"capture",
            "$capture":"capture","@$lead.pilot.$renabStage":"capture","@$attack.exists":True,
            "$attack.id":"Attack","$attack":"pass","$lead.orders.count":1,"$lead.order":"pass",
            "$lead.orders.{1}":"pass","@$lead.pilot.$renabDryOrder":"pass",
            "@$attack.$primarytarget":prize,"@$attack.$disable":True,"$attack.isinloop":False}
    def eligible(**changes):
        env={**before,**changes}
        env["$owned"]=evaluate(prepare.find(".//set_value[@name='$owned']").get("exact"),env)
        return accepted(prepare,env)
    assert eligible()
    assert eligible(**{"$lead.orders.count":0,"$lead.order":"capture","@$attack.exists":False})
    for key in before.keys()-{"$lead"}:
        assert not eligible(**{key:not before[key] if key not in ("player.controlled","player.occupiedship") else ship}), key
    after={**common,"@$snapshot.$capture.exists":False,"$target.isownerless":True,
           "$snapshot.$pilot":"pilot","$lead.orders.count":0,"@$lead.defaultorder.id":"Wait",
           "$lead.order":"wait","$lead.defaultorder":"wait"}
    assert accepted(finish,after)
    for key in after.keys()-{"$lead"}:
        val=not after[key]
        if key in ("player.controlled","player.occupiedship"): val=ship
        if key=="$lead.order": val="manual"
        assert not accepted(finish,{**after,key:val}), key
print("PASS: WHA-204 and UBR-420, all capture parameters, Wait recovery and player overrides")
