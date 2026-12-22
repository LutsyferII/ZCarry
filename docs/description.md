# ZCarry — описание мода для сайтов (RU / EN)

> Дата: 22.12.2026. Версия для публикации: **1.0.0**.
> Пак: `dist\ZCarry.pak` — 9 646 000 байт, 111 файлов, md5 `2C45465D2BFFCBB580C9177707279EE6`, сборка `2026-12-21.6-zfcraft`.
> Опциональный ZFrame (верстак F7): `dist\ZFrame.pak` — 72 451 байт, 26 файлов, md5 `F685BAC6DD3CC5B2CC5EE62C326478C5`, сборка `2026-12-22.3-iconfix`.
> Ниже — готовые тексты для страницы мода (mod.io, Nexus Mods, bg3.wiki и т.п.): в каждом языке сначала поля карточки (название, теглайн, теги, короткое описание), затем полное описание и список изменений.
> Куда что копировать: «Название» → Name, «Теглайн» → подзаголовок/тэглайн, «Короткое описание» → Summary (лимит ~350 символов), «Расширенное описание для карточки» → Summary там, где лимит ~1000, «Полное описание» → Description, «Что нового» → Changelog/Release notes.
> Формат — Markdown (заголовки, таблицы, списки). Если сайт принимает BBCode/HTML, таблицы и заголовки нужно перевести в его разметку; сам текст менять не нужно.
> Все числа (формула, множители, проценты, +кг, шансы) взяты из `tools/gen_content.py` и `Mods/ZCarry/ScriptExtender/Lua/Server/ZCarry.lua`.

---

# Русский (RU)

## Название и карточка

- **Название:** `ZCarry — прогрессия грузоподъёмности`
- **Теглайн (одна строка):** Больше груза без читов: уровни, рюкзаки и эссенции.
- **Теги:** грузоподъёмность, инвентарь, рюкзаки, прогрессия, эссенции, баланс, Script Extender

## Короткое описание (Summary, до 350 символов)

ZCarry — прогрессия грузоподъёмности: бонус за уровень (до +40%), рюкзаки T1–T5 (до ×1,90) и инфернальная ветка T3-I→T5-I (до ×3,15) из ванильных материалов, плюс капли-эссенции с врагов и боссов на постоянные +кг. Улучшение — через «Использовать» или верстак ZFrame (F7). Нужен BG3 Script Extender.

## Расширенное описание для карточки (до 1000 символов)

**ZCarry — прогрессия грузоподъёмности.** Персонажи получают бонус к грузоподъёмности за уровень (до +40% на 12+), могут улучшать рюкзаки T1–T5 (до ×1,90) и инфернальную ветку T3-I→T5-I (до ×3,15) ценой редких материалов, а с врагов и боссов выпадают капли-эссенции, дающие постоянные +кг. Итог: `(40 + 10×STR) × бонус уровня × лучший рюкзак + сумма капель`. Из нескольких рюкзаков работает только самый сильный, и только у того, кто его несёт. Нужен Norbyte's BG3 Script Extender. Языки: русский, английский.

## Полное описание

### Что такое ZCarry

ZCarry добавляет в Baldur's Gate 3 **прогрессию грузоподъёмности** — не мгновенный чит, а постепенное усиление по мере прохождения:

1. **Бонус за уровень** — автоматический пассивный бонус, который растёт вместе с уровнем персонажа.
2. **Рюкзаки T1–T5** — цепочка улучшений из ванильных материалов разных актов: ПКМ → «Использовать» на пустом рюкзаке.
3. **Инфернальная ветка T3-I→T5-I** — более сильные рюкзаки, но за них приходится платить редкими и морально «дорогими» материалами (улучшения Карлах, мифрильная руда, волосы тётушки Этель).
4. **Капли (эссенции)** — расходуемые предметы, которые навсегда дают персонажу плоские +кг. Разовая награда с боссов и редкий повторяемый дроп с обычных врагов.

