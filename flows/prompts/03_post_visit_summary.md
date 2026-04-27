# Flow 3: Post-Visit Summary & Clinical Notes

## Purpose
After a clinic visit, the provider inputs visit details and this flow uses AI
to generate a structured clinical note and a patient-friendly visit summary.
Both are saved to the system and the patient summary is emailed automatically.

---

## Quick Flows Prompt

> Create a post-visit documentation flow for a medical clinic. The flow should:
>
> 1. **Collect visit details** through a form with:
>    - Appointment ID (text)
>    - Chief complaint (text) — the main reason the patient came in
>    - History of present illness (text) — brief narrative of the complaint
>    - Vital signs (text) — e.g. "BP 120/80, HR 72, Temp 98.6F, SpO2 99%"
>    - Physical exam findings (text)
>    - Assessment / diagnosis (text) — provider's clinical assessment
>    - Treatment plan (text) — medications prescribed, procedures, instructions
>    - Follow-up instructions (text) — when to return, referrals, tests ordered
>    - Provider name (text)
>
> 2. **Retrieve the appointment record** by calling:
>    `GET {API_BASE_URL}/appointments/@AppointmentID`
>    Extract patient ID, patient name, and appointment date.
>    If the appointment is not found, end the flow with an error.
>
> 3. **Generate a structured clinical note** using AI in SOAP format:
>    - **Subjective**: Patient's chief complaint and history in clinical language
>    - **Objective**: Vital signs and physical exam findings, formatted as a table
>    - **Assessment**: Diagnosis with ICD-10 code suggestion if appropriate
>    - **Plan**: Treatment steps, prescriptions, referrals, follow-up timeline
>    The note should be professional, concise, and suitable for medical records.
>
> 4. **Generate a patient-friendly summary** using AI that:
>    - Uses plain language (no medical jargon)
>    - Explains what was found during the visit
>    - Lists medications prescribed with clear dosage instructions
>    - Lists follow-up actions the patient needs to take
>    - Includes a reminder to call the clinic with any concerns
>    - Ends with an encouraging, caring closing
>
> 5. **Save the clinical notes** by calling POST `{API_BASE_URL}/appointments/@AppointmentID/notes`
>    with the structured note fields.
>
> 6. **Email the patient-friendly summary** to the patient's email with subject
>    "Your Visit Summary from [Clinic Name] — @AppointmentDate"
>
> 7. **Display a completion summary** showing: appointment ID, note saved
>    confirmation, patient email address the summary was sent to, and any
>    follow-up actions flagged in the plan.

---

## Step Configuration Notes

### Reasoning Group
**Appointment not found:**
> "End flow with error if @AppointmentLookup status code is 404"

### AI Prompt Tips
For best results, the AI response steps should reference specific variables.
For the SOAP note step, an effective prompt is:

> "Generate a professional SOAP clinical note using these visit details:
> Chief complaint: @ChiefComplaint
> History: @HistoryPresentIllness
> Vital signs: @VitalSigns
> Physical exam: @PhysicalExam
> Assessment: @Assessment
> Plan: @TreatmentPlan
> Follow-up: @FollowUpInstructions
> Format with clear S/O/A/P headers."

For the patient summary step:
> "Write a friendly, easy-to-understand visit summary for a patient named
> @PatientName. Explain what was discussed at today's appointment, any
> diagnoses in simple terms, medications to take (if any from: @TreatmentPlan),
> and what they should do next. Use a warm, reassuring tone."

### Variables Used
| Variable | Source | Used In |
|----------|--------|---------|
| `@AppointmentID` | User input | Appointment lookup, notes save |
| `@PatientName` | API response | Patient summary email |
| `@PatientEmail` | API response | Email send |
| `@AppointmentDate` | API response | Email subject |
| `@ClinicalNote` | AI response | Notes save body |
| `@PatientSummary` | AI response | Email body |

---

## Sample Test Input

```
Appointment ID: [ID from a seeded appointment]
Chief complaint: Persistent headache for 3 days
History: 38-year-old female presents with bifrontal headache rated 6/10, worse with light
Vital signs: BP 118/76, HR 68, Temp 98.4F, SpO2 100%
Physical exam: Alert and oriented. No papilledema. Neck supple. Neurological exam normal.
Assessment: Tension-type headache, likely stress-related
Treatment plan: Ibuprofen 400mg as needed, stress management counseling referral
Follow-up: Return in 2 weeks if symptoms persist, sooner if worsening
Provider: Dr. Sarah Chen
```

Expected outcome: SOAP note generated and saved, patient-friendly summary emailed.
