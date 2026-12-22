# ZCarry — дизайн, улучшения рюкзаков и рабочее состояние

> Читать вместе с `PATHS.md`. Этот файл существует потому, что контекст агента часто сбрасывается: здесь лежит всё, что нельзя потерять.
> Обновлено: 2026-12-21.

---

## 1. Суть мода

ZCarry добавляет **прогрессию грузоподъёмности**, а не мгновенный чит:

1. **Уровни** — пассивный бонус, растёт с уровнем персонажа.
2. **Рюкзаки** — цепочка улучшений T1→T5 из редких материалов разных актов (ПКМ → «Использовать» на пустом рюкзаке).
3. **Инфернальная ветка** — T3-I→T5-I, сильнее обычной, но требует морального выбора (Infernal Iron Карлах, Mithral Ore, Hag's Hair).
4. **Капли (эссенции)** — предметы-капли, которые персонаж втирает в мышцы: навсегда дают плоские кг. С боссов — разовая награда, с обычных врагов (элиток/минибоссов) — редкий повторяемый дроп («Мутная» +1, «Плотная» +2).

Бонус рюкзака получает **только тот персонаж, у которого рюкзак в инвентаре**. Это не аура на партию. Из нескольких рюкзаков действует **только лучший**. Эссенции и уровень складываются с ним.

---

## 2. Математика грузоподъёмности

- База: `STR × 7 кг` (`EncumberedMultiplier 7`, `HeavilyEncumberedMultiplier 9`).
- Единственный доступный буст — `CarryCapacityMultiplier(x)`, поэтому **все бонусы мультипликативны**.
- Итог: `STR × 7 × level × best_pack × essence1 × essence2 × ...`.

### Уровневые пассивы

| Уровни | Пассив | Множитель |
|---|---|---|
| 3–5 | `ZC_LVL_1` | ×1.10 |
| 6–8 | `ZC_LVL_2` | ×1.20 |
| 9–11 | `ZC_LVL_3` | ×1.30 |
| 12 | `ZC_LVL_4` | ×1.40 |

До 3 уровня бонуса нет.

### Обычная цепочка рюкзаков

| Тир | Пассив | Множитель |
|---|---|---|
| T1 | `ZC_PACK_T1` | ×1.15 |
| T2 | `ZC_PACK_T2` | ×1.28 |
| T3 | `ZC_PACK_T3` | ×1.45 |
| T4 | `ZC_PACK_T4` | ×1.65 |
| T5 | `ZC_PACK_T5` | ×1.90 |

### Инфернальная ветка (заменяет T3→T5)

| Тир | Пассив | Множитель |
|---|---|---|
| T3-I | `ZC_PACK_T3_I` | ×2.55 |
| T4-I | `ZC_PACK_T4_I` | ×2.85 |
| T5-I | `ZC_PACK_T5_I` | ×3.15 |

### Капли (эссенции): плоские кг, навсегда, стекаются

| Капля | EN | Пассив | Иконка | +кг | Источник |
|---|---|---|---|---|---|
| Мутная капля | Murky Drop | `ZC_ESS_MURKY` | E1 | +1 | дроп с врагов ур. ≥ 4 (10%) |
| Плотная капля | Dense Drop | `ZC_ESS_DENSE` | E2 | +2 | дроп с врагов ур. ≥ 8 (5%) |
| Капля яда матриарха | Matriarch's Venom Drop | `ZC_ESS_SPIDER` | E3 | +5 | Phase Spider Matriarch (разово) |
| Капля мифрильной крови | Drop of Mithral Blood | `ZC_ESS_GRYM` | E4 | +10 | Grym (разово) |
| Капля миркулитовой скверны | Drop of Myrkulite Blight | `ZC_ESS_KETHERIC` | E5 | +15 | Apostle of Myrkul (разово) |
| Капля адского пламени | Drop of Infernal Flame | `ZC_ESS_RAPHAEL` | E6 | +25 | Raphael (разово) |

Итог: `(40 + 10×STR) × levelMult × packMult + Σ(count × flat_kg)` (см. §10 «Ёмкость и бусты»).

---

## 3. Улучшение рюкзаков (OnUse; с 21.12 вместо ItemCombos)

### 3.1. Механика

Старый крафт через ванильное «Объединить» (`ItemCombos.txt`) **удалён**: `Public/ZCarry/Stats/Generated/ItemCombos.txt` больше не генерируется и в pak не лежит. Причина: ванильный Combine жёстко завязан на 2 ингредиента + 1 результат, а в цепочке 2 материала + рюкзак-источник (3 предмета), плюс T3 и T4-I имеют по два/шесть вариантов маршрута.

Как устроено:

- На каждом рюкзаке-источнике (7 своих паков: T1–T4, T3-I, T4-I; у T5 и T5-I действия нет) в `GameObjects` добавлен `OnUsePeaceActions` → `Action` (`ActionType int32 7` = Use) → `Attributes`: `Animation ""`, `Conditions ""`, `Consume bool False`, `IsHiddenStatus bool False`, `StatsId = ZC_MARK_UPG_<источник>`, `StatusDuration int32 -1`. Свои паки — не контейнеры (родитель `BASE_LOOT`, `_Loot`), для них пустота выполняется автоматически.
- **Ванильные `OBJ_Backpack`:** 15 шаблонов (`LOOT_GEN_Backpack_*_Posed_A*`) дословно извлечены в `tools/vanilla_backpacks.json` (`name`, `mapkey`, `xml`), `gen_content.py` (`vanilla_rt_xml`) оборачивает каждый как одно-шаблонный `.lsx` в наш `RootTemplates/` с внедрённым `OnUsePeaceActions`. В нём **два** `Action`: сначала `ActionType 1` (Open — чтобы ванильный рюкзак по-прежнему открывался как контейнер; в ванили Open наследуется от `BASE_CONT`), затем `ActionType 7` (Use → `ZC_MARK_UPG_VANILLA`). **Проверено в игре 21.12:** overrides перекрывают базовые RT, пункт «Использовать» появляется; осталось проверить, что вместе с ним в ПКМ есть «Открыть» и открытие работает (сборка `2026-12-21.2-onuse`). В pak 29 RT `.lsf`: 8 паков + 6 эссенций + 15 ванильных overrides.
- Всего RT-файлов-исходников 29 `.lsx`; `validate.py` проверяет `OnUsePeaceActions` у всех 29 (`Consume True` только у эссенций, `Consume False` у 7 своих источников и 15 overrides, у T5/T5-I действий нет), что у каждого vanilla override действия `[('1', None, None), ('7', ZC_MARK_UPG_VANILLA, 'False')]`, 1 `GameObjects` и ссылка на `OBJ_Backpack`.

### 3.2. Маршруты (7 источников, 13 записей; `UPGRADES` в `tools/gen_content.py`)

| Источник (ключ) | stats id источника | Материалы (stats id) | Результат | Ключ маршрута | Бонус |
|---|---|---|---|---|---|
| `VANILLA` | любой из 15 RT `OBJ_Backpack` | 1-й слот: `OBJ_Rope` **или** `OBJ_Rope_Pier`; 2-й: `ALCH_Ingredient_Part_SpiderGland` | `OBJ_ZC_Pack_T1` (Латаная котомка) | `T1` | ×1.15 |
| `T1` | `OBJ_ZC_Pack_T1` | `ALCH_Ingredient_Part_WoodBark` + `OBJ_Crystal_PurpleFluorite_Shard` | `OBJ_ZC_Pack_T2` (Кристальная котомка) | `T2` | ×1.28 |
| `T2` | `OBJ_ZC_Pack_T2` | `ALCH_Ingredient_Mushroom_ShadowrootSac` + `ALCH_Ingredient_Loot_DivineBoneShard` | `OBJ_ZC_Pack_T3` (Костяная котомка) | `T3` | ×1.45 |
| `T3` | `OBJ_ZC_Pack_T3` | маршрут 1: `ALCH_Ingredient_Loot_BehirScales` + `ALCH_Ingredient_Loot_WyvernStinger` → `OBJ_ZC_Pack_T4` (Чешуйчатый вьюк); маршрут 2: `OBJ_InfernalPlate` + `UNI_PUZ_MithralOre` → `OBJ_ZC_Pack_T3_I` (Сбруя Обугленного) | T4 / T3-I | `T4`, `T3_I` | ×1.65 / ×2.55 |
| `T4` | `OBJ_ZC_Pack_T4` | `ALCH_Ingredient_Loot_XornScales` + `ALCH_Ingredient_Loot_CloudGiantFinger` | `OBJ_ZC_Pack_T5` (Вьюк титана) | `T5` | ×1.90 |
| `T3_I` | `OBJ_ZC_Pack_T3_I` | `OBJ_InfernalPlate_B` + `GLO_SoulCoin` | `OBJ_ZC_Pack_T4_I` (Хребет из обогащённого железа) | `T4_I` | ×2.85 |
| `T4_I` | `OBJ_ZC_Pack_T4_I` | любая одна из 6 `QUEST_HAG_HagHair_<Ability>` (порядок `HAG_ABILITIES`: Strength, Constitution, Dexterity, Intelligence, Wisdom, Charisma) + `ALCH_Ingredient_Loot_DivineBoneShard` | `OBJ_ZC_Pack_T5_I` (Прядь ведьмы) | `T5_I_1`..`T5_I_6` | ×3.15 |

Правила маршрутов:
- T3: сначала пробуется T4 (`BehirScales + WyvernStinger`), и только если их нет — T3-I (`InfernalPlate + MithralOre`); если в инвентаре есть оба набора, побеждает T4.
- T4_I: перебор 6 вариантов волос в фиксированном порядке `HAG_ABILITIES` (любой вариант + `DivineBoneShard`).
- Материалы ищутся среди предметов инвентаря персонажа (по stats id), по одному предмету на слот; один и тот же экземпляр не может закрыть два слота (в T4_I волосы и кость — разные stats, так что не пересекаются).
- Веревка: у ванили **перекрёстные пары stats↔RT** — статы `OBJ_Rope` указывают `RootTemplate` `TOOL_Rope_A` (`63400c5f-…`, у RT `Stats=OBJ_Rope_Pier`), статы `OBJ_Rope_Pier` — `DEC_HAR_Pier_Rope_A` (`df2f61bb-…`, у RT `Stats=OBJ_Rope`); есть ещё `PUZ_GEN_Rope_A_3H_A` (`5d5dcb6d-…`, `Stats=OBJ_Rope`). Поэтому слот 1 T1 принимает оба stats id (`OBJ_Rope`, `OBJ_Rope_Pier`) — подходит любая верёвка.
- `OBJ_Sack` (Burlap Sack) — мировой контейнер (`InventoryType 5`), в инвентарь не кладётся; база T1 = `OBJ_Backpack` (вариант A, утверждён 17.12). `Silk Gland` = `ALCH_Ingredient_Part_SpiderGland`.
- Все 22 stats id маршрутов (21 ингредиент — включая оба stats верёвки и 6 волос — плюс `OBJ_Backpack`) существуют в ванильных статах; `validate.py` сверяет по дампам `H:\Temp\opencode\bg3x\allstats`.

### 3.3. Инфернальная ветка (от T3, утверждена пользователем)

| Тир | Название (RU / EN) | Улучшение | Что теряешь | Бонус |
|---|---|---|---|---|
| T3-I | Сбруя Обугленного / Harness of the Scorched | пустой T3 + `OBJ_InfernalPlate` (Адское железо) + `UNI_PUZ_MithralOre` (Мифрильная руда) | апгрейд Карлах и один предмет из Адамантиновой кузни | ×2.55 |
| T4-I | Хребет из обогащённого железа / Enriched Iron Spine | пустой T3-I + `OBJ_InfernalPlate_B` (Обогащенное адское железо) + `GLO_SoulCoin` (Монета души) | редчайший металл Акта 3 + топливо Карлах | ×2.85 |
| T5-I | Прядь ведьмы / Witch's Braid | пустой T4-I + `QUEST_HAG_HagHair_*` (любой из 6) + `ALCH_Ingredient_Loot_DivineBoneShard` | +1 к характеристике навсегда | ×3.15 |

- Моральные предупреждения — в описаниях паков (RU+EN, `gen_content.py`):
  - T3-I: «Mithral Ore всего 2 на игру, и он нужен для Adamantine Forge; Infernal Iron нужен Карлах».
  - T4-I: «Enriched Infernal Iron нужен Карлах; Soul Coin — её топливо».
  - T5-I: «Hag's Hair — уникальная награда, +1 к характеристике навсегда».
- В описаниях/тултипах паков — строки «Получение: ПКМ по пустому … → «Использовать», имея …» и «Улучшение: ПКМ → «Использовать» эту пустую …» (EN: `Obtained: right-click Use …` / `Upgrade: right-click Use …`); у T5/T5-I строки «Улучшение» нет. Старые «Craft:/Upgrade:»-рецепты из описаний убраны.

### 3.4. Алгоритм Lua `processUpgrade` и сообщения

`ZCarry_Data.lua` (генерируется `gen_content.py`):
- `Data.upgrades[srcKey] = { marker, sourceStats, sourceRt, need = {handle, fallback}, routes = { {key, result, resultRt, resultName, ok = {handle, fallback}, materials = { {stats={…}}, … }}, … } }` — 7 источников, 13 маршрутов; у `VANILLA` `sourceRt` — 15 mapkey ванильных рюкзаков, у остальных — `rt_guid` своего пака.
- `Data.markerToUpgrade[marker] = srcKey` (7), `Data.upgradeMessages = { noPack, notEmpty, ambiguous }` (3).
- Все 23 handle (`need` ×7, `ok` ×13, generic ×3) есть в EN и RU локализации (`tools/loca/{en,ru}.tsv`, по 115 ключей).

`ZCarry.lua`:
1. `collectItems(guid)` дополнительно возвращает `itemList` (`{uid, stats, tpl, depth, container, empty, diag}`). Пустота (сборка `2026-12-21.2-onuse`): не-контейнер (`container == false`, в т.ч. все свои паки T1–T4_I) — `empty = true` (в него нельзя ничего положить); для контейнера основной источник — `Osi.IsInventoryEmpty(uid, 1)` (ваниль так проверяет лутбэги: `_Greevers_Little_Helpers.txt`, `IsInventoryEmpty(_Lootbackpack,1)`; `1` = пусто), при ошибке — `IsInventoryEmpty(uid, 0)`, затем fallback-скан `InventoryOwner.Inventories[*]`/`PrimaryInventory` → `InventoryContainer.Items[*].Item` (ошибка чтения → не пуст, fail-closed). В лог пишется `upgrade cand: stats=… tpl=… container=… empty=… [isContainer=1 is1=… i0=… scan=…]`. Причина прошлой ошибки «pack not empty» на пустом рюкзаке — ложное срабатывание старого скана `InventoryOwner` (и `empty=false` для не-контейнеров); теперь это видно в логе.
2. `onStatusApplied`: маркер из `Data.markerToUpgrade` → лог `upgrade marker status seen`, вызов `pcall(processUpgrade, char, status, srcKey)`, затем в любом случае `Osi.RemoveStatus(char, status)` (с маркером-статусом на персонаже; ошибки логируются).
3. `processUpgrade`:
   - кандидаты — записи `itemList` со stats из `sourceStats` или tpl из `sourceRt`; пусто → `noPack` («рюкзак-источник не найден в инвентаре»);
   - `emptyCands` — кандидаты с `empty == true`; пусто → `notEmpty` («Рюкзак должен быть пуст перед улучшением.»);
   - выбор: первый пустой кандидат, у которого `tpl` встречается среди **всех** кандидатов ровно 1 раз; иначе → `ambiguous` («Найдено несколько одинаковых рюкзаков — оставьте один для улучшения.») — консервативно, чтобы `Osi.TemplateRemoveFrom` (выбирает по GUID шаблона) не удалил не тот экземпляр;
   - материалы: первый маршрут по порядку `routes`, для которого каждый слот находится отдельным предметом из `itemList` (кроме выбранного рюкзака); иначе → `upg.need`;
   - успех: `Osi.TemplateRemoveFrom(chosen.tpl, char, 1)`, для каждого материала `Osi.TemplateRemoveFrom(pick.tpl, char, 1)`, `Osi.TemplateAddTo(route.resultRt, char, 1, 1)` (при ошибке добавления — лог и выход без уведомления); лог `upgrade ok: <src> -> <result> route=<key> pack=<tpl> materials=<n> char=<guid>`; уведомление `route.ok`; `recomputeAll()`.
4. Уведомления: `notifyMsg(char, msg, tag)` → `upgradeMsgText` (`Ext.Loca.GetTranslatedString(handle, fallback)` в `pcall`, при пустом результате — `fallback`) → `Osi.ShowNotification(char, text)`; лог `notify <guid> [<tag>]: <text>`.

Ключи сообщений (`upgradeMsgText`): generic `noPack` / `notEmpty` / `ambiguous`, `need` — из `Data.upgrades[srcKey].need`, `ok` — из маршрута (`tag` = `nopack`/`notempty`/`ambiguous`/`need`/`ok:<route.key>`).

### 3.5. Крафт на верстаке ZFrame (с 22.12, сборка `2026-12-21.6-zfcraft`)

Помимо OnUse, те же улучшения доступны как рецепты верстака ZFrame (F7). Мод `ZFrame` — **мягкая зависимость**: без него ZCarry работает как раньше (только OnUse).

- **Изоляция Lua-сред модов:** ZCarry не может вызвать `ZFrame.Craft` напрямую (у каждого мода свой глобальный env). Поэтому ZCarry кладёт JSON-пак рецептов в `<Script Extender>\CraftRecipes\ZCarry.json`, а ZFrame (сборка `2026-12-22.3-iconfix`, `Server/Craft.lua`) читает все `CraftRecipes/*.json` при бутстрапе, на `SessionLoaded` и ещё раз через 1.5 с после `SessionLoaded` (перекрывает любой порядок загрузки; неизменившийся файл не перечитывается, регистрация с `replace = true`, проверка `Ext.Mod.IsModLoaded(modUuid)`; если `FindFiles` недоступен — fallback на `ZCarry.json`).
- Модуль ZCarry: `Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry_Craft.lua` (подключается в `BootstrapServer.lua` после `Server/ZCarry.lua`); пишет пак на бутстрапе и переписывает на `SessionLoaded`, только если JSON изменился (локализованные имена).
- Рецепты строятся из `Data.upgrades` (источник + материалы → результат), порядок источников `VANILLA, T1, T2, T3, T3_I, T4, T4_I`. Бесформенные (`shapeless = true`), `result = { stats = route.result, amount = 1 }`.
- Ингредиенты: `{ any = sourceStats + sourceRt, amount = 1 }` (источник — любой из stats/RT), материалы — по одному ингредиенту на слот; один вариант — строка stats id, несколько — `{ any = { ... } }`.
- Маршруты с одинаковым источником/результатом и числом слотов, отличающиеся только одним слотом, сливаются в один рецепт: 6 маршрутов `T4_I → T5_I` (разные волосы карги) → `zc_upg_t4_i_t5_i` (`any` из 6 волос + `ALCH_Ingredient_Loot_DivineBoneShard`).
- 8 рецептов: `zc_upg_vanilla_t1`, `zc_upg_t1_t2`, `zc_upg_t2_t3`, `zc_upg_t3_t4`, `zc_upg_t3_t3_i`, `zc_upg_t3_i_t4_i`, `zc_upg_t4_t5`, `zc_upg_t4_i_t5_i`.
- `name` — локализованное имя результата (`Ext.Stats.Get` → `RootTemplate` → `Ext.Template.GetRootTemplate` → `DisplayName.Handle.Handle` → `Ext.Loca.GetTranslatedString`); fallback — `route.resultName` (EN).
- Логи ZCarry: `zframe recipes: wrote 8 recipes -> CraftRecipes/ZCarry.json (ids...) [bootstrap]`, при смене имён — `updated ... [SessionLoaded]`; ошибка — `zframe recipes: failed to write ...`. Логи ZFrame: `craft: external recipes: ZCarry -> 8 ok, 0 errors (version=...)`, `craft: external recipes reload (...): 8 registered, 0 errors, total recipes=10`; ошибки — `craft: external recipe error (...)`.
- Пустой контейнер: `Inventory.Consume` (ZFrame) не списывает непустые контейнеры — заполненный ванильный `OBJ_Backpack` верстаком не расходуется (`check` → `insufficient`), как и в OnUse.
- Известное ограничение UI: «recipe items»/`craft.recipes` знают только первый вариант `any` (например, `OBJ_Rope` и первые волосы карги); альтернативы матчатся сервером при ручной раскладке / `Filter: all items`.

---

## 4. Капли (эссенции)

### 4.1. Дроп

Lua слушает `Died` (arity 1) и получает `Osi.GetTemplate(character)`.

**Разовый дроп с боссов** (флаг в ModVar `drops`, повторный килл/reload не дублирует):

| Босс | RootTemplate GUID | Капля |
|---|---|---|
| Phase Spider Matriarch (`Phase_Spider_Queen`) | `6047fffd-f7d3-4956-8b7a-ef82c08f8867` | SPIDER |
| Grym (`UND_AdamantineGolem`) | `fb70bad0-9438-47c3-84dc-d9c6718ca4c5` | GRYM |
| Ketheric / Apostle of Myrkul (`ApostleOfMyrkul`) | `760f2d17-de55-4f38-83c1-279399b22096` | KETHERIC |
| Raphael (`LOW_Raphael_MonsterForm`) | `f5e9cb22-70c4-46ba-bff8-ed9fe8dfb1c8` | RAPHAEL |

**Повторяемый массовый дроп** (`Data.massDrops` в `ZCarry_Data.lua`): при смерти любого врага, который не босс и не член партии/хост, бросается шанс; правила идут от сильного к слабому, максимум одна капля за смерть; уровень жертвы — `Osi.GetLevel(victim)`:

| Капля | Мин. уровень | Шанс |
|---|---|---|
| DENSE (Плотная) | 8 | 5% |
| MURKY (Мутная) | 4 | 10% |

При уровне ≥ 8 сначала бросается DENSE (5%), затем MURKY (10% от оставшегося). Повторные капли в `drops` не пишутся. Лог: `drop: MURKY (<template>, lvl=N) -> corpse|ground|host <guid>`.

> **Шансы восстановлены (финальная сборка `2026-12-21.5-reload`):** 21.12 для теста места дропа шансы временно поднимались до 100% (`.2`/`.3`); после подтверждения пользователем (`.3`, 21.12) возвращены `0.05` (DENSE) и `0.10` (MURKY) в `MASS_DROPS` (`tools/gen_content.py`); `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`. `validate.py` → `VALIDATION OK`.

Куда падает (`dropItem(rt, victim, host)`, сборка `.3` — по замечанию пользователя «капля должна быть в луте, а не в инвентаре»): 1) в инвентарь жертвы (`Osi.TemplateAddTo(rt, victim, 1, 0)`) — капля видна в окне лута трупа; 2) если не вышло — на землю в точке трупа (`Osi.GetPosition(victim)` → `Osi.CreateAt(rt, x, y, z, 0, 0, "", "")`, 7 аргументов); 3) если и это не вышло — в инвентарь хоста (крайний fallback, чтобы дроп не пропал). Так же для боссовых капель. В лог пишется, куда именно легло (`corpse` / `ground` / `host`) и guid трупа. В `.2` капля падала сразу в инвентарь хоста (`TemplateAddTo(rt, host, 1, 1)`) — пользователь подтвердил, что дроп работает (100% TEMP: lvl 8 → DENSE, lvl 5 → MURKY, lvl 3 → ничего), но спросил, почему не в луте. **Проверено в игре 21.12 (`.3`, пользователь):** капли «Мутная капля» и «Плотная капля» видны в окне лута трупа («Гоблин-драчун»), пользователь: «Всё, заебись».

