from __future__ import annotations

import json
from dataclasses import dataclass

from .json_output import parse_model_output
from .llm import TextGenerator
from .models import BookBrief, DirectorRequest, Storyboard


@dataclass
class VideoDirectorService:
    generator: TextGenerator

    def create_storyboard(self, brief: BookBrief, request: DirectorRequest) -> Storyboard:
        schema = json.dumps(Storyboard.model_json_schema(), ensure_ascii=False)
        prompt = (
            "Thiết kế storyboard cho video giới thiệu sách bằng tiếng Việt. "
            f"Thời lượng mục tiêu: {request.target_duration_seconds} giây. "
            f"Đối tượng: {request.audience}. Giọng điệu: {request.tone}. "
            f"Đơn vị giới thiệu: {request.institution or 'không nêu'}. "
            f"Lời mời đọc sách: {request.call_to_action or 'giới thiệu trang trọng'}. "
            "Mỗi cảnh phải có lời dẫn, chữ trên màn hình, loại hình ảnh và nguồn trang. "
            "Không được đưa dữ kiện không có trong BookBrief. "
            f"Chỉ trả về JSON theo schema sau: {schema}\n\n"
            f"BOOKBRIEF:\n{brief.model_dump_json(indent=2, ensure_ascii=False)}"
        )
        raw = self.generator.generate(self._system_prompt(), prompt, max_new_tokens=1800)
        storyboard = parse_model_output(raw, Storyboard)
        if storyboard.book.title != brief.metadata.title:
            raise ValueError("Director changed the book title; refusing an ungrounded storyboard")
        return storyboard

    @staticmethod
    def _system_prompt() -> str:
        return (
            "Bạn là đạo diễn nội dung giáo dục cho thư viện. Viết súc tích, trang trọng, "
            "phù hợp lời đọc tiếng Việt. Nguồn thông tin duy nhất là BookBrief. "
            "Nếu một cảnh nêu sự kiện hoặc nhân vật, cảnh đó phải có source_refs. "
            "Trả về JSON hợp lệ, không Markdown."
        )
