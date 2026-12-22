# ZCarry — тест улучшения рюкзаков через «Использовать» (OnUse) в игре

> Дата: 22.12.2026. Сборка: **`2026-12-21.6-zfcraft`** (актуальная; `dist\ZCarry.pak` — 9 646 000 байт, 111 файлов, md5 `2C45465D2BFFCBB580C9177707279EE6`). Статическая проверка: `python tools\validate.py` → `VALIDATION OK` (7 источников, 13 маршрутов, 7 скрытых статусов-маркеров, 29 RT: 8 паков + 6 капель + 15 ванильных рюкзаков, 115 строк локализации ×2).
> В игре 21.12 проверены: `.1` (overrides/маркеры/уведомления), `.2` (крафты, двойное «Съесть/выпить» у ванильного Backpack, 100% дроп), `.3` (капли в луте трупа — «Всё, заебись»); `.4` — финальная сборка с возвращёнными шансами 5%/10%; `.5` — фикс повторной загрузки сейва в одном запуске (`ensureDynStat`: `Ext.Stats.Get` перед `Ext.Stats.Create`, иначе `A stats object already exists with this name: ZC_ESSDYN_…` и `Ext.Stats.Create returned nil`); ждёт перепроверки пользователем (агент не запускает BG3).
> **Новое в `.6`:** те же улучшения зарегистрированы как 8 бесформенных рецептов на верстаке ZFrame (F7) — отдельный план проверки в `docs/workbench_craft_test.md`. OnUse-путь не менялся; этот документ остаётся планом проверки OnUse (и регресса после `.6`).
> **Шансы массового дропа:** штатные **5%** (DENSE, ур. ≥ 8) и **10%** (MURKY, ур. ≥ 4) возвращены в `.4`; TEMP 100% из `.2`/`.3` снят (см. §5.1).

---

## 0. Что изменилось и что проверено статически

Старый крафт через ванильное «Объединить» (ItemCombos) **удалён**: `Public/ZCarry/Stats/Generated/ItemCombos.txt` больше не генерируется и не лежит в pak. Вместо него — действие **OnUse** на самом рюкзаке:

- На каждом своём рюкзаке-источнике (7: T1–T4, T3-I, T4-I) в RootTemplate `OnUsePeaceActions` → `Action` (`ActionType 7` = Use), `Consume False`, `StatsId = ZC_MARK_UPG_<источник>`.
- На **15 ванильных `OBJ_Backpack`** (overrides в нашем `RootTemplates/`) в `OnUsePeaceActions` **два** `Action`: сначала `ActionType 1` (Open — открыть рюкзак как контейнер), затем `ActionType 7` (Use, `Consume False`, `ZC_MARK_UPG_VANILLA`). В ванили Open наследуется от `BASE_CONT`, а override перекрывает всю цепочку, поэтому Open добавлен явно.
- Свои паки (T1–T4_I) — **не контейнеры** (родитель `BASE_LOOT`, статы `_Loot`): класть внутрь них ничего нельзя, для них пустота выполняется автоматически (`empty=true`).
- ПКМ по **пустому** рюкзаку → «Использовать» (в меню может называться «Съесть/выпить» — это штатная метка `ActionType 7`, пользователь её терпит) применяет скрытый статус-маркер. Lua-обработчик `StatusApplied` (`ZCarry.lua`, `processUpgrade`) проверяет:
  1. у персонажа есть подходящий рюкзак-источник (по stats id или template GUID);
  2. он **пуст**: для контейнера — `Osi.IsInventoryEmpty(uid, 1)` (при ошибке `(uid, 0)`, затем скан `InventoryOwner`); для не-контейнера — да;
  3. его шаблон уникален среди всех найденных рюкзаков-источников (иначе — отказ «ambiguous», чтобы `Osi.TemplateRemoveFrom` не удалил не тот экземпляр);
  4. в инвентаре есть материалы одного из маршрутов (первый подходящий маршрут побеждает).
- При успехе: рюкзак-источник и по одному предмету каждого материала удаляются (`Osi.TemplateRemoveFrom`), выдаётся следующий рюкзак (`Osi.TemplateAddTo`), показывается уведомление (`Osi.ShowNotification`), пересчитываются пассивы. Маркер снимается в любом случае.
- При отказе ничего не расходуется (рюкзак и материалы остаются), показывается локализованное уведомление.
- У T5 и T5-I действия Use нет (это конечные уровни).

Маршруты (13 записей, 7 источников; первый подходящий по порядку):

