# ZCarry

**Прогрессия грузоподъёмности для Baldur's Gate 3** — не мгновенный чит, а постепенное усиление по мере прохождения: бонус за уровень, улучшаемые рюкзаки T1–T5 и инфернальная ветка T3-I → T5-I, плюс капли-эссенции с врагов и боссов на постоянные +кг.

[![Release](https://img.shields.io/github/v/release/LutsyferII/ZCarry?label=release&color=informational)](https://github.com/LutsyferII/ZCarry/releases)
[![Code: MIT](https://img.shields.io/badge/code-MIT-green.svg)](LICENSE)
[![Assets: CC BY-NC 4.0](https://img.shields.io/badge/assets-CC%20BY--NC%204.0-lightgrey.svg)](LICENSE-ASSETS)
[![BG3SE: v30+](https://img.shields.io/badge/BG3SE-v30%2B-orange.svg)](https://github.com/Norbyte/bg3se)

> English description: [docs/description.md → English](docs/description.md#english-en)

## Возможности

- **Бонус за уровень** — автоматически для каждого члена партии: ×1,10 (ур. 3–5), ×1,20 (6–8), ×1,30 (9–11), ×1,40 (12+).
- **Рюкзаки T1 → T5** — улучшение через ПКМ → «Использовать» на пустом рюкзаке: ×1,15 … ×1,90.
- **Инфернальная ветка T3-I → T5-I** — ×2,55 … ×3,15 за редкие материалы (адское железо, мифрильная руда, волосы тётушки Этель).
- **Капли-эссенции** — Мутная (+1 кг, 10%, ур. ≥ 4) и Плотная (+2 кг, 5%, ур. ≥ 8) с обычных врагов; четыре боссовые капли (+5 / +10 / +15 / +25 кг) разово за прохождение. Дроп падает в лут трупа, не больше одной капли за убийство.
- **Верстак ZFrame (F7, опционально)** — те же 8 улучшений как рецепты в сетке 3×3; непустой рюкзак не расходуется.

```
Грузоподъёмность = (40 + 10 × STR) × бонус уровня × лучший рюкзак + сумма капель
```

Из нескольких рюкзаков работает только самый сильный и только у того, кто его несёт. Плоские +кг от капель прибавляются после всех множителей.

## Рюкзаки

| Тир | Название | Бонус | Улучшение |
|---|---|---|---|
| T1 | Латаная котомка | ×1,15 | Пустой Рюкзак + Веревка (любая) + Паутинная железа |
| T2 | Кристальная котомка | ×1,28 | Пустая Латаная котомка + Древесная кора + Осколок фиолетового флюорита |
| T3 | Костяная котомка | ×1,45 | Пустая Кристальная котомка + Мешочек тенекорня + Осколок божественной кости |
| T4 | Чешуйчатый вьюк | ×1,65 | Пустая Костяная котомка + Чешуя бехира + Жало виверны |
| T5 | Вьюк титана | ×1,90 | Пустой Чешуйчатый вьюк + Чешуя зорна + Палец облачного великана |
| T3-I | Сбруя Обугленного | ×2,55 | Костяная котомка + Адское железо + Мифрильная руда |
| T4-I | Хребет из обогащённого железа | ×2,85 | Сбруя Обугленного + Обогащенное адское железо + Монета души |
| T5-I | Прядь ведьмы | ×3,15 | Хребет из обогащённого железа + Волосы тетушки Этель (любые из 6) + Осколок божественной кости |

T3-I / T4-I / T5-I — альтернативная ветка от Костяной котомки (T3); базовый рюкзак при улучшении расходуется, получить оба варианта из одного нельзя.

## Капли

| Капля | +кг | Откуда |
|---|---|---|
| Мутная капля | +1 кг | Обычные враги ур. ≥ 4 — 10% |
| Плотная капля | +2 кг | Обычные враги ур. ≥ 8 — 5% |
| Капля яда матриарха | +5 кг | Фазовый паук-матриарх (разово) |
| Капля мифрильной крови | +10 кг | Грим (разово) |
| Капля миркулитовой скверны | +15 кг | Кетерик Торм, последний облик (разово) |
| Капля адского пламени | +25 кг | Рафаил (разово) |

## Требования

- **Baldur's Gate 3** (проверено на Patch 8 HotFix 11, версия 4.1.1.7854485).
- **Norbyte's BG3 Script Extender** (API v30+) — обязателен.
- **ZFrame** — необязателен: нужен только для крафта на верстаке (F7). Без него всё работает через «Использовать».

## Установка

1. Установите [Script Extender](https://github.com/Norbyte/bg3se) (в BG3 Mod Manager: *Tools → Download & Install Script Extender*).
2. Скачайте `ZCarry.pak` со страницы [Releases](https://github.com/LutsyferII/ZCarry/releases) и импортируйте в BG3 Mod Manager (*File → Import Mod*), либо скопируйте в `%LOCALAPPDATA%\Larian Studios\Baldur's Gate 3\Mods\`.
3. Активируйте мод и сохраните порядок загрузки.
4. Запустите игру.

## Верстак ZFrame (опционально)

Если установлен [ZFrame](https://github.com/LutsyferII/ZFrame), ZCarry при старте пишет пак рецептов в `Script Extender\CraftRecipes\ZCarry.json`, а ZFrame подхватывает его и добавляет 8 бесформенных рецептов `zc_upg_*` на верстак (F7): пустой рюкзак-источник + материалы в сетке 3×3 → **Craft**. OnUse-улучшения при этом работают как обычно.

## Совместимость и ограничения

- Не перезаписывает ванильные файлы; совместим с большинством модов.
- Не используйте вместе с другими модами на грузоподъёмность.
- Нужен **пустой** рюкзак; два одинаковых рюкзака одного тира блокируют улучшение; бонус даёт только один (сильнейший) рюкзак в инвентаре носителя.
- Мультиплеер: мод и Script Extender нужны у всех игроков.
- В палитре верстака ZFrame показывается только первый вариант `any` (например, один из видов верёвки/волос); остальные альтернативы матчатся сервером при ручной раскладке.

## Сборка из исходников

Нужны Python 3.10+ и .NET 8 SDK.

```powershell
dotnet build tools/PakTool/PakTool.csproj -c Release
python tools/validate.py
python tools/build.py --no-gen            # -> dist/ZCarry.pak
python tools/build.py --no-gen --install  # + копия в папку Mods игры
```

- `python tools/build.py` без `--no-gen` сначала перегенерирует контент (`tools/gen_content.py`).
- `Generated/` (GR2-модели и DDS-текстуры) закоммичен намеренно: его пересборка требует Blender и проприетарного `granny2.dll`, который не входит в репозиторий (см. [THIRD_PARTY.md](THIRD_PARTY.md)).
- Собранные паки не байт-репродуцируемы (внутри временные метки), но функционально идентичны.

## Структура репозитория

```
Mods/ZCarry/          meta.lsx, ScriptExtender (Lua + Config.json), GUI (иконки)
Public/ZCarry/        Stats, RootTemplates, Content, Assets (игровые данные мода)
Generated/            собранные модели/текстуры, попадающие в pak
assets/               исходники арта: .dae/.glb, PNG (orig, prozrac, 64, tiles64)
tools/                генераторы контента, валидатор, сборка pak (Python + C#)
docs/                 описание для сайтов, планы тестов, промпт обложки
DESIGN.md             журнал разработки и решений
BG3_MECHANICS.md      заметки по механике BG3 и проверкам в игре
```

## Документация

- [docs/description.md](docs/description.md) — публичное описание RU/EN (карточка, полное описание, changelog)
- [docs/cover_prompt.md](docs/cover_prompt.md) — промпты для обложки
- [docs/craft_test.md](docs/craft_test.md) — чек-лист OnUse-улучшений
- [docs/workbench_craft_test.md](docs/workbench_craft_test.md) — чек-лист верстака ZFrame
- [DESIGN.md](DESIGN.md) — архитектура и история сборок

## Лицензия

- **Код** (`tools/`, Lua-скрипты, конфиги) — [MIT](LICENSE).
- **Арт-ассеты** (`assets/`, иконки, модели, текстуры, `Generated/`) — [CC BY-NC 4.0](LICENSE-ASSETS).

## Благодарности

- **Norbyte** — [BG3 Script Extender](https://github.com/Norbyte/bg3se) и [LSLib](https://github.com/Norbyte/lslib).
- **Larian Studios** — Baldur's Gate 3.

---

## English (short)

**ZCarry** adds carry capacity progression to Baldur's Gate 3: a level bonus (up to +40% at level 12+), T1–T5 backpack upgrades (×1.15 … ×1.90), an infernal T3-I → T5-I branch (×2.55 … ×3.15) and essence drops from enemies and bosses (+1 … +25 kg, permanent).

```
Carry capacity = (40 + 10 × STR) × level bonus × best pack + flat kg from drops
```

- **Requirements:** Baldur's Gate 3 (Patch 8), [Norbyte's BG3 Script Extender](https://github.com/Norbyte/bg3se) v30+. [ZFrame](https://github.com/LutsyferII/ZFrame) is optional (adds the same upgrades as workbench recipes on F7).
- **Install:** drop `ZCarry.pak` from [Releases](https://github.com/LutsyferII/ZCarry/releases) into your `Mods` folder (or import in BG3 Mod Manager) and enable it.
- **Upgrade:** right-click an **empty** source pack → Use, with the materials in the same character's inventory. A filled pack is never consumed.
- **Full text:** [docs/description.md → English](docs/description.md#english-en).
- **License:** code MIT, art assets CC BY-NC 4.0.
