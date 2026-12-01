"""Real PostgreSQL tests. Opt in with RUN_DATABASE_TESTS=1 and Docker running.

Creates its own disposable container and a fresh migrated schema per test.
Never reads the project's DATABASE_URL or connects to its existing database.
"""
import os
from pathlib import Path
import secrets
import subprocess
import time
import unittest
from unittest.mock import patch
from uuid import uuid4
from urllib.error import URLError

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo
from fastapi.testclient import TestClient
from onboarding_shared.screening import ScreeningResult

from app.main import app
from app.db.clients import save_client, DuplicateClient
from app.models.client_models import ClientSubmission
from app.models.risk import RiskReviewResponse, RiskFactorResult
from app.passwords import hash_password
from test_client_validation import client_payload


@unittest.skipUnless(os.environ.get("RUN_DATABASE_TESTS") == "1",
                     "Set RUN_DATABASE_TESTS=1 to run isolated PostgreSQL tests")
class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.container = "floppydisk-qa-" + uuid4().hex[:12]
        password = secrets.token_hex(16)
        subprocess.run(["docker", "run", "--detach", "--rm", "--name", cls.container,
                        "--label", "purpose=floppydisk-qa", "--publish", "127.0.0.1::5432",
                        "--env", "POSTGRES_DB=qa_tests", "--env", "POSTGRES_PASSWORD=" + password,
                        "postgres:17"], check=True, capture_output=True, text=True)
        cls.addClassCleanup(cls.stop_container)
        port = subprocess.check_output(["docker", "port", cls.container, "5432/tcp"], text=True).strip().rsplit(":", 1)[1]
        cls.dsn = make_conninfo(host="127.0.0.1", port=port, dbname="qa_tests",
                               user="postgres", password=password, connect_timeout=2)
        for _ in range(60):
            try:
                with psycopg.connect(cls.dsn):
                    break
            except psycopg.OperationalError:
                time.sleep(1)
        else:
            raise RuntimeError("Temporary PostgreSQL did not become ready")

    @classmethod
    def stop_container(cls):
        subprocess.run(["docker", "stop", cls.container], check=True, capture_output=True)

    def setUp(self):
        self.schema = "qa_" + uuid4().hex
        with psycopg.connect(self.dsn) as conn:
            conn.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(self.schema)))
        self.addCleanup(self.drop_schema)
        self.test_dsn = make_conninfo(self.dsn, options="-c search_path=" + self.schema)
        with psycopg.connect(self.test_dsn) as conn:
            for migration in sorted((Path(__file__).resolve().parents[1] / "migrations").glob("*.sql")):
                conn.execute(migration.read_text(encoding="utf-8"))
            for officer_id, admin in (("9999999991", True), ("9999999992", False)):
                conn.execute("INSERT INTO officers (internal_id,name,work_email,is_admin,password_hash) "
                             "VALUES (%s,%s,%s,%s,%s)",
                             (officer_id, "QA Officer", officer_id + "@qa.invalid", admin, hash_password("qa-password")))
        env = patch.dict(os.environ, {"DATABASE_URL": self.test_dsn})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.credentials = {"officerId": "9999999991", "officerPassword": "qa-password"}
        self.officer_auth = (self.credentials["officerId"], self.credentials["officerPassword"])

    def drop_schema(self):
        with psycopg.connect(self.dsn) as conn:
            conn.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(self.schema)))

    def rows(self, query, params=()):
        with psycopg.connect(self.test_dsn) as conn:
            return conn.execute(query, params).fetchall()

    def assessment(self, tier="Low Risk", score=1.25):
        version = self.rows("SELECT max(version_number) FROM weights")[0][0]
        # Different scores expose accidental swapping of profession and income.
        return RiskReviewResponse(score=score, tier=tier, weightVersion=str(version),
            scoringRuleVersion="weighted-risk-v2", screening=ScreeningResult(),
            factors=[RiskFactorResult(label=label, value=value, weight=1, score=i, contribution=i / 5)
                     for i, (label, value) in enumerate((('Country of residence', 'LU'),
                         ('Nationality', 'LU'), ('Tax domicile', 'LU'),
                         ('Professional activity', 'Standard'), ('Annual income', '10k-50k')))])

    def save(self, **changes):
        return save_client(ClientSubmission.model_validate(client_payload(**changes)), self.assessment())

    def update(self, **changes):
        return self.client.post("/api/v1/weights", json={"employee_id": "9999999991",
                                "password": "qa-password", **changes})

    # FR-05 / FR-12 / FR-15: Save all related records and retain assessment evidence.
    def test_saved_records(self):
        client_id = self.save(officerComment="QA evidence")
        row = self.rows("SELECT c.name,c.id_number,c.email,a.final_score,a.decision::text,"
                        "a.weights_version,a.input_snapshot,a.officer_comment FROM clients c "
                        "JOIN risk_assessments a ON a.client_id=c.id WHERE c.id=%s", (client_id,))[0]
        self.assertEqual(row[:3], ("Example Client", "DOC0001", "example@email.com"))
        self.assertEqual((float(row[3]), row[4], row[7]), (1.25, "approved", "QA evidence"))
        self.assertEqual(str(row[5]), row[6]["assessment"]["weightVersion"])
        self.assertNotIn("officerPassword", row[6])
        factors = self.rows("SELECT country_of_residence_risk,nationality_risk,tax_domicile_risk,"
                            "professional_activity_risk,income_risk FROM evaluated_risk_factors")[0]
        self.assertEqual(tuple(map(float, factors)), (0, 1, 2, 3, 4))
        self.assertEqual(self.rows("SELECT count(*) FROM addresses")[0][0], 1)

    # FR-11: A duplicate rolls back the new address as well as the client save.
    def test_duplicate_rollback(self):
        self.save()
        with self.assertRaises(DuplicateClient):
            self.save()
        for table in ("clients", "addresses", "risk_assessments", "evaluated_risk_factors"):
            self.assertEqual(self.rows(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))[0][0], 1)

    # FR-11: The same document number in a different issuing country is allowed.
    def test_different_issuing_country(self):
        self.save()
        self.save(idIssuingCountry="DE")
        self.assertEqual(self.rows("SELECT count(*) FROM clients")[0][0], 2)
        for country, exists in (("LU", True), ("DE", True), ("FR", False)):
            response = self.client.get("/api/v1/clients/check-duplicate",
                                      params={"clientId": "DOC0001", "issuingCountry": country})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"exists": exists})

    # FR-06 / FR-12: API overview and details return the persisted client evidence.
    def test_read_saved_client(self):
        client_id = self.save()
        overview = self.client.get("/api/v1/clients/overview", auth=self.officer_auth)
        self.assertEqual(overview.status_code, 200)
        self.assertEqual(overview.json()[0]["document_number"], "DOC0001")
        details = self.client.get(f"/api/v1/clients/{client_id}/details", auth=self.officer_auth)
        self.assertEqual(details.status_code, 200)
        self.assertEqual(details.json()["profile"]["documentNumber"], "DOC0001")
        self.assertEqual(details.json()["score"], 1.25)
        self.assertEqual([f["score"] for f in details.json()["factors"]], [0, 1, 2, 3, 4])

    # FR-05 / FR-10: Only the decision matching the recalculated tier can be saved.
    def test_decision_rules(self):
        for tier, score, decision in (("Low Risk", 1, "approve"),
                                      ("Medium Risk", 3, "manual_review"),
                                      ("High Risk", 4, "decline")):
            with self.subTest(tier=tier), patch("app.router._evaluate_risk", return_value=self.assessment(tier, score)):
                wrong = "decline" if decision != "decline" else "approve"
                rejected = self.client.post("/api/v1/clients", json=client_payload(clientId=tier, finalDecision=wrong))
                self.assertEqual(rejected.status_code, 409)
                self.assertEqual(self.rows("SELECT count(*) FROM clients WHERE id_number=%s", (tier,))[0][0], 0)
                accepted = self.client.post("/api/v1/clients", json=client_payload(clientId=tier, finalDecision=decision))
                self.assertEqual(accepted.status_code, 201, accepted.text)

    # FR-05: Unknown lookup data must not leave partially saved records.
    def test_unknown_lookup(self):
        with self.assertRaises(ValueError):
            self.save(profession="Not a category")
        self.assertEqual(self.rows("SELECT count(*) FROM clients")[0][0], 0)
        self.assertEqual(self.rows("SELECT count(*) FROM addresses")[0][0], 0)

    # FR-05 / FR-10: Missing screening evidence prevents a non-decline save.
    def test_unresolved_screening(self):
        assessment = self.assessment()
        assessment.screening = ScreeningResult(available=False)
        with patch("app.router._evaluate_risk", return_value=assessment):
            response = self.client.post("/api/v1/clients", json=client_payload())
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.rows("SELECT count(*) FROM clients")[0][0], 0)

    # FR-10 / FR-15: Manual review appends history and cannot be completed twice.
    def test_manual_review_history(self):
        client_id = save_client(ClientSubmission.model_validate(client_payload(finalDecision="manual_review")),
                                self.assessment("Medium Risk", 3))
        payload = {**self.credentials, "finalDecision": "approve", "officerComment": "Reviewed"}
        response = self.client.post(f"/api/v1/clients/{client_id}/decision", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual([r[0] for r in self.rows("SELECT decision::text FROM risk_assessments ORDER BY id")],
                         ["manual_review", "approved"])
        self.assertEqual(self.client.post(f"/api/v1/clients/{client_id}/decision", json=payload).status_code, 409)
        self.assertEqual(self.rows("SELECT count(*) FROM risk_assessments")[0][0], 2)

    # Authentication: real stored hashes accept the test officer and reject a bad password.
    def test_login(self):
        self.assertEqual(self.client.post("/api/v1/officers/login", json=self.credentials).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/officers/login",
                         json={**self.credentials, "officerPassword": "wrong"}).status_code, 401)

    # FR-13 / FR-14 / FR-15: Saving creates history, preserves old values and records its author/time.
    def test_configuration_history(self):
        before = self.client.get("/api/v1/weights/latest").json()
        response = self.update(risk_values={"income_weight": {"10k-50k": 4.25}})
        self.assertEqual(response.status_code, 201, response.text)
        version = response.json()["version"]
        after = self.client.get("/api/v1/weights/latest").json()
        self.assertEqual(after["version"], version)
        self.assertEqual(after["risk_values"]["income_weight"]["10k-50k"], 4.25)
        self.assertEqual(after["weights"], before["weights"])
        self.assertEqual(self.client.get("/api/v1/weights/" + before["version"]).json(), before)
        audit = self.rows("SELECT o.internal_id,w.created_at FROM weights w JOIN officers o "
                          "ON o.id=w.created_by_officer_id WHERE version_number=%s", (int(version),))[0]
        self.assertEqual(audit[0], "9999999991")
        self.assertIsNotNone(audit[1])

    # FR-13: Save all weights and preserve the existing risk-value configuration.
    def test_weight_save(self):
        before = self.client.get("/api/v1/weights/latest").json()
        weights = {key: 1 for key in before["weights"]}
        response = self.update(weights=weights)
        self.assertEqual(response.status_code, 201, response.text)
        after = self.client.get("/api/v1/weights/latest").json()
        self.assertEqual(after["weights"], weights)
        self.assertEqual(after["risk_values"], before["risk_values"])

    # FR-05 / FR-13 / FR-14: Saved settings change real backend calculations; previews do not save clients.
    def test_saved_settings_affect_score(self):
        keys = self.client.get("/api/v1/weights/latest").json()["weights"]
        weights = {key: int(key == "income_weight") for key in keys}
        self.assertEqual(self.update(weights=weights).status_code, 201)
        self.assertEqual(self.update(risk_values={"income_weight": {"10k-50k": 1}}).status_code, 201)
        with patch("app.router.urlopen", side_effect=URLError("isolated test")), \
                patch("app.router.screen_client", return_value=ScreeningResult()):
            first = self.client.post("/api/v1/risk/evaluation", json=client_payload())
            self.assertEqual(first.status_code, 200, first.text)
            self.assertEqual(first.json()["score"], 1)
            saved = self.update(risk_values={"income_weight": {"10k-50k": 4.25}})
            self.assertEqual(saved.status_code, 201)
            second = self.client.post("/api/v1/risk/evaluation", json=client_payload())
            self.assertEqual(second.status_code, 200, second.text)
            self.assertEqual((second.json()["score"], second.json()["tier"]), (4.25, "High Risk"))
            self.assertEqual(second.json()["weightVersion"], saved.json()["version"])
        self.assertEqual(self.rows("SELECT count(*) FROM clients")[0][0], 0)

    # FR-15: Later configuration changes must not rewrite a saved assessment's evidence.
    def test_saved_version_preserved(self):
        client_id = self.save()
        before = self.client.get(f"/api/v1/clients/{client_id}/details", auth=self.officer_auth).json()
        self.assertEqual(self.update(risk_values={"income_weight": {"10k-50k": 5}}).status_code, 201)
        after = self.client.get(f"/api/v1/clients/{client_id}/details", auth=self.officer_auth).json()
        self.assertEqual(after, before)

    # FR-14 / FR-15: An invalid choice rolls back the entire attempted configuration version.
    def test_configuration_rollback(self):
        before = self.rows("SELECT count(*) FROM weights")[0][0]
        response = self.update(risk_values={"income_weight": {"unknown": 2}})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.rows("SELECT count(*) FROM weights")[0][0], before)

    # FR-13 / FR-14: Non-admin officers cannot create configuration versions.
    def test_configuration_permission(self):
        before = self.rows("SELECT count(*) FROM weights")[0][0]
        response = self.update(employee_id="9999999992", risk_values={"income_weight": {"10k-50k": 2}})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.rows("SELECT count(*) FROM weights")[0][0], before)

    # Database integrity: invalid references and out-of-range values are rejected by PostgreSQL itself.
    def test_database_constraints(self):
        for query, error in (("INSERT INTO addresses (street,city,country_code) VALUES ('QA','QA','ZZ')",
                              psycopg.errors.ForeignKeyViolation),
                             ("UPDATE weights SET income_weight=6", psycopg.errors.CheckViolation)):
            with self.subTest(query=query), self.assertRaises(error):
                with psycopg.connect(self.test_dsn) as conn:
                    conn.execute(query)
