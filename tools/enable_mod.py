#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Add (or refresh) ZCarry in the BG3 modsettings.lsx load order.

Creates a timestamped backup next to modsettings.lsx before changing it.
Usage: python tools/enable_mod.py [--disable]
"""
import os
import re
import sys
import shutil
import time
import xml.etree.ElementTree as ET

MODSETTINGS = os.path.join(
    os.environ.get('LOCALAPPDATA', r'C:\Users\Zarj\AppData\Local'),
    "Larian Studios", "Baldur's Gate 3", "PlayerProfiles", "Public", "modsettings.lsx")

MOD_UUID = '14f1ac3a-72b7-4874-8030-b86f55b2f11f'
MOD_FOLDER = 'ZCarry'
MOD_NAME = 'ZCarry'
MOD_VERSION64 = '216172782113783812'

ENTRY_TMPL = '''                        <node id="ModuleShortDesc">
                            <attribute id="Folder" type="LSString" value="{folder}"/>
                            <attribute id="MD5" type="LSString" value=""/>
                            <attribute id="Name" type="LSString" value="{name}"/>
                            <attribute id="PublishHandle" type="uint64" value="0"/>
                            <attribute id="UUID" type="guid" value="{uuid}"/>
                            <attribute id="Version64" type="int64" value="{version}"/>
                        </node>
'''


def main():
    disable = '--disable' in sys.argv
    with open(MODSETTINGS, encoding='utf-8') as f:
        text = f.read()

    # sanity: parseable
    ET.fromstring(text)

    # remove existing ZCarry entries (match on our UUID)
    pattern = re.compile(
        r'[ \t]*<node id="ModuleShortDesc">\s*'
        r'(?:(?!</node>).)*?<attribute id="UUID" type="guid" value="' + MOD_UUID + r'"/>'
        r'(?:(?!</node>).)*?</node>\r?\n?', re.S)
    cleaned, n_removed = pattern.subn('', text)
    print('existing ZCarry entries removed:', n_removed)

    if not disable:
        entry = ENTRY_TMPL.format(folder=MOD_FOLDER, name=MOD_NAME, uuid=MOD_UUID, version=MOD_VERSION64)
        # insert before the closing </children> of <node id="Mods">
        m = re.search(r'(<node id="Mods">\s*<children>\s*)(.*?)(\s*</children>\s*</node>)', cleaned, re.S)
        if not m:
            raise SystemExit('cannot locate Mods/children block in modsettings.lsx')
        body = m.group(2)
        if not body.endswith('\n'):
            body += '\n'
        cleaned = cleaned[:m.start(2)] + body + entry + cleaned[m.start(3):]

    ET.fromstring(cleaned)

    if cleaned == text:
        print('modsettings.lsx unchanged')
        return
    bak = MODSETTINGS + '.bak_ZCarry_' + time.strftime('%Y%m%d_%H%M%S')
    shutil.copy2(MODSETTINGS, bak)
    print('backup ->', bak)
    with open(MODSETTINGS, 'w', encoding='utf-8', newline='\n') as f:
        f.write(cleaned)
    print('modsettings.lsx updated (%s)' % ('disabled' if disable else 'enabled'))


if __name__ == '__main__':
    main()
