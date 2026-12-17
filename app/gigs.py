"""Live music near a place (UK), free and paid, from Eventbrite and the sites in gig_sites.py.

Eventbrite's town pages list concerts; an event's own page gives the ticket price and the age limit. Only town names go to
the sites, never the visitor's own location. Places come in as POST bodies and nothing is stored.
"""

import asyncio
import json
import re
import time
from collections import defaultdict
from datetime import date, datetime, timedelta

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .fuel import find_place, km_between
from .gig_sites import clean, merge, more_gigs

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; gig-finder/1.0)", "Accept-Language": "en-GB"}
KEEP = 6 * 3600  # seconds before asking for the same page again
KEEP_ERROR = 300
AT_ONCE = 3  # pages at a time from one site, each followed by a pause
PAUSE = 0.5
MOST_TOWNS = 3
MOST_LOOKUPS = 45  # event pages per search
MOST_GIGS = 120

# Gigs are listed per town, so a village or a GPS spot needs the bigger places around it.
CITIES = {
    "Aberdeen": (57.15, -2.09), "Bangor": (53.23, -4.13), "Bath": (51.38, -2.36), "Belfast": (54.60, -5.93),
    "Birmingham": (52.48, -1.90), "Blackpool": (53.82, -3.05), "Bournemouth": (50.72, -1.88), "Bradford": (53.79, -1.75),
    "Brighton": (50.82, -0.14), "Bristol": (51.45, -2.59), "Cambridge": (52.21, 0.12), "Canterbury": (51.28, 1.08),
    "Cardiff": (51.48, -3.18), "Carlisle": (54.89, -2.93), "Chelmsford": (51.74, 0.47), "Cheltenham": (51.90, -2.07),
    "Chester": (53.19, -2.89), "Coventry": (52.41, -1.51), "Derby": (52.92, -1.48), "Derry": (55.00, -7.31),
    "Doncaster": (53.52, -1.13), "Dundee": (56.46, -2.97), "Edinburgh": (55.95, -3.19), "Exeter": (50.72, -3.53),
    "Glasgow": (55.86, -4.25), "Gloucester": (51.86, -2.24), "Grimsby": (53.57, -0.08), "Guildford": (51.24, -0.57),
    "Hereford": (52.06, -2.72), "Hull": (53.74, -0.33), "Inverness": (57.48, -4.22), "Ipswich": (52.06, 1.16),
    "Lancaster": (54.05, -2.80), "Leeds": (53.80, -1.55), "Leicester": (52.64, -1.13), "Lincoln": (53.23, -0.54),
    "Liverpool": (53.41, -2.98), "London": (51.51, -0.13), "Luton": (51.88, -0.42), "Maidstone": (51.27, 0.52),
    "Manchester": (53.48, -2.24), "Middlesbrough": (54.57, -1.23), "Milton Keynes": (52.04, -0.76),
    "Newcastle": (54.97, -1.61), "Northampton": (52.24, -0.90), "Norwich": (52.63, 1.30), "Nottingham": (52.95, -1.15),
    "Oxford": (51.75, -1.26), "Peterborough": (52.57, -0.24), "Plymouth": (50.38, -4.14), "Portsmouth": (50.80, -1.09),
    "Preston": (53.76, -2.70), "Reading": (51.45, -0.97), "Salisbury": (51.07, -1.79), "Sheffield": (53.38, -1.47),
    "Shrewsbury": (52.71, -2.75), "Southampton": (50.90, -1.40), "Stoke-on-Trent": (53.00, -2.18),
    "Swansea": (51.62, -3.94), "Swindon": (51.56, -1.78), "Truro": (50.26, -5.05), "Worcester": (52.19, -2.22),
    "York": (53.96, -1.08),
}

ADULTS = re.compile(r"\b(18|21)\s*\+|\b(over[ -]?|strictly )(18|21)'?s?\b|\b(18|21) (and|or) over\b|\badults only\b", re.I)
ALL_AGES = re.compile(r"\ball ages\b|\bfamily[ -]friendly\b|\bunder[ -]?18'?s? (welcome|event|rave|party)\b|\bu18'?s\b"
                      r"|\bchildren welcome\b|\bkids welcome\b", re.I)

router = APIRouter()
_cache: dict[str, tuple[float, list | dict | None]] = {}
_turns = defaultdict(lambda: asyncio.Semaphore(AT_ONCE))  # one per site


class Search(BaseModel):
    place: str = Field("", max_length=80)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    radius_km: float = Field(32, ge=1, le=100)
    days: int = Field(31, ge=1, le=366)
    most: float = Field(10, ge=0, le=100)


