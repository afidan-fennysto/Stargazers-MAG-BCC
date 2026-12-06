/* Shared code for the booking demo pages.
   Keeps the visitor's booking in sessionStorage (browser only, gone when the tab closes). */
const MH = (function () {
  const KEY = "mh_demo_v1";
  const PANEL_KEY = "mh_demo_panel_hidden";
  // The departing and returning flight pages share one "Flight" step in the bar
  // (the real site does the same), so both map to step id "flight".
  const STEPS = [
    { id: "search", label: "Search", href: "/ui/booking/search.html" },
    { id: "flight", label: "Flight", href: "/ui/booking/departing.html" },
    { id: "passengers", label: "Passenger", href: "/ui/booking/passengers.html" },
    { id: "extras", label: "Extra Services", href: "/ui/booking/extras.html" },
    { id: "review", label: "Review & Pay", href: "/ui/booking/review.html" },
  ];
  const IMG_BASE = "/ui/assets/img/";

  // ---------- tiny DOM helpers (textContent only, so typed text is never run as HTML) ----------
  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function empty(node) { while (node.firstChild) node.removeChild(node.firstChild); return node; }
  function add(parent, ...kids) { kids.forEach(k => { if (k) parent.append(k); }); return parent; }

  // ---------- session state ----------
  function load() { try { return JSON.parse(sessionStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
  function save(patch) { const s = Object.assign(load(), patch); sessionStorage.setItem(KEY, JSON.stringify(s)); return s; }
  function reset() { sessionStorage.removeItem(KEY); }

  // ---------- API ----------
  async function api(path, body) {
    const res = await fetch(path, body === undefined ? undefined :
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    let data = null;
    try { data = await res.json(); } catch (e) { /* not JSON */ }
    if (!res.ok) throw new Error((data && data.detail) || res.statusText);
    return data;
  }

  // ---------- formatting ----------
  function money(v) { return "MYR " + Number(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }
  function pad(n) { return String(n).padStart(2, "0"); }
  function iso(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function parseIso(s) { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); }
  function addDays(d, n) { const r = new Date(d.getFullYear(), d.getMonth(), d.getDate()); r.setDate(r.getDate() + n); return r; }
  function fmtDate(s) {
    return parseIso(s).toLocaleDateString("en-GB", { weekday: "short", day: "2-digit", month: "short", year: "numeric" });
  }
  function todayIso() { return iso(new Date()); }
  /* "next weekday at least N days ahead" or "next Friday at least N days ahead" */
  function resolveDate(rule) {
    let d = addDays(new Date(), rule.min_days_ahead);
    const ok = x => rule.day_type === "friday" ? x.getDay() === 5 : (x.getDay() >= 1 && x.getDay() <= 4);
    while (!ok(d)) d = addDays(d, 1);
    return iso(d);
  }

  // ---------- page frame ----------
  function frame(activeId) {
    const root = document.getElementById("mh-header");
    empty(root);
    add(root, el("div", "imitation-banner", "Demo imitation. Not the real Malaysia Airlines website. Illustrative, mock data."));
    const header = el("header", "mh-header");
    const mark = el("div", "wordmark");
    const logo = el("img", "brand-logo"); logo.src = IMG_BASE + "mh-logo.webp";
    logo.alt = "Malaysia Airlines"; logo.width = 142; logo.height = 35;
    mark.append(logo, el("span", "", "demo"));
    const links = el("div", "header-links");
    const home = el("a", "", "Demo home"); home.href = "/ui/index.html";
    const again = el("a", "", "Start again"); again.href = "/ui/booking/search.html";
    again.onclick = () => reset();
    add(links, home, again);
    add(header, mark, links);
    root.append(header);
    if (activeId) {
      const nav = el("nav", "steps");
      const idx = STEPS.findIndex(s => s.id === activeId);
      STEPS.forEach((s, i) => {
        const a = el(i < idx ? "a" : "span", "step" + (i < idx ? " done" : "") + (i === idx ? " active" : ""));
        if (i < idx) a.href = s.href;
        add(a, el("b", "", String(i + 1)), document.createTextNode(s.label));
        nav.append(a);
      });
      root.append(nav);
    }
  }

  // ---------- demo panel ----------
  let panelBody = null;
  function panel(title) {
    const wrap = el("div", "demo-panel");
    const bar = el("div", "bar");
    add(bar, el("span", "badge", "DEMO PANEL"), el("span", "", title || "What MH SmartOffer sees"));
    const hide = el("button", "", "Hide panel");
    hide.onclick = () => setPanelHidden(true);
    bar.append(hide);
    panelBody = el("div", "body");
    add(wrap, bar, panelBody);
    const show = el("button", "demo-show", "Show demo panel");
    show.onclick = () => setPanelHidden(false);
    document.body.append(wrap, show);
    setPanelHidden(sessionStorage.getItem(PANEL_KEY) === "1");
    return panelBody;
  }
  function setPanelHidden(hidden) {
    sessionStorage.setItem(PANEL_KEY, hidden ? "1" : "0");
    document.body.classList.toggle("demo-hidden", hidden);
    document.body.classList.toggle("panel-open", !hidden);
  }
  function section(heading) { const s = el("div"); s.append(el("h4", "", heading)); return s; }
  function list(items, cls) {
    const ul = el("ul");
    items.forEach(t => ul.append(el("li", cls || "", t)));
    return ul;
  }
  function note(text) { return el("div", "muted", text); }

  /* Demo-only tools: Enrich tier selector and the sold-out switch. */
  function tools(onChange) {
    const s = load();
    const box = section("Demo tools (demo only)");
    const tierLabel = el("label", "", "Enrich member level (the real system looks this up): ");
    const sel = el("select");
    [["", "Look up from the Enrich number"], ["none", "No level"], ["club", "Club"], ["silver", "Silver"],
     ["gold", "Gold"], ["platinum", "Platinum"]].forEach(([v, t]) => {
      const o = el("option", "", t); o.value = v; sel.append(o);
    });
    sel.value = (s.tools && s.tools.tier) || "";
    tierLabel.append(sel);
    const soldLabel = el("label");
    const cb = el("input"); cb.type = "checkbox"; cb.checked = !!(s.tools && s.tools.sold_out);
    soldLabel.append(cb, document.createTextNode(" Extra legroom seats are sold out on this flight"));
    const update = () => { save({ tools: { tier: sel.value, sold_out: cb.checked } }); onChange(); };
    sel.onchange = update; cb.onchange = update;
    add(box, tierLabel, soldLabel,
      note("In a real test, 80% of passengers would see MH SmartOffer and 20% the current checkout. This demo always shows MH SmartOffer so you can see it work."));
    return box;
  }

  // ---------- building the middleware request from the saved booking ----------
  function img(name) { const i = el("img"); i.src = IMG_BASE + name; i.alt = ""; i.loading = "lazy"; return i; }

  function bookingPayload(s, holdsOverride) {
    const search = s.search || {};
    const dep = s.departing || null;   // chosen departing flight {flight_id, fare, price, itinerary}
    const enrichTraveller = (s.travellers || []).find(t => t.kind === "adult" && t.ff_program === "enrich" && t.ff_number);
    return {
      origin: search.origin, destination: search.destination,
      departure_date: search.depart,
      return_date: search.trip_type === "return" ? (search.return || null) : null,
      adults: search.adults, children: search.children, infants: search.infants,
      fare: dep ? dep.fare : "value",
      flight_id: dep ? dep.flight_id : null,
      layover_hours: search.layover_hours || null,
      contact_email: (s.contact || {}).email || "",
      enrich_number: enrichTraveller ? enrichTraveller.ff_number : "",
      enrich_tier: (s.tools && s.tools.tier) || null,
      holds: holdsOverride !== undefined ? holdsOverride : (s.cart || []).map(c => c.offer_id),
      holds_insurance: !!s.holds_insurance,
    };
  }
  function popupDecide(s, leg, chosenFare, seenBefore, dismissed) {
    return api("/flight-popup", { booking: bookingPayload(s), leg, chosen_fare: chosenFare,
      seen_before: seenBefore || [], dismissed: !!dismissed });
  }
  function insuranceDecide(s) { return api("/travel-insurance", { booking: bookingPayload(s), holds_insurance: !!s.holds_insurance }); }
  function fareFreezeDecide(s) { return api("/fare-freeze", { booking: bookingPayload(s) }); }
  function stockOverride(s) { return s.tools && s.tools.sold_out ? { extra_legroom: 0 } : {}; }
  function decide(s, stage, channel, opts) {
    opts = opts || {};
    return api("/decide", {
      booking: bookingPayload(s, opts.holds), channel: channel || "web", stage: stage || "booking",
      stock_override: stockOverride(s), force_group: opts.group || "treatment", preview: !!opts.preview,
    });
  }

  // ---------- small shared pieces ----------
  const FARE_NAMES = { value: "Economy Value", basic: "Economy Basic", flex: "Economy Flex",
    business: "Business", business_saver: "Business Saver", business_flex: "Business Flex" };
  function people(search) {
    const parts = [];
    if (search.adults) parts.push(search.adults + (search.adults > 1 ? " adults" : " adult"));
    if (search.children) parts.push(search.children + (search.children > 1 ? " children" : " child"));
    if (search.infants) parts.push(search.infants + (search.infants > 1 ? " infants" : " infant"));
    return parts.join(", ");
  }
  function payingTravellers(search) { return (search.adults || 0) + (search.children || 0); }
  function legFare(s) {
    // price of one seat across both chosen legs (returning only on a return trip)
    let per = s.departing ? s.departing.price : 0;
    if ((s.search || {}).trip_type === "return" && s.returning) per += s.returning.price;
    return per;
  }
  function tripTotal(s) { return legFare(s) * payingTravellers(s.search); }
  function cartTotals(s) {
    let sum = 0, tbc = 0;
    (s.cart || []).forEach(c => { if (c.price === null || c.price === undefined) tbc += 1; else sum += c.price; });
    return { sum, tbc };
  }
  function requireState(keys) {
    const s = load();
    for (const k of keys) {
      if (!s[k]) { location.href = "/ui/booking/search.html"; return null; }
    }
    return s;
  }
  function priceNode(card) {
    const p = el("div", "price");
    if (card.offer_price_myr !== null && card.offer_price_myr !== undefined) {
      p.append(el("span", "was", money(card.from_myr)), document.createTextNode(money(card.offer_price_myr)),
        el("div", "small muted", card.discount_pct + "% bundle discount"));
    } else if (card.from_myr !== null && card.from_myr !== undefined) {
      p.append(el("span", "small muted", "From "), document.createTextNode(money(card.from_myr)));
    } else if (card.price_note === "Included") {
      p.append(document.createTextNode("Included"));
    } else {
      p.append(el("span", "small muted", "Price to be confirmed"));
    }
    return p;
  }
  function cartPrice(card) {
    if (card.offer_price_myr !== null && card.offer_price_myr !== undefined) return card.offer_price_myr;
    if (card.from_myr !== null && card.from_myr !== undefined) return card.from_myr;
    if (card.price_note === "Included") return 0;
    return null;
  }

  return { el, empty, add, img, load, save, reset, api, money, iso, parseIso, addDays, fmtDate, todayIso, resolveDate,
           frame, panel, section, list, note, tools, bookingPayload, stockOverride, decide,
           popupDecide, insuranceDecide, fareFreezeDecide, FARE_NAMES, people,
           payingTravellers, legFare, tripTotal, cartTotals, requireState, priceNode, cartPrice, STEPS };
})();
