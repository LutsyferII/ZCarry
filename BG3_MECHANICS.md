# BG3: памятка по механикам и API (для модов на данных + BG3SE Lua)

Личная шпаргалка по тому, что уже проверено на практике в ZCarry. Цель — не лезть каждый раз в pak-и и не тратить токены на раскопки.

---

## 1. Окружение и пути

| Что | Где |
|---|---|
| Игра (GOG rip) | `H:\Pirat\Baldurs.Gate.3.GOG.Rip-InsaneRamZes\Baldurs Gate 3\` |
| Запуск | `...\bin\bg3.exe` |
| Консоль SE | `...\bin\ScriptExtenderSettings.json` → `{ "CreateConsole": true }` |
| Моды пользователя | `C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Mods\` |
| Лог мода | `...\Larian Studios\Baldur's Gate 3\Script Extender\ZCarry.log` |
| Наш pak | `...\Larian Studios\Baldur's Gate 3\Mods\ZCarry.pak` (игра должна быть закрыта) |
| Временные референсы | `H:\Temp\opencode\bg3x\` (vanilla stats, loca, lua_scan, lua_check.py и пр.) |

Версия игры на момент работы: 4.1.1.7854485 (Patch 8 HotFix 11), BG3SE API v30.

**Правила работы в этом окружении:**
- PowerShell + многострочный `python -c` не дружит: временные скрипты писать файлами в `H:\Temp\opencode\bg3x`, запускать `python file.py`.
- Кириллица в консоли PowerShell ломается: ставить `$env:PYTHONIOENCODING='utf-8'`, читать файлы через `read` / `Get-Content -Encoding UTF8`.
- Не вываливать в контекст целые `english.tsv`, `russian.tsv`, `*_rt.lsx`, `van_gui_meta.lsx` — только `grep`/Select-String.
- Проект не git.

---

## 2. Грузоподъёмность (carry capacity)

- База: **`40 + 10 × STR` кг** (bg3.wiki + `Shared_Data`: `CarryWeightBase 40`, `CarryWeightPerStr 10000`).
- Порог штрафов: >80% — Encumbered, >93.33% — Heavily Encumbered.
- Множители: `Boosts "CarryCapacityMultiplier(x)"` на пассивках/статусах.
- **Ключевое правило движка:** применяется **только один, самый большой** `CarryCapacityMultiplier`. Бусты не складываются и не перемножаются (исключения вроде Vaprak's Greed + Human Versatility — редкость).
  - Следствие: отдельные пассивки уровня/пака/эссенции дают максимум, а не произведение.
  - Решение ZCarry: один скрытый динамический пассив на персонажа с суммарным множителем
    `M = L × P + F / (40 + 10×STR)`, где `L` — уровень, `P` — лучший надетый/переносимый пак, `F` — сумма плоских кг от эссенций.
    Итог: `(40 + 10×STR) × L × P + F`.
- Strength берётся как итоговая: `Osi.GetAbility(guid, "Strength")` (включая бонусы).
- Уровень: `Osi.GetLevel(guid)`.

---

## 3. Динамические статы и пассивки (BG3SE)

```lua
local stat = Ext.Stats.Create(id, "PassiveData", "ZC_DYN_BASE") -- id, тип, шаблон
stat.Boosts = string.format("CarryCapacityMultiplier(%.6f)", mult)
stat:Sync()                  -- ОБЯЗАТЕЛЬНО после ModuleLoad / Create / изменения
Osi.AddPassive(guid, id)
Osi.RemovePassive(guid, oldId)
```

- Шаблон (`ZC_DYN_BASE`) — обычный `PassiveData` в `Passive.txt` с `Properties "IsHidden"`, без `Boosts`.
- Каждый новый множитель лучше оформлять новым id (`ZC_ESSDYN_<int(M*1e6)>`), а не мутировать существующий стат: строки кэшируются.
- `Ext.Stats.Create`/`SetAttribute` после загрузки модуля пишут предупреждение в консоль SE — это нормально, если вызван `:Sync()`.
- `Osi.HasPassive` / `Osi.AddPassive` / `Osi.RemovePassive` работают, но **`HasPassive` может вернуть 0 в том же тике сразу после `AddPassive`** — состояние обновляется на следующем тике. Не считать это ошибкой.
- Удаление старого динамического пассива и добавление нового в одном тике работает; на следующем тике `HasPassive` подтверждает (`applied=true`).

---

## 4. ModVars (персистентные переменные мода)

```lua
-- регистрировать при загрузке BootstrapServer/BootstrapClient (до загрузки сейва)
Ext.Vars.RegisterModVariable(MOD_UUID, "essences", {
    Server = true, Persistent = true, WriteableOnServer = true,
})

-- GetModVariables возвращает НЕ таблицу, а userdata-прокси (CppObjectMetadata)!
-- Два запрета:
--   1) НЕЛЬЗЯ сравнивать прокси с nil: `vars == nil` / `vars ~= nil` метатаблица
--      прокси превращает в вызов и кидает "attempt to call a nil value". Только
--      проверка истинности: `if vars then ... end` / `if not vars then ... end`.
--      (а также `vars and type(vars) or "nil"`). `type(vars)` безопасен.
--   2) НЕЛЬЗЯ проверять type(vars) == "table" — иначе чтения/записи молча
--      становятся no-op (на этом мы уже обжигались).
local vars = Ext.Vars.GetModVariables(MOD_UUID)   -- или pcall(Ext.Vars.GetModVariables, MOD_UUID)
vars.essences = newTable                  -- прямая запись на верхнем уровне
Ext.Vars.DirtyModVariables(MOD_UUID, "essences")  -- пометить на сохранение/синхронизацию
```

- Индексация/присваивание работают через метатаблицу прокси (`__index`/`__newindex`); `pairs(vars)` тоже работает.
- Мутация вложенных полей (`vars.essences[guid][key] = n`) НЕ помечает переменную dirty — нужно либо переприсвоить верхний уровень (`vars.essences = t`), либо явно `Ext.Vars.DirtyModVariables(MOD_UUID, "essences")`. Надёжный паттерн: прочитать → плоская копия (`readMap`) → мутировать копию → записать верхний уровень (`vars[name] = tbl`) → `DirtyModVariables(uuid, name)`.
- `Ext.Vars.DirtyModVariables(modUuid[, key])` — можно без key (все переменные мода) или с именем; `Ext.Vars.SyncModVariables(modUuid)` — немедленная синхронизация.
- Значения должны быть сериализуемы (простые таблицы/числа/строки/булевы). Таблицы кэшируются как Lua-ссылки до синка/сохранения.
- Персистентны в сейве (флаг `Persistent`, по умолчанию true), переживают перезагрузку.
- В ZCarry: `essences` (`charGuid -> { KEY = count }`, старое `true` = 1), `drops` (одноразовые дропы с боссов), `dynpassive` (`charGuid -> id` динамического пассива).
- Числовые счётчики в ModVar — рабочий способ хранить «стаки» эссенций.
- Исходники BG3SE (для проверки семантики): `BG3Extender/Lua/Libs/Vars.inl`, `BG3Extender/Lua/Shared/Proxies/LuaUserVariableHolder.inl`, `BG3Extender/Extender/Shared/UserVariables.inl`.

---

## 5. События и жизненный цикл Lua

```lua
Ext.Events.SessionLoaded:Subscribe(function() ... end)
Ext.Events.Tick:Subscribe(function() ... end)  -- троттлить вручную (у нас 400 мс)

