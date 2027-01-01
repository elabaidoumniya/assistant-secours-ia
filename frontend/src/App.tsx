import { useEffect, useState, useRef, type FormEvent } from 'react'
import { sendAnswer, startSession } from './api/client'
import type { Answer, StepResponse, UrgenceType } from './api/types'
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Check, ChevronDown, HeartPulse, LockKeyhole, MessageCircle, Phone, ShieldCheck, Siren, Wind, X } from './icons'
import './App.css'
import './sidebar.css'
import { EmergencyBanner } from './components/EmergencyBanner'
import { LocationCard } from './components/LocationCard'
import { useLanguage } from './i18n/LanguageContext'
import { MOROCCO_EMERGENCY_NUMBERS, type Locale } from './types/emergency'
import { detectUrgenceFromVoice, sendVoice, speakText } from './api/voice'
import { MicButton } from './components/MicButton'
import { useHandsFree } from './hooks/useHandsFree'

type Screen = 'home' | 'login' | 'assistant'
//const ERROR_MESSAGE = 'Impossible de joindre le service. Appelez le 141 ou le 15.'
//const REPLIES: Record<Answer, string> = { oui: 'Oui', non: 'Non', ok: 'C’est fait', incertain: 'Je ne sais pas' }
//const ISSUES: Record<string, string> = {
  //victime_consciente: 'Victime consciente',
  //respire_normalement: 'Respire normalement',
  //relais_secours: 'Relais confié aux secours',
  //desobstruction: 'Voies respiratoires dégagées',
  //perte_de_connaissance: 'Perte de connaissance : réanimation à commencer',
  //escalade: 'Redirigé vers le 141 ou le 15',
//}

function heure(iso: string | null) {
  const date = iso ? new Date(iso) : null
  return date && !Number.isNaN(date.getTime()) ? date.toLocaleTimeString('fr-FR') : 'inconnu'
}

function EmergencyStrip() {
  return <div className="emergency-strip"><div className="emergency-copy"><span className="live-dot" /> Urgence en cours ? <span>Appelez directement les secours.</span></div><div className="emergency-links">{MOROCCO_EMERGENCY_NUMBERS.map(({ number, label }) => <a key={number} href={`tel:${number}`} aria-label={`Appeler le ${number} (${label.fr})`}><Phone size={15} />{number}</a>)}</div></div>
}

function Brand({ onClick }: { onClick: () => void }) {
  return <button className="brand" onClick={onClick} aria-label="Secours, accueil"><span className="brand-mark"><HeartPulse size={19} strokeWidth={2.3} /></span><span>secours<span className="brand-dot">.</span></span></button>
}

