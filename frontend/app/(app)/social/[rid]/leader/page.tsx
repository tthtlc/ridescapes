"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  CalendarClock,
  Check,
  ClipboardCheck,
  MessageCircle,
  ShieldQuestion,
  UserCheck,
  UserX,
  X,
} from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth, isStaff } from "@/lib/auth";
import { formatDate, formatTime } from "@/lib/format";
import type { SocialRide, SocialRideParticipant } from "@/lib/types";
import { EvidenceBadge } from "@/components/evidence";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Notice, Skeleton, Textarea } from "@/components/ui";
import { cn } from "@/lib/cn";

interface Checklist {
  ride_id: string;
  completed: boolean;
  completed_at: string | null;
  items: Record<string, boolean>;
  required: string[];
  emergency_contact_policy?: string;
}

interface Participants {
  items: Array<SocialRideParticipant & { message?: string | null }>;
}

const CHECKLIST_ITEMS: Array<{ key: string; label: string; description: string }> = [
  { key: "route_reviewed", label: "Route reviewed", description: "I have reviewed the route card, evidence, closures and fallback plan." },
  { key: "participant_briefing", label: "Participant briefing prepared", description: "I can brief the group on pace, no-drop format, give-way rules, hazards and the regroup plan." },
  { key: "fallback_route", label: "Fallback route or turnaround", description: "There is a plan if the path is closed, flooded or too crowded." },
  { key: "regroup_points", label: "Regroup points checked", description: "Regroup points are clear of paths and facilities and will be counted." },
  { key: "emergency_contact_policy", label: "Emergency contact policy", description: "I have a plan for emergencies and will share contact details only with consent." },
  { key: "contact_consent_collected", label: "Consent-based contacts collected", description: "Emergency contact details were collected with explicit participant consent, not from profiles." },
];