Мод не заменяет ванильные файлы и не меняет базовые правила игры: он добавляет собственные предметы, пассивные умения, действие улучшения рюкзаков и небольшой серверный скрипт.

### Как считается грузоподъёмность

```
Грузоподъёмность = (40 + 10 × STR) × бонус уровня × бонус лучшего рюкзака + сумма +кг от капель
```

- **STR** — итоговая Сила персонажа (со всеми бонусами).
- **Бонус уровня (L)** — от ×1,10 до ×1,40, включается автоматически.
- **Бонус рюкзака (P)** — множитель самого сильного рюкзака, который лежит в инвентаре персонажа (`×1,15 … ×3,15`). Остальные рюкзаки в инвентаре не дают ничего.
- **Сумма капель (F)** — сумма всех поглощённых персонажем капель (`+1 … +25 кг` за штуку; капли складываются друг с другом и сами с собой без ограничения). Плоские кг прибавляются уже после всех множителей, поэтому проценты уровня и рюкзака их не умножают.

**Примеры (STR 16, база 200 кг):**

| Ситуация | Расчёт | Итог |
|---|---|---|
| Обычная игра, STR 16 | 40 + 10×16 | **200 кг** |
| Ур. 6, Костяная котомка (T3) | 200 × 1,20 × 1,45 | **348 кг** |
| Ур. 12, Вьюк титана (T5) | 200 × 1,40 × 1,90 | **532 кг** |
| Ур. 12, Прядь ведьмы (T5-I) | 200 × 1,40 × 3,15 | **882 кг** |
| Ур. 12, Прядь ведьмы (T5-I), STR 20 | (40 + 200) × 1,40 × 3,15 | **1058,4 кг** |
| Ур. 12, T5-I + все 4 боссовые капли (+55 кг) | 882 + 55 | **937 кг** |

### Бонус за уровень

Работает автоматически для каждого члена партии; ничего надевать не нужно.

| Уровень | Пассив | Множитель |
|---|---|---|
| 1–2 | — | без бонуса |
| 3–5 | Грузоподъёмность I | ×1,10 (+10%) |
| 6–8 | Грузоподъёмность II | ×1,20 (+20%) |
| 9–11 | Грузоподъёмность III | ×1,30 (+30%) |
| 12+ | Грузоподъёмность IV | ×1,40 (+40%) |

### Рюкзаки: обычная цепочка T1 → T5

Улучшение выполняется через «Использовать» на самом рюкзаке: положите **пустой** рюкзак-источник и нужные материалы в инвентарь одного персонажа, нажмите **ПКМ по рюкзаку → «Использовать»**. Рюкзак-источник и материалы расходуются, вместо них в инвентаре появляется рюкзак следующего тира, а внизу экрана — уведомление «Улучшено: …». Если ингредиентов не хватает, рюкзак не пуст или одинаковых рюкзаков несколько, ничего не расходуется — мод покажет подсказку.

| Тир | Название | Бонус | Улучшение |
|---|---|---|---|
| T1 | Латаная котомка | ×1,15 (+15%) | Пустой Рюкзак + Веревка + Паутинная железа |
| T2 | Кристальная котомка | ×1,28 (+28%) | Пустая Латаная котомка + Древесная кора + Осколок фиолетового флюорита |
| T3 | Костяная котомка | ×1,45 (+45%) | Пустая Кристальная котомка + Мешочек тенекорня + Осколок божественной кости |
| T4 | Чешуйчатый вьюк | ×1,65 (+65%) | Пустая Костяная котомка + Чешуя бехира + Жало виверны |
| T5 | Вьюк титана | ×1,90 (+90%) | Пустой Чешуйчатый вьюк + Чешуя зорна + Палец облачного великана |

Важно:

