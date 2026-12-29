"""The agent's loop: which tools run, when it stops, what it costs and what it cites.

The model is a script: a list of replies written by the test, so nothing here calls
the real API. The last tests go one level lower and check the HTTP request itself.
"""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

import anthropic
import httpx
import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.tools import StructuredTool, ToolException
from pydantic import Field

from app.agent import graph
from app.agent.graph import (
    LIMIT_REACHED,
    MAX_COST,
    MAX_MODEL_CALLS,
    MAX_SECONDS,
    PRICES,
    Agent,
    AgentError,
    ModelPrices,
    call_cost,
    create_agent,
)
from app.agent.tools import AgentTools, search_result
from app.config import settings
from app.models import User

ONE_DOLLAR = ModelPrices(input=1, cache_write=1, cache_read=1, output=1)  # per million tokens


class ScriptedModel(BaseChatModel):
    """Stands in for Claude: returns the test's replies in order and records each call."""

    replies: list[Any]  # an AIMessage to return, or an error to raise
    calls: list[tuple[list[BaseMessage], dict[str, Any]]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        self.calls.append((messages, kwargs))
        reply = self.replies[len(self.calls) - 1]
        if isinstance(reply, Exception):
            raise reply
        return ChatResult(generations=[ChatGeneration(message=reply)])


def usage(tokens: int) -> dict[str, int]:
    return {"input_tokens": tokens, "output_tokens": 0, "total_tokens": tokens}


def tool_call(name: str, call_id: str = "call_1", **args: Any) -> dict[str, Any]:
    return {"name": name, "args": args, "id": call_id}


def asks_for(*calls: dict[str, Any], tokens: int = 1000) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=list(calls),
        usage_metadata=usage(tokens),
        response_metadata={"stop_reason": "tool_use"},
    )


def answers(content: str | list, stop_reason: str = "end_turn") -> AIMessage:
    return AIMessage(
        content=content,
        usage_metadata=usage(1000),
        response_metadata={"stop_reason": stop_reason},
    )


def cited(text: str, *positions: int) -> dict[str, Any]:
    citations = [{"type": "search_result_location", "search_result_index": i} for i in positions]
    return {"type": "text", "text": text, "citations": citations}


def look_up(word: str) -> list[dict[str, Any]]:
    """Look up a word."""
    if word == "broken":
        raise ToolException("That word doesn't work.")
    return [
        search_result(source=f"{word}:{i}", title=f"{word} {i}", text=f"about {word} {i}")
        for i in range(2)
    ]


TOOL = StructuredTool.from_function(look_up, handle_tool_error=True)


def make_agent(*replies: AIMessage | Exception) -> tuple[Agent, ScriptedModel]:
    model = ScriptedModel(replies=list(replies))
    return Agent(model, [TOOL], ONE_DOLLAR), model


def test_answers_without_a_tool_when_none_is_needed():
    agent, model = make_agent(answers("Hello!"))
    result = agent.run("Hi")
    assert result.answer == "Hello!"
    assert result.sources == []
    assert result.model_calls == 1
    assert result.stopped_early is False


def test_runs_the_tool_and_shows_claude_the_result():
    agent, model = make_agent(asks_for(tool_call("look_up", word="kafka")), answers("Done."))
    result = agent.run("What about Kafka?")

    assert [type(message) for message in result.messages] == [
        HumanMessage,
        AIMessage,
        ToolMessage,
        AIMessage,
    ]
    second_call, _ = model.calls[1]
    assert second_call[-1].tool_call_id == "call_1"
    assert second_call[-1].content[0]["title"] == "kafka 0"


def test_several_tools_in_one_reply_all_run():
    agent, model = make_agent(
        asks_for(
            tool_call("look_up", "call_1", word="kafka"), tool_call("look_up", "call_2", word="go")
        ),
        answers("Done."),
    )
    agent.run("Kafka and Go?")
    second_call, _ = model.calls[1]
    assert [message.tool_call_id for message in second_call[-2:]] == ["call_1", "call_2"]


@pytest.mark.parametrize(
    ("call", "error"),
    [
        (tool_call("look_up", word="broken"), "That word doesn't work."),
        (tool_call("delete_everything"), "There is no tool named delete_everything."),
    ],
)
def test_claude_sees_a_tools_error_and_can_go_on(call, error):
    agent, model = make_agent(asks_for(call), answers("Sorry."))
    assert agent.run("Go").answer == "Sorry."
    second_call, _ = model.calls[1]
    assert second_call[-1].content == error
    assert second_call[-1].status == "error"


def test_citations_count_across_every_tool_result():
    agent, _ = make_agent(
        asks_for(tool_call("look_up", word="kafka")),
        asks_for(tool_call("look_up", word="go")),
        # Results 0 and 1 are from the first call, 2 and 3 from the second.
        answers(
            [cited("Go first.", 3), cited(" Then Kafka.", 0, 3), {"type": "text", "text": "!"}]
        ),
    )
    result = agent.run("Kafka and Go?")
    assert result.answer == "Go first.[1] Then Kafka.[1][2]!"
    assert [source.source for source in result.sources] == ["go:1", "kafka:0"]
    assert result.sources[0].text == "about go 1"


def assert_last_call_had_no_tools(model: ScriptedModel) -> None:
    messages, options = model.calls[-1]
    assert options["tool_choice"] == {"type": "none"}
    assert messages[-1].content == LIMIT_REACHED
    for _, earlier_options in model.calls[:-1]:
        assert "tool_choice" not in earlier_options


