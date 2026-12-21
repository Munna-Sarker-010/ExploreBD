"""Curate the Bangladesh dataset.

- Remove entries that are not real tourist spots (shops, offices, schools,
  private houses, roads, generic no-review listings, etc.).
- Add an accurate `tags` list to every kept place.
- Trim railway stations to important, active ones (junctions, district-level
  stations, stations with a Wikipedia article or photo). Keep all airports and
  bus terminals.
- Rebuild each district's place and station name lists.

Usage (from the server folder):
    venv/Scripts/python.exe scripts/curate_dataset.py
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "app" / "data" / "bd_dataset.json"

TOURIST_KW = re.compile(
    r"floating|beel|bil|beach|sea beach|hill|mountain|peak|waterfall|falls|jharna|"
    r"lake|dighi|river|nadi|forest|sundarban|mangrove|park|garden|island|dwip|haor|"
    r"tea|garden|museum|monument|fort|palace|rajbari|zamindar|ruins|heritage|"
    r"archaeolog|temple|mosque|shrine|mazar|dargah|pagoda|monastery|church|cave|"
    r"cliff|viewpoint|scenic|water park|eco park|national park|reserve|wildlife|"
    r"sanctuary|arboretum|botanical|waterfront|ghat|water body|reservoir|pond|pukur|"
    r"camping|trek|hiking|trail|adventure|shuvolong|nafakhum|bihar|vihara|stupa|mura|"
    r"wari|mahasthangarh|paharpur|somapura|mainamati|kantanagar|panam|lalbagh|"
    r"ahsan manzil|sonargaon|jaflong|srimangal|bandarban|rangamati|kuakata|cox|"
    r"sundarban|nijhum|saint martin|st\.?\s*martin|nilgiri|sajek|keokradong|"
    r"tajingdong|chimbuk|nilachal|beel|bil|haor|ghat",
    re.I,
)

SPECIFIC_GOOD_CAT = {
    "park", "garden", "museum", "mosque", "hindu temple", "buddhist temple",
    "monument", "heritage building", "nature preserve", "national park",
    "ecological park", "national reserve", "hiking area", "amusement park",
    "theme park", "water park", "wildlife park", "state park", "city park",
    "botanical garden", "arboretum", "monastery", "castle", "island", "lake",
    "scenic spot", "off roading area", "picnic ground", "bird watching area",
    "campground", "bridge", "memorial park", "historical place museum",
    "history museum", "local history museum", "archaeological museum",
    "art museum", "heritage museum", "war museum", "museum of space history",
}

JUNK_STRONG = re.compile(
    r"office|school|college|university|bank|telecom|shop|store|market|bazar|bazaar|"
    r"road|street|rasta|sarak|mor\b|more\b|gate\b|playground|stadium|villa|vila\b|"
    r"nongovernmental|non-governmental|non profit|non-profit|cemetery|graveyard|"
    r"kabristan|shashan|ferry terminal|bus stand|launch terminal|atm|pharmacy|"
    r"hospital|clinic|restaurant|hotel|resort|cafe|upazila\b|no reviews|donation for|"
    r"branch office",
    re.I,
)

PRIVATE_HOUSE = re.compile(r"\bhouse of\b|\bvilla\b|\bvila\b|private residence", re.I)

GENERIC = re.compile(
    r" is a (known tourist place|tourist attraction|historical landmark|historical place|"
    r"park|garden|hiking area|mosque|bridge|memorial park|hindu temple|market|museum|"
    r"place of worship|manor house|playground|religious destination|amusement park|"
    r"nature preserve|ecological park|national reserve|buddhist temple|shrine|monument|"
    r"heritage building) in ",
    re.I,
)

OBSCURE = re.compile(
    r"mini|hotel|road|highway|gate|circle|point|town|new town|bazar|market|"
    r"mor\b|more\b|stand|terminal|house|bari|villa|bhaban|office|school|college|"
    r"university|complex",
    re.I,
)

BAD_CAT = {
    "no reviews", "non-governmental organization", "non-profit organization",
    "corporate office", "bangladesh", "village hall", "luterchar", "sarail",
    "park & ride", "boat rental service", "tourist information center",
    "guest house", "resort hotel", "ferry terminal", "cruise terminal", "port",
    "river port", "market", "bazar", "playground", "stadium", "fishing area",
    "parking lot", "atm", "bank", "tea market place",
}


def is_junk(p):
    name = p["name"]
    cat = (p.get("category") or "").strip().lower()
    if "war cemetery" in name.lower():
        return False
    if JUNK_STRONG.search(name) and not TOURIST_KW.search(name):
        return True
    if PRIVATE_HOUSE.search(name):
        if not any(k in name.lower() for k in ("jomidar", "rajbari", "mansion", "palace")):
            return True
    if cat in BAD_CAT:
        return True
    if "upazila" in name.lower() and not TOURIST_KW.search(name):
        return True
    return False


def keep_place(p):
    if is_junk(p):
        return False
    name = p["name"]
    cat = (p.get("category") or "").strip().lower()
    summ = p.get("summary") or ""
    if p.get("image") or p.get("sourceUrl"):
        return True
    if OBSCURE.search(name):
        return False
    if TOURIST_KW.search(name):
        return True
    if cat in SPECIFIC_GOOD_CAT:
        return True
    if not GENERIC.search(summ):
        return True
    return False


TAG_RULES = [
    ("hill", re.compile(r"\bhills?\b|peak|nilgiri|sajek|keokradong|tajingdong|chimbuk|nilachal", re.I)),
    ("beach", re.compile(r"\bbeaches?\b|sea beach|\bcoasts?\b|\bmarine\b|\bsurf\b|\bshores?\b|kuakata|patenga|kattali|inani|himchari|cox'?s?\s*bazar", re.I)),

    ("waterfall", re.compile(r"waterfall|falls|cascade|jharna|nafakhum|shoilo", re.I)),
    ("lake", re.compile(r"lake|dighi|sagar|reservoir|pond|pukur|beel|bil|haor|wetland|river|nadi|ghat|waterfront|stream|brahmaputra|padma|jamuna|meghna|surma|kushiyara", re.I)),
    ("island", re.compile(r"island|dwip|st\.?\s*martin|kutubdia|sandwip|manpura|nijhum", re.I)),
    ("forest", re.compile(r"forest|sundarban|mangrove|eco park|national park|reserve|wildlife|sanctuary|arboretum|botanical|jungle|safari", re.I)),
    ("tea", re.compile(r"tea|plantation|sreemangal|srimangal", re.I)),
    ("religious", re.compile(r"temple|mosque|shrine|church|pagoda|monastery|gurudwara|ashram|mazar|dargah|pir|khanqa|vihara|stupa", re.I)),
    ("history", re.compile(r"museum|gallery|memorial|monument|fort|palace|rajbari|zamindar|ruins|heritage|archaeolog|historical|mahasthangarh|paharpur|somapura|mainamati|kantanagar|panam|lalbagh|ahsan manzil|sonargaon|wari|mura|shahid minar|liberation", re.I)),
    ("nature", re.compile(r"nature|wildlife|zoo|safari|bird|animal|tiger|deer|elephant|eco\s?park", re.I)),
    ("park", re.compile(r"park|garden|botanical|arboretum|picnic|amusement|theme|water park", re.I)),
    ("adventure", re.compile(r"adventure|trek|hiking|cave|cliff|camp|viewpoint|scenic|boating|cruise|off road|trail|watchtower|hilltop", re.I)),
]


def tags_for(p):
    text = " ".join(str(p.get(k) or "") for k in ("name", "summary", "history", "category", "upazila", "district"))
    tags = [t for t, rx in TAG_RULES if rx.search(text)]
    if not tags:
        cat = (p.get("category") or "").strip().lower()
        if "park" in cat or "garden" in cat:
            tags.append("park")
        elif "museum" in cat:
            tags.append("history")
        elif "temple" in cat or "mosque" in cat or "shrine" in cat:
            tags.append("religious")
        elif "historical" in cat:
            tags.append("history")
        else:
            tags.append("nature")
    # de-dup preserve order
    seen = set()
    out = []
    for t in tags:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def keep_station(s):
    if s["type"] == "airport":
        return True
    if s["type"] == "bus_terminal":
        return True
    if s["type"] == "railway_station":
        n = s["name"].lower()
        if "junction" in n:
            return True
        if s.get("image"):
            return True
        if s.get("sourceUrl"):
            return True
        if s["district"].lower() in n:
            return True
        return False
    return True


def main():
    data = json.loads(DATASET.read_text(encoding="utf-8"))
    districts = data["districts"]
    places = data["places"]
    stations = data["stations"]

    kept_places = [p for p in places if keep_place(p)]
    for p in kept_places:
        p["tags"] = tags_for(p)

    kept_names_by_district = {}
    for d in districts:
        kept_names_by_district[d["name"]] = set(
            p["name"] for p in kept_places if p["district"] == d["name"]
        )

    for d in districts:
        d["places"] = [n for n in d.get("places", []) if n in kept_names_by_district[d["name"]]]

    kept_stations = [s for s in stations if keep_station(s)]
    for d in districts:
        d["railwayStations"] = [n for n in d.get("railwayStations", [])
                                if any(s["name"] == n and s["district"] == d["name"] and s["type"] == "railway_station" for s in kept_stations)]
        d["airports"] = [n for n in d.get("airports", [])
                         if any(s["name"] == n and s["district"] == d["name"] and s["type"] == "airport" for s in kept_stations)]
        d["busTerminals"] = [n for n in d.get("busTerminals", [])
                             if any(s["name"] == n and s["district"] == d["name"] and s["type"] == "bus_terminal" for s in kept_stations)]

    data["places"] = kept_places
    data["stations"] = kept_stations

    DATASET.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    from collections import Counter
    print(f"Places: {len(places)} -> {len(kept_places)} (removed {len(places) - len(kept_places)})")
    print(f"Stations: {len(stations)} -> {len(kept_stations)}")
    print("  airports:", sum(1 for s in kept_stations if s["type"] == "airport"))
    print("  rail:", sum(1 for s in kept_stations if s["type"] == "railway_station"))
    print("  bus:", sum(1 for s in kept_stations if s["type"] == "bus_terminal"))
    c = Counter(p["district"] for p in kept_places)
    print("Districts with places:", sum(1 for d in districts if d["places"]))
    print("Min places per district:", min(c.values()))


if __name__ == "__main__":
    main()
