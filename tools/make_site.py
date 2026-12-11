#!/usr/bin/env python3
"""Xenosphere's web page (docs/, for GitHub Pages): which Xenosphere to get
for the Atmosphère a Switch runs, and how to put it on the SD card. The
releases (one a version of Atmosphère, tagged with it) are read with the gh
CLI and written into the page, so it needs no API calls of its own.

    tools/make_site.py [--releases releases.json]

--releases: the output of `gh api repos/aks796/xenosphere/releases --paginate`
saved earlier (default: asked now). Writes docs/index.html, and copies
assets/icon-256.png and assets/banner.png next to it (icon, link preview),
and the release table between the README's markers. The page is in English,
Spanish and Brazilian Portuguese (TEXT and MSG in its script; ?lang=es or
?lang=pt picks one, otherwise the browser's language).

Its "Check your SD card's package3" reads a package3 in the browser (it is
never uploaded) and compares it with tools/package3_ids.json: run
tools/package3_ids.py first when there are new zips in out/release."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
REPO = "aks796/xenosphere"
IDS = os.path.join(HERE, "package3_ids.json")  # tools/package3_ids.py


def releases(path):
    if path:
        return json.load(open(path, encoding="utf-8"))
    out = subprocess.run(["gh", "api", f"repos/{REPO}/releases", "--paginate"], check=True, capture_output=True, text=True).stdout
    # --paginate joins the pages' arrays back to back.
    return json.loads("[" + out.strip().replace("][", ",").strip("[]") + "]")


def version_key(tag):
    nums = re.findall(r"\d+", tag)[:3]
    return tuple(int(n) for n in nums) + ((0,) if "prerelease" in tag else (1,))


def site_data(raw):
    out = []
    for r in raw:
        tag = r["tag_name"]
        m = re.search(r"firmware up to ([\d.]+)", r.get("name") or "")
        builds = []
        for a in r.get("assets", []):
            name = a["name"]
            # xenosphere-TAG[-nexus-NX][-hoc-HOC][-40mb][-tinfoil].zip
            m2 = re.fullmatch(r"xenosphere-" + re.escape(tag) + r"(?:-nexus-(nx\d+))?(?:-hoc-([\w.\-]+?))?(-40mb)?(-tinfoil)?\.zip", name)
            if not m2:
                continue
            builds.append({
                "file": name,
                "url": a["browser_download_url"],
                "size": a.get("size", 0),
                "sha256": (a.get("digest") or "").removeprefix("sha256:"),
                "nexus": (m2.group(1) or "").upper(),
                "hoc": m2.group(2) or "",
                "emummc40": bool(m2.group(3)),
                "tinfoil": bool(m2.group(4)),
            })
        builds.sort(key=lambda b: (b["nexus"], b["tinfoil"], b["emummc40"], b["hoc"] != ""))
        out.append({
            "tag": tag,
            "atmosphere": tag.removesuffix("-prerelease"),
            "firmware": m.group(1) if m else "",
            "prerelease": bool(r.get("prerelease")),
            "page": r["html_url"],
            "builds": builds,
        })
    out.sort(key=lambda r: version_key(r["tag"]), reverse=True)
    return out


def site_mark():
    """The page's mark: assets/make_art.py's own UFO, at 120 px."""
    sys.path.insert(0, os.path.join(ROOT, "assets"))
    from make_art import mark
    return '<svg viewBox="0 0 120 120" aria-hidden="true">' + mark(60, 44, 0.172, "w") + "</svg>"


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark">
<meta name="darkreader-lock">
<title>Xenosphere</title>
<meta name="description" content="Which Xenosphere to install for the Atmosphère your Switch runs, and how.">
<meta property="og:title" content="Xenosphere">
<meta property="og:description" content="Atmosphère, extended: for PS Vita, 3DS, Windows and Android software on the Switch.">
<meta property="og:image" content="banner.png">
<link rel="icon" href="icon.png">
<style>
:root {
  --bg: #0b0c0e; --panel: #131417; --panel2: #181a1e; --line: #24262b; --line2: #30333a;
  --text: #e9ebef; --soft: #a4a8b1; --dim: #6c707a; --accent: #d8dbe1; --ok: #9fd8b4; --warn: #f0c27b;
  --radius: 18px;
  /* Already dark: dark-mode extensions (Noir, Dark Reader) leave the page as it is. */
  color-scheme: dark;
}
* { box-sizing: border-box; }
html { background: var(--bg); }
body {
  margin: 0; color: var(--text); background: radial-gradient(1200px 700px at 18% -10%, #1b1c20 0%, var(--bg) 60%) no-repeat, var(--bg);
  font: 16px/1.6 "Avenir Next", "Segoe UI", system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}
main { max-width: 880px; margin: 0 auto; padding: 56px 20px 72px; }
a { color: var(--accent); }
header { display: flex; align-items: center; gap: 26px; margin-bottom: 52px; }
header svg { width: 96px; height: 96px; flex: none; }
h1 { margin: 0; font-weight: 200; font-size: clamp(34px, 7vw, 54px); letter-spacing: .32em; line-height: 1.05; }
header p { margin: 8px 0 0; color: var(--soft); }
section { background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); padding: 28px 30px; margin: 18px 0; }
h2 { margin: 0 0 6px; font-size: 13px; font-weight: 600; letter-spacing: .22em; text-transform: uppercase; color: var(--dim); }
h3 { margin: 0 0 14px; font-size: 22px; font-weight: 500; }
p { margin: 10px 0; color: var(--soft); }
.line {
  display: inline-flex; align-items: center; gap: 0; margin: 10px 0 4px; padding: 10px 16px; border-radius: 12px;
  background: #0e0f12; border: 1px solid var(--line2); font: 500 17px/1 ui-monospace, "SF Mono", Menlo, Consolas, monospace; color: var(--soft);
}
.line b { color: var(--text); font-weight: 600; background: #23262c; border-radius: 7px; padding: 3px 7px; margin: 0 1px; }
.parts { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 14px; }
.parts div { background: var(--panel2); border: 1px solid var(--line); border-radius: 12px; padding: 10px 14px; font-size: 14px; color: var(--soft); }
.parts strong { display: block; color: var(--text); font-weight: 600; font-size: 15px; }
label { display: block; color: var(--soft); font-size: 14px; margin-bottom: 8px; }
input[type=text] {
  width: 100%; padding: 14px 16px; border-radius: 12px; border: 1px solid var(--line2); background: #0e0f12; color: var(--text);
  font: 500 18px/1.2 ui-monospace, "SF Mono", Menlo, Consolas, monospace; outline: none;
}
input[type=text]:focus { border-color: #5d626d; box-shadow: 0 0 0 3px rgba(216,219,225,.08); }
.versions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.versions button {
  border: 1px solid var(--line2); background: var(--panel2); color: var(--soft); border-radius: 10px; padding: 7px 12px;
  font: 500 14px/1 ui-monospace, "SF Mono", Menlo, Consolas, monospace; cursor: pointer;
}
.versions button:hover { color: var(--text); border-color: #4a4e57; }
.versions button[aria-pressed="true"] { color: #0b0c0e; background: var(--accent); border-color: var(--accent); }
.versions button:disabled { opacity: .3; cursor: not-allowed; }
.versions button small { display: block; margin-top: 4px; font-size: 11px; color: var(--dim); }
.versions button[aria-pressed="true"] small { color: #3b3e45; }
#result { margin-top: 20px; }
.card { border: 1px solid var(--line2); border-radius: 14px; background: linear-gradient(180deg, #1a1c20, #141518); padding: 22px 24px; }
.card .title { font-size: 20px; font-weight: 500; color: var(--text); }
.card .meta { color: var(--soft); font-size: 14px; margin-top: 2px; }
.downloads { display: grid; gap: 10px; margin-top: 16px; }
.dl {
  display: flex; align-items: center; justify-content: space-between; gap: 14px; text-decoration: none; color: var(--text);
  border: 1px solid var(--line2); border-radius: 12px; padding: 12px 16px; background: #101114;
}
.dl:hover { border-color: #565b65; }
.dl.main { background: linear-gradient(180deg, #e9ebef, #c4c7cd); color: #0b0c0e; border-color: transparent; }
.dl .what { font-weight: 600; }
.dl .why { font-size: 13px; color: var(--soft); }
.dl.main .why { color: #3b3e45; }
.dl .size { font: 500 13px/1 ui-monospace, Menlo, monospace; color: var(--dim); white-space: nowrap; }
.dl.main .size { color: #3b3e45; }
.note { font-size: 14px; color: var(--dim); margin-top: 12px; overflow-wrap: anywhere; }
.note code { word-break: break-all; }
.notice { border-left: 3px solid var(--warn); padding: 4px 0 4px 14px; color: var(--soft); }
ol { margin: 8px 0 0; padding-left: 22px; color: var(--soft); }
li { margin: 8px 0; }
code { font: 500 14px ui-monospace, "SF Mono", Menlo, Consolas, monospace; color: var(--text); background: #1d1f24; border-radius: 6px; padding: 2px 6px; }
.langs { display: flex; justify-content: flex-end; gap: 6px; margin: -28px 0 22px; flex-wrap: wrap; }
.langs button {
  border: 1px solid var(--line2); background: transparent; color: var(--dim); border-radius: 999px; padding: 5px 12px;
  font-family: inherit; font-size: 13px; font-weight: 500; line-height: 1.2; cursor: pointer;
}
.langs button:hover { color: var(--text); border-color: #4a4e57; }
.langs button[aria-pressed="true"] { color: var(--text); background: var(--panel2); border-color: #4a4e57; }
.wizard { min-height: 420px; }
.wiz-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 32px; }
.back { border: 0; background: none; color: var(--soft); font-family: inherit; font-size: 15px; padding: 4px 0; cursor: pointer; }
.back:hover { color: var(--text); }
.back[hidden] { display: inline-block; visibility: hidden; }
.step-label { font-size: 13px; letter-spacing: .12em; text-transform: uppercase; color: var(--dim); margin-left: auto; }
.bar { height: 4px; border-radius: 2px; background: var(--line); margin: 12px 0 26px; overflow: hidden; }
.bar span { display: block; height: 100%; width: 0; background: var(--accent); border-radius: 2px; transition: width .3s ease; }
.screen { display: none; }
.screen.active { display: block; animation: screen-in .28s ease; }
@keyframes screen-in { from { opacity: 0; transform: translateX(14px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .screen.active { animation: none; } .bar span { transition: none; } }
.screen > h3 { font-size: 24px; margin-bottom: 18px; }
.screen.q .choices { grid-template-columns: 1fr; }
.screen.q .choices button { padding: 16px 18px; font-size: 16px; }
.primary {
  display: block; width: 100%; margin: 18px 0 0; padding: 14px 18px; border: 0; border-radius: 12px; cursor: pointer;
  background: linear-gradient(180deg, #e9ebef, #c4c7cd); color: #0b0c0e; font-family: inherit; font-size: 16px; font-weight: 600;
}
.primary:disabled { opacity: .35; cursor: default; }
.primary[hidden] { display: none; }
.linkish { border: 0; background: none; color: var(--accent); font-family: inherit; font-size: 14px; text-decoration: underline; cursor: pointer; padding: 0; }
.review { margin: 18px 0 0; }
.review div { display: grid; grid-template-columns: minmax(120px, 34%) 1fr; gap: 6px 14px; padding: 12px 0; border-top: 1px solid var(--line); }
.review div:last-child { border-bottom: 1px solid var(--line); }
.review dt { color: var(--dim); font-size: 14px; }
.review dd { margin: 0; display: flex; justify-content: space-between; gap: 12px; color: var(--text); }
.install { margin-top: 30px; }
.lines { display: block; margin: 6px 0; }
.lines code { display: block; width: fit-content; margin: 2px 0; }
#startOver { margin-top: 18px; }
@media (max-width: 640px) { .review div { grid-template-columns: 1fr; } }
.sub { font-size: 14px; color: var(--soft); margin: 14px 0 0; }
label.field { margin-top: 18px; }
#found { margin-top: 16px; }
#found .card { margin-top: 12px; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chips span { border: 1px solid var(--line2); background: var(--panel2); border-radius: 999px; padding: 5px 12px; font-size: 14px; color: var(--text); }
.q { margin-top: 22px; }
.q h4 { margin: 0 0 10px; font-size: 16px; font-weight: 500; color: var(--text); }
.choices { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 10px; }
.choices button {
  text-align: left; border: 1px solid var(--line2); background: var(--panel2); color: var(--text); border-radius: 12px;
  padding: 12px 14px; font-family: inherit; font-size: 15px; cursor: pointer;
}
.choices button strong { display: block; font-weight: 600; }
.choices button small { display: block; margin-top: 3px; font-size: 13px; color: var(--dim); }
.choices button:hover { border-color: #4a4e57; }
.choices button[aria-pressed="true"] { border-color: var(--accent); background: #24272d; box-shadow: inset 0 0 0 1px var(--accent); }
.why { margin: 14px 0 0; padding-left: 20px; color: var(--soft); font-size: 14px; }
.why li { margin: 4px 0; }
.checklist { list-style: none; margin: 6px 0 0; padding: 0; }
.checklist li { margin: 12px 0; }
.checklist label { display: flex; gap: 12px; align-items: flex-start; margin: 0; font-size: 15px; color: var(--soft); cursor: pointer; }
.checklist input { width: 20px; height: 20px; margin-top: 3px; flex: none; accent-color: var(--accent); }
.checklist input:checked + span { color: var(--dim); }
.progress { font-size: 14px; color: var(--dim); }
.ok { color: var(--ok); font-weight: 600; }
.drop {
  position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
  margin: 20px 0 0; padding: 38px 20px; border: 1.5px dashed #3c4048; border-radius: 14px; background: #0e0f12;
  text-align: center; cursor: pointer; transition: border-color .15s ease, background .15s ease;
}
.drop:hover, .drop.over { border-color: #6a6f7a; background: #121317; }
.drop:focus-within { border-color: #8a8f99; box-shadow: 0 0 0 3px rgba(216,219,225,.08); }
.drop input { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.drop strong { color: var(--text); font-weight: 600; font-size: 17px; }
.drop small { color: var(--dim); font-size: 14px; }
.drop code { font-size: 15px; }
.private { font-size: 13px; color: var(--dim); margin: 10px 0 0; }
#p3result .card { margin-top: 18px; }
#p3result .sub { margin-top: 10px; }
.ask { font-size: 14px; color: var(--dim); margin: 18px 0 0; }
footer { margin-top: 36px; color: var(--dim); font-size: 13px; text-align: center; }
@media (max-width: 640px) {
  main { padding: 36px 16px 56px; }
  header { flex-direction: column; align-items: flex-start; gap: 10px; margin-bottom: 34px; }
  header svg { width: 72px; height: 72px; margin-left: -8px; }
  .langs { margin: -16px 0 18px; justify-content: flex-start; }
  h1 { font-size: clamp(26px, 8.4vw, 40px); letter-spacing: .2em; }
  section { padding: 22px 18px; }
  .parts { grid-template-columns: 1fr; }
  .line { font-size: 15px; }
}
</style>
</head>
<body>
<main>
  <nav class="langs" id="langs" aria-label="Language"></nav>
  <header>
    __MARK__
    <div>
      <h1>XENOSPHERE</h1>
      <p data-t="tagline">Atmosphère, extended: for PS Vita, 3DS, Windows and Android software on the Switch.</p>
    </div>
  </header>

  <section class="wizard" id="wizard" aria-live="polite">
    <div class="wiz-top">
      <button type="button" class="back" id="back" data-t="back">‹ Back</button>
      <span class="step-label" id="stepLabel"></span>
    </div>
    <div class="bar" aria-hidden="true"><span id="bar"></span></div>

    <div class="screen" data-s="version">
      <h3 data-t="findTitle">Find your Atmosphère version</h3>
      <p data-t="findText">On the Switch, open <strong>System Settings › System</strong>. Under the console's name, <em>Current version</em> reads like this:</p>
      <div class="line">20.1.0&nbsp;|&nbsp;<b>AMS 1.12.2</b>&nbsp;|&nbsp;E</div>
      <div class="parts">
        <div data-t="partFw"><strong>20.1.0</strong>the system firmware</div>
        <div data-t="partAms"><strong>AMS 1.12.2</strong>your Atmosphère version: the one that matters here</div>
        <div data-t="partMmc"><strong>E or S</strong>emuMMC or sysMMC</div>
      </div>
      <label for="v" class="field" data-t="inputLabel">Type the whole line, or just the number after AMS</label>
      <input id="v" type="text" autocomplete="off" spellcheck="false" enterkeyhint="next" placeholder="20.1.0|AMS 1.12.2|E">
      <div id="found"></div>
      <button type="button" class="primary" id="continue" data-t="continue" disabled>Continue</button>
      <p class="sub" data-t="pickLabel">Or tap your Atmosphère version:</p>
      <div class="versions" id="versions" aria-label="Atmosphère versions"></div>
      <p class="ask"><span data-t="checkAsk">Not sure?</span> <button type="button" class="linkish" data-check data-t="checkLink">Check your SD card's package3</button></p>
    </div>

    <div class="screen" data-s="check">
      <h3 data-t="checkTitle">Check your SD card</h3>
      <p data-t="checkText">Put the SD card in your PC and drop its <code>atmosphere/package3</code> here. It's one 8 MB file, the part of Atmosphère that starts the Switch, and it shows which Atmosphère you have and whether a pack changed it.</p>
      <label class="drop" id="drop">
        <input type="file" id="p3">
        <strong data-t="dropTitle">Drop package3 here</strong>
        <small data-t="dropOr">or click to choose it</small>
      </label>
      <p class="private" data-t="private">The file stays on your computer: this page reads it in your browser and sends it nowhere.</p>
      <div id="p3result" aria-live="polite"></div>
      <button type="button" class="primary" id="p3go" data-t="continue" hidden>Continue</button>
    </div>

    <div class="screen q" data-s="pack" data-q="pack">
      <h3 data-t="qPack">Which Atmosphère do you run?</h3>
      <div class="choices">
        <button type="button" data-v="official" data-t="optOfficial"><strong>Official Atmosphère</strong><small>From Atmosphère's own release</small></button>
        <button type="button" data-v="hats" data-t="optHats"><strong>A pack with official Atmosphère</strong><small>HATS and other packs that keep Atmosphère as it is</small></button>
        <button type="button" data-v="kefir" data-t="optKefir"><strong>Kefir</strong><small>Kefir's own Atmosphère</small></button>
        <button type="button" data-v="nexus" data-t="optNexus"><strong>Nexus USB HATS</strong><small>Nexus's own Atmosphère, with games on a USB drive</small></button>
        <button type="button" data-v="ultra" data-t="optUltra"><strong>UltraNX</strong><small>Its version line says Ultra instead of AMS</small></button>
        <button type="button" data-v="other" data-t="optOther"><strong>Another pack, or not sure</strong><small>Its version line still says AMS</small></button>
      </div>
      <p class="ask"><span data-t="checkAsk">Not sure?</span> <button type="button" class="linkish" data-check data-t="checkLink">Check your SD card's package3</button></p>
    </div>
    <div class="screen q" data-s="nx" data-q="nx">
      <h3 data-t="qNx">Which Nexus pack is on your SD card?</h3>
      <p class="sub" data-t="nxHint">The zip you installed says, like <em>Nexus-NX3-Standard-HOC.zip</em>.</p>
      <div class="choices">
        <button type="button" data-v="match" id="nxThis"><strong>Nexus</strong></button>
        <button type="button" data-v="other" data-t="optNxOther"><strong>Another one, or not sure</strong><small>An older pack, or a newer one</small></button>
      </div>
    </div>
    <div class="screen q" data-s="hoc" data-q="hoc">
      <h3 data-t="qHoc">Do you overclock with Horizon-OC?</h3>
      <div class="choices">
        <button type="button" data-v="no" data-t="optHocNo"><strong>No</strong><small>Vista doesn't need it</small></button>
        <button type="button" data-v="yes" data-t="optHocYes"><strong>Yes</strong><small>There's a hoc.kip in atmosphere/kips</small></button>
      </div>
    </div>
    <div class="screen q" data-s="tin" data-q="tin">
      <h3 data-t="qTin">Is your Atmosphère patched for Tinfoil?</h3>
      <div class="choices">
        <button type="button" data-v="no" data-t="optTinNo"><strong>No, or not sure</strong><small>Most people</small></button>
        <button type="button" data-v="yes" data-t="optTinYes"><strong>Yes</strong><small>You installed a Tinfoil-patched Atmosphère</small></button>
      </div>
    </div>
    <div class="screen q" data-s="e40" data-q="e40">
      <h3 data-t="qE40">Did your sysmodules have 40 MB on emuMMC?</h3>
      <p class="sub" data-t="e40Hint">On firmware 20 to 22, some setups give sysmodules more memory on emuMMC than Atmosphère does: Memory Kit's stripped kernel, or packs like UltraNX. If yours did, its sysmodules may need it.</p>
      <div class="choices">
        <button type="button" data-v="no" data-t="optE40No"><strong>No, or not sure</strong><small>Atmosphère's own amount: most people</small></button>
        <button type="button" data-v="yes" data-t="optE40Yes"><strong>Yes</strong><small>The web browser then can't run on emuMMC</small></button>
      </div>
    </div>
    <div class="screen q" data-s="mmc" data-q="mmc">
      <h3 data-t="qMmc">Do you boot emuMMC or sysMMC?</h3>
      <div class="choices">
        <button type="button" data-v="E" data-t="optMmcE"><strong>emuMMC</strong><small>The version line ends in E</small></button>
        <button type="button" data-v="S" data-t="optMmcS"><strong>sysMMC</strong><small>The version line ends in S</small></button>
      </div>
    </div>
    <div class="screen q" data-s="boot" data-q="boot">
      <h3 data-t="qBoot">How do you start Atmosphère?</h3>
      <div class="choices">
        <button type="button" data-v="hekate" data-t="optHekate"><strong>Hekate</strong><small>Its menu, then a launch entry</small></button>
        <button type="button" data-v="fusee" data-t="optFusee"><strong>Fusée</strong><small>Straight from a payload or modchip</small></button>
        <button type="button" data-v="unsure" data-t="optBootUnsure"><strong>Not sure</strong><small>The steps cover both</small></button>
      </div>
    </div>

    <div class="screen" data-s="review">
      <h3 data-t="reviewTitle">Check your answers</h3>
      <p data-t="reviewText">Make sure these match your Switch, then get your file.</p>
      <dl class="review" id="review"></dl>
      <button type="button" class="primary" id="getFile" data-t="getFile">Get my Xenosphere</button>
    </div>

    <div class="screen" data-s="result">
      <h3 data-t="resultTitle">Your Xenosphere</h3>
      <div id="result"></div>
      <div id="install">
        <h3 class="install" data-t="installTitle">Install it</h3>
        <ul class="checklist" id="checklist"></ul>
        <p class="progress" id="progress" aria-live="polite"></p>
        <p class="sub" id="vistaGuide"></p>
        <p class="notice" id="afterUpdate"></p>
        <p class="sub" id="restore"></p>
      </div>
      <button type="button" class="linkish" id="startOver" data-t="startOver">Start over</button>
    </div>
  </section>

  <section>
    <h2 data-t="whatTitle">What it is</h2>
    <p data-t="whatText">Xenosphere is Atmosphère's own release with its kernel and Loader rebuilt for <a href="https://github.com/aks796/Vista">Vista</a> (PS Vita), a 3DS port in progress, <a href="https://github.com/autorunhq/autorun">Autorun</a> (Windows) and the <a href="https://github.com/aks796/android32">android32</a> ports. Each change applies only to the programs it names: the system and every other program run exactly as on the official release. Its source and build scripts are on <a href="https://github.com/__REPO__">GitHub</a>.</p>
  </section>

  <footer data-t="footer">Made by <a href="https://github.com/aks796">aks796</a>, who brought native 32-bit software to the Switch. Free, and supported on <a href="https://ko-fi.com/aks796">Ko-fi</a>.<br>Xenosphere is made from <a href="https://github.com/Atmosphere-NX/Atmosphere">Atmosphère</a> (GPL-2.0) and is not an Atmosphère release. Built __DATE__.</footer>
</main>

<script>
const RELEASES = __DATA__;
// What a package3 is checked against (tools/package3_ids.py): each official
// Atmosphère's parts, the package3 of each Xenosphere zip, and packs' own.
const IDS = __IDS__;
const REPO = "__REPO__";
const DISCORD = "https://discord.gg/aZfS5TEeTh";
// UltraNX shows "Ultra <version>" where Atmosphère shows "AMS <version>": the Atmosphère each is built on.
const ULTRANX = { "3.1": "1.12.2" };
const $ = id => document.getElementById(id);
const input = $("v"), list = $("versions");
const newest = RELEASES[0], oldest = RELEASES[RELEASES.length - 1];
const parts = v => v.split(".").map(Number);
const cmp = (a, b) => { const x = parts(a), y = parts(b); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0); return 0; };
const mb = n => n ? (n / 1048576).toFixed(1) + " MB" : "";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const REL = `<a href="https://github.com/${REPO}/releases">`;
const DISC = `<a href="${DISCORD}">`;
const GUIDE = '<a href="https://aks796.github.io/vista/">';
const NXREL = '<a href="https://github.com/TR4UNEXUS/Nexus-USB-HATS/releases">';
const nxLines = hoc => `<span class="lines"><code>kernel=atmosphere/mesosphere.bin</code>${hoc ? "" : "<code>kip1=atmosphere/kips/xenosphere-loader.kip</code>"}</span>`;

// The page in English, Spanish and Brazilian Portuguese. The HTML holds the
// English; TEXT has the other languages' versions of each data-t element, and
// MSG the text the script writes (values come in already escaped).
const LANGS = { en: ["English", "en"], es: ["Español", "es"], pt: ["Português", "pt-BR"] };
const TEXT = {
  es: {
    tagline: "Atmosphère ampliado: para software de PS Vita, 3DS, Windows y Android en la Switch.",
    step1: "Paso 1", step2: "Paso 2", step3: "Paso 3", step4: "Paso 4", whatTitle: "Qué es",
    findTitle: "Busca tu versión de Atmosphère",
    findText: "En la Switch, abre <strong>Configuración de la consola › Consola</strong>. Ahí, la <em>versión actual</em> se ve así:",
    partFw: "<strong>20.1.0</strong>el firmware de la consola",
    partAms: "<strong>AMS 1.12.2</strong>tu versión de Atmosphère: la que importa aquí",
    partMmc: "<strong>E o S</strong>emuMMC o sysMMC",
    inputLabel: "Escribe la línea completa, o solo el número después de AMS",
    pickLabel: "O toca tu versión de Atmosphère:",
    setupTitle: "Tu configuración",
    qPack: "¿Qué Atmosphère usas?",
    optOfficial: "<strong>Atmosphère oficial</strong><small>De la versión oficial de Atmosphère</small>",
    optHats: "<strong>Un pack con el Atmosphère oficial</strong><small>HATS y otros packs que no modifican Atmosphère</small>",
    optNexus: "<strong>Nexus USB HATS</strong><small>El Atmosphère propio de Nexus, con juegos en un disco USB</small>",
    qE40: "¿Tus sysmodules tenían 40 MB en emuMMC?",
    e40Hint: "En los firmwares 20 a 22, algunas configuraciones dan a los sysmodules más memoria en emuMMC que Atmosphère: el kernel «stripped» de Memory Kit, o packs como UltraNX. Si la tuya lo hacía, sus sysmodules pueden necesitarla.",
    optE40No: "<strong>No, o no estoy seguro</strong><small>La cantidad de Atmosphère: la mayoría</small>",
    optE40Yes: "<strong>Sí</strong><small>Entonces el navegador web no funciona en emuMMC</small>",
    qNx: "¿Qué pack de Nexus tienes en la tarjeta SD?",
    nxHint: "Lo dice el zip que instalaste, como <em>Nexus-NX3-Standard-HOC.zip</em>.",
    optNxOther: "<strong>Otro, o no estoy seguro</strong><small>Un pack más antiguo, o uno más nuevo</small>",
    optUltra: "<strong>UltraNX</strong><small>Su línea de versión dice Ultra en vez de AMS</small>",
    optKefir: "<strong>Kefir</strong><small>El Atmosphère propio de Kefir</small>",
    optOther: "<strong>Otro pack, o no estoy seguro</strong><small>Su línea de versión sigue diciendo AMS</small>",
    qHoc: "¿Haces overclock con Horizon-OC?",
    optHocNo: "<strong>No</strong><small>Vista no lo necesita</small>",
    optHocYes: "<strong>Sí</strong><small>Hay un hoc.kip en atmosphere/kips</small>",
    qTin: "¿Tu Atmosphère está parcheado para Tinfoil?",
    optTinNo: "<strong>No, o no estoy seguro</strong><small>Lo más común</small>",
    optTinYes: "<strong>Sí</strong><small>Instalaste un Atmosphère parcheado para Tinfoil</small>",
    qMmc: "¿Arrancas emuMMC o sysMMC?",
    optMmcE: "<strong>emuMMC</strong><small>La línea de versión termina en E</small>",
    optMmcS: "<strong>sysMMC</strong><small>La línea de versión termina en S</small>",
    qBoot: "¿Cómo inicias Atmosphère?",
    optHekate: "<strong>Hekate</strong><small>Su menú, y luego una entrada de arranque</small>",
    optFusee: "<strong>Fusée</strong><small>Directo desde un payload o modchip</small>",
    optBootUnsure: "<strong>No estoy seguro</strong><small>Los pasos cubren ambos</small>",
    resultTitle: "Tu Xenosphere",
    back: "‹ Atrás", continue: "Continuar", reviewTitle: "Revisa tus respuestas",
    reviewText: "Comprueba que coinciden con tu Switch y luego descarga tu archivo.", getFile: "Obtener mi Xenosphere", startOver: "Empezar de nuevo",
    installTitle: "Instálalo",
    checkAsk: "¿No estás seguro?", checkLink: "Revisa el package3 de tu tarjeta SD",
    checkTitle: "Revisa tu tarjeta SD",
    checkText: "Pon la tarjeta SD en tu PC y suelta aquí su <code>atmosphere/package3</code>. Es un solo archivo de 8 MB, la parte de Atmosphère que arranca la Switch, y muestra qué Atmosphère tienes y si un pack lo modificó.",
    dropTitle: "Suelta package3 aquí", dropOr: "o haz clic para elegirlo",
    private: "El archivo no sale de tu ordenador: esta página lo lee en tu navegador y no lo envía a ningún sitio.",
    whatText: 'Xenosphere es la versión oficial de Atmosphère con su kernel y su Loader recompilados para <a href="https://github.com/aks796/Vista">Vista</a> (PS Vita), un port de 3DS en desarrollo, <a href="https://github.com/autorunhq/autorun">Autorun</a> (Windows) y los ports de <a href="https://github.com/aks796/android32">android32</a>. Cada cambio afecta solo a los programas que nombra: el sistema y todos los demás programas funcionan exactamente igual que con la versión oficial. El código fuente y los scripts para compilarlo están en <a href="https://github.com/__REPO__">GitHub</a>.',
    footer: 'Hecho por <a href="https://github.com/aks796">aks796</a>, que trajo el software nativo de 32 bits a la Switch. Gratis, con apoyo en <a href="https://ko-fi.com/aks796">Ko-fi</a>.<br>Xenosphere está hecho a partir de <a href="https://github.com/Atmosphere-NX/Atmosphere">Atmosphère</a> (GPL-2.0) y no es una versión de Atmosphère. Compilado el __DATE__.',
  },
  pt: {
    tagline: "Atmosphère ampliado: para software de PS Vita, 3DS, Windows e Android no Switch.",
    step1: "Passo 1", step2: "Passo 2", step3: "Passo 3", step4: "Passo 4", whatTitle: "O que é",
    findTitle: "Descubra sua versão do Atmosphère",
    findText: "No Switch, abra <strong>Configurações do console › Sistema</strong>. Lá, a <em>versão atual</em> aparece assim:",
    partFw: "<strong>20.1.0</strong>o firmware do console",
    partAms: "<strong>AMS 1.12.2</strong>sua versão do Atmosphère: é ela que importa aqui",
    partMmc: "<strong>E ou S</strong>emuMMC ou sysMMC",
    inputLabel: "Digite a linha inteira, ou só o número depois de AMS",
    pickLabel: "Ou toque na sua versão do Atmosphère:",
    setupTitle: "Sua configuração",
    qPack: "Qual Atmosphère você usa?",
    optOfficial: "<strong>Atmosphère oficial</strong><small>Da versão oficial do Atmosphère</small>",
    optHats: "<strong>Um pack com o Atmosphère oficial</strong><small>HATS e outros packs que não mudam o Atmosphère</small>",
    optNexus: "<strong>Nexus USB HATS</strong><small>O Atmosphère próprio do Nexus, com jogos num drive USB</small>",
    qE40: "Seus sysmodules tinham 40 MB no emuMMC?",
    e40Hint: "Nos firmwares 20 a 22, algumas configurações dão aos sysmodules mais memória no emuMMC do que o Atmosphère: o kernel “stripped” do Memory Kit, ou packs como o UltraNX. Se a sua dava, os sysmodules dela podem precisar disso.",
    optE40No: "<strong>Não, ou não tenho certeza</strong><small>A quantidade do Atmosphère: a maioria</small>",
    optE40Yes: "<strong>Sim</strong><small>Aí o navegador da web não funciona no emuMMC</small>",
    qNx: "Qual pack do Nexus está no seu cartão SD?",
    nxHint: "O zip que você instalou diz, como <em>Nexus-NX3-Standard-HOC.zip</em>.",
    optNxOther: "<strong>Outro, ou não tenho certeza</strong><small>Um pack mais antigo, ou um mais novo</small>",
    optUltra: "<strong>UltraNX</strong><small>A linha de versão diz Ultra em vez de AMS</small>",
    optKefir: "<strong>Kefir</strong><small>O Atmosphère próprio do Kefir</small>",
    optOther: "<strong>Outro pack, ou não tenho certeza</strong><small>A linha de versão ainda diz AMS</small>",
    qHoc: "Você faz overclock com o Horizon-OC?",
    optHocNo: "<strong>Não</strong><small>O Vista não precisa dele</small>",
    optHocYes: "<strong>Sim</strong><small>Há um hoc.kip em atmosphere/kips</small>",
    qTin: "Seu Atmosphère tem o patch para o Tinfoil?",
    optTinNo: "<strong>Não, ou não tenho certeza</strong><small>A maioria das pessoas</small>",
    optTinYes: "<strong>Sim</strong><small>Você instalou um Atmosphère com o patch do Tinfoil</small>",
    qMmc: "Você inicia o emuMMC ou o sysMMC?",
    optMmcE: "<strong>emuMMC</strong><small>A linha de versão termina em E</small>",
    optMmcS: "<strong>sysMMC</strong><small>A linha de versão termina em S</small>",
    qBoot: "Como você inicia o Atmosphère?",
    optHekate: "<strong>Hekate</strong><small>O menu dele, e depois uma entrada de boot</small>",
    optFusee: "<strong>Fusée</strong><small>Direto de um payload ou modchip</small>",
    optBootUnsure: "<strong>Não tenho certeza</strong><small>Os passos cobrem os dois</small>",
    resultTitle: "Seu Xenosphere",
    back: "‹ Voltar", continue: "Continuar", reviewTitle: "Confira suas respostas",
    reviewText: "Confira se batem com o seu Switch e depois baixe o seu arquivo.", getFile: "Obter meu Xenosphere", startOver: "Começar de novo",
    installTitle: "Instale",
    checkAsk: "Não tem certeza?", checkLink: "Confira o package3 do seu cartão SD",
    checkTitle: "Confira seu cartão SD",
    checkText: "Coloque o cartão SD no PC e solte aqui o <code>atmosphere/package3</code> dele. É um arquivo só, de 8 MB, a parte do Atmosphère que inicia o Switch, e ele mostra qual Atmosphère você tem e se um pack o mudou.",
    dropTitle: "Solte o package3 aqui", dropOr: "ou clique para escolher",
    private: "O arquivo não sai do seu computador: esta página o lê no seu navegador e não o envia para lugar nenhum.",
    whatText: 'O Xenosphere é a versão oficial do Atmosphère com o kernel e o Loader recompilados para o <a href="https://github.com/aks796/Vista">Vista</a> (PS Vita), um port de 3DS em andamento, o <a href="https://github.com/autorunhq/autorun">Autorun</a> (Windows) e os ports do <a href="https://github.com/aks796/android32">android32</a>. Cada mudança vale só para os programas que ela cita: o sistema e todos os outros programas rodam exatamente como na versão oficial. O código-fonte e os scripts de build estão no <a href="https://github.com/__REPO__">GitHub</a>.',
    footer: 'Feito por <a href="https://github.com/aks796">aks796</a>, que trouxe software nativo de 32 bits para o Switch. Gratuito, com apoio pelo <a href="https://ko-fi.com/aks796">Ko-fi</a>.<br>O Xenosphere é feito a partir do <a href="https://github.com/Atmosphere-NX/Atmosphere">Atmosphère</a> (GPL-2.0) e não é uma versão do Atmosphère. Compilado em __DATE__.',
  },
};
const MSG = {
  en: {
    placeholder: "20.1.0|AMS 1.12.2|E", versions: "Atmosphère versions", upTo: f => "Firmware up to " + f,
    fwChip: f => `Firmware ${f}`, amsChip: a => `Atmosphère ${a}`, ultraChip: u => `UltraNX ${u}`, mmcE: "emuMMC", mmcS: "sysMMC",
    ultraKnown: (u, a) => `UltraNX ${u} is built on Atmosphère ${a}.`,
    ultraUnknown: u => `UltraNX ${u}: its release notes say which Atmosphère it's built on. Tap that version below.`,
    tooNew: (q, n) => `There is no Xenosphere for Atmosphère ${q} yet: the newest is for ${n}. Watch the ${REL}releases</a>, or keep Atmosphère ${n} for now.`,
    tooOld: (o, n, nf) => `Xenosphere starts at Atmosphère ${o}. Update Atmosphère first (to ${n} if your firmware is ${nf} or older), then come back.`,
    none: q => `There is no Xenosphere made for Atmosphère ${q}. Check the version on the Switch: the ones there are are listed above.`,
    over: (a, f, q) => `Atmosphère ${a} supports firmware up to ${f}, and this Switch has ${q}. Update Atmosphère first, then come back.`,
    noFw: (q, n, nf) => `No Atmosphère release supports firmware ${q} yet: the newest, ${n}, goes up to ${nf}.`,
    fwOnly: (q, a, b) => a === b ? `Firmware ${q} runs Atmosphère ${a}. Tap the Atmosphère version you have below (the number after AMS).`
                                 : `Firmware ${q} runs Atmosphère ${a} to ${b}. Tap the one you have below (the number after AMS).`,
    cardTitle: a => `Xenosphere for Atmosphère ${a}`,
    meta: f => `System firmware up to ${f}`,
    pre: " · pre-release: not tested on hardware with every version yet",
    download: f => `Download ${f}`,
    files: "All files of this release, and its notes:",
    whyStandard: "The standard build: what Vista needs.",
    whyHoc: h => `With Horizon-OC ${h}'s loader (hoc.kip), built from that release's own code.`,
    whyTin: "With the Tinfoil change.",
    whyE40: "With 40 MB for sysmodules on emuMMC, as UltraNX's and Memory Kit's kernels give. With it, the web browser can't run on emuMMC.",
    e40S: "The 40 MB change only applies on emuMMC, so on sysMMC this is the zip to take.",
    whyUltraKip: "UltraNX's own hoc.kip and Ultra-Tuner settings stay: this zip doesn't touch them.",
    whyUltraS: "On sysMMC, UltraNX gives sysmodules no extra memory, so the standard zip matches it.",
    noE40: `There's no 40 MB zip for this Atmosphère yet, so this is the standard one. If the pack's sysmodules don't start with it, ask on ${DISC}Vista's Discord</a>.`,
    noE40With: `There's no 40 MB zip with Horizon-OC or Tinfoil for this Atmosphère, so this one gives sysmodules Atmosphère's own amount. If they don't start with it, take the plain 40 MB zip from ${REL}the release</a> instead, or ask on ${DISC}Vista's Discord</a>.`,
    noHoc: "There's no Horizon-OC zip for this Atmosphère, so this one leaves your hoc.kip as it is: Vista still runs, with a bit less memory.",
    noTin: "There's no Tinfoil zip for this Atmosphère, so this is the standard one.",
    skipKip: "This release only has Horizon-OC zips: from it, copy only package3 and mesosphere.bin, and leave out kips/hoc.kip.",
    otherPack: `If your pack changes Atmosphère's kernel itself, ask on ${DISC}Vista's Discord</a> before installing.`,
    cBackup: "Make a folder named <code>xenosphere-backup</code> at the root of the SD card and copy into it your current <code>atmosphere/package3</code>, plus <code>atmosphere/mesosphere.bin</code> and <code>atmosphere/kips/hoc.kip</code> if you have them. Nothing loads from that folder.",
    restore: "To go back: copy the files in <code>xenosphere-backup</code> back to where they were, and delete <code>atmosphere/mesosphere.bin</code> if you had none before (Fusée would still load Xenosphere's kernel from it).",
    cConnect: "Open the SD card on a PC: with a card reader, or with Hekate's USB mode (<em>Tools › USB Tools › SD Card</em>). <strong>Not DBI</strong> or another MTP app: it can leave the old file in place without an error.",
    cCopy: hoc => `Open the zip's <code>atmosphere</code> folder and copy what's in it into the SD card's <code>atmosphere</code> folder: <code>package3</code> and <code>mesosphere.bin</code>${hoc ? ", and <code>kips/hoc.kip</code> into its <code>kips</code> folder" : ""}, replacing those files when asked. <strong>Never replace or delete the SD card's <code>atmosphere</code> folder itself</strong>: your settings, mods and sysmodules are in it. On a Mac, Finder's <em>Replace</em> on a folder deletes everything in it, so drag the files, not the folders.`,
    cCopyNoKip: "Open the zip and copy <code>atmosphere/package3</code> and <code>atmosphere/mesosphere.bin</code> into the SD card's <code>atmosphere</code> folder, replacing the old ones. Leave out <code>kips</code>. <strong>Never replace or delete the SD card's <code>atmosphere</code> folder itself</strong>: your settings, mods and sysmodules are in it. On a Mac, Finder's <em>Replace</em> on a folder deletes everything in it, so drag the files, not the folders.",
    cHekate: hoc => `In <code>bootloader/hekate_ipl.ini</code>, the entry you start has <code>pkg3=atmosphere/package3</code> (or <code>fss0=</code>), no <code>kernel=</code> line${hoc ? ", and <code>kip1=atmosphere/kips/hoc.kip</code>" : ""}. Change it if not.`,
    cHekateMaybe: hoc => `If you start from Hekate: in <code>bootloader/hekate_ipl.ini</code>, the entry you start has <code>pkg3=atmosphere/package3</code> (or <code>fss0=</code>), no <code>kernel=</code> line${hoc ? ", and <code>kip1=atmosphere/kips/hoc.kip</code>" : ""}. Fusée needs nothing.`,
    cEject: "Eject the card on the PC, put it back in the Switch and start Atmosphère the way you always do.",
    cCheck: a => `Check: System Settings › System still shows <strong>AMS ${a}</strong>, and Vista starts without saying Xenosphere is missing.`,
    cCheckUltra: "Check: Vista starts without saying Xenosphere is missing.",
    progress: (n, t) => `${n} of ${t} done`,
    stepOf: (n, t) => `Question ${n} of ${t}`, reviewStep: "Review", doneStep: "Your file", change: "Change",
    rVersion: "Atmosphère version", r_pack: "Atmosphère you run", r_nx: "Nexus pack", r_hoc: "Horizon-OC", r_tin: "Tinfoil", r_e40: "40 MB on emuMMC", r_mmc: "emuMMC or sysMMC", r_boot: "Starts with",
    allDone: "All done. Enjoy your games!",
    vistaGuide: `Setting up Vista? Its ${GUIDE}setup guide</a> goes on from here.`,
    afterUpdate: "After every update of Atmosphère or your pack, come back here: the update puts the official <code>package3</code> back, and Vista says Xenosphere is missing.",
    packTitle: n => `${n} has Xenosphere built in`,
    kefirText: "Kefir 943 and newer come with Xenosphere's changes, so there's nothing to install from here. On an older Kefir, update it to its latest release.",
    nexusText: "Nexus NX4 has two Xenosphere editions: <strong>Nexus-themed HOC + Xenosphere</strong>, and the same with CardsNX. Install one with Nexus's installer, then start Vista from <strong>Hekate › Launch › CFW (emuMMC)</strong>. Nexus's other editions don't include Xenosphere.",
    packFw: (n, max, fw) => `${n} supports firmware up to ${max}. For firmware ${fw}, wait for a ${n} release that supports it.`,
    packDont: n => `Don't copy a Xenosphere zip over ${n}: it replaces ${n}'s own package3.`,
    kefirLink: "Kefir's latest release", nexusLink: "Nexus NX4's release",
    nxThis: n => `<strong>Nexus ${n}</strong><small>Its zip was named Nexus-${n}-…</small>`,
    nxFor: (n, a) => `Nexus ${n} (Atmosphère ${a})`,
    noNexus: (a, list) => `There's no Xenosphere for a Nexus pack on Atmosphère ${a}.` + (list ? ` There is one for ${list}: update Nexus with ${NXREL}its installer</a>, then come back.` : ""),
    nxOther: n => `Xenosphere's Nexus zip replaces one of Nexus ${n}'s files, so it fits only ${n}. With an older pack, update Nexus to ${n} with ${NXREL}its installer</a> (it keeps your USB library), then come back. With a newer one, there's no zip for it yet: watch the ${REL}releases</a>, or ask on ${DISC}Vista's Discord</a>.`,
    nxNoZip: n => `There's no Xenosphere zip for that Nexus ${n} pack yet. Ask on ${DISC}Vista's Discord</a>.`,
    whyNexus: n => `For Nexus ${n}: its USB support and its own package3 stay as they are.`,
    whyNexusHoc: h => `With Horizon-OC ${h}'s loader (hoc.kip), the version in Nexus's HOC packs.`,
    cBackupNexus: hoc => `Make a folder named <code>xenosphere-backup</code> at the root of the SD card and copy into it <code>atmosphere/kips/nexus-loader.kip</code>${hoc ? ", <code>atmosphere/kips/hoc.kip</code>" : ""} and <code>bootloader/hekate_ipl.ini</code>. Nothing loads from that folder.`,
    cCopyNexus: hoc => `Open the zip's <code>atmosphere</code> folder and copy what's in it into the SD card's <code>atmosphere</code> folder, each file to the same place, replacing files when asked. It replaces <code>nexus-loader.kip</code>${hoc ? " and <code>hoc.kip</code>" : ""} and adds <code>mesosphere.bin</code>${hoc ? "" : " and <code>xenosphere-loader.kip</code>"}. Nexus's <code>package3</code> stays. <strong>Never replace or delete the SD card's <code>atmosphere</code> folder itself</strong>: your settings, mods and sysmodules are in it. On a Mac, Finder's <em>Replace</em> on a folder deletes everything in it, so drag the files, not the folders.`,
    cHekateNexus: hoc => `In <code>bootloader/hekate_ipl.ini</code>, find every entry with <code>kip1=atmosphere/kips/nexus-loader.kip</code> (emuMMC and sysMMC) and add under its <code>pkg3=</code> line: ${nxLines(hoc)}Leave the other lines, and the Stock entry, as they are.`,
    cCheckNexus: a => `Check: System Settings › System still shows <strong>AMS ${a}</strong>, a game on your USB drive still starts, and Vista starts without saying Xenosphere is missing.`,
    afterUpdateNexus: n => `This zip fits Nexus ${n} only. Before you update Nexus, take the lines you added out of hekate_ipl.ini (a Nexus on a newer Atmosphère won't start with this kernel), then come back here for the zip that fits the new one.`,
    restoreNexus: hoc => `To go back: copy the files in <code>xenosphere-backup</code> back to where they were (hekate_ipl.ini too), and delete <code>atmosphere/mesosphere.bin</code>${hoc ? "" : " and <code>atmosphere/kips/xenosphere-loader.kip</code>"}.`,
    checkStep: "SD card check", and: "and", fromCard: "from your package3", p3Reading: "Reading package3…",
    p3NotP3: "That isn't a package3. Pick the file named <code>package3</code> (8 MB, no extension) in the SD card's <code>atmosphere</code> folder.",
    p3MacDot: "That's one of the hidden files a Mac leaves next to the files it copies. Pick <code>package3</code> itself.",
    p3NoCrypto: "This browser can't read the file here. Try another browser, or go back and answer the questions.",
    p3Meta: (f, g) => `Firmware up to ${f} · git ${g}`,
    p3Official: a => `Official Atmosphère ${a}`,
    p3OfficialText: "Atmosphère's own package3, with nothing changed. Xenosphere's is the same file with its own kernel and Loader in it.",
    p3Xeno: a => `Xenosphere ${a}`,
    p3XenoText: f => `It's already on the card (from ${f}). If Vista still says Xenosphere is missing, the Switch isn't starting from this file: in Hekate, the entry you start needs <code>pkg3=atmosphere/package3</code> (or <code>fss0=</code>) and no <code>kernel=</code> line. Continue to get it again, or another kind of it.`,
    p3XenoOld: a => `Xenosphere ${a}, an older build`,
    p3XenoOldText: "Not the one on the releases page now. Continue to get the current one.",
    p3NexusText: "Nexus's own Atmosphère, with its USB support. Xenosphere has a zip made for it.",
    p3Changed: a => `Atmosphère ${a}, changed`,
    p3ChangedOne: (p, x) => `One part of it isn't Atmosphère's own: ${p}. ${x ? "A pack changed it, or an older Xenosphere did." : "A pack changed it."}`,
    p3ChangedMany: (p, x) => `Some parts of it aren't Atmosphère's own: ${p}. ${x ? "A pack changed them, or an older Xenosphere did." : "A pack changed them."}`,
    p3Fork: (g, a, o) => `It was built from changed source code: git ${g}, where Atmosphère ${a}'s own is ${o}.`,
    p3Differs: (s, c) => `The Switch said AMS ${s}, but the card has Atmosphère ${c}. The card's is the one that starts next, so this goes with ${c}.`,
    changedNote: p => `Xenosphere's package3 replaces yours, so those changes to its ${p} go. If a pack made them, ask on ${DISC}Vista's Discord</a> before installing.`,
  },
  es: {
    placeholder: "20.1.0|AMS 1.12.2|E", versions: "Versiones de Atmosphère", upTo: f => "Firmware hasta " + f,
    fwChip: f => `Firmware ${f}`, amsChip: a => `Atmosphère ${a}`, ultraChip: u => `UltraNX ${u}`, mmcE: "emuMMC", mmcS: "sysMMC",
    ultraKnown: (u, a) => `UltraNX ${u} usa Atmosphère ${a}.`,
    ultraUnknown: u => `UltraNX ${u}: sus notas de versión dicen qué Atmosphère usa. Toca esa versión abajo.`,
    tooNew: (q, n) => `Todavía no hay Xenosphere para Atmosphère ${q}: el más nuevo es para ${n}. Atento a las ${REL}releases</a>, o quédate en Atmosphère ${n} por ahora.`,
    tooOld: (o, n, nf) => `Xenosphere empieza en Atmosphère ${o}. Primero actualiza Atmosphère (a ${n} si tu firmware es ${nf} o anterior) y luego vuelve.`,
    none: q => `No hay un Xenosphere hecho para Atmosphère ${q}. Revisa la versión en la Switch: las que existen están arriba.`,
    over: (a, f, q) => `Atmosphère ${a} es compatible con firmware hasta ${f}, y esta Switch tiene ${q}. Primero actualiza Atmosphère y luego vuelve.`,
    noFw: (q, n, nf) => `Todavía ninguna versión de Atmosphère es compatible con el firmware ${q}: la más nueva, ${n}, llega hasta ${nf}.`,
    fwOnly: (q, a, b) => a === b ? `El firmware ${q} usa Atmosphère ${a}. Toca abajo la versión de Atmosphère que tienes (el número después de AMS).`
                                 : `El firmware ${q} usa Atmosphère ${a} a ${b}. Toca abajo la que tienes (el número después de AMS).`,
    cardTitle: a => `Xenosphere para Atmosphère ${a}`,
    meta: f => `Firmware de la consola hasta ${f}`,
    pre: " · prerelease: todavía no se probó en la consola con todas las versiones",
    download: f => `Descargar ${f}`,
    files: "Todos los archivos de esta versión y sus notas:",
    whyStandard: "La versión estándar: la que necesita Vista.",
    whyHoc: h => `Con el loader de Horizon-OC ${h} (hoc.kip), compilado del código de esa versión.`,
    whyTin: "Con el cambio de Tinfoil.",
    whyE40: "Con 40 MB para los sysmodules en emuMMC, como dan los kernels de UltraNX y Memory Kit. Con él, el navegador web no funciona en emuMMC.",
    e40S: "Los 40 MB solo cambian algo en emuMMC, así que en sysMMC este es el zip que necesitas.",
    whyUltraKip: "El hoc.kip de UltraNX y los ajustes de Ultra-Tuner se quedan: este zip no los toca.",
    whyUltraS: "En sysMMC, UltraNX no da memoria extra a los sysmodules, así que el zip estándar es igual.",
    noE40: `Todavía no hay zip de 40 MB para este Atmosphère, así que este es el estándar. Si los sysmodules del pack no arrancan con él, pregunta en el ${DISC}Discord de Vista</a>.`,
    noE40With: `No hay zip de 40 MB con Horizon-OC o Tinfoil para este Atmosphère, así que este da a los sysmodules la cantidad de Atmosphère. Si no arrancan con él, usa el zip de 40 MB sencillo de ${REL}la versión</a>, o pregunta en el ${DISC}Discord de Vista</a>.`,
    noHoc: "No hay zip de Horizon-OC para este Atmosphère, así que este deja tu hoc.kip como está: Vista funciona igual, con un poco menos de memoria.",
    noTin: "No hay zip de Tinfoil para este Atmosphère, así que este es el estándar.",
    skipKip: "Esta versión solo tiene zips de Horizon-OC: copia solo package3 y mesosphere.bin, y deja fuera kips/hoc.kip.",
    otherPack: `Si tu pack modifica el kernel de Atmosphère, pregunta en el ${DISC}Discord de Vista</a> antes de instalar.`,
    cBackup: "Crea una carpeta llamada <code>xenosphere-backup</code> en la raíz de la tarjeta SD y copia en ella tu <code>atmosphere/package3</code> actual, y también <code>atmosphere/mesosphere.bin</code> y <code>atmosphere/kips/hoc.kip</code> si los tienes. Nada se carga desde esa carpeta.",
    restore: "Para volver atrás: copia los archivos de <code>xenosphere-backup</code> a donde estaban, y borra <code>atmosphere/mesosphere.bin</code> si antes no tenías uno (Fusée seguiría cargando el kernel de Xenosphere desde ahí).",
    cConnect: "Abre la tarjeta SD en el PC: con un lector de tarjetas o con el modo USB de Hekate (<em>Tools › USB Tools › SD Card</em>). <strong>No uses DBI</strong> ni otra app MTP: puede dejar el archivo viejo sin dar ningún error.",
    cCopy: hoc => `Abre la carpeta <code>atmosphere</code> del zip y copia lo que tiene dentro en la carpeta <code>atmosphere</code> de la tarjeta SD: <code>package3</code> y <code>mesosphere.bin</code>${hoc ? ", y <code>kips/hoc.kip</code> en su carpeta <code>kips</code>" : ""}, reemplazando esos archivos cuando te pregunte. <strong>Nunca reemplaces ni borres la carpeta <code>atmosphere</code> de la tarjeta SD</strong>: ahí están tus ajustes, mods y sysmodules. En un Mac, <em>Reemplazar</em> en una carpeta borra todo lo que tiene dentro, así que arrastra los archivos, no las carpetas.`,
    cCopyNoKip: "Abre el zip y copia <code>atmosphere/package3</code> y <code>atmosphere/mesosphere.bin</code> a la carpeta <code>atmosphere</code> de la SD, reemplazando los viejos. Deja fuera <code>kips</code>. <strong>Nunca reemplaces ni borres la carpeta <code>atmosphere</code> de la tarjeta SD</strong>: ahí están tus ajustes, mods y sysmodules. En un Mac, <em>Reemplazar</em> en una carpeta borra todo lo que tiene dentro, así que arrastra los archivos, no las carpetas.",
    cHekate: hoc => `En <code>bootloader/hekate_ipl.ini</code>, la entrada que arrancas tiene <code>pkg3=atmosphere/package3</code> (o <code>fss0=</code>), ninguna línea <code>kernel=</code>${hoc ? " y <code>kip1=atmosphere/kips/hoc.kip</code>" : ""}. Cámbiala si no.`,
    cHekateMaybe: hoc => `Si arrancas desde Hekate: en <code>bootloader/hekate_ipl.ini</code>, la entrada que arrancas tiene <code>pkg3=atmosphere/package3</code> (o <code>fss0=</code>), ninguna línea <code>kernel=</code>${hoc ? " y <code>kip1=atmosphere/kips/hoc.kip</code>" : ""}. Fusée no necesita nada.`,
    cEject: "Expulsa la tarjeta en el PC, vuelve a ponerla en la Switch e inicia Atmosphère como siempre.",
    cCheck: a => `Comprueba: Configuración de la consola › Consola sigue mostrando <strong>AMS ${a}</strong>, y Vista arranca sin decir que falta Xenosphere.`,
    cCheckUltra: "Comprueba: Vista arranca sin decir que falta Xenosphere.",
    progress: (n, t) => `${n} de ${t} hechos`,
    stepOf: (n, t) => `Pregunta ${n} de ${t}`, reviewStep: "Revisión", doneStep: "Tu archivo", change: "Cambiar",
    rVersion: "Versión de Atmosphère", r_pack: "Atmosphère que usas", r_nx: "Pack de Nexus", r_hoc: "Horizon-OC", r_tin: "Tinfoil", r_e40: "40 MB en emuMMC", r_mmc: "emuMMC o sysMMC", r_boot: "Inicias con",
    allDone: "Listo. ¡A jugar!",
    vistaGuide: `¿Vas a instalar Vista? Su ${GUIDE}guía de instalación</a> (en inglés) sigue desde aquí.`,
    afterUpdate: "Después de cada actualización de Atmosphère o de tu pack, vuelve aquí: la actualización vuelve a poner el <code>package3</code> oficial, y Vista dice que falta Xenosphere.",
    packTitle: n => `${n} ya trae Xenosphere`,
    kefirText: "Kefir 943 y posteriores ya traen los cambios de Xenosphere, así que no hay nada que instalar desde aquí. Si tu Kefir es más antiguo, actualízalo a su última versión.",
    nexusText: "Nexus NX4 tiene dos ediciones con Xenosphere: <strong>Nexus-themed HOC + Xenosphere</strong>, y la misma con CardsNX. Instala una con el instalador de Nexus y abre Vista desde <strong>Hekate › Launch › CFW (emuMMC)</strong>. Las otras ediciones de Nexus no traen Xenosphere.",
    packFw: (n, max, fw) => `${n} funciona con el firmware hasta ${max}. Para el firmware ${fw}, espera a una versión de ${n} que lo admita.`,
    packDont: n => `No copies un zip de Xenosphere encima de ${n}: reemplaza el package3 propio de ${n}.`,
    kefirLink: "La última versión de Kefir", nexusLink: "La versión NX4 de Nexus",
    nxThis: n => `<strong>Nexus ${n}</strong><small>Su zip se llamaba Nexus-${n}-…</small>`,
    nxFor: (n, a) => `Nexus ${n} (Atmosphère ${a})`,
    noNexus: (a, list) => `No hay Xenosphere para un pack de Nexus con Atmosphère ${a}.` + (list ? ` Hay uno para ${list}: actualiza Nexus con ${NXREL}su instalador</a> y vuelve aquí.` : ""),
    nxOther: n => `El zip de Xenosphere para Nexus reemplaza un archivo de Nexus ${n}, así que solo sirve para ${n}. Con un pack más antiguo, actualiza Nexus a ${n} con ${NXREL}su instalador</a> (conserva tu biblioteca USB) y vuelve aquí. Con uno más nuevo, todavía no hay zip: sigue las ${REL}versiones</a> o pregunta en el ${DISC}Discord de Vista</a>.`,
    nxNoZip: n => `Todavía no hay un zip de Xenosphere para ese pack de Nexus ${n}. Pregunta en el ${DISC}Discord de Vista</a>.`,
    whyNexus: n => `Para Nexus ${n}: su soporte USB y su propio package3 se quedan como están.`,
    whyNexusHoc: h => `Con el loader de Horizon-OC ${h} (hoc.kip), la versión de los packs HOC de Nexus.`,
    cBackupNexus: hoc => `Crea una carpeta llamada <code>xenosphere-backup</code> en la raíz de la tarjeta SD y copia en ella <code>atmosphere/kips/nexus-loader.kip</code>${hoc ? ", <code>atmosphere/kips/hoc.kip</code>" : ""} y <code>bootloader/hekate_ipl.ini</code>. Nada se carga desde esa carpeta.`,
    cCopyNexus: hoc => `Abre la carpeta <code>atmosphere</code> del zip y copia lo que tiene dentro en la carpeta <code>atmosphere</code> de la tarjeta SD, cada archivo en el mismo sitio, reemplazando los archivos cuando te pregunte. Reemplaza <code>nexus-loader.kip</code>${hoc ? " y <code>hoc.kip</code>" : ""} y añade <code>mesosphere.bin</code>${hoc ? "" : " y <code>xenosphere-loader.kip</code>"}. El <code>package3</code> de Nexus se queda. <strong>Nunca reemplaces ni borres la carpeta <code>atmosphere</code> de la tarjeta SD</strong>: ahí están tus ajustes, mods y sysmodules. En un Mac, <em>Reemplazar</em> en una carpeta borra todo lo que tiene dentro, así que arrastra los archivos, no las carpetas.`,
    cHekateNexus: hoc => `En <code>bootloader/hekate_ipl.ini</code>, busca cada entrada con <code>kip1=atmosphere/kips/nexus-loader.kip</code> (emuMMC y sysMMC) y añade debajo de su línea <code>pkg3=</code>: ${nxLines(hoc)}Deja como están las demás líneas y la entrada Stock.`,
    cCheckNexus: a => `Comprueba: Configuración de la consola › Consola sigue mostrando <strong>AMS ${a}</strong>, un juego de tu disco USB sigue abriendo, y Vista arranca sin decir que falta Xenosphere.`,
    afterUpdateNexus: n => `Este zip solo sirve para Nexus ${n}. Antes de actualizar Nexus, quita de hekate_ipl.ini las líneas que añadiste (un Nexus con un Atmosphère más nuevo no arranca con este kernel) y luego vuelve aquí por el zip que le corresponda.`,
    restoreNexus: hoc => `Para volver atrás: copia los archivos de <code>xenosphere-backup</code> a donde estaban (también hekate_ipl.ini), y borra <code>atmosphere/mesosphere.bin</code>${hoc ? "" : " y <code>atmosphere/kips/xenosphere-loader.kip</code>"}.`,
    checkStep: "Revisión de la SD", and: "y", fromCard: "según tu package3", p3Reading: "Leyendo package3…",
    p3NotP3: "Eso no es un package3. Elige el archivo llamado <code>package3</code> (8 MB, sin extensión) en la carpeta <code>atmosphere</code> de la tarjeta SD.",
    p3MacDot: "Ese es uno de los archivos ocultos que un Mac deja junto a los archivos que copia. Elige el propio <code>package3</code>.",
    p3NoCrypto: "Este navegador no puede leer el archivo aquí. Prueba con otro navegador, o vuelve atrás y responde las preguntas.",
    p3Meta: (f, g) => `Firmware hasta ${f} · git ${g}`,
    p3Official: a => `Atmosphère ${a} oficial`,
    p3OfficialText: "El package3 propio de Atmosphère, sin ningún cambio. El de Xenosphere es el mismo archivo con su propio kernel y su Loader dentro.",
    p3Xeno: a => `Xenosphere ${a}`,
    p3XenoText: f => `Ya está en la tarjeta (de ${f}). Si Vista sigue diciendo que falta Xenosphere, la Switch no arranca desde este archivo: en Hekate, la entrada que arrancas necesita <code>pkg3=atmosphere/package3</code> (o <code>fss0=</code>) y ninguna línea <code>kernel=</code>. Continúa para descargarlo otra vez, o en otra variante.`,
    p3XenoOld: a => `Xenosphere ${a}, una versión anterior`,
    p3XenoOldText: "No es la que está ahora en la página de releases. Continúa para descargar la actual.",
    p3NexusText: "El Atmosphère propio de Nexus, con su soporte USB. Xenosphere tiene un zip hecho para él.",
    p3Changed: a => `Atmosphère ${a}, modificado`,
    p3ChangedOne: (p, x) => `Una parte no es la de Atmosphère: ${p}. ${x ? "La cambió un pack, o un Xenosphere anterior." : "La cambió un pack."}`,
    p3ChangedMany: (p, x) => `Algunas partes no son las de Atmosphère: ${p}. ${x ? "Las cambió un pack, o un Xenosphere anterior." : "Las cambió un pack."}`,
    p3Fork: (g, a, o) => `Se compiló a partir de código modificado: git ${g}, y el de Atmosphère ${a} es ${o}.`,
    p3Differs: (s, c) => `La Switch decía AMS ${s}, pero la tarjeta tiene Atmosphère ${c}. El de la tarjeta es el que arranca la próxima vez, así que se usa ${c}.`,
    changedNote: p => `El package3 de Xenosphere reemplaza el tuyo, y con él los cambios en ${p}. Si los hizo un pack, pregunta en el ${DISC}Discord de Vista</a> antes de instalar.`,
  },
  pt: {
    placeholder: "20.1.0|AMS 1.12.2|E", versions: "Versões do Atmosphère", upTo: f => "Firmware até " + f,
    fwChip: f => `Firmware ${f}`, amsChip: a => `Atmosphère ${a}`, ultraChip: u => `UltraNX ${u}`, mmcE: "emuMMC", mmcS: "sysMMC",
    ultraKnown: (u, a) => `O UltraNX ${u} usa o Atmosphère ${a}.`,
    ultraUnknown: u => `UltraNX ${u}: as notas de versão dele dizem qual Atmosphère ele usa. Toque nessa versão abaixo.`,
    tooNew: (q, n) => `Ainda não existe Xenosphere para o Atmosphère ${q}: o mais novo é para o ${n}. Fique de olho nas ${REL}releases</a>, ou continue no Atmosphère ${n} por enquanto.`,
    tooOld: (o, n, nf) => `O Xenosphere começa no Atmosphère ${o}. Primeiro atualize o Atmosphère (para o ${n} se o seu firmware for ${nf} ou anterior) e depois volte.`,
    none: q => `Não existe um Xenosphere feito para o Atmosphère ${q}. Confira a versão no Switch: as que existem estão listadas acima.`,
    over: (a, f, q) => `O Atmosphère ${a} suporta firmware até ${f}, e este Switch tem o ${q}. Primeiro atualize o Atmosphère e depois volte.`,
    noFw: (q, n, nf) => `Ainda nenhuma versão do Atmosphère suporta o firmware ${q}: a mais nova, ${n}, vai até ${nf}.`,
    fwOnly: (q, a, b) => a === b ? `O firmware ${q} usa o Atmosphère ${a}. Toque abaixo na versão do Atmosphère que você tem (o número depois de AMS).`
                                 : `O firmware ${q} usa do Atmosphère ${a} ao ${b}. Toque abaixo na que você tem (o número depois de AMS).`,
    cardTitle: a => `Xenosphere para Atmosphère ${a}`,
    meta: f => `Firmware do console até ${f}`,
    pre: " · pré-lançamento: ainda não testado no console com todas as versões",
    download: f => `Baixar ${f}`,
    files: "Todos os arquivos desta versão e as notas dela:",
    whyStandard: "A versão padrão: a que o Vista precisa.",
    whyHoc: h => `Com o loader do Horizon-OC ${h} (hoc.kip), feito a partir do código dessa versão.`,
    whyTin: "Com a mudança do Tinfoil.",
    whyE40: "Com 40 MB para os sysmodules no emuMMC, como os kernels do UltraNX e do Memory Kit dão. Com ele, o navegador da web não funciona no emuMMC.",
    e40S: "Os 40 MB só mudam algo no emuMMC, então no sysMMC este é o zip certo.",
    whyUltraKip: "O hoc.kip do UltraNX e as configurações do Ultra-Tuner continuam: este zip não mexe neles.",
    whyUltraS: "No sysMMC, o UltraNX não dá memória extra aos sysmodules, então o zip padrão é igual.",
    noE40: `Ainda não existe zip de 40 MB para este Atmosphère, então este é o padrão. Se os sysmodules do pack não iniciarem com ele, pergunte no ${DISC}Discord do Vista</a>.`,
    noE40With: `Não existe zip de 40 MB com Horizon-OC ou Tinfoil para este Atmosphère, então este dá aos sysmodules a quantidade do Atmosphère. Se eles não iniciarem com ele, use o zip de 40 MB simples da ${REL}versão</a>, ou pergunte no ${DISC}Discord do Vista</a>.`,
    noHoc: "Não existe zip do Horizon-OC para este Atmosphère, então este deixa o seu hoc.kip como está: o Vista roda do mesmo jeito, com um pouco menos de memória.",
    noTin: "Não existe zip do Tinfoil para este Atmosphère, então este é o padrão.",
    skipKip: "Esta versão só tem zips do Horizon-OC: copie só o package3 e o mesosphere.bin, e deixe de fora kips/hoc.kip.",
    otherPack: `Se o seu pack muda o kernel do Atmosphère, pergunte no ${DISC}Discord do Vista</a> antes de instalar.`,
    cBackup: "Crie uma pasta chamada <code>xenosphere-backup</code> na raiz do cartão SD e copie para ela o seu <code>atmosphere/package3</code> atual, e também <code>atmosphere/mesosphere.bin</code> e <code>atmosphere/kips/hoc.kip</code> se você tiver. Nada é carregado dessa pasta.",
    restore: "Para voltar: copie os arquivos de <code>xenosphere-backup</code> de volta para onde estavam, e apague <code>atmosphere/mesosphere.bin</code> se você não tinha um antes (o Fusée continuaria carregando o kernel do Xenosphere dele).",
    cConnect: "Abra o cartão SD no PC: com um leitor de cartão ou com o modo USB do Hekate (<em>Tools › USB Tools › SD Card</em>). <strong>Não use o DBI</strong> nem outro app MTP: ele pode deixar o arquivo antigo no lugar sem dar erro.",
    cCopy: hoc => `Abra a pasta <code>atmosphere</code> do zip e copie o que tem dentro para a pasta <code>atmosphere</code> do cartão SD: <code>package3</code> e <code>mesosphere.bin</code>${hoc ? ", e <code>kips/hoc.kip</code> para a pasta <code>kips</code> dela" : ""}, substituindo esses arquivos quando perguntar. <strong>Nunca substitua nem apague a pasta <code>atmosphere</code> do cartão SD</strong>: suas configurações, mods e sysmodules estão nela. No Mac, <em>Substituir</em> em uma pasta apaga tudo o que tem dentro, então arraste os arquivos, não as pastas.`,
    cCopyNoKip: "Abra o zip e copie <code>atmosphere/package3</code> e <code>atmosphere/mesosphere.bin</code> para a pasta <code>atmosphere</code> do SD, substituindo os antigos. Deixe de fora <code>kips</code>. <strong>Nunca substitua nem apague a pasta <code>atmosphere</code> do cartão SD</strong>: suas configurações, mods e sysmodules estão nela. No Mac, <em>Substituir</em> em uma pasta apaga tudo o que tem dentro, então arraste os arquivos, não as pastas.",
    cHekate: hoc => `Em <code>bootloader/hekate_ipl.ini</code>, a entrada que você inicia tem <code>pkg3=atmosphere/package3</code> (ou <code>fss0=</code>), nenhuma linha <code>kernel=</code>${hoc ? " e <code>kip1=atmosphere/kips/hoc.kip</code>" : ""}. Se não, mude.`,
    cHekateMaybe: hoc => `Se você inicia pelo Hekate: em <code>bootloader/hekate_ipl.ini</code>, a entrada que você inicia tem <code>pkg3=atmosphere/package3</code> (ou <code>fss0=</code>), nenhuma linha <code>kernel=</code>${hoc ? " e <code>kip1=atmosphere/kips/hoc.kip</code>" : ""}. O Fusée não precisa de nada.`,
    cEject: "Ejete o cartão no PC, coloque de volta no Switch e inicie o Atmosphère como sempre.",
    cCheck: a => `Confira: Configurações do console › Sistema continua mostrando <strong>AMS ${a}</strong>, e o Vista abre sem dizer que o Xenosphere está faltando.`,
    cCheckUltra: "Confira: o Vista abre sem dizer que o Xenosphere está faltando.",
    progress: (n, t) => `${n} de ${t} feitos`,
    stepOf: (n, t) => `Pergunta ${n} de ${t}`, reviewStep: "Revisão", doneStep: "Seu arquivo", change: "Mudar",
    rVersion: "Versão do Atmosphère", r_pack: "Atmosphère que você usa", r_nx: "Pack do Nexus", r_hoc: "Horizon-OC", r_tin: "Tinfoil", r_e40: "40 MB no emuMMC", r_mmc: "emuMMC ou sysMMC", r_boot: "Inicia com",
    allDone: "Tudo pronto. Bom jogo!",
    vistaGuide: `Vai instalar o Vista? O ${GUIDE}guia de instalação</a> dele (em inglês) continua daqui.`,
    afterUpdate: "Depois de cada atualização do Atmosphère ou do seu pack, volte aqui: a atualização coloca o <code>package3</code> oficial de volta, e o Vista diz que o Xenosphere está faltando.",
    packTitle: n => `O ${n} já vem com o Xenosphere`,
    kefirText: "O Kefir 943 e mais novos já vêm com as mudanças do Xenosphere, então não há nada para instalar daqui. Se o seu Kefir for mais antigo, atualize para a última versão.",
    nexusText: "O Nexus NX4 tem duas edições com o Xenosphere: <strong>Nexus-themed HOC + Xenosphere</strong>, e a mesma com CardsNX. Instale uma com o instalador do Nexus e abra o Vista em <strong>Hekate › Launch › CFW (emuMMC)</strong>. As outras edições do Nexus não trazem o Xenosphere.",
    packFw: (n, max, fw) => `O ${n} funciona com o firmware até ${max}. Para o firmware ${fw}, espere uma versão do ${n} que o suporte.`,
    packDont: n => `Não copie um zip do Xenosphere por cima do ${n}: ele substitui o package3 próprio do ${n}.`,
    kefirLink: "A última versão do Kefir", nexusLink: "A versão NX4 do Nexus",
    nxThis: n => `<strong>Nexus ${n}</strong><small>O zip dele se chamava Nexus-${n}-…</small>`,
    nxFor: (n, a) => `Nexus ${n} (Atmosphère ${a})`,
    noNexus: (a, list) => `Não há Xenosphere para um pack do Nexus com o Atmosphère ${a}.` + (list ? ` Há um para ${list}: atualize o Nexus com ${NXREL}o instalador dele</a> e volte aqui.` : ""),
    nxOther: n => `O zip do Xenosphere para o Nexus substitui um arquivo do Nexus ${n}, então ele só serve para o ${n}. Com um pack mais antigo, atualize o Nexus para o ${n} com ${NXREL}o instalador dele</a> (ele mantém sua biblioteca USB) e volte aqui. Com um mais novo, ainda não há zip para ele: acompanhe as ${REL}versões</a> ou pergunte no ${DISC}Discord do Vista</a>.`,
    nxNoZip: n => `Ainda não há um zip do Xenosphere para esse pack do Nexus ${n}. Pergunte no ${DISC}Discord do Vista</a>.`,
    whyNexus: n => `Para o Nexus ${n}: o suporte USB e o package3 próprio dele ficam como estão.`,
    whyNexusHoc: h => `Com o loader do Horizon-OC ${h} (hoc.kip), a versão dos packs HOC do Nexus.`,
    cBackupNexus: hoc => `Crie uma pasta chamada <code>xenosphere-backup</code> na raiz do cartão SD e copie para ela <code>atmosphere/kips/nexus-loader.kip</code>${hoc ? ", <code>atmosphere/kips/hoc.kip</code>" : ""} e <code>bootloader/hekate_ipl.ini</code>. Nada é carregado dessa pasta.`,
    cCopyNexus: hoc => `Abra a pasta <code>atmosphere</code> do zip e copie o que tem dentro para a pasta <code>atmosphere</code> do cartão SD, cada arquivo no mesmo lugar, substituindo os arquivos quando perguntar. Ele substitui <code>nexus-loader.kip</code>${hoc ? " e <code>hoc.kip</code>" : ""} e adiciona <code>mesosphere.bin</code>${hoc ? "" : " e <code>xenosphere-loader.kip</code>"}. O <code>package3</code> do Nexus fica. <strong>Nunca substitua nem apague a pasta <code>atmosphere</code> do cartão SD</strong>: suas configurações, mods e sysmodules estão nela. No Mac, <em>Substituir</em> em uma pasta apaga tudo o que tem dentro, então arraste os arquivos, não as pastas.`,
    cHekateNexus: hoc => `Em <code>bootloader/hekate_ipl.ini</code>, encontre cada entrada com <code>kip1=atmosphere/kips/nexus-loader.kip</code> (emuMMC e sysMMC) e adicione embaixo da linha <code>pkg3=</code> dela: ${nxLines(hoc)}Deixe as outras linhas, e a entrada Stock, como estão.`,
    cCheckNexus: a => `Confira: Configurações do console › Sistema continua mostrando <strong>AMS ${a}</strong>, um jogo do seu drive USB continua abrindo, e o Vista abre sem dizer que o Xenosphere está faltando.`,
    afterUpdateNexus: n => `Este zip só serve para o Nexus ${n}. Antes de atualizar o Nexus, tire do hekate_ipl.ini as linhas que você adicionou (um Nexus com um Atmosphère mais novo não inicia com este kernel), e depois volte aqui para pegar o zip que serve para o novo.`,
    restoreNexus: hoc => `Para voltar: copie os arquivos de <code>xenosphere-backup</code> de volta para onde estavam (o hekate_ipl.ini também), e apague <code>atmosphere/mesosphere.bin</code>${hoc ? "" : " e <code>atmosphere/kips/xenosphere-loader.kip</code>"}.`,
    checkStep: "Conferência do SD", and: "e", fromCard: "pelo seu package3", p3Reading: "Lendo o package3…",
    p3NotP3: "Isso não é um package3. Escolha o arquivo chamado <code>package3</code> (8 MB, sem extensão) na pasta <code>atmosphere</code> do cartão SD.",
    p3MacDot: "Esse é um dos arquivos ocultos que o Mac deixa ao lado dos arquivos que copia. Escolha o próprio <code>package3</code>.",
    p3NoCrypto: "Este navegador não consegue ler o arquivo aqui. Tente outro navegador, ou volte e responda as perguntas.",
    p3Meta: (f, g) => `Firmware até ${f} · git ${g}`,
    p3Official: a => `Atmosphère ${a} oficial`,
    p3OfficialText: "O package3 do próprio Atmosphère, sem nenhuma mudança. O do Xenosphere é o mesmo arquivo com o kernel e o Loader dele dentro.",
    p3Xeno: a => `Xenosphere ${a}`,
    p3XenoText: f => `Ele já está no cartão (do ${f}). Se o Vista ainda diz que o Xenosphere está faltando, o Switch não está iniciando por este arquivo: no Hekate, a entrada que você inicia precisa de <code>pkg3=atmosphere/package3</code> (ou <code>fss0=</code>) e nenhuma linha <code>kernel=</code>. Continue para baixá-lo de novo, ou em outra variante.`,
    p3XenoOld: a => `Xenosphere ${a}, uma versão anterior`,
    p3XenoOldText: "Não é a que está na página de releases agora. Continue para baixar a atual.",
    p3NexusText: "O Atmosphère próprio do Nexus, com o suporte USB dele. O Xenosphere tem um zip feito para ele.",
    p3Changed: a => `Atmosphère ${a}, modificado`,
    p3ChangedOne: (p, x) => `Uma parte dele não é a do Atmosphère: ${p}. ${x ? "Um pack a mudou, ou um Xenosphere anterior." : "Um pack a mudou."}`,
    p3ChangedMany: (p, x) => `Algumas partes dele não são as do Atmosphère: ${p}. ${x ? "Um pack as mudou, ou um Xenosphere anterior." : "Um pack as mudou."}`,
    p3Fork: (g, a, o) => `Ele foi compilado a partir de código modificado: git ${g}, e o do Atmosphère ${a} é ${o}.`,
    p3Differs: (s, c) => `O Switch dizia AMS ${s}, mas o cartão tem o Atmosphère ${c}. O do cartão é o que inicia da próxima vez, então vale o ${c}.`,
    changedNote: p => `O package3 do Xenosphere substitui o seu, e junto as mudanças em ${p}. Se foi um pack que as fez, pergunte no ${DISC}Discord do Vista</a> antes de instalar.`,
  },
};

const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
                set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };
function firstLang() {
  const asked = (new URLSearchParams(location.search).get("lang") || "").slice(0, 2).toLowerCase();
  if (LANGS[asked]) return asked;
  const kept = store.get("xenosphere-lang");
  if (kept && LANGS[kept]) return kept;
  for (const l of navigator.languages || [navigator.language || ""]) {
    const c = String(l).slice(0, 2).toLowerCase();
    if (LANGS[c]) return c;
  }
  return "en";
}
let lang = firstLang();
const m = (k, ...a) => { const v = (MSG[lang] && k in MSG[lang] ? MSG[lang] : MSG.en)[k]; return typeof v === "function" ? v(...a) : v; };

// The answers so far. The version line fills ams, fw and mmc; UltraNX's line
// ("23.5.0|Ultra 3.1|RC1|E") fills ultra and the pack too.
// found: what a checked package3 said ({ label, pack, changed }), kept while the pack answer is its.
const st = { ams: "", fw: "", mmc: "", ultra: "", pack: "", nx: "", hoc: "", tin: "", e40: "", boot: "", found: null, checks: new Set() };

// "1.12.2" is Atmosphère's version, "20.1.0" a firmware's (theirs start at 13).
function parse(text) {
  const t = text.trim(), out = { ams: "", fw: "", mmc: "", ultra: "" };
  const ams = t.match(/AMS\s*v?(\d+\.\d+\.\d+)/i);
  const ultra = t.match(/Ultra\s*v?(\d+(?:\.\d+)*)/i);
  const first = t.match(/^v?(\d+\.\d+\.\d+)/);
  const mmc = t.match(/\|\s*([ES])\s*$/i);
  if (ams) out.ams = ams[1];
  if (ultra) {
    out.ultra = ultra[1];
    if (!out.ams && ULTRANX[ultra[1]]) out.ams = ULTRANX[ultra[1]];
  }
  if (first && first[1] !== out.ams) {
    if (parts(first[1])[0] >= 2) out.fw = first[1];
    else if (!out.ams) out.ams = first[1];
  }
  if (mmc) out.mmc = mmc[1].toUpperCase();
  return out;
}

const release = () => RELEASES.find(x => x.atmosphere === st.ams);
const notice = msg => `<div class="card"><p class="notice" style="margin:0">${msg}</p></div>`;

// Step 1: what was read from the line, and whether there is a Xenosphere for it.
// Returns the release when the next steps can follow.
function renderFound() {
  const found = $("found");
  for (const b of list.children) {
    b.setAttribute("aria-pressed", st.ams && b.dataset.v === st.ams ? "true" : "false");
    // With a firmware typed in, the Atmosphères that don't run it are dimmed and can't be picked.
    const x = RELEASES.find(rel => rel.atmosphere === b.dataset.v);
    b.disabled = !!(st.fw && x && x.firmware && cmp(st.fw, x.firmware) > 0);
  }
  const chips = [];
  if (st.fw) chips.push(m("fwChip", esc(st.fw)));
  if (st.ultra) chips.push(m("ultraChip", esc(st.ultra)));
  if (st.ams) chips.push(m("amsChip", esc(st.ams)));
  if (st.mmc) chips.push(m(st.mmc === "E" ? "mmcE" : "mmcS"));
  let html = chips.length ? `<div class="chips">${chips.map(c => `<span>${c}</span>`).join("")}</div>` : "";
  const r = release();
  if (st.ultra) html += `<p class="sub">${ULTRANX[st.ultra] ? m("ultraKnown", esc(st.ultra), esc(ULTRANX[st.ultra])) : m("ultraUnknown", esc(st.ultra))}</p>`;
  if (!st.ams && st.fw) {
    const fits = RELEASES.filter(x => x.firmware && cmp(st.fw, x.firmware) <= 0);
    found.innerHTML = html + notice(fits.length ? m("fwOnly", esc(st.fw), esc(fits[fits.length - 1].atmosphere), esc(fits[0].atmosphere))
                                                : m("noFw", esc(st.fw), esc(newest.atmosphere), esc(newest.firmware)));
    return null;
  }
  if (!st.ams) { found.innerHTML = html; return null; }
  if (!r) {
    const msg = cmp(st.ams, newest.atmosphere) > 0 ? m("tooNew", esc(st.ams), esc(newest.atmosphere))
              : cmp(st.ams, oldest.atmosphere) < 0 ? m("tooOld", esc(oldest.atmosphere), esc(newest.atmosphere), esc(newest.firmware))
              : m("none", esc(st.ams));
    found.innerHTML = html + notice(msg);
    return null;
  }
  if (st.fw && r.firmware && cmp(st.fw, r.firmware) > 0) {
    found.innerHTML = html + notice(m("over", esc(r.atmosphere), esc(r.firmware), esc(st.fw)));
    return null;
  }
  found.innerHTML = html;
  return r;
}

let parseMmcFromLine = false;
// Packs that come with Xenosphere: Kefir 943 (Atmosphère 1.12.3) and Nexus NX4's Xenosphere editions (1.12.2).
const PACKS = {
  kefir: { name: "Kefir", fw: "23.6.0", url: "https://github.com/rashevskyv/kefir/releases/latest" },
  nexus: { name: "Nexus", fw: "23.5.0", url: "https://github.com/TR4UNEXUS/Nexus-USB-HATS/releases/tag/vNX4" },
};
const QUESTIONS = ["pack", "nx", "hoc", "tin", "e40", "mmc", "boot"];
// The Nexus release a release's Nexus zips are for (the newest, if there are several).
const nexusOf = r => (r && r.builds.filter(b => b.nexus).map(b => b.nexus).sort((a, b) => parseInt(b.slice(2)) - parseInt(a.slice(2)))[0]) || "";

// The screens for these answers, in order: the version, the questions that
// matter for this release and these answers, the review and the result.
function flow(guess = false) {
  const r = release(), f = ["version"];
  if (!versionOk && !guess) return f;
  f.push("pack");
  // guess: for counting the questions before they are answered, the usual path (no UltraNX).
  const pack = st.pack || (guess ? "official" : "");
  // Packs with Xenosphere built in: their own release, not a zip from here.
  if (PACKS[pack]) {
    f.push("review", "result");
    return f;
  }
  if (pack && pack !== "ultra") {
    if (!r || r.builds.some(b => b.hoc)) f.push("hoc");
    f.push("tin");
    // 40 MB on emuMMC: only where a -40mb zip exists, not on sysMMC, and not on
    // firmware 23.0.0 and newer (Atmosphère 1.12.1+ gives 40 MB there itself).
    const fw23 = st.fw && cmp(st.fw, "23.0.0") >= 0;
    if (r && r.builds.some(b => b.emummc40 && !b.nexus) && !(parseMmcFromLine && st.mmc === "S") && !fw23) {
      f.push("e40");
      if (st.e40 === "yes" && !parseMmcFromLine) f.push("mmc");
    }
  }
  if (pack === "ultra" && !parseMmcFromLine) f.push("mmc");
  f.push("boot", "review", "result");
  return f;
}
let versionOk = false;
const firstUnanswered = f => f.find(x => QUESTIONS.includes(x) && !st[x]);

// The zip for these answers, why, and what to say when the exact one does not exist.
function pick(r) {
  if (PACKS[st.pack]) return { b: null, pack: PACKS[st.pack], key: st.pack };
  const ultra = st.pack === "ultra";
  const e40 = st.mmc === "E" && (ultra || (st.e40 === "yes" && !(st.fw && cmp(st.fw, "23.0.0") >= 0)));
  const want = { hoc: !ultra && st.hoc === "yes", tin: !ultra && st.tin === "yes", e40 };
  const match = w => b => !b.nexus && (!!b.hoc) === w.hoc && !!b.tinfoil === w.tin && !!b.emummc40 === w.e40;
  const notes = [];
  let w = { ...want }, b = r.builds.find(match(w)), skipKip = false;
  if (!b && w.e40) {
    // A 40 MB zip that lacks the other choices (Horizon-OC, Tinfoil) says so; none at all says that.
    const some40 = r.builds.some(x => x.emummc40 && !x.nexus);
    w = { ...w, e40: false }; b = r.builds.find(match(w)); if (b) notes.push(m(some40 ? "noE40With" : "noE40"));
  }
  if (!b && w.tin) { w = { ...w, tin: false }; b = r.builds.find(match(w)); if (b) notes.push(m("noTin")); }
  if (!b && w.hoc) { w = { ...w, hoc: false }; b = r.builds.find(match(w)); if (b) notes.push(m("noHoc")); }
  if (!b && !w.hoc) {
    // Only Horizon-OC zips: their package3 and mesosphere.bin are the standard ones.
    b = r.builds.find(x => !x.nexus && x.hoc && !!x.tinfoil === w.tin && !x.emummc40) || r.builds.find(x => !x.nexus && x.hoc && !x.emummc40);
    if (b) { skipKip = true; notes.push(m("skipKip")); }
  }
  if (!b) b = r.builds.find(x => !x.nexus);
  const why = [];
  if ((!b.hoc || skipKip) && !b.tinfoil && !b.emummc40) why.push(m("whyStandard"));
  if (b.hoc && !skipKip) why.push(m("whyHoc", esc(b.hoc)));
  if (b.tinfoil) why.push(m("whyTin"));
  if (b.emummc40) why.push(m("whyE40"));
  if (ultra) why.push(m("whyUltraKip"));
  if (ultra && st.mmc === "S") why.push(m("whyUltraS"));
  if (!ultra && st.e40 === "yes" && st.mmc === "S") why.push(m("e40S"));
  if (st.pack === "other") notes.push(st.found && st.found.pack === "other" && st.found.changed.length
    ? m("changedNote", listParts(st.found.changed)) : m("otherPack"));
  return { b, why, notes, skipKip, hocKip: !!b.hoc && !skipKip };
}

// Nexus: a zip made for the user's Nexus release, or what to do instead.
function pickNexus(r) {
  const nx = nexusOf(r);
  if (!nx) {
    const made = RELEASES.filter(x => nexusOf(x)).map(x => m("nxFor", esc(nexusOf(x)), esc(x.atmosphere)));
    return { b: null, notes: [m("noNexus", esc(r.atmosphere), made.join(", "))] };
  }
  if (st.nx !== "match") return { b: null, notes: [m("nxOther", esc(nx))] };
  const hoc = st.hoc === "yes";
  const b = r.builds.find(x => x.nexus === nx && !!x.hoc === hoc);
  if (!b) return { b: null, notes: [m("nxNoZip", esc(nx))] };
  const why = [m("whyNexus", esc(nx))];
  if (b.hoc) why.push(m("whyNexusHoc", esc(b.hoc)));
  return { b, why, notes: [], nexus: nx, hocKip: !!b.hoc };
}

// The SD card check: the package3 is read here, in the browser, and nothing is
// sent anywhere. Its header gives the Atmosphère and firmware versions and the
// git revision; each part (kernel, Loader, Exosphère, each KIP...) is hashed
// and compared with the official release's, Xenosphere's zips and packs'.
const PART_ORDER = ["mesosphere", "Loader", "exosphere"];
const partName = n => ({ mesosphere: "kernel", exosphere: "Exosphère", fusee: "Fusée", emummc: "emuMMC" })[n] || n;
const listParts = ns => {
  const s = ns.map(n => esc(partName(n)));
  return s.length < 2 ? s.join("") : s.slice(0, -1).join(", ") + " " + m("and") + " " + s[s.length - 1];
};
const hasBytes = (hay, text) => {
  const n = [...text].map(c => c.charCodeAt(0));
  outer: for (let i = 0; i + n.length <= hay.length; i++) {
    for (let j = 0; j < n.length; j++) if (hay[i + j] !== n[j]) continue outer;
    return true;
  }
  return false;
};
async function hash(bytes) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  return [...d].map(x => x.toString(16).padStart(2, "0")).join("").slice(0, IDS.short);
}

async function readPackage3(file) {
  if (/^\._/.test(file.name)) return { kind: "macdot" };
  if (!(window.crypto && crypto.subtle)) return { kind: "nocrypto" };
  if (file.size < 0x400 || file.size > 0x1000000) return { kind: "notp3" };
  const buf = new Uint8Array(await file.arrayBuffer()), dv = new DataView(buf.buffer);
  const ascii = (at, n) => String.fromCharCode(...buf.subarray(at, at + n));
  if (ascii(0, 4) !== "PK31" || ascii(0x20, 4) !== "FSS0") return { kind: "notp3" };
  const table = dv.getUint32(0x2C, true), count = dv.getUint32(0x30, true);
  if (count > 64 || table + count * 0x20 > buf.length) return { kind: "notp3" };
  const out = {
    version: `${buf[0x3B]}.${buf[0x3A]}.${buf[0x39]}`,
    firmware: `${buf[0x37]}.${buf[0x36]}.${buf[0x35]}`,
    git: dv.getUint32(0x3C, true).toString(16).padStart(8, "0"),
  };
  const parts = {};
  let loader = null;
  for (let i = 0; i < count; i++) {
    const e = table + i * 0x20, at = dv.getUint32(e, true), size = dv.getUint32(e + 4, true);
    const name = ascii(e + 0x10, 16).replace(/\0[\s\S]*$/, "");
    if (at + size > buf.length) return { kind: "notp3" };
    parts[name] = await hash(buf.subarray(at, at + size));
    if (name === "Loader") loader = buf.subarray(at, at + size);
  }
  const x = IDS.xenosphere.find(x => x.kernel === parts.mesosphere && x.loader === parts.Loader);
  if (x) return { ...out, kind: "xeno", x };
  if (loader && ["vita32", "big32", "ctr32"].some(t => hasBytes(loader, t))) return { ...out, kind: "xenoOld" };
  const p = IDS.packs.find(p => p.kernel === parts.mesosphere && p.loader === parts.Loader);
  if (p) return { ...out, kind: "pack", p };
  const o = IDS.official.find(o => o.version === out.version);
  if (!o) return { ...out, kind: "unknown" };
  const names = [...new Set([...Object.keys(o.parts), ...Object.keys(parts)])];
  const changed = names.filter(n => parts[n] !== o.parts[n])
    .sort((a, b) => (PART_ORDER.indexOf(a) + 1 || 99) - (PART_ORDER.indexOf(b) + 1 || 99));
  if (!changed.length && out.git === o.git) return { ...out, kind: "official" };
  return { ...out, kind: "changed", changed, fork: out.git !== o.git ? o.git : "" };
}

// The check's answer, or null; reading: a file is being read. auto: the
// questions the check answered, which the wizard then skips.
let checked = null, reading = false;
const auto = new Set();

function renderCheck() {
  const box = $("p3result");
  $("p3go").hidden = true;
  if (reading) { box.innerHTML = `<p class="sub">${m("p3Reading")}</p>`; return; }
  const f = checked;
  if (!f) { box.innerHTML = ""; return; }
  if (f.kind === "macdot" || f.kind === "notp3" || f.kind === "nocrypto")
    return void (box.innerHTML = notice(m({ macdot: "p3MacDot", notp3: "p3NotP3", nocrypto: "p3NoCrypto" }[f.kind])));
  const v = esc(f.version), meta = m("p3Meta", esc(f.firmware), esc(f.git));
  let title = "", text = [];
  if (f.kind === "official") { title = m("p3Official", v); text.push(m("p3OfficialText")); }
  if (f.kind === "xeno") { title = m("p3Xeno", v); text.push(m("p3XenoText", f.x.zips.map(z => esc(`xenosphere-${z}.zip`)).join(", "))); }
  if (f.kind === "xenoOld") { title = m("p3XenoOld", v); text.push(m("p3XenoOldText")); }
  if (f.kind === "pack") { title = `${esc(f.p.name)} · Atmosphère ${v}`; text.push(m("p3NexusText")); }
  if (f.kind === "changed") {
    title = m("p3Changed", v);
    // Xenosphere only ever changes the kernel and the Loader.
    const xenoLike = !f.fork && f.changed.every(n => n === "mesosphere" || n === "Loader");
    if (f.changed.length) text.push(m(f.changed.length === 1 ? "p3ChangedOne" : "p3ChangedMany", listParts(f.changed), xenoLike));
    if (f.fork) text.push(m("p3Fork", esc(f.git), v, esc(f.fork)));
  }
  let tail = "";
  const r = RELEASES.find(x => x.atmosphere === f.version);
  if (f.kind === "unknown" || !r) {
    title = `Atmosphère ${v}`;
    tail = `<p class="notice">${cmp(f.version, newest.atmosphere) > 0 ? m("tooNew", v, esc(newest.atmosphere))
      : cmp(f.version, oldest.atmosphere) < 0 ? m("tooOld", esc(oldest.atmosphere), esc(newest.atmosphere), esc(newest.firmware))
      : m("none", v)}</p>`;
  } else {
    if (st.ams && st.ams !== f.version) tail = `<p class="notice">${m("p3Differs", esc(st.ams), v)}</p>`;
    $("p3go").hidden = false;
  }
  box.innerHTML = `<div class="card"><div class="title">${title}</div><div class="meta">${meta}</div>
    ${text.map(t => `<p class="sub">${t}</p>`).join("")}${tail}</div>`;
}

// How the review names what the check found.
const foundLabel = f => ({ official: () => m("p3Official", esc(f.version)), xeno: () => m("p3Xeno", esc(f.version)),
  xenoOld: () => m("p3XenoOld", esc(f.version)), pack: () => `${esc(f.name)} · Atmosphère ${esc(f.version)}`,
  changed: () => m("p3Changed", esc(f.version)) })[f.kind]();

// Continue from the check: its answers go in, then the first question still open.
function applyCheck() {
  const f = checked, ultra = st.pack === "ultra";
  const fill = (q, v) => { st[q] = v; auto.add(q); };
  auto.clear();
  st.ams = f.version;
  const setPack = pack => {
    fill("pack", pack); if (pack !== "ultra") st.ultra = "";
    st.found = { pack, kind: f.kind, version: f.version, name: f.p ? f.p.name : "", changed: f.changed || [] };
  };
  if (f.kind === "official") { setPack("official"); fill("tin", "no"); fill("e40", "no"); }
  if (f.kind === "xeno" || f.kind === "xenoOld") {
    // Xenosphere's package3 already replaced the pack's: the official answers fit, UltraNX's line stays UltraNX.
    setPack(ultra ? "ultra" : "official");
    if (f.kind === "xeno") {
      fill("tin", f.x.tinfoil ? "yes" : "no"); fill("e40", f.x.e40 ? "yes" : "no");
      if (f.x.zips.every(z => z.includes("-hoc-"))) fill("hoc", "yes");
    }
  }
  if (f.kind === "pack") { setPack("nexus"); fill("nx", nexusOf(release()) === f.p.nx ? "match" : "other"); }
  if (f.kind === "changed") setPack(ultra ? "ultra" : "other");
  versionOk = !!renderFound();
  go(versionOk ? (firstUnanswered(flow()) || "review") : "version");
}

async function checkFile(file) {
  if (!file) return;
  reading = true; checked = null; renderCheck();
  try { checked = await readPackage3(file); } catch (e) { checked = { kind: "notp3" }; }
  reading = false;
  renderCheck();
}

function renderResult(r, p) {
  const b = p.b;
  if (p.pack) {
    const k = p.pack, fwNote = st.fw && cmp(st.fw, k.fw) > 0 ? `<p class="notice">${m("packFw", esc(k.name), esc(k.fw), esc(st.fw))}</p>` : "";
    $("result").innerHTML = `<div class="card">
    <div class="title">${m("packTitle", esc(k.name))}</div>
    <ul class="why"><li>${m(p.key + "Text")}</li></ul>
    ${fwNote}
    <div class="downloads"><a class="dl main" href="${esc(k.url)}"><span><span class="what">${m(p.key + "Link")}</span></span></a></div>
    <p class="notice">${m("packDont", esc(k.name))}</p>
  </div>`;
    return;
  }
  if (!b) {
    $("result").innerHTML = p.notes.map(notice).join("");
    return;
  }
  $("result").innerHTML = `<div class="card">
    <div class="title">${m("cardTitle", esc(r.atmosphere))}</div>
    <div class="meta">${m("meta", esc(r.firmware || "?"))}${r.prerelease ? m("pre") : ""}</div>
    <div class="downloads"><a class="dl main" href="${esc(b.url)}"><span><span class="what">${esc(m("download", b.file))}</span></span><span class="size">${mb(b.size)}</span></a></div>
    <ul class="why">${p.why.map(x => `<li>${x}</li>`).join("")}</ul>
    ${p.notes.map(x => `<p class="notice">${x}</p>`).join("")}
    <div class="note">${m("files")} <a href="${esc(r.page)}">${esc(r.page.replace("https://", ""))}</a></div>
    ${b.sha256 ? `<div class="note"><code>${esc(b.file)}</code> SHA-256 <code>${esc(b.sha256)}</code></div>` : ""}
  </div>`;
}

function renderChecklist(r, p) {
  $("install").hidden = !p.b;
  if (!p.b) { checklistIds = []; return; }
  if (p.nexus) return renderNexusChecklist(r, p);
  const items = [["connect", m("cConnect")], ["backup", m("cBackup")], p.skipKip ? ["copy", m("cCopyNoKip")] : ["copy", m("cCopy", p.hocKip)]];
  if (st.boot === "hekate") items.push(["hekate", m("cHekate", p.hocKip)]);
  if (st.boot === "unsure") items.push(["hekate", m("cHekateMaybe", p.hocKip)]);
  items.push(["eject", m("cEject")]);
  items.push(["check", st.pack === "ultra" ? m("cCheckUltra") : m("cCheck", esc(r.atmosphere))]);
  $("checklist").innerHTML = items.map(([id, text], i) =>
    `<li><label><input type="checkbox" data-c="${id}"${st.checks.has(id) ? " checked" : ""}><span><b>${i + 1}.</b> ${text}</span></label></li>`).join("");
  checklistIds = items.map(([id]) => id);
  renderProgress();
  $("vistaGuide").innerHTML = m("vistaGuide");
  $("afterUpdate").innerHTML = m("afterUpdate");
  $("restore").innerHTML = m("restore");
}

function renderNexusChecklist(r, p) {
  const items = [["connect", m("cConnect")], ["backup", m("cBackupNexus", p.hocKip)], ["copy", m("cCopyNexus", p.hocKip)],
                 ["hekate", m("cHekateNexus", p.hocKip)], ["eject", m("cEject")], ["check", m("cCheckNexus", esc(r.atmosphere))]];
  $("checklist").innerHTML = items.map(([id, text], i) =>
    `<li><label><input type="checkbox" data-c="${id}"${st.checks.has(id) ? " checked" : ""}><span><b>${i + 1}.</b> ${text}</span></label></li>`).join("");
  checklistIds = items.map(([id]) => id);
  renderProgress();
  $("vistaGuide").innerHTML = m("vistaGuide");
  $("afterUpdate").innerHTML = m("afterUpdateNexus", esc(p.nexus));
  $("restore").innerHTML = m("restoreNexus", p.hocKip);
}

let checklistIds = [];
function renderProgress() {
  const done = checklistIds.filter(id => st.checks.has(id)).length;
  $("progress").innerHTML = done === checklistIds.length ? `<span class="ok">${m("allDone")}</span>` : m("progress", done, checklistIds.length);
}

// The screen shown, and whether a question was opened from the review (then
// answering it goes back there).
let screen = "version", editing = false, depth = 0;

function go(to, push = true) {
  screen = to;
  if (push) { try { history.pushState({ screen: to, depth: ++depth }, "", "#" + to); } catch (e) {} }
  render();
  const w = $("wizard");
  if (w.getBoundingClientRect().top < 0) w.scrollIntoView({ behavior: "smooth", block: "start" });
}

function next() {
  const f = flow();
  const open = firstUnanswered(f);
  if (editing) {
    if (!open) { editing = false; return go("review"); }
    return go(open);
  }
  let j = f.indexOf(screen) + 1;
  while (j < f.length - 1 && auto.has(f[j]) && st[f[j]]) j++;
  go(f[Math.min(j, f.length - 1)]);
}

// The screen before, as the browser's back button goes (after a "Change", that is the review).
function back() {
  if (depth > 0) { history.back(); return; }
  if (screen === "check") return go("version");
  const f = flow(), i = f.indexOf(screen);
  if (i > 0) go(f[i - 1]);
}

function renderReview(r) {
  const rows = [[m("rVersion"), [`Atmosphère ${esc(r.atmosphere)}`, st.fw && m("fwChip", esc(st.fw)), st.mmc && m(st.mmc === "E" ? "mmcE" : "mmcS"),
                 st.ultra && m("ultraChip", esc(st.ultra))].filter(Boolean).join(" · "), "version"]];
  for (const q of flow().filter(x => QUESTIONS.includes(x))) {
    const chosen = document.querySelector(`.q[data-q="${q}"] button[aria-pressed="true"] strong`);
    const fromCard = q === "pack" && st.found && st.found.pack === st.pack;
    rows.push([m("r_" + q), fromCard ? `${foundLabel(st.found)} · ${m("fromCard")}` : chosen ? chosen.innerHTML : "", q]);
  }
  $("review").innerHTML = rows.map(([label, value, to]) =>
    `<div><dt>${label}</dt><dd><span>${value}</span><button type="button" class="linkish" data-go="${to}">${m("change")}</button></dd></div>`).join("");
}

function render() {
  const r = renderFound();
  versionOk = !!r;
  $("continue").disabled = !versionOk;
  const f = flow();
  // A screen that cannot be shown yet (a link, or the browser's back and forward) goes to the first one that can.
  if (screen !== "check" && !f.includes(screen)) screen = versionOk ? (firstUnanswered(f) || "review") : "version";
  if ((screen === "review" || screen === "result") && firstUnanswered(f)) screen = firstUnanswered(f);
  for (const el of document.querySelectorAll(".screen")) el.classList.toggle("active", el.dataset.s === screen);
  for (const el of document.querySelectorAll(".q"))
    for (const b of el.querySelectorAll(".choices button")) b.setAttribute("aria-pressed", st[el.dataset.q] === b.dataset.v ? "true" : "false");
  // Where we are: the version and the questions count, the review and the result do not.
  const steps = flow(true).filter(x => x === "version" || (QUESTIONS.includes(x) && (!(auto.has(x) && st[x]) || x === screen)));
  const at = steps.indexOf(screen);
  $("stepLabel").textContent = at >= 0 ? m("stepOf", at + 1, steps.length) : screen === "review" ? m("reviewStep")
    : screen === "check" ? m("checkStep") : m("doneStep");
  // The check is a side trip: the bar stays where it was.
  if (screen !== "check") $("bar").style.width = (at >= 0 ? (at / steps.length) * 100 : screen === "review" ? 92 : 100) + "%";
  $("back").hidden = screen === "version";
  if (screen === "check") renderCheck();
  if (!versionOk) return;
  if (nexusOf(r)) $("nxThis").innerHTML = m("nxThis", esc(nexusOf(r)));
  if (screen === "review") renderReview(r);
  if (screen === "result") {
    const p = pick(r);
    renderResult(r, p);
    renderChecklist(r, p);
  }
}

for (const r of RELEASES) {
  const b = document.createElement("button");
  b.type = "button"; b.dataset.v = r.atmosphere;
  b.innerHTML = `${esc(r.atmosphere)}<small>fw \u2264 ${esc(r.firmware)}</small>`;
  b.addEventListener("click", () => {
    st.ams = r.atmosphere; st.ultra = "";
    if (st.fw && r.firmware && cmp(st.fw, r.firmware) > 0) st.fw = "";
    input.value = "";
    render();
    if (versionOk) next();
  });
  list.appendChild(b);
}
for (const el of document.querySelectorAll(".q")) {
  for (const b of el.querySelectorAll(".choices button")) {
    b.addEventListener("click", () => {
      st[el.dataset.q] = b.dataset.v;
      auto.delete(el.dataset.q);
      if (el.dataset.q === "pack") st.found = null;
      if (el.dataset.q === "pack" && b.dataset.v !== "ultra") st.ultra = "";
      render();
      setTimeout(next, 160); // the choice shows as picked, then the next screen
    });
  }
}
$("continue").addEventListener("click", () => { if (versionOk) next(); });
for (const b of document.querySelectorAll("[data-check]")) b.addEventListener("click", () => go("check"));
const drop = $("drop"), p3 = $("p3");
p3.addEventListener("change", () => { checkFile(p3.files[0]); p3.value = ""; });
drop.addEventListener("dragover", e => { e.preventDefault(); drop.classList.add("over"); });
drop.addEventListener("dragleave", () => drop.classList.remove("over"));
drop.addEventListener("drop", e => {
  e.preventDefault(); drop.classList.remove("over");
  checkFile(e.dataTransfer && e.dataTransfer.files[0]);
});
// A file dropped beside the box would make the browser open it in place of the page.
for (const t of ["dragover", "drop"]) window.addEventListener(t, e => e.preventDefault());
$("p3go").addEventListener("click", () => { if (checked && checked.version) applyCheck(); });
input.addEventListener("keydown", e => { if (e.key === "Enter" && versionOk) next(); });
$("back").addEventListener("click", back);
$("getFile").addEventListener("click", () => go("result"));
$("review").addEventListener("click", e => {
  const to = e.target.dataset && e.target.dataset.go;
  if (!to) return;
  editing = to !== "version";
  go(to);
});
$("startOver").addEventListener("click", () => {
  Object.assign(st, { ams: "", fw: "", mmc: "", ultra: "", pack: "", nx: "", hoc: "", tin: "", e40: "", boot: "", found: null });
  st.checks.clear();
  checked = null; auto.clear();
  parseMmcFromLine = false; editing = false; input.value = "";
  go("version");
});
window.addEventListener("popstate", e => {
  screen = (e.state && e.state.screen) || "version";
  depth = (e.state && e.state.depth) || 0;
  editing = false;
  render();
});
$("checklist").addEventListener("change", e => {
  const id = e.target.dataset && e.target.dataset.c;
  if (!id) return;
  if (e.target.checked) st.checks.add(id); else st.checks.delete(id);
  renderProgress(); // the list itself stays, so focus stays on the box
});
function fromLine(text) {
  const q = parse(text);
  st.ams = q.ams; st.fw = q.fw; st.ultra = q.ultra;
  // E or S read from an earlier line goes with it; an answer to the question stays.
  if (q.mmc) st.mmc = q.mmc; else if (parseMmcFromLine) st.mmc = "";
  parseMmcFromLine = !!q.mmc;
  if (q.ultra) st.pack = "ultra";
  render();
}
input.addEventListener("input", () => fromLine(input.value));

// Puts the page in a language: the data-t elements (English kept from the
// HTML), the input's hint, the version buttons' titles and the steps.
const english = new Map();
const langs = $("langs");
function setLang(code, remember) {
  lang = LANGS[code] ? code : "en";
  document.documentElement.lang = LANGS[lang][1];
  for (const el of document.querySelectorAll("[data-t]")) {
    if (!english.has(el)) english.set(el, el.innerHTML);
    const t = TEXT[lang] && TEXT[lang][el.dataset.t];
    el.innerHTML = t || english.get(el);
  }
  input.placeholder = m("placeholder");
  list.setAttribute("aria-label", m("versions"));
  for (const b of list.children) {
    const r = RELEASES.find(x => x.atmosphere === b.dataset.v);
    b.title = m("upTo", r.firmware);
  }
  for (const b of langs.children) b.setAttribute("aria-pressed", b.dataset.lang === lang ? "true" : "false");
  if (remember) {
    store.set("xenosphere-lang", lang);
    try {
      const url = new URL(location.href);
      if (lang === "en") url.searchParams.delete("lang"); else url.searchParams.set("lang", lang);
      history.replaceState(null, "", url);
    } catch (e) {}
  }
  render();
}
for (const [code, [name, tag]] of Object.entries(LANGS)) {
  const b = document.createElement("button");
  b.type = "button"; b.dataset.lang = code; b.lang = tag; b.textContent = name;
  b.addEventListener("click", () => setLang(code, true));
  langs.appendChild(b);
}

const query = new URLSearchParams(location.search), fromUrl = query.get("line") || query.get("ams") || query.get("fw");
if (fromUrl) { input.value = fromUrl; const q = parse(fromUrl); st.ams = q.ams; st.fw = q.fw; st.ultra = q.ultra; parseMmcFromLine = !!q.mmc; if (q.mmc) st.mmc = q.mmc; if (q.ultra) st.pack = "ultra"; }
try { history.replaceState({ screen: "version", depth: 0 }, "", location.pathname + location.search); } catch (e) {}
setLang(lang, false);
</script>
</body>
</html>
"""


