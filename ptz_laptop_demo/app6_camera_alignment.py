"""APP 6 - CAMERA ALIGNMENT  (standalone: it does NOT connect to the camera)

Shows full-screen alignment pictures on the laptop screen so you can aim the Tapo C200 at the
screen with the Tapo MOBILE app (live view on your phone, pan/tilt arrows). This app never opens the
camera or the network, so the phone app can use the camera freely.

Pictures (press SPACE or N for the next one, B for the previous one):
  1. Classroom layout: the same picture APP 7 shows during attendance (4 students on the front bench,
     smaller students in the rows behind, no names)
  2. Alignment target: border, corner marks, centre cross, thirds grid
  3. Plain white   (look for reflections of windows / lamps on the screen in the phone view)
  4. Plain black   (the same, for dark reflections; also shows how far the screen edge is)
Keys: H = show / hide the help box (it hides by itself after 10 s), Q or Esc = exit.

Good alignment, seen in the Tapo app on the phone:
  * all four corner marks (TL, TR, BL, BR) are inside the picture, the screen fills most of it
  * the centre cross is near the middle of the phone picture
  * the screen looks like a rectangle, not a trapezium (camera straight in front, same height)
  * no bright reflections over the faces

Run:  python app6_camera_alignment.py                  (photos from sim\\people)
      python app6_camera_alignment.py --per-point 6     (6 students per taught point)
"""
import argparse
import sys
import time

import cv2
import numpy as np

from common import config
from common.screen import (BG, GREEN, TEXT, YELLOW, draw_classroom, head_crop, load_people, open_fullscreen,
                           screen_size, text)

WIN = "APP 6 - Camera alignment (Tapo app on the phone)"


def placeholder_face(w=400, h=500):
    """A drawn face, used when sim\\people has no photos yet (alignment only, never recognised)."""
    img = np.full((h, w, 3), (90, 90, 90), np.uint8)
    cx, cy = w // 2, int(h * 0.45)
    cv2.ellipse(img, (cx, cy), (int(w * 0.28), int(h * 0.3)), 0, 0, 360, (150, 180, 215), -1)
    for dx in (-1, 1):
        cv2.circle(img, (cx + dx * int(w * 0.1), cy - int(h * 0.05)), int(w * 0.03), (40, 40, 40), -1)
    cv2.ellipse(img, (cx, cy + int(h * 0.12)), (int(w * 0.09), int(h * 0.03)), 0, 0, 180, (40, 40, 120), 4)
    return img


