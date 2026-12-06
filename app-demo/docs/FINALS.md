# FINALS placeholders

Nothing on this page is built. Each item has an interface in `ports/interfaces.py` and a stub in `ports/finals.py` that raises `NotImplementedError("FINALS")`. Real work starts **only if** the team is told it reached the finals (spec Requirement 15).

To switch one on later: write the adapter in the stub, then change one line in `app/wiring.py` so the port uses it. The decision logic does not change. This is the point of the ports — see diagram 4 in [`FLOWCHART.md`](FLOWCHART.md).

Open questions below reference `.kiro/specs/mh-smartoffer/mentor-guidance.md`.

## The seven ports

| Port | MVP (now) | FINALS adapter | Needs from MAG | Open question |
|------|-----------|----------------|----------------|---------------|
| `PnrProvider` | `fixtures/pnrs.json` | `AlteaPnrProvider` | Read access to Altéa PNR data through MAG's middleware API | Q2 |
| `InventoryProvider` | `fixtures/stock.json` | `AlteaInventoryProvider` | Live seat and lounge inventory API | How fresh must stock be? |
| `ProfileProvider` | `fixtures/profiles.json` | `MabelProfileProvider` | MABEL (Databricks) daily batch, by Enrich ID | Mentor M2: segments built natively in MABEL |
| `Ranker` | `app/ranker.py` (weights in `rules.json`) | `TrainedModelRanker` | Pilot data to train on, MLOps to serve the model | Which model type? Decide after the pilot |
| `ExperimentAssigner` | Hash of passenger ID, 80/20 | `AnalyticsExperimentAssigner` | MAG Commercial Analytics experiment service | Who owns assignment? |
| `EventSink` | `out/events.jsonl` | `MabelEventSink` | Telemetry pipeline into MABEL and the 8-KPI dashboard | Event schema sign-off |
| `RewardService` | Enrich Points message only | `EnrichOrValueStoreRewardService` | Enrich Points hook, or Value Store credit | Q4 |

## Other finals work with no stub yet

| Area | What is needed |
|------|----------------|
| Anti-spam state | `app/state.py` keeps the reminder cap and dismissals in memory. Finals needs a persistent per-passenger store. |
| Channels | Real web, app, email and chatbot integration, plus WhatsApp / SMS / push if the mentor confirms them (M20, Q30). The MVP has a web demo and email-shaped responses; the extra push channels are illustrative placeholders. |
| Illustrative values to confirm | Business sub-fares (Q19), the Fare Freeze rule (Q20), child offers and prices (Q23), group offers (Q25), the partner list and capacity threshold (Q26–Q28). Each is a config change once the mentor answers. |
| Privacy | PDPA consent checks per channel, data minimisation, an audit log. |
| Security | Authentication on the API and a MAG security review. |
| Deployment | Running inside MAG's in-house middleware instead of on a laptop. |
| A/B pilot | 3 months on 2-3 routes, with CSI at or above 84% and refund rate not above Control as guardrails. |
