import { describe, expect, it, vi } from "vitest";
import { api, ApiError } from "../lib/api";

describe("session API client", () => {
  it("sends authorization without putting the token in the URL", async () => {
    const fetch = vi.fn(async () => new Response(JSON.stringify({
      id: "a", status: "active", safety: "clear", support: null, started_at: 1, messages: [], mode: "mock",
    })));
    vi.stubGlobal("fetch", fetch);
    await expect(api.read({ id: "a", token: "hidden" })).resolves.toMatchObject({ status: "active" });
    expect(fetch).toHaveBeenCalledWith(expect.stringMatching(/\/sessions\/a$/),
      expect.objectContaining({ cache: "no-store", headers: expect.any(Headers) }));
    const [, init] = fetch.mock.calls[0] as unknown as [string, RequestInit];
    expect(new Headers(init.headers).get("Authorization")).toBe("Bearer hidden");
    vi.unstubAllGlobals();
  });
  it("gives a recoverable error on an expired session", async () => {
    vi.stubGlobal("fetch", async () => new Response(JSON.stringify({
      error: { detail: "Session expired", code: "session_missing" },
    }), { status: 404 }));
    await expect(api.read({ id: "a", token: "test" })).rejects.toEqual(new ApiError("Session expired", "session_missing"));
    vi.unstubAllGlobals();
  });
});