- Для T1 подходит **любая** ванильная Веревка (учтены оба варианта предмета «Веревка» в данных игры).
- Все ингредиенты — существующие предметы Baldur's Gate 3; мод не добавляет новых ингредиентов и не меняет их добычу.
- **Пустой рюкзак.** Улучшение срабатывает только на пустом рюкзаке: если вы храните в нём вещи, выложите их перед «Использовать».
- **Верстак ZFrame (F7).** Если установлен мод **ZFrame**, те же улучшения доступны как рецепты на его верстаке (клавиша F7): положите пустой рюкзак-источник и материалы в сетку 3×3 и нажмите **Craft** (порядок не важен). Заполненный рюкзак верстак не расходует. Без ZFrame всё работает как обычно — через «Использовать».
- **Только один рюкзак каждого вида для улучшения.** Если в инвентаре лежат два одинаковых рюкзака одного тира, мод откажется улучшать, чтобы не удалить не тот экземпляр; оставьте один.
- **Только один рюкзак даёт бонус.** Если персонаж несёт несколько рюкзаков, действует только самый сильный (например, при T1 и T5 в инвентаре активен бонус T5 ×1,90; уберите T5 — включится T1 ×1,15). Бонусы рюкзаков не перемножаются и не складываются.
- **Только носитель.** Бонус получает тот персонаж, в чьём инвентаре лежит рюкзак. Переложили рюкзак другому — бонус перешёл к нему. В сундуке в лагере бонус не действует.
- Каждый член партии получает собственный бонус за уровень и собственный лучший рюкзак.

### Инфернальная ветка T3-I → T5-I

Альтернатива обычной ветке: начинается от Костяной котомки (T3) и даёт гораздо более сильные рюкзаки. Это отдельный выбор — можно пойти в обычные T4/T5 или в инфернальные T3-I/T4-I/T5-I; получить оба варианта из одного рюкзака нельзя, базовый рюкзак при улучшении расходуется. Если у Костяной котомки есть ингредиенты на оба маршрута, срабатывает обычный T4. Улучшения инфернальной ветки делаются так же: **ПКМ → «Использовать»** на пустом рюкзаке-источнике при наличии материалов в инвентаре того же персонажа.

| Тир | Название | Бонус | Улучшение |
|---|---|---|---|
| T3-I | Сбруя Обугленного | ×2,55 (+155%) | Костяная котомка + Адское железо + Мифрильная руда |
| T4-I | Хребет из обогащённого железа | ×2,85 (+185%) | Сбруя Обугленного + Обогащенное адское железо + Монета души |
| T5-I | Прядь ведьмы | ×3,15 (+215%) | Хребет из обогащённого железа + Волосы тетушки Этель (любого из 6 вариантов) + Осколок божественной кости |

> **Цена инфернальной ветки — подумайте дважды:**
> - **Адское железо** — одно из улучшений Карлах (её личного квеста).
> - **Мифрильная руда** — за всю игру её всего две штуки, и она нужна у Адамантиновой кузни.
> - **Обогащенное адское железо** — ещё одно улучшение Карлах.
> - **Монета души** — топливо Карлах.
> - **Волосы тетушки Этель** — уникальная награда за сделку с Этель, даёт постоянный **+1 к характеристике** на выбор; второй раз их получить нельзя. Для улучшения T5-I подойдёт любой из шести вариантов (Сила, Телосложение, Ловкость, Интеллект, Мудрость, Харизма) — какой угодно, лишь бы он был потрачен.

Если вы не хотите тратить эти предметы — просто улучшайте обычные T4 и T5: для них не нужно ничего из перечисленного.

### Капли (эссенции)

Капли — расходуемые предметы (вес 0,1 кг). Примените каплю в инвентаре персонажа — она исчезнет, а персонаж **навсегда** получит указанные +кг к грузоподъёмности. Капли складываются между собой и сами с собой без ограничения; счётчик ведётся отдельно для каждого персонажа. Плоские кг прибавляются к итогу уже после множителей уровня и рюкзака.

