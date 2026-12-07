# Design: MH SmartOffer

## Overview

MH SmartOffer is a middleware service that ranks and times ancillary offers. It sits between MAG's data and booking systems and the channels passengers already use. For each request it reads context, filters, checks stock, ranks, applies timing rules, and returns 1-2 offers.

Right now the goal is a **minimum viable prototype (MVP)** that supports the 8-slide PDF proposal due 9 December 2026, 9:00 AM. The MVP is a small working middleware that runs on a laptop with mock data. It proves the logic and produces screenshots for the slides. If the team is selected for the finals, the MVP's interfaces are already in place, so real MAG systems and a trained model can replace the mocks without a rewrite. Those later pieces are listed as **FINALS placeholders** and are not built now.

```
                         MVP (build now)                                     FINALS (placeholder only)
┌──────────────────────────────────────────────────────────┐     ┌──────────────────────────────────────┐
│ Demo UI (web) ──HTTP──▶ Middleware API                     │     │ Real channels: MH web, app, email,   │
│                         │                                  │     │ chatbot                              │
│     Context Filter → Stock Gate → Ranker → Timing Engine   │     │ Real data: Altéa API, MABEL batch    │
│                         │                                  │     │ Trained ranking model                │
│  Ports (interfaces)     ▼                                  │     │ A/B service, telemetry in MABEL      │
│  PnrProvider  InventoryProvider  ProfileProvider           │     │ Enrich Points hook, PDPA consent     │
│  Ranker  EventSink  ExperimentAssigner  RewardService      │     └──────────────────────────────────────┘
│  Mock adapters read JSON fixtures                          │
└──────────────────────────────────────────────────────────┘
```

Three deliverables share one set of numbers.

| Deliverable | Format | Owner | Input | Output |
|-------------|--------|-------|-------|--------|
| Proposal | 8 content slides + cover + references (+3 appendix), PDF | Aleeya (design), Raif (story) | This spec, research materials | Submission file |
| MVP middleware + booking demo | Small local service with mock data, plus pages that imitate the Malaysia Airlines booking journey | Afi, Alif | Scenario table, offer catalogue, rules config, research screenshots | Working demo and slide screenshots |
| Dashboard | Power BI PBIP (existing) | Zetty | `data/*.csv` | One-page before/after view |

Key decisions (from the requirements): no new passenger app, no Altéa core changes, Normal Case as headline, MVP first with finals placeholders, mentor facts are authoritative.

## MVP versus finals

The PDF is the only thing the judges score in Stage 1, so every MVP item is judged by whether it makes a slide stronger or answers a likely question.

| Area | MVP (now) | FINALS placeholder (if selected) |
|------|-----------|----------------------------------|
| Middleware | Local service, rule-based decisions | Deployed inside MAG's in-house middleware |
| PNR data | JSON fixtures (`PnrProvider` mock) | Altéa API via the same interface |
| Stock | Fixture plus a demo toggle (`InventoryProvider` mock) | Live Altéa inventory |
| Customer profile | Fixture per Enrich ID (`ProfileProvider` mock) | MABEL (Databricks) daily batch |
| Ranking | Weighted rules in `config/rules.json` | Trained model behind the same `Ranker` interface |
| Timing | Rule table, stage chosen in the demo | Event-driven triggers on real booking dates |
| Frequency cap | In-memory counters and dismissal list | Persistent per-passenger store |
| A/B test | Deterministic 80/20 hash split; Control returns the static list | MAG Analytics service and 3-month pilot |
| Telemetry | Events appended to a local file | Events into MABEL and the 8-KPI dashboard |
| Upgrade reward | Message only (`RewardService` stub) | Enrich Points hook or Value Store credit, per mentor |
| Privacy | Fixtures only, no real personal data; PDPA described in slides | Consent checks, PDPA governance, data minimisation |
| Channels | Web demo and an email preview | App, chatbot, real email |
| Security | Local only, no credentials | Authentication, audit log, MAG security review |
| Dashboard | Existing Power BI file on illustrative data | Same dashboard fed by pilot data |

Rule for scope: a FINALS item gets an interface, a stub, and a line in the roadmap. It does not get real implementation until the team is selected.

## Mentor input

The mentor, Ahmad Mirza bin Mokhtar, knows MAG and aviation better than the team. Any fact or guidance he gives is treated as correct and is never contradicted in a deliverable. If it differs from a research file or from this design, the design changes to match him.

All mentor guidance lives in one file next to this one: [`mentor-guidance.md`](mentor-guidance.md). It replaces the log that used to be here.

| Section of the file | Purpose |
|---------------------|---------|
| 1. Inbox | The team pastes raw guidance here (chat text, meeting notes, exact quotes) |
| 2. Processed guidance | Each item with date, type (verbatim or reported), a plain explanation, what it changes, and a status. M1 to M3 are already logged from the team guidebook |
| 3. Open questions | Questions to ask him (Q1 to Q8), with where each answer lands |
| 4. Assumptions | Every guess in `app-demo/config/rules.json`, with the key to change |

Workflow:

1. The team pastes guidance into the Inbox.
2. The team tells the assistant: "process the mentor inbox".
3. The assistant explains each item in plain words, updates every affected spec file, config value, and deliverable, and logs it in Section 2.
4. If an item is unclear, it is marked "needs clarification" and a question is added to Section 3. The assistant does not guess.

