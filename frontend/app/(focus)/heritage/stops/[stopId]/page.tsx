"use client";

import { useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  BookOpen,
  Clock3,
  Headphones,
  Info,
  MapPin,
  Play,
  ShieldQuestion,
  Square,
  Volume2,
} from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLocation } from "@/lib/location";
import { formatDateTime } from "@/lib/format";
import type { HeritageStopDetail, MediaSummary } from "@/lib/types";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Input, Notice, Skeleton } from "@/components/ui";

interface AudioItem extends MediaSummary {
  variation: string;
  locked: boolean;
}

export default function HeritageStopPlayerPage() {
  const params = useParams<{ stopId: string }>();
  const stopId = params.stopId;
  const { user } = useAuth();
  const { location, requestPrecise, status: locationStatus } = useLocation();
  const [manualLat, setManualLat] = useState("");
  const [manualLng, setManualLng] = useState("");
  const [confirmedStopped, setConfirmedStopped] = useState(false);
  const [playbackToken, setPlaybackToken] = useState<string | null>(null);
  const [audio, setAudio] = useState<AudioItem[] | null>(null);
  const [selectedAudio, setSelectedAudio] = useState<string | null>(null);
  const [unlockError, setUnlockError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stopQuery = useQuery({
    queryKey: ["heritage-stop", stopId],
    queryFn: () => apiFetch<HeritageStopDetail>(`/api/v1/heritage/stops/${stopId}`, { auth: false }),
    enabled: !!stopId,
  });
  const stop = stopQuery.data;
  const lat = location?.lat ?? Number(manualLat);
  const lng = location?.lng ?? Number(manualLng);
  const coordinatesUsable = Number.isFinite(lat) && Number.isFinite(lng) && !!lat && !!lng;

  const unlock = useMutation({
    mutationFn: async () => {
      if (!confirmedStopped) throw new Error("Confirm that you have stopped in a safe place.");
      if (!coordinatesUsable) throw new Error("Use your location or enter your current latitude and longitude.");
      const progress = await apiFetch<{ playback_token: string; unlocked_until: string; distance_m: number }>(
        `/api/v1/heritage/stops/${stopId}/progress`,
        {
          method: "POST",
          body: { lat, lng, stopped: true, stopped_seconds: 5 },
        },
      );
      const media = await apiFetch<{ audio: AudioItem[]; audio_locked: boolean; audio_unlock_active: boolean }>(
        `/api/v1/heritage/stops/${stopId}/media?playback_token=${encodeURIComponent(progress.playback_token)}`,
      );
      return { progress, media };
    },
    onSuccess: ({ progress, media }) => {
      setPlaybackToken(progress.playback_token);
      setAudio(media.audio);
      setUnlockError(null);
      setSelectedAudio(media.audio[0]?.url ?? null);
    },
    onError: (error) => setUnlockError(errorMessage(error)),
  });

  const activeAudio = useMemo(() => {
    const list = audio ?? stop?.media.audio ?? [];
    return list;
  }, [audio, stop]);

  if (stopQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-4 w-40" />
        <Skeleton className="h-12 w-3/4" />
        <Skeleton className="h-[300px] w-full" />
      </div>
    );
  }
  if (stopQuery.isError || !stop) {
    return (
      <div>
        <ErrorNote error={stopQuery.error} />
        <ButtonLink href="/heritage" variant="secondary" size="sm" className="mt-3">
          <ArrowLeft size={14} aria-hidden /> Heritage routes
        </ButtonLink>
      </div>
    );
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4">
        <Link href={`/heritage/${stop.route_id}`} className="inline-flex min-h-[36px] items-center gap-1 text-[11.5px] text-muted hover:text-ink">
          <ArrowLeft size={13} aria-hidden /> Back to {stop.route_title}
        </Link>
        <span className="chip chip-path">
          <MapPin size={11} aria-hidden /> Stop {stop.sequence}
        </span>
      </div>
      <article>
        <header>
          <h1 className="page-title mt-1.5 max-w-[20ch]">{stop.title}</h1>
          <p className="mt-3 max-w-[68ch] text-[15.5px] leading-relaxed text-ink-soft">{stop.short_text}</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            <span className="chip">
              <Clock3 size={11} aria-hidden /> {String(stop.opening_hours.note ?? "Check opening hours before visiting")}
            </span>
            {stop.media.audio_unlock_active ? <span className="chip chip-park">An unlock is active in this session</span> : null}
          </div>
        </header>

        <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
          <div className="min-w-0 space-y-6">
            {stop.media.image ? (
              <figure>
                <img
                  src={stop.media.image.url ?? undefined}
                  alt={stop.media.image.alt_text ?? `Illustration for ${stop.title}`}
                  className="aspect-[3/2] w-full border border-rule object-cover"
                />
                <figcaption className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[10.5px] text-muted">
                  <span>{stop.media.image.attribution}</span>
                  <span>{stop.media.image.license}</span>
                </figcaption>
              </figure>
            ) : null}

            <section aria-labelledby="story-heading">
              <h2 id="story-heading" className="section-title">
                The story
              </h2>
              <div className="prose-copy mt-2">
                {stop.long_text.split("\n").filter(Boolean).map((paragraph) => (
                  <p key={paragraph.slice(0, 40)}>{paragraph}</p>
                ))}
              </div>
            </section>

            <section aria-labelledby="factual-heading" className="grid gap-4 sm:grid-cols-2">
              <div className="border border-rule bg-surface p-4">
                <h2 id="factual-heading" className="flex items-center gap-2 text-[13px] font-semibold text-ink">
                  <BookOpen size={14} aria-hidden /> Sourced facts
                </h2>
                <p className="mt-2 text-[12.5px] leading-relaxed text-ink-soft">{stop.factual_vs_interpretation.factual_content}</p>
              </div>
              <div className="border border-rule bg-panel/45 p-4">
                <h2 className="flex items-center gap-2 text-[13px] font-semibold text-ink">
                  <Info size={14} aria-hidden /> Editorial interpretation
                </h2>
                <p className="mt-2 text-[12.5px] leading-relaxed text-ink-soft">
                  {stop.factual_vs_interpretation.editorial_interpretation ??
                    "This stop does not add an editorial interpretation beyond the sourced facts."}
                </p>
                <p className="mt-2 text-[10.5px] leading-snug text-muted">{stop.factual_vs_interpretation.note}</p>
              </div>
            </section>

            <section aria-labelledby="practical-heading">
              <h2 id="practical-heading" className="section-title">
                Visiting notes
              </h2>
              <dl className="mt-2 border-t border-rule text-[12.5px]">
                {[
                  ["Admission", stop.admission_notes],
                  ["Accessibility", stop.accessibility_notes],
                  ["Bicycle parking", stop.bicycle_parking_notes],
                  ["Stop guidance", stop.route_stop.stopping_guidance],
                  ["Access notes", stop.route_stop.access_notes],
                ].map(([label, value]) =>
                  value ? (
                    <div key={label} className="grid grid-cols-[120px_minmax(0,1fr)] gap-3 border-b border-rule py-2">
                      <dt className="font-medium text-muted">{label}</dt>
                      <dd className="text-ink-soft">{value}</dd>
                    </div>
                  ) : null,
                )}
              </dl>
              <p className="mt-2 text-[11px] leading-snug text-muted">
                Designated stopping place is a curation label, not a field-verified safety assessment. Check the site
                and use your own judgement.
              </p>
            </section>

            <section aria-labelledby="sources-heading">
              <h2 id="sources-heading" className="section-title flex items-center gap-2">
                <ShieldQuestion size={16} /> Sources
              </h2>
              <p className="mt-1 text-[11.5px] text-muted">Every historical claim above is supported by at least one of these sources.</p>
              <ul className="mt-2 border-t border-rule">
                {stop.sources.map((source) => (
                  <li key={`${source.url}-${source.title}`} className="border-b border-rule py-2.5">
                    <a href={source.url} target="_blank" rel="noreferrer" className="link-underline text-[13px] font-semibold text-ink">
                      {source.title}
                    </a>
                    <p className="mt-0.5 text-[11px] text-muted">
                      {source.publisher} · accessed {formatDateTime(source.accessed_at)}
                    </p>
                    {source.supports_claim ? <p className="mt-1 text-[11.5px] leading-snug text-ink-soft">{source.supports_claim}</p> : null}
                  </li>
                ))}
              </ul>
            </section>

            {stop.transcript ? (
              <details className="border border-rule bg-surface p-3">
                <summary className="cursor-pointer text-[12px] font-semibold text-ink">Read the full transcript</summary>
                <p className="mt-2 whitespace-pre-line text-[12.5px] leading-relaxed text-ink-soft">{stop.transcript}</p>
              </details>
            ) : null}
          </div>

          <aside className="min-w-0">
            <div className="sticky top-4 border border-rule bg-surface p-4">
              <h2 className="flex items-center gap-2 text-[14px] font-semibold text-ink">
                <Headphones size={16} className="text-path" aria-hidden /> Audio at this stop
              </h2>
              <p className="mt-1.5 text-[11.5px] leading-relaxed text-muted">{stop.media.unlock_policy}</p>
              {playbackToken ? (
                <div className="mt-3">
                  <p className="flex items-center gap-1.5 text-[11.5px] font-semibold text-park">
                    <Volume2 size={14} aria-hidden /> Unlocked at this stop
                  </p>
                  <div className="mt-2 grid gap-1.5">
                    {activeAudio.map((item) => (
                      <Button
                        key={item.variation}
                        size="sm"
                        variant={selectedAudio === item.url ? "primary" : "secondary"}
                        onClick={() => {
                          if (item.url) {
                            setSelectedAudio(item.url);
                            requestAnimationFrame(() => {
                              audioRef.current?.load();
                              void audioRef.current?.play().catch(() => undefined);
                            });
                          }
                        }}
                      >
                        {selectedAudio === item.url ? <Square size={12} aria-hidden /> : <Play size={12} aria-hidden />}
                        {item.variation === "short" ? "Play short version" : "Play long version"}
                      </Button>
                    ))}
                  </div>
                  {selectedAudio ? (
                    <audio ref={audioRef} controls src={selectedAudio} className="mt-3 w-full" preload="none">
                      Your browser does not support audio playback.
                    </audio>
                  ) : null}
                  <p className="mt-2 text-[10.5px] leading-snug text-muted">
                    Audio is synthetic narration from the reviewed transcript, CC BY 4.0. It stops only when you leave or
                    the unlock expires; it never autoplays.
                  </p>
                  <details className="mt-2 border-t border-rule pt-2">
                    <summary className="cursor-pointer text-[11px] font-semibold text-muted">Revoke this playback</summary>
                    <button
                      type="button"
                      className="mt-1 text-[11px] font-semibold text-danger underline underline-offset-2"
                      onClick={() => {
                        setPlaybackToken(null);
                        setAudio(null);
                        setSelectedAudio(null);
                        audioRef.current?.pause();
                      }}
                    >
                      Hide audio controls now
                    </button>
                  </details>
                </div>
              ) : (
                <div className="mt-3">
                  {!user ? (
                    <Notice tone="info">
                      Sign in to unlock audio at the stop. You can read every text and source without signing in.
                      <div className="mt-2">
                        <ButtonLink href="/login" size="sm" variant="secondary">
                          Sign in
                        </ButtonLink>
                      </div>
                    </Notice>
                  ) : (
                    <form
                      className="space-y-2"
                      onSubmit={(event) => {
                        event.preventDefault();
                        setUnlockError(null);
                        unlock.mutate();
                      }}
                    >
                      <p className="rounded-[2px] bg-panel px-2.5 py-2 text-[11.5px] leading-snug text-ink-soft">
                        Park clear of the path. Do not use the phone while moving. The app records a five-minute unlock
                        after a 3-second stopped confirmation; it cannot prove you are stationary.
                      </p>
                      <Checkbox
                        label="I have stopped in a safe place"
                        description="Required before audio can unlock. This is your explicit confirmation."
                        checked={confirmedStopped}
                        onChange={(event) => setConfirmedStopped(event.target.checked)}
                      />
                      <div className="flex items-center gap-1.5">
                        <Button
                          type="button"
                          size="sm"
                          variant="secondary"
                          loading={locationStatus === "precise"}
                          onClick={() => void requestPrecise()}
                        >
                          <MapPin size={13} aria-hidden /> Use precise location
                        </Button>
                        <span className="text-[10.5px] text-muted">
                          {location ? `±${Math.round(location.accuracy_m ?? 0)} m` : "Location off"}
                        </span>
                      </div>
                      {!location ? (
                        <div className="grid grid-cols-2 gap-1.5">
                          <Field label="Your latitude">
                            <Input
                              inputMode="decimal"
                              value={manualLat}
                              onChange={(event) => setManualLat(event.target.value)}
                              placeholder="1.28479"
                              className="min-h-[34px] px-2 py-1 text-[12px]"
                            />
                          </Field>
                          <Field label="Your longitude">
                            <Input
                              inputMode="decimal"
                              value={manualLng}
                              onChange={(event) => setManualLng(event.target.value)}
                              placeholder="103.83218"
                              className="min-h-[34px] px-2 py-1 text-[12px]"
                            />
                          </Field>
                        </div>
                      ) : null}
                      <p className="text-[10.5px] leading-snug text-muted">
                        Manual entry is a fallback for denied or unavailable browser location. It is not a claim that
                        you are at the stop.
                      </p>
                      <Button type="submit" size="sm" className="w-full" loading={unlock.isPending} disabled={!confirmedStopped}>
                        Unlock this stop
                      </Button>
                      {unlockError ? <p className="text-[11.5px] font-medium text-danger" role="alert">{unlockError}</p> : null}
                    </form>
                  )}
                </div>
              )}
              <div className="mt-4 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
                <p className="font-semibold text-ink-soft">No screen while riding</p>
                <p className="mt-1">The ride screen shows only the next stop and arrival control. Open this player after stopping.</p>
              </div>
            </div>
          </aside>
        </div>
      </article>
    </div>
  );
}
