# MH SmartOffer — Features and Changelog

This is the main guide to the MH SmartOffer prototype. It explains **what each feature does** in plain words, keeps a dated **changelog** of what was built, and ends with a **technical reference** for reading and changing the code.

- New here? Read parts 1 and 2.
- Want to explain a feature to someone? Part 2 has one short section per feature.
- Changing the code? Parts 4 to 9 are the developer reference.

Everything runs on fake data on a laptop. It never touches a real Malaysia Airlines system. Every number is an illustrative team assumption unless a source says otherwise.

---

## 1. What MH SmartOffer is

Today's Malaysia Airlines checkout shows the **same eight add-on cards to everyone**, in the same order, at the same moment. Most of them do not fit the traveller, so people stop paying attention.

MH SmartOffer is a small **middleware** that sits between MAG's data and the website. For each traveller it reads the trip details, works out who they are, and returns the **top 1-2 relevant add-ons at the right moment**, with everything else still one click away. It needs no new app and no change to the booking system.

Three ideas run through it:

- **Right People** — understand the traveller from the booking, not from tracking them around the web.
- **Right Product** — rank the add-ons for this traveller, drop anything sold out, and never bury the rest.
- **Right Time** — show an offer when it is useful and stay quiet when it is not.

```
Traveller's trip details  ─▶  MH SmartOffer  ─▶  Top 1-2 add-ons + the reason for each
                                                  (everything else kept in "All add-ons")
```

---

## 2. The features, explained

Each feature below is independent. The **Config** line says where to change its numbers (no code change needed). "Illustrative" marks a value that is a placeholder until the mentor confirms the real one.

### 2.1 Understand the traveller (Right People)

From the booking alone, MH SmartOffer works out: short or long flight, travelling alone / as a group / as a family, work or personal email, how far ahead they booked, whether they change planes at KLIA, their cabin, and their Enrich tier.

It describes the traveller as a **set of feature tags** they can hold several of at once, rather than forcing them into one box. For example a traveller can be *work email + short flight + Enrich member* all at the same time. The five reporting groups (short-work, short-weekend, long-work, long-family, KLIA-transit) are then **worked out from** those tags. This is what lets the demo say, in plain words, "shown because: work email + short flight".

**Config:** `rules.json` → `feature_names`, `short_flight_max_hours`, `early_booker_min_days`, `late_booker_max_days`.

### 2.2 Hide what doesn't fit (Smart Filter)

Some add-ons are wrong for a traveller and showing them looks careless. MH SmartOffer removes, with a reason:

- Baby/infant options for a solo adult.
- Lounge offers for a Business-cabin or Enrich Gold+ traveller (they already have lounge access).
- Holiday promotions on a work trip.
- Child-only offers when no child is travelling.
- Anything the traveller already bought.
- **Offers that cannot be fulfilled** (see 2.7).

**Config:** `rules.json` → `suppression_rules`.

### 2.3 Rank, and never bury the rest (Right Product)

MH SmartOffer scores the remaining add-ons for the traveller and shows the best **1-2 as "Recommended for you"**. Everything else stays reachable in a collapsed **"All add-ons"** list. Nothing is deleted — this is the "Prioritise, Don't Delete" rule. A bundle shown as a recommendation gets a 15% discount so bundle-vs-single uptake can be compared.

Every add-on shows a price. Prices from the public checkout screenshots are exact; the rest are **logical mock prices** labelled "illustrative" (a stand-in for the demo, not a real Malaysia Airlines price). Where the real price depends on the traveller's choice, the card shows a "from" price and says it varies — for example the preferred seat (real page prices each seat position differently) and MHupgrade (depends on cabin and fare difference).

**Config:** `rules.json` → `ranking`, `hero_max`, `hero_min_score`, `bundle_discount_pct`; prices in `config/offers.json`.

### 2.4 Drop sold-out items and promote the next best (Stock Gate)

Before ranking, any sold-out add-on is removed. If the top pick is gone, the next-best one moves up and is labelled "shown because a better choice is sold out". This is the "sold-out extra legroom" scenario.

**Config:** live stock in `fixtures/stock.json`; a demo toggle sets extra legroom to zero.

### 2.5 Right moment, and no spam (Dynamic Timing)

