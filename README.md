# 🏥 Patient Management System — Amazon Quick Flows POC

A proof-of-concept demonstrating how to automate clinic workflows using Amazon Quick Flows — AWS's AI-native, no-code workflow automation service. Built with AWS CDK (Python) for repeatable, one-command deployments.

---

## 📋 What This POC Covers

This repo provisions the AWS backend infrastructure and provides the natural-language prompts to build **4 automated clinic workflows** inside Amazon Quick Flows:

| Flow | What It Does |
|------|-------------|
| 🧾 **Patient Intake & Registration** | Collects new patient info, checks for duplicates, creates records, sends welcome email |
| 📅 **Appointment Scheduling** | Books appointments, checks provider availability, sends confirmations + reminders |
| 📝 **Post-Visit Summary & Notes** | Generates structured clinical notes from visit data, emails patient summary |
| 💊 **Prescription Refill Requests** | Validates refill eligibility, routes to provider for approval, notifies pharmacy |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                  Amazon Quick Flows                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │   Patient    │  │ Appointment  │  │  Post-Visit  │  │
│  │   Intake     │  │  Scheduling  │  │   Summary    │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  │
│         │                 │                  │          │
│  ┌──────┴──────────────────┴──────────────────┴───────┐ │
│  │            Amazon Quick (Data + Actions)            │ │
│  └─────────────────────────────────────────────────────┘ │
└──────────────────────────┬──────────────────────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────┴────┐       ┌─────┴─────┐     ┌─────┴─────┐
   │   S3    │       │  DynamoDB │     │    SES    │
   │ (docs)  │       │(patients, │     │  (email   │
   │         │       │  appts)   │     │ notifs)   │
   └─────────┘       └───────────┘     └───────────┘
        │
   ┌────┴────┐       ┌───────────┐
   │ Lambda  │       │  Secrets  │
   │  (API   │       │  Manager  │
   │handlers)│       │           │
   └─────────┘       └───────────┘
```

**Key AWS services provisioned:**
- **S3** — Patient document storage (consent forms, lab results)
- **DynamoDB** — Patients table + Appointments table
- **Lambda** — REST API handlers (check patient exists, book appointment, get availability, validate refill)
- **API Gateway** — HTTP endpoints consumed by Quick Flows action steps
- **SES** — Transactional email (confirmations, summaries, refill notifications)
- **Secrets Manager** — Stores API keys and integration credentials
- **IAM** — Least-privilege roles for each Lambda function

---

## 📁 Repository Structure

```
patient-mgmt-quick-flows/
├── infrastructure/              # AWS CDK (Python) IaC
│   ├── app.py                   # CDK app entry point
│   ├── requirements.txt
│   ├── cdk.json
│   └── lib/
│       ├── storage_stack.py     # S3 + DynamoDB
│       ├── api_stack.py         # Lambda + API Gateway
│       ├── email_stack.py       # SES configuration
│       └── secrets_stack.py     # Secrets Manager
├── flows/
│   ├── prompts/                 # Natural-language prompts for each flow
│   │   ├── 01_patient_intake.md
│   │   ├── 02_appointment_scheduling.md
│   │   ├── 03_post_visit_summary.md
│   │   └── 04_prescription_refill.md
│   └── schemas/                 # Input/output schemas for each flow
│       ├── patient.json
│       ├── appointment.json
│       └── prescription.json
├── scripts/
│   ├── seed_data.py             # Populate DynamoDB with sample data
│   ├── test_apis.sh             # Smoke-test all API endpoints
│   └── cleanup.sh               # Tear down all resources
├── tests/
│   └── test_lambdas.py          # Unit tests for Lambda handlers
├── docs/
│   └── diagrams/                # Architecture + flow diagrams
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites

