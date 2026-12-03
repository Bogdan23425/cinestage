# CineStage — Client Design Specification

| | |
| --- | --- |
| **Document** | Client design specification |
| **Version** | 1.0 |
| **Date** | 3 December 2026 |
| **Author** | Bohdan Palamarchuk |
| **Status** | Approved for implementation |
| **Related documents** | [Software Requirements Specification](SPEC.en.md) |
| **Language** | English · [Русская версия](DESIGN.ru.md) |

## 1. Introduction

### 1.1. Purpose

This document defines how the CineStage demo client looks and behaves: colour, type, layout grid, components, screens, motion, haptics, localisation and accessibility. The client is outside the scope of SRS v1.0 (which covers the API only), but it is needed to show the API working and to confirm that backend responses are convenient for a real interface. Client requirements use the `UI` prefix, tasks use `D-xxx`.

Mockups of every screen live on the project's design canvas; the link is in `README.md`. Where the text and a mockup disagree, this document wins and the mockup is fixed.

### 1.2. Principles

1. **The film and the stage come first.** The interface is dark and quiet so that posters, stills and artist photos are the brightest things on screen.
2. **One accent.** Red `#E11D2E` is reserved for the primary action on a screen and for the selected state. Two red buttons on one screen means one too many.
3. **No decoration for its own sake.** No decorative gradients, glows, light rays, glass panels or aura shadows. A gradient is allowed in one case only: a scrim under text placed over a still or photo, so the text stays legible.
4. **Numbers over words.** Time, price, row and seat are set large, with tabular figures (`font-variant-numeric: tabular-nums`).
5. **Motion explains, it does not decorate.** Every animation shows where something came from or what changed. Without it the interface still works completely.

![Key screens](design/screens.png)

## 2. Platform and grid

### 2.1. Platform

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-01 | Mobile-first web app (PWA): add to home screen, manifest, `CS` monogram icon | M |
| UI-02 | Dark theme only; `color-scheme: dark`, browser theme colour `#0A0A0B` | M |
| UI-03 | Mockup base width is 390 px (iPhone 14/15). Minimum supported width is 360 px | M |
| UI-04 | From 768 px, content sits in a centred column up to 560 px; from 1200 px, What's On becomes a 4–6 column poster grid | S |
| UI-05 | Safe areas are respected: `env(safe-area-inset-*)` for the tab bar and bottom action bars | M |

### 2.2. Grid and spacing

- Screen side margins: 20 px.
- Spacing step: 4 px. Values in use: 4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 32.
- 32 px between home sections, 12–14 px between a section title and its content.
- Bottom bar with the primary button: 16 / 20 / 28 px padding (top / sides / bottom), with a 1 px divider on top.
- Tab bar: 84 px including the safe area.

## 3. Colour

### 3.1. Base palette

| Token | Value | Used for |
| --- | --- | --- |
| `bg` | `#0A0A0B` | Background of home, profile, sign-in, ticket |
| `surface` | `#18181B` | Cards, inputs, inactive buttons |
| `surface-2` | `#27272A` | Avatar, image placeholders |
| `line` | `#1F1F23` | Dividers, tab bar top border |
| `text` | `#F4F4F5` | Primary text |
| `text-2` | `#A1A1AA` | Secondary text |
| `text-3` | `#8E8E96` | Captions, inactive tabs |
| `accent` | `#E11D2E` | Primary button, selected day, selected seat, switch on |
| `danger-text` | `#FF8B8B` | "Sign out" label, hold timer in its last 2 minutes |
| `ok` | `#5FD38A` | Passed Turnstile check |

Contrast: `text` on `bg` 18.0:1; `text-2` on `bg` 7.7:1; `text-3` on `surface` 5.5:1. White on `accent` is 4.8:1, which passes AA with a small margin, so text on the red button is at least 16 px and weight 600. No grey darker than `text-3` is used for text.

### 3.2. Page tone from the poster

