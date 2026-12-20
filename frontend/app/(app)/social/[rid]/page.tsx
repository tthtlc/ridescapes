"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  CalendarDays,
  Check,
  Flag,
  MapPin,
  MessageCircle,
  Shield,
  ShieldQuestion,
  Users,
} from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth, isStaff } from "@/lib/auth";
import { useLocation } from "@/lib/location";
import { formatDate, formatExperience, formatPace, formatTime } from "@/lib/format";
import type { Message, SocialRide, SocialRideParticipant } from "@/lib/types";
import { MapView, type MapPoint } from "@/components/MapView";
import { EvidenceBadge } from "@/components/evidence";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Notice, Skeleton, Textarea } from "@/components/ui";
import { cn } from "@/lib/cn";

interface ParticipantsResponse {
  items: SocialRideParticipant[];
  policy: Record<string, string | boolean>;
}

interface MessagesResponse {
  items: Message[];
  privacy: string;
}

export default function SocialRideDetailPage() {
  const params = useParams<{ rid: string }>();
  const rideId = params.rid;
  const { user, status } = useAuth();
  const { location, requestCoarse, requestPrecise } = useLocation();
  const queryClient = useQueryClient();
  const [joinMessage, setJoinMessage] = useState("");
  const [sharePrecise, setSharePrecise] = useState(false);
  const [shareError, setShareError] = useState<string | null>(null);
  const rideQuery = useQuery({
    queryKey: ["social-ride", rideId],
    queryFn: () => apiFetch<SocialRide>(`/api/v1/social/rides/${rideId}`),
    enabled: !!rideId,
  });
  const ride = rideQuery.data;
  const member = !!ride && (
    ride.my_status === "approved" ||
    (!!user && (user.id === ride.host.id || user.id === ride.leader.id)) ||
    isStaff(user)
  );
  const participantsQuery = useQuery({
    queryKey: ["social-ride-participants", rideId],
    queryFn: () => apiFetch<ParticipantsResponse>(`/api/v1/social/rides/${rideId}/participants`),
    enabled: !!user && member,
  });
  const messagesQuery = useQuery({
    queryKey: ["social-ride-messages", rideId],
    queryFn: () => apiFetch<MessagesResponse>(`/api/v1/social/rides/${rideId}/messages`),
    enabled: !!user && member && !!ride?.chat_unlocked,
  });
  const joinMutation = useMutation({
    mutationFn: () =>
      apiFetch<{ status: string }>(`/api/v1/social/rides/${rideId}/join`, {
        method: "POST",
        body: { message: joinMessage || undefined },
      }),
    onSuccess: () => {
      setJoinMessage("");
      void queryClient.invalidateQueries({ queryKey: ["social-ride", rideId] });
    },
  });
  const leaveMutation = useMutation({
    mutationFn: () => apiFetch(`/api/v1/social/rides/${rideId}/leave`, { method: "POST" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["social-ride", rideId] }),
  });
  const messageMutation = useMutation({
    mutationFn: (body: string) =>
      apiFetch(`/api/v1/social/rides/${rideId}/messages`, { method: "POST", body: { body } }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["social-ride-messages", rideId] }),
  });
  const shareMutation = useMutation({
    mutationFn: async () => {
      const position = sharePrecise ? await requestPrecise() : await requestCoarse();
      if (!position) throw new Error("Location permission is required to share a ride location.");
      return apiFetch(`/api/v1/social/rides/${rideId}/location-share`, {
        method: "POST",
        body: { lat: position.lat, lng: position.lng, share_precise: sharePrecise, hours: 2 },
      });
    },
    onSuccess: () => {
      setShareError(null);
      void queryClient.invalidateQueries({ queryKey: ["social-ride-participants", rideId] });
    },
    onError: (error) => setShareError(errorMessage(error)),
  });
  const hideMutation = useMutation({
    mutationFn: () => apiFetch(`/api/v1/social/rides/${rideId}/location-share`, { method: "DELETE" }),
    onSuccess: () => {
      setShareError(null);
      void queryClient.invalidateQueries({ queryKey: ["social-ride-participants", rideId] });
    },
    onError: (error) => setShareError(errorMessage(error)),
  });
  const reportMutation = useMutation({
    mutationFn: (input: { reason_category: string; details: string }) =>
      apiFetch(`/api/v1/social/rides/${rideId}/reports`, { method: "POST", body: input }),
  });

  const mapPoints = useMemo<MapPoint[]>(() => {
    if (!ride) return [];
    const points: MapPoint[] = [];
    const area = member ? (ride.exact_meeting_point ?? ride.meet_area) : ride.meet_area;
    if (area) {
      points.push({
        id: "meeting",
        lat: area.coordinates[1],
        lng: area.coordinates[0],
        title: member ? "Exact meeting point" : "Approximate meeting area",
        colour: "#7a4d12",
        description: member ? ride.exact_meeting_notes ?? undefined : ride.meet_area_label,
      });
    }
    for (const participant of participantsQuery.data?.items ?? []) {
      if (!participant.location) continue;
      points.push({
        id: `participant-${participant.user_id}`,
        lat: participant.location.coordinates[1],
        lng: participant.location.coordinates[0],
        title: `${participant.display_name} · ${participant.location_precision?.replaceAll("_", " ") ?? "shared"}`,
        colour: "#1d4e6b",
        description: "Live location shared with approved participants only; expires automatically.",
      });
    }
    return points;
  }, [ride, member, participantsQuery.data]);
  const ownParticipant = participantsQuery.data?.items.find((participant) => participant.user_id === user?.id);
  const canJoin = ride && user && !ride.my_status && ride.status === "published" && ride.start_time > new Date().toISOString();
  const requested = ride?.my_status === "requested";
  const approved = ride?.my_status === "approved";
  const isHost = !!user && !!ride && (user.id === ride.host.id || user.id === ride.leader.id || isStaff(user));

  if (rideQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-12 w-2/3" />
        <Skeleton className="h-[320px] w-full" />
      </div>
    );
  }
  if (rideQuery.isError || !ride) {
    return (
      <div>
        <ErrorNote error={rideQuery.error} />
        <ButtonLink href="/social" variant="secondary" size="sm" className="mt-3">
          <ArrowLeft size={14} aria-hidden /> Social rides
        </ButtonLink>
      </div>
    );
  }

  return (
    <div>
      <Link href="/social" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Social rides
      </Link>
      <div className="grid gap-6 pb-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0">
          <h1 className="page-title max-w-[22ch]">{ride.title}</h1>
          <p className="mt-3 max-w-[70ch] text-[15px] leading-relaxed text-ink-soft">{ride.description}</p>
          <div className="mt-3 flex flex-wrap items-center gap-2 text-[12px] text-ink-soft">
            <span className="flex items-center gap-1">
              <CalendarDays size={13} aria-hidden /> {formatDate(ride.start_time)} · {formatTime(ride.start_time)}–{formatTime(ride.end_time)}
            </span>
            <span className="flex items-center gap-1">
              <MapPin size={13} aria-hidden /> {ride.meet_area_label}
            </span>
            <span className="flex items-center gap-1">
              <Users size={13} aria-hidden /> {ride.participant_count}/{ride.group_size_max} places
            </span>
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5">
            <span className="chip">{formatPace(ride.pace_preference)}</span>
            <span className="chip">{formatExperience(ride.experience_level)}</span>
            <span className="chip">{ride.break_frequency_minutes ? `Breaks every ${ride.break_frequency_minutes} min` : "Break frequency tbc"}</span>
            {ride.leader.verified ? <span className="chip chip-park">Leader profile reviewed</span> : null}
          </div>
        </div>
        <aside className="border border-rule bg-surface p-4">
          <p className="text-[12px] font-semibold text-ink">Hosted by</p>
          <p className="mt-0.5 text-[15px] font-semibold">{ride.leader.display_name ?? ride.host.display_name ?? "Leader tbc"}</p>
          <p className="mt-0.5 text-[11px] leading-snug text-muted">{ride.leader.bio ?? "No leader bio is published."}</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {ride.leader.languages.map((language) => (
              <span key={language} className="chip">{language}</span>
            ))}
          </div>
          <p className="mt-2 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">{ride.leader.verification_note}</p>
          {isHost ? (
            <ButtonLink href={`/social/${ride.id}/leader`} size="sm" variant="secondary" className="mt-3">
              <Shield size={13} aria-hidden /> Leader console
            </ButtonLink>
          ) : null}
        </aside>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 space-y-5">
          <div className="map-shell">
            <MapView
              points={mapPoints}
              className="h-[320px] w-full"
              fit
              ariaLabel={`Approximate meeting area for ${ride.title}`}
              showScale
            />
          </div>
          <p className="mt-1 text-[10.5px] leading-snug text-muted">
            {member
              ? "Approved participants see the exact meeting point. Live participant locations appear only when each person has explicitly shared them, and they expire."
              : "Approximate meeting area only. The exact meeting point, participant list and live locations stay hidden until you are approved."}
          </p>

          {!member ? (
            <div className="border border-rule bg-surface p-4">
              <h2 className="text-[15px] font-semibold text-ink">Join this ride</h2>
              <p className="mt-1 text-[12.5px] leading-relaxed text-muted">
                The host reviews requests. Your request is private to the host and assigned leader; your home or work
                area is never shown. The exact meeting point appears only after approval.
              </p>
              {!user ? (
                <ButtonLink href="/login" size="sm" className="mt-2">
                  Sign in to request a place
                </ButtonLink>
              ) : requested ? (
                <Notice tone="info" className="mt-2" title="Request pending">
                  The host has your request. You can leave the ride at any time from this page.
                  <div className="mt-2">
                    <Button size="sm" variant="secondary" loading={leaveMutation.isPending} onClick={() => leaveMutation.mutate()}>
                      Leave ride
                    </Button>
                  </div>
                </Notice>
              ) : canJoin ? (
                <>
                  <Field label="Message to the host (optional)" htmlFor="join-message" className="mt-2" hint="Share the access or experience information you want the leader to know. Do not post private contact details.">
                    <Textarea
                      id="join-message"
                      value={joinMessage}
                      onChange={(event) => setJoinMessage(event.target.value)}
                      maxLength={500}
                      placeholder="e.g. I am new to group rides and will bring a spare tube."
                    />
                  </Field>
                  <Button className="mt-2" loading={joinMutation.isPending} onClick={() => joinMutation.mutate()}>
                    Request a place
                  </Button>
                </>
              ) : (
                <p className="mt-2 text-[12px] text-muted">
                  {ride.spots_remaining <= 0 ? "This ride is full." : "This ride is no longer open for requests."}
                </p>
              )}
              {joinMutation.isError ? <p className="mt-2 text-[11.5px] text-danger">{errorMessage(joinMutation.error)}</p> : null}
            </div>
          ) : (
            <div className="border border-rule bg-surface p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-[15px] font-semibold">
                  <Check size={15} className="text-park" aria-hidden /> You are on this ride
                </h2>
                <Button size="sm" variant="secondary" loading={leaveMutation.isPending} onClick={() => leaveMutation.mutate()}>
                  Leave ride
                </Button>
              </div>
              {ride.exact_meeting_point ? (
                <p className="mt-2 text-[12px] text-ink-soft">
                  Exact meeting point: <span className="data-num font-semibold">{ride.exact_meeting_point.coordinates[1].toFixed(5)}, {ride.exact_meeting_point.coordinates[0].toFixed(5)}</span>
                </p>
              ) : null}
              {ride.exact_meeting_notes ? <p className="mt-1 text-[12px] text-muted">{ride.exact_meeting_notes}</p> : null}
              <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-muted">
                <span className="chip chip-ochre">Approximate area public</span>
                <span className="chip">Exact point visible to members</span>
              </div>
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2">
            <section className="border border-rule bg-surface p-4">
              <h2 className="text-[14px] font-semibold">Participant expectations</h2>
              <p className="mt-1.5 whitespace-pre-line text-[12px] leading-relaxed text-ink-soft">{ride.expectations}</p>
            </section>
            <section className="border border-rule bg-surface p-4">
              <h2 className="text-[14px] font-semibold">Access and support</h2>
              <p className="mt-1.5 whitespace-pre-line text-[12px] leading-relaxed text-ink-soft">{ride.accessibility_notes ?? "The host has not published access notes."}</p>
              <div className="mt-2 border-t border-rule pt-2 text-[11px] leading-snug text-muted">
                Access notes are information to discuss, not a promise that the route is accessible.
              </div>
            </section>
          </div>

          {ride.route_card ? (
            <section className="border border-rule bg-surface p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h2 className="text-[15px] font-semibold">Route card</h2>
                  <p className="mt-0.5 text-[12px] text-muted">{ride.route_card.route.title}</p>
                </div>
                <ButtonLink href={`/routes/${ride.route_card.route.id}`} size="sm" variant="secondary">
                  Review evidence <ArrowUpRight size={12} aria-hidden />
                </ButtonLink>
              </div>
              <p className="mt-2 text-[12px] leading-relaxed text-ink-soft">{ride.route_card.route.evidence_summary}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <EvidenceBadge category="official_mapped" status="unverified" compact />
                {ride.route_card.unverified_connector_count ? (
                  <span className="chip chip-ochre">{ride.route_card.unverified_connector_count} unverified connector{ride.route_card.unverified_connector_count === 1 ? "" : "s"}</span>
                ) : null}
                <span className="chip">{ride.route_card.stops.length} route stops</span>
              </div>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                <div>
                  <p className="text-[11px] font-semibold text-ink">Regroup points</p>
                  <ul className="mt-1 space-y-0.5 text-[11.5px] text-muted">
                    {ride.route_card.regroup_points.map((point) => <li key={point}>· {point}</li>)}
                  </ul>
                </div>
                <div>
                  <p className="text-[11px] font-semibold text-ink">Fallback plan</p>
                  <p className="mt-1 text-[11.5px] leading-relaxed text-muted">{ride.route_card.fallback_route_notes ?? "No fallback plan is published."}</p>
                </div>
              </div>
              <p className="mt-2 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">{ride.route_card.review_note}</p>
            </section>
          ) : (
            <p className="border-t border-rule pt-2 text-[12px] text-muted">No route card has been attached to this ride yet.</p>
          )}

          {member ? (
            <>
              <section>
                <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
                  <h2 className="section-title">Participants and live location</h2>
                  <ButtonLink href={`/social/${ride.id}/leader`} size="sm" variant="ghost" className={isHost ? "" : "hidden"}>
                    Leader console
                  </ButtonLink>
                </div>
                <div className="border-t border-rule">
                  {participantsQuery.data?.items.map((participant) => (
                    <div key={participant.user_id} className="flex flex-wrap items-center justify-between gap-2 border-b border-rule py-2.5">
                      <span className="flex items-center gap-2">
                        <span className="grid h-7 w-7 place-items-center rounded-full border border-rule-strong bg-surface text-[10px] font-bold">
                          {participant.display_name.split(" ").slice(0, 2).map((part) => part[0]).join("")}
                        </span>
                        <span>
                          <span className="block text-[12.5px] font-semibold">{participant.display_name}</span>
                          <span className="block text-[10.5px] text-muted">{participant.role.replaceAll("_", " ")} · {participant.status}</span>
                        </span>
                      </span>
                      <span className="text-[10.5px] text-muted">
                        {participant.location
                          ? `Location shared ${participant.location_precision?.replaceAll("_", " ") ?? ""}`
                          : "No live location shared"}
                      </span>
                    </div>
                  ))}
                </div>
                <p className="mt-1 text-[10.5px] leading-snug text-muted">
                  Home/work locations are never collected for this ride. Live locations are visible only to approved
                  participants and are removed when sharing is disabled or expires.
                </p>
                <div className="mt-3 border border-rule bg-surface p-3">
                  <p className="text-[12px] font-semibold text-ink">Your ride location</p>
                  <Checkbox
                    label="Share precise location for this ride"
                    description="Approximate sharing is the default. Precise sharing needs an additional consent. Both expire after two hours."
                    checked={sharePrecise}
                    onChange={(event) => setSharePrecise(event.target.checked)}
                  />
                  <div className="mt-1 flex flex-wrap gap-2">
                    <Button size="sm" variant="secondary" loading={shareMutation.isPending} onClick={() => shareMutation.mutate()}>
                      Share {sharePrecise ? "precise" : "approximate"} location
                    </Button>
                    <Button size="sm" variant="ghost" loading={hideMutation.isPending} onClick={() => hideMutation.mutate()}>
                      Hide my location now
                    </Button>
                  </div>
                  {ownParticipant?.location ? (
                    <p className="mt-1 text-[10.5px] font-medium text-park">Your location is currently shared until {ownParticipant.location_shared_until ? formatTime(ownParticipant.location_shared_until) : "the expiry"}.</p>
                  ) : (
                    <p className="mt-1 text-[10.5px] text-muted">You are not sharing a live location.</p>
                  )}
                  {shareError ? <p className="mt-1 text-[11px] font-medium text-danger">{shareError}</p> : null}
                  {!user ? null : (
                    <p className="mt-1 text-[10.5px] text-muted">
                      Consent is managed in <Link href="/profile" className="underline">Profile &amp; privacy</Link>. The hide control works at any time.
                    </p>
                  )}
                </div>
              </section>

              <section>
                <h2 className="section-title flex items-center gap-2 border-t border-rule pt-3">
                  <MessageCircle size={16} /> Private ride chat
                </h2>
                {ride.chat_unlocked ? (
                  <>
                    <p className="mt-1 text-[10.5px] leading-snug text-muted">{messagesQuery.data?.privacy}</p>
                    <div className="mt-2 max-h-[320px] space-y-2 overflow-auto border border-rule bg-surface p-2.5">
                      {messagesQuery.data?.items.map((message) => (
                        <div key={message.id} className="border-b border-rule pb-1.5 last:border-b-0 last:pb-0">
                          <p className="text-[10.5px] font-semibold text-ink-soft">{message.sender.display_name} · {formatTime(message.created_at)}</p>
                          <p className="mt-0.5 text-[12px] leading-relaxed text-ink-soft">{message.body}</p>
                        </div>
                      ))}
                      {!messagesQuery.isLoading && !messagesQuery.data?.items.length ? (
                        <p className="text-[11.5px] text-muted">No messages yet. Keep contact sharing consensual.</p>
                      ) : null}
                    </div>
                    <MessageForm onSend={(body) => messageMutation.mutate(body)} pending={messageMutation.isPending} />
                  </>
                ) : (
                  <p className="mt-2 border-t border-rule py-2 text-[12px] text-muted">Chat is disabled for this ride.</p>
                )}
                <p className="mt-1 text-[10.5px] leading-snug text-muted">
                  Do not post another person&apos;s address, workplace, live location, phone number or other private
                  information. Moderators can review messages in response to a report.
                </p>
              </section>
            </>
          ) : (
            <section className="border border-rule bg-panel/40 p-4">
              <h2 className="flex items-center gap-2 text-[13px] font-semibold">
                <MessageCircle size={14} aria-hidden /> Participants and chat are private
              </h2>
              <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
                The participant list, private chat and live locations are visible only to approved participants and the
                ride leader. Public discovery shows the approximate area and the number of places.
              </p>
            </section>
          )}

          <ReportRideForm
            signedIn={!!user}
            pending={reportMutation.isPending}
            error={reportMutation.isError ? errorMessage(reportMutation.error) : null}
            submitted={reportMutation.isSuccess}
            onSubmit={(input) => reportMutation.mutate(input)}
          />
        </div>

        <aside className="space-y-4">
          <div className="border border-rule bg-surface p-4">
            <p className="flex items-center gap-2 text-[12.5px] font-semibold">
              <ShieldQuestion size={14} className="text-ochre" aria-hidden /> Safety and expectations
            </p>
            <p className="mt-1 text-[11.5px] leading-relaxed text-muted">{ride.safety_note}</p>
            <p className="mt-2 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
              The platform does not verify route safety, leader competence or local conditions.
            </p>
          </div>
          <div className="border border-rule bg-surface p-4">
            <p className="text-[12.5px] font-semibold">Privacy controls</p>
            <ul className="mt-1.5 space-y-1 text-[11px] leading-snug text-muted">
              <li>Approximate area in public discovery.</li>
              <li>Exact meeting point after approval only.</li>
              <li>Consent-gated live locations.</li>
              <li>“Hide my location” works immediately.</li>
              <li>No home, workplace or school location.</li>
              <li>No public speed ranking.</li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  );
}

function MessageForm({ onSend, pending }: { onSend: (body: string) => void; pending: boolean }) {
  const [body, setBody] = useState("");
  return (
    <form
      className="mt-2 flex items-end gap-2"
      onSubmit={(event) => {
        event.preventDefault();
        if (!body.trim()) return;
        onSend(body.trim());
        setBody("");
      }}
    >
      <Field label="Message the ride" htmlFor="ride-chat" className="flex-1">
        <input
          id="ride-chat"
          className="field min-h-[36px] px-2 py-1 text-[12px]"
          value={body}
          onChange={(event) => setBody(event.target.value)}
          maxLength={2000}
          placeholder="Keep it kind and free of private contact details."
        />
      </Field>
      <Button type="submit" size="sm" loading={pending} disabled={!body.trim()}>
        Send
      </Button>
    </form>
  );
}

function ReportRideForm({
  signedIn,
  pending,
  error,
  submitted,
  onSubmit,
}: {
  signedIn: boolean;
  pending: boolean;
  error: string | null;
  submitted: boolean;
  onSubmit: (input: { reason_category: string; details: string }) => void;
}) {
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState("unsafe_conduct");
  const [details, setDetails] = useState("");
  return (
    <section>
      <div className="flex items-end justify-between gap-2 border-t border-rule pt-3">
        <h2 className="section-title flex items-center gap-2">
          <Flag size={16} /> Report this ride
        </h2>
        <button type="button" className="link-underline text-[12px] font-semibold text-ink-soft" onClick={() => setOpen((value) => !value)} aria-expanded={open}>
          {open ? "Close" : "Open report"}
        </button>
      </div>
      {open ? (
        submitted ? (
          <Notice tone="success" className="mt-2" title="Report submitted">
            A moderator will review this report. Your identity is visible to moderators only.
          </Notice>
        ) : signedIn ? (
          <form
            className="mt-2 border border-rule bg-surface p-3"
            onSubmit={(event) => {
              event.preventDefault();
              onSubmit({ reason_category: category, details });
            }}
          >
            <div className="grid gap-3 sm:grid-cols-[220px_minmax(0,1fr)]">
              <Field label="Concern" htmlFor="ride-report-category">
                <select id="ride-report-category" className="field" value={category} onChange={(event) => setCategory(event.target.value)}>
                  <option value="unsafe_conduct">Unsafe conduct</option>
                  <option value="harassment">Harassment</option>
                  <option value="discrimination">Discrimination</option>
                  <option value="spam">Spam</option>
                  <option value="false_information">False information</option>
                  <option value="other">Other</option>
                </select>
              </Field>
              <Field label="What happened?" htmlFor="ride-report-details" hint="Do not post private contact details or live locations.">
                <Textarea id="ride-report-details" value={details} onChange={(event) => setDetails(event.target.value)} minLength={10} maxLength={2000} required />
              </Field>
            </div>
            {error ? <p className="mt-2 text-[11.5px] text-danger">{error}</p> : null}
            <Button type="submit" size="sm" className="mt-2" loading={pending} disabled={details.trim().length < 10}>
              Submit report
            </Button>
          </form>
        ) : (
          <p className="mt-2 text-[12px] text-muted">
            <Link href="/login" className="link-underline font-semibold text-ink">Sign in</Link> to report harassment, doxxing or unsafe ride promotion.
          </p>
        )
      ) : (
        <p className="mt-1 text-[11.5px] leading-snug text-muted">
          Reports go to the moderation queue. Harassment, doxxing and unsafe group-ride promotion are not allowed.
        </p>
      )}
    </section>
  );
}
