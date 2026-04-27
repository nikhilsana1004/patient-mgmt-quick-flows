# Flow 4: Prescription Refill Requests

## Purpose
Patients or clinic staff submit a refill request. The flow validates eligibility
automatically (checks refills remaining, expiry, no pending request), routes to
the provider if needed, and notifies the pharmacy.

---

## Quick Flows Prompt

> Create a prescription refill request flow for a medical clinic. The flow should:
>
> 1. **Collect refill request information** through a form with:
>    - Patient email (text)
>    - Preferred pharmacy name (text)
>    - Any notes for the provider (text, optional)
>
> 2. **Look up the patient** by calling:
>    `GET {API_BASE_URL}/patients?email=@PatientEmail`
>    If patient is not found, end the flow with a message to call the clinic.
>
> 3. **Get active prescriptions** by calling:
>    `GET {API_BASE_URL}/prescriptions?patient_id=@PatientID`
>    If no active prescriptions exist, end the flow with a message that no
>    active prescriptions are on file.
>
> 4. **Present prescriptions for selection** — list the active prescriptions
>    with medication name, dosage, and refills remaining. Collect the patient's
>    selection as @SelectedPrescriptionID.
>
> 5. **Submit the refill request** by calling:
>    `POST {API_BASE_URL}/prescriptions/@SelectedPrescriptionID/refill`
>    with body:
>    ```json
>    {
>      "requested_by": "patient",
>      "pharmacy_name": "@PreferredPharmacy",
>      "notes": "@ProviderNotes"
>    }
>    ```
>    Parse the response — check the "success" field.
>
> 6. **Handle the two outcomes using a reasoning group:**
>
>    **If refill is NOT eligible** (success = false):
>    - Generate an explanation using AI that translates the technical
>      "reason" from the API response into patient-friendly language
>    - List what the patient should do next (call the clinic, book an appointment)
>    - Send a notification email to the patient explaining why the refill
>      could not be processed automatically
>
>    **If refill IS eligible** (success = true):
>    - Generate a confirmation message with: medication name, pharmacy name,
>      estimated processing time (1-2 business days), refills remaining after this one
>    - Send a notification email to the patient confirming the refill request
>      is being processed
>    - Send a separate notification to the clinic's email address with the
>      refill details for provider review
>
> 7. **Display a final summary** showing the outcome, medication name,
>    pharmacy, and next steps for the patient.

---

## Scheduling This Flow (Optional)

This flow can also be configured to run on a **schedule** to proactively
identify patients due for refills. To enable this:

1. In Quick Flows, edit the flow
2. Change the trigger from "User input" to "Scheduled"
3. Set the schedule to run weekly (e.g. every Monday at 8am)
4. Replace the patient email input step with a Data Insights step that
   queries your patient knowledge base for patients with prescriptions
   expiring in the next 14 days

---

## Step Configuration Notes

### Reasoning Groups
Two paths after the refill API call:

**Path A — Not eligible:**
> "Run if @RefillResult.success is false"
> Steps: AI explanation → patient notification email

**Path B — Eligible:**
> "Run if @RefillResult.success is true"
> Steps: AI confirmation → patient email → clinic email

### Variables Used
| Variable | Source | Used In |
|----------|--------|---------|
| `@PatientEmail` | User input | Patient lookup, email send |
| `@PatientID` | API response | Prescriptions lookup |
| `@SelectedPrescriptionID` | User selection | Refill request |
| `@PreferredPharmacy` | User input | Refill request body |
| `@RefillResult` | API response | Reasoning group, emails |
| `@MedicationName` | API response | Summary, emails |

---

## Sample Test Input

```
Patient email: jane.smith@example.com
Preferred pharmacy: CVS Pharmacy — 123 Main St
Notes for provider: (leave blank)
```

Expected outcome: Refill eligibility checked, request submitted if eligible,
appropriate email sent to patient with outcome.

---

## Eligibility Rules (Reference)

The backend enforces these rules automatically:

| Rule | Condition | Message |
|------|-----------|---------|
| Refills remaining | Must be > 0 | "No refills remaining. Provider authorization required." |
| Expiry | Must not be past expiry date | "Prescription expired on [date]." |
| Pending request | Must not already have a pending request | "A refill request is already pending." |
| Status | Prescription must be active | "Prescription is [status]." |
