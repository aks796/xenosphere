#!/usr/bin/env python3
"""Make the patch series for another Atmosphère release from one already made.

    port.py TARGET --from SOURCE   apply patches/SOURCE to TARGET in work/port-TARGET
    port.py TARGET --export        save work/port-TARGET as patches/TARGET, remove it

When a patch does not apply, git am stops in work/port-TARGET: resolve it there
(git am --continue), then --export.
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('target')
    parser.add_argument('--from', dest='source')
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    repo = build.ams_repo()
    base = build.fetch_tag(repo, args.target)
    tree = os.path.join(build.WORK, f'port-{args.target}')
    if args.export:
        out = os.path.join(build.PATCHES, args.target)
        if os.path.isdir(out) and os.listdir(out):
            raise SystemExit(f'{out} exists: move it away first')
        os.makedirs(out, exist_ok=True)
        build.run(['git', 'format-patch', '-q', '-o', out, f'{base}..HEAD'], cwd=tree)
        build.run(['git', 'worktree', 'remove', '--force', tree], cwd=repo)
        print(f'saved {len(os.listdir(out))} patches in {out}')
        return
    if not args.source:
        raise SystemExit('--from SOURCE (a release with a series in patches/) is needed')
    patches = build.series(args.source)
    build.run(['git', 'worktree', 'add', '-q', '--detach', tree, base], cwd=repo)
    result = subprocess.run(['git', *build.identity(), 'am', '--3way', *patches], cwd=tree)
    if result.returncode != 0:
        print(f'\nresolve the conflict in {tree}, git am --continue, then: port.py {args.target} --export')
        sys.exit(1)
    print(f'all {len(patches)} applied; check it builds, then: port.py {args.target} --export')


if __name__ == '__main__':
    main()
