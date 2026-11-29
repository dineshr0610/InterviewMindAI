"""LangChain-compatible chat model backed by the local Ollama server.

``llm`` is a :class:`~langchain_core.runnables.Runnable`, so it works both as a
direct call (``llm.invoke(prompt)``) and inside LCEL chains
(``PROMPT | llm | parser``). All transport, retry, timeout and model-fallback
behaviour lives in :mod:`ai_engine.providers.ollama_client`.

Unlike the previous implementation there is no silent "fallback LLM" that
returns placeholder text: if Ollama is unavailable an
:class:`~ai_engine.providers.ollama_client.AIProviderError` is raised and the
caller decides how to degrade.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional, Sequence

from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.runnables import Runnable, RunnableConfig

from ai_engine.providers.ollama_client import OllamaClient, get_ollama_client

logger = logging.getLogger("interviewmind.ai_engine.llm")

_ROLE_MAP = {"human": "user", "user": "user", "ai": "assistant", "assistant": "assistant", "system": "system"}

# JSON schema used for every "generate one interview question" prompt.
QUESTION_JSON_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {"question": {"type": "string"}},
    "required": ["question"],
}


def to_ollama_messages(value: Any) -> List[Dict[str, str]]:
    """Convert a str / PromptValue / list of messages into Ollama chat messages."""
    if hasattr(value, "to_messages"):
        value = value.to_messages()
    if isinstance(value, str):
        return [{"role": "user", "content": value}]
    if isinstance(value, BaseMessage):
        value = [value]
    if isinstance(value, Sequence):
        messages: List[Dict[str, str]] = []
        for item in value:
            if isinstance(item, BaseMessage):
                content = item.content if isinstance(item.content, str) else str(item.content)
                messages.append({"role": _ROLE_MAP.get(item.type, "user"), "content": content})
            elif isinstance(item, dict) and "content" in item:
                messages.append({"role": _ROLE_MAP.get(str(item.get("role", "user")), "user"), "content": str(item["content"])})
            elif isinstance(item, (tuple, list)) and len(item) == 2:
                messages.append({"role": _ROLE_MAP.get(str(item[0]), "user"), "content": str(item[1])})
            else:
                messages.append({"role": "user", "content": str(item)})
        return messages
    return [{"role": "user", "content": str(value)}]


class OllamaChatModel(Runnable):
    """Minimal LangChain Runnable that returns an ``AIMessage``."""

    def __init__(self, client: Optional[OllamaClient] = None) -> None:
        self._client = client

    @property
    def client(self) -> OllamaClient:
        return self._client or get_ollama_client()

    @property
    def model_name(self) -> str:
        return self.client.config.chat_model

    def invoke(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any) -> AIMessage:
        json_schema = kwargs.pop("format", None)
        timeout = kwargs.pop("timeout", None)
        temperature = kwargs.pop("temperature", None)
        num_ctx = kwargs.pop("num_ctx", None)
        max_tokens = kwargs.pop("max_tokens", None)
        use_fallback_model = kwargs.pop("use_fallback_model", True)
        if max_tokens is None and json_schema is QUESTION_JSON_SCHEMA:
            max_tokens = self.client.config.max_tokens_question
        result = self.client.chat(
            to_ollama_messages(input),
            json_schema=json_schema,
            timeout=timeout,
            temperature=temperature,
            num_ctx=num_ctx,
            max_tokens=max_tokens,
            use_fallback_model=use_fallback_model,
        )
        return AIMessage(
            content=result.content,
            response_metadata={
                "model": result.model,
                "duration_seconds": round(result.duration_seconds, 3),
                "provider": "ollama",
            },
        )

    async def ainvoke(self, input: Any, config: Optional[RunnableConfig] = None, **kwargs: Any) -> AIMessage:
        return await asyncio.to_thread(self.invoke, input, config, **kwargs)


llm = OllamaChatModel()
model_name = llm.model_name