Ext.Osiris.RegisterListener("StatusApplied", 4, "after", function(char, status, causee, _) ... end)
Ext.Osiris.RegisterListener("Died", 1, "after", function(victim) ... end)
Ext.Osiris.RegisterListener("LevelGameplayStarted", 2, "after", function(level, cur) ... end)
```

- Серверный скрипт подключается через `BootstrapServer.lua` (`Ext.Require("Server/ZCarry.lua")`), проверка `if not Ext.IsServer() then return end`.
- Лог: `Ext.Utils.Print` + `Ext.IO.AppendFile("ZCarry.log", ...)` (файл рядом с `Script Extender`).
- `SessionLoaded` — сброс кэшей Lua (у нас `resetPackTracker`), затем `recomputeAll()`.

---

## 6. Инвентарь и предметы (Entity API)

Проверенные поля (см. `ExtIdeHelpers.lua`, примеры модов в `H:\Temp\opencode\bg3x\lua_scan`):

```lua
local e = Ext.Entity.Get(charGuid)
e.InventoryOwner.Inventories          -- массив инвентарей; итерировать pairs()
e.InventoryOwner.PrimaryInventory     -- основной инвентарь
inv.InventoryContainer.Items          -- table<slot, { Item = EntityHandle }>
slot.Item.Data.StatsId                -- статс-id предмета (канонический)
slot.Item.ServerItem.Stats            -- fallback (может быть нестабилен)
slot.Item.ServerItem.Template.Id      -- GUID корневого шаблона
slot.Item.Uuid.EntityUuid             -- uuid инстанса
slot.Item.InventoryOwner ~= nil       -- предмет является контейнером (сумка/рюкзак)
```

Полезные Osiris-вызовы:
- `Osi.TemplateIsInInventory(rootGuid, charGuid)` — есть ли шаблон у персонажа (вернёт количество/0).
- `Osi.GetTemplate(uuid)` — GUID шаблона по uuid инстанса.
- `Osi.TemplateAddTo(rtGuid, charGuid, 1, 1)` — выдать предмет (удобно для читов в консоли SE).
- `Osi.GetStackAmount(uuid)` — количество в стаке.
- `Osi.GetHostCharacter()` — guid хоста.

**Грабли сканирования инвентаря:**
- `pairs(items)` по `InventoryContainer.Items` может транзиентно не видеть предмет (наблюдали мигание P=1.15 ↔ 1.00 каждый тик). Причины не до конца ясны (`ServerItem`/прокси), поэтому:
  - читать `item.Data.StatsId` (основной), `ServerItem.Stats` (fallback), `ServerItem.Template.Id` / `Osi.GetTemplate`;
  - дублировать проверку через `Osi.TemplateIsInInventory(rt, char)`;
  - **дебаунс**: снимать бонус пака только после N подряд пустых сканов (у нас `PACK_RELEASE_MISSES = 3`, 3 × 400 мс ≈ 1.2 с), а обнаружение применять сразу.
- Не рекурсировать в `item.InventoryOwner` без защиты от циклов по uuid контейнера.
- `Ext.Entity.Get(guid)` — guid приводить к каноническому lowercase 36-символьному виду.

---

## 7. Как работают эссенции в ZCarry

1. RT эссенции: `OnUsePeaceActions` с `ActionType 7` (Use) и `StatsId` = маркер-статус (`ZC_MARK_*`). Статус в `Status_BOOST.txt` — скрытый маркер.
2. Использование → движок накладывает статус → `StatusApplied(char, status, ...)`.
3. Lua: `status -> Data.markerToEssence[status] -> key`; счётчик `rec[key] = count + 1`; `writeMap("essences")`; `Osi.AddPassive(char, ess.passive)`; `Osi.RemoveStatus(char, status)`; `recomputeAll()`.
4. Эссенции дают **плоские кг** (не проценты), каждая повторная порция добавляет столько же; суммируются в `flat = Σ count × flat`. Пассивка эссенции — только для отображения в листе персонажа (`Highlighted`, без `Boosts`).
5. Дроп (`Died`): `Data.bossDrops[tpl]` → разово, `dropItem(rt, victim, host)`, запись в ModVar `drops` (только после успешной выдачи). Иначе — массовый дроп: `Data.massDrops` (правила от сильного к слабому: `{key, minLevel, chance}`), бросок `math.random() < chance` при `Osi.GetLevel(victim) >= minLevel`, максимум одна капля за смерть; партия/хост пропускаются. Рантайм-таблица `massDropSeen` (не персистентна) защищает от повторного `Died`. `dropItem` (сборка `.3`, «в лут, а не в инвентарь»): (1) `Osi.TemplateAddTo(rt, victim, 1, 0)` — в инвентарь трупа (окно лута, `corpse`); (2) при ошибке — `Osi.GetPosition(victim)` + `Osi.CreateAt(rt, px, py, pz, 0, 0, "", "")` — на землю у трупа (`ground`); (3) при ошибке — `Osi.TemplateAddTo(rt, host, 1, 1)` — в инвентарь хоста (`host`). Лог: `drop: KEY (tpl, lvl=N) -> corpse|ground|host <victimGuid>`; `boss drop: KEY (tpl) -> corpse|ground|host <victimGuid>`; при полном провале — `drop failed (KEY): err`.

---

## 8. Форматы контента

### Stats (`Public/<Mod>/Stats/Generated/Data/*.txt`)
- `Object.txt`: `new entry "OBJ_X"` / `type "Object"` / `using "_Loot"` (или `_Consumable`), `data "RootTemplate" "<guid>"`, `Rarity`, `Weight`, `ValueOverride`, `InventoryTab` (`Misc`/`Consumable`), `MinAmount/MaxAmount "1"`. Эссенциям нужны `OnUsePeaceActions`/`Tooltip`.
- `Passive.txt`: `PassiveData`, `DisplayName`/`Description` (`Handle;1`), `Icon`, `Properties` (`Highlighted` / `IsHidden`), `Boosts`.
- `Status_BOOST.txt`: маркеры (`StatusData`, `StatusProperty` и т.п. — по существующим 4 маркерам).
- *(Combine/ItemCombos — исследование 20.12, в ZCarry не используется с 21.12; см. §13 как историю)* `ItemCombos.txt`: `ItemCombination` + `ItemCombinationResult`; `Object 1..N`; ванильный Combine фактически рассчитан на 2 ингредиента + 1 результат (даже «3-ингредиентные» эталоны в игре не дали «Объединить»).
- **Улучшения ZCarry (21.12):** `ItemCombos.txt` удалён; вместо него `OnUsePeaceActions` (`ActionType 7`, `Consume False`, `StatsId = ZC_MARK_UPG_*`) на паках-источниках + Lua (`processUpgrade`), см. §14.
- `Status_BOOST.txt` — 13 статусов: 6 маркеров эссенций (`Consume True`) + 7 маркеров улучшений `ZC_MARK_UPG_*` (`Consume False`); все скрытые `BOOST` без `Boosts`.

### RootTemplates (`Public/<Mod>/RootTemplates/<Name>_<guid>.lsx`)
- Имя файла = `<Name>_<MapKey guid>.lsx`.
- `ParentTemplateId BASE_LOOT`, `Tooltip uint8 2`, `Type "item"`, `Stats`, `Icon`, `MapKey` (guid), `DisplayName`/`Description` (handle).
- Опционально (вид на земле, см. §9): `VisualTemplate` (GUID из `VisualBank`), `PhysicsTemplate` (GUID коллизии), `Scale` (float; в LSX — с десятичной запятой). Без `VisualTemplate` движок показывает куб-заглушку.
- `Osi.GetTemplate(uuid)` возвращает `MapKey` (guid), а не `Name`.
- Конвертация `.lsx -> .lsf`: `dotnet tools\PakTool\...\PakTool.dll lsx2lsf in.lsx out.lsf`; версия в `.lsx` должна быть `VerBG3Patch3` (LSON v7), иначе игра может не съесть.

### Локализация
- Исходники `tools/loca/en.tsv`, `ru.tsv` (ключ `Handle` → текст; формат генерит `gen_content.py`), собираются PakTool `loca-build` в `Localization/English/ZCarry.loca` и `.../Russian/ZCarry.loca`.
- Handle в статах пишется как `h<guid>;1`.

---

## 9. Иконки и тултипы

### Атлас (инвентарь, скиллы, пассивки)
- `Public/<Mod>/GUI/Icons_<Mod>.lsx` (`TextureAtlasInfo` + `IconUVList`, `MapKey` = имя иконки, `U1/U2/V1/V2`) + `Public/<Mod>/Assets/Textures/Icons/<Atlas>.dds`.
- **Обязательно нужен `TextureBank`**: `Public/<Mod>/Content/UI/[PAK]_UI/<Name>.lsx` (в pak — только `.lsf`, LSOF v7), регион `TextureBank` → `TextureBank` → `children` → `Resource`:
  - `ID` FixedString = `TextureAtlasPath.UUID` из `Icons_<Mod>.lsx`;
  - `Name` LSString = имя текстуры без расширения (`Icons_<Mod>`);
  - `SourceFile` LSString = `Public/<Mod>/Assets/Textures/Icons/<Atlas>.dds`;
  - `Template` FixedString = имя lsx-атласа без расширения (`Icons_<Mod>`);
  - `SRGB True`, `Streaming True`, `Localized False`, `Type int32 0`, `_OriginalFileVersion_ int64 144115188075855873`.
  - Без `TextureBank` иконки инвентаря/скиллов пустые (UV есть, текстура не привязана), а шапка тултипа при этом работает — у неё отдельные DDS. Примеры: ванильный `Public/Shared/Content/UI/[PAK]_UI/_merged.lsf`, `featsextra`, `AW_Cursed_Weapons`, `Cavalier5e`.
- Формат DDS: 512×512, legacy DXT5, 10 mips, depth 1, 349 680 байт; тайлы 64 px.
- UV: half-texel offset `0.00097656 .. 0.12402344`; V origin top-left.
- Иконка из этого атласа работает и в слоте инвентаря, и как `Icon` статов/пассивок.

### Иконка в шапке тултипа (ItemIcons)
- Отдельные файлы: `Mods/<Mod>/GUI/Assets/Tooltips/ItemIcons/<Icon>.DDS`
  - 380×380, 1 mip, DX10 BC3_UNORM (dxgi 77), флаги 659463, pitch 144400, размер файла 144 548 байт.
  - Ваниль/ETTC: BC7 (dxgi 98), тот же размер.
- Реестр: `Mods/<Mod>/GUI/metadata.lsf` (LSOF v7, собирается из `metadata.lsx` через `lsx2lsf`, в pak кладётся только `.lsf`).
  - `config/entries/Object` c `MapKey = FixedString "Assets/Tooltips/ItemIcons/<Icon>.png"` (ключ заканчивается на **`.png`**, хотя физический файл — `.DDS`! Так у ванили и ETTC).
  - Дочерний `entries`: `h` int16 380, `mipcount` int8 1, `w` int16 380.
- Внимание: в некоторых сторонних модах встречается ключ `.DDS`, но канон игры (Game.pak) — `.png`. Если иконка в шапке не появляется — первым делом проверять расширение ключа.

### Вид предмета на земле (модели: VisualTemplate / PhysicsTemplate)
- RT без `VisualTemplate` → на земле куб-заглушка (родитель `BASE_LOOT` визуал не задаёт). `gen_content.py`: опциональные ключи пака/эссенции `visual` (GUID ресурса `VisualBank`), `physics` (GUID `PhysicsTemplate`), `scale` (float; только для паков, в LSX с запятой: `1,25`; у капель размер запечён в GR2, `Scale` не пишется); `validate.py` проверяет формат. Без ключей RT не меняются.
- Свои ассеты кладутся в `Generated/Public/<Mod>/Assets/...` (mesh `.GR2`, текстуры `_BM/_NM/_PM/_GM.DDS`), банки — в `Public/<Mod>/Content/[PAK]_<name>/` (в pak только `.lsf`, LSOF v7):
  - `VisualBank`: `Resource.ID` = `VisualTemplate` в RT, `Name`, `SourceFile` = путь к GR2, `Template`, `BoundsMin/BoundsMax/Radius`, `Objects.MaterialID` = ссылка на `MaterialBank.ID`;
  - `MaterialBank`: `Resource.ID`, `SourceFile` = ванильный базовый материал (например `Public/Shared/Assets/Materials/Base/Base_GM_Pulse_FX.lsf`), `ScalarParameters`/цвета;
  - `TextureBank`: ресурсы текстур с `SourceFile` = путь к DDS.
- `PhysicsTemplate` — отдельный ресурс коллизии (GUID в RT); для капель/паков можно взять подходящий ванильный.
- Ориентир по структуре: `AW_Cursed_Weapons.pak` (распакован в `H:\Temp\opencode\bg3x\modprobe\aw`), плюс кастомные статичные вещи в `Druid_Wildshape_Gear_*.pak` (распакован в `H:\Temp\opencode\bg3x\modprobe\druid`: на каждый ресурс отдельный `.lsf` с именем = GUID ресурса, `VisualBank` с `ObjectID` вида `LOOT_... .HUM_..._Mesh.001.0`, `Template` вида `<путь GR2 без .GR2>.Dummy_<имя>.0`, `Objects.MaterialID` → `MaterialBank`).
- `MaterialBank` делаем по образцу AW: `SourceFile` = `Public/Shared/Assets/Materials/Base/Base_GM_Pulse_FX.lsf`, `Texture2DParameters` — `basecolor` / `normalmap` / `physicalmap` / `Glowmap` со ссылками на ID из `TextureBank`, плюс скалярные параметры `Reflectance`, `MinGlow`/`MaxGlow`, `GlowMultiplier`, `UseGMColor`, `PulseSpeed`. `TextureBank` (AW): `ID`, `Name`, `SourceFile` (`.DDS`), `Template`, `Width/Height/Depth`, `SRGB` (BM True, NM/PM/GM False), `Streaming True`, `Type int64 1`, `_OriginalFileVersion_ 144115188075855912`.
- Конвертер DAE → GR2: `tools\Gr2Tool\bin\Release\net8.0\Gr2Tool.exe <in.dae> <out.gr2>` (LSLib 1.20.4: `Exporter` + `ExporterOptions.LoadGameSettings(Game.BaldursGate3)`; DAE из Blender: Selected, Apply Modifiers, Triangulate, без арматуры). Импорт GLB/glTF в этой версии LSLib падает NRE на статичной сетке (`InfluencingJoints` null) — брать DAE.
- DDS-текстуры для моделей: в `tools/build_atlas.py` есть свои BC-энкодеры (`encode_surface`/`write_dds_bc3` BC3/DXT5, `encode_bc1` в `tools/build_models.py` BC1/DXT1); `write_dds` пишет полную цепочку мипов (1024² BC1 = 11 мипов, файл 699 192 байта; 64² BC1 = 7 мипов, 2 872 байта; 64² BC3 = 5 616 байт).
- Раскладки текстур BG3 (hardsurface): `BM` = BC1 sRGB (альфа не используется); `NM` = BC3 Linear, R не используется, G=Y, B=Z, A=X (плоская нормаль = `0,128,255,128`); `PM` = BC1 Linear, R=metalness, G=roughness (белее = матовее), B=AO; `GM` = BC1, маска свечения (при `UseGMColor=1` RGB GM = цвет свечения). Материал `MaterialType 4` + `SourceFile Base_GM_Pulse_FX.lsf` умеет и свечение, и обычный PBR.
- Капли ZCarry (20.12, v3): общая mesh `Drop.dae`; `_BM`/`_GM`/`_PM` 128² BC1 (BM sRGB, GM/PM Linear), общая `ZC_Flat_NM`; `_BM` — тинт эссенции по всей капле, `_GM` — градиент свечения по высоте (низ/хвост ~16%, ярче в брюшке, горячий оттенок в ядре), `_PM` — гель (roughness 0,30→0,14). Материал `MaterialType 4` + `Base_GM_Pulse_FX.lsf`, `UseGMColor 1`, `MinGlow 0,7`/`MaxGlow 1,3`, `GlowMultiplier 1,0`, `PulseSpeed 1,3`. Размер капель запечён в GR2: `DROP_MESH_HEIGHT = 0,14` м (~оникс 0,12 м; `world_height` в `blender_bake.py`), RT `Scale` для капель не пишется — на уже созданные в сейве предметы смена RT `Scale` не действовала (0,14 и 0,03 рендерились одинаково ~1 м). v2 (`Base_GM_Pulse_AlphaBlend`/`MaterialType 27`) в игре выглядела хуже и откачена — см. §10.
- Модели из image-to-3D (Hunyuan/Trellis и т.п.) несут цвет только в вершинных атрибутах (`COLOR_0` в GLB / `COLOR` в DAE, `CORNER BYTE_COLOR` после импорта в Blender), картинок и UV нет. Запекание: убрать UV, `Smart UV Project` (89°, margin 0.004), материал Emission(Vertex Color) → активный Image Texture, `bpy.ops.object.bake(type='EMIT', margin=16)` в Cycles CPU (1 sample) ≈ 0.8–3 с на модель. Запечённый PNG имеет чистый чёрный фон вне островов — перед BC1 его разумно залить диффузией соседних цветов (иначе мипы тянут чёрный ореол); UV-острова «мозаичные», но на модели каждый треугольник однотонный (low-poly flat facets). **После запекания все `color_attributes` удаляются до экспорта DAE**: статичный GR2 для земли должен быть как у ванили (`color=0 colors=None`), иначе LSLib пишет лишний поток `color=1 colors=Byte4` (первая сборка 19.12 с ним крашила игру при выбросе пака из инвентаря).
- AI-экспорты приходят с центром в (0,0,0) и в произвольных единицах (T1..T5/T3-I/T4-I ~1 ед., T4-I ~12, T5-I ~5.3). `blender_bake.py` двигает origin в низ по центру и масштабирует mesh под `world_height` (по умолчанию 1 ед.; для капель `build_models.py` передаёт `DROP_MESH_HEIGHT = 0,14` м, и масштаб запекается в GR2); тогда один `Scale 0,5` в RT даёт ~0.5 м для всех паков. `transform_apply` до правки mesh, иначе масштаб объекта теряется/не применяется.
- `Gr2Tool` (`tools/Gr2Tool`): `GR2Utils.LoadModel(path, options, true)` → `options.Input = root; options.InputPath = null;` → `Exporter.Export()`. `--name <rt>` задаёт `Dummy_<rt>` / `<rt>_Mesh`. Заголовок GR2 начинается с `e5 9b 49 5e 6f 63 1f 14 1e 13 eb a9 90 be ed c4` (как у ванильных/модовых GR2).
- Банки ZCarry: `Public/ZCarry/Content/[PAK]_ZCarry_Models/ZCarry_{VisualBank,MaterialBank,TextureBank}.lsx` → `.lsf`; ID ресурсов детерминированы (`uuid5` от `visual:<rt>`, `material:<rt>`, `texture:<name>`), пути `Generated/Public/ZCarry/Assets/{Models,Textures}/...`. `VisualBank`: 1 `Objects` с `ObjectID = <rt>.<rt>_Mesh.0`, `MaterialID` → материал; `Template = <GR2 без .GR2>.Dummy_<rt>.0`; `BoundsMin/BoundsMax/Center/Radius` из GR2 (`Gr2Tool --bounds`), `Slot Unassigned`, `MaterialType 0`.
- ZCarry: 6 капель — одна общая mesh `Drop.dae` + 6 материалов/текстур (цвет/свечение, v3) и 8 паков — свои модели; всё готово и подтверждено в игре 20.12. Сдача моделей: `assets/models/README.md`; сборка: `python tools\build_models.py`, затем `python tools\build.py --install`.

---

## 10. Грабли (кратко)

1. **Boost множители не стакаются** — применять только наибольший. Складывать проценты нельзя; несколько источников объединять в один динамический multiplier.
2. `HasPassive` сразу после `AddPassive` возвращает 0 до следующего тика.
3. `Ext.Stats.Create` после загрузки модуля требует `:Sync()`.
4. Сканирование `InventoryContainer.Items` может мигать — читать несколько полей и дебаунсить снятие бонуса.
5. `metadata.lsf` для ItemIcons: MapKey с `.png`, файл `.DDS`.
6. `VerBG3Patch3` (LSOF v7) для RT/stat lsf, иначе возможны странности.
7. *(история Combine, 20.12)* «Комбо из 3+ ингредиентов» через `Combine 1 Base` на практике не дало пункта «Объединить» в инвентаре — с 21.12 улучшения сделаны через OnUse (см. §14).
8. `Osi.GetTemplate` возвращает MapKey (guid) RT, а не его имя.
9. Сменить `ZCarry.pak` можно только при закрытой игре.
10. Пассивки-эссенции без `Boosts` — иначе движок возьмёт их множитель вместо динамического.
11. `Ext.Vars.GetModVariables()` — userdata-прокси, а не таблица. Две грабли: (а) сравнение прокси с nil (`vars == nil` / `vars ~= nil`) кидает `attempt to call a nil value` — проверять только истинностью (`if vars then`), `type(vars)` безопасен; (б) проверка `type(vars) == "table"` всегда false — из-за неё чтение/запись ModVar молча не работали. Рабочий паттерн: `local fn = Ext.Vars.GetModVariables; local ok, vars = pcall(fn, MOD_UUID); if not ok then ... end; if vars then ... end`, далее `vars[name] = tbl` + `Ext.Vars.DirtyModVariables(MOD_UUID, name)`. В логе при старте проверять `build=...`, `Ext.Vars=...`, `GetModVariables=...`, `session loaded (modvars=userdata)`.
12. Атлас иконок без `TextureBank` (см. §9) → пустые мелкие иконки в инвентаре при рабочих больших иконках в шапке тултипа. `build.py` конвертирует **все** `Public/<Mod>/Content/**/*.lsx` → `.lsf` (рекурсивно; `[PAK]_ZCarry_Models` и `[PAK]_UI`); в pak кладётся только `.lsf`. `os.walk`/`os.listdir` — скобки в `[PAK]_...` ломают `glob` и `Get-ChildItem -Path`.
13. Простые светящиеся предметы на земле (капли) лучше делать на непрозрачном `Base_GM_Pulse_FX` (`MaterialType 4`) со своим `GM`-градиентом и `UseGMColor 1`, а не на `Base_GM_Pulse_AlphaBlend` (`MaterialType 27`, стекло как у Moon Lantern): alpha-blend/рефракция на низкополигональной капле в игре даёт размытые «стеклянные облака» и тёмные верхушки. Мягкий «свет изнутри» — через `GM` (приглушённый хвост/низ, ярче в брюшке) + яркий `BM`-тинт по всей форме (не чёрный у верхушек).
14. RT `Scale` ненадёжен для предметов, которые уже лежат в сейве (инвентарь/земля): смена `Scale` в RT (0,14 → 0,03) не изменила вид уже созданных экземпляров — они рендерились в прежнем масштабе ~1 м. Надёжный способ изменить размер на земле — запекать его в геометрию GR2 (`world_height` в `blender_bake.py`: 0,14 м для капель), не задавая `Scale` в RT (дефолт 1,0).

---

## 11. Шпаргалка команд

```powershell
# сборка и проверка (в корне проекта)
python tools\build_atlas.py          # PNG -> атлас + tooltip DDS + Mods/ZCarry/GUI/metadata.lsx
python tools\gen_content.py          # stats/RT/loca/Lua data
python tools\validate.py             # должно быть VALIDATION OK
python tools\build.py [--models [--models-force]] [--no-gen] --install   # pak (+ модели, + gen) + копия в Mods\ZCarry.pak (игра закрыта!)

