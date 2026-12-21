"""Finalize bd_dataset.json:
- Remove district-fallback images from places and stations (keep only unique photos).
- Add a unique URL slug to every place, station and district.

Usage:
    server/venv/Scripts/python.exe server/scripts/finalize_dataset.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "server" / "app" / "data" / "bd_dataset.json"
data = json.loads(DATA.read_text(encoding="utf-8"))

district_image = {d["name"]: d.get("image") for d in data["districts"]}

# Remove repeated fallback images (image identical to the district image).
removed_places = 0
for p in data["places"]:
    img = district_image.get(p["district"])
    if p.get("image") and img and p["image"] == img:
        p["image"] = None
        p["imageCredit"] = None
        p["imageLicense"] = None
        p["imagePage"] = None
        removed_places += 1

removed_stations = 0
for s in data["stations"]:
    img = district_image.get(s["district"])
    if s.get("image") and img and s["image"] == img:
        s["image"] = None
        s["imageCredit"] = None
        s["imageLicense"] = None
        s["imagePage"] = None
        removed_stations += 1


def slugify(text: str) -> str:
    text = (text or "").lower().replace("'", "")
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "item"


def assign_slugs(items, district_field="district"):
    used = set()
    for it in items:
        base = slugify(it["name"])
        slug = base
        if slug in used:
            slug = f"{base}-{slugify(it.get(district_field, ''))}"
        n = 2
        while slug in used:
            slug = f"{base}-{n}"
            n += 1
        used.add(slug)
        it["slug"] = slug


assign_slugs(data["places"])
assign_slugs(data["stations"])
assign_slugs(data["districts"], district_field="division")

DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("removed fallback images: places=", removed_places, "stations=", removed_stations)
print("places with unique image now:", sum(1 for p in data["places"] if p.get("image")))
print("stations with unique image now:", sum(1 for s in data["stations"] if s.get("image")))
print("sample place slug:", data["places"][0]["name"], "->", data["places"][0]["slug"])
print("sample station slug:", data["stations"][0]["name"], "->", data["stations"][0]["slug"])
