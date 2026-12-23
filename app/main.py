"""Inferni Discount Finder: collects UK retailer discount codes from public voucher sites."""

import asyncio
import re
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from . import auth, fuel, games, gigs, limits
from .retailers import BY_ID, RETAILERS
from .sources import SOURCES

CACHE_SECONDS = 30 * 60
STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Inferni Discount Finder", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.include_router(auth.router)
app.include_router(fuel.router)
app.include_router(gigs.router)
app.include_router(games.router)
# The login check runs inside the session middleware (added last = outermost), so it can read the cookie.
app.middleware("http")(auth.require_login)
app.add_middleware(SessionMiddleware, secret_key=auth.SESSION_SECRET, session_cookie="df_session",
                   max_age=auth.SESSION_DAYS * 86400, same_site="lax", https_only=auth.HTTPS)
app.middleware("http")(limits.limit_traffic)  # outermost: counts before anything else runs

if not auth.ENABLED:
    print("Discount Finder: Discord login is OFF (DISCORD_AUTH=off). Anyone who can reach it can use it, within app/limits.py.")
elif not auth.CONFIGURED:
    print("Discount Finder: Discord login is on but not set up; see .env.example. Nobody can sign in yet.")

_cache: dict[str, tuple[float, dict]] = {}
_locks: dict[str, asyncio.Lock] = {}


def _norm(title: str) -> str:
    return re.sub(r"[^a-z0-9£$€%ąćęłńóśźż]+", " ", title.lower()).strip()


_STOP = set("""a an and at by code codes discount for from get in off on or orders order over plus promo
save select selected spend the this to up use using voucher when with your all any extra free first new""".split())


def _fingerprint(title: str, retailer: str) -> tuple[frozenset, frozenset]:
    """Amounts (e.g. £600, $20, 10%) and product words, to spot one offer listed by two sites."""
    text = title.lower()
    amounts = frozenset(re.findall(r"[£$€]\s?\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s?(?:%|zł)", text))
    skip = _STOP | set(re.findall(r"[a-z]+", retailer.lower()))
    words = frozenset(w.rstrip("s") for w in re.findall(r"[a-z]{3,}", text) if w not in skip)
    return frozenset(a.replace(" ", "") for a in amounts), words


TAGS = {
    "delivery": re.compile(r"\bdeliver(?:y|ies|ed)?\b|shipping|postage|click (?:&|and) collect|\bp&p\b"
                          r"|dostaw\w*|wysyłk\w*|bezorg\w*|verzend\w*|\bfrakt\w*|\bfri leverans\b|hemleverans\w*", re.I),
    "pounds": re.compile(r"[£$€]\s?\d+(?:[.,]\d+)?\s*(?:off|discount|saving|korting|voordeel)"
                        r"|(?:save|off)\s*(?:up to\s*)?[£$€]\s?\d+"
                        r"|-?\d+(?:[.,]\d+)?\s?zł|\d+(?:[.,]\d+)?\s?euro korting"
                        r"|\d[\d ]*(?::-|\s?kr(?:onor)?\b)\s*(?:extra\s*)?rabatt|rabatt (?:på|med) (?:upp till )?\d[\d ]*(?::-|\s?kr(?:onor)?\b)|spara (?:upp till )?\d[\d ]*(?::-|\s?kr(?:onor)?\b)", re.I),
    "percent": re.compile(r"\d+(?:\.\d+)?\s?%|half price|halva priset|1/3 off|third off", re.I),
    "gift": re.compile(
        r"free\s+(?:[\w-]+\s+){0,2}(?:gift|sample|set|mask|soap|accessor\w*|mini|bag|eyebright)"
        r"|gift with|freebie|\bpoints\b|cashback|gift card|bonus|complimentary"
        r"|gift set for [£$]|buy (?:\d+|one)\b.{0,50}? (?:for [£$]|get)|\b\d+ for (?:[£$]?\d+|the price)"
        r"|get one free|\bbogof\b|two for (?:one|tuesday)|gratis(?! (?:frakt|leverans|retur))|prezent\w*|cadeau\w*|\bgåva\b|på köpet|\b\d för \d\b|\d\s?\+\s?1", re.I),
}


