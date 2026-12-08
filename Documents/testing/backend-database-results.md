# Backend and database test results

| Group | Passed | Failed | Errors | Skipped |
| --- | ---: | ---: | ---: | ---: |
| Existing backend tests | 18 | 0 | 0 | 0 |
| New client validation tests | 6 | 0 | 0 | 0 |
| New backend service tests | 5 | 0 | 0 | 0 |
| New PostgreSQL integration tests | 16 | 0 | 0 | 0 |
| Existing critical-component tests | 25 | 0 | 0 | 0 |
| **Total** | **70** | **0** | **0** | **0** |

Counts represent test methods; some contain multiple subtests.

## New checks

| Test | Requirement / purpose | Result |
| --- | --- | --- |
| Required fields | FR-01: missing client and officer fields rejected | Passed |
| Text limits | FR-03: 100-character names/IDs and 500-character comments | Passed |
| Invalid formats | FR-03: blank names, invalid contacts and officer IDs | Passed |
| Age boundaries | FR-04: exactly 18 accepted; younger/future birth dates rejected | Passed |
| Date formats | FR-04: ISO and DD-MM-YYYY interpreted correctly | Passed |
| Invalid choices | FR-02 / FR-10: unsupported marital status and decision rejected | Passed |
| Fallback score | FR-07: service outage retains flooring and marks preliminary | Passed |
| Fallback override | FR-09: PEP override retained during outage | Passed |
| Fallback disabled | Service unavailable error when fallback is forbidden | Passed |
| Invalid service response | FR-12: bad JSON or missing contributions rejected | Passed |
| Service rejection | HTTP 422 from critical service becomes backend error | Passed |
| Saved records | FR-05 / FR-12 / FR-15: client, address, assessment and factors saved; password excluded from snapshot | Passed |
| Duplicate rollback | FR-11: duplicate rejected without leaving an extra address | Passed |
| Different issuing country | FR-11: same document in another country accepted | Passed |
| Read saved client | FR-06 / FR-12: overview and details match saved evidence | Passed |
| Decision rules | FR-05 / FR-10: all three tiers permit only the matching decision | Passed |
| Unknown lookup | FR-05: invalid profession leaves no partial client/address | Passed |
| Unresolved screening | FR-05 / FR-10: non-decline save blocked | Passed |
| Manual review history | FR-10 / FR-15: history appended; second completion rejected | Passed |
| Login | Real stored password hash accepts correct credentials and rejects wrong password | Passed |
| Configuration history | FR-13 / FR-14 / FR-15: new version saved, old values retained, author/time recorded | Passed |
| Weight save | FR-13: saved weights change without losing risk values | Passed |
| Saved settings affect score | FR-05 / FR-13 / FR-14: latest settings used by calculation; preview does not save clients | Passed |
| Saved version preserved | FR-15: configuration changes do not rewrite saved assessments | Passed |
| Configuration rollback | FR-14 / FR-15: unknown choice leaves no extra version | Passed |
| Configuration permission | FR-13 / FR-14: non-admin cannot save settings | Passed |
| Database constraints | PostgreSQL rejects invalid foreign keys and out-of-range weights | Passed |

## Execution and limits

The database tests used a separate temporary PostgreSQL 17 Docker container and all
six project SQL migrations. Each test received a fresh schema. The project database
was not used. The test container was removed after execution.

Backend result: `Ran 45 tests ... OK`. Critical result: `Ran 25 tests ... OK`.
The earlier flooring failures are resolved. A test-client dependency deprecation
warning did not prevent execution. Simulated outage warnings are expected test inputs.

Only tests and testing documentation were added; application code was not changed.
See [running instructions](../../apps/api/tests/README.md).

Some decision tests supply a fixed scoring response; the configuration-to-score test
uses real saved settings and the real fallback calculator, with simulated external
service failure and screening results. This does not verify live screening data or
deployment networking. Frontend rendering, filtering/sorting, unsaved UI changes,
preview timing, concurrency and complete browser workflows still need separate evidence.
Passing these tests does not mean every acceptance criterion is fully covered.

The older acceptance-tests.md and critical test README contain historical failed-run
figures; this file records the current automated execution results.
