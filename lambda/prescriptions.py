"""
Lambda handler: /prescriptions endpoints

GET  /prescriptions?patient_id={id}             — Get patient prescriptions
GET  /prescriptions/{prescription_id}           — Get single prescription
POST /prescriptions                             — Create prescription
POST /prescriptions/{prescription_id}/refill   — Submit refill request
"""
import json
import os
import uuid
from datetime import datetime, timezone, timedelta

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
rx_table = dynamodb.Table(os.environ["PRESCRIPTIONS_TABLE"])
patients_table = dynamodb.Table(os.environ["PATIENTS_TABLE"])


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, default=str),
    }


def get_prescriptions_for_patient(patient_id: str) -> list:
    result = rx_table.query(
        IndexName="patient-index",
        KeyConditionExpression=Key("patient_id").eq(patient_id),
    )
    return result.get("Items", [])


def get_prescription(prescription_id: str) -> dict | None:
    result = rx_table.get_item(Key={"prescription_id": prescription_id})
    return result.get("Item")


def check_refill_eligibility(prescription: dict) -> dict:
    """
    Business rules for refill eligibility:
    - Must have refills_remaining > 0
    - Must not be expired
    - Must not have a pending refill request already
    """
    today = datetime.now(timezone.utc).date()

    refills_remaining = int(prescription.get("refills_remaining", 0))
    if refills_remaining <= 0:
        return {"eligible": False, "reason": "No refills remaining. Provider authorization required."}

    expiry_str = prescription.get("expiry_date", "")
    if expiry_str:
        expiry_date = datetime.fromisoformat(expiry_str).date()
        if today > expiry_date:
            return {"eligible": False, "reason": f"Prescription expired on {expiry_date}. New prescription required."}

    if prescription.get("refill_status") == "pending":
        return {"eligible": False, "reason": "A refill request is already pending for this prescription."}

    if prescription.get("status") != "active":
        return {"eligible": False, "reason": f"Prescription is {prescription.get('status', 'inactive')}."}

    days_supply = int(prescription.get("days_supply", 30))
    next_refill_date = today + timedelta(days=max(0, days_supply - 7))  # allow 7 days early

    return {
        "eligible": True,
        "reason": "Eligible for refill",
        "refills_remaining": refills_remaining,
        "next_refill_date": next_refill_date.isoformat(),
    }


def submit_refill_request(prescription_id: str, body: dict) -> dict:
    prescription = get_prescription(prescription_id)
    if not prescription:
        raise KeyError(f"Prescription {prescription_id} not found")

    eligibility = check_refill_eligibility(prescription)
    if not eligibility["eligible"]:
        return {
            "success": False,
            "prescription_id": prescription_id,
            "eligibility": eligibility,
        }

    now = datetime.now(timezone.utc).isoformat()
    rx_table.update_item(
        Key={"prescription_id": prescription_id},
        UpdateExpression=(
            "SET #refill_status = :rs, "
            "#refill_requested_at = :ra, "
            "#refill_requested_by = :rb, "
            "#pharmacy_name = :pn, "
            "#updated_at = :ua"
        ),
        ExpressionAttributeNames={
            "#refill_status": "refill_status",
            "#refill_requested_at": "refill_requested_at",
            "#refill_requested_by": "refill_requested_by",
            "#pharmacy_name": "pharmacy_name",
            "#updated_at": "updated_at",
        },
        ExpressionAttributeValues={
            ":rs": "pending",
            ":ra": now,
            ":rb": body.get("requested_by", "patient"),
            ":pn": body.get("pharmacy_name", prescription.get("pharmacy_name", "")),
            ":ua": now,
        },
    )

    return {
        "success": True,
        "prescription_id": prescription_id,
        "medication_name": prescription.get("medication_name"),
        "refill_status": "pending",
        "refills_remaining_after": int(prescription.get("refills_remaining", 1)) - 1,
        "pharmacy_name": body.get("pharmacy_name", prescription.get("pharmacy_name", "")),
        "requested_at": now,
        "eligibility": eligibility,
    }


def handler(event, context):
    method = event.get("httpMethod", "GET")
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}
    resource = event.get("resource", "")

    prescription_id = path_params.get("prescription_id")
    is_refill_endpoint = resource.endswith("/refill")

    try:
        # ── POST /prescriptions/{id}/refill ───────────────────────────────────
        if method == "POST" and prescription_id and is_refill_endpoint:
            body = json.loads(event.get("body") or "{}")
            result = submit_refill_request(prescription_id, body)
            status_code = 200 if result["success"] else 422
            return _response(status_code, result)

        # ── GET /prescriptions?patient_id=... ─────────────────────────────────
        if method == "GET" and not prescription_id:
            patient_id = query_params.get("patient_id")
            if not patient_id:
                return _response(400, {"error": "patient_id query parameter required"})
            rxs = get_prescriptions_for_patient(patient_id)
            active = [r for r in rxs if r.get("status") == "active"]
            return _response(200, {
                "prescriptions": rxs,
                "active_count": len(active),
                "total_count": len(rxs),
            })

        # ── GET /prescriptions/{id} ───────────────────────────────────────────
        if method == "GET" and prescription_id:
            rx = get_prescription(prescription_id)
            if not rx:
                return _response(404, {"error": "Prescription not found"})
            eligibility = check_refill_eligibility(rx)
            return _response(200, {**rx, "refill_eligibility": eligibility})

        # ── POST /prescriptions ───────────────────────────────────────────────
        if method == "POST" and not prescription_id:
            body = json.loads(event.get("body") or "{}")
            required = ["patient_id", "medication_name", "dosage", "frequency", "days_supply", "prescribing_provider_id"]
            missing = [f for f in required if f not in body]
            if missing:
                return _response(400, {"error": f"Missing fields: {missing}"})

            rx_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc).isoformat()
            expiry = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()

            item = {
                "prescription_id": rx_id,
                "patient_id": body["patient_id"],
                "medication_name": body["medication_name"],
                "dosage": body["dosage"],
                "frequency": body["frequency"],
                "days_supply": int(body["days_supply"]),
                "refills_remaining": int(body.get("refills_remaining", 3)),
                "prescribing_provider_id": body["prescribing_provider_id"],
                "pharmacy_name": body.get("pharmacy_name", ""),
                "instructions": body.get("instructions", ""),
                "expiry_date": body.get("expiry_date", expiry),
                "refill_status": "none",
                "status": "active",
                "created_at": now,
                "updated_at": now,
            }
            rx_table.put_item(Item=item)
            return _response(201, item)

        return _response(405, {"error": f"Method {method} not allowed"})

    except ValueError as e:
        return _response(400, {"error": str(e)})
    except KeyError as e:
        return _response(404, {"error": str(e)})
    except Exception as e:
        print(f"Unhandled error: {e}")
        return _response(500, {"error": "Internal server error"})
