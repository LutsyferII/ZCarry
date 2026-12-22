#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build ZCarry ground-model assets and their VisualBank/MaterialBank/TextureBank.

The image-to-3D models in assets/models/ carry only per-vertex colors (no image
textures, no UVs). Pipeline per item (RT name = GR2/material resource name):

  1. tools/blender_bake.py (Blender headless):
       import assets/models/<Key>.dae (or .glb), join, re-origin bottom-center,
       Smart UV unwrap, bake vertex colors -> build/models/<rt>/<rt>_BM.png,
       export <rt>_uv.dae with UVs.
  2. tools/Gr2Tool: <rt>_uv.dae -> Generated/Public/ZCarry/Assets/Models/<rt>.GR2
       --name <rt>  (model Dummy_<rt>, mesh <rt>_Mesh).
  3. Textures -> Generated/Public/ZCarry/Assets/Textures/*.DDS:
       <rt>_BM.DDS   base color from the bake (BC1/DXT1, sRGB)
       <rt>_PM.DDS   physical map derived from BM: R=metalness, G=roughness, B=AO (BC1)
       ZC_Flat_NM.DDS shared flat normal map (BC3/DXT5, BG3 layout R=0 G=Y B=Z A=X)
       ZC_Black_GM.DDS shared black glow map (BC1, no glow)
     Essence drops (shared Drop.dae, no vertex colours) are flat items instead,
     using the same opaque Base_GM_Pulse_FX material as packs. The shared drop
     mesh is exported at its real gem size (DROP_MESH_HEIGHT = 0.14 m, baked
     into the GR2; RT Scale is not used for drops):
       <rt>_BM.DDS   128px BC1/DXT1 sRGB essence body tint over the whole drop
       <rt>_GM.DDS   128px BC1 glow map: dim hue-tinted tail/bottom -> essence
                     glow hue in the bulb -> brighter core of the bulb
       <rt>_PM.DDS   128px BC1 smooth gel-like physical map (metal 0, low roughness)
     The glow gradient is baked per texel from the 3D height (z) of each UV
     triangle of the exported mesh (<rt>_uv.dae), so the brighter core sits in
     the bulb of the droplet regardless of the Smart UV island layout.
  4. Banks (LSX, converted to LSF by tools/build.py):
       Public/ZCarry/Content/[PAK]_ZCarry_Models/ZCarry_VisualBank.lsx
       Public/ZCarry/Content/[PAK]_ZCarry_Models/ZCarry_MaterialBank.lsx
       Public/ZCarry/Content/[PAK]_ZCarry_Models/ZCarry_TextureBank.lsx
     Packs and essence drops use Base_GM_Pulse_FX (opaque PBR + pulsing glow,
     MaterialType 4, as the vanilla AW items): packs keep a shared black glow
     map, essences get their own coloured glow map, see TEMPLATES.

Resource GUIDs are deterministic (tools/gen_content.guid) and shared with the
RootTemplates written by tools/gen_content.py:
  VisualBank ID    = guid('visual:' + rt)
  MaterialBank ID  = guid('material:' + rt)
  TextureBank ID   = guid('texture:' + <tex name>)

Usage:
  python tools/build_models.py [--force] [--only T1,T3_I]
"""
import os
import sys
import time
import shutil
import subprocess
import numpy as np
from PIL import Image

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import gen_content as gc          # noqa: E402
import build_atlas as atlas       # noqa: E402

MODELS_SRC = os.path.join(ROOT, 'assets', 'models')
GEN_DIR = os.path.join(ROOT, 'Generated')
GR2_DIR = os.path.join(GEN_DIR, 'Public', 'ZCarry', 'Assets', 'Models')
TEX_DIR = os.path.join(GEN_DIR, 'Public', 'ZCarry', 'Assets', 'Textures')
BANKS_DIR = os.path.join(ROOT, 'Public', 'ZCarry', 'Content', '[PAK]_ZCarry_Models')
WORK_DIR = os.path.join(ROOT, 'build', 'models')
BLENDER_BAKE = os.path.join(TOOLS, 'blender_bake.py')
GR2TOOL = os.path.join(TOOLS, 'Gr2Tool', 'bin', 'Release', 'net8.0', 'Gr2Tool.exe')
GR2TOOL_DLL = os.path.join(TOOLS, 'Gr2Tool', 'bin', 'Release', 'net8.0', 'Gr2Tool.dll')
BLENDER = os.environ.get('BLENDER') or r'C:\Program Files\Blender Foundation\Blender 4.3\blender.exe'

ITEM_SIZE = 1024
SHARED_NM = 'ZC_Flat_NM'
SHARED_GM = 'ZC_Black_GM'
GENERATED_PREFIX = 'Generated/Public/ZCarry/Assets'
BASE_GM_PULSE = 'Public/Shared/Assets/Materials/Base/Base_GM_Pulse_FX.lsf'
DEFAULT_OFF_TEX = '9dc5807b-3697-4b8f-ab0f-b9c5c1bd7010'
AW_ORIG_MAT_VERSION = '144115207403209030'
TEX_ORIG_VERSION = '144115188075855912'

# Material templates we clone. Every scalar node is written with its template
# default as BaseValue and the item override as Value; 'key' selects the value
# from item['mat']. Texture params map to the item texture ids in build_item().
#   packs:    Base_GM_Pulse_FX   opaque, MaterialType 4 (vanilla AW convention),
#             shared black GM -> no glow
#   essences: Base_GM_Pulse_FX   same reliable opaque shader (an earlier
#             AlphaBlend/MaterialType 27 glass variant looked worse in game),
#             own coloured GM -> pulsing coloured glow (UseGMColor 1)
def _gm_pulse_fx():
    return dict(
        source=BASE_GM_PULSE, material_type='4',
        scalars=[
            ('SeeThroughEnabled', 0.0, None, '', False),
            ('Reflectance', 0.5, 'reflectance', '', True),
            ('MinGlow', 0.0, 'min_glow', 'Glow', True),
            ('MaxGlow', 1.0, 'max_glow', 'Glow', True),
            ('GlowMultiplier', 1.0, 'glow_mult', 'Glow', True),
            ('UseGMColor', 1.0, 'use_gm', 'Glow', True),
            ('PulseSpeed', 1.0, 'pulse', 'Glow', True),
        ],
        textures=[('basecolor', 'BM', ''), ('normalmap', 'NM', 'Texture Map'),
                  ('physicalmap', 'PM', 'Texture Map'), ('Glowmap', 'GM', 'Texture Map')],
    )


TEMPLATES = {
    'packs': _gm_pulse_fx(),
    'essence': _gm_pulse_fx(),
}


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def run(cmd, what):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        sys.stderr.write('FAILED %s (%d): %s\n' % (what, r.returncode, ' '.join(cmd)))
        sys.stderr.write((r.stdout or '')[-2000:] + '\n' + (r.stderr or '')[-3000:] + '\n')
        raise SystemExit(1)
    return r.stdout or ''


def mtime(path):
    return os.path.getmtime(path) if os.path.exists(path) else 0.0


def guids():
    return dict(visual=lambda rt: gc.guid('visual:' + rt),
                material=lambda rt: gc.guid('material:' + rt),
                texture=lambda n: gc.guid('texture:' + n))


# ----------------------------------------------------------------------------
# DDS writers (BC1 / DXT1 and BC3 / DXT5, full mip chain)
# ----------------------------------------------------------------------------
def encode_bc1(arr):
    """arr: (h,w,4) uint8 -> BC1/DXT1 bytes (color block only, alpha dropped)."""
    h, w = arr.shape[:2]
    bw, bh = (w + 3) // 4, (h + 3) // 4
    pad = np.zeros((bh * 4, bw * 4, 4), np.float32)
    pad[:h, :w] = arr.astype(np.float32)
    out = bytearray()
    for by in range(bh):
        for bx in range(bw):
            blk = pad[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4]
            out += atlas.encode_block(blk)[8:16]
    return bytes(out)


def write_dds(img, path, fourcc):
    """Write a BG3-style DDS with full mip chain; fourcc 'DXT1' (BC1) or 'DXT5' (BC3)."""
    w, h = img.size
    mips = []
    cur = img
    while True:
        arr = np.array(cur.convert('RGBA'))
        if fourcc == 'DXT1':
            mips.append(encode_bc1(arr))
        else:
            mips.append(atlas.encode_surface(arr))
        if cur.size[0] == 1 and cur.size[1] == 1:
            break
        cur = cur.resize((max(1, cur.size[0] // 2), max(1, cur.size[1] // 2)), Image.LANCZOS)
    data = b''.join(mips)
    import struct
    block = 8 if fourcc == 'DXT1' else 16
    top = max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * block
    hdr = bytearray()
    hdr += b'DDS '
    hdr += struct.pack('<I', 124)
    hdr += struct.pack('<I', 0x1 | 0x2 | 0x4 | 0x1000 | 0x20000 | 0x80000)
    hdr += struct.pack('<II', h, w)
    hdr += struct.pack('<I', top)
    hdr += struct.pack('<I', 1)
    hdr += struct.pack('<I', len(mips))
    hdr += b'\0' * 44
    hdr += struct.pack('<I', 32)
    hdr += struct.pack('<I', 0x4)
    hdr += fourcc.encode('ascii')
    hdr += struct.pack('<IIIII', 0, 0, 0, 0, 0)
    hdr += struct.pack('<I', 0x1000 | 0x400000 | 0x8)
    hdr += struct.pack('<IIII', 0, 0, 0, 0)
    assert len(hdr) == 128, len(hdr)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(hdr)
        f.write(data)
    return len(mips)


def fill_background(arr, iters=64):
    """Replace pure-black background (outside baked islands) by diffusing island colors,
    so lower mip levels don't bleed black into the model at a distance."""
    rgb = arr[..., :3].astype(np.float32)
    mask = rgb.sum(axis=2) <= 0.0
    for _ in range(iters):
        if not mask.any():
            break
        acc = np.zeros_like(rgb)
        cnt = np.zeros(mask.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm = np.roll(mask, (dy, dx), axis=(0, 1))
            srgb = np.roll(rgb, (dy, dx), axis=(0, 1))
            acc[sm] += srgb[sm]
            cnt[sm] += 1.0
        upd = mask & (cnt > 0)
        if not upd.any():
            break
        rgb[upd] = acc[upd] / cnt[upd][:, None]
        mask = mask & ~upd
    out = arr.copy()
    out[..., :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = 255
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def derive_pm(bm_rgba):
    """BG3 physical map from the base color: R=metalness, G=roughness, B=AO.
    White/neutral bright areas (AI vertex-color metal trim) become semi-metallic and
    shinier; brown leather stays mate. AO is plain white."""
    rgb = bm_rgba[..., :3].astype(np.float32) / 255.0
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1e-4)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    white = smoothstep(0.62, 0.86, lum) * (1.0 - smoothstep(0.10, 0.30, sat))
    metal = 0.75 * white
    rough = 0.72 - 0.45 * white
    out = np.zeros_like(bm_rgba)
    out[..., 0] = np.clip(metal * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 1] = np.clip(rough * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 2] = 255
    out[..., 3] = 255
    return out


# ----------------------------------------------------------------------------
# LSX bank writers
# ----------------------------------------------------------------------------
def xa(indent, aid, atype, value):
    return '%s<attribute id="%s" type="%s" value="%s" />' % ('\t' * indent, aid, atype, value)


def lsx_doc(region, resource_nodes):
    L = ['<?xml version="1.0" encoding="utf-8"?>', '<save>',
         '\t<version major="4" minor="8" revision="0" build="500" lslib_meta="v1,bswap_guids" />',
         '\t<region id="%s">' % region,
         '\t\t<node id="%s">' % region,
         '\t\t\t<children>']
    for block in resource_nodes:
        L += ['\t\t\t\t<node id="Resource">']
        L += list(block)
        L.append('\t\t\t\t</node>')
    L += ['\t\t\t</children>', '\t\t</node>', '\t</region>', '</save>', '']
    return '\n'.join(L)


def fvec3(x, y, z):
    return '%s %s %s' % (gc.fmt_float(x), gc.fmt_float(y), gc.fmt_float(z))


def gr2_bounds(gr2):
    """Local-space AABB + bounding radius from the GR2 vertices, as vanilla
    VisualBank resources store them (BoundsMin/BoundsMax/Center/Radius)."""
    out = run([GR2TOOL, '--bounds', gr2], 'bounds ' + os.path.basename(gr2)).strip()
    v = [float(x) for x in out.split('|')]
    minv, maxv, radius = v[0:3], v[3:6], v[6]
    center = [(minv[i] + maxv[i]) * 0.5 for i in range(3)]
    return dict(bmin=fvec3(*minv), bmax=fvec3(*maxv), center=fvec3(*center), radius=radius)


def visual_block(name, mat_guid, bounds):
    gr2 = '%s/Models/%s.GR2' % (GENERATED_PREFIX, name)
    tpl = '%s.Dummy_%s.0' % (gr2[:-4], name)
    oid = '%s.%s_Mesh.0' % (name, name)
    return [
        xa(5, 'ID', 'FixedString', gc.guid('visual:' + name)),
        xa(5, 'Name', 'LSString', name),
        xa(5, 'SourceFile', 'LSString', gr2),
        xa(5, 'Slot', 'FixedString', 'Unassigned'),
        xa(5, 'RemapperSlotId', 'FixedString', ''),
        xa(5, 'AttachmentSkeletonResource', 'FixedString', ''),
        xa(5, 'AttachBone', 'FixedString', ''),
        xa(5, 'Template', 'FixedString', tpl),
        xa(5, 'SupportsVertexColorMask', 'bool', 'False'),
        xa(5, 'NeedsSkeletonRemap', 'bool', 'False'),
        xa(5, 'SkeletonResource', 'FixedString', ''),
        xa(5, 'SoftbodyResourceID', 'FixedString', ''),
        xa(5, 'HairPresetResourceId', 'FixedString', ''),
        xa(5, 'ScalpMaterialId', 'FixedString', ''),
        xa(5, 'SkeletonSlot', 'FixedString', ''),
        xa(5, 'BlueprintInstanceResourceID', 'FixedString', ''),
        xa(5, 'MaterialType', 'uint8', '0'),
        xa(5, 'HairType', 'uint8', '0'),
        xa(5, 'BoundsMin', 'fvec3', bounds['bmin']),
        xa(5, 'BoundsMax', 'fvec3', bounds['bmax']),
        xa(5, 'Center', 'fvec3', bounds['center']),
        xa(5, 'Radius', 'float', gc.fmt_float(bounds['radius'])),
        xa(5, 'Initialized', 'bool', 'True'),
        xa(5, 'Localized', 'bool', 'False'),
        xa(5, 'ClothColliderResourceID', 'FixedString', ''),
        '\t\t\t\t\t<children>',
        '\t\t\t\t\t\t<node id="Objects">',
        xa(7, 'ObjectID', 'FixedString', oid),
        xa(7, 'MaterialID', 'FixedString', mat_guid),
        xa(7, 'LOD', 'uint8', '0'),
        '\t\t\t\t\t\t</node>',
        '\t\t\t\t\t\t<node id="AnimationWaterfall">',
        xa(7, 'Object', 'FixedString', ''),
        '\t\t\t\t\t\t</node>',
        '\t\t\t\t\t\t<node id="ClothProxyMapping" />',
        '\t\t\t\t\t\t<node id="Base" />',
        '\t\t\t\t\t</children>',
    ]


def scalar_node(param, base, value, enabled=True, preset=True, group=''):
    return [
        '\t' * 6 + '<node id="ScalarParameters">',
        xa(7, 'BaseValue', 'float', gc.fmt_float(base)),
        xa(7, 'Enabled', 'bool', 'True' if enabled else 'False'),
        xa(7, 'ExportAsPreset', 'bool', 'True' if preset else 'False'),
        xa(7, 'GroupName', 'FixedString', group),
        xa(7, 'ParameterName', 'FixedString', param),
        xa(7, 'Value', 'float', gc.fmt_float(value)),
        '\t' * 6 + '</node>',
    ]


def tex_node(param, tex_id, enabled=True, group='', ignore_density=None):
    L = ['\t' * 6 + '<node id="Texture2DParameters">',
         xa(7, 'Enabled', 'bool', 'True' if enabled else 'False'),
         xa(7, 'ExportAsPreset', 'bool', 'True'),
         xa(7, 'GroupName', 'FixedString', group),
         xa(7, 'ID', 'FixedString', tex_id)]
    if ignore_density is not None:
        L.append(xa(7, 'IgnoreTexelDensity', 'bool', 'True' if ignore_density else 'False'))
    L += [xa(7, 'ParameterName', 'FixedString', param),
          '\t' * 6 + '</node>']
    return L


def material_block(name, tex_ids, template, mat):
    L = [
        xa(5, 'DiffusionProfileUUID', 'FixedString', ''),
        xa(5, 'ID', 'FixedString', gc.guid('material:' + name)),
        xa(5, 'MaterialType', 'uint8', template['material_type']),
        xa(5, 'Name', 'LSString', name),
        xa(5, 'SourceFile', 'LSString', template['source']),
        xa(5, '_OriginalFileVersion_', 'int64', AW_ORIG_MAT_VERSION),
        '\t\t\t\t\t<children>',
    ]
    for param, base, key, group, enabled in template['scalars']:
        L += scalar_node(param, base, base if key is None else mat[key],
                         enabled=enabled, group=group)
    L += tex_node('', DEFAULT_OFF_TEX, enabled=False, group='', ignore_density=True)
    for param, kind, group in template['textures']:
        L += tex_node(param, tex_ids[kind], group=group)
    L += ['\t\t\t\t\t</children>']
    return L


def texture_block(name, size, srgb):
    w, h = size
    return [
        xa(5, 'Depth', 'int64', '1'),
        xa(5, 'Height', 'int64', str(h)),
        xa(5, 'ID', 'FixedString', gc.guid('texture:' + name)),
        xa(5, 'Localized', 'bool', 'False'),
        xa(5, 'Name', 'LSString', name),
        xa(5, 'SRGB', 'bool', 'True' if srgb else 'False'),
        xa(5, 'SourceFile', 'LSString', '%s/Textures/%s.DDS' % (GENERATED_PREFIX, name)),
        xa(5, 'Streaming', 'bool', 'True'),
        xa(5, 'Template', 'FixedString', name),
        xa(5, 'Type', 'int64', '1'),
        xa(5, 'Width', 'int64', str(w)),
        xa(5, '_OriginalFileVersion_', 'int64', TEX_ORIG_VERSION),
    ]


# ----------------------------------------------------------------------------
# item pipeline
# ----------------------------------------------------------------------------
# Glowing essence drops: all six share assets/models/Drop.dae geometry (teardrop
# with the bottom in the bulb at z=0 and the pointed tail at z=1), each gets its
# own 128px opaque textures and the Base_GM_Pulse_FX pulsing material:
#   body  essence body tint of the base color over the whole drop (sRGB)
#   glow  essence hue of the glow map (stored linear)
#   hot   lightened glow hue at the bright core of the bulb (stored linear)
# Body colors follow the E1-E6 inventory icons and stay bright/saturated so the
# opaque drop silhouette is always readable:
# E1 murky pale icy blue, E2 dense amber, E3 spider venom green, E4 grym gold,
# E5 ketheric violet, E6 raphael crimson.
ESSENCE_LOOK = {
    'MURKY':    dict(body=(114, 160, 212), glow=(105, 188, 255), hot=(190, 228, 255)),
    'DENSE':    dict(body=(200, 96, 18),   glow=(255, 136, 24),  hot=(255, 176, 48)),
    'SPIDER':   dict(body=(72, 160, 28),   glow=(112, 240, 40),  hot=(185, 250, 90)),
    'GRYM':     dict(body=(202, 136, 24),  glow=(255, 184, 42),  hot=(255, 214, 90)),
    'KETHERIC': dict(body=(130, 84, 202),  glow=(162, 92, 255),  hot=(206, 160, 255)),
    'RAPHAEL':  dict(body=(184, 32, 22),   glow=(255, 62, 24),   hot=(255, 128, 55)),
}
DROP_TEX_SIZE = 128
# Glow profile along the drop height z (0 bottom bulb cap .. 1 tail tip):
# rises from the bottom cap to the bulb centre (0.30..0.42), then fades gently
# towards the tail. The tail/bottom keep a dim hue-tinted glow (never black),
# and the body tint in BM carries the silhouette everywhere.
DROP_MESH_HEIGHT = 0.14                  # world metres, baked into GR2 (~onyx gem size)
DROP_CORE_Z = (0.03, 0.30, 0.42, 0.97)   # rise start, rise end, fall start, fall end
DROP_GLOW_FLOOR = 0.16                   # glow fraction at the rim/tail vs core
DROP_HOT_RANGE = (0.55, 1.0)             # g range where the core turns hotter
DROP_HOT_MIX = 0.30                      # hotter-hue share at the very core
DROP_BODY_SHIFT = 0.25                   # BM shift from body tint towards glow at core


def pack_items():
    items = []
    for p in gc.PACKS:
        items.append(dict(
            key=p['key'], rt=p['rt'],
            asset=p['key'].replace('_', '-'),
            template='packs',
            srgb_bm=True,
            # packs do not glow: shared black GM, AW defaults for the rest
            mat=dict(reflectance=0.5, min_glow=0.0, max_glow=1.0, glow_mult=1.5,
                     use_gm=1.0, pulse=1.2),
            shared_gm=True,
        ))
    for e in gc.ESSENCES:
        look = ESSENCE_LOOK[e['key']]
        items.append(dict(
            key=e['rt'], rt=e['rt'],
            asset='Drop',
            template='essence',
            flat=look,
            tex_size=DROP_TEX_SIZE,
            world_height=DROP_MESH_HEIGHT,
            # glowing drops: opaque PBR + pulsing coloured glow (own GM)
            mat=dict(reflectance=0.5, min_glow=0.7, max_glow=1.3, glow_mult=1.0,
                     use_gm=1.0, pulse=1.3),
            shared_gm=False,
        ))
    return items


# ----------------------------------------------------------------------------
# essence drop gradient bake (from the exported UV mesh)
# ----------------------------------------------------------------------------
def _local(tag):
    return tag.rsplit('}', 1)[-1]


def load_uv_mesh(dae_path):
    """Read triangles + per-corner position/normal/uv indices from a Blender
    COLLADA export. Returns (pos[n,3], nrm[m,3], uv[k,2], tris[t,3,3])."""
    import xml.etree.ElementTree as ET
    mesh = None
    for el in ET.parse(dae_path).getroot().iter():
        if _local(el.tag) == 'mesh':
            mesh = el
            break
    if mesh is None:
        raise SystemExit('no mesh in %s' % dae_path)
    src, vtx_pos = {}, {}
    tris = []
    for ch in mesh:
        tag = _local(ch.tag)
        if tag == 'source':
            fa = [c for c in ch if _local(c.tag) == 'float_array'][0]
            src[ch.get('id')] = np.array(fa.text.split(), np.float32)
        elif tag == 'vertices':
            for inp in ch:
                if inp.get('semantic') == 'POSITION':
                    vtx_pos[ch.get('id')] = inp.get('source').lstrip('#')
        elif tag == 'triangles':
            ins = {i.get('semantic'): (i.get('source').lstrip('#'), int(i.get('offset')))
                   for i in ch if _local(i.tag) == 'input'}
            stride = max(o for _, o in ins.values()) + 1
            p = [c for c in ch if _local(c.tag) == 'p'][0]
            idx = np.array(p.text.split(), np.int64).reshape(-1, stride)
            cpos = idx[:, ins['VERTEX'][1]]
            cnrm = idx[:, ins['NORMAL'][1]]
            cuv = idx[:, ins['TEXCOORD'][1]]
            for t in range(len(idx) // 3):
                row = []
                for k in range(3):
                    j = 3 * t + k
                    row.append((cpos[j], cnrm[j], cuv[j]))
                tris.append(row)
    pos = src[vtx_pos[next(iter(vtx_pos))]].reshape(-1, 3)
    nrm = src[ins['NORMAL'][0]].reshape(-1, 3)
    uv = src[ins['TEXCOORD'][0]].reshape(-1, 2)
    return pos, nrm, uv, np.array(tris, np.int64)


def drop_core(z):
    """Core glow amount g in [0,1] from the drop height z (0 bottom .. 1 tip)."""
    z0, z1, z2, z3 = DROP_CORE_Z
    rise = smoothstep(z0, z1, z)
    fall = 1.0 - smoothstep(z2, z3, z)
    return rise * fall


def dilate(buf, mask, iters=6):
    """Grow covered texels into the padding so lower mips / DXT blocks bleed
    gradient colours instead of black."""
    buf, mask = buf.copy(), mask.copy()
    for _ in range(iters):
        if mask.all():
            break
        acc = np.zeros_like(buf)
        cnt = np.zeros_like(buf)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sm = np.roll(mask, (dy, dx), axis=(0, 1))
            sv = np.roll(buf, (dy, dx), axis=(0, 1))
            if dy == 1:
                sm[0, :], sv[0, :] = False, 0
            elif dy == -1:
                sm[-1, :], sv[-1, :] = False, 0
            if dx == 1:
                sm[:, 0], sv[:, 0] = False, 0
            elif dx == -1:
                sm[:, -1], sv[:, -1] = False, 0
            acc += np.where(sm, sv, 0.0)
            cnt += sm
        new = (~mask) & (cnt > 0)
        if not new.any():
            break
        buf[new] = acc[new] / cnt[new]
        mask = mask | new
    return buf


def rasterize_drop(pos, nrm, uv, tris, size):
    """Bake drop_core(z) into a size x size UV-space map (row = uv.y * size,
    i.e. DDS top row = v 0, matching the DAE texcoords exported to the GR2)."""
    zmax = float(pos[:, 2].max())
    if zmax <= 0:
        zmax = 1.0
    gbuf = np.zeros((size, size), np.float32)
    cov = np.zeros((size, size), bool)
    for tri in tris:
        T = uv[tri[:, 2]].astype(np.float64)
        # Gr2Tool exports with FlipUVs (gr2 v = 1 - dae v) and the engine samples
        # DDS rows top-down, so texel row = (1 - dae v) * size.
        T[:, 1] = 1.0 - T[:, 1]
        den = (T[1, 1] - T[2, 1]) * (T[0, 0] - T[2, 0]) + (T[2, 0] - T[1, 0]) * (T[0, 1] - T[2, 1])
        if abs(den) < 1e-12:
            continue
        x0 = max(0, int(np.floor(T[:, 0].min() * size - 0.5)))
        x1 = min(size - 1, int(np.ceil(T[:, 0].max() * size - 0.5)))
        y0 = max(0, int(np.floor(T[:, 1].min() * size - 0.5)))
        y1 = min(size - 1, int(np.ceil(T[:, 1].max() * size - 0.5)))
        if x1 < x0 or y1 < y0:
            continue
        U = (np.arange(x0, x1 + 1)[None, :] + 0.5) / size
        V = (np.arange(y0, y1 + 1)[:, None] + 0.5) / size
        w0 = ((T[1, 1] - T[2, 1]) * (U - T[2, 0]) + (T[2, 0] - T[1, 0]) * (V - T[2, 1])) / den
        w1 = ((T[2, 1] - T[0, 1]) * (U - T[2, 0]) + (T[0, 0] - T[2, 0]) * (V - T[2, 1])) / den
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any():
            continue
        P = pos[tri[:, 0]].astype(np.float64)
        Pw = w0[..., None] * P[0] + w1[..., None] * P[1] + w2[..., None] * P[2]
        # the exported mesh already carries its real world size (DROP_MESH_HEIGHT),
        # while DROP_CORE_Z is expressed as a fraction of the drop height
        g = drop_core(Pw[..., 2] / zmax).reshape(w0.shape)
        sub = gbuf[y0:y1 + 1, x0:x1 + 1]
        csub = cov[y0:y1 + 1, x0:x1 + 1]
        sub[inside] = g[inside].astype(np.float32)
        csub[inside] = True
    return dilate(gbuf, cov)


def drop_textures(g, look):
    """Build (basecolor RGBA, glowmap RGBA, physical RGBA) uint8 arrays from g."""
    g = np.clip(g, 0.0, 1.0).astype(np.float32)
    body = np.array(look['body'], np.float32)
    glow = np.array(look['glow'], np.float32)
    hot = np.array(look['hot'], np.float32)
    # basecolor (opaque BC1, alpha unused): essence body tint over the whole
    # drop, shifting slightly towards the glow hue around the bright core
    bm_rgb = np.clip(body + (glow - body) * (DROP_BODY_SHIFT * smoothstep(0.15, 1.0, g))[..., None] + 0.5,
                     0, 255).astype(np.uint8)
    bm = np.dstack([bm_rgb, np.full(g.shape, 255, np.uint8)])
    # glow map: dim hue-tinted tail/bottom -> essence hue -> hotter lightened core
    h = (DROP_HOT_MIX * smoothstep(DROP_HOT_RANGE[0], DROP_HOT_RANGE[1], g))[..., None]
    inten = (DROP_GLOW_FLOOR + (1.0 - DROP_GLOW_FLOOR) * g)[..., None]
    gm_rgb = np.clip((glow * (1.0 - h) + hot * h) * inten + 0.5, 0, 255).astype(np.uint8)
    gm = np.dstack([gm_rgb, np.full(g.shape, 255, np.uint8)])
    # physical map: R metal 0, G roughness (smooth gel-like, shinier at the core), B AO 255
    pm = np.empty(g.shape + (4,), np.uint8)
    pm[..., 0] = 0
    pm[..., 1] = np.clip((0.30 - 0.16 * g) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    pm[..., 2] = 255
    pm[..., 3] = 255
    return bm, gm, pm


def build_item(item, force):
    rt = item['rt']
    src = None
    for ext in ('.dae', '.glb'):
        cand = os.path.join(MODELS_SRC, item['asset'] + ext)
        if os.path.exists(cand):
            src = cand
            break
    if src is None:
        raise SystemExit('model not found for %s: assets/models/%s.dae|.glb' % (rt, item['asset']))

    wdir = os.path.join(WORK_DIR, rt)
    os.makedirs(wdir, exist_ok=True)
    bm_png = os.path.join(wdir, rt + '_BM.png')
    uv_dae = os.path.join(wdir, rt + '_uv.dae')
    flat = item.get('flat')
    world_height = float(item.get('world_height', 1.0))
    # remember the Blender export parameters so changing world_height (mesh scale)
    # invalidates an existing build/models/<rt>/<rt>_uv.dae
    bake_tag = '%d px, margin 16, world_height %.6g' % (ITEM_SIZE, world_height)
    stamp = os.path.join(wdir, 'bake.txt')
    old_tag = open(stamp, encoding='utf-8').read().strip() if os.path.exists(stamp) else None
    need_uv = (force or old_tag != bake_tag or
               mtime(uv_dae) < max(mtime(src), mtime(BLENDER_BAKE)))
    need_bm = (not flat) and (force or need_uv or
                              mtime(bm_png) < max(mtime(src), mtime(BLENDER_BAKE), mtime(uv_dae)))
    if need_uv or need_bm:
        t0 = time.time()
        out = run([BLENDER, '-b', '-P', BLENDER_BAKE, '--', src, bm_png, uv_dae,
                   str(ITEM_SIZE), '16', '%g' % world_height],
                  'blender bake ' + rt)
        open(stamp, 'w', encoding='utf-8').write(bake_tag + '\n')
        info = [ln for ln in out.splitlines() if ln.startswith('BAKE_SRC')]
        print('  bake %s: %s (%.1fs)' % (rt, info[0] if info else 'ok', time.time() - t0))

    os.makedirs(GR2_DIR, exist_ok=True)
    gr2 = os.path.join(GR2_DIR, rt + '.GR2')
    gr2tool_mtime = max(mtime(GR2TOOL), mtime(GR2TOOL_DLL))
    if force or mtime(gr2) < max(mtime(uv_dae), gr2tool_mtime):
        run([GR2TOOL, uv_dae, gr2, '--name', rt], 'gr2 ' + rt)
        print('  gr2  %s: %d bytes' % (rt, os.path.getsize(gr2)))

    # --- textures ---------------------------------------------------------
    os.makedirs(TEX_DIR, exist_ok=True)
    tex_names = dict(BM=rt + '_BM', PM=rt + '_PM',
                     NM=SHARED_NM, GM=(SHARED_GM if item.get('shared_gm') else rt + '_GM'))
    bm_dds = os.path.join(TEX_DIR, tex_names['BM'] + '.DDS')
    pm_dds = os.path.join(TEX_DIR, tex_names['PM'] + '.DDS')
    if flat:
        # essence drops: opaque height-banded core-glow gradient baked from the shared Drop mesh
        sz = item.get('tex_size', ITEM_SIZE)
        pos, nrm, uv, tris = load_uv_mesh(uv_dae)
        g = rasterize_drop(pos, nrm, uv, tris, sz)
        bm_arr, gm_arr, pm_arr = drop_textures(g, flat)
        for tag, arr in (('BM', bm_arr), ('GM', gm_arr), ('PM', pm_arr)):
            Image.fromarray(arr, 'RGBA').save(os.path.join(wdir, rt + '_' + tag + '.png'))
        nmips = write_dds(Image.fromarray(bm_arr, 'RGBA'), bm_dds, 'DXT1')
        print('  BM   %s: %dx%d opaque body tint DXT1 mips=%d (%d bytes)' % (
            tex_names['BM'], sz, sz, nmips, os.path.getsize(bm_dds)))
        gm_dds = os.path.join(TEX_DIR, tex_names['GM'] + '.DDS')
        nmips = write_dds(Image.fromarray(gm_arr, 'RGBA'), gm_dds, 'DXT1')
        print('  GM   %s: %dx%d core glow DXT1 mips=%d (%d bytes)' % (
            tex_names['GM'], sz, sz, nmips, os.path.getsize(gm_dds)))
        nmips = write_dds(Image.fromarray(pm_arr, 'RGBA'), pm_dds, 'DXT1')
        print('  PM   %s: %dx%d gel rough=0.30..0.14 mips=%d (%d bytes)' % (
            tex_names['PM'], sz, sz, nmips, os.path.getsize(pm_dds)))
    else:
        if force or mtime(bm_dds) < mtime(bm_png):
            arr = fill_background(np.array(Image.open(bm_png).convert('RGBA')))
            if arr.shape[1] != ITEM_SIZE or arr.shape[0] != ITEM_SIZE:
                raise SystemExit('unexpected bake size %s for %s' % (arr.shape[:2], rt))
            bm_img = Image.fromarray(arr, 'RGBA')
            # keep a PNG copy of the filled texture in build/models for inspection
            bm_img.save(os.path.join(wdir, rt + '_BM_filled.png'))
            nmips = write_dds(bm_img, bm_dds, 'DXT1')
            print('  BM   %s: %dx%d mips=%d (%d bytes)' % (tex_names['BM'], ITEM_SIZE, ITEM_SIZE,
                                                          nmips, os.path.getsize(bm_dds)))
            pm_arr = derive_pm(arr)
            nmips = write_dds(Image.fromarray(pm_arr, 'RGBA'), pm_dds, 'DXT1')
            print('  PM   %s: %dx%d mips=%d (%d bytes)' % (tex_names['PM'], ITEM_SIZE, ITEM_SIZE,
                                                          nmips, os.path.getsize(pm_dds)))
        if not os.path.exists(pm_dds):
            # BM up to date but PM missing (e.g. interrupted run)
            arr = fill_background(np.array(Image.open(bm_png).convert('RGBA')))
            write_dds(Image.fromarray(derive_pm(arr), 'RGBA'), pm_dds, 'DXT1')

    # shared flat normal map (BG3 layout: R=0, G=Y, B=Z, A=X; flat = 0,128,255,128)
    nm_dds = os.path.join(TEX_DIR, SHARED_NM + '.DDS')
    if force or not os.path.exists(nm_dds):
        nm_arr = np.zeros((64, 64, 4), np.uint8)
        nm_arr[..., 0] = 0
        nm_arr[..., 1] = 128
        nm_arr[..., 2] = 255
        nm_arr[..., 3] = 128
        write_dds(Image.fromarray(nm_arr, 'RGBA'), nm_dds, 'DXT5')
        print('  NM   %s (shared flat, 64x64 DXT5)' % SHARED_NM)
    # shared black glow map (no glow on packs)
    gm_dds = os.path.join(TEX_DIR, SHARED_GM + '.DDS')
    if force or not os.path.exists(gm_dds):
        black = np.zeros((64, 64, 4), np.uint8)
        black[..., 3] = 255
        write_dds(Image.fromarray(black, 'RGBA'), gm_dds, 'DXT1')
        print('  GM   %s (shared black, 64x64 DXT1)' % SHARED_GM)

    item['tex_ids'] = dict(
        BM=gc.guid('texture:' + tex_names['BM']),
        PM=gc.guid('texture:' + tex_names['PM']),
        NM=gc.guid('texture:' + tex_names['NM']),
        GM=gc.guid('texture:' + tex_names['GM']),
    )
    item['tex_resource_names'] = tex_names
    return item


def main():
    args = sys.argv[1:]
    force = '--force' in args
    only = None
    if '--only' in args:
        i = args.index('--only')
        only = set(x.strip() for x in args[i + 1].split(',') if x.strip())

    items = pack_items()
    if only:
        items = [it for it in items if it['key'] in only or it['rt'] in only]
        if not items:
            raise SystemExit('no items matched --only')
    os.makedirs(WORK_DIR, exist_ok=True)
    print('building %d ground models (force=%s)' % (len(items), force))
    for it in items:
        print(' -', it['rt'], '<-', it['asset'])
        build_item(it, force)

    # ---- banks -----------------------------------------------------------
    # For a filtered run, still describe all items that have a built GR2 so the
    # banks are always complete.
    all_items = pack_items()
    for it in all_items:
        rt = it['rt']
        tex_names = dict(BM=rt + '_BM', PM=rt + '_PM', NM=SHARED_NM,
                         GM=(SHARED_GM if it.get('shared_gm') else rt + '_GM'))
        it['tex_resource_names'] = tex_names
        it['tex_ids'] = dict((k, gc.guid('texture:' + v)) for k, v in tex_names.items())
    built = [it for it in all_items if os.path.exists(os.path.join(GR2_DIR, it['rt'] + '.GR2'))]

    os.makedirs(BANKS_DIR, exist_ok=True)
    bounds = dict((it['rt'], gr2_bounds(os.path.join(GR2_DIR, it['rt'] + '.GR2'))) for it in built)
    vis = [visual_block(it['rt'], gc.guid('material:' + it['rt']), bounds[it['rt']]) for it in built]
    mats = [material_block(it['rt'], it['tex_ids'], TEMPLATES[it['template']], it['mat'])
            for it in built]

    tex_res = []
    seen = set()
    for it in built:
        sz = it.get('tex_size', ITEM_SIZE)
        for kind in ('BM', 'PM'):
            tn = it['tex_resource_names'][kind]
            if tn in seen:
                continue
            seen.add(tn)
            tex_res.append(texture_block(tn, (sz, sz), srgb=(kind == 'BM')))
        gsz = 64 if it.get('shared_gm') else sz
        for key, size in (('NM', (64, 64)), ('GM', (gsz, gsz))):
            tn = it['tex_resource_names'][key]
            if tn in seen:
                continue
            seen.add(tn)
            tex_res.append(texture_block(tn, size, srgb=False))

    write = lambda fn, text: open(os.path.join(BANKS_DIR, fn), 'w', encoding='utf-8', newline='\n').write(text)
    write('ZCarry_VisualBank.lsx', lsx_doc('VisualBank', vis))
    write('ZCarry_MaterialBank.lsx', lsx_doc('MaterialBank', mats))
    write('ZCarry_TextureBank.lsx', lsx_doc('TextureBank', tex_res))
    print('banks: %d visual, %d material, %d texture -> %s' % (len(vis), len(mats), len(tex_res), BANKS_DIR))
    print('models: %d GR2 in %s' % (len(built), GR2_DIR))


if __name__ == '__main__':
    main()