| Капля | +кг | Откуда |
|---|---|---|
| Мутная капля | +1 кг | Обычные (не боссы) враги уровня 4 и выше — шанс 10% |
| Плотная капля | +2 кг | Обычные (не боссы) враги уровня 8 и выше — шанс 5% |
| Капля яда матриарха | +5 кг | Фазовый паук-матриарх (разово за прохождение) |
| Капля мифрильной крови | +10 кг | Грим, страж Адамантиновой кузни (разово за прохождение) |
| Капля миркулитовой скверны | +15 кг | Кетерик Торм в последнем облике (разово за прохождение) |
| Капля адского пламени | +25 кг | Рафаил, хозяин Дома Надежды (разово за прохождение) |

Как выпадают капли:

- **Боссовые капли** выпадают в лут трупа босса один раз за сохранение при победе над соответствующим боссом; повторное убийство или перезагрузка не создадут вторую каплю.
- **Мутная и Плотная капли** могут выпасть с любого врага, который не является боссом и не входит в вашу партию; шанс зависит только от уровня врага. Сначала проверяется Плотная капля (уровень ≥ 8, 5%), затем Мутная (уровень ≥ 4, 10% от оставшегося шанса). За одно убийство выпадает **не больше одной капли**.
- Капля падает в **лут трупа** (окно обыска убитого врага) — её нужно забрать лутом. Если положить в труп не удалось, капля падает на землю рядом с телом; в крайнем случае — в инвентарь хоста (в одиночной игре — ваш персонаж).
- Работает и в режиме Honour — правила те же.

### Требования

- **Baldur's Gate 3** (проверено на Patch 8 HotFix 11, версия игры 4.1.1.7854485).
- **Norbyte's Baldur's Gate 3 Script Extender** (BG3SE) API v30 или новее — **обязателен**: без него серверная Lua-логика мода (бонусы, рюкзаки, капли) не работает. Установите BG3SE (в BG3 Mod Manager: *Tools → Download & Install Script Extender*) и запустите игру один раз.
- **ZFrame** (необязательно) — мод-фреймворк с верстаком (F7). Если он установлен (сборка `2026-12-22.3-iconfix` или новее), те же улучшения рюкзаков доступны как рецепты верстака. Без ZFrame мод полностью работает через «Использовать».
- Других зависимостей нет.

### Установка

**Через BG3 Mod Manager (рекомендуется):**

1. Установите Script Extender (см. выше).
2. В BG3MM: *File → Import Mod* → выберите `ZCarry.pak` (или скопируйте его в папку `Mods` вручную).
3. Перетащите **ZCarry** в список активных модов справа и сохраните/примените порядок загрузки (*Save Load Order* / *Export Order*). Порядок относительно других модов не критичен.
4. Запустите игру.

**Вручную:**

1. Скопируйте `ZCarry.pak` в `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\` (обычно `C:\Users\<имя>\AppData\Local\Larian Studios\Baldur's Gate 3\Mods\`).
2. Подключите мод в BG3 Mod Manager (пункт 3 выше) или добавьте его в `modsettings.lsx`.

### Совместимость

- Мод не перезаписывает ванильные файлы и не редактирует существующие предметы, заклинания или классы — совместим с большинством модов.
- **Не используйте вместе с другими модами на грузоподъёмность** (изменяющими базовую грузоподъёмность, `CarryCapacityMultiplier` или добавляющими свои бонусы веса): эффекты могут не складываться или мешать друг другу. ZCarry не суммирует свои множители с чужими пассивками-множителями.
- Мультиплеер: мод и Script Extender должны быть установлены у **всех** игроков. Капли с боссов и массовый дроп выдаются хосту, а бонусы рюкзаков и уровней считаются для каждого персонажа отдельно.

### Удаление и сохранения

- Мод можно отключить и удалить в любой момент: сохранения остаются загружаемыми.
- После удаления созданные модом предметы (рюкзаки, капли) и все его бонусы исчезнут; потраченные на улучшение ванильные предметы не возвращаются.
- Счётчики капель и отметки о разовых дропах с боссов хранятся в сохранении отдельно (по UUID мода): если снова включить мод в том же сохранении, прогресс по каплям сохранится.
- Перед удалением на всякий случай сделайте резервную копию сохранения.

### Технические детали

