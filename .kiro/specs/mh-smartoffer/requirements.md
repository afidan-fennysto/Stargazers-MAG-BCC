# Requirements: MH SmartOffer (MAG Business Case Challenge, Case Study 9)

## Introduction

Team Stargazers (Asia Pacific University) is answering Case Study 9, "Using Data & AI to Grow Ancillary Revenue: The Right Product, Right Customer, Right Time", under mentor Ahmad Mirza bin Mokhtar. The final proposal is due **9 December 2026, 9:00 AM** as a PDF.

Our answer is **MH SmartOffer**: a lightweight AI ranking and timing layer that runs inside MAG's existing middleware. It reads PNR clues and live stock from Amadeus Altéa and MABEL (Databricks), and returns the top 1-2 relevant offers to the existing website, app, email, and chatbot. It needs no new app and no change to core PSS code.

This spec covers every deliverable built from the research materials: the proposal content, the MVP middleware and its demo page, the Power BI dashboard (already in this repo), and the financial model behind them. All figures must trace back to a source in `research/`.

**Scope for now: MVP.** Stage 1 is judged on a PDF, so the team builds a minimum viable prototype: a small working middleware on mock data. Anything that would only be needed if the team reaches the finals (real Altéa and MABEL connections, a trained model, a live A/B service) gets an interface and a placeholder, not an implementation.

**Mentor.** Mentor Ahmad Mirza bin Mokhtar knows MAG and aviation better than the team. His facts are never contradicted; they override any research file or assumption in this spec.

**Deadline (confirmed 2026-12-05).** The submission deadline is **9 December 2026, 9:00 AM**, with an internal target of finishing by **8 December**. The "8 December" in the 2026-12-03 meeting notes was the internal target, not the deadline (mentor M24, Q31 answered).

**Completed since the 2026-12-03 mentor review.** The review (mentor M14) added behaviours now implemented. Confirmed items (features/multi-category M4/M15, soft fallback M5) are built for real; items needing values only the mentor can give (Business sub-fares M8, Fare Freeze rule M9, child offers M11, group offers and fulfilment suppression M16/M17, extra channels M20) are built as **illustrative placeholders** with made-up, clearly-labelled values, to be replaced by the mentor's answers (open questions Q19, Q20, Q23, Q25–Q28, Q30). Later passes followed: a presentation polish (real MAG logo used with permission, a horizontal before-trip timeline with web/email/mobile channels), a **judge-review hardening pass** (section 3E of the tasks) that added a counterfactual revenue tally, honest labelling of the lift and the email signal, a "correct silence" framing, and a single success metric plus two guardrails in the compare view, and a **second mentor review (M25, M26)** that made the timeline channels collapsible drop-downs and replaced every "price to confirm" with a logical, clearly-labelled mock price. The full changelog is Section 5 of `mentor-guidance.md`. Validation: 164 Python tests and 23 browser checks pass.

### Source materials

| Source | What it gives us |
|--------|------------------|
| `CASE STUDY 9.pdf` | Challenge statement, six required proposal sections, assessment criteria, submission rules |
| `MHSmartOfferMentorReviewBrief.pdf` | Core thesis (Problem Statement A: offer fatigue and poor timing), architecture, four scenarios, financial baseline, five mentor questions |
| `MHSmartOfferTeamGuidebook.pdf` | Theme in plain words, problem, evidence, six-step loop, seven features, profit math, eight KPIs, cost breakdown, team roles, references |
| `Screenshot 2026-11-25 231836.png`, `...231852.png` | Today's static "Additional services" checkout page (the "Old Way" baseline) |
| `Zetty Adleena - NDA MAG BCC MY CHAPTER 2026.pdf` | Mutual NDA. Governs how all MAG material may be handled |

### Current-state findings

