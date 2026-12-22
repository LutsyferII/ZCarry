#!/usr/bin/env python
"""Build BG3 icon atlas (DDS BC3 + IconUV lsx) from transparent 1024px PNGs.

Usage: python tools/build_atlas.py [tile_size]
Reads:  assets/img/prozrac/*.png
Writes: Public/ZCarry/Assets/Textures/Icons/Icons_ZCarry[_<tile>].dds
        Public/ZCarry/GUI/Icons_ZCarry[_<tile>].lsx
        assets/img/tiles<tile>/*.png  (preview, 1:1 game tiles)
"""
import os, sys, struct, math
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'assets', 'img', 'prozrac')
def _argint(i, default):
    try:
        return int(sys.argv[i])
    except (IndexError, ValueError):
        return default


TILE = _argint(1, 64)       # tolerant so the module can be imported (tools/build_models.py)
ATLAS = _argint(2, 512)
FILL = 0.90          # object max dimension as fraction of tile
ATLAS_UUID = '7a1c9e42-3b6d-4e21-9f0a-5cd2b8e4a1f3'   # fixed per atlas
MOD = 'ZCarry'
ATLAS_NAME = 'Icons_ZCarry' if TILE == 64 else f'Icons_ZCarry_{TILE}'

# ----------------------------------------------------------------------------
# tile preparation
# ----------------------------------------------------------------------------
def load_tile(path, tile):
    im = Image.open(path).convert('RGBA')
    a = np.array(im).astype(np.float32)
    al = a[:, :, 3]
    al[al <= 8] = 0                      # remove faint matting veil
    ys, xs = np.where(al >= 16)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    # premultiply
    rgb = a[:, :, :3] * (al[:, :, None] / 255.0)
    crop = np.dstack([rgb, al])[y0:y1, x0:x1]
    ch, cw = crop.shape[:2]
    s = (tile * FILL) / max(ch, cw)
    tw, th = max(1, round(cw * s)), max(1, round(ch * s))
    chans = []
    for c in range(4):
        ch_im = Image.fromarray(np.clip(crop[:, :, c], 0, 255).astype(np.uint8), 'L')
        chans.append(np.array(ch_im.resize((tw, th), Image.LANCZOS)).astype(np.float32))
    out = np.zeros((tile, tile, 4), np.float32)
    oy, ox = (tile - th) // 2, (tile - tw) // 2
    out[oy:oy + th, ox:ox + tw] = np.dstack(chans)
    # unpremultiply
    al2 = out[:, :, 3]
    rgb2 = np.where(al2[:, :, None] > 0, out[:, :, :3] * 255.0 / np.maximum(al2[:, :, None], 1), 0)
    al2 = np.where(al2 < 2, 0, al2)
    res = np.dstack([np.clip(rgb2, 0, 255), np.clip(al2, 0, 255)]).astype(np.uint8)
    return Image.fromarray(res, 'RGBA')


# ----------------------------------------------------------------------------
# BC3 (DXT5) encoder
# ----------------------------------------------------------------------------
def rgb565(r, g, b):
    return ((int(r) >> 3) << 11) | ((int(g) >> 2) << 5) | (int(b) >> 3)


def rgb565_expand(c):
    r = (c >> 11) & 31
    g = (c >> 5) & 63
    b = c & 31
    return np.array([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], np.float32)


