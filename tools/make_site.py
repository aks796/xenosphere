#!/usr/bin/env python3
"""Xenosphere's web page (docs/, for GitHub Pages): which Xenosphere to get
for the Atmosphère a Switch runs, and how to put it on the SD card. The
releases (one a version of Atmosphère, tagged with it) are read with the gh
CLI and written into the page, so it needs no API calls of its own.

    tools/make_site.py [--releases releases.json]

--releases: the output of `gh api repos/aks796/xenosphere/releases --paginate`
saved earlier (default: asked now). Writes docs/index.html, and copies
assets/icon-256.png and assets/banner.png next to it (icon, link preview)."""

import argparse
import json
import os
import re
import shutil
import subprocess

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


MARK = """<svg viewBox="0 0 120 120" aria-hidden="true"><defs><linearGradient id="s" x1="0" y1="10" x2="0" y2="110" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#f5f6f8"/><stop offset=".45" stop-color="#c8cbd1"/><stop offset="1" stop-color="#8b8e96"/></linearGradient><mask id="u" maskUnits="userSpaceOnUse" x="0" y="0" width="120" height="120"><rect width="120" height="120" fill="#fff"/><line x1="23" y1="23" x2="97" y2="97" stroke="#000" stroke-width="27"/></mask></defs><line x1="97" y1="23" x2="23" y2="97" stroke="url(#s)" stroke-width="15" mask="url(#u)"/><line x1="23" y1="23" x2="97" y2="97" stroke="url(#s)" stroke-width="15"/></svg>"""

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Xenosphere</title>
<meta name="description" content="Which Xenosphere to install for the Atmosphère your Switch runs, and how.">
<meta property="og:title" content="Xenosphere">
<meta property="og:description" content="One Atmosphère for the programs that run foreign code on the Switch.">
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
header svg { width: 84px; height: 84px; flex: none; filter: drop-shadow(0 6px 10px rgba(0,0,0,.55)); }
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
  header { gap: 16px; margin-bottom: 34px; }
  header svg { width: 58px; height: 58px; }
  h1 { letter-spacing: .2em; }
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
      <p>One Atmosphère for the programs that run foreign code on the Switch: Vista (PS Vita) and more.</p>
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
    <label for="v">Your Atmosphère version (or paste the whole line)</label>
    <input id="v" type="text" inputmode="decimal" autocomplete="off" spellcheck="false" placeholder="1.12.2">
    <div class="versions" id="versions" aria-label="Atmosphère versions"></div>
    <div id="result" aria-live="polite"></div>
  </section>

  <section>
    <h2>Step 3</h2>
    <h3>Put it on the SD card</h3>
    <ol>
      <li>Open the zip. Copy its <code>atmosphere</code> folder onto the root of the SD card, <strong>merging</strong> it with the one there and replacing files when asked.</li>
      <li>Restart the Switch.</li>
      <li>Hekate: the boot entry keeps <code>fss0=atmosphere/package3</code> (or <code>pkg3=</code>), has no <code>kernel=</code> line, and keeps <code>kip1=atmosphere/kips/hoc.kip</code> if you use Horizon-OC. Fusée: nothing to change.</li>
    </ol>
    <p class="notice">Updating Atmosphère later? Its official zip puts its own <code>package3</code> back, so get the Xenosphere for the new version again. Vista says so when it is missing.</p>
  </section>

  <section>
    <h2>What it is</h2>
    <p>Xenosphere is Atmosphère's own release with its kernel and Loader rebuilt, each change only for the programs it names (such as Vista's Vita memory layout). The system and every other program run exactly as on the official release. Its source and build scripts are on <a href="https://github.com/__REPO__">GitHub</a>.</p>
  </section>

  <footer>Xenosphere is made from <a href="https://github.com/Atmosphere-NX/Atmosphere">Atmosphère</a> (GPL-2.0) and is not an Atmosphère release. Built __DATE__.</footer>
</main>

<script>
const RELEASES = __DATA__;
const input = document.getElementById("v"), list = document.getElementById("versions"), result = document.getElementById("result");
const newest = RELEASES[0], oldest = RELEASES[RELEASES.length - 1];
const parts = v => v.split(".").map(Number);
const cmp = (a, b) => { const x = parts(a), y = parts(b); for (let i = 0; i < 3; i++) if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) - (y[i] || 0); return 0; };
const mb = n => n ? (n / 1048576).toFixed(1) + " MB" : "";
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

