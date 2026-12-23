// Inferni Discount Finder front end.

const DEFAULTS = {
  uk: { shopping: ["boots", "amazon", "asos", "tkmaxx"], food: ["deliveroo", "justeat", "dominos"] },
  pl: { shopping: ["pl-allegro", "pl-zalando", "pl-notino", "pl-mediaexpert"], food: ["pl-pyszne", "pl-glovo", "pl-mcdonalds"] },
  nl: { shopping: ["nl-bol", "nl-zalando", "nl-hema", "nl-kruidvat"], food: ["nl-thuisbezorgd", "nl-ubereats", "nl-dominos"] },
  us: { shopping: ["us-amazon", "us-target", "us-walmart", "us-bestbuy"], food: ["us-doordash", "us-ubereats", "us-dominos"] },
  ca: { shopping: ["ca-amazon", "ca-walmart", "ca-canadiantire", "ca-bestbuy"], food: ["ca-skip", "ca-doordash", "ca-dominos"] },
  se: { shopping: ["se-amazon", "se-ellos", "se-apotea", "se-elgiganten"], food: ["se-foodora", "se-wolt", "se-hellofresh"] },
};
const COUNTRY = {
  uk: { money: "£ off", tagline: "Verified codes from Britain’s favourite shops, gathered in one place.",
        sources: "VoucherCodes, HotUKDeals and MyVoucherCodes" },
  pl: { money: "zł off", tagline: "Codes and deals from Poland’s favourite shops, gathered in one place.",
        sources: "Pepper.pl" },
  nl: { money: "€ off", tagline: "Verified codes from the Netherlands’ favourite shops, gathered in one place.",
        sources: "Kortingscode.nl" },
  us: { money: "$ off", tagline: "Verified codes from America’s favourite stores, gathered in one place.",
        sources: "CouponFollow and Coupons.com" },
  ca: { money: "$ off", tagline: "Verified codes from Canada’s favourite stores, gathered in one place.",
        sources: "CouponFollow and Picodi" },
  se: { money: "kr off", tagline: "Verified codes from Sweden’s favourite shops, gathered in one place.",
        sources: "Cuponation and Picodi" },
};
const TAG_LABELS = {
  delivery: "Delivery",
  pounds: "£ off",
  percent: "% off",
  gift: "Free gifts & extras",
};
const CATEGORY_ORDER = [
  "Marketplace", "Health & Beauty", "Fashion", "Department Stores", "Sports", "Electricals & Home", "Books & Toys", "Pets",
  "Takeaway & Delivery", "Restaurants", "Groceries", "Meal Kits", "Coffee, Treats & Wine",
];
const SECTION_HINT = {
  shopping: "Fashion, beauty, home and more",
  food: "Takeaways, restaurants, groceries and treats",
};

const store = {
  get: (k, d) => { try { return JSON.parse(localStorage.getItem("df:" + k)) ?? d; } catch { return d; } },
  set: (k, v) => localStorage.setItem("df:" + k, JSON.stringify(v)),
};

// UK keeps the original storage keys so existing lists survive.
const listKey = (country, section) => country === "uk" ? `list:${section}` : `list:${country}:${section}`;

const state = {
  catalogue: [],
  country: COUNTRY[store.get("country", "uk")] ? store.get("country", "uk") : "uk",
  section: store.get("section", "shopping"),
  lists: { shopping: [], food: [] },
  current: { shopping: null, food: null },
  results: {},          // retailer id -> API data
  pending: {},          // retailer id -> Promise
  filter: "all",
  showDeals: store.get("showDeals", false),
};

