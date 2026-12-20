# Moderation and content review

RideScapes separates **editorial review**, **user reports**, **observation publication** and **ride safety**. They share a queue and an append-only audit trail, but they are not the same decision.

## Roles

| Role | Can do |
| --- | --- |
| Rider | Submit reports, observations, ride reports; appeal a decision about their own content |
| Ride leader | Host/lead rides, approve participants, complete leader checklist, report ride issues |
| Content editor | Create/review routes, heritage/nature/photo content; cannot resolve user reports |
| Moderator | Triage reports, verify/resolve/dismiss, moderate observations, rides, media and users, decide appeals |
| Administrator | All moderation powers, user role changes, imports, audit access; administrators cannot be moderated by non-admins |

Moderators must not moderate their own content or account. An appeal should be reviewed by a different moderator from the original decision; this is an operational rule that must be enforced by staffing, not yet by a database constraint.

## Report lifecycle

```mermaid
stateDiagram-v2
  [*] --> submitted
  submitted --> triaged
  submitted --> verified
  submitted --> dismissed
  triaged --> verified
  triaged --> resolved
  triaged --> dismissed
  verified --> resolved
  verified --> dismissed
  resolved --> appealed
  dismissed --> appealed
  appealed --> triaged
  appealed --> verified
  appealed --> resolved
  appealed --> dismissed
  resolved --> [*]
  dismissed --> [*]
```

- A report is always linked to a path section/route section/stop/POI/segment. The service resolves the spatial link and rejects unknown targets.
- `submitted` is private to the reporter and moderators. `is_public` alone does not publish it; a report must also be verified or resolved.
- Public serialization exposes only the approximate `public_location`, never reporter identity or exact coordinates.
- Every transition writes `report_status_history` and an `audit_events` row with actor and note.
- Resolving requires a resolution note (minimum 3 characters). Verification records `verification_status=verified`.
- Rejecting an invalid transition returns `409 invalid_report_transition` rather than silently coercing state.

## Moderation queue

`GET /api/v1/moderation/queue` (moderator/admin) combines:

1. Nature observations in `pending_review`.
2. Path reports in `submitted`, `triaged` or `appealed`.
3. Ride reports in `submitted`.
4. Media assets in `pending` scan state.
5. Moderation appeals in `submitted`.
6. Heritage stops in `in_review`.

Each item includes a kind, id, title, summary, status, timestamp and API link. Queue contents are private to staff.

## Actions

`POST /api/v1/moderation/actions` accepts a target type, target id, action, reason (≥5 chars) and optional notes. Valid actions depend on target:

| Target | Valid actions | Effect |
| --- | --- | --- |
| `nature_observation` | approve, reject, hide, restore | Approve publishes with approximate location; restricted categories cannot be approved. Reject/hide removes public state. |
| `report` | verify, resolve, dismiss, escalate | Uses the report state machine; records resolution note. |
| `social_ride` | hide, reject, ban, restore, warn | Hide/reject/ban set hidden and disable sharing; restore republishes; warn notifies. |
| `ride_report` | resolve, dismiss, verify | Sets resolved/dismissed, reviewer, timestamp and note. |
| `user` | suspend, ban, warn, restore, approve | Suspension/ban deactivates the account and revokes sessions; administrators need admin approval. |
| `media` | hide, reject, restore | Removes public access and sets private. |

Every action stores previous/new state and writes an audit event. The target owner receives an in-app notification where applicable.

## Observation publication

- Observations are private by default.
- Public publication requires `observation_publication` consent, a data-use acknowledgement, and an approximate location or public area label.
- Restricted categories are private-only and cannot be approved.
- Sensitive categories publish at 500 m precision; other public observations use 100 m.
- An approved observation becomes `is_public=true`; public serializers use only the approximate point.
- Editing an approved observation returns it to `pending_review` and unpublishes it until re-reviewed.
- Reports on observations create a moderation item and do not hide content automatically.

## Public-copy enforcement

`app/services/content_policy.py` rejects assurance claims before public copy is saved: “safe route”, “fully accessible”, “child-safe”, “well lit”, “lighting coverage”, “guaranteed safe”, “no risk”, “100% safe” and similar. Routes, stories and social ride descriptions/expecations/access notes are checked on create/update.

Use evidence-based wording instead:

- “73.1% of this route follows mapped cycling-path geometry.”
- “3 connecting sections require review before departure.”
- “Mapped-lamp proximity coverage is 18%; this does not establish illumination.”
- “Access notes are information, not a promise that the route is fully accessible.”

## Appeals

- A reporter can appeal a resolved/dismissed report (`POST /reports/{id}/appeal`); only the reporter may do so, and only in an appealable state.
- A target owner can appeal a moderation action (`POST /moderation/actions/{id}/appeal`).
- Appeals enter the queue. A moderator decides with `POST /moderation/appeals/{id}/decision` and a note. The original decision stands if upheld; otherwise the action is reversed as appropriate.
- The appeal decision is audited. The same moderator should not decide an appeal of their own action.

## Service levels for production

The demo has no staffing or SLA. Before launch, define and publish:

- Urgent safety report acknowledgement: target ≤4 hours.
- Harassment/abuse report triage: target ≤24 hours.
- Ordinary path/report triage: target ≤3 working days.
- Observation review: target ≤5 working days.
- Appeal decision: target ≤10 working days, independent reviewer.
- Data/export/deletion requests: within statutory timelines.

## Transparency and records

- Avoid publishing moderation details that could identify a reporter or a sensitive location.
- Publish aggregate counts and categories periodically; never publish private evidence.
- Retain audit events and status history for integrity, subject to the privacy retention policy.
- Do not edit audit rows. Corrections are new events.

## Tests

`backend/tests/api/test_moderation.py` covers report submission, queue visibility, verify/resolve, public approximation, appeal, audit and invalid transitions. `backend/tests/api/test_nature.py` covers consent, restricted categories, approval and approximate publication. `backend/tests/api/test_social.py` covers blocked joins and participant privacy.
