"""Start/stop OBS recording over obs-websocket (v5) for posting-quality video.

python obs_rec.py status        # connection check, current scene and output settings
python obs_rec.py start         # start recording
python obs_rec.py stop          # stop recording, print the saved file path

The password never appears in code, logs or chat. It is read from
  OBS_WS_PASSWORD (environment variable), or else
  tmp/cc/obs_ws_password.txt (one line; tmp/ is git-ignored)
Other settings: OBS_WS_HOST (default 127.0.0.1), OBS_WS_PORT (default 4455).
"""
import os
import sys
from pathlib import Path

import obsws_python as obs

ROOT = Path(__file__).resolve().parents[2]
PW_FILE = ROOT / "tmp/cc/obs_ws_password.txt"


def password():
    pw = os.environ.get("OBS_WS_PASSWORD")
    if pw is None and PW_FILE.exists():
        pw = PW_FILE.read_text(encoding="utf-8-sig").strip()
    return pw or ""


def client():
    return obs.ReqClient(
        host=os.environ.get("OBS_WS_HOST", "127.0.0.1"),
        port=int(os.environ.get("OBS_WS_PORT", "4455")),
        password=password(),
        timeout=5,
    )


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    c = client()
    if cmd == "status":
        v = c.get_version()
        s = c.get_current_program_scene()
        vs = c.get_video_settings()
        r = c.get_record_status()
        print(f"OBS {v.obs_version}, websocket {v.obs_web_socket_version}")
        print(f"scene: {s.scene_name}")
        print(f"output: {vs.output_width}x{vs.output_height} @ {vs.fps_numerator / vs.fps_denominator:.2f} fps")
        print(f"recording: {r.output_active}")
        print(f"record dir: {c.get_record_directory().record_directory}")
    elif cmd == "start":
        c.start_record()
        print("recording started")
    elif cmd == "stop":
        r = c.stop_record()
        print(f"saved: {r.output_path}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
