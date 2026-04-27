from aws_cdk import (
    Stack,
    RemovalPolicy,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    CfnOutput,
)
from constructs import Construct


class StorageStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ── Patients table ──────────────────────────────────────────────────
        self.patients_table = dynamodb.Table(
            self,
            "PatientsTable",
            table_name="patients",
            partition_key=dynamodb.Attribute(
                name="patient_id", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,  # POC only — use RETAIN in prod
        )
        # GSI: look up by email (used by intake flow duplicate check)
        self.patients_table.add_global_secondary_index(
            index_name="email-index",
            partition_key=dynamodb.Attribute(
                name="email", type=dynamodb.AttributeType.STRING
            ),
        )

        # ── Appointments table ───────────────────────────────────────────────
        self.appointments_table = dynamodb.Table(
            self,
            "AppointmentsTable",
            table_name="appointments",
            partition_key=dynamodb.Attribute(
                name="appointment_id", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
        )
        # GSI: look up appointments by provider (used by scheduling flow)
        self.appointments_table.add_global_secondary_index(
            index_name="provider-date-index",
            partition_key=dynamodb.Attribute(
                name="provider_id", type=dynamodb.AttributeType.STRING
            ),
            sort_key=dynamodb.Attribute(
                name="appointment_date", type=dynamodb.AttributeType.STRING
            ),
        )
        # GSI: look up appointments by patient
        self.appointments_table.add_global_secondary_index(
            index_name="patient-index",
            partition_key=dynamodb.Attribute(
                name="patient_id", type=dynamodb.AttributeType.STRING
            ),
        )

        # ── Prescriptions table ──────────────────────────────────────────────
        self.prescriptions_table = dynamodb.Table(
            self,
            "PrescriptionsTable",
            table_name="prescriptions",
            partition_key=dynamodb.Attribute(
                name="prescription_id", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
        )
        # GSI: look up all prescriptions for a patient
        self.prescriptions_table.add_global_secondary_index(
            index_name="patient-index",
            partition_key=dynamodb.Attribute(
                name="patient_id", type=dynamodb.AttributeType.STRING
            ),
        )

        # ── Providers table ──────────────────────────────────────────────────
        self.providers_table = dynamodb.Table(
            self,
            "ProvidersTable",
            table_name="providers",
            partition_key=dynamodb.Attribute(
                name="provider_id", type=dynamodb.AttributeType.STRING
            ),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY,
        )

        # ── S3: Patient documents ────────────────────────────────────────────
        self.documents_bucket = s3.Bucket(
            self,
            "PatientDocuments",
            bucket_name=f"patient-documents-{self.account}-{self.region}",
            versioned=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,  # POC only
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
        )

        # ── Outputs ──────────────────────────────────────────────────────────
        CfnOutput(self, "PatientsTableName", value=self.patients_table.table_name)
        CfnOutput(self, "AppointmentsTableName", value=self.appointments_table.table_name)
        CfnOutput(self, "PrescriptionsTableName", value=self.prescriptions_table.table_name)
        CfnOutput(self, "DocumentsBucketName", value=self.documents_bucket.bucket_name)