Offers are mapped to moments in the trip: seats while booking, a cabin upgrade three days before, return-leg baggage and lounge one day before, an airport ride on arrival. Early bookers get a gentle reminder two weeks before; last-minute bookers skip the three-days-before step. At most 1-2 reminders per moment, and an offer the traveller closed is never pushed again.

**Config:** `rules.json` → `stages`, `frequency_cap_per_stage`, `late_booker_pull_forward`.

### 2.6 A gentle option instead of a blank screen (Soft Fallback)

For some travellers, staying quiet at a given moment is the **correct** answer (for example a weekend shopper while booking). But on a live demo a blank screen looks broken. So on the website — never on email or push — MH SmartOffer shows **one** gentle suggestion labelled **"available, not a priority for this trip"**, picked from the traveller's features. It is clearly not a push, and it does not count toward the reminder limit.

**Config:** `rules.json` → `soft_fallback`. *(Illustrative: the feature→offer mapping is a placeholder; see the changelog, Q17/Q21.)*

### 2.7 Only offer what can be delivered (Fulfilment-aware suppression)

An offer the traveller cannot actually get should not appear. MH SmartOffer hides, with a reason:

- **Partner offers** (for example an airport ride) at destinations where MAG has no partner yet.
- **Seat and upgrade offers** when the cabin is nearly full.

**Config:** `rules.json` → `fulfilment`. *(Illustrative: the partner list and the "nearly full" threshold are placeholders; see the changelog, Q26–Q28.)*

### 2.8 Offers for everyone on the booking (Child and Group offers)

- **Child offers** — a child meal and a child baggage allowance appear on a booking with a child, and are hidden otherwise.
- **Group offers** — a group of adults with no children sees "seats together" and a shared baggage bundle, instead of falling through to generic defaults.

**Config:** `offers.json` (the offers) and `rules.json` → `ranking`, `group_offers`. *(Illustrative offers, prices and scores; see the changelog, Q23/Q25.)*

### 2.9 Fare pages and checkout nudges (booking demo)

The booking demo imitates the real Malaysia Airlines pages. Three extra middleware decisions live here:

- **Upgrade pop-up** — offered once after choosing a cheaper cabin; never repeated, never shown to someone who already picked Flex or Business.
- **Fare Freeze** — offered only for a far-ahead booking on a changeable fare, so it is not on every booking.
- **Travel insurance** — offered to newer travellers, hidden for frequent flyers likely already covered.

Economy opens into Value / Basic / Flex, and **Business opens into Business Saver / Business Flex** the same way.

**Config:** `rules.json` → `flight_popup`, `fare_freeze`, `travel_insurance`; fares in `fixtures/travel.json`. *(Illustrative: Business sub-fares and the Fare Freeze rule are placeholders; see the changelog, Q8/Q9/Q19/Q20.)*

### 2.10 Measure it (A/B test and dashboard)

80% of travellers see MH SmartOffer, 20% see today's static checkout, so the lift can be measured. The demo records views, taps and purchases to a local file. The Power BI dashboard reports the eight KPIs the mentor set, with revenue shown as the **incremental lift over the current-checkout group**.

**Config:** `rules.json` → `treatment_pct`.

### 2.11 Prove the value, honestly (the side-by-side comparison)

The compare view (`compare.html`) is built to answer the questions a commercial reviewer asks:

- **A revenue tally.** For the same traveller it shows the expected ancillary revenue of the current checkout versus MH SmartOffer, and the per-passenger difference. This is modelled from an illustrative attach-rate assumption, not a forecast, and says so on screen.
- **Correct silence.** When a moment is deliberately quiet, the view frames it as a correct decision, not a gap. The soft fallback is labelled a demo-only courtesy, since the real site would stay silent.
- **Honest signals.** Where the trip type is guessed from the email domain, the view flags that as a weak signal and names the stronger ones a real system would use.
- **One success metric, two guardrails.** The view leads with the single success measure (extra ancillary revenue per passenger versus the holdout) and the two guardrails (CSI not below 84%, refunds not up), with the other six KPIs kept as supporting detail.

**Config:** `rules.json` → `demo_economics` (the illustrative attach rates), exposed by `GET /demo-economics`.

---

## 3. Changelog

What changed, newest first, in plain words. "Real" means fully built. "Illustrative" means it works but uses made-up stand-in values, clearly labelled on screen, until the mentor gives the real ones.

