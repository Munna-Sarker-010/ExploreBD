export const PREFERENCE_CATEGORIES = [
  'all',
  'hill',
  'beach',
  'waterfall',
  'lake',
  'island',
  'forest',
  'tea',
  'religious',
  'history',
  'nature',
  'park',
  'adventure',
]

export const CATEGORY_LABELS = {
  all: 'All categories',
  hill: 'Hill & Mountain',
  beach: 'Beach & Sea',
  waterfall: 'Waterfall',
  lake: 'Lake & River',
  island: 'Island',
  forest: 'Forest & Sundarban',
  tea: 'Tea Garden',
  religious: 'Religious',
  history: 'History & Heritage',
  nature: 'Nature & Wildlife',
  park: 'Park & Garden',
  adventure: 'Adventure & Viewpoint',
}

export function categoryLabel(category) {
  return CATEGORY_LABELS[category] || (category ? category.charAt(0).toUpperCase() + category.slice(1) : category)
}

export function placeMatchesCategory(place, category) {
  if (!category || category === 'all') return true
  const tags = Array.isArray(place.tags) ? place.tags : []
  return tags.includes(category)
}

export function findPlaceBySlug(places, slug) {
  return places.find((p) => p.slug === slug) || null
}

export function findStationBySlug(stations, slug) {
  return stations.find((s) => s.slug === slug) || null
}

export function findDistrictBySlug(districts, slug) {
  return districts.find((d) => d.slug === slug) || null
}
