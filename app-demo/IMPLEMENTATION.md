# MVP implementation guide

A walkthrough for reading and changing the MH SmartOffer MVP yourself. You do not need to know FastAPI. Most of the logic is plain Python with dictionaries and `if` statements.

## 1. What this is

A small middleware service. You give it a booking (a PNR), a channel (`web` or `email`) and a trip stage (`booking`, `T-72h`, ...). It gives back 1-2 hero offers, a drawer of everything else, and the reasons. It runs on your laptop with fake data. It never talks to a real MAG system.

The landing page at `http://127.0.0.1:8000` leads to two demos. The **booking demo** is six pages that imitate the Malaysia Airlines booking journey, where what you type decides what MH SmartOffer recommends. The **side-by-side view** shows the current checkout (the same list for everyone) next to the checkout with MH SmartOffer for ready-made passengers.

## 2. Run it

Open a terminal in the `app-demo` folder.

| What | Command |
|------|---------|
| First time only: create the environment and install packages | `setup.cmd` |
| Start the demo, then open http://127.0.0.1:8000 | `run.cmd` |
| Run all tests | `test.cmd` |

Why `.cmd` and not `.ps1`: PowerShell on this machine blocks unsigned `.ps1` scripts (execution policy), but `.cmd` files run anyway.

If `python` is not found on your PATH, run the same steps by hand with the full path to `python.exe`:

