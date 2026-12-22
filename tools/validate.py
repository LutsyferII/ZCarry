#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Cross-check ZCarry generated content (stats, RTs, atlas, loca, Lua data)."""
import os
import re
import sys
import glob
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_content as gc

ROOT = gc.ROOT
PUB = os.path.join(ROOT, 'Public', 'ZCarry')
VANILLA_STATS = os.environ.get('ZC_VANILLA_STATS', r'H:\Temp\opencode\bg3x\allstats')
VANILLA_OVERRIDE_NAMES = set()

errors = []


def err(msg):
    errors.append(msg)
    print('ERROR:', msg)


def read(path):
    with open(path, encoding='utf-8-sig') as f:
        return f.read()


def parse_stats_file(path):
    txt = read(path)
    out = {}
    for m in re.finditer(r'^new \w+ "([^"]+)"\n(.*?)(?=\nnew |\Z)', txt, re.M | re.S):
        name = m.group(1)
        data = dict(re.findall(r'^data "([^"]+)" "([^"]*)"', m.group(2), re.M))
        out[name] = data
    return out


GR2_MAGIC = b'\xe5\x9bI^oc\x1f\x14\x1e\x13\xeb\xa9\x90\xbe\xed\xc4'
GR2_PREFIX = 'Generated/Public/ZCarry/Assets/Models/'
TEX_PREFIX = 'Generated/Public/ZCarry/Assets/Textures/'
# ground-bank material templates cloned by tools/build_models.py (TEMPLATES):
# expected MaterialType, enabled textures and enabled scalar parameters.
# Packs and essence drops both use the opaque Base_GM_Pulse_FX template
# (packs: shared black GM = no glow; essences: own coloured GM).
MAT_RULES = {
    'Public/Shared/Assets/Materials/Base/Base_GM_Pulse_FX.lsf': dict(
        type='4',
        textures=('basecolor', 'normalmap', 'physicalmap', 'Glowmap'),
        scalars=('Reflectance', 'MaxGlow', 'GlowMultiplier', 'UseGMColor', 'PulseSpeed')),
}
SHARED_GM = 'ZC_Black_GM'


def parse_bank(path):
    """Return [(attrs, children)] for every Resource node of an LSX bank."""
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    top = root.find('region').find('node').find('children')
    out = []
    for res in top.findall('node'):
        attrs = {a.get('id'): a.get('value', '') for a in res.findall('attribute')}
        children = {}
        ch = res.find('children')
        if ch is not None:
            for cn in ch.findall('node'):
                children.setdefault(cn.get('id'), []).append(
                    {a.get('id'): a.get('value', '') for a in cn.findall('attribute')})
        out.append((attrs, children))
    return out


