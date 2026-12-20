"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import {
  ArrowUpRight,
  Bike,
  ExternalLink,
  Info,
  MapPin,
  Plane,
  ShieldAlert,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { formatDistance, formatDurationRange } from "@/lib/format";
import type {
  FeatureCollection,
  GeoFeature,
  LineStringGeometry,
  UavAccessRoute,
  UavRestrictionStatus,
  UavZone,
  UavZonesResponse,
} from "@/lib/types";
import { MapView, type MapArea, type MapLine, type MapPoint } from "@/components/MapView";
import { Notice, Skeleton } from "@/components/ui";
import { plannerHref } from "@/components/saved-places";
import { cn } from "@/lib/cn";

const SINGAPORE_BBOX = "103.55,1.10,104.20,1.55";
const CHECK_URL = "https://www.onemap.gov.sg/droneQuery";
const CAAS_URL = "https://www.caas.gov.sg/unmanned-aircraft/no-fly-zones-and-ua-flying-areas/";

const STATUS_COLOURS: Record<UavRestrictionStatus, string> = {
  recommended: "#2f6f4e",
  conditional: "#5c7a3f",
  permit_required: "#b7743a",
  prohibited: "#9b3d32",
};

const STATUS_LABELS: Record<UavRestrictionStatus, string> = {
  recommended: "Designated flying area",
  conditional: "Conditional / operator rules",
  permit_required: "Permit required",
  prohibited: "Flying prohibited",
};

const KIND_LABELS: Record<string, string> = {
  open_uafa: "Open-use flying areas",
  community_uafa: "Community-led flying areas",
  aerodrome_proximity: "Within 5 km of an aerodrome",
  restricted_area: "Restricted areas",
  danger_area: "Danger areas",
  temporary_restricted_area: "Temporary restricted areas",
  prohibited_area: "Prohibited areas",
  nparks_prohibited: "NParks prohibited areas",
  protected_area: "Protected areas (Air Navigation Act)",
};

const KIND_ORDER = [
  "open_uafa",
  "community_uafa",
  "aerodrome_proximity",
  "restricted_area",
  "danger_area",
  "temporary_restricted_area",
  "prohibited_area",
  "nparks_prohibited",
  "protected_area",
];

type Filter = "recommended" | "permit_required" | "prohibited" | "all";

function isFlyingArea(zone: UavZone): boolean {
  return zone.restriction_status === "recommended" || zone.restriction_status === "conditional";
}

function areasFromFeatures(features: GeoFeature[]): MapArea[] {
  const areas: MapArea[] = [];
  for (const feature of features) {
    const geometry = feature.geometry;
    if (!geometry) continue;
    const properties = feature.properties;
    const status = String(properties.restriction_status ?? "permit_required") as UavRestrictionStatus;
    const colour = STATUS_COLOURS[status] ?? "#b7743a";
    const title = String(properties.title ?? "UAV zone");
    const dashArray = status === "prohibited" ? undefined : "5 4";
    if (geometry.type === "Polygon") {
      areas.push({
        id: feature.id ?? `uav-${areas.length}`,
        rings: (geometry as { coordinates: [number, number][][] }).coordinates,
        colour,
        fillOpacity: status === "prohibited" ? 0.07 : status === "recommended" ? 0.26 : 0.1,
        dashArray,
        title,
      });
    } else if (geometry.type === "MultiPolygon") {
      (geometry as { coordinates: [number, number][][][] }).coordinates.forEach((rings, index) => {
        areas.push({
          id: `${feature.id ?? `uav-${areas.length}`}::${index}`,
          rings,
          colour,
          fillOpacity: status === "prohibited" ? 0.07 : status === "recommended" ? 0.26 : 0.1,
          dashArray,
          title,
        });
      });
    }
  }
  return areas;
}

