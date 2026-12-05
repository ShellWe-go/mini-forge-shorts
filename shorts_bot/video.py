"""ffmpeg மூலம் 1080x1920 video: படம் + zoom + தமிழ் subtitles + குரல்."""
import subprocess
from pathlib import Path

from . import config

FPS = 30
PAD = 0.5  # ஒவ்வொரு காட்சிக்குப் பின் சிறு இடைவெளி (வினாடி)


def _ass_time(t: float) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _chunks(text: str, size: int = 4) -> list[str]:
    words = text.split()
    return [" ".join(words[i:i + size]) for i in range(0, len(words), size)] or [text]


def write_ass(text: str, total: float, dest: Path) -> None:
    chunks = _chunks(text)
    weights = [max(len(c), 1) for c in chunks]
    speech = max(total - PAD, 0.5)
    t = 0.0
    lines = []
    for c, w in zip(chunks, weights):
        d = speech * w / sum(weights)
        lines.append(f"Dialogue: 0,{_ass_time(t)},{_ass_time(t + d)},Default,,0,0,0,,{c}")
        t += d
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Default,{config.SUB_FONT},68,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,5,2,2,60,60,300,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    dest.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def _run(cmd: list[str], cwd: Path) -> None:
    # cwd = workdir: subtitles filter கோப்புப் பெயரை அங்கிருந்து எடுக்கும்
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg தோல்வி:\n{r.stderr[-1500:]}")


def build_video(story: dict, images: list[Path], voices: list[tuple[Path, float]],
                workdir: Path, final: Path, fontsdir: str | None = None) -> Path:
    workdir = workdir.resolve()
    clips = []
    for i, (scene, img, (voice, dur)) in enumerate(zip(story["scenes"], images, voices)):
        total = dur + PAD
        frames = int(total * FPS) + 1
        write_ass(scene["narration_ta"], total, workdir / f"sub_{i:02d}.ass")
        sub = f"ass=sub_{i:02d}.ass" + (f":fontsdir={fontsdir}" if fontsdir else "")
        zexpr = "min(1+0.0009*on,1.18)" if i % 2 == 0 else "max(1.18-0.0009*on,1.0)"
        vf = (
            "scale=1080:1920:flags=lanczos,"
            f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={frames}:s=1080x1920:fps={FPS},{sub},format=yuv420p"
        )
        clip = workdir / f"clip_{i:02d}.mp4"
        _run([
            "ffmpeg", "-y", "-loop", "1", "-i", str(img.resolve()), "-i", str(voice.resolve()),
            "-vf", vf, "-af", f"apad=pad_dur={PAD},aresample=44100",
            "-t", f"{total:.2f}", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
            str(clip),
        ], workdir)
        clips.append(clip)

    listfile = workdir / "clips.txt"
    listfile.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile),
          "-c", "copy", "-movflags", "+faststart", str(final.resolve())], workdir)
    return final


def make_thumbnail(image: Path, dest: Path) -> Path:
    """செங்குத்துப் படத்தை 1280x720 thumbnail ஆக (மங்கலான பின்னணியுடன்) மாற்றும்."""
    vf = ("split[a][b];[a]scale=1280:720:force_original_aspect_ratio=increase,"
          "crop=1280:720,boxblur=25[bg];[b]scale=-2:720[fg];[bg][fg]overlay=(W-w)/2:0")
    _run(["ffmpeg", "-y", "-i", str(image.resolve()), "-filter_complex", vf,
          "-frames:v", "1", "-q:v", "3", str(dest.resolve())], dest.parent.resolve())
    return dest
