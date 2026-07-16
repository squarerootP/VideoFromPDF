from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    page: int = Field(ge=1)
    note: str | None = None


class BookMetadata(BaseModel):
    title: str
    author: str | None = None
    publisher: str | None = None
    publication_year: int | None = None
    page_count: int | None = Field(default=None, ge=1)


class DocumentPage(BaseModel):
    page_number: int = Field(ge=1)
    text: str = ""
    has_native_text: bool = False
    ocr_used: bool = False
    image_paths: list[str] = Field(default_factory=list)


class ExtractedDocument(BaseModel):
    source_path: str
    page_count: int = Field(ge=1)
    metadata: dict[str, str] = Field(default_factory=dict)
    pages: list[DocumentPage]


class Scene(BaseModel):
    id: str
    duration_seconds: float = Field(gt=0)
    narration: str
    on_screen_text: str = ""
    visual_type: str = "text_card"
    source_refs: list[SourceRef] = Field(default_factory=list)


class Storyboard(BaseModel):
    language: str = "vi"
    target_duration_seconds: int = Field(default=90, ge=30, le=180)
    title: str
    book: BookMetadata
    scenes: list[Scene] = Field(min_length=1)

    @property
    def duration_seconds(self) -> float:
        return sum(scene.duration_seconds for scene in self.scenes)


class SampleInput(BaseModel):
    book: BookMetadata
    language: str = "vi"
    target_duration_seconds: int = Field(default=90, ge=30, le=180)
    scenes: list[Scene] = Field(min_length=1)


class RenderResult(BaseModel):
    output_dir: str
    storyboard_path: str
    slide_paths: list[str]
    audio_path: str | None = None
    video_path: str | None = None
    warnings: list[str] = Field(default_factory=list)

    def absolute_paths(self) -> list[Path]:
        return [Path(path).resolve() for path in self.slide_paths]
