import os
from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    aws_iam as iam,
    aws_dynamodb as dynamodb,
    aws_s3 as s3,
    aws_logs as logs,
)
from constructs import Construct

LAMBDA_RUNTIME = lambda_.Runtime.PYTHON_3_11
LAMBDA_TIMEOUT = Duration.seconds(30)
LAMBDA_MEMORY = 256
SRC = os.path.join(os.path.dirname(__file__), "..", "..", "lambda")


def _lambda_role(scope, role_id: str, tables: list, bucket=None) -> iam.Role:
    """Create a least-privilege Lambda execution role."""
    role = iam.Role(
        scope,
        role_id,
        assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
        managed_policies=[
            iam.ManagedPolicy.from_aws_managed_policy_name(
                "service-role/AWSLambdaBasicExecutionRole"
            )
        ],
    )
    for table in tables:
        table.grant_read_write_data(role)
    if bucket:
        bucket.grant_read_write(role)
    return role


class ApiStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        patients_table: dynamodb.Table,
        appointments_table: dynamodb.Table,
        prescriptions_table: dynamodb.Table,
        documents_bucket: s3.Bucket,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        common_env = {
            "PATIENTS_TABLE": patients_table.table_name,
            "APPOINTMENTS_TABLE": appointments_table.table_name,
            "PRESCRIPTIONS_TABLE": prescriptions_table.table_name,
            "DOCUMENTS_BUCKET": documents_bucket.bucket_name,
        }

        # ── Lambda: Patient handlers ─────────────────────────────────────────
        patient_fn = lambda_.Function(
            self,
            "PatientHandler",
            runtime=LAMBDA_RUNTIME,
            handler="patients.handler",
            code=lambda_.Code.from_asset(SRC),
            timeout=LAMBDA_TIMEOUT,
            memory_size=LAMBDA_MEMORY,
            environment=common_env,
            log_retention=logs.RetentionDays.ONE_WEEK,
            role=_lambda_role(self, "PatientRole", [patients_table], documents_bucket),
        )

        # ── Lambda: Appointment handlers ─────────────────────────────────────
        appointment_fn = lambda_.Function(
            self,
            "AppointmentHandler",
            runtime=LAMBDA_RUNTIME,
            handler="appointments.handler",
            code=lambda_.Code.from_asset(SRC),
            timeout=LAMBDA_TIMEOUT,
            memory_size=LAMBDA_MEMORY,
            environment=common_env,
            log_retention=logs.RetentionDays.ONE_WEEK,
            role=_lambda_role(
                self, "AppointmentRole", [appointments_table, patients_table]
            ),
        )

        # ── Lambda: Prescription handlers ────────────────────────────────────
        prescription_fn = lambda_.Function(
            self,
            "PrescriptionHandler",
            runtime=LAMBDA_RUNTIME,
            handler="prescriptions.handler",
            code=lambda_.Code.from_asset(SRC),
            timeout=LAMBDA_TIMEOUT,
            memory_size=LAMBDA_MEMORY,
            environment=common_env,
            log_retention=logs.RetentionDays.ONE_WEEK,
            role=_lambda_role(
                self,
                "PrescriptionRole",
                [prescriptions_table, patients_table],
            ),
        )

        # ── Lambda: Provider availability ────────────────────────────────────
        provider_fn = lambda_.Function(
            self,
            "ProviderHandler",
            runtime=LAMBDA_RUNTIME,
            handler="providers.handler",
            code=lambda_.Code.from_asset(SRC),
            timeout=LAMBDA_TIMEOUT,
            memory_size=LAMBDA_MEMORY,
            environment=common_env,
            log_retention=logs.RetentionDays.ONE_WEEK,
            role=_lambda_role(
                self, "ProviderRole", [appointments_table]
            ),
        )

        # ── API Gateway ───────────────────────────────────────────────────────
        log_group = logs.LogGroup(self, "ApiLogs", retention=logs.RetentionDays.ONE_WEEK)

        api = apigw.RestApi(
            self,
            "PatientMgmtApi",
            rest_api_name="patient-mgmt-api",
            description="Backend API for Patient Management Quick Flows POC",
            default_cors_preflight_options=apigw.CorsOptions(
                allow_origins=apigw.Cors.ALL_ORIGINS,
                allow_methods=apigw.Cors.ALL_METHODS,
            ),
            deploy_options=apigw.StageOptions(
                stage_name="v1",
                access_log_destination=apigw.LogGroupLogDestination(log_group),
                access_log_format=apigw.AccessLogFormat.json_with_standard_fields(),
                logging_level=apigw.MethodLoggingLevel.INFO,
                metrics_enabled=True,
            ),
        )

        patient_integration = apigw.LambdaIntegration(patient_fn)
        appointment_integration = apigw.LambdaIntegration(appointment_fn)
        prescription_integration = apigw.LambdaIntegration(prescription_fn)
        provider_integration = apigw.LambdaIntegration(provider_fn)

        # /patients
        patients = api.root.add_resource("patients")
        patients.add_method("GET", patient_integration)   # GET /patients?email=...
        patients.add_method("POST", patient_integration)  # POST /patients

        # /patients/{patient_id}
        patient = patients.add_resource("{patient_id}")
        patient.add_method("GET", patient_integration)    # GET /patients/{id}
        patient.add_method("PUT", patient_integration)    # PUT /patients/{id}

        # /appointments
        appointments = api.root.add_resource("appointments")
        appointments.add_method("GET", appointment_integration)   # GET /appointments?patient_id=...
        appointments.add_method("POST", appointment_integration)  # POST /appointments

        # /appointments/{appointment_id}
        appointment = appointments.add_resource("{appointment_id}")
        appointment.add_method("GET", appointment_integration)    # GET /appointments/{id}
        appointment.add_method("PUT", appointment_integration)    # PUT /appointments/{id}

        # /appointments/{appointment_id}/notes
        notes = appointment.add_resource("notes")
        notes.add_method("POST", appointment_integration)         # POST /appointments/{id}/notes

        # /providers/{provider_id}/availability
        providers = api.root.add_resource("providers")
        provider = providers.add_resource("{provider_id}")
        availability = provider.add_resource("availability")
        availability.add_method("GET", provider_integration)      # GET /providers/{id}/availability

        # /prescriptions
        prescriptions = api.root.add_resource("prescriptions")
        prescriptions.add_method("GET", prescription_integration)  # GET /prescriptions?patient_id=...
        prescriptions.add_method("POST", prescription_integration) # POST /prescriptions

        # /prescriptions/{prescription_id}
        prescription = prescriptions.add_resource("{prescription_id}")
        prescription.add_method("GET", prescription_integration)   # GET /prescriptions/{id}

        # /prescriptions/{prescription_id}/refill
        refill = prescription.add_resource("refill")
        refill.add_method("POST", prescription_integration)        # POST /prescriptions/{id}/refill

        # ── Expose for other stacks ───────────────────────────────────────────
        self.api_url = api.url
        self.patient_fn = patient_fn
        self.appointment_fn = appointment_fn
        self.prescription_fn = prescription_fn

        CfnOutput(self, "ApiUrl", value=api.url, export_name="PatientMgmtApiUrl")
