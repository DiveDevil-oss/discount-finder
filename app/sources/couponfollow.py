"""CouponFollow (US and Canada): offer cards are in the HTML; codes are revealed on their site."""

import re
import time

import httpx
from bs4 import BeautifulSoup

from .base import HEADERS, Offer, clean

NAME = "CouponFollow"
BASE = "https://couponfollow.com/site"
NA_HEADERS = {**HEADERS, "Accept-Language": "en-US,en-CA;q=0.9,en;q=0.8"}


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


def _stale(title: str) -> bool:
    """Old offers stay listed for years, e.g. 'Christmas Essentials ... 2021'."""
    years = [int(y) for y in re.findall(r"\b(20\d\d)\b", title)]
    return any(y < time.gmtime().tm_year for y in years)


def parse(html: str, slug: str) -> list[Offer]:
    soup = BeautifulSoup(html, "lxml")
    offers, seen = [], set()
    for card in soup.select("article[data-offer-id]"):
        kind = card.get("data-offer-type")
        if kind not in ("coupon", "promotion"):   # skip cashback adverts
            continue
        title_el = card.find("h3")
        if not title_el:
            continue
        title = clean(title_el.get_text(" "))
        if not title or title in seen or _stale(title):
            continue
        seen.add(title)
        insights = card.select_one(".text-offer-card-insights-default")
        verified = bool(insights and "verified" in insights.get_text(" ").lower())
        offers.append(Offer(
            source=NAME,
            title=title,
            kind="code" if card.get("data-has-code") == "true" else "deal",
            code=None,
            url=page_url(slug),
            verified=verified,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=NA_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return parse(resp.text, slug)
