"use client";

import Link from "next/link";
import { ArrowRight, HeartHandshake, MessageCircle, ShieldCheck, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Step } from "@/components/shell";
import { Reveal } from "@/components/reveal";
import { api, errorMessage, readAccess, saveAccess, type Feedback } from "@/lib/api";
import { useSimulation } from "@/lib/store";

const outcomes: Record<string, string> = {
  refused: "Margaret declined the shower", considering: "Margaret was considering her options",
  consent_granted: "Margaret explicitly agreed to the shower", consent_withdrawn: "Margaret withdrew consent",
  uncertain: "Margaret did not give consent",
};

export default function ReflectionPage() {
  const { access, setAccess } = useSimulation();
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("Loading reflection…");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const stored = access ?? readAccess();
    if (!stored) { setStatus((value) => value === "Session data cleared." ? value : "No completed session to review."); return; }
    let cancelled = false;
    void api.feedback(stored).then((data) => { if (!cancelled) { setFeedback(data); setStatus(""); } })
      .catch((e) => { if (!cancelled) { setError(errorMessage(e)); setStatus(""); } });
    return () => { cancelled = true; };
  }, [access]);

  async function clear() {
    const stored = access ?? readAccess();
    setBusy(true); setError("");
    try {
      if (stored) await api.remove(stored).catch((e) => { if (e?.code !== "session_missing") throw e; });
      setFeedback(null); saveAccess(null); setAccess(null); setStatus("Session data cleared.");
    } catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }

  return <div className="wrap workspace">
    <Step current={3}/>
    <div className="page-heading"><p className="eyebrow">Session reflection</p><h1>Reflect on <em>your care.</em></h1>
      {feedback && <p>{feedback.summary}</p>}</div>
    {status && <p role="status">{status}</p>}
    {error && <p role="alert" className="error">{error}</p>}
    {feedback && <>
      <div className="soft-panel reflection-outcome"><ShieldCheck size={24}/><div><b>{outcomes[feedback.consent_outcome]}</b><p>{feedback.takeaway}</p></div></div>
      {feedback.boundary_violations.length > 0 && <section className="card padded boundary">
        <h2>Pressure or dismissal to review</h2>
        {feedback.boundary_violations.map((quote, i) => <blockquote key={i}>“{quote}”</blockquote>)}</section>}
      <div className="pillars reflection-grid">{feedback.dimensions.map((item, i) => {
        const Icon = [MessageCircle, ShieldCheck, HeartHandshake][i] ?? MessageCircle;
        return <Reveal key={item.dimension} className="card pillar">
          <Icon size={24}/><h3>{item.dimension}</h3><p>{item.observation}</p>
          {item.evidence && <details><summary>Conversation evidence</summary><blockquote>“{item.evidence}”</blockquote></details>}
          <p className="alternative"><b>Try saying</b> “{item.alternative}”</p>
        </Reveal>;
      })}</div>
      <section className="card padded timeline"><h2>Conversation timeline</h2>
        {feedback.timeline.length ? <ol>{feedback.timeline.map((item) => <li key={item.turn}>
          <b>Turn {item.turn}</b><span>{item.signals.join(" · ") || "No rubric signal recorded"}</span></li>)}</ol> :
          <p>No student turns were submitted.</p>}</section>
      <details className="card transcript usage"><summary>Session usage</summary>
        <p>{feedback.usage.model} · {feedback.usage.calls} model calls · {feedback.usage.duration_seconds}s</p>
        <p>{feedback.usage.input_tokens} input / {feedback.usage.output_tokens} output tokens.
          {feedback.usage.estimated_usd === null ? " Cost unavailable." : ` Estimated model cost $ ${feedback.usage.estimated_usd.toFixed(5)}.`}</p>
      </details>
    </>}
    <div className="row reflection-actions"><Link className="button primary" href="/briefing">Try another session <ArrowRight size={18}/></Link>
      {feedback && <button className="button secondary" disabled={busy} onClick={clear}><Trash2 size={17}/> Clear session data</button>}</div>
  </div>;
}
