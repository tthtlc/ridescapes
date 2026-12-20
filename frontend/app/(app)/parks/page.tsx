"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowUpRight, ExternalLink, Layers, Leaf, MapPin, Trees } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type {
  FeatureCollection,
  LineStringGeometry,
  NparksDataset,
  NparksDatasetCatalogue,
  PointGeometry,
} from "@/lib/types";
import { MapView, type MapArea, type MapLine, type MapPoint } from "@/components/MapView";
import { Notice, Skeleton } from "@/components/ui";

const PREVIEW_BBOX = "103.62,1.15,104.05,1.48";
const PARKS_COLOUR = "#3F6B4F";
const TRACKS_COLOUR = "#5F7F4E";
const TREES_COLOUR = "#7C5A33";

const GEOMETRY_LABELS: Record<string, string> = {
  point: "Point locations",
  line: "Line features",
  polygon: "Polygon boundaries",
};

function datasetFeatureCount(dataset: NparksDataset): string {
  if (!dataset.imported) return "Not imported";
  const count = dataset.feature_count ?? 0;
  return `${count.toLocaleString("en-SG")} mapped rows`;
}

function areasFrom(features: FeatureCollection["features"]): MapArea[] {
  const areas: MapArea[] = [];
  for (const feature of features) {
    if (feature.properties.layer !== "nparks_parks" || !feature.geometry) continue;
    const geometry = feature.geometry;
    const title = String(feature.properties.title ?? "NParks park");
    if (geometry.type === "Polygon") {
      areas.push({
        id: feature.id ?? `park-${areas.length}`,
        rings: (geometry as { coordinates: [number, number][][] }).coordinates,
        colour: PARKS_COLOUR,
        fillOpacity: 0.14,
        title,
      });
    } else if (geometry.type === "MultiPolygon") {
      (geometry as { coordinates: [number, number][][][] }).coordinates.forEach((rings, index) => {
        areas.push({
          id: `${feature.id ?? `park-${areas.length}`}::${index}`,
          rings,
          colour: PARKS_COLOUR,
          fillOpacity: 0.14,
          title,
        });
      });
    }
  }
  return areas;
}

function linesFrom(features: FeatureCollection["features"]): MapLine[] {
  return features
    .filter((feature) => feature.properties.layer === "nparks_tracks")
    .filter((feature) => feature.geometry?.type === "LineString")
    .map((feature, index) => ({
      id: feature.id ?? `track-${index}`,
      coords: (feature.geometry as LineStringGeometry).coordinates,
      colour: TRACKS_COLOUR,
      weight: 1.6,
      title: String(feature.properties.title ?? "NParks track"),
    }));
}

function pointsFrom(features: FeatureCollection["features"]): MapPoint[] {
  return features
    .filter((feature) => feature.properties.layer === "nparks_heritage_trees")
    .filter((feature) => feature.geometry?.type === "Point")
    .map((feature, index) => {
      const point = feature.geometry as PointGeometry;
      return {
        id: feature.id ?? `tree-${index}`,
        lat: point.coordinates[1],
        lng: point.coordinates[0],
        title: String(feature.properties.title ?? "Heritage tree"),
        colour: TREES_COLOUR,
        layer: "nparks_heritage_trees",
        description: "Mapped Heritage Tree. Not a public access point.",
      };
    });
}

