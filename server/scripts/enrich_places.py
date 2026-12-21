"""Enrich Bangladesh places with Wikipedia images, history and source links.

For each place without an image/sourceUrl/history, try the English Wikipedia
REST summary endpoint using the place name. Only ASCII-named places are tried
(Bengali OSM point names rarely have dedicated articles).

Usage:
    server/venv/Scripts/python.exe server/scripts/enrich_places.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "server" / "app" / "data" / "bd_dataset.json"

HEADERS = {"User-Agent": "ExploreBD/1.0 (travel app data enrichment)"}


def wiki_summary(title: str):
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title.replace(" ", "_"))
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=4) as r:
            d = json.load(r)
    except Exception:
        return None
    if d.get("type") == "disambiguation" or not d.get("extract"):
        return None
    thumb = (d.get("thumbnail") or {}).get("source")
    page = (d.get("content_urls") or {}).get("desktop", {}).get("page")
    return {"title": d.get("title"), "extract": d.get("extract"), "image": thumb, "page": page}


def candidates(name: str, district: str):
    out = [name]
    base = name.split("(")[0].strip()
    if base and base != name:
        out.append(base)
    return out


def main():
    print('starting', flush=True)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    places = data["places"]
    changed = 0
    tried = 0
    for i, p in enumerate(places):
        if p.get("image") and p.get("sourceUrl") and p.get("history"):
            continue
        if not p["name"].isascii():
            continue
        tried += 1
        res = None
        for cand in candidates(p["name"], p.get("district", "")):
            res = wiki_summary(cand)
            if res:
                break
            time.sleep(0.01)
        if res:
            if not p.get("image") and res.get("image"):
                p["image"] = res["image"]
            if not p.get("sourceUrl") and res.get("page"):
                p["sourceUrl"] = res["page"]
                p["sourceName"] = "Wikipedia"
            if (not p.get("history")) and res.get("extract"):
                p["history"] = res["extract"]
                if not p.get("summary") or p["summary"].startswith(p["name"] + " is a known tourist place"):
                    p["summary"] = res["extract"][:260]
            changed += 1
        if i % 100 == 0:
            print(f"processed {i}/{len(places)} tried={tried} changed={changed}", flush=True)
            DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        time.sleep(0.02)
    DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"done: tried={tried} changed={changed} total={len(places)}")


if __name__ == "__main__":
    main()
