export const TOP_BY_CATEGORY = {
  hill: ['Nilgiri', 'Sajek Valley', 'Tajingdong', 'Tazing Dong', 'Keokradong', 'Chimbuk Hill', 'Nilachal Tourist Center', 'Alutila Cave', 'Jaflong', 'Bichanakandi', 'Bisnakandi', 'Shoilo Propat', 'Sitakunda Chandranath Temple'],
  beach: ["Cox's Bazar Sea Beach", 'Inani Beach', 'Kuakata Sea Beach', 'Kuakata', 'Laboni Beach', 'Himchari Sea Beach', 'Patenga Beach', 'Patenga Sea Beach', 'Teknaf Beach', 'Teknaf Sea Beach/টেকনাফ সী বিচ', 'Marine Drive', 'Kolatoli Beach', 'Sugondha Sea Beach', "Saint Martin's Island"],
  waterfall: ['Nafakhum Waterfall', 'Amiakhum Waterfall', 'Madhabkunda Waterfall', 'Hum Hum Waterfall', 'Pangthumai Waterfall', 'Jadipai Waterfall', 'Shuvolong Waterfall', 'Rijuk Waterfall', 'Khoiyachara Waterfalls', 'Suptadhara Waterfall', 'Sohosrodhara Waterfall', 'Shoilo Propat Waterfall', 'Richhang Waterfall', 'Hazachora Waterfalls - Katal Twisa Waterfalls'],
  forest: ['The Sundarbans (Bangladesh)', 'Sundarbans', 'Sundarban Mangrove Forest', 'Sundarbans (Satkhira Range)', 'Koyra (Sundarbans Gateway)', 'Ratargul Swamp Forest', 'Lawachara National Park', 'Satchari National Park', 'Nijhum Dwip', 'Rema-Kalenga Wildlife Sanctuary', 'Bhawal National Park', 'Sundarbans in Satkhira District'],
  tea: ['Sreemangal Tea Gardens', 'Tea Garden Sreemangal', 'Tetulia Tea Garden', 'Tetulia Tea State', 'Ramgarh Tea Estate', 'Moynaguri Tea Estate'],
  island: ["Saint Martin's Island", 'Nijhum Dwip', 'Sonadia Island', 'Kutubdia Island', 'Hatiya Island', 'Manpura Island', 'Monpura Island', 'Bhasan Char'],
  lake: ['Ratargul Swamp Forest', 'Madhabpur Lake', 'Madhobpur Lake', 'Boga Lake', 'Baikka Beel', 'Kaptai National Park', 'Hakaluki Haor'],
  religious: ['Sixty Dome Mosque (Shat Gombuj Mosque)', 'Kantanagar Temple (Kantaji Temple)', 'Buddha Dhatu Jadi (Golden Temple)', 'Sitakunda Chandranath Temple', 'Dhakeshwari Temple', 'Star Mosque', 'Somapura Mahavihara (Paharpur)', 'Mausoleum of Khan Jahan Ali', 'Hazrat Shahjalal Mazar', 'Shah Paran Mazar'],
  history: ['Ahsan Manzil', 'Lalbagh Fort', 'Somapura Mahavihara (Paharpur)', 'Mahasthangarh', 'Sixty Dome Mosque (Shat Gombuj Mosque)', 'Kantanagar Temple (Kantaji Temple)', 'Sonargaon', 'Panam City', 'Panam City (Panam Nagar)', 'Curzon Hall', 'Hardinge Bridge', 'Bangabandhu Bridge (Jamuna Bridge)'],
  nature: ['Lawachara National Park', 'Satchari National Park', 'Ratargul Swamp Forest', 'Nijhum Dwip', 'Rema-Kalenga Wildlife Sanctuary', 'Bhawal National Park', 'Sundarbans (Satkhira Range)', 'Hakaluki Haor', 'Baikka Beel'],
  park: ['Foy\'s Lake', 'Himchari National Park', 'Lawachara National Park', 'Bhawal National Park', 'Ramsagar National Park', 'Satchari National Park', 'Baldha Garden', 'Fantasy Kingdom', 'Nandan Park', 'Sundarbans (Satkhira Range)'],
  adventure: ['Marine Drive', 'Nafakhum Waterfall', 'Alutila Cave', 'Bichanakandi', 'Bisnakandi', 'Mairung Valley "মাইরুং ভ্যালি "', 'baklai Para Valley'],
}

export function topIndex(name, tag) {
  const list = TOP_BY_CATEGORY[tag] || []
  const idx = list.indexOf(name)
  return idx === -1 ? null : idx
}

export function sortPlacesByPopularity(arr, category = 'all') {
  const prefs = category && category !== 'all' ? [category] : []
  return [...arr].sort((a, b) => {
    const ra = prefs.length ? topIndex(a.name, prefs[0]) : null
    const rb = prefs.length ? topIndex(b.name, prefs[0]) : null
    const aTop = ra !== null
    const bTop = rb !== null
    if (aTop !== bTop) return aTop ? -1 : 1
    if (aTop && bTop && ra !== rb) return ra - rb
    const pa = a.popularity ?? 0
    const pb = b.popularity ?? 0
    if (pb !== pa) return pb - pa
    if (category === 'all') return a.name.localeCompare(b.name)
    // For filtered category, tie-break popularity then name (Explore A-Z)
    return a.name.localeCompare(b.name)
  })
}
