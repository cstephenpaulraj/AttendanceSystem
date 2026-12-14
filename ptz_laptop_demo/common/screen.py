"""Full-screen pictures on the laptop screen, for the Tapo camera that looks at the screen.

Used by APP 6 (camera alignment, no camera connection) and APP 7 (student display during attendance).
Both draw a "taught point" the same way: a grid of student photos (default 2 x 2 = 4 students, as one
PTZ taught point covers about 4 students), so what you align with APP 6 is exactly what APP 7 shows.
"""
import ctypes
import random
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


# --------------------------------------------------------------------------- classroom scene
def head_crop(img, detector=None, left=0.55, right=0.55, top=0.55, bottom=1.9):
    """Head-and-shoulders crop around the largest face. Returns (crop, (fx, fy, fw, fh)) or None."""
    if img is None:
        return None
    box = None
    if detector is not None:
        faces = detector.detect(img)
        if len(faces):
            box = max(faces, key=lambda f: f[2] * f[3])[:4]
    if box is None:                                  # no detector / no face: assume a centred portrait
        h, w = img.shape[:2]
        box = (w * 0.3, h * 0.25, w * 0.4, h * 0.45)
    x, y, w, h = [float(v) for v in box]
    x0, y0 = int(max(0, x - left * w)), int(max(0, y - top * h))
    x1, y1 = int(min(img.shape[1], x + w + right * w)), int(min(img.shape[0], y + h + bottom * h))
    return img[y0:y1, x0:x1].copy(), (x - x0, y - y0, w, h)


