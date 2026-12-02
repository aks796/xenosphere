#!/usr/bin/env python3
"""Nexus's nexus-loader.kip with Xenosphere's Loader change.

    tools/nexus_loader.py AMS_VERSION --commit SHA --release-kip PATH --name NX3

Nexus USB HATS (github.com/TR4UNEXUS/Nexus-USB-HATS) starts games and homebrew
through its own Loader, nexus_loader (program 01004E584C440000), not the one in
package3. For Vista and the other 32-bit programs it needs the Loader part of
patches/AMS_VERSION: the hunks in stratosphere/loader/source/ldr_process_creation.cpp
(no slide for vita32/big32, the 3DS base for ctr32, Autorun's low window) and the
libvapours header they use. nexus_loader keeps its own copy of that file, with the
same block, so the hunks go there with the path changed.

From TR4UNEXUS/Nexus-Atmosphere at SHA (work/nexus-<sha>), in Docker, with the
libnx build.py uses for AMS_VERSION:

1. nexus_loader as it is, compared with PATH, the nexus-loader.kip of the Nexus
   release (its segments, the GNU build ID left out). They must be the same: the
   change goes only into the code that release runs. The source is built at the
   path the release kip was built from (its file-name strings say where), so those
   strings match too.
2. nexus_loader with the hunks: work/nexus-out/nexus-loader-NAME.kip.

--force writes 2. even when 1. differs (for a look, not for a release).
"""
import argparse
import hashlib
import importlib.util
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('build', os.path.join(ROOT, 'build.py'))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from kip_uncompress import uncompress  # noqa: E402

NEXUS_URL = 'https://github.com/TR4UNEXUS/Nexus-Atmosphere.git'
LOADER_FILES = ('stratosphere/loader/source/ldr_process_creation.cpp',
                'libraries/libvapours/include/vapours/svc/svc_memory_map.hpp')
OUT = os.path.join(build.WORK, 'nexus-out')
GNU_BUILD_ID = re.compile(rb'(\x04\x00\x00\x00\x14\x00\x00\x00\x03\x00\x00\x00GNU\x00).{20}', re.S)


def comparable(kip):
    """The kip with its segments uncompressed and the GNU build ID zeroed."""
    return GNU_BUILD_ID.sub(lambda m: m.group(1) + b'\0' * 20, uncompress(kip))


def build_path(release_kip):
    """Where the release was built: the folder before /libraries/ in its file-name strings."""
    m = re.search(rb'(/[\x21-\x7e]+?)/libraries/lib\w+/', uncompress(release_kip))
    if not m:
        raise SystemExit('the release kip has no source path in it; cannot tell where it was built')
    return m.group(1).decode()


def source_tree(commit):
    clone = os.path.join(build.WORK, 'nexus-atmosphere')
    if not os.path.isdir(os.path.join(clone, '.git')):
        build.log('cloning Nexus-Atmosphere')
        build.run(['git', 'clone', '-q', NEXUS_URL, clone])
    if subprocess.run(['git', 'cat-file', '-e', f'{commit}^{{commit}}'], cwd=clone).returncode != 0:
        build.run(['git', 'fetch', '-q', 'origin'], cwd=clone)
    sha = build.git('rev-parse', f'{commit}^{{commit}}', cwd=clone)
    tree = os.path.join(build.WORK, f'nexus-{sha[:12]}')
    if os.path.isdir(tree):
        build.run(['git', 'worktree', 'remove', '--force', tree], cwd=clone)
    build.run(['git', 'worktree', 'add', '-q', '--detach', tree, sha], cwd=clone)
    return clone, tree, sha


def loader_hunks(version, tree):
    """Applies the series' Loader hunks to nexus_loader, patch by patch (each one
    is made against the files as the ones before it left them)."""
    includes = [f'--include={p.replace("stratosphere/loader/", "stratosphere/nexus_loader/")}' for p in LOADER_FILES]
    applied = 0
    for patch in build.series(version):
        text = open(patch, encoding='utf-8').read()
        if not any(f'b/{p}' in text for p in LOADER_FILES):
            continue
        text = text.replace('stratosphere/loader/', 'stratosphere/nexus_loader/')
        subprocess.run(['git', 'apply', *includes, '-'], input=text, text=True, cwd=tree, check=True)
        applied += 1
    changed = build.git('diff', '--stat', cwd=tree)
    build.log(f'{applied} patches with Loader hunks applied:\n{changed}')
    return build.git('diff', cwd=tree)


