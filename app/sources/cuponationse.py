"""Cuponation (Sweden): the same system as Kortingscode.nl. They test their codes and mark them "Verifierad"."""

import httpx

from . import kortingscodenl
from .base import HEADERS, Offer

NAME = "Cuponation"
BASE = "https://www.cuponation.se"
SE_HEADERS = {**HEADERS, "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.5"}


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=SE_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return kortingscodenl.parse(resp.text, slug, NAME, BASE)