# синтаксис Lua
python H:\Temp\opencode\bg3x\lua_check.py Mods\ZCarry\ScriptExtender\Lua\Server\ZCarry.lua Mods\ZCarry\ScriptExtender\Lua\Server\ZCarry_Data.lua

# проверить pak
dotnet tools\PakTool\bin\Release\net8.0\PakTool.dll list "C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Mods\ZCarry.pak"
dotnet tools\PakTool\bin\Release\net8.0\PakTool.dll read <pak> "Mods/ZCarry/GUI/metadata.lsf" out.lsf
dotnet tools\PakTool\bin\Release\net8.0\PakTool.dll lsf2lsx out.lsf out.lsx

# лог мода
Get-Content -Encoding UTF8 "C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Script Extender\ZCarry.log" -Tail 40
```

Чит-тест в консоли SE (после загрузки сейва):
```lua
Osi.TemplateAddTo("cd06f6b8-92d2-585e-930e-015114653fcf", Osi.GetHostCharacter(), 1, 1) -- T1 pack
Osi.TemplateAddTo("b81f65d4-fa16-51c5-acad-9a4b5f23cb10", Osi.GetHostCharacter(), 1, 1) -- Spider drop (+5)
Osi.TemplateAddTo("c74933b5-9fe7-5049-a9fd-720a496f75fa", Osi.GetHostCharacter(), 1, 1) -- Murky drop (+1)
Osi.TemplateAddTo("621b28b0-80dc-5787-9499-c82684d60821", Osi.GetHostCharacter(), 1, 1) -- Dense drop (+2)
```
GUID'ы всех паков/эссенций печатает `python tools\gen_content.py` в конце вывода.

Тест OnUse-улучшений (консоль SE: `Enter` — ввод, `exit` — назад к логу, контекст `server`):
```lua
give = function(...) for _, g in ipairs({...}) do Osi.TemplateAddTo(g, Osi.GetHostCharacter(), 1, 1) end end
give("47805d79-88f1-4933-86eb-f78f67cbc33f", "df2f61bb-be7c-48d0-a9fd-1bfe8d5be73a", "1db12e7c-e88b-4151-af11-4e2010ef319d") -- Backpack + Rope(OBJ_Rope) + Silk Gland
local n = 0; for _, c in ipairs(Ext.Stats.ItemCombo.GetAll()) do if tostring(c.Name):find("^ZC_Combo_") then n = n + 1 end end; Ext.Utils.Print("ZC combos (expect 0): " .. n) -- 0
```
Затем ПКМ по **пустому** ванильному Backpack → «Использовать» → должна получиться Латаная котомка. Полный чек-лист (RT GUID всех ингредиентов, 15 ванильных рюкзаков, сценарии A/B, негативные проверки, ожидаемые строки лога) — `docs/craft_test.md`.

---

## 12. Где искать информацию

- Официальная вики моддинга Larian: `https://docs.baldursgate3.game/index.php?title=Main_Page` (Toolkit, вкладки, ассеты, данные).
- Community wiki по моддингу: `https://wiki.bg3.community/` (туториалы, фреймворки, MCM).
- BG3Wiki — хаб моддинга: `https://bg3.wiki/wiki/Modding:Modding` (гайды: LSX, PAK, текстуры, иконки, локализация, Item icons).
- Механики игры: `https://bg3.wiki/wiki/Carrying_capacity` и тематические страницы.
- API BG3SE: официальный `Docs/API.md` в репозитории `https://github.com/Norbyte/bg3se` (локальная копия `H:\Temp\opencode\bg3x\bg3se_Docs_API.md`), поля компонентов — `ExtIdeHelpers.lua` (искать `@class <Component>`), исходники Lua-биндингов — `BG3Extender/Lua/Libs/*.inl` и `BG3Extender/Lua/Shared/Proxies/*.inl`.
- Примеры рабочих модов: `H:\Temp\opencode\bg3x\lua_scan\<мод>\...` (например `VolitionCabinet/.../Helpers/Inventory.lua`, `Fallen_Mark_As_Read/.../Utils/Inventory.lua`).
- Ванильные статы/локи: `H:\Temp\opencode\bg3x\allstats\`, `loca_en\`, `loca_ru\`, `vanilla\`.
- Дизайн и статус проекта ZCarry: `DESIGN.md` (особенно §10 «решённые вопросы» и §11 «статус»).

---

## 13. Крафт (ItemCombos), ингредиенты и консоль BG3SE — историческое исследование 20.12.2026

> **Устарело с 21.12.2026:** в ZCarry `ItemCombos.txt` удалён, рюкзаки улучшаются через OnUse (см. §14). Раздел оставлен как справка по ванильным ItemCombos, перекрёстным pairs верёвки и Hag's Hair — эти данные по-прежнему актуальны для RT/статов.

### Ванильные ItemCombos: статистика и правила
- Источник: `Gustav/GustavDev/Shared_ItemCombos.txt`, 124 рецепта: 2 ингредиента — 119, 3 — 3, 4 — 2.
- `Combine 1 Base` — 3 рецепта, `combine_only1` — 13, без `Combine` — 108; `Transform`: `Transform` 60 / `Consume` 114 / `None` 39 / `Dye` 42.
- `PreviewStatsID` — 42 рецепта, `PreviewIcon` — только 1 из 124 (не обязателен).
- `Transform 1 Consume` у базы — формат алхимии/станка (`ALCH_LOW_RegenerationPrevention_Grenade` в `GustavDev`; 127 рецептов `SharedDev/ItemCombos.txt` с `AlchemyCombinationType`), в инвентаре «Объединить» не появляется.
- **Инвентарный крафт:** результат в инвентаре получается, когда есть `Transform`/`Dye` (или `Transform 1 None` у базового инструмента). Эталон для 3 ингредиентов — «Утро Мороза» (`UNI_ThreeDrow_Sraff`): у всех `Combine N Base`, `Transform 1 "Transform"` (база превращается в результат), `Transform 2/3 "Consume"`, `PreviewStatsID`. «Сломанное копьё» (`QUEST_FOR_CultistsRepairedSpear`) работает без `Combine`-полей (`Transform 1 Transform`, `2 Consume`). `PreviewStatsID` — 42 рецепта, `PreviewIcon` — только 1 из 124 (не обязателен).
- **Проверено в игре 20.12:** `Combine N Base` сам по себе пункт «Объединить» не включает; рецепт ZCarry с `Combine N Base` + `Transform N Consume` у всех (сначала `Combine 1 Base`, потом у всех) в инвентаре не объединялся, хотя консоль показывала `ZC combos: 14`. Финальный формат ZCarry: `Combine N Base` у всех + `Transform 1 Transform` + `Transform 2/3 Consume`; в результате `ResultAmount 1 = 1`, `Result 1 = <пак>`, `PreviewStatsID = <пак>`, без `PreviewIcon`. `Object N` — **stats id**, а не RT GUID. Количеств в ItemCombos нет — всегда 1 предмет каждого вида.
- В `Ext.Stats.ItemCombo.Get(name).Ingredients[i]` поля `CombineType`, `IngredientType`, `TransformType` — числовые (`uint8`/`uint32`), `Object` — `FixedString`; в `ExtIdeHelpers.lua` enum есть только для `IngredientTransformType` (None 0, Consume 1, Transform 2, Boost 3, Poison 4) и `IngredientType` (Object 1, Category 2, Property 3); для `CombineType` enum не опубликован.

### Веревка: перекрёстные пары stats ↔ RootTemplate
В ванили stats и RT веревки перепутаны местами:
| stats id | `RootTemplate` из статов | RT `Stats` |
|---|---|---|
| `OBJ_Rope` | `63400c5f-cc10-4009-8d8f-b01dbb47060a` (`TOOL_Rope_A`) | `OBJ_Rope_Pier` |
| `OBJ_Rope_Pier` | `df2f61bb-be7c-48d0-a9fd-1bfe8d5be73a` (`DEC_HAR_Pier_Rope_A`) | `OBJ_Rope` |
| — | `5d5dcb6d-ac4c-4434-bbd4-ccdcb7dfe3e5` (`PUZ_GEN_Rope_A_3H_A`) | `OBJ_Rope` |

Поэтому в OnUse-маршруте `VANILLA` (21.12) слот 1 принимает оба stats id: `OBJ_Rope` и `OBJ_Rope_Pier` — подходит любая верёвка. Для консольного спавна брать RT из колонки `RootTemplate` по нужному stats id (при спавне по RT движок назначает stats по `Stats` RT — у верёвки они перекрёстные).

### Hag's Hair (6 вариантов): stats и RT
- Статы: `QUEST_HAG_HagHair_Strength/Constitution/Dexterity/Intelligence/Wisdom/Charisma` (записи `using "QUEST_HAG_HagHair_Wisdom"` / `OBJ_GenericLootItem` с разными `RootTemplate`).
- RT: только у Strength есть явный `Stats` (`8f6b0c08-d1b1-4ae7-ade2-da3c679ce323`). Остальные 5 RT (`CON` `d16922ba-a36b-4015-8072-27610821fb53`, `DEX` `7e3afbf6-4e1a-444e-826d-f8e0e0a8308f`, `INT` `9abbab89-d29f-47c0-9ffe-f12018dd83d9`, `WIS` `de2c9582-fab5-4d5e-9a81-44d67af6a681`, `CHA` `eec5de82-c988-40e6-8f10-474d5675c550`) **не имеют** атрибута `Stats` (родитель `BASE_CONS` → `CONS_GenericFoodItem`).
- Связь stats → RT задаётся обратной привязкой: в stats указан `data "RootTemplate" "<guid>"` (так же устроены ещё 63 ванильных item-RT без `Stats`). При спавне через `Osi.TemplateAddTo("<RT guid>", ...)` движок должен определить stats по этой привязке — проверять дампом инвентаря (`inv: QUEST_HAG_HagHair_<Ability>`).

### Прочие ингредиенты (RT с совпадающим `Stats`)
`OBJ_Backpack` — 15 RT (`47805d79-88f1-4933-86eb-f78f67cbc33f` = `LOOT_GEN_Backpack_A_Posed_A`, `Type=item`, `InventoryType=11`). Остальные 13 stats id имеют по одному RT с тем же `Stats` (полная таблица с GUID — `docs/craft_test.md` §3.1; также `H:\Temp\opencode\bg3x\ingredient_spawn_table.out.txt`).

### Консоль BG3SE (по `bg3se_Docs_API.md`)
- В игре `Enter` — вход в режим ввода команд (обычный вывод лога при этом не печатается); `exit` — возврат в режим лога.
- Контекст по умолчанию — `server` (подходит для `Osi.*` и `Ext.Stats.*`).
- Каждая введённая строка выполняется как отдельный Lua-чанк: `local` не переживает строку, глобалы (`give = function(...) ... end`) сохраняются.
- Многострочный ввод — `--[[` … `]]--`.
- `Ext.Stats.ItemCombo.GetAll()` / `Ext.Stats.ItemCombo.Get(name)` — список/один `StatsItemCombination` (поля `Name`, `Ingredients`, `Results`). Проверка «сколько наших рецептов загружено»: `ZC combos: 14`.
- `Ext.Utils.Print(...)` печатает в лог SE; `Ext.Stats.Get(id) ~= nil` — статы загрузились; `Ext.Template.GetTemplate(rtGuid) ~= nil` — RT загрузился.
- `Osi.TemplateAddTo(rtGuid, Osi.GetHostCharacter(), 1, 1)` — выдать предмет (первый аргумент — **RT GUID**, не stats id).

### Дроп (сборка `.3`, проверено по `ZCarry.lua`)

- Боссы: `Data.bossDrops[tpl]` (RT GUID жертвы) + флаг в ModVar `drops` (ключ — ключ капли, ставится только после успешной выдачи) → разово на сохранение; лог `boss drop: KEY (tpl) -> corpse|ground|host <victimGuid>`.
- Не-боссы: перебор `Data.massDrops` от сильного к слабому (`DENSE`: ур. ≥ 8, 5%; `MURKY`: ур. ≥ 4, 10%; в `.2`/`.3` временно было 100% для теста, в `.4` возвращено), бросок `math.random() < chance`; при успехе — выдача и `break` → **не больше одной капли за смерть**; лог `drop: KEY (tpl, lvl=N) -> corpse|ground|host <victimGuid>`.
- Куда падает: `dropItem(rt, victim, host)` — (1) `Osi.TemplateAddTo(rt, victim, 1, 0)` (лут трупа, `corpse`); (2) `Osi.GetPosition(victim)` + `Osi.CreateAt(rt, x, y, z, 0, 0, "", "")` (на землю у трупа, `ground`); (3) `Osi.TemplateAddTo(rt, host, 1, 1)` (инвентарь хоста, `host`). Если всё упало — лог `drop failed (KEY): <err>`.
- Смерти членов партии/хоста и повторный `Died` по тому же guid в рамках сессии (`massDropSeen`) пропускаются. В `drops` массовые капли не пишутся. В `.2` капля падала сразу в инвентарь хоста (`TemplateAddTo(rt, host, 1, 1)`), в `.3` перенесена в лут трупа по замечанию пользователя.

### Чек-лист (теперь OnUse, не крафт)
`docs/craft_test.md` — установка pak, подготовка консоли, `give`-хелпер, таблицы RT для всех ингредиентов и 15 ванильных рюкзаков, сценарии A (Backpack→T1 оба варианта верёвки→T5) и B (T3→T3-I→T4-I→T5-I ×6 волос), негативные проверки (не хватает материалов / рюкзак не пуст / два одинаковых рюкзака / оба маршрута T3), проверки после улучшения, ожидаемые строки `ZCarry.log` и откат.

---

## 14. Улучшение рюкзаков через OnUse (21.12; заменило Combine/ItemCombos) — финальная сборка `2026-12-21.5-reload`: OnUse и дроп в лут трупа подтверждены в игре

### Почему не Combine
- Ванильный `ItemCombos` в инвентаре жёстко завязан на 2 ингредиента + 1 результат; для 3-предметных улучшений (рюкзак-источник + 2 материала) и ветвлений (T3 → T4 **или** T3-I, 6 вариантов волос) не подходит. 20.12 в игре пункт «Объединить» так и не появился.
- Решение (21.12): действие **Use (OnUsePeaceActions)** на самом рюкзаке + скрытый маркер-статус + Lua.

### RT: `OnUsePeaceActions`
- У эссенций (работает в игре): `OnUsePeaceActions` → `Action` → `Attributes`: `ActionType int32 7` (Use), `Consume bool True`, `StatsId ZC_MARK_<капля>`, `StatusDuration int32 -1`.
- Улучшения: то же самое, но `Consume bool False` (при отказе источник не расходуется; при успехе удаляет Lua) и `StatsId = ZC_MARK_UPG_<источник>`.
- Ставится на: 7 своих паков-источников (`T1..T4`, `T3_I`, `T4_I`) и **15 overrides ванильных RT `OBJ_Backpack`** (`LOOT_GEN_Backpack_*_Posed_A*`). У T5/T5-I `OnUsePeaceActions` нет (только обычный контейнер). Свои паки — не контейнеры (родитель `BASE_LOOT`, статы `_Loot`), в них ничего нельзя положить.
- **Ванильные overrides — два Action в одном `OnUsePeaceActions`:** сначала `ActionType 1` (Open, `Animation ""`, `Conditions ""`, без `StatsId`), затем `ActionType 7` (Use, `Consume False`, `ZC_MARK_UPG_VANILLA`). Причина: в ванили Open наследуется от цепочки `BASE_CONT` (`BASE_CONT_Movable` → … → `BASE_CONT_Movable_Pickable` → `BASE_CONT`), а `.lsf`-override перекрывает шаблон целиком; в сборке `.1` без явного ActionType 1 у ванильного Backpack пропало «Открыть» (пользователь подтвердил: «невозможно открыть»). В ванильных RT несколько `Action` в одном `OnUsePeaceActions` — норма (книги/свитки: 11+30, 12+33; зелья: 7+8+19). **Не проверено в игре:** показывает ли UI одновременно «Открыть» и «Использовать»/«Съесть/выпить» и работает ли открытие.
- Overrides: 15 шаблонов дословно из `Gustav_rt.lsx` (name, MapKey, XML) лежат в `tools/vanilla_backpacks.json`; `gen_content.py::vanilla_rt_xml` оборачивает их в одно-шаблонный LSX (`GameObjects` ровно 1) и внедряет `OnUsePeaceActions` (`onuse_lines(..., include_open=True)`). **Подтверждено в игре 21.12 (`.1`):** pak мода с `.lsf`-override перекрывает базовый RT игры, пункт Use появляется.
- Итог в pak: 29 RT `.lsf` = 8 своих паков + 6 эссенций + 15 overrides.
- `tools/validate.py::onuse_actions` парсит XML (`xml.etree.ElementTree`) и возвращает список `(ActionType, StatsId, Consume)` по каждому `Action`; для vanilla override ожидается `[('1', None, None), ('7', ZC_MARK_UPG_VANILLA, 'False')]`.

### Маркеры и данные
- `Status_BOOST.txt`: `ZC_MARK_UPG_VANILLA`, `_T1`, `_T2`, `_T3`, `_T4`, `_T3_I`, `_T4_I` — `StatusData`/`BOOST`, `StackId` = имя, `StackType Overwrite`, `StatusPropertyFlags "DisableCombatlog;DisableOverhead;DisablePortraitIndicator;IgnoreResting"`, без `Boosts` (итого 13 статусов вместе с 6 маркерами эссенций).
- `ZCarry_Data.lua`: `Data.upgrades[srcKey] = { marker, sourceStats, sourceRt, need={handle,fallback}, routes={ {key,result,resultRt,resultName, ok={handle,fallback}, materials={ {stats={…}}, … }}, … } }`; `Data.markerToUpgrade[marker]=srcKey`; `Data.upgradeMessages = { noPack, notEmpty, ambiguous }`. 23 handle (7 `need`, 13 `ok`, 3 generic), все в EN/RU `.tsv`.
- 7 источников / 13 маршрутов: `VANILLA` (слот 1 `{OBJ_Rope, OBJ_Rope_Pier}` + `SpiderGland` → T1), `T1` (→T2), `T2` (→T3), `T3` (T4 `BehirScales+WyvernStinger` первым, затем `InfernalPlate+MithralOre` → T3-I), `T4` (→T5), `T3_I` (→T4-I), `T4_I` (6 вариантов `QUEST_HAG_HagHair_*` × `DivineBoneShard` → T5-I, порядок STR, CON, DEX, INT, WIS, CHA).

### Lua (`ZCarry.lua`)
- `collectItems` → 5-й возврат `itemList`: `{uid, stats, tpl, depth, container, empty, diag}`.
- Пустота (сборка `.2`): `isContainer` = `item.InventoryOwner ~= nil` или `item.ServerItem.IsContainer == true`. Не-контейнер (в т.ч. все свои паки T1–T4_I) → `empty = true`, `diag = "not-container"` (в него нельзя ничего положить). Для контейнера `containerEmpty(uid, owner, diag)`: (1) `Osi.IsInventoryEmpty(uid, 1)` (`1`/`true` = пусто, `0` = есть предметы; ваниль так проверяет лутбэги: `_Greevers_Little_Helpers.txt` → `IsInventoryEmpty(_Lootbackpack,1)`, `IsInventoryEmpty(_Corpse,0)`); (2) при ошибке вызова — `Osi.IsInventoryEmpty(uid, 0)`; (3) fallback — скан `InventoryOwner.Inventories[*]`/`PrimaryInventory` → `inv.InventoryContainer.Items[*].Item` (`invHasItems` в `pcall`, ошибка чтения → не пусто). Если все источники недоступны → `empty=false, ok=false` (fail-closed). В `.1` пустой рюкзак ошибочно считался непустым (старый скан `InventoryOwner` через `pairs` падал без `pcall`, из-за чего `ownerHasItems` возвращал `false, false` → `empty=false`); в `.2` это исправлено и добавлена диагностика: на каждого кандидата в лог пишется `upgrade cand: stats=… tpl=… container=… empty=… [isContainer=1 is1=… i0=… scan=…]`.
- `StatusApplied` (arity 4, `after`): маркер эссенции → как раньше; маркер из `Data.markerToUpgrade` → лог `upgrade marker status seen: ... -> <char> (<SRC>)`, `pcall(processUpgrade, char, status, srcKey)`, затем **всегда** `Osi.RemoveStatus(char, status)` (ошибки логируются).
- `processUpgrade(char, status, srcKey)`:
  1. `collectItems(char)` → кандидаты: `stats ∈ sourceStats` **или** `tpl ∈ sourceRt`; нет → лог `no source pack in inventory`, уведомление `noPack`;
  2. `emptyCands` = кандидаты с `empty`; нет → лог `pack not empty (cands=N)`, уведомление `notEmpty`;
  3. выбор: первый пустой кандидат, чей `tpl` встречается среди **всех** кандидатов ровно 1 раз; иначе → лог `ambiguous identical packs`, уведомление `ambiguous` (консервативно: `Osi.TemplateRemoveFrom` выбирает по GUID шаблона и мог бы удалить не тот);
  4. материалы: первый маршрут по порядку, где каждый слот закрывается отдельным предметом из `itemList` (не выбранным рюкзаком); нет → лог `ingredients missing`, уведомление `upg.need`;
  5. успех: `Osi.TemplateRemoveFrom(chosen.tpl, char, 1)` + по `TemplateRemoveFrom(pick.tpl, char, 1)` на материал → `Osi.TemplateAddTo(route.resultRt, char, 1, 1)` (ошибка → лог и выход) → лог `upgrade ok: <SRC> -> <RESULT> route=<KEY> pack=<tpl> materials=<N> char=<guid>` → уведомление `route.ok` → `recomputeAll()`.
- Уведомления: `Ext.Loca.GetTranslatedString(handle, fallback)` (в `pcall`; пусто → `fallback`) → `Osi.ShowNotification(char, text)` (в `pcall`); лог `notify <char> [<tag>]: <text>`; `<tag>` = `nopack` / `notempty` / `ambiguous` / `need` / `ok:<route.key>`.
- Тексты сообщений (RU / EN): `noPack` — «Подходящий рюкзак не найден в инвентаре.» / `No matching pack found in your inventory.`; `notEmpty` — «Рюкзак должен быть пуст перед улучшением.» / `Empty the pack before upgrading it.`; `ambiguous` — «Найдено несколько одинаковых рюкзаков — оставьте один для улучшения.» / `Several identical packs found; keep only one before upgrading.`; `ok` — «Улучшено: <название>.» / `Upgraded: <name>.`; `need` — «Недостаточно ингредиентов. Нужно: …» / `Not enough ingredients. Need …`.

### Результаты проверки в игре (21.12, пользователь)

Сборка `.1`:
- ✅ 15 overrides перекрывают ванильные RT; «Использовать» (метка «Съесть/выпить») виден у ванильного Backpack и у T1.
- ✅ `StatusApplied` приходит по маркеру (`upgrade marker status seen`, `upgrade … marker=…`); `char` = владелец рюкзака.
- ✅ `Osi.ShowNotification` + `Ext.Loca.GetTranslatedString` работают, RU-текст показывается (`[notempty]: Рюкзак должен быть пуст перед улучшением.`).
- ❌ Пустой рюкзак считался непустым (`pack not empty (cands=1)`) → исправлено в `.2` (см. выше).
- ❌ У ванильного Backpack пропало «Открыть» (`ActionType 7` в override заменил унаследованный Open) → в `.2` добавлен явный `ActionType 1`.
- ⚠️ Метка `ActionType 7` в русском UI — «Съесть/выпить»; пользователь: «терпимо, позже что-то придумаю».

Сборка `.2`:
- ✅ Крафты/улучшения проходят: `Osi.IsInventoryEmpty(uid, 1)` + `TemplateRemoveFrom`/`TemplateAddTo` работают; пользователь: «победа в целом».
- ✅ У ванильного Backpack в ПКМ два пункта «Съесть/выпить»: 1-й = Open (открывает рюкзак), 2-й = крафт T1 (ActionType 7); пользователь: «заебок, терпимо».
- ✅ TEMP 100% массовый дроп работает на консольно заспавненных `SCL_ShadowCursed_Goblins_Male_Melee` (`f272e75d-4d8a-4109-aa60-97d74da50570`): lvl 8 → DENSE (Плотная, +2 кг), lvl 5 → MURKY (Мутная, +1 кг), lvl 3 → ничего. Капля падала в инвентарь хоста.
- ⚠️ Пользователь: «Разве оно не должно в луте быть, а не в моём инвентаре???» → в `.3` дроп перенесён в инвентарь трупа (окно лута), см. `dropItem` выше.

Сборка `.3`:
- ✅ Дроп в лут трупа подтверждён (пользователь, 21.12): капли «Мутная капля» и «Плотная капля» видны в окне лута трупа («Гоблин-драчун»), «Всё, заебись». Fallback'и `ground`/`host` в игре не понадобились.

Сборка `.4` (финальная, `2026-12-21.5-reload`):
- ✅ TEMP 100% снят: `MASS_DROPS` в `tools/gen_content.py` возвращены к `0.05` (DENSE) и `0.10` (MURKY); `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`; `validate.py` → `VALIDATION OK`.
- Пак: `dist\ZCarry.pak` 9 642 207 байт, 110 файлов, md5 `BEE8C8449940D8C1756027397B0DBDC8`, установлен в `Mods\ZCarry.pak` (== dist).

Сборка `.5` (`2026-12-21.5-reload`, фикс повторной загрузки сейва в одном запуске):
- Пользователь проверил две загрузки за запуск: в консоли `bg3se::stats::RPGStats::CreateObject(): A stats object already exists with this name: ZC_ESSDYN_1150000` (×18) и `[ZCarry] reconcile … Stats.Create ZC_ESSDYN_1150000: [string "ZCarry/Server/ZCarry.lua"]:530: Ext.Stats.Create returned nil`.
- Причина: объекты статов (`Ext.Stats.Create`) живут в процессе игры и переживают Lua-reset/повторную загрузку сейва; `ensureDynStat` создавал стат заново при каждом `reconcile` после перезагрузки Lua (кэш `createdDyn` в Lua сбрасывается).
- Фикс (`ZCarry.lua`, `ensureDynStat`): сначала `Ext.Stats.Get(id)`; если стат уже есть — используется он (если `Boosts` отличается, обновляется и `Sync()`), `Ext.Stats.Create` вызывается только если стата нет. `validate.py` → `VALIDATION OK`.
- Пак: `dist\ZCarry.pak` 9 642 207 байт, 110 файлов, md5 `BEE8C8449940D8C1756027397B0DBDC8`, установлен в `Mods\ZCarry.pak` (== dist); игра была закрыта.

### Массовый дроп — шансы возвращены (`.4`)
- В `.2`/`.3` по просьбе пользователя (21.12) `MASS_DROPS` временно были `1.0`/`1.0` (100%) для теста места выпадения; `ZCarry_Data.lua`: `chance = 1.0000`. В финальной `.4` возвращены штатные `0.05` (DENSE, ур. ≥ 8) и `0.10` (MURKY, ур. ≥ 4).
- Правила не менялись: бросок только на не-боссах (`onDied`), сильные правила первыми, максимум одна капля за смерть; ур. ≥ 8 → DENSE, 4–7 → MURKY, < 4 → ничего; боссы — разовые капли в `ModVars.drops`. Лог: `drop: DENSE (<template>, lvl=N) -> corpse|ground|host <victimGuid>`.

Сборка `.6` (`2026-12-21.6-zfcraft`, крафты на верстаке ZFrame):
- Новый серверный модуль `Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry_Craft.lua` (подключён в `BootstrapServer.lua` после `Server/ZCarry.lua`). ZFrame — мягкая зависимость.
- **Важно (проверено логом):** Lua-среды модов изолированы — ZCarry не видит глобал `ZFrame` (попытка прямого вызова дала `zframe not loaded at SessionLoaded: workbench recipes skipped`). Поэтому мост файловый: ZCarry пишет `<Script Extender>\CraftRecipes\ZCarry.json` (`Ext.Json.Stringify` + `Ext.IO.SaveFile`), ZFrame `2026-12-22.3-iconfix` (`Server/Craft.lua`, `Craft.ReloadExternalRecipes`) читает `CraftRecipes/*.json` на бутстрапе, на `SessionLoaded` и через 1.5 с после него, регистрирует с `replace = true` (неизменившийся файл не перечитывается; проверка `Ext.Mod.IsModLoaded`).
- 8 бесформенных рецептов `zc_upg_*` строятся из `Data.upgrades` (источник + материалы → результат): `zc_upg_vanilla_t1`, `zc_upg_t1_t2`, `zc_upg_t2_t3`, `zc_upg_t3_t4`, `zc_upg_t3_t3_i`, `zc_upg_t3_i_t4_i`, `zc_upg_t4_t5`, `zc_upg_t4_i_t5_i`. Шесть маршрутов `T4_I → T5_I` (разные волосы карги) объединены в один рецепт с `any` из 6 волос.
- Логи: ZCarry.log → `zframe recipes: wrote 8 recipes -> CraftRecipes/ZCarry.json (...) [bootstrap]` (и `updated ... [SessionLoaded]`, если имена локализовались); ZFrame.log → `craft: external recipes: ZCarry -> 8 ok, 0 errors (version=2026-12-21.6-zfcraft)`, `craft: external recipes reload (...): 8 registered, 0 errors, total recipes=10`, `craft: recipe registered: zc_upg_... (shapeless)` ×8.
- OnUse-улучшения не менялись. Непустой рюкзак верстак не списывает: `ZFrame.Inventory.Consume` пропускает непустые контейнеры (`check` → `insufficient`).
- Известное ограничение UI ZFrame: `craft.recipes`/палитра «recipe items» показывают только первый вариант `any`; альтернативы (второй канат, другие волосы карги) матчатся сервером, если положить их в сетку вручную / в режиме `Filter: all items`.
- Паки: ZCarry `dist\ZCarry.pak` 9 646 000 байт, 111 файлов, md5 `2C45465D2BFFCBB580C9177707279EE6`; ZFrame `dist\ZFrame.pak` 72 451 байт, 26 файлов, md5 `F685BAC6DD3CC5B2CC5EE62C326478C5` (сборка `2026-12-22.3-iconfix`); оба установлены в `Mods` (== dist, игра закрыта) и включены в `modsettings.lsx`.
- В игре не проверено; план — `docs/workbench_craft_test.md`.

### Что остаётся проверить в игре (сборка `.6`, риски)
1. Крафты на верстаке ZFrame (`.6`): `ZCarry.log` → `zframe recipes: wrote 8 recipes -> CraftRecipes/ZCarry.json (...)`, `ZFrame.log` → `craft: external recipes: ZCarry -> 8 ok, 0 errors` и `total recipes=10`, `!zf.craft recipes` → 8 `zc_upg_*`, F7-крафт по одному на каждый маршрут (включая альтернативы `any`), непустой контейнер не списывается — `docs/workbench_craft_test.md`.
2. OnUse-сценарии A/B и негативные из `docs/craft_test.md` после `.6` (регресс OnUse-пути).

### Что остаётся проверить в игре (сборка `.5`, риски)
1. Полный прогон сценариев A/B и негативных проверок из `docs/craft_test.md` (нехватка материалов, непустой рюкзак, дубликаты, T3 с обоими наборами) — пользователь ещё не отчитывался.
2. Штатные шансы 5%/10% в игре отдельно не перепроверялись после возврата (математика та же, менялись только константы `chance`).
3. Повторная загрузка сейва в одном запуске (`.5`): в логе не должно быть `already exists` / `Ext.Stats.Create returned nil` / `reconcile … Stats.Create`; `carry dyn … applied=true` и пассив `ZC_ESSDYN_*` должен оставаться рабочим после второй загрузки.

Чек-лист и консольные команды: `docs/craft_test.md`.