const $ = (s, root = document) => root.querySelector(s);
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
};
const icon = (paths) => `<svg viewBox="0 0 24 24" aria-hidden="true">${paths}</svg>`;
const ICONS = {
  plus: icon('<path d="M12 5v14M5 12h14"/>'),
  x: icon('<path d="M7 7l10 10M17 7L7 17"/>'),
  copy: icon('<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>'),
  check: icon('<path d="M5 12.5l4.5 4.5L19 7.5"/>'),
  out: icon('<path d="M14 5h5v5"/><path d="M19 5l-8 8"/><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>'),
  ticket: icon('<path d="M4 8a2 2 0 0 0 2-2h12a2 2 0 0 0 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 0-2 2H6a2 2 0 0 0-2-2v-2a2 2 0 0 0 0-4z"/><path d="M14 6v12" stroke-dasharray="2 2.5"/>'),
};

const byId = (id) => state.catalogue.find((r) => r.id === id);
const list = () => state.lists[state.section];
const currentId = () => state.current[state.section];

function monogram(name) {
  const words = name.replace(/[^A-Za-z0-9& ]/g, "").split(/\s+/).filter((w) => w && w !== "&");
  const text = words.length > 1 ? words[0][0] + words[1][0] : name.replace(/[^A-Za-z0-9]/g, "").slice(0, 2);
  let h = 0;
  for (const c of name) h = (h * 31 + c.charCodeAt(0)) % 360;
  const span = el("span", "mono", text.toUpperCase());
  span.style.setProperty("--h", h);
  span.setAttribute("aria-hidden", "true");
  return span;
}

function siteLabel(url) {
  return url.replace(/^https?:\/\/(www\.)?/, "").replace(/\/.*$/, "");
}

/* ---------- Data ---------- */

function load(id, refresh = false) {
  if (!refresh && state.results[id]) return Promise.resolve(state.results[id]);
  if (!refresh && state.pending[id]) return state.pending[id];
  const p = fetch(`api/offers/${id}${refresh ? "?refresh=true" : ""}`)
    .then(async (r) => {
      if (r.status === 401) { location.href = "login"; throw new Error("Signed out"); }
      if (r.status === 429) { const said = await r.json(); throw new Error(said.detail || said.error); }
      if (!r.ok) throw new Error(`Server said ${r.status}`);
      return r.json();
    })
    .then((data) => { state.results[id] = data; return data; })
    .finally(() => { delete state.pending[id]; });
  state.pending[id] = p;
  return p;
}

// Fill in code counts on the tiles, two shops at a time.
async function warmCounts() {
  const queue = list().filter((id) => !state.results[id]);
  const worker = async () => {
    while (queue.length) {
      const id = queue.shift();
      const p = load(id);
      updateTile(id);
      try { await p; } catch { /* the tile just stays without a count */ }
      updateTile(id);
    }
  };
  await Promise.all([worker(), worker()]);
}

/* ---------- Country switch ---------- */

function setCountry(country) {
  state.country = country;
  store.set("country", country);
  $("#country").value = country;
  TAG_LABELS.pounds = COUNTRY[country].money;
  $("#tagline").textContent = COUNTRY[country].tagline;
  $("#source-names").textContent = COUNTRY[country].sources;
  for (const s of ["shopping", "food"]) {
    const saved = store.get(listKey(country, s), DEFAULTS[country][s]);
    state.lists[s] = saved.filter((id) => byId(id)?.section === s && byId(id)?.country === country);
  }
  state.current = { shopping: null, food: null };
  setSection(state.section === "food" ? "food" : "shopping");
}

/* ---------- Section switch ---------- */

function setSection(section) {
  state.section = section;
  store.set("section", section);
  state.filter = "all";
  document.querySelectorAll(".sections button").forEach((b) =>
    b.setAttribute("aria-selected", String(b.dataset.section === section)));
  movePill();
  $("#shelf-hint").textContent = SECTION_HINT[section];
  renderTiles();
  const cur = currentId() && list().includes(currentId()) ? currentId() : list()[0];
  if (cur) select(cur);
  else $("#results").hidden = true;
  warmCounts();
}

function movePill() {
  const btn = $(`.sections button[aria-selected="true"]`);
  const pill = $(".sections-pill");
  if (!btn) return;
  pill.style.width = btn.offsetWidth + "px";
  pill.style.transform = `translateX(${btn.offsetLeft - 5}px)`;
}

