type GeocodeLanguage = 'fr' | 'ar'

interface NominatimAddress {
  house_number?: string
  road?: string
  neighbourhood?: string
  suburb?: string
  city?: string
  town?: string
  village?: string
}

interface NominatimResponse {
  name?: string
  address?: NominatimAddress
  display_name?: string
}

const GEOCODER_URL =
  import.meta.env.VITE_GEOCODER_URL?.trim() ||
  'https://nominatim.openstreetmap.org/reverse?format=jsonv2'

const addressCache = new Map<string, string | null>()
let lastRequestAt = 0
let requestQueue: Promise<void> = Promise.resolve()

function cacheKey(lat: number, lon: number, language: GeocodeLanguage): string {
  return `${lat.toFixed(5)},${lon.toFixed(5)},${language}`
}

function wait(milliseconds: number): Promise<void> {
  return new Promise(resolve => window.setTimeout(resolve, milliseconds))
}

function adresseCourte(data: NominatimResponse): string | null {
  const address = data.address ?? {}
  const street = [address.house_number, address.road]
    .filter((part): part is string => typeof part === 'string' && Boolean(part.trim()))
    .join(' ')
  const parts = [
    data.name,
    street,
    address.neighbourhood || address.suburb,
    address.city || address.town || address.village,
  ]
    .filter((part): part is string => typeof part === 'string' && Boolean(part.trim()))
    .map(part => part.trim())

  return [...new Set(parts)].join(', ') || data.display_name?.trim() || null
}

function enqueue<T>(request: () => Promise<T>): Promise<T> {
  const result = requestQueue.then(async () => {
    const delay = Math.max(0, 1000 - (Date.now() - lastRequestAt))
    if (delay > 0) await wait(delay)
    lastRequestAt = Date.now()
    return request()
  })
  requestQueue = result.then(() => undefined, () => undefined)
  return result
}

export function adresseDe(
  lat: number,
  lon: number,
  language: GeocodeLanguage,
  forceRefresh = false,
): Promise<string | null> {
  const key = cacheKey(lat, lon, language)
  if (!forceRefresh && addressCache.has(key)) {
    return Promise.resolve(addressCache.get(key) ?? null)
  }

  return enqueue(async () => {
    if (!forceRefresh && addressCache.has(key)) {
      return addressCache.get(key) ?? null
    }

    const url = new URL(GEOCODER_URL)
    url.searchParams.set('format', 'jsonv2')
    url.searchParams.set('lat', String(lat))
    url.searchParams.set('lon', String(lon))
    url.searchParams.set('accept-language', language)

    const response = await fetch(url, {
      referrerPolicy: 'strict-origin-when-cross-origin',
      headers: {
        Accept: 'application/json',
        'Accept-Language': language,
      },
    })
    if (!response.ok) {
      throw new Error(`Nominatim returned HTTP ${response.status}`)
    }

    const data = await response.json() as NominatimResponse
    const address = adresseCourte(data)
    addressCache.set(key, address)
    return address
  })
}
