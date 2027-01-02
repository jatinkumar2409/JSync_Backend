from unittest.mock import AsyncMock, MagicMock

import pytest

from data.impls.auth import EmailRepositoryImpl as email_mod
from data.impls.auth.EmailRepositoryImpl import (
    BREVO_API_URL,
    EmailRepositoryImpl,
)


def _mock_httpx_client(monkeypatch, response):
    client = MagicMock()
    client.post = AsyncMock(return_value=response)

    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=client)
    cm.__aexit__ = AsyncMock(return_value=False)
    monkeypatch.setattr(email_mod.httpx, "AsyncClient", lambda timeout: cm)
    return client


async def test_send_verification_mail_calls_brevo_api(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test-key")
    monkeypatch.setenv("BREVO_SENDER_EMAIL", "sender@gmail.com")
    monkeypatch.setenv("BREVO_SENDER_NAME", "JSync")

    response = MagicMock(is_error=False, status_code=201, text='{"messageId":"1"}')
    client = _mock_httpx_client(monkeypatch, response)

    repo = EmailRepositoryImpl()
    await repo.send_verification_mail("user@gmail.com", "123456")

    client.post.assert_awaited_once()
    url = client.post.call_args[0][0]
    kwargs = client.post.call_args.kwargs
    assert url == BREVO_API_URL
    assert kwargs["headers"]["api-key"] == "xkeysib-test-key"
    assert kwargs["json"] == {
        "sender": {"name": "JSync", "email": "sender@gmail.com"},
        "to": [{"email": "user@gmail.com"}],
        "subject": "Verify your email",
        "textContent": "Your verification token is:\n123456",
    }


async def test_send_raises_on_missing_api_key_or_sender(monkeypatch):
    monkeypatch.delenv("BREVO_API_KEY", raising=False)
    repo = EmailRepositoryImpl()
    with pytest.raises(RuntimeError, match="BREVO_API_KEY"):
        await repo.change_password_mail("user@gmail.com", "111222")

    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test-key")
    monkeypatch.delenv("BREVO_SENDER_EMAIL", raising=False)
    monkeypatch.delenv("SMTP_EMAIL", raising=False)
    with pytest.raises(RuntimeError, match="BREVO_SENDER_EMAIL"):
        await repo.change_room_password_mail("user@gmail.com", "333444")


async def test_send_raises_on_brevo_error_response(monkeypatch):
    monkeypatch.setenv("BREVO_API_KEY", "xkeysib-test-key")
    monkeypatch.setenv("SMTP_EMAIL", "fallback@gmail.com")

    response = MagicMock(
        is_error=True, status_code=401, text='{"message":"Key not found"}'
    )
    _mock_httpx_client(monkeypatch, response)

    repo = EmailRepositoryImpl()
    with pytest.raises(RuntimeError, match="Brevo API error \\(401\\)"):
        await repo.change_room_password_mail("user@gmail.com", "999888")
