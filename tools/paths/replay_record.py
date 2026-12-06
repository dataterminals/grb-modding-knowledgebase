"""Replay the launch paths against a fake GRB made of a `record`'s frames: no game, no pad, no input.

    python tools/paths/replay_record.py --record <run dir>/record [--today <harness-runs dir>]

The fake game plays the 2026-12-04 04:28 record's screens in launch order (notes §3.3): boot (00016-00021),
the title (00022-00089) until pad A goes down, the connecting dialog (00090-00118), the title coming back
(00119-00122), loading (00123-00140), character select until a click lands on the card, loading
(00209-00256), the world (00257-00263). Character select shows its hover frames (00205-00208, the popup
beside the card) while the fake pointer is on the card, and the plain ones (00141-00200, 00204) otherwise.
Live, GRB rarely shows that popup for our pointer (notes §3.3, §3.4 probe B); here it stands in for a real
mouse resting on the card, which the path must still read as character select. The click no longer waits for
it: it waits for character select to be loaded (press_when charsel_loaded: no spinner ring, the model up). 00201-00203 are left out (the maintainer's
cursor rested on a menu label there, which the labels read as unknown). It advances one recorded frame per
grab. The real run_path, path JSONs and reference screens are used; the timeouts are scaled down. A stand-in
pad records every report; stand-ins for Keys.point_at, Keys.click_at and Keys.mouse move the fake pointer
(nothing reaches the real desktop), and a click goes past the same gate a real click does. Cases:

  happy             A at the title, one click on the card at character select, the world
  a_lost            the first A is ignored: A again, from the title only
  busy              character select starts busy (00141-00151: no operator model yet, for the first 12
                    grabs) and ignores clicks meanwhile, as GRB did in M3b: the click waits for the screen
                    to be loaded (press_when), so one click lands
  click_connecting  a click that lands shows the connecting dialog before loading (seen live at 08:05)
  pad_mode          after pad A, GRB swallows the first click unless a relative mouse move woke its mouse
                    mode first (inferred from M3b and the done run): the path's wiggle makes one click land
  click_lost        the first click is ignored: one more click, from character select only
  click_dead        clicks never land: three tries of two clicks (each on a loaded screen), then the run stops
                    (did_not_arrive)
  pointer_ignored   the pointer doesn't reach the card (GRB not following it): the clicks don't land; three
                    tries of two clicks, then the run stops
The pad path clicks twice in one hold; on the record's card one click loads, so the second's gate sees the fade
(00209, unknown) or loading and presses nothing (moved_on or arrival), and each of those cases counts one click.
  bg_path           launch-to-world-bg.json (the background route's path, its blips run in the foreground
                    here) on a busy character select: one click
  late_loading      started during the first loading: no A, one click
  at_charselect     started at character select: one click
  in_world          started in the world: nothing sent
  unknown_menu      an unknown screen where character select should be: the run stops, nothing clicked
  m3a               launch-to-charselect-pad.json: A, then it stops at character select, nothing clicked

With --today (the harness-runs folder holding 2026-12-04's runs), today's frames at full size (halved, the busy
ones read unknown):
busy = the cyan ring with no model (m3a 07:00, M3b, W) then with the model up (the blip checks' 20 click
frames); loaded = probe B's frames (no ring, the model up, no popup ever: GRB's hover follows its own cursor).
  today_busy        started at character select: busy (today's) for 25 grabs, clicks ignored meanwhile; then
                    loaded, with today's two-click card (a first click selects it and opens its popup, a click
                    with the popup open loads): two clicks in one hold
  today_selected    the card already selected (its popup open): the first click loads, the second's gate sees
                    the fade or loading and presses nothing (moved_on or arrival)
  today_stuck       busy forever: no click at all, the run stops (did_not_arrive)
  today_bg          launch-to-world-bg.json on today's busy then loaded frames, the two-click card: two clicks
                    in one blip (the replay runs blips in the foreground)

Exit 0 when every case behaves, 1 otherwise. stdlib only; reads PNGs, writes nothing. Memory is capped at
1.5 GB (the ~250 half-size frames are decoded once, up front: ~340 MB; --today adds 37 full-size ones,
~200 MB). ~6.5 min. The fake's pace is
one frame per grab, so a loaded machine slows it; the timeouts are scaled by 0.1 to leave room."""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import grb_drive as gd  # noqa: E402

SEGMENTS = [("boot", 16, 21), ("title", 22, 89), ("connecting", 90, 118), ("title_back", 119, 122),
            ("loading1", 123, 140), ("charselect", 141, 200), ("hover", 204, 208), ("loading2", 209, 256),
            ("world", 257, 263)]
