"""Fill missing upazila (sub-district) data in the Bangladesh dataset.

- Adds the upazila list for districts that have none (Netrokona, Chapainawabganj).
- For places without an upazila, looks for a matching upazila name in the
  place name, summary or history text.

Usage (from the server folder):
    venv/Scripts/python.exe scripts/assign_upazilas.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "app" / "data" / "bd_dataset.json"

EXTRA_UPAZILAS = {
    "Netrokona": [
        "Atpara",
        "Barhatta",
        "Durgapur",
        "Kalmakanda",
        "Kendua",
        "Khaliajuri",
        "Madan",
        "Mohanganj",
        "Netrokona Sadar",
        "Purbadhala",
    ],
    "Chapainawabganj": [
        "Bholahat",
        "Gomastapur",
        "Nachole",
        "Chapainawabganj Sadar",
        "Shibganj",
    ],
}


def main() -> None:
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    districts = data["districts"]

    added_lists = 0
    for d in districts:
        if not d.get("upazilas") and d["name"] in EXTRA_UPAZILAS:
            d["upazilas"] = EXTRA_UPAZILAS[d["name"]]
            added_lists += 1

    upazilas_by_district = {d["name"]: d.get("upazilas", []) for d in districts}

    filled = 0
    still_missing = 0
    for p in data["places"]:
        if p.get("upazila"):
            continue
        names = sorted(upazilas_by_district.get(p["district"], []), key=len, reverse=True)
        text = " ".join(str(p.get(k) or "") for k in ("name", "summary", "history"))
        found = None
        for u in names:
            if re.search(r"\b" + re.escape(u) + r"\b", text, re.IGNORECASE):
                found = u
                break
        if found:
            p["upazila"] = found
            filled += 1
        else:
            still_missing += 1

    DATASET.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Added upazila lists: {added_lists} districts")
    print(f"Filled place upazilas: {filled}")
    print(f"Places still without upazila: {still_missing}")


if __name__ == "__main__":
    main()
