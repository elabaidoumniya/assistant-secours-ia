import { useState, type FormEvent } from 'react'
import { sendAnswer, startSession } from './api/client'
import type { Answer, StepResponse, UrgenceType } from './api/types'
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Check, ChevronDown, HeartPulse, LockKeyhole, MessageCircle, Phone, ShieldCheck, Siren, Wind, X } from './icons'
import './App.css'

type Screen = 'home' | 'login' | 'assistant'
const ERROR_MESSAGE = 'Impossible de joindre le service. Appelez le 141 ou le 15.'
const REPLIES: Record<Answer, string> = { oui: 'Oui', non: 'Non', ok: 'C’est fait', incertain: 'Je ne sais pas' }
const ISSUES: Record<string, string> = {
  victime_consciente: 'Victime consciente',
  respire_normalement: 'Respire normalement',
  relais_secours: 'Relais confié aux secours',
  desobstruction: 'Voies respiratoires dégagées',
  perte_de_connaissance: 'Perte de connaissance : réanimation à commencer',
  escalade: 'Redirigé vers le 141 ou le 15',
}

function heure(iso: string | null) {
  const date = iso ? new Date(iso) : null
  return date && !Number.isNaN(date.getTime()) ? date.toLocaleTimeString('fr-FR') : 'inconnu'
}

