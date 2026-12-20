"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ClipboardCheck, X } from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { evidenceMeta, statusLabel } from "@/lib/evidence";
import { cn } from "@/lib/cn";
import type { RouteSection } from "@/lib/types";
import { Button, Field, Notice, Select, Textarea } from "@/components/ui";

const ISSUE_CATEGORIES = [
  { value: "obstruction", label: "Obstruction (branch, vehicle, barrier)" },
  { value: "surface_damage", label: "Surface damage (pothole, gravel, cracks)" },
  { value: "closure", label: "Closure or diversion" },
  { value: "signage", label: "Missing or unclear signage" },
  { value: "other", label: "Other issue" },
];

interface PreviewReviewDialogProps {
  open: boolean;
  section: RouteSection | null;
  start: { lat: number; lng: number };
  end: { lat: number; lng: number };
  signInHref: string;
  onClose: () => void;
  onSubmitted: (section: RouteSection) => void;
}

export function PreviewReviewDialog({
  open,
  section,
  start,
  end,
  signInHref,
  onClose,
  onSubmitted,
}: PreviewReviewDialogProps) {
  const { user, status } = useAuth();
  const [verdict, setVerdict] = useState<"passable" | "issue">("passable");
  const [issueCategory, setIssueCategory] = useState("obstruction");
  const [note, setNote] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  useEffect(() => {
    if (!open) return;
    setVerdict("passable");
    setIssueCategory("obstruction");
    setNote("");
    setPending(false);
    setError(null);
    setSubmitted(false);
  }, [open, section?.id]);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, onClose]);

  if (!open || !section) return null;

  const meta = evidenceMeta(section.source_category);
  const issueNoteMissing = verdict === "issue" && note.trim().length < 5;

  const submit = async () => {
    if (issueNoteMissing) return;
    setPending(true);
    setError(null);
    try {
      await apiFetch("/api/v1/routes/preview/reviews", {
        method: "POST",
        body: {
          route_start: start,
          route_end: end,
          section_name: section.name,
          section_kind: section.section_kind,
          source_category: section.source_category,
          source_segment_ids: section.source_segment_ids ?? [],
          geometry: section.geometry ?? null,
          verdict,
          issue_category: verdict === "issue" ? issueCategory : null,
          note: note.trim() || null,
        },
      });
      setSubmitted(true);
      onSubmitted(section);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setPending(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-[1300] flex items-end justify-center bg-black/60 sm:items-center sm:p-4"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="preview-review-title"
        className="max-h-[92vh] w-full overflow-y-auto border border-rule bg-surface p-5 shadow-[var(--shadow-soft)] sm:max-w-lg"
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted">
              <ClipboardCheck size={12} aria-hidden /> Evidence review
            </p>
            <h2 id="preview-review-title" className="mt-1 text-[20px] font-semibold leading-tight text-ink">
              Review this section
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="grid h-8 w-8 flex-none place-items-center rounded-[2px] hover:bg-panel"
            aria-label="Close review"
          >
            <X size={16} aria-hidden />
          </button>
        </div>

        <div className="mt-3 border border-rule bg-panel/50 p-3">
          <p className="text-[13px] font-semibold text-ink">{section.name}</p>
          <p className="mt-1 text-[11.5px] leading-snug text-muted">
            {meta.label} · {statusLabel(section.evidence_status)} ·{" "}
            {section.source_segment_ids?.length
              ? `${section.source_segment_ids.length} source feature${section.source_segment_ids.length === 1 ? "" : "s"}`
              : "No source segment id"}
          </p>
        </div>

        <p className="mt-3 text-[11.5px] leading-snug text-muted">
          Reviews help moderators prioritise checks. They do not instantly verify a path or replace a field inspection.
        </p>

        {status === "loading" ? (
          <p className="mt-4 text-[12px] text-muted">Checking your session…</p>
        ) : !user ? (
          <div className="mt-4">
            <Notice tone="info">
              Sign in to submit a review. Reviews are tied to your account so moderators can follow up.
            </Notice>
            <Link href={signInHref} className="btn btn-primary mt-3 inline-flex w-full justify-center">
              Sign in to review
            </Link>
            <p className="mt-2 text-[10.5px] leading-snug text-muted">
              You will return to the planner with your start and destination preserved.
            </p>
          </div>
        ) : submitted ? (
          <div className="mt-4">
            <Notice tone="success">
              Review submitted. Thank you — moderators will use it to prioritise evidence checks.
            </Notice>
            <Button type="button" className="mt-3 w-full" onClick={onClose}>
              Done
            </Button>
          </div>
        ) : (
          <div className="mt-4">
            <div className="grid gap-2 sm:grid-cols-2">
              <button
                type="button"
                aria-pressed={verdict === "passable"}
                onClick={() => setVerdict("passable")}
                className={cn(
                  "rounded-[2px] border p-3 text-left",
                  verdict === "passable" ? "border-park bg-panel" : "border-rule hover:border-rule-strong",
                )}
              >
                <span className="block text-[12.5px] font-semibold text-ink">Looks passable</span>
                <span className="mt-0.5 block text-[10.5px] leading-snug text-muted">
                  I checked this section and saw no blocking issue.
                </span>
              </button>
              <button
                type="button"
                aria-pressed={verdict === "issue"}
                onClick={() => setVerdict("issue")}
                className={cn(
                  "rounded-[2px] border p-3 text-left",
                  verdict === "issue" ? "border-warning bg-panel" : "border-rule hover:border-rule-strong",
                )}
              >
                <span className="block text-[12.5px] font-semibold text-ink">Report an issue</span>
                <span className="mt-0.5 block text-[10.5px] leading-snug text-muted">
                  Blocked, damaged, closed, or signed differently.
                </span>
              </button>
            </div>

            {verdict === "issue" ? (
              <Field label="Issue type" htmlFor="review-issue-category" className="mt-3">
                <Select
                  id="review-issue-category"
                  value={issueCategory}
                  onChange={(event) => setIssueCategory(event.target.value)}
                >
                  {ISSUE_CATEGORIES.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </Select>
              </Field>
            ) : null}

            <Field
              label={verdict === "issue" ? "Describe the issue" : "Note (optional)"}
              htmlFor="review-note"
              required={verdict === "issue"}
              hint={
                verdict === "issue"
                  ? "At least 5 characters. Include what you saw and where, without personal information."
                  : "Anything a moderator should know about this section."
              }
              className="mt-3"
            >
              <Textarea
                id="review-note"
                value={note}
                onChange={(event) => setNote(event.target.value)}
                maxLength={2000}
                placeholder={
                  verdict === "issue"
                    ? "e.g. Barrier across the path near the underpass; no way around with a bike."
                    : "e.g. Rode through on 25 Nov; surface clear and signs visible."
                }
              />
            </Field>

            {error ? (
              <Notice tone="error" className="mt-3">
                {error}
              </Notice>
            ) : null}

            <Button
              type="button"
              className="mt-4 w-full"
              loading={pending}
              disabled={issueNoteMissing}
              onClick={submit}
            >
              Submit review
            </Button>
            {issueNoteMissing ? (
              <p className="mt-1.5 text-[10.5px] text-muted">Describe the issue before submitting.</p>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
}
