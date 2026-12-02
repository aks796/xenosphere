#!/usr/bin/env python3
"""40 MB for the system on emuMMC: the kernel's applet pool gives up the pre-20.0.0
40 MB of extra system memory on every firmware when the console boots emuMMC,
instead of the official 7 MB (21.0.0-22.x) or 14 MB (20.x).

    emummc40.py ATMOSPHERE_TREE

For CFW packs whose own kernel does this (UltraNX's "40MB for emunand", Memory
Kit's "stripped" mesosphere): their sysmodules may need that memory, and with
the official amount the console stops at boot. On sysMMC nothing changes, and
on 23.0.0+ Atmosphère 1.12.1 and newer already give 40 MB. The cost, on
emuMMC: the web browser applet no longer has the memory to run.

The change is the one used on a tester's console with Xenosphere 1.11.2 (a
check of exosphere's emuMMC type at the start of
KSystemControl::Init::GetAppletPoolSize's adjustment).
"""
import re
import sys
from pathlib import Path

FUNCTION = 'size_t KSystemControl::Init::GetAppletPoolSize() {'
ANCHOR = re.compile(r'\n(?P<indent>[ \t]*)/\* Return \(possibly\) adjusted size\. \*/\n')
BLOCK = '''{i}/* Xenosphere -40mb: on emuMMC, the pre-20.0.0 40 MB of extra system memory on every firmware */
{i}/* (as UltraNX's and Memory Kit's kernels). The web browser applet does not have the memory left to run. */
{i}{{
{i}    u64 emummc_type = 0;
{i}    smc::init::GetConfig(std::addressof(emummc_type), 1, smc::ConfigItem::ExosphereEmummcType);
{i}    if (emummc_type != 0) {{
{i}        constexpr size_t ExtraSystemMemoryForEmummc = 40_MB;
{i}        return base_pool_size - ExtraSystemMemoryForEmummc - KTraceBufferSize;
{i}    }}
{i}}}

'''


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    path = Path(sys.argv[1]) / 'libraries/libmesosphere/source/board/nintendo/nx/kern_k_system_control.cpp'
    source = path.read_text(encoding='utf-8')
    if 'Xenosphere -40mb' in source:
        print('emummc40: already applied')
        return
    if source.count(FUNCTION) != 1:
        raise SystemExit(f'{path}: GetAppletPoolSize is not in the expected form; not patched')
    start = source.index(FUNCTION)
    end = source.find('\n    }\n', start)  # the function's closing brace
    match = ANCHOR.search(source, start, end)
    if not match or 'base_pool_size' not in source[start:match.start()]:
        raise SystemExit(f'{path}: GetAppletPoolSize has no "Return (possibly) adjusted size" after its base pool size; not patched')
    monitor = path.parent / 'kern_secure_monitor.hpp'
    if 'ExosphereEmummcType' not in monitor.read_text(encoding='utf-8'):
        raise SystemExit(f'{monitor}: no ExosphereEmummcType config item; not patched')
    at = match.start() + 1  # before the comment line
    source = source[:at] + BLOCK.format(i=match.group('indent')) + source[at:]
    path.write_text(source, encoding='utf-8')
    print('emummc40: on emuMMC, 40 MB for the system on every firmware')


if __name__ == '__main__':
    main()
