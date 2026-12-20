"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, MapPin, Users } from "lucide-react";
import { useState } from "react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDateInput } from "@/lib/format";
import type { RouteSummary, SocialRide } from "@/lib/types";
import { MapView, type MapPoint } from "@/components/MapView";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Input, Notice, Select, Skeleton, Textarea } from "@/components/ui";

function sgtIso(local: string): string {
  return `${local}:00+08:00`;
}

export default function NewSocialRidePage() {
  const { user, status } = useAuth();
  const router = useRouter();
  const routesQuery = useQuery({
    queryKey: ["social-route-options"],
    queryFn: () => apiFetch<{ items: RouteSummary[] }>("/api/v1/routes?kind=social&limit=20", { auth: false }),
  });
  const defaultDate = formatDateInput(new Date(Date.now() + 7 * 86_400_000));
  const [title, setTitle] = useState("East Coast Park beginner no-drop morning");
  const [description, setDescription] = useState(
    "A relaxed morning loop for riders who want company without pressure. We ride at a conversational pace, regroup often and do not leave anyone behind.",
  );
  const [theme, setTheme] = useState("parks");
  const [meetLabel, setMeetLabel] = useState("East Coast Park Area C (approximate area)");
  const [meetLat, setMeetLat] = useState(1.2993);
  const [meetLng, setMeetLng] = useState(103.9078);
  const [exactLat, setExactLat] = useState("");
  const [exactLng, setExactLng] = useState("");
  const [exactNotes, setExactNotes] = useState("Meet near the bicycle rental kiosk. Exact point is visible after approval.");
  const [startLocal, setStartLocal] = useState(`${defaultDate}T07:30`);
  const [endLocal, setEndLocal] = useState(`${defaultDate}T10:30`);
  const [pace, setPace] = useState("conversational");
  const [experience, setExperience] = useState("new");
  const [distance, setDistance] = useState(18);
  const [breakFrequency, setBreakFrequency] = useState(30);
  const [groupSize, setGroupSize] = useState(8);
  const [beginner, setBeginner] = useState(true);
  const [noDrop, setNoDrop] = useState(true);
  const [routeId, setRouteId] = useState("");
  const [accessibility, setAccessibility] = useState(
    "Mostly flat shared path with busy crossings. Message the leader before requesting a place if you use a recumbent cycle, trike or handcycle, or have other access needs. No route is promised as accessible.",
  );
  const [expectations, setExpectations] = useState(
    "This is a no-drop, beginner-friendly ride. We start together, regroup at three points, and choose the slower option when the group is mixed. Bring water, a spare tube or repair kit, and a charged phone. Give way to pedestrians, keep left, call hazards calmly, and follow all signs. Tell the leader if you need to leave early.",
  );
  const [fallback, setFallback] = useState(
    "If the path is flooded, closed or too crowded, the group turns back at the next safe regroup point. No alternate route is asserted without checking conditions.",
  );
  const [regroup, setRegroup] = useState("Area C start\nMidway shade area (approx.)\nFar turnaround (approx.)");
  const [visibility, setVisibility] = useState("public_approximate");
  const [chat, setChat] = useState(true);
  const meetPoint = buildMeetPoint(meetLat, meetLng, meetLabel);
  const mutation = useMutation({
    mutationFn: async () =>
      apiFetch<SocialRide>("/api/v1/social/rides", {
        method: "POST",
        body: {
          title,
          description,
          theme,
          meet_area_label: meetLabel,
          meet_area_lat: meetLat,
          meet_area_lng: meetLng,
          ...(exactLat && exactLng
            ? { exact_meeting_lat: Number(exactLat), exact_meeting_lng: Number(exactLng) }
            : {}),
          exact_meeting_notes: exactNotes,
          start_time: sgtIso(startLocal),
          end_time: sgtIso(endLocal),
          pace_preference: pace,
          experience_level: experience,
          route_id: routeId || routesQuery.data?.items[0]?.id || undefined,
          distance_km: distance,
          break_frequency_minutes: breakFrequency,
          group_size_max: groupSize,
          beginner_friendly: beginner,
          no_drop: noDrop,
          accessibility_notes: accessibility,
          expectations,
          fallback_route_notes: fallback,
          regroup_points: regroup.split(/[\n,]/).map((item) => item.trim()).filter(Boolean),
          visibility,
          chat_enabled: chat,
        },
      }),
    onSuccess: (ride) => router.push(`/social/${ride.id}/leader`),
  });

  if (status === "loading") return <Skeleton className="h-72 w-full" />;
  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Host a ride</h1>
        <p className="mt-3 text-[14px] text-ink-soft">Sign in with a ride-leader account to create a hosted ride.</p>
        <ButtonLink href="/login" className="mt-4">
          Sign in
        </ButtonLink>
      </div>
    );
  }
  if (!["ride_leader", "moderator", "admin"].includes(user.role)) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Hosting needs a leader profile</h1>
        <p className="mt-3 text-[14px] leading-relaxed text-ink-soft">
          Ride leadership is a reviewed role on RideScapes. It is not a speed or performance badge. Ask the platform team
          to review a leader profile before you publish a hosted ride.
        </p>
        <ButtonLink href="/social" className="mt-4" variant="secondary">
          Back to social rides
        </ButtonLink>
      </div>
    );
  }

  return (
    <div className="max-w-5xl">
      <Link href="/social" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Social rides
      </Link>
      <h1 className="page-title">Host a ride</h1>
      <p className="mt-2 max-w-[70ch] text-[14px] leading-relaxed text-ink-soft">
        Start with a draft. You will set the leader checklist and review the route card in the leader console before
        publishing. Public discovery uses the approximate meeting area only.
      </p>
      {mutation.isError ? <ErrorNote error={mutation.error} /> : null}
      <form
        className="mt-5 grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]"
        onSubmit={(event) => {
          event.preventDefault();
          mutation.mutate();
        }}
      >
        <div className="space-y-4">
          <fieldset className="border border-rule bg-surface p-4">
            <legend className="px-1 text-[13px] font-semibold">Ride basics</legend>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Title" htmlFor="ride-title" className="sm:col-span-2">
                <Input id="ride-title" value={title} onChange={(event) => setTitle(event.target.value)} minLength={4} maxLength={200} required />
              </Field>
              <Field label="Description" htmlFor="ride-description" className="sm:col-span-2">
                <Textarea id="ride-description" value={description} onChange={(event) => setDescription(event.target.value)} minLength={20} maxLength={4000} required />
              </Field>
              <Field label="Theme" htmlFor="ride-theme">
                <Input id="ride-theme" value={theme} onChange={(event) => setTheme(event.target.value)} maxLength={80} required />
              </Field>
              <Field label="Published route card" htmlFor="ride-route">
                <Select id="ride-route" value={routeId || routesQuery.data?.items[0]?.id || ""} onChange={(event) => setRouteId(event.target.value)}>
                  {routesQuery.data?.items.map((route) => (
                    <option key={route.id} value={route.id}>{route.title}</option>
                  ))}
                </Select>
              </Field>
              <Field label="Start" htmlFor="ride-start">
                <Input id="ride-start" type="datetime-local" value={startLocal} onChange={(event) => setStartLocal(event.target.value)} required />
              </Field>
              <Field label="End" htmlFor="ride-end">
                <Input id="ride-end" type="datetime-local" value={endLocal} onChange={(event) => setEndLocal(event.target.value)} required />
              </Field>
            </div>
          </fieldset>

          <fieldset className="border border-rule bg-surface p-4">
            <legend className="px-1 text-[13px] font-semibold">Format</legend>
            <div className="grid gap-3 sm:grid-cols-3">
              <Field label="Pace preference" htmlFor="ride-pace">
                <Select id="ride-pace" value={pace} onChange={(event) => setPace(event.target.value)}>
                  <option value="relaxed">Relaxed</option>
                  <option value="conversational">Conversational</option>
                  <option value="steady">Steady</option>
                </Select>
              </Field>
              <Field label="Experience" htmlFor="ride-experience">
                <Select id="ride-experience" value={experience} onChange={(event) => setExperience(event.target.value)}>
                  <option value="new">New to group rides</option>
                  <option value="returning">Returning</option>
                  <option value="experienced">Experienced</option>
                  <option value="all">All levels</option>
                </Select>
              </Field>
              <Field label="Group size" htmlFor="ride-group">
                <Input id="ride-group" type="number" min={2} max={20} value={groupSize} onChange={(event) => setGroupSize(Number(event.target.value))} required />
              </Field>
              <Field label="Distance (km)" htmlFor="ride-distance">
                <Input id="ride-distance" type="number" min={1} value={distance} onChange={(event) => setDistance(Number(event.target.value))} />
              </Field>
              <Field label="Break frequency (min)" htmlFor="ride-break">
                <Input id="ride-break" type="number" min={5} value={breakFrequency} onChange={(event) => setBreakFrequency(Number(event.target.value))} />
              </Field>
              <Field label="Visibility" htmlFor="ride-visibility">
                <Select id="ride-visibility" value={visibility} onChange={(event) => setVisibility(event.target.value)}>
                  <option value="public_approximate">Public approximate area</option>
                  <option value="unlisted">Unlisted link</option>
                  <option value="invite_only">Invite only</option>
                </Select>
              </Field>
            </div>
            <div className="mt-2 flex flex-wrap gap-x-5">
              <Checkbox label="Beginner-friendly" checked={beginner} onChange={(event) => setBeginner(event.target.checked)} />
              <Checkbox label="No-drop format" description="Riders regroup; no one is left behind." checked={noDrop} onChange={(event) => setNoDrop(event.target.checked)} />
              <Checkbox label="Chat enabled" checked={chat} onChange={(event) => setChat(event.target.checked)} />
            </div>
            <Field label="Accessibility notes" htmlFor="ride-access" className="mt-2" hint="Information to discuss, never a promise that the route is accessible.">
              <Textarea id="ride-access" value={accessibility} onChange={(event) => setAccessibility(event.target.value)} maxLength={2000} />
            </Field>
          </fieldset>

          <fieldset className="border border-rule bg-surface p-4">
            <legend className="px-1 text-[13px] font-semibold">Meeting place</legend>
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Public approximate area label" htmlFor="ride-meet-label" className="sm:col-span-2">
                <Input id="ride-meet-label" value={meetLabel} onChange={(event) => setMeetLabel(event.target.value)} minLength={3} maxLength={160} required />
              </Field>
              <Field label="Approximate area latitude" htmlFor="ride-meet-lat">
                <Input id="ride-meet-lat" type="number" step="0.00001" value={meetLat} onChange={(event) => setMeetLat(Number(event.target.value))} required />
              </Field>
              <Field label="Approximate area longitude" htmlFor="ride-meet-lng">
                <Input id="ride-meet-lng" type="number" step="0.00001" value={meetLng} onChange={(event) => setMeetLng(Number(event.target.value))} required />
              </Field>
              <Field label="Exact meeting latitude (members only)" htmlFor="ride-exact-lat">
                <Input id="ride-exact-lat" type="number" step="0.00001" value={exactLat} onChange={(event) => setExactLat(event.target.value)} placeholder="optional" />
              </Field>
              <Field label="Exact meeting longitude (members only)" htmlFor="ride-exact-lng">
                <Input id="ride-exact-lng" type="number" step="0.00001" value={exactLng} onChange={(event) => setExactLng(event.target.value)} placeholder="optional" />
              </Field>
              <Field label="Exact meeting notes" htmlFor="ride-exact-notes" className="sm:col-span-2">
                <Input id="ride-exact-notes" value={exactNotes} onChange={(event) => setExactNotes(event.target.value)} maxLength={1000} />
              </Field>
            </div>
            <div className="mt-2">
              <p className="text-[11px] font-semibold text-ink-soft">Pick the approximate area on the map</p>
              <MapView
                points={meetPoint}
                className="mt-1 h-[220px] w-full"
                center={[meetLat, meetLng]}
                zoom={14}
                fit={false}
                onMapClick={(lat, lng) => {
                  setMeetLat(lat);
                  setMeetLng(lng);
                  if (!meetLabel || meetLabel.startsWith("Selected")) setMeetLabel("Selected approximate area");
                }}
                ariaLabel="Click to choose an approximate public meeting area"
              />
              <p className="mt-1 text-[10.5px] leading-snug text-muted">
                The marker is the public approximate area, not the exact meeting point. Never place a home or workplace
                as the meeting area.
              </p>
            </div>
          </fieldset>
        </div>

        <aside className="space-y-4">
          <fieldset className="border border-rule bg-surface p-4">
            <legend className="px-1 text-[13px] font-semibold">Expectations</legend>
            <Field label="Participant expectations" htmlFor="ride-expectations" hint="Plain language. No speed pressure.">
              <Textarea id="ride-expectations" value={expectations} onChange={(event) => setExpectations(event.target.value)} minLength={10} maxLength={4000} required />
            </Field>
            <Field label="Fallback plan" htmlFor="ride-fallback" className="mt-2">
              <Textarea id="ride-fallback" value={fallback} onChange={(event) => setFallback(event.target.value)} maxLength={2000} />
            </Field>
            <Field label="Regroup points" htmlFor="ride-regroup" className="mt-2" hint="One per line or comma-separated.">
              <Textarea id="ride-regroup" value={regroup} onChange={(event) => setRegroup(event.target.value)} />
            </Field>
          </fieldset>
          <div className="border border-rule bg-panel/45 p-4">
            <p className="text-[12.5px] font-semibold text-ink">What happens next</p>
            <ol className="mt-1.5 list-decimal space-y-1 pl-4 text-[11.5px] leading-snug text-muted">
              <li>The ride is created as a draft.</li>
              <li>You complete the leader checklist in the leader console.</li>
              <li>You publish it; the approximate area appears in discovery.</li>
              <li>Requests are private until you approve a participant.</li>
            </ol>
            <Button type="submit" className="mt-3 w-full" loading={mutation.isPending}>
              <Users size={15} aria-hidden /> Create draft ride
            </Button>
            {mutation.isError ? <p className="mt-2 text-[11px] text-danger">{errorMessage(mutation.error)}</p> : null}
          </div>
          <Notice tone="info">
            Public discovery must not expose home or workplace locations, participant lists or live positions. The exact
            point is revealed only after approval.
          </Notice>
        </aside>
      </form>
    </div>
  );
}

function buildMeetPoint(lat: number, lng: number, label: string): MapPoint[] {
  return [
    {
      id: "approx-meeting",
      lat,
      lng,
      title: "Approximate meeting area",
      colour: "#7a4d12",
      description: label,
    },
  ];
}