| # | Finding | Location |
|---|---------|----------|
| F1 | Today's checkout shows the same eight add-on cards to every passenger with no ranking: Extra baggage (from MYR 89.64), Seats (Included), Standard seat + 10kg baggage (from MYR 183.00), Extra legroom seat + KLIA Golden Lounge (from MYR 183.00), Golden Lounge access (from MYR 169.00), Extra legroom seat + 15kg baggage (from MYR 215.00), Special assistance (Included), KLIA Ekspres transfer (from MYR 50.00). | Screenshots |
| F2 | The guidebook's Low and High scenarios do not match the dashboard's Safe and Best cases. Guidebook: Low +2.0% buyers, RM 20.6M extra sales, RM 11.2M net; High +5.0%, RM 51.4M. Dashboard CSV: Safe +2.0pp at 60% reach and RM 75 order, RM 16.7M, RM 8.4M net; Best +4.5pp at 70% reach and RM 95 order, RM 55.7M, RM 37.5M net. Only the Middle/Normal case (+3.5pp, 65% reach, RM 85, RM 36.0M, RM 22.8M net) agrees in both. | Guidebook p7 vs `data/MH_SmartOffer_PowerBI_Profit_Model.csv` |
| F3 | The guidebook's High-case text says "70% digital reach", but its RM 51.4M figure only works at 65% reach (18.6M x 65% x 5% x RM 85). At 70% and RM 90 the result is RM 58.6M. | Guidebook p7 |
| F4 | The guidebook says Enrich Points replace IATA Value Store credit, while the mentor brief proposes Value Store credit and asks the mentor whether it is realistic. The two documents disagree on the upgrade-carrot mechanism. | Brief p2 vs Guidebook p5 |
| F5 | The brief describes four triggers (Booking, T-72h, T-24h, Arrival). The guidebook adds lead-time-aware variants (T-14d milestones for early bookers, skipping T-72h for bookers under 48h). | Brief p1 vs Guidebook p5 |
| F6 | The case study says "Maximum 8 content slides" in item 1, but item 3 says the References page is "not included in the 7-slide limit". The limit is 7 or 8. | Case Study, Submission Requirement |
| F10 | Payback months in the profit CSV are inconsistent. Normal (2.2) and Best (1.3) equal cost / (Year-1 net profit / 12). Safe (4.0) equals cost / (gross profit / 12); on the net basis it would be 6.0. | `data/MH_SmartOffer_PowerBI_Profit_Model.csv` |
| F11 | The two new research screenshots (flight and fare page, passenger details form) show the real page layout: Economy Value, Basic and Flex fare families plus Business, a "1 Seats Left" tag, a price summary with Confirm, and a passenger form with title, names, and frequent flyer programme. The demo imitates this layout. | `research/` screenshots (user-supplied, not yet in the folder) |
| F7 | The pilot dataset in `data/` is illustrative modelled data. It is not MAG data, so it must be labelled as such everywhere it is shown. | `data/MH_SmartOffer_PowerBI_Pilot_Data.csv` |
| F8 | `research/` is marked Private & Confidential and the NDA PDF contains a team member's national ID number. The folder is not in `.gitignore` and the repo has a GitHub remote. | Repo root, `.gitignore` |
| F9 | The README is accurate for the dashboard but says nothing about the proposal, prototype, or spec. | `README.md` |

### Decisions

| # | Decision |
|---|----------|
| D1 | The solution is a ranking and timing layer inside MAG's existing middleware. We do not propose a new app or any change to Altéa core code. |
| D2 | The Normal Case (+3.5pp, 65% reach, RM 85 average order) is the headline number. Safe and Best are shown as a range. |
| D3 | The dashboard's `data/` CSVs are the single source for dashboard numbers. Proposal slides quote the same numbers. |
| D4 | The prototype is a working middleware MVP on mock data, with a demo page on top. It does not call real MAG systems. |
| D6 | MVP first. Finals-only work is limited to interfaces, stubs, and roadmap lines. |
| D7 | Mentor input is authoritative. It is recorded in `mentor-guidance.md` with an explanation and wins over any other source. |
| D8 | Rules, weights, and offer data live in config files, so corrections from the mentor change data, not code. |
| D9 | The demo imitates the Malaysia Airlines booking pages with our own styling. The booking-page header shows the Malaysia Airlines logo, used with permission for this demonstration only (second mentor review); every page carries the "not the real website, illustrative mock data" banner. |
| D10 | Demo travellers are form presets. Picking one only fills the textboxes. The middleware always works from what is in the form, so typing your own details gives the same kind of result. |
| D11 | The UI uses plain words. Internal codes stay in the API and the config but are never shown to a visitor. |
| D5 | Where sources disagree (F2 to F6), the team resolves the conflict once, records the answer in this spec, and every deliverable uses it. |

## Glossary

- **Ancillary revenue**: Revenue from extras beyond the base ticket (seats, baggage, lounge, MHupgrade, Journify rides).
- **PNR**: Passenger Name Record, the six-letter booking reference and the data attached to it.
- **Altéa**: Amadeus passenger service system (PSS) that holds bookings, seats, and inventory.
- **MABEL**: Malaysia Airlines Enterprise Lakehouse, built on Databricks.
- **Attach rate**: Share of passengers who buy at least one add-on.
- **Hero card**: One of the top 1-2 AI-picked offers shown prominently.
- **Drawer**: The collapsed "View all add-ons" list that keeps every other add-on reachable.
- **Stock gate**: A live check that removes sold-out items before ranking.
- **Frequency cap**: A limit on reminders per trip stage.
- **CSI**: Customer Satisfaction Index. MAG's baseline is 84%.
- **Treatment / Control**: The 80% of eligible passengers who see MH SmartOffer and the 20% holdout who see the static checkout.
- **Old Way / With Our AI System**: The two comparison groups in the dashboard.
- **Normal / Safe / Best Case**: The three profit scenarios in the dashboard.
- **MVP**: Minimum viable prototype. The smallest working middleware that proves the idea for the Stage 1 proposal.
- **Port**: An interface to an outside system (for example Altéa or MABEL). The MVP implements it with a mock; the finals would use a real adapter.
- **FINALS placeholder**: An interface and a stub (`NotImplementedError`) plus a roadmap line, with no real implementation.
- **Demo traveller**: A preset that fills the booking form automatically. It is a shortcut, not a separate code path.
- **Recommended for you**: The 1-2 offers MH SmartOffer puts first on the extra services page (internally called hero cards).
- **All add-ons**: The collapsed list that keeps every other offer reachable (internally called the drawer).
- **Work email**: An email address on a company domain, as opposed to a personal provider such as gmail.com.
- **Mentor guidance file**: `.kiro/specs/mh-smartoffer/mentor-guidance.md`. It holds the inbox, the processed log of each mentor statement with its explanation and effect, the open questions, and the assumptions to check.

