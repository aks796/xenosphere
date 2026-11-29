# Xenosphere

![Xenosphere](assets/banner.png)

**Which one do I need?** [aks796.github.io/xenosphere](https://aks796.github.io/xenosphere/) finds the release for the
Atmosphère your Switch runs (System Settings › System: the number after AMS)
and says how to put it on the SD card.

One Atmosphère `package3` for the programs that run foreign code on the Switch:
Vista (PS Vita), Dekopon-32 (3DS), Autorun (Windows) and the android32
ports, built from the official release for Atmosphère 1.9.1 to
1.12.2, with or without Horizon-OC's overclocking loader.

```sh
./build.py 1.12.2                 # Atmosphère 1.12.2, stock Loader
./build.py 1.12.2 --hoc 2.6.1     # and Horizon-OC 2.6.1's loader as hoc.kip
./build.py 1.12.2 --tinfoil       # with the Tinfoil change (see below)
```

The result is in `out/<version>[-hoc-<tag>]/SD_CARD`, with `SHA256SUMS` and
`BUILD.txt` (what went in).

## What it changes

Only the kernel (mesosphere) and the Loader are rebuilt, from the release's own
source with the series in `patches/<version>/`. The other parts of package3
are byte for byte the official release zip's. Each change is for named
programs only; the system and every other program are laid out exactly as by
the official release.

| Change | For | Releases |
| --- | --- | --- |
| Vita layout: the 0x80000000-0xBFFFFFFF guest window free, a 1664 MiB heap, physical memory in the alias region, code not slid | 32-bit programs whose NPDM name starts with `vita32` (Vista) | all |
| 3DS layout: code at 0x40000000, 0x00100000-0x3FFFFFFF free for 3DS memory | 32-bit programs named `ctr32*` (Dekopon-32; 3ds2hos too, for retail games, once it takes such a name) | all |
| Big 32-bit heap: Vista's layout, but the heap runs 0x18000000-0xC0000000 (2688 MiB), as no guest window is kept | 32-bit programs named `big32*` (android32 ports built with `PORT_BIG_HEAP=1`) | all |
| Autorun's low window (its `low-window.patch`, unchanged) | Autorun's 39-bit program 0548EABB35576000 | 1.12.x |

Autorun's patch is written for Atmosphère 1.12.1 and Autorun only supports
1.12.x, so the older releases leave it out. Carafe needs no kernel or Loader
change (it runs fixed-address games in a stock 32-bit process), so it works
with every build here as it does on the official release.

## Tinfoil

`--tinfoil` adds the one change in jecoteco's Atmosphere-Tinfoil-Patched builds
that alters the kernel: it no longer writes each thread's CPU time into the
thread's TLS (offset 0x108) at every thread switch. Atmosphère has written it
since 1.10.0 (firmware 21.0.0); 1.9.x builds need nothing and are left as they
are. Nothing else changes, the browser included.

## Memory for custom sysmodules

Atmosphère 1.12.1 gives custom sysmodules 40 MB again on firmware 23.0.0 and
newer, by shrinking the browser applets (Loader patches for the 23.x browser
builds) so they still run. These builds keep that unchanged. On firmware
21.x-22.x Atmosphère still reserves 7 MB; the Memory Kit change that takes
more breaks the browser, so it is not offered here.

## Installing

Copy `SD_CARD/atmosphere` over the card's `atmosphere` folder (keep a copy of
the old `package3`, `mesosphere.bin` and `kips`).

- `atmosphere/package3`: the package3 itself.
- `atmosphere/mesosphere.bin`: the same kernel again. Fusee loads this file in
  place of package3's kernel when it exists, and Autorun's Quick setup puts
  its own there (which has no Vita or 3DS layout), so this one replaces it.
  If Autorun's Quick setup runs again, copy this file back.
- `atmosphere/kips/hoc.kip` (with `--hoc`): Horizon-OC's loader with the same
  Loader changes, uncompressed (hoc-clk edits its settings in place). It
  starts with Horizon-OC's default settings: set them again in hoc-clk.

