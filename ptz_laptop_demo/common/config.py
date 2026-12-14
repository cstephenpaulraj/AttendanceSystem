"""Shared settings for the four PTZ laptop demo apps.

Every value can be overridden with an environment variable of the same name,
for example:  set EDGE_PORT=9002
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent      # ...\ptz_laptop_demo
MODELS_DIR = BASE_DIR / "models"
DATA_DIR = BASE_DIR / "data"


def _env(name, default, cast=str):
    value = os.environ.get(name)
    return cast(value) if value not in (None, "") else default


# ---- Face models (OpenCV Zoo: YuNet = MIT licence, SFace = Apache-2.0) ----
DETECTOR_MODEL = MODELS_DIR / "face_detection_yunet_2023mar.onnx"
RECOGNISER_MODEL = MODELS_DIR / "face_recognition_sface_2021dec.onnx"

# ---- Network (everything runs on this laptop, so 127.0.0.1) ----
OFFICE_HOST = _env("OFFICE_HOST", "127.0.0.1")
OFFICE_PORT = _env("OFFICE_PORT", 8001, int)
EDGE_HOST = _env("EDGE_HOST", "127.0.0.1")
EDGE_PORT = _env("EDGE_PORT", 8002, int)
OFFICE_URL = _env("OFFICE_URL", f"http://{OFFICE_HOST}:{OFFICE_PORT}")
EDGE_URL = _env("EDGE_URL", f"http://{EDGE_HOST}:{EDGE_PORT}")
# Shared key the Enrolment Converter must present to push faces to the Edge AI.
EDGE_PUSH_KEY = _env("EDGE_PUSH_KEY", "ptz-demo-key")
# Key the college central system must present to send sessions / student lists and pull attendance.
COLLEGE_API_KEY = _env("COLLEGE_API_KEY", "college-demo-key")
HALL = _env("HALL", "Hall 1")                  # the hall this Edge AI demo plays


def _accounts(text):
    """'STAFF01:1111,STAFF02:2222' -> {'STAFF01': '1111', 'STAFF02': '2222'}"""
    out = {}
    for item in text.split(","):
        if ":" in item:
            k, v = item.split(":", 1)
            out[k.strip().upper()] = v.strip()
    return out


# ---- People (demo accounts; the real system uses the college login with roles) ----
# College staff who supervise enrolment on the dedicated college phone, and approve deletions.
STAFF_ACCOUNTS = _accounts(_env("STAFF_ACCOUNTS", "STAFF01:1111,STAFF02:2222,ADMIN01:9999"))
# Lecturers who may override attendance (official duty) within OVERRIDE_WINDOW_HOURS.
LECTURER_ACCOUNTS = _accounts(_env("LECTURER_ACCOUNTS", "L01:1001,L02:1002,L03:1003"))
OVERRIDE_WINDOW_HOURS = _env("OVERRIDE_WINDOW_HOURS", 48, int)          # 2 days
# Only these registered college phones may send enrolment photos.
ENROLMENT_DEVICES = [d.strip().upper() for d in _env("ENROLMENT_DEVICES", "COLLEGE-PHONE-01").split(",")]
ENROLMENT_DEVICE_ID = _env("ENROLMENT_DEVICE_ID", "COLLEGE-PHONE-01")  # the device this laptop plays

# ---- Face database backup (Edge AI) ----
BACKUP_DIR = Path(_env("BACKUP_DIR", str(DATA_DIR / "backup_disk")))   # plays the second disk / backup NAS
BACKUP_DIR2 = _env("BACKUP_DIR2", "")                                  # optional, e.g. E:\ptz_backup (USB)
BACKUP_KEY_FILE = Path(_env("BACKUP_KEY_FILE", str(DATA_DIR / "keys" / "backup.key")))
BACKUP_KEEP = _env("BACKUP_KEEP", 14, int)                             # encrypted copies kept per folder
BACKUP_CHECK_SEC = _env("BACKUP_CHECK_SEC", 30, int)                   # back up within 30 s of a change

# ---- Camera (the laptop webcam plays the PTZ camera) ----
CAMERA_INDEX = _env("CAMERA_INDEX", 0, int)
CAMERA_WIDTH = _env("CAMERA_WIDTH", 1280, int)
CAMERA_HEIGHT = _env("CAMERA_HEIGHT", 720, int)

# ---- Enrolment ----
PHOTOS_PER_STUDENT = _env("PHOTOS_PER_STUDENT", 5, int)
MIN_GOOD_PHOTOS = _env("MIN_GOOD_PHOTOS", 3, int)
MIN_FACE_PX_ENROL = _env("MIN_FACE_PX_ENROL", 90, int)      # face width in pixels
MIN_SHARPNESS = _env("MIN_SHARPNESS", 60.0, float)           # Laplacian variance of the 112x112 face
MIN_BRIGHTNESS = _env("MIN_BRIGHTNESS", 50.0, float)
MAX_BRIGHTNESS = _env("MAX_BRIGHTNESS", 215.0, float)
MIN_DETECTION_SCORE = _env("MIN_DETECTION_SCORE", 0.85, float)
SAME_PERSON_MIN = _env("SAME_PERSON_MIN", 0.45, float)       # photos of one student must agree
DUPLICATE_THRESHOLD = _env("DUPLICATE_THRESHOLD", 0.55, float)  # already enrolled under another ID?

# ---- Attendance ----
MATCH_THRESHOLD = _env("MATCH_THRESHOLD", 0.40, float)      # SFace cosine; OpenCV suggests 0.363
CONFIRM_FRAMES = _env("CONFIRM_FRAMES", 3, int)             # seen in N frames before marking present
MIN_FACE_PX_ATTEND = _env("MIN_FACE_PX_ATTEND", 40, int)
DETECTOR_SCORE = _env("DETECTOR_SCORE", 0.80, float)

# ---- Tapo C200 Wi-Fi camera (RTSP) pointed at the laptop screen ----
# The camera account (user name + password) is made in the Tapo mobile app:
# camera > Settings > Advanced Settings > Camera Account. Put the values in tapo_camera.txt
# (copy tapo_camera_example.txt). tapo_camera.txt is never committed to git.
TAPO_FILE = BASE_DIR / "tapo_camera.txt"


def _read_tapo_file(path):
    out = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip().upper()] = v.strip()
    return out


_tapo = _read_tapo_file(TAPO_FILE)
TAPO_IP = _env("TAPO_IP", _tapo.get("TAPO_IP", ""))
TAPO_USER = _env("TAPO_USER", _tapo.get("TAPO_USER", ""))
TAPO_PASSWORD = _env("TAPO_PASSWORD", _tapo.get("TAPO_PASSWORD", ""))
TAPO_STREAM = _env("TAPO_STREAM", _tapo.get("TAPO_STREAM", "stream1"))   # stream1 = 1080p, stream2 = 360p
TAPO_PORT = _env("TAPO_PORT", int(_tapo.get("TAPO_PORT", "554") or 554), int)

# ---- Screen display (the laptop screen plays the classroom; the Tapo camera looks at it) ----
SCREEN_STATUS_FILE = DATA_DIR / "screen_status.json"     # app 4 writes, app 7 reads (who is marked)
SCREEN_PER_POINT = _env("SCREEN_PER_POINT", 4, int)       # students shown at once = one taught point
SCREEN_POINT_SEC = _env("SCREEN_POINT_SEC", 6.0, float)   # seconds each taught point stays on screen
SCREEN_ROUNDS = _env("SCREEN_ROUNDS", 2, int)             # scan + revisit pass, then the session ends
SCREEN_BACKGROUND = _env("SCREEN_BACKGROUND", 7, int)     # other students, smaller, in the rows behind
SCREEN_NAME_SEC = _env("SCREEN_NAME_SEC", 2.5, float)     # a marked student's name shows this long


def keep_console_running():
    """Windows: switch off QuickEdit for this console window.

    With QuickEdit on, one click inside a console window starts a text selection ("Select" in the title)
    and FREEZES the program in that window until Esc is pressed. For APP 3 that means the Edge AI
    service stops answering and the other apps report "Edge AI service not reachable"."""
    import sys
    if sys.platform != "win32":
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        handle = k.GetStdHandle(-10)                      # console input
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(handle, ctypes.byref(mode)):
            k.SetConsoleMode(handle, (mode.value & ~0x0040) | 0x0080)   # QuickEdit off, extended flags on
    except Exception:  # noqa: BLE001 - never stop an app because of this
        pass


def edge_not_reachable_help():
    return (f"Edge AI service (APP 3) not reachable at {EDGE_URL}.\n"
            f"  1. Is the 'APP 3 - Edge AI service' window open? If not, run 0_Start_Servers.bat and wait until it\n"
            f"     shows 'Dashboard: {EDGE_URL}'.\n"
            f"  2. If its title starts with 'Select', click in it and press Esc (a click froze it).\n"
            f"  3. If it shows an error, close it, run 3_Edge_AI_Service.bat and send the error text.\n"
            f"  4. Check: open {EDGE_URL} in the browser; the dashboard must appear.")


def wait_for_edge(seconds=20):
    """True when APP 3 answers /api/health within `seconds` (it may still be starting)."""
    import time
    import requests
    t0 = time.time()
    while True:
        try:
            requests.get(f"{EDGE_URL}/api/health", timeout=3).raise_for_status()
            return True
        except requests.RequestException:
            if time.time() - t0 > seconds:
                return False
            print(f"  waiting for APP 3 at {EDGE_URL} ...")
            time.sleep(3)