The film page, seat selection, checkout and payment take their tone from the poster. The tone is computed on the backend once, when the poster is imported, and returned by the API, so the client does not need to load the image to colour the screen.

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-10 | An event in the API carries `palette`: `bg`, `surface`, `line`, `text-2`, `text-3`, `ticket` | M |
| UI-11 | Algorithm: downscale the poster to 64×96, convert pixels to OKLCH, drop near-grey pixels (C < 0.02) and the extremes of lightness, take the dominant hue H (10° histogram bins) | M |
| UI-12 | Tokens are built from H with fixed lightness and chroma: `bg` L 0.17 C 0.02; `surface` L 0.24 C 0.025; `line` L 0.26 C 0.02; `text-2` L 0.85 C 0.02; `text-3` L 0.70 C 0.03; `ticket` L 0.27 C 0.03 | M |
| UI-13 | Contrast check: `text-3` on `surface` ≥ 4.5:1, otherwise `text-3` lightness is raised in 0.02 steps | M |
| UI-14 | If fewer than 5 % of pixels are coloured (a black-and-white poster), the base palette is used | M |
| UI-15 | The red accent never depends on the poster | M |

Example: the "Northern Lights" poster (cool blue-green) gives `bg #0E161C`, `surface #18242C`, `text-2 #C9D6DE`, `text-3 #8FA3B0`.

This is decided on the backend because fixed L and C keep every page equally dark and legible, and the computation is O(P) in the pixels of the downscaled copy (6,144), i.e. constant time per poster.

### 3.3. Concerts

Concerts here are musicians in a theatre, philharmonic hall or organ hall. They differ from films both in tone and in page structure.

- A concert's tone comes from its photo by the same algorithm; with no photo, the default is violet: `bg #140F1A`, `surface #221A2B`, `line #2A2133`, `text-2 #D4C8E0`, `text-3 #B9A6CC`.
- Instead of "Showtimes by format": date, venue, duration, interval and programme (work + composer).
- Instead of a rectangular seat grid: a theatre plan with zones (section 6.2).

### 3.4. Seat states

| State | Colour | Note |
| --- | --- | --- |
| Available | `#2A3B47` (page tone, `surface` + 0.03 L) | |
| Available, "Comfort" | `#4A5A3A` | Price category above base |
| Taken / unavailable | `#16222A` + inner border `#24333D` | Not tappable |
| Selected | `accent` | Seat number in white |
| Held by someone else | same as "Taken" | The client does not distinguish another user's hold from a sale |

The concert hall's price categories are four steps of one hue, from light (expensive) to dark: `#E9D8FD`, `#C4A6E8`, `#9A7BC0`, `#6F5690`. Labels on the three light steps are dark `#140F1A`, on the darkest one `text`; label contrast is at least 4.5:1.

## 4. Typography

### 4.1. Typeface

One family: **Jost** (geometric sans, open OFL licence), weights 400, 500, 600, 700, with Cyrillic. Loaded with `font-display: swap`, `latin` and `cyrillic` subsets, served from the client's own domain.

Fallback stack: `"Jost", "Helvetica Neue", Arial, sans-serif`.

### 4.2. Scale

| Token | Size / line height | Weight | Used for |
| --- | --- | --- | --- |
| `display` | 44 / 1.0, tracking −1.4 | 600 | Amount due, film title in the hero |
| `title-1` | 34 / 1.05, tracking −1 | 600 | Film and concert page title |
| `title-2` | 28–30 / 1.1, tracking −0.8 | 600 | Ticket, sign-in screen |
| `title-3` | 24 / 1.2 | 600 | Screen title ("What's On"), profile name |
| `headline` | 20 / 1.25 | 600 | Section titles, order total |
| `body-l` | 16–18 / 1.4 | 500–600 | List rows, buttons |
| `body` | 14–15 / 1.45 | 400 | Descriptions, secondary text |
| `caption` | 12–13 / 1.4 | 400–500 | Captions, legend |
| `overline` | 12–13, tracking 1.5–2, UPPERCASE | 500 | Section eyebrows ("TICKETS", "PAYMENT METHOD") |
| `micro` | 11 | 400 | Row numbers, tab labels |

Time, price, row, seat and timers always use `tabular-nums` so figures do not jump as they update.

## 5. Shape, icons, images

### 5.1. Corner radii

