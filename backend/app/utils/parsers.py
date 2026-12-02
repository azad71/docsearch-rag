import os
import threading
from pathlib import Path

from app.config.settings import settings

# Skip PaddleX's connectivity check against its model hosters at startup.
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

_pipeline = None
_pipeline_lock = threading.Lock()


def _get_pipeline():
    """Create the PP-StructureV3 pipeline once per process, on first use.

    Imported lazily because loading Paddle and its models is slow, and the API
    process never parses documents (only the worker does).
    """
    global _pipeline
    with _pipeline_lock:
        if _pipeline is None:
            from paddleocr import PPStructureV3

            _pipeline = PPStructureV3(
                lang=settings.OCR_LANG,
                device=settings.OCR_DEVICE,
                # Switched off to keep CPU parsing fast; turn on when needed.
                use_formula_recognition=False,
                use_chart_recognition=False,
                use_seal_recognition=False,
                use_doc_orientation_classify=False,
                use_doc_unwarping=False,
            )
    return _pipeline


def _parse_pdf(file_path: str) -> list[dict]:
    """Parse a PDF into pages.

    Each page is {"page_number", "text", "blocks"}. "text" is the page's blocks
    joined in reading order; "blocks" keep the label and bounding box
    ([x0, y0, x1, y1] in page-image pixels) for citations later.
    """
    pages: list[dict] = []
    for index, result in enumerate(_get_pipeline().predict(input=file_path)):
        body = result.json["res"]
        page_index = body.get("page_index")
        page_number = (page_index if page_index is not None else index) + 1

        blocks = []
        for block in body.get("parsing_res_list", []):
            text = (block.get("block_content") or "").strip()
            if not text:
                continue
            blocks.append(
                {
                    "label": block["block_label"],
                    "text": text,
                    "bbox": [float(v) for v in block["block_bbox"]],
                }
            )

        if blocks:
            pages.append(
                {
                    "page_number": page_number,
                    "text": "\n\n".join(b["text"] for b in blocks),
                    "blocks": blocks,
                }
            )
    return pages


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
