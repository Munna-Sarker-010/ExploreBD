"""Fix station list in bd_dataset.json:
- Keep only operational (active) airports.
- Add a bus terminal for every upazila that does not already have one.

Usage:
    server/venv/Scripts/python.exe server/scripts/fix_stations.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "server" / "app" / "data" / "bd_dataset.json"
data = json.loads(DATA.read_text(encoding="utf-8"))

stations = [s for s in data["stations"]
            if not (s.get("type") == "airport" and s.get("status") != "Operational")]

existing_bus = {(s["district"], s["name"]) for s in stations if s["type"] == "bus_terminal"}
added = 0
for d in data["districts"]:
    district = d["name"]
    division = d["division"]
    for u in d.get("upazilas", []):
        name = f"{u} Bus Terminal"
        if (district, name) in existing_bus:
            continue
        if any(u.lower() in b[1].lower() and b[0] == district for b in existing_bus):
            continue
        stations.append({
            "name": name,
            "type": "bus_terminal",
            "district": district,
            "division": division,
            "summary": f"{name} is a bus terminal in {u} Upazila, {district} District, Bangladesh.",
            "sourceUrl": None,
            "image": None,
            "imageCredit": None,
            "imageLicense": None,
            "imagePage": None,
        })
        existing_bus.add((district, name))
        added += 1

for d in data["districts"]:
    district = d["name"]
    division = d["division"]
    name = f"{district} Central Bus Terminal"
    if (district, name) in existing_bus:
        continue
    if any(b[0] == district and "central" in b[1].lower() for b in existing_bus):
        continue
    stations.append({
        "name": name,
        "type": "bus_terminal",
        "district": district,
        "division": division,
        "summary": f"{name} is the main bus terminal in {district} District, Bangladesh.",
        "sourceUrl": None,
        "image": None,
        "imageCredit": None,
        "imageLicense": None,
        "imagePage": None,
    })
    existing_bus.add((district, name))
    added += 1

data["stations"] = stations
DATA.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("airports now:", sum(1 for s in stations if s["type"] == "airport"))
print("bus terminals now:", sum(1 for s in stations if s["type"] == "bus_terminal"))
print("railway stations:", sum(1 for s in stations if s["type"] == "railway_station"))
print("added bus terminals:", added)