function DatasetCard({ dataset }: { dataset: NparksDataset }) {
  return (
    <article className="border border-rule bg-surface p-4">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted">
            {GEOMETRY_LABELS[dataset.geometry_kind] ?? dataset.geometry_kind}
          </p>
          <h2 className="mt-1 text-[15px] font-semibold leading-tight text-ink">{dataset.name}</h2>
        </div>
        <span className="chip flex-none">{dataset.imported ? "Official" : "Not imported"}</span>
      </div>
      <p className="mt-2 text-[12px] leading-relaxed text-ink-soft">{dataset.description}</p>
      <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted">
        <span className="data-num">{datasetFeatureCount(dataset)}</span>
        {dataset.active_version ? (
          <span title={dataset.active_version.checksum}>Version {dataset.active_version.version_label}</span>
        ) : null}
      </div>
      <p className="mt-2 border-t border-rule pt-2 text-[11px] leading-snug text-muted">
        <span className="font-semibold text-ink-soft">Limit:</span> {dataset.limitations}
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <a
          href={dataset.source_url}
          target="_blank"
          rel="noreferrer"
          className="link-underline inline-flex items-center gap-1 text-[11.5px]"
        >
          data.gov.sg record <ExternalLink size={12} aria-hidden />
        </a>
        <code className="rounded-[2px] bg-panel px-1.5 py-0.5 text-[10.5px] text-muted">
          {dataset.kind}
        </code>
      </div>
    </article>
  );
}

