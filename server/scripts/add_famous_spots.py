import json, re

ROOT = __import__('pathlib').Path(__file__).resolve().parents[1]
DATASET = ROOT / "app" / "data" / "bd_dataset.json"

d = json.loads(DATASET.read_text(encoding="utf-8"))
places = d["places"]
existing = {p["name"].lower() for p in places}
existing_slugs = {p.get("slug") for p in places}

def slugify(s):
    s = s.lower().replace("'", "")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s

famous = [
 ("Lalbagh Fort", "Dhaka", "Dhaka", "Lalbagh", "Lalbagh Fort is a 17th-century Mughal fort in Dhaka, Bangladesh, and a major historical attraction."),
 ("Ahsan Manzil", "Dhaka", "Dhaka", "Kotwali", "Ahsan Manzil is the former residential palace of the Nawab of Dhaka, now a museum."),
 ("Sonargaon", "Narayanganj", "Dhaka", "Sonargaon", "Sonargaon is the old capital of Bengal and a historic tourist destination."),
 ("Panam City", "Narayanganj", "Dhaka", "Sonargaon", "Panam City is a historic abandoned city with colonial-era buildings near Sonargaon."),
 ("Hatirjheel", "Dhaka", "Dhaka", "Tejgaon", "Hatirjheel is a large urban lake and recreation area in Dhaka."),
 ("Baldha Garden", "Dhaka", "Dhaka", "Wari", "Baldha Garden is a botanical garden in old Dhaka."),
 ("Dhakeshwari Temple", "Dhaka", "Dhaka", "Lalbagh", "Dhakeshwari Temple is the national temple of Bangladesh in Dhaka."),
 ("Star Mosque", "Dhaka", "Dhaka", "Armanitola", "Star Mosque is a Mughal-era mosque in old Dhaka, decorated with star motifs."),
 ("Curzon Hall", "Dhaka", "Dhaka", "Shahbag", "Curzon Hall is a historic building on the University of Dhaka campus."),
 ("Suhrawardy Udyan", "Dhaka", "Dhaka", "Shahbag", "Suhrawardy Udyan is a historic park in Dhaka, site of the 1971 surrender."),
 ("Liberation War Museum", "Dhaka", "Dhaka", "Agargaon", "The Liberation War Museum documents the 1971 Bangladesh Liberation War."),
 ("National Museum", "Dhaka", "Dhaka", "Shahbag", "The National Museum of Bangladesh in Dhaka displays art and history."),
 ("Dhaka Zoo", "Dhaka", "Dhaka", "Mirpur", "Dhaka Zoo is the national zoo of Bangladesh in Mirpur."),
 ("Fantasy Kingdom", "Dhaka", "Dhaka", "Ashulia", "Fantasy Kingdom is a popular amusement park near Dhaka."),
 ("Nandan Park", "Dhaka", "Dhaka", "Savar", "Nandan Park is a popular amusement park in Savar."),
 ("Bhawal National Park", "Gazipur", "Dhaka", "Sreepur", "Bhawal National Park is a sal forest and picnic spot near Dhaka."),
 ("Foy's Lake", "Chattogram", "Chattogram", "Pahartali", "Foy's Lake is a man-made lake and amusement park in Chattogram."),
 ("Patenga Beach", "Chattogram", "Chattogram", "Patenga", "Patenga Beach is a popular beach in Chattogram city."),
 ("Batali Hill", "Chattogram", "Chattogram", "Chittagong", "Batali Hill is the highest hill in Chattogram city with a viewpoint."),
 ("Sitakunda Eco Park", "Chattogram", "Chattogram", "Sitakunda", "Sitakunda Eco Park has waterfalls, caves, and forest trails."),
 ("Chandranath Temple", "Chattogram", "Chattogram", "Sitakunda", "Chandranath Temple is a Hindu temple on top of Chandranath Hill."),
 ("Inani Beach", "Cox's Bazar", "Chattogram", "Ukhia", "Inani Beach is a coral beach south of Cox's Bazar."),
 ("Himchari", "Cox's Bazar", "Chattogram", "Ramu", "Himchari National Park has hills, waterfalls, and sea views."),
 ("Kolatoli Beach", "Cox's Bazar", "Chattogram", "Cox's Bazar Sadar", "Kolatoli Beach is a popular beach in Cox's Bazar."),
 ("Laboni Beach", "Cox's Bazar", "Chattogram", "Cox's Bazar Sadar", "Laboni Beach is the main beach in Cox's Bazar."),
 ("Marine Drive", "Cox's Bazar", "Chattogram", "Cox's Bazar Sadar", "Marine Drive is a scenic road along the Cox's Bazar coast."),
 ("Kuakata Sea Beach", "Patuakhali", "Barishal", "Kuakata", "Kuakata Sea Beach is the only beach in Bangladesh where both sunrise and sunset are visible."),
 ("Durga Sagar", "Barishal", "Barishal", "Barishal Sadar", "Durga Sagar is a large pond and picnic spot in Barishal."),
 ("Guthia Mosque", "Barishal", "Barishal", "Uzirpur", "Guthia Mosque is a large modern mosque in Barishal."),
 ("Floating Guava Market", "Pirojpur", "Barishal", "Nazirpur", "The floating guava market at Bhimruli is a popular tourist attraction."),
 ("Sundarbans", "Khulna", "Khulna", "Sharankhola", "The Sundarbans is the largest mangrove forest in the world and a UNESCO World Heritage site."),
 ("Sixty Dome Mosque", "Bagerhat", "Khulna", "Bagerhat Sadar", "The Sixty Dome Mosque is a 15th-century mosque and UNESCO World Heritage site."),
 ("Khan Jahan Ali Mazar", "Bagerhat", "Khulna", "Bagerhat Sadar", "The mazar of Khan Jahan Ali is a historic site in Bagerhat."),
 ("Paharpur", "Naogaon", "Rajshahi", "Badalgachhi", "Somapura Mahavihara at Paharpur is a Buddhist monastery and UNESCO World Heritage site."),
 ("Mahasthangarh", "Bogura", "Rajshahi", "Shibganj", "Mahasthangarh is the earliest urban archaeological site in Bangladesh."),
 ("Kantanagar Temple", "Dinajpur", "Rangpur", "Kaharole", "Kantanagar Temple is a terracotta Hindu temple in Dinajpur."),
 ("Tajhat Palace", "Rangpur", "Rangpur", "Rangpur Sadar", "Tajhat Palace is a historic palace in Rangpur, now a museum."),
 ("Ramsagar", "Dinajpur", "Rangpur", "Dinajpur Sadar", "Ramsagar is a large man-made lake in Dinajpur."),
 ("Jaflong", "Sylhet", "Sylhet", "Gowainghat", "Jaflong is a scenic spot with hills, river, and stone collection."),
 ("Ratargul Swamp Forest", "Sylhet", "Sylhet", "Gowainghat", "Ratargul is the only freshwater swamp forest in Bangladesh."),
 ("Bisnakandi", "Sylhet", "Sylhet", "Gowainghat", "Bisnakandi is a scenic spot with hills and clear water."),
 ("Pangthumai Waterfall", "Sylhet", "Sylhet", "Gowainghat", "Pangthumai is a beautiful waterfall near the Bangladesh-India border."),
 ("Lalakhal", "Sylhet", "Sylhet", "Jaintiapur", "Lalakhal is a scenic river with emerald-green water."),
 ("Madhabkunda Waterfall", "Moulvibazar", "Sylhet", "Barlekha", "Madhabkunda is the largest waterfall in Bangladesh."),
 ("Lawachara National Park", "Moulvibazar", "Sylhet", "Kamalganj", "Lawachara is a national park with tropical forest and wildlife."),
 ("Sreemangal Tea Gardens", "Moulvibazar", "Sylhet", "Sreemangal", "Sreemangal is the tea capital of Bangladesh."),
 ("Baikka Beel", "Moulvibazar", "Sylhet", "Hailakandi", "Baikka Beel is a wetland sanctuary for birds."),
 ("Shah Jalal Mazar", "Sylhet", "Sylhet", "Sylhet Sadar", "The mazar of Hazrat Shah Jalal is a major pilgrimage site in Sylhet."),
 ("Shah Paran Mazar", "Sylhet", "Sylhet", "Sylhet Sadar", "The mazar of Hazrat Shah Paran is a pilgrimage site near Sylhet."),
 ("Sajek Valley", "Rangamati", "Chattogram", "Baghaichhari", "Sajek Valley is a scenic hill station in the Chittagong Hill Tracts."),
 ("Nilgiri", "Bandarban", "Chattogram", "Bandarban Sadar", "Nilgiri is a hill resort in Bandarban with panoramic views."),
 ("Chimbuk Hill", "Bandarban", "Chattogram", "Bandarban Sadar", "Chimbuk Hill is one of the highest peaks in Bangladesh."),
 ("Tajingdong", "Bandarban", "Chattogram", "Ruma", "Tajingdong is the highest peak in Bangladesh."),
 ("Nafakhum Waterfall", "Bandarban", "Chattogram", "Thanchi", "Nafakhum is a large waterfall in Bandarban."),
 ("Boga Lake", "Bandarban", "Chattogram", "Ruma", "Boga Lake is a high-altitude lake in Bandarban."),
 ("Shuvolong Waterfall", "Rangamati", "Chattogram", "Barkal", "Shuvolong is a scenic waterfall in Rangamati."),
 ("Kaptai Lake", "Rangamati", "Chattogram", "Kaptai", "Kaptai Lake is the largest artificial lake in Bangladesh."),
 ("Rangamati Hanging Bridge", "Rangamati", "Chattogram", "Rangamati Sadar", "The hanging bridge is an iconic landmark in Rangamati."),
 ("Kuakata", "Patuakhali", "Barishal", "Kuakata", "Kuakata is a beach where both sunrise and sunset are visible."),
 ("Modhupur National Park", "Tangail", "Dhaka", "Modhupur", "Modhupur National Park is a sal forest and eco-park."),
 ("Madhupur", "Tangail", "Dhaka", "Madhupur", "Madhupur is known for its sal forest and indigenous Garo culture."),
 ("Somapura Mahavihara", "Naogaon", "Rajshahi", "Badalgachhi", "Somapura Mahavihara is a Buddhist monastery and UNESCO site."),
 ("Varendra Research Museum", "Rajshahi", "Rajshahi", "Rajshahi Sadar", "Varendra Research Museum is the oldest museum in Bangladesh."),
 ("Barendra Museum", "Rajshahi", "Rajshahi", "Rajshahi Sadar", "Barendra Museum displays archaeological and historical artifacts."),
 ("Puthia Temple Complex", "Rajshahi", "Rajshahi", "Puthia", "Puthia has a cluster of historic Hindu temples."),
 ("Bagha Mosque", "Rajshahi", "Rajshahi", "Bagha", "Bagha Mosque is a historic mosque in Rajshahi."),
 ("Uttara Ganabhaban", "Natore", "Rajshahi", "Natore Sadar", "Uttara Ganabhaban is a historic palace in Natore."),
 ("Chalan Beel", "Natore", "Rajshahi", "Singra", "Chalan Beel is the largest wetland in Bangladesh."),
 ("Vinnya Jagat", "Rangpur", "Rangpur", "Rangpur Sadar", "Vinnya Jagat is a theme park in Rangpur."),
 ("Tajhat Palace Museum", "Rangpur", "Rangpur", "Rangpur Sadar", "Tajhat Palace is a historic palace and museum in Rangpur."),
 ("Kantajew Temple", "Dinajpur", "Rangpur", "Kaharole", "Kantanagar Temple is a terracotta Hindu temple."),
 ("Ramsagar National Park", "Dinajpur", "Rangpur", "Dinajpur Sadar", "Ramsagar is a large man-made lake and park."),
 ("Tea Garden Sreemangal", "Moulvibazar", "Sylhet", "Sreemangal", "Sreemangal is the tea capital of Bangladesh."),
 ("Jaflong Zero Point", "Sylhet", "Sylhet", "Gowainghat", "Jaflong Zero Point is a scenic border spot."),
 ("Bichanakandi", "Sylhet", "Sylhet", "Gowainghat", "Bichanakandi is a scenic spot with hills and water."),
 ("Hum Hum Waterfall", "Moulvibazar", "Sylhet", "Kamalganj", "Hum Hum is a waterfall in the Lawachara forest."),
 ("Baikka Beel", "Moulvibazar", "Sylhet", "Hailakandi", "Baikka Beel is a wetland sanctuary for migratory birds."),
 ("Shahi Eidgah", "Sylhet", "Sylhet", "Sylhet Sadar", "Shahi Eidgah is a historic open-air prayer ground in Sylhet."),
 ("Osmani Museum", "Sylhet", "Sylhet", "Sylhet Sadar", "Osmani Museum is dedicated to General M. A. G. Osmani."),
 ("Jaflong", "Sylhet", "Sylhet", "Gowainghat", "Jaflong is a scenic spot with hills, river, and stone collection."),
]

added = 0
for name, district, division, upazila, summary in famous:
    if name.lower() in existing:
        continue
    base = slugify(name)
    slug = base
    if slug in existing_slugs:
        slug = f"{base}-{slugify(district)}"
    existing_slugs.add(slug)
    existing.add(name.lower())
    places.append({
        "name": name,
        "district": district,
        "division": division,
        "summary": summary,
        "history": summary,
        "bestTime": "November to March",
        "howToGo": f"By bus to {district}. From the district town, take a local bus, CNG or rickshaw to the spot.",
        "sourceUrl": None,
        "sourceName": None,
        "upazila": upazila,
        "latitude": None,
        "longitude": None,
        "image": None,
        "imageCredit": None,
        "imageLicense": None,
        "imagePage": None,
        "slug": slug,
        "category": "Tourist attraction",
        "tags": [],
    })
    for dd in d["districts"]:
        if dd["name"] == district:
            if name not in dd["places"]:
                dd["places"].append(name)
            if upazila and upazila not in (dd.get("upazilas") or []):
                dd.setdefault("upazilas", []).append(upazila)
    added += 1

d["places"] = places
DATASET.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"Added {added} famous spots. Total places: {len(places)}")
