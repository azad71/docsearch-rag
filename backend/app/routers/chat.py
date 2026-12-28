import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, StreamingResponse

from app.models.schemas import ChatRequest
from app.services.chat import chat_events
from app.services.llm import LLMError, LLMProvider, Message
from app.utils.response import error_body

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


def get_llm(request: Request) -> LLMProvider:
    return request.app.state.llm


@router.post("")
async def chat(payload: ChatRequest, llm: LLMProvider = Depends(get_llm)):
    messages: list[Message] = [
        {"role": m.role, "content": m.content} for m in payload.messages]

    items = llm.stream(messages)
    try:
        first = await anext(items)
    except LLMError:
        logger.exception("The model could not be reached")
        return JSONResponse(
            status_code=503,
            content=error_body("model_unavailable", "The model is unavailable."),
        )

    return StreamingResponse(chat_events(first, items), media_type="text/event-stream")
