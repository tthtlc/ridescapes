# RideScapes design system

**Direction:** a Singapore transit-information system for bicycles. Evidence reads like a line diagram, not a card grid. The interface is calm, precise and civic; it never sells assurance.

This document describes the shipped web build, not an aspiration. Tokens, components and patterns below exist in `frontend/app/globals.css`, `frontend/tailwind.config.ts` and `frontend/components/`.

## Why this direction

Riders review a route before leaving, often in bright daylight, then put the phone away. The job is comparison and confidence: what is known, what is observed, what is estimated, what still needs review, and what to do next. A dashboard of equal floating cards would flatten that hierarchy. A line diagram makes the route the object of attention and lets evidence attach to sections, stops and sources.

The visual world borrows from civic wayfinding: porcelain grounds, deep rail-ink type, 1 px rules, visible measurement ticks, and four line colours. It refuses decorative leaves, gradient hero cards and “adventure” imagery.

## Tokens

Defined on `:root` and redefined under `prefers-color-scheme: dark`.

| Token | Light | Dark | Use |
| --- | --- | --- | --- |
| `--ground` | `#edf1ec` | `#0e1614` | Page ground |
| `--surface` | `#f7f9f4` | `#131e1b` | Panels, inputs |
| `--panel` | `#e3eae2` | `#1a2723` | Secondary surfaces |
| `--rail` | `#14201d` | `#080e0c` | Fixed left rail |
| `--ink` | `#14201d` | `#e8eee7` | Primary text |
| `--ink-soft` | `#2b3a35` | `#c8d2cb` | Secondary text |
| `--muted` | `#5b6963` | `#9aa9a0` | Metadata, hints |
| `--rule` | `#cdd6cd` | `#2c3b35` | Hairlines |
| `--rule-strong` | `#a9b7ab` | `#43544c` | Input borders, ticks |
| `--path` | `#b94333` | `#e2644f` | Heritage / path red |
| `--park` | `#1e6a4e` | `#64b092` | Nature / park green |
| `--bay` | `#2c6584` | `#79b0cd` | Photo / bay blue |
| `--ochre` | `#96611a` | `#d1a353` | Social / laterite ochre |
| `--violet` | `#67567f` | `#b2a0ce` | User observation / estimate accents |
| `--danger` | `#a8372a` | `#e38a77` | Errors, destructive actions |
| `--warning` | `#8c5a11` | `#d9a84a` | Warnings |
| `--focus` | `#1c5c8c` | `#8cbae0` | Focus ring |

`--shadow-soft` exists for popovers only; the primary language is 1 px rules, not elevation. `--selection` uses path red with a porcelain/ink inverse.

Small ochre chips use `color-mix(in srgb, var(--ochre) 84%, var(--ink))` so 12 px text clears WCAG AA in both themes. This is a shipped fix from the axe pass, not a theoretical note.

## Typography

- **Archivo variable**, self-hosted (`public/fonts/Archivo-Latin-Variable.woff2`), weights 100–900.
- Body 16 px / 1.5; small metadata 12–13 px; page titles use tight, heavy display settings.
- Tabular numerals for distances, times and data plates (`font-variant-numeric: tabular-nums`).
- Uppercase micro-labels with letter spacing for layer names, data labels and transit-style keys.
- Headings are sentence case except intentional brand/transit labels. No all-caps body copy.
- Maximum prose width ~70ch; page title max widths are deliberately narrow (12–18ch) for a placard-like first impression.

## Layout and shell

- Fixed 220 px left rail at `lg`+, with wordmark, ride destinations, experience markers and account. A slim service strip carries place, date, weather, location state and “What the line means”.
- Main canvas max width 1560 px, generous 24–48 px gutters, 1 px rules dividing regions.
- Mobile removes the rail and uses a 54 px sticky header plus a five-item bottom navigation: Home, Map, Plan, Rides, You. Content gutters are 16 px.
- Home first viewport: “Review a ride.”, a route-line plate, a live map panel, and nearby routes. The primary action opens a route plate; the evidence key is adjacent, not buried.
- Detail pages use a two-column reading pattern: primary narrative/sequence left, evidence/action rail right. The right rail collapses below the main content on narrow screens.
- Print styles remove navigation and background chrome; the route card is treated as a document.

## Evidence encoding

`components/evidence.tsx` is the single vocabulary. Colour is never the only signal; every category has a label, a swatch pattern and a text description.

| Category | Label | Pattern | Short label |
| --- | --- | --- | --- |
| `official_mapped` | Official mapped geometry | solid green | Mapped |
| `verified_connector` | Verified access / connector | solid bay | Verified |
| `user_observation` | User observation | dots / ochre | Observed |
| `product_estimate` | Product estimate | hatch / violet | Estimate |
| `manual_curation` | Manual curation | solid path red | Curated |
| `planning_information` | Planned / under construction | grid / rule | Planned |

The evidence band on a route ribbon uses the same patterns in SVG. Status is a second axis (`Verified`, `Requires review`, `Stale`, `Unavailable`, `Disputed`, `Not reviewed`), shown as text next to the category. Absence is “Unknown”, never “safe”.