/* ---------- Tiles ---------- */

function countText(id) {
  const d = state.results[id];
  if (!d) return state.pending[id] ? "Checking…" : "";
  const n = d.offers.length;
  if (n) return `${n} verified code${n === 1 ? "" : "s"}`;
  const deals = (d.deals || []).length;
  return deals ? `${deals} deals, no codes` : "Nothing right now";
}

function updateTile(id) {
  const t = document.querySelector(`.tile[data-id="${id}"] .tile-count`);
  if (!t) return;
  t.textContent = countText(id);
  t.classList.toggle("has", !!state.results[id]?.offers.length);
}

function renderTiles() {
  const box = $("#tiles");
  box.innerHTML = "";
  for (const id of list()) {
    const r = byId(id);
    if (!r) continue;
    const tile = el("div", "tile" + (id === currentId() ? " active" : ""));
    tile.dataset.id = id;
    tile.setAttribute("role", "button");
    tile.tabIndex = 0;
    tile.setAttribute("aria-label", `Show codes for ${r.name}`);
    const text = el("span", "tile-text");
    text.append(el("span", "tile-name", r.name), el("span", "tile-count", countText(id)));
    const rm = el("button", "tile-remove");
    rm.innerHTML = ICONS.x;
    rm.title = `Remove ${r.name}`;
    rm.setAttribute("aria-label", `Remove ${r.name}`);
    rm.onclick = (e) => { e.stopPropagation(); removeShop(id); };
    tile.append(monogram(r.name), text, rm);
    tile.onclick = () => select(id);
    tile.onkeydown = (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(id); } };
    box.appendChild(tile);
    updateTile(id);
  }
  const add = el("button", "tile tile-add");
  add.innerHTML = `${ICONS.plus}<span>Add a shop</span>`;
  add.onclick = openPicker;
  box.appendChild(add);
}

function saveList() {
  store.set(listKey(state.country, state.section), list());
}

function addShop(id) {
  if (!list().includes(id)) list().push(id);
  saveList();
  renderTiles();
  select(id);
}

function removeShop(id) {
  state.lists[state.section] = list().filter((x) => x !== id);
  saveList();
  if (currentId() === id) {
    state.current[state.section] = null;
    if (list().length) select(list()[0]);
    else $("#results").hidden = true;
  }
  renderTiles();
}

/* ---------- Picker ---------- */

function openPicker() {
  $("#picker-search").value = "";
  renderPicker();
  $("#picker").showModal();
  $("#picker-search").focus();
}

function renderPicker() {
  const q = $("#picker-search").value.trim().toLowerCase();
  const box = $("#picker-list");
  box.innerHTML = "";
  const shops = state.catalogue.filter((r) => r.section === state.section && r.country === state.country &&
    (!q || r.name.toLowerCase().includes(q) || r.category.toLowerCase().includes(q)));
  const groups = {};
  for (const r of shops) (groups[r.category] ||= []).push(r);
  const rank = (c) => { const i = CATEGORY_ORDER.indexOf(c); return i < 0 ? 99 : i; };
  for (const [cat, rs] of Object.entries(groups).sort((a, b) => rank(a[0]) - rank(b[0]))) {
    const g = el("div", "picker-group");
    g.append(el("h3", null, cat));
    const grid = el("div", "picker-grid");
    for (const r of rs) {
      const added = list().includes(r.id);
      const b = el("button", "pick" + (added ? " added" : ""));
      b.type = "button";
      b.append(monogram(r.name), el("span", null, added ? `${r.name} ✓` : r.name));
      b.disabled = added;
      b.onclick = () => { $("#picker").close(); addShop(r.id); warmCounts(); };
      grid.append(b);
    }
    g.append(grid);
    box.append(g);
  }
  if (!shops.length) box.append(el("p", "picker-none", `No shops match “${q}”.`));
}

/* ---------- Results ---------- */

