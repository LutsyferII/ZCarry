-- ZCarry x ZFrame: pack upgrade recipes for the ZFrame workbench (F7).
-- Soft dependency: ZFrame loads every recipe pack from
--   <Script Extender>/CraftRecipes/*.json
-- at startup / SessionLoaded / shortly after SessionLoaded. ZCarry writes its
-- pack (CraftRecipes/ZCarry.json) from Data.upgrades, so recipes stay in sync
-- with the OnUse path (which keeps working as before).
--
-- Cross-mod note: mods have separate Lua environments (ZCarry cannot call
-- ZFrame.Craft directly), hence the JSON file bridge.
--
-- Inventory.Consume (ZFrame) skips non-empty containers, so a filled vanilla
-- Backpack is never consumed by the workbench craft (same rule as OnUse).
-- Recipe ids: zc_upg_<source>_<route>, e.g. zc_upg_vanilla_t1, zc_upg_t3_t4.

local Data = Ext.Require("Server/ZCarry_Data.lua")

local MOD_UUID = "14f1ac3a-72b7-4874-8030-b86f55b2f11f"
local BUILD_TAG = "2026-12-21.6-zfcraft"
local EXPORT_PATH = "CraftRecipes/ZCarry.json"
local LOGFILE = "ZCarry.log"

local function log(msg)
    local s = "[ZCarry] " .. tostring(msg)
    local ok = pcall(function()
        if Ext.Utils and Ext.Utils.Print then
            Ext.Utils.Print(s)
        else
            Ext.Print(s)
        end
    end)
    if not ok then print(s) end
    pcall(function() Ext.IO.AppendFile(LOGFILE, s .. "\n") end)
end

if not Ext.IsServer() then
    return
end

local SOURCE_ORDER = { "VANILLA", "T1", "T2", "T3", "T3_I", "T4", "T4_I" }
local lastJson = nil

local function safeStr(v)
    if v == nil then return nil end
    local ok, s = pcall(tostring, v)
    if not ok or type(s) ~= "string" or s == "" or s == "nil" then return nil end
    return s
end

-- Localized item name for a result stats id (RootTemplate DisplayName handle),
-- falling back to the English route name from ZCarry_Data (used when stats /
-- loca are not available yet, e.g. very early at bootstrap).
local function resultName(statsId, fallback)
    local ok, name = pcall(function()
        if Ext.Stats == nil or Ext.Stats.Get == nil then return nil end
        local st = Ext.Stats.Get(statsId)
        if st == nil then return nil end
        local rt = safeStr(st.RootTemplate)
        if rt == nil then return nil end
        rt = rt:match("([%x]+%-[%x]+%-[%x]+%-[%x]+%-[%x]+)%s*$") or rt
        if Ext.Template == nil then return nil end
        local tmpl = nil
        if Ext.Template.GetRootTemplate ~= nil then tmpl = Ext.Template.GetRootTemplate(rt) end
        if tmpl == nil and Ext.Template.GetTemplate ~= nil then tmpl = Ext.Template.GetTemplate(rt) end
        if tmpl == nil then return nil end
        local h = nil
        pcall(function() h = tmpl.DisplayName.Handle.Handle end)
        if h == nil then return nil end
        local s = nil
        pcall(function() s = Ext.Loca.GetTranslatedString(h) end)
        if type(s) == "string" and s ~= "" then return s end
        return nil
    end)
    if ok and type(name) == "string" and name ~= "" then return name end
    return fallback or statsId
end

-- Build recipe groups from Data.upgrades. Routes with the same source, result
-- and material slots that differ only in one slot's alternatives are merged
-- (T4_I -> T5_I: six hag hairs become one recipe with any-of the six).
local function buildGroups()
    local groups = {}
    for _, srcKey in ipairs(SOURCE_ORDER) do
        local upg = Data.upgrades and Data.upgrades[srcKey]
        if upg ~= nil then
            local sourceOpts = {}
            for _, s in ipairs(upg.sourceStats or {}) do sourceOpts[#sourceOpts + 1] = s end
            for _, g in ipairs(upg.sourceRt or {}) do sourceOpts[#sourceOpts + 1] = g end
            for _, route in ipairs(upg.routes or {}) do
                local slots = {}
                for _, mat in ipairs(route.materials or {}) do
                    local opts = {}
                    for _, s in ipairs(mat.stats or {}) do opts[#opts + 1] = s end
                    slots[#slots + 1] = opts
                end
                local merged = false
                for _, g in ipairs(groups) do
                    if g.result == route.result and #g.slots == #slots then
                        local diff, same = nil, true
                        for i = 1, #slots do
                            local a, b = g.slots[i], slots[i]
                            local eq = (#a == #b)
                            if eq then
                                for j = 1, #a do
                                    if a[j] ~= b[j] then eq = false; break end
                                end
                            end
                            if not eq then
                                if diff ~= nil then same = false; break end
                                diff = i
                            end
                        end
                        if same and diff ~= nil then
                            local dst, have = g.slots[diff], {}
                            for _, v in ipairs(dst) do have[v] = true end
                            for _, v in ipairs(slots[diff]) do
                                if not have[v] then
                                    have[v] = true
                                    dst[#dst + 1] = v
                                end
                            end
                            g.keys[#g.keys + 1] = route.key
                            merged = true
                            break
                        end
                    end
                end
                if not merged then
                    groups[#groups + 1] = {
                        sourceKey = srcKey,
                        sourceOpts = sourceOpts,
                        result = route.result,
                        resultName = route.resultName,
                        slots = slots,
                        keys = { route.key },
                        idKey = (route.key:gsub("_%d+$", "")),
                    }
                end
            end
        end
    end
    return groups
end

local function buildRecipes()
    local groups = buildGroups()
    local recipes, ids = {}, {}
    for _, g in ipairs(groups) do
        local ingredients = {}
        ingredients[#ingredients + 1] = { any = g.sourceOpts, amount = 1 }
        for _, opts in ipairs(g.slots) do
            if #opts == 1 then
                ingredients[#ingredients + 1] = opts[1]
            else
                ingredients[#ingredients + 1] = { any = opts }
            end
        end
        local id = "zc_upg_" .. string.lower(g.sourceKey) .. "_" .. string.lower(g.idKey)
        recipes[#recipes + 1] = {
            id = id,
            name = resultName(g.result, g.resultName),
            shapeless = true,
            ingredients = ingredients,
            result = { stats = g.result, amount = 1 },
        }
        ids[#ids + 1] = id
    end
    return recipes, ids
end

-- Write CraftRecipes/ZCarry.json when its content changed (called at bootstrap
-- and again on SessionLoaded, when localized names / stats are surely ready).
local function writeRecipes(tag)
    if Ext.IO == nil or Ext.IO.SaveFile == nil or Ext.Json == nil or Ext.Json.Stringify == nil then
        log("zframe recipes: Ext.IO/Ext.Json unavailable, skipped")
        return false
    end
    local recipes, ids = buildRecipes()
    local payload = {
        source = "ZCarry",
        modUuid = MOD_UUID,
        version = BUILD_TAG,
        recipes = recipes,
    }
    local okJ, json = pcall(Ext.Json.Stringify, payload)
    if not okJ or type(json) ~= "string" or json == "" then
        log("zframe recipes: json encode failed: " .. tostring(json))
        return false
    end
    if json == lastJson then return true end
    local okS, res = pcall(Ext.IO.SaveFile, EXPORT_PATH, json)
    if not okS or res == false or res == nil then
        log("zframe recipes: failed to write " .. EXPORT_PATH .. ": " .. tostring(res))
        return false
    end
    local verb = (lastJson == nil) and "wrote" or "updated"
    lastJson = json
    log(string.format("zframe recipes: %s %d recipes -> %s (%s) [%s]",
        verb, #recipes, EXPORT_PATH, table.concat(ids, ", "), tostring(tag)))
    return true
end

-- Pack registry file as early as possible; ZFrame reads it at bootstrap and
-- again on SessionLoaded (and once more ~1.5 s later, to cover any mod order).
writeRecipes("bootstrap")
if Ext.Events and Ext.Events.SessionLoaded then
    Ext.Events.SessionLoaded:Subscribe(function()
        writeRecipes("SessionLoaded")
    end)
end
