"""Picture sources: the live laptop webcam, a Tapo Wi-Fi camera (RTSP), OR sample photos / videos."""
import os
import threading
import time
from pathlib import Path
from urllib.parse import quote

# Wi-Fi cameras: RTSP over TCP is far more reliable than UDP (no torn / grey frames).
os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")

import cv2  # noqa: E402

from . import config  # noqa: E402
from .face_engine import open_camera  # noqa: E402

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXT = {".mp4", ".avi", ".mov", ".mkv", ".wmv"}


class CameraFailure(Exception):
    """The camera cannot be opened or stopped giving pictures."""


def list_images(folder):
    return sorted(p for p in Path(folder).iterdir() if p.suffix.lower() in IMAGE_EXT)


def tapo_url(stream=None):
    """rtsp://user:password@IP:554/stream1 built from tapo_camera.txt (password is URL-encoded)."""
    if not (config.TAPO_IP and config.TAPO_USER and config.TAPO_PASSWORD) or "your_camera" in config.TAPO_USER:
        raise CameraFailure(f"Tapo camera not set up: copy tapo_camera_example.txt to {config.TAPO_FILE.name} "
                            f"and fill in TAPO_IP, TAPO_USER and TAPO_PASSWORD (the Tapo app's Camera Account).")
    return (f"rtsp://{quote(config.TAPO_USER, safe='')}:{quote(config.TAPO_PASSWORD, safe='')}@"
            f"{config.TAPO_IP}:{config.TAPO_PORT}/{stream or config.TAPO_STREAM}")


def safe_url(url):
    """The RTSP address without the password, for messages and the screen."""
    if "@" in url:
        head, tail = url.split("://", 1)
        return f"{head}://***@{tail.split('@', 1)[1]}"
    return url


class RtspReader:
    """Reads an RTSP camera in a background thread and always hands out the NEWEST frame.

    OpenCV queues RTSP frames; if face recognition is slower than the camera, a plain read() returns
    pictures that are seconds old. Here the thread keeps only the latest frame, and reconnects if the
    Wi-Fi drops. CameraFailure is raised if no new frame arrives for `timeout` seconds."""

    def __init__(self, url, timeout=10.0, retries=3):
        self.url, self.timeout, self.retries = url, timeout, retries
        self.frame, self.count, self.error = None, 0, None
        self.lock, self.stop = threading.Lock(), threading.Event()
        self.cap = self._open()
        ok, frame = self.cap.read()
        if not ok:
            self.cap.release()
            raise CameraFailure(f"camera {safe_url(url)} opened but sent no picture")
        self.frame, self.count = frame, 1
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _open(self):
        cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
        if hasattr(cv2, "CAP_PROP_OPEN_TIMEOUT_MSEC"):
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, self.timeout * 1000)
            cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, self.timeout * 1000)
        if not cap.isOpened():
            raise CameraFailure(f"cannot open {safe_url(self.url)}: check the IP address, the camera account, "
                                f"that the laptop and the camera are on the same Wi-Fi, and that the Tapo app "
                                f"is not in Privacy Mode")
        return cap

    def _run(self):
        failures = 0
        while not self.stop.is_set():
            ok, frame = self.cap.read()
            if ok:
                failures = 0
                with self.lock:
                    self.frame, self.count = frame, self.count + 1
                continue
            failures += 1
            if failures > self.retries:
                self.error = "the camera stopped sending pictures (Wi-Fi or power?)"
                return
            print(f"  camera: no picture, reconnecting ({failures}/{self.retries}) ...")
            self.cap.release()
            time.sleep(2)
            try:
                self.cap = self._open()
            except CameraFailure as exc:
                self.error = str(exc)

    def read(self, last_count):
        """Wait for a frame newer than last_count. Returns (frame, count)."""
        t0 = time.time()
        while time.time() - t0 < self.timeout:
            with self.lock:
                if self.count > last_count:
                    return self.frame.copy(), self.count
            if self.error and not self.thread.is_alive():
                raise CameraFailure(self.error)
            time.sleep(0.01)
        raise CameraFailure(self.error or f"no new picture from the camera for {self.timeout:.0f} s")

    def release(self):
        self.stop.set()
        self.thread.join(timeout=3)
        self.cap.release()


