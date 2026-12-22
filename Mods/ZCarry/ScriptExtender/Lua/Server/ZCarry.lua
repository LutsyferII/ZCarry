-- ZCarry server logic.
-- Carry capacity progression:
--   * level passives ZC_LVL_1..4 (applied/removed by level; display + multiplier)
--   * best carried pack passive ZC_PACK_* (only the strongest pack applies)
--   * pack upgrades: right-click Use on an empty pack applies a hidden marker
--     status (OnUsePeaceActions on the pack RT); Lua removes the pack + materials
--     and gives the next pack (T1..T5, infernal T3-I..T5-I; vanilla backpack -> T1)
--   * essence "drops" ZC_ESS_* (permanent, recorded in ModVars as per-character use
--     counts, granted by consuming a drop item which applies a hidden marker status;
--     each use adds its flat kg again; display-only: each gives flat kg per use):
--       - boss drops: one-time per playthrough (ModVar `drops`)
--       - mass drops: rolled from any other enemy on death (Data.massDrops)
--   * one hidden dynamic passive per character (ZC_ESSDYN_<q>) carrying the combined
--     multiplier M = levelMult * packMult + flat / (40 + 10 * STR), because the engine
--     only applies the single highest CarryCapacityMultiplier boost.
--     Resulting capacity = (40 + 10*STR) * levelMult * packMult + sum(flat kg).

local MOD_UUID = "14f1ac3a-72b7-4874-8030-b86f55b2f11f"
local BUILD_TAG = "2026-12-21.6-zfcraft"
local Data = Ext.Require("Server/ZCarry_Data.lua")

-- Logs go both to the SE console and to <Script Extender folder>/ZCarry.log so
-- they can be inspected even when the console window/history is unavailable.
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

-- Normalize an Osiris/entity guid string to the canonical 36-char lowercase form.
local function normGuid(g)
    if type(g) ~= "string" then return nil end
    local s = g:match("([%x]+%-[%x]+%-[%x]+%-[%x]+%-[%x]+)%s*$") or g
    if s == "" then return nil end
    return s:lower()
end

-- ---------------------------------------------------------------------------
-- timing helper
-- ---------------------------------------------------------------------------
local nowFn
do
    local ok, v = pcall(function() return Ext.Timer.MonotonicTime() end)
    if ok and type(v) == "number" then
        nowFn = function() return Ext.Timer.MonotonicTime() end
    else
        nowFn = function() return math.floor(os.clock() * 1000) end
    end
end

-- errors from the periodic tick are throttled so the log does not flood
local lastLogged = {}
local LOG_INTERVAL_MS = 30000
local function logThrottled(key, msg)
    local now = nowFn()
    local prev = lastLogged[key]
    if prev and now - prev < LOG_INTERVAL_MS then return end
    lastLogged[key] = now
    log(msg)
end

-- ---------------------------------------------------------------------------
-- persistent mod variables
-- ---------------------------------------------------------------------------
pcall(function()
    Ext.Vars.RegisterModVariable(MOD_UUID, "essences", {
        Server = true, Persistent = true, WriteableOnServer = true,
    })
    Ext.Vars.RegisterModVariable(MOD_UUID, "drops", {
        Server = true, Persistent = true, WriteableOnServer = true,
    })
    Ext.Vars.RegisterModVariable(MOD_UUID, "dynpassive", {
        Server = true, Persistent = true, WriteableOnServer = true,
    })
end)

-- NOTE: Ext.Vars.GetModVariables returns a C++ proxy userdata, NOT a plain Lua
-- table. Two rules:
--   1) Never compare it with nil (`vars == nil` / `vars ~= nil`): the proxy
--      metatable turns the comparison into a call and throws "attempt to call a
--      nil value". Use truthiness (`if vars then ... end`) only.
--   2) Never type-check it for "table" (that silently made every read/write a
--      no-op). Index/assign it directly.
-- The accessor is resolved once and called with plain pcall(fn, arg): no nested
-- closures, no assumptions about Ext.Vars/GetModVariables types.
local getModVarsFn, getModVarsFnType
local function resolveVarsFn()
    if getModVarsFn ~= nil then return getModVarsFn end
    local okV, v = pcall(function() return Ext.Vars end)
    if not okV or v == nil then return nil end
    local okF, fn = pcall(function() return v.GetModVariables end)
    if not okF or fn == nil then return nil end
    getModVarsFn, getModVarsFnType = fn, type(fn)
    return fn
end