async function select(id, refresh = false) {
  const r = byId(id);
  state.current[state.section] = id;
  document.querySelectorAll(".tile").forEach((t) => t.classList.toggle("active", t.dataset.id === id));
  $("#results").hidden = false;
  if (!refresh) $("#offers-scroll").scrollTop = 0;
  const mono = monogram(r.name);
  mono.id = "r-mono";
  mono.classList.add("mono-lg");
  $("#r-mono").replaceWith(mono);
  $("#r-name").textContent = r.name;
  $("#r-site").textContent = siteLabel(r.website) + " ↗";
  $("#r-site").href = r.website;

  if (!state.results[id] || refresh) {
    $("#summary").textContent = `Searching voucher sites for ${r.name}…`;
    $("#filters").innerHTML = "";
    $("#sources").innerHTML = "";
    $("#offers").innerHTML = "";
    for (let i = 0; i < 3; i++) $("#offers").append(el("div", "skeleton"));
    $("#refresh").disabled = true;
    $("#refresh").classList.add("spinning");
  }
  const p = load(id, refresh);
  updateTile(id);
  try {
    await p;
    if (currentId() !== id) return;
    render();
  } catch (err) {
    if (currentId() !== id) return;
    $("#offers").innerHTML = "";
    $("#offers").append(emptyState("Couldn’t reach the voucher sites", `${err.message}. Try again in a moment.`, true));
    $("#summary").textContent = "";
  } finally {
    $("#refresh").disabled = false;
    $("#refresh").classList.remove("spinning");
    updateTile(id);
  }
}

function emptyState(title, text, withRetry) {
  const box = el("div", "empty");
  box.innerHTML = ICONS.ticket;
  box.append(el("h3", null, title), el("p", null, text));
  if (withRetry) {
    const b = el("button", "btn btn-ghost", "Try again");
    b.onclick = () => select(currentId(), true);
    box.append(b);
  }
  return box;
}

