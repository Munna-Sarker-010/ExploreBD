"""Hand-picked iconic spots per category for popularity ranking."""

TOP_BY_CATEGORY = {
    "hill": [
        "Nilgiri", "Sajek Valley", "Tajingdong", "Tazing Dong", "Keokradong",
        "Chimbuk Hill", "Nilachal Tourist Center", "Alutila Cave", "Jaflong",
        "Bichanakandi", "Bisnakandi", "Shoilo Propat", "Sitakunda Chandranath Temple",
    ],
    "beach": [
        "Cox's Bazar Sea Beach", "Inani Beach", "Kuakata Sea Beach", "Kuakata",
        "Laboni Beach", "Himchari Sea Beach", "Patenga Beach", "Patenga Sea Beach",
        "Teknaf Beach", "Teknaf Sea Beach/টেকনাফ সী বিচ", "Marine Drive", "Kolatoli Beach",
        "Sugondha Sea Beach", "Saint Martin's Island",
    ],
    "waterfall": [
        "Nafakhum Waterfall", "Amiakhum Waterfall", "Madhabkunda Waterfall",
        "Hum Hum Waterfall", "Pangthumai Waterfall", "Jadipai Waterfall",
        "Shuvolong Waterfall", "Rijuk Waterfall", "Khoiyachara Waterfalls",
        "Suptadhara Waterfall", "Sohosrodhara Waterfall", "Shoilo Propat Waterfall",
        "Richhang Waterfall", "Hazachora Waterfalls - Katal Twisa Waterfalls",
    ],
    "forest": [
        "The Sundarbans (Bangladesh)", "Sundarbans", "Sundarban Mangrove Forest",
        "Sundarbans (Satkhira Range)", "Koyra (Sundarbans Gateway)", "Ratargul Swamp Forest",
        "Lawachara National Park", "Satchari National Park", "Nijhum Dwip",
        "Rema-Kalenga Wildlife Sanctuary", "Bhawal National Park", "Sundarbans in Satkhira District",
    ],
    "tea": [
        "Sreemangal Tea Gardens", "Tea Garden Sreemangal", "Tetulia Tea Garden",
        "Tetulia Tea State", "Ramgarh Tea Estate", "Moynaguri Tea Estate",
    ],
    "island": [
        "Saint Martin's Island", "Nijhum Dwip", "Sonadia Island", "Kutubdia Island",
        "Hatiya Island", "Manpura Island", "Monpura Island", "Bhasan Char",
    ],
    "lake": [
        "Ratargul Swamp Forest", "Madhabpur Lake", "Madhobpur Lake", "Boga Lake",
        "Baikka Beel", "Kaptai National Park", "Hakaluki Haor",
    ],
    "religious": [
        "Sixty Dome Mosque (Shat Gombuj Mosque)", "Kantanagar Temple (Kantaji Temple)",
        "Buddha Dhatu Jadi (Golden Temple)", "Sitakunda Chandranath Temple",
        "Dhakeshwari Temple", "Star Mosque", "Somapura Mahavihara (Paharpur)",
        "Mausoleum of Khan Jahan Ali", "Hazrat Shahjalal Mazar", "Shah Paran Mazar",
    ],
    "history": [
        "Ahsan Manzil", "Lalbagh Fort", "Somapura Mahavihara (Paharpur)",
        "Mahasthangarh", "Sixty Dome Mosque (Shat Gombuj Mosque)",
        "Kantanagar Temple (Kantaji Temple)", "Sonargaon", "Panam City",
        "Panam City (Panam Nagar)", "Curzon Hall", "Hardinge Bridge",
        "Bangabandhu Bridge (Jamuna Bridge)",
    ],
    "nature": [
        "Lawachara National Park", "Satchari National Park", "Ratargul Swamp Forest",
        "Nijhum Dwip", "Rema-Kalenga Wildlife Sanctuary", "Bhawal National Park",
        "Sundarbans (Satkhira Range)", "Hakaluki Haor", "Baikka Beel",
    ],
    "park": [
        "Foy's Lake", "Himchari National Park", "Lawachara National Park",
        "Bhawal National Park", "Ramsagar National Park", "Satchari National Park",
        "Baldha Garden", "Fantasy Kingdom", "Nandan Park", "Sundarbans (Satkhira Range)",
    ],
    "adventure": [
        "Marine Drive", "Nafakhum Waterfall", "Alutila Cave", "Bichanakandi",
        "Bisnakandi", "Mairung Valley \"মাইরুং ভ্যালি \"", "baklai Para Valley",
    ],
}


def top_index(name, tag):
    lst = TOP_BY_CATEGORY.get(tag) or []
    try:
        return lst.index(name)
    except ValueError:
        return None
