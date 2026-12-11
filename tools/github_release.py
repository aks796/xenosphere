#!/usr/bin/env python3
"""Publish the per-version GitHub releases from the zips in out/release.

    cd out/release && python3 ../../tools/github_release.py [--dry] [--update | --notes]

Each zip is xenosphere-<ams>[-nexus-<nx>][-hoc-<tag>][-40mb][-tinfoil].zip (an
atmosphere/ folder with atmosphere/xenosphere.txt = BUILD.txt; the -nexus- ones come
from tools/make_nexus.py). Without options it creates a release per Atmosphère
version (tag = the version, title with the firmware it supports up to); --update
attaches zips a release lacks, replaces those whose SHA-256 differs from the
attached one (a rebuild), and rewrites every release's notes. --notes rewrites
only the notes, from the zips as published (names and SHA-256 digests on GitHub).
Every mode attaches CHANGELOG.md (the repository's) to each release: edit
WHATS_NEW (short, the latest changes) and CHANGELOG.md (every change, dated)
together.
"""
import glob, hashlib, json, os, re, subprocess, sys
FW = {'1.9.1': '20.1.0', '1.9.2': '20.2.0', '1.9.3': '20.3.0', '1.9.4': '20.4.0', '1.9.5': '20.5.0',
      '1.10.0-prerelease': '21.0.0', '1.10.1': '21.1.0', '1.10.2': '21.2.0',
      '1.11.0': '22.0.0', '1.11.1': '22.1.0', '1.11.2': '22.5.0',
      '1.12.0': '23.0.0', '1.12.1': '23.0.0', '1.12.2': '23.5.0', '1.12.3': '23.6.0'}
# Used on hardware so far (the notes say so; the rest say they are not tested yet).
HW_USED = {'1.12.2': 'Used on hardware with Vista.'}
# What's new: the release's latest changes, short (CHANGELOG.md has every change, with dates).
_BOOT = 'Fixed a boot error (2001-0132 in `am` or `hid`) on some setups, such as firmware 22.x with several sysmodules'
_HOC = 'Fixed Horizon-OC not applying overclock or undervolt settings'
WHATS_NEW = {
    '1.12.3': ['Built on Atmosphère 1.12.3, which adds firmware 23.6.0', 'The same changes as 1.12.2: standard, `-40mb` and Tinfoil zips'],
    '1.12.2': [_BOOT, _HOC, 'New zips: standard (without Horizon-OC), `-40mb`, and Nexus USB HATS NX3'],
    '1.12.1': ['New `-40mb` zips (December 3)', _BOOT, 'New standard zip, without Horizon-OC'],
    '1.12.0': [_BOOT],
    '1.11.2': [_HOC, 'New zips: standard (without Horizon-OC) and `-40mb`'],
    '1.11.1': ['New standard zip, without Horizon-OC'],
}
# Who should download it again.
AGAIN = {
    '1.12.2': 'Downloaded it before December 1, 2026? Install it again.',
    '1.12.1': 'Downloaded it before December 1, 2026? Install it again.',
    '1.12.0': 'Downloaded it before December 1, 2026? Install it again.',
    '1.11.2': 'Using its Horizon-OC zip from before December 1, 2026? Install it again.',
}
KNOWN = {
    '1.12.2': ('**Known issue:** the old Horizon-OC zip gave one Erista (V1) Switch a green screen on firmware 23.5.0; '
               'the new one hasn\'t been tried on Erista yet. Vista doesn\'t need Horizon-OC.'),
}
NO_HOC = {'1.12.3': 'Horizon-OC has no release for Atmosphère 1.12.3 yet.',
          '1.12.0': 'Horizon-OC skipped Atmosphère 1.12.0 (it went from 2.5.1, for 1.11.2, to 2.6.0-rel, for 1.12.1).'}
ZIP = re.compile(r'xenosphere-(?P<v>\d+\.\d+\.\d+(?:-prerelease)?)(?:-nexus-(?P<nx>nx\d+))?(?:-hoc-(?P<hoc>[\w.\-]+?))?(?P<e40>-40mb)?(?P<tin>-tinfoil)?\.zip')
CHANGELOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'CHANGELOG.md')
CHANGELOG_URL = 'https://github.com/aks796/xenosphere/blob/main/CHANGELOG.md'


def zips_for(v):
    return sorted(z for z in glob.glob('xenosphere-*.zip') if (m := ZIP.fullmatch(z)) and m['v'] == v)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def who_for(z):
    """The zip table's "For" column."""
    m = ZIP.fullmatch(z)
    if m['nx']:
        pack = f'Horizon-OC {m["hoc"]} packs' if m['hoc'] else 'Standard No-HOC pack'
        return f'Nexus USB HATS {m["nx"].upper()}, {pack} (not tested on hardware yet)'
    parts = [f'Horizon-OC {m["hoc"]} overclocking'] if m['hoc'] else []
    if m['e40']:
        parts.append('40 MB on emuMMC (UltraNX, Memory Kit)')
    if m['tin']:
        parts.append('in place of a Tinfoil-patched Atmosphère')
    text = ', '.join(parts)
    return text[0].upper() + text[1:] if text else '**Most people**, and Vista'


