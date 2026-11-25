#!/usr/bin/env python3
"""Build an Atmosphère package3 that serves Vista, 3ds2hos/Dekopon-32 and Autorun.

    build.py AMS_VERSION [--hoc HOC_TAG] [--out DIR]

The kernel (mesosphere) and the Loader are rebuilt from the Atmosphère release's
source with the patch series in patches/AMS_VERSION/:
  - Vista's layout for 32-bit programs whose NPDM name starts with "vita32";
  - the 3DS layout for 32-bit programs whose name starts with "ctr32";
  - Autorun's low window for its 39-bit program 0548EABB35576000.
Every other program, and the system, is laid out exactly as by the official
release. Carafe needs no kernel change, so it runs as it does on stock.

The other parts of package3 come byte for byte from the official release zip.
With --hoc, Horizon-OC's loader (from that HOC tag's source) gets the same
loader changes and is written uncompressed as atmosphere/kips/hoc.kip, the
form hoc-clk edits; HOC's loader is built against the chosen Atmosphère.

Needs git, Docker (a devkitA64 image; DEVKITA64_IMAGE picks one) and Python 3.
The patch series for a release is made once with port.py.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ROOT, 'work')
PATCHES = os.path.join(ROOT, 'patches')
TOOLS = os.path.join(ROOT, 'tools')
AMS_URL = 'https://github.com/Atmosphere-NX/Atmosphere.git'
LIBNX_URL = 'https://github.com/switchbrew/libnx.git'
# libnx's change for devkitA64 r29.1's newlib lock (see libnx_sdk), in order.
LIBNX_LOCK_FIX = ('a70e0f0111863231f1e56342623190e31405c1ff', '7644c9b26099aa2d2145bc72a21ee24190e92085')
HOC_URL = 'https://github.com/Horizon-OC/Horizon-OC.git'
RELEASE = 'nintendo_nx_arm64_armv8a/release'
# Parallel compiles in Docker: each takes ~350 MB, and on a Mac with little free
# disk, macOS swap (which takes disk space) grows with them.
JOBS = int(os.environ.get('BUILD_JOBS', '4'))


def log(message):
    print(f'== {message}', flush=True)


def run(cmd, cwd=None, capture=False, env=None):
    result = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=True, env=env)
    if result.returncode != 0:
        if capture:
            sys.stderr.write(result.stdout + result.stderr)
        raise SystemExit(f'failed: {" ".join(cmd)}')
    return result.stdout.strip() if capture else None


def git(*args, cwd=None):
    return run(['git', *args], cwd=cwd, capture=True)


def ams_repo():
    """An Atmosphère clone: ATMOSPHERE_REPO, else work/atmosphere (a partial clone)."""
    repo = os.environ.get('ATMOSPHERE_REPO') or os.path.join(WORK, 'atmosphere')
    if not os.path.isdir(os.path.join(repo, '.git')) and not os.path.isfile(os.path.join(repo, 'HEAD')):
        log(f'cloning Atmosphère into {repo}')
        run(['git', 'clone', '--filter=blob:none', '--no-checkout', AMS_URL, repo])
    return repo


def fetch_tag(repo, tag):
    if subprocess.run(['git', 'rev-parse', '-q', '--verify', f'refs/tags/{tag}'], cwd=repo, capture_output=True).returncode != 0:
        log(f'fetching tag {tag}')
        run(['git', 'fetch', '-q', 'origin', 'tag', tag, '--no-tags'], cwd=repo)
    return git('rev-parse', f'{tag}^{{commit}}', cwd=repo)


def identity():
    name = os.environ.get('GIT_AUTHOR_NAME') or 'package3-builder'
    email = os.environ.get('GIT_AUTHOR_EMAIL') or 'package3-builder@localhost'
    return ['-c', f'user.name={name}', '-c', f'user.email={email}']


def series(version):
    folder = os.path.join(PATCHES, version)
    if not os.path.isdir(folder):
        raise SystemExit(f'no patch series for Atmosphère {version} in {folder}: make it with port.py')
    return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith('.patch')]


def patched_tree(repo, version, base, patches, tinfoil=False):
    """work/ams-VERSION[-tinfoil]: the release with the series applied (made once)."""
    tree = os.path.join(WORK, f'ams-{version}' + ('-tinfoil' if tinfoil else ''))
    if os.path.isdir(tree):
        applied = git('rev-list', '--count', f'{base}..HEAD', cwd=tree)
        if git('merge-base', base, 'HEAD', cwd=tree) == base and int(applied) in (len(patches), len(patches) + 1):
            return tree
        raise SystemExit(f'{tree} is not {version} with its {len(patches)} patches; move it away and run again')
    log(f'applying {len(patches)} patches to {version}')
    run(['git', 'worktree', 'add', '-q', '--detach', tree, base], cwd=repo)
    run(['git', *identity(), 'am', '-q', '--3way', *patches], cwd=tree)
    if tinfoil:
        # jecoteco's Atmosphere-Tinfoil-Patched change (tools/tinfoil.py), as one more commit.
        run([sys.executable, os.path.join(TOOLS, 'tinfoil.py'), tree])
        if git('status', '--porcelain', cwd=tree):
            run(['git', *identity(), 'commit', '-q', '-a', '-m',
                 'kern: no thread CPU time in TLS (Tinfoil compatibility, as jecoteco/Atmosphere-Tinfoil-Patched)'], cwd=tree)
    return tree


def libnx_sdk(base_date):
    """libnx as it was when the release was made, built once into work/sdk-libnx-SHA."""
    clone = os.path.join(WORK, 'libnx')
    if not os.path.isdir(clone):
        log('cloning libnx')
        run(['git', 'clone', '-q', LIBNX_URL, clone])
    sha = git('log', '-1', f'--before={base_date}', '--format=%h', 'origin/master', cwd=clone)
    # devkitA64 r29.1 took thread_tag out of newlib's recursive lock; libnx from before
    # then (Atmosphère 1.9.x-1.10.x) does not compile with it until it gets libnx's own
    # change for that (a70e0f01, and 7644c9b2, which fixed its lock counting).
    lock_fix = subprocess.run(['git', 'merge-base', '--is-ancestor', LIBNX_LOCK_FIX[0], sha], cwd=clone).returncode != 0
    label = f'{sha} + {"/".join(c[:8] for c in LIBNX_LOCK_FIX)} (newlib lock change)' if lock_fix else sha
    source = os.path.join(WORK, f'libnx-{sha}')
    sdk = os.path.join(WORK, f'sdk-libnx-{sha}')
    if os.path.isfile(os.path.join(sdk, 'lib', 'libnx.a')):
        return sdk, label
    if not os.path.isdir(source):
        run(['git', 'worktree', 'add', '-q', '--detach', source, sha], cwd=clone)
    with open(os.path.join(source, 'nx', 'include', 'switch', 'kernel', 'mutex.h'), encoding='utf-8') as f:
        if lock_fix and 'thread_tag' in f.read():
            run(['git', *identity(), 'cherry-pick', '-n', *LIBNX_LOCK_FIX], cwd=source)
    log(f'building libnx {label}')
    docker(f"""make -s -C '{source}/nx' lib/libnx.a -j{JOBS} >/dev/null
