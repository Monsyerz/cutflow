"""Run from project root with python -m benchmarks.benchmark_optimizer."""

from decimal import Decimal
from hashlib import sha256
from random import Random
from statistics import median
from timeit import repeat

from app.optimizer import (
    calculate_utilization,
    calculate_waste,
    merge_sort,
    optimize_cuts,
)


def datasets(n):
    rng = Random(42)
    yield "mixed", [Decimal(rng.randint(1, 10000)) / 100 for _ in range(n)]
    yield "exact", [Decimal("0.1")] * n
    yield "separate", [Decimal("60")] * n


def main():
    for n in (10, 100, 500, 1000):
        for name, cuts in datasets(n):

            def run(values=cuts):
                return optimize_cuts(merge_sort(values), 100)

            layout = run()
            ms = median(repeat(run, number=1, repeat=5)) * 1000
            digest = sha256(repr(layout).encode()).hexdigest()
            print(
                n,
                name,
                round(ms, 4),
                len(layout),
                calculate_waste(layout, 100),
                round(calculate_utilization(layout, 100), 6),
                digest,
            )


if __name__ == "__main__":
    main()
