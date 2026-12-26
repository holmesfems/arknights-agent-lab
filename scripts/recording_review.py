"""Make a local, seekable review page from finished BattleRecording folders."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
from urllib.parse import quote

import cv2

from compare_runs import Movie


def video_info(path):
    cap = cv2.VideoCapture(str(path))
    try:
        return int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), cap.get(cv2.CAP_PROP_FPS)
    finally:
        cap.release()


def playback_copy(movie: Movie) -> Path:
    """Preserve frame indices. Never replace the source or an existing copy."""
    path = movie.path.with_name("review.mp4")

    def validate(p):
        n, fps = video_info(p)
        if n != movie.count or not math.isclose(fps, movie.fps, abs_tol=.001):
            raise ValueError(f"映像のフレーム数またはfpsが異なります。 {p}")

    if path.exists():
        if movie.path.stat().st_mtime_ns > path.stat().st_mtime_ns:
            raise ValueError(f"元の録画が新しくなっています。既存のコピーを確認してください。 {path}")
        validate(path)
        return path
    binary = shutil.which("ffmpeg")
    if not binary:
        try:
            from imageio_ffmpeg import get_ffmpeg_exe
        except ImportError as e:
            raise RuntimeError("閲覧用変換には ffmpeg または imageio-ffmpeg が必要です。") from e
        binary = get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        part = Path(tmp) / "video.mp4"
        subprocess.run([
            binary, "-nostdin", "-n", "-loglevel", "error", "-i", str(movie.path),
            "-map", "0:v:0", "-an", "-map_metadata", "-1", "-c:v", "libx264",
            "-threads", "3", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-g", str(max(1, round(movie.fps * 2))), "-movflags", "+faststart", str(part)
        ], check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        validate(part)
        part.rename(path)
    return path


def read_clip(folder: Path, root: Path, notes: dict, *, convert=True):
    meta = json.loads((folder / "battle.meta.json").read_text(encoding="utf-8-sig"))
    movie = Movie(folder / "battle.mp4")
    try:
        if not movie.times or movie.count != meta["written"] or meta["writer_error"]:
            raise ValueError(f"録画またはフレーム一覧が不完全です。 {folder}")
        key = folder.resolve().relative_to(root.resolve()).as_posix()
        info = notes.get(key, {})
        events = []
        for line in (folder / "index.jsonl").read_text(encoding="utf-8-sig").splitlines():
            rec = json.loads(line)
            t = rec["wall_s"]
            if not math.isfinite(t) or t < 0:
                raise ValueError(f"操作時刻が不正です。 {folder}")
            events.append(dict(frame=movie.nearest(t), wall=t, kind=rec.get("kind", "step"),
                               label=rec["label"], cost=rec.get("cost"), kills=rec.get("enemies"),
                               life=rec.get("life"), slots=rec.get("slots")))
        for frame, label in info.get("highlights", []):
            if type(frame) is not int or not 0 <= frame < movie.count:
                raise ValueError(f"録画範囲外のしおりです。 {key} F{frame}")
            events.append(dict(frame=frame, wall=movie.time(frame), kind="note", label=label))
        events.sort(key=lambda e: e["wall"])
        video = playback_copy(movie) if convert else movie.path
        return dict(title=info.get("title", key), key=key, src=quote(video.relative_to(root.resolve()).as_posix()),
                    fps=movie.fps, frames=movie.count, times=movie.times, events=events,
                    dropped=meta["dropped"], gap=meta.get("max_gap_sec"))
    finally:
        movie.cap.release()


def render(clips: list[dict]) -> str:
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    data = json.dumps(clips, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return template.replace("/*RECORDINGS*/", data.replace("<", "\\u003c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="parent of the recording folders")
    parser.add_argument("folders", nargs="*", help="folders relative to root, in playback order")
    parser.add_argument("--notes", type=Path, help="titles and highlights, indexed by folder")
    parser.add_argument("--no-convert", action="store_true", help="use original MP4 if supported by player")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    folders = [root / f for f in args.folders] or sorted(p.parent for p in root.glob("*/battle.meta.json"))
    if not folders:
        parser.error("録画終了済みのフォルダーがありません。")
    notes = json.loads(args.notes.read_text(encoding="utf-8-sig")) if args.notes else {}
    clips = [read_clip(f, root, notes, convert=not args.no_convert) for f in folders]
    output = root / "recording-review.html"
    output.write_text(render(clips), encoding="utf-8")
    print(f"{output} ({len(clips)} 本)")


if __name__ == "__main__":
    main()
