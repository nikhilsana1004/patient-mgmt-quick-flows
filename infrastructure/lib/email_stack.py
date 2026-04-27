from aws_cdk import (
    Stack,
    CfnOutput,
    aws_ses as ses,
    aws_iam as iam,
)
from constructs import Construct
from .api_stack import ApiStack


class EmailStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        clinic_email: str,
        api_stack: ApiStack,
        **kwargs,
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # ── SES Email Identity ────────────────────────────────────────────────
        # Registers the clinic email address for sending.
        # AWS will send a verification email — you must click it before SES
        # can send on your behalf.
        self.email_identity = ses.EmailIdentity(
            self,
            "ClinicEmailIdentity",
            identity=ses.Identity.email(clinic_email),
        )

        # ── SES send permissions for Lambda functions ─────────────────────────
        ses_policy = iam.PolicyStatement(
            actions=["ses:SendEmail", "ses:SendRawEmail"],
            resources=["*"],
            conditions={
                "StringEquals": {
                    "ses:FromAddress": clinic_email,
                }
            },
        )

        for fn in [
            api_stack.patient_fn,
            api_stack.appointment_fn,
            api_stack.prescription_fn,
        ]:
            fn.add_to_role_policy(ses_policy)
            fn.add_environment("CLINIC_EMAIL", clinic_email)

        # ── Outputs ───────────────────────────────────────────────────────────
        CfnOutput(
            self,
            "ClinicEmailAddress",
            value=clinic_email,
            description="SES-verified sender address. Check your inbox to verify.",
        )
        CfnOutput(
            self,
            "SesVerificationReminder",
            value="Check your inbox and click the verification link from AWS before testing email flows.",
        )
