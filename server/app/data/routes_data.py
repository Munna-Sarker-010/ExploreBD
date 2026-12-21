"""Built-in route guidance for ExploreBD.

Builds realistic door-to-door route options (bus, train, flight) from a
user's start area (for example Mohammadpur, Dhaka) to a destination district.

Only real terminals, stations and airports from bd_dataset.json are used.
No phone numbers or operator names are invented.
"""

from __future__ import annotations

import urllib.parse
from typing import Any

from .bangladesh import district_distance_km

# Local transfer guide for common starting areas in Dhaka.
# Costs are approximate per person in BDT (rickshaw / CNG / bus / taxi).
_DHAKA_AREA_GUIDE: dict[str, dict[str, Any]] = {
    "mohammadpur": {
        "bus": "Gabtoli Bus Terminal",
        "busCost": 80,
        "busMinutes": 25,
        "rail": "Kamalapur Railway Station",
        "railCost": 300,
        "railMinutes": 50,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 500,
        "airMinutes": 45,
    },
    "shyamoli": {
        "bus": "Gabtoli Bus Terminal",
        "busCost": 60,
        "busMinutes": 20,
        "rail": "Kamalapur Railway Station",
        "railCost": 300,
        "railMinutes": 50,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 450,
        "airMinutes": 40,
    },
    "dhanmondi": {
        "bus": "Gabtoli Bus Terminal",
        "busCost": 100,
        "busMinutes": 30,
        "rail": "Kamalapur Railway Station",
        "railCost": 280,
        "railMinutes": 45,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 550,
        "airMinutes": 45,
    },
    "mirpur": {
        "bus": "Gabtoli Bus Terminal",
        "busCost": 70,
        "busMinutes": 20,
        "rail": "Kamalapur Railway Station",
        "railCost": 320,
        "railMinutes": 55,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 500,
        "airMinutes": 40,
    },
    "uttara": {
        "bus": "Abdullahpur Bus Terminal",
        "busCost": 50,
        "busMinutes": 15,
        "rail": "Dhaka Airport Railway Station",
        "railCost": 100,
        "railMinutes": 20,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 150,
        "airMinutes": 15,
    },
    "banani": {
        "bus": "Mohakhali Bus Terminal",
        "busCost": 60,
        "busMinutes": 15,
        "rail": "Banani Railway Station",
        "railCost": 80,
        "railMinutes": 15,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 250,
        "airMinutes": 25,
    },
    "gulshan": {
        "bus": "Mohakhali Bus Terminal",
        "busCost": 80,
        "busMinutes": 20,
        "rail": "Banani Railway Station",
        "railCost": 100,
        "railMinutes": 20,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 250,
        "airMinutes": 25,
    },
    "badda": {
        "bus": "Mohakhali Bus Terminal",
        "busCost": 60,
        "busMinutes": 20,
        "rail": "Dhaka Cantonment Railway Station",
        "railCost": 120,
        "railMinutes": 25,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 200,
        "airMinutes": 25,
    },
    "rampura": {
        "bus": "Mohakhali Bus Terminal",
        "busCost": 50,
        "busMinutes": 15,
        "rail": "Kamalapur Railway Station",
        "railCost": 150,
        "railMinutes": 30,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 220,
        "airMinutes": 30,
    },
    "khilgaon": {
        "bus": "Sayedabad Bus Terminal",
        "busCost": 50,
        "busMinutes": 20,
        "rail": "Kamalapur Railway Station",
        "railCost": 120,
        "railMinutes": 25,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 300,
        "airMinutes": 35,
    },
    "motijheel": {
        "bus": "Sayedabad Bus Terminal",
        "busCost": 50,
        "busMinutes": 20,
        "rail": "Kamalapur Railway Station",
        "railCost": 80,
        "railMinutes": 15,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 300,
        "airMinutes": 35,
    },
    "azimpur": {
        "bus": "Sayedabad Bus Terminal",
        "busCost": 60,
        "busMinutes": 25,
        "rail": "Kamalapur Railway Station",
        "railCost": 90,
        "railMinutes": 20,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 320,
        "airMinutes": 40,
    },
    "lalbagh": {
        "bus": "Sayedabad Bus Terminal",
        "busCost": 60,
        "busMinutes": 25,
        "rail": "Kamalapur Railway Station",
        "railCost": 100,
        "railMinutes": 20,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 350,
        "airMinutes": 45,
    },
    "jatrabari": {
        "bus": "Jatrabari Bus Terminal",
        "busCost": 30,
        "busMinutes": 10,
        "rail": "Kamalapur Railway Station",
        "railCost": 90,
        "railMinutes": 20,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 350,
        "airMinutes": 45,
    },
    "sayedabad": {
        "bus": "Sayedabad Bus Terminal",
        "busCost": 30,
        "busMinutes": 10,
        "rail": "Kamalapur Railway Station",
        "railCost": 80,
        "railMinutes": 15,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 300,
        "airMinutes": 35,
    },
    "savar": {
        "bus": "Gabtoli Bus Terminal",
        "busCost": 60,
        "busMinutes": 30,
        "rail": "Dhaka Cantonment Railway Station",
        "railCost": 150,
        "railMinutes": 40,
        "air": "Hazrat Shahjalal International Airport",
        "airCost": 250,
        "airMinutes": 35,
    },
}