def _tags(title: str, retailer: str = "") -> list[str]:
    # Leave the shop's own name out, so "Deliveroo" doesn't count as a delivery offer.
    if retailer:
        title = re.sub(re.escape(retailer), " ", title, flags=re.I)
    return [name for name, rx in TAGS.items() if rx.search(title)]


def _same_offer(a: tuple, b: tuple) -> bool:
    return bool(a[0]) and a[0] == b[0] and bool(a[1] & b[1])


async def _collect(retailer_id: str) -> dict:
    retailer = BY_ID[retailer_id]
    async with httpx.AsyncClient() as client:
        jobs = {key: SOURCES[key].scrape(client, slug, retailer.name)
                for key, slug in retailer.slugs.items() if slug and key in SOURCES}
        results = await asyncio.gather(*jobs.values(), return_exceptions=True)

    codes, deals, sources = [], [], []
    for key, result in zip(jobs, results):
        module = SOURCES[key]
        entry = {"name": module.NAME, "url": module.page_url(retailer.slugs[key])}
        if isinstance(result, Exception):
            entry.update(ok=False, error=f"{type(result).__name__}: {result}"[:200])
        else:
            entry.update(ok=True)
            # Codes count only when the source marks them verified; deals need no code.
            codes.extend(o for o in result if o.kind == "code" and o.verified)
            deals.extend(o for o in result if o.kind == "deal")
        sources.append(entry)

    seen_codes, seen_titles, prints = set(), set(), []

    def dedupe(items):
        unique = []
        for o in items:
            code_key = o.code.upper() if o.code else None
            title_key = _norm(o.title)
            fp = _fingerprint(o.title, retailer.name)
            if (code_key and code_key in seen_codes) or title_key in seen_titles:
                continue
            if any(_same_offer(fp, p) for p in prints):
                continue  # same offer from another site, already listed
            if code_key:
                seen_codes.add(code_key)
            seen_titles.add(title_key)
            prints.append(fp)
            unique.append({**o.to_dict(), "tags": _tags(o.title, retailer.name)})
        return unique

    # Codes shown here first; then deals, verified ones first. A deal that repeats a code is dropped.
    offers = dedupe(sorted(codes, key=lambda o: o.code is None))
    deal_list = dedupe(sorted(deals, key=lambda o: not o.verified))

    return {
        "retailer": {"id": retailer.id, "name": retailer.name, "website": retailer.website},
        "fetched_at": int(time.time()),
        "sources": sources,
        "offers": offers,
        "deals": deal_list,
    }


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/petrol")
async def petrol():
    return FileResponse(STATIC / "petrol.html")


@app.get("/gigs")
async def gig_page():
    return FileResponse(STATIC / "gigs.html")


@app.get("/games")
async def games_page():
    return FileResponse(STATIC / "games.html")


@app.get("/robots.txt")
async def robots():
    return PlainTextResponse("User-agent: *\nDisallow: /\n")


@app.get("/api/retailers")
async def list_retailers():
    return [{"id": r.id, "name": r.name, "website": r.website, "category": r.category, "section": r.section,
             "country": r.country}
            for r in RETAILERS]


@app.get("/api/offers/{retailer_id}")
async def offers(request: Request, retailer_id: str, refresh: bool = False):
    refresh = refresh and not request.state.public  # visitors from the internet get the kept copy
    if retailer_id not in BY_ID:
        raise HTTPException(404, "Unknown retailer")
    lock = _locks.setdefault(retailer_id, asyncio.Lock())
    async with lock:
        cached = _cache.get(retailer_id)
        if cached and not refresh and time.time() - cached[0] < CACHE_SECONDS:
            return cached[1]
        result = await _collect(retailer_id)
        if any(s["ok"] for s in result["sources"]):
            _cache[retailer_id] = (time.time(), result)
        return result
