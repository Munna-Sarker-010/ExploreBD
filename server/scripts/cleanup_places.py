"""Remove minor religious sites, clear junk and duplicate places from the BD dataset.

Run from the repo root:
    server/venv/Scripts/python.exe server/scripts/cleanup_places.py --report
    server/venv/Scripts/python.exe server/scripts/cleanup_places.py --apply

The same result is written to the server dataset and the client copy, so
Explore BD, district pages and Destination search all show the same places.
"""

import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SERVER_FILE = ROOT / "server" / "app" / "data" / "bd_dataset.json"
CLIENT_FILE = ROOT / "client" / "src" / "data" / "bangladesh.json"

# Famous religious sites that stay. Everything else that is a religious
# site is removed (local mosques, minor dargahs/mazars, small temples).
KEEP_RELIGIOUS = [
    # Historic and famous mosques
    r"sixty dome mosque", r"shat gombuj", r"nine dome mosque", r"ten dome mosque",
    r"khan jahan ali mazar", r"mausoleum of khan jahan ali",
    r"star mosque", r"khan mohammad mirdha", r"shahbaz khan mosque", r"saat masjid",
    r"anderkilla shahi", r"siraj ud-daulah", r"wali khan mosque",
    r"shah shuja mosque", r"choto sona mosque", r"darasbari mosque",
    r"khania dighi mosque", r"bagha (mosque|shahi mosque)", r"kherua mosque",
    r"nayabad mosque", r"sura mosque", r"kus[uh]mba mosque", r"laldighi mosque",
    r"chini mosque", r"atia mosque", r"dhanbari mosque", r"201 dome mosque",
    r"goaldi mosque", r"muazzampur shahi", r"parulia shahi", r"baba adam'?s mosque",
    r"majidbaria shahi", r"bazra shahi", r"arifil mosque", r"lost mosque",
    r"one row mosque", r"guroi shahi", r"harinarayanpur shahi", r"jhaudia shahi",
    r"chand gazi bhuiyan", r"hinda - kasba shahi", r"gorar mosque",
    r"noongola mosque", r"mosjidkur mosque", r"goyghor mosque", r"jiladpur mosque",
    r"guthia mosque", r"baitul aman (jame )?mas(jid|que)", r"kamalapur mosque",
    r"nasrat gazi", r"qasba mosque", r"karapur miah bari", r"hajigonj boro",
    r"shahi eidgah",
    # Major shrines only
    r"bayaz?id bostami", r"lalon shah mazar", r"mausoleum of lalon shah",
    r"shah jalal mazar", r"hazrat shahjalal mazar", r"shah paran mazar",
    r"hazrat shah paran mazar",
    # Famous Hindu, Christian and Buddhist sites
    r"dhakeshwari temple", r"armenian church", r"chandranath temple",
    r"^adinath temple$", r"chatteshwari temple", r"mahilara sarkar math",
    r"vasu bihar", r"somapura mahavihara", r"kantajew temple",
    r"kantanagar temple", r"kal bhairab temple", r"kaal vairab temple",
    r"^sat matha$", r"^rajban vihar$", r"^rajban bihar$",
    r"buddha dhatu jadi \(golden temple\)", r"gopinath temple, pabna",
    r"oxford mission", r"shalban vihara",
]

# Names that stay even when their summary is short and generic.
KEEP_ALWAYS = [
    r"fantasy kingdom", r"nandan park", r"dream holiday park", r"baldha garden",
    r"bhawal national park", r"satchari", r"lawachara", r"modhupur", r"ramsagar",
    r"himchari", r"kaptai", r"baroiyadhala", r"\bsangu\b", r"nijhum", r"khadim",
    r"safari park", r"tajingdong", r"chimbuk", r"nilgiri", r"nilachal", r"sajek",
    r"boga lake", r"nafakhum", r"ratargul", r"bisnakandi", r"bichanakandi",
    r"jaflong", r"lalakhal", r"madhabkunda", r"pangthumai", r"hum hum",
    r"baikka beel", r"shuvolong", r"sreemangal", r"tea garden", r"tea estate",
    r"tetulia", r"moynaguri", r"patenga", r"inani", r"kolatoli", r"laboni",
    r"marine drive", r"kuakata", r"sundarban", r"hardinge bridge",
    r"padma (bridge|setu)", r"jamuna bridge", r"meghna bridge",
    r"floating market", r"kuriana", r"bhimruli", r"sonargaon", r"panam",
    r"ahsan manzil", r"lalbagh", r"hatirjheel", r"curzon hall", r"suhrawardy",
    r"liberation war museum", r"national museum", r"dhaka zoo", r"foy'?s lake",
    r"batali hill", r"durga sagar", r"chalan beel", r"tajhat",
    r"uttara ganabhaban", r"dighapatia", r"mahasthangarh", r"paharpur",
    r"khan jahan ali dighi", r"vinnya jagat", r"osmani museum",
    r"varendra research museum", r"barendra museum", r"baikka beel",
    r"modhutila", r"susang durgapur",
]

