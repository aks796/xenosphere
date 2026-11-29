#!/usr/bin/env python3
"""Xenosphere's icon and banner: a woven X (the stroke from top right passes
under the other) in satin silver on matte black, and the banner's lockup with
the name. Writes icon.svg, banner.svg and, with rsvg-convert, their .png
(icon 1024 and 256, banner 1280x640, GitHub's social preview size)."""

import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))


def mark(cx, cy, half, width, gap, uid):
    a1, a2 = (cx - half, cy - half), (cx + half, cy + half)  # over
    b1, b2 = (cx + half, cy - half), (cx - half, cy + half)  # under
    return f'''
  <defs>
    <linearGradient id="satin{uid}" x1="0" y1="{cy - half - width}" x2="0" y2="{cy + half + width}" gradientUnits="userSpaceOnUse">
      <stop offset="0" stop-color="#f5f6f8"/><stop offset="0.45" stop-color="#c8cbd1"/><stop offset="1" stop-color="#8b8e96"/>
    </linearGradient>
    <filter id="lift{uid}" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur in="SourceAlpha" stdDeviation="{width * 0.16:.1f}"/><feOffset dy="{width * 0.11:.1f}" result="s"/>
      <feFlood flood-color="#000" flood-opacity="0.6"/><feComposite in2="s" operator="in"/>
      <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <mask id="under{uid}" maskUnits="userSpaceOnUse" x="{cx - 2 * half}" y="{cy - 2 * half}" width="{4 * half}" height="{4 * half}">
      <rect x="{cx - 2 * half}" y="{cy - 2 * half}" width="{4 * half}" height="{4 * half}" fill="#fff"/>
      <line x1="{a1[0]}" y1="{a1[1]}" x2="{a2[0]}" y2="{a2[1]}" stroke="#000" stroke-width="{width + 2 * gap}"/>
    </mask>
  </defs>
  <g filter="url(#lift{uid})">
    <line x1="{b1[0]}" y1="{b1[1]}" x2="{b2[0]}" y2="{b2[1]}" stroke="url(#satin{uid})" stroke-width="{width}" mask="url(#under{uid})"/>
    <line x1="{a1[0]}" y1="{a1[1]}" x2="{a2[0]}" y2="{a2[1]}" stroke="url(#satin{uid})" stroke-width="{width}"/>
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
  <!-- Xenosphere: a woven X in satin silver on matte black (assets/make_art.py). -->{matte(1024, 1024, 260, 180, 1180)}{mark(512, 512, 200, 82, 26, "i")}
</svg>
'''

BANNER = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" viewBox="0 0 1280 640">
  <!-- Xenosphere's banner (assets/make_art.py). -->{matte(1280, 640, 300, 120, 1300)}{mark(232, 320, 104, 44, 14, "b")}
  <text x="402" y="338" font-family="Avenir Next" font-weight="200" font-size="78" letter-spacing="17" fill="#eef0f3">XENOSPHERE</text>
  <text x="406" y="392" font-family="Avenir Next" font-weight="400" font-size="23" letter-spacing="0.5" fill="#9a9ea7">One Atmosphère for the programs that run foreign code on the Switch</text>
  <text x="407" y="440" font-family="Avenir Next" font-weight="500" font-size="14" letter-spacing="5" fill="#666a73">PS VITA  \u00b7  3DS  \u00b7  WINDOWS  \u00b7  ANDROID</text>
</svg>
'''


def main():
    for name, svg in (("icon", ICON), ("banner", BANNER)):
        with open(os.path.join(HERE, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    run = lambda *a: subprocess.run(["rsvg-convert", *a], check=True, cwd=HERE)
    run("-w", "1024", "-h", "1024", "icon.svg", "-o", "icon.png")
    run("-w", "256", "-h", "256", "icon.svg", "-o", "icon-256.png")
    run("-w", "1280", "-h", "640", "banner.svg", "-o", "banner.png")


if __name__ == "__main__":
    main()
