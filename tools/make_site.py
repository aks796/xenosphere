#!/usr/bin/env python3
"""Xenosphere's web page (docs/, for GitHub Pages): which Xenosphere to get
for the Atmosphère a Switch runs, and how to put it on the SD card. The
releases (one a version of Atmosphère, tagged with it) are read with the gh
CLI and written into the page, so it needs no API calls of its own.

    tools/make_site.py [--releases releases.json]

--releases: the output of `gh api repos/aks796/xenosphere/releases --paginate`
saved earlier (default: asked now). Writes docs/index.html, and copies
assets/icon-256.png and assets/banner.png next to it (icon, link preview),
and the release table between the README's markers."""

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
            m2 = re.fullmatch(r"xenosphere-" + re.escape(tag) + r"(?:-hoc-([\w.\-]+?))?(-tinfoil)?\.zip", name)
            if not m2:
                continue
            builds.append({
                "file": name,
                "url": a["browser_download_url"],
                "size": a.get("size", 0),
                "sha256": (a.get("digest") or "").removeprefix("sha256:"),
                "hoc": m2.group(1) or "",
                "tinfoil": bool(m2.group(2)),
            })
        builds.sort(key=lambda b: (b["tinfoil"], b["hoc"] != ""))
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
input {
  width: 100%; padding: 14px 16px; border-radius: 12px; border: 1px solid var(--line2); background: #0e0f12; color: var(--text);
  font: 500 18px/1.2 ui-monospace, "SF Mono", Menlo, Consolas, monospace; outline: none;
}
input:focus { border-color: #5d626d; box-shadow: 0 0 0 3px rgba(216,219,225,.08); }
.versions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.versions button {
  border: 1px solid var(--line2); background: var(--panel2); color: var(--soft); border-radius: 10px; padding: 7px 12px;
  font: 500 14px/1 ui-monospace, "SF Mono", Menlo, Consolas, monospace; cursor: pointer;
}
.versions button:hover { color: var(--text); border-color: #4a4e57; }
.versions button[aria-pressed="true"] { color: #0b0c0e; background: var(--accent); border-color: var(--accent); }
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
footer { margin-top: 36px; color: var(--dim); font-size: 13px; text-align: center; }
@media (max-width: 640px) {
  main { padding: 36px 16px 56px; }
  header { flex-direction: column; align-items: flex-start; gap: 10px; margin-bottom: 34px; }
  header svg { width: 72px; height: 72px; margin-left: -8px; }
  h1 { font-size: clamp(26px, 8.4vw, 40px); letter-spacing: .2em; }
  section { padding: 22px 18px; }
  .parts { grid-template-columns: 1fr; }
  .line { font-size: 15px; }
}
</style>
</head>
<body>
<main>
  <header>
    __MARK__
    <div>
      <h1>XENOSPHERE</h1>
      <p>Atmosphère, extended: for PS Vita, 3DS, Windows and Android software on the Switch.</p>
    </div>
  </header>

  <section>
    <h2>Step 1</h2>
    <h3>Find your Atmosphère version</h3>
    <p>On the Switch, open <strong>System Settings › System</strong>. Under the console's name, <em>Current version</em> reads like this:</p>
    <div class="line">20.1.0&nbsp;|&nbsp;<b>AMS 1.12.2</b>&nbsp;|&nbsp;E</div>
    <div class="parts">
      <div><strong>20.1.0</strong>the system firmware</div>
      <div><strong>AMS 1.12.2</strong>your Atmosphère version: the one that matters here</div>
      <div><strong>E or S</strong>emuMMC or sysMMC</div>
    </div>
  </section>

  <section>
    <h2>Step 2</h2>
    <h3>Get the Xenosphere for it</h3>
    <label for="v">Your Atmosphère version, your firmware, or the whole line</label>
    <input id="v" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" placeholder="1.12.2 or 20.1.0">
    <div class="versions" id="versions" aria-label="Atmosphère versions"></div>
    <div id="result" aria-live="polite"></div>
  </section>

  <section>
    <h2>Step 3</h2>
    <h3>Put it on the SD card</h3>
    <ol>
      <li>Open the SD card on a PC: with a card reader, or with Hekate's USB mode (<em>Tools › USB Tools › SD Card</em>, then plug the Switch into the PC). <strong>Not DBI</strong> or another MTP app: an MTP copy can leave the old file in place without an error, and the official <code>package3</code> keeps booting.</li>
      <li>Open the zip. Copy its <code>atmosphere</code> folder onto the root of the SD card, <strong>merging</strong> it with the one there and replacing files when asked.</li>
      <li>Eject the card on the PC, then restart the Switch.</li>
      <li>Hekate: the boot entry keeps <code>fss0=atmosphere/package3</code> (or <code>pkg3=</code>), has no <code>kernel=</code> line, and keeps <code>kip1=atmosphere/kips/hoc.kip</code> if you use Horizon-OC. Fusée: nothing to change.</li>
    </ol>
    <p class="notice">Updating Atmosphère later, or a pack such as HATS? It puts the official <code>package3</code> back, so get the Xenosphere for the new version again. Vista says so when it is missing.</p>
    <p>Packs such as HATS ship the official Atmosphère: install the Xenosphere for its version over the pack, and take the standard or Horizon-OC zip (the Tinfoil one is only for a Tinfoil-patched Atmosphère).</p>
  </section>

  <section>
    <h2>What it is</h2>
    <p>Xenosphere is Atmosphère's own release with its kernel and Loader rebuilt for <a href="https://github.com/aks796/Vista">Vista</a> (PS Vita), a 3DS port in progress, <a href="https://github.com/autorunhq/autorun">Autorun</a> (Windows) and the <a href="https://github.com/aks796/android32">android32</a> ports. Each change applies only to the programs it names: the system and every other program run exactly as on the official release. Its source and build scripts are on <a href="https://github.com/__REPO__">GitHub</a>.</p>
  </section>

  <footer>Made by <a href="https://github.com/aks796">aks796</a>, who brought native 32-bit software to the Switch. Free, and supported on <a href="https://ko-fi.com/aks796">Ko-fi</a>.<br>Xenosphere is made from <a href="https://github.com/Atmosphere-NX/Atmosphere">Atmosphère</a> (GPL-2.0) and is not an Atmosphère release. Built __DATE__.</footer>
</main>

<script>
const RELEASES = __DATA__;
const input = document.getElementById("v"), list = document.getElementById("versions"), result = document.getElementById("result");
const newest = RELEASES[0], oldest = RELEASES[RELEASES.length - 1];
const parts = v => v.split(".").map(Number);
const cmp = (a, b) => { const x = parts(a), y = parts(b); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0); return 0; };
const mb = n => n ? (n / 1048576).toFixed(1) + " MB" : "";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// "1.12.2" is Atmosphère's version, "20.1.0" a firmware's (theirs start at 13),
// "20.1.0|AMS 1.12.2|E" both.
function parse(text) {
  const t = text.trim(), out = { ams: "", fw: "" };
  const ams = t.match(/AMS\s*v?(\d+\.\d+\.\d+)/i);
  const first = t.match(/^v?(\d+\.\d+\.\d+)/);
  if (ams) out.ams = ams[1];
  if (first && first[1] !== out.ams) {
    if (parts(first[1])[0] >= 2) out.fw = first[1];
    else if (!out.ams) out.ams = first[1];
  }
  return out;
}

function what(b) {
  const tinfoil = "Only if you use Tinfoil: the one kernel change Tinfoil's patched Atmosphère builds make.";
  if (b.hoc && b.tinfoil) return ["With the Tinfoil change (and Horizon-OC " + b.hoc + "'s loader)", tinfoil];
  if (b.hoc) return ["With Horizon-OC " + b.hoc + "'s loader", "Only if you overclock with Horizon-OC: Vista doesn't need it. It starts with Horizon-OC's default settings, which hoc-clk changes."];
  if (b.tinfoil) return ["With the Tinfoil change", tinfoil];
  return ["", "The standard build."];
}

function card(r, note) {
  const builds = r.builds.slice().sort((a, b) => (a.tinfoil - b.tinfoil) || ((a.hoc !== "") - (b.hoc !== "")));
  const rows = builds.map((b, i) => {
    const [title, why] = b.hoc || b.tinfoil ? what(b) : ["Xenosphere " + r.tag, "The standard build."];
    return `<a class="dl${i === 0 ? " main" : ""}" href="${esc(b.url)}"><span><span class="what">${esc(i === 0 ? "Download: " + title : title)}</span><br><span class="why">${esc(why)}</span></span><span class="size">${mb(b.size)}</span></a>`;
  }).join("");
  const sums = builds.filter(b => b.sha256).map(b => `<div><code>${esc(b.file)}</code> SHA-256 <code>${esc(b.sha256)}</code></div>`).join("");
  return `<div class="card">
    <div class="title">Xenosphere for Atmosphère ${esc(r.atmosphere)}</div>
    <div class="meta">System firmware up to ${esc(r.firmware || "?")}${r.prerelease ? " · pre-release: not tested on hardware with every version yet" : ""}</div>
    ${note ? `<p class="notice">${note}</p>` : ""}
    <div class="downloads">${rows}</div>
    <div class="note">All files of this release, and its notes: <a href="${esc(r.page)}">${esc(r.page.replace("https://", ""))}</a></div>
    ${sums ? `<div class="note">${sums}</div>` : ""}
  </div>`;
}

const notice = msg => `<div class="card"><p class="notice" style="margin:0">${msg}</p></div>`;

function show(q) {
  for (const b of list.children) b.setAttribute("aria-pressed", q.ams && b.dataset.v === q.ams ? "true" : "false");
  if (!q.ams && !q.fw) { result.innerHTML = ""; return; }
  if (q.ams) {
    const r = RELEASES.find(x => x.atmosphere === q.ams);
    if (!r) {
      let msg;
      if (cmp(q.ams, newest.atmosphere) > 0)
        msg = `There is no Xenosphere for Atmosphère ${esc(q.ams)} yet: the newest is for ${esc(newest.atmosphere)}. Watch the <a href="https://github.com/__REPO__/releases">releases</a>, or keep Atmosphère ${esc(newest.atmosphere)} for now.`;
      else if (cmp(q.ams, oldest.atmosphere) < 0)
        msg = `Xenosphere starts at Atmosphère ${esc(oldest.atmosphere)}. Update Atmosphère first (to ${esc(newest.atmosphere)} if your firmware is ${esc(newest.firmware)} or older), then get the Xenosphere for it.`;
      else
        msg = `There is no Xenosphere made for Atmosphère ${esc(q.ams)}. Check the version on the Switch; the ones there are are listed above.`;
      result.innerHTML = notice(msg);
      return;
    }
    const over = q.fw && r.firmware && cmp(q.fw, r.firmware) > 0
      ? `Atmosphère ${esc(r.atmosphere)} supports firmware up to ${esc(r.firmware)}, and this Switch reports ${esc(q.fw)}: update Atmosphère first, then get the Xenosphere for it.` : "";
    result.innerHTML = card(r, over);
    return;
  }
  // Only the firmware: the releases whose Atmosphère supports it, the newest first.
  const fits = RELEASES.filter(r => r.firmware && cmp(q.fw, r.firmware) <= 0);
  if (!fits.length) {
    result.innerHTML = notice(`No Atmosphère release here supports firmware ${esc(q.fw)} yet: the newest, ${esc(newest.atmosphere)}, goes up to ${esc(newest.firmware)}. Watch the <a href="https://github.com/__REPO__/releases">releases</a>.`);
    return;
  }
  const range = fits.length > 1 ? `Atmosphère ${esc(fits[fits.length - 1].atmosphere)} to ${esc(fits[0].atmosphere)} support firmware ${esc(q.fw)}.` : `Atmosphère ${esc(fits[0].atmosphere)} supports firmware ${esc(q.fw)}.`;
  result.innerHTML = card(fits[0], `${range} Already on Atmosphère? Take the Xenosphere for the version you run (the number after AMS, or tap it above); setting up, take this one with Atmosphère ${esc(fits[0].atmosphere)}.`);
}

for (const r of RELEASES) {
  const b = document.createElement("button");
  b.type = "button"; b.dataset.v = r.atmosphere; b.title = "Firmware up to " + r.firmware;
  b.innerHTML = `${esc(r.atmosphere)}<small>fw \u2264 ${esc(r.firmware)}</small>`;
  b.addEventListener("click", () => { input.value = r.atmosphere; show({ ams: r.atmosphere, fw: "" }); });
  list.appendChild(b);
}
input.addEventListener("input", () => show(parse(input.value)));
const query = new URLSearchParams(location.search), fromUrl = query.get("ams") || query.get("fw");
if (fromUrl) { input.value = fromUrl; show(parse(fromUrl)); }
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
            if b["tinfoil"]:
                k += " + Tinfoil"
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
    args = ap.parse_args()
    data = site_data(releases(args.releases))
    import datetime
    page = (PAGE.replace("__MARK__", site_mark()).replace("__REPO__", REPO)
            .replace("__DATE__", datetime.date.today().isoformat())
            .replace("__DATA__", json.dumps(data, indent=1)))
    docs = os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    shutil.copyfile(os.path.join(ROOT, "assets", "icon-256.png"), os.path.join(docs, "icon.png"))
    shutil.copyfile(os.path.join(ROOT, "assets", "banner.png"), os.path.join(docs, "banner.png"))
    print(f"docs/index.html: {len(data)} releases, {sum(len(r['builds']) for r in data)} downloads"
          + ("; README's table updated" if update_readme(data) else ""))


if __name__ == "__main__":
    main()
