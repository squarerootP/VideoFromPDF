from __future__ import annotations

import argparse
import json
from pathlib import Path

from .director import build_storyboard
from .models import SampleInput
from .pdf_extract import extract_pdf
from .render import render_storyboard
from .tts import synthesize_vietnamese


def _demo(args: argparse.Namespace) -> None:
    input_path = Path(args.input)
    sample = SampleInput.model_validate_json(input_path.read_text(encoding="utf-8"))
    storyboard = build_storyboard(sample)
    output_dir = Path(args.output)
    audio_path: Path | None = None
    warnings: list[str] = []
    if not args.no_tts:
        narration = "\n\n".join(scene.narration for scene in storyboard.scenes)
        try:
            audio_path = synthesize_vietnamese(narration, output_dir / "narration.mp3")
        except RuntimeError as exc:
            warnings.append(str(exc))

    result = render_storyboard(storyboard, output_dir, audio_path=audio_path)
    warnings.extend(result.warnings)
    print(json.dumps({**result.model_dump(), "warnings": warnings}, ensure_ascii=False, indent=2))


def _extract(args: argparse.Namespace) -> None:
    result = extract_pdf(args.pdf, args.output, ocr=args.ocr, render_pages=not args.no_pages)
    print(result.model_dump_json(indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="VideoFromPDF proof of concept")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Render a curated sample storyboard")
    demo.add_argument("--input", required=True)
    demo.add_argument("--output", required=True)
    demo.add_argument("--no-tts", action="store_true")
    demo.set_defaults(function=_demo)

    extract = subparsers.add_parser("extract", help="Extract page-aware text from a PDF")
    extract.add_argument("--pdf", required=True)
    extract.add_argument("--output", required=True)
    extract.add_argument("--ocr", action="store_true")
    extract.add_argument("--no-pages", action="store_true")
    extract.set_defaults(function=_extract)

    args = parser.parse_args()
    args.function(args)


if __name__ == "__main__":
    main()
