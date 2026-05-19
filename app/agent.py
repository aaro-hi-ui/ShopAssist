"""Agent loop: call Gemini with tool schemas, dispatch tools, return final text.

Public surface:
    run_agent_turn(history, user_message) -> AgentTurnResult

Yields trace events as it runs so the UI can show the agent's thinking live.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Iterator, Literal, Union

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.memory import system_instruction, trim_history
from app.tools import build_gemini_tool_declarations, dispatch_tool

load_dotenv()

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
TEMPERATURE = float(os.getenv("GEMINI_TEMPERATURE", "0.2"))
MAX_TOOL_ITERATIONS = 6


@dataclass
class TraceEntry:
    tool_name: str
    arguments: dict
    result: dict
    latency_ms: int


@dataclass
class AgentTurnResult:
    final_text: str
    trace: list[TraceEntry] = field(default_factory=list)
    new_messages: list[types.Content] = field(default_factory=list)


# Event types yielded by run_agent_turn_streaming
ToolCallEvent = tuple[Literal["tool_call"], TraceEntry]
TextEvent = tuple[Literal["text"], str]
DoneEvent = tuple[Literal["done"], AgentTurnResult]
TurnEvent = Union[ToolCallEvent, TextEvent, DoneEvent]


def _build_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return genai.Client(api_key=api_key)
    return genai.Client()


def _build_config() -> types.GenerateContentConfig:
    tools = types.Tool(function_declarations=build_gemini_tool_declarations())
    tool_config = types.ToolConfig(
        function_calling_config=types.FunctionCallingConfig(mode="AUTO")
    )
    return types.GenerateContentConfig(
        tools=[tools],
        tool_config=tool_config,
        temperature=TEMPERATURE,
        system_instruction=system_instruction(),
    )


def _user_text_content(text: str) -> types.Content:
    return types.Content(role="user", parts=[types.Part(text=text)])


def _tool_response_content(name: str, call_id: str | None, result: dict) -> types.Content:
    part = types.Part.from_function_response(name=name, response=result)
    return types.Content(role="user", parts=[part])


def _extract_function_calls(response) -> list:
    if not getattr(response, "candidates", None):
        return []
    content = response.candidates[0].content
    if not content or not getattr(content, "parts", None):
        return []
    calls = []
    for part in content.parts:
        call = getattr(part, "function_call", None)
        if call:
            calls.append(call)
    return calls


def _extract_text(response) -> str:
    if getattr(response, "text", None):
        return response.text
    if not getattr(response, "candidates", None):
        return ""
    content = response.candidates[0].content
    if not content or not getattr(content, "parts", None):
        return ""
    chunks = [part.text for part in content.parts if getattr(part, "text", None)]
    return "".join(chunks).strip()


def run_agent_turn_streaming(history: list[types.Content], user_message: str) -> Iterator[TurnEvent]:
    """Run one turn. Append messages to `history` in-place and yield trace + text events."""
    client = _build_client()
    config = _build_config()

    user_content = _user_text_content(user_message)
    history.append(user_content)
    trace: list[TraceEntry] = []
    new_messages: list[types.Content] = [user_content]

    for _ in range(MAX_TOOL_ITERATIONS):
        trimmed = trim_history(history)
        resp = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=trimmed,
            config=config,
        )

        tool_calls = _extract_function_calls(resp)
        content = resp.candidates[0].content if getattr(resp, "candidates", None) else None

        if not tool_calls:
            text = _extract_text(resp)
            if content is None:
                content = types.Content(role="model", parts=[types.Part(text=text)])
            history.append(content)
            new_messages.append(content)
            yield ("text", text)
            yield ("done", AgentTurnResult(final_text=text, trace=trace, new_messages=new_messages))
            return

        if content is not None:
            history.append(content)
            new_messages.append(content)

        for tool_call in tool_calls:
            name = tool_call.name
            args = dict(tool_call.args or {})

            t0 = time.time()
            try:
                result = dispatch_tool(name, args)
            except Exception as e:
                result = {"error": f"{type(e).__name__}: {e}"}
            latency_ms = int((time.time() - t0) * 1000)

            entry = TraceEntry(tool_name=name, arguments=args, result=result, latency_ms=latency_ms)
            trace.append(entry)
            yield ("tool_call", entry)

            tool_msg = _tool_response_content(name, getattr(tool_call, "id", None), result)
            history.append(tool_msg)
            new_messages.append(tool_msg)

    # Hit iteration cap without a plain-text reply
    fallback = "I had trouble finalising an answer after several tool calls. Let me hand this off to a human."
    fallback_content = types.Content(role="model", parts=[types.Part(text=fallback)])
    history.append(fallback_content)
    new_messages.append(fallback_content)
    yield ("text", fallback)
    yield ("done", AgentTurnResult(final_text=fallback, trace=trace, new_messages=new_messages))


def run_agent_turn(history: list[types.Content], user_message: str) -> AgentTurnResult:
    """Non-streaming variant used by CLI tests and demo scripts."""
    result: AgentTurnResult | None = None
    for kind, payload in run_agent_turn_streaming(history, user_message):
        if kind == "done":
            result = payload
    assert result is not None
    return result


def _cli_demo() -> None:
    from app.memory import initial_messages
    history = initial_messages()
    print("ShopAssist CLI demo. Type 'quit' to exit.\n")
    while True:
        msg = input("you> ").strip()
        if msg.lower() in {"quit", "exit"}:
            return
        if not msg:
            continue
        for kind, payload in run_agent_turn_streaming(history, msg):
            if kind == "tool_call":
                print(f"  [tool] {payload.tool_name}({payload.arguments}) -> "
                      f"{str(payload.result)[:160]}... ({payload.latency_ms} ms)")
            elif kind == "text":
                print(f"bot> {payload}\n")


if __name__ == "__main__":
    _cli_demo()