| Token | Radius | Used for |
| --- | --- | --- |
| `r-xs` | 4 px | Seats, legend dots |
| `r-s` | 8–10 px | Chips, list posters, showtime buttons |
| `r-m` | 12 px | 40×40 icon buttons |
| `r-l` | 14 px | Primary buttons, inputs, segmented controls |
| `r-xl` | 16–18 px | Cards, banners, settings groups |
| `r-2xl` | 22 px | Ticket card |
| `r-full` | 50 % | Avatar, switches, cast photos |

### 5.2. Icons

Line icons, 24×24, 1.8 stroke, round caps. "Back" buttons use 20×20 at stroke 2. Google and GitHub marks are filled, single colour `text`. No emoji in the interface.

### 5.3. Images

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-20 | Posters are 2:3, stills 16:9; `loading="lazy"` everywhere except the hero | M |
| UI-21 | While an image loads, its slot is filled with the event tone's `surface`, with no shimmering skeletons | M |
| UI-22 | Text scrim over a still: a linear gradient from transparent at 45 % height to `bg` | M |
| UI-23 | Film data and images come from the TMDB API; the film page shows the attribution line "This product uses the TMDB API but is not endorsed or certified by TMDB" | M |
| UI-24 | Photos of people (actors, musicians) come only from the event's data source and are never found by search | M |

## 6. Components

### 6.1. Basics

| Component | Size | Description and states |
| --- | --- | --- |
| Primary button | 52–54 high, `r-l` | `accent` fill, 16/600 white label. Disabled: tone `surface` and `text-3`, `pointer-events: none`, `aria-disabled` |
| Secondary button | 50–52 high | `surface` fill, `text` label |
| Icon button | 40×40, `r-m` | `surface` fill; over a photo `rgba(bg, .6)`. `aria-label` is required |
| Day chip | 44×52 | Weekday 11 + date 17/600; selected is `accent` |
| Showtime button | min 64×48 | Time 16/600 + format or price 11; selected has a 1.5 px `text` border |
| Segmented control | 40 high, `surface` container with 4 px inset | Selected: `text` fill, `bg` label; role `radiogroup` |
| Switch | 50×30, 24 knob | On is `accent`; `role="switch"`, `aria-checked` |
| Radio card | ≥ 72 high | Selected: 2 px inner `accent` border, 20 px dot with a thick ring |
| Text field | 52 high, `r-l` | `surface` fill, 13 `text-2` label above; focus: 2 px inner `text` border; error: `danger-text` border and message below |
| Tab bar | 84, 3 tabs | Home, What's On, Profile. Active `text` at 600, others `text-3`. Background `rgba(10,10,11,.88)` + 20 px blur, the only blurred surface |
| "Your ticket" banner | `r-xl`, tone `ticket` fill | Next ticket on home; opens the ticket |

### 6.2. Seat map

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-30 | The map is built from `GET /shows/{id}/seat-map` (CAT-07): grid coordinates, row, number, category, state. The client stores no hall layouts | M |
| UI-31 | Cinema: 19×19 seats, 3 px gap, aisle as an empty column; 11 px row numbers on both sides; screen arc on top | M |
| UI-32 | The map zooms by gesture and buttons; at zoom 1 a tap hits the nearest seat within 22 px, so the touch target is at least 44 px | M |
| UI-33 | At most 8 seats (INV-01, INV-06). A ninth is not selected; instead a short vibration and the hint "You can pick up to 8 seats" | M |
| UI-34 | If the selection leaves a single empty seat in a row (INV-05), "Continue" is disabled with an explanation below: "Don't leave one empty seat between taken ones" | M |
| UI-35 | "View from seat": a 132×74 preview, the screen trapezoid derived from the row and offset from centre. Farther rows give a smaller screen, seats off-centre give more skew | S |
| UI-36 | Concert hall: zones (stalls, amphitheatre, balcony, boxes) are SVG outlines from the map; tapping a zone zooms into it down to seat level. Zone colour is its price category | M |
| UI-37 | Zone without seats (standing floor, fan zone, INV-03): a quantity stepper with "−"/"+" and "N left" instead of seats | M |
| UI-38 | The map works with a keyboard: arrows move focus between seats, Space selects; every seat has an `aria-label` such as "Row 7, seat 8, 320 hryvnias, available" | M |

### 6.3. Hold timer

A hold lives for 10 minutes (INV-01). Checkout and payment show an `mm:ss` countdown and a progress bar.

