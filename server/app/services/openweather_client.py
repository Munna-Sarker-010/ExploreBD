from __future__ import annotations

import httpx
from datetime import date, datetime, timedelta, timezone

from ..core.config import settings


def _extract_first_city_name(location: str) -> str:
    # Try to use the first token as a quick fallback for OpenWeather's "q" param.
    return location.split(",")[0].strip()


def _parse_date(value: str) -> date | None:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except Exception:
        return None


async def get_weather_insights(destination: str, start_date: str, end_date: str) -> str:
    if not settings.OPENWEATHER_API_KEY:
        return ""

    city = _extract_first_city_name(destination)
    parts = [p.strip() for p in destination.split(",") if p.strip() and "bangladesh" not in p.lower()]
    if not parts:
        parts = [city] if city else []
    start = _parse_date(start_date)
    end = _parse_date(end_date)
    if not parts or start is None or end is None or end < start:
        return ""

    # Strict rule: never use historical data. Only future dates within the
    # 5-day forecast window are allowed.
    today = datetime.now(timezone.utc).date()
    if start < today:
        return ""
    if (start - today).days > 4 or (end - today).days > 4:
        return ""

    url = "https://api.openweathermap.org/data/2.5/forecast"
    data = None
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            for q_part in parts:
                params = {"q": f"{q_part},BD", "appid": settings.OPENWEATHER_API_KEY, "units": "metric"}
                r = await client.get(url, params=params)
                if r.status_code == 200:
                    data = r.json()
                    break

        if not data:
            return ""
        # Group forecast entries by date.
        by_date: dict[str, list[dict]] = {}
        for entry in data.get("list", []):
            txt = entry.get("dt_txt", "")
            dstr = txt.split(" ")[0] if txt else ""
            if not dstr:
                continue
            by_date.setdefault(dstr, []).append(entry)

        days_in_range = []
        d = start
        while d <= end:
            days_in_range.append(d)
            d = d + timedelta(days=1)

        lines = [f"Weather for {destination} (traveling {start_date} to {end_date}):"]
        matched_any = False
        for day in days_in_range:
            dstr = day.isoformat()
            entries = by_date.get(dstr, [])
            if not entries:
                continue
            matched_any = True
            temps = [e.get("main", {}).get("temp") for e in entries if e.get("main", {}).get("temp") is not None]
            mins = [e.get("main", {}).get("temp_min") for e in entries if e.get("main", {}).get("temp_min") is not None]
            maxs = [e.get("main", {}).get("temp_max") for e in entries if e.get("main", {}).get("temp_max") is not None]
            hums = [e.get("main", {}).get("humidity") for e in entries if e.get("main", {}).get("humidity") is not None]
            descs = [e.get("weather", [{}])[0].get("description", "") for e in entries]
            # dominant description by frequency
            from collections import Counter
            dom = Counter(descs).most_common(1)[0][0] if descs else ""
            tmin = min(mins) if mins else (min(temps) if temps else None)
            tmax = max(maxs) if maxs else (max(temps) if temps else None)
            hum = round(sum(hums) / len(hums)) if hums else None
            parts = [f"{day.isoformat()}: {dom.capitalize() if dom else 'N/A'}."]
            if tmin is not None and tmax is not None:
                parts.append(f"Temp {round(tmin)}–{round(tmax)}°C.")
            if hum is not None:
                parts.append(f"Humidity {hum}%.")
            lines.append(" ".join(parts))

        if not matched_any:
            return ""
        lines.append("Plan for comfort: bring appropriate layers and water-resistant items if needed.")
        return "\n".join(lines)
    except Exception:
        return ""
