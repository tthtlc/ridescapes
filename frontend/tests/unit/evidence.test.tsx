import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EvidenceBadge, EvidenceLegend } from "@/components/evidence";
import { EVIDENCE, evidenceMeta, statusLabel } from "@/lib/evidence";

describe("evidence vocabulary", () => {
  it("shows both the category and review state without colour-only meaning", () => {
    render(<EvidenceBadge category="official_mapped" status="unverified" />);
    expect(screen.getByText("Official mapped geometry")).toBeInTheDocument();
    expect(screen.getByText("Requires review")).toBeInTheDocument();
  });

  it("falls back to an explicit unknown state", () => {
    const meta = evidenceMeta("not_a_real_category");
    expect(meta.key).toBe("unknown");
    expect(meta.description).toContain("Treat it as unknown");
    expect(statusLabel("not_a_real_status")).toBe("Unknown status");
  });

  it("keeps all six source categories distinct", () => {
    expect(Object.keys(EVIDENCE)).toHaveLength(6);
    render(<EvidenceLegend />);
    for (const meta of Object.values(EVIDENCE)) {
      expect(screen.getByText(meta.label)).toBeInTheDocument();
    }
    expect(screen.queryByText(/A mapped line is not a safety/)).not.toBeInTheDocument();
  });
});
