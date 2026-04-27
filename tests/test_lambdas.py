"""
Unit tests for Lambda handlers.
Uses moto to mock AWS services — no real AWS calls made.

Run: pytest tests/ -v
"""
import json
import os
import pytest
import boto3
from moto import mock_dynamodb
from unittest.mock import patch

# Set env vars before importing handlers
os.environ["PATIENTS_TABLE"] = "patients"
os.environ["APPOINTMENTS_TABLE"] = "appointments"
os.environ["PRESCRIPTIONS_TABLE"] = "prescriptions"
os.environ["DOCUMENTS_BUCKET"] = "test-bucket"
os.environ["CLINIC_EMAIL"] = "clinic@test.com"
os.environ["AWS_DEFAULT_REGION"] = "us-east-1"


def _make_table(dynamodb, table_name: str, pk: str, gsis: list = None):
    params = {
        "TableName": table_name,
        "KeySchema": [{"AttributeName": pk, "KeyType": "HASH"}],
        "AttributeDefinitions": [{"AttributeName": pk, "AttributeType": "S"}],
        "BillingMode": "PAY_PER_REQUEST",
    }
    if gsis:
        params["GlobalSecondaryIndexes"] = gsis
        for gsi in gsis:
            for key in gsi["KeySchema"]:
                attr_name = key["AttributeName"]
                if attr_name != pk and not any(
                    a["AttributeName"] == attr_name for a in params["AttributeDefinitions"]
                ):
                    params["AttributeDefinitions"].append(
                        {"AttributeName": attr_name, "AttributeType": "S"}
                    )
    return dynamodb.create_table(**params)


# ── Patient handler tests ─────────────────────────────────────────────────────

@mock_dynamodb
class TestPatientHandler:
    def setup_method(self):
        import importlib
        import sys
        # Re-import with fresh mock
        if "patients" in sys.modules:
            del sys.modules["patients"]
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        _make_table(
            dynamodb, "patients", "patient_id",
            gsis=[{
                "IndexName": "email-index",
                "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }]
        )

    def _event(self, method, path_params=None, query_params=None, body=None):
        return {
            "httpMethod": method,
            "pathParameters": path_params or {},
            "queryStringParameters": query_params or {},
            "body": json.dumps(body) if body else None,
            "resource": "/patients",
        }

    def test_check_patient_not_found(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from patients import handler
        event = self._event("GET", query_params={"email": "unknown@example.com"})
        resp = handler(event, {})
        assert resp["statusCode"] == 200
        body = json.loads(resp["body"])
        assert body["exists"] is False

    def test_create_patient_success(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from patients import handler
        payload = {
            "first_name": "Alice",
            "last_name": "Walker",
            "email": "alice@test.com",
            "date_of_birth": "1990-05-10",
            "phone": "555-1234",
        }
        event = self._event("POST", body=payload)
        resp = handler(event, {})
        assert resp["statusCode"] == 201
        body = json.loads(resp["body"])
        assert body["email"] == "alice@test.com"
        assert "patient_id" in body

    def test_create_patient_duplicate(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from patients import handler
        payload = {
            "first_name": "Alice",
            "last_name": "Walker",
            "email": "alice@test.com",
            "date_of_birth": "1990-05-10",
            "phone": "555-1234",
        }
        event = self._event("POST", body=payload)
        handler(event, {})  # first create
        resp = handler(event, {})  # duplicate
        assert resp["statusCode"] == 409

    def test_create_patient_missing_fields(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from patients import handler
        event = self._event("POST", body={"first_name": "Incomplete"})
        resp = handler(event, {})
        assert resp["statusCode"] == 400

    def test_check_patient_missing_email_param(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from patients import handler
        event = self._event("GET")
        resp = handler(event, {})
        assert resp["statusCode"] == 400


# ── Prescription handler tests ────────────────────────────────────────────────

@mock_dynamodb
class TestRefillEligibility:
    def setup_method(self):
        dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
        _make_table(
            dynamodb, "prescriptions", "prescription_id",
            gsis=[{
                "IndexName": "patient-index",
                "KeySchema": [{"AttributeName": "patient_id", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }]
        )
        _make_table(dynamodb, "patients", "patient_id",
            gsis=[{
                "IndexName": "email-index",
                "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }]
        )

    def test_eligible_refill(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from prescriptions import check_refill_eligibility
        from datetime import datetime, timezone, timedelta
        rx = {
            "prescription_id": "rx-001",
            "refills_remaining": 3,
            "expiry_date": (datetime.now(timezone.utc) + timedelta(days=300)).isoformat(),
            "refill_status": "none",
            "status": "active",
        }
        result = check_refill_eligibility(rx)
        assert result["eligible"] is True

    def test_no_refills_remaining(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from prescriptions import check_refill_eligibility
        from datetime import datetime, timezone, timedelta
        rx = {
            "prescription_id": "rx-002",
            "refills_remaining": 0,
            "expiry_date": (datetime.now(timezone.utc) + timedelta(days=300)).isoformat(),
            "refill_status": "none",
            "status": "active",
        }
        result = check_refill_eligibility(rx)
        assert result["eligible"] is False
        assert "No refills remaining" in result["reason"]

    def test_expired_prescription(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from prescriptions import check_refill_eligibility
        from datetime import datetime, timezone, timedelta
        rx = {
            "prescription_id": "rx-003",
            "refills_remaining": 2,
            "expiry_date": (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(),
            "refill_status": "none",
            "status": "active",
        }
        result = check_refill_eligibility(rx)
        assert result["eligible"] is False
        assert "expired" in result["reason"].lower()

    def test_pending_refill(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lambda"))
        from prescriptions import check_refill_eligibility
        from datetime import datetime, timezone, timedelta
        rx = {
            "prescription_id": "rx-004",
            "refills_remaining": 2,
            "expiry_date": (datetime.now(timezone.utc) + timedelta(days=300)).isoformat(),
            "refill_status": "pending",
            "status": "active",
        }
        result = check_refill_eligibility(rx)
        assert result["eligible"] is False
        assert "pending" in result["reason"].lower()
