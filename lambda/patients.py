"""
Lambda handler: /patients endpoints

GET  /patients?email={email}     — Check if patient exists (used by intake flow)
GET  /patients/{patient_id}      — Get patient record
POST /patients                   — Create new patient
PUT  /patients/{patient_id}      — Update patient record
"""
import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["PATIENTS_TABLE"])


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }


def get_patient_by_email(email: str) -> dict | None:
    result = table.query(
        IndexName="email-index",
        KeyConditionExpression=Key("email").eq(email),
        Limit=1,
    )
    items = result.get("Items", [])
    return items[0] if items else None


def get_patient_by_id(patient_id: str) -> dict | None:
    result = table.get_item(Key={"patient_id": patient_id})
    return result.get("Item")


def create_patient(body: dict) -> dict:
    required = ["first_name", "last_name", "email", "date_of_birth", "phone"]
    missing = [f for f in required if f not in body]
    if missing:
        raise ValueError(f"Missing required fields: {missing}")

    patient_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    item = {
        "patient_id": patient_id,
        "first_name": body["first_name"],
        "last_name": body["last_name"],
        "email": body["email"],
        "date_of_birth": body["date_of_birth"],
        "phone": body["phone"],
        "address": body.get("address", ""),
        "insurance_provider": body.get("insurance_provider", ""),
        "insurance_id": body.get("insurance_id", ""),
        "emergency_contact_name": body.get("emergency_contact_name", ""),
        "emergency_contact_phone": body.get("emergency_contact_phone", ""),
        "allergies": body.get("allergies", []),
        "medical_conditions": body.get("medical_conditions", []),
        "preferred_provider_id": body.get("preferred_provider_id", ""),
        "status": "active",
        "created_at": now,
        "updated_at": now,
    }
    table.put_item(Item=item)
    return item


def update_patient(patient_id: str, body: dict) -> dict:
    patient = get_patient_by_id(patient_id)
    if not patient:
        raise KeyError(f"Patient {patient_id} not found")

    updatable = [
        "phone", "address", "insurance_provider", "insurance_id",
        "emergency_contact_name", "emergency_contact_phone",
        "allergies", "medical_conditions", "preferred_provider_id", "status",
    ]
    updates = {k: body[k] for k in updatable if k in body}
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in updates)
    names = {f"#{k}": k for k in updates}
    values = {f":{k}": v for k, v in updates.items()}

    table.update_item(
        Key={"patient_id": patient_id},
        UpdateExpression=expr,
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )
    return {**patient, **updates}


def handler(event, context):
    method = event.get("httpMethod", "GET")
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}
    patient_id = path_params.get("patient_id")

    try:
        # ── GET /patients?email=... ──────────────────────────────────────────
        if method == "GET" and not patient_id:
            email = query_params.get("email")
            if not email:
                return _response(400, {"error": "email query parameter required"})
            patient = get_patient_by_email(email)
            if patient:
                return _response(200, {"exists": True, "patient": patient})
            return _response(200, {"exists": False, "patient": None})

        # ── GET /patients/{patient_id} ───────────────────────────────────────
        if method == "GET" and patient_id:
            patient = get_patient_by_id(patient_id)
            if not patient:
                return _response(404, {"error": "Patient not found"})
            return _response(200, patient)

        # ── POST /patients ───────────────────────────────────────────────────
        if method == "POST":
            body = json.loads(event.get("body") or "{}")
            # Prevent duplicate registration
            existing = get_patient_by_email(body.get("email", ""))
            if existing:
                return _response(409, {
                    "error": "Patient with this email already exists",
                    "patient_id": existing["patient_id"],
                })
            patient = create_patient(body)
            return _response(201, patient)

        # ── PUT /patients/{patient_id} ───────────────────────────────────────
        if method == "PUT" and patient_id:
            body = json.loads(event.get("body") or "{}")
            patient = update_patient(patient_id, body)
            return _response(200, patient)

        return _response(405, {"error": f"Method {method} not allowed"})

    except ValueError as e:
        return _response(400, {"error": str(e)})
    except KeyError as e:
        return _response(404, {"error": str(e)})
    except Exception as e:
        print(f"Unhandled error: {e}")
        return _response(500, {"error": "Internal server error"})
