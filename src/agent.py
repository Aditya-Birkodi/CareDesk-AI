"""LangGraph receptionist agent with tool calling."""

from __future__ import annotations

import re
from collections.abc import AsyncIterator

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from src.config import settings
from src.datetime_util import format_ist_context
from src.tools import get_receptionist_tools

_DATE_CONTEXT_RE = re.compile(
    r"\b("
    r"today|tomorrow|yesterday|tonight|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
    r"next\s+(week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"this\s+(week|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|"
    r"appointment|book|schedule|reschedule|cancel|slot|available|availability|"
    r"headache|fever|cough|pain|symptom|sick|ill|hurt|ache|"
    r"morning|evening|o'clock|oclock|"
    r"what\s+day|which\s+day|what\s+date|when\s+is|when\s+can"
    r")\b",
    re.IGNORECASE,
)

_EMOJI_RE = re.compile(
    "["
    "\U0001F600-\U0001F64F"
    "\U0001F300-\U0001F5FF"
    "\U0001F680-\U0001F6FF"
    "\U0001F1E0-\U0001F1FF"
    "\U00002702-\U000027B0"
    "\U000024C2-\U0001F251"
    "\U0001F900-\U0001F9FF"
    "\U00002600-\U000026FF"
    "\U00002700-\U000027BF"
    "]+",
    flags=re.UNICODE,
)


def _strip_emojis(text: str) -> str:
    cleaned = _EMOJI_RE.sub("", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def _strip_markdown(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*", r"\1", text)
    return text.replace("*", "")


def clean_reply(text: str) -> str:
    """Normalize agent text for speech and display."""
    return _strip_emojis(_strip_markdown(text))


def _chunk_text(chunk: AIMessageChunk) -> str:
    content = chunk.content
    if not content:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return str(content)


def _agent_config(thread_id: str) -> dict:
    return {"configurable": {"thread_id": thread_id}, "recursion_limit": 25}


def _agent_prompt() -> str:
    return settings.system_prompt


def _needs_date_context(user_text: str) -> bool:
    return bool(_DATE_CONTEXT_RE.search(user_text))


def _user_message(user_text: str) -> HumanMessage:
    """Inject live IST clock only when the caller may need relative dates."""
    if _needs_date_context(user_text):
        content = (
            f"<current_ist>\n{format_ist_context()}\n</current_ist>\n\n"
            f"{user_text}"
        )
    else:
        content = user_text
    return HumanMessage(content=content)


def create_agent():
    llm = ChatOllama(
        model=settings.ollama_model,
        base_url=settings.ollama_base_url,
        temperature=0.3,
        num_ctx=8192,
    )
    tools = get_receptionist_tools()
    memory = MemorySaver()
    return create_react_agent(
        llm,
        tools,
        prompt=_agent_prompt(),
        checkpointer=memory,
    )


def _final_reply(messages: list) -> str:
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            content = msg.content
            if isinstance(content, list):
                text_parts = [
                    block.get("text", "")
                    for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                ]
                content = " ".join(text_parts)
            if content and not msg.tool_calls:
                return clean_reply(str(content))
    return "Sorry, I couldn't complete that request."


def chat(agent, thread_id: str, user_text: str) -> str:
    result = agent.invoke(
        {"messages": [_user_message(user_text)]},
        config=_agent_config(thread_id),
    )
    return _final_reply(result["messages"])


async def chat_stream(
    agent,
    thread_id: str,
    user_text: str,
) -> AsyncIterator[str]:
    """Async wrapper — yields LLM tokens from the final agent turn."""
    tools_seen = False
    turn_tool_calls = False
    pending: list[str] = []

    async for msg, metadata in agent.astream(
        {"messages": [_user_message(user_text)]},
        config=_agent_config(thread_id),
        stream_mode="messages",
    ):
        node = metadata.get("langgraph_node")
        if node == "tools":
            tools_seen = True
            turn_tool_calls = False
            pending = []
            continue
        if node != "agent" or not isinstance(msg, AIMessageChunk):
            continue
        if msg.tool_call_chunks:
            turn_tool_calls = True
            pending = []
            continue

        text = _chunk_text(msg)
        if not text:
            continue

        if tools_seen:
            yield text
        else:
            pending.append(text)

    if not tools_seen and not turn_tool_calls:
        for text in pending:
            yield text


def history_length(agent, thread_id: str) -> int:
    config = {"configurable": {"thread_id": thread_id}}
    state = agent.get_state(config)
    messages = state.values.get("messages", [])
    return sum(
        1
        for msg in messages
        if isinstance(msg, (HumanMessage, AIMessage)) and not getattr(msg, "tool_calls", None)
    )
