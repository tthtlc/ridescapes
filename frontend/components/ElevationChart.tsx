"use client";

import { useId, useMemo, useState } from "react";
import { Mountain, Table2 } from "lucide-react";
import type { ElevationResult } from "@/lib/types";
import { cn } from "@/lib/cn";
import { Notice } from "@/components/ui";

function cleanStep(range: number): number {
  if (range <= 4) return 1;
  if (range <= 10) return 2;
  if (range <= 20) return 5;
  if (range <= 50) return 10;
  return 25;
}

export function ElevationChart({
  result,
  className,
  showTable = true,
}: {
  result: ElevationResult | null | undefined;
  className?: string;
  showTable?: boolean;
}) {
  const gradientId = useId().replace(/[:]/g, "");
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  const [tableOpen, setTableOpen] = useState(false);

  const data = useMemo(() => {
    const profile = result?.profile;
    if (!profile || !profile.distances_m?.length) return null;
    const values = profile.smoothed_elevations_m?.length
      ? profile.smoothed_elevations_m
      : profile.elevations_m;
    const distances = profile.distances_m;
    const known = values.filter((value): value is number => value != null);
    if (!known.length) return null;
    const rawMin = Math.min(...known);
    const rawMax = Math.max(...known);
    const pad = Math.max(1.5, (rawMax - rawMin) * 0.15);
    const min = Math.floor(rawMin - pad);
    const max = Math.ceil(rawMax + pad);
    const range = Math.max(2, max - min);
    const step = cleanStep(range);
    const tickMin = Math.floor(min / step) * step;
    const tickMax = Math.ceil(max / step) * step;
    const ticks: number[] = [];
    for (let value = tickMin; value <= tickMax + 0.001; value += step) ticks.push(value);
    return { distances, values, known, min: tickMin, max: tickMax, ticks };
  }, [result]);

  if (!result || !result.available || !data) {
    return (
      <Notice tone="info" title="Elevation unavailable">
        {result?.reason ||
          "No DEM profile is stored for this route yet. RideScapes does not draw a synthetic elevation profile."}{" "}
        Request a profile when the elevation service is available; terrain and duration uncertainty will be wider.
      </Notice>
    );
  }

  const W = 760;
  const H = 268;
  const margin = { top: 22, right: 18, bottom: 34, left: 46 };
  const plotW = W - margin.left - margin.right;
  const plotH = H - margin.top - margin.bottom;
  const totalM = data.distances[data.distances.length - 1] || 1;
  const x = (distance: number) => margin.left + (distance / totalM) * plotW;
  const y = (elevation: number) => margin.top + (1 - (elevation - data.min) / (data.max - data.min || 1)) * plotH;

  const segments: Array<Array<{ x: number; y: number }>> = [];
  let current: Array<{ x: number; y: number }> = [];
  data.values.forEach((value, index) => {
    if (value == null) {
      if (current.length) segments.push(current);
      current = [];
      return;
    }
    current.push({ x: x(data.distances[index]), y: y(value) });
  });
  if (current.length) segments.push(current);
  const linePath = segments
    .map((segment) => segment.map((point, index) => `${index === 0 ? "M" : "L"}${point.x.toFixed(2)},${point.y.toFixed(2)}`).join(" "))
    .join(" ");
  const areaPath = segments
    .map((segment) => {
      if (segment.length < 2) return "";
      const top = segment.map((point, index) => `${index === 0 ? "M" : "L"}${point.x.toFixed(2)},${point.y.toFixed(2)}`).join(" ");
      return `${top} L${segment[segment.length - 1].x.toFixed(2)},${margin.top + plotH} L${segment[0].x.toFixed(2)},${margin.top + plotH} Z`;
    })
    .join(" ");

  const knownEntries = data.values
    .map((value, index) => ({ value, index }))
    .filter((entry): entry is { value: number; index: number } => entry.value != null);
  const maxEntry = knownEntries.reduce((best, entry) => (entry.value > best.value ? entry : best), knownEntries[0]);
  const active = activeIndex != null ? { distance: data.distances[activeIndex], value: data.values[activeIndex] } : null;
  const activeX = active ? x(active.distance) : 0;

  const onPointer = (event: React.PointerEvent<SVGRectElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const fraction = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
    const target = fraction * totalM;
    let nearest = 0;
    for (let index = 1; index < data.distances.length; index += 1) {
      if (Math.abs(data.distances[index] - target) < Math.abs(data.distances[nearest] - target)) nearest = index;
    }
    setActiveIndex(nearest);
  };

  const yLabel = (value: number) => `${Math.round(value)}`;
  const xLabels = [0, 0.25, 0.5, 0.75, 1].map((fraction) => ({
    distance: totalM * fraction,
    label: fraction === 0 ? "0" : `${((totalM * fraction) / 1000).toFixed(1)} km`,
  }));

  return (
    <div className={cn("min-w-0", className)}>
      <div className="mb-2 flex flex-wrap items-end justify-between gap-2">
        <div>
          <h3 className="flex items-center gap-2 text-[15px] font-semibold text-ink">
            <Mountain size={16} className="text-park" aria-hidden />
            Surface elevation
          </h3>
          <p className="mt-0.5 text-[12px] leading-snug text-muted">
            Median-smoothed DEM line; gaps mean no data. Surface model, not a bridge deck or underpass.
          </p>
        </div>
        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1 text-[12px] text-ink-soft">
          <span>
            <span className="data-num font-semibold text-ink">{result.ascent_m ?? "—"}</span> m ascent
          </span>
          <span>
            <span className="data-num font-semibold text-ink">{result.descent_m ?? "—"}</span> m descent
          </span>
          <span>
            <span className="data-num font-semibold text-ink">{result.max_sustained_gradient_pct ?? "—"}</span>% max
            sustained
          </span>
        </div>
      </div>
      <div className="relative">
        <div className="mb-1 flex min-h-[22px] items-baseline gap-2 text-[12px]">
          <span className="text-muted">Readout</span>
          <span className="data-num font-semibold text-ink">
            {active
              ? `${(active.distance / 1000).toFixed(2)} km · ${active.value == null ? "no data" : `${active.value.toFixed(1)} m`}`
              : "Hover or use arrow keys"}
          </span>
          {active ? (
            <span className="text-muted">
              DEM surface elevation · {result.resolution_m ? `~${Math.round(result.resolution_m)} m resolution` : "resolution unavailable"}
            </span>
          ) : null}
        </div>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="block h-auto w-full touch-none"
          role="img"
          aria-label={`Elevation profile over ${(totalM / 1000).toFixed(1)} kilometres, from ${Math.round(data.known[0])} to ${Math.round(Math.max(...data.known))} metres. Table view available below.`}
        >
          <defs>
            <linearGradient id={`${gradientId}-wash`} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--park)" stopOpacity="0.18" />
              <stop offset="100%" stopColor="var(--park)" stopOpacity="0.04" />
            </linearGradient>
          </defs>
          {data.ticks.map((tick) => (
            <g key={tick}>
              <line
                x1={margin.left}
                x2={margin.left + plotW}
                y1={y(tick)}
                y2={y(tick)}
                stroke="var(--rule)"
                strokeWidth="1"
              />
              <text x={margin.left - 8} y={y(tick) + 3.5} textAnchor="end" fontSize="10" fill="var(--muted)">
                {yLabel(tick)}
              </text>
            </g>
          ))}
          <text x={margin.left - 8} y={margin.top - 8} textAnchor="end" fontSize="10" fill="var(--muted)">
            m
          </text>
          {xLabels.map((tick, index) => (
            <g key={index}>
              <line
                x1={x(tick.distance)}
                x2={x(tick.distance)}
                y1={margin.top}
                y2={margin.top + plotH}
                stroke="var(--rule)"
                strokeWidth="1"
                opacity={index === 0 || index === xLabels.length - 1 ? 0.65 : 0.35}
              />
              <text
                x={x(tick.distance)}
                y={margin.top + plotH + 18}
                textAnchor={index === 0 ? "start" : index === xLabels.length - 1 ? "end" : "middle"}
                fontSize="10"
                fill="var(--muted)"
                style={{ fontVariantNumeric: "tabular-nums" }}
              >
                {tick.label}
              </text>
            </g>
          ))}
          <path d={areaPath} fill={`url(#${gradientId}-wash)`} />
          <path d={linePath} fill="none" stroke="var(--park)" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
          <circle
            cx={x(data.distances[maxEntry.index])}
            cy={y(maxEntry.value)}
            r="4"
            fill="var(--park)"
            stroke="var(--surface)"
            strokeWidth="2"
          />
          <text
            x={Math.min(x(data.distances[maxEntry.index]) + 8, margin.left + plotW - 44)}
            y={Math.max(y(maxEntry.value) - 8, margin.top + 10)}
            fontSize="10.5"
            fontWeight="650"
            fill="var(--ink-soft)"
          >
            {Math.round(maxEntry.value)} m high
          </text>
          {active ? (
            <>
              <line
                x1={activeX}
                x2={activeX}
                y1={margin.top}
                y2={margin.top + plotH}
                stroke="var(--ink-soft)"
                strokeWidth="1"
              />
              {active.value != null ? (
                <circle cx={activeX} cy={y(active.value)} r="4.5" fill="var(--park)" stroke="var(--surface)" strokeWidth="2" />
              ) : null}
            </>
          ) : null}
          <rect
            x={margin.left}
            y={margin.top}
            width={plotW}
            height={plotH}
            fill="transparent"
            tabIndex={0}
            role="slider"
            aria-label="Elevation profile data readout"
            aria-valuemin={0}
            aria-valuemax={Math.round(totalM)}
            aria-valuenow={activeIndex != null ? Math.round(data.distances[activeIndex]) : 0}
            aria-valuetext={
              activeIndex != null && data.values[activeIndex] != null
                ? `${(data.distances[activeIndex] / 1000).toFixed(2)} kilometres, ${data.values[activeIndex]?.toFixed(1)} metres elevation`
                : "Use arrow keys to read profile values"
            }
            onPointerMove={onPointer}
            onPointerLeave={() => setActiveIndex(null)}
            onFocus={() => {
              if (activeIndex == null) setActiveIndex(Math.floor(data.values.length / 2));
            }}
            onBlur={() => setActiveIndex(null)}
            onKeyDown={(event) => {
              if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
              event.preventDefault();
              const current = activeIndex ?? 0;
              const next =
                event.key === "Home"
                  ? 0
                  : event.key === "End"
                    ? data.values.length - 1
                    : Math.max(0, Math.min(data.values.length - 1, current + (event.key === "ArrowRight" ? 1 : -1)));
              setActiveIndex(next);
            }}
          />
        </svg>
      </div>
      <div className="mt-1 flex flex-wrap items-center justify-between gap-2 border-t border-rule pt-2 text-[11px] text-muted">
        <p>
          {result.source ? `${result.source} · ` : ""}
          {result.resolution_m ? `~${Math.round(result.resolution_m)} m cells · ` : ""}
          confidence {result.confidence ?? "unknown"}
          {result.noise_floor_m ? ` · ${result.noise_floor_m} m noise floor` : ""}
          {result.sample_date ? ` · ${result.sample_date}` : ""}
        </p>
        {showTable ? (
          <button
            type="button"
            className="flex min-h-[30px] items-center gap-1.5 rounded-[2px] px-1.5 font-semibold text-ink-soft hover:bg-panel"
            onClick={() => setTableOpen((open) => !open)}
            aria-expanded={tableOpen}
          >
            <Table2 size={13} aria-hidden />
            {tableOpen ? "Hide table" : "Table view"}
          </button>
        ) : null}
      </div>
      {tableOpen ? (
        <div className="mt-2 max-h-[260px] overflow-auto border border-rule">
          <table className="w-full border-collapse text-left text-[12px]">
            <caption className="sr-only">Elevation profile values by distance along the route</caption>
            <thead className="sticky top-0 bg-panel">
              <tr>
                <th className="px-2 py-1.5 font-semibold">Distance</th>
                <th className="px-2 py-1.5 font-semibold">Elevation</th>
              </tr>
            </thead>
            <tbody>
              {data.distances.map((distance, index) => (
                <tr key={index} className="border-t border-rule/60">
                  <td className="px-2 py-1 tabular-nums text-muted">{(distance / 1000).toFixed(2)} km</td>
                  <td className="px-2 py-1 tabular-nums text-ink-soft">
                    {data.values[index] == null ? "no data" : `${data.values[index]?.toFixed(1)} m`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {result.limitations?.length ? (
        <details className="mt-2 text-[11.5px] text-muted">
          <summary className="cursor-pointer font-semibold text-ink-soft">Terrain limitations</summary>
          <ul className="mt-1 list-disc space-y-1 pl-4">
            {result.limitations.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </details>
      ) : null}
    </div>
  );
}