function render() {
  const data = state.results[currentId()];
  const codes = data.offers;
  const allDeals = data.deals || [];
  const deals = state.showDeals ? allDeals : [];
  const all = codes.concat(deals);

  // Summary
  const sum = $("#summary");
  sum.innerHTML = "";
  const shown = codes.filter((o) => o.code).length;
  const when = new Date(data.fetched_at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const parts = [];
  if (codes.length) {
    const s = el("span");
    s.append(el("strong", null, `${codes.length} verified code${codes.length === 1 ? "" : "s"}`));
    if (shown && shown < codes.length) s.append(document.createTextNode(` · ${shown} ready to copy`));
    parts.push(s);
  } else {
    parts.push(el("span", null, "No verified codes right now"));
  }
  if (allDeals.length) parts.push(el("span", null, state.showDeals ? `${allDeals.length} deals` : `${allDeals.length} deals hidden`));
  parts.push(el("span", null, `Checked ${when}`));
  parts.forEach((p, i) => { if (i) sum.append(el("span", "dot", "•")); sum.append(p); });

  // Filters
  const fbox = $("#filters");
  fbox.innerHTML = "";
  if (all.length) {
    const opts = [["all", "All", all.length],
      ...Object.entries(TAG_LABELS).map(([k, l]) => [k, l, all.filter((o) => o.tags.includes(k)).length])];
    for (const [key, label, n] of opts) {
      const b = el("button", "filter" + (state.filter === key ? " on" : ""));
      b.append(el("span", null, label), el("span", "n", n));
      b.disabled = n === 0 && state.filter !== key;
      b.onclick = () => { state.filter = key; render(); };
      fbox.append(b);
    }
  }

  // Offers
  const box = $("#offers");
  box.innerHTML = "";
  const match = (o) => state.filter === "all" || o.tags.includes(state.filter);
  const vCodes = codes.filter(match);
  const vDeals = deals.filter(match);

  if (!vCodes.length && !vDeals.length) {
    if (all.length) {
      box.append(emptyState(`No ${TAG_LABELS[state.filter]} offers`, "Try another filter."));
    } else if (allDeals.length) {
      const e = emptyState("No verified codes today",
        `${data.retailer.name} has ${allDeals.length} deals that need no code. Want to see them?`);
      const b = el("button", "btn btn-primary", "Show deals");
      b.onclick = () => setShowDeals(true);
      e.append(b);
      box.append(e);
    } else {
      box.append(emptyState("Nothing verified right now", "Voucher sites update often, so check back later.", true));
    }
  } else {
    let i = 0;
    for (const o of vCodes) box.append(ticket(o, false, i++, data.retailer));
    if (vDeals.length) {
      const h = el("div", "section-label");
      h.append(document.createTextNode("Deals · no code needed "), el("span", "n", `(${vDeals.length})`));
      box.append(h);
      for (const o of vDeals) box.append(ticket(o, true, i++, data.retailer));
    }
  }

  // Sources
  const src = $("#sources");
  src.innerHTML = "";
  src.append(el("span", null, "Sources:"));
  for (const s of data.sources) {
    const n = all.filter((o) => o.source === s.name).length;
    if (s.ok) {
      const a = el("a", null, `${s.name} (${n})`);
      a.href = s.url; a.target = "_blank"; a.rel = "noopener";
      src.append(a);
    } else {
      const b = el("span", "bad", `${s.name} unavailable`);
      b.title = s.error;
      src.append(b);
    }
  }
}

// The headline saving, shown big on the left of each offer like the big voucher sites do.
function valueBadge(title, isDeal) {
  const t = title.replace(/\s+/g, " ");
  let m;
  if ((m = t.match(/([£$€])\s?(\d+(?:[.,]\d+)?)\s*(?:off|korting|voordeel)/i) || t.match(/(?:save|off)\s*(?:up to\s*)?([£$€])\s?(\d+(?:[.,]\d+)?)/i)))
    return [m[1] + m[2].replace(/\.00$/, ""), "OFF"];
  if ((m = t.match(/(\d+(?:[.,]\d+)?)\s?zł/i))) return [m[1] + " zł", "OFF"];
  if ((m = t.match(/(\d+(?:[.,]\d+)?)\s?euro korting/i))) return ["€" + m[1], "OFF"];
  if ((m = t.match(/(\d[\d ]*)(?::-|\s?kr(?:onor)?\b)\s*(?:extra\s*)?rabatt/i) || t.match(/(?:rabatt (?:på|med)|spara) (?:upp till )?(\d[\d ]*)(?::-|\s?kr(?:onor)?\b)/i)))
    return [m[1].trim() + " kr", "OFF"];
  if ((m = t.match(/(\d{1,2}(?:[.,]\d+)?)\s?%/))) return [m[1] + "%", "OFF"];
  if (/half price|halva priset/i.test(t)) return ["50%", "OFF"];
  if (/free (?:standard |next[- ]day |express )?(?:shipping|delivery)|darmow\w* dostaw|dostawa gratis|gratis (?:bezorg|verzend)\w*|(?:bezorging|verzending) gratis|(?:fri|gratis) (?:frakt|leverans)/i.test(t)) return ["FREE", "DELIVERY"];
  if (/\bbogo\b|buy one,? get one|\b\d\s?\+\s?1\b|2 for 1|two for one/i.test(t)) return ["BOGO", "OFFER"];
  if ((m = t.match(/([£$€])\s?(\d+(?:[.,]\d+)?)/))) return [m[1] + m[2].replace(/\.00$/, ""), /gift card|credit|reward/i.test(t) ? "REWARD" : "PRICE"];
  if (/\bfree\b|gratis|prezent|\bgåva\b|på köpet/i.test(t)) return ["FREE", "GIFT"];
  return isDeal ? ["DEAL", "NO CODE"] : ["CODE", "VERIFIED"];
}

function ticket(o, isDeal, index, retailer) {
  const node = $("#offer-tpl").content.firstElementChild.cloneNode(true);
  node.style.animationDelay = Math.min(index * 25, 300) + "ms";
  const [big, small] = valueBadge(o.title, isDeal);
  const value = $(".ticket-value", node);
  value.append(el("strong", big.length > 4 ? "long" : null, big), el("span", null, small));
  if (isDeal) node.classList.add("is-deal");
  if (o.code) node.classList.add("has-code");
  $(".chip-verified", node).hidden = !o.verified;
  $(".chip-nocode", node).hidden = !isDeal;
  const tags = $(".tags", node);
  for (const t of o.tags) tags.append(el("span", `chip tag-${t}`, TAG_LABELS[t]));
  $(".ticket-title", node).textContent = o.title;
  const expires = o.expires && (/^\d/.test(o.expires) ? `Expires ${o.expires}` : o.expires);
  $(".ticket-info", node).textContent = [expires, o.note, `via ${o.source}`].filter(Boolean).join("  ·  ");

  const stub = $(".ticket-stub", node);
  if (o.code) {
    stub.append(el("div", "code", o.code));
    const btn = el("button", "btn btn-primary");
    btn.innerHTML = `${ICONS.copy}<span>Copy code</span>`;
    btn.onclick = () => copyCode(o.code, btn, retailer);
    stub.append(btn);
  } else {
    const a = el("a", "btn btn-ghost");
    a.href = o.url; a.target = "_blank"; a.rel = "noopener";
    a.innerHTML = `<span>${isDeal ? "See deal" : "Reveal code"}</span>${ICONS.out}`;
    a.title = `Opens ${o.source}`;
    stub.append(a);
  }
  return node;
}

let toastTimer;
async function copyCode(code, btn, retailer) {
  try {
    await navigator.clipboard.writeText(code);
  } catch {
    const ta = Object.assign(document.createElement("textarea"), { value: code });
    document.body.append(ta); ta.select(); document.execCommand("copy"); ta.remove();
  }
  btn.classList.add("done");
  btn.innerHTML = `${ICONS.check}<span>Copied</span>`;
  setTimeout(() => { btn.classList.remove("done"); btn.innerHTML = `${ICONS.copy}<span>Copy code</span>`; }, 1800);

  const t = $("#toast");
  t.innerHTML = "";
  const msg = el("span");
  msg.append(el("b", null, code), document.createTextNode(" copied. Paste it at checkout."));
  const go = el("a", null, `Go to ${retailer.name} ↗`);
  go.href = retailer.website; go.target = "_blank"; go.rel = "noopener";
  t.append(msg, go);
  t.hidden = false;
  t.style.animation = "none"; void t.offsetWidth; t.style.animation = "";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { t.hidden = true; }, 5000);
}

