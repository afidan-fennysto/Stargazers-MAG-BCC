# Mentor Guidance: Ahmad Mirza bin Mokhtar

This file is where the team records what the mentor says. It is part of the spec. The assistant reads it at the start of every session and treats everything in it as correct.

**Rule:** the mentor knows MAG and aviation better than the team and the assistant. Nothing here is argued with or corrected. If it conflicts with a research file, the design, or the assistant's earlier answer, the spec changes to match the mentor. Every number or claim in a deliverable must agree with this file.

## How to use this file

1. Paste anything the mentor says into **Section 1 (Inbox)**. Raw is fine: chat text, meeting notes, a voice-note summary. Put the date, and use quote marks only for his exact words.
2. Ask the assistant: "process the mentor inbox". The assistant moves each item to **Section 2** with a plain-language explanation, lists what in the spec or deliverables must change, makes those changes, and sets the status.
3. If an item is unclear, the assistant marks it **needs clarification** and adds a question to **Section 3**. It does not guess what he meant.
4. The assistant never writes a quote as verbatim unless you pasted it as a quote.

---

## 1. Inbox (paste new guidance here)

<!-- Format, one item per block:

**Date:** 2026-12-01
**Channel:** WhatsApp / meeting / email
**What he said:** "exact words in quote marks" or a plain summary without quote marks
**Context:** (optional) what we asked him

-->

_Nothing waiting._

---

## 2. Processed guidance

Each entry: what was said, what it means in plain words, what it changes, and its status. Status is one of: `applied`, `needs clarification`, `superseded`.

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

_Add new entries below as M4, M5 and so on._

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
| Q12 | Is it fair to hide travel insurance from Gold and Platinum members on the assumption they already hold annual cover? What signal would be better? | The demo hides insurance for Gold and Platinum. | `travel_insurance.skip_tiers` in `rules.json` | open |
| Q13 | Is Fare Freeze best shown to bookings made well ahead, and is "at least 7 days" a reasonable cut-off? | The demo shows it when the trip is 7+ days away. | `fare_freeze.min_lead_days` in `rules.json` | open |
| Q14 | Should the upgrade pop-up appear at most once per booking, and is suppressing it on the return leg the right call? | The demo shows it once and never repeats it. | `flight_popup` in `rules.json` | open |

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
| A25 | Fare Freeze is shown when the trip is at least 7 days away, and costs about 5% of the fare to hold for 72 hours | 7 days, 5%, 72h | `fare_freeze` |
| A26 | Updated extra-service prices from the new screenshot: extra baggage RM 136, legroom+lounge RM 409, golden lounge RM 299, legroom+15kg RM 399; Meals and Seats are included | see file | `config/offers.json` |
| A27 | Each extra-service card and the search destination strip use the webp images supplied in the research folder | see files | `ui/assets/img/` |
| A19 | Demo flight times, fares and seats left are made up. Only the Alor Setar example and the Basic (+21.60) and Flex (+97.20) price steps come from the real booking page screenshot | see file | `fixtures/travel.json` |
| A12 | Which stage each offer belongs to follows the brief: seats at Booking, MHupgrade at T-72h, baggage and lounge at T-24h, Journify at Arrival | per `ranking` | `ranking` |

The ranking scores (A9) are the biggest guess. They come from the scenario table in the mentor brief and the guidebook feature list, not from MAG data.