- The time comes from the hold's `expires_at`, not from when the screen opened: reloading the page does not reset the timer.
- In the last 2 minutes the digits and bar turn `danger-text` / `accent`, and the `warning` vibration fires once.
- At 00:00 the "Your hold has expired" screen appears with a "Pick seats again" button; the seats are already released on the map (INV-04).

### 6.4. Ticket

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-40 | A ticket is an Apple Wallet-style card in the event tone's `ticket` colour; multiple tickets of one order form a stack, with the next ones' top edges visible above the current one | M |
| UI-41 | Facts in a 3×2 grid: date, time, hall / row, seat, price; `overline` 11 labels, 18/600 values | M |
| UI-42 | Tear line: dashed rule with two semicircular notches in the background colour | M |
| UI-43 | 196×196 QR on a white backing with 10 px quiet zone, error correction M. Content from `GET /tickets/{id}/qr` (TIX-04), refetched every 15 s | M |
| UI-44 | Next to the QR: a countdown ring to the next code change and the caption "The code changes every 15 s · a screenshot won't work" | M |
| UI-45 | While the QR is open, the screen is kept awake with the Screen Wake Lock API where available | S |
| UI-46 | Offline, the ticket shows the last received QR marked "Offline — show this code at the door"; the scanner verifies the signature offline (SCN) | M |
| UI-47 | "Transfer" (TIX-05) and "Refund" (PAY-07) buttons. "Refund" is disabled later than 2 hours before the start, with an explanation | M |

## 7. Screens and navigation

### 7.1. Screens

| Screen | Contents | Primary action |
| --- | --- | --- |
| Home | Hero with a still or trailer, next ticket, "Now showing" by day, upcoming showtimes, concerts, "Coming soon" | "Buy ticket" |
| What's On | Search, "Films / Concerts" segment, days, filters (genre, format, language, hall), event list with showtime buttons | Pick a showtime |
| Film | Poster still, synopsis, trailer, showtimes by format, cast, "About", TMDB attribution | Pick a showtime |
| Concert | Photo, date and venue, duration and interval, programme, theatre plan with zones | "Choose seats" |
| Seat selection | Map, legend, "View from seat", selected seats as chips | "Continue · N ₴" |
| Order review | Hold timer, event, tickets line by line, total, refund rule | "To payment · N ₴" |
| Payment | Amount, method: card via monobank or Binance Pay (USDT), note about the method | "Pay" |
| Ticket | Ticket stack, rotating QR, transfer and refund | — |
| Profile | My tickets, language, security (2FA, sessions, Google, GitHub), notifications, sign out | — |
| Sign in | Google, GitHub, email and password, Turnstile, sign in / sign up toggle | "Sign in" |

### 7.2. Purchase flow

```mermaid
flowchart TD
  A[Home / What's On] --> B{Event type}
  B -->|Film| C[Film]
  B -->|Concert| D[Concert]
  C --> E[Seat selection]
  D --> E
  E -->|not signed in| F[Sign in]
  F --> E
  E -->|10 min hold| G[Order review]
  G --> H[Payment]
  H -->|monobank / Binance Pay| I[Provider page]
  I -->|webhook: paid| J[Ticket]
  I -->|cancelled or failed| H
  G -->|time is up| E
```

### 7.3. Navigation rules

- Sign-in is asked for only when holding seats: guests can browse What's On, films and seat maps.
- After sign-in the user returns to the same screen with the same seat selection.
- Returning from the payment provider: a "Checking your payment" screen with a spinner until the order is `paid` (polled every 2 s, up to 2 minutes, then a message and a link to the order in Profile).
- If the show is flagged "high demand", a waiting room screen comes before the map: position, estimated time, no "refresh" button (QUE).
- The header "Back" button always goes to the previous purchase step, not to browser history.

### 7.4. Empty and error states

| Situation | What to show |
| --- | --- |
| Search found nothing | "Nothing found for "…"" and a "Reset filters" button |
| No tickets in Profile | "Your tickets will appear here" and a link to What's On |
| Seat taken while choosing (409) | The seat flashes red and dims, `error` vibration, toast "Someone got there first — pick another seat" |
| Network error | "No connection" strip above the tab bar; data stays on screen |
| API error (RFC 9457) | The response `title` in a toast; `detail` under "More" |

