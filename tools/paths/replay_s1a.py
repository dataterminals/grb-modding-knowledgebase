"""Replay a pad path against a fake GRB made of the S1a launch screenshots: no game, no pad, no input.

    python tools/paths/replay_s1a.py --shots <S1a run>/watch/shots [--path P] [--refs R]

The fake game shows the recorded screens in launch order: the title (shots 002-004) until pad A is
pressed, then the connecting dialog (005), the loading hints (006-008), then the world (009-035). It
advances one recorded screen per few grabs, not in real time, and the path's own timeouts are scaled
down, so a run takes seconds. A stand-in pad records every report. The real run_path, path JSON and
reference screens are used. Seven cases:

  happy       title -> A -> connecting -> loading -> world; the pad sends A, then neutral, nothing else
  a_missed    the first A is ignored; the step presses A again from the title only
  menu        an unknown screen (a flat grey stand-in for a main menu) follows the dialog: the run stops
              there (did_not_arrive), the pad ends at neutral, and nothing live goes out afterwards
  late        the path starts while the game is already loading: the first two steps skip themselves
  no_title    the title never comes (an unknown screen from the start): the run stops before any press
  on_dialog   someone clicked past the title before the path started: it starts on the connecting
              dialog, the title step skips itself, nothing is pressed
  in_world    the world is up before the path starts (a fast click-through): every step but the last
              skips itself, the last confirms the world held, nothing is pressed

Exit 0 when every case behaves, 1 otherwise. stdlib only; reads PNGs, writes nothing. Memory is
capped at 1.5 GB (35 full-size frames are ~190 MB)."""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import grb_drive as gd  # noqa: E402

ORDER = {"title": ("002", "003", "004"), "connecting": ("005",), "loading": ("006", "007", "008")}


class FakeGRB:
    """The recorded screens as a state machine: title until A, then timed screens."""

    def __init__(self, frames, start="title", grabs_per_screen=3, unknown_after=None, ignore_a=0):
        self.frames, self.state, self.n = frames, start, 0
        self.per = grabs_per_screen
        self.unknown_after = unknown_after          # this screen is followed by an unknown one, for good
        self.ignore_a = ignore_a
        self.grey = gd.Frame(frames["world"][0].w, frames["world"][0].h,
                             bytes([128, 128, 128, 255]) * (frames["world"][0].w * frames["world"][0].h))

    def press(self, buttons):
        if "A" in buttons and self.state == "title":
            if self.ignore_a:
                self.ignore_a -= 1
                return
            self.state, self.n = "connecting", 0

    def grab(self):
        self.n += 1
        if self.state == "unknown":
            return self.grey
        seq = self.frames[self.state]
        f = seq[(self.n - 1) % len(seq)]
        if self.state in ("connecting", "loading") and self.n >= self.per * len(seq):
            nxt = "unknown" if self.unknown_after == self.state else \
                {"connecting": "loading", "loading": "world"}[self.state]
            self.state, self.n = nxt, 0
        return f


class PadStub:
    """Records every report; the game sees a press only on a button's down-edge, as a real game does
    (a held button is resent every few ms since 2026-12-04, --pad-repeat-ms)."""

    def __init__(self, game):
        self.game, self.sent, self.down = game, [], set()

    def send(self, **kw):
        self.sent.append(kw)
        now = set(kw.get("buttons", []))
        new = sorted(now - self.down)
        self.down = now
        if new:
            self.game.press(new)


def scaled(path, k=0.02):
    """The path with its waits for screens cut to k of their length (the fake game is quick)."""
    p = json.loads(json.dumps(path))
    for st in p["steps"]:
        for key, floor in (("settle_s", 1.0), ("timeout_s", 1.5)):
            if key in st:
                st[key] = max(floor, st[key] * k)
    return p


def case(name, path, refs, frames, **game_kw):
    game = FakeGRB(frames, **game_kw)
    keys = gd.Keys(None, None, dry=False, deadline_s=120)
    keys.pad = PadStub(game)
    log, err = [], None
    try:
        gd.run_path(scaled(path), refs, game.grab, keys, log=log, poll_s=0.05)
    except gd.Abort as e:
        err = e.kind
    finally:
        keys.release_all(final=True)
    sent = keys.pad.sent
    runs = [x for i, x in enumerate(sent) if i == 0 or x != sent[i - 1]]   # each held state once
    return {"case": name, "abort": err, "steps": [(s["step"], s["result"]) for s in log],
            "pad": runs, "reports": len(sent), "pad_out": keys.pad_out}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--shots", required=True, help="the S1a run's watch/shots folder (layer 1's screenshots)")
    ap.add_argument("--path", default=os.path.join(HERE, "title-to-world-pad.json"))
    ap.add_argument("--refs", help="default: the path's own refs")
    a = ap.parse_args()
    gd.memory_cap(1500)
    path = json.load(open(a.path, encoding="utf-8"))
    refs = gd.refs_load(a.refs or os.path.join(os.path.dirname(os.path.abspath(a.path)), path["refs"]))
    gd.path_check(path, refs, "pad")
    names = sorted(n for n in os.listdir(a.shots) if n.endswith(".png"))
    frames = {st: [gd.png_read(os.path.join(a.shots, n)) for n in names if n[:3] in tags]
              for st, tags in ORDER.items()}
    frames["world"] = [gd.png_read(os.path.join(a.shots, n)) for n in names if "009" <= n[:3] <= "035"]
    if not all(frames.values()):
        sys.exit(f"missing screens in {a.shots}: {[k for k, v in frames.items() if not v]}")
    A, N = {"buttons": ["A"]}, {}
    want = {
        "happy": ({}, None, [("pass-title", "ok"), ("connect", "ok"), ("load", "ok"), ("settle", "ok")], [A, N]),
        "a_missed": ({"ignore_a": 1}, None, None, [A, N, A, N]),
        "menu": ({"unknown_after": "connecting"}, "did_not_arrive", None, [A, N]),
        "late": ({"start": "loading"}, None,
                 [("pass-title", "already there"), ("connect", "already there"), ("load", "ok"), ("settle", "ok")], []),
        "no_title": ({"start": "unknown"}, "unknown_screen", None, []),
        "on_dialog": ({"start": "connecting"}, None,
                      [("pass-title", "already there"), ("connect", "ok"), ("load", "ok"), ("settle", "ok")], []),
        "in_world": ({"start": "world"}, None, [("pass-title", "already there"), ("connect", "already there"),
                                                ("load", "already there"), ("settle", "ok")], []),
    }
    bad = 0
    for name, (kw, abort, steps, pad) in want.items():
        r = case(name, path, refs, frames, **kw)
        good = (r["abort"] == abort and (steps is None or r["steps"] == steps) and r["pad"] == pad
                and not r["pad_out"] and not any("B" in s.get("buttons", []) for s in r["pad"]))
        bad += not good
        print(json.dumps(dict(r, ok=good)))
    print(json.dumps({"cases": len(want), "failed": bad}))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
