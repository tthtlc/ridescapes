"use client";

import { useId } from "react";
import { Moon, Sun } from "lucide-react";
import type { SunConditions } from "@/lib/types";
import { formatTime } from "@/lib/format";
import { cn } from "@/lib/cn";

interface Arrival {
  time: string;
  label: string;
  sequence: number;
}

function minutesInSGT(iso: string | null | undefined): number | null {
  if (!iso) return null;
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return null;
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Singapore",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);
  const hour = Number(parts.find((part) => part.type === "hour")?.value ?? "0");
  const minute = Number(parts.find((part) => part.type === "minute")?.value ?? "0");
  return hour * 60 + minute;
}

function band(start: number, end: number, colour: string, label: string, key: string) {
  return { start, end, colour, label, key };
}

function formatMinutes(minutes: number): string {
  return `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
}

export function SunTimeline({
  conditions,
  arrivals = [],
  className,
}: {
  conditions: SunConditions | null | undefined;
  arrivals?: Arrival[];
  className?: string;
}) {
  const id = useId().replace(/[:]/g, "");
  if (!conditions?.available) {
    return (
      <div className={cn("border border-rule bg-surface px-3 py-2.5 text-[12px] text-muted", className)}>
        Sun conditions unavailable. {conditions?.reason ?? "RideScapes does not invent daylight windows."}
      </div>
    );
  }
  const sunrise = minutesInSGT(conditions.sunrise);
  const sunset = minutesInSGT(conditions.sunset);
  const blueMorningStart = minutesInSGT(conditions.blue_hour_morning?.start);
  const blueMorningEnd = minutesInSGT(conditions.blue_hour_morning?.end);
  const goldenMorningStart = minutesInSGT(conditions.golden_hour_morning?.start);
  const goldenMorningEnd = minutesInSGT(conditions.golden_hour_morning?.end);
  const goldenEveningStart = minutesInSGT(conditions.golden_hour_evening?.start);
  const goldenEveningEnd = minutesInSGT(conditions.golden_hour_evening?.end);
  const blueEveningStart = minutesInSGT(conditions.blue_hour_evening?.start);
  const blueEveningEnd = minutesInSGT(conditions.blue_hour_evening?.end);
  const bands = [
    band(0, blueMorningStart ?? 360, "var(--rail)", "Night", "night-am"),
    band(blueMorningStart ?? 360, blueMorningEnd ?? 375, "var(--bay)", "Blue hour", "blue-am"),
    band(goldenMorningStart ?? 375, goldenMorningEnd ?? 420, "var(--ochre)", "Golden hour", "golden-am"),
    band(goldenMorningEnd ?? 420, goldenEveningStart ?? 1140, "var(--panel)", "Daylight", "day"),
    band(goldenEveningStart ?? 1140, goldenEveningEnd ?? 1170, "var(--ochre)", "Golden hour", "golden-pm"),
    band(blueEveningStart ?? 1170, blueEveningEnd ?? 1190, "var(--bay)", "Blue hour", "blue-pm"),
    band(blueEveningEnd ?? 1190, 1440, "var(--rail)", "Night", "night-pm"),
  ].filter((item) => item.end > item.start);
  const W = 760;
  const H = 118;
  const left = 26;
  const right = 24;
  const track = W - left - right;
  const y = 44;
  const activeArrivals = arrivals
    .map((arrival) => ({ ...arrival, minutes: minutesInSGT(arrival.time) }))
    .filter((arrival): arrival is Arrival & { minutes: number } => arrival.minutes != null)
    .sort((a, b) => a.minutes - b.minutes);

  const firstArrival = activeArrivals[0]?.minutes ?? 0;
  const lastArrival = activeArrivals[activeArrivals.length - 1]?.minutes ?? 0;
  let windowStart = activeArrivals.length ? Math.max(0, Math.floor((firstArrival - 20) / 15) * 15) : 0;
  let windowEnd = activeArrivals.length ? Math.min(1440, Math.ceil((lastArrival + 20) / 15) * 15) : 0;
  if (activeArrivals.length && windowEnd - windowStart < 60) {
    const midpoint = (windowStart + windowEnd) / 2;
    windowStart = Math.max(0, Math.floor((midpoint - 30) / 15) * 15);
    windowEnd = Math.min(1440, windowStart + 60);
    if (windowEnd === 1440) windowStart = 1380;
  }
  const windowSpan = windowEnd - windowStart;
  const insetLeft = 26;
  const insetRight = 24;
  const insetTrack = W - insetLeft - insetRight;
  const insetY = 28;
  const insetHeight = 16;
  const tickStep = windowSpan <= 75 ? 15 : windowSpan <= 180 ? 30 : 60;
  const windowTicks: number[] = [];
  if (activeArrivals.length) {
    for (let minute = Math.ceil(windowStart / tickStep) * tickStep; minute <= windowEnd; minute += tickStep) {
      windowTicks.push(minute);
    }
  }
  const insetX = (minute: number) => insetLeft + ((minute - windowStart) / windowSpan) * insetTrack;

  return (
    <div className={cn("min-w-0", className)}>
      <div className="mb-1 flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="flex items-center gap-2 text-[14px] font-semibold text-ink">
          <Sun size={15} className="text-ochre" aria-hidden />
          Daylight and arrival windows
        </h3>
        <p className="text-[11.5px] text-muted">
          {conditions.date} · Asia/Singapore
          {conditions.moon_phase_name ? ` · ${conditions.moon_phase_name.replaceAll("_", " ")}` : ""}
        </p>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="block h-auto w-full"
        role="img"
        aria-label={`Daylight timeline. Sunrise ${formatTime(conditions.sunrise)}, sunset ${formatTime(conditions.sunset)}.${activeArrivals.length ? ` Arrival window ${formatMinutes(windowStart)} to ${formatMinutes(windowEnd)}.` : ""}`}
      >
        <defs>
          <clipPath id={`${id}-track`}>
            <rect x={left} y={y} width={track} height="18" rx="2" />
          </clipPath>
        </defs>
        <g clipPath={`url(#${id}-track)`}>
          {bands.map((item) => (
            <rect
              key={item.key}
              x={left + (item.start / 1440) * track}
              y={y}
              width={Math.max(1, ((item.end - item.start) / 1440) * track)}
              height="18"
              fill={item.colour}
              opacity={item.label === "Daylight" ? 0.9 : 0.82}
            >
              <title>{`${item.label}: ${Math.floor(item.start / 60)}:${String(item.start % 60).padStart(2, "0")}–${Math.floor(item.end / 60)}:${String(item.end % 60).padStart(2, "0")}`}</title>
            </rect>
          ))}
        </g>
        <rect x={left} y={y} width={track} height="18" rx="2" fill="none" stroke="var(--rule)" />
        {[0, 6, 12, 18, 24].map((hour) => (
          <g key={hour}>
            <line
              x1={left + (hour / 24) * track}
              x2={left + (hour / 24) * track}
              y1={y - 4}
              y2={y + 22}
              stroke={hour === 0 || hour === 24 ? "var(--rule-strong)" : "var(--surface)"}
              strokeWidth="1"
            />
            <text
              x={left + (hour / 24) * track}
              y={y + 34}
              textAnchor={hour === 0 ? "start" : hour === 24 ? "end" : "middle"}
              fontSize="9.5"
              fill="var(--muted)"
            >
              {String(hour).padStart(2, "0")}:00
            </text>
          </g>
        ))}
        {sunrise != null ? (
          <g>
            <line x1={left + (sunrise / 1440) * track} x2={left + (sunrise / 1440) * track} y1={y - 12} y2={y + 18} stroke="var(--ink)" strokeWidth="1" />
            <text
              x={left + (sunrise / 1440) * track}
              y={y - 17}
              textAnchor="start"
              fontSize="9.5"
              fontWeight="650"
              fill="var(--ink-soft)"
            >
              Sunrise {formatTime(conditions.sunrise)}
            </text>
          </g>
        ) : null}
        {sunset != null ? (
          <g>
            <line x1={left + (sunset / 1440) * track} x2={left + (sunset / 1440) * track} y1={y - 12} y2={y + 18} stroke="var(--ink)" strokeWidth="1" />
            <text
              x={left + (sunset / 1440) * track}
              y={y - 17}
              textAnchor="end"
              fontSize="9.5"
              fontWeight="650"
              fill="var(--ink-soft)"
            >
              Sunset {formatTime(conditions.sunset)}
            </text>
          </g>
        ) : null}
        {activeArrivals.length ? (
          <g>
            <rect
              x={left + (windowStart / 1440) * track}
              y={y - 2}
              width={Math.max(2, (windowSpan / 1440) * track)}
              height="22"
              fill="var(--ink)"
              opacity="0.14"
            >
              <title>{`Arrival window ${formatMinutes(windowStart)}–${formatMinutes(windowEnd)}`}</title>
            </rect>
            <line
              x1={left + (windowStart / 1440) * track}
              x2={left + (windowStart / 1440) * track}
              y1={y - 6}
              y2={y + 24}
              stroke="var(--ink)"
              strokeWidth="1"
              strokeDasharray="2 2"
            />
            <line
              x1={left + (windowEnd / 1440) * track}
              x2={left + (windowEnd / 1440) * track}
              y1={y - 6}
              y2={y + 24}
              stroke="var(--ink)"
              strokeWidth="1"
              strokeDasharray="2 2"
            />
          </g>
        ) : null}
      </svg>
      {activeArrivals.length ? (
        <div className="mt-1 border-t border-rule pt-1.5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <p className="text-[11px] font-semibold text-ink">Arrival window</p>
            <p className="data-num text-[10.5px] text-muted">
              {formatMinutes(windowStart)}–{formatMinutes(windowEnd)} · {activeArrivals.length} stops
            </p>
          </div>
          <svg
            viewBox={`0 0 ${W} 88`}
            className="mt-0.5 block h-auto w-full"
            role="img"
            aria-label={`Arrival window. ${activeArrivals
              .map((arrival) => `Stop ${arrival.sequence} at ${formatTime(arrival.time)}`)
              .join("; ")}. Times are planning estimates.`}
          >
            <defs>
              <clipPath id={`${id}-window`}>
                <rect x={insetLeft} y={insetY} width={insetTrack} height={insetHeight} rx="2" />
              </clipPath>
            </defs>
            <g clipPath={`url(#${id}-window)`}>
              {bands.map((item) => {
                const start = Math.max(item.start, windowStart);
                const end = Math.min(item.end, windowEnd);
                if (end <= start) return null;
                return (
                  <rect
                    key={`window-${item.key}`}
                    x={insetX(start)}
                    y={insetY}
                    width={Math.max(1, insetX(end) - insetX(start))}
                    height={insetHeight}
                    fill={item.colour}
                    opacity={item.label === "Daylight" ? 0.9 : 0.82}
                  />
                );
              })}
            </g>
            <rect x={insetLeft} y={insetY} width={insetTrack} height={insetHeight} rx="2" fill="none" stroke="var(--rule)" />
            {windowTicks.map((minute, index) => (
              <g key={`window-tick-${minute}`}>
                <line
                  x1={insetX(minute)}
                  x2={insetX(minute)}
                  y1={insetY - 4}
                  y2={insetY + insetHeight + 2}
                  stroke="var(--surface)"
                  strokeWidth="1"
                />
                <text
                  x={insetX(minute)}
                  y={insetY - 8}
                  textAnchor={index === 0 ? "start" : index === windowTicks.length - 1 ? "end" : "middle"}
                  fontSize="9"
                  fill="var(--muted)"
                >
                  {formatMinutes(minute)}
                </text>
              </g>
            ))}
            {activeArrivals.map((arrival) => {
              const px = insetX(arrival.minutes);
              return (
                <g key={`window-${arrival.sequence}-${arrival.time}`}>
                  <line
                    x1={px}
                    x2={px}
                    y1={insetY + insetHeight}
                    y2={insetY + insetHeight + 6}
                    stroke="var(--ink)"
                    strokeWidth="1"
                  />
                  <circle
                    cx={px}
                    cy={insetY + insetHeight + 15}
                    r="8"
                    fill="var(--surface)"
                    stroke="var(--ink)"
                    strokeWidth="1.6"
                  >
                    <title>{`${arrival.sequence}. ${arrival.label} · ${formatTime(arrival.time)}`}</title>
                  </circle>
                  <text
                    x={px}
                    y={insetY + insetHeight + 18}
                    textAnchor="middle"
                    fontSize="8"
                    fontWeight="700"
                    fill="var(--ink-soft)"
                    style={{ fontVariantNumeric: "tabular-nums" }}
                  >
                    {arrival.sequence}
                  </text>
                  <text
                    x={px}
                    y={insetY + insetHeight + 35}
                    textAnchor="middle"
                    fontSize="9"
                    fill="var(--muted)"
                    style={{ fontVariantNumeric: "tabular-nums" }}
                  >
                    {formatTime(arrival.time)}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      ) : null}
      <div className="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-[10.5px] text-muted">
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-3 rounded-[1px] bg-[var(--ochre)]" aria-hidden /> Golden hour
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-3 rounded-[1px] bg-[var(--bay)]" aria-hidden /> Blue hour
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-3 rounded-[1px] border border-rule bg-panel" aria-hidden /> Daylight
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2 w-3 rounded-[1px] bg-[var(--rail)]" aria-hidden /> Night
        </span>
        {conditions.moon_phase_name ? (
          <span className="flex items-center gap-1.5">
            <Moon size={11} aria-hidden /> {conditions.moon_phase_name.replaceAll("_", " ")}
          </span>
        ) : null}
      </div>
      {activeArrivals.length ? (
        <p className="mt-1.5 text-[11.5px] leading-snug text-muted">
          Numbered markers match the stop sequence below. Times are planning estimates; confirm access and weather.
        </p>
      ) : null}
      {conditions.limitations?.length ? (
        <details className="mt-1 text-[11px] text-muted">
          <summary className="cursor-pointer font-semibold text-ink-soft">Sun calculation limits</summary>
          <ul className="mt-1 list-disc space-y-0.5 pl-4">
            {conditions.limitations.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </details>
      ) : null}
    </div>
  );
}