```
<path-to-python>\python.exe -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Built and tested with Python 3.15.2, FastAPI 0.165, pytest 9.2. `requirements.txt` pins the versions.

## 3. Map of the folder

```
app-demo/
├─ app/                   The decision logic. Start reading here.
│  ├─ engine.py           decide(): the whole pipeline in one function (READ THIS FIRST)
│  ├─ booking_adapter.py  turns the booking form into the clues the rules use; detects work email
│  ├─ travel.py           demo flight search: times, stops, fares, seats left
│  ├─ explain.py          the plain-language sentences shown in the demo panel
│  ├─ errors.py           the two error types the API turns into 404 and 422
│  ├─ context_filter.py   builds the context, picks the segment, applies suppression rules
│  ├─ stock_gate.py       removes sold-out offers before ranking
│  ├─ ranker.py           scores offers using the table in config/rules.json
│  ├─ timing.py           stage rules (early/late booker, KLIA transit) and the hero count
│  ├─ moments.py          the 3 screenshot features: upgrade pop-up, travel insurance, fare freeze
│  ├─ state.py            frequency cap and dismissal list, kept in memory
│  ├─ wiring.py           the one place that picks which adapter fills which port
│  └─ main.py             the HTTP API (FastAPI) and the demo page route
├─ ports/                 The doors to the outside world
│  ├─ interfaces.py       the 7 ports (abstract classes)
│  ├─ mock.py             MVP adapters that read the fake JSON data
│  └─ finals.py           FINALS stubs. They raise NotImplementedError on purpose
├─ config/
│  ├─ rules.json          ALL decision rules and numbers (edit here, not in code)
│  └─ offers.json         the offer catalogue and prices
├─ fixtures/              fake data: pnrs, profiles, stock, travel (flights and fares), demo_travellers (form presets)
├─ ui/                    plain HTML and JavaScript, no build step
│  ├─ index.html          landing page with the glossary
│  ├─ compare.html        side-by-side view
│  ├─ assets/img/         the webp images for the cards and destination strip
│  └─ booking/            search, departing, returning, passengers, extras, review, journey
│     │                   + booking.css, booking.js (shared), flightpage.js (shared by the two flight pages)
├─ e2e/                   optional browser test (Edge) and screenshots for the report
├─ tests/                 pytest tests
├─ out/                   events.jsonl is written here (git-ignored)
├─ FINALS.md              what is a placeholder and what it needs from MAG
└─ run.cmd, setup.cmd, test.cmd, requirements.txt, pytest.ini
```

## 4. Follow one request

Read `Engine.decide()` in `app/engine.py` with this walkthrough beside it. The example is **DEMO04** (a short work trip on flight MH1106, where extra legroom is sold out) at the `booking` stage on `web`.

| Step | What happens | Where | DEMO04 result |
|------|--------------|-------|---------------|
| 1 | Check the request: channel and stage must be known | `Engine._validate` | ok |
| 2 | Read the booking and the profile | `MockPnrProvider.get_pnr`, `MockProfileProvider.get_profile` | solo adult, company email, weekday, 1.0h |
| 3 | Assign Treatment or Control (80/20 by hashing the passenger ID) | `HashExperimentAssigner.assign` | treatment |
| 4 | Build the context and pick the segment | `build_context`, `pick_segment` | short flight, company email: **S1** |
| 5 | Suppression rules remove awkward offers | `apply_suppression` | hides `infant_options` and `holiday_promo`; each removal is logged with its rule |
| 6 | Stock gate removes sold-out offers | `apply_stock_gate` | removes `extra_legroom_seat`, `legroom_lounge`, `legroom_15kg` (0 legroom seats) |
| 7 | The timing engine says which stage tables to read | `timing.score_sources` | just `booking` |
| 8 | The ranker scores what is left | `RuleRanker.rank` | preferred_seat 0.65, baggage_10kg 0.60 |
| 9 | Pick the hero cards: top 2 scoring at least 0.5 | `timing.pick_hero` | preferred_seat, baggage_10kg |
| 10 | Anti-spam: email only, at most 2 per stage | `SessionState.can_send` | not applicable on web |
| 11 | Build the answer: hero cards, drawer (everything else in stock), reasons | `_hero_card`, `_card` | drawer has 10 offers |
| 12 | Save a "decision" event | `JsonlEventSink.record` | one line in `out/events.jsonl` |

Why the answer is what it is: the ranker alone would pick `extra_legroom_seat` (0.90). The stock gate removed it first, so the next two took over. The response marks `baggage_10kg` with `promoted_after_stock_gate: true`, and the demo page shows "Promoted because a better pick is sold out". This is the "sold-out extra legroom" scenario from the mentor brief.

## 5. The decision rules, in plain words

All in `config/rules.json`.

| Key | Meaning |
|-----|---------|
| `short_flight_max_hours` | A flight up to this long is "short" (S1/S2). Longer is S3/S4. |
| `early_booker_min_days`, `late_booker_max_days` | Booked this far ahead is an early booker. Booked less than this is a late booker. |
| `hero_max`, `hero_min_score` | At most this many hero cards, each scoring at least this much. |
| `frequency_cap_per_stage` | At most this many email reminders per stage. |
| `bundle_discount_pct` | Bundles shown as hero cards get this discount. |
| `treatment_pct` | Share of passengers who get SmartOffer. The rest get the Old Way. |
| `stages` | The trip stages. `only_if` and `skip_if` switch a stage on or off for some passengers. |
| `late_booker_pull_forward` | A late booker at Booking also gets the lounge and upgrade offers from later stages. |
| `held_implies` | If the passenger already holds the key offer, the offers inside it count as held too (the legroom + 15kg bundle includes the legroom seat). |
| `suppression_rules` | "If X is true, never show these offers." `when` means all conditions. `when_any` means at least one. |
| `ranking` | The scores: `ranking[segment][stage][offer] = 0 to 1`. An empty `{}` means stay quiet on purpose. `"*"` is the fallback for any segment. |
| `reasons` | The plain-language sentence shown under each hero card. |

Segments (from `pick_segment` in `context_filter.py`):

| Segment | Rule | Dashboard row |
|---------|------|---------------|
| S5 | Connecting at KLIA | KLIA Transit / Layover |
| S4 | Long flight and a family | Long Flights, Family Holiday |
| S3 | Long flight, not a family | Long Flights, Work / Business |
| S1 | Short flight and (company email or weekday trip) | Short Flights, Work / Business |
| S2 | Short flight, personal email, weekend | Short Flights, Weekend Shopper |

## 6. How "quiet" works

"Quiet" means no hero card. It is a normal answer, never an error. The response has `quiet: true` and a `quiet_reason`. There are four reasons:

| Reason | Example |
|--------|---------|
| The stage does not apply to this passenger | A late booker at T-72h, or a non-transit passenger at `pre_landing` |
| Nothing is relevant here on purpose | Weekend shopper at Booking (`ranking.S2.booking` is `{}`) |
| Everything relevant was removed or scored low | Sold out, already held, dismissed |
| The reminder limit was reached | The third email at the same stage |

Quiet only removes the hero cards. On `web` the drawer is still full, so nothing is ever blocked ("Prioritise, Don't Delete").

## 7. The ports

`ports/interfaces.py` lists seven doors. The decision logic only talks to these.

| Port | MVP adapter (in `mock.py`) | FINALS stub (in `finals.py`) |
|------|----------------------------|------------------------------|
| `PnrProvider` | reads `fixtures/pnrs.json` | `AlteaPnrProvider` |
| `InventoryProvider` | reads `fixtures/stock.json` | `AlteaInventoryProvider` |
| `ProfileProvider` | reads `fixtures/profiles.json` | `MabelProfileProvider` |
| `Ranker` | `RuleRanker` in `app/ranker.py` | `TrainedModelRanker` |
| `ExperimentAssigner` | `HashExperimentAssigner` | `AnalyticsExperimentAssigner` |
| `EventSink` | `JsonlEventSink` writes `out/events.jsonl` | `MabelEventSink` |
| `RewardService` | `EnrichPointsRewardService` | `EnrichOrValueStoreRewardService` |

`app/wiring.py` is the only file that connects a port to an adapter. Switching to a real system later means editing that one file plus the adapter.

## 8. The API

| Call | Purpose |
|------|---------|
| `POST /decide` | Body: `pnr_id`, `channel` (`web`, `app`, `email`), `stage`. Demo-only extras: `stock_override` (for example `{"extra_legroom": 0}`) and `force_group` (`treatment` or `control`). |
| `POST /events` | Body: `pnr_id`, `offer_id`, `type` (`viewed`, `clicked`, `drawer_opened`, `dismissed`, `bought`, `refunded`). A `dismissed` event stops that offer being promoted again. |
| `GET /scenarios` | The six demo passengers. |
| `GET /stages` | The trip stages. |
| `POST /reset` | Demo only. Clears the frequency cap and the dismissals. |
| `POST /decide` with `booking` | The booking demo sends the whole form instead of `pnr_id`. Also accepts `preview: true`. |
| `POST /detect-email` | Does this email look like a work email? |
| `POST /travel/search`, `GET /travel/airports` | Flights and fares for the booking demo. |
| `GET /demo-travellers` | The seven presets that fill the form. |
| `GET /docs` | FastAPI's built-in page where you can try every call in the browser. |

Try it in PowerShell while `run.cmd` is running:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/decide -Method Post -ContentType 'application/json' `
  -Body '{"pnr_id":"DEMO04","channel":"web","stage":"booking"}' | ConvertTo-Json -Depth 5
