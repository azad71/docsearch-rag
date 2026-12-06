from pathlib import Path

import pymupdf4llm

# PyMuPDF4LLM picks its OCR engine by checking which packages are installed,
# and silently turns OCR off when none is. Importing RapidOCR here makes a
# missing install fail at startup, not as empty pages from scanned PDFs.
import rapidocr  # noqa: F401


def _page_from_chunk(chunk: dict, page_number: int) -> dict | None:
    """Build a page from a PyMuPDF4LLM page chunk (Markdown + layout boxes).

    Blocks carry the layout class (section-header, text, table...) and a bbox
    [x0, y0, x1, y1] in PDF points from the top-left, for citation highlighting.
    """
    markdown = chunk["text"].strip()
    if not markdown:
        return None
    blocks = []
    for box in chunk.get("page_boxes", []):
        start, end = box["pos"]
        text = chunk["text"][start:end].strip()
        if text:
            blocks.append(
                {
                    "label": box["class"],
                    "text": text,
                    "bbox": [float(v) for v in box["bbox"]],
                }
            )
    return {"page_number": page_number, "text": markdown, "blocks": blocks}


def _parse_pdf(file_path: str) -> list[dict]:
    """Parse a PDF into pages: {"page_number", "text", "blocks"}.

    PyMuPDF4LLM reads each page's text layer into Markdown (headings, lists,
    tables, multi-column order). For each page it decides on its own whether
    OCR is needed (scans, text inside images) and runs RapidOCR only there.
    """
    chunks = pymupdf4llm.to_markdown(file_path, page_chunks=True)
    # to_markdown is typed `str | list[dict]`; page_chunks=True returns the list.
    if isinstance(chunks, str):
        raise TypeError("PyMuPDF4LLM returned a string; expected per-page chunks")

    pages = (_page_from_chunk(chunk, i + 1) for i, chunk in enumerate(chunks))
    return [page for page in pages if page]


def _parse_txt(file_path: str) -> list[dict]:
    """Return the full file text as a single page-1 entry."""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read().strip()
    if not text:
        return []
    return [{"page_number": 1, "text": text, "blocks": []}]


def parse_document(file_path: str, filename: str) -> list[dict]:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(file_path)
    if ext == ".txt":
        return _parse_txt(file_path)

    raise ValueError(f"Unsupported file type: {ext}")
