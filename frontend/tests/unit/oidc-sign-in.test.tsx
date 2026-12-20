import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { OidcSignIn } from "@/components/oidc-sign-in";

const AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth?state=state-1";

function jsonResponse(body: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  } as Response;
}

function stubApi(providers: unknown[]) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.startsWith("/api/v1/auth/oidc/providers")) {
      return jsonResponse({ providers });
    }
    if (url.startsWith("/api/v1/auth/oidc/google/authorize")) {
      return jsonResponse({ authorization_url: AUTHORIZE_URL });
    }
    return jsonResponse({ error: { code: "not_found", message: "Not found" } }, 404);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const GOOGLE = {
  id: "google",
  display_name: "Google",
  authorize_url: "https://accounts.google.com/o/oauth2/v2/auth",
};

afterEach(() => {
  vi.unstubAllGlobals();
  window.sessionStorage.clear();
});

describe("OidcSignIn", () => {
  it("offers Google and preserves a same-origin next path", async () => {
    stubApi([GOOGLE]);
    const navigate = vi.fn();
    render(<OidcSignIn next="/planner" navigate={navigate} />);

    await userEvent.click(await screen.findByRole("button", { name: /continue with google/i }));

    await waitFor(() => expect(navigate).toHaveBeenCalledWith(AUTHORIZE_URL));
    expect(window.sessionStorage.getItem("rs_oidc_next:google")).toBe("/planner");
  });

  it("stays hidden when no provider is configured", async () => {
    const fetchMock = stubApi([]);
    render(<OidcSignIn />);

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(screen.queryByRole("button", { name: /continue with/i })).not.toBeInTheDocument();
  });

  it("drops an off-site next destination", async () => {
    stubApi([GOOGLE]);
    const navigate = vi.fn();
    render(<OidcSignIn next="//evil.example" navigate={navigate} />);

    await userEvent.click(await screen.findByRole("button", { name: /continue with google/i }));

    await waitFor(() => expect(navigate).toHaveBeenCalledWith(AUTHORIZE_URL));
    expect(window.sessionStorage.getItem("rs_oidc_next:google")).toBeNull();
  });
});
