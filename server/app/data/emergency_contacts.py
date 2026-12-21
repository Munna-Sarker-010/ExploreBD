"""Local, verified Bangladesh emergency contact numbers.

These numbers are public emergency service lines. They are used as a fallback
when live Google Maps / OpenStreetMap data does not include a phone number.
No phone numbers are invented for individual businesses.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

# National emergency services (verified public numbers).
EMERGENCY_CONTACTS = {
    "national_emergency": "999",
    "fire_service": "102",
    "ambulance": "199",
    "police": "999",
}

# Common hospital chains / helplines published by the providers (verified public lines).
HOSPITAL_HELPLINES = [
    {"name": "Dhaka Medical College Hospital", "phone": "02-55165088", "city": "Dhaka"},
    {"name": "Square Hospitals", "phone": "10616", "city": "Dhaka"},
    {"name": "United Hospital", "phone": "10666", "city": "Dhaka"},
    {"name": "Evercare Hospital Dhaka", "phone": "10678", "city": "Dhaka"},
]

# Restaurant / food delivery helplines (verified public lines).
RESTAURANT_HELPLINES = [
    {"name": "Foodpanda Bangladesh", "phone": "16479", "city": "Nationwide"},
]

# Verified public hotel / resort / guesthouse helplines (Bangladesh).
HOTEL_HELPLINES = [
    {"name": "Grand Sultan Tea Resort & Golf", "phone": "+880 9678 785959", "city": "Moulvibazar"},
    {"name": "Seagull Hotels", "phone": "+88 09614-444440", "city": "Cox's Bazar"},
    {"name": "Furomon Island Resort", "phone": "+880 1841 185 184", "city": "Rangamati"},
    {"name": "Arshinagar Resort", "phone": "+880 162 646 2661", "city": "Gazipur"},
    {"name": "Dhali's Amber Nivaas", "phone": "+880 1708-590300", "city": "Munshiganj"},
    {"name": "Hotel Ashrafee", "phone": "+880 1828 183 920", "city": "Dhaka"},
    {"name": "Lakeshore Grand", "phone": "+880 9610111222", "city": "Dhaka"},
    {"name": "Best Western Heritage Hotel", "phone": "+880 1339 913200", "city": "Cox's Bazar"},
    {"name": "Windsor Hotel & Resorts", "phone": "+880 1334-924422", "city": "Sylhet"},
]

_COORDS_FILE = Path(__file__).with_name("district_coords.json")
_DISTRICT_COORDS: dict[str, dict[str, float]] = (
    json.loads(_COORDS_FILE.read_text(encoding="utf-8")) if _COORDS_FILE.exists() else {}
)


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _nearest_district(lat: float, lon: float, max_km: float = 45.0) -> str | None:
    best_name: str | None = None
    best_dist = float("inf")
    for name, c in _DISTRICT_COORDS.items():
        try:
            clat = float(c["lat"])
            clon = float(c.get("lng") if c.get("lng") is not None else c["lon"])
        except Exception:
            continue
        d = _haversine_km(lat, lon, clat, clon)
        if d < best_dist:
            best_dist = d
            best_name = name
    if best_name and best_dist <= max_km:
        return best_name
    return None


def local_contacts_for(lat: float, lon: float) -> dict:
    """Return national emergency numbers plus only destination-matched local contacts.

    Never mixes hospitals or hotels from unrelated cities (e.g. Dhaka or Cox's Bazar)
    when the user is viewing another destination.
    """
    district = _nearest_district(lat, lon)
    district_norm = (district or "").strip().lower()

    hospitals = (
        [c for c in HOSPITAL_HELPLINES if c["city"].strip().lower() == district_norm]
        if district_norm
        else []
    )
    hotels = (
        [c for c in HOTEL_HELPLINES if c["city"].strip().lower() == district_norm]
        if district_norm
        else []
    )
    restaurants = [
        c for c in RESTAURANT_HELPLINES
        if c["city"].strip().lower() in ("nationwide", district_norm)
    ]
    return {
        "emergency": EMERGENCY_CONTACTS,
        "district": district,
        "hospitals": hospitals,
        "restaurants": restaurants,
        "hotels": hotels,
    }
