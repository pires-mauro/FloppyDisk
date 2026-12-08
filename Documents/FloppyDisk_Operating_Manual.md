# FloppyDisk — Operating Manual


## 1. Requirements

- Project code from main; open a terminal in the `FloppyDisk` project folder. Git is needed if retrieving the code through Git.
- Docker with Compose v2 (Docker Desktop on Windows).
- Python 3 installed on the host: `py` on Windows, `python3` on macOS/Linux.
- Web browser; Linux also requires `xdg-open` for the startup script.
- Sufficient disk space for the OpenSanctions export (approximately 2.6 GB for the demo), Docker images and PostgreSQL data.


## 2. First-time setup

### Environment files

Copy each of the three `.env.example` files to `.env` in its respective directory. Set the following values:

**`.env` (project root)**

```env
POSTGRES_PASSWORD=local_dev_password
```

**`apps/api/.env`**

```env
DATABASE_URL=postgresql://bank_user:local_dev_password@db:5432/bank_onboarding
APP_ENV=development
```

**`apps/web/.env`**

```env
VITE_API_URL=/api
```

Replace `local_dev_password` with the same local password in both database settings. Keep `db` as the database hostname inside Docker. Docker Compose sets `RISK_SERVICE_URL=http://critical:8000`; no separate `.env` is required for `critical`.



### OpenSanctions watchlist

