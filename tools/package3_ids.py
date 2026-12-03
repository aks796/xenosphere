#!/usr/bin/env python3
"""What the web page's "Check my package3" compares a package3 against:
tools/package3_ids.json, made from zips on this computer.

    tools/package3_ids.py

- official: each Atmosphère release in work/downloads (build.py keeps the
  zips it starts from there): its git revision, the firmware it goes up to,
  and a short SHA-256 of each part (kernel, Secure Monitor, each KIP...), so
  the page can say which parts a pack changed.
- xenosphere: each zip in out/release (the ones on the releases page): the
  kernel and Loader it puts in package3. Zips with the same package3 (on newer
  releases, a Horizon-OC zip and the plain one) are one entry.
- packs: packs whose package3 has its own kernel or Loader (Nexus), from
  work/nexus-pack.

An older Xenosphere build, whose hashes are not here, still shows: the Loaders
of most series have "vita32" or "big32" in them (the page looks for those),
and otherwise its kernel and Loader show as changed. The page hashes the same
parts with the browser's own SHA-256: the file never leaves the computer."""

import glob
import hashlib
import json
import os
import re
import struct
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(HERE, "package3_ids.json")
CONTENT = struct.Struct("<IIBBBBI16s")
SHORT = 16  # hex digits of SHA-256 kept: 64 bits, plenty to tell builds apart


def parse(data):
    if data[:4] != b"PK31" or data[0x20:0x24] != b"FSS0":
        raise ValueError("not a package3")
    table, count = struct.unpack_from("<II", data, 0x2C)
    sup, rel = data[0x34:0x38], data[0x38:0x3C]
    parts = {}
    for i in range(count):
        offset, size, _kind, _a, _b, _c, _r, name = CONTENT.unpack_from(data, table + CONTENT.size * i)
        parts[name.rstrip(b"\0").decode()] = hashlib.sha256(data[offset:offset + size]).hexdigest()[:SHORT]
    return {
        "version": f"{rel[3]}.{rel[2]}.{rel[1]}",
        "firmware": f"{sup[3]}.{sup[2]}.{sup[1]}",
        "git": "%08x" % struct.unpack_from("<I", data, 0x3C)[0],
        "parts": parts,
    }


def package3(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith("atmosphere/package3")]
        return z.read(names[0]) if names else None


def main():
    official = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "work", "downloads", "atmosphere-*.zip"))):
        data = package3(path)
        if not data:
            continue
        info = parse(data)
        # A pre-release has the version of the release it comes before: keep its tag's name.
        tag = re.match(r"atmosphere-([\d.]+(?:-prerelease)?)", os.path.basename(path)).group(1)
        info["tag"] = tag
        official[tag] = info

    xenosphere = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "out", "release", "xenosphere-*.zip"))):
        name = os.path.basename(path)[len("xenosphere-"):-len(".zip")]
        if "-nexus-" in name:
            continue  # Nexus's own package3 stays: those zips have none
        data = package3(path)
        if not data:
            continue
        info = parse(data)
        tag = re.match(r"[\d.]+(?:-prerelease)?", name).group(0)
        key = (info["parts"]["mesosphere"], info["parts"]["Loader"])
        entry = xenosphere.setdefault(key, {
            "tag": tag,
            "kernel": key[0],
            "loader": key[1],
            "tinfoil": name.endswith("-tinfoil"),
            "e40": "-40mb" in name,
            "zips": [],
        })
        entry["zips"].append(name)

    packs = []
    for path in sorted(glob.glob(os.path.join(ROOT, "work", "nexus-pack", "Nexus-*.zip"))):
        data = package3(path)
        if not data:
            continue
        info = parse(data)
        nx = re.match(r"Nexus-(NX\d+)", os.path.basename(path)).group(1)
        if any(p["kernel"] == info["parts"]["mesosphere"] and p["loader"] == info["parts"]["Loader"] for p in packs):
            continue
        packs.append({"pack": "nexus", "name": f"Nexus {nx}", "nx": nx, "version": info["version"],
                      "kernel": info["parts"]["mesosphere"], "loader": info["parts"]["Loader"]})

    out = {"short": SHORT, "official": list(official.values()), "xenosphere": list(xenosphere.values()), "packs": packs}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"{os.path.relpath(OUT, ROOT)}: {len(official)} Atmosphère releases, "
          f"{len(xenosphere)} Xenosphere package3s, {len(packs)} packs")


if __name__ == "__main__":
    main()
