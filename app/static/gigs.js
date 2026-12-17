"use strict";

// Free and cheap gigs. What you typed stays in this browser; your exact location is not kept.
const KM_PER_MILE = 1.609344;
const KEPT = ["place", "radius", "days", "most", "sort"];
const $ = (id) => document.getElementById(id);
const saved = (key) => { try { return localStorage.getItem(`gigs:${key}`); } catch { return null; } };
const save = (key, value) => { try { localStorage.setItem(`gigs:${key}`, value); } catch { /* private window */ } };

let spot = null;
let result = null;

function make(tag, look, ...inside) {
  const part = document.createElement(tag);
  if (look) part.className = look;
  part.append(...inside.filter(Boolean));
  return part;
}

function say(id, text, bad = false) {
  $(id).textContent = text;
  $(id).classList.toggle("bad", bad);
}

function locate() {
  if (!navigator.geolocation) return say("locate-note", "This browser can't share a location. Type a postcode.", true);
  say("locate-note", "Finding you…");
  navigator.geolocation.getCurrentPosition((found) => {
    spot = {lat: found.coords.latitude, lon: found.coords.longitude};
    $("place").value = "";
    say("locate-note", "Using your location.");
    search();
  }, () => say("locate-note", "Your location isn't available. Type a postcode.", true), {timeout: 15000, maximumAge: 300000});
}

async function search(event) {
  event?.preventDefault();
  const place = $("place").value.trim();
  if (!place && !spot) return say("about", "Type a postcode or town, or use your location.", true);
  KEPT.forEach((key) => save(key, $(key).value));
  save("young", $("young").checked ? "1" : "0");
  $("go").disabled = true;
  $("title").textContent = "Looking for gigs…";
  say("about", "Checking prices and ages. The first time can take half a minute.");
  $("gigs").replaceChildren();
  $("sort-part").hidden = true;
  result = null;
  try {
    const answer = await fetch("/api/gigs", {
      method: "POST", headers: {"Content-Type": "application/json"}, signal: AbortSignal.timeout(90000),
      body: JSON.stringify({...(place ? {place} : spot), radius_km: Number($("radius").value), days: Number($("days").value), most: Number($("most").value)}),
    });
    const data = await answer.json().catch(() => ({}));
    if (!answer.ok) throw new Error(typeof data.detail === "string" ? data.detail : "That didn't work. Try again.");
    result = data;
    draw();
  } catch (error) {
    $("title").textContent = "No gigs to show";
    say("about", error.name === "TimeoutError" ? "Eventbrite is slow. Try again in a minute." : error.message, true);
  } finally {
    $("go").disabled = false;
  }
}

function card(gig) {
  const start = new Date(gig.start);
  const day = start.toLocaleDateString("en-GB", {weekday: "short", day: "numeric", month: "short", year: start.getFullYear() === new Date().getFullYear() ? undefined : "numeric"});
  const time = start.toLocaleTimeString("en-GB", {hour: "2-digit", minute: "2-digit"});
  const price = gig.price ? make("div", "price", `£${gig.price.toFixed(2).replace(".00", "")}`, make("small", "", "from")) : make("div", "price free", "Free", gig.some_free && make("small", "", "some tickets cost"));
  const link = make("a", "", gig.name);
  link.href = gig.url;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  const where = [gig.venue, gig.town].filter((part, i, all) => part && all.indexOf(part) === i).join(", ");
  return make("li", "station", price, make("h3", "", link),
    make("p", "cost", `${day}, ${time}`, gig.ages && make("span", "tag", gig.ages)),
    make("p", "", `${where} · ${(gig.km / KM_PER_MILE).toFixed(1)} miles`));
}

function draw() {
  if (!result) return;
  const sort = $("sort").value;
  const rows = result.gigs.filter((gig) => !($("young").checked && gig.ages === "18+"));
  const order = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  rows.sort((a, b) => order(a[sort], b[sort]) || order(a.start, b.start));
  const free = rows.filter((gig) => !gig.price).length;
  $("title").textContent = rows.length ? `${rows.length} gig${rows.length === 1 ? "" : "s"} near ${result.place}` : `No gigs found near ${result.place}`;
  const hidden = result.gigs.length - rows.length;
  say("about", [
    rows.length ? `${free} free.` : "Try further away, more days or a higher price.",
    hidden && `${hidden} for 18+ hidden.`,
    result.unknown && `${result.unknown} more not checked yet: search again to add them.`,
    result.missing && "Eventbrite didn't answer for every town, so some may be missing.",
  ].filter(Boolean).join(" "), result.missing);
  $("sort-part").hidden = rows.length < 2;
  $("gigs").replaceChildren(...rows.map(card));
}

for (const key of KEPT) {
  const old = saved(key);
  if (old !== null && (key === "place" || [...$(key).options].some((option) => option.value === old))) $(key).value = old;
}
$("young").checked = saved("young") !== "0";
$("ask").addEventListener("submit", search);
$("locate").addEventListener("click", locate);
$("place").addEventListener("input", () => { spot = null; say("locate-note", ""); });
$("sort").addEventListener("change", () => { save("sort", $("sort").value); draw(); });
$("young").addEventListener("change", () => { save("young", $("young").checked ? "1" : "0"); draw(); });
if ($("place").value) search();
