"""Shared pieces for the voucher-site scrapers."""

from dataclasses import dataclass, asdict

import httpx

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
}


@dataclass
class Offer:
    source: str          # e.g. "VoucherCodes"
    title: str
    kind: str            # "code" or "deal"
    code: str | None     # the code itself when the source publishes it
    url: str             # where to see / reveal the offer
    expires: str | None = None
    verified: bool = False
    note: str | None = None   # extra detail, e.g. "Used 12 mins ago"

    def to_dict(self) -> dict:
        return asdict(self)


async def fetch(client: httpx.AsyncClient, url: str) -> str:
    resp = await client.get(url, headers=HEADERS, follow_redirects=True, timeout=20)
    resp.raise_for_status()
    return resp.text


def clean(text: str | None) -> str:
    return " ".join((text or "").split())
