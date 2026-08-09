import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from gateway.config import Platform
from tools.send_message_tool import _send_to_platform, _send_via_adapter


@pytest.mark.asyncio
async def test_live_slack_adapter_receives_structured_metadata(monkeypatch):
    recorded = {}
    blocks = [{"type": "section", "text": {"type": "mrkdwn", "text": "*Rows*"}}]
    attachments = [{"text": "details"}]

    class Adapter:
        async def send(self, *, chat_id, content, metadata=None):
            recorded.update(chat_id=chat_id, content=content, metadata=metadata)
            return SimpleNamespace(success=True, message_id="slack-id")

    runner = SimpleNamespace(adapters={Platform.SLACK: Adapter()})
    monkeypatch.setattr("gateway.run._gateway_runner_ref", lambda: runner)

    result = await _send_via_adapter(
        Platform.SLACK,
        SimpleNamespace(extra={}),
        "C123",
        "fallback",
        thread_id="111.2",
        blocks=blocks,
        attachments=attachments,
    )

    assert result == {"success": True, "message_id": "slack-id"}
    assert recorded == {
        "chat_id": "C123",
        "content": "fallback",
        "metadata": {
            "thread_id": "111.2",
            "slack_blocks": blocks,
            "slack_attachments": attachments,
        },
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        json.dumps(
            {
                "text": "ordinary payload",
                "blocks": [{"type": "section"}],
                "attachments": [{"text": "details"}],
            }
        ),
        json.dumps(
            {
                "text": "",
                "fallback_text": "",
                "slack_blocks": [{"type": "section"}],
            }
        ),
    ],
)
async def test_send_message_keeps_non_opt_in_json_verbatim(message):
    send = AsyncMock(return_value={"success": True, "message_id": "slack-id"})

    with patch("tools.send_message_tool._send_via_adapter", send):
        result = await _send_to_platform(
            Platform.SLACK,
            SimpleNamespace(extra={}),
            "C123",
            message,
        )

    assert result == {"success": True, "message_id": "slack-id"}
    assert send.await_args.args[3] == message
    assert send.await_args.kwargs["blocks"] is None
    assert send.await_args.kwargs["attachments"] is None
