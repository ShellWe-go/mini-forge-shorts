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
    tags = " ".join(story["hashtags"])
    return f"{story['title_ta']}\n\n{story['description_ta']}\n\n{tags}"


def post_youtube(c: Composio, video: Path, story: dict) -> dict:
    return run_tool(c, SLUG_YT, {
        "videoFile": str(video.resolve()),
        "title": story["title_ta"][:95],
        "description": caption(story),
        "categoryId": config.YT_CATEGORY,
        "privacyStatus": config.YT_PRIVACY,
        "tags": [t.lstrip("#") for t in story["hashtags"]],
    })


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


def publish_all(video: Path, story: dict) -> dict:
    c = client()
    report = {}
    need_url = config.ENABLE_FACEBOOK or config.ENABLE_INSTAGRAM
    url = make_public_url(video) if need_url else None
    jobs = []
    if config.ENABLE_YOUTUBE:
        jobs.append(("youtube", lambda: post_youtube(c, video, story)))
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
