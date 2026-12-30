-- Exercise the real menu wrapper against a minimal native interaction host.
local ship,target=12,23
local enabled,orders,enemy,sector,occupied,selectable=1,0,true,4,99,true
local C={}
function C.IsComponentClass(id,kind) return (id==ship and kind=="ship_l") or (id==target and kind=="station") end
function C.GetPlayerID() return 111 end
function C.GetPlayerOccupiedShipID() return occupied end
function C.GetNumOrders(id) assert(id==ship) return orders end
function C.IsOrderSelectableFor(id,actor) assert(id=="JFDSiege" and actor==ship) return selectable end
package.loaded.ffi={C=C}
local m={selectedplayerships={ship},componentSlot={component=target},numorderloops=0,
    orderdefs={JFDSiege={description="siege"},Attack={description="attack"}},actions={selected_orders={}}}
local count,closed=0,0
Helper={getMenu=function(n) assert(n=="InteractMenu") return m end}
function m.insertInteractionContent(s,e) table.insert(m.actions[s],e) end
function m.orderIconText(id) return "" end
function m.onCloseElement() closed=closed+1 end
function ConvertStringTo64Bit(v) return tonumber(v) end
function ConvertStringToLuaID(v) return tonumber(v) end
function ReadText(p,n) assert(p==794617 and n==820) return "Siege Station" end
function GetNPCBlackboard(id,key) assert(key=="$JFD_Enabled") return enabled end
function GetComponentData(id,owner,second,third)
    assert(owner=="isplayerowned" and third=="sector")
    if id==ship then return true,42,4 end
    assert(id==target)
    return false,enemy,sector
end
function CreateOrder(actor,id,args,default,immediate,extra)
    assert(actor==ship and id=="JFDSiege" and args.primarytarget==target)
    assert(not default and not immediate and not extra)
    count=count+1
end
function DebugError(err) error(err) end
dofile("fleet_doctrine/ui/siege.lua")
dofile("fleet_doctrine/ui/siege.lua")
local function render()
    m.actions.selected_orders={}
    local attack={orderid="Attack",type="attack"}
    m.insertInteractionContent("selected_orders",attack)
    assert(m.actions.selected_orders[1]==attack)
    return m.actions.selected_orders[2]
end
local row=render()
assert(row.active and row.text=="Siege Station")
row.script()
assert(count==1 and closed==1)
orders=1
row.script()
assert(count==1 and not render().active)
orders=0
enabled=0 assert(not render().active) enabled=1
enemy=false assert(not render().active) enemy=true
occupied=ship assert(not render().active) occupied=99
sector=5 assert(not render().active) sector=4
selectable=false assert(not render().active) selectable=true
m.selectedplayerships={ship,4}
assert(not render())
row.script()
m.selectedplayerships={ship}
m.componentSlot.component=333
assert(not render())
row.script()
assert(count==1)
print("PASS Siege Station action, target, eligibility, stale callbacks and queue preservation")
