"use client";

import { useEffect, useState } from "react";

export function useAudioLevel(listening: boolean) {
  const [level, setLevel] = useState(0);
  useEffect(() => {
    if (!listening || !window.AudioContext || !navigator.mediaDevices?.getUserMedia) return;
    let released = false;
    let stream: MediaStream | undefined;
    let context: AudioContext | undefined;
    let interval: number | undefined;
    void navigator.mediaDevices.getUserMedia({audio: true}).then(async (input) => {
      if (released) { input.getTracks().forEach((track) => track.stop()); return; }
      stream = input;
      context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 256;
      context.createMediaStreamSource(stream).connect(analyser);
      const samples = new Uint8Array(analyser.fftSize);
      await context.resume();
      if (released) return;
      interval = window.setInterval(() => {
        analyser.getByteTimeDomainData(samples);
        const meanSquare = samples.reduce((sum, byte) => sum + ((byte - 128) / 128) ** 2, 0) / samples.length;
        setLevel(Math.min(1, Math.sqrt(meanSquare) * 5));
      }, 65);
    }).catch(() => { /* The status animation remains available without an analyser. */ });
    return () => {
      released = true;
      window.clearInterval(interval);
      stream?.getTracks().forEach((track) => track.stop());
      if (context && context.state !== "closed") void context.close().catch(() => {});
    };
  }, [listening]);
  return listening ? level : 0;
}
