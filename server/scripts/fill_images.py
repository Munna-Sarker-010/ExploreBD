"""Fill missing images in bd_dataset.json using the district image as fallback.

Usage:
    server/venv/Scripts/python.exe server/scripts/fill_images.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "server" / "app" / "data" / "bd_dataset.json"
data = json.loads(DATA.read_text(encoding="utf-8"))

district_image = {d["name"]: d.get("image") for d in data["districts"]}

filled_places = 0
for p in data["places"]:
    if not p.get("image"):
        img = district_image.get(p["district"])
        if img:
            p["image"] = img
            filled_places += 1

filled_stations = 0
for s in data["stations"]:
    if not s.get("image"):
        img = district_image.get(s["district"])
        if img:
            s["image"] = img
            filled_stations += 1

DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("filled places:", filled_places, "stations:", filled_stations)
