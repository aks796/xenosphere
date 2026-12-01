<p align="center">
  <img src="assets/banner-wide.png" alt="Xenosphere: Atmosphère, extended">
</p>

Xenosphere is an extended build of Atmosphère. It adds what PS Vita, 3DS,
Windows and Android software needs to run natively on the Switch, for
[Vista](https://github.com/aks796/Vista) (PS Vita), a 3DS port in progress,
[Autorun](https://github.com/autorunhq/autorun) (Windows) and the
[android32](https://github.com/aks796/android32) ports. Only the kernel
(Mesosphère) and the Loader are rebuilt, and each change applies only to the
programs it names: the system and every other program run exactly as on the
official release, and the rest of `package3` is the official one byte for byte.

There is one Xenosphere for each Atmosphère release from 1.9.1 to 1.12.2, with
or without Horizon-OC's overclocking loader.

**Status:** pre-release. Used on hardware so far: Atmosphère 1.12.2, with Vista.

## Quick start

1. On the Switch, open System Settings › System and note the number after
   `AMS` (for example `20.1.0|AMS 1.12.2|E` is Atmosphère 1.12.2).
2. Download the Xenosphere for that version: the
   [web page](https://aks796.github.io/xenosphere/) picks it, or see the table
   below.
3. Copy the zip's `atmosphere` folder onto the SD card, merging it with the one
   there, and restart the Switch. Copy with a card reader or Hekate's USB mode,
   not DBI (see [Installing](#installing)).

## Which one do I need?

[**aks796.github.io/xenosphere**](https://aks796.github.io/xenosphere/) finds
it for you. On the Switch, System Settings › System shows the version line, for
example `20.1.0|AMS 1.12.2|E`: the number after `AMS` is your Atmosphère
version. Every release is also on the
[releases page](https://github.com/aks796/xenosphere/releases), tagged with the
Atmosphère version it is for.

Or by firmware, the first number of that line (Atmosphère supports every
firmware up to the one in the table):

<!-- releases: tools/make_site.py -->
| Atmosphère | Firmware | Zips |
| --- | --- | --- |
| [1.12.2](https://github.com/aks796/xenosphere/releases/tag/1.12.2) | up to 23.5.0 | standard, Horizon-OC 2.6.1, standard + Tinfoil, Horizon-OC 2.6.1 + Tinfoil |
| [1.12.1](https://github.com/aks796/xenosphere/releases/tag/1.12.1) | up to 23.0.0 | Horizon-OC 2.6.0-rel, Horizon-OC 2.6.0-rel + Tinfoil |
| [1.12.0](https://github.com/aks796/xenosphere/releases/tag/1.12.0) | up to 23.0.0 | standard, standard + Tinfoil |
| [1.11.2](https://github.com/aks796/xenosphere/releases/tag/1.11.2) | up to 22.5.0 | Horizon-OC 2.5.1, Horizon-OC 2.5.1 + Tinfoil |
| [1.11.1](https://github.com/aks796/xenosphere/releases/tag/1.11.1) | up to 22.1.0 | Horizon-OC 2.4.1, Horizon-OC 2.4.1 + Tinfoil |
| [1.11.0](https://github.com/aks796/xenosphere/releases/tag/1.11.0) | up to 22.0.0 | standard, Horizon-OC 1.2.0, Horizon-OC 1.2.0 + Tinfoil |
| [1.10.2](https://github.com/aks796/xenosphere/releases/tag/1.10.2) | up to 21.2.0 | standard, Horizon-OC 1.1.0, Horizon-OC 1.1.0 + Tinfoil |
| [1.10.1](https://github.com/aks796/xenosphere/releases/tag/1.10.1) | up to 21.1.0 | standard, standard + Tinfoil |
| [1.10.0](https://github.com/aks796/xenosphere/releases/tag/1.10.0-prerelease) | up to 21.0.0 | standard, standard + Tinfoil |
| [1.9.5](https://github.com/aks796/xenosphere/releases/tag/1.9.5) | up to 20.5.0 | standard |
| [1.9.4](https://github.com/aks796/xenosphere/releases/tag/1.9.4) | up to 20.4.0 | standard |
| [1.9.3](https://github.com/aks796/xenosphere/releases/tag/1.9.3) | up to 20.3.0 | standard |
| [1.9.2](https://github.com/aks796/xenosphere/releases/tag/1.9.2) | up to 20.2.0 | standard |
| [1.9.1](https://github.com/aks796/xenosphere/releases/tag/1.9.1) | up to 20.1.0 | standard |
<!-- /releases -->

Each release has up to three zips (not every release has all three):

| Zip | For |
| --- | --- |
| `xenosphere-<version>.zip` | Everyone. Vista needs only this one. |
| `xenosphere-<version>-hoc-<tag>.zip` | Only if you overclock with Horizon-OC: adds its loader (`atmosphere/kips/hoc.kip`), which starts with Horizon-OC's default settings. Known issue: 1.12.2's doesn't boot on at least one Erista (V1) Switch on firmware 23.5.0; take the standard zip there. |
| `…-tinfoil.zip` | Only if you use Tinfoil (see [Tinfoil](#tinfoil)). |

## Installing

1. Open the SD card on a PC: with a card reader, or with Hekate's USB mode
   (Hekate › Tools › USB Tools › SD Card, then plug the Switch into the PC).
   Don't use DBI or another MTP app for this: an MTP copy can leave the old
   file in place without an error, and then the official `package3` is still
   the one that boots.
2. Copy the zip's `atmosphere` folder onto the SD card, merging it with the one
   there. Keep a copy of your old `package3`, `mesosphere.bin` and `kips`.
3. Eject the card on the PC, then restart the Switch.

- **Hekate:** the boot entry keeps `fss0=atmosphere/package3` (or `pkg3=`), has
  no `kernel=` line (it would replace this kernel), and keeps
  `kip1=atmosphere/kips/hoc.kip` for Horizon-OC. Fusée needs no change.
- **`mesosphere.bin`** is the same kernel again: Fusée loads it in place of
  package3's kernel when it exists. Autorun's Quick setup writes its own there
  (without these layouts), so copy this one back if it runs again.
- **Updating Atmosphère** with its official zip puts its own `package3` back:
  install the Xenosphere for the new version afterwards. Vista says when it is
  missing.
- **Packs such as HATS** ship the official Atmosphère. Install the Xenosphere for
  its version over the pack, and again after updating the pack. Take the
  standard or Horizon-OC zip: the Tinfoil one is only for a Tinfoil-patched
  Atmosphère.
- To check that Vista's layout is active, the first line of Vista's
  `vita3k.log` reads `Heap: region 0x18000000 (+1664 MiB)`.

## What it changes

| Change | For | Releases |
| --- | --- | --- |
| Vita layout: the guest window 0x80000000-0xBFFFFFFF free, a 1664 MiB heap, physical memory in the alias region, code not slid | 32-bit programs whose NPDM name starts with `vita32` (Vista) | all |
| 3DS layout: code at 0x40000000, 0x00100000-0x3FFFFFFF free for 3DS memory | 32-bit programs named `ctr32*` (the 3DS port) | all |
| Big 32-bit heap: Vista's layout without a guest window, so the heap runs 0x18000000-0xC0000000 (2688 MiB) | 32-bit programs named `big32*` (android32 ports built with `PORT_BIG_HEAP=1`) | all |
| Autorun's low window (its `low-window.patch`, without its higher thread limit from 1.12.2 on, see below) | Autorun's 39-bit program 0548EABB35576000 | 1.12.x |

Autorun's patch is written for 1.12.1 and Autorun supports only 1.12.x, so the
older releases leave it out. It also raises the kernel's thread limit for the
whole console, which takes memory the system needs: on firmware 21.x-22.x, with
several sysmodules, Atmosphère then stops at boot (error 2001-0132 in `am`).
1.12.2 leaves that part out; 1.12.0 and 1.12.1 still have it.

Memory for custom sysmodules is as on the official release: 40 MB on firmware
23.0.0 and newer (Atmosphère 1.12.1's browser changes), 7 MB on 21.x-22.x.

### Tinfoil

The Tinfoil zips add the one kernel change of jecoteco's
Atmosphere-Tinfoil-Patched builds: the kernel stops writing each thread's CPU
time into its TLS (offset 0x108) at every thread switch, as Atmosphère has done
since 1.10.0. The 1.9.x releases need nothing and have no Tinfoil zip.

### Horizon-OC

The `-hoc` zips build [Horizon-OC](https://github.com/Horizon-OC/Horizon-OC)'s Loader from its own source, with the same
Loader changes, for the Atmosphère release it was made for:

| Atmosphère | 1.12.2 | 1.12.1 | 1.11.2 | 1.11.1 | 1.11.0 | 1.10.2 |
| --- | --- | --- | --- | --- | --- | --- |
| Horizon-OC | 2.6.1 | 2.6.0-rel | 2.5.1 | 2.4.1 | 1.2.0 | 1.1.0 |

Horizon-OC's first release is from January 2026, so 1.9.1-1.10.1 have none,
and it skipped 1.12.0. sys-clk needs no change and works with every build, up
to the stock clock limits.

## Building

Needs git, Python 3 and Docker with a devkitA64 image (`DEVKITA64_IMAGE`; a
native arm64 one when there is one).

```sh
./build.py 1.12.2                 # Atmosphère 1.12.2, stock Loader
./build.py 1.12.2 --hoc 2.6.1     # with Horizon-OC 2.6.1's loader as hoc.kip
./build.py 1.12.2 --tinfoil       # with the Tinfoil change
```

The result is in `out/<version>[-hoc-<tag>]/SD_CARD`, with `SHA256SUMS` and
`BUILD.txt` (what went in). The builder clones Atmosphère, libnx (as it was on
the day the release was tagged) and Horizon-OC into `work/`, and downloads the
official release zip. A build takes about 7 minutes and 2 GB, removed afterwards
unless `--keep`; `BUILD_JOBS` sets the parallel compiles (default 4).

- libnx from before February 2026 (Atmosphère 1.9.x-1.10.x) does not compile
  with devkitA64 r29.1 or newer; the builder applies libnx's own fix (a70e0f01,
  7644c9b2) and `BUILD.txt` says so.
- The trees are compiled at `/atmosphere`, `/horizon-oc` and `/libnx` inside
  the container, so a release builds to the same bytes on any machine with the
  same image.
- On a Mac, Docker Desktop's VM keeps deleted files open; after each build the
  builder drops the VM's file cache so the space comes back.

### A new Atmosphère release

```sh
./port.py 1.12.3 --from 1.12.2    # applies 1.12.2's series in work/port-1.12.3
./port.py 1.12.3 --export         # once it applies and builds: patches/1.12.3
```

When a patch does not apply, `git am` stops in `work/port-<version>`: resolve
it, `git am --continue`, then export. `patches/sources/` keeps the changes as
first written.

`tools/make_site.py` rebuilds the web page (`docs/`) from the releases, and
`assets/make_art.py` the icon and banners.

## Support

Xenosphere is part of aks796's work bringing 32-bit software to the Switch,
running natively: a 32-bit toolchain ([libnx32](https://github.com/aks796/libnx32),
Mesa and [ffmpeg32](https://github.com/aks796/ffmpeg32)),
[Vista](https://github.com/aks796/Vista) for PS Vita games, and the
[android32](https://github.com/aks796/android32) ports. It is all free. If it
is useful to you, you can support it on [Ko-fi](https://ko-fi.com/aks796).

## Credits and licence

- [aks796](https://github.com/aks796): Xenosphere, and the Vita, 3DS and big
  32-bit layouts.
- [Atmosphère](https://github.com/Atmosphere-NX/Atmosphere) (SciresM and
  contributors): everything else in it.
- [Autorun](https://github.com/autorunhq/autorun): the low window patch.
- [Horizon-OC](https://github.com/Horizon-OC/Horizon-OC): its loader.
- [libnx](https://github.com/switchbrew/libnx) (switchbrew).

Atmosphère and Horizon-OC are under the GPL-2.0, and so are these patches.
libnx is under the ISC licence.