SKIP = {201, 202, 203}
PLAIN, HOVER = list(range(141, 201)) + [204], [205, 206, 207, 208]
NEXT = {"boot": "title", "connecting": "title_back", "title_back": "loading1", "loading1": "charselect",
        "connecting2": "loading2", "loading2": "world"}
LOOPS = ("title", "charselect", "world", "grey")
CARD = (0.06, 0.10, 0.33, 0.22)                     # the character card, fractions of the window (x0, y0, x1, y1)
BUSY, BUSY_GRABS = list(range(141, 152)), 12        # character select's first frames: spinners, no operator model


class FakeGRB:
    def __init__(self, frames, start="boot", ignore_a=0, ignore_click=0, unknown_menu=False, follows=True,
                 busy=False, connect_after_click=False, pad_mode=False, today=None, busy_grabs=BUSY_GRABS,
                 two_click=False, selected=False):
        self.cache = frames
        self.seq = {n: [i for i in range(a, b + 1) if i not in SKIP] for n, a, b in SEGMENTS}
        self.seq["connecting2"] = self.seq["connecting"]
        self.state, self.n = start, 0
        self.ignore_a, self.ignore_click, self.unknown_menu = ignore_a, ignore_click, unknown_menu
        self.follows, self.pointer = follows, None          # where GRB thinks the pointer is
        self.busy, self.connect_after_click, self.cs_grabs = busy, connect_after_click, 0
        self.pad_mode, self.mouse_awake = pad_mode, True     # with pad_mode, a pad press puts the mouse to sleep
        self.grey = None
        self.today, self.busy_grabs = today, busy_grabs     # today: {"busy", "clear", "selected": [keys]} or None
        self.two_click, self.selected = two_click, selected  # today's card: a click loads only once it's selected

    def nudge(self, dx, dy):
        self.mouse_awake = True                             # relative motion (raw input) wakes the mouse mode

    def is_busy(self):
        return self.busy and self.state == "charselect" and self.cs_grabs <= self.busy_grabs

    def on_card(self):
        return self.pointer is not None and CARD[0] <= self.pointer[0] <= CARD[2] and \
            CARD[1] <= self.pointer[1] <= CARD[3]

    def point(self, fx, fy):
        if self.follows:
            self.pointer = (fx, fy)

    def frame(self, i):
        return self.cache[i]

    def _go(self, state):
        if state == "charselect" and self.unknown_menu:
            state = "grey"
        self.state, self.n = state, 0

    def press(self, buttons):
        if self.pad_mode:
            self.mouse_awake = False
        if "A" in buttons and self.state == "title":
            if self.ignore_a:
                self.ignore_a -= 1
                return
            self._go("connecting")

    def click(self, fx, fy):
        self.point(fx, fy)                                  # the click lands where GRB's pointer is
        if not self.mouse_awake:                            # the click only wakes the mouse mode
            self.mouse_awake = True
            return
        if self.state == "charselect" and self.on_card() and not self.is_busy():
            if self.ignore_click:
                self.ignore_click -= 1
                return
            if self.two_click and not self.selected:
                self.selected = True                        # the first click selects the card: its popup opens
                return
            self._go("connecting2" if self.connect_after_click else "loading2")

    def grab(self):
        if self.state == "grey":
            if self.grey is None:
                w = self.frame(141)
                self.grey = gd.Frame(w.w, w.h, bytes([60, 60, 60, 255]) * (w.w * w.h))
            return self.grey
        if self.state == "charselect":
            self.cs_grabs += 1
            if self.is_busy():
                busy = self.today["busy"] if self.today else BUSY
                return self.frame(busy[min(self.cs_grabs, len(busy)) - 1])
        if self.state == "charselect" and self.today:
            seq = self.today["selected"] if self.selected else self.today["clear"]   # the popup: only once selected
        else:
            seq = (HOVER if self.on_card() else PLAIN) if self.state == "charselect" else self.seq[self.state]
        f = self.frame(seq[self.n % len(seq)])
        self.n += 1
        if self.state not in LOOPS and self.n >= len(seq):
            self._go(NEXT[self.state])
        return f


class PadStub:
    """Records every report; the game sees a press only on a button's down-edge, as a real game does."""

    def __init__(self, game):
        self.game, self.sent, self.down = game, [], set()

    def send(self, **kw):
        self.sent.append(kw)
        now = set(kw.get("buttons", []))
        new = sorted(now - self.down)
        self.down = now
        if new:
            self.game.press(new)


