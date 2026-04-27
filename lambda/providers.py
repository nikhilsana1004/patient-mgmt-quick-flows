"""
Lambda handler: /providers endpoints

GET /providers/{provider_id}/availability?date={YYYY-MM-DD}
    Returns open appointment slots for a provider on a given date.
"""
import json
import os
from datetime import datetime, timezone, timedelta

import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
appts_table = dynamodb.Table(os.environ["APPOINTMENTS_TABLE"])

# Clinic hours: 9am–5pm, 30-minute slots
CLINIC_START_HOUR = 9
CLINIC_END_HOUR = 17
SLOT_DURATION_MINUTES = 30


def _response(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
        "body": json.dumps(body, default=str),
    }


def generate_slots(date_str: str) -> list[str]:
    """Generate all possible HH:MM time slots for a clinic day."""
    slots = []
    t = datetime.strptime(date_str, "%Y-%m-%d").replace(hour=CLINIC_START_HOUR, minute=0)
    end = t.replace(hour=CLINIC_END_HOUR, minute=0)
    while t < end:
        slots.append(t.strftime("%H:%M"))
        t += timedelta(minutes=SLOT_DURATION_MINUTES)
    return slots


def get_booked_slots(provider_id: str, date_str: str) -> set[str]:
    """Return set of HH:MM times already booked for this provider on this date."""
    result = appts_table.query(
        IndexName="provider-date-index",
        KeyConditionExpression=(
            Key("provider_id").eq(provider_id) & Key("appointment_date").eq(date_str)
        ),
    )
    booked = set()
    for item in result.get("Items", []):
        if item.get("status") not in ("cancelled",):
            booked.add(item["appointment_time"])
    return booked


def handler(event, context):
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}
    provider_id = path_params.get("provider_id")

    if not provider_id:
        return _response(400, {"error": "provider_id path parameter required"})

    date_str = query_params.get("date")
    if not date_str:
        # Default to tomorrow
        date_str = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")

    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return _response(400, {"error": "date must be in YYYY-MM-DD format"})

    try:
        all_slots = generate_slots(date_str)
        booked_slots = get_booked_slots(provider_id, date_str)
        available_slots = [s for s in all_slots if s not in booked_slots]

        return _response(200, {
            "provider_id": provider_id,
            "date": date_str,
            "available_slots": available_slots,
            "booked_slots": sorted(booked_slots),
            "total_slots": len(all_slots),
            "available_count": len(available_slots),
        })
    except Exception as e:
        print(f"Unhandled error: {e}")
        return _response(500, {"error": "Internal server error"})
