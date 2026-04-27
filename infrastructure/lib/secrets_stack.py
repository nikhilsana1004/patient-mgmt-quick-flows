from aws_cdk import (
    Stack,
    aws_secretsmanager as secretsmanager,
    SecretValue,
    CfnOutput,
)
from constructs import Construct


class SecretsStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Placeholder secret for any future third-party integrations
        # (e.g. EHR system API key, pharmacy connector credentials).
        # Update the secret value via AWS Console or CLI after deployment:
        #   aws secretsmanager put-secret-value \
        #     --secret-id patient-mgmt/integrations \
        #     --secret-string '{"ehr_api_key":"YOUR_KEY"}'
        self.integration_secret = secretsmanager.Secret(
            self,
            "IntegrationSecrets",
            secret_name="patient-mgmt/integrations",
            description="API keys for third-party integrations (EHR, pharmacy, etc.)",
            generate_secret_string=secretsmanager.SecretStringGenerator(
                secret_string_template='{"ehr_api_key": "REPLACE_ME", "pharmacy_api_key": "REPLACE_ME"}',
                generate_string_key="rotation_key",
            ),
        )

        CfnOutput(
            self,
            "IntegrationSecretArn",
            value=self.integration_secret.secret_arn,
            export_name="PatientMgmtIntegrationSecretArn",
        )
