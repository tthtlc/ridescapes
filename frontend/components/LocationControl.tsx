"use client";

import { useState } from "react";
import { Crosshair, LocateFixed, MapPin, ShieldCheck, X } from "lucide-react";
import { useLocation } from "@/lib/location";
import { Button, Input } from "@/components/ui";

export function LocationControl({ compact = false }: { compact?: boolean }) {
  const { location, status, requestCoarse, requestPrecise, clear, setManual, notice } = useLocation();
  const [manualLat, setManualLat] = useState("1.2848");
  const [manualLng, setManualLng] = useState("103.8322");
  const [busy, setBusy] = useState<"coarse" | "precise" | null>(null);

  const label =
    status === "coarse"
      ? "Approximate location on"
      : status === "precise"
        ? "Precise location on"
        : status === "manual"
          ? "Manual area selected"
          : status === "denied"
            ? "Location denied"
            : status === "off"
              ? "Location off"
              : "Location unavailable";

  return (
    <details className="group relative z-50">
      <summary
        className="flex min-h-[32px] cursor-pointer list-none items-center gap-1.5 rounded-[2px] px-1.5 text-[11.5px] font-semibold text-ink-soft hover:bg-panel [&::-webkit-details-marker]:hidden"
        aria-label={`${label}. Open location settings`}
      >
        <span
          className="service-dot"
          data-state={status === "off" ? "off" : status === "denied" || status === "error" ? "degraded" : undefined}
          aria-hidden
        />
        <LocateFixed size={13} aria-hidden />
        <span className={compact ? "max-w-[8.5rem] truncate" : ""}>{label}</span>
      </summary>
      <div className="absolute left-0 z-50 mt-2 w-[min(92vw,360px)] rounded-[3px] border border-rule bg-surface p-4 shadow-[var(--shadow-soft)]">
        <p className="text-[13px] font-semibold text-ink">Your location</p>
        <p className="mt-1 text-[12px] leading-snug text-muted">{notice}</p>
        {location ? (
          <div className="mt-3 border border-rule bg-panel/60 px-2.5 py-2 text-[12px] text-ink-soft">
            <p className="font-semibold">
              {location.label}
              {location.accuracy_m ? ` · ±${Math.round(location.accuracy_m)} m` : ""}
            </p>
            <p className="data-num mt-0.5 text-muted">
              {location.lat.toFixed(5)}, {location.lng.toFixed(5)}
            </p>
          </div>
        ) : null}
        <div className="mt-3 grid gap-2">
          <Button
            size="sm"
            variant="secondary"
            loading={busy === "coarse"}
            onClick={async () => {
              setBusy("coarse");
              await requestCoarse();
              setBusy(null);
            }}
          >
            <MapPin size={14} aria-hidden />
            Use approximate location
          </Button>
          <Button
            size="sm"
            variant="secondary"
            loading={busy === "precise"}
            onClick={async () => {
              setBusy("precise");
              await requestPrecise();
              setBusy(null);
            }}
          >
            <Crosshair size={14} aria-hidden />
            Use precise location for this action
          </Button>
          {location ? (
            <Button size="sm" variant="ghost" onClick={clear}>
              <X size={14} aria-hidden />
              Clear location
            </Button>
          ) : null}
        </div>
        <form
          className="mt-3 border-t border-rule pt-3"
          onSubmit={(event) => {
            event.preventDefault();
            const lat = Number(manualLat);
            const lng = Number(manualLng);
            if (Number.isFinite(lat) && Number.isFinite(lng)) {
              setManual(lat, lng);
            }
          }}
        >
          <p className="text-[12px] font-semibold text-ink">Or select an area manually</p>
          <div className="mt-2 grid grid-cols-2 gap-2">
            <label className="text-[11px] font-medium text-muted">
              Latitude
              <Input
                className="mt-1 min-h-[36px] px-2 py-1 text-[12px]"
                inputMode="decimal"
                value={manualLat}
                onChange={(event) => setManualLat(event.target.value)}
                aria-label="Manual latitude"
              />
            </label>
            <label className="text-[11px] font-medium text-muted">
              Longitude
              <Input
                className="mt-1 min-h-[36px] px-2 py-1 text-[12px]"
                inputMode="decimal"
                value={manualLng}
                onChange={(event) => setManualLng(event.target.value)}
                aria-label="Manual longitude"
              />
            </label>
          </div>
          <Button size="sm" variant="secondary" className="mt-2 w-full" type="submit">
            Use this area
          </Button>
        </form>
        <p className="mt-3 flex items-start gap-1.5 border-t border-rule pt-2 text-[11px] leading-snug text-muted">
          <ShieldCheck size={13} className="mt-0.5 flex-none" aria-hidden />
          No continuous browser tracking. Precise location is requested only for a feature that needs it. Public
          views never show your exact position.
        </p>
      </div>
    </details>
  );
}