class ReplayKeys(gd.Keys):
    """Keys whose click_at goes past the gate as a real click does (Keys._press), then tells the fake game."""

    def __init__(self, game):
        super().__init__(None, None, dry=False, deadline_s=300)
        self.game, self.clicks, self.points, self.moves = game, [], [], []

    def point_at(self, fx, fy):
        self.check()
        self.points.append((fx, fy))
        self.game.point(fx, fy)
        return fx, fy

    def mouse(self, dx=0, dy=0, flags=0x0001, data=0):
        """A relative move: told to the fake game only. Never Keys.mouse, which would move the real cursor."""
        self.check()
        self.moves.append((dx, dy))
        self.game.nudge(dx, dy)

    def click_at(self, fx, fy):
        self.point_at(fx, fy)
        if self.gate is not None:
            self.gate({"buttons": ["l"]})
        self.check()
        self.clicks.append((fx, fy))
        self.game.click(fx, fy)


def scaled(path, k=0.1):
    p = json.loads(json.dumps(path))
    for st in p["steps"]:
        for key, floor in (("settle_s", 5.0), ("timeout_s", 5.0), ("ready_wait_s", 1.0)):
            if key in st:
                st[key] = max(floor, st[key] * k)
    return p


def case(path, refs, frames, **kw):
    game = FakeGRB(frames, **kw)
    keys = ReplayKeys(game)
    keys.pad = PadStub(game)
    log, err = [], None
    try:
        gd.run_path(scaled(path), refs, game.grab, keys, log=log, poll_s=0.05)
    except gd.Abort as e:
        err = e.kind
    finally:
        keys.release_all(final=True)
    sent = keys.pad.sent
    runs = [x for i, x in enumerate(sent) if i == 0 or x != sent[i - 1]]
    return {"abort": err, "steps": [(s["step"], s["result"]) for s in log], "pad": runs, "clicks": len(keys.clicks),
            "pad_out": keys.pad_out, "not_ready": sum(s.get("not_ready", 0) for s in log),
            "never_ready": any(s.get("result") == "stopped: never ready" for s in log),
            "arrived_early": sum(s.get("arrived_early", 0) for s in log),
            "moved_on": sum(s.get("moved_on", 0) for s in log)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--record", required=True, help="the record folder (with frames/)")
    ap.add_argument("--today", help="the harness-runs folder with 2026-12-04's runs (today's busy and loaded frames)")
    a = ap.parse_args()
    gd.memory_cap(1500)
    world = json.load(open(os.path.join(HERE, "launch-to-world-pad.json"), encoding="utf-8"))
    m3a = json.load(open(os.path.join(HERE, "launch-to-charselect-pad.json"), encoding="utf-8"))
    bg = json.load(open(os.path.join(HERE, "launch-to-world-bg.json"), encoding="utf-8"))
    refs = gd.refs_load(os.path.join(HERE, world["refs"]))
    gd.path_check(world, refs, "pad")
    gd.path_check(m3a, refs, "pad")
    gd.path_check(bg, refs, "pad", background=True)
    fd = os.path.join(a.record, "frames")
    frames = {}                                    # decoded once, before any clock runs
    for _n, lo, hi in SEGMENTS:
        for i in range(lo, hi + 1):
            hits = glob.glob(os.path.join(fd, f"{i:05d}_*_grb.png"))
            if len(hits) != 1:
                sys.exit(f"frame {i:05d} not found once in {fd}")
            frames[i] = gd.png_read(hits[0])
    today, modded_checked = None, 0
    if a.today:
        r = a.today
        busy = [os.path.join(r, "20261204-070056_full", "m3a", "seen_09_charselect.png"),
                os.path.join(r, "20261204-082141_m3b", "m3b", "seen_10_charselect.png"),
                os.path.join(r, "20261204-110428_W", "path", "seen_06_charselect.png")] + \
            [os.path.join(r, "20261204-123435_blips", "path", f"03_character_click{i}.png") for i in range(1, 21)]
        clear = sorted(glob.glob(os.path.join(r, "20261204-hold-b", "path", "00_character_click*.png"))) + \
            sorted(glob.glob(os.path.join(r, "20261204-hold-b", "hold_*.png")))
        selected = [os.path.join(r, "20261204-retest-gate", "path", "00_stuck.png"),
                    os.path.join(r, "20261204-retest-click2", "path", "00_stuck.png"),
                    os.path.join(r, "20261204-retest-2clicks", "path", "00_character_click1.png")]
        today = {"busy": [], "clear": [], "selected": []}
        for kind, files in (("busy", busy), ("clear", clear), ("selected", selected)):
            for i, fp in enumerate(files):
                f = gd.png_read(fp)                         # full size: halved, the busy ones read unknown
                want_busy = kind == "busy"
                if (gd.charsel_busy(f) is not None) != want_busy:
                    sys.exit(f"{fp}: charsel_busy says {gd.charsel_busy(f)}, expected {'busy' if want_busy else 'loaded'}")
                frames[f"{kind}:{i}"] = f
                today[kind].append(f"{kind}:{i}")
        # The modded install's first launch (2026-12-06), checked only: busy (no model, the grey ring) and
        # loaded (a dark outfit and mask, which the old luma > 40 floor called busy). Skipped when absent.
        for name, want_busy in (("launch_charselect_00_t157.png", True), ("launch_charselect_01_t160.png", False)):
            fp = os.path.join(r, "20261206-modded-watch2", name)
            if os.path.exists(fp):
                f = gd.png_read(fp)
                if (gd.charsel_busy(f) is not None) != want_busy:
                    sys.exit(f"{fp}: charsel_busy says {gd.charsel_busy(f)}, expected {'busy' if want_busy else 'loaded'}")
                modded_checked += 1
    A, N = {"buttons": ["A"]}, {}
    ok_all = [("pass-title", "ok"), ("connect", "ok"), ("load", "ok"), ("character", "ok"), ("load-world", "ok"),
              ("settle", "ok")]
    want = {
        "happy": (world, {}, None, ok_all, [A, N], 1),
        "a_lost": (world, {"ignore_a": 1}, None, ok_all, [A, N, A, N], 1),
        "busy": (world, {"busy": True}, None, ok_all, [A, N], 1),
        "click_connecting": (world, {"connect_after_click": True}, None, ok_all, [A, N], 1),
        "pad_mode": (world, {"pad_mode": True}, None, ok_all, [A, N], 1),
        "click_lost": (world, {"ignore_click": 1}, None, ok_all, [A, N], 2),
        "click_dead": (world, {"ignore_click": 99}, "did_not_arrive", None, [A, N], 6),
        "pointer_ignored": (world, {"follows": False}, "did_not_arrive", None, [A, N], 6),
        "bg_path": (bg, {"busy": True}, None, ok_all, [A, N], 1),
        "late_loading": (world, {"start": "loading1"}, None,
                         [("pass-title", "already there"), ("connect", "already there"), ("load", "ok"),
                          ("character", "ok"), ("load-world", "ok"), ("settle", "ok")], [], 1),
        "at_charselect": (world, {"start": "charselect"}, None,
                          [("pass-title", "already there"), ("connect", "already there"), ("load", "already there"),
                           ("character", "ok"), ("load-world", "ok"), ("settle", "ok")], [], 1),
        "in_world": (world, {"start": "world"}, None,
                     [("pass-title", "already there"), ("connect", "already there"), ("load", "already there"),
                      ("character", "already there"), ("load-world", "already there"), ("settle", "ok")], [], 0),
        "unknown_menu": (world, {"unknown_menu": True}, "did_not_arrive", None, [A, N], 0),
        "m3a": (m3a, {}, None, [("pass-title", "ok"), ("connect", "ok"), ("load", "ok"), ("at-character", "ok")],
                [A, N], 0),
    }
    at_cs = [("pass-title", "already there"), ("connect", "already there"), ("load", "already there"),
             ("character", "ok"), ("load-world", "ok"), ("settle", "ok")]
    if today:
        want.update({
            "today_busy": (world, {"start": "charselect", "today": today, "busy": True, "busy_grabs": 25,
                                   "two_click": True}, None, at_cs, [], 2),
            "today_selected": (world, {"start": "charselect", "today": today, "two_click": True, "selected": True},
                               None, at_cs, [], 1),
            "today_stuck": (world, {"start": "charselect", "today": today, "busy": True, "busy_grabs": 10 ** 9},
                            "did_not_arrive", None, [], 0),
            "today_bg": (bg, {"start": "charselect", "today": today, "busy": True, "busy_grabs": 25,
                              "two_click": True}, None, at_cs, [], 2),
        })
    waited = {"busy": lambda r: r["not_ready"] > 0, "bg_path": lambda r: r["not_ready"] > 0,   # the gate saw busy
              "today_busy": lambda r: r["not_ready"] > 0, "today_bg": lambda r: r["not_ready"] > 0,
              "today_stuck": lambda r: r["never_ready"],
              "today_selected": lambda r: r["arrived_early"] + r["moved_on"] == 1,      # the second click
              "happy": lambda r: r["arrived_early"] + r["moved_on"] == 1}                 # refused by its gate
    bad = 0
    for name, (path, kw, abort, steps, pad, clicks) in want.items():
        r = case(path, refs, frames, **kw)
        good = (r["abort"] == abort and (steps is None or r["steps"] == steps) and r["pad"] == pad
                and r["clicks"] == clicks and not r["pad_out"]
                and not any("B" in s.get("buttons", []) for s in r["pad"])
                and waited.get(name, lambda r: True)(r))
        bad += not good
        print(json.dumps(dict(r, case=name, ok=good)), flush=True)
    print(json.dumps({"cases": len(want), "failed": bad, "modded_frames_checked": modded_checked}))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