Precedence: mentor guidance wins over the research files, this design, and "Resolved conflicts" below.

## Resolved conflicts

These must be settled before any number reaches a deliverable. The proposed resolution is shown, and the team confirms each. If Mirza has ruled on an item, his ruling replaces the proposal.

| Finding | Conflict | Proposed resolution | Confirm with |
|---------|----------|---------------------|--------------|
| F2 | Guidebook Low/High differ from dashboard Safe/Best | Use the dashboard CSV (Safe: 60% / +2.0pp / RM 75; Best: 70% / +4.5pp / RM 95) because the model is internally consistent, and update the guidebook and slides to match. | Zetty |
| F3 | Guidebook High-case text says 70% reach but the figure matches 65% | Superseded by the F2 resolution. | Zetty |
| F4 | Enrich Points versus IATA Value Store credit | Present Enrich Points as the primary mechanism (no policy dependency). Present Value Store credit as a FINALS option. Ask Mirza; his answer decides. | Raif, Mirza |
| F5 | Four fixed triggers versus lead-time-aware triggers | Use four stages as the structure and lead-time rules as modifiers (Requirement 6.5). | Raif |
| F6 | 7 or 8 slides | Design for 8 content slides in the outline but keep slide 8 droppable. Ask Mirza or the MAG contact. | Mirza |
| F10 | Safe-case payback uses a different basis from Normal and Best | Recompute all payback values on the net-profit basis (Safe becomes 6.0 months). | Zetty |

Check for the dashboard: `Extra_Sales = 18.6M x Reach x Lift x Order`. Safe 16.7, Normal 36.0, and Best 55.7 all reconcile.

## Technology (confirmed by the team)

| Choice | Decision | Why |
|--------|----------|-----|
| Middleware language | Python with FastAPI. Built and tested on Python 3.15.2, FastAPI 0.165, pytest 9.2 (pinned in `app-demo/requirements.txt`) | The team has data analysis skills, and the rules and fixtures are easy to read and change |
| Demo UI | One static HTML page with plain JavaScript calling the API | No build step, runs offline, easy to screenshot |
| Data | JSON files in `app-demo/fixtures/` and `app-demo/config/` | No database to set up |
| Tests | `pytest` (66 tests) | Small and standard |
| Run | `app-demo/run.cmd` starts the API and serves the page | One command. `.cmd` is used because PowerShell's execution policy can block `.ps1` files on this machine |

If the team later prefers another stack, only this table changes. The ports, the API contract, and the rules config stay the same.

## Components

### Ports and mock adapters

Every outside dependency is an interface (a "port"). The MVP ships one mock adapter for each. FINALS adapters are listed but not built.

| Port | Method | MVP adapter | FINALS adapter (placeholder) |
|------|--------|-------------|------------------------------|
| `PnrProvider` | `get_pnr(pnr_id) -> Pnr` | `fixtures/pnrs.json` | Altéa PNR API |
| `InventoryProvider` | `get_stock(flight_id, offer_id) -> int` | `fixtures/stock.json` plus demo override | Altéa live inventory |
| `ProfileProvider` | `get_profile(enrich_id) -> Profile` | `fixtures/profiles.json` | MABEL daily batch |
| `Ranker` | `rank(context, candidates) -> list[Scored]` | `RuleRanker` using `config/rules.json` | Trained model |
| `ExperimentAssigner` | `assign(passenger_id) -> "treatment" or "control"` | Hash of ID, 80/20 | MAG Analytics service |
| `EventSink` | `record(event)` | Append to `out/events.jsonl` | MABEL telemetry |
| `RewardService` | `upgrade_reward(pnr) -> Reward` | Returns the Enrich Points message | Enrich hook or Value Store |

Each FINALS adapter exists as a file with the class, the method signatures, and `raise NotImplementedError("FINALS")`. This documents the hand-off without adding work.

### Context Filter (Right People)

Input: PNR and profile. Output: a segment and a suppression log.

| Signal | MVP source | Used for |
|--------|-----------|----------|
| Flight length (1-2h, 7h+) | PNR fixture | Product weighting |
| Party (solo adult, family, infant) | PNR fixture | Suppress baby options for solo adults |
| Email type (company or personal) | PNR fixture | Work versus leisure |
| Days to departure | PNR fixture and demo clock | Timing rules |
| Connection at KLIA | PNR fixture | KLIA Transit segment |
| Cabin and Enrich tier | PNR and profile fixtures | Suppress lounge for Business and Gold+ |
| Purchase history | Profile fixture | Past preference |

Segments match the dashboard rows.

| Segment | Route type | Passenger type |
|---------|------------|----------------|
| S1 | Short Flights (1-2 hrs) | Work / Business |
| S2 | Short Flights (1-2 hrs) | Weekend Shopper |
| S3 | Long Flights (7+ hrs) | Work / Business |
| S4 | Long Flights (7+ hrs) | Family Holiday |
| S5 | Long Flights (7+ hrs) | KLIA Transit / Layover |

**Features and multi-category (M4/M15, built 2026-12-05).** A passenger is described by a set of **feature tags** they can hold several of at once (`enrich_member`, `work_email`/`personal_email`, `family`, `has_infant`, `has_child`, `solo_adult`, `adult_group`, `early_booker`/`late_booker`, `connecting_klia`, `short_flight`/`long_flight`, `weekend_trip`/`weekday_trip`, `business_cabin`, `full_flight`). `context_filter.derive_features()` builds the list; `pick_segment` derives the S1..S5 reporting segment **from** the features (same five outcomes as before, so the dashboard is unchanged). The `/decide` response carries a plain `features` list and the demo panel prints it ("This passenger is described by: work email, short flight, ..."), which is how the demo answers "why was this shown". The plain labels live in `rules.json: feature_names`. The feature set itself is an open question (Q15).