## Requirements

### Requirement 1: Source traceability and confidentiality

**User Story:** As a team member, I want every claim traced to a source and every confidential file protected, so that we stay inside the NDA and can defend any number.

#### Acceptance Criteria

1. THE team SHALL treat every file in `research/` as Private & Confidential and SHALL NOT commit, push, or share it outside the team and MAG.
2. THE repository SHALL exclude `research/` from version control through `.gitignore` before any further commit.
3. THE specification, proposal, prototype, and dashboard SHALL NOT contain personal identifiers from the NDA, including national ID numbers.
4. EVERY number, statistic, or industry claim in a deliverable SHALL cite a source listed in the Source materials table or in the guidebook's reference list.
5. WHEN two sources disagree, or a source is internally inconsistent (findings F2 to F6 and F10), THE team SHALL record one resolved value in the "Resolved conflicts" section of the design document before it is used in any deliverable.
6. ANY data that is modelled and not from MAG SHALL be labelled "illustrative" wherever it appears.

### Requirement 2: Proposal content (required six sections)

**User Story:** As the team, I want the proposal to cover every section MAG asks for, so that we score on clarity and completeness.

#### Acceptance Criteria

1. THE proposal SHALL contain these six sections in order: Executive Summary; Problems & Opportunity; Research & Key Insights; Proposed Solution; Implementation Roadmap; Business Impact & Feasibility.
2. THE Executive Summary SHALL state the approach, the key features, and how the solution addresses the problem.
3. THE Problems & Opportunity section SHALL state the current situation, key pain points, why the issue matters, and the target customer and business area, using the static checkout (F1) as the current situation.
4. THE Research & Key Insights section SHALL include benchmarking from other airlines and industries and the key insights that support the solution.
5. THE Proposed Solution section SHALL state what makes MH SmartOffer different, including the stock gate, the "Prioritise, Don't Delete" drawer, and the anti-spam frequency cap.
6. THE Implementation Roadmap SHALL include phases, resources, stakeholders, and a timeline.
7. THE Business Impact & Feasibility section SHALL include expected benefits, financial impact, KPIs, and risks with mitigation.
8. THE proposal SHALL address the case study's required areas: customer segments, selected products, data requirements, recommendation approach, journey touchpoints, costs, and a method to test effectiveness.

### Requirement 3: Submission compliance

**User Story:** As the team, I want to meet every submission rule, so that the proposal is not rejected or marked down.

#### Acceptance Criteria

1. THE proposal SHALL have at most 8 content slides.
2. THE proposal SHALL have a cover page with team name, team members, and university, which is not counted in the slide limit.
3. THE proposal SHALL end with a References page that cites all external sources, data, statistics, reports, and images.
4. THE proposal MAY include up to 3 appendix slides for supporting analysis and calculations.
5. THE proposal SHALL be exported as a PDF.
6. THE team SHALL email the PDF to nurulalwani.razali@malaysiaairlines.com with ext_farawardina.fazir@malaysiaairlines.com in cc, before 9 December 2026, 9:00 AM.
7. THE team SHALL confirm the slide-limit wording (finding F6) with the mentor and design for the stricter reading until confirmed.
8. THE team SHALL submit at least one working day before the deadline.

### Requirement 4: Right People (context filter and segments)

**User Story:** As a passenger, I want to see only offers that fit my trip, so that I am not shown awkward or irrelevant options.

#### Acceptance Criteria