| Параметр | Значение |
|---|---|
| Автор | Zarj |
| UUID мода | `14f1ac3a-72b7-4874-8030-b86f55b2f11f` |
| Version64 | `216172782113783812` |
| Тип / цель | Add-on / Story |
| Script Extender API | RequiredVersion 30 |
| Версия | 1.0.0 (сборка `2026-12-21.6-zfcraft`) |
| Языки | русский, английский |
| Файл | `ZCarry.pak` (9 646 000 байт, md5 `2C45465D2BFFCBB580C9177707279EE6`) |
| Файлы на диске | при установленном ZFrame мод пишет `Script Extender\CraftRecipes\ZCarry.json` — список рецептов для верстака (без ZFrame файл просто лежит и не читается) |

Благодарности: **Norbyte** — за Script Extender и его API; **Larian Studios** — за Baldur's Gate 3.

### Что нового (1.0.0)

Первая публичная версия (сборка `2026-12-21.6-zfcraft`).

- **Бонус за уровень:** ×1,10 / ×1,20 / ×1,30 / ×1,40 на уровнях 3 / 6 / 9 / 12+ — автоматически для каждого члена партии.
- **Рюкзаки T1 → T5:** ×1,15 … ×1,90, улучшение через ПКМ → «Использовать» на пустом рюкзаке.
- **Инфернальная ветка T3-I → T5-I:** ×2,55 … ×3,15 за редкие материалы (адское железо, мифрильная руда, волосы тётушки Этель).
- **Капли-эссенции:** Мутная (+1 кг, 10%, ур. ≥ 4) и Плотная (+2 кг, 5%, ур. ≥ 8) с обычных врагов; четыре боссовые капли (+5 / +10 / +15 / +25 кг) — разово за прохождение. Дроп падает в лут трупа, не больше одной капли за убийство.
- **Верстак ZFrame (F7):** 8 рецептов тех же улучшений в сетке 3×3 (если установлен ZFrame); непустой рюкзак не расходуется.
- Работает в Honour; совместимо с существующими сохранениями, прогресс по каплям хранится в сохранении.

---

# English (EN)

## Name and card

- **Name:** `ZCarry — Carry Capacity Progression`
- **Tagline (one line):** More carry weight without cheats: levels, packs and essences.
- **Tags:** carry weight, inventory, backpacks, progression, essences, balance, Script Extender

## Short description (Summary, up to 350 characters)

ZCarry adds carry capacity progression: a level bonus (up to +40%), T1–T5 backpack upgrades (up to ×1.90) and an infernal T3-I→T5-I branch (up to ×3.15) made from vanilla materials, plus essence drops from enemies and bosses for permanent +kg. Upgrade via Use or the ZFrame workbench (F7). Requires BG3 Script Extender.

## Extended card description (up to 1000 characters)

**ZCarry — carry capacity progression.** Characters gain a level-based carry capacity bonus (up to +40% at level 12+), can upgrade T1–T5 backpacks (up to ×1.90) and an infernal T3-I→T5-I branch (up to ×3.15) at the cost of rare materials, and collect essence drops from bosses and regular enemies for permanent flat +kg. The total is `(40 + 10×STR) × level bonus × best pack + sum of drops`. Only the strongest carried pack applies, and only to the character carrying it. Requires Norbyte's BG3 Script Extender. Languages: English, Russian.

## Full description

### What is ZCarry

ZCarry adds **carry capacity progression** to Baldur's Gate 3 — not an instant cheat, but a gradual upgrade as you play:

1. **Level bonus** — an automatic passive bonus that scales with your character's level.
2. **T1–T5 backpacks** — an upgrade chain made from vanilla materials found across the acts: right-click Use on an empty pack.
3. **Infernal T3-I→T5-I branch** — stronger packs that cost rare and morally expensive materials (Karlach's upgrades, Mithral Ore, Auntie Ethel's Hair).
4. **Drops (essences)** — consumable items that permanently grant flat +kg to a character. One-time rewards from bosses and rare repeatable drops from regular enemies.

