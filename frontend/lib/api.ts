import { z } from "zod";

const session = z.object({
  id: z.string(), status: z.enum(["active", "paused", "safety_terminated", "completed"]),
  safety: z.enum(["clear", "uncertain", "distress", "stop_requested", "imminent"]),
  support: z.string().nullable(), started_at: z.number(),
  messages: z.array(z.object({ role: z.enum(["student", "resident"]), text: z.string() })),
  mode: z.enum(["mock", "openai", "gemini"]), fallback: z.boolean().optional(),
});
const created = session.extend({ token: z.string() });
const feedback = z.object({
  summary: z.string(), consent_outcome: z.string(), boundary_violations: z.array(z.string()),
  dimensions: z.array(z.object({ dimension: z.string(), observation: z.string(),
    evidence: z.string().nullable(), alternative: z.string() })),
  timeline: z.array(z.object({ turn: z.number(), signals: z.array(z.string()) })),
  takeaway: z.string(),
  usage: z.object({ provider: z.string(), model: z.string(), calls: z.number(),
    input_tokens: z.number(), output_tokens: z.number(), duration_seconds: z.number(),
    estimated_usd: z.number().nullable() }),
});
const credentials = z.object({ id: z.string(), token: z.string() });
const failure = z.object({ error: z.object({ detail: z.string(), code: z.string() }) });
const url = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api";

export type Session = z.infer<typeof session>;
export type Credentials = z.infer<typeof credentials>;
export type Feedback = z.infer<typeof feedback>;
export class ApiError extends Error {
  constructor(message: string, public code: string) { super(message); }
}

async function request(path: string, options: RequestInit = {}, access?: Credentials) {
  const headers = new Headers(options.headers);
  if (access) headers.set("Authorization", "Bearer " + access.token);
  if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  let response: Response;
  try {
    const timeout = AbortSignal.timeout(path.endsWith("/speech") ? 24000 : 19000);
    const signal = options.signal ? AbortSignal.any([options.signal, timeout]) : timeout;
    response = await fetch(url + path, { ...options, signal, headers, cache: "no-store" });
  } catch (error) {
    if (options.signal?.aborted) throw error;
    throw new ApiError("The simulator could not be reached. Check your connection and try again.", "network");
  }
  if (response.status === 204) return undefined;
  const data: unknown = await response.json().catch(() => undefined);
  if (!response.ok) {
    const parsed = failure.safeParse(data);
    throw new ApiError(parsed.data?.error.detail ?? "The simulator returned an error.",
      parsed.data?.error.code ?? "unknown");
  }
  return data;
}

function path(access: Credentials, suffix = "") {
  return "/sessions/" + encodeURIComponent(access.id) + suffix;
}
export const api = {
  speechAvailable: async () => z.object({ local_speech: z.boolean().default(false) })
    .parse(await request("/health")).local_speech,
  create: async () => created.parse(await request("/sessions", { method: "POST" })),
  read: async (a: Credentials) => session.parse(await request(path(a), {}, a)),
  action: async (a: Credentials, action: string) => session.parse(
    await request(path(a, "/" + action), { method: "POST" }, a)),
  turn: async (a: Credentials, text: string, turn_id: string, signal: AbortSignal) => session.parse(
    await request(path(a, "/turn"), { method: "POST", body: JSON.stringify({ text, turn_id }), signal }, a)),
  feedback: async (a: Credentials) => feedback.parse(await request(path(a, "/feedback"), {}, a)),
  remove: async (a: Credentials) => request(path(a), { method: "DELETE" }, a),
  transcribe: async (a: Credentials, audio: Blob, signal: AbortSignal) => z.object({ text: z.string() })
    .parse(await request(path(a, "/speech"), { method: "POST", headers: { "Content-Type": audio.type },
      body: audio, signal }, a)).text,
};

const storageKey = "caresim-session";
const stopKey = "caresim-local-stop";
export function rememberStop(access: Credentials) {
  try { sessionStorage.setItem(stopKey, access.id); } catch { /* Zustand retains the stop in this tab. */ }
}
export function isLocallyStopped(access: Credentials) {
  try { return sessionStorage.getItem(stopKey) === access.id; } catch { return false; }
}
export function readAccess() {
  try { return credentials.parse(JSON.parse(sessionStorage.getItem(storageKey) ?? "null")); }
  catch { return null; }
}
export function saveAccess(access: Credentials | null) {
  try {
    if (access) sessionStorage.setItem(storageKey, JSON.stringify(access));
    else {
      sessionStorage.removeItem(storageKey);
      sessionStorage.removeItem(stopKey);
    }
  } catch { /* The in-memory session still works when tab storage is disabled. */ }
}

export const errorMessage = (error: unknown) =>
  error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
