"""Local-only paired frame review for MuMu recordings and a reference movie."""
import argparse
import bisect
import csv
import hashlib
import json
import math
import os
import secrets
import threading
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
CC = ROOT / "tmp/cc"
DEFAULT = ROOT / "tmp/reference.mp4"
CATEGORIES = ["操作・配置", "コスト・SP", "誘導・起爆", "敵の経路", "攻撃・状態異常", "撃破・漏れ", "その他"]


class Movie:
    def __init__(self, path):
        self.path = path.resolve(strict=True)
        self.cap = cv2.VideoCapture(str(self.path))
        self.count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        if not self.cap.isOpened() or not self.count or not self.fps > 0:
            raise ValueError(f"録画を読み込めません。録画終了後に開いてください。 {path}")
        self.lock = threading.Lock()
        self.cache = OrderedDict()
        self.next = 0
        self.times = []
        log = self.path.with_suffix(".frames.csv")
        if log.exists():
            with log.open(encoding="utf-8-sig", newline="") as f:
                for i, row in enumerate(csv.DictReader(f)):
                    t = float(row["elapsed_sec"])
                    if i != int(row["frame"]) or not math.isfinite(t) or (i and t <= self.times[-1]):
                        break
                    self.times.append(t)
            if len(self.times) != self.count:
                self.times = []
        self.info = dict(name=self.path.name if self.path.name != "battle.mp4" else self.path.parent.name,
                         count=self.count, fps=self.fps, times=self.times)

    def time(self, n):
        return self.times[n] if self.times else n / self.fps

    def nearest(self, t):
        if not self.times:
            return max(0, min(self.count - 1, round(t * self.fps)))
        i = bisect.bisect_left(self.times, t)
        return min((max(0, i-1), min(self.count-1, i)), key=lambda n: abs(self.time(n)-t))

    def events(self):
        log = self.path.with_name("index.jsonl")
        if self.path.name != "battle.mp4" or not log.exists():
            return []
        rows = []
        for line in log.read_text(encoding="utf-8-sig").splitlines():
            r = json.loads(line)
            if "wall_s" not in r:
                continue
            t = self.nearest(r["wall_s"])
            if "label" in r:
                rows.append([t, f"{r['wall_s']:.2f}s  {r['label']}"])
                continue
            kills = (r.get("enemies") or ["?"])[0]
            rows.append([t, f"{r.get('game_t','?')}s  {r.get('id','')}  ·  {kills}撃破  DP {r.get('cost','?')}"])
        return rows

    def frame(self, n):
        if not 0 <= n < self.count:
            raise ValueError("frame")
        with self.lock:
            if n not in self.cache:
                if n < self.next or n > self.next + 24:
                    if not self.cap.set(cv2.CAP_PROP_POS_FRAMES, n):
                        raise ValueError("seek")
                    self.next = n
                while self.next < n:
                    if not self.cap.grab():
                        raise ValueError("skip")
                    self.next += 1
                ok, frame = self.cap.read()
                self.next += 1
                if not ok:
                    raise ValueError("decode")
                ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
                if not ok:
                    raise ValueError("encode")
                self.cache[n] = encoded.tobytes()
                if len(self.cache) > 60:
                    self.cache.popitem(last=False)
            return self.cache[n]


def check(doc, movies):
    def pair(pos):
        return (isinstance(pos, list) and len(pos) == 2 and
                all(type(n) is int and 0 <= n < m.count for n, m in zip(pos, movies)))
    if not isinstance(doc, dict) or not all(isinstance(doc.get(k), list) for k in ("anchors", "notes")):
        raise ValueError("format")
    last = [-1, -1]
    for a in doc["anchors"]:
        if not pair(a) or any(x <= y for x, y in zip(a, last)):
            raise ValueError("anchor order")
        last = a
    for item in doc["notes"]:
        if (not pair(item["at"]) or item["kind"] not in CATEGORIES or
                not isinstance(item["text"], str) or not 1 <= len(item["text"].strip()) <= 2000):
            raise ValueError("note")
        if len(item["pins"]) != 2:
            raise ValueError("pin")
        for pin in item["pins"]:
            if pin is not None and (len(pin) != 2 or not all(0 <= x <= 1 for x in pin)):
                raise ValueError("point")


