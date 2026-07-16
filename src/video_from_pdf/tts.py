from __future__ import annotations

import asyncio
from pathlib import Path


def synthesize_vietnamese(text: str, output_path: str | Path, voice: str = "vi-VN-HoaiMyNeural") -> Path:
    """Synthesize Vietnamese speech using optional edge-tts.

    Importing lazily keeps the core POC usable without network access or the optional
    dependency. The provider can later be replaced behind this function.
    """
    try:
        import edge_tts
    except ImportError as exc:  # pragma: no cover - depends on optional install
        raise RuntimeError("Install the TTS extra with: uv sync --extra tts") from exc

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    async def _run() -> None:
        communication = edge_tts.Communicate(text, voice)
        await communication.save(str(output))

    asyncio.run(_run())
    return output
