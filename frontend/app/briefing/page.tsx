"use client";
import { ArrowRight, AudioLines, CircleCheck, Mic, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Portrait, Step } from "@/components/shell";
import { Button } from "@/components/ui/button";
import { api, errorMessage, readAccess, saveAccess } from "@/lib/api";
import { useSimulation } from "@/lib/store";
import { useVoice } from "@/hooks/useVoice";

export default function Briefing() {
  const router = useRouter();
  const [microphone, setMicrophone] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const requesting = useRef(false);
  const voice = useVoice(() => {});
  async function testMic() {
    if (requesting.current) return;
    requesting.current = true;
    setMicrophone("Waiting for microphone permission…");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      stream.getTracks().forEach((track) => track.stop());
      setMicrophone("Microphone access verified. Speech recognition depends on your browser.");
    } catch {
      setMicrophone("Microphone unavailable. You can continue by typing.");
    } finally { requesting.current = false; }
  }
  async function begin() {
    setBusy(true); setError(""); voice.cancel();
    try {
      const old = useSimulation.getState().access ?? readAccess();
      if (old) await api.remove(old).catch((error) => {
        if (error?.code !== "session_missing") throw error;
      });
      const next = await api.create();
      const access = { id: next.id, token: next.token };
      saveAccess(access);
      useSimulation.getState().setAccess(access);
      useSimulation.getState().setSession(next);
      router.push("/simulation");
    } catch (error) { setError(errorMessage(error)); }
    finally { setBusy(false); }
  }
  return <div className="wrap workspace">
    <Step current={1}/>
    <div className="page-heading"><p className="eyebrow">Scenario briefing</p>
      <h1>Meet <em>Margaret.</em></h1><p>Take a moment to prepare for the conversation.</p></div>
    <div className="brief-grid">
      <section className="card resident-brief"><Portrait priority/><div>
        <p className="eyebrow">Fictional resident</p><h2>Margaret, 82</h2>
        <p>Margaret has mild memory loss and is reluctant to have a shower today.</p>
      </div></section>
      <div className="brief-stack">
        <section className="card padded"><h2>Your role</h2>
          <p>You’re a care student checking in with Margaret about her morning routine. Speak to her as you would in a supervised practice exercise.</p>
          <ul className="check-list">{["Listen to her concerns", "Ask permission and offer meaningful choices", "Respect her decision, including a refusal"].map((item) =>
            <li key={item}><CircleCheck size={18}/>{item}</li>)}</ul>
        </section>
        <section className="card padded"><h2>Check your audio</h2>
          <p>Voice is optional. You can review or edit recognized speech before sending it.</p>
          <div className="row"><button className="button secondary" onClick={testMic}><Mic size={17}/> Test microphone</button>
            <button className="button secondary" onClick={() => voice.speak("Hello. This is the CareSim AI audio check.")}>
              <AudioLines size={17}/> Test playback</button></div>
          <p role="status" className="notice">{microphone}</p>
          <p role="status" className="notice">{voice.error || (voice.speaking ? "Playing test audio…" : "")}</p>
        </section>
        <div className="soft-panel"><ShieldCheck size={22}/><p>Use fictional details only. This exercise supplements trainer-led practice. You can stop at any time. Browser speech and configured AI providers may process what you send.</p></div>
        {error && <p role="alert" className="error">{error}</p>}
        <div><Button onClick={begin} disabled={busy}>{busy ? "Starting…" : "Begin session"} <ArrowRight size={18}/></Button></div>
      </div>
    </div>
  </div>;
}
