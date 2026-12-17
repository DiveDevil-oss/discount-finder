"""More places to find gigs, next to Eventbrite: local guides and open mic nights.

Each reader turns one page into gigs: name, url, start, venue, town, lat, lon, ages, price (None = not given), source.
"""

import html
import json
import re
from datetime import date, datetime, timedelta

from .fuel import km_between

# Going Out Out: pubs along the south coast. It lists by town, 20 miles around it.
OUT = "https://goingoutout.co.uk"
OUT_TOWNS = {"portsmouth": (50.80, -1.09), "southampton": (50.90, -1.40), "winchester": (51.06, -1.31), "brighton": (50.83, -0.14)}
OUT_REACH = 32
OUT_PAGES = 4

# The Flash, a community radio station: this week's pub gigs, as plain text without map positions.
FLASH = "https://theflashonair.co.uk/local-live-music-guide-guide/"
FLASH_TOWNS = {
    "Portsmouth": (50.80, -1.09), "Southsea": (50.785, -1.08), "Cosham": (50.84, -1.07), "Drayton": (50.845, -1.04),
    "Port Solent": (50.84, -1.10), "Gosport": (50.795, -1.13), "Lee-on-the-Solent": (50.80, -1.20),
    "Lee on the Solent": (50.80, -1.20), "Stubbington": (50.83, -1.21), "Fareham": (50.85, -1.18), "Titchfield": (50.85, -1.23),
    "Portchester": (50.84, -1.12), "Wickham": (50.90, -1.19), "Swanmore": (50.95, -1.18), "Bishops Waltham": (50.95, -1.21),
    "Denmead": (50.90, -1.07), "Catherington": (50.93, -1.01), "Waterlooville": (50.88, -1.03), "Horndean": (50.91, -1.00),
    "Clanfield": (50.94, -1.01), "Petersfield": (51.00, -0.94), "Rowlands Castle": (50.89, -0.96), "Bedhampton": (50.855, -1.00),
    "Havant": (50.85, -0.98), "Emsworth": (50.85, -0.94), "Hayling Island": (50.79, -0.98), "Southbourne": (50.85, -0.91),
    "Bosham": (50.83, -0.86), "Chichester": (50.84, -0.78), "Selsey": (50.73, -0.79), "Bognor": (50.78, -0.67),
    "Southampton": (50.90, -1.40),
}

# Open mic nights all over the UK: an open list by GigXchange (CC BY 4.0), so the site must be named.
OPEN_MICS = "https://huggingface.co/datasets/gigxchange/uk-open-mic-directory/resolve/main/listings/train.jsonl"
# Nights that are only "monthly" or "every two weeks" are left out: the list doesn't say which week.
WEEK_OF_MONTH = {"weekly": "Every {day}", "first_dow": "First {day} of the month", "second_dow": "Second {day} of the month",
                 "third_dow": "Third {day} of the month", "fourth_dow": "Fourth {day} of the month", "last_dow": "Last {day} of the month"}


def clean(text) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(text or ""))).split())


def parse_out_list(text: str) -> list[str]:
    if "</html>" not in text.lower():
        raise ValueError("Going Out Out's page has changed")
    return list(dict.fromkeys(OUT + path for path in re.findall(r'href="(?:https://goingoutout\.co\.uk)?(/events/[\w%.~-]+/\w{26})"', text)))


def parse_out_event(text: str) -> dict:
    for block in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", text, re.S):
        event = json.loads(block)
        if not isinstance(event, dict) or event.get("@type") != "Event":
            continue
        place, offer = event["location"], event.get("offers") or {}
        price = offer.get("price") if isinstance(offer, dict) else None
        return {"name": clean(event["name"]), "start": datetime.fromisoformat(event["startDate"]).replace(tzinfo=None).isoformat(),
                "venue": clean(place["name"]), "town": clean(place["address"].get("addressLocality")),
                "lat": float(place["geo"]["latitude"]), "lon": float(place["geo"]["longitude"]),
                "price": 0.0 if event.get("isAccessibleForFree") else float(price) if price not in (None, "") else None,
                "about": clean(event.get("description")), "off": "Cancelled" in str(event.get("eventStatus"))}
    raise ValueError("Going Out Out's event page has changed")


def parse_flash(text: str) -> list[dict]:
    """The guide is written by hand: a bold day, then a line per gig: act – pub in a street, town, starting at 8.00pm."""
    gigs, day = [], None
    for line in map(clean, re.findall(r"<p[^>]*>(.*?)</p>", text, re.S)):
        head = re.fullmatch(r"[A-Z]+DAY (\d+)(?:ST|ND|RD|TH) ([A-Z]+) (\d{4})", line.upper())
        if head:
            day = datetime.strptime(" ".join(head.groups()).title(), "%d %B %Y").date()
            continue
        time = re.search(r",? start(?:ing|s) (?:at|from) (\d{1,2})(?:[.:](\d{2}))? ?([ap])m", line, re.I)
        dashes = list(re.finditer(r"\s[–—-]\s*", line[:time.start()])) if time else []
        if not day or not dashes:
            continue
        act, where = line[:dashes[-1].start()], line[dashes[-1].end():time.start()]
        towns = [(at, town) for town in FLASH_TOWNS if (at := where.lower().rfind(town.lower())) >= 0]
        if not towns:
            continue
        town = max(towns)[1]
        hour = int(time[1]) % 12 + (12 if time[3].lower() == "p" else 0)
        name = re.split(r" \(|,? hosted by |[’'] (?:hosted|and|presents?) | [–—] ", act)[0].strip(" '‘’\"“”,")
        pounds = re.search(r"£ ?(\d+(?:\.\d{2})?)", line)
        gigs.append({
            "name": name[:120], "url": FLASH, "start": datetime(day.year, day.month, day.day, hour, int(time[2] or 0)).isoformat(),
            "venue": re.split(r" (?:in|at|on) |,", where)[0], "town": town, "lat": FLASH_TOWNS[town][0], "lon": FLASH_TOWNS[town][1],
            "price": 0.0 if re.search(r"free (entry|admission)|(entry|admission) is free", line, re.I) else float(pounds[1]) if pounds else None,
            "about": line})
    if not gigs:
        raise ValueError("The Flash's guide has changed")
    return gigs