## 8. Motion

### 8.1. Motion tokens

| Token | Duration | Curve | Used for |
| --- | --- | --- | --- |
| `instant` | 120 ms | `ease-out` | Button press (scale 0.97) |
| `quick` | 180–200 ms | `ease-out` | Switches, segments, radio cards, seat colour |
| `spring` | 180 ms | `cubic-bezier(.3,1.6,.5,1)` | Seat selection: the seat grows to 1.15 and settles back |
| `move` | 350 ms | `cubic-bezier(.2,.8,.2,1)` | "View from seat" preview, page tone change, zone zoom |
| `enter` | 700 ms | `cubic-bezier(.2,.8,.2,1)` | Ticket entrance from below (40 px shift + opacity) |
| `ambient` | 20 s, alternating | `ease-in-out` | Slow push-in on the hero still (scale 1.02 → 1.10) |
| `linear-1s` | 1 s | `linear` | Timer bar, QR ring |

### 8.2. Where motion is required

1. **Poster → film page**: the poster in the list grows into the page background (View Transitions API, `view-transition-name` = event id). Without API support it is a plain screen change.
2. **Tone change**: moving from the film page to the map, the background does not flash but eases into the new `bg` over `move`.
3. **Seat selection**: `spring` + `tap` vibration; the price in "Continue" rolls its digits upward.
4. **Home hero**: a muted trailer, unless the user has blocked autoplay or enabled data saving (`Save-Data`); otherwise a still with the `ambient` push-in.
5. **Ticket after payment**: the card slides in with `enter`, then the `success` vibration.

### 8.3. Reduced motion

With `prefers-reduced-motion: reduce`, the hero push-in, trailer autoplay, poster transition and `spring` are turned off; colour and opacity changes of up to 120 ms remain. No feature depends on animation.

## 9. Haptics

Through the Vibration API (`navigator.vibrate`). iOS Safari has no such API, so nothing vibrates there and the interface works the same. Haptics can be switched off in Profile and are off under `prefers-reduced-motion`.

| Event | Pattern, ms | Where |
| --- | --- | --- |
| `tap` | `[8]` | Selecting and deselecting a seat, picking a day or time |
| `warning` | `[20, 60, 20]` | 2 minutes of hold left, trying to pick a 9th seat |
| `error` | `[40, 40, 40]` | Seat taken, payment declined |
| `success` | `[12, 40, 24]` | Ticket issued, sign-in succeeded |

## 10. Copy and localisation

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-50 | Languages: Ukrainian (default), English, Russian. Chosen in Profile, and from `Accept-Language` on first visit | M |
| UI-51 | Strings use ICU MessageFormat with plurals: "1 квиток / 2 квитки / 5 квитків", "1 ticket / 2 tickets" | M |
| UI-52 | Dates and times via `Intl.DateTimeFormat` in the venue's time zone (Europe/Kyiv), 24-hour for uk and ru | M |
| UI-53 | Money via `Intl.NumberFormat`: `640 ₴` (space before the sign, non-breaking space as thousands separator), `12.40 USDT` | M |
| UI-54 | Layouts are checked in the longest language: buttons wrap or use shorter wording instead of truncating | M |
| UI-55 | Film titles are shown in the interface language from TMDB, falling back to the original title | M |

Voice: short, polite, no exclamation marks, no bureaucratic phrasing. A button names the action and, where it matters, the amount: "To payment · 640 ₴", not "Next".

## 11. Accessibility

| ID | Requirement | Priority |
| --- | --- | --- |
| UI-60 | Text contrast at least WCAG 2.2 AA (4.5:1; 3:1 for text from 18 px / 600) | M |
| UI-61 | Touch targets at least 44×44 px, including seats (UI-32) | M |
| UI-62 | Visible focus: 2 px inner `text` border on every interactive element | M |
| UI-63 | Roles and labels: tabs are a `nav` with `aria-current`, the timer is `role="timer"` with `aria-live="polite"` once a minute, switches are `switch`, segments are `radiogroup` | M |
| UI-64 | Text scales to 200 % without loss of content; sizes in `rem` | M |
| UI-65 | Turnstile in "managed" mode, no image challenges | M |

