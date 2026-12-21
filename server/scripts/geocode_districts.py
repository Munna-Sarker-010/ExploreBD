import json, time, urllib.parse, urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "app" / "data" / "bd_dataset.json"
OUT = Path(__file__).resolve().parents[1] / "app" / "data" / "district_coords.json"

dataset = json.loads(DATA.read_text(encoding="utf-8"))
coords = {}
for d in dataset["districts"]:
    name = d["name"]
    q = f"{name} District, Bangladesh"
    url = "https://nominatim.openstreetmap.org/search?q=" + urllib.parse.quote(q) + "&format=json&limit=1"
    req = urllib.request.Request(url, headers={"User-Agent": "ExploreBD/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.load(r)
        if data:
            coords[name] = {"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}
            print("OK", name, coords[name])
        else:
            coords[name] = None
            print("MISS", name)
    except Exception as e:
        coords[name] = None
        print("ERR", name, e)
    time.sleep(1.1)

OUT.write_text(json.dumps(coords, indent=2, ensure_ascii=False), encoding="utf-8")
print("Saved", OUT)
