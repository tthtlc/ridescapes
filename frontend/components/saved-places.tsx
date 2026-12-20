"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, BookmarkPlus, MapPin, Pencil, Trash2, X } from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/cn";
import type { SavedPlace, SavedPlaceList } from "@/lib/types";
import { EvidenceBadge } from "@/components/evidence";
import { Button, ButtonLink, ErrorNote, Field, Input, Notice, Select, Skeleton, Textarea } from "@/components/ui";

export function useSavedPlaces() {
  const { status } = useAuth();
  return useQuery({
    queryKey: ["saved-places"],
    queryFn: () => apiFetch<SavedPlaceList>("/api/v1/me/saved-places"),
    enabled: status === "authenticated",
    staleTime: 30_000,
  });
}

export function plannerHref(
  point: { lat: number; lng: number; name: string },
  endpoint: "start" | "end",
) {
  const params = new URLSearchParams({
    [`${endpoint}_lat`]: point.lat.toFixed(6),
    [`${endpoint}_lng`]: point.lng.toFixed(6),
    [`${endpoint}_label`]: point.name,
  });
  return `/planner?${params.toString()}`;
}

function SignInPrompt({ message }: { message: string }) {
  const pathname = usePathname();
  return (
    <div className="border border-rule bg-panel/50 p-3">
      <p className="text-[11.5px] leading-snug text-muted">{message}</p>
      <ButtonLink
        href={`/login?next=${encodeURIComponent(pathname ?? "/explore")}`}
        size="sm"
        variant="secondary"
        className="mt-2"
      >
        Sign in
      </ButtonLink>
    </div>
  );
}

export interface SavedPlaceSource {
  layer?: string | null;
  feature_id?: string | null;
  url?: string | null;
  evidence_category?: string | null;
  evidence_status?: string | null;
}

export function SavePlaceForm({
  lat,
  lng,
  defaultName,
  source,
  onSaved,
  onCancel,
}: {
  lat: number;
  lng: number;
  defaultName: string;
  source?: SavedPlaceSource;
  onSaved?: (place: SavedPlace) => void;
  onCancel: () => void;
}) {
  const { status } = useAuth();
  const queryClient = useQueryClient();
  const [name, setName] = useState(defaultName.slice(0, 80));
  const [note, setNote] = useState("");
  const [localError, setLocalError] = useState<string | null>(null);

  useEffect(() => {
    setName(defaultName.slice(0, 80));
    setNote("");
    setLocalError(null);
  }, [defaultName, lat, lng]);

  const create = useMutation({
    mutationFn: () =>
      apiFetch<SavedPlace>("/api/v1/me/saved-places", {
        method: "POST",
        body: {
          name: name.trim(),
          note: note.trim() || null,
          lat,
          lng,
          source_layer: source?.layer ?? null,
          source_feature_id: source?.feature_id ?? null,
          source_url: source?.url ?? null,
          evidence_category: source?.evidence_category ?? null,
          evidence_status: source?.evidence_status ?? null,
        },
      }),
    onSuccess: (place) => {
      void queryClient.invalidateQueries({ queryKey: ["saved-places"] });
      onSaved?.(place);
    },
    onError: (error) => setLocalError(errorMessage(error)),
  });

  if (status !== "authenticated") {
    return (
      <SignInPrompt message="Sign in to keep this point in your saved places and reuse it as a route-planner start or destination." />
    );
  }

  return (
    <form
      className="border border-rule bg-surface p-3"
      onSubmit={(event) => {
        event.preventDefault();
        setLocalError(null);
        if (!name.trim()) {
          setLocalError("Give the place a name.");
          return;
        }
        create.mutate();
      }}
    >
      <div className="flex items-start justify-between gap-2">
        <p className="flex items-center gap-1.5 text-[12px] font-semibold text-ink">
          <BookmarkPlus size={13} aria-hidden /> Save this place
        </p>
        <button
          type="button"
          onClick={onCancel}
          aria-label="Cancel saving this place"
          className="p-1 text-muted hover:text-ink"
        >
          <X size={13} aria-hidden />
        </button>
      </div>
      <p className="data-num mt-1 text-[10.5px] text-muted">
        {lat.toFixed(5)}, {lng.toFixed(5)}
      </p>
      {source?.layer ? (
        <p className="mt-0.5 text-[10.5px] text-muted">
          From map layer: {source.layer.replaceAll("_", " ")}
        </p>
      ) : (
        <p className="mt-0.5 text-[10.5px] text-muted">Dropped pin</p>
      )}
      <div className="mt-2 space-y-2">
        <Field label="Name" htmlFor="saved-place-name">
          <Input
            id="saved-place-name"
            value={name}
            maxLength={80}
            onChange={(event) => setName(event.target.value)}
            autoFocus
          />
        </Field>
        <Field
          label="Note (optional)"
          htmlFor="saved-place-note"
          hint="Private to your account. Never shown on the public map."
        >
          <Textarea
            id="saved-place-note"
            value={note}
            maxLength={500}
            onChange={(event) => setNote(event.target.value)}
            className="min-h-[64px]"
          />
        </Field>
      </div>
      {localError ? (
        <Notice tone="error" className="mt-2">
          {localError}
        </Notice>
      ) : null}
      <div className="mt-2 flex gap-2">
        <Button type="submit" size="sm" loading={create.isPending}>
          Save place
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

function EditPlaceForm({ place, onDone }: { place: SavedPlace; onDone: () => void }) {
  const queryClient = useQueryClient();
  const [name, setName] = useState(place.name);
  const [note, setNote] = useState(place.note ?? "");
  const [localError, setLocalError] = useState<string | null>(null);
  const update = useMutation({
    mutationFn: () =>
      apiFetch<SavedPlace>(`/api/v1/me/saved-places/${place.id}`, {
        method: "PATCH",
        body: { name: name.trim(), note: note.trim() || null },
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["saved-places"] });
      onDone();
    },
    onError: (error) => setLocalError(errorMessage(error)),
  });
  return (
    <form
      className="mt-2 border-t border-rule pt-2"
      onSubmit={(event) => {
        event.preventDefault();
        setLocalError(null);
        if (!name.trim()) {
          setLocalError("Give the place a name.");
          return;
        }
        update.mutate();
      }}
    >
      <div className="space-y-2">
        <Field label="Name" htmlFor={`saved-place-name-${place.id}`}>
          <Input
            id={`saved-place-name-${place.id}`}
            value={name}
            maxLength={80}
            onChange={(event) => setName(event.target.value)}
            autoFocus
          />
        </Field>
        <Field label="Note" htmlFor={`saved-place-note-${place.id}`}>
          <Textarea
            id={`saved-place-note-${place.id}`}
            value={note}
            maxLength={500}
            onChange={(event) => setNote(event.target.value)}
            className="min-h-[56px]"
          />
        </Field>
      </div>
      {localError ? (
        <Notice tone="error" className="mt-2">
          {localError}
        </Notice>
      ) : null}
      <div className="mt-2 flex gap-2">
        <Button type="submit" size="sm" loading={update.isPending}>
          Save changes
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onDone}>
          Cancel
        </Button>
      </div>
    </form>
  );
}