def parse_open_mics(text: str) -> list[dict]:
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    return [{k: row[k] for k in ("venue_name", "city", "lat", "lng", "day_of_week", "day_of_week_index", "frequency", "start_time",
                                 "entry_fee_gbp", "age_policy", "url")}
            for row in rows if row["verification_confidence"] != "closed" and row["frequency"] in WEEK_OF_MONTH
            and None not in (row["lat"], row["lng"], row["start_time"], row["day_of_week_index"]) and row["url"].startswith("https://gigxchange.app/")]


def next_night(frequency: str, weekday: int, today: date) -> date:
    """The next date of a repeating night. Weekdays count from Sunday = 0."""
    day = today + timedelta(days=(weekday - 1 - today.weekday()) % 7)
    while frequency != "weekly":
        last = (day + timedelta(days=7)).month != day.month
        if last if frequency == "last_dow" else (day.day - 1) // 7 == ["first_dow", "second_dow", "third_dow", "fourth_dow"].index(frequency):
            break
        day += timedelta(days=7)
    return day


def open_mic(row: dict, today: date) -> dict:
    day = next_night(row["frequency"], row["day_of_week_index"], today)
    fee = row["entry_fee_gbp"]
    return {"name": f"Open mic at {clean(row['venue_name'])}", "url": row["url"], "start": f"{day}T{row['start_time']}",
            "venue": clean(row["venue_name"]), "town": clean(row["city"]), "lat": row["lat"], "lon": row["lng"],
            "price": None if fee is None else float(fee), "about": "", "ages": {"all": "All ages"}.get(row["age_policy"], row["age_policy"]),
            "note": WEEK_OF_MONTH[row["frequency"]].format(day=row["day_of_week"]), "source": "GigXchange"}


async def more_gigs(get, together, lat: float, lon: float, radius_km: float, today: date) -> tuple[list[dict], list[str]]:
    """(gigs, sites that didn't answer). get(url, parse) gives a parsed page, or None without an answer."""
    async def out():
        towns = [town for town, spot in OUT_TOWNS.items() if km_between(lat, lon, *spot) <= radius_km + OUT_REACH]
        pages = []
        for town in towns:
            for page in range(1, OUT_PAGES + 1):
                pages.append(await get(f"{OUT}/events?location={town}&radius=20&category=1&page={page}", parse_out_list))
                if not pages[-1] or len(pages[-1]) < 12:
                    break
        urls = list(dict.fromkeys(url for page in pages for url in page or []))
        events = await together(*(get(url, parse_out_event) for url in urls))
        gigs = [event | {"url": url, "source": "Going Out Out"} for url, event in zip(urls, events) if event and not event["off"]]
        return gigs, None in pages or (bool(urls) and not gigs)

    async def flash():
        if min(km_between(lat, lon, *spot) for spot in FLASH_TOWNS.values()) > radius_km:
            return [], False
        gigs = await get(FLASH, parse_flash)
        return [gig | {"source": "The Flash"} for gig in gigs or []], gigs is None

    async def open_mics():
        rows = await get(OPEN_MICS, parse_open_mics)
        return [open_mic(row, today) for row in rows or [] if km_between(lat, lon, row["lat"], row["lng"]) <= radius_km], rows is None

    found = await together(out(), flash(), open_mics())
    names = ("Going Out Out", "The Flash", "GigXchange")
    return [gig for gigs, _ in found for gig in gigs], [name for name, (_, silent) in zip(names, found) if silent]


def _short(text: str) -> str:
    return re.sub(r"\W+", "", re.sub(r"\b(the|pub|bar|live|music|band|and|at)\b", " ", text.lower().replace("&", " and ")))


def same_gig(a: dict, b: dict) -> bool:
    """The same gig on two sites: that day, in that pub, and the same act or about the same time."""
    if a["source"] == b["source"] or a["start"][:10] != b["start"][:10]:
        return False
    one, two = _short(a["venue"]), _short(b["venue"])
    if min(len(one), len(two)) < 3 or not (one in two or two in one) or abs(a["km"] - b["km"]) > 8:
        return False
    act, other = _short(a["name"]), _short(b["name"])
    apart = abs(datetime.fromisoformat(a["start"]) - datetime.fromisoformat(b["start"]))
    return apart <= timedelta(minutes=45) or (min(len(act), len(other)) >= 4 and (act in other or other in act))


def merge(gigs: list[dict]) -> list[dict]:
    """Each gig once. The first one stays, and takes a price or age limit it misses from the other."""
    kept = []
    for gig in gigs:
        twin = next((k for k in kept if same_gig(k, gig)), None)
        if not twin:
            kept.append(gig)
            continue
        if twin["price"] is None:
            twin["price"] = gig["price"]
        if gig["ages"] == "18+" or not twin["ages"]:
            twin["ages"] = gig["ages"]
    return kept
