#!/usr/bin/env python3
"""Publish the per-version GitHub releases from the zips in out/release.

    cd out/release && python3 ../../tools/github_release.py [--dry | --update]

Each zip is xenosphere-<ams>[-hoc-<tag>][-tinfoil].zip (an atmosphere/ folder with
atmosphere/xenosphere.txt = BUILD.txt). Without options it creates a release per
Atmosphère version (tag = the version, title with the firmware it supports up to);
--update attaches zips a release lacks and rewrites every release's notes.
"""
import glob, hashlib, os, subprocess, sys
FW = {'1.9.1': '20.1.0', '1.9.2': '20.2.0', '1.9.3': '20.3.0', '1.9.4': '20.4.0', '1.9.5': '20.5.0',
      '1.10.0-prerelease': '21.0.0', '1.10.1': '21.1.0', '1.10.2': '21.2.0',
      '1.11.0': '22.0.0', '1.11.1': '22.1.0', '1.11.2': '22.5.0',
      '1.12.0': '23.0.0', '1.12.1': '23.0.0', '1.12.2': '23.5.0'}
# Used on hardware so far (the notes say so; the rest say they are not tested yet).
HW_USED = {'1.12.2': 'Used on hardware with Vista.'}
# What changed in a rebuild (shown first in the notes).
CHANGES = {'1.12.2': ('**Fixed (December 1, 2026):** Autorun\'s patch no longer raises the kernel\'s thread limit for the whole console. '
                      'That took memory the system needs, and on some setups (firmware 22.x with several sysmodules) Atmosphère stopped at boot '
                      'with error 2001-0132 in `am`. If you installed 1.12.2 before, install it again.\n\n'
                      '**Known issue:** the Horizon-OC zip doesn\'t boot on at least one Erista (V1) Switch on firmware 23.5.0 (it stays on a green screen). '
                      'Take `xenosphere-1.12.2.zip` there; Vista doesn\'t need Horizon-OC.\n\n')}
