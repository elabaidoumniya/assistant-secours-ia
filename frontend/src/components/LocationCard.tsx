import { useEffect, useRef, useState } from 'react'
import { adresseDe } from '../api/geocode'
import { useGeoWatch, type Position } from '../hooks/useGeoWatch'
import { useLanguage } from '../i18n/LanguageContext'

type AddressQuery = Position & {
  language: 'fr' | 'ar'
  forceRefresh: boolean
}

type AddressStatus = 'idle' | 'loading' | 'notFound' | 'networkError'

export function LocationCard() {
  const { t, locale } = useLanguage()
  const { position, error } = useGeoWatch(true)
  const language = locale === 'fr' ? 'fr' : 'ar'
  const [query, setQuery] = useState<AddressQuery | null>(null)
  const [address, setAddress] = useState<string | null>(null)
  const [addressStatus, setAddressStatus] = useState<AddressStatus>('idle')
  const hasRequestedInitialAddress = useRef(false)
  const previousLocale = useRef(locale)

  useEffect(() => {
    if (!position) return

    const languageChanged = previousLocale.current !== locale
    previousLocale.current = locale

    if (!hasRequestedInitialAddress.current || languageChanged) {
      hasRequestedInitialAddress.current = true
      setQuery({ ...position, language, forceRefresh: false })
    }
  }, [position, locale, language])

  useEffect(() => {
    if (!query) return

    let active = true
    setAddress(null)
    setAddressStatus('loading')
    adresseDe(query.lat, query.lon, query.language, query.forceRefresh)
      .then(result => {
        if (!active) return
        setAddress(result)
        setAddressStatus(result ? 'idle' : 'notFound')
      })
      .catch(() => {
        if (active) setAddressStatus('networkError')
      })

    return () => {
      active = false
    }
  }, [query])

  function refreshAddress() {
    if (!position) return
    setQuery({ ...position, language, forceRefresh: true })
  }

  let addressText = address ?? ''
  if (addressStatus === 'loading') addressText = t.geoAddressLoading
  if (addressStatus === 'notFound') addressText = t.geoAddressNotFound
  if (addressStatus === 'networkError') addressText = t.geoAddressNetworkError

  return (
    <div className="location-card">
      {error && <p className="location-card__message" role="alert">{t[error]}</p>}
      {!position && !error && <p className="location-card__message">{t.geoSearching}</p>}
      {position && (
        <>
          <p className="location-card__message">{t.geoFound}</p>
          <div className="location-card__coordinates">
            <p><span>{t.geoLat}</span><strong dir="ltr">{position.lat.toFixed(5)}</strong></p>
            <p><span>{t.geoLon}</span><strong dir="ltr">{position.lon.toFixed(5)}</strong></p>
          </div>
          <p className="location-card__accuracy">
            {t.geoAccuracy}: <span dir="ltr">± {Math.round(position.accuracy)} {t.geoMeters}</span>
          </p>
        </>
      )}
      <div className="location-card__address">
        <p><span>{t.geoAddress}</span> <span dir="auto">{addressText}</span></p>
        <small>© OpenStreetMap</small>
      </div>
      <button
        type="button"
        className="button-secondary location-card__refresh"
        disabled={!position || addressStatus === 'loading'}
        onClick={refreshAddress}
      >
        {t.geoRefresh}
      </button>
    </div>
  )
}