function parse(text) {
  const t = text.trim();
  const ams = t.match(/AMS\s*v?(\d+\.\d+\.\d+)/i);
  if (ams) return ams[1];
  const plain = t.match(/^v?(\d+\.\d+\.\d+)/);
  return plain ? plain[1] : "";
}

function what(b) {
  const tinfoil = "Only if you use Tinfoil: the one kernel change Tinfoil's patched Atmosphère builds make.";
  if (b.hoc && b.tinfoil) return ["With the Tinfoil change (and Horizon-OC " + b.hoc + "'s loader)", tinfoil];
  if (b.hoc) return ["With Horizon-OC " + b.hoc + "'s loader", "For everyone: it starts with Horizon-OC's default settings, which hoc-clk changes."];
  if (b.tinfoil) return ["With the Tinfoil change", tinfoil];
  return ["", "The standard build."];
}

function show(version) {
  for (const b of list.children) b.setAttribute("aria-pressed", b.dataset.v === version ? "true" : "false");
  if (!version) { result.innerHTML = ""; return; }
  const r = RELEASES.find(x => x.atmosphere === version);
  if (!r) {
    let msg;
    if (cmp(version, newest.atmosphere) > 0)
      msg = `There is no Xenosphere for Atmosphère ${esc(version)} yet: the newest is for ${esc(newest.atmosphere)}. Watch the <a href="https://github.com/__REPO__/releases">releases</a>, or keep Atmosphère ${esc(newest.atmosphere)} for now.`;
    else if (cmp(version, oldest.atmosphere) < 0)
      msg = `Xenosphere starts at Atmosphère ${esc(oldest.atmosphere)}. Update Atmosphère first (to ${esc(newest.atmosphere)} if your firmware is ${esc(newest.firmware)} or older), then get the Xenosphere for it.`;
    else
      msg = `There is no Xenosphere made for Atmosphère ${esc(version)}. Check the version on the Switch; the ones there are are listed above.`;
    result.innerHTML = `<div class="card"><p class="notice" style="margin:0">${msg}</p></div>`;
    return;
  }
  const builds = r.builds.slice().sort((a, b) => (a.tinfoil - b.tinfoil) || ((a.hoc !== "") - (b.hoc !== "")));
  const rows = builds.map((b, i) => {
    const [title, why] = b.hoc || b.tinfoil ? what(b) : ["Xenosphere " + r.tag, "The standard build."];
    return `<a class="dl${i === 0 ? " main" : ""}" href="${esc(b.url)}"><span><span class="what">${esc(i === 0 ? "Download: " + title : title)}</span><br><span class="why">${esc(why)}</span></span><span class="size">${mb(b.size)}</span></a>`;
  }).join("");
  const sums = builds.filter(b => b.sha256).map(b => `<div><code>${esc(b.file)}</code> SHA-256 <code>${esc(b.sha256)}</code></div>`).join("");
  result.innerHTML = `<div class="card">
    <div class="title">Xenosphere for Atmosphère ${esc(r.atmosphere)}</div>
    <div class="meta">System firmware up to ${esc(r.firmware || "?")}${r.prerelease ? " · pre-release: not tested on hardware with every version yet" : ""}</div>
    <div class="downloads">${rows}</div>
    <div class="note">All files of this release, and its notes: <a href="${esc(r.page)}">${esc(r.page.replace("https://", ""))}</a></div>
    ${sums ? `<div class="note">${sums}</div>` : ""}
  </div>`;
}

for (const r of RELEASES) {
  const b = document.createElement("button");
  b.type = "button"; b.textContent = r.atmosphere; b.dataset.v = r.atmosphere;
  b.addEventListener("click", () => { input.value = r.atmosphere; show(r.atmosphere); });
  list.appendChild(b);
}
input.addEventListener("input", () => show(parse(input.value)));
const fromUrl = new URLSearchParams(location.search).get("ams");
if (fromUrl) { input.value = fromUrl; show(parse(fromUrl)); }
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--releases")
    args = ap.parse_args()
    data = site_data(releases(args.releases))
    import datetime
    page = (PAGE.replace("__MARK__", MARK).replace("__REPO__", REPO)
            .replace("__DATE__", datetime.date.today().isoformat())
            .replace("__DATA__", json.dumps(data, indent=1)))
    docs = os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    shutil.copyfile(os.path.join(ROOT, "assets", "icon-256.png"), os.path.join(docs, "icon.png"))
    shutil.copyfile(os.path.join(ROOT, "assets", "banner.png"), os.path.join(docs, "banner.png"))
    print(f"docs/index.html: {len(data)} releases, {sum(len(r['builds']) for r in data)} downloads")


if __name__ == "__main__":
    main()