def about(v, main, nexus, plain):
    """The "About this build" paragraphs."""
    out = []
    if not any('-hoc-' in z for z in main):
        why = NO_HOC.get(v, 'Horizon-OC\'s first release (0.26) is from January 2026, after this Atmosphère.'
                         if v.startswith(('1.9.', '1.10.0', '1.10.1')) else '')
        out.append(f'There is no Horizon-OC zip for this version: {why}')
    else:
        out.append(f'Vista doesn\'t need Horizon-OC: take `{plain[0]}` unless you overclock with Horizon-OC.' if plain else
                   'Not using Horizon-OC? Leave out `atmosphere/kips/hoc.kip`: `package3` carries the changed stock Loader too.')
    if any('tinfoil' in z for z in main):
        out.append('The Tinfoil zips are the same build except that the kernel no longer writes each thread\'s CPU time into its TLS, '
                   'as in Atmosphere-Tinfoil-Patched.')
    if any('-40mb' in z for z in main):
        out.append('The `-40mb` zips are for setups whose own kernel gives sysmodules 40 MB on emuMMC on every firmware, such as UltraNX '
                   'or Memory Kit\'s stripped kernel (official Atmosphère gives 7 MB on 21.x-22.x and 14 MB on 20.x): they do the same, '
                   'so those sysmodules still start. With them, the web browser doesn\'t run on emuMMC. sysMMC is unchanged.'
                   + (' On firmware 23.0.0 and newer Atmosphère already gives 40 MB, so there the two kinds act the same.' if v.startswith('1.12.') else '')
                   + ' The change is the one a tester used on hardware with Xenosphere 1.11.2.')
    if nexus:
        nx = ZIP.fullmatch(nexus[0])['nx'].upper()
        out.append(f'**Nexus USB HATS {nx}:** Nexus has its own Atmosphère, whose `package3` carries its USB support, so these zips go '
                   'beside it instead: Xenosphere\'s kernel and Loader, and Nexus\'s own `nexus-loader.kip` (which starts games and homebrew) '
                   'rebuilt from [Nexus\'s source](https://github.com/TR4UNEXUS/Nexus-Atmosphere) with Xenosphere\'s Loader change. '
                   f'They fit Nexus {nx} only. Keep Nexus\'s `package3`, and in each Hekate entry with `kip1=atmosphere/kips/nexus-loader.kip` '
                   'add `kernel=atmosphere/mesosphere.bin` (and `kip1=atmosphere/kips/xenosphere-loader.kip` for the No-HOC pack). '
                   '`atmosphere/xenosphere.txt` in each zip has the steps.')
    n = 8 if v.startswith('1.12.') else 6
    layouts = ('the Vita (`vita32*`), 3DS (`ctr32*`) and big 32-bit heap (`big32*`) layouts'
               + (', and Autorun\'s low window' if v.startswith('1.12.') else ''))
    libnx = (' libnx of the day with libnx\'s change for devkitA64 r29.1\'s newlib lock (a70e0f01, 7644c9b2).'
             if v.startswith(('1.9.', '1.10.')) else '')
    out.append(f'Built from the official [Atmosphère {v}](https://github.com/Atmosphere-NX/Atmosphere/releases/tag/{v}) with {n} patches: '
               f'{layouts}; each applies only to programs with those names. Everything else in `package3` is the official release\'s.{libnx} '
               'The README says what each change does; `atmosphere/xenosphere.txt` in the zip lists what went into the build.')
    return '\n\n'.join(out)


