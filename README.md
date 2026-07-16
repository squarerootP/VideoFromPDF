# VideoFromPDF

Proof of concept: create a short educational introduction video from a book PDF.

## Recommended execution environment

Use Colab for the POC and experimentation loop. It provides notebook persistence through
Google Drive and optional GPU/TPU runtimes, but the runtime filesystem is ephemeral and
resources are not guaranteed. Keep the repository/notebook and final artifacts in Drive,
copy the active PDF into `/content`, process it there, then copy the completed artifact set
back to Drive. This also avoids doing many small reads and writes through mounted Drive.

The lightweight renderer notebook is `notebooks/01_colab_poc.ipynb`. The GPU LLM path is
`notebooks/02_colab_gpu_llm_poc.ipynb`.

## Current vertical slice

The first slice is intentionally deterministic:

```text
sample_input.json -> Pydantic storyboard -> PNG slides -> FFmpeg MP4
```

It proves the intermediate contract and video renderer before adding an LLM, OCR-heavy
parsing, image generation, or a job queue.

## Prerequisites

- Python 3.11+
- `uv`
- FFmpeg on `PATH` for MP4 output
- Optional: `uv sync --extra tts` for Vietnamese narration using `edge-tts`

## Run the sample

```powershell
uv sync --extra tts
uv run video-from-pdf demo --input samples/sample_input.json --output output/demo
```

The command writes:

- `output/demo/storyboard.json`
- `output/demo/slides/scene_*.png`
- `output/demo/narration.mp3` when TTS is available
- `output/demo/introduction.mp4` when FFmpeg is available

Without TTS, the video is rendered with silence. Without FFmpeg, the slide images and
storyboard remain available for inspection.

## Colab setup from Git

After pushing the repository, run this in a Colab cell:

```python
!pip -q install uv
!apt-get -qq update && apt-get -qq install -y ffmpeg tesseract-ocr tesseract-ocr-vie
!git clone https://github.com/YOUR_ACCOUNT/VideoFromPDF.git /content/VideoFromPDF
%cd /content/VideoFromPDF
!uv pip install --system -e '.[gpu,tts]'
```

There is no `requirements.txt` in this project by design. `pyproject.toml` defines the
dependencies and `uv.lock` pins the resolved environment. Use `uv pip install --system`
in Colab rather than maintaining a second dependency file.

## Extract a real PDF

```powershell
uv run video-from-pdf extract --pdf path\to\book.pdf --output output/extracted --ocr
```

Native text extraction is attempted first. OCR is only attempted for pages with little or
no extractable text. Vietnamese OCR requires Tesseract with the `vie` language data.

## POC architecture

The stable boundary is the storyboard schema in `src/video_from_pdf/models.py`.

```text
PDF adapter -> Document model -> grounded context -> Script/Director adapter
                                                -> Storyboard model
Storyboard model -> asset provider -> renderer -> MP4
```

The first director is a sample-data director. A future LLM director must return the same
Pydantic model and attach source page references to factual claims.
