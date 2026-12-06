# DocSearchRAG

Search and chat with your own documents using retrieval-augmented generation.

## Setup

Requires [uv](https://docs.astral.sh/uv/), Docker and [Ollama](https://ollama.com).

```bash
uv sync                                       # Python 3.13 + dependencies
cp backend/.env.example backend/.env
ollama pull qwen3.5:9b && ollama pull nomic-embed-text
```

## Run

```bash
make up        # Qdrant + Redis in Docker
make dev       # API on http://localhost:8000 (docs at /docs)
make worker    # Celery worker (second terminal)
```

## Try an upload

Put a test file in `samples/` (git-ignored), then:

- upload: `curl -X POST http://localhost:8000/api/v1/documents/upload -F "file=@./samples/<doc>"`
- watch status: `curl -N http://localhost:8000/api/v1/documents/<doc_id>/events`
- health: `curl http://localhost:8000/health`

## Licence note

PDF parsing uses [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm) (PyMuPDF), which is AGPL-3.0 (or commercial from Artifex). Check this before deploying the project as a closed-source service.
