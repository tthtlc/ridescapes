"use client";
import Link from "next/link";

import { Suspense, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, Camera } from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDateInput } from "@/lib/format";
import type { PhotoItinerary } from "@/lib/types";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Input, Notice, Select, Skeleton } from "@/components/ui";

interface PhotoRoute {
  id: string;
  title: string;
  summary: string;
  themes: string[];
  distance_m: number | null;
  evidence_summary: string | null;
}

export default function NewPhotoItineraryPage() {
  return (
    <Suspense fallback={<Skeleton className="h-72 w-full" />}>
      <NewPhotoItineraryForm />
    </Suspense>
  );
}

function NewPhotoItineraryForm() {
  const { user, status } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const routesQuery = useQuery({
    queryKey: ["photo-routes-new"],
    queryFn: () => apiFetch<{ items: PhotoRoute[] }>("/api/v1/photo/routes", { auth: false }),
  });
  const routes = routesQuery.data?.items ?? [];
  const [routeId, setRouteId] = useState(searchParams.get("route") ?? "");
  const [title, setTitle] = useState("Marina Bay evening photo loop");
  const [theme, setTheme] = useState("skyline");
  const [subject, setSubject] = useState("Water, architecture and evening light");
  const [date, setDate] = useState(formatDateInput(new Date(Date.now() + 86_400_000)));
  const [startTime, setStartTime] = useState("06:30");
  const [direction, setDirection] = useState("forward");
  const [stopCount, setStopCount] = useState(5);
  const [dwell, setDwell] = useState(20);
  const [isPrivate, setIsPrivate] = useState(true);
  const selectedRoute = useMemo(
    () => routes.find((route) => route.id === (routeId || routes[0]?.id)),
    [routes, routeId],
  );
  const mutation = useMutation({
    mutationFn: async () => {
      const chosen = routeId || routes[0]?.id;
      if (!chosen) throw new Error("Choose a photo route first.");
      return apiFetch<PhotoItinerary>("/api/v1/photo/itineraries", {
        method: "POST",
        body: {
          title,
          theme,
          subject,
          itinerary_date: date,
          start_time: `${startTime}:00`,
          direction,
          stop_count: stopCount,
          route_id: chosen,
          dwell_minutes: dwell,
          is_private: isPrivate,
        },
      });
    },
    onSuccess: (itinerary) => router.push(`/photo/${itinerary.id}`),
  });

  if (status === "loading") return <Skeleton className="h-72 w-full" />;
  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Plan a photo itinerary</h1>
        <p className="mt-3 text-[14px] text-ink-soft">A private itinerary needs an account so it stays private to you.</p>
        <ButtonLink href="/login" className="mt-4">
          Sign in
        </ButtonLink>
      </div>
    );
  }

  return (
    <div className="max-w-4xl">
      <Link href="/photo" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Photo rides
      </Link>
      <h1 className="page-title">Plan a photo itinerary</h1>
      <p className="mt-2 max-w-[68ch] text-[14px] leading-relaxed text-ink-soft">
        Choose a published photo route and the time you want to be photographing. RideScapes selects viewpoints spread
        along that route, estimates arrival windows and sun positions, and keeps the riding line separate from the
        photographing point.
      </p>
      {routesQuery.isError ? <ErrorNote error={routesQuery.error} /> : null}
      <form
        className="mt-5 grid gap-4 lg:grid-cols-[minmax(0,1fr)_340px]"
        onSubmit={(event) => {
          event.preventDefault();
          mutation.mutate();
        }}
      >
        <div className="border border-rule bg-surface p-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Published photo route" htmlFor="photo-route" className="sm:col-span-2">
              <Select
                id="photo-route"
                value={routeId || routes[0]?.id || ""}
                onChange={(event) => setRouteId(event.target.value)}
                required
              >
                {routes.map((route) => (
                  <option key={route.id} value={route.id}>
                    {route.title}
                  </option>
                ))}
              </Select>
            </Field>
            <Field label="Itinerary title" htmlFor="photo-title" className="sm:col-span-2">
              <Input id="photo-title" value={title} onChange={(event) => setTitle(event.target.value)} minLength={3} maxLength={200} required />
            </Field>
            <Field label="Date" htmlFor="photo-date">
              <Input id="photo-date" type="date" value={date} min={formatDateInput(new Date())} onChange={(event) => setDate(event.target.value)} required />
            </Field>
            <Field label="Start time" htmlFor="photo-start">
              <Input id="photo-start" type="time" value={startTime} onChange={(event) => setStartTime(event.target.value)} required />
            </Field>
            <Field label="Subject" htmlFor="photo-subject" className="sm:col-span-2" hint="What are you going to photograph? This stays private.">
              <Input id="photo-subject" value={subject} onChange={(event) => setSubject(event.target.value)} maxLength={200} required />
            </Field>
            <Field label="Theme" htmlFor="photo-theme">
              <Input id="photo-theme" value={theme} onChange={(event) => setTheme(event.target.value)} maxLength={80} required />
            </Field>
            <Field label="Direction" htmlFor="photo-direction">
              <Select id="photo-direction" value={direction} onChange={(event) => setDirection(event.target.value)}>
                <option value="forward">Forward along route</option>
                <option value="reverse">Reverse along route</option>
              </Select>
            </Field>
            <Field label="Desired stops" htmlFor="photo-stops">
              <Input
                id="photo-stops"
                type="number"
                min={2}
                max={8}
                value={stopCount}
                onChange={(event) => setStopCount(Number(event.target.value))}
                required
              />
            </Field>
            <Field label="Dwell at each stop" htmlFor="photo-dwell" hint="Minutes for photographing; added to the arrival window.">
              <Input
                id="photo-dwell"
                type="number"
                min={5}
                max={120}
                value={dwell}
                onChange={(event) => setDwell(Number(event.target.value))}
                required
              />
            </Field>
          </div>
          <Checkbox
            className="mt-2"
            label="Keep this itinerary private"
            description="Private itineraries are visible only to you and moderators. You can publish a curated route later with a separate permission confirmation."
            checked={isPrivate}
            onChange={(event) => setIsPrivate(event.target.checked)}
          />
          {mutation.isError ? (
            <Notice tone="error" className="mt-3" title="Itinerary not created">
              {errorMessage(mutation.error)}
            </Notice>
          ) : null}
          <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-rule pt-3">
            <Button type="submit" loading={mutation.isPending} disabled={!routes.length}>
              <Camera size={15} aria-hidden /> Create itinerary
            </Button>
            <span className="text-[11px] text-muted">Nothing is published unless you explicitly publish a route.</span>
          </div>
        </div>
        <aside className="space-y-3">
          <div className="border border-rule bg-panel/45 p-4">
            <p className="text-[12.5px] font-semibold text-ink">Selected route</p>
            <p className="mt-1 text-[14px] font-semibold text-ink-soft">{selectedRoute?.title ?? "No route selected"}</p>
            <p className="mt-1 text-[12px] leading-relaxed text-muted">{selectedRoute?.summary ?? "Choose a published photo route."}</p>
            {selectedRoute?.evidence_summary ? (
              <p className="mt-2 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">{selectedRoute.evidence_summary}</p>
            ) : null}
          </div>
          <div className="border border-rule bg-surface p-4">
            <p className="text-[12.5px] font-semibold text-ink">What will be estimated</p>
            <ul className="mt-1.5 space-y-1 text-[11.5px] leading-snug text-muted">
              <li>Arrival range per viewpoint, with a busy-day allowance.</li>
              <li>Sun altitude, azimuth and daylight phase at each stop.</li>
              <li>Separate riding instructions and photographing instructions.</li>
              <li>Do-not-block-path, park-bicycle, do-not-trespass prompts at every stop.</li>
            </ul>
            <p className="mt-2 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
              Arrival and sun values are estimates. Check route notices, access and weather on the day.
            </p>
          </div>
        </aside>
      </form>
    </div>
  );
}
