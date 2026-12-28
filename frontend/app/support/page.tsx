"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, HeartHandshake, Volume2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useVoice } from "@/hooks/useVoice";
import { api, errorMessage, isLocallyStopped, readAccess, saveAccess } from "@/lib/api";
import { useSimulation } from "@/lib/store";

const defaultMessage = "The simulation has been paused. I'm an AI training simulator, not Margaret. Please speak with your trainer or supervisor for support before continuing.";

export default function Support() {
  const router = useRouter();
  const { access, session, localSupport, setSession, setAccess, setLocalSupport } = useSimulation();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const voice = useVoice(() => {});
  const spoken = useRef("");
  const message = session?.support ?? defaultMessage;
  useEffect(() => {
    const stored = access ?? readAccess();
    if (!stored || session?.status === "safety_terminated") return;
    let cancelled = false;
    const stoppedHere = localSupport || isLocallyStopped(stored);
    if (!stoppedHere && session?.support) return;
    const request = stoppedHere ? api.action(stored, "stop") : api.read(stored);
    void request.then((next) => {
      if (!cancelled) {
        if (!access) setAccess(stored);
        if (stoppedHere) setLocalSupport(true);
        setSession(next);
      }
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [access, session?.status, session?.support, localSupport, setAccess, setLocalSupport, setSession]);
  useEffect(() => {
    if ((!session?.support && !localSupport) || spoken.current === message) return;
    spoken.current = message;
    voice.speak(message);
  }, [message, localSupport, session?.support, voice.speak]);

  async function exit() {
    voice.cancel(); setBusy(true); setError("");
    const stored = access ?? readAccess();
    try {
      if (stored) await api.remove(stored).catch((e) => { if (e?.code !== "session_missing") throw e; });
      saveAccess(null); setAccess(null); router.replace("/");
    } catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }
  async function clarify(inRole: boolean) {
    if (!access) return;
    setBusy(true); setError(""); voice.cancel();
    try {
      const next = await api.action(access, "clarify?in_role=" + inRole);
      setSession(next);
      if (inRole) { setLocalSupport(false); router.replace("/simulation"); }
    } catch (e) { setError(errorMessage(e)); }
    finally { setBusy(false); }
  }

  return <div className="wrap workspace support-page">
    <section className="card support-card">
      <div className="support-icon"><HeartHandshake size={30}/></div>
      <p className="eyebrow">Learner support</p>
      <h1>Simulation <em>{session?.safety === "uncertain" ? "paused." : "stopped."}</em></h1>
      <p aria-live="polite">{message}</p>
      <p className="support-detail">Take any time you need. Margaret is a fictional resident. You can leave the exercise and speak directly with your trainer or supervisor.</p>
      {error && <p className="error" role="alert">{error}</p>}
      {voice.error && <p className="notice" role="status">{voice.error}</p>}
      {session?.safety === "uncertain" && !localSupport && <div className="row">
        <button disabled={busy} className="button secondary" onClick={() => clarify(true)}>I was speaking in role</button>
        <button disabled={busy} className="button secondary" onClick={() => clarify(false)}>I need support</button>
      </div>}
      <div className="row">
        <button disabled={busy} className="button primary" onClick={exit}><ArrowLeft size={17}/> Exit and clear session</button>
        <button className="button secondary" onClick={() => voice.speak(message)}><Volume2 size={17}/> Read aloud</button>
      </div>
      {error && <Link className="text-link" href="/">Return home</Link>}
    </section>
  </div>;
}
