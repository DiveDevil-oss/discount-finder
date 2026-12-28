"""Free games, items and public game codes.

Giveaways come from GamerPower's open API (free to use, with an active link back to GamerPower.com) and HoYoverse codes
from the open hoyo-codes API. Codes anyone can use are shown. A giveaway that hands each person their own key is only
linked. Nothing is ever redeemed here to test it.
"""

import asyncio
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import httpx
from fastapi import APIRouter

router = APIRouter()

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; free-game-finder/1.0)"}
KEEP = 3600  # seconds; both sources change a few times a day
RETRY = 300  # after a source failed
OLD_COPY = 86400  # how long an old list is still shown when a source is down
OLD_DAYS = 365  # no end date and listed longer ago than this: probably over

GAMERPOWER = "https://www.gamerpower.com/"
HOYO = "https://hoyo-codes.seria.moe/codes?game="
HOYO_GAMES = {
    "genshin": ("Genshin Impact", "https://genshin.hoyoverse.com/en/gift?code="),
    "hkrpg": ("Honkai: Star Rail", "https://hsr.hoyoverse.com/gift?code="),
    "nap": ("Zenless Zone Zero", "https://zenless.hoyoverse.com/redemption?code="),
}
KINDS = {"Game": "game", "DLC": "item", "Early Access": "beta"}
PLATFORMS = {"PC": "PC", "Steam": "Steam", "Epic Games Store": "Epic Games", "Itch.io": "itch.io", "GOG": "GOG", "Android": "Android",
             "iOS": "iPhone and iPad", "Nintendo Switch": "Switch", "VR": "VR"}
PUBLIC_CODE = re.compile(r"\bcode\b[^.\n:]{0,40}:[ \t]*([A-Za-z0-9][A-Za-z0-9-]{4,29})(?![\w:/-])", re.I)
# Only what a giveaway says itself. Neither source has a region field, so silence means "unknown", never "worldwide".
PLACE = r"(?:the )?(?:US|USA|U\.S\.|United States|UK|United Kingdom|EU|Europe|North America|South America|Latin America|Asia|Canada|Australia|Japan|China|Germany)\b"
LOCKED = re.compile(r"(?<![Nn]ot )(?<![Nn]o )\b(?i:region(?:al|ally)?[- ](?:lock(?:ed)?|restrict(?:ed|ions?)))\b"
                    r"|\b(?i:not (?:available|valid|redeemable) in (?:some|certain|all|your) (?:regions?|countries))\b"
                    r"|\b(?i:only (?:available|valid|redeemable|works?|open)|(?:available|valid|redeemable|works?|open) only) (?i:in|for|to) " + PLACE
                    + r"|\b(?i:not (?:available|valid|redeemable) in) " + PLACE)
OWN_KEY = re.compile(r"\bkeys?\b|unlock your|get your code", re.I)

_cache: dict[str, dict] = {}  # source: when it was asked, when it last answered, its rows
_locks: dict[str, asyncio.Lock] = {}


def _text(value) -> str:
    text = str(value or "").strip()
    return "" if text.upper() == "N/A" else text


def _platforms(text: str) -> list[str]:
    found = []
    for name in text.split(", "):
        name = "PlayStation" if name.startswith("Playstation") else "Xbox" if name.startswith("Xbox") else PLATFORMS.get(name)
        if name and name not in found:
            found.append(name)
    return found or ["PC"]


def _region(*texts) -> str:
    """locked = the giveaway says so itself, unknown = it says nothing."""
    return "locked" if any(LOCKED.search(text) for text in texts) else "unknown"


def parse_giveaways(rows: list[dict], now: datetime) -> list[dict]:
    """GamerPower's list, without the ones that are over. Its times have no time zone, so a day is added to be safe."""
    found = []
    for row in rows:
        url, ends, listed = _text(row.get("gamerpower_url")), _text(row.get("end_date")), _text(row.get("published_date"))
        name = re.sub(r"\s+(?:Key\s+)?Giveaway$", "", _text(row.get("title")), flags=re.I)
        if not name or not url.startswith(GAMERPOWER) or _text(row.get("status")) not in ("", "Active"):
            continue
        try:
            last = datetime.strptime(ends, "%Y-%m-%d %H:%M:%S") if ends else None
            since = datetime.strptime(listed, "%Y-%m-%d %H:%M:%S") if listed else None
        except ValueError:
            continue
        if last and last + timedelta(days=1) < now:
            continue
        how = _text(row.get("instructions"))
        code = PUBLIC_CODE.search(how)
        found.append({
            "name": name, "url": url, "about": _text(row.get("description")), "how": how,
            "kind": KINDS.get(row.get("type"), "item"), "platforms": _platforms(_text(row.get("platforms"))),
            "worth": _text(row.get("worth")) or None, "code": code[1] if code else None,
            "own_key": not code and bool(OWN_KEY.search(f"{row.get('title')} {how}")),
            "region": _region(name, _text(row.get("description")), how),
            "ends": ends[:10] or None, "listed": listed[:10] or None,
            "old": not last and (since is None or since < now - timedelta(days=OLD_DAYS)),
        })
    return found


def parse_codes(data: dict, game: str) -> list[dict]:
    name, page = HOYO_GAMES[game]
    found = {}
    for row in data["codes"]:
        code = _text(row.get("code"))
        if row.get("status") == "OK" and re.fullmatch(r"[A-Za-z0-9]{4,30}", code):
            gives = re.sub(r"\s*;\s*", ", ", _text(row.get("rewards"))).replace("*", " × ")
            found[code.upper()] = {"id": row.get("id") or 0, "game": name, "code": code, "gives": gives, "url": page + quote(code),
                                   "region": "asia"}  # hoyo-codes tests with an Asia account and can't tell regional codes apart
    newest = sorted(found.values(), key=lambda row: -row["id"])
    return [{key: value for key, value in row.items() if key != "id"} for row in newest]


async def _kept(name: str, url: str, parse) -> tuple[list[dict], bool]:
    """A source's rows, and whether they are up to date. One request an hour at most, however many people look."""
    async with _locks.setdefault(name, asyncio.Lock()):
        old, now = _cache.get(name), time.time()
        if not old or now - old["asked"] >= (KEEP if old["ok"] else RETRY):
            try:
                async with httpx.AsyncClient() as client:
                    answer = await client.get(url, headers=HEADERS, timeout=20, follow_redirects=True)
                answer.raise_for_status()
                rows = [] if answer.status_code == 201 else parse(answer.json())  # 201: GamerPower has none now
                old = {"asked": now, "answered": now, "ok": True, "rows": rows}
            except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
                old = {**(old or {"answered": 0, "rows": []}), "asked": now, "ok": False}
            _cache[name] = old
        return (old["rows"] if now - old["answered"] < OLD_COPY else []), old["ok"]


@router.get("/api/games")
async def games():
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    (offers, fresh), *lists = await asyncio.gather(
        _kept("gamerpower", GAMERPOWER + "api/giveaways", lambda rows: parse_giveaways(rows, now)),
        *(_kept(game, HOYO + game, lambda data, game=game: parse_codes(data, game)) for game in HOYO_GAMES))
    silent = [] if fresh else ["GamerPower"]
    if not all(ok for _, ok in lists):
        silent.append("hoyo-codes")
    return {"offers": offers, "codes": [code for rows, _ in lists for code in rows], "silent": silent}
