from video_from_pdf.director_llm import VideoDirectorService
from video_from_pdf.models import BookBrief, BookMetadata, DirectorRequest, ExtractedDocument
from video_from_pdf.summarizer import SummarizerService


class FakeGenerator:
    def __init__(self, responses: list[str]) -> None:
        self.responses = iter(responses)

    def generate(self, system_prompt: str, user_prompt: str, *, max_new_tokens: int = 1024) -> str:
        return next(self.responses)


def test_summarizer_parses_structured_final_output() -> None:
    chunk = (
        '{"page_start": 1, "page_end": 1, "summary": "Nội dung", '
        '"key_points": [], "evidence_items": []}'
    )
    final = (
        '{"metadata": {"title": "Sách mẫu"}, "synopsis": "Tóm lược", '
        '"themes": [], "sections": [], "notable_stories": [], '
        '"educational_takeaways": []}'
    )
    document = ExtractedDocument.model_validate(
        {
            "source_path": "sample.pdf",
            "page_count": 1,
            "metadata": {"title": "Sách mẫu"},
            "pages": [{"page_number": 1, "text": "Nội dung mẫu"}],
        }
    )

    result = SummarizerService(FakeGenerator([chunk, final])).summarize(document)

    assert result.metadata.title == "Sách mẫu"


def test_director_rejects_title_drift() -> None:
    brief = BookBrief(metadata=BookMetadata(title="Đúng"), synopsis="Tóm lược")
    response = (
        '{"language": "vi", "target_duration_seconds": 90, "title": "Sai", '
        '"book": {"title": "Sai"}, "scenes": [{"id": "one", '
        '"duration_seconds": 90, "narration": "", "on_screen_text": "", '
        '"visual_type": "text_card", "source_refs": []}]}'
    )

    try:
        VideoDirectorService(FakeGenerator([response])).create_storyboard(
            brief, DirectorRequest()
        )
    except ValueError as exc:
        assert "title" in str(exc)
    else:
        raise AssertionError("Expected title drift to be rejected")
