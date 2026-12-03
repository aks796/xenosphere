#!/usr/bin/env python3
"""Publish the per-version GitHub releases from the zips in out/release.

    cd out/release && python3 ../../tools/github_release.py [--dry | --update]

Each zip is xenosphere-<ams>[-nexus-<nx>][-hoc-<tag>][-40mb][-tinfoil].zip (an
atmosphere/ folder with atmosphere/xenosphere.txt = BUILD.txt; the -nexus- ones come
from tools/make_nexus.py). Without options it creates a release per Atmosphère
version (tag = the version, title with the firmware it supports up to); --update
attaches zips a release lacks, replaces those whose SHA-256 differs from the
attached one (a rebuild), and rewrites every release's notes.
"""
import glob, hashlib, json, os, re, subprocess, sys
FW = {'1.9.1': '20.1.0', '1.9.2': '20.2.0', '1.9.3': '20.3.0', '1.9.4': '20.4.0', '1.9.5': '20.5.0',
      '1.10.0-prerelease': '21.0.0', '1.10.1': '21.1.0', '1.10.2': '21.2.0',
      '1.11.0': '22.0.0', '1.11.1': '22.1.0', '1.11.2': '22.5.0',
      '1.12.0': '23.0.0', '1.12.1': '23.0.0', '1.12.2': '23.5.0'}
# Used on hardware so far (the notes say so; the rest say they are not tested yet).
HW_USED = {'1.12.2': 'Used on hardware with Vista.'}
# What changed in a rebuild (shown first in the notes).
_THREAD = ('**Fixed (December 1, 2026):** Autorun\'s patch no longer raises the kernel\'s thread limit for the whole console. '
           'That took memory the system needs, and on some setups (firmware 22.x with several sysmodules) Atmosphère stopped at boot '
           'with error 2001-0132 (in `am` or `hid`). If you installed this release before, install it again.\n\n')
def _hoc_fix(tag):
    return (f'**Fixed (December 1, 2026):** the Horizon-OC zip\'s `hoc.kip` is now built from the code Horizon-OC {tag} was released from. '
            'Before, it came from Horizon-OC\'s 3.0.0 development code (kip version 300), so Horizon-OC kept saying the KIP had been updated '
            'and never applied your overclock or undervolt settings. If you use the Horizon-OC zip, install it again.\n\n')
_STANDARD = '**New (December 1, 2026):** a standard zip, without Horizon-OC: the one Vista needs.\n\n'
_E40 = ('**New (December 1, 2026):** `-40mb` zips, for setups whose own kernel gave sysmodules 40 MB on emuMMC '
        '(UltraNX, Memory Kit\'s stripped kernel): see below.\n\n')
_NEXUS = '**New (December 1, 2026):** zips for Nexus USB HATS NX3, which go beside its own Atmosphère: see below.\n\n'
CHANGES = {
    '1.12.2': _THREAD + _hoc_fix('2.6.1') + _E40 + _NEXUS +
              '**Known issue:** the earlier Horizon-OC zip didn\'t boot on at least one Erista (V1) Switch on firmware 23.5.0 (a green screen); '
              'it may have come from that development code, and the new one hasn\'t been tried on Erista yet. '
              'Vista doesn\'t need Horizon-OC: `xenosphere-1.12.2.zip` is enough.\n\n',
    '1.12.1': '**New (December 3, 2026):** `-40mb` zips, for setups whose own kernel gave sysmodules 40 MB on emuMMC '
              '(UltraNX, Memory Kit\'s stripped kernel, Atmosphère+) on firmware older than 23.0.0: see below.\n\n' + _THREAD + _STANDARD,
    '1.12.0': _THREAD,
    '1.11.2': _hoc_fix('2.5.1') + _STANDARD + _E40,
    '1.11.1': _STANDARD,
}
NO_HOC = {'1.12.0': 'Horizon-OC skipped Atmosphère 1.12.0 (it went from 2.5.1, for 1.11.2, to 2.6.0-rel, for 1.12.1).'}
ZIP = re.compile(r'xenosphere-(?P<v>\d+\.\d+\.\d+(?:-prerelease)?)(?:-nexus-(?P<nx>nx\d+))?(?:-hoc-(?P<hoc>[\w.\-]+?))?(?P<e40>-40mb)?(?P<tin>-tinfoil)?\.zip')
def zips_for(v):
    return sorted(z for z in glob.glob('xenosphere-*.zip') if (m := ZIP.fullmatch(z)) and m['v'] == v)