README_START, README_END = "<!-- releases: tools/make_site.py -->", "<!-- /releases -->"


def readme_table(data):
    rows = ["| Atmosphère | Firmware | Zips |", "| --- | --- | --- |"]
    for r in data:
        kinds = []
        for b in r["builds"]:
            k = ("Horizon-OC " + b["hoc"]) if b["hoc"] else "standard"
            if b["emummc40"]:
                k += " + 40 MB"
            if b["tinfoil"]:
                k += " + Tinfoil"
            if b["nexus"]:
                k = f"Nexus {b['nexus']} ({'Horizon-OC ' + b['hoc'] if b['hoc'] else 'No-HOC'})"
            kinds.append(k)
        rows.append(f"| [{r['atmosphere']}]({r['page']}) | up to {r['firmware']} | {', '.join(kinds)} |")
    return "\n".join(rows)


def update_readme(data):
    path = os.path.join(ROOT, "README.md")
    text = open(path, encoding="utf-8").read()
    if README_START not in text:
        return False
    a, b = text.index(README_START) + len(README_START), text.index(README_END)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text[:a] + "\n" + readme_table(data) + "\n" + text[b:])
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--releases")
    ap.add_argument("--out", help="write the page here instead of docs/ (a preview: the README is left alone)")
    args = ap.parse_args()
    data = site_data(releases(args.releases))
    import datetime
    page = (PAGE.replace("__MARK__", site_mark()).replace("__REPO__", REPO)
            .replace("__DATE__", datetime.date.today().isoformat())
            .replace("__DATA__", json.dumps(data, indent=1))
            .replace("__IDS__", json.dumps(json.load(open(IDS, encoding="utf-8")), separators=(",", ":"))))
    docs = os.path.abspath(args.out) if args.out else os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    shutil.copyfile(os.path.join(ROOT, "assets", "icon-256.png"), os.path.join(docs, "icon.png"))
    shutil.copyfile(os.path.join(ROOT, "assets", "banner.png"), os.path.join(docs, "banner.png"))
    print(f"docs/index.html: {len(data)} releases, {sum(len(r['builds']) for r in data)} downloads"
          + ("; README's table updated" if not args.out and update_readme(data) else ""))


if __name__ == "__main__":
    main()