| Источник (stats id) | Материалы (stats id) | Результат (stats id) | Бонус |
|---|---|---|---|
| `OBJ_Backpack` (любой из 15 ванильных) | `OBJ_Rope` **или** `OBJ_Rope_Pier` + `ALCH_Ingredient_Part_SpiderGland` | `OBJ_ZC_Pack_T1` | +15% |
| `OBJ_ZC_Pack_T1` | `ALCH_Ingredient_Part_WoodBark` + `OBJ_Crystal_PurpleFluorite_Shard` | `OBJ_ZC_Pack_T2` | +28% |
| `OBJ_ZC_Pack_T2` | `ALCH_Ingredient_Mushroom_ShadowrootSac` + `ALCH_Ingredient_Loot_DivineBoneShard` | `OBJ_ZC_Pack_T3` | +45% |
| `OBJ_ZC_Pack_T3` | 1) `ALCH_Ingredient_Loot_BehirScales` + `ALCH_Ingredient_Loot_WyvernStinger` → T4; 2) если их нет: `OBJ_InfernalPlate` + `UNI_PUZ_MithralOre` → T3-I | `OBJ_ZC_Pack_T4` / `OBJ_ZC_Pack_T3_I` | +65% / +155% |
| `OBJ_ZC_Pack_T4` | `ALCH_Ingredient_Loot_XornScales` + `ALCH_Ingredient_Loot_CloudGiantFinger` | `OBJ_ZC_Pack_T5` | +90% |
| `OBJ_ZC_Pack_T3_I` | `OBJ_InfernalPlate_B` + `GLO_SoulCoin` | `OBJ_ZC_Pack_T4_I` | +185% |
| `OBJ_ZC_Pack_T4_I` | любая одна из 6 `QUEST_HAG_HagHair_<Ability>` + `ALCH_Ingredient_Loot_DivineBoneShard` | `OBJ_ZC_Pack_T5_I` | +215% |

Проверено статически (`tools/validate.py`):
- 29 RT `.lsx` → в pak 29 `.lsf`; у 8 наших паков и 6 капель — как раньше; у 15 ванильных рюкзаков — overrides с verbatim-шаблоном из `tools/vanilla_backpacks.json` и внедрённым `OnUsePeaceActions` (`validate.py` парсит XML и ждёт у каждого override действия `[('1', None, None), ('7', ZC_MARK_UPG_VANILLA, 'False')]`).
- `Consume False` у 7 паков-источников и 15 ванильных overrides; `Consume True` у 6 капель; у T5/T5-I `OnUsePeaceActions` нет.
- В `Status_BOOST.txt` 13 статусов: 6 маркеров капель + 7 `ZC_MARK_UPG_*` (скрытые BOOST, `StackId` = имя).
- `ZCarry_Data.lua`: `Data.upgrades` (7 источников, 13 маршрутов, 21 сообщение need/ok), `Data.markerToUpgrade` (7), `Data.upgradeMessages` (3); все 23 handle есть в EN и RU локализации. `Data.massDrops`: DENSE (≥8 ур., `chance = 0.0500`) и MURKY (≥4 ур., `chance = 0.1000`).
- `ItemCombos.txt` в pak отсутствует.
- Пак: `dist\ZCarry.pak` — **9 646 000 байт**, 111 файлов, md5 `2C45465D2BFFCBB580C9177707279EE6` (собран 22.12, сборка `2026-12-21.6-zfcraft`; добавлен `Server/ZCarry_Craft.lua` с 8 рецептами ZFrame), установлен в `Mods\ZCarry.pak` (== dist, md5 совпадает).

**Результаты проверки в игре (сборки `.1`/`.2`/`.3`, 21.12, пользователь):**
- ✅ (`.1`) 15 overrides перекрывают ванильные RT; `StatusApplied` приходит по маркеру; `Osi.ShowNotification` + `Ext.Loca.GetTranslatedString` показывают RU-текст (`[notempty]: Рюкзак должен быть пуст перед улучшением.`).
- ✅ (`.2`) Крафты/улучшения проходят (`IsInventoryEmpty` + `TemplateRemoveFrom`/`TemplateAddTo` работают) — «победа в целом».
- ✅ (`.2`) У ванильного Backpack в ПКМ два пункта «Съесть/выпить»: 1-й = Open (открывает рюкзак), 2-й = крафт T1 (`ActionType 7`); пользователь: «заебок, терпимо».
- ✅ (`.2`) TEMP 100% массовый дроп работает (консольный `SCL_ShadowCursed_Goblins_Male_Melee`): lvl 8 → DENSE, lvl 5 → MURKY, lvl 3 → ничего.
- ⚠️ (`.2`) Капля падала в инвентарь хоста — пользователь: «Разве оно не должно в луте быть, а не в моём инвентаре???» → в `.3` дроп перенесён в инвентарь трупа (окно лута).
- ✅ (`.3`) Дроп в лут трупа подтверждён: капли «Мутная капля» и «Плотная капля» видны в окне лута трупа («Гоблин-драчун»), пользователь: «Всё, заебись».

**Финальная сборка `.5` (сделано) и что остаётся проверить:**
1. TEMP 100% снят: `MASS_DROPS` в `tools/gen_content.py` → `0.05` (DENSE, ур. ≥ 8) и `0.10` (MURKY, ур. ≥ 4); `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`; `BUILD_TAG` → `2026-12-21.5-reload`. Сборка: 9 642 207 байт, md5 `BEE8C8449940D8C1756027397B0DBDC8`, установлена в `Mods\ZCarry.pak` (== dist).
2. Место дропа (`.3`, работает): `dropItem(rt, victim, host)` — (1) `Osi.TemplateAddTo(rt, victim, 1, 0)` → лут трупа (`corpse`); (2) fallback `CreateAt` на землю у трупа (`ground`); (3) fallback инвентарь хоста (`host`). Так же для боссовых капель. В логе: `drop: DENSE (<template>, lvl=8) -> corpse <victimGuid>`.
3. **Осталось проверить:** полный прогон сценариев A/B и негативных проверок (нехватка материалов, непустой ванильный Backpack, дубликаты, T3 при обоих наборах материалов); штатные шансы 5%/10% отдельно в игре не перепроверялись (менялись только константы `chance`).
4. У своих паков T1–T4_I (не контейнеры) пустота всегда `empty=true` — негативный тест «рюкзак не пуст» на них технически невозможен (класть внутрь нечего); он имеет смысл только для ванильного Backpack.
5. **Повторная загрузка сейва в одном запуске (`.5`):** загрузить сейв, затем загрузить другой/тот же сейв ещё раз без выхода из игры; в `ZCarry.log` не должно быть `already exists`, `Ext.Stats.Create returned nil`, `reconcile … Stats.Create`; строка `carry dyn … applied=true` должна быть после каждой загрузки и переносимый вес работать.
---