KEEP_RELIGIOUS_RX = re.compile("|".join(KEEP_RELIGIOUS), re.I)
KEEP_ALWAYS_RX = re.compile("|".join(KEEP_ALWAYS), re.I)

# A religious site is any place whose name or first sentence says it is one.
RELIGIOUS_RX = re.compile(
    r"mosque|masjid|mosjid|jame|jami|baitul|dargah|dorgha|dorgah|shrine|mazar|majar|"
    r"khanqah|khanqa|eidgah|eid-gah|darbar|mandir|mondir|mandeer|temple|tample|ashram|asram|"
    r"akhra|gurudwara|church|cathedral|pagoda|monastery|buddha|bihar|vihara|stupa|"
    r"\bmath\b|মসজিদ|মন্দির|দরগাহ|মাজার|মঠ|আশ্রম|গির্জা|বিহার|পীর|আস্তানা|খানকা|ঈদগাহ|শ্মশান",
    re.I,
)
RELIGIOUS_KIND_RX = re.compile(
    r"mosque|temple|shrine|church|monastery|ashram|gurudwara|pagoda|stupa|vihara|"
    r"mazar|dargah|khanqah|eidgah|cathedral",
    re.I,
)

# Summary types that are clear junk for tourists.
HARD_JUNK_KINDS = {
    "park", "garden", "bridge", "memorial park", "city park", "playground",
    "picnic ground", "cemetery", "military cemetery", "off roading area",
    "water park", "theme park", "amusement park", "swimming lake", "campground",
    "fountain", "village", "town", "city", "municipality", "cottage village",
}

# Names that are clearly private or local, not tourist spots.
JUNK_NAME_RX = re.compile(
    r"\b(?:house|home|bari|store|shop|shopping|mall|supermarket|market|road|street|"
    r"lane|bridge|culvert|bus\s?stand|stand|hospital|clinic|school|college|"
    r"madrasa|madrasah|pond|pukur|dighi|dighee|ghat|kheya|parking|camp(?:ing)?\s?(?:spot|site|ground)|"
    r"chilling\s?spot|information|service\s?area|square|chattar|chattor|park|garden)\b|"
    r"[\u0980-\u09FF].*(?:বাড়ি|বাড়ি|বাসা|ভিলা|ভিটা|স্টোর|দোকান|মোড়|মোড়|চত্বর|ব্রিজ|ব্রীজ|"
    r"রোড|রাস্তা|গলি|মাঠ|পুকুর|দিঘি|দিঘী|দীঘি|ঘাট|খেয়াঘাট|বাজার|স্ট্যান্ড|হাসপাতাল|স্কুল|"
    r"কলেজ|মাদ্রাসা|পার্ক|বাগান|রিসোর্ট)",
    re.I,
)

# A generic entry with one of these words is a real attraction.
GOOD_GENERIC_RX = re.compile(
    r"beach|\bsea\b|waterfall|falls|jharna|ঝর্ণা|\bhill|hills\b|hilltop|পাহাড়|pahar|"
    r"mountain|island|dwip|দ্বীপ|\bchar\b|lake|\bbeel\b|\bbil\b|হাওর|haor|river|নদী|"
    r"tea|চা বাগান|forest|reserve|sanctuary|wildlife|safari|eco park|national park|"
    r"cave|গুহা|museum|জাদুঘর|fort|দুর্গ|ruin|relic|\bmura\b|vihara|vihar|bihar|"
    r"buddha|stupa|valley|view\s?point|viewpoint|heritage|archaeolog|\bdeul\b|"
    r"palace|rajbari|রাজবাড়ি|রাজবাড়ি|জমিদার|zamindar|memorial|monument|স্তম্ভ|"
    r"স্মৃতিসৌধ|শহীদ মিনার|shahid minar|liberation|মুক্তিযুদ্ধ",
    re.I,
)

BENGALI_RX = re.compile(r"[\u0980-\u09FF]")

