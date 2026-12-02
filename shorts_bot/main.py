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
    story = story_mod.generate_story()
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

    if not config.PUBLISH:
        print("PUBLISH=false → பதிவேற்றம் இல்லை (draft). Actions artifact-ல் video-வைப் பார்க்கவும்.")
        return 0

    from . import publish
    report = publish.publish_all(final, story)
    (config.OUT_DIR / "publish_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return 0 if report and all(v["ok"] for v in report.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