## 1. Установка нового pak

Игра должна быть **закрыта** (пока запущена — файл занят).

```powershell
# 1) проверить, что игра не запущена (команда должна ничего не вывести)
Get-Process -Name bg3 -ErrorAction SilentlyContinue

# 2) скопировать новый pak
$dst = Join-Path $env:LOCALAPPDATA "Larian Studios\Baldur's Gate 3\Mods\ZCarry.pak"
Copy-Item -LiteralPath 'D:\WORK\vibe\mods\bg3\ZCarry\dist\ZCarry.pak' -Destination $dst -Force

# 3) проверить размер и md5
(Get-Item -LiteralPath $dst).Length                                  # 9646000
(Get-FileHash -LiteralPath $dst -Algorithm MD5).Hash                 # 2C45465D2BFFCBB580C9177707279EE6
```

Альтернатива: `python tools\build.py --no-gen --install`.

---

## 2. Подготовка к тесту

1. Запустить игру, загрузить сейв (лучше отдельное сохранение или предварительно сделать копию сейва — см. «Откат» в конце).
2. Консоль Script Extender: в `ScriptExtenderSettings.json` должно быть `"CreateConsole": true`; в игре нажать **Enter** — включается режим ввода команд (лог в этот момент не выводится). Вводить Lua-строки, после каждой — Enter. Выход из режима консоли — `exit`. По умолчанию контекст `server` (он и нужен).
3. Каждая команда ниже — **одна строка целиком**: скопировать и вставить в консоль, нажать Enter.
4. Спавн предмета: `Osi.TemplateAddTo("<RT GUID>", Osi.GetHostCharacter(), 1, 1)` — в первом аргументе именно **RootTemplate GUID**, а не stats id.

### Хелпер спавна (ввести один раз)

```lua
give = function(...) for _, g in ipairs({...}) do Osi.TemplateAddTo(g, Osi.GetHostCharacter(), 1, 1) end end
```

Дальше вместо трёх строк можно писать `give("guid1", "guid2", "guid3")`.

### Диагностика до теста

```lua
Ext.Utils.Print("stats: " .. tostring(Ext.Stats.Get("OBJ_ZC_Pack_T1") ~= nil) .. " / " .. tostring(Ext.Stats.Get("OBJ_ZC_Pack_T5_I") ~= nil) .. " / " .. tostring(Ext.Stats.Get("ZC_DYN_BASE") ~= nil))
```
Ожидается: `stats: true / true / true`.

```lua
Ext.Utils.Print("markers: " .. tostring(Ext.Stats.Get("ZC_MARK_UPG_VANILLA") ~= nil) .. " / " .. tostring(Ext.Stats.Get("ZC_MARK_UPG_T1") ~= nil) .. " / " .. tostring(Ext.Stats.Get("ZC_MARK_UPG_T4_I") ~= nil))
```
Ожидается: `markers: true / true / true`.

```lua
Ext.Utils.Print("rt T1: " .. tostring(Ext.Template.GetTemplate("cd06f6b8-92d2-585e-930e-015114653fcf") ~= nil) .. " / vanilla override: " .. tostring(Ext.Template.GetTemplate("47805d79-88f1-4933-86eb-f78f67cbc33f") ~= nil))
```
Ожидается: `rt T1: true / vanilla override: true`.

```lua
local n = 0; for _, c in ipairs(Ext.Stats.ItemCombo.GetAll()) do if tostring(c.Name):find("^ZC_Combo_") then n = n + 1 end end; Ext.Utils.Print("ZC combos (expect 0): " .. n)
```
Ожидается: `ZC combos (expect 0): 0` (старый ItemCombos удалён; если не 0 — установлен старый pak, закрыть игру и повторить копирование из §1).

Дамп stats id предметов в инвентаре хоста (для проверки, что заспавнилось именно то, что нужно):

```lua
local e = Ext.Entity.Get(Osi.GetHostCharacter()); for _, inv in pairs(e.InventoryOwner.Inventories) do for _, slot in pairs(inv.InventoryContainer.Items) do local it = slot.Item; if it then Ext.Utils.Print("inv: " .. tostring(it.Data.StatsId)) end end end
```

---

## 3. Таблицы

### 3.1. Ингредиенты: stats id → RT GUID для спавна

