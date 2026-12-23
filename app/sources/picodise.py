"""Picodi (Sweden): the same pages as Picodi Canada."""

import httpx

from . import picodica
from .base import HEADERS, Offer

NAME = "Picodi"
BASE = "https://www.picodi.com/se"
SE_HEADERS = {**HEADERS, "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.5"}


def page_url(slug: str) -> str:
    return f"{BASE}/{slug}"


async def scrape(client: httpx.AsyncClient, slug: str, retailer_name: str) -> list[Offer]:
    resp = await client.get(page_url(slug), headers=SE_HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return picodica.parse(resp.text, slug, BASE)