def dds_info(rel):
    """Validate a BG3-style DDS file under ROOT; return dict or None (error recorded)."""
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        err('texture file missing: %s' % rel)
        return None
    blob = open(p, 'rb').read()
    if len(blob) < 128 or blob[:4] != b'DDS ' or blob[84:88] not in (b'DXT1', b'DXT5'):
        err('texture %s: not a DXT1/DXT5 DDS' % rel)
        return None
    import struct
    h, w, _, depth, mips = struct.unpack_from('<5I', blob, 12)
    bs = 8 if blob[84:88] == b'DXT1' else 16
    tot = 128
    cw, ch = w, h
    for _ in range(mips):
        tot += max(1, (cw + 3) // 4) * max(1, (ch + 3) // 4) * bs
        cw, ch = max(1, cw // 2), max(1, ch // 2)
    if len(blob) != tot:
        err('texture %s: size %d != expected %d (%dx%d, %d mips, %s)' %
            (rel, len(blob), tot, w, h, mips, blob[84:88].decode()))
    return dict(w=w, h=h, mips=mips, fourcc=blob[84:88].decode(), depth=depth)


def check_ground_banks(rts):
    banks_dir = os.path.join(PUB, 'Content', '[PAK]_ZCarry_Models')
    names = ('VisualBank', 'MaterialBank', 'TextureBank')
    paths = {n: os.path.join(banks_dir, 'ZCarry_%s.lsx' % n) for n in names}
    visuals = {n: a for n, a in rts.items()
               if a.get('VisualTemplate') and n not in VANILLA_OVERRIDE_NAMES}
    have_any = os.path.isdir(banks_dir) and any(os.path.exists(p) for p in paths.values())
    if not visuals and not have_any:
        print('ground models: none (no RT has VisualTemplate)')
        return
    for n in names:
        if not os.path.exists(paths[n]):
            err('%s lsx missing: %s' % (n, paths[n]))
    if errors:
        return
    vis = parse_bank(paths['VisualBank'])
    mats = parse_bank(paths['MaterialBank'])
    texs = parse_bank(paths['TextureBank'])
    vis_by_id = {a.get('ID'): (a, c) for a, c in vis}
    mat_by_id = {a.get('ID'): (a, c) for a, c in mats}
    tex_by_id = {a.get('ID'): (a, c) for a, c in texs}
    for label, table in (('VisualBank', vis), ('MaterialBank', mats), ('TextureBank', texs)):
        for a, _ in table:
            for f in ('ID', 'Name'):
                if not a.get(f):
                    err('%s resource has empty %s' % (label, f))
        ids = [a.get('ID') for a, _ in table]
        if len(ids) != len(set(ids)):
            err('%s has duplicate resource IDs' % label)

    # texture resources
    for a, _ in texs:
        rel = a.get('SourceFile', '')
        if not rel.startswith(TEX_PREFIX):
            err('TextureBank %s: bad SourceFile %r' % (a.get('Name'), rel))
            continue
        info = dds_info(rel)
        if info is None:
            continue
        try:
            tw, th = int(a.get('Width', '0')), int(a.get('Height', '0'))
        except ValueError:
            tw = th = 0
        if (tw, th) != (info['w'], info['h']):
            err('TextureBank %s: bank says %dx%d, DDS is %dx%d' %
                (a.get('Name'), tw, th, info['w'], info['h']))
        if a.get('Name') != a.get('Template'):
            err('TextureBank %s: Name != Template' % a.get('Name'))

    # visuals + materials for every RT that uses a custom visual
    for name, ra in sorted(visuals.items()):
        vid = ra['VisualTemplate']
        if vid not in vis_by_id:
            err('%s: VisualTemplate %s not in VisualBank' % (name, vid))
            continue
        va, vc = vis_by_id[vid]
        if va.get('Name') != name:
            err('VisualBank %s: Name %r != RT name %r' % (vid, va.get('Name'), name))
        src = va.get('SourceFile', '')
        exp_src = GR2_PREFIX + name + '.GR2'
        if src != exp_src:
            err('%s: VisualBank SourceFile %r != %r' % (name, src, exp_src))
        else:
            gr2 = os.path.join(ROOT, src)
            if not os.path.exists(gr2):
                err('%s: GR2 file missing: %s' % (name, src))
            elif open(gr2, 'rb').read(16) != GR2_MAGIC:
                err('%s: %s has bad GR2 magic' % (name, src))
        if va.get('Template') != src[:-4] + '.Dummy_%s.0' % name:
            err('%s: VisualBank Template %r unexpected' % (name, va.get('Template')))
        objs = vc.get('Objects', [])
        if len(objs) != 1:
            err('%s: VisualBank must have exactly 1 Objects node' % name)
        else:
            o = objs[0]
            if o.get('ObjectID') != '%s.%s_Mesh.0' % (name, name):
                err('%s: ObjectID %r unexpected' % (name, o.get('ObjectID')))
            mid = o.get('MaterialID')
            if mid not in mat_by_id:
                err('%s: MaterialID %s not in MaterialBank' % (name, mid))
                continue
            ma, mc = mat_by_id[mid]
            rules = MAT_RULES.get(ma.get('SourceFile'))
            if ma.get('Name') != name:
                err('%s: MaterialBank Name %r mismatch' % (name, ma.get('Name')))
            if rules is None:
                err('%s: MaterialBank SourceFile %r unexpected' % (name, ma.get('SourceFile')))
                continue
            if ma.get('MaterialType') != rules['type']:
                err('%s: MaterialBank MaterialType %r != %s' % (name, ma.get('MaterialType'), rules['type']))
            params = {p.get('ParameterName'): p for p in mc.get('Texture2DParameters', [])}
            for pn in rules['textures']:
                p = params.get(pn)
                if not p:
                    err('%s: MaterialBank lacks %s parameter' % (name, pn))
                    continue
                if p.get('Enabled') != 'True':
                    err('%s: MaterialBank %s is disabled' % (name, pn))
                ta = tex_by_id.get(p.get('ID'))
                if not ta:
                    err('%s: MaterialBank %s ID %s not in TextureBank' % (name, pn, p.get('ID')))
                    continue
                srgb = ta[0].get('SRGB')
                exp_srgb = 'True' if pn == 'basecolor' else 'False'
                if srgb != exp_srgb:
                    err('%s: texture %s SRGB=%s, expected %s' % (name, ta[0].get('Name'), srgb, exp_srgb))
                # each material references its own textures (packs share black GM,
                # everything shares the flat NM and the black GM)
                tname = ta[0].get('Name', '')
                if pn in ('basecolor', 'physicalmap') and not tname.startswith(name + '_'):
                    err('%s: %s texture %r does not belong to this material' % (name, pn, tname))
                if pn == 'Glowmap' and not (tname.startswith(name + '_') or tname == SHARED_GM):
                    err('%s: Glowmap texture %r does not belong to this material' % (name, tname))
            sc = {s.get('ParameterName'): s for s in mc.get('ScalarParameters', [])}
            for sn in rules['scalars']:
                if sn not in sc:
                    err('%s: MaterialBank lacks scalar %s' % (name, sn))
                elif sc[sn].get('Enabled') != 'True':
                    err('%s: MaterialBank scalar %s is disabled' % (name, sn))
    print('ground models: %d visual, %d material, %d texture; %d RT with VisualTemplate' %
          (len(vis), len(mats), len(texs), len(visuals)))


def main():
    global VANILLA_OVERRIDE_NAMES
    with open(gc.VANILLA_BACKPACKS_JSON, encoding='utf-8') as f:
        vanilla_bp = json.load(f)['templates']
    VANILLA_OVERRIDE_NAMES = {v['name'] for v in vanilla_bp}
    vanilla_map = {v['name']: v['mapkey'].lower() for v in vanilla_bp}

    # ---- stats ----
    objects = parse_stats_file(os.path.join(PUB, 'Stats', 'Generated', 'Data', 'Object.txt'))
    passives = parse_stats_file(os.path.join(PUB, 'Stats', 'Generated', 'Data', 'Passive.txt'))
    statuses = parse_stats_file(os.path.join(PUB, 'Stats', 'Generated', 'Data', 'Status_BOOST.txt'))
    print('stats: %d objects, %d passives, %d statuses' % (len(objects), len(passives), len(statuses)))

    # ---- RTs ----
    rts = {}
    for f in sorted(glob.glob(os.path.join(PUB, 'RootTemplates', '*.lsx'))):
        txt = read(f)
        attrs = dict()
        for m in re.finditer(r'<attribute id="([^"]+)" type="([^"]+)"(?: value="([^"]*)"| handle="([^"]*)" version="([^"]*)")', txt):
            attrs[m.group(1)] = m.group(3) if m.group(3) is not None else 'h:' + m.group(4)
        name = attrs.get('Name')
        if not name:
            err('%s: no Name' % os.path.basename(f))
            continue
        rts[name] = attrs
        mk = attrs.get('MapKey', '')
        if not os.path.basename(f).startswith(name + '_' + mk):
            err('%s: filename does not match Name_MapKey' % os.path.basename(f))
        stats = attrs.get('Stats')
        if name in VANILLA_OVERRIDE_NAMES:
            if stats != gc.VANILLA_BACKPACK_STATS:
                err('%s: vanilla backpack override has Stats %r' % (name, stats))
            if mk.lower() != vanilla_map.get(name):
                err('%s: vanilla backpack MapKey mismatch (%s)' % (name, mk))
        elif stats not in objects:
            err('%s: Stats %s not in Object.txt' % (name, stats))
        elif objects[stats].get('RootTemplate', '').lower() != mk.lower():
            err('%s: Object.txt RootTemplate mismatch (%s vs %s)' % (name, objects[stats].get('RootTemplate'), mk))
        # optional ground-appearance fields must be well-formed when present
        for a_id, pat in (('VisualTemplate', r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'),
                          ('PhysicsTemplate', r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')):
            v = attrs.get(a_id)
            if v is not None and v != '' and not re.fullmatch(pat, v):
                err('%s: %s is not a GUID (%r)' % (name, a_id, v))
        sc = attrs.get('Scale')
        if sc is not None:
            try:
                if float(sc.replace(',', '.')) <= 0:
                    err('%s: Scale must be positive (%r)' % (name, sc))
            except ValueError:
                err('%s: Scale is not a number (%r)' % (name, sc))
    print('root templates: %d' % len(rts))

    # every Object.txt entry has an RT
    for st, d in objects.items():
        if not any(a.get('Stats') == st for a in rts.values()):
            err('Object.txt %s has no RT' % st)

    # ---- atlas ----
    atlas_txt = read(os.path.join(PUB, 'GUI', 'Icons_ZCarry.lsx'))
    atlas_keys = set(re.findall(r'<attribute id="MapKey" type="FixedString" value="([^"]+)"', atlas_txt))
    print('atlas keys: %d' % len(atlas_keys))
    for name, a in rts.items():
        if name in VANILLA_OVERRIDE_NAMES:
            continue
        if a.get('Icon') not in atlas_keys:
            err('%s: icon %s not in atlas' % (name, a.get('Icon')))
    for nm, d in list(passives.items()) + list(statuses.items()):
        if d.get('Icon') not in atlas_keys:
            err('%s: icon %s not in atlas' % (nm, d.get('Icon')))

    # ---- atlas DDS + TextureBank (binds atlas UUID -> DDS; needed for inventory icons) ----
    atlas_uuid = re.search(r'id="UUID" type="FixedString" value="([^"]+)"', atlas_txt)
    atlas_uuid = atlas_uuid.group(1) if atlas_uuid else ''
    dds_path = os.path.join(PUB, 'Assets', 'Textures', 'Icons', 'Icons_ZCarry.dds')
    blob = open(dds_path, 'rb').read() if os.path.exists(dds_path) else b''
    if len(blob) != 349680 or blob[:4] != b'DDS ' or blob[84:88] != b'DXT5':
        err('atlas DDS unexpected layout (%d bytes)' % len(blob))
    tb_path = os.path.join(PUB, 'Content', 'UI', '[PAK]_UI', 'ZCarry_Icons.lsx')
    if not os.path.exists(tb_path):
        err('TextureBank lsx missing: %s' % tb_path)
    else:
        tb = read(tb_path)
        if 'id="TextureBank"' not in tb:
            err('TextureBank lsx: no TextureBank region')
        for pat, what in (
            (r'id="ID" type="FixedString" value="%s"' % re.escape(atlas_uuid), 'TextureBank ID != atlas UUID'),
            (r'id="Name" type="LSString" value="Icons_ZCarry"', 'TextureBank Name'),
            (r'id="SourceFile" type="LSString" value="Public/ZCarry/Assets/Textures/Icons/Icons_ZCarry\.dds"', 'TextureBank SourceFile'),
            (r'id="Template" type="FixedString" value="Icons_ZCarry"', 'TextureBank Template'),
        ):
            if not re.search(pat, tb):
                err('TextureBank lsx: %s' % what)
    print('atlas uuid: %s (TextureBank %s)' % (atlas_uuid, 'ok' if os.path.exists(tb_path) else 'MISSING'))

    # ---- tooltip header icons + Mods/ZCarry/GUI/metadata.lsx ----
    tip_dir = os.path.join(ROOT, 'Mods', 'ZCarry', 'GUI', 'Assets', 'Tooltips', 'ItemIcons')
    meta_lsx = os.path.join(ROOT, 'Mods', 'ZCarry', 'GUI', 'metadata.lsx')
    meta_keys = set()
    if os.path.exists(meta_lsx):
        meta_keys = set(re.findall(r'value="Assets/Tooltips/ItemIcons/([^"]+)\.png"', read(meta_lsx)))
    else:
        err('Mods/ZCarry/GUI/metadata.lsx missing')
    for key in sorted(atlas_keys):
        f = os.path.join(tip_dir, key + '.DDS')
        if not os.path.exists(f):
            err('tooltip icon missing: %s' % key)
            continue
        blob = open(f, 'rb').read()
        if len(blob) != 148 + 95 * 95 * 16 or blob[84:88] != b'DX10':
            err('tooltip icon %s has unexpected DDS layout (%d bytes)' % (key, len(blob)))
        if key not in meta_keys:
            err('tooltip icon %s not listed in metadata.lsx' % key)
    print('tooltip icons: %d (metadata %d)' % (len(atlas_keys), len(meta_keys)))

    # ---- loca ----
    keys = {}
    for lang in ('en', 'ru'):
        path = os.path.join(ROOT, 'tools', 'loca', lang + '.tsv')
        k = {}
        for line in read(path).splitlines():
            if not line or line.startswith('#'):
                continue
            key, _, val = line.partition('\t')
            if not val.strip():
                err('%s: empty value for %s' % (lang, key))
            k[key] = val
        keys[lang] = k
        print('loca %s: %d keys' % (lang, len(k)))
    for lang in ('en', 'ru'):
        k = keys[lang]
        for name, a in rts.items():
            if name in VANILLA_OVERRIDE_NAMES:
                continue
            for field in ('DisplayName', 'Description'):
                h = a.get(field, '')
                if not h.startswith('h:'):
                    err('%s: RT %s has no %s handle' % (name, field, name))
                elif h[2:] not in k:
                    err('%s: RT %s %s key %s missing in loca' % (lang, name, field, h[2:]))
        for nm, d in list(passives.items()) + list(statuses.items()):
            for field in ('DisplayName', 'Description'):
                v = d.get(field, '')
                if not v.endswith(';1'):
                    err('%s: %s has bad %s %r' % (nm, field, field, v))
                    continue
                lk = v[:-2]
                if lk not in k:
                    err('%s: %s %s key %s missing in loca' % (lang, nm, field, lk))
    if set(keys['en']) != set(keys['ru']):
        err('en/ru loca key sets differ')

    # ---- pack upgrades (OnUse; old Combine recipes removed) ----
    lua_data = read(os.path.join(ROOT, 'Mods', 'ZCarry', 'ScriptExtender', 'Lua', 'Server', 'ZCarry_Data.lua'))
    stale_combos = os.path.join(PUB, 'Stats', 'Generated', 'ItemCombos.txt')
    if os.path.exists(stale_combos):
        err('stale ItemCombos.txt present (Combine recipes removed; upgrades use OnUse)')
    vanilla_files = glob.glob(os.path.join(VANILLA_STATS, '*.txt'))
    vanilla_ok = len(vanilla_files) > 0
    vanilla_blob = ''
    for f in vanilla_files:
        vanilla_blob += read(f)
    if not vanilla_ok:
        print('note: vanilla stats not found in %s - vanilla ingredient cross-checks skipped' % VANILLA_STATS)
    our_stats = set(objects) | set(passives) | set(statuses)
    rt_by_key = {a.get('MapKey', '').lower(): n for n, a in rts.items()}
    print('upgrades: %d sources, %d routes' %
          (len(gc.UPGRADES), sum(len(r) for r in gc.UPGRADES.values())))
    if set(gc.UPGRADES) != {'VANILLA', 'T1', 'T2', 'T3', 'T4', 'T3_I', 'T4_I'}:
        err('unexpected UPGRADES source set: %s' % sorted(gc.UPGRADES))

    def check_item_stat(st, where):
        if st in our_stats:
            return
        if not vanilla_ok:
            return
        if ('"%s"' % st) not in vanilla_blob:
            err('%s: item stat %s not found in generated or vanilla stats' % (where, st))

    packs_by_key = {p['key']: p for p in gc.PACKS}

    def pack_rt(p):
        # gen_content.main() assigns the same deterministic UUID to p['rt_guid']
        return gc.guid('rt:' + p['rt']).lower()

    exp_upg = {}
    exp_marker_by_source = {}
    for skey, routes in gc.UPGRADES.items():
        marker = gc.upgrade_marker(skey)
        exp_marker_by_source[marker] = skey
        if skey == 'VANILLA':
            src_stats = [gc.VANILLA_BACKPACK_STATS]
            src_rts = [v['mapkey'].lower() for v in vanilla_bp]
        else:
            src_stats = [packs_by_key[skey]['stats']]
            src_rts = [pack_rt(packs_by_key[skey])]
        routes_exp = []
        rcounts = {}
        for r in routes:
            rcounts[r['result']] = rcounts.get(r['result'], 0) + 1
        for i, r in enumerate(routes):
            ekey = (r['result'] if rcounts[r['result']] == 1
                    else '%s_%d' % (r['result'], i + 1))
            routes_exp.append((ekey, r))
        exp_upg[skey] = dict(marker=marker, sourceStats=src_stats, sourceRt=src_rts,
                             routes=routes_exp)
        for st in src_stats:
            check_item_stat(st, skey)

    # Data.markerToUpgrade: marker -> source key
    m = re.search(r'Data\.markerToUpgrade = \{\n(.*?)\n\}', lua_data, re.S)
    m2u = (dict(re.findall(r'^\s+([A-Z0-9_]+) = "([A-Z0-9_]+)",\s*$', m.group(1), re.M))
           if m else {})
    if m2u != exp_marker_by_source:
        err('Lua Data.markerToUpgrade mismatch: %r vs expected %r' % (m2u, exp_marker_by_source))

    # Data.upgrades: source blocks (marker, sourceStats, sourceRt, need, routes, materials)
    m = re.search(r'Data\.upgrades = \{\n(.*?)\n\}\n', lua_data, re.S)
    upg_txt = m.group(1) if m else ''
    if not m:
        err('Lua data: Data.upgrades block missing')
    src_pat = re.compile(
        r'(?:^|\n)    ([A-Z][A-Z0-9_]*) = \{\n'
        r'        marker = "([^"]+)",\n'
        r'        sourceStats = \{ ([^}]*) \},\n'
        r'        sourceRt = \{\n(.*?)\n        \},\n'
        r'        need = \{ handle = "([^"]+)", fallback = ("(?:[^"\\]|\\.)*") \},\n'
        r'        routes = \{\n(.*?)\n        \},\n'
        r'    \},', re.S)
    route_pat = re.compile(
        r'\{\n'
        r'                key = "([^"]+)",\n'
        r'                result = "([^"]+)",\n'
        r'                resultRt = "([^"]+)",\n'
        r'                resultName = ("(?:[^"\\]|\\.)*"),\n'
        r'                ok = \{ handle = "([^"]+)", fallback = ("(?:[^"\\]|\\.)*") \},\n'
        r'                materials = \{\n(.*?)\n                \},\n'
        r'            \},', re.S)
    mat_pat = re.compile(r'\{ stats = \{ ([^}]*) \} \},')
    handles = []
    seen_src = set()
    for sm in src_pat.finditer(upg_txt):
        skey, marker, stats_blob, rts_blob, need_h, need_fb, routes_blob = sm.groups()
        if skey in seen_src:
            err('Lua Data.upgrades: duplicate source %s' % skey)
        seen_src.add(skey)
        exp = exp_upg.get(skey)
        if not exp:
            err('Lua Data.upgrades: unexpected source %s' % skey)
            continue
        if marker != exp['marker']:
            err('%s: marker %s != %s' % (skey, marker, exp['marker']))
        st_list = re.findall(r'"([^"]+)"', stats_blob)
        if st_list != exp['sourceStats']:
            err('%s: sourceStats %r != %r' % (skey, st_list, exp['sourceStats']))
        rt_list = re.findall(r'"([^"]+)"', rts_blob)
        if rt_list != exp['sourceRt']:
            err('%s: sourceRt mismatch (%d entries vs %d expected)' %
                (skey, len(rt_list), len(exp['sourceRt'])))
        for t in rt_list:
            if t not in rt_by_key:
                err('%s: sourceRt %s has no RT' % (skey, t))
        handles.append((skey + '.need', need_h, need_fb))
        rmatches = list(route_pat.finditer(routes_blob))
        if len(rmatches) != len(exp['routes']):
            err('%s: route count %d != expected %d' % (skey, len(rmatches), len(exp['routes'])))
        for rm, (ekey, er) in zip(rmatches, exp['routes']):
            rkey, result, result_rt, result_name, ok_h, ok_fb, mats_blob = rm.groups()
            erp = packs_by_key[er['result']]
            if rkey != ekey:
                err('%s: route key %s != %s' % (skey, rkey, ekey))
            if result != erp['stats']:
                err('%s/%s: result %s != %s' % (skey, rkey, result, erp['stats']))
            if result_rt.lower() != pack_rt(erp):
                err('%s/%s: resultRt %s != %s' % (skey, rkey, result_rt, pack_rt(erp)))
            if result not in objects:
                err('%s/%s: result %s not in Object.txt' % (skey, rkey, result))
            elif objects[result].get('RootTemplate', '').lower() != result_rt.lower():
                err('%s/%s: Object.txt RootTemplate mismatch' % (skey, rkey))
            if result_rt.lower() not in rt_by_key:
                err('%s/%s: resultRt %s has no RT' % (skey, rkey, result_rt))
            if result_name in ('""', ''):
                err('%s/%s: empty resultName' % (skey, rkey))
            handles.append(('%s/%s.ok' % (skey, rkey), ok_h, ok_fb))
            mats = [re.findall(r'"([^"]+)"', mm.group(1)) for mm in mat_pat.finditer(mats_blob)]
            exp_mats = [m['stats'] for m in er['materials']]
            if mats != exp_mats:
                err('%s/%s: materials %r != %r' % (skey, rkey, mats, exp_mats))
            for slot in mats:
                if not slot:
                    err('%s/%s: empty material slot' % (skey, rkey))
                for st in slot:
                    check_item_stat(st, '%s/%s' % (skey, rkey))
    missing = sorted(set(exp_upg) - seen_src)
    if missing:
        err('Lua Data.upgrades: missing sources %s' % missing)

    # generic upgrade messages
    m = re.search(r'Data\.upgradeMessages = \{\n(.*?)\n\}', lua_data, re.S)
    gen_msgs = {k: (h, fb) for k, h, fb in re.findall(
        r'^\s+(\w+) = \{ handle = "([^"]+)", fallback = "((?:[^"\\]|\\.)*)" \},?\s*$',
        m.group(1) if m else '', re.M)}
    if set(gen_msgs) != {'noPack', 'notEmpty', 'ambiguous'}:
        err('Lua Data.upgradeMessages keys unexpected: %s' % sorted(gen_msgs))
    for k, (h, fb) in sorted(gen_msgs.items()):
        handles.append(('upgradeMessages.' + k, h, fb))

    # every message handle/fallback must resolve in both languages
    for tag, h, fb in handles:
        if not fb:
            err('%s: empty fallback message' % tag)
        for lang in ('en', 'ru'):
            if h not in keys[lang]:
                err('%s: message handle %s missing in loca %s' % (tag, h, lang))
    all_h = set(re.findall(r'handle = "([^"]+)"', lua_data))
    unaccounted = sorted(all_h - {h for _, h, _ in handles})
    if unaccounted:
        err('Lua data: handles not covered by upgrade message checks: %s' % unaccounted)
    # upgrade markers: hidden BOOST status entries (StackId == marker)
    for marker in sorted(exp_marker_by_source):
        d = statuses.get(marker)
        if not d:
            err('upgrade marker %s missing from Status_BOOST.txt' % marker)
            continue
        if d.get('StatusType') != 'BOOST':
            err('upgrade marker %s: StatusType %r != BOOST' % (marker, d.get('StatusType')))
        if d.get('StackId') != marker:
            err('upgrade marker %s: StackId %r mismatch' % (marker, d.get('StackId')))
        flags = d.get('StatusPropertyFlags', '')
        for fl in ('DisableCombatlog', 'DisableOverhead'):
            if fl not in flags:
                err('upgrade marker %s: StatusPropertyFlags lacks %s' % (marker, fl))
    print('upgrade messages: %d handles, %d markers' % (len(handles), len(exp_marker_by_source)))

    # ---- Lua data vs stats ----
    lua_data = read(os.path.join(ROOT, 'Mods', 'ZCarry', 'ScriptExtender', 'Lua', 'Server', 'ZCarry_Data.lua'))
    for p in re.findall(r'passive = "([^"]+)"', lua_data):
        if p not in passives:
            err('Lua data references unknown passive %s' % p)
    for st in re.findall(r'stats = "([^"]+)"', lua_data):
        if st not in objects:
            err('Lua data references unknown pack stats %s' % st)
    for m in re.findall(r'marker = "([^"]+)"', lua_data):
        if m not in statuses:
            err('Lua data references unknown marker %s' % m)
    for rt in re.findall(r'rt = "([^"]+)"', lua_data):
        if not any(a.get('MapKey', '').lower() == rt.lower() for a in rts.values()):
            err('Lua data references unknown essence RT %s' % rt)
    for x in re.findall(r'^\s+"(ZC_[A-Z0-9_]+)",$', lua_data, re.M):
        if x not in passives:
            err('Lua allPassives references unknown passive %s' % x)
    m = re.search(r'Data\.dynamicTemplate = "([^"]+)"', lua_data)
    if not m or m.group(1) not in passives:
        err('Lua data: dynamicTemplate missing/unknown')
    elif 'Boosts' in passives[m.group(1)] or passives[m.group(1)].get('Properties') != 'IsHidden':
        err('template passive %s must be hidden and have no static Boosts' % m.group(1))
    for nm, d in passives.items():
        if nm.startswith('ZC_ESS_') and 'Boosts' in d:
            err('static essence passive %s must not carry Boosts (flat kg handled dynamically)' % nm)
    ess_entries = re.findall(
        r'^\s+([A-Z]+) = \{ passive = "(ZC_ESS_[A-Z]+)", marker = "(ZC_MARK_[A-Z]+)", '
        r'flat = (\d+), rt = "([0-9a-f-]+)" \},$', lua_data, re.M)
    if len(ess_entries) != 6:
        err('Lua data: expected 6 essence entries (passive/marker/flat/rt), got %d' % len(ess_entries))
    ess_keys = {e[0] for e in ess_entries}
    mass_keys = re.findall(r'\{ key = "([A-Z]+)", minLevel = \d+, chance = [0-9.]+ \},', lua_data)
    if not mass_keys:
        err('Lua data: Data.massDrops is empty')
    for k in mass_keys:
        if k not in ess_keys:
            err('Lua data: massDrops key %s has no essence entry' % k)
    boss_keys = set(re.findall(r'\["[0-9a-f-]{36}"\] = \{ key = "([A-Z]+)", rt = "[0-9a-f-]+" \},', lua_data))
    if len(boss_keys) != 4:
        err('Lua data: expected 4 one-time boss drops, got %d' % len(boss_keys))
    for e in ess_entries:
        if e[0] in mass_keys and e[0] in boss_keys:
            err('Lua data: %s is both a mass drop and a boss drop' % e[0])
    print('lua essences: %d, boss drops: %d, mass drops: %d' %
          (len(ess_entries), len(boss_keys), len(mass_keys)))

    # ---- RT OnUsePeaceActions: essence + upgrade markers ----
    import xml.etree.ElementTree as ET

    def onuse_actions(txt):
        """[(ActionType, StatsId, Consume)] parsed from every OnUsePeaceActions
        node (one entry per Action child, in document order)."""
        out = []
        root = ET.fromstring(txt)
        for oup in root.iter('node'):
            if oup.attrib.get('id') != 'OnUsePeaceActions':
                continue
            for ch in oup.findall('children'):
                for act in ch.findall('node'):
                    if act.attrib.get('id') != 'Action':
                        continue
                    at = st = co = None
                    for sub in act.iter('attribute'):
                        sid = sub.attrib.get('id')
                        if sid == 'ActionType': at = sub.attrib.get('value')
                        elif sid == 'StatsId': st = sub.attrib.get('value')
                        elif sid == 'Consume': co = sub.attrib.get('value')
                    out.append((at, st, co))
        return out

    src_marker_by_stats = {}
    for skey in gc.UPGRADES:
        if skey == 'VANILLA':
            src_marker_by_stats[gc.VANILLA_BACKPACK_STATS] = gc.upgrade_marker(skey)
        else:
            src_marker_by_stats[packs_by_key[skey]['stats']] = gc.upgrade_marker(skey)
    ess_marker_by_stats = {e['stats']: e['marker'] for e in gc.ESSENCES}

    for name, a in sorted(rts.items()):
        f = os.path.join(PUB, 'RootTemplates', '%s_%s.lsx' % (name, a.get('MapKey')))
        if not os.path.exists(f):
            err('%s: RT file missing: %s' % (name, os.path.basename(f)))
            continue
        txt = read(f)
        acts = onuse_actions(txt)
        stats = a.get('Stats')
        if name in VANILLA_OVERRIDE_NAMES:
            exp = [('1', None, None), ('7', gc.upgrade_marker('VANILLA'), 'False')]
            if acts != exp:
                err('%s: vanilla override OnUse actions %r != %r' % (name, acts, exp))
            if 'value="%s"' % gc.VANILLA_BACKPACK_STATS not in txt:
                err('%s: vanilla override no longer references %s' % (name, gc.VANILLA_BACKPACK_STATS))
            if len(re.findall(r'<node id="GameObjects">', txt)) != 1:
                err('%s: vanilla override must contain exactly one GameObjects node' % name)
        elif stats in ess_marker_by_stats:
            exp = [('7', ess_marker_by_stats[stats], 'True')]
            if acts != exp:
                err('%s: essence OnUse actions %r != %r' % (name, acts, exp))
        elif stats in src_marker_by_stats:
            exp = [('7', src_marker_by_stats[stats], 'False')]
            if acts != exp:
                err('%s: upgrade source OnUse actions %r != %r' % (name, acts, exp))
        elif stats in {p['stats'] for p in gc.PACKS}:
            if acts:
                err('%s: non-source pack must have no OnUse actions, got %r' % (name, acts))
        else:
            err('%s: RT with unexpected Stats %r (not an essence or pack)' % (name, stats))
    print('RT OnUse checks: %d RTs (%d vanilla overrides)' %
          (len(rts), len(VANILLA_OVERRIDE_NAMES)))

    # ---- ground models: VisualBank / MaterialBank / TextureBank -------------
    check_ground_banks(rts)

    print()
    if errors:
        print('VALIDATION FAILED: %d error(s)' % len(errors))
        sys.exit(1)
    print('VALIDATION OK')


if __name__ == '__main__':
    main()