1. THE MH SmartOffer engine SHALL derive context from PNR and Enrich data: flight length (1-2 hours or 7+ hours), solo or family party, email type (company or personal), days before departure, connecting itinerary, and Enrich tier.
2. THE engine SHALL describe each passenger by a set of **features** (tags) they can hold several of at once (for example work email, short flight, has child, Enrich member), and SHALL derive the reporting segment from those features. The reporting segments remain: Short Flights Work / Business, Short Flights Weekend Shopper, Long Flights Work / Business, Long Flights Family Holiday, Long Flights KLIA Transit / Layover (mentor M4/M15, confirmed in the 2026-12-03 review).
3. THE engine SHALL suppress baby and infant options for PNRs with a single adult and no infant.
4. THE engine SHALL suppress Golden Lounge offers for Business class passengers and Enrich Gold+ members.
5. THE engine SHALL suppress holiday and tour promotions for company-email PNRs and short weekday trips.
6. THE engine SHALL build its segments natively in MABEL, using a daily batch for purchase history looked up by Enrich ID, and a real-time feed only for stock, active trip context, and dismissal tracking.
7. THE engine SHALL NOT use third-party tracking data.
8. THE engine SHALL suppress offers that cannot be fulfilled, with a plain reason, beyond zero stock: partner offers (for example an airport ride) where there is no partner at the destination, and seat or upgrade offers when the flight is nearly full (mentor M16/M17). The partner list and the capacity threshold in the MVP are illustrative placeholders, config-driven, pending the mentor (Q26, Q27, Q28).
9. THE engine SHALL expose the passenger's features in its response and in the demo panel, so the demo can state plainly why an offer was shown or hidden ("shown because: work email + short flight").

### Requirement 5: Right Product (ranking, stock gate, drawer)

**User Story:** As a passenger, I want the one or two best add-ons shown first without losing access to the rest.

#### Acceptance Criteria

1. THE engine SHALL check live Altéa seat and lounge inventory before ranking and SHALL remove any item with zero stock.
2. WHEN the top-ranked item is removed by the stock gate, THE engine SHALL promote the next-best item (for example Preferred Seat or 10kg baggage replacing sold-out Extra Legroom).
3. THE engine SHALL score the remaining add-ons for the passenger's segment and return the top 1-2 as hero cards.
4. THE interface SHALL place every other add-on in a collapsed "View all add-ons" drawer on pull channels (web, Manage My Booking, app).
5. THE engine SHALL NOT delete or hide any add-on from pull channels.
6. ON push channels (email, notifications, and the illustrative WhatsApp/SMS/push channels from mentor M20) THE engine SHALL send only the top 1-2 offers.
6a. WHEN a stage applies to a passenger but nothing scores high enough to recommend (deliberate quiet), THE engine SHALL, on pull channels only, show one gentle suggestion clearly labelled "available, not a priority for this trip", derived from the passenger's features, and SHALL keep push channels fully silent (mentor M5/M10, soft fallback). The soft suggestion SHALL NOT count toward the reminder limit.
7. WHEN a passenger holding a pre-bought seat and baggage bundle takes an MHupgrade, THE engine SHALL apply the upgrade reward resolved in finding F4 instead of forfeiting the bundle without compensation.
8. THE engine SHALL be able to present a bundle at a 15% discount and a single add-on, so bundle versus single acceptance can be compared.
9. THE four scenarios in the mentor brief (Corporate 1-2h Hop, Weekend Shopper, KLIA Transit, Sold-Out Extra Legroom) SHALL each produce the action listed in the brief.
10. THE engine SHALL offer child-specific add-ons (for example a child meal and a child baggage allowance) on a booking that includes a child, and SHALL suppress them otherwise (mentor M11). The offers and prices in the MVP are illustrative placeholders pending the mentor (Q23).
11. THE engine SHALL offer group-appropriate add-ons (for example seats together and a shared baggage bundle) to a group of adults with no children, instead of falling through to defaults (mentor M16). The group scores in the MVP are illustrative pending the mentor (Q25).

### Requirement 6: Dynamic Timing (triggers and anti-spam)

**User Story:** As a passenger, I want offers when they are useful and silence when they are not.

#### Acceptance Criteria

1. THE engine SHALL support four trigger stages: Booking, T-72h, T-24h, and Arrival.
2. THE engine SHALL map offers to stages: seats together at Booking, MHupgrade at T-72h, return-leg 10kg baggage and KLIA Golden Lounge at T-24h, Journify rides at Arrival.
3. FOR a KLIA transit PNR THE engine SHALL trigger a 3-hour KLIA Golden Lounge pass 12 hours before landing in KL.
4. FOR a weekend shopper trip THE engine SHALL stay quiet at Booking and trigger return-leg 10kg baggage at T-24h.
5. FOR early bookers (months ahead) THE engine SHALL send gentle T-14d trip-preparation milestones, and FOR late bookers (under 48 hours) it SHALL skip T-72h and present lounge or upgrade bundles immediately.
6. THE engine SHALL send at most 1-2 reminders per trip stage.
7. THE engine SHALL NOT repeat an offer the passenger has closed or ignored.

### Requirement 7: Architecture and integration

**User Story:** As MAG's digital team, I want the solution to fit our stack without touching the core booking system.

