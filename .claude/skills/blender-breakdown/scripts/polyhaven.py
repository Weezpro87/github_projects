#!/usr/bin/env python3
"""Search and download free CC0 models and textures from Poly Haven.

  polyhaven.py search models boombox crate       # ids whose name, tags or category match any word
  polyhaven.py search textures brick
  polyhaven.py get assets/ boombox brick_wall_04 --res 1k

Models land in assets/<id>/<id>.gltf, textures in assets/<id>/{diff,rough,nor}.jpg.
Files already there with the right checksum are kept. Standard library only.
"""
import argparse
import hashlib
import json
import os
import sys
import urllib.request

API = "https://api.polyhaven.com"
HEADERS = {"User-Agent": "blender-breakdown-skill"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
        return r.read()


def save(entry, path):
    if os.path.exists(path):
        with open(path, "rb") as f:
            if hashlib.md5(f.read()).hexdigest() == entry["md5"]:
                return
    data = fetch(entry["url"])
    if hashlib.md5(data).hexdigest() != entry["md5"]:
        sys.exit(f"checksum mismatch: {entry['url']}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def get(asset, root, res):
    files = json.loads(fetch(f"{API}/files/{asset}"))
    folder = os.path.realpath(os.path.join(root, asset))
    # Textures also list a "gltf" preview, so tell the two apart by the asset's type.
    if json.loads(fetch(f"{API}/info/{asset}"))["type"] == 2:
        entry = files["gltf"][res]["gltf"]
        save(entry, os.path.join(folder, asset + ".gltf"))
        for rel, inc in entry["include"].items():
            path = os.path.realpath(os.path.join(folder, rel))
            if not path.startswith(folder + os.sep):
                sys.exit(f"refusing path outside the asset folder: {rel}")
            save(inc, path)
    else:
        for key, name in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor")):
            if key in files:
                save(files[key][res]["jpg"], os.path.join(folder, name + ".jpg"))
    print(folder)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("type", choices=("models", "textures", "hdris"))
    s.add_argument("words", nargs="+")
    g = sub.add_parser("get")
    g.add_argument("root")
    g.add_argument("assets", nargs="+")
    g.add_argument("--res", default="1k", choices=("1k", "2k", "4k"))
    a = p.parse_args()
    if a.cmd == "search":
        for key, v in sorted(json.loads(fetch(f"{API}/assets?type={a.type}")).items()):
            text = " ".join([key, v["name"], *v.get("tags", []), *v.get("categories", [])]).lower()
            if any(w.lower() in text for w in a.words):
                print(f"{key:36} {v['name']}")
    else:
        for asset in a.assets:
            get(asset, a.root, a.res)


if __name__ == "__main__":
    main()
