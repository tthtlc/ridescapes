# Privacy policy outline

This is a product-policy outline for the RideScapes demo, not legal advice. A production launch needs review against Singapore's PDPA and any other applicable law, plus a named data-protection contact.

## Principles

1. **Approximate in public, precise only with consent.** Public surfaces never show a rider's precise home, workplace, school or live location.
2. **Separate consent from profile data.** Consent is an append-only record with version, timestamp and context. Revocation does not erase history.
3. **Collect only what the feature needs.** No continuous browser tracking. Precise browser location is requested only for a specific screen and can be denied without losing the rest of the product.
4. **Sensitive wildlife is protected.** Restricted categories are private-only; sensitive categories publish at 500 m precision; all public observations are grid-snapped.
5. **Make deletion real.** Location history can be deleted immediately; account deletion is a recorded request with a clear process.

## Data inventory

| Data | Why | Default visibility | Retention |
| --- | --- | --- | --- |
| Email, display name, password hash | Account, authentication, leader contact | Private; display name may be public with consent | Account lifetime |
| Home area / public area | Ride matching and approximate profile | Home private; public area only with `public_profile` consent | Account lifetime |
| Profile bio, experience, languages, access notes | Matching and inclusion | Private unless public profile consent | Account lifetime |
| Emergency contact | Ride leader safety workflow | Private; shared only with explicit per-ride consent | Account lifetime or user deletion |
| Saved places (name, note, coordinates, source feature) | Reuse map points as route-planner endpoints | Private to the account; never on the public map or social rides | Account lifetime or user deletion |
| Consents | Prove grant/revoke state | Private; user-visible | Account lifetime plus audit needs |
| Refresh tokens / sessions | Keep users signed in | Private, hashed | Token expiry/revocation |
| Last authenticated-request timestamp | Administrator activity view ("online in the last 5 minutes") | Administrators only; no location or IP | Latest timestamp only, overwritten on later activity |
| Precise location while using a screen | Map centring, ride proximity | Not stored by browser by default | Request-scoped |
| Foreground ride location history | Optional Android ride feature | Owner/moderators only | 30 days default; user-deletable |
| Social location share | Let approved participants see each other | Approved participants only; expires ≤12 h | Until expiry/disable |
| Social ride request message | Host/leader decision | Host, leader, requester | Ride lifetime + moderation needs |
| Private ride chat | Coordination | Approved participants, moderators for reports | Ride lifetime + safety/audit needs |
| Nature observation note/photo | Personal log and optional publication | Private until approved; public version uses approximate point | Account lifetime; public version until removed |
| Reports | Safety/path issue triage | Reporter and moderators; public version only after verification/resolution and with approximate point | Moderation/audit retention |
| Heritage progress | Stop-gated audio unlock | Owner and moderators | Unlock window; aggregate audit |
| Audit events | Security and moderation integrity | Administrators | Defined audit retention |
| Media | Stories, observations, profile/photo uploads | Per asset access policy | Account/content lifetime |
| Diagnostics/analytics | Reliability | Opt-in consent; no location content | Short, aggregated |

## Public vs private fields

**Never public:** email, password hash, home area, emergency contact, precise location for any observation, live social location, exact meeting point before approval, reporter identity, pending join requests, consent records, tokens, raw IP (only a keyed hash may be retained for abuse detection).

**Public with controls:** display name/public area (public-profile consent), published observations (moderated, approximate), published photo routes (curator attestation), ride cards (approximate meet area), resolved/verified reports (approximate point).

## Consent model

Consent types include `location_precise`, `location_history_recording`, `notifications`, `public_profile`, `observation_publication`, `social_location_sharing`, `diagnostics` and `marketing`. The API records version, timestamp, context and revocation. Features call `require_consent`; absence returns `403 consent_required` rather than silently using a default.

Precise social sharing requires both `social_location_sharing` and `location_precise`. Observation publication requires `observation_publication` plus an explicit data-use acknowledgement. Withdrawing consent stops future use; previously published content may need moderation/removal.

## Location handling

- Browser location is requested on demand, with a clear purpose and a coarse default for public map context.
- The web client does not write a continuous trace. The Android foreground service is documented separately and runs only with a visible notification and `FOREGROUND_SERVICE_LOCATION`.
- Public social maps use a 500 m grid-snapped meet area. Exact meeting point is released only after approval.
- Nature observations store exact and approximate points separately. Public serialization selects only the approximate point. Sensitive categories use 500 m precision; restricted categories cannot be published.
- Heritage unlock uses the rider's self-reported stop and an on-site proximity check; it does not claim to verify that the device is stationary.

## Sharing with processors

A production deployment may use: a hosting provider, managed PostGIS, Redis, object storage, email/push delivery, error monitoring (Sentry) and map-tile/geocoding/weather/elevation providers. Each needs a data-processing agreement, region review and minimisation. Do not send precise location, notes or personal data to providers that only need a coarse coordinate or a place string.

## User rights and controls

- **Access/export:** `GET /api/v1/me/export` returns the user's profile, preferences, consents, observations, rides and related records.
- **Correction:** profile and preference fields are editable. Heritage/nature content edits return public observations to moderation.
- **Deletion:** `POST /api/v1/me/deletion-request` records the request; location history has an immediate delete endpoint.
- **Consent withdrawal:** `POST /api/v1/me/consents` with `granted: false`.
- **Blocking:** `POST /api/v1/me/blocks`; blocks are enforced in matching, joins and visibility.
- **Location sharing stop:** `DELETE /api/v1/social/rides/{ride_id}/location-share` disables immediately.

## Retention and deletion

Default retention is 30 days for location history, 12 hours maximum for a social share, and account/content lifetime for profile and published content. Audit events and moderation records have a separate integrity-based retention. Soft-deleted content is excluded from public queries but may remain for moderation/audit. A deletion request must define hard-deletion timelines, backup expiry and legal-hold exceptions.

## Children and vulnerable users

The demo is intended for adults and older teenagers with account-holder consent. It does not knowingly collect children's data. Public profiles should be off by default for minors. Emergency contacts must never be posted in group chat.

## Security and breach response

Passwords use Argon2; refresh tokens are hashed and rotated with family reuse detection; access tokens are short-lived; cookies are httpOnly/SameSite with CSRF protection; uploads are validated and stripped of EXIF; heritage audio requires a short-lived stop unlock. A breach runbook must cover containment, provider notification, user notification and regulatory reporting. See [SECURITY.md](SECURITY.md).

## Open items before launch

- Name the data-protection officer and publish a contact channel.
- Confirm PDPA consent/notification wording and retention schedules with counsel.
- Publish a processor/sub-processor list and cross-border transfer position.
- Define age policy and parental consent.
- Add a public transparency report for moderation and government requests.
