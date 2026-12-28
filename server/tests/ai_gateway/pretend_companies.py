"""Anthropic and OpenAI as far as these tests need them. Nothing is sent out."""

import json

import httpx2
from pydantic import JsonValue

from sonder.ai_gateway.service import Company

KEYS = {
    Company.ANTHROPIC: "sk-ant-pretend-0123456789-abcdWXYZ",
    Company.OPENAI: "sk-proj-pretend-9876543210-efghSTUV",
}
OK = 200
ANSWER = '{"names": ["Asha"]}'


class PretendCompany:
    """Keeps what it receives, and answers every request with one status."""

    def __init__(self, status: int = 200) -> None:
        self.status = status
        self.received: list[httpx2.Request] = []
        self.transport = httpx2.MockTransport(self._reply)

    def bodies(self) -> str:
        return "".join(request.content.decode() for request in self.received)

    def _reply(self, request: httpx2.Request) -> httpx2.Response:
        self.received.append(request)
        if self.status != OK:
            # Real errors can quote what was sent, so this one quotes it all.
            said = f"{dict(request.headers)} {request.content.decode()}"
            return httpx2.Response(
                self.status, json={"error": {"type": "x", "message": said}}
            )
        return httpx2.Response(200, json=_answer(request))


def _answer(request: httpx2.Request) -> dict[str, JsonValue]:
    if request.method == "GET":
        name = request.url.path.rsplit("/", 1)[-1]
        return {"id": name, "object": "model", "type": "model"}
    model = json.loads(request.content)["model"]
    if request.url.host == "api.anthropic.com":
        return {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": [{"type": "text", "text": ANSWER}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {"input_tokens": 12, "output_tokens": 7},
        }
    return {
        "id": "resp_1",
        "object": "response",
        "created_at": 1,
        "status": "completed",
        "model": model,
        "output": [
            {
                "type": "message",
                "id": "msg_1",
                "status": "completed",
                "role": "assistant",
                "content": [{"type": "output_text", "text": ANSWER, "annotations": []}],
            }
        ],
        "parallel_tool_calls": True,
        "tool_choice": "auto",
        "tools": [],
        "usage": {
            "input_tokens": 12,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens": 7,
            "output_tokens_details": {"reasoning_tokens": 0},
            "total_tokens": 19,
        },
    }
