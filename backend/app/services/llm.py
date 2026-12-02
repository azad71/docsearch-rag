from langchain_ollama import ChatOllama

from app.config.settings import settings

_llm: ChatOllama | None = None


def get_llm() -> ChatOllama:
    global _llm
    if _llm is None:
        _llm = ChatOllama(
            model=settings.OLLAMA_MODEL,
            base_url=settings.OLLAMA_BASE_URL,
        )
    return _llm


SYSTEM_PROMPT = """\
You are a precise document assistant. Answer the user's question using ONLY the context provided below.

Rules:
- If the answer is not present in the context, say exactly: "I don't have enough information in the provided documents to answer that."
- Alwasy cite your sources inline as (Source: <doc_name>, Page <page_number>).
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
