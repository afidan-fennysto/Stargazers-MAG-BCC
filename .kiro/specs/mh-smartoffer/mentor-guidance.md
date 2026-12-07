# Mentor Guidance: Ahmad Mirza bin Mokhtar

This file is where the team records what the mentor says. It is part of the spec. The assistant reads it at the start of every session and treats everything in it as correct.

**Rule:** the mentor knows MAG and aviation better than the team and the assistant. Nothing here is argued with or corrected. If it conflicts with a research file, the design, or the assistant's earlier answer, the spec changes to match the mentor. Every number or claim in a deliverable must agree with this file.

## How to use this file

1. Paste the mentor's guidance straight into **Section 1 (Inbox)**, one item per line or block. Raw is fine: chat text, meeting notes, a voice-note summary. No need to reformat it. Add the date if you have it, and use quote marks only for his exact words.
2. Ask the assistant: "process the mentor inbox". The assistant reads each pasted item, moves it to **Section 2** with a plain-language explanation, lists what in the spec or deliverables must change, makes the changes that are clear and low-risk, and sets the status. Processed items are removed from the Inbox so it only ever holds what is still unprocessed.
3. If an item is unclear or needs a product decision the assistant must not guess (new prices, new offers, a new rule threshold), it marks the item **needs clarification** and adds a question to **Section 3**. It does not invent the answer.
4. The assistant never writes a quote as verbatim unless you pasted it as a quote.

---

## 1. Inbox (paste new guidance here)

Paste new mentor guidance below, one item per line or block. Everything here was processed on 2026-12-03 into Section 2 (M6..M13) and Section 3 (Q18..Q24), then cleared.

<!-- Example. One item per line is fine:

1. less clicks the better
2. date should default to today

Or a fuller block:

**Date:** 2026-12-01
**Channel:** WhatsApp / meeting / email
**What he said:** "exact words in quote marks" or a plain summary without quote marks
**Context:** (optional) what we asked him

-->

---

## 2. Processed guidance

Each entry below records what was said, what it means in plain words, what it changes, and its status. Status is one of: `applied`, `applied (illustrative)`, `needs clarification`, `superseded`.

**Status at a glance** (details in the entries that follow):

| Item | Topic | Status | Waiting on |
|------|-------|--------|-----------|
| M1 | No baby/infant offers for a solo adult | applied | — |
| M2 | Build our own segments in MABEL | applied | — |
| M3 | Eight proof-of-concept KPIs | applied | — |
| M4 / M15 | Feature tags, segment derived from them (multi-category) | applied (built in code) | Q15, Q16 |
| M5 / M10 | Soft "available, not a priority" fallback | applied (built in code) | Q17, Q21 |
| M6 | Fewer clicks / frustration points | needs clarification | Q18 |
| M7 | Booking date defaults to today | applied | — |
| M8 | Business sub-fares | applied (illustrative) | Q19 |
| M9 | Fare Freeze not on every booking | applied (illustrative) | Q20 |
| M11 / M16 (child) | Child offers | applied (illustrative) | Q23 |
| M16 (group) | Group-of-adults offers | applied (illustrative) | Q25 |
| M16 / M17 | "Cannot be fulfilled" suppression (partners, capacity) | applied (illustrative) | Q26, Q27, Q28 |
| M17 | Variable → segment → rule → offer slide | needs clarification | Q27, Q28 |
| M18 | Channel coverage + ETL/segment diagram | needs clarification | Q29 |
| M19 | Incremental-vs-Control KPIs, dismiss rate | applied | — |
| M20 | WhatsApp / SMS / push channels | applied (illustrative) | Q30 |
| M21 | Repeatability / relevance / KPIs / maintenance | applied (framing) | — |
| M22 | Grade 60, demo-backup slides | applied | — |
| M23 | Stay with Python | applied | — |
| M24 | Deadline 9 Dec (target 8 Dec) | applied | — |
| M25 | Collapsible channel menus on the before-trip timeline (2nd review) | applied | — |
| M26 | Logical mock prices instead of "price to confirm" (2nd review) | applied (illustrative) | real prices later |

"Applied (illustrative)" means the feature is built and tested with placeholder values, clearly labelled on screen, to be replaced by the mentor's answer. The changelog is in Section 5.

### M1: No baby or infant offers for a solo adult

- **Date:** before 25 Nov 2026
- **Type:** reported by the team guidebook (not a verbatim quote). The guidebook credits "our mentor Mirza".
- **What was said:** Showing baby or infant options to a solo adult traveller is awkward.
- **Plain explanation:** An offer should match who is travelling. If the booking has one adult and no infant, an infant-related offer is irrelevant and looks careless.
- **Changes:** Suppression rule `solo_adult_no_infant` in `app-demo/config/rules.json`. Requirement 4.3. Guidebook feature 2 (Smart Filter).
- **Status:** applied

### M2: Build our own segments in Databricks (MABEL)

- **Date:** before 25 Nov 2026
- **Type:** reported by the team guidebook ("Following Mirza's advice").
- **What was said:** MH SmartOffer should build its own ancillary segments natively in Databricks (MABEL) instead of relying on another team's marketing segments.
- **Plain explanation:** The ancillary team should own the definition of "who is this passenger" so Right People, Right Product and Right Time stay under one team's control and do not depend on marketing's groupings.
- **Changes:** Requirement 4.6. Design: Context Filter and the FINALS `MabelProfileProvider` stub. In the MVP the segments are computed from fixtures in `context_filter.py`.
- **Status:** applied

### M3: Eight proof-of-concept KPIs

- **Date:** before 25 Nov 2026
- **Type:** reported by the team guidebook ("8 Proof-of-Concept KPIs (per Mirza)").
- **What was said:** Track ancillary attachment per passenger, ancillary RM per passenger, overall route conversion rate, recommendation acceptance rate, click-through rate, revenue per recommendation, customer satisfaction (positive and negative feedback), and refund/cancellation rates.
- **Plain explanation:** These eight numbers are how MAG will judge whether the pilot worked. The dashboard table and the A/B test report on exactly these.
- **Changes:** Requirement 9.4. Design KPI table. Dashboard metrics table.
- **Status:** applied

### M4: Describe a customer by features (tags), not one fixed segment

- **Date:** 2026-12-02
- **Type:** team decision (not a mentor quote). Raised by the team while reviewing the MVP.
- **What was said:** Instead of forcing every customer down a single 5-way branch (S1..S5), describe a customer by a set of **features** they can hold one or more of, for example: Enrich member, work email, family, has infant, early booker, late booker, connecting at KLIA, short flight, long flight, weekend trip, business cabin. The segment should then be derived from those features. This makes the logic straightforward to read and to explain ("shown because: work email + short flight").
- **Plain explanation:** A customer is a checklist of plain facts, not a single box. The five dashboard segments (S1..S5) stay as the outward labels for the Power BI story, but they are now *computed from* the feature set rather than hand-coded as an if/else tree. Features can also drive a gentle fallback suggestion when a segment and stage are deliberately quiet (see M5).
- **Changes:** `context_filter.py` gains a `derive_features()` step; `build_context` stores a `features` list; `pick_segment` reads features instead of raw fields. New `feature_names` block in `config/rules.json` for the plain-language labels. Design: Context Filter section. Requirement 4.6 (own segments) is unchanged in intent; this is how we compute them. The S1..S5 dashboard rows and `ranking` keys are unchanged, so the dashboard and the A/B story still line up.
- **Status:** applied and now implemented in code (2026-12-05). `context_filter.derive_features()` builds the feature list; `build_context` stores `features`; `pick_segment` reads features; `rules.json` has `feature_names`; the `/decide` response carries a plain `features` list and the extras demo panel shows "This passenger is described by: ...". See the Completed changelog (Section 5).
- **Needs mentor confirmation:** the feature list itself (Q15) and whether S1..S5 should remain the reporting unit (Q16).

