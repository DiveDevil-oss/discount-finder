"""Coupons.com (US): same card layout as HotUKDeals; editors test codes and mark them verified."""

import re

import httpx
from bs4 import BeautifulSoup

from .base import HEADERS, Offer, clean

NAME = "Coupons.com"
BASE = "https://www.coupons.com/coupon-codes"
US_HEADERS = {**HEADERS, "Accept-Language": "en-US,en;q=0.9"}


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


def parse(html: str, slug: str) -> list[Offer]:
    soup = BeautifulSoup(html, "lxml")
    offers, seen = [], set()
    for card in soup.select("div.valueoffercard"):
        title_el = card.find("h3")
        if not title_el:
            continue
        title = clean(title_el.get_text(" "))
        if not title or title in seen:
            continue
        seen.add(title)
        button = card.find("button", class_="button")
        cta = clean(button.get_text()).lower() if button else ""
        strings = [clean(s) for s in card.stripped_strings]
        ends = next((s for s in strings if re.fullmatch(r"(?:Ends .{1,30}|All year round)", s)), None)
        worked = next((s for s in strings if re.fullmatch(r"(?:Verified|Worked) .{1,30} ago", s)), None)
        verified = any(re.fullmatch(r"Verified .{1,30} ago", s) or s == "Tested and verified by our editors"
                       for s in strings)
        offers.append(Offer(
            source=NAME,
            title=title,
            kind="code" if "code" in cta else "deal",
            code=None,
            url=page_url(slug),
            expires=ends,
            verified=verified,
            note=worked,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=US_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return parse(resp.text, slug)