export default function LeaderConsolePage() {
  const params = useParams<{ rid: string }>();
  const rideId = params.rid;
  const { user, status } = useAuth();
  const queryClient = useQueryClient();
  const [checklist, setChecklist] = useState<Record<string, boolean>>({});
  const [emergencyNote, setEmergencyNote] = useState("");
  const [initialized, setInitialized] = useState(false);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const initializedRef = useRef(false);

  const rideQuery = useQuery({
    queryKey: ["social-ride", rideId],
    queryFn: () => apiFetch<SocialRide>(`/api/v1/social/rides/${rideId}`),
    enabled: !!rideId && !!user,
  });
  const ride = rideQuery.data;
  const checklistQuery = useQuery({
    queryKey: ["leader-checklist", rideId],
    queryFn: () => apiFetch<Checklist>(`/api/v1/social/rides/${rideId}/leader-checklist`),
    enabled: !!rideId && !!user,
  });
  const participantsQuery = useQuery({
    queryKey: ["leader-participants", rideId],
    queryFn: () => apiFetch<Participants>(`/api/v1/social/rides/${rideId}/participants`),
    enabled: !!rideId && !!user,
  });
  useEffect(() => {
    if (checklistQuery.data && !initializedRef.current) {
      initializedRef.current = true;
      setChecklist(checklistQuery.data.items ?? {});
      setInitialized(true);
    }
  }, [checklistQuery.data]);

  const saveChecklist = useMutation({
    mutationFn: (publish: boolean) =>
      apiFetch<Checklist>(`/api/v1/social/rides/${rideId}/leader-checklist`, {
        method: "POST",
        body: {
          route_reviewed: !!checklist.route_reviewed,
          participant_briefing: !!checklist.participant_briefing,
          fallback_route: !!checklist.fallback_route,
          regroup_points: !!checklist.regroup_points,
          emergency_contact_policy: !!checklist.emergency_contact_policy,
          contact_consent_collected: !!checklist.contact_consent_collected,
          emergency_contact_note: emergencyNote || undefined,
        },
      }),
    onSuccess: () => {
      setActionError(null);
      void queryClient.invalidateQueries({ queryKey: ["leader-checklist", rideId] });
    },
    onError: (error) => setActionError(errorMessage(error)),
  });
  const publishMutation = useMutation({
    mutationFn: async () => {
      await apiFetch<Checklist>(`/api/v1/social/rides/${rideId}/leader-checklist`, {
        method: "POST",
        body: {
          route_reviewed: !!checklist.route_reviewed,
          participant_briefing: !!checklist.participant_briefing,
          fallback_route: !!checklist.fallback_route,
          regroup_points: !!checklist.regroup_points,
          emergency_contact_policy: !!checklist.emergency_contact_policy,
          contact_consent_collected: !!checklist.contact_consent_collected,
          emergency_contact_note: emergencyNote || undefined,
        },
      });
      return apiFetch<SocialRide>(`/api/v1/social/rides/${rideId}`, {
        method: "PATCH",
        body: { status: "published" },
      });
    },
    onSuccess: () => {
      setActionError(null);
      void queryClient.invalidateQueries({ queryKey: ["social-ride", rideId] });
      void queryClient.invalidateQueries({ queryKey: ["leader-checklist", rideId] });
      void queryClient.invalidateQueries({ queryKey: ["my-social-rides"] });
    },
    onError: (error) => setActionError(errorMessage(error)),
  });
  const statusMutation = useMutation({
    mutationFn: (newStatus: string) =>
      apiFetch<SocialRide>(`/api/v1/social/rides/${rideId}`, { method: "PATCH", body: { status: newStatus } }),
    onSuccess: () => {
      setConfirmCancel(false);
      setActionError(null);
      void queryClient.invalidateQueries({ queryKey: ["social-ride", rideId] });
      void queryClient.invalidateQueries({ queryKey: ["my-social-rides"] });
    },
    onError: (error) => setActionError(errorMessage(error)),
  });
  const decisionMutation = useMutation({
    mutationFn: ({ userId, approved }: { userId: string; approved: boolean }) =>
      apiFetch(`/api/v1/social/rides/${rideId}/participants/${userId}/decision`, {
        method: "POST",
        body: { approved },
      }),
    onSuccess: () => {
      setActionError(null);
      void queryClient.invalidateQueries({ queryKey: ["leader-participants", rideId] });
      void queryClient.invalidateQueries({ queryKey: ["social-ride", rideId] });
    },
    onError: (error) => setActionError(errorMessage(error)),
  });

  const isHost = !!user && !!ride && (user.id === ride.host.id || user.id === ride.leader.id || isStaff(user));
  const allChecked = CHECKLIST_ITEMS.every((item) => checklist[item.key]);
  const requests = participantsQuery.data?.items.filter((participant) => participant.status === "requested") ?? [];
  const approved = participantsQuery.data?.items.filter((participant) => participant.status === "approved") ?? [];

  if (status === "loading") return <Skeleton className="h-72 w-full" />;
  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Leader console</h1>
        <p className="mt-3 text-[14px] text-ink-soft">Sign in with the host or assigned leader account.</p>
        <ButtonLink href="/login" className="mt-4">Sign in</ButtonLink>
      </div>
    );
  }
  if (rideQuery.isLoading || checklistQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-4 w-40" />
        <Skeleton className="h-12 w-2/3" />
        <Skeleton className="h-[320px] w-full" />
      </div>
    );
  }
  if (rideQuery.isError || !ride) {
    return (
      <div>
        <ErrorNote error={rideQuery.error} />
        <ButtonLink href="/leader" variant="secondary" size="sm" className="mt-3">
          <ArrowLeft size={14} aria-hidden /> Leader console
        </ButtonLink>
      </div>
    );
  }
  if (!isHost) {
    return (
      <div>
        <Notice tone="error" title="Not your ride">
          Only the host, assigned leader or staff can open this console.
        </Notice>
        <ButtonLink href={`/social/${ride.id}`} variant="secondary" size="sm" className="mt-3">
          Open the ride page
        </ButtonLink>
      </div>
    );
  }

  return (
    <div>
      <Link href="/leader" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Leader console
      </Link>
      <div className="grid gap-6 pb-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className={cn("chip", ride.status === "published" ? "chip-park" : ride.status === "cancelled" ? "chip-ochre" : "")}>
              {ride.status.replaceAll("_", " ")}
            </span>
            <span className="text-[11px] text-muted">{formatDate(ride.start_time)} · {formatTime(ride.start_time)}</span>
          </div>
          <h1 className="page-title mt-2 max-w-[20ch]">{ride.title}</h1>
          <p className="mt-2 max-w-[68ch] text-[13.5px] leading-relaxed text-ink-soft">{ride.description}</p>
          <p className="mt-2 flex items-center gap-1 text-[12px] text-muted">
            <CalendarClock size={12} aria-hidden /> {ride.meet_area_label} · exact point only for approved participants
          </p>
        </div>
        <aside className="border border-rule bg-surface p-4">
          <p className="text-[12.5px] font-semibold">Ride controls</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {ride.status !== "published" && ride.status !== "cancelled" ? (
              <Button
                size="sm"
                loading={publishMutation.isPending}
                disabled={!allChecked}
                onClick={() => publishMutation.mutate()}
              >
                <Check size={13} aria-hidden /> Publish ride
              </Button>
            ) : null}
            {ride.status === "published" ? (
              <Button size="sm" variant="secondary" loading={statusMutation.isPending} onClick={() => statusMutation.mutate("completed")}>
                Mark completed
              </Button>
            ) : null}
            {ride.status !== "cancelled" ? (
              confirmCancel ? (
                <span className="flex flex-wrap items-center gap-1.5">
                  <Button size="sm" variant="danger" loading={statusMutation.isPending} onClick={() => statusMutation.mutate("cancelled")}>
                    Confirm cancel
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setConfirmCancel(false)}>Keep</Button>
                </span>
              ) : (
                <Button size="sm" variant="danger" onClick={() => setConfirmCancel(true)}>
                  Cancel ride
                </Button>
              )
            ) : null}
          </div>
          {!allChecked ? <p className="mt-2 text-[10.5px] leading-snug text-warning">Complete every checklist item to enable publishing.</p> : null}
          {actionError ? <p className="mt-2 text-[11.5px] font-medium text-danger">{actionError}</p> : null}
          <div className="mt-2 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
            Publishing exposes the approximate area. Cancelling disables all ride location sharing and notifies approved participants.
          </div>
          <Link href={`/social/${ride.id}`} className="mt-2 inline-flex items-center gap-1 link-underline text-[11.5px] font-semibold text-ink-soft">
            View public/member ride page <ArrowUpRight size={12} aria-hidden />
          </Link>
        </aside>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 space-y-5">
          <section className="border border-rule bg-surface p-4">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h2 className="flex items-center gap-2 text-[15px] font-semibold">
                  <ClipboardCheck size={16} className="text-ochre" aria-hidden /> Leader checklist
                </h2>
                <p className="mt-0.5 text-[11.5px] text-muted">A planning record, not a safety certification.</p>
              </div>
              <span className={cn("chip", checklistQuery.data?.completed ? "chip-park" : "")}>
                {checklistQuery.data?.completed ? "Complete" : "Incomplete"}
              </span>
            </div>
            <div className="mt-3 grid gap-1 border-t border-rule pt-2">
              {CHECKLIST_ITEMS.map((item) => (
                <Checkbox
                  key={item.key}
                  label={item.label}
                  description={item.description}
                  checked={!!checklist[item.key]}
                  onChange={(event) => setChecklist((current) => ({ ...current, [item.key]: event.target.checked }))}
                />
              ))}
            </div>
            <Field label="Emergency contact policy note" htmlFor="emergency-note" className="mt-2" hint="Do not store contact details here. Describe the policy only.">
              <Textarea id="emergency-note" value={emergencyNote} onChange={(event) => setEmergencyNote(event.target.value)} maxLength={1000} />
            </Field>
            <div className="mt-2 flex items-center gap-2">
              <Button size="sm" variant="secondary" loading={saveChecklist.isPending} onClick={() => saveChecklist.mutate(false)}>
                Save checklist
              </Button>
              {saveChecklist.isSuccess ? <span className="text-[11px] font-medium text-park">Saved</span> : null}
            </div>
          </section>

          <section>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">Join requests</h2>
              <span className="text-[11px] text-muted">{requests.length} waiting</span>
            </div>
            {requests.length ? (
              <div className="border-t border-rule">
                {requests.map((participant) => (
                  <div key={participant.user_id} className="flex flex-wrap items-start justify-between gap-3 border-b border-rule py-3">
                    <div>
                      <p className="text-[13px] font-semibold">{participant.display_name}</p>
                      <p className="text-[10.5px] text-muted">{participant.role.replaceAll("_", " ")} · requested a place</p>
                      {participant.message ? <p className="mt-1 max-w-[60ch] text-[11.5px] leading-snug text-ink-soft">“{participant.message}”</p> : null}
                    </div>
                    <div className="flex gap-1.5">
                      <Button size="sm" variant="secondary" loading={decisionMutation.isPending} onClick={() => decisionMutation.mutate({ userId: participant.user_id, approved: true })}>
                        <UserCheck size={13} aria-hidden /> Approve
                      </Button>
                      <Button size="sm" variant="ghost" loading={decisionMutation.isPending} onClick={() => decisionMutation.mutate({ userId: participant.user_id, approved: false })}>
                        <UserX size={13} aria-hidden /> Decline
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="border-t border-rule py-3 text-[12px] text-muted">No requests waiting. Approved participants are listed below.</p>
            )}
          </section>

          <section>
            <h2 className="section-title border-t border-rule pt-3">Approved participants</h2>
            <div className="mt-2 border-t border-rule">
              {approved.map((participant) => (
                <div key={participant.user_id} className="flex flex-wrap items-center justify-between gap-2 border-b border-rule py-2.5">
                  <div>
                    <p className="text-[12.5px] font-semibold">{participant.display_name}</p>
                    <p className="text-[10.5px] text-muted">{participant.role.replaceAll("_", " ")} · {participant.status}</p>
                  </div>
                  <span className="text-[10.5px] text-muted">
                    {participant.location ? "Live location shared" : "No live location"}
                  </span>
                </div>
              ))}
              {!approved.length ? <p className="py-3 text-[12px] text-muted">No approved participants yet.</p> : null}
            </div>
            <p className="mt-1 text-[10.5px] leading-snug text-muted">
              Do not ask participants to share home or workplace locations. Live locations are consent-gated and expire.
            </p>
          </section>
        </div>

        <aside className="space-y-4">
          <div className="border border-rule bg-surface p-4">
            <h2 className="text-[13px] font-semibold">Route card</h2>
            {ride.route_card ? (
              <>
                <Link href={`/routes/${ride.route_card.route.id}`} className="mt-1 block text-[12.5px] font-semibold text-ink underline decoration-rule-strong underline-offset-4">
                  {ride.route_card.route.title}
                </Link>
                <p className="mt-1 text-[11.5px] leading-relaxed text-muted">{ride.route_card.route.evidence_summary}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <EvidenceBadge category="official_mapped" status="unverified" compact />
                  {ride.route_card.unverified_connector_count ? <span className="chip chip-ochre">{ride.route_card.unverified_connector_count} unverified</span> : null}
                </div>
                <div className="mt-2 border-t border-rule pt-2">
                  <p className="text-[11px] font-semibold text-ink">Regroup points</p>
                  <ul className="mt-0.5 space-y-0.5 text-[11px] text-muted">
                    {ride.route_card.regroup_points.map((point) => <li key={point}>· {point}</li>)}
                  </ul>
                </div>
                <div className="mt-2">
                  <p className="text-[11px] font-semibold text-ink">Fallback plan</p>
                  <p className="mt-0.5 text-[11px] leading-relaxed text-muted">{ride.route_card.fallback_route_notes ?? "No fallback plan is published."}</p>
                </div>
              </>
            ) : (
              <p className="mt-1 text-[11.5px] text-muted">No route card attached. Publish a route card before the ride.</p>
            )}
          </div>
          <div className="border border-rule bg-panel/45 p-4">
            <h2 className="flex items-center gap-2 text-[13px] font-semibold">
              <ShieldQuestion size={14} aria-hidden /> Emergency contact policy
            </h2>
            <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
              Collect emergency contacts only with explicit participant consent. Share them only with the designated
              co-leader. Do not post contact details in chat. Emergency contact details are not stored in this console.
            </p>
            <Link href={`/social/${ride.id}`} className="mt-2 inline-flex items-center gap-1 text-[11.5px] font-semibold text-ink-soft underline underline-offset-2">
              <MessageCircle size={12} aria-hidden /> Open ride chat
            </Link>
          </div>
          <div className="border border-rule bg-surface p-3 text-[10.5px] leading-snug text-muted">
            <p className="flex items-start gap-1.5">
              <X size={12} className="mt-0.5 flex-none" aria-hidden />
              This console does not verify leader competence, route safety or participant fitness. It records the
              planning steps the leader completed.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
