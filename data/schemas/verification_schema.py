from pydantic import BaseModel, ConfigDict

from data.models.verification_token_model import VerificationTokenPurpose


class SendVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    purpose: VerificationTokenPurpose
    email: str


class VerifyTokenAndSignUpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str
    name: str
    password: str
    fcm_token: str | None = None


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str
    new_password: str
