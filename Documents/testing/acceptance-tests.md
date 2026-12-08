# FloppyDisk: Final Acceptance Tests

Based on the [Week 6 functional requirements and acceptance criteria](../../Week_6_Functional_Requirements_and_Acceptance_Criteria.pdf) and the FloppyDisk Final Test Report.

**Latest test results (final execution):** All 70 automated Python test methods passed, with no failures, errors or skipped tests. Manual frontend testing and retesting were also satisfactory. Previously identified scoring, red-flag override, client search and risk-tier sorting defects were resolved. The final execution date was not specified in the report.

**Statuses:** Passed = tested functionality met the expected behaviour; Passed (adjusted) = tested functionality met an accepted or clarified requirement; Failed = an unresolved failure was identified; Partial = only part of the requirement has been verified; Not tested = testing has not been performed. A Passed status reflects the documented testing scope, not necessarily separate evidence for every individual acceptance criterion.

## Functional requirements and acceptance-test results

| Requirement | What needs to pass | Testing method | Status | Result / notes |
| --- | --- | --- | --- | --- |
| FR-01 — Mandatory Field Flagging & Submission Blocking | Mandatory fields are visually identified and empty fields prevent submission, subject to the specified red-flag exception. | Python API tests + manual browser test | Passed | Required-field validation and submission blocking passed. Frontend behaviour was manually reviewed; the report does not separately detail every button-state exception. |
| FR-02 — Standardized Dropdowns & Controlled Lists | Only predefined country, income, profession and marital-status values can be selected. | Python API tests + manual browser test | Passed | Controlled dropdowns and selected invalid input values were verified successfully. |
| FR-03 — Data Validation & Field Formatting Rules | Officer IDs contain exactly 10 digits; invalid emails are rejected; name and ID fields have a 100-character limit and comments a 500-character limit; phone formatting is validated. | Python API tests + manual browser test | Passed (adjusted) | Input validation and field limits passed. The Officer ID field prevents entry beyond 10 digits rather than displaying an error for an 11-digit entry. This behaviour was reviewed and accepted. |
| FR-04 — Date of Birth Calendar Picker & Age Validation | Future dates and clients under 18 are rejected; eligible dates are accepted, including the exact 18-year boundary. The specified date format is DD-MM-YYYY. | Python API tests + manual browser test | Passed | Date formats and age boundaries passed. The calendar now starts at the date 18 years before the current date, reducing unnecessary navigation. This improvement was manually verified and accepted. |
| FR-05 — SQL Database | Complete client and assessment data is persisted only after the final decision is submitted. | PostgreSQL integration tests + manual browser test | Passed | Database persistence, related records and retrieval passed. The final-decision saving behaviour was manually verified. Transaction rollback was also tested. |
| FR-06 — Client Overview & Audit Governance UI | Saved records display correctly and can be searched, filtered and sorted by client ID and risk tier. | Backend and PostgreSQL integration tests + manual browser test | Passed | Overview data retrieval passed. Risk-tier sorting was corrected to follow Low, Medium, High order rather than alphabetical order. A dropdown menu has been added to select which categories to search, either all at once or individually. |
| FR-07 — Weighted Risk Scoring Engine | Calculate the weighted average, floor the final score to two decimals and assign the correct risk tier using the clarified 0–5 input range. | Python calculation tests + critical API tests | Passed (adjusted) | All calculation and boundary tests passed. The agreed flooring rule replaced rounding: 2.4999 becomes 2.49 (Low Risk), and 3.7499 becomes 3.74 (Medium Risk). Exact thresholds retain their correct tiers: 2.50 starts Medium Risk and 3.75 starts High Risk. |
| FR-08 — Real-Time Calculation (Field Change) | Changing a scoring field updates the provisional score and tier within 500 ms without reloading. Unselected fields have zero weight. | Python calculation and API tests + manual browser test | Passed | Zero-weight arithmetic and evaluation without saving passed. Real-time frontend updates and the 500 ms criterion were manually verified. This was not a formal performance benchmark. |
| FR-09 — Red-Flag Automatic Override | PEP or sanctions flags force High Risk regardless of the calculated score, and the override banner explains the trigger. | Critical API tests + manual browser test | Passed | PEP, sanctions and combined override checks passed. The frontend displays the override reason and forces the High Risk tier while retaining the numerical score. Previously failing override tests passed regression testing. |
| FR-10 — Risk Tier Action Buttons | Only Approve is enabled for Low Risk, Manual Review for Medium Risk and Decline for High Risk or red flags. | Backend API tests + manual browser test | Passed | Correct button states, server-side decision enforcement and manual-review completion were verified. |
| FR-11 — Existing Client ID Check | Duplicate combinations of ID number and issuing country are blocked, with an alert to the user. | Backend and PostgreSQL integration tests + manual browser test | Passed | Duplicate prevention and the frontend duplicate check passed. |
| FR-12 — Display Results | Each scoring factor displays its value, weight and score. Reference calculations are correct and repeatable. | Python calculation tests + database tests + manual browser test | Passed | Factor contributions, calculation repeatability and saved scoring evidence passed. Frontend result presentation was manually verified. |
| FR-13 — Changeable Weight Values | Saved weight changes affect subsequent scoring; leaving without saving preserves the previous configuration. | Backend API tests + PostgreSQL integration tests + manual browser review | Passed (adjusted) | Saved configuration changes and versioning passed. The original 1–5 integer dropdown was replaced by a numerical input accepting 0–5 with up to two decimal places. The implemented behaviour was reviewed and accepted. The final report does not separately record the unsaved-weight exit scenario. |
| FR-14 — Changeable Risk Values | Saved risk-value changes affect subsequent scoring; leaving without saving preserves previous values. | Backend API tests + PostgreSQL integration tests + manual browser test | Passed | Configuration changes passed, and discarding unsaved risk-value changes was manually verified. The frontend presentation also documents risk-value validation from 0 to 5 with up to two decimal places. |
| FR-15 — Keeping Logs | Configuration changes record the employee, time and version. Finalised assessments reference their configuration version, and new calculations use the latest saved configuration. | Backend API tests + PostgreSQL integration tests | Passed | Configuration history, employee identification, timestamps, access permissions and preservation of historical assessments passed. Logs are maintained in a database table. |