Ordered suppression rules, each logged with a reason:

1. Solo adult with no infant: remove infant and baby items (M1).
2. Business cabin or Enrich Gold+: remove Golden Lounge.
3. Company email or short weekday trip: remove holiday and tour promotions.
4. No child travelling: remove child-specific offers (M11).
5. **Cannot be fulfilled (M16/M17):** remove partner offers (for example an airport ride) where the destination has no partner (`fulfilment.partner_destinations`), and hold seat/upgrade offers when the flight is nearly full (`fulfilment.full_flight_seats_left_max`). The partner list and threshold are illustrative placeholders (Q26, Q27, Q28).
6. Passenger already holds the item: remove it.

The production design splits data into a daily batch (history by Enrich ID, read at login) and a small real-time feed (stock, active trip, dismissals) to keep cloud cost low. In the MVP both come from fixtures, and the split is described in the slides.

### Stock Gate (Right Product)

Removes any offer with zero stock before ranking, so the ranker can promote the next-best item. The demo has a toggle that sets Extra Legroom to zero.

### Ranker and Bundler (Right Product)

Scores the remaining add-ons and returns the top 1-2. Weights live in `config/rules.json`, so the team or the mentor can correct them without code changes.

| Segment | Preferred offers |
|---------|------------------|
| S1 Short / Work | Extra legroom seat (Booking), Golden Lounge (T-24h) |
| S2 Short / Weekend | 10kg return-leg baggage (T-24h) |
| S3 Long / Work | Extra legroom + lounge, MHupgrade (T-72h) |
| S4 Long / Family | Seats together, extra baggage, standard seat + 10kg bundle, child meal, child baggage |
| S5 KLIA Transit | 3-hour KLIA Golden Lounge pass, KLIA Ekspres transfer |

**Child offers (M11)** — `child_meal` and `child_baggage` (illustrative prices RM 35 and RM 60) are scored in the S4 family stages and suppressed unless a child travels. **Group offers (M16)** — when the `adult_group` feature is present, `ranker.py` overlays a `group_offers` table (seats together, shared baggage bundle) on top of the segment scores, so a group no longer falls through to defaults. Both sets of values are illustrative placeholders (Q23, Q25).

Bundles get a 15% discount. Each result is `{ offer_id, score, reason, bundle }`, and the `reason` text appears in the demo. A soft-fallback card (see Timing Engine) also carries `soft: true` and a `soft_label`.

Offer catalogue from the live checkout screenshots (F1). Prices are the "From" prices shown on the site.

| Offer | From (MYR) |
|-------|-----------|
| Extra baggage | 89.64 |
| Seats | Included |
| Standard seat + 10kg extra baggage | 183.00 |
| Extra legroom seat + KLIA Golden Lounge | 183.00 |
| Golden Lounge access | 169.00 |
| Extra legroom seat + 15kg extra baggage | 215.00 |
| Special assistance | Included |
| KLIA Ekspres airport transfer | 50.00 |

"Included" items and special assistance are never ranked as upsells. Offers such as MHupgrade, the 3-hour lounge pass, and Journify rides appear in the briefs but not in the screenshots; the second mentor review (M26) gave a green light to use logical mock prices for them, so each now shows a price labelled "illustrative" (a "from" estimate where the real price varies by seat position or cabin). No card reads "price to confirm".

### Timing Engine (Dynamic Timing)

```mermaid
stateDiagram-v2
    [*] --> Booking
    Booking --> T72h
    T72h --> T24h
    T24h --> Arrival
    Arrival --> [*]
```

| Stage | Example offers | Rule |
|-------|----------------|------|
| Booking | Seats together, extra legroom | Quiet for weekend shoppers |
| T-72h | MHupgrade | Skipped for bookers under 48h, who get lounge or upgrade immediately |
| T-24h | Return-leg 10kg baggage, KLIA Golden Lounge | Main stage for S1 and S2 |
| Arrival | Journify rides, KLIA Ekspres | Destination transfer |
| Early booker (months ahead) | Trip-prep milestone at T-14d | One gentle message |
| KLIA transit | 3-hour lounge pass | Fires 12h before landing in KL |

Stage ids used by the API: `booking`, `T-14d` (early bookers only), `T-72h` (skipped for late bookers), `T-24h`, `pre_landing` (KLIA transit only), `arrival`. The four-stage diagram above is the main flow. `T-14d` and `pre_landing` are the lead-time and transit rules from the table, given their own ids so they can be tested and shown on the demo timeline.

Anti-spam: a counter allows at most 1-2 messages per stage, and a dismissal list blocks repeats of a closed or ignored offer. The MVP keeps both in memory. FINALS needs a persistent store.

**Soft fallback (M5/M10, built 2026-12-05).** When a stage applies to a passenger but nothing scores high enough to recommend (deliberate quiet), `engine._soft_fallback()` shows, on pull channels only, one gentle card chosen by the passenger's features from `rules.json: soft_fallback`, flagged `soft: true` and labelled "available, not a priority for this trip". Push channels stay fully silent, and the soft card never counts toward the reminder limit. This keeps "Prioritise, Don't Delete" honest while stopping a live demo from looking broken. The feature→offer mapping is illustrative (Q17/Q21).