# Names that are too generic to be a tourist spot on their own.
JUNK_EXACT_NAMES = {
    "sea beach", "waterfalls", "waterfall", "river bank", "river side", "river view",
    "cumilla", "teaching", "monument", "real information", "historic well",
    "grave yard", "graveyard", "murals", "mural", "forest area", "tea estate",
    "tea gerden", "oxygen square", "parking", "camping spot", "camping site",
    "camping ground", "information", "chilling spot", "garden", "park",
    "view point", "lake view", "lake", "beach", "forest", "hill", "island",
}

# Duplicate groups: the best row per group is kept.
DUP_GROUPS = [
    ("sixty dome", r"sixty dome|shat gombuj"),
    ("ten dome", r"ten dome"),
    ("nine dome", r"nine dome"),
    ("khan jahan ali mazar", r"khan jahan ali mazar|mausoleum of khan jahan ali"),
    ("lalon shah mazar", r"lalon shah mazar|mausoleum of lalon shah"),
    ("shah jalal mazar", r"shah ?jalal mazar"),
    ("shah paran mazar", r"shah paran mazar"),
    ("bayazid bostami", r"bayaz?id bostami"),
    ("guthia mosque", r"guthia mosque|baitul aman (jame )?mas(jid|que)"),
    ("kantajew temple", r"kantajew temple|kantanagar temple"),
    ("chandranath temple", r"chandranath temple"),
    ("adinath temple", r"adinath temple"),
    ("kal bhairab temple", r"kal bhairab temple|kaal vairab temple"),
    ("rajban vihar", r"rajban vihar|rajban bihar"),
    ("somapura mahavihara", r"somapura mahavihara|^paharpur$|^somapura mahavihara \(paharpur\)$"),
    ("oxford mission church", r"oxford mission"),
    ("sat matha", r"^sat matha$|^seven temples$"),
    ("anderkilla mosque", r"anderkilla shahi"),
    ("bagha mosque", r"^bagha (shahi )?mosque$"),
    ("kusumba mosque", r"kus[uh]mba mosque"),
    ("buddha dhatu jadi", r"buddha dhatu jadi"),
    ("modhutila eco park", r"modhutila"),
]


def first_sentence_kind(place):
    summary = (place.get("summary") or "").strip()
    match = re.search(r"is (?:an?|the) ([^.]{0,70}?) in ", summary, re.I)
    return match.group(1).lower() if match else ""


def is_generic_summary(place):
    summary = (place.get("summary") or "").strip()
    if not summary:
        return True
    if len(summary) > 210:
        return False
    return bool(
        re.search(r"is (?:an?|the) [^.]{0,80} in [^.]{0,70}, Bangladesh\.?\s*$", summary, re.I)
        or re.search(r"is a known tourist place in ", summary, re.I)
    )


def quality_score(place):
    score = 0
    if place.get("image"):
        score += 4
    if place.get("sourceUrl"):
        score += 3
    if not is_generic_summary(place):
        score += 3
    score += min(len(place.get("summary") or ""), 300) / 100
    return score


def dup_key(name):
    low = name.lower().strip()
    for key, pattern in DUP_GROUPS:
        if re.search(pattern, low):
            return key
    return None


def removal_reason(place):
    name = place["name"]
    low = name.lower()
    kind = first_sentence_kind(place)
    generic = is_generic_summary(place)
    keep_religious = bool(KEEP_RELIGIOUS_RX.search(name))
    keep_always = bool(KEEP_ALWAYS_RX.search(name))
    low_name = " ".join(low.split())

    religious = bool(RELIGIOUS_RX.search(name) or RELIGIOUS_KIND_RX.search(kind))
    if religious and not keep_religious:
        return "minor religious site"

    if keep_religious or keep_always:
        return None

    if low_name in JUNK_EXACT_NAMES:
        return "generic name"

    if kind in HARD_JUNK_KINDS:
        return f"junk type: {kind}"

    if JUNK_NAME_RX.search(name):
        return "junk name"

    if generic:
        if GOOD_GENERIC_RX.search(name):
            return None
        if BENGALI_RX.search(name) and not (place.get("image") or place.get("sourceUrl")):
            return "local Bengali entry"
        if kind in {"historical landmark", "historical place", "historical place museum",
                    "museum", "history museum", "local history museum", "war museum",
                    "archaeological museum", "art museum", "monument", "war memorial",
                    "sculpture", "heritage building", "castle", "palace", "memorial estate"}:
            return None
        return "generic low-value entry"

    return None