| RU / EN | stats id | RT GUID (спавн) | Примечание |
|---|---|---|---|
| Рюкзак / Backpack | `OBJ_Backpack` | `47805d79-88f1-4933-86eb-f78f67cbc33f` | `LOOT_GEN_Backpack_A_Posed_A`; подойдёт любой из 15 RT с `Stats=OBJ_Backpack` (все 15 перекрыты модом) |
| Веревка / Rope | `OBJ_Rope` | `df2f61bb-be7c-48d0-a9fd-1bfe8d5be73a` | `DEC_HAR_Pier_Rope_A` (`Stats=OBJ_Rope`); альт. `5d5dcb6d-ac4c-4434-bbd4-ccdcb7dfe3e5` (`PUZ_GEN_Rope_A_3H_A`, тоже `Stats=OBJ_Rope`) |
| Веревка / Rope | `OBJ_Rope_Pier` | `63400c5f-cc10-4009-8d8f-b01dbb47060a` | `TOOL_Rope_A` (`Stats=OBJ_Rope_Pier`) — это `RootTemplate` из статов `OBJ_Rope` |
| Паутинная железа / Silk Gland | `ALCH_Ingredient_Part_SpiderGland` | `1db12e7c-e88b-4151-af11-4e2010ef319d` | |
| Древесная кора / Wood Bark | `ALCH_Ingredient_Part_WoodBark` | `2daaea29-7606-4f81-8d83-7285a2948bb1` | |
| Осколок фиолетового флюорита / Purple Fluorite Shard | `OBJ_Crystal_PurpleFluorite_Shard` | `fef1900a-402c-455f-8c63-87bdaedac6d7` | |
| Мешочек тенекорня / Shadowroot Sac | `ALCH_Ingredient_Mushroom_ShadowrootSac` | `44eaf801-ed52-4322-ae70-31258dd93c82` | |
| Осколок божественной кости / Divine Bone Shard | `ALCH_Ingredient_Loot_DivineBoneShard` | `8f7f7240-0218-4aa9-b849-bc2f57e21b5e` | |
| Чешуя бехира / Behir Scales | `ALCH_Ingredient_Loot_BehirScales` | `0970e30e-f26a-4050-9f48-13923163d7b9` | |
| Жало виверны / Wyvern Stinger | `ALCH_Ingredient_Loot_WyvernStinger` | `a8231611-b876-4ef8-8166-12680f014349` | |
| Чешуя зорна / Xorn Scales | `ALCH_Ingredient_Loot_XornScales` | `7a8e6286-82f8-47f8-a576-b91996542a39` | |
| Палец облачного великана / Cloud Giant Finger | `ALCH_Ingredient_Loot_CloudGiantFinger` | `c9f4a4f1-7d4e-4958-bc7a-bd7d5dfbd161` | |
| Адское железо / Infernal Iron | `OBJ_InfernalPlate` | `6242490e-42c9-49f0-bc3b-4e7ec11c0fe7` | |
| Мифрильная руда / Mithral Ore | `UNI_PUZ_MithralOre` | `f65292f7-a930-48a3-a803-914da4781056` | |
| Обогащенное адское железо / Enriched Infernal Iron | `OBJ_InfernalPlate_B` | `4a1dec56-1b6d-4faa-8bfb-719a0efd3f9e` | |
| Монета души / Soul Coin | `GLO_SoulCoin` | `8c68e68d-96d4-45d6-804c-5f31ac948ff3` | |
| Волосы тетушки Этель (Сила) / Auntie Ethel's Hair (STR) | `QUEST_HAG_HagHair_Strength` | `8f6b0c08-d1b1-4ae7-ade2-da3c679ce323` | RT с явным `Stats=QUEST_HAG_HagHair_Strength` |
| Волосы тетушки Этель (Телосложение) / … (CON) | `QUEST_HAG_HagHair_Constitution` | `d16922ba-a36b-4015-8072-27610821fb53` | RT без `Stats`, stats по обратной привязке |
| Волосы тетушки Этель (Ловкость) / … (DEX) | `QUEST_HAG_HagHair_Dexterity` | `7e3afbf6-4e1a-444e-826d-f8e0e0a8308f` | RT без `Stats`, stats по обратной привязке |
| Волосы тетушки Этель (Интеллект) / … (INT) | `QUEST_HAG_HagHair_Intelligence` | `9abbab89-d29f-47c0-9ffe-f12018dd83d9` | RT без `Stats`, stats по обратной привязке |
| Волосы тетушки Этель (Мудрость) / … (WIS) | `QUEST_HAG_HagHair_Wisdom` | `de2c9582-fab5-4d5e-9a81-44d67af6a681` | RT без `Stats`, stats по обратной привязке |
| Волосы тетушки Этель (Харизма) / … (CHA) | `QUEST_HAG_HagHair_Charisma` | `eec5de82-c988-40e6-8f10-474d5675c550` | RT без `Stats`, stats по обратной привязке |

### 3.2. Наши рюкзаки (RT GUID для спавна/проверки)

