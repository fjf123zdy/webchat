#!/usr/bin/env python3
"""Compose a 16:9 narration video from stills, TTS audio, and VTT subs."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLIDES_SRC = Path("/opt/cursor/artifacts/assets")
SLIDES = ROOT / "slides"
CLIPS = ROOT / "clips"
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
AUDIO = ROOT / "narration.mp3"
VTT = ROOT / "narration.vtt"
ASS = ROOT / "narration.ass"
OUT = ROOT / "quota-scheme-2026.mp4"
POSTER = ROOT / "poster.jpg"

SEGMENTS = [
    # start, end, image, kenburns, kicker, title
    (0.000, 37.112, "slide-01-cover.png", "in", "低碳政策解读", "全国碳市场配额方案正式落地"),
    (37.112, 60.775, "slide-02-power.png", "pan", "政策背景", "四大行业进入可测算履约阶段"),
    (60.775, 86.795, "slide-04-market.png", "in", "核心信号", "免费分配为基调，有偿接口已预留"),
    (86.795, 113.738, "slide-03-industry.png", "pan", "核心信号", "发电看基准，钢铁水泥铝看绩效"),
    (113.738, 148.477, "slide-02-power.png", "in2", "影响解读", "基准微调收紧，偏离度决定盈缺"),
    (148.477, 181.416, "slide-05-close.png", "in", "结语", "把规则读成行动清单"),
]


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def vtt_ts_to_ass(ts: str) -> str:
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return f"{int(h)}:{m}:{s}.{ms[:2]}"


def convert_vtt_to_ass(vtt_path: Path, ass_path: Path) -> None:
    text = vtt_path.read_text(encoding="utf-8")
    events: list[str] = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2 or "-->" not in lines[0] and (len(lines) < 3):
            # skip header / index-only
            if len(lines) >= 3 and "-->" in lines[1]:
                timing = lines[1]
                payload = "".join(lines[2:])
            else:
                continue
        else:
            if "-->" in lines[0]:
                timing = lines[0]
                payload = "".join(lines[1:])
            else:
                timing = lines[1]
                payload = "".join(lines[2:])
        start, end = [p.strip() for p in timing.split("-->")]
        payload = payload.replace("{", "(").replace("}", ")")
        payload = payload.replace("\\", "\\\\")
        payload = payload.replace("\n", "\\N")
        events.append(
            f"Dialogue: 0,{vtt_ts_to_ass(start)},{vtt_ts_to_ass(end)},Default,,0,0,0,,{payload}"
        )

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,WenQuanYi Micro Hei,40,&H00FFFFFF,&H000000FF,&HAA1A140A,&H80000000,0,0,0,0,100,100,0,0,1,3,0,2,90,90,64,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def zoom_expr(kind: str) -> str:
    if kind == "pan":
        return "min(1.04+0.00018*on,1.12)"
    if kind == "in2":
        return "min(1.06+0.00022*on,1.14)"
    return "min(1.0+0.00028*on,1.12)"


def x_expr(kind: str) -> str:
    if kind == "pan":
        return "iw/2-(iw/zoom/2)+on*0.35"
    if kind == "in2":
        return "iw/2-(iw/zoom/2)-on*0.18"
    return "iw/2-(iw/zoom/2)"


def make_clip(idx: int, start: float, end: float, image: str, kind: str, kicker: str, title: str) -> Path:
    duration = round(end - start, 3)
    frames = max(int(round(duration * 30)), 2)
    src = SLIDES / image
    dest = CLIPS / f"clip-{idx:02d}.mp4"
    vf = (
        f"scale=3840:2160:force_original_aspect_ratio=increase,"
        f"crop=3840:2160,"
        f"zoompan=z='{zoom_expr(kind)}':x='{x_expr(kind)}':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s=1920x1080:fps=30,"
        f"eq=brightness=-0.06:saturation=0.92,"
        f"drawbox=x=0:y=0:w=1920:h=1080:color=black@0.28:t=fill,"
        f"drawbox=x=0:y=0:w=8:h=1080:color=0x3D9B6A@0.95:t=fill,"
        f"drawtext=fontfile={FONT}:text='{kicker}':fontsize=28:fontcolor=0xA8E6C3:"
        f"x=56:y=48,"
        f"drawtext=fontfile={FONT}:text='{title}':fontsize=46:fontcolor=white:"
        f"x=56:y=92,"
        f"format=yuv420p"
    )
    run(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-framerate",
            "1",
            "-t",
            "1",
            "-i",
            str(src),
            "-vf",
            vf,
            "-frames:v",
            str(frames),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            str(dest),
        ]
    )
    return dest


def main() -> None:
    SLIDES.mkdir(parents=True, exist_ok=True)
    CLIPS.mkdir(parents=True, exist_ok=True)
    for name in {seg[2] for seg in SEGMENTS}:
        shutil.copy2(SLIDES_SRC / name, SLIDES / name)

    convert_vtt_to_ass(VTT, ASS)

    clips: list[Path] = []
    for i, seg in enumerate(SEGMENTS, start=1):
        clips.append(make_clip(i, *seg))

    concat_list = ROOT / "concat.txt"
    concat_list.write_text("".join(f"file '{c.resolve()}'\n" for c in clips), encoding="utf-8")
    concat_mp4 = ROOT / "concat.mp4"
    run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-c",
            "copy",
            str(concat_mp4),
        ]
    )

    run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(concat_mp4),
            "-i",
            str(AUDIO),
            "-vf",
            f"ass={ASS}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(OUT),
        ]
    )

    run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(SLIDES / "slide-01-cover.png"),
            "-vf",
            "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
            "-q:v",
            "3",
            "-frames:v",
            "1",
            str(POSTER),
        ]
    )
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
