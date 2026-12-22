#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build ZCarry.pak.

Usage:
  python tools/build.py              # regenerate content + build dist/ZCarry.pak
  python tools/build.py --no-gen     # skip tools/gen_content.py
  python tools/build.py --models     # run tools/build_models.py first (packs with new assets)
  python tools/build.py --install    # also copy dist/ZCarry.pak to BG3 Mods dir
"""
import os
import sys
import shutil
import subprocess
import glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCALAPPDATA = os.environ.get('LOCALAPPDATA', r'C:\Users\Zarj\AppData\Local')
MODS_DIR = os.path.join(LOCALAPPDATA, "Larian Studios", "Baldur's Gate 3", "Mods")
PAKTOOL = os.path.join(ROOT, 'tools', 'PakTool', 'bin', 'Release', 'net8.0', 'PakTool.dll')
BUILD = os.path.join(ROOT, 'build')
PAKROOT = os.path.join(BUILD, 'pakroot')
DIST = os.path.join(ROOT, 'dist')
PAK_OUT = os.path.join(DIST, 'ZCarry.pak')


def run(cmd, **kw):
    print('>', ' '.join(os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd)))
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', **kw)
    out = (r.stdout or '').strip()
    err = (r.stderr or '').strip()
    if out:
        print(out)
    if r.returncode != 0:
        if err:
            print(err, file=sys.stderr)
        raise SystemExit('FAILED (%d): %s' % (r.returncode, ' '.join(cmd)))
    return out


def pak(*args):
    return run(['dotnet', PAKTOOL] + list(args))


def copy_tree_clean(src, dst, exts=None):
    for base, dirs, files in os.walk(src):
        rel = os.path.relpath(base, src)
        target = os.path.join(dst, rel) if rel != '.' else dst
        os.makedirs(target, exist_ok=True)
        for fn in files:
            if exts is not None and os.path.splitext(fn)[1].lower() not in exts:
                continue
            if fn.lower().endswith(('.bak', '.tmp', '.log')) or fn.startswith('.'):
                continue
            shutil.copy2(os.path.join(base, fn), os.path.join(target, fn))


def main():
    args = sys.argv[1:]
    if '--models' in args or '--models-force' in args:
        mcmd = [sys.executable, os.path.join(ROOT, 'tools', 'build_models.py')]
        if '--models-force' in args:
            mcmd.append('--force')
        run(mcmd)

    if '--no-gen' not in args:
        run([sys.executable, os.path.join(ROOT, 'tools', 'gen_content.py')])

    if os.path.isdir(PAKROOT):
        shutil.rmtree(PAKROOT)
    os.makedirs(PAKROOT, exist_ok=True)
    os.makedirs(DIST, exist_ok=True)

    src_mod = os.path.join(ROOT, 'Mods', 'ZCarry')
    src_pub = os.path.join(ROOT, 'Public', 'ZCarry')

    # Mods/ZCarry: meta.lsx + ScriptExtender (Config.json, Lua/**) + GUI tooltip icons/metadata
    copy_tree_clean(src_mod, os.path.join(PAKROOT, 'Mods', 'ZCarry'))
    meta_lsx = os.path.join(PAKROOT, 'Mods', 'ZCarry', 'GUI', 'metadata.lsx')
    if os.path.exists(meta_lsx):
        pak('lsx2lsf', meta_lsx, os.path.join(PAKROOT, 'Mods', 'ZCarry', 'GUI', 'metadata.lsf'))
        os.remove(meta_lsx)
        print('  Mods/ZCarry/GUI/metadata.lsf')

    # Public/ZCarry: GUI, Assets, Stats, Content
    for sub in ('GUI', 'Assets', 'Stats', 'Content'):
        s = os.path.join(src_pub, sub)
        if os.path.isdir(s):
            copy_tree_clean(s, os.path.join(PAKROOT, 'Public', 'ZCarry', sub))

    # Content/**: every lsx (TextureBank, VisualBank, MaterialBank, ...) -> lsf;
    # only lsf goes into the pak. os.walk handles the bracketed [PAK]_* dirs.
    content_root = os.path.join(PAKROOT, 'Public', 'ZCarry', 'Content')
    n_content = 0
    if os.path.isdir(content_root):
        for base, dirs, files in os.walk(content_root):
            for fn in sorted(files):
                if fn.lower().endswith('.lsx'):
                    p = os.path.join(base, fn)
                    base_name = os.path.splitext(fn)[0]
                    pak('lsx2lsf', p, os.path.join(base, base_name + '.lsf'))
                    os.remove(p)
                    n_content += 1
                    print('  Content: %s.lsf' % base_name)
    print('  Content banks: %d lsf' % n_content)

    # Generated/**: custom GR2 models + DDS textures referenced by the banks
    gen_root = os.path.join(ROOT, 'Generated')
    if os.path.isdir(gen_root):
        copy_tree_clean(gen_root, os.path.join(PAKROOT, 'Generated'))
        n_gen = sum(len(files) for _, _, files in os.walk(os.path.join(PAKROOT, 'Generated')))
        print('  Generated: %d files' % n_gen)

    # RootTemplates: lsx -> lsf (only lsf goes into the pak)
    rt_src = os.path.join(src_pub, 'RootTemplates')
    rt_dst = os.path.join(PAKROOT, 'Public', 'ZCarry', 'RootTemplates')
    os.makedirs(rt_dst, exist_ok=True)
    lsx_list = sorted(glob.glob(os.path.join(rt_src, '*.lsx')))
    for lsx in lsx_list:
        base = os.path.splitext(os.path.basename(lsx))[0]
        pak('lsx2lsf', lsx, os.path.join(rt_dst, base + '.lsf'))
    print('  RootTemplates: %d lsf' % len(lsx_list))

    # Localization
    for lang, folder in (('en', 'English'), ('ru', 'Russian')):
        tsv = os.path.join(ROOT, 'tools', 'loca', lang + '.tsv')
        loca = os.path.join(PAKROOT, 'Localization', folder, 'ZCarry.loca')
        pak('loca-build', tsv, loca)

    # Pack
    if os.path.exists(PAK_OUT):
        os.remove(PAK_OUT)
    pak('pack', PAKROOT, PAK_OUT)
    print('  pak size: %.1f KB' % (os.path.getsize(PAK_OUT) / 1024.0))

    # Sanity: list entries
    listing = pak('list', PAK_OUT)
    entries = [ln.strip() for ln in listing.splitlines() if ln.strip() and not ln.strip().startswith('#')]
    print('  pak entries: %d' % len(entries))
    for ln in entries:
        print('   ', ln)

    if '--install' in args:
        os.makedirs(MODS_DIR, exist_ok=True)
        dst = os.path.join(MODS_DIR, 'ZCarry.pak')
        shutil.copy2(PAK_OUT, dst)
        print('  installed ->', dst)


if __name__ == '__main__':
    main()
