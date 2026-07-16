from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .models import RenderResult, Storyboard


WIDTH, HEIGHT = 1920, 1080
BACKGROUND = (235, 247, 239)
INK = (24, 57, 42)
ACCENT = (150, 44, 38)
MUTED = (75, 100, 86)


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _draw_scene(storyboard: Storyboard, scene_index: int, output_path: Path) -> None:
    scene = storyboard.scenes[scene_index]
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)

    draw.rectangle((0, 0, WIDTH, 30), fill=ACCENT)
    draw.text((120, 90), f"{scene_index + 1:02d}", font=_font(36, True), fill=ACCENT)
    draw.text((120, 150), storyboard.book.title, font=_font(42, True), fill=INK)

    headline_font = _font(74 if scene_index == 0 else 58, True)
    body_font = _font(42)
    headline = scene.on_screen_text or scene.narration
    headline_lines = _wrap(draw, headline, headline_font, 1450)
    y = 300
    for line in headline_lines[:4]:
        draw.text((120, y), line, font=headline_font, fill=INK)
        y += 88

    if scene_index != 0:
        body_lines = _wrap(draw, scene.narration, body_font, 1450)
        y += 70
        for line in body_lines[:6]:
            draw.text((120, y), line, font=body_font, fill=MUTED)
            y += 58

    source_pages = ", ".join(str(ref.page) for ref in scene.source_refs)
    if source_pages:
        draw.text((120, 990), f"Nguồn: trang {source_pages}", font=_font(26), fill=MUTED)
    image.save(output_path)


def _write_video(slide_paths: list[Path], durations: list[float], audio_path: Path | None, video_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg was not found on PATH")

    concat_path = video_path.parent / "slides.ffconcat"
    lines = ["ffconcat version 1.0"]
    for slide, duration in zip(slide_paths, durations, strict=True):
        lines.extend([f"file '{slide.as_posix()}'", f"duration {duration:.3f}"])
    lines.append(f"file '{slide_paths[-1].as_posix()}'")
    concat_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    command = [
        ffmpeg, "-y", "-safe", "0", "-f", "concat", "-i", str(concat_path),
    ]
    if audio_path and audio_path.exists():
        command += ["-i", str(audio_path), "-shortest"]
    else:
        command += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-shortest"]
    command += [
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart",
        str(video_path),
    ]
    subprocess.run(command, check=True, capture_output=True, text=True)


def render_storyboard(
    storyboard: Storyboard,
    output_dir: str | Path,
    *,
    audio_path: str | Path | None = None,
    create_video: bool = True,
) -> RenderResult:
    destination = Path(output_dir)
    slide_dir = destination / "slides"
    slide_dir.mkdir(parents=True, exist_ok=True)
    storyboard_path = destination / "storyboard.json"
    storyboard_path.write_text(storyboard.model_dump_json(indent=2), encoding="utf-8")

    slide_paths: list[Path] = []
    for index in range(len(storyboard.scenes)):
        slide_path = slide_dir / f"scene_{index + 1:02d}.png"
        _draw_scene(storyboard, index, slide_path)
        slide_paths.append(slide_path)

    warnings: list[str] = []
    video_path: Path | None = None
    if create_video:
        video_path = destination / "introduction.mp4"
        try:
            _write_video(
                slide_paths,
                [scene.duration_seconds for scene in storyboard.scenes],
                Path(audio_path) if audio_path else None,
                video_path,
            )
        except (RuntimeError, subprocess.CalledProcessError) as exc:
            warnings.append(str(exc))
            video_path = None

    return RenderResult(
        output_dir=str(destination.resolve()),
        storyboard_path=str(storyboard_path.resolve()),
        slide_paths=[str(path.resolve()) for path in slide_paths],
        audio_path=str(Path(audio_path).resolve()) if audio_path else None,
        video_path=str(video_path.resolve()) if video_path else None,
        warnings=warnings,
    )
