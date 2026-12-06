#!/usr/bin/env python3
"""
grb_drive.py - the test harness's hands and eyes for GRB (harness layer 2).

Synthetic input, window capture, a screen-state check, a scripted menu path,
and a hem-motion metric for the kilt cloth test (lane 2A, STEP 1). Stdlib plus
ctypes, Windows only. It never reads or writes game files: it sees the screen
and presses keys, nothing else.

    python tools/grb_drive.py --selftest                     # no game; skips its window while GRB runs
    python tools/grb_drive.py find [--pid P]                 # GRB's window: rect, mode, focus, elevation
    python tools/grb_drive.py capture --run-dir D [--burst N --interval-ms M --scale 2]
    python tools/grb_drive.py capture --run-dir D --burst 160 --interval-ms 50 --granted G \\
        --during "#stand wait:2000 #sprint LSHIFT+W:3000 #settle wait:3000"
    python tools/grb_drive.py send --granted G ESC wait:800 "W:1500"        # GRB must be in front
    python tools/grb_drive.py run --script kilt-motion --pid P --run-dir D --granted G [--baseline B]
    python tools/grb_drive.py run --script kilt-motion --input pad --pid P --run-dir D --granted G
    python tools/grb_drive.py run --script prepare --input pad --pid P --run-dir D --granted G [--need-day] \\
                                  [--stand-by sprint|crouch] [--stance-button B]
    python tools/grb_drive.py run --script quit --pid P --run-dir D --granted G [--wait-exit 90]
    python tools/grb_drive.py run --script path.json --refs refs.json --pid P --run-dir D --granted G
    python tools/grb_drive.py run --script tools/paths/title-to-world-pad.json --input pad --pid P \\
        --run-dir D --granted G         # title -> world on the pad (screens from S1a; tools/paths/)
    python tools/grb_drive.py ref add NAME --refs refs.json [--region fx,fy,fw,fh ...]
    python tools/grb_drive.py ref add world --refs refs.json --detector minimap
    python tools/grb_drive.py where --refs refs.json [--frame shot.png]
    python tools/grb_drive.py hem --frames DIR --roi x,y,w,h --sample x,y,w,h [--bg x,y,w,h] \\
        --save-baseline base.json                    # calibrate on vanilla
    python tools/grb_drive.py hem --frames DIR --baseline base.json      # verdict for a run
    python tools/grb_drive.py release               # let go of keys a killed run left held down
    python tools/grb_drive.py record --run-dir D --granted G [--log-input] [--max-s 600]   # a launch, by hand
    python tools/grb_drive.py await-game --run-dir D --granted G [--max-s 300]   # Steam launch -> GRB's window
    python tools/grb_drive.py run --script tools/paths/launch-to-world-pad.json --input pad --pid P --take-focus \\
                                  --run-dir D --granted G     # title -> character select (one click) -> world
  The background route (notes 3.4): GRB behind the maintainer's windows, focus borrowed only in blips:
    python tools/grb_drive.py await-game --background --run-dir D --granted G     # gives the front back
    python tools/grb_drive.py run --script tools/paths/launch-to-world-bg.json --input pad --background \\
                                  --pid P --run-dir D --granted G     # two blips: A at the title, the click
    python tools/grb_drive.py run --script prepare --observe-only --pid P --run-dir D --granted G
    python tools/grb_drive.py run --script quit --pid P --run-dir D --granted G   # WM_CLOSE works from behind

BACKGROUND. With --background a path JSON runs while the maintainer keeps working. GRB stays behind their
windows and its screens are read through printwindow; nothing is sent between blips (an event there is
refused, kind internal), and their input there stops nothing. A step with "focus": "blip" borrows the
focus for its send: at a 2 s gap in their input, with swallow mode on (their keys, clicks and moves are
held back from every window, at most 3 s, and the first one aborts the blip, which is tried again at the
next gap), then the front and the pointer are given back. A focus keeper gives the front back when GRB
takes it by itself (await-game --background has one too, for the launch's windows); a run that starts
with GRB in front gives it back to the maintainer's topmost window. A step's "press_when" makes its press
wait for a ready screen ("charsel_loaded": character select with no spinner and the operator model up, on
3 looks in a row): it waits with looks only, nothing sent, and the gate checks again right before the
button. Not ready is no press, tried again "ready_tries" times ("press_on", a ready screen named by its
references, still works the same way). A gate that finds the screen already on one of the step's "until"
screens counts it as arrival: nothing more is pressed (a first click that already loaded the character).

The harness contract v1 (meta/test-harness.md section 10.1, branch test-harness): stdout carries
ONE JSON object, printed last, with tool, cmd, contract, ok, error, pid, run_dir and granted;
human text goes to stderr. Exit codes:

    0 did it, and the result is positive
    1 ran, negative: a step aborted (real input, focus lost, an unknown screen), no usable
      frames, the game still up after `quit`, a metric that can't tell
    2 usage error, nothing done
    3 no GRB process or window, or access denied
    4 internal error (the JSON is still printed; the traceback goes to stderr)
    5 refused by a guard, nothing done: no --granted, or the game not in front at the start

`abort_kind` in the JSON names the case: real_input, focus_lost, unknown_screen, did_not_arrive,
not_in_front, not_quiet, no_granted, no_capture, capture_failed, still_running, quit_failed,
indeterminate, guard_failed, guard_lost, deadline, window_hung, unreleased, halted, stop_screen,
no_window, usage, pad_unavailable (exit 4: no ViGEm bus, or the pad didn't plug; nothing sent),
pad_failed (exit 4: the bus refused a report mid-run), screen_changed (a path: the fresh look right
before a press didn't show the step's screen; nothing pressed), stale_frame (no recent frame to look
at before a press), and for prepare: not_in_world, not_day, stance_unclear.

Shared flags, before or after the command: --pid P (only that process; GRB is never picked by
name then), --run-dir D (every file goes under D), --granted "<who said yes, when>" (required to
send input or to close the game), --exe NAME and --hwnd N (aim at another window), --mem-mb N
(Job Object cap, default 1536), --deadline-s N (input stops by itself after N s; default 100,
or a path's step budget plus 60 s; 0 = never: keep it under the caller's own bound, which kills
without letting go of keys). Every
wait has a bound: --wait-focus (10 s), --wait-exit (90 s), and each path step's timeout_s.

`release --granted G` lets go of keys and mouse buttons a killed run left held down (each run keeps
a held file in %TEMP% for this; every input command also does it first, by itself).

Named scripts for `run`:
    kilt-motion  from "world loaded": stand 3 s, walk 2 s, stop 2 s, sprint 3 s, settle 3.5 s,
                 swing the camera and back, settle 2 s; half-size frames (--scale 2) every
                 --interval-ms (100) under D/motion with phases; with --baseline, the hem verdict
                 (calibrate that baseline on kilt-motion frames too, so the sizes match). Needs
                 GRB in front. Worst case ~33 s: 10 s focus wait, 17.5 s motion, ~5 s saving.
                 --input pad: the same phases from a virtual Xbox 360 pad (tools/grb_drive_pad.py,
                 needs the ViGEmBus driver): plugged once GRB is in front and the keyboard and mouse
                 are quiet, a verified-neutral report first, unplugged before the command returns (the
                 driver unplugs it on a kill too). GRB reads a pad only while it is in front (live
                 2026-12-03), so the focus checks stay. The guard leaves our own pad's XInput slot alone
                 and still trips on the keyboard, the mouse and any other pad. The motion check skips
                 the bottom fifth of the picture, where the pad's connect toasts appear. Its sprint is
                 a chain: the stick forward, then LS down 0.6 s into the move and held with the stick
                 to 3 s (LS with the stick from a standstill didn't sprint, live 2026-12-03; this is
                 untested). The click reading, for --sequence: SPRINT_CLICK in the source.
                 Before a run is trusted, its frames must show motion, or it exits 1 did_not_arrive:
                 the median walk/sprint/turn frame must differ from the stand phase --min-motion (2)
                 times more than the median stand frame does, on a coarse brightness-free fingerprint
                 (32-column grid of cell means, z-scored; distance 1 - r; a floor of 0.04). Night,
                 dusk and a lightning flash on under half the moving frames don't fool it; frames too
                 flat to read (black, a fade) fail closed. The `moved` step's by_phase gives each
                 moving phase alone (a 2 s walk at night ramps up: A1 read walk 1.17, sprint 5.77).
    prepare      (--input pad only) a known start before driving, each item reported as observed, set
                 or flagged in the JSON's "prepare", or the run stops (exit 1) with the reason, the pad
                 neutral and unplugged. In order: in the world (the HUD minimap, checked again before
                 every press: B on a menu goes back, on the connecting dialog it cancels; else
                 not_in_world); the HUD (kept on: the world check needs it); the light (day, dusk or
                 night from the picture's bright tail; night is flagged, --need-day stops on it,
                 not_day); a 2 s walk forward that must move the picture (GRB acts on the pad, else
                 did_not_arrive) and leaves the camera behind the operator; then the stance.
                 --stand-by sprint (the default): kilt-motion's held sprint (stick, then LS held from
                 0.6 s to 3 s) and a stop. The minimap's ground speed (ground_speed: the map's shift
                 over pairs of frames 1 s apart) must be at least 1.25x the walk's (LS ignored: 0.85-1.00
                 on D1-D3; the sprint of 2026-12-04: 1.58), else stance_unclear. GRB ends a sprint
                 standing, also at rest afterwards (seen live from a crouch; from prone, inferred), so
                 the stance is "set"; third person is flagged, not checked. ~13 s. Needs Steam Input
                 off for GRB: with it on, no pad button reaches it (notes §1.15).
                 --stand-by crouch: toggle and watch with --stance-button (default B): press it,
                 measure how far the operator moved against the scene, repeat; a press that lowered
                 them followed by one that raised them proves they now stand (2 presses from standing,
                 3 from a crouch, 4 from prone; else stance_unclear). Live on 2026-12-04 neither B nor
                 RS changed the stance, so this waits for GRB's crouch button (notes §1.15).
                 Frames of every move under D/prepare, with each burst's frames.json.
    quit         posts WM_CLOSE to the game window (what its title-bar X does), then waits for
                 the process to exit. No focus or keys needed (--confirm-key adds one press).

RECORD. `record` watches while the maintainer launches GRB and clicks through by hand, to build a
path from: it sends nothing, takes no focus and opens no window. About 3 times a second, if a window
of GRB or Ubisoft Connect is in front, it crops each of their windows from a whole-monitor grab (DXGI
duplication per monitor, BitBlt where that fails) and saves it half size under D/record/frames,
unless it is the same as that window's last frame. With any other app in front it saves nothing. It
stops by itself once GRB shows its HUD minimap for --world-s (3 s), at --max-s (600), when the stop
file (D/STOP) appears, or on Ctrl+C. D/record/index.jsonl lists the frames and each change of the
app in front. --log-input adds D/record/input.jsonl, from the guard's hooks used only to observe,
and XInput button edges. An event is kept only if GRB's or Connect's window was in front when it
happened. Keys: navigation keys by name, any other key only as "char key". Clicks and wheel are
kept with their position as a fraction of the window under them, inside GRB's or Connect's windows
only; mouse moves are never kept. Input in another app leaves one "input elsewhere" line per tick,
saying nothing more. Notes §3.2.

AWAIT. `await-game` runs from a Steam launch until GRB's main window is up, read-only, as record is: it
sends nothing, takes no focus, and never clicks Ubisoft Connect. Windows already open when it starts are
left out. A new Connect window showing its launch splash (tools/paths/connect-screens.json) or nothing
yet is fine; any other Connect screen held --connect-screen-s (30) stops it, connect_screen (a sign-in,
terms, an update, a cloud-save conflict: a person decides), and Connect showing for --connect-max-s
(120) stops it, connect_stuck. GRB's main window (1000 px wide or more, so never its 466x310 splash),
held for two looks, is ready: exit 0 with its pid and hwnd. Frames of each Connect state go under
D/await. Notes §3.3.

INPUT. Keys go out through SendInput as set-1 scan codes (KEYEVENTF_SCANCODE,
plus EXTENDEDKEY for the E0 keys), the codes GRB's own DefaultBindings.map uses
(W=17, Esc=1, Up=200 = 0x80|0x48, DirectInput's DIK numbering). Each event
carries dwExtraInfo 0x47524244 ('GRBD'). Before every event the tool checks
that the target window is the foreground window and responding, and stops
(exit 1, focus_lost) if not; it checks again right after, and reports a window an event may
have reached instead. It doesn't pull GRB to the front while the keyboard or
mouse is in use: it waits for the maintainer's click instead. While input runs,
low-level keyboard and mouse hooks watch for input that isn't ours: a real key,
a mouse button or wheel, a hand on the mouse (a few moves in quick succession),
keys or buttons injected by any other program, or a gamepad (polled through
XInput) stops the run (exit 1, real_input). The hooks are re-installed every second, and the
tool stops (exit 1, guard_lost) if its own events stop coming back through them. Every key
and mouse button it holds is released on any exit it lives through; a held file
in %TEMP% lets the next run, or `release`, let go after a kill. The maintainer
takes control back by touching the keyboard, the mouse or a pad. Sequence tokens:

    W            tap (60 ms)            W:2000       hold 2 s
    LSHIFT+W:3000  chord, held 3 s      wait:500     pause
    mouse:dx,dy  relative move          lclick rclick  wheel:+1
    click:fx,fy  move the pointer to a fraction of the client area (absolute), then left-click. The guard must
                 have seen that move (else guard_lost); right before the button goes down, after the screen
                 gate, the pointer must still be there (2 px) and the target under it (else click_blocked)
    point:fx,fy  move the pointer there, no button (a real mouse there shows GRB's card popup; ours doesn't)
    vk:ESC       a virtual-key-only tap (no scan code), for the A/B question
    #name        phase mark (frames.json labels each frame with the phase it fell in)
    pad:ls=0,32767:2000   (--input pad only) the left stick full forward for 2 s, then neutral;
                 parts joined by +: ls=X,Y rs=X,Y (-32768..32767, +Y forward), lt=N rt=N (0..255),
                 buttons A B X Y LB RB LS RS START BACK UP DOWN LEFT RIGHT (never GUIDE).
    pad:ls=0,32767:600/ls=0,32767+LS:150/ls=0,32767:2250   a chain: segments joined by /, with no
                 neutral report between them (the stick never lets go), neutral only at its end;
                 here: move, click LS while moving, keep moving (the click reading of sprint).
                 A sequence is either keys and mouse or pad, never both (exit 2).
                 A held segment resends its report every 16 ms, like a real pad's state stream
                 (--pad-repeat-ms N; 0 = one report per segment, the behaviour before 2026-12-04).

Home, PrintScreen and the Windows keys are not in the table: Home toggles ReShade's
overlay on SylDesk, and the overlay swallows input.

CAPTURE. Three methods: `dxgi` (DXGI desktop duplication of the output holding
the window, cropped to the client rect), `bitblt` (GDI copy of that screen
rect), `printwindow` (PrintWindow with PW_RENDERFULLCONTENT). dxgi and bitblt
read the composed desktop, so the window must be visible and unoccluded;
printwindow asks the window itself. `auto` tries dxgi, then bitblt, then
printwindow, and keeps the first that returns a non-blank frame. Frames are
written as RGB PNGs after the burst (kept in memory up to ~900 MB, then
spilled to disk as they come).

STATE CHECK. A reference file holds, per named screen state, small luminance
thumbnails of chosen regions (fractions of the client area), taken from real
frames with `ref add`. `where` scores the current frame against each state
(Pearson correlation and mean absolute difference per region) and answers the
best state that passes, or "unknown". `run` walks a JSON path of steps, each
{"expect": [...], "send": "...", "until": [...], "timeout_s": N}: confirm the
state is in `expect`, act, confirm it reached `until`; anything else stops with
exit 1 and a saved frame. A retry presses again only while the screen is still
one the step expects. Path-level options: "groups" (a name for a list of
states), "refines" (child: parent, so a sub-state such as "kilt-highlighted"
wins over its list without being ambiguous), "popups" (a screen met while
waiting is dismissed with its own keys at most `max` times per run, or, with
"stop": true, stops the run: terms, store, disconnect), "stable" (polls in a
row before a target counts). Pseudo-states: "unknown" (nothing passes) and
"gone" (the game window no longer exists: the end of a quit path, after which
the run waits --wait-exit for the process). A state can instead be a detector
(`ref add NAME --detector minimap`): GRB's in-world HUD minimap, seen by its
thin ring and the player arrow at its centre, which hold whatever the map or
the scene shows; that is how `world` is recognised. `run PATH --input pad`
sends pad: tokens from a virtual pad, plugged after GRB is in front; any stop
goes neutral and unplugs. tools/paths/ holds GRB's launch screens (from the
S1a screenshots), the title -> world pad path, and replay_s1a.py, which plays
the path against those screenshots offline.

HEM METRIC (v2). A colour model of the kilt (a 16x16x16 RGB LUT: first the
sample box vs. a not-kilt box, then refined on the kilt that finds against
everything else in the search window, so trouser- and torso-coloured bins drop
out) marks kilt pixels in a window = the ROI widened by half its width each
side. The kilt is the most rectangle-like stack of runs near where vanilla's was
(legs, grass blades, HUD slivers and a same-coloured background blob are cut
away by width and robust edges); it is re-centred per frame. Per frame: top and
hem rows, waist width, drop = (hem - top) / width (free of shift and camera
distance), registered band coverage, the colours under the hem, flare, and
hem-region frame-difference energy. Position stats use settled frames only
(stand, and settle once the sway has died down). A run's lighting change
(brightness x colour temperature) is undone by a per-run channel gain, checked
against the kilt's shape. Verdict: `rides_up` (drop shorter than vanilla's by
more than max(5 %, 2.5 x vanilla sway), or the hem higher in the ROI by more
than max(0.04, 2.5 x sway) + the scale change, or under half of vanilla's band
still covered), `hangs`, `unclear` (e.g. the whole kilt moved with its shape:
camera pitch?), `indeterminate` (kilt not found, cut by the frame edge, hem at
the ROI bottom, camera distance off by > 30 %, or a raised hem over something
that is not what vanilla had under it: grass, a prop). Thresholds are
synthetic-calibrated first guesses: see meta/notes-harness-input.md.

READ-ONLY with respect to the game install. Written 2026-12-03 for the lane 2A
harness; what was verified live and what is inferred is in
meta/notes-harness-input.md and the research log.
"""
import argparse
import atexit
import ctypes
import json
import math
import operator
import os
import re
import statistics
import struct
import sys
import tempfile
import threading
import time
import uuid
import zlib

VERSION = 1
GRB_EXES = ("grb.exe", "grb_vulkan.exe")
MARK = 0x47524244                    # 'GRBD': dwExtraInfo on every event this tool injects

# Exit codes: the harness contract v1 (meta/test-harness.md section 10.1, branch test-harness).
# The detail travels in the JSON as `abort_kind`.
EXIT_OK, EXIT_NEG, EXIT_USAGE, EXIT_NOGAME, EXIT_INTERNAL, EXIT_REFUSED = 0, 1, 2, 3, 4, 5

TAP_MS = 60
MAX_HOLD_MS = 60000                  # the longest hold a sequence token may ask for
PAD_SETTLE_MS = 3000                 # a pad path waits this long after plugging before its first step: GRB
                                     # took a new pad ~2 s after the plug, live 2026-12-04 (notes §1.15)
PAD_REPEAT_MS = 16                   # a held pad segment resends its report this often, like a real pad's
                                     # state stream (--pad-repeat-ms; 0 = one report per segment, as before)
FRAME_BUDGET = 900 << 20             # bytes of frames held in memory before spilling to disk
HEARTBEAT_SLACK = 100                # one unseen event in this many is a dropped event, not a deaf hook
HEARTBEAT_SLACK_MAX = 3              # ...but never more than this many, however long the run
HEARTBEAT_S = 0.5                    # our own events must come back through the guard's hooks within this
QUIET_S = 0.5                        # no real input for this long (and this long after focus) before the first event
BLIP_QUIET_S = 2.0                   # background mode: a blip waits for this long a gap in the maintainer's input
BLIP_FOCUS_S = 0.3                   # ...and needs GRB (or, after, the maintainer's window) in front this fast
BLIP_TRIES = 5                       # a blip step's tries (each at a new gap) before did_not_arrive
KEEP_BACKOFF_MAX_S = 8.0             # the focus keeper's give-backs while GRB keeps taking the front: 1, 2, 4, 8 s
IDLE_BEFORE_TAKE_S = 2.0             # don't pull GRB to the front if the keyboard/mouse was used this recently
DEADLINE_S = 100.0                   # input stops by itself before a caller's 120 s tool timeout can kill us
HELD_DIR = os.environ.get("GRB_DRIVE_HELD_DIR") or tempfile.gettempdir()   # grb_drive_held_<pid>.json


def _key_trip(kind, wp, k):
    """A guard trip's record of a key event: what, which key, and how it was sent (flags: 0x10 injected,
    0x80 up; extra: the sender's mark, ours being MARK), so a trip explains itself without asking anyone."""
    return {"kind": kind, "vk": int(k.vkCode), "sc": int(k.scanCode), "msg": int(wp), "flags": int(k.flags),
            "extra": int(k.dwExtraInfo or 0)}


def _mouse_trip(kind, wp, m, last_ours=None, last_pt=None):
    """A guard trip's record of a mouse event: what, where, how it was sent (flags: 0x01 injected), the
    sender's mark, how far it was from where our own last marked mouse event was, and from the last point
    the hook saw before it, i.e. how far it moved the cursor (px; None before any)."""
    x, y = int(m.pt.x), int(m.pt.y)
    d = None if last_ours is None else round(math.hypot(x - last_ours[0], y - last_ours[1]), 1)
    dl = None if last_pt is None else round(math.hypot(x - last_pt[0], y - last_pt[1]), 1)
    return {"kind": kind, "msg": int(wp), "pt": [x, y], "flags": int(m.flags), "extra": int(m.dwExtraInfo or 0),
            "from_ours_px": d, "from_last_px": dl}


def _cursor_pos():
    """Where the cursor is (GetCursorPos). In a low-level mouse hook, for hardware input, that is still where
    it was before the event: the zero-move exception's own check that the event moves nothing."""
    p = wt.POINT()
    if not user32.GetCursorPos(ctypes.byref(p)):
        return None
    return int(p.x), int(p.y)


class Abort(Exception):
    """A clean stop: a contract exit code, a reason, and a kind (real_input, focus_lost, ...)."""

    def __init__(self, code, reason, kind=None, **extra):
        super().__init__(reason)
        self.code, self.reason, self.kind, self.extra = code, reason, kind, extra


# --------------------------------------------------------------------------- Win32 plumbing

IS_WIN = os.name == "nt"
if IS_WIN:
    from ctypes import wintypes as wt

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    LRESULT = ctypes.c_ssize_t
    ULONG_PTR = ctypes.c_size_t
    HRESULT = ctypes.c_long
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)
    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                    ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                    ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]

    class _INPUTU(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wt.DWORD), ("u", _INPUTU)]

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [("vkCode", wt.DWORD), ("scanCode", wt.DWORD), ("flags", wt.DWORD),
                    ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class MSLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [("pt", wt.POINT), ("mouseData", wt.DWORD), ("flags", wt.DWORD),
                    ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                    ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT),
                    ("dwFlags", wt.DWORD), ("szDevice", wt.WCHAR * 32)]

    class PAINTSTRUCT(ctypes.Structure):
        _fields_ = [("hdc", wt.HDC), ("fErase", wt.BOOL), ("rcPaint", wt.RECT), ("fRestore", wt.BOOL),
                    ("fIncUpdate", wt.BOOL), ("rgbReserved", wt.BYTE * 32)]

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", WNDPROC),
                    ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE),
                    ("hIcon", wt.HICON), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
                    ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]

    class RAWINPUTDEVICE(ctypes.Structure):
        _fields_ = [("usUsagePage", wt.USHORT), ("usUsage", wt.USHORT), ("dwFlags", wt.DWORD),
                    ("hwndTarget", wt.HWND)]

    class RAWINPUTHEADER(ctypes.Structure):
        _fields_ = [("dwType", wt.DWORD), ("dwSize", wt.DWORD), ("hDevice", wt.HANDLE), ("wParam", wt.WPARAM)]

    class RAWKEYBOARD(ctypes.Structure):
        _fields_ = [("MakeCode", wt.USHORT), ("Flags", wt.USHORT), ("Reserved", wt.USHORT),
                    ("VKey", wt.USHORT), ("Message", wt.UINT), ("ExtraInformation", wt.ULONG)]

    class RAWMOUSE(ctypes.Structure):
        _fields_ = [("usFlags", wt.USHORT), ("ulButtons", wt.ULONG), ("ulRawButtons", wt.ULONG),
                    ("lLastX", wt.LONG), ("lLastY", wt.LONG), ("ulExtraInformation", wt.ULONG)]

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]

    class XINPUT_GAMEPAD(ctypes.Structure):
        _fields_ = [("wButtons", wt.WORD), ("bLeftTrigger", ctypes.c_ubyte), ("bRightTrigger", ctypes.c_ubyte),
                    ("sThumbLX", wt.SHORT), ("sThumbLY", wt.SHORT), ("sThumbRX", wt.SHORT), ("sThumbRY", wt.SHORT)]

    class XINPUT_STATE(ctypes.Structure):
        _fields_ = [("dwPacketNumber", wt.DWORD), ("Gamepad", XINPUT_GAMEPAD)]

    PHANDLER_ROUTINE = ctypes.WINFUNCTYPE(wt.BOOL, wt.DWORD)

    def _sig(dll, name, res, *args):
        f = getattr(dll, name)
        f.restype, f.argtypes = res, list(args)
        return f

    P = ctypes.POINTER
    _sig(user32, "GetForegroundWindow", wt.HWND)
    _sig(user32, "SetForegroundWindow", wt.BOOL, wt.HWND)
    _sig(user32, "BringWindowToTop", wt.BOOL, wt.HWND)
    _sig(user32, "ShowWindow", wt.BOOL, wt.HWND, ctypes.c_int)
    _sig(user32, "IsIconic", wt.BOOL, wt.HWND)
    _sig(user32, "IsWindow", wt.BOOL, wt.HWND)
    _sig(user32, "IsWindowVisible", wt.BOOL, wt.HWND)
    _sig(user32, "GetTopWindow", wt.HWND, wt.HWND)
    _sig(user32, "GetWindow", wt.HWND, wt.HWND, wt.UINT)
    _sig(user32, "GetLastActivePopup", wt.HWND, wt.HWND)
    _sig(user32, "IsWindowEnabled", wt.BOOL, wt.HWND)
    _sig(user32, "ShowWindowAsync", wt.BOOL, wt.HWND, ctypes.c_int)
    _sig(user32, "GetAsyncKeyState", ctypes.c_short, ctypes.c_int)
    _sig(user32, "EnumWindows", wt.BOOL, WNDENUMPROC, wt.LPARAM)
    _sig(user32, "GetWindowThreadProcessId", wt.DWORD, wt.HWND, P(wt.DWORD))
    _sig(user32, "GetWindowTextW", ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
    _sig(user32, "GetClassNameW", ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
    _sig(user32, "GetWindowRect", wt.BOOL, wt.HWND, P(wt.RECT))
    _sig(user32, "GetClientRect", wt.BOOL, wt.HWND, P(wt.RECT))
    _sig(user32, "ClientToScreen", wt.BOOL, wt.HWND, P(wt.POINT))
    _sig(user32, "GetWindowLongW", wt.LONG, wt.HWND, ctypes.c_int)
    _sig(user32, "AttachThreadInput", wt.BOOL, wt.DWORD, wt.DWORD, wt.BOOL)
    _sig(user32, "SendInput", wt.UINT, wt.UINT, P(INPUT), ctypes.c_int)
    _sig(user32, "MapVirtualKeyW", wt.UINT, wt.UINT, wt.UINT)
    _sig(user32, "GetSystemMetrics", ctypes.c_int, ctypes.c_int)
    _sig(user32, "WindowFromPoint", wt.HWND, wt.POINT)
    _sig(user32, "GetAncestor", wt.HWND, wt.HWND, wt.UINT)
    _sig(user32, "GetDC", wt.HDC, wt.HWND)
    _sig(user32, "ReleaseDC", ctypes.c_int, wt.HWND, wt.HDC)
    _sig(user32, "PrintWindow", wt.BOOL, wt.HWND, wt.HDC, wt.UINT)
    _sig(user32, "MonitorFromWindow", wt.HANDLE, wt.HWND, wt.DWORD)
    _sig(user32, "GetMonitorInfoW", wt.BOOL, wt.HANDLE, P(MONITORINFOEXW))
    _sig(user32, "SetWindowsHookExW", wt.HANDLE, ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD)
    _sig(user32, "UnhookWindowsHookEx", wt.BOOL, wt.HANDLE)
    _sig(user32, "CallNextHookEx", LRESULT, wt.HANDLE, ctypes.c_int, wt.WPARAM, wt.LPARAM)
    _sig(user32, "GetMessageW", wt.BOOL, P(wt.MSG), wt.HWND, wt.UINT, wt.UINT)
    _sig(user32, "PeekMessageW", wt.BOOL, P(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT)
    _sig(user32, "TranslateMessage", wt.BOOL, P(wt.MSG))
    _sig(user32, "DispatchMessageW", LRESULT, P(wt.MSG))
    _sig(user32, "PostThreadMessageW", wt.BOOL, wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM)
    _sig(user32, "RegisterClassExW", wt.ATOM, P(WNDCLASSEXW))
    _sig(user32, "UnregisterClassW", wt.BOOL, wt.LPCWSTR, wt.HINSTANCE)
    _sig(user32, "CreateWindowExW", wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int,
         ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID)
    _sig(user32, "DestroyWindow", wt.BOOL, wt.HWND)
    _sig(user32, "DefWindowProcW", LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    _sig(user32, "RegisterRawInputDevices", wt.BOOL, P(RAWINPUTDEVICE), wt.UINT, wt.UINT)
    _sig(user32, "GetRawInputData", wt.UINT, wt.HANDLE, wt.UINT, wt.LPVOID, P(wt.UINT), wt.UINT)
    _sig(user32, "BeginPaint", wt.HDC, wt.HWND, P(PAINTSTRUCT))
    _sig(user32, "EndPaint", wt.BOOL, wt.HWND, P(PAINTSTRUCT))
    _sig(user32, "FillRect", ctypes.c_int, wt.HDC, P(wt.RECT), wt.HBRUSH)
    _sig(user32, "InvalidateRect", wt.BOOL, wt.HWND, P(wt.RECT), wt.BOOL)
    _sig(user32, "UpdateWindow", wt.BOOL, wt.HWND)
    _sig(user32, "IsHungAppWindow", wt.BOOL, wt.HWND)
    _sig(user32, "GetLastInputInfo", wt.BOOL, P(LASTINPUTINFO))
    _sig(user32, "SetTimer", ULONG_PTR, wt.HWND, ULONG_PTR, wt.UINT, ctypes.c_void_p)
    _sig(user32, "KillTimer", wt.BOOL, wt.HWND, ULONG_PTR)
    _sig(kernel32, "GetTickCount", wt.DWORD)
    _sig(kernel32, "GetProcessTimes", wt.BOOL, wt.HANDLE, P(wt.FILETIME), P(wt.FILETIME), P(wt.FILETIME),
         P(wt.FILETIME))
    _sig(kernel32, "GetExitCodeProcess", wt.BOOL, wt.HANDLE, P(wt.DWORD))
    _sig(kernel32, "SetConsoleCtrlHandler", wt.BOOL, PHANDLER_ROUTINE, wt.BOOL)
    _sig(kernel32, "GetCurrentThreadId", wt.DWORD)
    _sig(kernel32, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
    _sig(kernel32, "QueryFullProcessImageNameW", wt.BOOL, wt.HANDLE, wt.DWORD, wt.LPWSTR, P(wt.DWORD))
    _sig(kernel32, "CloseHandle", wt.BOOL, wt.HANDLE)
    _sig(kernel32, "GetCurrentProcess", wt.HANDLE)
    _sig(kernel32, "GetModuleHandleW", wt.HMODULE, wt.LPCWSTR)
    _sig(advapi32, "OpenProcessToken", wt.BOOL, wt.HANDLE, wt.DWORD, P(wt.HANDLE))
    _sig(advapi32, "GetTokenInformation", wt.BOOL, wt.HANDLE, ctypes.c_int, wt.LPVOID, wt.DWORD, P(wt.DWORD))
    _sig(gdi32, "CreateCompatibleDC", wt.HDC, wt.HDC)
    _sig(gdi32, "CreateDIBSection", wt.HBITMAP, wt.HDC, P(BITMAPINFO), wt.UINT, P(ctypes.c_void_p),
         wt.HANDLE, wt.DWORD)
    _sig(gdi32, "SelectObject", wt.HGDIOBJ, wt.HDC, wt.HGDIOBJ)
    _sig(gdi32, "BitBlt", wt.BOOL, wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HDC,
         ctypes.c_int, ctypes.c_int, wt.DWORD)
    _sig(gdi32, "DeleteObject", wt.BOOL, wt.HGDIOBJ)
    _sig(gdi32, "DeleteDC", wt.BOOL, wt.HDC)
    _sig(gdi32, "CreateSolidBrush", wt.HBRUSH, wt.COLORREF)
    _sig(gdi32, "GdiFlush", wt.BOOL)


def set_dpi_aware():
    """Physical pixels everywhere: window rects, capture and input agree."""
    try:
        f = user32.SetProcessDpiAwarenessContext
        f.restype, f.argtypes = wt.BOOL, [ctypes.c_void_p]
        if f(ctypes.c_void_p(-4)):          # PER_MONITOR_AWARE_V2
            return "per-monitor-v2"
    except (AttributeError, OSError):
        pass
    try:
        ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
        return "per-monitor"
    except (AttributeError, OSError):
        return "unaware"


def memory_cap(mb):
    """Put this process in a Job Object with a hard memory limit (the game needs the rest)."""
    class IO(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in "abcdef"]

    class Basic(ctypes.Structure):
        _fields_ = [("t1", ctypes.c_longlong), ("t2", ctypes.c_longlong), ("flags", wt.DWORD),
                    ("mn", ctypes.c_size_t), ("mx", ctypes.c_size_t), ("apl", wt.DWORD),
                    ("aff", ctypes.c_size_t), ("pc", wt.DWORD), ("sc", wt.DWORD)]

    class Ext(ctypes.Structure):
        _fields_ = [("b", Basic), ("io", IO), ("pml", ctypes.c_size_t), ("jml", ctypes.c_size_t),
                    ("p1", ctypes.c_size_t), ("p2", ctypes.c_size_t)]
    k = kernel32
    _sig(k, "CreateJobObjectW", wt.HANDLE, wt.LPVOID, wt.LPCWSTR)
    _sig(k, "SetInformationJobObject", wt.BOOL, wt.HANDLE, ctypes.c_int, wt.LPVOID, wt.DWORD)
    _sig(k, "AssignProcessToJobObject", wt.BOOL, wt.HANDLE, wt.HANDLE)
    job = k.CreateJobObjectW(None, None)
    info = Ext()
    info.b.flags = 0x100                    # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    info.pml = int(mb) << 20
    ok = k.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info))
    ok = ok and k.AssignProcessToJobObject(job, k.GetCurrentProcess())
    memory_cap.job = job
    return bool(ok)


def vcall(obj, idx, restype, argtypes, *args):
    """Call COM method number idx of interface pointer obj (a c_void_p)."""
    vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0]
    fn = ctypes.cast(vtbl, ctypes.POINTER(ctypes.c_void_p))[idx]
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(fn)(obj, *args)


def release(obj):
    if obj and obj.value:
        vcall(obj, 2, ctypes.c_ulong, ())
        obj.value = None


def hr32(x):
    return x - (1 << 32) if x & 0x80000000 else x


class GUID(ctypes.Structure):
    _fields_ = [("Data1", ctypes.c_uint32), ("Data2", ctypes.c_uint16), ("Data3", ctypes.c_uint16),
                ("Data4", ctypes.c_ubyte * 8)]

    @classmethod
    def of(cls, s):
        return cls.from_buffer_copy(uuid.UUID(s).bytes_le)


# --------------------------------------------------------------------------- windows

def _rect(r):
    return [r.left, r.top, r.right, r.bottom]


def proc_image(pid):
    h = kernel32.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = wt.DWORD(1024)
        return buf.value if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else None
    finally:
        kernel32.CloseHandle(h)


def proc_elevated(pid=None):
    """True/False, or None when the process can't be queried (itself a hint of higher integrity)."""
    if pid is None:
        h, close = kernel32.GetCurrentProcess(), False
    else:
        h, close = kernel32.OpenProcess(0x1000, False, pid), True
        if not h:
            return None
    try:
        tok = wt.HANDLE()
        if not advapi32.OpenProcessToken(h, 8, ctypes.byref(tok)):     # TOKEN_QUERY
            return None
        try:
            val, n = wt.DWORD(), wt.DWORD()
            if not advapi32.GetTokenInformation(tok, 20, ctypes.byref(val), 4, ctypes.byref(n)):
                return None
            return bool(val.value)
        finally:
            kernel32.CloseHandle(tok)
    finally:
        if close:
            kernel32.CloseHandle(h)


def _proc_created(pid):
    """A process's creation time (FILETIME as an int), to tell it from a later process with its PID."""
    h = kernel32.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        c, e, k, u = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
        if not kernel32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u)):
            return None
        return (c.dwHighDateTime << 32) | c.dwLowDateTime
    finally:
        kernel32.CloseHandle(h)


def _proc_alive(pid, created=None):
    """Is this process (the same one, if its creation time is known) still running?"""
    if not pid:
        return False
    h = kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return ctypes.get_last_error() == 5                    # access denied: it exists
    try:
        code = wt.DWORD()
        if kernel32.GetExitCodeProcess(h, ctypes.byref(code)) and code.value != 259:     # STILL_ACTIVE
            return False
    finally:
        kernel32.CloseHandle(h)
    return created is None or _proc_created(pid) == created


def client_rect_screen(hwnd):
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    p = wt.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(p))
    return [p.x, p.y, r.right - r.left, r.bottom - r.top]


def window_info(hwnd):
    pid = wt.DWORD()
    tid = user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    title = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(hwnd, title, 256)
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    wr = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wr))
    style = user32.GetWindowLongW(hwnd, -16) & 0xFFFFFFFF
    mi = MONITORINFOEXW()
    mi.cbSize = ctypes.sizeof(mi)
    user32.GetMonitorInfoW(user32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi))
    image = proc_image(pid.value) or ""
    caption = bool(style & 0x00C00000) and (style & 0x00C00000) == 0x00C00000
    covers = _rect(wr) == _rect(mi.rcMonitor)
    if caption:
        mode = "windowed"
    elif covers:
        mode = "borderless-or-fullscreen"
    else:
        mode = "popup"
    return {
        "hwnd": int(hwnd), "pid": pid.value, "tid": tid, "exe": os.path.basename(image),
        "title": title.value, "class": cls.value, "window_rect": _rect(wr),
        "client": client_rect_screen(hwnd), "style": hex(style), "mode_guess": mode,
        "monitor": {"rect": _rect(mi.rcMonitor), "device": mi.szDevice, "primary": bool(mi.dwFlags & 1)},
        "foreground": int(user32.GetForegroundWindow() or 0) == int(hwnd),
        "minimized": bool(user32.IsIconic(hwnd)),
        "elevated": proc_elevated(pid.value),
    }


def top_windows():
    out = []

    @WNDENUMPROC
    def cb(hwnd, _lp):
        if hwnd and user32.IsWindowVisible(hwnd):
            out.append(int(hwnd))
        return True
    user32.EnumWindows(cb, 0)
    return out


def find_target(exes=GRB_EXES, hwnd=None, want_pid=None):
    """The target window: --hwnd as given; else the biggest visible window of --pid (only that
    process, whatever its name); else of a GRB process found by name."""
    if hwnd:
        return window_info(hwnd) if user32.IsWindow(hwnd) else None
    exes = tuple(e.lower() for e in exes)
    best, area = None, -1
    for h in top_windows():
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if want_pid is not None:
            if pid.value != want_pid:
                continue
        else:
            img = proc_image(pid.value)
            if not img or os.path.basename(img).lower() not in exes:
                continue
        c = client_rect_screen(h)
        if c[2] * c[3] > area:
            best, area = h, c[2] * c[3]
    return window_info(best) if best else None


def grb_running():
    """PIDs of running GRB processes (any window or none): the selftest stays out of their way."""
    pids = []
    k = kernel32
    _sig(k, "CreateToolhelp32Snapshot", wt.HANDLE, wt.DWORD, wt.DWORD)

    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                    ("th32DefaultHeapID", ULONG_PTR), ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                    ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", wt.LONG), ("dwFlags", wt.DWORD),
                    ("szExeFile", wt.WCHAR * 260)]
    _sig(k, "Process32FirstW", wt.BOOL, wt.HANDLE, ctypes.POINTER(PE))
    _sig(k, "Process32NextW", wt.BOOL, wt.HANDLE, ctypes.POINTER(PE))
    snap = k.CreateToolhelp32Snapshot(2, 0)                   # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        return pids
    try:
        pe = PE()
        pe.dwSize = ctypes.sizeof(PE)
        more = k.Process32FirstW(snap, ctypes.byref(pe))
        while more:
            if pe.szExeFile.lower() in GRB_EXES:
                pids.append(pe.th32ProcessID)
            more = k.Process32NextW(snap, ctypes.byref(pe))
    finally:
        k.CloseHandle(snap)
    return pids


def foreground():
    return int(user32.GetForegroundWindow() or 0)


def idle_s():
    """Seconds since the last keyboard or mouse input on this desktop (GetLastInputInfo)."""
    li = LASTINPUTINFO(ctypes.sizeof(LASTINPUTINFO), 0)
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return 0.0
    return ((kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0


def _brief(hwnd):
    """Which window this is, in a few words, for an abort report."""
    if not hwnd:
        return None
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    cls = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, cls, 128)
    return {"hwnd": int(hwnd), "exe": os.path.basename(proc_image(pid.value) or ""), "class": cls.value}


SHELL_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "MultitaskingViewFrame", "XamlExplorerHostIslandWindow",
                 "TaskListThumbnailWnd", "Progman", "WorkerW", "ForegroundStaging", "Windows.UI.Core.CoreWindow",
                 "NotifyIconOverflowWindow", "TopLevelWindowForOverflowXamlIsland"}


# The window pickers among them: how a person chooses a window (a taskbar button, Alt-Tab, task view). The
# desktop and Start/Search are shell but no picker: GRB coming up after them is no choice (the reader).
PICKER_CLASSES = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd", "MultitaskingViewFrame", "XamlExplorerHostIslandWindow",
                  "TaskListThumbnailWnd", "ForegroundStaging"}


def _class_of(hwnd):
    cls = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, cls, 128)
    return cls.value


def _is_shell(hwnd):
    """The taskbar, the Alt-Tab and task views, the desktop, Start: never 'the maintainer's window' to give
    the front back to (the focus keeper)."""
    return _class_of(hwnd) in SHELL_CLASSES


def _is_picker(hwnd):
    """A window picker (a taskbar button, Alt-Tab, task view): GRB coming from one, or a click on one, is the
    maintainer choosing GRB."""
    return _class_of(hwnd) in PICKER_CLASSES


def _iconic(hwnd):
    return bool(user32.IsIconic(hwnd))


def _window_ok(hwnd):
    return bool(user32.IsWindow(hwnd))


def _game_window(hwnd):
    """A window of GRB's or Ubisoft Connect's processes: never 'the maintainer's window' (a new launch window
    can take the front a tick before the keeper is told it's one of the launch's: the blip checks)."""
    exe = ((_brief(hwnd) or {}).get("exe") or "").lower()
    return exe in GRB_EXES or exe in CONNECT_EXES


def _grb_window(hwnd):
    """A window of GRB's own process: the keepers count one they weren't told of yet as GRB (a choice of it
    holds, a click on it is a choice). Connect's are left out: the maintainer may be using one of theirs."""
    exe = ((_brief(hwnd) or {}).get("exe") or "").lower()
    return exe in GRB_EXES


def _app_window(hwnd):
    """A window a person works in, roughly as Alt-Tab lists them: visible, not minimised or cloaked, not a
    tool, no-activate or click-through window, not an owned popup of a shown window (unless it asks for a
    taskbar button), not the shell, with a frame of some size on a screen."""
    if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd) or _is_shell(hwnd):
        return False
    ex = user32.GetWindowLongW(hwnd, -20) & 0xFFFFFFFF                       # GWL_EXSTYLE
    app = bool(ex & 0x40000)                                                 # WS_EX_APPWINDOW
    if ex & (0x08000000 | 0x20) or (ex & 0x80 and not app):                  # NOACTIVATE, TRANSPARENT; TOOLWINDOW
        return False
    owner = user32.GetWindow(hwnd, 4)                                        # GW_OWNER
    if owner and not app and user32.IsWindowVisible(owner):                  # a popup of a shown window
        return False
    cloaked = ctypes.c_int(0)
    _dwmapi().DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), 4)      # DWMWA_CLOAKED
    if cloaked.value:
        return False
    rc = wt.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rc)) or rc.right <= rc.left or rc.bottom <= rc.top:
        return False
    return bool(user32.MonitorFromWindow(hwnd, 0))                           # MONITOR_DEFAULTTONULL: on a screen


def _activate_target(hwnd):
    """The window to give the front to for an app window: itself, or when it's disabled (a modal dialog is
    open) that dialog, its last active popup; None if neither can take the keyboard."""
    if user32.IsWindowEnabled(hwnd):
        return hwnd
    pop = user32.GetLastActivePopup(hwnd)
    if pop and int(pop) != hwnd and user32.IsWindowVisible(pop) and user32.IsWindowEnabled(pop):
        return int(pop)
    return None


def _z_order():
    """The top-level windows, top to bottom."""
    h = user32.GetTopWindow(None)
    while h:
        yield int(h)
        h = user32.GetWindow(h, 2)                                           # GW_HWNDNEXT


def _their_window(skip=()):
    """The maintainer's window when GRB is in front (notes 3.4, the blip checks): the topmost app window that
    isn't in skip and isn't GRB's or Connect's, the one Windows would activate if GRB went away. None if
    there is none."""
    for h in _z_order():
        if h not in skip and _app_window(h) and not _game_window(h):
            t = _activate_target(h)
            if t:
                return t
    return None


def _keeper_mine(hwnd):
    """Where a background run's focus keeper gives the front back to, at the run's start: the front window if
    it's the maintainer's; when GRB (or the shell) is in front, their topmost window under it. GRB in front
    at the start is no choice of theirs the run can see, so it's sent back once; a click on it after that
    is their choice, and kept."""
    fg = foreground()
    if fg and fg != hwnd and not _is_shell(fg) and not _game_window(fg):
        return fg
    return _their_window({hwnd})


def _keeper_arm(keys, hwnd, start=True):
    """A background run's focus keeper (script_path): over GRB's window, giving the front back to the
    maintainer's window (_keeper_mine), on its own thread unless start is False (the selftest)."""
    keys.background, keys.keep_from = True, {hwnd}
    if keys.guard is not None:
        keys.guard.warp_ok = False                # the zero-move exception: inside blips only (Keys.blip)
    keys._fg_mine = _keeper_mine(hwnd)
    keys.note("keeper_start", front=_brief(foreground()), mine=_brief(keys._fg_mine))
    if start:
        keys.keeper_start()


def _buttons_held():
    """A mouse button or a modifier held down right now (GetAsyncKeyState): a held button sends no events,
    so a quiet gap can pass mid-drag; a blip then waits (review fix 3)."""
    return any(user32.GetAsyncKeyState(vk) & 0x8000 for vk in (0x01, 0x02, 0x04, 0x05, 0x06,   # L R M X1 X2
                                                               0x10, 0x11, 0x12, 0x5B, 0x5C))  # Shift Ctrl Alt Win


def _minimize(hwnd):
    """GRB minimised, so the next window becomes active and takes the keyboard (a give-back Windows refused,
    or no window to give the front back to). ShowWindowAsync: it never blocks, even on a hung GRB."""
    user32.ShowWindowAsync(hwnd, 6)                                            # SW_MINIMIZE


_BTN_VK = {"L": 0x01, "R": 0x02, "M": 0x04, "X1": 0x05, "X2": 0x06}


def _sys_down(code):
    """Whether the system has this key or button down right now (GetAsyncKeyState), for Guard._hold: an up
    the system is waiting for is never held back, so nothing can stick (the re-check's C)."""
    vk = code[1] if code[0] == "k" else _BTN_VK.get(code[1])
    if code[0] == "m" and vk in (0x01, 0x02) and user32.GetSystemMetrics(23):   # SM_SWAPBUTTON: the hook's left
        vk = 0x03 - vk                                                          # is the physical right, and back
    return bool(vk) and bool(user32.GetAsyncKeyState(vk) & 0x8000)


def _top_at(pt):
    """The top-level window on top at a screen point, by walking the z-order with window rects only: no
    WM_NCHITTEST is sent, so a hung window can't block it (unlike WindowFromPoint). Hidden, minimised and
    cloaked windows are skipped."""
    x, y = pt
    h = user32.GetTopWindow(None)
    rc, cloaked = wt.RECT(), ctypes.c_int(0)
    while h:
        # the visible frame (DWMWA_EXTENDED_FRAME_BOUNDS), not GetWindowRect's invisible ~7 px resize border
        got = user32.IsWindowVisible(h) and not user32.IsIconic(h) and (
            _dwmapi().DwmGetWindowAttribute(h, 9, ctypes.byref(rc), ctypes.sizeof(rc)) == 0
            or user32.GetWindowRect(h, ctypes.byref(rc)))
        if got and rc.left <= x < rc.right and rc.top <= y < rc.bottom:
            cloaked.value = 0
            _dwmapi().DwmGetWindowAttribute(h, 14, ctypes.byref(cloaked), 4)      # DWMWA_CLOAKED
            if not cloaked.value:
                return int(h)
        h = user32.GetWindow(h, 2)                                              # GW_HWNDNEXT
    return 0


_DWM = []


def _dwmapi():
    if not _DWM:
        d = ctypes.WinDLL("dwmapi")
        d.DwmGetWindowAttribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
        d.DwmGetWindowAttribute.restype = ctypes.c_long
        _DWM.append(d)
    return _DWM[0]


def take_focus(hwnd, timeout=1.5):
    """Bring hwnd to the front without injecting anything (AttachThreadInput route)."""
    if foreground() == hwnd:
        return True
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)                          # SW_RESTORE
    fg = foreground()
    me = kernel32.GetCurrentThreadId()
    fg_tid = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    attached = bool(fg_tid and fg_tid != me and user32.AttachThreadInput(me, fg_tid, True))
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
    finally:
        if attached:
            user32.AttachThreadInput(me, fg_tid, False)
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if foreground() == hwnd:
            return True
        time.sleep(0.02)
    return False


def wait_focus(hwnd, seconds, take=False):
    """Wait for hwnd to be in front. With take (--take-focus), bring it forward as soon as nobody has used
    the keyboard or mouse for IDLE_BEFORE_TAKE_S, at any point of the wait, not only at its start: live on
    2026-12-04 the maintainer was still busy when a run began, and it waited a minute for a click instead."""
    end = time.perf_counter() + seconds
    next_try = 0.0
    while time.perf_counter() < end:
        if foreground() == hwnd:
            return True
        now = time.perf_counter()
        if take and now >= next_try and idle_s() >= IDLE_BEFORE_TAKE_S:
            next_try = now + 1.0
            if take_focus(hwnd):
                return True
        time.sleep(0.05)
    return foreground() == hwnd


# --------------------------------------------------------------------------- input

_SC = {"ESC": 0x01, "1": 0x02, "2": 0x03, "3": 0x04, "4": 0x05, "5": 0x06, "6": 0x07, "7": 0x08,
       "8": 0x09, "9": 0x0A, "0": 0x0B, "MINUS": 0x0C, "EQUALS": 0x0D, "BACKSPACE": 0x0E, "TAB": 0x0F,
       "Q": 0x10, "W": 0x11, "E": 0x12, "R": 0x13, "T": 0x14, "Y": 0x15, "U": 0x16, "I": 0x17,
       "O": 0x18, "P": 0x19, "LBRACKET": 0x1A, "RBRACKET": 0x1B, "ENTER": 0x1C, "LCTRL": 0x1D,
       "A": 0x1E, "S": 0x1F, "D": 0x20, "F": 0x21, "G": 0x22, "H": 0x23, "J": 0x24, "K": 0x25,
       "L": 0x26, "SEMICOLON": 0x27, "APOSTROPHE": 0x28, "GRAVE": 0x29, "LSHIFT": 0x2A,
       "BACKSLASH": 0x2B, "Z": 0x2C, "X": 0x2D, "C": 0x2E, "V": 0x2F, "B": 0x30, "N": 0x31,
       "M": 0x32, "COMMA": 0x33, "PERIOD": 0x34, "SLASH": 0x35, "RSHIFT": 0x36, "LALT": 0x38,
       "SPACE": 0x39, "CAPSLOCK": 0x3A, "F1": 0x3B, "F2": 0x3C, "F3": 0x3D, "F4": 0x3E, "F5": 0x3F,
       "F6": 0x40, "F7": 0x41, "F8": 0x42, "F9": 0x43, "F10": 0x44, "F11": 0x57, "F12": 0x58}
# Left out on purpose: Home (ReShade's overlay toggle on SylDesk; the overlay swallows input),
# PrintScreen and the Windows keys. There is no way to send them from a sequence.
_SC_EXT = {"UP": 0x48, "DOWN": 0x50, "LEFT": 0x4B, "RIGHT": 0x4D, "RCTRL": 0x1D, "RALT": 0x38,
           "END": 0x4F, "PGUP": 0x49, "PGDN": 0x51, "INSERT": 0x52, "DELETE": 0x53, "NUMENTER": 0x1C}
SCANCODES = {k: (v, False) for k, v in _SC.items()}
SCANCODES.update({k: (v, True) for k, v in _SC_EXT.items()})
ALIASES = {"SHIFT": "LSHIFT", "CTRL": "LCTRL", "ALT": "LALT", "RETURN": "ENTER", "ESCAPE": "ESC"}


def vk_of(name):
    """The virtual key the current layout gives a scan code (MAPVK_VSC_TO_VK_EX)."""
    sc, ext = SCANCODES[name]
    return user32.MapVirtualKeyW(sc | (0xE000 if ext else 0), 3)


def dik(name):
    """DirectInput's DIK number for a key: the scan code, | 0x80 for E0 keys (GRB's bindings use these)."""
    sc, ext = SCANCODES[name]
    return sc | (0x80 if ext else 0)


def seq(tokens, input="keys"):
    """parse_seq for the CLI: a bad token is a usage error (exit 2), caught before any key is sent.
    input="keys" refuses pad: tokens; input="pad" (run --input pad) refuses keyboard and mouse ones."""
    try:
        ops = parse_seq(tokens)
    except ValueError as e:
        raise Abort(EXIT_USAGE, str(e), kind="usage")
    wrong = sorted({o[0] for o in ops if o[0] not in ("phase", "wait") and (o[0] == "pad") != (input == "pad")})
    if wrong:
        why = ("with --input pad a sequence takes only pad:, wait: and #phase tokens" if input == "pad"
               else "pad: tokens need `run ... --input pad` (kilt-motion, prepare or a path)")
        raise Abort(EXIT_USAGE, f"{why} (found {', '.join(wrong)})", kind="usage")
    return ops


def parse_seq(tokens):
    """Sequence tokens -> ops. Raises ValueError on anything unknown (before any key is sent)."""
    ops = []
    for tok in " ".join(tokens).split():
        low = tok.lower()
        if tok.startswith("#"):
            ops.append(("phase", tok[1:]))
        elif low.startswith("wait:"):
            ops.append(("wait", int(tok[5:])))
        elif low.startswith("mouse:"):
            dx, dy = (int(v) for v in tok[6:].split(","))
            ops.append(("mouse", dx, dy))
        elif low in ("lclick", "rclick"):
            ops.append(("click", low[0]))
        elif low.startswith("point:"):                  # absolute pointer move to a fraction, no button
            fx, fy = (float(v) for v in tok[6:].split(","))
            if not (0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0):
                raise ValueError(f"{tok!r}: a pointer position is a fraction of the client area (0..1)")
            ops.append(("apoint", fx, fy))
        elif low.startswith("click:"):                  # absolute left click at a fraction of the client area
            fx, fy = (float(v) for v in tok[6:].split(","))
            if not (0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0):
                raise ValueError(f"{tok!r}: a click position is a fraction of the client area (0..1)")
            ops.append(("aclick", fx, fy))
        elif low.startswith("wheel:"):
            ops.append(("wheel", int(tok[6:])))
        elif low.startswith("pad:"):                    # the virtual pad (run --input pad)
            ops.append(_pad_op(tok))
        elif low.startswith("vk:"):                     # virtual-key-only event, for the A/B recon
            name, _, ms = tok[3:].partition(":")
            name = ALIASES.get(name.upper(), name.upper())
            if name not in SCANCODES:
                raise ValueError(f"unknown key {name!r} in {tok!r}")
            ops.append(("vkey", name, _hold_ms(ms, tok)))
        else:
            keys, _, ms = tok.partition(":")
            names = [ALIASES.get(k, k) for k in keys.upper().split("+")]
            for n in names:
                if n not in SCANCODES:
                    raise ValueError(f"unknown key {n!r} in {tok!r}")
            ops.append(("keys", names, _hold_ms(ms, tok)))
    return ops


def _hold_ms(ms, tok):
    """A hold length; a typo like W:300000 would hold W for five minutes with only the guard to stop it."""
    v = int(ms) if ms else TAP_MS
    if not 0 <= v <= MAX_HOLD_MS:
        raise ValueError(f"hold of {v} ms in {tok!r} is outside 0..{MAX_HOLD_MS} ms")
    return v


# GUIDE is left out on purpose: it opens Steam's overlay or the Xbox Game Bar, never anything in GRB
PAD_BUTTONS = ("A", "B", "X", "Y", "LB", "RB", "LS", "RS", "START", "BACK", "UP", "DOWN", "LEFT", "RIGHT")


def _pad_token(tok):
    """pad:PARTS[:MS] -> (report, ms). PARTS joined by +: ls=X,Y and rs=X,Y (sticks, -32768..32767,
    +Y is up/forward), lt=N and rt=N (triggers, 0..255), or a button name. The report is held for MS
    (a tap if none), then the pad goes back to neutral."""
    body = tok[4:]
    parts, sep, ms = body.rpartition(":")
    if not sep:
        parts, ms = body, ""
    rep = {}
    for p in parts.split("+"):
        name, eq, val = p.partition("=")
        name = name.strip().lower()
        if eq and name in ("ls", "rs", "lt", "rt"):
            try:
                vals = [int(v) for v in val.split(",")]
            except ValueError:
                vals = []
            stick = name in ("ls", "rs")
            lo, hi, want = (-32768, 32767, 2) if stick else (0, 255, 1)
            if len(vals) != want or not all(lo <= v <= hi for v in vals):
                raise ValueError(f"{p!r} in {tok!r}: " + ("a stick is ls=X,Y or rs=X,Y, each -32768..32767" if stick
                                                          else "a trigger is lt=N or rt=N, 0..255"))
            keys = (name[0] + "x", name[0] + "y") if stick else (name,)
            if any(k in rep for k in keys):
                raise ValueError(f"{name} given twice in {tok!r}")
            rep.update(zip(keys, vals))
        elif not eq and name.upper() in PAD_BUTTONS and name.upper() not in rep.get("buttons", ()):
            rep.setdefault("buttons", []).append(name.upper())
        else:
            raise ValueError(f"unknown pad part {p!r} in {tok!r} (sticks ls=X,Y rs=X,Y, triggers lt=N rt=N, "
                             f"buttons {' '.join(PAD_BUTTONS)}; GUIDE is not sent)")
    return rep, _hold_ms(ms, tok)


def _pad_op(tok):
    """pad:SEG[/SEG...] -> ("pad", report, ms) for one segment, or ("pad", [(report, ms), ...], total ms)
    for a chain. A chain's segments follow each other with no neutral report between them, so a stick
    held through all of them never lets go; only the chain's end goes back to neutral. That is how a
    button is clicked while already moving (GRB didn't sprint on LS pressed from a standstill)."""
    segs = tok[4:].split("/")
    if len(segs) == 1:
        return ("pad",) + _pad_token(tok)
    if not all(segs):
        raise ValueError(f"an empty segment in {tok!r}: a chain's segments are joined by single slashes")
    try:
        chain = [_pad_token("pad:" + s) for s in segs]
    except ValueError as e:
        raise ValueError(f"{e} (in the chain {tok!r})") from None
    total = sum(ms for _, ms in chain)
    if total > MAX_HOLD_MS:
        raise ValueError(f"the chain {tok!r} holds {total} ms in all, more than {MAX_HOLD_MS} ms")
    return ("pad", chain, total)


def _xinput():
    """XInputGetState, or None when no XInput DLL loads."""
    for name in ("xinput1_4", "xinput9_1_0"):
        try:
            f = ctypes.WinDLL(name).XInputGetState
        except (OSError, AttributeError):
            continue
        f.restype, f.argtypes = wt.DWORD, [wt.DWORD, ctypes.POINTER(XINPUT_STATE)]
        return f
    return None


_GUARDS = []                                  # every Guard of this process: emit() reports their ignored warps


class Guard:
    """Low-level keyboard + mouse hooks that notice input that isn't ours while we drive.

    Trips on: a real key-down; a real key-up of a key pressed since arming (the up of a key held
    from before is not a takeover); a real mouse button or wheel; MOVE_TRIP real mouse moves within
    MOVE_WINDOW_S (a hand on the mouse, not one sensor jitter: counted, not measured, because a game
    that clips or recentres the cursor makes positions meaningless); keyboard events and mouse
    buttons injected by anyone else (Steam Input, a KVM tool, another agent's typing all land in the
    foreground window, which is GRB); and, through pad_moved(), a gamepad, which never passes
    through these hooks.

    Windows calls a low-level hook by sending its thread a message and waits LowLevelHooksTimeout
    (300 ms when unset, 1000 ms at most); a callback that misses it is skipped for that event, and
    after repeated misses the hook is removed without notice. Our callbacks are Python: they need
    the GIL. So the hooks are re-installed every second (new before old, no gap), and Keys counts
    its own events back through them (ours_kb / ours_ms) to notice a hook that has gone deaf.
    """
    MOVE_TRIP, MOVE_WINDOW_S = 3, 0.25
    MAX_KEEP = 50
    SWALLOW_MAX_S = 3.0                      # swallow mode never lasts longer than this (notes §3.4, D1)
    # The zero-move exception (notes §3.4, probe B; built on the maintainer's word, via the hub). An unmarked,
    # not-injected mouse move that moves nothing (its point is the last point this hook saw), exactly where our
    # own last marked mouse event put the cursor, within WARP_WINDOW_S of that event, is something putting the
    # cursor where it already is (GRB, inferred), not a hand: probe B's run stopped on three of those at the
    # card, ~3.5 s after our last move (the last gate frame 942.76, the trip 945.439, our next move due
    # ~945.8), with nobody at the mouse. Such a move is kept as ignored_warp and never counted as a move.
    # Buttons, the wheel, keys, injected events, any move that moves the cursor, a zero-move anywhere else or
    # later: all exactly as before. Past WARP_CAP in a guard's life (one run), each one trips.
    WARP_WINDOW_S, WARP_CAP = 5.0, 20

    def __init__(self, mouse=True, foreign=True, observer=None):
        self.mouse, self.foreign = mouse, foreign
        self.observer = observer              # record --log-input: InputLog.observe gets each event, and
                                              # the guard then only observes (no trips, nothing kept)
        self.real, self.ours, self.other = [], 0, 0
        self.ours_kb = self.ours_ms = 0
        self.seen_real = self.jitter = self.stale_ups = self.rehooks = 0
        self.last_real = 0.0
        self.last_ours_pt = None              # where our own last marked mouse event was (a trip says how far off)
        self.last_ours_t = 0.0                # and when (perf_counter)
        self._last_pt = None                  # the last point the mouse hook saw, any event it let through
        self.warps, self.warps_ignored = [], 0   # the zero-move exception: what it let pass, and how many
        self.warp_ok = True                   # off between blips in background mode (_keeper_arm, Keys.blip)
        self._move_recs = []                  # the recent real moves (pt, how far each moved): a MOVE_TRIP's record
        _GUARDS.append(self)
        self.swallow_until = 0.0              # perf_counter: until then real input is held back (a blip, D1)
        self.swallowed = 0
        self.last_click = None                # (t, x, y) of the last real button down: did it land on GRB?
        self.last_alttab = 0.0                # the last real Tab down with Alt held: a window switch
        self.stall_s = 0.0                    # the never-stick selftest only: the keyboard hook stalls this long
        self._held_back = set()               # keys and buttons whose down swallow mode held back (their up too)
        self.ok = False
        self._tid = None
        self._ready = threading.Event()
        self._t = None
        self._downs = set()
        self._moves = []
        self._xi = None
        self._pad_next = 0.0
        self._pad_skip, self._pad_base = {}, {}
        self.own_pads = set()                 # XInput slots of our own virtual pad (--input pad): not a takeover

    def start(self):
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        self._ready.wait(2.0)
        return self.ok

    def _hook(self):
        hmod = kernel32.GetModuleHandleW(None)
        hk = user32.SetWindowsHookExW(13, self._kp, hmod, 0)          # WH_KEYBOARD_LL
        hm = user32.SetWindowsHookExW(14, self._mp, hmod, 0) if self.mouse else None
        return hk, hm

    def _run(self):
        self._tid = kernel32.GetCurrentThreadId()
        self._kp, self._mp = HOOKPROC(self._kb), HOOKPROC(self._ms)
        hk, hm = self._hook()
        self.ok = bool(hk) and (bool(hm) or not self.mouse)
        timer = user32.SetTimer(None, 0, 1000, None) if self.ok else 0
        self._ready.set()
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0113 and not msg.hWnd and self.ok:   # WM_TIMER: re-arm (MSG's field is hWnd)
                nk, nm = self._hook()
                if nk:
                    user32.UnhookWindowsHookEx(hk)
                    hk = nk
                if nm:
                    user32.UnhookWindowsHookEx(hm)
                    hm = nm
                self.rehooks += 1
        if timer:
            user32.KillTimer(None, timer)
        if hk:
            user32.UnhookWindowsHookEx(hk)
        if hm:
            user32.UnhookWindowsHookEx(hm)

    def _trip(self, ev):
        self.seen_real += 1
        if len(self.real) < self.MAX_KEEP:                            # a long run of mouse moves stays small
            self.real.append(dict(ev, epoch=round(time.time(), 3)))    # when: the harness lines up by epoch

    def _kb(self, n, wp, lp):
        if n >= 0:
            if self.stall_s:                                          # never-stick selftest: a hung hook
                time.sleep(self.stall_s)
            k = ctypes.cast(lp, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            up = wp in (0x0101, 0x0105)                               # WM_KEYUP, WM_SYSKEYUP
            if self.observer is not None:
                try:
                    self.observer("key", vk=k.vkCode, up=up, injected=bool(k.flags & 0x10),
                                  ours=k.dwExtraInfo == MARK)
                except Exception:  # noqa: BLE001 - an observer never breaks the hook
                    pass
                return user32.CallNextHookEx(None, n, wp, lp)         # observing only: no trips, no key kept
            sw = time.perf_counter() < self.swallow_until           # swallow mode: a blip (deadline read here)
            if k.flags & 0x10:                                        # LLKHF_INJECTED
                if k.dwExtraInfo == MARK:
                    self.ours += 1
                    self.ours_kb += 1
                else:
                    self.other += 1
                    if self.foreign or sw:
                        self._trip(_key_trip("key-injected", wp, k))
                    if self._hold(sw, ("k", int(k.vkCode)), not up):
                        self.swallowed += 1
                        return 1                                      # held back: it reaches no window
            else:
                self.last_real = time.perf_counter()
                if not up and k.vkCode == 0x09 and user32.GetAsyncKeyState(0x12) & 0x8000:   # Alt+Tab
                    self.last_alttab = self.last_real
                if up and k.vkCode not in self._downs:
                    self.stale_ups += 1
                else:
                    if not up:
                        self._downs.add(k.vkCode)
                    self._trip(_key_trip("key", wp, k))
                if self._hold(sw, ("k", int(k.vkCode)), not up):
                    self.swallowed += 1
                    return 1
        return user32.CallNextHookEx(None, n, wp, lp)

    def _ms(self, n, wp, lp):
        if n >= 0:
            m = ctypes.cast(lp, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            move = wp == 0x0200                                       # WM_MOUSEMOVE
            if self.observer is not None and not move:                # moves are never observed
                try:
                    self.observer("mouse", msg=int(wp), pt=(m.pt.x, m.pt.y), data=m.mouseData,
                                  injected=bool(m.flags & 0x01), ours=m.dwExtraInfo == MARK)
                except Exception:  # noqa: BLE001
                    pass
            if self.observer is not None:
                return user32.CallNextHookEx(None, n, wp, lp)
            sw = time.perf_counter() < self.swallow_until           # swallow mode: a blip (deadline read here)
            btn = self._BTN.get(int(wp))
            if btn and btn[0] == "X":                                 # XBUTTON1 or 2: the high word of mouseData
                btn = ("X" + str((int(m.mouseData) >> 16) & 0xFFFF), btn[1])
            ours = bool(m.flags & 0x01) and m.dwExtraInfo == MARK
            if ours:
                hold = False
            elif btn:
                hold = self._hold(sw, ("m", btn[0]), btn[1])          # a held-back down's up is held back too
            else:
                hold = sw                                             # a move or the wheel, in a blip
            if m.flags & 0x01:                                        # LLMHF_INJECTED
                if m.dwExtraInfo == MARK:
                    self.ours += 1
                    self.ours_ms += 1
                    self.last_ours_pt = (m.pt.x, m.pt.y)
                    self.last_ours_t = time.perf_counter()
                else:
                    self.other += 1
                    if (self.foreign and not move) or sw:
                        self._trip(_mouse_trip("mouse-injected", wp, m, self.last_ours_pt, self._last_pt))
            elif move and self._warp(m):
                pass                                                  # moved nothing, at our point: not a hand
            elif move:
                now = self.last_real = time.perf_counter()
                self._moves = [t for t in self._moves[-16:] if now - t < self.MOVE_WINDOW_S] + [now]
                ev = _mouse_trip("mouse", wp, m, self.last_ours_pt, self._last_pt)
                self._move_recs = [r for r in self._move_recs[-16:] if now - r[0] < self.MOVE_WINDOW_S] + \
                    [(now, ev["pt"], ev["from_last_px"])]
                if sw or len(self._moves) >= self.MOVE_TRIP:          # in a blip, a single move is a hand
                    ev["moves"] = [{"pt": r[1], "from_last_px": r[2], "ms_before": round((now - r[0]) * 1000)}
                                   for r in self._move_recs[-self.MOVE_TRIP:]]   # all of them, not just the last
                    self._trip(ev)
                else:
                    self.jitter += 1
            else:
                self.last_real = time.perf_counter()
                if int(wp) in (0x0201, 0x0204, 0x0207, 0x020B):     # a button down: maybe a window brought forward
                    self.last_click = (self.last_real, int(m.pt.x), int(m.pt.y))
                self._trip(_mouse_trip("mouse", wp, m, self.last_ours_pt, self._last_pt))
            if hold:
                self.swallowed += 1
                return 1                                              # held back: it reaches no window
            self._last_pt = (int(m.pt.x), int(m.pt.y))                # where the cursor is now
        return user32.CallNextHookEx(None, n, wp, lp)

    def _warp(self, m):
        """The zero-move exception (WARP_WINDOW_S, WARP_CAP): True when this unmarked, not-injected move is
        let pass as ignored_warp, or, past the cap, tripped here (kind mouse-warp-cap); False when it is
        counted as a move as before. Only for a move whose point is the last point the hook saw AND our own
        last marked mouse point, within WARP_WINDOW_S of our last marked mouse event, with the cursor really
        there (GetCursorPos: the hook's last point can be stale after events it missed, or a pinned cursor),
        and only while warp_ok (off between blips in background mode)."""
        pt = (int(m.pt.x), int(m.pt.y))
        if not self.warp_ok or self._last_pt != pt or self.last_ours_pt is None or tuple(self.last_ours_pt) != pt:
            return False
        since = time.perf_counter() - self.last_ours_t
        if since > self.WARP_WINDOW_S or _cursor_pos() != pt:
            return False
        self.warps_ignored += 1
        if self.warps_ignored > self.WARP_CAP:
            self._trip(_mouse_trip("mouse-warp-cap", 0x0200, m, self.last_ours_pt, self._last_pt))
            return True
        if len(self.warps) < self.MAX_KEEP:
            self.warps.append({"what": "ignored_warp", "pt": list(pt), "since_ours_ms": round(since * 1000),
                               "n": self.warps_ignored, "epoch": round(time.time(), 3)})
        return True

    def pad_moved(self):
        """A connected XInput pad changed from how it was at arming (a button, a trigger, a stick
        beyond its dead zone). Polled at most every 0.1 s; an empty slot is skipped for 3 s, and so
        is our own virtual pad's slot (own_pads), always."""
        now = time.perf_counter()
        if now < self._pad_next:
            return False
        self._pad_next = now + 0.1
        if self._xi is None:
            self._xi = _xinput() or False
        if not self._xi:
            return False
        for i in range(4):
            if i in self.own_pads or self._pad_skip.get(i, 0.0) > now:
                continue
            st = XINPUT_STATE()
            if self._xi(i, ctypes.byref(st)):                         # ERROR_DEVICE_NOT_CONNECTED
                self._pad_skip[i] = now + 3.0
                self._pad_base.pop(i, None)
                continue
            g = st.Gamepad
            cur = (g.wButtons, g.bLeftTrigger, g.bRightTrigger, g.sThumbLX, g.sThumbLY, g.sThumbRX, g.sThumbRY)
            base = self._pad_base.setdefault(i, cur)
            if cur[0] != base[0] or max(abs(a - b) for a, b in zip(cur[1:3], base[1:3])) > 30 \
                    or max(abs(a - b) for a, b in zip(cur[3:], base[3:])) > 8000:
                self._trip({"kind": "gamepad", "pad": i, "buttons": g.wButtons})
                return True
        return False

    def settle(self, quiet_s, timeout_s, since=0.0):
        """Wait until there has been no real input for quiet_s (and quiet_s since `since`), then
        forgive what came before: the click that gave GRB focus, a key let go. False if the
        keyboard and mouse never went quiet within timeout_s."""
        end = time.perf_counter() + timeout_s
        while True:
            now = time.perf_counter()
            if now - max(self.last_real, since) >= quiet_s:
                self.forgive()
                return True
            if now >= end:
                return False
            time.sleep(0.02)

    def forgive(self):
        self.real, self.seen_real = [], 0
        self._downs.clear()
        self._moves, self._move_recs = [], []
        self._pad_base = {}

    def swallow(self, max_s=None):
        """Swallow mode, for a blip (notes §3.4, the maintainer's D1): until max_s from now (never more than
        SWALLOW_MAX_S) the hooks hold back every real key-down, mouse button-down, wheel and mouse move, and
        everything injected by anyone else, so it reaches no window, and each one trips the guard (a single
        move too), which aborts the blip. The up of a down it held back is held back too (_hold); every other
        up passes, so nothing elsewhere is left stuck down.
        The deadline is read inside the hook on every event: nothing outside the hook can stretch it. If
        this process dies, Windows removes its hooks with the thread; if the hook thread stalls, Windows
        skips the hook after LowLevelHooksTimeout. Either way input flows (selftest's window round)."""
        s = self.SWALLOW_MAX_S if max_s is None else min(float(max_s), self.SWALLOW_MAX_S)
        self.swallow_until = time.perf_counter() + max(0.0, s)

    def unswallow(self):
        self.swallow_until = 0.0

    def swallowing(self):
        return time.perf_counter() < self.swallow_until

    _BTN = {0x0201: ("L", True), 0x0202: ("L", False), 0x0204: ("R", True), 0x0205: ("R", False),
            0x0207: ("M", True), 0x0208: ("M", False), 0x020B: ("X", True), 0x020C: ("X", False)}

    def _hold(self, sw, code, down):
        """Whether to hold back one key or button event that isn't ours. In swallow mode a down is held back
        and marked; the up of a marked down is held back too, even after the swallow window, since no window
        ever saw that down (a lone up of Del or a click would otherwise reach GRB). A later down of the same key
        or button that passes clears the mark. Ups of anything else always pass: nothing is left stuck."""
        if down:
            if sw:
                self._held_back.add(code)
                return True
            self._held_back.discard(code)
            return False
        if code in self._held_back:
            self._held_back.discard(code)
            return not _sys_down(code)               # the system has it down (it saw a down we missed): let it up
        return False

    @property
    def tripped(self):
        return self.seen_real > 0

    @property
    def alive(self):
        return self.ok and self._t is not None and self._t.is_alive()

    def stop(self):
        if self._tid:
            user32.PostThreadMessageW(self._tid, 0x0012, 0, 0)       # WM_QUIT
        if self._t:
            self._t.join(2.0)
            if not self._t.is_alive():
                self._tid = None              # Windows may reuse the id: a second stop posts nothing


_ACTIVE_KEYS = []
_PERSIST_LOCK = threading.Lock()
_SELF_CREATED = []


def _held_path(pid=None):
    return os.path.join(HELD_DIR, f"grb_drive_held_{pid or os.getpid()}.json")


def _persist_held():
    """Keep grb_drive_held_<pid>.json in step with every key and button this process holds (or
    failed to let go of). TerminateProcess runs no Python at all, atexit included: this file is
    how the next run, or `grb_drive.py release`, finds what a killed run left held down."""
    with _PERSIST_LOCK:
        items = [list(h) for k in list(_ACTIVE_KEYS) if not k.dry for h in k.held + k.unreleased]
        p = _held_path()
        try:
            if items:
                if not _SELF_CREATED:
                    _SELF_CREATED.append(_proc_created(os.getpid()))
                tmp = p + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump({"pid": os.getpid(), "created": _SELF_CREATED[0], "held": items}, fh)
                os.replace(tmp, p)
            elif os.path.exists(p):
                os.remove(p)
        except OSError:
            pass                                                      # best effort: never stop a release


def release_stale(dry=False):
    """Let go of what killed runs left held: every held file whose process is gone. A file whose
    process still runs belongs to a live run and is never touched."""
    out = []
    try:
        names = sorted(n for n in os.listdir(HELD_DIR) if n.startswith("grb_drive_held_") and n.endswith(".json"))
    except OSError:
        return out
    for n in names:
        p = os.path.join(HELD_DIR, n)
        try:
            with open(p, encoding="utf-8") as fh:
                st = json.load(fh)
        except (OSError, ValueError):
            continue
        pid = st.get("pid")
        if pid == os.getpid() or _proc_alive(pid, st.get("created")):
            continue
        k = Keys(None, None, dry=dry)
        k.held = [(kind, name, bool(vk) if kind == "key" else None) for kind, name, vk in st.get("held", [])
                  if (kind == "key" and name in SCANCODES) or (kind == "button" and name in Keys.BUTTONS)]
        left = k.release_all(final=True)
        if not dry:
            try:
                os.remove(p)                                          # what's left is now in our own file
            except OSError:
                pass
        out.append({"pid": pid, "file": p, "held": st.get("held", []), "unreleased": [list(x) for x in left],
                    "dry_run": dry})
    return out


def _release_everything():
    """Halt every sequence and let go of everything held; returns what could not be let go of."""
    left = []
    for k in list(_ACTIVE_KEYS):
        k.halt(EXIT_NEG, "input stopped: the process is exiting", "halted")
        left += k.release_all(final=True)
    return left


atexit.register(_release_everything)


def _on_console_event(kind):
    """Ctrl+C, Ctrl+Break, the console closed, logoff, shutdown. Python's atexit doesn't run for
    Ctrl+Break or a closed console (the default handler ends the process), so let go here first,
    then hand on to the default handling (KeyboardInterrupt for Ctrl+C)."""
    try:
        _release_everything()
    except Exception:  # noqa: BLE001 - never raise into the console's handler thread
        pass
    return False


_CTRL_HANDLER = PHANDLER_ROUTINE(_on_console_event) if IS_WIN else None


class Keys:
    """SendInput scan codes into one window, refusing to send when it isn't in front.

    Invariants: a key or mouse button is in `held` (and in the held file) BEFORE its down event
    goes out, so no exit path can forget it; no down event is ever sent without check(); `lock`
    serialises check + send + bookkeeping against release_all() from another thread (burst's
    capture loop, atexit, the console handler); halt() stops a sequence from any thread at its
    next check, and once halted no new down goes out.
    """
    BUTTONS = {"l": (0x0002, 0x0004), "r": (0x0008, 0x0010), "m": (0x0020, 0x0040)}

    def __init__(self, hwnd=None, guard=None, dry=False, deadline_s=None):
        self.hwnd, self.guard, self.dry = hwnd, guard, dry
        self.held, self.unreleased = [], []
        self.sent = 0
        self.pad, self.pad_out, self.pad_reports = None, False, 0   # run --input pad: a grb_drive_pad.Pad
        self.pad_repeat_ms = PAD_REPEAT_MS
        self.gate = None                  # gate(report): raises Abort unless the screen is right for a button
        self._kb_times, self._ms_times = [], []                       # send times, for the guard heartbeat
        self.log = []
        self.t0 = time.perf_counter()
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self._halt = None
        self.deadline = time.perf_counter() + deadline_s if deadline_s else None
        # Background mode (run --background, notes §3.4): GRB stays behind the maintainer's windows; nothing goes
        # out except inside a blip, and between blips their input is expected, so the guard forgives it.
        self.background, self.in_blip = False, False
        self.keep_from = set()             # the focus keeper gives the front back when one of these takes it
        self._fg_mine, self._keep_last, self._keep_seen = None, 0.0, 0.0
        self._keep_lock = threading.Lock()   # the keeper and a blip's start never interleave
        self._chosen = False                 # the maintainer brought GRB forward: until the front leaves it
        self._blip_prev = None               # during a blip: the window to give the front back to
        self._prev_fg = None                 # the front at the keeper's last look, when it wasn't GRB
        self._click_seen, self._click_choice, self._watch_last = 0.0, (0.0, False), 0.0
        self._keep_fights, self._gw = 0, (None, False)   # give-backs GRB undid in a row; "is the front GRB's"
        if not dry:
            sys.setswitchinterval(min(sys.getswitchinterval(), 0.001))   # shorter GIL waits: check -> send gap
        _ACTIVE_KEYS.append(self)

    def halt(self, code, reason, kind="halted"):
        if self._halt is None:
            self._halt = (code, reason, kind)
        self.stop.set()

    def check_guard(self):
        """A halt, and the real-input guard (a takeover, a pad, the hooks' health): what a long wait
        must watch too. check() adds the deadline and the window's state, which matter only when an
        event is about to go out (a loading screen may stop answering for a while, harmlessly)."""
        if self._halt:
            raise Abort(*self._halt)
        g = self.guard
        if g is not None:
            if self.background and not self.in_blip:
                g.forgive()                    # between blips the maintainer's input is expected: it stops nothing
                self._keep_focus()
            elif g.tripped or g.pad_moved():
                raise Abort(EXIT_NEG, "input that isn't ours seen (keyboard, mouse, pad): control handed back",
                            kind="real_input", real=g.real[:5])
            if not g.alive:
                raise Abort(EXIT_NEG, "the real-input guard's thread or hooks are gone", kind="guard_lost")
            now = time.perf_counter()
            # A deaf hook (Windows removed it) misses everything sent after it went deaf, so its deficit grows
            # with every event; a lone event lost in a long burst (169 sent, 168 seen, live 2026-12-04, maybe at
            # a re-install) is not that. So: lost when more than HEARTBEAT_SLACK of ours (1 in 100, at least
            # one) has gone unseen for HEARTBEAT_S.
            lost = []
            for dev, times, seen, on in (("keyboard", self._kb_times, g.ours_kb, True),
                                         ("mouse", self._ms_times, g.ours_ms, g.mouse)):
                k = seen + min(HEARTBEAT_SLACK_MAX, max(1, len(times) // HEARTBEAT_SLACK))
                if on and k < len(times) and now - times[k] > HEARTBEAT_S:
                    lost.append(dev)
            if lost:
                raise Abort(EXIT_NEG, f"the guard's {'/'.join(lost)} hook stopped seeing our own events "
                            "(Windows drops a hook that misses LowLevelHooksTimeout): real input would go unseen",
                            kind="guard_lost", sent=[len(self._kb_times), len(self._ms_times)], seen=[g.ours_kb, g.ours_ms])

    def check(self, sending=True):
        """Right before an event goes out (sending), or during a wait between events: a halt, the guard,
        the deadline, then GRB answering and in front. In background mode between blips nothing may go out
        at all (an event there would land in the maintainer's window): a send is refused outright."""
        self.check_guard()
        if self.deadline and time.perf_counter() > self.deadline:
            raise Abort(EXIT_NEG, "input deadline reached (--deadline-s): stopped before an outside timeout "
                        "could kill the process with keys held", kind="deadline")
        if self.background and not self.in_blip:
            if sending:
                raise Abort(EXIT_INTERNAL, "an input event outside a blip in background mode: refused, nothing "
                            "sent (it would land in the maintainer's window)", kind="internal")
            return
        if self.in_blip and sending and self.guard is not None and not self.guard.swallowing():
            raise Abort(EXIT_NEG, "the blip outlasted its swallow window: nothing more is pressed",
                        kind="deadline_blip")
        if self.hwnd and not self.dry:
            if user32.IsHungAppWindow(self.hwnd):
                raise Abort(EXIT_NEG, "target window is not responding: events would queue and land late",
                            kind="window_hung")
            fg = foreground()                                         # last, right before the send
            if fg != self.hwnd:
                raise Abort(EXIT_NEG, "target window is no longer in front", kind="focus_lost",
                            foreground=_brief(fg))

    def _raw(self, inp, dev, post_check=True):
        if self.dry:
            return
        n = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if n != 1:
            raise Abort(EXIT_INTERNAL, f"SendInput refused the event (error {ctypes.get_last_error()})",
                        kind="sendinput_failed")
        self.sent += 1
        (self._kb_times if dev == "kb" else self._ms_times).append(time.perf_counter())
        if post_check and self.hwnd:
            fg = foreground()
            if fg != self.hwnd:                    # the check -> SendInput gap can't be closed; say what happened
                raise Abort(EXIT_NEG, "focus moved while this event went out: it may have reached another window",
                            kind="focus_lost", leaked_to=_brief(fg))

    def _event(self, item, down):
        kind, name, vk = item
        if kind == "button":
            d, u = self.BUTTONS[name]
            inp = INPUT(type=0)
            inp.u.mi = MOUSEINPUT(0, 0, 0, d if down else u, 0, MARK)
            return inp, "ms"
        sc, ext = SCANCODES[name]
        flags = (0x0001 if ext else 0) | (0 if down else 0x0002)
        inp = INPUT(type=1)
        if vk:
            inp.u.ki = KEYBDINPUT(vk_of(name), 0, flags, 0, MARK)
        else:
            inp.u.ki = KEYBDINPUT(0, sc, 0x0008 | flags, 0, MARK)
        return inp, "kb"

    def _press(self, item, down, check=True, spot=None):
        if down and self.gate is not None:
            self.gate({"buttons": [item[1]]})                         # a look at the screen before a press
        inp, dev = self._event(item, down)                            # built first: less time after the check
        with self.lock:
            if down:
                self.held.append(item)                                # recorded (and on disk) before it goes
                _persist_held()                                       # out, and before the check, not between
            try:
                if down and spot is not None:
                    self._spot_ok(spot)                               # a click: after the gate's slow look
                if down or check:
                    self.check()                                      # a down is never sent unchecked
            except BaseException:
                if down:
                    self.held.remove(item)
                    _persist_held()
                raise
            self._raw(inp, dev, post_check=down or check)
            if not down and item in self.held:
                self.held.remove(item)
                _persist_held()

    def key(self, name, down, check=True, vk=False):
        """One key event: a scan code (KEYEVENTF_SCANCODE), or with vk=True a virtual key only."""
        self._press(("key", name, bool(vk)), down, check)

    def button(self, which, down, check=True, spot=None):
        """A mouse button ('l', 'r', 'm'), tracked like a key: a press is always let go of. With `spot`
        (a click's landed screen point), the down also needs the pointer still there and the target under it."""
        self._press(("button", which, None), down, check, spot)

    def mouse(self, dx=0, dy=0, flags=0x0001, data=0):
        """A relative move or a wheel turn (nothing that stays down: buttons go through button())."""
        inp = INPUT(type=0)
        inp.u.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, MARK)
        with self.lock:
            self.check()
            self._raw(inp, "ms")

    def point_at(self, fx, fy):
        """Put the pointer on a fraction of the target's client area (absolute, virtual desktop), marked
        as ours; no button. Returns the screen point."""
        if self.dry or not self.hwnd:
            self.check()
            return None
        x0, y0, w, h = client_rect_screen(self.hwnd)
        x, y = x0 + min(w - 1, int(fx * w)), y0 + min(h - 1, int(fy * h))
        vx, vy, vw, vh = (user32.GetSystemMetrics(i) for i in (76, 77, 78, 79))     # SM_*VIRTUALSCREEN
        self.mouse(((x - vx) * 65535) // max(1, vw - 1), ((y - vy) * 65535) // max(1, vh - 1),
                   0x0001 | 0x8000 | 0x4000)                                         # MOVE|ABSOLUTE|VIRTUALDESK
        return x, y

    CLICK_HEARD_S = 0.3                                # how long the guard may take to report our pointer move
    SPOT_SLACK_PX = 2       # a click's pointer may drift this far before the down (a game nudging its own cursor);
    #                         more stops it: the guard lets a move of under MOVE_TRIP events pass, the click mustn't

    def _cursor(self):
        p = wt.POINT()
        user32.GetCursorPos(ctypes.byref(p))
        return p.x, p.y

    def _root_at(self, pt):
        under = user32.WindowFromPoint(wt.POINT(*pt))
        return user32.GetAncestor(under, 2) if under else None                      # GA_ROOT

    def _spot_ok(self, spot):
        """Right before a click's button goes down (after the gate's look, which takes a while): the pointer
        is still where its move landed, and the target's window is under it. A toast that appeared during
        the look, or a nudge too small for the guard's move threshold, would otherwise take or move the click:
        the down event carries no position and lands wherever the cursor is."""
        cur = self._cursor()
        if abs(cur[0] - spot[0]) > self.SPOT_SLACK_PX or abs(cur[1] - spot[1]) > self.SPOT_SLACK_PX:
            raise Abort(EXIT_NEG, "the pointer moved off the click point before the button went down: nothing "
                        "clicked", kind="click_blocked", at=list(spot), now=list(cur))
        root = self._root_at(cur)                                    # where the down will land
        if root != self.hwnd:
            raise Abort(EXIT_NEG, "another window is under the click point: nothing clicked", kind="click_blocked",
                        under=_brief(root))

    def _mouse_heard(self, seen_before, wait_s=None):
        """The guard's mouse hook saw the move just sent (its count of ours passed `seen_before`), else no
        button goes down. check_guard's heartbeat lets one unseen event pass (a lone loss in a long burst),
        so with 1 sent and 0 seen it can't yet tell a deaf hook; this can, since the move was just sent.
        An older lone loss elsewhere in the run doesn't trip it."""
        g = self.guard
        if g is None or not g.mouse:
            return
        end = time.perf_counter() + (self.CLICK_HEARD_S if wait_s is None else wait_s)
        while g.ours_ms <= seen_before:
            if time.perf_counter() > end:
                raise Abort(EXIT_NEG, "the guard's mouse hook didn't see our pointer move: a hand on the mouse "
                            "would go unseen, so nothing is clicked", kind="guard_lost",
                            sent=len(self._ms_times), seen=g.ours_ms)
            time.sleep(0.01)

    def click_at(self, fx, fy):
        """point_at, then a left click through button(), so an abort between down and up still lets go of
        the button. Before the click the guard must have seen the move (a deaf mouse hook stops the run).
        The button-down goes past `gate` (the screen) like any press; after that look, right before the
        down, the pointer must still be where it landed and the target's window under it (else
        click_blocked, nothing clicked). The early window check spares the gate's look when it would fail."""
        g = self.guard
        seen0 = g.ours_ms if g is not None else 0
        pt = self.point_at(fx, fy)
        if pt is None:
            return
        self.sleep(50)
        self._mouse_heard(seen0)
        spot = self._cursor()                      # where the move landed (the absolute mapping may round a pixel)
        if abs(spot[0] - pt[0]) > 2 or abs(spot[1] - pt[1]) > 2:
            raise Abort(EXIT_NEG, "the pointer didn't land on the click point: nothing clicked", kind="click_blocked",
                        at=list(pt), now=list(spot))
        root = self._root_at(spot)
        if root != self.hwnd:
            raise Abort(EXIT_NEG, "another window is under the click point: nothing clicked", kind="click_blocked",
                        under=_brief(root))
        self.button("l", True, spot=spot)
        time.sleep(0.06)
        self.button("l", False)

    # ------------------------------------------------------------------ background mode (notes §3.4)

    def _move_unchecked(self, pt):
        """The pointer back to a screen point after a blip: one marked absolute move, no button, no focus
        check (GRB may already be behind the maintainer's window: a bare move into it presses nothing)."""
        vx, vy, vw, vh = (user32.GetSystemMetrics(i) for i in (76, 77, 78, 79))     # SM_*VIRTUALSCREEN
        inp = INPUT(type=0)
        inp.u.mi = MOUSEINPUT(((pt[0] - vx) * 65535) // max(1, vw - 1), ((pt[1] - vy) * 65535) // max(1, vh - 1),
                              0, 0x0001 | 0x8000 | 0x4000, 0, MARK)
        with self.lock:
            self._raw(inp, "ms", post_check=False)

    def _keep_focus(self):
        """The focus keeper, between blips: when a window in keep_from (GRB) takes the front by itself, give
        the front back to the maintainer's last window at once (their typing then goes back where it was
        going): 1 s apart, then 2, 4 and 8 s while GRB keeps taking it back (a refused give-back is tried
        again). With nothing in keep_from yet (await-game before a launch window shows) it only follows
        their window. When they brought GRB forward themselves, it stands back until the
        front leaves GRB; that's a click that landed on GRB (or on the taskbar), an Alt+Tab, or the front coming
        from the taskbar, the Alt-Tab switcher or task view (typing, AltGr included, brings no window forward).
        Runs on its own thread every 50 ms in background mode (keeper_start) and from check_guard. Decisions
        are made under the keeper's lock; calls into other threads' windows happen outside it."""
        if self.dry or self.guard is None:
            return
        with self._keep_lock:
            act = self._blip_watch() if self.in_blip else self._keep_decide()
        if act:
            act()

    def _keep_decide(self):
        """The keeper's decision (under the lock): None, or what to do outside it."""
        now = time.perf_counter()
        if now - self._keep_seen < 0.04:
            return None
        self._keep_seen = now
        g = self.guard
        lc = g.last_click                              # (t, x, y) of the last real button down, from the hook
        if lc and lc[0] > self._click_seen:            # a new click: what was on top where it landed (<= 50 ms on)
            self._click_seen = lc[0]
            top = _top_at((lc[1], lc[2]))
            self._click_choice = (lc[0], top in self.keep_from
                                  or (bool(top) and (_grb_window(top) or _is_picker(top))))
        fg = foreground()
        if fg != self._gw[0]:                          # is the front a GRB window? (looked up once per window)
            self._gw = (fg, bool(fg) and _grb_window(fg))
        if fg not in self.keep_from and not self._gw[1]:   # a GRB window not listed yet is still GRB
            self._chosen = False                       # the front left GRB: forget that they chose it
            self._prev_fg = fg
            if fg and fg != self._fg_mine and not _is_shell(fg) and not _game_window(fg):
                self._fg_mine = fg                     # never the taskbar, the Alt-Tab switcher, the desktop, nor
                #                                        a GRB or Connect window
            return None
        if self._chosen:
            return None                                # they brought GRB forward: leave it until they leave it
        t_click, on_choice = self._click_choice
        if (on_choice and now - t_click < 1.0) or now - g.last_alttab < 1.0 \
                or (self._prev_fg and _is_picker(self._prev_fg)):
            self._chosen = True
            self.note("grb_chosen")
            return None
        mine = self._fg_mine
        if mine and _window_ok(mine) and _iconic(mine):
            self._chosen = True                        # minimised: GRB came up because of that; leave it
            self.note("grb_left_in_front", why="their last window is minimised")
            return None
        if not mine or not _window_ok(mine):           # gone (a dialog that closed): their topmost window instead
            mine = self._fg_mine = _their_window(self.keep_from)
            if not mine:
                self._chosen = True
                self.note("grb_left_in_front", why="no window of theirs is left")
                return None
        gap = min(KEEP_BACKOFF_MAX_S, 2.0 ** self._keep_fights)   # 1, 2, 4, 8 s while GRB keeps taking it back
        if now - self._keep_last < gap:
            return None
        self._keep_fights = min(self._keep_fights + 1, 8) if now - self._keep_last < gap + 3.0 else 0
        self._keep_last = now
        fights = self._keep_fights

        def give():
            back = take_focus(mine, timeout=0.3)
            self.note("focus_kept", back=back, to=_brief(mine), fights=fights)
        return give

    def _blip_watch(self):
        """The blip's watchdog, on the keeper thread (under the lock): if the swallow window ends while a blip
        still holds the front (the main thread late past 3 s: a slow gate, PrintWindow blocking on a hung GRB),
        the run is halted (blip_overrun: it stops, it doesn't retry) and the front is given back, outside the
        lock, at most once a second, so a click of theirs on GRB isn't yanked back every 50 ms."""
        prev, g = self._blip_prev, self.guard
        if prev is None or g is None or g.swallowing():
            return None
        now = time.perf_counter()
        if now - self._watch_last < 1.0:
            return None
        self._watch_last = now
        if self._halt is None:
            self.halt(EXIT_NEG, "the blip outlasted its swallow window: the front was given back and the run "
                      "stopped", "blip_overrun")
        if foreground() in self.keep_from:
            return lambda: self._give_back(prev)
        return None

    def _give_back(self, prev):
        """The front back to prev after a blip (called outside the keeper's lock). No window to give it back to
        (prev 0): GRB is minimised, so the next window takes the keyboard. Refused, or prev minimised or gone:
        GRB is minimised and the run stops (give_back_failed)."""
        if self.dry:
            return True
        fg = foreground()
        if prev and fg == prev:
            return True
        if not prev:                                  # no window was in front: GRB minimised, the run stops cleanly
            if fg in self.keep_from:
                _minimize(self.hwnd)
            if self._halt is None:
                self.halt(EXIT_NEG, "no window was in front when the blip started: GRB was minimised and the run "
                          "stopped", "give_back_failed")
            return False
        if prev not in self.keep_from and _window_ok(prev) and not _iconic(prev) \
                and take_focus(prev, timeout=BLIP_FOCUS_S):
            return True
        _minimize(self.hwnd)
        if self._halt is None:
            self.halt(EXIT_NEG, "the front couldn't be given back after a blip: GRB was minimised and the run "
                      "stopped", "give_back_failed")
        self.note("give_back_failed", to=_brief(prev), front=_brief(foreground()))
        return False

    def keeper_start(self):
        """Background mode: run the focus keeper every 50 ms until stop (a daemon thread)."""
        def loop():
            while not self.stop.wait(0.05):
                try:
                    self._keep_focus()
                except Exception:  # noqa: BLE001 - the keeper never takes the run down
                    pass
        th = threading.Thread(target=loop, daemon=True)
        th.start()
        return th

    def blip(self, press, wait_s=600.0, max_s=None, cursor_back=True):
        """One press with the focus borrowed for it (background mode; notes §3.4):
        1. wait for a BLIP_QUIET_S gap in the maintainer's input (the guard's last_real and GetLastInputInfo),
           with GRB behind their window; 2. note the front window and the pointer; 3. swallow mode on (their
           input is held back and trips the guard); 4. take the focus (AttachThreadInput, nothing injected);
        5. settle QUIET_S; 6.-7. press(): the screen gate and the press, every event checked (GRB in front);
        8. give back: what's down goes up, the pointer, the front; 9. swallow mode off, their touch forgiven.
        A touch (or a toast under the click) mid-blip ends it as blip_aborted: nothing more is pressed, all
        is given back, and the caller retries at the next gap. Nothing is ever sent after the give-back."""
        g, hwnd = self.guard, self.hwnd
        if g is None or not hwnd:
            raise Abort(EXIT_INTERNAL, "a blip needs the guard and the game window", kind="internal")
        end = time.perf_counter() + wait_s

        def quiet():                       # a gap, no button or modifier held down, and GRB not their choice
            return (min(time.perf_counter() - g.last_real, idle_s()) >= BLIP_QUIET_S and not _buttons_held()
                    and not self._chosen)
        while True:                                                     # 1. a quiet gap
            self.check(sending=False)
            if quiet():
                with self._keep_lock:                                   # the keeper stands still from here
                    if quiet():                                         # checked again under the lock
                        prev, cur = foreground(), (None if self.dry else self._cursor())   # 2.
                        t0 = time.perf_counter()
                        g.forgive()
                        g.swallow(max_s)                                # 3. (D1)
                        g.warp_ok = True                                # the zero-move exception: blips only
                        self._blip_prev = prev
                        self.in_blip = True
                        break
            if time.perf_counter() >= end:
                raise Abort(EXIT_NEG, f"no {BLIP_QUIET_S:g} s gap in the maintainer's input (with no button or "
                            f"modifier held) within {wait_s:g} s: nothing pressed", kind="no_quiet_gap")
            self.stop.wait(0.05)
        why = None
        try:
            try:
                if not self.dry and not take_focus(hwnd, timeout=BLIP_FOCUS_S):   # 4.
                    raise Abort(EXIT_NEG, "GRB didn't come to the front for the blip", kind="focus_lost")
                self.sleep(QUIET_S * 1000)                              # 5.; a touch now trips -> check raises
                press()                                                 # 6.-7.
            except Abort as e:
                if e.kind in ("real_input", "focus_lost", "click_blocked", "deadline_blip"):
                    why = e.kind
                    raise Abort(EXIT_NEG, f"blip aborted ({e.kind}): {e.reason}", kind="blip_aborted", why=e.kind,
                                **{k: v for k, v in e.extra.items() if k != "log"})
                raise
        finally:
            self.release_all()                                          # 8. what's down goes up, pad neutral
            if cursor_back and cur is not None and self._cursor() != cur:
                try:
                    self._move_unchecked(cur)
                except Abort:
                    pass
            self._give_back(prev)                     # checked (refused: GRB minimised, halt); outside the lock
            with self._keep_lock:
                g.unswallow()                                           # 9.
                g.warp_ok = False                     # between blips: their zero-moves at the pointer we put back
                g.forgive()
                self._blip_prev = None
                self.in_blip = False
            self.note("blip", ms=round((time.perf_counter() - t0) * 1000), aborted=why,
                      swallowed=g.swallowed, back_to=None if self.dry else _brief(foreground()))

    def pad_send(self, report, check=True, gate=True):
        """One report to the virtual pad (sticks, triggers, buttons). A deflection is never sent
        unchecked (halt, guard, deadline, GRB in front: GRB reads a pad only while in front), and is
        marked before it goes, so release_all() always brings the pad back to neutral. A neutral
        report goes out unchecked when check=False, like a key-up. A report with buttons first goes past
        `gate`, when one is set: a look at the screen right before the press (B on a menu goes back).
        gate=False for a resend of a state already sent: it presses nothing new."""
        live = any(report.values())
        if gate and live and report.get("buttons") and self.gate is not None:
            self.gate(report)                 # outside the lock: it may grab a frame; check() follows at once
        with self.lock:
            if live or check:
                self.check()
            if live:
                self.pad_out = True
            if self.dry:
                return
            if self.pad is None:
                raise Abort(EXIT_USAGE, "pad: tokens need `run ... --input pad` (no virtual pad is plugged)",
                            kind="usage")
            try:
                self.pad.send(**report)
            except Exception as e:  # noqa: BLE001 - grb_drive_pad.PadError: the bus refused
                raise Abort(EXIT_INTERNAL, f"the virtual pad refused a report: {e}", kind="pad_failed")
            self.pad_reports += 1
            if not live:
                self.pad_out = False

    def pad_hold(self, report, ms):
        """Hold one pad state for ms. The report goes out now and, with pad_repeat_ms, again every
        pad_repeat_ms until the time is up, the way a real pad streams its state: a reader that takes
        changes, or drops a state it hasn't heard again, still sees it held. Only the first report goes
        past the gate; every one is checked (halt, guard, deadline, GRB in front). A neutral state is
        sent once."""
        self.pad_send(report)
        every = self.pad_repeat_ms
        if not every or not any(report.values()):
            self.sleep(ms)
            return
        end = time.perf_counter() + ms / 1000.0
        while True:
            left = (end - time.perf_counter()) * 1000.0
            if left <= 0:
                return
            # time.sleep, not self.sleep: Event.wait rounds up to Windows' ~15.6 ms ticks (16 ms came out
            # as ~30), time.sleep is high-resolution. Each resend's check() still sees a halt within a slice.
            time.sleep(min(every, left) / 1000.0)
            if end - time.perf_counter() <= 0:
                return
            self.pad_send(report, gate=False)

    def sleep(self, ms):
        end = time.perf_counter() + ms / 1000.0
        while True:
            self.check(sending=self.in_blip or not self.background)   # a wait sends nothing
            left = end - time.perf_counter()
            if left <= 0:
                return
            self.stop.wait(min(0.015, left))

    def release_all(self, final=False):
        """Let go of everything held, newest first. No focus check: key state is system-wide, so an
        up that reaches another window still clears it, while a skipped up leaves the key down for
        everyone. An up that SendInput refuses (UIPI: an elevated window in front; the secure
        desktop) is retried, then kept in `unreleased` and in the held file, never just forgotten.
        final=True also halts the sequence, so nothing new goes down afterwards."""
        with self.lock:
            if final:
                self.halt(EXIT_NEG, "input stopped", "halted")
            todo = list(reversed(self.held)) + [u for u in self.unreleased if u not in self.held]
            failed = []
            for attempt in range(3):
                failed = []
                for item in todo:
                    inp, dev = self._event(item, False)
                    try:
                        self._raw(inp, dev, post_check=False)
                    except Abort:
                        failed.append(item)
                if not failed:
                    break
                time.sleep(0.05)
                todo = failed
            self.held, self.unreleased = [], failed
            _persist_held()
            if self.pad is not None and self.pad_out and not self.dry:
                for _attempt in range(3):            # a stick left over is undone by the unplug too, at the latest
                    try:
                        self.pad.send()
                        self.pad_out = False
                        break
                    except Exception:  # noqa: BLE001
                        time.sleep(0.05)
            return list(failed)

    def note(self, what, **kw):
        self.log.append(dict(t_ms=round((time.perf_counter() - self.t0) * 1000, 1), what=what, **kw))

    def run(self, ops):
        try:
            for op in ops:
                kind = op[0]
                if kind == "phase":
                    self.note("phase", phase=op[1])
                elif kind == "wait":
                    self.sleep(op[1])
                elif kind == "keys":
                    names, ms = op[1], op[2]
                    self.note("keys", keys="+".join(names), ms=ms)
                    for n in names:
                        self.key(n, True)
                        time.sleep(0.01)
                    self.sleep(ms)
                    for n in reversed(names):
                        self.key(n, False)
                    time.sleep(0.03)
                elif kind == "vkey":
                    self.note("vkey", key=op[1], ms=op[2])
                    self.key(op[1], True, vk=True)
                    self.sleep(op[2])
                    self.key(op[1], False, vk=True)
                    time.sleep(0.03)
                elif kind == "mouse":
                    dx, dy = op[1], op[2]
                    self.note("mouse", dx=dx, dy=dy)
                    steps = max(1, max(abs(dx), abs(dy)) // 40)
                    sx, sy = dx / steps, dy / steps
                    ax = ay = 0.0
                    for _ in range(steps):
                        nx, ny = ax + sx, ay + sy
                        self.mouse(round(nx) - round(ax), round(ny) - round(ay))
                        ax, ay = nx, ny
                        time.sleep(0.01)
                elif kind == "click":
                    self.note("click", button=op[1])
                    self.button(op[1], True)                  # held like a key: an abort can't strand it down
                    time.sleep(0.06)
                    self.button(op[1], False)
                elif kind == "apoint":
                    self.note("apoint", fx=op[1], fy=op[2])
                    self.point_at(op[1], op[2])
                elif kind == "aclick":
                    self.note("aclick", fx=op[1], fy=op[2])
                    self.click_at(op[1], op[2])
                elif kind == "wheel":
                    self.note("wheel", clicks=op[1])
                    self.mouse(0, 0, 0x0800, 120 * op[1])
                elif kind == "pad":
                    chain = op[1] if isinstance(op[1], list) else [(op[1], op[2])]
                    for i, (rep, ms) in enumerate(chain):  # a chain: no neutral between its segments
                        self.note("pad", ms=ms, **rep, **({"seg": f"{i + 1}/{len(chain)}"} if len(chain) > 1 else {}))
                        self.pad_hold(rep, ms)                # each report checked: halt, guard, deadline, focus
                    self.pad_send({}, check=False)
                    time.sleep(0.03)
        finally:
            self.release_all()


def acquire_background():
    """Background mode (notes §3.4): arm the guard and nothing else. GRB stays where it is, behind the
    maintainer's windows; focus is borrowed only in blips. Returns the armed guard; the caller stops it."""
    stale = release_stale()
    if stale:
        log(json.dumps({"released_keys_left_by_killed_runs": stale}))
    guard = Guard(mouse=True)
    if not guard.start():
        guard.stop()
        raise Abort(EXIT_INTERNAL, "could not install the real-input guard hooks", kind="guard_failed")
    return guard


def acquire(target, wait_s=15.0, take=True, guard_mouse=True):
    """Arm the guard FIRST, then get the game in front, and return the armed guard.

    Focus is only pulled to GRB when nobody has used the keyboard or mouse for IDLE_BEFORE_TAKE_S:
    taking it from someone mid-sentence sends their next keys into the game. Otherwise wait for the
    maintainer's click. Then wait for QUIET_S of no real input (and QUIET_S after focus, for
    DirectInput to re-acquire) before forgiving what came before; input that never stops is a
    refusal, not something to drive through."""
    hwnd = target["hwnd"]
    guard = Guard(mouse=guard_mouse)
    if not guard.start():
        guard.stop()
        raise Abort(EXIT_INTERNAL, "could not install the real-input guard hooks", kind="guard_failed")
    try:
        got = foreground() == hwnd
        if not got and take and idle_s() >= IDLE_BEFORE_TAKE_S:
            got = take_focus(hwnd)
        if not got and not wait_focus(hwnd, wait_s, take=take):
            raise Abort(EXIT_REFUSED, "target window never came to the front (click GRB to start); nothing was "
                        "sent", kind="not_in_front", foreground=_brief(foreground()), idle_s=round(idle_s(), 1))
        if not guard.settle(QUIET_S, wait_s, since=time.perf_counter()):
            raise Abort(EXIT_REFUSED, "keyboard/mouse never went quiet after the game came to the front; nothing "
                        "was sent", kind="not_quiet")
        if foreground() != hwnd:
            raise Abort(EXIT_REFUSED, "target window lost the front while settling; nothing was sent",
                        kind="not_in_front", foreground=_brief(foreground()))
    except BaseException:
        guard.stop()
        raise
    return guard


# --------------------------------------------------------------------------- frames and PNG

class Frame:
    __slots__ = ("w", "h", "data", "t", "dup", "spill")

    def __init__(self, w, h, data, t=0.0, dup=False, spill=None):
        self.w, self.h, self.data, self.t, self.dup, self.spill = w, h, data, t, dup, spill

    def rgb(self, x, y):
        k = (y * self.w + x) * 4
        d = self.data
        return d[k + 2], d[k + 1], d[k]

    def crop(self, x, y, w, h):
        rows = [self.data[((y + j) * self.w + x) * 4:((y + j) * self.w + x + w) * 4] for j in range(h)]
        return Frame(w, h, b"".join(rows), self.t, self.dup)

    def downscale(self, n):
        """Every n-th pixel of every n-th row: cheap, and the metric doesn't need full resolution."""
        if n <= 1:
            return self
        w2, h2 = self.w // n, self.h // n
        out = bytearray(w2 * h2 * 4)
        row = self.w * 4
        for y in range(h2):
            src = self.data[y * n * row:y * n * row + w2 * n * 4]
            o = y * w2 * 4
            for c in range(4):
                out[o + c:o + w2 * 4:4] = src[c::4 * n]
        return Frame(w2, h2, bytes(out), self.t, self.dup)

    def blank(self):
        g = self.data[1::4 * 61]
        return not g or max(g) - min(g) < 3

    def sig(self):
        return zlib.crc32(self.data[::4 * 31])


def png_write(path, f, level=1):
    w, h, src = f.w, f.h, f.data
    rgb = bytearray(w * h * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = src[2::4], src[1::4], src[0::4]
    stride = w * 3
    raw = bytearray((stride + 1) * h)
    for y in range(h):
        o = y * (stride + 1)
        raw[o + 1:o + 1 + stride] = rgb[y * stride:(y + 1) * stride]

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(bytes(raw), level)) + chunk(b"IEND", b""))


def png_read(path):
    with open(path, "rb") as fh:
        b = fh.read()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path}: not a PNG")
    pos, idat, w = 8, [], None
    while pos < len(b):
        n, t = struct.unpack(">I4s", b[pos:pos + 8])
        d = b[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            w, h, depth, ctype, _c, _f, inter = struct.unpack(">IIBBBBB", d)
            if depth != 8 or ctype not in (2, 6) or inter:
                raise ValueError(f"{path}: only 8-bit RGB/RGBA non-interlaced PNGs")
        elif t == b"IDAT":
            idat.append(d)
        pos += 12 + n
    bpp = 3 if ctype == 2 else 4
    raw = zlib.decompress(b"".join(idat))
    stride = w * bpp
    out = bytearray(stride * h)
    prev = bytearray(stride)
    for y in range(h):
        ft = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        if ft == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif ft == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif ft == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                c = prev[i - bpp] if i >= bpp else 0
                bb = prev[i]
                p = a + bb - c
                pa, pb, pc = abs(p - a), abs(p - bb), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else bb if pb <= pc else c)) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    bgra = bytearray(w * h * 4)
    bgra[0::4], bgra[1::4], bgra[2::4] = out[2::bpp], out[1::bpp], out[0::bpp]
    bgra[3::4] = b"\xff" * (w * h)
    return Frame(w, h, bytes(bgra))


# --------------------------------------------------------------------------- capture methods

def _dib(hdc, w, h):
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth, bmi.bmiHeader.biHeight = w, -h            # top-down
    bmi.bmiHeader.biPlanes, bmi.bmiHeader.biBitCount = 1, 32
    bits = ctypes.c_void_p()
    hbmp = gdi32.CreateDIBSection(hdc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    if not hbmp:
        raise OSError("CreateDIBSection failed")
    return hbmp, bits


class GdiGrabber:
    """BitBlt from the screen DC: the composed desktop under the client rect."""
    name = "bitblt"

    def __init__(self, rect):
        self.x, self.y, self.w, self.h = rect
        self.sdc = user32.GetDC(None)
        self.mdc = gdi32.CreateCompatibleDC(self.sdc)
        self.bmp, self.bits = _dib(self.sdc, self.w, self.h)
        self.old = gdi32.SelectObject(self.mdc, self.bmp)

    def grab(self):
        if not gdi32.BitBlt(self.mdc, 0, 0, self.w, self.h, self.sdc, self.x, self.y, 0x00CC0020):
            raise OSError(f"BitBlt failed ({ctypes.get_last_error()})")
        gdi32.GdiFlush()
        return Frame(self.w, self.h, ctypes.string_at(self.bits, self.w * self.h * 4), time.perf_counter())

    def close(self):
        gdi32.SelectObject(self.mdc, self.old)
        gdi32.DeleteObject(self.bmp)
        gdi32.DeleteDC(self.mdc)
        user32.ReleaseDC(None, self.sdc)


class PrintWindowGrabber:
    """PrintWindow(PW_CLIENTONLY | PW_RENDERFULLCONTENT): asks the window, works when occluded (if at all)."""
    name = "printwindow"

    def __init__(self, hwnd):
        self.hwnd = hwnd
        _x, _y, self.w, self.h = client_rect_screen(hwnd)
        self.wdc = user32.GetDC(hwnd)
        self.mdc = gdi32.CreateCompatibleDC(self.wdc)
        self.bmp, self.bits = _dib(self.wdc, self.w, self.h)
        self.old = gdi32.SelectObject(self.mdc, self.bmp)

    def grab(self):
        if not user32.PrintWindow(self.hwnd, self.mdc, 3):
            raise OSError(f"PrintWindow failed ({ctypes.get_last_error()})")
        gdi32.GdiFlush()
        return Frame(self.w, self.h, ctypes.string_at(self.bits, self.w * self.h * 4), time.perf_counter())

    def close(self):
        gdi32.SelectObject(self.mdc, self.old)
        gdi32.DeleteObject(self.bmp)
        gdi32.DeleteDC(self.mdc)
        user32.ReleaseDC(self.hwnd, self.wdc)


if IS_WIN:
    class DXGI_OUTPUT_DESC(ctypes.Structure):
        _fields_ = [("DeviceName", wt.WCHAR * 32), ("DesktopCoordinates", wt.RECT),
                    ("AttachedToDesktop", wt.BOOL), ("Rotation", ctypes.c_uint), ("Monitor", ctypes.c_void_p)]

    class DXGI_OUTDUPL_FRAME_INFO(ctypes.Structure):
        _fields_ = [("LastPresentTime", ctypes.c_longlong), ("LastMouseUpdateTime", ctypes.c_longlong),
                    ("AccumulatedFrames", ctypes.c_uint), ("RectsCoalesced", wt.BOOL),
                    ("ProtectedContentMaskedOut", wt.BOOL), ("PointerPosition", wt.POINT),
                    ("PointerVisible", wt.BOOL), ("TotalMetadataBufferSize", ctypes.c_uint),
                    ("PointerShapeBufferSize", ctypes.c_uint)]

    class D3D11_TEXTURE2D_DESC(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint) for n in ("Width", "Height", "MipLevels", "ArraySize", "Format",
                                                 "SampleCount", "SampleQuality", "Usage", "BindFlags",
                                                 "CPUAccessFlags", "MiscFlags")]

    class D3D11_BOX(ctypes.Structure):
        _fields_ = [(n, ctypes.c_uint) for n in ("left", "top", "front", "right", "bottom", "back")]

    class D3D11_MAPPED_SUBRESOURCE(ctypes.Structure):
        _fields_ = [("pData", ctypes.c_void_p), ("RowPitch", ctypes.c_uint), ("DepthPitch", ctypes.c_uint)]

IID_IDXGIFactory1 = "770aae78-f26f-4dba-a829-253c83d1b387"           # dxgi.h, SDK 10.0.26100
IID_IDXGIOutput1 = "00cddea8-939b-4b83-a340-a685226666cc"            # dxgi1_2.h
IID_ID3D11Texture2D = "6f15aaf2-d208-4e89-9ab4-489535d34f9c"         # d3d11.h
DXGI_ERROR_NOT_FOUND = hr32(0x887A0002)
DXGI_ERROR_WAIT_TIMEOUT = hr32(0x887A0027)
DXGI_ERROR_ACCESS_LOST = hr32(0x887A0026)


class DxgiGrabber:
    """DXGI desktop duplication of the output that holds the rect, cropped on the GPU."""
    name = "dxgi"

    def __init__(self, rect):
        self.rect = rect
        self._p = []                       # every COM pointer we own, for close()
        self.last = None
        self._open()

    def _own(self):
        p = ctypes.c_void_p()
        self._p.append(p)
        return p

    def _open(self):
        x, y, w, h = self.rect
        cx, cy = x + w // 2, y + h // 2
        dxgi, d3d11 = ctypes.WinDLL("dxgi"), ctypes.WinDLL("d3d11")
        create = dxgi.CreateDXGIFactory1
        create.restype, create.argtypes = HRESULT, [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
        factory = ctypes.c_void_p()
        hr = create(ctypes.byref(GUID.of(IID_IDXGIFactory1)), ctypes.byref(factory))
        if hr < 0:
            raise OSError(f"CreateDXGIFactory1 0x{hr & 0xFFFFFFFF:08X}")
        adapter = output = None
        try:
            i = 0
            while output is None:
                a = ctypes.c_void_p()
                hr = vcall(factory, 12, HRESULT, (ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)), i, ctypes.byref(a))
                if hr == DXGI_ERROR_NOT_FOUND or hr < 0:
                    break
                j = 0
                while True:
                    o = ctypes.c_void_p()
                    hr = vcall(a, 7, HRESULT, (ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)), j, ctypes.byref(o))
                    if hr < 0:
                        break
                    d = DXGI_OUTPUT_DESC()
                    vcall(o, 7, HRESULT, (ctypes.POINTER(DXGI_OUTPUT_DESC),), ctypes.byref(d))
                    r = d.DesktopCoordinates
                    if r.left <= cx < r.right and r.top <= cy < r.bottom:
                        output, adapter, self.desc = o, a, d
                        break
                    release(o)
                    j += 1
                if output is None:
                    release(a)
                i += 1
        finally:
            release(factory)
        if output is None:
            raise OSError("no DXGI output holds the window")
        self._p += [adapter, output]
        if self.desc.Rotation not in (0, 1):
            raise OSError("rotated outputs are not handled")
        out1 = self._own()
        hr = vcall(output, 0, HRESULT, (ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)),
                   ctypes.byref(GUID.of(IID_IDXGIOutput1)), ctypes.byref(out1))
        if hr < 0:
            raise OSError(f"QueryInterface(IDXGIOutput1) 0x{hr & 0xFFFFFFFF:08X}")
        mk = d3d11.D3D11CreateDevice
        mk.restype = HRESULT
        mk.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p,
                       ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p),
                       ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_void_p)]
        self.dev, self.ctx = self._own(), self._own()
        fl = ctypes.c_int()
        hr = mk(adapter, 0, None, 0x20, None, 0, 7, ctypes.byref(self.dev), ctypes.byref(fl), ctypes.byref(self.ctx))
        if hr < 0:
            raise OSError(f"D3D11CreateDevice 0x{hr & 0xFFFFFFFF:08X}")
        self.dup = self._own()
        hr = vcall(out1, 22, HRESULT, (ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)), self.dev, ctypes.byref(self.dup))
        if hr < 0:
            raise OSError(f"DuplicateOutput 0x{hr & 0xFFFFFFFF:08X}")
        o = self.desc.DesktopCoordinates
        bx0, by0 = max(x - o.left, 0), max(y - o.top, 0)
        bx1, by1 = min(x + w - o.left, o.right - o.left), min(y + h - o.top, o.bottom - o.top)
        self.box = D3D11_BOX(bx0, by0, 0, bx1, by1, 1)
        self.w, self.h = bx1 - bx0, by1 - by0
        td = D3D11_TEXTURE2D_DESC(self.w, self.h, 1, 1, 87, 1, 0, 3, 0, 0x20000, 0)   # BGRA8, STAGING, CPU read
        self.stage = self._own()
        hr = vcall(self.dev, 5, HRESULT, (ctypes.POINTER(D3D11_TEXTURE2D_DESC), ctypes.c_void_p,
                                          ctypes.POINTER(ctypes.c_void_p)), ctypes.byref(td), None, ctypes.byref(self.stage))
        if hr < 0:
            raise OSError(f"CreateTexture2D 0x{hr & 0xFFFFFFFF:08X}")
        self.checked = False

    def grab(self, timeout_ms=150):
        info, res = DXGI_OUTDUPL_FRAME_INFO(), ctypes.c_void_p()
        for _attempt in range(10):
            hr = vcall(self.dup, 8, HRESULT, (ctypes.c_uint, ctypes.POINTER(DXGI_OUTDUPL_FRAME_INFO),
                                              ctypes.POINTER(ctypes.c_void_p)), timeout_ms, ctypes.byref(info), ctypes.byref(res))
            if hr == DXGI_ERROR_WAIT_TIMEOUT:
                if self.last is not None:          # nothing new on screen: the same image again
                    return Frame(self.last.w, self.last.h, self.last.data, time.perf_counter(), True)
                continue
            if hr == DXGI_ERROR_ACCESS_LOST:
                self.close()
                self._p = []
                self._open()
                continue
            if hr < 0:
                raise OSError(f"AcquireNextFrame 0x{hr & 0xFFFFFFFF:08X}")
            break
        else:
            raise OSError("AcquireNextFrame never delivered a frame")
        tex = ctypes.c_void_p()
        try:
            hr = vcall(res, 0, HRESULT, (ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)),
                       ctypes.byref(GUID.of(IID_ID3D11Texture2D)), ctypes.byref(tex))
            if hr < 0:
                raise OSError(f"QueryInterface(ID3D11Texture2D) 0x{hr & 0xFFFFFFFF:08X}")
            if not self.checked:
                d = D3D11_TEXTURE2D_DESC()
                vcall(tex, 10, None, (ctypes.POINTER(D3D11_TEXTURE2D_DESC),), ctypes.byref(d))
                if d.Format != 87:
                    raise OSError(f"desktop format {d.Format} is not BGRA8 (HDR on?)")
                self.checked = True
            vcall(self.ctx, 46, None, (ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
                                       ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(D3D11_BOX)),
                  self.stage, 0, 0, 0, 0, tex, 0, ctypes.byref(self.box))
        finally:
            release(tex)
            release(res)
            vcall(self.dup, 14, HRESULT, ())
        m = D3D11_MAPPED_SUBRESOURCE()
        hr = vcall(self.ctx, 14, HRESULT, (ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint,
                                           ctypes.POINTER(D3D11_MAPPED_SUBRESOURCE)), self.stage, 0, 1, 0, ctypes.byref(m))
        if hr < 0:
            raise OSError(f"Map 0x{hr & 0xFFFFFFFF:08X}")
        try:
            row = self.w * 4
            if m.RowPitch == row:
                data = ctypes.string_at(m.pData, row * self.h)
            else:
                data = b"".join(ctypes.string_at(m.pData + y * m.RowPitch, row) for y in range(self.h))
        finally:
            vcall(self.ctx, 15, None, (ctypes.c_void_p, ctypes.c_uint), self.stage, 0)
        f = Frame(self.w, self.h, data, time.perf_counter(), False)
        self.last = f
        return f

    def close(self):
        for p in reversed(self._p):
            release(p)


METHODS = ("dxgi", "bitblt", "printwindow")       # `auto` tries these, in order
OPT_IN = ("wgc",)                                 # only when named: not yet run live (grb_drive_wgc.py)


def _wgc(hwnd):
    """WGC lives in grb_drive_wgc.py beside this file. It imports grb_drive, so point that name at
    this module first: run as a script, this module is __main__, and a second copy would load."""
    sys.modules.setdefault("grb_drive", sys.modules[__name__])
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    from grb_drive_wgc import WgcGrabber
    return WgcGrabber(hwnd)


def open_grabber(method, target):
    """A grabber for the target's client area; `auto` keeps the first method with a non-blank frame."""
    rect = target["client"]
    tried = {}
    for m in (METHODS if method == "auto" else (method,)):
        g = None
        try:
            g = {"dxgi": lambda: DxgiGrabber(rect), "bitblt": lambda: GdiGrabber(rect),
                 "printwindow": lambda: PrintWindowGrabber(target["hwnd"]),
                 "wgc": lambda: _wgc(target["hwnd"])}[m]()
            f = g.grab()
            if f.blank() and method == "auto":
                tried[m] = "blank frame"
                g.close()
                continue
            return g, tried
        except (OSError, ValueError) as e:
            tried[m] = str(e)
            if g:
                g.close()
    raise Abort(EXIT_NEG, "no capture method returned a usable frame", kind="no_capture", tried=tried)


# --------------------------------------------------------------------------- state check

def thumb(f, box=(0.0, 0.0, 1.0, 1.0), grid=(32, 18), n=1, ox=0, oy=0):
    """Luminance thumbnail of a fractional box: each cell the mean of 3x3 samples. With n > 1 it reads f
    as Frame.downscale(n) would show it at pixel phase (ox, oy): the same samples, without the copy."""
    vw, vh = f.w // n, f.h // n                             # the decimated frame's size
    fx, fy, fw, fh = box
    x0, y0 = int(fx * vw), int(fy * vh)
    W, H = max(1, int(fw * vw)), max(1, int(fh * vh))
    gw, gh = grid
    d, fw_ = f.data, f.w
    out = []
    for j in range(gh):
        for i in range(gw):
            s = 0
            for sy in (0.2, 0.5, 0.8):
                y = min(vh - 1, y0 + int((j + sy) * H / gh)) * n + oy
                for sx in (0.2, 0.5, 0.8):
                    x = min(vw - 1, x0 + int((i + sx) * W / gw)) * n + ox
                    k = (y * fw_ + x) * 4
                    s += d[k + 2] * 2 + d[k + 1] * 5 + d[k]
            out.append(round(s / 72))
    return out


def compare(a, b):
    n = len(a)
    mad = sum(abs(p - q) for p, q in zip(a, b)) / (255.0 * n)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((p - ma) ** 2 for p in a)
    vb = sum((q - mb) ** 2 for q in b)
    if va < 1e-6 and vb < 1e-6:                        # both flat: only the level can match
        corr = 1.0 if abs(ma - mb) < 8 else 0.0
    elif va < 1e-6 or vb < 1e-6:                       # one flat, one not: no match (a black boot frame once
        corr = 0.0                                     # passed for the connecting dialog's dark box, §3.3)
    else:
        corr = sum((p - ma) * (q - mb) for p, q in zip(a, b)) / (va * vb) ** 0.5
    return corr, mad


def refs_load(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {"version": VERSION, "tool": "grb_drive", "states": {}}


def refs_save(path, refs):
    """Indented JSON, with every list of plain numbers (a thumbnail, a region) on one line."""
    text = json.dumps(refs, indent=1)
    text = re.sub(r"\[\s*(-?\d[\d.e+-]*(?:,\s*-?\d[\d.e+-]*)*)\s*\]",
                  lambda m: "[" + ", ".join(v.strip() for v in m.group(1).split(",")) + "]", text)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")


def to_ref_scale(f, refs):
    """The frame at its reference set's scale: a frame about k times wider than the set's frame_size is
    decimated by k (Frame.downscale, as record and kilt-motion save frames), so thumbnails of small
    regions (single words) compare like with like. Smaller frames are left alone."""
    fs = refs.get("frame_size")
    if fs and fs[0] and f.w >= 1.8 * fs[0]:
        return f.downscale(int(round(f.w / fs[0])))
    return f


def ref_factor(f, refs):
    """How many times wider than its reference set this frame is (1 when it isn't about 2x or more)."""
    fs = refs.get("frame_size")
    return int(round(f.w / fs[0])) if fs and fs[0] and f.w >= 1.8 * fs[0] else 1


def ref_add(refs, name, f, regions, grid, corr_min, mad_max):
    f = to_ref_scale(f, refs)
    if refs.get("frame_size") and abs(f.w - refs["frame_size"][0]) > 0.02 * refs["frame_size"][0]:
        raise ValueError(f"a {f.w}x{f.h} frame for a set made at {refs['frame_size'][0]}x{refs['frame_size'][1]}")
    st = refs["states"].setdefault(name, {"regions": regions, "grid": list(grid), "samples": [],
                                          "corr_min": corr_min, "mad_max": mad_max})
    if st.get("detector"):
        raise ValueError(f"state {name!r} is the {st['detector']} detector: it takes no samples")
    if st["regions"] != regions:
        raise ValueError(f"state {name!r} already uses regions {st['regions']}")
    st["samples"].append([thumb(f, tuple(r), tuple(st["grid"])) for r in st["regions"]])
    refs["frame_size"] = [f.w, f.h]
    return len(st["samples"])


# GRB's in-world minimap (SylDesk, windowed 1584x861, fitted on S1a and daylight frames, notes §3.1): its
# centre as fractions of the client area, and its thin light ring's radius as a fraction of the height.
MINIMAP = (0.8355, 0.7578, 0.130)
MINIMAP_RING, MINIMAP_ARROW = 0.40, 0.02     # world frames read ring >= 0.49, arrow >= 0.03; menus <= 0.23, 0
MINIMAP_AROUND = 0.05                        # arrow blue around the arrow: world <= 0.014 (248 frames), noise 0.14


def _luma(d, k):
    return (d[k + 2] * 2 + d[k + 1] * 5 + d[k]) / 8


def minimap(f, geo=MINIMAP, ring_min=MINIMAP_RING, arrow_min=MINIMAP_ARROW, around_max=MINIMAP_AROUND):
    """Is GRB's in-world HUD minimap on this frame? Three cues that hold whatever the map shows:
    ring:   of 96 angles, the fraction where the thin ring is lighter (by > 6) than a few pixels inside
            and outside it (the bezel's letters and ticks turn with the camera; the ring doesn't);
    arrow:  the fraction of a small box at the centre in the player arrow's blue (the map turns, the
            arrow stays put, pointing up);
    around: the same blue in an annulus around the arrow (0.3-0.75 of the radius), which must be
            nearly empty: the arrow is a blob, not a colour spread over everything.
    Menus, loading and the title read ring <= 0.23 and arrow 0; the world >= 0.49, >= 0.03 and
    around <= 0.014, also at night (notes §3.1). Fine texture alone passes the ring and the arrow
    (random noise: ring 0.48, arrow 0.18) but not around (0.14). The HUD turned off reads as no
    minimap; so might the arrow's blue on the map itself (water?), which fails closed."""
    fx, fy, rf = geo
    cx, cy, r = fx * f.w, fy * f.h, rf * f.h
    d, w, h = f.data, f.w, f.h
    gap = max(2, round(r * 0.05))

    def at(rr, ca, sa):
        x, y = int(round(cx + rr * ca)), int(round(cy + rr * sa))
        return _luma(d, (y * w + x) * 4) if 0 <= x < w and 0 <= y < h else None
    hits = 0
    for i in range(96):
        a = 2 * math.pi * i / 96
        ca, sa = math.cos(a), math.sin(a)
        ring = [v for v in (at(r - 0.5, ca, sa), at(r, ca, sa), at(r + 0.5, ca, sa)) if v is not None]
        ins, out = at(r - gap, ca, sa), at(r + gap, ca, sa)
        if ring and ins is not None and out is not None and max(ring) > ins + 6 and max(ring) > out + 6:
            hits += 1
    half = max(2, round(r * 0.15))
    n = blue = 0
    for y in range(max(0, int(cy) - half), min(h, int(cy) + half + 1)):
        for x in range(max(0, int(cx) - half), min(w, int(cx) + half + 1)):
            k = (y * w + x) * 4
            n += 1
            if d[k] > 140 and d[k] > d[k + 2] + 70 and d[k + 1] > d[k + 2] + 20:
                blue += 1
    na = ba = 0
    ra = int(r * 0.75) + 1
    for y in range(max(0, int(cy) - ra), min(h, int(cy) + ra + 1), 2):
        for x in range(max(0, int(cx) - ra), min(w, int(cx) + ra + 1), 2):
            if 0.3 * r <= math.hypot(x - cx, y - cy) <= 0.75 * r:
                k = (y * w + x) * 4
                na += 1
                if d[k] > 140 and d[k] > d[k + 2] + 70 and d[k + 1] > d[k + 2] + 20:
                    ba += 1
    ring_s, arrow_s, around_s = hits / 96, blue / max(1, n), ba / max(1, na)
    return {"ring": round(ring_s, 3), "arrow": round(arrow_s, 3), "around": round(around_s, 3),
            "seen": ring_s >= ring_min and arrow_s >= arrow_min and around_s <= around_max}


def _minimap_patch(f, cx, cy, box):
    """The green channel around the minimap's centre, 2x2 box-blurred: (2 * box - 1) rows."""
    n, x0, y0, d, w = 2 * box, int(round(cx)) - box, int(round(cy)) - box, f.data, f.w
    g = [[d[((y0 + y) * w + x0 + x) * 4 + 1] for x in range(n)] for y in range(n)]
    return [[(g[y][x] + g[y][x + 1] + g[y + 1][x] + g[y + 1][x + 1]) / 4 for x in range(n - 1)] for y in range(n - 1)]


def minimap_shift(a, b, geo=MINIMAP):
    """How far the minimap's picture moved from frame a to frame b, in px: (dx, dy, fit). The map scrolls
    under a fixed arrow at a fixed scale, so this is ground covered, whatever the 3D scene does. A patch
    of half the radius around the arrow (the arrow masked) is matched over shifts of up to 0.29 of the
    radius, by least mean absolute difference (green, 2x2 blurred), coarse then fine, then a parabolic
    sub-pixel step. At half size on SylDesk: radius 56 px, patch 28, search 16, mask 9 (notes §1.12)."""
    fx, fy, rf = geo
    r = rf * a.h
    R, maxs, mask = max(4, round(0.5 * r)), max(3, round(0.29 * r)), max(2, round(0.16 * r))
    box = R + maxs + 1
    pa = _minimap_patch(a, fx * a.w, fy * a.h, box)
    pb = _minimap_patch(b, fx * b.w, fy * b.h, box)
    step, c = (2 if R >= 16 else 1), box

    def cost(dx, dy):
        tot = cnt = 0
        for y in range(c - R, c + R, step):
            ra, rb = pa[y], pb[y + dy]
            for x in range(c - R, c + R, step):
                if abs(x - c) < mask and abs(y - c) < mask:
                    continue
                tot += abs(ra[x] - rb[x + dx])
                cnt += 1
        return tot / cnt
    _c, bx, by = min((cost(dx, dy), dx, dy) for dy in range(-maxs, maxs + 1, 2) for dx in range(-maxs, maxs + 1, 2))
    c0, bx, by = min((cost(dx, dy), dx, dy) for dy in range(by - 2, by + 3) for dx in range(bx - 2, bx + 3)
                     if abs(dx) <= maxs and abs(dy) <= maxs)

    def sub(cm, cp):
        den = cm - 2 * c0 + cp
        return 0.0 if den <= 0 else 0.5 * (cm - cp) / den
    sx = sub(cost(bx - 1, by), cost(bx + 1, by)) if abs(bx) < maxs else 0.0
    sy = sub(cost(bx, by - 1), cost(bx, by + 1)) if abs(by) < maxs else 0.0
    return bx + sx, by + sy, c0


def ground_speed(frames, recs, t0_ms, t1_ms, gap_ms=1000, step_ms=250):
    """Ground speed from the minimap between t0_ms and t1_ms of a burst: the median of its shift over
    frame pairs gap_ms apart, starting every step_ms, in px/s at the frames' scale. Only ratios of two
    speeds from the same run mean anything (sprint / walk). None when the span holds no pair."""
    if not frames:
        return None
    rows, t = [], t0_ms
    near = (lambda tt: min(range(len(recs)), key=lambda i: abs(recs[i]["t_ms"] - tt)))
    while t + gap_ms <= t1_ms + 1:
        i, j = near(t), near(t + gap_ms)
        dt = (recs[j]["t_ms"] - recs[i]["t_ms"]) / 1000.0
        if dt > 0 and frames[i].data and frames[j].data:
            sx, sy, c0 = minimap_shift(frames[i], frames[j])
            rows.append((math.hypot(sx, sy) / dt, c0))
        t += step_ms
    if not rows:
        return None
    return {"px_per_s": round(statistics.median(r[0] for r in rows), 2),
            "fit": round(statistics.median(r[1] for r in rows), 2), "pairs": len(rows)}


LIGHT_DAY, LIGHT_NIGHT = 80, 30   # the picture's 90th-percentile luma: daylight runs read >= 97, night <= 17


def light_level(f):
    """How bright the scene is: luma on a 40x24 grid over the top 4/5 (the HUD minimap's corner left
    out). The bright tail (90th percentile: sky, lit ground) tells day from night; the median doesn't,
    since jungle shade is dark at noon. Recorded runs: day 97-195, night 1-17 (notes §1.14)."""
    vals = []
    for j in range(24):
        y = int((j + 0.5) * f.h * 0.8 / 24)
        for i in range(40):
            x = int((i + 0.5) * f.w / 40)
            if not (x > 0.74 * f.w and y > 0.6 * f.h):
                vals.append(_luma(f.data, (y * f.w + x) * 4))
    vals.sort()
    p90 = vals[int(len(vals) * 0.9)]
    return {"light": "day" if p90 >= LIGHT_DAY else "night" if p90 < LIGHT_NIGHT else "dusk",
            "p90": round(p90, 1), "median": round(vals[len(vals) // 2], 1)}


# The operator's spot in third person, behind and left of centre (head to knees, standing or crouched),
# and a patch of scene beside it, as fractions of the client area (recorded runs, notes §1.14).
STANCE_OP, STANCE_BG = (0.31, 0.28, 0.10, 0.44), (0.52, 0.08, 0.22, 0.42)
STANCE_SHIFT = 0.03               # |shift| under this (of the height): the press didn't move the operator
STANCE_SHARP = 1.3                # a fit flatter than this can't say where a patch went (S1a stills: 1.5-1.9)
STANCE_PRESSES = 4
STANCE_MATCH = 1.6                # the down and the up that prove standing agree within this factor


def _vshift(a, b, box, maxs=0.14, cap=30):
    """Where box's content of frame a went in frame b: (dy, dx) in pixels (+dy = down), and how sharp the
    fit is (the median cost over the search / the best cost; ~1 = a flat patch that can't say).
    The cost is the mean green difference capped at `cap`, so where things mismatch counts more than how
    bright they are: the operator, filling most of the box, outweighs a high-contrast scene behind them.
    A coarse search on a grid through 0, then a fine one; a tie goes to the smaller shift."""
    fx, fy, fw, fh = box
    x0, y0, x1, y1 = int(fx * a.w), int(fy * a.h), int((fx + fw) * a.w), int((fy + fh) * a.h)
    ms, mx = max(3, int(maxs * a.h)), max(2, int(0.015 * a.w))
    da, db, w = a.data, b.data, a.w
    pts = [(x, y, da[(y * w + x) * 4 + 1]) for y in range(y0, y1, 3) for x in range(x0, x1, 3)]

    def cost(dx, dy):
        tot = n = 0
        for x, y, va in pts:
            xx, yy = x + dx, y + dy
            if 0 <= xx < b.w and 0 <= yy < b.h:
                tot += min(cap, abs(va - db[(yy * w + xx) * 4 + 1]))
                n += 1
        return (tot / n if n else 1e9), abs(dx) + abs(dy)

    def grid(m, s):
        return sorted(set(range(0, m + 1, s)) | set(range(0, -m - 1, -s)))
    coarse = [(cost(dx, dy), dx, dy) for dy in grid(ms, 3) for dx in grid(mx, 3)]
    _, bx, by = min(coarse)
    fine = [(cost(dx, dy), dx, dy) for dy in range(by - 2, by + 3) for dx in range(bx - 2, bx + 3)]
    (c0, _), bx, by = min(fine)
    sharp = statistics.median(c[0][0] for c in coarse) / max(c0, 0.5)
    return by, bx, round(sharp, 2)


def stance_shift(before, after, op=STANCE_OP, bg=STANCE_BG):
    """How far the operator moved against the scene across a stance press: frames before it and after it
    (still), paired from the end. rel = (operator's shift - scene's shift) / height, + = down: a crouch
    lowers the head more than the camera, and the camera's own drop moves the scene the other way, so
    both add. A camera pitch moves both alike and cancels. A scene patch too flat to match counts 0; an
    operator patch too flat to match makes the pair read 0 (S1a's first world frame, still brightening,
    read +0.144 at sharpness 1.19 with nobody moving). When both patches moved the same way, it was the
    camera, not the operator (no operator in the patch: a shoulder swap, first person; near ground then
    outruns far scene and a crouch reads as a rise): the pair reads 0 and says so ("same_way").
    With two pairs, the one nearer 0 counts."""
    rows = []
    for fa, fb in list(zip(before[::-1], after[::-1]))[:3]:
        o = _vshift(fa, fb, op)
        s = _vshift(fa, fb, bg)
        sdy = s[0] if s[2] >= STANCE_SHARP else 0
        same = o[0] * sdy > 0 and abs(sdy) >= 2
        rel = (o[0] - sdy) / fa.h if o[2] >= STANCE_SHARP and not same else 0.0
        rows.append((rel, o[0] / fa.h, sdy / fa.h, o[2], s[2], same))
    if not rows:
        return None
    rows.sort(key=lambda r: r[0])
    mid = len(rows) // 2
    pick = rows[mid] if len(rows) % 2 else min(rows[mid - 1], rows[mid], key=lambda r: abs(r[0]))
    return {"rel": round(pick[0], 3), "op": round(pick[1], 3), "bg": round(pick[2], 3), "op_sharp": pick[3],
            "bg_sharp": pick[4], "same_way": pick[5], "pairs": len(rows)}


def stance_verdict(shifts, t=STANCE_SHIFT, most=STANCE_PRESSES, match=STANCE_MATCH):
    """After each crouch press (B toggles crouch and stand; from prone it crouches), what next? shifts:
    each press's rel so far. A press that lowered the operator, then one that raised them, proves they
    now stand: the higher of the two states B toggles between. From standing that takes 2 presses, from
    a crouch 3, from prone 4. The down and the up must be about the same size (within `match`): stand ->
    crouch and back are, but a press GRB took as the prone hold (stand -> prone, then prone -> crouch)
    is a big drop and a smaller rise, which would leave them crouched.
    -> ("press", None) | ("standing", how) | ("unclear", why)."""
    if shifts and abs(shifts[-1]) < t:
        return "unclear", (f"press {len(shifts)} moved the operator {shifts[-1]:+.3f} of the picture's height "
                           f"against the scene, under {t}: the crouch press didn't change the stance (not GRB's "
                           f"crouch button, a vehicle, water, a menu?), "
                           f"or the picture was too soft to match (op_sharp under {STANCE_SHARP})")
    if len(shifts) >= 2 and shifts[-2] >= t and shifts[-1] <= -t:
        ratio = shifts[-2] / -shifts[-1]
        if not 1 / match <= ratio <= match:
            return "unclear", (f"the last down ({shifts[-2]:+.3f}) and up ({shifts[-1]:+.3f}) differ {ratio:.2f}x, "
                               f"over {match}x: not crouch and back (a press taken as prone?)")
        start = {2: "standing", 3: "crouched", 4: "prone"}.get(len(shifts), "?")
        return "standing", f"{start} at the start; {len(shifts)} presses, the last two lowered then raised them"
    if len(shifts) >= most:
        return "unclear", f"no press lowered then raised the operator in {most} presses ({shifts})"
    return "press", None


def classify(f, refs, refines=None):
    """Best-matching state that passes its thresholds, or 'unknown'; every state's score beside it.
    `refines` {child: parent}: when a child passes, its parents (which then pass too) step aside.
    A state with "detector": "minimap" has no samples: it passes when minimap() sees GRB's HUD minimap
    (optional "geo", "ring_min", "arrow_min"); its score is the ring fraction. A detector state is only
    picked when no reference screen passes: a dialog drawn over the world, HUD still showing, is the
    dialog (the two scores aren't on one scale, so they are never ranked against each other)."""
    scores = {}
    n = ref_factor(f, refs)                              # sample states compare at the set's own scale, at
    phases = [(ox, oy) for oy in range(n) for ox in range(n)]   # every pixel phase: a crop one pixel off the
    for name, st in refs.get("states", {}).items():             # set's decimates other pixels (live 2026-12-04)
        if st.get("detector") == "minimap":
            m = minimap(f, tuple(st.get("geo", MINIMAP)), st.get("ring_min", MINIMAP_RING),
                        st.get("arrow_min", MINIMAP_ARROW))
            scores[name] = {"corr": m["ring"], "mad": 0.0, "arrow": m["arrow"], "around": m["around"],
                            "pass": m["seen"], "detector": True}
            continue
        best = None
        for ox, oy in phases:
            live = [thumb(f, tuple(r), tuple(st["grid"]), n, ox, oy) for r in st["regions"]]
            for sample in st["samples"]:
                cs = [compare(a, b) for a, b in zip(live, sample)]
                corr, mad = min(c for c, _ in cs), max(m for _, m in cs)
                if best is None or corr - mad > best[0] - best[1]:
                    best = (corr, mad)
        if best:
            scores[name] = {"corr": round(best[0], 3), "mad": round(best[1], 3),
                            "pass": best[0] >= st["corr_min"] and best[1] <= st["mad_max"]}
    passing = sorted((s["corr"] - s["mad"], n) for n, s in scores.items() if s["pass"] and not s.get("detector"))
    passing = passing or sorted((s["corr"], n) for n, s in scores.items() if s["pass"] and s.get("detector"))
    if refines and passing:
        hidden = set()
        for _, n in passing:
            p = refines.get(n)
            while p and p not in hidden:
                hidden.add(p)
                p = refines.get(p)
        passing = [(s, n) for s, n in passing if n not in hidden]
    state = passing[-1][1] if passing else "unknown"
    ambiguous = len(passing) > 1 and passing[-1][0] - passing[-2][0] < 0.02
    return {"state": state, "ambiguous": ambiguous, "scores": scores}


PSEUDO_STATES = ("unknown", "gone")


def expand(names, groups):
    """A step's state list with its group names replaced by their members."""
    out = set()
    for n in names:
        out |= set(groups[n]) if n in groups else {n}
    return out


MOUSE_STEP_NUDGE = 20                           # px: the largest relative move a mouse step may send


def path_check(path, refs, input="keys", background=False):
    """Every usage error in a path JSON, found before anything is sent: names, groups, refines, keys.
    input="pad" (run PATH --input pad): every send must be pad:, wait: or #phase tokens.
    background=True (run --background): a step that sends anything but waits must be "focus": "blip"."""
    states, groups, refines = set(refs.get("states", {})), path.get("groups", {}), path.get("refines") or {}
    known = states | set(PSEUDO_STATES)

    def bad(msg):
        raise Abort(EXIT_USAGE, msg, kind="usage")
    for st in path["steps"]:
        sid = st.get("id")
        if st.get("focus") not in (None, "blip"):
            bad(f"step {sid}: \"focus\" can only be \"blip\"")
        if "press_on" in st:
            pon = expand(st["press_on"], groups)
            if not pon or not pon <= expand(st.get("expect", []), groups) or not pon <= states:
                bad(f"step {sid}: \"press_on\" must name screens with references, among the step's expect")
        if "press_when" in st:
            pw = st["press_when"]
            if not isinstance(pw, list) or not pw or any(n not in READY_CHECKS for n in pw):
                bad(f"step {sid}: \"press_when\" must be a list of ready checks among {sorted(READY_CHECKS)}")
            if not st.get("expect"):
                bad(f"step {sid}: \"press_when\" needs the step's \"expect\" screens")
        if background:
            sends = {o[0] for o in seq([st.get("send", "")], "keys" if st.get("input") == "mouse" else input)}
            sends -= {"wait", "phase"}
            if sends and st.get("focus") != "blip":
                bad(f"step {sid}: in background mode a step that sends anything must be \"focus\": \"blip\"")
    if background:                                   # a popup's dismissal would send outside a blip
        for rule in path.get("popups", []):
            if {o[0] for o in seq([rule.get("send", "")], input)} - {"wait", "phase"}:
                bad(f"popup {rule.get('state')!r}: in background mode a popup can't be dismissed by sending (no "
                    "blip); make it a stop screen")
    for g, members in groups.items():
        if g in known:
            bad(f"group {g!r} has the name of a state")
        for s in members:
            if s not in known:
                bad(f"group {g!r}: state {s!r} has no reference")
    for child, parent in refines.items():
        for s in (child, parent):
            if s not in states:
                bad(f"refines: state {s!r} has no reference")
        seen, p = {child}, parent
        while p:
            if p in seen:
                bad(f"refines: a cycle through {p!r}")
            seen.add(p)
            p = refines.get(p)
    for rule in path.get("popups", []):
        if rule.get("state") not in states:
            bad(f"popup state {rule.get('state')!r} has no reference")
        seq([rule.get("send", "")], input)
    for st in path["steps"]:
        if st.get("input") == "mouse":                      # a step that clicks (character select, notes §3.3)
            ops = seq([st.get("send", "")], "keys")
            other = sorted({o[0] for o in ops} - {"aclick", "apoint", "mouse", "wait", "phase"})
            if other:
                bad(f"step {st.get('id')}: an \"input\": \"mouse\" step takes only click:, point:, small mouse:, "
                    f"wait: and #phase tokens, not {other}")
            # a relative move only as a nudge (it wakes GRB's mouse mode): Windows accelerates relative moves
            # and doesn't confine them, so a big one could leave the window (notes §3.3)
            big = [o[1:3] for o in ops if o[0] == "mouse" and max(abs(o[1]), abs(o[2])) > MOUSE_STEP_NUDGE]
            if big:
                bad(f"step {st.get('id')}: a mouse step's relative moves must stay within {MOUSE_STEP_NUDGE} px, "
                    f"not {big}")
        elif st.get("input") is not None:
            bad(f"step {st.get('id')}: \"input\" can only be \"mouse\"")
        else:
            ops = seq([st.get("send", "")], input)          # fail on a typo before touching anything
        sends = {o[0] for o in ops} - {"wait", "phase"}
        pseudo = set(expand(st.get("expect", []), groups)) & set(PSEUDO_STATES)
        if sends and pseudo:
            bad(f"step {st.get('id')}: it sends something, so it can't expect {sorted(pseudo)}: a press or "
                f"click is gated on the screen being one the step knows")
        for s in st.get("expect", []) + st.get("until", []):
            if s not in known and s not in groups:
                bad(f"step {st.get('id')}: state {s!r} has no reference")
    # the numbers too: the run reads them after the pad is plugged, so a bad one must stop it here
    for where, st in [("the path", path)] + [(f"step {s.get('id')}", s) for s in path["steps"]]:
        for k, lo in (("settle_s", 0), ("timeout_s", 0), ("retries", 0), ("stable", 1), ("ready_tries", 1),
                      ("ready_wait_s", 0)):
            v = st.get(k)
            whole = k in ("retries", "stable", "ready_tries")
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < lo
                                  or (whole and v != int(v))):
                bad(f"{where}: {k} must be a {'whole ' if whole else ''}number >= {lo}, not {v!r}")


# Character select's busy marks (notes §3.4, probe B). Two looks of busy are on record: a cyan spinner ring on
# the operator's chest (2026-12-04: 268-308 px in SPINNER_BOX at 1584 wide, the model up or not) and, in the
# 04:28 record, no operator model at all (MODEL_BOX near black, a grey ring lower down, outside SPINNER_BOX).
# Loaded, every frame we have reads 0 ring px. "Lit" is luma > MODEL_LUMA, set from the modded install's
# first launch (2026-12-06, notes §3.4):
# - every busy frame with no model, vanilla and modded, reads a lit share of 0.0 (box max luma 5);
# - vanilla operators read 0.51-0.64 (the record, M3b, W, probe B);
# - the modded operator, in a dark outfit and mask, read only 0.25-0.31 at luma > 40 (the old floor of 0.30
#   called it busy), and 0.49 at luma > 12.
# Frames that read in between (0.03-0.07 in the record) are the title and a loading screen: the check only
# ever judges frames classified as character select. So ready = no ring AND the model up, on READY_HOLD looks
# in a row READY_HOLD_GAP_S apart. Not the card's popup: GRB's hover follows its own cursor, and probe B never
# saw the popup though the screen was ready.
SPINNER_BOX = (0.47, 0.44, 0.53, 0.56)          # fractions of the client area: x0, y0, x1, y1
MODEL_BOX, MODEL_LIT_MIN = (0.44, 0.12, 0.56, 0.40), 0.10    # her head and chest; share of pixels lit
MODEL_LUMA = 12                                 # lit = luma (0-255) above this; no model reads <= 5
READY_HOLD, READY_HOLD_GAP_S = 3, 0.15
# The gate's own check right before the button takes one look, not READY_HOLD, when the step's ready wait passed
# within READY_FRESH_S, and inside a blip: classify costs ~0.8 s a full-size frame (2026-12-04), so 3 looks in
# a blip overran its 3 s swallow window. The hold was already done, from behind, before the blip.
READY_FRESH_S = 5.0


def _box_planes(f, box):
    x0, y0 = int(box[0] * f.w), int(box[1] * f.h)
    w, h = max(1, int((box[2] - box[0]) * f.w)), max(1, int((box[3] - box[1]) * f.h))
    d = f.crop(x0, y0, w, h).data
    return d[0::4], d[1::4], d[2::4]                       # B, G, R


def charsel_busy(f):
    """None when character select looks loaded; else why not: spinner_px (the cyan ring's pixels in
    SPINNER_BOX) and/or model_lit (the share of lit pixels in MODEL_BOX, under MODEL_LIT_MIN: no model)."""
    b, g, r = _box_planes(f, SPINNER_BOX)
    ring = sum(1 for i in range(len(b)) if g[i] > 150 and b[i] > 150 and r[i] < 110)
    b, g, r = _box_planes(f, MODEL_BOX)
    lim = MODEL_LUMA * 1000
    lit = sum(1 for i in range(len(b)) if 299 * r[i] + 587 * g[i] + 114 * b[i] > lim) / max(1, len(b))
    why = {}
    if ring:
        why["spinner_px"] = ring
    if lit < MODEL_LIT_MIN:
        why["model_lit"] = round(lit, 3)
    return why or None


READY_CHECKS = {"charsel_loaded": charsel_busy}   # a step's "press_when" names: frame -> None (ready) or why not


def _not_ready(f, names):
    why = {}
    for n in names:
        w = READY_CHECKS[n](f)
        if w:
            why.update(w)
    return why or None


SEEN_MAX = 40                                   # screens a path run saves as it meets them (seen_NN_<state>.png)
SEEN_UNKNOWN_S = 10.0                           # and one more every this long while it stays unknown: one unknown
                                                # name hid 2.5 min of screens live (2026-12-04, notes §3.3)


def run_path(path, refs, grab, keys, out_dir=None, poll_s=0.4, log=None, alive=None):
    """Walk the steps; each confirms where it is, acts, and confirms where it got. Abort on doubt.
    `alive()` says whether the game window still exists; without it, "gone" never happens.
    With out_dir, the first frame of every screen met (each change of state, "unknown" included) is
    saved as seen_NN_<state>.png, up to SEEN_MAX: one run gathers the reference frames it lacks."""
    log = [] if log is None else log
    t_run = time.perf_counter()
    groups, refines = path.get("groups", {}), path.get("refines") or None
    popups = {rule["state"]: rule for rule in path.get("popups", [])}
    dismissed = {}
    GONE = {"state": "gone", "ambiguous": False, "scores": {}}
    seen = {"last": None, "n": 0}

    later = []                                          # frames kept during a blip: written once it's over

    def write(p, f):
        if keys.in_blip:                                # a PNG costs ~0.12 s: not inside the blip's 3 s
            later.append((p, f))
        else:
            png_write(p, f)

    def flush_later():
        while later:
            p, f = later.pop(0)
            png_write(p, f)

    def keep(f, tag):
        if out_dir and f is not None:
            p = os.path.join(out_dir, f"{len(log):02d}_{tag}.png")
            write(p, f)
            return p
        return None

    def arrived(c, targets):
        return c["state"] in targets and not c["ambiguous"] and c.get("stable", True)

    def frame_state(fast_ok=None):
        """A frame and what it shows. With fast_ok (a gate in a blip), classify first at half scale, the scale
        of the reference screens (~40 ms against ~165 ms, ~0.8 s under load), and keep that answer only when
        it is one of fast_ok and not ambiguous; else the full-size look (busy character select, say, which reads
        unknown at half scale)."""
        if alive is not None and not alive():
            return None, GONE
        keys.check_guard()                              # a takeover stops a long wait now, not at the next key
        try:
            f = grab()
        except OSError:
            if alive is not None and not alive():
                return None, GONE
            raise
        c = None
        if fast_ok:
            c = classify(f.downscale(2), refs, refines)
            if c["ambiguous"] or c["state"] not in fast_ok:
                c = None
        if c is None:
            c = classify(f, refs, refines)
        tag = c["state"] + ("-ambiguous" if c["ambiguous"] else "")
        now = time.perf_counter()
        if tag != seen["last"] or (c["state"] == "unknown" and now - seen.get("t", now) >= SEEN_UNKNOWN_S):
            seen["last"], seen["t"] = tag, now
            if out_dir and seen["n"] < SEEN_MAX:
                write(os.path.join(out_dir, f"seen_{seen['n']:02d}_{tag}.png"), f)
                seen["n"] += 1
        return f, c

    def look(targets, timeout, sid, need):
        end = time.perf_counter() + timeout
        last, run = None, 0
        while True:
            f, c = frame_state()
            st, rule = c["state"], popups.get(c["state"])
            if rule and st not in targets and not c["ambiguous"]:
                if rule.get("stop"):
                    log.append({"step": sid, "result": "stopped: stop screen", "state": st,
                                "why": rule.get("why"), "frame": keep(f, "stop")})
                    raise Abort(EXIT_NEG, f"step {sid}: {st!r} is a stop screen ({rule.get('why', 'a person decides')})",
                                kind="stop_screen", log=log)
                n = dismissed.get(st, 0)
                if n < int(rule.get("max", 3)):
                    t0 = time.perf_counter()
                    dismissed[st] = n + 1
                    keys.gate = gated({st}, sid)
                    try:
                        keys.run(parse_seq([rule.get("send", "")]))
                    finally:
                        keys.gate = None
                    log.append({"step": sid, "result": "popup dismissed", "state": st, "send": rule.get("send"),
                                "count": n + 1, "frame": keep(f, "popup")})
                    time.sleep(float(rule.get("wait_s", 1.0)))
                    end += time.perf_counter() - t0      # a popup does not eat the step's own time
                    last, run = None, 0
                    continue
            if st in targets and not c["ambiguous"]:
                run, last = (run + 1 if st == last else 1), st
                if run >= need:
                    return f, c
            else:
                last, run = None, 0
            if time.perf_counter() >= end:
                return f, (dict(c, stable=False) if st in targets else c)
            time.sleep(poll_s)

    clicks, tally, ready_at = {}, {}, {}

    def gated(states, sid, press_on=None, press_when=None, until=frozenset()):
        """A gate for the press about to go out: a fresh frame must still show one of `states`. Before a
        mouse button, that frame is kept as <n>_<step>_click<k>.png: what each click attempt saw (the
        done run's first click at character select did nothing, and no frame showed why). With press_when
        (a step's "press_when"), the press needs those ready checks to pass on READY_HOLD looks in a row,
        this frame first: a frame still on the step's screen but not ready (character select's spinner, or
        no operator model yet) is not_ready, and nothing is pressed; the step tries again (its
        "ready_tries"). With press_on, the press needs one of those screens instead (the same not_ready).
        A frame already on one of `until` (the step's own goal, not one of `states`) is arrival: kind
        arrived, nothing pressed, and the step goes on to look for it (a first click that already loaded).
        The press_when hold is one look when the ready wait passed within READY_FRESH_S, or in a blip."""
        sent = {"n": 0}                               # presses of this try that already went past the gate

        def arrived_now(c):
            return bool(until) and not c["ambiguous"] and c["state"] in until and c["state"] not in states

        def gate(report):
            check(report)
            sent["n"] += 1

        # what a half-scale look may decide, in a blip: the step's screens and goals, never unknown or gone (busy
        # character select reads unknown at half scale)
        fast = ((set(states) | set(until)) - set(PSEUDO_STATES)) or None

        def check(report):
            f, c = frame_state(fast if keys.in_blip else None)
            what = '+'.join(report.get('buttons', []))
            if any(b in Keys.BUTTONS for b in report.get("buttons", [])):
                clicks[sid] = clicks.get(sid, 0) + 1
                keep(f, f"{sid}_click{clicks[sid]}")
            if arrived_now(c):
                raise Abort(EXIT_NEG, f"step {sid}: already {c['state']!r} before {what} went out: nothing pressed",
                            kind="arrived", state=c["state"])
            if press_when and not c["ambiguous"] and c["state"] in states:
                fresh = keys.in_blip or time.perf_counter() - ready_at.get(sid, float("-inf")) < READY_FRESH_S
                hold = 1 if fresh else READY_HOLD
                why, n = _not_ready(f, press_when), 1
                while why is None and n < hold:                # held, not one lucky frame
                    time.sleep(READY_HOLD_GAP_S)
                    f2, c2 = frame_state(fast if keys.in_blip else None)
                    if c2["ambiguous"] or c2["state"] not in states:
                        f, c = f2, c2                            # the screen changed: arrival, or stopped below
                        break
                    why, n = _not_ready(f2, press_when), n + 1
                if arrived_now(c):
                    raise Abort(EXIT_NEG, f"step {sid}: already {c['state']!r} before {what} went out: nothing "
                                "pressed", kind="arrived", state=c["state"])
                if why is not None:
                    raise Abort(EXIT_NEG, f"step {sid}: {c['state']!r} isn't ready for {what} ({why}): nothing "
                                "pressed", kind="not_ready", why=why)
                if n >= READY_HOLD:
                    ready_at[sid] = time.perf_counter()
            if press_on and not c["ambiguous"] and c["state"] in press_on:
                return
            if press_on and not c["ambiguous"] and c["state"] in states:
                raise Abort(EXIT_NEG, f"step {sid}: {c['state']!r} isn't ready for "
                            f"{'+'.join(report.get('buttons', []))} (it waits for {sorted(press_on)}): nothing "
                            "pressed", kind="not_ready")
            if c["state"] not in states or c["ambiguous"]:
                if sent["n"]:                         # after one of this try's presses: its doing (a fade
                    raise Abort(EXIT_NEG, f"step {sid}: the screen moved on ({c['state']!r}) after an earlier "
                                "press: nothing more pressed", kind="moved_on", state=c["state"])   # after a load)
                log.append({"step": sid, "result": "stopped: the screen changed before the press",
                            "state": c["state"], "ambiguous": c["ambiguous"], "expected": sorted(states),
                            "press": report.get("buttons"), "frame": keep(f, "changed")})
                raise Abort(EXIT_NEG, f"step {sid}: the screen became {c['state']!r} before "
                            f"{'+'.join(report.get('buttons', []))} went out: nothing pressed",
                            kind="screen_changed", log=log)
        gate.reset = lambda: sent.update(n=0)
        return gate

    def wait_ready(states, until, names, wait_s, sid=None):
        """Looks only, nothing sent (a step's "press_when", before each try): READY_HOLD looks in a row on one
        of `states` with every check passing, within wait_s. Returns None when ready; {"arrived": state} when
        the screen got to one of `until` by itself; else why not (the last look's). A look that isn't on
        `states` (ambiguous, a transition) only restarts the count."""
        end, run, why = time.perf_counter() + wait_s, 0, None
        while True:
            f, c = frame_state()
            if not c["ambiguous"] and c["state"] in until and c["state"] not in states:
                return {"arrived": c["state"]}
            if c["ambiguous"] or c["state"] not in states:
                why = {"state": c["state"], "ambiguous": c["ambiguous"]}
            else:
                why = _not_ready(f, names)
            run = 0 if why else run + 1
            if run >= READY_HOLD:
                ready_at[sid] = time.perf_counter()          # the gate right after needs one look, not three
                return None
            if time.perf_counter() >= end and not run:      # a run in progress finishes (a look costs ~0.8 s)
                return why or {"looks": run}
            keys.sleep(READY_HOLD_GAP_S * 1000)

    def press(step, sid, ops, expect=(), until=()):
        """The step's send, once or more: with "press_when", each try first waits (looks only, nothing
        sent, no blip) up to "ready_wait_s" for the ready checks, and a try that isn't ready sends nothing;
        with "press_on", a not-ready screen is tried again after "ready_wait_s"; either way up to
        "ready_tries". With "focus": "blip" (background mode), each try is a blip, and a blip a touch aborted
        is tried again at the next gap in the maintainer's input (up to BLIP_TRIES)."""
        blip = step.get("focus") == "blip" and keys.background
        ready_tries, ready_wait = int(step.get("ready_tries", 1)), float(step.get("ready_wait_s", 2.0))
        when = step.get("press_when")
        t = tally.setdefault(sid, {"not_ready": 0, "blip_aborted": 0})      # totals over the step's attempts
        nr = ab = 0                                                          # this attempt's own budget
        while True:
            if when:
                why = wait_ready(expect, until, when, ready_wait, sid)
                if why is not None and "arrived" in why:
                    return                                   # it got there by itself: nothing to press
                if why is not None:
                    if nr + 1 < ready_tries:
                        nr += 1
                        t["not_ready"] += 1
                        continue
                    log.append({"step": sid, "result": "stopped: never ready", "tries": ready_tries, "why": why})
                    raise Abort(EXIT_NEG, f"step {sid}: the screen was never ready for the press in {ready_tries} "
                                f"tries ({why}): nothing pressed", kind="did_not_arrive", log=log)
            try:
                if getattr(keys.gate, "reset", None):
                    keys.gate.reset()                        # each try counts its own presses
                if blip:
                    keys.blip(lambda: keys.run(ops))
                else:
                    keys.run(ops)
                return
            except Abort as e:
                if e.kind in ("arrived", "moved_on"):        # already where it goes, or on its way: no more presses
                    k = "arrived_early" if e.kind == "arrived" else "moved_on"
                    t[k] = t.get(k, 0) + 1
                    return
                if e.kind == "not_ready" and nr + 1 < ready_tries:
                    nr += 1
                    t["not_ready"] += 1
                    if not when:                             # press_when waits with its looks instead
                        keys.sleep(ready_wait * 1000)
                    continue
                if e.kind == "blip_aborted" and ab + 1 < BLIP_TRIES:
                    ab += 1
                    t["blip_aborted"] += 1
                    t.setdefault("trips", []).append({k: e.extra.get(k) for k in ("why", "real") if e.extra.get(k)})
                    continue
                if e.kind == "not_ready":
                    log.append({"step": sid, "result": "stopped: never ready", "tries": ready_tries})
                    raise Abort(EXIT_NEG, f"step {sid}: the screen was never ready for the press in {ready_tries} "
                                "tries: nothing pressed", kind="did_not_arrive", log=log)
                raise

    def send(step, sid, until, expect):
        keys.gate = gated(expect, sid, expand(step.get("press_on", []), groups) or None, step.get("press_when"),
                          until - expect)
        try:
            press(step, sid, parse_seq([step.get("send", "")]), expect, until)
        except Abort as e:
            # A key that closes the game (a quit confirm) takes the focus with it: that is arrival.
            if e.kind != "focus_lost" or "gone" not in until or alive is None:
                raise
            end = time.perf_counter() + 3.0
            while alive() and time.perf_counter() < end:
                time.sleep(0.1)
            if alive():
                raise
            log.append({"step": sid, "result": "window closed during the key"})
        finally:
            keys.gate = None
            flush_later()                               # the frames a blip kept, now that it's over

    for i, step in enumerate(path["steps"]):
        sid = step.get("id", f"step{i}")
        expect, until = expand(step.get("expect", []), groups), expand(step.get("until", []), groups)
        need = max(1, int(step.get("stable", path.get("stable", 1))))
        f, c = look(expect | until, step.get("settle_s", 6), sid, need)
        if arrived(c, until) and c["state"] not in expect:
            log.append({"step": sid, "result": "already there", "state": c["state"]})
            continue
        if not arrived(c, expect):
            log.append({"step": sid, "result": "stopped: not where expected", "state": c["state"],
                        "ambiguous": c["ambiguous"], "expected": sorted(expect), "scores": c["scores"],
                        "frame": keep(f, "unexpected")})
            raise Abort(EXIT_NEG, f"step {sid}: screen is {c['state']!r}, expected {sorted(expect)}",
                        kind="unknown_screen", log=log)
        tries, c2, sent = 1 + int(step.get("retries", 0)), c, []      # sent: each send's start, s into the run
        for attempt in range(tries):
            if attempt and not arrived(c2, expect):
                # Press again only from a screen the step expects: a toggle key (Esc) pressed blind
                # from somewhere else undoes what the last press did.
                log.append({"step": sid, "result": "stopped: drifted", "state": c2["state"],
                            "expected": sorted(expect | until), "scores": c2["scores"], "attempts": attempt,
                            "sent_s": sent, "frame": keep(f, "drifted")})
                raise Abort(EXIT_NEG, f"step {sid}: screen is {c2['state']!r}, not one to press again from",
                            kind="did_not_arrive", log=log)
            sent.append(round(time.perf_counter() - t_run, 1))
            send(step, sid, until, expect)
            if not until:
                break
            f, c2 = look(until, step.get("timeout_s", 15), sid, need)
            if arrived(c2, until):
                break
        if until and not arrived(c2, until):
            log.append({"step": sid, "result": "stopped: did not arrive", "state": c2["state"],
                        "expected": sorted(until), "scores": c2["scores"], "attempts": len(sent), "sent_s": sent,
                        "frame": keep(f, "stuck")})
            raise Abort(EXIT_NEG, f"step {sid}: still {c2['state']!r} after the action", kind="did_not_arrive",
                        log=log)
        log.append({"step": sid, "result": "ok", "from": c["state"], "to": c2["state"] if until else None,
                    "attempts": attempt + 1, "sent_s": sent, "at_s": round(time.perf_counter() - t_run, 1),
                    **({k: v for k, v in tally[sid].items() if v} if sid in tally else {}),
                    "frame": keep(f, sid)})
    return log


# --------------------------------------------------------------------------- hem metric
#
# Metric v2 (2026-12-03), hardened on synthetic stress bursts (stand/sprint/settle; shift, scale, light,
# colour temperature, kilt colours close to the trousers, grass, HUD, sway, partial ride-up, float).
#   colour    16 levels per channel (a 4096-bin LUT). The box model (sample vs bg box) only finds the kilt
#             once; the LUT is then rebuilt from the kilt it found against EVERYTHING else in the search
#             window (legs, torso, ground), so trouser-coloured bins stop counting as kilt.
#   light     a run is first located with a light-tolerant LUT (the same histograms re-binned under 15
#             channel gains), then a grid search picks the channel gain (brightness x colour temperature)
#             under which the strict LUT finds the most kilt inside that box and the least outside it.
#   mask      bytes.translate planes, no per-pixel Python; a 3x3 close then open on big-int byte planes.
#   kilt      the largest 8-connected stack of runs; a row is a kilt row when its widest run, clipped to
#             the kilt's columns, is at least half the waist width: legs, blades and HUD slivers are not.
#   register  per frame, the column centre and waist width come from the top quarter of the kilt rows.
#             The search window is the ROI widened by half its width each side, so a sideways shift is
#             re-centred instead of rejected.
#   measures  drop = (hem - top) / waist width: free of shift and camera distance. hem/top in ROI units,
#             with the tolerance widened by the measured scale change (assumes stable vertical framing, as
#             v1 did). Band coverage is registered on the kilt's top, in waist widths.
#   frames    position stats use settled frames: static phases whose hem-region frame-difference energy is
#             near the burst's calmest quarter (a sway that is still decaying does not widen the threshold).
#   occlusion what lies just under the hem is compared with what vanilla had there (legs). A raised hem
#             over something else is "indeterminate" (grass, a prop), never "rides_up".
# Thresholds are synthetic-calibrated first guesses: see meta/notes-harness-input.md.

HEM_METRIC = 2
HEM_BITS = 4
MOVING = ("sprint", "move", "walk", "run", "turn")      # kilt-motion's camera swing moves everything on screen
# Not static for the hem metric either: right after a walk or a sprint GRB's camera is still catching up (it pulls
# in and drops while she moves), so the kilt's place and size in the frame drift (live 2026-12-04 08:28: in `stop`
# and early `settle` the hem read anywhere from 0.42 to 0.98 of the ROI, against 0.55-0.58 in `stand`).
HEM_SKIP = ("stop", "settle")
_RUN = re.compile(rb"\x01+(?:\x00{1,3}\x01+)*")         # kilt runs in a mask row, bridging gaps of <= 3 samples
_GAINS = [(g * t, g, g / t) for g in (0.70, 0.76, 0.83, 0.91, 1.0, 1.1, 1.2, 1.31, 1.43) for t in (1.0, 1.15, 0.87)]
_AUG = [(g * t, g, g / t) for g in (0.72, 0.85, 1.0, 1.18, 1.38) for t in (1.0, 1.15, 0.87)]


def _bin(r, g, b):
    return ((r >> 5) << 6) | ((g >> 5) << 3) | (b >> 5)


def hist_boxes(frames, boxes, step=2, bits=3):
    sh, n = 8 - bits, 1 << bits
    h = [0.0] * (n ** 3)
    for f in frames:
        d, W = f.data, f.w
        for (x, y, w, hh) in boxes:
            for yy in range(y, y + hh, step):
                base = yy * W
                for xx in range(x, x + w, step):
                    k = (base + xx) * 4
                    h[((d[k + 2] >> sh) * n + (d[k + 1] >> sh)) * n + (d[k] >> sh)] += 1
    return h


def _blur(h, bits=3):
    n = 1 << bits
    out = [v * 0.5 for v in h]
    for i, v in enumerate(h):
        if not v:
            continue
        r, g, b = i // (n * n), (i // n) % n, i % n
        nb = [((r + dr) * n + g + dg) * n + b + db
              for dr, dg, db in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
              if 0 <= r + dr < n and 0 <= g + dg < n and 0 <= b + db < n]
        for j in nb:
            out[j] += v * 0.5 / len(nb)
    return out


def _model(hk, hb, bits):
    """LUT string: a bin is kilt when the kilt histogram has real mass there and dominates the other."""
    hk, hb = _blur(hk, bits), _blur(hb, bits)
    sk, sb = sum(hk) or 1.0, sum(hb) or 1.0
    floor = 1.0 / len(hk)
    out = []
    for i in range(len(hk)):
        pk, pb = hk[i] / sk, hb[i] / sb
        out.append("1" if pk > floor and pk / (pk + pb + 1e-12) > 0.6 else "0")
    return "".join(out)


def color_model(frames, sample_boxes, bg_boxes, bits=3):
    return _model(hist_boxes(frames, sample_boxes, bits=bits), hist_boxes(frames, bg_boxes, bits=bits), bits)


def _lut(lut):
    """The kilt LUT as ints, from the baseline's '0'/'1' string or a list."""
    return [int(c) for c in lut] if isinstance(lut, str) else lut


def _q(vals, p):
    v = sorted(vals)
    if not v:
        return None
    i = (len(v) - 1) * p
    lo = int(i)
    return v[lo] + (v[min(lo + 1, len(v) - 1)] - v[lo]) * (i - lo)


def _stats(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    return {"median": round(_q(vals, 0.5), 4), "p10": round(_q(vals, 0.1), 4),
            "p90": round(_q(vals, 0.9), 4), "n": len(vals)}


def _augment(h, bits, gains=_AUG):
    """A histogram as it would look under other light: every bin re-binned under each channel gain."""
    n = 1 << bits
    out = [0.0] * len(h)
    for i, v in enumerate(h):
        if v:
            r, g, b = i // (n * n) + 0.5, (i // n) % n + 0.5, i % n + 0.5
            for gr, gg, gb in gains:
                out[(min(n - 1, int(r * gr)) * n + min(n - 1, int(g * gg))) * n + min(n - 1, int(b * gb))] += v
    return out


def _tables(bits, gain=(1.0, 1.0, 1.0)):
    """bytes.translate tables (r, g, b): channel value -> its bin after a gain."""
    sh = 8 - bits
    return tuple(bytes(min(255, int(v * k + 0.5)) >> sh for v in range(256)) for k in gain)


_PLANES = {}


def _planes(lut):
    """A LUT compiled for bytes.translate: for each red bin in use, a 256-entry table over the (g, b) byte."""
    key = lut if isinstance(lut, str) else "".join(map(str, lut))
    if key not in _PLANES:
        bits = {512: 3, 4096: 4}[len(key)]
        n = 1 << bits
        rs = []
        for r in range(n):
            t = bytes(1 if key[r * n * n + gb] == "1" else 0 for gb in range(n * n)) + bytes(256 - n * n)
            if 1 in t:
                eq = bytearray(256)
                eq[r] = 1
                rs.append((bytes(eq), t))
        _PLANES[key] = {"bits": bits, "rs": rs}
    return _PLANES[key]


def _window(roi, fw, fh, step, widen=0.5):
    """The search window: the ROI widened by `widen` x its width each side, clipped to the frame."""
    x, y, w, h = roi
    x0, x1 = max(0, x - int(w * widen)), min(fw, x + w + int(w * widen))
    return (x0, y, ((x1 - x0) // step) * step, min(h, fh - y))


def _sample(f, win, step):
    """The window's pixels every `step`: (B, G, R) byte strings, row-major."""
    x, y, w, h = win
    d, W = f.data, f.w
    buf = b"".join(d[(yy * W + x) * 4:(yy * W + x + w) * 4] for yy in range(y, y + h, step))
    s = 4 * step
    return buf[0::s], buf[1::s], buf[2::s]


def _mask(B, G, R, planes, tabs):
    """Kilt mask as an int holding one byte (0/1) per sample, big-endian row-major; plus the bins."""
    n, bits = len(R), planes["bits"]
    Rb, Gb, Bb = R.translate(tabs[0]), G.translate(tabs[1]), B.translate(tabs[2])
    gb = ((int.from_bytes(Gb, "big") << bits) | int.from_bytes(Bb, "big")).to_bytes(n, "big")
    m = 0
    for eq, t in planes["rs"]:
        m |= int.from_bytes(Rb.translate(eq), "big") & int.from_bytes(gb.translate(t), "big")
    return m, Rb, gb


class _Grid:
    """3x3 (cross) morphology on a mask int with one byte per sample, by whole-plane shifts."""

    def __init__(self, nr, nc):
        self.nr, self.nc, self.n = nr, nc, nr * nc
        self.ones = int.from_bytes(b"\x01" * self.n, "big")
        self.nf = self.ones & ~int.from_bytes((b"\x01" + bytes(nc - 1)) * nr, "big")      # not first column
        self.nl = self.ones & ~int.from_bytes((bytes(nc - 1) + b"\x01") * nr, "big")      # not last column
        self.v = 8 * nc

    def _nb(self, m):
        return (m << 8) & self.nl, (m >> 8) & self.nf, (m << self.v) & self.ones, m >> self.v

    def erode(self, m):
        a, b, c, d = self._nb(m)
        return m & a & b & c & d

    def dilate(self, m):
        a, b, c, d = self._nb(m)
        return m | a | b | c | d

    def clean(self, m):
        """Close (fill check-pattern pin-holes), then open (drop speckle and one-sample lines)."""
        return self.dilate(self.erode(self.erode(self.dilate(m))))


def _main_run(ok, lens):
    """The vertical run of kilt rows (bridging gaps of <= 2 rows) with the largest summed width."""
    runs, cur = [], None
    for i, v in enumerate(ok):
        if v:
            if cur and i - cur[1] <= 3:
                cur[1] = i
            else:
                cur = [i, i]
                runs.append(cur)
    return max(runs, key=lambda r: sum(lens[r[0]:r[1] + 1])) if runs else None


def _measure(mb, nr, nc, prior=None):
    """The kilt in a cleaned mask: (r0, r1, cx, ww, spans, cut) in samples, or None.
    spans[r] = the row's widest kilt run clipped to the kilt's columns, kept only on kilt rows.
    The three largest connected stacks of runs are each fitted at three width thresholds; the most
    rectangle-like fit wins, weighted by `prior` = (cx, ww or None): where vanilla's kilt was."""
    rows = []
    for r in range(nr):
        seg = mb[r * nc:(r + 1) * nc]
        rows.append([(mo.start(), mo.end()) for mo in _RUN.finditer(seg) if mo.end() - mo.start() >= 2]
                    if 1 in seg else [])
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for r in range(nr):                       # 8-connected runs; a row gap of one is bridged
        for i, (s, e) in enumerate(rows[r]):
            parent[(r, i)] = (r, i)
            for rr in (r - 1, r - 2):
                if rr >= 0:
                    for j, (s2, e2) in enumerate(rows[rr]):
                        if s2 <= e and s <= e2:
                            a, b = find((r, i)), find((rr, j))
                            if a != b:
                                parent[a] = b
    if not parent:
        return None
    members = {}
    for (r, i) in parent:
        members.setdefault(find((r, i)), []).append((r, i))
    size = {k: sum(rows[r][i][1] - rows[r][i][0] for r, i in v) for k, v in members.items()}
    best, best_s = None, 0.0
    for root in sorted(size, key=size.get, reverse=True)[:3]:
        comp = [[] for _ in range(nr)]
        for (r, i) in members[root]:
            comp[r].append(rows[r][i])
        ws = [max(e - s for s, e in c) for c in comp if c]
        for t in sorted({_q(ws, 0.5), _q(ws, 0.75), _q(ws, 0.9)}):
            res = _fit(comp, nc, t)
            if not res:
                continue
            sc = res[6]
            if prior:                                # near where vanilla's kilt was, about as wide
                pcx, pww = prior
                sc /= 1 + (abs(res[2] - pcx) / (1.5 * (pww or res[3]))) ** 2
                if pww and not 0.6 <= res[3] / pww <= 1.6:
                    sc *= 0.25
            if sc > best_s:
                best, best_s = res, sc
    return best[:6] + (best_s,) if best else None


def _fit(comp, nc, t):
    """The kilt in one component for one width threshold: (r0, r1, cx, ww, spans, cut, score) or None.
    Legs (narrow rows) and a same-coloured background blob merged into some rows (wide rows) are cut
    away by robust edges; the score is the area of rows whose width is consistent with the kilt's."""
    widest = [max(c, key=lambda s: s[1] - s[0]) if c else None for c in comp]
    lens = [(w[1] - w[0]) if w else 0 for w in widest]
    rr = _main_run([v >= 0.5 * t for v in lens], lens)
    if rr is None:
        return None
    for _ in range(2):                        # register on robust edges, clip to the kilt's columns, again
        r0, r1 = rr
        sp = [widest[r] for r in range(r0, r1 + 1) if widest[r]]
        if not sp:
            return None
        left, right = _q([s for s, _e in sp], 0.75), _q([e for _s, e in sp], 0.25)
        if right - left < 2:
            return None
        cx, ww = (left + right) / 2, right - left
        lo, hi = int(left - 0.3 * ww), int(right + 0.3 * ww) + 1
        spans = []
        for c in comp:
            b = None
            for s, e in c:
                s2, e2 = max(s, lo), min(e, hi)
                if e2 > s2 and (b is None or e2 - s2 > b[1] - b[0]):
                    b = (s2, e2)
            spans.append(b)
        lens = [(b[1] - b[0]) if b else 0 for b in spans]
        rr = _main_run([v >= 0.5 * ww for v in lens], lens)
        if rr is None:
            return None
        widest = spans
    r0, r1 = rr
    spans = [b if (b and r0 <= r <= r1 and b[1] - b[0] >= 0.5 * ww) else None for r, b in enumerate(spans)]
    top = sorted(b[1] - b[0] for b in spans[r0:r0 + max(2, (r1 - r0 + 1) // 2)] if b)
    if top:                                   # width: trimmed mean over the upper half (sub-sample precise)
        k0 = int(len(top) * 0.1)
        k1 = max(k0 + 1, int(round(len(top) * 0.75)))
        ww = sum(top[k0:k1]) / (k1 - k0)
    good = sum(1 for b in spans if b and 0.6 * ww <= b[1] - b[0] <= 1.5 * ww)
    edge = sum(1 for b in spans if b and (b[0] == 0 or b[1] >= nc)) / (r1 - r0 + 1)
    return r0, r1, cx, ww, spans, edge, good * ww


def _below(Rb, gb, nc, nr, r1, cx, ww, bits):
    """3-bit colour histogram of the strip just under the hem, over the kilt's middle columns."""
    r_lo, r_hi = r1 + 1, min(nr, r1 + 1 + max(2, int(0.3 * ww)))
    c_lo, c_hi = max(0, int(cx - 0.5 * ww)), min(nc, int(cx + 0.5 * ww) + 1)
    if r_lo >= r_hi or c_lo >= c_hi:
        return None
    sh, m = bits - 3, (1 << bits) - 1
    h = {}
    for r in range(r_lo, r_hi):
        o = r * nc
        for rv, v in zip(Rb[o + c_lo:o + c_hi], gb[o + c_lo:o + c_hi]):
            k = ((rv >> sh) << 6) | (((v >> bits) >> sh) << 3) | ((v & m) >> sh)
            h[k] = h.get(k, 0) + 1
    return h


def _hsim(h, p):
    """Histogram intersection of a count dict with a normalised 512-list."""
    n = sum(h.values())
    return sum(min(c / n, p[k]) for k, c in h.items()) if n else None


def _energy(Ga, Gb, nc, r_lo, r_hi, c_lo, c_hi):
    """Mean absolute green difference between two frames' samples over a block."""
    s = n = 0
    for r in range(max(0, r_lo), r_hi):
        o = r * nc
        a, b = Ga[o + c_lo:o + c_hi], Gb[o + c_lo:o + c_hi]
        s += sum(map(abs, map(operator.sub, a, b)))
        n += len(a)
    return s / n if n else None


def _geometry(base, f, step=None):
    step = step or base["model"]["step"]
    win = _window(tuple(base["roi"]), f.w, f.h, step)
    return step, win, _Grid(len(range(win[1], win[1] + win[3], step)), win[2] // step)


def _prior(base, win, step):
    """Vanilla's kilt centre and width in this window's samples (None before calibration has them)."""
    p = base.get("prior")
    if not p:
        return None
    x, _y, w, _h = base["roi"]
    return (x + p["cx_rel"] * w - win[0]) / step - 0.5, p["w_rel"] * w / step


def _per_frame(frames, base, phases=None, gain=(1.0, 1.0, 1.0)):
    """Every frame: the kilt's measures, the strip under the hem, and the hem-region energy."""
    model, roi = base["model"], tuple(base["roi"])
    step, win, grid = _geometry(base, frames[0])
    nr, nc = grid.nr, grid.nc
    planes, tabs = _planes(model["lut"]), _tables(model["bits"], gain)
    prior = _prior(base, win, step)
    per, prev_g, reg = [], None, None
    for i, f in enumerate(frames):
        B, G, R = _sample(f, win, step)
        m, Rb, gb = _mask(B, G, R, planes, tabs)
        mb = grid.clean(m).to_bytes(grid.n, "big")
        a = {"phase": phases[i] if phases else None, "area": round(mb.count(1) / grid.n, 4)}
        k = _measure(mb, nr, nc, prior)
        if k:
            r0, r1, cx, ww, spans, edge = k[:6]
            wl = [sp[1] - sp[0] for sp in spans[r0:r1 + 1] if sp]
            q4 = max(1, len(wl) // 4)                # flare: a skirt is widest at its free edge
            a["flare"] = round((sum(wl[-q4:]) - sum(wl[:q4])) / q4 / ww, 4) if wl else None
            a.update(found=True, r0=r0, r1=r1, ww=ww, cut=round(edge, 3), lens=[(s[1] - s[0]) if s else 0 for s in spans],
                     top_rel=r0 * step / roi[3], hem_rel=(r1 * step + step - 1) / roi[3],
                     cx_rel=(win[0] + (cx + 0.5) * step - roi[0]) / roi[2], w_rel=ww * step / roi[2],
                     drop=(r1 - r0 + 1) / ww, hem_clip=r1 >= nr - 1, top_clip=r0 == 0,
                     below=_below(Rb, gb, nc, nr, r1, cx, ww, model["bits"]))
            reg = (r1 - int(0.3 * ww), min(nr, r1 + int(0.15 * ww) + 1),
                   max(0, int(cx - 0.9 * ww)), min(nc, int(cx + 0.9 * ww) + 1))
        if prev_g is not None and reg:
            e = _energy(prev_g, G, nc, *reg)
            if e is not None:
                a["e"] = round(e, 2)
        prev_g = G
        per.append(a)
    return per


def _summarise(per, base, gain=(1.0, 1.0, 1.0)):
    static = set(base["static_phases"]) if base.get("static_phases") else None
    st = [a for a in per if static is None or a["phase"] in static]
    es = [a["e"] for a in st if a.get("e") is not None]
    settled, unsettled = st, False
    if es:
        lim = 2 * _q(es, 0.25) + 1.5                 # near the calmest quarter of the static frames
        calm = [a for a in st if a.get("e") is None or a["e"] <= lim]
        if len(calm) >= max(3, 0.25 * len(st)):
            settled = calm
        else:
            unsettled = True
    found = [a for a in settled if a.get("found")]
    summ = {"frames": len(per), "static_frames": len(st), "settled_frames": len(settled), "unsettled": unsettled,
            "kilt_found": len(found), "gain": [round(g, 3) for g in gain]}
    for k in ("drop", "hem_rel", "top_rel", "cx_rel", "w_rel", "cut", "flare"):
        summ[k] = _stats([a[k] for a in found])
    summ["area"] = _stats([a["area"] for a in settled])
    summ["hem_clip"] = round(sum(1 for a in found if a["hem_clip"]) / len(found), 3) if found else None
    summ["top_clip"] = round(sum(1 for a in found if a["top_clip"]) / len(found), 3) if found else None
    bd = base.get("band_d")
    if bd:
        cov = []
        for a in found:
            lo = a["r0"] + int(bd[0] * a["ww"])
            hi = max(lo + 1, a["r0"] + int(bd[1] * a["ww"]))
            rows = [min(1.0, a["lens"][r] / a["ww"]) if r < len(a["lens"]) else 0.0 for r in range(lo, hi)]
            cov.append(sum(rows) / len(rows))
        summ["band_cov"] = _stats(cov)
    if base.get("below"):
        summ["below_sim"] = _stats([_hsim(a["below"], base["below"]) for a in found if a.get("below")])
    by_phase = {}
    for a in per:
        if a.get("e") is not None:
            by_phase.setdefault(a["phase"] or "all", []).append(a["e"])
    summ["energy"] = {k: _stats(v) for k, v in by_phase.items()}
    se = by_phase.get("settle") or []
    if len(se) >= 6:                                # vanilla: well under 1 (the sway dies out)
        t = len(se) // 3
        first = sum(se[:t]) / t
        summ["settle_decay"] = round(sum(se[-t:]) / t / first, 3) if first else None
    return summ


def hem_stats(frames, base, phases=None, gain=(1.0, 1.0, 1.0)):
    """Per-frame analysis plus the summary the verdict reads. `base` carries the model and the ROI."""
    per = _per_frame(frames, base, phases, gain)
    return per, _summarise(per, base, gain)


def hem_calibrate(frames, phases=None, roi=None, sample=None, bg=None, static=None, step=2, bits=HEM_BITS):
    """A vanilla burst -> the baseline: the refined colour model, the band, what lies under the hem, stats."""
    if static is None and phases and any(phases):
        static = {p for p in phases if p and p not in MOVING and p not in HEM_SKIP}
    x, y, w, h = roi
    bg = bg or [(x, y + int(0.85 * h), w, h - int(0.85 * h))]
    ph = phases or [None] * len(frames)
    cal = [f for f, p in zip(frames, ph) if not static or p in static][:8] or frames[:8]
    base = {"metric": HEM_METRIC, "roi": list(roi), "static_phases": sorted(static) if static else None,
            "model": {"bits": bits, "step": step, "lut": color_model(cal, sample, bg, bits)}}
    step_, win, grid = _geometry(base, frames[0])
    planes, one = _planes(base["model"]["lut"]), _tables(bits)
    hk, hb, got = [0.0] * (1 << 3 * bits), [0.0] * (1 << 3 * bits), 0
    sx, _sy, sw, _sh = sample[0]                     # the sample box sits on the kilt: its centre is the prior
    prior, pos = ((sx + sw / 2 - win[0]) / step - 0.5, None), []
    for f in cal:                                    # refine: the kilt it found vs everything else in the window
        B, G, R = _sample(f, win, step)
        m, Rb, gb = _mask(B, G, R, planes, one)
        m = grid.clean(m)
        k = _measure(m.to_bytes(grid.n, "big"), grid.nr, grid.nc, prior)
        if not k:
            continue
        got += 1
        pos.append(((win[0] + (k[2] + 0.5) * step - x) / w, k[3] * step / w))
        region = bytearray(grid.n)
        for r, sp in enumerate(k[4]):
            if sp:
                region[r * grid.nc + sp[0]:r * grid.nc + sp[1]] = b"\x01" * (sp[1] - sp[0])
        reg = int.from_bytes(region, "big")
        inner = (grid.erode(reg) & m).to_bytes(grid.n, "big")
        outer = grid.dilate(grid.dilate(reg)).to_bytes(grid.n, "big")
        for rv, v, i_, o_ in zip(Rb, gb, inner, outer):
            if i_:
                hk[(rv << 2 * bits) | v] += 1
            elif not o_:
                hb[(rv << 2 * bits) | v] += 1
    if not got:
        raise Abort(EXIT_NEG, "no kilt found with this sample box / ROI", kind="indeterminate")
    base["model"]["lut"] = _model(hk, hb, bits)
    base["model"]["tol"] = _model(_augment(hk, bits), _augment(hb, bits), bits)
    base["prior"] = {"cx_rel": round(_q([p[0] for p in pos], 0.5), 4), "w_rel": round(_q([p[1] for p in pos], 0.5), 4)}
    per = _per_frame(frames, base, phases)
    s0 = _summarise(per, base)
    if not s0["drop"]:
        raise Abort(EXIT_NEG, "the refined colour model lost the kilt", kind="indeterminate", stats=s0)
    base["prior"] = {"cx_rel": s0["cx_rel"]["median"], "w_rel": s0["w_rel"]["median"]}
    kb, kg, kr = _kilt_pixels(base, frames, phases)
    base["model"]["kilt_ref"] = {str(k): round(v, 5) for k, v in _kilt_hist(kb, kg, kr, bits, (1.0, 1.0, 1.0)).items()}
    D = s0["drop"]["median"]
    base["band_d"] = [round(0.7 * D, 4), round(0.97 * D, 4)]
    acc = [0.0] * 512
    for a in per:
        if a.get("found") and a.get("below") and (not static or a["phase"] in static):
            n = sum(a["below"].values())
            for kk, c in a["below"].items():
                acc[kk] += c / n
    s = sum(acc)
    base["below"] = [round(v / s, 5) for v in acc] if s else None
    base["stats"] = _summarise(per, base)
    return base


def _kilt_pixels(base, frames, phases=None, n=6):
    """Raw (B, G, R) samples of the kilt as the light-tolerant LUT finds it, over a few static frames.
    Calibration and judge collect them the same way, so their colour histograms compare like with like."""
    from itertools import compress
    model, roi = base["model"], tuple(base["roi"])
    static = set(base["static_phases"]) if base.get("static_phases") else None
    pick = [f for f, p in zip(frames, phases or [None] * len(frames)) if static is None or p in static] or frames
    pick = pick[::max(1, len(pick) // n)][:n]
    step = model["step"] * 2
    win = _window(roi, frames[0].w, frames[0].h, step)
    grid = _Grid(len(range(win[1], win[1] + win[3], step)), win[2] // step)
    tol, one = _planes(model["tol"]), _tables(model["bits"])
    prior = _prior(base, win, step)
    out = [bytearray(), bytearray(), bytearray()]
    for f in pick:
        B, G, R = _sample(f, win, step)
        m = grid.clean(_mask(B, G, R, tol, one)[0])
        k = _measure(m.to_bytes(grid.n, "big"), grid.nr, grid.nc, prior)
        if not k:
            continue
        region = bytearray(grid.n)
        for r, sp in enumerate(k[4]):
            if sp:
                region[r * grid.nc + sp[0]:r * grid.nc + sp[1]] = b"\x01" * (sp[1] - sp[0])
        sel = (int.from_bytes(region, "big") & m).to_bytes(grid.n, "big")
        for o, ch in zip(out, (B, G, R)):
            o += bytes(compress(ch, sel))
    return bytes(out[0]), bytes(out[1]), bytes(out[2])


def _kilt_hist(B, G, R, bits, gain):
    from collections import Counter
    tr, tg, tb = _tables(bits, gain)
    n = len(R)
    return {(r << 2 * bits) | (g << bits) | b: c / n
            for (r, g, b), c in Counter(zip(R.translate(tr), G.translate(tg), B.translate(tb))).items()}


def _find_gain(base, frames, phases=None):
    """The channel gain (brightness x colour temperature) that undoes a lighting change. Hypotheses: the five
    gains under which this run's kilt pixels (as the light-tolerant LUT finds them) best match vanilla's kilt
    colours. Verdict: how kilt-like (rectangular, where vanilla's was, about as wide) the strict LUT's kilt is
    under each, on three static frames at half resolution. Gain 1 unless another is clearly better."""
    model, one = base["model"], (1.0, 1.0, 1.0)
    if not model.get("kilt_ref"):
        return one, None
    B, G, R = _kilt_pixels(base, frames, phases)
    cands, sims = [one], {}
    if len(R) >= 30:
        ref = {int(k): v for k, v in model["kilt_ref"].items()}
        for gain in _GAINS:
            sims[gain] = round(sum(min(p, ref.get(k, 0.0))
                                   for k, p in _kilt_hist(B, G, R, model["bits"], gain).items()), 3)
        # only gains the kilt's own colours argue for: searching every gain lets a recoloured background
        # pass for a kilt when the kilt is gone (no kilt, cut by the frame edge)
        cands += [g for g in sorted(sims, key=sims.get, reverse=True)[:5] if g != one and sims[g] > sims[one] + 0.03]
    static = set(base["static_phases"]) if base.get("static_phases") else None
    pick = [f for f, p in zip(frames, phases or [None] * len(frames)) if static is None or p in static] or frames
    pick = pick[::max(1, len(pick) // 3)][:3]
    step, win, grid = _geometry(base, frames[0], model["step"] * 2)
    prior, planes = _prior(base, win, step), _planes(model["lut"])
    samples = [_sample(f, win, step) for f in pick]
    fit = {}
    for gain in cands:
        tabs, s = _tables(model["bits"], gain), 0.0
        for Bs, Gs, Rs in samples:
            k = _measure(grid.clean(_mask(Bs, Gs, Rs, planes, tabs)[0]).to_bytes(grid.n, "big"),
                         grid.nr, grid.nc, prior)
            if k and (not prior or abs(k[2] - prior[0]) <= prior[1]):     # a kilt where vanilla's was
                s += k[6]
        fit[gain] = s
    best = max(cands, key=lambda g: (fit[g], sims.get(g, 0.0)))
    if fit[best] <= 1.05 * fit[one]:                 # no clear gain: keep the light as is
        best = one
    return best, {"fit": round(fit[best], 1), "fit_at_1": round(fit[one], 1), "sim": sims.get(best),
                  "pixels": len(R)}


def hem_judge(base, frames, phases=None):
    """A run against the baseline: (verdict, detail, summary, per-frame)."""
    if base.get("metric") != HEM_METRIC:
        raise Abort(EXIT_USAGE, "baseline from an older hem metric: recalibrate on the vanilla burst", kind="usage")
    gain, info = _find_gain(base, frames, phases)
    per, summ = hem_stats(frames, base, phases, gain)
    verdict, detail = hem_verdict(summ, base)
    if info:
        detail["gain_search"] = info
    return verdict, detail, summ, per


def hem_verdict(run, base):
    """Compare a run's summary with the vanilla baseline's. Thresholds: first guesses, see the notes."""
    bs = base["stats"]
    d = {"gain": run.get("gain"), "settled_frames": run["settled_frames"], "unsettled": run["unsettled"],
         "settle_decay": run.get("settle_decay"), "vanilla_settle_decay": bs.get("settle_decay")}
    if not run["drop"] or run["kilt_found"] < max(3, 0.5 * run["settled_frames"]):
        return "indeterminate", dict(d, why="kilt not found in most settled frames (ROI, occlusion, colour model?)")
    if run["cut"]["median"] > 0.2:
        return "indeterminate", dict(d, why="kilt cut by the frame or search-window edge (character off-centre)")
    if run["hem_clip"] > 0.5:
        return "indeterminate", dict(d, why="hem at the ROI's bottom edge: extend the ROI downwards")
    s = run["w_rel"]["median"] / bs["w_rel"]["median"]
    d["scale"] = round(s, 3)
    if not 0.7 <= s <= 1.45:
        return "indeterminate", dict(d, why=f"kilt {s:.2f}x vanilla's width: camera distance differs too much")
    D0 = bs["drop"]["median"]
    t_drop = max(0.05, 2.5 * max(0.005, (bs["drop"]["p90"] - bs["drop"]["p10"]) / 2 / D0))
    dchg = run["drop"]["median"] / D0 - 1
    t_abs = max(0.04, 2.5 * max(0.005, (bs["hem_rel"]["p90"] - bs["hem_rel"]["p10"]) / 2)) \
        + abs(s - 1) * bs["hem_rel"]["median"]
    rise = bs["hem_rel"]["median"] - run["hem_rel"]["median"]
    band = None
    if run.get("band_cov") and bs.get("band_cov") and bs["band_cov"]["median"] > 0:
        band = run["band_cov"]["median"] / bs["band_cov"]["median"]
    m = {"drop": (-dchg - t_drop) / t_drop, "abs": (rise - t_abs) / t_abs}
    if band is not None:
        m["band"] = (0.5 - band) / 0.5
    below = run.get("below_sim", {}) and run["below_sim"]["median"]
    below0 = bs.get("below_sim", {}) and bs["below_sim"]["median"]
    top_rise = bs["top_rel"]["median"] - run["top_rel"]["median"]
    f0 = bs["flare"]["median"] if bs.get("flare") else None
    f1 = run["flare"]["median"] if run.get("flare") else None
    d.update(drop_change=round(dchg, 4), drop_threshold=round(t_drop, 4), rise=round(rise, 4),
             top_rise=round(top_rise, 4), threshold=round(t_abs, 4),
             band_ratio=None if band is None else round(band, 3), cx_shift=round(run["cx_rel"]["median"]
                                                                              - bs["cx_rel"]["median"], 4),
             below_sim=below, vanilla_below_sim=below0, flare=f1, vanilla_flare=f0,
             margins={k: round(v, 3) for k, v in m.items()})
    # the whole kilt moved, length and top together: a camera pitch/height change, or a full float (same length,
    # flipped). Only the shape tells them apart: a skirt is widest at its free edge, so a flip moves the widest
    # part to the top. Without that cue the frames cannot decide.
    moved = (m["drop"] <= 0 and (band is None or band >= 0.7) and run["top_clip"] <= 0.5
             and abs(top_rise - rise) <= max(0.25 * abs(rise), 0.5 * t_abs))
    flipped = f0 is not None and f1 is not None and f0 > 0.05 and f1 < f0 - 0.1
    if any(v > 0 for v in m.values()):
        if below is not None and below0 and below < 0.6 * below0:
            return "indeterminate", dict(d, why="the hem looks raised, but what is under it is not what vanilla "
                                                "had there (legs): an occluder (grass, a prop)?")
        if moved and not flipped:
            return "unclear", dict(d, why="the whole kilt sits higher with vanilla's length and shape: camera "
                                          "pitch/height? (a full float without a flare cue looks the same)")
        return "rides_up", d
    # No `hangs` without the kilt's top seen inside the ROI. With the top on the ROI's top edge where vanilla's
    # was inside it, the mask may hold the torso or the pack (the same coyote brown as the kilt), and a
    # vanilla-like drop from that proves nothing (live 2026-12-04 08:08: the camera pulled in, the kilt half out of
    # view, and the torso read as a hanging kilt). A rides_up above stays allowed: a float pushes cloth upwards.
    if run["top_clip"] > 0.5 or run["top_rel"]["median"] <= 0.03 < bs["top_rel"]["median"]:
        return "indeterminate", dict(d, why="the kilt's top is at the ROI's top edge (vanilla's was inside it): the "
                                            "torso or pack may be in the mask; check the framing and the ROI")
    if dchg > t_drop:
        return "unclear", dict(d, why="kilt longer than vanilla's (legs or ground in the mask?)")
    if rise < -t_abs:
        if moved and not flipped:
            return "hangs", dict(d, why="the whole kilt sits lower with vanilla's length and shape: camera "
                                        "pitch/height (gravity can't make it hang lower)")
        return "unclear", dict(d, why="hem lower than vanilla's")
    if band is None or band >= 0.7:
        return "hangs", d
    return "unclear", d


def load_burst(d):
    meta_p = os.path.join(d, "frames.json")
    meta = json.load(open(meta_p, encoding="utf-8")) if os.path.exists(meta_p) else None
    if meta:
        files = [os.path.join(d, fr["file"]) for fr in meta["frames"]]
        phases = [fr.get("phase") for fr in meta["frames"]]
    else:
        files = sorted(os.path.join(d, n) for n in os.listdir(d) if n.lower().endswith(".png"))
        phases = None
    return files, phases, meta


def mask_png(path, f, base, gain=(1.0, 1.0, 1.0)):
    """A debug picture: cleaned kilt-mask samples in magenta, the ROI in yellow, the search window in cyan."""
    step, win, grid = _geometry(base, f)
    B, G, R = _sample(f, win, step)
    mb = grid.clean(_mask(B, G, R, _planes(base["model"]["lut"]), _tables(base["model"]["bits"], gain))[0]) \
        .to_bytes(grid.n, "big")
    d = bytearray(f.data)
    for r in range(grid.nr):
        for c in range(grid.nc):
            if mb[r * grid.nc + c]:
                for yy in range(win[1] + r * step, min(f.h, win[1] + (r + 1) * step)):
                    k = (yy * f.w + win[0] + c * step) * 4
                    d[k:k + 4 * step] = b"\xff\x00\xff\xff" * step
    for (x, y, w, h), col in ((tuple(base["roi"]), b"\x00\xff\xff"), (win, b"\xff\xff\x00")):
        for yy in range(y, min(f.h, y + h)):
            for xx in (x, x + w - 1):
                d[(yy * f.w + xx) * 4:(yy * f.w + xx) * 4 + 3] = col
        for xx in range(x, x + w):
            for yy in (y, min(f.h, y + h) - 1):
                d[(yy * f.w + xx) * 4:(yy * f.w + xx) * 4 + 3] = col
    png_write(path, Frame(f.w, f.h, bytes(d)))


# --------------------------------------------------------------------------- burst capture

def burst(grabber, n, interval_ms, ops=None, target=None, dry=False, spill_dir=None, scale=1, guard=None,
          deadline_s=None, input_log=None, pad=None, keep_guard=False, gate=None):
    """Capture n frames on a fixed clock; optionally drive input on a side thread meanwhile.

    The input thread is the only one that presses, and it lets go itself before it ends. If the
    capture loop fails (a grab error, MemoryError, Ctrl+C) the input is halted at once instead of
    running on blind; the guard stays armed until the input thread is done; and a thread that
    outlives the burst is halted, never raced.

    The input log opens with an `anchor` (time.time() read beside t0, so log and frame times map to
    wall-clock epoch seconds) and closes with an `end` mark when the sequence finishes or aborts;
    phase_spans() turns it into wall-clock phases. Pass a list as `input_log` to keep the log even
    when the capture loop raises. `pad`: a plugged grb_drive_pad.Pad for the sequence's pad: tokens
    (the caller plugs it, puts its slot in guard.own_pads, and closes it). keep_guard: leave the guard
    armed afterwards, for a caller that runs several bursts under one guard (and stops it itself).
    gate(frame): called with the newest captured frame (at most GATE_AGE_S old) right before any pad
    button goes down; it raises Abort to stop the press (prepare: the HUD minimap must be there)."""
    frames, err = [], {}
    keys = th = None
    newest = {}
    if ops:
        if guard is None and not dry:
            guard = Guard()
            if not guard.start():
                guard.stop()
                raise Abort(EXIT_INTERNAL, "could not install the real-input guard hooks", kind="guard_failed")
        keys = Keys(target["hwnd"], guard, dry, deadline_s)
        keys.pad = pad
        if input_log is not None:
            keys.log = input_log
        if gate is not None:
            def gate_newest(report):
                f, at = newest.get("f"), newest.get("at", 0.0)
                if f is None or time.perf_counter() - at > GATE_AGE_S:
                    raise Abort(EXIT_NEG, f"no frame from the last {GATE_AGE_S} s to check the screen before "
                                f"pressing {'+'.join(report.get('buttons', []))}: nothing pressed", kind="stale_frame")
                gate(f)
            keys.gate = gate_newest

        def work():
            try:
                keys.run(ops)
            except Abort as e:                   # its details too: for real_input, the guard's events
                err.update(code=e.code, reason=e.reason, kind=e.kind,
                           extra={k: v for k, v in e.extra.items() if k != "log"})
            except BaseException as e:  # noqa: BLE001 - reported in the JSON
                err.update(code=EXIT_INTERNAL, reason=repr(e), kind="internal")
            finally:
                keys.note("end", aborted=err.get("kind"))       # the last phase ends here, abort or not
                keys.release_all(final=True)
        th = threading.Thread(target=work, daemon=True)
    t0 = time.perf_counter()
    e0 = time.time()                                             # the wall-clock anchor, read beside t0
    if keys:
        keys.t0 = t0
        keys.log.append({"t_ms": 0.0, "what": "anchor", "epoch": round(e0, 6)})
        th.start()
    held = 0
    prev_sig = None
    try:
        for i in range(n):
            wait = t0 + i * interval_ms / 1000.0 - time.perf_counter()
            if wait > 0:
                time.sleep(wait)
            if err:
                break
            f = grabber.grab()
            if scale > 1:
                f = f.downscale(scale)
            f.t = f.t - t0
            newest["f"], newest["at"] = f, time.perf_counter()
            s = f.sig()
            f.dup = f.dup or (s == prev_sig)
            prev_sig = s
            if spill_dir and held + len(f.data) > FRAME_BUDGET:
                # raw bytes now, PNG after the burst: encoding holds the GIL, which the guard's hook
                # callbacks and the input thread's check -> SendInput both wait on
                p = os.path.join(spill_dir, f"{i:04d}.bgra.tmp")
                with open(p, "wb") as fh:
                    fh.write(f.data)
                frames.append(Frame(f.w, f.h, b"", f.t, f.dup, spill=p))
            else:
                held += len(f.data)
                frames.append(f)
    except BaseException as e:
        if keys:
            keys.halt(EXIT_NEG, f"capture stopped mid-burst: {e!r}", "capture_failed")
        raise
    finally:
        if keys:
            th.join(30)
            if th.is_alive():
                keys.halt(EXIT_NEG, "the input sequence outlasted the burst by 30 s", "deadline")
                th.join(5)
            keys.release_all(final=True)          # under the lock; a no-op if the thread already let go
        if guard and not keep_guard:
            guard.stop()
    return frames, (keys.log if keys else []), err, (guard.real[:5] if guard else [])


GATE_AGE_S = 0.35                    # a gate's frame is at most this old (frames come every --interval-ms)


def _abort_from(err, real=None):
    """burst()'s input error as an Abort that keeps its details (cmd_run puts them in run.json as
    abort_detail). `real`, the guard's own record of the first real events, fills in when the error carries
    none (live 2026-12-04 10:35: prepare's real_input reached run.json with no events at all)."""
    extra = dict(err.get("extra") or {})
    if real and not extra.get("real"):
        extra["real"] = real
    return Abort(err.get("code", EXIT_NEG), err.get("reason", "input stopped"), kind=err.get("kind"), **extra)


def phase_of(t_ms, log):
    ph = None
    for e in log:
        if e["what"] == "phase" and e["t_ms"] <= t_ms:
            ph = e["phase"]
    return ph


MOTION_MIN = 2.0                     # moving-phase change / standing change; below it, GRB ignored the input
MOTION_FLOOR = 0.04                  # the standing change is never taken below this (1 - r; a calm scene)
MOTION_GRID = 32                     # fingerprint columns; rows follow the frame's aspect (square cells)
MOTION_FLAT = 0.5                    # a frame whose cells spread less than this (green levels) shows nothing
STILL_PHASES, MOVING_PHASES = ("stand",), MOVING   # the hem metric's moving phases (walk, sprint, turn, ...)


def motion_sample(f, cols=MOTION_GRID, step=2):
    """A coarse, brightness-free picture fingerprint, or None for a flat frame (black, a fade).

    Green's mean in each square cell of a `cols`-wide grid (every `step`-th pixel and row), then
    z-scored: mean 0, spread 1. The cells (about 25 px at half size) average out swaying grass, and
    the z-score drops brightness and contrast, so night, dusk and a flash that only brightens don't
    read as motion. A walk or a camera turn moves the picture's layout, which is what is left."""
    w, h, d = f.w, f.h, f.data
    cw = max(1, w // cols)
    cols, rows = w // cw, max(1, h // cw)
    ch = h // rows
    edge = [-(-c * cw // step) for c in range(cols + 1)]            # each cell's first strided pixel
    acc, cnt = [0] * (cols * rows), [0] * (cols * rows)
    for y in range(0, rows * ch, step):
        k = y * w * 4 + 1
        line = d[k:k + cols * cw * 4:4 * step]                     # green of every step-th pixel
        r = (y // ch) * cols
        for c in range(cols):
            seg = line[edge[c]:edge[c + 1]]
            acc[r + c] += sum(seg)
            cnt[r + c] += len(seg)
    v = [a / max(1, n) for a, n in zip(acc, cnt)]
    m = sum(v) / len(v)
    sd = (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5
    return None if sd < MOTION_FLAT else [(x - m) / sd for x in v]


def _motion_dist(a, b):
    """1 - Pearson r of two fingerprints: 0 the same layout, ~1 unrelated."""
    return 1.0 - sum(x * y for x, y in zip(a, b)) / len(a)


def motion_check(samples, phases, min_ratio=MOTION_MIN):
    """Did the picture move while the sequence said it should? None if the phases don't allow a call.

    samples: motion_sample() per frame (None for a flat frame). The reference is the stand phase's
    medoid (the stand frame most like the others), so a flash in a few stand frames can't be it.
    still_change: the median stand frame's distance from it (idle animation, foliage).
    moving_change: the median walk / sprint / turn frame's distance from it. A median, not a maximum:
    a lightning flash covers a few frames, a walk most of them, so the check holds while a flash
    covers under half the moving frames. by_phase: each moving phase's own median, as a ratio.
    Flat frames are left out; if too few stand or moving frames are left, it fails closed (moved
    False, ratio None): a dark run can't show that it moved. Notes §1.11 has the replay: every
    recorded run, also under made-up night and flashes."""
    still_all = [s for s, p in zip(samples, phases) if p in STILL_PHASES]
    moving_all = [(s, p) for s, p in zip(samples, phases) if p in MOVING_PHASES]
    if len(still_all) < 3 or not moving_all:
        return None
    still = [s for s in still_all if s is not None]
    moving = [(s, p) for s, p in moving_all if s is not None]
    flat = len(still_all) - len(still) + len(moving_all) - len(moving)
    out = {"moved": False, "ratio": None, "min_ratio": min_ratio, "still_change": None, "moving_change": None,
           "still_frames": len(still_all), "moving_frames": len(moving_all), "flat_frames": flat}
    if len(still) < 3 or not moving:
        out["why"] = (f"{flat} of {len(still_all) + len(moving_all)} stand and moving frames are flat, dark "
                      f"or a fade: too few left to see motion")
        return out
    med = min(range(len(still)), key=lambda i: sum(_motion_dist(still[i], o) for o in still))
    still_change = statistics.median(_motion_dist(s, still[med]) for j, s in enumerate(still) if j != med)
    dist = [(_motion_dist(s, still[med]), p) for s, p in moving]
    moving_change = statistics.median(x for x, _ in dist)
    den = max(still_change, MOTION_FLOOR)
    ratio = moving_change / den
    out.update(moved=ratio >= min_ratio, ratio=round(ratio, 2), still_change=round(still_change, 4),
               moving_change=round(moving_change, 4),
               by_phase={p: round(statistics.median(x for x, q in dist if q == p) / den, 2)
                         for p in dict.fromkeys(q for _, q in dist)})                # in run order
    out["why"] = f"change ratio {out['ratio']} {'>=' if out['moved'] else '<'} {min_ratio}"
    return out


def log_anchor(log):
    """The burst's wall-clock anchor (epoch seconds at t_ms 0), or None if the log has none."""
    return next((e["epoch"] for e in log or () if e.get("what") == "anchor"), None)


def phase_spans(log):
    """An input log's phase marks as wall-clock spans, for lining up with other probes' samples.

    One entry per mark, in order. Each phase ends where the next begins; the last ends at the `end`
    mark (the sequence finished, or stopped on an abort), else at the log's last entry. Phases the
    sequence never reached are absent. Epoch seconds from time.time(), rounded to the millisecond."""
    anchor = log_anchor(log)
    if anchor is None:
        return []
    marks = [e for e in log if e.get("what") == "phase"]
    end = next((e["t_ms"] for e in reversed(log) if e.get("what") == "end"), log[-1]["t_ms"])
    out = []
    for i, m in enumerate(marks):
        stop = marks[i + 1]["t_ms"] if i + 1 < len(marks) else max(end, m["t_ms"])
        out.append({"name": m["phase"], "start_epoch": round(anchor + m["t_ms"] / 1000, 3),
                    "end_epoch": round(anchor + stop / 1000, 3)})
    return out


# --------------------------------------------------------------------------- selftest

class TestWindow:
    """A plain Win32 window that records WM_KEYDOWN, raw keyboard and raw mouse input."""
    COLORS = {"tl": (220, 30, 30), "tr": (30, 200, 60), "bl": (40, 60, 220), "br": (240, 240, 240)}

    def __init__(self, w=640, h=400, register_raw=True):
        self.ev = {"keydown": [], "keyup": [], "raw_kb": [], "raw_mouse": []}
        self.hinst = kernel32.GetModuleHandleW(None)
        self._proc = WNDPROC(self._wndproc)
        self.cls = f"GRBDriveSelftest{os.getpid()}"
        wc = WNDCLASSEXW()
        wc.cbSize = ctypes.sizeof(WNDCLASSEXW)
        wc.lpfnWndProc = self._proc
        wc.hInstance = self.hinst
        wc.lpszClassName = self.cls
        if not user32.RegisterClassExW(ctypes.byref(wc)):
            raise OSError(f"RegisterClassExW {ctypes.get_last_error()}")
        self.hwnd = int(user32.CreateWindowExW(0x8, self.cls, "grb_drive selftest", 0x00CF0000 | 0x10000000,
                                               120, 120, w, h, None, None, self.hinst, None) or 0)
        if not self.hwnd:
            raise OSError(f"CreateWindowExW {ctypes.get_last_error()}")
        # Note: with keyboard raw input registered, this process's own WH_KEYBOARD_LL hook is not
        # called (observed 2026-12-03), and DirectInput replaces the registration: hence the child.
        rid = (RAWINPUTDEVICE * 2)(RAWINPUTDEVICE(1, 6, 0x100, self.hwnd), RAWINPUTDEVICE(1, 2, 0x100, self.hwnd))
        self.raw_ok = bool(register_raw and user32.RegisterRawInputDevices(rid, 2, ctypes.sizeof(RAWINPUTDEVICE)))
        user32.UpdateWindow(self.hwnd)

    def _paint(self, hwnd):
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
        cr = wt.RECT()
        user32.GetClientRect(hwnd, ctypes.byref(cr))
        mx, my = cr.right // 2, cr.bottom // 2
        for key, rc in (("tl", (0, 0, mx, my)), ("tr", (mx, 0, cr.right, my)),
                        ("bl", (0, my, mx, cr.bottom)), ("br", (mx, my, cr.right, cr.bottom))):
            r, g, b = self.COLORS[key]
            br = gdi32.CreateSolidBrush(r | (g << 8) | (b << 16))
            user32.FillRect(hdc, ctypes.byref(wt.RECT(*rc)), br)
            gdi32.DeleteObject(br)
        user32.EndPaint(hwnd, ctypes.byref(ps))

    def _wndproc(self, hwnd, msg, wp, lp):
        if msg == 0x000F:                                    # WM_PAINT
            self._paint(hwnd)
            return 0
        if msg == 0x0014:                                    # WM_ERASEBKGND
            return 1
        if msg in (0x0100, 0x0104):
            self.ev["keydown"].append({"vk": wp, "sc": (lp >> 16) & 0xFF, "ext": (lp >> 24) & 1})
            return 0
        if msg in (0x0101, 0x0105):
            self.ev["keyup"].append({"vk": wp, "sc": (lp >> 16) & 0xFF, "ext": (lp >> 24) & 1})
            return 0
        if msg == 0x00FF:                                    # WM_INPUT
            hs = ctypes.sizeof(RAWINPUTHEADER)
            size = wt.UINT(0)
            user32.GetRawInputData(lp, 0x10000003, None, ctypes.byref(size), hs)
            buf = ctypes.create_string_buffer(size.value)
            if user32.GetRawInputData(lp, 0x10000003, buf, ctypes.byref(size), hs) == size.value:
                hdr = RAWINPUTHEADER.from_buffer_copy(buf)
                if hdr.dwType == 1:
                    k = RAWKEYBOARD.from_buffer_copy(buf, hs)
                    self.ev["raw_kb"].append({"make": k.MakeCode, "flags": k.Flags, "vk": k.VKey,
                                              "msg": k.Message, "extra": k.ExtraInformation,
                                              "device": int(hdr.hDevice or 0)})
                elif hdr.dwType == 0:
                    m = RAWMOUSE.from_buffer_copy(buf, hs)
                    self.ev["raw_mouse"].append({"flags": m.usFlags, "dx": m.lLastX, "dy": m.lLastY,
                                                 "extra": m.ulExtraInformation, "device": int(hdr.hDevice or 0)})
        return user32.DefWindowProcW(hwnd, msg, wp, lp)

    def pump(self, ms):
        msg = wt.MSG()
        end = time.perf_counter() + ms / 1000.0
        while time.perf_counter() < end:
            while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
            time.sleep(0.002)

    def close(self):
        user32.DestroyWindow(self.hwnd)
        self.pump(50)
        user32.UnregisterClassW(self.cls, self.hinst)


class DIKeyboard:
    """IDirectInputDevice8 on the system keyboard, non-exclusive background, polled with GetDeviceState."""

    def __init__(self, hwnd):
        class DIOBJECTDATAFORMAT(ctypes.Structure):
            _fields_ = [("pguid", ctypes.c_void_p), ("dwOfs", wt.DWORD), ("dwType", wt.DWORD), ("dwFlags", wt.DWORD)]

        class DIDATAFORMAT(ctypes.Structure):
            _fields_ = [("dwSize", wt.DWORD), ("dwObjSize", wt.DWORD), ("dwFlags", wt.DWORD),
                        ("dwDataSize", wt.DWORD), ("dwNumObjs", wt.DWORD), ("rgodf", ctypes.c_void_p)]
        self.di, self.dev = ctypes.c_void_p(), ctypes.c_void_p()
        create = ctypes.WinDLL("dinput8").DirectInput8Create
        create.restype = HRESULT
        create.argtypes = [wt.HINSTANCE, wt.DWORD, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        self._g = {"iid": GUID.of("BF798031-483A-4DA2-AA99-5D64ED369700"),       # IID_IDirectInput8W (dinput.h)
                   "kbd": GUID.of("6F1D2B61-D5A0-11CF-BFC7-444553540000"),       # GUID_SysKeyboard
                   "key": GUID.of("55728220-D33C-11CF-BFC7-444553540000")}       # GUID_Key
        hr = create(kernel32.GetModuleHandleW(None), 0x0800, ctypes.byref(self._g["iid"]), ctypes.byref(self.di), None)
        if hr < 0:
            raise OSError(f"DirectInput8Create 0x{hr & 0xFFFFFFFF:08X}")
        hr = vcall(self.di, 3, HRESULT, (ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p),
                   ctypes.byref(self._g["kbd"]), ctypes.byref(self.dev), None)
        if hr < 0:
            raise OSError(f"CreateDevice 0x{hr & 0xFFFFFFFF:08X}")
        self._objs = (DIOBJECTDATAFORMAT * 256)()
        for i in range(256):                                      # c_dfDIKeyboard, rebuilt
            self._objs[i] = DIOBJECTDATAFORMAT(ctypes.addressof(self._g["key"]), i, 0x80000000 | 0x0C | (i << 8), 0)
        self._fmt = DIDATAFORMAT(ctypes.sizeof(DIDATAFORMAT), ctypes.sizeof(DIOBJECTDATAFORMAT), 2, 256, 256,
                                 ctypes.addressof(self._objs))
        for idx, args, types in ((11, (ctypes.byref(self._fmt),), (ctypes.c_void_p,)),
                                 (13, (hwnd, 0x2 | 0x8), (wt.HWND, wt.DWORD)),
                                 (7, (), ())):
            hr = vcall(self.dev, idx, HRESULT, types, *args)
            if hr < 0:
                raise OSError(f"IDirectInputDevice8 method {idx}: 0x{hr & 0xFFFFFFFF:08X}")

    def state(self):
        buf = (ctypes.c_ubyte * 256)()
        hr = vcall(self.dev, 9, HRESULT, (wt.DWORD, ctypes.c_void_p), 256, buf)
        if hr < 0:
            vcall(self.dev, 7, HRESULT, ())
            hr = vcall(self.dev, 9, HRESULT, (wt.DWORD, ctypes.c_void_p), 256, buf)
        return bytes(buf) if hr >= 0 else None

    def close(self):
        if self.dev.value:
            vcall(self.dev, 8, HRESULT, ())
        release(self.dev)
        release(self.di)


_SYNTH = {}


def _synth(w=320, h=240, hem=0.70, ride=False, light=1.0, sway=0.0, seed=1, kilt=True):
    """A synthetic third-person frame: textured background, legs, torso, and a checked 'kilt'.
    Each geometry is drawn once (cached); noise and lighting are applied with bytes operations."""
    import random
    waist, feet, cx = int(0.40 * h), int(0.95 * h), w // 2
    hem_y = waist + int(0.06 * h) if ride else int((hem + sway) * h)
    key = (w, h, hem_y, ride, kilt)
    if key not in _SYNTH:
        d = bytearray(w * h * 4)
        top = waist - (int(0.18 * h) if ride else 0)
        for y in range(h):
            for x in range(w):
                r, g, b = 60 + (x * 40) // w, 90 + (y * 50) // h, 50
                if cx - 30 <= x <= cx + 30 and int(0.15 * h) <= y < waist:          # torso: olive
                    r, g, b = 100, 110, 70
                if (cx - 22 <= x <= cx - 6 or cx + 6 <= x <= cx + 22) and waist <= y < feet:   # legs
                    r, g, b = 55, 55, 60
                if kilt and top <= y <= hem_y and cx - 32 <= x <= cx + 32:         # kilt: red/green check
                    r, g, b = (170, 40, 45) if ((x // 6) + (y // 6)) % 2 else (40, 120, 60)
                k = (y * w + x) * 4
                d[k:k + 4] = bytes((b, g, r, 255))
        _SYNTH[key] = bytes(d)
    base = _SYNTH[key]
    n = len(base)
    noise = int.from_bytes(random.Random(seed).randbytes(n), "little") & int.from_bytes(b"\x07\x07\x07\x00" * (n // 4), "little")
    d = (int.from_bytes(base, "little") ^ noise).to_bytes(n, "little")
    if light != 1.0:
        lut = bytes(min(255, int(v * light)) for v in range(256))
        d = bytearray(d.translate(lut))
        d[3::4] = b"\xff" * (n // 4)
        d = bytes(d)
    return Frame(w, h, d)


def selftest(no_input=False, keep_dir=None, force_window=False, no_window=False):
    checks = []

    def ok(name, cond, **detail):
        checks.append(dict(name=name, ok=bool(cond), **detail))
        return cond

    def skip(name, why):
        checks.append({"name": name, "ok": None, "skipped": why})

    # -- pure logic ------------------------------------------------------------------------------
    ops = parse_seq(["#stand wait:20 LSHIFT+W:30", "ESC", "mouse:-80,4", "lclick", "wheel:-1", "vk:esc"])
    ok("parse_seq", [o[0] for o in ops] == ["phase", "wait", "keys", "keys", "mouse", "click", "wheel", "vkey"]
       and ops[2] == ("keys", ["LSHIFT", "W"], 30) and ops[3] == ("keys", ["ESC"], TAP_MS)
       and ops[7] == ("vkey", "ESC", TAP_MS))
    try:
        parse_seq(["W", "NOPE:20"])
        ok("parse_seq rejects unknown keys", False)
    except ValueError:
        ok("parse_seq rejects unknown keys", True)
    try:
        parse_seq(["HOME"])
        ok("Home (ReShade's overlay key) can't be sent", False)
    except ValueError:
        ok("Home (ReShade's overlay key) can't be sent", True)
    ok("DIK numbering matches GRB's DefaultBindings.map",
       (dik("W"), dik("ESC"), dik("SPACE"), dik("UP"), dik("DOWN"), dik("LEFT"), dik("RIGHT"))
       == (17, 1, 57, 200, 208, 203, 205))
    with tempfile.TemporaryDirectory() as td:
        f = _synth(97, 61, seed=3)
        p = os.path.join(td, "t.png")
        png_write(p, f)
        g = png_read(p)
        ok("png roundtrip", (g.w, g.h, g.data) == (f.w, f.h, f.data))

    # state check + runner on synthetic screens
    title, menu, other = _synth(seed=4, kilt=False), _synth(seed=5, hem=0.9), _synth(seed=6, ride=True)
    menu = Frame(menu.w, menu.h, bytes(255 - v if i % 4 != 3 else v for i, v in enumerate(menu.data)))
    refs = {"states": {}}
    ref_add(refs, "title", title, [[0, 0, 1, 1]], (32, 18), 0.9, 0.08)
    ref_add(refs, "menu", menu, [[0, 0, 1, 1]], (32, 18), 0.9, 0.08)
    ok("classify: title", classify(_synth(seed=40, kilt=False, light=0.95), refs)["state"] == "title")
    ok("classify: menu", classify(menu, refs)["state"] == "menu")
    blank = Frame(320, 240, bytes(320 * 240 * 4))
    ok("classify: unknown", classify(blank, refs)["state"] == "unknown")
    def feed(items):
        for it in items:
            yield it
        while True:
            yield items[-1]
    # each step: a look, then the gate's look right before the key, then the look for arrival
    screens = feed([title, title, menu, menu, menu, blank])  # not `seq`: that name is the CLI parser
    fake_keys = Keys(None, None, dry=True)
    path = {"steps": [{"id": "open", "expect": ["title"], "send": "ESC", "until": ["menu"], "timeout_s": 0.1},
                      {"id": "next", "expect": ["menu"], "send": "ENTER", "until": ["title"], "timeout_s": 0.05}]}
    try:
        run_path(path, refs, lambda: next(screens), fake_keys, poll_s=0.0)
        ok("runner stops on an unrecognised screen", False)
    except Abort as e:
        lg = e.extra["log"]
        ok("runner stops on an unrecognised screen", e.code == EXIT_NEG and e.kind == "did_not_arrive"
           and [s["result"] for s in lg] == ["ok", "stopped: did not arrive"]
           and (lg[0]["attempts"], len(lg[0]["sent_s"]), lg[1]["attempts"], len(lg[1]["sent_s"])) == (1, 1, 1, 1)
           and "at_s" in lg[0])

    class _ClickKeys(Keys):                        # stands in for a click: only its gate's look, counted
        n = 0

        def run(self, ops):
            for o in ops:
                if o[0] == "aclick" and self.gate is not None:
                    self.gate({"buttons": ["l"]})
                    self.n += 1
    ck = _ClickKeys(None, None, dry=True)
    cpath = {"steps": [{"id": "c", "expect": ["title"], "input": "mouse", "send": "point:0.5,0.5 click:0.5,0.5",
                        "until": ["menu"], "timeout_s": 0.05, "retries": 2}]}
    with tempfile.TemporaryDirectory() as ctd:
        clog = run_path(cpath, refs, lambda: menu if ck.n >= 2 else title, ck, out_dir=ctd, poll_s=0.0)
        kept = sorted(n for n in os.listdir(ctd) if "_click" in n)
    # background mode (notes §3.4): the blip, with the desktop's focus, idle time and guard stood in for
    class _BlipGuard:
        mouse, ours_kb, ours_ms, swallowed, last_click, last_alttab, alive = True, 0, 0, 0, None, 0.0, True

        def __init__(self):
            self.last_real, self.swallow_until, self.real = time.perf_counter() - 10.0, 0.0, []

        tripped = property(lambda self: False)

        def pad_moved(self):
            return False

        def forgive(self):
            pass

        def swallow(self, max_s=None):
            self.swallow_until = time.perf_counter() + min(max_s or 3.0, 3.0)

        def unswallow(self):
            self.swallow_until = 0.0

        def swallowing(self):
            return time.perf_counter() < self.swallow_until

    class _BlipKeys(Keys):
        def __init__(self):
            super().__init__(222, _BlipGuard(), dry=False)
            self.background = True

        def _cursor(self):
            return (5, 5)
    fg_now = {"w": 111}

    def _fg():
        return fg_now["w"]

    def _take(h, timeout=1.5):
        fg_now["w"] = h
        return True
    stubs = {"foreground": _fg, "take_focus": _take, "idle_s": lambda: 10.0,
             "_window_ok": lambda h: h in (111, 112, 600),
             "_iconic": lambda h: False, "_is_shell": lambda h: False, "_buttons_held": lambda: False,
             "_minimize": lambda h: None, "_top_at": lambda pt: 0, "_sys_down": lambda code: False,
             "_is_picker": lambda h: False, "_game_window": lambda h: h in (500, 600, 700),
             "_grb_window": lambda h: h in (600, 700), "_activate_target": lambda h: h,
             "_z_order": lambda: iter([222, 700, 701, 111, 112]), "_app_window": lambda h: h != 701}
    saved = {k: globals()[k] for k in stubs}
    globals().update(stubs)
    try:
        bk, seen_in = _BlipKeys(), {}

        def _pr():
            seen_in.update(fg=foreground(), in_blip=bk.in_blip, swallowing=bk.guard.swallowing())
            blip_warp.append(bk.guard.warp_ok)
        blip_warp = []
        bk.blip(_pr)
        blip_warp.append(bk.guard.warp_ok)
        happy = (seen_in == {"fg": 222, "in_blip": True, "swallowing": True} and fg_now["w"] == 111
                 and not bk.in_blip and not bk.guard.swallowing())

        def _touch():
            raise Abort(EXIT_NEG, "a hand", kind="real_input", real=[{"kind": "key"}])
        try:
            bk.blip(_touch)
            touched = None
        except Abort as e:
            touched = (e.kind, e.extra.get("why"), fg_now["w"], bk.in_blip, bk.guard.swallowing())

        def _outlast():
            bk.guard.swallow_until = 0.0
            bk.check()
        try:
            bk.blip(_outlast)
            outlast = None
        except Abort as e:
            outlast = (e.kind, e.extra.get("why"))
        refused = []
        for sending in (True, False):
            try:
                bk.check(sending=sending)
                refused.append(None)
            except Abort as e:
                refused.append(e.kind)
        fg_now["w"] = 112
        keep0 = _launch_keeper(_BlipGuard(), thread=False)  # no launch window yet: it still follows theirs
        fg_now["w"] = 111                                        # they switch windows...
        keep0.keys._keep_seen = 0.0
        keep0(set())
        fg_now["w"] = 500                                        # ...then Connect's window, not listed yet
        keep0.keys._keep_seen = 0.0
        keep0(set())
        keep0.keys._keep_seen = keep0.keys._keep_last = 0.0
        keep0({500})
        k0 = (keep0.keys._fg_mine, fg_now["w"])                  # the front back to the window they last used
        fg_now["w"] = 111
        keep = _launch_keeper(_BlipGuard(), thread=False)   # the launch: every self-raise, the run's rules
        lk = keep.keys

        def ltick(game):
            lk._keep_seen = lk._keep_last = 0.0
            return keep(game)
        fg_now["w"] = 500
        k1 = (any(r["what"] == "focus_kept" for r in ltick({500})), fg_now["w"])   # Connect's window: sent back
        fg_now["w"] = 500
        ltick({500})                                             # the same window again: sent back again,
        k2 = fg_now["w"]                                         # not once per handle
        globals()["_top_at"] = lambda pt: 500
        lk.guard.last_click = (time.perf_counter(), 10, 10)      # a click that landed on it
        fg_now["w"] = 500
        ltick({500})
        k3 = (fg_now["w"], lk._chosen)                           # their choice: left there
        globals()["_top_at"] = lambda pt: 0
        lk.guard.last_click, lk._click_choice = None, (0.0, False)
        fg_now["w"] = 600                                        # GRB's next window, not listed yet: still GRB,
        ltick({500})                                             # so their choice holds
        k4a = (fg_now["w"], lk._chosen, lk._fg_mine)
        fg_now["w"] = 111
        ltick({500})                                             # they leave GRB: forgotten
        fg_now["w"] = 600
        ltick({500})                                             # GRB's unlisted window comes up by itself:
        k4 = (k4a, fg_now["w"])                                  # sent back
        globals()["_top_at"] = lambda pt: 700
        lk.guard.last_click = (time.perf_counter(), 10, 10)      # a click on a GRB window not listed yet
        fg_now["w"] = 700
        ltick({500})
        k5 = (fg_now["w"], lk._chosen)                           # their choice too
        globals()["_top_at"] = lambda pt: 0
        lk.guard.last_click, lk._click_choice, lk._chosen = None, (0.0, False), False
        fg_now["w"] = 222
        tw = (_their_window({222}), _keeper_mine(222))           # GRB in front: their topmost window
        fg_now["w"] = 112
        tw += (_keeper_mine(222),)                               # theirs in front: that one
        rk = _BlipKeys()                                         # the run starting with GRB in front,
        fg_now["w"] = 222
        _keeper_arm(rk, 222, start=False)                        # through script_path's own wiring
        arm_warp = rk.guard.warp_ok                              # the zero-move exception off between blips
        tw += (rk._fg_mine,)                                     # their topmost window, from the start
        rk._keep_focus()
        tw += (fg_now["w"], rk._chosen)                          # sent back at once, not taken for a choice
        rg = _BlipKeys()
        rg.keep_from, rg._fg_mine, fg_now["w"] = {222}, 999, 222   # theirs is gone (a dialog that closed)
        rg._keep_focus()
        gone = (fg_now["w"], rg._fg_mine, rg._chosen)            # their topmost window instead
        rb = _BlipKeys()
        rb.keep_from, rb._fg_mine, fg_now["w"] = {222}, 111, 222

        def btick(ago=None):
            rb._keep_seen = 0.0
            if ago is not None:
                rb._keep_last -= ago
            rb._keep_focus()
            return fg_now["w"]
        globals()["take_focus"] = lambda h, timeout=1.5: False   # refused
        b1 = btick()                                             # GRB still in front
        b2 = btick()                                             # not tried again within the second
        globals()["take_focus"] = _take
        b3 = btick(1.1)                                          # a second on: tried again, given back
        fg_now["w"] = 222                                        # GRB takes it back at once
        b4 = btick(1.5)                                          # 1.5 s on: the gap is 2 s now
        b5 = btick(0.6)                                          # 2.1 s on: given back
        fg_now["w"] = 222
        b6 = btick(100.0)                                        # much later: back to 1 s
        backoff = (b1, b2, b3, b4, b5, b6, [(r["back"], r["fights"]) for r in rb.log if r["what"] == "focus_kept"])
        keeper_res = (k0, k1, k2, k3, k4, k5, tw, gone, backoff)
    finally:
        globals().update(saved)
    ok("background: a blip borrows the front (GRB in front, swallow on, in_blip) and gives it back; a touch "
       "aborts it as blip_aborted, given back, swallow off; outlasting the swallow window aborts it too; between "
       "blips an event is refused, a wait is not; the launch keeper follows their window before any launch "
       "window shows, gives the front back each time a launch window takes it (the same window again too), leaves "
       "a clicked one, keeps that choice when GRB's next window (not listed yet) comes up, counts a click on that "
       "window as a choice, never takes a game window for theirs; a run that starts with GRB in front sends it "
       "back to their topmost window (script_path's wiring); a window of theirs that's gone falls back to their "
       "topmost one; a refused give-back is tried again, and give-backs GRB undoes back off 1, 2 s, then reset",
       happy and touched == ("blip_aborted", "real_input", 111, False, False)
       and outlast == ("blip_aborted", "deadline_blip") and refused == ["internal", None]
       and keeper_res == ((111, 111), (True, 111), 111, (500, True), ((600, True, 111), 111), (700, True),
                          (111, 111, 112, 111, 111, False), (111, 111, False),
                          (222, 222, 111, 222, 111, 111, [(False, 0), (True, 1), (True, 2), (True, 0)])),
       happy=happy, touched=touched, outlast=outlast, refused=refused, keeper=keeper_res)

    # the second reader's fixes (2026-12-04): the up of a held-back down; the keeper's memory, minimised and
    # shell windows; the watchdog and a refused give-back; a held button
    gh = Guard(mouse=False)                        # not started: _hold is the hooks' decision, pure logic
    holds = [gh._hold(True, ("k", 0x2E), True), gh._hold(False, ("k", 0x2E), False),   # Del in a blip; its up after
             gh._hold(False, ("k", 0x41), False),                                        # an unrelated up
             gh._hold(True, ("m", "L"), True), gh._hold(False, ("m", "L"), True),       # a later down that passes...
             gh._hold(False, ("m", "L"), False)]                                         # ...clears the mark
    ok("swallow mode: the up of a down it held back is held back too, even after the swallow window; unrelated ups "
       "pass; a later down that passes clears the mark", holds == [True, True, False, True, False, False],
       holds=holds)
    fgw, iconic, shell, mins, held, picker = {"w": 111}, set(), set(), [], {"b": False}, set()
    top = {"at": 0}

    def _take2(h, timeout=1.5):
        fgw["w"] = h
        return True
    stubs2 = {"foreground": lambda: fgw["w"], "take_focus": _take2, "idle_s": lambda: 10.0,
              "_window_ok": lambda h: h in (111, 333), "_iconic": lambda h: h in iconic,
              "_is_shell": lambda h: h in shell, "_is_picker": lambda h: h in picker,
              "_buttons_held": lambda: held["b"], "_minimize": mins.append,
              "_top_at": lambda pt: top["at"], "_sys_down": lambda code: False, "_game_window": lambda h: False,
              "_grb_window": lambda h: False, "_z_order": lambda: iter([]), "_activate_target": lambda h: h}
    saved2 = {k: globals()[k] for k in stubs2}
    globals().update(stubs2)
    try:
        kk = _BlipKeys()
        kk.keep_from = {222}

        def tick():
            kk._keep_seen = kk._keep_last = 0.0
            kk._keep_focus()

        def click(on):
            top["at"] = on
            kk.guard.last_click = (time.perf_counter(), 10, 10)
        tick()                                                   # their window: 111
        click(111)                                               # a click in their own window...
        fgw["w"] = 222
        tick()
        a1 = fgw["w"]                                            # ...then GRB took the front by itself: sent back
        click(222)                                               # a click that landed on GRB
        fgw["w"] = 222
        tick()
        a2 = (fgw["w"], kk._chosen)                              # their choice: left there
        kk.guard.last_click = None
        tick()
        a3 = fgw["w"]                                            # a while later: still their choice
        kk._click_choice = (0.0, False)                          # that click is old now: each rule below on its own
        fgw["w"] = 111
        tick()
        a4 = kk._chosen                                          # they left GRB: forgotten
        shell.add(333)
        picker.add(333)                                          # 333: the Alt-Tab switcher, a picker
        fgw["w"] = 333
        tick()                                                   # the Alt-Tab switcher (or the taskbar) in front...
        a5 = kk._fg_mine
        fgw["w"] = 222
        tick()
        a6 = kk._chosen                                          # ...then GRB: their choice
        fgw["w"], kk._chosen = 111, False
        tick()
        kk.guard.last_alttab, fgw["w"] = time.perf_counter(), 222
        tick()
        a7 = kk._chosen                                          # Alt+Tab to GRB: their choice
        kk.guard.last_alttab, kk._chosen, fgw["w"] = 0.0, False, 111
        tick()
        shell.add(444)                                           # 444: the desktop (or Start): shell, no picker
        fgw["w"] = 444
        tick()
        fgw["w"] = 222
        tick()
        a7b = (fgw["w"], kk._chosen)                             # GRB came up after the desktop: sent back
        kk.guard.last_alttab, kk._chosen, fgw["w"] = 0.0, False, 111
        tick()
        iconic.add(111)
        fgw["w"] = 222
        tick()
        a8 = (fgw["w"], kk._chosen)                              # theirs minimised: never restored
        iconic.clear()
        kk._chosen = False
        kk._blip_prev, kk.in_blip, kk.guard.swallow_until, fgw["w"] = 111, True, 0.0, 222
        kk._keep_seen = 0.0
        kk._keep_focus()
        fgw["w"] = 222                                           # they click GRB again within the second...
        kk._keep_focus()
        a9 = (fgw["w"], kk._halt and kk._halt[2])                # ...not yanked again: given back once, halted
        kk.in_blip, kk._blip_prev = False, None
        k2 = _BlipKeys()
        fgw["w"] = 222
        a10 = (k2._give_back(999), mins[-1:] == [222], k2._halt and k2._halt[2])   # refused: minimised, halted
        k3 = _BlipKeys()
        a11 = (k3._give_back(0), mins[-1:] == [222], k3._halt and k3._halt[2])   # none to give to: minimised, halted
        held["b"] = True
        fgw["w"] = 111
        try:
            _BlipKeys().blip(lambda: None, wait_s=0.2)
            a12 = None
        except Abort as e:
            a12 = e.kind                                         # a button held: no blip
        held["b"] = False
        gs = Guard(mouse=False)                                  # an up the system has down is never held back
        globals()["_sys_down"] = lambda code: True
        a13 = (gs._hold(True, ("k", 0x2E), True), gs._hold(False, ("k", 0x2E), False))
    finally:
        globals().update(saved2)
    ok("the focus keeper counts a choice only from a click that landed on GRB (or the taskbar), Alt+Tab, or the "
       "front coming from the shell, remembers it until they leave GRB, sends a GRB that came up by itself back "
       "even right after a click in their own window, never adopts the taskbar, never restores a minimised window; "
       "the watchdog halts and gives the front back at most once a second; a refused give-back, or none to give "
       "to, minimises GRB; a held button keeps a blip from starting; an up the system has down is never held back",
       a1 == 111 and a2 == (222, True) and a3 == 222 and a4 is False and a5 == 111 and a6 is True and a7 is True
       and a8 == (222, True) and a9 == (222, "blip_overrun") and a10 == (False, True, "give_back_failed")
       and a11 == (False, True, "give_back_failed") and a12 == "no_quiet_gap" and a13 == (True, False)
       and a7b == (111, False),
       cases=[a1, a2, a3, a4, a5, a6, a7, a7b, a8, a9, a10, a11, a12, a13])

    try:                                           # a popup dismissed by a press would send outside a blip
        path_check({"steps": [{"id": "w", "expect": ["title"], "send": "wait:10", "until": ["menu"]}],
                    "popups": [{"state": "menu", "send": "pad:B:100"}]}, refs, "pad", background=True)
        popup_refused = False
    except Abort as e:
        popup_refused = e.kind == "usage"
    ok("background: a path whose popup is dismissed by a press is refused", popup_refused)

    class _GateKeys(Keys):                         # the gate only; with background, the blip stood in for
        n, calls = 0, 0

        def run(self, ops):
            for o in ops:
                if o[0] == "aclick" and self.gate is not None:
                    self.gate({"buttons": ["l"]})
                    self.n += 1

        def blip(self, press, **kw):
            self.calls += 1
            if self.calls == 1:
                raise Abort(EXIT_NEG, "a hand", kind="blip_aborted", why="real_input")
            self.in_blip = True
            try:
                press()
            finally:
                self.in_blip = False
    gk = _GateKeys(None, None, dry=True)
    gpath = {"steps": [{"id": "g", "expect": ["title", "menu"], "press_on": ["menu"], "ready_tries": 4,
                        "ready_wait_s": 0.01, "send": "click:0.5,0.5", "until": ["unknown"], "timeout_s": 0.2}]}
    looks = {"n": 0}

    def _ready_grab():                             # character select busy for two looks, then its popup
        if gk.n:
            return blank
        looks["n"] += 1
        return title if looks["n"] <= 3 else menu
    glog = run_path(gpath, refs, _ready_grab, gk, poll_s=0.0)
    bgk = _GateKeys(None, None, dry=True)
    bgk.background = True
    bpath = {"steps": [{"id": "b", "expect": ["title"], "focus": "blip", "send": "click:0.5,0.5",
                        "until": ["unknown"], "timeout_s": 0.2}]}
    blog = run_path(bpath, refs, lambda: blank if bgk.n else title, bgk, poll_s=0.0)
    ok("press_on: a click waits for the ready screen (not_ready, nothing pressed, tried again); a blip a touch "
       "aborted is tried again at the next gap; both tallied in the step's log",
       glog[-1].get("not_ready") == 2 and gk.n == 1 and blog[-1].get("blip_aborted") == 1 and bgk.calls == 2
       and bgk.n == 1, ready=glog[-1], blip=blog[-1])

    sw, sh = 200, 100                              # charsel_busy on synthetic frames (BGRA)

    def _cs(model, ring, model_bgr=(90, 100, 110), bg=(0, 0, 0), model_box=MODEL_BOX):
        px = bytearray(bytes(bg) + b"\xff") * (sw * sh)
        boxes = ([(model_box, model_bgr)] if model else []) + \
            ([((0.48, 0.47, 0.52, 0.53), (220, 200, 40))] if ring else [])     # lit grey; cyan (B, G, R)
        for (x0, y0, x1, y1), bgr in boxes:
            for y in range(int(y0 * sh), int(y1 * sh)):
                for x in range(int(x0 * sw), int(x1 * sw)):
                    k = (y * sw + x) * 4
                    px[k:k + 3] = bytes(bgr)
        return Frame(sw, sh, bytes(px))
    cbusy = [charsel_busy(_cs(True, False)), charsel_busy(_cs(True, True)), charsel_busy(_cs(False, False))]
    ok("charsel_busy: loaded (the model up, no ring) is ready; the cyan ring, or no model, is busy",
       cbusy[0] is None and (cbusy[1] or {}).get("spinner_px", 0) > 0 and "model_lit" not in (cbusy[1] or {})
       and cbusy[2] == {"model_lit": 0.0}, cases=cbusy)
    cdark = [charsel_busy(_cs(True, False, model_bgr=(22, 24, 26))), charsel_busy(_cs(False, False, bg=(5, 5, 5)))]
    ok("charsel_busy: a dark outfit (luma ~24, the modded operator's mask and top) is ready; the empty box at "
       "luma 5 (no model) is busy", cdark[0] is None and cdark[1] == {"model_lit": 0.0}, cases=cdark)
    x0, y0, x1, y1 = MODEL_BOX                     # a model filling a quarter of the box (a slim or turned operator)
    cpart = charsel_busy(_cs(True, False, model_bgr=(22, 24, 26), model_box=(x0, y0, x0 + (x1 - x0) / 4, y1)))
    ok("charsel_busy: a dark model filling a quarter of MODEL_BOX is ready (the floor is 0.10, not 0.30: the "
       "modded operator read 0.25 at the old luma)", cpart is None, case=cpart)

    ready_t = Frame(title.w, title.h, title.data)  # the same picture, another object: "ready" for the stub check
    READY_CHECKS["_selftest"] = lambda f: None if f is ready_t else {"busy": 1}

    class _WhenKeys(Keys):                         # counts sends and when each click's gate let it through
        def __init__(self, feed):
            super().__init__(None, None, dry=True)
            self.feed, self.runs, self.clicks_at = feed, 0, []

        def run(self, ops):
            self.runs += 1
            try:
                for o in ops:
                    if o[0] == "aclick" and self.gate is not None:
                        self.gate({"buttons": ["l"]})
                        self.clicks_at.append(self.feed["n"])
                        if self.watch_dir:              # what the gate wrote before the button (in a blip: nothing)
                            self.files_at_click.append(len(os.listdir(self.watch_dir)))
            except Abort as e:
                self.raised.append(e.kind)
                raise

    def _when(frames, tries=3, wait=5.0, send="click:0.5,0.5", in_blip=False, out_dir=None):
        feed = {"n": 0}

        def grab():
            feed["n"] += 1
            return frames[feed["n"] - 1] if feed["n"] <= len(frames) else blank
        wk = _WhenKeys(feed)
        wk.raised, wk.in_blip, wk.watch_dir, wk.files_at_click = [], in_blip, out_dir, []
        wpath = {"steps": [{"id": "w", "expect": ["title"], "press_when": ["_selftest"], "ready_tries": tries,
                            "ready_wait_s": wait, "send": send, "until": ["unknown"], "timeout_s": 0.3}]}
        try:
            wlog, err = run_path(wpath, refs, grab, wk, poll_s=0.0, out_dir=out_dir), None
        except Abort as e:
            wlog, err = e.extra.get("log", []), e.kind
        return wk.clicks_at, wk.runs, (wlog[-1] if wlog else {}), err, wk.files_at_click
    B, R = title, ready_t
    saved_fresh, real_classify = READY_FRESH_S, classify
    two = "click:0.5,0.5 wait:50 click:0.5,0.5"
    try:
        w1 = _when([B] + [B, B, R, B, R, R, R] + [R])   # the first look; the wait (3 in a row); the gate (1, fresh)
        w2 = _when([B] + [R, R, R] + [B] + [R, R, R] + [R])   # the gate sees it busy again: tried again
        w3 = _when([B] * 40, tries=2, wait=0.3)               # never ready: nothing sent at all
        w6 = _when([B] + [R, R, R] + [R] + [R], send=two)     # two clicks, the first only selected: both go out
        w7 = _when([B] + [R, R, R] + [R], send=two)           # the first click loaded: the second's gate sees the
        w8 = _when([B] + [R, R, R] + [R] + [menu], send=two)  # goal (unknown here) and presses nothing; or (w8) a
        w9 = _when([B] + [R, R, R] + [R], wait=0.0)           # fade on its way: moved_on. w9: a run of ready looks
        globals()["READY_FRESH_S"] = 0.0                      # finishes past a window too short for 3 looks
        w4 = _when([B] + [R, R, R] + [R, R, R])               # the wait long past: the gate holds 3 looks itself
        w5 = _when([B] + [R, R, R] + [R], in_blip=True)       # in a blip: one look (the 3 s window)
        seen_w = []

        def _cls(f, refs_, refines_=None):                    # the half-scale answer scripted, the full one real
            seen_w.append(f.w)
            if f.w == title.w // 2:
                return {"state": half["say"], "ambiguous": False, "scores": {}}
            return real_classify(f, refs_, refines_)
        half = {"say": "title"}
        globals()["classify"] = _cls
        with tempfile.TemporaryDirectory() as ftd:
            seen_w.clear()
            fwk = _when([B] + [R, R, R] + [R], in_blip=True, out_dir=ftd)
            f_trusted = (fwk[:2], seen_w[-2:], sorted(os.listdir(ftd)) != [], fwk[4])
        half["say"] = "unknown"                               # not one it may decide: the full look too
        seen_w.clear()
        fwk2 = _when([B] + [R, R, R] + [R], in_blip=True)
        f_fallback = (fwk2[:2], seen_w[-3:])
    finally:
        globals()["classify"] = real_classify
        globals()["READY_FRESH_S"] = saved_fresh
        READY_CHECKS.pop("_selftest", None)
    ok("press_when: the press waits (looks only, nothing sent) for 3 ready looks in a row, then the gate looks once "
       "(3 times when that wait is older than READY_FRESH_S, once in a blip); one ready frame between busy ones "
       "isn't enough; busy again at the gate is not_ready, tried again; never ready sends nothing and stops "
       "(did_not_arrive); two clicks both go out while the screen stays, and a gate that finds the step's goal "
       "already there presses nothing (arrived) and the step is ok, or one that finds the screen moved on after an "
       "earlier press (moved_on); a run of ready looks finishes past a short window",
       w1[:2] == ([9], 1) and w1[2].get("result") == "ok" and not w1[2].get("not_ready")
       and w2[:2] == ([9], 2) and w2[2].get("not_ready") == 1
       and w3[0] == [] and w3[1] == 0 and w3[3] == "did_not_arrive" and w3[2].get("result") == "stopped: never ready"
       and w4[:2] == ([7], 1) and w5[:2] == ([5], 1)
       and w6[:2] == ([5, 6], 1) and w6[2].get("result") == "ok" and not w6[2].get("arrived_early")
       and w7[:2] == ([5], 1) and w7[2].get("result") == "ok" and w7[2].get("arrived_early") == 1
       and w8[:2] == ([5], 1) and w8[2].get("result") == "ok" and w8[2].get("moved_on") == 1
       and w9[:2] == ([5], 1) and w9[2].get("result") == "ok",
       w1=w1, w2=w2, w3=w3, w4=w4, w5=w5, w6=w6, w7=w7, w8=w8, w9=w9)
    ok("in a blip the gate classifies at half scale and keeps that answer only for the step's own screens and goals "
       "(else the full look too); frames kept in a blip are written after it, not before the button",
       f_trusted[0] == ([5], 1) and f_trusted[1] == [title.w // 2, blank.w] and f_trusted[3] == [0]
       and f_trusted[2] and f_fallback[0] == ([5], 1) and f_fallback[1] == [title.w // 2, title.w, blank.w],
       trusted=f_trusted, fallback=f_fallback)

    ok("a click's gate keeps the frame it looked at, one per attempt (the second click arrives here)",
       [s.get("attempts") for s in clog] == [2] and len(kept) == 2 and kept[0].endswith("_c_click1.png")
       and kept[1].endswith("_c_click2.png"), kept=kept, attempts=[s.get("attempts") for s in clog])

    # hem metric on synthetic bursts
    roi, sample, bg = (100, 70, 120, 170), (140, 110, 40, 40), (100, 205, 120, 30)
    van = [_synth(hem=0.70, sway=0.015 * ((-1) ** i) * (i % 3) / 2, seed=10 + i) for i in range(8)]
    baseline = hem_calibrate(van, None, roi, [sample], [bg])
    v1 = hem_judge(baseline, [_synth(hem=0.70, sway=0.01, light=0.88, seed=50 + i) for i in range(6)])[0]
    v2, d2 = hem_judge(baseline, [_synth(ride=True, seed=60 + i) for i in range(6)])[:2]
    v3 = hem_judge(baseline, [_synth(kilt=False, seed=70 + i) for i in range(6)])[0]
    ok("hem metric: vanilla vs vanilla (12% darker) -> hangs", v1 == "hangs", verdict=v1)
    ok("hem metric: ridden-up hem -> rides_up", v2 == "rides_up", verdict=v2, rise=d2.get("rise"))
    ok("hem metric: no kilt -> indeterminate", v3 == "indeterminate", verdict=v3)
    # no hangs from a "kilt" whose top sits on the ROI's top edge: the torso or the pack read as the kilt (08:08)
    bstat = baseline["stats"]
    clipped = json.loads(json.dumps(bstat))
    clipped["top_rel"] = {"median": 0.01, "p10": 0.01, "p90": 0.02, "n": bstat["top_rel"]["n"]}
    v4 = hem_verdict(json.loads(json.dumps(bstat)), baseline)[0]
    v5, d5 = hem_verdict(clipped, baseline)
    ok("hem metric: vanilla's own stats -> hangs; the same with its top on the ROI's top edge -> indeterminate",
       v4 == "hangs" and v5 == "indeterminate" and bstat["top_rel"]["median"] > 0.03, verdicts=[v4, v5],
       why=d5.get("why"))
    # GRB's camera is still catching up in stop and settle: not static by default
    sb = hem_calibrate(van, ["stand", "stand", "walk", "stop", "stop", "settle", "settle2", "settle2"], roi, [sample],
                       [bg])
    ok("hem metric: default static phases leave out walk, stop and settle", sb["static_phases"] == ["settle2", "stand"],
       static=sb["static_phases"])

    # wall-clock phases (layer 1 lines them up with layer 3's samples)
    stub = [{"t_ms": 0.0, "what": "anchor", "epoch": 1000.0}, {"t_ms": 0.2, "what": "phase", "phase": "a"},
            {"t_ms": 0.3, "what": "keys", "keys": "W", "ms": 900}, {"t_ms": 1500.0, "what": "phase", "phase": "b"},
            {"t_ms": 2750.4, "what": "end", "aborted": None}]
    sp = phase_spans(stub)
    ok("phases: marks -> contiguous wall-clock spans, the last ends at the end mark",
       sp == [{"name": "a", "start_epoch": 1000.0, "end_epoch": 1001.5},
              {"name": "b", "start_epoch": 1001.5, "end_epoch": 1002.75}]
       and phase_spans(stub[1:]) == [] and phase_spans([]) == [], spans=sp)

    # sent is not moved: kilt-motion's motion check (replayed on every recorded run: notes §1.11)
    def _scene(dx, k, w=128, h=72):                # 8-px blobs panned dx px, plus per-frame idle jitter
        rows = []
        for y in range(h):
            row = bytearray()
            for x in range(w):
                blob = (((x + dx) // 8 * 73 + y // 8 * 151) * 2654435761 >> 9) % 160
                v = 40 + blob + (x * 7 + y * 13 + k * 29) % 5 - 2
                row += bytes((v, v, v, 255))
            rows.append(bytes(row))
        return Frame(w, h, b"".join(rows))

    def _mc(frames, phases):
        return motion_check([motion_sample(f) for f in frames], phases)

    def _lut(f, table):
        return Frame(f.w, f.h, f.data.translate(table))
    flash_t = bytes(min(255, 2 * v + 80) for v in range(256))       # lightning: brighter, washed out
    night_t = bytes(round(v / 10) for v in range(256))
    stand_f = [_scene(0, k) for k in range(6)]
    mph = ["stand"] * 6 + ["walk"] * 6
    walked = stand_f + [_scene(4 * j, 6 + j) for j in range(1, 7)]  # a pan of 4..24 px: a walk
    idle = stand_f + [_scene(0, 6 + j) for j in range(6)]
    m_yes, m_no = _mc(walked, mph), _mc(idle, mph)
    ok("motion check: a panned picture moved, idle jitter did not, no or too few stand frames -> no call",
       m_yes and m_yes["moved"] and m_yes["by_phase"] == {"walk": m_yes["ratio"]} and m_no and not m_no["moved"]
       and _mc(stand_f, ["walk"] * 6) is None and _mc(stand_f[:3], ["stand"] * 2 + ["walk"]) is None,
       moved=m_yes, idle=m_no)
    # idle: a flash on two of six walk frames (the old max-based check read 40.8, moved); walked: a flash
    # on a stand frame and a walk frame (the old one read 1.0, not moved); both night cases also fooled it
    flashed = [_mc([_lut(f, flash_t) if i in lit else f for i, f in enumerate(fr)], mph)
               for fr, lit in ((idle, (7, 8)), (walked, (2, 9)))]
    dark = [_mc([_lut(f, night_t) for f in fr], mph) for fr in (idle, walked)]
    black = _mc([Frame(128, 72, bytes(128 * 72 * 4))] * 12, mph)
    ok("motion check: a flash doesn't make idle frames move, night doesn't hide a walk, black fails closed",
       not flashed[0]["moved"] and flashed[1]["moved"] and not dark[0]["moved"] and dark[1]["moved"]
       and black["moved"] is False and black["ratio"] is None and black["flat_frames"] == 12,
       flash=[m["ratio"] for m in flashed], night=[m["ratio"] for m in dark], black=black.get("why"))

    # --input pad, logic only: no bus, no window (the pad itself: grb_drive_pad.py --selftest)
    pops = parse_seq(["#a pad:ls=0,32767:2000 pad:ls=0,32767+LS:30 pad:rs=-20000,5+lt=255+A wait:10"])
    ok("pad tokens: sticks, triggers, buttons, holds",
       pops[1] == ("pad", {"lx": 0, "ly": 32767}, 2000)
       and pops[2] == ("pad", {"lx": 0, "ly": 32767, "buttons": ["LS"]}, 30)
       and pops[3] == ("pad", {"rx": -20000, "ry": 5, "lt": 255, "buttons": ["A"]}, TAP_MS),
       ops=[list(o) for o in pops])
    taken = []
    for tok in ("pad:GUIDE", "pad:ls=40000,0:10", "pad:ls=1:10", "pad:lt=256", "pad:FOO:10", "pad:ls=0,1+ls=0,2",
                "pad:A+A", "pad::10", "pad:A:999999"):
        try:
            parse_seq([tok])
            taken.append(tok)
        except ValueError:
            pass
    ok("pad tokens: GUIDE, out-of-range values, bad parts and repeats are refused", not taken, accepted=taken)
    mixed = []
    for toks, mode in ((["pad:A"], "keys"), (["W:100"], "pad"), (["mouse:5,0"], "pad"), (["vk:ESC"], "pad")):
        try:
            seq(toks, mode)
            mixed.append(toks)
        except Abort as e:
            if e.code != EXIT_USAGE:
                mixed.append(toks)

    def _phases(s):
        return [o[1] for o in parse_seq([s]) if o[0] == "phase"]
    ok("pad route: keys and pad tokens don't mix (exit 2); KILT_MOTION_PAD keeps kilt-motion's phase names",
       not mixed and seq([KILT_MOTION_PAD], "pad") and seq([KILT_MOTION], "keys")
       and _phases(KILT_MOTION_PAD) == _phases(KILT_MOTION)
       == ["stand", "walk", "stop", "sprint", "settle", "turn", "settle2"],
       mixed=mixed, pad_phases=_phases(KILT_MOTION_PAD))

    class _XI:                                     # a stand-in XInputGetState: slots 0 and 1 connected
        def __init__(self):
            self.push = set()

        def __call__(self, i, pst):
            if i > 1:
                return 1167                        # ERROR_DEVICE_NOT_CONNECTED
            pst._obj.Gamepad.sThumbLY = 30000 if i in self.push else 0
            return 0

    def _guard_sees(push):
        gx, xi = Guard(), _XI()
        gx._xi, xi.push = xi, set()
        gx.own_pads.add(0)
        gx.pad_moved()                             # the arming baseline: both pads at rest
        xi.push, gx._pad_next = set(push), 0.0
        return gx.pad_moved()
    ok("guard: our own pad's slot moving is not a takeover; another pad moving is",
       _guard_sees({0}) is False and _guard_sees({1}) is True and _guard_sees({0, 1}) is True)

    class _Pad:                                    # stands in for grb_drive_pad.Pad: records the reports
        def __init__(self):
            self.sent = []

        def send(self, **kw):
            self.sent.append(kw)
    kp = Keys(None, None, dry=False)               # no hwnd: no focus check; pad ops only, so no SendInput
    kp.pad, kp.pad_repeat_ms = _Pad(), 0           # these checks are about one report per segment
    kp.run(parse_seq(["pad:ls=0,32767:20 wait:5 pad:rs=100,0+A:10"]))
    kd = Keys(None, None, dry=False, deadline_s=0.05)
    kd.pad, kd.pad_repeat_ms = _Pad(), 0
    try:
        kd.run(parse_seq(["pad:ls=0,32767:2000"]))
        dl = None
    except Abort as e:
        dl = e.kind
    kn = Keys(None, None, dry=False)
    try:
        kn.run(parse_seq(["pad:A"]))
        nopad = None
    except Abort as e:
        nopad = e.code
    class _HbGuard:                                # the heartbeat: our own events counted back through the hooks
        tripped, alive, mouse, ours_kb, real = False, True, True, 0, []

        def __init__(self, seen_ms):
            self.ours_ms = seen_ms

        def pad_moved(self):
            return False
    hb = []
    for sent, seen in ((169, 168), (10, 5), (3, 1), (40, 40), (1000, 996)):
        kh = Keys(None, _HbGuard(seen))
        kh._ms_times = [time.perf_counter() - 2.0] * sent              # all sent 2 s ago, past HEARTBEAT_S
        try:
            kh.check_guard()
            hb.append(None)
        except Abort as e:
            hb.append(e.kind)
    ok("guard heartbeat: a lone event lost in a long burst (169 sent, 168 seen back) isn't a deaf hook; a hook "
       "that stopped seeing ours (5 of 10, 1 of 3) is, and the slack stops at 3 however long the run (996 of "
       "1000)",
       hb == [None, "guard_lost", "guard_lost", None, "guard_lost"], cases=hb)
    # a deaf mouse hook before the first click: 1 sent and 0 seen pass the heartbeat (its slack), not the click
    k1 = Keys(None, _HbGuard(0))
    k1._ms_times = [time.perf_counter() - 2.0]
    try:
        k1.check_guard()
        hb1 = None
    except Abort as e:
        hb1 = e.kind
    heard = []
    for seen in (0, 1):
        kq = Keys(None, _HbGuard(seen))
        kq._ms_times = [time.perf_counter()]
        try:
            kq._mouse_heard(0, wait_s=0.05)
            heard.append(None)
        except Abort as e:
            heard.append(e.kind)
    ok("click: a mouse hook that didn't see our pointer move (1 sent, 0 seen) stops the click before the down; "
       "the heartbeat alone lets that pass", hb1 is None and heard == ["guard_lost", None], heartbeat=hb1,
       heard=heard)

    class _SpotKeys(Keys):                         # a click's spot, re-checked after the gate's look
        def __init__(self, cur, root, during=None):
            super().__init__(7, None, dry=True)
            self.cur, self.root, self.during = cur, root, during or {}
            self.gate = self._look

        def _look(self, report):                   # what changes on the desktop while the gate looks
            for k, v in self.during.items():
                setattr(self, k, v)

        def _cursor(self):
            return self.cur

        def _root_at(self, pt):
            return self.root
    spots = []
    for cur, during in (((100, 50), None), ((102, 49), None), ((100, 50), {"cur": (106, 50)}),
                        ((100, 50), {"root": 9})):
        ks = _SpotKeys(cur, 7, during)
        try:
            ks.button("l", True, spot=(100, 50))
            spots.append((None, len(ks.held)))
            ks.button("l", False)
        except Abort as e:
            spots.append((e.kind, len(ks.held)))
    ok("click: after the gate's look, a pointer moved over 2 px or a window that came over the point (a toast) "
       "stops the down, nothing held; a still pointer clicks",
       spots == [(None, 1), (None, 1), ("click_blocked", 0), ("click_blocked", 0)], cases=spots)
    kr = Keys(None, None, dry=False)               # a held segment resends its report (PAD_REPEAT_MS)
    kr.pad, kr.pad_repeat_ms = _Pad(), 16
    rgates = []
    kr.gate = lambda rep: rgates.append(rep.get("buttons"))
    kr.run(parse_seq(["pad:B:100 pad:ls=0,32767:80/ls=0,32767+LS:80"]))
    rsent = kr.pad.sent
    rcoll = [x for i, x in enumerate(rsent) if i == 0 or x != rsent[i - 1]]   # runs of one state, collapsed
    krd = Keys(None, None, dry=False, deadline_s=0.08)
    krd.pad, krd.pad_repeat_ms = _Pad(), 16
    try:
        krd.run(parse_seq(["pad:ls=0,32767:2000"]))
        rdl = None
    except Abort as e:
        rdl = e.kind
    repeat_ok = (rcoll == [{"buttons": ["B"]}, {}, {"lx": 0, "ly": 32767}, {"lx": 0, "ly": 32767, "buttons": ["LS"]},
                           {}]
                 and rsent.count({"buttons": ["B"]}) >= 2 and len(rsent) > len(rcoll)   # resent while held (counts
                 and rsent.count({"lx": 0, "ly": 32767}) + rsent.count({"lx": 0, "ly": 32767, "buttons": ["LS"]}) >= 3
                 # vary with load: a 16 ms sleep can stretch, so no exact numbers)
                 and rgates == [["B"], ["LS"]] and not kr.pad_out
                 and rdl == "deadline" and len(krd.pad.sent) >= 2 and krd.pad.sent[-1] == {}
                 and {} not in krd.pad.sent[:-1] and not krd.pad_out)
    ok("pad repeat: a held segment resends its report while held (B 100 ms: several B reports), a chain's "
       "segments each repeat with no neutral between, only the first report of a press goes past the gate, and "
       "a deadline mid-hold still ends at neutral",
       repeat_ok, b_reports=rsent.count({"buttons": ["B"]}), reports=len(rsent), collapsed=rcoll, gates=rgates,
       abort=rdl, abort_reports=len(krd.pad.sent), abort_last=krd.pad.sent[-1:], pad_out=[kr.pad_out, krd.pad_out])
    toast = bytearray(stand_f[0].data)             # "Input device connected." in the bottom fifth
    for y in range(60, 70):
        toast[(y * 128 + 40) * 4:(y * 128 + 90) * 4] = b"\xff" * 200
    toast = Frame(128, 72, bytes(toast))
    ok("pad route: each report is followed by neutral; an abort mid-hold still ends at neutral; no pad -> exit 2",
       kp.pad.sent == [{"lx": 0, "ly": 32767}, {}, {"rx": 100, "ry": 0, "buttons": ["A"]}, {}] and not kp.pad_out
       and dl == "deadline" and kd.pad.sent == [{"lx": 0, "ly": 32767}, {}] and not kd.pad_out
       and nopad == EXIT_USAGE
       and _motion_sample_pad(toast) == _motion_sample_pad(stand_f[0]) != motion_sample(toast)   # toast cropped
       and abs(ops_ms(seq([KILT_MOTION_PAD], "pad")) - ops_ms(seq([KILT_MOTION]))) < 1500,   # frames cover it all
       sent=kp.pad.sent, abort=dl, abort_sent=kd.pad.sent)
    fwd = {"lx": 0, "ly": 32767}
    chain_tok = "pad:ls=0,32767:20/ls=0,32767+LS:10/ls=0,32767:10"
    kc = Keys(None, None, dry=False)
    kc.pad, kc.pad_repeat_ms = _Pad(), 0
    kc.run(parse_seq([chain_tok]))
    kcd = Keys(None, None, dry=False, deadline_s=0.05)
    kcd.pad, kcd.pad_repeat_ms = _Pad(), 0
    try:
        kcd.run(parse_seq(["pad:ls=0,32767:20/ls=0,32767+LS:2000"]))
        cdl = None
    except Abort as e:
        cdl = e.kind
    bad_chains = []
    for tok in ("pad:A:10/", "pad:/A", "pad:A//B", "pad:A:40000/B:30000", "pad:A/GUIDE"):
        try:
            parse_seq([tok])
            bad_chains.append(tok)
        except ValueError:
            pass
    kops = parse_seq([KILT_MOTION_PAD])
    sprint = next(o for o, prev in zip(kops[1:], kops) if prev == ("phase", "sprint"))
    click = parse_seq([SPRINT_CLICK])[0]
    fls = dict(fwd, buttons=["LS"])
    ok("pad chains: no neutral between segments, neutral at the end and on an abort; the sprint presses LS "
       "only once already moving (held by default, or a click)",
       parse_seq([chain_tok]) == [("pad", [(fwd, 20), (fls, 10), (fwd, 10)], 40)]
       and kc.pad.sent == [fwd, fls, fwd, {}] and not kc.pad_out
       and cdl == "deadline" and kcd.pad.sent[-1] == {} and {} not in kcd.pad.sent[:-1] and not kcd.pad_out
       and not bad_chains
       and sprint == ("pad", [(fwd, 600), (fls, 2400)], 3000)
       and click[2] == 3000 and click[1][0] == (fwd, 600) and click[1][1][0] == fls and click[1][1][1] <= 300
       and click[1][2][0] == fwd,
       sent=kc.pad.sent, abort=cdl, abort_sent=kcd.pad.sent, accepted=bad_chains, sprint=str(sprint))

    # the minimap detector, and a pad path on synthetic screens (the real screens: tools/paths/replay_s1a.py)
    def _hud(w=396, h=215, ring=True, arrow=True, seed=7):
        cx, cy, r = MINIMAP[0] * w, MINIMAP[1] * h, MINIMAP[2] * h
        px = bytearray()
        for y in range(h):
            for x in range(w):
                v = 50 + ((x * 31 + y * 17 + seed * 7) * 2654435761 >> 11) % 60     # a busy dark-green scene
                b, gg, rr = v // 2, v, v // 2
                dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
                if ring and abs(dist - r) < 0.8:
                    b = gg = rr = 230
                if arrow and abs(x - cx) < r * 0.06 and abs(y - cy) < r * 0.08:
                    b, gg, rr = 235, 170, 40
                px += bytes((b, gg, rr, 255))
        return Frame(w, h, bytes(px))
    hud = [minimap(_hud(ring=rg, arrow=ar)) for rg, ar in ((True, True), (False, True), (True, False), (False, False))]
    srefs = {"states": {"world": {"detector": "minimap"}}}
    title_f = _synth(seed=4, kilt=False)
    ref_add(srefs, "title", title_f, [[0, 0, 1, 1]], (32, 18), 0.9, 0.08)
    try:
        ref_add(srefs, "world", title_f, [[0, 0, 1, 1]], (32, 18), 0.9, 0.08)
        det_refused = False
    except ValueError:
        det_refused = True
    world_f = _hud(w=320, h=240)
    import random
    rnd = random.Random(3)
    noise_f = Frame(396, 215, bytes(rnd.randrange(256) if i % 4 != 3 else 255 for i in range(396 * 215 * 4)))
    noise_m = minimap(noise_f)
    dialog_f = bytearray(world_f.data)              # a dialog box drawn over the world, the HUD still showing
    for y in range(72, 168):
        dialog_f[(y * 320 + 96) * 4:(y * 320 + 224) * 4] = b"\x30\x30\x30\xff" * 128
    dialog_f = Frame(320, 240, bytes(dialog_f))
    drefs = {"states": {"world": {"detector": "minimap"}}}
    ref_add(drefs, "dialog", dialog_f, [[0.3, 0.3, 0.4, 0.4]], (16, 9), 0.9, 0.08)
    dc = classify(dialog_f, drefs)
    ok("minimap detector: ring and arrow -> seen; either one alone, or neither -> not; random noise (ring and "
       "arrow pass, blue all around) -> not; classify uses it, and a dialog over the world is the dialog",
       [m["seen"] for m in hud] == [True, False, False, False] and hud[0]["ring"] >= 0.9
       and not noise_m["seen"] and noise_m["around"] > MINIMAP_AROUND
       and classify(world_f, srefs)["state"] == "world" and classify(title_f, srefs)["state"] == "title"
       and dc["state"] == "dialog" and not dc["ambiguous"] and dc["scores"]["world"]["pass"]
       and det_refused, scores=hud, noise=noise_m, dialog=dc["state"])

    class _Game:                                   # title until pad A, then the world
        def __init__(self, ignore=False, flip_at=None):
            self.state, self.ignore, self.flip_at, self.n = "title", ignore, flip_at, 0

        def grab(self):
            self.n += 1
            if self.flip_at and self.n >= self.flip_at:  # the screen changes between the look and the press
                self.state = "lost"
            lost = Frame(320, 240, bytes(320 * 240 * 4))
            return {"title": title_f, "world": world_f}.get(self.state, lost)

    class _GamePad(_Pad):
        def __init__(self, game):
            super().__init__()
            self.game = game

        def send(self, **kw):
            super().send(**kw)
            if "A" in kw.get("buttons", []) and not self.game.ignore:
                self.game.state = "world"
    ppath = {"steps": [{"id": "pass", "expect": ["title"], "send": "pad:A:20", "until": ["world"], "timeout_s": 0.3,
                        "retries": 1},
                       {"id": "stay", "expect": ["world"], "send": "wait:10", "until": ["world"], "timeout_s": 0.2}]}
    runs, seen_files = [], []
    for ignore, broken, flip in ((False, False, None), (True, False, None), (False, True, None), (False, False, 2)):
        game = _Game(ignore, flip)
        kg = Keys(None, None, dry=False, deadline_s=10)
        kg.pad, kg.pad_repeat_ms = _GamePad(game), 0   # exact report lists: one report per segment
        if broken:                                 # the world turns into something unknown after the press
            kg.pad.send = (lambda f: lambda **kw: (f(**kw), setattr(game, "state", "lost")))(kg.pad.send)
        with tempfile.TemporaryDirectory() as td:
            try:
                run_path(ppath, srefs, game.grab, kg, out_dir=td, poll_s=0.01)
                kind = None
            except Abort as e:
                kind = e.kind
            finally:
                kg.release_all(final=True)
            seen_files.append(sorted(n for n in os.listdir(td) if n.startswith("seen_")))
        runs.append((kind, kg.pad.sent, kg.pad_out))
    refused = []
    for bad_send in ("ESC", "pad:A:20 W:100"):
        try:
            path_check({"steps": [{"expect": ["title"], "send": bad_send, "until": ["world"]}]}, srefs, "pad")
            refused.append(False)
        except Abort as e:
            refused.append(e.kind == "usage")
    try:
        path_check({"steps": [{"expect": ["title"], "send": "pad:A:20", "until": ["world"]}]}, srefs)
        refused.append(False)
    except Abort as e:
        refused.append(e.kind == "usage")
    A = {"buttons": ["A"]}
    ok("pad paths: A then neutral; a missed A pressed again from the title only; an unknown screen stops the "
       "run at neutral; a screen that changes between the look and the press gets no press; keys refused in "
       "a pad path and pad tokens in a key path; each screen met is saved once",
       runs[0] == (None, [A, {}], False) and runs[1] == ("did_not_arrive", [A, {}, A, {}], False)
       and runs[2][0] == "did_not_arrive" and runs[2][1] == [A, {}] and not runs[2][2]
       and runs[3][0] == "screen_changed" and not any(s.get("buttons") for s in runs[3][1]) and all(refused)
       and seq(["wait:10 pad:A:20"], "pad")[1][0] == "pad"
       and seen_files[0] == ["seen_00_title.png", "seen_01_world.png"]
       and seen_files[2] == ["seen_00_title.png", "seen_01_unknown.png"],
       runs=[(k, len(s), o) for k, s, o in runs], refused=refused, seen=seen_files)

    # prepare: light, the stance rule, and the whole script against a fake GRB (no window, guard or bus)
    lights = [light_level(Frame(64, 40, bytes((v, v, v, 255)) * (64 * 40)))["light"] for v in (200, 50, 8)]
    D, U = 0.1, -0.1
    rules = [stance_verdict(s)[0] for s in ([], [D], [D, U], [U, D, U], [U, U, D, U], [0.01], [U, D, D, D],
                                            [0.2, -0.08])]
    ok("prepare: light day/dusk/night by the bright tail; the stance rule (down then up = standing, from "
       "standing, crouched or prone; a press that moves nothing, no pattern in 4 presses, or a big drop and a "
       "small rise (a press taken as prone) stops)",
       lights == ["day", "dusk", "night"]
       and rules == ["press", "press", "standing", "standing", "standing", "unclear", "unclear", "unclear"],
       lights=lights, rules=rules)

    gw, gh = 264, 144
    tex = [bytes(v for x in range(gw * 3) for v in (lambda c: (c // 2, c, c // 2, 255))(
        40 + (((x // 6) * 73 + (y // 6) * 151) * 2654435761 >> 9) % 160)) for y in range(gh * 2)]
    hud_px = []
    mcx, mcy, mr = MINIMAP[0] * gw, MINIMAP[1] * gh, MINIMAP[2] * gh
    for y in range(gh):
        for x in range(gw):
            dist = ((x - mcx) ** 2 + (y - mcy) ** 2) ** 0.5
            if abs(dist - mr) < 0.8:
                hud_px.append(((y * gw + x) * 4, b"\xe6\xe6\xe6\xff"))
            elif abs(x - mcx) < mr * 0.06 + 0.6 and abs(y - mcy) < mr * 0.08 + 0.6:
                hud_px.append(((y * gw + x) * 4, b"\xeb\xaa\x28\xff"))

    # the map fills a square behind the ring, as wide as the speedometer's search reaches (its corners
    # would otherwise hold the scene, which scrolls far faster here than GRB's does under its minimap)
    map_px = [((y * gw + x) * 4, x - int(mcx), y - int(mcy)) for y in range(gh) for x in range(gw)
              if abs(x - mcx) <= mr * 1.2 and abs(y - mcy) <= mr * 1.2]

    def _mix(i, j):                                # a well-mixed hash: a linear one tiles, and a tiled map
        h = (i * 374761393 + j * 668265263) & 0xFFFFFFFF   # can't say how far it moved
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        return h ^ (h >> 16)

    class _FakeGRB:
        TOP = {"stand": 0.33, "crouch": 0.42, "prone": 0.55}          # the operator's head, of the height
        CAM = {"stand": 0, "crouch": 3, "prone": 6}                     # px the scene moves up as the camera drops
        MAP_WALK, MAP_SPRINT = 12.0, 20.0                               # the minimap's scroll, px/s

        def __init__(self, stance="stand", inert=False, hud=True, walks=True, dialog_after=None, sprints=True):
            self.stance, self.inert, self.hud, self.walks = stance, inert, hud, walks
            self.cam_x, self.walking, self.prev_b, self.t = 0.0, False, False, time.perf_counter()
            self.dialog_after, self.grabs = dialog_after, 0
            self.sprints, self.sprinting, self.map_d = sprints, False, 0.0

        def _tick(self):
            now = time.perf_counter()
            if self.walking:
                self.cam_x += 80 * (now - self.t)
                self.map_d += (self.MAP_SPRINT if self.sprinting else self.MAP_WALK) * (now - self.t)
            self.t = now

        def pad(self, **kw):
            self._tick()
            self.walking = self.walks and kw.get("ly", 0) > 10000
            if self.walking and self.sprints and "LS" in kw.get("buttons", []):
                self.sprinting, self.stance = True, "stand"            # a sprint stands the operator up
            elif not self.walking:
                self.sprinting = False
            b = "B" in kw.get("buttons", [])
            if b and not self.prev_b and not self.inert:
                self.stance = {"stand": "crouch", "crouch": "stand", "prone": "crouch"}[self.stance]
            self.prev_b = b

        def grab(self):
            self._tick()
            self.grabs += 1
            if self.dialog_after and self.grabs > self.dialog_after:
                self.hud = False                       # a dialog came up: the HUD is gone
            ox, oy, top = int(self.cam_x) % (gw * 2), gh // 2 + self.CAM[self.stance], int(self.TOP[self.stance] * gh)
            x0, x1 = int(0.30 * gw), int(0.42 * gw)
            px = bytearray()
            for y in range(gh):
                row = bytearray(tex[oy + y][ox * 4:(ox + gw) * 4])
                if top <= y < top + int(0.35 * gh):           # a body: dark, patchy, not periodic
                    row[x0 * 4:x1 * 4] = b"".join(bytes((v, v + 10, v, 255)) for v in (
                        10 + ((((y - top) // 4) * 97 + (x // 5) * 53) * 2654435761 >> 9) % 80 for x in range(x0, x1)))
                px += row
            if self.hud:
                md = int(self.map_d)
                fr = self.map_d - md
                for k, mx, my in map_px:                  # the map, moving down as the operator goes forward,
                    v = int((40 + _mix((my - md) // 2, mx // 2) % 120) * (1 - fr)    # by fractions of a px too
                            + (40 + _mix((my - md - 1) // 2, mx // 2) % 120) * fr)
                    px[k:k + 4] = bytes((v // 2, v, v // 2, 255))
                for k, c in hud_px:
                    px[k:k + 4] = c
            return Frame(gw, gh, bytes(px), time.perf_counter())

    class _GuardStub:
        tripped, alive, ours_kb, ours_ms, mouse = False, True, 0, 0, False

        def __init__(self):
            self.real, self.own_pads, self.stopped = [], set(), False

        def pad_moved(self):
            return False

        def stop(self):
            self.stopped = True

    class _PadStub:
        def __init__(self, game):
            self.game, self.sent, self.serial = game, [], 1

        def send(self, **kw):
            self.sent.append(kw)
            self.game.pad(**kw)

        def close(self):
            self.send()
            self.serial = None

    class _PrepGrab:
        name = "fake"

        def __init__(self, game):
            self.grab, self.close = game.grab, (lambda: None)
    saved = {k: globals()[k] for k in ("PREPARE_NUDGE", "PREPARE_PRESS", "PREPARE_SETTLE_MS", "PREPARE_ONSET_MS",
                                       "PREPARE_SPRINT", "PREPARE_SPEED_GAP_MS", "PREPARE_SPEED_STEP_MS",
                                       "PREPARE_WALK_FROM_MS", "PREPARE_SPRINT_FROM_MS",
                                       "_arm", "_plug_pad", "open_grabber")}
    prep = []
    try:
        globals().update(PREPARE_NUDGE="#stand wait:300 #walk pad:ls=0,32767:400 #stop wait:300",
                         PREPARE_PRESS="#before wait:250 #press pad:B:50 #after wait:450",
                         PREPARE_SETTLE_MS=200, PREPARE_ONSET_MS=100,
                         PREPARE_SPRINT="#sprint pad:ls=0,32767:150/ls=0,32767+LS:550 #settle wait:300",
                         PREPARE_SPEED_GAP_MS=200, PREPARE_SPEED_STEP_MS=50, PREPARE_WALK_FROM_MS=100,
                         PREPARE_SPRINT_FROM_MS=250)
        for kw in ({}, {"stance": "crouch"}, {"inert": True}, {"hud": False}, {"walks": False},
                   {"dialog_after": 31}, {"deadline_s": 1.0},
                   {"stance": "crouch", "stand_by": "sprint"}, {"stance": "prone", "stand_by": "sprint"},
                   {"stance": "crouch", "sprints": False, "stand_by": "sprint"}):
            kw = dict(kw)
            dls = kw.pop("deadline_s", None)
            sby = kw.pop("stand_by", "crouch")
            game = _FakeGRB(**kw)
            box = {}
            globals().update(_arm=lambda t, a: box.setdefault("guard", _GuardStub()),
                             _plug_pad=lambda guard, steps, out: box.setdefault("pad", _PadStub(game)),
                             open_grabber=lambda method, t: (_PrepGrab(game), []))
            sa = argparse.Namespace(input="pad", interval_ms=50, scale=1, method="fake", need_day=False,
                                    deadline_s=dls, stand_by=sby)
            with tempfile.TemporaryDirectory() as td:
                pout, psteps = {}, []
                try:
                    script_prepare(sa, {"hwnd": None, "pid": 0}, td, psteps, pout)
                    kind = None
                except Abort as e:
                    kind = e.kind
            pad_sent = box["pad"].sent if "pad" in box else []
            prep.append({"abort": kind, "stance": pout.get("prepare", {}).get("stance", {}).get("status"),
                         "presses": [round(s["rel"], 3) for s in pout.get("stance_presses", [])],
                         "b": sum(1 for i, s in enumerate(pad_sent) if "B" in s.get("buttons", [])   # presses:
                                  and (i == 0 or "B" not in pad_sent[i - 1].get("buttons", []))),   # down-edges
                         "end": game.stance,
                         "neutral": not pad_sent or pad_sent[-1] == {}, "unplugged": pout.get("pad_unplugged"),
                         "guard_stopped": box["guard"].stopped,
                         "ls": sum(1 for i, s in enumerate(pad_sent) if "LS" in s.get("buttons", [])
                                   and (i == 0 or "LS" not in pad_sent[i - 1].get("buttons", []))),
                         "sprint": pout.get("stand_sprint"),
                         "nudge": next(({k: v for k, v in st.items() if k in ("ok", "ratio", "why")} for st in psteps
                                        if st.get("name") == "nudge"), None)})
        sf = _FakeGRB().grab()
        up6 = Frame(sf.w, sf.h, sf.data[6 * sf.w * 4:] + sf.data[-6 * sf.w * 4:])   # everything 6 px up
        same = stance_shift([sf], [up6])
    finally:
        globals().update(saved)
    sprep, prep = prep[7:], prep[:7]
    ok("prepare's sprint stand-up on a fake GRB: from a crouch and from prone a held sprint is confirmed on the "
       "minimap (sprint / walk over the line) and ends standing, with no crouch press; a GRB that ignores LS "
       "stops the run (stance_unclear), neutral and unplugged",
       [p["abort"] for p in sprep] == [None, None, "stance_unclear"]
       and [p["stance"] for p in sprep] == ["set", "set", "failed"]
       and [p["end"] for p in sprep] == ["stand", "stand", "crouch"]
       and [p["b"] for p in sprep] == [0, 0, 0] and [p["ls"] for p in sprep] == [1, 1, 1]
       and all(p["sprint"] and p["sprint"]["ratio"] and p["sprint"]["ratio"] >= PREPARE_SPRINT_MIN for p in sprep[:2])
       and sprep[2]["sprint"] and (sprep[2]["sprint"]["ratio"] or 0) < PREPARE_SPRINT_MIN
       and all(p["neutral"] and p["unplugged"] and p["guard_stopped"] for p in sprep),
       runs=[{k: p[k] for k in ("abort", "stance", "end", "b", "ls", "sprint")} for p in sprep])
    ok("prepare on a fake GRB: from standing 2 crouch presses (observed), from a crouch 3 (set), both end "
       "standing; B that does nothing, no HUD, a pad GRB ignores, a dialog between the world check and B, or "
       "the --deadline-s running out over the moves each stop the run, neutral and unplugged; both patches "
       "moving the same way (the camera, no operator) reads 0",
       [p["abort"] for p in prep] == [None, None, "stance_unclear", "not_in_world", "did_not_arrive",
                                      "not_in_world", "deadline"]
       and [p["stance"] for p in prep[:2]] == ["observed", "set"] and [p["b"] for p in prep[:6]] == [2, 3, 1, 0, 0, 0]
       and same["same_way"] and same["rel"] == 0.0
       and [p["end"] for p in prep[:2]] == ["stand", "stand"] and all(p["neutral"] for p in prep)
       and all(p["unplugged"] for p in prep)
       and all(p["guard_stopped"] for p in prep), runs=prep, same_way=same)

    # record: a fake desktop (Steam, Discord, Ubisoft Connect, GRB's splash and window), a fake clock, and
    # input fed to InputLog the way the guard's hooks feed it
    class _Desk:
        EXE = {11: "steam.exe", 12: "discord.exe", 21: "ubisoftconnect.exe", 31: "grb.exe", 32: "grb.exe"}
        RECT = {11: [0, 0, 800, 600], 12: [900, 0, 400, 300], 21: [100, 100, 640, 400], 31: [600, 400, 233, 155],
                32: [0, 0, 320, 240]}

        def __init__(self, script, stop_at=None, stop_file=None, fail=False):
            self.script, self.i, self.n, self.grabbed = script, -1, 0, []
            self.stop_at, self.stop_file, self.fail = stop_at, stop_file, fail

        def tick(self):
            self.i, self.n = min(self.i + 1, len(self.script) - 1), self.n + 1
            if self.n == self.stop_at:
                open(self.stop_file, "w").close()

        def windows(self):
            return [{"hwnd": h, "exe": self.EXE[h], "client": self.RECT[h]} for h in self.script[self.i][1]]

        def foreground(self):
            return self.script[self.i][0]

        def exe_of(self, h):
            return self.EXE.get(h, "")

        def title(self, h):
            return f"window {h}"

        def grab(self, w):
            if self.fail:
                raise OSError("no capture")
            self.grabbed.append(w["hwnd"])
            return self.script[self.i][2].get(w["hwnd"]) or Frame(64, 64, bytes([w["hwnd"], 90, 40, 255]) * 4096)
    flat = Frame(320, 240, bytes([60, 60, 60, 255]) * (320 * 240))
    rscript = ([(11, [11, 12, 21], {})] * 2 + [(21, [12, 21], {})] * 2 + [(31, [21, 31], {})]
               + [(32, [21, 32], {32: title_f})] * 2 + [(12, [12, 32], {32: world_f})]
               + [(32, [32], {32: world_f})] * 6)
    fc = {"t": 0.0}
    fclock = (lambda: fc["t"])

    def fsleep(dt):
        fc["t"] += dt
    cur = {"fg": 32}
    il = InputLog(fg=lambda: cur["fg"], clock=fclock)
    for fg, kind, kw in ((32, "key", {"vk": 0x41}), (21, "key", {"vk": 0x0D}), (12, "key", {"vk": 0x50}),
                         (12, "key", {"vk": 0x53}), (21, "mouse", {"msg": 0x0201, "pt": (420, 300)}),
                         (21, "mouse", {"msg": 0x0201, "pt": (5000, 5000)}),
                         (21, "mouse", {"msg": 0x0200, "pt": (1, 1)}),
                         (21, "mouse", {"msg": 0x020A, "data": 120 << 16, "pt": (420, 300)})):
        cur["fg"] = fg
        il.observe(kind, **kw)
    pad_seq = [0, 0x1000, 0]

    def fake_xi(i, ref):
        if i:
            return 1167                                    # ERROR_DEVICE_NOT_CONNECTED
        ref._obj.Gamepad.wButtons = pad_seq.pop(0) if pad_seq else 0
        return 0
    il._xi, cur["fg"] = fake_xi, 32
    for _ in range(3):
        il.poll_pads()
    held_keys = sorted({e["key"] for e in il.events if e["what"] == "key"})
    seen_g = []                                    # an observing guard: called straight, with made-up events
    og = Guard(mouse=True, observer=lambda kind, **kw: seen_g.append(kind))
    kst, mst = KBDLLHOOKSTRUCT(), MSLLHOOKSTRUCT()
    kst.vkCode = 0x41
    og._kb(0, 0x0100, ctypes.addressof(kst))
    og._ms(0, 0x0200, ctypes.addressof(mst))       # a move: never observed
    og._ms(0, 0x0201, ctypes.addressof(mst))
    guard_quiet = seen_g == ["key", "mouse"] and not (og.real or og.seen_real or og._downs or og._moves)
    rec_runs = []
    with tempfile.TemporaryDirectory() as td:
        d1 = _Desk(rscript)
        r1 = record_loop(d1, os.path.join(td, "r1"), hz=10, world_s=0.25, scale=1, inputs=il,
                         clock=fclock, sleep=fsleep, hooks_ok=lambda: fc["t"] < 0.5)
        files = sorted(os.listdir(os.path.join(td, "r1", "frames")))
        idx = [json.loads(x) for x in open(os.path.join(td, "r1", "index.jsonl"), encoding="utf-8")]
        inl = [json.loads(x) for x in open(os.path.join(td, "r1", "input.jsonl"), encoding="utf-8")]
        fc["t"] = 0.0
        r2 = record_loop(_Desk([(32, [32], {32: title_f})]), os.path.join(td, "r2"), hz=10, max_s=0.5, scale=1,
                         clock=fclock, sleep=fsleep)
        fc["t"] = 0.0
        sf = os.path.join(td, "STOP")
        r3 = record_loop(_Desk([(21, [21], {21: flat})], stop_at=3, stop_file=sf), os.path.join(td, "r3"), hz=10,
                         stop_file=sf, scale=1, clock=fclock, sleep=fsleep)
        fc["t"] = 0.0
        r4 = record_loop(_Desk([(21, [21], {})], fail=True), os.path.join(td, "r4"), hz=10, scale=1,
                         clock=fclock, sleep=fsleep)
        rec_runs = [r1["stopped"], r2["stopped"], r3["stopped"], r4["stopped"]]
    fronts = [e["app"] for e in idx if e["what"] == "front"]
    kept = [(e["what"], e.get("key") or e.get("button"), e.get("app"), e.get("at"), e.get("where"), e.get("delta"))
            for e in inl if e["what"] not in ("input elsewhere",) and not e["what"].startswith("hooks")]
    ok("record: frames of GRB's and Connect's windows only, and only while one of them is in front (Steam or "
       "Discord in front: nothing); a window's unchanged frame isn't saved again; stops at the world (HUD held), "
       "at --max-s, at the stop file, or when every grab fails; the input log names Enter but keeps letters as "
       "'char key', marks input in another app without saying what, keeps a click's position only inside "
       "GRB's or Connect's windows, never keeps a mouse move, and logs pad button edges; the guard, when "
       "observing, keeps nothing itself",
       rec_runs == ["world", "max_s", "stop_file", "capture_failed"] and guard_quiet
       and files == ["00000_00000.2s_ubisoftconnect.png", "00001_00000.4s_grb.png", "00002_00000.5s_grb.png",
                     "00003_00000.8s_grb.png"]
       and fronts == ["other", "ubisoftconnect.exe", "grb.exe", "other", "grb.exe"]
       and r1["world_at_s"] == 0.8 and not {11, 12} & set(d1.grabbed)
       and held_keys == ["Enter", "char key"]
       and kept == [("key", "char key", "grb.exe", None, None, None),
                    ("key", "Enter", "ubisoftconnect.exe", None, None, None),
                    ("click", "left", "ubisoftconnect.exe", [0.5, 0.5], None, None),
                    ("click", "left", "ubisoftconnect.exe", None, "outside GRB's and Connect's windows", None),
                    ("wheel", None, "ubisoftconnect.exe", [0.5, 0.5], None, 120),
                    ("pad", "A", "grb.exe", None, None, None), ("pad", "A", "grb.exe", None, None, None)]
       and [e["up"] for e in inl if e["what"] == "pad"] == [False, True]
       and sum(1 for e in inl if e["what"] == "input elsewhere") == 1
       and sum(1 for e in inl if e["what"].startswith("hooks lost")) == 1
       and r1["input"]["kept"] == {"key": 2, "click": 2, "wheel": 1, "pad": 2},
       runs=rec_runs, guard_quiet=guard_quiet, files=files, fronts=fronts, kept=kept,
       summary={k: r1[k] for k in ("frames", "same_frames", "world_at_s", "ticks")})

    # await-game: a fake desktop plays a launch; Connect is only looked at
    def _cframe(kind):
        w, h = 120, 76
        px = bytearray(b"\x10\x10\x10\xff" * (w * h))
        if kind == "blank":
            return Frame(w, h, bytes(px))
        for y in range(h):
            for x in range(w):
                v = ((x // 6 + y // 5) % 3) * 90 if kind == "splash" else ((x // 9) % 2) * 200 + (y % 7) * 5
                px[(y * w + x) * 4:(y * w + x) * 4 + 3] = bytes((v // 2, v, v))
        return Frame(w, h, bytes(px))
    cframes = {k: _cframe(k) for k in ("blank", "splash", "signin")}
    crefs = {"version": 1, "tool": "grb_drive", "states": {}}
    ref_add(crefs, "splash", cframes["splash"], [[0.0, 0.0, 1.0, 0.3], [0.2, 0.4, 0.6, 0.4]], (16, 9), 0.85, 0.1)

    class _AwDesk:
        def __init__(self, script):
            self.script, self.i = script, 0

        def tick(self):
            self.i += 1

        def windows(self):
            return [dict(w) for w in self.script[min(self.i, len(self.script) - 1)]]

        def grab(self, w):
            return cframes[w["kind"]]

        def pid_of(self, hwnd):
            return 4242 if hwnd == 32 else 1

        def close(self):
            pass
    STEAM = {"hwnd": 1, "exe": "steam.exe", "client": [0, 0, 900, 600], "kind": "blank"}
    LAUNCHER = {"hwnd": 2, "exe": "upc.exe", "client": [0, 0, 1200, 800], "kind": "signin"}

    def _con(kind):
        return {"hwnd": 21, "exe": "upc.exe", "client": [600, 300, 714, 454], "kind": kind}
    GSPL = {"hwnd": 31, "exe": "grb.exe", "client": [700, 380, 466, 310], "kind": "blank"}
    GMAIN = {"hwnd": 32, "exe": "grb.exe", "client": [160, 120, 1584, 861], "kind": "blank"}
    aw_cases = {
        "happy": [[STEAM], [STEAM, _con("blank")]] + [[STEAM, _con("splash")]] * 3 + [[STEAM, GSPL]] * 2
                 + [[STEAM, GMAIN]] * 3,
        "signin": [[STEAM]] + [[STEAM, _con("splash")]] * 2 + [[STEAM, _con("signin")]] * 40,
        "stuck": [[STEAM]] + [[STEAM, _con("splash")]] * 60,
        "launcher": [[STEAM, LAUNCHER]] + [[STEAM, LAUNCHER, GSPL]] * 3 + [[STEAM, LAUNCHER, GMAIN]] * 3,
        "nothing": [[STEAM]] * 30,
        "splash_only": [[STEAM]] + [[STEAM, GSPL]] * 30,
        "signin_beside": [[STEAM]] + [[STEAM, _con("splash")]] * 2 + [[STEAM, _con("signin"), GMAIN]] * 40,
    }
    aw = {}
    with tempfile.TemporaryDirectory() as td:
        for name, script in aw_cases.items():
            fc["t"] = 0.0
            r = await_loop(_AwDesk(script), crefs, os.path.join(td, name), hz=2.0, max_s=12.0, screen_s=3.0,
                           connect_max_s=10.0, clock=fclock, sleep=fsleep)
            aw[name] = (r["stopped"], r.get("pid"), r["connect_states"])
        happy_files = sorted(os.listdir(os.path.join(td, "happy")))
    ok("await-game: read-only from a Steam launch to GRB's main window: Connect's splash and a blank Connect are "
       "fine, another Connect screen held 3 s stops it (connect_screen), Connect up too long stops it "
       "(connect_stuck), a launcher window open before the start is left out, GRB's splash is never handed "
       "over, nothing arriving times out, and GRB's window is never handed over while a Connect sign-in is up",
       aw == {"happy": ("ready", 4242, ["blank", "splash"]), "signin": ("connect_screen", None, ["splash", "unknown"]),
              "stuck": ("connect_stuck", None, ["splash"]), "launcher": ("ready", 4242, []),
              "nothing": ("did_not_arrive", None, []), "splash_only": ("did_not_arrive", None, []),
              "signin_beside": ("connect_screen", None, ["splash", "unknown"])}
       and "connect_01_blank.png" in happy_files and "connect_02_splash.png" in happy_files,
       cases=aw, files=happy_files)

    # the shipped launch paths against their shipped screens; a mouse step takes clicks only
    pdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paths")
    lrefs = refs_load(os.path.join(pdir, "grb-launch-screens.json"))
    shipped, mouse_refused = [], []
    for name in ("launch-to-world-pad.json", "launch-to-charselect-pad.json"):
        try:
            with open(os.path.join(pdir, name), encoding="utf-8") as fh:
                path_check(json.load(fh), lrefs, "pad")
            shipped.append(name)
        except (OSError, ValueError, Abort):
            pass
    for st in ({"id": "m", "expect": ["title"], "input": "mouse", "send": "click:0.5,0.5 ENTER", "until": ["world"]},
               {"id": "p", "expect": ["title"], "send": "click:0.5,0.5", "until": ["world"]},
               {"id": "q", "expect": ["title"], "input": "keys", "send": "wait:10", "until": ["world"]},
               {"id": "u", "expect": ["unknown"], "input": "mouse", "send": "click:0.5,0.5", "until": ["world"]},
               {"id": "v", "expect": ["unknown", "title"], "send": "pad:A:20", "until": ["world"]},
               {"id": "n1", "expect": ["title"], "send": "wait:10", "until": ["world"], "timeout_s": "30"},
               {"id": "n2", "expect": ["title"], "send": "wait:10", "until": ["world"], "retries": 1.5},
               {"id": "n3", "expect": ["title"], "send": "wait:10", "until": ["world"], "stable": 0},
               {"id": "w", "expect": ["title"], "input": "mouse", "send": "mouse:200,0 click:0.5,0.5",
                "until": ["world"]}):
        try:
            path_check({"steps": [st]}, lrefs, "pad")
        except Abort as e:
            mouse_refused.append(e.kind == "usage")
    # a set made at half size from one decimation phase matches the full-size frame at that phase only
    sw, sh = 160, 90
    stripes = bytearray(bytes((0, 0, 0, 255)) * (sw * sh))
    for y in range(sh):
        for x in range(sw):
            v = 230 if (x % 2 == 1 and (x // 8 + y // 6) % 2) else 20      # odd columns carry the picture
            stripes[(y * sw + x) * 4:(y * sw + x) * 4 + 3] = bytes((v, v, v))
    full = Frame(sw, sh, bytes(stripes))
    prefs = {"version": 1, "tool": "grb_drive", "states": {}}
    ref_add(prefs, "odd", full.crop(1, 0, sw - 1, sh).downscale(2), [[0.1, 0.1, 0.8, 0.8]], (16, 9), 0.85, 0.1)
    prefs["frame_size"] = [sw // 2, sh // 2]
    at0 = compare(thumb(full, (0.1, 0.1, 0.8, 0.8), (16, 9), 2, 0, 0), prefs["states"]["odd"]["samples"][0][0])
    phase_ok = classify(full, prefs)["state"] == "odd" and at0[0] < 0.85
    point_ok = parse_seq(["point:0.209,0.159"]) == [("apoint", 0.209, 0.159)]
    try:
        parse_seq(["point:1.5,0.2"])
    except ValueError:
        point_ok = point_ok and True
    else:
        point_ok = False
    try:
        path_check({"steps": [{"id": "h", "expect": ["charselect"], "input": "mouse", "send": "point:0.2,0.15 wait:10",
                               "until": ["charselect_hover"]}]}, lrefs, "pad")
    except Abort:
        point_ok = False
    ok("launch paths: both shipped launch paths check against their shipped screens (character select and its "
       "hover popup included); a mouse step takes click: and point: but refuses keys, a pad step refuses clicks, "
       "\"input\" takes only \"mouse\", a mouse step's relative moves stay small, no step that sends anything "
       "may expect unknown, a step's numbers are "
       "checked (a string, a fractional retries, stable 0), and a full-size frame matches a half-size set at "
       "whichever pixel phase the set was decimated at",
       len(shipped) == 2 and mouse_refused == [True] * 9 and point_ok and phase_ok
       and {"title", "connecting", "loading", "charselect", "charselect_hover", "world"}
       <= set(lrefs.get("states", {})),
       shipped=shipped, refused=mouse_refused, point=point_ok, phase=phase_ok, phase0=[round(v, 3) for v in at0])

    class _Grab:                                   # dry burst: no window, no input, no capture
        def __init__(self, fail_at=None):
            self.i, self.fail_at = 0, fail_at

        def grab(self):
            self.i += 1
            if self.fail_at and self.i >= self.fail_at:
                raise RuntimeError("stub grab failed")
            return Frame(2, 2, bytes(16), time.perf_counter())
    class _TripGuard:                              # a guard that has already seen a real hand on the mouse
        tripped, alive, mouse, ours_kb, ours_ms = True, True, True, 0, 0
        real = [{"kind": "mouse", "msg": 512, "pt": [10, 20], "epoch": 1.0}]

        def pad_moved(self):
            return False

        def stop(self):
            pass
    _tf, _tl, terr, treal = burst(_Grab(), 8, 20, parse_seq(["W:60"]), {"hwnd": None}, True, guard=_TripGuard())
    ta = _abort_from(terr, treal)
    tb = _abort_from({"code": EXIT_NEG, "reason": "x", "kind": "real_input"}, [{"kind": "key"}])
    trips = None
    if IS_WIN:                                     # a trip's record: flags, the sender's mark, how far from ours
        ms = MSLLHOOKSTRUCT()
        ms.pt.x, ms.pt.y = 503, 257
        trips = [_mouse_trip("mouse", 0x0200, ms, (499, 257)),
                 _key_trip("key-injected", 0x0100, KBDLLHOOKSTRUCT(176, 0, 0x10, 0, 0))]
    warp = None
    saved_cp = _cursor_pos
    globals()["_cursor_pos"] = lambda: (499, 257)  # the real cursor: where our point is, unless a case moves it
    if IS_WIN:                                     # the zero-move exception, fed made-up events (never started)
        def _ev(g, wp, x, y, flags=0, extra=0):
            e = MSLLHOOKSTRUCT()
            e.pt.x, e.pt.y, e.flags, e.dwExtraInfo = x, y, flags, extra
            return g._ms(0, wp, ctypes.addressof(e))

        def _wg():                                 # a guard whose last event was our own marked move to (499, 257)
            g = Guard(mouse=True)
            _ev(g, 0x0200, 499, 257, 0x01, MARK)
            return g

        def _res(g):
            return (g.seen_real, g.warps_ignored, [r["kind"] for r in g.real])
        w1 = _wg()                                 # three zero-moves at our point, 0.2 s on: ignored
        for _ in range(3):
            _ev(w1, 0x0200, 499, 257)
        w2 = _wg()                                 # 1 px moves at and around our point: a hand (3 in 0.25 s)
        for x in (500, 499, 500):
            _ev(w2, 0x0200, x, 257)
        w3 = _wg()                                 # a move away, then zero-moves there: not our point
        for _ in range(3):
            _ev(w3, 0x0200, 600, 300)
        w4 = _wg()                                 # zero-moves at our point, 6 s after our move: too late
        w4.last_ours_t -= 6.0
        for _ in range(3):
            _ev(w4, 0x0200, 499, 257)
        w5 = _wg()                                 # a button, the wheel and a key at our point: always a trip
        _ev(w5, 0x0201, 499, 257)
        _ev(w5, 0x020A, 499, 257)
        kd = KBDLLHOOKSTRUCT()
        kd.vkCode = 0x41
        w5._kb(0, 0x0100, ctypes.addressof(kd))
        w6 = _wg()                                 # past the cap: the 21st trips
        for _ in range(Guard.WARP_CAP + 1):
            _ev(w6, 0x0200, 499, 257)
        w7 = _wg()                                 # in a blip: held back as every move is, but not a trip
        w7.swallow_until = time.perf_counter() + 1.0
        held7 = _ev(w7, 0x0200, 499, 257)
        w8 = _wg()                                 # a foreign injected move at our point: as before (no trip
        _ev(w8, 0x0200, 499, 257, 0x01, 0)         # outside a blip), and not counted as a warp
        globals()["_cursor_pos"] = lambda: (600, 300)
        w9 = _wg()                                 # the hook's point says "no move", the cursor is elsewhere:
        for _ in range(3):                         # a stale point or a pinned cursor, counted as before
            _ev(w9, 0x0200, 499, 257)
        globals()["_cursor_pos"] = lambda: (499, 257)
        w10 = _wg()                                # switched off (background mode, between blips)
        w10.warp_ok = False
        for _ in range(3):
            _ev(w10, 0x0200, 499, 257)
        warp = [_res(w) for w in (w1, w2, w3, w4, w5, w6, w7, w8, w9, w10)] + [held7, w1.warps[:1],
                [(mv["pt"], mv["from_last_px"]) for mv in (w2.real[0].get("moves", []) if w2.real else [])],
                arm_warp, blip_warp]
        _GUARDS[:] = [g for g in _GUARDS if g not in (w1, w2, w3, w4, w5, w6, w7, w8, w9, w10)]   # not emit's
    globals()["_cursor_pos"] = saved_cp
    ok("the zero-move exception: zero-moves at our point within 5 s are ignored (kept as ignored_warp); a 1 px "
       "move, a zero-move elsewhere or 6 s late counts as before (3 in 0.25 s trip, the trip keeping all 3 moves "
       "and how far each moved); a button, the wheel and a key always trip; the 21st warp trips (mouse-warp-cap); "
       "in a blip a warp is held back, not tripped; a foreign injected move is not a warp; with the real cursor "
       "elsewhere, or switched off (background mode between blips: off after _keeper_arm and after a blip, on "
       "inside it), zero-moves count as before",
       warp is None or (warp[0] == (0, 3, []) and warp[1] == (1, 0, ["mouse"]) and warp[2] == (1, 0, ["mouse"])
                        and warp[3] == (1, 0, ["mouse"]) and warp[4][0] == 3 and warp[4][1] == 0
                        and warp[4][2] == ["mouse", "mouse", "key"]
                        and warp[5] == (1, 21, ["mouse-warp-cap"]) and warp[6] == (0, 1, []) and warp[7] == (0, 0, [])
                        and warp[8] == (1, 0, ["mouse"]) and warp[9] == (1, 0, ["mouse"])
                        and warp[10] == 1 and warp[11][0]["what"] == "ignored_warp" and warp[11][0]["pt"] == [499, 257]
                        and warp[12] == [([500, 257], 1.0), ([499, 257], 1.0), ([500, 257], 1.0)]
                        and warp[13] is False and warp[14] == [True, False]),
       cases=warp)

    ok("abort details: a burst's real_input keeps the guard's events (device, position, time) for run.json, and "
       "the guard's own record fills in when the error carries none (prepare's 10:35 abort had none); a trip "
       "records flags, the sender's mark and how far a mouse event was from our last point",
       terr.get("kind") == "real_input" and ta.kind == "real_input" and ta.extra.get("real") == _TripGuard.real
       and tb.extra.get("real") == [{"kind": "key"}]
       and (trips is None or (trips[0]["from_ours_px"] == 4.0 and trips[0]["pt"] == [503, 257]
                              and trips[1]["vk"] == 176 and trips[1]["flags"] == 0x10 and trips[1]["extra"] == 0)),
       err=terr, extra=ta.extra, trips=trips)
    dseq = parse_seq(["#a wait:120 #b W:60 #c wait:80"])
    w0 = time.time()
    fr, dlog, derr, _r = burst(_Grab(), 20, 20, dseq, {"hwnd": None}, True)
    w1 = time.time()
    dsp = phase_spans(dlog)
    seq_end = next((e["t_ms"] for e in dlog if e["what"] == "end"), None)
    rnd = 0.0005                     # phase_spans rounds to the ms: a first mark within 0.5 ms of w0 can round
    ok("phases: a dry burst logs the anchor beside t0 and an end mark; spans in order, inside the burst",
       not derr and [p["name"] for p in dsp] == ["a", "b", "c"]          # below it (12 in 60 runs before this)
       and all(x["end_epoch"] == y["start_epoch"] for x, y in zip(dsp, dsp[1:]))
       and w0 - rnd <= dsp[0]["start_epoch"] <= dsp[-1]["end_epoch"] <= w1 + rnd
       and seq_end is not None and seq_end >= 230
       and abs(dsp[-1]["end_epoch"] - (log_anchor(dlog) + seq_end / 1000)) < 0.002,
       spans=dsp, error=derr or None)
    kept = []
    try:
        burst(_Grab(fail_at=6), 20, 20, dseq, {"hwnd": None}, True, input_log=kept)
        ok("phases: a capture failure mid-sequence keeps the phases up to the abort", False)
    except RuntimeError:
        ksp = phase_spans(kept)
        kend = [e for e in kept if e["what"] == "end"]
        ok("phases: a capture failure mid-sequence keeps the phases up to the abort",
           1 <= len(ksp) < 3 and ksp[0]["name"] == "a" and len(kend) == 1
           and kend[0]["aborted"] == "capture_failed" and ksp[-1]["end_epoch"] >= ksp[-1]["start_epoch"],
           spans=ksp, end=kend)

    if not IS_WIN:
        skip("windows parts", "not Windows")
        return checks
    if no_window:
        skip("windows parts", "--no-window: logic checks only, no window, focus, input or capture")
        return checks
    running = grb_running()
    if running and not force_window:
        skip("windows parts", f"GRB is running (pid {running}): the selftest won't pop a window or take focus "
                              "from a live session (--force-window to override)")
        return checks
    # -- a real window in a child process (as GRB is): input, then capture ----------------------
    names = ["W", "A", "LSHIFT", "SPACE", "UP", "ESC"]

    def _focus_child(info):
        return info.get("focused") and foreground() == info["hwnd"] or take_focus(info["hwnd"])
    if no_input:
        skip("swallow mode never sticks", "--no-input")
    else:
        ns = _never_stick(_focus_child)
        ok("swallow mode never sticks: an unmarked F24 is held back while a guard swallows, and reaches the "
           "window again after the swallowing process is killed, after its hook stalls past LowLevelHooksTimeout, "
           "and after an exception inside a blip", all(ns.get(n, {}).get("f24_downs") == 1 for n in ("kill", "blip"))
           and ns.get("stall", {}).get("f24_downs") == 2 and ns.get("blip", {}).get("swallowing_after") is False,
           cases=ns)
    want = [(SCANCODES[n][0], int(SCANCODES[n][1])) for n in names]

    def focus_child(info):
        return info.get("focused") and foreground() == info["hwnd"] or take_focus(info["hwnd"])

    def type_into(hwnd):
        guard = Guard()
        guard.start()
        keys = Keys(hwnd, guard)
        try:
            for n in names:
                keys.key(n, True)
                time.sleep(0.04)
                keys.key(n, False)
                time.sleep(0.04)
            keys.mouse(7, 0)
            time.sleep(0.03)
            keys.mouse(-7, 0)
            time.sleep(0.05)
            keys.key("W", True, vk=True)                 # the A/B: a virtual-key-only W, no scan code
            time.sleep(0.04)
            keys.key("W", False, vk=True)
            time.sleep(0.08)
            return guard, None
        except Abort as e:
            keys.release_all()
            return guard, e.reason
        finally:
            guard.stop()

    child = _Child("window")
    try:
        info = child.info
        ok("child test window up, raw input registered", info.get("raw_ok"), hwnd=info.get("hwnd"))
        guard = None
        if no_input:
            skip("input", "--no-input")
        elif not focus_child(info):
            skip("input", f"could not bring the test window to the front (foreground={foreground()})")
        else:
            guard, stopped = type_into(info["hwnd"])
            if stopped:
                skip("input", f"stopped: {stopped} (keyboard/mouse used, or focus moved; re-run)")
                guard = None
        # capture: the child's window is topmost on its monitor, painted in four known colours
        tinfo = window_info(info["hwnd"])
        x, y, w, h = tinfo["client"]
        probes = {"tl": (w // 4, h // 4), "tr": (3 * w // 4, h // 4), "bl": (w // 4, 3 * h // 4),
                  "br": (3 * w // 4, 3 * h // 4)}
        for m in METHODS:
            try:
                g, _ = open_grabber(m, tinfo)
                t = time.perf_counter()
                for _ in range(5):
                    f = g.grab()
                ms = (time.perf_counter() - t) * 200
                g.close()
                got = {k: f.rgb(*xy) for k, xy in probes.items()}
                good = all(max(abs(a - b) for a, b in zip(got[k], TestWindow.COLORS[k])) <= 12 for k in got)
                ok(f"capture {m}: four quadrants read back", good and (f.w, f.h) == (w, h),
                   size=[f.w, f.h], ms_per_frame=round(ms, 1), got=None if good else got)
                if keep_dir and good:
                    png_write(os.path.join(keep_dir, f"selftest_{m}.png"), f)
            except (OSError, Abort) as e:
                ok(f"capture {m}: four quadrants read back", False, error=getattr(e, "reason", str(e)))
    finally:
        ev = child.finish()
    if guard is not None:
        got_wm = [(e["sc"], e["ext"]) for e in ev["keydown"]]
        ok("SendInput scan codes -> WM_KEYDOWN (scan code + E0 flag)", got_wm[:len(want)] == want, got=got_wm)
        kb_down = [e for e in ev["raw_kb"] if not e["flags"] & 1]
        got_raw = [(e["make"], int(bool(e["flags"] & 2))) for e in kb_down]
        ok("SendInput scan codes -> raw input WM_INPUT (MakeCode + RI_KEY_E0)", got_raw[:len(want)] == want,
           got=got_raw, device_handles=sorted({e["device"] for e in ev["raw_kb"]}),
           extra_info=sorted({hex(e["extra"]) for e in ev["raw_kb"]}))
        vk_wm = ev["keydown"][len(want):]
        vk_raw = kb_down[len(want):]
        checks.append({"name": "info: a virtual-key-only W (no scan code)", "ok": True,
                       "wm_keydown": vk_wm, "raw_input": vk_raw})
        mx = [e["dx"] for e in ev["raw_mouse"]]
        ok("SendInput relative mouse -> raw input lLastX", mx == [7, -7], got=mx)
        ok("guard counts our own events and no real ones", guard.ours == 2 * len(names) + 4 and not guard.real,
           ours=guard.ours, real=len(guard.real), other_injected=guard.other)
    if no_input:
        return checks
    # DirectInput in its own round: it takes over its process's keyboard raw-input registration
    child = _Child("di")
    try:
        info = child.info
        if info.get("di_error"):
            ok("DirectInput8 keyboard opened", False, error=info["di_error"])
            return checks
        if not focus_child(info):
            skip("DirectInput", "could not bring the test window to the front")
            return checks
        _guard, stopped = type_into(info["hwnd"])
    finally:
        ev = child.finish()
    if stopped:
        skip("DirectInput", f"stopped: {stopped}")
        return checks
    seen = [tuple(t) for t in ev["di"]]
    expect_di = [x for n in names for x in ((dik(n), True), (dik(n), False))]
    ok("SendInput scan codes -> DirectInput8 GetDeviceState (down, then up)", seen[:len(expect_di)] == expect_di,
       got=seen[:len(expect_di)])
    checks.append({"name": "info: a virtual-key-only W as DirectInput8 saw it", "ok": True,
                   "transitions": seen[len(expect_di):]})
    return checks


class _Child:
    """The selftest's target window, in a second process (as GRB's window is)."""

    def __init__(self, mode):
        import subprocess
        self.p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--selftest-child", mode],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self._dog = threading.Timer(30.0, self.p.kill)
        self._dog.start()
        line = self.p.stdout.readline()
        self.info = json.loads(line) if line.strip() else {"error": "child died"}

    def finish(self):
        try:
            self.p.stdin.write("STOP\n")
            self.p.stdin.flush()
            line = self.p.stdout.readline()
            self.p.wait(10)
            return json.loads(line) if line.strip() else {"keydown": [], "raw_kb": [], "raw_mouse": [], "di": []}
        finally:
            self._dog.cancel()


def _f24_unmarked():
    """F24 down and up through SendInput, without our mark (so a guard sees it as someone else's): a key no
    app binds, for the never-stick checks."""
    for up in (False, True):
        inp = INPUT(type=1)
        inp.u.ki = KEYBDINPUT(0x87, 0, 0x0002 if up else 0, 0, 0)
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(0.03)


def _never_stick(focus_child):
    """Swallow mode can never stick (the hub's requirement, notes §3.4): with the tool's own test window in
    front, an unmarked F24 is held back while a guard swallows, and reaches the window again after
    (1) the swallowing process is killed (TerminateProcess), (2) its hook stalls past LowLevelHooksTimeout,
    (3) an exception inside a blip. Real hooks and a real desktop: the window round only. Keyboard only;
    each swallow lasts under 3 s, during which the maintainer's keys are held back too."""
    import subprocess
    res = {}
    for name in ("kill", "stall", "blip"):
        child = _Child("window")
        info = child.info
        sw = None
        try:
            if "error" in info or not focus_child(info):
                res[name] = {"skipped": "no test window in front"}
                continue
            if name in ("kill", "stall"):
                sw = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--selftest-child", f"swallow-{name}"],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
                ready = json.loads(sw.stdout.readline() or "{}")
                if not ready.get("ok"):
                    res[name] = {"skipped": "the swallowing child's guard didn't start"}
                    continue
                _f24_unmarked()                       # held back (kill), or let through after the hook times out (stall)
                time.sleep(0.3 if name == "kill" else 1.5)
                if name == "kill":
                    sw.kill()                         # TerminateProcess: no Python runs in the child
                    sw.wait(5)
                _f24_unmarked()                       # must reach the window now
                time.sleep(0.3)
            else:
                g = Guard(mouse=False)
                if not g.start():
                    res[name] = {"skipped": "guard didn't start"}
                    continue
                k = Keys(info["hwnd"], g, dry=False)
                k.background = True
                try:
                    def _boom():
                        _f24_unmarked()               # held back: the blip is swallowing
                        time.sleep(0.2)
                        raise RuntimeError("boom inside the blip")
                    try:
                        k.blip(_boom, wait_s=20.0, cursor_back=False)   # a keyboard-only guard: leave the pointer
                    except RuntimeError:
                        pass
                    after = g.swallowing()
                    _f24_unmarked()                   # must reach the window now
                    time.sleep(0.3)
                finally:
                    g.stop()
                res[name] = {"swallowing_after": after}
        finally:
            if sw is not None and sw.poll() is None:
                sw.kill()
            ev = child.finish()
        f24 = [e for e in ev.get("keydown", []) if e.get("vk") == 0x87]
        res.setdefault(name, {}).update(f24_downs=len(f24))
    return res


def selftest_child(mode):
    """Child side: a test window (and a DirectInput keyboard) that records what arrives, until STOP. The
    swallow-kill and swallow-stall modes instead hold a swallowing guard (keyboard only) until killed or
    STOP: the never-stick checks."""
    if mode.startswith("swallow-"):
        g = Guard(mouse=False)
        if mode == "swallow-stall":
            g.stall_s = 1.5                           # longer than LowLevelHooksTimeout (at most 1 s)
        started = g.start()
        g.swallow(3.0)
        print(json.dumps({"ok": started, "pid": os.getpid()}), flush=True)
        sys.stdin.readline()
        g.stop()
        return EXIT_OK
    tw = TestWindow(register_raw=(mode == "window"))
    info = {"hwnd": tw.hwnd, "raw_ok": tw.raw_ok}
    di = None
    if mode == "di":
        try:
            di = DIKeyboard(tw.hwnd)
        except OSError as e:
            info["di_error"] = str(e)
    tw.pump(250)
    info["focused"] = take_focus(tw.hwnd)
    print(json.dumps(info), flush=True)
    stop = threading.Event()
    threading.Thread(target=lambda: (sys.stdin.readline(), stop.set()), daemon=True).start()
    trans, prev = [], (di.state() if di else None)
    while not stop.is_set():
        tw.pump(3)
        if di:
            s = di.state()
            if s and prev and s != prev:
                trans += [(i, bool(s[i] & 0x80)) for i in range(256) if (s[i] ^ prev[i]) & 0x80]
            prev = s or prev
    if di:
        di.close()
    ev = dict(tw.ev, di=trans)
    tw.close()
    print(json.dumps(ev), flush=True)
    return EXIT_OK


# --------------------------------------------------------------------------- CLI (harness contract v1)

# The kilt test's motion, from "world loaded", camera behind the operator. Phases label the frames;
# the hem metric's position statistics use the still ones (stand, stop, settle, settle2) only.
KILT_MOTION = ("#stand wait:3000 #walk W:2000 #stop wait:2000 #sprint LSHIFT+W:3000 #settle wait:3500 "
               "#turn mouse:500,0 wait:1200 mouse:-500,0 #settle2 wait:2000")
# The same motion and phase names from the virtual pad (--input pad). Live 2026-12-03 (notes §1.8): the
# left stick full forward walked, the right stick at 20000 for 0.8 s each way turned and came back.
# Sprint: LS held with the stick from a standstill did NOT sprint, live 2026-12-03 (notes §1.12: the
# minimap scrolled at the walk's pace; the operator was crouched). Now the stick goes forward first, and
# 0.6 s into the move LS goes down and stays down with the stick to 3 s (a chain: no neutral between).
# Launch-era lists disagree on L3: "Press: Sprint" (Shacknews) or "(hold) Sprint" (Gamepressure); a hold
# begins with the press, so it covers both. SPRINT_CLICK is the other reading, for --sequence. That GRB
# sprints on either: inferred, not yet seen live (notes §1.13).
SPRINT_HOLD = "pad:ls=0,32767:600/ls=0,32767+LS:2400"
SPRINT_CLICK = "pad:ls=0,32767:600/ls=0,32767+LS:150/ls=0,32767:2250"
KILT_MOTION_PAD = ("#stand wait:3000 #walk pad:ls=0,32767:2000 #stop wait:2000 "
                   f"#sprint {SPRINT_HOLD} "
                   "#settle wait:3500 #turn pad:rs=20000,0:800 pad:rs=-20000,0:800 #settle2 wait:2000")
INPUTS = ("keys", "pad")

CTX = {"pid": None, "run_dir": None, "granted": None}


def log(*parts):
    """Human text goes to stderr; stdout carries only the one JSON object."""
    print("[grb_drive]", *parts, file=sys.stderr, flush=True)


def _box(s):
    v = [int(round(float(t))) for t in s.split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("want x,y,w,h")
    return tuple(v)


def _fbox(s):
    v = [float(t) for t in s.split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("want fx,fy,fw,fh (fractions of the client area)")
    return v


# --------------------------------------------------------------------------- record (a launch, by hand)

RECORD_EXES = GRB_EXES + ("upc.exe", "ubisoftconnect.exe", "uplaywebcore.exe")   # GRB, and Ubisoft Connect
RECORD_HZ, RECORD_MAX_S, RECORD_WORLD_S = 3.0, 600.0, 3.0
RECORD_MIN_PX = 64                  # a window smaller than this either way (a tray stub, a tooltip) is skipped
RECORD_MAX_FRAMES = 4000            # a ceiling on files, whatever --max-s says
RECORD_CAPTURE_FAILS = 10           # ticks in a row with every grab failing: stop

# What the input log may name. Every other key (letters, digits, punctuation, the numpad) is "char key".
NAV_KEYS = {0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x10: "Shift", 0x11: "Ctrl", 0x12: "Alt",
            0x13: "Pause", 0x14: "CapsLock", 0x1B: "Esc", 0x20: "Space", 0x21: "PageUp", 0x22: "PageDown",
            0x23: "End", 0x24: "Home", 0x25: "Left", 0x26: "Up", 0x27: "Right", 0x28: "Down",
            0x2C: "PrintScreen", 0x2D: "Insert", 0x2E: "Delete", 0x5B: "LWin", 0x5C: "RWin", 0x5D: "Menu",
            0xA0: "LShift", 0xA1: "RShift", 0xA2: "LCtrl", 0xA3: "RCtrl", 0xA4: "LAlt", 0xA5: "RAlt",
            **{0x70 + i: f"F{i + 1}" for i in range(24)}}
MOUSE_BUTTONS = {0x0201: ("left", False), 0x0202: ("left", True), 0x0204: ("right", False), 0x0205: ("right", True),
                 0x0207: ("middle", False), 0x0208: ("middle", True), 0x020B: ("x", False), 0x020C: ("x", True)}
PAD_BITS = {0x0001: "UP", 0x0002: "DOWN", 0x0004: "LEFT", 0x0008: "RIGHT", 0x0010: "START", 0x0020: "BACK",
            0x0040: "LS", 0x0080: "RS", 0x0100: "LB", 0x0200: "RB", 0x1000: "A", 0x2000: "B", 0x4000: "X",
            0x8000: "Y"}


def key_name(vk):
    """All the input log may keep of a key: its name if it is a navigation key, else "char key"."""
    return NAV_KEYS.get(vk, "char key")


class InputLog:
    """What the maintainer presses while `record --log-input` runs, scoped (notes §3.2).

    Fed by the guard's own hooks through Guard(observer=InputLog.observe), which only observe: the
    hooks always pass every event on. Redaction happens here, in the hook callback: a key is kept as
    key_name(vk), so which character key was pressed never leaves the callback; mouse moves never
    reach it. XInput is polled for button edges (no sticks, no triggers). Every event carries the
    foreground window of its moment; record_loop() keeps it only when that window belongs to GRB or
    Ubisoft Connect, and a click's position only when it falls inside one of their windows."""

    def __init__(self, xinput=None, fg=None, clock=time.perf_counter, poll_s=0.016):
        import collections
        self.events = collections.deque()
        self._xi, self._fg, self._clock, self.poll_s = xinput, fg or foreground, clock, poll_s
        self._stop = threading.Event()
        self._t = None
        self.pads, self._skip = {}, {}

    def observe(self, kind, vk=0, up=False, msg=0, pt=None, data=0, injected=False, ours=False):
        """Called on the hook thread: small and quick. No key identity survives this function."""
        t, fg = self._clock(), self._fg()
        if kind == "key":
            self.events.append({"t": t, "what": "key", "key": key_name(vk), "up": bool(up),
                                "injected": bool(injected), "fg": fg})
        elif kind == "mouse" and msg in MOUSE_BUTTONS:
            b, u = MOUSE_BUTTONS[msg]
            self.events.append({"t": t, "what": "click", "button": b, "up": u, "pt": pt,
                                "injected": bool(injected), "fg": fg})
        elif kind == "mouse" and msg in (0x020A, 0x020E):                 # WM_MOUSEWHEEL, WM_MOUSEHWHEEL
            self.events.append({"t": t, "what": "wheel", "axis": "h" if msg == 0x020E else "v",
                                "delta": ctypes.c_short((data >> 16) & 0xFFFF).value, "pt": pt,
                                "injected": bool(injected), "fg": fg})

    def poll_pads(self):
        """One XInput pass: an event per button that changed. A slot's first reading is its baseline."""
        if not self._xi:
            return
        now = self._clock()
        for i in range(4):
            if self._skip.get(i, 0.0) > now:
                continue
            st = XINPUT_STATE()
            if self._xi(i, ctypes.byref(st)):                             # not connected: look again in 2 s
                self._skip[i] = now + 2.0
                self.pads.pop(i, None)
                continue
            b, prev = st.Gamepad.wButtons, self.pads.get(i)
            self.pads[i] = b
            if prev is None or b == prev:
                continue
            fg = self._fg()
            for bit, name in PAD_BITS.items():
                if (b ^ prev) & bit:
                    self.events.append({"t": now, "what": "pad", "button": name, "up": not b & bit, "slot": i,
                                        "fg": fg})

    def _run(self):
        while not self._stop.wait(self.poll_s):
            self.poll_pads()

    def start(self):
        if self._xi:
            self._t = threading.Thread(target=self._run, daemon=True)
            self._t.start()

    def stop(self):
        self._stop.set()
        if self._t:
            self._t.join(1.0)

    def drain(self):
        out = []
        while self.events:
            out.append(self.events.popleft())
        return out


class LiveDesk:
    """The real desktop, for record: visible top-level windows, the foreground window, and a crop of a
    window's client area from a whole-monitor grab (DXGI duplication per monitor, BitBlt if that fails).
    It creates no window, takes no focus and sends nothing."""

    def __init__(self, method="auto"):
        self.method = method
        self._exe, self._grab, self._frame = {}, {}, {}
        self.fallbacks = {}
        self._dwm = None

    def exe_of(self, hwnd):
        if not hwnd:
            return ""
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in self._exe:
            img = proc_image(pid.value)
            self._exe[pid.value] = os.path.basename(img).lower() if img else ""
        return self._exe[pid.value]

    def _cloaked(self, hwnd):
        if self._dwm is None:
            try:
                f = ctypes.WinDLL("dwmapi").DwmGetWindowAttribute
                f.restype, f.argtypes = HRESULT, [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
                self._dwm = f
            except (OSError, AttributeError):
                self._dwm = False
        if not self._dwm:
            return False
        v = ctypes.c_int(0)
        return self._dwm(hwnd, 14, ctypes.byref(v), 4) >= 0 and v.value != 0      # DWMWA_CLOAKED

    def windows(self):
        """Every visible, uncloaked, unminimised top-level window: hwnd, exe and client rect (no titles)."""
        out = []
        for h in top_windows():
            if user32.IsIconic(h) or self._cloaked(h):
                continue
            c = client_rect_screen(h)
            if c[2] >= RECORD_MIN_PX and c[3] >= RECORD_MIN_PX:
                out.append({"hwnd": h, "exe": self.exe_of(h), "client": c})
        return out

    def pid_of(self, hwnd):
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return pid.value

    def title(self, hwnd):
        buf = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, buf, 256)
        return buf.value

    def foreground(self):
        return foreground()

    def tick(self):
        self._frame = {}

    def _open(self, key):
        l, t, r, b = key
        rect = (l, t, r - l, b - t)
        if self.method == "bitblt":
            g = GdiGrabber(rect)
        else:
            try:
                g = DxgiGrabber(rect)
            except OSError as e:
                if self.method == "dxgi":
                    raise
                self.fallbacks[str(list(key))] = f"dxgi: {e}"
                g = GdiGrabber(rect)
        self._grab[key] = g
        return g

    def grab(self, win):
        """The window's client area as seen on screen (what covers it included), or None when too
        little of it is on its monitor. One grab per monitor per tick."""
        mi = MONITORINFOEXW()
        mi.cbSize = ctypes.sizeof(mi)
        user32.GetMonitorInfoW(user32.MonitorFromWindow(win["hwnd"], 2), ctypes.byref(mi))
        key = tuple(_rect(mi.rcMonitor))
        f = self._frame.get(key)
        if f is None:
            g = self._grab.get(key) or self._open(key)
            try:
                f = g.grab()
            except OSError as e:
                if g.name != "dxgi" or self.method == "dxgi":
                    raise
                g.close()                                                 # DXGI gave up mid-run: BitBlt from now
                self.fallbacks[str(list(key))] = f"dxgi mid-run: {e}"
                g = self._grab[key] = GdiGrabber((key[0], key[1], key[2] - key[0], key[3] - key[1]))
                f = g.grab()
            self._frame[key] = f
        x, y, w, h = win["client"]
        x0, y0, x1, y1 = max(x, key[0]), max(y, key[1]), min(x + w, key[2]), min(y + h, key[3])
        if x1 - x0 < RECORD_MIN_PX or y1 - y0 < RECORD_MIN_PX:
            return None
        return f.crop(x0 - key[0], y0 - key[1], x1 - x0, y1 - y0)

    def close(self):
        for g in self._grab.values():
            g.close()
        self._grab = {}


def record_loop(desk, out_dir, hz=RECORD_HZ, max_s=RECORD_MAX_S, world_s=RECORD_WORLD_S, stop_file=None,
                scale=2, inputs=None, exes=RECORD_EXES, clock=time.perf_counter, sleep=time.sleep,
                max_frames=RECORD_MAX_FRAMES, hooks_ok=None):
    """Watch the desktop until GRB's world shows, and keep what a menu path needs: frames of GRB's and
    Ubisoft Connect's windows, and (with `inputs`) what the maintainer pressed, both scoped.

    Every 1/hz s: if a window of GRB or Connect is in front, each of their windows is cropped from the
    screen and saved (half size by default) as frames/NNNNN_<t>s_<exe>.png, unless it is the same as
    that window's last frame; with another app in front, nothing is saved at all. Stops when GRB's
    largest window shows the HUD minimap for world_s in a row ("world"), when stop_file appears, at
    max_s, at max_frames, on Ctrl+C, or when every grab fails RECORD_CAPTURE_FAILS ticks in a row.
    index.jsonl has a line per saved frame and per change of the app in front; input.jsonl the kept
    input. Returns the summary."""
    exes = tuple(e.lower() for e in exes)
    fdir = os.path.join(out_dir, "frames")
    os.makedirs(fdir, exist_ok=True)
    idx = open(os.path.join(out_dir, "index.jsonl"), "w", encoding="utf-8")
    inp = open(os.path.join(out_dir, "input.jsonl"), "w", encoding="utf-8") if inputs is not None else None
    t0, e0 = clock(), time.time()
    last, wins_seen, front = {}, {}, None
    n = same = ticks = other_ticks = fails = 0
    world_since = world_at = None
    kept = {"key": 0, "click": 0, "wheel": 0, "pad": 0}
    elsewhere = 0
    hooks_lost_at = None
    stopped = None

    def line(fh, obj):
        fh.write(json.dumps(obj) + "\n")

    def at_s():
        return round(clock() - t0, 3)

    def scope_inputs(allowed):
        nonlocal elsewhere
        noted = False
        for ev in inputs.drain():
            app = desk.exe_of(ev["fg"])
            t = round(ev["t"] - t0, 3)
            if app not in exes:
                if not noted:                     # input in another app: that there was some, nothing more
                    line(inp, {"t": t, "what": "input elsewhere"})
                    noted = True
                    elsewhere += 1
                continue
            rec = {"t": t, "what": ev["what"], "app": app}
            if ev["what"] == "key":
                rec.update(key=ev["key"], up=ev["up"], injected=ev["injected"])
            elif ev["what"] == "pad":
                rec.update(button=ev["button"], up=ev["up"], slot=ev["slot"])
            else:
                rec.update({k: ev[k] for k in ("button", "up", "axis", "delta") if k in ev}, injected=ev["injected"])
                x, y = ev["pt"] or (None, None)

                def inside(w):
                    cx, cy, cw, ch = w["client"]
                    return x is not None and cx <= x < cx + cw and cy <= y < cy + ch
                hit = next((w for w in allowed if inside(w)), None)
                if hit:
                    c = hit["client"]
                    rec.update(window=hit["exe"], at=[round((x - c[0]) / c[2], 4), round((y - c[1]) / c[3], 4)])
                else:
                    rec["where"] = "outside GRB's and Connect's windows"
            kept[ev["what"]] += 1
            line(inp, rec)

    try:
        while True:
            now = clock() - t0
            if stop_file and os.path.exists(stop_file):
                stopped = "stop_file"
                break
            if now >= max_s:
                stopped = "max_s"
                break
            if n >= max_frames:
                stopped = "max_frames"
                break
            ticks += 1
            desk.tick()
            allowed = [w for w in desk.windows() if w["exe"] in exes]
            fg = desk.foreground()
            app = desk.exe_of(fg)
            in_front = app if app in exes else "other"
            if in_front != front:
                line(idx, {"t": round(now, 3), "what": "front", "app": in_front})
                front = in_front
            if in_front == "other":
                other_ticks += 1
                world_since = None
            else:
                grb = max((w for w in allowed if w["exe"] in GRB_EXES), key=lambda w: w["client"][2] * w["client"][3],
                          default=None)
                tried = ok = 0
                for w in allowed:
                    tried += 1
                    try:
                        f = desk.grab(w)
                    except OSError as e:
                        line(idx, {"t": round(now, 3), "what": "grab failed", "exe": w["exe"], "error": str(e)})
                        continue
                    ok += 1
                    if f is None:
                        continue
                    f = f.downscale(scale) if scale > 1 else f
                    key = (f.w, f.h, f.sig())
                    h = w["hwnd"]
                    if h not in wins_seen:
                        wins_seen[h] = {"exe": w["exe"], "title": desk.title(h), "size": w["client"][2:],
                                        "first_t": round(now, 3), "frames": 0}
                    if last.get(h) == key:
                        same += 1
                    else:
                        last[h] = key
                        name = f"{n:05d}_{now:07.1f}s_{w['exe'].rsplit('.', 1)[0]}.png"
                        png_write(os.path.join(fdir, name), f)
                        n += 1
                        wins_seen[h]["frames"] += 1
                        line(idx, {"t": round(now, 3), "what": "frame", "file": name, "exe": w["exe"], "hwnd": h,
                                   "title": wins_seen[h]["title"], "client": w["client"], "front": h == fg})
                    if grb is not None and h == grb["hwnd"]:
                        if minimap(f)["seen"]:
                            world_since = now if world_since is None else world_since
                        else:
                            world_since = None
                fails = fails + 1 if tried and not ok else 0
                if fails >= RECORD_CAPTURE_FAILS:
                    stopped = "capture_failed"
                    break
                if grb is None:
                    world_since = None
                if world_since is not None and now - world_since >= world_s:
                    world_at = round(world_since, 3)
                    line(idx, {"t": round(now, 3), "what": "world", "since": world_at})
                    stopped = "world"
                    break
            if inputs is not None:
                scope_inputs(allowed)
                if hooks_ok is not None and not hooks_ok() and hooks_lost_at is None:
                    hooks_lost_at = round(now, 3)
                    line(inp, {"t": hooks_lost_at, "what": "hooks lost: no input logged from here"})
            idx.flush()
            if inp:
                inp.flush()
            wait = t0 + ticks / hz - clock()
            if wait > 0:
                sleep(wait)
    except KeyboardInterrupt:
        stopped = "interrupted"
    finally:
        if inputs is not None and not inp.closed:
            scope_inputs([])                      # the last presses: scoped by app, no positions
        idx.close()
        if inp:
            inp.close()
    summary = {"stopped": stopped, "duration_s": at_s(), "anchor_epoch": round(e0, 6), "ticks": ticks,
               "ticks_other_in_front": other_ticks, "frames": n, "same_frames": same, "world_at_s": world_at,
               "windows": list(wins_seen.values()), "dir": out_dir, "scale": scale, "hz": hz,
               "input": None if inputs is None else {"kept": kept, "elsewhere_ticks": elsewhere,
                                                     "hooks_lost_at_s": hooks_lost_at}}
    with open(os.path.join(out_dir, "record.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    return summary


# --------------------------------------------------------------------------- await-game (launch to GRB's window)

CONNECT_EXES = ("upc.exe", "ubisoftconnect.exe", "uplaywebcore.exe")
AWAIT_HZ, AWAIT_MAX_S = 2.0, 300.0
AWAIT_CONNECT_SCREEN_S = 30.0       # a Connect screen that isn't its launch splash, held this long: a person decides
AWAIT_CONNECT_MAX_S = 120.0         # Connect showing at all for this long: stuck (the record's splash: 5.6 s)
AWAIT_MAIN_MIN = 1000               # GRB's main window is at least this wide (1584 on SylDesk); its splash is 466
AWAIT_HOLD = 2                      # the main window must be there this many looks in a row
AWAIT_KEEP_AFTER_S = 5.0            # await-game --background: the keeper keeps on this long after "ready"


def await_loop(desk, refs, out_dir, hz=AWAIT_HZ, max_s=AWAIT_MAX_S, screen_s=AWAIT_CONNECT_SCREEN_S,
               connect_max_s=AWAIT_CONNECT_MAX_S, main_min=AWAIT_MAIN_MIN, hold=AWAIT_HOLD, clock=time.perf_counter,
               sleep=time.sleep, keeper=None):
    """From a Steam launch until GRB's main window is up, read-only (notes §3.3): it sends nothing, takes no
    focus and never clicks Ubisoft Connect. Windows already open when it starts are left out (a Connect
    launcher someone left open). A new Connect window is looked at each tick: its launch splash (refs) or
    a blank window is fine; any other screen held screen_s stops it ("connect_screen": a sign-in, terms, an
    update or a cloud-save conflict, which a person decides), and so does Connect showing for
    connect_max_s ("connect_stuck"). GRB's main window (main_min wide or more, so not its splash) held for
    `hold` looks is "ready". The first frame of each Connect state is saved; index.jsonl logs each change.
    keeper (await-game --background, notes §3.4 D3): called each tick with the new GRB and Connect windows; it
    gives the front back when one of them took it by itself, and returns its notes, which are logged."""
    os.makedirs(out_dir, exist_ok=True)
    idx = open(os.path.join(out_dir, "index.jsonl"), "w", encoding="utf-8")
    t0, e0 = clock(), time.time()
    before = {w["hwnd"] for w in desk.windows()}
    connect_since = other_since = None
    last_state, saved, main_run, ticks = None, set(), 0, 0
    stopped = ready = grb_seen = None
    events = []

    def note(now, **kw):
        rec = dict(t=round(now, 3), **kw)
        events.append(rec)
        idx.write(json.dumps(rec) + "\n")
        idx.flush()
    try:
        while True:
            now = clock() - t0
            if now >= max_s:
                stopped = "did_not_arrive"
                break
            ticks += 1
            desk.tick()
            wins = [w for w in desk.windows() if w["hwnd"] not in before]
            grb = [w for w in wins if w["exe"] in GRB_EXES]
            con = [w for w in wins if w["exe"] in CONNECT_EXES]
            if keeper is not None:
                for rec in keeper({w["hwnd"] for w in grb + con}) or ():
                    note(now, what="keeper", keeper=rec)
            if grb and grb_seen is None:
                grb_seen = round(now, 3)
                note(now, what="grb window", size=grb[0]["client"][2:])
            main = max((w for w in grb if w["client"][2] >= main_min), key=lambda w: w["client"][2] * w["client"][3],
                       default=None)
            main_run = main_run + 1 if main else 0
            if con:
                connect_since = now if connect_since is None else connect_since
                w = max(con, key=lambda w: w["client"][2] * w["client"][3])
                try:
                    f = desk.grab(w)
                except OSError:
                    f = None
                state = "blank" if f is None or f.blank() else classify(f, refs)["state"]
                if state != last_state:
                    note(now, what="connect", state=state, size=w["client"][2:])
                    if state not in saved and f is not None:
                        saved.add(state)
                        png_write(os.path.join(out_dir, f"connect_{len(saved):02d}_{state}.png"), f)
                    last_state = state
                other_since = None if state in ("splash", "blank") else (now if other_since is None else other_since)
                if other_since is not None and now - other_since >= screen_s:
                    stopped = "connect_screen"
                    break
                if now - connect_since >= connect_max_s:
                    stopped = "connect_stuck"
                    break
            else:
                if last_state is not None:
                    note(now, what="connect gone")
                connect_since = other_since = last_state = None
            if main and main_run >= hold and other_since is None:     # not while Connect shows a screen a person
                ready = main                                           # decides (it stops on it instead)
                note(now, what="ready", size=main["client"][2:])
                stopped = "ready"
                break
            wait = t0 + ticks / hz - clock()
            if wait > 0:
                sleep(wait)
    except KeyboardInterrupt:
        stopped = "interrupted"
    finally:
        idx.close()
    out = {"stopped": stopped, "duration_s": round(clock() - t0, 3), "anchor_epoch": round(e0, 6), "ticks": ticks,
           "grb_window_at_s": grb_seen, "connect_states": sorted(saved), "dir": out_dir, "events": events[-20:]}
    if ready:
        out.update(hwnd=ready["hwnd"], pid=desk.pid_of(ready["hwnd"]), client=ready["client"])
    return out


def emit(obj, code=EXIT_OK, cmd=None):
    out = {"tool": "grb_drive", "cmd": cmd, "contract": 1, "ok": code == EXIT_OK, "error": None,
           "pid": CTX["pid"], "run_dir": CTX["run_dir"], "granted": CTX["granted"]}
    out.update(obj)
    warps = [w for g in _GUARDS for w in g.warps]
    if warps or any(g.warps_ignored for g in _GUARDS):   # the zero-move exception: what it let pass (notes §3.4)
        out["ignored_warps"] = {"n": sum(g.warps_ignored for g in _GUARDS), "first": warps[:10]}
    out["ok"] = code == EXIT_OK
    out["exit"] = code
    sys.stdout.write(json.dumps(out, indent=1, default=str) + "\n")
    sys.stdout.flush()
    return code


def _target(a):
    t = find_target(tuple(a.exe) if a.exe else GRB_EXES, a.hwnd, a.pid)
    if not t:
        what = f"process {a.pid} has no visible window (or is gone)" if a.pid else "no GRB window"
        raise Abort(EXIT_NOGAME, what, kind="no_window")
    CTX["pid"] = t["pid"]
    return t


def _granted(a, what):
    if not a.granted:
        raise Abort(EXIT_REFUSED, f"{what} needs --granted \"<who said yes, when>\"", kind="no_granted")


def _run_dir(a, required=True):
    if a.run_dir:
        os.makedirs(a.run_dir, exist_ok=True)
        CTX["run_dir"] = os.path.abspath(a.run_dir)
        return CTX["run_dir"]
    if required:
        raise Abort(EXIT_USAGE, "--run-dir is required", kind="usage")
    return None


def _deadline(a, default=DEADLINE_S):
    """--deadline-s as given, else the command's default; 0 means none."""
    v = default if a.deadline_s is None else a.deadline_s
    return v or None


def _arm(t, a):
    """Right before input: let go of what killed runs left held, arm the real-input guard, and make
    sure the game is in front (the maintainer clicks it; --take-focus pulls it forward, and only
    when nobody has touched the keyboard or mouse for a moment). Returns the armed guard; the
    caller stops it. Refuses (exit 5) with nothing sent if the game never comes to the front or
    the keyboard and mouse never go quiet."""
    stale = release_stale()
    if stale:
        log(json.dumps({"released_keys_left_by_killed_runs": stale}))
    if foreground() != t["hwnd"]:
        log(f"waiting up to {a.wait_focus:g} s for the game window to be in front (click it)")
    return acquire(t, a.wait_focus, take=a.take_focus, guard_mouse=not getattr(a, "keys_only", False))


def _save_frames(frames, d, log_ops=None):
    """Write a burst as NNNN.png under d; returns the per-frame records (the caller writes frames.json)."""
    os.makedirs(d, exist_ok=True)
    out = []
    for i, f in enumerate(frames):
        name = f"{i:04d}.png"
        if f.spill:                                   # raw bytes written mid-burst (no PNG work under the hooks)
            with open(f.spill, "rb") as fh:
                png_write(os.path.join(d, name), Frame(f.w, f.h, fh.read()))
            os.remove(f.spill)
        elif f.data:
            png_write(os.path.join(d, name), f)
        out.append({"i": i, "file": name, "t_ms": round(f.t * 1000, 1), "dup": f.dup,
                    "phase": phase_of(f.t * 1000, log_ops) if log_ops else None})
    return out


def ops_ms(ops):
    """How long a sequence takes, roughly (holds, waits, mouse steps, taps)."""
    ms = 0
    for op in ops:
        if op[0] in ("wait",):
            ms += op[1]
        elif op[0] in ("keys", "vkey"):
            ms += op[-1] + 50
        elif op[0] == "pad":                       # hold, the neutral report, 30 ms
            ms += op[-1] + 40
        elif op[0] == "mouse":
            ms += 10 * max(1, max(abs(op[1]), abs(op[2])) // 40)
        elif op[0] in ("click", "wheel"):
            ms += 80
        elif op[0] == "aclick":
            ms += 150
        elif op[0] == "apoint":
            ms += 20
    return ms


def cmd_find(a):
    t = _target(a)
    me = proc_elevated()
    t["self_elevated"] = me
    t["uipi_blocked"] = bool(t["elevated"]) and not me
    return emit({"window": t}, cmd="find")


def cmd_capture(a):
    ops = seq(a.during) if a.during else None
    if ops:
        _granted(a, "capture --during (it sends input)")   # refused before anything is written
    rd = _run_dir(a)
    t = _target(a)
    guard = _arm(t, a) if ops else None
    try:
        if guard:
            t = _target(a)
        g, tried = open_grabber(a.method, t)
        try:
            log(f"capturing {a.burst} frame(s) every {a.interval_ms} ms with {g.name}")
            frames, ilog, err, real = burst(g, a.burst, a.interval_ms, ops, t, False, rd, a.scale, guard,
                                            _deadline(a))
        finally:
            g.close()
    finally:
        if guard:
            guard.stop()                      # burst() stops it too; stopping twice is harmless
    recs = _save_frames(frames, rd, ilog)
    blanks = sum(1 for f in frames if f.data and f.blank())
    meta = {"tool": "grb_drive", "version": VERSION, "method": g.name, "fallbacks_tried": tried,
            "window": t, "rect": t["client"], "scale": a.scale, "interval_ms": a.interval_ms,
            "anchor_epoch": log_anchor(ilog), "phases": phase_spans(ilog), "frames": recs, "input_log": ilog, "input_error": err or None, "real_input": real,
            "blank_frames": blanks, "duplicate_frames": sum(1 for f in frames if f.dup)}
    with open(os.path.join(rd, "frames.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    res = {"frames": len(frames), "method": g.name, "fallbacks_tried": tried, "rect": t["client"],
           "scale": a.scale, "window_mode": t["mode_guess"], "blank_frames": blanks,
           "duplicate_frames": meta["duplicate_frames"], "aborted": err.get("reason") if err else None,
           "abort_kind": err.get("kind") if err else None}
    if len(frames) > 1:
        res["achieved_interval_ms"] = round((frames[-1].t - frames[0].t) * 1000 / (len(frames) - 1), 1)
    code, error = EXIT_OK, None
    if err:
        code, error = EXIT_NEG, err.get("reason")
    elif not frames or blanks == len(frames):
        code, error = EXIT_NEG, "every frame was blank"
    return emit(dict(res, error=error), code, "capture")


def cmd_send(a):
    _granted(a, "send")
    ops = seq(a.seq)                       # a bad token is a usage error before the window is even looked up
    t = _target(a)
    guard = _arm(t, a)
    keys = Keys(t["hwnd"], guard, False, _deadline(a))
    aborted = None
    try:
        keys.run(ops)
    except Abort as e:
        aborted = e
    finally:
        keys.release_all(final=True)
        guard.stop()
    res = {"sent_events": keys.sent, "log": keys.log, "own_events_seen_by_guard": guard.ours,
           "unreleased": [list(x) for x in keys.unreleased],
           "aborted": aborted.reason if aborted else None, "abort_kind": aborted.kind if aborted else None}
    if aborted:
        return emit(dict(res, error=aborted.reason), aborted.code, "send")
    if keys.unreleased:
        return emit(dict(res, error="some keys or buttons could not be let go of (run `release`)",
                         abort_kind="unreleased"), EXIT_NEG, "send")
    return emit(res, EXIT_OK, "send")


def cmd_ref(a):
    refs = refs_load(a.refs)
    if a.action == "list":
        return emit({"states": {n: ({"detector": s["detector"]} if s.get("detector") else
                                    {"regions": s["regions"], "samples": len(s["samples"])})
                                for n, s in refs["states"].items()}}, cmd="ref list")
    if a.action == "drop":
        refs["states"].pop(a.name, None)
        refs_save(a.refs, refs)
        return emit({"state": a.name}, cmd="ref drop")
    if a.detector:                             # a state recognised by a detector, not by samples
        if a.name in refs["states"] and refs["states"][a.name].get("detector") != a.detector:
            raise Abort(EXIT_USAGE, f"state {a.name!r} already has samples: drop it first", kind="usage")
        refs["states"][a.name] = {"detector": a.detector}
        refs_save(a.refs, refs)
        c = classify(png_read(a.frame), refs) if a.frame else None
        return emit({"state": a.name, "detector": a.detector, "now_classifies_as": c and c["state"],
                     "scores": c and c["scores"]}, cmd="ref add")
    if a.frame:
        f = png_read(a.frame)
    else:
        t = _target(a)
        g, _ = open_grabber(a.method, t)
        try:
            f = g.grab()
        finally:
            g.close()
    regions = [list(r) for r in (a.region or [[0.0, 0.0, 1.0, 1.0]])]
    try:
        n = ref_add(refs, a.name, f, regions, (a.grid[0], a.grid[1]), a.corr_min, a.mad_max)
    except ValueError as e:
        raise Abort(EXIT_USAGE, str(e), kind="usage")
    refs_save(a.refs, refs)
    keep = None
    if not a.frame:
        frame_dir = os.path.splitext(a.refs)[0] + ".frames"
        os.makedirs(frame_dir, exist_ok=True)
        keep = os.path.join(frame_dir, f"{a.name}_{n:02d}.png")
        png_write(keep, f)
    c = classify(f, refs)
    return emit({"state": a.name, "samples": n, "frame": keep, "now_classifies_as": c["state"],
                 "scores": c["scores"]}, cmd="ref add")


def cmd_where(a):
    refs = refs_load(a.refs)
    if a.frame:
        f, method = png_read(a.frame), "file"
    else:
        t = _target(a)
        g, _ = open_grabber(a.method, t)
        try:
            f, method = g.grab(), g.name
        finally:
            g.close()
    c = classify(f, refs)
    if a.save:
        png_write(a.save, f)
    code = EXIT_OK if c["state"] != "unknown" and not c["ambiguous"] else EXIT_NEG
    return emit(dict(method=method, error=None if code == EXIT_OK else "screen not recognised", **c), code, "where")


# ---- run: named scripts ---------------------------------------------------------------------

def _step(steps, name, ok, shot=None, **extra):
    steps.append(dict(name=name, ok=bool(ok), shot=shot, **extra))


def _shot(rd, name, f):
    p = os.path.join(rd, f"{name}.png")
    png_write(p, f)
    return p


def _pad_module():
    """tools/grb_drive_pad.py, loaded only for --input pad (importing it opens nothing)."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import grb_drive_pad
    return grb_drive_pad


def _plug_pad(guard, steps, out):
    """Plug the virtual pad for --input pad: after the guard is armed and GRB is in front, before the
    sequence. Its slot goes into guard.own_pads, or our own reports would trip the guard as a pad in
    someone's hands. No bus, or a pad that won't plug: exit 4 pad_unavailable, nothing sent."""
    gp = _pad_module()
    t0 = time.perf_counter()
    pad = None
    try:
        pad = gp.Pad()
        idx = pad.plug()
    except gp.PadError as e:
        if pad:
            pad.close()
        raise Abort(EXIT_INTERNAL, f"no virtual pad: {e.reason}", kind="pad_unavailable", pad_error=e.kind)
    guard.own_pads.add(idx)
    out["pad_index"] = idx
    _step(steps, "pad", True, None, index=idx, plug_ms=round((time.perf_counter() - t0) * 1000))
    return pad


def _motion_sample_pad(f):
    """motion_sample without the bottom fifth: a pad run brings GRB's "Input device connected." toast
    (bottom centre) and a "Controller Connected" overlay box (bottom right), live 2026-12-03."""
    return motion_sample(f.crop(0, 0, f.w, f.h * 4 // 5))


def script_kilt_motion(a, t, rd, steps, out):
    """From 'world loaded': stand, walk, stop, sprint, settle, swing the camera, settle; frames + metric.

    out["phases"]: the sequence's phases in wall-clock epoch seconds (phase_spans), for the
    orchestrator to line up with layer 3's samples; on an abort, the phases up to the abort.
    --input pad drives the same phases from a virtual Xbox 360 pad (KILT_MOTION_PAD), plugged after
    GRB is in front and unplugged before this returns; GRB reads it only while it is in front."""
    out["phases"] = []
    out["input"] = a.input
    pad_mode = a.input == "pad"
    ops = seq([a.sequence or (KILT_MOTION_PAD if pad_mode else KILT_MOTION)], a.input)   # before anything is armed
    ilog = []
    guard = _arm(t, a)
    g = pad = None
    try:
        if pad_mode:
            pad = _plug_pad(guard, steps, out)
        g, tried = open_grabber(a.method, t)
        f0 = g.grab()
        ok0 = not f0.blank()
        _step(steps, "precheck", ok0, _shot(rd, "precheck", f0.downscale(a.scale)), method=g.name,
              fallbacks_tried=tried)
        if not ok0:
            raise Abort(EXIT_NEG, "the first frame is blank: capture can't see the game", kind="no_capture")
        n = max(2, (ops_ms(ops) + 800) // a.interval_ms)
        mdir = os.path.join(rd, "motion")
        os.makedirs(mdir, exist_ok=True)
        log(f"kilt-motion: {n} frames every {a.interval_ms} ms while the sequence runs (~{ops_ms(ops) / 1000:.1f} s)")
        frames, ilog, err, real = burst(g, n, a.interval_ms, ops, t, False, mdir, a.scale, guard,
                                        _deadline(a), input_log=ilog, pad=pad)
    finally:
        if g:
            g.close()
        guard.stop()
        if pad:
            pad.close()                            # neutral, then unplug (the driver unplugs on a kill too)
            out["pad_unplugged"] = pad.serial is None
        out["phases"] = phase_spans(ilog)          # also when burst raised: the log list is ours
    recs = _save_frames(frames, mdir, ilog)
    if recs:                                   # night is flagged, not refused: the motion check ignores brightness
        i0 = next((i for i, r in enumerate(recs) if r["phase"] == "stand"), 0)
        out["light"] = light_level(frames[i0] if frames[i0].data else png_read(os.path.join(mdir, recs[i0]["file"])))
    with open(os.path.join(mdir, "frames.json"), "w", encoding="utf-8") as fh:
        json.dump({"tool": "grb_drive", "version": VERSION, "method": g.name, "window": t, "scale": a.scale,
                   "interval_ms": a.interval_ms, "anchor_epoch": log_anchor(ilog), "phases": out["phases"],
                   "frames": recs, "input_log": ilog, "input_error": err or None,
                   "real_input": real}, fh, indent=1)
    settle = [r for r in recs if r["phase"] == "settle"] or recs
    shot = os.path.join(mdir, settle[len(settle) // 2]["file"])
    _step(steps, "motion", not err, shot, frames=len(frames), frames_dir=mdir,
          duplicate_frames=sum(1 for f in frames if f.dup), aborted=err.get("reason") if err else None)
    if err:
        raise _abort_from(err, real)
    if a.min_motion > 0:
        # sent is not moved: GRB ignored injected keys in 4 of 6 live runs (notes §5); judge only a run that moved
        sample = _motion_sample_pad if pad_mode else motion_sample
        samples = [sample(f if f.data else png_read(os.path.join(mdir, r["file"])))
                   for f, r in zip(frames, recs)]
        mc = motion_check(samples, [r["phase"] for r in recs], a.min_motion)
        if mc is None:
            log("kilt-motion: no stand frames before a walk/sprint/turn phase, so no motion check")
        else:
            _step(steps, "moved", mc["moved"], None, **mc)
            if not mc["moved"] and mc["ratio"] is None:
                raise Abort(EXIT_NEG, f"the frames can't show whether walk/sprint/turn moved the picture "
                            f"({mc['why']}), so this run can't be judged", kind="did_not_arrive")
            if not mc["moved"]:
                raise Abort(EXIT_NEG, f"the picture did not move during walk/sprint/turn ({mc['why']}): GRB did "
                            f"not act on the {a.input}, so this run can't be judged", kind="did_not_arrive")
    metric = None
    if a.baseline:
        with open(a.baseline, encoding="utf-8") as fh:
            base = json.load(fh)
        full = [f if f.data else png_read(os.path.join(mdir, r["file"])) for f, r in zip(frames, recs)]
        if [full[0].w, full[0].h] != base["frame_size"]:
            metric = {"verdict": "indeterminate", "why": f"frame size {full[0].w}x{full[0].h} is not the "
                      f"baseline's {base['frame_size']} (window size or --scale differ)"}
        else:
            try:
                verdict, detail, summ, _per = hem_judge(base, full, [r["phase"] for r in recs])
                metric = {"verdict": verdict, "detail": detail, "run": summ, "baseline": a.baseline}
            except Abort as e:                       # an old baseline, or the model lost the kilt
                metric = {"verdict": "indeterminate", "why": e.reason, "baseline": a.baseline}
        _step(steps, "metric", metric["verdict"] in ("hangs", "rides_up"), None, verdict=metric["verdict"])
    else:
        metric = {"verdict": None, "why": "no --baseline given: frames saved; run `hem` on them after calibration"}
    return metric


# prepare's moves on the pad. The nudge walks forward 2 s: GRB turns the operator to face where the camera
# looks, so afterwards the camera is behind them, and the frames show whether GRB acts on the pad at all.
# A crouch press is B (launch-era lists: "Press: Crouch; Hold: Prone"; 150 ms stays a press).
# The stand is 3 s, as in kilt-motion: GRB takes a newly plugged pad ~2 s after the plug (its "Input
# device connected." toast), and live on 2026-12-04 a 0.6 s stand walked before that, into nothing.
# The walk is 2 s, as in kilt-motion (3.92-9.51 live): a 0.9 s crouched walk that did move her, with
# both toasts fading in during the stand, read 1.98 against the 2.0 line (2026-12-04 04:38).
PREPARE_NUDGE = "#stand wait:3000 #walk pad:ls=0,32767:2000 #stop wait:1000"
# The nudge only asks whether GRB acts on the pad, so it has its own line, under kilt-motion's 2.0: about
# midway, as a ratio, between the stillest runs (0.66 at most on every recorded run; the toasts alone 0.13)
# and the 0.9 s walk that moved her (1.98).
PREPARE_NUDGE_MIN = 1.2
PREPARE_PRESS = "#before wait:500 #press pad:B:150 #after wait:1600"
# The sprint stand-up (--stand-by sprint, the default): kilt-motion's held sprint, then a stop. Live on
# 2026-12-04 the held LS sprinted (1.69x the walk on the minimap) and left her standing, also at rest
# afterwards; no pad button for crouch was found (B and R3 did nothing in the world). The sprint is
# confirmed by the minimap's ground speed against the nudge's walk: pairs 1 s apart, from 0.7 s into the
# walk (GRB takes ~0.45 s to start) and from 1 s into the sprint (LS goes down at 0.6 s).
PREPARE_SPRINT = f"#sprint {SPRINT_HOLD} #settle wait:2500"
PREPARE_SPRINT_MIN = 1.25         # sprint / walk on the minimap: LS ignored 0.83-0.98 (D1, D2), sprint 1.69
PREPARE_SPEED_GAP_MS, PREPARE_SPEED_STEP_MS = 1000, 250
PREPARE_WALK_FROM_MS, PREPARE_SPRINT_FROM_MS = 700, 1000
PREPARE_SETTLE_MS = 1000          # after-press frames count from this long after the press
PREPARE_ONSET_MS = 500            # nudge frames count as moved from this long after the stick goes forward


def _world_gate(f):
    """prepare's gate: the newest frame must show GRB's in-world HUD before a button goes down."""
    m = minimap(f)
    if not m["seen"]:
        raise Abort(EXIT_NEG, f"the HUD minimap was gone right before a press (ring {m['ring']}, arrow "
                    f"{m['arrow']}, around {m['around']}): a menu or a dialog came up; nothing pressed",
                    kind="not_in_world", minimap=m)


def _prepare_burst(name, ops, g, a, t, guard, pad, pdir, steps, end=None):
    """One prepare move with frames around it: saved under pdir/name, phases labelled. Every button goes
    past _world_gate on the newest frame first. `end` (perf_counter): the whole script's input deadline,
    so --deadline-s bounds prepare, not each move. Aborts on an input error (a takeover, the deadline,
    focus, the gate) after the frames are saved."""
    n = max(4, (ops_ms(ops) + 400) // a.interval_ms)
    left = None if end is None else end - time.perf_counter()
    if left is not None and left <= 0:
        raise Abort(EXIT_NEG, "input deadline reached (--deadline-s) between prepare's moves", kind="deadline")
    ilog = []
    frames, ilog, err, real = burst(g, n, a.interval_ms, ops, t, False, None, a.scale, guard, left,
                                    input_log=ilog, pad=pad, keep_guard=True, gate=_world_gate)
    recs = _save_frames(frames, os.path.join(pdir, name), ilog)
    try:                                          # each frame's time and phase, beside the frames
        with open(os.path.join(pdir, name, "frames.json"), "w", encoding="utf-8") as fh:
            json.dump(recs, fh)
    except (OSError, TypeError, ValueError):
        pass
    if err:
        _step(steps, name, False, None, aborted=err.get("reason"))
        raise _abort_from(err, real)
    return frames, recs, ilog


def _in_world(g, a, what):
    """A fresh frame, and a stop before anything is pressed unless it shows GRB's in-world HUD: B on a
    menu goes back, and on the connecting dialog it cancels."""
    f = g.grab()
    f = f.downscale(a.scale) if a.scale > 1 else f
    m = minimap(f)
    if not m["seen"]:
        raise Abort(EXIT_NEG, f"not in the world before {what}: no HUD minimap (ring {m['ring']}, arrow "
                    f"{m['arrow']}, around {m['around']}): a menu, a loading screen, the map, or the HUD off; "
                    "nothing pressed", kind="not_in_world", minimap=m)
    return f, m


def _prepare_observe(a, t, rd, steps, out):
    """prepare --observe-only (and --background, notes §3.4): the start state read from GRB's own frames,
    with nothing sent, no guard and no focus: the world (the HUD minimap), the HUD, the light. The camera,
    the stance and third person aren't set, since nothing moves; they're flagged. For the background route,
    where layer 3 measures her standing still at the spawn (seen spawning standing, 2026-12-04)."""
    items = out["prepare"] = {}
    g, tried = open_grabber("printwindow" if a.method == "auto" else a.method, t)
    try:
        f0, m0 = _in_world(g, a, "observing the start")
        _step(steps, "precheck", True, _shot(rd, "prepare-start", f0), method=g.name, fallbacks_tried=tried)
        items["world"] = {"status": "observed", "value": True, "how": f"the HUD minimap (ring {m0['ring']}, "
                          f"arrow {m0['arrow']})"}
        items["hud"] = {"status": "observed", "value": "on", "how": "the minimap is drawn"}
        lt = light_level(f0)
        items["light"] = {"status": "observed" if lt["light"] == "day" else "flagged", "value": lt["light"],
                          "how": f"the picture's bright tail (90th percentile) {lt['p90']}: day >= {LIGHT_DAY}, "
                                 f"night < {LIGHT_NIGHT}"}
        if a.need_day and lt["light"] != "day":
            raise Abort(EXIT_NEG, f"it is {lt['light']} in GRB (bright tail {lt['p90']}), and --need-day asks "
                        "for daylight", kind="not_day")
        for k, why in (("input", "nothing sent"), ("camera_behind", "not set: GRB's spawn camera"),
                       ("stance", "not set: she was seen spawning standing after character select (2026-12-04)"),
                       ("third_person", "not checked: GRB's default camera is third person")):
            items[k] = {"status": "flagged", "value": None, "how": f"observe-only: {why}"}
    finally:
        g.close()
    return None


def script_prepare(a, t, rd, steps, out):
    """Before driving, establish a known start, on the pad. out["prepare"] has one entry per item, each
    {"status": observed | set | flagged, "value", "how"}: world, hud, light, input, camera_behind,
    third_person, stance. An item that can't be established stops the run (exit 1) with its reason, and
    the pad goes neutral and unplugs. Frames of every move are kept under D/prepare.

    The stance, two ways (--stand-by). sprint (the default): a held sprint, confirmed by the minimap's
    ground speed against the walk's, and GRB ends a sprint standing (live 2026-12-04, from a crouch).
    crouch: toggle-and-watch with --stance-button, for when GRB's crouch button is known.

    --observe-only (implied by --background): nothing sent at all; see _prepare_observe."""
    if getattr(a, "observe_only", False) or getattr(a, "background", False):
        return _prepare_observe(a, t, rd, steps, out)
    if a.input != "pad":
        raise Abort(EXIT_USAGE, "prepare drives the virtual pad: add --input pad", kind="usage")
    btn = getattr(a, "stance_button", None) or "B"                 # --stance-button: GRB's crouch on the pad
    nudge, press = seq([PREPARE_NUDGE], "pad"), seq([PREPARE_PRESS.replace("pad:B:", f"pad:{btn}:")], "pad")
    items = out["prepare"] = {}
    pdir = os.path.join(rd, "prepare")
    os.makedirs(pdir, exist_ok=True)
    dl = _deadline(a)
    end = time.perf_counter() + dl if dl else None
    guard = _arm(t, a)
    g = pad = None
    try:
        pad = _plug_pad(guard, steps, out)
        g, tried = open_grabber(a.method, t)
        f0, m0 = _in_world(g, a, "the first move")
        _step(steps, "precheck", True, _shot(rd, "prepare-start", f0), method=g.name, fallbacks_tried=tried)
        items["world"] = {"status": "observed", "value": True, "how": f"the HUD minimap (ring {m0['ring']}, "
                          f"arrow {m0['arrow']})"}
        items["hud"] = {"status": "observed", "value": "on", "how": "the minimap is drawn; kept on: the world "
                        "check and the minimap's ground-speed gauge need it, and the motion check skips the HUD"}
        lt = light_level(f0)
        items["light"] = {"status": "observed" if lt["light"] == "day" else "flagged", "value": lt["light"],
                          "how": f"the picture's bright tail (90th percentile) {lt['p90']}: day >= {LIGHT_DAY}, "
                                 f"night < {LIGHT_NIGHT}"}
        if a.need_day and lt["light"] != "day":
            raise Abort(EXIT_NEG, f"it is {lt['light']} in GRB (bright tail {lt['p90']}), and --need-day asks "
                        "for daylight", kind="not_day")

        frames, recs, ilog = _prepare_burst("nudge", nudge, g, a, t, guard, pad, pdir, steps, end)
        walk = next(e["t_ms"] for e in ilog if e.get("phase") == "walk")
        # walk frames from 0.5 s in (GRB takes ~0.45 s to start, notes §1.12) to the end: once moved, the
        # picture stays different from the stand frames
        labels = ["stand" if r["phase"] == "stand" else "walk" if r["t_ms"] >= walk + PREPARE_ONSET_MS else "ramp"
                  for r in recs]
        mc = motion_check([_motion_sample_pad(f) for f in frames], labels, PREPARE_NUDGE_MIN)
        moved = bool(mc and mc["moved"])
        _step(steps, "nudge", moved, os.path.join(pdir, "nudge", recs[-1]["file"]),
              **({k: mc[k] for k in ("ratio", "why")} if mc else {}))
        if not moved:
            raise Abort(EXIT_NEG, f"GRB did not act on the pad: a 2 s walk didn't move the picture "
                        f"({mc['why'] if mc else 'too few frames'})", kind="did_not_arrive")
        items["input"] = {"status": "observed", "value": True, "how": f"a 2 s walk moved the picture "
                          f"({mc['why']})"}
        items["camera_behind"] = {"status": "set", "value": True, "how": "the 2 s walk forward turned the "
                                  "operator to face where the camera looks"}

        if (getattr(a, "stand_by", None) or "sprint") == "sprint":
            ws = ground_speed(frames, recs, walk + PREPARE_WALK_FROM_MS, max(r["t_ms"] for r in recs if r["phase"]
                              == "walk"), PREPARE_SPEED_GAP_MS, PREPARE_SPEED_STEP_MS)
            _in_world(g, a, "the sprint")
            frames, recs, ilog = _prepare_burst("sprint", seq([PREPARE_SPRINT], "pad"), g, a, t, guard, pad, pdir,
                                                steps, end)
            sprint_at = next(e["t_ms"] for e in ilog if e.get("phase") == "sprint")
            ss = ground_speed(frames, recs, sprint_at + PREPARE_SPRINT_FROM_MS,
                              max(r["t_ms"] for r in recs if r["phase"] == "sprint"), PREPARE_SPEED_GAP_MS,
                              PREPARE_SPEED_STEP_MS)
            ratio = round(ss["px_per_s"] / ws["px_per_s"], 2) if ws and ss and ws["px_per_s"] > 0 else None
            out["stand_sprint"] = {"walk": ws, "sprint": ss, "ratio": ratio, "min_ratio": PREPARE_SPRINT_MIN}
            sprinted = ratio is not None and ratio >= PREPARE_SPRINT_MIN
            _step(steps, "sprint", sprinted, os.path.join(pdir, "sprint", recs[-1]["file"]), ratio=ratio,
                  walk_px_s=ws and ws["px_per_s"], sprint_px_s=ss and ss["px_per_s"])
            if not sprinted:
                why = ("the minimap gave no speed to compare" if ratio is None else
                       f"the sprint covered ground {ratio}x as fast as the walk, under {PREPARE_SPRINT_MIN}")
                items["stance"] = {"status": "failed", "value": None, "how": f"{why}: LS didn't sprint (with Steam "
                                   "Input on for GRB, no pad button reaches it: notes §1.15)"}
                raise Abort(EXIT_NEG, f"stance: {items['stance']['how']}", kind="stance_unclear")
            items["stance"] = {"status": "set", "value": "standing",
                               "how": f"a held sprint ({ratio}x the walk's ground speed on the minimap); GRB ends a "
                                      "sprint standing (seen live 2026-12-04 from a crouch; from prone, inferred)"}
            items["third_person"] = {"status": "flagged", "value": None, "how": "not checked on the sprint route "
                                     "(GRB's default camera is third person)"}
            return None

        shifts, detail = [], []
        while True:
            verdict, why = stance_verdict(shifts)
            if verdict != "press":
                break
            _in_world(g, a, f"crouch press {len(shifts) + 1}")
            frames, recs, ilog = _prepare_burst(f"stance{len(shifts) + 1}", press, g, a, t, guard, pad, pdir,
                                                steps, end)
            pressed = next(e["t_ms"] for e in ilog if e.get("phase") == "press")
            before = [f for f, r in zip(frames, recs) if r["phase"] == "before"]
            still = pressed + PREPARE_SETTLE_MS
            after = [f for f, r in zip(frames, recs) if r["phase"] == "after" and r["t_ms"] >= still]
            sh = stance_shift(before, after)
            if sh is None:
                raise Abort(EXIT_NEG, "no still frames around a crouch press", kind="stance_unclear")
            shifts.append(sh["rel"])
            detail.append(sh)
            _step(steps, f"stance{len(shifts)}", True, None, **sh)
        out["stance_presses"] = detail
        if verdict != "standing":
            items["stance"] = {"status": "failed", "value": None, "how": why}
            raise Abort(EXIT_NEG, f"stance: {why}", kind="stance_unclear")
        items["stance"] = {"status": "observed" if len(shifts) == 2 else "set", "value": "standing", "how": why}
        items["third_person"] = {"status": "observed", "value": True, "how": "the operator's body moved with each "
                                 "crouch press in the third-person spot, behind and left of centre"}
        return None
    finally:
        try:
            if pad:
                pad.close()                        # neutral, then unplug (the driver unplugs on a kill too)
                out["pad_unplugged"] = pad.serial is None
        finally:
            try:
                guard.stop()
            finally:
                if g:
                    g.close()


def script_quit(a, t, rd, steps, out):
    """Ask the game to close as its title-bar X does (WM_CLOSE), then wait for the process to exit."""
    _sig(user32, "PostMessageW", wt.BOOL, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    _sig(kernel32, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
    h = kernel32.OpenProcess(0x00100000, False, t["pid"])               # SYNCHRONIZE
    if not h:
        raise Abort(EXIT_NOGAME, f"cannot open process {t['pid']} to wait on it", kind="no_window")
    try:
        try:
            f = PrintWindowGrabber(t["hwnd"]).grab()
            before = _shot(rd, "before-quit", f.downscale(a.scale))
        except OSError:
            before = None
        posted = bool(user32.PostMessageW(t["hwnd"], 0x0010, 0, 0))     # WM_CLOSE
        _step(steps, "close-request", posted, before, how="WM_CLOSE posted to the game window")
        if not posted:
            raise Abort(EXIT_NEG, "WM_CLOSE could not be posted", kind="quit_failed")
        log(f"quit: WM_CLOSE posted; waiting up to {a.wait_exit:g} s for pid {t['pid']} to exit")
        end = time.perf_counter() + a.wait_exit
        confirmed = False
        while time.perf_counter() < end:
            if kernel32.WaitForSingleObject(h, 250) == 0:
                _step(steps, "exit", True, None, seconds=round(a.wait_exit - (end - time.perf_counter()), 1))
                return None
            if (a.confirm_key and not confirmed and time.perf_counter() > end - a.wait_exit + a.confirm_after
                    and user32.IsWindow(t["hwnd"]) and foreground() == t["hwnd"]):
                log(f"quit: still running, pressing {a.confirm_key} once (a confirmation dialog?)")
                guard = Guard()
                if guard.start():
                    k = Keys(t["hwnd"], guard, False, _deadline(a))
                    try:
                        k.run(seq([a.confirm_key]))
                    except Abort as e:
                        log(f"quit: the confirm key was not sent: {e.reason}")
                    finally:
                        k.release_all(final=True)
                        guard.stop()
                else:
                    guard.stop()
                    log("quit: no guard hooks, so no confirm key")
                confirmed = True
        shot = None
        if user32.IsWindow(t["hwnd"]):
            try:
                shot = _shot(rd, "still-running", PrintWindowGrabber(t["hwnd"]).grab().downscale(a.scale))
            except OSError:
                pass
        _step(steps, "exit", False, shot, seconds=a.wait_exit)
        raise Abort(EXIT_NEG, f"the game was still running {a.wait_exit:g} s after WM_CLOSE", kind="still_running")
    finally:
        kernel32.CloseHandle(h)


def _refs_path(a, path):
    """The path's refs file: --refs, else the path's "refs", read relative to the path file."""
    r = a.refs or path.get("refs")
    if r and not a.refs and not os.path.isabs(r):
        r = os.path.join(os.path.dirname(os.path.abspath(a.script)), r)
    return r


def script_path(a, t, rd, steps, out):
    """A JSON path of verified steps (see run_path) with its reference screens.

    --input pad: every send is a pad: token, and the virtual pad is plugged once the guard is armed and
    GRB is in front. Any stop (an unknown screen, a takeover, the deadline) lets go: neutral, unplug."""
    with open(a.script, encoding="utf-8") as fh:
        path = json.load(fh)
    refs = refs_load(_refs_path(a, path))
    if not refs.get("states"):
        raise Abort(EXIT_USAGE, f"no reference screens in {_refs_path(a, path)!r}", kind="usage")
    pad_mode = a.input == "pad"
    bg = bool(getattr(a, "background", False))
    out["input"] = a.input
    out["background"] = bg
    path_check(path, refs, a.input, background=bg)
    hwnd = t["hwnd"]
    proc = None
    if any("gone" in expand(st.get("until", []), path.get("groups", {})) for st in path["steps"]):
        _sig(kernel32, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
        proc = kernel32.OpenProcess(0x00100000, False, t["pid"])            # SYNCHRONIZE, to wait for the exit
    guard = acquire_background() if bg else _arm(t, a)
    pad = g = None
    try:
        if pad_mode:
            pad = _plug_pad(guard, steps, out)
        # background: GRB's own surface (printwindow), not the screen, which shows the maintainer's windows
        g, _ = open_grabber("printwindow" if bg and a.method == "auto" else a.method, t)
    except BaseException:
        guard.stop()
        if pad:
            pad.close()
            out["pad_unplugged"] = pad.serial is None
        if proc:
            kernel32.CloseHandle(proc)
        raise
    # A path waits through loading screens: its input deadline is its own step budget, unless given.
    budget = sum(float(st.get("settle_s", 6)) + float(st.get("timeout_s", 15)) * (1 + int(st.get("retries", 0)))
                 for st in path["steps"]) + 60.0
    budget += sum(float(st.get("ready_tries", 1)) * float(st.get("ready_wait_s", 2.0)) * (1 + int(st.get("retries", 0)))
                  for st in path["steps"] if "press_when" in st or "press_on" in st)   # waits for a ready screen
    if bg:                                 # blips wait for gaps in the maintainer's input: room for that
        budget += sum(float(st.get("ready_tries", 1)) * (float(st.get("ready_wait_s", 2.0)) + 5.0) + 60.0 * BLIP_TRIES
                      for st in path["steps"] if st.get("focus") == "blip")
    keys = Keys(hwnd, guard, False, _deadline(a, budget))
    keys.pad = pad
    if bg:
        _keeper_arm(keys, hwnd)                    # GRB in front at the start: their topmost window under it
    plog = []
    try:
        if pad:                                # GRB takes a newly plugged pad ~2 s after the plug (notes §1.15);
            settle = time.perf_counter() + PAD_SETTLE_MS / 1000.0     # the guard only: a main window still white or
            while time.perf_counter() < settle:                        # briefly hung after await-game is no stop
                keys.check_guard()
                time.sleep(0.05)
        run_path(path, refs, g.grab, keys, rd, log=plog, alive=lambda: bool(user32.IsWindow(hwnd)))
    finally:
        keys.release_all(final=True)
        if guard:
            guard.stop()
        if pad:
            pad.close()                            # neutral, then unplug (the driver unplugs on a kill too)
            out["pad_unplugged"] = pad.serial is None
        g.close()
        for s in plog:
            _step(steps, s["step"], s["result"] in ("ok", "already there", "popup dismissed",
                                                    "window closed during the key"), s.get("frame"),
                  result=s["result"], state=s.get("state") or s.get("to"),
                  **{k: s[k] for k in ("attempts", "sent_s", "at_s", "not_ready", "blip_aborted", "trips") if k in s})
        if proc and user32.IsWindow(hwnd):
            kernel32.CloseHandle(proc)
            proc = None
    if proc:                                  # the window is gone: wait for the process, as `quit` does
        try:
            t0 = time.perf_counter()
            exited = kernel32.WaitForSingleObject(proc, int(a.wait_exit * 1000)) == 0
            _step(steps, "exit", exited, None, seconds=round(time.perf_counter() - t0, 1))
            if not exited:
                raise Abort(EXIT_NEG, f"the window closed but the process was still running {a.wait_exit:g} s later",
                            kind="still_running")
        finally:
            kernel32.CloseHandle(proc)
    return None


SCRIPTS = {"kilt-motion": script_kilt_motion, "prepare": script_prepare, "quit": script_quit}
PAD_SCRIPTS = ("kilt-motion", "prepare")        # named scripts that take --input pad (a path JSON always can)


def cmd_run(a):
    _granted(a, "run")                     # refused, or a usage error, before anything is written
    if a.script not in SCRIPTS and not os.path.isfile(a.script):
        raise Abort(EXIT_USAGE, f"unknown script {a.script!r}: one of {sorted(SCRIPTS)} or a path JSON file",
                    kind="usage")
    if a.input != "keys" and a.script in SCRIPTS and a.script not in PAD_SCRIPTS:
        raise Abort(EXIT_USAGE, f"--input {a.input} is for {', '.join(PAD_SCRIPTS)} or a path JSON file, "
                    f"not --script {a.script}", kind="usage")
    observe = getattr(a, "observe_only", False) or getattr(a, "background", False)
    if a.script == "prepare" and a.input != "pad" and not observe:
        raise Abort(EXIT_USAGE, "prepare drives the virtual pad: add --input pad", kind="usage")
    if getattr(a, "background", False) and a.script == "kilt-motion":
        raise Abort(EXIT_USAGE, "--background: kilt-motion drives GRB, which needs it in front; the background route "
                    "doesn't drive (notes §3.4)", kind="usage")
    if getattr(a, "observe_only", False) and a.script != "prepare":
        raise Abort(EXIT_USAGE, "--observe-only is for prepare", kind="usage")
    if a.script == "prepare" and a.sequence:
        raise Abort(EXIT_USAGE, "prepare has fixed moves: --sequence is for kilt-motion", kind="usage")
    t = _target(a)
    rd = _run_dir(a)
    steps, aborted, metric, code = [], None, None, EXIT_OK
    extra = {}                             # a script's own top-level keys (kilt-motion: "phases"), kept on an abort
    try:
        metric = (SCRIPTS.get(a.script) or script_path)(a, t, rd, steps, extra)
    except Abort as e:
        if e.code in (EXIT_USAGE, EXIT_REFUSED, EXIT_NOGAME) and not steps:
            raise
        aborted, code = {"reason": e.reason, "kind": e.kind}, e.code
        extra.setdefault("abort_detail", {k: v for k, v in e.extra.items() if k != "log"})   # e.g. the guard's events
    res = {"script": a.script, "steps": steps, "aborted": aborted["reason"] if aborted else None,
           "abort_kind": aborted["kind"] if aborted else None, "metric": metric,
           "error": aborted["reason"] if aborted else None}
    res.update({k: v for k, v in extra.items() if k not in res})
    with open(os.path.join(rd, "run.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    return emit(res, code, "run")


def cmd_hem(a):
    files, phases, meta = load_burst(a.frames)
    if not files:
        raise Abort(EXIT_USAGE, f"no frames in {a.frames}", kind="usage")
    rd = _run_dir(a, required=False)
    static = set(a.static.split(",")) if a.static else None
    frames = [png_read(p) for p in files]
    mask = a.mask or (os.path.join(rd, "hem_mask.png") if rd else None)
    if a.baseline:
        with open(a.baseline, encoding="utf-8") as fh:
            base = json.load(fh)
        if [frames[0].w, frames[0].h] != base["frame_size"]:
            raise Abort(EXIT_NEG, f"frame size {frames[0].w}x{frames[0].h} differs from the baseline's "
                        f"{base['frame_size']}: same window size and --scale, please", kind="indeterminate")
        if a.roi:
            base["roi"] = list(a.roi)
        if static:
            base["static_phases"] = sorted(static)
        verdict, detail, summ, per = hem_judge(base, frames, phases)
        if mask:
            mask_png(mask, frames[len(frames) // 2], base, summ["gain"])
        ok = verdict in ("hangs", "rides_up")
        return emit({"verdict": verdict, "detail": detail, "run": summ, "mask": mask,
                     "error": None if ok else f"verdict {verdict}: {detail.get('why', 'no clear answer')}",
                     "abort_kind": None if ok else verdict,
                     "baseline": {k: base["stats"].get(k) for k in ("drop", "hem_rel", "w_rel", "band_cov", "below_sim")},
                     "per_frame": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items()
                                    if k not in ("lens", "below")} for p in per] if a.per_frame else None},
                    EXIT_OK if ok else EXIT_NEG, "hem")
    if not (a.roi and a.sample):
        raise Abort(EXIT_USAGE, "calibration needs --roi and --sample (and ideally --bg)", kind="usage")
    x, y, w, h = a.roi
    bg = a.bg or [(x, y + int(0.85 * h), w, h - int(0.85 * h))]
    base = hem_calibrate(frames, phases, tuple(a.roi), a.sample, bg, static)
    base.update({"tool": "grb_drive", "version": VERSION, "kind": "hem-baseline", "source": os.path.abspath(a.frames),
                 "frame_size": [frames[0].w, frames[0].h], "sample": [list(b) for b in a.sample],
                 "bg": [list(b) for b in bg]})
    summ = base["stats"]
    # repeatability: the burst's two halves judged against the whole
    half = len(frames) // 2
    checks = {}
    for name, part in (("first_half", frames[:half]), ("second_half", frames[half:])):
        ph = (phases[:half] if name == "first_half" else phases[half:]) if phases else None
        checks[name] = hem_judge(base, part, ph)[:2]
    if a.save_baseline:
        with open(a.save_baseline, "w", encoding="utf-8") as fh:
            json.dump(base, fh, indent=1)
    if mask:
        mask_png(mask, frames[len(frames) // 2], base)
    repeat_ok = all(v[0] == "hangs" for v in checks.values())
    return emit({"baseline": a.save_baseline, "stats": summ, "band_d": base["band_d"], "mask": mask,
                 "self_check": {k: {"verdict": v[0], **v[1]} for k, v in checks.items()},
                 "kilt_bins": base["model"]["lut"].count("1"),
                 "error": None if repeat_ok else "the burst's halves don't both read 'hangs'"},
                EXIT_OK if repeat_ok else EXIT_NEG, "hem calibrate")


def cmd_release(a):
    """Key-ups for whatever killed runs left held (their held files outlived them). Ups only, to
    whichever window is in front: key state is system-wide, and an up for a key that is already
    up does nothing."""
    if not a.dry_run:
        _granted(a, "release (it sends key-ups)")
    runs = release_stale(dry=a.dry_run)
    left = [r for r in runs if r["unreleased"]]
    return emit({"held_dir": HELD_DIR, "runs": runs, "dry_run": a.dry_run,
                 "error": "some keys could not be let go of" if left else None,
                 "abort_kind": "unreleased" if left else None}, EXIT_NEG if left else EXIT_OK, "release")


def cmd_record(a):
    _granted(a, "record (it watches GRB's and Ubisoft Connect's windows"
             + (", and logs what is pressed in them)" if a.log_input else ")"))
    if not 0.2 <= a.hz <= 10:
        raise Abort(EXIT_USAGE, "--hz must be between 0.2 and 10", kind="usage")
    rd = _run_dir(a)
    out = os.path.join(rd, "record")
    if os.path.exists(os.path.join(out, "index.jsonl")):
        raise Abort(EXIT_USAGE, f"{out} already holds a recording: give a new --run-dir", kind="usage")
    stop_file = os.path.abspath(a.stop_file or os.path.join(rd, "STOP"))
    if os.path.exists(stop_file):
        raise Abort(EXIT_USAGE, f"the stop file {stop_file} exists already: remove it first", kind="usage")
    desk = LiveDesk(a.method)
    guard = ilog = None
    try:
        if a.log_input:
            ilog = InputLog(xinput=_xinput())
            guard = Guard(mouse=True, observer=ilog.observe)
            if not guard.start():
                raise Abort(EXIT_INTERNAL, "could not install the hooks for --log-input; nothing recorded",
                            kind="guard_failed")
            ilog.start()
        log(f"recording GRB's and Ubisoft Connect's windows at {a.hz:g} Hz into {out} until the world shows "
            f"(at most {a.max_s:g} s; to stop early, create {stop_file})"
            + ("; logging input in those windows, scoped" if ilog else ""))
        res = record_loop(desk, out, a.hz, a.max_s, a.world_s, stop_file, a.scale, ilog,
                          hooks_ok=(lambda: guard.alive) if guard else None)
    finally:
        try:
            if ilog:
                ilog.stop()
        finally:
            try:
                if guard:
                    guard.stop()
            finally:
                desk.close()
    res.update(fallbacks=desk.fallbacks, stop_file=stop_file, input_logged=bool(ilog))
    kind = {"world": None, "stop_file": None, "max_s": "did_not_arrive", "max_frames": "did_not_arrive",
            "interrupted": "halted", "capture_failed": "capture_failed"}.get(res["stopped"], "internal")
    err = None if kind is None else f"recording stopped ({res['stopped']}) before GRB's world showed"
    return emit(dict(res, error=err, abort_kind=kind), EXIT_OK if kind is None else EXIT_NEG, "record")


def _launch_keeper(guard, thread=True):
    """await-game --background (notes §3.4, D3): the launch's windows (Connect's, GRB's two splash windows,
    then its main window, a window of its own) take the front by themselves. Each time one does, the front
    goes back to the maintainer's window, with the run's own rules (Keys._keep_decide): a click that landed
    on one of them, on any GRB window or on a window picker, Alt+Tab, or the front coming from a picker is
    their choice, left alone until the front leaves GRB; a refused give-back is tried again 1, 2, 4, 8 s
    apart. Before any launch window shows, it only follows the maintainer's window. Nothing is sent; the
    guard only listens. Returns keep(game): called each await tick with the launch's windows, it returns
    the keeper's notes since the last call. The keeper's thread (every 50 ms) does the work, so the await
    loop never waits on a give-back, and runs until keep.stop(); with thread=False (the selftest) keep()
    decides itself."""
    k = Keys(None, guard, dry=False)
    k.background = True
    fg = foreground()
    k._fg_mine = fg if fg and not _is_shell(fg) and not _game_window(fg) else _their_window()
    seen = [0]

    def keep(game):
        k.keep_from = set(game)
        if not thread:
            k._keep_focus()
        new = k.log[seen[0]:]
        seen[0] += len(new)
        return new
    keep.keys, keep.stop = k, k.stop.set
    if thread:
        k.keeper_start()
    return keep


def cmd_await(a):
    _granted(a, "await-game (it watches Ubisoft Connect's and GRB's windows)")
    rd = _run_dir(a)
    refs = refs_load(a.connect_refs)
    if "splash" not in refs.get("states", {}):
        raise Abort(EXIT_USAGE, f"{a.connect_refs} has no 'splash' state", kind="usage")
    desk = LiveDesk(a.method)
    guard = keep = None
    try:
        if a.background:                 # the guard only listens: the keeper's choice rules need clicks and Alt+Tab
            guard = Guard(mouse=True)
            if not guard.start():
                raise Abort(EXIT_INTERNAL, "could not install the real-input guard hooks", kind="guard_failed")
            keep = _launch_keeper(guard)
        log(f"waiting up to {a.max_s:g} s for GRB's main window (read-only; Ubisoft Connect is only watched)")
        res = await_loop(desk, refs, os.path.join(rd, "await"), max_s=a.max_s, screen_s=a.connect_screen_s,
                         connect_max_s=a.connect_max_s, keeper=keep)
        if keep is not None and res.get("stopped") == "ready":
            time.sleep(AWAIT_KEEP_AFTER_S)         # GRB's main window takes the front again around "ready"
            res["keeper_after_ready"] = keep(keep.keys.keep_from)
    finally:
        if keep is not None:
            keep.stop()
        if guard is not None:
            guard.stop()
        desk.close()
    if res.get("pid"):
        CTX["pid"] = res["pid"]
    kind = {"ready": None, "interrupted": "halted"}.get(res["stopped"], res["stopped"])
    err = None if kind is None else {
        "connect_screen": "Ubisoft Connect showed a screen that isn't its launch splash (a sign-in, terms, an update, "
                          "a save conflict?): a person decides; nothing was clicked",
        "connect_stuck": "Ubisoft Connect stayed up too long; nothing was clicked",
        "did_not_arrive": "GRB's main window never came up"}.get(kind, "stopped")
    return emit(dict(res, error=err, abort_kind=kind), EXIT_OK if kind is None else EXIT_NEG, "await-game")


def cmd_selftest(a):
    checks = selftest(a.no_input, a.keep, a.force_window, a.no_window)
    failed = [c["name"] for c in checks if c["ok"] is False]
    skipped = [c["name"] for c in checks if c["ok"] is None]
    return emit({"result": "fail" if failed else "pass", "failed": failed, "skipped": skipped, "checks": checks,
                 "error": f"{len(failed)} check(s) failed" if failed else None},
                EXIT_NEG if failed else EXIT_OK, "selftest")


class _Parser(argparse.ArgumentParser):
    """argparse that reports a usage error as JSON (exit 2) instead of printing and exiting."""

    def error(self, message):
        self.print_usage(sys.stderr)
        raise Abort(EXIT_USAGE, message, kind="usage")


def build_parser():
    shared = _Parser(add_help=False)
    shared.add_argument("--pid", type=int, help="look at exactly this process (never pick GRB by name)")
    shared.add_argument("--run-dir", help="every file this command writes goes under here")
    shared.add_argument("--granted", help="\"<who said yes, when>\": required to send input or close the game")
    shared.add_argument("--exe", action="append", help="process image to target (default GRB.exe, GRB_vulkan.exe)")
    shared.add_argument("--hwnd", type=lambda s: int(s, 0), help="target this window handle instead")
    shared.add_argument("--mem-mb", type=int, default=1536, help="Job Object memory cap (default 1536)")
    shared.add_argument("--frame-budget-mb", type=int, default=FRAME_BUDGET >> 20,
                        help=f"frames held in memory during a burst before the rest spill to disk as raw files "
                             f"(default {FRAME_BUDGET >> 20}; lower it when the machine is short of RAM)")
    shared.add_argument("--deadline-s", type=float, default=None,
                        help=f"input stops by itself after this many seconds (default {DEADLINE_S:g}; a path run: "
                             "its step budget plus 60 s; 0 = never); keep it under the caller's own bound, which "
                             "kills without letting go of keys")

    ap = _Parser(prog="grb_drive.py", description=__doc__.split("\n\n")[0], parents=[shared],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true", help="the offline selftest (needs no game)")
    ap.add_argument("--no-input", action="store_true", help="selftest: skip the keyboard/mouse part")
    ap.add_argument("--no-window", action="store_true",
                    help="selftest: logic checks only (no window, focus, input or capture on this desktop)")
    ap.add_argument("--keep", help="selftest: keep the captured test frames here")
    ap.add_argument("--force-window", action="store_true",
                    help="selftest: pop the test window even while GRB runs (it takes focus)")
    ap.add_argument("--selftest-child", help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd")

    def common(p, focus=False):
        p.add_argument("--method", default="auto", choices=("auto",) + METHODS + OPT_IN,
                       help="auto tries dxgi, bitblt, printwindow; wgc only when named (not yet run live)")
        p.add_argument("--scale", type=int, default=None, choices=(1, 2, 4),
                       help="downsample saved frames by this (default 1; 2 for run --script kilt-motion)")
        if focus:
            p.add_argument("--wait-focus", type=float, default=10.0,
                           help="seconds to wait for the game to be in front at the start (default 10)")
            p.add_argument("--take-focus", action="store_true", help="try to bring the game to the front first")

    sub.add_parser("find", parents=[shared], help="locate GRB's window")
    p = sub.add_parser("capture", parents=[shared], help="grab frames of the game window")
    common(p, True)
    p.add_argument("--burst", type=int, default=1)
    p.add_argument("--interval-ms", type=int, default=100)
    p.add_argument("--during", nargs="+", help="input sequence to run while capturing (needs --granted)")
    p = sub.add_parser("send", parents=[shared], help="send an input sequence to GRB (needs --granted)")
    common(p, True)
    p.add_argument("seq", nargs="+")
    p.add_argument("--keys-only", action="store_true", help="the guard watches the keyboard only")
    p = sub.add_parser("ref", parents=[shared], help="manage reference screens")
    common(p)
    p.add_argument("action", choices=("add", "list", "drop"))
    p.add_argument("name", nargs="?")
    p.add_argument("--refs", required=True)
    p.add_argument("--region", action="append", type=_fbox)
    p.add_argument("--grid", type=int, nargs=2, default=(32, 18))
    p.add_argument("--corr-min", type=float, default=0.85)
    p.add_argument("--mad-max", type=float, default=0.10)
    p.add_argument("--frame", help="take the sample from this PNG instead of the screen")
    p.add_argument("--detector", choices=("minimap",),
                   help="recognise this state by a detector instead of samples: minimap = GRB's in-world HUD")
    p = sub.add_parser("where", parents=[shared], help="which reference screen is showing")
    common(p)
    p.add_argument("--refs", required=True)
    p.add_argument("--frame", help="classify this PNG instead of the screen")
    p.add_argument("--save", help="also save the frame here")
    p = sub.add_parser("run", parents=[shared], help="run a named script (kilt-motion, prepare, quit) or a path JSON")
    common(p, True)
    p.add_argument("--script", required=True, help="kilt-motion | prepare | quit | path.json")
    p.add_argument("--background", action="store_true",
                   help="a path JSON while the maintainer works (notes §3.4): GRB stays behind their windows; only "
                        "\"focus\": \"blip\" steps borrow the focus, at gaps in their input; prepare: observe only")
    p.add_argument("--observe-only", action="store_true",
                   help="prepare: read the start state from frames (world, HUD, light) and send nothing")
    p.add_argument("--refs", help="reference screens for a path JSON")
    p.add_argument("--baseline", help="kilt-motion: the vanilla hem baseline, for a verdict")
    p.add_argument("--interval-ms", type=int, default=100, help="kilt-motion, prepare: frame interval (default 100)")
    p.add_argument("--stand-by", default="sprint", choices=("sprint", "crouch"),
                   help="prepare: how to make sure the operator stands. sprint (default): a held sprint, checked "
                        "on the minimap (GRB ends a sprint standing); crouch: toggle --stance-button and watch")
    p.add_argument("--stance-button", default="B", choices=("A", "B", "X", "Y", "LB", "RB", "LS", "RS", "UP", "DOWN",
                                                              "LEFT", "RIGHT"),
                   help="prepare: the pad button that toggles crouch (default B, from launch-era lists; live on "
                        "2026-12-04 B was 'back' in a menu but did not crouch in the world)")
    p.add_argument("--need-day", action="store_true",
                   help="prepare: stop (exit 1, not_day) unless GRB shows daylight; without it, night is only flagged")
    p.add_argument("--sequence", help="kilt-motion: override the motion sequence")
    p.add_argument("--input", default="keys", choices=INPUTS,
                   help="kilt-motion or a path JSON: keys (SendInput, the default) or pad (a virtual Xbox 360 "
                        "pad on the ViGEm bus, tools/grb_drive_pad.py; GRB must still be in front)")
    p.add_argument("--pad-repeat-ms", type=int, default=PAD_REPEAT_MS,
                   help=f"--input pad: a held segment resends its report every N ms, like a real pad (default "
                        f"{PAD_REPEAT_MS}); 0 = one report per segment, as before 2026-12-04")
    p.add_argument("--min-motion", type=float, default=MOTION_MIN,
                   help=f"kilt-motion: exit 1 did_not_arrive unless the median walk/sprint/turn frame differs from "
                        f"standing this many times more than the median stand frame does (default {MOTION_MIN:g}; "
                        f"0 = no check)")
    p.add_argument("--wait-exit", type=float, default=90.0, help="quit, or a path ending at \"gone\": seconds to wait for the exit (default 90)")
    p.add_argument("--confirm-key", help="quit: press this once if the game is still up (a confirmation dialog)")
    p.add_argument("--confirm-after", type=float, default=8.0, help="quit: seconds before --confirm-key")
    p = sub.add_parser("hem", parents=[shared], help="hem metric: calibrate on vanilla, or judge a run")
    p.add_argument("--frames", required=True)
    p.add_argument("--roi", type=_box)
    p.add_argument("--sample", type=_box, action="append")
    p.add_argument("--bg", type=_box, action="append")
    p.add_argument("--baseline")
    p.add_argument("--save-baseline")
    p.add_argument("--static", help="phases to use for position stats "
                                    "(default: all but walk/sprint/turn and stop/settle)")
    p.add_argument("--mask", help="write a debug PNG of the kilt mask on the middle frame")
    p.add_argument("--per-frame", action="store_true")
    p = sub.add_parser("release", parents=[shared],
                       help="let go of keys a killed run left held down (needs --granted, unless --dry-run)")
    p.add_argument("--dry-run", action="store_true", help="list them, send nothing")
    p = sub.add_parser("record", parents=[shared],
                       help="watch a launch by hand: frames of GRB's and Ubisoft Connect's windows until the world "
                            "(needs --granted; sends nothing, takes no focus)")
    p.add_argument("--method", default="auto", choices=("auto", "dxgi", "bitblt"),
                   help="auto: DXGI duplication per monitor, BitBlt where that fails")
    p.add_argument("--scale", type=int, default=None, choices=(1, 2, 4), help="downsample saved frames (default 2)")
    p.add_argument("--hz", type=float, default=RECORD_HZ, help=f"grabs a second (default {RECORD_HZ:g})")
    p.add_argument("--max-s", type=float, default=RECORD_MAX_S, help=f"stop after this long (default {RECORD_MAX_S:g})")
    p.add_argument("--world-s", type=float, default=RECORD_WORLD_S,
                   help=f"stop once GRB shows its HUD minimap this long (default {RECORD_WORLD_S:g})")
    p.add_argument("--stop-file", help="stop when this file appears (default: D/STOP)")
    p.add_argument("--log-input", action="store_true",
                   help="also log what is pressed while GRB or Ubisoft Connect is in front: navigation keys by "
                        "name, any other key as 'char key', clicks and wheel with positions, pad button edges; "
                        "nothing from other apps (notes §3.2)")
    p = sub.add_parser("await-game", parents=[shared],
                       help="from a Steam launch until GRB's main window is up: read-only, Ubisoft Connect only "
                            "watched, never clicked (needs --granted; notes §3.3)")
    p.add_argument("--method", default="auto", choices=("auto", "dxgi", "bitblt"),
                   help="auto: DXGI duplication per monitor, BitBlt where that fails")
    p.add_argument("--max-s", type=float, default=AWAIT_MAX_S,
                   help=f"give up after this long (default {AWAIT_MAX_S:g})")
    p.add_argument("--background", action="store_true",
                   help="the background route (notes §3.4): give the front back each time a new GRB or Connect window "
                        "takes it, once per window; still nothing is sent or clicked")
    p.add_argument("--connect-screen-s", type=float, default=AWAIT_CONNECT_SCREEN_S,
                   help=f"stop if Connect holds a screen other than its launch splash this long (default "
                        f"{AWAIT_CONNECT_SCREEN_S:g})")
    p.add_argument("--connect-max-s", type=float, default=AWAIT_CONNECT_MAX_S,
                   help=f"stop if Connect shows at all this long (default {AWAIT_CONNECT_MAX_S:g})")
    p.add_argument("--connect-refs", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "paths",
                                                          "connect-screens.json"),
                   help="Connect's launch splash (default tools/paths/connect-screens.json)")
    return ap


def main(argv=None):
    ap = build_parser()
    try:
        a = ap.parse_args(argv)
    except Abort as e:
        return emit({"error": e.reason, "abort_kind": e.kind}, e.code)
    except SystemExit as e:                # --help
        if e.code in (0, None):
            return EXIT_OK
        return emit({"error": "usage: see --help", "abort_kind": "usage"}, EXIT_USAGE)
    if not IS_WIN:
        return emit({"error": "Windows only"}, EXIT_INTERNAL)
    CTX["granted"] = a.granted
    CTX["pid"] = a.pid
    if hasattr(a, "scale") and a.scale is None:
        # kilt-motion at full size holds ~950 MB of frames and spends ~26 s writing PNGs (151 ms a frame at
        # 1584x861 on SylDesk); at 2 it is ~240 MB and ~4 s, well inside the orchestrator's 60 s bound.
        half = a.cmd == "record" or (a.cmd == "run" and getattr(a, "script", None) in ("kilt-motion", "prepare"))
        a.scale = 2 if half else 1
    global FRAME_BUDGET, PAD_REPEAT_MS
    FRAME_BUDGET = max(0, a.frame_budget_mb) << 20
    if getattr(a, "pad_repeat_ms", None) is not None:
        if not 0 <= a.pad_repeat_ms <= 1000:
            return emit({"error": "--pad-repeat-ms must be 0..1000", "abort_kind": "usage"}, EXIT_USAGE, a.cmd)
        PAD_REPEAT_MS = a.pad_repeat_ms
    capped = memory_cap(a.mem_mb)
    set_dpi_aware()
    kernel32.SetConsoleCtrlHandler(_CTRL_HANDLER, True)   # Ctrl+Break / a closed console: let go of keys first
    try:
        if a.selftest_child:
            return selftest_child(a.selftest_child)
        if a.selftest:
            return cmd_selftest(a)
        if not a.cmd:
            ap.print_help(sys.stderr)
            return emit({"error": "no command"}, EXIT_USAGE)
        if a.cmd == "ref" and a.action in ("add", "drop") and not a.name:
            raise Abort(EXIT_USAGE, "ref add/drop needs a state name", kind="usage")
        return {"find": cmd_find, "capture": cmd_capture, "send": cmd_send, "ref": cmd_ref, "where": cmd_where,
                "run": cmd_run, "hem": cmd_hem, "release": cmd_release, "record": cmd_record,
                "await-game": cmd_await}[a.cmd](a)
    except Abort as e:
        return emit(dict(error=e.reason, abort_kind=e.kind, **e.extra), e.code, a.cmd)
    except MemoryError:
        return emit({"error": f"memory cap ({a.mem_mb} MB) reached", "capped": capped}, EXIT_INTERNAL, a.cmd)
    except Exception as e:  # noqa: BLE001 - one JSON object on stdout, always
        import traceback
        traceback.print_exc(file=sys.stderr)
        return emit({"error": repr(e)}, EXIT_INTERNAL, a.cmd)
    finally:
        left = _release_everything()
        if left:
            log(json.dumps({"unreleased": [list(x) for x in left], "held_dir": HELD_DIR,
                            "hint": "press and let go of these keys, or run `release --granted G`"}))


if __name__ == "__main__":
    sys.exit(main())
