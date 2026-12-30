from pydantic import BaseModel, ConfigDict, Field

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
    fcm_token: str = Field(..., min_length=1)
    device_id: str = Field(..., min_length=1)


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str
    new_password: str