function Landing({ onStart, onTry, onLogin }: { onStart: () => void; onTry: () => void; onLogin: () => void }) {
  return <>
    <header className="nav"><Brand onClick={onTry} /><nav className="nav-links"><a href="#comment">Comment ça marche</a><a href="#urgence">Situations guidées</a></nav><button className="nav-login" onClick={onLogin}>Se connecter <ArrowUpRight size={15} /></button></header>
    <main>
      <section className="hero">
        <div className="hero-copy"><div className="eyebrow"><span className="eyebrow-dot" /> L&apos;ASSISTANT DE PREMIERS SECOURS</div><h1>Dans l&apos;urgence,<br />un <span>premier geste</span><br />peut tout changer.</h1><p className="hero-text">Un guide clair, étape par étape, pour vous aider à agir pendant que les secours arrivent.</p><div className="hero-actions"><button className="button-primary" onClick={onStart}>Commencer <ArrowRight size={18} /></button><a className="text-link" href="#comment">Découvrir le fonctionnement <ArrowDown size={15} /></a></div><div className="trust-line"><ShieldCheck size={17} /> Conseils guidés · Vous gardez le contrôle</div></div>
        <div className="hero-visual" aria-label="Aperçu de l’assistant de secours" role="img"><div className="visual-top"><span><span className="live-dot" /> ASSISTANT ACTIF</span><span>GUIDE 01 — 04</span></div><div className="pulse-orbit orbit-one" /><div className="pulse-orbit orbit-two" /><div className="pulse-core"><HeartPulse size={45} strokeWidth={1.6} /></div><div className="visual-message"><div className="mini-avatar"><HeartPulse size={14} /></div><div><small>ASSISTANT DE SECOURS</small><p>La personne est-elle consciente ?</p></div></div><div className="visual-reply">Oui, elle réagit <Check size={14} /></div><div className="visual-foot"><span>UNE ÉTAPE À LA FOIS</span><span className="visual-status"><span className="live-dot" /> EN COURS</span></div><span className="visual-index">01<span> / 04</span></span></div>
      </section>
      <section className="callout" id="urgence"><div className="callout-icon"><Siren size={19} /></div><p><strong>Danger immédiat ? N&apos;attendez pas.</strong> Appelez les secours directement.</p><div className="callout-phones">{MOROCCO_EMERGENCY_NUMBERS.map(({ number, label }) => <a key={number} href={`tel:${number}`} aria-label={`Appeler le ${number} (${label.fr})`}><Phone size={15} />{number}</a>)}</div></section>
      <section className="how-section" id="comment"><div className="section-heading"><div><div className="eyebrow">SIMPLE, MÊME SOUS PRESSION</div><h2>Vous n&apos;êtes pas seul·e.</h2></div><p>Pas besoin de tout savoir. L&apos;assistant vous accompagne à votre rythme.</p></div><div className="steps-grid"><article><span className="step-number">01</span><div className="step-icon"><MessageCircle size={20} /></div><h3>Décrivez la situation</h3><p>Choisissez ce qui se passe. Aucun long formulaire à remplir.</p></article><article><span className="step-number">02</span><div className="step-icon"><ArrowRight size={20} /></div><h3>Suivez une consigne</h3><p>Une question ou une action à la fois, formulée simplement.</p></article><article><span className="step-number">03</span><div className="step-icon"><Phone size={20} /></div><h3>Restez avec les secours</h3><p>Appelez le 141 ou le 15. L&apos;assistant ne remplace pas un professionnel.</p></article></div></section>
      <section className="start-banner"><div><div className="eyebrow">PRÊT·E À ÊTRE GUIDÉ·E ?</div><h2>On avance ensemble.</h2></div><button className="button-primary" onClick={onStart}>Ouvrir l&apos;assistant <ArrowRight size={18} /></button></section>
    </main><footer><Brand onClick={onTry} /><span>Un outil d&apos;orientation. En cas d&apos;urgence, appelez les secours.</span><a href="tel:141">141 <ArrowUpRight size={13} /></a></footer>
  </>
}

function Login({ onBack, onContinue }: { onBack: () => void; onContinue: () => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) { setError('Saisissez une adresse e-mail valide.'); return }
    if (password.length < 8) { setError('Le mot de passe doit contenir au moins 8 caractères.'); return }
    setError('')
    onContinue()
  }
  return <main className="login-page"><button className="back-link" onClick={onBack}><ArrowLeft size={17} /> Retour à l&apos;accueil</button><div className="login-card"><div className="login-icon"><HeartPulse size={24} /></div><div className="eyebrow">VOTRE ESPACE SECOURS</div><h1>Content de vous retrouver.</h1><p className="login-intro">Connectez-vous pour accéder à l&apos;assistant guidé.</p><form onSubmit={submit} noValidate><label htmlFor="email">Adresse e-mail</label><input id="email" type="email" autoComplete="email" placeholder="vous@exemple.com" value={email} onChange={e => setEmail(e.target.value)} aria-invalid={Boolean(error)} aria-describedby={error ? 'login-error' : undefined} /><label htmlFor="password">Mot de passe</label><input id="password" type="password" autoComplete="current-password" placeholder="8 caractères minimum" value={password} onChange={e => setPassword(e.target.value)} aria-invalid={Boolean(error)} aria-describedby={error ? 'login-error' : undefined} />{error && <p id="login-error" className="form-error" role="alert">{error}</p>}<button type="submit" className="button-primary login-submit">Continuer <ArrowRight size={17} /></button></form><div className="login-divider"><span /> ou <span /></div><button className="demo-button" onClick={onContinue}>Continuer en mode démo <ArrowRight size={16} /></button><p className="demo-note"><LockKeyhole size={13} /> Prototype de démonstration — aucune donnée n&apos;est enregistrée.</p></div><div className="login-foot"><ShieldCheck size={15} /> En cas de danger immédiat, appelez le <a href="tel:141">141</a> ou le <a href="tel:15">15</a>.</div></main>
}
//KHADIJA PART
const LANGUAGES: { code: Locale; label: string }[] = [
  { code: 'fr', label: 'Français' },
  { code: 'ar', label: 'العربية' },
  { code: 'darija', label: 'الدارجة' },
]

function LanguageSwitch({ disabled }: { disabled: boolean }) {
  const { locale, setLocale, t } = useLanguage()
  return (
    <div className="locale-switch" role="group" aria-label={t.language}>
      {LANGUAGES.map(({ code, label }) => (
        <button key={code} type="button" aria-pressed={locale === code}
                disabled={disabled} onClick={() => setLocale(code)}>
          {label}
        </button>
      ))}
    </div>
  )
}

