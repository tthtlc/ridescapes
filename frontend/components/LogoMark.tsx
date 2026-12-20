import { cn } from "@/lib/cn";

export function LogoMark({ className, size = 32 }: { className?: string; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      className={cn("flex-none", className)}
      aria-hidden
      focusable="false"
    >
      <rect width="32" height="32" rx="3" fill="var(--rail)" />
      <path
        d="M6 22.5c4.5 0 5.5-13 10-13s6.5 8 10 8"
        fill="none"
        stroke="var(--rail-ink)"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <path
        d="M6 26c4.5 0 5.5-13 10-13"
        fill="none"
        stroke="var(--path)"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
      <circle cx="6" cy="22.5" r="2.2" fill="var(--rail-ink)" />
      <circle cx="26" cy="17.5" r="2.2" fill="var(--path)" />
    </svg>
  );
}
