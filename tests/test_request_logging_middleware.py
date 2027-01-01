import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from main import log_requests


async def test_log_requests_logs_method_path_status_and_client(caplog):
    request = SimpleNamespace(
        method="POST",
        url=SimpleNamespace(path="/save_room_settings"),
        client=SimpleNamespace(host="192.168.1.10"),
    )
    response = SimpleNamespace(status_code=200)
    call_next = AsyncMock(return_value=response)

    with caplog.at_level(logging.INFO, logger="main"):
        res = await log_requests(request, call_next)

    assert res is response
    assert "POST /save_room_settings -> 200" in caplog.text
    assert "client=192.168.1.10" in caplog.text


async def test_log_requests_logs_500_on_unhandled_exception(caplog):
    request = SimpleNamespace(
        method="GET",
        url=SimpleNamespace(path="/sync_data"),
        client=None,
    )
    call_next = AsyncMock(side_effect=RuntimeError("boom"))

    with caplog.at_level(logging.ERROR, logger="main"):
        with pytest.raises(RuntimeError, match="boom"):
            await log_requests(request, call_next)

    assert "GET /sync_data -> 500" in caplog.text
    assert "client=-" in caplog.text
