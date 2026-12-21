"""Build complete, comparable tour packages for ExploreBD.

For one destination the planner returns four packages: Cheap, Standard,
Premium and Luxury. Each package has its own transport class, hotel tier,
day-by-day plan and cost breakdown, so the user can pick one and save it
as an editable tour in My Tours.
"""

from __future__ import annotations

import hashlib
import urllib.parse
from typing import Any

from ..data.bangladesh import district_distance_km
from ..data.routes_data import build_route_options

GENERIC_HOTEL_IMAGE = "https://picsum.photos/seed/simplehotelroom/400/260"


def _maps(query: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(query)


def _image(query: str) -> str:
    return "https://www.google.com/search?tbm=isch&q=" + urllib.parse.quote(query + " hotel")


def _fmt_hours(minutes: float) -> str:
    if minutes < 60:
        return f"{int(round(minutes))} min"
    h = minutes / 60
    if h < 24:
        hh = int(h)
        mm = int(round((h - hh) * 60))
        return f"{hh} h {mm} min" if mm else f"{hh} h"
    return f"about {int(round(h))} hours"


# Transport class -> (mode, fare factor vs. base per-person bus fare, min fare, label, comfort note)
_CLASS_CONFIG: dict[str, dict[str, Any]] = {
    "Non-AC Bus": {
        "mode": "Bus",
        "factor": 1.5,
        "min": 150,
        "label": "Non-AC Bus",
        "note": "Non-AC bus with a regular seat. Cheapest way to travel this route.",
        "speed": 1.0,
    },
    "AC Bus": {
        "mode": "Bus",
        "factor": 2.9,
        "min": 320,
        "label": "AC Bus",
        "note": "AC bus with a reserved seat. Cooler and more comfortable than Non-AC.",
        "speed": 1.04,
    },
    "Train Shovan Chair": {
        "mode": "Train",
        "factor": 1.5,
        "min": 150,
        "label": "Train Shovan Chair",
        "note": "Train Shovan Chair class. Cheap and comfortable for medium distances.",
        "speed": 1.0,
    },
    "Train Snigdha": {
        "mode": "Train",
        "factor": 2.0,
        "min": 220,
        "label": "Train Snigdha (AC)",
        "note": "Train Snigdha class with AC and a reclining seat.",
        "speed": 1.08,
    },
    "Train AC Seat": {
        "mode": "Train",
        "factor": 2.7,
        "min": 320,
        "label": "Train AC Seat",
        "note": "Train AC Seat class, the most comfortable train seat.",
        "speed": 1.1,
    },
    "Flight Economy": {
        "mode": "Flight",
        "factor": 12.0,
        "min": 3000,
        "label": "Flight (Economy)",
        "note": "Domestic economy flight. Fastest way to reach the destination.",
        "speed": 1.0,
    },
}

_HOTEL_TEMPLATES: list[tuple[str, float, float, str]] = [
    ("Budget Guesthouse", 0.9, 3.5, "Budget"),
    ("Homestay", 0.8, 3.7, "Budget"),
    ("Comfort Inn", 1.0, 3.9, "Standard"),
    ("City Hotel", 1.15, 4.0, "Standard"),
    ("Grand Hotel", 1.3, 4.3, "Premium"),
    ("Boutique Stay", 1.45, 4.4, "Premium"),
    ("Premium Eco Lodge", 1.55, 4.5, "Premium"),
    ("Luxury Resort", 1.85, 4.7, "Luxury"),
]

_PACKAGE_DEFS: list[dict[str, Any]] = [
    {
        "id": "cheap",
        "name": "Cheap Package",
        "tier": "Cheap",
        "badge": "Lowest cost",
        "description": "Non-AC bus, budget guesthouse or homestay, local food and free sights.",
        "transportClasses": ["Non-AC Bus"],
        "hotelBase": 500,
        "hotelTier": "Budget",
        "hotelPickTiers": ["Budget"],
        "food": 300,
        "local": 150,
        "act": 150,
        "highlights": [
            "Non-AC bus travel",
            "Budget guesthouse or homestay",
            "Local food and free sights",
            "Best for students and small budgets",
        ],
    },
    {
        "id": "standard",
        "name": "Standard Package",
        "tier": "Standard",
        "badge": "Best value",
        "description": "AC bus, a comfortable standard hotel, local restaurants and the main sights.",
        "transportClasses": ["AC Bus", "Train Shovan Chair"],
        "hotelBase": 900,
        "hotelTier": "Standard",
        "hotelPickTiers": ["Standard"],
        "food": 450,
        "local": 220,
        "act": 280,
        "highlights": [
            "AC bus with reserved seat",
            "Comfortable standard hotel",
            "Local restaurants and main sights",
            "Balanced cost for couples and families",
        ],
    },
    {
        "id": "premium",
        "name": "Premium Package",
        "tier": "Premium",
        "badge": "More comfort",
        "description": "Train Snigdha/AC Seat (or AC bus), premium hotel, good food and more activities.",
        "transportClasses": ["Train Snigdha", "Train AC Seat", "AC Bus"],
        "hotelBase": 1600,
        "hotelTier": "Premium",
        "hotelPickTiers": ["Premium"],
        "food": 700,
        "local": 400,
        "act": 500,
        "highlights": [
            "Train Snigdha/AC Seat when rail is available, else AC bus",
            "Premium hotel room",
            "Good restaurants and more activities",
            "Less travel tiredness",
        ],
    },
    {
        "id": "luxury",
        "name": "Luxury Package",
        "tier": "Luxury",
        "badge": "Top comfort",
        "description": "Flight when available (or AC train), top hotel, best food and full activities.",
        "transportClasses": ["Flight Economy", "Train AC Seat", "AC Bus"],
        "hotelBase": 3500,
        "hotelTier": "Luxury",
        "hotelPickTiers": ["Luxury", "Premium"],
        "food": 1000,
        "local": 600,
        "act": 800,
        "highlights": [
            "Flight when an airport exists on the route",
            "Top hotel or resort",
            "Best food and full activity list",
            "Fastest and most comfortable trip",
        ],
    },
]


def _make_class_transport(
    base_routes: list[dict[str, Any]],
    preferred_classes: list[str],
    *,
    distance_km: float,
    people: int,
    start_label: str,
    transport_mode: str = "Auto",
) -> dict[str, Any]:
    route_by_mode = {r["mode"]: r for r in base_routes}
    classes = [c for c in preferred_classes if c in _CLASS_CONFIG]
    chosen_mode = (transport_mode or "Auto").strip().title()
    if chosen_mode in ("Bus", "Train", "Flight"):
        default_cls = {"Bus": "Non-AC Bus", "Train": "Train Shovan Chair", "Flight": "Flight Economy"}[chosen_mode]
        mode_classes = [c for c in classes if _CLASS_CONFIG[c]["mode"] == chosen_mode]
        classes = mode_classes or [default_cls]
    if not classes:
        classes = ["Non-AC Bus"]
    chosen_class = classes[0]
    chosen_route = None
    for cls in classes:
        cfg = _CLASS_CONFIG[cls]
        r = route_by_mode.get(cfg["mode"])
        if r and r.get("available"):
            chosen_class = cls
            chosen_route = r
            break
    if chosen_route is None:
        # Always fall back to Non-AC bus, which is available on every route.
        chosen_class = "Non-AC Bus"
        chosen_route = route_by_mode.get("Bus") or base_routes[0]

    cfg = _CLASS_CONFIG[chosen_class]
    per_person = max(int(cfg["min"]), int(distance_km * cfg["factor"]))
    base_steps = list(chosen_route.get("steps") or [])
    steps: list[dict[str, Any]] = []
    for idx, st in enumerate(base_steps):
        st = dict(st)
        if idx == 1:
            old_detail = st.get("detail") or ""
            # Replace the class sentence with the selected class details.
            st["detail"] = (
                f"{cfg['note']} Board at {chosen_route.get('title', '').split(': ', 1)[-1].split(' → ')[0]} "
                f"and travel to {chosen_route.get('title', '').split(' → ')[-1]}. "
                f"About ৳{per_person} per person. Journey time is about {_fmt_hours((chosen_route.get('durationHours') or 3) * 60)}."
            )
            st["cost"] = per_person * people
            st["duration"] = _fmt_hours((chosen_route.get("durationHours") or 3) * 60)
            st.pop("_old", None)
        steps.append(st)

    duration_hours = round((chosen_route.get("durationHours") or 3.0) / cfg["speed"], 1)
    local_costs = 0
    for i, st in enumerate(steps):
        if i != 1:
            local_costs += int(st.get("cost") or 0)
    one_way_total = per_person * people + local_costs
    return {
        "mode": cfg["mode"],
        "transportClass": cfg["label"],
        "title": f"{cfg['label']}: {chosen_route.get('title', '').split(': ', 1)[-1]}",
        "available": True,
        "summary": f"{cfg['label']} — about {_fmt_hours(duration_hours * 60)} one way, ৳{per_person} per person for the main leg.",
        "perPersonOneWay": per_person,
        "oneWayCost": one_way_total,
        "totalCost": one_way_total * 2,
        "durationHours": duration_hours,
        "durationText": _fmt_hours(duration_hours * 60),
        "steps": steps,
        "returnPlan": chosen_route.get("returnPlan", ""),
        "bookingLink": chosen_route.get("bookingLink", ""),
        "tips": chosen_route.get("tips", []),
    }


def _build_days(
    *,
    dest_name: str,
    start_label: str,
    places: list[str],
    num_days: int,
    nights: int,
    transport: dict[str, Any],
    package_name: str,
) -> list[str]:
    steps = transport.get("steps") or []
    step1 = steps[0] if len(steps) > 0 else None
    step2 = steps[1] if len(steps) > 1 else None
    step3 = steps[2] if len(steps) > 2 else None
    return_plan = transport.get("returnPlan") or f"Return to {start_label}."

    def _leg(prefix: str, step: dict[str, Any] | None, fallback: str) -> str:
        if not step:
            return f"• {prefix} - {fallback}"
        return f"• {prefix} - {step['title']}. {step['detail']}"

    if not places:
        places = [dest_name]

    days: list[str] = []
    if num_days == 1 and nights == 0:
        days.append(
            f"Day 1: Day trip from {start_label} to {dest_name} ({package_name})\n"
            f"{_leg('06:30 AM', step1, f'Start from {start_label}')}\n"
            f"{_leg('08:00 AM', step2, f'Travel to {dest_name}')}\n"
            f"• 01:00 PM - Lunch at a local restaurant in {dest_name}\n"
            f"• 02:00 PM - Visit {places[0]}\n"
            f"• 04:00 PM - Visit {places[1 % len(places)]} and take photos\n"
            f"• 05:30 PM - {return_plan}\n"
            f"• 09:00 PM - Reach {start_label} and rest"
        )
        return days

    for i in range(num_days):
        if i == 0:
            check_in = (
                f"• 02:00 PM - {step3['title']}. {step3['detail']}"
                if step3
                else f"• 02:00 PM - Check in to your hotel in {dest_name}"
            )
            days.append(
                f"Day 1: Travel from {start_label} to {dest_name} ({package_name})\n"
                f"• 06:30 AM - Breakfast with local Bangladeshi food\n"
                f"{_leg('07:30 AM', step1, f'Start from {start_label}')}\n"
                f"{_leg('09:00 AM', step2, f'Travel to {dest_name}')}\n"
                f"{check_in}\n"
                f"• 04:30 PM - Visit {places[0]}\n"
                f"• 06:00 PM - Sunset and photography\n"
                f"• 08:00 PM - Dinner at a local restaurant and rest"
            )
        elif i == num_days - 1:
            last_place = places[num_days % len(places)]
            days.append(
                f"Day {i + 1}: Last day in {dest_name} and return to {start_label}\n"
                f"• 08:00 AM - Breakfast and hotel check-out\n"
                f"• 09:30 AM - Visit {last_place}\n"
                f"• 12:00 PM - Lunch at a local restaurant\n"
                f"• 01:30 PM - {return_plan}\n"
                f"• 08:00 PM - Reach {start_label} and rest"
            )
        else:
            p1 = places[(i * 2) % len(places)]
            p2 = places[(i * 2 + 1) % len(places)]
            days.append(
                f"Day {i + 1}: Explore {dest_name}\n"
                f"• 08:00 AM - Breakfast with local Bangladeshi food\n"
                f"• 09:30 AM - Visit {p1}\n"
                f"• 12:30 PM - Lunch at a local restaurant\n"
                f"• 02:00 PM - Explore {p2}\n"
                f"• 05:00 PM - Sunset and photography\n"
                f"• 07:30 PM - Dinner and rest"
            )
    return days


def build_tour_packages(
    *,
    origin_district: dict[str, Any] | None,
    destination_district: dict[str, Any] | None,
    start_area: str,
    num_days: int,
    number_of_people: int,
    budget: float = 0,
    transport_mode: str = "Auto",
) -> list[dict[str, Any]]:
    """Return Cheap, Standard, Premium and Luxury packages for one trip."""
    people = max(1, int(number_of_people or 1))
    nights = max(0, num_days - 1)
    rooms = max(1, -(-people // 2))
    origin_name = (origin_district or {}).get("name") or "Origin"
    dest_name = (destination_district or {}).get("name") or "Destination"
    start_label = (start_area or "").strip() or origin_name
    places = list((destination_district or {}).get("places") or [])
    distance = district_distance_km(origin_name, dest_name) or 200.0

    base_routes = build_route_options(
        origin_district=origin_district,
        destination_district=destination_district,
        start_area=start_area,
        number_of_people=people,
    )

    packages: list[dict[str, Any]] = []
    for pdef in _PACKAGE_DEFS:
        transport = _make_class_transport(
            base_routes,
            pdef["transportClasses"],
            distance_km=distance,
            people=people,
            start_label=start_label,
            transport_mode=transport_mode,
        )

        hotels: list[dict[str, Any]] = []
        for hname, mult, rating, tier in _HOTEL_TEMPLATES:
            full = f"{dest_name} {hname}"
            hotels.append(
                {
                    "name": full,
                    "price": int(pdef["hotelBase"] * mult),
                    "rating": rating,
                    "location": f"{dest_name}, Bangladesh",
                    "tier": tier,
                    "mapsLink": _maps(full + ", Bangladesh"),
                    "bookingLink": _maps(full + ", Bangladesh"),
                    "photoLink": _image(full),
                    "imageUrl": GENERIC_HOTEL_IMAGE,
                }
            )
        selected_hotel = hotels[0]
        for h in hotels:
            if h["tier"] in pdef["hotelPickTiers"]:
                selected_hotel = h
                break

        accommodation = 0 if nights == 0 else selected_hotel["price"] * nights * rooms
        food = int(pdef["food"]) * num_days * people
        local = int(pdef["local"]) * num_days * people
        activities = int(pdef["act"]) * num_days * people
        travel = int(transport["totalCost"])
        subtotal = accommodation + food + local + activities + travel
        misc = max(200, int(round(subtotal * 0.10)))
        total = subtotal + misc
        per_person = int(round(total / people))
        # Realistic approximate ranges: ~50-60 BDT on smaller items, balanced ~300-400 BDT overall.
        cost_range = {
            "accommodation": [max(0, accommodation - 60), accommodation + 60],
            "food": [max(0, food - 60), food + 60],
            "localTransport": [max(0, local - 60), local + 60],
            "activities": [max(0, activities - 60), activities + 60],
            "travel": [max(0, travel - 60), travel + 60],
            "miscellaneous": [max(0, misc - 30), misc + 30],
            "total": [max(0, total - 200), total + 200],
        }

        cost_predictor = (
            f"Accommodation: ৳{accommodation}"
            + (" (Day trip - no hotel needed)\n" if nights == 0 else f" ({nights} night{'s' if nights > 1 else ''})\n")
            + f"Food: ৳{food}\n"
            f"Local Transport: ৳{local}\n"
            f"Sightseeing & Activities: ৳{activities}\n"
            f"Round Trip Travel ({transport['transportClass']}): ৳{travel}\n"
            f"Miscellaneous Costs: ৳{misc}\n\n"
            f"Total Estimated Budget: ৳{total}"
        )

        # Stops for the map and for saving as an editable tour.
        stops: list[dict[str, Any]] = [
            {"name": start_label, "type": "start"},
        ]
        steps = transport.get("steps") or []
        if steps and steps[0].get("title", "").count("→") == 1:
            origin_terminal = steps[0]["title"].split("→", 1)[1].strip()
            stops.append({"name": origin_terminal, "type": "origin_terminal"})
        stops.append({"name": f"{dest_name}, Bangladesh", "type": "destination"})
        if nights > 0:
            stops.append({"name": selected_hotel["name"], "type": "hotel"})
        for p in places[:4]:
            stops.append({"name": f"{p}, {dest_name}", "type": "spot"})
        if steps and len(steps) >= 2 and steps[1].get("title", "").count("→") == 1:
            dest_terminal = steps[1]["title"].split("→", 1)[1].strip()
            stops.append({"name": dest_terminal, "type": "dest_terminal"})
        stops.append({"name": start_label, "type": "start"})

        deduped: list[dict[str, Any]] = []
        seen: set[str] = set()
        for s in stops:
            key = s["name"].lower()
            if key in seen and s["type"] != "start":
                continue
            seen.add(key)
            deduped.append({**s, "mapsLink": _maps(s["name"])})

        days = _build_days(
            dest_name=dest_name,
            start_label=start_label,
            places=places,
            num_days=num_days,
            nights=nights,
            transport=transport,
            package_name=pdef["name"],
        )

        highlights = list(pdef["highlights"])
        if pdef["id"] == "cheap":
            highlights[0] = f"{transport['transportClass']} travel"
        elif pdef["id"] == "premium":
            highlights[0] = f"{transport['transportClass']} travel"
        elif pdef["id"] == "luxury":
            highlights[0] = (
                "Flight (Economy) when an airport exists on this route"
                if transport["mode"] == "Flight"
                else f"{transport['transportClass']} travel"
            )

        packages.append(
            {
                "id": pdef["id"],
                "name": pdef["name"],
                "tier": pdef["tier"],
                "badge": pdef["badge"],
                "description": pdef["description"],
                "tripType": "Day trip" if nights == 0 else f"{nights} night{'s' if nights > 1 else ''}",
                "nights": nights,
                "numDays": num_days,
                "numPeople": people,
                "transport": transport,
                "transportMode": transport["mode"],
                "transportClass": transport["transportClass"],
                "hotelTier": pdef["hotelTier"],
                "hotels": hotels,
                "selectedHotel": selected_hotel,
                "itinerary": {"days": days},
                "costBreakdown": {
                    "accommodation": accommodation,
                    "food": food,
                    "localTransport": local,
                    "activities": activities,
                    "travel": travel,
                    "miscellaneous": misc,
                    "total": total,
                    "perPerson": per_person,
                    "rooms": rooms,
                    "nights": nights,
                },
                "costPredictor": cost_predictor,
                "costRange": cost_range,
                "highlights": highlights,
                "stops": deduped,
                "recommended": False,
            }
        )

    # Mark one recommended package: the highest tier that fits the budget.
    try:
        budget_val = float(budget or 0)
    except (TypeError, ValueError):
        budget_val = 0
    recommended_id = "standard"
    if budget_val > 0:
        for pkg in packages:
            if pkg["costBreakdown"]["total"] <= budget_val:
                recommended_id = pkg["id"]
        if all(p["costBreakdown"]["total"] > budget_val for p in packages):
            recommended_id = "cheap"
    for pkg in packages:
        pkg["recommended"] = pkg["id"] == recommended_id

    return packages
