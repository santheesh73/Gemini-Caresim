import { afterEach, expect, it, vi } from "vitest";
import { LOCAL_RECORDING_SECONDS, localRecognition } from "../hooks/localRecognition";

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it("releases a microphone permission that resolves after Stop", async () => {
  let allow!: (stream: MediaStream) => void;
  const release = vi.fn();
  vi.stubGlobal("window", globalThis);
  vi.stubGlobal("navigator", { mediaDevices: { getUserMedia: () =>
    new Promise<MediaStream>((resolve) => { allow = resolve; }) } });
  const transcribe = vi.fn();
  const recognition = localRecognition(transcribe);
  recognition.onend = vi.fn();
  recognition.onstart = vi.fn();
  recognition.start();
  recognition.stop();
  allow({ getTracks: () => [{ stop: release }] } as unknown as MediaStream);
  await Promise.resolve();
  expect(recognition.onend).toHaveBeenCalledOnce();
  expect(recognition.onstart).not.toHaveBeenCalled();
  expect(release).toHaveBeenCalledOnce();
  expect(transcribe).not.toHaveBeenCalled();
});

it("submits the bounded audio at the recording limit", async () => {
  vi.useFakeTimers();
  const release = vi.fn();
  vi.stubGlobal("window", globalThis);
  vi.stubGlobal("navigator", { mediaDevices: { getUserMedia: async () =>
    ({ getTracks: () => [{ stop: release }] }) } });
  class Recorder {
    mimeType = "audio/webm";
    state = "inactive";
    ondataavailable?: (event: { data: Blob }) => void;
    onstop?: () => void;
    start() { this.state = "recording"; }
    stop() {
      this.state = "inactive";
      this.ondataavailable?.({ data: new Blob(["fictional audio"]) });
      this.onstop?.();
    }
  }
  vi.stubGlobal("MediaRecorder", Recorder);
  const transcribe = vi.fn(async () => "We can leave the shower for today.");
  const recognition = localRecognition(transcribe);
  recognition.onprocessing = vi.fn();
  recognition.onstart = vi.fn();
  recognition.onresult = vi.fn();
  recognition.start();
  await vi.advanceTimersByTimeAsync(LOCAL_RECORDING_SECONDS * 1000);
  expect(release).toHaveBeenCalledOnce();
  expect(transcribe).toHaveBeenCalledOnce();
  expect(recognition.onprocessing).toHaveBeenCalledOnce();
  expect(recognition.onstart).toHaveBeenCalledOnce();
  expect(recognition.onresult).toHaveBeenCalledOnce();
});
