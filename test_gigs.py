"""Gig finder, with made-up pages: python -m unittest"""

import asyncio
import json
import unittest
from datetime import datetime
from unittest import mock

import httpx

from app import gigs

NOW = datetime(2027, 1, 10, 12, 0)
EVENT = {"name": "Choir &amp; Friends", "url": "https://www.eventbrite.co.uk/e/choir?x=1", "start_date": "2027-01-12",
         "start_time": "19:30", "summary": "All ages", "primary_venue": {"name": "Church", "address": {
             "city": "Lincoln", "latitude": "53.23", "longitude": "-0.54"}}}


def list_page(*events):
    return f"window.__SERVER_DATA__ = {json.dumps({'search_data': {'events': {'results': events}}})};\n more"


def event_page(age="null", **offer):
    event = {"startDate": "2027-01-12T19:00", "name": "Band", "offers": [
        {"@type": "AggregateOffer", "priceCurrency": "GBP", "availability": "InStock"} | offer]}
    return f'<script type="application/ld+json">{json.dumps(event)}</script> {{"ageRestriction":{age}}}'


def gig(**more):
    return {"name": "Band", "url": "u", "start": "2027-01-12T19:00:00", "ages": None, "lat": 53.23, "lon": -0.54} | more


class GigsTest(unittest.TestCase):
    def test_list_page(self):
        rows = gigs.parse_list(list_page(EVENT, EVENT | {"is_online_event": True}, EVENT | {"url": "javascript:alert(1)"},
                                         EVENT | {"primary_venue": None}))
        self.assertEqual([(r["name"], r["start"], r["ages"], r["url"]) for r in rows],
                         [("Choir & Friends", "2027-01-12T19:30:00", "All ages", "https://www.eventbrite.co.uk/e/choir")])
        with self.assertRaises(ValueError):
            gigs.parse_list("<html>changed</html>")

    def test_event_page(self):
        self.assertEqual(gigs.parse_event(event_page('"18+"', lowPrice="8.14", highPrice="20")), {"low": 8.14, "high": 20, "ages": "18+"})
        self.assertIsNone(gigs.parse_event(event_page(lowPrice="8.14", highPrice="20", availability="SoldOut"))["low"])
        for told, shown in (('"all_ages"', "All ages"), ('"16+"', "16+"), ("null", None)):
            self.assertEqual(gigs.parse_event(event_page(told, lowPrice="5", highPrice="5"))["ages"], shown)

    def test_only_gigs_with_a_free_ticket(self):
        self.assertIsNone(gigs.checked(gig(), {"low": 5, "high": 5, "ages": None}))
        self.assertFalse(gigs.checked(gig(), {"low": 0, "high": 0, "ages": None})["some_free"])
        self.assertTrue(gigs.checked(gig(), {"low": 0, "high": 24, "ages": None})["some_free"])

    def test_age_limit(self):
        self.assertEqual(gigs.checked(gig(ages="18+"), {"low": 0, "high": 0, "ages": "All ages"})["ages"], "18+")
        self.assertEqual(gigs.checked(gig(), {"low": 0, "high": 0, "ages": "16+"})["ages"], "16+")
        self.assertIsNone(gigs.checked(gig(), None)["ages"])  # its page wasn't read

    def test_too_far_too_late_and_double_are_left_out(self):
        rows = [gig(), gig(), gig(name="Far", lat=51.5), gig(name="Past", start="2027-01-09T19:00:00"),
                gig(name="Later", start="2027-06-01T19:00:00")]
        found = gigs.near_and_soon(rows, 53.23, -0.54, gigs.Search(days=31), NOW)
        self.assertEqual([g["name"] for g in found], ["Band"])
        self.assertNotIn("lat", found[0])

    def test_ages(self):
        for text in ("18+ only", "Strictly over 18s", "18 and over"):
            self.assertEqual(gigs.ages(text), "18+", text)
        self.assertEqual(gigs.ages("Family friendly"), "All ages")
        self.assertIsNone(gigs.ages("Doors at 18:00, est. 2018"))

    def test_towns(self):
        self.assertEqual(gigs.towns_near(53.23, -0.54, 16), ["Lincoln"])
        self.assertEqual(gigs.towns_near(53.39, -0.33, 16, "Market Rasen")[0], "Market Rasen")
        self.assertEqual(gigs.towns_near(58.6, -3.1, 16), ["Inverness"])  # far from any city: still the nearest

    def test_no_answer_is_none_also_with_a_bot_check(self):
        async def ask(code):
            async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(code))) as client:
                return await gigs._get(client, gigs.list_url(f"Town {code}", 1), lambda text: ["wrong"])
        for code in (503, 202, 403):
            with mock.patch.object(gigs, "PAUSE", 0), mock.patch.object(gigs, "_turn", asyncio.Semaphore(1)):
                self.assertIsNone(asyncio.run(ask(code)))


if __name__ == "__main__":
    unittest.main()