mkdir -p '{sdk}'
cp -pR '{source}/nx/include' '{source}/nx/lib' '{sdk}/'
cp -pR '{source}/nx/external/bsd/include/.' '{sdk}/include/'
cp -p '{source}/nx/switch_rules' '{source}/nx/switch.ld' '{source}/nx/switch.specs' '{source}/nx/default_icon.jpg' '{sdk}/'""")
    run(['git', 'worktree', 'remove', '--force', source], cwd=clone)  # the SDK is all that is needed now
    return sdk, label


def image():
    wanted = os.environ.get('DEVKITA64_IMAGE')
    if wanted:
        return wanted
    have = subprocess.run(['docker', 'images', '--format', '{{.Repository}}:{{.Tag}}'], capture_output=True, text=True).stdout.split()
    # A native arm64 image builds several times faster on Apple silicon.
    for name in have:
        if name.startswith('devkita64-arm64:'):
            return name
    return 'devkitpro/devkita64:latest'


def docker(script, mounts=(), binds=(), workdir=ROOT):
    """mounts: host paths, seen at the same path inside. binds: (host path, path inside)."""
    paths = sorted({ROOT, *mounts})
    cmd = ['docker', 'run', '--rm']
    for path in paths:
        cmd += ['-v', f'{path}:{path}']
    for host, inside in binds:
        cmd += ['-v', f'{host}:{inside}']
    cmd += ['-w', workdir, image(), 'bash', '-lc', "set -e; git config --global --add safe.directory '*'\n" + script]
    run(cmd)


# Atmosphère, Horizon-OC and libnx are compiled from these paths inside the container
# (the trees are bound there): asserts keep source paths (__FILE__) in the Loader, so
# the builder's own location (a home folder) stays out of the binaries, and a release
# builds to the same bytes wherever the builder is. Git still works in the trees, as
# the Atmosphère repository is mounted at its own path too.
IN_AMS, IN_HOC, IN_LIBNX = '/atmosphere', '/horizon-oc', '/libnx'


def release_docker_files():
    """On a Mac, Docker Desktop's Linux VM keeps the files it saw through the shared
    folder open after they are deleted here (its inode cache), so the space of every
    removed build tree (~2 GB each) stays used until the cache is dropped. Dropping
    it touches nothing else: running containers carry on."""
    if sys.platform != 'darwin':
        return
    result = subprocess.run(['docker', 'run', '--rm', '--privileged', image(), 'sh', '-c',
                             'sync; echo 3 > /proc/sys/vm/drop_caches'], capture_output=True)
    if result.returncode != 0:
        log('could not drop the Docker VM\'s file cache; deleted build trees may hold disk space until Docker restarts')


def official_package3(version):
    """The release zip's atmosphere/package3 (the zip is kept in work/downloads)."""
    downloads = os.path.join(WORK, 'downloads')
    os.makedirs(downloads, exist_ok=True)
    api = f'https://api.github.com/repos/Atmosphere-NX/Atmosphere/releases/tags/{version}'
    with urllib.request.urlopen(urllib.request.Request(api, headers={'User-Agent': 'package3-builder'})) as r:
        assets = json.load(r)['assets']
    asset = next(a for a in assets if a['name'].startswith('atmosphere-') and a['name'].endswith('.zip'))
    path = os.path.join(downloads, asset['name'])
    if not os.path.isfile(path):
        log(f'downloading {asset["name"]} ({asset["size"] >> 20} MB)')
        with urllib.request.urlopen(urllib.request.Request(asset['browser_download_url'], headers={'User-Agent': 'package3-builder'})) as r:
            data = r.read()
        with open(path + '.part', 'wb') as f:
            f.write(data)
        os.replace(path + '.part', path)
    with zipfile.ZipFile(path) as z:
        return z.read('atmosphere/package3'), asset['name']


