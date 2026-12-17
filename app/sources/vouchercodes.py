"""VoucherCodes.co.uk: offers (including the codes) sit in the page's Nuxt data payload."""

import json
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from .base import Offer, fetch, clean

NAME = "VoucherCodes"
BASE = "https://www.vouchercodes.co.uk"
_WRAPPERS = {"Reactive", "ShallowReactive", "Ref", "ShallowRef", "EmptyRef"}


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


def _resolver(data: list):
    """Nuxt stores state 'devalue'-style: one flat array where values point at other indexes."""

    def resolve(value, depth=0):
        if depth > 8:
            return None
        if isinstance(value, dict):
            return {k: resolve(data[v] if isinstance(v, int) else v, depth + 1) for k, v in value.items()}
        if isinstance(value, list):
            if value and isinstance(value[0], str) and value[0] in _WRAPPERS:
                return resolve(data[value[1]], depth) if len(value) > 1 else None
            return [resolve(data[v] if isinstance(v, int) else v, depth + 1) for v in value]
        return value

    return resolve


def parse(html: str, slug: str, retailer_name: str) -> list[Offer]:
    soup = BeautifulSoup(html, "lxml")
    tag = soup.find("script", id="__NUXT_DATA__")
    if not tag or not tag.string:
        return []
    data = json.loads(tag.string)
    resolve = _resolver(data)

    offers, seen = [], set()
    for raw in data:
        if not (isinstance(raw, dict) and "title" in raw and "flags" in raw and "type" in raw):
            continue
        o = resolve(raw)
        merchant = o.get("merchant") or {}
        if (merchant.get("displayURL") or "").lower() != slug.lower() and \
                (merchant.get("name") or "").lower() != retailer_name.lower():
            continue  # "similar offers" from other shops
        flags = o.get("flags") or {}
        if flags.get("hasExpired") or not flags.get("active", True):
            continue
        oid = o.get("id")
        if oid in seen:
            continue
        seen.add(oid)

        kind = ((o.get("type") or {}).get("name") or "deal").lower()
        code = o.get("voucherCode") or None
        expires = None
        ts = (o.get("timestamps") or {}).get("expires") or 0
        if ts:
            expires = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%d %b %Y")

        notes = []
        if flags.get("student"):
            notes.append("Students only")
        if flags.get("requiresAccount") or flags.get("vipOnly"):
            notes.append("Needs a VoucherCodes account")
        if flags.get("requiresAppInstallation"):
            notes.append("App only")
        if o.get("isInStore"):
            notes.append("In store")
        if o.get("lastUsed"):
            notes.append(f"Used {o['lastUsed']}")

        offers.append(Offer(
            source=NAME,
            title=clean(o.get("title")),
            kind="code" if kind == "code" else "deal",
            code=code,
            url=page_url(slug),
            expires=expires,
            verified=bool(flags.get("isVerified")),
            note=" · ".join(notes) or None,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    return parse(await fetch(client, page_url(slug)), slug, retailer_name)
