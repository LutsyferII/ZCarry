# ZCarry — тест крафтов улучшения рюкзаков на верстаке ZFrame (F7)

> Дата: 22.12.2026. Сборка ZCarry: **`2026-12-21.6-zfcraft`** (`dist\ZCarry.pak` — 9 646 000 байт, 111 файлов, md5 `2C45465D2BFFCBB580C9177707279EE6`).
> Сборка ZFrame: **`2026-12-22.3-iconfix`** (`dist\ZFrame.pak` — 72 451 байт, 26 файлов, md5 `F685BAC6DD3CC5B2CC5EE62C326478C5`) — добавлена загрузка внешних паков рецептов.
> Проверяет 8 бесформенных рецептов улучшения рюкзаков, которые ZCarry отдаёт верстаку ZFrame через `CraftRecipes\ZCarry.json` (см. `DESIGN.md` §3.5).
> OnUse-путь («Использовать» на рюкзаке) не менялся — отдельный чек-лист в `docs/craft_test.md`.

## 1. Что добавлено

- Новый серверный модуль ZCarry `Server/ZCarry_Craft.lua` (подключён в `BootstrapServer.lua` после `Server/ZCarry.lua`).
- 8 рецептов строятся из `Data.upgrades` (источник + материалы → результат), `shapeless = true`, `result = { stats = route.result, amount = 1 }`.
- `name` рецепта — локализованное имя рюкзака-результата (RU в русской локали, EN в английской); fallback — `resultName` из `ZCarry_Data.lua`.
- **Мост между модами — файл, а не прямой вызов:** Lua-среды модов изолированы, `ZFrame.Craft` из ZCarry не виден. ZCarry пишет JSON-пак в `<Script Extender>\CraftRecipes\ZCarry.json` на бутстрапе и на `SessionLoaded` (если имена локализовались). ZFrame (`Server/Craft.lua`, `Craft.ReloadExternalRecipes`) читает все `CraftRecipes/*.json` на бутстрапе, на `SessionLoaded` и ещё раз через 1.5 с и регистрирует рецепты с `replace = true`; неизменившийся файл не перечитывается.
- ZFrame — **мягкая зависимость**: без него ZCarry работает как раньше (OnUse); файл `CraftRecipes\ZCarry.json` просто никто не прочитает.
- Непустой контейнер верстак не списывает: `ZFrame.Inventory.Consume` пропускает непустые контейнеры (как и OnUse).

### 1.1. Список рецептов

| id рецепта | Источник (`any`, 1 шт.) | Материалы (по 1 шт.) | Результат |
|---|---|---|---|
| `zc_upg_vanilla_t1` | пустой ванильный `OBJ_Backpack` (любой из 15 RT) | `OBJ_Rope` **или** `OBJ_Rope_Pier`; `ALCH_Ingredient_Part_SpiderGland` | `OBJ_ZC_Pack_T1` — Латаная котомка |
| `zc_upg_t1_t2` | `OBJ_ZC_Pack_T1` | `ALCH_Ingredient_Part_WoodBark`; `OBJ_Crystal_PurpleFluorite_Shard` | `OBJ_ZC_Pack_T2` — Кристальная котомка |
| `zc_upg_t2_t3` | `OBJ_ZC_Pack_T2` | `ALCH_Ingredient_Mushroom_ShadowrootSac`; `ALCH_Ingredient_Loot_DivineBoneShard` | `OBJ_ZC_Pack_T3` — Костяная котомка |
| `zc_upg_t3_t4` | `OBJ_ZC_Pack_T3` | `ALCH_Ingredient_Loot_BehirScales`; `ALCH_Ingredient_Loot_WyvernStinger` | `OBJ_ZC_Pack_T4` — Чешуйчатый вьюк |
| `zc_upg_t3_t3_i` | `OBJ_ZC_Pack_T3` | `OBJ_InfernalPlate`; `UNI_PUZ_MithralOre` | `OBJ_ZC_Pack_T3_I` — Сбруя Обугленного |
| `zc_upg_t3_i_t4_i` | `OBJ_ZC_Pack_T3_I` | `OBJ_InfernalPlate_B`; `GLO_SoulCoin` | `OBJ_ZC_Pack_T4_I` — Хребет из обогащённого железа |
| `zc_upg_t4_t5` | `OBJ_ZC_Pack_T4` | `ALCH_Ingredient_Loot_XornScales`; `ALCH_Ingredient_Loot_CloudGiantFinger` | `OBJ_ZC_Pack_T5` — Вьюк титана |
| `zc_upg_t4_i_t5_i` | `OBJ_ZC_Pack_T4_I` | любая из 6 `QUEST_HAG_HagHair_*`; `ALCH_Ingredient_Loot_DivineBoneShard` | `OBJ_ZC_Pack_T5_I` — Прядь ведьмы |