#### Acceptance Criteria

1. THE architecture SHALL run inside MAG's existing in-house middleware and SHALL NOT require a new passenger app.
2. THE architecture SHALL NOT modify Amadeus Altéa core code.
3. THE architecture SHALL be vendor-agnostic and API-first: read segments from MABEL and PNR and stock through standard APIs, and send purchases back through the standard checkout API.
4. THE architecture SHALL serve the existing web, app, email, and AI chatbot channels.
5. THE architecture documents SHALL state that SAP Ariba (MAB Ariba) is for procurement and does not interact with passenger bookings.
6. THE architecture SHALL describe the six-step loop: MABEL + PSS API, Filter + Stock, AI Bundle and Timing, Hero + Drawer, Test & Compare, 8-KPI Dashboard.
7. THE design SHALL handle PDPA obligations for passenger data.
8. THE MVP SHALL be a middleware service with an HTTP API (`/decide`, `/events`, `/scenarios`) that runs locally with one command.
9. THE MVP SHALL reach every outside system through a port with a mock adapter: PNR, inventory, customer profile, experiment assignment, event sink, and upgrade reward.
10. THE MVP SHALL load rules, weights, timing, and offer data from config files and SHALL NOT hard-code them.
11. THE project SHALL include a FINALS stub for each port that has a real-system adapter, with the method signatures and no implementation.

### Requirement 8: Financial model

**User Story:** As a decision-maker at MAG, I want a transparent profit case, so that I can trust the numbers.

#### Acceptance Criteria

1. THE model SHALL use these baselines: 18.6M passengers (FY2025), RM 14.5B revenue, RM 137M net profit, 81.1% load factor, 84% CSI.
2. THE model SHALL compute extra sales as passengers x digital reach x attach-rate lift x average order value.
3. THE model SHALL compute gross profit at a 75% margin and Year-1 net profit as gross profit minus Year-1 cost.
4. THE model SHALL use a Year-1 cost of RM 4.2M, made up of MABEL and Altéa middleware APIs RM 1.5M, dynamic bundle UI and Enrich Points hook RM 1.1M, cloud ML serving, MLOps and A/B telemetry RM 1.1M, and QA, PDPA governance and pilot rollout RM 0.5M, and a recurring cost of about RM 1.1M per year from Year 2.
5. THE Normal Case SHALL equal: 65% reach, +3.5pp, RM 85, RM 36.0M extra sales, RM 27.0M gross profit, RM 22.8M Year-1 net profit, +RM 1.94 per passenger, and +16.6% on RM 137M.
6. THE Safe and Best cases SHALL use the values resolved for finding F2 and F3, and the dashboard and proposal SHALL show identical values.
7. THE model SHALL show Year-2 net profit, Year-1 ROI (Year-1 net profit divided by Year-1 cost), and payback months (cost divided by monthly Year-1 net profit) for each scenario, using one formula for all scenarios (finding F10).
8. THE model SHALL show extra RM per passenger across all passengers and across reachable digital passengers (+RM 2.98 in the Normal Case).
9. THE model SHALL track category-level margins in the appendix because seats, lounge, and partner rides differ, while the headline uses the 75% blended margin.

### Requirement 9: Measurement and A/B test

**User Story:** As the commercial team, I want a clear way to prove the engine works before a full rollout.

#### Acceptance Criteria

1. THE test SHALL split eligible passengers 80% Treatment and 20% Control (static checkout).
2. THE test SHALL be validated by MAG's Commercial Analytics and Data Science teams, with Product and CX sign-off.
3. THE proposal SHALL recommend a 3-month pilot on 2-3 routes, including a 1-2 hour business route (for example KL-SIN) and a long-haul leisure route (for example KL-NRT).
4. THE test SHALL track eight KPIs: ancillary attachment per passenger, ancillary RM per passenger, overall route conversion rate, recommendation acceptance rate, click-through rate, revenue per recommendation, customer satisfaction (positive and negative feedback), and refund/cancellation rate. Revenue measures SHALL be reported as **incremental versus Control** (the Treatment-minus-Control lift), not raw revenue, and **dismiss rate** SHALL be a reported KPI, not only a pillar measure (mentor M19).
5. THE test SHALL track pillar measures: segment accuracy and opt-out rate (Right People), buy rate, extra RM per passenger, and drawer "View all" fallback rate (Right Product), conversion by timing window and dismiss rate (Dynamic Timing).
6. THE test SHALL define guardrails: CSI SHALL NOT fall below the 84% baseline, and refund rate SHALL NOT rise versus Control.

### Requirement 10: Power BI dashboard

**User Story:** As an executive reader, I want a one-page before-and-after view, so that I see the lift and the profit case at a glance.

#### Acceptance Criteria

