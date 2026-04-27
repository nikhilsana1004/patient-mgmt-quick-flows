# Flow 2: Appointment Scheduling

## Purpose
Allows staff or patients to book appointments. Checks provider availability in
real time, books the slot, and sends confirmation emails to both patient and provider.

---

## Quick Flows Prompt

> Create an appointment scheduling flow for a medical clinic. The flow should:
>
> 1. **Collect scheduling information** through a form with:
>    - Patient ID (text) — or Patient Email (text) to look them up
>    - Preferred provider ID (text)
>    - Preferred appointment date (text, format YYYY-MM-DD)
>    - Reason for visit (text)
>    - Appointment type (text: "in-person" or "telehealth")
>    - Any special notes for the provider (text, optional)
>
> 2. **Look up the patient** by calling GET `{API_BASE_URL}/patients?email=@PatientEmail`
>    to get their full name and patient ID. If the patient is not found, end the
>    flow with a message asking them to complete registration first.
>
> 3. **Check provider availability** by calling:
>    `GET {API_BASE_URL}/providers/@ProviderID/availability?date=@PreferredDate`
>    Parse the "available_slots" array from the response.
>    If "available_count" is 0, end the flow and suggest the next business day.
>
> 4. **Select a time slot** — present the available slots to the user and collect
>    their preferred time as @SelectedTime.
>
> 5. **Book the appointment** by calling POST `{API_BASE_URL}/appointments` with:
>    ```json
>    {
>      "patient_id": "@PatientID",
>      "provider_id": "@ProviderID",
>      "appointment_date": "@PreferredDate",
>      "appointment_time": "@SelectedTime",
>      "reason": "@ReasonForVisit",
>      "appointment_type": "@AppointmentType",
>      "notes": "@SpecialNotes"
>    }
>    ```
>    Capture @AppointmentID from the response.
>
> 6. **Generate a confirmation email** using AI that includes:
>    - Patient name and appointment ID
>    - Date, time, provider name, and appointment type
>    - What to bring or prepare (insurance card, arrive 10 minutes early,
>      telehealth link if applicable)
>    - Cancellation/rescheduling policy (24-hour notice required)
>    - Clinic address or telehealth instructions
>
> 7. **Send the confirmation email** to the patient's email address.
>
> 8. **Display a booking summary** with appointment ID, date/time, provider,
>    and a note that a confirmation email has been sent.

---

## Step Configuration Notes

### Reasoning Groups
Two reasoning groups are needed:

**Group 1 — Patient not found:**
> "End flow with error message if @PatientLookup.exists is false"

**Group 2 — No availability:**
> "End flow with no-availability message if @AvailabilityResult.available_count equals 0"

### Variables Used
| Variable | Source | Used In |
|----------|--------|---------|
| `@PatientEmail` | User input | Patient lookup |
| `@PatientID` | API response | Appointment booking |
| `@ProviderID` | User input | Availability check, booking |
| `@PreferredDate` | User input | Availability check, booking |
| `@SelectedTime` | User input (step 4) | Booking body |
| `@AppointmentID` | API response | Confirmation email, summary |
| `@AvailabilityResult` | API response | Reasoning group condition |

---

## Sample Test Input

```
Patient email: jane.smith@example.com
Provider ID: provider-001
Preferred date: 2026-05-15
Reason for visit: Annual physical exam
Appointment type: in-person
Special notes: Patient has white coat anxiety, please note
```

Expected outcome: Appointment booked in DynamoDB, available time slots shown to user, confirmation email sent.
