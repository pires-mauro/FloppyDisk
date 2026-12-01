"""Client acceptance checks using the real backend request models."""
import unittest
from datetime import date, timedelta

from pydantic import ValidationError

from app.models.client_models import CLIENT_DETAILS_EXAMPLE, ClientSubmission


def client_payload(**changes):
    return {**CLIENT_DETAILS_EXAMPLE, "officerId": "9999999991",
            "officerPassword": "qa-password", "finalDecision": "approve", **changes}


class ClientValidationTests(unittest.TestCase):
    # FR-01: Required client and officer fields cannot be omitted.
    def test_required_fields(self):
        for field in client_payload():
            with self.subTest(field=field):
                payload = client_payload()
                del payload[field]
                with self.assertRaises(ValidationError):
                    ClientSubmission.model_validate(payload)

    # FR-03: Accept the limits and reject text one character too long.
    def test_text_limits(self):
        for field, limit in (("clientName", 100), ("clientId", 100), ("officerComment", 500)):
            with self.subTest(field=field):
                ClientSubmission.model_validate(client_payload(**{field: "x" * limit}))
                with self.assertRaises(ValidationError):
                    ClientSubmission.model_validate(client_payload(**{field: "x" * (limit + 1)}))

    # FR-03: Reject blank names, malformed contacts and invalid officer IDs.
    def test_invalid_formats(self):
        cases = {"clientName": ["", "  "], "clientId": ["", "  "],
                 "officerId": ["123456789", "12345678901", "abcdefghij"],
                 "email": ["invalid", "a@b", "a b@example.com"],
                 "phoneNumber": ["12345678", "1234567890", "12345678a"],
                 "dialPrefix": ["352", "+0", "+1234"]}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValidationError):
                        ClientSubmission.model_validate(client_payload(**{field: value}))

    # FR-04: Exactly 18 is accepted; one day too young and future dates fail.
    def test_age_boundaries(self):
        today = date.today()
        try:
            birthday = today.replace(year=today.year - 18)
        except ValueError:  # February 29 in a non-leap birth year.
            birthday = date(today.year - 18, 2, 28)
        ClientSubmission.model_validate(client_payload(dateOfBirth=birthday.isoformat()))
        for birth in (birthday + timedelta(days=1), today + timedelta(days=1)):
            with self.subTest(birth=birth):
                with self.assertRaises(ValidationError):
                    ClientSubmission.model_validate(client_payload(dateOfBirth=birth.isoformat()))

    # FR-04: Both UI and ISO date formats represent the same date.
    def test_date_formats(self):
        for value in ("01-01-1990", "1990-01-01"):
            with self.subTest(value=value):
                self.assertEqual(ClientSubmission.model_validate(
                    client_payload(dateOfBirth=value)).dateOfBirth, date(1990, 1, 1))

    # FR-02 / FR-10: Reject unsupported marital statuses and decision names.
    def test_invalid_choices(self):
        for field, value in (("maritalStatus", "Unknown"), ("finalDecision", "pending")):
            with self.subTest(field=field):
                with self.assertRaises(ValidationError):
                    ClientSubmission.model_validate(client_payload(**{field: value}))
