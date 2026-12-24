# Optimization benchmark

Windows x64, Python 3.12.10, AMD64 Family 25 Model 97 Stepping 2. Run `python -m benchmarks.benchmark_optimizer` from the root. Each value is the median of five single calls to Merge Sort plus allocation. Inputs are pre-expanded Decimal values. The stock length is 100. Mixed samples reset seed 42 at each size and draw hundredths from 0.01 through 100. The `exact` series repeats 0.1 and fills one stock exactly at 1,000. The separate series repeats 60.

| Cuts | Mixed before → after (ms) | Mixed utilization | Repeated 0.1 (ms) | Separate (ms) |
|---:|---:|---:|---:|---:|
|10|0.0222 → 0.0103|96.04%|0.0186 → 0.0087|0.0267 → 0.0099|
|100|1.3923 → 0.2134|96.394583%|1.0123 → 0.1019|2.1393 → 0.2777|
|500|30.8474 → 2.8911|98.443574%|24.1658 → 0.6037|51.7415 → 5.7920|
|1,000|125.4751 → 20.0900|96.710380%|94.3820 → 2.3091|204.8104 → 35.3184|

[Original](before.txt) and [cached](after.txt) columns are count, series, milliseconds, stocks, waste, utilization percent and SHA-256 of the ordered layout representation. All 12 matched on every field except time. The original measurements used the optimizer from `e952800`. To repeat the baseline, run the same benchmark module in a separate checkout of that revision with the benchmark directory copied in.

At 1,000 mixed cuts the measured ratio was 6.25×. Cached capacities avoid repeated decimal conversions and summation. They use O(b) extra space for b stocks. Allocation still scans up to b candidates per cut, O(n²) worst case. Merge Sort takes O(n log n) time and O(n) peak auxiliary storage. Timings include normal host scheduling noise and exclude HTTP, validation, persistence and rendering. These figures do not predict server throughput.
