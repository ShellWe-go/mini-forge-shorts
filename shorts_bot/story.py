"""Gemini மூலம் தமிழ் cartoon கதை + காட்சி விவரங்கள் உருவாக்கம்."""
import json
import re

from google import genai

from . import config

PROMPT = """நீ "{channel}" என்ற தமிழ் YouTube Shorts channel-க்கான திரைக்கதை எழுத்தாளர்.
Channel நோக்கம்: {brief}

இன்று ஒரு புதிய, 40-50 வினாடி cartoon Short-க்கான கதையை உருவாக்கு.
கட்டுப்பாடுகள்:
- சரியாக {scenes} காட்சிகள்.
- narration_ta: பேச்சுத் தமிழ், ஒரு காட்சிக்கு 1-2 சிறு வாக்கியங்கள் (அதிகபட்சம் 18 சொற்கள்).
- முதல் காட்சி பார்ப்பவரை உடனே ஈர்க்க வேண்டும். கடைசி காட்சியில் சிறு முடிவு/பாடம்.
- image_prompt_en: ஆங்கிலத்தில், அந்தக் காட்சியின் படத்துக்கான விவரம் (இடம், செயல், உணர்ச்சி). எழுத்துகள்/text படத்தில் வேண்டாம்.
- character_en: முக்கிய கதாபாத்திரத்தின் ஆங்கில விவரம் (நிறம், உடை, முகம்) - ஒவ்வொரு காட்சியிலும் ஒரே தோற்றத்துக்காக.
- வன்முறை, அரசியல், மத விமர்சனம், உண்மையான நபர்கள் வேண்டாம். குடும்பத்துடன் பார்க்கத் தகுந்தது.
- கீழ்க்கண்ட தலைப்புகளை மீண்டும் எழுதாதே: {history}

JSON மட்டும் தரவும், இந்த வடிவில்:
{{
  "title_ta": "தலைப்பு (60 எழுத்துகளுக்குள்)",
  "description_ta": "2-3 வரி விளக்கம்",
  "hashtags": ["#Shorts", "..."],
  "character_en": "...",
  "scenes": [{{"narration_ta": "...", "image_prompt_en": "..."}}]
}}"""


def _load_history() -> list[str]:
    if config.HISTORY_FILE.exists():
        return json.loads(config.HISTORY_FILE.read_text(encoding="utf-8"))
    return []


def save_title(title: str) -> None:
    hist = _load_history()
    hist.append(title)
    config.HISTORY_FILE.write_text(
        json.dumps(hist[-200:], ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _extract_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    return json.loads(text)


def validate(story: dict) -> dict:
    scenes = story.get("scenes", [])
    if len(scenes) < 3:
        raise ValueError(f"மிகக் குறைவான காட்சிகள்: {len(scenes)}")
    for s in scenes:
        if not s.get("narration_ta") or not s.get("image_prompt_en"):
            raise ValueError("ஒரு காட்சியில் narration அல்லது image prompt இல்லை")
    story.setdefault("hashtags", ["#Shorts"])
    if "#Shorts" not in story["hashtags"]:
        story["hashtags"].insert(0, "#Shorts")
    story.setdefault("character_en", "a cute friendly cartoon character")
    story.setdefault("description_ta", "")
    return story


def generate_story() -> dict:
    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY அமைக்கப்படவில்லை")
    client = genai.Client(api_key=config.GEMINI_API_KEY)
    prompt = PROMPT.format(
        channel=config.CHANNEL_NAME,
        brief=config.CHANNEL_BRIEF,
        scenes=config.SCENES,
        history=json.dumps(_load_history()[-40:], ensure_ascii=False) or "[]",
    )
    last_err = None
    for _ in range(3):
        try:
            resp = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 1.0},
            )
            return validate(_extract_json(resp.text))
        except Exception as e:  # JSON பிழை / வரம்பு - மீண்டும் முயல்
            last_err = e
    raise RuntimeError(f"கதை உருவாக்க முடியவில்லை: {last_err}")
