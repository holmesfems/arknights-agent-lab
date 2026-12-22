"""First-run checks. No device connection unless --capture is explicitly requested."""

from __future__ import annotations

import argparse
import importlib
import json
import platform
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SAMPLE = ROOT / "knowledge/profiles/mumu-jp.json"
LOCAL = ROOT / "tmp/mumu-jp.local.json"


def check_packages():
    if sys.version_info < (3, 10):
        raise RuntimeError("Python 3.10 以降を使用してください")
    print(f"[OK] Python {platform.python_version()} ({sys.executable})")
    for package, minimum in (("PIL", (10, 0)), ("numpy", (1, 26)), ("cv2", (4, 9))):
        try:
            version = importlib.import_module(package).__version__
            if tuple(map(int, version.split(".")[:2])) < minimum:
                raise RuntimeError(f"{package} {version} は古いバージョンです")
        except (ImportError, OSError, RuntimeError) as exc:
            raise RuntimeError(
                f"{package} を確認できません ({exc})。同じ Python で "
                "-m pip install -r scripts/requirements.txt を実行してください"
            ) from exc
        print(f"[OK] {package} {version}")


def check_offline():
    import numpy as np
    from PIL import Image
    from chart import load_chart
    from state_detect import detect_state

    chart = load_chart(json.loads((HERE / "testdata/sample.chart.json").read_text(encoding="utf-8")))
    print(f"[OK] chart/1 サンプル {len(chart.steps)} ステップ")
    with Image.open(HERE / "testdata/state/m10.jpg") as image:
        state = detect_state(np.asarray(image.convert("RGB")), with_cards=False)
    if state["scene"] != "battle_paused" or state["cost"] != 30 or state["enemies"] != [0, 65]:
        raise RuntimeError(f"同梱画像の認識結果が想定外です。scripts/templates を確認してください {state}")
    print("[OK] 同梱画像を認識 一時停止中 / DP 30 / 撃破 0/65")


def init_profile(dest: Path):
    if dest.exists():
        print(f"[既存] 変更せず保持します {dest}")
        return
    data = SAMPLE.read_bytes()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)
    print(f"[作成] {dest} の mumu_root と mumu_index を自分の環境に合わせてください")


def check_video(path: Path):
    import cv2

    if not path.is_file():
        raise FileNotFoundError(path)
    video = cv2.VideoCapture(str(path))
    try:
        ok, frame = video.read()
        fps = video.get(cv2.CAP_PROP_FPS)
        if not ok or fps <= 0 or video.get(cv2.CAP_PROP_FRAME_COUNT) < 1:
            raise ValueError("動画の先頭、FPS、フレーム数を確認できません。MP4 の形式を確認してください")
        print(f"[OK] 動画の先頭 {frame.shape[1]}x{frame.shape[0]} / 録画 {fps:g} fps")
    finally:
        video.release()


def check_profile(path: Path):
    if sys.platform != "win32" or sys.maxsize <= 2**32:
        raise RuntimeError("MuMu 接続には Windows 版の 64 bit Python を使用してください")
    from ak_mumu import discover_mumu_paths
    from state_detect import hud_config, load_templates
    from step_ctrl import resolve_config

    cfg = resolve_config(argparse.Namespace(profile=str(path)))
    if cfg["backend"] != "mumu":
        raise ValueError("MuMu 用のプロファイルを指定してください")
    profile = cfg["profile"]
    if profile.get("calibrated_window_size") != [1600, 900]:
        raise ValueError("日本版の入門手順は 1600x900 用です。MuMu 側の解像度も確認してください")
    if cfg["mumu_index"] < 0 or cfg["mumu_display_id"] < 0:
        raise ValueError("mumu_index と mumu_display_id には 0 以上の整数を指定してください")
    templates = load_templates(hud_config(profile)["template_dir"])
    missing = {"btn_play", "btn_pause", "spd_1x", "spd_2x", "spd_slow", "card_cost_icon"} - templates.buttons.keys()
    if missing or not templates.glyphs:
        raise ValueError(f"HUD 素材が不足しています。数字とボタンを確認してください {sorted(missing)}")
    paths = discover_mumu_paths(cfg["mumu_root"])
    dll = Path(cfg["dll_path"] or paths["dll_path"])
    if not dll.is_file():
        raise FileNotFoundError(dll)
    print(f"[OK] MuMu index={cfg['mumu_index']} display={cfg['mumu_display_id']} / {dll}")
    return cfg


def capture(cfg, dest: Path):
    from ak_backend import open_backend
    from PIL import Image
    from state_detect import detect_state

    if dest.suffix.lower() != ".png" or dest.exists():
        raise ValueError("保存先は既存ファイルと重ならない .png を指定してください")
    with open_backend(cfg) as backend:
        frame = backend.capture_full()
    height, width = frame.shape[:2]
    if (width, height) != (1600, 900):
        raise ValueError(f"取得サイズ {width}x{height}。MuMu の解像度を 1600x900 に設定してください")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        Image.fromarray(frame).save(stream, format="PNG")
    state = detect_state(frame, cfg["profile"], with_cards=False)
    print(f"[OK] 画面を 1 枚保存 {dest}")
    print(json.dumps(state, ensure_ascii=False))
    print("画像の向き・対象インスタンス・認識結果を目視で確認してください。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="初回診断。ゲームへの入力は行いません。")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--init-jp", action="store_true", help="tmp/mumu-jp.local.json を新規作成")
    group.add_argument("--profile", type=Path, help="MuMu の設定、HUD 素材、DLL の存在を確認")
    parser.add_argument("--capture", type=Path, metavar="PNG", help="--profile の端末に接続し画面を 1 枚保存")
    parser.add_argument("--video", type=Path, help="参考動画の先頭を読み取り")
    args = parser.parse_args(argv)
    if args.capture and not args.profile:
        parser.error("--capture には --profile が必要です")
    try:
        check_packages()
        check_offline()
        if args.video:
            check_video(args.video)
        if args.init_jp:
            init_profile(LOCAL)
        if args.profile:
            cfg = check_profile(args.profile)
            if args.capture:
                capture(cfg, args.capture)
        if not args.capture:
            print("端末には接続していません。次の手順は docs/getting-started.md を参照してください。")
    except Exception as exc:
        print(f"[NG] {exc}", file=sys.stderr)
        if args.profile:
            print("プロファイルのパス、JSON、MuMu のインストール先と番号を確認してください。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
