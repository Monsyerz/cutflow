# CutFlow

[![CI](https://github.com/Monsyerz/cutflow/actions/workflows/ci.yml/badge.svg)](https://github.com/Monsyerz/cutflow/actions/workflows/ci.yml)

A one-dimensional cutting optimizer by [Kacper Popek](https://github.com/Monsyerz). Given standard stock and a list of required lengths, CutFlow estimates how many bars, pipes or boards to open and how much material remains.

For example, two 15-unit pieces and two 5-unit pieces fill two 20-unit bars. The browser form shows the summary and a proportional view of the final bar. A JSON endpoint supports programmatic use.

**Public history warning.** Anyone who can access the site can view the latest ten saved summaries and export the entire history. Use only non-sensitive data in a public portfolio demo.

## Run locally

Use Python 3.12 with PostgreSQL or Docker Compose. Copy `.env.example` to a private `.env` if absent. Set `DB_PASSWORD` and generate `SECRET_KEY` with `python -c "import secrets; print(secrets.token_hex(32))"`.

```sh
docker compose build web
docker compose up -d --wait --no-build
```

Open http://127.0.0.1:8000. The database volume persists across `docker compose down`. See [setup, tests and deployment](docs/verification.md) for the native Python workflow, disposable integration database, migration checks and managed hosting.

| Setting | Meaning |
|---|---|
| `CUTFLOW_ENV` | Defaults to production with secure session cookies. Use development on local HTTP. |
| `SECRET_KEY` | Random private value of at least 32 characters for sessions and CSRF |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | PostgreSQL connection settings. Compose uses its own host and port. |
| `WEB_PORT` | Optional localhost Compose port, default 8000 |
| `CUTFLOW_TEST_PORT` | Test process only, for the disposable local PostgreSQL service |

## Architecture

```mermaid
flowchart LR
    UI[Jinja, HTML, CSS, JavaScript] --> Form[Flask form]
    Client[REST client] --> API[Flask JSON endpoint]
    Form --> Service[Shared validation and solve]
    API --> Service
    Service --> Sort[Custom Merge Sort]
    Sort --> FFD[First Fit Decreasing]
    FFD --> Summary[Layout and metrics]
    Summary --> Response[HTML or JSON]
    Summary -->|Form only| ORM[SQLAlchemy]
    ORM --> PG[(PostgreSQL)]
    PG --> Read[History and CSV]
    Alembic --> PG
```

`app/__init__.py` creates the application. `app/routes.py` handles HTTP and persistence. `app/services.py` validates measurements, expands quantities and coordinates `app/optimizer.py`. The optimizer sorts longest first, then scans open stock in insertion order. It opens a new piece only when no existing piece fits. The heuristic is deterministic and can miss the global optimum.

Waste equals total stock length minus total cut length. Utilization is 100 times total cut length divided by total stock length. With 1,000 mixed cuts, the measured median for sorting and allocation fell from 125.48 ms to 20.09 ms after caching remaining capacities. [Benchmark data and limitations](docs/benchmarks.md).

The form commits stock count, waste, utilization and UTC creation time to `optimization_results` with an integer ID. SQLAlchemy rolls back failed writes. PostgreSQL enforces required fields, positive stock counts, finite nonnegative waste, finite timestamps and utilization from 0 to 100. Alembic maintains the schema.

## HTTP contract

| Method and path | Behavior |
|---|---|
| GET / | Optimizer form |
| POST / | CSRF-protected submission saves a summary |
| GET /history | Latest ten by timestamp and ID |
| GET /export | All summaries as CSV, newest first |
| GET /health | 200 when the summary table is readable, otherwise 503 on database errors |
| POST /api/optimize | Computes a summary without saving it |

Send `Content-Type: application/json` with a JSON object.

```json
{"stock_length":20,"cuts":[{"length":15,"quantity":2},{"length":5,"quantity":2}]}
```

A successful request returns HTTP 200.

```json
{"stocks_used":2,"total_cuts":4,"total_cut_length":40.0,"waste":0.0,"utilization":100.0}
```

- Use one consistent unit. Each length accepts a JSON number or decimal string, including scientific notation. Valid values range from **0.000001 through 999999.999999** with at most six fractional places after exponent adjustment. Extra trailing decimal places count. Unsupported values are rejected. The form retains its 0.01 input step and two-place summary display.
- Each cut must fit the stock. Provide a nonempty array, positive JSON integer quantities and at most 1,000 expanded cuts. Booleans are invalid. Request bodies are limited to 256 KiB.
- Decimal arithmetic preserves input through allocation. The API emits numeric summaries. Percentages and stored floating-point summaries can be approximate.
- Errors use `{"error":"Invalid cut quantity"}` or another message. Status codes include 400 for malformed or invalid input, 405 for a wrong method, 413 for oversized JSON, 415 for unsupported media and 500 for an unexpected optimization failure.

## Quality and roadmap

GitHub Actions is configured for pushes and pull requests to `main`. It checks dependencies, runs Ruff, exercises unittest with SQLite and PostgreSQL 17 and uploads Coverage.py XML. [Local verification](docs/verification.md) includes the same commands.

Current limits include one unlimited stock size, no kerf, shared history, in-memory CSV export and no saved layouts. Validate plans independently before using them for manufacturing. See [future designs](docs/future-features.md), the [learning guide](docs/learning.md) and the [engineering report](docs/engineering-report.md).