def serve(paths, out, launch, port):
    movies = [Movie(path) for path in paths]
    identity = [(str(m.path), m.path.stat().st_size, m.path.stat().st_mtime_ns) for m in movies]
    key = hashlib.sha256(repr(identity).encode()).hexdigest()[:12]
    folder = out / key
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / "review.json"
    state = dict(anchors=[], notes=[], revision=0)
    if file.exists():
        state = json.loads(file.read_text(encoding="utf8"))
        check(state, movies)
    token = "/" + secrets.token_urlsafe(18) + "/"
    lock = threading.Lock()
    ref = movies[0]
    cues = [(9.60, "開幕"), (21.55, "銀灰"), (25.9, "バグパイプ"), (36.2, "初回印字"),
            (40.6, "ケルシー配置"), (44.9, "マントラ配置"), (46.6, "ケルシー S2"),
            (48.93, "猫① 配置"), (50.6, "猫① 起爆"), (53.3, "マントラ S3"),
            (56.0, "イネス S2"), (60.8, "9撃破"), (62.3, "左上の財を抜く"),
            (69.4, "アスカロン配置"), (72.95, "財を右隣へ"), (83.9, "猫② 配置"),
            (96.7, "右の兵を抜く"), (104.7, "ケルシー S2"), (109.8, "イネス S2"),
            (121.6, "バグパイプ再配置"), (129.2, "猫③ 配置"), (141.2, "マントラ S3")]
    # These annotations only match the original recording, not a user's reference.mp4.
    left = [[ref.nearest(t), label] for t, label in cues] if ref.path.name == "39810040170-1-192.mp4" else ref.events()
    meta = dict(movies=[m.info for m in movies], cues=[left, movies[1].events()],
                folder=str(folder), categories=CATEGORIES)
    # Read-only comparison bookmarks are separate from the reviewer's own notes.
    chapter_file = folder / "chapters.json"
    if chapter_file.exists():
        chapters = json.loads(chapter_file.read_text(encoding="utf8"))
        meta["chapters"] = [
            c for c in chapters
            if isinstance(c, dict) and isinstance(c.get("label"), str) and
            isinstance(c.get("at"), list) and len(c["at"]) == 2 and
            all(type(n) is int and 0 <= n < m.count for n,m in zip(c["at"], movies))
        ]

    def persist(doc):
        check(doc, movies)
        clean = dict(revision=state["revision"]+1, sources=[str(m.path) for m in movies],
                     anchors=doc["anchors"], notes=doc["notes"])
        for item in clean["notes"]:
            item["seconds"] = [round(m.time(n), 5) for m, n in zip(movies, item["at"])]
        temp = file.with_suffix(".tmp")
        temp.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf8")
        os.replace(temp, file)
        state.update(clean)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, data, mime="application/json", code=200):
            if not isinstance(data, bytes):
                data = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def route(self):
            if self.headers.get("Host") != host or not self.path.startswith(token):
                raise ValueError("invalid route")
            return self.path[len(token):]

        def do_GET(self):
            try:
                path = self.route()
                if not path:
                    return self.send(Path(__file__).with_name("compare_runs.html").read_bytes(), "text/html; charset=utf-8")
                if path == "meta":
                    with lock:
                        return self.send(dict(meta, state=state))
                if path.startswith(("frame/0/", "frame/1/")):
                    _, side, n = path.split("/")
                    return self.send(movies[int(side)].frame(int(n)), "image/jpeg")
                self.send({}, code=404)
            except (ValueError, cv2.error):
                self.send({}, code=400)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_POST(self):
            try:
                if (self.route() != "save" or self.headers.get("Origin") != "http://"+host or
                        self.headers.get("Content-Type") != "application/json"):
                    raise ValueError("request")
                size = int(self.headers["Content-Length"])
                if not 0 < size <= 4_000_000:
                    raise ValueError("size")
                doc = json.loads(self.rfile.read(size))
                with lock:
                    if doc["revision"] != state["revision"]:
                        return self.send({}, code=409)
                    persist(doc)
                    self.send(state)
            except (TypeError, KeyError, ValueError, OSError):
                self.send({}, code=400)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    host = "127.0.0.1:" + str(server.server_port)
    url = "http://" + host + token
    print(url, str(folder), "終了は Ctrl+C", sep="\n", flush=True)
    if launch:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        for movie in movies:
            movie.cap.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recording", nargs="?", type=Path)
    parser.add_argument("reference", nargs="?", type=Path, default=DEFAULT)
    parser.add_argument("--out", type=Path, default=CC/"reviews")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    recording = args.recording
    if not recording:
        recording = max((p for p in (CC/"film").glob("*/battle.mp4") if p.with_suffix(".meta.json").exists()),
                        key=lambda p: p.stat().st_mtime_ns, default=None)
    if not recording:
        parser.error("比較する実機録画を指定してください")
    if not recording.is_file():
        parser.error(f"実機録画が見つかりません {recording}")
    if not args.reference.is_file():
        parser.error(f"参考動画が見つかりません {args.reference}。第2引数に動画を指定するか、tmp/reference.mp4 に置いてください")
    serve([args.reference, recording], args.out, not args.no_browser, args.port)
