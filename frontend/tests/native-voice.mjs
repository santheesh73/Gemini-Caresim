import { chromium } from "playwright";

const root = process.env.CARESIM_WEB_URL ?? "http://localhost:3000";
const args = ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"];
if (process.env.CARESIM_FAKE_AUDIO) {
  args.push("--use-file-for-fake-audio-capture=" + process.env.CARESIM_FAKE_AUDIO);
}
const browser = await chromium.launch({ args });
try {
  const page = await browser.newPage();
  await page.goto(root + "/briefing");
  await page.getByRole("button", { name: "Test microphone" }).click();
  await page.getByText(/Microphone access verified|Microphone unavailable/).waitFor();
  console.log("Native media API (virtual device):", await page.getByText(/Microphone access verified|Microphone unavailable/).textContent());
  await page.getByRole("button", { name: "Test playback" }).click();
  console.log("Native synthesis:", await page.evaluate(async () => {
    const voices = window.speechSynthesis.getVoices().length;
    const result = await new Promise((resolve) => {
      const speech = new SpeechSynthesisUtterance("CareSim fictional audio test.");
      speech.onend = () => resolve("ended");
      speech.onerror = (event) => resolve(event.error);
      window.speechSynthesis.speak(speech);
      setTimeout(() => { window.speechSynthesis.cancel(); resolve("timed out"); }, 3500);
    });
    return { voices, result };
  }));
  await page.getByRole("button", { name: "Begin session" }).click();
  await page.waitForURL("**/simulation");
  await page.getByRole("button", { name: "Start listening" }).click();
  const outcome = await page.waitForFunction(() => {
    const text = document.querySelector("#reply")?.value;
    const notices = [...document.querySelectorAll(".notice")].map((element) => element.textContent);
    return text ? "Speech transcript received" : notices.find((notice) => /Speech recognition|No speech|Microphone/.test(notice ?? ""));
  }, undefined, { timeout: 18000 }).then((value) => value.jsonValue()).catch(() => "No speech service result");
  console.log("Native recognition (virtual device):", outcome);
  await page.getByRole("button", { name: "Safety stop" }).click();
  await page.getByRole("button", { name: "Exit and clear session" }).click();
} finally {
  await browser.close();
}
