"""Composio மூலம் YouTube / Facebook / Instagram-ல் பதிவேற்றம்.

குறிப்பு: YouTube tool (YOUTUBE_MULTIPART_UPLOAD_VIDEO) Composio ஆவணங்களில் உறுதிசெய்யப்பட்டது.
Facebook/Instagram tools-ன் parameters ஆவணங்களில் இல்லை - முதலில் `python -m tools.inspect_tools`
இயக்கி சரிபார்க்கவும்; தேவையானால் கீழுள்ள *_args செயல்பாடுகளைத் திருத்தவும்.
"""
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from composio import Composio

from . import config

SLUG_YT = os.environ.get("SLUG_YT", "YOUTUBE_MULTIPART_UPLOAD_VIDEO")
SLUG_YT_PLAYLIST = os.environ.get("SLUG_YT_PLAYLIST", "YOUTUBE_ADD_VIDEO_TO_PLAYLIST")
SLUG_YT_THUMB = os.environ.get("SLUG_YT_THUMB", "YOUTUBE_UPDATE_THUMBNAIL")
SLUG_FB = os.environ.get("SLUG_FB", "FACEBOOK_PUBLISH_PAGE_REEL")
SLUG_IG_CREATE = os.environ.get("SLUG_IG_CREATE", "INSTAGRAM_POST_IG_USER_MEDIA")
SLUG_IG_STATUS = os.environ.get("SLUG_IG_STATUS", "INSTAGRAM_GET_IG_MEDIA")
SLUG_IG_PUBLISH = os.environ.get("SLUG_IG_PUBLISH", "INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH")


def client() -> Composio:
    return Composio(
        api_key=config.COMPOSIO_API_KEY,
        toolkit_versions={"youtube": "latest", "facebook": "latest", "instagram": "latest"},
        dangerously_allow_auto_upload_download_files=True,
        file_upload_dirs=[str(config.OUT_DIR.resolve())],
    )


def run_tool(c: Composio, slug: str, arguments: dict) -> dict:
    res = c.tools.execute(
        slug, user_id=config.COMPOSIO_USER_ID, arguments=arguments,
        dangerously_skip_version_check=True,
    )
    if not res.get("successful", False):
        raise RuntimeError(f"{slug} தோல்வி: {res.get('error') or res}")
    return res.get("data", {})


