"use client";

import Link from "next/link";
import { AudioLines, CircleStop, Clock3, Mic, Pause, Play, RotateCcw, Send, Volume2, VolumeX } from "lucide-react";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useRef, useState } from "react";
import { Portrait, Step } from "@/components/shell";
import { useAudioLevel } from "@/hooks/useAudioLevel";
import { useVoice } from "@/hooks/useVoice";
import { api, errorMessage, isLocallyStopped, readAccess, rememberStop } from "@/lib/api";
import { useSimulation } from "@/lib/store";

const bars = [9, 17, 12, 26, 17, 32, 22, 38, 28, 19, 27, 13, 19, 10];

function elapsed(start: number, now: number) {
  const seconds = Math.max(0, Math.floor(now / 1000 - start));
  return `${Math.floor(seconds / 60).toString().padStart(2, "0")}:${(seconds % 60).toString().padStart(2, "0")}`;
}

export default function Simulation() {
  const router = useRouter();
  const { access, session, setAccess, setSession, setLocalSupport } = useSimulation();
  const [loading, setLoading] = useState(true);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [processing, setProcessing] = useState(false);
  const [changing, setChanging] = useState(false);
  const [now, setNow] = useState(0);
  const [localSpeech, setLocalSpeech] = useState(false);
  const voice = useVoice(setDraft, localSpeech && access
    ? (audio, signal) => api.transcribe(access, audio, signal) : undefined);
  useEffect(() => {
    let mounted = true;
    void api.speechAvailable().then((value) => {
      if (mounted) setLocalSpeech(value);
    }).catch(() => {});
    return () => { mounted = false; };
  }, []);
  const audioLevel = useAudioLevel(voice.listening && !localSpeech);
  const generation = useRef<AbortController | null>(null);
  const retry = useRef<{ text: string; id: string } | null>(null);
  const booted = useRef(false);
  const stopping = useRef(false);
  const revision = useRef(0);
  const voiceRef = useRef(voice.speak);
  useEffect(() => { voiceRef.current = voice.speak; }, [voice.speak]);
  useEffect(() => {
    if (booted.current) return;
    booted.current = true;
    const stored = access ?? readAccess();
    if (!stored) { setLoading(false); return; }
    if (!access) setAccess(stored);
    if (useSimulation.getState().localSupport || isLocallyStopped(stored)) {
      setLocalSupport(true);
      router.replace("/support");
      return;
    }
    const current = revision.current;
    api.read(stored).then((next) => {
      if (revision.current !== current) return;
      setSession(next);
      if (next.safety !== "clear") router.replace("/support");
      else if (next.status === "completed") router.replace("/feedback");
      else if (next.status === "active" && next.messages.length === 1) voiceRef.current(next.messages[0].text);
    }).catch((error) => { if (revision.current === current) setError(errorMessage(error)); })
      .finally(() => { if (revision.current === current) setLoading(false); });
  }, [access, router, setAccess, setLocalSupport, setSession]);
  useEffect(() => {
    setNow(Date.now());
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  useEffect(() => () => { generation.current?.abort(); }, []);

  const caption = session?.messages.findLast((message) => message.role === "resident")?.text;
  const paused = session?.status === "paused";
  const active = session?.status === "active" && !loading && !changing;
  const status = paused ? "Paused" : processing ? "Margaret is thinking" : voice.listening ?
    "Listening" : voice.transcribing ? "Transcribing" : voice.speaking ? "Margaret is speaking" : "Ready when you are";
  function interrupt() {
    revision.current++;
    generation.current?.abort(); generation.current = null;
    setProcessing(false); voice.cancel();
  }
  async function send(event: FormEvent) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || !access || !active || generation.current || voice.listening || voice.transcribing) return;
    const controller = new AbortController();
    generation.current = controller; voice.cancel();
    setProcessing(true); setError("");
    const id = retry.current?.text === text ? retry.current.id : crypto.randomUUID();
    retry.current = { id, text };
    try {
      const next = await api.turn(access, text, id, controller.signal);
      if (controller.signal.aborted) return;
      setSession(next); setDraft(""); retry.current = null;
      if (next.safety !== "clear") {
        interrupt(); router.replace("/support");
      } else {
        const message = next.messages.at(-1);
        if (message?.role === "resident") voice.speak(message.text);
      }
    } catch (error) {
      if (!controller.signal.aborted) setError(errorMessage(error));
    } finally {
      if (generation.current === controller) { generation.current = null; setProcessing(false); }
    }
  }
  async function control(action: "pause" | "resume" | "end") {
    if (!access || changing || stopping.current) return;
    interrupt(); setChanging(true); setError("");
    const current = revision.current;
    try {
      const next = await api.action(access, action);
      if (revision.current !== current) return;
      setSession(next);
      if (next.status === "completed") router.replace("/feedback");
    } catch (error) {
      if (revision.current === current) setError(errorMessage(error));
    } finally { if (revision.current === current) setChanging(false); }
  }
  function safetyStop() {
    if (stopping.current) return;
    stopping.current = true;
    interrupt(); setLocalSupport(true);
    if (access) {
      rememberStop(access);
      // Keep the stop request running across route navigation.
      void api.action(access, "stop").then(setSession).catch(() => {});
    }
    router.replace("/support");
  }

  return <div className="wrap workspace">
    <Step current={2}/>
    <div className="simulation-heading">
      <div><p className="eyebrow">Live simulation</p><h1>A conversation with <em>Margaret.</em></h1></div>
      <button className="button danger" onClick={safetyStop}><CircleStop size={17}/> Safety stop</button>
    </div>
    {loading && <p role="status">Restoring your session…</p>}
    {error && <p className="error" role="alert">{error}</p>}
    {!loading && !session && <p>No active session. <Link className="text-link" href="/briefing">Open the briefing</Link></p>}
    {session && <div className="live-grid">
      <section className="card live-resident">
        <Portrait priority />
        <div className="live-resident-label"><div><h2>Margaret</h2><span>82 · Fictional resident</span></div>
          <span className="timer"><Clock3 size={16}/>{elapsed(session.started_at, now)}</span></div>
      </section>
      <section className="card live-console" aria-label="Conversation controls">
        <div className="console-top">
          <span className="status" role="status"><span className="dot"/>{status}</span>
          {session.mode === "mock" && <span className="mode">Demo mode</span>}
        </div>
        <div className="wave" aria-hidden="true" data-active={voice.listening || voice.speaking}>
          {bars.map((height, i) => <i key={i} style={{
            height: height * (1 + audioLevel * 0.45), animationDelay: `${i * 48}ms`,
          }}/>)}
        </div>
        <p className="caption" aria-live="polite">“{caption}”</p>
        {session.fallback && <p className="notice">A built-in resident reply was used for this turn.</p>}
        <div className="voice-controls">
          <button className="icon-button" aria-label="Replay Margaret’s reply" title="Replay reply"
            disabled={!active || !caption || processing || voice.listening || voice.transcribing || voice.muted}
            onClick={() => caption && voice.speak(caption)}><RotateCcw size={20}/></button>
          <button className="mic-button" aria-pressed={voice.listening} disabled={!active || processing || voice.transcribing}
            aria-label={voice.listening ? "Stop listening" : "Start listening"} onClick={voice.toggleMicrophone}><Mic size={27}/></button>
          <button className="icon-button" aria-label={voice.muted ? "Unmute voice" : "Mute voice"}
            onClick={voice.toggleMute}>{voice.muted ? <VolumeX size={21}/> : <Volume2 size={21}/>}</button>
        </div>
        <label className="volume-control">Voice volume<input type="range" min="0" max="1" step="0.05"
          value={voice.volume} onChange={(event) => voice.setVolume(Number(event.target.value))}/></label>
        <p className="fine voice-hint"><AudioLines size={15}/> {voice.listening ? "Listening. Press the microphone to stop." :
          localSpeech ? "Local transcription is available. Recording stops after 14 seconds. You can also type a reply." :
          "Tap the microphone, or type a reply."}</p>
        {voice.interim && <p className="interim" aria-live="polite">{voice.interim}</p>}
        {voice.error && <p className="notice" role="status">{voice.error}</p>}
        <form className="reply-form" onSubmit={send}>
          <label htmlFor="reply">Your reply</label>
          <div><textarea id="reply" value={draft} onChange={(event) => setDraft(event.target.value)}
            placeholder="Type your reply or review recognized speech…" rows={2} maxLength={600}
            disabled={!active || processing}/>
            <button className="button primary" disabled={!active || processing || !draft.trim() || voice.listening || voice.transcribing}>
              Send <Send size={15}/></button></div>
        </form>
        <div className="console-bottom">
          <button className="button secondary" disabled={changing || loading} onClick={() => control(paused ? "resume" : "pause")}>
            {paused ? <Play size={16}/> : <Pause size={16}/>} {paused ? "Resume" : "Pause"}</button>
          <button className="button secondary" disabled={changing || loading} onClick={() => control("end")}>End session</button>
        </div>
      </section>
      <details className="card transcript"><summary>Conversation transcript <span>{session.messages.length} messages</span></summary>
        <ol>{session.messages.map((message, i) => <li key={i}><b>{message.role === "student" ? "You" : "Margaret"}</b><p>{message.text}</p></li>)}</ol>
      </details>
    </div>}
  </div>;
}
