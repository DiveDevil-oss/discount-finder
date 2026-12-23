"""Tests for the traffic limits: python -m unittest"""

import unittest
from unittest import mock

import httpx

from app import limits, main

FUNNEL = {"Tailscale-Funnel-Request": "?1"}


class LimitsTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = 0
        self.counter = limits.Counter({"all": (9, 20), "codes": (3, 5), "search": (2, 3)}, lambda: self.now)
        self.refreshed = []

        async def collect(shop):
            self.refreshed.append(shop)
            return {"sources": [{"ok": True}]}

        for patch in (mock.patch.object(limits, "counter", self.counter), mock.patch.object(main, "_collect", collect),
                      mock.patch.object(main, "_cache", {}), mock.patch.object(main.auth, "ENABLED", False)):
            patch.start()
            self.addCleanup(patch.stop)
        self.shop = f"/api/offers/{main.RETAILERS[0].id}"

    async def ask(self, path, ip=None, method="GET", client="192.168.0.234", **more):
        headers = (FUNNEL | {"X-Forwarded-For": ip} if ip else {}) | more.pop("headers", {})
        async with httpx.AsyncClient(transport=httpx.ASGITransport(main.app, client=(client, 1)), base_url="http://t") as c:
            return await c.request(method, path, headers=headers, **more)

    async def codes(self, ip, times):
        return [(await self.ask(self.shop, ip)).status_code for _ in range(times)]

    async def test_one_visitor_then_everyone_then_a_new_hour(self):
        self.assertEqual(await self.codes("8.8.8.8", 4), [200, 200, 200, 429])
        self.assertEqual(await self.codes("8.8.4.4", 3), [200, 200, 429])
        answer = await self.ask(self.shop, "1.1.1.1")
        self.assertIn("60 minutes", answer.json()["detail"])
        self.assertEqual(answer.headers["retry-after"], "3600")
        self.now = 3600
        self.assertEqual(await self.codes("8.8.8.8", 1), [200])

    async def test_searches_have_their_own_low_limit(self):
        wrong = {"json": {"country": "xx", "fuel": "petrol"}}
        got = [(await self.ask("/api/fuel", "8.8.8.8", "POST", **wrong)).status_code for _ in range(3)]
        self.assertEqual(got[2], 429)
        self.assertNotIn(429, got[:2])

    async def test_pages_count_too(self):
        got = [(await self.ask("/petrol", "8.8.8.8")).status_code for _ in range(10)]
        self.assertEqual(got, [200] * 9 + [429])

    async def test_home_and_tailscale_have_no_limit(self):
        for more in ({"client": "192.168.0.5"}, {"headers": {"X-Forwarded-For": "100.86.1.2"}}):
            for _ in range(12):
                self.assertEqual((await self.ask(self.shop, **more)).status_code, 200)

    async def test_a_made_up_address_does_not_help(self):
        got = [(await self.ask(self.shop, f"192.168.0.{n}, 8.8.8.8")).status_code for n in range(4)]
        self.assertEqual(got[3], 429)
        # marked as internet traffic, but no address or a home address: still limited
        got = [(await self.ask("/petrol", headers=FUNNEL)).status_code for _ in range(10)]
        self.assertEqual(got[9], 429)

    async def test_cloudflare_visitors_are_limited_by_their_own_address(self):
        def came_from(ip, **more):
            return {"CF-Connecting-IP": ip, "CF-Ray": "1", "X-Forwarded-For": ip} | more

        for client in ("127.0.0.1", "192.168.0.234"):  # the tunnel program runs at home
            self.counter.seen.clear()
            got = [(await self.ask(self.shop, client=client, headers=came_from("8.8.8.8"))).status_code for _ in range(4)]
            self.assertEqual(got, [200, 200, 200, 429])
            self.assertEqual((await self.ask(self.shop, client=client, headers=came_from("8.8.4.4"))).status_code, 200)
        # no address, or one from home: still limited
        for headers in ({"CF-Ray": "1"}, came_from("192.168.0.5")):
            self.counter.seen.clear()
            got = [(await self.ask("/petrol", client="127.0.0.1", headers=headers)).status_code for _ in range(10)]
            self.assertEqual(got[9], 429)

    async def test_a_funnel_visitor_cannot_pose_as_cloudflare(self):
        got = [(await self.ask(self.shop, "8.8.8.8", headers={"CF-Connecting-IP": f"9.9.9.{n}"})).status_code
               for n in range(4)]
        self.assertEqual(got[3], 429)

    async def test_people_from_the_website_are_limited_by_their_own_id(self):
        one, two = ({"X-Inferni-User": str(10 ** 17 + n)} for n in (1, 2))
        got = [(await self.ask(self.shop + "?refresh=true", client="127.0.0.1", headers=one)).status_code for _ in range(4)]
        self.assertEqual(got, [200, 200, 200, 429])
        self.assertEqual(len(self.refreshed), 1)  # an internet visitor, so no refresh
        self.assertEqual((await self.ask(self.shop, client="127.0.0.1", headers=two)).status_code, 200)
        self.assertEqual((await self.ask(self.shop, client="127.0.0.1")).status_code, 200)  # the site's own copy

    async def test_a_made_up_id_does_not_help(self):
        for n in range(10):  # not IDs: all one visitor
            last = await self.ask("/petrol", client="127.0.0.1", headers={"X-Inferni-User": f"x{n}"})
        self.assertEqual(last.status_code, 429)
        self.counter.seen.clear()
        for came in (FUNNEL | {"X-Forwarded-For": "8.8.8.8"}, {"CF-Ray": "1", "CF-Connecting-IP": "8.8.8.8"}):
            self.counter.seen.clear()
            got = [(await self.ask(self.shop, client="127.0.0.1", headers=came | {"X-Inferni-User": str(10 ** 17 + n)})).status_code
                   for n in range(4)]
            self.assertEqual(got[3], 429)

    async def test_pages_have_only_relative_links(self):
        """They also run under a folder of another website, e.g. /finder/."""
        for path in ("/", "/petrol", "/gigs", "/games", "/login"):
            self.assertNotRegex((await self.ask(path)).text, r'(href|src)="/')
        for file in main.STATIC.glob("*.js"):
            self.assertNotRegex(file.read_text("utf-8"), r"""["'`]/(api|static|login|auth)""")

    async def test_only_home_can_refresh(self):
        for _ in range(2):
            await self.ask(self.shop + "?refresh=true", "8.8.8.8")
        self.assertEqual(len(self.refreshed), 1)
        await self.ask(self.shop + "?refresh=true")
        self.assertEqual(len(self.refreshed), 2)

    async def test_big_requests_and_the_api_docs_are_refused(self):
        self.assertEqual((await self.ask("/api/gigs", "8.8.8.8", "POST", content="x" * 20_000)).status_code, 413)
        for path in ("/docs", "/openapi.json"):
            self.assertEqual((await self.ask(path)).status_code, 404)

    async def test_eventbrite_is_not_for_the_internet(self):
        asked = []

        async def eventbrite(*_):
            asked.append(1)
            return [], 0, False

        async def more(*_):
            return [], []

        with mock.patch.object(main.gigs, "eventbrite", eventbrite), mock.patch.object(main.gigs, "more_gigs", more):
            for ip, told, times in (("8.8.8.8", False, 0), (None, True, 1)):
                answer = await self.ask("/api/gigs", ip, "POST", json={"lat": 53.23, "lon": -0.54})
                self.assertEqual((answer.status_code, answer.json()["eventbrite"], len(asked)), (200, told, times))

    async def test_search_engines_are_kept_out(self):
        self.assertIn("Disallow: /", (await self.ask("/robots.txt")).text)


if __name__ == "__main__":
    unittest.main()
