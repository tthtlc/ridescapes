"use client";

import { useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  Binoculars,
  Camera,
  Eye,
  Leaf,
  MapPin,
  Pause,
  ShieldQuestion,
  Smartphone,
} from "lucide-react";
import { apiFetch, compressImage, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLocation } from "@/lib/location";
import { ROUTE_KINDS } from "@/lib/evidence";
import { formatDateInput, formatDistance, formatDurationRange, formatTimeInput } from "@/lib/format";
import type {
  ConsentsResponse,
  MediaSummary,
  NatureObservation,
  NatureRouteDetail,
  NatureStop,
  ObservationCategory,
} from "@/lib/types";
import { MapView, type MapLine, type MapPoint } from "@/components/MapView";
import { RouteRibbon } from "@/components/evidence";
import { MetricPlate } from "@/components/routes";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Input, Notice, Select, Skeleton, Textarea } from "@/components/ui";
import { cn } from "@/lib/cn";

export default function NatureRoutePage() {
  const params = useParams<{ routeId: string }>();
  const routeId = params.routeId;
  const queryClient = useQueryClient();
  const routeQuery = useQuery({
    queryKey: ["nature-route", routeId],
    queryFn: () => apiFetch<NatureRouteDetail>(`/api/v1/nature/routes/${routeId}`, { auth: false }),
    enabled: !!routeId,
  });
  const observationsQuery = useQuery({
    queryKey: ["nature-route-observations", routeId],
    queryFn: () => apiFetch<{ items: NatureObservation[] }>(`/api/v1/nature/observations?route_id=${routeId}&limit=6`, { auth: false }),
    enabled: !!routeId,
  });
  const data = routeQuery.data;
  const route = data?.route;
  const mapLines = useMemo<MapLine[]>(() => {
    if (!route?.geometry) return [];
    return [{ id: route.id, coords: route.geometry.coordinates, colour: ROUTE_KINDS.nature.mapColour, weight: 4.5, title: route.title }];
  }, [route]);
  const mapPoints = useMemo<MapPoint[]>(() => {
    if (!data) return [];
    return data.stops
      .filter((stop) => stop.location)
      .map((stop) => ({
        id: stop.id,
        lat: stop.location!.coordinates[1],
        lng: stop.location!.coordinates[0],
        title: `${stop.sequence}. ${stop.name}`,
        colour: ROUTE_KINDS.nature.mapColour,
        description: stop.observation_prompt,
      }));
  }, [data]);

  if (routeQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-12 w-2/3" />
        <Skeleton className="h-[340px] w-full" />
      </div>
    );
  }
  if (routeQuery.isError || !data || !route) {
    return (
      <div>
        <ErrorNote error={routeQuery.error} />
        <ButtonLink href="/nature" variant="secondary" size="sm" className="mt-3">
          <ArrowLeft size={14} aria-hidden /> All nature routes
        </ButtonLink>
      </div>
    );
  }

  return (
    <div>
      <Link href="/nature" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Nature routes
      </Link>
      <div className="grid gap-6 pb-6 lg:grid-cols-[minmax(0,1fr)_330px]">
        <div className="min-w-0">
          <h1 className="page-title mt-2 max-w-[18ch]">{route.title}</h1>
          <p className="mt-3 max-w-[70ch] text-[15px] leading-relaxed text-ink-soft">{route.summary}</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {route.themes.map((theme) => (
              <span key={theme} className="chip chip-park">
                {theme.replaceAll("-", " ")}
              </span>
            ))}
            {route.is_demo ? <span className="chip chip-ochre">Demo fixture</span> : null}
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <ButtonLink href={`/ride/${route.id}`}>
              <Smartphone size={15} aria-hidden /> Open ride mode
            </ButtonLink>
            <ButtonLink href={`/routes/${route.id}`} variant="secondary">
              Route card and evidence
            </ButtonLink>
          </div>
        </div>
        <aside className="border border-rule bg-surface p-4">
          <p className="flex items-center gap-2 text-[12.5px] font-semibold text-ink">
            <Pause size={15} className="text-park" aria-hidden /> Navigation pauses here
          </p>
          <p className="mt-1 text-[12px] leading-relaxed text-muted">
            When you arrive, the ride screen pauses and shows an observation prompt. Record a note, photo or quiet
            nothing. There is no requirement to submit an observation.
          </p>
          <div className="mt-3 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
            Public observations are moderated and use approximate locations. The app never asks you to approach
            wildlife or leave the path.
          </div>
        </aside>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_330px]">
        <div className="min-w-0 space-y-5">
          <div className="border border-rule bg-surface p-4">
            <RouteRibbon
              sections={route.sections}
              stops={route.stops}
              geometry={route.geometry}
              colour={ROUTE_KINDS.nature.colour}
              height={110}
            />
            <div className="mt-2 flex items-start gap-2 border-t border-rule pt-2 text-[11.5px] leading-relaxed text-muted">
              <ShieldQuestion size={14} className="mt-0.5 flex-none" aria-hidden />
              <span>{route.evidence_summary ?? "No route-level evidence summary is published."}</span>
            </div>
            <MetricPlate
              className="mt-3"
              items={[
                { label: "Distance", value: formatDistance(route.distance_m) },
                { label: "Planning time", value: formatDurationRange(route.estimated_duration_min_low, route.estimated_duration_min_high), note: "Observation time is extra" },
                { label: "Stop-and-observe", value: data.stops.length },
              ]}
            />
          </div>

          <div className="map-shell">
            <MapView
              lines={mapLines}
              points={mapPoints}
              className="h-[330px] w-full"
              fit
              ariaLabel={`Nature route map for ${route.title}`}
              showScale
            />
          </div>

          <div>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">Stop-and-observe places</h2>
              <span className="text-[11px] text-muted">Navigation pauses at each</span>
            </div>
            <div className="border-t border-rule">
              {data.stops.map((stop) => (
                <NatureStopPanel
                  key={stop.id}
                  stop={stop}
                  routeId={route.id}
                  onSubmitted={() => void queryClient.invalidateQueries({ queryKey: ["nature-route-observations", routeId] })}
                />
              ))}
            </div>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Leaf size={15} className="text-park" aria-hidden /> Conservation guidance
            </h2>
            <ul className="mt-2 space-y-2">
              {data.guidance.map((item) => (
                <li key={item.id} className="border-t border-rule pt-2 first:border-t-0 first:pt-0">
                  <p className="text-[12px] font-semibold text-ink">{item.title}</p>
                  <p className="mt-0.5 text-[11.5px] leading-relaxed text-muted">{item.body}</p>
                  {item.source_url ? (
                    <a href={item.source_url} target="_blank" rel="noreferrer" className="mt-1 inline-block link-underline text-[10.5px] font-semibold text-ink-soft">
                      {item.publisher ?? "Source"}
                    </a>
                  ) : null}
                </li>
              ))}
            </ul>
          </div>
          <div className="border border-rule bg-panel/45 p-4">
            <h2 className="flex items-center gap-2 text-[13px] font-semibold">
              <Eye size={14} aria-hidden /> Public log
            </h2>
            <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
              Approved observations on this route use approximate public locations. Moderation approval means the note
              passed review, not that a species identification is verified.
            </p>
            <div className="mt-2 border-t border-rule pt-2">
              {observationsQuery.data?.items.map((observation) => (
                <div key={observation.id} className="border-b border-rule py-2 last:border-b-0">
                  <p className="text-[10.5px] font-semibold uppercase tracking-[0.06em] text-park">
                    {observation.category?.name ?? "Observation"} · {observation.status_label.replaceAll("_", " ")}
                  </p>
                  <p className="mt-0.5 text-[11.5px] leading-relaxed text-ink-soft">{observation.note}</p>
                  <p className="mt-0.5 text-[10px] text-muted">{observation.public_area_label ?? "Approximate area"}</p>
                </div>
              ))}
              {!observationsQuery.isLoading && !observationsQuery.data?.items.length ? (
                <p className="text-[11px] text-muted">No approved public observations on this route yet.</p>
              ) : null}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}

