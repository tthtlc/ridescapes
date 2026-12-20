"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { errorMessage } from "@/lib/api";
import { Notice, Spinner } from "@/components/ui";

export default function OidcCallbackPage() {
  return (
    <Suspense fallback={<div className="h-32" />}>
      <OidcCallback />
    </Suspense>
  );
}

function OidcCallback() {
  const { loginWithOidc } = useAuth();
  const router = useRouter();
  const params = useParams<{ provider: string }>();
  const searchParams = useSearchParams();
  const provider = typeof params.provider === "string" ? params.provider : "";
  const [error, setError] = useState<string | null>(null);
  // The authorization code and state are single-use; never exchange them twice
  // (React StrictMode re-runs effects in development).
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    const providerError = searchParams.get("error");
    if (providerError) {
      setError(
        searchParams.get("error_description") ||
          "Sign-in was cancelled before it completed. You can try again.",
      );
      return;
    }
    const code = searchParams.get("code");
    const state = searchParams.get("state");
    if (!provider || !code || !state) {
      setError("This sign-in link is incomplete. Start again from the sign-in page.");
      return;
    }

    (async () => {
      try {
        await loginWithOidc(provider, code, state);
        let next = "/";
        try {
          const stored = window.sessionStorage.getItem(`rs_oidc_next:${provider}`);
          window.sessionStorage.removeItem(`rs_oidc_next:${provider}`);
          if (stored && stored.startsWith("/") && !stored.startsWith("//")) next = stored;
        } catch {
          // Fall back to the home page.
        }
        router.replace(next);
      } catch (err) {
        setError(errorMessage(err));
      }
    })();
  }, [loginWithOidc, provider, router, searchParams]);

  return (
    <div>
      <h1 className="mt-2 text-[34px] font-bold leading-[1] tracking-[-0.04em]">
        {error ? "Sign-in incomplete" : "Completing sign-in"}
      </h1>
      {error ? (
        <>
          <Notice tone="error" title="We could not finish signing you in" className="mt-4">
            {error}
          </Notice>
          <p className="mt-4 text-[12.5px] text-muted">
            <Link href="/login" className="link-underline font-semibold text-ink">
              Back to sign in
            </Link>
            . Your password still works.
          </p>
        </>
      ) : (
        <div className="mt-5">
          <Spinner label="Verifying your identity and opening a session…" />
        </div>
      )}
    </div>
  );
}