local function getVars()
    local fn = getModVarsFn
    if fn == nil then fn = resolveVarsFn() end
    if fn == nil then
        logThrottled("novarsfn", "ModVars accessor missing: Ext.Vars.GetModVariables is nil")
        return nil
    end
    local ok, vars = pcall(fn, MOD_UUID)
    if not ok then
        logThrottled("novarser", "GetModVariables(" .. tostring(getModVarsFnType) ..
            ") failed: " .. tostring(vars))
        return nil
    end
    -- NEVER test the returned proxy with `vars == nil` / `vars ~= nil`: the proxy
    -- metatable turns that comparison into a call and throws "attempt to call a nil
    -- value" (this is what broke line 89 in the 19:48 build and line 115 before).
    -- Plain truthiness (`if vars then ... end`) is tag-based and safe.
    return vars
end

-- returns a plain copy of a sub-table so mutations never silently miss dirtying
local function readMap(name)
    local vars = getVars()
    local out = {}
    if vars then
        local src = vars[name]
        if type(src) == "table" then
            for k, v in pairs(src) do
                if type(v) == "table" then
                    local cp = {}
                    for k2, v2 in pairs(v) do cp[k2] = v2 end
                    out[k] = cp
                else
                    out[k] = v
                end
            end
        end
    end
    return out
end

local function writeMap(name, tbl)
    local vars = getVars()
    if not vars then
        logThrottled("novars:" .. name, "modvars unavailable (GetModVariables returned nil) for " .. name)
        return
    end
    local ok, err = pcall(function() vars[name] = tbl end)
    if not ok then
        logThrottled("wmv:" .. name, "write modvar " .. name .. " failed: " .. tostring(err))
        return
    end
    local ok2, err2 = pcall(function() Ext.Vars.DirtyModVariables(MOD_UUID, name) end)
    if not ok2 then
        logThrottled("dmv:" .. name, "dirty modvar " .. name .. " failed: " .. tostring(err2))
    end
end

