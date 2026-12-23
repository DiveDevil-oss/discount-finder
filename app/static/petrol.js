"use strict";

const $ = (id) => document.getElementById(id);
const MPG = 282.481; // miles per UK gallon <-> litres per 100 km
const KM_PER_MILE = 1.609344;
const DAY = 86400;

const SOURCE = {
  uk: "Prices: the government's Fuel Finder, updated twice a day. Check the sign before you fill up.",
  nl: "Prices: ANWB. Check the sign before you fill up.",
  ca: "Prices: Régie essence Québec. Other provinces have no free list. Check the sign before you fill up.",
};

let spot = null; // the device's own location; kept on this page only, never saved
let result = null;
let asked = 0;

const saved = (key, other) => { try { return localStorage.getItem(`fuel:${key}`) ?? other; } catch { return other; } };
const save = (key, value) => { try { localStorage.setItem(`fuel:${key}`, value); } catch { /* private window */ } };

function make(tag, look, ...inside) {
  const node = document.createElement(tag);
  if (look) node.className = look;
  node.append(...inside);
  return node;
}

function say(id, text, bad = false) {
  $(id).textContent = text;
  $(id).classList.toggle("bad", bad);
}

async function post(path, body) {
  const answer = await fetch(path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    signal: AbortSignal.timeout(90000),
  }).catch(() => { throw new Error("No answer. Check your connection and try again."); });
  const data = await answer.json().catch(() => ({}));
  if (!answer.ok) throw new Error(typeof data.detail === "string" ? data.detail : data.error || "That didn't work. Check what you typed.");
  return data;
}

const country = () => $("country").value;
const inMpg = () => country() === "uk";
const per100 = () => (inMpg() ? MPG / Number($("use").value) : Number($("use").value));
const showUse = (litres) => { $("use").value = (inMpg() ? MPG / litres : litres).toFixed(1); };

function setCountry() {
  save("country", country());
  $("use-label").textContent = inMpg() ? "Miles per gallon" : "Litres per 100 km";
  showUse(Number(saved("per100", 7)));
  $("place").placeholder = { uk: "M1 1AE or Wigan", nl: "Utrecht", ca: "Montréal" }[country()];
  $("source").textContent = SOURCE[country()];
  result = null;
  asked += 1;
  $("go").disabled = false;
  draw();
}

function locate() {
  if (!window.isSecureContext || !navigator.geolocation) {
    return say("locate-note", "Your browser only shares location on a secure (https) address. Type a postcode instead.", true);
  }
  say("locate-note", "Asking your device…");
  navigator.geolocation.getCurrentPosition((found) => {
    // About 100 metres: close enough for petrol.
    spot = { lat: Number(found.coords.latitude.toFixed(3)), lon: Number(found.coords.longitude.toFixed(3)) };
    $("place").value = "";
    say("locate-note", "Using your location. It isn't saved.");
    search();
  }, () => say("locate-note", "No location. Allow it in your browser, or type a postcode.", true),
  { timeout: 15000, maximumAge: 300000 });
}

async function search(event) {
  event?.preventDefault();
  const place = $("place").value.trim();
  if (place) { spot = null; say("locate-note", ""); }
  if (!place && !spot) { say("about", "Type a postcode or town, or use your location.", true); return $("place").focus(); }
  if (!$("ask").reportValidity()) return;
  const mine = ++asked;
  save("per100", per100());
  for (const id of ["fuel", "litres", "radius"]) save(id, $(id).value);
  $("go").disabled = true;
  result = null;
  draw();
  say("about", "Looking for prices…");
  try {
    const found = await post("api/fuel", {
      country: country(), place, ...(spot || {}), fuel: $("fuel").value, radius_km: Number($("radius").value),
      litres: Number($("litres").value), per_100km: Math.min(40, Math.max(1, per100())),
    });
    if (mine !== asked) return;
    result = found;
    draw();
    if (innerWidth < 900) $("title").scrollIntoView({ block: "start" }); // the form fills a phone's screen
  } catch (error) {
    if (mine === asked) say("about", error.message, true);
  } finally {
    if (mine === asked) $("go").disabled = false;
  }
}

const cash = (value) => result.money + value.toFixed(2);
const litrePrice = (value) => (country() === "nl" ? `€${value.toFixed(3)}` : `${(value * 100).toFixed(1)}${country() === "uk" ? "p" : "¢"}`);
const away = (km) => (inMpg() ? `${(km / KM_PER_MILE).toFixed(1)} miles` : `${km.toFixed(1)} km`);

function card(station, best) {
  const title = station.brand && !station.name.toLowerCase().includes(station.brand.toLowerCase())
    ? `${station.brand} · ${station.name}` : station.name;
  const map = make("a", "", "Directions");
  map.href = `https://www.google.com/maps/dir/?api=1&destination=${station.lat},${station.lon}`;
  map.target = "_blank";
  map.rel = "noopener noreferrer";
  const where = make("p", "", `${away(station.km)} · ${station.address} · `, map);
  const cost = make("p", "cost", `${cash(station.fill)} + ${cash(station.drive)} drive = ${cash(station.total)}`);
  const days = station.seen ? Math.floor((Date.now() / 1000 - station.seen) / DAY) : 0;
  if (days >= 7) cost.append(" ", make("span", "old", `Price is ${days} days old`));
  return make("li", best ? "station best" : "station",
    make("div", "price", litrePrice(station.price), make("small", "", "per litre")), make("h3", "", title), where, cost);
}

function draw() {
  $("stations").replaceChildren();
  $("sort-part").hidden = !result?.stations.length;
  $("title").textContent = result ? `Near ${result.place}` : "Where do you want to fill up?";
  if (!result) return say("about", "Type a postcode or town, or use your location.");
  if (!result.stations.length) return say("about", "No stations with that fuel here. Try further away.", true);
  const by = $("sort").value;
  const rows = result.stations.filter((s) => $("costco").checked || !/costco/i.test(`${s.brand} ${s.name}`))
    .sort((a, b) => a[by] - b[by] || a.total - b.total);
  if (!rows.length) return say("about", "Only Costco sells that fuel here, and it needs a card. Try further away.", true);
  const usual = result.usual - rows[0].price;
  const saves = usual * Number($("litres").value);
  const hidden = result.stations.length - rows.length;
  say("about", `${result.found - hidden} stations.${hidden ? " Costco is left out (members only)." : ""}${saves >= 0.5 ? ` The first is ${cash(saves)} cheaper at the pump than the middle price here.` : ""} Drive cost is an estimate, there and back.`);
  $("stations").append(...rows.map((row, i) => card(row, i === 0)));
}

$("country").value = ["uk", "nl", "ca"].includes(saved("country", "uk")) ? saved("country", "uk") : "uk";
for (const id of ["fuel", "litres", "radius"]) {
  const before = $(id).value;
  $(id).value = saved(id, before);
  if (!$(id).value) $(id).value = before;
}
$("country").addEventListener("change", () => { spot = null; $("place").value = ""; say("locate-note", ""); setCountry(); });
$("locate").addEventListener("click", locate);
$("sort").addEventListener("change", draw);
$("costco").checked = saved("costco", "") === "yes";
$("costco").addEventListener("change", () => { save("costco", $("costco").checked ? "yes" : ""); if (result) draw(); });
$("ask").addEventListener("submit", search);
setCountry();
