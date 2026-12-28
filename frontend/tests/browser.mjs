import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { chromium } from "playwright";

const root = process.env.CARESIM_WEB_URL ?? "http://localhost:3000";
const browser = await chromium.launch({ executablePath: process.env.CARESIM_CHROMIUM || undefined });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, reducedMotion: "reduce" });
await context.route("**/api/health", async (route) => {
  const response = await route.fetch();
  await route.fulfill({ response, json: { ...await response.json(), local_speech: false } });
});
await context.addInitScript(() => {
  window.voiceTest = { spoken: [], cancelled: 0 };
  class Speech {
    constructor(text) { this.text = text; }
  }
  Object.defineProperty(window, "SpeechSynthesisUtterance", { configurable: true, value: Speech });
  Object.defineProperty(window, "speechSynthesis", { configurable: true, value: {
    cancel() { window.voiceTest.cancelled++; },
    getVoices: () => [],
    speak(speech) { window.voiceTest.spoken.push(speech.text); speech.onstart?.(); },
  } });
  class Recognition {
    start() {
      setTimeout(() => {
        this.onresult?.({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: "I will bring a warm towel." } }] });
        this.onend?.();
      }, 60);
    }
    abort() { this.onend?.(); }
    stop() { this.onend?.(); }
  }
  Object.defineProperty(window, "SpeechRecognition", { configurable: true, value: Recognition });
});

try {
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.goto(root);
  await page.keyboard.press("Tab");
  assert.equal(await page.evaluate(() => document.activeElement?.textContent), "Skip to content");
  await page.evaluate(() => document.activeElement?.blur());
  if (process.env.CARESIM_SCREENSHOTS) {
    await mkdir("../docs/screenshots", { recursive: true });
    await page.screenshot({ path: "../docs/screenshots/landing.png", fullPage: true, animations: "disabled" });
  }
  await page.getByRole("link", { name: "Start simulation", exact: true }).last().click();
  await page.getByRole("heading", { name: "Meet Margaret." }).waitFor();
  await page.getByRole("button", { name: "Begin session" }).click();
  await page.waitForURL("**/simulation");
  await page.waitForFunction(() => window.voiceTest.spoken.some((line) => line.includes("worried I might slip")));
  await page.getByRole("button", { name: "Start listening" }).click();
  await page.waitForFunction(() => document.querySelector("#reply")?.value === "I will bring a warm towel.");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText(/we talked about a warm towel/).first().waitFor();
  if (process.env.CARESIM_SCREENSHOTS) {
    await page.screenshot({ path: "../docs/screenshots/simulation.png", fullPage: true, animations: "disabled" });
  }
  await page.getByRole("button", { name: "Pause", exact: true }).click();
  await page.getByRole("button", { name: "Resume", exact: true }).click();
  await page.reload();
  await page.getByText(/we talked about a warm towel/).first().waitFor();
  await page.getByLabel("Your reply").fill("That's alright, Margaret. We can leave the shower for today.");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.getByText(/thank you for letting me decide/i).first().waitFor();
  await page.getByRole("button", { name: "End session" }).click();
  await page.waitForURL("**/feedback");
  await page.getByText("Margaret declined the shower").waitFor();
  await page.getByRole("button", { name: "Clear session data" }).click();
  await page.getByText("Session data cleared.").waitFor();
  await page.getByRole("link", { name: "Try another session" }).click();
  await page.getByRole("button", { name: "Begin session" }).click();
  await page.waitForURL("**/simulation");
  await page.getByRole("button", { name: "Safety stop" }).click();
  await page.waitForURL("**/support");
  await page.getByRole("heading", { name: "Simulation stopped." }).waitFor();
  await page.waitForFunction(() => window.voiceTest.spoken.some((line) => line.includes("trainer or supervisor")));
  assert((await page.evaluate(() => window.voiceTest.cancelled)) > 0);
  await page.getByRole("button", { name: "Exit and clear session" }).click();
  await page.waitForURL(root + "/");
  await page.setViewportSize({ width: 390, height: 844 });
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "Mobile viewport overflows");
  if (process.env.CARESIM_SCREENSHOTS) {
    await page.screenshot({ path: "../docs/screenshots/landing-mobile.png", fullPage: true, animations: "disabled" });
  }
  await page.getByRole("link", { name: "Start simulation", exact: true }).last().click();
  await page.getByRole("button", { name: "Begin session" }).click();
  await page.waitForURL("**/simulation");
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "Simulation overflows on mobile");
  await page.getByLabel("Your reply").fill("I'm not roleplaying anymore. I'm genuinely overwhelmed and need help.");
  await page.getByRole("button", { name: "Send", exact: true }).click();
  await page.waitForURL("**/support");
  await page.getByRole("heading", { name: "Simulation stopped." }).waitFor();
  assert.deepEqual(errors, []);
  console.log("Chromium passed: mock voice, memory, refresh, pause/resume, feedback, deletion, manual stop, distress, mobile and keyboard.");
} finally {
  await browser.close();
}
