from __future__ import annotations

import hashlib
import json
import math
import re
import uuid
from datetime import datetime, timezone
from typing import Any

import urllib.parse

from ..db.mongo import mongo
from ..core.config import settings
from .gemini_client import generate_json
from .groq_client import generate_text as groq_generate_text
from .openweather_client import get_weather_insights
from .email_service import send_email, get_itinerary_email_html
from .serpapi_client import search_hotels, search_web, search_flights
from .itinerary_prompt import build_generation_prompt
from ..data.bangladesh import detect_district, detect_district_async, suggest_destination_district, suggest_destination_options, district_distance_km
from ..data.routes_data import build_route_options, routes_to_text
from .package_service import build_tour_packages
from .trip_estimator import add_days_iso, duration_advice, normalize_tiers, recommended_days_for
import asyncio


def _cache_key(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _google_maps_link(location: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(location)


def _google_image_link(query: str) -> str:
    return "https://www.google.com/search?tbm=isch&q=" + urllib.parse.quote(query + " hotel")


def _picsum_image(seed: str) -> str:
    # Deterministic varied placeholder image per hotel name (no repeated same photo)
    import hashlib
    h = int(hashlib.md5(seed.encode()).hexdigest(), 16)
    return f"https://picsum.photos/seed/{h}/400/260"

# One generic simple hotel-room photo used for every hotel card, so the UI stays
# consistent and looks like an ordinary budget hotel room (not a luxury shot).
GENERIC_HOTEL_IMAGE = "https://picsum.photos/seed/simplehotelroom/400/260"


def _railway_ticket_link(origin: str, destination: str) -> str:
    return "https://eticket.railway.gov.bd/"


def _bus_ticket_link(origin: str, destination: str) -> str:
    return "https://www.shohoz.com/bus-tickets"


def _station_phone_search(location: str, kind: str) -> str:
    return "https://www.google.com/search?q=" + urllib.parse.quote(f"{location} {kind} phone number")


def _days_from_dates(start_date: str, end_date: str) -> int:
    start = datetime.fromisoformat(start_date).date()
    end = datetime.fromisoformat(end_date).date()
    delta = (end - start).days
    return max(1, delta + 1)


async def _upsert_user(user_id: str, email: str, full_name: str) -> None:
    await mongo.connect()
    email_norm = email.strip().lower()
    await mongo.collection("users").update_one(
        {"email": email_norm},
        {
            "$set": {
                "userId": user_id,
                "fullName": full_name,
                "updatedAt": datetime.now(timezone.utc),
            },
            "$setOnInsert": {"createdAt": datetime.now(timezone.utc)},
        },
        upsert=True,
    )


def _summarize_preferences(preferences: str) -> str:
    if not preferences:
        return "your travel preferences"

    normalized = preferences.lower()
    phrases = []

    # Map user preference keywords to natural-sounding summary phrases.
    # Use general categories (e.g., 'sunrise', 'falls', 'caves') instead of specific place names.
    mapping = {
        'local culture': 'local cultural experiences',
        'culture': 'local cultural experiences',
        'lakeside': 'lakeside relaxation',
        'lake': 'lakeside experiences',
        'boating': 'boating and water activities',
        'view': 'scenic viewpoints',
        'sunrise': 'sunrise viewpoints',
        'caves': 'historic caves',
        'waterfall': 'waterfall excursions',
        'falls': 'waterfall excursions',
        'history': 'local history and heritage',
        'food': 'local cuisine and dining experiences',
        'adventure': 'adventure activities',
        'premium': 'premium travel comfort',
        'luxury': 'luxury experiences',
        'beach': 'beach relaxation and activities',
        'mountain': 'mountain scenery and trekking',
        'nature': 'nature and outdoor experiences',
        'wellness': 'spa and wellness retreats',
    }

    for keyword, phrase in mapping.items():
        if keyword in normalized and phrase not in phrases:
            phrases.append(phrase)

    if not phrases:
        return "your personalized travel interests"

    return ", ".join(phrases)


def _extract_json_from_text(text: str) -> dict[str, Any]:
    stripped = (text or "").strip()
    stripped = re.sub(r"^```(?:json)?\s*", "", stripped, flags=re.IGNORECASE)
    stripped = re.sub(r"\s*```$", "", stripped)
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start != -1 and end != -1 and end > start:
        stripped = stripped[start : end + 1]
    return json.loads(stripped)


async def _generate_plan_json(prompt: str) -> dict[str, Any]:
    last_err: Exception | None = None
    if settings.GEMINI_API_KEY:
        try:
            return await generate_json(prompt)
        except Exception as e:
            last_err = e
            print(f"[PLAN] Gemini generation failed: {type(e).__name__} - {str(e)}")
    if settings.GROQ_API_KEY:
        try:
            text = await groq_generate_text(prompt)
            return _extract_json_from_text(text)
        except Exception as e:
            last_err = e
            print(f"[PLAN] Groq generation failed: {type(e).__name__} - {str(e)}")
    raise last_err or RuntimeError("No AI provider configured")


def _fallback_generation(
    *,
    form: dict[str, Any],
    num_days: int,
    weather: str,
    hotels_data: str,
    transport_data: str,
    cost_data: str,
    rag_data: str,
    origin_district: dict[str, Any] | None,
    destination_district: dict[str, Any] | None,
) -> dict[str, Any]:
    """Build a usable plan locally when no AI provider is available."""
    dest_name = form.get("destination") or (destination_district or {}).get("name") or "Bangladesh"
    origin_name = (origin_district or {}).get("name") or form.get("origin") or "Bangladesh"
    places = list((destination_district or {}).get("places", []))
    if not places:
        places = [dest_name]

    transport_mode = form.get("transportMode") or "Bus"
    people = int(form.get("numberOfPeople") or 1)
    budget = float(form.get("budget") or 0)
    rooms = max(1, -(-people // 2))
    tier = (form.get("budgetTier") or "Budget").lower()
    tier_mult = {"cheap": 0.7, "budget": 1.0, "standard": 1.2, "premium": 1.6}.get(tier, 1.0)

    # Distance-based, realistic transport cost (BDT) instead of a flat number.
    origin_name_for_dist = (origin_district or {}).get("name") or form.get("origin") or ""
    dest_name_for_dist = (destination_district or {}).get("name") or form.get("destination") or ""
    distance_km = district_distance_km(origin_name_for_dist, dest_name_for_dist)
    if not distance_km or distance_km <= 0:
        distance_km = 200.0
    if transport_mode == "Flight":
        per_person_one_way = max(3000, int(distance_km * 12))
    elif transport_mode == "Train":
        per_person_one_way = max(150, int(distance_km * 1.5))
    else:
        per_person_one_way = max(200, int(distance_km * 2.0))
    travel_cost = per_person_one_way * people
    return_cost = travel_cost

    # Cheap, realistic per-person per-day rates for Bangladesh (BDT).
    food_per_person_day = {"cheap": 300, "budget": 400, "standard": 600, "premium": 900}.get(tier, 400)
    local_per_person_day = {"cheap": 150, "budget": 200, "standard": 350, "premium": 600}.get(tier, 200)
    act_per_person_day = {"cheap": 150, "budget": 250, "standard": 400, "premium": 700}.get(tier, 250)
    food = food_per_person_day * num_days * people
    local = local_per_person_day * num_days * people
    activities = act_per_person_day * num_days * people

    nights = max(0, num_days - 1)
    start_area = (form.get("startArea") or "").strip()
    start_label = start_area or origin_name
    routes = build_route_options(
        origin_district=origin_district,
        destination_district=destination_district,
        start_area=start_area,
        number_of_people=people,
    )
    route_by_mode = {r["mode"]: r for r in routes}
    chosen_route = route_by_mode.get(transport_mode) or route_by_mode.get("Bus")
    if chosen_route and not chosen_route.get("available"):
        chosen_route = next((r for r in routes if r.get("available")), chosen_route)

    base_room_rate = 600
    base_price = max(500, int(base_room_rate * tier_mult))
    # Hotels are only needed for nights away from home (0 for a 1-day trip).
    accommodation = base_price * nights * rooms if nights > 0 else 0
    subtotal = accommodation + food + local + activities + travel_cost + return_cost
    misc = max(200, int(subtotal * 0.10))
    total = subtotal + misc

    def _hotel(name, price_mult, rating, t):
        full = f"{dest_name} {name}"
        return {
            "name": full,
            "price": int(base_price * price_mult),
            "rating": rating,
            "location": f"{dest_name}, Bangladesh",
            "tier": t,
            "mapsLink": _google_maps_link(dest_name),
            "bookingLink": _google_maps_link(full),
            "photoLink": _google_image_link(full),
            "imageUrl": GENERIC_HOTEL_IMAGE,
        }
    hotels = [
        _hotel("Budget Guesthouse", 0.6, 3.5, "Budget"),
        _hotel("Homestay", 0.5, 3.7, "Budget"),
        _hotel("Comfort Inn", 1.0, 3.9, "Standard"),
        _hotel("City Hotel", 1.2, 4.0, "Standard"),
        _hotel("Grand Hotel", 1.6, 4.3, "Premium"),
        _hotel("Boutique Stay", 2.0, 4.4, "Premium"),
        _hotel("Luxury Resort", 2.6, 4.7, "Luxury"),
        _hotel("Premium Eco Lodge", 1.8, 4.5, "Premium"),
    ] if nights > 0 else []

    weather_unavailable = (not weather) or "navailable" in str(weather) or "unavailable" in str(weather).lower()
    weather_text = weather if not weather_unavailable else (
        f"Weather data is unavailable. {dest_name} in Bangladesh has a tropical climate; "
        f"carry light clothes and rain gear during the monsoon."
    )
    route_lines: list[str] = [f"Route options from {start_label} to {dest_name} (compare and choose one):"]
    for r in routes:
        route_lines.append(f"\n{r['mode']}: {r['summary']}")
        if r.get("available"):
            for idx_s, step in enumerate(r.get("steps", []), 1):
                route_lines.append(f"  {idx_s}. {step['title']} — {step['detail']}")
            route_lines.append(f"  Round trip cost for 1 traveller (solo): ৳{r.get('totalCost')}")
            if r.get("returnPlan"):
                route_lines.append(f"  {r['returnPlan']}")
    transport_text = "\n".join(route_lines)

    cost_predictor = (
        f"Accommodation: ৳{accommodation}" + (" (Day trip - no hotel needed)\n" if nights == 0 else "\n") +
        f"Food: ৳{food}\n"
        f"Local Transport: ৳{local}\n"
        f"Sightseeing & Activities: ৳{activities}\n"
        f"Round Trip Travel ({transport_mode}): ৳{travel_cost + return_cost}\n"
        f"Miscellaneous Costs: ৳{misc}\n\n"
        f"Total Estimated Budget: ৳{total}"
    )

    recs_lines = [
        f"• Try local food in {dest_name} (৳300-800 per meal).",
        f"• Use local transport such as rickshaw/CNG for short trips (৳50-200).",
    ]
    for p in places[:4]:
        recs_lines.append(f"• Visit {p} (entry is usually free or low cost).")
    recs_lines.append(f"• Carry cash (৳) and stay hydrated.")
    ai_recommendations = "\n".join(recs_lines)

    budget_suggestions = (
        f"Cheaper option: stay in budget guesthouse/homestay and use local buses; saves about ৳{int(accommodation * 0.4)}.\n"
        f"Upgraded option: add about ৳{int(total * 0.15)} more for a premium hotel, AC transport, and guided tours.\n"
        f"Balanced option: keep current plan; it fits a {('Budget' if budget < 15000 else 'Standard')} travel style."
    )

    step1 = chosen_route["steps"][0] if chosen_route and chosen_route.get("steps") else None
    step2 = chosen_route["steps"][1] if chosen_route and len(chosen_route.get("steps", [])) > 1 else None
    step3 = chosen_route["steps"][2] if chosen_route and len(chosen_route.get("steps", [])) > 2 else None
    return_plan = (chosen_route or {}).get("returnPlan") or f"Return to {origin_name}."

    def _line(prefix: str, step: dict[str, Any] | None, fallback: str) -> str:
        return f"• {prefix} - {fallback}" if not step else f"• {prefix} - {step['title']}. {step['detail']}"

    days = []
    if num_days == 1 and nights == 0:
        days.append(
            f"Day 1: Day trip from {start_label} to {dest_name}\n"
            f"{_line('06:30 AM', step1, f'Start from {start_label}')}\n"
            f"{_line('08:00 AM', step2, f'Travel to {dest_name}')}\n"
            f"• 01:00 PM - Lunch at a local restaurant in {dest_name} (৳300-800 per meal)\n"
            f"• 02:00 PM - Visit {places[0]}\n"
            f"• 04:00 PM - Visit {places[1 % len(places)]} and take photos\n"
            f"• 05:30 PM - {return_plan}\n"
            f"• 09:00 PM - Reach {start_label} and rest"
        )
    else:
        for i in range(num_days):
            if i == 0:
                check_in = (
                    f"• 02:00 PM - {step3['title']} (check in to your hotel). {step3['detail']}"
                    if step3
                    else f"• 02:00 PM - Check in to your hotel in {dest_name}"
                )
                days.append(
                    f"Day 1: Travel from {start_label} to {dest_name}\n"
                    f"• 06:30 AM - Breakfast with local Bangladeshi food\n"
                    f"{_line('07:30 AM', step1, f'Start from {start_label}')}\n"
                    f"{_line('09:00 AM', step2, f'Travel to {dest_name}')}\n"
                    f"{check_in}\n"
                    f"• 04:30 PM - Visit {places[0]}\n"
                    f"• 06:00 PM - Sunset and photography\n"
                    f"• 08:00 PM - Dinner at a local restaurant and rest"
                )
            elif i == num_days - 1:
                n = num_days
                last_place = places[(n) % len(places)]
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

    return {
        "weatherInsights": weather_text,
        "transportDetails": transport_text + "\n\nBooking links:\n"
        + f"• Train tickets: {_railway_ticket_link(origin_name, dest_name)}\n"
        + f"• Bus tickets: {_bus_ticket_link(origin_name, dest_name)}\n"
        + f"• Station phone search: {_station_phone_search(origin_name, 'bus terminal')} and {_station_phone_search(dest_name, 'railway station')}",
        "routes": routes,
        "hotels": hotels,
        "costPredictor": cost_predictor,
        "aiRecommendations": ai_recommendations,
        "budgetSuggestions": budget_suggestions,
        "optimizedItinerary": {"days": days},
    }


async def generate_plan(*, user_id: str, email: str, full_name: str, form: dict[str, Any]) -> dict[str, Any]:
    print(f"=== PLAN GENERATION START ===")
    print(f"User ID: {user_id}")
    print(f"Email: {email}")
    print(f"Full Name: {full_name}")
    print(f"Form: {form}")
    
    await mongo.connect()
    await _upsert_user(user_id, email, full_name or (email.split('@')[0] if email else 'Traveler'))
    print("MongoDB connected and user upserted")

    _budget_provided = bool(form.get("budget"))
    if not form.get("budget"):
        form["budget"] = 15000
    try:
        form["budget"] = float(form["budget"])
    except (TypeError, ValueError):
        form["budget"] = 15000
    # Normalize optional fields.
    if not (form.get("budgetTier") or "").strip() or str(form.get("budgetTier")).lower() == "auto":
        form["budgetTier"] = "Budget" if float(form.get("budget") or 0) < 15000 else "Standard"
    if not (form.get("travelType") or "").strip():
        form["travelType"] = "General"
    if not (form.get("startArea") or "").strip():
        form["startArea"] = form.get("origin") or ""

    origin_district = await detect_district_async(form["origin"])

    suggested_destination = None
    suggested_destinations = []
    destination_text = (form.get("destination") or "").strip()
    has_destination = bool(destination_text)
    if not destination_text:
        options = suggest_destination_options(
            form["origin"], form.get("preferences", ""), (form.get("budget", 0) if _budget_provided else 0), 0,
            form.get("transportMode", "Auto"), form.get("budgetTier", "Auto")
        )
        suggested_destinations = [
            {
                "name": o["name"],
                "division": o.get("division"),
                "distanceKm": o.get("distanceKm"),
                "estimatedTravelHours": o.get("estimatedTravelHours"),
                "suggestedDays": o.get("suggestedDays"),
                "costLevel": o.get("costLevel"),
            }
            for o in options
        ]
        suggested = suggest_destination_district(
            form["origin"], form.get("preferences", ""), form.get("budget", 0)
        )
        destination_text = suggested["name"]
        form["destination"] = destination_text
        destination_district = suggested
        suggested_destination = suggested["name"]
    else:
        destination_district = await detect_district_async(destination_text)
        form["destination"] = destination_text

    # Keep a district-level copy for transport/stations, but build a destination-
    # specific profile so the AI never substitutes a nearby hub city for the
    # user's exact destination.
    if destination_district is None:
        destination_district = {
            "name": destination_text,
            "division": "",
            "places": [destination_text],
            "railwayStations": [],
            "airports": [],
            "busTerminals": [],
        }
    # Restrict the visible place list to the exact destination when the user
    # picked a specific place (not the district itself).
    if str(destination_text).strip().lower() != str(destination_district.get("name", "")).strip().lower():
        _dd = dict(destination_district)
        _dd["places"] = [destination_text.strip()]
        destination_district = _dd

    # If the user did not provide a destination, only suggest places (no plan).
    if not has_destination:
        return {
            "itineraryId": "",
            "weatherInsights": "",
            "weatherAvailable": False,
            "transportDetails": "",
            "hotels": [],
            "costPredictor": "",
            "aiRecommendations": "",
            "budgetSuggestions": "",
            "suggestedDestination": suggested_destination,
            "suggestedDestinations": suggested_destinations,
            "optimizedItinerary": {},
            "routes": [],
            "packages": [],
            "nights": 0,
            "tripType": "",
            "startArea": (form.get("startArea") or form.get("origin") or "").strip(),
            "emailSent": False,
        }

    # Solo traveler only. The people field was removed from the planner.
    form["numberOfPeople"] = 1

    # Budget tiers chosen by the user (multi-select). Empty means all four.
    requested_tiers = normalize_tiers(form.get("budgetTiers"))
    form["budgetTiers"] = requested_tiers

    # Smart duration: dates win, then manual days, then the recommendation.
    origin_name = (origin_district or {}).get("name")
    dest_name = (destination_district or {}).get("name") or form["destination"]
    recommended_days, day_trip = recommended_days_for(origin_name, dest_name, form.get("preferences", ""))
    try:
        trip_distance = district_distance_km(origin_name, dest_name)
    except Exception:
        trip_distance = None

    start_date = (form.get("startDate") or "").strip()
    end_date = (form.get("endDate") or "").strip() if start_date else ""
    manual_days = form.get("numberOfDays")
    try:
        manual_days = int(manual_days) if manual_days else None
    except (TypeError, ValueError):
        manual_days = None

    if start_date and end_date:
        try:
            num_days = _days_from_dates(start_date, end_date)
        except Exception:
            num_days = manual_days or recommended_days
        duration_note = duration_advice(num_days, recommended_days, day_trip, trip_distance)
    elif manual_days:
        num_days = manual_days
        duration_note = duration_advice(manual_days, recommended_days, day_trip, trip_distance)
    else:
        num_days = recommended_days
        duration_note = duration_advice(None, recommended_days, day_trip, trip_distance)
    num_days = max(1, min(30, int(num_days or recommended_days)))
    if start_date:
        # The end date is derived from the start date and the final trip length.
        end_date = add_days_iso(start_date, num_days - 1) or end_date
    else:
        end_date = ""
    form["startDate"] = start_date
    form["endDate"] = end_date
    form["numberOfDays"] = num_days
    nights = max(0, num_days - 1)
    has_dates = bool(start_date and end_date)

    cache_payload = {
        "version": "bd-bdt-v10",
        "origin": form["origin"],
        "destination": form["destination"],
        "startDate": form.get("startDate", ""),
        "endDate": form.get("endDate", ""),
        "numberOfDays": form.get("numberOfDays", 3),
        "budget": form["budget"],
        "transportMode": form["transportMode"],
        "travelType": form["travelType"],
        "numberOfPeople": 1,
        "preferences": form.get("preferences", ""),
        "startArea": form.get("startArea", ""),
        "budgetTier": form.get("budgetTier", "Budget"),
        "budgetTiers": requested_tiers,
    }
    key = _cache_key(cache_payload)

    cached = await mongo.collection("itineraries").find_one({"cacheKey": key})
    if cached and cached.get("data"):
        itinerary_id = cached.get("itineraryId") or str(uuid.uuid4())
        data = cached["data"]
        from ..core.config import settings as _settings
        if not (_settings.OPENWEATHER_API_KEY and has_dates):
            data["weatherInsights"] = ""
            data["weatherAvailable"] = False
        else:
            # Re-fetch live weather on cache hit so stale/cached weather never renders.
            try:
                live = await get_weather_insights(form["destination"], start_date, end_date)
            except Exception:
                live = ""
            if live:
                data["weatherInsights"] = live
                data["weatherAvailable"] = True
            else:
                data["weatherInsights"] = ""
                data["weatherAvailable"] = False
    else:
        start_area = (form.get("startArea") or form.get("origin") or "").strip()
        routes = build_route_options(
            origin_district=origin_district,
            destination_district=destination_district,
            start_area=start_area,
            number_of_people=int(form.get("numberOfPeople") or 1),
        )
        print(f"Number of days: {num_days}, nights: {nights}")

        # Concurrently fetch all real-world data (Bangladesh, prices in BDT)
        destination_label = (
            f"{form['destination']}, Bangladesh"
            if "bangladesh" not in form["destination"].lower()
            else form["destination"]
        )
        rag_query = (
            f"Best places to visit in {destination_label} travel tips matching preferences: "
            f"{form.get('preferences', 'general sightseeing')}"
        )
        cost_query = (
            f"Average daily tourist cost in {destination_label} in Bangladeshi Taka (BDT) "
            f"for food, local transport, and activities"
        )
        transport_mode = (form.get('transportMode') or 'Bus').lower()
        if transport_mode == 'auto':
            transport_mode = 'bus'
        if transport_mode == 'train':
            origin_profile = origin_district or {}
            dest_profile = destination_district or {}
            origin_stations = ", ".join(origin_profile.get("railwayStations", [])) or "no railway station in this district"
            dest_stations = ", ".join(dest_profile.get("railwayStations", [])) or "no railway station in this district"
            transport_query = (
                f"Bangladesh Railway train from {form['origin']} to {form['destination']} "
                f"ticket price in BDT and duration. Origin stations: {origin_stations}. "
                f"Destination stations: {dest_stations}."
            )
        elif transport_mode == 'bus':
            origin_profile = origin_district or {}
            dest_profile = destination_district or {}
            origin_bus = ", ".join(origin_profile.get("busTerminals", [])) or "district bus stand"
            dest_bus = ", ".join(dest_profile.get("busTerminals", [])) or "district bus stand"
            transport_query = (
                f"Bus from {form['origin']} to {form['destination']} in Bangladesh: bus operator names, "
                f"ticket price in BDT and duration. Origin terminals: {origin_bus}. Destination terminals: {dest_bus}."
            )
        else:
            transport_query = (
                f"Flight from {form['origin']} to {form['destination']} in Bangladesh: airlines, "
                f"ticket price in BDT and duration"
            )

        if transport_mode == 'flight' and form.get('startDate'):
            transport_coro = search_flights(form['origin'], form['destination'], form['startDate'])
        else:
            transport_coro = search_web(transport_query)

        print("Fetching real-time data concurrently...")
        from ..core.config import settings as _settings
        live_weather = bool(_settings.OPENWEATHER_API_KEY) and has_dates
        if has_dates:
            if live_weather:
                weather_coro = get_weather_insights(form["destination"], start_date, end_date)
            else:
                async def _no_weather():
                    return ""
                weather_coro = _no_weather()
            hotels_coro = search_hotels(form["destination"], start_date, end_date, 1)
        else:
            async def _no_weather():
                return ""
            async def _no_hotels():
                return "No travel dates provided; use realistic Bangladesh estimates."
            weather_coro = _no_weather()
            hotels_coro = _no_hotels()
        try:
            results = await asyncio.wait_for(
                asyncio.gather(
                    weather_coro,
                    hotels_coro,
                    transport_coro,
                    search_web(rag_query),
                    search_web(cost_query),
                    return_exceptions=True
                ),
                timeout=25.0,
            )
        except Exception:
            results = [
                "",
                "Hotel data timed out; use realistic Bangladesh estimates.",
                "Transport search timed out; use built-in route options.",
                "Search timed out.",
                "Cost search timed out.",
            ]

        def _safe_str(res: Any) -> str:
            return str(res) if not isinstance(res, Exception) else "Data unavailable due to error."

        weather = _safe_str(results[0])
        hotels_data = _safe_str(results[1])
        transport_data = _safe_str(results[2])
        rag_data = _safe_str(results[3])
        cost_data = _safe_str(results[4])
        print(f"Weather insights: {weather[:100]}...")
        print(f"Hotels data: {hotels_data[:100]}...")
        
        prompt = build_generation_prompt(
            form=form,
            num_days=num_days,
            weather=weather,
            hotels_data=hotels_data,
            transport_data=transport_data,
            rag_data=rag_data,
            cost_data=cost_data,
            origin_district=origin_district,
            destination_district=destination_district,
            routes_text=routes_to_text(routes),
            start_area=start_area,
            nights=nights,
        )
        print(f"Generated prompt ({len(prompt)} characters)")
        
        try:
            generation = await asyncio.wait_for(_generate_plan_json(prompt), timeout=50.0)
            print(f"AI generation successful")
            print(f"Generated keys: {list(generation.keys())}")
        except Exception as e:
            print(f"AI generation failed: {type(e).__name__} - {str(e)}")
            print("Using fallback plan generation")
            generation = _fallback_generation(
                form=form,
                num_days=num_days,
                weather=weather,
                hotels_data=hotels_data,
                transport_data=transport_data,
                cost_data=cost_data,
                rag_data=rag_data,
                origin_district=origin_district,
                destination_district=destination_district,
            )

        hotels = []
        fallback_loc = f"{form.get('destination') or (destination_district['name'] if destination_district else 'Bangladesh')}, Bangladesh"
        # A day trip (no night away) does not need any hotel.
        hotel_source = [] if nights == 0 else generation.get("hotels", [])
        for h in hotel_source[:10]:
            loc = h.get("location") or h.get("city") or fallback_loc
            if "bangladesh" not in loc.lower() and not detect_district(loc):
                loc = f"{loc}, {fallback_loc}"
            name = h.get("name")
            hotels.append(
                {
                    "name": name,
                    "price": h.get("price"),
                    "rating": h.get("rating"),
                    "location": loc,
                    "tier": h.get("tier") or "Standard",
                    "mapsLink": h.get("mapsLink")
                    or (_google_maps_link(loc) if loc else _google_maps_link(form["destination"])),
                    "bookingLink": _google_maps_link(name or loc),
                    "photoLink": _google_image_link(name or loc),
                    "imageUrl": GENERIC_HOTEL_IMAGE,
                }
            )

        optimized = generation.get("optimizedItinerary") or {}
        days = optimized.get("days") or []
        if isinstance(days, list):
            days = (days + [""])[:num_days]
        else:
            days = [""] * num_days

        packages = build_tour_packages(
            origin_district=origin_district,
            destination_district=destination_district,
            start_area=start_area,
            num_days=num_days,
            number_of_people=1,
            budget=float(form.get("budget") or 0),
            transport_mode=form.get("transportMode", "Auto"),
        )
        if requested_tiers:
            wanted = {t.lower() for t in requested_tiers}
            packages = [p for p in packages if str(p.get("tier", "")).lower() in wanted]

        if live_weather:
            # Only use live weather data; never AI-generated or cached text.
            weather_value = weather if (has_dates and weather) else ""
        else:
            weather_value = ""

        itinerary_id = str(uuid.uuid4())
        data = {
            "itineraryId": itinerary_id,
            "origin": form.get("origin", ""),
            "destination": form.get("destination", ""),
            "budget": form.get("budget", 0),
            "weatherInsights": weather_value,
            "weatherAvailable": bool(live_weather and weather),
            "transportDetails": (generation.get("transportDetails") or "") + "\n\nBooking links:\n"
            + f"• Train tickets: {_railway_ticket_link(form.get('origin',''), form.get('destination',''))}\n"
            + f"• Bus tickets: {_bus_ticket_link(form.get('origin',''), form.get('destination',''))}\n"
            + f"• Station phone search: {_station_phone_search(form.get('origin',''), 'bus terminal')} and {_station_phone_search(form.get('destination',''), 'railway station')}",
            "hotels": hotels,
            "costPredictor": generation.get("costPredictor") or "",
            "aiRecommendations": generation.get("aiRecommendations") or "",
            "budgetSuggestions": generation.get("budgetSuggestions") or "",
            "suggestedDestination": suggested_destination,
            "suggestedDestinations": suggested_destinations,
            "optimizedItinerary": {"days": days},
            "routes": routes,
            "nights": nights,
            "tripType": "Day trip" if nights == 0 else f"{nights} night" + ("s" if nights > 1 else ""),
            "startArea": start_area,
            "packages": packages,
            "recommendedDays": recommended_days,
            "durationNote": duration_note,
            "dayTrip": day_trip,
            "selectedTiers": requested_tiers,
        }

        await mongo.collection("itineraries").update_one(
            {"cacheKey": key},
            {
                "$set": {
                    "itineraryId": itinerary_id,
                    "cacheKey": key,
                    "userId": user_id,
                    "updatedAt": datetime.now(timezone.utc),
                    "data": data,
                }
            },
            upsert=True,
        )

    # Record latest trip for this user so chat context and session recovery work.
    try:
        await mongo.collection("trips").insert_one(
            {
                "userId": user_id,
                "itineraryId": itinerary_id,
                "form": {
                    "origin": form.get("origin", ""),
                    "destination": form.get("destination", ""),
                    "budget": form.get("budget", 0),
                },
                "createdAt": datetime.now(timezone.utc),
            }
        )
    except Exception as e:
        print(f"Warning: could not record trip history: {e}")


    days = data.get("optimizedItinerary", {}).get("days") or []
    # Clean up day text to avoid duplicate "Day X"
    formatted_days = []
    for i, d in enumerate(days):
        day_label = f"Day {i+1}:"
        content = d.strip()
        if content.lower().startswith(f"day {i+1}"):
            # If it already starts with "Day X:", just use it as is (normalizing colon if needed)
            formatted_days.append(content)
        else:
            formatted_days.append(f"{day_label} {content}")
    
    day_text = "\n\n".join(formatted_days)

    # Clean up recommendations to ensure bullet points
    raw_recs = data.get("aiRecommendations") or ""
    recs_list = [line.strip() for line in raw_recs.split('\n') if line.strip()]
    formatted_recs = ""
    for rec in recs_list:
        if rec.startswith(('•', '-', '*')):
            formatted_recs += f"• {rec[1:].strip()}\n"
        else:
            formatted_recs += f"• {rec}\n"

    subject = f"Your ExploreBD itinerary ({form['destination']})"
    preferences_summary = _summarize_preferences(form.get('preferences', ''))
    body = (
        f"Hello {full_name},\n\n"
        f"Here is your personalized {len(days)}-day travel itinerary for your trip from {form['origin']} to {form['destination']}. This plan reflects {preferences_summary}, while staying aligned with your budget and travel details. The itinerary includes memorable local experiences, comfortable transportation, and premium sightseeing recommendations tailored for your trip.\n\n"
        f"{day_text}\n\n"
        f"We hope you have an amazing time exploring {form['destination']} and creating unforgettable memories.\n\n"
        
        f"Wishing you a safe, enjoyable, and wonderful journey. \n\n"
        f"Warm regards,\nExploreBD Team"
    )

    frontend_url = settings.FRONTEND_URLS.split(",")[0].strip() if settings.FRONTEND_URLS else "http://localhost:5173"
    body_html = get_itinerary_email_html(form['destination'], body)

    email_sent = False
    has_email_cfg = bool(
        settings.BREVO_API_KEY
        or (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD and settings.EMAIL_FROM)
    )
    if has_email_cfg:
        try:
            print(f"Sending email to: {email}")
            await asyncio.wait_for(send_email(email, subject, body, body_html), timeout=12.0)
            email_sent = True
            print("Email sent successfully")
        except Exception as e:
            print(f"Email sending failed: {str(e)}")
            email_sent = False

    resp = data.copy()
    resp["itineraryId"] = itinerary_id
    resp["emailSent"] = email_sent
    resp["optimizedItinerary"] = data.get("optimizedItinerary", {})
    
    print(f"=== PLAN GENERATION COMPLETE ===")
    print(f"Response keys: {list(resp.keys())}")
    print(f"Itinerary ID: {itinerary_id}")
    print(f"Email sent: {email_sent}")
    
    return resp