1. THE dashboard SHALL be a single page comparing "Old Way (Static)" and "With Our AI System" in the PBIP project `MH_SmartOffer.pbip`.
2. THE dashboard SHALL provide slicers for Route Type, Passenger Type, and Profit Scenario (Safe, Normal, Best), with Normal Case when nothing is selected.
3. THE dashboard SHALL show Buyers %, Spend per Passenger, and CSI for both groups, with the lift.
4. THE dashboard SHALL show the profit chain: Extra Sales, Gross Profit (75%), Year-1 Cost, Year-1 Net Profit, one scenario at a time.
5. THE dashboard SHALL include a chart of spend by passenger type, a chart of bundle versus single add-on, and a table of all 8 tracked metrics per group.
6. KPIs SHALL use `AVERAGE` across segments and SHALL NOT sum across rows.
7. THE dashboard numbers SHALL equal the numbers in `data/*.csv`, and the Normal Case SHALL equal Requirement 8.5.
8. THE dashboard SHALL label the pilot data as illustrative (Requirement 1.6).
9. THE dashboard SHALL refresh in the Power BI web service without a gateway or credentials.

### Requirement 11: MVP middleware and demo page

**User Story:** As a mentor, I want to click through the experience, so that I can judge how the offers look and behave.

#### Acceptance Criteria

1. THE demo page SHALL call the local MVP middleware and SHALL NOT call real MAG systems.
2. THE prototype SHALL show the Old Way checkout (all eight cards, as in F1) next to the MH SmartOffer checkout for the same passenger, with an illustrative per-passenger revenue tally (Old Way vs MH SmartOffer and the difference), a deliberately-quiet result framed as a correct decision, an honest note that the work-trip signal from the email domain is weak, and a single success metric (incremental ancillary revenue per passenger vs the holdout) with the two guardrails (CSI not below 84%, refund rate not up). The revenue tally SHALL be labelled an assumption to be validated by the pilot, not a forecast.
3. THE prototype SHALL include these scenarios: 1-2 hour business hop, family long-haul flight, weekend shopper, KLIA transit, and sold-out extra legroom, plus a bundle holder who takes MHupgrade (to show the upgrade reward in 5.7).
4. THE prototype SHALL show 1-2 hero cards and a collapsed "View all add-ons" drawer that opens to the remaining cards.
5. THE prototype SHALL let the viewer move through the four trigger stages and see which offers appear, stay quiet, or change.
6. THE prototype SHALL use no real passenger data, no MAG credentials, and only the public MAG imagery and prices captured in the screenshots, or placeholders.
7. THE prototype SHALL show the reason for each ranking in plain language (for example "Short trip, work email: lounge before a meeting").
8. THE middleware SHALL assign each passenger to Treatment or Control (80/20, deterministic) and SHALL return the static Old Way list for Control.
9. WHEN every offer is removed by filters or stock, THE middleware SHALL return a "quiet" response with a reason, not an error.
10. THE demo page SHALL be labelled "illustrative, mock data".
11. THE MVP SHALL have automated tests for each suppression rule, the stock swap, each timing rule, the 80/20 split, the Control response, and each of the five scenarios.

### Requirement 12: Presentation and Q&A readiness

**User Story:** As the presenter, I want to be ready for mentor and judge questions.

#### Acceptance Criteria

1. THE team SHALL prepare a pitch and Q&A pack that maps to the assessment criteria: Feasibility & Implementability, Strategic Alignment, Innovation & Creativity, Clarity of Proposal, Collaboration, Critical Thinking, Presentation & Communication, and Agility.
2. THE pack SHALL include answers to the five mentor questions: biggest ancillary gap, middleware and Altéa feasibility, "Prioritise, Don't Delete" UX, upgrade bundle credit, and pilot route and KPI guardrails.
3. THE pack SHALL link LTBP 3.0 (double sales to RM 24.6B by 2030, keep 84% CSI) to the solution.
4. THE pack SHALL list open questions for mentor Mirza and record his answers.
5. THE pack SHALL include a risks table covering privacy, offer fatigue, stock accuracy, integration effort, and cannibalisation of existing sales.

### Requirement 13: Team delivery and schedule

**User Story:** As the team, I want clear owners and dates, so that nothing is missed before the deadline.

#### Acceptance Criteria

1. THE plan SHALL assign owners per the guidebook: Raif for mentor chat and pitching; Afi and Alif for the website and system demo; Zetty for numbers and the dashboard; Aleeya for research and slide design.
2. THE plan SHALL define milestones with dates working back from 9 December 2026, 9:00 AM.
3. THE plan SHALL include a freeze for numbers, a freeze for slides, and a final review at least one day before submission.
4. THE repository README SHALL describe all deliverables, not only the dashboard.

### Requirement 14: Mentor input handling

**User Story:** As a team member, I want mentor guidance recorded and applied exactly, so that we never contradict the person who knows MAG best.