def hoc_loader(tree, version, hoc_tag, patches, sdk, base):
    """Horizon-OC's loader (its source at HOC_TAG) with the series' loader changes,
    built against this release's libraries; returns the built loader.kip."""
    hoc = os.path.join(WORK, 'horizon-oc')
    if not os.path.isdir(hoc):
        log('cloning Horizon-OC')
        run(['git', 'clone', '-q', '--filter=blob:none', '--no-checkout', HOC_URL, hoc])
    if subprocess.run(['git', 'rev-parse', '-q', '--verify', f'refs/tags/{hoc_tag}'], cwd=hoc, capture_output=True).returncode != 0:
        run(['git', 'fetch', '-q', 'origin', 'tag', hoc_tag, '--no-tags'], cwd=hoc)
    hoc_tree = os.path.join(WORK, f'ams-{version}-hoc-{hoc_tag}')
    ready = os.path.join(hoc_tree, '.hoc-loader-ready')
    if os.path.isdir(hoc_tree) and not os.path.isfile(ready):
        raise SystemExit(f'{hoc_tree} was left half made: remove it (git worktree remove --force) and run again')
    if not os.path.isdir(hoc_tree):
        log(f'Horizon-OC {hoc_tag} loader on Atmosphère {version}')
        run(['git', 'worktree', 'add', '-q', '--detach', hoc_tree, 'HEAD'], cwd=tree)
        # HOC's loader source replaces the release's; then the series' loader changes go on it.
        loader = os.path.join(hoc_tree, 'stratosphere', 'loader')
        archive = subprocess.run(['git', 'archive', hoc_tag, 'Source/Atmosphere/stratosphere/loader'], cwd=hoc, capture_output=True)
        if archive.returncode != 0:
            raise SystemExit(f'Horizon-OC {hoc_tag} has no Source/Atmosphere/stratosphere/loader')
        # Undo the series' loader changes, put HOC's files in, and apply the changes to them.
        run(['git', 'checkout', '-q', base, '--', 'stratosphere/loader'], cwd=hoc_tree)  # the release's own loader
        with io.BytesIO(archive.stdout) as buf:
            import tarfile
            with tarfile.open(fileobj=buf) as tar:
                for member in tar.getmembers():
                    if not member.isfile():
                        continue
                    rel = member.name.split('stratosphere/loader/', 1)[1]
                    dest = os.path.join(loader, rel)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with open(dest, 'wb') as f:
                        f.write(tar.extractfile(member).read())
        run(['git', 'add', '-A', 'stratosphere/loader'], cwd=hoc_tree)  # a 3-way apply works from the index
        for patch in patches:
            touched = subprocess.run(['git', 'apply', '--numstat', '--include=stratosphere/loader/*', patch], cwd=hoc_tree,
                                     capture_output=True, text=True).stdout.strip()
            if touched:
                run(['git', 'apply', '-3', '--include=stratosphere/loader/*', patch], cwd=hoc_tree)
        open(ready, 'w').close()
    docker(f"""export LIBNX='{IN_LIBNX}'
make -s -C '{IN_HOC}/stratosphere/loader' -j{JOBS} ATMOSPHERE_LIBRARIES_DIR='{IN_AMS}/libraries' 2>&1 | grep -E ' error|built' || true
test -f '{IN_HOC}/stratosphere/loader/out/{RELEASE}/loader.kip'""", mounts=[ams_repo()],
           binds=[(tree, IN_AMS), (hoc_tree, IN_HOC), (sdk, IN_LIBNX)], workdir=IN_HOC)
    return os.path.join(hoc_tree, 'stratosphere', 'loader', 'out', RELEASE, 'loader.kip')


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('ams', help='Atmosphère release tag, e.g. 1.12.2')
    parser.add_argument('--hoc', help='Horizon-OC release tag, e.g. 2.6.1')
    parser.add_argument('--out', help='output folder (default out/AMS[-hoc-TAG])')
    parser.add_argument('--tinfoil', action='store_true',
                        help="Tinfoil compatibility: no thread CPU time in TLS (jecoteco's Atmosphere-Tinfoil-Patched)")
    parser.add_argument('--keep', action='store_true', help='keep the built trees in work/ (about 2 GB each)')
    args = parser.parse_args()

    repo = ams_repo()
    base = fetch_tag(repo, args.ams)
    patches = series(args.ams)
    tree = patched_tree(repo, args.ams, base, patches, args.tinfoil)
    base_date = git('log', '-1', '--format=%cI', base, cwd=repo)
    sdk, libnx_sha = libnx_sdk(base_date)

    log(f'building mesosphere and the Loader for {args.ams} (libnx {libnx_sha}, {image()})')
    docker(f"""export LIBNX='{IN_LIBNX}'
make -s -C '{IN_AMS}/mesosphere' -j{JOBS} 2>&1 | grep -E ' error|Built' || true
make -s -C '{IN_AMS}/stratosphere/loader' -j{JOBS} 2>&1 | grep -E ' error|built' || true
test -f '{IN_AMS}/mesosphere/out/{RELEASE}/mesosphere.bin'
test -f '{IN_AMS}/stratosphere/loader/out/{RELEASE}/loader.kip'""", mounts=[repo],
           binds=[(tree, IN_AMS), (sdk, IN_LIBNX)], workdir=IN_AMS)
    kernel = os.path.join(tree, 'mesosphere', 'out', RELEASE, 'mesosphere.bin')
    loader = os.path.join(tree, 'stratosphere', 'loader', 'out', RELEASE, 'loader.kip')

    name = args.ams + (f'-hoc-{args.hoc}' if args.hoc else '') + ('-tinfoil' if args.tinfoil else '')
    out = os.path.abspath(args.out or os.path.join(ROOT, 'out', name))
    sd = os.path.join(out, 'SD_CARD', 'atmosphere')
    os.makedirs(os.path.join(sd, 'kips'), exist_ok=True)
    base_package3, zip_name = official_package3(args.ams)
    base_path = os.path.join(out, 'package3.official')
    with open(base_path, 'wb') as f:
        f.write(base_package3)
    run([sys.executable, os.path.join(TOOLS, 'make_package3.py'), base_path, os.path.join(sd, 'package3'),
         '--kernel', kernel, '--kip', f'Loader={loader}'])
    # The same kernel as fusee's SD override: Autorun's Quick setup puts its own
    # kernel there, which fusee would load instead of package3's.
    shutil.copyfile(kernel, os.path.join(sd, 'mesosphere.bin'))
    files = ['atmosphere/package3', 'atmosphere/mesosphere.bin']
    if args.hoc:
        built = hoc_loader(tree, args.ams, args.hoc, patches, sdk, base)
        run([sys.executable, os.path.join(TOOLS, 'kip_uncompress.py'), built, os.path.join(sd, 'kips', 'hoc.kip')])
        files.append('atmosphere/kips/hoc.kip')
    else:
        os.rmdir(os.path.join(sd, 'kips'))

    with open(os.path.join(out, 'SHA256SUMS'), 'w') as f:
        for rel in files:
            f.write(f'{sha256(os.path.join(out, "SD_CARD", rel))}  SD_CARD/{rel}\n')
    with open(os.path.join(out, 'BUILD.txt'), 'w') as f:
        f.write(f'Atmosphère {args.ams} ({base[:9]}) + {len(patches)} patches, from {zip_name}\n')
        f.write(f'libnx {libnx_sha}, image {image()}\n')
        if args.hoc:
            f.write(f'Horizon-OC {args.hoc} loader\n')
        if args.tinfoil:
            f.write('Tinfoil compatibility (no thread CPU time in TLS)\n')
        for patch in patches:
            f.write(f'  {os.path.basename(patch)}\n')
    if not args.keep:
        # The built trees are ~2 GB (compiled libraries); the series can make them again.
        for path in (os.path.join(WORK, f'ams-{args.ams}-hoc-{args.hoc}') if args.hoc else None, tree):
            if path and os.path.isdir(path):
                run(['git', 'worktree', 'remove', '--force', path], cwd=repo)
        release_docker_files()
    log(f'done: {out}')


if __name__ == '__main__':
    main()