The mod does not overwrite vanilla files or change core rules: it adds its own items, passives, a pack upgrade action and a small server-side script.

### How carry capacity is calculated

```
Carry capacity = (40 + 10 × STR) × level bonus × best pack bonus + flat kg from drops
```

- **STR** — the character's final Strength (including all bonuses).
- **Level bonus (L)** — from ×1.10 to ×1.40, applied automatically.
- **Pack bonus (P)** — the multiplier of the strongest pack in the character's inventory (`×1.15 … ×3.15`). Other packs in the inventory add nothing.
- **Drops total (F)** — the sum of all drops absorbed by the character (`+1 … +25 kg` each; drops stack with each other and with themselves infinitely). Flat kg are added after all multipliers, so level and pack percentages do not multiply them.

**Examples (STR 16, base 200 kg):**

| Situation | Calculation | Result |
|---|---|---|
| Vanilla, STR 16 | 40 + 10×16 | **200 kg** |
| Level 6, Bonebound Haversack (T3) | 200 × 1.20 × 1.45 | **348 kg** |
| Level 12, Titan's Haversack (T5) | 200 × 1.40 × 1.90 | **532 kg** |
| Level 12, Witch's Braid (T5-I) | 200 × 1.40 × 3.15 | **882 kg** |
| Level 12, Witch's Braid (T5-I), STR 20 | (40 + 200) × 1.40 × 3.15 | **1058.4 kg** |
| Level 12, T5-I + all 4 boss drops (+55 kg) | 882 + 55 | **937 kg** |

### Level bonus

Applied automatically to every party member; nothing to equip.

| Level | Passive | Multiplier |
|---|---|---|
| 1–2 | — | no bonus |
| 3–5 | Carry Capacity I | ×1.10 (+10%) |
| 6–8 | Carry Capacity II | ×1.20 (+20%) |
| 9–11 | Carry Capacity III | ×1.30 (+30%) |
| 12+ | Carry Capacity IV | ×1.40 (+40%) |

### Backpacks: the regular T1 → T5 chain

Upgrading is done with **Use** on the pack itself: place the **empty** source pack and the required materials in the inventory of one character, then **right-click the pack → Use**. The source pack and the materials are consumed, the next-tier pack appears in their place, and a notification "Upgraded: …" is shown. If ingredients are missing, the pack is not empty, or there are several identical packs, nothing is consumed and the mod tells you why.

| Tier | Name | Bonus | Upgrade |
|---|---|---|---|
| T1 | Patched Haversack | ×1.15 (+15%) | Empty Backpack + Rope + Spider Gland |
| T2 | Crystalbound Haversack | ×1.28 (+28%) | Empty Patched Haversack + Wood Bark + Purple Fluorite Shard |
| T3 | Bonebound Haversack | ×1.45 (+45%) | Empty Crystalbound Haversack + Shadowroot Sac + Divine Bone Shard |
| T4 | Scaled Haversack | ×1.65 (+65%) | Empty Bonebound Haversack + Behir Scales + Wyvern Stinger |
| T5 | Titan's Haversack | ×1.90 (+90%) | Empty Scaled Haversack + Xorn Scales + Cloud Giant Finger |

Good to know:

