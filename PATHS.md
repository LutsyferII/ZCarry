# ZCarry — рабочие пути и окружение

> Читать в начале каждой сессии. Обновлено: 2026-12-17.
> Дизайн, рецепты, тиры и состояние проекта: `DESIGN.md`.

```
PROJECT        = D:\WORK\vibe\mods\bg3\ZCarry
GAME_DIR       = H:\Pirat\Baldurs.Gate.3.GOG.Rip-InsaneRamZes\Baldurs Gate 3
GAME_BIN       = H:\Pirat\Baldurs.Gate.3.GOG.Rip-InsaneRamZes\Baldurs Gate 3\bin
GAME_DATA      = H:\Pirat\Baldurs.Gate.3.GOG.Rip-InsaneRamZes\Baldurs Gate 3\Data
BG3SE_DLL      = H:\Pirat\Baldurs.Gate.3.GOG.Rip-InsaneRamZes\Baldurs Gate 3\bin\DWrite.dll
BG3SE_SETTINGS = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Script Extender\
BG3SE_LOGS     = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Script Extender\  (и GAME_BIN\ScriptExtenderLog.txt, если появится)
MODS_DIR       = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Mods
PROFILE_DIR    = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\PlayerProfiles\Public
MODSETTINGS    = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\PlayerProfiles\Public\modsettings.lsx
SAVES_DIR      = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\PlayerProfiles\Public\Savegames\Story
PAK_TOOL_DIR   = C:\Users\Zarj\AppData\Local\Larian Studios\Baldur's Gate 3\Mods\1\mod_packer   (LSLib DLLs, bg3-mod-packer-app)
VANILLA_REFS   = H:\Temp\opencode\bg3x   (allstats\, vanilla\, Icons_*.lsx, ExtIdeHelpers.lua, API.md)
TEMP           = H:\Temp\opencode\bg3x
```

## Заметки по окружению
- **Script Extender = `bin\DWrite.dll`** (Norbyte's BG3SE). Отдельного `ScriptExtender.dll` нет и не нужно.
  Версия DWrite.dll: 6 429 184 байт, file version 5.0.0.0, dated 2026-10-12.
- Игра: GOG-репак, `bg3.exe` (Vulkan) / `bg3_dx11.exe`, оба в `GAME_BIN`.
- LSLib DLLs лежат в `PAK_TOOL_DIR`; наш `tools\PakTool` ссылается на них.
- `tools\build_atlas.py` — сборка `Icons_ZCarry.dds` (BC3, 512², мипы) + `Icons_ZCarry.lsx`.
- Иконки: `assets\img\orig` (1024 RGBA), `assets\img\prozrac` (обрезанные), `assets\img\64` (готовые 64px).
- Установленные моды в `MODS_DIR` (SecretScrolls, Cavalier5e, Goon's Library, REL_SE и др.) — образцы форматов.
- В `MODS_DIR` также `Mods\1\` (Rel Generator Tool, mod_packer) — не трогать.

## Что нужно от пользователя (если появится)
- Иконки эссенций E1–E4 → положить в `assets\img\prozrac` как `E1.png..E4.png` и перегнать `build_atlas.py` (пока используются fallback-алиасы E1→T1..E4→T4).
- Иконки инфернальной ветки T3-I/T4-I/T5-I уже получены (`assets\img\prozrac\T3-I.png`, `T4-I.png`, `T5-I.png`).
- Тестовый сейв для проверки в игре (сейчас `SAVES_DIR` пуст).
- Мод установлен: `MODS_DIR\ZCarry.pak`, включён в `modsettings.lsx` (бэкап `modsettings.lsx.bak_ZCarry_*`).
