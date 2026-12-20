"""Unit tests for inventory optimization logic."""

import math
import unittest
from pathlib import Path

from src.optimizer import (
    SKUInput,
    calculate_eoq,
    calculate_safety_stock,
    load_skus,
    optimize_inventory,
)


class TestInventoryOptimizer(unittest.TestCase):
    def test_eoq_formula(self) -> None:
        # D=1000, S=50, H=2.5 -> sqrt(2*1000*50 / 2.5) = sqrt(40000) = 200
        eoq = calculate_eoq(annual_demand=1000.0, order_cost=50.0, holding_cost_per_unit=2.5)
        self.assertAlmostEqual(eoq, 200.0, places=5)

    def test_eoq_zero_demand(self) -> None:
        self.assertEqual(calculate_eoq(0.0, 50.0, 2.5), 0.0)

    def test_safety_stock_95_percent(self) -> None:
        # Z(0.95) ~= 1.64485, sigma=10, L=4 -> 1.64485 * 10 * 2 ~= 32.897
        ss = calculate_safety_stock(daily_demand_std=10.0, lead_time_days=4, service_level=0.95)
        self.assertAlmostEqual(ss, 1.6448536269514722 * 20.0, places=3)

    def test_invalid_service_level_raises(self) -> None:
        with self.assertRaises(ValueError):
            calculate_safety_stock(daily_demand_std=5.0, lead_time_days=3, service_level=1.0)

    def test_abc_and_reorder_status(self) -> None:
        skus = [
            SKUInput("A1", "Cat", 100.0, 10.0, 100.0, 50.0, 0.2, 5, 400.0),
            SKUInput("C1", "Cat", 2.0, 0.5, 5.0, 20.0, 0.2, 4, 100.0),
        ]
        policies = optimize_inventory(skus, service_level=0.95)
        self.assertEqual(policies[0].sku, "A1")
        self.assertEqual(policies[0].abc_class, "A")
        self.assertEqual(policies[0].action_status, "REORDER_NOW")
        self.assertEqual(policies[1].sku, "C1")
        self.assertEqual(policies[1].action_status, "OK")
        self.assertTrue(math.isfinite(policies[0].estimated_annual_inventory_cost))

    def test_sample_dataset_loads_cleanly(self) -> None:
        skus = load_skus(Path("data/sample_inventory.csv"))
        self.assertEqual(len(skus), 12)


if __name__ == "__main__":
    unittest.main()