function NatureStopPanel({
  stop,
  routeId,
  onSubmitted,
}: {
  stop: NatureStop;
  routeId: string;
  onSubmitted: () => void;
}) {
  const [open, setOpen] = useState(false);
  return (
    <section id={`stop-${stop.id}`} className="scroll-mt-24 border-b border-rule py-4">
      <div className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-3">
        <span className="data-num grid h-8 w-8 place-items-center rounded-full border border-rule-strong bg-surface text-[11px] font-semibold">
          {stop.sequence}
        </span>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-[16px] font-semibold text-ink">{stop.name}</h3>
            {stop.habitat ? <span className="chip chip-park">{stop.habitat}</span> : null}
            {!stop.location ? <span className="chip chip-ochre">Approximate area only</span> : null}
          </div>
          <p className="mt-1 max-w-[70ch] text-[13px] leading-relaxed text-ink-soft">{stop.observation_prompt}</p>
          {stop.conservation_notes ? (
            <p className="mt-1 flex max-w-[70ch] items-start gap-1 text-[11.5px] leading-relaxed text-muted">
              <ShieldQuestion size={12} className="mt-0.5 flex-none" aria-hidden /> {stop.conservation_notes}
            </p>
          ) : null}
          {stop.seasonal_notes ? <p className="mt-1 text-[11px] leading-relaxed text-muted">{stop.seasonal_notes}</p> : null}
          <p className="mt-1 text-[10.5px] text-muted">{stop.location_note}</p>
        </div>
        <Button size="sm" variant="secondary" onClick={() => setOpen((value) => !value)} aria-expanded={open}>
          <Binoculars size={13} aria-hidden /> {open ? "Close" : "Observe"}
        </Button>
      </div>
      {open ? <ObservationForm stop={stop} routeId={routeId} onSubmitted={onSubmitted} /> : null}
    </section>
  );
}

