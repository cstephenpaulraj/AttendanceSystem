"""Full-screen pictures on the laptop screen, for the Tapo camera that looks at the screen.

Used by APP 6 (camera alignment, no camera connection) and APP 7 (student display during attendance).
Both draw a "taught point" the same way: a grid of student photos (default 2 x 2 = 4 students, as one
PTZ taught point covers about 4 students), so what you align with APP 6 is exactly what APP 7 shows.
"""
import ctypes
import sys
from pathlib import Path

import cv2
import numpy as np

from .sources import list_images

BG = (70, 70, 70)            # mid grey: less glare in the camera than white, faces stand out
TEXT = (245, 245, 245)
GREEN, BLUE, YELLOW = (40, 200, 40), (230, 140, 20), (0, 215, 255)


def screen_size(default=(1920, 1080)):
    """Pixel size of the main screen (Windows: real pixels, not the scaled size)."""
    if sys.platform == "win32":
        try:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(2)
            except (AttributeError, OSError):
                ctypes.windll.user32.SetProcessDPIAware()
            u = ctypes.windll.user32
            return int(u.GetSystemMetrics(0)), int(u.GetSystemMetrics(1))
        except (AttributeError, OSError):
            pass
    return default


def open_fullscreen(win, size=None, topmost=True):
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    if size:                       # also size it ourselves, in case the desktop ignores "full screen"
        cv2.moveWindow(win, 0, 0)
        cv2.resizeWindow(win, int(size[0]), int(size[1]))
    cv2.setWindowProperty(win, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
    if topmost and hasattr(cv2, "WND_PROP_TOPMOST"):
        try:
            cv2.setWindowProperty(win, cv2.WND_PROP_TOPMOST, 1)
        except cv2.error:
            pass


def text(img, s, org, scale=0.9, colour=TEXT, thick=2, centre=False):
    (tw, th), _ = cv2.getTextSize(s, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
    x, y = (org[0] - tw // 2, org[1]) if centre else org
    cv2.putText(img, s, (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, scale, colour, thick, cv2.LINE_AA)
    return tw, th


def load_people(folder, photo="last"):
    """{student_id: {'label', 'name', 'photo': Path, 'stranger': bool}} from sim\\people\\<ID>_<Name>\\*.jpg.

    photo='last' uses the LAST photo of each person: make_simulation keeps that one out of enrolment,
    so the screen shows a picture the system has never seen. 'first' or a number (1, 2, 3) also work."""
    people = {}
    folder = Path(folder)
    if not folder.is_dir():
        return people
    for d in sorted(p for p in folder.iterdir() if p.is_dir()):
        imgs = list_images(d)
        if not imgs:
            continue
        if photo == "first":
            pick = imgs[0]
        elif str(photo).isdigit():
            pick = imgs[min(int(photo), len(imgs)) - 1]
        else:
            pick = imgs[-1]
        sid, _, name = d.name.partition("_")
        people[d.name if sid.upper().startswith("UNKNOWN") else sid] = {
            "label": d.name, "name": name.replace("_", " ") or sid, "photo": pick,
            "stranger": sid.upper().startswith("UNKNOWN")}
    return people


def grid_shape(n):
    return {1: (1, 1), 2: (1, 2), 3: (1, 3), 4: (2, 2), 5: (2, 3), 6: (2, 3)}.get(n, (2, (n + 1) // 2))


def fit_photo(img, w, h):
    """Scale a photo to fit w x h (keeping its shape) on the grey background."""
    out = np.full((h, w, 3), BG, np.uint8)
    if img is None:
        return out
    s = min(w / img.shape[1], h / img.shape[0])
    nw, nh = max(1, int(img.shape[1] * s)), max(1, int(img.shape[0] * s))
    small = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    x, y = (w - nw) // 2, (h - nh) // 2
    out[y:y + nh, x:x + nw] = small
    return out


def draw_point(size, cells, header="", footer="", margin=0.04):
    """One taught point: cells = [(photo BGR or None, caption, status or None)], status in
    PRESENT / NOT_IN_LIST / None. Returns the full-screen picture."""
    W, H = size
    img = np.full((H, W, 3), BG, np.uint8)
    top, bottom = int(H * 0.07), int(H * 0.06)
    mx = int(W * margin)
    rows, cols = grid_shape(max(1, len(cells)))
    cw, ch = (W - 2 * mx) // cols, (H - top - bottom) // rows
    cap_h = max(36, int(ch * 0.11))
    for i, (photo, caption, status) in enumerate(cells):
        r, c = divmod(i, cols)
        x0, y0 = mx + c * cw, top + r * ch
        pad = int(min(cw, ch) * 0.04)
        pw, ph = cw - 2 * pad, ch - 2 * pad - cap_h
        img[y0 + pad:y0 + pad + ph, x0 + pad:x0 + pad + pw] = fit_photo(photo, pw, ph)
        colour = GREEN if status == "PRESENT" else BLUE if status == "NOT_IN_LIST" else None
        if colour:
            cv2.rectangle(img, (x0 + pad - 6, y0 + pad - 6), (x0 + pad + pw + 6, y0 + pad + ph + 6), colour, 8)
        label = caption + (f"   {status.replace('_', ' ')}" if status else "")
        text(img, label, (x0 + cw // 2, y0 + pad + ph + int(cap_h * 0.75)), scale=max(0.7, cap_h / 48),
             colour=colour or TEXT, thick=2, centre=True)
    if header:
        text(img, header, (mx, int(top * 0.7)), scale=max(0.8, top / 70), thick=2)
    if footer:
        text(img, footer, (mx, H - int(bottom * 0.3)), scale=max(0.7, bottom / 70), thick=2)
    return img
