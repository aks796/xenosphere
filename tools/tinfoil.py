#!/usr/bin/env python3
"""Tinfoil compatibility: the kernel stops writing each thread's CPU time into
its thread local region (TLS 0x108) at every thread switch.

    tinfoil.py ATMOSPHERE_TREE

This is the one change in jecoteco's Atmosphere-Tinfoil-Patched builds
(github.com/jecoteco/Atmosphere-Tinfoil-Patched, apply_tinfoil_patch_*.py) that
alters what the kernel does; its other edits rename a field and rewrite the
32-bit TLS header, neither of which reaches the built kernel. Releases from
before the kernel wrote the time (1.9.x) need nothing: the tool says so and
exits 0 without changing anything.
"""
import re
import sys
from pathlib import Path

WRITE = re.compile(
    r'(?P<indent>[ \t]*)/\* Set the new Thread Local region\. \*/\n'
    r'[ \t]*const auto tls_address = GetInteger\(next_thread->GetThreadLocalRegionAddress\(\)\);\n'
    r'[ \t]*cpu::SwitchThreadLocalRegion\(tls_address\);\n'
    r'\n'
    r'[ \t]*/\* Update the thread\'s cpu time differential in TLS, if relevant\. \*/\n'
    r'[ \t]*if \(tls_address != 0\) \{\n'
    r'[^\n]*thread_cpu_time = [^\n]*\n'
    r'[ \t]*\}\n')


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    path = Path(sys.argv[1]) / 'libraries/libmesosphere/source/kern_k_scheduler.cpp'
    source = path.read_text(encoding='utf-8')
    matches = list(WRITE.finditer(source))
    if not matches:
        if 'thread_cpu_time' in source:
            raise SystemExit(f'{path}: the TLS CPU time write is not in the expected form; not patched')
        print('tinfoil: this release does not write the thread CPU time into TLS; nothing to change')
        return
    if len(matches) != 1:
        raise SystemExit(f'{path}: {len(matches)} places look like the TLS CPU time write; not patched')
    indent = matches[0].group('indent')
    replacement = (f'{indent}/* Set the new Thread Local region (Tinfoil compatibility: the thread\'s CPU time\n'
                   f'{indent} * is not written into its TLS, as in jecoteco\'s Atmosphere-Tinfoil-Patched). */\n'
                   f'{indent}cpu::SwitchThreadLocalRegion(GetInteger(next_thread->GetThreadLocalRegionAddress()));\n')
    path.write_text(source[:matches[0].start()] + replacement + source[matches[0].end():], encoding='utf-8')
    print(f'tinfoil: patched {path}')


if __name__ == '__main__':
    main()