function ZoneStatusChip({ status }: { status: UavRestrictionStatus }) {
  return (
    <span
      className={cn(
        "chip",
        status === "recommended" && "chip-park",
        status === "permit_required" && "chip-ochre",
        status === "prohibited" && "chip-danger",
      )}
    >
      {STATUS_LABELS[status]}
    </span>
  );
}

function AccessRouteRow({ route, zone }: { route: UavAccessRoute; zone: UavZone }) {
  const destination = zone.label ?? null;
  return (
    <div className="border-t border-rule py-2 first:border-t-0">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <p className="text-[12.5px] font-semibold text-ink">
          From {route.landmark.name}
        </p>
        <p className="data-num text-[11px] text-muted">
          {formatDistance(route.distance_m)} · {formatDurationRange(route.duration_min_low, route.duration_min_high)} by bicycle
        </p>
      </div>
      <p className="mt-1 text-[10.5px] leading-snug text-muted">
        Pre-generated {route.generator === "brouter_osm" ? "OpenStreetMap road-router" : "mapped-network"} line.
        Not field verified and not permission to fly.
      </p>
      <div className="mt-1.5 flex flex-wrap gap-3">
        {route.route_id ? (
          <Link href={`/routes/${route.route_id}`} className="link-underline text-[11px] font-semibold text-ink-soft">
            Route card
          </Link>
        ) : null}
        {route.gpx_url ? (
          <a href={route.gpx_url} className="link-underline text-[11px] font-semibold text-ink-soft">
            GPX
          </a>
        ) : null}
        {destination ? (
          <>
            <Link
              href={plannerHref(
                { lat: route.landmark.lat, lng: route.landmark.lng, name: route.landmark.name },
                "start",
              )}
              className="link-underline text-[11px] text-muted"
            >
              Plan from landmark
            </Link>
            <Link
              href={plannerHref({ lat: destination.lat, lng: destination.lng, name: zone.name }, "end")}
              className="link-underline text-[11px] text-muted"
            >
              Plan to zone
            </Link>
          </>
        ) : null}
      </div>
    </div>
  );
}

function ZoneCard({
  zone,
  selected,
  onSelect,
}: {
  zone: UavZone;
  selected: boolean;
  onSelect: () => void;
}) {
  const isFlyingArea = zone.zone_kind === "open_uafa" || zone.zone_kind === "community_uafa";
  return (
    <article
      className={cn(
        "border p-3 transition-colors",
        selected ? "border-ink bg-panel/60" : "border-rule bg-surface",
      )}
    >
      <button type="button" className="block w-full text-left" onClick={onSelect}>
        <div className="flex flex-wrap items-start justify-between gap-2">
          <h3 className="text-[14px] font-semibold leading-snug text-ink">{zone.name}</h3>
          <ZoneStatusChip status={zone.restriction_status} />
        </div>
        <p className="mt-1 text-[10.5px] text-muted">
          {zone.authority}
          {zone.altitude_limit_ft ? ` · up to ${zone.altitude_limit_ft} ft AMSL` : ""}
          {" · "}
          {KIND_LABELS[zone.zone_kind] ?? zone.zone_kind}
        </p>
        {zone.restriction_text ? (
          <p className="mt-1.5 line-clamp-3 text-[11.5px] leading-relaxed text-ink-soft">
            {zone.restriction_text}
          </p>
        ) : null}
      </button>
      {isFlyingArea && zone.access_routes.length ? (
        <div className="mt-2">
          <p className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted">
            <Bike size={12} aria-hidden /> Pre-generated bicycle access
          </p>
          <div className="mt-1">
            {zone.access_routes.map((route) => (
              <AccessRouteRow key={route.id} route={route} zone={zone} />
            ))}
          </div>
        </div>
      ) : null}
      <div className="mt-2 flex flex-wrap gap-3">
        <a
          href={zone.source_url ?? CHECK_URL}
          target="_blank"
          rel="noreferrer"
          className="link-underline inline-flex items-center gap-1 text-[10.5px] text-muted"
        >
          Source <ExternalLink size={10} aria-hidden />
        </a>
        <a
          href={CHECK_URL}
          target="_blank"
          rel="noreferrer"
          className="link-underline text-[10.5px] font-semibold text-ink-soft"
        >
          Check on OneMap
        </a>
      </div>
    </article>
  );
}