_AIRLINE_NAMES = "Biman Bangladesh Airlines, US-Bangla Airlines, Novoair, Air Astra"


def _maps(query: str) -> str:
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(query)


def _find_area_guide(area_text: str) -> dict[str, Any] | None:
    text = (area_text or "").lower()
    if not text:
        return None
    for area, guide in _DHAKA_AREA_GUIDE.items():
        if area in text:
            return guide
    return None


def _fmt_hours(minutes: float) -> str:
    if minutes < 60:
        return f"{int(round(minutes))} min"
    h = minutes / 60
    if h < 24:
        hh = int(h)
        mm = int(round((h - hh) * 60))
        return f"{hh} h {mm} min" if mm else f"{hh} h"
    days = h / 24
    if days < 2:
        return f"about {int(round(h))} hours"
    return f"about {int(round(days))} days"


def _pick_terminal(terminals: list[str], preferred: str | None = None) -> str:
    if preferred and preferred in terminals:
        return preferred
    if preferred:
        # Partial match against the real terminal list.
        low = preferred.lower()
        for t in terminals:
            if low in t.lower() or t.lower() in low:
                return t
    return terminals[0] if terminals else "district bus stand"


def _first_real_station(stations: list[str]) -> str:
    # Prefer stations that look like main junctions / the district town station.
    for s in stations:
        low = s.lower()
        if "junction" in low or "railway station" in low or "station" in low:
            return s
    return stations[0] if stations else "nearest railway station"


def _first_real_airport(airports: list[str]) -> str:
    for a in airports:
        low = a.lower()
        if "international" in low:
            return a
    return airports[0] if airports else "nearest airport"