def notes(v, sums):
    """The release's notes. sums: {zip name: SHA-256} of its zips."""
    zips = list(sums)
    nexus = sorted((z for z in zips if ZIP.fullmatch(z)['nx']), key=lambda z: '-hoc-' in z)
    # The standard zip first (the one most people want), then 40 MB and Tinfoil, then Horizon-OC, then Nexus.
    main = sorted((z for z in zips if z not in nexus), key=lambda z: ('-hoc-' in z, '-40mb' in z, 'tinfoil' in z))
    plain = [z for z in main if '-hoc-' not in z and 'tinfoil' not in z and '-40mb' not in z]
    rows = '\n'.join(f'| `{z}` | {who_for(z)} |' for z in main + nexus)
    news = '\n'.join(f'- {n}' for n in WHATS_NEW.get(v, ['First release for this Atmosphère version; nothing has changed since']))
    again = f'\n\n{AGAIN[v]}' if v in AGAIN else ''
    known = f'\n\n{KNOWN[v]}' if v in KNOWN else ''
    tested = HW_USED.get(v, 'Not tested on hardware yet.')
    sums_text = '\n'.join(f'{sums[z]}  {z}' for z in sorted(sums))
    return f'''Xenosphere for **Atmosphère {v}**, firmware up to **{FW[v]}**. {tested}

## What's new

{news}{again}{known}

Every change, for every version: [CHANGELOG.md]({CHANGELOG_URL}) (also attached below).

## Which zip

Not sure which Xenosphere you need? [aks796.github.io/xenosphere](https://aks796.github.io/xenosphere/) asks a few questions and picks the zip.

| Zip | For |
| --- | --- |
{rows}

## Installing

1. Back up: copy `atmosphere/package3` (and `atmosphere/mesosphere.bin` and `atmosphere/kips/hoc.kip`, if you have them) into a `xenosphere-backup` folder at the root of the SD card.
2. Open the zip's `atmosphere` folder and copy what's in it into the SD card's `atmosphere` folder, replacing files when asked. **Never replace or delete the SD card's `atmosphere` folder itself**: your settings, mods and sysmodules are in it.
3. Restart.

Copy with a card reader or Hekate's USB mode (Tools › USB Tools › SD Card), not DBI or another MTP app: an MTP copy can leave the old `package3` in place without an error.

<details>
<summary>Hekate, packs such as HATS, Autorun, going back</summary>

- **Hekate:** keep `fss0=atmosphere/package3` (or `pkg3=`) and no `kernel=` line; add `kip1=atmosphere/kips/hoc.kip` for Horizon-OC. **Fusee:** nothing to change.
- **Packs such as HATS:** install it over the pack, and again after each pack update. Take a zip without `-tinfoil` unless you used a Tinfoil-patched Atmosphère.
- **Autorun:** if its Quick setup runs again, copy `atmosphere/mesosphere.bin` back.
- **Going back:** copy the files in `xenosphere-backup` back, and delete `atmosphere/mesosphere.bin` if you had none before.

</details>

<details>
<summary>About this build</summary>

Xenosphere is Atmosphère, extended, for [Vista](https://github.com/aks796/Vista) (PS Vita), a 3DS port in progress, [Autorun](https://github.com/autorunhq/autorun) (Windows) and [android32](https://github.com/aks796/android32) ports.

{about(v, main, nexus, plain)}

</details>

<details>
<summary>SHA-256</summary>

```
{sums_text}
```

</details>
'''


def published_sums(v):
    assets = json.loads(subprocess.run(['gh', 'api', f'repos/aks796/xenosphere/releases/tags/{v}'],
                                       capture_output=True, text=True, check=True).stdout)['assets']
    return {a['name']: (a.get('digest') or '').removeprefix('sha256:') for a in assets if ZIP.fullmatch(a['name'])}


def attach_changelog(v):
    subprocess.run(['gh', 'release', 'upload', v, '--repo', 'aks796/xenosphere', '--clobber', CHANGELOG], check=True, capture_output=True)


for v in FW:
    body = f'notes-{v}.md'
    if '--notes' in sys.argv:
        # Only the notes and CHANGELOG.md: the zips' names and SHA-256 come from the release as published.
        sums = published_sums(v)
        if not sums or any(not h for h in sums.values()):
            sys.exit(f'{v}: no zips, or a zip without a SHA-256 digest')
        open(body, 'w').write(notes(v, sums))
        if '--dry' in sys.argv:
            print(v, len(sums), 'zips')
            continue
        subprocess.run(['gh', 'release', 'edit', v, '--repo', 'aks796/xenosphere', '--notes-file', body], check=True, capture_output=True)
        attach_changelog(v)
        print('notes', v)
        continue
    zips = zips_for(v)
    if not zips:
        sys.exit(f'no zips for {v}')
    open(body, 'w').write(notes(v, {z: sha(z) for z in zips}))
    if '--dry' in sys.argv:
        print(v, zips)
        continue
    exists = subprocess.run(['gh', 'release', 'view', v, '--repo', 'aks796/xenosphere'], capture_output=True).returncode == 0
    if '--update' in sys.argv and exists:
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
        attach_changelog(v)
        print('updated', v, 'added', new, 'replaced', rebuilt)
        continue
    subprocess.run(['gh', 'release', 'create', v, '--repo', 'aks796/xenosphere', '--target', 'main', '--prerelease',
                    '--title', f'Xenosphere {v} (firmware up to {FW[v]})', '--notes-file', body, *zips, CHANGELOG], check=True)
    print('released', v)
