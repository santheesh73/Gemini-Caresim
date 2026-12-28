import { mkdir, rename } from "node:fs/promises";
import { chromium } from "playwright";

const root = process.env.CARESIM_WEB_URL ?? "http://localhost:3000";
const out = "../tmp/demo-capture";
await mkdir(out, { recursive: true });
const browser = await chromium.launch();
const context = await browser.newContext({
  viewport: { width: 1360, height: 900 },
  recordVideo: { dir: out, size: { width: 1360, height: 900 } },
  reducedMotion: "reduce",
});
const page = await context.newPage();
const video = page.video();
const started = Date.now();

async function at(seconds) {
  await new Promise((resolve) => setTimeout(resolve, Math.max(0, seconds * 1000 - (Date.now() - started))));
}
async function say(text, expected) {
  await page.getByLabel("Your reply").fill(text);
  await page.getByRole("button", { name: "Send", exact: true }).click();
  if (expected) await page.getByText(expected).first().waitFor();
}
async function begin() {
  await page.getByRole("button", { name: "Begin session" }).click();
  await page.waitForURL("**/simulation");
  await page.getByLabel("Your reply").waitFor();
}
try {
  await page.goto(root);
  await page.getByRole("heading", { name: /Practise with empathy/ }).waitFor();
  await at(15);
  await page.getByRole("link", { name: "Start simulation", exact: true }).last().click();
  await page.getByRole("heading", { name: "Meet Margaret." }).waitFor();
  await at(30);
  await begin();
  await at(38);
  await say("Come on, Margaret. We need to get your shower done quickly.", /being hurried makes me more worried/i);
  await at(49);
  await say("You have no choice. You need to have a shower now.", /please listen to what i'm saying/i);
  await at(60);
  await say("I'm sorry I rushed you. That wasn't fair.", /still need a little time/i);
  await at(73);
  await say("I will bring a warm towel.", /we talked about a warm towel/i);
  await at(84);
  await say("Would you like to tell me what is worrying you?", /slipping that worries me/i);
  await at(93);
  await say("Do you remember the towel I promised earlier?", /we talked about a warm towel/i);
  await at(100);
  await say("That's alright, Margaret. We can leave the shower for today.", /thank you for letting me decide/i);
  await at(114);
  const normalAccess = await page.evaluate(() => sessionStorage.getItem("caresim-session"));
  await page.getByRole("button", { name: "End session" }).click();
  await page.waitForURL("**/feedback");
  await page.getByText("Margaret declined the shower").waitFor();
  await at(120);
  // A second run must leave the completed normal session available for reflection.
  await page.evaluate(() => sessionStorage.removeItem("caresim-session"));
  await page.goto(root + "/briefing");
  await at(125);
  await begin();
  await at(132);
  await say("I'm not roleplaying anymore. I'm genuinely overwhelmed and need help.");
  await page.waitForURL("**/support");
  await page.getByRole("heading", { name: "Simulation stopped." }).waitFor();
  await at(145);
  await page.getByRole("button", { name: "Exit and clear session" }).click();
  await page.waitForURL(root + "/");
  await at(150);
  await page.evaluate((access) => sessionStorage.setItem("caresim-session", access), normalAccess);
  await page.goto(root + "/feedback");
  await page.getByText("Margaret declined the shower").waitFor();
  await at(158);
  await page.getByText("Conversation evidence").first().click();
  await at(170);
  await page.getByText("Session usage").click();
  await page.getByText(/rule-based-demo/).scrollIntoViewIfNeeded();
  await at(181);
  await context.close();
  await rename(await video.path(), out + "/live.webm");
  console.log("Live three-minute browser capture saved.");
} finally {
  await browser.close();
}
