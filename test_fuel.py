"""python -m unittest"""

import asyncio
import unittest
from unittest import mock

from app import fuel

HEAD = ("forecourts.trading_name,forecourts.brand_name,forecourts.temporary_closure,forecourts.permanent_closure,"
        "forecourts.location.postcode,forecourts.location.latitude,forecourts.location.longitude,"
        "forecourts.fuel_price.E10,forecourts.price_submission_timestamp.E10\n")


def station(name, price, lat, lon=-2.6):
    return {"name": name, "brand": "", "address": "", "lat": lat, "lon": lon, "prices": {"petrol": price}, "seen": {}}


class FuelTest(unittest.TestCase):
    def test_uk_file(self):
        rows = fuel.parse_uk("﻿" + HEAD +
                             "ONE,Esso,false,false,WN1 1AA,53.5,-2.6,145.9,Wed Sep 30 2026 13:13:59 GMT+0000 (UTC)\n"
                             "SHUT,Esso,true,false,WN1 1AA,53.5,-2.6,140.9,\n"
                             "NO PRICE,Esso,false,false,WN1 1AA,53.5,-2.6,,\n"
                             "NO PLACE,Esso,false,false,WN1 1AA,,,145.9,\n")
        self.assertEqual([r["name"] for r in rows], ["ONE"])
        self.assertAlmostEqual(rows[0]["prices"]["petrol"], 1.459)
        self.assertEqual(rows[0]["seen"]["petrol"], 1790774039)

    def test_the_drive_counts(self):
        ask = fuel.Search(radius_km=30, litres=10, per_100km=10)
        near, far = station("near", 1.45, 53.51), station("far", 1.43, 53.70)
        self.assertEqual([r["name"] for r in fuel.rank([far, near], 53.5, -2.6, ask)], ["near", "far"])

    def test_typing_mistakes_and_far_stations_are_left_out(self):
        ask = fuel.Search(radius_km=5)
        rows = [station("ok", 1.45, 53.51), station("ok2", 1.46, 53.51), station("typo", 0.14, 53.51), station("far", 1.4, 54)]
        self.assertEqual([r["name"] for r in fuel.rank(rows, 53.5, -2.6, ask)], ["ok", "ok2"])

    def test_an_old_list_is_used_when_the_source_is_down(self):
        async def broken():
            raise ValueError
        with mock.patch.dict(fuel._cache, {"uk": (1, ["old"])}, clear=True):
            self.assertEqual(asyncio.run(fuel._kept("uk", "uk", broken)), (["old"], 1))


if __name__ == "__main__":
    unittest.main()