NO_HOC = {'1.12.0': 'Horizon-OC skipped Atmosphère 1.12.0 (it went from 2.5.1, for 1.11.2, to 2.6.0-rel, for 1.12.1).'}
def zips_for(v):
    return sorted(z for z in glob.glob('xenosphere-*.zip')
                  if z[len('xenosphere-'):].removesuffix('.zip').removesuffix('-tinfoil').split('-hoc-')[0] == v)
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def notes(v, zips):
    fw = FW[v]
    rows = []
    # The standard zip first (the one most people want), then Tinfoil, then Horizon-OC.
    zips = sorted(zips, key=lambda z: ('-hoc-' in z, 'tinfoil' in z))
    for z in zips:
        hoc = z.split('-hoc-')[1].removesuffix('.zip').removesuffix('-tinfoil') if '-hoc-' in z else 'none'
        rows.append(f'| `{z}` | {hoc} | {"yes" if "tinfoil" in z else "no"} |')
    has_hoc = any('-hoc-' in z for z in zips)
    if not has_hoc:
        why = NO_HOC.get(v, 'Horizon-OC\'s first release (0.26) is from January 2026, after this Atmosphère.' if v.startswith(('1.9.', '1.10.0', '1.10.1')) else '')
        hoc_line = f'There is no Horizon-OC for this version: {why}'
    else:
        plain = [z for z in zips if '-hoc-' not in z and 'tinfoil' not in z]
        hoc_line = (f'Vista doesn\'t need Horizon-OC: take `{plain[0]}` unless you overclock with Horizon-OC.' if plain else
                    'Not using Horizon-OC? Leave out `atmosphere/kips/hoc.kip`: `package3` carries the changed stock Loader too.')
    tinfoil_line = ('\n\nThe Tinfoil zip is the same build except that the kernel no longer writes each thread\'s CPU time into its TLS, '
                    'as in Atmosphere-Tinfoil-Patched.') if any('tinfoil' in z for z in zips) else ''
    n = 8 if v.startswith('1.12.') else 6
    layouts = 'the Vita (`vita32*`), 3DS (`ctr32*`) and big 32-bit heap (`big32*`) layouts' + (', and Autorun\'s low window' if v.startswith('1.12.') else '')
    libnx = '\nlibnx of the day with libnx\'s change for devkitA64 r29.1\'s newlib lock (a70e0f01, 7644c9b2).' if v.startswith(('1.9.', '1.10.')) else ''
    sums = '\n'.join(f'{sha(z)}  {z}' for z in zips)
    tested = HW_USED.get(v, 'Not tested on hardware yet.')
    news = CHANGES.get(v, '')
    autorun_note = (', except that Autorun\'s patch also raises the kernel\'s thread limit for the whole console' if v in ('1.12.0', '1.12.1') else '')
    return f'''{news}Xenosphere for **Atmosphère {v}**, firmware up to **{fw}**: Atmosphère, extended, for [Vista](https://github.com/aks796/Vista) (PS Vita), a 3DS port in progress, [Autorun](https://github.com/autorunhq/autorun) (Windows) and [android32](https://github.com/aks796/android32) ports.

**Not sure this is the one?** [aks796.github.io/xenosphere](https://aks796.github.io/xenosphere/) finds it from the version line in System Settings › System (the number after `AMS`).

**{tested}** Keep a copy of your `atmosphere/package3`, `atmosphere/mesosphere.bin` and `atmosphere/kips` before installing.

| Zip | Horizon-OC | Tinfoil |
| --- | --- | --- |
{chr(10).join(rows)}

{hoc_line}{tinfoil_line}

**Installing:** extract the zip to the root of the SD card, merging the `atmosphere` folder, and restart. Copy with a card reader or Hekate's USB mode (Tools › USB Tools › SD Card), not DBI or another MTP app: an MTP copy can leave the old `package3` in place without an error. On a pack such as HATS, install it over the pack (again after each pack update), and take a zip without `-tinfoil` unless you used a Tinfoil-patched Atmosphère. Hekate: keep `fss0=atmosphere/package3` (or `pkg3=`), no `kernel=` line, and `kip1=atmosphere/kips/hoc.kip` for Horizon-OC. Fusee: nothing to change. If Autorun's Quick setup runs again, copy `atmosphere/mesosphere.bin` back.

Built from the official [Atmosphère {v}](https://github.com/Atmosphere-NX/Atmosphere/releases/tag/{v}) with {n} patches: {layouts}; each applies only to programs with those names{autorun_note}. Everything else in `package3` is the official release's.{libnx} The README says what each change does; `atmosphere/xenosphere.txt` in the zip lists what went into the build.

```
{sums}
```
'''
order = list(FW)
for v in order:
    zips = zips_for(v)
    if not zips:
        sys.exit(f'no zips for {v}')
    body = f'notes-{v}.md'
    open(body, 'w').write(notes(v, zips))
    if '--dry' in sys.argv:
        print(v, zips); continue
    if '--update' in sys.argv:
        have = subprocess.run(['gh', 'release', 'view', v, '--repo', 'aks796/xenosphere', '--json', 'assets', '--jq', '.assets[].name'],
                              capture_output=True, text=True, check=True).stdout.split()
        new = [z for z in zips if z not in have]
        if new:
            subprocess.run(['gh', 'release', 'upload', v, '--repo', 'aks796/xenosphere', *new], check=True)
        subprocess.run(['gh', 'release', 'edit', v, '--repo', 'aks796/xenosphere', '--notes-file', body], check=True, capture_output=True)
        print('updated', v, 'added', new)
        continue
    subprocess.run(['gh', 'release', 'create', v, '--repo', 'aks796/xenosphere', '--target', 'main', '--prerelease',
                    '--title', f'Xenosphere {v} (firmware up to {FW[v]})', '--notes-file', body, *zips], check=True)
    print('released', v)