def test_the_last_allowed_call_has_to_answer():
    searches = [asks_for(tool_call("look_up", word="kafka")) for _ in range(MAX_MODEL_CALLS - 1)]
    agent, model = make_agent(*searches, answers("Part of it."))
    result = agent.run("Keep looking")
    assert result.answer == "Part of it."
    assert result.model_calls == MAX_MODEL_CALLS
    assert result.stopped_early is True
    assert_last_call_had_no_tools(model)


def test_stops_when_time_is_up(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(graph.time, "monotonic", lambda: now[0])

    def slow(word: str) -> str:
        """Look up a word, slowly."""
        now[0] += MAX_SECONDS
        return "ok"

    model = ScriptedModel(replies=[asks_for(tool_call("slow", word="x")), answers("Partly.")])
    result = Agent(model, [StructuredTool.from_function(slow)], ONE_DOLLAR).run("Go")
    assert result.model_calls == 2
    assert result.stopped_early is True
    assert_last_call_had_no_tools(model)


def test_stops_when_the_run_costs_too_much():
    tokens = int(MAX_COST * 1_000_000)
    agent, model = make_agent(
        asks_for(tool_call("look_up", word="kafka"), tokens=tokens), answers("Partly.")
    )
    result = agent.run("Go")
    assert result.model_calls == 2
    assert result.stopped_early is True
    assert_last_call_had_no_tools(model)


def test_cost_adds_up_over_the_run():
    agent, _ = make_agent(asks_for(tool_call("look_up", word="kafka")), answers("Done."))
    assert agent.run("Go").cost == pytest.approx(0.002)  # 2 calls of 1,000 tokens


def test_each_kind_of_token_has_its_own_price():
    reply = AIMessage(
        content="",
        usage_metadata={
            "input_tokens": 10_000,  # everything: 7,000 read + 2,000 written + 1,000 other
            "output_tokens": 500,
            "total_tokens": 10_500,
            "input_token_details": {
                "cache_read": 7_000,
                "cache_creation": 0,
                "ephemeral_5m_input_tokens": 2_000,
            },
        },
    )
    prices = ModelPrices(input=4, cache_write=5, cache_read=0.2, output=20)
    expected = (1_000 * 4 + 2_000 * 5 + 7_000 * 0.2 + 500 * 20) / 1_000_000
    assert call_cost(reply, prices) == pytest.approx(expected)


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_an_unusable_reply_is_an_error(stop_reason):
    agent, _ = make_agent(answers("Half an ans", stop_reason=stop_reason))
    with pytest.raises(AgentError):
        agent.run("Go")


def test_a_failed_request_is_an_error():
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    agent, _ = make_agent(anthropic.APIConnectionError(request=request))
    with pytest.raises(AgentError):
        agent.run("Go")


def test_the_configured_model_has_prices():
    assert settings.agent_model in PRICES


# The HTTP request that reaches Claude's API.


@pytest.fixture
def fake_api(monkeypatch) -> Iterator[tuple[list[dict], list[dict]]]:
    """A local server in place of Claude's API: (requests it got, replies it will give)."""
    requests: list[dict] = []
    replies: list[dict] = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps(replies[len(requests) - 1]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(settings, "anthropic_api_key", "test-key")
    yield requests, replies
    server.shutdown()
    server.server_close()


def api_reply(content: list[dict], stop_reason: str) -> dict:
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": settings.agent_model,
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": 100,
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 2000,
            "cache_creation": {"ephemeral_5m_input_tokens": 2000, "ephemeral_1h_input_tokens": 0},
            "output_tokens": 50,
        },
    }


def test_the_real_client_with_the_real_tools(db, fake_api, fake_embedder, fake_reranker):
    requests, replies = fake_api
    user = User(google_sub="sub-a", email="a@example.com")
    db.add(user)
    db.commit()
    thinking = {"type": "thinking", "thinking": "", "signature": "signed"}
    replies.append(
        api_reply(
            [
                thinking,
                {"type": "tool_use", "id": "toolu_1", "name": "list_applications", "input": {}},
            ],
            "tool_use",
        )
    )
    citation = {
        "type": "search_result_location",
        "search_result_index": 0,
        "source": "applications:totals",
        "title": "Application totals",
        "cited_text": "All applications: 0",
        "start_block_index": 0,
        "end_block_index": 1,
    }
    replies.append(
        api_reply([{"type": "text", "text": "You have none.", "citations": [citation]}], "end_turn")
    )

    tools = AgentTools(db, fake_embedder, fake_reranker, user).as_langchain_tools()
    result = create_agent(tools).run("How many jobs?")

    assert result.answer == "You have none.[1]"
    assert result.sources[0].title == "Application totals"
    # 2 calls: 100 input at $4, 2,000 cache writes at $5, 50 output at $20, per million.
    assert result.cost == pytest.approx(2 * (100 * 4 + 2000 * 5 + 50 * 20) / 1_000_000)

    first, second = requests
    assert first["cache_control"] == {"type": "ephemeral"}
    assert first["output_config"] == {"effort": "medium"}
    assert [tool["name"] for tool in first["tools"]] == [
        "search_knowledge",
        "list_applications",
        "get_application",
        "get_resume",
    ]
    # What Claude said goes back unchanged, thinking included: the API requires it.
    assert second["messages"][1]["content"][0] == thinking
    tool_result = second["messages"][2]["content"][0]
    assert tool_result["tool_use_id"] == "toolu_1"
    assert tool_result["content"][0]["type"] == "search_result"
    # Everything before the new messages is the same, or caching wouldn't work.
    assert second["tools"] == first["tools"]
    assert second["system"] == first["system"]
    assert second["messages"][0] == first["messages"][0]