def ages(*texts) -> str | None:
    """What the listing says about age. Most say nothing, so None means: look at the ticket page."""
    text = " ".join(texts)
    return "18+" if ADULTS.search(text) else "All ages" if ALL_AGES.search(text) else None


def parse_list(text: str, free: bool) -> list[dict]:
    """One page of concerts. The site has already split them into free and paid."""
    at = text.find("__SERVER_DATA__")
    if at < 0:
        raise ValueError("Eventbrite's page has changed")
    data, _ = json.JSONDecoder().raw_decode(text, text.index("{", at))
    gigs = []
    for event in data["search_data"]["events"]["results"]:
        try:
            if event.get("is_cancelled") or event.get("is_online_event") or not event["url"].startswith("https://www.eventbrite."):
                continue
            venue = event["primary_venue"]
            name = clean(event["name"])
            gigs.append({
                "name": name, "url": event["url"].split("?")[0], "free": free,
                "start": datetime.fromisoformat(f"{event['start_date']}T{event['start_time']}").isoformat(),
                "venue": clean(venue.get("name")), "town": clean(venue["address"].get("city")),
                "lat": float(venue["address"]["latitude"]), "lon": float(venue["address"]["longitude"]),
                "ages": ages(name, clean(event.get("summary")))})
        except (AttributeError, KeyError, TypeError, ValueError):
            continue  # one odd listing doesn't spoil the rest
    return gigs


def parse_event(text: str) -> dict:
    """Lowest and highest ticket price still on sale (None = none on sale) and the age limit."""
    for block in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", text, re.S):
        try:
            event = json.loads(block)
        except ValueError:
            continue
        if not isinstance(event, dict) or "startDate" not in event:
            continue
        offers = event.get("offers") or []
        low, high = [], []
        for offer in [offers] if isinstance(offers, dict) else offers:
            if str(offer.get("availability", "InStock")).endswith("InStock") and offer.get("priceCurrency", "GBP") == "GBP":
                try:
                    low.append(float(offer.get("lowPrice", offer.get("price"))))
                    high.append(float(offer.get("highPrice", offer.get("price"))))
                except (TypeError, ValueError):
                    pass
        limit = re.search(r'"ageRestriction"\s*:\s*"(all_ages|\d\d?\+)"', text)
        return {"low": min(low, default=None), "high": max(high, default=None),
                "ages": limit.group(1).replace("all_ages", "All ages") if limit
                else ages(clean(event.get("name")), clean(event.get("description")))}
    raise ValueError("Eventbrite's event page has changed")


def list_url(town: str, free: bool, page: int) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", town.lower().replace("'", "")).strip("-")
    return (f"https://www.eventbrite.co.uk/d/united-kingdom--{slug}/{'free' if free else 'paid'}--music--performances/"
            + (f"?page={page}" if page > 1 else ""))


def _kept(url: str):
    """(known, value) from the cache."""
    old = _cache.get(url)
    if old and time.time() - old[0] < (KEEP_ERROR if old[1] is None else KEEP):
        return True, old[1]
    return False, None


async def _get(client, url: str, parse):
    """A parsed page. None = the site didn't answer, or not with that page."""
    async with _turns[url.split("/")[2]]:
        known, value = _kept(url)
        if known:
            return value
        try:
            answer = await client.get(url, headers=HEADERS, timeout=25, follow_redirects=True)
            if "eventbrite" in url and "/d/" in url and "--" not in str(answer.url).split("/d/")[-1].split("/")[0]:
                value = []  # a town that the site doesn't know: it shows the whole country
            elif answer.status_code != 200:
                value = None
            else:
                value = await asyncio.to_thread(parse, answer.text)
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
            value = None
        _cache[url] = (time.time(), value)
        for other in sorted(_cache, key=lambda k: _cache[k][0])[:-1500]:
            del _cache[other]
        await asyncio.sleep(PAUSE)
        return value


def towns_near(lat, lon, radius_km, typed: str = "") -> list[str]:
    near = sorted((km_between(lat, lon, *spot), name) for name, spot in CITIES.items())
    names = [typed] if typed else []
    for km, name in near:
        if name.lower() not in (n.lower() for n in names) and (not names or km <= radius_km + 15):
            names.append(name)
    return names[:MOST_TOWNS]


