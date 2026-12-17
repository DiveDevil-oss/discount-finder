"""Pepper.pl coupons (Poland): same card layout as HotUKDeals, Polish wording."""

import re

import httpx
from bs4 import BeautifulSoup

from .base import HEADERS, Offer, clean

NAME = "Pepper.pl"
BASE = "https://www.pepper.pl/kupony"
PL_HEADERS = {**HEADERS, "Accept-Language": "pl-PL,pl;q=0.9,en;q=0.5"}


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
        button = card.find("button", class_="button")
        cta = clean(button.get_text()).lower() if button else ""
        if "dowiedz się" in cta:   # cashback-site adverts, not shop offers
            continue
        seen.add(title)
        strings = [clean(s) for s in card.stripped_strings]
        ends = next((s for s in strings if re.fullmatch(r"(?:Wygasa|Obowiązuje) .{1,30}", s)), None)
        used = next((s for s in strings if re.fullmatch(r"Użyto: .{1,30}", s)), None)
        verified = any(s.startswith("Kod sprawdzony") for s in strings)
        offers.append(Offer(
            source=NAME,
            title=title,
            kind="code" if "kod" in cta else "deal",
            code=None,
            url=page_url(slug),
            expires=ends,
            verified=verified,
            note=used,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=PL_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return parse(resp.text, slug)