### Experiment assignment

`ExperimentAssigner` hashes the passenger ID into 80% Treatment and 20% Control. For Control, the API returns the static list in the existing order (the Old Way). The same endpoint therefore produces both sides of the before-and-after view.

### Upgrade reward

Pre-bought seat and baggage bundles are currently forfeited on MHupgrade (guidebook reference 12). The MVP shows the Enrich Points message through a stub. Value Store credit is a FINALS option. The mentor's answer to F4 decides which one the proposal presents.

## API contract (MVP)

`POST /decide`

```json
{ "pnr_id": "DEMO04", "channel": "web", "stage": "booking",
  "stock_override": { "extra_legroom": 0 }, "force_group": "treatment" }
```

`channel` is `web`, `app` or `email`. `stage` is one of `booking`, `T-14d`, `T-72h`, `T-24h`, `pre_landing`, `arrival`. `stock_override` and `force_group` exist only for the demo.

Response:

```json
{
  "decision_id": "d-0001",
  "group": "treatment",
  "segment": "S1",
  "stage": "booking",
  "channel": "web",
  "quiet": false,
  "quiet_reason": null,
  "hero": [ { "offer_id": "preferred_seat", "title": "Preferred seat", "from_myr": 35.0,
              "price_note": "illustrative, from (varies by seat position)", "bundle": false, "discount_pct": null,
              "offer_price_myr": null, "score": 0.65, "promoted_after_stock_gate": false,
              "reason": "A preferred seat for this trip" } ],
  "drawer": [ { "offer_id": "extra_baggage", "title": "Extra baggage", "from_myr": 136.0 } ],
  "suppressed": [ { "offer_id": "infant_options", "rule": "solo_adult_no_infant", "label": "..." } ],
  "removed_by_stock": [ "extra_legroom_seat", "legroom_lounge", "legroom_15kg" ],
  "upgrade_reward": null
}
```

- Channel `web` or `app` returns `hero` and `drawer`. Channel `email` returns `hero` only, and `drawer` is empty.
- Control group returns `hero: []` and the eight static cards in the original order in `drawer` (email gets nothing).
- A quiet answer is a normal 200 response with `quiet: true` and a `quiet_reason`.
- Errors: unknown PNR is 404. An invalid channel, stage, group or event type is 422. A PNR with a missing field is 422 naming the field.

`POST /events` records `viewed`, `clicked`, `drawer_opened`, `dismissed`, `bought`, `refunded`. A `dismissed` event stops that offer being promoted again for that passenger.
`GET /scenarios` lists the six demo passengers. `GET /stages` lists the stages. `POST /reset` clears the demo state. `GET /demo-economics` returns the illustrative attach-rate assumptions the side-by-side view uses for its revenue tally (3E.1).

## Data flow

```mermaid
sequenceDiagram
    participant UI as Demo UI
    participant M as Middleware API
    participant P as Mock ports (fixtures)
    UI->>M: POST /decide (pnr_id, channel, stage)
    M->>P: get_pnr, get_profile, get_stock
    M->>M: assign group, filter, stock gate, rank, time
    M-->>UI: hero + drawer + suppressed + reasons
    UI->>M: POST /events (clicked, dismissed, bought)
    M->>P: append to events file
```

In FINALS the same flow runs with Altéa and MABEL adapters in place of the fixtures.

## Measurement design (for the proposal, tested in the pilot)

- Assignment: 80% Treatment, 20% Control, stable across the trip.
- Pilot: 3 months on 2-3 routes, for example KL-SIN (1-2h business) and KL-NRT (long-haul leisure). Mentor feedback on routes and guardrails replaces this proposal.
- Guardrails: CSI at or above the 84% baseline, refund rate not above Control.
- Owners: MAG Commercial Analytics and Data Science, with Product and CX sign-off.

Eight KPIs set by the mentor (M3). They are also the dashboard table.

| KPI | Dashboard column |
|-----|------------------|
| Ancillary attachment per passenger | `Buyers_Pct` |
| Ancillary RM per passenger | `Spend_Per_Pax_RM` |
| Overall route conversion rate | `Route_Conv_Pct` |
| Recommendation acceptance rate | `Offer_Accept_Pct` |
| Click-through rate | `CTR_Pct` |
| Revenue per recommendation | `Rev_Per_Offer_RM` |
| Customer satisfaction | `CSI_Pct` |
| Refund/cancellation rate | `Refund_Pct` |

## Financial model

```
Extra sales      = 18.6M pax x Reach x Lift x Avg order
Gross profit     = Extra sales x 75%
Yr1 net profit   = Gross profit - 4.2M
Yr2 net profit   = Gross profit - 1.1M
ROI (Yr1)        = Yr1 net profit / 4.2M
Payback (months) = 4.2M / (Yr1 net profit / 12)
```

ROI in the CSV matches this definition for all three scenarios (2.0x, 5.4x, 8.9x). Payback matches it for Normal (2.2) and Best (1.3). The Safe value (4.0) only matches a gross-profit basis (4.2 / (12.6 / 12) = 4.0); on the net basis it is 6.0 months. This is finding F10. Fix the Safe row before publishing, and state the formula on the slide.