## Final automated test results

| Test group | Passed | Failed |
| --- | ---: | ---: |
| Critical-component tests | 25 | 0 |
| Existing backend tests | 18 | 0 |
| New backend validation and service tests | 11 | 0 |
| New PostgreSQL integration tests | 16 | 0 |
| **Total** | **70** | **0** |

No errors or skipped tests were reported. Manual frontend tests are not included in the automated test count.

## Regression testing and resolved defects

| Requirement | Previously identified issue | Final result |
| --- | --- | --- |
| FR-07 — Weighted Risk Scoring Engine | Scores were rounded instead of floored to two decimal places. | Resolved; all related automated regression tests passed. |
| FR-09 — Red-Flag Automatic Override | PEP and sanctions overrides previously failed. | Resolved; automated override checks and manual frontend verification passed. |
| FR-06 — Client Overview & Audit Governance UI | Risk tiers were sorted alphabetically rather than by risk level. | Resolved; manual retesting confirmed correct risk-tier ordering. |
| FR-06 — Client Overview & Audit Governance UI | Client-ID searches also matched submission dates and returned unrelated records. | Resolved; A dedicated dropdown menu was added to select which categories to search, either all at once or individually, and manually verified. |

No new functional failures were detected in the final automated tests or the reviewed frontend functionality.

## Flooring rule (FR-07)

The agreed rule is to floor the final weighted score to two decimal places rather than round to the nearest value. The previously failing checks now pass.

| Calculated score | Expected returned score | Expected tier | Final status |
| --- | ---: | --- | --- |
| 2.4999 | 2.49 | Low Risk | Passed |
| 2.50 | 2.50 | Medium Risk | Passed |
| 3.7499 | 3.74 | Medium Risk | Passed |
| 3.75 | 3.75 | High Risk | Passed |

Additional regression checks verify that the five-factor calculation of 55/15 returns 3.66 and that 0.9999 returns 0.99.

## Python tests

- [Calculation tests](../../apps/critical/tests/test_scoring.py)
- [Boundary and API tests](../../apps/critical/tests/test_critical_api.py)

Additional checks cover invalid scores, negative and zero weights, empty or mismatched factors, missing inputs, non-finite numbers, backend validation, service responses and database operations.

To run the critical-component suite from `apps/critical`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The critical-component suite now reports 25 passed test methods. It does not require a database or a running Docker container.

The complete final execution also included 29 backend tests and 16 PostgreSQL integration tests. Database tests used PostgreSQL 17 in an isolated Docker container, the six project SQL migrations and a fresh schema per database test. The existing project database was not used. Backend and database test paths and execution commands were not supplied in the final report.
