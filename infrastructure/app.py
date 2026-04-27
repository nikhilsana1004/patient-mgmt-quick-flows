#!/usr/bin/env python3
import os
import aws_cdk as cdk
from lib.storage_stack import StorageStack
from lib.api_stack import ApiStack
from lib.email_stack import EmailStack
from lib.secrets_stack import SecretsStack

app = cdk.App()

env = cdk.Environment(
    account=os.environ.get("AWS_ACCOUNT_ID", os.environ.get("CDK_DEFAULT_ACCOUNT")),
    region=os.environ.get("AWS_REGION", os.environ.get("CDK_DEFAULT_REGION", "us-east-1")),
)

clinic_email = os.environ.get("CLINIC_EMAIL", "clinic@example.com")

secrets_stack = SecretsStack(app, "PatientMgmtSecrets", env=env)

storage_stack = StorageStack(app, "PatientMgmtStorage", env=env)

api_stack = ApiStack(
    app,
    "PatientMgmtApi",
    patients_table=storage_stack.patients_table,
    appointments_table=storage_stack.appointments_table,
    prescriptions_table=storage_stack.prescriptions_table,
    documents_bucket=storage_stack.documents_bucket,
    env=env,
)

email_stack = EmailStack(
    app,
    "PatientMgmtEmail",
    clinic_email=clinic_email,
    api_stack=api_stack,
    env=env,
)

# Tag every resource for easy cost tracking and cleanup
for stack in [secrets_stack, storage_stack, api_stack, email_stack]:
    cdk.Tags.of(stack).add("Project", "patient-mgmt-quick-flows")
    cdk.Tags.of(stack).add("Environment", "poc")

app.synth()