1. Download the [full OpenSanctions default export](https://data.opensanctions.org/datasets/latest/default/entities.ftm.json) in FollowTheMoney JSON format.
2. Save it relative to the project root as `data/opensanctions/entities.ftm.json`. Create the folders if necessary.
3. Keep the file in JSON-lines format; extract it first if compressed. No API key is required.

## 3. Start the application

Start Docker first. From the project root:

| Operating system | Action |
| --- | --- |
| Windows | Double-click `start.bat` or run it from a terminal. |
| macOS / Linux | Run `bash start.sh`. |

The scripts build and start the containers, apply database migrations and import the watchlist if present. The first import may take several minutes. An unchanged or missing watchlist file is skipped.


## 4. Navigating the web page

Once the start.bat / start.sh are done and all the services are running, a web page should have popped up, prompting you with a login requirement.

### Verify startup

Run `docker compose ps` and check that `web`, `api`, `critical` and `db` are running.

| Service | Address |
| --- | --- |
| Application | [http://localhost:5173](http://localhost:5173) |
| Onboarding Swagger | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Critical Swagger | [http://localhost:2424/docs](http://localhost:2424/docs) |
| API health | [http://localhost:8000/api/health](http://localhost:8000/api/health) |
| Risk calculator health | [http://localhost:2424/health](http://localhost:2424/health) |
| PostgreSQL (database client only) | `localhost:5432` |

Health endpoints verify that the services respond; they do not prove that database access, scoring or screening works.

### Demo login

Sign in using the officer ID and password (not the officer's name).

| Officer | Officer ID | Password | Access |
| --- | --- | --- | --- |
| Alice Smith | `0000000000` | `AliceAdmin!2026` | Admin |
| Bob Jones | `0000000001` | `BobOfficer!2026` | Standard officer |

Admin access is required to change scoring weights, risk values and screening role flags. Reloading the page or logging out clears the session credentials.

### Application layout

The application has 4 tabs. The first tab "New client" is for the onboarding officer to input the client information and receives a detailed result about the risk assessment. The second tab "Client viewing" allows the officer to verify the satus of previously recorded clients. The list is empty to start. The third tab "Weight viewing" shows of the weights and risk values. An admin account is able to modify them as well. The fourth and final tab "Role flag" shows the different flags raised upon finding a match in the opensanction list. An admin account is able to change them too.

The user can log out by pressing "Log out" in the top right.

## 5. Check that the application works

1. Enter a synthetic client's details and open **Risk review**.
2. Check the calculated tier and screening candidates. Confirm or dismiss each relevant candidate.
3. Submit the decision allowed by the assessment. The preview alone does not save a client; final submission does.
4. For a manual-review case, select **Submit for Manual Review**. Open **Client viewing**, select **Complete review**, then approve or decline the pending case.

Expected behavior:

| Test | Expected result |
| --- | --- |
| No screening match | Calculated risk tier is retained. |
| Confirmed non-red or unclassified role | Manual review, unless the score requires decline. |
| Confirmed red flag | Decline required. |
| Pending candidates or unavailable screening | Approval and submission for manual review blocked until resolved. |
| Missing country risk value (CPI) | Manual review with unavailable score, unless a confirmed red flag requires decline. |
| `critical` unavailable (connection error, timeout or HTTP 5xx) | Backend uses bundled scoring rules and screens directly; assessment is marked preliminary. |

Risk tiers: low `0 ≤ score < 2.50`, medium `2.50 ≤ score < 3.75`, high `3.75 ≤ score ≤ 5`.

## 6. Routine operation

Run commands from the project root.

| Action | Command |
| --- | --- |
| Start existing containers | `docker compose up -d` |
| Rebuild and start | `docker compose up -d --build` |
| Stop application (retain named database volume) | `docker compose down` |
| Check status | `docker compose ps` |
| Follow all logs | `docker compose logs -f` |
| Follow one service's logs | `docker compose logs -f api` (or `web`, `critical`, `db`) |
| Restart a service | `docker compose restart api` (or `web`, `critical`) |
| Rebuild API and risk calculator | `docker compose up -d --build api critical` |

Python source or dependency changes require rebuilding and recreating the affected container; restarting alone is insufficient. Rebuild both Python services after shared scoring changes.

### Refresh the watchlist

Replace `data/opensanctions/entities.ftm.json` with a new full export and rerun the startup script. Alternatively, with the stack running and migrations applied:

```bash
docker compose exec -T api python -m app.import_opensanctions --file /screening-data/entities.ftm.json
```

A successful import replaces the previous watchlist. A failed import retains the previous watchlist.

## 7. Troubleshooting

| Problem | Check / solution |
| --- | --- |
| Docker command fails or cannot connect to daemon | Start Docker and verify `docker compose version`. Run commands from the project root. |
| Startup script cannot find Python | Verify `py --version` (Windows) or `python3 --version` (macOS/Linux). On Linux, check that `xdg-open` is installed if the browser does not open. |
| Container fails to start / port already in use | Run `docker compose ps` and inspect the failing service's logs. Free the required host port (`5173`, `8000`, `2424` or `5432`) before restarting. |
| Database connection fails | Check both password settings match, `DATABASE_URL` uses `db:5432`, and PostgreSQL is running. Check `docker compose logs db`. |
| Login fails / demo accounts missing | Verify the officer ID (including leading zeros), password and successful migrations. Reloading the page requires signing in again. |
| Frontend opens but API requests fail | Check API health and `apps/web/.env`. Use `/api` for the documented demo setup; rebuild after changes. See configuration note below. |
| Screening unavailable / watchlist not imported | Check the exact file path, that the download is complete and uncompressed, available disk space and API logs. Run the watchlist import again after migrations. |
| Migration runner reports legacy database | A fresh PostgreSQL volume is required for the new baseline. See the reset warning below. |
| Final submission returns HTTP 409 / review has changed | Refresh Risk review and submit the currently allowed decision. For manual review, reload the client before completing it. |
| Assessment marked preliminary | Check `critical` health and logs; restore the service. The API retries on each request and checks the latest preliminary assessments hourly, preserving the original decisions and audit history. |

### Manual startup if the script fails

After correcting the error, run from the project root:

```bash
docker compose config
docker compose up -d --build
```

Once PostgreSQL is ready, run the migration command for your OS:

```bash
# Windows
py apps/api/migrations/apply.py
# macOS / Linux
python3 apps/api/migrations/apply.py
```

Then run the watchlist import command in section 5. Completed migrations are skipped when the runner is executed again. Open the application manually if the browser does not launch.



