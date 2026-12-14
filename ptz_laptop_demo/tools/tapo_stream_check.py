"""TAPO STREAM CHECK - does the laptop receive the Tapo C200 picture, and are the faces big enough?

Run it AFTER aiming the camera with APP 6 and the Tapo phone app. Close the Tapo app's live view first
if the picture is slow (the C200 serves only a few live streams at once).

Shows the camera picture with every face found, its width in pixels and, if APP 3 is running, who it
is. Faces should be at least 80 px wide (40 px is the minimum for attendance). Q or Esc = exit.

    python tools\\tapo_stream_check.py              (stream1, 1920 x 1080)
    python tools\\tapo_stream_check.py --source tapo2   (stream2, 640 x 360)
    python tools\\tapo_stream_check.py --source rtsp://user:pass@192.168.1.50:554/stream1
"""
import argparse
import sys
import time
from pathlib import Path

import cv2
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import config  # noqa: E402
from common.face_engine import FaceEngine, draw_label  # noqa: E402
from common.sources import CameraFailure, FrameSource  # noqa: E402

WIN = "Tapo stream check"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default="tapo")
    ap.add_argument("--seconds", type=float, default=0, help="stop after N seconds (0 = press Q)")
    args = ap.parse_args()
    try:
        src = FrameSource(args.source)
    except CameraFailure as exc:
        sys.exit(f"Camera problem: {exc}")
    print(f"Connected: {src.name}")
    try:
        requests.get(f"{config.EDGE_URL}/api/health", timeout=2).raise_for_status()
        edge = True
        engine = FaceEngine(need_recogniser=True)
        print("APP 3 is running: faces are also identified.")
    except requests.RequestException:
        edge = False
        engine = FaceEngine(need_recogniser=False)
        print("APP 3 is not running: faces are only found, not identified.")
    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
    t0, n = time.time(), 0
    try:
        while True:
            try:
                frame, _ = src.read()
            except CameraFailure as exc:
                sys.exit(f"Camera problem: {exc}")
            n += 1
            faces = engine.detect(frame)
            names = []
            if edge and len(faces):
                vecs = [engine.embed(frame, f).tolist() for f in faces]
                names = requests.post(f"{config.EDGE_URL}/api/identify", json={"embeddings": vecs}, timeout=10).json()
            for i, f in enumerate(faces):
                x, y, w, h = [int(v) for v in f[:4]]
                big = min(w, h) >= 80
                ok = min(w, h) >= config.MIN_FACE_PX_ATTEND
                colour = (0, 190, 0) if big else (0, 215, 255) if ok else (0, 0, 230)
                who = ""
                if names:
                    r = names[i]
                    who = f" {r['student_id']} {r['score']:.2f}" if r["student_id"] else f" unknown {r['score']:.2f}"
                cv2.rectangle(frame, (x, y), (x + w, y + h), colour, 3)
                draw_label(frame, f"{w}px{who}", (x, max(y - 4, 22)), colour, 0.7, 2)
            fps = n / max(time.time() - t0, 1e-6)
            draw_label(frame, f"{src.name}  {fps:.1f} frames/s  faces {len(faces)}  "
                       f"(green >= 80 px good, yellow >= {config.MIN_FACE_PX_ATTEND} px usable, red too small)  "
                       f"Q = exit", (10, 34), (40, 40, 40), 0.7, 2)
            cv2.imshow(WIN, frame)
            if (cv2.waitKey(1) & 0xFF) in (ord("q"), ord("Q"), 27):
                break
            if args.seconds and time.time() - t0 > args.seconds:
                break
    finally:
        src.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
