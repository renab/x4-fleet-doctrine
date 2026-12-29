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

-- Only the optional parameters of these orders accept an empty component.
local optional = {
    KaelithPrivateer = { second="sector", third="sector", looter="object", crewship="object" },
    KaelithEnforce = { base="object" },
    RenabSectorDefense = { station="object" },
}
local function editable(idx, order, i, p, side)
    return map.infoSubmenuObject ~= C.GetPlayerOccupiedShipID()
        and (idx ~= "default" or map.infoTableData[side].commander == nil)
        and not checked(p.playerreadonly) and not (p.inputparams and p.inputparams.playerreadonly == 1)
        and ((order.state == "setup" and i <= order.actualparams + 1) or (order.state ~= "setup" and p.editable))
end

-- Keep edits to an existing default in X4's preview until Confirm.
local function apply(object, idx, order, side, changes)
    if map.infoSubmenuObject ~= object or not map.isInfoModeValidFor(object, "orderqueue") then return end
    local panel = map.infoTableData[side]
    local current
    if idx == "default" then current = panel.defaultorder
    elseif idx == "planneddefault" then current = panel.planneddefaultorder
    else current = panel.orders[idx] end
    if current ~= order then return end
    for _,change in ipairs(changes) do
        local p = order.params[change.index]
        if p ~= change.param or p.value ~= change.old or not editable(idx,order,change.index,p,side) then return end
    end
    if idx == "default" then
        map.copyDefaultOrderForPlanning(side)
        idx = "planneddefault"
    end
    local ship = ConvertStringToLuaID(tostring(object))
    for _,change in ipairs(changes) do
        SetOrderParam(ship, idx, change.index, nil, change.value)
    end
    map.refreshInfoFrame()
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
    local active = editable(idx,order,i,mode,side)
    local object = map.infoSubmenuObject
    local changes = {}
    local canClear = active
    local function clearFlag(j,p)
        if checked(p.value) then
            if not editable(idx,order,j,p,side) then canClear = false end
            changes[#changes+1] = {index=j,param=p,old=p.value,value=false}
        end
    end
    -- Clearing an exclusion list must never silently enable every faction.
    clearFlag(i,mode)
    for _,item in ipairs(choices) do clearFlag(item.index,item.param) end
    local opts = {
        { id = "only", text = "Selected factions only", icon = "", displayremoveoption = false },
        { id = "all", text = group.all and "All factions including allies" or "All except selected", icon = "", displayremoveoption = false },
    }
    if canClear and #changes > 0 then
        opts[#opts+1] = { id="clear", text="Clear list (no factions)", icon="", displayremoveoption=false }
    end
    local row = ft:addRow({ idx, i }, {})
    row[2]:setColSpan(3):createText("  " .. group.title)
    row[5]:setColSpan(8):createDropDown(opts, {
        startOption = on and "all" or "only", active = active, height = Helper.standardTextHeight
    }):setTextProperties({ fontsize = Helper.standardFontSize })
    local prior
    row[5].handlers.onDropDownActivated = function() prior = map.noupdate; map.noupdate = true end
    row[5].handlers.onDropDownRemoved = function() map.noupdate = prior end
    row[5].handlers.onDropDownConfirmed = function(_, id)
        map.noupdate = prior
        if id == "clear" and canClear and #changes > 0 then
            return apply(object,idx,order,side,changes)
        end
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

-- X4 provides checkbox selection for sector lists. Object lists normally take
-- one map pick at a time. Offer a ship checklist alongside the native picker.
local function crewShips(ft, idx, order, side)
    local object = map.infoSubmenuObject
    local i, p
    for j, entry in ipairs(order.params) do
        if entry.name == "skipships" and entry.type == "list" then i, p = j, entry end
    end
    if not p or not editable(idx,order,i,p,side) then return end
    local key = tostring(object) .. "/crewships/" .. (type(idx) == "number" and tostring(idx) or "default")
    local open = expanded[side] == key
    local selected = {}
    local values = p.value or {}
    for j, id in ipairs(values) do selected[tostring(id)] = j end
    local function change(ship, remove, clear)
        if map.infoSubmenuObject ~= object or not map.isInfoModeValidFor(object, "orderqueue") then return end
        local panel = map.infoTableData[side]
        local current
        if idx == "default" then current = panel.defaultorder
        elseif idx == "planneddefault" then current = panel.planneddefaultorder
        else current = panel.orders[idx] end
        if current ~= order or current.params[i] ~= p or not editable(idx,order,i,p,side) then return end
        local target = idx
        if idx == "default" then
            map.copyDefaultOrderForPlanning(side)
            target = "planneddefault"
        end
        local owner = ConvertStringToLuaID(tostring(object))
        if clear then
            for j = #values, 1, -1 do RemoveOrderListParam(owner,target,i,j) end
        elseif remove then
            RemoveOrderListParam(owner,target,i,remove)
        else
            SetOrderParam(owner,target,i,nil,ship)
        end
        map.refreshInfoFrame()
    end
    local row = ft:addRow({idx,i}, {})
    row[2]:setColSpan(8):createButton({}):setText((open and "- " or "+ ") .. "Exclude ships and subordinates (" .. #values .. ")")
    row[2].handlers.onClick = function()
        expanded[side] = not open and key or nil
        map.refreshInfoFrame()
    end
    row[10]:setColSpan(3):createButton({active = #values > 0}):setText("Clear ships")
    row[10].handlers.onClick = function() change(nil,nil,true) end
    if not open then return end
    local choices = {}
    for _, id in ipairs(GetContainedObjectsByOwner("player")) do
        if C.IsComponentClass(ConvertIDTo64Bit(id),"ship") and not GetComponentData(id,"isdeployable") then
            local name, code = GetComponentData(id,"name","idcode")
            choices[#choices+1] = {id=id, label=(name or "") .. "  " .. (code or "")}
        end
    end
    table.sort(choices,function(a,b) return a.label < b.label end)
    for _, entry in ipairs(choices) do
        local id = entry.id
        local index = selected[tostring(id)]
        local item = ft:addRow({idx,i,tostring(id)}, {})
        item[2]:createCheckBox(index ~= nil, {width=Helper.standardTextHeight,height=Helper.standardTextHeight})
        item[2].handlers.onClick = function() change(id,index,false) end
        item[3]:setColSpan(10):createText(entry.label)
    end
end

map.displayOrderParam = function(ft, idx, order, i, param, listidx, side, ...)
    if side and not listidx and order and order.orderdefref and order.orderdefref.id == "JFDCrew" and param.name == "budget" then
        native(ft,idx,order,i,param,listidx,side,...)
        crewShips(ft,idx,order,side)
        return
    end
    local spec = order and order.orderdefref and groups[order.orderdefref.id]
    local fields = order and order.orderdefref and optional[order.orderdefref.id]
    if fields and side and not listidx and fields[param.name] == param.type
        and param.value ~= nil and param.value ~= 0 and tostring(param.value) ~= "0"
        and editable(idx,order,i,param,side) then
        local object = map.infoSubmenuObject
        local changes = {{index=i,param=param,old=param.value,value=ConvertStringToLuaID("0")}}
        native(ft,idx,order,i,param,listidx,side,...)
        local row = ft:addRow({idx,i}, {})
        row[5]:setColSpan(8):createButton({}):setText("Clear " .. ((param.text and param.text ~= "") and param.text or param.name))
        row[5].handlers.onClick = function() apply(object,idx,order,side,changes) end
        return
    end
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