### 2026-12-08 — Second mentor review (two tidy-ups)

Two small things the mentor asked for in the second review. (164 code tests and 23 browser tests pass.)

- **Tidier trip timeline.** On the "before the trip" timeline, each channel (website, email, phone message) is now a drop-down you open one at a time, so a moment stays neat and you can focus on the channel you care about. The website channel opens by default; each summary shows the channel name and whether anything is shown or sent there.
- **No more "price to be confirmed".** The mentor gave the go-ahead to use sensible mock prices, so every add-on now shows a price, each labelled "illustrative" (a stand-in, not a real Malaysia Airlines price). Where the real price depends on the traveller's choice (which seat, which cabin), the card shows a "from" price and says it varies, for example the preferred seat starts from an estimate because the real page prices each seat position differently.

### 2026-12-06 — Made the demo easier to believe

We added five things to the side-by-side comparison so a Malaysia Airlines reviewer can trust it, not just like it. (164 code tests and 21 browser tests pass.)

- **Shows the money.** For the same traveller it now shows the expected extra-sales for the old checkout, for MH SmartOffer, and the difference between them.
- **Honest about the numbers.** That money figure is clearly marked as an estimate to be proven by a real trial, not a promise.
- **Explains silence.** When the system shows nothing on purpose, it says so and why, so an empty screen reads as a smart choice, not a bug.
- **Honest about guessing work trips.** Where we guess "work trip" from the email address, we admit that is a weak clue and list the better clues a real system would use.
- **One clear scoreboard.** It leads with the one number that decides success (extra money per passenger versus the group that keeps the old checkout) and two safety limits (keep satisfaction at or above 84%, and don't increase refunds). The other six measures stay as backup detail.

### 2026-12-06 — Made the demo look the part

- **Real Malaysia Airlines logo** on the booking pages (instead of plain text), allowed for this demo only. Every page still says clearly it is not the real website and uses mock data.
- **A proper trip timeline.** "What the traveller sees before the trip" now reads left to right across the trip (booking, 2 weeks before, 3 days before, 1 day before, before landing, on arrival). For each point it shows what would appear on the website, in an email, and as a phone message (WhatsApp, SMS or app notification). The phone message is marked "only if the traveller agreed to be contacted there." Those phone channels are stand-ins until the mentor confirms them.

### 2026-12-05 — Acted on the mentor's review (meeting 2026-12-03)

Changes the mentor asked for in the review. Some are final; some use stand-in values until he confirms the real ones.

| What changed | In plain words | Status |
|--------------|----------------|--------|
| Traveller tags | A traveller is now described by several plain tags (work email, short flight, and so on), and the group is worked out from those tags. The demo shows them. | Real |
| Gentle fallback | When a moment is deliberately quiet, the website shows one low-key "available, not a priority" option so it is not blank. Email and phone stay silent. | Real |
| Child offers | A child meal and child baggage appear when a child is travelling, and are hidden otherwise. | Illustrative |
| Group offers | A group of adults sees seats-together and a shared baggage option. | Illustrative |
| Only offer what's deliverable | Partner offers are hidden where there is no partner, and seat or upgrade offers are held back when the flight is nearly full. | Illustrative |
| Business sub-fares | Business now splits into Business Saver and Business Flex, like Economy's three fares. | Illustrative |
| Fare Freeze | Only offered for trips booked well ahead on a changeable fare, instead of on every booking. | Illustrative |
| More channels | WhatsApp, SMS and app notifications added alongside email. | Illustrative |
| Clearer KPIs | Extra revenue is now reported against the comparison group, and the dismiss rate is reported too. | Wording |

The full detail, with the mentor's questions still open, is in `.kiro/specs/mh-smartoffer/mentor-guidance.md`.

### Earlier — the starting prototype

The core engine (filter, sold-out check, ranking, timing, the 80/20 split, reminder limit, dismissals, upgrade reward), the six booking pages, the three checkout nudges (upgrade pop-up, Fare Freeze, travel insurance), the side-by-side comparison, the seven demo travellers, and the placeholder connections for the real systems (FINALS).

---

## 4. Run it

Open a terminal in the `app-demo` folder.

| What | Command |
|------|---------|
| First time only: create the environment and install packages | `setup.cmd` |
| Start the demo, then open http://127.0.0.1:8000 | `run.cmd` |
| Run all tests | `test.cmd` |
| Optional browser test (needs Microsoft Edge) | `e2e.cmd` |

Why `.cmd` and not `.ps1`: PowerShell on this machine blocks unsigned `.ps1` scripts, but `.cmd` files run anyway. If `python` is not on your PATH, use the full path to `python.exe`:

```
<path-to-python>\python.exe -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Built and tested with Python 3.15.2, FastAPI 0.165, pytest 9.2 (pinned in `requirements.txt`).

---

## 5. Map of the folder

```
app-demo/
├─ app/                   The decision logic. Start reading at engine.py
│  ├─ engine.py           decide(): the whole pipeline in one function (READ THIS FIRST)
│  ├─ booking_adapter.py  turns the booking form into the clues the rules use; detects work email
│  ├─ travel.py           demo flight search: times, stops, fares (incl. Business sub-fares), seats left
│  ├─ explain.py          the plain-language sentences and feature labels for the demo panel
│  ├─ context_filter.py   builds the context, derives features, picks the segment, applies suppression
│  ├─ stock_gate.py       removes sold-out offers before ranking
│  ├─ ranker.py           scores offers using the table in config/rules.json (+ group offers)
│  ├─ timing.py           stage rules (early/late booker, KLIA transit) and the hero count
│  ├─ moments.py          the 3 checkout nudges: upgrade pop-up, travel insurance, fare freeze
│  ├─ state.py            frequency cap and dismissal list, kept in memory
│  ├─ wiring.py           the one place that picks which adapter fills which port
│  └─ main.py             the HTTP API (FastAPI) and the demo page route
├─ ports/                 interfaces.py (7 ports), mock.py (MVP adapters), finals.py (stubs)
├─ config/                rules.json (all rules and numbers), offers.json (the catalogue)
├─ fixtures/              fake data: pnrs, profiles, stock, travel, demo_travellers
├─ ui/                    plain HTML/JS: index.html, compare.html, booking/ (6 pages + shared css/js)
├─ e2e/                   optional browser test (Edge) and screenshots for the report
├─ tests/                 pytest tests
├─ out/                   events.jsonl is written here (git-ignored)
├─ docs/                  this file, FLOWCHART.md, FINALS.md
└─ run.cmd, setup.cmd, test.cmd, e2e.cmd, requirements.txt, pytest.ini
```

A visual version of the request flow is in [`FLOWCHART.md`](FLOWCHART.md). What is a placeholder until the finals is in [`FINALS.md`](FINALS.md).

---

## 6. Follow one request

Read `Engine.decide()` in `app/engine.py` with this beside it. Example: **DEMO04** (a short work trip on flight MH1106, where extra legroom is sold out) at the `booking` stage on `web`.

| Step | What happens | Where | DEMO04 result |
|------|--------------|-------|---------------|
| 1 | Check the request: channel and stage must be known | `Engine._validate` | ok |
| 2 | Read the booking and the profile | `MockPnrProvider`, `MockProfileProvider` | solo adult, company email, weekday, 1.0h |
| 3 | Assign Treatment or Control (80/20 hash) | `HashExperimentAssigner.assign` | treatment |
| 4 | Build context, derive features, pick segment | `build_context`, `derive_features`, `pick_segment` | work email + short flight → **S1** |
| 5 | Suppression removes awkward and unfulfillable offers | `apply_suppression` | hides `infant_options`, `holiday_promo`, child offers |
| 6 | Stock gate removes sold-out offers | `apply_stock_gate` | removes extra legroom items (0 legroom seats) |
| 7 | Timing says which stage tables to read | `timing.score_sources` | just `booking` |
| 8 | Ranker scores what is left | `RuleRanker.rank` | preferred_seat 0.65, baggage_10kg 0.60 |
| 9 | Pick the top 1-2 scoring at least 0.5 | `timing.pick_hero` | preferred_seat, baggage_10kg |
| 10 | Anti-spam (push channels only) | `SessionState.can_send` | not applicable on web |
| 11 | Build the answer, or a soft fallback if quiet | `_hero_card`, `_soft_fallback`, `_card` | 2 picks + full drawer |
| 12 | Save a "decision" event | `JsonlEventSink.record` | one line in `out/events.jsonl` |

Why this answer: the ranker alone would pick `extra_legroom_seat` (0.90), but the stock gate removed it, so the next two took over, and `baggage_10kg` is marked "promoted because a better pick is sold out".

---

## 7. The decision rules, in plain words

All in `config/rules.json`. Every number is a team assumption unless a comment says it comes from the brief.

| Key | Meaning |
|-----|---------|
| `short_flight_max_hours` | A flight up to this long is "short". |
| `early_booker_min_days`, `late_booker_max_days` | Booked this far ahead = early booker; less than this = late booker. |
| `hero_max`, `hero_min_score` | At most this many recommendations, each scoring at least this much. |
| `frequency_cap_per_stage` | At most this many push reminders per moment. |
| `bundle_discount_pct` | Discount on a bundle shown as a recommendation. |
| `treatment_pct` | Share of travellers who get MH SmartOffer. |
| `feature_names` | Plain labels for the traveller feature tags (2.1). |
| `soft_fallback` | The gentle "available, not a priority" suggestion (2.6). |
| `fulfilment` | Partner destinations and the "nearly full" threshold (2.7). |
| `group_offers` | Extra scores for a group of adults (2.8). |
| `stages` | The trip moments; `only_if` / `skip_if` switch one on or off. |
| `late_booker_pull_forward` | A late booker gets later-stage offers right away. |
| `held_implies` | A held bundle also covers the offers inside it. |
| `suppression_rules` | "If X is true, never show these offers." `when` = all; `when_any` = at least one. |
| `ranking` | Scores: `ranking[segment][stage][offer] = 0..1`. Empty `{}` means stay quiet on purpose. |
| `reasons` | The sentence shown under each recommendation. |
| `flight_popup`, `fare_freeze`, `travel_insurance` | The three checkout nudges (2.9). |
| `push_channels`, `channel_names` | Delivery channels (2.10). |

The five reporting segments (derived from features in `pick_segment`):

| Segment | Derived when | Dashboard row |
|---------|--------------|---------------|
| S5 | Connecting at KLIA | KLIA Transit / Layover |
| S4 | Long flight and a family | Long Flights, Family Holiday |
| S3 | Long flight, not a family | Long Flights, Work / Business |
| S1 | Short flight and (work email or weekday) | Short Flights, Work / Business |
| S2 | Short flight, personal email, weekend | Short Flights, Weekend Shopper |

---

## 8. How "quiet" and "soft" work

"Quiet" means no pushed recommendation. It is a normal answer, never an error (`quiet: true` + a `quiet_reason`). Four reasons:

| Reason | Example |
|--------|---------|
| The moment does not apply to this traveller | A late booker three days before; a non-transit traveller at the KLIA step |
| Nothing is relevant here on purpose | A weekend shopper while booking |
| Everything relevant was removed or scored low | Sold out, already held, dismissed, unfulfillable |
| The reminder limit was reached | The third email at the same moment |

When the moment **does** apply but nothing scores high enough, the website shows one **soft** card (2.6): `soft: true`, a `soft_label`, and it stays out of email/push. Quiet never empties the "All add-ons" list on the website.

---

## 9. The ports and the API

`ports/interfaces.py` lists seven doors; the decision logic talks only to these. `app/wiring.py` binds each to an adapter. See [`FINALS.md`](FINALS.md) for the real-system plan.

| Port | MVP adapter (`mock.py`) | FINALS stub (`finals.py`) |
|------|-------------------------|---------------------------|
| `PnrProvider` | `fixtures/pnrs.json` | `AlteaPnrProvider` |
| `InventoryProvider` | `fixtures/stock.json` | `AlteaInventoryProvider` |
| `ProfileProvider` | `fixtures/profiles.json` | `MabelProfileProvider` |
| `Ranker` | `RuleRanker` (`rules.json`) | `TrainedModelRanker` |
| `ExperimentAssigner` | `HashExperimentAssigner` | `AnalyticsExperimentAssigner` |
| `EventSink` | `JsonlEventSink` → `out/events.jsonl` | `MabelEventSink` |
| `RewardService` | `EnrichPointsRewardService` | `EnrichOrValueStoreRewardService` |

Main API calls:

| Call | Purpose |
|------|---------|
| `POST /decide` | `pnr_id` or `booking`, `channel` (`web`/`app`/`email`/`whatsapp`/`sms`/`push`), `stage`. Demo extras: `stock_override`, `force_group`, `preview`. |
| `POST /events` | `pnr_id`, `offer_id`, `type` (`viewed`, `clicked`, `drawer_opened`, `dismissed`, `bought`, `refunded`). |
| `POST /flight-popup`, `/travel-insurance`, `/fare-freeze` | The three checkout nudges. |
| `POST /travel/search`, `GET /travel/airports` | Flights and fares for the demo. |
| `GET /demo-travellers`, `/scenarios`, `/stages`, `POST /detect-email`, `/reset` | Demo helpers. |
| `GET /docs` | FastAPI's built-in page to try every call. |

Errors: unknown PNR → 404; invalid channel/stage/event type → 422; a PNR missing a field → 422 naming the field.

The `/decide` response carries `hero`, `drawer`, `suppressed`, `removed_by_stock`, `features`, `context`, `explanations`, `segment_name`, `stage_label`, and the quiet/soft flags. The internal codes (`segment`, `stage`) stay for the tests; the demo pages show the plain labels.

---

## 10. The seven demo travellers

| PNR | Group | Story |
|-----|-------|-------|
| DEMO01 | S1 | Corporate 1-2h hop KUL-SIN: legroom while booking, lounge the day before |
| DEMO02 | S2 | Weekend shopper KUL-BKK: a soft option while booking, 10kg baggage the day before |
| DEMO03 | S5 | KLIA transit, 5h layover: a 3-hour lounge pass before landing |
| DEMO04 | S1 | Same as DEMO01 but legroom is sold out: swaps to the next best |
| DEMO05 | S4 | Family with an infant, booked far ahead: seats together + a discounted bundle |
| DEMO06 | S3 | Holds the legroom + 15kg bundle: upgrade with an Enrich Points reward |
| (Enrich Gold preset) | S1 | Gold member: no lounge offer, because Gold already includes it |

---

## 11. Tests

`test.cmd` runs 164 Python tests in about a second.

| File | Covers |
|------|--------|
| `test_context_filter.py` | Suppression rules, held offers, the five segments |
| `test_stock_gate.py` | Sold-out removal and the swap to the next best |
| `test_timing.py` | The moments, early/late bookers, KLIA transit, reminder cap, dismissals, soft fallback |
| `test_experiment.py` | The 80/20 split, stable assignment, the Control response |
| `test_scenarios.py` | The mentor-brief scenarios |
| `test_api.py` | Response fields, web vs email, 404/422 errors, events, reset |
| `test_booking.py` | Work-email detection, the form-to-clues adapter, flight search, the endpoints, all seven travellers |
| `test_meeting_features.py` | The 2026-12-03 review features (2.1, 2.6, 2.7, 2.8, 2.9, 2.10) |

`e2e.cmd` drives Microsoft Edge through all six booking pages for every traveller (23 checks, about 50 seconds), fails if any internal code shows on a page, and saves screenshots for the report to `out/screenshots/`.

To change a threshold or a price, edit `config/rules.json` or `config/offers.json` and re-run the tests — no code change needed. To add a demo traveller, copy an entry in `fixtures/demo_travellers.json` (and its Enrich number in `fixtures/profiles.json`) and add a test next to the others in `tests/test_booking.py`.

---

## 12. Glossary

| Term | Meaning |
|------|---------|
| PNR | Passenger Name Record: the booking and its data |
| Feature tag | A plain fact about the traveller (work email, short flight, ...); a traveller holds several |
| Segment (S1–S5) | One of five reporting groups, derived from the feature tags |
| Recommended for you / All add-ons | The top 1-2 picks / the collapsed list of everything else |
| Soft fallback | One gentle "available, not a priority" suggestion when a moment is deliberately quiet |
| Stock gate | The check that removes sold-out offers before ranking |
| Treatment / Control | The 80% who get MH SmartOffer / the 20% who get today's static checkout |
| Illustrative | A placeholder value, labelled on screen, to be replaced by the mentor's answer |
| Port / adapter | An interface to an outside system / the code that fills it |
| FINALS | Work that starts only if the team reaches the finals |
