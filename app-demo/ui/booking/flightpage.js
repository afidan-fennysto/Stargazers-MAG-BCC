/* Shared logic for the departing and returning flight pages.
   Call MHFlight.start("departing") or MHFlight.start("returning").
   On "Done" for a flight, the middleware decides whether to show the upgrade pop-up. */
const MHFlight = (function () {
  const { el, add, empty } = MH;

  const FAMILIES = {
    value: { name: "Economy Value", groups: [
      ["Baggage", ["Cabin baggage 7kg", "Check-in baggage 20kg"]],
      ["Seating and comfort", ["Complimentary snacks / meals & beverages", "Seat selection with a fee"]],
      ["Flexibility", ["Child discount 10%", "Rebooking with a fee and fare difference", "Refund available at a fee"]],
      ["Additional benefits", ["Upgrade with Enrich Points"]]] },
    basic: { name: "Economy Basic", groups: [
      ["Baggage", ["Cabin baggage 7kg", "Check-in baggage 25kg"]],
      ["Seating and comfort", ["Complimentary snacks / meals & beverages", "Free standard seat selection"]],
      ["Flexibility", ["Child discount 15%", "1x complimentary rebooking with fare difference", "Refund available at a fee"]],
      ["Additional benefits", ["Upgrade with Enrich Points", "10% off next flight purchase"]]] },
    flex: { name: "Economy Flex", recommended: true, groups: [
      ["Baggage", ["Cabin baggage 7kg", "Check-in baggage 35kg"]],
      ["Seating and comfort", ["Complimentary snacks / meals & beverages", "Free standard seat selection (15% off extra legroom / emergency exit seats)"]],
      ["Flexibility", ["Child discount 25%", "Unlimited rebooking with fare difference", "Refund available at a fee", "Priority Check-in, Priority Boarding & Priority Baggage"]]] },
    // M8 (ILLUSTRATIVE): Business now opens into two sub-fares, like Economy.
    // Names, inclusions and the price step are placeholders pending the mentor (Q19).
    business_saver: { name: "Business Saver", groups: [
      ["Baggage", ["Check-in baggage 40kg"]],
      ["Seating and comfort", ["Business cabin lie-flat seat", "Lounge access"]],
      ["Flexibility", ["Rebooking with fare difference", "Refund available at a fee"]]] },
    business_flex: { name: "Business Flex", recommended: true, groups: [
      ["Baggage", ["Check-in baggage 50kg"]],
      ["Seating and comfort", ["Business cabin lie-flat seat", "Lounge access", "Priority everything"]],
      ["Flexibility", ["Unlimited free rebooking", "Fully refundable", "Guaranteed upgrade waitlist priority"]]] },
  };
  const BUSINESS_KEYS = ["business_saver", "business_flex"];

  async function start(leg) {
    MH.frame("flight");
    const isReturn = leg === "returning";
    const s0 = MH.requireState(isReturn ? ["search", "departing"] : ["search"]);
    if (!s0) return;
    const search = s0.search;

    if (isReturn && search.trip_type !== "return") { location.href = "/ui/booking/passengers.html"; return; }

    const app = document.getElementById("app");
    const left = el("div"), right = el("aside");
    add(app, left, right);

    const origin = isReturn ? search.destination : search.origin;
    const destination = isReturn ? search.origin : search.destination;
    const date = isReturn ? search.return : search.depart;
    const stateKey = isReturn ? "returning" : "departing";

    const airportName = {};
    (await MH.api("/travel/airports")).forEach(a => airportName[a.code] = a.city);

    let flights = [];
    try {
      flights = await MH.api("/travel/search", { origin, destination, departure_date: date,
        layover_hours: search.layover_hours });
    } catch (e) {
      const c = el("section", "card");
      add(c, el("h1", "", "We could not find flights"), el("p", "", e.message));
      const b = el("a", "btn", "Change search"); b.href = "/ui/booking/search.html"; c.append(b);
      left.append(c);
      return;
    }

    const preset = s0.preset || {};
    let selected = s0[stateKey] || null;
    const open = {};
    const detailsOpen = {};
    const wanted = (selected && selected.flight_id) || (!isReturn ? preset.flight_id : null) || (flights[0] && flights[0].flight_id);
    const wantedFlight = flights.find(f => f.flight_id === wanted) || flights[0];
    const isBiz = (fare) => fare === "business" || BUSINESS_KEYS.includes(fare);
    if (wantedFlight) open[wantedFlight.flight_id] = selected && isBiz(selected.fare) ? "business" : "economy";

    function bizFares(f) {
      // Prefer the sub-fare map (M8); fall back to the single legacy number.
      return f.fares.business_fares || { business_saver: f.fares.business, business_flex: f.fares.business };
    }
    function priceFor(f, fare) {
      if (fare === "business") return f.fares.business;
      if (BUSINESS_KEYS.includes(fare)) return bizFares(f)[fare];
      return f.fares.economy[fare];
    }
    function select(f, fare) {
      selected = { flight_id: f.flight_id, fare, price: priceFor(f, fare), itinerary: f };
      MH.save({ [stateKey]: selected });
      render(); renderPanel();
    }

    function flightCard(f) {
      const card = el("div", "flight"); card.dataset.flight = f.flight_id;
      const top = el("div", "flight-top");
      const main = el("div", "flight-main");
      const times = el("div", "times");
      const dep = el("div", "time", f.depart_time); dep.append(el("small", "", f.origin + (f.legs[0].origin_terminal || "")));
      const arr = el("div", "time", f.arrive_time);
      if (f.arrive_day_offset) arr.append(el("sup", "small", " +" + f.arrive_day_offset));
      arr.append(el("small", "", f.destination));
      const mid = el("div", "route-mid");
      mid.append(el("div", "", f.stops === 0 ? "Non-Stop " + f.duration_text : "1 Stop " + f.duration_text + " via " + f.via),
        el("div", "line"));
      const detailsBtn = el("button", "linkbtn", detailsOpen[f.flight_id] ? "Hide details" : "Flight Details");
      detailsBtn.type = "button";
      detailsBtn.onclick = () => { detailsOpen[f.flight_id] = !detailsOpen[f.flight_id]; render(); };
      mid.append(detailsBtn);
      add(times, dep, mid, arr);
      const meta = el("div", "flight-meta", f.flight_numbers.join(" | "));
      add(main, times, meta);
      if (detailsOpen[f.flight_id]) {
        const d = el("div", "small muted"); d.style.marginTop = "8px";
        f.legs.forEach(l => d.append(el("div", "", l.flight_no + ": " + l.origin + " " + l.depart_time + " to " + l.destination + " " + l.arrive_time + (l.arrive_day_offset ? " (+" + l.arrive_day_offset + ")" : ""))));
        main.append(d);
      }

      const eco = el("button", "fare-box" + (open[f.flight_id] === "economy" ? " open" : "")); eco.type = "button";
      const ecoHead = el("div", "cabin"); ecoHead.append(el("span", "", "Economy"));
      if (f.economy_seats_left <= 5) ecoHead.append(el("span", "tag-red", f.economy_seats_left + (f.economy_seats_left === 1 ? " Seat Left" : " Seats Left")));
      add(eco, ecoHead, el("div", "from", "From MYR"), el("div", "price", Number(f.fares.economy.value).toLocaleString("en-US", { minimumFractionDigits: 2 })));
      eco.onclick = () => { open[f.flight_id] = open[f.flight_id] === "economy" ? null : "economy"; render(); };

      const biz = el("button", "fare-box" + (open[f.flight_id] === "business" ? " open" : "")); biz.type = "button";
      const bizFrom = Math.min(...BUSINESS_KEYS.map(k => bizFares(f)[k]));
      add(biz, el("div", "cabin", "Business"), el("div", "from", "From MYR"),
        el("div", "price", Number(bizFrom).toLocaleString("en-US", { minimumFractionDigits: 2 })));
      biz.onclick = () => { open[f.flight_id] = open[f.flight_id] === "business" ? null : "business"; render(); };

      add(top, main, eco, biz);
      card.append(top);

      if (open[f.flight_id]) {
        const panel = el("div", "fare-panel");
        const cards = el("div", "fare-cards");
        const keys = open[f.flight_id] === "economy" ? ["value", "basic", "flex"] : BUSINESS_KEYS;
        const bizBase = Math.min(...BUSINESS_KEYS.map(k => bizFares(f)[k]));
        keys.forEach(k => {
          const fam = FAMILIES[k];
          const isSel = selected && selected.flight_id === f.flight_id && selected.fare === k;
          const fc = el("div", "fare-card" + (isSel ? " selected" : "")); fc.dataset.fare = k;
          const head = el("div", "head");
          const nm = el("span", "name", fam.name);
          if (fam.recommended) nm.append(el("span", "recommended", "RECOMMENDED"));
          add(head, nm, el("span", "radio-dot"));
          let step;
          if (k === "value") step = MH.money(f.fares.economy.value);
          else if (k === "business_saver") step = MH.money(bizFares(f).business_saver);
          else if (k === "business_flex") step = "+" + MH.money(bizFares(f).business_flex - bizBase);
          else step = "+" + MH.money(f.fares.economy[k] - f.fares.economy.value);
          add(fc, head, el("div", "fprice", step));
          fam.groups.forEach(([g, items]) => { fc.append(el("h4", "", g)); fc.append(MH.list(items)); });
          fc.onclick = () => select(f, k);
          cards.append(fc);
        });
        panel.append(cards);
        card.append(panel);
      }
      return card;
    }

    function depSummaryCard() {
      // On the returning page, show the already-chosen departing flight at the top.
      const dep = s0.departing;
      const c = el("section", "card flat");
      const head = el("div", "row");
      add(head, el("b", "", "Departing flight: " + MH.fmtDate(search.depart)), null);
      c.append(head);
      const f = dep.itinerary;
      const line = el("div", "muted");
      line.textContent = f.depart_time + " " + f.origin + "  →  " + f.arrive_time + " " + f.destination +
        "  ·  " + (f.stops ? "1 Stop via " + f.via : "Non-Stop") + "  ·  " + MH.FARE_NAMES[dep.fare] + "  ·  " + MH.money(dep.price);
      c.append(line);
      return c;
    }

    function sidebar() {
      const c = el("div", "card summary");
      const paying = MH.payingTravellers(search);
      const per = (s0.departing ? s0.departing.price : 0) + (isReturn && selected ? selected.price : 0) ||
                  (selected ? selected.price : 0);
      const total = isReturn
        ? ((s0.departing.price + (selected ? selected.price : 0)) * paying)
        : (selected ? selected.price * paying : 0);
      c.append(el("div", "label", "Total Price"));
      c.append(el("div", "total", MH.money(isReturn && !selected ? s0.departing.price * paying : total)));
      c.append(el("div", "small muted", "for " + paying + " paying traveller" + (paying > 1 ? "s" : "")));
      c.append(el("h3", "", "Trip details"));
      const box = el("div", "trip-box");
      if (s0.departing) {
        const f = s0.departing.itinerary;
        const r = el("div", "row"); add(r, el("span", "", MH.fmtDate(search.depart)), el("b", "", f.depart_time + " → " + f.arrive_time));
        add(box, r, el("div", "muted small", f.origin + " to " + f.destination + " · " + MH.FARE_NAMES[s0.departing.fare]));
      }
      if (isReturn && selected) {
        const f = selected.itinerary;
        const r = el("div", "row"); add(r, el("span", "", MH.fmtDate(search.return)), el("b", "", f.depart_time + " → " + f.arrive_time));
        add(box, r, el("div", "muted small", f.origin + " to " + f.destination + " · " + MH.FARE_NAMES[selected.fare]));
      }
      c.append(box);
      const btn = el("button", "btn block", isReturn ? "Confirm" : "Done");
      btn.disabled = !selected;
      btn.onclick = onDone;
      c.append(btn);
      return c;
    }

    async function onDone() {
      if (!selected) return;
      // The middleware decides whether to show the upgrade pop-up for this leg.
      // A failed decision must never block the booking, so fall through to proceed().
      const popups = MH.load().popups || { seen: [], dismissed: false };
      let d = null;
      try {
        d = await MH.popupDecide(MH.load(), leg, selected.fare, popups.seen, popups.dismissed);
      } catch (e) {
        proceed(false);
        return;
      }
      if (d && d.show) {
        showPopup(d, () => proceed(true), () => proceed(false));
      } else {
        proceed(false);
      }
    }
    function proceed(upgraded) {
      if (upgraded) {
        selected = Object.assign({}, selected, { fare: "flex",
          price: selected.itinerary.fares.economy.flex });
        MH.save({ [stateKey]: selected });
      }
      const popups = MH.load().popups || { seen: [], dismissed: false };
      if (!popups.seen.includes(leg)) popups.seen.push(leg);
      MH.save({ popups });
      if (!isReturn && search.trip_type === "return") location.href = "/ui/booking/returning.html";
      else location.href = "/ui/booking/passengers.html";
    }

    function showPopup(d, onUpgrade, onContinue) {
      const back = el("div", "modal-back");
      const m = el("div", "popup");
      if (d.image) { const im = MH.img(d.image); im.className = "popup-img"; m.append(im); }
      const close = el("button", "popup-close", "×"); close.type = "button";
      const bodyWrap = el("div", "popup-body");
      add(bodyWrap, el("h2", "", d.title),
        el("p", "popup-sub", d.subtitle + " for only"),
        el("div", "popup-price", MH.money(d.upgrade_price_myr)));
      const ul = el("ul", "popup-benefits");
      d.benefits.forEach(b => { const li = el("li", "", b); ul.append(li); });
      ul.append(el("li", "muted", "and more..."));
      bodyWrap.append(ul);
      const actions = el("div", "popup-actions");
      const no = el("button", "linkbtn-light", "Continue without upgrading"); no.type = "button";
      const yes = el("button", "btn-light", "Upgrade now"); yes.type = "button";
      add(actions, no, yes);
      bodyWrap.append(actions);
      m.append(close, bodyWrap);
      back.append(m);
      document.body.append(back);
      const closeFn = (fn) => { back.remove(); fn(); };
      const dismissFn = () => {
        const popups = MH.load().popups || { seen: [], dismissed: false };
        popups.dismissed = true; MH.save({ popups });
        back.remove(); onContinue();
      };
      close.onclick = dismissFn;
      no.onclick = () => closeFn(onContinue);
      yes.onclick = () => closeFn(onUpgrade);
    }

    function render() {
      empty(left); empty(right);
      if (isReturn) left.append(depSummaryCard());
      const head = el("section", "card");
      add(head, el("h1", "", (isReturn ? "Returning flight" : "Departing flight")),
        el("p", "muted small", "Fares, fuel surcharges and applicable taxes may vary depending on the ticket issuance date and exchange rates."),
        el("div", "muted", airportName[origin] + " (" + origin + ") to " + airportName[destination] + " (" + destination + ")  ·  " + MH.fmtDate(date) + "  ·  " + flights.length + " flight result" + (flights.length > 1 ? "s" : "")));
      left.append(head);
      flights.forEach(f => left.append(flightCard(f)));
      right.append(sidebar());
    }

    const body = MH.panel("How this page works");
    function renderPanel() {
      empty(body);
      const a = MH.section("What this page does");
      a.append(MH.list([
        isReturn
          ? "This is the returning flight. On a return trip the departing and returning flights are chosen on separate pages, like the real site."
          : "This is the departing flight. Choose a flight and a fare, then press Done.",
        "When you press Done, MH SmartOffer decides whether to show the 'Upgrade to Economy Flex' pop-up. It shows it at most once and never for someone who already picked Flex or Business.",
        "Business now opens into two sub-fares (Business Saver and Business Flex), the same way Economy opens into Value, Basic and Flex. These Business sub-fares are illustrative placeholders for the demo and the real fares will replace them.",
        "All flight times, fares and seats left are made up for the demo, except one example taken from the real booking page.",
      ]));
      const b = MH.section("What to look for on the pop-up");
      b.append(MH.list([
        "Pick Economy Value on the departing flight and press Done: the pop-up appears once.",
        isReturn
          ? "Because the pop-up already appeared on the departing flight, it is NOT shown again here. That is the middleware avoiding a repeat."
          : "On the returning flight it will be hidden, so the same deal is not pushed twice.",
        "Pick Economy Flex or Business and press Done: no pop-up, because the upgrade would be pointless.",
      ]));
      add(body, a, b, MH.tools(() => {}));
    }

    render();
    renderPanel();
  }

  return { start };
})();
