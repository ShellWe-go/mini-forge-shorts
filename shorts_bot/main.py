"""தினசரி pipeline: கதை → படங்கள் → குரல் → video → (விருப்பம்) பதிவேற்றம்."""
import json
import shutil
import sys

from . import config, images, story as story_mod, video, voice


def main() -> int:
    work = config.OUT_DIR / "work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    print("1/4 கதை உருவாக்கம்")
    running, ep_no, total = story_mod.series_status()
    if running:
        print(f"   தொடர்: {config.SERIES_TITLE} episode {ep_no}/{total}")
        story = story_mod.generate_series_episode()
    else:
        print("   தினசரி தலைப்பு முறை (Mechanical explainers)")
        story = story_mod.generate_story(brief=config.TOPICS_BRIEF)
    print("   ", story["title_ta"])
    (config.OUT_DIR / "story.json").write_text(
        json.dumps(story, ensure_ascii=False, indent=2), encoding="utf-8")

    print("2/4 குரல்")
    voices = voice.generate_voice(story, work)

    print("3/4 படங்கள்")
    imgs = images.generate_images(story, work)

    print("4/4 video")
    final = config.OUT_DIR / "short.mp4"
    video.build_video(story, imgs, voices, work, final)
    print("   video தயார்:", final)

    story_mod.save_title(story["title_ta"])
    thumb = None
    try:
        thumb = video.make_thumbnail(imgs[0], config.OUT_DIR / "thumb.jpg")
    except Exception as e:  # thumbnail தோல்வி video-வைத் தடுக்காது
        print("thumbnail உருவாக்க முடியவில்லை:", e)

    if not config.PUBLISH:
        print("PUBLISH=false → பதிவேற்றம் இல்லை (draft). Actions artifact-ல் video-வைப் பார்க்கவும்.")
        return 0

    from . import publish
    report = publish.publish_all(final, story, thumb)
    (config.OUT_DIR / "publish_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    ok = bool(report) and all(v["ok"] for v in report.values())
    # YouTube வெற்றி என்றால் மட்டுமே அடுத்த episode-க்கு நகரும் (தோல்வியில் அதே episode மீண்டும்)
    yt_ok = report.get("youtube", {}).get("ok", False) if config.ENABLE_YOUTUBE else ok
    if "episode" in story and yt_ok:
        story_mod.mark_episode_done(story)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
