# FloppyDisk: Final Test Report



## 1. Summary

Testing assessed the critical risk-calculation component, backend validation and database operations. **All 70 automated test methods passed**, with no failures, errors or skipped tests in the final execution.

Previously identified problems with decimal flooring and red-flag overrides passed regression testing. A manual frontend review also found no issues in the functionality checked.

The results support the quality of the tested functionality. Some areas, including complete browser workflows, performance and live external-service integration, remain outside the automated coverage.

## 2. Testing Objectives

The main objectives were to verify that the system:

- Calculates and classifies client risk correctly.
- Validates client information and rejects invalid inputs.
- Saves and retrieves client and assessment data reliably.
- Prevents duplicates and incorrect onboarding decisions.
- Applies configuration changes while preserving assessment history.
- Continues to work correctly after fixes and project updates.

## 3. Test Scope

Testing covered weighted averages, decimal flooring, risk thresholds, PEP and sanctions overrides, client-field validation, age restrictions, authentication, decision enforcement, database persistence, duplicate prevention, transaction rollback and configuration versioning.

The manual frontend review provided additional evidence of working user-facing functionality. Automated browser testing, load testing, security testing, accessibility, browser compatibility and live watchlist integration were not included.

## 4. Test Environment

Tests ran locally on Windows using Python’s `unittest` framework and the project’s virtual environment. FastAPI’s test client exercised API behavior without a separately running application server.

Database integration tests used PostgreSQL 17 in an isolated Docker container, with the project’s six SQL migrations. Each database test received a fresh schema. The temporary container was removed afterward, and the existing project database was not used.

## 5. Test Approach

Tests compared actual application results with independently defined expected outcomes. The approach combined calculation tests, API tests, input validation, boundary-value analysis and real database integration tests.

Boundary cases included scores at and immediately below risk thresholds, minimum and maximum permitted values, field-length limits and the minimum client age. Regression tests checked previously identified defects.

External service responses were simulated where needed to test outages, invalid responses and specific decision scenarios. Application code was not modified as part of the QA work.

## 6. Test Execution Results

| Test group | Passed | Failed |
|---|---:|---:|
| Critical-component tests | 25 | 0 |
| Existing backend tests | 18 | 0 |
| New backend validation and service tests | 11 | 0 |
| New PostgreSQL integration tests | 16 | 0 |
| **Total** | **70** | **0** |

The final execution had no errors or skipped tests.


## 7. Requirements Coverage

The following table summarises the testing coverage against the functional requirements defined in the Week 6 deliverable.

| Requirements | Evidence and coverage |
|---|---|
| **FR-01–FR-04:** Mandatory Field Flagging & Submission Blocking, Standardized Dropdowns & Controlled Lists, Data Validation & Field Formatting Rules, Date of Birth Calendar Picker & Age Validation | Required-field checks, selected invalid dropdown values, contact and ID formats, text-length restrictions, date formats and age boundaries passed. Visual validation and interface behaviour have also passed. |
| **FR-05–FR-06:** SQL Database, Client Overview & Audit Governance UI | Database persistence, retrieval of client details and related records, and overview data retrieval passed. UI filtering and sorting were manually verified. |
| **FR-07:** Weighted Risk Scoring Engine | Weighted-average calculations, decimal flooring, minimum and maximum scores, and risk-tier classification boundaries passed. |
| **FR-08:** Real-Time Calculation (Field Change) | Calculations with unselected fields treated as zero weight and risk evaluation without saving a client passed. Real-time UI updates and the 500 ms response-time criterion were also manually verified. |
| **FR-09–FR-10:** Red-Flag Automatic Override, Risk Tier Action Buttons | PEP and sanctions overrides, risk-tier-based decision enforcement and manual-review completion passed. Override banners and action-button states were manually reviewed and have passed. |
| **FR-11–FR-12:** Existing Client ID Check, Display Results | Duplicate-client prevention, returned scoring-factor contributions, persistence of scoring evidence and repeatability of calculation results passed. |
| **FR-13–FR-15:** Changeable Weight Values, Changeable Risk Values, Keeping Logs | Configuration changes, access permissions, configuration versioning, employee identification, timestamps and preservation of historical assessments passed. |

All 15 functional requirements were addressed within the overall testing scope, with varying levels of automated and manual coverage. The automated test results provide evidence of correct behaviour across the critical scoring engine, backend services and database operations. Detailed verification of individual frontend acceptance criteria is not included in the automated test results.


## 8. Defect Summary

The earlier scoring implementation rounded values instead of flooring them. For example, 2.4999 returned 2.50 instead of 2.49. This has been corrected, and all related tests pass. Previously identified PEP and sanctions override failures also passed retesting.

Frontend testing identified two issues with FR-06 — Client Overview & Audit Governance UI:

| Defect | Description | Status |
|---|---|---|
| Risk-tier sorting | Records were sorted alphabetically instead of by risk level: Low, Medium, High. | Resolved and confirmed through manual testing. |
| Client-ID search | A separate client-ID-only search field was added and resolves the specific client-ID search issue. However, the general search still matches text across unrelated fields. For example, searching for "Bob" can also return a row where "Bob Jones" is the onboarding officer, even when the intended search is for a client name. | Partially resolved. |

Minor differences concerned the Officer ID length restriction (**FR-03**) and the input control for changing weights (**FR-13**). These were reviewed, and the implemented behaviour has been accepted.

Date of Birth Calendar has also been updated so it starts at -18 years. Confirmed and accepted through manual testing.

Manual frontend testing confirmed that the reviewed functionality met the acceptance criteria. No new functional failures were detected in the backend and database tests.


## 9. Risks and Limitations

The tests do not guarantee that the system is flawless. The most important functions have been tested and the results provide evidence that they work as expected (database, backend, critical component and reviewed UI functionality).

**Performance, security and accessibility remain unassessed.**

## 10. Exit Criteria

| Criterion | Assessment |
|---|---|
| All executed automated tests pass | ✓ (70 passed) |
| Previously identified defects are retested | ✓ |
| Core database operations are verified | ✓ for the tested scenarios |
| Frontend receives a manual review | ✓ |
| Remaining limitations receive stakeholder acceptance | Pending review |

## 11. QA Conclusion

The tested version demonstrates correct behavior across the critical calculation component, backend validation and the database scenarios covered. All 70 automated tests passed. The previously identified defects were retested, with the client-ID search issue only partially resolved.

**Both QAs recommend accepting the tested functionality for project completion. Both front-end testing, as well as backend/database testing were satisfactory. Keep in mind that performance, security and accessibility have not been in the scope of testing.**
