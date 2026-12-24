# Local verification and deployment

Use PowerShell from the repository root. Python 3.12 and Docker Desktop with Linux containers were used for verification.

## Python and fast tests

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pip check
ruff check .
ruff format --check .
python -m unittest discover -s tests -v
python -m benchmarks.benchmark_optimizer
```

The fast run skips five PostgreSQL tests. To repeat the advisory check in the virtual environment, run `python -m pip install pip-audit==2.10.1` and `python -m pip_audit -r requirements-dev.txt --no-deps --disable-pip`. This queries public advisories for listed versions only.

## Full suite with disposable PostgreSQL

Never point tests at a project database. The command creates a separate container on a random local port. The test module accepts only a port and fixes the host, test account and database. Each test owns a new random schema.

```powershell
$id = docker run --rm -d -e POSTGRES_DB=cutflow_test -e POSTGRES_USER=cutflow_test -e POSTGRES_PASSWORD=temporary-test-only -p 127.0.0.1::5432 postgres:17-alpine
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL startup failed" }
try {
    for ($i=0; $i -lt 30; $i++) {
        docker exec $id pg_isready -h 127.0.0.1 -U cutflow_test -d cutflow_test
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep 1
    }
    if ($LASTEXITCODE -ne 0) { throw "PostgreSQL unavailable" }
    $env:CUTFLOW_TEST_PORT = (docker port $id 5432/tcp).Split(':')[-1]
    if (!$env:CUTFLOW_TEST_PORT) { throw "Missing port" }
    python -m coverage run --source=app -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Suite failed" }
    python -m coverage report -m
    python -m coverage xml
} finally {
    Remove-Item Env:CUTFLOW_TEST_PORT -ErrorAction SilentlyContinue
    docker stop $id
}
```

## Local app without Docker

Use a new empty local PostgreSQL database owned by a dedicated role. With PostgreSQL client tools and an administrative local role, run `createuser -P cutflow` and `createdb -O cutflow cutflow_db` once. Skip creation if already provisioned. Copy `.env.example` to `.env` only if absent. Set the matching password and a random secret generated with `python -c "import secrets; print(secrets.token_hex(32))"`.

```powershell
python -m flask --app run db upgrade
python -m flask --app run db check
python run.py
```

Open http://127.0.0.1:5000. The built-in server is for local development.

## Local Compose

Set `SECRET_KEY` and `DB_PASSWORD` in a private `.env` as above. Compose uses its own PostgreSQL service and volume. No host PostgreSQL installation is required. Keep credentials stable across restarts. Initial PostgreSQL environment variables only initialize an empty volume.

```powershell
docker compose config -q
docker compose build web
docker compose up -d --wait --no-build
docker compose ps
docker compose exec -T web id
docker compose exec -T web python -m flask --app run db check
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/api/optimize -Method Post -ContentType application/json -Body '{"stock_length":1,"cuts":[{"length":0.1,"quantity":3}]}'
```

Expect `ok` and total length 0.3. Open http://127.0.0.1:8000, submit the same data in the form, then check history and CSV for waste 0.7. Stop with `docker compose down` to retain the volume. Set `WEB_PORT` to change the localhost port. Compose runs a single migration job before serving requests.

## Production release checklist

1. Use a separate PostgreSQL database, verified backups, TLS, a restricted database account and a trusted HTTPS ingress. Use non-sensitive demo data only. Anyone reaching the app can submit runs, see history and export all summaries. Limit requests at ingress and restrict access before using private data.
2. Build `docker build -t cutflow:review .`. Provide `CUTFLOW_ENV=production`, a unique random secret and all `DB_*` values via runtime secrets. Use `PGSSLMODE=verify-full` and `PGSSLROOTCERT` with the appropriate trusted CA where supported. Keep debug off. The image serves Gunicorn on port 8000.
3. Inspect existing data and schedule a maintenance window for table locks. Run `python -m flask --app run db upgrade` once in a release job with migration privileges. Invalid rows abort the transaction. Inspect the cause and obtain an explicit correction decision before retrying. Never delete history as a migration workaround. Verify `python -m flask --app run db current` and `python -m flask --app run db check`.
4. Start the web service only after success. Check `/health` and exercise a test request. Keep the previous image available for rollback. Review schema compatibility before reverting, and rehearse restores separately.

For a possible Render deployment, use a [Docker web service](https://render.com/docs/docker) and [PostgreSQL in the same region](https://render.com/docs/postgresql-creating-connecting). Map private connection details to the individual DB variables, set `PORT=8000` and configure `/health`. Use a [pre-deploy command](https://render.com/docs/deploys) where available or a separate controlled migration job. Check plan costs and TLS options before provisioning. This path has not been deployed or tested.
