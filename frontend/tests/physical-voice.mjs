import assert from "node:assert/strict";
import { readFile, writeFile, mkdir, copyFile } from "node:fs/promises";
import { chromium } from "playwright";
import { execFileSync } from "node:child_process";

const base = process.env.CARESIM_WEB_URL ?? "http://localhost:3000";
const capture = "../tmp/demo-capture/physical";
const fixture = process.env.CARESIM_TEST_LINE ?? "../tmp/demo-capture/student-phrase.wav";
await mkdir(capture, { recursive: true });
const acousticLine = "data:audio/wav;base64," + (await readFile(fixture)).toString("base64");
const browser = await chromium.launch({
  channel: "chrome", headless: false, ignoreDefaultArgs: ["--mute-audio"],
});
const context = await browser.newContext({
  viewport: { width: 1360, height: 900 },
  recordVideo: { dir: capture, size: { width: 1360, height: 900 } },
  permissions: ["microphone"], reducedMotion: "reduce",
});
const page = await context.newPage();
const videoStarted = Date.now();
let audioStarted = 0;
let clippedAt = 0;
let evidence;
const video = page.video();

try {
  await page.goto(base + "/briefing");
  await page.getByRole("button", { name: "Begin session" }).click();
  await page.waitForURL("**/simulation");
  await page.getByText(/Local transcription is available/).waitFor();
  await page.evaluate(() => {
    const badge = document.createElement("div");
    badge.textContent = "LIVE MICROPHONE TEST  ·  COMPUTER-GENERATED STUDENT LINE THROUGH SPEAKERS";
    badge.style.cssText = "position:fixed;bottom:14px;left:50%;transform:translateX(-50%);background:#234f3e;color:white;padding:8px 14px;border-radius:8px;z-index:20;font:700 13px Segoe UI,sans-serif;white-space:nowrap";
    document.body.appendChild(badge);
  });
  await page.waitForTimeout(5000);
  const physicalDevice = await page.evaluate(async (source) => {
    const audio = new Audio(source);
    audio.preload = "auto";
    window.caresimAcousticSource = audio;
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: true, autoGainControl: false },
    });
    const recorder = new MediaRecorder(stream);
    const pieces = [];
    recorder.ondataavailable = (event) => pieces.push(event.data);
    window.caresimAcousticCapture = () => new Promise((resolve) => {
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.readAsDataURL(new Blob(pieces, { type: recorder.mimeType }));
      };
      recorder.stop();
    });
    recorder.start();
    return stream.getAudioTracks()[0].label;
  }, acousticLine);
  audioStarted = Date.now() - videoStarted;
  assert(physicalDevice && !/fake|virtual/i.test(physicalDevice), physicalDevice);
  await page.getByRole("button", { name: "Start listening" }).click();
  await page.getByText("Listening", { exact: true }).waitFor();
  await page.waitForTimeout(500);
  if (process.env.CARESIM_EXTERNAL_SPEAKER === "1") {
    execFileSync("powershell.exe", ["-NoProfile", "-Command",
      "Add-Type -AssemblyName System.Speech; $voice = New-Object System.Speech.Synthesis.SpeechSynthesizer; $voice.Rate = -2; $voice.Speak('We can leave the shower for today.'); $voice.Dispose()"]);
  } else await page.evaluate(async () => {
    const sample = window.caresimAcousticSource;
    for (let attempt = 0; attempt < 2; attempt++) {
      sample.currentTime = 0;
      await sample.play();
      await new Promise((resolve) => { sample.onended = resolve; });
      if (attempt === 0) await new Promise((resolve) => setTimeout(resolve, 300));
    }
  });
  await page.waitForTimeout(450);
  await page.getByRole("button", { name: "Stop listening" }).click();
  await page.waitForFunction(() => document.querySelector("#reply")?.value.trim(), undefined, { timeout: 16000 });
  const transcript = await page.getByLabel("Your reply").inputValue();
  assert(/shower|leave/i.test(transcript), "The live draft did not contain any key words from the test line.");
  await page.waitForTimeout(1350);
  const reviewed = "We can leave the shower for today.";
  if (transcript.toLowerCase().replace(/[^a-z ]/g, "") !== reviewed.toLowerCase().replace(/[^a-z ]/g, "")) {
    await page.getByLabel("Your reply").fill(reviewed);
    await page.waitForTimeout(850);
  }
  await page.getByRole("button", { name: "Send", exact: true }).click();
  const quote = page.getByText(/Thank you for letting me decide/).first();
  await quote.waitFor();
  await page.getByText("Margaret is speaking", { exact: true }).waitFor();
  const playbackAt = Date.now() - videoStarted;
  await page.getByText("Ready when you are", { exact: true }).waitFor();
  await page.waitForTimeout(500);
  clippedAt = Date.now() - videoStarted;
  evidence = { physicalDevice, transcript, reviewed, reply: await quote.textContent(),
    videoStarted, audioStarted, playbackAt, clippedAt };
  console.log(JSON.stringify(evidence));
} finally {
  if (audioStarted) {
    const content = await page.evaluate(() => window.caresimAcousticCapture()).catch(() => "");
    if (content) await writeFile(capture + "/microphone.webm", Buffer.from(content.split(",")[1], "base64"));
  }
  await context.close();
  if (video) await copyFile(await video.path(), capture + "/browser.webm");
  await browser.close();
  if (evidence) await writeFile(capture + "/evidence.json", JSON.stringify(evidence, null, 2));
}
