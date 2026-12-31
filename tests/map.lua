-- Runs the shipping wrapper in LuaJIT. Engine and native menu are simulated.
local file="fleet_doctrine/ui/groups.lua"
local a,b="9007199254740992","9007199254740993"
local P={ [a]={true,"ship","AAA-001"}, [b]={true,"ship","BBB-002"} }
local wings={[a]={b},[b]={}}
P[b].slot=1
for i=1,300 do
    local id="fighter"..i
    P[id]={true,"ship","TIE-"..i,slot=1}
    table.insert(wings[b],id)
end
P.extra={true,"ship","EXA-123",slot=7}
table.insert(wings[a],"extra")
local db={["$JFD_Schema"]=1,["$JFD_Session"]=365,["$JFD_Revision"]=0,["$JFD_Enabled"]=1,
          ["$JFD_View"]="AAA-001:1:Vanilla|BBB-002:1:Screen|"}
local calls,events,writes,closes=0,0,0,0
local native={noupdate=false}
local function original(mode,t,id,instance,tail)
    assert(mode=="ship" and instance==2 and tail==123)
    calls=calls+1
    if JFD_INLINE then
        for g=1,(JFD_PANEL_BENCH and 10 or 1) do
            t:addRow("subordinate_config")[3].handlers.onDropDownConfirmed=function() end
            t:addRow("subordinate_config")[3].handlers.onClick=function() end
        end
        if t.fail then error("fixture") end
        t:addRow("ammo")
    end
    t.docking=t.docking+1
    return "first",nil,3
end
native.setupLoadoutInfoSubmenuRows=original
native.cleanup=function() closes=closes+1 end
Helper={getMenu=function() return native end,isComponentClass=function(v,w) return v==w end}
Color={}
local mode="follow"
local clock=1
function GetCurRealTime() return clock end
native.onUpdate=function() return "updated" end
package.loaded.ffi={cdef=function()end,string=tostring,C={GetPlayerID=function()return 123 end,
    GetSubordinateGroupAssignment=function(id,g) return g==7 and "attack" or mode end}}
function GetComponentData(id,field)
    local o=P[id]
    if field=="subordinategroup" then return o.slot,o[3],o[1],o.class or "ship_s",o[4] end
    return unpack(o)
