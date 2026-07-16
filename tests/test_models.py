import json
from pathlib import Path

from video_from_pdf.director import build_storyboard
from video_from_pdf.models import BookBrief, BookMetadata, EvidenceItem, SampleInput, SourceRef


def test_sample_input_builds_valid_storyboard() -> None:
    path = Path(__file__).parents[1] / "samples" / "sample_input.json"
    sample = SampleInput.model_validate(json.loads(path.read_text(encoding="utf-8")))
    storyboard = build_storyboard(sample)

    assert storyboard.book.title == "Những linh hồn bất tử vì Tổ quốc"
    assert len(storyboard.scenes) == 6
    assert storyboard.duration_seconds == 90


def test_storyboard_serializes_vietnamese() -> None:
    path = Path(__file__).parents[1] / "samples" / "sample_input.json"
    sample = SampleInput.model_validate_json(path.read_text(encoding="utf-8"))
    payload = build_storyboard(sample).model_dump_json()

    assert "Tổ quốc" in payload


def test_book_brief_requires_grounded_evidence() -> None:
    brief = BookBrief(
        metadata=BookMetadata(title="Sách mẫu"),
        synopsis="Một bản tóm lược.",
        notable_stories=[
            EvidenceItem(claim="Nhân vật mẫu", source_refs=[SourceRef(page=3)])
        ],
    )

    assert brief.notable_stories[0].source_refs[0].page == 3