| Scenario | Reach | Lift (pp) | Order (RM) | Extra sales (RM M) | Gross (RM M) | Yr1 cost | Yr1 net | Yr2 net | Payback (months) |
|----------|-------|-----------|-----------|--------------------|--------------|----------|---------|---------|------------------|
| Safe | 60% | 2.0 | 75 | 16.7 | 12.6 | 4.2 | 8.4 | 11.5 | 4.0 in CSV, 6.0 by formula |
| Normal | 65% | 3.5 | 85 | 36.0 | 27.0 | 4.2 | 22.8 | 25.9 | 2.2 |
| Best | 70% | 4.5 | 95 | 55.7 | 41.7 | 4.2 | 37.5 | 40.6 | 1.3 |

Source: `data/MH_SmartOffer_PowerBI_Profit_Model.csv`. Normal Case ties to the mentor brief (RM 36.0M extra sales, RM 22.8M net, RM 4.2M cost) and is +16.6% on RM 137M net profit. Extra RM per passenger is +RM 1.94 across 18.6M passengers and +RM 2.98 across 12.1M reachable digital passengers.

Year-1 cost split: middleware APIs RM 1.5M, bundle UI and Enrich Points hook RM 1.1M, cloud ML, MLOps and telemetry RM 1.1M per year, QA, PDPA governance and pilot RM 0.5M.

The Year-1 cost is the **production** estimate. The MVP itself is built by students at no cost and is not part of this number. The slides must say so, so the judges do not read the RM 4.2M as the price of the prototype.

## Proposal outline (8 content slides)

| Slide | Section | Content | Evidence |
|-------|---------|---------|----------|
| 1 | Executive Summary | MH SmartOffer in one picture, headline +RM 22.8M Year-1 net | Brief, guidebook |
| 2 | Problems & Opportunity | Static checkout (F1 screenshot), three pain points, MAG's 0.94% net margin and LTBP 3.0 target | MAG FY2025, The Edge |
| 3 | Research & Key Insights | airBaltic +6%, MH +90% (Amadeus), 55% irrelevant / 40% stop buying (PhocusWire), global ancillary USD 157B | Guidebook refs 4-11 |
| 4 | Proposed Solution | Right People, Right Product, Dynamic Timing, seven features, middleware architecture | Guidebook table |
| 5 | Solution in action | Four scenarios, Old Way versus SmartOffer, hero + drawer, from the MVP | MVP screenshots |
| 6 | Implementation Roadmap | MVP done, then phases, stakeholders, resources, cost split | Section below |
| 7 | Business Impact & Feasibility | Scenario chart, ROI, 8 KPIs, A/B design | Dashboard |
| 8 | Risks & Next Steps | Risks, mitigation, pilot ask | Risk table |

Cover page (team, members, university) and references page sit outside the count. Appendix (up to 3): category-level margins, segment rules, cost detail.

## Implementation roadmap (proposal content)

| Phase | Timing | Activities | Stakeholders |
|-------|--------|-----------|--------------|
| MVP (done by the team) | Before 9 Dec 2026 | Rule-based middleware on mock data, demo UI, dashboard | Student team |
| 0. Align | Month 0 | Confirm data access, PDPA review, success criteria | Digital, Commercial, Legal/PDPA |
| 1. Build | Months 1-3 | Replace mock ports with Altéa and MABEL adapters, stock gate, bundle UI, Enrich hook | Data Science, Digital, Altéa integration |
| 2. Pilot | Months 4-6 | 3-month A/B on 2-3 routes, 80/20 split | Commercial Analytics, Product, CX |
| 3. Decide | Month 7 | Review KPIs against guardrails | Senior leadership |
| 4. Scale | Months 8+ | More routes and channels, train the ranking model | All |

The timeline is a proposal and needs a check with Mirza. His answer replaces it.

## Risks and mitigation

| Risk | Mitigation |
|------|-----------|
| Privacy (PDPA) | First-party data only, no third-party tracking, PDPA governance in the cost plan |
| Offer fatigue | Frequency cap, dismissal memory, push limited to top 1-2 |
| Stale stock | Live stock gate, auto-swap |
| Integration effort | Middleware only, no Altéa core change, API-first, ports already defined in the MVP |
| Cannibalising existing sales | A/B holdout with revenue per passenger as the primary measure |
| CSI drop | Guardrail at 84%, stop rule in pilot |
| MVP mistaken for production | Label the demo "illustrative, mock data" and keep the FINALS table in the appendix |

## Booking demo (imitates the Malaysia Airlines booking pages)

The demo shows how the middleware would sit inside the real checkout. Each step is its own page under `app-demo/ui/booking/`. Everything the visitor types is sent to the middleware, which decides what to recommend. Layout and wording follow the real pages in the research screenshots, with our own styling. The Malaysia Airlines logo is shown in the booking-page header, used with permission for this demonstration only (second mentor review); every page keeps the "not the real website, illustrative mock data" banner.

### Page flow

```mermaid
flowchart LR
    A[Search flights] --> B[Departing flight]
    B -->|pop-up decision| C[Returning flight]
    C --> D[Passenger details]
    D --> E[Extra services]
    E --> F[Review and pay]
    F --> G[After booking]
    A -. demo traveller prefill .-> A
    B -. one-way: skip return .-> D
    E -. "With MH SmartOffer / Current checkout" .-> E
```