function setShowDeals(on) {
  state.showDeals = on;
  store.set("showDeals", on);
  $("#show-deals").checked = on;
  if (currentId() && state.results[currentId()]) render();
}

/* ---------- Wire up ---------- */

document.querySelectorAll(".sections button").forEach((b) => (b.onclick = () => setSection(b.dataset.section)));
$("#show-deals").checked = state.showDeals;
$("#show-deals").onchange = (e) => setShowDeals(e.target.checked);
$("#refresh").onclick = () => currentId() && select(currentId(), true);
$("#picker-search").oninput = renderPicker;
$("#country").onchange = (e) => setCountry(e.target.value);
$("#picker").addEventListener("click", (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });
window.addEventListener("resize", movePill);

async function showUser() {
  const me = await (await fetch("api/me")).json();
  if (!me.auth || !me.user) return;
  $("#user-name").textContent = me.user.name;
  if (me.user.avatar) { $("#user-avatar").src = me.user.avatar; $("#user-avatar").hidden = false; }
  $("#userbar").hidden = false;
}

(async function init() {
  const res = await fetch("api/retailers");
  if (res.status === 401) { location.href = "login"; return; }
  state.catalogue = await res.json();
  showUser();
  setCountry(state.country);
  if (document.fonts?.ready) document.fonts.ready.then(movePill);
})();
