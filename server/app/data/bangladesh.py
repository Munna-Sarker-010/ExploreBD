"""Bangladesh travel data for ExploreBD.

One source of truth for:
- all 64 districts and their tourist places with details and photos
- every railway station (466), all airports (25) and district bus terminals
- lookup helpers used by the API, the trip planner and the AI assistant

The data lives in bd_dataset.json. It is built from Wikipedia, Wikidata and
Wikimedia Commons (photo credits are stored per item). Run
server/scripts/export_bd_data.py to regenerate client/src/data/bangladesh.json.
"""

from __future__ import annotations

import json
import math
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DIVISIONS: list[str] = [
    "Barishal",
    "Chattogram",
    "Dhaka",
    "Khulna",
    "Mymensingh",
    "Rajshahi",
    "Rangpur",
    "Sylhet",
]

# Common alternate spellings mapped to the official district name.
DISTRICT_ALIASES: dict[str, str] = {
    "chittagong": "Chattogram",
    "comilla": "Cumilla",
    "jessore": "Jashore",
    "bogra": "Bogura",
    "barisal": "Barishal",
    "coxs bazar": "Cox's Bazar",
    "cox bazar": "Cox's Bazar",
    "coxsbazar": "Cox's Bazar",
    "chapai nawabganj": "Chapainawabganj",
    "nawabganj": "Chapainawabganj",
    "jhenidah": "Jhenaidah",
    "netrakona": "Netrokona",
    "moulavi bazar": "Moulvibazar",
    "maulvibazar": "Moulvibazar",
    "sreemangal": "Moulvibazar",
    "sunamgonj": "Sunamganj",
}

_DATA_FILE = Path(__file__).with_name("bd_dataset.json")
_COORDS_FILE = Path(__file__).with_name("district_coords.json")
_DATASET: dict[str, Any] = json.loads(_DATA_FILE.read_text(encoding="utf-8"))
_DISTRICT_COORDS: dict[str, dict[str, float]] = (
    json.loads(_COORDS_FILE.read_text(encoding="utf-8")) if _COORDS_FILE.exists() else {}
)

DISTRICTS: list[dict[str, Any]] = _DATASET["districts"]
PLACES: list[dict[str, Any]] = _DATASET["places"]
STATIONS: list[dict[str, Any]] = _DATASET["stations"]
PLACE_BY_KEY: dict[tuple[str, str], dict[str, Any]] = {
    (p["district"], p["name"]): p for p in PLACES
}
STATION_BY_KEY: dict[tuple[str, str], dict[str, Any]] = {
    (s["district"], s["name"]): s for s in STATIONS
}


# ---------------------------------------------------------------------------
# Lookup helpers
# ---------------------------------------------------------------------------

DISTRICT_BY_NAME: dict[str, dict[str, Any]] = {d["name"]: d for d in DISTRICTS}

_PLACE_TO_DISTRICT: dict[str, str] = {}
for _d in DISTRICTS:
    _PLACE_TO_DISTRICT[_d["name"].lower()] = _d["name"]
    for _p in [*_d["places"], *_d["railwayStations"], *_d.get("airports", [])]:
        _PLACE_TO_DISTRICT.setdefault(_p.lower(), _d["name"])


def _norm(text: str) -> str:
    return " ".join((text or "").lower().replace("\u2019", "'").split())


