# MH SmartOffer — System Flowchart

How a request flows through the prototype, from the booking demo to `Engine.decide()` and its seven ports. Based on `app/engine.py`, `app/main.py` and [`CHANGELOG.md`](CHANGELOG.md).

Three diagrams:

1. **For stakeholders** — the idea in six plain steps.
2. **End to end** — browser → API → engine → response (technical).
3. **The decision pipeline** — every step inside `decide()`.
4. **Ports and adapters** — the boundary to outside systems.

---

## 1. For stakeholders

```mermaid
flowchart TD
    subgraph CUSTOMER["The customer's journey (Malaysia Airlines website)"]
        P["Customer books a flight<br/>and enters trip details"]
        R["Customer sees 1-2 top add-ons<br/>plus a 'view all' list"]
    end

    P -->|"Who is travelling, route,<br/>dates, fare chosen"| G1

    subgraph SYSTEM["MH SmartOffer decides what to suggest"]
        direction TB
        G1["1. Understand the trip<br/>Short or long? Family, group or solo?<br/>Work or leisure? Connecting at KL?"]
        G2["2. Describe the customer<br/>A set of feature tags → one of 5 groups"]
        G3["3. Remove what doesn't fit<br/>Already held, wrong for this trip,<br/>or can't be fulfilled"]
        G4["4. Drop sold-out items<br/>Only suggest what's available"]
        G5["5. Rank what's left<br/>Score each add-on for this traveller"]
        G6["6. Pick the right moment<br/>Best 1-2 now; hold the rest for later.<br/>If nothing fits, one gentle option, never a blank"]
        G1 --> G2 --> G3 --> G4 --> G5 --> G6
    end

    G6 -->|"Top picks + the reason for each,<br/>everything else kept in a list"| R

    G6 -.->|"Records what was shown<br/>and what the customer tapped"| LEARN
    R -.->|"Views, taps, purchases"| LEARN

    LEARN["Learning log<br/>Improves future suggestions and<br/>measures the extra sales (uplift vs control)"]
```

---

## 2. End-to-end request flow (technical)

```mermaid
flowchart TD
    subgraph Browser["Browser (ui/)"]
        L["Landing page<br/>index.html"]
        B["Booking demo<br/>search → departing → returning →<br/>passengers → extras → review → journey"]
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

    D --> DECIDE["Engine.decide()"]
    M --> MOMENTS["Engine nudge decisions<br/>(app/moments.py)"]
    E --> EV["Engine.record_event()<br/>dismissed → SessionState"]

    DECIDE --> PIPE["Decision pipeline (see diagram 3)"]
    PIPE --> RESP
    MOMENTS --> RESP
    EV --> SINK["EventSink →<br/>out/events.jsonl"]

    RESP["JSON response:<br/>hero cards, drawer, suppressed,<br/>removed_by_stock, features, reasons, context"]
    RESP --> Browser
    PIPE --> SINK
```

---

## 3. The decision pipeline (`Engine.decide`)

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

    GRP -->|treatment| CTX["Step 3b: build_context<br/>→ derive_features → pick_segment (S1..S5)"]
    CTX --> SUP["Step 4: apply_suppression<br/>hide awkward + unfulfillable offers<br/>(Right People, Fulfilment)"]
    SUP --> STOCK["Step 5: apply_stock_gate<br/>remove sold-out via InventoryProvider"]
    STOCK --> RANK["Step 6: Ranker.rank<br/>segment scores + group offers<br/>(RuleRanker, config/rules.json)"]
    RANK --> TIME["Step 7: timing<br/>check_stage (active?), score_sources,<br/>pick_hero (hero_max, hero_min_score)"]

    TIME --> APPLIC{"stage applies &<br/>hero offers found?"}
    APPLIC -->|yes| CAP{"push channel &<br/>within frequency cap?"}
    APPLIC -->|"no, but stage applies"| SOFT{"pull channel?<br/>soft fallback available?"}
    SOFT -->|yes| SOFTCARD["one soft card<br/>'available, not a priority'<br/>(_soft_fallback)"]
    SOFT -->|no| QUIET["quiet = true + quiet_reason<br/>(drawer still full on web)"]
    CAP -->|cap reached| QUIET
    CAP -->|ok / web| HERO["build hero cards<br/>bundle discount, reward lookup<br/>(RewardService for mhupgrade)"]

    SOFTCARD --> OUT
    QUIET --> OUT
    HERO --> OUT

    OUT["Step 8: assemble response<br/>+ features + explanations (explain.py)"]
    OUT --> LOG["record 'decision' event<br/>EventSink → out/events.jsonl<br/>(skipped when preview=true)"]
    LOG --> DONE(["return JSON"])
```

---

## 4. Ports and adapters (hexagonal boundary)

The pipeline talks only to seven ports (`ports/interfaces.py`). `app/wiring.py` binds each to an adapter. MVP uses mocks; FINALS swaps in real systems (see [`FINALS.md`](FINALS.md)).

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
