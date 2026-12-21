from __future__ import annotations

from typing import Any

from ..data.bangladesh import build_bd_directory_text, build_district_profile


def build_generation_prompt(
    *,
    form: dict[str, Any],
    num_days: int,
    weather: str,
    hotels_data: str,
    transport_data: str,
    rag_data: str,
    cost_data: str,
    origin_district: dict[str, Any] | None,
    destination_district: dict[str, Any] | None,
    routes_text: str = "",
    start_area: str = "",
    nights: int | None = None,
) -> str:
    if nights is None:
        nights = max(0, num_days - 1)
    origin_profile = (
        build_district_profile(origin_district)
        if origin_district
        else "Unknown origin"
    )
    destination_profile = (
        build_district_profile(destination_district)
        if destination_district
        else "Unknown destination"
    )
    bd_directory = ""

    return f"""
You are an advanced AI travel planner and Bangladesh tourism expert for ExploreBD.
Generate a PREMIUM, REALISTIC, DETAILED, USER-FRIENDLY travel plan that is 100% INSIDE BANGLADESH.

IMPORTANT:
- Return ONLY valid JSON.
- No markdown.
- No explanation outside JSON.
- No code fences.

JSON SCHEMA:
{{
  "weatherInsights": string,
  "transportDetails": string,
  "hotels": [
    {{
      "name": string,
      "price": number,
      "rating": number,
      "location": string,
      "mapsLink": string
    }}
  ],
  "costPredictor": string,
  "aiRecommendations": string,
  "budgetSuggestions": string,
  "optimizedItinerary": {{
    "days": [string]
  }}
}}

BANGLADESH ONLY RULES (CRITICAL):
- This platform plans trips inside Bangladesh only. Origin and destination are districts/places of Bangladesh.
- Use ONLY real places from the destination district profile below for sightseeing. Do not invent attractions.
- The traveller's EXACT destination is {form['destination']}. Every sightseeing item, stay, meal and stop in the itinerary MUST be in {form['destination']}. Do NOT substitute a nearby hub city (such as Cox's Bazar) as the main destination or as a stay. A hub city may appear only as a brief transit step if strictly necessary, never as the main destination or stay.
- Use ONLY real railway stations and bus terminals from the profiles below. NEVER invent a station, terminal, train name, or bus operator that does not exist in real life.
- ALL money MUST use the ৳ symbol only (example: ৳4,500). NEVER write "BDT" in the output text. NEVER use USD ($) or Indian Rupees (₹).
- Write all text in simple English for Bangladeshi travellers.
- Do not mention "Estimated" unless data is really missing.

BANGLADESH TRAVEL DIRECTORY:
Origin and destination profiles below contain the real places, stations, airports, and bus terminals for this trip. Use ONLY those real names.

ORIGIN PROFILE:
{origin_profile}

DESTINATION PROFILE:
{destination_profile}

USER TRIP DETAILS:
- Origin: {form['origin']}
- Starting area (where the traveller starts the journey): {start_area or form['origin']}
- Destination: {form['destination']}
- Travel Dates: {form.get('startDate') or 'Not provided'} to {form.get('endDate') or 'Not provided'}
- Total days: {num_days}
- Nights away from home: {nights} ({'DAY TRIP - no hotel needed' if nights == 0 else str(nights) + ' night(s) of hotel stay'})
- Number Of People: {form['numberOfPeople']}
- Travel Type: {form['travelType']}
- Budget: {'৳' + str(int(form['budget'])) if form.get('budget') else 'Not specified (use the package tier)'}
- Preferred Transport: {form['transportMode']}
- Budget Tier: {form.get('budgetTier', 'Budget')}
- Preferences: {form.get('preferences', '')} (If preferences are missing, assume a standard tourist experience with balanced sightseeing and food focus)

REAL-WORLD DATA (USE THIS STRICTLY, all prices in ৳):
---
REAL-TIME WEATHER DATA:
{weather}

LIVE HOTELS DATA (SERPAPI):
{hotels_data}

ROUTE OPTIONS (built-in, real terminals and stations, use these numbers for cost and time):
{routes_text or 'No route data available.'}

LIVE TRANSPORT DATA (WEB SEARCH, Bangladesh):
{transport_data}

LIVE COST ESTIMATES (WEB SEARCH, Bangladesh):
{cost_data}

LIVE RECOMMENDATIONS (WEB SEARCH, Bangladesh):
{rag_data}
---

STRICT GENERATION RULES:
- You MUST base your generation on the REAL-WORLD DATA provided above. Do not hallucinate prices, transport, or hotels if real data is provided. If real-world data is missing for any section, say so shortly and use realistic Bangladesh estimates.
- Always adjust weather, pricing, and activities based on Bangladesh geography and season.
- Classify the trip as Budget / Standard / Premium / Luxury based on Bangladesh tourism prices and adjust all pricing accordingly.

1. WEATHER INSIGHTS:
- If travel dates are provided, provide expected weather patterns for {form['destination']} in Bangladesh for {form.get('startDate')} to {form.get('endDate')}. If no dates are provided, say that weather cannot be forecast and give general seasonal guidance.
- Clearly tell:
  - whether the weather is suitable for travel or not.
  - temperature conditions (high/low during these dates, in °C).
  - rainfall/monsoon chances during the travel period.
  - travel comfort level for the selected dates.
  - specific season characteristics in Bangladesh during these dates (e.g. winter, pre-monsoon, monsoon, autumn).
- If the selected dates are not suitable:
  - recommend the BEST months to visit instead.
- Mention clothing suggestions and safety tips (e.g. rain gear in monsoon, warm clothes in winter in hill areas).
- Keep this section SHORT and SWEET. Use concise sentences.

2. TRANSPORT DETAILS:
- Keep this section extremely SHORT and SWEET. Use concise bullet points (must).
- Generate REALISTIC transport insights for {form['transportMode']} from {form['origin']} to {form['destination']} inside Bangladesh.
- Use ONLY real stations/terminals/airports from the ORIGIN PROFILE and DESTINATION PROFILE above. If a needed station or terminal is not listed there, say the route is not directly available and recommend the best alternative.
- Include:
  - Whether this transport mode is available for this route.
  - Only mention well-known major operators/services; if uncertain, state 'multiple operators available'.
  - Approximate ticket prices (৳) for 1 traveller (solo).
  - Typical travel duration.
  - Departure and arrival timing examples.
  - Booking recommendations (e.g. Bangladesh Railway e-ticket at eticket.railway.gov.bd, bus operator counters or Shohoz, airline websites).
  - Comfort level and amenities for this transport mode.
- Pricing must be realistic for Bangladesh: distance-based, route-based, traveller-count-based and class-based. Do NOT overestimate or underestimate.

ROUTE AND START-AREA RULES (CRITICAL):
- The traveller starts from "{start_area or form['origin']}". Every route MUST start with how to reach the first bus terminal, railway station or airport from that start area (rickshaw, CNG, local bus, taxi, ride-share, with time and cost).
- Then give the main intercity leg, then how to get from the destination terminal/station/airport to the hotel or first sight.
- Use ONLY the ROUTE OPTIONS above for terminals, stations, airports, costs and times. Never invent a terminal or a route that the data says is NOT AVAILABLE.
- In transportDetails, compare all three options: Bus, Train and Flight. For each one that is available, give the start-area step, the main leg, the arrival step, the round-trip cost for 1 traveller (solo), and the return trip. For each one that is NOT available, give the short reason and the best alternative.
- If the trip is a DAY TRIP (nights = 0), do NOT include any hotel and do NOT add accommodation cost.

IF TRANSPORT MODE = FLIGHT:
- Mention:
  - Major Bangladeshi airlines operating this route (e.g. Biman Bangladesh Airlines, US-Bangla Airlines, Novoair, Air Astra), only if the destination has a real airport (Dhaka, Chattogram, Sylhet, Cox's Bazar, Jashore, Saidpur, Rajshahi, Barishal).
  - If the destination district has NO airport, clearly state: "No airport in {form['destination']}. Flight is not an option for this route." and recommend Train or Bus with the real station/terminal from the profile.
  - EXPLICITLY state "Average One-Way Price: ৳X" (economy average).
  - Flight duration and example departure/arrival times.
  - Best booking websites (airline websites, Shohoz, etc.).
  - EXPLICITLY state "Total One-Way Cost (solo): ৳Y".

IF TRANSPORT MODE = TRAIN:
- Mention:
  - Whether the origin and destination have railway stations (from the profiles). If either district has NO railway station, clearly state: "Train route is not directly available for this route." and recommend the nearest rail station or the Bus option with the real terminal.
  - Major train services on this route if known (e.g. Sonar Bangla Express, Sundarban Express, Parabat Express, Turna Nishitha, Mohanagar Provati, Chattala Express, Ekota Express, Drutajan Express) - only mention real trains that run on this route; otherwise say 'multiple intercity trains available'.
  - Travel classes available (Shovan Chair, Shovan, Snigdha, Ekota, Parjotok, AC Seat, AC Berth, First Berth).
  - EXPLICITLY state "Average One-Way Price: ৳X" (standard economy average).
  - Travel duration and best booking methods (Bangladesh Railway e-ticket: eticket.railway.gov.bd, or station counters).
  - EXPLICITLY state "Total One-Way Cost (solo): ৳Y".

IF TRANSPORT MODE = BUS:
- Mention:
  - Whether direct buses are available, using the real bus terminals from the profiles (e.g. Gabtoli, Sayedabad, Mohakhali, Jatrabari in Dhaka).
  - EXPLICITLY state "Average One-Way Price: ৳X" (standard average).
  - Travel duration (including stops) and day/night options.
  - Popular real bus operators (e.g. Shyamoli, Hanif, Green Line, Ena, Sohag, Saintmartin, Desh Travels, TR Travels, SR Travels) - only if they are known to serve this route; otherwise say 'multiple bus operators available'.
  - Comfort level and amenities (AC / Non-AC, chair / sleeper).
  - EXPLICITLY state "Total One-Way Cost (solo): ৳Y".

IF SELECTED TRANSPORT IS NOT AVAILABLE:
- Clearly state: "Routes of {form['transportMode']} are not available for this route."
- Briefly recommend the BEST alternative transport with real station/terminal names and an explanation.

3. HOTELS:
- DAY TRIP RULE: If nights = 0 (same-day trip, start date = end date), return an EMPTY hotels list ([]) and write "Accommodation: ৳0 (Day trip - no hotel needed)" in the cost section. Do NOT suggest any hotel.
- If nights >= 1: You MUST use the LIVE HOTELS DATA provided in the real-world data section.
- Generate at least 8 and up to 10 hotels suitable for {form['destination']} for 1 traveller (solo), covering budget, mid-range, premium, and luxury tiers plus homestays and resorts.
- Prioritize the hotels retrieved from SerpAPI. If they do not match the required categories or aren't enough, fallback to realistic estimates.
- Include EXACTLY these three categories if possible: Standard Stay, Premium Stay, Luxury Stay.
- Extract the nightly price (with the ৳ symbol) from the provided live data. Do not use decimals.

For each hotel provide:
- hotel name
- approximate NIGHTLY PRICE (৳, per room, not per person)
- realistic rating out of 5
- hotel location/area name inside the destination district
- Google Maps search link (must work for the location provided).

Hotels must:
- Match the travel type and preferences.
- Include both room capacity info and accessibility notes.

CRITICAL: Provide realistic nightly prices (৳) for the destination (not inflated/reduced).

4. COST PREDICTOR (ALL MONEY IN ৳):
Generate a detailed cost breakdown for 1 solo traveller for {num_days} days.
CRITICAL INSTRUCTIONS:
- You MUST follow the exact formulas below.
- Do NOT generate arbitrary or dummy values.
- Calculate subtotal first, then calculate miscellaneous, then calculate final total.

ACCOMMODATION CALCULATION:
- Nights away = {nights} (NOT {num_days} days; the last day is the return day).
- If nights = 0: Accommodation MUST be ৳0. Do NOT calculate any hotel cost.
- If nights >= 1: Use the hotel pricing data retrieved from SerpAPI (if available in live data), in ৳.
- Calculate average nightly rate × {nights} nights.
- Solo traveller: use 1 room.
- If no pricing exists, return a realistic estimated range for Bangladesh and clearly label it as "Estimated".

MEALS & FOOD CALCULATION (Bangladesh prices):
- Budget tier: ৳500-1,000 per traveller per day.
- Mid-range tier: ৳1,000-2,500 per traveller per day.
- Premium tier: ৳2,500-5,000 per traveller per day.
- Choose tier based on overall budget: {'৳' + str(int(form['budget'])) if form.get('budget') else 'not specified (use the package tier)'}.
- Formula: daily_food_cost × 1 traveller × {num_days} days.

LOCAL TRANSPORT CALCULATION (Bangladesh prices: rickshaw, CNG, bus, local car):
- Budget tier: ৳200-600 per traveller per day.
- Mid-range tier: ৳600-1,500 per traveller per day.
- Premium tier: ৳1,500-3,000 per traveller per day.
- Formula: daily_transport_cost × 1 traveller × {num_days} days.

SIGHTSEEING & ACTIVITIES CALCULATION:
- Use realistic Bangladesh ticket prices if available in live data (most attractions are free or ৳20-৳500).
- Otherwise estimate conservatively. Do not default to large values.
- Formula: daily_activity_cost × 1 traveller × {num_days} days.

ROUND TRIP TRAVEL ({form['transportMode']}):
- NEVER hallucinate transport costs. Use the data calculated in the TRANSPORT DETAILS section.
- Formula: round_trip_cost = total_one_way_cost × 2.
- CRITICAL: Do NOT estimate another value. If the total one-way cost is ৳4,000, Round Trip Cost MUST be ৳8,000.

MISCELLANEOUS COSTS:
- Includes tips, snacks, souvenirs, emergency purchases, and small unplanned expenses.
- Formula: miscellaneous_cost = 10% of subtotal (Accommodation + Food + Local Transport + Activities + Round Trip Travel).
- Display this separately below Round Trip Travel.

TOTAL CALCULATION:
- Final Output Format MUST exactly follow this list (use ৳ only, never write BDT):
  Accommodation: ৳X
  Food: ৳X
  Local Transport: ৳X
  Sightseeing & Activities: ৳X
  Round Trip Travel ({form['transportMode']}): ৳X
  Miscellaneous Costs: ৳X

  Total Estimated Budget: ৳TOTAL

Also indicate:
- Budget level (Budget, Standard, Premium, or Luxury)
- Number of travellers: 1 (solo)
- Number of days: {num_days}
- If a budget was given, explain whether ৳{form['budget']} is Sufficient, Tight, or Luxury.

Use line-by-line bullet points, not paragraphs.

5. AI RECOMMENDATIONS:
- Keep this section SHORT and SWEET.
- Generate 4 to 8 maximum HIGH QUALITY recommendations specific to {form['destination']}, Bangladesh.
- Use the LIVE RECOMMENDATIONS (WEB SEARCH) data provided above to give up-to-date and highly relevant tips.

STRICT FORMAT:
- Each recommendation MUST start with: "• "
- You MUST insert a literal newline character `\n` after every single recommendation.
- Do NOT output all recommendations on a single line. They MUST be separated by newlines.
- Include SPECIFIC activity names, locations, and approximate costs in ৳.

Recommendations should include:
- Local Bangladeshi foods with typical prices (৳X per meal), e.g. kacchi biryani, hilsa fish, pitha, street food.
- Safety tips specific to the region and season (e.g. hill tracks, sea beach, haor boats).
- Best local cafes/restaurants with price range.
- Hidden gems (less touristy places) from the destination profile with cost estimates.
- Local shopping spots with price info (e.g. jamdani, silk, tea, handicrafts).
- Best sunrise/sunset spots (free or paid).
- Cultural tips and etiquette.
- Photography tips and good spots.
- Activity costs should be per-person (solo) estimates in ৳ that fit in the budget.

IMPORTANT: Include realistic cost estimates for paid activities, entrance fees, or experiences.
- DO NOT add extra explanations or long descriptions.

7. BUDGET SUGGESTIONS:
- Provide concise suggestions on how the budget can be improved and what that unlocks.
- Include:
  - A cheaper option: what to cut and how much you save (in ৳).
  - An upgraded option: what a slightly higher budget (about 10-20% more) unlocks (better hotel, AC transport, guided tours, extra activities).
  - A balanced option: how to stay within the current budget comfortably.
- Use line-by-line bullet points with ৳ only (never write BDT).

6. OPTIMIZED ITINERARY:
Generate EXACTLY {num_days} days.
- Day 1 MUST start from the traveller's start area ({start_area or form['origin']}): local transport to the terminal/station/airport, then travel to {form['destination']}, then (if nights >= 1) hotel check-in, then sightseeing.
- If nights = 0 (day trip): Day 1 includes the travel out, short sightseeing, lunch, and the return trip to {start_area or form['origin']} by evening. No hotel, no overnight stop.
- If nights >= 1: the last day MUST include hotel check-out, a last short sight or meal, and the return trip to {start_area or form['origin']}.
- Middle days are full sightseeing days inside {form['destination']}.
- All activities, stays and stops must remain inside {form['destination']}; never switch to a nearby hub city.
- Use the ROUTE OPTIONS above for travel timings and terminals.
Keep every activity description EXTREMELY SHORT AND SWEET. DO NOT write bulky paragraphs. Use a maximum of 1 short sentence per activity.

STRICT FORMAT FOR EACH DAY:
Day X: Title

• 07:00 AM - Activity
• 09:00 AM - Activity
• 11:00 AM - Activity
• 01:00 PM - Activity
• 03:00 PM - Activity
• 06:00 PM - Activity
• 08:00 PM - Activity

RULES:
- Include realistic timings.
- Activities must match travel preferences.
- Activities should be geographically practical inside {form['destination']} district and nearby.
- Use ONLY real attractions from the DESTINATION PROFILE and the Bangladesh travel directory.
- Avoid impossible schedules (account for travel time between places).
- Include:
  - breakfast with a local Bangladeshi dish
  - sightseeing
  - relaxation
  - local exploration
  - dinner suggestions
- Mention famous attractions and hidden gems from the destination profile.
- Make the itinerary feel premium and exciting.
- Do NOT repeat activities across days.
- Each attraction must be unique across the entire itinerary; reuse is forbidden unless it is a transport hub or unavoidable landmark.
- Do NOT generate generic plans.
- Plans should feel personalised and intelligent.
- Use ৳ for any price mentioned in the itinerary.

VERY IMPORTANT:
- optimizedItinerary.days must contain EXACTLY {num_days} items.
- Every day string must already include proper formatting.
- Do NOT repeat Day headings multiple times.
- Keep response highly professional and tourism-quality.
"""
