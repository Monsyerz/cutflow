import unittest
from decimal import Decimal

from app.optimizer import (
    calculate_utilization,
    calculate_waste,
    merge_sort,
    optimize_cuts,
)
from benchmarks.benchmark_optimizer import datasets


def original_first_fit(ordered, capacity):
    """Independent reference using the original sum-per-stock rule."""
    stocks = []
    for piece in ordered:
        for stock in stocks:
            if sum(stock) + piece <= capacity:
                stock.append(piece)
                break
        else:
            stocks.append([piece])
    return stocks


class AllocationTests(unittest.TestCase):
    def test_equivalence_and_conservation(self):
        for count in (10, 100, 500, 1000):
            for name, values in datasets(count):
                with self.subTest(count=count, name=name):
                    ordered = merge_sort(values)
                    result = optimize_cuts(ordered, 100)
                    self.assertEqual(
                        result, original_first_fit(sorted(values, reverse=True), 100)
                    )
                    self.assertEqual(result, optimize_cuts(ordered, 100))
                    self.assertCountEqual(
                        values, [v for stock in result for v in stock]
                    )
                    self.assertTrue(all(sum(stock) <= 100 for stock in result))
                    waste = Decimal(str(calculate_waste(result, 100)))
                    self.assertGreaterEqual(waste, 0)
                    self.assertEqual(sum(values) + waste, len(result) * 100)
                    utilization = calculate_utilization(result, 100)
                    self.assertTrue(0 <= utilization <= 100)
                    self.assertAlmostEqual(
                        utilization, float(sum(values) / len(result))
                    )
