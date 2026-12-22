# Third-party components

## Bundled with the repository

These libraries live under `tools/PakTool/lib/` and `tools/Gr2Tool/lib/` and are
used by the build tools only (they are not part of `ZCarry.pak`):

| Component | License | Author / source |
|---|---|---|
| LSLib, LSLibNative | MIT | Norbyte — https://github.com/Norbyte/lslib |
| LZ4 | MIT | Milosz Krajewski — https://github.com/MiloszKrajewski/K4os.Compression.LZ4 |
| ZstdSharp | MIT | https://github.com/oleg-st/ZstdSharp |
| zlib.net | MIT | https://github.com/forreason/System.IO.Compression.Zlib |
| Newtonsoft.Json | MIT | James Newton-King — https://www.newtonsoft.com/json |
| System.IO.Hashing | MIT | .NET Foundation |
| SharpGLTF (Core/Runtime/Toolkit) | MIT | https://github.com/vpenades/SharpGLTF |
| OpenTK.Mathematics | MIT | https://github.com/opentk/opentk |

## Not included

- **granny2.dll** — proprietary runtime of the Granny 3D SDK (Rad Game Tools).
  It is required only for re-importing models (`python tools/build.py --models`)
  and is not redistributed here. Put your own copy (e.g. from the Granny SDK or
  a game installation) into `tools/Gr2Tool/lib/granny2.dll`.
- **Baldur's Gate 3 game files and vanilla assets** — (c) Larian Studios.
  The mod references vanilla item stats/templates at runtime; no vanilla game
  content is redistributed in this repository.
