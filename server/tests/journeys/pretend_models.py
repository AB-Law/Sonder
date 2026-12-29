"""Pretend models at the far end of the connection, so no model is ever called.

Everything on Sonder's side is real: the Ollama, Anthropic and OpenAI providers
build and read their own messages. A pretend model answers by fixed rules, so a
journey gives the same result every time.
"""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

import httpx2
from pydantic import JsonValue

from sonder.ai_gateway.service import Company

KEYS = {
    Company.ANTHROPIC: "sk-ant-journey-0123456789-abcdWXYZ",
    Company.OPENAI: "sk-proj-journey-9876543210-efghSTUV",
}

# What a pretend model recognises in a paragraph.
NAMES = {
    "Priya": "person",
    "Sam": "person",
    "Madurai": "place",
    "Leeds": "place",
    "ambition": "idea",
}
# Words that link two names, and the kind of link they make.
PHRASES = {"Priya is driven by ambition": ("Priya", "relates_to", "ambition")}
# Two paragraphs about one name are the same thing only if they share one of these.
CLUES = ("violin", "Madurai", "chess", "Leeds")


@dataclass(frozen=True)
class Received:
    task: str
    passages: tuple[str, ...]

    def text(self) -> str:
        return " ".join(self.passages)


@dataclass
class PretendModel:
    """One model: on this computer, or at a company."""

    received: list[Received] = field(default_factory=list[Received])
    # Answers to give before the rules apply, such as a broken one.
    scripted: list[str] = field(default_factory=list[str])
    off: bool = False
    # Names a "new model" no longer finds.
    forgets: set[str] = field(default_factory=set[str])
    # Run once, while the model is "working".
    meanwhile: Callable[[], Awaitable[None]] | None = None

    def all_text(self) -> str:
        return " ".join(said.text() for said in self.received)

    async def answer(self, instructions: str, passages_json: str) -> str:
        task = instructions.split("Task: ", 1)[1].split(".", 1)[0]
        passages = tuple(str(text) for text in json.loads(passages_json))
        self.received.append(Received(task, passages))
        if interruption := self.meanwhile:
            self.meanwhile = None
            await interruption()
        if self.scripted:
            return self.scripted.pop(0)
        if task == "read_note":
            return _read(passages, self.forgets)
        if task == "check_ideas":
            # This reviewer is happy with every idea it could be shown.
            ideas = [name for name, kind in NAMES.items() if kind == "idea"]
            return json.dumps({"keep": ideas})
        answers = {
            "relate_notes": _connect,
            "find_connections": _connect,
        }
        return answers.get(task, _compare)(passages)


def _read(passages: tuple[str, ...], forgets: set[str]) -> str:
    items = [
        {"type": kind, "name": name, "quote": passage}
        for passage in passages
        for name, kind in NAMES.items()
        if name in passage and name not in forgets
    ]
    links = [
        {"source": source, "kind": kind, "target": target, "quote": phrase}
        for phrase, (source, kind, target) in PHRASES.items()
        if any(phrase in passage for passage in passages)
    ]
    return json.dumps({"items": items, "links": links})


def _compare(passages: tuple[str, ...]) -> str:
    """Like a careful reader: a shared name alone is "unsure"."""
    found, *others = passages
    ours = {clue for clue in CLUES if clue in found}
    verdicts: list[str] = []
    reasons: list[str] = []
    for other in others:
        theirs = {clue for clue in CLUES if clue in other}
        if ours & theirs:
            verdicts.append("same")
        else:
            verdicts.append("different" if ours and theirs else "unsure")
        shared = " and ".join(sorted(ours & theirs))
        reasons.append(
            f"Both mention {shared}." if shared else "Only the name matches."
        )
    return json.dumps({"verdicts": verdicts, "reasons": reasons})


def _connect(passages: tuple[str, ...]) -> str:
    """Two passages connect when both have the same clue or idea."""
    here, there = passages
    shared = [word for word in (*CLUES, *NAMES) if word in here and word in there]
    word = shared[0] if shared else ""
    return json.dumps(
        {
            "connected": bool(shared),
            "reason": f"Both are about {word}." if shared else "",
            "first_quote": word,
            "second_quote": word,
        }
    )


def one_connection(
    ollama: "PretendOllama", companies: "PretendCompanies"
) -> httpx2.MockTransport:
    """The single way out that the worker is given. The address decides who hears."""

    async def reply(request: httpx2.Request) -> httpx2.Response:
        local = request.url.host == "localhost"
        return await (ollama if local else companies).reply(request)

    return httpx2.MockTransport(reply)


@dataclass
class PretendOllama:
    model: PretendModel = field(default_factory=PretendModel)
    # Every paragraph it was asked to turn into numbers.
    embedded: list[str] = field(default_factory=list[str])

    async def reply(self, request: httpx2.Request) -> httpx2.Response:
        if self.model.off:
            raise httpx2.ConnectError("Ollama is not running", request=request)
        if request.url.path == "/api/show":
            return httpx2.Response(200, json={"details": {}})
        if request.url.path == "/api/embed":
            texts = [str(text) for text in json.loads(request.content)["input"]]
            self.embedded.extend(texts)
            numbers = [[float(len(text)), 1.0] for text in texts]
            return httpx2.Response(200, json={"embeddings": numbers})
        system, user = json.loads(request.content)["messages"]
        answer = await self.model.answer(system["content"], user["content"])
        message = {"role": "assistant", "content": answer}
        return httpx2.Response(
            200,
            json={"message": message, "prompt_eval_count": 12, "eval_count": 5},
        )


@dataclass
class PretendCompanies:
    """Anthropic and OpenAI."""

    model: PretendModel = field(default_factory=PretendModel)
    hosts: list[str] = field(default_factory=list[str])

    async def reply(self, request: httpx2.Request) -> httpx2.Response:
        self.hosts.append(request.url.host)
        sent = json.loads(request.content)
        if request.url.host == "api.anthropic.com":
            instructions = _joined(sent["system"])
            passages = _joined(sent["messages"][-1]["content"])
            answer = await self.model.answer(instructions, passages)
            return httpx2.Response(200, json=_anthropic(sent["model"], answer))
        passages = _joined(sent["input"][-1]["content"])
        answer = await self.model.answer(sent["instructions"], passages)
        return httpx2.Response(200, json=_openai(sent["model"], answer))


def _joined(content: str | list[dict[str, str]]) -> str:
    if isinstance(content, str):
        return content
    return "".join(part["text"] for part in content)


def _anthropic(model: str, answer: str) -> dict[str, JsonValue]:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [{"type": "text", "text": answer}],
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 12, "output_tokens": 7},
    }


def _openai(model: str, answer: str) -> dict[str, JsonValue]:
    said: JsonValue = {"type": "output_text", "text": answer, "annotations": []}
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
                "content": [said],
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
