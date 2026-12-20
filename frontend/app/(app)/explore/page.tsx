"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { BookmarkPlus, Layers, LocateFixed, Search, X } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { EVIDENCE, evidenceMeta } from "@/lib/evidence";
import { useLocation } from "@/lib/location";
import type {
  FeatureCollection,
  GeoFeature,
  LineStringGeometry,
  MapLayerInfo,
  PointGeometry,
  RouteKind,
  SocialRide,
} from "@/lib/types";
import { MapView, type MapArea, type MapLine, type MapPoint } from "@/components/MapView";
import { EvidenceBadge, EvidenceLegend } from "@/components/evidence";
import {
  SavePlaceForm,
  SavedPlacesPanel,
  plannerHref,
  useSavedPlaces,
  type SavedPlaceSource,
} from "@/components/saved-places";
import { Button, Input, Notice } from "@/components/ui";
import { cn } from "@/lib/cn";

const DEFAULT_LAYERS = [
  "cycling_paths",
  "park_connectors",
  "nparks_parks",
  "nparks_tracks",
  "nparks_heritage_trees",
  "planned_paths",
  "curated_routes",
  "heritage_stops",
  "nature_stops",
  "viewpoints",
  "public_reports",
  "lamp_posts",
];

const LAYER_LABELS: Record<string, string> = {
  cycling_paths: "Official cycling paths",
  park_connectors: "Park connectors",
  nparks_parks: "NParks parks & reserves",
  nparks_tracks: "NParks tracks",
  nparks_playgardens: "Nature playgardens",
  nparks_community_gardens: "Community gardens",
  nparks_heritage_roads: "Heritage road buffers",
  nparks_tree_conservation: "Tree conservation areas",
  nparks_coastal_habitat: "Coastal & marine habitat",
  nparks_heritage_trees: "Heritage trees",
  planned_paths: "Under construction",
  planning_paths: "URA planning",
  lamp_posts: "Mapped lamps",
  heritage_stops: "Heritage stops",
  nature_stops: "Nature stops",
  viewpoints: "Viewpoints",
  curated_routes: "Curated routes",
  public_reports: "Public reports",
  nature_observations: "Observations",
  social_rides: "Social ride areas",
  bicycle_parking: "Bicycle parking",
  uav_flying_zones: "Drone flying zones",
};

interface SearchResult {
  name: string;
  address: string;
  lat: number;
  lng: number;
}

interface PlaceDraft {
  kind: "feature" | "pin";
  name: string;
  lat: number;
  lng: number;
  source?: SavedPlaceSource;
}

const NPARKS_COLOURS: Record<string, string> = {
  nparks_parks: "#3F6B4F",
  nparks_tracks: "#5F7F4E",
  nparks_playgardens: "#A3703C",
  nparks_community_gardens: "#7A7A3A",
  nparks_heritage_roads: "#6E7F4F",
  nparks_tree_conservation: "#4F6E5A",
  nparks_coastal_habitat: "#3E7080",
  nparks_heritage_trees: "#7C5A33",
};

function featureColour(layer: string, category: string): string {
  if (layer === "cycling_paths") return "#14543c";
  if (layer === "park_connectors") return "#2F6F6A";
  if (layer === "lamp_posts") return "#7a4d12";
  if (layer === "heritage_stops") return "#8f3024";
  if (layer === "nature_stops" || layer === "nature_observations") return "#14543c";
  if (layer === "viewpoints") return "#1d4e6b";
  if (layer === "social_rides" || layer === "public_reports") return "#7a4d12";
  if (NPARKS_COLOURS[layer]) return NPARKS_COLOURS[layer];
  return evidenceMeta(category).mapColour;
}

function uavZoneColour(status: string): string {
  if (status === "recommended") return "#2f6f4e";
  if (status === "conditional") return "#5c7a3f";
  if (status === "prohibited") return "#9b3d32";
  return "#b7743a";
}

