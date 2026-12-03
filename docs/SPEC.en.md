# CineStage API — Software Requirements Specification

| | |
| --- | --- |
| **Document** | Software Requirements Specification (SRS) |
| **Version** | 1.0 |
| **Date** | 3 December 2026 |
| **Author** | Bohdan Palamarchuk |
| **Status** | Approved for implementation |
| **Language** | English · [Русская версия](SPEC.ru.md) |

## 1. Introduction

### 1.1. Purpose

This document defines the requirements for the CineStage backend — a ticketing system for a single operator (a cinema or a concert promoter) — together with the full list of implementation, analysis and testing tasks. Development follows this document: every task, test and pull request references the requirement IDs defined here.

### 1.2. Scope

CineStage sells two kinds of tickets:

- **reserved seating** — a cinema hall or a seated concert section: the buyer picks a specific seat;
- **general admission** — a dance floor or fan zone: a number of tickets is sold within the zone capacity.

The system covers the full ticket lifecycle: catalogue and schedule, seat selection, temporary hold, payment via Monobank and Binance Pay, issuing a protected QR ticket, entry validation (including offline), refunds and reporting. The frontend is out of scope: the system exposes a REST API and its documentation.

### 1.3. Glossary

| Term | Meaning |
| --- | --- |
| Venue | A building: a cinema or a concert venue |
| Hall | A room in a venue with its own seat map |
| Seat map | Set of sections, rows and seats with coordinates and price category |
| General admission (GA) zone | Part of a hall where a quantity of tickets is sold instead of specific seats |
| Event | A film or a concert |
| Show | An event in a specific hall at a specific time |
| Hold | Temporary reservation of seats or GA quantity while the buyer pays |
| Inventory | State of every seat, or remaining GA capacity, for a show |
| Waiting room | Mechanism for controlled admission of buyers when a high-demand sale opens |
| Scanner | Staff member or device validating tickets at the entrance |
| Idempotency | Property of an operation to produce the same result when repeated |

### 1.4. Requirement notation

| Prefix | Area |
| --- | --- |
| `AUTH` | Accounts, sign-in and account security |
| `CAT` | Catalogue, venues, halls, shows |
| `INV` | Inventory, seat and GA holds |
| `QUE` | Waiting room |
| `ORD` | Orders |
| `PAY` | Payments and refunds |
| `TIX` | Tickets and QR codes |
| `SCN` | Entry validation |
| `ADM` | Administration and reports |
| `API` | Partner API |
| `NTF` | Notifications |
| `NFR` | Non-functional requirements |
| `A` | Algorithm analysis tasks |
| `E` | Experiments |
| `T` | Implementation tasks |

Priorities: **M** — must have for 1.0, **S** — should have, **C** — could be deferred.

## 2. Overall description

### 2.1. Roles

| Role | Who | Capabilities |
| --- | --- | --- |
| Guest | Not signed in | Browse catalogue, schedule and seat map |
| Customer | Registered user | Hold, pay, receive, transfer and refund tickets |
| Scanner | Operator staff | Validate tickets at the entrance |
| Administrator | Operator staff | Manage catalogue, halls, shows, prices, refunds and staff; view reports |
| Partner | External service (listings aggregator) | Read schedule and availability with an API key |

### 2.2. Prior art