### 4.2. Использование

Капля — расходуемый предмет с `OnUsePeaceActions` (как Soul Coin): `ActionType 7`, `StatsId` = маркер-статус, `StatusDuration -1`, `Consume True`.

Маркер-статусы: `ZC_MARK_MURKY`, `ZC_MARK_DENSE`, `ZC_MARK_SPIDER`, `ZC_MARK_GRYM`, `ZC_MARK_KETHERIC`, `ZC_MARK_RAPHAEL` (в `Status_BOOST.txt`).

Lua слушает `StatusApplied` (arity 4):
1. если статус — наш маркер, увеличивает счётчик `essences[charGuid][key]` (ModVar) и вызывает `recomputeAll()`;
2. выдаёт пассив `ZC_ESS_*` для отображения в листе персонажа (`Osi.AddPassive`);
3. удаляет маркер (`Osi.RemoveStatus`);
4. `flat = Σ count × flat_kg`; при `SessionLoaded` / `LevelGameplayStarted` пассивы и динамический множитель восстанавливаются из ModVars.

Стаки: каждая следующая капля того же вида снова добавляет свои кг (счётчик хранится в ModVars).

---

## 5. ID и имена

### Предметы (stats id / RT)

- `OBJ_ZC_Pack_T1` … `OBJ_ZC_Pack_T5`
- `OBJ_ZC_Pack_T3_I`, `OBJ_ZC_Pack_T4_I`, `OBJ_ZC_Pack_T5_I`
- `OBJ_ZC_Essence_Murky`, `OBJ_ZC_Essence_Dense` (новые капли)
- `OBJ_ZC_Essence_Spider`, `OBJ_ZC_Essence_Grym`, `OBJ_ZC_Essence_Ketheric`, `OBJ_ZC_Essence_Raphael` (id/RT/пассивы/маркеры сохранены ради совместимости сейвов; изменены только названия, описания и иконки)

RT-файлы: `Public/ZCarry/RootTemplates/<Name>_<guid>.lsx` (+ `.lsf` через `PakTool lsx2lsf`). `MapKey` = guid, `Stats` = stats id, `ParentTemplateId` — ванильный родитель. Всего 29 RT: 8 паков, 6 эссенций, 15 overrides ванильных `OBJ_Backpack` (имя файла `LOOT_GEN_Backpack_*_<mapkey>.lsx`, источник — `tools/vanilla_backpacks.json`; см. §3.1).

Названия инфернальной ветки (RU / EN рабочий):

| Тир | RU | EN |
|---|---|---|
| T3-I | Сбруя Обугленного | Harness of the Scorched |
| T4-I | Хребет из обогащённого железа | Enriched Iron Spine |
| T5-I | Прядь ведьмы | Witch's Braid |

Названия базовых T1–T5 (прописаны в генераторе, ждут утверждения пользователя):

| Тир | RU | EN |
|---|---|---|
| T1 | Латаная котомка | Patched Haversack |
| T2 | Кристальная котомка | Crystalbound Haversack |
| T3 | Костяная котомка | Bonebound Haversack |
| T4 | Чешуйчатый вьюк | Scaled Haversack |
| T5 | Вьюк титана | Titan's Haversack |

### Иконки

- Ключи: `Item_ZCarry_T1..T5`, `Item_ZCarry_T3-I`, `Item_ZCarry_T4-I`, `Item_ZCarry_T5-I`, `Item_ZCarry_E1..E6`.
  Ключ = `Item_ZCarry_` + имя файла без расширения из `assets/img/prozrac/`.
- Атлас: `Public/ZCarry/GUI/Icons_ZCarry.lsx`, текстура `Public/ZCarry/Assets/Textures/Icons/Icons_ZCarry.dds`.
- UUID атласа: `7a1c9e42-3b6d-4e21-9f0a-5cd2b8e4a1f3`.
- Сборка: `python tools/build_atlas.py` (читает `assets/img/prozrac/*.png`).
- Fallback для ещё не нарисованных иконок: `ALIASES = {'E1':'T1','E2':'T2','E3':'T3','E4':'T4'}` в `build_atlas.py` (тот же тайл, свой MapKey). Сейчас `E1.png..E6.png` на месте — алиасы отключены автоматически.