## 12. Tokens in code

Every value from sections 3–5 and 8 lives in one file, `docs/design/tokens.json`, compiled into CSS custom properties. Components contain no raw colours or sizes, only tokens; a linter enforces this (`stylelint` with a rule banning hex colours outside the tokens file).

```json
{
  "color": {
    "bg": "#0A0A0B", "surface": "#18181B", "surface-2": "#27272A", "line": "#1F1F23",
    "text": "#F4F4F5", "text-2": "#A1A1AA", "text-3": "#8E8E96",
    "accent": "#E11D2E", "danger-text": "#FF8B8B", "ok": "#5FD38A"
  },
  "radius": { "xs": 4, "s": 10, "m": 12, "l": 14, "xl": 18, "2xl": 22 },
  "space": [4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 32],
  "motion": {
    "instant": "120ms ease-out",
    "quick": "200ms ease-out",
    "spring": "180ms cubic-bezier(.3,1.6,.5,1)",
    "move": "350ms cubic-bezier(.2,.8,.2,1)",
    "enter": "700ms cubic-bezier(.2,.8,.2,1)"
  },
  "font": { "family": "Jost, 'Helvetica Neue', Arial, sans-serif" }
}
```

The event tone arrives from the API (UI-10) and is set on the screen's root element as `--tone-bg`, `--tone-surface` and so on; event page components use `--tone-*` with a fallback to the base palette.

## 13. Impact on the API

The design adds a few fields to the SRS. They go into the tasks of the matching milestones.

| Field or endpoint | Why | Milestone |
| --- | --- | --- |
| `event.palette` (UI-10) | Page tone without loading the poster | M2 |
| `event.program[]`: `work`, `composer` | Concert programme | M2 |
| `event.trailer_url`, `event.backdrop_url` | Hero and film page | M2 |
| Seat coordinates and zone outlines in `seat-map` (UI-30, UI-36) | Draw the map with no hall data on the client | M2 |
| `hold.expires_at` in the hold response | A timer that survives reloads | M3 |
| `single-seat-gap` error code in the 422 hold response (INV-05) | Explanation under the button (UI-34) | M3 |
| `user.locale`, `user.notifications` | Language and switches in Profile | M1 |

## 14. Tasks

Tasks are filed as issues labelled `area:design` or `area:client`, linking the `UI-xx` requirements.

| ID | Task | Requirements | Acceptance |
| --- | --- | --- | --- |
| D-001 | Tokens file, CSS custom property build, stylelint rule | section 12 | No hex colours in components; CI fails on violation |
| D-002 | Poster tone computation on the backend | UI-10 – UI-15 | Unit tests on 10 posters: `text-3` on `surface` ≥ 4.5:1 for all |
| D-003 | PWA shell: manifest, `CS` icon, tab bar, safe areas | UI-01 – UI-05 | Lighthouse PWA passes; tab bar not covered on a notched iPhone |
| D-004 | Home and What's On with search and filters | section 7.1 | Filters are reflected in the URL; "Back" restores them |
| D-005 | Film and concert pages | 3.3, UI-20 – UI-24 | TMDB attribution on every film page |
| D-006 | Cinema seat map: rendering, zoom, keyboard | UI-30 – UI-35, UI-38 | Seat selection by mouse, touch and keyboard; 44 px targets |
| D-007 | Theatre plan and zones without seats | UI-36, UI-37 | Tapping a zone zooms into it; stepper never exceeds what is left |
| D-008 | Checkout, hold timer, payment | 6.3, section 7.3 | Reloading the page does not reset the timer |
| D-009 | Ticket: stack, QR rotation, offline | UI-40 – UI-47 | QR refreshes every 15 s; offline shows the last code |
| D-010 | Profile, sign-in, 2FA, sessions | sections 6.1, 7.1 | Google and GitHub sign-in, Turnstile on the form |
| D-011 | Motion and haptics | sections 8, 9 | Under `prefers-reduced-motion` there is no push-in and no `spring` |
| D-012 | Localisation uk / en / ru | UI-50 – UI-55 | Playwright screenshot tests of every screen in all three languages |
| D-013 | Accessibility audit | UI-60 – UI-65 | axe-core with no serious or critical violations |