function appHref(layer: string, properties: Record<string, unknown>): string | undefined {
  const routeId = typeof properties.route_id === "string" ? properties.route_id : null;
  if (layer === "heritage_stops" && typeof properties.url === "string") {
    const id = properties.url.split("/").pop();
    return id ? `/heritage/stops/${id}` : undefined;
  }
  if (layer === "nature_stops" && routeId) return `/nature/${routeId}`;
  if (layer === "viewpoints") return "/photo";
  if (layer === "curated_routes" && typeof properties.url === "string") {
    const id = properties.url.split("/").pop();
    const kind = properties.kind as RouteKind | undefined;
    return id ? (kind === "heritage" ? `/heritage/${id}` : kind === "nature" ? `/nature/${id}` : `/routes/${id}`) : undefined;
  }
  if (layer === "social_rides" && typeof properties.url === "string") {
    const id = properties.url.split("/").pop();
    return id ? `/social/${id}` : undefined;
  }
  if (layer === "uav_flying_zones") return "/uav";
  return undefined;
}

export default function ExplorePage() {
  const { location, requestCoarse } = useLocation();
  const [layers, setLayers] = useState<string[]>(DEFAULT_LAYERS);
  const [bbox, setBbox] = useState<[number, number, number, number]>([103.70, 1.24, 104.02, 1.48]);
  const [fit, setFit] = useState(true);
  const [selected, setSelected] = useState<GeoFeature | null>(null);
  const [search, setSearch] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResult, setSearchResult] = useState<SearchResult | null>(null);
  const savedQuery = useSavedPlaces();
  const [focus, setFocus] = useState<[number, number] | null>(null);
  const [selectedSavedId, setSelectedSavedId] = useState<string | null>(null);
  const [pinMode, setPinMode] = useState(false);
  const [draft, setDraft] = useState<PlaceDraft | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const layerQuery = useQuery({
    queryKey: ["map-layers"],
    queryFn: () => apiFetch<{ layers: MapLayerInfo[] }>("/api/v1/map/layers", { auth: false }),
  });
  const featuresQuery = useQuery({
    queryKey: ["map-features", bbox.map((value) => value.toFixed(4)).join(","), layers.join(",")],
    queryFn: () =>
      apiFetch<FeatureCollection>(
        `/api/v1/map/features?bbox=${bbox.map((value) => value.toFixed(5)).join(",")}&layers=${layers.join(",")}&limit_per_layer=500`,
        { auth: false },
      ),
    enabled: layers.length > 0,
    placeholderData: (previous) => previous,
  });
  const searchQuery = useQuery({
    queryKey: ["geocode", searchTerm],
    queryFn: () =>
      apiFetch<{ available: boolean; results: SearchResult[]; reason?: string }>(
        `/api/v1/geocode/search?q=${encodeURIComponent(searchTerm)}&limit=6`,
        { auth: false },
      ),
    enabled: searchTerm.trim().length >= 2,
    staleTime: 10 * 60_000,
  });

  const features = featuresQuery.data?.features ?? [];
  const lines = useMemo<MapLine[]>(() => {
    const result: MapLine[] = [];
    for (const feature of features) {
      if (feature.geometry?.type !== "LineString") continue;
      const props = feature.properties;
      const layer = String(props.layer ?? "");
      const category = String(props.source_category ?? "");
      if (layer === "lamp_posts" || layer === "heritage_stops" || layer === "nature_stops" || layer === "viewpoints") continue;
      result.push({
        id: feature.id ?? `${layer}-${result.length}`,
        coords: (feature.geometry as LineStringGeometry).coordinates,
        colour: featureColour(layer, category),
        weight:
          layer === "cycling_paths" || layer === "park_connectors"
            ? 2.5
            : layer === "curated_routes"
              ? 4
              : layer === "nparks_tracks"
                ? 1.8
                : 2,
        dashArray: category === "planning_information" || category === "product_estimate" ? "6 5" : undefined,
        title: String(props.title ?? LAYER_LABELS[layer] ?? "Map feature"),
        popup:
          category === "planning_information"
            ? "Planned or under construction. Not a currently rideable route."
            : typeof props.evidence_summary === "string"
              ? props.evidence_summary
              : undefined,
      });
    }
    return result;
  }, [features]);

  const areas = useMemo<MapArea[]>(() => {
    const result: MapArea[] = [];
    for (const feature of features) {
      const geometry = feature.geometry;
      if (!geometry) continue;
      const props = feature.properties;
      const layer = String(props.layer ?? "");
      const title = String(props.title ?? "Planned infrastructure");
      const isUav = layer === "uav_flying_zones";
      const isNparks = layer.startsWith("nparks_");
      const colour = isUav
        ? uavZoneColour(String(props.restriction_status ?? ""))
        : isNparks
          ? featureColour(layer, String(props.source_category ?? ""))
          : "#55605a";
      const dashArray = isUav || isNparks ? undefined : "5 4";
      const fillOpacity = isUav
        ? props.restriction_status === "prohibited"
          ? 0.08
          : props.restriction_status === "recommended"
            ? 0.24
            : 0.1
        : isNparks
          ? layer === "nparks_coastal_habitat"
            ? 0.16
            : 0.12
          : undefined;
      if (geometry.type === "Polygon") {
        result.push({
          id: feature.id ?? `poly-${result.length}`,
          rings: (geometry as { type: "Polygon"; coordinates: [number, number][][] }).coordinates,
          colour,
          title,
          dashArray,
          fillOpacity,
        });
      } else if (geometry.type === "MultiPolygon") {
        (geometry as { type: "MultiPolygon"; coordinates: [number, number][][][] }).coordinates.forEach((rings, index) => {
          result.push({
            id: `${feature.id}::${index}`,
            rings,
            colour,
            title,
            dashArray,
            fillOpacity,
          });
        });
      }
    }
    return result;
  }, [features]);

  const points = useMemo<MapPoint[]>(() => {
    const result: MapPoint[] = [];
    for (const feature of features) {
      if (feature.geometry?.type !== "Point") continue;
      const point = feature.geometry as PointGeometry;
      const props = feature.properties;
      const layer = String(props.layer ?? "");
      const title = String(props.title ?? LAYER_LABELS[layer] ?? "Map feature");
      let description = typeof props.description === "string" ? props.description : undefined;
      if (!description && layer === "heritage_stops") description = "Curated heritage stop with a source list.";
      if (!description && layer === "nature_stops") description = "Designated stop-and-observe place.";
      if (!description && layer === "viewpoints") description = "Photography viewpoint; check permissions.";
      if (!description && layer === "public_reports") description = "Public report with an approximate location.";
      if (!description && layer === "social_rides") description = "Approximate meeting area only.";
      if (!description && layer === "lamp_posts") description = "Mapped lamp asset; not proof that the path is lit.";
      if (!description && layer === "nparks_heritage_trees") {
        description = "Mapped Heritage Tree. Not a public access point.";
      }
      if (!description && layer === "nparks_playgardens") {
        description = "Nature playgarden location; check current arrangements.";
      }
      if (!description && layer === "nparks_community_gardens") {
        description = "Community garden access location; may not be publicly accessible.";
      }
      result.push({
        id: feature.id ?? `${layer}-${result.length}`,
        lat: point.coordinates[1],
        lng: point.coordinates[0],
        title,
        colour: featureColour(layer, String(props.source_category ?? "")),
        layer,
        description,
        href: appHref(layer, props),
      });
    }
    return result;
  }, [features]);

  const savedPoints = useMemo<MapPoint[]>(
    () =>
      (savedQuery.data?.items ?? []).map((place) => ({
        id: `saved-${place.id}`,
        lat: place.lat,
        lng: place.lng,
        title: place.name,
        colour: "#4f3a78",
        layer: "saved_places",
        description: place.note ?? "Saved place · private to your account",
      })),
    [savedQuery.data],
  );

  const draftPin = useMemo<MapPoint | null>(() => {
    if (!draft || draft.kind !== "pin") return null;
    return {
      id: "draft-pin",
      lat: draft.lat,
      lng: draft.lng,
      title: "New saved place",
      colour: "#4f3a78",
      layer: "saved_places",
      description: "Unsaved pin",
    };
  }, [draft]);

  const mapPoints = useMemo(
    () => (draftPin ? [...points, ...savedPoints, draftPin] : [...points, ...savedPoints]),
    [points, savedPoints, draftPin],
  );

  const toggleLayer = (slug: string) => {
    setFit(false);
    setLayers((current) => (current.includes(slug) ? current.filter((item) => item !== slug) : [...current, slug]));
  };

  const onBounds = (next: [number, number, number, number]) => {
    setFit(false);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setBbox(next), 320);
  };
  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);

  const layerInfo = layerQuery.data?.layers ?? [];
  const selectedLayer = selected ? String(selected.properties.layer ?? "") : null;
  const selectedPoint =
    selected && selected.geometry?.type === "Point"
      ? (selected.geometry as PointGeometry).coordinates
      : null;
  const selectedTitle = selected ? String(selected.properties.title ?? "Map point") : "Map point";

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-3 pb-4">
        <div>
          <h1 className="page-title">Map explorer</h1>
          <p className="mt-2 max-w-[68ch] text-[14px] leading-relaxed text-ink-soft">
            Toggle layers and read each feature&apos;s evidence category. The map loads by viewport; points cluster when
            dense. Mapped geometry is not a field inspection.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={async () => {
              const next = await requestCoarse();
              if (next) {
                setFit(false);
                setSelected(null);
              }
            }}
          >
            <LocateFixed size={14} aria-hidden /> Use my area
          </Button>
          <span className="text-[11px] text-muted">
            {location ? `Showing around ${location.label.toLowerCase()}` : "Location off · drag the map"}
          </span>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[300px_minmax(0,1fr)]">
        <aside className="min-w-0">
          <div className="border border-rule bg-surface p-3">
            <p className="flex items-center gap-2 text-[12px] font-semibold text-ink">
              <Layers size={14} aria-hidden /> Layers
            </p>
            <div className="mt-2 space-y-1">
              {Object.entries(LAYER_LABELS).map(([slug, label]) => {
                const info = layerInfo.find((layer) => layer.slug === slug);
                const available = info ? info.available : true;
                return (
                  <label
                    key={slug}
                    className={cn(
                      "flex cursor-pointer items-start gap-2 py-1 text-[12px]",
                      !available && "opacity-55",
                    )}
                    title={info?.limitations?.join(" ")}
                  >
                    <input
                      type="checkbox"
                      className="mt-0.5 h-[16px] w-[16px] flex-none rounded-[1px]"
                      style={{ accentColor: "var(--ink)" }}
                      checked={layers.includes(slug)}
                      onChange={() => toggleLayer(slug)}
                      disabled={!available}
                    />
                    <span className="min-w-0">
                      <span className="flex items-center justify-between gap-2">
                        <span className="font-medium text-ink">{label}</span>
                        {info?.record_count != null ? (
                          <span className="data-num text-[10px] text-muted">{info.record_count}</span>
                        ) : null}
                      </span>
                      {info && !info.available ? <span className="block text-[10px] text-muted">Not imported</span> : null}
                    </span>
                  </label>
                );
              })}
            </div>
            <p className="mt-3 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
              Feature counts are dataset rows, not completeness or coverage measures. Planned layers are never used
              for routing.
            </p>
          </div>

          <div className="mt-3 border border-rule bg-surface p-3">
            <p className="text-[12px] font-semibold text-ink">Legend</p>
            <div className="mt-2">
              <EvidenceLegend compact />
            </div>
            <p className="mt-3 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
              Dashed lines are estimates or planning information. Solid lines are official, curated or verified
              features according to the feature detail.
            </p>
          </div>

          <div className="mt-3">
            <SavedPlacesPanel
              onShow={(place) => {
                setFit(false);
                setFocus([place.lat, place.lng]);
                setSelected(null);
                setSelectedSavedId(place.id);
              }}
              highlightId={selectedSavedId}
              pinMode={pinMode}
              onTogglePin={() => {
                setPinMode((current) => !current);
                setDraft(null);
                setSelected(null);
              }}
            />
          </div>

          {draft ? (
            <div className="mt-3">
              <SavePlaceForm
                key={`${draft.kind}-${draft.lat}-${draft.lng}-${draft.name}`}
                lat={draft.lat}
                lng={draft.lng}
                defaultName={draft.name}
                source={draft.source}
                onSaved={() => {
                  setDraft(null);
                  setPinMode(false);
                  setSelectedSavedId(null);
                }}
                onCancel={() => {
                  setDraft(null);
                  setPinMode(false);
                }}
              />
            </div>
          ) : null}

          {pinMode ? (
            <Notice tone="info" className="mt-3">
              Click anywhere on the map to place a pin, then name it. Saved places stay private to your account.
            </Notice>
          ) : null}

          <form
            className="mt-3 border border-rule bg-surface p-3"
            onSubmit={(event) => {
              event.preventDefault();
              setSearchTerm(search.trim());
            }}
          >
            <label className="text-[12px] font-semibold text-ink" htmlFor="place-search">
              Search a place
            </label>
            <div className="mt-2 flex gap-1.5">
              <Input
                id="place-search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="e.g. Tiong Bahru Market"
                className="min-h-[36px] px-2 py-1 text-[12px]"
              />
              <Button size="sm" variant="secondary" type="submit" aria-label="Search">
                <Search size={14} aria-hidden />
              </Button>
            </div>
            {searchTerm ? (
              <div className="mt-2 border-t border-rule pt-2">
                {searchQuery.isLoading ? <p className="text-[11px] text-muted">Searching OneMap…</p> : null}
                {searchQuery.data?.available === false ? (
                  <p className="text-[11px] leading-snug text-muted">{searchQuery.data.reason}</p>
                ) : null}
                {searchQuery.data?.results?.map((result) => (
                  <button
                    key={`${result.lat}-${result.lng}-${result.name}`}
                    type="button"
                    className="block w-full border-t border-rule py-1.5 text-left first:border-t-0"
                    onClick={() => {
                      setSearchResult(result);
                      setFit(true);
                      setSelected(null);
                    }}
                  >
                    <span className="block text-[11.5px] font-semibold text-ink">{result.name}</span>
                    <span className="block text-[10.5px] text-muted">{result.address}</span>
                  </button>
                ))}
              </div>
            ) : null}
            <p className="mt-2 text-[10px] leading-snug text-muted">Search by OneMap © Singapore Land Authority.</p>
          </form>
        </aside>

        <div className="min-w-0">
          <div className="relative">
            <MapView
              lines={lines}
              areas={areas}
              points={mapPoints}
              className="h-[66vh] min-h-[520px] w-full"
              center={focus ?? [1.3, 103.85]}
              zoom={focus ? 16 : 13}
              fit={fit}
              cluster
              onBoundsChange={onBounds}
              onMapClick={(lat, lng) => {
                if (!pinMode) return;
                setDraft({ kind: "pin", name: "Map pin", lat, lng });
                setPinMode(false);
              }}
              onAreaClick={(area) => {
                const featureId = area.id.split("::")[0];
                const feature = features.find((item) => item.id === featureId);
                setSelected(feature ?? null);
                setSelectedSavedId(null);
                setDraft(null);
              }}
              onPointClick={(point) => {
                if (point.id.startsWith("saved-")) {
                  const placeId = point.id.slice("saved-".length);
                  setSelectedSavedId(placeId);
                  setSelected(null);
                  setDraft(null);
                  const place = savedQuery.data?.items.find((item) => item.id === placeId);
                  if (place) {
                    setFit(false);
                    setFocus([place.lat, place.lng]);
                  }
                  return;
                }
                if (point.id === "draft-pin") return;
                const feature = features.find((item) => item.id === point.id);
                setSelected(feature ?? null);
                setSelectedSavedId(null);
                setDraft(null);
              }}
              ariaLabel="Map explorer with official cycling paths, planned infrastructure, curated stops, reports, mapped lamps and your saved places"
              showScale
            />
            {featuresQuery.isLoading && !featuresQuery.data ? (
              <div className="pointer-events-none absolute inset-x-0 bottom-0 top-0 z-[450] animate-pulse bg-panel/30" aria-hidden />
            ) : null}
            <div className="pointer-events-none absolute right-3 top-3 z-[600] max-w-[260px] bg-surface/95 p-2 text-[10.5px] leading-snug text-ink-soft shadow-sm">
              <span className="font-semibold text-ink">Viewport-loaded</span> ·{" "}
              {featuresQuery.isLoading && !featuresQuery.data ? "loading features…" : `${features.length} features shown`}
              {featuresQuery.isFetching && featuresQuery.data ? " · refreshing…" : ""}
              <br />
              Approximate areas only for people and sensitive observations.
            </div>
            {searchResult ? (
              <div className="absolute bottom-3 left-3 right-3 z-[600] flex items-start justify-between gap-2 border border-rule bg-surface p-2.5 shadow-[var(--shadow-soft)] sm:right-auto sm:max-w-[360px]">
                <div>
                  <p className="text-[12px] font-semibold text-ink">{searchResult.name}</p>
                  <p className="text-[11px] text-muted">{searchResult.address}</p>
                </div>
                <button type="button" onClick={() => setSearchResult(null)} aria-label="Clear search area" className="p-1">
                  <X size={14} aria-hidden />
                </button>
              </div>
            ) : null}
          </div>
          {featuresQuery.isError ? (
            <Notice tone="error" className="mt-2">
              Map features could not be loaded. The basemap is still visible; retry or change layers.
            </Notice>
          ) : null}
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10.5px] text-muted">
            <p>
              Bounding box {bbox.map((value) => value.toFixed(3)).join(", ")} · Features keep their source category and
              review state.
            </p>
            <p>© OpenStreetMap contributors · layer attribution in feature detail</p>
          </div>

          {selected ? (
            <div className="mt-3 border border-rule bg-surface p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-[0.08em] text-muted">
                    {LAYER_LABELS[selectedLayer ?? ""] ?? "Map feature"}
                  </p>
                  <h2 className="mt-1 text-[18px] font-semibold leading-tight text-ink">
                    {String(selected.properties.title ?? "Selected feature")}
                  </h2>
                </div>
                <button
                  type="button"
                  onClick={() => setSelected(null)}
                  className="grid h-8 w-8 place-items-center rounded-[2px] hover:bg-panel"
                  aria-label="Close feature detail"
                >
                  <X size={16} aria-hidden />
                </button>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-2">
                <EvidenceBadge
                  category={String(selected.properties.source_category ?? "product_estimate")}
                  status={String(selected.properties.evidence_status ?? "unverified")}
                />
                {selected.properties.dataset_version ? (
                  <span className="chip">Dataset {String(selected.properties.dataset_version)}</span>
                ) : null}
                {selected.properties.status_text ? (
                  <span className="chip">{String(selected.properties.status_text)}</span>
                ) : null}
              </div>
              {selected.properties.description ? (
                <p className="mt-2 max-w-[70ch] text-[13px] leading-relaxed text-ink-soft">
                  {String(selected.properties.description)}
                </p>
              ) : null}
              {selected.properties.allow_cycling != null ? (
                <div className="mt-2 flex flex-wrap gap-2">
                  {(
                    [
                      ["Walking", selected.properties.allow_walking],
                      ["Cycling", selected.properties.allow_cycling],
                      ["Wheeling", selected.properties.allow_wheeling],
                      ["PMD", selected.properties.allow_pmd],
                    ] as Array<[string, unknown]>
                  ).map(([label, value]) => (
                    <span key={label} className={cn("chip", value === true ? "chip-park" : undefined)}>
                      {label}: {value === true ? "allowed in source" : value === false ? "not allowed in source" : "unknown"}
                    </span>
                  ))}
                </div>
              ) : null}
              {selected.properties.public_note ? (
                <Notice tone="warning" className="mt-2">
                  {String(selected.properties.public_note)}
                </Notice>
              ) : null}
              {selected.properties.note ? (
                <p className="mt-2 text-[11.5px] leading-relaxed text-muted">{String(selected.properties.note)}</p>
              ) : null}
              <div className="mt-3 flex flex-wrap gap-2">
                {selectedPoint ? (
                  <>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => {
                        setDraft({
                          kind: "feature",
                          name: selectedTitle,
                          lat: selectedPoint[1],
                          lng: selectedPoint[0],
                          source: {
                            layer: selectedLayer,
                            feature_id: selected.id ?? null,
                            url:
                              appHref(selectedLayer ?? "", selected.properties) ??
                              (typeof selected.properties.href === "string"
                                ? selected.properties.href
                                : null),
                            evidence_category:
                              typeof selected.properties.source_category === "string"
                                ? selected.properties.source_category
                                : null,
                            evidence_status:
                              typeof selected.properties.evidence_status === "string"
                                ? selected.properties.evidence_status
                                : null,
                          },
                        });
                        setPinMode(false);
                      }}
                    >
                      <BookmarkPlus size={14} aria-hidden /> Save place
                    </Button>
                    <Link
                      href={plannerHref(
                        { lat: selectedPoint[1], lng: selectedPoint[0], name: selectedTitle },
                        "start",
                      )}
                      className="btn btn-ghost min-h-[36px] px-3 py-1.5 text-[12px]"
                    >
                      Plan from here
                    </Link>
                    <Link
                      href={plannerHref(
                        { lat: selectedPoint[1], lng: selectedPoint[0], name: selectedTitle },
                        "end",
                      )}
                      className="btn btn-ghost min-h-[36px] px-3 py-1.5 text-[12px]"
                    >
                      Plan to here
                    </Link>
                  </>
                ) : null}
                {(() => {
                  const href = appHref(selectedLayer ?? "", selected.properties);
                  return href ? (
                    <Link href={href} className="btn btn-secondary min-h-[36px] px-3 py-1.5 text-[12px]">
                      Open detail
                    </Link>
                  ) : null;
                })()}
                {typeof selected.properties.hyperlink === "string" ? (
                  <a
                    href={String(selected.properties.hyperlink)}
                    target="_blank"
                    rel="noreferrer"
                    className="link-underline self-center text-[12px]"
                  >
                    NParks record
                  </a>
                ) : null}
                {typeof selected.properties.more_info === "string" &&
                /^https?:\/\//.test(String(selected.properties.more_info)) ? (
                  <a
                    href={String(selected.properties.more_info)}
                    target="_blank"
                    rel="noreferrer"
                    className="link-underline self-center text-[12px]"
                  >
                    NParks information
                  </a>
                ) : null}
                {selected.properties.href ? (
                  <a
                    href={String(selected.properties.href)}
                    target="_blank"
                    rel="noreferrer"
                    className="link-underline self-center text-[12px]"
                  >
                    API record
                  </a>
                ) : null}
              </div>
            </div>
          ) : (
            <p className="mt-3 text-[11.5px] text-muted">
              Select a point to read its evidence and limitations. Route lines open a map popup; open the route detail
              for sources.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