export function SavedPlacesPanel({
  onShow,
  highlightId,
  pinMode = false,
  onTogglePin,
}: {
  onShow?: (place: SavedPlace) => void;
  highlightId?: string | null;
  pinMode?: boolean;
  onTogglePin?: () => void;
}) {
  const { status } = useAuth();
  const queryClient = useQueryClient();
  const query = useSavedPlaces();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [confirmingId, setConfirmingId] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const remove = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/api/v1/me/saved-places/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["saved-places"] });
      setConfirmingId(null);
      setEditingId(null);
      setDeleteError(null);
    },
    onError: (error) => setDeleteError(errorMessage(error)),
  });

  const places = query.data?.items ?? [];

  return (
    <div className="border border-rule bg-surface p-3">
      <div className="flex items-start justify-between gap-2">
        <p className="flex items-center gap-2 text-[12px] font-semibold text-ink">
          <Bookmark size={14} aria-hidden /> Saved places
          {query.data ? (
            <span className="data-num text-[10px] font-normal text-muted">
              {places.length}/{query.data.limit}
            </span>
          ) : null}
        </p>
        {status === "authenticated" && onTogglePin ? (
          <button
            type="button"
            onClick={onTogglePin}
            aria-pressed={pinMode}
            className={cn(
              "flex items-center gap-1 rounded-[2px] border px-1.5 py-1 text-[10px] font-semibold",
              pinMode
                ? "border-ink bg-ink text-surface"
                : "border-rule bg-surface text-ink-soft hover:border-ink-soft",
            )}
          >
            <MapPin size={10} aria-hidden /> {pinMode ? "Click the map" : "Drop a pin"}
          </button>
        ) : null}
      </div>

      {status !== "authenticated" ? (
        <div className="mt-2">
          <SignInPrompt message="Sign in to save points from the map and reuse them in the route planner." />
        </div>
      ) : query.isLoading ? (
        <div className="mt-2 space-y-2">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-8 w-full" />
        </div>
      ) : query.isError ? (
        <div className="mt-2">
          <ErrorNote error={query.error} />
        </div>
      ) : places.length === 0 ? (
        <p className="mt-2 text-[11px] leading-snug text-muted">
          No saved places yet. Select a point on the map and choose <span className="font-semibold text-ink-soft">Save
          place</span>, or drop a pin.
        </p>
      ) : (
        <ul className="mt-2">
          {places.map((place) => (
            <li
              key={place.id}
              className={cn(
                "border-t border-rule py-2 first:border-t-0",
                highlightId === place.id && "bg-panel/70",
              )}
            >
              <div className="flex items-start justify-between gap-2">
                <button
                  type="button"
                  className="min-w-0 text-left"
                  onClick={() => onShow?.(place)}
                  title="Centre the map on this place"
                >
                  <span className="block truncate text-[12px] font-semibold text-ink">{place.name}</span>
                  <span className="data-num block text-[10.5px] text-muted">
                    {place.lat.toFixed(5)}, {place.lng.toFixed(5)}
                  </span>
                </button>
                <div className="flex flex-none gap-0.5">
                  <button
                    type="button"
                    onClick={() => {
                      setEditingId(editingId === place.id ? null : place.id);
                      setConfirmingId(null);
                    }}
                    aria-label={`Edit ${place.name}`}
                    aria-expanded={editingId === place.id}
                    className="p-1 text-muted hover:text-ink"
                  >
                    <Pencil size={12} aria-hidden />
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setConfirmingId(confirmingId === place.id ? null : place.id);
                      setEditingId(null);
                      setDeleteError(null);
                    }}
                    aria-label={`Delete ${place.name}`}
                    aria-expanded={confirmingId === place.id}
                    className="p-1 text-muted hover:text-danger"
                  >
                    <Trash2 size={12} aria-hidden />
                  </button>
                </div>
              </div>
              {place.note ? (
                <p className="mt-1 text-[11px] leading-snug text-muted">{place.note}</p>
              ) : null}
              {place.evidence_category ? (
                <div className="mt-1">
                  <EvidenceBadge
                    category={place.evidence_category}
                    status={place.evidence_status}
                    compact
                  />
                </div>
              ) : null}
              <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
                <Link
                  href={plannerHref({ lat: place.lat, lng: place.lng, name: place.name }, "start")}
                  className="text-[10.5px] font-semibold text-ink-soft underline decoration-rule-strong underline-offset-2 hover:text-ink"
                >
                  Plan from
                </Link>
                <Link
                  href={plannerHref({ lat: place.lat, lng: place.lng, name: place.name }, "end")}
                  className="text-[10.5px] font-semibold text-ink-soft underline decoration-rule-strong underline-offset-2 hover:text-ink"
                >
                  Plan to
                </Link>
              </div>
              {editingId === place.id ? (
                <EditPlaceForm place={place} onDone={() => setEditingId(null)} />
              ) : null}
              {confirmingId === place.id ? (
                <div className="mt-2 border-t border-rule pt-2">
                  <p className="text-[10.5px] text-muted">Delete “{place.name}” from your saved places?</p>
                  <div className="mt-1.5 flex gap-2">
                    <Button
                      size="sm"
                      variant="danger"
                      loading={remove.isPending}
                      onClick={() => remove.mutate(place.id)}
                    >
                      Delete
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => setConfirmingId(null)}>
                      Cancel
                    </Button>
                  </div>
                </div>
              ) : null}
            </li>
          ))}
        </ul>
      )}

      {deleteError ? (
        <Notice tone="error" className="mt-2">
          {deleteError}
        </Notice>
      ) : null}
      {status === "authenticated" ? (
        <p className="mt-2 border-t border-rule pt-2 text-[10px] leading-snug text-muted">
          Private to your account. Not shown on the public map or to other riders. Violet pins on the map are your
          saved places.
        </p>
      ) : null}
    </div>
  );
}

export function SavedPlaceSelect({
  places,
  label,
  onSelect,
  className,
}: {
  places: SavedPlace[];
  label: string;
  onSelect: (place: SavedPlace) => void;
  className?: string;
}) {
  if (!places.length) return null;
  return (
    <Select
      aria-label={`Use a saved place as ${label}`}
      className={cn("min-h-[34px] px-2 py-1 text-[12px]", className)}
      value=""
      onChange={(event) => {
        const place = places.find((item) => item.id === event.target.value);
        if (place) onSelect(place);
      }}
    >
      <option value="">Saved places…</option>
      {places.map((place) => (
        <option key={place.id} value={place.id}>
          {place.name}
        </option>
      ))}
    </Select>
  );
}