function Assistant({ onHome }: { onHome: () => void }) {
  const { t, locale } = useLanguage()
  const [sending, setSending] = useState(false)
  const [voiceMessage, setVoiceMessage] = useState<'notUnderstood' | 'voiceError' | null>(null)
  const [detectedInfo, setDetectedInfo] = useState<string | null>(null)
  const [speaking, setSpeaking] = useState(false)
  const [autoSpeak, setAutoSpeak] = useState(true)
  const ttsAudio = useRef<HTMLAudioElement | null>(null)
  const ttsUrl = useRef<string | null>(null)
  const ttsAbort = useRef<AbortController | null>(null)
  const turn = useRef(0) // sert à ignorer les réponses vocales en retard
  useEffect(() => () => { turn.current++ }, [])
  const [step, setStep] = useState<StepResponse | null>(null)
  const [count, setCount] = useState(0)
  const [history, setHistory] = useState<{ text: string; from: 'assistant' | 'user' }[]>([])
  const [summaryOpen, setSummaryOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [hasError, setHasError] = useState(false)

  const replies: Record<Answer, string> = { oui: t.yes, non: t.no, ok: t.done, incertain: t.dontKnow }
  // Pause le micro pendant que Piper parle pour éviter que l'assistant ne s'écoute lui-même.
  const voice = useHandsFree(handleAudio, busy || sending || speaking || step?.step_kind === 'end')

  function stopSpeaking() {
    ttsAbort.current?.abort()
    ttsAbort.current = null
    if (ttsAudio.current) {
      ttsAudio.current.pause()
      ttsAudio.current = null
    }
    if (ttsUrl.current) {
      URL.revokeObjectURL(ttsUrl.current)
      ttsUrl.current = null
    }
    setSpeaking(false)
  }

  async function playConsigne(text: string) {
    stopSpeaking()
    const controller = new AbortController()
    ttsAbort.current = controller
    try {
      // Choisit la voix selon la langue réelle du texte (les protocoles actuels sont en français).
      const ttsLocale: Locale = /[\u0600-\u06FF]/.test(text) ? locale : 'fr'
      const blob = await speakText(text, ttsLocale, controller.signal)
      if (controller.signal.aborted) return
      const url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      ttsUrl.current = url
      ttsAudio.current = audio
      audio.onended = () => stopSpeaking()
      audio.onerror = () => stopSpeaking()
      setSpeaking(true)
      await audio.play()
    } catch {
      // Dégradation silencieuse si TTS indisponible (503) ou lecture auto bloquée : la consigne reste lisible.
      if (!controller.signal.aborted) stopSpeaking()
    }
  }

  useEffect(() => {
    if (!step?.step_text || !autoSpeak) {
      stopSpeaking()
      return
    }
    void playConsigne(step.step_text)
    return () => stopSpeaking()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step?.step_text, autoSpeak])

  async function run(request: () => Promise<StepResponse>, answer?: Answer) {
    if (busy) return
    turn.current++
    setVoiceMessage(null)
    setBusy(true)
    setHasError(false)
    try {
      const next = await request()
      const repeated = !!next.notice && next.step_text === step?.step_text
      if (step && answer && !repeated) {
        setHistory(prev => [...prev, { text: step.step_text, from: 'assistant' }, { text: replies[answer], from: 'user' }])
      }
      setCount(prev => (answer ? prev + (repeated ? 0 : 1) : 1))
      if (next.status !== 'en_cours') setSummaryOpen(true)
      setStep(next)
    if (next.step_kind === 'end') voice.disable()

    } catch {
      setHasError(true)
    } finally {
      setBusy(false)
    }
  }
  function begin(type: UrgenceType) { setDetectedInfo(null); setHistory([]); setSummaryOpen(false); run(() => startSession(type, locale)) }
  function respond(answer: Answer) { if (step) run(() => sendAnswer(step.session_id, answer), answer) }
  function reset() { stopSpeaking(); setStep(null); setHistory([]); setCount(0); setHasError(false); setDetectedInfo(null);
    turn.current++; voice.disable(); setVoiceMessage(null)
  }
  async function handleAudio(audio: Blob) {
    if (busy) return
    const current = turn.current
    setSending(true)
    setVoiceMessage(null)
    setDetectedInfo(null)
    try {
      if (!step) {
        // Écran de choix : POST /api/voice/intent (Whisper + classifieur d'urgence J3)
        const result = await detectUrgenceFromVoice(audio, locale)
        if (current !== turn.current) return
        if (result.no_speech || !result.transcript || result.intent === 'inconnu') {
          setVoiceMessage('notUnderstood')
        } else if (result.intent === 'arret_cardiaque' || result.intent === 'etouffement') {
          voice.disable()
          begin(result.intent)
        } else {
          setDetectedInfo(`« ${result.transcript} » → ${result.intent}. Protocole guidé indisponible pour ce cas : appelez le 141 ou le 15.`)
        }
        return
      }
      const result = await sendVoice(audio, locale, step.session_id, step.step_kind)
      if (current !== turn.current) return
      const allowed: Answer[] = step.step_kind === 'question' ? ['oui', 'non']
        : step.skippable ? ['ok', 'non'] : ['ok']
      const answer = allowed.find(a => a === result.intent)
      // Seuil 0.5 adapté aux mots courts (« ok », « oui », « non ») strictement filtrés par allowed.
      if (answer && (result.confidence ?? 0) >= 0.5) respond(answer)
      else setVoiceMessage('notUnderstood')
    } catch {
      if (current === turn.current) setVoiceMessage('voiceError')
    } finally {
      setSending(false)
    }
  }


  const report = step?.paramedic_report
  const rows: [string, string][] = report ? [
    [t.sessionStart, heure(report.heure_debut)],
    ...report.observations.map((o): [string, string] => [o.label, o.kind === 'heure' ? heure(o.value) : (o.value ?? 'inconnu')]),
    [t.outcome, report.issue ? (t.issues[report.issue] ?? report.issue) : t.ongoing],
    ...(report.motif_escalade ? [[t.escalationReason, report.motif_escalade] as [string, string]] : []),
  ] : []

  return (
    <div className="assistant-shell">
      <header className="app-nav">
        <Brand onClick={onHome} />
        <div className="assistant-nav-title"><span className="live-dot" /> {t.guided}</div>
        <button className="exit-button" onClick={onHome}><X size={17} /><span>{t.quit}</span></button>
      </header>

      <main className="assistant-main">
        <div className="assistant-layout">
          <aside className="assistant-side">
            <section className="side-card">
              <div className="side-title">{t.language}</div>
              <LanguageSwitch disabled={busy || step !== null} />
            </section>
            <section className="side-card">
              <div className="side-title">{t.emergencyNumbers}<ShieldCheck size={17} /></div>
              <EmergencyBanner />
            </section>
            <section className="side-card">
              <div className="side-title">
                <span>{t.myPosition}</span>
                <span aria-hidden="true">📍</span>
              </div>
              <LocationCard />
            </section>
          </aside>
          <div className="assistant-content">
        <div className="chat-heading">
          <div className="eyebrow">{t.eyebrow}</div>
          <h1>{t.heading}</h1>
          <p>{t.subtitle}</p>
        </div>
        {hasError && <p className="notice-box" role="alert">{t.serviceError}</p>}

        {!step ? (
          <section className="urgency-picker" aria-label={t.choiceLabel}>
            <div className="picker-top"><span>{t.toStart}</span><span>{t.chooseSituation}</span></div>
            <h2>{t.whatHappens}</h2>
            <p className="picker-copy">{t.pickerCopy}</p>
            <MicButton active={voice.active} sending={sending} error={voice.error} message={voiceMessage}
                       onToggle={voice.active ? voice.disable : voice.enable} />
            {detectedInfo && <p className="notice-box" role="status" dir="auto">{detectedInfo}</p>}
            <button className="scenario-card" disabled={busy} onClick={() => begin('arret_cardiaque')}>
              <span className="scenario-icon scenario-icon--blue"><HeartPulse size={22} /></span>
              <span className="scenario-copy"><strong>{t.urgences.arret_cardiaque.label}</strong><small>{t.urgences.arret_cardiaque.aide}</small></span>
              <ArrowRight size={19} />
            </button>
            <button className="scenario-card" disabled={busy} onClick={() => begin('etouffement')}>
              <span className="scenario-icon scenario-icon--teal"><Wind size={22} /></span>
              <span className="scenario-copy"><strong>{t.urgences.etouffement.label}</strong><small>{t.urgences.etouffement.aide}</small></span>
              <ArrowRight size={19} />
            </button>
            <div className="picker-safe"><ShieldCheck size={16} /><span>{t.pickerSafe}</span></div>
          </section>
        ) : (
          <section className="conversation" aria-label={t.conversation}>
            <div className="chat-progress">
              <span>{t.instruction} <strong>{count}</strong></span>
              <span className={`kind-pill ${step.step_kind === 'action' ? 'kind-pill--action' : ''}`}>
                {step.step_kind === 'question' ? t.question : step.step_kind === 'end' ? t.summary : t.action}
              </span>
            </div>

            <div className="chat-history" aria-live="polite">
              {history.map((item, i) => (
                <div className={`chat-row chat-row--${item.from}`} key={`${i}-${item.text}`}>
                  <span className="chat-avatar">{item.from === 'assistant' ? <HeartPulse size={15} /> : t.you}</span>
                  <div className="chat-bubble" dir="auto">{item.text}</div>
                </div>
              ))}
              {step.notice && <p className="notice-box" role="status" dir="auto">{step.notice}</p>}
              <div className="chat-row chat-row--assistant">
                <span className="chat-avatar"><HeartPulse size={15} /></span>
                <div className={`chat-bubble chat-bubble--current chat-bubble--${step.status}`}>
                  <span className="bubble-label">{step.step_kind === 'action' ? t.doNow : step.step_kind === 'end' ? t.youActed : t.question}</span>
                  <p dir="auto">{step.step_text}</p>
                  <div className="tts-controls" style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', flexWrap: 'wrap' }}>
                    <button
                      type="button"
                      className="button-secondary"
                      onClick={() => (speaking ? stopSpeaking() : void playConsigne(step.step_text))}
                    >
                      {speaking ? t.ttsStop : t.ttsPlay}
                    </button>
                    <button
                      type="button"
                      className="unsure-button"
                      aria-pressed={autoSpeak}
                      onClick={() => setAutoSpeak(prev => !prev)}
                    >
                      {autoSpeak ? t.ttsAutoOn : t.ttsAutoOff}
                    </button>
                  </div>
                  {step.status === 'escalade' && (
                    <div className="escalation-links">
                      <a href="tel:141"><Phone size={17} />{t.call141}</a>
                      <a href="tel:15"><Phone size={17} />{t.call15}</a>
                    </div>
                  )}
                </div>
              </div>
            </div>

            <div className="answer-area">
              {step.step_kind === 'end' ? (
                <button className="button-primary answer-button" onClick={reset}>{t.newSession} <ArrowRight size={17} /></button>
              ) : (
                <>
                <MicButton active={voice.active} sending={sending} error={voice.error} message={voiceMessage}
           onToggle={voice.active ? voice.disable : voice.enable} />
                  <div className="answer-buttons">
                    {step.step_kind === 'question' ? (
                      <>
                        <button className="button-primary answer-button" disabled={busy} onClick={() => respond('oui')}>{t.yes} <Check size={17} /></button>
                        <button className="button-secondary answer-button" disabled={busy} onClick={() => respond('non')}>{t.no} <X size={17} /></button>
                      </>
                    ) : (
                      <button className="button-primary answer-button" disabled={busy} onClick={() => respond('ok')}>{t.done} <Check size={17} /></button>
                    )}
                    {step.step_kind === 'action' && step.skippable && (
                      <button className="button-secondary answer-button" disabled={busy} onClick={() => respond('non')}>{t.impossible} <X size={17} /></button>
                    )}
                  </div>
                  <button className="unsure-button" disabled={busy} onClick={() => respond('incertain')}>{t.dontKnow} <ArrowRight size={14} /></button>
                </>
              )}
            </div>

            <details className="report-panel" open={summaryOpen} onToggle={e => setSummaryOpen(e.currentTarget.open)}>
              <summary>{t.reportTitle} <ChevronDown size={17} /></summary>
              <div className="report-details">
                {rows.map(([label, value], i) => (
                  <div key={i}><span dir="auto">{label}</span><strong dir="auto">{value === 'inconnu' ? t.unknown : value}</strong></div>
                ))}
              </div>
            </details>
          </section>
        )}
        <p className="assistant-disclaimer"><ShieldCheck size={14} /> {t.disclaimer}</p>
          </div>
        </div>
      </main>
    </div>
  )
}

export default function App() {
  const [screen, setScreen] = useState<Screen>('home')
  return <>{screen !== 'assistant' && <EmergencyStrip />}{screen === 'home' ? <Landing onStart={() => setScreen('assistant')} onTry={() => setScreen('home')} onLogin={() => setScreen('login')} /> : screen === 'login' ? <Login onBack={() => setScreen('home')} onContinue={() => setScreen('assistant')} /> : <Assistant onHome={() => setScreen('home')} />}</>
}