| stats id | RT GUID | Название RU / EN | Пассив | Множитель |
|---|---|---|---|---|
| `OBJ_ZC_Pack_T1` | `cd06f6b8-92d2-585e-930e-015114653fcf` | Латаная котомка / Patched Haversack | `ZC_PACK_T1` | ×1.15 (+15%) |
| `OBJ_ZC_Pack_T2` | `8ad5bc9e-26ec-5d1d-ab1e-6bfda484f390` | Кристальная котомка / Crystalbound Haversack | `ZC_PACK_T2` | ×1.28 (+28%) |
| `OBJ_ZC_Pack_T3` | `4aafa669-f7c3-5225-a512-a35b1fd33c74` | Костяная котомка / Bonebound Haversack | `ZC_PACK_T3` | ×1.45 (+45%) |
| `OBJ_ZC_Pack_T4` | `9050d30b-a77c-5b63-ad2a-c203ef6a9246` | Чешуйчатый вьюк / Scaled Haversack | `ZC_PACK_T4` | ×1.65 (+65%) |
| `OBJ_ZC_Pack_T5` | `ea8b83e0-e6d6-50a2-b422-40f3fc26bbdd` | Вьюк титана / Titan's Haversack | `ZC_PACK_T5` | ×1.90 (+90%) |
| `OBJ_ZC_Pack_T3_I` | `38ec1cfa-0bd2-5efa-bce8-08de95f46b48` | Сбруя Обугленного / Harness of the Scorched | `ZC_PACK_T3_I` | ×2.55 (+155%) |
| `OBJ_ZC_Pack_T4_I` | `f86899d8-f6f5-5668-bf79-7f4e02c771bb` | Хребет из обогащённого железа / Enriched Iron Spine | `ZC_PACK_T4_I` | ×2.85 (+185%) |
| `OBJ_ZC_Pack_T5_I` | `77ddc500-e0f1-5c5b-9421-a049cd8152f3` | Прядь ведьмы / Witch's Braid | `ZC_PACK_T5_I` | ×3.15 (+215%) |

### 3.3. Как улучшать в игре

1. Рюкзак-источник должен лежать в инвентаре персонажа и быть **пустым** (все предметы из него выложить). Свои паки T1–T4_I — не контейнеры (внутрь ничего не положить), для них шаг «выложить» не нужен. Ванильный Backpack — контейнер: перед улучшением он должен быть пуст.
2. Материалы (по одному предмету каждого) должны лежать в инвентаре **того же** персонажа.
3. ПКМ по рюкзаку-источнику → **«Использовать» (Use)**. В русском UI этот пункт для `ActionType 7` может называться **«Съесть/выпить»** — это ожидаемо (пользователь: «терпимо»). У ванильного Backpack в ПКМ должны быть **два** пункта: «Открыть» (контейнер) и «Использовать»/«Съесть/выпить» (улучшение).
4. Должно появиться уведомление «Улучшено: <название>» / `Upgraded: <name>.`, рюкзак-источник и материалы исчезнуть, в инвентаре появиться новый рюкзак.

Если чего-то не хватает — уведомление «Недостаточно ингредиентов. Нужно: …» (`Not enough ingredients. Need …`), ничего не расходуется. Если рюкзак не пуст — «Рюкзак должен быть пуст перед улучшением.» (`Empty the pack before upgrading it.`). Если в инвентаре несколько одинаковых рюкзаков одного шаблона — «Найдено несколько одинаковых рюкзаков — оставьте один для улучшения.» (`Several identical packs found; keep only one before upgrading.`).

> Проверить описания: в тултипе рюкзака должны быть строки «Получение: ПКМ по пустому … → «Использовать», имея …» и «Улучшение: ПКМ → «Использовать» эту пустую …» (EN: `Obtained: right-click Use …` / `Upgrade: right-click Use …`). У T5 и T5-I строки «Улучшение» нет.

---

## 4. Сценарий A — обычная цепочка: ванильный рюкзак → T1 → T5

Для каждого шага: выполнить `give(...)`, положить рюкзак-источник отдельно (убедиться, что он пуст), ПКМ → «Использовать», проверить результат.

**A1. Ванильный рюкзак → T1 (вариант с `OBJ_Rope`)**
```lua
give("47805d79-88f1-4933-86eb-f78f67cbc33f", "df2f61bb-be7c-48d0-a9fd-1bfe8d5be73a", "1db12e7c-e88b-4151-af11-4e2010ef319d")
```
- **Сначала проверить «Открыть»:** ПКМ по ванильному Backpack → должны быть видны и «Открыть», и «Использовать»/«Съесть/выпить»; «Открыть» должно открывать рюкзак как контейнер (в сборке `.1` «Открыть» пропало — в `.2` добавлен `ActionType 1`). Записать, что показало меню.
- Затем ПКМ → «Использовать» по **пустому** ванильному Backpack.
- Ожидается: **Латаная котомка** (`OBJ_ZC_Pack_T1`), Backpack + Верёвка + Паутинная железа исчезли.

**A2. Ванильный рюкзак → T1 (вариант с `OBJ_Rope_Pier`)**
```lua
give("47805d79-88f1-4933-86eb-f78f67cbc33f", "63400c5f-cc10-4009-8d8f-b01dbb47060a", "1db12e7c-e88b-4151-af11-4e2010ef319d")
```
- Ожидается: вторая **Латаная котомка** — проверяет второй stats id верёвки.
- Если у ванильного рюкзака нет пункта «Использовать»/«Съесть/выпить» или не работает «Открыть» — см. п. 2 «Что исправлено в `.2`»; дальнейшие шаги можно начать с выдачи T1 консолью (`give("cd06f6b8-92d2-585e-930e-015114653fcf")`).

