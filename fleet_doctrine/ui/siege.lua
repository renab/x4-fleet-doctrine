-- The normal map queue hides Add Order outside advanced mode. Use the
-- native Attack row as the context, retaining all other menu providers.
local C = require("ffi").C
local menu = Helper.getMenu("InteractMenu")
if not menu or type(menu.insertInteractionContent) ~= "function" then
    DebugError("[JFD] Siege Station needs InteractMenu")
    return
end
if menu.jfdSiege then return end
local insert = menu.insertInteractionContent
local id = "JFDSiege"

local function reason(ship, target)
    local selection = menu.selectedplayerships
    if not selection or #selection ~= 1 or selection[1] ~= ship or
       not menu.componentSlot or menu.componentSlot.component ~= target then
        return "Select one capital commander."
    end
    if not C.IsComponentClass(target, "station") or
       not (C.IsComponentClass(ship, "ship_l") or C.IsComponentClass(ship, "ship_xl")) or
       not C.IsOrderSelectableFor(id, ship) then return "Requires a capital commander." end
    local owned, pilot, sector = GetComponentData(ship, "isplayerowned", "assignedpilot", "sector")
    local friendly, enemy, location = GetComponentData(ConvertStringTo64Bit(tostring(target)), "isplayerowned", "isenemy", "sector")
    if not owned or not pilot or ship == C.GetPlayerOccupiedShipID() then return "Select an AI-piloted commander." end
    if friendly or not enemy then return "Requires an enemy station." end
    if not sector or not location or tostring(sector) ~= tostring(location) then return "Stage in the station's sector first." end
    if C.GetNumOrders(ship) > 0 or menu.numorderloops > 0 then return "Finish the commander's current orders first." end
    if GetNPCBlackboard(ConvertStringTo64Bit(tostring(C.GetPlayerID())), "$JFD_Enabled") ~= 1 then
        return "Enable Fleet Doctrine in Loadout."
    end
end

local function addSiege(section, entry)
    if section ~= "selected_orders" or entry.orderid ~= "Attack" or entry.type ~= "attack"
       or not menu.orderdefs[id] or #menu.selectedplayerships ~= 1 then return end
    local ship, target = menu.selectedplayerships[1], menu.componentSlot.component
    if not C.IsComponentClass(target, "station") or
       not (C.IsComponentClass(ship, "ship_l") or C.IsComponentClass(ship, "ship_xl")) then return end
    for _, row in ipairs(menu.actions[section]) do if row.orderid == id then return end end
    local blocked = reason(ship, target)
    insert(section, {
        type = "jfdsiege", orderid = id, text = menu.orderIconText(id) .. ReadText(794617, 820),
        active = not blocked and entry.active ~= false, mouseOverText = blocked,
        script = function()
            if not reason(ship, target) then
                CreateOrder(ship, id, {primarytarget=ConvertStringToLuaID(tostring(target))}, false, false, false)
            end
            menu.onCloseElement("close")
        end
    })
end

menu.jfdSiege = true
menu.insertInteractionContent = function(section, entry, ...)
    local result = insert(section, entry, ...)
    if section == "selected_orders" and entry.orderid == "Attack" then
        local ok, err = pcall(addSiege, section, entry)
        if not ok then DebugError("[JFD] Siege Station menu: " .. tostring(err)) end
    end
    return result
end