```

Response shape (fields you will see most):

```json
{
  "decision_id": "d-0001", "group": "treatment", "segment": "S1",
  "stage": "booking", "channel": "web",
  "quiet": false, "quiet_reason": null,
  "hero": [ { "offer_id": "preferred_seat", "title": "...", "from_myr": null,
              "price_note": "price to confirm", "bundle": false,
              "reason": "A preferred seat for this trip", "score": 0.65,
              "promoted_after_stock_gate": false } ],
  "drawer": [ { "offer_id": "extra_baggage", "title": "Extra baggage", "from_myr": 89.64 } ],
  "suppressed": [ { "offer_id": "infant_options", "rule": "solo_adult_no_infant", "label": "..." } ],
  "removed_by_stock": ["extra_legroom_seat", "legroom_lounge", "legroom_15kg"],
  "upgrade_reward": null
}
```

Errors: unknown PNR gives 404, an invalid channel/stage/event type gives 422, a PNR missing a field gives 422 naming the field.

## 9. The six demo passengers

| PNR | Segment | Story | Try this |
|-----|---------|-------|----------|
| DEMO01 | S1 | Corporate 1-2h hop KUL-SIN | Booking: extra legroom. T-24h: Golden Lounge. |
| DEMO02 | S2 | Weekend shopper KUL-BKK | Booking: quiet. T-24h: 10kg baggage. |
| DEMO03 | S5 | KLIA transit, 5h layover | `pre_landing`: 3-hour lounge pass. |
| DEMO04 | S1 | Same as DEMO01 but flight MH1106 has 0 legroom seats | Booking: swap to preferred seat and 10kg baggage. |
| DEMO05 | S4 | Family with an infant, KUL-NRT, booked 120 days ahead | Booking: seats together and a discounted bundle. T-14d: trip-prep step. |
| DEMO06 | S3 | Holds the legroom + 15kg bundle | T-72h: MHupgrade with an Enrich Points reward. |

In the demo page, tick "Extra legroom sold out" on DEMO01 to see the same swap live.

## 10. Tests

`test.cmd` runs 129 tests in about a second. Each file covers one part:

| File | Covers |
|------|--------|
| `test_context_filter.py` | Each suppression rule, held offers, the five segments |
| `test_stock_gate.py` | Sold-out removal, the swap to the next best offer, bundles that contain legroom |
| `test_timing.py` | The four stages, early and late bookers, KLIA transit, frequency cap, dismissals, hero limit |
| `test_experiment.py` | The 80/20 split, stable assignment, the Control (Old Way) response and its prices |
| `test_scenarios.py` | The mentor brief scenarios checked against the demo data |
| `test_api.py` | Response fields, web vs email, 404 and 422 errors, events, reset, the demo page |
| `test_booking.py` | Work-email detection, the form-to-clues adapter, flight search, the new endpoints, preview mode, and all seven demo travellers |

To write a new test, copy one from `test_timing.py`. `make_engine([base_pnr(...)])` in `conftest.py` builds an engine with a fake passenger you define in one line, so you can test any situation without editing the fixtures.

## 11. Things to try

1. In `rules.json`, set `hero_max` to `1`, reload the page, and see only one hero card.
2. In `rules.json`, change `S2.booking` from `{}` to `{ "preferred_seat": 0.7 }` and watch the weekend shopper stop being quiet at Booking. Run `test.cmd` and see which test fails. That test records the mentor-brief behaviour.
3. In `fixtures/stock.json`, set `golden_lounge` to `0` and look at DEMO01 at T-24h.
4. In `fixtures/pnrs.json`, change DEMO01's `cabin` to `business` and look at T-24h. The lounge rule hides the lounge.
5. Add a new suppression rule in `rules.json` and add a test for it.

## 12. What is an assumption

Every number in `rules.json` is a team assumption unless the mentor guidance file says otherwise. The list is in `.kiro/specs/mh-smartoffer/mentor-guidance.md`, Section 4, with the config key to change for each one.

Other points to know:

- Offers named only in the mentor brief (extra legroom seat, preferred seat, seats together, 10kg return baggage, 3-hour lounge pass, MHupgrade, Journify ride) have no price in our sources, so they show "price to confirm".
- Only bundles shown as hero cards get the 15% discount. The drawer shows list prices.
- Suppression removes offers that are meaningless for the passenger (already included, already held, not applicable). Everything else stays in the drawer.
- State (frequency cap, dismissals) lives in memory and resets when the server restarts.
- The booking demo is tested in a real browser (`e2e.cmd`, Edge) for every demo traveller. A human click-through is still worth doing, mainly to judge the wording. Report anything confusing.
- Flights, times, fares and seats left in the booking demo are made up (`fixtures/travel.json`). Only the Alor Setar example and the three fare-family price steps come from the research screenshot.
- The `RM 4.2M` Year-1 cost in the proposal is the production estimate. It does not include this student MVP.

## 13. The booking demo pages

The pages under `ui/booking/` imitate the Malaysia Airlines booking journey. They are plain HTML and JavaScript. Every page asks the same API as before.

### The pages

| Step | File | What it does |
|------|------|--------------|
| 1 | `search.html` | Demo traveller buttons fill the form. A destination image strip. Validates dates and passenger counts |
| 2a | `departing.html` | The departing flight. Lists all options with Economy Value/Basic/Flex and Business. On Done, asks the middleware about the upgrade pop-up |
| 2b | `returning.html` | The returning flight (return trips only). Same, and the pop-up is suppressed if it already showed |
| 3 | `passengers.html` | Details form in a side panel. The Enrich sign-up prompt is hidden for members. Calls `POST /detect-email` as you type |
| 4 | `extras.html` | Calls `POST /decide`. Recommended for you (with images), All add-ons, a Fare Freeze toggle, a switch to the current checkout |
| 5 | `review.html` | Summary, plus a travel-insurance step the middleware shows or hides. "Continue to payment (demo)" makes a booking reference |
| 6 | `journey.html` | Calls `POST /decide` for every moment before the trip, once for the website and once for email, with `preview: true` |

The two flight pages share `flightpage.js` (called with `"departing"` or `"returning"`). Shared code: `booking.css` (look and feel) and `booking.js` (the `MH` helper object: page frame, demo panel, saved booking, image helper, API calls, including `popupDecide`, `insuranceDecide`, `fareFreezeDecide`). The booking lives in the browser's `sessionStorage` under the key `mh_demo_v1`. Closing the tab clears it.

### The three screenshot features

`app/moments.py` holds three decisions, each reading thresholds from `config/rules.json`:

| Feature | Endpoint | Shown when | Hidden when |
|---------|----------|------------|-------------|
| Upgrade pop-up | `POST /flight-popup` | A Value/Basic fare was chosen and it has not shown yet | Flex/Business chosen, already shown this booking, or closed by the passenger |
| Fare Freeze | `POST /fare-freeze` | Booked at least 7 days ahead | Within a few days of departure |
| Travel insurance | `POST /travel-insurance` | A newer or occasional traveller | A Gold/Platinum member, or one who already holds insurance |

To change any threshold, edit `config/rules.json` (`flight_popup`, `fare_freeze`, `travel_insurance`). No code change is needed.

### How what you type reaches the rules

```
form on the page ──▶ MH.bookingPayload()  ──▶ POST /decide { booking: {...} }
                                                  │
                          app/booking_adapter.py  ▼   booking_to_pnr()
                      turns it into the same clues the fixture passengers have
                                                  │
                                    the same pipeline as before (engine.decide)
