"""Cheapest fuel near a place.

Prices: UK = the government's Fuel Finder CSV (all stations, twice a day). Netherlands = ANWB. Canada = the Régie
essence Québec file, Quebec only. Poland, the US and the rest of Canada have no free list of station prices.

Places come in as POST bodies, so they never end up in an address or a log, and nothing is stored.
"""

import asyncio
import csv
import io
import math
import re
import statistics
import time
from datetime import datetime, timezone

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

UK_CSV = "https://www.fuel-finder.service.gov.uk/internal/v1.0.2/csv/get-latest-fuel-prices-csv"
ANWB = "https://api.anwb.nl/routing/points-of-interest/v3/all"
QUEBEC = "https://regieessencequebec.ca/stations.geojson.gz"
POSTCODES = "https://api.postcodes.io"
NOMINATIM = "https://nominatim.openstreetmap.org/search"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; fuel-price-finder/1.0)"}
KEEP = {"uk": 3 * 3600, "ca": 900, "nl": 900}  # seconds before asking again
MONEY = {"uk": "£", "nl": "€", "ca": "$"}
MISSING = {
    "pl": "Poland has no free list of prices per petrol station yet.",
    "us": "The US has no free list of prices per petrol station yet.",
}
ROAD = 1.3  # roads are about this much longer than a straight line
EARTH_KM = 6371.0

router = APIRouter()
_cache: dict[str, tuple[float, list[dict]]] = {}
_locks: dict[str, asyncio.Lock] = {}


class Search(BaseModel):
    country: str = "uk"
    place: str = Field("", max_length=80)
    lat: float | None = Field(None, ge=-90, le=90)
    lon: float | None = Field(None, ge=-180, le=180)
    fuel: str = "petrol"
    radius_km: float = Field(10, ge=1, le=50)
    litres: float = Field(40, ge=1, le=200)
    per_100km: float = Field(7, ge=1, le=40)


