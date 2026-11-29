"""Backend service contract checks; outbound HTTP is simulated, not contacted."""
import io
import json
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import URLError, HTTPError

from fastapi import HTTPException
from app.router import _call_risk_service, RiskServiceUnavailable


class BackendServiceTests(unittest.TestCase):
    # FR-07: A service outage uses the same flooring rule and marks the fallback.
    def test_fallback_score(self):
        with patch("app.router.urlopen", side_effect=URLError("test outage")):
            result, preliminary = _call_risk_service({"a": 1}, {"a": 2.4999})
        self.assertEqual((result.score, result.tier, preliminary), (2.49, "Low Risk", True))

    # FR-09: Falling back must preserve the red-flag override.
    def test_fallback_override(self):
        with patch("app.router.urlopen", side_effect=TimeoutError):
            result, preliminary = _call_risk_service({"a": 1}, {"a": 0}, pep_confirmed=True)
        self.assertEqual(result.tier, "High Risk")
        self.assertTrue(preliminary)

    # Reliability: callers forbidding fallback must receive an unavailable error.
    def test_fallback_disabled(self):
        with patch("app.router.urlopen", side_effect=URLError("test outage")):
            with self.assertRaises(RiskServiceUnavailable):
                _call_risk_service({"a": 1}, {"a": 1}, allow_cached_fallback=False)

    # FR-12: Invalid JSON and missing contributions cannot become valid assessments.
    def test_invalid_service_response(self):
        for payload in (b"not json", json.dumps({"score": 1, "tier": "Low Risk",
                         "contributions": {}, "scoringRuleVersion": "test"}).encode()):
            with self.subTest(payload=payload):
                response = MagicMock()
                response.__enter__.return_value.read.return_value = payload
                with patch("app.router.urlopen", return_value=response):
                    with self.assertRaises(HTTPException) as error:
                        _call_risk_service({"a": 1}, {"a": 1})
                self.assertEqual(error.exception.status_code, 502)

    # Reliability: a rejected service request is not hidden by fallback scoring.
    def test_service_rejection(self):
        with patch("app.router.urlopen", side_effect=HTTPError(
                "http://test.invalid", 422, "invalid input", {}, io.BytesIO())):
            with self.assertRaises(HTTPException) as error:
                _call_risk_service({"a": 1}, {"a": 1})
        self.assertEqual(error.exception.status_code, 502)
