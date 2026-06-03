from pathlib import Path
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.datamodel.base_models import InputFormat

_pipeline_options = PdfPipelineOptions()
_pipeline_options.do_ocr = False
_pipeline_options.generate_page_images = False

_converter = DocumentConverter(format_options={
    InputFormat.PDF: PdfFormatOption(pipeline_options=_pipeline_options)
})


def _parse_pdf(file_path: str) -> list[dict]:
    result = _converter.convert(file_path)
    output = result.document.export_to_markdown().strip()
    if not output:
        return []
    return [{"text": output, "page_number": 1}]


def _parse_txt(file_path: str) -> list[dict]:
    """Return the full file text as a single page-1 entry."""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read().strip()
    if not text:
        return []
    return [{"text": text, "page_number": 1}]


def parse_document(file_path: str, filename: str) -> list[dict]:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return _parse_pdf(file_path)
    if ext == ".txt":
        return _parse_txt(file_path)

    raise ValueError(f"Unsupported file type: {ext}")
