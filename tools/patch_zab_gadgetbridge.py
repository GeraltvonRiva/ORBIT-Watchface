#!/usr/bin/env python3
"""Patch a zeus-built .zab so Gadgetbridge can install it.

Current zeus-cli emits a manifest.json whose zpk platforms are keyed only by
screenType/screenResolution/cpuPlatform, without a deviceSource. Gadgetbridge
requires a deviceSource on each platform entry to select the zpk for the
connected watch, otherwise it rejects the file as incompatible. This script
duplicates each platform entry with the deviceSource values of the Amazfit
Bip 6 and rewrites the .zab.
"""
import glob
import json
import os
import shutil
import sys
import zipfile

BIP6_DEVICE_SOURCES = [9765120, 9765121, 10158337]


def main():
    zabs = glob.glob('dist/*.zab')
    if not zabs:
        sys.exit('ERROR: no .zab found in dist/')
    zab_path = zabs[0]
    work = 'zabwork'
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    with zipfile.ZipFile(zab_path) as zf:
        zf.extractall(work)
    print('zab entries:', sorted(os.listdir(work)))

    manifest_path = os.path.join(work, 'manifest.json')
    with open(manifest_path, encoding='utf-8') as fh:
        manifest = json.load(fh)

    for zpk in manifest.get('zpks', []):
        new_platforms = []
        for platform in zpk.get('platforms', []):
            if 'deviceSource' in platform:
                new_platforms.append(platform)
                continue
            for source in BIP6_DEVICE_SOURCES:
                patched = dict(platform)
                patched['deviceSource'] = source
                new_platforms.append(patched)
        zpk['platforms'] = new_platforms

    with open(manifest_path, 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, separators=(',', ':'))
    print('patched platforms:', json.dumps(manifest['zpks'][0]['platforms']))

    zpk_files = [n for n in os.listdir(work) if n.endswith('.zpk')]
    if not zpk_files:
        sys.exit('ERROR: the .zab contains no zpk')
    with zipfile.ZipFile(os.path.join(work, zpk_files[0])) as zf:
        names = zf.namelist()
    with open('zpk-entries.log', 'w', encoding='utf-8') as fh:
        fh.write(os.linesep.join(names))
    print('zpk entries:', names)
    if 'device.zip' not in names:
        sys.exit('ERROR: the zpk has no device.zip, Gadgetbridge cannot install it')

    tmp_path = zab_path + '.tmp'
    with zipfile.ZipFile(tmp_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(work):
            for name in files:
                full = os.path.join(root, name)
                zf.write(full, os.path.relpath(full, work))
    os.replace(tmp_path, zab_path)
    print('rewrote', zab_path, 'with Bip 6 deviceSources')


if __name__ == '__main__':
    main()