- AWS CLI configured (`aws configure`)
- Python 3.11+
- Node.js 18+ (required by CDK CLI)
- AWS CDK CLI: `npm install -g aws-cdk`
- Amazon Quick enabled in your AWS account ([setup guide](https://docs.aws.amazon.com/quicksuite/latest/userguide/))

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/patient-mgmt-quick-flows.git
cd patient-mgmt-quick-flows

# Set up Python virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r infrastructure/requirements.txt
```

### 2. Configure your environment

```bash
cp .env.example .env
# Edit .env with your values:
#   AWS_ACCOUNT_ID=123456789012
#   AWS_REGION=us-east-1
#   CLINIC_EMAIL=clinic@yourdomain.com    # Must be SES-verified
#   PATIENT_EMAIL_DOMAIN=yourdomain.com
```

### 3. Bootstrap & deploy

```bash
cd infrastructure

# Bootstrap CDK (first time only per account/region)
cdk bootstrap

# Deploy all stacks
cdk deploy --all --require-approval never
```

Deployment takes ~5 minutes. The outputs will print your API Gateway URL — save it, you'll need it when configuring Quick Flows action steps.

### 4. Seed sample data

```bash
cd ..
python scripts/seed_data.py
```

This creates 5 sample patients, 3 providers, and 10 sample appointments in DynamoDB so you can test flows immediately.

### 5. Smoke-test the APIs

```bash
bash scripts/test_apis.sh
```

All endpoints should return `200 OK` before you configure Quick Flows.

### 6. Build the flows in Amazon Quick

Navigate to [Amazon Quick](https://quick.aws.amazon.com) → **Quick Flows** → **Create Flow**.

Use the prompts in `flows/prompts/` for each flow — copy and paste into the Quick Flows natural language input. See the [Flow Setup Guide](docs/FLOW_SETUP.md) for detailed step-by-step instructions with screenshots.

---

## 🔌 API Endpoints Reference

After deploying, your API Gateway exposes these endpoints (used as action steps inside Quick Flows):

| Method | Path | Used By Flow | Description |
|--------|------|--------------|-------------|
| `GET` | `/patients/{email}` | Intake | Check if patient exists |
| `POST` | `/patients` | Intake | Create new patient record |
| `GET` | `/providers/{id}/availability` | Scheduling | Get open appointment slots |
| `POST` | `/appointments` | Scheduling | Book an appointment |
| `GET` | `/appointments/{id}` | Post-visit | Get appointment details |
| `POST` | `/appointments/{id}/notes` | Post-visit | Save clinical notes |
| `GET` | `/prescriptions/{patient_id}` | Refill | Get active prescriptions |
| `POST` | `/prescriptions/{id}/refill` | Refill | Submit refill request |

Full request/response schemas are in `flows/schemas/`.

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 🧹 Cleanup

To avoid ongoing AWS charges, destroy all resources when done:

```bash
bash scripts/cleanup.sh
# or: cd infrastructure && cdk destroy --all
```

---

## 💡 Key Concepts Demonstrated

- **Reasoning groups** — conditional logic (e.g. "only create patient if not already registered")
- **Variables** — passing `@PatientEmail`, `@AppointmentID` between steps using `@` references
- **Action steps** — calling custom Lambda APIs from within a flow
- **AI response steps** — generating post-visit summaries using Quick's built-in LLM
- **User input steps** — collecting structured form data at flow start
- **Scheduling** — running the prescription refill check on a recurring basis

---

## ⚠️ HIPAA Disclaimer

This is a **proof-of-concept** for demonstration purposes. It is **not** HIPAA-compliant out of the box. For production clinical use you would need:
- Encryption at rest and in transit on all resources
- VPC isolation for Lambda and DynamoDB
- CloudTrail audit logging
- AWS BAA with Amazon
- Proper de-identification of any test data

---

## 📚 References

- [Amazon Quick Flows Documentation](https://docs.aws.amazon.com/quicksuite/latest/userguide/)
- [Amazon Quick Workshop](https://catalog.workshops.aws/amazon-quick-suite-workshop)
- [AWS CDK Python Reference](https://docs.aws.amazon.com/cdk/api/v2/python/)

---

## 📄 License

MIT — see [LICENSE](LICENSE)