#### Acceptance Criteria

1. THE team SHALL record each mentor input in `.kiro/specs/mh-smartoffer/mentor-guidance.md`, first in its Inbox section and then, once processed, in its Processed guidance section with the date, the exact quote (or a note that it is reported), a plain explanation, the affected spec sections and deliverables, and a status.
2. THE spec and every deliverable SHALL NOT contradict a logged mentor input.
3. WHEN a mentor input conflicts with a research file or this spec, THE team SHALL update the spec and affected deliverables to match the mentor input.
4. WHEN a mentor input is unclear, THE team SHALL ask the mentor to clarify and SHALL NOT infer its meaning.
5. WHEN a mentor input changes a number, THE team SHALL update the financial model, dashboard, and slides together.
6. THE assistant SHALL NOT invent or paraphrase a mentor quote as if it were verbatim.
7. THE assistant SHALL read `mentor-guidance.md` at the start of each working session and SHALL process any items in its Inbox when asked.
8. EVERY assumption in `app-demo/config/rules.json` SHALL be listed in the Assumptions section of `mentor-guidance.md` with the config key to change, so a mentor correction is a one-line edit.

### Requirement 15: MVP scope and finals placeholders

**User Story:** As the team, I want the MVP kept small and the finals path kept open, so that we finish Stage 1 on time without a rewrite later.

#### Acceptance Criteria

1. THE MVP SHALL include only work that supports a proposal slide, the demo, or a likely judge question.
2. THE design SHALL contain an "MVP versus finals" table that lists, for each area, what is built now and what is a FINALS placeholder.
3. EACH FINALS placeholder SHALL be limited to an interface, a stub, and a roadmap line.
4. THE team SHALL NOT start FINALS implementation until it is told it has been selected.
5. THE proposal SHALL state that the RM 4.2M Year-1 cost is the production estimate and does not include the student MVP.
6. THE proposal SHALL describe the MVP as a prototype on mock data and SHALL NOT present it as a MAG system.

### Requirement 16: Booking demo pages that imitate the Malaysia Airlines booking journey

**User Story:** As a mentor or judge, I want to go through a booking that looks like the real Malaysia Airlines pages and see MH SmartOffer react to what I type, so that I understand how the middleware would work in the real checkout.

#### Acceptance Criteria

1. THE demo SHALL provide separate pages, one per step, that imitate the booking journey: search flights, choose flight and fare, passenger details, extra services, review and confirmation, and an "after booking" page.
2. THE search page SHALL offer demo travellers. WHEN the visitor picks one, THE page SHALL fill every textbox on the search page automatically and SHALL carry the matching passenger, contact, and Enrich details to the later pages.
3. THE visitor SHALL be able to edit any pre-filled value, or ignore the demo travellers and fill everything in by hand.
4. THE pages SHALL ask for the same kinds of information as the real pages: from, to, dates, number of adults, children and infants, cabin; flight and fare family; title, first name, last name, frequent flyer programme and number; contact email and mobile number.
5. THE flight page SHALL show flight times, duration, stops, seats left, and the three Economy fare families (Value, Basic, Flex) and Business, with a price summary and a Confirm button, in the style of the real page.
6. THE passenger page SHALL show one entry per traveller, each opening a details form with a Save button that stays disabled until the required fields are filled.
7. THE middleware SHALL derive its inputs from what was entered: flight time from the route; weekday or weekend from the departure date; days before departure from today's date; party from the passenger counts; email type from the email address; cabin and fare from the choice; connecting at KLIA from the route; Enrich tier from the Enrich number.
8. WHEN the contact email is not on a personal provider (for example gmail.com) and does not end in an educational suffix, THE middleware SHALL treat it as a work email and apply the work-email rules.
9. THE extra services page SHALL show the middleware's picks under "Recommended for you", with a short reason, above "All add-ons", and SHALL let the visitor add a pick to the trip or dismiss it.
10. THE extra services page SHALL let the visitor switch between "With MH SmartOffer" and "Current checkout (same for everyone)".
11. EVERY page SHALL have a clearly marked demo panel that the visitor can hide. The panel SHALL say, in plain language, what the middleware detected from the input and why it showed or hid each offer.
12. THE "after booking" page SHALL show a horizontal timeline of the trip, with each point in time as a step. For each step it SHALL show, as separate collapsible channel menus (mentor M25), what the passenger would see on the website, in an email, and as a mobile message (WhatsApp / SMS / app notification, shown only with consent), including the cases where nothing is sent, and SHALL show the upgrade reward when the passenger bought a bundle earlier.
13. THE demo SHALL provide two demo-only tools, clearly labelled: an Enrich tier selector (the real system would look the tier up) and an "extra legroom sold out" switch.
14. THE forms SHALL validate input and SHALL explain each problem in a sentence next to the field (for example "Return date must be after the departure date").
15. THE booking state SHALL be kept in the browser session only. THE server SHALL store nothing except the event file.
16. EVERY page SHALL carry the text "Demo imitation. Not the real Malaysia Airlines website. Illustrative, mock data." The Malaysia Airlines logo MAY be shown in the booking-page header, used with permission for this demonstration only (second mentor review); the disclaimer banner stays on every page.
17. THE flight schedule, fares, seats left, and flight times used by the demo SHALL be labelled illustrative, except where a figure was taken from the public pages in the research screenshots.
18. EVERY sellable add-on SHALL show a price; no card SHALL read "price to confirm" (second mentor review, M26). Prices not taken from the research screenshots SHALL be logical mock prices labelled "illustrative". Where the real price depends on the passenger's choice (seat position, cabin), the card SHALL show a "from" estimate and say it varies.

