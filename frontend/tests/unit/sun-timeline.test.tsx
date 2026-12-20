import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SunTimeline } from "@/components/SunTimeline";
import type { SunConditions } from "@/lib/types";

const conditions: SunConditions = {
  available: true,
  date: "2026-12-06",
  sunrise: "2026-12-06T06:54:00+08:00",
  sunset: "2026-12-06T18:56:00+08:00",
  golden_hour_morning: { start: "2026-12-06T06:54:00+08:00", end: "2026-12-06T07:24:00+08:00" },
  golden_hour_evening: { start: "2026-12-06T18:26:00+08:00", end: "2026-12-06T18:56:00+08:00" },
  blue_hour_morning: { start: "2026-12-06T06:24:00+08:00", end: "2026-12-06T06:54:00+08:00" },
  blue_hour_evening: { start: "2026-12-06T18:56:00+08:00", end: "2026-12-06T19:26:00+08:00" },
  moon_phase_name: "waning_crescent",
  limitations: ["Astronomical calculation, not a local horizon."],
};

const arrivals = [
  { time: "2026-12-06T06:30:00+08:00", label: "Merlion Park", sequence: 1 },
  { time: "2026-12-06T06:51:00+08:00", label: "Esplanade", sequence: 2 },
  { time: "2026-12-06T07:13:00+08:00", label: "Helix Bridge", sequence: 3 },
  { time: "2026-12-06T07:37:00+08:00", label: "Gardens", sequence: 4 },
  { time: "2026-12-06T08:00:00+08:00", label: "Marina Barrage", sequence: 5 },
];

describe("SunTimeline", () => {
  it("separates the full-day band from a readable arrival window inset", () => {
    render(<SunTimeline conditions={conditions} arrivals={arrivals} />);
    expect(screen.getByText("Daylight and arrival windows")).toBeInTheDocument();
    expect(screen.getByText("Arrival window")).toBeInTheDocument();
    expect(screen.getByText(/5 stops/)).toBeInTheDocument();
    expect(screen.getByText(/Numbered markers match the stop sequence/)).toBeInTheDocument();
    expect(screen.getAllByText("06:30").length).toBeGreaterThan(0);
    expect(screen.getAllByText("08:00").length).toBeGreaterThan(0);

    const charts = screen.getAllByRole("img");
    expect(charts.length).toBeGreaterThanOrEqual(2);
    const arrivalChart = charts.find((chart) => chart.getAttribute("aria-label")?.startsWith("Arrival window"));
    expect(arrivalChart).toBeTruthy();
    expect(arrivalChart?.getAttribute("aria-label")).toContain("Stop 1 at 06:30");
    expect(arrivalChart?.getAttribute("aria-label")).toContain("Times are planning estimates");
  });

  it("states when sun conditions are unavailable", () => {
    render(<SunTimeline conditions={{ available: false, reason: "No provider." }} />);
    expect(screen.getByText(/Sun conditions unavailable/)).toBeInTheDocument();
    expect(screen.queryByText("Arrival window")).not.toBeInTheDocument();
  });

  it("keeps sun calculation limits discoverable", () => {
    render(<SunTimeline conditions={conditions} />);
    expect(screen.getByText("Sun calculation limits")).toBeInTheDocument();
  });
});
