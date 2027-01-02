import logging
import os

import httpx

from domain.repos.auth.EmailRepository import EmailRepository

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


class EmailRepositoryImpl(EmailRepository):
    async def send_verification_mail(self, to_email: str, token: str):
        await self._send(
            to_email=to_email,
            subject="Verify your email",
            body=f"Your verification token is:\n{token}",
        )

    async def change_password_mail(self, to_email: str, token: str):
        await self._send(
            to_email=to_email,
            subject="Change your password",
            body=f"Your password change token is:\n{token}",
        )

    async def change_room_password_mail(self, to_email: str, token: str):
        await self._send(
            to_email=to_email,
            subject="Reset your room password",
            body=f"Your room password reset token is:\n{token}",
        )

    async def _send(self, to_email: str, subject: str, body: str):
        api_key = os.getenv("BREVO_API_KEY")
        if not api_key:
            raise RuntimeError("BREVO_API_KEY is not configured")

        sender_email = os.getenv("BREVO_SENDER_EMAIL") or os.getenv("SMTP_EMAIL")
        if not sender_email:
            raise RuntimeError(
                "BREVO_SENDER_EMAIL or SMTP_EMAIL must be configured"
            )

        sender_name = os.getenv("BREVO_SENDER_NAME", "JSync")

        payload = {
            "sender": {"name": sender_name, "email": sender_email},
            "to": [{"email": to_email}],
            "subject": subject,
            "textContent": body,
        }
        headers = {
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                BREVO_API_URL,
                headers=headers,
                json=payload,
            )

        if response.is_error:
            logger.error(
                "Brevo email send failed: status=%d body=%s",
                response.status_code,
                response.text,
            )
            raise RuntimeError(
                f"Brevo API error ({response.status_code}): {response.text}"
            )
