"""APP 7 - STUDENT SCREEN DISPLAY  (the laptop screen plays the classroom)

When an attendance session starts, APP 4 starts this app (app4_attendance.py --screen). It shows the
session's students full-screen on the laptop, a few at a time, like the PTZ camera stopping at its
taught points. Each taught point is drawn as a classroom: the point's students (4) sit side by side
on the front bench, and a few other students of the session sit smaller in the two rows behind. No
names are shown. The Tapo C200 looks at the screen; APP 4 recognises the faces from the camera picture
and marks attendance. A small green dot (PRESENT) or blue dot (NOT IN LIST) appears on the bench in
front of a student once APP 4 has marked them, with the student's name above the dot for 2.5 s
(on the bench, below the faces, so the name never hides a face from the camera).

Background students are real students of the same session, so if APP 4 recognises one of them it is
marked PRESENT (correct: they are in the hall, as a real PTZ camera also sees the rows behind a point).
Their faces are small, so they may or may not be recognised; every student still gets a front-bench
turn. Students left off with --absent never appear, not even in the background.

  * home point       a start screen with the session (3 s) while the camera settles
  * round 1 (scan)   every student shown, SCREEN_PER_POINT (4) at a time, SCREEN_POINT_SEC (6 s) each
  * round 2 (revisit) only the students not yet marked are shown again
  * then the app closes and APP 4 ends the session: listed students never seen become ABSENT

Who is shown: the students the central system listed for the session, with the LAST photo of their
sim\\people\\<ID>_<Name> folder (a photo that was not used for enrolment).
  --absent 3   leave 3 listed students off the screen (they will be ABSENT)
  --others 2   also show 2 people from sim\\people who are not on the list (enrolled -> NOT_IN_LIST,
               UNKNOWN_* strangers -> never marked)

Keys: Q or Esc = end the display (APP 4 then ends the session), P = pause / continue.

Normally started by APP 4. On its own (for a test, without APP 4):
    python app7_screen_display.py --session SIM-20261214-ANAT101
    python app7_screen_display.py --all             (everyone in sim\\people, no Edge AI needed)
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

import cv2
import requests

from common import config
from common.face_engine import FaceEngine
from common.screen import draw_classroom, head_crop, load_people, open_fullscreen, overlay_classroom, screen_size

WIN = "APP 7 - Students on the laptop screen"


_last_status = ({}, False)


def read_status(path, session_id):
    """Marks written by APP 4. If the file is busy or half written (Windows), keep the last good reading."""
    global _last_status
    try:
        with open(path, "rb") as f:          # read in one go and close at once, so APP 4 can replace it
            st = json.loads(f.read().decode("utf-8"))
    except (OSError, ValueError):
        return _last_status
    if st.get("session_id") != session_id:
        return {}, False
    _last_status = (st.get("marked", {}), bool(st.get("ended")))
    return _last_status


def chunks(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session", help="session ID (APP 4 passes it)")
    ap.add_argument("--all", action="store_true", help="show everyone in --people (no Edge AI needed)")
    ap.add_argument("--people", default="sim/people", help="folder with <ID>_<Name> photo folders")
    ap.add_argument("--photo", default="last", help="which photo of each person: last (default), first, 1, 2, 3")
    ap.add_argument("--per-point", type=int, default=config.SCREEN_PER_POINT, help="students per taught point")
    ap.add_argument("--point-sec", type=float, default=config.SCREEN_POINT_SEC, help="seconds per taught point")
    ap.add_argument("--rounds", type=int, default=config.SCREEN_ROUNDS, help="1 = scan only, 2 = scan + revisit")
    ap.add_argument("--absent", type=int, default=0, help="leave N listed students off the screen")
    ap.add_argument("--others", type=int, default=0, help="also show N people who are not on the list")
    ap.add_argument("--background", type=int, default=config.SCREEN_BACKGROUND,
                    help="other students drawn smaller in the rows behind the bench (default 7, 0 = none)")
    ap.add_argument("--name-sec", type=float, default=config.SCREEN_NAME_SEC,
                    help="seconds a marked student's name stays above the green dot (default 2.5, 0 = never)")
    ap.add_argument("--seed", type=int, default=7, help="random choice of --absent / --others people")
    ap.add_argument("--status-file", default=str(config.SCREEN_STATUS_FILE))
    ap.add_argument("--width", type=int)
    ap.add_argument("--height", type=int)
    ap.add_argument("--save", help="(test) save each taught point as a PNG in this folder, no window, no waiting")
    args = ap.parse_args()

    people = load_people(args.people, args.photo)
    if not people:
        sys.exit(f"No photos in {args.people}. Unzip test_students_50.zip there first (see the user guide 12.1).")
    title, expected = "All people in " + args.people, None
    if args.all:
        listed = [k for k, p in people.items() if not p["stranger"]]
        session_id = None
    else:
        if not args.session:
            sys.exit("Give --session <ID> (APP 4 does this) or --all.")
        try:
            r = requests.get(f"{config.EDGE_URL}/api/sessions/{args.session}/students", timeout=10)
            r.raise_for_status()
        except requests.RequestException as exc:
            sys.exit(f"Cannot get the session's students from the Edge AI ({config.EDGE_URL}): {exc}")
        rows = r.json()
        listed = [row["student_id"] for row in rows]
        session_id = args.session
        title, expected = f"Session {session_id}", len(listed)
    missing = [s for s in listed if s not in people]
    if missing:
        print(f"No photo in {args.people} for {len(missing)} listed students (they will be ABSENT): "
              f"{', '.join(missing[:10])}{' ...' if len(missing) > 10 else ''}")
    rnd = random.Random(args.seed)
    shown = [s for s in listed if s in people]
    absent = set(rnd.sample(shown, min(args.absent, len(shown)))) if args.absent else set()
    shown = [s for s in shown if s not in absent]
    pool = [k for k in people if k not in set(listed)]
    others = rnd.sample(pool, min(args.others, len(pool))) if args.others else []
    for o in others:
        shown.insert(rnd.randrange(len(shown) + 1), o)
    if absent:
        print(f"Left off the screen (will be ABSENT): {', '.join(sorted(absent))}")
    if others:
        print(f"Not on the session list, shown too: {', '.join(others)}")

    size = (args.width, args.height) if args.width and args.height else screen_size()
    detector = FaceEngine(need_recogniser=False, score_threshold=0.6)
    crops = {}
    for k in shown:
        c = head_crop(cv2.imread(str(people[k]["photo"])), detector)
        if c is None:
            print(f"Cannot read the photo of {k}: {people[k]['photo']}")
        else:
            crops[k] = c
    shown = [k for k in shown if k in crops]
    # background students: other students of the session (never the ones left off as ABSENT, never strangers)
    bg_pool = [k for k in shown if not people[k]["stranger"] and k not in others]
    n_points = (len(shown) + args.per_point - 1) // args.per_point
    print(f"APP 7: {len(shown)} people on a {size[0]} x {size[1]} screen, {args.per_point} per taught point "
          f"({n_points} points), {args.point_sec:.0f} s each, {args.rounds} round(s).")

    scenes = {}

    def scene(group):
        """The classroom picture of one taught point (made once, then reused)."""
        key = tuple(group)
        if key not in scenes:
            seed = sum(ord(ch) for ch in "".join(group)) + len(scenes)
            pool = [k for k in bg_pool if k not in group]
            back = random.Random(seed).sample(pool, min(args.background, len(pool)))
            scenes[key] = draw_classroom(size, [crops[k] for k in group], [crops[k] for k in back], seed=seed)
        return scenes[key]

    first_seen = {}                     # when each student was first shown as marked (for the brief name)

    def frame(group, marked, header):
        now = time.time()
        for k in marked:
            first_seen.setdefault(k, now)
        names = [people[k]["name"] if k in marked and now - first_seen[k] <= args.name_sec else None
                 for k in group]
        present = sum(1 for v in marked.values() if v == "PRESENT")
        extra = sum(1 for v in marked.values() if v == "NOT_IN_LIST")
        footer = (f"present {present}" + (f"/{expected}" if expected else "") +
                  (f"  not in list {extra}" if extra else "") + "   Q/Esc end   P pause")
        return overlay_classroom(scene(group), len(group), [marked.get(k) for k in group], header, footer, names)

    if args.save:
        out = Path(args.save)
        out.mkdir(parents=True, exist_ok=True)
        for i, group in enumerate(chunks(shown, args.per_point), 1):
            cv2.imwrite(str(out / f"point_{i:02d}.png"), frame(group, {}, f"taught point {i}/{n_points}"))
        (out / "shown.txt").write_text("\n".join(shown) + "\n")
        print(f"Saved {n_points} taught points in {out}")
        return

    open_fullscreen(WIN, size)

    def show_for(seconds, make, stop_when_marked=None):
        """Show make(marked) for `seconds`; returns False if the user pressed Q or APP 4 ended."""
        t_end, paused, done_at = time.time() + seconds, False, None
        while True:
            marked, ended = read_status(args.status_file, session_id)
            if ended:
                return False
            cv2.imshow(WIN, make(marked))
            k = cv2.waitKey(200) & 0xFF
            if k in (ord("q"), ord("Q"), 27):
                return False
            if k in (ord("p"), ord("P")):
                paused = not paused
                t_end = time.time() + seconds if not paused else t_end
            if paused:
                continue
            if stop_when_marked and all(m in marked for m in stop_when_marked):
                done_at = done_at or time.time()
                if time.time() - done_at > 1.0:   # everyone here marked: move to the next point early
                    return True
            if time.time() >= t_end:
                return True

    home = f"home point - {title}"
    if not show_for(3, lambda m: frame([], m, home + "   starting, camera settling ...")):
        return
    for rnd_no in range(1, args.rounds + 1):
        marked, _ = read_status(args.status_file, session_id)
        todo = shown if rnd_no == 1 else [k for k in shown if k not in marked]
        if not todo:
            break
        groups = chunks(todo, args.per_point)
        for i, group in enumerate(groups, 1):
            name = "scan" if rnd_no == 1 else "revisit"
            hdr = f"taught point {i}/{len(groups)}   round {rnd_no}/{args.rounds} ({name})"
            if not show_for(args.point_sec, lambda m, g=group, h=hdr: frame(g, m, h), stop_when_marked=group):
                cv2.destroyAllWindows()
                return
    show_for(2, lambda m: frame([], m, "scan finished, session ending ..."))
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
