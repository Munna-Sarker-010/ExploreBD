"""Geocode places missing lat/long via Nominatim (Bangladesh).

Usage:
    server/venv/Scripts/python.exe server/scripts/geocode_places.py
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "server" / "app" / "data" / "bd_dataset.json"
HEADERS = {"User-Agent": "ExploreBD/1.0"}

data = json.loads(DATA.read_text(encoding="utf-8"))
places = data["places"]
filled = 0
for i, p in enumerate(places):
    if p.get("latitude") and p.get("longitude"):
        continue
    q = p["name"]
    if p.get("district") and p["district"].lower() not in q.lower():
        q = f"{q}, {p['district']}, Bangladesh"
    else:
        q = f"{q}, Bangladesh"
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({
        "q": q, "format": "json", "limit": 1, "countrycodes": "bd", "accept-language": "en",
    })
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=4) as r:
            d = json.loads(r.read().decode("utf-8"))
        if d:
            p["latitude"] = float(d[0]["lat"])
            p["longitude"] = float(d[0]["lon"])
            filled += 1
    except Exception:
        pass
    if i % 50 == 0:
        print(f"processed {i}/{len(places)} filled={filled}", flush=True)
        DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    time.sleep(0.1)

DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"done filled={filled}")
