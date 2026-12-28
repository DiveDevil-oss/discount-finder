"use strict";

// Free games, items and codes. Your choices stay in this browser.
const KEPT = ["kind", "platform", "sort"];
const KINDS = {game: "Full game", item: "Item or extra", beta: "Early access"};
const REGIONS = {asia: "Tested in Asia, may not work elsewhere", locked: "Region locked", unknown: "Region not stated"};
const DAY = 86400000;
const $ = (id) => document.getElementById(id);
const saved = (key) => { try { return localStorage.getItem(`games:${key}`); } catch { return null; } };
const save = (key, value) => { try { localStorage.setItem(`games:${key}`, value); } catch { /* private window */ } };

let result = null;

function make(tag, look, ...inside) {
  const part = document.createElement(tag);
  if (look) part.className = look;
  part.append(...inside.filter(Boolean));
  return part;
}

function say(text, bad = false) {
  $("about").textContent = text;
  $("about").classList.toggle("bad", bad);
}

function link(text, url, look = "") {
  const a = make("a", look, text);
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}

function copyButton(code) {
  const button = make("button", "btn btn-primary", "Copy");
  button.type = "button";
  button.setAttribute("aria-label", `Copy code ${code}`);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code);
      button.textContent = "Copied";
    } catch {
      button.textContent = "Select it and copy";
    }
    setTimeout(() => { button.textContent = "Copy"; }, 2000);
  });
  return button;
}

const day = (text) => new Date(`${text}T12:00:00`);
const showDay = (text) => day(text).toLocaleDateString("en-GB", {day: "numeric", month: "short", year: day(text).getFullYear() === new Date().getFullYear() ? undefined : "numeric"});

const regionTag = (row) => REGIONS[row.region] && make("div", "tags", make("span", `tag region ${row.region}`, REGIONS[row.region]));

function codeCard(rows) {
  return make("li", "station give", make("h3", "", rows[0].game), regionTag(rows[0]), make("ul", "code-list", ...rows.map((row) => make("li", "",
    make("div", "get", make("code", "", row.code), copyButton(row.code), link("Redeem page", row.url)),
    row.gives && make("p", "", row.gives)))));
}

function offerCard(row) {
  const soon = row.ends && day(row.ends) - Date.now() < 3 * DAY;
  const when = row.ends ? `Until ${showDay(row.ends)}` : `No end date${row.listed ? `, listed ${showDay(row.listed)}` : ""}`;
  return make("li", "station give",
    make("h3", "", link(row.name, row.url)),
    make("div", "tags", make("span", "tag kind", KINDS[row.kind]), ...row.platforms.map((name) => make("span", "tag", name)),
      row.own_key && make("span", "tag", "Own key, while they last"),
      REGIONS[row.region] && make("span", `tag region ${row.region}`, REGIONS[row.region])),
    make("p", soon ? "soon" : "", when, row.worth && ` · worth ${row.worth}`),
    row.code && make("div", "get", make("code", "", row.code), copyButton(row.code)),
    (row.about || row.how) && make("details", "", make("summary", "", "How to get it"),
      row.about && make("p", "", row.about), row.how && make("p", "", row.how)));
}

function draw() {
  if (!result) return;
  const kind = $("kind").value, platform = $("platform").value, sort = $("sort").value;
  const words = $("words").value.trim().toLowerCase();
  const has = (...texts) => !words || texts.join(" ").toLowerCase().includes(words);
  // The code games run on PC, phones and PlayStation; a store or console choice hides them.
  const codes = ["all", "code"].includes(kind) && ["all", "PC"].includes(platform) ? result.codes.filter((row) => has(row.game, row.code, row.gives)) : [];
  const wanted = result.offers.filter((row) => (kind === "all" || (kind === "code" ? row.code : row.kind === kind))
    && (platform === "all" || row.platforms.includes(platform)) && has(row.name, row.about));
  const offers = wanted.filter((row) => $("old").checked || !row.old);
  const order = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const newest = (a, b) => order(b.listed ?? "", a.listed ?? "");
  offers.sort((a, b) => (sort === "name" ? a.name.localeCompare(b.name) : sort === "ends" ? order(a.ends ?? "9999", b.ends ?? "9999") : 0) || newest(a, b));

  const hidden = wanted.length - offers.length;
  say([
    codes.length + offers.length ? `${offers.length} giveaway${offers.length === 1 ? "" : "s"} and ${codes.length} code${codes.length === 1 ? "" : "s"}.` : "Nothing found. Try another choice.",
    hidden && `${hidden} old one${hidden === 1 ? "" : "s"} hidden.`,
    result.silent.length && `No answer from ${result.silent.join(" and ")}, so some may be missing or out of date.`,
  ].filter(Boolean).join(" "), result.silent.length > 0);
  $("codes-part").hidden = !codes.length;
  $("offers-part").hidden = !offers.length;
  const perGame = [...new Set(codes.map((row) => row.game))].map((name) => codes.filter((row) => row.game === name));
  $("codes").replaceChildren(...perGame.map(codeCard));
  $("offers").replaceChildren(...offers.map(offerCard));
}

async function load() {
  try {
    const answer = await fetch("api/games");
    const data = await answer.json().catch(() => ({}));
    if (!answer.ok) throw new Error(data.detail || data.error || "Something went wrong. Try again later.");
    result = data;
  } catch (error) {
    return say(error instanceof TypeError ? "Can't reach the server. Try again later." : error.message, true);
  }
  const names = [...new Set(result.offers.flatMap((row) => row.platforms))].sort((a, b) => a.localeCompare(b));
  $("platform").append(...names.map((name) => new Option(name, name)));
  for (const id of KEPT) {
    const value = saved(id);
    if (value && [...$(id).options].some((option) => option.value === value)) $(id).value = value;
  }
  draw();
}

$("ask").addEventListener("submit", (event) => event.preventDefault());
for (const id of KEPT) $(id).addEventListener("change", () => { save(id, $(id).value); draw(); });
$("old").addEventListener("change", draw);
$("words").addEventListener("input", draw);
load();
