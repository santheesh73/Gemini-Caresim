import type { Recognition } from "./useVoice";

export function localRecognition(transcribe: (audio: Blob, signal: AbortSignal) => Promise<string>): Recognition {
  let recorder: MediaRecorder | undefined;
  let input: MediaStream | undefined;
  let stopped = false;
  const controller = new AbortController();
  const parts: Blob[] = [];
  const capture: Recognition = {
    lang: "en", continuous: false, interimResults: false,
    onresult: null, onend: null, onerror: null,
    start() {
      void navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: true },
      }).then((stream) => {
        input = stream;
        if (stopped) { stream.getTracks().forEach((track) => track.stop()); return; }
        recorder = new MediaRecorder(stream, { audioBitsPerSecond: 32_000 });
        recorder.ondataavailable = ({ data }) => { if (data.size) parts.push(data); };
        recorder.onstop = () => {
          stream.getTracks().forEach((track) => track.stop());
          if (controller.signal.aborted) return;
          const blob = new Blob(parts, { type: recorder?.mimeType ?? "audio/webm" });
          void transcribe(blob, controller.signal).then((text) => {
            if (!controller.signal.aborted) capture.onresult?.({
              resultIndex: 0, results: [{ isFinal: true, 0: { transcript: text } }],
            });
          }).catch((error) => {
            if (!controller.signal.aborted) capture.onerror?.({ error: error?.message ?? "audio-capture" });
          }).finally(() => {
            if (!controller.signal.aborted) capture.onend?.();
          });
        };
        recorder.onerror = () => {
          stream.getTracks().forEach((track) => track.stop());
          if (!stopped) {
            capture.onerror?.({ error: "audio-capture" });
            capture.onend?.();
          }
        };
        recorder.start();
      }).catch((error) => {
        input?.getTracks().forEach((track) => track.stop());
        if (stopped) return;
        capture.onerror?.({ error: error?.name === "NotAllowedError" ? "not-allowed" : "audio-capture" });
        capture.onend?.();
      });
    },
    stop() {
      stopped = true;
      if (recorder?.state === "recording") recorder.stop();
      else if (!recorder) capture.onend?.();
    },
    abort() {
      controller.abort();
      stopped = true;
      if (recorder?.state === "recording") recorder.stop();
      input?.getTracks().forEach((track) => track.stop());
    },
  };
  return capture;
}