function ObservationForm({
  stop,
  routeId,
  onSubmitted,
}: {
  stop: NatureStop;
  routeId: string;
  onSubmitted: () => void;
}) {
  const { user } = useAuth();
  const { location } = useLocation();
  const categoriesQuery = useQuery({
    queryKey: ["observation-categories"],
    queryFn: () => apiFetch<{ items: ObservationCategory[]; consent_note: string }>("/api/v1/nature/observation-categories", { auth: false }),
    staleTime: 10 * 60_000,
  });
  const consentsQuery = useQuery({
    queryKey: ["my-consents"],
    queryFn: () => apiFetch<ConsentsResponse>("/api/v1/me/consents"),
    enabled: !!user,
  });
  const publicationConsent = consentsQuery.data?.active.find(
    (item) => item.consent_type === "observation_publication" && item.granted,
  );
  const [category, setCategory] = useState("birds");
  const [note, setNote] = useState("");
  const [publish, setPublish] = useState(false);
  const [acknowledged, setAcknowledged] = useState(false);
  const [manualArea, setManualArea] = useState(stop.public_area_label ?? "");
  const [photoId, setPhotoId] = useState<string | null>(null);
  const [photoName, setPhotoName] = useState<string | null>(null);
  const [photoBusy, setPhotoBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const mutation = useMutation({
    mutationFn: async () => {
      if (!user) throw new Error("Sign in to record an observation.");
      if (note.trim().length < 5) throw new Error("Add a short note first.");
      if (publish && !acknowledged) throw new Error("Acknowledge the data-use disclosure before requesting publication.");
      const observedAt = new Date().toISOString();
      return apiFetch<NatureObservation & { next_step: string }>("/api/v1/nature/observations", {
        method: "POST",
        body: {
          category_slug: category,
          note: note.trim(),
          observed_at: observedAt,
          ...(location ? { lat: location.lat, lng: location.lng } : {}),
          route_id: routeId,
          nature_stop_id: stop.id,
          ...(photoId ? { photo_media_id: photoId } : {}),
          publish_requested: publish,
          data_use_acknowledged: acknowledged,
          public_area_label: manualArea || stop.public_area_label || undefined,
        },
      });
    },
    onSuccess: () => {
      setNote("");
      setPhotoId(null);
      setPhotoName(null);
      setPublish(false);
      setAcknowledged(false);
      setError(null);
      onSubmitted();
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const uploadPhoto = async (file: File) => {
    setPhotoBusy(true);
    setError(null);
    try {
      const blob = await compressImage(file);
      const formData = new FormData();
      formData.append("file", blob, file.name.replace(/\.[^.]+$/, ".jpg"));
      formData.append("kind", "image");
      formData.append("is_public", "false");
      formData.append("alt_text", `Observation photo at ${stop.name}`);
      formData.append("license_name", "CC BY 4.0");
      formData.append("attribution", "Uploaded by observer");
      const media = await apiFetch<MediaSummary>("/api/v1/media", { method: "POST", formData });
      setPhotoId(media.id);
      setPhotoName(file.name);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setPhotoBusy(false);
    }
  };

  if (!user) {
    return (
      <div className="mt-3 border border-rule bg-surface p-3">
        <Notice tone="info" title="Sign in to record a private or moderated observation">
          Reading the route and guidance does not require an account. Observations are tied to a consent record and a
          moderation workflow.
          <div className="mt-2">
            <ButtonLink href="/login" size="sm" variant="secondary">
              Sign in
            </ButtonLink>
          </div>
        </Notice>
      </div>
    );
  }

  return (
    <form
      className="mt-3 border border-rule bg-surface p-3"
      onSubmit={(event) => {
        event.preventDefault();
        mutation.mutate();
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Observation category" htmlFor={`category-${stop.id}`}>
          <Select id={`category-${stop.id}`} value={category} onChange={(event) => setCategory(event.target.value)}>
            {(categoriesQuery.data?.items ?? []).map((item) => (
              <option key={item.slug} value={item.slug}>
                {item.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Approximate area label" htmlFor={`area-${stop.id}`} hint="Shown publicly instead of exact coordinates.">
          <Input id={`area-${stop.id}`} value={manualArea} onChange={(event) => setManualArea(event.target.value)} maxLength={160} />
        </Field>
      </div>
      <Field
        label="What did you observe?"
        htmlFor={`note-${stop.id}`}
        className="mt-2"
        hint="Observe from the path. Do not approach, feed, net or handle wildlife. Record behaviour and habitat, not pursuit."
      >
        <Textarea
          id={`note-${stop.id}`}
          value={note}
          onChange={(event) => setNote(event.target.value)}
          minLength={5}
          maxLength={2000}
          required
          placeholder="What did you see or hear? Include conditions if relevant."
        />
      </Field>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          className="sr-only"
          onChange={(event) => {
            const file = event.target.files?.[0];
            if (file) void uploadPhoto(file);
          }}
          aria-label="Attach observation photo"
        />
        <Button type="button" size="sm" variant="secondary" loading={photoBusy} onClick={() => fileRef.current?.click()}>
          <Camera size={13} aria-hidden /> {photoId ? "Replace photo" : "Add photo"}
        </Button>
        {photoName ? <span className="text-[11px] text-muted">{photoName} · uploaded</span> : null}
        {location ? (
          <span className="flex items-center gap-1 text-[10.5px] text-muted">
            <MapPin size={11} aria-hidden /> Location from current session, accuracy ±{Math.round(location.accuracy_m ?? 0)} m
          </span>
        ) : (
          <span className="text-[10.5px] text-muted">No precise location attached; area label will be used.</span>
        )}
      </div>
      <div className="mt-2 border-t border-rule pt-2">
        <Checkbox
          label="Submit for moderation and possible public display"
          description="Public observations show an approximate location only. You can keep it private by leaving this unchecked."
          checked={publish}
          onChange={(event) => setPublish(event.target.checked)}
        />
        {publish ? (
          <>
            <Checkbox
              label="I understand and acknowledge the data-use disclosure"
              description="Approved observations show my note, category and approximate area publicly. Exact coordinates stay visible only to me and moderators. I can edit or withdraw my account data."
              checked={acknowledged}
              onChange={(event) => setAcknowledged(event.target.checked)}
            />
            {!publicationConsent ? (
              <Notice tone="warning" className="mt-1">
                The observation-publication consent is not active. <Link href="/profile" className="underline">Grant it in Profile &amp; privacy</Link> before
                requesting public display, or save this observation privately.
              </Notice>
            ) : null}
          </>
        ) : null}
      </div>
      {error ? <p className="mt-2 text-[12px] font-medium text-danger" role="alert">{error}</p> : null}
      {mutation.isSuccess ? (
        <Notice tone="success" className="mt-2" title={publish ? "Submitted to moderation" : "Observation saved privately"}>
          {mutation.data?.next_step ?? "Your observation is saved."}
        </Notice>
      ) : null}
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <Button type="submit" size="sm" loading={mutation.isPending} disabled={publish && !publicationConsent}>
          {publish ? "Submit to moderation" : "Save private observation"}
        </Button>
        <span className="text-[10.5px] text-muted">Nothing is published until a moderator approves it.</span>
      </div>
    </form>
  );
}
