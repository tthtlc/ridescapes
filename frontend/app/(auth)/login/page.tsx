"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { errorMessage } from "@/lib/api";
import { Button, Field, Input, Notice } from "@/components/ui";
import { OidcSignIn } from "@/components/oidc-sign-in";

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="h-64" />}>
      <LoginForm />
    </Suspense>
  );
}

function LoginForm() {
  const { login, user } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = searchParams.get("next") || "/";
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  if (user) {
    return (
      <div>
        <h1 className="text-[32px] font-bold tracking-[-0.04em]">Already signed in</h1>
        <p className="mt-2 text-[14px] text-muted">Continue as {user.display_name}.</p>
        <Link href={next} className="btn btn-primary mt-4 inline-flex">Continue</Link>
      </div>
    );
  }

  return (
    <div>
      <h1 className="mt-2 text-[34px] font-bold leading-[1] tracking-[-0.04em]">Sign in</h1>
      <p className="mt-2 text-[13.5px] leading-relaxed text-ink-soft">
        Your consents, private itineraries, observations and ride participation live with your account. Public routes
        and sources do not require a sign-in.
      </p>
      <OidcSignIn next={next} />
      <form
        className="mt-5 space-y-3"
        onSubmit={async (event) => {
          event.preventDefault();
          setPending(true);
          setError(null);
          try {
            await login(email, password);
            router.push(next.startsWith("/") ? next : "/");
          } catch (err) {
            setError(errorMessage(err));
          } finally {
            setPending(false);
          }
        }}
      >
        <Field label="Email" htmlFor="login-email">
          <Input
            id="login-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </Field>
        <Field label="Password" htmlFor="login-password">
          <Input
            id="login-password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </Field>
        {error ? <Notice tone="error">{error}</Notice> : null}
        <Button type="submit" className="w-full" loading={pending}>
          Sign in
        </Button>
      </form>
      <p className="mt-4 text-[12.5px] text-muted">
        No account?{" "}
        <Link href={`/register?next=${encodeURIComponent(next)}`} className="link-underline font-semibold text-ink">
          Create one
        </Link>
        .
      </p>
      <details className="mt-6 border-t border-rule pt-3 text-[11.5px] text-muted">
        <summary className="cursor-pointer font-semibold text-ink-soft">Demo accounts</summary>
        <div className="mt-2 space-y-1">
          <p><span className="font-semibold text-ink-soft">Ride leader:</span> aisha.leader@ridescapes.demo</p>
          <p><span className="font-semibold text-ink-soft">Moderator:</span> moderator@ridescapes.demo</p>
          <p><span className="font-semibold text-ink-soft">Rider:</span> chloe.rider@ridescapes.demo</p>
          <p><span className="font-semibold text-ink-soft">Admin:</span> admin@ridescapes.demo</p>
          <p className="pt-1">Password for every demo account: <code className="rounded-[2px] bg-panel px-1 py-0.5">RideSafe!2026</code></p>
          <button
            type="button"
            className="mt-1 text-[11px] font-semibold text-ink underline underline-offset-2"
            onClick={() => {
              setEmail("aisha.leader@ridescapes.demo");
              setPassword("RideSafe!2026");
            }}
          >
            Fill the leader demo account
          </button>
        </div>
      </details>
      <p className="mt-6 text-[10.5px] leading-snug text-muted">
        By signing in you accept the demo terms. Sessions use an HttpOnly refresh cookie and short-lived access tokens.
        Sign out on a shared device.
      </p>
    </div>
  );
}
