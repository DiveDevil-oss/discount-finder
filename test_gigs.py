"""Gig finder, with made-up pages: python -m unittest"""

import asyncio
import json
import unittest
from datetime import date, datetime
from unittest import mock

import httpx

from app import gig_sites, gigs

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
    return {"name": "Band", "url": "u", "start": "2027-01-12T19:00:00", "free": False, "ages": None, "venue": "Church", "town": "Lincoln", "lat": 53.23, "lon": -0.54} | more


class GigsTest(unittest.TestCase):
    def test_list_page(self):
        rows = gigs.parse_list(list_page(EVENT, EVENT | {"is_online_event": True}, EVENT | {"url": "javascript:alert(1)"},
                                         EVENT | {"primary_venue": None}), True)
        self.assertEqual([(r["name"], r["start"], r["free"], r["ages"], r["url"]) for r in rows],
                         [("Choir & Friends", "2027-01-12T19:30:00", True, "All ages", "https://www.eventbrite.co.uk/e/choir")])
        with self.assertRaises(ValueError):
            gigs.parse_list("<html>changed</html>", True)

    def test_event_page(self):
        self.assertEqual(gigs.parse_event(event_page('"18+"', lowPrice="8.14", highPrice="20")), {"low": 8.14, "high": 20, "ages": "18+"})
        self.assertIsNone(gigs.parse_event(event_page(lowPrice="8.14", highPrice="20", availability="SoldOut"))["low"])
        for told, shown in (('"all_ages"', "All ages"), ('"16+"', "16+"), ("null", None)):
            self.assertEqual(gigs.parse_event(event_page(told, lowPrice="5", highPrice="5"))["ages"], shown)

    def test_a_free_carer_ticket_is_not_a_free_gig(self):
        facts = {"low": 0, "high": 24, "ages": None}
        self.assertIsNone(gigs.priced(gig(), facts, 10))
        self.assertEqual(gigs.priced(gig(), facts, 30)["price"], 24)
        free = gigs.priced(gig(free=True), facts, 0)
        self.assertEqual((free["price"], free["some_free"]), (0, True))

    def test_unknown_price_is_left_out_unless_free(self):
        self.assertIsNone(gigs.priced(gig(), None, 100))
        self.assertEqual(gigs.priced(gig(free=True), None, 0)["price"], 0)

    def test_too_far_too_late_and_double_are_left_out(self):
        rows = [gig(), gig(free=True), gig(name="Far", lat=51.5), gig(name="Past", start="2027-01-09T19:00:00"),
                gig(name="Later", start="2027-06-01T19:00:00")]
        found = gigs.near_and_soon(rows, 53.23, -0.54, gigs.Search(days=31), NOW)
        self.assertEqual([(g["name"], g["free"]) for g in found], [("Band", True)])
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
                return await gigs._get(client, gigs.list_url(f"Town {code}", True, 1), lambda text: ["wrong"])
        for code in (503, 202, 403):
            with mock.patch.object(gigs, "PAUSE", 0), mock.patch.object(gigs, "_turns", {"www.eventbrite.co.uk": asyncio.Semaphore(1)}):
                self.assertIsNone(asyncio.run(ask(code)))

    def test_going_out_out(self):
        path = "/events/band-at-the-pub/01M8RT0701N49PW1N0QWZZVFW4"
        self.assertEqual(gig_sites.parse_out_list(f'<a href="{path}">a</a><a href="{path}">b</a><a href="/events">c</a></html>'), [gig_sites.OUT + path])
        event = {"@type": "Event", "name": "Band &amp; Co", "startDate": "2027-01-12T20:00:00+00:00", "isAccessibleForFree": True, "offers": {"price": "0"},
                 "location": {"name": "The Pub", "address": {"addressLocality": "Lincoln "}, "geo": {"latitude": 53.2, "longitude": -0.5}}}
        def read(**more):
            return gig_sites.parse_out_event(f'<script type="application/ld+json">{json.dumps(event | more)}</script>')
        row = read()
        self.assertEqual((row["name"], row["start"], row["town"], row["price"]), ("Band & Co", "2027-01-12T20:00:00", "Lincoln", 0))
        self.assertEqual(read(isAccessibleForFree=False, offers={"price": "5.50"})["price"], 5.5)
        self.assertIsNone(read(isAccessibleForFree=False, offers=None)["price"])

    def test_the_flash(self):
        lines = ("SATURDAY 2ND JANUARY 2027", "&#8216;Duo &#8211; New Year Show&#8217; (swing duo) -The Woodpecker Pub in London Road, Waterlooville, starting at 8.30pm.",
                 "The Band (band) &#8211; The Hat in High Road, Gosport, starting at 8pm with free entry.",
                 "Choir &#8211; Village Hall in Milton Road, Southsea, starting at 12.15pm until 3.00pm. Entry will be £6.00, mail a@b.c.", "Call us")
        rows = gig_sites.parse_flash("".join(f"<p><strong>{line}</strong></p>" for line in lines))
        self.assertEqual([(r["name"], r["venue"], r["town"], r["start"], r["price"]) for r in rows], [
            ("Duo", "The Woodpecker Pub", "Waterlooville", "2027-01-02T20:30:00", None),
            ("The Band", "The Hat", "Gosport", "2027-01-02T20:00:00", 0),
            ("Choir", "Village Hall", "Southsea", "2027-01-02T12:15:00", 6)])
        with self.assertRaises(ValueError):
            gig_sites.parse_flash("<p>New layout</p>")

    def test_next_open_mic_night(self):
        today = date(2026, 12, 17)  # a Thursday
        for frequency, weekday, day in (("weekly", 4, date(2026, 12, 17)), ("weekly", 0, date(2026, 12, 20)), ("first_dow", 4, date(2027, 1, 7)),
                                        ("third_dow", 4, date(2026, 12, 17)), ("last_dow", 3, date(2026, 12, 30)), ("last_dow", 4, date(2026, 12, 31))):
            self.assertEqual(gig_sites.next_night(frequency, weekday, today), day, (frequency, weekday))

    def test_the_same_gig_on_two_sites_is_shown_once(self):
        def row(name, venue, start, source, price=None, ages=None):
            return {"name": name, "venue": venue, "start": f"2026-12-19T{start}:00", "source": source, "price": price, "ages": ages, "km": 3}
        out = [row("SKYKICK SURFERS LIVE!", "The Cob and Pen", "20:00", "Out", 0), row("China Lake Live", "33 Green Bottles", "22:30", "Out")]
        flash = [row("Sykick Surfers", "The Cob & Pen", "20:00", "Flash"), row("China Lake", "33 Green Bottles Bar", "20:30", "Flash", 4, "18+"),
                 row("Other Band", "The Vaults", "20:00", "Flash")]
        found = gig_sites.merge(out + flash)
        self.assertEqual([(g["name"], g["price"]) for g in found], [("SKYKICK SURFERS LIVE!", 0), ("China Lake Live", 4), ("Other Band", None)])
        self.assertEqual(found[1]["ages"], "18+")
        self.assertEqual(len(gig_sites.merge([row("A band", "Hall", "19:00", "Flash"), row("B band", "Hall", "19:00", "Flash")])), 2)


if __name__ == "__main__":
    unittest.main()