**A3. T1 → T2**
```lua
give("2daaea29-7606-4f81-8d83-7285a2948bb1", "fef1900a-402c-455f-8c63-87bdaedac6d7")
```
- ПКМ → «Использовать» по пустой Латаной котомке.
- Ожидается: **Кристальная котомка** (`OBJ_ZC_Pack_T2`).

**A4. T2 → T3**
```lua
give("44eaf801-ed52-4322-ae70-31258dd93c82", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
- Ожидается: **Костяная котомка** (`OBJ_ZC_Pack_T3`).

**A5. T3 → T4**
```lua
give("0970e30e-f26a-4050-9f48-13923163d7b9", "a8231611-b876-4ef8-8166-12680f014349")
```
- Ожидается: **Чешуйчатый вьюк** (`OBJ_ZC_Pack_T4`).

**A6. T4 → T5**
```lua
give("7a8e6286-82f8-47f8-a576-b91996542a39", "c9f4a4f1-7d4e-4958-bc7a-bd7d5dfbd161")
```
- Ожидается: **Вьюк титана** (`OBJ_ZC_Pack_T5`).
- У T5 пункта «Использовать» для улучшения быть не должно (только обычное использование контейнера).

---

## 5. Сценарий B — инфернальная ветка T3-I → T5-I

Можно продолжать на том же сейве. T3 для старта проще выдать консолью (`give("4aafa669-f7c3-5225-a512-a35b1fd33c74")`).

**B1. T3 → T3-I (второй маршрут T3, когда нет ингредиентов на T4)**
```lua
give("6242490e-42c9-49f0-bc3b-4e7ec11c0fe7", "f65292f7-a930-48a3-a803-914da4781056")
```
- ПКМ → «Использовать» по пустой Костяной котомке (ингредиентов T4 — чешуи бехира и жала виверны — в инвентаре быть не должно).
- Ожидается: **Сбруя Обугленного** (`OBJ_ZC_Pack_T3_I`), бонус +155% (`P=2.55` в логе).

**B2. T3-I → T4-I**
```lua
give("4a1dec56-1b6d-4faa-8bfb-719a0efd3f9e", "8c68e68d-96d4-45d6-804c-5f31ac948ff3")
```
- Ожидается: **Хребет из обогащённого железа** (`OBJ_ZC_Pack_T4_I`), бонус +185% (`P=2.85`).

**B3. T4-I → T5-I, волосы Силы**
```lua
give("f86899d8-f6f5-5668-bf79-7f4e02c771bb", "8f6b0c08-d1b1-4ae7-ade2-da3c679ce323", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
- ПКМ → «Использовать» по пустому Хребту из обогащённого железа.
- Ожидается: **Прядь ведьмы** (`OBJ_ZC_Pack_T5_I`), бонус +215% (`P=3.15`).

**B4–B8. Остальные 5 вариантов волос (CON/DEX/INT/WIS/CHA)**
Для каждого: выдать T4-I + волосы нужного варианта + Осколок божественной кости, нажать «Использовать» на пустом T4-I → должна получиться **Прядь ведьмы**.

```lua
give("f86899d8-f6f5-5668-bf79-7f4e02c771bb", "d16922ba-a36b-4015-8072-27610821fb53", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
```lua
give("f86899d8-f6f5-5668-bf79-7f4e02c771bb", "7e3afbf6-4e1a-444e-826d-f8e0e0a8308f", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
```lua
give("f86899d8-f6f5-5668-bf79-7f4e02c771bb", "9abbab89-d29f-47c0-9ffe-f12018dd83d9", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
```lua
give("f86899d8-f6f5-5668-bf79-7f4e02c771bb", "de2c9582-fab5-4d5e-9a81-44d67af6a681", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
```lua
give("f86899d8-f6f5-5668-bf79-7f4e02c771bb", "eec5de82-c988-40e6-8f10-474d5675c550", "8f7f7240-0218-4aa9-b849-bc2f57e21b5e")
```
- Нюанс: у 5 вариантов кроме Силы RT не содержит `Stats`, stats определяется обратной привязкой `RootTemplate` → `QUEST_HAG_HagHair_<Ability>`. Проверить дампом инвентаря (§2): после спавна в дампе должен быть `inv: QUEST_HAG_HagHair_<Ability>`. Если консольный спавн даёт другой stats id — волосы всё равно можно проверить настоящими, выданными Этель.

### 5.1. Массовый дроп эссенций — штатные шансы 5% / 10%

> 21.12 для теста места дропа шансы временно поднимались до 100% (`.2`/`.3`). После подтверждения (`.3`, капли в луте трупа) в финальной `.4` возвращены штатные `0.05` (DENSE) и `0.10` (MURKY) в `MASS_DROPS` (`tools/gen_content.py`); `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`.

Правила:
- Дроп бросается при смерти **не-босса** и не члена партии/хоста (`onDied` → `Data.massDrops`), **максимум одна капля за смерть**; правила идут от сильного к слабому.
- Жертва ур. **≥ 8** → DENSE (Плотная, +2 кг), шанс **5%**; ур. **4–7** → MURKY (Мутная, +1 кг), шанс **10%**; ур. **< 4** → ничего. При ур. ≥ 8 сначала бросается DENSE (5%), затем MURKY (10% от оставшегося).
- Боссы (Phase Spider Matriarch, Grym, Ketheric/Apostle of Myrkul, Raphael) — свои разовые капли в `ModVars.drops`, без изменений.
- **Куда падает (`.3`, проверено):** `dropItem(rt, victim, host)` — сначала в инвентарь жертвы (`Osi.TemplateAddTo(rt, victim, 1, 0)`) → капля в **окне лута трупа** (`corpse`); если не вышло — на землю у трупа (`Osi.GetPosition(victim)` + `Osi.CreateAt(rt, x, y, z, 0, 0, "", "")`, `ground`); если и это не вышло — в инвентарь хоста (`Osi.TemplateAddTo(rt, host, 1, 1)`, `host`). Так же для боссовых капель. Капля — предмет `ZC_Essence_Dense`/`ZC_Essence_Murky`; при Use расходуется (`Consume True`), даёт постоянный пассив `ZC_ESS_*` и +кг.

Как проверить в игре:
1. Загрузить сейв с не-боссовыми врагами ур. ≥ 8 и ур. 4–7, либо заспавнить консолью (см. ниже).
2. Убивать врагов ур. ≥ 8 → примерно в 1 из 20 киллов в **луте трупа** выпадает **Плотная капля** (DENSE); в остальных — пусто (изредка может выпасть только MURKY, если не сработал DENSE).
3. Убивать врагов ур. 4–7 → примерно в 1 из 10 киллов в луте трупа выпадает **Мутная капля** (MURKY).
4. Убить врага ур. < 4 → капель нет.
5. Убить босса (если под рукой есть подходящий сейв) → в луте трупа его именная капля (SPIDER/GRYM/KETHERIC/RAPHAEL), без массовой; повторно тот же босс каплю не даёт.
6. В логе после удачного килла искать `drop: DENSE (<template>, lvl=N) -> corpse <victimGuid>` / `drop: MURKY (...)` (для боссов — `boss drop: ... -> corpse <victimGuid>`); при шансах 5%/10% строки появляются редко — это нормально; если в логе `-> ground` — капля на земле у трупа; `-> host` — сработал последний fallback.

**Консольный спавн моба (проверенный сигнатурами мод-скриптов, не 8-арг из старого дампа):** `g = Osi.CreateAt(tpl, x, y, z, 0, 1, "")` — **7 аргументов**, возвращает GUID заспавненного; 8-арг вызов даёт `No function named 'CreateAt' exists that can be called with 8 parameters`. Fallback: `g = Osi.CreateAtObject(tpl, Osi.GetHostCharacter(), 0, 1, "", 0)`. Уровень задаётся `Osi.SetLevel(g, lvl)`, килл — `Osi.ApplyDamage(g, 9999, "Bludgeoning", Osi.GetHostCharacter())`. Шаблон для теста: `f272e75d-4d8a-4109-aa60-97d74da50570` (`SCL_ShadowCursed_Goblins_Male_Melee`); альтернативы: `01483a31-8851-4d2b-a36c-8caadc2d2863`, `55b35e6f-67e5-47f9-824b-ebf20ecd2b4a`.

---

## 6. Негативные проверки (ничего не должно расходоваться)

1. **Не хватает материалов:** выдать только пустой T1 и, скажем, одну Древесную кору (без флюорита), нажать «Использовать» → уведомление «Недостаточно ингредиентов. Нужно: Древесная кора + Осколок фиолетового флюорита.», T1 и кора на месте.
2. **Рюкзак не пуст (только ванильный Backpack):** заспавнить ванильный Backpack (`give("47805d79-88f1-4933-86eb-f78f67cbc33f")`), положить внутрь любой предмет (перетащить), выдать материалы T1 (верёвка + паутинная железа), нажать «Использовать»/«Съесть/выпить» на Backpack → уведомление «Рюкзак должен быть пуст перед улучшением.», ничего не исчезло. Выложить предмет из Backpack → повторное «Использовать» должно сработать. В логе у кандидата будет `upgrade cand: … container=true empty=false [isContainer=1 is1=0 …]`.
   - Свои паки T1–T4_I — не контейнеры (внутрь ничего не положить), для них этот негативный тест невозможен; их пустота всегда `empty=true [not-container]`.
3. **Два одинаковых рюкзака:** выдать два пустых T1 одного RT, выдать материалы T2, нажать «Использовать» → уведомление «Найдено несколько одинаковых рюкзаков — оставьте один для улучшения.», ничего не исчезло. Убрать один T1 → повторное «Использовать» работает.
4. **T3 с обоими наборами материалов:** если в инвентаре одновременно есть и (Бехир + Виверна), и (Адское железо + Мифрил), должен победить первый маршрут → T4 (Чешуйчатый вьюк).

---

## 7. Что проверять после каждого улучшения

1. **Инвентарь:** появился рюкзак с нужным названием и иконкой; рюкзак-источник и материалы исчезли.
2. **Лист персонажа → пассивы:** активен пассив с именем рюкзака (`ZC_PACK_*`) и описанием «Грузоподъёмность увеличена на N%, пока этот рюкзак при вас». При наличии нескольких рюкзаков должен быть активен только один, самый сильный (проверка: положить T1 и T5 — активен `ZC_PACK_T5`; выбросить T5 — активен `ZC_PACK_T1`).
3. **Бонус только у носителя:** переложить рюкзак другому члену партии — пассив и множитель переходят к нему, у прежнего носителя пропадает (в логе `pack carried` / `pack gone`, `carry dyn … P=…`).
4. **Уведомления:** текст на языке игры (RU/EN), без «кракозябр».
5. **Лог** `C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Script Extender\ZCarry.log` (последние строки):
   ```powershell
   Get-Content -Encoding UTF8 "$env:LOCALAPPDATA\Larian Studios\Baldur's Gate 3\Script Extender\ZCarry.log" -Tail 60
   ```
   Ожидаются строки вида:
   - `upgrade marker status seen: ZC_MARK_UPG_T1 -> <guid> (T1)` (у ванильного: `ZC_MARK_UPG_VANILLA ... (VANILLA)`)
   - `upgrade T1 marker=ZC_MARK_UPG_T1 char=<guid> items=…`
   - `upgrade cand: stats=OBJ_ZC_Pack_T1 tpl=<tpl guid> container=false empty=true [not-container]` (для ванильного Backpack: `container=true empty=true [isContainer=1 is1=1 i0=- scan=-]`; для заполненного: `empty=false [isContainer=1 is1=0 …]`)
   - `upgrade ok: T1 -> OBJ_ZC_Pack_T2 route=T2 pack=<tpl guid> materials=2 char=<guid>`
   - `notify <guid> [ok:T2]: Улучшено: Кристальная котомка.` (или EN-текст)
   - `pack carried: OBJ_ZC_Pack_T2 (passive=ZC_PACK_T2, items=…)`
   - `carry dyn <guid>: passive=ZC_ESSDYN_… str=… base=… L=1.20 P=1.28 flat=0kg M=… applied=true`
   - при отказах: `upgrade T1 ... No source pack` / `pack not empty (cands=…)` / `ambiguous identical packs` / `ingredients missing` + `notify … [need]`/`[notempty]`/`[ambiguous]`.
   - при удачном дропе: `drop: DENSE (<template>, lvl=8) -> corpse <victimGuid>` / `drop: MURKY (<template>, lvl=5) -> corpse <victimGuid>` (или `-> ground` / `-> host`, если сработал fallback; для боссов — `boss drop: KEY (<template>) -> corpse <victimGuid>`). При шансах 5%/10% строка появляется редко — это нормально.
6. **Ошибок в логе нет:** искать `failed`, `error`, `attempt to`.
7. **Версия сборки:** при старте/загрузке в логе должна быть строка с `BUILD_TAG` `2026-12-21.6-zfcraft` (если видно `2026-12-21.5-reload`, `2026-12-21.3-onuse`, `.2-onuse` или `.1-onuse` — в игре старый pak, закрыть и переустановить из §1).

---

## 8. Откат и заметки

- Тестовые ингредиенты и рюкзаки выдаются консолью, поэтому реальные уникальные предметы (Мифрильная руда, Адское железо, Обогащённое адское железо, Монеты души, Волосы тети Этель, редкие алхимические ингредиенты) тратить на тест не нужно.
- После теста загрузить сохранение, сделанное до теста (или откатить сейв из резервной копии) — заспавненные предметы и улучшенные рюкзаки останутся только в тестовом сейве.
- Если улучшение не срабатывает:
  - проверить, что установлен pak `A0117332…` (9 646 000 байт, §1), и `ZC combos (expect 0): 0`;
  - есть ли у рюкзака в ПКМ пункт «Использовать»/«Съесть/выпить» (если нет — записать, у какого именно рюкзака: ванильный/наш T1/T3 и т.д.); у ванильного Backpack проверить также «Открыть» и что рюкзак открывается;
  - смотреть `ZCarry.log`: если после нажатия «Использовать» нет строки `upgrade marker status seen` — маркер не применился/не пришёл `StatusApplied`; если есть `no source pack` — не совпал stats/template; если `pack not empty` — смотреть строку `upgrade cand:` (`is1=`, `i0=`, `scan=`, `empty=`): `is1=1` при `empty=false` быть не должно, значит сбой в коде; `is1=0` на пустом рюкзаке — движок считает его непустым (сообщить); `TemplateRemoveFrom(...) failed` — не удалилось; `ShowNotification failed` — уведомление;
  - если у ванильного Backpack в ПКМ **только один** пункт (нет «Открыть» или нет «Использовать») или «Открыть» не открывает рюкзак — записать точный состав меню и поведение; это означает, что движок не показывает/не исполняет оба `Action` из одного `OnUsePeaceActions`, и для vanilla→T1 понадобится другой триггер (например, отдельный стартовый предмет-набор или замена ванильного Backpack на свой контейнер-клон) — обсудить с агентом;
  - прислать агенту последние 40–60 строк `ZCarry.log` и описание, что произошло в игре (какие предметы были в инвентаре, какой пункт меню нажимали, что появилось/исчезло).
- После успешного прохождения теста: отметить в `DESIGN.md` §11 строку 45 (`[~]` → `[x]`) и при необходимости добавить запись в §10/§11. Шансы 5%/10% уже возвращены в финальной сборке `.4` (`MASS_DROPS` в `tools/gen_content.py`, `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`).