def near_and_soon(gigs: list[dict], lat, lon, ask: Search, now: datetime) -> list[dict]:
    """Close enough and soon enough, soonest first, each gig once."""
    last = now.date() + timedelta(days=ask.days)
    found = {}
    for gig in gigs:
        start = datetime.fromisoformat(gig["start"])
        km = km_between(lat, lon, gig["lat"], gig["lon"])
        if km > ask.radius_km or start < now - timedelta(hours=1) or start.date() > last or (ask.most == 0 and not gig["free"]):
            continue
        key = (re.sub(r"\W+", "", gig["name"].lower())[:40], gig["town"].lower(), start.date())
        if key not in found or (gig["free"] and not found[key]["free"]):
            found[key] = {k: v for k, v in gig.items() if k not in ("lat", "lon")} | {"km": round(km, 1)}
    return sorted(found.values(), key=lambda g: (g["start"], g["km"]))


def priced(gig: dict, facts: dict | None, most: float) -> dict | None:
    """The gig with its price and age limit, or None when it's too dear, sold out or not known.

    A paid gig with a 0 ticket is usually a carer or baby ticket, so that isn't called free.
    """
    if facts is None:
        price, some = (0.0, False) if gig["free"] else (None, False)
    else:
        price = 0.0 if gig["free"] and facts["low"] in (0, None) else facts["low"]
        some = price == 0 and bool(facts["high"])
        if price == 0 and not gig["free"]:
            price, some = facts["high"], False
    if price is None or price > most:
        return None
    age = gig["ages"] if gig["ages"] == "18+" else (facts or {}).get("ages") or gig["ages"]
    return {k: v for k, v in gig.items() if k != "free"} | {"price": price, "some_free": some, "ages": age}


@router.post("/api/gigs")
async def gigs(request: Request, ask: Search):
    now = datetime.now()
    own = not request.state.public  # Eventbrite's terms: not for visitors from the internet
    async with httpx.AsyncClient() as client:
        if ask.lat is not None and ask.lon is not None:
            lat, lon, name, typed = ask.lat, ask.lon, "you", ""
        else:
            lat, lon, name = await find_place(client, "uk", ask.place)
            typed = "" if re.search(r"\d", name) else name.split(",")[0]
        if not (49 < lat < 61.5 and -9 < lon < 2.5):
            raise HTTPException(400, "Only places in the UK work for gigs.")
        (rows, unknown, missing), (more, silent) = await asyncio.gather(
            eventbrite(client, lat, lon, ask, typed, now) if own else nothing(),
            more_gigs(lambda url, parse: _get(client, url, parse), asyncio.gather, lat, lon, ask.radius_km, now.date()))
    if missing:
        silent = ["Eventbrite"] + silent
    if len(silent) == 3 + own and not rows:
        raise HTTPException(502, "The gig sites aren't answering. Try again in a few minutes.")
    for gig in more:
        about = gig.pop("about")
        gig |= {"free": gig["price"] == 0, "some_free": False, "ages": gig.get("ages") or ages(gig["name"], about)}
    more = near_and_soon(more, lat, lon, ask.model_copy(update={"most": 100}), now)
    found = merge([gig | {"source": "Eventbrite"} for gig in rows] + [{k: v for k, v in gig.items() if k != "free"} for gig in more])
    fits = [gig for gig in found if (ask.most > 0 if gig["price"] is None else gig["price"] <= ask.most)]
    return {"place": ", ".join(dict.fromkeys(name.split(", "))), "gigs": fits, "unknown": unknown, "silent": silent, "eventbrite": own,
            "unpriced": sum(gig["price"] is None for gig in found) if ask.most == 0 else 0}


async def nothing() -> tuple[list[dict], int, bool]:
    return [], 0, False


async def eventbrite(client, lat, lon, ask: Search, typed: str, now: datetime) -> tuple[list[dict], int, bool]:
    """(gigs, how many still have no known price, whether a page is missing)."""
    wanted = [(town, free, page) for i, town in enumerate(towns_near(lat, lon, ask.radius_km, typed))
              for free in ((True,) if ask.most == 0 else (True, False)) for page in ((1,) if i else (1, 2) if free else (1, 2, 3))]
    pages = await asyncio.gather(*(_get(client, list_url(*one), lambda text, free=one[1]: parse_list(text, free)) for one in wanted))
    near = near_and_soon([gig for page in pages if page for gig in page], lat, lon, ask, now)[:MOST_GIGS]
    new = [gig["url"] for gig in near if not _kept(gig["url"])[0]]
    later = set(new[MOST_LOOKUPS:])
    looked = [gig for gig in near if gig["url"] not in later]
    facts = await asyncio.gather(*(_get(client, gig["url"], parse_event) for gig in looked))
    known = {gig["url"]: fact for gig, fact in zip(looked, facts)}
    rows = [row for gig in near if (row := priced(gig, known.get(gig["url"]), ask.most))]
    return rows, sum(known.get(gig["url"]) is None and not gig["free"] for gig in near), any(page is None for page in pages)
