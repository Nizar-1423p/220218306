import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api, errorMessage, setUnauthorizedHandler } from "../api";

const respond = (status: number, body: unknown) =>
  vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(status === 204 ? null : JSON.stringify(body), { status }));

afterEach(() => {
  vi.restoreAllMocks();
  setUnauthorizedHandler(null);
});

describe("errorMessage", () => {
  it("uses a string detail", () => expect(errorMessage({ detail: "Nope" }, "x")).toBe("Nope"));
  it("flattens validation errors", () =>
    expect(errorMessage({ detail: [{ loc: ["body", "title"], msg: "Field required" }] }, "x")).toBe("title: Field required"));
  it("falls back", () => expect(errorMessage(null, "fallback")).toBe("fallback"));
});

describe("api", () => {
  it("returns parsed JSON and sends a JSON body", async () => {
    const spy = respond(200, { ok: 1 });
    expect(await api("POST", "/x", { a: 1 })).toEqual({ ok: 1 });
    const init = spy.mock.calls[0][1] as RequestInit;
    expect(init.body).toBe('{"a":1}');
    expect(init.credentials).toBe("same-origin");
  });
  it("throws ApiError with the server message", async () => {
    respond(403, { detail: "Not allowed" });
    await expect(api("GET", "/x")).rejects.toMatchObject({ status: 403, message: "Not allowed" });
  });
  it("calls the unauthorized handler on 401 but not for login", async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    respond(401, { detail: "expired" });
    await expect(api("GET", "/projects")).rejects.toBeInstanceOf(ApiError);
    expect(handler).toHaveBeenCalledTimes(1);
    await expect(api("POST", "/auth/login", {})).rejects.toBeInstanceOf(ApiError);
    expect(handler).toHaveBeenCalledTimes(1);
  });
  it("reports a network failure clearly", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("fail"));
    await expect(api("GET", "/x")).rejects.toMatchObject({ status: 0 });
  });
  it("handles 204", async () => {
    respond(204, null);
    expect(await api("DELETE", "/x")).toBeUndefined();
  });
});