export default function ParksPage() {
  const catalogueQuery = useQuery({
    queryKey: ["nparks-datasets"],
    queryFn: () => apiFetch<NparksDatasetCatalogue>("/api/v1/nparks/datasets", { auth: false }),
  });
  const previewQuery = useQuery({
    queryKey: ["nparks-preview"],
    queryFn: () =>
      apiFetch<FeatureCollection>(
        `/api/v1/map/features?bbox=${PREVIEW_BBOX}&layers=nparks_parks,nparks_tracks,nparks_heritage_trees&limit_per_layer=500`,
        { auth: false },
      ),
    staleTime: 5 * 60_000,
  });

  const features = previewQuery.data?.features ?? [];
  const areas = useMemo(() => areasFrom(features), [features]);
  const lines = useMemo(() => linesFrom(features), [features]);
  const points = useMemo(() => pointsFrom(features), [features]);
  const catalogue = catalogueQuery.data;

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-3 pb-4">
        <div>
          <h1 className="page-title">NParks parks, tracks &amp; trees</h1>
          <p className="mt-2 max-w-[70ch] text-[14px] leading-relaxed text-ink-soft">
            Eight official NParks reference datasets are imported as their own versioned layers:
            parks and nature reserves, park tracks with source access flags, playgardens, community
            gardens, heritage road green buffers, tree conservation areas, coastal/marine habitat and
            heritage trees.
          </p>
        </div>
        <Link href="/explore" className="btn btn-secondary min-h-[36px] px-3 py-1.5 text-[12px]">
          <Layers size={14} aria-hidden /> Open in map explorer
        </Link>
      </div>

      <Notice tone="info">
        Reference data only. A mapped boundary, track or tree is not an opening-hours, access,
        safety or cycling-permission statement. Signage and ground conditions govern; the route
        planner never routes over these layers.
      </Notice>

      <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
        <div className="min-w-0">
          <MapView
            lines={lines}
            areas={areas}
            points={points}
            className="h-[52vh] min-h-[420px] w-full"
            center={[1.32, 103.85]}
            zoom={11}
            fit
            ariaLabel="Map preview of NParks parks, tracks and heritage trees"
            showScale
          />
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10.5px] text-muted">
            <p>
              Preview: parks (polygons), up to 500 mapped tracks and heritage-tree points in the
              viewport. Full layers are in the map explorer.
            </p>
            <p>Source: National Parks Board via data.gov.sg · Singapore Open Data Licence</p>
          </div>
        </div>

        <aside className="min-w-0 border border-rule bg-surface p-4">
          <p className="flex items-center gap-2 text-[12px] font-semibold text-ink">
            <Trees size={14} aria-hidden /> Dataset versions
          </p>
          {catalogueQuery.isLoading ? (
            <div className="mt-2 space-y-2">
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-3/4" />
              <Skeleton className="h-4 w-2/3" />
            </div>
          ) : catalogue ? (
            <div className="mt-2 divide-y divide-rule">
              {catalogue.datasets.map((dataset) => (
                <div key={dataset.kind} className="py-2 first:pt-0 last:pb-0">
                  <div className="flex items-baseline justify-between gap-2">
                    <p className="text-[11.5px] font-medium leading-snug text-ink">{dataset.name}</p>
                    <span className="data-num flex-none text-[10.5px] text-muted">
                      {dataset.imported ? (dataset.feature_count ?? 0).toLocaleString("en-SG") : "—"}
                    </span>
                  </div>
                  {dataset.active_version ? (
                    <p className="mt-0.5 truncate text-[10px] text-muted" title={dataset.active_version.version_label}>
                      {dataset.active_version.version_label} · retrieved{" "}
                      {new Date(dataset.active_version.retrieved_at).toLocaleDateString("en-SG", {
                        timeZone: "Asia/Singapore",
                        day: "numeric",
                        month: "short",
                        year: "numeric",
                      })}
                    </p>
                  ) : (
                    <p className="mt-0.5 text-[10px] text-muted">Not imported in this environment.</p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-2 text-[12px] text-muted">Dataset catalogue unavailable.</p>
          )}
          <p className="mt-3 border-t border-rule pt-2 text-[10.5px] leading-snug text-muted">
            Counts are active-version rows, not coverage. Multi-part tracks are stored as separate
            LineString rows.
          </p>
        </aside>
      </div>

      {catalogueQuery.isError ? (
        <Notice tone="error" className="mt-4">
          The NParks catalogue could not be loaded. The map and other layers are unaffected.
        </Notice>
      ) : null}

      <section className="mt-6" aria-labelledby="nparks-datasets">
        <h2 id="nparks-datasets" className="section-title">
          <Leaf size={16} aria-hidden /> Imported reference layers
        </h2>
        <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {(catalogue?.datasets ?? []).map((dataset) => (
            <DatasetCard key={dataset.kind} dataset={dataset} />
          ))}
          {!catalogue && catalogueQuery.isLoading
            ? Array.from({ length: 6 }).map((_, index) => (
                <Skeleton key={index} className="h-48 w-full" />
              ))
            : null}
        </div>
      </section>

      {catalogue?.handled_elsewhere?.length ? (
        <section className="mt-6" aria-labelledby="nparks-elsewhere">
          <h2 id="nparks-elsewhere" className="section-title">
            <MapPin size={16} aria-hidden /> Two NParks datasets live in existing layers
          </h2>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            {catalogue.handled_elsewhere.map((item) => (
              <article key={item.kind} className="border border-rule bg-surface p-4">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-[14px] font-semibold leading-tight text-ink">{item.name}</h3>
                  <span className="chip flex-none">
                    {item.imported ? `${(item.feature_count ?? 0).toLocaleString("en-SG")} rows` : "Not imported"}
                  </span>
                </div>
                <p className="mt-2 text-[12px] leading-relaxed text-ink-soft">{item.note}</p>
                <div className="mt-3 flex flex-wrap items-center gap-3 text-[11.5px]">
                  <Link href={item.kind === "park_connector_loop" ? "/explore" : "/uav"} className="link-underline">
                    Open {item.map_layer === "park_connectors" ? "map explorer" : "drone layer"}
                  </Link>
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="link-underline inline-flex items-center gap-1"
                  >
                    data.gov.sg <ExternalLink size={12} aria-hidden />
                  </a>
                </div>
              </article>
            ))}
          </div>
        </section>
      ) : null}

      {catalogue ? (
        <p className="mt-6 text-[11px] leading-relaxed text-muted">
          {catalogue.disclaimer} Import commands are documented in{" "}
          <code className="rounded-[2px] bg-panel px-1 py-0.5">docs/DATA_SOURCES.md</code>.{" "}
          <a
            href="/api/v1/nparks/datasets"
            target="_blank"
            rel="noreferrer"
            className="link-underline inline-flex items-center gap-1"
          >
            API catalogue <ArrowUpRight size={12} aria-hidden />
          </a>
        </p>
      ) : null}
    </div>
  );
}
