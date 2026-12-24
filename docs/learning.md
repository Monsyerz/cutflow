# CutFlow learning guide

## Follow one request

Try `{"stock_length":1,"cuts":[{"length":0.1,"quantity":3}]}`.

1. `app/routes.py` reads the original JSON bytes. Python's default JSON parser converts decimal literals to binary floats. By the time `Decimal(str(value))` sees a rounded value such as `1.00000000000000001` becoming `1.0`, the lost digits cannot be recovered. `parse_float=Decimal` preserves the token's decimal value. JSON integers stay integers so quantity 3 is accepted and 3.0 is rejected.
2. `app/services.py` applies the same measurement rules to form strings and JSON. It checks the decimal exponent before expansion. A seventh fractional place fails validation, even a trailing zero. The quantity cap bounds memory and work before building the list.
3. `solve` expands three cuts and calls the custom Merge Sort. In `app/optimizer.py`, the remaining capacity changes from 1 to 0.9, 0.8 and 0.7. Scanning stock indices in order preserves First Fit Decreasing. A different choice of stock could change the layout while preserving waste.
4. Waste is 0.7 and utilization is 30%. Length arithmetic uses decimals until output. The JSON response keeps numeric fields and history stores floating-point summaries. Repeating percentages are approximate. Historical summaries cannot reconstruct individual cuts.
5. Only the form commits a summary. A failed commit leaves the session needing `rollback()` before reuse. The PostgreSQL tests deliberately trigger a constraint failure and then query again.

## Explain the safety checks

- **CSRF** ties a form submission to a browser session. The token is a hidden field in `index.html`. It does not identify a user or protect public history. The calculation-only API needs no session.
- **Migrations** version changes to real tables. Adding `nullable=False` to a Python class alone cannot update an existing database. The migration also checks positive stock counts, finite values and percentage bounds.
- **Testing** uses SQLite for speed and PostgreSQL to exercise transactional schema changes. The allocation test compares every stock against a simple reference and independently checks conservation.
- **Deployment** uses a one-time migration job and separate Gunicorn workers. `/health` reads the summary table, so a missing table yields 503 even if the Python process is alive.
- **CI** runs the same quality checks on proposed changes. Statement coverage counts executed lines. The original suite covered 97% yet missed numeric overflow.

## Practice

Predict the layout for stock 10 and cuts 6, 5, 4, 3. The first 4 fills the first stock, and 3 fits beside 5. The result is `[[6,4],[5,3]]`, waste 2 and utilization 90%. Trace that example through `optimize_cuts`, then try a tiny oversized cut in `tests/test_regressions.py`. Explain why checking only total waste would miss an allocation-order bug.