def clean(data):
    places = data["places"]
    kept = []
    removed = []
    seen = {}

    # Rank all rows inside each duplicate group first.
    best_for_group = {}
    for p in places:
        key = dup_key(p["name"])
        if not key:
            continue
        if key not in best_for_group or quality_score(p) > quality_score(best_for_group[key]):
            best_for_group[key] = p

    # Same-name rows are duplicates too.
    best_for_name = {}
    for p in places:
        key = " ".join(p["name"].lower().split())
        if key not in best_for_name or quality_score(p) > quality_score(best_for_name[key]):
            best_for_name[key] = p

    for p in places:
        reason = removal_reason(p)
        if reason is None:
            key = dup_key(p["name"])
            if key and best_for_group[key] is not p:
                reason = "duplicate"
        if reason is None:
            key = " ".join(p["name"].lower().split())
            if best_for_name[key] is not p:
                reason = "duplicate"
        if reason:
            removed.append((p, reason))
            continue
        kept.append(p)

    # Make sure no district becomes too empty: add back the best generic
    # natural landmark of a district when it has fewer than 6 places.
    by_district = Counter(p["district"] for p in kept)
    kept_names = {p["name"] for p in kept}
    removed_by_district = {}
    for p, reason in removed:
        removed_by_district.setdefault(p["district"], []).append((p, reason))

    restored = []
    for district, count in list(by_district.items()):
        if count >= 6:
            continue
        candidates = [
            p for p, reason in removed_by_district.get(district, [])
            if reason in {"generic low-value entry", "local Bengali entry", "junk type: park",
                          "junk type: garden"}
            and GOOD_GENERIC_RX.search(p["name"])
            and not RELIGIOUS_RX.search(p["name"])
            and not JUNK_NAME_RX.search(p["name"])
            and " ".join(p["name"].lower().split()) not in JUNK_EXACT_NAMES
            and first_sentence_kind(p) not in HARD_JUNK_KINDS
            and p["name"] not in kept_names
        ]
        candidates.sort(key=quality_score, reverse=True)
        for p in candidates[: 6 - count]:
            kept.append(p)
            kept_names.add(p["name"])
            restored.append(p)
            removed = [(q, r) for q, r in removed if q is not p]

    # Rebuild district place lists and clear wrong "religious" tags.
    place_names_by_district = {}
    for p in kept:
        place_names_by_district.setdefault(p["district"], set()).add(p["name"])

    for p in kept:
        tags = list(p.get("tags") or [])
        if KEEP_RELIGIOUS_RX.search(p["name"]):
            if "religious" not in tags:
                tags.insert(0, "religious")
        elif "religious" in tags:
            tags = [t for t in tags if t != "religious"]
        p["tags"] = tags

    for d in data["districts"]:
        allowed = place_names_by_district.get(d["name"], set())
        d["places"] = [n for n in d.get("places", []) if n in allowed]

    data["places"] = kept
    return kept, removed, restored


def main():
    apply = "--apply" in sys.argv
    data = json.loads(SERVER_FILE.read_text(encoding="utf-8"))
    before = len(data["places"])
    kept, removed, restored = clean(data)
    print(f"Places: {before} -> {len(kept)} (removed {len(removed)}, restored {len(restored)})")
    reasons = Counter(r for _, r in removed)
    for reason, count in reasons.most_common():
        print(f"  {count:5d}  {reason}")

    per_district = Counter(p["district"] for p in kept)
    print("Places per district:")
    print("  " + ", ".join(f"{k} {v}" for k, v in sorted(per_district.items(), key=lambda x: x[1])))
    print("Lowest districts:", [(k, v) for k, v in per_district.most_common()[-8:]])

    religious_left = [p for p in kept if "religious" in (p.get("tags") or [])]
    print(f"Religious-tagged places left: {len(religious_left)}")
    for p in sorted(religious_left, key=lambda x: x["district"]):
        print(f"  KEEP {p['district']} | {p['name']}")

    print("Sample removed (minor religious):")
    for p, reason in [x for x in removed if x[1] == "minor religious site"][:12]:
        print(f"  - {p['district']} | {p['name']}")

    if not apply:
        print("Report only. Run with --apply to write the files.")
        return

    backup_dir = Path(tempfile.gettempdir()) / "explorebd-data-backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SERVER_FILE, backup_dir / "bd_dataset.json")
    shutil.copy2(CLIENT_FILE, backup_dir / "bangladesh.json")

    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    SERVER_FILE.write_text(text, encoding="utf-8")
    CLIENT_FILE.write_text(text, encoding="utf-8")
    print(f"Wrote {SERVER_FILE} and {CLIENT_FILE}")
    print(f"Backup: {backup_dir}")


if __name__ == "__main__":
    main()
