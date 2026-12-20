"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { errorMessage } from "@/lib/api";
import { Button, Field, Input, Notice } from "@/components/ui";

export default function RegisterPage() {
  return (
    <Suspense fallback={<div className="h-64" />}>
      <RegisterForm />
    </Suspense>
  );
}

function RegisterForm() {
  const { register } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const next = searchParams.get("next") || "/";
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  return (
    <div>
      <h1 className="mt-2 text-[34px] font-bold leading-[1] tracking-[-0.04em]">Create an account</h1>
      <p className="mt-2 text-[13.5px] leading-relaxed text-ink-soft">
        Keep private photo itineraries, record moderated nature observations, join social rides and control your
        consents. Public routes and evidence stay available without an account.
      </p>
      <form
        className="mt-5 space-y-3"
        onSubmit={async (event) => {
          event.preventDefault();
          setError(null);
          if (password !== confirm) {
            setError("Passwords do not match.");
            return;
          }
          setPending(true);
          try {
            await register({ email, password, display_name: name });
            router.push(next.startsWith("/") ? next : "/");
          } catch (err) {
            setError(errorMessage(err));
          } finally {
            setPending(false);
          }
        }}
      >
        <Field label="Display name" htmlFor="register-name">
          <Input
            id="register-name"
            autoComplete="name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            minLength={2}
            maxLength={60}
            required
          />
        </Field>
        <Field label="Email" htmlFor="register-email">
          <Input
            id="register-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
        </Field>
        <Field label="Password" htmlFor="register-password" hint="At least 10 characters and two character types.">
          <Input
            id="register-password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={10}
            maxLength={256}
            required
          />
        </Field>
        <Field label="Confirm password" htmlFor="register-confirm">
          <Input
            id="register-confirm"
            type="password"
            autoComplete="new-password"
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
            minLength={10}
            maxLength={256}
            required
          />
        </Field>
        {error ? <Notice tone="error">{error}</Notice> : null}
        <Button type="submit" className="w-full" loading={pending}>
          Create account
        </Button>
      </form>
      <p className="mt-4 text-[12.5px] text-muted">
        Already have an account?{" "}
        <Link href={`/login?next=${encodeURIComponent(next)}`} className="link-underline font-semibold text-ink">
          Sign in
        </Link>
        .
      </p>
      <p className="mt-6 text-[10.5px] leading-snug text-muted">
        Accounts start as riders. Hosting a social ride requires a reviewed ride-leader profile. Consents are recorded
        separately from your profile and can be revoked at any time.
      </p>
    </div>
  );
}
