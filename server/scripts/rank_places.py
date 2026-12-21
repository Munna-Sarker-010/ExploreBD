"""Add a `popularity` field to every place in the BD dataset.

Run from the repo root:
    server/venv/Scripts/python.exe server/scripts/rank_places.py --report
    server/venv/Scripts/python.exe server/scripts/rank_places.py --apply

Hand-picked iconic spots per category receive the highest scores; every other
place gets a small score from its photo, source, summary and coordinates.
The same field is shared by Explore 64 Districts and trip-creation matching.
"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "server"))
SERVER_FILE = ROOT / "server" / "app" / "data" / "bd_dataset.json"

# Hand-picked iconic spots, highest score first, per category (tag).
from app.data.popularity import TOP_BY_CATEGORY, top_index

def simple_score(place):
    score = 0
    if place.get("image"):
        score += 4
    if place.get("sourceUrl"):
        score += 3
    summary = place.get("summary") or ""
    if len(summary) > 210:
        score += 3
    score += min(len(summary), 300) // 100
    if place.get("latitude") is not None and place.get("longitude") is not None:
        score += 1
    return score


def popularity_for(place):
    best = 0
    for tag in place.get("tags") or []:
        idx = top_index(place.get("name"), tag)
        if idx is not None:
            score = 1000 - idx * 5
            if score > best:
                best = score
    if best == 0:
        best = simple_score(place)
    return int(best)


def main():
    apply = "--apply" in sys.argv
    data = json.loads(SERVER_FILE.read_text(encoding="utf-8"))
    places = data["places"]
    before = [p.get("popularity") for p in places[:3]]

    top_hits = 0
    for p in places:
        p["popularity"] = popularity_for(p)
        if p["popularity"] >= 900:
            top_hits += 1

    print(f"Places: {len(places)}")
    print(f"Iconic (popularity >= 900): {top_hits}")
    print("Top 12 by popularity:")
    for p in sorted(places, key=lambda x: (-x["popularity"], x["name"].lower()))[:12]:
        print(f"  {p['popularity']:4d}  {p['name']} [{p['district']}] tags={p.get('tags')}")

    if not apply:
        print("Report only. Run with --apply to write the file.")
        return

    backup_dir = Path(tempfile.gettempdir()) / "explorebd-data-backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SERVER_FILE, backup_dir / "bd_dataset.pre-popularity.json")

    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    SERVER_FILE.write_text(text, encoding="utf-8")
    print(f"Wrote {SERVER_FILE}")


if __name__ == "__main__":
    main()