| Page | File | What the visitor does | What the middleware does |
|------|------|-----------------------|--------------------------|
| Landing | `ui/index.html` | Chooses the booking demo or the side-by-side view. Reads the glossary | Nothing |
| 1. Search flights | `booking/search.html` | Picks a demo traveller (prefills all textboxes) or fills in from, to, dates, passengers, cabin | Nothing yet. Validates dates and airports on the client |
| 2a. Departing flight | `booking/departing.html` | Picks a flight from all options, then Economy Value / Basic / Flex, or Business (which opens into the illustrative Business Saver / Business Flex sub-fares, M8), and presses Done | `POST /travel/search`; on Done, `POST /flight-popup` decides whether to show the upgrade pop-up |
| 2b. Returning flight | `booking/returning.html` | Same for the return leg (return trips only). Shows the chosen departing flight at the top | `POST /travel/search`; `POST /flight-popup` (suppressed if the pop-up was already shown) |
| 3. Passenger details | `booking/passengers.html` | Fills a side-panel form per traveller (title, names, frequent flyer programme and number) and the contact email and mobile. Enrich sign-up prompt shown only to non-members | `POST /detect-email` as the visitor types |
| 4. Extra services | `booking/extras.html` | Sees "Recommended for you" (with images) and "All add-ons", plus a Fare Freeze toggle. Adds or dismisses. Can switch to the current checkout | `POST /decide` with the full booking; `POST /fare-freeze` for the Fare Freeze toggle |
| 5. Review and pay | `booking/review.html` | Reviews the trip and add-ons, chooses travel insurance (if offered), "pays", gets a booking reference | `POST /travel-insurance` decides whether to offer insurance |
| 6. After booking | `booking/journey.html` | A horizontal timeline of the trip; each moment has three collapsible channel menus (website, email, mobile) | `POST /decide` per time point with `preview: true` for web, email and a mobile channel |
| Side-by-side | `ui/compare.html` | The comparison view in plain language, plus the judge-review evidence (3E): an illustrative revenue tally, correct-silence framing, an honest note on the weak email signal, and one success metric with two guardrails | `POST /decide` with `pnr_id`, `GET /demo-economics` |

The departing and returning pages share one script, `booking/flightpage.js`, called with the leg name. Both map to the single "Flight" step in the step bar, as on the real site. A shared `booking.css` and `booking.js` hold the header, the step bar, the demo panel, the session state, the image helper, and the API helpers. Page state is kept in the browser's `sessionStorage` (Requirement 16.15).

### Screenshot-driven features (Requirement 18)

These three middleware decisions live in `app/moments.py` and read thresholds from `config/rules.json`.

| Feature | Where | The middleware shows it when... | ...and hides it when |
|---------|-------|---------------------------------|----------------------|
| Upgrade pop-up ("Experience comfort") | After choosing a flight | A cheaper cabin (Value or Basic) was chosen and it has not been shown yet | The passenger chose Flex or Business, it was already shown this booking, or the passenger closed it. So the same deal is never pushed twice |
| Fare Freeze | Extra services page | The trip is booked at least 7 days ahead AND on a changeable fare (value/basic) where a hold is worth it (M9) | Within a few days of departure, or on an already-flexible fare, so it is not on every booking |
| Travel insurance | Payment page | A newer or occasional traveller with no sign of existing cover | A frequent flyer (Gold or Platinum), who is likely already covered, or a passenger who already holds insurance |

Each extra-service card shows an image, using the webp images supplied in the research folder and copied to `ui/assets/img/`. Offers in `config/offers.json` carry an `image` field. (The search page does not use these images.)

A shared `booking.css` and `booking.js` hold the header, the step bar, the demo panel, the session state, and the API helper. Page state is kept in the browser's `sessionStorage` (Requirement 16.15).

### Demo travellers (presets)

`fixtures/demo_travellers.json` lists seven presets. A preset only fills the textboxes (decision D10), so a visitor who types the same values gets the same result. Dates are written as rules ("next weekday at least 20 days ahead") and turned into real dates in the browser, so the demo works on any day.

| Preset | Fills in | What it shows |
|--------|----------|---------------|
| Corporate day trip | Kuala Lumpur to Singapore, 1 adult, Economy, work email, weekday, about 20 days ahead | Work email: no holiday promotion. Extra legroom while booking, lounge 1 day before flying |
| Weekend shopper | Kuala Lumpur to Bangkok, 1 adult, gmail.com, leaves on a Friday, about 10 days ahead | No recommendation while booking. 10kg baggage 1 day before flying |
| Transit at KLIA | Sydney to Kota Kinabalu through Kuala Lumpur, 5-hour layover, personal email | Lounge pass shown before landing at KLIA |
| Sold-out extra legroom | Kuala Lumpur to Penang on flight MH1106, work email | Extra legroom is sold out, so the next-best picks are promoted |
| Family long-haul | Kuala Lumpur to Tokyo (Narita), 2 adults, 1 child, 1 infant, about 120 days ahead | Seats together and a discounted bundle. Early reminder 2 weeks before flying |
| Bundle buyer | Kuala Lumpur to Tokyo, 1 adult, work email, about 30 days ahead | Add the legroom + 15kg bundle, then see the upgrade reward 3 days before flying |
| Enrich Gold member | Kuala Lumpur to Singapore, 1 adult, work email, Enrich number with Gold tier | No lounge offer, because Gold members already have lounge access |

### From form to middleware input

