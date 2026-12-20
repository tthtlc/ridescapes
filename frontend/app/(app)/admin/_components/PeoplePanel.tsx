"use client";

import { useState } from "react";
import type { FormEvent } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import type {
  AdminUserListItem,
  AdminUsersResponse,
  AdminUserState,
  UserRole,
} from "@/lib/types";
import { Button, ErrorNote, Input, Select, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

const PAGE_SIZE = 50;
const ROLE_OPTIONS: Array<{ value: UserRole; label: string }> = [
  { value: "rider", label: "Rider" },
  { value: "ride_leader", label: "Ride leader" },
  { value: "content_editor", label: "Content editor" },
  { value: "moderator", label: "Moderator" },
  { value: "admin", label: "Administrator" },
];
const STATE_OPTIONS: Array<{ value: AdminUserState; label: string }> = [
  { value: "all", label: "All accounts" },
  { value: "online", label: "Online now" },
  { value: "signed_in", label: "Signed in" },
  { value: "inactive", label: "Inactive" },
];

function stateChip(user: AdminUserListItem) {
  if (!user.is_active || user.deleted_at) return { label: "Inactive", className: "chip chip-ochre" };
  if (user.online) return { label: "Online", className: "chip chip-park" };
  if (user.signed_in) return { label: "Signed in", className: "chip chip-bay" };
  return { label: "Offline", className: "chip" };
}

export function PeoplePanel() {
  const [search, setSearch] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [role, setRole] = useState<"" | UserRole>("");
  const [state, setState] = useState<AdminUserState>("all");
  const [offset, setOffset] = useState(0);

  const usersQuery = useQuery({
    queryKey: ["admin-users", { q: appliedSearch, role, state, offset, limit: PAGE_SIZE }],
    queryFn: () => {
      const params = new URLSearchParams({
        limit: String(PAGE_SIZE),
        offset: String(offset),
        state,
      });
      if (appliedSearch) params.set("q", appliedSearch);
      if (role) params.set("role", role);
      return apiFetch<AdminUsersResponse>(`/api/v1/admin/users?${params.toString()}`);
    },
    placeholderData: keepPreviousData,
    refetchInterval: 30_000,
    staleTime: 15_000,
  });

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setAppliedSearch(search.trim());
    setOffset(0);
  }

  if (usersQuery.isLoading) return <Skeleton className="h-72 w-full" />;
  if (usersQuery.isError || !usersQuery.data) return <ErrorNote error={usersQuery.error} />;

  const data = usersQuery.data;
  const summary = [
    {
      label: `Online (${data.online_window_minutes} min)`,
      value: data.summary.online_now,
      note: "Authenticated API activity",
    },
    { label: "Signed in", value: data.summary.signed_in, note: "Valid refresh session" },
    { label: "Valid sessions", value: data.summary.valid_sessions, note: "One per active device" },
    { label: "Total users", value: data.summary.total_users, note: `${data.summary.active_users} active` },
  ];

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h1 className="page-title">People &amp; sessions</h1>
          <p className="mt-2 max-w-[76ch] text-[12px] leading-relaxed text-muted">
            Online means an authenticated API request in the last {data.online_window_minutes} minutes. A valid
            session can exist without recent activity and may remain until expiry if a browser closes without
            signing out.
          </p>
        </div>
        <p className="text-[10.5px] text-muted" aria-live="polite">
          Updated {formatDateTime(data.generated_at)}
        </p>
      </div>

      <dl className="metric-grid mt-4">
        {summary.map((item) => (
          <div key={item.label} className="metric-cell">
            <dt className="data-label">{item.label}</dt>
            <dd className="mt-1">
              <span className="data-num block text-[19px] font-semibold leading-none text-ink">{item.value}</span>
              <span className="mt-1 block text-[10.5px] leading-snug text-muted">{item.note}</span>
            </dd>
          </div>
        ))}
      </dl>
      <p className="mt-2 text-[10.5px] text-muted">Summary counts are global, not limited by the filters below.</p>

      <div className="mt-4 flex flex-wrap items-end gap-2 border border-rule bg-surface p-3">
        <form onSubmit={submitSearch} className="flex min-w-0 flex-1 flex-wrap items-end gap-2">
          <div className="min-w-[190px] flex-1">
            <label className="field-label" htmlFor="admin-user-search">
              Search
            </label>
            <Input
              id="admin-user-search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Name or email"
              autoComplete="off"
            />
          </div>
          <Button type="submit" size="sm" variant="secondary">
            Search
          </Button>
        </form>
        <div>
          <label className="field-label" htmlFor="admin-user-role">
            Role
          </label>
          <Select
            id="admin-user-role"
            value={role}
            onChange={(event) => {
              setRole(event.target.value as "" | UserRole);
              setOffset(0);
            }}
          >
            <option value="">All roles</option>
            {ROLE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
        </div>
        <div>
          <label className="field-label" htmlFor="admin-user-state">
            State
          </label>
          <Select
            id="admin-user-state"
            value={state}
            onChange={(event) => {
              setState(event.target.value as AdminUserState);
              setOffset(0);
            }}
          >
            {STATE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </Select>
        </div>
        <Button
          type="button"
          size="sm"
          variant="secondary"
          loading={usersQuery.isFetching}
          onClick={() => void usersQuery.refetch()}
        >
          Refresh
        </Button>
      </div>

      <div className="mt-4 overflow-x-auto border border-rule">
        <table className="w-full min-w-[980px] border-collapse text-left text-[12px]">
          <caption className="sr-only">Administrator view of accounts and valid sessions</caption>
          <thead className="bg-panel">
            <tr>
              <th scope="col" className="px-3 py-2 font-semibold">Person</th>
              <th scope="col" className="px-3 py-2 font-semibold">Role</th>
              <th scope="col" className="px-3 py-2 font-semibold">State</th>
              <th scope="col" className="px-3 py-2 text-right font-semibold">Sessions</th>
              <th scope="col" className="px-3 py-2 font-semibold">Last seen</th>
              <th scope="col" className="px-3 py-2 font-semibold">Last login</th>
              <th scope="col" className="px-3 py-2 font-semibold">Latest client</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((user) => {
              const chip = stateChip(user);
              return (
                <tr key={user.id} className="border-t border-rule align-top">
                  <td className="px-3 py-2">
                    <p className="font-semibold text-ink">{user.display_name}</p>
                    <p className="text-[10.5px] text-muted">{user.email}</p>
                  </td>
                  <td className="px-3 py-2 capitalize text-muted">{user.role.replaceAll("_", " ")}</td>
                  <td className="px-3 py-2">
                    <span className={cn(chip.className)}>{chip.label}</span>
                  </td>
                  <td className="data-num px-3 py-2 text-right">{user.active_sessions}</td>
                  <td className="px-3 py-2 text-[10.5px] text-muted">
                    {user.last_seen_at ? formatDateTime(user.last_seen_at) : "—"}
                  </td>
                  <td className="px-3 py-2 text-[10.5px] text-muted">
                    {user.last_login_at ? formatDateTime(user.last_login_at) : "—"}
                  </td>
                  <td className="max-w-[190px] px-3 py-2 text-[10.5px] text-muted">
                    <span
                      className="block truncate"
                      title={
                        user.latest_session_at
                          ? `Session issued ${formatDateTime(user.latest_session_at)}`
                          : undefined
                      }
                    >
                      {user.latest_client ?? "—"}
                    </span>
                  </td>
                </tr>
              );
            })}
            {!data.items.length ? (
              <tr>
                <td colSpan={7} className="px-3 py-6 text-[12px] text-muted">
                  No accounts match these filters.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-[11px] text-muted">
          Showing {data.items.length} of {data.total} matching accounts
          {usersQuery.isFetching ? " · refreshing…" : ""}
        </p>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="secondary"
            disabled={offset === 0}
            onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
          >
            Previous
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={offset + data.items.length >= data.total}
            onClick={() => setOffset(offset + PAGE_SIZE)}
          >
            Next
          </Button>
        </div>
      </div>

      <p className="mt-3 max-w-[80ch] text-[10.5px] leading-relaxed text-muted">
        No IP addresses, passwords or location history are shown. Client labels are derived from the user agent
        supplied at sign-in and are not a security signal. This view refreshes every 30 seconds.
      </p>
    </div>
  );
}