The lighting rule is enforced visually and in copy: **mapped-lamp proximity coverage**, never “lighting coverage”, “well lit” or an implied safety guarantee.

## Components

- **RoutePlate / RouteRibbon** — the signature object: line, stop ticks, section segments, hatched evidence band, start/finish labels and a factual summary line.
- **EvidenceBadge / EvidenceSwatch / EvidenceLegend / EvidenceKey** — category + status, with a disclosure popover. The popover must close before it can block a primary action on mobile.
- **SunTimeline** — full-day daylight band for context, plus a zoomed arrival-window inset. Numbered arrival markers match stop sequence; arrival times are labelled planning estimates.
- **Field / Input / Textarea / Select / Checkbox** — 44 px minimum height; 1 px border; focus ring; hint and error text are programmatically associated.
- **Button / ButtonLink** — primary ink fill, secondary surface with rule border; loading state preserves width; destructive actions use danger text, not a red fill unless confirmed.
- **Notice / Callout** — evidence/warning/information variants, always with a heading that names the condition (“Daylight warning”, “Review before departure”).
- **MapShell / MapView** — Leaflet with OpenStreetMap attribution, zoom and scale controls, viewport-loaded features, marker clustering, and a layer panel that separates operational, planning and observation layers.
- **Active ride card** — one glanceable instruction at a time, large type, no map gaze, no speed target, no narrative while moving. Audio and photography require an explicit stop.

## Motion

- A route ribbon may draw once when selected; stop ticks and the evidence band settle in a 420 ms orchestrated sequence.
- Hover/focus a section highlights its evidence badge and source in the data plate.
- Motion is limited to orientation and state change. There is no ambient animation, parallax or gamified reward.
- `prefers-reduced-motion` collapses all animation/transition durations to 0.01 ms and disables smooth scrolling.

## Accessibility

Target: WCAG 2.2 AA.

- Skip link to `#main`; semantic headings and landmarks; `aria-current` for navigation.
- Keyboard-operable controls with visible `:focus-visible` ring (2 px, offset 3 px).
- Touch targets ≥44 px for primary controls; mobile bottom navigation uses ≥52 px rows.
- Evidence is not colour-only; status is spelled out; legends are text, not tooltips alone.
- Text contrast: body copy ≥4.5:1; the ochre chip token was darkened to pass 12 px text.
- Timeline and map have accessible names/descriptions; decorative SVG is `aria-hidden`.
- Forms have labels, hints and error messages associated by id; errors announced with `role="alert"`.
- Reduced motion honored; no autoplay audio; transcripts provided for heritage narration.
- Map controls use native Leaflet buttons with accessible names; third-party attribution is visible.
- Axe checks run on home, heritage, login, planner and map explorer in `tests/e2e/accessibility.spec.ts`. Authenticated member/admin pages still need a seeded-session axe pass.

## Content voice

- Calm, exact, civic, unhurried. Singapore English and local place names.
- Prefer observed data and limitations over reassurance: “73.1% of this route follows mapped cycling-path geometry. 3 connecting sections require review before departure.”
- Name the next action: “Stop first. Park off the path. Do not trespass.”
- Never use “safe”, “fully accessible”, “child-safe”, “well lit”, “guaranteed”, “no risk” or “100% safe” as an assurance. The API rejects these in public copy.
- Errors say what happened, what to do next, and preserve the user's input. No blame, no dead ends.
- Empty states distinguish “no data imported” from “nothing here” and offer a labelled manual/observation path.

## Imagery and provenance

- The map is the primary image. There is no stock photography of cyclists, no fabricated partner logos or testimonials.
- Generated demo illustrations and synthetic narration are marked CC BY 4.0 and explicitly labelled as generated, not photographs or human recordings.
- Every heritage stop shows a source list with publisher, URL, citation and access date.
- Every map line retains its publisher/attribution; OpenStreetMap is credited separately from official path geometry.
- Shipping rasters carry provenance in seed data or adjacent provenance JSON; nothing is presented as a field photograph when it is generated.

## Responsive behaviour

- `lg` (1024 px)+: fixed rail, two-column detail layouts, right evidence rail.
- `md`–`lg`: rail hidden; content and evidence stack; map remains a fixed-height panel.
- <640 px: single column, 16 px gutters, compact chips, bottom navigation, horizontally scrollable timeline inset if needed. Primary actions remain above the fold of their section; no hover-only information.
- Tables become stacked definition lists or horizontally scrollable regions with visible labels, never tiny unlabelled columns.

## Known deviations / next design work

- The axe suite covers public pages; authenticated member/admin screens need the same pass with seeded sessions.
- Real-device testing with VoiceOver/NVDA and low-vision riders is still required.
- The active ride screen should be field-tested with gloves, sunlight and motion; it is intentionally minimal but not yet validated on a bicycle.
- Tile-provider configuration is deployment-specific; the design assumes attribution remains visible and no proprietary map is required.
- A production CSP and third-party script policy need to be set at the Next.js edge; the API CSP does not cover HTML pages.
