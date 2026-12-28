"""Tests for the free games page: python -m unittest"""

import asyncio
import unittest
from datetime import datetime
from unittest import mock

import httpx

from app import games

NOW = datetime(2026, 12, 22, 12)


def row(**more):
    return {"title": "Demonic Mahjong (Epic Games) Giveaway", "worth": "$4.99", "description": "A game.",
            "instructions": "1. Log in.\n2. Add it to your library.", "published_date": "2026-12-20 10:00:00", "type": "Game",
            "platforms": "PC, Epic Games Store", "end_date": "2026-12-24 23:59:00", "status": "Active",
            "gamerpower_url": "https://www.gamerpower.com/demonic-mahjong"} | more


def read(**more):
    return games.parse_giveaways([row(**more)], NOW)


class GamesTest(unittest.TestCase):
    def test_a_free_game(self):
        got = read()[0]
        self.assertEqual((got["name"], got["kind"], got["platforms"], got["worth"], got["ends"], got["own_key"], got["code"]),
                         ("Demonic Mahjong (Epic Games)", "game", ["PC", "Epic Games"], "$4.99", "2026-12-24", False, None))

    def test_over_or_elsewhere_is_left_out(self):
        for more in ({"end_date": "2026-12-20 23:59:00"}, {"status": "Expired"}, {"end_date": "soon"},
                     {"gamerpower_url": "javascript:alert(1)"}, {"gamerpower_url": "https://www.gamerpower.com.evil.test/x"}):
            self.assertEqual(read(**more), [], more)

    def test_a_public_code_is_shown(self):
        for how, code in (('Select "Redeem Code" then enter the code: popcorn. ', "popcorn"),
                          ("Just paste the following key code into the field provided: 143208267411", "143208267411")):
            got = read(instructions=how)[0]
            self.assertEqual((got["code"], got["own_key"]), (code, False))

    def test_a_personal_key_is_only_linked(self):
        for how in ("Click the button to unlock your key.", "Redeem your code: https://example.com/redeem"):
            self.assertIsNone(read(instructions=how)[0]["code"])
        self.assertTrue(read(title="Some Game (Steam) Key Giveaway")[0]["own_key"])

    def test_no_end_date(self):
        self.assertFalse(read(end_date="N/A")[0]["old"])
        self.assertTrue(read(end_date="N/A", published_date="2017-05-01 10:00:00")[0]["old"])

    def test_region(self):
        self.assertEqual(read()[0]["region"], "unknown")
        for how in ("This key is region locked.", "Only available in the United States.", "The code is valid only in Europe.", "Not available in some countries."):
            self.assertEqual(read(instructions=how)[0]["region"], "locked", how)
        for how in ("Not region locked.", "Only available in the game shop.", "Players in Europe love it.", "Only valid for us."):
            self.assertEqual(read(instructions=how)[0]["region"], "unknown", how)
        self.assertEqual(games.parse_codes({"codes": [{"id": 1, "code": "ONECODE", "status": "OK"}]}, "nap")[0]["region"], "asia")

    def test_platforms(self):
        self.assertEqual(read(platforms="PC, Playstation 4, Playstation 5, Xbox Series X|S, Xbox 360")[0]["platforms"],
                         ["PC", "PlayStation", "Xbox"])
        self.assertEqual(read(platforms="DRM-Free")[0]["platforms"], ["PC"])

    def test_codes(self):
        data = {"codes": [{"id": 1, "code": "GENSHINGIFT", "status": "OK", "rewards": "Primogem*50;Hero's Wit*3"},
                          {"id": 3, "code": "NEWONE", "status": "OK", "rewards": None},
                          {"id": 2, "code": "GONE", "status": "NOT_OK", "rewards": ""},
                          {"id": 4, "code": "<b>bad</b>", "status": "OK", "rewards": ""}]}
        got = games.parse_codes(data, "genshin")
        self.assertEqual([code["code"] for code in got], ["NEWONE", "GENSHINGIFT"])
        self.assertEqual(got[1]["gives"], "Primogem × 50, Hero's Wit × 3")
        self.assertTrue(got[1]["url"].endswith("?code=GENSHINGIFT"))

    def test_kept_an_hour_and_the_old_list_when_a_source_is_down(self):
        asked, clock, status = [], [100_000.0], [200]

        async def get(_, url, **more):
            asked.append(url)
            return httpx.Response(status[0], json=["row"], request=httpx.Request("GET", url))

        def ask():
            return asyncio.run(games._kept("test", "https://example.com", lambda rows: rows))

        with (mock.patch.dict(games._cache, clear=True), mock.patch.dict(games._locks, clear=True),
              mock.patch.object(httpx.AsyncClient, "get", get), mock.patch.object(games.time, "time", lambda: clock[0])):
            self.assertEqual([ask(), ask()], [(["row"], True)] * 2)
            self.assertEqual(len(asked), 1)
            clock[0] += games.KEEP
            status[0] = 500
            self.assertEqual([ask(), ask()], [(["row"], False)] * 2)
            self.assertEqual(len(asked), 2)
            clock[0] += games.OLD_COPY
            self.assertEqual(ask(), ([], False))


if __name__ == "__main__":
    unittest.main()
