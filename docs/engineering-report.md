# Production readiness review

Branch `codex/production-readiness` from clean `main` at `e952800`. Changes are uncommitted. No push, hosted workflow run or deployment was performed.

## Baseline and evidence

The existing Flask factory, ORM, initial migration, form, read-only JSON calculation and custom algorithms were sound foundations. Validation and calculation were duplicated, precision was lost at the HTTP boundary, the development server forced debug mode, and database tests covered SQLite and mocks only.

| Check | Original | Final local result |
|---|---:|---:|
| unittest methods passing | 51 | 75 |
| PostgreSQL integration tests | 0 | 5 |
| Application statements executed | 225/232 (97%) | 263/265 (99%) |
| Mixed 1,000 cuts, median sort and allocation | 125.4751 ms | 20.0900 ms |

Python 3.12.10 on Windows. Full run took 1.671 s with coverage. Fast run passed 70 and skipped the five isolated tests. All original test files are unchanged. The two uncovered statements initialize the unused Stock class. These are statement metrics for `app` only. [Exact commands and deployment instructions](verification.md).

## Changes by phase

1. CI caches pip downloads, checks dependencies and Ruff, runs the full suite with PostgreSQL and uploads coverage XML. Original test files are exempt from formatting, the historical migration from Ruff. Local equivalents passed. GitHub-hosted execution remains unverified.
2. A new PostgreSQL revision validates existing rows and requires all summary fields, positive counts, finite nonnegative waste, bounded utilization and finite timestamps. Invalid history aborted the upgrade without changing the test row or revision. Valid data survived upgrade, downgrade and re-upgrade. A failed insert rolled back and the session recovered. Tests exercised persistence, failed export, deterministic timestamp ties and CSV order. Each test uses a unique schema on a disposable service.
3. Seven confirmed regressions now have tests. Boolean lengths, 401-digit integers and overflow-producing magnitudes return 400. Three tenths return 0.3. A cut of 1.00000000000000001 is rejected as a string and literal. Malformed JSON and wrong media types use JSON errors with 400 and 415. Unexpected solver exceptions return generic 500 and log the exception class only.
4. Shared validation enforces the [numeric contract](../README.md#http-contract) before quantity expansion. Six whole and six fractional digits allow exact decimal sums with up to 15 significant digits for 1,000 cuts. Only summary output converts to float. Numeric strings and response keys remain supported. Overprecision, booleans and previously unlimited magnitudes are intentionally rejected. Browser posts now need a CSRF token. Production defaults require a long secret, database settings and HTTPS cookies. The 256 KiB body limit complements the cut cap.
5. Docker Desktop built the Python 3.12 image. PostgreSQL 17, migration job, Gunicorn as UID 1000 and health checks ran under Compose. Windows blocked the first host port. Port 18091 worked. HTTP checks verified a token-protected form, saved history, CSV, decimal API and health. Flask DB check reported no pending operations. Disposable test containers and volumes were removed.
6. Additional tests cover precision, missing fields, request sizes, form escaping, configuration failures, error privacy, API non-persistence, capacity, cut conservation, deterministic allocation and utilization. Seeded data keeps tests reproducible without a property-testing dependency.
7. Custom descending Merge Sort and First Fit Decreasing remain. A running Decimal capacity replaces repeated summation. [All 12 ordered allocation hashes and summary metrics matched](benchmarks.md). Timings are local microbenchmarks.
8. The README and linked runbook document setup, architecture, API, limits and deployment. The [learning guide](learning.md) traces a request.
9. [Future designs](future-features.md) cover kerf, stock alternatives, inventory, projects and assisted input. None are implemented.

## Dependencies and review boundaries

Flask-WTF supplies maintained form CSRF protection, with WTForms pinned. Gunicorn serves the Linux container, with packaging pinned. Development uses Ruff for lint and formatting and Coverage.py for measurement. pip check passed locally and in the image. An optional pip-audit 2.10.1 scan found no known advisories for the listed development and runtime pins. It did not assess the base image, unlisted transitive packages or future advisories.

No live database was inspected. Rehearse the migration on a separate backup before release because validation can lock the table. Public history and full CSV remain accessible. Use non-sensitive data only. CSV still buffers every row to preserve existing error handling. Prioritize access restrictions and request throttling before public use, then evaluate streaming exports and a history index against measured growth. The frontend retains its existing precision and design. HTTP checks did not exercise browser layout or JavaScript. Hosting, TLS, sustained load and remote CI need independent verification.

## File inventory

Modified `.gitignore`, `README.md`, `requirements.txt`, `run.py`, `migrations/env.py`, `app/__init__.py`, `app/db_models.py`, `app/extensions.py`, `app/models.py`, `app/optimizer.py`, `app/routes.py` and `app/templates/index.html`.

Added `.dockerignore`, `.env.example`, `.github/workflows/ci.yml`, `Dockerfile`, `compose.yaml`, `pyproject.toml`, `requirements-dev.txt`, `app/services.py`, `migrations/versions/94b11a27ac40_summary_constraints.py`, `benchmarks/benchmark_optimizer.py`, and `tests/test_invariants.py`, `tests/test_postgresql.py`, `tests/test_regressions.py`, `tests/test_security.py`. Under `docs/` added `before.txt`, `after.txt`, `benchmarks.md`, `verification.md`, `learning.md`, `engineering-report.md` and `future-features.md`.

## Suggested commits for manual review

1. `ci: add Python checks and coverage reporting`
2. `feat(db): enforce summary constraints and test isolated PostgreSQL migrations`
3. `fix(api): validate original decimal tokens and unify optimization summaries`
4. `feat(security): protect form submissions and enforce configuration limits`
5. `feat(deploy): run Gunicorn with Compose migrations and health checks`
6. `test: verify allocation invariants and record baseline benchmarks`
7. `perf: cache remaining capacities while preserving first fit order`
8. `docs: document setup, verification, benchmarks and engineering decisions`
9. `docs: propose future cutting and project workflows`