```

| Clue | Where it is worked out |
|------|------------------------|
| Work or personal email | `classify_email()` in `booking_adapter.py`, using the lists in `rules.json` |
| Short or long flight, connection at KLIA, flight number | `travel.search()` in `travel.py`, from `fixtures/travel.json` |
| Weekday or weekend, days before departure | `booking_to_pnr()`, from the departure date and today's date |
| Solo adult, family, has infant | `booking_to_pnr()`, from the passenger counts |
| Business or Economy, what the fare already includes | `booking_to_pnr()`, from the fare you chose and `fare_includes` in `rules.json` |
| Enrich tier | `fixtures/profiles.json` by Enrich number. The demo tool can override it |

The response also carries `explanations`, `segment_name`, `stage_label` and `context`. The demo panel prints those sentences, so the wording lives in `app/explain.py`, `config/rules.json` (`stages`, `segment_names`) and `app/engine.py` (quiet reasons). Fix a sentence in one place and every page follows.

### Demo travellers

`fixtures/demo_travellers.json` has seven presets. A preset holds the form values, the traveller names, and the contact details. Dates are rules like "next weekday at least 20 days ahead", worked out by `MH.resolveDate()` in the browser (and by `resolve_date()` in `tests/test_booking.py`, which must stay in step).

### The demo panel

`MH.panel()` builds the dark bar at the bottom of each page. It is fixed to the window on screen and has a Hide panel button. The demo tools (Enrich member level and the sold-out switch) are stored under `tools` in the saved booking and are applied on every API call.

### Add a demo traveller

1. Copy an entry in `fixtures/demo_travellers.json` and change the values.
2. If it uses an Enrich number, add it to `fixtures/profiles.json`.
3. Add a test next to the others in `tests/test_booking.py`.

### Add an airport or route

Add the airport to `airports` and the route to `routes` in `fixtures/travel.json`. Every route runs through KUL. A trip between two other airports becomes a connection through KUL automatically.

### The browser test

`e2e.cmd` drives Microsoft Edge through all six pages for every demo traveller (17 checks, about 15 seconds). It also fails if any internal code or jargon shows on a page, and it saves screenshots for the report to `out/screenshots/<traveller>/`. One-time setup: `.venv\Scripts\python.exe -m pip install -r requirements-e2e.txt`. It is optional. The normal `test.cmd` does not need a browser.

## 14. Glossary

| Term | Meaning |
|------|---------|
| PNR | Passenger Name Record: the booking and its data |
| Hero card | One of the top 1-2 offers shown prominently |
| Drawer | The collapsed "View all add-ons" list |
| Stock gate | The check that removes sold-out offers before ranking |
| Segment | One of five passenger groups, S1 to S5 |
| Treatment / Control | The 80% who get SmartOffer / the 20% who get the static checkout |
| Port / adapter | An interface to an outside system / the code that fills it |
| FINALS | Work that starts only if the team reaches the finals |
