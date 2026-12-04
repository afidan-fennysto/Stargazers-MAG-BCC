# MH SmartOffer — System Flowchart

How a request flows through the MVP middleware, from the browser booking demo to the
`Engine.decide()` pipeline and its seven ports. Based on `app/engine.py`, `app/main.py`
and `IMPLEMENTATION.md`.

## 1. How it works (for stakeholders)

```mermaid
flowchart TD
    subgraph CUSTOMER["The customer's journey (Malaysia Airlines website)"]
        P["Customer books a flight<br/>and enters trip details"]
        R["Customer sees 1-2 top add-ons<br/>plus a 'view all' list"]
    end

    P -->|"Trip details: who is travelling,<br/>route, dates, fare chosen"| G1

    subgraph SYSTEM["MH SmartOffer decides what to suggest"]
        direction TB
        G1["1. Understand the trip<br/>Short or long flight? Family or solo?<br/>Business or leisure? Connecting at KL?"]
        G2["2. Group the customer<br/>Match them to one of 5 traveller types"]
        G3["3. Remove what doesn't fit<br/>Skip add-ons they already have<br/>or that make no sense for this trip"]
        G4["4. Drop sold-out items<br/>Only suggest what's actually available"]
        G5["5. Rank what's left<br/>Score each add-on for this traveller"]
        G6["6. Pick the right moment<br/>Show the best 1-2 now; hold the rest<br/>for the right time before the trip"]
        G1 --> G2 --> G3 --> G4 --> G5 --> G6
    end

    G6 -->|"Top picks + the reason for each,<br/>everything else kept in a list"| R

    G6 -.->|"Records what was shown<br/>and what the customer tapped"| LEARN
    R -.->|"Views, taps, purchases"| LEARN

    LEARN["Learning log<br/>Improves future suggestions and<br/>measures extra sales (uplift)"]
```

## 1b. End-to-end request flow (technical detail)

```mermaid
flowchart TD
    subgraph Browser["Browser (ui/)"]
        L["Landing page<br/>index.html"]
        B["Booking demo<br/>6 pages: search → departing →<br/>returning → passengers → extras →<br/>review → journey"]
        C["Side-by-side compare<br/>compare.html"]
        L --> B
        L --> C
        B -->|"MH.bookingPayload()"| REQ
        C -->|"pnr_id of a fixture passenger"| REQ
    end

    REQ["HTTP request"]

    subgraph API["FastAPI (app/main.py)"]
        D["POST /decide"]
        E["POST /events"]
        M["POST /flight-popup<br/>/travel-insurance<br/>/fare-freeze"]
        OTH["GET /scenarios /stages<br/>/demo-travellers<br/>POST /detect-email /reset<br/>POST/GET /travel/*"]
    end

    REQ --> D & E & M & OTH

    D --> DECIDE
    M --> MOMENTS
    E --> EV

    DECIDE["Engine.decide()"]
    MOMENTS["Engine moment decisions<br/>(app/moments.py)"]
    EV["Engine.record_event()<br/>dismissed → SessionState"]

    DECIDE --> PIPE
    MOMENTS --> RESP
    EV --> SINK

    PIPE["Decision pipeline (see diagram 2)"]
    PIPE --> RESP

    RESP["JSON response:<br/>hero cards, drawer, suppressed,<br/>removed_by_stock, reasons, context"]
    RESP --> Browser

    SINK["EventSink →<br/>out/events.jsonl"]
    PIPE --> SINK
```

## 2. The decision pipeline (`Engine.decide`)

```mermaid
flowchart TD
    START(["decide(pnr_id | booking, channel, stage)"]) --> V{"Step 1:<br/>channel & stage valid?"}
    V -->|no| ERR422["422 error"]
    V -->|yes| RES["Step 2: resolve input<br/>pnr_id → PnrProvider + ProfileProvider<br/>booking form → booking_adapter.booking_to_pnr()"]
    RES -->|PNR unknown| ERR404["404 error"]
    RES --> ASSIGN["Step 3: assign group<br/>ExperimentAssigner (80/20 hash)<br/>or force_group"]

    ASSIGN --> GRP{"treatment<br/>or control?"}
    GRP -->|control| CTRL["Control = today's static checkout:<br/>every card, fixed order, no ranking<br/>(push channel → quiet)"]
    CTRL --> OUT

    GRP -->|treatment| CTX["Step 3b: build_context + pick_segment<br/>(context_filter.py) → S1..S5"]
    CTX --> SUP["Step 4: apply_suppression<br/>hide awkward offers (Right People)"]
    SUP --> STOCK["Step 5: apply_stock_gate<br/>remove sold-out via InventoryProvider<br/>(Right Product)"]
    STOCK --> RANK["Step 6: Ranker.rank<br/>scores from config/rules.json<br/>(RuleRanker)"]
    RANK --> TIME["Step 7: timing<br/>check_stage (active?), score_sources,<br/>pick_hero (hero_max, hero_min_score)"]

    TIME --> APPLIC{"stage applies &<br/>hero offers found?"}
    APPLIC -->|no| QUIET["quiet = true<br/>+ quiet_reason<br/>(drawer still full on web)"]
    APPLIC -->|yes| CAP{"push channel &<br/>within frequency cap?<br/>(SessionState)"}
    CAP -->|cap reached| QUIET
    CAP -->|ok / web| HERO["build hero cards<br/>bundle discount, reward lookup<br/>(RewardService for mhupgrade)"]

    QUIET --> OUT
    HERO --> OUT

    OUT["Step 8: assemble response<br/>+ explanations (explain.py)"]
    OUT --> LOG["record 'decision' event<br/>EventSink → out/events.jsonl<br/>(skipped when preview=true)"]
    LOG --> DONE(["return JSON"])
```

## 3. Ports and adapters (hexagonal boundary)

The pipeline only talks to seven ports (`ports/interfaces.py`). `app/wiring.py` is the one
place that binds each port to an adapter. MVP uses mock adapters; FINALS swaps in real systems.

```mermaid
flowchart LR
    ENGINE["Engine<br/>(decision logic)"]

    subgraph PORTS["Ports (interfaces.py)"]
        P1["PnrProvider"]
        P2["InventoryProvider"]
        P3["ProfileProvider"]
        P4["Ranker"]
        P5["ExperimentAssigner"]
        P6["EventSink"]
        P7["RewardService"]
    end

    ENGINE --- P1 & P2 & P3 & P4 & P5 & P6 & P7

    subgraph MVP["MVP adapters (mock.py + app/)"]
        M1["MockPnrProvider → fixtures/pnrs.json"]
        M2["MockInventoryProvider → fixtures/stock.json"]
        M3["MockProfileProvider → fixtures/profiles.json"]
        M4["RuleRanker → config/rules.json"]
        M5["HashExperimentAssigner"]
        M6["JsonlEventSink → out/events.jsonl"]
        M7["EnrichPointsRewardService"]
    end

    subgraph FIN["FINALS stubs (finals.py)"]
        F1["AlteaPnrProvider"]
        F2["AlteaInventoryProvider"]
        F3["MabelProfileProvider"]
        F4["TrainedModelRanker"]
        F5["AnalyticsExperimentAssigner"]
        F6["MabelEventSink"]
        F7["EnrichOrValueStoreRewardService"]
    end

    P1 -.wiring.py.-> M1 & F1
    P2 -.-> M2 & F2
    P3 -.-> M3 & F3
    P4 -.-> M4 & F4
    P5 -.-> M5 & F5
    P6 -.-> M6 & F6
    P7 -.-> M7 & F7
```
