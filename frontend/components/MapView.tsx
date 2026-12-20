"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type * as LType from "leaflet";
import { apiFetch } from "@/lib/api";
import type { MapConfig } from "@/lib/types";
import { cn } from "@/lib/cn";

export interface MapLine {
  id: string;
  coords: [number, number][];
  colour: string;
  weight?: number;
  dashArray?: string;
  title?: string;
  popup?: string;
}

export interface MapArea {
  id: string;
  rings: [number, number][][];
  colour: string;
  fillOpacity?: number;
  dashArray?: string;
  title?: string;
}

export interface MapPoint {
  id: string;
  lat: number;
  lng: number;
  title: string;
  colour: string;
  layer?: string;
  description?: string;
  href?: string;
}

const FALLBACK_TILE = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
const FALLBACK_ATTRIBUTION =
  '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

function cssColor(value: string): string {
  if (!value.startsWith("var(")) return value;
  const name = value.slice(4, -1).trim();
  if (typeof window === "undefined") return value;
  const resolved = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return resolved || value;
}

export function MapView({
  lines = [],
  areas = [],
  points = [],
  className,
  center = [1.3, 103.85],
  zoom = 13,
  fit = true,
  cluster = false,
  interactive = true,
  onBoundsChange,
  onPointClick,
  onMapClick,
  onAreaClick,
  ariaLabel = "Map",
  showScale = false,
}: {
  lines?: MapLine[];
  areas?: MapArea[];
  points?: MapPoint[];
  className?: string;
  center?: [number, number];
  zoom?: number;
  fit?: boolean;
  cluster?: boolean;
  interactive?: boolean;
  onBoundsChange?: (bbox: [number, number, number, number], zoom: number) => void;
  onPointClick?: (point: MapPoint) => void;
  onMapClick?: (lat: number, lng: number) => void;
  onAreaClick?: (area: MapArea) => void;
  ariaLabel?: string;
  showScale?: boolean;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<LType.Map | null>(null);
  const linesLayerRef = useRef<LType.LayerGroup | null>(null);
  const areasLayerRef = useRef<LType.LayerGroup | null>(null);
  const pointsLayerRef = useRef<LType.LayerGroup | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const linesKey = useMemo(
    () => lines.map((line) => `${line.id}:${line.coords.length}:${line.colour}`).join("|"),
    [lines],
  );
  const areasKey = useMemo(
    () => areas.map((area) => `${area.id}:${area.rings.length}:${area.colour}`).join("|"),
    [areas],
  );
  const pointsKey = useMemo(
    () => points.map((point) => `${point.id}:${point.lat.toFixed(5)}:${point.lng.toFixed(5)}:${point.colour}`).join("|"),
    [points],
  );
  const callbacks = useRef({ onBoundsChange, onPointClick, onMapClick, onAreaClick });
  callbacks.current = { onBoundsChange, onPointClick, onMapClick, onAreaClick };
  // The view the map was last explicitly given (by the props or the initial
  // constructor). Used so data refreshes never reset a view the user moved.
  const lastView = useRef<[number, number, number]>([center[0], center[1], zoom]);

  const { data: config, isLoading: configLoading } = useQuery({
    queryKey: ["map-config"],
    queryFn: () => apiFetch<MapConfig>("/api/v1/map/config", { auth: false }),
    staleTime: Infinity,
  });

  useEffect(() => {
    if (configLoading || !containerRef.current || mapRef.current) return;
    let cancelled = false;
    let cleanup: (() => void) | undefined;

    (async () => {
      const L = (await import("leaflet")).default;
      if (cancelled || !containerRef.current) return;
      await import("leaflet.markercluster");
      const map = L.map(containerRef.current, {
        center,
        zoom,
        zoomControl: interactive,
        attributionControl: true,
        preferCanvas: true,
        dragging: interactive,
        scrollWheelZoom: false,
        doubleClickZoom: interactive,
        boxZoom: interactive,
        keyboard: interactive,
      });
      map.attributionControl.setPrefix(false);
      if (showScale) L.control.scale({ imperial: false, position: "bottomleft" }).addTo(map);
      const tile = L.tileLayer(
        config?.tile_provider.url_template ?? FALLBACK_TILE,
        {
          attribution: config?.tile_provider.attribution ?? FALLBACK_ATTRIBUTION,
          subdomains: config?.tile_provider.subdomains ?? ["a", "b", "c"],
          maxZoom: config?.tile_provider.max_zoom ?? 19,
        },
      );
      tile.addTo(map);
      const linesLayer = L.layerGroup().addTo(map);
      const areasLayer = L.layerGroup().addTo(map);
      const pointsLayer = L.layerGroup().addTo(map);
      mapRef.current = map;
      linesLayerRef.current = linesLayer;
      areasLayerRef.current = areasLayer;
      pointsLayerRef.current = pointsLayer;
      setMapReady(true);

      const emitBounds = () => {
        const b = map.getBounds();
        callbacks.current.onBoundsChange?.(
          [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()],
          map.getZoom(),
        );
      };
      map.on("moveend", emitBounds);
      map.on("click", (event: LType.LeafletMouseEvent) => {
        callbacks.current.onMapClick?.(event.latlng.lat, event.latlng.lng);
      });
      cleanup = () => {
        map.off();
        map.remove();
        mapRef.current = null;
        linesLayerRef.current = null;
        areasLayerRef.current = null;
        pointsLayerRef.current = null;
      };
    })();

    return () => {
      cancelled = true;
      setMapReady(false);
      cleanup?.();
    };
    // Map initialization is intentionally one-time after provider config settles.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [configLoading]);

  useEffect(() => {
    if (!mapReady || !mapRef.current || !linesLayerRef.current) return;
    let cancelled = false;
    (async () => {
      const L = (await import("leaflet")).default;
      if (cancelled || !linesLayerRef.current) return;
      linesLayerRef.current.clearLayers();
      for (const line of lines) {
        const weight = line.weight ?? 4;
        const latLngs = line.coords.map(([lng, lat]) => [lat, lng] as [number, number]);
        // A light casing keeps route lines legible on the always-light basemap,
        // including dark-theme colours that would otherwise wash out.
        if (weight >= 4) {
          L.polyline(latLngs, {
            color: "rgba(255, 255, 255, 0.95)",
            weight: weight + 4,
            opacity: 1,
            lineCap: "round",
            lineJoin: "round",
            interactive: false,
          }).addTo(linesLayerRef.current);
        }
        const polyline = L.polyline(latLngs, {
          color: cssColor(line.colour),
          weight,
          opacity: 1,
          dashArray: line.dashArray,
          lineCap: "round",
          lineJoin: "round",
        });
        if (line.title) {
          const content = document.createElement("div");
          content.className = "text-[12px] font-semibold";
          content.textContent = line.title;
          if (line.popup) {
            const detail = document.createElement("p");
            detail.className = "mt-1 text-[11px] font-normal text-[var(--ink-soft)]";
            detail.textContent = line.popup;
            content.appendChild(detail);
          }
          polyline.bindPopup(content);
        }
        polyline.addTo(linesLayerRef.current);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [linesKey, mapReady]);

  useEffect(() => {
    if (!mapReady || !mapRef.current || !areasLayerRef.current) return;
    let cancelled = false;
    (async () => {
      const L = (await import("leaflet")).default;
      if (cancelled || !areasLayerRef.current) return;
      areasLayerRef.current.clearLayers();
      for (const area of areas) {
        const polygon = L.polygon(
          area.rings.map((ring) => ring.map(([lng, lat]) => [lat, lng] as [number, number])),
          {
            color: cssColor(area.colour),
            weight: 1.5,
            opacity: 0.9,
            fillColor: cssColor(area.colour),
            fillOpacity: area.fillOpacity ?? 0.12,
            dashArray: area.dashArray,
          },
        );
        if (area.title) {
          const content = document.createElement("div");
          content.className = "text-[12px] font-semibold";
          content.textContent = area.title;
          polygon.bindPopup(content);
        }
        polygon.on("click", () => callbacks.current.onAreaClick?.(area));
        polygon.addTo(areasLayerRef.current);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [areasKey, mapReady]);

  useEffect(() => {
    if (!mapReady || !mapRef.current || !pointsLayerRef.current) return;
    let cancelled = false;
    (async () => {
      const L = (await import("leaflet")).default;
      if (cancelled || !mapRef.current) return;
      const existing = pointsLayerRef.current;
      if (!existing) return;
      existing.clearLayers();
      const group = cluster
        ? (L as unknown as { markerClusterGroup: (options?: unknown) => LType.LayerGroup }).markerClusterGroup({
            showCoverageOnHover: false,
            maxClusterRadius: 44,
            spiderfyOnMaxZoom: true,
            iconCreateFunction: (clusterGroup: { getChildCount: () => number }) =>
              L.divIcon({
                className: "",
                html: `<span class="cluster-pin">${clusterGroup.getChildCount()}</span>`,
                iconSize: [34, 34],
                iconAnchor: [17, 17],
              }),
          })
        : L.layerGroup();
      for (const point of points) {
        const marker = L.marker([point.lat, point.lng], {
          icon: L.divIcon({
            className: "",
            html: `<span class="map-pin" style="background:${cssColor(point.colour)}"></span>`,
            iconSize: [18, 18],
            iconAnchor: [9, 9],
          }),
          keyboard: true,
          // Keep the accessible alt text, but do not set the native title
          // tooltip: it duplicates and can overlap the themed popup.
          alt: point.title,
          riseOnHover: true,
        });
        const content = document.createElement("div");
        const title = document.createElement("p");
        title.className = "text-[12px] font-semibold text-[var(--ink)]";
        title.textContent = point.title;
        content.appendChild(title);
        if (point.description) {
          const desc = document.createElement("p");
          desc.className = "mt-0.5 text-[11px] leading-snug text-[var(--ink-soft)]";
          desc.textContent = point.description;
          content.appendChild(desc);
        }
        if (point.href) {
          const link = document.createElement("a");
          link.href = point.href;
          link.className = "mt-1 inline-block text-[11px] font-semibold underline";
          link.textContent = "Open";
          content.appendChild(link);
        }
        marker.bindPopup(content);
        marker.on("click", () => callbacks.current.onPointClick?.(point));
        // Leaflet gives keyboard markers role="button" but a divIcon has no
        // accessible name. Set one when the icon element exists, including
        // after the marker is added to a cluster group.
        marker.on("add", () => {
          const element = marker.getElement();
          if (element) element.setAttribute("aria-label", point.title);
        });
        marker.addTo(group);
      }
      group.addTo(mapRef.current);
      pointsLayerRef.current = group;
    })();
    return () => {
      cancelled = true;
    };
  }, [pointsKey, cluster, mapReady]);

  // Fit the view to the data only while the parent still wants fitting. Once
  // the user (or a marker-cluster click) moves the map, the parent flips `fit`
  // to false; data refetches for the new viewport must not snap the view back.
  useEffect(() => {
    if (!mapReady || !mapRef.current || !fit) return;
    let cancelled = false;
    (async () => {
      const L = (await import("leaflet")).default;
      if (cancelled || !mapRef.current) return;
      const latLngs: [number, number][] = [
        ...lines.flatMap((line) => line.coords.map(([lng, lat]) => [lat, lng] as [number, number])),
        ...areas.flatMap((area) => area.rings.flatMap((ring) => ring.map(([lng, lat]) => [lat, lng] as [number, number]))),
        ...points.map((point) => [point.lat, point.lng] as [number, number]),
      ];
      if (!latLngs.length) {
        mapRef.current.setView(center, zoom);
        return;
      }
      const bounds = L.latLngBounds(latLngs);
      mapRef.current.fitBounds(bounds, { padding: [28, 28], maxZoom: 16 });
    })();
    return () => {
      cancelled = true;
    };
  }, [fit, center[0], center[1], zoom, linesKey, areasKey, pointsKey, mapReady]);

  // Programmatic centring: only react when the parent actually changes the
  // center/zoom props. This keeps map clicks in the picker recentring as
  // before, without resetting the explorer on every data refresh.
  useEffect(() => {
    if (!mapReady || !mapRef.current) return;
    const [lastLat, lastLng, lastZoom] = lastView.current;
    const changed = lastLat !== center[0] || lastLng !== center[1] || lastZoom !== zoom;
    lastView.current = [center[0], center[1], zoom];
    if (!changed || fit) return;
    mapRef.current.setView(center, zoom);
  }, [center[0], center[1], zoom, fit, mapReady]);

  return (
    <div className={cn("map-shell", className)}>
      <div ref={containerRef} className="h-full w-full" role="application" aria-label={ariaLabel} />
      {!config ? (
        <span className="pointer-events-none absolute left-2 top-2 rounded-[2px] bg-surface/90 px-1.5 py-1 text-[10px] font-medium text-muted">
          Loading map provider…
        </span>
      ) : null}
    </div>
  );
}