def encode_block(block):
    """block: (4,4,4) float rgba 0..255 -> 16 bytes BC3"""
    a = block[:, :, 3].reshape(-1)
    rgb = block[:, :, :3]
    # ---- alpha ----
    amax, amin = float(a.max()), float(a.min())
    if amax - amin < 1e-3:
        a0 = a1 = int(round(amax))
        alpha_idx = np.zeros(16, np.uint8)
        body = bytes([a0, a1, 0, 0, 0, 0, 0, 0])
    else:
        a0, a1 = int(round(amax)), int(round(amin))
        vals = np.array([a0, a1] + [((7 - i) * a0 + (i - 1) * a1) / 7.0 for i in range(2, 8)], np.float32)
        idx = np.abs(a[:, None] - vals[None, :]).argmin(axis=1).astype(np.uint64)
        bits = np.uint64(0)
        for i in range(16):
            bits |= np.uint64(int(idx[i])) << np.uint64(3 * i)
        body = bytes([a0, a1]) + int(bits).to_bytes(6, 'little')
    # ---- color ----
    c = rgb.reshape(-1, 3)
    if c.max() - c.min() < 1e-3:
        v = rgb565(*c[0])
        return body + struct.pack('<HHI', v, v, 0)
    lo = c.min(axis=0)
    hi = c.max(axis=0)
    c0 = rgb565(*hi)
    c1 = rgb565(*lo)
    if c0 < c1:
        c0, c1 = c1, c0
    if c0 == c1:
        return body + struct.pack('<HHI', c0, c1, 0)
    p0 = rgb565_expand(c0)
    p1 = rgb565_expand(c1)
    pal = np.array([p0, p1, (2 * p0 + p1) / 3.0, (p0 + 2 * p1) / 3.0], np.float32)
    idx = np.abs(c[:, None, :] - pal[None, :, :]).sum(axis=2).argmin(axis=1).astype(np.uint32)
    bits = 0
    for i in range(16):
        bits |= int(idx[i]) << (2 * i)
    return body + struct.pack('<HHI', c0, c1, bits)


def encode_surface(arr):
    """arr: (h,w,4) uint8 -> BC3 bytes"""
    h, w = arr.shape[:2]
    bw, bh = (w + 3) // 4, (h + 3) // 4
    pad = np.zeros((bh * 4, bw * 4, 4), np.float32)
    pad[:h, :w] = arr.astype(np.float32)
    out = bytearray()
    for by in range(bh):
        for bx in range(bw):
            blk = pad[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]
            out += encode_block(blk)
    return bytes(out)