def make_public_url(video: Path) -> str:
    """Instagram/Facebook-க்கு பொது URL தேவை: GitHub Release (public repo) பயன்படுத்துகிறோம்."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        raise RuntimeError("GITHUB_REPOSITORY இல்லை - இது GitHub Actions-ல் மட்டும் வேலை செய்யும்")
    tag = "v" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    subprocess.run(
        ["gh", "release", "create", tag, str(video), "--repo", repo,
         "--title", tag, "--notes", "auto-generated"],
        check=True,
    )
    return f"https://github.com/{repo}/releases/download/{tag}/{video.name}"


def caption(story: dict) -> str:
    """Facebook/Instagram caption."""
    tags = " ".join(story["hashtags"])
    return f"{story['title_ta']}\n\n{story['description_ta']}\n\n{tags}"


def yt_description(story: dict) -> str:
    parts = [story["title_ta"], story["description_ta"]]
    if story.get("summary_en"):
        parts.append(story["summary_en"])
    parts.append(" ".join(story["hashtags"]))
    return "\n\n".join(p for p in parts if p).strip()[:4900]


def build_tags(story: dict, limit: int = 450) -> list[str]:
    """Hashtags + தமிழ்/ஆங்கில keywords; YouTube வரம்பு (≈500 எழுத்துகள்) தாண்டாமல்."""
    raw = [t.lstrip("#") for t in story["hashtags"]] + story.get("keywords_en", []) + story.get("keywords_ta", [])
    seen, tags, total = set(), [], 0
    for t in raw:
        t = str(t).strip().replace(",", " ")
        if not t or len(t) > 30 or t.lower() in seen:
            continue
        if total + len(t) + 1 > limit:
            break
        seen.add(t.lower()); tags.append(t); total += len(t) + 1
    return tags


def find_video_id(data) -> str | None:
    """Upload பதிலிலிருந்து YouTube video ID-ஐத் தேடும்."""
    if isinstance(data, dict):
        if data.get("kind") == "youtube#video" and isinstance(data.get("id"), str):
            return data["id"]
        for k in ("videoId", "video_id", "id"):
            v = data.get(k)
            if isinstance(v, str) and len(v) == 11:
                return v
        for v in data.values():
            r = find_video_id(v)
            if r:
                return r
    elif isinstance(data, list):
        for v in data:
            r = find_video_id(v)
            if r:
                return r
    return None


def tool_fields(c: Composio, slug: str) -> tuple[list[str], list[str]]:
    """Tool-ன் (அனைத்து fields, கட்டாய fields)."""
    for t in c.tools.get(config.COMPOSIO_USER_ID, tools=[slug]):
        fn = t.get("function", t) if isinstance(t, dict) else t
        params = fn.get("parameters", {}) if isinstance(fn, dict) else {}
        return list(params.get("properties", {}).keys()), list(params.get("required", []))
    return [], []


def pick(fields: list[str], *needles: str, avoid: tuple[str, ...] = ()) -> str | None:
    for f in fields:
        low = f.lower().replace("_", "")
        if all(n in low for n in needles) and not any(a in low for a in avoid):
            return f
    return None


def post_youtube(c: Composio, video: Path, story: dict, thumb: Path | None = None) -> dict:
    data = run_tool(c, SLUG_YT, {
        "videoFile": str(video.resolve()),
        "title": story["title_ta"][:95],
        "description": yt_description(story),
        "categoryId": config.YT_CATEGORY,
        "privacyStatus": config.YT_PRIVACY,
        "tags": build_tags(story),
    })
    extras = {}
    vid = find_video_id(data)
    extras["video_id"] = vid
    if not vid:
        extras["warning"] = "video ID கிடைக்கவில்லை; playlist/thumbnail தவிர்க்கப்பட்டது"
        return {"upload": data, "extras": extras}
    if config.YT_PLAYLIST_ID:
        try:
            fields, _ = tool_fields(c, SLUG_YT_PLAYLIST)
            f_vid = pick(fields, "video", "id") or pick(fields, "videoid")
            f_pl = pick(fields, "playlist", "id", avoid=("item",)) or pick(fields, "playlist")
            if not (f_vid and f_pl):
                raise RuntimeError(f"fields பொருந்தவில்லை: {fields}")
            run_tool(c, SLUG_YT_PLAYLIST, {f_vid: vid, f_pl: config.YT_PLAYLIST_ID})
            extras["playlist"] = "ok"
        except Exception as e:
            extras["playlist"] = f"தோல்வி: {e}"
            print("⚠️ playlist:", e)
    if config.ENABLE_THUMBNAIL and thumb and thumb.exists():
        try:
            fields, _ = tool_fields(c, SLUG_YT_THUMB)
            f_vid = pick(fields, "video", "id") or pick(fields, "videoid")
            f_img = (pick(fields, "thumbnail", avoid=("id",)) or pick(fields, "image")
                     or pick(fields, "media") or pick(fields, "file"))
            if not (f_vid and f_img):
                raise RuntimeError(f"fields பொருந்தவில்லை: {fields}")
            run_tool(c, SLUG_YT_THUMB, {f_vid: vid, f_img: str(thumb.resolve())})
            extras["thumbnail"] = "ok"
        except Exception as e:
            extras["thumbnail"] = f"தோல்வி: {e}"
            print("⚠️ thumbnail:", e)
    return {"upload": data, "extras": extras}


def facebook_args(video_url: str, story: dict) -> dict:
    # சரிபார்க்கப்படாதது - inspect_tools மூலம் schema பார்க்கவும்
    return {"page_id": config.FB_PAGE_ID, "video_url": video_url, "description": caption(story)}


def post_facebook(c: Composio, video_url: str, story: dict) -> dict:
    return run_tool(c, SLUG_FB, facebook_args(video_url, story))


def instagram_create_args(video_url: str, story: dict) -> dict:
    # சரிபார்க்கப்படாதது
    return {"ig_user_id": config.IG_USER_ID, "media_type": "REELS",
            "video_url": video_url, "caption": caption(story)}


def _find_id(data: dict) -> str:
    for key in ("id", "creation_id"):
        if key in data:
            return data[key]
        inner = data.get("response_data") or data.get("data") or {}
        if isinstance(inner, dict) and key in inner:
            return inner[key]
    raise RuntimeError(f"container id கிடைக்கவில்லை: {data}")


def post_instagram(c: Composio, video_url: str, story: dict) -> dict:
    created = run_tool(c, SLUG_IG_CREATE, instagram_create_args(video_url, story))
    creation_id = _find_id(created)
    for _ in range(20):  # Instagram video-வை process செய்ய நேரம் ஆகும்
        time.sleep(15)
        try:
            st = run_tool(c, SLUG_IG_STATUS, {"ig_media_id": creation_id, "fields": "status_code"})
            if "FINISHED" in str(st):
                break
        except RuntimeError:
            pass
    return run_tool(c, SLUG_IG_PUBLISH, {"ig_user_id": config.IG_USER_ID, "creation_id": creation_id})


def publish_all(video: Path, story: dict, thumb: Path | None = None) -> dict:
    c = client()
    report = {}
    need_url = config.ENABLE_FACEBOOK or config.ENABLE_INSTAGRAM
    url = make_public_url(video) if need_url else None
    jobs = []
    if config.ENABLE_YOUTUBE:
        jobs.append(("youtube", lambda: post_youtube(c, video, story, thumb)))
    if config.ENABLE_FACEBOOK:
        jobs.append(("facebook", lambda: post_facebook(c, url, story)))
    if config.ENABLE_INSTAGRAM:
        jobs.append(("instagram", lambda: post_instagram(c, url, story)))
    for name, fn in jobs:  # ஒன்று தோல்வியடைந்தாலும் மற்றவை தொடரும்
        try:
            report[name] = {"ok": True, "result": fn()}
            print(f"✅ {name}")
        except Exception as e:
            report[name] = {"ok": False, "error": str(e)}
            print(f"❌ {name}: {e}")
    return report
