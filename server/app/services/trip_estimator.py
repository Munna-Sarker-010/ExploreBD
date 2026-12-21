"""Solo-traveler trip estimator for ExploreBD.

Used by the matching-places list and the trip planner:
- distance and travel time from an origin point to every matching place
- recommended trip length, day-trip detection and duration advice
- per-tier budget estimates (Cheap, Standard, Premium, Luxury)
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from functools import lru_cache
from typing import Any

from ..data.popularity import TOP_BY_CATEGORY, top_index
from ..data.bangladesh import (
    DISTRICTS,
    DIVISIONS,
    DISTRICT_BY_NAME,
    PLACES,
    _UPAZILA_COORDS,
    _haversine_km,
    _norm,
    district_coords,
    district_distance_km,
    resolve_origin,
)

TIER_ORDER = ["Cheap", "Standard", "Premium", "Luxury"]
TIER_IDS = {"Cheap": "cheap", "Standard": "standard", "Premium": "premium", "Luxury": "luxury"}
DAY_TRIP_MAX_KM = 110.0
ROAD_FACTOR = 1.2
AVG_SPEED_KMH = 40.0

_TIER_CONFIG: dict[str, dict[str, Any]] = {
    "Cheap": {
        "fare": 1.5, "minFare": 150, "hotel": 500, "food": 300, "local": 150, "act": 150,
        "busClass": "Non-AC Bus", "trainClass": "Train Shovan Chair",
    },
    "Standard": {
        "fare": 2.9, "minFare": 320, "hotel": 900, "food": 450, "local": 220, "act": 280,
        "busClass": "AC Bus", "trainClass": "Train Shovan Chair",
    },
    "Premium": {
        "fare": 3.4, "minFare": 400, "hotel": 1600, "food": 700, "local": 400, "act": 500,
        "busClass": "AC Bus", "trainClass": "Train Snigdha",
    },
    "Luxury": {
        "fare": 4.2, "minFare": 450, "hotel": 3500, "food": 1000, "local": 600, "act": 800,
        "busClass": "AC Bus", "trainClass": "Train AC Seat",
    },
}
_FLIGHT_FARE_PER_KM = 12.0
_FLIGHT_MIN_ONE_WAY = 3000


def normalize_tiers(value: Any) -> list[str]:
    """Return valid tiers in a stable order from a list or comma string."""
    if isinstance(value, str):
        raw = [v.strip() for v in value.split(",")]
    elif isinstance(value, (list, tuple, set)):
        raw = [str(v).strip() for v in value]
    else:
        raw = []
    wanted = {v.lower() for v in raw if v}
    return [t for t in TIER_ORDER if t.lower() in wanted]


def add_days_iso(start: str, offset: int) -> str:
    try:
        return (date.fromisoformat((start or "")[:10]) + timedelta(days=int(offset))).isoformat()
    except Exception:
        return ""


def _has_airport(district_name: str | None) -> bool:
    if not district_name:
        return False
    d = DISTRICT_BY_NAME.get(district_name)
    return bool(d and d.get("airports"))


def _prefs_list(preferences: Any) -> list[str]:
    if isinstance(preferences, str):
        raw = [p.strip().lower() for p in preferences.replace(";", ",").split(",")]
    elif isinstance(preferences, (list, tuple, set)):
        raw = [str(p).strip().lower() for p in preferences]
    else:
        raw = []
    return [p for p in raw if p and p != "all"]


def _matches(tags: list[str] | None, prefs: list[str]) -> bool:
    if not prefs:
        return True
    return any(t in prefs for t in (tags or []))


@lru_cache(maxsize=32)
def _district_sights(prefs_key: tuple[str, ...]) -> dict[str, int]:
    prefs = list(prefs_key)
    counts: dict[str, int] = {}
    for p in PLACES:
        if _matches(p.get("tags"), prefs):
            name = p.get("district") or ""
            counts[name] = counts.get(name, 0) + 1
    return counts


def district_sight_count(district_name: str | None, preferences: Any = "") -> int:
    if not district_name:
        return 0
    prefs = tuple(_prefs_list(preferences))
    return _district_sights(prefs).get(district_name, 0)


def recommend_days(distance_km: float | None, day_trip: bool, sights_count: int) -> int:
    """Ideal number of days for a solo trip."""
    if day_trip:
        return 1
    if distance_km is None:
        return 2
    travel_days = 1 if distance_km <= 250 else 2
    sight_days = max(1, min(3, math.ceil(min(max(sights_count, 1), 32) / 8)))
    return max(2, min(7, travel_days + sight_days))


def recommended_days_for(origin_name: str | None, dest_name: str | None, preferences: Any = "") -> tuple[int, bool]:
    """Return (recommended days, is day trip) for a district-to-district trip."""
    dist = district_distance_km(origin_name, dest_name) if origin_name and dest_name else None
    if dist is None:
        return 2, False
    day_trip = dist <= DAY_TRIP_MAX_KM
    sights = district_sight_count(dest_name, preferences)
    return recommend_days(dist, day_trip, sights), day_trip


def _days_text(n: int) -> str:
    return f"1 day" if int(n) == 1 else f"{int(n)} days"


def _nights_text(n: int) -> str:
    return f"1 night" if int(n) == 1 else f"{int(n)} nights"


def duration_advice(
    selected_days: int | None,
    recommended_days: int,
    day_trip: bool,
    distance_km: float | None,
) -> str:
    """Short, objective note when the trip length differs from the recommendation."""
    km_text = f"{round(distance_km)} km" if distance_km is not None else "this route"
    if selected_days is None:
        if day_trip:
            return (
                f"Recommended: 1 day. This route is about {km_text} away, so a day trip is enough. "
                "You return the same day and pay no hotel cost."
            )
        return (
            f"Recommended: {_days_text(recommended_days)} based on distance ({km_text}), "
            "the sights in this area and a relaxed pace."
        )
    if selected_days == recommended_days:
        if recommended_days == 1:
            return (
                f"Your 1-day plan is a good fit. This route is about {km_text} away, so it is a day trip "
                "with no hotel cost."
            )
        return f"Your {selected_days}-day plan matches our recommendation for this trip."
    if recommended_days == 1 and selected_days > 1:
        return (
            f"This is a quick trip (about {km_text}). A 1-day trip is enough. "
            f"With {_days_text(selected_days)} you add {_nights_text(selected_days - 1)} of hotel cost."
        )
    if selected_days < recommended_days:
        return (
            f"You selected {_days_text(selected_days)}, but this trip has a lot to cover for its distance ({km_text}). "
            f"{_days_text(recommended_days)} gives a more relaxed plan."
        )
    return (
        f"You selected {_days_text(selected_days)}. {_days_text(recommended_days)} is enough for the main sights "
        "on this route without rushing."
    )


def tier_budget(
    distance_km: float,
    days: int,
    tier: str,
    transport_mode: str = "Auto",
    origin_district: str | None = None,
    dest_district: str | None = None,
) -> dict[str, Any]:
    """Deterministic solo-traveler cost estimate for one tier."""
    tier = tier if tier in _TIER_CONFIG else "Standard"
    cfg = _TIER_CONFIG[tier]
    days = max(1, int(days or 1))
    nights = max(0, days - 1)
    mode = (transport_mode or "Auto").strip().title()
    auto_flight = (
        mode == "Auto"
        and tier == "Luxury"
        and distance_km >= 200
        and _has_airport(origin_district)
        and _has_airport(dest_district)
    )
    if mode == "Flight" or auto_flight:
        one_way = max(_FLIGHT_MIN_ONE_WAY, int(round(distance_km * _FLIGHT_FARE_PER_KM)))
        transport_class = "Flight Economy"
    elif mode == "Train":
        one_way = max(int(cfg["minFare"]), int(round(distance_km * cfg["fare"])))
        transport_class = cfg["trainClass"]
    else:
        one_way = max(int(cfg["minFare"]), int(round(distance_km * cfg["fare"])))
        transport_class = cfg["busClass"]

    travel = one_way * 2
    accommodation = 0 if nights == 0 else int(cfg["hotel"]) * nights
    food = int(cfg["food"]) * days
    local = int(cfg["local"]) * days
    activities = int(cfg["act"]) * days
    subtotal = travel + accommodation + food + local + activities
    miscellaneous = max(200, int(round(subtotal * 0.10)))
    total = subtotal + miscellaneous
    return {
        "tier": tier,
        "transportClass": transport_class,
        "travel": travel,
        "accommodation": accommodation,
        "food": food,
        "localTransport": local,
        "activities": activities,
        "miscellaneous": miscellaneous,
        "total": total,
        "nights": nights,
    }


def _place_point(place: dict[str, Any]) -> tuple[float, float] | None:
    lat, lng = place.get("latitude"), place.get("longitude")
    if lat is not None and lng is not None:
        try:
            return float(lat), float(lng)
        except (TypeError, ValueError):
            pass
    dc = district_coords(place.get("district") or "")
    if dc:
        return float(dc["lat"]), float(dc["lon"])
    return None


def _place_distance(origin: dict[str, Any], place: dict[str, Any]) -> float | None:
    point = _place_point(place)
    lat, lng = origin.get("lat"), origin.get("lng")
    if point is None or lat is None or lng is None:
        return None
    km = _haversine_km(float(lat), float(lng), point[0], point[1]) * ROAD_FACTOR
    return round(km, 1)


def match_places(
    origin: dict[str, Any],
    preferences: Any,
    budget_tiers: Any = (),
    transport_mode: str = "Auto",
) -> dict[str, Any]:
    """Return every place that matches the selected categories, nearest first.

    Each place carries distance, travel time, day-trip flag, recommended days
    and budget totals for the selected tiers (all four tiers when none is selected).
    """
    prefs = _prefs_list(preferences)
    selected_tiers = normalize_tiers(budget_tiers) or list(TIER_ORDER)
    sights_by_district = _district_sights(tuple(prefs))
    origin_district = origin.get("district")
    results: list[dict[str, Any]] = []

    if prefs:
        for place in PLACES:
            if not _matches(place.get("tags"), prefs):
                continue
            dist = _place_distance(origin, place)
            if dist is None:
                continue
            district = place.get("district") or ""
            day_trip = dist <= DAY_TRIP_MAX_KM
            recommended = recommend_days(dist, day_trip, sights_by_district.get(district, 0))
            budgets = {
                TIER_IDS[t]: tier_budget(
                    dist,
                    recommended,
                    t,
                    transport_mode=transport_mode,
                    origin_district=origin_district,
                    dest_district=district,
                )["total"]
                for t in selected_tiers
            }
            results.append(
                {
                    "name": place.get("name"),
                    "slug": place.get("slug"),
                    "district": district,
                    "division": place.get("division"),
                    "upazila": place.get("upazila"),
                    "tags": list(place.get("tags") or []),
                    "image": place.get("image"),
                    "imageCredit": place.get("imageCredit"),
                    "popularity": place.get("popularity"),
                    "distanceKm": dist,
                    "travelHours": max(0.1, round(max(dist, 1.0) / AVG_SPEED_KMH, 1)),
                    "dayTrip": day_trip,
                    "recommendedDays": recommended,
                    "budgets": budgets,
                }
            )

    def _top_rank(name):
        ranks = [top_index(name, pref) for pref in prefs]
        ranks = [r for r in ranks if r is not None]
        return min(ranks) if ranks else None

    results.sort(key=lambda p: (
        0 if _top_rank(p.get("name")) is not None else 1,
        _top_rank(p.get("name")) if _top_rank(p.get("name")) is not None else 0,
        -(p.get("popularity") or 0),
        p["distanceKm"],
        (p["name"] or "").lower(),
    ))
    return {
        "origin": {
            "label": origin.get("label"),
            "level": origin.get("level"),
            "district": origin.get("district"),
            "division": origin.get("division"),
        },
        "preferences": prefs,
        "tiers": [TIER_IDS[t] for t in selected_tiers],
        "count": len(results),
        "places": results,
    }


_NEARBY_DISTRICT_COUNT = 5
_NEARBY_UPAZILA_COUNT = 5


def nearby_destinations(
    origin_text: str,
    limit: int = 10,
    budget_tiers: Any = (),
    transport_mode: str = "Auto",
) -> dict[str, Any] | None:
    """Nearby districts and upazilas for an origin, from the 64-district dataset.

    Returns None when the origin cannot be resolved. District points use the
    district centre and upazila points use the mean of dataset places in that
    upazila. The origin district is left out because it is the starting area.
    Each item carries distance, travel time, recommended days and budget
    totals for the selected tiers (all four tiers when none is selected).
    """
    origin = resolve_origin(origin_text)
    if not origin or origin.get("lat") is None or origin.get("lng") is None:
        return None
    lat, lng = float(origin["lat"]), float(origin["lng"])
    origin_district = origin.get("district")
    selected_tiers = normalize_tiers(budget_tiers) or list(TIER_ORDER)
    sights_by_district = _district_sights(())

    def with_budget(item: dict[str, Any]) -> dict[str, Any]:
        dist = float(item["distanceKm"])
        dname = item["district"]
        day_trip = dist <= DAY_TRIP_MAX_KM
        recommended = recommend_days(dist, day_trip, sights_by_district.get(dname, 0))
        item["travelHours"] = max(0.1, round(max(dist, 1.0) / AVG_SPEED_KMH, 1))
        item["dayTrip"] = day_trip
        item["recommendedDays"] = recommended
        item["budgets"] = {
            TIER_IDS[t]: tier_budget(
                dist,
                recommended,
                t,
                transport_mode=transport_mode,
                origin_district=origin_district,
                dest_district=dname,
            )["total"]
            for t in selected_tiers
        }
        return item

    def distance_to(alat: float, alng: float) -> float:
        return round(_haversine_km(lat, lng, alat, alng) * ROAD_FACTOR, 1)

    districts: list[dict[str, Any]] = []
    for d in DISTRICTS:
        if d["name"] == origin_district:
            continue
        dc = district_coords(d["name"])
        if not dc:
            continue
        districts.append({
            "name": d["name"],
            "label": d["name"],
            "type": "district",
            "district": d["name"],
            "upazila": None,
            "division": d.get("division"),
            "slug": d.get("slug"),
            "image": d.get("image"),
            "imageCredit": d.get("imageCredit"),
            "distanceKm": distance_to(float(dc["lat"]), float(dc["lon"])),
        })
    districts.sort(key=lambda x: (x["distanceKm"], x["name"].lower()))
    districts = districts[:_NEARBY_DISTRICT_COUNT]

    upazila_names: dict[tuple[str, str], str] = {}
    for d in DISTRICTS:
        for u in d.get("upazilas", []):
            upazila_names[(d["name"], _norm(u))] = u

    upazila_image: dict[tuple[str, str], dict[str, Any]] = {}
    for p in PLACES:
        key = (p.get("district") or "", p.get("upazila") or "")
        if key[0] and key[1] and p.get("image") and key not in upazila_image:
            upazila_image[key] = p

    upazilas: list[dict[str, Any]] = []
    for (dname, uname_key), (ulat, ulng) in _UPAZILA_COORDS.items():
        if dname == origin_district:
            continue
        d = DISTRICT_BY_NAME.get(dname)
        display = upazila_names.get((dname, uname_key))
        if not d or not display:
            continue
        km = distance_to(ulat, ulng)
        if km < 1:
            continue
        ref = upazila_image.get((dname, display)) or {}
        upazilas.append({
            "name": display,
            "label": f"{display}, {dname}",
            "type": "upazila",
            "district": dname,
            "upazila": display,
            "division": d.get("division"),
            "slug": ref.get("slug"),
            "image": ref.get("image") or d.get("image"),
            "imageCredit": ref.get("imageCredit") or d.get("imageCredit"),
            "distanceKm": km,
        })
    upazilas.sort(key=lambda x: (x["distanceKm"], x["label"].lower()))
    upazilas = upazilas[:_NEARBY_UPAZILA_COUNT]

    items = sorted(
        [*districts, *upazilas],
        key=lambda x: (x["distanceKm"], 0 if x["type"] == "district" else 1, x["label"].lower()),
    )[: max(1, limit)]
    items = [with_budget(item) for item in items]
    return {
        "origin": {
            "label": origin.get("label"),
            "level": origin.get("level"),
            "district": origin_district,
            "division": origin.get("division"),
        },
        "items": items,
    }