### M5: A typed booking should never look broken on the demo

- **Date:** 2026-12-02
- **Type:** team decision (not a mentor quote). Raised while testing free-typed bookings (not the presets).
- **What was said:** When a visitor fills the booking form by hand (rather than picking a preset traveller), the extra-services page often shows no recommendation at all. This happens most for a short, personal-email, weekend trip, which lands in S2, and `ranking.S2.booking` is deliberately empty. To a stakeholder this looks like the system is not working.
- **Plain explanation:** Staying quiet is a real, correct answer for some customers (see "How quiet and soft work" in `app-demo/docs/CHANGELOG.md`). But in a live demo, total silence reads as a bug. The fix keeps the deliberate-quiet behaviour honest while still showing the visitor *something* and *why*: when a segment and stage score nothing, offer one gentle, clearly-labelled suggestion derived from the customer's features, shown as "not a priority for this trip, but available". Free-typed input stays enabled (we are not locking the form to presets).
- **Changes:** `engine.py` adds a feature-based gentle fallback when the treatment response would otherwise be quiet for a reason other than "stage does not apply" or "reminder limit reached". The hero card is flagged (for example `soft: true`) so the UI and the demo panel can label it plainly and not overstate it. `extras.html` / booking panel wording updated. The existing "S2 is quiet at booking" test still records the *priority* behaviour (no hard hero); a new test covers the gentle fallback. Requirement 5.4 to 5.6 ("Prioritise, Don't Delete") is extended: quiet still means no *pushed* hero, but the demo surfaces a soft option.
- **Status:** applied and now implemented in code (2026-12-05). `engine._soft_fallback()` shows one gentle, clearly-labelled "available, not a priority" card on pull channels when a stage applies but nothing scores high enough; push channels stay fully silent; the card is flagged `soft: true` with a `soft_label`. Config in `rules.json: soft_fallback`. See the Completed changelog (Section 5).
- **Needs mentor confirmation:** Q17 (is a soft "available, not a priority" suggestion acceptable, or should deliberate-quiet stay fully silent?). The soft-fallback offer mapping is illustrative (assumption A30).

### M6: Fewer clicks, fewer frustration points

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** "less clicks the better" — reduce the number of clicks and the places where a user gets stuck ("frustration clicks") across the booking demo.
- **Plain explanation:** A general UX principle for the whole demo, not one specific screen. Every extra click or dead end a user hits before they can continue is a cost. Where the demo makes someone do work the site could do for them (re-typing, re-selecting, hunting for a button), remove it. M7 (date defaults to today) is the first concrete instance of this principle, and it is applied. The rest needs the mentor to point at the exact steps that feel heavy, so we fix real friction rather than guess.
- **Changes:** Principle recorded. First concrete change is M7 below. A short friction audit of the six booking pages is queued pending the mentor naming the worst spots (Q18).
- **Status:** needs clarification
- **Needs mentor confirmation:** Q18 (which steps in the booking flow feel like too many clicks or dead ends?).

### M7: The booking date defaults to today

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote). A concrete case of M6.
- **What was said:** The departure date should default to the day the user is booking. If you book today, the site should already have today's date filled in.
- **Plain explanation:** On the search page the departure-date box started empty, so every visitor had to open the date picker and choose a day before they could search. Defaulting it to today removes that click for the common case and still lets the user change it. The field's minimum is already today, so the default is always valid.
- **Changes:** `ui/booking/search.html`: the departure-date input now defaults to today (`depart.value = MH.todayIso()`), and the Clear-form button resets it to today instead of blank. Preset travellers and a restored previous search still set their own dates, so they are unaffected. New assumption A31. No rule or API change.
- **Status:** applied

### M8: Add Business class fare categories, like Economy has

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** Add Business class categories, in the same way Economy class has categories.
- **Plain explanation:** On the flight pages, Economy opens into three selectable fare families (Value, Basic, Flex). Business currently opens into a single "Business" option with one price. The mentor wants Business to also break into selectable sub-fares the way Economy does (for example a flexible vs. a saver Business fare). We have not applied this because it needs real fare names, what each includes, and the price step for each — none of which are in our research screenshots. Inventing Business sub-fares and prices would put made-up numbers in front of stakeholders, which this file's rules forbid without the mentor's say-so.
- **Changes:** Implemented as an **illustrative placeholder** (2026-12-05), per the team's instruction to show a pretend version for the demo and clearly label it as subject to change. Business now opens into two sub-fares, Business Saver and Business Flex, mirroring Economy: `FAMILIES` block in `ui/booking/flightpage.js`, `business_steps` in `fixtures/travel.json`, `business_fares` from `travel.py`, and `business_saver`/`business_flex` accepted in `booking_adapter.py`. The names, inclusions and the RM 450 price step are made up and labelled illustrative in the UI and config. New assumption A32.
- **Status:** applied as an illustrative placeholder; real values still pending the mentor (Q19).
- **Needs mentor confirmation:** Q19 (which Business sub-fares exist, what does each include, and what is the price step for each?). Until answered, the demo shows the placeholder sub-fares, not real MAG fares.

### M9: Fare Freeze should not appear on every booking

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** The Fare Freeze service in the current checkout needs rechecking. It should not be on every booking. Revise what Fare Freeze does.
- **Plain explanation:** Fare Freeze lets a customer hold today's price for 72 hours and pay later, useful when someone is still comparing and booking well ahead. In the demo it is already hidden within a few days of departure (`min_lead_days: 7`), but the mentor's point is that it still shows too broadly: a far-ahead booking is not the same as an undecided one, and showing the hold to everyone who books early cheapens it. Two things to settle: (a) the exact rule for when it is worth showing (lead time alone, or also fare type / refundability / undecided signal), and (b) a short, correct description of what Fare Freeze does, since the mentor asked us to revise the wording. We did not change the threshold or copy yet because the new rule is a product decision. Separately we rechecked the "current checkout": Fare Freeze is only rendered when MH SmartOffer is on (`mode === "smart"` in `extras.html`), so the Control / current-experience view does not show it at all — worth confirming that is what the mentor means by "current checkout".
- **Changes:** Implemented as an **illustrative tightening** (2026-12-05). Fare Freeze is now shown only when the trip is booked at least `min_lead_days` ahead AND the chosen fare is in `fare_freeze.show_fares` (the changeable/undecided fares, currently `value`/`basic`), so it no longer appears on every booking. Added `show_fares` and `skip_reason_fare` to `config/rules.json: fare_freeze` and the fare check to `app/moments.py:fare_freeze`. Assumption A25 updated. The exact rule is still a product decision for the mentor (Q20).
- **Status:** applied as an illustrative rule; final rule and wording pending the mentor (Q20).
- **Needs mentor confirmation:** Q20 (what is the correct rule for when Fare Freeze should show, and how should its description read?). Related to the existing Q13.

