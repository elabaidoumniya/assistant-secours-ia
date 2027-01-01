import { useEffect, useState } from 'react'

export type Position = {
  lat: number
  lon: number
  accuracy: number
}

export type GeoError =
  | 'geoUnsupported'
  | 'geoPermissionDenied'
  | 'geoPositionUnavailable'
  | 'geoTimeout'
  | 'geoUnknownError'

function getGeoError(code: number): GeoError {
  switch (code) {
    case 1:
      return 'geoPermissionDenied'
    case 2:
      return 'geoPositionUnavailable'
    case 3:
      return 'geoTimeout'
    default:
      return 'geoUnknownError'
  }
}

export function useGeoWatch(active: boolean) {
  const [position, setPosition] = useState<Position | null>(null)
  const [error, setError] = useState<GeoError | null>(null)

  useEffect(() => {
    if (!active) return
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      setError('geoUnsupported')
      return
    }

    let watchId: number
    try {
      watchId = navigator.geolocation.watchPosition(
        ({ coords }) => {
          setPosition({
            lat: coords.latitude,
            lon: coords.longitude,
            accuracy: coords.accuracy,
          })
          setError(null)
        },
        ({ code }) => setError(getGeoError(code)),
        { enableHighAccuracy: true, maximumAge: 0, timeout: 15000 },
      )
    } catch {
      setError('geoUnknownError')
      return
    }

    return () => navigator.geolocation.clearWatch(watchId)
  }, [active])

  return { position, error }
}
