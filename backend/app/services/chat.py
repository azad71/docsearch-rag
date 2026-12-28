import logging
from collections.abc import AsyncIterator

from app.services.llm import LLMError, StreamEnd, TextPiece
from app.utils.response import error_body, format_response

logger = logging.getLogger(__name__)


def item_to_event(item: TextPiece | StreamEnd) -> str:
    if isinstance(item, TextPiece):
        return format_response("token", {"text": item.text})

    usage = item.usage
    return format_response(
        "done",
        {
            "finish_reason": item.finish_reason,
            "prompt_tokens": usage.prompt_tokens if usage else None,
            "completion_tokens": usage.completion_tokens if usage else None,
        },
    )


async def chat_events(
    first: TextPiece | StreamEnd,
    rest: AsyncIterator[TextPiece | StreamEnd],
) -> AsyncIterator[str]:
    yield item_to_event(first)
    try:
        async for item in rest:
            yield item_to_event(item)
    except LLMError:
        logger.exception("The model failed while answering")
        yield format_response(
            "error",
            error_body("stream_interrupted", "The model stopped responding."),
        )
