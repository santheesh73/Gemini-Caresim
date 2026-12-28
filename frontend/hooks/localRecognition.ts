import type { Recognition } from "./useVoice";

export const LOCAL_RECORDING_SECONDS = 14;

export function localRecognition(transcribe: (audio: Blob, signal: AbortSignal) => Promise<string>): Recognition {
  let recorder: MediaRecorder | undefined;
  let input: MediaStream | undefined;
  let stopped = false;
  let recordingLimit: number | undefined;
  const controller = new AbortController();
  const parts: Blob[] = [];
  const capture: Recognition = {
    lang: "en", continuous: false, interimResults: false,
    onresult: null, onend: null, onerror: null,
    start() {
      void navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: false },
      }).then((stream) => {
        input = stream;
        if (stopped) { stream.getTracks().forEach((track) => track.stop()); return; }
        recorder = new MediaRecorder(stream, { audioBitsPerSecond: 32_000 });
        recorder.ondataavailable = ({ data }) => { if (data.size) parts.push(data); };
        recorder.onstop = () => {
          window.clearTimeout(recordingLimit);
          stream.getTracks().forEach((track) => track.stop());
          if (controller.signal.aborted) return;
          capture.onprocessing?.();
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
          window.clearTimeout(recordingLimit);
          controller.abort();
          stream.getTracks().forEach((track) => track.stop());
          if (!stopped) {
            capture.onerror?.({ error: "audio-capture" });
            capture.onend?.();
          }
        };
        recorder.start();
        recordingLimit = window.setTimeout(() => capture.stop(), LOCAL_RECORDING_SECONDS * 1000);
        capture.onstart?.();
      }).catch((error) => {
        input?.getTracks().forEach((track) => track.stop());
        if (stopped) return;
        capture.onerror?.({ error: error?.name === "NotAllowedError" ? "not-allowed" : "audio-capture" });
        capture.onend?.();
      });
    },
    stop() {
      stopped = true;
      window.clearTimeout(recordingLimit);
      if (recorder?.state === "recording") recorder.stop();
      else if (!recorder) capture.onend?.();
    },
    abort() {
      controller.abort();
      window.clearTimeout(recordingLimit);
      stopped = true;
      if (recorder?.state === "recording") recorder.stop();
      input?.getTracks().forEach((track) => track.stop());
    },
  };
  return capture;
}
