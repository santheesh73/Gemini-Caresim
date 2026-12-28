"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { localRecognition } from "./localRecognition";

type RecognitionEvent = {
  resultIndex: number;
  results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }>;
};
export type Recognition = {
  lang: string; continuous: boolean; interimResults: boolean;
  processLocally?: boolean;
  onstart?: () => void;
  onprocessing?: () => void;
  onresult: ((event: RecognitionEvent) => void) | null;
  onend: (() => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  start: () => void; stop: () => void; abort: () => void;
};
type RecognitionConstructor = {
  new (): Recognition;
  available?: (options: { langs: string[]; processLocally: boolean }) => Promise<string>;
};
type VoiceWindow = Window & {
  SpeechRecognition?: RecognitionConstructor;
  webkitSpeechRecognition?: RecognitionConstructor;
};

async function installedLanguage(engine: RecognitionConstructor) {
  if (!engine.available) return undefined;
  for (const lang of ["en-GB", "en-US"]) {
    try {
      if (await engine.available({ langs: [lang], processLocally: true }) === "available") return lang;
    } catch { return undefined; }
  }
}

export function useVoice(onDraft: (draft: string) => void,
    transcribe?: (audio: Blob, signal: AbortSignal) => Promise<string>) {
  const recognition = useRef<Recognition | null>(null);
  const utterance = useRef<SpeechSynthesisUtterance | null>(null);
  const recognitionTimeout = useRef<number | undefined>(undefined);
  const playbackTimeout = useRef<number | undefined>(undefined);
  const [listening, setListening] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState("");
  const [volume, setVolume] = useState(0.85);
  const [muted, setMuted] = useState(false);
  const draftCallback = useRef(onDraft);
  useEffect(() => { draftCallback.current = onDraft; }, [onDraft]);

  const cancelSpeech = useCallback(() => {
    utterance.current = null;
    window.clearTimeout(playbackTimeout.current);
    window.speechSynthesis?.cancel();
    setSpeaking(false);
  }, []);

  const cancel = useCallback(() => {
    const request = recognition.current;
    recognition.current = null;
    window.clearTimeout(recognitionTimeout.current);
    request?.abort();
    setListening(false);
    setTranscribing(false);
    setInterim("");
    cancelSpeech();
  }, [cancelSpeech]);

  useEffect(() => () => {
    recognition.current?.abort();
    recognition.current = null;
    utterance.current = null;
    window.clearTimeout(recognitionTimeout.current);
    window.clearTimeout(playbackTimeout.current);
    window.speechSynthesis?.cancel();
  }, []);

  const speak = useCallback((text: string) => {
    cancelSpeech();
    if (muted) return;
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
      setError("Voice playback is unavailable. You can read every reply in the captions.");
      return;
    }
    setError("");
    const speech = new SpeechSynthesisUtterance(text);
    speech.lang = "en-GB"; speech.rate = 0.91; speech.volume = volume;
    const voices = window.speechSynthesis.getVoices();
    speech.voice = voices.find((voice) => voice.localService && voice.lang === "en-GB") ??
      voices.find((voice) => voice.localService && voice.lang.startsWith("en")) ?? null;
    utterance.current = speech;
    speech.onstart = () => {
      if (utterance.current !== speech) return;
      window.clearTimeout(playbackTimeout.current);
      setSpeaking(true);
    };
    speech.onend = () => {
      if (utterance.current !== speech) return;
      window.clearTimeout(playbackTimeout.current);
      utterance.current = null;
      setSpeaking(false);
    };
    speech.onerror = () => {
      if (utterance.current !== speech) return;
      window.clearTimeout(playbackTimeout.current);
      utterance.current = null;
      setSpeaking(false);
      setError("Voice playback did not start. Use Replay or read the captions.");
    };
    playbackTimeout.current = window.setTimeout(() => {
      if (utterance.current !== speech) return;
      cancelSpeech();
      setError("Voice playback did not start. Use Replay or read the captions.");
    }, 4500);
    window.speechSynthesis.speak(speech);
  }, [cancelSpeech, muted, volume]);

  async function toggleMicrophone() {
    if (recognition.current) {
      if (!transcribing) {
        setListening(false);
        setTranscribing(true);
        recognition.current.stop();
      }
      return;
    }
    const browser = window as VoiceWindow;
    const SpeechRecognition = browser.SpeechRecognition ?? browser.webkitSpeechRecognition;
    if (!SpeechRecognition && !transcribe) {
      setError("Speech recognition is unavailable in this browser. Type your reply below.");
      return;
    }
    cancelSpeech();
    setError("");
    const request = transcribe ? localRecognition(transcribe) : new (SpeechRecognition as RecognitionConstructor)();
    recognition.current = request;
    request.onstart = () => {
      if (recognition.current === request) setListening(true);
    };
    request.lang = "en-GB"; request.continuous = false; request.interimResults = true;
    let finalText = "";
    let failed = false;
    request.onresult = (event) => {
      if (recognition.current !== request) return;
      let preview = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const result = event.results[i];
        if (result.isFinal) finalText += result[0].transcript + " ";
        else preview += result[0].transcript + " ";
      }
      setInterim((finalText + preview).trim());
    };
    request.onprocessing = () => {
      if (recognition.current !== request) return;
      window.clearTimeout(recognitionTimeout.current);
      setListening(false);
      setTranscribing(true);
    };
    request.onerror = (event) => {
      if (recognition.current !== request) return;
      failed = true;
      setError(event.error === "not-allowed"
        ? "Microphone permission was denied. Check browser permissions or type your reply."
        : transcribe && event.error.includes(" ") ? event.error
        : "Speech recognition did not complete. Try again or type your reply.");
    };
    request.onend = () => {
      if (recognition.current !== request) return;
      window.clearTimeout(recognitionTimeout.current);
      recognition.current = null;
      setListening(false); setTranscribing(false); setInterim("");
      if (finalText.trim()) draftCallback.current(finalText.trim().slice(0, 600));
      else if (!failed) setError("No speech was captured. Try again or type your reply.");
    };
    try {
      if (SpeechRecognition && "processLocally" in request) {
        const language = await installedLanguage(SpeechRecognition);
        if (recognition.current !== request) return;
        if (language) {
          request.lang = language;
          request.processLocally = true;
        }
      }
      request.start();
      if (!transcribe) setListening(true);
      recognitionTimeout.current = window.setTimeout(() => {
        if (recognition.current !== request) return;
        recognition.current = null;
        request.abort();
        setListening(false); setTranscribing(false); setInterim("");
        if (finalText.trim()) draftCallback.current(finalText.trim().slice(0, 600));
        else setError("Speech recognition timed out. Try again or type your reply.");
      }, transcribe ? 29000 : 15000);
    }
    catch {
      recognition.current = null;
      setError("The microphone could not start. Try again or type your reply.");
    }
  }
  function toggleMute() {
    if (!muted) cancelSpeech();
    setMuted(!muted);
  }
  return { listening, transcribing, speaking, interim, error, volume, muted,
    setVolume, toggleMute, speak, cancel, toggleMicrophone };
}