def write_dds_bc3(img, path):
    w, h = img.size
    mips = []
    cur = img
    while True:
        mips.append(np.array(cur))
        if cur.size[0] == 1 and cur.size[1] == 1:
            break
        cur = cur.resize((max(1, cur.size[0] // 2), max(1, cur.size[1] // 2)), Image.LANCZOS)
    data = b''.join(encode_surface(m) for m in mips)
    top = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16
    hdr = bytearray()
    hdr += b'DDS '
    hdr += struct.pack('<I', 124)
    hdr += struct.pack('<I', 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000)
    hdr += struct.pack('<II', h, w)
    hdr += struct.pack('<I', top)
    hdr += struct.pack('<I', 1)          # depth (vanilla uses 1 for 2D icon atlases)
    hdr += struct.pack('<I', len(mips))
    hdr += b'\0' * 44
    hdr += struct.pack('<I', 32)
    hdr += struct.pack('<I', 0x4)
    hdr += b'DXT5'
    hdr += struct.pack('<IIIII', 0, 0, 0, 0, 0)
    hdr += struct.pack('<I', 0x1000 | 0x400000 | 0x8)
    hdr += struct.pack('<IIII', 0, 0, 0, 0)
    assert len(hdr) == 128, len(hdr)
    with open(path, 'wb') as f:
        f.write(hdr)
        f.write(data)
    print(f'  dds {w}x{h} mips={len(mips)} -> {path} ({os.path.getsize(path)} bytes)')


# ----------------------------------------------------------------------------
# tooltip header icons: 380x380 single-mip BC3 with DX10 header (like vanilla
# Public/Game/GUI/Assets/Tooltips/ItemIcons/*.DDS) + Mods/<Mod>/GUI/metadata.lsf
# ----------------------------------------------------------------------------
TOOLTIP_SIZE = 380
TOOLTIP_DXGI_BC3_UNORM = 77   # vanilla uses BC7 (98); BC3 is what our encoder emits


def write_tooltip_dds(img, path):
    arr = np.array(img.convert('RGBA'))
    assert arr.shape[0] == TOOLTIP_SIZE and arr.shape[1] == TOOLTIP_SIZE, arr.shape
    data = encode_surface(arr)
    top = ((TOOLTIP_SIZE + 3) // 4) ** 2 * 16
    assert len(data) == top, (len(data), top)
    hdr = bytearray()
    hdr += b'DDS '
    hdr += struct.pack('<I', 124)
    hdr += struct.pack('<I', 659463)              # CAPS|HEIGHT|WIDTH|PIXELFORMAT|MIPMAPCOUNT|LINEARSIZE
    hdr += struct.pack('<II', TOOLTIP_SIZE, TOOLTIP_SIZE)
    hdr += struct.pack('<I', top)                  # pitchOrLinearSize
    hdr += struct.pack('<I', 1)                    # depth
    hdr += struct.pack('<I', 1)                    # mipMapCount
    hdr += b'\0' * 44                              # reserved1
    hdr += struct.pack('<I', 32)                   # ddspf.dwSize
    hdr += struct.pack('<I', 0x4)                  # DDPF_FOURCC
    hdr += b'DX10'
    hdr += b'\0' * 20                              # rgbBitCount + masks
    hdr += struct.pack('<4I', 0x1000, 0, 0, 0)     # caps, caps2, caps3, caps4
    hdr += struct.pack('<I', 0)                    # reserved2
    hdr += struct.pack('<5I', TOOLTIP_DXGI_BC3_UNORM, 3, 0, 1, 0)  # DX10: fmt, dim=TEXTURE2D, misc, array=1, misc2
    assert len(hdr) == 148, len(hdr)
    with open(path, 'wb') as f:
        f.write(hdr)
        f.write(data)


def write_metadata_lsx(keys, path):
    L = ['<?xml version="1.0" encoding="utf-8"?>',
         '<save>',
         '\t<version major="4" minor="7" revision="1" build="3" lslib_meta="v1,bswap_guids,lsf_keys_adjacency" />',
         '\t<region id="config">',
         '\t\t<node id="config">',
         '\t\t\t<children>',
         '\t\t\t\t<node id="entries">',
         '\t\t\t\t\t<children>']
    for key in keys:
        L += ['\t\t\t\t\t\t<node id="Object">',
              '\t\t\t\t\t\t\t<attribute id="MapKey" type="FixedString" value="Assets/Tooltips/ItemIcons/%s.png" />' % key,
              '\t\t\t\t\t\t\t<children>',
              '\t\t\t\t\t\t\t\t<node id="entries">',
              '\t\t\t\t\t\t\t\t\t<attribute id="h" type="int16" value="%d" />' % TOOLTIP_SIZE,
              '\t\t\t\t\t\t\t\t\t<attribute id="mipcount" type="int8" value="1" />',
              '\t\t\t\t\t\t\t\t\t<attribute id="w" type="int16" value="%d" />' % TOOLTIP_SIZE,
              '\t\t\t\t\t\t\t\t</node>',
              '\t\t\t\t\t\t\t</children>',
              '\t\t\t\t\t\t</node>']
    L += ['\t\t\t\t\t</children>', '\t\t\t\t</node>', '\t\t\t</children>',
          '\t\t</node>', '\t</region>', '</save>']
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L) + '\n')
    print(f'  metadata lsx {len(keys)} entries -> {path}')


# ----------------------------------------------------------------------------
# atlas lsx
# ----------------------------------------------------------------------------
def write_lsx(entries, path):
    eps = 0.5 / ATLAS
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<save>',
             '    <version major="4" minor="0" revision="9" build="320"/>',
             '    <region id="TextureAtlasInfo">',
             '        <node id="root">',
             '            <children>',
             '                <node id="TextureAtlasIconSize">',
             f'                    <attribute id="Height" type="int32" value="{TILE}"/>',
             f'                    <attribute id="Width" type="int32" value="{TILE}"/>',
             '                </node>',
             '                <node id="TextureAtlasPath">',
             f'                    <attribute id="Path" type="string" value="Assets/Textures/Icons/{ATLAS_NAME}.dds"/>',
             f'                    <attribute id="UUID" type="FixedString" value="{ATLAS_UUID}"/>',
             '                </node>',
             '                <node id="TextureAtlasTextureSize">',
             f'                    <attribute id="Height" type="int32" value="{ATLAS}"/>',
             f'                    <attribute id="Width" type="int32" value="{ATLAS}"/>',
             '                </node>',
             '            </children>',
             '        </node>',
             '    </region>',
             '    <region id="IconUVList">',
             '        <node id="root">',
             '            <children>']
    for key, x, y in entries:
        u1 = x * TILE / ATLAS + eps
        u2 = (x + 1) * TILE / ATLAS - eps
        v1 = y * TILE / ATLAS + eps
        v2 = (y + 1) * TILE / ATLAS - eps
        lines += ['                <node id="IconUV">',
                  f'                    <attribute id="MapKey" type="FixedString" value="{key}"/>',
                  f'                    <attribute id="U1" type="float" value="{u1:.8f}"/>',
                  f'                    <attribute id="U2" type="float" value="{u2:.8f}"/>',
                  f'                    <attribute id="V1" type="float" value="{v1:.8f}"/>',
                  f'                    <attribute id="V2" type="float" value="{v2:.8f}"/>',
                  '                </node>']
    lines += ['            </children>', '        </node>', '    </region>', '</save>']
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'  lsx {len(entries)} icons -> {path}')


