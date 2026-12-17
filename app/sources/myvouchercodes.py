"""MyVoucherCodes.co.uk: offer cards are in the HTML; codes are revealed on their site."""

import httpx
from bs4 import BeautifulSoup

from .base import Offer, fetch, clean

NAME = "MyVoucherCodes"
BASE = "https://www.myvouchercodes.co.uk"


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


def parse(html: str, slug: str) -> list[Offer]:
    soup = BeautifulSoup(html, "lxml")
    offers, seen = [], set()
    for card in soup.select("div.hawk-offer-card-offer-card"):
        title_el = card.select_one(".hawk-offer-card-offer-text")
        if not title_el:
            continue
        title = clean(title_el.get_text(" "))
        if not title or title in seen:
            continue
        seen.add(title)
        tags = [clean(t.get_text()).lower() for t in card.select(".hawk-tag-tag")]
        button = card.select_one(".hawk-cta-button-cta-button")
        cta = clean(button.get_text()).lower() if button else ""
        is_code = "code" in tags or "code" in cta
        remaining = card.select_one(".hawk-time-remaining-time-remaining")
        if remaining and "expired" in remaining.get_text().lower():
            continue
        usage = card.select_one(".hawk-usage-usage")
        offers.append(Offer(
            source=NAME,
            title=title,
            kind="code" if is_code else "deal",
            code=None,
            url=page_url(slug),
            expires=clean(remaining.get_text()) if remaining else None,
            verified=False,
            note=clean(usage.get_text()) if usage else None,
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    return parse(await fetch(client, page_url(slug)), slug)
