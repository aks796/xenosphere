# Xenosphere changelog

Each Xenosphere release is named after the Atmosphère release it is built
from. When something is fixed, the release's zips are rebuilt in place, so the
dates below say when each change went up. If your zip is older than a fix,
download the release again and install it the same way.

## 1.12.3 (firmware up to 23.6.0)

### December 11, 2026

- First release: the same changes as 1.12.2, on Atmosphère 1.12.3, which adds
  firmware 23.6.0. Standard, `-40mb` and Tinfoil zips. No Horizon-OC zip yet:
  Horizon-OC has no release for Atmosphère 1.12.3.

## 1.12.2 (firmware up to 23.5.0)

### December 1, 2026

- Fixed: Atmosphère could stop at boot with error 2001-0132 (in `am` or `hid`)
  on some setups, such as firmware 22.x with several sysmodules. Autorun's
  patch raised the kernel's thread limit for the whole console, which took
  memory the system needs. It no longer does; the console that had the error
  boots with the new zip.
- Fixed: with the Horizon-OC zip, Horizon-OC kept saying the KIP had been
  updated and never applied overclock or undervolt settings. `hoc.kip` is now
  built from the code Horizon-OC 2.6.1 was released from, not from its 3.0.0
  development code.
- New: `xenosphere-1.12.2.zip`, without Horizon-OC (the one Vista needs), and
  its Tinfoil zip.
- New: `-40mb` zips, for setups whose own kernel gave sysmodules 40 MB on
  emuMMC (UltraNX, Memory Kit's stripped kernel).
- New: zips for Nexus USB HATS NX3, which go beside Nexus's own Atmosphère.
  Not tested on hardware yet.
- Known issue: the earlier Horizon-OC zip didn't boot on one Erista (V1)
  Switch on firmware 23.5.0 (a green screen). The new one hasn't been tried on
  Erista yet.

### November 29, 2026

- First release: the Vita (`vita32*`), 3DS (`ctr32*`) and big 32-bit heap
  (`big32*`) layouts, and Autorun's low window. Zips with Horizon-OC 2.6.1,
  with and without Tinfoil.

## 1.12.1 (firmware up to 23.0.0)

### December 3, 2026

- New: `-40mb` zips (standard and Horizon-OC 2.6.0-rel), for setups whose own
  kernel gave sysmodules 40 MB on emuMMC (UltraNX, Memory Kit's stripped
  kernel, Atmosphère+) on firmware older than 23.0.0.

### December 1, 2026

- Fixed: Atmosphère could stop at boot with error 2001-0132 (in `am` or `hid`)
  on some setups, such as firmware 22.x with several sysmodules. Autorun's
  patch raised the kernel's thread limit for the whole console; it no longer
  does.
- New: `xenosphere-1.12.1.zip`, without Horizon-OC (the one Vista needs), and
  its Tinfoil zip.

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts, and Autorun's low
  window. Zips with Horizon-OC 2.6.0-rel, with and without Tinfoil.

## 1.12.0 (firmware up to 23.0.0)

### December 1, 2026

- Fixed: Atmosphère could stop at boot with error 2001-0132 (in `am` or `hid`)
  on some setups, such as firmware 22.x with several sysmodules. Autorun's
  patch raised the kernel's thread limit for the whole console; it no longer
  does.

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts, and Autorun's low
  window. Standard and Tinfoil zips. Horizon-OC skipped Atmosphère 1.12.0, so
  there is no Horizon-OC zip.

## 1.11.2 (firmware up to 22.5.0)

### December 1, 2026

- Fixed: with the Horizon-OC zip, Horizon-OC kept saying the KIP had been
  updated and never applied overclock or undervolt settings. `hoc.kip` is now
  built from the code Horizon-OC 2.5.1 was released from, not from its 3.0.0
  development code.
- New: `xenosphere-1.11.2.zip`, without Horizon-OC (the one Vista needs), and
  its Tinfoil zip.
- New: a `-40mb` zip, for setups whose own kernel gave sysmodules 40 MB on
  emuMMC (UltraNX, Memory Kit's stripped kernel).

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. Zips with
  Horizon-OC 2.5.1, with and without Tinfoil.

## 1.11.1 (firmware up to 22.1.0)

### December 1, 2026

- New: `xenosphere-1.11.1.zip`, without Horizon-OC (the one Vista needs), and
  its Tinfoil zip.

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. Zips with
  Horizon-OC 2.4.1, with and without Tinfoil.

## 1.11.0 (firmware up to 22.0.0)

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. A standard zip,
  and zips with Horizon-OC 1.2.0, with and without Tinfoil.

## 1.10.2 (firmware up to 21.2.0)

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. A standard zip,
  and zips with Horizon-OC 1.1.0, with and without Tinfoil.

## 1.10.1 (firmware up to 21.1.0)

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. Standard and
  Tinfoil zips. Horizon-OC's first release came after this Atmosphère, so
  there is no Horizon-OC zip.

## 1.10.0-prerelease (firmware up to 21.0.0)

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. Standard and
  Tinfoil zips. No Horizon-OC zip, as for 1.10.1.

## 1.9.5, 1.9.4, 1.9.3, 1.9.2 and 1.9.1 (firmware up to 20.5.0, 20.4.0, 20.3.0, 20.2.0 and 20.1.0)

### November 29, 2026

- First release: the Vita, 3DS and big 32-bit heap layouts. A standard zip
  each. No Horizon-OC zip, as for 1.10.1.
