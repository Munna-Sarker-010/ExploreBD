"""Export the Bangladesh dataset to the frontend as JSON.

Usage (from the repo root):
    server/venv/Scripts/python.exe server/scripts/export_bd_data.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))

from app.data.bangladesh import (  # noqa: E402
    DIVISIONS,
    detect_district,
    dataset_payload,
    suggest_places,
)


def main() -> None:
    payload = dataset_payload()
    districts = payload["districts"]
    places = payload["places"]
    stations = payload["stations"]

    assert len(districts) == 64, f"Expected 64 districts, got {len(districts)}"
    names = [d["name"] for d in districts]
    assert len(set(names)) == 64, "District names must be unique"
    assert all(d["places"] for d in districts), "Every district must have tourist places"
    assert all(d.get("summary") for d in districts), "Every district must have a summary"

    rail = [s for s in stations if s["type"] == "railway_station"]
    airports = [s for s in stations if s["type"] == "airport"]
    buses = [s for s in stations if s["type"] == "bus_terminal"]
    assert len(rail) >= 100, f"Expected the important railway station list, got {len(rail)}"
    assert len(airports) >= 8, f"Expected active airports, got {len(airports)}"
    assert buses, "Expected bus terminals"
    assert all(p.get("image") or p.get("sourceUrl") or p.get("summary") for p in places)

    out_dir = ROOT / "client" / "src" / "data"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "bangladesh.json"
    out_file.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # Quick sanity checks for the lookup helpers.
    assert detect_district("Dhaka, Bangladesh")["name"] == "Dhaka"
    assert detect_district("Kuakata Sea Beach, Patuakhali")["name"] == "Patuakhali"
    assert detect_district("Sajek Valley")["name"] == "Rangamati"
    assert detect_district("Mumbai, India") is None
    assert any("Kamalapur" in s["description"] for s in suggest_places("kamalapur", kind="origin"))
    assert any(s["type"] == "railway_station" for s in suggest_places("akhaura junction", kind="origin"))
    assert any(s["type"] == "airport" and s["district"] == "Nilphamari" for s in suggest_places("saidpur", kind="origin"))
    assert any(s["district"] == "Cox's Bazar" for s in suggest_places("cox", kind="destination"))
    assert any(s["district"] == "Dhaka" and s["type"] == "bus_terminal" for s in suggest_places("gabtoli", kind="origin"))

    print(f"Wrote {out_file} ({len(districts)} districts) {out_file.stat().st_size} bytes")
    print(
        f"places={len(places)} (with photo={sum(1 for p in places if p.get('image'))}) "
        f"railway_stations={len(rail)} airports={len(airports)} bus_terminals={len(buses)}"
    )
    print(f"photos: places={sum(1 for p in places if p.get('image'))} stations={sum(1 for s in stations if s.get('image'))} districts={sum(1 for d in districts if d.get('image'))}")


if __name__ == "__main__":
    main()
