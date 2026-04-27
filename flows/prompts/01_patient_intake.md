# Flow 1: Patient Intake & Registration

## Purpose
Automates new patient onboarding at the clinic. Checks for duplicate records,
creates the patient in the backend system, and sends a welcome email.

---

## Quick Flows Prompt

Paste the following into the Amazon Quick Flows natural language input:

---

> Create a patient intake and registration flow for a medical clinic. The flow should:
>
> 1. **Collect patient information** through a form with these fields:
>    - First name (text)
>    - Last name (text)
>    - Email address (text)
>    - Date of birth (text, format YYYY-MM-DD)
>    - Phone number (text)
>    - Home address (text)
>    - Insurance provider name (text)
>    - Insurance ID number (text)
>    - Emergency contact name (text)
>    - Emergency contact phone (text)
>    - Known allergies (text, comma-separated or "None")
>    - Existing medical conditions (text, comma-separated or "None")
>
> 2. **Check for duplicate registration** by calling a GET request to:
>    `{API_BASE_URL}/patients?email=@EmailAddress`
>    Parse the response field "exists" — if true, end the flow with a message
>    saying the patient is already registered and show their patient ID.
>
> 3. **Create the patient record** (only if not already registered) by calling
>    a POST request to `{API_BASE_URL}/patients` with this JSON body:
>    ```json
>    {
>      "first_name": "@FirstName",
>      "last_name": "@LastName",
>      "email": "@EmailAddress",
>      "date_of_birth": "@DateOfBirth",
>      "phone": "@PhoneNumber",
>      "address": "@HomeAddress",
>      "insurance_provider": "@InsuranceProvider",
>      "insurance_id": "@InsuranceID",
>      "emergency_contact_name": "@EmergencyContactName",
>      "emergency_contact_phone": "@EmergencyContactPhone",
>      "allergies": ["@KnownAllergies"],
>      "medical_conditions": ["@ExistingConditions"]
>    }
>    ```
>    Capture the response field "patient_id" as @NewPatientID.
>
> 4. **Generate a personalized welcome email** using AI that:
>    - Greets the patient by first name
>    - Confirms their registration and shows their Patient ID (@NewPatientID)
>    - Explains what to bring to their first appointment (insurance card, photo ID,
>      completed medical history form)
>    - Provides the clinic's contact information and hours
>    - Has a warm, professional tone
>
> 5. **Send the welcome email** to @EmailAddress with subject
>    "Welcome to [Clinic Name] — Your Registration is Confirmed"
>
> 6. **Show a registration summary** with: patient name, patient ID, email sent
>    confirmation, and next steps.

---

## Step Configuration Notes

After Quick Flows generates the flow, configure each action step with
the API Gateway URL from your CDK deployment output (`PatientMgmtApiUrl`).

Replace `{API_BASE_URL}` with your actual URL, e.g.:
`https://abc123.execute-api.us-east-1.amazonaws.com/v1`

### Reasoning Group Setup
The duplicate-check reasoning group should be configured as:
> "Run the patient creation steps only if @DuplicateCheckResult.exists is false"

### Variables Used
| Variable | Source | Used In |
|----------|--------|---------|
| `@FirstName` | User input | Patient creation body, welcome email |
| `@LastName` | User input | Patient creation body, welcome email |
| `@EmailAddress` | User input | Duplicate check, patient creation, email send |
| `@NewPatientID` | API response | Welcome email, summary |
| `@DuplicateCheckResult` | API response | Reasoning group condition |

---

## Sample Test Input

```
First name: Jane
Last name: Smith
Email: jane.smith@example.com
Date of birth: 1985-03-22
Phone: 555-0101
Address: 42 Maple St, Boston MA 02101
Insurance provider: Blue Cross Blue Shield
Insurance ID: BCBS-987654
Emergency contact name: John Smith
Emergency contact phone: 555-0102
Known allergies: Penicillin
Existing conditions: Hypertension
```

Expected outcome: Patient record created in DynamoDB, welcome email sent, patient ID displayed.
