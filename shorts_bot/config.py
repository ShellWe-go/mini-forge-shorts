"""அனைத்து அமைப்புகளும் environment variables மூலம் (GitHub Secrets / Variables)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
HISTORY_FILE = ROOT / "history.json"


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def flag(name: str, default: bool = False) -> bool:
    return env(name, "true" if default else "false").lower() in ("1", "true", "yes")


# --- Gemini (script எழுத, இலவச tier) ---
GEMINI_API_KEY = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-3.5-flash-lite")  # மாறியிருந்தால் இங்கே புதுப்பிக்கவும்

# --- Channel ---
CHANNEL_NAME = env("CHANNEL_NAME", "Mini Forge AI")
CHANNEL_BRIEF = env(
    "CHANNEL_BRIEF",
    "குழந்தைகளும் குடும்பமும் விரும்பும் சிறிய தமிழ் cartoon கதைகள்; "
    "ஒவ்வொன்றிலும் ஒரு நல்ல பாடம் அல்லது சுவாரஸ்யமான தகவல்.",
)
SCENES = int(env("SCENES", "6"))

# --- தொடர் (series) முறை: story/ folder-ல் கோப்புகள் இருந்தால் episode வரிசையாக ---
STORY_DIR = ROOT / "story"
STATE_FILE = ROOT / "state.json"
SERIES_TITLE = env("SERIES_TITLE", "ZAVIRO")
# தொடர் முடிந்த பின் தினசரி தலைப்புகள் (AI Mechanical videos)
TOPICS_BRIEF = env(
    "TOPICS_BRIEF",
    "இயந்திரங்கள் எப்படி வேலை செய்கின்றன என்பதை (engine, gears, pump, turbine, robot arm, "
    "பொறியியல் அடிப்படைகள்) எளிய தமிழில், cartoon பாணி காட்சிகளுடன் விளக்கும் சிறு explainer videos. "
    "ஒவ்வொன்றிலும் ஒரு இயந்திரம் அல்லது கொள்கை, ஒரு சுவாரஸ்யமான தகவல்.",
)

# --- படங்கள் ---
IMAGE_PROVIDER = env("IMAGE_PROVIDER", "pollinations")  # pollinations | gemini (கட்டணம் தேவை)
GEMINI_IMAGE_MODEL = env("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
IMG_W, IMG_H = 576, 1024  # Pollinations இலவச அதிகபட்சம்: 768x768 பரப்பளவு (9:16 உடன் பொருந்தும்)
IMAGE_GAP_SECONDS = int(env("IMAGE_GAP_SECONDS", "46"))  # இலவச rate limit

# --- குரல் ---
VOICE = env("TTS_VOICE", "ta-IN-PallaviNeural")  # ஆண் குரல்: ta-IN-ValluvarNeural
TTS_RATE = env("TTS_RATE", "+0%")

# --- வீடியோ ---
SUB_FONT = env("SUB_FONT", "Noto Sans Tamil")

# --- Composio ---
COMPOSIO_API_KEY = env("COMPOSIO_API_KEY")
COMPOSIO_USER_ID = env("COMPOSIO_USER_ID", "mini-forge")

# --- எங்கே பதிவேற்றுவது ---
# PUBLISH=false (இயல்பு): video மட்டும் உருவாகும்; Actions artifact-ஆக பதிவிறக்கிப் பார்க்கலாம்.
PUBLISH = flag("PUBLISH", False)
ENABLE_YOUTUBE = flag("ENABLE_YOUTUBE", True)
ENABLE_FACEBOOK = flag("ENABLE_FACEBOOK", False)
ENABLE_INSTAGRAM = flag("ENABLE_INSTAGRAM", False)
YT_PRIVACY = env("YT_PRIVACY", "private")  # private | unlisted | public
YT_CATEGORY = env("YT_CATEGORY", "1")  # 1 = Film & Animation
FB_PAGE_ID = env("FB_PAGE_ID")
IG_USER_ID = env("IG_USER_ID")

# --- YouTube கூடுதல் (தானாக) ---
YT_PLAYLIST_ID = env("YT_PLAYLIST_ID")          # காலியாக இருந்தால் playlist-ல் சேர்க்காது
ENABLE_THUMBNAIL = flag("ENABLE_THUMBNAIL", True)  # (channel phone-verify செய்யப்பட்டிருக்க வேண்டும்)