def paste_head(canvas, crop, cx, face_top, face_w, soft=True):
    """Paste a head-and-shoulders crop so that its face is face_w pixels wide, centred at cx."""
    img, (fx, fy, fw, fh) = crop
    s = face_w / fw
    img = cv2.resize(img, (max(1, int(img.shape[1] * s)), max(1, int(img.shape[0] * s))),
                     interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    fx, fy, fw = fx * s, fy * s, fw * s
    x0, y0 = int(cx - (fx + fw / 2)), int(face_top - fy)
    H, W = canvas.shape[:2]
    hh, hw = img.shape[:2]
    mask = np.zeros((hh, hw), np.float32)
    # head and shoulders: an ellipse for the head, a wide rounded block for the shoulders
    cv2.ellipse(mask, (int(fx + fw / 2), int(fy + fw * 0.55)), (int(fw * 0.85), int(fw * 1.05)), 0, 0, 360, 1.0, -1)
    cv2.ellipse(mask, (hw // 2, hh), (int(hw * 0.48), int(hh * 0.55)), 0, 180, 360, 1.0, -1)
    if soft:
        mask = cv2.GaussianBlur(mask, (0, 0), max(1.5, hw / 40))
    mask = mask[..., None]
    ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + hw), min(H, y0 + hh)
    if ax1 <= ax0 or ay1 <= ay0:
        return y0 + hh
    sub = (slice(ay0 - y0, ay1 - y0), slice(ax0 - x0, ax1 - x0))
    region = canvas[ay0:ay1, ax0:ax1].astype(np.float32)
    canvas[ay0:ay1, ax0:ax1] = (region * (1 - mask[sub]) + img[sub].astype(np.float32) * mask[sub]).astype(np.uint8)
    return y0 + hh          # bottom edge of the pasted picture: the desk in front must cover it


def classroom_room(size):
    """Wall, green board edge, side windows and floor (no people)."""
    W, H = size
    img = np.zeros((H, W, 3), np.uint8)
    for yy in range(H):
        img[yy, :] = np.clip(np.array([186, 200, 210], np.float32) * (0.82 + 0.25 * yy / H), 0, 255)
    cv2.rectangle(img, (int(W * 0.30), 0), (int(W * 0.70), int(H * 0.05)), (60, 90, 50), -1)      # board edge
    for x in (0.02, 0.86):
        cv2.rectangle(img, (int(W * x), int(H * 0.04)), (int(W * (x + 0.12)), int(H * 0.22)), (225, 220, 205), -1)
        cv2.rectangle(img, (int(W * x), int(H * 0.04)), (int(W * (x + 0.12)), int(H * 0.22)), (120, 120, 120), 3)
    cv2.rectangle(img, (0, int(H * 0.70)), (W, H), (95, 98, 104), -1)                             # floor
    return img


def desk(img, y, h, x0=0.0, x1=1.0, colour=(38, 70, 112)):
    W = img.shape[1]
    cv2.rectangle(img, (int(W * x0), int(y)), (int(W * x1), int(y + h)), colour, -1)
    cv2.rectangle(img, (int(W * x0), int(y)), (int(W * x1), int(y + max(3, h * 0.12))), (75, 112, 158), -1)


def draw_classroom(size, front, back, seed=0, header="", footer="", marks=None):
    """One taught point as a classroom: `front` = up to 4 (or 6) head crops seated on the front bench,
    `back` = smaller head crops of other students in the two rows behind. No names.
    marks = list (same order as front) of None / PRESENT / NOT_IN_LIST: a small dot on the bench."""
    W, H = size
    rnd = random.Random(seed)
    img = classroom_room(size)
    # rows behind: back row (smallest), then middle row, each with its desk
    rows = [(0.115, 0.036, back[len(back) // 2:]), (0.235, 0.052, back[:len(back) // 2])]
    for top, fw, crops in rows:
        n = len(crops)
        bottoms = []
        for i, c in enumerate(crops):
            cx = W * (0.08 + 0.84 * (i + 0.5) / max(n, 1)) + rnd.uniform(-0.02, 0.02) * W
            bottoms.append(paste_head(img, c, cx, H * top + rnd.uniform(-0.01, 0.01) * H, W * fw * rnd.uniform(0.92, 1.08)))
        y = max(min(bottoms or [H * top + W * fw * 2.0]) - H * 0.012, H * top + W * fw * 1.45)
        desk(img, y, max(H * 0.035, max(bottoms or [0]) - y + H * 0.005))
    # front bench: the taught point's students, side by side
    n = max(1, len(front))
    fw = W * (0.095 if n <= 4 else 0.075)
    bottoms = []
    for i, c in enumerate(front):
        cx = W * (0.5 + (i - (n - 1) / 2) * (0.84 / max(n, 4)))
        bottoms.append(paste_head(img, c, cx, H * 0.42 + rnd.uniform(-0.015, 0.015) * H, fw * rnd.uniform(0.96, 1.04)))
    bench_y = min(max(min(bottoms or [H * 0.82]) - H * 0.015, H * 0.42 + fw * 1.5), H * 0.84)
    desk(img, bench_y, H * 0.935 - bench_y, 0.03, 0.97)
    return overlay_classroom(img, len(front), marks, header, footer)


def overlay_classroom(img, n_front, marks=None, header="", footer="", names=None):
    """Status dots on the front bench and the small header / footer lines (on a copy of the scene).
    names = list (same order as front) of a name to show above the dot, or None. The name is written
    on the bench, below the faces, so it never covers a face the camera still has to read."""
    img = img.copy()
    H, W = img.shape[:2]
    n = max(1, n_front)
    for i, m in enumerate(marks or []):
        if m:
            cx = int(W * (0.5 + (i - (n - 1) / 2) * (0.84 / max(n, 4))))
            col = GREEN if m == "PRESENT" else BLUE
            cv2.circle(img, (cx, int(H * 0.905)), max(8, H // 90), col, -1)
            name = (names or [None] * n)[i] if names and i < len(names) else None
            if name:
                sc = max(0.7, H / 1300)
                (tw, th), _ = cv2.getTextSize(name, cv2.FONT_HERSHEY_SIMPLEX, sc, 2)
                y = int(H * 0.875)
                cv2.rectangle(img, (cx - tw // 2 - 8, y - th - 8), (cx + tw // 2 + 8, y + 8), (25, 45, 25), -1)
                text(img, name, (cx, y), scale=sc, colour=(120, 255, 120) if m == "PRESENT" else (255, 200, 120),
                     thick=2, centre=True)
    sc = max(0.6, H / 1600)
    if header:
        text(img, header, (int(W * 0.02), int(H * 0.965)), scale=sc, colour=(235, 235, 235), thick=2)
    if footer:
        tw = cv2.getTextSize(footer, cv2.FONT_HERSHEY_SIMPLEX, sc, 2)[0][0]
        text(img, footer, (int(W * 0.98) - tw, int(H * 0.965)), scale=sc, colour=(235, 235, 235), thick=2)
    return img