### Пассивы и статусы

- Пассивы: `ZC_LVL_1..4`, `ZC_PACK_T1..T5`, `ZC_PACK_T3_I/T4_I/T5_I`, `ZC_ESS_MURKY/DENSE/SPIDER/GRYM/KETHERIC/RAPHAEL`.
- Статусы-маркеры: `ZC_MARK_MURKY/DENSE/SPIDER/GRYM/KETHERIC/RAPHAEL` (эссенции, `Consume True`) и `ZC_MARK_UPG_VANILLA/T1/T2/T3/T4/T3_I/T4_I` (улучшение рюкзаков, `Consume False`). Все 13 — скрытые `BOOST`-статусы в `Status_BOOST.txt` без `Boosts`.
- Синтаксис буста в `Passive.txt`: `data "Boosts" "CarryCapacityMultiplier(1.15)"`.
- Для видимости в листе персонажа: `data "Properties" "Highlighted"` + `DisplayName`/`Description`/`Icon`.

### Мод

- UUID: `14f1ac3a-72b7-4874-8030-b86f55b2f11f`
- Folder: `ZCarry`
- Version64: `216172782113783812`
- Type: `Add-on`, Target: `Story`
- `Config.json`: `ModTable "ZCarry"`, `FeatureFlags ["Lua"]`, `RequiredVersion 30`.

---

## 6. Реализация Lua

Файлы:
- `Mods/ZCarry/ScriptExtender/Config.json`
- `Mods/ZCarry/ScriptExtender/Lua/BootstrapServer.lua`
- `Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry.lua`
- `Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry_Craft.lua` — регистрация 8 рецептов улучшения в `ZFrame.Craft` (см. §3.5; мягкая зависимость от ZFrame; подключается из `BootstrapServer.lua`).

Логика:
1. `Ext.Vars.RegisterModVariable(ModuleUUID, "essences", { Server = true })` — постоянные эссенции.
2. `Ext.Events.SessionLoaded` + `LevelGameplayStarted` → полный пересчёт.
3. `Ext.Events.Tick` (троттлинг ~0.5–1 с) → пересчёт для партии.
4. Для каждого члена партии (`Osi.DB_PartyMembers:Get(nil)`, плюс хост):
   - уровень → нужный `ZC_LVL_*`;
   - рекурсивный обход `InventoryOwner.PrimaryInventory.InventoryContainer.Items` (и вложенных контейнеров) → множество stats id;
   - выбрать лучший рюкзак (по множителю);
   - эссенции из ModVars;
   - вычислить желаемый набор пассивов, сравнить с текущим (`Osi.HasPassive`), добавить/убрать (`Osi.AddPassive` / `Osi.RemovePassive`).
5. `Died` → разовая капля с босса (флаг в `drops`, ModVars) или бросок массового дропа (`Data.massDrops`, партия/хост пропускаются).
6. `StatusApplied` → если маркер эссенции: выдать пассив капли, снять маркер, сохранить счётчик в ModVars; если маркер `ZC_MARK_UPG_*`: `processUpgrade` (см. §3.4), затем снять маркер. Маркер улучшения снимается в любом случае (и при отказе).
7. `getVars()`: `Ext.Vars.GetModVariables` резолвится один раз и вызывается через `pcall(fn, MOD_UUID)` (без вложенных замыканий); ошибки доступа логируются (троттлинг). При старте пишется `build=...`, `Ext.Vars=...`, `GetModVariables=...`.

Важно:
- Не хранить `Ext.Entity` userdata между тиками — перезапрашивать.
- `Osi.HasPassive` возвращает 1/0.
- `Osi.GetLevel(char)` — уровень.
- `Osi.GetTemplate(char)` — RootTemplate GUID для проверки босса.
- `Osi.TemplateAddTo(templateGuid, charGuid, amount, 0/1)` — выдача предмета.

---

## 7. Локализация

- Файлы: `Localization/English/ZCarry.loca`, `Localization/Russian/ZCarry.loca` (в корне pak, не в `Public`).
- Сборка из TSV: `dotnet tools/PakTool/bin/Release/net8.0/PakTool.dll loca-build <in.tsv> <out.loca>`.
- Ключи RT: `DisplayName`/`Description` = **GUID с дефисами** (как `MapKey`), `version="1"`.
- Ключи статов: `h<guid с g вместо дефисов>;<version>`.
- EN и RU — отдельные TSV → отдельные `.loca`.
- Названия/описания должны быть и в EN, и в RU; иначе в русской игре будут пустые строки.

---

## 8. Сборка и установка

1. Собрать `.loca` (EN/RU).
2. Конвертировать RT `.lsx` → `.lsf` (`PakTool lsx2lsf`).
3. Собрать pak:
   `dotnet PakTool.dll pack <srcRoot> <out.pak>`
   где `<srcRoot>` содержит `Mods/`, `Public/`, `Localization/`.
4. Скопировать pak в `MODS_DIR` (`C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Mods`).
5. Добавить мод в `modsettings.lsx` (или через BG3MM).
6. Запустить игру, проверить `Script Extender` лог, консоль SE (`server`, `!...`).
7. Проверить: уровневый пассив, улучшение T1 (ПКМ → «Использовать» на пустом рюкзаке), смену рюкзака, эссенцию (можно выдать через консоль `Osi.TemplateAddTo`).
8. Если включён ZFrame `2026-12-22.3-iconfix` (F7-верстак): `ZCarry.log` → `zframe recipes: wrote 8 recipes -> CraftRecipes/ZCarry.json (...)`; `ZFrame.log` → `craft: external recipes: ZCarry -> 8 ok, 0 errors`; в консоли SE `!zf.craft recipes` → 8 `zc_upg_*`; крафт на верстаке (см. `docs/workbench_craft_test.md`).

Удаление мода: кастомные предметы и бонусы исчезнут, сейвы останутся рабочими (ожидаемая потеря).

---

## 9. Иконки

- Исходники: `assets/img/prozrac/*.png` — 1024×1024 RGBA с прозрачным фоном (фон вырезает пользователь). Промпты генерации в репозитории не хранятся.
- В игре два типа иконок:
  - **инвентарь / скиллы / пассивы** — тайлы 64×64 в атласе `Public/ZCarry/Assets/Textures/Icons/Icons_ZCarry.dds` (BC3/DXT5, 512×512, 10 mips) + `Public/ZCarry/GUI/Icons_ZCarry.lsx` + привязка `Public/ZCarry/Content/UI/[PAK]_UI/ZCarry_Icons.lsx` (TextureBank, в pak — только `.lsf`);
  - **шапка тултипа (большая)** — `Mods/ZCarry/GUI/Assets/Tooltips/ItemIcons/<Icon>.DDS` (380×380, 1 mip, DX10 BC3) + реестр `Mods/ZCarry/GUI/metadata.lsx` (в pak — только `.lsf`; ключ `Assets/Tooltips/ItemIcons/<Icon>.png`).
- Сборка обоих типов: `python tools/build_atlas.py` (атлас, TextureBank-lsx, тултип-DDS, `metadata.lsx`, превью `assets/img/preview_64.png`); `build.py` конвертирует `Content/UI/[PAK]_UI/*.lsx` → `.lsf` (в pak только `.lsf`).
- Соответствие иконок каплям: `E1` — Мутная (+1), `E2` — Плотная (+2), `E3` — Паук (+5), `E4` — Грим (+10), `E5` — Кетерик (+15), `E6` — Рафаил (+25).
- Паки: `T1..T5`, `T3-I/T4-I/T5-I` (ключ `Item_ZCarry_<stem>`).
- Алиасы `E1→T1 … E4→T4` в `build_atlas.py` — только fallback, пока нет `E*.png`; сейчас на месте все `E1–E6`, алиасы отключены автоматически (в атласе 14 ключей).

---

## 10. Решённые вопросы (не перепроверять)