### M10: Some scenarios show no ancillary offer — explain or solve it

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** The use cases need rework. Some scenarios have no ancillary offer at all, and that needs either an explanation or a solution.
- **Plain explanation:** For some customers the system deliberately shows nothing at a given stage (for example the weekend shopper at Booking, where `ranking.S2.booking` is empty). Staying quiet is a correct, designed behaviour (see "How quiet and soft work" in `app-demo/docs/CHANGELOG.md`), but to a stakeholder it reads as "the system is broken". This is exactly what M5 was meant to address with a gentle "available, not a priority" fallback. **Important inconsistency to flag:** M5 is marked `applied`, but the current code does not implement it — `engine.py` has no soft fallback, `context_filter.py` has no `derive_features()`, and `rules.json` has no `feature_names` block. So M4 and M5 are recorded as done but are not in the code. Before reworking the use cases we need the mentor to confirm the direction (M5's soft fallback, Q17) and the team needs to either implement M4/M5 or change their status. We did not change behaviour here because it depends on that decision.
- **Changes:** Implemented (2026-12-05). The soft fallback (M5) is now in `engine._soft_fallback()`, so a quiet-but-applicable stage on a pull channel shows one gentle "available, not a priority" card instead of a blank screen; push channels stay silent. The M4/M5-not-in-code inconsistency (Q22) is resolved: both are now genuinely implemented. `app-demo/docs/CHANGELOG.md` ("How quiet and soft work" and feature 2.6) documents, per quiet scenario, why it is quiet and what the soft fallback shows.
- **Status:** applied (soft fallback built); direction still to be confirmed by the mentor (Q17/Q21).
- **Needs mentor confirmation:** Q21 (for each quiet scenario, is a documented explanation enough, or do you want a visible soft fallback offer? — ties to Q17). Q22 is now closed (M4/M5 implemented).

### M11: Child offers have no solution in the current build

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** Child offers — there is no solution in the current implementation.
- **Plain explanation:** The catalogue and ranking handle infants (the `infant_options` nudge, suppressed for solo adults) and families as a group (seats together, a seat+baggage bundle, a meal upgrade), but there is no offer aimed at a **child** specifically — for example a child meal, a child baggage allowance, or child entertainment. In the family scenario the child (Gia) gets only the party-level bundle. The mentor is flagging a real product gap, not a bug. We did not add child offers because the catalogue entries, prices, and which segment/stage they belong to are all product decisions we must not invent.
- **Changes:** Implemented as **illustrative demo offers** (2026-12-05). Added `child_meal` (RM 35) and `child_baggage` (RM 60) to `config/offers.json`, both labelled "illustrative, to confirm"; scores in the S4 family ranking cells; reasons in `rules.json`; a new `has_child` feature in `context_filter.py`; and a `no_child_offers_without_child` suppression rule so child offers only appear when a child is travelling. Prices and the exact offers are placeholders. New assumption A33.
- **Status:** applied as illustrative offers; real offers and prices pending the mentor (Q23).
- **Needs mentor confirmation:** Q23 (what child-specific offers should exist, and at which stage/price?).

### M12: Many "whys" still need answering

- **Date:** 2026-12-03
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** There are so many "whys" to answer.
- **Plain explanation:** The demo must be able to justify every decision in plain language: why an offer was shown, why one was hidden, and why a scenario is quiet. The system already produces reasons (`config/rules.json: reasons`, `app/explain.py`, suppression labels, quiet reasons), so the scaffolding is there. The mentor's note means the set of answerable "whys" is not yet complete or convincing for every case. This overlaps M10 (explain quiet scenarios). To act on it we need the specific "whys" he wants answered, so we can check each one has a clear sentence and, where it does not, add it.
- **Changes:** None applied yet. Once the list of "whys" is known: fill any missing `reasons` / suppression labels / quiet reasons and make sure the demo panel surfaces them.
- **Status:** needs clarification
- **Needs mentor confirmation:** Q24 (which specific "why" questions must the demo be able to answer for the judges?).

### M13: Confirm the KPIs that show the model is working

- **Date:** 2026-12-03
- **Type:** mentor guidance (question from the mentor).
- **What was said:** What are our key performance indicators, so we know the model is working?
- **Plain explanation:** This is already answered by M3, which records the eight proof-of-concept KPIs the mentor gave earlier: ancillary attachment per passenger, ancillary RM per passenger, route conversion rate, recommendation acceptance rate, click-through rate, revenue per recommendation, customer satisfaction (positive/negative feedback), and refund/cancellation rates. They live in requirement 9.4, the design KPI table, and the dashboard metrics table. No spec change is needed; the answer is to point back to those eight. Flagging only so the team reconfirms with the mentor that these eight are still the right set and that the A/B report measures each one.
- **Changes:** None. Cross-reference to M3, requirement 9.4, design KPI table, dashboard metrics table.
- **Status:** applied (answered by M3)

### M14: Mentor review meeting (summary)

- **Date:** 2026-12-03 (review meeting with Ahmad Mirza; team: Raif, Afi, Alif, Zetty, Aleeya)
- **Type:** meeting notes (summary, not verbatim). Present: the mentor and the team.
- **What was said:** A full walkthrough of the recommendation model, the booking demo, and the business case. The mentor gave a passing grade of 60 and called the product promising. The points below are the parts that change the spec or the build; the sub-items each have their own M-number so they can be tracked.
- **Plain explanation and breakdown:** see M15 to M24 below. The headline takeaways: the demo exposed gaps in the **child, group, date, and availability** scenarios; the mentor wants the presentation to explain clearly how website variables become **segments and business rules**; he wants to know whether we cover **only website bookers or all MAG channels**, and to see the **ETL and segment-creation** story; he confirmed **multiple categories per traveller** is the right model; he listed the **KPIs** again (clicks, purchases, incremental revenue, dismissals, refunds) and asked us to explain the **proof-of-concept vs control** comparison; he raised **more delivery channels** (email, app/web push, WhatsApp, SMS, chatbot) and **static ancillaries vs dynamic bundles**; he stressed **repeatability, business relevance, measurable KPIs, and maintenance**; and he advised staying with **Python** for the lightweight demo.
- **Changes:** recorded as M15 to M24 below, each with its own spec effect and status.
- **Status:** applied (as a pointer; see the sub-items)

### M15: A traveller can belong to more than one category

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor question + team answer, confirmed as the direction.
- **What was said:** Ahmad asked how the system handles a traveller who matches more than one category. Afi answered that the system can assign **multiple** categories to a traveller instead of one static classification.
- **Plain explanation:** This confirms the feature-based direction already proposed in M4: a customer is a set of tags they can hold several of, not a single box. The mentor accepted this in the meeting, so M4 is no longer just a team idea — it is the agreed model and should actually be in the code. Today the code still forces one segment (`pick_segment` in `context_filter.py` returns a single S1..S5), which is the Q22 gap: M4/M5 are marked applied but not implemented. The demo story ("shown because: work email + short flight") depends on this.
- **Changes:** Implemented (2026-12-05). The feature-based model from M4 is now in the code: `derive_features()` builds the tag list, `pick_segment` derives S1..S5 from it, and the `/decide` response and the extras demo panel expose the features ("This passenger is described by: work email, short flight, ..."). The S1..S5 dashboard rows are unchanged. Requirement 4 gains a sub-requirement for multiple categories (see requirements update). Q22 (implement M4/M5) is now closed.
- **Status:** applied (multi-category model built).
- **Needs mentor confirmation:** Q16 (keep S1..S5 as the reporting unit?). Q22 is closed.

### M16: The demo must handle the child, group, date and availability scenarios

- **Date:** 2026-12-03 (meeting)
- **Type:** observed in the live demo (Sydney–London booking).
- **What was said:** Walking a sample Sydney–London booking, the child-traveller scenario did not show the offers that were expected. The meeting summary lists gaps in the **child, group, date, and availability** scenarios.
- **Plain explanation:** Four concrete gaps the demo exposed:
  - **Child:** a booking with a child shows no child-appropriate offer (this is M11).
  - **Group:** two or more adults with no children (`adult_group`) have no tailored offers or ranking; they fall through to defaults.
  - **Date:** the date handling looked wrong or unhelpful (the date default, M7, is the first fix; there may be more around how dates drive stage/lead-time).
  - **Availability:** offers that cannot be fulfilled (sold out, or not available on that route/aircraft) should be suppressed, and the demo should explain that they were removed. The stock gate does this for zero-stock items, but "cannot be fulfilled" is broader (route/aircraft/partner availability).
- **Changes:** Implemented (2026-12-05), all four gaps, with the invented values clearly labelled illustrative:
  - **Child** → done via M11 (child_meal, child_baggage, `has_child`).
  - **Group** → `group_offers` block in `rules.json` and group handling in `ranker.py`, so a group of adults now sees seats-together and a shared baggage option instead of falling through to defaults. Illustrative scores (Q25).
  - **Date** → M7 (date defaults to today) applied; the booking adapter derives weekday/weekend, lead time and stage from the dates, tested across presets. No separate date bug found.
  - **Availability ("cannot be fulfilled")** → a `fulfilment` block in `rules.json` and new suppression in `context_filter.py`: partner offers (e.g. Journify) are removed where there is no partner at the destination, and seat/upgrade offers are held when the flight is nearly full. Both are suppressed with a plain reason shown in the demo. Illustrative partner list and capacity threshold (Q26, Q27, Q28). New assumptions A34, A35.
- **Status:** applied as illustrative behaviour; real group offers, partner list and capacity thresholds pending the mentor (Q25, Q26, Q27, Q28).
- **Needs mentor confirmation:** Q25 (what offers for a group of adults?), Q26 (which "cannot be fulfilled" cases beyond sold-out should suppress an offer — route, aircraft type, partner coverage?). Child is Q23.

### M17: Explain how website variables become segments and business rules

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor guidance on the presentation and the logic.
- **What was said:** The presentation needs to explain how website variables translate into customer segments and business rules. Ahmad gave examples: family travel, partner destinations, flight capacity, and suppressing offers that cannot be fulfilled.
- **Plain explanation:** Two things. (1) The story from raw input to decision must be explicit on a slide and in the demo panel: this field → this feature → this segment → this rule → this offer (or this suppression). The mapping already exists in code and in the design's "From form to middleware input" table; it needs to be turned into a clear slide and checked for completeness. (2) His examples name business rules we should have: family travel (covered, S4), partner destinations (new — some offers like Journify or destination promos only apply where MAG has a partner), flight capacity (new — do not push seat/upgrade offers when the cabin is full or nearly full, or conversely push when there is spare capacity), and suppress unfulfillable offers (M16 availability).
- **Changes:** The business-rule concepts are now implemented (2026-12-05) as config-driven, illustrative rules: **partner destinations** (`fulfilment.partner_destinations` / `partner_offers`, suppressing partner offers where there is no partner) and **flight capacity** (`fulfilment.full_flight_seats_left_max` + `capacity_sensitive_offers`, holding seat/upgrade offers when a cabin is nearly full), both with a `full_flight` feature. The "variable → feature → segment → rule → offer" story is now visible in the demo panel (features list + reasons) and is the basis for the proposal slide walkthrough. The partner list and the capacity threshold are placeholders (Q27, Q28). New assumptions A34, A35.
- **Status:** applied as illustrative rules; real partner list and thresholds pending the mentor (Q27, Q28). The slide walkthrough is still to be drawn (proposal task 5.5).
- **Needs mentor confirmation:** Q27 (which destinations have which partners, so partner-only offers are shown only where they can be fulfilled?) and Q28 (should flight capacity change which offers are shown — suppress seat/upgrade when nearly full, or push when empty — and what thresholds?).

### M18: Which customers does the model cover, and show the ETL and segment creation

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor question.
- **What was said:** Ahmad asked whether the model targets only direct website bookers or customers across all of Malaysia Airlines' booking channels. He noted broader customer data may be available and asked for an explanation of the ETL process and how segments are created.
- **Plain explanation:** Two points. (1) **Coverage:** the demo is a website checkout, but the middleware is channel-agnostic and the mentor is asking us to be explicit about whether the pilot covers only website bookings or also app, call centre, travel agents, and so on. This is a scope decision for the proposal, not a code change. (2) **ETL and segment creation:** he wants the data pipeline shown — where the data comes from (Altéa PNR, MABEL/Databricks history, live stock), how it is transformed and joined, and how a passenger's segment/features are computed from it. The design already names MABEL as the owner of segments (M2, Requirement 4.6); this asks us to draw the ETL and segment-build steps clearly for the slides.
- **Changes:** Proposal/design gain an ETL-and-segment-creation diagram (sources → transform → features → segment, daily batch vs real-time split already in the design). Requirement 7 (architecture) gains a data-pipeline/ETL acceptance criterion. Coverage scope stated in the proposal and Requirement 9 (pilot). 
- **Status:** needs clarification
- **Needs mentor confirmation:** Q29 (does the pilot cover only website bookings, or all MAG channels — and if all, which ones first?). The ETL/segment diagram we can draft now from known sources; the mentor confirms it.

### M19: KPIs — clicks, purchases, incremental revenue, dismissals, refunds, and the control comparison

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor guidance, consistent with the earlier eight KPIs (M3).
- **What was said:** Ahmad proposed evaluating the model through clicks, purchases, incremental revenue, dismissals, and refunds, and asked us to explain how a proof of concept and a comparison with a control group would guide improvements and a possible expansion.
- **Plain explanation:** This restates and sharpens the eight KPIs from M3. His five named measures map onto them: clicks → click-through rate; purchases → attachment / acceptance; incremental revenue → ancillary RM per passenger and revenue per recommendation **measured against Control** (the "incremental" word is the key: it is the Treatment-minus-Control lift, not raw revenue); dismissals → a measure we should report explicitly (dismiss rate is already a pillar measure in Requirement 9.5); refunds → refund/cancellation rate. The proof-of-concept framing: the 80/20 Treatment/Control split is what makes the revenue "incremental", and the A/B result is what decides whether to improve the weights and expand to more routes/channels.
- **Changes:** Requirement 9.4/9.5 already list these; add explicit wording that revenue is reported as **incremental vs Control** and that **dismiss rate** is a reported KPI, not only a pillar measure. Design measurement section and the dashboard KPI table note the incremental/Control framing. Proposal slide 7 states the PoC-to-expansion decision logic.
- **Status:** applied (sharpens M3; wording tightened, no new mentor question)

### M20: More delivery channels, and static ancillaries vs dynamic bundles

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor guidance.
- **What was said:** Ahmad asked how offers would reach customers — email, app and web push, WhatsApp, SMS, or chatbot. He raised static ancillaries and dynamic bundles as two approaches for improving uptake and revenue.
- **Plain explanation:** (1) **Channels:** the current spec names web, app, email, and chatbot. The mentor adds **web/app push notifications, WhatsApp, and SMS** as push channels. These matter for the frequency cap and the "push = top 1-2 only" rule, and for PDPA/consent. (2) **Static vs dynamic:** a static ancillary is a fixed card (today's checkout). A dynamic bundle is assembled for the passenger (for example legroom + lounge at a discount for S1). The proposal should present both and say the dynamic bundle is where the uptake/revenue upside is. The MVP already builds dynamic bundles with a 15% discount; this asks us to frame the contrast clearly.
- **Changes:** Implemented as **illustrative channels** (2026-12-05). `push_channels` in `rules.json` now holds `email`, `whatsapp`, `sms`, `push`, with plain `channel_names` labelled "illustrative, needs consent". All four get the push-channel rules (top 1-2 only, no drawer, frequency cap). Only `email` has a real preview page; WhatsApp/SMS/push are placeholders to show the mentor's wider channel list, with consent still an open question. The static-vs-dynamic framing is a proposal task, not a code change (the MVP already builds dynamic bundles at 15% off). New assumption A36.
- **Status:** applied as illustrative channels; real channel scope and consent rules pending the mentor (Q30).
- **Needs mentor confirmation:** Q30 (which channels are in scope for the pilot, and which count as push for the frequency cap and consent rules?).

### M21: Repeatability, business relevance, measurable KPIs, maintenance

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor evaluation criteria.
- **What was said:** Ahmad described the product as promising while emphasising repeatability, business relevance, measurable KPIs, and maintenance considerations.
- **Plain explanation:** The four lenses he will judge on. Repeatability: the approach works across routes and segments, not just the demo cases. Business relevance: every feature ties to ancillary revenue or CSI. Measurable KPIs: the eight KPIs (M3/M19) with a Control baseline. Maintenance: rules live in config, the model can be retrained, and there is an owner and a cost line (the RM 1.1M/year recurring cost is already in the model). 
- **Changes:** Proposal slide 7/8 and the risks/feasibility section address all four explicitly. Design already supports repeatability (config-driven rules, ports) and maintenance (recurring cost, retraining behind the `Ranker` port); make these points explicit in the feasibility slide.
- **Status:** applied (framing recorded; no spec contradiction, no new mentor question)

### M22: Grade and presentation readiness

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor feedback.
- **What was said:** Ahmad praised the demo, gave a passing grade of **60**, and advised the team to explain the model and its business KPIs to stakeholders, to align on how the model works, and to prepare slides or documentation as a **backup for the local-host demo**. Zetty will prepare slides to establish a pitch storyline.
- **Plain explanation:** 60 is a pass, with room to improve on the points in M15–M21. Practical advice: the localhost demo can fail on the day, so have slides/screenshots as a fallback; make sure the whole team can explain how the model works and what the KPIs mean. 
- **Changes:** Requirement 12 (presentation/Q&A) and Requirement 13 (delivery) note the slide/screenshot backup for the demo and a team alignment on the model. Owner: Zetty for the pitch storyline (already her role). Design implementation-status and proposal outline note the demo-backup slides.
- **Status:** applied

### M23: Stay with Python for the lightweight demo

- **Date:** 2026-12-03 (meeting)
- **Type:** mentor guidance on technology.
- **What was said:** Ahmad recommended staying with Python for the lightweight demo.
- **Plain explanation:** Confirms the current stack (Python + FastAPI). No change needed; it removes the question of whether to rewrite in another language.
- **Changes:** None. Design technology table already specifies Python/FastAPI; this confirms it.
- **Status:** applied

### M24: Follow-up meeting and the submission date

- **Date:** 2026-12-03 (meeting)
- **Type:** scheduling note, with a date conflict to resolve.
- **What was said:** The group discussed a follow-up meeting. A suggested Tuesday clashed with the submission date, and the final follow-up date was not confirmed. The meeting summary refers to an **8 December** submission date.
- **Plain explanation:** Two things to resolve. (1) The follow-up meeting date is still open. (2) **Date discrepancy to flag:** the spec records the submission as **9 December 2026, 9:00 AM** (requirements Introduction and 3.6); the meeting notes say **8 December**. These differ by a day. I have not changed the spec, because the deadline is a hard fact that must be confirmed, not guessed. The team must confirm the true deadline and, if it is the 8th, update requirements 3.6, the Introduction, and the roadmap together.
- **Changes:** Resolved (2026-12-05). The team confirmed the deadline is **9 December 2026, 9:00 AM** (unchanged from requirements 3.6 and the Introduction), with an internal **target of finishing by 8 December** so there is a day of slack. The "8 December" in the meeting notes was the internal target, not the submission deadline. No spec date change is needed; the 8 December target is recorded as a milestone note in the roadmap. Q31 is answered.
- **Status:** applied (deadline confirmed 9 Dec 9:00 AM; internal target 8 Dec).
- **Needs mentor confirmation:** none. Q31 answered by the team.

> **On hold:** The mentor also suggested using AI to challenge the team's assumptions. Per the team's instruction this is **paused** and not yet turned into a task. Revisit after the items above.

### M25: Collapsible channel menus on the before-trip timeline

- **Date:** 2026-12-08 (second mentor review)
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** On the before-trip timeline, make each channel (website, email, WhatsApp/phone) a collapsible drop-down so each moment looks neat and the viewer can focus on one channel at a time.
- **Plain explanation:** The timeline already showed three channels side by side for each moment. The mentor wanted them tidier. Each channel is now a drop-down: a summary line with the channel name and a status pill (Shown / Sent / Silent), and the detail hidden until the viewer opens it. The website channel is open by default; email and mobile are closed. No behaviour changed, only the display.
- **Changes:** `ui/booking/journey.html` (new `channelDrop()` helper; each channel rendered as a `<details>`), `ui/booking/booking.css` (`.chan-drop` summary, status pills, mobile variant). A browser test covers it (`test_journey_channels_are_collapsible_dropdowns`).
- **Status:** applied.

### M26: Logical mock prices instead of "price to confirm"

- **Date:** 2026-12-08 (second mentor review)
- **Type:** mentor guidance (summary, not a verbatim quote).
- **What was said:** The mentor gave a green light to put logical mock prices on the add-ons that still read "price to confirm". He noted that for the preferred seat (where the real page lets you pick a seat position) the price may differ by position, so an estimate is fine.
- **Plain explanation:** Every sellable add-on now shows a price so no card reads "price to confirm". The mock prices are chosen to sit sensibly against the known screenshot prices (extra baggage RM 136, golden lounge RM 299, KLIA Ekspres RM 50, bundles RM 183-409) and are each labelled "illustrative" on screen. Where the real price depends on the traveller's choice, the card shows a "from" price and says it varies: the preferred seat (from RM 35, varies by seat position) and MHupgrade (from RM 320, varies by cabin and fare difference).
- **Changes:** `config/offers.json` — prices and notes for `extra_legroom_seat` (120), `preferred_seat` (from 35), `seats_together` (from 45), `baggage_10kg` (75), `lounge_3h` (160), `meal_upgrade` (45), `mhupgrade` (from 320), `journify_ride` (from 65); the two nudges (`infant_options`, `holiday_promo`) relabelled rather than priced. UI notes in `index.html` and `compare.html` updated. New assumption A39. A browser test checks no "price to be confirmed" shows on the extra-services page.
- **Status:** applied as illustrative prices; real prices replace them when known.

---

## 3. Open questions for the mentor

Ask these. When he answers, paste the answer into the Inbox. The status here changes to `answered` and the spec is updated.

| # | Question | Why it matters | Where it lands | Status |
|---|----------|----------------|----------------|--------|
| Q1 | Across seats, extra baggage, Golden Lounge and MHupgrade, which product or journey stage (booking vs T-72h/T-24h) has the largest untapped conversion gap today? | Decides which offers we put first in the weights and on the slides. | `ranking` in `rules.json`, slide 4 | open |
| Q2 | Does placing the ranking and context-filter engine inside MAG's in-house middleware, reading PNR and inventory from Altéa by API with no core change, fit how your digital team ships features? | The whole architecture claim rests on it. | Requirement 7, slide 4 | open |
| Q3 | For pull channels such as Manage My Booking, do you agree with showing 1-2 AI picks and keeping the rest in a collapsed drawer, versus strictly hiding irrelevant offers on push channels? | Confirms the "Prioritise, Don't Delete" design. | Requirement 5.4 to 5.6 | open |
| Q4 | Pre-bought seat and baggage bundles are forfeited when the passenger takes MHupgrade. Is an automated upgrade credit commercially realistic, or are there policy limits? Is Enrich Points or IATA Value Store the right mechanism? | Settles finding F4. The demo currently shows Enrich Points. | `reward` in `rules.json`, Requirement 5.7 | open |
| Q5 | For a 3-month A/B pilot on 2-3 routes (for example KL-SIN and KL-NRT), which commercial and CSI guardrails matter most to senior leadership? | Sets the guardrails and route choice on slides 6 and 7. | Requirement 9.3, 9.6 | open |
| Q6 | Is the proposal limit 7 or 8 content slides? (The case study says 8 in one place and 7 in another.) | Finding F6. | Requirement 3.1 | open |
| Q7 | What are the Enrich tiers and which of them include free lounge access? | The lounge suppression rule assumes Gold and above. | `lounge_already_included` rule | open |
| Q9 | Is the contact email a good signal for a work booking? Which other booking fields could MH SmartOffer read (for example a corporate booking code)? | The demo calls any email that is not on a personal provider a work email. | `personal_email_domains` in `rules.json`, Requirement 16.8 | open |
| Q10 | Which fare families already include a free seat or extra baggage, so the seat and baggage bundle should not be offered? | The demo assumes Economy Flex does. | `fare_includes` in `rules.json` | open |
| Q8 | What are the prices for MHupgrade, a 10kg return-leg baggage add-on, the 3-hour KLIA lounge pass and Journify rides? | The demo shows "price to confirm" for these. | `offers.json` | open |
| Q11 | On the passenger page the real site offers a frequent flyer programme field that includes other airlines. Does MAG read another airline's number, and could it ever feed a recommendation? | The demo shows the option but does not act on other-airline numbers. | passenger page, Requirement 18.7 | open |
| Q15 | Which customer features (tags) matter most for ancillary targeting? We currently derive: Enrich member, work email, family, has infant, early/late booker, connecting at KLIA, short/long flight, weekend trip, business cabin. Is any missing or wrong? | The feature set is the new basis for segmentation (M4). | `feature_names`, `context_filter.py` | open |
| Q16 | Should the five dashboard segments (S1..S5) stay as the reporting unit, now that they are derived from features? Or do you want to report on features directly? | Decides whether the Power BI rows and `ranking` keys stay as they are. | dashboard, `ranking`, `segment_names` | open |
| Q17 | When a customer and trip stage score nothing (deliberate quiet), is it acceptable to show one gentle "available, not a priority" suggestion, or should it stay fully silent? | Settles the M5 demo fix without overstating an offer. | `engine.py`, `extras.html` | open |
| Q12 | Is it fair to hide travel insurance from Gold and Platinum members on the assumption they already hold annual cover? What signal would be better? | The demo hides insurance for Gold and Platinum. | `travel_insurance.skip_tiers` in `rules.json` | open |
| Q13 | Is Fare Freeze best shown to bookings made well ahead, and is "at least 7 days" a reasonable cut-off? | The demo shows it when the trip is 7+ days away. | `fare_freeze.min_lead_days` in `rules.json` | open |
| Q14 | Should the upgrade pop-up appear at most once per booking, and is suppressing it on the return leg the right call? | The demo shows it once and never repeats it. | `flight_popup` in `rules.json` | open |
| Q18 | Which steps in the booking flow feel like too many clicks or dead ends ("frustration clicks")? | Directs the M6 click-reduction work to real friction, not guesses. | booking pages under `ui/booking/` | open |
| Q19 | Which Business class sub-fares exist, what does each include, and what is the price step for each? | Needed to add Business categories (M8) without inventing fares. | `flightpage.js`, `fixtures/travel.json`, `booking_adapter.py` | open |
| Q20 | What is the correct rule for when Fare Freeze should show (lead time only, or also fare type / refundability / an "undecided" signal), and how should its description read? | Fare Freeze should not be on every booking (M9). Related to Q13. | `fare_freeze` in `rules.json`, `offers.json`, `moments.py` | open |
| Q21 | For each quiet scenario, is a documented explanation enough, or do you want a visible "available, not a priority" soft offer? | Settles the M10 rework of quiet use cases. Ties to Q17. | `engine.py`, docs | open |
| Q22 | (Team, not mentor) M4 and M5 are marked `applied` but are not in the code (no `derive_features`, no `feature_names`, no soft fallback). Implement them or change their status? | The spec and the code disagree; a deliverable number could be wrong. | `context_filter.py`, `engine.py`, `rules.json` | open |
| Q23 | What child-specific offers should exist (for example child meal, child baggage, entertainment), and at which stage and price? | Closes the child-offer gap (M11). | `offers.json`, `ranking`, `context_filter.py` | open |
| Q24 | Which specific "why" questions must the demo be able to answer for the judges? | Completes the explanations (M12). Overlaps M10. | `reasons` in `rules.json`, `explain.py` | open |

---

## 4. Assumptions to check with the mentor

These are the team's and the assistant's guesses. They are all in `app-demo/config/rules.json`, so a correction is a one-line edit. When the mentor corrects one, log it in Section 2 and change the file.

| # | Assumption | Current value | Where to change it |
|---|-----------|---------------|--------------------|
| A1 | A "short flight" is up to this many hours (the brief says 1-2 hours, long is 7+) | 3 | `short_flight_max_hours` |
| A2 | "Early booker" means booked at least this many days ahead (the guidebook says "months ahead") | 60 | `early_booker_min_days` |
| A3 | "Late booker" means booked fewer than this many days ahead (the guidebook says under 48 hours) | 2 | `late_booker_max_days` |
| A4 | Number of hero cards (the brief says top 1-2) | 2 | `hero_max` |
| A5 | Minimum score for an offer to become a hero card | 0.5 | `hero_min_score` |
| A6 | Maximum reminders per trip stage (the guidebook says 1-2) | 2 | `frequency_cap_per_stage` |
| A7 | Bundle discount (the guidebook says 15% off) | 15 | `bundle_discount_pct` |
| A8 | Treatment share of the A/B test (the brief says 80/20) | 80 | `treatment_pct` |
| A9 | Which offers rank high for which segment and stage | see table | `ranking` |
| A10 | Boost for an offer the passenger has bought before | +0.05 | `history_boost` |
| A11 | Enrich tier names, and that Gold and above get free lounge access | club, silver, gold, platinum | `lounge_already_included` rule |
| A13 | A trip counts as a weekend trip when it departs on a Friday, Saturday or Sunday | 4, 5, 6 | `weekend_weekdays` |
| A14 | An email is personal when its domain is a known personal provider or ends in a school or university suffix. Anything else is a work email | see lists | `personal_email_domains`, `personal_email_suffixes` |
| A15 | Any child or infant on the booking makes it a family. Two or more adults with no children are a group with no special rule | in code | `booking_adapter.py` |
| A16 | Economy Flex already includes a free standard seat and 35kg baggage, so the seat and 10kg baggage bundle is not offered | flex | `fare_includes` |
| A17 | Wait at KLIA for a connecting trip, when the form does not say | 5 hours | `default_layover_hours` |
| A18 | A Business cabin already includes lounge access | in the rule | `lounge_already_included` rule |
| A20 | A bundle the passenger already holds also covers what is inside it (the legroom + 15kg bundle includes the legroom seat) | two bundles | `held_implies` |
| A21 | The upgrade pop-up is shown at most once per booking, only for Value/Basic fares, and never after it is closed | shown once | `flight_popup` |
| A22 | The upgrade from Value/Basic to Flex in the pop-up costs about RM 80 | 80 | `flight_popup.upgrade_price_myr` |
| A23 | Travel insurance is hidden for Gold and Platinum members (assumed already covered) and for anyone who says they hold insurance | gold, platinum | `travel_insurance.skip_tiers` |
| A24 | Travel insurance is about RM 16.50 per passenger per day | 16.50 | `travel_insurance.per_passenger_per_day_myr` |
| A25 | Fare Freeze is shown when the trip is at least 7 days away, and costs about 5% of the fare to hold for 72 hours. **Under review (M9): the mentor says it should not show on every booking; the show rule and description are being revised (Q20).** | 7 days, 5%, 72h | `fare_freeze` |
| A26 | Updated extra-service prices from the new screenshot: extra baggage RM 136, legroom+lounge RM 409, golden lounge RM 299, legroom+15kg RM 399; Meals and Seats are included | see file | `config/offers.json` |
| A27 | Each extra-service card and the search destination strip use the webp images supplied in the research folder | see files | `ui/assets/img/` |
| A19 | Demo flight times, fares and seats left are made up. Only the Alor Setar example and the Basic (+21.60) and Flex (+97.20) price steps come from the real booking page screenshot | see file | `fixtures/travel.json` |
| A12 | Which stage each offer belongs to follows the brief: seats at Booking, MHupgrade at T-72h, baggage and lounge at T-24h, Journify at Arrival | per `ranking` | `ranking` |
| A28 | The customer feature set and how each feature is derived (M4): `enrich_member` (has an Enrich number/tier above none), `work_email`, `personal_email`, `family`, `has_infant`, `solo_adult`, `adult_group`, `early_booker`, `late_booker`, `connecting_klia`, `short_flight`, `long_flight`, `weekend_trip`, `weekday_trip`, `business_cabin` | in code + labels | `context_filter.py`, `feature_names` |
| A29 | S1..S5 are derived from the feature set but keep the same meaning, so the dashboard rows and `ranking` keys are unchanged (M4) | derived | `context_filter.py` |
| A30 | When a treatment response would otherwise be quiet (and the stage does apply and the reminder cap is not hit), show one gentle feature-based suggestion flagged as soft/"not a priority" (M5). **Now implemented in `engine._soft_fallback()`.** The mapping of feature → suggested offer is a guess. | one soft card | `rules.json: soft_fallback` |
| A31 | The search form's departure date defaults to today, the earliest allowed date (M7). The user can change it. | today | `ui/booking/search.html` |
| A32 | **Illustrative (M8).** Business opens into two sub-fares, Business Saver and Business Flex; Business Flex costs about RM 450 more. Names, inclusions and the step are made up for the demo. | business_saver 0, business_flex +450 | `fixtures/travel.json: business_steps`, `flightpage.js` |
| A33 | **Illustrative (M11).** Child offers exist: a child meal (RM 35) and a child baggage allowance 10kg (RM 60), shown on family bookings with a child. Offers and prices are made up. | 35, 60 | `config/offers.json`, `rules.json: ranking` |
| A34 | **Illustrative (M16/M17).** Partner (ride/stay) offers such as Journify only apply at destinations in `partner_destinations`; elsewhere they are suppressed as "cannot be fulfilled". The list is a guess. | NRT, SYD, HKG, DPS, LHR, SIN, BKK | `rules.json: fulfilment.partner_destinations` |
| A35 | **Illustrative (M16/M17).** A flight is "nearly full" when seats left is at or below this number; seat/upgrade offers are then held as "cannot be fulfilled". Threshold is a guess. | 1 | `rules.json: fulfilment.full_flight_seats_left_max` |
| A36 | **Illustrative (M20).** WhatsApp, SMS and app/web push are treated as push channels alongside email (top 1-2, frequency cap). Only email has a real preview; the others are placeholders and all need consent rules. | email, whatsapp, sms, push | `rules.json: push_channels` |
| A37 | **Illustrative (M16).** A group of adults (no children) sees group offers (seats together, shared baggage bundle) on top of the segment scores. Scores are a guess. | see `group_offers` | `rules.json: group_offers` |
| A38 | **Illustrative (3E.1/3E.2).** For the compare view's revenue tally only: a recommended top pick is modelled as bought about 42% of the time versus about 18% for the same card buried in the flat list. These are assumptions to be validated by the pilot, not a forecast or a measured result. | 0.18, 0.42 | `rules.json: demo_economics` |
| A39 | **Illustrative (M26).** Mock prices for the add-ons that previously had no price, chosen to sit sensibly against the known screenshot prices. Seat and upgrade offers show a "from" price because the real price varies by seat position / cabin: extra legroom 120, preferred seat from 35, seats together from 45, 10kg baggage 75, 3-hour lounge 160, meal upgrade 45, MHupgrade from 320, Journify ride from 65. | see list | `config/offers.json` |

The ranking scores (A9) are the biggest guess. They come from the scenario table in the mentor brief and the guidebook feature list, not from MAG data.

---

## 5. Completed changelog

Dated record of work completed after the 2026-12-03 mentor review (M14). Confirmed items (M4/M5/M15) are built for real. Items that needed values only the mentor can give (M8, M9, M11, M16, M17, M20) are built as **illustrative placeholders**: made-up but clearly-labelled values, shown as "illustrative / subject to confirmation" in the config and on screen, to be replaced by the mentor's answers. Nothing here is presented as real MAG data.

### 2026-12-05 — mentor-review features

Validation of this release: **163 Python tests pass** and **21 browser checks pass** (later raised to 164 Python tests by the 2026-12-06 work below).

| Date | Item | What changed | Type | Open question |
|------|------|--------------|------|---------------|
| 2026-12-05 | M4 / M15 | Feature tags derived per passenger; segment (S1..S5) derived from features; `features` list in the `/decide` response and the demo panel ("described by: work email + short flight"). | Confirmed, built for real | Q15 (feature set), Q16 (keep S1..S5?) |
| 2026-12-05 | M5 / M10 | Soft fallback: one gentle "available, not a priority" card on pull channels when a stage applies but nothing scores high; push channels stay silent. | Confirmed, built for real | Q17 / Q21 (direction) |
| 2026-12-05 | M7 | Confirmed already applied (departure date defaults to today). | Confirmed | — |
| 2026-12-05 | M8 | Business opens into Business Saver + Business Flex, like Economy. | Illustrative placeholder | Q19 (real sub-fares/prices) |
| 2026-12-05 | M9 | Fare Freeze shown only for a far-ahead booking on a changeable fare, not on every booking. | Illustrative rule | Q20 (real rule/wording) |
| 2026-12-05 | M11 | Child offers (child meal, child baggage) + `has_child` feature; suppressed when no child. | Illustrative offers | Q23 (real offers/prices) |
| 2026-12-05 | M16 (group) | Group-of-adults offers (seats together, shared baggage). | Illustrative scores | Q25 |
| 2026-12-05 | M16/M17 (fulfilment) | "Cannot be fulfilled" suppression: partner offers removed where no partner; seat/upgrade offers held when the flight is nearly full; `full_flight` feature. | Illustrative list + threshold | Q26, Q27, Q28 |
| 2026-12-05 | M20 | WhatsApp, SMS, push added as illustrative push channels alongside email. | Illustrative channels | Q30 (scope + consent) |
| 2026-12-05 | M19 | KPI wording sharpened: revenue reported as incremental vs Control; dismiss rate a reported KPI. | Spec wording | — |
| 2026-12-05 | M24 | Deadline confirmed 9 Dec 2026 9:00 AM; internal target 8 Dec. | Resolved | — |
| 2026-12-05 | Q22 | Closed: M4/M5 are now genuinely in the code, so the spec and code agree. | Resolved | — |

Files touched: `app/context_filter.py`, `app/engine.py`, `app/ranker.py`, `app/explain.py`, `app/booking_adapter.py`, `app/moments.py`, `app/travel.py`, `config/rules.json`, `config/offers.json`, `fixtures/travel.json`, `ui/booking/flightpage.js`, `ui/booking/booking.js`, `ui/booking/extras.html`, `tests/test_meeting_features.py` (new), and several existing tests updated for the soft-fallback behaviour. Spec and `app-demo/docs/CHANGELOG.md` (the feature guide and changelog, moved from the old `IMPLEMENTATION.md`) updated to match.

### 2026-12-06 — demo presentation polish

- Real Malaysia Airlines logo in the booking-page header, used with permission for this demonstration only; every page keeps the "not the real website, illustrative mock data" banner (`ui/assets/img/mh-logo.webp`, `ui/booking/booking.js`, `booking.css`).
- "What the traveller sees before the trip" reworked into a horizontal timeline with numbered markers and three delivery columns (website, email, mobile messaging: WhatsApp / SMS / push, consent-gated and illustrative). No emojis (`ui/booking/journey.html`, `booking.css`).

### 2026-12-06 — judge-review hardening (3E)

Five questions a MAG commercial lead or judge would ask, turned into fixes in the side-by-side compare view. Validation after this release: **164 Python tests pass** (`test.cmd`) and **21 browser checks pass** (`e2e.cmd`, Microsoft Edge).

| Task | Question | What changed | Type |
|------|----------|--------------|------|
| 3E.1 | "Show the counterfactual, not the feature." | A per-passenger revenue tally in the compare view: current checkout vs MH SmartOffer, with the difference. New `demo_economics` block in `rules.json`, exposed by `GET /demo-economics`. | Illustrative |
| 3E.2 | "Where did the lift come from?" | Lift and attach numbers labelled an assumption to be validated by the pilot, not a forecast, in the tally note and the config comment. Assumption A38. | Spec/labelling |
| 3E.3 | "Correct silence and the false-positive story?" | A quiet result framed as a correct decision; the soft fallback relabelled a demo-only courtesy, not a production push. | Framing |
| 3E.4 | "Email as a work-trip signal is weak." | The demo panel names the email proxy as weak and lists stronger signals (corporate booking code, Enrich corporate tier, fare class). | Framing (Q9) |
| 3E.5 | "One success metric and one guardrail, not eight KPIs." | The compare view names the one success metric (extra ancillary revenue per passenger vs the holdout) and the two guardrails (CSI not below 84%, refunds not up); the eight stay as supporting. | Framing |

Files touched: `config/rules.json` (`demo_economics`), `app/main.py` (`GET /demo-economics`), `ui/compare.html`, `tests/test_api.py` (new test). Plain-language guard enforced: the word "Control" was reworded to "the current-checkout group / the holdout" in visitor-facing copy.

### 2026-12-08 — second mentor review (M25, M26)

Two tidy-ups the mentor asked for in the second review. Validation after this release: **164 Python tests pass** (`test.cmd`) and **23 browser checks pass** (`e2e.cmd`, Microsoft Edge).

| Item | What changed | Type |
|------|--------------|------|
| M25 | Each channel on the before-trip timeline (website / email / mobile) is now a collapsible drop-down, so a moment stays neat and the viewer can focus on one channel. Website open by default; summary shows the channel and a Shown/Sent/Silent pill. | Display only |
| M26 | Logical mock prices replace every "price to confirm", each labelled "illustrative". Seat and upgrade offers show a "from" price that varies by choice (preferred seat from RM 35 by seat position; MHupgrade from RM 320 by cabin/fare difference). | Illustrative |

Files touched: `ui/booking/journey.html`, `ui/booking/booking.css` (M25); `config/offers.json`, `ui/index.html`, `ui/compare.html` (M26); `e2e/test_booking_flow.py` (two new browser tests). New assumption A39.