export default function UavPage() {
  const [filter, setFilter] = useState<Filter>("recommended");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [fit, setFit] = useState(true);
  const [focus, setFocus] = useState<[number, number] | null>(null);

  const zonesQuery = useQuery({
    queryKey: ["uav-zones"],
    queryFn: () => apiFetch<UavZonesResponse>("/api/v1/uav/zones?limit=1000", { auth: false }),
  });
  const featuresQuery = useQuery({
    queryKey: ["uav-map-features"],
    queryFn: () =>
      apiFetch<FeatureCollection>(
        `/api/v1/map/features?bbox=${SINGAPORE_BBOX}&layers=uav_flying_zones&limit_per_layer=2000`,
        { auth: false },
      ),
  });

  const zones = zonesQuery.data?.items ?? [];
  const filteredZones = useMemo(
    () =>
      filter === "all"
        ? zones
        : filter === "recommended"
          ? zones.filter(isFlyingArea)
          : zones.filter((zone) => zone.restriction_status === filter),
    [zones, filter],
  );
  const selectedZone = zones.find((zone) => zone.id === selectedId) ?? null;
  const features = featuresQuery.data?.features ?? [];

  const areas = useMemo(() => {
    const visibleIds = new Set(filteredZones.map((zone) => zone.id));
    return areasFromFeatures(features.filter((feature) => visibleIds.has(feature.id ?? "")));
  }, [features, filteredZones]);

  const points = useMemo<MapPoint[]>(
    () =>
      filteredZones
        .filter((zone) => zone.label && (zone.zone_kind === "open_uafa" || zone.zone_kind === "community_uafa"))
        .map((zone) => ({
          id: zone.id,
          lat: zone.label!.lat,
          lng: zone.label!.lng,
          title: zone.name,
          colour: STATUS_COLOURS[zone.restriction_status],
          layer: "uav_flying_zones",
          description: `${STATUS_LABELS[zone.restriction_status]} · ${zone.authority}`,
        })),
    [filteredZones],
  );

  const lines = useMemo<MapLine[]>(() => {
    const result: MapLine[] = [];
    if (filter !== "recommended" && filter !== "all") return result;
    for (const zone of filteredZones) {
      for (const route of zone.access_routes) {
        const geometry = route.geometry;
        if (!geometry || geometry.type !== "LineString") continue;
        result.push({
          id: `uav-access-${route.id}`,
          coords: (geometry as LineStringGeometry).coordinates,
          colour: "#14543c",
          weight: 3,
          title: route.route_title ?? `${route.landmark.name} to ${zone.name}`,
          popup: "Pre-generated access route. Not field verified and not permission to fly.",
        });
      }
    }
    return result;
  }, [filteredZones, filter]);

  const groups = useMemo(() => {
    const byKind = new Map<string, UavZone[]>();
    for (const zone of filteredZones) {
      const list = byKind.get(zone.zone_kind) ?? [];
      list.push(zone);
      byKind.set(zone.zone_kind, list);
    }
    return KIND_ORDER.filter((kind) => byKind.has(kind)).map((kind) => ({
      kind,
      label: KIND_LABELS[kind] ?? kind,
      zones: byKind.get(kind)!,
    }));
  }, [filteredZones]);

  const counts = zonesQuery.data?.counts_by_status ?? {};
  const selectZone = (zone: UavZone) => {
    setSelectedId(zone.id);
    setFit(false);
    if (zone.label) setFocus([zone.label.lat, zone.label.lng]);
  };
  const onAreaClick = (area: MapArea) => {
    const zoneId = area.id.split("::")[0];
    const zone = zones.find((item) => item.id === zoneId);
    if (zone) selectZone(zone);
  };

  const flyingAreaCount = (counts.recommended ?? 0) + (counts.conditional ?? 0);
  const filterButtons: Array<{ key: Filter; label: string; count: number | null }> = [
    { key: "recommended", label: "Flying areas", count: flyingAreaCount || null },
    { key: "permit_required", label: "Permit required", count: counts.permit_required ?? null },
    { key: "prohibited", label: "Prohibited", count: counts.prohibited ?? null },
    { key: "all", label: "All mapped zones", count: zones.length || null },
  ];

  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-7 lg:grid-cols-[minmax(0,1fr)_360px]">
        <div>
          <h1 className="page-title max-w-[18ch]">Where you can fly, with the check built in</h1>
          <p className="mt-3 max-w-[70ch] text-[15px] leading-relaxed text-ink-soft">
            A mapped snapshot of Singapore&apos;s designated unmanned-aircraft flying areas and airspace
            restrictions, plus pre-generated bicycle routes from MRT stations and nearby buildings. The
            snapshot helps you plan the trip; it does not clear you to fly.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="chip chip-park">
              <Plane size={12} aria-hidden /> {flyingAreaCount} designated areas
            </span>
            <span className="chip chip-ochre">
              <ShieldAlert size={12} aria-hidden /> {counts.permit_required ?? 0} permit-required zones
            </span>
            <span className="chip">
              <TriangleAlert size={12} aria-hidden /> {counts.prohibited ?? 0} prohibited zones
            </span>
            <span className="chip">
              <Bike size={12} aria-hidden /> {zones.reduce((total, zone) => total + zone.access_routes.length, 0)} pre-generated access routes
            </span>
          </div>
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <p className="flex items-center gap-1.5 text-[12.5px] font-semibold text-ink">
            <ShieldCheck size={15} aria-hidden /> OneMap is the authoritative check
          </p>
          <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
            Temporary restrictions, protected areas and permit rules can change at any time. Check the exact
            point on OneMap before every flight, even if this snapshot says the area is recommended.
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            <a
              href={CHECK_URL}
              target="_blank"
              rel="noreferrer"
              className="btn btn-primary min-h-[34px] px-3 py-1.5 text-[11.5px]"
            >
              Open OneMap Drone Query <ArrowUpRight size={13} aria-hidden />
            </a>
            <a
              href={CAAS_URL}
              target="_blank"
              rel="noreferrer"
              className="link-underline self-center text-[11px] font-semibold text-ink-soft"
            >
              CAAS rules
            </a>
          </div>
        </div>
      </div>

      <Notice tone="warning" className="mt-4">
        This layer is not exhaustive and is not legal advice. A mapped zone does not grant landowner
        permission, and absence of a zone does not mean flying is allowed. The snapshot is dated; the
        OneMap Drone Query is the only authoritative check.
      </Notice>

      <div className="mt-4 flex flex-wrap items-center gap-1.5">
        {filterButtons.map((item) => (
          <button
            key={item.key}
            type="button"
            onClick={() => {
              setFilter(item.key);
              setSelectedId(null);
              setFit(true);
              setFocus(null);
            }}
            className={cn(
              "chip border",
              filter === item.key ? "border-ink bg-ink text-[var(--surface)]" : "border-rule bg-surface text-ink-soft",
            )}
            aria-pressed={filter === item.key}
          >
            {item.label}
            {item.count != null ? <span className="data-num ml-1 opacity-80">{item.count}</span> : null}
          </button>
        ))}
        <span className="text-[10.5px] text-muted">
          Counts are snapshot rows, not an airspace clearance.
        </span>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-[minmax(0,1fr)_360px]">
        <div className="min-w-0">
          <MapView
            lines={lines}
            areas={areas}
            points={points}
            className="h-[58vh] min-h-[480px] w-full"
            center={focus ?? [1.32, 103.82]}
            zoom={focus ? 15 : 12}
            fit={fit}
            onBoundsChange={() => setFit(false)}
            onAreaClick={onAreaClick}
            onPointClick={(point) => {
              const zone = zones.find((item) => item.id === point.id);
              if (zone) selectZone(zone);
            }}
            ariaLabel="Map of unmanned-aircraft flying areas, airspace restrictions and pre-generated bicycle access routes"
            showScale
          />
          {featuresQuery.isLoading ? <Skeleton className="mt-2 h-4 w-full" /> : null}
          {featuresQuery.isError ? (
            <Notice tone="error" className="mt-2">
              The zone map could not be loaded. The list and source links are still available.
            </Notice>
          ) : null}
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10.5px] text-muted">
            <p>
              <span className="font-semibold text-ink-soft">Green</span> designated flying area ·{" "}
              <span className="font-semibold text-ink-soft">Amber</span> permit required ·{" "}
              <span className="font-semibold text-ink-soft">Red</span> prohibited
            </p>
            <p>
              Basemap © OpenStreetMap contributors · zone sources listed below
            </p>
          </div>
        </div>

        <aside className="min-w-0">
          {selectedZone ? (
            <div className="border border-ink bg-surface p-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-muted">
                    Selected zone
                  </p>
                  <h2 className="mt-1 text-[17px] font-semibold leading-tight text-ink">{selectedZone.name}</h2>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedId(null)}
                  className="chip"
                  aria-label="Clear selected zone"
                >
                  Clear
                </button>
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <ZoneStatusChip status={selectedZone.restriction_status} />
                <span className="chip">{selectedZone.authority}</span>
                {selectedZone.altitude_limit_ft ? (
                  <span className="chip">≤ {selectedZone.altitude_limit_ft} ft AMSL</span>
                ) : null}
                {!selectedZone.is_current ? <span className="chip chip-ochre">Not current</span> : null}
              </div>
              {selectedZone.restriction_text ? (
                <p className="mt-2 text-[12px] leading-relaxed text-ink-soft">{selectedZone.restriction_text}</p>
              ) : null}
              {selectedZone.notes ? (
                <p className="mt-1.5 text-[11px] leading-relaxed text-muted">{selectedZone.notes}</p>
              ) : null}
              <div className="mt-2 flex flex-wrap gap-3">
                <a
                  href={CHECK_URL}
                  target="_blank"
                  rel="noreferrer"
                  className="link-underline inline-flex items-center gap-1 text-[11px] font-semibold text-ink-soft"
                >
                  Check the exact point <ExternalLink size={11} aria-hidden />
                </a>
                {selectedZone.source_url ? (
                  <a
                    href={selectedZone.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="link-underline text-[11px] text-muted"
                  >
                    Zone source
                  </a>
                ) : null}
              </div>
              {selectedZone.access_routes.length ? (
                <div className="mt-3">
                  <p className="flex items-center gap-1.5 text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted">
                    <Bike size={12} aria-hidden /> Bicycle access
                  </p>
                  <div className="mt-1">
                    {selectedZone.access_routes.map((route) => (
                      <AccessRouteRow key={route.id} route={route} zone={selectedZone} />
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          ) : (
            <div className="border border-rule bg-panel/45 p-3">
              <p className="flex items-center gap-1.5 text-[12px] font-semibold text-ink">
                <Info size={14} aria-hidden /> Reading this map
              </p>
              <p className="mt-1.5 text-[11.5px] leading-relaxed text-muted">
                Select a zone or an access-route line to see its source. The pre-generated routes start at
                a mapped MRT station or building and end at the zone&apos;s access point. They are trip
                planning aids only.
              </p>
              <p className="mt-2 text-[11px] leading-relaxed text-muted">
                {zonesQuery.data?.snapshot.note ??
                  "Zone counts are snapshot rows, not an airspace clearance."}
              </p>
            </div>
          )}
        </aside>
      </div>

      <section className="mt-7">
        <div className="flex flex-wrap items-end justify-between gap-2 border-b border-rule pb-2">
          <div>
            <h2 className="section-title">
              {filter === "recommended" ? "Flying areas" : filter === "all" ? "All mapped zones" : filter === "permit_required" ? "Permit-required zones" : "Prohibited zones"}
            </h2>
            <p className="mt-1 text-[11px] text-muted">
              {filteredZones.length} mapped zone{filteredZones.length === 1 ? "" : "s"} in this view. Every zone
              keeps its authority and source link.
            </p>
          </div>
          <p className="flex items-center gap-1.5 text-[10.5px] text-muted">
            <MapPin size={12} aria-hidden /> Click a card to centre the map
          </p>
        </div>

        {zonesQuery.isLoading ? (
          <div className="mt-3 space-y-2">
            <Skeleton className="h-28 w-full" />
            <Skeleton className="h-28 w-full" />
          </div>
        ) : null}
        {zonesQuery.isError ? <Notice tone="error" className="mt-3">The zone list could not be loaded.</Notice> : null}

        {filter === "recommended" ? (
          <div className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {filteredZones.map((zone) => (
              <ZoneCard
                key={zone.id}
                zone={zone}
                selected={zone.id === selectedId}
                onSelect={() => selectZone(zone)}
              />
            ))}
          </div>
        ) : (
          <div className="mt-3 space-y-3">
            {groups.map((group) => (
              <details
                key={group.kind}
                className="border border-rule bg-surface"
                open={filter !== "all" || group.zones.length <= 30}
              >
                <summary className="cursor-pointer px-3 py-2 text-[12.5px] font-semibold text-ink">
                  {group.label}
                  <span className="data-num ml-2 text-[10.5px] font-normal text-muted">
                    {group.zones.length}
                  </span>
                </summary>
                <div className="grid gap-2 border-t border-rule p-2 md:grid-cols-2 xl:grid-cols-3">
                  {group.zones.map((zone) => (
                    <ZoneCard
                      key={zone.id}
                      zone={zone}
                      selected={zone.id === selectedId}
                      onSelect={() => selectZone(zone)}
                    />
                  ))}
                </div>
              </details>
            ))}
          </div>
        )}
      </section>

      <section className="mt-7 border-t border-rule pt-4">
        <h2 className="section-title">Snapshot sources</h2>
        <p className="mt-1 max-w-[75ch] text-[11.5px] leading-relaxed text-muted">
          The layer is a dated snapshot. OneMap Drone Query is the authoritative check; NParks publishes its
          prohibited-area boundaries through data.gov.sg. A mapped boundary is not a field inspection.
        </p>
        <div className="mt-3 grid gap-2 md:grid-cols-2">
          {zonesQuery.data?.snapshot.sources.map((source) => (
            <div key={`${source.publisher}-${source.version_label}`} className="border border-rule p-3">
              <p className="text-[12px] font-semibold text-ink">{source.publisher}</p>
              <p className="mt-0.5 text-[10.5px] leading-snug text-muted">{source.name}</p>
              <p className="mt-1 text-[10.5px] text-muted">
                Version {source.version_label} · {source.feature_count} rows · retrieved{" "}
                {new Date(source.retrieved_at).toLocaleDateString("en-SG", {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                })}
              </p>
              {source.attribution ? (
                <p className="mt-1 text-[10px] leading-snug text-muted">{source.attribution}</p>
              ) : null}
              {source.source_url ? (
                <a
                  href={source.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="link-underline mt-1 inline-flex items-center gap-1 text-[10.5px] text-ink-soft"
                >
                  Source <ExternalLink size={10} aria-hidden />
                </a>
              ) : null}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
