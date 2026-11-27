import unittest
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from unittest.mock import patch

import lab

from seeds import commerce, telemetry


class DatasetTests(unittest.TestCase):
    def test_commerce_financial_invariants_from_generated_facts(self):
        config = commerce.SCALES["small"]
        totals, captures, refunds = defaultdict(Decimal), defaultdict(Decimal), defaultdict(Decimal)
        for order_id, _, _, quantity, price, _, discount in commerce.order_items(2026, config):
            totals[order_id] += quantity * price - discount
        for _, order_id, _, status, amount in commerce.payments(2026, config):
            if status == "captured":
                captures[order_id] += amount
        for _, order_id, _, amount, _ in commerce.refunds(2026, config):
            refunds[order_id] += amount
        for order_id, _, _, status, _, _, _ in commerce.orders(2026, config):
            self.assertEqual(captures[order_id], totals[order_id] if status == "completed" else 0)
            self.assertLessEqual(refunds[order_id], captures[order_id])

    def test_reproducibility_and_seed_sensitivity(self):
        config = commerce.SCALES["small"]
        first = list(commerce.orders(2026, config))
        self.assertEqual(first, list(commerce.orders(2026, config)))
        self.assertNotEqual(first, list(commerce.orders(2027, config)))

    def test_generator_identity_is_scoped_to_its_sources(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            copied = copytree(lab.ROOT / "seeds", root / "seeds")
            with patch.object(lab, "ROOT", root), patch.object(commerce, "__file__", str(copied / "commerce.py")), \
                    patch.object(telemetry, "__file__", str(copied / "telemetry.py")):
                def identities():
                    return [lab.manifest(d, "small", 2026)["generator_sha256"] for d in ("commerce", "telemetry")]

                original = identities()
                (copied / "new_domain.py").write_text("# another generator\n", encoding="utf-8")
                self.assertEqual(identities(), original)
                with (copied / "commerce.py").open("a", encoding="utf-8") as source:
                    source.write("# revised commerce generator\n")
                revised = identities()
                self.assertNotEqual(revised[0], original[0])
                self.assertEqual(revised[1], original[1])

    def test_raw_data_contains_distinct_quality_cases(self):
        config = telemetry.SCALES["small"]
        rows = list(telemetry.readings_raw(2026, config))
        known = {row[0] for row in telemetry.sensors(2026, config)}
        self.assertTrue(any(row[2] not in known for row in rows))
        self.assertTrue(any(row[5] is None for row in rows))
        self.assertTrue(any(row[5] is not None and row[5] > 85 for row in rows))
        self.assertTrue(any(row[6] is None for row in rows))
        self.assertTrue(any(row[6] is not None and row[6] > 100 for row in rows))
        self.assertLess(len({row[1] for row in rows}), len(rows))
        self.assertLess(len({(row[2], row[3]) for row in rows if row[2] in known}), config["sensors"] * config["slots"])
        self.assertEqual(rows, list(telemetry.readings_raw(2026, config)))
        self.assertNotEqual(rows, list(telemetry.readings_raw(2027, config)))


if __name__ == "__main__":
    unittest.main()
