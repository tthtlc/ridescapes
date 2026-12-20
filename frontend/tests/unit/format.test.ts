import { describe, expect, it } from "vitest";
import {
  formatBytes,
  formatDistance,
  formatDistanceShort,
  formatDurationRange,
  formatPace,
  initials,
  latLngFromPoint,
  pluralise,
  truncate,
} from "@/lib/format";

describe("formatting", () => {
  it("keeps unknown distances explicit", () => {
    expect(formatDistance(null)).toBe("Distance unknown");
    expect(formatDistanceShort(undefined)).toBe("—");
    expect(formatDistance(420)).toBe("420 m");
    expect(formatDistance(1051.4)).toBe("1.1 km");
    expect(formatDistance(12_400)).toBe("12 km");
  });

  it("does not turn a missing duration into zero", () => {
    expect(formatDurationRange(null, null)).toBe("Time not estimated");
    expect(formatDurationRange(23, null)).toBe("23 min");
    expect(formatDurationRange(23, 34)).toBe("23–34 min");
  });

  it("formats labels and counts", () => {
    expect(formatPace("conversational")).toBe("Conversational");
    expect(formatPace("unknown-value")).toBe("unknown-value");
    expect(pluralise(1, "place")).toBe("1 place");
    expect(pluralise(5, "place")).toBe("5 places");
    expect(initials("Chloe Ng")).toBe("CN");
    expect(truncate("A short note", 100)).toBe("A short note");
    expect(truncate("A longer note that is cut", 10)).toBe("A longer n…");
  });

  it("formats byte counts without inventing values", () => {
    expect(formatBytes(null)).toBe("—");
    expect(formatBytes(undefined)).toBe("—");
    expect(formatBytes(Number.NaN)).toBe("—");
    expect(formatBytes(Number.POSITIVE_INFINITY)).toBe("—");
    expect(formatBytes(-1)).toBe("—");
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(1023)).toBe("1023 B");
    expect(formatBytes(1024)).toBe("1.0 KB");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatBytes(1.5 * 1024 * 1024)).toBe("1.5 MB");
    expect(formatBytes(33 * 1024 * 1024)).toBe("33 MB");
  });

  it("converts GeoJSON positions to Leaflet order", () => {
    expect(latLngFromPoint({ coordinates: [103.8, 1.3] })).toEqual([1.3, 103.8]);
    expect(latLngFromPoint(undefined)).toEqual([1.29, 103.851]);
  });
});