Порядок регистрации — как в таблице. Шесть маршрутов `T4_I → T5_I` (разные волосы карги) объединены в один рецепт с `{ any = 6 волос }`.

**Известное ограничение UI ZFrame:** в `craft.recipes` и палитре «recipe items» попадает только первый вариант из `any` (`OBJ_Backpack` + `OBJ_Rope` для T1, первые волосы карги для T5-I). Альтернативы (`OBJ_Rope_Pier`, другие волосы) сервер матчит, если положить их в сетку вручную в режиме `Filter: all items` (см. §5).

## 2. Установка и запуск

1. Закрыть Baldur's Gate 3 (пока игра запущена, pak-файлы заняты).
2. Сделать резервную копию `modsettings.lsx` (`%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\modsettings.lsx`).
3. Убедиться, что в `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\` лежат оба pak:

```powershell
$m = Join-Path $env:LOCALAPPDATA "Larian Studios\Baldur's Gate 3\Mods"
foreach ($n in 'ZCarry.pak','ZFrame.pak') {
  $p = Join-Path $m $n
  "{0} {1} {2}" -f $n, (Get-Item -LiteralPath $p).Length, (Get-FileHash -LiteralPath $p -Algorithm MD5).Hash
}
# ZCarry.pak 9646000 2C45465D2BFFCBB580C9177707279EE6
# ZFrame.pak 72451   F685BAC6DD3CC5B2CC5EE62C326478C5
```

4. Оба мода включены в `modsettings.lsx` (порядок ZCarry → ZFrame допустим: рецепты зарегистрируются на `SessionLoaded`).
5. Запустить игру, загрузить сейв, подождать 10–15 с.

### 2.1. Ожидаемые строки в логах

`%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Script Extender\ZCarry.log`:

```
[ZCarry] server script loaded (build=2026-12-21.6-zfcraft, ...)
[ZCarry] zframe recipes: wrote 8 recipes -> CraftRecipes/ZCarry.json (zc_upg_vanilla_t1, zc_upg_t1_t2, zc_upg_t2_t3, zc_upg_t3_t4, zc_upg_t3_t3_i, zc_upg_t3_i_t4_i, zc_upg_t4_t5, zc_upg_t4_i_t5_i) [bootstrap]
[ZCarry] session loaded (modvars=userdata)
```

Если stats/локализация уже готовы на `SessionLoaded` (обычно да), появится ещё строка `zframe recipes: updated 8 recipes -> CraftRecipes/ZCarry.json (...) [SessionLoaded]` — это нормально. Не должно быть `zframe recipes: failed to write ...`, `json encode failed`, `Ext.IO/Ext.Json unavailable`.

`ZFrame.log`:

```
[ZFrame] ... craft: recipe registered: zf_probe_diag (shaped)    -- тестовые ZFrame на месте
[ZFrame] ... craft: recipe registered: zf_probe_mix (shapeless)
[ZFrame] ... craft: external recipes: ZCarry -> 8 ok, 0 errors (version=2026-12-21.6-zfcraft)
[ZFrame] ... craft: recipe registered: zc_upg_vanilla_t1 (shapeless)   -- 8 строк zc_upg_*
...
[ZFrame] ... craft: external recipes reload (bootstrap): 8 registered, 0 errors, total recipes=10
[ZFrame] ... craft: module loaded (recipes=10, rpc=true)
[ZFrame] ... server script loaded (build=2026-12-22.3-iconfix, ...)
```

Возможен вариант, когда при бутстрапе ZFrame файла ещё нет (ZFrame загрузился раньше ZCarry), а на `SessionLoaded`/`delayed` появляются `external recipes: ZCarry -> 8 ok, 0 errors` и `total recipes=10`. Не должно быть `external recipe error`, `bad json`, `skipped (mod not loaded)`.

## 3. Консоль SE (сервер)

Открыть консоль Script Extender (Enter в игре при `"CreateConsole": true`), вводить по одной строке:

```
!zf.self
!zf.craft recipes
!zf.craft info
!zf.craft check zc_upg_t1_t2
```

Ожидается:
- `!zf.self` — без ошибок, `Craft` модуль на месте; `recipes=10` (2 тестовых + 8 `zc_upg_*`).
- `!zf.craft recipes` — 8 рецептов `zc_upg_*` (shapeless, name = локализованное имя рюкзака-результата, ingredients с `any` для источника) **плюс** прежние `zf_probe_diag` и `zf_probe_mix`.
- `!zf.craft info` — `recipes=10`, список id, включая все 8 `zc_upg_*`.
- `!zf.craft check zc_upg_t1_t2` без предметов в инвентаре — `craftable=false` / `insufficient` (missing: `OBJ_ZC_Pack_T1`, `ALCH_Ingredient_Part_WoodBark`, `OBJ_Crystal_PurpleFluorite_Shard`).

Для проверки альтернатив в раскладке (не обязательно ждать F7):

```
!zf.craft match 47805d79-88f1-4933-86eb-f78f67cbc33f 63400c5f-cc10-4009-8d8f-b01dbb47060a 1db12e7c-e88b-4151-af11-4e2010ef319d
```

Ожидается матч `zc_upg_vanilla_t1` (Backpack + второй канат `OBJ_Rope_Pier` + SpiderGland; порядок ячеек не важен, пустые ячейки — `-`).

## 4. Спавн предметов для теста

Сначала один раз в консоли SE:

```lua
give = function(...) for _, g in ipairs({...}) do Osi.TemplateAddTo(g, Osi.GetHostCharacter(), 1, 1) end end
```

RT GUID для спавна (полные таблицы — `docs/craft_test.md` §3.1–3.2):

| Предмет | RT GUID |
|---|---|
| `OBJ_Backpack` (ванильный) | `47805d79-88f1-4933-86eb-f78f67cbc33f` |
| `OBJ_Rope` | `df2f61bb-be7c-48d0-a9fd-1bfe8d5be73a` |
| `OBJ_Rope_Pier` | `63400c5f-cc10-4009-8d8f-b01dbb47060a` |
| `ALCH_Ingredient_Part_SpiderGland` | `1db12e7c-e88b-4151-af11-4e2010ef319d` |
| `ALCH_Ingredient_Part_WoodBark` | `2daaea29-7606-4f81-8d83-7285a2948bb1` |
| `OBJ_Crystal_PurpleFluorite_Shard` | `fef1900a-402c-455f-8c63-87bdaedac6d7` |
| `ALCH_Ingredient_Mushroom_ShadowrootSac` | `44eaf801-ed52-4322-ae70-31258dd93c82` |
| `ALCH_Ingredient_Loot_DivineBoneShard` | `8f7f7240-0218-4aa9-b849-bc2f57e21b5e` |
| `ALCH_Ingredient_Loot_BehirScales` | `0970e30e-f26a-4050-9f48-13923163d7b9` |
| `ALCH_Ingredient_Loot_WyvernStinger` | `a8231611-b876-4ef8-8166-12680f014349` |
| `ALCH_Ingredient_Loot_XornScales` | `7a8e6286-82f8-47f8-a576-b91996542a39` |
| `ALCH_Ingredient_Loot_CloudGiantFinger` | `c9f4a4f1-7d4e-4958-bc7a-bd7d5dfbd161` |
| `OBJ_InfernalPlate` | `6242490e-42c9-49f0-bc3b-4e7ec11c0fe7` |
| `UNI_PUZ_MithralOre` | `f65292f7-a930-48a3-a803-914da4781056` |
| `OBJ_InfernalPlate_B` | `4a1dec56-1b6d-4faa-8bfb-719a0efd3f9e` |
| `GLO_SoulCoin` | `8c68e68d-96d4-45d6-804c-5f31ac948ff3` |
| `QUEST_HAG_HagHair_*` (6 шт.) | см. `docs/craft_test.md` §3.1 (например, `QUEST_HAG_HagHair_Charisma` = `eec5de82-c988-40e6-8f10-474d5675c550`) |
| Наши рюкзаки T1–T5-I | см. `docs/craft_test.md` §3.2 (`cd06f6b8-…` T1, `8ad5bc9e-…` T2, `4aafa669-…` T3, `9050d30b-…` T4, `ea8b83e0-…` T5, `38ec1cfa-…` T3-I, `f86899d8-…` T4-I, `77ddc500-…` T5-I) |

Все ингредиенты должны лежать в инвентаре текущего (хост) персонажа на верхнем уровне; исходный рюкзак — **пустой**.

## 5. Сценарий: крафт на верстаке (F7)

1. Выдать в инвентарь: пустой ванильный Backpack, `OBJ_Rope`, `ALCH_Ingredient_Part_SpiderGland`.
2. Нажать **F7** — открывается окно «ZFrame Workbench». В `ZFrame.log`: `workbench: module loaded ...`, `workbench: opened`, `workbench: recipes loaded: 10 (...)` (в списке есть `zc_upg_vanilla_t1`), `workbench: inventory items: N (...)`.
3. Перетащить (режим сетки) или выбрать кликом (режим списка) Backpack, Rope и SpiderGland в любые 3 слота сетки 3×3. Порядок не важен.
4. В окне появляется `Ready: <имя> [zc_upg_vanilla_t1]`, в `Result` — иконка/имя `OBJ_ZC_Pack_T1`, кнопка **Craft** активна. В `ZFrame.log`:

```
workbench: slot N placed: OBJ_Backpack (или placed (drop): ...)
workbench: check: craftable=true recipe=zc_upg_vanilla_t1 text=Ready: ... [zc_upg_vanilla_t1]
```

5. Нажать **Craft**. Ожидается: предметы списаны, сетка очищена, палитра обновлена, в инвентаре появился `OBJ_ZC_Pack_T1`. В `ZFrame.log`:

```
workbench: craft requested
workbench: Crafted <имя> [zc_upg_vanilla_t1]: <template GUID> x1
```

6. Проверить, что бонус грузоподъёмности обновился (пассив `ZC_PACK_T1` на персонаже; в `ZCarry.log` — пересчёт `reconcile ...`).
7. Повторить для остальных маршрутов (каждый раз с пустым исходным рюкзаком):

| # | Что выдать | Положить в сетку | Ожидаемый рецепт / результат |
|---|---|---|---|
| 1 | Backpack + Rope + SpiderGland | всё трое | `zc_upg_vanilla_t1` → `OBJ_ZC_Pack_T1` |
| 2 | T1 + WoodBark + PurpleFluorite | всё трое | `zc_upg_t1_t2` → `OBJ_ZC_Pack_T2` |
| 3 | T2 + ShadowrootSac + DivineBoneShard | всё трое | `zc_upg_t2_t3` → `OBJ_ZC_Pack_T3` |
| 4 | T3 + BehirScales + WyvernStinger | всё трое | `zc_upg_t3_t4` → `OBJ_ZC_Pack_T4` |
| 5 | T3 + InfernalPlate + MithralOre | всё трое | `zc_upg_t3_t3_i` → `OBJ_ZC_Pack_T3_I` |
| 6 | T3-I + InfernalPlate_B + SoulCoin | всё трое | `zc_upg_t3_i_t4_i` → `OBJ_ZC_Pack_T4_I` |
| 7 | T4 + XornScales + CloudGiantFinger | всё трое | `zc_upg_t4_t5` → `OBJ_ZC_Pack_T5` |
| 8 | T4-I + любая HagHair + DivineBoneShard | всё трое | `zc_upg_t4_i_t5_i` → `OBJ_ZC_Pack_T5_I` |

Для #5/#6: T3 с обоими наборами материалов в инвентаре — в сетку кладётся один набор, матчится соответствующий рецепт (как в OnUse).

### 5.1. Проверка альтернатив `any`

1. Backpack + **`OBJ_Rope_Pier`** + SpiderGland: в палитре включить `Filter: all items` (галочка `Filter: all items` / кнопка `Filter: recipe items` → переключить), найти в списке/сетке второй канат, положить вручную вместе с Backpack и SpiderGland. Ожидается `check: craftable=true recipe=zc_upg_vanilla_t1`, Craft выдаёт `OBJ_ZC_Pack_T1`.
2. T4-I + **другие волосы карги** (не первые в списке, например `QUEST_HAG_HagHair_Charisma`) + DivineBoneShard — аналогично в `Filter: all items`; ожидается `zc_upg_t4_i_t5_i` → `OBJ_ZC_Pack_T5_I`. Достаточно проверить одни «не первые» волосы; серверный матчинг одинаков для всех 6.
3. В `Filter: recipe items` палитра может не показывать альтернативы (известное ограничение UI ZFrame, см. §1.1) — это не ошибка ZCarry.

## 6. Негативные проверки (ничего не расходуется)

1. **Непустой контейнер.** Положить в ванильный Backpack любой предмет (например, зелье или канат), в инвентаре — второй канат и SpiderGland. На верстаке положить Backpack + Rope + SpiderGland: `Ready` не появляется, `check` → `insufficient` (missing — источник), **Craft** неактивна; Backpack с содержимым и материалы на месте. Вынуть предмет из Backpack (Backpack пуст) → `check` снова `craftable=true` (если материалы ещё в сетке — нажать Refresh/переложить), Craft срабатывает.
2. **Не хватает материала.** Backpack + Rope без SpiderGland → `insufficient`, missing `ALCH_Ingredient_Part_SpiderGland`; ничего не списывается.
3. **Пустая сетка / один предмет** → `no_recipe` / не craftable, ничего не происходит.
4. **Повторная загрузка сейва в том же запуске.** JSON не изменился → ZCarry не перезаписывает файл, ZFrame не перечитывает его (строк `external recipes ...` при повторной загрузке нет или они не дублируют рецепты), `!zf.craft recipes` по-прежнему 10 (без дублей `zc_upg_*`), ошибок `duplicate_id`/`already exists` нет, крафт работает. При желании: `!zf.craft reload` в консоли → `craft: reload external recipes -> ok, registered=0, total=10`.
5. **Мягкая зависимость (опционально).** Отключить ZFrame в `modsettings.lsx` (резервная копия!), загрузить сейв: `ZCarry.log` → `zframe recipes: wrote 8 recipes -> CraftRecipes/ZCarry.json ...` (файл просто лежит, его никто не читает), ошибок в `ZCarry.log` нет; OnUse-улучшение (например, T1 → T2 через «Использовать») работает как раньше. После проверки вернуть ZFrame.

## 7. Регресс

- **OnUse** хотя бы один маршрут (например, T1 → T2 через ПКМ → «Использовать» на пустом T1) — работает, уведомление прежнее (`ZCarry.log`: `upgrade T1 marker=...`, `notify ... [ok:T2]`).
- **F6** (демо UI-кита ZFrame) и **F7** (верстак) открываются без ошибок; тестовые рецепты `zf_probe_diag` / `zf_probe_mix` в `!zf.craft recipes` и в палитре на месте.
- В `ZFrame.log` нет `handler error`, `create failed`, `Add failed`, `craft add failed`, `external recipe error`, `bad json`.
- В `ZCarry.log` нет `attempt to`, `failed`, `error` (кроме допустимых `ShowNotification failed` при отладке).

## 8. Что прислать

1. `ZCarry.log` — строки после загрузки сейва (нужны `server script loaded (build=2026-12-21.6-zfcraft ...)`, `zframe recipes: wrote/updated ...`, `session loaded`) и строки после крафтов.
2. `ZFrame.log` — строки `external recipes: ZCarry ...`, регистрации `zc_upg_*`, открытия F7, `check: ...`, `craft requested`, `Crafted ...` (или ошибки).
3. Вывод консоли SE: `!zf.craft recipes`, `!zf.craft info`, при необходимости `!zf.craft match ...`.
4. Скриншоты F7: `Ready` с результатом и инвентарь после Craft (для 2–3 маршрутов, включая T3→T4 vs T3→T3-I и любые альтернативы).
5. По каждому пункту §5–§7 — прошло/не прошло; для негативных проверок — что именно показал `check` и остались ли предметы.

## 9. Откат

- Игра закрыта; восстановить `modsettings.lsx` из резервной копии (или отключить ZFrame/ZCarry скриптом `tools\enable_mod.py` соответствующего мода).
- Вернуть предыдущие паки из бэкапа: ZCarry `.5-reload` (`9 642 207` байт, md5 `BEE8C8449940D8C1756027397B0DBDC8`) и ZFrame `2026-12-22.1-containers` (или `2026-12-21.13-workbench3`), если нужно откатить и сами моды; можно также удалить файл `Script Extender\CraftRecipes\ZCarry.json`.
- Сейвы остаются загружаемыми; выданные консолью предметы останутся в сейве — лучше тестировать на отдельном сохранении.
