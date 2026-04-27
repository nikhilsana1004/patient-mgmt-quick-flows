"""
Lambda handler: /appointments endpoints

GET  /appointments?patient_id={id}           — Get patient appointments
GET  /appointments/{appointment_id}          — Get single appointment
POST /appointments                           — Book appointment
PUT  /appointments/{appointment_id}          — Update appointment (reschedule/cancel)
POST /appointments/{appointment_id}/notes   — Save post-visit clinical notes
"""
import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
appts_table = dynamodb.Table(os.environ["APPOINTMENTS_TABLE"])
patients_table = dynamodb.Table(os.environ["PATIENTS_TABLE"])


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, default=str),
    }


def get_appointments_for_patient(patient_id: str) -> list:
    result = appts_table.query(
        IndexName="patient-index",
        KeyConditionExpression=Key("patient_id").eq(patient_id),
    )
    return result.get("Items", [])


def get_appointment(appointment_id: str) -> dict | None:
    result = appts_table.get_item(Key={"appointment_id": appointment_id})
    return result.get("Item")


def book_appointment(body: dict) -> dict:
    required = ["patient_id", "provider_id", "appointment_date", "appointment_time", "reason"]
    missing = [f for f in required if f not in body]
    if missing:
        raise ValueError(f"Missing required fields: {missing}")

    # Verify patient exists
    patient = patients_table.get_item(Key={"patient_id": body["patient_id"]}).get("Item")
    if not patient:
        raise KeyError(f"Patient {body['patient_id']} not found")

    appointment_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    item = {
        "appointment_id": appointment_id,
        "patient_id": body["patient_id"],
        "provider_id": body["provider_id"],
        "appointment_date": body["appointment_date"],      # ISO date: 2026-05-01
        "appointment_time": body["appointment_time"],      # HH:MM: 14:30
        "reason": body["reason"],
        "appointment_type": body.get("appointment_type", "in-person"),
        "duration_minutes": int(body.get("duration_minutes", 30)),
        "notes": "",
        "status": "scheduled",
        "created_at": now,
        "updated_at": now,
    }
    appts_table.put_item(Item=item)
    return item


def update_appointment(appointment_id: str, body: dict) -> dict:
    appt = get_appointment(appointment_id)
    if not appt:
        raise KeyError(f"Appointment {appointment_id} not found")

    updatable = ["appointment_date", "appointment_time", "reason", "status", "notes"]
    updates = {k: body[k] for k in updatable if k in body}
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in updates)
    appts_table.update_item(
        Key={"appointment_id": appointment_id},
        UpdateExpression=expr,
        ExpressionAttributeNames={f"#{k}": k for k in updates},
        ExpressionAttributeValues={f":{k}": v for k, v in updates.items()},
    )
    return {**appt, **updates}


def save_notes(appointment_id: str, body: dict) -> dict:
    appt = get_appointment(appointment_id)
    if not appt:
        raise KeyError(f"Appointment {appointment_id} not found")

    required_note_fields = ["chief_complaint", "assessment", "plan"]
    missing = [f for f in required_note_fields if f not in body]
    if missing:
        raise ValueError(f"Missing note fields: {missing}")

    now = datetime.now(timezone.utc).isoformat()
    clinical_notes = {
        "chief_complaint": body["chief_complaint"],
        "history_present_illness": body.get("history_present_illness", ""),
        "vital_signs": body.get("vital_signs", {}),
        "physical_exam": body.get("physical_exam", ""),
        "assessment": body["assessment"],
        "plan": body["plan"],
        "follow_up": body.get("follow_up", ""),
        "recorded_by": body.get("recorded_by", ""),
        "recorded_at": now,
    }

    appts_table.update_item(
        Key={"appointment_id": appointment_id},
        UpdateExpression="SET #notes = :notes, #status = :status, #updated_at = :updated_at",
        ExpressionAttributeNames={
            "#notes": "clinical_notes",
            "#status": "status",
            "#updated_at": "updated_at",
        },
        ExpressionAttributeValues={
            ":notes": clinical_notes,
            ":status": "completed",
            ":updated_at": now,
        },
    )
    return {**appt, "clinical_notes": clinical_notes, "status": "completed"}


def handler(event, context):
    method = event.get("httpMethod", "GET")
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}
    resource = event.get("resource", "")

    appointment_id = path_params.get("appointment_id")
    is_notes_endpoint = resource.endswith("/notes")

    try:
        # ── POST /appointments/{id}/notes ────────────────────────────────────
        if method == "POST" and appointment_id and is_notes_endpoint:
            body = json.loads(event.get("body") or "{}")
            result = save_notes(appointment_id, body)
            return _response(200, result)

        # ── GET /appointments?patient_id=... ─────────────────────────────────
        if method == "GET" and not appointment_id:
            patient_id = query_params.get("patient_id")
            if not patient_id:
                return _response(400, {"error": "patient_id query parameter required"})
            appts = get_appointments_for_patient(patient_id)
            return _response(200, {"appointments": appts, "count": len(appts)})

        # ── GET /appointments/{id} ────────────────────────────────────────────
        if method == "GET" and appointment_id:
            appt = get_appointment(appointment_id)
            if not appt:
                return _response(404, {"error": "Appointment not found"})
            return _response(200, appt)

        # ── POST /appointments ────────────────────────────────────────────────
        if method == "POST" and not appointment_id:
            body = json.loads(event.get("body") or "{}")
            appt = book_appointment(body)
            return _response(201, appt)

        # ── PUT /appointments/{id} ────────────────────────────────────────────
        if method == "PUT" and appointment_id:
            body = json.loads(event.get("body") or "{}")
            appt = update_appointment(appointment_id, body)
            return _response(200, appt)

        return _response(405, {"error": f"Method {method} not allowed"})

    except ValueError as e:
        return _response(400, {"error": str(e)})
    except KeyError as e:
        return _response(404, {"error": str(e)})
    except Exception as e:
        print(f"Unhandled error: {e}")
        return _response(500, {"error": "Internal server error"})