function EmergencyStrip() {
  return <div className="emergency-strip"><div className="emergency-copy"><span className="live-dot" /> Urgence en cours ? <span>Appelez directement les secours.</span></div><div className="emergency-links"><a href="tel:141" aria-label="Appeler le 141"><Phone size={15} />141</a><a href="tel:15" aria-label="Appeler le 15"><Phone size={15} />15</a></div></div>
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
      <section className="callout" id="urgence"><div className="callout-icon"><Siren size={19} /></div><p><strong>Danger immédiat ? N&apos;attendez pas.</strong> Appelez les secours directement.</p><div className="callout-phones"><a href="tel:141"><Phone size={15} />141</a><a href="tel:15"><Phone size={15} />15</a></div></section>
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

function Assistant({ onHome }: { onHome: () => void }) {
  const [step, setStep] = useState<StepResponse | null>(null)
  const [count, setCount] = useState(0)
  const [history, setHistory] = useState<{ text: string; from: 'assistant' | 'user' }[]>([])
  const [summaryOpen, setSummaryOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function run(request: () => Promise<StepResponse>, answer?: Answer) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const next = await request()
      const repeated = !!next.notice && next.step_text === step?.step_text
      if (step && answer && !repeated) {
        setHistory(prev => [...prev, { text: step.step_text, from: 'assistant' }, { text: REPLIES[answer], from: 'user' }])
      }
      setCount(prev => (answer ? prev + (repeated ? 0 : 1) : 1))
      if (next.status !== 'en_cours') setSummaryOpen(true)
      setStep(next)
    } catch {
      setError(ERROR_MESSAGE)
    } finally {
      setBusy(false)
    }
  }
  function begin(type: UrgenceType) { setHistory([]); setSummaryOpen(false); run(() => startSession(type)) }
  function respond(answer: Answer) { if (step) run(() => sendAnswer(step.session_id, answer), answer) }
  function reset() { setStep(null); setHistory([]); setCount(0); setError('') }

  const report = step?.paramedic_report
  const rows: [string, string][] = report ? [
    ['Début de la session', heure(report.heure_debut)],
    ...report.observations.map((o): [string, string] => [o.label, o.kind === 'heure' ? heure(o.value) : (o.value ?? 'inconnu')]),
    ['Issue', report.issue ? (ISSUES[report.issue] ?? report.issue) : 'en cours'],
    ...(report.motif_escalade ? [["Motif d'escalade", report.motif_escalade] as [string, string]] : []),
  ] : []
  return <div className="assistant-shell"><header className="app-nav"><Brand onClick={onHome} /><div className="assistant-nav-title"><span className="live-dot" /> Assistant guidé</div><button className="exit-button" onClick={onHome}><X size={17} /><span>Quitter</span></button></header><EmergencyStrip /><main className="assistant-main"><div className="chat-heading"><div className="eyebrow">VOTRE ASSISTANT DE PREMIERS SECOURS</div><h1>On avance ensemble.</h1><p>Une consigne à la fois. Prenez le temps de lire.</p></div>{error && <p className="notice-box" role="alert">{error}</p>}{!step ? <section className="urgency-picker" aria-label="Choix de la situation"><div className="picker-top"><span>POUR COMMENCER</span><span>CHOISIR UNE SITUATION</span></div><h2>Que se passe-t-il ?</h2><p className="picker-copy">Sélectionnez la situation qui correspond le mieux.</p><button className="scenario-card" disabled={busy} onClick={() => begin('arret_cardiaque')}><span className="scenario-icon scenario-icon--blue"><HeartPulse size={22} /></span><span className="scenario-copy"><strong>Arrêt cardiaque</strong><small>La personne est inconsciente ou ne respire pas normalement.</small></span><ArrowRight size={19} /></button><button className="scenario-card" disabled={busy} onClick={() => begin('etouffement')}><span className="scenario-icon scenario-icon--teal"><Wind size={22} /></span><span className="scenario-copy"><strong>Étouffement</strong><small>La personne s&apos;étouffe avec un aliment ou un objet.</small></span><ArrowRight size={19} /></button><div className="picker-safe"><ShieldCheck size={16} /><span>Ceci ne remplace pas les conseils d&apos;un professionnel de santé.</span></div></section> : <section className="conversation" aria-label="Conversation avec l’assistant"><div className="chat-progress"><span>CONSIGNE <strong>{count}</strong></span><span className={`kind-pill ${step.step_kind === 'action' ? 'kind-pill--action' : ''}`}>{step.step_kind === 'question' ? 'Question' : step.step_kind === 'end' ? 'Bilan' : 'Action'}</span></div><div className="chat-history" aria-live="polite">{history.map((item, i) => <div className={`chat-row chat-row--${item.from}`} key={`${i}-${item.text}`}><span className="chat-avatar">{item.from === 'assistant' ? <HeartPulse size={15} /> : 'Vous'}</span><div className="chat-bubble">{item.text}</div></div>)}{step.notice && <p className="notice-box" role="status">{step.notice}</p>}<div className="chat-row chat-row--assistant"><span className="chat-avatar"><HeartPulse size={15} /></span><div className={`chat-bubble chat-bubble--current chat-bubble--${step.status}`}><span className="bubble-label">{step.step_kind === 'action' ? 'À FAIRE MAINTENANT' : step.step_kind === 'end' ? 'VOUS AVEZ AGI' : 'QUESTION'}</span><p>{step.step_text}</p>{step.status === 'escalade' && <div className="escalation-links"><a href="tel:141"><Phone size={17} />Appeler le 141</a><a href="tel:15"><Phone size={17} />Appeler le 15</a></div>}</div></div></div><div className="answer-area">{step.step_kind === 'end' ? <button className="button-primary answer-button" onClick={reset}>Nouvelle session <ArrowRight size={17} /></button> : <><div className="answer-buttons">{step.step_kind === 'question' ? <><button className="button-primary answer-button" disabled={busy} onClick={() => respond('oui')}>Oui <Check size={17} /></button><button className="button-secondary answer-button" disabled={busy} onClick={() => respond('non')}>Non <X size={17} /></button></> : <button className="button-primary answer-button" disabled={busy} onClick={() => respond('ok')}>OK, c&apos;est fait <Check size={17} /></button>}{step.step_kind === 'action' && step.skippable && <button className="button-secondary answer-button" disabled={busy} onClick={() => respond('non')}>Non, impossible <X size={17} /></button>}</div><button className="unsure-button" disabled={busy} onClick={() => respond('incertain')}>Je ne sais pas <ArrowRight size={14} /></button></>}</div><details className="report-panel" open={summaryOpen} onToggle={e => setSummaryOpen(e.currentTarget.open)}><summary>Bilan secouriste <ChevronDown size={17} /></summary><div className="report-details">{rows.map(([label, value], i) => <div key={i}><span>{label}</span><strong>{value}</strong></div>)}</div></details></section>}<p className="assistant-disclaimer"><ShieldCheck size={14} /> En cas de doute, suivez toujours les instructions des services d&apos;urgence.</p></main></div>
}

export default function App() {
  const [screen, setScreen] = useState<Screen>('home')
  return <>{screen !== 'assistant' && <EmergencyStrip />}{screen === 'home' ? <Landing onStart={() => setScreen('assistant')} onTry={() => setScreen('home')} onLogin={() => setScreen('login')} /> : screen === 'login' ? <Login onBack={() => setScreen('home')} onContinue={() => setScreen('assistant')} /> : <Assistant onHome={() => setScreen('home')} />}</>
}