def target(size):
    W, H = size
    img = np.full((H, W, 3), BG, np.uint8)
    t = max(6, W // 240)
    cv2.rectangle(img, (t // 2, t // 2), (W - t // 2 - 1, H - t // 2 - 1), (255, 255, 255), t)
    m = int(min(W, H) * 0.05)                  # 5 % safe margin
    cv2.rectangle(img, (m, m), (W - m, H - m), YELLOW, 2)
    for k in (1, 2):                            # thirds grid
        cv2.line(img, (W * k // 3, 0), (W * k // 3, H), (120, 120, 120), 2)
        cv2.line(img, (0, H * k // 3), (W, H * k // 3), (120, 120, 120), 2)
    L = int(min(W, H) * 0.12)
    for (x, y, sx, sy, name) in ((0, 0, 1, 1, "TL"), (W - 1, 0, -1, 1, "TR"), (0, H - 1, 1, -1, "BL"),
                                 (W - 1, H - 1, -1, -1, "BR")):
        cv2.line(img, (x, y), (x + sx * L, y), GREEN, t * 2)
        cv2.line(img, (x, y), (x, y + sy * L), GREEN, t * 2)
        text(img, name, (x + sx * int(L * 0.45) - (40 if sx < 0 else 0), y + sy * int(L * 0.55) + (20 if sy > 0 else 0)),
             scale=1.4, colour=GREEN, thick=3)
    cx, cy = W // 2, H // 2
    cv2.circle(img, (cx, cy), int(min(W, H) * 0.08), (0, 0, 255), t)
    cv2.line(img, (cx - L, cy), (cx + L, cy), (0, 0, 255), t)
    cv2.line(img, (cx, cy - L), (cx, cy + L), (0, 0, 255), t)
    return img


def help_box(img, page, n_pages, title):
    lines = [f"APP 6 - CAMERA ALIGNMENT   picture {page + 1}/{n_pages}: {title}",
             "This app does not connect to the camera. Aim the Tapo C200 with the Tapo app on your phone.",
             "Aim so: all 4 corners inside, centre cross in the middle, screen not a trapezium, no glare.",
             "SPACE / N = next picture    B = previous    H = show / hide this box    Q / Esc = exit"]
    H, W = img.shape[:2]
    bw, bh = int(W * 0.62), 40 * len(lines) + 20
    x0, y0 = (W - bw) // 2, int(H * 0.72) - bh // 2
    over = img.copy()
    cv2.rectangle(over, (x0, y0), (x0 + bw, y0 + bh), (20, 20, 20), -1)
    img[:] = cv2.addWeighted(over, 0.8, img, 0.2, 0)
    for i, s in enumerate(lines):
        text(img, s, (x0 + 20, y0 + 40 + 40 * i), scale=0.75, colour=YELLOW if i == 0 else TEXT, thick=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--people", default="sim/people", help="folder with <ID>_<Name> photo folders")
    ap.add_argument("--per-point", type=int, default=config.SCREEN_PER_POINT,
                    help="students per taught point, as APP 7 will show them (default 4)")
    ap.add_argument("--width", type=int, help="screen width in pixels (default: detected)")
    ap.add_argument("--height", type=int, help="screen height in pixels (default: detected)")
    ap.add_argument("--save", help="save the pictures as PNG files in this folder and exit (no window)")
    args = ap.parse_args()

    size = (args.width, args.height) if args.width and args.height else screen_size()
    people = [p for p in load_people(args.people).values() if not p["stranger"]][:args.per_point + config.SCREEN_BACKGROUND]
    try:
        from common.face_engine import FaceEngine    # face models only, to cut the photos; no camera
        detector = FaceEngine(need_recogniser=False, score_threshold=0.6)
    except SystemExit:
        detector = None
    crops = [c for c in (head_crop(cv2.imread(str(p["photo"])), detector) for p in people) if c is not None]
    while len(crops) < args.per_point:
        crops.append(head_crop(placeholder_face()))
    pages = [("classroom layout (as during attendance)",
              draw_classroom(size, crops[:args.per_point], crops[args.per_point:], seed=1,
                             header="classroom layout - camera alignment",
                             footer="front-bench faces must look sharp in the phone view")),
             ("alignment target", target(size)),
             ("plain white (check for reflections)", np.full((size[1], size[0], 3), 255, np.uint8)),
             ("plain black (check for reflections)", np.zeros((size[1], size[0], 3), np.uint8))]

    if args.save:
        from pathlib import Path
        out = Path(args.save)
        out.mkdir(parents=True, exist_ok=True)
        for i, (title, img) in enumerate(pages):
            img = img.copy()
            help_box(img, i, len(pages), title)
            cv2.imwrite(str(out / f"alignment_{i + 1}.png"), img)
        print(f"Saved {len(pages)} pictures in {out}")
        return

    print(f"APP 6 - camera alignment on a {size[0]} x {size[1]} screen. The camera is NOT used by this app.\n"
          f"Open the Tapo app on your phone, start the live view and aim the camera. Q or Esc to exit.")
    open_fullscreen(WIN, size)
    page, show_help, help_until = 0, True, time.time() + 10
    while True:
        if show_help and help_until and time.time() > help_until:
            show_help, help_until = False, 0
        title, img = pages[page]
        img = img.copy()
        if show_help:
            help_box(img, page, len(pages), title)
        cv2.imshow(WIN, img)
        k = cv2.waitKey(100) & 0xFF
        if k in (ord("q"), ord("Q"), 27):
            break
        if k in (ord(" "), ord("n"), ord("N"), 13):
            page = (page + 1) % len(pages)
        elif k in (ord("b"), ord("B"), 8):
            page = (page - 1) % len(pages)
        elif k in (ord("h"), ord("H")):
            show_help, help_until = not show_help, 0
        try:
            if cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1:
                break
        except cv2.error:
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    sys.exit(main())
