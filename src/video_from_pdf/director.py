from __future__ import annotations

from .models import SampleInput, Storyboard


def build_storyboard(sample: SampleInput) -> Storyboard:
    """Turn curated sample scenes into the stable storyboard contract.

    This is the seam where a grounded LLM director will be plugged in later. Keeping the
    current implementation deterministic makes renderer failures distinguishable from LLM
    quality failures.
    """
    return Storyboard(
        language=sample.language,
        target_duration_seconds=sample.target_duration_seconds,
        title=f"Giới thiệu sách “{sample.book.title}”",
        book=sample.book,
        scenes=sample.scenes,
    )