def make(clone, tree, inside, sdk, jobs):
    """The tree is a worktree: its .git points into the clone, so the clone is mounted at its own path too
    (build-nexus.sh asks git for the revision)."""
    script = (f"git config --global --add safe.directory '*'; "
              f"JOBS={jobs} sh scripts/build-nexus.sh loader >/dev/null; "
              f"test -f stratosphere/nexus_loader/out/{build.RELEASE}/nexus_loader.kip")
    build.run(['docker', 'run', '--rm', '-v', f'{sdk}:/opt/devkitpro/libnx:ro', '-v', f'{clone}:{clone}', '-v', f'{tree}:{inside}', '-w', inside,
               build.image(), 'bash', '-lc', script])
    return os.path.join(tree, 'stratosphere', 'nexus_loader', 'out', build.RELEASE, 'nexus_loader.kip')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('version', help='Atmosphère version of the patch series, e.g. 1.12.2')
    ap.add_argument('--commit', required=True, help='Nexus-Atmosphere commit the release was built from')
    ap.add_argument('--release-kip', required=True, help="the Nexus release's atmosphere/kips/nexus-loader.kip")
    ap.add_argument('--name', required=True, help='Nexus release name, e.g. NX3')
    ap.add_argument('--force', action='store_true', help='go on when the source does not rebuild the release kip')
    args = ap.parse_args()

    release = open(args.release_kip, 'rb').read()
    inside = build_path(release)
    repo = build.ams_repo()
    base = build.fetch_tag(repo, args.version)
    sdk, libnx = build.libnx_sdk(build.git('log', '-1', '--format=%cI', base, cwd=repo))
    clone, tree, sha = source_tree(args.commit)
    os.makedirs(OUT, exist_ok=True)

    build.log(f'nexus_loader from Nexus-Atmosphere {sha[:12]} as it is (at {inside}, libnx {libnx}, {build.image()})')
    stock = open(make(clone, tree, inside, sdk, build.JOBS), 'rb').read()
    stock_path = os.path.join(OUT, f'nexus-loader-{args.name}-stock.kip')
    open(stock_path, 'wb').write(stock)
    same = comparable(stock) == comparable(release)
    build.log(f'{args.name} nexus-loader.kip: {"rebuilt exactly (segments, build ID aside)" if same else "NOT rebuilt by this source"}')
    if not same and not args.force:
        raise SystemExit(f'{sha[:12]} does not rebuild {args.release_kip} (see {stock_path}; tools/kipdiff.py compares them)')

    diff = loader_hunks(args.version, tree)
    patched = open(make(clone, tree, inside, sdk, build.JOBS), 'rb').read()
    for marker in (b'vita32', b'big32', b'ctr32'):
        if marker not in uncompress(patched):
            raise SystemExit(f'the built kip has no {marker.decode()}: the hunks did not take')
    path = os.path.join(OUT, f'nexus-loader-{args.name}.kip')
    open(path, 'wb').write(patched)
    open(os.path.join(OUT, f'nexus-loader-{args.name}.diff'), 'w', encoding='utf-8').write(diff)
    with open(os.path.join(OUT, f'nexus-loader-{args.name}.txt'), 'w', encoding='utf-8') as f:
        f.write(f'Nexus-Atmosphere {sha} (github.com/TR4UNEXUS/Nexus-Atmosphere), stratosphere/nexus_loader,\n'
                f'with the Loader hunks of Xenosphere patches/{args.version} (nexus-loader-{args.name}.diff).\n'
                f'Built at {inside} with libnx {libnx}, {build.image()}.\n'
                f'Unchanged source rebuilds {args.name}\'s nexus-loader.kip: {"yes" if same else "NO"}\n'
                f'sha256 {hashlib.sha256(patched).hexdigest()}\n')
    build.run(['git', 'worktree', 'remove', '--force', tree], cwd=clone)
    build.log(f'done: {path}')


if __name__ == '__main__':
    main()