def build_route_options(
    *,
    origin_district: dict[str, Any] | None,
    destination_district: dict[str, Any] | None,
    start_area: str,
    number_of_people: int = 1,
) -> list[dict[str, Any]]:
    """Return bus, train and flight route options with door-to-door steps.

    Each step is one leg of the journey (local transfer, main transport,
    arrival transfer, return). All costs are in ৳.
    """
    people = max(1, int(number_of_people or 1))
    origin_name = (origin_district or {}).get("name") or "Origin"
    dest_name = (destination_district or {}).get("name") or "Destination"
    area = (start_area or "").strip()

    distance = district_distance_km(origin_name, dest_name) or 200.0
    area_guide = _find_area_guide(area)

    origin_bus_terminals = list((origin_district or {}).get("busTerminals") or [])
    dest_bus_terminals = list((destination_district or {}).get("busTerminals") or [])
    origin_stations = list((origin_district or {}).get("railwayStations") or [])
    dest_stations = list((destination_district or {}).get("railwayStations") or [])
    origin_airports = list((origin_district or {}).get("airports") or [])
    dest_airports = list((destination_district or {}).get("airports") or [])

    origin_bus = _pick_terminal(origin_bus_terminals, (area_guide or {}).get("bus"))
    dest_bus = _pick_terminal(dest_bus_terminals)
    origin_rail = _pick_terminal(origin_stations, (area_guide or {}).get("rail")) if origin_stations else ""
    # Prefer a real destination town station when many stations exist.
    dest_rail = ""
    if dest_stations:
        dest_low = dest_name.lower()
        dest_rail = next((s for s in dest_stations if dest_low.split()[0] in s.lower()), dest_stations[0])
    origin_air = (area_guide or {}).get("air") if area_guide else ""
    if origin_air and origin_air not in origin_airports:
        origin_air = ""
    if not origin_air:
        origin_air = _first_real_airport(origin_airports) if origin_airports else ""
    dest_air = _first_real_airport(dest_airports) if dest_airports else ""

    start_label = area or origin_name
    routes: list[dict[str, Any]] = []

    # ------------------------------------------------------------------ BUS
    bus_local_origin = int((area_guide or {}).get("busCost") or 120)
    bus_local_minutes = int((area_guide or {}).get("busMinutes") or 30)
    bus_per_person = max(200, int(distance * 2.0))
    bus_duration = max(1.5, round(distance / 42.0 + 0.5, 1))
    bus_local_dest = 120  # CNG / rickshaw from bus stand to hotel or first spot
    bus_group_main = bus_per_person * people
    bus_group_local = (bus_local_origin + bus_local_dest) * people
    bus_one_way_total = bus_group_main + bus_group_local
    bus_steps = [
        {
            "title": f"Start: {start_label} → {origin_bus}",
            "detail": f"Take a rickshaw, CNG or local bus from {start_label} to {origin_bus}. Leave about {bus_local_minutes + 30} minutes before your bus time.",
            "cost": bus_local_origin * people,
            "duration": _fmt_hours(bus_local_minutes),
        },
        {
            "title": f"Bus: {origin_bus} → {dest_bus}",
            "detail": f"Take an intercity bus from {origin_bus} to {dest_bus} ({origin_name} → {dest_name}). AC and non-AC buses run on this route. About ৳{bus_per_person} per person. Journey time is about {_fmt_hours(bus_duration * 60)}. Day and night buses are usually available.",
            "cost": bus_group_main,
            "duration": _fmt_hours(bus_duration * 60),
        },
        {
            "title": f"Arrive: {dest_bus} → your hotel / first spot",
            "detail": f"Get down at {dest_bus}. Take a CNG or rickshaw to your hotel or first sight (about 15–30 minutes, ৳80–200).",
            "cost": bus_local_dest * people,
            "duration": "15–30 min",
        },
    ]
    routes.append(
        {
            "mode": "Bus",
            "title": f"Bus: {start_label} → {dest_name}",
            "available": True,
            "summary": f"Most flexible option. About {_fmt_hours(bus_duration * 60)} one way, ৳{bus_per_person} per person for the intercity bus.",
            "perPersonOneWay": bus_per_person,
            "oneWayCost": bus_one_way_total,
            "totalCost": bus_one_way_total * 2,
            "durationHours": bus_duration,
            "durationText": _fmt_hours(bus_duration * 60),
            "steps": bus_steps,
            "returnPlan": f"Return: take a CNG/rickshaw from your hotel or last sight to {dest_bus}, then a bus back to {origin_bus}. From {origin_bus}, take a rickshaw/CNG to {start_label}. For a day trip, book a bus that leaves {dest_name} by late afternoon. Last buses usually leave before late night; confirm the last departure at the counter.",
            "bookingLink": "https://www.shohoz.com/bus-tickets",
            "tips": [
                f"Book a seat early on Friday and holiday weeks.",
                f"Reach {origin_bus} at least 30 minutes before departure.",
                "Keep a little cash for CNG and rickshaw fares.",
            ],
        }
    )

    # ---------------------------------------------------------------- TRAIN
    train_available = bool(origin_rail and dest_rail)
    train_local_origin = int((area_guide or {}).get("railCost") or 180)
    train_local_minutes = int((area_guide or {}).get("railMinutes") or 40)
    train_per_person = max(150, int(distance * 1.5))
    train_duration = max(1.5, round(distance / 50.0 + 0.7, 1))
    train_group_main = train_per_person * people
    train_local_dest = 120
    train_one_way_total = train_group_main + (train_local_origin + train_local_dest) * people
    if train_available:
        train_steps = [
            {
                "title": f"Start: {start_label} → {origin_rail}",
                "detail": f"Take a CNG, rickshaw or local bus from {start_label} to {origin_rail}. Leave about {train_local_minutes + 40} minutes before train time, because platforms get busy.",
                "cost": train_local_origin * people,
                "duration": _fmt_hours(train_local_minutes),
            },
            {
                "title": f"Train: {origin_rail} → {dest_rail}",
                "detail": f"Board an intercity train from {origin_rail} to {dest_rail} ({origin_name} → {dest_name}). Classes usually include Shovan Chair, Snigdha and AC Seat. About ৳{train_per_person} per person in Shovan Chair. Journey time is about {_fmt_hours(train_duration * 60)}.",
                "cost": train_group_main,
                "duration": _fmt_hours(train_duration * 60),
            },
            {
                "title": f"Arrive: {dest_rail} → your hotel / first spot",
                "detail": f"Get down at {dest_rail}. Take a rickshaw or CNG to your hotel or first sight (about 15–30 minutes, ৳80–200).",
                "cost": train_local_dest * people,
                "duration": "15–30 min",
            },
        ]
        train_note = f"Check train times on eticket.railway.gov.bd before you fix your day plan."
        train_return = f"Return: take a rickshaw/CNG from your hotel or last sight to {dest_rail}, then the train back to {origin_rail}. From {origin_rail}, take a CNG/rickshaw to {start_label}."
    else:
        missing = []
        if not origin_rail:
            missing.append(f"{origin_name} has no railway station")
        if not dest_rail:
            missing.append(f"{dest_name} has no railway station")
        alt_text = (
            f"Nearest rail option: take a train to {dest_rail} and then a bus to {dest_name}."
            if dest_rail
            else f"No train reaches {dest_name}. Use the bus option, or take a train to a nearby district and then a local bus."
        )
        train_steps = [
            {
                "title": "Train is not available for this route",
                "detail": f"Reason: {', and '.join(missing)}. {alt_text}",
                "cost": 0,
                "duration": "-",
            }
        ]
        train_note = alt_text
        train_return = ""

    routes.append(
        {
            "mode": "Train",
            "title": f"Train: {start_label} → {dest_name}",
            "available": train_available,
            "summary": (
                f"Comfortable and cheap. About {_fmt_hours(train_duration * 60)} one way, ৳{train_per_person} per person."
                if train_available
                else "No direct train route. See the note for the nearest rail option."
            ),
            "perPersonOneWay": train_per_person if train_available else 0,
            "oneWayCost": train_one_way_total if train_available else 0,
            "totalCost": train_one_way_total * 2 if train_available else 0,
            "durationHours": train_duration if train_available else None,
            "durationText": _fmt_hours(train_duration * 60) if train_available else "-",
            "steps": train_steps,
            "returnPlan": train_return,
            "bookingLink": "https://eticket.railway.gov.bd/",
            "tips": (
                [
                    f"Book e-tickets early at eticket.railway.gov.bd; seats fill fast on weekends.",
                    f"Reach {origin_rail} 30–40 minutes before departure.",
                    train_note,
                ]
                if train_available
                else [train_note]
            ),
        }
    )

    # --------------------------------------------------------------- FLIGHT
    flight_available = bool(origin_air and dest_air and distance >= 150)
    flight_per_person = max(3000, int(distance * 12))
    flight_hours = 1.0
    flight_local_origin = int((area_guide or {}).get("airCost") or 450)
    flight_local_minutes = int((area_guide or {}).get("airMinutes") or 45)
    flight_local_dest = 300
    flight_group_main = flight_per_person * people
    flight_one_way_total = flight_group_main + (flight_local_origin + flight_local_dest) * people
    if flight_available:
        flight_steps = [
            {
                "title": f"Start: {start_label} → {origin_air}",
                "detail": f"Take a taxi, ride-share or airport bus from {start_label} to {origin_air}. Leave about 3 hours before your flight time for check-in and security.",
                "cost": flight_local_origin * people,
                "duration": _fmt_hours(flight_local_minutes),
            },
            {
                "title": f"Flight: {origin_air} → {dest_air}",
                "detail": f"Fly from {origin_air} to {dest_air} ({origin_name} → {dest_name}). Airlines on domestic routes include {_AIRLINE_NAMES}. About ৳{flight_per_person} per person one way in economy. Flight time is about 1 hour.",
                "cost": flight_group_main,
                "duration": "about 1 h (plus 2 h airport time)",
            },
            {
                "title": f"Arrive: {dest_air} → your hotel / first spot",
                "detail": f"Get down at {dest_air}. Take a CNG, taxi or ride-share to your hotel or first sight (about 20–40 minutes, ৳200–400).",
                "cost": flight_local_dest * people,
                "duration": "20–40 min",
            },
        ]
        flight_note = "Book on the airline website or a trusted ticket site. Fares change fast, so compare a few days."
        flight_return = f"Return: take a taxi/CNG from your hotel or last sight to {dest_air}, fly back to {origin_air}, then take a taxi/ride-share to {start_label}."
    else:
        if distance < 150:
            reason = f"{origin_name} and {dest_name} are close ({int(distance)} km), so a flight is not practical."
        else:
            missing = []
            if not origin_air:
                missing.append(f"no airport in {origin_name}")
            if not dest_air:
                missing.append(f"no airport in {dest_name}")
            reason = f"Flight is not available because there is {' and '.join(missing) or 'no airport on this route'}."
        flight_steps = [
            {
                "title": "Flight is not available for this route",
                "detail": f"{reason} Use the bus or train option instead.",
                "cost": 0,
                "duration": "-",
            }
        ]
        flight_note = reason
        flight_return = ""

    routes.append(
        {
            "mode": "Flight",
            "title": f"Flight: {start_label} → {dest_name}",
            "available": flight_available,
            "summary": (
                f"Fastest option. About ৳{flight_per_person} per person one way, plus airport transfers."
                if flight_available
                else "No flight on this route. See the note below."
            ),
            "perPersonOneWay": flight_per_person if flight_available else 0,
            "oneWayCost": flight_one_way_total if flight_available else 0,
            "totalCost": flight_one_way_total * 2 if flight_available else 0,
            "durationHours": flight_hours if flight_available else None,
            "durationText": "about 1 h flight" if flight_available else "-",
            "steps": flight_steps,
            "returnPlan": flight_return,
            "bookingLink": "https://www.shohoz.com/air-tickets",
            "tips": (
                [
                    flight_note,
                    "Carry your NID and print or save the ticket.",
                    "Reach the airport at least 2 hours before departure.",
                ]
                if flight_available
                else [flight_note]
            ),
        }
    )

    return routes


def routes_to_text(routes: list[dict[str, Any]]) -> str:
    """Plain-text version of the routes for AI prompts."""
    lines: list[str] = []
    for r in routes:
        status = "AVAILABLE" if r.get("available") else "NOT AVAILABLE"
        lines.append(f"[{r['mode']}] {status} - {r.get('title', '')}")
        lines.append(f"  Summary: {r.get('summary', '')}")
        if r.get("available"):
            lines.append(
                f"  One-way total for 1 traveller (solo): ৳{r.get('oneWayCost')}; "
                f"round trip: ৳{r.get('totalCost')}; duration: {r.get('durationText')}"
            )
            for idx, step in enumerate(r.get("steps", []), 1):
                lines.append(f"  Step {idx}: {step.get('title')} - {step.get('detail')} (cost ৳{step.get('cost')})")
            if r.get("returnPlan"):
                lines.append(f"  Return: {r.get('returnPlan')}")
        lines.append("")
    return "\n".join(lines)