class FrameSource:
    """Gives frames one by one from:
       * "camera" or a number  -> live webcam (the PTZ camera stand-in)
       * a picture file        -> that picture, repeated `hold` times
       * a folder of pictures  -> each picture in turn, each repeated `hold` times
       * a video file          -> its frames
       * "tapo"                -> the Tapo C200 Wi-Fi camera (RTSP, settings in tapo_camera.txt)
       * "tapo2"               -> the same camera, small stream2 (640 x 360)
       * "rtsp://..."          -> any RTSP camera
       * "fail"                -> a camera that is broken (to demonstrate the RF reader fallback)
    """

    def __init__(self, source="camera", hold=15, fps=10):
        self.hold, self.delay = max(1, hold), 1.0 / fps
        self.cap, self.images, self.live, self.rtsp, self._rtsp_count = None, [], False, None, 0
        src = str(source)
        if src.lower() in ("fail", "none", "broken"):
            raise CameraFailure("camera simulated as failed")
        if src.lower() in ("tapo", "tapo1", "tapo2") or src.lower().startswith("rtsp://"):
            url = src if src.lower().startswith("rtsp://") else tapo_url("stream2" if src.lower() == "tapo2" else None)
            self.rtsp = RtspReader(url)
            self.live = True
            h, w = self.rtsp.frame.shape[:2]
            self.name = f"Tapo RTSP {config.TAPO_IP or safe_url(url)} {w}x{h}" if not src.startswith("rtsp") \
                else f"RTSP {safe_url(url)} {w}x{h}"
        elif src.lower() == "camera" or src.isdigit():
            try:
                self.cap = open_camera(0 if src.lower() == "camera" else int(src))
            except SystemExit as exc:
                raise CameraFailure(str(exc)) from None
            self.live, self.name = True, "live webcam"
        else:
            p = Path(src)
            if p.is_dir():
                self.images = list_images(p)
                if not self.images:
                    raise SystemExit(f"No pictures found in folder {p}")
                self.name = f"{len(self.images)} sample photos in {p}"
            elif p.suffix.lower() in IMAGE_EXT:
                self.images, self.name = [p], f"sample photo {p.name}"
            elif p.suffix.lower() in VIDEO_EXT:
                self.cap, self.name = cv2.VideoCapture(str(p)), f"sample video {p.name}"
                if not self.cap.isOpened():
                    raise SystemExit(f"Cannot open video {p}")
            else:
                raise SystemExit(f"Source not found or not supported: {src}")
        self._i = 0
        self._cache = None

    def read(self):
        """Return (frame, label) or (None, None) at the end of the photos / video."""
        if self.rtsp is not None:
            frame, self._rtsp_count = self.rtsp.read(self._rtsp_count)
            return frame, self.name
        if self.cap is not None:
            ok, frame = self.cap.read()
            if self.live and not ok:
                raise CameraFailure("camera stopped giving pictures")
            if not self.live:
                time.sleep(self.delay)
            return (frame, self.name) if ok else (None, None)
        idx = self._i // self.hold
        if idx >= len(self.images):
            return None, None
        if self._i % self.hold == 0:
            self._cache = cv2.imread(str(self.images[idx]))
            if self._cache is None:
                raise SystemExit(f"Cannot read picture {self.images[idx]}")
        self._i += 1
        time.sleep(self.delay)
        return self._cache.copy(), self.images[idx].name

    def release(self):
        if self.rtsp is not None:
            self.rtsp.release()
        if self.cap is not None:
            self.cap.release()
