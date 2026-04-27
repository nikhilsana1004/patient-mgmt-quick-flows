#!/usr/bin/env python3
"""
Seed DynamoDB tables with sample clinic data for testing the Quick Flows POC.

Usage:
    python scripts/seed_data.py

Requires:
    AWS credentials configured (aws configure)
    Tables already deployed (cdk deploy --all)
"""
import boto3
import uuid
from datetime import datetime, timezone, timedelta

dynamodb = boto3.resource("dynamodb")

PATIENTS_TABLE = "patients"
APPOINTMENTS_TABLE = "appointments"
PRESCRIPTIONS_TABLE = "prescriptions"
PROVIDERS_TABLE = "providers"

NOW = datetime.now(timezone.utc).isoformat()
TOMORROW = (datetime.now(timezone.utc) + timedelta(days=1)).strftime("%Y-%m-%d")
NEXT_WEEK = (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")

PROVIDERS = [
    {
        "provider_id": "provider-001",
        "first_name": "Sarah",
        "last_name": "Chen",
        "specialty": "Internal Medicine",
        "email": "dr.chen@clinic.example.com",
        "phone": "555-0201",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "provider_id": "provider-002",
        "first_name": "Marcus",
        "last_name": "Rivera",
        "specialty": "Family Medicine",
        "email": "dr.rivera@clinic.example.com",
        "phone": "555-0202",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "provider_id": "provider-003",
        "first_name": "Aisha",
        "last_name": "Patel",
        "specialty": "Pediatrics",
        "email": "dr.patel@clinic.example.com",
        "phone": "555-0203",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
]

PATIENT_1_ID = str(uuid.uuid4())
PATIENT_2_ID = str(uuid.uuid4())
PATIENT_3_ID = str(uuid.uuid4())

PATIENTS = [
    {
        "patient_id": PATIENT_1_ID,
        "first_name": "Jane",
        "last_name": "Smith",
        "email": "jane.smith@example.com",
        "date_of_birth": "1985-03-22",
        "phone": "555-0101",
        "address": "42 Maple St, Boston MA 02101",
        "insurance_provider": "Blue Cross Blue Shield",
        "insurance_id": "BCBS-987654",
        "emergency_contact_name": "John Smith",
        "emergency_contact_phone": "555-0102",
        "allergies": ["Penicillin"],
        "medical_conditions": ["Hypertension"],
        "preferred_provider_id": "provider-001",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "patient_id": PATIENT_2_ID,
        "first_name": "Robert",
        "last_name": "Johnson",
        "email": "robert.johnson@example.com",
        "date_of_birth": "1972-11-08",
        "phone": "555-0103",
        "address": "15 Oak Ave, Cambridge MA 02139",
        "insurance_provider": "Aetna",
        "insurance_id": "AET-112233",
        "emergency_contact_name": "Lisa Johnson",
        "emergency_contact_phone": "555-0104",
        "allergies": [],
        "medical_conditions": ["Type 2 Diabetes", "High Cholesterol"],
        "preferred_provider_id": "provider-002",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "patient_id": PATIENT_3_ID,
        "first_name": "Maya",
        "last_name": "Thompson",
        "email": "maya.thompson@example.com",
        "date_of_birth": "1995-07-14",
        "phone": "555-0105",
        "address": "8 Elm Street, Somerville MA 02143",
        "insurance_provider": "UnitedHealth",
        "insurance_id": "UHC-445566",
        "emergency_contact_name": "David Thompson",
        "emergency_contact_phone": "555-0106",
        "allergies": ["Sulfa drugs", "Latex"],
        "medical_conditions": [],
        "preferred_provider_id": "provider-001",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
]

APPT_1_ID = str(uuid.uuid4())
APPT_2_ID = str(uuid.uuid4())
APPT_3_ID = str(uuid.uuid4())

APPOINTMENTS = [
    {
        "appointment_id": APPT_1_ID,
        "patient_id": PATIENT_1_ID,
        "provider_id": "provider-001",
        "appointment_date": TOMORROW,
        "appointment_time": "10:00",
        "reason": "Annual physical exam",
        "appointment_type": "in-person",
        "duration_minutes": 60,
        "status": "scheduled",
        "notes": "",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "appointment_id": APPT_2_ID,
        "patient_id": PATIENT_2_ID,
        "provider_id": "provider-002",
        "appointment_date": TOMORROW,
        "appointment_time": "14:00",
        "reason": "Diabetes follow-up",
        "appointment_type": "in-person",
        "duration_minutes": 30,
        "status": "scheduled",
        "notes": "",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "appointment_id": APPT_3_ID,
        "patient_id": PATIENT_3_ID,
        "provider_id": "provider-001",
        "appointment_date": NEXT_WEEK,
        "appointment_time": "09:00",
        "reason": "Allergy consultation",
        "appointment_type": "telehealth",
        "duration_minutes": 30,
        "status": "scheduled",
        "notes": "",
        "created_at": NOW,
        "updated_at": NOW,
    },
]

EXPIRY_1_YEAR = (datetime.now(timezone.utc) + timedelta(days=365)).isoformat()
EXPIRY_PAST = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

PRESCRIPTIONS = [
    {
        "prescription_id": str(uuid.uuid4()),
        "patient_id": PATIENT_1_ID,
        "medication_name": "Lisinopril",
        "dosage": "10mg",
        "frequency": "Once daily",
        "days_supply": 30,
        "refills_remaining": 5,
        "prescribing_provider_id": "provider-001",
        "pharmacy_name": "CVS Pharmacy — 123 Main St",
        "instructions": "Take in the morning with water. Avoid potassium supplements.",
        "expiry_date": EXPIRY_1_YEAR,
        "refill_status": "none",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "prescription_id": str(uuid.uuid4()),
        "patient_id": PATIENT_2_ID,
        "medication_name": "Metformin",
        "dosage": "500mg",
        "frequency": "Twice daily with meals",
        "days_supply": 30,
        "refills_remaining": 3,
        "prescribing_provider_id": "provider-002",
        "pharmacy_name": "Walgreens — 456 Oak Ave",
        "instructions": "Take with food to reduce stomach upset.",
        "expiry_date": EXPIRY_1_YEAR,
        "refill_status": "none",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    {
        "prescription_id": str(uuid.uuid4()),
        "patient_id": PATIENT_2_ID,
        "medication_name": "Atorvastatin",
        "dosage": "20mg",
        "frequency": "Once daily at bedtime",
        "days_supply": 30,
        "refills_remaining": 0,
        "prescribing_provider_id": "provider-002",
        "pharmacy_name": "Walgreens — 456 Oak Ave",
        "instructions": "Take at night. Report any muscle pain.",
        "expiry_date": EXPIRY_1_YEAR,
        "refill_status": "none",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
    # Expired prescription — tests ineligibility path
    {
        "prescription_id": str(uuid.uuid4()),
        "patient_id": PATIENT_1_ID,
        "medication_name": "Amoxicillin",
        "dosage": "500mg",
        "frequency": "Three times daily",
        "days_supply": 10,
        "refills_remaining": 1,
        "prescribing_provider_id": "provider-001",
        "pharmacy_name": "CVS Pharmacy — 123 Main St",
        "instructions": "Complete the full course.",
        "expiry_date": EXPIRY_PAST,
        "refill_status": "none",
        "status": "active",
        "created_at": NOW,
        "updated_at": NOW,
    },
]


def seed_table(table_name: str, items: list, id_field: str):
    table = dynamodb.Table(table_name)
    count = 0
    for item in items:
        table.put_item(Item=item)
        count += 1
    print(f"  ✓ {table_name}: {count} items seeded")


def main():
    print("\n🌱 Seeding DynamoDB tables for Patient Management POC\n")

    print("Providers:")
    seed_table(PROVIDERS_TABLE, PROVIDERS, "provider_id")

    print("Patients:")
    seed_table(PATIENTS_TABLE, PATIENTS, "patient_id")

    print("Appointments:")
    seed_table(APPOINTMENTS_TABLE, APPOINTMENTS, "appointment_id")

    print("Prescriptions:")
    seed_table(PRESCRIPTIONS_TABLE, PRESCRIPTIONS, "prescription_id")

    print("\n✅ Seeding complete!\n")
    print("Test credentials for Quick Flows:")
    print(f"  Patient 1 email : jane.smith@example.com  (ID: {PATIENT_1_ID})")
    print(f"  Patient 2 email : robert.johnson@example.com  (ID: {PATIENT_2_ID})")
    print(f"  Patient 3 email : maya.thompson@example.com  (ID: {PATIENT_3_ID})")
    print(f"  Provider IDs    : provider-001, provider-002, provider-003")
    print(f"  Appointment IDs : {APPT_1_ID[:8]}... (Jane, tomorrow 10am)")
    print(f"                    {APPT_2_ID[:8]}... (Robert, tomorrow 2pm)")
    print(f"                    {APPT_3_ID[:8]}... (Maya, next week 9am)")
    print()


if __name__ == "__main__":
    main()
