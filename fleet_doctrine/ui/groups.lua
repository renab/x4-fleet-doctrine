local ffi = require("ffi")
ffi.cdef[[
    UniverseID GetPlayerID(void);
    const char* GetSubordinateGroupAssignment(UniverseID controllableid, int group);
]]
local C = ffi.C
local menu = Helper.getMenu("MapMenu")
if not menu or type(menu.setupLoadoutInfoSubmenuRows) ~= "function" then
    DebugError("[JFD] No compatible MapMenu")
    return
end
if menu.jfdGroups then return end
local original, cleanup = menu.setupLoadoutInfoSubmenuRows, menu.cleanup
local seen = setmetatable({}, { __mode = "k" })
local locked, notice, noticeCode, failed, inspection, pending, releaseRetry
local function player() return ConvertStringTo64Bit(tostring(C.GetPlayerID())) end
-- Reuse immutable display fields only during one synchronous panel build.
-- Never retain the snapshot for a live label or a later order request.
local building
local absent={}
local function read(key)
    if not building or key=="Request" then
        return GetNPCBlackboard(player(), "$JFD_" .. key)
    end
    local value=building[key]
    if value==absent then return nil end
    if value==nil then
        value=GetNPCBlackboard(player(), "$JFD_" .. key)
        building[key]=value==nil and absent or value
    end
    return value
end
local function unlock()
    if locked then
        menu.noupdate = locked.previous
        locked = nil
    end
end
local function logError(err)
    unlock()
    if not failed then DebugError("[JFD] " .. tostring(err)) end
    failed = true
end
local function scan(object)
    local owned, class, code = GetComponentData(object,"isplayerowned","classid","idcode")
    if not owned or not code or not Helper.isComponentClass(class,"ship") then return {} end
    local groups = {}
    for _,ship in ipairs(GetSubordinates(object)) do
        local slot, member, ours = GetComponentData(ship,"subordinategroup","idcode","isplayerowned")
        if ours and member and slot and slot >= 1 and slot <= 10 then
            local entry = groups[slot]
            if not entry then
                entry = { code=code, object=object, slot=slot, count=0, witness=member,
                    members={},
                    assignment=ffi.string(C.GetSubordinateGroupAssignment(object,slot)) }
                groups[slot] = entry
            end
            entry.count = entry.count + 1
            entry.members[member]=tostring(ship)
            if member < entry.witness then entry.witness = member end
        end
    end
    return groups