- `OBJ_Sack` — мировой контейнер (`InventoryType 5`), в инвентарь не кладётся. Поэтому «Burlap Sack» как ингредиент невозможен без отдельного предмета; дефолт — `OBJ_Backpack` (см. 3.2).
- `ALCH_Ingredient_Part_SpiderGland` = «Silk Gland» (проверено по локализации).
- `OBJ_InfernalPlate` = Infernal Iron, `OBJ_InfernalPlate_B` = Enriched Infernal Iron, `OBJ_InfernalPlate_C` = ещё один Infernal Iron.
- `GLO_SoulCoin` — расходуемый предмет (UseConditions `IsKarlach()`), но как материал улучшения это просто предмет в инвентаре.
- `UNI_PUZ_MithralOre` — Mithral Ore, 2 шт. на игру.
- *(устарело 21.12 — Combine/ItemCombos удалён, см. §3)* `ItemCombos.txt` ванильный формат подтверждён (до 4 ингредиентов, без количеств); ванильный Combine жёстко ограничен 2 ингредиентами + 1 результатом, для 3-предметных улучшений не годится.
- Пассивный буст: `Boosts "CarryCapacityMultiplier(x)"` работает.
- Эссенции: `ActionType 7` + маркер-статус + Lua — рабочий подход.
- ModVars: `Ext.Vars.RegisterModVariable` + `GetModVariables`, персистентны в сейве.
- Инвентарь: `Ext.Entity.Get(guid).InventoryOwner.PrimaryInventory.InventoryContainer.Items`, у item — `ServerItem.Stats`.
- BG3SE = `bin\DWrite.dll` (версия 5.0.0.0), API v30. `RequiredVersion 30`.
- *(устарело 21.12: `ItemCombos.txt` удалён из мода; улучшение — OnUse, см. §3)* ItemCombos мода лежал в `Public/ZCarry/Stats/Generated/ItemCombos.txt` (НЕ в `Data/`); формат: `new ItemCombination "Name"` / `data "Type N" "Object"` / `data "Object N" "<stats id>"` / `data "Combine N" "Base"` / `data "Transform N" "Consume"`, затем `new ItemCombinationResult "<Name>_1"` / `data "ResultAmount 1" "1"` / `data "Result 1" "<stats id>"` / `data "PreviewStatsID" "<stats id>"`.
- RT-родитель для паков и эссенций — `c9e45e5a-f089-480b-ab3a-7f5f76dccc3b` (`BASE_LOOT`, Type `item`). Контейнерный `ea8cc72a-e078-4ce7-bd63-14bcf1851f46` (`BASE_CONT_Movable_Pickable`) и `OBJ_Backpack`-шаблон `56427fbf-a074-45eb-9e98-81ef6e377a2c` для паков НЕ использовать (иначе предмет станет контейнером/сумкой). Внешний вид на земле при желании — `VisualTemplate 78f6ab58-a643-1730-c6a7-3e4e1397b64d`, `PhysicsTemplate b239b421-ded0-61aa-5a0c-ae60b6d35424`.
- RT-файлы: LSX v4 (`<version major="4" minor="0" revision="9" build="309" lslib_meta="v1,bswap_guids" />`), `<region id="Templates">` → `<node id="Templates">` → `<children>` → `<node id="GameObjects">`. `DisplayName`/`Description` — `TranslatedString handle="<guid>" version="1"`, `Icon`, `LevelName ""`, `MapKey`, `Name`, `ParentTemplateId`, `Stats`, `Tooltip`, `Type`, `_OriginalFileVersion_ int64`. В pak кладём только `.lsf` (через `PakTool lsx2lsf`); `meta.lsx` и `GUI/*.lsx` остаются `.lsx`.
- Локализация: `.loca` в `Localization/English/ZCarry.loca` и `Localization/Russian/ZCarry.loca` в корне pak, собирается `PakTool loca-build <tsv> <loca>`; TSV `key<TAB>value`, `\n` не использовать — для переносов `<br>`. Ключ для RT-handle = GUID с дефисами; для stats-handle `h<guid с g>;1` ключ = без `;1`. Кириллица в PS-консоли ломается, но файлы пишутся нормально (`PYTHONIOENCODING=utf-8`).
- Пассивки: `new entry "ZC_..."` / `type "PassiveData"` / `DisplayName`/`Description` как `h<guid-g>;1` / `Icon "<ключ атласа>"` / `Properties "Highlighted"` / `Boosts "CarryCapacityMultiplier(x)"`.
- Эссенции: `OnUsePeaceActions` → `Action` (`ActionType int32 7`) → `Attributes` (`Animation FixedString ""`, `Conditions LSString ""`, `Consume bool True`, `IsHiddenStatus bool False`, `StatsId ZC_MARK_*`, `StatusDuration int32 -1`). Маркер-статусы — в `Status_BOOST.txt`, `type "StatusData"`, `StatusType "BOOST"`, `StackId`, `StackType "Overwrite"`, `StatusPropertyFlags "DisableCombatlog;DisableOverhead;DisablePortraitIndicator;IgnoreResting"`. Улучшение рюкзаков (21.12): те же `OnUsePeaceActions`, но `Consume bool False`, `StatsId = ZC_MARK_UPG_*`; стоят на 7 наших паках-источниках и 15 overrides ванильных `OBJ_Backpack`; у T5/T5-I действий нет.
- Иконки: ванильные `PassiveFeature_*` НЕ в извлечённом `Icons_Skills.lsx` (там только 1018 `Action_*`/`Status_*`) → все пассивки/статусы используют собственные ключи атласа `Item_ZCarry_*`. UUID атласа `7a1c9e42-3b6d-4e21-9f0a-5cd2b8e4a1f3`.
- BG3SE: `Ext.Vars.RegisterModVariable(uuid, name, {Server=true, Persistent=true, WriteableOnServer=true})`, `Ext.Vars.GetModVariables(uuid)` (менять таблицу целиком, чтобы пометить dirty); события: `Ext.Events.SessionLoaded:Subscribe`, `Ext.Osiris.RegisterListener("LevelGameplayStarted", 2, "after", fn)`, `Ext.Osiris.RegisterListener("Died", 1, "after", fn)`, `Ext.Osiris.RegisterListener("StatusApplied", 4, "after", fn)`; тик — `Ext.Events.Tick:Subscribe(fn)`, время — `Ext.Utils.MonotonicTime()`; создание предмета — `Osi.TemplateAddTo(templateGuid, targetGuid, amount, notify)`; пассивки — `Osi.AddPassive` / `Osi.HasPassive` (1/0) / `Osi.RemovePassive`.
- Партия: `Osi.DB_PartOfTheTeam:Get(nil)` + `Osi.DB_Players:Get(nil)` (строка `[1]`=guid; пропускать `dummy`/`jergalavatar`). Инвентарь: `entity.InventoryOwner.Inventories[i].InventoryContainer.Items[k].Item`, вложенные контейнеры — `item.InventoryOwner ~= nil`; статы предмета — `item.ServerItem.Stats`. Не хранить userdata между тиками (scoped userdata!).
- Шаблоны боссов (для дропа эссенций): `Phase_Spider_Queen` `6047fffd-f7d3-4956-8b7a-ef82c08f8867`; `UND_AdamantineGolem` (Грим) `fb70bad0-9438-47c3-84dc-d9c6718ca4c5`; `ApostleOfMyrkul` (Кетерик) `760f2d17-de55-4f38-83c1-279399b22096`; `LOW_Raphael_MonsterForm` `f5e9cb22-70c4-46ba-bff8-ed9fe8dfb1c8`.
- Названия ингредиентов RU (из Russian.pak): Backpack=Рюкзак, Rope=Веревка, Silk Gland=Паутинная железа, Wood Bark=Древесная кора, Purple Fluorite Shard=Осколок фиолетового флюорита, Shadowroot Sac=Мешочек тенекорня, Divine Bone Shard=Осколок божественной кости, Behir Scales=Чешуя бехира, Wyvern Stinger=Жало виверны, Xorn Scales=Чешуя зорна, Cloud Giant Finger=Палец облачного великана, Infernal Iron=Адское железо, Enriched Infernal Iron=Обогащенное адское железо, Mithral Ore=Мифрильная руда, Soul Coin=Монета души, Auntie Ethel's Hair=Волосы тетушки Этель.
- `build_atlas.py` — атлас собирается из `assets/img/prozrac/*.png`; имя ключа = `Item_ZCarry_` + имя файла. Сейчас в `assets/img/prozrac` 14 исходников: `T1..T5`, `T3-I/T4-I/T5-I`, `E1..E6`. `ALIASES` (E1→T1..E4→T4) — только fallback на случай отсутствия `E*.png`.
- `PakTool.cs` `LocaBuild` падал с `NullReferenceException` на `res.Entries.Add` (у нового `LocaResource` `Entries == null`) → исправлено на `new LocaResource { Entries = new List<LocalizedText>() }`; после правок `Program.cs` пересобирать `dotnet build -c Release` в `tools/PakTool`.
- **LSF-версия (важно):** `PakTool lsx2lsf` писал `LSFVersion.VerBG3` = 4 (`LSOF\x04...`), а актуальный BG3 (Patch 8) грузит RT только в `LSFVersion.VerBG3Patch3` = 7 (`LSOF\x07...`) — у всех рабочих модов (5eSpells, SecretScrolls, Elven и др.) RT в v7. С v4 шаблоны не регистрировались: `Osi.TemplateAddTo("<наш guid>", ...)` молча ничего не добавлял, хотя ванильные guid работали. Исправлено на `VerBG3Patch3`; проверять первые 8 байт `.lsf` из pak: `LSOF\x07\x00\x00\x00`. Pak-версия LSPK V18 (0x12) и `.loca` — как у ванильных/рабочих модов.
- Логи Lua: `ZCarry.lua` пишет `[ZCarry] ...` и в консоль SE (`Ext.Utils.Print`), и в файл `ZCarry.log` в папке `Script Extender\` (`Ext.IO.AppendFile`), т.к. `ScriptExtenderLog.txt` при `CreateConsole: true` не создаётся. По нему проверять: `server script loaded`, `session loaded`, `marker status seen`, `essence applied`, `reconcile ...`.
- Иконки: у BG3 нет отдельной «большой» иконки предмета — все ванильные и модовые атласы предметов/скиллов используют тайлы **64×64** (`TextureAtlasIconSize 64×64`), и тултип при наведении растягивает тот же тайл. `assets/img/prozrac/*.png` (1024 RGBA) — единственный источник для `build_atlas.py`; `assets/img/tiles64/` — только превью-выгрузка 64px, руками её править не нужно. `E1..E6` = иконки 6 капель (см. §9).
- Генератор контента: `tools/gen_content.py` (единый источник: паки, эссенции, уровни, маршруты улучшений, тексты; GUID = uuid5 от UUID мода; пишет stats, RT `.lsx` (+15 overrides из `tools/vanilla_backpacks.json`), `tools/loca/{en,ru}.tsv`, `Lua/Server/ZCarry_Data.lua`; удаляет устаревший `ItemCombos.txt`). Сборка: `tools/build.py [--no-gen] [--install]`; проверка: `tools/validate.py`; включение в `modsettings.lsx`: `tools/enable_mod.py [--disable]` (делает `modsettings.lsx.bak_ZCarry_<ts>`).
- Установлено: `Mods\ZCarry.pak` (собран `tools/build.py`, 25 файлов), `modsettings.lsx` дополнен записью ZCarry (бэкап `modsettings.lsx.bak_ZCarry_20261217_132631`). Первый тест в игре (17.12, ~18:45) не сработал из-за LSF v4 — пересобрано на v7 (+ `Combine 1 Base` во всех 13 комбо, лог в `ZCarry.log`, `normGuid`). `dist\ZCarry.pak` (59 215 байт, 18:58:38) проверен: все 12 RT `LSOF\x07`, 13× `Combine 1 Base`, новый Lua внутри. Установить пока нельзя: `Mods\ZCarry.pak` (старая сборка 13:28) заблокирован запущенной игрой (PID 19404); переустановка после закрытия игры.
- Решено пользователем (17.12): T1 = `OBJ_Backpack` (вариант A); названия T1–T5 утверждены. Иконки эссенций `E1..E6` сделаны пользователем 18.12 (в `build_atlas.py` алиасы отключились сами).
- Статы: паки — `using "_Loot"` (RootTemplate, Rarity, Weight 0.5, ValueOverride, InventoryTab Misc, MinAmount/MaxAmount 1); эссенции — `using "_Consumable"` (Weight 0.1, InventoryTab Consumable). RT паков и эссенций: `ParentTemplateId BASE_LOOT`, `Tooltip 2`, без VisualTemplate/PhysicsTemplate (наследуется от BASE_LOOT).
- **Ёмкость и бусты (важно, 17.12):** базовая грузоподъёмность = `40 + 10 × STR` кг (bg3.wiki + `Shared_Data`: `CarryWeightBase 40`, `CarryWeightPerStr 10000`); движок применяет **только один, самый большой** `CarryCapacityMultiplier` (бусты не перемножаются и не складываются; исключение — Vaprak's Greed + Human Versatility). Поэтому отдельные пассивки уровня/пака/эссенции в движке давали максимум, а не произведение. Решение: на персонажа вешается один скрытый динамический пассив `ZC_ESSDYN_<int(M*1e6)>` с `Boosts "CarryCapacityMultiplier(M)"`, где `M = L × P + F / (40 + 10×STR)`; итог = `(40+10×STR) × L × P + F`. Пассив создаётся в Lua: `Ext.Stats.Create(id, "PassiveData", "ZC_DYN_BASE")`, `stat.Boosts = ...`, `stat:Sync()`, `Osi.AddPassive`; старый id удаляется при изменении M. Текущий id хранится в ModVar `dynpassive` (charGuid → id). Статические пассивки уровня/паков остаются `Highlighted` с `Boosts` (для листа персонажа; динамический всегда ≥), эссенции — `Highlighted` **без** `Boosts` (только отображение). В лог пишется `carry dyn <guid>: passive=... str=... base=... L=... P=... flat=...kg M=... applied=...`.
- **Капли (решение пользователя 17.12, расширено 18.12):** только плоские кг, не проценты: Murky +1, Dense +2 (массовый дроп; 18.12 снижено с +3 по решению пользователя), Spider +5, Grym +10, Ketheric +15, Raphael +25 (разово с боссов). Формула итога: `(40+10×STR) × levelMult × packMult + Σ count × flat_kg`. В `ZCarry_Data.lua`: `essences[key] = {passive, marker, flat, rt}`, `markerToEssence`, `packMult[passive]`, `levelPassives[i].mult`, `dynamicTemplate = "ZC_DYN_BASE"`, `carryBase 40`, `carryPerStr 10`, `bossDrops[<boss rt guid>] = {key, rt}`, `massDrops = { {key, minLevel, chance}, ... }` (сильные правила первыми). Названия: Мутная капля / Murky Drop, Плотная капля / Dense Drop, Капля яда матриарха / Matriarch's Venom Drop, Капля мифрильной крови / Drop of Mithral Blood, Капля миркулитовой скверны / Drop of Myrkulite Blight, Капля адского пламени / Drop of Infernal Flame. В описаниях — «вотрите в мышцы» / «Rub it into your muscles», навсегда +N кг, складывается с другими каплями; у боссовых — «разовая награда», у массовых — «иногда выпадает из … врагов».
- **Иконки тултипа (фикс «Латаная котомка без иконки»):** атлас `Public/ZCarry/GUI/Icons_ZCarry.lsx` + `Icons_ZCarry.dds` — для иконок инвентаря/скиллов; шапка тултипа берёт отдельные файлы `Mods/<Mod>/GUI/Assets/Tooltips/ItemIcons/<Icon>.DDS` (380×380, 1 mip; ваниль/ETTC — DX10 BC7 dxgi 98, у нас DX10 BC3_UNORM dxgi 77, 144 548 байт) и реестр `Mods/<Mod>/GUI/metadata.lsf` (LSOF v7; `config/entries/Object` с `MapKey = Assets/Tooltips/ItemIcons/<Icon>.png` — **ключ заканчивается на `.png`**, как у ванили/ETTC, хотя физический файл `.DDS`; дочерний `entries`: `h 380`, `mipcount 1`, `w 380`). `build_atlas.py` генерирует и DDS, и `Mods/ZCarry/GUI/metadata.lsx`; `build.py` конвертирует `metadata.lsx` → `metadata.lsf` (`lsx2lsf`) и кладёт в pak только `.lsf`. 17.12: ключ исправлен с `.DDS` на `.png`; 18.12: атлас и тултип-иконки пересобраны с настоящими E1–E6 (14 ключей).
- **Стабильность пака и стаки эссенций (17.12, после 3-го теста):** сканирование инвентаря переписано (`collectItems`: `Data.StatsId` + `ServerItem.Stats` + шаблон `ServerItem.Template.Id`/`Osi.GetTemplate`, `pairs` по `Inventories`/`PrimaryInventory`, `Osi.TemplateIsInInventory` как доп. проверка) + дебаунс `packTracker`: бонус пака снимается только после `PACK_RELEASE_MISSES` пустых сканов подряд (сейчас 3 ≈ 1.2 с), обнаружение применяется сразу. Эссенции: ModVar `essences[guid][key] = count` (старое `true` = 1), `flat = Σ count × flat`; повторное использование увеличивает count и снова добавляет кг. Памятка по механикам/API — `BG3_MECHANICS.md`.
- **Баг ModVars (17.12, после 4-го теста):** `Ext.Vars.GetModVariables()` возвращает userdata-прокси (`type(vars) == "userdata"`), а не таблицу; наша проверка `type(vars) == "table"` в `getVars()` всегда была false → все чтения/записи ModVar молча не работали: счётчик эссенций каждый раз читался пустым (`count=1` при каждом использовании), `drops` не сохранялись. Исправлено: `getVars` больше не проверяет `type(vars) == "table"`; ошибки записи/`DirtyModVariables` логируются. (Замена на `vars ~= nil` тогда же, 19:48, оказалась новой граблей — см. следующую запись: сравнение прокси с nil кидает ошибку.) В `carry dyn` входит `applied` (лог `applied=false` → `applied=true` на следующем тике). Иконки в шапке тултипа работают (подтверждено скриншотами 4-го теста).
- **Стабилизация ModVars и дропы (18.12, сборка `2026-12-18.2-drops`, 751 127 байт, 19:12:12):** предыдущие сборки падали на рантайме `ZCarry.lua:89` / `:115: attempt to call a nil value` — **причина найдена: сравнение прокси ModVars с nil** (`vars ~= nil` / `vars == nil`): метатаблица прокси превращает сравнение в вызов и кидает ошибку. `type(vars)` и проверка истинности (`if vars then`) безопасны. Исправлено: `Ext.Vars.GetModVariables` резолвится один раз (`resolveVarsFn`) и вызывается `pcall(fn, MOD_UUID)`; результат не сравнивается с nil, только `return vars`. Ошибки доступа логируются троттлингом, ошибки `safeRecompute` — тоже. При старте лог: `server script loaded (build=2026-12-18.2-drops, Ext.Vars=table, GetModVariables=function, massDrops=2)` (в тесте 18.12 19:0x подтверждено). `PACK_RELEASE_MISSES` = 3. В `onDied`: босс — разовый дроп (`boss drop: KEY (tpl) -> host`), обычный враг — бросок `Data.massDrops` (сильные правила первыми, макс. 1 капля за смерть; партия/хост пропускаются; защита от повторного `Died` по guid в рамках сессии; лог `drop: KEY (tpl, lvl=N) -> host`). 6 капель и массовые капли в `gen_content.py`, `validate.py` проверяет 6 капель / 4 боссовых / 2 массовых дропа.
- **Вид на земле / куб (18.12, подтверждено пользователем):** выброшенные на пол пак/капля выглядят кубом-заглушкой: у наших RT нет `VisualTemplate` (и родитель `BASE_LOOT` его не даёт), движку нечего рендерить. Ванильные визуалы технически подставляются (`VisualTemplate 78f6ab58-a643-1730-c6a7-3e4e1397b64d`, `PhysicsTemplate b239b421-ded0-61aa-5a0c-ae60b6d35424` и др.), но пользователь их как финальный вид отверг: модель на земле должна совпадать с иконкой. Решение: свои модели (image-to-3D у пользователя). План: 6 капель — одна общая mesh «сияющая капля» + 6 материалов (цвет/эмиссия) — одна модель, разные материалы; 8 паков — свои модели. Для каждой модели нужны: mesh GR2 с UV, текстуры `_BM`/`_NM`/`_PM` (+`_GM` для свечения), `VisualBank` (ID = `VisualTemplate`, `SourceFile` = GR2, `Objects.MaterialID` → `MaterialBank`), `MaterialBank` (`SourceFile` = ванильный базовый материал, например `Public/Shared/Assets/Materials/Base/Base_GM_Pulse_FX.lsf`, параметры/цвет), `TextureBank` (`_BM/_NM/_PM/_GM`), отдельный `PhysicsTemplate` для коллизии на земле (можно переиспользовать подходящий ванильный). `gen_content.py` уже умеет писать `VisualTemplate` (из `visual`), `PhysicsTemplate` (из `physics`) и `Scale` (из `scale`, float с запятой) в RT; без этих ключей RT не меняются. Пример структуры банков — `AW_Cursed_Weapons.pak` (GR2 под `Generated/Public/<mod>/Assets/...`, банки под `Public/<mod>/Content/[PAK]_<name>/`).
- **Пустые мелкие иконки / TextureBank (18.12, сборка 19:30):** атлас `Icons_ZCarry.lsx` + `Icons_ZCarry.dds` сами по себе дают только UV-таблицу; чтобы движок нашёл текстуру по `TextureAtlasPath.UUID`, нужна запись в `TextureBank` — ванильный `Public/Shared/Content/UI/[PAK]_UI/_merged.lsf` (проверено: `ID 25d43db2-…` = UUID `Icons_Items.lsx`, `Name Icons_Items`, `SourceFile Public/Shared/Assets/Textures/Icons/Icons_Items.dds`, `Template Icons_Items`, `SRGB True`, `Streaming True`, `Type 0`) и так же у рабочих модов (featsextra `Public/featsextra/Content/UI/[PAK]_UI/featsextra_Icons.lsf`, Cavalier, AW). Без этой записи иконки инвентаря/скиллов пустые, хотя тултип-шапка (отдельные DDS + `metadata.lsf`) работает. Фикс: `build_atlas.py` пишет `Public/ZCarry/Content/UI/[PAK]_UI/ZCarry_Icons.lsx` (`ID 7a1c9e42-…`, `Name/SourceFile/Template` → `Icons_ZCarry`), `build.py` конвертирует в `.lsf` (LSOF v7) и кладёт в pak только `.lsf`; `validate.py` проверяет совпадение ID/путей, а также заголовок DDS атласа (349 680 байт, `DXT5`, depth 1).
- **ID ингредиентов и RootTemplate (20.12, статическая сверка по ванильным дампам `vanilla_rt/*_rt.lsx`):** у каждого stats id ингредиента есть RT с нужным `Stats` (или stats привязан обратной привязкой `RootTemplate`):
  - `OBJ_Backpack` — 15 ванильных RT, все `Stats=OBJ_Backpack`, `Type=item`, `InventoryType=11` (инвентарные, не мировые), напр. `47805d79-88f1-4933-86eb-f78f67cbc33f` (`LOOT_GEN_Backpack_A_Posed_A`).
  - **Веревка — перекрёстные пары stats↔RT:** статы `OBJ_Rope` указывают `RootTemplate` `TOOL_Rope_A` (`63400c5f-cc10-4009-8d8f-b01dbb47060a`, у RT `Stats=OBJ_Rope_Pier`); статы `OBJ_Rope_Pier` — `DEC_HAR_Pier_Rope_A` (`df2f61bb-be7c-48d0-a9fd-1bfe8d5be73a`, у RT `Stats=OBJ_Rope`); есть ещё RT `PUZ_GEN_Rope_A_3H_A` (`5d5dcb6d-ac4c-4434-bbd4-ccdcb7dfe3e5`, `Stats=OBJ_Rope`). Поэтому в OnUse-маршруте `VANILLA` слот 1 принимает оба stats id: `{ OBJ_Rope, OBJ_Rope_Pier }` — подходит любая верёвка.
  - **Hag's Hair:** `QUEST_HAG_HagHair_Strength` — RT `8f6b0c08-d1b1-4ae7-ade2-da3c679ce323` с явным `Stats=QUEST_HAG_HagHair_Strength`. Остальные 5 (`Constitution` `d16922ba-a36b-4015-8072-27610821fb53`, `Dexterity` `7e3afbf6-4e1a-444e-826d-f8e0e0a8308f`, `Intelligence` `9abbab89-d29f-47c0-9ffe-f12018dd83d9`, `Wisdom` `de2c9582-fab5-4d5e-9a81-44d67af6a681`, `Charisma` `eec5de82-c988-40e6-8f10-474d5675c550`) — RT без атрибута `Stats` (родитель `BASE_CONS` → `CONS_GenericFoodItem`); stats определяются обратной привязкой `RootTemplate` из статов `QUEST_HAG_HagHair_<Ability>` (как у 63 таких же ванильных item-RT; bg3.wiki подтверждает все 6 UID/UUID).
  - Остальные 13 ванильных ингредиентов — по одному RT, `Stats` совпадает со stats id (полная таблица «stats id → RT GUID для спавна» — `docs/craft_test.md` §3.1): `ALCH_Ingredient_Part_SpiderGland` `1db12e7c-e88b-4151-af11-4e2010ef319d`, `ALCH_Ingredient_Part_WoodBark` `2daaea29-7606-4f81-8d83-7285a2948bb1`, `OBJ_Crystal_PurpleFluorite_Shard` `fef1900a-402c-455f-8c63-87bdaedac6d7`, `ALCH_Ingredient_Mushroom_ShadowrootSac` `44eaf801-ed52-4322-ae70-31258dd93c82`, `ALCH_Ingredient_Loot_DivineBoneShard` `8f7f7240-0218-4aa9-b849-bc2f57e21b5e`, `ALCH_Ingredient_Loot_BehirScales` `0970e30e-f26a-4050-9f48-13923163d7b9`, `ALCH_Ingredient_Loot_WyvernStinger` `a8231611-b876-4ef8-8166-12680f014349`, `ALCH_Ingredient_Loot_XornScales` `7a8e6286-82f8-47f8-a576-b91996542a39`, `ALCH_Ingredient_Loot_CloudGiantFinger` `c9f4a4f1-7d4e-4958-bc7a-bd7d5dfbd161`, `OBJ_InfernalPlate` `6242490e-42c9-49f0-bc3b-4e7ec11c0fe7`, `UNI_PUZ_MithralOre` `f65292f7-a930-48a3-a803-914da4781056`, `OBJ_InfernalPlate_B` `4a1dec56-1b6d-4faa-8bfb-719a0efd3f9e`, `GLO_SoulCoin` `8c68e68d-96d4-45d6-804c-5f31ac948ff3`.
  - Свои паки (RT GUID; `sourceRt` в `Data.upgrades`, `resultRt` в маршрутах): T1 `cd06f6b8-92d2-585e-930e-015114653fcf`, T2 `8ad5bc9e-26ec-5d1d-ab1e-6bfda484f390`, T3 `4aafa669-f7c3-5225-a512-a35b1fd33c74`, T4 `9050d30b-a77c-5b63-ad2a-c203ef6a9246`, T5 `ea8b83e0-e6d6-50a2-b422-40f3fc26bbdd`, T3-I `38ec1cfa-0bd2-5efa-bce8-08de95f46b48`, T4-I `f86899d8-f6f5-5668-bf79-7f4e02c771bb`, T5-I `77ddc500-e0f1-5c5b-9421-a049cd8152f3`; эссенции: Murky `c74933b5-9fe7-5049-a9fd-720a496f75fa`, Dense `621b28b0-80dc-5787-9499-c82684d60821`, Spider `b81f65d4-fa16-51c5-acad-9a4b5f23cb10`, Grym `88c872b8-264b-5d88-bb5b-4d1f3f843123`, Ketheric `6034843c-57de-5688-bbef-0924211aaae7`, Raphael `3a324f9a-802b-592b-9a90-002f3bd56dea`. Спавн/RT GUID всех 15 ванильных `OBJ_Backpack` — в `Data.upgrades.VANILLA.sourceRt` и `tools/vanilla_backpacks.json`.
- *(история, Combine удалён 21.12)* **Формат рецептов сверен с ванилью (20.12):** в `Gustav/GustavDev/Shared_ItemCombos.txt` 124 рецепта: 2 ингредиента — 119, 3 — 3, 4 — 2; `Combine 1 Base` — 3, `combine_only1` — 13, без Combine — 108; `Transform` 60 / `Consume` 114 / `None` 39 / `Dye` 42; `PreviewStatsID` — 42, `PreviewIcon` — 1. Алхимия (`SharedDev/ItemCombos.txt`, 127 рецептов) — `AlchemyCombinationType` + `Combine N Base` + все `Consume`, работает только в панели алхимии. Инвентарные рецепты: «Утро Мороза» (`UNI_ThreeDrow_Sraff`: `Combine N Base` у всех, `Transform 1 Transform`, `2/3 Consume`), «Сломанное копьё» (без `Combine`, `Transform 1 Transform`, `2 Consume`), красители (без `Combine`, `Consume` + `Dye`), инструменты модов (Sussur Weapons: `Combine 1 Base` + `Transform 1 None`).
- *(история, Combine удалён 21.12)* **Почему не было «Объединить» (20.12, проверено пользователем в игре):** консоль показывала `ZC combos: 14`, но рецепты были с `Combine N Base` + `Transform N Consume` у всех (сначала `Combine 1 Base`, потом у всех) — это формат алхимии/станков, для инвентаря движок его не предлагает. Исправлено: `Transform 1 "Transform"` (база превращается в результат) + `Transform 2..3 "Consume"`, `Combine N Base` у всех — 1-в-1 с `UNI_ThreeDrow_Sraff`; `validate.py` требует этот формат; pak 9 605 342 байт, md5 `AD336B05C3B318455E82F10CDCDE6AE1` (20.12 19:22:47), установлен в `Mods\ZCarry.pak` (== dist, 20.12 19:24:26, после закрытия игры).
- **Консоль BG3SE (20.12, `H:\Temp\opencode\bg3x\bg3se_Docs_API.md`):** в игре `Enter` включает режим ввода команд (обычный вывод лога в это время не печатается), `exit` возвращает режим лога; контекст по умолчанию — `server` (нужный для `Osi.*`); каждая введённая строка — Lua-чанк (`local` не переживает строку, глобалы вроде `give = function...` переживают); многострочный ввод — `--[[` … `]]--`. Доступен `Ext.Stats.ItemCombo.GetAll()` / `Get(name)` (поля `Name`, `Ingredients`, `Results`) — в `docs/craft_test.md` проверяет `ZC combos (expect 0): 0` (старые рецепты удалены).
- **Проверка дропа по коду (20.12):** боссовые капли — `Data.bossDrops[tpl]` c флагом в ModVar `drops` (повторно не выдаются); не-боссовые — перебор `Data.massDrops` от сильного к слабому (DENSE ур. ≥ 8, 5%, затем MURKY ур. ≥ 4, 10%), при `math.random() < chance` выдача и `break` — максимум одна не-боссовая капля за смерть; предмет получает хост; сама партия и хост-жертва исключены; `massDropSeen` (в памяти сессии) защищает от повторного `Died`. Лог: `boss drop: KEY (tpl) -> host`, `drop: KEY (tpl, lvl=N) -> host`.
- **OnUse-улучшения рюкзаков (21.12, сборка `2026-12-21.1-onuse`, 110 файлов, 9 640 551 байт, md5 `BD64A6688B86F3943DCAEE087B16D1E6`):** `ItemCombos.txt` удалён из генерации и с диска; вместо него `OnUsePeaceActions` (`ActionType 7`, `Consume False`) на 7 паках-источниках + 15 overrides ванильных `OBJ_Backpack` (verbatim-шаблоны в `tools/vanilla_backpacks.json`); 7 маркеров `ZC_MARK_UPG_*` в `Status_BOOST.txt` (итого 13 статусов); `Data.upgrades` (7 источников, 13 маршрутов), `Data.markerToUpgrade`, `Data.upgradeMessages` (3) + 20 need/ok-сообщений — 23 handle, все в EN/RU (115 ключей ×2). Lua: `collectItems` → `itemList` с `empty`; `processUpgrade`: кандидаты → пустые → ровно один экземпляр шаблона (иначе `ambiguous`) → первый подходящий маршрут → `Osi.TemplateRemoveFrom` (рюкзак + материалы) → `Osi.TemplateAddTo` (результат) → `Osi.ShowNotification` (перевод `Ext.Loca.GetTranslatedString(handle, fallback)`), маркер снимается в любом случае. Статически: `python tools/validate.py` → `VALIDATION OK` (14 objects, 19 passives, 13 statuses, 29 RT, 29 OnUse checks, 14 atlas keys, 14 tooltip icons, 115 loca keys ×2, 7 sources/13 routes, 23 handles/7 markers, 6 essences/4 boss/2 mass). Установлено в `Mods\ZCarry.pak` (игра закрыта, md5 == dist). **В игре не проверено** (см. `docs/craft_test.md` §0): виден ли пункт «Использовать» у рюкзака-контейнера при `Consume False`; перекрывают ли 15 overrides базовые RT; приходит ли `StatusApplied` для маркера; корректно ли определяется пустота контейнера; удаляет ли `TemplateRemoveFrom` рюкзак/материалы; показывается ли `ShowNotification` с переводом; являются ли паки контейнерами (родитель `BASE_LOOT`).
- **Тест OnUse в игре 21.12 (частично, сборка `2026-12-21.1-onuse`, пользователь):** 15 overrides перекрывают ванильные RT; пункт «Использовать» (показывается как «Съесть/выпить») виден у ванильного Backpack и у своего T1; `StatusApplied` приходит с `char` = владелец; RU-уведомление показывается (`notify … [notempty]: Рюкзак должен быть пуст перед улучшением.`); `Osi.ShowNotification` + `Ext.Loca.GetTranslatedString` работают. **Найдено:** (1) пустой рюкзак определяется как непустой (`upgrade VANILLA/T1: pack not empty (cands=1)`); (2) у ванильного Backpack пропала «Открыть» — `ActionType 7` в overrides заменил унаследованный от `BASE_CONT` `ActionType 1` (Open), рюкзак нельзя открыть; (3) `ActionType 7` даёт метку «Съесть/выпить» (пользователь: «терпимо, позже что-то придумаю»).
- **Сборка `2026-12-21.2-onuse` (21.12, 110 файлов, 9 641 825 байт, md5 `43B702572CA5FC35580AF993B5DBF84D`):** (1) пустота: `Osi.IsInventoryEmpty(uid, 1)` (fallback `(uid, 0)` и скан `InventoryOwner`), не-контейнеры (свои паки) считаются пустыми; в лог добавлены `upgrade cand: … [isContainer=1 is1=… i0=… scan=…]`; (2) в vanilla overrides добавлен `ActionType 1` (Open) перед `ActionType 7` (Use) — `validate.py` ждёт `[('1', None, None), ('7', ZC_MARK_UPG_VANILLA, 'False')]`, `onuse_actions` переписан на XML-парсер; (3) **TEMP:** `MASS_DROPS` шансы DENSE/MURKY = `1.0` (100%) для теста дропа (вернуть `0.05`/`0.10`); `validate.py` → `VALIDATION OK`; установлено в `Mods\ZCarry.pak` (== dist, игра закрыта). **Проверено в игре 21.12 (пользователь, `.2`):** «победа в целом» — крафты проходят (`IsInventoryEmpty` + `TemplateRemoveFrom`/`TemplateAddTo` работают); у ванильного Backpack в ПКМ два одинаковых пункта «Съесть/выпить»: 1-й = Open (открывает рюкзак), 2-й = крафт T1 (метка `ActionType 7` в RU UI — «Съесть/выпить», пользователь: «заебок, терпимо»). Осталось проверить 100% массовый дроп (TEMP) и вернуть шансы 5%/10%.
- **Сборка `2026-12-21.3-onuse` (21.12, 110 файлов, 9 642 082 байт, md5 `067CEC9F6E2B2FEA443425E7960737AC`):** по замечанию пользователя «капля должна быть в луте, а не в инвентаре» выдача дропа заменена: `giveItem` → `dropItem(rt, victim, host)` — (1) `Osi.TemplateAddTo(rt, victim, 1, 0)` (в инвентарь убитого → окно лута трупа, `corpse`); (2) при ошибке — `Osi.GetPosition(victim)` и `Osi.CreateAt(rt, px, py, pz, 0, 0, "", "")` (на землю у трупа, `ground`); (3) при ошибке — `Osi.TemplateAddTo(rt, host, 1, 1)` (в инвентарь хоста, `host`, чтобы дроп не пропал). Так же для боссовых капель. Логи: `drop: <KEY> (<tpl>, lvl=N) -> corpse|ground|host <victimGuid>`, `boss drop: <KEY> (<tpl>) -> corpse|ground|host <victimGuid>`, `drop failed (<KEY>): <err>`; флаг босса `drops[key]` ставится только после успешного `dropItem`. **TEMP 100%** шансы массового дропа сохранены для перепроверки места выпадения. `validate.py` → `VALIDATION OK`; установлено в `Mods\ZCarry.pak` (== dist, игра закрыта). **В игре подтверждено (21.12, пользователь, `.3`):** капли «Мутная капля» и «Плотная капля» видны в окне лута трупа («Гоблин-драчун») — «Всё, заебись»; fallback'и `ground`/`host` не понадобились.
- **Сборка `2026-12-21.5-reload` (финальная, 21.12, 110 файлов, 9 642 207 байт, md5 `BEE8C8449940D8C1756027397B0DBDC8`):** после подтверждения пользователем дропа в луте трупа (`.3`, скриншоты: «Мутная капля» и «Плотная капля» в окне лута «Гоблин-драчун», «Всё, заебись») **TEMP 100% снят**: `MASS_DROPS` возвращены к `0.05` (DENSE, ур. ≥ 8) и `0.10` (MURKY, ур. ≥ 4); `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`; `BUILD_TAG` → `2026-12-21.5-reload`; `validate.py` → `VALIDATION OK`; установлено в `Mods\ZCarry.pak` (== dist, игра закрыта).
- **Сборка `2026-12-21.5-reload` — фикс повторной загрузки сейва в одном запуске игры (21.12):** пользователь проверил две загрузки за запуск и получил в консоли `bg3se::stats::RPGStats::CreateObject(): A stats object already exists with this name: ZC_ESSDYN_1150000` и `[ZCarry] reconcile … Stats.Create ZC_ESSDYN_1150000: [string "ZCarry/Server/ZCarry.lua"]:530: Ext.Stats.Create returned nil`. Причина: объекты статов живут в процессе и переживают Lua-reset/повторную загрузку сейва, а `ensureDynStat` каждый раз вызывал `Ext.Stats.Create`. Фикс: сначала `Ext.Stats.Get(id)`; если стат уже есть — используется он (при расхождении `Boosts` обновляется + `Sync()`), `Create` только при отсутствии. `validate.py` → `VALIDATION OK`; `dist\ZCarry.pak` 9 642 207 байт, 110 файлов, md5 `BEE8C8449940D8C1756027397B0DBDC8`, установлен в `Mods\ZCarry.pak` (== dist, игра закрыта).
- **Сборка `2026-12-21.6-zfcraft` (22.12, 111 файлов, 9 646 000 байт, md5 `2C45465D2BFFCBB580C9177707279EE6`):** крафты улучшения рюкзаков на верстаке ZFrame (F7). ZCarry (`Server/ZCarry_Craft.lua`) пишет JSON-пак 8 бесформенных рецептов `zc_upg_*` из `Data.upgrades` в `<Script Extender>\CraftRecipes\ZCarry.json` (бутстрап + `SessionLoaded` при смене имён); ZFrame `2026-12-22.3-iconfix` (pak 72 451 байт, md5 `F685BAC6DD3CC5B2CC5EE62C326478C5`) читает `CraftRecipes/*.json` на бутстрапе/`SessionLoaded`/+1.5 с и регистрирует (`replace=true`). Причина файлового моста: Lua-среды модов изолированы, `ZFrame.Craft` из ZCarry не виден (попытка прямого вызова дала `zframe not loaded at SessionLoaded`). OnUse не изменён; ZFrame — мягкая зависимость; непустой контейнер не списывается. `validate.py` → OK; `dist\ZCarry.pak` установлен (== dist, игра закрыта). В игре ещё не проверено (`docs/workbench_craft_test.md`).

---

## 11. Статус и следующие шаги

> Легенда: `[x]` — готово и лежит на диске; `[~]` — в работе; `[ ]` — не начато; `[!]` — ждёт решения пользователя.
> Обновлять отметки после каждого шага. Если пользователь говорит «я обновил DESIGN.md» — сначала проверить `LastWriteTime` файла.

| # | Задача | Файл(ы) | Статус |
|---|--------|---------|--------|
| 1 | Окружение и пути | `PATHS.md` | [x] |
| 2 | Дизайн, рецепты, ID, иконки | `DESIGN.md` | [x] |
| 3 | Манифест мода | `Mods/ZCarry/meta.lsx` | [x] |
| 4 | Атлас иконок + `Icons_ZCarry.lsx` | `Public/ZCarry/Assets/...`, `Public/ZCarry/GUI/...` | [x] |
| 5 | Инструмент сборки pak | `tools/PakTool` (list/extract/read/pack/probe/lsf2lsx/lsx2lsf/loca-build/loca-dump) | [x] |
| 6 | Генератор контента (GUID, stats, RT, TSV, Lua data) | `tools/gen_content.py` | [x] |
| 7 | `Object.txt` — паки (8) и капли (6) | `Public/ZCarry/Stats/Generated/Data/Object.txt` | [x] |
| 8 | `Passive.txt` — уровни (4), паки (8), капли (6, без Boosts), шаблон `ZC_DYN_BASE` | `Public/ZCarry/Stats/Generated/Data/Passive.txt` | [x] |
| 9 | `Status_BOOST.txt` — 6 маркеров капель | `Public/ZCarry/Stats/Generated/Data/Status_BOOST.txt` | [x] |
| 10 | `ItemCombos.txt` — 14 рецептов: T1 (2 варианта веревки: `ZC_Combo_T1`, `ZC_Combo_T1_Pier`), T2–T5, T3-I→T4-I (2), 6× Hag's Hair T5-I | `Public/ZCarry/Stats/Generated/ItemCombos.txt` | [x] |
| 11 | RootTemplates (8 паков + 6 капель) и `.lsf` | `Public/ZCarry/RootTemplates/*.lsx` → `build/pakroot/.../*.lsf` | [x] |
| 12 | Локализация EN/RU (78 ключей × 2) | `tools/loca/en.tsv`, `tools/loca/ru.tsv` → `.loca` | [x] |
| 13 | `Config.json`, `BootstrapServer.lua` | `Mods/ZCarry/ScriptExtender/` | [x] |
| 14 | Серверная логика (пассивки, инвентарь, капли, дроп с боссов и массовый дроп) | `Lua/Server/ZCarry.lua`, `Lua/Server/ZCarry_Data.lua` | [x] |
| 15 | Кросс-проверка контента | `tools/validate.py` (VALIDATION OK) | [x] |
| 16 | Иконки инфернальной ветки T3-I/T4-I/T5-I (получены от пользователя) | `assets/img/prozrac/T3-I.png`, `T4-I.png`, `T5-I.png` | [x] |
| 17 | Fallback E1–E4 (алиасы на T1–T4) в `build_atlas.py` (сейчас не активны: E1–E6 на месте) | `tools/build_atlas.py` | [x] |
| 18 | Сборка `dist/ZCarry.pak` и установка в `MODS_DIR` | `tools/build.py --install` → `ZCarry.pak` | [x] |
| 19 | Включение мода в `modsettings.lsx` (бэкап `modsettings.lsx.bak_ZCarry_*`) | `tools/enable_mod.py` | [x] |
| 20 | Тест в игре, проверка логов SE | `Script Extender\ZCarry.log`, `DESIGN.md` §10 | [~] |
| 21 | Фикс LSF-версии RT (`VerBG3Patch3` = 7) + `Combine 1 Base` в комбо + лог в `ZCarry.log` | `tools/PakTool/Program.cs`, `tools/gen_content.py`, `Lua/Server/ZCarry.lua` | [x] |
| 22 | Переустановка `ZCarry.pak` после закрытия игры (файл был занят) | `tools/build.py --no-gen --install` | [x] |
| 23 | Иконки капель E1–E6 от пользователя (1024×1024 RGBA с прозрачным фоном в `assets/img/prozrac/E1.png..E6.png`) | `assets/img/prozrac/` | [x] |
| 24 | Плоские эссенции (+5/+10/+15/+25 кг) + один динамический пассив `ZC_ESSDYN_*` на персонажа + тултип-иконки и `Mods/ZCarry/GUI/metadata.lsf`; пересобрано и установлено (705 782 байт, 19:21) | `tools/gen_content.py`, `Lua/Server/ZCarry.lua`, `tools/build_atlas.py`, `tools/build.py`, `tools/validate.py` | [x] |
| 25 | Фикс ключа metadata для тултип-иконок `.DDS` → `.png`; паки: устойчивое сканирование инвентаря + дебаунс снятия бонуса; эссенции: счётчики стаков в ModVar; пересобрано и установлено (707 522 байт, 19:37) | `tools/build_atlas.py`, `tools/validate.py`, `tools/gen_content.py`, `Lua/Server/ZCarry.lua` | [x] |
| 26 | Памятка по механикам и API BG3/BG3SE | `BG3_MECHANICS.md` | [x] |
| 27 | Мелкие стакающиеся капли «Мутная» (+1) и «Плотная» (+2; сначала +3) с обычных врагов; шансы/уровни (10% с ур. 4; 5% с ур. 8) — **подтверждены пользователем 18.12** | `tools/gen_content.py`, `Lua/Server/ZCarry.lua` | [x] |
| 28 | Фикс `getVars()` (ModVars — userdata-прокси, не table): стаки эссенций и `drops` заработали; лог `applied` | `Lua/Server/ZCarry.lua`, `BG3_MECHANICS.md` | [x] |
| 29 | 6 капель (E1–E6, новые имена/описания/иконки), массовый дроп в `onDied`, build-тег и диагностика типов, дебаунс пака 3, удалены промпты из `DESIGN.md`; пересобрано и установлено (750 868 байт, 42 записи, 18.12 19:02:43) | `tools/gen_content.py`, `tools/validate.py`, `Lua/Server/ZCarry.lua`, `DESIGN.md` | [x] |
| 30 | Причина падений `getVars` найдена: сравнение прокси ModVars с nil (`vars == nil` / `~=`); убрано, оставлена проверка истинности; сборка `2026-12-18.2-drops` пересобрана и установлена (751 127 байт, 42 записи, 18.12 19:12:12) | `Lua/Server/ZCarry.lua`, `BG3_MECHANICS.md`, `DESIGN.md` | [x] |
| 31 | Фикс пустых мелких иконок инвентаря: добавлен TextureBank `Public/ZCarry/Content/UI/[PAK]_UI/ZCarry_Icons.lsx` (ID = UUID атласа, Name/SourceFile/Template → `Icons_ZCarry`), `build_atlas.py` его пишет, `build.py` кладёт в pak только `.lsf`; `validate.py` проверяет привязку; сборка 751 551 байт, 43 записи (18.12 19:30:31) — **пользователь подтвердил 18.12**: в инвентаре видны все 6 капель и 8 паков с иконками | `tools/build_atlas.py`, `tools/build.py`, `tools/validate.py` | [x] |
| 32 | Вид предметов на земле (свои 3D-модели под иконки): у RT опциональные поля `visual` (ID `VisualBank`), `physics` (GUID `PhysicsTemplate`), `scale`; `gen_content.py` пишет `VisualTemplate`/`PhysicsTemplate`/`Scale` (с запятой), только если заданы. 19.12: конвейер собран — `assets/models/*.dae` → `tools/blender_bake.py` (UV + запекание вершинных цветов в BM, нормировка 1 ед. по макс. стороне, низ по центру) → `Gr2Tool` GR2 → BC1 DDS (`_BM`, `_PM`; общие `ZC_Flat_NM`, `ZC_Black_GM`) → банки `VisualBank`/`MaterialBank`/`TextureBank`; в RT паков `PhysicsTemplate` = ванильный `LOOT_GEN_Backpack_A_Posed_A`, `Scale 0,5`; 8 GR2/18 DDS/3 банка в pak (8.9 МБ, 73 записи), установлено 19.12 10:39. 10:41-сборка крашила игру при вытаскивании пака из инвентаря на землю; 11:20 фикс: `blender_bake.py` после EMIT-запекания удаляет color attributes перед экспортом DAE → все 8 GR2 пересобраны без COLOR-потока (`color=0 colors=None`, как ваниль/`AW_Cursed_Weapons`; было `color=1 colors=Byte4`), pak 8 100 249 байт, 72 записи, установлен 11:20 (== dist). 20.12: вид паков на земле подтверждён скриншотом пользователя | `tools/build_models.py`, `tools/blender_bake.py`, `tools/build.py`, `tools/validate.py`, `assets/models/README.md` | [x] |
| 33 | «Плотная капля»: +3 → +2 кг (описания/пассив/`flat` в данных); шансы дропа подтверждены (DENSE 5% с ур. ≥ 8, MURKY 10% с ур. ≥ 4); пересобрано и установлено (751 559 байт, 18.12 21:26:53, VALIDATION OK). Уже набранные «Плотные» теперь считаются по 2 кг за штуку (`count × flat`) | `tools/gen_content.py`, `DESIGN.md`, `BG3_MECHANICS.md` | [x] |
| 34 | Приём 3D-моделей: `tools/Gr2Tool` (LSLib 1.20.4: Collada/GR2 ↔ GR2, `--info`, `--name`; сборка `dotnet build -c Release`), BG3-пресет (64-bit, Tag_DOSEE, LSMv3), `IgnoreUVNaN`, загрузка через `GR2Utils.LoadModel` (`Exporter.Export`). Заголовок GR2 байт-в-байт как у рабочих GR2 (AW/друид). GLB/GLTF-импорт в LSLib 1.20.4 падает NRE — берём DAE. Пользователь сдал все 8 паков (`.dae` + `.glb`, 19.12 0:52–0:57): вершины только с цветом (без картинок/UV), разный масштаб (T4-I ~12 ед., T5-I ~5.3, остальные ~1) — нормируется в `blender_bake.py`. Капля `Drop.dae` сдана позже (одна mesh, без вершинных цветов — плоский тинт из `ESSENCE_LOOK`) | `tools/Gr2Tool/`, `assets/models/README.md`, `BG3_MECHANICS.md` | [x] |
| 35 | Конвейер вида на земле: `tools/build_models.py` (Blender-запекание → GR2 → DDS BC1/BC3 с мипами → банки), `tools/build.py --models` + копирование `Generated/` + конвертация всех `Content/**/*.lsx` → `.lsf`; `validate.py` проверяет банки (ID/имя/GR2-магию/Template/ObjectID/привязки материалов/размеры DDS/мипы). Итог 20.12: 14 моделей (8 паков + 6 капель) — 14 GR2, 36 DDS, 3 банка, `VALIDATION OK`, pak 9 602 901 байт, 96 записей, установлен (== dist) | `tools/build_models.py`, `tools/build.py`, `tools/validate.py` | [x] |
| 36 | Капли v3 (20.12): v2 на `Base_GM_Pulse_AlphaBlend`/`MaterialType 27` в игре выглядела хуже (размытые стеклянные «облака», тёмные верхушки) — откатили на непрозрачный `Base_GM_Pulse_FX`/`MaterialType 4` (как у паков): `_BM` 128² BC1 — яркий тинт эссенции по всей капле; `_GM` 128² BC1 — градиент по высоте (низ/хвост ~16%, ярче в брюшке, горячий оттенок в ядре), `UseGMColor 1`, `MinGlow 0,7`/`MaxGlow 1,3`, `GlowMultiplier 1,0`, `PulseSpeed 1,3`; `_PM` 128² BC1 — гель (roughness 0,30→0,14); общая `ZC_Flat_NM`. Пользователь подтвердил вид 20.12 («пойдёт»); pak 9 602 901 байт, md5 `8DB8FB8188158E08EA3862D78C14DAF5`, установлен 12:12. Но `Scale` 0,14 → 0,03 на размер не повлиял («размер не изменился»): движок не применил RT `Scale` к уже созданным в сейве экземплярам (0,14 и 0,03 рендерились одинаково ~1 м). Итог 20.12 13:00: размер капли запечён в GR2 — `DROP_MESH_HEIGHT = 0,14` м (~оникс 0,12 м; аргумент `world_height` в `blender_bake.py`), RT `Scale` у капель убран, `VisualBank` bounds обновлены (0,14 × 0,073 × 0,073), градиент текстуры нормирован по z (`Pw[...,2] / zmax`); 6 GR2 + 18 DDS пересобраны, pak 9 605 145 байт, 96 записей, md5 `59BA188A301EECAF7FE07355FF99E000`, установлен (== dist); 20.12 пользователь подтвердил вид и размер капель 0,14 м («при таком масштабе выглядит получше»). После добавления 14-го рецепта `ZC_Combo_T1_Pier` pak пересобран: 9 605 273 байт, md5 `0BCC2EF691A0494DD1F3D6BA8F02C19D` (20.12 13:13; установлен старый 13-комбоный pak — игра ещё запущена) | `tools/build_models.py`, `tools/blender_bake.py`, `tools/gen_content.py`, `tools/validate.py`, `DESIGN.md`, `BG3_MECHANICS.md` | [x] |
| 37 | 14-й рецепт `ZC_Combo_T1_Pier` (`OBJ_Rope_Pier`): у ванили перекрёстные пары stats↔RT веревки (`OBJ_Rope`→RT `DEC_HAR_Pier_Rope_A` со `Stats=OBJ_Rope_Pier`, `OBJ_Rope_Pier`→RT `TOOL_Rope_A` со `Stats=OBJ_Rope`) — два рецепта T1, чтобы подходила любая веревка. `gen_content.py` + `validate.py` → `VALIDATION OK`; `dist\ZCarry.pak` 9 605 273 байт, 96 записей, md5 `0BCC2EF691A0494DD1F3D6BA8F02C19D` (20.12 13:13:22). Установка в `Mods\ZCarry.pak` — после закрытия игры | `tools/gen_content.py`, `Public/ZCarry/Stats/Generated/ItemCombos.txt`, `dist/ZCarry.pak` | [x] |
| 38 | Чек-лист теста крафта в игре (консоль SE, `give`, спавн RT всех 28 ингредиентов, 14 рецептов, сценарии A T1→T5 и B T3-I→T5-I, проверки пассивов/лога/откат) | `docs/craft_test.md` | [x] |
| 39 | Описание мода для сайтов: короткий анонс + полное описание на RU и EN (формула, примеры, таблицы уровней/рюкзаков/капель, моральная цена, дроп, требования, установка, совместимость, удаление, техдетали) | `docs/description.md` | [x] |
| 40 | Тест крафта рюкзаков в игре (T1 оба варианта, T2–T5, T3-I, T4-I, T5-I ×6 волос) — выполняет пользователь по `docs/craft_test.md`; 20.12 в игре проверены сборки 9 605 273 и 9 605 266 (`ZC combos: 14`), «Объединить» не появлялось (был неверный `Transform` у всех — `Consume`); финальная сборка 9 605 342 (строка 42) — тест ждёт перезапуска игры; **21.12 заменено на OnUse-сборку (строка 43): Combine/ItemCombos удалены** | `docs/craft_test.md`, `Mods/ZCarry.pak` | [x] |
| 41 | Попытка 1 (20.12): `Combine N Base` у всех ингредиентов вместо только базы; `validate.py` проверяет `Combine N Base`; `VALIDATION OK`; pak 9 605 266 байт, 96 файлов, md5 `DDCCB91D43F8D2568FB7963A36EE5348` (20.12 13:45:38), установлен (== dist); в игре не помогло — причина была в `Transform N Consume` у всех (формат алхимии) | `tools/gen_content.py`, `tools/validate.py`, `Public/ZCarry/Stats/Generated/ItemCombos.txt` | [x] |
| 42 | Фикс «Объединить» (20.12): `gen_content.py` пишет `Combine N Base` у всех + `Transform 1 "Transform"` (база превращается в результат) + `Transform 2..3 "Consume"` — формат ванильного `UNI_ThreeDrow_Sraff`; `validate.py` проверяет `Transform 1 Transform` и `Consume` у остальных; `VALIDATION OK`; `dist\ZCarry.pak` 9 605 342 байт, 96 файлов, md5 `AD336B05C3B318455E82F10CDCDE6AE1` (20.12 19:22:47); установлен в `Mods\ZCarry.pak` (== dist, 20.12 19:24:26, после закрытия игры); в `ItemCombos.txt` внутри установленного pak у всех рецептов `Transform 1 "Transform"`. | `tools/gen_content.py`, `tools/validate.py`, `Public/ZCarry/Stats/Generated/ItemCombos.txt`, `docs/craft_test.md`, `BG3_MECHANICS.md`, `docs/description.md` | [x] |
| 43 | **OnUse-улучшения рюкзаков (21.12):** `ItemCombos.txt` удалён из генерации и с диска; `OnUsePeaceActions` (`ActionType 7`, `Consume False`) на 7 своих паках-источниках и 15 overrides ванильных `OBJ_Backpack` (verbatim-шаблоны в `tools/vanilla_backpacks.json`); 7 маркеров `ZC_MARK_UPG_*` в `Status_BOOST.txt`; `Data.upgrades` (7 источников, 13 маршрутов: T1–T5, T3→T4/T3-I, T3-I→T4-I, T4-I→T5-I ×6 волос), `Data.markerToUpgrade`, `Data.upgradeMessages`; Lua `itemList`/`empty`, `processUpgrade`, `Osi.ShowNotification` + `Ext.Loca.GetTranslatedString`; сообщения и описания паков RU/EN (115 ключей ×2, «ПКМ → Использовать»); `validate.py` полностью обновлён → `VALIDATION OK` (29 RT, 29 OnUse checks, 23 handles, 7 markers); `docs/craft_test.md` переписан под OnUse, `docs/description.md` обновлён, `DESIGN.md` §3 и `BG3_MECHANICS.md` обновлены | `tools/gen_content.py`, `tools/validate.py`, `tools/vanilla_backpacks.json`, `Public/ZCarry/RootTemplates/`, `Public/ZCarry/Stats/Generated/Data/`, `Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry.lua`, `docs/craft_test.md`, `docs/description.md` | [x] |
| 44 | Сборка и установка `2026-12-21.1-onuse`: `python tools\build.py --no-gen` → `dist\ZCarry.pak` 9 640 551 байт, 110 файлов, md5 `BD64A6688B86F3943DCAEE087B16D1E6` (29 RT `.lsf`, без `ItemCombos`, обновлённые Lua/Data/loca); скопирован в `Mods\ZCarry.pak` (== dist) | `dist/ZCarry.pak`, `Mods/ZCarry.pak` | [x] |
| 45 | Тест OnUse-улучшений в игре (Сценарий A: ванильный Backpack → T1 оба варианта верёвки → T5; Сценарий B: T3 → T3-I → T4-I → T5-I ×6 волос; негативные проверки) — выполняет пользователь по `docs/craft_test.md`; **21.12 `.2`:** крафты работают, ванильный Backpack открывается (1-й пункт «Съесть/выпить» = Open, 2-й = крафт T1), 100% массовый дроп работает (lvl 8 → DENSE, lvl 5 → MURKY, lvl 3 → ничего), но капля падала в инвентарь хоста → в `.3` перенесена в лут трупа (строка 47); **`.3` проверено в игре 21.12:** капли «Мутная капля» и «Плотная капля» видны в окне лута трупа («Гоблин-драчун») — «Всё, заебись»; шансы возвращены к 5%/10% в `.4` (строка 48); осталось: полный прогон A/B и негативные проверки | `docs/craft_test.md`, `Script Extender\ZCarry.log` | [~] |
| 46 | Фиксы OnUse (21.12): пустота через `Osi.IsInventoryEmpty(uid, 1)` + fallback + диагностика `upgrade cand: …`; в 15 vanilla overrides добавлен `ActionType 1` (Open) рядом с `ActionType 7` (Use) — в UI два пункта «Съесть/выпить» (Open + крафт); `validate.py` парсит `ActionType` через XML и ждёт `[1, 7]`; **TEMP** шансы массового дропа DENSE/MURKY = 100% для теста; сборка `2026-12-21.2-onuse`: `dist\ZCarry.pak` 9 641 825 байт, 110 файлов, md5 `43B702572CA5FC35580AF993B5DBF84D`, установлен в `Mods\ZCarry.pak` (== dist); подтверждено в игре 21.12 | `tools/gen_content.py`, `tools/validate.py`, `Lua/Server/ZCarry.lua`, `docs/description.md`, `DESIGN.md`, `BG3_MECHANICS.md` | [x] |
| 47 | Дроп в лут трупа (21.12, сборка `.3` `2026-12-21.3-onuse`): `dropItem(rt, victim, host)` — `TemplateAddTo(rt, victim, 1, 0)` (лут трупа) → fallback `CreateAt` на землю у трупа → fallback инвентарь хоста; для массовых и боссовых капель; **TEMP** 100% шансы массового дропа для проверки; `dist\ZCarry.pak` 9 642 082 байт, 110 файлов, md5 `067CEC9F6E2B2FEA443425E7960737AC`; **подтверждено в игре 21.12 (пользователь):** капли «Мутная капля» и «Плотная капля» видны в окне лута трупа («Гоблин-драчун»), «Всё, заебись» | `Lua/Server/ZCarry.lua`, `DESIGN.md`, `BG3_MECHANICS.md`, `docs/craft_test.md`, `docs/description.md` | [x] |
| 48 | Финальная сборка (21.12, `.4` `2026-12-21.4-onuse`): TEMP 100% снят — `MASS_DROPS` возвращены к `0.05` (DENSE, ур. ≥ 8) и `0.10` (MURKY, ур. ≥ 4); `ZCarry_Data.lua`: `chance = 0.0500` / `0.1000`; `BUILD_TAG` → `2026-12-21.4-onuse`; `validate.py` → `VALIDATION OK`; `dist\ZCarry.pak` 9 642 207 байт, 110 файлов, md5 `40F961E89D4D83E71ADDA82B1C6A7994`, установлен в `Mods\ZCarry.pak` (== dist); документация обновлена (шансы 5%/10%, дроп в лут трупа) | `tools/gen_content.py`, `Lua/Server/ZCarry.lua`, `DESIGN.md`, `BG3_MECHANICS.md`, `docs/craft_test.md`, `docs/description.md` | [x] |
| 49 | Фикс повторной загрузки сейва в одном запуске (21.12, .5 2026-12-21.5-reload): ensureDynStat сначала Ext.Stats.Get(id), Ext.Stats.Create только при отсутствии (статы живут в процессе между загрузками); dist\ZCarry.pak 9 642 207 байт, 110 файлов, md5 BEE8C8449940D8C1756027397B0DBDC8, установлен в Mods\ZCarry.pak (== dist) | Lua/Server/ZCarry.lua, DESIGN.md, BG3_MECHANICS.md, docs/craft_test.md, docs/description.md | [x] |
| 50 | Крафты улучшения на верстаке ZFrame (22.12, .6 2026-12-21.6-zfcraft): ZCarry пишет JSON-пак 8 бесформенных рецептов `zc_upg_*` (из `Data.upgrades`) в `<Script Extender>\CraftRecipes\ZCarry.json`; ZFrame `2026-12-22.3-iconfix` (`Server/Craft.lua`, `Craft.ReloadExternalRecipes`) читает `CraftRecipes/*.json` на бутстрапе/`SessionLoaded`/+1.5 с и регистрирует с `replace=true` (прямой вызов `ZFrame.Craft` из другого мода невозможен — Lua-среды модов изолированы). 6 маршрутов `T4_I→T5_I` слиты в один рецепт (`any` из 6 волос). OnUse не тронут; непустой контейнер не списывается (`Inventory.Consume`). ZCarry pak 9 646 000 байт, 111 файлов, md5 `2C45465D2BFFCBB580C9177707279EE6`; ZFrame pak 72 451 байт, 26 файлов, md5 `F685BAC6DD3CC5B2CC5EE62C326478C5`; оба установлены (== dist), `validate.py` OK. В игре не проверено | Lua/Server/ZCarry_Craft.lua, Lua/BootstrapServer.lua, ZFrame Server/Craft.lua, DESIGN.md, BG3_MECHANICS.md, docs/workbench_craft_test.md, docs/description.md, docs/craft_test.md | [ ] |

### Вид предметов на земле (готово)
- Итог: у 8 паков и 6 капель свои модели на земле. Паки — нормализованная mesh (1 ед.) + `Scale 0,5` в RT; капли — высота 0,14 м (~размер оникса) запечена в GR2 (`DROP_MESH_HEIGHT`), RT `Scale` у капель не задаётся. 20.12 пользователь подтвердил капли v3 и размер 0,14 м. С 21.12 текущая сборка — финальная OnUse-версия `2026-12-21.5-reload`: `dist\ZCarry.pak` 9 642 207 байт, 110 записей, md5 `BEE8C8449940D8C1756027397B0DBDC8`, установлен в `Mods\ZCarry.pak` (== dist); дроп в лут трупа проверен в игре в `.3`, шансы возвращены к 5%/10% (см. `docs/craft_test.md`).
- RT `Scale` для капель не сработал: при 0,14 и 0,03 капли в сейве оставались ~1 м (уже созданные предметы сохраняют свой масштаб; менять RT `Scale` для них бесполезно). Поэтому масштаб капель запекается прямо в геометрию GR2 (`blender_bake.py` принимает `world_height` 6-м аргументом, `build_models.py` передаёт `DROP_MESH_HEIGHT = 0.14` м), `VisualBank` bounds пересчитываются из GR2, а в RT капель `Scale` не пишется. Физика капель оставлена ванильная `de76c98f-...` (капсула от пака, запас для клика; низ mesh на y=0, как и раньше).
- 19.12 10:41 (первая сборка с моделями) падала при вытаскивании пака из инвентаря. Диагностика: Lua-ошибок нет, лог SE обрывается на обычном reconcile; в GR2 от LSLib был лишний вершинный поток `color=1 colors=Byte4` (у ванильного `LOOT_GEN_Backpack_A_Posed_A.GR2` и рабочих `AWCW_Rapier_1.GR2` — `color=0 colors=None`). Фикс 11:20: `blender_bake.py` после запекания удаляет все `color_attributes` перед экспортом DAE (UV остаются), GR2 стали `color=0 colors=None` (проверено `Gr2Tool --info` для всех 8). DDS-заголовки и банки сверены с ванилью/AW (флаги, depth 1, мипы — совпадают, их не трогали). Если после перезапуска краш всё ещё будет — нужен текст окна ошибки/модуль сбоя из Event Viewer и последний `ZCarry.log`, дальше сужать вариантами (RT без `PhysicsTemplate`, ванильный `VisualTemplate`, материал без GM и т.п.).
- Как это устроено:
  - `assets/models/<Key>.dae` (Key: `T1..T5`, `T3-I`, `T4-I`, `T5-I`; ключ с `_` в именах RT) — только mesh + вершинный цвет, без UV и картинок; масштаб у файлов разный.
  - `tools/blender_bake.py` (Blender 4.3 headless): импорт DAE → join → apply transforms → origin в низ по центру → нормировка макс. стороны к 1 (`world_height`, для капель 0,14 м) → Smart UV Project (89°, margin 0.004) → EMIT-запек вершинного цвета в PNG 1024² (margin 16 px) → удаление color attributes → экспорт DAE с UV (без COLOR).
  - `tools/build_models.py`: Blender → `Gr2Tool --name <rt>` → `Generated/Public/ZCarry/Assets/Models/<rt>.GR2`; из PNG: `_BM` (BC1/DXT1 sRGB, фон-чёрный дозаполняется соседями перед кодированием), `_PM` (BC1: R=metalness по светлым нейтральным пикселям BM, G=roughness 0.72→0.27, B=AO 255), общие `ZC_Flat_NM` (64² BC3: R=0, G=128, B=255, A=128) и `ZC_Black_GM` (64² BC1); банки `Public/ZCarry/Content/[PAK]_ZCarry_Models/ZCarry_{VisualBank,MaterialBank,TextureBank}.lsx`.
  - `tools/build.py`: `--models` / `--models-force` запускает `build_models.py` перед `gen_content.py`; копирует `Generated/` в pak; конвертирует **все** `Content/**/*.lsx` → `.lsf` (рекурсивно, включая `[PAK]_ZCarry_Models`).
  - `tools/validate.py`: сверяет RT `VisualTemplate` ↔ `VisualBank` (ID, Name, SourceFile, Template, ObjectID, MaterialID) ↔ `MaterialBank` ↔ `TextureBank` (ID, SRGB, DDS: магия/размер под мипы/Width/Height).
- Материал паков: `MaterialType 4`, `SourceFile = Base_GM_Pulse_FX.lsf`, `UseGMColor 1` + чёрный GM = без свечения, `Reflectance 0.5`, `GlowMultiplier 1.5`, `PulseSpeed 1.2`; `Texture2DParameters`: пустой отключённый параметр `9dc5807b-...` (ignore texel density), `basecolor`, `normalmap`, `physicalmap`, `Glowmap`.
- Если на земле что-то не так: масштаб/высота — `PACK_WORLD_SCALE` в `gen_content.py` (паки, RT `Scale`) или `DROP_MESH_HEIGHT` в `build_models.py` (капли, запекается в GR2; RT `Scale` для капель не работает) / `world_height` в `blender_bake.py`; слишком тёмно/блестит — `derive_pm`/`Reflectance`; не видно модель — искать в логе игры ошибки GR2/банков, проверять `Ext.Template.GetTemplate`.
- Капли: общая mesh `assets/models/Drop.dae` (брюшко внизу, хвост вверху; низ по центру; в GR2 высота 0,14 м, `DROP_MESH_HEIGHT`), 6 материалов `MaterialType 4` / `Base_GM_Pulse_FX.lsf` / `UseGMColor 1`; `MinGlow 0,7`, `MaxGlow 1,3`, `GlowMultiplier 1,0`, `PulseSpeed 1,3`, `Reflectance 0,5`. Текстуры 128² BC1: `_BM` — яркий тинт эссенции по всей капле, `_GM` — свечение по высоте (низ/хвост ~16%, ярче в брюшке, горячий оттенок в ядре), `_PM` — гель (metal 0, roughness 0,30→0,14), общая `ZC_Flat_NM`. Градиент запекается из 3D-высоты (z) UV-треугольников (`drop_core`/`drop_textures` в `build_models.py`; z нормируется на высоту mesh, поэтому `DROP_CORE_Z` остаётся в долях 0..1). v2 на `Base_GM_Pulse_AlphaBlend`/`MaterialType 27` в игре выглядела хуже (стеклянные размытые «облака», тёмные верхушки) — откатили.

### Как собрать (шпаргалка)
```
python tools\build_atlas.py        # иконки: prozrac/*.png -> Icons_ZCarry.dds + .lsx
python tools\build_models.py       # 3D: assets/models/*.dae -> GR2 + DDS + банки (--force, --only T1,T3_I)
python tools\gen_content.py        # stats, RT .lsx, локализация TSV, Lua data
python tools\validate.py           # кросс-проверка (должно быть VALIDATION OK)
python tools\build.py --install    # gen + build + pak + копия в MODS_DIR (ZCarry.pak)
python tools\enable_mod.py         # вписать/обновить ZCarry в modsettings.lsx (с бэкапом)
python tools\enable_mod.py --disable  # убрать из modsettings.lsx
```
`build.py --no-gen` — без перегенерации контента. PakTool: если чинил `Program.cs` — `dotnet build -c Release` в `tools\PakTool`. Gr2Tool (DAE/GR2 ↔ GR2, см. `assets/models/README.md`): `dotnet build -c Release` в `tools\Gr2Tool`.
Проверка после запуска игры: смотреть `Script Extender\ZCarry.log` (и консоль SE) — строки `[ZCarry]`: `server script loaded (build=..., Ext.Vars=..., GetModVariables=...)`, `session loaded (modvars=userdata)`, `carry dyn ... applied=...`, `pack carried`, `pack gone`, `marker status seen`, `essence applied ... count=N`, `boss drop:`, `drop:`. Если в логе `tick error` — смотреть троттлинг-сообщения `GetModVariables(...) failed` / `ModVars accessor missing`.
Быстрый чит-тест в консоли SE (после загрузки сейва): `Osi.TemplateAddTo("<rt guid>", Osi.GetHostCharacter(), 1, 1)` — например `ZC_Pack_T1` `cd06f6b8-92d2-585e-930e-015114653fcf`, капля паука `b81f65d4-fa16-51c5-acad-9a4b5f23cb10`, Мутная `c74933b5-9fe7-5049-a9fd-720a496f75fa`, Плотная `621b28b0-80dc-5787-9499-c82684d60821`; затем положить в инвентарь и смотреть лист персонажа. Если команда снова не добавляет предмет: проверить в консоли `Ext.Utils.Print(Ext.Stats.Get("OBJ_ZC_Pack_T1") ~= nil)` (загрузились ли статы) и `Ext.Utils.Print(Ext.Template.GetTemplate("cd06f6b8-92d2-585e-930e-015114653fcf") ~= nil)`.

### Открытые вопросы (ждут ответа пользователя)
- [x] T1: `OBJ_Backpack` (вариант A) — утверждено пользователем 17.12.
- [x] Названия базовых T1–T5 — утверждены пользователем 17.12.
- [x] E1–E6 — иконки капель: E1 Мутная, E2 Плотная, E3 Паук, E4 Грим, E5 Кетерик, E6 Рафаил; все PNG на месте, алиасы не нужны.
- [x] Шансы/минимальные уровни массового дропа (DENSE: 5% с ур. 8; MURKY: 10% с ур. 4) — подтверждены 18.12 (MURKY 10% ок с учётом мультиплеера).
- [x] Формат моделей: Collada `.dae` из Blender (вершинные цвета, без UV/текстур) → GR2 (`Gr2Tool`), текстуры запекаются из цвета. 8 паков сданы 19.12; капля `Drop.dae` — ещё нет (одна модель на 6 эссенций).
- [x] Эссенции в Honour-режиме: как в обычной игре (дроп с босса один раз на сохранение; массовые капли — по броску на каждую смерть).

---

## 12. Правила, чтобы не жечь контекст

- Не дампить целиком `english.loca` (23 МБ TSV) и merged RootTemplates (40+ МБ LSX).
- Искать только по конкретным handle/GUID/именам через `grep`/`Select-String`.
- Не искать папку игры — она в `PATHS.md`.
- Не перепроверять факты из раздела 10.
- Большие выводы сразу сохранять в этот файл, а не держать в контексте.
- Иконки и арт — отдельно от логики; не смешивать итерации.