def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def notes(v, zips):
    fw = FW[v]
    rows = []
    nexus = sorted((z for z in zips if ZIP.fullmatch(z)['nx']), key=lambda z: '-hoc-' in z)
    all_zips = zips
    # The standard zip first (the one most people want), then Tinfoil, then Horizon-OC.
    zips = sorted((z for z in zips if z not in nexus), key=lambda z: ('-hoc-' in z, '-40mb' in z, 'tinfoil' in z))
    for z in zips:
        hoc = z.split('-hoc-')[1].removesuffix('.zip').removesuffix('-tinfoil').removesuffix('-40mb') if '-hoc-' in z else 'none'
        rows.append(f'| `{z}` | {hoc} | {"yes" if "tinfoil" in z else "no"} | {"yes" if "-40mb" in z else "no"} |')
    has_hoc = any('-hoc-' in z for z in zips)
    if not has_hoc:
        why = NO_HOC.get(v, 'Horizon-OC\'s first release (0.26) is from January 2026, after this Atmosphère.' if v.startswith(('1.9.', '1.10.0', '1.10.1')) else '')
        hoc_line = f'There is no Horizon-OC for this version: {why}'
    else:
        plain = [z for z in zips if '-hoc-' not in z and 'tinfoil' not in z and '-40mb' not in z]
        hoc_line = (f'Vista doesn\'t need Horizon-OC: take `{plain[0]}` unless you overclock with Horizon-OC.' if plain else
                    'Not using Horizon-OC? Leave out `atmosphere/kips/hoc.kip`: `package3` carries the changed stock Loader too.')
    tinfoil_line = ('\n\nThe Tinfoil zip is the same build except that the kernel no longer writes each thread\'s CPU time into its TLS, '
                    'as in Atmosphere-Tinfoil-Patched.') if any('tinfoil' in z for z in zips) else ''
    emummc_line = ('\n\nThe `-40mb` zip is for setups whose own kernel gives sysmodules 40 MB on emuMMC on every firmware, such as UltraNX '
                   'or Memory Kit\'s stripped kernel (official Atmosphère gives 7 MB on 21.x-22.x and 14 MB on 20.x): it does the same, so '
                   'their sysmodules still start. With it, the web browser doesn\'t run on emuMMC. sysMMC is unchanged.'
                   + (' On firmware 23.0.0 and newer Atmosphère already gives 40 MB, so there the two zips act the same.' if v.startswith('1.12.') else '')
                   + ' The change is the one a tester used on hardware with Xenosphere 1.11.2.') if any('-40mb' in z for z in zips) else ''
    n = 8 if v.startswith('1.12.') else 6
    layouts = 'the Vita (`vita32*`), 3DS (`ctr32*`) and big 32-bit heap (`big32*`) layouts' + (', and Autorun\'s low window' if v.startswith('1.12.') else '')
    libnx = '\nlibnx of the day with libnx\'s change for devkitA64 r29.1\'s newlib lock (a70e0f01, 7644c9b2).' if v.startswith(('1.9.', '1.10.')) else ''
    sums = '\n'.join(f'{sha(z)}  {z}' for z in sorted(all_zips))
    nexus_line = ''
    if nexus:
        nx = ZIP.fullmatch(nexus[0])['nx'].upper()
        kinds = ', '.join(f'`{z}` ({"Horizon-OC " + ZIP.fullmatch(z)["hoc"] + " packs" if ZIP.fullmatch(z)["hoc"] else "Standard No-HOC pack"})' for z in nexus)
        nexus_line = (f'\n\n**Nexus USB HATS {nx}:** {kinds}. Nexus has its own Atmosphère, whose `package3` carries its USB support, '
                      'so these go beside it instead: Xenosphere\'s kernel and Loader, and Nexus\'s own `nexus-loader.kip` (which starts games and homebrew) '
                      'rebuilt from [Nexus\'s source](https://github.com/TR4UNEXUS/Nexus-Atmosphere) with Xenosphere\'s Loader change. '
                      f'They fit Nexus {nx} only. Keep Nexus\'s `package3`, and in each Hekate entry with `kip1=atmosphere/kips/nexus-loader.kip` add '
                      '`kernel=atmosphere/mesosphere.bin` (and `kip1=atmosphere/kips/xenosphere-loader.kip` for the No-HOC pack). '
                      '`atmosphere/xenosphere.txt` in each zip has the steps. Not tested on hardware yet.')
    tested = HW_USED.get(v, 'Not tested on hardware yet.')
    news = CHANGES.get(v, '')
    autorun_note = ''  # Autorun's console-wide thread limit is left out of every 1.12.x release (December 1, 2026)
    return f'''{news}Xenosphere for **Atmosphère {v}**, firmware up to **{fw}**: Atmosphère, extended, for [Vista](https://github.com/aks796/Vista) (PS Vita), a 3DS port in progress, [Autorun](https://github.com/autorunhq/autorun) (Windows) and [android32](https://github.com/aks796/android32) ports.

**Not sure this is the one?** [aks796.github.io/xenosphere](https://aks796.github.io/xenosphere/) finds it from the version line in System Settings › System (the number after `AMS`).

**{tested}** Before installing, copy your `atmosphere/package3` (and `atmosphere/mesosphere.bin` and `atmosphere/kips/hoc.kip`, if you have them) into a `xenosphere-backup` folder at the root of the SD card. To go back, copy them back, and delete `atmosphere/mesosphere.bin` if you had none before.

| Zip | Horizon-OC | Tinfoil | 40 MB on emuMMC |
| --- | --- | --- | --- |
{chr(10).join(rows)}

{hoc_line}{tinfoil_line}{emummc_line}{nexus_line}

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
        assets = json.loads(subprocess.run(['gh', 'api', f'repos/aks796/xenosphere/releases/tags/{v}'],
                                           capture_output=True, text=True, check=True).stdout)['assets']
        have = {a['name']: (a.get('digest') or '').removeprefix('sha256:') for a in assets}
        new = [z for z in zips if z not in have]
        rebuilt = [z for z in zips if z in have and have[z] != sha(z)]
        if new:
            subprocess.run(['gh', 'release', 'upload', v, '--repo', 'aks796/xenosphere', *new], check=True)
        if rebuilt:
            subprocess.run(['gh', 'release', 'upload', v, '--repo', 'aks796/xenosphere', '--clobber', *rebuilt], check=True)
        subprocess.run(['gh', 'release', 'edit', v, '--repo', 'aks796/xenosphere', '--notes-file', body], check=True, capture_output=True)
        print('updated', v, 'added', new, 'replaced', rebuilt)
        continue
    subprocess.run(['gh', 'release', 'create', v, '--repo', 'aks796/xenosphere', '--target', 'main', '--prerelease',
                    '--title', f'Xenosphere {v} (firmware up to {FW[v]})', '--notes-file', body, *zips], check=True)
    print('released', v)