def detect_district(text: str) -> dict[str, Any] | None:
    """Find the Bangladesh district that best matches a free-text place name."""
    raw = (text or "").strip()
    if not raw:
        return None

    # Direct match first (exact district name or alias).
    lowered = _norm(raw)
    compact = lowered.replace(",", " ").replace("bangladesh", " ").strip()
    compact = " ".join(compact.split())

    for name, district in DISTRICT_BY_NAME.items():
        if compact == _norm(name):
            return district
    if lowered in DISTRICT_ALIASES:
        return DISTRICT_BY_NAME.get(DISTRICT_ALIASES[lowered])

    # Strip common suffixes such as "Sadar" / "District".
    first_part = _norm(compact.split(",")[0]) if compact else ""
    first_clean = first_part.replace(" district", "").replace(" sadar", "").strip()
    for name, district in DISTRICT_BY_NAME.items():
        if first_clean == _norm(name):
            return district
    if first_clean in DISTRICT_ALIASES:
        return DISTRICT_BY_NAME.get(DISTRICT_ALIASES[first_clean])

    # Any district name inside the text (longest match wins).
    best_name: str | None = None
    best_len = 0
    for name, district in DISTRICT_BY_NAME.items():
        n = _norm(name)
        if len(n) >= 4 and n in lowered and len(n) > best_len:
            best_name = name
            best_len = len(n)
    if best_name:
        return DISTRICT_BY_NAME[best_name]

    # Known tourist place, station or terminal name inside the text.
    for place, district_name in _PLACE_TO_DISTRICT.items():
        if len(place) >= 4 and place in lowered and len(place) > best_len:
            best_name = district_name
            best_len = len(place)
    if best_name:
        return DISTRICT_BY_NAME[best_name]

    for alias, district_name in DISTRICT_ALIASES.items():
        if alias in lowered and len(alias) > best_len:
            best_name = district_name
            best_len = len(alias)
    if best_name:
        return DISTRICT_BY_NAME[best_name]

    return None


# ---------------------------------------------------------------------------
# Origin lookup: division, district, upazila or a known place
# ---------------------------------------------------------------------------

_DIVISION_HQ: dict[str, str] = {
    "Barishal": "Barishal",
    "Chattogram": "Chattogram",
    "Dhaka": "Dhaka",
    "Khulna": "Khulna",
    "Mymensingh": "Mymensingh",
    "Rajshahi": "Rajshahi",
    "Rangpur": "Rangpur",
    "Sylhet": "Sylhet",
}


def _build_upazila_coords() -> dict[tuple[str, str], tuple[float, float]]:
    """Average coordinates of dataset places that name an upazila."""
    acc: dict[tuple[str, str], list[tuple[float, float]]] = {}
    for _p in PLACES:
        _u = (_p.get("upazila") or "").strip().lower()
        _lat, _lng = _p.get("latitude"), _p.get("longitude")
        if not _u or _lat is None or _lng is None:
            continue
        try:
            acc.setdefault((_p["district"], _u), []).append((float(_lat), float(_lng)))
        except (TypeError, ValueError):
            continue
    out: dict[tuple[str, str], tuple[float, float]] = {}
    for _key, _pts in acc.items():
        out[_key] = (
            sum(a for a, _ in _pts) / len(_pts),
            sum(b for _, b in _pts) / len(_pts),
        )
    return out


_UPAZILA_COORDS: dict[tuple[str, str], tuple[float, float]] = _build_upazila_coords()
_PLACES_BY_NAME: dict[str, list[dict[str, Any]]] = {}
for _p in PLACES:
    _PLACES_BY_NAME.setdefault(_norm(_p.get("name") or ""), []).append(_p)


def _district_coord_pair(name: str) -> tuple[float | None, float | None]:
    dc = district_coords(name) or {}
    return dc.get("lat"), dc.get("lon")


