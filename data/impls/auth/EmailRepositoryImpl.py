import os
from email.message import EmailMessage

import aiosmtplib

from domain.repos.auth.EmailRepository import EmailRepository

class EmailRepositoryImpl(EmailRepository):
    async def send_verification_mail(self, to_email: str, token: str):
        message = EmailMessage()
        message["From"] = os.environ["SMTP_EMAIL"]
        message["To"] = to_email
        message["Subject"] = "Verify your email"
        message.set_content(f"Your verification token is:\n{token}")

        await self._send(message)

    async def change_password_mail(self, to_email: str, token: str):
        message = EmailMessage()
        message["From"] = os.environ["SMTP_EMAIL"]
        message["To"] = to_email
        message["Subject"] = "Change your password"
        message.set_content(f"Your password change token is:\n{token}")

        await self._send(message)

    async def change_room_password_mail(self, to_email: str, token: str):
        message = EmailMessage()
        message["From"] = os.environ["SMTP_EMAIL"]
        message["To"] = to_email
        message["Subject"] = "Reset your room password"
        message.set_content(f"Your room password reset token is:\n{token}")

        await self._send(message)

    async def _send(self, message: EmailMessage):
        await aiosmtplib.send(
            message,
            hostname="smtp.gmail.com",
            port=587,
            start_tls=True,
            username=os.environ["SMTP_EMAIL"],
            password=os.environ["SMTP_APP_PASSWORD"],
        )
