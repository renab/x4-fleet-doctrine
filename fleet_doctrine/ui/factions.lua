-- Keep X4's own order parameters, copy-to-planned behaviour and confirmation workflow.
-- If the UI extension is unavailable the XML still exposes every checkbox.
local map = Helper.getMenu("MapMenu")
if not map or type(map.displayOrderParam) ~= "function" or map.renabFactionPicker then return end
local native = map.displayOrderParam
local C = require("ffi").C
local groups = {
    KaelithEnforce = {
        exceptoff = { prefix = "off_", title = "Enforce against", picker = "offenders" },
        exceptvic = { prefix = "vic_", title = "Protect", picker = "victims" },
    },
    KaelithPrivateer = {
        anyowner = { prefix = "raid_", title = "Capture from", picker = "targets", all = true },
    },
}
local expanded = {}
local function checked(v)
    return v ~= nil and v ~= false and v ~= 0
end

local function draw(ft, idx, order, i, mode, side, group)
    local selected, choices = {}, {}
    for j, p in ipairs(order.params) do
        if p.type == "bool" and (p.name or ""):sub(1, #group.prefix) == group.prefix then
            local label = (p.text or p.name):gsub("^Offender %- ", ""):gsub("^Victim %- ", "")
            choices[#choices + 1] = { index = j, param = p, label = label }
            if checked(p.value) then selected[#selected + 1] = label end
        end
    end
    if #choices == 0 then return native(ft, idx, order, i, mode, nil, side) end
    local on = checked(mode.value)
    local active = map.infoSubmenuObject ~= C.GetPlayerOccupiedShipID()
        and (idx ~= "default" or map.infoTableData[side].commander == nil)
        and not checked(mode.playerreadonly) and not (mode.inputparams and mode.inputparams.playerreadonly == 1)
        and ((order.state == "setup" and i <= order.actualparams + 1) or (order.state ~= "setup" and mode.editable))
    local opts = {
        { id = "only", text = "Selected factions only", icon = "", displayremoveoption = false },
        { id = "all", text = group.all and "All factions including allies" or "All except selected", icon = "", displayremoveoption = false },
    }
    local row = ft:addRow({ idx, i }, {})
    row[2]:setColSpan(3):createText("  " .. group.title)
    row[5]:setColSpan(8):createDropDown(opts, {
        startOption = on and "all" or "only", active = active, height = Helper.standardTextHeight
    }):setTextProperties({ fontsize = Helper.standardFontSize })
    row[5].handlers.onDropDownActivated = function() map.noupdate = true end
    row[5].handlers.onDropDownConfirmed = function(_, id)
        map.noupdate = false
        if (id == "all" or id == "only") and (id == "all") ~= on then
            return map.buttonSetOrderParam(idx, i, nil, nil, side)
        end
    end
    if on and group.all then return end
    -- One open group per panel. Keep it open when editing creates a planned default order.
    local key = tostring(map.infoSubmenuObject) .. "/" .. mode.name .. "/" .. (type(idx) == "number" and tostring(idx) or "default")
    local open = expanded[side] == key
    local summary = #selected == 0 and (on and "All factions" or "No factions") or
        ((on and "Excluded " or "Selected ") .. #selected)
    local button = ft:addRow({ idx, i }, {})
    button[2]:setColSpan(11):createButton({ mouseOverText = table.concat(selected, ", ") }):setText(
        (open and "  - Close " or "  + Select ") .. group.picker .. "    |    " .. summary)
    button[2].handlers.onClick = function()
        expanded[side] = not open and key or nil
        map.refreshInfoFrame()
    end
    if not open then return end
    table.sort(choices, function(a, b) return a.label < b.label end)
    for _, item in ipairs(choices) do
        -- Native checkboxes preserve read-only state, editing rules and original parameter indices.
        native(ft, idx, order, item.index, item.param, nil, side)
    end
end

map.displayOrderParam = function(ft, idx, order, i, param, listidx, side, ...)
    local spec = order and order.orderdefref and groups[order.orderdefref.id]
    if spec and not listidx and param.type == "bool" and param.name and side then
        local g = spec[param.name]
        if g then return draw(ft, idx, order, i, param, side, g) end
        for _, entry in pairs(spec) do
            if param.name:sub(1, #entry.prefix) == entry.prefix then return end
        end
    end
    return native(ft, idx, order, i, param, listidx, side, ...)
end
map.renabFactionPicker = true