| Solution | What we take as a reference | Source |
| --- | --- | --- |
| Ticketmaster SafeTix | A ticket with a rotating barcode that refreshes every 15 seconds, so a screenshot will not get in | [Ticketmaster Help](https://help.ticketmaster.co.uk/hc/en-us/articles/13756245361297-SafeTix) |
| Ticketmaster Smart Queue | Virtual queue: buyers join a waiting room before the sale and receive a place in line when it opens | [Ticketmaster Blog](https://blog.ticketmaster.com/how-ticketmaster-queue-works/) |
| Queue-it | Users in the pre-queue are randomised at the start; later arrivals go to the back of the line | [TicketNews](https://www.ticketnews.com/2026/05/ticketmaster-presidents-queue-comments-open-new-transparency-questions-over-ticket-sales-process/) |
| Karabas.com | National ticket operator in Ukraine: concerts, theatre, festivals, mobile tickets | [Karabas.com](https://karabas.com/en/about) |
| Concert.ua | Ukrainian ticketing platform for concerts, theatre and cinema | [Buhgalter.ua](https://buhgalter.com.ua/ru/articles/partnerskie-publikatsii/concertua-tviy-nadiyniy-pomichnik-u-sviti-rozvag/) |

**Implications for the project:**

1. QR rotation (`TIX-04`) and a waiting room with a randomised start (`QUE-02`) are proven industry practices, not inventions of this project.
2. A frequent complaint in reviews of Ukrainian services is difficult refunds when an event is cancelled ([vidhuk.ua](https://www.vidhuk.ua/karabascom)). Refunds in CineStage are therefore a first-class feature with clear rules (`PAY-07` – `PAY-09`), not a manual operation.
3. What sets CineStage apart: an open architecture and published reliability measurements — experiments E-01 – E-05 in section 9.

### 2.3. Constraints and assumptions

- A single operator owns all venues.
- Prices are stored in hryvnias (kopecks). For Binance Pay the USDT amount is fixed at the rate on payment creation and stored with the order.
- Time is stored in UTC and shown in the venue time zone (`Europe/Kyiv` by default).
- Taxes and fiscal receipts are out of scope for 1.0; this is listed under risks.
- Frontend and mobile apps are out of scope. The scanner is a separate client; the scope includes its API and a reference console client for tests.

## 3. Functional requirements

### 3.1. Accounts and security (AUTH)

| ID | Requirement | Priority |
| --- | --- | --- |
| AUTH-01 | Email and password sign-up. Password at least 10 characters, checked against breached passwords (k-anonymity, first 5 characters of SHA-1). Stored with Argon2id | M |
| AUTH-02 | Email confirmation with a one-time link valid for 24 hours. Purchases require a confirmed email | M |
| AUTH-03 | Email and password sign-in. Returns an access token (JWT, 15 minutes) and a refresh token (opaque, 30 days, stored as a hash) | M |
| AUTH-04 | One-click sign-in with Google and GitHub (OAuth 2.0 / OpenID Connect): `state`, PKCE where the provider supports it, `nonce` and Google ID-token signature checks | M |
| AUTH-05 | Several sign-in methods linked to one account. Automatic linking only when the provider has verified the email; otherwise sign in with the existing method and link manually | M |
| AUTH-06 | Cloudflare Turnstile on sign-up, sign-in, password reset and waiting-room entry. The token is verified server-side via `siteverify` before any other logic; tokens are single-use and valid for 5 minutes | M |
| AUTH-07 | Refresh-token rotation on every refresh. Reuse of an old token revokes the whole session chain (theft detection) | M |
| AUTH-08 | TOTP two-factor authentication (RFC 6238) with 10 one-time backup codes. Mandatory for administrator and scanner roles | M |
| AUTH-09 | List of active sessions (device, IP, time) and revoking any of them | S |
| AUTH-10 | Password reset with a one-time link valid for 30 minutes; all sessions end after a reset | M |
| AUTH-11 | Brute-force protection: exponential delay and temporary lock after 5 failed attempts per account and 20 per IP | M |
| AUTH-12 | Identical response and response time for "no such email" and "wrong password" (account enumeration protection) | M |
| AUTH-13 | Account deletion with anonymisation of personal data; tickets and payments are kept for accounting | S |
| AUTH-14 | Security event log: sign-ins, failed attempts, password change, 2FA enabled, provider linked | M |

### 3.2. Catalogue, venues, halls, shows (CAT)

| ID | Requirement | Priority |
| --- | --- | --- |
| CAT-01 | Venues and halls. A seat map is a JSON document: sections, rows, seats with coordinates, price categories, GA zones with capacity. Validated with JSON Schema | M |
| CAT-02 | Seat map versioning: a show is bound to a specific version; changing the map does not break tickets already sold | M |
| CAT-03 | Two event types: film (duration, age rating, genres) and concert (artists, doors time) | M |
| CAT-04 | Shows: event, hall, map version, start time, prices per category, sale start time, "high demand" flag (enables the waiting room) | M |
| CAT-05 | No overlapping shows in one hall, including cleaning time (PostgreSQL exclusion constraint on a time range, `btree_gist` extension) | M |
| CAT-06 | Catalogue: filters by type, date, venue, genre; full-text search; keyset pagination | M |
| CAT-07 | Seat map with seat states for a show: available, held, sold, blocked. Response cached for 2 seconds | M |
| CAT-08 | Best seats: for "N seats together" the system suggests options according to task A-03 | S |

### 3.3. Inventory and holds (INV)

| ID | Requirement | Priority |
| --- | --- | --- |
| INV-01 | Seat holds: a customer selects up to 8 seats of one show; a hold lasts 10 minutes. A seat can never be held or sold twice — guaranteed by a unique constraint in the database | M |
| INV-02 | Holding all seats of a request is atomic: all or none | M |
| INV-03 | GA holds: a quantity within the remaining capacity. Overselling is impossible under any load | M |
| INV-04 | Expired holds are released automatically no later than 15 seconds after expiry | M |
| INV-05 | Single-seat rule: a lone free seat between taken seats in a row is not allowed (configurable per show) | S |
| INV-06 | Per-customer ticket limit per show (8 by default), counting all orders and active holds | M |
| INV-07 | One 5-minute hold extension if payment has already started | C |

### 3.4. Waiting room (QUE)

| ID | Requirement | Priority |
| --- | --- | --- |
| QUE-01 | For high-demand shows the waiting room opens 30 minutes before the sale; entry for signed-in users after a captcha only | M |
| QUE-02 | At sale start everyone in the waiting room is assigned a random position; later arrivals join the back in order of arrival | M |
| QUE-03 | Admission in batches at a configurable rate (users per minute). An admitted user receives a signed pass valid for 10 minutes | M |
| QUE-04 | The customer sees their position and estimated wait; updates via SSE or polling no more than every 5 seconds | M |
| QUE-05 | One account — one place in the queue; re-joining returns the same position | M |
| QUE-06 | When tickets run out the queue closes and waiting users are notified | S |

### 3.5. Orders (ORD)

| ID | Requirement | Priority |
| --- | --- | --- |
| ORD-01 | An order is created from an active hold; prices are snapshotted in the order items | M |
| ORD-02 | `Idempotency-Key` header for creating orders and payments: a repeat with the same key returns the same response | M |
| ORD-03 | Order statuses and allowed transitions follow section 5.3; any other transition is rejected | M |
| ORD-04 | An unpaid order is cancelled when its hold expires; seats return to sale | M |
| ORD-05 | Customer order history and order details with status history | M |

### 3.6. Payments and refunds (PAY)

| ID | Requirement | Priority |
| --- | --- | --- |
| PAY-01 | Card payment via Monobank Acquiring: create an invoice, return the payment page URL | M |
| PAY-02 | Crypto payment via Binance Pay: create a USDT order, return a payment link and QR | M |
| PAY-03 | Webhooks from both providers with signature verification before any database write (Monobank — ECDSA, `X-Sign` header; Binance Pay — RSA SHA256) | M |
| PAY-04 | Idempotent webhook processing: an event with an already processed key does not change state | M |
| PAY-05 | Webhook amount and currency are checked against the order; a mismatch is an incident and the order is not paid | M |
| PAY-06 | Background reconciliation: if no webhook arrives within 2 minutes, the status is queried from the provider | M |
| PAY-07 | Customer-initiated refund no later than 2 hours before the show (configurable) | M |
| PAY-08 | Bulk refund when an administrator cancels a show: all paid orders of the show are refunded automatically, with retries on provider errors | M |
| PAY-09 | Partial refund of individual tickets in an order | S |

### 3.7. Tickets and QR codes (TIX)

| ID | Requirement | Priority |
| --- | --- | --- |
| TIX-01 | After payment a ticket is issued for every seat or GA unit | M |
| TIX-02 | Ticket payload is signed with Ed25519: ticket ID, show, seat or zone, ticket version. Forgery or tampering is detected without calling the server | M |
| TIX-03 | The verification public key is published at `/.well-known/ticket-keys.json` with a key ID (`kid`); key rotation is supported | M |
| TIX-04 | Dynamic QR: a one-time code that changes every 15 seconds (TOTP over a per-ticket secret) is added to the signed payload. A screenshot stops working within 15–30 seconds | M |
| TIX-05 | Ticket transfer to another registered user: the old ticket version is voided and a new one with a new secret is issued | S |
| TIX-06 | PDF ticket and email attachment — a static QR without rotation, for shows where the operator allows it | S |

### 3.8. Entry validation (SCN)

| ID | Requirement | Priority |
| --- | --- | --- |
| SCN-01 | A scanner device is registered by an administrator and gets its own key; requests are signed | M |
| SCN-02 | Online validation: the ticket is valid, the show is correct, the ticket has not been admitted yet. A second entry with the same ticket is rejected | M |
| SCN-03 | Offline mode: before the show the device downloads public keys, the show's ticket list and the list of voided tickets; validation happens locally | M |
| SCN-04 | Offline scans are synchronised when the connection returns; if one ticket was admitted on two devices a conflict is recorded (the earlier scan wins) | M |
| SCN-05 | Online validation p95 < 150 ms | M |

### 3.9. Administration and reports (ADM)

| ID | Requirement | Priority |
| --- | --- | --- |
| ADM-01 | Manage venues, halls, seat maps, events, shows and prices | M |
| ADM-02 | Cancel a show and trigger bulk refunds (`PAY-08`) | M |
| ADM-03 | Manage staff and roles; issue and revoke scanner devices | M |
| ADM-04 | Reports: daily sales, show occupancy, revenue by payment method, refunds, entry conflicts; CSV export | M |
| ADM-05 | Audit log of staff actions: who, what, when, old and new value | M |

### 3.10. Partner API (API)

| ID | Requirement | Priority |
| --- | --- | --- |
| API-01 | Partner keys: issued by an administrator, stored as a hash, shown once, with scopes (`schedule:read`, `availability:read`) | M |
| API-02 | Per-key quotas and rate limits: requests per minute and per day; `RateLimit-*` response headers | M |
| API-03 | Read-only: schedule, events, availability per price category | M |
| API-04 | Webhooks to partners about new shows and schedule changes, signed with HMAC-SHA256, with retries | S |

### 3.11. Notifications (NTF)

| ID | Requirement | Priority |
| --- | --- | --- |
| NTF-01 | Email: address confirmation, password reset, ticket after payment, refund, show cancellation | M |
| NTF-02 | Reminder 3 hours before the show | S |
| NTF-03 | Sending through the task queue with retries; an email is never sent twice | M |

## 4. Non-functional requirements

| ID | Category | Requirement | Verification |
| --- | --- | --- | --- |
| NFR-01 | Correctness | No seat or GA unit is ever sold twice under any load | Experiments E-01, E-02; property-based tests |
| NFR-02 | Performance | Seat map of 500 seats: p95 < 100 ms from cache, < 300 ms without | Load test |
| NFR-03 | Performance | Seat hold: p95 < 200 ms with 200 concurrent requests on one show | Experiment E-01 |
| NFR-04 | Load | Sale start: 10,000 users in the waiting room on a single API instance without 5xx errors | Experiment E-04 |
| NFR-05 | Security | OWASP ASVS 4.0 level 2 for authentication, session management and access control | Checklist in `docs/security.md` |
| NFR-06 | Security | Secrets only in environment variables; ticket signing keys kept apart from other secrets | gitleaks in CI, review |
| NFR-07 | Security | Headers: HSTS, `X-Content-Type-Options`, strict CORS for trusted origins only | Header tests |
| NFR-08 | Reliability | A payment provider outage does not break the rest of the system; retries with exponential backoff and a circuit breaker | Test with an unavailable provider |
| NFR-09 | Observability | JSON logs with `request_id`; Prometheus metrics (latency, errors, holds, sales); OpenTelemetry tracing | Dashboard in `docs/observability.md` |
| NFR-10 | Data | Money as integers in minor units; dates as `timestamptz` in UTC | Schema review |
| NFR-11 | Quality | Test coverage ≥ 90% for `inventory`, `payments`, `tickets`, `auth`; ≥ 80% overall; mutation score ≥ 70% for `inventory` and `tickets` | CI |
| NFR-12 | Maintainability | `mypy --strict`, `ruff` without exceptions; every architectural decision recorded as an ADR | CI |
| NFR-13 | Privacy | Minimal personal data; IP addresses kept for 30 days; account deletion anonymises data | Deletion test |

## 5. Architecture

### 5.1. Components

A modular monolith: the API process and the worker process share PostgreSQL and Redis. The waiting room is a separate module with its own Redis key space, so it can move to its own process without code changes.

```mermaid
flowchart TB
  C[Customer · Scanner · Partner] --> N[Nginx: TLS, limits]
  N --> API[FastAPI API]
  N --> Q[Waiting room]
  API --> PG[(PostgreSQL 18)]
  API --> R[(Redis 8)]
  Q --> R
  W[arq worker] --> PG
  W --> R
  API --> PAY[Monobank · Binance Pay]
  W --> PAY
  PAY -. webhooks .-> N
  API --> EXT[Turnstile · Google · GitHub]
  W --> SMTP[Email]
```

### 5.2. Buying a reserved seat

```mermaid
sequenceDiagram
  actor B as Customer
  participant A as API
  participant D as PostgreSQL
  participant M as Monobank
  B->>A: POST /holds
  A->>D: INSERT seat_holds
  D-->>A: ok / conflict
  A-->>B: 201 held or 409
  B->>A: POST /orders
  A->>D: order PENDING_PAYMENT
  B->>A: POST /payments
  A->>M: invoice/create
  M-->>A: pageUrl
  A-->>B: pageUrl
  M->>A: webhook, X-Sign
  A->>A: verify signature
  A->>D: event, PAID, SOLD
  A-->>M: 200
```

### 5.3. Order states

```mermaid
stateDiagram-v2
  [*] --> PENDING_PAYMENT: order from hold
  PENDING_PAYMENT --> PAID: signed webhook, amount matches
  PENDING_PAYMENT --> EXPIRED: hold expired
  PENDING_PAYMENT --> FAILED: payment declined
  FAILED --> PENDING_PAYMENT: retry while hold is alive
  PAID --> REFUND_PENDING: refund requested
  REFUND_PENDING --> REFUNDED: provider confirmed
  REFUND_PENDING --> PAID: refund declined
  EXPIRED --> [*]
  REFUNDED --> [*]
```

### 5.4. Seat state for a show

```mermaid
stateDiagram-v2
  [*] --> AVAILABLE
  AVAILABLE --> HELD: hold
  HELD --> AVAILABLE: hold expired or cancelled
  HELD --> SOLD: order paid
  SOLD --> AVAILABLE: refund
  AVAILABLE --> BLOCKED: closed by admin
  BLOCKED --> AVAILABLE: reopened by admin
```

### 5.5. Waiting room

```mermaid
flowchart TD
  A[User signed in and passed captcha] --> B{Has the sale started?}
  B -- no --> C[Waiting room]
  B -- yes --> E[Back of the queue by arrival time]
  C --> D[Sale starts: random positions for everyone in the room]
  D --> F[Queue in a Redis sorted set]
  E --> F
  F --> G[Admission in batches at N per minute]
  G --> H[Signed pass valid for 10 minutes]
  H --> I[Seat hold checks the pass]
```

### 5.6. Entry validation

```mermaid
sequenceDiagram
  participant Sc as Scanner
  participant A as API
  participant D as PostgreSQL
  Note over Sc,A: 2 hours before the show
  Sc->>A: GET /scanner/shows/{id}/bundle
  A-->>Sc: public keys, show tickets, voided tickets
  Note over Sc: At the entrance
  Sc->>Sc: verify Ed25519 signature and TOTP code
  alt online
    Sc->>A: POST /scanner/scans
    A->>D: INSERT scans (UNIQUE ticket_id)
    A-->>Sc: admitted or already admitted
  else offline
    Sc->>Sc: record the scan locally
    Sc->>A: sync later, conflicts go to the report
  end
```

### 5.7. Code layers

| Layer | Responsible for | Must not |
| --- | --- | --- |
| `api` (routers) | HTTP: validation, status codes, dependencies | Write SQL, call providers |
| `services` | Business rules, transactions | Know about HTTP |
| `repositories` | Database queries | Contain business rules |
| `domain` | Pure logic: seat map, best seats, state machine, signatures | Touch the network or the database |
| `integrations` | Monobank, Binance Pay, Turnstile, OAuth, SMTP | Write to the database |

## 6. Data model

### 6.1. ER diagram

**Catalogue and inventory**

```mermaid
erDiagram
  venues ||--o{ halls : has
  halls ||--o{ seat_map_versions : has
  seat_map_versions ||--o{ seats : contains
  seat_map_versions ||--o{ ga_zones : contains
  events ||--o{ shows : scheduled_as
  halls ||--o{ shows : hosts
  shows ||--o{ seat_holds : has
  seats ||--o{ seat_holds : held_in
  shows ||--o{ zone_inventory : has
```

**Customers, orders, payments, tickets**

```mermaid
erDiagram
  users ||--o{ auth_identities : has
  users ||--o{ sessions_auth : has
  users ||--o{ orders : places
  orders ||--|{ order_items : contains
  orders ||--o{ payments : paid_by
  payments ||--o{ payment_events : receives
  order_items ||--o| tickets : issues
  users ||--o{ tickets : owns
  tickets ||--o{ scans : scanned_in
  scanner_devices ||--o{ scans : records
```

### 6.2. Key tables and constraints

| Table | Purpose | Constraints and indexes |
| --- | --- | --- |
| `users` | Accounts | `UNIQUE(lower(email))`; `role` ∈ {customer, scanner, admin} |
| `auth_identities` | Sign-in methods: password, Google, GitHub | `UNIQUE(provider, provider_user_id)` |
| `sessions_auth` | Sessions and refresh-token chains | Index `(user_id)`, token hash `UNIQUE` |
| `seat_map_versions` | Hall map versions | `UNIQUE(hall_id, version)`; map stored as `jsonb` |
| `seats` | Seats of a map version | `UNIQUE(map_version_id, section, row, number)` |
| `shows` | Shows | Exclusion constraint: `EXCLUDE USING gist (hall_id WITH =, tstzrange(starts_at, ends_at_with_cleanup) WITH &&)` |
| `seat_holds` | Seat holds and sales | Partial unique index `UNIQUE(show_id, seat_id) WHERE status IN ('HELD','SOLD')`; index `(expires_at) WHERE status = 'HELD'` |
| `zone_inventory` | Remaining GA capacity | `CHECK (sold + held <= capacity)` |
| `orders` | Orders | `UNIQUE(user_id, idempotency_key)`; index `(status, created_at)` |
| `payments` | Payments | `UNIQUE(provider, provider_payment_id)` |
| `payment_events` | Webhook journal | `UNIQUE(provider, event_key)` |
| `tickets` | Tickets | `UNIQUE(order_item_id, version)`; TOTP secret encrypted |
| `scans` | Entries | Partial unique index `UNIQUE(ticket_id) WHERE result = 'ADMITTED'` |
| `audit_log` | Audit | Insert-only; index `(actor_id, created_at)` |

## 7. API

Prefix `/api/v1`, JSON, errors per RFC 9457 (Problem Details). The OpenAPI specification is generated automatically and published in `docs/openapi.json`.

| Method | Path | Access | Requirements |
| --- | --- | --- | --- |
| POST | `/auth/register` | guest | AUTH-01, AUTH-06 |
| POST | `/auth/verify-email` | guest | AUTH-02 |
| POST | `/auth/login` | guest | AUTH-03, AUTH-06, AUTH-11 |
| GET | `/auth/oauth/{provider}/start`, `/auth/oauth/{provider}/callback` | guest | AUTH-04, AUTH-05 |
| POST | `/auth/refresh`, `/auth/logout` | customer | AUTH-07 |
| POST | `/auth/2fa/setup`, `/auth/2fa/verify` | customer | AUTH-08 |
| GET/DELETE | `/auth/sessions`, `/auth/sessions/{id}` | customer | AUTH-09 |
| POST | `/auth/password/forgot`, `/auth/password/reset` | guest | AUTH-10 |
| GET | `/events`, `/events/{slug}` | all | CAT-03, CAT-06 |
| GET | `/shows/{id}`, `/shows/{id}/seat-map` | all | CAT-04, CAT-07 |
| GET | `/shows/{id}/best-seats?count=N` | all | CAT-08 |
| POST | `/shows/{id}/queue/join`, GET `/shows/{id}/queue/me` | customer | QUE-01 – QUE-05 |
| POST/DELETE | `/shows/{id}/holds`, `/holds/{id}` | customer | INV-01 – INV-06 |
| POST/GET | `/orders`, `/orders/{id}` | customer | ORD-01 – ORD-05 |
| POST | `/orders/{id}/payments` | customer | PAY-01, PAY-02 |
| POST | `/orders/{id}/refund` | customer | PAY-07, PAY-09 |
| GET | `/tickets`, `/tickets/{id}/qr` | customer | TIX-01, TIX-04 |
| POST | `/tickets/{id}/transfer` | customer | TIX-05 |
| POST | `/webhooks/monobank`, `/webhooks/binance-pay` | provider | PAY-03 – PAY-05 |
| GET | `/.well-known/ticket-keys.json` | all | TIX-03 |
| GET | `/scanner/shows/{id}/bundle` | scanner | SCN-03 |
| POST | `/scanner/scans`, `/scanner/sync` | scanner | SCN-02, SCN-04 |
| * | `/admin/...` | administrator | ADM-01 – ADM-05 |
| GET | `/partner/v1/schedule`, `/partner/v1/availability` | partner | API-01 – API-03 |
| GET | `/health/live`, `/health/ready`, `/metrics` | internal | NFR-09 |

## 8. Algorithm analysis

For every task below: describe the algorithm, state its time and space complexity (Big-O), implement at least two variants, compare them by measurement and record the conclusion in `docs/analysis/A-xx.md`. Notation: N — seats in a hall, R — rows, S — seats per row, K — requested seats, Q — queue length, M — rows in a table.

| ID | Task | Variants to compare | Expected bound to prove or refute |
| --- | --- | --- | --- |
| A-01 | Seat map state for a show | (a) JOIN seats and holds; (b) seat bitmap in Redis; (c) cached rendered JSON | (a) O(N log M) with an index; (b) O(N) read, O(1) per seat change; (c) O(1) read, O(N) rebuild |
| A-02 | Check that K seats are free and hold them | (a) K inserts with a unique index; (b) `SELECT … FOR UPDATE` on K rows; (c) Lua script in Redis | O(K log M) in a B-tree; cost of locking under contention |
| A-03 | Best K adjacent seats | (a) brute force over all windows; (b) sliding window per row scored by distance to centre | (a) O(R · S · K); (b) O(R · S); prove the window is correct |
| A-04 | Single-seat rule (INV-05) | Check only the affected row vs the whole hall | O(S) vs O(N) |
| A-05 | Releasing expired holds | (a) full table scan; (b) index on `expires_at`; (c) delayed jobs; (d) Redis keys with TTL | (a) O(M); (b) O(log M + k); (c) O(1) per hold; measure release latency |
| A-06 | GA capacity counter | (a) conditional `UPDATE … WHERE sold + n <= capacity`; (b) `DECRBY` in Redis via Lua; (c) sharded counter | All O(1), but different throughput under contention on one row |
| A-07 | Waiting room | Redis sorted set: `ZADD`, `ZRANK`, `ZPOPMIN`; Fisher–Yates shuffle at start | Insert and rank O(log Q); shuffle O(Q); memory O(Q) |
| A-08 | Rate limiting | Fixed window, sliding log, sliding window counter, token bucket | O(1) / O(log W) / O(1) / O(1); accuracy at window edges |
| A-09 | Catalogue pagination | OFFSET vs keyset | O(offset + page) vs O(log M + page) |
| A-10 | Offline list of voided tickets on a scanner | Hash set vs Bloom filter | O(1) both; memory O(n) vs O(m) bits; false-positive rate p ≈ (1 − e^(−kn/m))^k |
| A-11 | Cost of ticket verification | Ed25519 vs HMAC vs RSA-2048 | Sign and verify time, QR size |
| A-12 | Password hashing | Argon2id parameters (memory, iterations) | Sign-in latency vs brute-force resistance; choose parameters for a 250 ms target |

## 9. Experiments

Every experiment follows one template: hypothesis, test bench (machine specs), parameters, metrics, 300+ runs per configuration, raw data in `research/E-xx/results.csv`, analysis script, charts, conclusions. Result tables are filled only with real measurements.

| ID | Question | Strategies compared | Metrics |
| --- | --- | --- | --- |
| E-01 | Double-selling a seat | No protection; partial unique index; `SELECT … FOR UPDATE`; Redis `SET NX` + index | Double sales, hold p50/p95, share of 409 |
| E-02 | Overselling a GA zone | Conditional `UPDATE`; Redis Lua; sharded counter | Oversells, throughput (holds/s) |
| E-03 | Duplicate webhook processing | No protection; unique event key; key + order lock; Redis lock with TTL | Duplicate ticket issues, response p95 |
| E-04 | High-demand sale start | No queue; queue with admission at 100, 300, 1000 per minute | 5xx errors, p95, database load, fairness of order |
| E-05 | Double entry while offline | 2, 4, 8 offline scanners; different sync intervals | Conflicts, time to detection |

## 10. Testing

### 10.1. Levels

| Level | Tool | Covers |
| --- | --- | --- |
| Unit | pytest | Pure `domain` logic: best seats, rules, state machine, signatures |
| Property-based | Hypothesis | Invariants: a seat is never in two active holds; order total equals the sum of items; a signature fails after any byte changes |
| Integration | pytest + testcontainers | Repositories and services on real PostgreSQL and Redis |
| Concurrency | pytest + `asyncio.gather` | Parallel holds, webhooks, entries |
| API | httpx `AsyncClient` | Every endpoint: success, validation errors, access control |
| Contract | Schemathesis | API fuzzing from the OpenAPI schema |
| Integrations | respx | Monobank, Binance Pay, Turnstile, OAuth — from documentation samples |
| Security | pytest | Password brute force, refresh-token reuse, forged JWT, forged webhook, IDOR (someone else's order or ticket) |
| Mutation | mutmut | Test quality for `inventory` and `tickets` |
| Load | locust | NFR-02 – NFR-04, experiments |

### 10.2. Mandatory scenarios

- Two users hold the same seat at the same moment — exactly one succeeds.
- 1,000 parallel holds on a GA zone with capacity 500 — exactly 500 are sold.
- The same webhook arrives twice in parallel — tickets are issued once.
- A webhook arrives before the payment-creation response.
- A hold expires between redirect to payment and the webhook — the order is refunded automatically.
- Reusing an old refresh token revokes every session in the chain.
- A QR screenshot older than 30 seconds fails validation.
- A ticket transferred to another user does not pass with the old QR.
- A user cannot access someone else's order, ticket or session (IDOR).

## 11. Technology stack

Versions are the latest stable releases on PyPI as of 3 December 2026. `pyproject.toml` pins a range up to the next major version; `uv.lock` fixes exact versions.

| Purpose | Component | Version |
| --- | --- | --- |
| Language | Python | 3.14 |
| Database and cache | PostgreSQL / Redis | 18 / 8 |
| Web framework | fastapi / uvicorn | 0.165.1 / 0.55.0 |
| Schemas and settings | pydantic / pydantic-settings | 2.14.4 / 2.16.4 |
| ORM and migrations | sqlalchemy / asyncpg / alembic | 2.1.9 / 0.32.0 / 1.20.1 |
| Redis and tasks | redis / arq | 8.2.0 / 0.28.0 |
| HTTP client | httpx | 0.29.0 |
| OAuth and OIDC | authlib | 1.9.11 |
| Passwords | pwdlib + argon2-cffi | 0.4.2 / 25.1.0 |
| JWT | pyjwt | 2.15.1 |
| 2FA and QR rotation | pyotp | 2.12.4 |
| Signatures | cryptography (Ed25519, ECDSA, RSA) | 51.0.0 |
| QR codes | segno | 1.6.6 |
| Email | aiosmtplib | 5.1.3 |
| Logging | structlog | 26.1.0 |
| Tests | pytest / pytest-asyncio / pytest-cov / pytest-xdist | 9.2.0 / 1.5.0 / 7.1.0 / 3.8.0 |
| Tests | hypothesis / testcontainers / respx / freezegun | 6.170.27 / 4.15.0 / 0.23.1 / 1.5.5 |
| Tests | schemathesis / mutmut / locust | 4.34.4 / 3.10.0 / 2.48.0 |
| Code quality | ruff / mypy / pre-commit | 0.17.6 / 2.4.1 / 4.7.0 |
| Tooling | uv | 0.13.12 |

## 12. Repository layout and GitHub workflow

### 12.1. Repository layout

```text
cinestage/
├── .github/                      # issue/PR templates, workflows, CODEOWNERS
├── docs/
│   ├── SPEC.ru.md, SPEC.en.md   # this document
│   ├── adr/                      # architecture decisions
│   ├── analysis/                 # A-01 … A-12
│   ├── security.md               # OWASP ASVS checklist
│   └── openapi.json
├── research/                     # E-01 … E-05: scripts, data, charts
├── src/cinestage/
│   ├── api/                      # routers by domain
│   ├── services/
│   ├── repositories/
│   ├── domain/                   # seatmap, best_seats, state_machine, tickets
│   ├── integrations/             # monobank, binance_pay, turnstile, oauth, smtp
│   ├── queue/                    # waiting room
│   ├── worker/
│   └── core/                     # config, db, redis, security, errors, logging
├── tests/                        # unit, property, integration, concurrency, api, security
├── load/                         # locust
├── migrations/
├── docker/, docker-compose.yml
├── pyproject.toml, uv.lock, Makefile
└── README.md, CHANGELOG.md, LICENSE
```

### 12.2. Working with GitHub

All work goes through GitHub: no line of code reaches `main` without an issue, a branch and a pull request. The history is public, so commit and PR hygiene is part of the project's quality.

```mermaid
flowchart TB
  I[Issue<br/>task from the spec] --> B[Branch<br/>feat/42-refresh-rotation]
  B --> C[Commits<br/>Conventional Commits]
  C --> PR[Pull request<br/>Closes #42]
  PR --> CI{CI green?}
  CI -- no --> C
  CI -- yes --> R[Code review<br/>by checklist]
  R -- changes requested --> C
  R -- approved --> M[Squash merge into main]
  M --> T[Issue closed automatically]
  T --> REL[Milestone tag and release]
```

#### Issues

- **Every task `T-xxx` from section 13 is a separate issue.** Title: `T-102: Refresh-token rotation with reuse detection`.
- **Templates** in `.github/ISSUE_TEMPLATE/`: `task.yml` (spec task), `bug.yml` (defect), `analysis.yml` (A-xx and E-xx tasks).
- **Required fields:** requirement references (`AUTH-03`, `AUTH-07`), description, acceptance criterion from the spec, sub-task checklist.
- **Labels:**
  - type: `type:feature`, `type:bug`, `type:analysis`, `type:test`, `type:docs`, `type:refactor`, `type:chore`;
  - area: `area:auth`, `area:catalog`, `area:inventory`, `area:orders`, `area:payments`, `area:tickets`, `area:queue`, `area:admin`, `area:infra`, `area:client`, `area:design`;
  - priority: `priority:must`, `priority:should`, `priority:could`.
- **Milestones** match M0 – M8, each with a due date and description.
- **GitHub Projects:** the CineStage Roadmap board with `Todo → In Progress → In Review → Done`. New issues and PRs land in `Todo` automatically, a linked PR moves the issue to `In Progress`, a merge moves it to `Done`; a card is moved to `In Review` by hand when the PR leaves draft.
- **A bug found along the way** becomes a new `type:bug` issue with reproduction steps and expected behaviour — not a drive-by fix inside an unrelated PR.

Example issue:

```markdown
## T-102: Refresh-token rotation with reuse detection

**Requirements:** AUTH-03, AUTH-07 · **Milestone:** M1 · **Priority:** M

### What to do
On every `POST /auth/refresh` issue a new refresh token and mark the old
one as used. Reusing an old token revokes the whole session chain.

### Acceptance criteria
- [ ] Reusing an old refresh token returns 401 and revokes the chain
- [ ] The event is recorded in the security log (AUTH-14)
- [ ] Tests: unit, API, concurrency (two parallel refreshes)
```

#### Branches

- `main` is always deployable and protected: direct pushes are blocked.
- Name format: `<type>/<issue-number>-<short-description>`, lowercase, hyphen-separated.

| Type | When | Example |
| --- | --- | --- |
| `feat/` | New feature | `feat/42-refresh-rotation` |
| `fix/` | Bug fix | `fix/57-hold-expiry-race` |
| `test/` | Tests only | `test/61-hypothesis-seat-invariants` |
| `docs/` | Documentation, ADRs | `docs/12-adr-webhook-idempotency` |
| `perf/` | Performance, experiments | `perf/70-e01-double-booking` |
| `refactor/` | Refactoring without behaviour change | `refactor/80-split-payment-service` |
| `chore/` | Infrastructure, CI, dependencies | `chore/3-ci-pipeline` |

- One branch — one issue. A branch lives no longer than a few days and is deleted automatically after merge.
- Before opening a PR the branch is updated from `main` with `git rebase main`.

#### Commits

Format — [Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <what was done>`.

- Subject in English, imperative mood, no trailing period, up to 72 characters: `add`, `fix`, `remove` — not `added` or `fixes`.
- Body after a blank line: why the change was made and what a reviewer should know. Lines up to 72 characters.
- Footer: `Refs #42` for intermediate commits; breaking changes — `BREAKING CHANGE: …`.
- One commit — one logical change. Not allowed: `fix`, `wip`, `update`, `asdf`, `final fix 2`.
- Before a PR, intermediate commits may be tidied up (`git rebase -i`) so the history reads well.

| Type | Meaning |
| --- | --- |
| `feat` | New feature |
| `fix` | Bug fix |
| `test` | Tests |
| `docs` | Documentation |
| `refactor` | Code change without behaviour change |
| `perf` | Performance |
| `build`, `ci` | Build, dependencies, CI |
| `chore` | Other maintenance |

Example of a good commit:

```text
feat(auth): rotate refresh tokens and detect reuse

Every refresh now issues a new token and marks the previous one as
used. Presenting a used token revokes the whole session chain, which
covers the stolen-token case from AUTH-07.

Tokens are stored as SHA-256 hashes; the chain is tracked by
family_id in sessions_auth.

Refs #42
```

#### Pull requests

- A PR is opened as a **draft** as soon as the branch has its first commit, and marked "Ready for review" once the checklist is done.
- **PR title** follows Conventional Commits; it becomes the commit message after squash merge.
- **Description** follows `.github/pull_request_template.md`.
- `Closes #42` in the description closes the issue on merge.
- Size — up to ~400 changed lines excluding tests; larger changes are split into several PRs.

```markdown
## What
- Rotate the refresh token on every refresh
- Revoke the chain when a used token is presented

## Why
Closes #42 · Requirements: AUTH-03, AUTH-07

## How to test
make up && make test
pytest tests/api/test_auth_refresh.py -v

## Screenshots / logs
(if applicable)

## Checklist
- [ ] Tests added, CI green
- [ ] Migration created and checked with downgrade
- [ ] OpenAPI, README, ADRs updated if needed
- [ ] No secrets or debug code
- [ ] I can explain every line of this PR
```

#### Code review

Even in a single-author project every PR is reviewed: a self-review against the checklist the day after writing, and a review by another developer where possible.

- **Reviewer checks, in order:** requirement and acceptance criterion → correctness and edge cases → security (access control, validation, secrets) → tests (do they cover failure paths) → readability and naming → performance.
- **Comments are labelled** so it is clear what is mandatory:

| Prefix | Meaning |
| --- | --- |
| `blocker:` | Must be fixed before merge |
| `suggestion:` | A proposal; the author decides |
| `question:` | A question to understand the code |
| `nit:` | Minor: typo, variable name |

- The author answers every comment: fixed (link to the commit) or why it stays as is. The thread is closed with **Resolve conversation**.
- A review ends with **Approve** or **Request changes** and a summary comment.

#### Merging and releases

- **Squash merge** only: each branch becomes one commit on `main` titled with the PR title. The history of `main` reads as a list of completed tasks.
- When a milestone closes, a `vX.Y.Z` tag is pushed and a GitHub **Release** is published with generated release notes and the `CHANGELOG.md` entry.

#### Repository settings

- **Ruleset for `main`:** no direct pushes or force pushes; PR required; required CI checks; all conversations resolved; linear history.
- `CODEOWNERS`: an owner for `src/cinestage/payments/` and `src/cinestage/tickets/`.
- **Dependabot:** weekly updates for dependencies and GitHub Actions, as separate PRs.
- **Security:** secret scanning and push protection on; `SECURITY.md` describing how to report vulnerabilities.
- Also in the repository: `CONTRIBUTING.md` (a short version of this section), `LICENSE`, a description and topics.

#### CI

CI on every PR: `ruff`, `mypy --strict`, `alembic check`, tests with coverage thresholds, gitleaks, Schemathesis. Mutation tests run nightly.

## 13. Work plan

Each milestone ends with a release tag and a `CHANGELOG.md` entry. A task is done when its acceptance criterion is met, tests exist and CI is green.

### 13.1. Milestone M0 — skeleton · `v0.1.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-001 | Repository, layout, uv, ruff, mypy, pre-commit | NFR-12 | A commit with a style error is rejected by pre-commit |
| T-002 | Docker Compose: api, worker, postgres, redis, mailpit | — | `make up` starts everything, healthchecks green |
| T-003 | CI: linter, types, tests, gitleaks | NFR-06 | CI passes on the empty project |
| T-004 | Logs with `request_id`, RFC 9457 errors, `/health/*` | NFR-09 | Every error is returned as Problem Details |

### 13.2. Milestone M1 — accounts · `v0.2.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-101 | Sign-up, email confirmation, breached-password check | AUTH-01, AUTH-02 | A breached password is rejected |
| T-102 | Sign-in, access and refresh, rotation with reuse detection | AUTH-03, AUTH-07 | Reusing an old refresh token revokes the chain |
| T-103 | Turnstile: server-side token verification | AUTH-06 | Without a valid token — 400 before any other logic |
| T-104 | Google and GitHub OAuth, linking sign-in methods | AUTH-04, AUTH-05 | Sign-in with both providers works in a test environment |
| T-105 | TOTP 2FA and backup codes | AUTH-08 | An administrator cannot sign in without the second factor |
| T-106 | Sessions, password reset, brute-force and enumeration protection | AUTH-09 – AUTH-12 | Response time for existing and non-existing email differs by < 10 ms |
| T-107 | Security event log | AUTH-14 | Every AUTH-14 event is recorded |

### 13.3. Milestone M2 — catalogue and halls · `v0.3.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-201 | Venues, halls, map versions, JSON Schema | CAT-01, CAT-02 | An invalid map is rejected with the error location |
| T-202 | Events, shows, no overlaps | CAT-03 – CAT-05 | An overlapping show is rejected by a database constraint |
| T-203 | Catalogue, search, keyset pagination | CAT-06 | Analysis A-09 done |
| T-204 | Seat map with seat states | CAT-07 | Analysis A-01 done, NFR-02 met |

### 13.4. Milestone M3 — inventory · `v0.4.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-301 | Seat holds, atomicity, per-customer limit | INV-01, INV-02, INV-06 | Experiment E-01: zero double sales |
| T-302 | GA holds | INV-03 | Experiment E-02: zero oversells |
| T-303 | Releasing expired holds | INV-04 | Analysis A-05; release latency < 15 s |
| T-304 | Single-seat rule, best seats | INV-05, CAT-08 | Analyses A-03 and A-04, property-based tests |

### 13.5. Milestone M4 — orders and payments · `v0.5.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-401 | Orders, state machine, `Idempotency-Key` | ORD-01 – ORD-05 | A test for every pair of states |
| T-402 | Monobank: invoice, webhook, ECDSA | PAY-01, PAY-03 | Forged signature — 401, database unchanged |
| T-403 | Binance Pay: order, webhook, RSA, HMAC-SHA512 | PAY-02, PAY-03 | Signature verified against the documentation sample |
| T-404 | Webhook idempotency and reconciliation | PAY-04 – PAY-06 | Experiment E-03 done |
| T-405 | Refunds: on request, bulk, partial | PAY-07 – PAY-09 | Cancelling a show refunds every paid order |

### 13.6. Milestone M5 — tickets and entry · `v0.6.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-501 | Ticket issuing, Ed25519 signature, key publication | TIX-01 – TIX-03 | Changing any byte breaks the signature (Hypothesis) |
| T-502 | Dynamic QR rotating every 15 s | TIX-04 | A QR older than 30 s is rejected |
| T-503 | Ticket transfer | TIX-05 | The old QR does not pass |
| T-504 | Scanner API, online validation | SCN-01, SCN-02, SCN-05 | Second entry rejected; p95 < 150 ms |
| T-505 | Offline mode and sync | SCN-03, SCN-04 | Analysis A-10 and experiment E-05 done |

### 13.7. Milestone M6 — waiting room · `v0.7.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-601 | Waiting room, random positions at start | QUE-01, QUE-02, QUE-05 | Analysis A-07 done |
| T-602 | Batch admission and signed passes | QUE-03 | A hold without a pass on a high-demand show — 403 |
| T-603 | Position and estimated wait | QUE-04, QUE-06 | Experiment E-04 done, NFR-04 met |

### 13.8. Milestone M7 — administration and partners · `v0.8.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-701 | Admin API, staff, devices | ADM-01 – ADM-03 | Every action appears in the audit log |
| T-702 | Reports and CSV export | ADM-04 | Report totals match the sum of payments |
| T-703 | Partner keys, quotas, rate limiting | API-01 – API-03 | Analysis A-08 done |
| T-704 | Partner webhooks | API-04 | HMAC signature verified on the receiving side |
| T-705 | Email notifications | NTF-01 – NTF-03 | A retried task never sends an email twice |

### 13.9. Milestone M8 — operations · `v1.0.0`

| ID | Task | Requirements | Acceptance criterion |
| --- | --- | --- | --- |
| T-801 | Prometheus metrics, tracing, dashboard | NFR-09 | Dashboard described in `docs/observability.md` |
| T-802 | VPS deployment: Nginx, TLS, CD on tag | NFR-07 | Tag `v1.0.0` deploys automatically |
| T-803 | OWASP ASVS security checklist | NFR-05 | All level-2 items in V2, V3, V4 closed or justified |
| T-804 | Analyses A-11, A-12; final experiment report | — | Results published in the README |
| T-805 | README, ADRs, OpenAPI | NFR-12 | A newcomer starts the project in 5 minutes |

## 14. Risks

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| The project scope is too large | high | high | Every milestone is a working release; M/S/C priorities; C tasks are deferred without regret |
| No production access to Monobank or Binance Pay | medium | high | Test tokens, provider emulators built from documentation, tests on signature samples |
| An inventory bug causes a double sale | medium | high | Database unique constraints as the last line of defence; E-01, E-02; property-based and mutation tests |
| A signature-check bug accepts a forged webhook or ticket | low | high | Signature check is the first step; tests with tampered data |
| Provider APIs change | medium | medium | Integrations behind interfaces; re-check documentation before M4 |
| Taxes and fiscal receipts not handled | high | medium | Stated as an explicit 1.0 limitation in the README |
| Ticket signing keys leak | low | high | Separate storage, rotation with `kid`, procedure in `docs/security.md` |

## 15. Acceptance criteria for 1.0

- Every **M** requirement is implemented and covered by at least one test.
- CI is green: `ruff`, `mypy --strict`, `alembic check`, tests, NFR-11 coverage thresholds, gitleaks, Schemathesis.
- Analyses A-01 – A-12 are written up in `docs/analysis/`.
- Experiments E-01 – E-05 are run; data and charts are in `research/`; conclusions are in the README.
- The security checklist is closed.
- The README lets a newcomer start the project and complete "sign up → hold → test-mode payment → QR → entry" within 15 minutes.

## 16. References

1. FastAPI Documentation — https://fastapi.tiangolo.com
2. PostgreSQL 18: Explicit Locking — https://www.postgresql.org/docs/18/explicit-locking.html
3. PostgreSQL 18: Exclusion Constraints — https://www.postgresql.org/docs/18/ddl-constraints.html
4. Leach B. Designing robust and predictable APIs with idempotency — https://stripe.com/blog/idempotency
5. Kleppmann M. How to do distributed locking — https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html
6. RFC 6238. TOTP: Time-Based One-Time Password Algorithm — https://www.rfc-editor.org/rfc/rfc6238
7. RFC 8032. Edwards-Curve Digital Signature Algorithm (EdDSA) — https://www.rfc-editor.org/rfc/rfc8032
8. RFC 9457. Problem Details for HTTP APIs — https://www.rfc-editor.org/rfc/rfc9457
9. RFC 7636. PKCE for OAuth Public Clients — https://www.rfc-editor.org/rfc/rfc7636
10. OWASP Application Security Verification Standard — https://owasp.org/www-project-application-security-verification-standard/
11. Cloudflare Turnstile: Server-side validation — https://developers.cloudflare.com/turnstile/get-started/server-side-validation/
12. monobank Acquiring API: webhooks — https://monobank.ua/api-docs/acquiring/dev/webhooks/verify
13. Binance Pay: Webhook Common Rules — https://developers.binance.com/docs/binance-pay/webhook-common
14. Ticketmaster: SafeTix — https://help.ticketmaster.co.uk/hc/en-us/articles/13756245361297-SafeTix
15. Ticketmaster: How the queue works — https://blog.ticketmaster.com/how-ticketmaster-queue-works/
16. Bloom B. H. Space/Time Trade-offs in Hash Coding with Allowable Errors. Communications of the ACM, 13(7), 1970.
17. Kleppmann M. Designing Data-Intensive Applications. O'Reilly, 2017.