- **Any** vanilla Rope works for T1 (both item variants present in the game's data are covered).
- All ingredients are existing Baldur's Gate 3 items; the mod adds no new ingredients and does not change their availability.
- **Empty pack.** Upgrading only works on an empty pack: if you are storing items in it, take them out before choosing Use.
- **ZFrame workbench (F7).** If the **ZFrame** mod is installed, the same upgrades are available as recipes in its workbench (hotkey F7): place the empty source pack and the materials into the 3×3 grid and press **Craft** (order does not matter). A filled pack is never consumed by the workbench. Without ZFrame everything still works through Use.
- **Only one pack of each kind.** If you carry two identical packs of the same tier, the mod refuses to upgrade so it does not remove the wrong one; keep just one.
- **Only one pack gives its bonus.** If a character carries several packs, only the strongest applies (e.g. with T1 and T5 in the inventory you get the T5 ×1.90 bonus; remove T5 and T1 ×1.15 takes over). Pack bonuses neither multiply nor add up.
- **Only the carrier.** The bonus goes to the character whose inventory holds the pack. Move the pack to someone else and the bonus moves with it. It gives nothing while in the camp chest.
- Every party member gets their own level bonus and their own best pack.

### Infernal T3-I → T5-I branch

An alternative to the regular chain: it starts from the Bonebound Haversack (T3) and yields much stronger packs. It is a choice — you either go the regular T4/T5 route or the infernal T3-I/T4-I/T5-I route; you cannot get both from one pack, and the base pack is consumed on upgrade. If the Bonebound Haversack has ingredients for both routes, the regular T4 wins. Infernal upgrades work the same way: **right-click → Use** on the empty source pack while carrying the materials on the same character.

| Tier | Name | Bonus | Upgrade |
|---|---|---|---|
| T3-I | Harness of the Scorched | ×2.55 (+155%) | Bonebound Haversack + Infernal Iron + Mithral Ore |
| T4-I | Enriched Iron Spine | ×2.85 (+185%) | Harness of the Scorched + Enriched Infernal Iron + Soul Coin |
| T5-I | Witch's Braid | ×3.15 (+215%) | Enriched Iron Spine + Auntie Ethel's Hair (any of 6 variants) + Divine Bone Shard |

> **The price of the infernal branch — think twice:**
> - **Infernal Iron** is one of Karlach's personal upgrades.
> - **Mithral Ore** is limited to two per playthrough and is needed at the Adamantine Forge.
> - **Enriched Infernal Iron** is another one of Karlach's upgrades.
> - **Soul Coin** is Karlach's fuel.
> - **Auntie Ethel's Hair** is a unique reward from Auntie Ethel that grants a permanent **+1 to an ability score** of your choice; it can never be obtained again. Any of the six variants (Strength, Constitution, Dexterity, Intelligence, Wisdom, Charisma) works for the T5-I upgrade — whichever one you are willing to spend.

If you would rather keep those items, just upgrade the regular T4 and T5: they need none of them.

### Drops (essences)

Drops are consumable items (0.1 kg). Use a drop from a character's inventory and it disappears, permanently granting that character the listed +kg of carry capacity. Drops stack with each other and with themselves without limit; each character's drops are tracked separately. The flat kg are added to the total after level and pack multipliers.

| Drop | +kg | Source |
|---|---|---|
| Murky Drop | +1 kg | Regular (non-boss) enemies of level 4 and above — 10% chance |
| Dense Drop | +2 kg | Regular (non-boss) enemies of level 8 and above — 5% chance |
| Matriarch's Venom Drop | +5 kg | Phase Spider Matriarch (one-time per playthrough) |
| Drop of Mithral Blood | +10 kg | Grym, guardian of the Adamantine Forge (one-time per playthrough) |
| Drop of Myrkulite Blight | +15 kg | Ketheric Thorm in his final form (one-time per playthrough) |
| Drop of Infernal Flame | +25 kg | Raphael, master of the House of Hope (one-time per playthrough) |

How drops work:

- **Boss drops** appear in the boss's corpse loot once per save when the matching boss is defeated; killing it again or reloading will not create a second drop.
- **Murky and Dense drops** can drop from any enemy that is not a boss and not part of your party; the chance depends only on the enemy's level. The Dense roll comes first (level ≥ 8, 5%), then Murky (level ≥ 4, 10% of the remaining chance). At most **one drop per kill**.
- A drop goes into the **victim's corpse loot** (the loot window when you search the body). If it cannot be placed there, it drops on the ground next to the body; as a last resort it goes into the host's inventory (in singleplayer — your character).
- Honour mode works the same way.

### Requirements

- **Baldur's Gate 3** (tested on Patch 8 HotFix 11, game version 4.1.1.7854485).
- **Norbyte's Baldur's Gate 3 Script Extender** (BG3SE) API v30 or newer — **required**: without it the mod's server-side Lua logic (bonuses, packs, drops) will not run. Install BG3SE (in BG3 Mod Manager: *Tools → Download & Install Script Extender*) and launch the game once.
- **ZFrame** (optional) — a mod framework with a workbench (F7). If it is installed (build `2026-12-22.3-iconfix` or newer), the same pack upgrades are available as workbench recipes. Without ZFrame the mod works fully through Use.
- No other dependencies.

### Installation

**Via BG3 Mod Manager (recommended):**

1. Install Script Extender (see above).
2. In BG3MM: *File → Import Mod* → pick `ZCarry.pak` (or copy it into the `Mods` folder manually).
3. Drag **ZCarry** into the active mods list on the right, then save/apply the load order (*Save Load Order* / *Export Order*). Load order relative to other mods does not matter.
4. Launch the game.

**Manual:**

1. Copy `ZCarry.pak` into `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\` (usually `C:\Users\<name>\AppData\Local\Larian Studios\Baldur's Gate 3\Mods\`).
2. Enable the mod in BG3 Mod Manager (step 3 above) or add it to `modsettings.lsx`.

### Compatibility

- The mod does not overwrite vanilla files and does not edit existing items, spells or classes — compatible with most mods.
- **Do not use together with other carry capacity mods** (mods that change base carry capacity, `CarryCapacityMultiplier`, or add their own weight bonuses): the effects may not stack or may interfere. ZCarry does not combine its multipliers with other multiplier passives.
- Multiplayer: the mod and Script Extender are required on **every** player's side. Boss drops and repeatable drops go to the host, while pack and level bonuses are calculated for each character individually.

### Uninstall and saves

- The mod can be disabled and removed at any time; saves remain loadable.
- After removal, all mod-created items (packs, drops) and bonuses disappear; vanilla items spent on upgrades are not refunded.
- Drop counters and boss drop flags are stored in the save separately (keyed by the mod UUID): re-enabling the mod on the same save keeps your drop progress.
- Back up your saves before uninstalling, just in case.

### Technical details

| Parameter | Value |
|---|---|
| Author | Zarj |
| Mod UUID | `14f1ac3a-72b7-4874-8030-b86f55b2f11f` |
| Version64 | `216172782113783812` |
| Type / target | Add-on / Story |
| Script Extender API | RequiredVersion 30 |
| Version | 1.0.0 (build `2026-12-21.6-zfcraft`) |
| Languages | English, Russian |
| File | `ZCarry.pak` (9,646,000 bytes, md5 `2C45465D2BFFCBB580C9177707279EE6`) |
| Files on disk | with ZFrame installed the mod writes `Script Extender\CraftRecipes\ZCarry.json` — the workbench recipe list (without ZFrame the file just sits there unread) |

Credits: **Norbyte** for the Script Extender and its API; **Larian Studios** for Baldur's Gate 3.

### Changelog (1.0.0)

First public release (build `2026-12-21.6-zfcraft`).

- **Level bonus:** ×1.10 / ×1.20 / ×1.30 / ×1.40 at levels 3 / 6 / 9 / 12+ — automatic for every party member.
- **T1 → T5 backpacks:** ×1.15 … ×1.90, upgraded with right-click → Use on an empty pack.
- **Infernal T3-I → T5-I branch:** ×2.55 … ×3.15 for rare materials (Infernal Iron, Mithral Ore, Auntie Ethel's Hair).
- **Essence drops:** Murky (+1 kg, 10%, level ≥ 4) and Dense (+2 kg, 5%, level ≥ 8) from regular enemies; four boss drops (+5 / +10 / +15 / +25 kg) once per playthrough. Drops go into corpse loot, at most one drop per kill.
- **ZFrame workbench (F7):** 8 recipes for the same upgrades in a 3×3 grid (if ZFrame is installed); a filled pack is never consumed.
- Works in Honour mode; compatible with existing saves, drop progress is stored in the save.
