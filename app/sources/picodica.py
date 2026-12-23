"""Picodi (Canada; picodise.py is Sweden): editors mark the offers they tested as verified. Codes are only shown on the site itself."""

import httpx
from bs4 import BeautifulSoup

from .base import HEADERS, Offer, clean

NAME = "Picodi"
BASE = "https://www.picodi.com/ca"
CA_HEADERS = {**HEADERS, "Accept-Language": "en-CA,en;q=0.9"}


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


def parse(html: str, slug: str, base: str = BASE) -> list[Offer]:
    soup = BeautifulSoup(html, "lxml")
    offers, seen = [], set()
    for card in soup.select("li.of"):
        classes = card.get("class", [])
        # Expired offers stay on the page; cashback needs a Picodi account
        if "of--archived" in classes or not {"type-code", "type-promo"} & set(classes):
            continue
        title_el = card.select_one(".of__title")
        title = clean(title_el.get_text(" ")) if title_el else ""
        if not title or title in seen:
            continue
        seen.add(title)
        offer_id = card.get("data-offer-id", "")
        ends_el = card.select_one(".of__offer-end-date")
        ends = clean(ends_el.get_text(" ")).removeprefix("Expires:").removeprefix("Utgår:").strip() if ends_el else ""
        offers.append(Offer(
            source=NAME,
            title=title,
            kind="code" if "type-code" in classes else "deal",
            code=None,
            url=f"{base}/{slug}" + (f"#cid={offer_id}" if offer_id.isdigit() else ""),
            expires=ends if ends and ends != "Ongoing" else None,
            verified=any(clean(el.get_text()) in ("Verified", "Verifierad") for el in card.select(".lbl__item, .oico__label")),
        ))
    return offers


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=CA_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return parse(resp.text, slug)
