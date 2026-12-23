"""Kortingscode.nl (Netherlands): offers come as JSON inside the Next.js page data, codes included.
Cuponation (Sweden) runs on the same system and uses this parser too."""

import json
import re

import httpx

from .base import HEADERS, Offer, clean

NAME = "Kortingscode.nl"
BASE = "https://www.kortingscode.nl"
NL_HEADERS = {**HEADERS, "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.5"}
_PUSH = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')
_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_\-]{2,29}")


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


def _vouchers(html: str):
    text = "".join(json.loads(f'"{m}"') for m in _PUSH.findall(html))
    decoder, pos = json.JSONDecoder(), 0
    while (pos := text.find('{"banner":', pos)) != -1:
        try:
            obj, end = decoder.raw_decode(text, pos)
        except ValueError:
            pos += 1
            continue
        pos = end
        if isinstance(obj, dict) and "title" in obj and "type" in obj:
            yield obj


def _expires(v: dict) -> str | None:
    label = (v.get("expiration") or {}).get("label")
    if not isinstance(label, str) or not label:
        return None
    label = label.removeprefix("Utgår ").removeprefix("Giltig till: ")  # Swedish
    return {"idag": "today", "imorgon": "tomorrow", "Pågående": None}.get(label, label)


def parse(html: str, slug: str, name: str = NAME, base: str = BASE) -> list[Offer]:
    offers, seen = [], set()
    for v in _vouchers(html):
        if v.get("isExpired") is True or v.get("isSimilar") is True:
            continue
        shop = (v.get("retailer") or {}).get("rlpUrl")
        if shop and shop != slug:      # offers for other shops shown on the same page
            continue
        key = v.get("idPool") or v.get("title")
        title = clean(v.get("title"))
        if not title or key in seen:
            continue
        seen.add(key)
        code = v.get("code") if isinstance(v.get("code"), str) else None
        is_code = v.get("type") == "code"
        offers.append(Offer(
            source=name,
            title=title,
            kind="code" if is_code else "deal",
            # Some "codes" are instructions such as "Via de nieuwsbrief"; only show real codes.
            code=code if is_code and code and _CODE.fullmatch(code) else None,
            url=f"{base}/{slug}",
            expires=_expires(v),
            verified=v.get("isVerified") is True,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=NL_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return parse(resp.text, slug)