The middleware still works on the same clues as before. A new adapter, `app/booking_adapter.py`, builds them from the form instead of from a fixture. Everything past this step is unchanged, so the rules behave identically.

| Middleware clue | Taken from the form | How |
|-----------------|---------------------|-----|
| Flight time (short or long) | From, to | Route table in `fixtures/travel.json`. Up to 3 hours is short |
| Connecting at KLIA | From, to | True when neither end is KUL. The layover is 5 hours unless the preset sets it |
| Weekday or weekend | Departure date | Friday, Saturday and Sunday count as weekend |
| Days before departure | Departure date, today | Early booker: 60 days or more. Last-minute booker: under 2 days |
| Party | Adults, children, infants | One adult and nobody else is a solo adult. Any child or infant is a family. Has infant is true when infants is above zero |
| Work or personal email | Contact email | Personal when the domain is a known personal provider or ends in an educational suffix (lists in `rules.json`). Anything else is a work email |
| Cabin | Fare choice | Business when a Business fare is chosen (`business`, `business_saver` or `business_flex`), otherwise Economy |
| Already included add-ons | Fare family | Economy Flex already includes a free standard seat and 35kg baggage, so the seat + 10kg bundle is not offered |
| Enrich tier | Frequent flyer number | Looked up in `fixtures/profiles.json`. An unknown number counts as no tier. The demo tool can override it |
| Flight for the stock check | Flight choice | Stock is looked up per flight. Flight MH1106 has no extra legroom left |
| Add-ons already bought | Extra services page | Added items become "already held" on the after-booking page |

### API additions

| Call | Purpose |
|------|---------|
| `GET /travel/airports` | Airports for the search form |
| `POST /travel/search` | Body: `origin`, `destination`, `departure_date`. Returns flight options with times, duration, stops, seats left, and fare prices |
| `GET /demo-travellers` | The presets above |
| `POST /detect-email` | Body: `email`. Returns `email_type` (`work` or `personal`), the domain, and a plain sentence |
| `POST /decide` | Now also accepts `booking` (the form data) instead of `pnr_id`. Also accepts `preview: true`, which does not count toward the reminder limit and writes no event |
| `POST /flight-popup` | Body: `booking`, `leg`, `chosen_fare`, `seen_before`, `dismissed`. Decides whether to show the upgrade pop-up |
| `POST /travel-insurance` | Body: `booking`, `holds_insurance`. Decides whether to offer travel insurance |
| `POST /fare-freeze` | Body: `booking`. Decides whether to offer Fare Freeze |

`/decide` responses gain a `context` object (what was detected, as plain values), `segment_name` and `stage_label` (display labels), and `explanations` (full sentences for the demo panel). The codes (`segment`, `stage`) stay for the tests.

### Demo panel and demo tools

Every page has a dark "Demo panel" at the bottom with a Hide button. It never looks like part of the imitated page, so a screenshot can show the page with the panel hidden, or the page and the panel together.

- **What MH SmartOffer sees**: a list of full sentences, for example "Work email detected (acme.example), so holiday promotions are hidden."
- **Hidden for this passenger** and **Sold out and removed**: each with the reason.
- **Demo tools** (labelled demo only): Enrich tier selector, "Extra legroom is sold out" switch, and "Start again".

### Plain-language words

| Internal term (API, config, tests) | Shown to the visitor |
|------------------------------------|----------------------|
| PNR | Booking reference |
| hero cards | Recommended for you |
| drawer | All add-ons |
| Treatment | With MH SmartOffer |
| Control | Current checkout (same for everyone) |
| quiet | No recommendation right now |
| stock gate / removed_by_stock | Sold-out items removed |
| suppressed | Hidden for this passenger |
| S1 to S5 | Short trip for work, Short weekend trip, Long trip for work, Long family trip, Transit at KLIA |
| booking / T-14d / T-72h / T-24h / pre_landing / arrival | While booking, 2 weeks before flying, 3 days before flying, 1 day before flying, 12 hours before landing at KLIA, On arrival |
| MHupgrade, Journify, Enrich, KLIA | Kept, with a short description the first time they appear: cabin upgrade, airport ride, frequent flyer programme, Kuala Lumpur International Airport |

Labels come from `rules.json` (`stages[].label`, `segment_names`), so a wording fix is a one-line edit.

### Testing the demo pages

- Python tests cover the form-to-input adapter, email detection, the new endpoints, `preview`, and every preset.
- A scripted run in a real browser (Microsoft Edge, driven by Playwright) walks the whole flow from search to after-booking for each preset, checks key text, and takes screenshots for the report. Screenshots are saved to `app-demo/out/screenshots/` and are not committed.

## Dashboard design (existing)

Already built. Files: `MH_SmartOffer.pbip`, `MH_SmartOffer.SemanticModel/` (TMDL), `MH_SmartOffer.Report/` (PBIR), `data/*.csv`.

- Tables: `MH_SmartOffer_PowerBI_Pilot_Data` (10 rows: 5 segments x 2 groups), `MH_SmartOffer_PowerBI_Profit_Model` (3 scenarios), `Offer Compare`.
- Data is embedded in Power Query so the service refreshes without a gateway.
- Page: header and slicers, "See the Difference" cards, "Full-Year Profit" chain, two charts, one table.
- Work remaining: apply resolved conflicts (F2 to F4, F10), add an "illustrative data" label, and cross-check totals against the proposal.

## Folder layout (repository)

