#!/usr/bin/env python3
"""Xenosphere for Nexus USB HATS (github.com/TR4UNEXUS/Nexus-USB-HATS): the
kernel and Loaders of a Xenosphere release, for Nexus's own Atmosphère.

    cd out/release && python3 ../../tools/make_nexus.py 1.12.2 --nexus NX3 \\
        --nexus-loader ../../work/nexus-out/nexus-loader-NX3.kip [--hoc 2.6.1]

Nexus ships its own Atmosphère: its package3 carries the USB support (its
content database, service manager and USB service). Replacing its package3 would
take all of that away, so Xenosphere goes in beside it, through Hekate (Nexus
boots only that way). Nexus starts programs through two Loaders:

- nexus-loader.kip (Nexus's own, a kip1= line in its Hekate entries) starts
  games and homebrew, from the SD card and from USB. It needs Xenosphere's Loader
  change for Vista and the other 32-bit programs; tools/nexus_loader.py builds it
  from Nexus's source with that change, and it goes in under the same name.
- the Loader in package3 starts the system's own programs. Nexus's is the
  official one (its sources are unchanged), and its HOC packs put Horizon-OC's
  Loader in its place with a kip1=atmosphere/kips/hoc.kip line. Xenosphere's goes
  there: atmosphere/kips/xenosphere-loader.kip (No-HOC pack, a new kip1= line) or
  atmosphere/kips/hoc.kip (HOC packs, the line they already have).

Nexus's kernel is the official one with the Tinfoil change; Xenosphere's Tinfoil
kernel (atmosphere/mesosphere.bin, with a kernel= line) replaces it.

The kernel and Loader come from the release's own zips (xenosphere-<v>-tinfoil.zip
and, with --hoc, xenosphere-<v>-hoc-<tag>-tinfoil.zip), which must be in the
current folder. A zip is for one Nexus release: its nexus-loader.kip replaces that
release's."""
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_package3 as mp  # noqa: E402


def loader_kip(package3):
    _, entries = mp.parse(package3)
    for e in entries:
        if e['name'] == 'Loader':
            return bytes(package3[e['offset']:e['offset'] + e['size']])
    raise SystemExit('no Loader in package3')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('version')
    ap.add_argument('--nexus', required=True, help="Nexus release the zip is for, e.g. NX3")
    ap.add_argument('--nexus-loader', required=True, help="tools/nexus_loader.py's nexus-loader.kip for that release")
    ap.add_argument('--nexus-source', default='', help="what the nexus-loader.kip was built from (for xenosphere.txt)")
    ap.add_argument('--hoc', help='Horizon-OC tag of the HOC packs, e.g. 2.6.1')
    args = ap.parse_args()
    v, nx = args.version, args.nexus
    tinfoil = zipfile.ZipFile(f'xenosphere-{v}-tinfoil.zip')
    files = {
        'atmosphere/mesosphere.bin': tinfoil.read('atmosphere/mesosphere.bin'),
        'atmosphere/kips/nexus-loader.kip': open(args.nexus_loader, 'rb').read(),
    }
    if args.hoc:
        hoc = zipfile.ZipFile(f'xenosphere-{v}-hoc-{args.hoc}-tinfoil.zip')
        files['atmosphere/kips/hoc.kip'] = hoc.read('atmosphere/kips/hoc.kip')
        source = f'xenosphere-{v}-hoc-{args.hoc}-tinfoil.zip (kernel and hoc.kip)'
        add = ['kernel=atmosphere/mesosphere.bin']
        keep = 'pkg3=atmosphere/package3, kip1=atmosphere/kips/nexus-loader.kip and kip1=atmosphere/kips/hoc.kip'
    else:
        with tempfile.TemporaryDirectory() as d:
            open(f'{d}/loader.kip', 'wb').write(loader_kip(tinfoil.read('atmosphere/package3')))
            subprocess.run([sys.executable, os.path.join(HERE, 'kip_uncompress.py'), f'{d}/loader.kip', f'{d}/out.kip'], check=True,
                           capture_output=True)
            files['atmosphere/kips/xenosphere-loader.kip'] = open(f'{d}/out.kip', 'rb').read()
        source = f"xenosphere-{v}-tinfoil.zip (kernel, and package3's Loader as a kip)"
        add = ['kernel=atmosphere/mesosphere.bin', 'kip1=atmosphere/kips/xenosphere-loader.kip']
        keep = 'pkg3=atmosphere/package3 and kip1=atmosphere/kips/nexus-loader.kip'
    sums = '\n'.join(f'  {hashlib.sha256(data).hexdigest()}  {name}' for name, data in files.items())
    pack = f'HOC packs, Horizon-OC {args.hoc}' if args.hoc else 'Standard No-HOC pack'
    note = f"""Xenosphere {v} for Nexus USB HATS {nx} ({pack})
Only for Nexus {nx}: its nexus-loader.kip replaces {nx}'s own.
Kernel and Loader from {source}
nexus-loader.kip: Nexus's nexus_loader{f' ({args.nexus_source})' if args.nexus_source else ''}
  (TR4UNEXUS, GPL-2.0, github.com/TR4UNEXUS/Nexus-Atmosphere) with Xenosphere's
  Loader change (tools/nexus_loader.py)
Keep Nexus's own atmosphere/package3.
In each Hekate entry that starts Nexus with Atmosphère (CFW emuMMC / sysMMC), add:
{chr(10).join('  ' + line for line in add)}
and keep its {keep} lines.
Files:
{sums}
"""
    name = f'xenosphere-{v}-nexus-{nx.lower()}' + (f'-hoc-{args.hoc}' if args.hoc else '') + '.zip'
    with zipfile.ZipFile(name + '.part', 'w', zipfile.ZIP_DEFLATED) as z:
        for path, data in files.items():
            z.writestr(path, data)
        z.writestr('atmosphere/xenosphere.txt', note)
    os.replace(name + '.part', name)
    print(name)
    print(note)


if __name__ == '__main__':
    main()
