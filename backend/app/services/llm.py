import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict, cast

from openai import AsyncOpenAI, OpenAIError
from openai.types.chat import ChatCompletionMessageParam
from openai.types.shared import ReasoningEffort

from app.config.settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class Usage:
    prompt_tokens: int
    completion_tokens: int


@dataclass
class TextPiece:
    text: str


@dataclass
class StreamEnd:
    finish_reason: str | None
    usage: Usage | None


class Message(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMProvider(Protocol):
    def stream(self, messages: list[Message]
               ) -> AsyncIterator[TextPiece | StreamEnd]: ...

    async def close(self) -> None: ...


class OpenAICompatibleProvider:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        temperature: float,
        reasoning_effort: ReasoningEffort,
    ):
        self.model = model
        self.temperature = temperature
        self.reasoning_effort: ReasoningEffort = reasoning_effort
        self.client = AsyncOpenAI(base_url=base_url, api_key=api_key)

    async def stream(self, messages: list[Message]) -> AsyncIterator[TextPiece | StreamEnd]:
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=cast(list[ChatCompletionMessageParam], messages),
                stream=True,
                stream_options={"include_usage": True},
                reasoning_effort=self.reasoning_effort,
                temperature=self.temperature
            )

            final_reason = None
            usage = None
            async for chunk in stream:
                if len(chunk.choices):
                    if chunk.choices[0].delta.content is not None:
                        yield TextPiece(chunk.choices[0].delta.content)

                    if chunk.choices[0].finish_reason:
                        final_reason = chunk.choices[0].finish_reason
                if chunk.usage:
                    usage = Usage(prompt_tokens=chunk.usage.prompt_tokens,
                                  completion_tokens=chunk.usage.completion_tokens)

            logger.info(
                "LLM call: model=%s prompt_tokens=%s completion_tokens=%s finish_reason=%s",
                self.model,
                usage.prompt_tokens if usage else None,
                usage.completion_tokens if usage else None,
                final_reason,
            )
            yield StreamEnd(final_reason, usage)
        except OpenAIError as e:
            raise LLMError(str(e)) from e

    async def close(self) -> None:
        await self.client.close()


def create_llm(settings: Settings) -> LLMProvider:
    return OpenAICompatibleProvider(
        base_url=settings.LLM_BASE_URL,
        api_key=settings.LLM_API_KEY,
        model=settings.LLM_MODEL,
        temperature=settings.LLM_TEMPERATURE,
        reasoning_effort=settings.LLM_REASONING_EFFORT,
    )


class LLMError(Exception):
    """The model could not be reached, or failed while answering."""


SYSTEM_PROMPT = """\
You are a precise document assistant. Answer the user's question using ONLY the context provided below.

Rules:
- If the answer is not present in the context, say exactly: "I don't have enough information in the provided documents to answer that."
- Always cite your sources inline as (Source: <doc_name>, Page <page_number>).
- Do not speculate or use knowledge outside the provided context.
- Be concise and direct unless you are asked to elaborate/explain
"""


def build_messages(
    query: str, context: str, history: list[dict], summary: str | None = None
) -> list[dict]:
    system_content = SYSTEM_PROMPT
    if summary:
        system_content += f"\n\nConversation summary so far: \n{summary}"

    system_content += f"\n\nContext from documents:\n{context}"

    messages = [{"role": "system", "content": system_content}]
    messages.extend(history)
    messages.append({"role": "user", "content": query})

    return messages