def write_texturebank_lsx(path):
    """TextureBank resource: binds the atlas UUID (TextureAtlasPath.UUID) to the
    DDS texture and the atlas template (GUI/Icons_ZCarry.lsx). Without this entry
    the game knows the icon UVs but cannot find the texture -> inventory icons
    render blank (tooltip header icons use separate DDS files and still work).
    build.py converts this lsx -> lsf (only the lsf goes into the pak)."""
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<save>',
             '    <version major="4" minor="0" revision="4" build="602" />',
             '    <region id="TextureBank">',
             '        <node id="TextureBank">',
             '            <children>',
             '                <node id="Resource">',
             f'                    <attribute id="ID" type="FixedString" value="{ATLAS_UUID}" />',
             '                    <attribute id="Localized" type="bool" value="False" />',
             f'                    <attribute id="Name" type="LSString" value="{ATLAS_NAME}" />',
             '                    <attribute id="SRGB" type="bool" value="True" />',
             f'                    <attribute id="SourceFile" type="LSString" value="Public/{MOD}/Assets/Textures/Icons/{ATLAS_NAME}.dds" />',
             '                    <attribute id="Streaming" type="bool" value="True" />',
             f'                    <attribute id="Template" type="FixedString" value="{ATLAS_NAME}" />',
             '                    <attribute id="Type" type="int32" value="0" />',
             '                    <attribute id="_OriginalFileVersion_" type="int64" value="144115188075855873" />',
             '                </node>',
             '            </children>',
             '        </node>',
             '    </region>',
             '</save>']
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print(f'  texturebank lsx -> {path}')


def key_for(stem):
    # T1..T5 -> base packs; I1..I3 -> infernal branch; E1..E4 -> essences
    return 'Item_ZCarry_' + stem


# fallback icons while real art for E1..E4 is missing:
# alias stem -> donor stem whose tile is reused (same UV rectangle, own MapKey).
# Real files: T1..T5.png -> Item_ZCarry_T1..T5, T3-I/T4-I/T5-I.png -> Item_ZCarry_T3-I..T5-I.
ALIASES = {
    'E1': 'T1', 'E2': 'T2', 'E3': 'T3', 'E4': 'T4',
}


