import enum

from sqlalchemy import Column, DateTime, Enum, String

from data.helpers.db import Base


class VerificationTokenPurpose(str, enum.Enum):
    EMAIL_VERIFICATION = "EMAIL_VERIFICATION"
    PASSWORD_RESET = "PASSWORD_RESET"


class VerificationToken(Base):
    __tablename__ = "verification_tokens"

    token = Column(String, primary_key=True, nullable=False, unique=True, index=True)
    email = Column(String, nullable=False, index=True)
    expired_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True, default=None)
    purpose = Column(
        Enum(VerificationTokenPurpose, name="verification_token_purpose"),
        nullable=False,
    )
