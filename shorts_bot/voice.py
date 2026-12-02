"""edge-tts மூலம் தமிழ்க் குரல் (இலவசம்)."""
import asyncio
import subprocess
from pathlib import Path

import edge_tts

from . import config


async def _speak(text: str, dest: Path) -> None:
    await edge_tts.Communicate(text, config.VOICE, rate=config.TTS_RATE).save(str(dest))


def duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        text=True,
    )
    return float(out.strip())


def generate_voice(story: dict, workdir: Path) -> list[tuple[Path, float]]:
    results = []
    for i, scene in enumerate(story["scenes"]):
        dest = workdir / f"voice_{i:02d}.mp3"
        for attempt in range(3):
            try:
                asyncio.run(_speak(scene["narration_ta"], dest))
                break
            except Exception as e:
                if attempt == 2:
                    raise
                print(f"  குரல் பிழை ({e}); மீண்டும்...")
        results.append((dest, duration(dest)))
    return results
