from __future__ import annotations

from pathlib import Path

import pymupdf

from .models import DocumentPage, ExtractedDocument


def extract_pdf(
    pdf_path: str | Path,
    output_dir: str | Path,
    *,
    ocr: bool = False,
    ocr_language: str = "vie",
    render_pages: bool = True,
) -> ExtractedDocument:
    """Extract page-aware text and optional page images from a PDF.

    Native text is preferred. OCR is a fallback for pages with little text because it is
    substantially slower and can lose font/layout information.
    """
    source = Path(pdf_path)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    page_image_dir = destination / "pages"
    if render_pages:
        page_image_dir.mkdir(parents=True, exist_ok=True)

    pages: list[DocumentPage] = []
    with pymupdf.open(source) as document:
        for index, page in enumerate(document, start=1):
            text = page.get_text("text", sort=True).strip()
            native_text = bool(text)
            ocr_used = False
            if ocr and len(text) < 40:
                try:
                    text_page = page.get_textpage_ocr(language=ocr_language, dpi=200, full=True)
                    text = page.get_text("text", textpage=text_page, sort=True).strip()
                    ocr_used = True
                except Exception as exc:  # pragma: no cover - depends on local Tesseract setup
                    text = text or f"[OCR unavailable for page {index}: {exc}]"

            image_paths: list[str] = []
            if render_pages:
                image_path = page_image_dir / f"page_{index:04d}.png"
                pixmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), alpha=False)
                pixmap.save(image_path)
                image_paths.append(str(image_path))

            pages.append(
                DocumentPage(
                    page_number=index,
                    text=text,
                    has_native_text=native_text,
                    ocr_used=ocr_used,
                    image_paths=image_paths,
                )
            )

        metadata = {
            key: str(value)
            for key, value in document.metadata.items()
            if value is not None and value != ""
        }

    result = ExtractedDocument(
        source_path=str(source.resolve()),
        page_count=len(pages),
        metadata=metadata,
        pages=pages,
    )
    (destination / "document.json").write_text(
        result.model_dump_json(indent=2), encoding="utf-8"
    )
    return result
