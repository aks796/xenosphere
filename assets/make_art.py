#!/usr/bin/env python3
"""Xenosphere's icon and banner: a UFO in satin silver on matte black (xeno:
foreign, what lands from elsewhere), and the banner's lockup with
the name. Writes icon.svg, banner.svg and, with rsvg-convert, their .png
(icon 1024 and 256, banner 1280x640, GitHub's social preview size, and
banner-wide 1280x420, the README's)."""

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def mark(cx, cy, k, uid):
    """The UFO: a lens-shaped disc (its top flatter than its underside), a dome
    on it parted from the disc by a thin cut, a seam along the disc's rim and a
    faint beam below. k: the size (1 = a 600 px wide disc)."""
    X = lambda v: cx + v * k
    Y = lambda v: cy + v * k
    disc = f"M {X(-300)} {Y(0)} Q {X(0)} {Y(-118)} {X(300)} {Y(0)} Q {X(0)} {Y(112)} {X(-300)} {Y(0)} Z"
    dome = f"M {X(-128)} {Y(-30)} A {128 * k} {116 * k} 0 0 1 {X(128)} {Y(-30)} Z"
    beam = f"M {X(-74)} {Y(44)} L {X(74)} {Y(44)} L {X(205)} {Y(345)} L {X(-205)} {Y(345)} Z"
    seam = f"M {X(-270)} {Y(4)} Q {X(0)} {Y(26)} {X(270)} {Y(4)}"
    return f'''
  <defs>
    <linearGradient id="satin{uid}" x1="0" y1="{Y(-150)}" x2="0" y2="{Y(60)}" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#f5f6f8"/><stop offset="0.5" stop-color="#c8cbd1"/><stop offset="1" stop-color="#8b8e96"/>
    </linearGradient>
    <linearGradient id="beam{uid}" x1="0" y1="{Y(44)}" x2="0" y2="{Y(345)}" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#dfe6f5" stop-opacity="0.26"/><stop offset="1" stop-color="#dfe6f5" stop-opacity="0"/>
    </linearGradient>
    <filter id="soft{uid}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{5 * k:.1f}"/></filter>
    <filter id="lift{uid}" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="{14 * k:.1f}"/><feOffset dy="{10 * k:.1f}" result="s"/>
      <feFlood flood-color="#000" flood-opacity="0.6"/><feComposite in2="s" operator="in"/>
      <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <mask id="cut{uid}" maskUnits="userSpaceOnUse" x="{X(-400)}" y="{Y(-300)}" width="{800 * k}" height="{700 * k}">
      <rect x="{X(-400)}" y="{Y(-300)}" width="{800 * k}" height="{700 * k}" fill="#fff"/>
      <path d="{disc}" fill="#000" stroke="#000" stroke-width="{26 * k:.1f}"/>
    </mask>
  </defs>
  <path d="{beam}" fill="url(#beam{uid})" filter="url(#soft{uid})"/>
  <g filter="url(#lift{uid})">
    <path d="{dome}" fill="url(#satin{uid})" mask="url(#cut{uid})"/>
    <path d="{disc}" fill="url(#satin{uid})"/>
    <path d="{seam}" fill="none" stroke="#0c0d10" stroke-width="{7 * k:.1f}" stroke-linecap="round"/>
  </g>'''


def matte(w, h, lx, ly, r):
    return f'''
  <defs>
    <radialGradient id="matte" cx="{lx}" cy="{ly}" r="{r}" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#1e1f23"/><stop offset="0.55" stop-color="#121316"/><stop offset="1" stop-color="#0a0a0c"/>
    </radialGradient>
    <filter id="grain" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" result="n"/>
      <feColorMatrix in="n" type="saturate" values="0"/>
      <feComponentTransfer><feFuncA type="linear" slope="0.06"/></feComponentTransfer>
    </filter>
  </defs>
  <rect width="{w}" height="{h}" fill="url(#matte)"/>
  <rect width="{w}" height="{h}" filter="url(#grain)"/>'''


ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
  <!-- Xenosphere: a UFO in satin silver on matte black (assets/make_art.py). -->{matte(1024, 1024, 260, 180, 1180)}{mark(512, 430, 1.0, "i")}
</svg>
'''

BANNER = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" viewBox="0 0 1280 640">
  <!-- Xenosphere's banner (assets/make_art.py). -->{matte(1280, 640, 300, 120, 1300)}{mark(232, 300, 0.43, "b")}
  <text x="402" y="338" font-family="Avenir Next" font-weight="200" font-size="78" letter-spacing="17" fill="#eef0f3">XENOSPHERE</text>
  <text x="406" y="392" font-family="Avenir Next" font-weight="400" font-size="23" letter-spacing="0.5" fill="#9a9ea7">One Atmosphère for the programs that run foreign code on the Switch</text>
  <text x="407" y="440" font-family="Avenir Next" font-weight="500" font-size="14" letter-spacing="5" fill="#666a73">PS VITA  \u00b7  3DS  \u00b7  WINDOWS  \u00b7  ANDROID</text>
</svg>
'''


BANNER_WIDE = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="420" viewBox="0 0 1280 420">
  <!-- Xenosphere's README banner (assets/make_art.py). -->{matte(1280, 420, 300, 60, 1100)}{mark(258, 196, 0.36, "w")}
  <text x="416" y="214" font-family="Avenir Next" font-weight="200" font-size="70" letter-spacing="15" fill="#eef0f3">XENOSPHERE</text>
  <text x="420" y="262" font-family="Avenir Next" font-weight="400" font-size="21" letter-spacing="0.5" fill="#9a9ea7">One Atmosph\u00e8re for the programs that run foreign code on the Switch</text>
  <text x="421" y="304" font-family="Avenir Next" font-weight="500" font-size="13" letter-spacing="5" fill="#666a73">PS VITA  \u00b7  3DS  \u00b7  WINDOWS  \u00b7  ANDROID</text>
</svg>
'''


def main():
    for name, svg in (("icon", ICON), ("banner", BANNER), ("banner-wide", BANNER_WIDE)):
        with open(os.path.join(HERE, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    run = lambda *a: subprocess.run(["rsvg-convert", *a], check=True, cwd=HERE)
    run("-w", "1024", "-h", "1024", "icon.svg", "-o", "icon.png")
    run("-w", "256", "-h", "256", "icon.svg", "-o", "icon-256.png")
    run("-w", "1280", "-h", "640", "banner.svg", "-o", "banner.png")
    run("-w", "1280", "-h", "420", "banner-wide.svg", "-o", "banner-wide.png")


if __name__ == "__main__":
    main()