Hekate: the boot entry keeps `fss0=atmosphere/package3` (or `pkg3=`), must not
have a `kernel=` line (it would replace this kernel), and keeps
`kip1=atmosphere/kips/hoc.kip` for Horizon-OC. Fusee: nothing to change.

To check Vista's layout is active, the first line of `vita3k.log` says
`Heap: region 0x18000000 (+1664 MiB)`.

## Horizon-OC

Horizon-OC's repository carries its Loader's source
(`Source/Atmosphere/stratosphere/loader`). `--hoc TAG` takes it from that tag,
puts the series' Loader changes on it and builds it against the chosen
Atmosphère's libraries, as Autorun's build does. Each Horizon-OC release is
made for one Atmosphère release (its release notes say which); a pair that
does not fit fails to compile. Checked pairs:

| Atmosphère | Horizon-OC |
| --- | --- |
| 1.12.2 | 2.6.1 |
| 1.12.1 | 2.6.0-rel |
| 1.11.2 | 2.5.1 |
| 1.11.1 | 2.4.1 |
| 1.11.0 | 1.2.0 |
| 1.10.2 | 1.1.0 |

Horizon-OC's first release (0.26) is from January 2026, so Atmosphère 1.9.1 to
1.10.1 have none; it went from 2.5.1 (for 1.11.2) to 2.6.0-rel (for 1.12.1),
so 1.12.0 has none either. sys-clk needs no change: it is a sysmodule, not
part of package3, and works with every build here (up to the stock clock
limits; going past them is what Horizon-OC's loader does).

## Requirements

git, Python 3 and Docker with a devkitA64 image (`DEVKITA64_IMAGE`; a native
arm64 one is used when there is one). The builder clones what it needs into
`work/` (Atmosphère as a partial clone unless `ATMOSPHERE_REPO` points at one,
libnx, Horizon-OC) and downloads the official release zip from GitHub. libnx is
built as it was on the day the release was tagged (the release's Loader needs
its libnx; Autorun's build pins the same one for 1.12.1). A build takes about
7 minutes and 2 GB in `work/`, removed afterwards unless `--keep`.
`BUILD_JOBS` sets the parallel compiles (default 4; each takes ~350 MB of
memory, and on a Mac short of disk, swap grows with them).

libnx from before February 2026 (the one Atmosphère 1.9.x-1.10.x were made
with) does not compile with devkitA64 r29.1 or newer, whose newlib lock no
longer has `thread_tag`; the builder puts libnx's own change for that
(a70e0f01, with its fix 7644c9b2) on such a libnx, and `BUILD.txt` says so.

Inside the container the trees are compiled at `/atmosphere`, `/horizon-oc`
and `/libnx`, so the paths that asserts leave in the Loader do not name the
folder the builder is in, and a release builds to the same bytes on any
machine with the same image.

On a Mac, Docker Desktop's VM keeps files it saw through the shared folder
open after they are deleted, so each removed build tree would keep its ~2 GB.
After a build the builder drops the VM's file cache (a privileged container
running `echo 3 > /proc/sys/vm/drop_caches`), which frees it; running
containers are not affected.

## A new Atmosphère release

```sh
./port.py 1.12.3 --from 1.12.2    # applies 1.12.2's series in work/port-1.12.3
./port.py 1.12.3 --export         # once it applies (and builds): patches/1.12.3
```

When a patch does not apply, `git am` stops in `work/port-<version>`; resolve
it there, `git am --continue`, then export. `patches/sources/` holds the
changes as first written (the 3DS layout on 1.11.1, Autorun's patch on
1.12.1).

## Credits and licences

Atmosphère (GPL-2.0, SciresM and contributors). The Vita layout is Vista's
(aks796); the 3DS layout is Dekopon-32's (aks796). The low window is Autorun's
(`horizon-wine/mesosphere/low-window.patch`, autorunhq/autorun). Horizon-OC's
loader is Horizon-OC's (GPL-2.0). libnx (ISC, switchbrew). The patches are
GPL-2.0, as Atmosphère is.