def resolve_origin(text: str) -> dict[str, Any] | None:
    """Resolve free-text origin to coordinates and admin area.

    Accepts a division, a district, an upazila or a known place. The level
    with the most exact match wins. Returns None when nothing matches.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    cleaned = re.sub(r",?\s*bangladesh\s*$", "", raw, flags=re.I).strip()
    if not cleaned:
        return None
    lowered = _norm(cleaned)

    # 1. Explicit division ("Dhaka Division").
    if "division" in lowered:
        for div in DIVISIONS:
            if _norm(div) in lowered:
                hq = _DIVISION_HQ[div]
                lat, lng = _district_coord_pair(hq)
                return {
                    "label": f"{div} Division",
                    "level": "division",
                    "district": hq,
                    "division": div,
                    "lat": lat,
                    "lng": lng,
                }

    parts = [p.strip() for p in cleaned.split(",") if p.strip()]
    first = parts[0] if parts else cleaned
    first_norm = _norm(first)
    district_hint: str | None = None
    for part in parts[1:]:
        dd = detect_district(part)
        if dd:
            district_hint = dd["name"]
            break

    # 2. Exact district name or alias.
    exact_district = None
    for name in DISTRICT_BY_NAME:
        if first_norm == _norm(name):
            exact_district = name
            break
    if exact_district is None and first_norm in DISTRICT_ALIASES:
        exact_district = DISTRICT_ALIASES[first_norm]
    if exact_district:
        d = DISTRICT_BY_NAME[exact_district]
        lat, lng = _district_coord_pair(d["name"])
        return {
            "label": f"{d['name']}, Bangladesh",
            "level": "district",
            "district": d["name"],
            "division": d["division"],
            "lat": lat,
            "lng": lng,
        }

    # 3. Known tourist place / station / terminal with coordinates.
    place_hits = _PLACES_BY_NAME.get(first_norm) or []
    if not place_hits:
        place_hits = [p for p in PLACES if _norm(p.get("name") or "") == _norm(cleaned)]
    if place_hits:
        chosen_place = None
        if district_hint:
            chosen_place = next((p for p in place_hits if p.get("district") == district_hint), None)
            if chosen_place is None:
                chosen_place = place_hits[0]
        elif len(place_hits) == 1:
            chosen_place = place_hits[0]
        if chosen_place is not None and chosen_place.get("latitude") is not None and chosen_place.get("longitude") is not None:
            try:
                return {
                    "label": f"{chosen_place['name']}, {chosen_place['district']}",
                    "level": "place",
                    "district": chosen_place["district"],
                    "division": chosen_place.get("division"),
                    "lat": float(chosen_place["latitude"]),
                    "lng": float(chosen_place["longitude"]),
                }
            except (TypeError, ValueError):
                pass

    # 4. Upazila ("Amtali, Barguna" or "Amtali Upazila").
    up_name = re.sub(r"\s+upazila$", "", first_norm).strip()
    up_candidates: list[tuple[dict[str, Any], str]] = []
    for d in DISTRICTS:
        for u in d.get("upazilas", []):
            if _norm(u) == up_name:
                up_candidates.append((d, u))
    if up_candidates:
        chosen = None
        if district_hint:
            chosen = next((c for c in up_candidates if c[0]["name"] == district_hint), None)
        elif len(up_candidates) == 1:
            chosen = up_candidates[0]
        else:
            for c in up_candidates:
                if _norm(c[0]["name"]) in lowered:
                    chosen = c
                    break
            if chosen is None:
                chosen = up_candidates[0]
        if chosen is not None:
            d, u = chosen
            pair = _UPAZILA_COORDS.get((d["name"], _norm(u)))
            if pair is None:
                lat, lng = _district_coord_pair(d["name"])
            else:
                lat, lng = pair
            return {
                "label": f"{u} Upazila, {d['name']}",
                "level": "upazila",
                "district": d["name"],
                "division": d["division"],
                "lat": lat,
                "lng": lng,
            }

    # 5. Any district name inside the text (e.g. "Rahmatpur, Mymensingh").
    dd = detect_district(cleaned)
    if dd:
        lat, lng = _district_coord_pair(dd["name"])
        return {
            "label": cleaned,
            "level": "district",
            "district": dd["name"],
            "division": dd["division"],
            "lat": lat,
            "lng": lng,
        }
    return None


def _nominatim_suggest(query: str, limit: int = 8) -> list[dict[str, str]]:
    """Live Bangladesh locality suggestions via OpenStreetMap Nominatim."""
    out: list[dict[str, str]] = []
    try:
        params = {
            "q": (query or "").strip() + ", Bangladesh",
            "format": "json",
            "addressdetails": 1,
            "limit": max(1, min(limit, 12)),
            "countrycodes": "bd",
            "accept-language": "en",
        }
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "ExploreBD/1.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return out
    _JUNK_CLASSES = {"highway", "railway", "aeroway", "man_made"}
    _JUNK_TYPES = {
        "road", "residential", "tertiary", "secondary", "primary", "trunk", "motorway",
        "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
        "unclassified", "service", "track", "path", "footway", "cycleway", "living_street",
        "pedestrian", "intersection", "crossing", "turning_circle", "bus_stop", "traffic_signals",
        "stop", "give_way", "mini_roundabout", "street_lamp", "milestone",
    }
    for r in data or []:
        cls = (r.get("class") or "").lower()
        typ = (r.get("type") or "").lower()
        if cls in _JUNK_CLASSES or typ in _JUNK_TYPES:
            continue
        if "road" in typ or "street" in typ or "intersection" in typ or "corner" in typ:
            continue
        addr = r.get("address") or {}
        name = r.get("name") or (r.get("display_name") or "").split(",")[0].strip()
        district = (
            addr.get("state_district")
            or addr.get("county")
            or addr.get("state")
            or ""
        ).strip()
        # Normalize to a known district when possible.
        dd = detect_district(district) if district else None
        if dd:
            district = dd["name"]
            division = dd.get("division")
        else:
            division = None
            for dn, ddx in DISTRICT_BY_NAME.items():
                if dn.lower() == district.lower():
                    division = ddx.get("division")
                    district = dn
                    break
        desc = name
        if district and district.lower() not in name.lower():
            desc = f"{name}, {district}"
        subtitle = f"{str(r.get('type') or 'place').replace('_', ' ').title()} • {district}" if district else str(r.get("type") or "place")
        out.append({
            "description": desc,
            "subtitle": subtitle,
            "type": "place",
            "district": district,
            "division": division,
        })
    return out


async def detect_district_async(text: str):
    """Async district detection with Nominatim fallback for small localities."""
    d = detect_district(text)
    if d:
        return d
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        import httpx
        async with httpx.AsyncClient(timeout=4) as client:
            r = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": raw + ", Bangladesh", "format": "json", "addressdetails": 1, "limit": 1, "countrycodes": "bd", "accept-language": "en"},
                headers={"User-Agent": "ExploreBD/1.0"},
            )
            data = r.json()
    except Exception:
        data = []
    if data:
        addr = data[0].get("address") or {}
        district = addr.get("state_district") or addr.get("county") or addr.get("state")
        if district:
            d = detect_district(district)
            if d:
                return d
        dn = data[0].get("display_name") or ""
        d = detect_district(dn)
        if d:
            return d
    return None


def _search_index() -> list[dict[str, str]]:
    index: list[dict[str, str]] = []
    for div in DIVISIONS:
        index.append(
            {
                "description": f"{div} Division",
                "subtitle": "Division • Bangladesh",
                "type": "division",
                "district": "",
                "division": div,
            }
        )
    for d in DISTRICTS:
        index.append(
            {
                "description": f"{d['name']}, Bangladesh",
                "subtitle": f"District • {d['division']} Division",
                "type": "district",
                "district": d["name"],
                "division": d["division"],
            }
        )
        for u in d.get("upazilas", []):
            index.append(
                {
                    "description": f"{u}, {d['name']}",
                    "subtitle": f"Upazila • {d['name']} District",
                    "type": "upazila",
                    "district": d["name"],
                    "division": d["division"],
                }
            )
        for p in d["places"]:
            index.append(
                {
                    "description": f"{p}, {d['name']}",
                    "subtitle": f"Tourist place • {d['name']}",
                    "type": "place",
                    "district": d["name"],
                    "division": d["division"],
                }
            )
        for s in d["railwayStations"]:
            index.append(
                {
                    "description": s,
                    "subtitle": f"Railway station • {d['name']}",
                    "type": "railway_station",
                    "district": d["name"],
                    "division": d["division"],
                }
            )
        for a in d.get("airports", []):
            index.append(
                {
                    "description": a,
                    "subtitle": f"Airport • {d['name']}",
                    "type": "airport",
                    "district": d["name"],
                    "division": d["division"],
                }
            )
        for b in d["busTerminals"]:
            index.append(
                {
                    "description": b,
                    "subtitle": f"Bus terminal • {d['name']}",
                    "type": "bus_terminal",
                    "district": d["name"],
                    "division": d["division"],
                }
            )
    return index


_SEARCH_INDEX: list[dict[str, str]] | None = None


def _get_index() -> list[dict[str, str]]:
    global _SEARCH_INDEX
    if _SEARCH_INDEX is None:
        _SEARCH_INDEX = _search_index()
    return _SEARCH_INDEX


_TYPE_ORDER = {"division": 0, "district": 1, "upazila": 2, "place": 3, "railway_station": 4, "airport": 5, "bus_terminal": 6}


def suggest_places(query: str, kind: str = "origin", limit: int = 10) -> list[dict[str, str]]:
    """Return real Bangladesh suggestions for the given query text."""
    q = _norm(query)
    if not q:
        return []

    tokens = [t for t in q.replace(",", " ").split() if t]
    if not tokens:
        return []

    # "cox's bazar" should also match "cox bazar" style input.
    scored: list[tuple[int, int, int, dict[str, str]]] = []
    for entry in _get_index():
        text = _norm(f"{entry['description']} {entry['subtitle']}")
        if not all(tok in text for tok in tokens):
            continue

        desc = _norm(entry["description"])
        if desc.startswith(q):
            score = 60
        elif any(word.startswith(tokens[0]) for word in desc.split()):
            score = 40
        elif q in desc:
            score = 30
        else:
            score = 10

        # Full token-prefix match gets a bonus.
        if all(any(word.startswith(tok) for word in desc.split()) for tok in tokens):
            score += 15

        if kind == "origin" and entry["type"] in ("division", "district", "upazila"):
            score += 5
        if kind == "destination" and entry["type"] == "place":
            score += 5

        scored.append((score, _TYPE_ORDER.get(entry["type"], 9), len(desc), entry))

    scored.sort(key=lambda x: (-x[0], x[1], x[2]))
    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for _, _, _, entry in scored:
        key = entry["description"].lower()
        if key in seen:
            continue
        seen.add(key)
        results.append(dict(entry))
        if len(results) >= limit:
            break

    # Live search: cover every Bangladesh locality (e.g. Rahmatpur, Mymensingh)
    # that is not in the built-in dataset, using OpenStreetMap Nominatim.
    if len(results) < limit and len(q) >= 3:
        for entry in _nominatim_suggest(query, limit - len(results)):
            key = entry["description"].lower()
            if key in seen:
                continue
            seen.add(key)
            results.append(entry)
            if len(results) >= limit:
                break
    return results


def districts_payload() -> list[dict[str, Any]]:
    """Data used by the frontend 'Explore Bangladesh' section and API."""
    out: list[dict[str, Any]] = []
    for d in DISTRICTS:
        out.append(
            {
                "name": d["name"],
                "slug": d.get("slug"),
                "division": d["division"],
                "summary": d.get("summary", ""),
                "image": d.get("image"),
                "imageCredit": d.get("imageCredit"),
                "imageLicense": d.get("imageLicense"),
                "imagePage": d.get("imagePage"),
                "places": list(d["places"]),
                "upazilas": list(d.get("upazilas", [])),
                "railwayStations": list(d["railwayStations"]),
                "airports": list(d.get("airports", [])),
                "busTerminals": list(d["busTerminals"]),
            }
        )
    return out


def dataset_payload() -> dict[str, Any]:
    """Full dataset for the frontend: districts, places and stations with details."""
    return {
        "version": _DATASET.get("version"),
        "credits": _DATASET.get("credits"),
        "sources": _DATASET.get("sources", []),
        "divisions": DIVISIONS,
        "districts": districts_payload(),
        "places": PLACES,
        "stations": STATIONS,
    }


def _compact_district_line(d: dict[str, Any]) -> str:
    rail = ", ".join(d["railwayStations"]) if d["railwayStations"] else "no railway station"
    bus = ", ".join(d["busTerminals"])
    places = ", ".join(d["places"])
    air = ", ".join(d.get("airports", [])) if d.get("airports") else "no airport"
    return f"- {d['name']} ({d['division']}): places: {places} | rail: {rail} | air: {air} | bus: {bus}"


def build_district_profile(district: dict[str, Any]) -> str:
    rail = ", ".join(district["railwayStations"]) if district["railwayStations"] else "No railway station in this district"
    airports = district.get("airports") or []
    air = ", ".join(airports) if airports else "No airport in this district"
    return (
        f"District: {district['name']} ({district['division']} Division)\n"
        f"Tourist places: {', '.join(district['places'])}\n"
        f"Railway stations: {rail}\n"
        f"Airports: {air}\n"
        f"Bus terminals: {', '.join(district['busTerminals'])}"
    )


def build_bd_directory_text() -> str:
    """Compact, complete Bangladesh directory for AI prompts."""
    lines: list[str] = []
    for division in DIVISIONS:
        lines.append(f"{division} Division:")
        for d in DISTRICTS:
            if d["division"] == division:
                lines.append(_compact_district_line(d))
    return "\n".join(lines)


def district_coords(name: str) -> dict[str, float] | None:
    return _DISTRICT_COORDS.get(name)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def district_distance_km(origin_name: str | None, dest_name: str) -> float | None:
    if not origin_name:
        return None
    o = district_coords(origin_name)
    d = district_coords(dest_name)
    if not o or not d:
        return None
    return round(_haversine_km(o["lat"], o["lon"], d["lat"], d["lon"]), 1)


def _travel_meta(distance_km: float | None) -> dict[str, Any]:
    if distance_km is None:
        return {"distanceKm": None, "estimatedTravelHours": None, "suggestedDays": None, "costLevel": "Unknown"}
    hours = round(distance_km / 40.0, 1)
    if distance_km < 150:
        days = 1
        cost = "Low"
    elif distance_km < 300:
        days = 2
        cost = "Medium"
    else:
        days = 3
        cost = "High"
    return {
        "distanceKm": distance_km,
        "estimatedTravelHours": hours,
        "suggestedDays": days,
        "costLevel": cost,
    }



_PREFERENCE_DESTINATION_MAP: dict[str, list[str]] = {
    "beach": ["Cox's Bazar", "Patuakhali", "Barguna", "Chattogram", "Bhola"],
    "sea": ["Cox's Bazar", "Chattogram", "Patuakhali"],
    "coast": ["Cox's Bazar", "Chattogram", "Patuakhali"],
    "hill": ["Bandarban", "Rangamati", "Khagrachhari"],
    "mountain": ["Bandarban", "Rangamati", "Khagrachhari"],
    "trek": ["Bandarban", "Rangamati", "Khagrachhari"],
    "tea": ["Moulvibazar", "Sylhet", "Habiganj"],
    "history": ["Rajshahi", "Bagerhat", "Naogaon", "Bogura", "Pabna"],
    "heritage": ["Rajshahi", "Bagerhat", "Naogaon", "Bogura"],
    "archaeology": ["Rajshahi", "Naogaon", "Bogura", "Pabna"],
    "forest": ["Khulna", "Bagerhat", "Satkhira", "Sylhet", "Bandarban"],
    "sundarban": ["Khulna", "Bagerhat", "Satkhira"],
    "lake": ["Sunamganj", "Sylhet", "Kishoreganj", "Rangamati"],
    "haor": ["Sunamganj", "Sylhet", "Kishoreganj", "Netrokona"],
    "island": ["Bhola", "Patuakhali", "Barguna"],
    "nature": ["Sylhet", "Bandarban", "Rangamati", "Sunamganj", "Moulvibazar"],
    "waterfall": ["Moulvibazar", "Sylhet", "Bandarban", "Khagrachhari", "Rangamati"],
    "river": ["Chandpur", "Barishal", "Bhola", "Patuakhali"],
}


def suggest_destination_district(origin_text: str, preferences: str = "", budget: Any = 0):
    """Pick a Bangladesh district to suggest when the user leaves destination empty.

    Prefers preference-matching districts sorted by distance from the origin
    (nearest first) so the auto-suggested trip is a reasonable default.
    """
    origin_district = detect_district(origin_text)
    origin_name = origin_district["name"] if origin_district else None

    tokens = [t for t in re.split(r"\W+", (preferences or "").lower()) if t]

    # Collect districts that match the stated preference.
    matched: set[str] = set()
    for tok in tokens:
        for kw, districts in _PREFERENCE_DESTINATION_MAP.items():
            if (kw in tok) or (tok in kw):
                for dn in districts:
                    if dn != origin_name and dn in DISTRICT_BY_NAME:
                        matched.add(dn)

    if matched:
        def _key(n):
            dist = district_distance_km(origin_name, n)
            return (dist is None, dist if dist is not None else 10**9, n)
        best_name = sorted(matched, key=_key)[0]
        return DISTRICT_BY_NAME[best_name]

    # No preference match: fall back to scoring (original behaviour) but
    # break ties by distance from the origin.
    scores: dict[str, int] = {}
    for d in DISTRICTS:
        if d["name"] == origin_name:
            continue
        score = 0
        text = (d["name"] + " " + (d.get("summary") or "") + " " + " ".join(d.get("places", []))).lower()
        for tok in tokens:
            if tok and tok in text:
                score += 5
        for tok in tokens:
            for kw, districts in _PREFERENCE_DESTINATION_MAP.items():
                if (kw in tok) or (tok in kw):
                    if d["name"] in districts:
                        score += 20
        try:
            b = float(budget or 0)
        except (TypeError, ValueError):
            b = 0
        if b and b < 15000:
            score += min(5, len(d.get("places", [])) // 4)
        scores[d["name"]] = score

    if not scores:
        for cand in ["Cox's Bazar", "Sylhet", "Bandarban", "Rajshahi", "Khulna"]:
            if cand != origin_name and cand in DISTRICT_BY_NAME:
                return DISTRICT_BY_NAME[cand]

    def _dist_key(n):
        dist = district_distance_km(origin_name, n)
        return (dist is None, dist if dist is not None else 10**9)

    best_name = min(
        scores,
        key=lambda n: (-scores[n], _dist_key(n), n),
    )
    if scores[best_name] <= 0:
        for cand in ["Cox's Bazar", "Sylhet", "Bandarban", "Rajshahi", "Khulna"]:
            if cand != origin_name and cand in DISTRICT_BY_NAME:
                best_name = cand
                break
    return DISTRICT_BY_NAME[best_name]


def suggest_destination_options(origin_text: str, preferences: str = "", budget: Any = 0, limit: int = 0, transport_mode: str = "Auto", budget_tier: str = "Auto") -> list[dict[str, Any]]:
    """Return Bangladesh district suggestions for the 'suggest destinations' feature.

    When a preference is given (e.g. hill, beach), ALL matching districts are
    returned, sorted from nearest to farthest from the origin, so the user can
    pick a short/cheap trip or a longer/expensive one. When no preference is
    given, a small set of popular districts sorted by distance is returned.
    """
    origin_district = detect_district(origin_text)
    origin_name = origin_district["name"] if origin_district else None
    tokens = [t for t in re.split(r"\W+", (preferences or "").lower()) if t]

    # Preference-matched districts: return all of them.
    matched: set[str] = set()
    for tok in tokens:
        for kw, districts in _PREFERENCE_DESTINATION_MAP.items():
            if (kw in tok) or (tok in kw):
                for dn in districts:
                    if dn != origin_name and dn in DISTRICT_BY_NAME:
                        matched.add(dn)

    try:
        budget_val = float(budget or 0)
    except (TypeError, ValueError):
        budget_val = 0.0
    has_filters = (str(transport_mode or 'Auto') != 'Auto') or (str(budget_tier or 'Auto') != 'Auto') or (budget_val > 0)
    cap = limit if (limit and limit > 0) else (6 if has_filters else 0)

    if matched:
        names = sorted(matched, key=lambda n: (district_distance_km(origin_name, n) is None,
                                              district_distance_km(origin_name, n) if district_distance_km(origin_name, n) is not None else 10**9,
                                              n))
        result = []
        for name in names:
            d = DISTRICT_BY_NAME[name]
            item = dict(d)
            item.update(_travel_meta(district_distance_km(origin_name, name)))
            result.append(item)
            if cap and len(result) >= cap:
                break
        # Budget-aware filtering: low budget -> only low-cost (nearby) destinations.
        if budget_val > 0:
            if budget_val < 15000:
                filtered = [x for x in result if x.get('costLevel') == 'Low']
            elif budget_val < 30000:
                filtered = [x for x in result if x.get('costLevel') in ('Low', 'Medium')]
            else:
                filtered = result
            if filtered:
                result = filtered
        return result

    # No preference match: score all districts and return top ones by distance.
    scored: list[tuple[int, str]] = []
    for d in DISTRICTS:
        if d["name"] == origin_name:
            continue
        score = 0
        text = (d["name"] + " " + (d.get("summary") or "") + " " + " ".join(d.get("places", []))).lower()
        for tok in tokens:
            if tok and tok in text:
                score += 5
        try:
            b = float(budget or 0)
        except (TypeError, ValueError):
            b = 0
        if b and b < 15000:
            score += min(5, len(d.get("places", [])) // 4)
        scored.append((score, d["name"]))
    scored.sort(key=lambda x: (-x[0], (district_distance_km(origin_name, x[1]) is None,
                                     district_distance_km(origin_name, x[1]) if district_distance_km(origin_name, x[1]) is not None else 10**9),
                            x[1]))
    if not scored:
        scored = [(0, c) for c in ["Cox's Bazar", "Sylhet", "Bandarban", "Rajshahi", "Khulna"] if c != origin_name and c in DISTRICT_BY_NAME]

    result = []
    seen = set()
    default_cap = cap if cap else 8
    for _, name in scored:
        if name in seen:
            continue
        seen.add(name)
        d = DISTRICT_BY_NAME[name]
        item = dict(d)
        item.update(_travel_meta(district_distance_km(origin_name, name)))
        result.append(item)
        if len(result) >= default_cap:
            break
    if not result:
        for cand in ["Cox's Bazar", "Sylhet", "Bandarban", "Rajshahi", "Khulna"]:
            if cand != origin_name and cand in DISTRICT_BY_NAME:
                d = DISTRICT_BY_NAME[cand]
                item = dict(d)
                item.update(_travel_meta(district_distance_km(origin_name, cand)))
                result.append(item)
                if len(result) >= default_cap:
                    break
    if budget_val > 0:
        if budget_val < 15000:
            filtered = [x for x in result if x.get('costLevel') == 'Low']
        elif budget_val < 30000:
            filtered = [x for x in result if x.get('costLevel') in ('Low', 'Medium')]
        else:
            filtered = result
        if filtered:
            result = filtered
    return result


def build_bd_summary_text() -> str:
    """Short list of all districts by division (cheap for prompts)."""
    lines: list[str] = []
    for division in DIVISIONS:
        names = [d["name"] for d in DISTRICTS if d["division"] == division]
        lines.append(f"- {division}: {', '.join(names)}")
    return "\n".join(lines)
