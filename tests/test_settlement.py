"""Check the fee rules, fixture expectations, and end-to-end determinism."""

import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from selfcheck import equal, load_json
from settlement import purchase_fee, settle


class SettlementTests(unittest.TestCase):
    def assert_settlement(self, feed: dict, expected: dict) -> None:
        actual = settle(feed)
        self.assertTrue(equal(expected, actual))
        accounts, totals = actual["accounts"], actual["totals"]
        fees = actual["fees"]["collected"]
        self.assertEqual(fees, sum(row["feesPaid"] for row in accounts))
        self.assertTrue(all(row["balance"] >= 0 for row in accounts))
        self.assertEqual(
            sum(row["balance"] - row["openingBalance"] for row in accounts),
            totals["topup"] - totals["purchase"] + totals["refund"] - fees,
        )
        self.assertEqual(len(feed["txs"]), len(actual["applied"]) + len(actual["rejected"]))

    def test_fee_examples_and_limits(self) -> None:
        for amount, bps, rounding, fee in (
            (150_000, 150, 100, 2_300),
            (1_236_000, 150, 100, 18_500),
            (385_000, 150, 100, 5_800),
            (10_051, 99, 1, 100),
            (100_000_000, 0, 10_000, 0),
            (100_000_000, 1_000, 10_000, 10_000_000),
            (49_999, 1_000, 10_000, 0),
            (50_000, 1_000, 10_000, 10_000),
        ):
            with self.subTest(amount=amount, bps=bps, rounding=rounding):
                self.assertEqual(purchase_fee(amount, bps, rounding), fee)

    def test_official_phase_one(self) -> None:
        path = ROOT / "samples"
        self.assert_settlement(
            load_json((path / "phase1-feed.json").read_bytes()),
            load_json((path / "phase1-expected.json").read_bytes()),
        )

    def test_custom_cases(self) -> None:
        for folder in sorted((ROOT / "tests" / "cases").iterdir()):
            with self.subTest(fixture=folder.name):
                self.assert_settlement(
                    load_json((folder / "feed.json").read_bytes()),
                    load_json((folder / "expected.json").read_bytes()),
                )

    def test_cli_byte_determinism(self) -> None:
        fixture = ROOT / "tests" / "cases" / "utc-ordinal" / "feed.json"
        feed = load_json(fixture.read_bytes())
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            out = path / "output dir"
            out.mkdir()
            shuffled = path / "shuffled input.json"
            random.Random(2026).shuffle(feed["txs"])
            shuffled.write_text(json.dumps(feed), encoding="utf-8")
            outputs = []
            for source, zone in (
                (fixture, "UTC"),
                (fixture, "UTC"),
                (shuffled, "Pacific/Kiritimati"),
            ):
                subprocess.run(
                    ["bash", str(ROOT / "run.sh"), str(source), str(out)],
                    cwd=path, env={**os.environ, "TZ": zone}, check=True, timeout=10,
                )
                outputs.append(tuple((out / name).read_bytes() for name in ("result.json", "index.html")))
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(outputs[0], outputs[2])
