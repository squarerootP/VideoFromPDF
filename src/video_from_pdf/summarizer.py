from __future__ import annotations

import json
from dataclasses import dataclass

from .json_output import parse_model_output
from .llm import TextGenerator
from .models import BookBrief, BookMetadata, ChunkSummary, ExtractedDocument


@dataclass
class PageChunk:
    page_start: int
    page_end: int
    text: str


def _make_chunks(document: ExtractedDocument, max_chars: int = 12_000) -> list[PageChunk]:
    chunks: list[PageChunk] = []
    current_text: list[str] = []
    current_pages: list[int] = []
    current_length = 0
    for page in document.pages:
        page_text = page.text.strip()
        if not page_text:
            continue
        if current_text and current_length + len(page_text) > max_chars:
            chunks.append(PageChunk(current_pages[0], current_pages[-1], "\n\n".join(current_text)))
            current_text, current_pages, current_length = [], [], 0
        current_text.append(f"[PAGE {page.page_number}]\n{page_text}")
        current_pages.append(page.page_number)
        current_length += len(page_text)
    if current_text:
        chunks.append(PageChunk(current_pages[0], current_pages[-1], "\n\n".join(current_text)))
    return chunks


@dataclass
class SummarizerService:
    generator: TextGenerator

    def summarize(self, document: ExtractedDocument, metadata: BookMetadata | None = None) -> BookBrief:
        book_metadata = metadata or BookMetadata(
            title=document.metadata.get("title") or document.source_path.rsplit("\\", 1)[-1],
            author=document.metadata.get("author"),
        )
        chunk_summaries: list[ChunkSummary] = []
        for chunk in _make_chunks(document):
            raw = self.generator.generate(
                self._system_prompt(), self._chunk_prompt(chunk), max_new_tokens=900
            )
            chunk_summaries.append(parse_model_output(raw, ChunkSummary))

        raw = self.generator.generate(
            self._system_prompt(),
            self._final_prompt(book_metadata, chunk_summaries),
            max_new_tokens=1400,
        )
        return parse_model_output(raw, BookBrief)

    @staticmethod
    def _system_prompt() -> str:
        return (
            "Bạn là biên tập viên thư viện Việt Nam. Chỉ sử dụng thông tin có trong tài liệu "
            "và luôn gắn sự kiện với số trang. Không suy đoán hoặc bổ sung dữ kiện ngoài nguồn. "
            "Trả về JSON hợp lệ, không Markdown."
        )

    @staticmethod
    def _chunk_prompt(chunk: PageChunk) -> str:
        schema = json.dumps(ChunkSummary.model_json_schema(), ensure_ascii=False)
        return (
            f"Tóm tắt các trang {chunk.page_start}-{chunk.page_end}. "
            "Giữ lại tên người, sự kiện, chủ đề và dữ kiện có ích cho video giới thiệu sách. "
            f"Chỉ được dùng các trang trong phạm vi này. JSON Schema: {schema}\n\n{chunk.text}"
        )

    @staticmethod
    def _final_prompt(metadata: BookMetadata, summaries: list[ChunkSummary]) -> str:
        schema = json.dumps(BookBrief.model_json_schema(), ensure_ascii=False)
        condensed = [summary.model_dump(mode="json") for summary in summaries]
        return (
            "Tạo bản tóm lược có cấu trúc cho video giới thiệu sách dài 1-2 phút. "
            "Ưu tiên các ý chính, câu chuyện tiêu biểu và giá trị giáo dục. "
            "Không tạo thông tin không xuất hiện trong các bản tóm tắt. "
            f"Thông tin thư mục: {metadata.model_dump_json(ensure_ascii=False)}\n"
            f"JSON Schema: {schema}\n"
            f"Các bản tóm tắt theo trang: {json.dumps(condensed, ensure_ascii=False)}"
        )