def main():
    files = sorted(f for f in os.listdir(SRC) if f.lower().endswith('.png'))
    cols = ATLAS // TILE
    assert cols * cols >= len(files), 'atlas too small'
    atlas = Image.new('RGBA', (ATLAS, ATLAS), (0, 0, 0, 0))
    tiles_dir = os.path.join(ROOT, 'assets', 'img', f'tiles{TILE}')
    os.makedirs(tiles_dir, exist_ok=True)
    entries = []
    pos = {}
    for i, fn in enumerate(files):
        stem = os.path.splitext(fn)[0]
        tile = load_tile(os.path.join(SRC, fn), TILE)
        tile.save(os.path.join(tiles_dir, stem + '.png'))
        x, y = i % cols, i // cols
        atlas.paste(tile, (x * TILE, y * TILE))
        entries.append((key_for(stem), x, y))
        pos[stem] = (x, y)
    for alias, donor in ALIASES.items():
        if alias in pos:
            continue
        if donor not in pos:
            print(f'  WARNING: alias {alias} skipped, donor {donor} missing')
            continue
        x, y = pos[donor]
        entries.append((key_for(alias), x, y))
        print(f'  alias {key_for(alias)} -> tile {donor} ({x},{y})')
    out_dds = os.path.join(ROOT, 'Public', MOD, 'Assets', 'Textures', 'Icons', ATLAS_NAME + '.dds')
    out_lsx = os.path.join(ROOT, 'Public', MOD, 'GUI', ATLAS_NAME + '.lsx')
    os.makedirs(os.path.dirname(out_dds), exist_ok=True)
    os.makedirs(os.path.dirname(out_lsx), exist_ok=True)
    write_dds_bc3(atlas, out_dds)
    write_lsx(entries, out_lsx)
    write_texturebank_lsx(os.path.join(ROOT, 'Public', MOD, 'Content', 'UI', '[PAK]_UI', 'ZCarry_Icons.lsx'))

    # tooltip header icons (Mods/<Mod>/GUI/Assets/Tooltips/ItemIcons/<key>.DDS)
    tip_dir = os.path.join(ROOT, 'Mods', MOD, 'GUI', 'Assets', 'Tooltips', 'ItemIcons')
    os.makedirs(tip_dir, exist_ok=True)
    tip_keys = []
    for key, x, y in entries:
        stem = key[len('Item_ZCarry_'):]
        src_stem = stem
        if stem not in pos:
            src_stem = ALIASES.get(stem)
        if src_stem not in pos:
            print(f'  WARNING: no source image for {key}')
            continue
        tip = load_tile(os.path.join(SRC, src_stem + '.png'), TOOLTIP_SIZE)
        write_tooltip_dds(tip, os.path.join(tip_dir, key + '.DDS'))
        tip_keys.append(key)
    print(f'  tooltip icons: {len(tip_keys)} DDS -> {tip_dir}')
    write_metadata_lsx(tip_keys, os.path.join(ROOT, 'Mods', MOD, 'GUI', 'metadata.lsx'))

    # preview sheet: real size + 3x nearest on dark bg
    n = len(files)
    W = n * (TILE + 12) + 12
    H = TILE * 4 + 36
    sheet = Image.new('RGBA', (W, H), (26, 22, 18, 255))
    d = ImageDraw.Draw(sheet)
    for i, fn in enumerate(files):
        t = Image.open(os.path.join(tiles_dir, os.path.splitext(fn)[0] + '.png')).convert('RGBA')
        x = 12 + i * (TILE + 12)
        sheet.alpha_composite(t, (x, 12))
        sheet.alpha_composite(t.resize((TILE * 3, TILE * 3), Image.NEAREST), (x, 12 + TILE + 8))
        d.text((x, H - 16), os.path.splitext(fn)[0], fill=(230, 220, 200, 255))
    prev = os.path.join(ROOT, 'assets', 'img', f'preview_{TILE}.png')
    sheet.save(prev)
    print('  preview ->', prev)


if __name__ == '__main__':
    main()