end
local function role(entry)
    local view = read("View") or ""
    local key = entry.code .. ":" .. entry.slot .. ":"
    local start = view:find(key,1,true)
    return start and view:match("(%a+)|",start+#key) or "Release"
end
local plans = {Screen="Screen", Heavy="Heavy Escort", Forward="Forward Screen", Support="Siege Support", Reserve="Reserve", FieldRepair="Field Repair",
               Line="Battle Line", Artillery="Stand-off / Siege Artillery", CAP="Close CAP", Strike="Strike Reserve"}
local batteries={{"RoleBattery","Role default"},{"MaxBattery","Maximum range"},{"MainBattery","Main battery"},{"Broadside","Full broadside range"},{"SiegeBattery","Siege (allow station)"},{"PressBattery","Aggressive approach"}}
local function compatible(entry,plan)
    local a=entry.assignment
    if plan=="Line" then return a=="defence" or a=="attack" end
    if plan=="Artillery" then return a=="defence" or a=="attack" or a=="bombardment" end
    if plan=="CAP" then return a=="interception" or a=="defence" end
    if plan=="Strike" then return a=="bombardment" end
    return a=="follow"
end
local assignmentNames={supplyfleet="Supply Fleet",trade="Trade",mining="Mining",follow="Follow",attack="Attack",defence="Defend",interception="Intercept",bombardment="Bombard"}
local roleOrder={"Screen","Heavy","Forward","Support","Reserve","FieldRepair","Line","Artillery","CAP","Strike"}
local function assignmentHelp()
    local lines={"Available doctrines by assignment"}
    for _,a in ipairs({"follow","attack","defence","interception","bombardment"}) do
        local names={}
        for _,r in ipairs(roleOrder) do
            if compatible({assignment=a},r) then names[#names+1]=plans[r] end
        end
        lines[#lines+1]=assignmentNames[a].."  -  "..table.concat(names,", ")
    end
    lines[#lines+1]="Supply Fleet  -  Rear Echelon by default. Positioning is independent of combat profiles."
    lines[#lines+1]="Field Repair  -  Assign repair laser ships to Follow the Supply Fleet auxiliary."
    return table.concat(lines,"\n")
end
local help=assignmentHelp()
local watched={}
local delayLabels={"Hull","Shields","Regroup","Rejoin","Service","Range hold"}
local function screenSafety(entry)
    local data="|"..(read("Safety") or "")
    local _,pos=data:find("|"..entry.code..":"..entry.slot..":",1,true)
    if not pos then return end
    local blocked,exposed=data:sub(pos+1):match("^(%d+):(%d+)|")
    if not blocked then return end
    local ships="|"..(read("SafetyShips") or "")
    local _,at=ships:find("|"..entry.code..":"..entry.slot..":",1,true)
    local nextShip,worst,margin
    if at then nextShip,worst,margin=ships:sub(at+1):match("^([^:|]*):([^:|]*):([^|]*)|") end
    local flags,lines={},{}
    if tonumber(blocked)>0 then
        flags[#flags+1]="Blocked ("..blocked..")"
        lines[#lines+1]="No safe screen ("..blocked.."). Retrying clearance."
        if nextShip and nextShip:find("-",1,true) then lines[#lines+1]="Next retry  "..nextShip end
    end
    if tonumber(exposed)>0 then
        flags[#flags+1]="Exposed ("..exposed..")"
        lines[#lines+1]="Within weapon range ("..exposed.."). Seeking safer positions."
        if worst and worst:find("-",1,true) and tonumber(margin) and tonumber(margin)<0 then
            lines[#lines+1]=string.format("Most exposed  %s  |  %.0f m inside estimated reach",worst,-tonumber(margin))
        end
    end
    if #flags>0 then return table.concat(flags," / "),table.concat(lines,"\n") end
end
local function delayText(entry)
    local data="|"..(read("Delays") or "")
    local _,pos=data:find("|"..entry.code..":"..entry.slot..":",1,true)
    if not pos then return "No holds" end
    local counts={data:sub(pos+1):match("^(%d+):(%d+):(%d+):(%d+):(%d+)|")}
    if not counts[1] then
        counts={data:sub(pos+1):match("^(%d+):(%d+):(%d+):(%d+):(%d+):(%d+)|")}
    end
    local label,total=nil,0
    for i,value in ipairs(counts) do
        local n=tonumber(value)
        if n>0 then
            label=label and (i==6 and "Delayed" or "Recovering") or delayLabels[i]
            total=total+n
        end
    end
    return label and (label.." ("..total..")") or "No holds"
end
local function settings(entry)
    local view="|" .. (read("Settings") or "")
    local key="|" .. entry.code .. ":" .. entry.slot .. ":"
    local start=view:find(key,1,true)
    if start then
        local radius,shields,generation=view:sub(start+#key):match("^(%a+):(%a+):(%d+)|")
        if radius and shields then return radius,shields,generation end
    end
    return "Standard","Normal"
end
local function launch(entry)
    local key="|"..entry.code..":"..entry.slot..":"
    local function field(name)
        local raw=read(name)
        local s="|"..(type(raw)=="string" and raw or "")
        local i=s:find(key,1,true)
        return i and s:sub(i+#key):match("^([^|]+)|") or ""
    end
    local target,serial,used=field("Offers"):match("^([^:]+):(%d+):([012])$")
    local policy=field("Launch")
    if policy~="Auto" and policy~="FleetAttack" and policy~="Autonomous" then policy="Manual" end
    return policy,target,tonumber(serial),used=="1",used=="2",field("Rearm"),field("Sortie"),field("Source")
end
local function marks(entry)
    local out={}
    for code,g,id,order in (read("Marks") or ""):gmatch("([^:|]+):(%d+):([^:|]+):(%a+)|") do
        if code==entry.code and tonumber(g)==entry.slot then
            out[#out+1]={id=id,order=order}
        end
    end
    table.sort(out,function(a,b) return a.id<b.id end)
    return out
end
local function snapshot(entry)
    local _,target,serial=launch(entry)
    return {session=read("Session"), revision=read("Revision"), entry=entry, target=target, serial=serial}
end
local function sameMembers(a,b)
    if a.count~=b.count then return false end
    for code,id in pairs(a.members) do
        if b.members[code]~=id then return false end
    end
    return true
end
-- Compactness belongs to the map session. It never changes a group plan.
local layouts,layoutSession={},nil
local function compact(entry)
    local layout=layoutSession==read("Session") and layouts[entry.code]
    if not layout then return false end
    local value=layout[entry.slot]
    if value==nil then return layout.all end
    return value
end
local function setLayout(source,op,session)
    if locked or menu.noupdate or not menu.infoMode or
        menu.infoMode[source.instance]~="objectloadout" or menu.infoSubmenuObject~=source.object then return false end
    local refresh=source.instance=="left" and menu.refreshInfoFrame or menu.refreshInfoFrame2
    if type(refresh)~="function" then return false end
    if layoutSession~=session then layouts,layoutSession={},session end
    local previous=layouts[source.code]
    local state={}
    if op=="FoldAll" or op=="ExpandAll" then
        state.all=op=="FoldAll"
        state.inline=previous and previous.inline
        state.edit=previous and previous.edit
    else
        for k,v in pairs(previous or {}) do state[k]=v end
        if op=="Inline" then state.inline=not state.inline
        elseif op=="EditProfiles" then state.edit=not state.edit
        else state[source.slot]=op=="Fold" end
    end
    layouts[source.code]=state
    if pcall(refresh) then return true end
    layouts[source.code]=previous
    return false
end
local function send(token,op,retried)
    -- Dispatch always checks live state, even on a reentrant callback.
    local function read(key) return GetNPCBlackboard(player(), "$JFD_" .. key) end
    inspection=nil
    local old = token.entry
    noticeCode,notice=old.code,nil
    local current = scan(old.object)[old.slot]
    if not current or current.code ~= old.code or not sameMembers(current,old) or
        current.assignment ~= old.assignment or read("Schema") ~= 1 or
        token.session ~= read("Session") or token.revision ~= read("Revision") or
        read("Request") or (plans[op] and not compatible(current,op)) then
        notice = "Changed. Reopen panel"
        return false
    end
    if op=="Inline" or op=="EditProfiles" or op=="Fold" or op=="Expand" or op=="FoldAll" or op=="ExpandAll" then
        return setLayout(old,op,token.session)
    end
    local key,km=op:match("^Rear:(%a+):(%d+)$")
    if key then
        if current.assignment~="supplyfleet" or read("Enabled")~=1 then return false end
        SetNPCBlackboard(player(),"$JFD_Rear"..key,tonumber(km))
        return true
    end
    local id = ConvertStringToLuaID(tostring(old.object))
    local request = {token.session, token.revision, old.slot, op, old.code, old.witness,
                     current.assignment == "follow" and 1 or 0}
    local named,name=op:match("^(Named%a+):(.+)$")
    if named then
        if named~="NamedLocal" and named~="NamedTree" and named~="NamedSave" then return false end
        if #name>32 or name:find("[^%w _%-]") or not name:find("%w") then
            notice="Use 1-32 letters, numbers, spaces, - or _"
            return false
        end
        if named~="NamedSave" and not ("|"..(read("PlanNames") or "")):find("|"..name.."|",1,true) then return false end
        op=named
        request[4],request[8]=op,name
    end
    local mark,order=op:match("^Mark:([^:]+):(%a+)$")
    if mark then
        local valid=false
        for _,v in ipairs(marks(current)) do
            if v.id==mark and v.order==order then valid=true break end
        end
        if not valid or select(8,launch(current))~="Designate" or launch(current)~="Manual" then
            notice="Contact changed. Reopen panel"
            return false
        end
        op="Mark"
        request[4],request[8],request[9]=op,mark,order
    end
    if op=="Leader" or op=="Designate" or op=="Mark" or op=="Unmark" or op=="Authorize" or op=="Auto" or op=="FleetAttack" or op=="Autonomous" or op=="Manual" or op=="Stay" or op=="Commander" or op=="SupplyFleet" or op=="FleetCare" or op=="Once" or op=="Repeat" then
        if role(current)~="Strike" or not compatible(current,"Strike") then return false end
        if op=="Authorize" then
            local policy,target,serial,used=launch(current)
            if policy~="Manual" or not target or used or target~=token.target or serial~=token.serial then
                notice="Target changed. Reopen panel"
                return false
            end
            request[8],request[9]=target,serial
        end
    end
    if op=="ProfileApply" then
        if not token.nonce then return false end
        request[8]=token.nonce
    end
    SetNPCBlackboard(player(),"$JFD_Request",request)
    pending = old
    releaseRetry=nil
    if op=="Release" and not retried then
        local _,_,generation=settings(old)
        if generation then
            releaseRetry={token=token,generation=generation,plan=role(old)}
        end
    end
    local ok,err = pcall(AddUITriggeredEvent,"JFD_Groups","Apply",id)
    if not ok then
        SetNPCBlackboard(player(),"$JFD_Request",nil)
        pending=nil
        releaseRetry=nil
        error(err)
    end
    return true
end
-- Use existing MD commands so resets keep the normal revision and ownership checks.
local defaultChoice = {
    Manual=true, Standard=true, Normal=true, Stay=true, Once=true, Leader=true,
    SpreadCAP=true, OpportunisticCAP=true, GuardPrize=true, Airborne=true, YieldHull=true,
    StandardRange=true, LeaderFocus=true, BalancedRisk=true, StopTransit=true,
    AutoSpacing=true, WaveWing=true, CloseScreen=true, RearOnly=true,
}
local function choice(id,text,active)
    if id=="Release" then text="Clear doctrine"
    elseif defaultChoice[id] then text="Default - "..text end
    return {id=id,text=text,active=active,icon="",displayremoveoption=false}
end
-- The native selector owns the shape and still performs X4's skill checks.
-- Keep a flat blackboard list so nested Lua tables need no conversion.
-- Each record is commander code, native id, spacing %, depth %, tolerance m, facing.
local function formationRecord(code)
    local list=GetNPCBlackboard(player(),"$JFD_Formations") or {}
    for i=1,#list,6 do
        if list[i]==code then return list,i end
    end
    local i=#list+1
    list[i],list[i+1],list[i+2],list[i+3],list[i+4],list[i+5]=code,"",100,100,500,"heading"
    return list,i
end
local function managedCode(object)
    if not object or read("Enabled")~=1 then return end
    local owned,class,code=GetComponentData(object,"isplayerowned","classid","idcode")
    if owned and code and Helper.isComponentClass(class,"ship") and
        ((read("Active") or ""):find(code..":",1,true) or (read("View") or ""):find(code..":",1,true)) then
        return code
    end
end
local function rememberShape(object,shape)
    if type(shape)~="string" or shape=="" then return end
    local code=managedCode(object)
    if not code then return end
    local list,i=formationRecord(code)
    list[i+1]=shape
    SetNPCBlackboard(player(),"$JFD_Formations",list)
end
local function restoreSelection(frame,first,object)
    local code=managedCode(object)
    if not code or not (read("Active") or ""):find(code..":",1,true) then return end
    local list,i=formationRecord(code)
    local shape=list[i+1]
    if shape=="" then return end
    for n=first,#frame.content do
        for _,row in ipairs(frame.content[n].rows or {}) do
            if type(row.rowdata)=="table" and row.rowdata[1]=="formation" and row[5] then
                local props=row[5].properties
                for _,opt in ipairs(props.options or {}) do
                    if opt.id==shape and opt.active and props.active then
                        props.startOption=shape
                        return
                    end
                end
            end
        end
    end
end
local function afterNative(callback,...)
    local ok,err=pcall(callback)
    if not ok then DebugError("[JFD] Formation display: "..tostring(err)) end
    return ...
end
local function hookSelector(owner,key,context)
    local native=owner and owner[key]
    if type(native)~="function" then return end
    owner[key]=function(...)
        local object,shape=context(...)
        -- X4 refreshes the map synchronously inside its confirmation callback.
        -- Cache intent before that refresh, leaving native validation and
        -- dispatch untouched. A cancelled selector carries no shape.
        local ok,err=pcall(rememberShape,object,shape)
        if not ok then DebugError("[JFD] Formation choice: "..tostring(err)) end
        return native(...)
    end
end
hookSelector(menu,"dropdownBehaviourFormation",function(_,shape) return menu.infoSubmenuObject,shape end)
local interact=Helper.getMenu("InteractMenu")
hookSelector(interact,"buttonFormationShape",function(shape)
    return interact.componentSlot and interact.componentSlot.component,shape
end)
local orderQueue=menu.createOrderQueue
if type(orderQueue)=="function" then
    menu.createOrderQueue=function(frame,...)
        local object,first=menu.infoSubmenuObject,#(frame.content or {})+1
        return afterNative(function()
            if frame.content and object==menu.infoSubmenuObject then restoreSelection(frame,first,object) end
        end,orderQueue(frame,...))
    end
end

local formFields={
    {"Slot spacing",2,{{75,"Tight"},{100,"Standard"},{125,"Loose"},{150,"Extra wide"},{1000,"1 km"},{1500,"1.5 km"},{2000,"2 km"},{2500,"2.5 km"},{3000,"3 km"},{3500,"3.5 km"},{4000,"4 km"}}},
    {"Rank depth",3,{{50,"Shallow"},{100,"Standard"},{150,"Deep"},{200,"Very deep"}}},
    {"Position tolerance",4,{{400,"Rigid - 400 m"},{500,"Standard - 500 m"},{1000,"Flexible - 1 km"}}},
    {"Face",5,{{"heading","Flagship heading"},{"travel","Direction of travel"},{"target","Commander's target"}}}
}
-- Sparse commander settings. No saved record means Battle Line.
local function flagshipRow(t,object,code)
    local function eligible()
        if read("Enabled")~=1 or type(GetCommander)~="function" then return false end
        local parent=GetCommander(object)
        if parent and tonumber(parent)~=0 then return false end
        local owned,id,kind=GetComponentData(object,"isplayerowned","idcode","shiptype")
        return owned and id==code and kind=="carrier"
    end
    if not eligible() then return end
    local function setting()
        local rows=GetNPCBlackboard(player(),"$JFD_Flagships") or {}
        for i=1,#rows,2 do
            if rows[i]==code then return rows,i,rows[i+1] end
        end
        return rows,#rows+1,"Line"
    end
    local _,_,mode=setting()
    local session=read("Session")
    local row=t:addRow("jfd_flagship",{})
    local helpText="Armed carrier on autonomous defence or patrol. Battle Line uses weapon range. Carrier follows native wing logic. Rear Echelon keeps radar distance even with docked wings. Direct orders take precedence."
    row[2]:setColSpan(3):createText("Flagship posture",{mouseOverText=helpText})
    local cell=row[5]:setColSpan(9)
    cell:createDropDown({choice("Line","Battle Line (default)",true),choice("Carrier","Carrier (native)",true),choice("Rear","Rear Echelon",true)},
        {startOption=mode,optionHeight=0,optionWidth=0,mouseOverText=helpText})
    cell.handlers.onDropDownActivated=function()
        unlock()
        locked={previous=menu.noupdate}
        menu.noupdate=true
    end
    cell.handlers.onDropDownRemoved=unlock
    cell.handlers.onDropDownConfirmed=function(_,id)
        unlock()
        if id~="Line" and id~="Carrier" and id~="Rear" then return end
        if object~=menu.infoSubmenuObject or read("Session")~=session or not eligible() then return end
        local rows,i,current=setting()
        if current~=mode or current==id then return end
        if id=="Line" then
            table.remove(rows,i+1)
            table.remove(rows,i)
        else
            rows[i],rows[i+1]=code,id
        end
        SetNPCBlackboard(player(),"$JFD_Flagships",#rows>0 and rows or nil)
    end
end
local function formationRows(t,object,code)
    if not orderQueue or read("Enabled")~=1 then return end
    local list,i=formationRecord(code)
    local header=t:addRow(false,{bgColor=Color["row_title_background"]})
    header[1]:setColSpan(13):createText("Battle positions  |  Choose shape in Behaviour > Formation")
    for _,field in ipairs(formFields) do
        local row=t:addRow("jfd_position",{})
        row[2]:setColSpan(3):createText(field[1])
        local cell,opts,values=row[5]:setColSpan(9),{},{}
        for _,v in ipairs(field[3]) do
            local id=tostring(v[1])
            values[id]=v[1]
            opts[#opts+1]=choice(id,v[2],true)
        end
        local offset=field[2]
        cell:createDropDown(opts,{startOption=tostring(list[i+offset]),optionHeight=0,optionWidth=0})
        cell.handlers.onDropDownActivated=function()
            unlock()
            locked={previous=menu.noupdate}
            menu.noupdate=true
        end
        cell.handlers.onDropDownRemoved=unlock
        cell.handlers.onDropDownConfirmed=function(_,id)
            unlock()
            if not values[id] or object~=menu.infoSubmenuObject or managedCode(object)~=code then return end
            local current,j=formationRecord(code)
            current[j+offset]=values[id]
            SetNPCBlackboard(player(),"$JFD_Formations",current)
        end
    end
end
local function chooser(cell,entry,options,initial,nonce)
    -- X4 measures the available popup rectangle after scaling. A fixed
    -- optionHeight here can leave no visible choices near a panel edge.
    cell:createDropDown(options,{startOption=initial,optionHeight=0,optionWidth=0})
    local token = snapshot(entry)
    token.nonce=nonce
    cell.handlers.onDropDownActivated = function()
        unlock()
        locked = { previous=menu.noupdate }
        menu.noupdate = true
        -- Keep the session, revision and members shown when this row was drawn.
    end
    cell.handlers.onDropDownRemoved = unlock
    cell.handlers.onDropDownConfirmed = function(_,op)
        unlock()
        if not op or op=="None" then return end
        local ok,result=pcall(send,token,op)
        if not ok then logError(result) end
    end
end
-- Supply Fleet remains the native assignment. Movement has its own
-- opt-out so a group excluded from combat profiles still gets protection.
local rearRanges={
    {"trail","Cruise trail",10,5,10,15,20},
    {"combat","Combat trail",30,20,30,40,50},
    {"clear","Enemy clearance",25,25,30,35,40},
    {"escape","Emergency retreat",15,10,15,20},
    {"guns","Gun margin",20,15,20,25,30}
}
local function rearMode(entry)
    return (read("RearView") or ""):find(entry.code..":"..entry.slot.."|",1,true) and "RearNative" or "RearAuto"
end
local function rearPanel(t,entry)
    local row=t:addRow("jfd_rear",{})
    row[2]:createText("Positioning")
    chooser(row[3]:setColSpan(11),entry,{
        choice("RearAuto","Rear Echelon (default)",true),
        choice("RearNative","Native formation",true)
    },function() return rearMode(entry) end)
    if rearMode(entry)=="RearNative" then return end
    for _,spec in ipairs(rearRanges) do
        local opts={}
        for i=4,#spec do
            local km=spec[i]
            opts[#opts+1]=choice("Rear:"..spec[1]..":"..km,km.." km"..(km==spec[3] and " (default)" or ""),true)
        end
        local key,default=spec[1],spec[3]
        local r=t:addRow("jfd_rear",{})
        r[2]:createText(spec[2].." (all fleets)")
        chooser(r[3]:setColSpan(11),entry,opts,function()
            return "Rear:"..key..":"..math.floor(tonumber(read("Rear"..key)) or default)
        end)
    end
end
local function turretWarning(entry)
    local key=entry.code..":"..entry.slot..":"
    local warnings=read("Warnings") or ""
    local _,offset=warnings:find(key,1,true)
    if not offset then return end
    local ship,mode=warnings:match("([^:|]+):([FCD])|",offset+1)
    if not ship then return end
    local count=1
    while true do
        _,offset=warnings:find(key,offset+1,true)
        if not offset then break end
        count=count+1
    end
    return ship,mode,count
end
-- Keep narrow map columns readable at large font scales. X4 polls
-- mouseOverText before text, so use the last rendered label for the hover.
-- The tooltip never rescans a group or reads another commander's state.
local function overview(code)
    local lines={}
    local labels={"on duty","attacking","screening","watching","returning","service","hull damage","recovering","pending","range hold","exposed","out of ammo","below initial roster"}
    local tactics=read("Tactics") or ""
    if tactics:sub(1,8)=="Reduced|" then lines[1]="Reduced sampling and slower formation reviews. Safety checks active." end
    for owner,slot,roleName,values in tactics:gmatch("([^:|]+):(%d+):(%a+):([%d:]+)|") do
        if owner==code then
            local line={ReadText(20401,tonumber(slot)).." / "..(plans[roleName] or roleName)}
            local i=0
            for n in values:gmatch("%d+") do
                i=i+1
                if n~="0" and labels[i] then line[#line+1]=n.." "..labels[i] end
            end
            lines[#lines+1]=table.concat(line,", ")
        end
    end
    if #lines==0 then return "" end
    return "\n"..table.concat(lines,"\n")
end
local function liveLabel(cell,caption,style,prefix,commander)
    local props,last,detail={},nil,nil
    for k,v in pairs(style or {}) do props[k]=v end
    props.mouseOverText=function()
        return (prefix or "")..(last or ""):gsub(" | ","\n")..(detail and ("\n"..detail) or "")..(commander and overview(commander) or "")
    end
    cell:createText(function()
        last,detail=caption()
        return last
    end,props)
end
-- Replacement has an independent panel and revision. In particular the last
-- loss must not make the controls disappear with the last group member.
local function replacementRows(t,object,groups)
    local view=read("RebuildView")
    if not view or read("Enabled")~=1 then return end
    local ours,class,code,native=GetComponentData(object,"isplayerowned","classid","idcode","isfleetlead")
    if not ours or not code or not Helper.isComponentClass(class,"ship") then return end
    local policies={}
    for owner,index,mode,count,status in view:gmatch("([^|:]+):(%d+):([^:|]+):(%d+):([^|]*)|") do
        if owner==code then
            policies[tonumber(index)]={mode=mode,label=count.." queued / "..status}
        end
    end
    if not next(groups) and not next(policies) and not read("FleetSerial") then return end
    local suppliers,labels={},{}
    for id,label in (read("YardOwners") or ""):gmatch("([^|:]+):([^|]+)|") do
        local key="Yard_"..id
        if not labels[key] then
            suppliers[#suppliers+1]=key
            labels[key]=label
        end
    end
    table.sort(suppliers,function(a,b) return labels[a]<labels[b] end)
    local serial,session=read("RebuildSerial"),read("Session")
    local function control(cell,slot,opts,start)
        cell:createDropDown(opts,{startOption=start,optionHeight=0,optionWidth=0})
        cell.handlers.onDropDownActivated=function()
            unlock()
            locked={previous=menu.noupdate}
            menu.noupdate=true
        end
        cell.handlers.onDropDownRemoved=unlock
        cell.handlers.onDropDownConfirmed=function(_,op)
            unlock()
            if not op or op=="None" or op=="Info" then return end
            local owned,actual,lead=GetComponentData(object,"isplayerowned","idcode","isfleetlead")
            if not owned or actual~=code or serial~=read("RebuildSerial") or session~=read("Session")
                or read("RebuildRequest") then return end
            if slot>=0 and op~="Off" then
                if lead then return end
                if slot>0 and (op~="Inherit" or groups[slot]) then
                    local now=scan(object)[slot]
                    if not now or not groups[slot] or now.assignment~=groups[slot].assignment
                        or not sameMembers(now,groups[slot]) then return end
                end
            end
            SetNPCBlackboard(player(),"$JFD_RebuildRequest",{session,serial,code,slot,op})
            local ok,err=pcall(AddUITriggeredEvent,"JFD_Replacements","Set",ConvertStringToLuaID(tostring(object)))
            if not ok then SetNPCBlackboard(player(),"$JFD_RebuildRequest",nil) logError(err) end
        end
    end
    local row=t:addRow("jfd_rebuild",{bgColor=Color["row_title_background"]})
    row[2]:createText("Replace losses",{mouseOverText="Commander covers the flagship and all nested groups. Inherit follows the flagship. Off excludes this group. Future losses only. Allied yards require +20. Preferences fall back to other eligible yards. Off clears unpaid requests. Paid builds finish."})
    local opts={choice("Info","Fleet reserve / "..tostring(read("RebuildReserve") or 10).."M Cr",true)}
    for _,n in ipairs({0,1,5,10,25,50,100,250,500,1000}) do
        opts[#opts+1]=choice("Floor"..n,"Keep "..n.."M Cr empire-wide",true)
    end
    opts[#opts+1]=choice("Report","Log all queued replacements",true)
    opts[#opts+1]=choice("Stop","Disable all / clear unpaid queue",view~="")
    control(row[3]:setColSpan(11),-1,opts,"Info")
    t:addRow("jfd_total",{})[2]:setColSpan(12):createText(read("RebuildTotals") or "0 queued")
    local nested=type(GetCommander)=="function" and GetCommander(object)
    for slot=0,10 do
        local p=policies[slot]
        if (slot==0 and not nested) or groups[slot] or p then
            local r=t:addRow("jfd_rebuild",{})
            r[2]:createText(slot==0 and "Commander + fleet" or ReadText(20401,slot))
            local enable=not native and ((slot==0 and not nested) or groups[slot]~=nil)
            local choices={choice("Off",slot==0 and "Off" or "Off / exclude group",true)}
            if slot>0 then choices[#choices+1]=choice("Inherit","Inherit from fleet commander",enable or (not native and p~=nil)) end
            choices[#choices+1]=choice("Own","Player yards only",enable)
            choices[#choices+1]=choice("Prefer","Player first, then allies",enable)
            choices[#choices+1]=choice("Ally","Allied yards only",enable)
            for _,key in ipairs(suppliers) do
                choices[#choices+1]=choice(key,"Prefer "..labels[key],enable)
            end
            if p and p.mode=="Paused" then
                choices[#choices+1]=choice(p.mode,"Paused - select preference",false)
            elseif p and p.mode:match("^Yard_") and not labels[p.mode] then
                choices[#choices+1]=choice(p.mode,"Preferred ally unavailable - fallback",false)
            end
            control(r[3]:setColSpan(11),slot,choices,p and p.mode or (slot>0 and "Inherit" or "Off"))
            if native or p or slot>0 then t:addRow("jfd_status",{})[3]:setColSpan(11):createText(native and "Native replacement active" or (p and p.label) or "No active fleet coverage") end
        end
    end
end
local function extra(t,label)
    local row=t:addRow("jfd_detail",{})
    row[2]:createText(label)
    return row[3]:setColSpan(11)
end
-- A template can be commissioned on a bare hull. Keep this independent of
-- the group registry, including the per-session edit and preview tokens.
local templatePage,templateDraft = {},{}
local function templateRows(t,object,side)
    local serial,session=read("FleetSerial"),read("Session")
    if not serial or read("Enabled")~=1 then return end
    local ours,class,code=GetComponentData(object,"isplayerowned","classid","idcode")
    if not ours or not code or not Helper.isComponentClass(class,"ship") then return end
    local function sendTemplate(op,arg)
        local mine,_,actual=GetComponentData(object,"isplayerowned","classid","idcode")
        if not mine or actual~=code or session~=read("Session") or serial~=read("FleetSerial")
           or read("FleetRequest") or read("Enabled")~=1 then return end
        SetNPCBlackboard(player(),"$JFD_FleetRequest",{session,serial,code,op,arg or 0})
        local ok,err=pcall(AddUITriggeredEvent,"JFD_Templates","Set",ConvertStringToLuaID(tostring(object)))
        if not ok then SetNPCBlackboard(player(),"$JFD_FleetRequest",nil) logError(err) end
        return ok
    end
    local function label(text,help)
        t:addRow("jfd_fleet_info",{})[2]:setColSpan(12):createText(text,{mouseOverText=help or text})
    end
    local function opt(id,text) return choice(id,text,true) end
    local function dropdown(title,items,start,callback)
        local row=t:addRow("jfd_fleet",{})
        row[2]:setColSpan(3):createText(title)
        local cell=row[5]:setColSpan(9)
        cell:createDropDown(items,{startOption=start,optionHeight=0,optionWidth=0})
        cell.handlers.onDropDownActivated=function()
            unlock()
            locked={previous=menu.noupdate}
            menu.noupdate=true
        end
        cell.handlers.onDropDownRemoved=unlock
        cell.handlers.onDropDownConfirmed=function(_,id)
            unlock()
            if id and id~="None" then callback(id) end
        end
    end
    local function action(title,items,callback)
        table.insert(items,1,opt("None","Choose action"))
        dropdown(title,items,"None",callback)
    end
    local page=templatePage[code] or "Closed"
    local active=read("FleetOptions") or ""
    local selected,node,style,reuse,maintain,yard=active:match("^(%d+):(%d+):(%a+):(%a+):(%a+):(.+)$")
    local names,options,donors={},{},{}
    for id,rev,name in (read("FleetNames") or ""):gmatch("(%d+):(%d+):([^|]+)|") do
        names[id]=name.."  v"..rev
        options[#options+1]=opt(id,names[id])
        if id~=selected then donors[#donors+1]=opt(id,names[id]) end
    end
    local link
    for flag,id,rev,status,done,total,paid,ordered,estimate,msg in (read("FleetLinks") or ""):gmatch("([^|:]+):(%d+):(%d+):(%a+):(%d+):(%d+):([^:]+):(%d+):([^:]+):([^|]*)|") do
        if flag==code then link={id=id,rev=rev,status=status,done=done,total=total,paid=paid,ordered=ordered,estimate=estimate,msg=msg} end
    end
    local function refresh()
        local redraw=side=="left" and menu.refreshInfoFrame or menu.refreshInfoFrame2
        if redraw then redraw() end
    end
    local function show(id)
        if id=="New" and templateDraft[code] then templateDraft[code].saved=nil end
        templatePage[code]=id
        refresh()
    end
    local function heading(text)
        t:addRow(false,{bgColor=Color["row_title_background"]})[1]:setColSpan(13):createText(text,Helper.headerRowCenteredProperties)
    end
    local function button(cell,text,click,help)
        cell:createButton({height=Helper.standardTextHeight,mouseOverText=help or text}):setText(text,{halign="center"})
        cell.handlers.onClick=click
    end
    local function full(text,click,help)
        button(t:addRow("jfd_fleet_button",{})[2]:setColSpan(12),text,click,help)
    end
    local function tabs(a,b)
        local row=t:addRow("jfd_fleet_nav",{})
        local function tab(column,item)
            local current=item[1]==page
            button(row[column]:setColSpan(6),(current and "Close " or "")..item[2],
                function() show(current and "Closed" or item[1]) end,item[3])
        end
        tab(2,a)
        tab(8,b)
    end
    local title="Fleet Templates  /  "..code
    if link then title=title.."  /  "..link.status.."  "..link.done.."/"..link.total end
    heading(title)
    tabs({"New","New template","Save this ship and all its subordinates as a new design."},
         {"Build","Reconcile fleet","Compare this flagship with a template and build missing ships."})
    tabs({"Edit","Edit template","Change a saved design without changing deployed fleets."},
         {"Progress","Projects","Check procurement, costs and blocked ships."})
    if page=="Closed" then return end
    local note=read("FleetNote") or ""
    local draft=templateDraft[code]
    if not draft or draft.session~=session then
        draft={session=session,name=""}
        templateDraft[code]=draft
    end
    if page=="New" then
        heading("Create a template from "..code)
        if draft.saving and serial~=draft.saving then
            draft.saving=nil
            if #options>draft.previous then
                draft.saved=names[selected]
                draft.name=""
            end
        end
        if draft.saved then
            label("Saved "..draft.saved)
            label(note)
            full("Reconcile this fleet",function() show("Build") end)
            full("Create another template",function() draft.saved=nil refresh() end)
            return
        end
        label("Includes this ship, its wings and their equipment.")
        label("Saving leaves ships and credits unchanged.")
        local row=t:addRow("jfd_fleet_save",{})
        row[2]:setColSpan(3):createText("Name")
        local box=row[5]:setColSpan(9)
        box:createEditBox({description="Enter a template name",maxChars=32}):setText(draft.name)
        box.handlers.onEditBoxDeactivated=function(_,text,changed)
            if changed~=false then
                draft.name=tostring(text or ""):gsub("[|:%c]"," "):match("^%s*(.-)%s*$")
                draft.error=nil
            end
        end
        full("Save template",function()
            if draft.name=="" then draft.error="Enter a name before saving." refresh() return end
            if draft.saving==serial or read("FleetRequest") then return end
            draft.previous=#options
            if sendTemplate("Save",draft.name) then draft.saving=serial end
        end)
        if draft.error then label(draft.error) elseif note:find("Over 512",1,true) then label(note) end
        return
    end
    if page=="Progress" then
        heading("Fleet construction projects")
        if note~="" then label(note) end
        if link then
            label("Linked to "..(names[link.id] or "?").."  /  applied v"..link.rev)
            label(link.done.." of "..link.total.." assigned  /  "..link.ordered.." ordered")
            label(link.paid.." Cr spent  /  "..link.estimate.." Cr estimated")
            for id,built,blocked in (read("FleetProgress") or ""):gmatch("([^|:]+):(%d+):(%d+)|") do
                if id==code then label(built.." delivered by yards  /  "..blocked.." blocked or waiting") end
            end
            label(link.msg)
            local actions={opt("Report","Log all ship statuses")}
            if link.status=="Active" or link.status=="Paused" then
                actions[#actions+1]=link.status=="Active" and opt("Pause","Pause procurement") or opt("Resume","Resume procurement")
                actions[#actions+1]=opt("Stop","Stop project and leave paid ships at yards")
            end
            action("Project",actions,function(id) sendTemplate(id) end)
        else label("No associated fleet on this ship.") end
        for flag,id,rev,status,done,total in (read("FleetLinks") or ""):gmatch("([^|:]+):(%d+):(%d+):(%a+):(%d+):(%d+):[^|]*|") do
            label(flag.."  "..(names[id] or id).."  /  v"..rev.."  "..status.."  "..done.."/"..total)
        end
        return
    end
    if #options==0 then
        label("No saved templates yet.")
        full("Create from this ship",function() show("New") end)
        return
    end
    heading(page=="Edit" and "Edit saved template" or "1. Select a template")
    dropdown("Template",options,selected,function(id) sendTemplate("Pick",tonumber(id)) end)
    if not names[selected] then label("Select a template to continue.") return end
    if page=="Edit" then
        label(note)
        local parts,qty,priority,detail={}
        for id,up,slot,count,rank,service,marines,role,policy,mode,hull in (read("FleetParts") or ""):gmatch("(%d+):(%d+):(%d+):(%d+):(%d+):(%d+):(%d+):([^:]+):([^:]+):([^:]+):([^|]+)|") do
            local parent=up=="0" and "Flagship" or ("under #"..up.." / "..ReadText(20401,tonumber(slot)))
            parts[#parts+1]=opt(id,"#"..id.."  "..count.." x "..hull.."  "..parent)
            if id==node then
                qty,priority=count,rank
                detail=parent.." / "..role.." / "..policy.." / "..mode.." / "..service.." service / "..marines.." marines"
            end
        end
        if not detail then return end
        dropdown("Branch",parts,node,function(id) sendTemplate("Node",tonumber(id)) end)
        label(detail)
        if node~="1" then
            local row=t:addRow("jfd_fleet_qty",{})
            row[2]:setColSpan(3):createText("Copies")
            local box=row[5]:setColSpan(9)
            box:createEditBox({description="Copies per parent including children. Zero omits this branch.",maxChars=3}):setText(qty)
            box.handlers.onEditBoxDeactivated=function(_,value,changed)
                local n=tonumber(value)
                if changed~=false and n and n>=0 and n<=512 and n==math.floor(n) then sendTemplate("Qty",n) end
            end
            local ranks={}
            for i=1,9 do ranks[i]=opt(tostring(i),"Priority "..i..(i==1 and " (first)" or "")) end
            dropdown("Custom",ranks,priority,function(id) sendTemplate("Priority",tonumber(id)) end)
        end
        local slots={}
        for i=1,10 do slots[i]=opt(tostring(i),"Add "..code.." design to "..ReadText(20401,i)) end
        action("Add child",slots,function(id) sendTemplate("Add",tonumber(id)) end)
        if #donors>0 then action("Copy wings",donors,function(id) sendTemplate("Graft",tonumber(id)) end) end
        action("Revise",{opt("Swap","Use "..code.." as selected hull and equipment"),opt("Update","Replace entire design from "..code)},function(id) sendTemplate(id) end)
        return
    end
    local parent=type(GetCommander)=="function" and GetCommander(object)
    if parent and tonumber(parent)~=0 then label("Open the fleet commander's Loadout to reconcile.") return end
    if link and (link.status=="Active" or link.status=="Paused") then
        label("This fleet already has a project in progress.")
        full("Manage project",function() show("Progress") end)
        return
    end
    local function option(id) sendTemplate("Option",id) end
    full(draft.options and "Hide build settings" or "Build settings",function() draft.options=not draft.options refresh() end)
    if draft.options then
        dropdown("Priority",{opt("Balanced","Balanced"),opt("Capital","Capitals first"),opt("Economy","Economy first"),opt("Custom","Custom branch priorities")},style,option)
        dropdown("Source",{opt("Build","Order missing ships"),opt("Reuse","Use eligible idle ships first")},reuse,option)
        dropdown("Losses",{opt("Saved","Restore saved policies"),opt("Keep","Keep existing policies only"),opt("All","Enable for all groups and flagship")},maintain,option)
        local yards={opt("Saved","Saved preferences, otherwise player first"),opt("Own","Player yards only"),opt("Prefer","Player first, then allies"),opt("Ally","Allied yards only")}
        for id,name in (read("YardOwners") or ""):gmatch("([^|:]+):([^|]+)|") do yards[#yards+1]=opt("Yard_"..id,"Prefer "..name) end
        dropdown("Yards",yards,yard,function(id) sendTemplate("Yard",id) end)
    end
    label("Credit reserve  /  "..tostring(read("RebuildReserve") or "?").."M Cr")
    heading("2. Compare with "..code)
    label("Preview keeps all ships and spends no credits.")
    full("Preview missing ships",function() sendTemplate("Preview") end)
    local flag,total,matched,adopt,buy,price,conflicts,body=(read("FleetReport") or ""):match("^([^:]+):(%d+):(%d+):(%d+):(%d+):([^:]+):(%d+)|(.*)$")
    if flag~=code then
        if note~="" then label(note) end
        return
    end
    heading("3. Review "..names[selected])
    label(matched.." of "..total.." matched  /  "..adopt.." transfers  /  "..buy.." builds")
    local amount=tostring(price):reverse():gsub("(%d%d%d)","%1,"):reverse():gsub("^,","")
    label("Estimate  /  "..amount.." Cr before yard premiums")
    local builds,counts={},{}
    for state,hull in body:gmatch("%d+:%d+:([^:]+):([^|]+)|") do
        if state=="Build" then
            if not counts[hull] then builds[#builds+1]=hull counts[hull]=0 end
            counts[hull]=counts[hull]+1
        elseif state:find("^Reuse ") then
            label(state.."  /  "..hull)
        end
    end
    for _,hull in ipairs(builds) do label("Build "..counts[hull].." x "..hull) end
    if conflicts~="0" then
        label("Blocked  /  "..conflicts.." conflicts. Check groups and fleet size.")
        label(note)
    else
        label("Existing ships stay. Check pending replacements first.")
        if buy=="0" and adopt=="0" then label("No ships missing. Confirmation applies settings only.") end
        full("Confirm reconciliation",function() sendTemplate("Start") end,
            "Authorize the displayed purchases, transfers and group settings for "..code..".")
    end
    local lines,rows={},{}
    for index,up,state,hull in body:gmatch("(%d+):(%d+):([^:]+):([^|]+)|") do
        local key=state.." / "..hull.." under #"..up
        if not rows[key] then lines[#lines+1]=key rows[key]=0 end
        rows[key]=rows[key]+1
    end
    full(draft.detail and "Hide ship list" or "Show ship list",function() draft.detail=not draft.detail refresh() end)
    if draft.detail then
        for _,key in ipairs(lines) do label(rows[key].." x "..key) end
    end
end
local function append(t,object,instance)
    if failed or seen[t] or read("Schema") ~= 1 or not read("Session") then return end
    local groups=scan(object)
    if instance then watched[instance]={object=object,groups=groups,nextCheck=0,revision=read("Revision"),offers=read("Offers"),marks=read("Marks"),rebuild=read("RebuildSerial"),fleet=read("FleetSerial")} end
    templateRows(t,object,instance)
    local _,first=next(groups)
    if not first then seen[t]=true replacementRows(t,object,groups) return end
    seen[t]=true
    flagshipRow(t,object,first.code)
    formationRows(t,object,first.code)
    local head=t:addRow(false,{bgColor=Color["row_title_background"]})
    liveLabel(head[1]:setColSpan(13),function()
        if inspection and first.code==inspection.code and groups[inspection.slot]
            and groups[inspection.slot].count==inspection.size and inspection.revision==read("Revision") then
            return inspection.text
        end
        if read("Enabled")==1 and (read("Warnings") or "")~="" then
            for slot=1,10 do
                local entry=groups[slot]
                if entry and plans[role(entry)] and (read("Active") or ""):find(entry.code..":"..slot..":",1,true) then
                    local ship,mode,count=turretWarning(entry)
                    if ship then
                        if mode=="D" then return ReadText(20401,slot).." | "..ship.." all turrets on Defend" end
                        return ReadText(20401,slot).." | "..ship.." turrets target "..(mode=="F" and "fighters" or "capitals").." only"
                    end
                end
            end
        end
        return "Fleet Doctrine  |  " .. (noticeCode==first.code and notice or "Select a doctrine or hover a group for help")
    end,Helper.headerRowCenteredProperties,nil,first.code)
    for n=1,10 do
        local entry=groups[n]
        if entry then
            entry.instance=instance
            local row=t:addRow("jfd_group",{bgColor=Color["row_title_background"]})
            local groupText=ReadText(20401,n) .. " (" .. entry.count .. ")  " .. (assignmentNames[entry.assignment] or entry.assignment)
            row[2]:setColSpan(7):createText(groupText,{mouseOverText=entry.code.." / "..groupText.."\n"..help})
            local enabled=read("Enabled")==1
            local choices={choice("Release","No doctrine",enabled),choice("Vanilla",entry.assignment=="supplyfleet" and "Supply Fleet (skip combat profiles)" or "Vanilla (skip profiles)",enabled)}
            for _,id in ipairs(roleOrder) do
                if compatible(entry,id) then choices[#choices+1]=choice(id,plans[id],enabled) end
            end
            if plans[role(entry)] and not compatible(entry,role(entry)) then
                choices[#choices+1]=choice(role(entry),plans[role(entry)].." (paused)",false)
            end
            local actions={
                choice(compact(entry) and "Expand" or "Fold",compact(entry) and "Show group settings" or "Hide group settings",enabled and plans[role(entry)]~=nil),
                choice("Inspect","Check turret modes",read("Enabled")==1),
                choice("Chain","Check command orders",read("Enabled")==1),
                choice("Limits","Check effective limits",read("Enabled")==1 and compatible(entry,role(entry)) and plans[role(entry)]~=nil),
                choice("Readiness","Check group readiness",read("Enabled")==1 and compatible(entry,role(entry))),
                choice("Orders","Check live orders",read("Enabled")==1),
                choice("WatchGroup","Log this group for 2 min",read("Enabled")==1),
                choice("StopWatch","Stop logging this group",read("Sampling")==entry.code..":"..n)
            }
            for _,action in ipairs(actions) do choices[#choices+1]=action end
            chooser(extra(t,entry.assignment=="supplyfleet" and "Resupply" or "Doctrine"),entry,choices,function() return role(entry) end)
            liveLabel(row[9]:setColSpan(5),function()
                if entry.assignment=="supplyfleet" then return read("Enabled")==1 and rearMode(entry)=="RearAuto" and "Rear Echelon" or "Native resupply" end
                if read("Enabled")~=1 then return "Disabled" end
                if role(entry)=="Vanilla" then return "Native | Opted out" end
                if not plans[role(entry)] then return "Native" end
                if not compatible(entry,role(entry)) then return "Suspended" end
                local active=read("Active") or ""
                local key=entry.code..":"..entry.slot..":"
                local _,last=active:find(key,1,true)
                if not last then return (read("Reserve") or ""):find(key,1,true) and "Reserve" or "Standing by" end
                local count=0
                while last do
                    count=count+1
                    _,last=active:find(key,last+1,true)
                end
                local mission=read("Missions") or ""
                local work=0
                for id in mission:gmatch("[^|]+") do if id==key then work=work+1 end end
                if role(entry)=="FieldRepair" then return count.."/"..entry.count.." assigned | "..work.." dispatched" end
                    local safety,detail=screenSafety(entry)
                if work>0 then return count.."/"..entry.count.." active | Mission "..work,detail end
                local ship,_,affected=turretWarning(entry)
                if ship then return count.."/"..entry.count.." | Check turrets ("..affected..")",detail end
                if safety then return safety,detail end
                if count~=entry.count then return count.."/"..entry.count.." active" end
                return role(entry)=="Screen" and "Screening" or "Active"
            end,nil,entry.code.." / "..groupText.."\n")
            if enabled and entry.assignment=="supplyfleet" then rearPanel(t,entry) end
            if plans[role(entry)]~=nil and compatible(entry,role(entry)) and read("Enabled")==1 then
                if role(entry)=="Strike" then
                    local policy,target,serial,used,partial=launch(entry)
                    local fire=t:addRow("jfd_launch",{})
                    fire[2]:createText("Strike release")
                    chooser(fire[3]:setColSpan(11),entry,{
                        choice("Manual","Manual",true),
                        choice("Auto","Carrier target",true),
                        choice("FleetAttack","Fleet target",true),
                        choice("Autonomous","Autonomous",true)
                    },function() return (launch(entry)) end)
                    local active=(read("Active") or ""):find(entry.code..":"..entry.slot..":",1,true)
                    if policy=="Manual" and active and target and not used then
                        chooser(extra(t,"Release"),entry,{
                            choice("None",partial and "Ships on hold" or "Hold "..target,true),
                            choice("Authorize",(partial and "Send held " or "Send ")..target,true)
                        },function() return "None" end)
                    else
                        extra(t,"Release"):createText(function()
                            local mode,id,_,released=launch(entry)
                            if mode~="Manual" then return mode=="Autonomous" and "Nearest enemy capital" or "Automatic" end
                            if not (read("Active") or ""):find(entry.code..":"..entry.slot..":",1,true) then return "Per target" end
                            if released and id then return "Sent "..id end
                            return id and "Reopen to send" or "Awaiting target"
                        end)
                    end
                end
                local details=t:addRow("jfd_settings",{})
                local token=snapshot(entry)
                details[2]:createText(compact(entry) and "Settings" or "Clearance",{mouseOverText="Doctrine stays assigned. Ships resume after other orders or repairs."})
                if compact(entry) then
                    details[3]:setColSpan(11):createButton({height=Helper.standardTextHeight}):setText("Show group settings",{halign="center"})
                    details[3].handlers.onClick=function()
                        local ok,err=pcall(send,token,"Expand")
                        if not ok then logError(err) end
                    end
                else
                    chooser(details[3]:setColSpan(11),entry,{
                        choice("Standard","1.5 km",true),choice("Wide","2.5 km",true),
                        choice("Distant","4 km",true)
                    },function() local value=settings(entry) return value end)
                    chooser(extra(t,"Out / back"),entry,{
                        choice("Normal","40 / 85%",true),choice("Cautious","55 / 90%",true),
                        choice("Early","70 / 95%",true)
                    },function() local _,value=settings(entry) return value end)
                    if role(entry)=="Strike" then
                        local ammo=t:addRow("jfd_rearm",{})
                        ammo[2]:createText("Out of missiles")
                        chooser(ammo[3]:setColSpan(11),entry,{
                            choice("Stay","Stay with fleet",true),
                            choice("Commander","Commander only",true),
                            choice("SupplyFleet","Fleet suppliers",true),
                            choice("FleetCare","Rotate for repair and rearm",true)
                        },function()
                            local mode=select(6,launch(entry))
                            return (mode=="Commander" or mode=="SupplyFleet" or mode=="FleetCare") and mode or "Stay"
                        end)
                        extra(t,"Ammunition"):createText(function()
                            local count,first=0,nil
                            for code,slot,ship in (read("Empty") or ""):gmatch("([^:|]+):(%d+):([^|]+)|") do
                                if code==entry.code and tonumber(slot)==entry.slot then
                                    count=count+1
                                    first=first or ship
                                end
                            end
                            if count==0 then return "" end
                            return count==1 and ("Rearm "..first) or (count.." need rearming")
                        end)
                        local sortie=t:addRow("jfd_sortie",{})
                        sortie[2]:createText("After rearm")
                        chooser(sortie[3]:setColSpan(11),entry,{
                            choice("Once","New release",true),
                            choice("Repeat","Repeat strike",true)
                        },function() return select(7,launch(entry))=="Repeat" and "Repeat" or "Once" end)
                        extra(t,"Applies to"):createText("Manual only")
                        local source=t:addRow("jfd_source",{})
                        source[2]:createText("Manual target")
                        chooser(source[3]:setColSpan(11),entry,{
                            choice("Leader","Cmd. Attack",true),
                            choice("Designate","Pick target",true)
                        },function() return select(8,launch(entry))=="Designate" and "Designate" or "Leader" end)
                        local mode,id=launch(entry)
                        local dest=extra(t,"Target")
                        if mode=="Manual" and select(8,launch(entry))=="Designate" then
                            local options={choice("None",id and "Mark "..id or "Select capital",true)}
                            if id then options[#options+1]=choice("Unmark","Clear target",true) end
                            for _,v in ipairs(marks(entry)) do
                                if v.id~=id then options[#options+1]=choice("Mark:"..v.id..":"..v.order,"Mark "..v.id,true) end
                            end
                            if #options>1 then chooser(dest,entry,options,function() return "None" end)
                            else dest:createText("No hostile capitals") end
                        else dest:createText("Manual only") end
                    end
                    if role(entry)=="CAP" then
                        local rules=t:addRow("jfd_caprule",{})
                        rules[2]:createText("Patrol")
                        chooser(rules[3]:setColSpan(11),entry,{
                            choice("SpreadCAP","Cover local threats",true),
                            choice("DirectCAP","Only direct attackers",true),
                            choice("MissileCAP","Extra cover against missiles",true),
                            choice("StrengthCAP","Balance by fitted strength",true)
                        },function()
                            local key="|"..entry.code..":"..entry.slot..":"
                            local data="|"..(read("CAPRule") or "")
                            local _,at=data:find(key,1,true)
                            local v=at and data:sub(at+1):match("^(%a+)|")
                            return (v=="DirectCAP" or v=="MissileCAP" or v=="StrengthCAP") and v or "SpreadCAP"
                        end)
                        local breach=t:addRow("jfd_breach",{})
                        breach[2]:createText("After breach")
                        chooser(breach[3]:setColSpan(11),entry,{
                            choice("GuardPrize","Protect boarded ship at standoff",true),
                            choice("WithdrawCAP","Regroup on commander",true)
                        },function()
                            return ("|"..(read("Withdraw") or "")):find("|"..entry.code..":"..entry.slot..":|",1,true) and "WithdrawCAP" or "GuardPrize"
                        end)
                        local deck=t:addRow("jfd_deck",{})
                        deck[2]:createText("Launch")
                        chooser(deck[3]:setColSpan(11),entry,{
                            choice("Airborne","Already flying only",true),
                            choice("AlertDeck","Include docked on alert",true)
                        },function()
                            return (read("Deck") or ""):find(entry.code..":"..entry.slot..":",1,true) and "AlertDeck" or "Airborne"
                        end)
                    end
                    local damage=t:addRow("jfd_damage",{})
                    damage[2]:createText("Hull <80%")
                    chooser(damage[3]:setColSpan(11),entry,{
                        choice("YieldHull","Native orders",true),
                        choice("RegroupHull","Regroup",true)
                    },function()
                        return (read("Hull") or ""):find(entry.code..":"..entry.slot..":",1,true) and "RegroupHull" or "YieldHull"
                    end)
                    extra(t,"Recovery"):createText(function() return delayText(entry) end)
                    local scope=t:addRow("jfd_scope",{})
                    scope[2]:createText("Limits")
                    local flags=("|"..(read("WingRules") or "")):match("|"..entry.code:gsub("%-","%%-")..":"..entry.slot..":([SMR]+)|") or ""
                    local function restriction(flag,on,off,label)
                        if flags:find(flag,1,true) then return choice(off,"Remove "..label,true) end
                        return choice(on,"Add "..label,true)
                    end
                    chooser(scope[3]:setColSpan(11),entry,{
                        choice("DefaultLimits",entry.assignment=="follow" and "Default (include wings)" or "Default (local)",true),
                        choice("LocalLimits","This group only",true),
                        choice("WingLimits","Include subordinate wings"..(flags~="" and " ["..flags.."]" or ""),true),
                        restriction("S","NoSiege","FreeSiege","wing station ban"),
                        restriction("M","ManualOnly","FreeStrike","manual strikes only"),
                        restriction("R","SafeOnly","FreeRisk","conservative wings")
                    },function()
                        local key="|"..entry.code..":"..entry.slot..":"
                        local data="|"..(read("Scope") or "")
                        local _,at=data:find(key,1,true)
                        local v=at and data:sub(at+1):match("^(%a+)|")
                        return (v=="WingLimits" or v=="LocalLimits") and v or "DefaultLimits"
                    end)
                    chooser(extra(t,"Range"),entry,{
                        choice("ShortRange",role(entry)=="FieldRepair" and "Service 15 km" or role(entry)=="Strike" and "Strike 10 km" or "Pursuit 60%",true),
                        choice("StandardRange",role(entry)=="FieldRepair" and "Service 25 km" or role(entry)=="Strike" and "Strike 25 km" or "Pursuit 100%",true),
                        choice("LongRange",role(entry)=="FieldRepair" and "Service 37.5 km" or role(entry)=="Strike" and "Strike 50 km" or "Pursuit 150%",true)
                    },function()
                        local key="|"..entry.code..":"..entry.slot..":"
                        local data="|"..(read("Range") or "")
                        local _,at=data:find(key,1,true)
                        local v=at and data:sub(at+1):match("^(%a+)|")
                        return (v=="ShortRange" or v=="LongRange") and v or "StandardRange"
                    end)
                    if role(entry)=="Line" or role(entry)=="Artillery" then
                        local row=t:addRow("jfd_battery",{})
                        row[2]:createText("Battery range")
                        local opts={}
                        for _,v in ipairs(batteries) do
                            opts[#opts+1]=choice(v[1],v[1]=="SiegeBattery" and entry.assignment=="bombardment" and "Siege (ships only)" or v[2],true)
                        end
                        chooser(row[3]:setColSpan(11),entry,opts,function()
                            local data="|"..(read("Battery") or "")
                            local _,at=data:find("|"..entry.code..":"..entry.slot..":",1,true)
                            return at and data:sub(at+1):match("^(%a+)|") or "RoleBattery"
                        end)
                        local function priorities()
                            local data="|"..(read("Focus") or "")
                            local _,at=data:find("|"..entry.code..":"..entry.slot..":",1,true)
                            if at then return data:sub(at+1):match("^(%a+):(%a+)|") end
                            return "LeaderFocus","BalancedRisk"
                        end
                        local fire=t:addRow("jfd_fire",{})
                        fire[2]:createText("Targets")
                        chooser(fire[3]:setColSpan(11),entry,{
                            choice("LeaderFocus","Commander target",true),
                            choice("LocalFocus","Local threats",true),
                            choice("LightFocus","Fighters first",entry.assignment~="bombardment"),
                            choice("CapitalFocus","Capitals first",true),
                            choice("BatteryFocus","Split capital hardpoints",true),
                            choice("DefendFocus","Defensive only",true),
                            choice("NativeFocus","No Attack order",true)
                        },function() return (priorities()) end)
                        chooser(extra(t,"Risk"),entry,{
                            choice("CarefulRisk","Conservative",true),
                            choice("BalancedRisk","Balanced",true),
                            choice("AssertiveRisk","Aggressive",true),
                            choice("AdaptiveRisk","Adapt to local strength",true)
                        },function() return select(2,priorities()) end)
                    end
                    local transit=t:addRow("jfd_transit",{})
                    transit[2]:createText("Transit")
                    chooser(transit[3]:setColSpan(11),entry,{
                        choice("StopTransit","Resume on arrival",true),
                        choice("ResumeTransit","Resume nearby",true)
                    },function()
                        return ("|"..(read("Transit") or "")):find("|"..entry.code..":"..entry.slot..":|",1,true) and "ResumeTransit" or "StopTransit"
                    end)
                    if entry.assignment=="follow" and role(entry)~="FieldRepair" then
                        chooser(extra(t,"Spacing"),entry,{
                            choice("AutoSpacing","Auto spacing",true),
                            choice("TightSpacing","Close formation",true),
                            choice("WideSpacing","Wide formation",true)
                        },function()
                            local data="|"..(read("Spacing") or "")
                            local _,at=data:find("|"..entry.code..":"..entry.slot..":",1,true)
                            return at and data:sub(at+1):match("^(%a+)|") or "AutoSpacing"
                        end)
                    end
                    if role(entry)=="Strike" then
                        local deck=t:addRow("jfd_deck",{})
                        deck[2]:createText("Standby")
                        chooser(deck[3]:setColSpan(11),entry,{
                            choice("Airborne","Already flying only",true),
                            choice("AlertDeck","Include docked on release",true)
                        },function()
                            return (read("Deck") or ""):find(entry.code..":"..entry.slot..":",1,true) and "AlertDeck" or "Airborne"
                        end)
                    end
                    if role(entry)=="CAP" or role(entry)=="Strike" then
                        local danger=t:addRow("jfd_exposure",{})
                        danger[2]:createText("Engagement",{mouseOverText="Aggressive wings fight through ship and station fire. Conservative wings avoid battery coverage. Safe only still applies."})
                        local exposureChoices={
                            choice("GuardWing","Conservative / avoid batteries",true),
                            choice("CommitWing",role(entry)=="Strike" and "Aggressive / independent runs" or "Default - Aggressive / defend fleet",true)
                        }
                        if role(entry)=="Strike" then
                            exposureChoices[#exposureChoices+1]=choice("TravelWing","Enter with travel drive",true)
                            exposureChoices[#exposureChoices+1]=choice("WaveWing","Aggressive / coordinated wave",true)
                        end
                        chooser(danger[3]:setColSpan(11),entry,exposureChoices,function()
                            if role(entry)=="Strike" and ("|"..(read("Exposure") or "")):find("|"..entry.code..":"..entry.slot..":Wave|",1,true) then return "WaveWing" end
                            if role(entry)=="Strike" and ("|"..(read("Exposure") or "")):find("|"..entry.code..":"..entry.slot..":Travel|",1,true) then return "TravelWing" end
                            local exposure="|"..(read("Exposure") or "")
                            if exposure:find("|"..entry.code..":"..entry.slot..":Guard|",1,true) then return "GuardWing" end
                            if role(entry)=="Strike" and not exposure:find("|"..entry.code..":"..entry.slot..":|",1,true) then return "WaveWing" end
                            return "CommitWing"
                        end)
                    end
                    if role(entry)=="CAP" then
                        local runs=t:addRow("jfd_capital",{})
                        runs[2]:createText("Capital strikes")
                        chooser(runs[3]:setColSpan(11),entry,{
                            choice("FightersOnly","Fighters only (no capital runs)",true),
                            choice("OpportunisticCAP","Opportunistic strikes (75%)",true),
                            choice("FullCAP","Full commitment (100%)",true)
                        },function()
                            local data="|"..(read("CAPCapital") or "")
                            local _,at=data:find("|"..entry.code..":"..entry.slot..":",1,true)
                            local v=at and data:sub(at+1):match("^(%a+)|")
                            return (v=="FightersOnly" or v=="FullCAP") and v or "OpportunisticCAP"
                        end)
                    end
                    if role(entry)=="Screen" then
                        local response=t:addRow("jfd_response",{})
                        response[2]:createText("Approach")
                        chooser(response[3]:setColSpan(11),entry,{
                            choice("CloseScreen","Close threats",true),
                            choice("EarlyScreen","Position early",true)
                        },function()
                            return ("|"..(read("Response") or "")):find("|"..entry.code..":"..entry.slot..":|",1,true) and "EarlyScreen" or "CloseScreen"
                        end)
                    end
                    if role(entry)=="Support" or role(entry)=="Reserve" then
                        local aid=t:addRow("jfd_aid",{})
                        aid[2]:createText("Support")
                        chooser(aid[3]:setColSpan(11),entry,{
                            choice("RearOnly","Hold rear position",true),
                            choice("CoverPeers","Cover nearby ships",true)
                        },function()
                            return ("|"..(read("Aid") or "")):find("|"..entry.code..":"..entry.slot..":|",1,true) and "CoverPeers" or "RearOnly"
                        end)
                    end
                end
            end
        end
    end
    replacementRows(t,object,groups)
    local row=t:addRow("jfd_reset",{})
    row[2]:createText("Registry")
    local enabled=read("Enabled")==1
    chooser(row[3]:setColSpan(11),first,{
        choice("None","Actions",true),
        choice("EditProfiles","Named profiles on / off",enabled),
        choice("Inline","Inline doctrine on / off",enabled),
        choice("FoldAll","Hide all group settings",enabled),
        choice("ExpandAll","Show all group settings",enabled),
        choice("Fleet","Restore fleet to vanilla",enabled),
        choice("Disable","Disable all and clear settings",enabled),choice("Enable","Enable editing",not enabled)
    },"None")
    local saved=enabled and (read("TemplateSize") or 0)>0
    chooser(extra(t,"Profiles"),first,{
        choice("None","Preview profile",true),
        choice("SiegeLocal","Imperial Siege",enabled),
        choice("CarrierLocal","Carrier Defense",enabled),
        choice("CustomLocal","My profile",saved),
        choice("ResetLocal","Reset local groups",enabled),
        choice("SiegeTree","Siege tree",enabled),
        choice("CarrierTree","Defense tree",enabled),
        choice("CustomTree","My plan tree",saved),
        choice("ResetTree","Reset tree",enabled),
        choice("SaveProfile",saved and "Replace my profile" or "Save my profile",enabled)
    },"None")
    local layout=layoutSession==read("Session") and layouts[first.code]
    if enabled and layout and layout.edit then
        local editor=t:addRow("jfd_profiles",{})
        editor[2]:setColSpan(3):createText("Save as")
        local box=editor[5]:setColSpan(9)
        local token=snapshot(first)
        box:createEditBox({description="Name and press Enter to preview saving",maxChars=32}):setText("")
        box.handlers.onEditBoxDeactivated=function(_,input,changed)
            local name=tostring(input or ""):match("^%s*(.-)%s*$")
            if changed~=false and name~="" then send(token,"NamedSave:"..name) end
        end
        local options={choice("None","Load named settings",true)}
        for name in (read("PlanNames") or ""):gmatch("([^|]+)|") do
            options[#options+1]=choice("NamedLocal:"..name,name.." - local",true)
            options[#options+1]=choice("NamedTree:"..name,name.." - tree",true)
        end
        if #options>1 then
            local savedRow=t:addRow("jfd_saved",{})
            savedRow[2]:setColSpan(3):createText("Preview")
            chooser(savedRow[5]:setColSpan(9),first,options,"None")
        end
    end
    local code,nonce,rev,style,count,body=(read("Preview") or ""):match("^([^:]+):(%d+):(%d+):(%a+):(%d+)|(.+)$")
    if not enabled or code~=first.code or tonumber(rev)~=read("Revision") then return end
    local label=style:find("^Siege") and "Imperial Siege Group" or style:find("^Carrier") and "Carrier Defense"
        or style:find("^Reset") and "Reset plans" or style=="SaveProfile" and "Save my profile" or "My profile"
    if style:find("^Named") then
        local name=read("PreviewName") or ""
        local replacing=("|"..(read("PlanNames") or "")):find("|"..name.."|",1,true)
        label=(style=="NamedSave" and (replacing and "Replace " or "Save ") or "Load ")..name
    end
    local title=t:addRow(false,{bgColor=Color["row_title_background"]})
    title[1]:setColSpan(13):createText(label..(style:find("Tree$") and " + descendants" or " | "..code).." | "..count.." groups",Helper.headerRowCenteredProperties)
    for parent,slot,size,nextPlan,mixed,old,release,deck in body:gmatch("([^:|]+):(%d+):(%d+):(%a+):([01]):(%a+):(%a+):(%a+)|") do
        local detail=t:addRow(false,{})
        detail[2]:createText(parent.." / "..ReadText(20401,tonumber(slot)))
        local action=plans[nextPlan] or ({Busy="Busy, skipped",Skip="No match",OptOut="Keep Vanilla",Reset="Vanilla"})[nextPlan]
        if nextPlan=="Line" or nextPlan=="Artillery" then
            for _,v in ipairs(batteries) do
                if deck==v[1] and deck~="RoleBattery" then action=action.." ("..v[2]..")" end
            end
        end
        if nextPlan=="Strike" then action=action.." ("..release..")" end
        if (nextPlan=="CAP" or nextPlan=="Strike") and deck=="AlertDeck" then action=action.." (deck alert)" end
        detail[3]:setColSpan(11):createText(size..(mixed=="1" and " mixed" or "").." | "..old.." > "..(action or "Skipped"))
    end
    local confirm=t:addRow("jfd_profile",{})
    confirm[2]:createText("Plans only")
    chooser(confirm[3]:setColSpan(11),first,{
        choice("None","Review changes",true),
        choice("ProfileApply",style=="NamedSave" and "Confirm save" or style=="SaveProfile" and (saved and "Replace saved profile" or "Save settings") or "Apply doctrines now",tonumber(count)>0),
        choice("ProfileCancel","Cancel preview",true)
    },"None",tonumber(nonce))
end
local function after(t,object,instance,...)
    local outer=building
    building={}
    local ok,err=pcall(append,t,object,instance)
    building=outer
    if not ok then logError(err) end
    return ...
end
-- Optional X4 8.00 adapter. Insert only after a complete native assignment
-- and launch pair. Never rewrite an existing row, handler or tree index.
local function inlineRows(render,mode,t,object,instance,groups,...)
    local old=rawget(t,"addRow")
    local add=t.addRow
    local first,second,slot=nil,nil,0
    local fields={}
    local function insertPair()
        if not second then return end
        local a,b=first,second
        first,second=nil,nil
        if not (a[3] and b[3] and a[3].handlers.onDropDownConfirmed and b[3].handlers.onClick) then
            slot=11
            return
        end
        repeat slot=slot+1 until slot>10 or groups[slot]
        local entry=groups[slot]
        if not entry then return end
        entry.instance=instance
        local opts={choice("Release","Release group",true),choice("Vanilla","Vanilla (skip profiles)",true)}
        for _,key in ipairs({"Screen","Heavy","Forward","Support","Reserve","FieldRepair","Line","Artillery","CAP","Strike"}) do
            if compatible(entry,key) then opts[#opts+1]=choice(key,plans[key],true) end
        end
        if #opts==2 then return end
        local r=add(t,"jfd_inline",{})
        r[2]:createText(ReadText(20401,slot).." / Doctrine")
        chooser(r[3]:setColSpan(11),entry,opts,function() return role(entry) end)
    end
    -- Share display reads only while building our own rows. Native callbacks
    -- and later dropdown events must always see current blackboard values.
    local function finish()
        if not second then return end
        local outer=building
        building=fields
        local ok,err=pcall(insertPair)
        building=outer
        if not ok then error(err,0) end
    end
    rawset(t,"addRow",function(self,kind,...)
        finish()
        local r=add(self,kind,...)
        if self==t and kind=="subordinate_config" then
            if first then second=r else first=r end
        elseif first then first=nil slot=11 end
        return r
    end)
    local function restore(ok,...)
        rawset(t,"addRow",old)
        if not ok then error((...),0) end
        finish()
        return ...
    end
    return restore(pcall(render,mode,t,object,instance,...))
end
menu.setupLoadoutInfoSubmenuRows=function(mode,t,object,instance,...)
    if layoutSession and layoutSession==read("Session") and type(t)=="table" and type(t.addRow)=="function"
            and read("Enabled")==1 and read("Schema")==1 then
        local _,_,code=GetComponentData(object,"isplayerowned","classid","idcode")
        local state=layouts[code]
        if state and state.inline then
            return after(t,object,instance,inlineRows(original,mode,t,object,instance,scan(object),...))
        end
    end
    return after(t,object,instance,original(mode,t,object,instance,...))
end
-- Optional X4 8.00 property list adapter. Only annotate text cells made by
-- this exact commander during native construction. No new rows or controls.
local section=menu.createSubordinateSection
if type(section)=="function" then
    local badges={Screen="Screen",Heavy="Heavy",Forward="Fwd",Support="Support",
        Reserve="Reserve",FieldRepair="Repair",Line="Line",Artillery="Arty",CAP="CAP",Strike="Strike"}
    local warned=false
    local function decorate(t,first,object)
        if read("Enabled")~=1 or read("Schema")~=1 then return end
        local view=read("View")
        if not view or view=="" then return end
        local owned,class,code=GetComponentData(object,"isplayerowned","classid","idcode")
        if not owned or not code or not Helper.isComponentClass(class,"ship") then return end
        local prefix="subordinates"..tostring(object)
        local active=read("Active") or ""
        for i=first,#t.rows do
            local row=t.rows[i]
            local data=row.rowdata
            if type(data)=="table" and data[2]==object and not data[4] and type(data[3])=="number"
                and data[1]==prefix..data[3] and row[2] and row[2].properties then
                local cell=row[2].properties
                local key=code..":"..data[3]..":"
                local start=view:find(key,1,true)
                local plan=start and view:match("^(%a+)|",start+#key)
                if badges[plan] and type(cell.text)=="string" then
                    local group=ffi.string(C.GetSubordinateGroupAssignment(ConvertStringTo64Bit(tostring(object)),data[3]))
                    local status=not compatible({assignment=group},plan) and "Suspended"
                        or active:find(key,1,true) and "Active" or "Standing by"
                    cell.text=cell.text.." ["..badges[plan].."]"
                    local tip=cell.mouseOverText
                    if not tip or type(tip)=="string" then
                        cell.mouseOverText=(tip and tip~="" and tip.."\n" or "")..code.." | "..plans[plan].." | "..status
                    end
                end
            end
        end
    end
    local function afterSection(t,first,object,...)
        local ok,err=pcall(decorate,t,first,object)
        if not ok and not warned then
            warned=true
            DebugError("[JFD] Group labels disabled: "..tostring(err))
        end
        return ...
    end
    menu.createSubordinateSection=function(instance,t,object,fleetunit,station,depth,location,count,sorter,owned,...)
        if warned or fleetunit or station or not owned or not t or type(t.rows)~="table" then
            return section(instance,t,object,fleetunit,station,depth,location,count,sorter,owned,...)
        end
        local first=#t.rows+1
        return afterSection(t,first,object,section(instance,t,object,fleetunit,station,depth,location,count,sorter,owned,...))
    end
end
-- Poll only visible loadouts. Native assignment changes are asynchronous,
-- and Reactive Docking can wrap the original dropdown callback.
local update=menu.onUpdate
if type(update)=="function" then
    local function refreshAssignments()
        if locked or menu.noupdate or not menu.infoMode then return end
        for side,w in pairs(watched) do
            if menu.infoMode[side]~="objectloadout" or tostring(menu.infoSubmenuObject)~=tostring(w.object) then
                watched[side]=nil
            elseif GetCurRealTime()>=w.nextCheck then
                w.nextCheck=GetCurRealTime()+0.35
                if w.rebuild~=read("RebuildSerial") or w.fleet~=read("FleetSerial") then
                    local redraw=side=="left" and menu.refreshInfoFrame or menu.refreshInfoFrame2
                    if redraw then watched[side]=nil redraw() end
                    return
                end
                local readRevision=read("Revision")
                local offerChanged=w.offers~=read("Offers") or w.marks~=read("Marks")
                for slot,entry in pairs(w.groups) do
                    if w.revision~=readRevision or (offerChanged and role(entry)=="Strike") or ffi.string(C.GetSubordinateGroupAssignment(w.object,slot))~=entry.assignment then
                        local redraw=side=="left" and menu.refreshInfoFrame or menu.refreshInfoFrame2
                        if redraw then
                            inspection=nil
                            watched[side]=nil
                            redraw()
                        end
                        return
                    end
                end
            end
        end
    end
    menu.onUpdate=function(...)
        if next(watched) then
            local ok,err=pcall(refreshAssignments)
            if not ok then watched={} logError(err) end
        end
        return update(...)
    end
end
menu.cleanup=function(...)
    watched={}
    unlock()
    inspection=nil
    notice=nil
    pending=nil
    releaseRetry=nil
    seen=setmetatable({}, {__mode="k"})
    return cleanup(...)
end
RegisterEvent("JFD_Ack",function(_,msg)
    local source,retry=pending,releaseRetry
    pending,releaseRetry=nil,nil
    -- An unrelated empty group can increment the registry revision while
    -- MD is processing Release. Retry once only for the exact same binding.
    local refused=tonumber(tostring(msg):match("^rejected:(%d+)$"))
    if retry and source and refused and refused==read("Revision") and refused>retry.token.revision
        and retry.token.session==read("Session") and read("Enabled")==1 and not read("Request") then
        local _,_,generation=settings(source)
        if generation==retry.generation and role(source)==retry.plan then
            -- Keep the original object, assignment and roster. send rescans all three.
            local ok,sent=pcall(send,snapshot(source),"Release",true)
            if ok and sent then return end
            if not ok then logError(sent) end
        end
    end
    inspection=nil
    local orderReport=tostring(msg)
    local plain,parts,preferences,rev=orderReport:match("^(orders|[^|]+|%d+|%d+|%d+|%d+|%d+)|(%d+)|(%d+):(%d+)$")
    if plain then orderReport=plain..":"..rev end
    local ship,index,total,ours,other,dock,version=orderReport:match("^orders|([^|]+)|(%d+)|(%d+)|(%d+)|(%d+)|(%d+):(%d+)$")
    if ship and tonumber(index)>=1 and tonumber(index)<=10 and tonumber(total)>0 and
        tonumber(ours)+tonumber(other)+tonumber(dock)<=tonumber(total) and
        (not plain or tonumber(parts)+tonumber(preferences)<=tonumber(ours)+tonumber(other)) then
        notice=nil
        local detail="Attack orders "..ours.." FD / "..other.." other | Dock "..dock
        if plain and parts~="0" then detail=detail.." | Hardpoint "..parts end
        if plain and preferences~="0" then detail=detail.." | AL preference "..preferences end
        inspection={code=ship,slot=tonumber(index),size=tonumber(total),revision=tonumber(version),
            text=ReadText(20401,tonumber(index)).." | "..detail}
        return
    end
    local report=tostring(msg)
    local base,deck,away,health,duty,revision=report:match("^(ready|[^|]+|%d+|%d+|%d+|%d+|[%w_]+|%a+)|(%d+)|(%d+)|(%d+)|(%d+):(%d+)$")
    if not base then base,deck,away,health,revision=report:match("^(ready|.-)|(%d+)|(%d+)|(%d+):(%d+)$") end
    if base then report=base..":"..revision end
    local d,a,h,on=tonumber(deck) or 0,tonumber(away) or 0,tonumber(health) or 0,tonumber(duty) or 0
    local parent,groupID,num,ready,busy,order,reason,stamp=report:match("^ready|([^|]+)|([1-9]%d*)|(%d+)|(%d+)|(%d+)|([%w_]+)|(%a+):(%d+)$")
    if parent and tonumber(groupID)<=10 and tonumber(num)>0 and tonumber(ready)+tonumber(busy)+d+a+h+on<=tonumber(num) then
        local unavailable=tonumber(num)-tonumber(ready)-tonumber(busy)
        local left=unavailable-d-a-h-on
        local detail=(on>0 and " | On duty "..on or "")..(d>0 and " | Dock hold "..d or "")..(a>0 and " | Away "..a or "")..(h>0 and " | Health "..h or "")
        if left>0 or detail=="" then detail=detail.." | Other "..left end
        notice=nil
        inspection={code=parent,slot=tonumber(groupID),size=tonumber(num),revision=tonumber(stamp),
            text=ReadText(20401,tonumber(groupID)).." | "..(reason=="Check" and "" or reason.." waiting | ")..order:sub(1,20).." | Eligible "..ready.." | Busy "..busy..detail}
        return
    end
    local limits=tostring(msg)
    local flags=limits:match("^limits|.+|!([SMR]+):%d+$") or ""
    limits=limits:gsub("|![SMR]+:",":")
    local pct=limits:match("^limits|.+|(%d+):%d+$")
    if pct=="60" or pct=="150" then limits=limits:gsub("|%d+:",":") else pct=nil end
    local cmd,g,n,space,hp,raised,version=limits:match("^limits|([^|]+)|(%d+)|(%d+)|([123])|([123])|(%d+):(%d+)$")
    if cmd and tonumber(g)>=1 and tonumber(g)<=10 then
        local radius=({"1.5","2.5","4"})[tonumber(space)]
        local shields=({"40/85","55/90","70/95"})[tonumber(hp)]
        local source=raised=="0" and "Local" or "Fleet restriction"
        notice=nil
        local reach=pct and " | Pursuit "..pct.."%" or ""
        if role({code=cmd,slot=g})=="Strike" then
            reach=" | Strike "..(pct=="60" and "10" or pct=="150" and "50" or "25").." km"
        end
        inspection={code=cmd,slot=tonumber(g),size=tonumber(n),revision=tonumber(version),
            text=ReadText(20401,tonumber(g)).." | "..source.." | +"..radius.." km | "..shields.."%"..reach
                ..(flags:find("S") and " | No siege" or "")..(flags:find("M") and " | Manual strikes only" or "")
                ..(flags:find("R") and " | Conservative" or "")}
        return
    end
    local owner,group,size,leader,job,top,rev=tostring(msg):match("^chain|([^|]+)|(%d+)|(%d+)|([^|]+)|([%w_]+)|([%w_]+):(%d+)$")
    if owner and tonumber(group)>=1 and tonumber(group)<=10 then
        local label=ReadText(20401,tonumber(group)).." | "..owner.." "..job:sub(1,14)
        if owner~=leader then label=label.." | Lead "..leader.." "..top:sub(1,14) end
        if owner~=leader and top=="Attack" then label=label.." | Fire risk" end
        notice=nil
        inspection={code=owner,slot=tonumber(group),size=tonumber(size),revision=tonumber(rev),text=label}
        return
    end
    local code,slot,fighter,total,capital,count,only,revision=tostring(msg):match("^mounts|([^|]+)|(%d+)|(%d+)|(%d+)|(%d+)|(%d+)|(%d+):(%d+)$")
    if code then
        notice=nil
        local summary=total.." turrets | Fighters "..fighter.." | Capital bias "..capital
        if total=="0" then summary="No operational turrets"
        elseif only~="0" then summary=summary.." | All fighters on "..only.."/"..count end
        inspection={code=code,slot=tonumber(slot),size=tonumber(count),revision=tonumber(revision),
            text=ReadText(20401,tonumber(slot)).." | "..summary}
        return
    end
    local accepted=tostring(msg):find("^accepted")
    noticeCode=source and source.code
    notice=tostring(msg):find("^watching:") and "Logging this group for 2 min"
        or tostring(msg):find("^unwatched:") and "Group logging stopped"
        or accepted and "Saved" or tostring(msg):find("^preview:") and "Review profile below"
        or tostring(msg):find("^cancelled:") and "Preview closed" or "Changed or blocked. Review again"
    -- Redraw only the originating loadout after MD publishes the new revision.
    if source and not locked and not menu.noupdate and menu.infoMode and
        menu.infoMode[source.instance]=="objectloadout" and tostring(menu.infoSubmenuObject)==tostring(source.object) then
        local refresh=source.instance=="left" and menu.refreshInfoFrame or menu.refreshInfoFrame2
        if type(refresh)=="function" and pcall(refresh) then return end
    end
    if accepted then notice="Saved - reopen for details" end
end)
menu.jfdGroups=true