### Requirement 17: Plain language

**User Story:** As a reader of the demo and the report, I want everything on screen to be understandable without knowing our internal codes, so that screenshots can go straight into the proposal.

#### Acceptance Criteria

1. THE demo pages SHALL NOT show internal codes or jargon: segment codes (S1 to S5), stage codes (T-72h, T-24h, T-14d), PNR, hero, drawer, Treatment, Control, stock gate, or quiet.
2. THE pages SHALL use these words instead: "booking reference", "Recommended for you", "All add-ons", "With MH SmartOffer", "Current checkout (same for everyone)", "sold-out items removed", "no recommendation right now".
3. THE API SHALL return display labels for stages and passenger groups (for example "3 days before flying", "Short trip for work"), and the pages SHALL show those labels.
4. Product and place names that cannot be avoided (Enrich, MHupgrade, Journify, KLIA) SHALL carry a short description the first time they appear on a page.
5. EVERY explanation shown by the demo SHALL be a full sentence that says what happened and why.
6. THE landing page SHALL include a short glossary that maps each internal term to the words used on screen.

### Requirement 18: Screenshot-driven booking journey features

**User Story:** As a mentor or judge, I want the demo to match the real Malaysia Airlines booking pages and show the middleware acting at more points, so that the idea is believable and complete.

The following come from the screenshots in `research/Screenshots/` (search page, departing/returning flight pages, the upgrade pop-up, passenger details, extra services, fare freeze, and the payment page).

#### Acceptance Criteria

1. THE extra-service cards SHALL use the images supplied in the research folder. (The search page SHALL NOT use these images.)
2. WHEN a return trip is searched, THE demo SHALL show the departing flight and the returning flight on separate pages, each listing all flight options for that leg with the Economy fare families (Value, Basic, Flex) and Business. Business SHALL open into sub-fares (illustrative: Business Saver and Business Flex), the same way Economy opens into families (mentor M8). The Business sub-fare names, inclusions and prices in the MVP are illustrative placeholders pending the mentor (Q19).
3. WHEN the visitor finishes choosing a flight, THE middleware SHALL decide whether to show the "Upgrade to Economy Flex" pop-up.
4. THE middleware SHALL show the upgrade pop-up at most once per booking, SHALL NOT show it when the passenger already chose Economy Flex or Business, and SHALL NOT show it again after the passenger closed it.
5. THE passenger details form SHALL open in a side panel, matching the real page.
6. THE Enrich sign-up prompt SHALL be shown only when the passenger has no Enrich number, and SHALL be hidden for a passenger who already has one.
7. THE passenger form SHALL offer a frequent flyer programme choice that includes Enrich and another airline's programme; whether MAG reads another airline's number SHALL be recorded as an open question for the mentor.
8. THE extra services page SHALL show an image on each service card, using the images supplied in the research folder.
9. THE extra services page SHALL offer Fare Freeze as a middleware-controlled service: shown when the booking is far enough ahead AND on a changeable fare where holding the price is worth it, and hidden for a last-minute booking or an already-flexible fare, so it does not appear on every booking (mentor M9). The exact rule in the MVP is an illustrative placeholder pending the mentor (Q20).
10. THE payment page SHALL offer travel insurance as a middleware-controlled service: shown to newer or occasional travellers, and hidden for frequent flyers (Gold and Platinum) and for a passenger who already holds insurance, because it would then be redundant.
11. EVERY new decision (pop-up, fare freeze, insurance) SHALL be explained in the demo panel in a full sentence, and SHALL be driven by thresholds in the config so the mentor can change them.
12. THE images and flight data SHALL be labelled illustrative, except figures taken from the real booking pages.

## Out of scope

- Building a production recommender or connecting to real MAG, Altéa, or MABEL systems (FINALS placeholders only).
- A new passenger-facing app.
- Any change to Amadeus Altéa core code.
- Real passenger data or real MAG credentials.
- Procurement (SAP Ariba) flows.
- Other case studies in the challenge.
