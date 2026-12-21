import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "../auth";
import Login from "../pages/Login";

function mockFetch(handler: (url: string, init?: RequestInit) => Response) {
  return vi.spyOn(globalThis, "fetch").mockImplementation(async (url, init) => handler(String(url), init));
}
const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status });
const setup = () =>
  render(
    <MemoryRouter>
      <AuthProvider>
        <Login />
      </AuthProvider>
    </MemoryRouter>,
  );

afterEach(() => vi.restoreAllMocks());

describe("Login", () => {
  it("validates before calling the API", async () => {
    const spy = mockFetch(() => json(401, { detail: "Not signed in" }));
    setup();
    await screen.findByRole("button", { name: /sign in/i });
    const calls = spy.mock.calls.length;
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    expect(await screen.findByText("Enter a valid email address")).toBeInTheDocument();
    expect(screen.getByText("Enter your password")).toBeInTheDocument();
    expect(spy.mock.calls.length).toBe(calls);
  });

  it("shows the server error on bad credentials", async () => {
    mockFetch((url) => (url.endsWith("/auth/login") ? json(401, { detail: "Invalid email or password" }) : json(401, { detail: "x" })));
    setup();
    await userEvent.type(await screen.findByLabelText(/email/i), "a@example.com");
    await userEvent.type(screen.getByLabelText(/password/i), "wrong-password");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));
    await waitFor(() => expect(screen.getByText("Invalid email or password")).toBeInTheDocument());
  });
});