```
Stargazers-MAG-BCC/
├─ .kiro/
│  ├─ specs/mh-smartoffer/        # requirements.md, design.md, tasks.md, mentor-guidance.md
│  └─ steering/sdd-rules.md       # roles, mentor rule, workflow
├─ data/                          # dashboard CSVs (illustrative data)
├─ MH_SmartOffer.pbip, .Report/, .SemanticModel/
├─ proposal/                      # (to create) slide source, exported PDF, references.md, sources.md
├─ app-demo/
│  ├─ app/                        # engine, booking_adapter, travel, context filter, stock gate, ranker, timing, state, wiring, API
│  ├─ ports/                      # interfaces.py, mock.py (MVP), finals.py (stubs)
│  ├─ config/                     # rules.json, offers.json
│  ├─ fixtures/                   # pnrs.json, profiles.json, stock.json, travel.json, demo_travellers.json
│  ├─ ui/                         # index.html (landing), compare.html, booking/ (6 pages + shared css/js)
│  ├─ tests/                      # pytest
│  ├─ out/                        # events.jsonl (git-ignored)
│  ├─ docs/                       # CHANGELOG.md (feature guide + changelog), FLOWCHART.md, FINALS.md
│  └─ run.cmd, setup.cmd, test.cmd, e2e.cmd, requirements.txt
├─ research/            # confidential, NOT in git (listed in .gitignore)
└─ README.md
```

## Error handling and quality gates

| Situation | Behaviour |
|-----------|-----------|
| Unknown PNR ID | API returns 404 with a clear message; the UI shows it |
| Missing fixture field | API returns 422 naming the field |
| All offers removed by filters or stock | Return `quiet: true` with the reason; never an empty error |
| Two sources disagree | Resolve once in this document, then update every deliverable |
| Mentor input differs from a source | Mentor input wins; update the log and every affected deliverable |
| Number without a source | Do not publish; find a source or remove the claim |
| Dashboard and slide mismatch | Treat as a defect; fix the CSV, then the slide |
| MAG logos or images in the demo | Use only if the NDA allows; otherwise placeholders |
| Slide count above limit | Move content to appendix or merge slides |

## Testing and review strategy

- **Rule tests (`pytest`)**: one test per suppression rule, the stock gate swap, each timing rule, the 80/20 split, and the Control response.
- **Scenario tests**: each of the five scenarios produces the action in the mentor brief table.
- **Contract test**: `/decide` returns the documented fields for web and email.
- **Number check**: a script or spreadsheet recomputes extra sales, gross, net, and ROI from inputs and compares to the CSV and the slides.
- **Reconciliation**: every figure on every slide is ticked against a source in a checklist.
- **Dashboard check**: open the PBIP, refresh, test every slicer combination, confirm KPIs average and do not sum.
- **Compliance check**: slide count, cover, references, PDF export, recipients, and deadline.
- **Mentor review**: send the brief questions, record answers in the mentor log, and apply them.

## Order of work and risk

1. **Foundations**: protect confidential files, settle conflicts, update `sdd-rules.md`. Low effort, high risk if skipped.
2. **Numbers**: lock the financial model and dashboard.
3. **MVP middleware**: ports and fixtures, then rules, then API, then demo UI.
4. **Proposal**: slides from locked numbers and MVP screenshots.
5. **Pitch and Q&A**.
6. **Compliance and submission**.
7. **FINALS placeholders**: stubs and roadmap lines only. Real work starts only if selected.

## Implementation status

| Area | Status |
|------|--------|
| MVP middleware (filter, stock gate, ranker, timing, A/B, frequency cap, dismissals, reward stub) | Built |
| API: `/decide`, `/events`, `/scenarios`, `/stages`, `/reset`, `/demo-economics` | Built and checked over HTTP |
| Demo page | Built. JavaScript syntax checked. Not yet clicked through in a browser |
| Tests | 164 Python tests and 23 browser checks passing |
| FINALS stubs | Built (`ports/finals.py`), documented in `app-demo/docs/FINALS.md` |
| Walkthrough for the team | `app-demo/docs/CHANGELOG.md` (feature guide + changelog), `app-demo/docs/FLOWCHART.md` (diagrams) |
| Mentor guidance file | Created, M1 to M3 logged, Q1 to Q8 open |
| Booking demo pages (6 steps), form-to-middleware adapter, plain-language labels | Built. 23 browser checks in Edge pass, 164 Python tests pass. Needs a human click-through (task 3B.14) |
| 2026-12-03 mentor-review features (M4/M5/M15 real; M8/M9/M11/M16/M17/M20 illustrative placeholders) | Built and tested (`tests/test_meeting_features.py`, 2 browser checks). See the changelog in `mentor-guidance.md` Section 5 |
| Presentation polish (real MAG logo with permission, horizontal before-trip timeline with web/email/mobile channels) and judge-review hardening (3E: revenue tally, honest lift/email labelling, correct-silence framing, one success metric + two guardrails) | Built and tested. See the 2026-12-06 entries in `mentor-guidance.md` Section 5 |
| Slides, dashboard fixes, numbers freeze | Not started |

Differences from the first design draft, kept for traceability: two extra stages (`T-14d` for early bookers and `pre_landing` for KLIA transit) make the lead-time and transit rules testable; a sixth demo passenger shows the upgrade reward; `/stages` and `/reset` were added for the demo page; the drawer lists offers at list price and only hero bundles get the 15% discount.
