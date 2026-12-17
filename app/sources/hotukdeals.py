"""HotUKDeals.com vouchers: offer cards are in the HTML; codes are revealed on their site."""

import re

import httpx
from bs4 import BeautifulSoup

from .base import Offer, fetch, clean

NAME = "HotUKDeals"
BASE = "https://www.hotukdeals.com/vouchers"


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
        # Each status line is its own short text node, so match whole strings.
        strings = [clean(s) for s in card.stripped_strings]
        ends = next((s for s in strings if re.fullmatch(r"Ends .{1,30}", s)), None)
        used = next((s for s in strings if re.fullmatch(r"Used .{1,30}", s)), None)
        verified = any(re.fullmatch(r"Verified .{1,30}", s) for s in strings)
        offers.append(Offer(
            source=NAME,
            title=title,
            kind="code" if "code" in cta else "deal",
            code=None,
            url=page_url(slug),
            expires=ends,
            verified=verified,
            note=used,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    return parse(await fetch(client, page_url(slug)), slug)
