-- nvim --headless -u NONE -i NONE -n -l tools/test_flagship.lua
local path="fleet_doctrine/ui/groups.lua"
assert(loadfile(path))
local source=assert(io.open(path)):read("*a")
local fn=assert(source:match("(local function flagshipRow.-)local function formationRows"))
local board={Enabled=1,Session=2}
local parent,kind,owned=0,"carrier",true
local cell={handlers={}}
function cell:setColSpan() return self end
function cell:createText() end
function cell:createDropDown(opts,props)
    assert(#opts==3)
    self.mode=props.startOption
end
local view={addRow=function() return {[2]=cell,[5]=cell} end}
local menu={infoSubmenuObject="A"}
local env=setmetatable({
    menu=menu,read=function(k) return board[k] end,
    player=function() return 1 end,
    GetComponentData=function(o) return owned,o,kind end,
    GetCommander=function() return parent end,
    GetNPCBlackboard=function(_,k) return board[k] end,
    SetNPCBlackboard=function(_,k,v) assert(k=="$JFD_Flagships") board[k]=v end,
    unlock=function() menu.noupdate=false end,choice=function(id) return id end,
},{__index=_G})
local draw=setfenv(assert(loadstring(fn.."return flagshipRow")),env)()
local function open(id)
    cell.mode=nil
    menu.infoSubmenuObject=id
    draw(view,id,id)
    return cell.mode
end
local function selectMode(id)
    cell.handlers.onDropDownActivated()
    assert(menu.noupdate)
    cell.handlers.onDropDownConfirmed(nil,id)
    assert(not menu.noupdate)
end
assert(open("A")=="Line")
selectMode("Rear")
assert(open("B")=="Line")
selectMode("Carrier")
assert(open("A")=="Rear")
selectMode("Line")
assert(open("B")=="Carrier")
board.Session=3
selectMode("Rear")
assert(open("B")=="Carrier")
parent=2
selectMode("Line")
assert(not open("B"))
parent=0
assert(open("B")=="Carrier")
selectMode("Line")
assert(not board["$JFD_Flagships"])
kind="resupplier"
assert(not open("A"))
kind="carrier"
owned=false
assert(not open("A"))
owned=true
board.Enabled=0
assert(not open("A"))
print("PASS flagship selector, isolation, reset, stale session and ownership")
