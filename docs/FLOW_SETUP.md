# Flow Setup Guide

Step-by-step instructions for configuring each flow inside Amazon Quick Flows
after your CDK infrastructure is deployed.

---

## Prerequisites

1. CDK deployment complete (`cdk deploy --all`)
2. DynamoDB seeded (`python scripts/seed_data.py`)
3. API smoke tests passing (`bash scripts/test_apis.sh`)
4. SES email verified (click the link in the AWS verification email)
5. Amazon Quick enabled in your AWS account

Your **API Base URL** is in the CDK output — it looks like:
```
https://abc123xyz.execute-api.us-east-1.amazonaws.com/v1
```

---

## Navigating to Quick Flows

1. Log in to your AWS Console
2. Search for **Amazon Quick** in the services search bar
3. In the left nav, click **Quick Flows**
4. Click **Create Flow**

---

## Flow 1: Patient Intake & Registration

**Estimated setup time:** 10 minutes

1. In the Quick Flows creation screen, paste the prompt from
   `flows/prompts/01_patient_intake.md` (the block between the `---` lines)

2. Replace `{API_BASE_URL}` in the prompt with your actual API Gateway URL

3. Click **Generate**

4. Once generated, open the **Editor** and verify:
   - There is a **User Input** step with all 12 patient fields
   - There is an **Action** step calling `GET /patients?email=@EmailAddress`
   - There is a **Reasoning Group** that checks `@DuplicateCheckResult.exists`
   - Inside the reasoning group (false branch): an **Action** step calling `POST /patients`
   - An **AI Response** step generating the welcome email
   - An **Action** step sending the email via your email integration

5. For the email send step, connect your **Microsoft Outlook** or **Gmail**
   integration under the Actions category

6. Click **Run** and use this test input:
   ```
   First name: Test
   Last name: User
   Email: yourpersonalemail@gmail.com  ← use a real email you can check
   Date of birth: 1990-01-01
   Phone: 555-0001
   (fill remaining fields with any values)
   ```

---

## Flow 2: Appointment Scheduling

**Estimated setup time:** 15 minutes

1. Paste the prompt from `flows/prompts/02_appointment_scheduling.md`
2. Replace `{API_BASE_URL}` with your URL
3. Click **Generate**
4. In the editor, verify:
   - Reasoning Group 1: ends flow if patient not found
   - Reasoning Group 2: ends flow if `available_count` is 0
   - User input step 4 collects `@SelectedTime` from the available slots
5. Test with:
   ```
   Patient email: jane.smith@example.com
   Provider ID: provider-001
   Preferred date: [tomorrow's date, YYYY-MM-DD]
   Reason: Annual checkup
   Appointment type: in-person
   ```

---

## Flow 3: Post-Visit Summary & Notes

**Estimated setup time:** 15 minutes

1. Paste the prompt from `flows/prompts/03_post_visit_summary.md`
2. Replace `{API_BASE_URL}` with your URL
3. Click **Generate**
4. In the editor, locate the two AI Response steps:
   - **SOAP Note step**: verify it references all visit detail variables
   - **Patient Summary step**: verify it uses `@PatientName` in the greeting
5. Test with the Appointment ID printed by `seed_data.py` for Jane Smith

---

## Flow 4: Prescription Refill Requests

**Estimated setup time:** 15 minutes

1. Paste the prompt from `flows/prompts/04_prescription_refill.md`
2. Replace `{API_BASE_URL}` with your URL
3. Click **Generate**
4. In the editor, verify the reasoning group has two branches:
   - **Ineligible branch**: `@RefillResult.success is false` → explanation email
   - **Eligible branch**: `@RefillResult.success is true` → confirmation emails
5. Test the eligible path: `jane.smith@example.com` → Lisinopril (5 refills remaining)
6. Test the ineligible path: `robert.johnson@example.com` → Atorvastatin (0 refills remaining)

---

## Optional: Schedule the Refill Flow

To run the refill check automatically every week:

1. Open Flow 4 in the editor
2. Click the trigger step → change to **Scheduled**
3. Set schedule: **Weekly, Monday 8:00 AM**
4. Replace the patient email input with a **Data Insights** step:
   > "Get all patients with active prescriptions expiring within 14 days"
5. Add a **Flow Logic** loop: iterate over each patient and run the refill check

---

## Troubleshooting

**Flow action step returns 500:**
Check Lambda logs:
```bash
aws logs tail /aws/lambda/PatientMgmtApi-PatientHandler --follow
```

**Email step not sending:**
- Confirm SES email is verified in AWS Console → SES → Verified identities
- Check you're in SES sandbox (can only send to verified emails) — request
  production access if needed

**Action step can't reach API:**
- Confirm the API URL in the action step matches your CDK output exactly
- Check API Gateway logs in CloudWatch

**"Patient not found" in scheduling flow:**
- Make sure `seed_data.py` ran successfully
- Confirm the email matches exactly (case-sensitive)