def km_between(lat1, lon1, lat2, lon2) -> float:
    a, b = math.radians(lat1), math.radians(lat2)
    h = (math.sin((b - a) / 2) ** 2
         + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_KM * math.asin(math.sqrt(h))


def _number(text) -> float | None:
    try:
        value = float(str(text).strip())
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _stamp(text: str) -> float | None:
    """'Wed Sep 30 2026 13:13:59 GMT+0000 (...)' or an ISO time, as seconds."""
    text = (text or "").strip()
    try:
        return datetime.strptime(text[:24], "%a %b %d %Y %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        pass
    try:
        when = datetime.fromisoformat(text.replace("Z", "+00:00"))
        return (when if when.tzinfo else when.replace(tzinfo=timezone.utc)).timestamp()
    except ValueError:
        return None


def parse_uk(text: str) -> list[dict]:
    stations = []
    columns = {"petrol": "E10", "premium": "E5", "diesel": "B7S", "premium_diesel": "B7P"}
    for row in csv.DictReader(io.StringIO(text.lstrip("﻿"))):
        def get(name):
            return (row.get(f"forecourts.{name}") or "").strip()
        lat, lon = _number(get("location.latitude")), _number(get("location.longitude"))
        if lat is None or lon is None or "true" in (get("temporary_closure").lower(), get("permanent_closure").lower()):
            continue
        prices, seen = {}, {}
        for fuel, column in columns.items():
            pence = _number(get(f"fuel_price.{column}"))
            if pence:
                prices[fuel] = pence / 100
                seen[fuel] = _stamp(get(f"price_submission_timestamp.{column}"))
        if prices:
            stations.append({
                "name": get("trading_name") or get("brand_name"), "brand": get("brand_name"),
                "address": ", ".join(p for p in (get("location.address_line_1"), get("location.city"),
                                                 get("location.postcode")) if p),
                "lat": lat, "lon": lon, "prices": prices, "seen": seen})
    return stations


def parse_nl(data: dict) -> list[dict]:
    kinds = {"EURO95": "petrol", "EURO98": "premium", "DIESEL": "diesel", "DIESEL_SPECIAL": "premium_diesel"}
    stations = []
    for item in data.get("value") or []:
        spot, where = item.get("coordinates") or {}, item.get("address") or {}
        prices = {kinds[p["fuelType"]]: p["value"] for p in item.get("prices") or []
                  if p.get("fuelType") in kinds and p.get("value")}
        if prices and spot.get("latitude") is not None and spot.get("longitude") is not None:
            stations.append({
                "name": item.get("title") or "", "brand": "",
                "address": ", ".join(p for p in (where.get("streetAddress"), where.get("city")) if p),
                "lat": spot["latitude"], "lon": spot["longitude"], "prices": prices, "seen": {}})
    return stations


def parse_quebec(data: dict) -> list[dict]:
    kinds = {"Régulier": "petrol", "Super": "premium", "Diesel": "diesel"}
    made = _stamp((data.get("metadata") or {}).get("generated_at", "")[:19])
    stations = []
    for item in data.get("features") or []:
        facts, (lon, lat) = item["properties"], item["geometry"]["coordinates"][:2]
        prices = {}
        for p in facts.get("Prices") or []:
            cents = _number(str(p.get("Price")).rstrip("¢ "))
            if p.get("IsAvailable") and cents and p.get("GasType") in kinds:
                prices[kinds[p["GasType"]]] = cents / 100
        if prices:
            stations.append({"name": facts.get("Name") or "", "brand": facts.get("brand") or "",
                             "address": facts.get("Address") or "", "lat": lat, "lon": lon,
                             "prices": prices, "seen": {fuel: made for fuel in prices}})
    return stations


async def _kept(key: str, country: str, fetch) -> tuple[list[dict], float]:
    """Stations from memory, or fetched. An old list is better than none when the source is down."""
    async with _locks.setdefault(key, asyncio.Lock()):
        old = _cache.get(key)
        if old and time.time() - old[0] < KEEP[country]:
            return old[1], old[0]
        try:
            stations = await fetch()
            if not stations:
                raise ValueError("empty list")
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            if old:
                return old[1], old[0]
            raise HTTPException(502, "The price list isn't answering. Try again in a few minutes.") from error
        for other in [k for k in _cache if k.startswith("nl:")][:-50]:  # keeps the Dutch squares from piling up
            _cache.pop(other, None)
        _cache[key] = (time.time(), stations)
        return _cache[key][1], _cache[key][0]


async def _stations(client, country, lat, lon, radius) -> tuple[list[dict], float]:
    async def get(url, **more):
        answer = await client.get(url, headers=HEADERS, timeout=60, follow_redirects=True, **more)
        answer.raise_for_status()
        return answer

    if country == "uk":
        async def fetch():
            return await asyncio.to_thread(parse_uk, (await get(UK_CSV)).content.decode("utf-8", "replace"))
        return await _kept("uk", "uk", fetch)
    if country == "ca":
        async def fetch():
            return parse_quebec((await get(QUEBEC)).json())
        return await _kept("ca", "ca", fetch)

    # ANWB answers 400 stations at most, so ask for tiles of about 20 km. Rounded: ANWB never gets the exact spot.
    step = 0.2
    high, wide = radius / 111, radius / (111 * max(0.2, math.cos(math.radians(lat))))
    tiles = [(a, b) for a in range(math.floor((lat - high) / step), math.floor((lat + high) / step) + 1)
             for b in range(math.floor((lon - wide) / step), math.floor((lon + wide) / step) + 1)]
    found, oldest = {}, time.time()
    for a, b in tiles:
        box = ",".join(f"{v:.2f}" for v in (a * step, b * step, (a + 1) * step, (b + 1) * step))

        async def fetch():
            return parse_nl((await get(ANWB, params={"type-filter": "FUEL_STATION",
                                                     "bounding-box-filter": box})).json())
        try:
            stations, when = await _kept(f"nl:{box}", "nl", fetch)
        except HTTPException:
            continue  # sea or an empty corner
        oldest = min(oldest, when)
        found.update({(s["lat"], s["lon"], s["name"]): s for s in stations})
    if not found:
        raise HTTPException(502, "No Dutch prices came back. Try again in a few minutes.")
    return list(found.values()), oldest


async def find_place(client, country: str, text: str) -> tuple[float, float, str]:
    text = " ".join(text.split())
    if len(text) < 2:
        raise HTTPException(400, "Type a postcode or town, or use your location.")
    try:
        if country == "uk":
            solid = text.replace(" ", "").upper()
            for kind, pattern in (("postcodes", r"[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}"), ("outcodes", r"[A-Z]{1,2}\d[A-Z\d]?")):
                if re.fullmatch(pattern, solid):
                    answer = await client.get(f"{POSTCODES}/{kind}/{solid}", timeout=15)
                    spot = answer.json().get("result") or {}
                    if spot.get("latitude") is not None:
                        return spot["latitude"], spot["longitude"], spot.get("postcode") or solid
                    raise HTTPException(404, "That postcode wasn't found.")
            answer = await client.get(f"{POSTCODES}/places", params={"q": text, "limit": 10}, timeout=15)
            spots = answer.json().get("result") or []
            sizes = ["City", "Town", "Suburban Area", "Village"]
            spots.sort(key=lambda s: (s["name_1"].lower() != text.lower(),
                                      sizes.index(s["local_type"]) if s["local_type"] in sizes else 9))
            if spots:
                area = spots[0].get("county_unitary") or spots[0].get("district_borough")
                return spots[0]["latitude"], spots[0]["longitude"], ", ".join(p for p in (spots[0]["name_1"], area) if p)
        else:
            answer = await client.get(NOMINATIM, headers=HEADERS, timeout=15, params={
                "q": text, "format": "json", "limit": 1, "countrycodes": country})
            answer.raise_for_status()
            if answer.json():
                spot = answer.json()[0]
                return float(spot["lat"]), float(spot["lon"]), ", ".join(spot["display_name"].split(", ")[:2])
    except (httpx.HTTPError, ValueError) as error:
        raise HTTPException(502, "The place search isn't answering. Try again.") from error
    raise HTTPException(404, "That place wasn't found. Try a postcode.")


def rank(stations: list[dict], lat, lon, ask: Search) -> list[dict]:
    """Stations in reach, cheapest first once the drive there and back is counted."""
    known = [s["prices"][ask.fuel] for s in stations if ask.fuel in s["prices"]]
    if not known:
        return []
    usual = statistics.median(known)
    rows = []
    for s in stations:
        price = s["prices"].get(ask.fuel)
        if not price or not 0.75 * usual < price < 2 * usual:  # typing mistakes at the station
            continue
        away = km_between(lat, lon, s["lat"], s["lon"])
        if away > ask.radius_km:
            continue
        drive = 2 * away * ROAD * ask.per_100km / 100 * price
        rows.append({"name": s["name"], "brand": s["brand"], "address": s["address"], "lat": s["lat"], "lon": s["lon"],
                     "price": round(price, 4), "km": round(away, 2), "fill": round(price * ask.litres, 2),
                     "drive": round(drive, 2), "total": round(price * ask.litres + drive, 2),
                     "seen": s["seen"].get(ask.fuel)})
    rows.sort(key=lambda r: (r["total"], r["km"]))
    return rows


@router.post("/api/fuel")
async def fuel(ask: Search):
    if ask.country in MISSING:
        raise HTTPException(404, MISSING[ask.country])
    if ask.country not in MONEY or ask.fuel not in ("petrol", "premium", "diesel", "premium_diesel"):
        raise HTTPException(400, "Unknown country or fuel.")
    async with httpx.AsyncClient() as client:
        if ask.lat is not None and ask.lon is not None:
            lat, lon, name = ask.lat, ask.lon, "your location"
        else:
            lat, lon, name = await find_place(client, ask.country, ask.place)
        stations, fetched = await _stations(client, ask.country, lat, lon, ask.radius_km)
    rows = rank(stations, lat, lon, ask)
    return {"place": name, "money": MONEY[ask.country], "fetched": fetched, "found": len(rows), "stations": rows[:60],
            "usual": round(statistics.median(r["price"] for r in rows), 4) if rows else None}
