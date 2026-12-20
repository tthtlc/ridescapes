"use client";

import { forwardRef, useId } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, Info, Loader2, XCircle } from "lucide-react";
import { cn } from "@/lib/cn";

export function buttonClass(
  variant: "primary" | "secondary" | "ghost" | "danger" = "primary",
  size: "md" | "sm" = "md",
  className?: string,
) {
  return cn(
    "btn",
    {
      "btn-primary": variant === "primary",
      "btn-secondary": variant === "secondary",
      "btn-ghost": variant === "ghost",
      "btn-danger": variant === "danger",
      "min-h-[36px] px-3 py-1.5 text-[13px]": size === "sm",
    },
    className,
  );
}

export const Button = forwardRef<
  HTMLButtonElement,
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: "primary" | "secondary" | "ghost" | "danger";
    size?: "md" | "sm";
    loading?: boolean;
  }
>(function Button({ className, variant = "primary", size = "md", loading, children, disabled, ...props }, ref) {
  return (
    <button
      ref={ref}
      className={buttonClass(variant, size, className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? <Loader2 size={16} className="animate-spin" aria-hidden /> : null}
      {children}
    </button>
  );
});

export function ButtonLink({
  href,
  variant = "primary",
  size = "md",
  className,
  children,
  ...props
}: React.ComponentProps<typeof Link> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "md" | "sm";
}) {
  return (
    <Link href={href} className={buttonClass(variant, size, className)} {...props}>
      {children}
    </Link>
  );
}

export function Field({
  label,
  hint,
  error,
  required,
  htmlFor,
  children,
  className,
}: {
  label: string;
  hint?: React.ReactNode;
  error?: string | null;
  required?: boolean;
  htmlFor?: string;
  children: React.ReactNode;
  className?: string;
}) {
  const fallbackId = useId();
  const id = htmlFor ?? fallbackId;
  return (
    <div className={cn("min-w-0", className)}>
      <label className="field-label" htmlFor={id}>
        {label}
        {required ? <span className="ml-1 text-danger">*</span> : null}
      </label>
      {children}
      {hint ? (
        <p className="field-hint" id={`${id}-hint`}>
          {hint}
        </p>
      ) : null}
      {error ? (
        <p className="mt-1 text-[13px] font-medium text-danger" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}

export const Input = forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  function Input({ className, ...props }, ref) {
    return <input ref={ref} className={cn("field", className)} {...props} />;
  },
);

export const Textarea = forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  function Textarea({ className, ...props }, ref) {
    return <textarea ref={ref} className={cn("field min-h-28 resize-y", className)} {...props} />;
  },
);

export const Select = forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  function Select({ className, children, ...props }, ref) {
    return (
      <select ref={ref} className={cn("field appearance-none pr-9", className)} {...props}>
        {children}
      </select>
    );
  },
);

export function Checkbox({
  label,
  description,
  className,
  ...props
}: React.InputHTMLAttributes<HTMLInputElement> & { label: React.ReactNode; description?: React.ReactNode }) {
  return (
    <label className={cn("flex cursor-pointer items-start gap-3 py-1.5", className)}>
      <input
        type="checkbox"
        className="mt-0.5 h-[18px] w-[18px] flex-none rounded-[2px] border border-rule-strong bg-surface"
        style={{ accentColor: "var(--ink)" }}
        {...props}
      />
      <span className="min-w-0">
        <span className="block text-[14px] font-medium leading-snug text-ink">{label}</span>
        {description ? <span className="mt-0.5 block text-[13px] leading-snug text-muted">{description}</span> : null}
      </span>
    </label>
  );
}

export function Notice({
  tone = "info",
  title,
  children,
  className,
}: {
  tone?: "info" | "warning" | "error" | "success";
  title?: string;
  children: React.ReactNode;
  className?: string;
}) {
  const Icon = { info: Info, warning: AlertTriangle, error: XCircle, success: CheckCircle2 }[tone];
  return (
    <div
      className={cn(
        "flex items-start gap-3 rounded-[2px] border px-3.5 py-3 text-[13.5px] leading-relaxed",
        {
          "border-rule bg-panel text-ink-soft": tone === "info",
          "border-[color-mix(in_srgb,var(--warning)_45%,var(--rule))] bg-[color-mix(in_srgb,var(--warning)_8%,var(--surface))] text-ink-soft":
            tone === "warning",
          "border-[color-mix(in_srgb,var(--danger)_45%,var(--rule))] bg-[color-mix(in_srgb,var(--danger)_7%,var(--surface))] text-ink-soft":
            tone === "error",
          "border-[color-mix(in_srgb,var(--park)_40%,var(--rule))] bg-[color-mix(in_srgb,var(--park)_7%,var(--surface))] text-ink-soft":
            tone === "success",
        },
        className,
      )}
      role={tone === "error" ? "alert" : undefined}
    >
      <Icon
        size={17}
        className={cn("mt-0.5 flex-none", {
          "text-ink-soft": tone === "info",
          "text-warning": tone === "warning",
          "text-danger": tone === "error",
          "text-park": tone === "success",
        })}
        aria-hidden
      />
      <div className="min-w-0">
        {title ? <p className="mb-0.5 font-semibold text-ink">{title}</p> : null}
        {children}
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: React.ReactNode;
  title: string;
  description: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="grid-field flex flex-col items-start gap-3 border border-dashed border-rule-strong bg-surface/60 px-5 py-10">
      {icon ? <div className="text-muted">{icon}</div> : null}
      <h3 className="section-title">{title}</h3>
      <div className="prose-copy max-w-[52ch] text-[15px]">{description}</div>
      {action ? <div className="pt-1">{action}</div> : null}
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("skeleton", className)} aria-hidden />;
}

export function Spinner({ label = "Loading" }: { label?: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-[13px] text-muted" role="status">
      <Loader2 size={15} className="animate-spin" aria-hidden />
      {label}
    </span>
  );
}

export function PageHeader({
  title,
  intro,
  actions,
  aside,
  className,
}: {
  title: string;
  intro?: React.ReactNode;
  actions?: React.ReactNode;
  aside?: React.ReactNode;
  className?: string;
}) {
  return (
    <header className={cn("grid gap-6 pb-7 lg:grid-cols-[minmax(0,1fr)_auto] lg:items-end", className)}>
      <div className="min-w-0">
        <h1 className="page-title">{title}</h1>
        {intro ? <div className="mt-3 max-w-[68ch] text-[15.5px] leading-relaxed text-ink-soft">{intro}</div> : null}
        {actions ? <div className="mt-5 flex flex-wrap items-center gap-2">{actions}</div> : null}
      </div>
      {aside ? <div className="min-w-0 lg:max-w-[360px]">{aside}</div> : null}
    </header>
  );
}

export function SectionHeading({
  title,
  description,
  action,
}: {
  title: string;
  description?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3 border-t border-rule pt-4">
      <div className="min-w-0">
        <h2 className="section-title">{title}</h2>
        {description ? <p className="mt-1 max-w-[65ch] text-[14px] leading-relaxed text-muted">{description}</p> : null}
      </div>
      {action ? <div className="flex-none">{action}</div> : null}
    </div>
  );
}

export function InlineLink({
  href,
  children,
  className,
}: {
  href: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <Link href={href} className={cn("link-underline font-medium text-ink", className)}>
      {children}
    </Link>
  );
}

export function ErrorNote({ error }: { error: unknown }) {
  const message =
    error instanceof Error ? error.message : "Something went wrong. Please try again.";
  return (
    <Notice tone="error" title="That did not complete">
      {message}
    </Notice>
  );
}
