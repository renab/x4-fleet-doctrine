local MOD="fleet_doctrine"
-- Exercise the shipped wrapper with a mock order editor.
local native,changes,copies=0,{},0
local panel={orders={}}
local map={infoTableData={left=panel},infoSubmenuObject=123,
    isInfoModeValidFor=function() return true end,refreshInfoFrame=function() end,
    displayOrderParam=function() native=native+1 end,
    copyDefaultOrderForPlanning=function() copies=copies+1 end}
Helper={getMenu=function() return map end}
package.loaded.ffi={C={GetPlayerOccupiedShipID=function() return 1 end}}
ConvertStringToLuaID=tonumber
SetOrderParam=function(ship,idx,i,sub,value)
    assert(ship==123 and sub==nil)
    changes[#changes+1]={idx,i,value}
end
local ft={}
local same=function(self) return self end
function ft:addRow()
    local cell={handlers={},setColSpan=same,createButton=same,setText=same,createText=same,
        createDropDown=function(self,options) ft.dropdown=self;self.options=options return self end,setTextProperties=same}
    self.cell=cell
    return {[2]=cell,[5]=cell}
end
dofile(MOD.."/ui/factions.lua")
local function draw(id,idx,p,others)
    local order={orderdefref={id=id},params={p,unpack(others or {})},state="started"}
    if idx=="default" then panel.defaultorder=order
    elseif idx=="planneddefault" then panel.planneddefaultorder=order
    else panel.orders[idx]=order end
    ft.cell=nil;ft.dropdown=nil
    map.displayOrderParam(ft,idx,order,1,p,nil,"left")
    return ft.dropdown or ft.cell
end
local function param(name,t,v) return {name=name,type=t,value=v,editable=true} end
for _,def in ipairs({{"KaelithPrivateer","second","sector"},{"KaelithPrivateer","third","sector"},
    {"KaelithPrivateer","looter","object"},{"KaelithPrivateer","crewship","object"},
    {"KaelithEnforce","base","object"},{"RenabSectorDefense","station","object"}}) do
    for _,idx in ipairs({"default","planneddefault",1}) do
        local p=param(def[2],def[3],45)
        local cell=draw(def[1],idx,p)
        cell.handlers.onClick()
        local last=changes[#changes]
        assert(last[1]==(idx=="default" and "planneddefault" or idx) and last[2]==1 and last[3]==0)
        p.value=46
        cell.handlers.onClick()
        assert(changes[#changes]==last)
        p.playerreadonly=1
        assert(not draw(def[1],idx,p))
        p.playerreadonly=nil
        p.value=0
        assert(not draw(def[1],idx,p))
    end
end
assert(copies==6 and #changes==18)
assert(not draw("KaelithPrivateer","default",param("space","sector",12)))
assert(not draw("Other","default",param("second","sector",12)))
panel.commander=234
assert(not draw("KaelithPrivateer","default",param("second","sector",12)))
panel.commander=nil
for _,def in ipairs({{"KaelithPrivateer","anyowner","raid_"},{"KaelithEnforce","exceptvic","vic_"},{"KaelithEnforce","exceptoff","off_"}}) do
    changes={}
    local c=draw(def[1],"default",param(def[2],"bool",1),{param(def[3].."a","bool",1),param("other","bool",1),param(def[3].."b","bool",0)})
    assert(c.options[3].id=="clear")
    c.handlers.onDropDownActivated()
    c.handlers.onDropDownConfirmed(nil,"clear")
    assert(#changes==2 and changes[1][2]==1 and changes[2][2]==2 and changes[1][3]==false and changes[2][3]==false)
end
assert(copies==9 and native>0)
print("PASS optional clears, required and stale controls, both planning modes and three faction filters")
