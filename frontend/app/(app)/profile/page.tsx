"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Bell,
  Download,
  Lock,
  MapPinOff,
  Shield,
  ShieldCheck,
  Trash2,
  UserRound,
} from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLocation } from "@/lib/location";
import { formatDate, formatDateTime } from "@/lib/format";
import type {
  BlockedUser,
  ConsentsResponse,
  Notification,
  Preferences,
  Report,
  User,
} from "@/lib/types";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Input, Notice, Select, Skeleton, Textarea } from "@/components/ui";

interface ConsentRecordView {
  id: string;
  consent_type: string;
  consent_version: string;
  granted: boolean;
  granted_at: string | null;
  revoked_at: string | null;
}

interface BlockedUserResponse {
  items: BlockedUser[];
  note: string;
}

interface NotificationResponse {
  items: Notification[];
  unread_count: number;
}

interface ReportsResponse {
  items: Report[];
}

export default function ProfilePage() {
  const { user, status, logout, reload } = useAuth();
  const { location, status: locationStatus, clear } = useLocation();
  const queryClient = useQueryClient();
  const meQuery = useQuery({
    queryKey: ["me"],
    queryFn: () => apiFetch<User>("/api/v1/me"),
    enabled: !!user,
  });
  const consentsQuery = useQuery({
    queryKey: ["my-consents"],
    queryFn: () => apiFetch<ConsentsResponse>("/api/v1/me/consents"),
    enabled: !!user,
  });
  const notificationsQuery = useQuery({
    queryKey: ["my-notifications"],
    queryFn: () => apiFetch<NotificationResponse>("/api/v1/me/notifications?limit=20"),
    enabled: !!user,
  });
  const blocksQuery = useQuery({
    queryKey: ["my-blocks"],
    queryFn: () => apiFetch<BlockedUserResponse>("/api/v1/me/blocks"),
    enabled: !!user,
  });
  const reportsQuery = useQuery({
    queryKey: ["my-reports"],
    queryFn: () => apiFetch<ReportsResponse>("/api/v1/reports?limit=10"),
    enabled: !!user,
  });
  const locationHistoryQuery = useQuery({
    queryKey: ["my-location-history"],
    queryFn: () => apiFetch<{ items: Array<{ id: string; recorded_at: string; lat: number; lng: number }>; retention_days: number }>("/api/v1/me/location-history?limit=5"),
    enabled: !!user,
  });
  const me = meQuery.data;
  const [profile, setProfile] = useState({
    display_name: "",
    bio: "",
    home_area: "",
    public_area: "",
    public_profile: false,
    languages: "en",
    cycling_experience: "",
    accessibility_notes: "",
    emergency_contact_name: "",
    emergency_contact_phone: "",
    emergency_contact_consent: false,
  });
  const [preferences, setPreferences] = useState<Preferences | null>(null);
  const [blockId, setBlockId] = useState("");
  const [deleteConfirm, setDeleteConfirm] = useState("");
  const [deleteReason, setDeleteReason] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const initialized = useRef(false);

  useEffect(() => {
    if (!me || initialized.current) return;
    initialized.current = true;
    setProfile({
      display_name: me.display_name ?? "",
      bio: me.profile?.bio ?? "",
      home_area: me.profile?.home_area ?? "",
      public_area: me.profile?.public_area ?? "",
      public_profile: me.profile?.public_profile ?? false,
      languages: (me.profile?.languages ?? ["en"]).join(", "),
      cycling_experience: me.profile?.cycling_experience ?? "",
      accessibility_notes: me.profile?.accessibility_notes ?? "",
      emergency_contact_name: me.profile?.emergency_contact_name ?? "",
      emergency_contact_phone: me.profile?.emergency_contact_phone ?? "",
      emergency_contact_consent: me.profile?.emergency_contact_consent ?? false,
    });
    if (me.preferences) setPreferences(me.preferences);
  }, [me]);

  const profileMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/me", {
        method: "PATCH",
        body: {
          display_name: profile.display_name,
          bio: profile.bio || null,
          home_area: profile.home_area || null,
          public_area: profile.public_area || null,
          public_profile: profile.public_profile,
          languages: profile.languages.split(",").map((item) => item.trim()).filter(Boolean),
          cycling_experience: profile.cycling_experience || null,
          accessibility_notes: profile.accessibility_notes || null,
          emergency_contact_name: profile.emergency_contact_name || null,
          emergency_contact_phone: profile.emergency_contact_phone || null,
          emergency_contact_consent: profile.emergency_contact_consent,
        },
      }),
    onSuccess: () => {
      setMessage("Profile saved.");
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["me"] });
      void reload();
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const preferencesMutation = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/me/preferences", {
        method: "PATCH",
        body: preferences,
      }),
    onSuccess: () => {
      setMessage("Preferences saved.");
      setError(null);
      void queryClient.invalidateQueries({ queryKey: ["me"] });
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const consentMutation = useMutation({
    mutationFn: ({ type, granted }: { type: string; granted: boolean }) =>
      apiFetch("/api/v1/me/consents", {
        method: "POST",
        body: { consent_type: type, granted, consent_version: "2026-11-01" },
      }),
    onSuccess: () => {
      setMessage("Consent record updated.");
      void queryClient.invalidateQueries({ queryKey: ["my-consents"] });
      void queryClient.invalidateQueries({ queryKey: ["me"] });
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const blockMutation = useMutation({
    mutationFn: (blockedId: string) =>
      apiFetch("/api/v1/me/blocks", { method: "POST", body: { user_id: blockedId } }),
    onSuccess: () => {
      setBlockId("");
      setMessage("User blocked.");
      void queryClient.invalidateQueries({ queryKey: ["my-blocks"] });
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const unblockMutation = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/me/blocks/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      setMessage("Block removed.");
      void queryClient.invalidateQueries({ queryKey: ["my-blocks"] });
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const deleteLocationHistory = useMutation({
    mutationFn: () => apiFetch("/api/v1/me/location-history", { method: "DELETE" }),
    onSuccess: () => {
      setMessage("Location history deleted.");
      void queryClient.invalidateQueries({ queryKey: ["my-location-history"] });
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const deleteAccount = useMutation({
    mutationFn: () =>
      apiFetch("/api/v1/me/deletion-request", {
        method: "POST",
        body: { confirmation: deleteConfirm, reason: deleteReason || undefined },
      }),
    onSuccess: async () => {
      await logout();
      window.location.href = "/";
    },
    onError: (err) => setError(errorMessage(err)),
  });
  const markRead = useMutation({
    mutationFn: (id: string) => apiFetch(`/api/v1/me/notifications/${id}/read`, { method: "PATCH" }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["my-notifications"] }),
  });

  const downloadExport = async () => {
    setError(null);
    try {
      const data = await apiFetch<unknown>("/api/v1/me/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "ridescapes-export.json";
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  if (status === "loading") return <Skeleton className="h-72 w-full" />;
  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Profile and privacy</h1>
        <p className="mt-3 text-[14px] text-ink-soft">Sign in to manage your profile, consents and data rights.</p>
        <ButtonLink href="/login" className="mt-4">Sign in</ButtonLink>
      </div>
    );
  }
  if (!me || !preferences) {
    return <Skeleton className="h-72 w-full" />;
  }

  const consentByType = new Map(consentsQuery.data?.active.map((item) => [item.consent_type, item]) ?? []);

  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h1 className="page-title mt-1">{me.display_name}</h1>
          <p className="mt-2 max-w-[68ch] text-[13.5px] leading-relaxed text-ink-soft">
            Keep your public profile approximate, manage consents separately from profile data, and use the data-rights
            controls below. Nothing here changes a route's evidence or a ride's privacy rules.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <span className="chip">{user.role.replaceAll("_", " ")}</span>
            <span className="chip">{me.email}</span>
            <ButtonLink href="/leader" size="sm" variant="secondary">
              <Shield size={13} aria-hidden /> Leader console
            </ButtonLink>
          </div>
        </div>
        <aside className="border border-rule bg-surface p-4">
          <p className="text-[12.5px] font-semibold">Location status</p>
          <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
            {location ? `${location.label} · ±${Math.round(location.accuracy_m ?? 0)} m` : "Off. RideScapes asks only when a screen needs it."}
          </p>
          <p className="mt-1 text-[10.5px] leading-snug text-muted">
            No background browser tracking. Precise requests are explicit. Session use only.
          </p>
          {location ? (
            <Button size="sm" variant="secondary" className="mt-2" onClick={clear}>
              <MapPinOff size={13} aria-hidden /> Clear location
            </Button>
          ) : null}
        </aside>
      </div>

      {message ? <Notice tone="success" className="my-4">{message}</Notice> : null}
      {error ? <Notice tone="error" className="my-4">{error}</Notice> : null}

      <div className="grid gap-5 py-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 space-y-5">
          <section className="border border-rule bg-surface p-4">
            <h2 className="text-[15px] font-semibold">Profile</h2>
            <p className="mt-0.5 text-[11.5px] text-muted">Areas are approximate. Do not enter a street address or block number.</p>
            <form
              className="mt-3 grid gap-3 sm:grid-cols-2"
              onSubmit={(event) => {
                event.preventDefault();
                profileMutation.mutate();
              }}
            >
              <Field label="Display name" htmlFor="profile-name">
                <Input id="profile-name" value={profile.display_name} onChange={(event) => setProfile({ ...profile, display_name: event.target.value })} minLength={2} maxLength={60} required />
              </Field>
              <Field label="Cycling experience" htmlFor="profile-experience">
                <Input id="profile-experience" value={profile.cycling_experience} onChange={(event) => setProfile({ ...profile, cycling_experience: event.target.value })} maxLength={80} placeholder="e.g. returning rider" />
              </Field>
              <Field label="Bio" htmlFor="profile-bio" className="sm:col-span-2">
                <Textarea id="profile-bio" value={profile.bio} onChange={(event) => setProfile({ ...profile, bio: event.target.value })} maxLength={1000} />
              </Field>
              <Field label="Home area (private)" htmlFor="profile-home" hint="Approximate neighbourhood only.">
                <Input id="profile-home" value={profile.home_area} onChange={(event) => setProfile({ ...profile, home_area: event.target.value })} maxLength={120} />
              </Field>
              <Field label="Public area" htmlFor="profile-public-area" hint="Shown only when your public profile consent is active.">
                <Input id="profile-public-area" value={profile.public_area} onChange={(event) => setProfile({ ...profile, public_area: event.target.value })} maxLength={120} />
              </Field>
              <Field label="Languages" htmlFor="profile-languages" hint="Comma separated.">
                <Input id="profile-languages" value={profile.languages} onChange={(event) => setProfile({ ...profile, languages: event.target.value })} />
              </Field>
              <Field label="Accessibility notes" htmlFor="profile-access" hint="Private; use the social ride form to share what a leader needs.">
                <Input id="profile-access" value={profile.accessibility_notes} onChange={(event) => setProfile({ ...profile, accessibility_notes: event.target.value })} maxLength={1000} />
              </Field>
              <div className="sm:col-span-2">
                <Checkbox
                  label="Show an approximate public profile"
                  description="Requires the public_profile consent. Name and public area only; never email or home area."
                  checked={profile.public_profile}
                  onChange={(event) => setProfile({ ...profile, public_profile: event.target.checked })}
                />
              </div>
              <div className="sm:col-span-2 border-t border-rule pt-3">
                <p className="text-[12px] font-semibold text-ink">Emergency contact (optional, private)</p>
                <p className="mt-0.5 text-[10.5px] leading-snug text-muted">
                  Stored with your profile, but not exposed by any public endpoint. A ride leader may ask you to share
                  it separately with explicit consent.
                </p>
                <div className="mt-2 grid gap-2 sm:grid-cols-2">
                  <Field label="Contact name" htmlFor="profile-emergency-name">
                    <Input id="profile-emergency-name" value={profile.emergency_contact_name} onChange={(event) => setProfile({ ...profile, emergency_contact_name: event.target.value })} maxLength={120} />
                  </Field>
                  <Field label="Contact phone" htmlFor="profile-emergency-phone">
                    <Input id="profile-emergency-phone" value={profile.emergency_contact_phone} onChange={(event) => setProfile({ ...profile, emergency_contact_phone: event.target.value })} maxLength={40} />
                  </Field>
                </div>
                <Checkbox
                  label="I consent to this emergency contact being used for a ride I join"
                  checked={profile.emergency_contact_consent}
                  onChange={(event) => setProfile({ ...profile, emergency_contact_consent: event.target.checked })}
                />
              </div>
              <div className="sm:col-span-2 flex items-center gap-2 border-t border-rule pt-3">
                <Button type="submit" size="sm" loading={profileMutation.isPending}>Save profile</Button>
              </div>
            </form>
          </section>

          <section className="border border-rule bg-surface p-4">
            <h2 className="text-[15px] font-semibold">Rider preferences</h2>
            <p className="mt-0.5 text-[11.5px] text-muted">Used for explainable social-ride matching. Speed is not a public ranking metric.</p>
            <form
              className="mt-3 grid gap-3 sm:grid-cols-2"
              onSubmit={(event) => {
                event.preventDefault();
                preferencesMutation.mutate();
              }}
            >
              <Field label="Pace preference" htmlFor="pref-pace">
                <Select id="pref-pace" value={preferences.pace_preference} onChange={(event) => setPreferences({ ...preferences, pace_preference: event.target.value })}>
                  <option value="relaxed">Relaxed</option>
                  <option value="conversational">Conversational</option>
                  <option value="steady">Steady</option>
                </Select>
              </Field>
              <Field label="Experience level" htmlFor="pref-experience">
                <Select id="pref-experience" value={preferences.experience_level} onChange={(event) => setPreferences({ ...preferences, experience_level: event.target.value })}>
                  <option value="new">New to group rides</option>
                  <option value="returning">Returning</option>
                  <option value="experienced">Experienced</option>
                </Select>
              </Field>
              <Field label="Minimum distance (km)" htmlFor="pref-min">
                <Input id="pref-min" type="number" min={0} max={300} value={preferences.distance_min_km ?? ""} onChange={(event) => setPreferences({ ...preferences, distance_min_km: event.target.value === "" ? null : Number(event.target.value) })} />
              </Field>
              <Field label="Maximum distance (km)" htmlFor="pref-max">
                <Input id="pref-max" type="number" min={0} max={300} value={preferences.distance_max_km ?? ""} onChange={(event) => setPreferences({ ...preferences, distance_max_km: event.target.value === "" ? null : Number(event.target.value) })} />
              </Field>
              <Field label="Break frequency (min)" htmlFor="pref-break">
                <Input id="pref-break" type="number" min={5} max={240} value={preferences.break_frequency_minutes ?? ""} onChange={(event) => setPreferences({ ...preferences, break_frequency_minutes: event.target.value === "" ? null : Number(event.target.value) })} />
              </Field>
              <Field label="Group size preference" htmlFor="pref-group">
                <Select id="pref-group" value={preferences.group_size_preference} onChange={(event) => setPreferences({ ...preferences, group_size_preference: event.target.value })}>
                  <option value="solo">Solo</option>
                  <option value="small">Small (up to 6)</option>
                  <option value="medium">Medium (7–12)</option>
                  <option value="large">Large</option>
                </Select>
              </Field>
              <Field label="Interests" htmlFor="pref-interests" className="sm:col-span-2" hint="Comma separated, e.g. parks, birds, heritage.">
                <Input id="pref-interests" value={(preferences.interests ?? []).join(", ")} onChange={(event) => setPreferences({ ...preferences, interests: event.target.value.split(",").map((item) => item.trim()).filter(Boolean) })} />
              </Field>
              <Field label="Accessibility needs" htmlFor="pref-access" className="sm:col-span-2" hint="Comma separated; kept private and used to explain matches.">
                <Input id="pref-access" value={(preferences.accessibility_needs ?? []).join(", ")} onChange={(event) => setPreferences({ ...preferences, accessibility_needs: event.target.value.split(",").map((item) => item.trim()).filter(Boolean) })} />
              </Field>
              <div className="sm:col-span-2">
                <Checkbox label="Prefer beginner-friendly rides" checked={preferences.beginner_friendly} onChange={(event) => setPreferences({ ...preferences, beginner_friendly: event.target.checked })} />
                <Checkbox label="Prefer no-drop rides" checked={preferences.no_drop} onChange={(event) => setPreferences({ ...preferences, no_drop: event.target.checked })} />
                <Checkbox label="Avoid steep climbs where possible" description="Applied to routing only when a local DEM is configured." checked={preferences.avoid_steep_climbs} onChange={(event) => setPreferences({ ...preferences, avoid_steep_climbs: event.target.checked })} />
              </div>
              <div className="sm:col-span-2 border-t border-rule pt-3">
                <Button type="submit" size="sm" loading={preferencesMutation.isPending}>Save preferences</Button>
              </div>
            </form>
          </section>
        </div>

        <aside className="space-y-4">
          <section className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <ShieldCheck size={15} className="text-park" aria-hidden /> Consents
            </h2>
            <p className="mt-1 text-[10.5px] leading-snug text-muted">
              Separate records with grant/revoke history. Public profile and observation publication require active
              consent.
            </p>
            <div className="mt-2 space-y-2">
              {(consentsQuery.data?.available_consents ?? []).map((available) => {
                const active = consentByType.get(available.consent_type);
                return (
                  <div key={available.consent_type} className="border-t border-rule pt-2 first:border-t-0 first:pt-0">
                    <p className="text-[11.5px] font-semibold text-ink capitalize">
                      {available.consent_type.replaceAll("_", " ")}
                    </p>
                    <p className="mt-0.5 text-[10.5px] leading-snug text-muted">{available.description}</p>
                    <Button
                      size="sm"
                      variant={active?.granted ? "secondary" : "ghost"}
                      className="mt-1"
                      loading={consentMutation.isPending}
                      onClick={() => consentMutation.mutate({ type: available.consent_type, granted: !active?.granted })}
                    >
                      {active?.granted ? "Revoke" : "Grant"}
                    </Button>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Bell size={15} aria-hidden /> Notifications
            </h2>
            <div className="mt-2 max-h-[220px] space-y-1.5 overflow-auto">
              {notificationsQuery.data?.items.map((notification) => (
                <div key={notification.id} className="border-t border-rule pt-1.5 first:border-t-0 first:pt-0">
                  <p className="text-[11.5px] font-semibold text-ink">{notification.title}</p>
                  <p className="text-[10.5px] leading-snug text-muted">{notification.body}</p>
                  <div className="mt-0.5 flex items-center justify-between">
                    <span className="text-[9.5px] text-muted">{formatDateTime(notification.created_at)}</span>
                    {!notification.read_at ? (
                      <button type="button" className="text-[9.5px] font-semibold text-ink-soft underline underline-offset-2" onClick={() => markRead.mutate(notification.id)}>
                        Mark read
                      </button>
                    ) : null}
                  </div>
                </div>
              ))}
              {!notificationsQuery.isLoading && !notificationsQuery.data?.items.length ? (
                <p className="text-[11px] text-muted">No notifications yet.</p>
              ) : null}
            </div>
          </section>

          <section className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <UserRound size={15} aria-hidden /> Blocked users
            </h2>
            <div className="mt-2 space-y-1.5">
              {blocksQuery.data?.items.map((block) => (
                <div key={block.id} className="flex items-center justify-between gap-2 border-t border-rule pt-1.5 first:border-t-0 first:pt-0">
                  <span className="text-[11.5px] font-medium">{block.display_name ?? block.blocked_user_id.slice(0, 8)}</span>
                  <button type="button" className="text-[10px] font-semibold text-danger underline underline-offset-2" onClick={() => unblockMutation.mutate(block.id)}>
                    Unblock
                  </button>
                </div>
              ))}
              {!blocksQuery.isLoading && !blocksQuery.data?.items.length ? <p className="text-[11px] text-muted">No blocked users.</p> : null}
            </div>
            <form
              className="mt-2 flex gap-1.5 border-t border-rule pt-2"
              onSubmit={(event) => {
                event.preventDefault();
                if (blockId.trim()) blockMutation.mutate(blockId.trim());
              }}
            >
              <Input aria-label="User ID to block" placeholder="User ID" value={blockId} onChange={(event) => setBlockId(event.target.value)} className="min-h-[34px] px-2 py-1 text-[11px]" />
              <Button type="submit" size="sm" variant="secondary" loading={blockMutation.isPending}>Block</Button>
            </form>
            <p className="mt-1 text-[9.5px] leading-snug text-muted">Blocked users cannot message you, join your rides or appear in your matches.</p>
          </section>

          <section className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Lock size={15} aria-hidden /> Data rights
            </h2>
            <div className="mt-2 grid gap-2">
              <Button size="sm" variant="secondary" onClick={() => void downloadExport()}>
                <Download size={13} aria-hidden /> Export my data
              </Button>
              <Button size="sm" variant="secondary" loading={deleteLocationHistory.isPending} onClick={() => deleteLocationHistory.mutate()}>
                <Trash2 size={13} aria-hidden /> Delete location history
              </Button>
            </div>
            <p className="mt-2 text-[10.5px] leading-snug text-muted">
              Retention: location traces are kept for {locationHistoryQuery.data?.retention_days ?? 30} days. The export
              excludes other participants&apos; private messages and precise locations.
            </p>
            {locationHistoryQuery.data?.items.length ? (
              <p className="mt-1 text-[10px] text-muted">{locationHistoryQuery.data.items.length} recent location record{locationHistoryQuery.data.items.length === 1 ? "" : "s"} visible to you only.</p>
            ) : null}
          </section>

          <section className="border border-rule bg-surface p-4">
            <h2 className="text-[14px] font-semibold text-danger">Delete account</h2>
            <p className="mt-1 text-[10.5px] leading-snug text-muted">
              This deactivates the account, removes personal profile data and hides your observations and itineraries.
              Moderation and safety records are retained in restricted audit logs. This cannot be undone.
            </p>
            <Field label='Type "DELETE" to confirm' htmlFor="delete-confirm" className="mt-2">
              <Input id="delete-confirm" value={deleteConfirm} onChange={(event) => setDeleteConfirm(event.target.value)} />
            </Field>
            <Field label="Reason (optional)" htmlFor="delete-reason" className="mt-1">
              <Input id="delete-reason" value={deleteReason} onChange={(event) => setDeleteReason(event.target.value)} maxLength={1000} />
            </Field>
            <Button
              size="sm"
              variant="danger"
              className="mt-2"
              loading={deleteAccount.isPending}
              disabled={deleteConfirm.trim().toUpperCase() !== "DELETE"}
              onClick={() => deleteAccount.mutate()}
            >
              <Trash2 size={13} aria-hidden /> Delete account
            </Button>
          </section>

          <section className="border border-rule bg-surface p-4">
            <h2 className="text-[14px] font-semibold">Your reports</h2>
            <div className="mt-2 space-y-1.5">
              {reportsQuery.data?.items.map((report) => (
                <div key={report.id} className="border-t border-rule pt-1.5 first:border-t-0 first:pt-0">
                  <p className="text-[10.5px] font-semibold text-ink-soft">{report.target_type.replaceAll("_", " ")} · {report.status}</p>
                  <p className="text-[10px] leading-snug text-muted">{report.description}</p>
                  <p className="text-[9.5px] text-muted">{formatDate(report.created_at)}</p>
                </div>
              ))}
              {!reportsQuery.isLoading && !reportsQuery.data?.items.length ? <p className="text-[11px] text-muted">No reports filed.</p> : null}
            </div>
            <Link href="/explore" className="mt-2 inline-block link-underline text-[10.5px] font-semibold text-ink-soft">
              Report a path issue from a route page
            </Link>
          </section>
        </aside>
      </div>
    </div>
  );
}