end
function GetSubordinates(id) return wings[id] end
ConvertStringTo64Bit=tostring
ConvertStringToLuaID=tostring
function ReadText(_,g)return "Group"..g end
function GetNPCBlackboard(_,k)return db[k] end
function SetNPCBlackboard(_,k,v) writes=writes+1 db[k]=v end
function RegisterEvent(_,cb) ack=cb end
function DebugError(s) assert(s:find("installed"),s) end
function AddUITriggeredEvent(screen,control,id)
    assert(screen=="JFD_Groups" and control=="Apply" and id==b)
    local q=db["$JFD_Request"]
    assert(q[1]==365 and q[2]==0 and q[3]==1 and q[5]=="BBB-002" and q[7]==(mode=="follow" and 1 or 0))
    if q[4]:match("^Named") then
        assert(#q==8 and q[8]=="Blue Wing" and q[4]==(events==0 and "NamedSave" or "NamedTree"))
    elseif q[4]:match("Focus$") or q[4]:match("Risk$") then
        assert(#q==7 and mode=="attack")
    elseif q[4]:match("Spacing$") then
        assert(#q==7 and mode=="follow")
    elseif q[4]:match("Battery$") or q[4]=="Broadside" then
        assert(#q==7 and (mode=="attack" or mode=="bombardment"))
    elseif q[4]=="ShortRange" or q[4]=="StandardRange" or q[4]=="LongRange" or q[4]=="LocalLimits" or q[4]=="WingLimits" or q[4]=="DefaultLimits" then
        assert(#q==7)
    elseif q[4]=="FightersOnly" or q[4]=="OpportunisticCAP" or q[4]=="FullCAP" then
        assert(#q==7 and (mode=="interception" or mode=="defence"))
    elseif q[4]=="WithdrawCAP" or q[4]=="GuardPrize" or q[4]=="Airborne" or q[4]=="AlertDeck" or q[4]=="SpreadCAP" or q[4]=="DirectCAP" or q[4]=="MissileCAP" or q[4]=="StrengthCAP" then
        assert(#q==7 and (mode=="interception" or (mode=="bombardment" and (q[4]=="AlertDeck" or q[4]=="Airborne"))))
    elseif q[4]=="YieldHull" or q[4]=="RegroupHull" then
        assert(#q==7)
    elseif q[4]=="Mark" then
        assert(#q==9 and q[8]=="XYZ-222" and q[9]=="Wait")
    elseif q[4]=="Leader" or q[4]=="Designate" or q[4]=="Unmark" then
        assert(#q==7)
    elseif q[4]=="EarlyScreen" or q[4]=="CloseScreen" or q[4]=="CoverPeers" or q[4]=="RearOnly" then
        assert(mode=="follow" and #q==7)
    elseif q[4]=="ResumeTransit" or q[4]=="StopTransit" then
        assert(#q==7)
    elseif q[4]=="TravelWing" then
        assert(mode=="bombardment" and #q==7)
    elseif q[4]=="CommitWing" or q[4]=="GuardWing" then
        assert(#q==7 and (mode=="interception" or mode=="bombardment"))
    elseif q[4]=="Authorize" then
        assert(q[8]=="XYZ-222" and q[9]==4 and #q==9)
    elseif q[4]=="Manual" or q[4]=="Auto" or q[4]=="FleetAttack" or q[4]=="Autonomous" or q[4]=="Commander" or q[4]=="SupplyFleet" or q[4]=="Stay" or q[4]=="Once" or q[4]=="Repeat" then
        assert(#q==7 and mode=="bombardment")
    else
        assert(#q==7 and (events==0 and q[4]=="Vanilla" or q[4]==db["$JFD_View"]:match("BBB%-002:1:(%a+)|")))
    end
    events=events+1
    db["$JFD_Request"]=nil
    db["$JFD_Revision"]=1
    ack(nil,"accepted:1")
end
-- Keep historic behavioural assertions indexed by logical setting while
-- also retaining every physical row for the layout tests.
local function tableMock()
    local t={docking=0,physical={}}
    function t:addRow(kind)
        local row={kind=kind}
        for i=1,13 do
            row[i]={handlers={},setColSpan=function(c,n)c.span=n return c end,
                createEditBox=function(c)return c end,createButton=function(c)return c end,setText=function(c,txt)c.label=txt end,
                createDropDown=function(c,opts,props)c.opts=opts c.start=props.startOption c.popup=props.optionWidth c.height=props.optionHeight end,
                createText=function(c,txt,props)c.text=txt c.props=props or {} end}
        end
        table.insert(self.physical,row)
        if kind=="jfd_detail" then
            local prev=self[#self]
            if prev.kind=="jfd_group" then
                prev[10]=prev[9]
                prev[3]=row[3]
            else
                local index=prev.kind=="jfd_settings" and 10 or (prev.kind=="jfd_rearm" or prev.kind=="jfd_sortie") and 9 or 8
                prev[index]=row[3]
            end
        else table.insert(self,row) end
        return row
    end
    return t
end
local function render(id,t)
    t=t or tableMock()
    local x,y,z=native.setupLoadoutInfoSubmenuRows("ship",t,id,2,123)
    assert(x=="first" and y==nil and z==3)
    return t
end
if JFD_FORMATIONS then
    local interact={componentSlot={component=b}}
    Helper.getMenu=function(name) return name=="InteractMenu" and interact or native end
    native.infoSubmenuObject=b
    db["$JFD_Active"]="BBB-002:1:"
    native.dropdownBehaviourFormation=function(_,id)
        return "original",nil,id
    end
    interact.buttonFormationShape=function(id) return id end
    native.createOrderQueue=function(frame)
        local props={active=true,startOption="triangle",options={
            {id="vshape",active=true},{id="vulcan",active=true},{id="eagle",active=false}}}
        frame.content[1]={rows={{rowdata={"formation"},[5]={properties=props}}}}
        return props
    end
    dofile(file)
    local function shown() return native.createOrderQueue({content={}}).startOption end
    assert(shown()=="triangle")
    local result,empty,v=native.dropdownBehaviourFormation(nil,"vshape")
    assert(result=="original" and not empty and v=="vshape" and shown()=="vshape")
    native.dropdownBehaviourFormation(nil,nil)
    assert(shown()=="vshape")
    local fields={}
    for _,row in ipairs(render(b).physical) do
        if row.kind=="jfd_position" then fields[#fields+1]=row[5] end
    end
    assert(#fields==4)
    for k,id in ipairs({"2500","150","1000","target"}) do
        fields[k].handlers.onDropDownConfirmed(nil,id)
    end
    assert(interact.buttonFormationShape("vulcan")=="vulcan" and shown()=="vulcan")
    assert(table.concat(db["$JFD_Formations"],",")=="BBB-002,vulcan,2500,150,1000,target")
    native.infoSubmenuObject=a
    fields[1].handlers.onDropDownConfirmed(nil,"75")
    assert(shown()=="triangle" and db["$JFD_Formations"][3]==2500)
    native.infoSubmenuObject=b
    db["$JFD_Formations"][2]="eagle"
    assert(shown()=="triangle")
    db["$JFD_Enabled"]=0
    native.dropdownBehaviourFormation(nil,"vshape")
    assert(shown()=="triangle" and db["$JFD_Formations"][2]=="eagle")
    print("PASS native map and context selectors, loadout controls, disabled options and stale panels")
    return
end
if JFD_TEMPLATES then
    dofile(file)
    wings[b]={}
    native.refreshInfoFrame2=function() end
    db["$JFD_FleetSerial"]=9
    db["$JFD_FleetOptions"]="1:2:Balanced:Build:Saved:Saved"
    db["$JFD_FleetNames"]="1:3:Example|2:1:Wing|"
    db["$JFD_FleetParts"]="1:0:0:1:5:4:1:Flagship:Native:Off:Cruiser|2:1:2:4:1:2:0:Intercept:CAP:Prefer:Fighter|"
    db["$JFD_FleetReport"]="BBB-002:5:1:1:3:60000:0|1:0:Flagship:Cruiser|2:1:Build:Fighter|"
    db["$JFD_YardOwners"]="dynamic:Local Supplier|"
    local request
    function AddUITriggeredEvent(screen,control,id)
        assert(screen=="JFD_Templates" and control=="Set" and id==b)
        request=db["$JFD_FleetRequest"]
        assert(request[1]==365 and request[2]==9 and request[3]=="BBB-002")
        db["$JFD_FleetRequest"]=nil
    end
    local function control(title)
        for _,r in ipairs(render(b)) do
            if r[2].text==title then return r[5] end
        end
    end
    local function selectItem(title,id,op,arg)
        local cell=assert(control(title),title)
        local valid=false
        for _,v in ipairs(cell.opts) do if v.id==id then valid=true end end
        assert(valid and cell.span==9 and cell.height==0 and cell.popup==0,title)
        cell.handlers.onDropDownActivated()
        cell.handlers.onDropDownConfirmed(nil,id)
        assert(not native.noupdate)
        if op then assert(request[4]==op and request[5]==arg,title) end
    end
    local function button(text)
        for _,row in ipairs(render(b).physical) do
            for _,cell in ipairs(row) do
                if cell.label==text then return cell.handlers.onClick end
            end
        end
    end
    local function click(text) assert(button(text),text)() end
    db["$JFD_FleetNames"]=""
    click("Reconcile fleet")
    assert(not button("Preview missing ships"))
    click("Create from this ship")
    click("Save template")
    assert(not request)
    control("Name").handlers.onEditBoxDeactivated(nil,"Test|fleet",true)
    assert(not request)
    click("Save template")
    assert(request[4]=="Save" and request[5]=="Test fleet")
    db["$JFD_FleetNames"]="1:3:Example|2:1:Wing|"
    click("Edit template")
    selectItem("Template","2","Pick",2)
    selectItem("Branch","1","Node",1)
    selectItem("Copy wings","2","Graft",2)
    selectItem("Add child","4","Add",4)
    selectItem("Custom","1","Priority",1)
    control("Copies").handlers.onEditBoxDeactivated(nil,"12",true)
    assert(request[4]=="Qty" and request[5]==12)
    selectItem("Revise","Swap","Swap",0)
    click("Reconcile fleet")
    click("Build settings")
    selectItem("Source","Reuse","Option","Reuse")
    selectItem("Priority","Economy","Option","Economy")
    selectItem("Losses","All","Option","All")
    selectItem("Yards","Yard_dynamic","Yard","Yard_dynamic")
    click("Preview missing ships")
    assert(request[4]=="Preview")
    local summary=false
    for _,r in ipairs(render(b).physical) do
        if r[2].text=="Build 1 x Fighter" then summary=true end
    end
    assert(summary)
    click("Show ship list")
    click("Confirm reconciliation")
    assert(request[4]=="Start")
    local old=button("Confirm reconciliation")
    request=nil
    db["$JFD_FleetSerial"]=10
    old()
    assert(not request)
    db["$JFD_FleetSerial"]=9
    db["$JFD_FleetReport"]="AAA-001:5:1:1:3:60000:0|"
    assert(not button("Confirm reconciliation"))
    db["$JFD_FleetReport"]="BBB-002:5:1:1:3:60000:1|"
    assert(not button("Confirm reconciliation"))
    db["$JFD_FleetLinks"]="BBB-002:1:2:Active:2:5:1000:2:60000:Building|"
    assert(not button("Preview missing ships"))
    click("Manage project")
    selectItem("Project","Pause","Pause",0)
    selectItem("Project","Stop","Stop",0)
    print("PASS Fleet Templates bare flagship, editing, dynamic suppliers, preview, stale confirmation and project controls")
    return
end
if JFD_FIELD_REPAIR then
    dofile(file)
    mode="follow"
    db["$JFD_View"]="BBB-002:1:FieldRepair|"
    db["$JFD_Active"]="BBB-002:1:BBB-002:1:"
    db["$JFD_Missions"]="BBB-002:1:|"
    local found,range=false,false
    local display=render(b)
    for _,row in ipairs(display.physical) do
        if row.kind=="jfd_group" then assert(row[9].text()=="2/300 assigned | 1 dispatched") end
        if row[2].text=="Doctrine" then
            for _,v in ipairs(row[3].opts) do
                if v.id=="FieldRepair" then found=v.text=="Field Repair" and row[3].start()=="FieldRepair" end
            end
        elseif row[2].text=="Range" then range=row[3].opts[2].text=="Default - Service 25 km" end
        assert(row[2].text~="Spacing")
    end
    assert(found and range)
    for _,a in ipairs({"supplyfleet","attack","interception","trade"}) do
        mode=a
        db["$JFD_View"]=""
        for _,row in ipairs(render(b).physical) do
            if row[2].text=="Doctrine" then
                for _,v in ipairs(row[3].opts) do assert(v.id~="FieldRepair") end
            end
        end
    end
    print("PASS Field Repair, Follow-only selector and service radius")
    return
end
if JFD_REBUILD then
    dofile(file)
    local sent=0
    function GetComponentData(id,field,second)
        local o=P[id]
        if field=="subordinategroup" then return o.slot,o[3],o[1] end
        if second=="idcode" then return o[1],o[3],o.native end
        return o[1],o[2],o[3],o.native
    end
    function AddUITriggeredEvent(screen,control,id)
        assert(screen=="JFD_Replacements" and control=="Set" and id==b)
        local q=db["$JFD_RebuildRequest"]
        assert(q[1]==365 and q[2]==9 and q[3]=="BBB-002" and q[4]==5 and q[5]=="Yard_example_42")
        db["$JFD_RebuildRequest"]=nil
        sent=sent+1
    end
    db["$JFD_YardOwners"]="example_42:Example Alliance|test_3:Another Ally|example_42:Example Alliance|"
    db["$JFD_RebuildSerial"]=9
    db["$JFD_RebuildView"]="BBB-002:5:Own:1:Cooling down|"
    db["$JFD_View"]="BBB-002:5:Strike|"
    for _,id in ipairs(wings[b]) do P[id].slot=5 end
    mode="bombardment"
    local shown=render(b)
    local group,role,policy
    for i,row in ipairs(shown.physical) do
        if row.kind=="jfd_group" then group=row role=shown.physical[i+1] end
        if row.kind=="jfd_rebuild" and row[2].text=="Group5" then policy=row[3] end
        for _,cell in ipairs(row) do
            if cell.opts then assert(cell.span>=9 and cell.height==0 and cell.popup==0) end
        end
    end
    assert(group[2].span==7 and role[2].text=="Doctrine" and role[3].start()=="Strike")
    assert(policy.start=="Own")
    assert(policy.opts[2].id=="Inherit" and #policy.opts==7 and policy.opts[6].id=="Yard_test_3" and policy.opts[7].text=="Prefer Example Alliance")
    db["$JFD_RebuildView"]="BBB-002:5:Yard_example_42:1:Cooling down|"
    local function yardControl()
        for _,r in ipairs(render(b).physical) do
            if r.kind=="jfd_rebuild" and r[2].text=="Group5" then return r[3] end
        end
    end
    assert(yardControl().start=="Yard_example_42")
    db["$JFD_RebuildView"]="BBB-002:5:Inherit:0:Fleet AAA-001 / Prefer / Watching|"
    assert(yardControl().start=="Inherit")
    db["$JFD_RebuildView"]="BBB-002:5:Off:0:Excluded from fleet default|"
    assert(yardControl().start=="Off")
    db["$JFD_RebuildView"]="BBB-002:5:Yard_example_42:1:Cooling down|"
    db["$JFD_YardOwners"]=""
    assert(#yardControl().opts==6 and not yardControl().opts[6].active)
    db["$JFD_YardOwners"]="example_42:Example Alliance|"
    db["$JFD_RebuildView"]="BBB-002:5:Paused:1:Select preference|"
    assert(yardControl().start=="Paused")
    db["$JFD_RebuildView"]="BBB-002:5:Own:1:Cooling down|"
    GetCommander=function() return a end
    for _,r in ipairs(render(b).physical) do
        assert(r.kind~="jfd_rebuild" or r[2].text~="Commander + fleet")
    end
    GetCommander=nil
    policy.handlers.onDropDownConfirmed(nil,"Yard_example_42")
    assert(sent==1)
    P[b].native=true
    policy.handlers.onDropDownConfirmed(nil,"Yard_example_42")
    assert(sent==1)
    P[b].native=false
    P[wings[b][1]].slot=3
    policy.handlers.onDropDownConfirmed(nil,"Yard_example_42")
    assert(sent==1)
    mode="supplyfleet"
    local supply=render(b)
    assert(supply[2][3].opts[2].text:find("Supply Fleet"))
    wings[b]={}
    local empty=render(b)
    assert(empty[#empty-1][2].text=="Group5")
    print("PASS Epsilon layout, native Supply Fleet, empty groups and replacement request guards")
    return
end
if JFD_PANEL_BENCH then
    -- Compare the same native row mock with the wrapper off, detailed and inline.
    -- No render frames, game-process crossings or actual engine calls are timed.
    JFD_INLINE=true
    native.infoMode={[2]="objectloadout"}
    native.infoSubmenuObject=b
    native.refreshInfoFrame2=function() end
    local all=wings[b]
    local function sizeWing(n)
        wings[b]={}
        local view=""
        for i=1,n do
            local slot=(i-1)%10+1
            P[all[i]].slot=slot
            wings[b][i]=all[i]
            if i<=10 then
                view=view.."BBB-002:"..slot..":"..(slot==7 and "Line" or slot%2==0 and "Reserve" or "Screen").."|"
            end
        end
        db["$JFD_View"]=view
    end
    local getter=GetNPCBlackboard
    local reads=0
    GetNPCBlackboard=function(...) reads=reads+1 return getter(...) end
    local function bench(name,n)
        sizeWing(n)
        reads=0
        local t=render(b)
        local cost=reads
        local inline=name=="inline"
        assert(t.docking==1 and cost<=32)
        for g=1,10 do
            local i=(g-1)*(inline and 3 or 2)+1
            assert(t[i][3].handlers.onDropDownConfirmed and t[i+1][3].handlers.onClick)
            if inline then
                assert(t[i+2].kind=="jfd_inline" and t[i+2][2].text=="Group"..g.." / Doctrine")
                assert(t[i+2][3].start()==(g==7 and "Line" or g%2==0 and "Reserve" or "Screen"))
            end
        end
        assert(t[inline and 31 or 21].kind=="ammo" and writes==0)
        local samples={}
        for i=1,36 do
            local start=os.clock()
            for j=1,8 do render(b) end
            if i>5 then samples[#samples+1]=(os.clock()-start)*125 end
        end
        table.sort(samples)
        print(name,n,cost,samples[16],samples[30])
    end
    for _,n in ipairs({10,100,300}) do bench("native",n) end
    dofile(file)
    for _,n in ipairs({10,100,300}) do bench("detailed",n) end
    local t=render(b)
    t[#t][3].handlers.onDropDownConfirmed(nil,"Inline")
    for _,n in ipairs({10,100,300}) do bench("inline",n) end
    return
end
if JFD_INLINE then
    dofile(file)
    native.infoMode={[2]="objectloadout"}
    native.infoSubmenuObject=b
    native.refreshInfoFrame2=function() end
    local t=render(b)
    assert(t[3].kind=="ammo")
    assert(t[#t][3].popup==0)
    Helper.standardTextHeight=15
    local narrow=tableMock()
    local addRow=narrow.addRow
    function narrow:addRow(kind)
        local row=addRow(self,kind)
        for _,cell in ipairs(row) do
            cell.getColSpanWidth=function(c) return (c.span or 1)*14 end
        end
        return row
    end
    local shown=render(b,narrow)
    local actions=shown[#shown][3]
    assert(shown[#shown][8].popup==0)
    assert(actions.popup==0 and actions.opts[2].text:find("^Named profiles") and actions.opts[3].text:find("^Inline doctrine"))
    t[#t][3].handlers.onDropDownConfirmed(nil,"Inline")
    t=render(b)
    assert(t[3].kind=="jfd_inline" and t[3][3].start()=="Screen" and t[4].kind=="ammo")
    assert(t[1][3].handlers.onDropDownConfirmed and t[2][3].handlers.onClick)
    assert(render(a)[3].kind=="ammo" and writes==0)
    local bad=tableMock()
    bad.fail=true
    local add=bad.addRow
    assert(not pcall(render,b,bad) and bad.addRow==add)
    print("PASS inline controls opt in by commander, native handlers, error restoration")
    return
end
if JFD_EDITOR then
    dofile(file)
    native.infoMode={[2]="objectloadout"}
    native.infoSubmenuObject=b
    native.refreshInfoFrame2=function() end
    db["$JFD_PlanNames"]="Blue Wing|Red Wing|"
    db["$JFD_Tactics"]="Reduced|AAA-001:1:Line:88:0:0:0:0:0:0:0:0:0:0:0:0|BBB-002:1:Strike:10:3:0:6:0:1:1:0:0:0:0:2:1|"
    local p=render(b)
    p[1][1].text()
    local detail=p[1][1].props.mouseOverText()
    assert(detail:find("Reduced sampling",1,true) and detail:find("3 attacking",1,true) and detail:find("2 out of ammo",1,true) and not detail:find("88 on duty",1,true))
    local h=p[#p][3].handlers
    h.onDropDownActivated()
    h.onDropDownConfirmed(nil,"EditProfiles")
    p=render(b)
    local picker=p[#p][5]
    assert(#picker.opts==5 and picker.opts[3].id=="NamedTree:Blue Wing")
    local box=p[#p-1][5].handlers
    box.onEditBoxDeactivated(nil,"Bad|Name",true)
    assert(writes==0)
    box.onEditBoxDeactivated(nil," Blue Wing ",true)
    assert(events==1)
    db["$JFD_Revision"]=0
    picker.handlers.onDropDownActivated()
    picker.handlers.onDropDownConfirmed(nil,"NamedTree:Blue Wing")
    assert(events==2)
    print("PASS named profile input, delimiter rejection, tree dispatch and commander overview")
    return
end
if JFD_WING then
    dofile(file)
    mode="attack"
    db["$JFD_View"]="BBB-002:1:Line|"
    db["$JFD_Scope"]="BBB-002:1:WingLimits|"
    db["$JFD_WingRules"]="BBB-002:10:R|BBB-002:1:SM|"
    for _,row in ipairs(render(b)) do
        local c=row[3]
        if c and c.start and c.start()=="WingLimits" then
            assert(c.opts[4].id=="FreeSiege" and c.opts[5].id=="FreeStrike" and c.opts[6].id=="SafeOnly")
            print("PASS independent fleet restrictions isolated by group")
            return
        end
    end
    error("scope selector not found")
end
if JFD_ADAPTIVE then
    dofile(file)
    for _,pair in ipairs({{"Line","attack"},{"Artillery","bombardment"}}) do
        mode=pair[2]
        db["$JFD_View"]="BBB-002:1:"..pair[1].."|"
        db["$JFD_Focus"]=nil
        local risk=render(b)[7][8]
        assert(risk.start()=="BalancedRisk" and risk.opts[4].id=="AdaptiveRisk")
        db["$JFD_Focus"]="BBB-002:1:LeaderFocus:AdaptiveRisk|"
        assert(render(b)[7][8].start()=="AdaptiveRisk")
    end
    db["$JFD_Focus"]="BBB-002:1:BatteryFocus:AdaptiveRisk|"
    assert(render(b)[7][3].start()=="BatteryFocus")
    mode="bombardment"
    db["$JFD_View"]="BBB-002:1:Strike|"
    db["$JFD_Exposure"]="BBB-002:1:Wave|"
    local rows=render(b)
    assert(rows[#rows-1][3].start()=="WaveWing")
    print("PASS capital hardpoint focus and coordinated strike readback")
    print("PASS adaptive line and artillery controls, default and readback")
    return
end
if JFD_SCHEMA then
    dofile(file)
    local existing=render(b)
    db["$JFD_Schema"]=2
    assert(#render(b)==0)
    existing[2][3].handlers.onDropDownConfirmed(nil,"Release")
    assert(events==0 and writes==0 and db["$JFD_Schema"]==2)
    print("PASS newer registry hidden and stale control rejected without writes")
    return
end
if JFD_OPTOUT then
    dofile(file)
    db["$JFD_View"]="AAA-001:1:Vanilla|BBB-002:1:Vanilla|"
    db["$JFD_Preview"]="BBB-002:1234567:0:CarrierTree:1|BBB-002:1:300:OptOut:1:Vanilla:Manual:Airborne|AAA-001:7:1:Line:0:Vanilla:Manual:Airborne|"
    local panel=render(b)
    assert(panel[2][10].text()=="Native | Opted out")
    assert(panel[#panel-2][3].text:find("Keep Vanilla",1,true))
    assert(panel[#panel-1][3].text:find("Battle Line",1,true))
    db["$JFD_View"]="AAA-001:1:Vanilla|"
    assert(render(b)[2][10].text()=="Native")
    assert(render(a)[2][10].text()=="Native | Opted out" and writes==0)
    print("PASS explicit Vanilla preview, untreated group, nested commander and release")
    return
end
if JFD_STRENGTH then
    dofile(file)
    mode="interception"
    db["$JFD_View"]="BBB-002:1:CAP|"
    db["$JFD_CAPRule"]="BBB-002:10:StrengthCAP|"
    local rule=render(b)[4][3]
    assert(rule.start()=="SpreadCAP")
    rule.handlers.onDropDownActivated()
    rule.handlers.onDropDownConfirmed(nil,"StrengthCAP")
    db["$JFD_CAPRule"]="BBB-002:1:StrengthCAP|"
    assert(events==1 and render(b)[4][3].start()=="StrengthCAP")
    print("PASS fitted-strength CAP setting, dispatch and adjacent slot isolation")
    return
end
if JFD_LAYOUT then
    dofile(file)
    native.infoMode={[2]="objectloadout"}
    native.infoSubmenuObject=b
    local draws=0
    native.refreshInfoFrame2=function() draws=draws+1 end
    local function selectOption(cell,op)
        for _,option in ipairs(cell.opts) do
            if option.id==op then
                assert(option.active)
                cell.handlers.onDropDownActivated()
                cell.handlers.onDropDownConfirmed(nil,op)
                assert(not native.noupdate)
                return
            end
        end
        error(op)
    end
    local full=render(b)
    db["$JFD_Active"]="BBB-002:1:"
    db["$JFD_Safety"]="BBB-002:1:2:3|"
    db["$JFD_SafetyShips"]="BBB-002:10:BAD-111:BAD-222:-9000|BBB-002:1:AAA-123:BBB-456:-128.78|"
    local status=full[2][10]
    assert(status.text()=="Blocked (2) / Exposed (3)")
    local tip=status.props.mouseOverText()
    assert(tip:find("AAA-123",1,true) and tip:find("BBB-456",1,true) and tip:find("129 m",1,true) and not tip:find("BAD",1,true))
    db["$JFD_Safety"]="BBB-002:1:0:2|"
    db["$JFD_SafetyShips"]="BBB-002:1:null:OTH-123:-2|"
    assert(status.text()=="Exposed (2)" and not status.props.mouseOverText():find("AAA-123",1,true))
    db["$JFD_Safety"]=""
    db["$JFD_Active"]=""
    assert(status.text()=="Standing by" and not status.props.mouseOverText():find("OTH-123",1,true))
    print("PASS scoped screen pilots, rounded margin and clearance reset")
    selectOption(full[2][3],"Fold")
    local small=render(b)
    assert(#small==4 and #full>#small and small[3][2].text=="Settings")
    db["$JFD_Active"]="BBB-002:1:"
    assert(not small[3][2].handlers.onClick)
    small[3][3].handlers.onClick()
    assert(#render(b)==#full and draws==2)
    db["$JFD_View"]="AAA-001:1:Screen|AAA-001:7:Line|BBB-002:1:Strike|"
    native.infoSubmenuObject=a
    local both=render(a)
    selectOption(both[#both][3],"FoldAll")
    local pair=render(a)
    assert(#pair==6)
    selectOption(pair[2][3],"Expand")
    assert(#render(a)>6 and #render(a)<#both)
    selectOption(render(a)[#render(a)][3],"ExpandAll")
    assert(#render(a)==#both)
    native.infoSubmenuObject=b
    mode="bombardment"
    local strike=render(b)
    selectOption(strike[2][3],"Fold")
    local folded=render(b)
    assert(folded[3].kind=="jfd_launch" and folded[4][2].text=="Settings")
    db["$JFD_Revision"]=1
    folded[4][3].handlers.onClick()
    assert(#render(b)==#folded)
    db["$JFD_Session"]=366
    assert(#render(b)==#strike and writes==0 and events==0)
    print("PASS local group folding, nested scope, standing plans, strike controls, stale click, session reset and zero game writes")
    return
end
for _,order in ipairs({"before","after"}) do
    native.setupLoadoutInfoSubmenuRows=original
    native.createSubordinateSection=function(instance,t,id,fleet,station,depth,location,count,sorter,owned,ally)
        assert(count==5 and ally==false)
        local header={rowdata={"subordinates"..id.."1",id,1},[2]={properties={text="Alpha",mouseOverText="Native"}}}
        table.insert(t.rows,header)
        table.insert(t.rows,{rowdata={"subordinates"..a.."1",a,1},[2]={properties={text="Nested"}}})
        return 8,nil,"kept"
    end
    native.jfdGroups=nil
    local function dockmod()
        local prev=native.setupLoadoutInfoSubmenuRows
        native.setupLoadoutInfoSubmenuRows=function(m,t,...)
            t.other=(t.other or 0)+1
            return prev(m,t,...)
        end
    end
    if order=="before" then dockmod() end
    dofile(file) dofile(file)
    if order=="after" then dockmod() end
    do
        local t={rows={}}
        local n,h,last=native.createSubordinateSection(2,t,b,false,false,0,nil,5,nil,true,false)
        assert(n==8 and not h and last=="kept" and #t.rows==2)
        assert(t.rows[1][2].properties.text=="Alpha [Screen]" and t.rows[2][2].properties.text=="Nested")
        assert(t.rows[1][2].properties.mouseOverText=="Native\nBBB-002 | Screen | Standing by")
        native.createSubordinateSection(2,t,b,true,false,0,nil,5,nil,true,false)
        assert(t.rows[3][2].properties.text=="Alpha")
        native.createSubordinateSection(2,t,a,false,false,0,nil,5,nil,true,false)
        assert(t.rows[5][2].properties.text=="Alpha")
    end
    local A,B=render(a),render(b)
    assert(#A==4 and #B==8 and B[2][2].text:find("300"))
    assert(B[3][3].start()=="Standard" and B[3][10].start()=="Normal")
    db["$JFD_Settings"]="AAA-001:1:Standard:Normal:1|BBB-002:1:Wide:Early:2|"
    assert(B[3][3].start()=="Wide" and B[3][10].start()=="Early")
    db["$JFD_Settings"]=nil
    assert(A[2][3].start()=="Vanilla" and B[2][3].start()=="Screen")
    assert(A[3][3].opts[3].id=="Line" and B.docking==1 and B.other==1)
    assert(#render(b,B)==8 and writes==0)
    assert(B[4][3].start()=="YieldHull")
    db["$JFD_Hull"]="AAA-001:1:BBB-002:10:"
    assert(B[4][3].start()=="YieldHull")
    db["$JFD_Hull"]="BBB-002:1:"
    assert(B[4][3].start()=="RegroupHull")
    db["$JFD_Hull"]=nil
    local h=B[2][3].handlers
    local function option(panel,id)
        for _,opt in ipairs(panel[2][3].opts) do
            if opt.id==id then return opt end
        end
        error("Missing group option "..id)
    end
    assert(option(B,"Fold").active and not option(A,"Fold").active)
    assert(option(B,"Inspect").active and option(B,"Chain").active)
    assert(option(B,"Limits").active and not option(A,"Limits").active)
    assert(option(B,"Readiness").active and option(B,"WatchGroup").active)
    assert(not option(B,"StopWatch").active)
    db["$JFD_Sampling"]="BBB-002:1"
    local watched=render(b)[2][3].opts
    assert(watched[#watched].id=="StopWatch" and watched[#watched].active)
    db["$JFD_Sampling"]=nil
    ack(nil,"ready|BBB-002|1|300|0|1|Wait|Check|0|0|0|299:0")
    assert(B[1][1].text():find("Busy 1 | On duty 299",1,true))
    assert(B[1][1].props.mouseOverText():find("Busy 1\nOn duty 299",1,true))
    local label=B[2][10].text()
    assert(B[2][10].props.mouseOverText():find("BBB-002",1,true))
    assert(B[2][10].props.mouseOverText():find(label,1,true))
    assert(not A[1][1].props.mouseOverText():find("On duty 299",1,true))

    ack(nil,"ready|BBB-002|1|300|0|1|Wait|Check|0|0|0|300:0")
    assert(not B[1][1].text():find("On duty 300",1,true))
    ack(nil,"ready|BBB-002|1|300|271|20|MoveWait|Check|4|3|1:0")
    assert(B[1][1].text():find("Dock hold 4 | Away 3 | Health 1 | Other 1",1,true))
    ack(nil,"ready|BBB-002|1|300|271|20|MoveWait|Check|10|0|0:0")
    assert(not B[1][1].text():find("Dock hold",1,true))
    ack(nil,"ready|BBB-002|1|300|271|20|MoveWait|Check:0")
    assert(B[1][1].text():find("MoveWait | Eligible 271 | Busy 20 | Other 9",1,true))
    assert(not A[1][1].text():find("Other 9",1,true))
    ack(nil,"ready|BBB-002|1|300|0|19|Repair|Commander:0")
    assert(B[1][1].text():find("Commander waiting | Repair | Eligible 0 | Busy 19 | Other 281",1,true))
    ack(nil,"ready|BBB-002|1|300|299|2|Repair|Check:0")
    assert(not B[1][1].text():find("Other -1",1,true))
    ack(nil,"ready|BBB-002|1|300|271|20|MoveWait|Check:9")
    assert(not B[1][1].text():find("Other 9",1,true))
    ack(nil,"limits|BBB-002|1|300|2|3|1:0")
    assert(B[1][1].text():find("Fleet restriction | +2.5 km | 70/95%",1,true))
    assert(not A[1][1].text():find("Fleet restriction",1,true))
    ack(nil,"limits|BBB-002|1|300|2|3|1|60:0")
    assert(B[1][1].text():find("Pursuit 60%",1,true))
    ack(nil,"limits|BBB-002|1|300|3|2|0:0")
    assert(B[1][1].text():find("Local | +4 km | 55/90%",1,true))
    ack(nil,"limits|BBB-002|1|300|2|3|1:1")
    assert(not B[1][1].text():find("Fleet restriction",1,true))
    ack(nil,"orders|BBB-002|1|300|120|40|37:0")
    assert(B[1][1].text():find("Attack orders 120 FD / 40 other | Dock 37",1,true))
    assert(not A[1][1].text():find("Attack orders",1,true))
    ack(nil,"orders|BBB-002|1|300|120|40|37|4|25:0")
    assert(B[1][1].text():find("Hardpoint 4 | AL preference 25",1,true))
    assert(not A[1][1].text():find("Hardpoint",1,true))
    ack(nil,"orders|BBB-002|1|300|120|40|37|0|15:0")
    assert(B[1][1].text():find("AL preference 15",1,true) and not B[1][1].text():find("Hardpoint",1,true))
    ack(nil,"orders|BBB-002|1|300|120|40|37|42|119:0")
    assert(not B[1][1].text():find("Hardpoint 42",1,true))
    ack(nil,"orders|BBB-002|1|300|120|40|37:1")
    assert(not B[1][1].text():find("Attack orders",1,true))
    ack(nil,"chain|BBB-002|1|300|AAA-001|Wait|Attack:0")
    assert(B[1][1].text():find("BBB-002 Wait | Lead AAA-001 Attack",1,true))
    assert(B[1][1].text():find("Fire risk",1,true))
    assert(not A[1][1].text():find("Lead",1,true))
    ack(nil,"chain|BBB-002|1|300|BBB-002|Follow|Follow:0")
    assert(B[1][1].text():find("BBB-002 Follow",1,true) and not B[1][1].text():find("Lead",1,true))
    ack(nil,"chain|BBB-002|1|300|AAA-001|Wait|Attack:4")
    assert(not B[1][1].text():find("Lead",1,true))
    ack(nil,"mounts|BBB-002|1|0|0|0|300|0:0")
    assert(B[1][1].text():find("No operational turrets",1,true))
    ack(nil,"mounts|BBB-002|1|0|50|50|300|0:0")
    assert(B[1][1].text():find("Capital bias 50",1,true) and not B[1][1].text():find("All fighters",1,true))
    ack(nil,"mounts|BBB-002|1|20|40|16|300|2:0")
    assert(B[1][1].text():find("40 turrets | Fighters 20 | Capital bias 16 | All fighters on 2/300",1,true))
    assert(not A[1][1].text():find("Capital bias",1,true))
    ack(nil,"mounts|BBB-002|1|20|40|16|2|2:0")
    assert(not B[1][1].text():find("Capital bias",1,true))
    P.fighter299.class="ship_m"
    assert(render(b)[2][10].text()=="Standing by")
    P.fighter299.class=nil
    db["$JFD_Enabled"]=0
    local off=render(b)
    assert(not off[2][3].opts[3].active and off[2][10].text()=="Disabled")
    db["$JFD_Enabled"]=1
    db["$JFD_Revision"]=5
    h.onDropDownActivated() h.onDropDownConfirmed(nil,"Vanilla") db["$JFD_Revision"]=0
    assert(B[1][1].text():find("Changed") and not A[1][1].text():find("Changed"))
    P.replacement={true,"ship","TIE-299",slot=1}
    wings[b][299]="replacement"
    h.onDropDownActivated() h.onDropDownConfirmed(nil,"Vanilla")
    wings[b][299]="fighter299"
    local removed=table.remove(wings[b])
    h.onDropDownActivated() h.onDropDownConfirmed(nil,"Vanilla")
    table.insert(wings[b],removed)
    assert(writes==0)
    h.onDropDownActivated() assert(native.noupdate)
    h.onDropDownRemoved() assert(not native.noupdate)
    h.onDropDownActivated() native.cleanup() assert(not native.noupdate)
    h.onDropDownActivated() mode="attack" h.onDropDownConfirmed(nil,"Screen") mode="follow"
    h.onDropDownActivated() db["$JFD_Session"]=999 h.onDropDownConfirmed(nil,"Vanilla") db["$JFD_Session"]=365
    h.onDropDownActivated() db["$JFD_Revision"]=2 h.onDropDownConfirmed(nil,"Vanilla") db["$JFD_Revision"]=0
    h.onDropDownActivated() P[b][1]=false h.onDropDownConfirmed(nil,"Vanilla")
    assert(#render(b)==0) P[b][1]=true
    assert(writes==0)
end
local h=render(b)[2][3].handlers
h.onDropDownActivated() h.onDropDownConfirmed(nil,"Vanilla")
assert(render(b)[1][1].text():find("Saved") and not render(a)[1][1].text():find("Saved"))
h.onDropDownConfirmed(nil,"Vanilla")
assert(writes==1 and events==1 and not native.noupdate)
db["$JFD_Revision"]=0
assert(render(b)[2][3].opts[4].active)

wings[b]={"fighter1","fighter2"}
P.fighter1.class="ship_m"
P.fighter2.class="ship_l"
local panel=render(b)
assert(panel[2][3].opts[4].active and panel[2][10].text()=="Standing by")
db["$JFD_Active"]="BBB-002:1:"
assert(panel[2][10].text()=="1/2 active")
db["$JFD_Active"]="BBB-002:1:BBB-002:1:"
assert(panel[2][10].text()=="Screening")
db["$JFD_Missions"]="BBB-002:10:|AAA-001:1:|BBB-002:1:|"
assert(panel[2][10].text()=="2/2 active | Mission 1")
db["$JFD_Missions"]=""
assert(panel[2][10].text()=="Screening")
print("PASS mission counts ignore other commanders and adjacent slots")
db["$JFD_Active"]=""
db["$JFD_Reserve"]="BBB-002:1:"
assert(panel[2][10].text()=="Reserve")
db["$JFD_Reserve"]=""
local activate=panel[2][3].handlers
wings[b][3]="fighter3"
assert(render(b)[2][3].opts[4].active)
activate.onDropDownActivated() activate.onDropDownConfirmed(nil,"Screen")
assert(writes==1)
wings[b][3]=nil
activate.onDropDownActivated() activate.onDropDownConfirmed(nil,"Screen")
assert(writes==2 and events==2)
print("PASS standing status and mixed classes and changed roster rejection")
print("PASS nested groups, exact IDs, sparse groups, 300 members, two hook orders, reload, stale edits, single dispatch")


for _,n in ipairs({3,10,300,1000}) do
    db["$JFD_Revision"]=0
    wings[b]={}
    for i=1,n do
        local id="unit"..i
        P[id]={true,"ship","ABC-"..i,slot=1}
        wings[b][i]=id
    end
    local map=render(b)
    db["$JFD_Active"]=string.rep("BBB-002:1:",n-1)
    assert(map[2][10].text()==(n-1).."/"..n.." active")
    local on=map[2][3].handlers
    local before=events
    on.onDropDownActivated() on.onDropDownConfirmed(nil,"Screen")
    assert(events==before+1)
end
print("PASS standing plan selection and partial status through 1000 members")
for _,v in ipairs({{"Screen","follow"},{"Heavy","follow"},{"Forward","follow"},{"Support","follow"},{"Reserve","follow"},{"CAP","interception"},{"Strike","bombardment"},{"Artillery","bombardment"},{"Artillery","attack"},{"Line","attack"},{"Line","defence"},{"CAP","defence"},{"Artillery","defence"}}) do
    mode=v[2]
    db["$JFD_Revision"]=0
    db["$JFD_View"]="BBB-002:1:"..v[1].."|"
    local map=render(b)
    assert(map[2][3].start()==v[1] and map[2][3].opts[4].active)
    local before=events
    local on=map[2][3].handlers
    on.onDropDownActivated() on.onDropDownConfirmed(nil,v[1])
    assert(events==before+1)
    mode="supplyfleet"
    local panel=render(b)
    assert(panel[2][10].text()=="Rear Echelon")
    local rear={}
    for _,r in ipairs(panel.physical) do
        if r.kind=="jfd_rear" then rear[#rear+1]=r[3] end
    end
    assert(#rear==6 and rear[1].start()=="RearAuto" and rear[3].start()=="Rear:combat:30")
    rear[3].handlers.onDropDownConfirmed(nil,"Rear:combat:40")
    assert(db["$JFD_Rearcombat"]==40)
    db["$JFD_Rearcombat"]=nil
    db["$JFD_RearView"]="BBB-002:1|"
    assert(render(b)[2][10].text()=="Native resupply")
    db["$JFD_RearView"]=nil
end
print("PASS all role and assignment combinations at 1000 members")
mode="bombardment"
db["$JFD_Revision"]=0
db["$JFD_View"]="BBB-002:1:Strike|"
db["$JFD_Launch"]="AAA-001:1:Manual|BBB-002:1:Auto|"
db["$JFD_Active"]="BBB-002:1:"
local function confirm(cell,op)
    cell.handlers.onDropDownActivated()
    cell.handlers.onDropDownConfirmed(nil,op)
end
do
    for _,op in ipairs({"FleetAttack","Autonomous"}) do
        local prev=events
        confirm(render(b)[3][3],op)
        assert(events==prev+1)
        db["$JFD_Revision"]=0
    end
    for _,item in ipairs({{"|60","10"},{"","25"},{"|150","50"}}) do
        local panel=render(b)
        ack(nil,"limits|BBB-002|1|1000|2|3|1"..item[1]..":0")
        assert(panel[1][1].text():find("Strike "..item[2].." km",1,true))
    end
    print("PASS Fleet target, Autonomous and effective strike radii")
end
local initial=render(b)[3][3]
assert(initial.start()=="Auto")
local before=events
confirm(initial,"Manual")
assert(events==before+1)
db["$JFD_Revision"]=0
db["$JFD_Launch"]="AAA-001:1:Auto|BBB-002:1:Manual|"
db["$JFD_Offers"]="BBB-002:1:XYZ-222:3:0|"
local fire=render(b)[3]
assert(fire[3].start()=="Manual" and fire[8].opts[2].text=="Send XYZ-222")
db["$JFD_Offers"]="BBB-002:1:XYZ-222:4:0|"
confirm(fire[8],"Authorize")
assert(events==before+1)
confirm(render(b)[3][8],"Authorize")
assert(events==before+2)
db["$JFD_Revision"]=0
db["$JFD_Offers"]="BBB-002:1:XYZ-222:4:2|"
local arrivals=render(b)[3][8]
assert(arrivals.opts[1].text=="Ships on hold" and arrivals.opts[2].text=="Send held XYZ-222")
db["$JFD_Offers"]="BBB-002:1:XYZ-222:4:1|"
local alreadySent=events
confirm(arrivals,"Authorize")
assert(events==alreadySent)
db["$JFD_Offers"]="BBB-002:1:XYZ-222:5:2|"
confirm(arrivals,"Authorize")
assert(events==alreadySent)
db["$JFD_Offers"]="BBB-002:1:XYZ-222:4:1|"
assert(render(b)[3][8].text()=="Sent XYZ-222")
confirm(render(b)[3][3],"Auto")
assert(events==before+3)
print("PASS group launch modes, target-specific release and stale command rejection")

native.infoMode={[2]="objectloadout"}
native.infoSubmenuObject=b
local draws=0
native.refreshInfoFrame2=function() draws=draws+1 end
db["$JFD_Revision"]=0
db["$JFD_Active"]=""
local button=render(b)[4][2]
assert(button.text=="Clearance" and not button.handlers.onClick)
local panel167=render(b)
assert(panel167[2][2].props.mouseOverText:find("Bombard  - ",1,true))
assert(panel167[2][3].height==0)
for _,o in ipairs(panel167[2][3].opts) do assert(o.id~="Engage" and o.id~="CAP") end
mode="interception"
assert(native.onUpdate()=="updated" and draws==1)
native.onUpdate()
assert(draws==1)
assert(render(b)[2][10].text()=="Suspended")
mode="bombardment"
db["$JFD_Active"]="BBB-002:1:"
db["$JFD_Revision"]=0
native.infoSubmenuObject=a
confirm(render(b)[3][3],"Auto")
assert(draws==1)
do
    native.infoSubmenuObject=b
    local priorMarks=db["$JFD_Marks"]
    render(b)
    clock=clock+1
    db["$JFD_Marks"]="BBB-002:1:XYZ-222:Wait|"
    native.onUpdate()
    assert(draws==2)
    db["$JFD_Marks"]=priorMarks
    native.infoSubmenuObject=a
end
print("PASS immediate assignment, automatic refresh, target changes and scoped redraw")

db["$JFD_Warnings"]="AAA-001:1:OTH-999:C|BBB-002:10:OTH-111:F|"
local rows=render(b)
assert(not rows[2][10].text():find("Check turrets",1,true))
db["$JFD_Warnings"]="BBB-002:1:ONE-001:F|BBB-002:1:TWO-002:F|"
assert(rows[2][10].text():find("Check turrets (2)",1,true))
assert(rows[1][1].text():find("ONE-001 turrets target fighters only",1,true))
db["$JFD_Warnings"]="BBB-002:1:TWO-002:C|"
assert(rows[1][1].text():find("TWO-002 turrets target capitals only",1,true))
db["$JFD_Warnings"]="BBB-002:1:THR-003:D|"
assert(rows[1][1].text():find("THR-003 all turrets on Defend",1,true))
db["$JFD_Warnings"]=""
assert(not rows[2][10].text():find("Check turrets",1,true))
local normal=rows[2][10].text()
db["$JFD_Safety"]="AAA-001:1:1:1|BBB-002:10:1:1|"
assert(rows[2][10].text()==normal)
db["$JFD_Safety"]="BBB-002:1:0:300|"
assert(rows[2][10].text()=="Exposed (300)")
db["$JFD_Safety"]="BBB-002:1:1:2|"
assert(rows[2][10].text()=="Blocked (1) / Exposed (2)")
assert(rows[2][10].props.mouseOverText():find("No safe screen (1)",1,true))
assert(rows[2][10].props.mouseOverText():find("Within weapon range (2)",1,true))
db["$JFD_Warnings"]="BBB-002:1:THR-003:D|"
assert(rows[2][10].text():find("Check turrets",1,true))
assert(rows[2][10].props.mouseOverText():find("Within weapon range (2)",1,true))
db["$JFD_Warnings"]=""
db["$JFD_Safety"]=""
assert(rows[2][10].text()==normal)
print("PASS group screen safety counts, turret priority and recovery")
print("PASS live turret warnings, group isolation, mode change and clearing")

for _,op in ipairs({"Commander","SupplyFleet","Stay"}) do
    db["$JFD_Revision"]=0
    local pick=render(b)[5][3]
    assert(pick.start()==(db["$JFD_Rearm"] and db["$JFD_Rearm"]:match("BBB%-002:1:(%a+)") or "Stay"))
    confirm(pick,op)
    db["$JFD_Rearm"]="AAA-001:1:Stay|BBB-002:1:"..op.."|"
end
print("PASS Strike rearm defaults and group policy selection")

db["$JFD_Empty"]="AAA-001:1:XAA-100|BBB-002:1:AAA-123|"
local emptyText=render(b)[5][9]
assert(emptyText.text()=="Rearm AAA-123")
db["$JFD_Empty"]=db["$JFD_Empty"].."BBB-002:1:BBB-123|"
assert(emptyText.text()=="2 need rearming")
db["$JFD_Empty"]=""
assert(emptyText.text()=="")
print("PASS per-group empty missile reports")

for _,op in ipairs({"Repeat","Once"}) do
    db["$JFD_Revision"]=0
    local pick=render(b)[6][3]
    assert(pick.start()==(op=="Repeat" and "Once" or "Repeat"))
    confirm(pick,op)
    db["$JFD_Sortie"]="AAA-001:1:Once|BBB-002:1:"..op.."|"
end
assert(render(b)[6][3].start()=="Once")
print("PASS manual sortie defaults and group isolation")

db["$JFD_Revision"]=0
db["$JFD_Launch"]="BBB-002:1:Manual|"
db["$JFD_Offers"]=""
assert(render(b)[7][3].start()=="Leader")
confirm(render(b)[7][3],"Designate")
db["$JFD_Revision"]=0
db["$JFD_Source"]="AAA-001:1:Leader|BBB-002:1:Designate|"
db["$JFD_Marks"]="AAA-001:1:AAA-003:Wait|BBB-002:2:AAA-004:Wait|BBB-002:1:XYZ-222:Wait|"
local pick48=render(b)[7][8]
assert(#pick48.opts==2 and pick48.opts[2].text=="Mark XYZ-222")
local n48=events
db["$JFD_Marks"]=""
confirm(pick48,pick48.opts[2].id)
assert(events==n48)
db["$JFD_Marks"]="BBB-002:1:XYZ-222:Wait|"
confirm(render(b)[7][8],pick48.opts[2].id)
assert(events==n48+1)
db["$JFD_Revision"]=0
db["$JFD_Offers"]="BBB-002:1:XYZ-222:4:0|"
confirm(render(b)[7][8],"Unmark")
assert(events==n48+2)
print("PASS commander target default, local designation, stale contact and clear")

do
    local total=0
    local function field(name,value)
        db["$JFD_"..name]="AAA-001:1:other|BBB-002:2:other|BBB-002:1:"..value.."|"
    end
    field("Marks","XYZ-222:Wait")
    for _,policy in ipairs({"Manual","Auto","FleetAttack","Autonomous"}) do
        for _,source in ipairs({"Leader","Designate"}) do
            for _,destination in ipairs({"Stay","Commander","SupplyFleet"}) do
                for _,sortie in ipairs({"Once","Repeat"}) do
                    field("Launch",policy)
                    field("Source",source)
                    field("Rearm",destination)
                    field("Sortie",sortie)
                    db["$JFD_Offers"]=""
                    local view=render(b)
                    assert(view[3][3].start()==policy and view[5][3].start()==destination)
                    assert(view[6][3].start()==sortie and view[7][3].start()==source)
                    assert((view[7][8].opts~=nil)==(policy=="Manual" and source=="Designate"))
                    assert(view[3][8].opts==nil)
                    field("Offers","XYZ-222:4:0")
                    view=render(b)
                    assert((view[3][8].opts~=nil)==(policy=="Manual"))
                    total=total+1
                end
            end
        end
    end
    assert(total==48)
    print("PASS 48 launch, target, resupply and repeat UI combinations")
end

for _,op in ipairs({"RegroupHull","YieldHull"}) do
    db["$JFD_Revision"]=0
    local hull=render(b)[8][3]
    assert(hull.start()==(op=="RegroupHull" and "YieldHull" or "RegroupHull"))
    confirm(hull,op)
    db["$JFD_Hull"]=op=="RegroupHull" and "BBB-002:1:" or ""
end
print("PASS hull recovery mode request and native default")

local display=render(b)[8][8]
for i,label in ipairs({"Hull","Shields","Regroup","Rejoin","Service"}) do
    local v={0,0,0,0,0}
    v[i]=300
    db["$JFD_Delays"]="AAA-001:1:9:9:9:9:9|BBB-002:10:9:9:9:9:9|BBB-002:1:"..table.concat(v,":").."|"
    assert(display.text()==label.." (300)")
end
db["$JFD_Delays"]="BBB-002:10:5:5:5:5:5:1|BBB-002:1:0:0:0:0:0:300|"
assert(display.text()=="Range hold (300)")
db["$JFD_Delays"]="BBB-002:1:0:1:0:0:2:7|"
assert(display.text()=="Delayed (10)")
db["$JFD_Delays"]="BBB-002:1:1:2:3:4:5|"
assert(display.text()=="Recovering (15)")
db["$JFD_Delays"]=""
assert(display.text()=="No holds")
print("PASS recovery display, mixed delays and clearing")

mode="interception"
db["$JFD_View"]="BBB-002:1:CAP|"
db["$JFD_CAPRule"]="AAA-001:1:DirectCAP|BBB-002:10:MissileCAP|"
local prior="SpreadCAP"
for _,op in ipairs({"DirectCAP","MissileCAP","StrengthCAP","SpreadCAP"}) do
    db["$JFD_Revision"]=0
    local rule=render(b)[4][3]
    assert(rule.start()==prior)
    confirm(rule,op)
    db["$JFD_CAPRule"]="BBB-002:1:"..op.."|"
    prior=op
end
assert(render(b)[4][3].start()=="SpreadCAP")
print("PASS local CAP settings, scoped dispatch and reset")
do
    db["$JFD_CAPCapital"]="BBB-002:10:FullCAP|AAA-001:1:FightersOnly|"
    local initial="OpportunisticCAP"
    for _,op in ipairs({"FullCAP","FightersOnly","OpportunisticCAP"}) do
        db["$JFD_Revision"]=0
        local rows=render(b)
        local runs=rows[#rows-1]
        assert(runs.kind=="jfd_capital" and runs[3].start()==initial)
        confirm(runs[3],op)
        db["$JFD_CAPCapital"]="BBB-002:1:"..op.."|"
        initial=op
    end
    print("PASS capital strikes, 75% default, group isolation and reset")
end

db["$JFD_Withdraw"]="AAA-001:1:|BBB-002:10:|"
for _,op in ipairs({"WithdrawCAP","GuardPrize"}) do
    db["$JFD_Revision"]=0
    local breach=render(b)[5][3]
    assert(breach.start()==(op=="WithdrawCAP" and "GuardPrize" or "WithdrawCAP"))
    confirm(breach,op)
    db["$JFD_Withdraw"]=op=="WithdrawCAP" and "BBB-002:1:|" or ""
end
assert(render(b)[5][3].start()=="GuardPrize")
print("PASS post-breach standoff default, group withdrawal and reset")

db["$JFD_Deck"]="AAA-001:1:BBB-002:10:"
for _,op in ipairs({"AlertDeck","Airborne"}) do
    db["$JFD_Revision"]=0
    local launch=render(b)[6][3]
    assert(launch.start()==(op=="AlertDeck" and "Airborne" or "AlertDeck"))
    confirm(launch,op)
    db["$JFD_Deck"]=op=="AlertDeck" and "BBB-002:1:" or ""
end
print("PASS opt-in deck alert and group isolation")

for _,pair in ipairs({{"interception","CAP",8},{"follow","Screen",5},{"attack","Line",5},{"bombardment","Strike",9}}) do
    mode=pair[1]
    db["$JFD_View"]="BBB-002:1:"..pair[2].."|"
    db["$JFD_Scope"]="AAA-001:1:LocalLimits|BBB-002:10:WingLimits|"
    db["$JFD_Range"]="BBB-002:10:LongRange|"
    for _,op in ipairs({"ShortRange","LongRange","StandardRange"}) do
        db["$JFD_Revision"]=0
        local range=render(b)[pair[3]][8]
        confirm(range,op)
        db["$JFD_Range"]="BBB-002:1:"..op.."|"
        assert(render(b)[pair[3]][8].start()==op)
    end
    local previous="DefaultLimits"
    for _,op in ipairs({"LocalLimits","WingLimits","DefaultLimits"}) do
        db["$JFD_Revision"]=0
        local scope=render(b)[pair[3]][3]
        assert(scope.start()==previous)
        confirm(scope,op)
        db["$JFD_Scope"]="BBB-002:1:"..op.."|"
        previous=op
    end
end
print("PASS limit scope for all four assignment families")

mode="follow"
for _,variant in ipairs({"Reserve","Support"}) do
    db["$JFD_View"]="BBB-002:1:"..variant.."|"
    db["$JFD_Aid"]="AAA-001:1:|BBB-002:10:|"
    for _,op in ipairs({"CoverPeers","RearOnly"}) do
        db["$JFD_Revision"]=0
        local aid=render(b)[7][3]
        assert(aid.start()==(op=="CoverPeers" and "RearOnly" or "CoverPeers"))
        confirm(aid,op)
        db["$JFD_Aid"]="BBB-002:1:|"
    end
end
print("PASS rear guard and local reinforcement options")

db["$JFD_View"]="BBB-002:1:Screen|"
db["$JFD_Response"]="AAA-001:1:|BBB-002:10:|"
for _,op in ipairs({"EarlyScreen","CloseScreen"}) do
    db["$JFD_Revision"]=0
    local response=render(b)[7][3]
    assert(response.start()==(op=="EarlyScreen" and "CloseScreen" or "EarlyScreen"))
    confirm(response,op)
    db["$JFD_Response"]="BBB-002:1:|"
end
print("PASS timing controls for Screen")

for _,pair in ipairs({{"interception","CAP"},{"bombardment","Strike"}}) do
    mode=pair[1]
    db["$JFD_View"]="BBB-002:1:"..pair[2].."|"
    db["$JFD_Exposure"]="AAA-001:1:|BBB-002:10:|"
    for _,op in ipairs({"CommitWing","GuardWing"}) do
        db["$JFD_Revision"]=0
        local rows=render(b)
        local danger=rows[#rows-(mode=="interception" and 2 or 1)][3]
        assert(danger.start()==(op=="CommitWing" and mode=="bombardment" and "WaveWing" or "CommitWing"))
        confirm(danger,op)
        db["$JFD_Exposure"]="BBB-002:1:|"
    end
end
mode="bombardment"
db["$JFD_Revision"]=0
do
    local bomber=render(b)
    assert(bomber[#bomber-2].kind=="jfd_deck")
    confirm(bomber[#bomber-2][3],"AlertDeck")
    db["$JFD_Revision"]=0
end
db["$JFD_Exposure"]="BBB-002:10:Travel|AAA-001:1:Travel|"
local travelRows=render(b)
assert(travelRows[#travelRows-1][3].start()=="WaveWing")
db["$JFD_Exposure"]="BBB-002:1:Guard|"
travelRows=render(b)
assert(travelRows[#travelRows-1][3].start()=="GuardWing")
confirm(travelRows[#travelRows-1][3],"TravelWing")
db["$JFD_Exposure"]="BBB-002:1:Travel|"
travelRows=render(b)
assert(travelRows[#travelRows-1][3].start()=="TravelWing")
print("PASS separate CAP and Strike capital exposure controls")

mode="follow"
db["$JFD_View"]="BBB-002:1:Screen|"
db["$JFD_Transit"]="AAA-001:1:|BBB-002:10:|"
for _,op in ipairs({"ResumeTransit","StopTransit"}) do
    db["$JFD_Revision"]=0
    local view=render(b)
    local transit=view[6][3]
    assert(view[6][2].text=="Transit" and transit.span==11 and view[5][3].span==11)
    assert(transit.start()==(op=="ResumeTransit" and "StopTransit" or "ResumeTransit"))
    confirm(transit,op)
    db["$JFD_Transit"]="BBB-002:1:|"
end
print("PASS post-transit default and scoped resume")
for _,op in ipairs({"TightSpacing","WideSpacing","AutoSpacing"}) do
    db["$JFD_Revision"]=0
    local options=render(b)[6][8]
    confirm(options,op)
    db["$JFD_Spacing"]="BBB-002:1:"..op.."|"
    assert(render(b)[6][8].start()==op)
end
print("PASS group formation spacing")

db["$JFD_Revision"]=0
for _,pair in ipairs({{"Line","attack"},{"Artillery","bombardment"}}) do
    mode=pair[2]
    db["$JFD_View"]="BBB-002:1:"..pair[1].."|"
    for _,op in ipairs({"MainBattery","MaxBattery","Broadside","SiegeBattery","PressBattery","RoleBattery"}) do
        db["$JFD_Revision"]=0
        local battery=render(b)[6][3]
        assert(#battery.opts==6)
        confirm(battery,op)
        db["$JFD_Battery"]="BBB-002:1:"..op.."|"
        assert(render(b)[6][3].start()==op)
    end
end
mode="attack"
db["$JFD_View"]="BBB-002:1:Line|"
for _,op in ipairs({"LocalFocus","LightFocus","CapitalFocus","BatteryFocus","DefendFocus","NativeFocus","LeaderFocus","BalancedRisk","CarefulRisk","AssertiveRisk","AdaptiveRisk"}) do
    db["$JFD_Revision"]=0
    local col=op:match("Risk$") and 8 or 3
    confirm(render(b)[7][col],op)
    db["$JFD_Focus"]="BBB-002:1:"..(col==8 and "LeaderFocus:"..op or op..":BalancedRisk").."|"
    assert(render(b)[7][col].start()==op)
end
print("PASS independent target and risk choices")
print("PASS six battery settings across Line and Artillery")
mode="follow"
db["$JFD_Revision"]=0
db["$JFD_Preview"]="BBB-002:1234567:0:CarrierTree:1|BBB-002:1:300:CAP:1:Screen:Manual:AlertDeck|AAA-001:7:1:Busy:0:Line:Manual:Airborne|"
local preview=render(b)
assert(preview[#preview].kind=="jfd_profile")
assert(preview[#preview-2][3].text:find("300 mixed",1,true))
assert(preview[#preview-2][3].text:find("deck alert",1,true))
assert(preview[#preview-1][3].text:find("Busy, skipped",1,true))
assert(render(a)[4].kind=="jfd_reset")
local applied=0
function AddUITriggeredEvent(screen,control,id)
    local req=db["$JFD_Request"]
    assert(id==b and req[4]=="ProfileApply" and req[8]==1234567 and #req==8)
    applied=applied+1
    db["$JFD_Request"]=nil
end
confirm(preview[#preview][3],"ProfileApply")
assert(applied==1)
db["$JFD_Revision"]=1
confirm(preview[#preview][3],"ProfileApply")
assert(applied==1 and render(b)[#render(b)].kind=="jfd_reset")
print("PASS scoped profile preview, mixed and active warnings, confirmation nonce and stale revision")

-- Reject after an unrelated roster change. No resend after replacement.
mode="follow"
db["$JFD_Revision"]=10
db["$JFD_View"]="BBB-002:1:Screen|"
db["$JFD_Settings"]="BBB-002:1:Standard:Normal:7|"
local releases=0
function AddUITriggeredEvent(_,_,id)
    local req=db["$JFD_Request"]
    assert(id==b and req[4]=="Release" and req[2]==db["$JFD_Revision"])
    releases=releases+1
    db["$JFD_Request"]=nil
end
confirm(render(b)[2][3],"Release")
db["$JFD_Revision"]=11
ack(nil,"rejected:11")
assert(releases==2)
db["$JFD_Revision"]=12
ack(nil,"rejected:12")
assert(releases==2)
confirm(render(b)[2][3],"Release")
db["$JFD_Revision"]=13
db["$JFD_Settings"]="BBB-002:1:Standard:Normal:13|"
ack(nil,"rejected:13")
assert(releases==3)
confirm(render(b)[2][3],"Release")
db["$JFD_Revision"]=14
local lost=table.remove(wings[b])
ack(nil,"rejected:14")
assert(releases==4)
table.insert(wings[b],lost)
print("PASS bounded release retry, replacement generation and roster veto")

-- Measure synchronous construction separately from live text callbacks.
if JFD_BENCH then
    local getter=GetNPCBlackboard
    local reads=0
    GetNPCBlackboard=function(...) reads=reads+1 return getter(...) end
    mode="follow"
    db["$JFD_Enabled"]=1
    db["$JFD_Request"]=nil
    local all=wings[b]
    for _,size in ipairs({10,100,300}) do
        wings[b]={}
        local view=""
        for i=1,size do
            local id=all[i]
            P[id].slot=(i-1)%10+1
            wings[b][i]=id
            if i<=10 then view=view.."BBB-002:"..i..":Screen|" end
        end
        db["$JFD_View"]=view
        reads=0
        local panel=render(b)
        local cost=reads
        assert(#panel>=11)
        db["$JFD_Enabled"]=0
        assert(panel[2][10].text()=="Disabled")
        db["$JFD_Enabled"]=1
        assert(panel[2][10].text()~="Disabled")
        local samples={}
        for i=1,111 do
            local start=os.clock()
            render(b)
            if i>10 then samples[#samples+1]=(os.clock()-start)*1000 end
        end
        table.sort(samples)
        print(size,cost,samples[51],samples[96])
        if JFD_BENCH=="bounded" then assert(cost<=32) end
    end
end
