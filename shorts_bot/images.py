"""காட்சிப் படங்கள்: இலவச Pollinations (இயல்பு) அல்லது Gemini image (கட்டணம் தேவை)."""
import os
import random
import time
import urllib.parse
from pathlib import Path

import requests

from . import config

STYLE = (
    "colorful 3D Pixar-style cartoon illustration, cute, soft lighting, vibrant colors, "
    "vertical composition, no text, no letters, no watermark"
)


def _prompt(scene_prompt: str, character: str) -> str:
    return f"{STYLE}. Main character: {character}. Scene: {scene_prompt}"


def _pollinations(prompt: str, seed: int, dest: Path) -> None:
    key = os.environ.get("POLLINATIONS_API_KEY", "").strip()
    q = f"width={config.IMG_W}&height={config.IMG_H}&seed={seed}&nologo=true"
    if key:  # சொந்த key இருந்தால் புதிய endpoint (IP வரம்பு இல்லை)
        url = "https://gen.pollinations.ai/image/" + urllib.parse.quote(prompt) + "?" + q
        headers = {"Authorization": f"Bearer {key}"}
    else:  # இலவச, key இல்லாத முறை (IP வரம்பு உண்டு)
        url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?" + q
        headers = {}
    tries = int(os.environ.get("IMAGE_MAX_TRIES", "15"))
    for attempt in range(tries):
        status = "?"
        try:
            r = requests.get(url, headers=headers, timeout=180)
            status = r.status_code
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
                dest.write_bytes(r.content)
                return
            ra = r.headers.get("Retry-After", "")
            wait = int(ra) if ra.isdigit() else config.IMAGE_GAP_SECONDS
        except requests.RequestException as e:
            status, wait = type(e).__name__, 30
        wait = min(max(wait, 20), 120) + random.randint(0, 15)
        print(f"  படம்: {status}, {wait}s காத்திருந்து மீண்டும் ({attempt + 1}/{tries})")
        time.sleep(wait)
    raise RuntimeError("Pollinations படம் தர மறுத்தது (பல முறை முயன்றும்)")


def _gemini(prompt: str, dest: Path) -> None:
    from google import genai

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    resp = client.models.generate_content(
        model=config.GEMINI_IMAGE_MODEL,
        contents=prompt + " Aspect ratio 9:16.",
    )
    for part in resp.candidates[0].content.parts:
        if getattr(part, "inline_data", None):
            dest.write_bytes(part.inline_data.data)
            return
    raise RuntimeError("Gemini படம் திருப்பித் தரவில்லை")


def generate_images(story: dict, workdir: Path) -> list[Path]:
    paths = []
    for i, scene in enumerate(story["scenes"]):
        dest = workdir / f"scene_{i:02d}.jpg"
        prompt = _prompt(scene["image_prompt_en"], story["character_en"])
        print(f"படம் {i + 1}/{len(story['scenes'])}")
        if config.IMAGE_PROVIDER == "gemini":
            _gemini(prompt, dest)
        else:
            _pollinations(prompt, seed=1000 + i, dest=dest)
            if i < len(story["scenes"]) - 1:
                time.sleep(config.IMAGE_GAP_SECONDS)
        paths.append(dest)
    return paths