-- ---------------------------------------------------------------------------
-- party / inventory helpers
-- ---------------------------------------------------------------------------
local function addPartyRows(out, seen, rows)
    if type(rows) ~= "table" then return end
    for _, row in ipairs(rows) do
        local g = normGuid(row and row[1])
        if g then
            if not seen[g]
                and not g:find("dummy", 1, true)
                and not g:find("jergalavatar", 1, true) then
                seen[g] = true
                out[#out + 1] = g
            end
        end
    end
end

local function getParty()
    local out, seen = {}, {}
    local ok1, rows1 = pcall(function() return Osi.DB_PartOfTheTeam:Get(nil) end)
    if ok1 then addPartyRows(out, seen, rows1) end
    local ok2, rows2 = pcall(function() return Osi.DB_Players:Get(nil) end)
    if ok2 then addPartyRows(out, seen, rows2) end
    return out
end

local function getEntity(guid)
    local g = normGuid(guid)
    if not g then return nil end
    local e = Ext.Entity.Get(g)
    if e == nil then
        local ok, e2 = pcall(function() return Ext.Entity.Get(g:sub(-36)) end)
        if ok then e = e2 end
    end
    return e
end

local function safeStr(v)
    if v == nil then return nil end
    local ok, s = pcall(tostring, v)
    if not ok or type(s) ~= "string" or s == "" or s == "nil" or s == "NULL_00000000-0000-0000-0000-000000000000" then
        return nil
    end
    return s
end

-- Recursively collect all items the character carries (all inventories, including
-- nested containers). Returns:
--   foundStats[statsId] = true, foundTpl[tplGuid] = true, scannedCount, errs,
--   itemList = { { uid=, stats=, tpl=, depth=, container=bool, empty=bool }, ... }
-- `empty` is true only for container items whose inventory has no items (used by
-- pack upgrades: only an empty source pack may be consumed).
local function collectItems(guid)
    local foundStats, foundTpl = {}, {}
    local itemList = {}
    local scanned = 0
    local errs = {}
    local entity = getEntity(guid)
    if not entity or not entity.InventoryOwner then
        return foundStats, foundTpl, scanned, errs, itemList
    end
    local visited = {}

    local function invHasItems(inv)
        if inv == nil then return false, false end
        local okc, container = pcall(function() return inv.InventoryContainer end)
        if not okc then return false, false end
        if container == nil then return false, true end
        local okn, items = pcall(function() return container.Items end)
        if not okn then return false, false end
        if items == nil then return false, true end
        local has = false
        local okIter = pcall(function()
            for _, slot in pairs(items) do
                if slot and slot.Item ~= nil then has = true; break end
            end
        end)
        if not okIter then return false, false end
        return has, true
    end

    -- returns hasAnyItems(bool), ok(bool); ok=false means the component could
    -- not be read so callers must treat the container as not safely empty.
    local function ownerHasItems(owner)
        if owner == nil then return false, false end
        local any = false
        local okAll = pcall(function()
            local invs = owner.Inventories
            if invs ~= nil then
                for _, inv in pairs(invs) do
                    local has, okI = invHasItems(inv)
                    if not okI then error("inventory read failed") end
                    if has then any = true; break end
                end
            end
            if not any then
                local prim = owner.PrimaryInventory
                if prim ~= nil then
                    local has, okI = invHasItems(prim)
                    if not okI then error("primary inventory read failed") end
                    if has then any = true end
                end
            end
        end)
        if not okAll then return false, false end
        return any, true
    end

    -- Emptiness of a container item. Primary source: Osiris query
    -- IsInventoryEmpty(itemGuid, 1) (vanilla uses it on lootbag item containers,
    -- `_Greevers_Little_Helpers.txt`: IsInventoryEmpty(_Lootbackpack,1)).
    -- Fallback: scan the item's InventoryOwner component. Non-container items
    -- cannot hold anything, so callers treat them as empty.
    local function containerEmpty(uid, owner, diag)
        if uid then
            local ok1, v1 = pcall(function() return Osi.IsInventoryEmpty(uid, 1) end)
            diag.is1 = ok1 and tostring(v1) or ("err:" .. tostring(v1))
            if ok1 then
                return (v1 == 1 or v1 == true), true
            end
            local ok0, v0 = pcall(function() return Osi.IsInventoryEmpty(uid, 0) end)
            diag.is0 = ok0 and tostring(v0) or ("err:" .. tostring(v0))
            if ok0 then
                return (v0 == 1 or v0 == true), true
            end
        else
            diag.is1 = "no-uid"
        end
        if owner ~= nil then
            local has, okE = ownerHasItems(owner)
            diag.scan = okE and (has and "items" or "empty") or "err"
            if okE then return not has, true end
        end
        if diag.scan == nil then diag.scan = "unavailable" end
        return false, false
    end

    local function scanInventory(inv, depth)
        if inv == nil then return end
        local okc, container = pcall(function() return inv.InventoryContainer end)
        if not okc or container == nil then return end
        local items = container.Items
        if items == nil then return end
        for _, slot in pairs(items) do
            local item = slot and slot.Item
            if item ~= nil then
                scanned = scanned + 1
                local stats
                local ok1, s1 = pcall(function() return safeStr(item.Data.StatsId) end)
                if ok1 and s1 then stats = s1 end
                if not stats then
                    local ok2, s2 = pcall(function() return safeStr(item.ServerItem.Stats) end)
                    if ok2 and s2 then stats = s2 end
                end
                if stats then foundStats[stats] = true end

                local uid
                local oku, u = pcall(function() return safeStr(item.Uuid.EntityUuid) end)
                if oku and u then uid = u:lower() end

                local tpl
                local okt, t = pcall(function() return safeStr(item.ServerItem.Template.Id) end)
                if okt and t then tpl = t:lower() end
                if not tpl and uid then
                    local okg, gt = pcall(function() return Osi.GetTemplate(uid) end)
                    if okg then
                        local g = safeStr(gt)
                        if g then tpl = g:lower() end
                    end
                end
                if tpl then foundTpl[tpl] = true end

                local okOwner, owner = pcall(function() return item.InventoryOwner end)
                local isContainer = okOwner and owner ~= nil
                if not isContainer then
                    local srv = false
                    pcall(function() srv = item.ServerItem.IsContainer == true end)
                    isContainer = srv
                end
                local empty = true
                local diag = "not-container"
                if isContainer then
                    local d = {}
                    if owner ~= nil or uid ~= nil then
                        local e, okE = containerEmpty(uid, owner, d)
                        empty = okE and e or false
                        diag = "isContainer=1 is1=" .. tostring(d.is1 or "-") ..
                            " i0=" .. tostring(d.is0 or "-") ..
                            " scan=" .. tostring(d.scan or "-")
                    else
                        diag = "isContainer=1 no-uid-no-owner"
                    end
                end
                itemList[#itemList + 1] = {
                    uid = uid, stats = stats, tpl = tpl, depth = depth,
                    container = isContainer, empty = empty, diag = diag,
                }

                if isContainer and owner ~= nil and (not uid or not visited[uid]) then
                    if uid then visited[uid] = true end
                    local oki, invs = pcall(function() return owner.Inventories end)
                    if oki and invs ~= nil then
                        for _, sub in pairs(invs) do scanInventory(sub, depth + 1) end
                    end
                end
            end
        end
    end

    local oki, invs = pcall(function() return entity.InventoryOwner.Inventories end)
    if oki and invs ~= nil then
        for _, inv in pairs(invs) do scanInventory(inv, 0) end
    end
    if scanned == 0 then
        -- fallback: scan the primary inventory directly
        local okp, prim = pcall(function() return entity.InventoryOwner.PrimaryInventory end)
        if okp and prim ~= nil then scanInventory(prim, 0) end
    end
    return foundStats, foundTpl, scanned, errs, itemList
end

-- pack detection history: guid -> { passive, stats, misses, scanned }
-- A pack only disappears after PACK_RELEASE_MISSES consecutive scans where it was not
-- found. Inventory component iteration can transiently miss items (observed as a 1-tick
-- P=1.15 <-> 1.00 flip-flop), so a debounce keeps the bonus stable; picking a pack up
-- (or finding a better one) still applies immediately.
local packTracker = {}
local PACK_RELEASE_MISSES = 3

local function resetPackTracker()
    packTracker = {}
end

local function hasPassive(guid, passive)
    local ok, v = pcall(function() return Osi.HasPassive(guid, passive) end)
    if not ok then return false, v end
    return (v == 1 or v == true), nil
end

-- ---------------------------------------------------------------------------
-- desired passives
-- ---------------------------------------------------------------------------
-- essences: charGuid -> { ESSENCE_KEY = true, ... } (mutated in place, caller persists)
local function computeDesired(guid, essences, adopt)
    local desired = {}
    local changed = false
    local errs = {}
    local levelMult = 1.0
    local packMult = 1.0
    local flat = 0

    -- level (Data.levelPassives is ordered highest requirement first)
    local okLvl, lvl = pcall(function() return Osi.GetLevel(guid) end)
    lvl = (okLvl and tonumber(lvl)) or 0
    for _, lp in ipairs(Data.levelPassives) do
        if lvl >= lp.level then
            desired[lp.passive] = true
            levelMult = lp.mult or 1.0
            break
        end
    end

    -- best carried pack: stats id OR root-template GUID OR Osiris TemplateIsInInventory
    local items, tmpls, scanned, invErrs = collectItems(guid)
    for _, e in ipairs(invErrs) do errs[#errs + 1] = "inventory: " .. tostring(e) end
    local bestPassive, bestStats = nil, nil
    for _, pk in ipairs(Data.packs) do
        local present = items[pk.stats] == true or (pk.rt ~= nil and tmpls[pk.rt] == true)
        if not present and pk.rt then
            local okq, q = pcall(function() return Osi.TemplateIsInInventory(pk.rt, guid) end)
            if okq and (tonumber(q) or 0) > 0 then present = true end
        end
        if present then
            bestPassive, bestStats = pk.passive, pk.stats
            break
        end
    end
    local tr = packTracker[guid]
    if not tr then
        tr = { passive = nil, stats = nil, misses = 0, scanned = 0 }
        packTracker[guid] = tr
    end
    tr.scanned = scanned
    if bestPassive then
        if tr.passive ~= bestPassive then
            log("pack carried: " .. tostring(bestStats) .. " (passive=" .. bestPassive ..
                ", items=" .. scanned .. ")")
        end
        tr.passive, tr.stats, tr.misses = bestPassive, bestStats, 0
    elseif tr.passive then
        tr.misses = tr.misses + 1
        if tr.misses >= PACK_RELEASE_MISSES then
            log("pack gone: " .. tostring(tr.stats) .. " (passive=" .. tr.passive ..
                ", " .. tr.misses .. " empty scans)")
            tr.passive, tr.stats, tr.misses = nil, nil, 0
        end
    end
    if tr.passive then
        desired[tr.passive] = true
        packMult = (Data.packMult and Data.packMult[tr.passive]) or 1.0
    end

    -- essences: rec[key] = count (>= 1, each use adds flat kg again); legacy `true` = 1.
    -- Already-present passives are adopted as count 1 if the record was lost.
    local rec = essences[guid]
    for key, ess in pairs(Data.essences) do
        if rec and rec[key] == true and adopt then
            rec[key] = 1
            changed = true
        end
        local cnt = 0
        if rec then
            local v = rec[key]
            if type(v) == "number" then
                cnt = math.floor(v)
            end
        end
        if cnt <= 0 then
            local hp = hasPassive(guid, ess.passive)
            if hp then
                cnt = 1
                if adopt then
                    if not rec then
                        rec = {}
                        essences[guid] = rec
                    end
                    rec[key] = 1
                    changed = true
                end
            end
        end
        if cnt > 0 then
            desired[ess.passive] = true
            flat = flat + cnt * (ess.flat or 0)
        end
    end

    -- Strength (total score, including bonuses); base capacity = 40 + 10*STR kg
    local str = 0
    local okStr, v = pcall(function() return Osi.GetAbility(guid, "Strength") end)
    if okStr then str = tonumber(v) or 0 end
    local base = (Data.carryBase or 40) + (Data.carryPerStr or 10) * str
    local mult = levelMult * packMult
    if base > 0 and flat > 0 then
        mult = mult + flat / base
    end

    return desired, changed, errs, {
        base = base, str = str, levelMult = levelMult, packMult = packMult,
        flat = flat, mult = mult,
    }
end

-- dynamic combined passive: id encodes the multiplier rounded to 1e-6 so each distinct
-- multiplier gets its own immutable stats entry (no mutation of cached entries).
local createdDyn = {}
local lastDynLog = {}

local function ensureDynStat(id, mult)
    if createdDyn[id] then return true end
    local ok, err = pcall(function()
        -- Stats objects persist in the process across save loads / Lua resets:
        -- on a second load Ext.Stats.Create fails with "already exists", so reuse.
        local stat = Ext.Stats.Get(id)
        if not stat then
            stat = Ext.Stats.Create(id, "PassiveData", Data.dynamicTemplate)
        end
        if not stat then error("Ext.Stats.Create returned nil") end
        local boost = string.format("CarryCapacityMultiplier(%.6f)", mult)
        if stat.Boosts ~= boost then
            stat.Boosts = boost
            stat:Sync()
        end
    end)
    if not ok then return false, err end
    createdDyn[id] = true
    return true
end

local function reconcile(guid, essences, adopt, dyn)
    local desired, changed, errs, info = computeDesired(guid, essences, adopt)
    if changed then writeMap("essences", essences) end
    for _, passive in ipairs(Data.allPassives) do
        local has, hErr = hasPassive(guid, passive)
        local want = desired[passive] == true
        if hErr then
            errs[#errs + 1] = "HasPassive " .. passive .. ": " .. tostring(hErr)
        elseif want and not has then
            local ok, err = pcall(function() Osi.AddPassive(guid, passive) end)
            if not ok then errs[#errs + 1] = "AddPassive " .. passive .. ": " .. tostring(err) end
        elseif has and not want then
            local ok, err = pcall(function() Osi.RemovePassive(guid, passive) end)
            if not ok then errs[#errs + 1] = "RemovePassive " .. passive .. ": " .. tostring(err) end
        end
    end

    -- one dynamic passive carrying the combined multiplier (level * pack + flat/base)
    local q = math.floor(info.mult * 1000000 + 0.5)
    local want = (q > 1000000) and string.format("ZC_ESSDYN_%d", q) or nil
    local prev = dyn[guid]
    if prev and prev ~= want then
        local ok, err = pcall(function() Osi.RemovePassive(guid, prev) end)
        if not ok then errs[#errs + 1] = "RemovePassive " .. prev .. ": " .. tostring(err) end
        dyn[guid] = nil
        writeMap("dynpassive", dyn)
    end
    if want then
        local mult = q / 1000000
        local okc, cerr = ensureDynStat(want, mult)
        if not okc then
            errs[#errs + 1] = "Stats.Create " .. want .. ": " .. tostring(cerr)
        else
            local has, hErr = hasPassive(guid, want)
            if hErr then
                errs[#errs + 1] = "HasPassive " .. want .. ": " .. tostring(hErr)
            elseif not has then
                local ok, err = pcall(function() Osi.AddPassive(guid, want) end)
                if not ok then errs[#errs + 1] = "AddPassive " .. want .. ": " .. tostring(err) end
            end
            if dyn[guid] ~= want then
                dyn[guid] = want
                writeMap("dynpassive", dyn)
            end
        end
    end
    local hv = want and hasPassive(guid, want) or false
    local state = string.format("%s|%.2f|%.2f|%.2f|%d|%s", tostring(want), info.levelMult,
        info.packMult, info.mult, info.flat, tostring(hv))
    if lastDynLog[guid] ~= state then
        lastDynLog[guid] = state
        log(string.format(
            "carry dyn %s: passive=%s str=%s base=%s L=%.2f P=%.2f flat=%dkg M=%.6f applied=%s",
            tostring(guid), tostring(want), tostring(info.str), tostring(info.base),
            info.levelMult, info.packMult, info.flat, info.mult, tostring(hv)))
    end
    return errs
end

local function recomputeAll()
    local essences = readMap("essences")
    local dyn = readMap("dynpassive")
    local targets, seen = getParty(), {}
    for _, g in ipairs(targets) do seen[g:lower()] = true end
    for g in pairs(essences) do
        if type(g) == "string" and g ~= "" and not seen[g:lower()] then
            seen[g:lower()] = true
            targets[#targets + 1] = g
        end
    end
    for _, guid in ipairs(targets) do
        local ok, errs = pcall(reconcile, guid, essences, true, dyn)
        if not ok then
            logThrottled("fail:" .. tostring(guid),
                "reconcile " .. tostring(guid) .. " failed: " .. tostring(errs))
        elseif type(errs) == "table" then
            for _, e in ipairs(errs) do
                logThrottled("err:" .. tostring(guid) .. ":" .. tostring(e),
                    "reconcile " .. tostring(guid) .. " " .. tostring(e))
            end
        end
    end
end

-- ---------------------------------------------------------------------------
-- pack upgrades: OnUse marker status on the source pack -> consume the empty
-- pack + one of each material via Osi.TemplateRemoveFrom, give the result pack
-- via Osi.TemplateAddTo, show a localized notification, recompute passives.
-- ---------------------------------------------------------------------------
local function makeSet(list)
    local s = {}
    if type(list) ~= "table" then return s end
    for _, v in ipairs(list) do s[v] = true end
    return s
end

local function upgradeMsgText(msg)
    if type(msg) ~= "table" then return nil end
    local text = nil
    if msg.handle then
        local ok, v = pcall(function()
            return Ext.Loca.GetTranslatedString(msg.handle, msg.fallback or "")
        end)
        if ok and type(v) == "string" and v ~= "" then text = v end
    end
    if text == nil or text == "" then text = msg.fallback end
    return text
end

local function notifyMsg(char, msg, tag)
    local text = upgradeMsgText(msg)
    if not text then return end
    local ok, err = pcall(function() Osi.ShowNotification(char, text) end)
    if not ok then log("ShowNotification failed (" .. tostring(tag) .. "): " .. tostring(err)) end
    log("notify " .. tostring(char) .. " [" .. tostring(tag) .. "]: " .. tostring(text))
end

local function findRouteMaterials(route, list, exclude)
    local used = {}
    local picks = {}
    for _, slot in ipairs(route.materials or {}) do
        local want = makeSet(slot.stats)
        local pick = nil
        for _, rec in ipairs(list) do
            if rec ~= exclude and not used[rec] and rec.tpl and rec.stats and want[rec.stats] then
                pick = rec
                break
            end
        end
        if not pick then return nil end
        used[pick] = true
        picks[#picks + 1] = pick
    end
    return picks
end

local function processUpgrade(char, status, srcKey)
    local upg = Data.upgrades and Data.upgrades[srcKey]
    if not upg then
        log("upgrade source missing in Data.upgrades: " .. tostring(srcKey))
        return
    end
    local _, _, scanned, _, list = collectItems(char)
    log("upgrade " .. tostring(srcKey) .. " marker=" .. tostring(status) ..
        " char=" .. tostring(char) .. " items=" .. tostring(scanned))

    local statSet = makeSet(upg.sourceStats)
    local rtSet = makeSet(upg.sourceRt)
    local cands = {}
    for _, rec in ipairs(list or {}) do
        local match = (rec.stats ~= nil and statSet[rec.stats] == true) or
                      (rec.tpl ~= nil and rtSet[rec.tpl] == true)
        if match then cands[#cands + 1] = rec end
    end
    if #cands == 0 then
        log("upgrade " .. tostring(srcKey) .. ": no source pack in inventory")
        notifyMsg(char, Data.upgradeMessages and Data.upgradeMessages.noPack, "nopack")
        return
    end

    for _, rec in ipairs(cands) do
        log("upgrade cand: stats=" .. tostring(rec.stats) .. " tpl=" .. tostring(rec.tpl) ..
            " container=" .. tostring(rec.container) .. " empty=" .. tostring(rec.empty) ..
            " [" .. tostring(rec.diag) .. "]")
    end

    local emptyCands = {}
    local tplCount = {}
    for _, rec in ipairs(cands) do
        if rec.tpl then tplCount[rec.tpl] = (tplCount[rec.tpl] or 0) + 1 end
        if rec.empty then emptyCands[#emptyCands + 1] = rec end
    end
    if #emptyCands == 0 then
        log("upgrade " .. tostring(srcKey) .. ": pack not empty (cands=" .. #cands .. ")")
        notifyMsg(char, Data.upgradeMessages and Data.upgradeMessages.notEmpty, "notempty")
        return
    end
    -- Osi.TemplateRemoveFrom selects by template GUID; only remove a pack when
    -- exactly one matching pack of that template exists (no wrong-pack removal).
    local chosen = nil
    for _, rec in ipairs(emptyCands) do
        if rec.tpl and (tplCount[rec.tpl] or 0) == 1 then chosen = rec; break end
    end
    if not chosen then
        log("upgrade " .. tostring(srcKey) .. ": ambiguous identical packs")
        notifyMsg(char, Data.upgradeMessages and Data.upgradeMessages.ambiguous, "ambiguous")
        return
    end

    local route, picks = nil, nil
    for _, r in ipairs(upg.routes or {}) do
        local p = findRouteMaterials(r, list or {}, chosen)
        if p then route, picks = r, p; break end
    end
    if not route then
        log("upgrade " .. tostring(srcKey) .. ": ingredients missing")
        notifyMsg(char, upg.need, "need")
        return
    end

    local r1ok, r1err = pcall(function() Osi.TemplateRemoveFrom(chosen.tpl, char, 1) end)
    if not r1ok then log("TemplateRemoveFrom(pack " .. tostring(chosen.tpl) .. ") failed: " .. tostring(r1err)) end
    for _, pick in ipairs(picks) do
        local rmok, rmerr = pcall(function() Osi.TemplateRemoveFrom(pick.tpl, char, 1) end)
        if not rmok then
            log("TemplateRemoveFrom(material " .. tostring(pick.tpl) .. ") failed: " .. tostring(rmerr))
        end
    end
    local aok, aerr = pcall(function() Osi.TemplateAddTo(route.resultRt, char, 1, 1) end)
    if not aok then
        log("upgrade " .. tostring(srcKey) .. ": TemplateAddTo(" .. tostring(route.resultRt) ..
            ") failed: " .. tostring(aerr))
        return
    end
    log("upgrade ok: " .. tostring(srcKey) .. " -> " .. tostring(route.result) ..
        " route=" .. tostring(route.key) .. " pack=" .. tostring(chosen.tpl) ..
        " materials=" .. tostring(#picks) .. " char=" .. tostring(char))
    notifyMsg(char, route.ok, "ok:" .. tostring(route.key))
    local cok, cerr = pcall(recomputeAll)
    if not cok then log("upgrade recompute failed: " .. tostring(cerr)) end
end

-- ---------------------------------------------------------------------------
-- essence use / pack upgrade: marker status applied -> handle + remove marker
-- ---------------------------------------------------------------------------
local function onStatusApplied(char, status, causee, _)
    char = normGuid(char)
    if not char or type(status) ~= "string" or status == "" then return end
    local key = Data.markerToEssence[status] or Data.markerToEssence[status:upper()]
    if key then
        log("marker status seen: " .. tostring(status) .. " -> " .. char)
        local ok, err = pcall(function()
            local ess = Data.essences[key]
            local essences = readMap("essences")
            local rec = essences[char]
            if not rec then
                rec = {}
                essences[char] = rec
            end
            local prev = rec[key]
            local cnt = 0
            if type(prev) == "number" then cnt = math.floor(prev) elseif prev then cnt = 1 end
            cnt = cnt + 1
            rec[key] = cnt
            writeMap("essences", essences)
            Osi.AddPassive(char, ess.passive)
            pcall(function() Osi.RemoveStatus(char, status) end)
            log("essence applied: " .. key .. " -> " .. tostring(char) .. " count=" .. cnt ..
                " flat=" .. tostring(cnt * (ess.flat or 0)) .. "kg")
            recomputeAll()
        end)
        if not ok then log("StatusApplied(" .. key .. ") failed: " .. tostring(err)) end
        return
    end
    local upgSrc = Data.markerToUpgrade and
        (Data.markerToUpgrade[status] or Data.markerToUpgrade[status:upper()])
    if upgSrc then
        log("upgrade marker status seen: " .. tostring(status) .. " -> " .. char .. " (" .. tostring(upgSrc) .. ")")
        local ok, err = pcall(processUpgrade, char, status, upgSrc)
        if not ok then log("upgrade(" .. tostring(upgSrc) .. ") failed: " .. tostring(err)) end
        local rok, rerr = pcall(function() Osi.RemoveStatus(char, status) end)
        if not rok then
            log("failed to remove upgrade marker " .. tostring(status) .. ": " .. tostring(rerr))
        end
    end
end
Ext.Osiris.RegisterListener("StatusApplied", 4, "after", onStatusApplied)

-- ---------------------------------------------------------------------------
-- deaths -> drops
--   * boss: one-time drop per playthrough (ModVar `drops`)
--   * any other enemy: repeatable mass-drop roll (Data.massDrops, strongest rule
--     first; at most one drop per kill); party members and the host never drop
-- ---------------------------------------------------------------------------
local massDropSeen = {}   -- victim guid -> true (session only; duplicate Died guard)

-- Place a dropped item where the victim died (not teleported into the host's
-- inventory): 1) victim's inventory -> shows up in the corpse loot window;
-- 2) ground at the corpse position (Osi.CreateAt returns the new guid);
-- 3) host inventory as a last resort so a drop is never lost.
-- Returns dest ("corpse" / "ground" / "host") or nil, err.
local function dropItem(rt, victim, host)
    local cok, cerr = pcall(function() Osi.TemplateAddTo(rt, victim, 1, 0) end)
    if cok then return "corpse", nil end
    local pok, px, py, pz = pcall(function() return Osi.GetPosition(victim) end)
    if pok and tonumber(px) and tonumber(py) and tonumber(pz) then
        local gok, gerr = pcall(function()
            Osi.CreateAt(rt, px, py, pz, 0, 0, "", "")
        end)
        if gok then return "ground", nil end
        cerr = tostring(cerr) .. "; ground: " .. tostring(gerr)
    else
        cerr = tostring(cerr) .. "; position unavailable"
    end
    local hok, herr = pcall(function() Osi.TemplateAddTo(rt, host, 1, 1) end)
    if hok then return "host", nil end
    return nil, tostring(cerr) .. "; host: " .. tostring(herr)
end

local function partySet()
    local set = {}
    for _, g in ipairs(getParty()) do set[g:lower()] = true end
    local hok, host = pcall(function() return Osi.GetHostCharacter() end)
    if hok then
        local h = normGuid(host)
        if h then set[h] = true end
    end
    return set
end

local function onDied(victim)
    victim = normGuid(victim)
    if not victim then return end
    local ok, err = pcall(function()
        local tok, tpl = pcall(function() return Osi.GetTemplate(victim) end)
        if not tok or type(tpl) ~= "string" then return end
        tpl = tpl:lower()

        -- 1) one-time boss drop
        local boss = Data.bossDrops[tpl]
        if boss then
            local drops = readMap("drops")
            if drops[boss.key] then return end
            local host = normGuid(Osi.GetHostCharacter())
            if not host then
                log("essence drop postponed, no host character (" .. boss.key .. ")")
                return
            end
            local dest, derr = dropItem(boss.rt, victim, host)
            if not dest then
                log("drop failed (" .. boss.key .. "): " .. tostring(derr))
                return
            end
            drops[boss.key] = true
            writeMap("drops", drops)
            log("boss drop: " .. boss.key .. " (" .. tpl .. ") -> " .. dest .. " " .. tostring(victim))
            return
        end

        -- 2) repeatable mass drops when a regular enemy dies
        if massDropSeen[victim] then return end
        massDropSeen[victim] = true
        local host = normGuid(Osi.GetHostCharacter())
        if not host then return end
        if partySet()[victim] then return end
        local lok, lvl = pcall(function() return Osi.GetLevel(victim) end)
        lvl = (lok and tonumber(lvl)) or 0
        for _, rule in ipairs(Data.massDrops or {}) do
            if lvl >= (rule.minLevel or 0) then
                if math.random() < (rule.chance or 0) then
                    local ess = Data.essences[rule.key]
                    if ess and ess.rt then
                        local dest, derr = dropItem(ess.rt, victim, host)
                        if dest then
                            log("drop: " .. rule.key .. " (" .. tpl .. ", lvl=" .. tostring(lvl) ..
                                ") -> " .. dest .. " " .. tostring(victim))
                        else
                            log("drop failed (" .. rule.key .. "): " .. tostring(derr))
                        end
                    end
                    break
                end
            end
        end
    end)
    if not ok then log("Died handler failed: " .. tostring(err)) end
end
Ext.Osiris.RegisterListener("Died", 1, "after", onDied)

-- ---------------------------------------------------------------------------
-- lifecycle: session load, level start, throttled tick
-- ---------------------------------------------------------------------------
local sessionReady = false
local lastRun = -1000000
local CHECK_INTERVAL_MS = 400

local function safeRecompute(tag)
    local ok, err = pcall(recomputeAll)
    if not ok then logThrottled("recompute:" .. tag, tag .. " error: " .. tostring(err)) end
end

Ext.Events.SessionLoaded:Subscribe(function()
    sessionReady = true
    resetPackTracker()
    local vars = getVars()
    log("session loaded (modvars=" .. (vars and type(vars) or "nil") .. ")")
    safeRecompute("SessionLoaded")
end)

Ext.Osiris.RegisterListener("LevelGameplayStarted", 2, "after", function(level, currentLevel)
    sessionReady = true
    safeRecompute("LevelGameplayStarted")
end)

Ext.Events.Tick:Subscribe(function()
    if not sessionReady then return end
    local now = nowFn()
    if now - lastRun < CHECK_INTERVAL_MS then return end
    lastRun = now
    safeRecompute("tick")
end)

do
    pcall(function() math.randomseed(os.time()) end)
    local vType, fType = "error", "error"
    pcall(function() vType = type(Ext.Vars) end)
    pcall(function() fType = type(Ext.Vars and Ext.Vars.GetModVariables) end)
    log("server script loaded (build=" .. BUILD_TAG .. ", Ext.Vars=" .. vType ..
        ", GetModVariables=" .. fType .. ", massDrops=" .. tostring(#(Data.massDrops or {})) .. ")")
end
