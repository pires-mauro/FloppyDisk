# Backend and database tests

Open a terminal in `apps/api`.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
```

## Backend tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The database tests show as **skipped** unless enabled below. Skipped is not passed.

## Include database tests

Start Docker Desktop, then run:

```powershell
$env:RUN_DATABASE_TESTS = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:RUN_DATABASE_TESTS
```

The tests create a temporary PostgreSQL 17 container, apply the project's SQL migrations,
and use a fresh schema for each test. They never use the existing project database or
its credentials. The temporary container is removed after the run. Docker may download
the PostgreSQL image the first time. If a run is forcibly interrupted, its container
may remain; it has a name starting with `floppydisk-qa-`.

Tests cover client validation (FR-01 to FR-04), persistence and retrieval (FR-05,
FR-06, FR-12), decision rules (FR-10), duplicates (FR-11), configuration saves
(FR-13, FR-14), and version history (FR-15), plus authentication and service errors.
Comments above each test explain the expected behavior.

Database tests use real PostgreSQL and the application's database functions. Some
decision tests supply a fixed scoring response to isolate decision handling. The
configuration-to-score test uses the real fallback calculator while simulating the
remote service outage and an empty screening result. These are not browser tests,
live watchlist checks, or full deployment tests. Unsaved UI edits and UI sorting
still require frontend testing.
