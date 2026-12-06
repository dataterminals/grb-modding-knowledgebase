#!/usr/bin/env python3
"""grb_harness.py — run one in-game test of a GRB mod end to end, and always take it out again.

The orchestrator of the test harness in meta/test-harness.md (§10 is the contract, §11 the
sequence). It has no game logic of its own. It chains the layer tools, each a separate script
that prints one JSON object on stdout and exits with the contract's codes, and it keeps the one
rule the sequence exists for. Stdlib only; Windows. It never touches the game or the install
itself: launching, killing, the put-in and the take-out are layer 1's, behind layer 1's guards.

THE LAYERS (each run as `python tools\\<tool> ...` from the repo root; stdout parsed as JSON)
  1  grb_launch_watch.py  probe, hook show / hook run, check, watch       required
  2  grb_drive.py         the in-world script and the quit script        per the run spec
  3  grb_memprobe.py      the read-only kilt probe                       per the run spec
  4  atk_repack.py        a headless repack of copies into staging       only if the spec asks

THE SEQUENCE (§11)
  0  pre-flight, nothing written: probe (known build, no GRB, no ATK) -> hook show putin and
     takeout (both pins match) -> the spec's own preflight steps, if any (read-only, such as
     `grb_drive_pad.py probe`: is the pad's bus there?) -> check start. A failed guard refuses
     (exit 5); a failed check or required preflight step stops the run (exit 1).
  1  repack, only if the spec has one (layer 4), one pair at a time: `atk_repack.py repack
     <folder> --run-dir <run>\\repack --max-seconds 600` (exit 0 = IN SYNC; its JSON names
     forge_out, the staging forge), then `atk_repack.py compare <forge_out> --expected <forge>
     --max-seconds 300` (exit 0 = equivalent). Any non-zero exit stops the run here: nothing
     was put in, so there is nothing to take out.
  2  put-in: hook run putin, then check launch. If either fails -> 6; the game never launched.
  3  watch --launch <spec> --until world --kill-on-hang --takeout-after never (layer 1's
     default hang rules). The watch JSON's `alive` says whether the game is up; a pid alone
     proves nothing (after a hand-off it can name an exited process). reached and alive -> 4.
     Not alive (hang killed, crash, exit, no process) -> 6. Alive short of the world (a
     timeout, a hang the kill didn't end) -> 5, without 4.
  3u the UNATTENDED route, when the spec has to_world (meta/test-harness.md section 11.1; the
     maintainer's answer to section 8, 2026-12-04: "Yes, it owns it"): layer 2's await-game starts
     first, in the background (it leaves out windows already open when it starts), and the launch
     waits for its "... for GRB's main window" line (at most 30 s, then 2 s more). Layer 1's watch
     then launches and guards the launch in the background, with --stop-file <run>\\watch.STOP.
     With await-game's pid, layer 2's path runs from the title to the world: its classifier decides
     the world. Then the
     stop file ends layer 1's watch (stopped, nothing killed; by its PID after 30 s). The launch
     happens only while await-game still runs; after a failed await-game, layer 1 gets up to 180 s
     to reach its own launch verdict before any stop file. A hang or crash layer 1 saw comes first
     (no path into it); a watch that ended with no game alive stops await-game early and sends the
     run to step 6, and a watch we stopped with no game alive makes step 6 wait before its probe.
     await-failed / path-failed (any layer-2 stop, real_input included) go to step 5.
  4  in the world, each tool given --pid P: in_world.prepare (layer 2, a known start) runs first when
     the spec has one; if it stops, the probe and the drive are skipped (prepare-failed, unjudged) and
     the run goes to step 5. Then the probe (layer 3) starts first, with
     --ready-file <its run-dir>\\ready; the orchestrator waits for that file (ready_timeout)
     while watching whether the probe exits early. Then a stderr line asks the maintainer to
     click into the GRB window (not when the drive's args say --take-focus) and the drive starts. No
     file in time -> probe_not_ready: true, and the drive starts anyway. Both run to the end.
  5  the end tool (layer 2's quit script). Its exit 0 means the game exited -> 6. If it is
     missing or fails, a stderr line asks the maintainer to quit, then watch --pid P --until
     exit --stall 600 (a static pause menu is not a hang; not-responding still is). A game
     still alive when it ends -> outcome test-still-in, exit 1, and NO take-out: the hub
     takes over.
  6  probe; only when the last watch's `alive` is not true AND probe's running.grb is empty:
     hook run takeout, then check end. A vanilla run (putin false) takes nothing out: once probe
     shows no GRB, it runs check end only.
  7  report.json and report.md in the run folder; the run folder is also printed on stderr.

  THE RULE: once `hook run putin` has run, even if it failed, every path ends in the take-out
  and the end checks, unless a GRB is still alive, and then the report says test-still-in.
  An internal error or Ctrl+C during steps 2-5 goes to step 6 as well.

USAGE
  python grb_harness.py --selftest
  python grb_harness.py plan tools\\harness\\s1a.run.json [--run-root DIR]
  python grb_harness.py run  tools\\harness\\s1a.run.json --granted "<who said yes, when>" [--run-root DIR]

  plan acts on nothing. It checks the spec, the files and the tools, prints the steps a run
  would take (stderr), and runs only `grb_launch_watch.py hook show` (read-only) for the pins.
  A run outlives a 10-minute tool call: start it in the background and read report.md.

RUN SPEC (tools\\harness\\<test>.run.json; relative paths are relative to the spec file)
  contract 1, label, hooks, launch steam|none|exe              required
  lane, machine, about, note                                   for people (machine: a mismatch
                                                               with COMPUTERNAME is a note)
  preflight: [step, ...] (none)                                step 0, after the pins and before
                                                               check start; read-only checks, no
                                                               --pid, never --granted (a step
                                                               saying granted: true is an error)
  until world|menu (world), watch_minutes (30), refs (null)    step 3's watch
  to_world: {await: step, path: step} (null)                   step 3u, the unattended route: layer 2's
                                                               await-game and its path to the world;
                                                               needs until world and launch steam|exe
  pins: {of, files: {"tools/<file>": "<SHA-256>"}} (null)     tool pins, each file hashed with CRLF read
                                                               as LF; a mismatch refuses (exit 5)
                                                               before any call
  steam_input: "off" (absent)                                  pre-flight: probe's steam_input.off must
                                                               be true, else preflight-failed (nothing
                                                               put in); read-only, never changed
  putin: true|false (true)                                     false: a vanilla run (a calibration): no
                                                               hook show, put-in or take-out; check
                                                               start and check end still run
  repack: null, or {tool ("atk_repack.py"), optional, force (false), max_seconds (600),
          compare_max_seconds (300), pairs: [{folder, expected}, ...]}       step 1
  in_world: {prepare: step (kind prepare, first), probe: step + ready_file (false),
             ready_timeout (60); drive: step}                                      step 4
  end: a step, with fallback "maintainer"                      step 5
  end_wait_minutes (10)                                        step 5's watch --max-minutes
  verdict: {source, path, rules: [{le|lt|ge|gt|eq: x, say}], else ("unclear"), note,
            cross_check: {source, path, map: {raw: say}},
            segments: {from ("<drive>.py"), phases: [names], min_samples (20), skip_first_s (0.5)}}
  bounds: {probe, hook_show, preflight, check, hook_run, in_world, end}, seconds (defaults below)
  a step: {tool: "<file>.py in tools\\", args: [...], optional (false), name, bound
           (alias bound_seconds), granted (true), note}. The orchestrator adds --pid, --run-dir
           and --granted itself (--granted unless the step says granted: false), so a spec may
           not carry them. Layer 4 gets neither --pid nor --granted.
  A missing tool: an optional step is skipped ("tool not on this branch"); a non-optional one
  makes plan report it and run refuse (exit 5) before any call. So do a repack pair's missing
  folder or expected forge.

BOUNDS
  Every call has one: a step's bound, else (the probe) its --seconds + 60 for the locate, else
  its own --seconds / --timeout / --max-minutes, else the bounds default: probe 120 s, hook
  show 120 s, preflight 120 s, check 1800 s, hook run = the hooks file's timeout (else 900 s), in_world 600 s,
  end 300 s. A repack is bounded by its --max-seconds. The watches get the --max-minutes the
  orchestrator passes them. A tool still running 60 s past its bound is stopped with
  `taskkill /PID <its pid> /T /F`, never by image name, and its step records
  stopped_by_orchestrator: true.

VERDICT
  The outcome comes first. A hang or crash in step 3 makes the verdict "hang" or "crash"; a
  run that never reached the world is "not-run". In the world, the primary reading (the
  probe's value against the rules) decides. With a segments block that value is the STANDING
  median: the valid rows of the probe's samples_file ("samples": [[t_s, hem_z_m, waist_z_m],
  ...], ordered by "sample_columns"; layer 3 writes [t_s, null, null] when its rigid check
  fails, and a null makes a row invalid) whose epoch (samples_t0_epoch + t_s) lies inside one
  of the named drive phases (layer 2's phases: [{name, start_epoch, end_epoch}]), each phase's
  first skip_first_s left out while the hem still swings; ratio = rest.sign * (waist_z -
  hem_z) / rest.hem_drop_m, a missing rest.sign being +1. The result is derived.standing {n,
  median, p10, p90, phases_used, rest {hem_drop_m, sign, axis, ratio}}. Medians and
  percentiles only: about one sample in 800 is a single-frame spike, so a min or max never
  decides. The drive's phases are the ones it REACHED, even when it aborted (exit non-zero:
  derived.standing.drive_aborted, said in verdict_why). Without a usable standing median:
    - the probe absent or failed: as with no segments block (cross-check, camera only, eyes);
    - no drive (absent or skipped): the maintainer moved the operator; the whole-run median
      decides;
    - the drive ran but reached no phases: "unclear", the whole-run median reported, not used;
    - the probe can't time its samples (a null samples_t0_epoch or samples_file: a failed
      locate): "unclear", no fallback;
    - fewer than min_samples: "unclear (too few standing samples[; drive aborted])", no
      fallback.
  An unclear run is unjudged: the camera is shown but never promoted. The
  cross-check (layer 2's camera metric) is
  always shown: if it maps to a different answer the verdict reads "<primary> (cross-check
  disagrees: <x>)"; with no primary it gives "<x> (camera only)"; unclear, indeterminate or
  null is shown, never used. Neither -> "loaded, needs eyes" (or "hang"/"crash" if the game
  hung or crashed at the end).

EXIT CODES (§10.1)
  0 the test ran and every step was ok; 1 it ran and something was negative (a failed step or
  check, a hang, a crash, test-still-in), or a pre-flight check failed; 2 a bad run spec or
  usage; 4 an internal error (the JSON is still printed); 5 refused before acting: no
  --granted, a missing non-optional tool, a hook or tool pin mismatch, GRB or ATK running, an
  unknown build, a run folder inside a repo or the install.

GUARDS
  - Tools run with CREATE_NO_WINDOW and stdin closed, so no console window takes the game's
    focus. A tool that overruns is stopped with taskkill /PID /T, except layer 1's watches, which
    are stopped by their PID alone on every path (an overrun, an early stop, Ctrl+C, an error): a
    GRB that layer 1 started (--launch exe), or that a Steam it started launched, sits in its
    tree. The unattended route (to_world) launches through Steam only, and only with Steam
    already running.
  - The run folder is %USERPROFILE%\\grb_harness\\runs\\<YYYYmmdd-HHMMSS>_<label>\\, or one
    under --run-root. It is refused inside this repo, inside any git checkout, inside a Steam
    library, and inside the install that probe reports. It is also refused if cmd.exe can't see
    the harness.log just written in it: the Microsoft Store build of Python hides new files under
    %LOCALAPPDATA% and %APPDATA% from every other process, so PowerShell couldn't run the put-in
    from there (S1a's first run, 2026-12-03). That check runs after the probe, before anything else. Each layer writes under
    <run>\\<step>\\; each call's stderr is teed live to <run>\\<step>.stderr.log.
  - report.json and report.md write C:\\Users\\<user> for the profile path; the stdout JSON
    keeps real paths, as §10.1 asks.
  - It caps its own memory with a Job Object (1.5 GB per process; layer 1's memory_cap).
"""

import argparse
import copy
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
IS_WIN = os.name == "nt"

if HERE not in sys.path:
    sys.path.insert(0, HERE)
try:
    from grb_launch_watch import memory_cap, scrub, child_sees, packaged_python, steam_input_state
    LAYER1_IMPORT_ERROR = None
except Exception as _e:      # layer 1 mid-edit or broken: keep the contract and pseudonymity, say so
    LAYER1_IMPORT_ERROR = f"{type(_e).__name__}: {_e}"

    def memory_cap(mb_limit=1536):
        return False

    def scrub(text):
        if not text:
            return text
        prof = os.environ.get("USERPROFILE") or os.path.expanduser("~")
        user = os.environ.get("USERNAME") or os.path.basename(prof)
        if prof:
            text = re.sub(re.escape(prof), lambda m: "C:\\Users\\<user>", text, flags=re.I)
            text = re.sub(re.escape(prof.replace("\\", "/")), lambda m: "C:/Users/<user>", text, flags=re.I)
        if user and len(user) >= 3:
            text = re.sub(r"(?i)(\\Users\\|/Users/)" + re.escape(user) + r"\b", r"\1<user>", text)
        return text

    def child_sees(path):            # can't tell without layer 1: a run isn't refused for it
        return None

    def packaged_python():
        return any("\\windowsapps\\" in os.path.normcase(p or "") for p in (sys.executable, sys.prefix))

    def steam_input_state(*args, **kw):
        return {"off": None, "why": "grb_launch_watch.py could not be imported"}

TOOL = "grb_harness"
CONTRACT = 1
LW = "grb_launch_watch.py"
LAYERS = {LW: 1, "grb_drive.py": 2, "grb_drive_pad.py": 2, "grb_memprobe.py": 3, "atk_repack.py": 4}
RESERVED_FLAGS = ("--pid", "--run-dir", "--granted")
GRACE_S = 60.0                  # §10.1: a tool is stopped 60 s past its bound
UNKNOWN_SETTLE_S = 60.0         # a launch watch with no usable result: let a launch in flight show itself
DEFAULT_BOUNDS = {"probe": 120.0, "hook_show": 120.0, "preflight": 120.0, "check": 1800.0, "hook_run": 900.0,
                  "to_world": 900.0, "prepare": 180.0, "in_world": 600.0, "end": 300.0}
# the unattended route (to_world): layer 2's await-game leaves out every window already open when it
# starts, so it must be listening before layer 1 launches. It logs "waiting up to N s for GRB's main
# window ..." right before it takes that snapshot (grb_drive.py cmd_await, 3abfccf and 7ad4203); the
# launch waits for the line, then a moment more. Only await-game prints these words
AWAIT_READY_MARK = "for GRB's main window"
AWAIT_LEAD_MAX_S, AWAIT_SETTLE_S = 30.0, 2.0
STOP_WAIT_S = 30.0              # how long layer 1's launch watch gets to honour its --stop-file
LAUNCH_GRACE_S = 180.0          # after a failed await-game: layer 1's own launch verdict (its 120 s launch
                                # timeout and 45 s hand-off grace) before the watch is stopped
NO_TREE_STEPS = ("watch", "watch-exit")   # layer 1's watches: stopped by PID only, never /T. A GRB that
                                # layer 1 started (--launch exe), or that a Steam it started launched,
                                # sits in its process tree
PROBE_LOCATE_S = 60.0           # layer 3 locates the kilt (12-22 s live; 30.9 s on a fresh launch) before its samples
READY_TIMEOUT_S = 60.0          # the drive's wait for the probe's ready file, counted from the probe's own start
                                # (never from a chat message): 45 s missed a 30.9 s fresh-launch locate plus slack
                                # in layer 2's Part A, 2026-12-03; layer 3 asks for at least 60 s
REPACK_MAX_S, COMPARE_MAX_S = 600.0, 300.0
EXIT_STALL_S = 600.0            # the exit watch's --stall: a static pause menu is not a hang
CREATE_NO_WINDOW = 0x08000000
TOP_KEYS = {"contract", "label", "lane", "machine", "about", "note", "hooks", "refs", "repack", "preflight", "launch",
            "until", "watch_minutes", "in_world", "end", "end_wait_minutes", "verdict", "bounds", "to_world", "pins",
            "steam_input", "putin"}
STEP_KEYS = {"tool", "args", "optional", "name", "bound", "bound_seconds", "granted", "fallback", "note", "about",
             "ready_file", "ready_timeout", "cue_before", "cue_after"}
REPACK_KEYS = {"tool", "optional", "force", "pairs", "max_seconds", "compare_max_seconds", "note", "about"}
RULE_OPS = {"le": lambda v, x: v <= x, "lt": lambda v, x: v < x, "ge": lambda v, x: v >= x,
            "gt": lambda v, x: v > x, "eq": lambda v, x: v == x}
NEVER_USED = {None, "unclear", "indeterminate"}       # cross-check values that are shown, never used
SEGMENT_MIN_SAMPLES, SEGMENT_SKIP_S = 20, 0.5         # verdict.segments defaults
SAMPLES_MAX_BYTES = 64 << 20                          # a samples file past this is not read (RAM discipline)
STEP_NAMES = {"probe", "probe-gate", "hook-show-putin", "hook-show-takeout", "check-start", "repack",
              "putin", "check-launch", "watch", "end", "watch-exit", "takeout", "check-end", "harness",
              "await", "path", "prepare"}
FOCUS_LINE = "click into the GRB window now (layer 2 needs it in front)"


# =========================================================================== small helpers

def now_iso():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def fmt_num(x):
    return f"{x:g}"


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def safe_name(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", str(s)).strip("-") or "x"


def is_under(path, root):
    if not root:
        return False
    try:
        p = os.path.normcase(os.path.realpath(path))
        r = os.path.normcase(os.path.realpath(root))
    except (OSError, ValueError):
        return False
    return p == r or p.startswith(r.rstrip("\\/") + os.sep)


def git_checkout_of(path):
    p = os.path.abspath(path)
    while True:
        if os.path.exists(os.path.join(p, ".git")):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            return None
        p = parent


def default_run_root():
    """%USERPROFILE%\\grb_harness\\runs. Not %LOCALAPPDATA%: under the Microsoft Store build of
    Python, new files there are hidden from PowerShell, so the put-in hook couldn't run (S1a's
    first run, 2026-12-03)."""
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    if not home or home == "~":
        home = tempfile.gettempdir()
    return os.path.join(home, "grb_harness", "runs")


def under_appdata(path):
    """The AppData folder `path` is under (%LOCALAPPDATA% or %APPDATA%), or None. %TEMP% sits under
    %LOCALAPPDATA% but is not redirected for Store Python (verified on SylDesk, 2026-12-03), so a
    path there is None. A heads-up for `plan` only: the run's real guard is child_sees."""
    for t in {os.environ.get("TEMP"), os.environ.get("TMP"), tempfile.gettempdir()}:
        if t and is_under(path, t):
            return None
    for var in ("LOCALAPPDATA", "APPDATA"):
        d = os.environ.get(var)
        if d and is_under(path, d):
            return var
    return None


def invisible_why(run_dir):
    who = ("this Python is the Microsoft Store build, which hides new files under %LOCALAPPDATA% and "
           "%APPDATA% from every other process" if packaged_python() else
           "another process can't see what this one wrote there")
    return (f"refused: cmd.exe can't see the harness.log just written in the run folder {run_dir}: {who}. "
            f"PowerShell couldn't run the put-in from there, and nobody could open the logs. Give --run-root "
            f"outside AppData (the default, %USERPROFILE%\\grb_harness\\runs, works); nothing was put in")


def run_dir_path(run_root, label):
    root = os.path.abspath(run_root or default_run_root())
    base = os.path.join(root, f"{time.strftime('%Y%m%d-%H%M%S')}_{safe_name(label)}")
    p, i = base, 2
    while os.path.exists(p):
        p, i = f"{base}-{i}", i + 1
    return p


def guard_run_dir(path):
    """The reason a run folder is refused, or None."""
    if is_under(path, REPO):
        return f"the run folder {path} is inside this repo ({REPO}); logs and screenshots don't belong there"
    g = git_checkout_of(path)
    if g:
        return f"the run folder {path} is inside a git checkout ({g})"
    if (os.sep + "steamapps" + os.sep) in os.path.normcase(os.path.abspath(path)):
        return f"the run folder {path} is inside a Steam library"
    return None


def last_json(text):
    """The last complete top-level JSON object in text (§10.1: printed last), or None."""
    dec = json.JSONDecoder()
    i, last = 0, None
    while True:
        j = text.find("{", i)
        if j < 0:
            return last
        try:
            obj, end = dec.raw_decode(text, j)
        except ValueError:
            i = j + 1
            continue
        if isinstance(obj, dict):
            last = obj
        i = end


def dig(obj, path):
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and re.fullmatch(r"-?\d+", part) and -len(cur) <= int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def scrub_obj(o):
    """Scrub every string before dumping: scrubbing json.dumps() text misses the doubled backslashes."""
    if isinstance(o, str):
        return scrub(o)
    if isinstance(o, list):
        return [scrub_obj(x) for x in o]
    if isinstance(o, dict):
        return {(scrub(k) if isinstance(k, str) else k): scrub_obj(v) for k, v in o.items()}
    return o


def read_json(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def taskkill_exe():
    p = os.path.join(os.environ.get("SystemRoot") or "C:\\Windows", "System32", "taskkill.exe")
    return p if os.path.isfile(p) else "taskkill"


# =========================================================================== the run spec

class SpecError(Exception):
    pass


def _num(v, where):
    if not is_number(v) or v <= 0:
        raise SpecError(f"{where} must be a positive number, got {v!r}")
    return float(v)


def _tool_name(tool, where):
    if (not isinstance(tool, str) or not tool.endswith(".py") or "/" in tool or "\\" in tool
            or tool != os.path.basename(tool) or tool == "grb_harness.py"):
        raise SpecError(f"{where} must be a script's file name in tools\\, like grb_memprobe.py, got {tool!r}")
    return tool


def norm_step(st, where, kind, warnings, role=None):
    if not isinstance(st, dict):
        raise SpecError(f"{where} must be an object")
    tool = _tool_name(st.get("tool"), f"{where}.tool")
    args = st.get("args", [])
    if not isinstance(args, list) or not all(isinstance(a, str) or is_number(a) for a in args):
        raise SpecError(f"{where}.args must be a list of strings")
    args = [a if isinstance(a, str) else fmt_num(a) for a in args]
    for a in args:
        if a.split("=", 1)[0] in RESERVED_FLAGS + ("--ready-file",):
            raise SpecError(f"{where}.args carries {a.split('=', 1)[0]}: the orchestrator adds --pid, "
                            f"--run-dir, --granted and --ready-file itself")
    for key in ("optional", "granted", "ready_file"):
        if key in st and not isinstance(st[key], bool):
            raise SpecError(f"{where}.{key} must be true or false")
    if "bound" in st and "bound_seconds" in st:
        raise SpecError(f"{where}: give bound or bound_seconds, not both")
    bound = st.get("bound", st.get("bound_seconds"))
    if bound is not None:
        bound = _num(bound, f"{where}.bound")
    fallback = st.get("fallback")
    if kind == "end" and fallback not in (None, "maintainer"):
        raise SpecError(f"{where}.fallback must be \"maintainer\"")
    if kind != "end" and fallback is not None:
        raise SpecError(f"{where}.fallback belongs to the end step only")
    if role != "probe" and ("ready_file" in st or "ready_timeout" in st):
        raise SpecError(f"{where}: ready_file and ready_timeout belong to in_world.probe only")
    # cue_before / cue_after: lines for the maintainer (self-paced motion while the probe samples),
    # printed loud on stderr, which the hub relays; layer 2's injected input proved unreliable live
    for key in ("cue_before", "cue_after"):
        if key in st and (role != "probe" or not isinstance(st[key], str) or not st[key].strip()):
            raise SpecError(f"{where}.{key} must be a non-empty string, on in_world.probe only")
    ready_timeout = _num(st.get("ready_timeout", READY_TIMEOUT_S), f"{where}.ready_timeout")
    for k in sorted(set(st) - STEP_KEYS):
        warnings.append(f"{where}: unknown key {k!r} ignored")
    name = st.get("name")
    if name is not None and not isinstance(name, str):
        raise SpecError(f"{where}.name must be a string")
    return {"tool": tool, "args": args, "optional": st.get("optional", False), "granted": st.get("granted", True),
            "bound_seconds": bound, "fallback": fallback, "kind": kind, "role": role, "layer": LAYERS.get(tool),
            "ready_file": st.get("ready_file", False), "ready_timeout": ready_timeout,
            "cue_before": st.get("cue_before"), "cue_after": st.get("cue_after"),
            "name": safe_name(name or os.path.splitext(tool)[0]), "note": st.get("note")}


def norm_repack(rp, rel, warnings):
    if not isinstance(rp, dict):
        raise SpecError("repack must be null or an object")
    tool = _tool_name(rp.get("tool", "atk_repack.py"), "repack.tool")
    for key in ("optional", "force"):
        if key in rp and not isinstance(rp[key], bool):
            raise SpecError(f"repack.{key} must be true or false")
    pairs = rp.get("pairs")
    if not isinstance(pairs, list) or not pairs:
        raise SpecError("repack.pairs must be a non-empty list of {folder, expected}")
    out = []
    for i, p in enumerate(pairs):
        if not isinstance(p, dict) or not all(isinstance(p.get(k), str) and p[k] for k in ("folder", "expected")):
            raise SpecError(f"repack.pairs[{i}] must be {{folder: <unpack folder>, expected: <forge>}}")
        out.append({"folder": rel(p["folder"]), "expected": rel(p["expected"])})
    for k in sorted(set(rp) - REPACK_KEYS):
        warnings.append(f"repack: unknown key {k!r} ignored")
    return {"tool": tool, "optional": rp.get("optional", False), "force": rp.get("force", False), "pairs": out,
            "max_seconds": _num(rp.get("max_seconds", REPACK_MAX_S), "repack.max_seconds"),
            "compare_max_seconds": _num(rp.get("compare_max_seconds", COMPARE_MAX_S), "repack.compare_max_seconds"),
            "kind": "repack", "role": None, "layer": LAYERS.get(tool), "name": "repack", "note": rp.get("note")}


def norm_in_world(raw, warnings):
    if raw is None:
        return {}
    if isinstance(raw, list):
        raise SpecError("in_world is an object: {\"probe\": step, \"drive\": step}; the probe starts first and "
                        "the drive after the probe's ready file")
    if not isinstance(raw, dict):
        raise SpecError("in_world must be an object: {\"prepare\": step, \"probe\": step, \"drive\": step}")
    for k in raw:
        if k not in ("prepare", "probe", "drive"):
            raise SpecError(f"in_world.{k}: the roles are prepare, probe and drive")
    out, taken = {}, set(STEP_NAMES)
    for role in ("prepare", "probe", "drive"):
        if raw.get(role) is None:
            continue
        if role == "prepare":
            s = norm_step(raw[role], "in_world.prepare", "prepare", warnings, role="prepare")
            s["name"] = "prepare"
            out[role] = s
            continue
        s = norm_step(raw[role], f"in_world.{role}", "in_world", warnings, role=role)
        base, n = s["name"], 2
        while s["name"] in taken:
            s["name"], n = f"{base}-{n}", n + 1
        taken.add(s["name"])
        out[role] = s
    return out


def _norm_reading(vb, where):
    if not isinstance(vb, dict):
        raise SpecError(f"{where} must be an object")
    _tool_name(vb.get("source"), f"{where}.source")
    if not isinstance(vb.get("path"), str) or not vb["path"]:
        raise SpecError(f"{where}.path must be a dotted path into the source's JSON, like stats.ratio_to_rest.median")


def norm_verdict(vb):
    if vb is None:
        return None
    _norm_reading(vb, "verdict")
    rules = vb.get("rules", [])
    if not isinstance(rules, list):
        raise SpecError("verdict.rules must be a list")
    for i, r in enumerate(rules):
        ops = [op for op in RULE_OPS if isinstance(r, dict) and op in r]
        if len(ops) != 1 or not is_number(r[ops[0]]) or not isinstance(r.get("say"), str):
            raise SpecError(f"verdict.rules[{i}] must be {{one of {'/'.join(RULE_OPS)}: number, say: text}}")
    if not isinstance(vb.get("else", "unclear"), str):
        raise SpecError("verdict.else must be a string")
    cc = vb.get("cross_check")
    if cc is not None:
        _norm_reading(cc, "verdict.cross_check")
        if not isinstance(cc.get("map"), dict) or not all(isinstance(v, str) for v in cc["map"].values()):
            raise SpecError("verdict.cross_check.map must map the source's values to verdict words")
    out = dict(vb)
    out.setdefault("else", "unclear")
    out["rules"] = rules
    seg = vb.get("segments")
    if seg is not None:
        if not isinstance(seg, dict):
            raise SpecError("verdict.segments must be an object")
        _tool_name(seg.get("from"), "verdict.segments.from")
        ph = seg.get("phases")
        if not isinstance(ph, list) or not ph or not all(isinstance(p, str) and p for p in ph):
            raise SpecError("verdict.segments.phases must be a non-empty list of phase names, like [\"stand\", \"stop\"]")
        ms = seg.get("min_samples", SEGMENT_MIN_SAMPLES)
        if not isinstance(ms, int) or isinstance(ms, bool) or ms < 1:
            raise SpecError("verdict.segments.min_samples must be a whole number of at least 1")
        sk = seg.get("skip_first_s", SEGMENT_SKIP_S)
        if not is_number(sk) or sk < 0:
            raise SpecError("verdict.segments.skip_first_s must be a number of seconds, 0 or more")
        unknown = sorted(set(seg) - {"from", "phases", "min_samples", "skip_first_s", "note"})
        if unknown:
            raise SpecError(f"verdict.segments: unknown key {unknown[0]!r}")
        out["segments"] = {"from": seg["from"], "phases": list(ph), "min_samples": ms, "skip_first_s": float(sk)}
    return out


def norm_to_world(raw, warnings):
    """The unattended route to the world: {"await": step, "path": step}, both layer 2's."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or set(raw) - {"await", "path", "note", "about"}:
        raise SpecError("to_world must be {\"await\": step, \"path\": step}: layer 2's await-game, then its path "
                        "from the title to the world")
    out = {}
    for role in ("await", "path"):
        if raw.get(role) is None:
            raise SpecError(f"to_world.{role} is required")
        st = norm_step(raw[role], f"to_world.{role}", "to_world", warnings)
        st.update(name=role, role=role)
        out[role] = st
    return out


def norm_pins(raw):
    """Tool pins: {"of": "<which version>", "files": {"<path from the repo root>": "<SHA-256>"}}."""
    if raw is None:
        return None
    if not isinstance(raw, dict) or not isinstance(raw.get("files"), dict) or not raw["files"]:
        raise SpecError("pins must be {\"of\": \"<which version>\", \"files\": {\"tools/<file>\": \"<sha256>\", ...}}")
    files = {}
    for rel, h in raw["files"].items():
        parts = rel.replace("\\", "/").split("/") if isinstance(rel, str) else []
        if not parts or os.path.isabs(rel) or ".." in parts or not rel.strip():
            raise SpecError(f"pins.files: {rel!r} must be a path from the repo root, like tools/grb_drive.py")
        if not isinstance(h, str) or not re.fullmatch(r"[0-9A-Fa-f]{64}", h):
            raise SpecError(f"pins.files[{rel!r}] must be a SHA-256 in hex")
        files["/".join(parts)] = h.upper()
    if raw.get("of") is not None and not isinstance(raw["of"], str):
        raise SpecError("pins.of must be a string")
    return {"of": raw.get("of"), "files": files}


def pin_sha256(path):
    """SHA-256 of a file with CRLF read as LF, so a checkout's line endings (core.autocrlf) don't count."""
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest().upper()


def check_pins(spec, root):
    """[{file, pinned, now, match}] for the spec's tool pins, the files read under `root` (the repo)."""
    out = []
    for rel, want in ((spec.get("pins") or {}).get("files") or {}).items():
        path = os.path.join(root, *rel.split("/"))
        try:
            now = pin_sha256(path)
        except OSError:
            now = None
        out.append({"file": rel, "pinned": want, "now": now, "match": now == want})
    return out


def load_spec(path):
    """(spec, warnings). Raises SpecError on anything a run can't start from."""
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise SpecError(f"no run spec at {path}")
    raw = read_json(path)
    if not isinstance(raw, dict):
        raise SpecError(f"the run spec {path} is not a JSON object")
    warnings = []
    if raw.get("contract") != CONTRACT:
        raise SpecError(f"contract must be {CONTRACT}, got {raw.get('contract')!r}")
    label = raw.get("label")
    if not isinstance(label, str) or not label.strip():
        raise SpecError("label is required")
    if not isinstance(raw.get("hooks"), str) or not raw["hooks"].strip():
        raise SpecError("hooks is required: the lane's hooks file, relative to the spec")
    if raw.get("launch") not in ("steam", "none", "exe"):
        raise SpecError(f"launch must be steam, none or exe, got {raw.get('launch')!r}")
    until = raw.get("until", "world")
    if until not in ("world", "menu"):
        raise SpecError(f"until must be world or menu, got {until!r}")
    refs = raw.get("refs")
    if refs is not None and (not isinstance(refs, str) or not refs):
        raise SpecError("refs must be a path or null")
    d = os.path.dirname(path)

    def rel(p):
        return os.path.normpath(p if os.path.isabs(p) else os.path.join(d, p))

    pf_raw = raw.get("preflight") or []
    if not isinstance(pf_raw, list):
        raise SpecError("preflight must be a list of steps")
    preflight, seen = [], set()
    for i, st in enumerate(pf_raw):
        if isinstance(st, dict) and st.get("granted") is True:
            raise SpecError(f"preflight[{i}]: a pre-flight step acts on nothing, so it never gets --granted")
        s = norm_step(st, f"preflight[{i}]", "preflight", warnings)
        s.update(granted=False, name="pre-" + s["name"])
        if s["name"] in seen:
            raise SpecError(f"preflight[{i}]: two pre-flight steps are named {s['name']}; give one a name")
        seen.add(s["name"])
        preflight.append(s)
    in_world = norm_in_world(raw.get("in_world"), warnings)
    to_world = norm_to_world(raw.get("to_world"), warnings)
    if to_world and until != "world":
        raise SpecError("to_world takes the game into the world: until must be world")
    if to_world and raw.get("launch") != "steam":
        raise SpecError("to_world launches through Steam only (launch steam): with exe, GRB would be layer 1's "
                        "child, inside a process tree a stop could reach; with none, nothing would launch")
    pins = norm_pins(raw.get("pins"))
    if raw.get("steam_input") not in (None, "off"):
        raise SpecError("steam_input must be \"off\" (a pad run needs GRB's buttons) or absent")
    if to_world and (pins is None or raw.get("steam_input") != "off"):
        raise SpecError("to_world needs pins (layer 2's files, by SHA-256) and steam_input \"off\": an unattended "
                        "run checks both before anything")
    putin = raw.get("putin", True)
    if not isinstance(putin, bool):
        raise SpecError("putin must be true or false (false: a vanilla run, nothing put in or taken out)")
    end = norm_step(raw["end"], "end", "end", warnings) if raw.get("end") is not None else None
    if end:
        end["name"] = "end"
    repack = norm_repack(raw["repack"], rel, warnings) if raw.get("repack") is not None else None
    bounds = dict(DEFAULT_BOUNDS)
    ub = raw.get("bounds") or {}
    if not isinstance(ub, dict):
        raise SpecError("bounds must be an object")
    for k, v in ub.items():
        if k not in DEFAULT_BOUNDS:
            raise SpecError(f"bounds.{k} is not one of {', '.join(DEFAULT_BOUNDS)}")
        bounds[k] = _num(v, f"bounds.{k}")
    verdict = norm_verdict(raw.get("verdict"))
    for k in sorted(set(raw) - TOP_KEYS):
        warnings.append(f"unknown key {k!r} ignored")
    tools_in_world = {s["tool"] for s in in_world.values()}
    if not putin and raw.get("repack") is not None:
        raise SpecError("a vanilla run (putin false) has nothing to repack")
    # a tool's own --deadline-s must sit under its bound, so it stops itself with its JSON (a pad left
    # neutral and unplugged) before the orchestrator would kill it (layer 2's advice, 2026-12-04)
    steps_ = (list(preflight) + list((to_world or {}).values()) + list(in_world.values()) + ([end] if end else []))
    for st in steps_:
        dl = _flag_value(st["args"], "--deadline-s")
        if dl is not None and dl >= step_bound(st, bounds):
            raise SpecError(f"{st['kind']} step {st['name']}: --deadline-s {fmt_num(dl)} is not under its bound "
                            f"({fmt_num(step_bound(st, bounds))} s): the tool would be killed before it stops itself")
    if verdict:
        for where, vb in (("verdict", verdict), ("verdict.cross_check", verdict.get("cross_check"))):
            if vb and vb["source"] not in tools_in_world:
                warnings.append(f"{where} reads {vb['source']}, which no in_world step runs")
        seg = verdict.get("segments")
        if seg and seg["from"] not in tools_in_world:
            warnings.append(f"verdict.segments takes its phases from {seg['from']}, which no in_world step runs")
    return ({"path": path, "contract": CONTRACT, "label": label.strip(), "lane": raw.get("lane"),
             "machine": raw.get("machine"), "about": raw.get("about"), "hooks": rel(raw["hooks"]),
             "refs": rel(refs) if refs else None, "launch": raw["launch"], "until": until,
             "watch_minutes": _num(raw.get("watch_minutes", 30), "watch_minutes"),
             "end_wait_minutes": _num(raw.get("end_wait_minutes", 10), "end_wait_minutes"),
             "repack": repack, "preflight": preflight, "in_world": in_world, "end": end, "verdict": verdict,
             "bounds": bounds, "to_world": to_world, "pins": pins, "steam_input": raw.get("steam_input"),
             "putin": putin},
            warnings)


def spec_steps(spec):
    return (list(spec["preflight"]) + ([spec["repack"]] if spec["repack"] else [])
            + list((spec.get("to_world") or {}).values()) + list(spec["in_world"].values())
            + ([spec["end"]] if spec["end"] else []))


def repack_missing_paths(spec):
    rp = spec["repack"]
    return [p for pair in (rp["pairs"] if rp else []) for p in (pair["folder"], pair["expected"])
            if not os.path.exists(p)]


def _flag_value(args, flag):
    if flag in args and args.index(flag) + 1 < len(args):
        try:
            v = float(args[args.index(flag) + 1])
        except ValueError:
            return None
        return v if v > 0 else None
    return None


def step_bound(st, bounds):
    if st.get("bound_seconds"):
        return st["bound_seconds"]
    a = st["args"]
    if st.get("role") == "probe" and _flag_value(a, "--seconds"):
        return _flag_value(a, "--seconds") + PROBE_LOCATE_S
    for flag, mult in (("--seconds", 1.0), ("--timeout", 1.0), ("--max-s", 1.0), ("--max-minutes", 60.0)):
        if _flag_value(a, flag):
            return _flag_value(a, flag) * mult
    return bounds[st["kind"]]


def machine_note(spec):
    m, here = spec.get("machine"), os.environ.get("COMPUTERNAME")
    if m and here and m.lower() != here.lower():
        return f"the spec is for machine {m!r}, this is {here!r}: its paths may not exist here"
    return None


# =========================================================================== calling the layers

class Harness:
    """Runs layer tools with a bound, tees their stderr, parses their JSON, keeps every record."""

    def __init__(self, tools_dir=None, grace=GRACE_S, settle=UNKNOWN_SETTLE_S, quiet=False, explode_at=None):
        self.tools_dir = os.path.abspath(tools_dir or HERE)
        self.cwd = os.path.dirname(self.tools_dir)          # the repo root: the parent of tools\
        self.grace, self.settle, self.quiet = grace, settle, quiet
        self.explode_at = explode_at                         # selftest only: raise in call() at this step
        self.py_flags = []                                   # selftest only: ["-I", "-S"] for quick stand-ins
        self.env_extra = {}                                  # selftest only: the scenario for the stand-ins
        self.bounds = dict(DEFAULT_BOUNDS)
        self.hooks_doc = None
        self.run_dir = None
        self.child_sees = child_sees                         # selftest: a stand-in that answers False
        self.steps, self.notes, self.said = [], [], []
        self.live, self.threads = {}, []
        self.live_names = {}                                 # step name -> its running process
        self.await_settle = AWAIT_SETTLE_S                   # the selftest shortens it
        self.stop_wait = STOP_WAIT_S                         # ... and this
        self.launch_grace = LAUNCH_GRACE_S                   # ... and this
        self.steam_input = steam_input_state                 # plan's read-only look; the selftest stubs it
        self._lock = threading.Lock()
        self._pending = []
        self._hlog = None

    # ---- output
    def say(self, msg, loud=False):
        text = f"[{time.strftime('%H:%M:%S')}] grb_harness: {msg}"
        if loud:
            bar = "=" * 78
            text = f"{bar}\n>>> {msg}\n{bar}"
        with self._lock:
            self.said.append(msg)
            if not self.quiet:
                sys.stderr.write(text + "\n")
                sys.stderr.flush()
            if self._hlog:
                self._hlog.write(scrub(text) + "\n")
                self._hlog.flush()

    def set_run_dir(self, path):
        os.makedirs(path, exist_ok=True)
        self.run_dir = path
        self._hlog = open(os.path.join(path, "harness.log"), "w", encoding="utf-8")
        for msg in self.said:
            self._hlog.write(scrub(msg) + "\n")
        for rec, lines in self._pending:                     # calls made before the folder could exist
            rec["stderr_log"] = os.path.join(path, f"{rec['step']}.stderr.log")
            with open(rec["stderr_log"], "w", encoding="utf-8") as f:
                f.writelines(scrub(l) + "\n" for l in lines)
        self._pending = []

    def close(self):
        if self._hlog:
            self._hlog.close()
            self._hlog = None

    def sub(self, name):
        return os.path.join(self.run_dir, name)

    def have(self, tool):
        return os.path.isfile(os.path.join(self.tools_dir, tool))

    def hook_bound(self, name):
        h = ((self.hooks_doc or {}).get("hooks") or {}).get(name) or {}
        return float(h["timeout"]) if is_number(h.get("timeout")) and h["timeout"] > 0 else self.bounds["hook_run"]

    # ---- records
    def _record(self, name, tool, kind):
        rec = {"step": name, "tool": tool, "layer": LAYERS.get(tool), "kind": kind, "status": "ran",
               "argv": None, "cwd": self.cwd, "bound_s": None, "started": None, "seconds": None,
               "exit": None, "ok": False, "stopped_by_orchestrator": False, "error": None, "note": None,
               "json": None, "stderr_log": None}
        with self._lock:
            self.steps.append(rec)
        return rec

    def skip(self, st, why):
        rec = self._record(st["name"], st["tool"], st["kind"])
        rec.update(status="skipped", note=why, ok=None)
        self.notes.append(f"{st['name']} ({st['tool']}) skipped: {why}")
        self.say(f"{st['name']}: skipped, {why}")
        return rec

    def kill_tree(self, p, tree=True):
        # by PID, never by image name; with /T unless the tool is one of layer 1's watches
        cmd = ["taskkill", "/PID", str(p.pid)] + (["/T"] if tree else []) + ["/F"]
        res = {"cmd": cmd}
        try:
            if IS_WIN:
                r = subprocess.run([taskkill_exe()] + cmd[1:], capture_output=True, text=True, timeout=30,
                                   creationflags=CREATE_NO_WINDOW)
                res["exit"] = r.returncode
            else:
                p.kill()
                res["exit"] = 0
        except Exception as e:
            res["error"] = f"{type(e).__name__}: {e}"
        try:
            p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            res["still_alive"] = True
        return res

    def kill_all(self):
        with self._lock:
            names = {id(p): n for n, p in self.live_names.items()}
            live = list(self.live.values())
        for p in live:
            self.kill_tree(p, tree=names.get(id(p)) not in NO_TREE_STEPS)

    def call(self, name, tool, args, bound, kind):
        """Run one layer tool. Never raises (except the selftest's explode_at and Ctrl+C)."""
        rec = self._record(name, tool, kind)
        argv = [sys.executable] + self.py_flags + [os.path.join(self.tools_dir, tool)] + [str(a) for a in args]
        rec.update(argv=argv, bound_s=bound, started=now_iso())
        if self.explode_at == name:
            rec.update(status="exploded", error="selftest: raised before the call")
            raise RuntimeError(f"selftest explosion at {name}")
        lines, logf = [], None
        if self.run_dir:
            rec["stderr_log"] = os.path.join(self.run_dir, f"{name}.stderr.log")
            logf = open(rec["stderr_log"], "w", encoding="utf-8")
        else:
            self._pending.append((rec, lines))
        self.say(f"{name}: {tool} {' '.join(str(a) for a in args)}  (bound {fmt_num(bound)} s)")
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1", **self.env_extra)
        t0 = time.time()
        try:
            p = subprocess.Popen(argv, cwd=self.cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, env=env,
                                 creationflags=CREATE_NO_WINDOW if IS_WIN else 0)
        except OSError as e:
            rec.update(error=f"could not start: {e}", seconds=0.0)
            if logf:
                logf.close()
            return rec
        with self._lock:
            self.live[p.pid] = p
            self.live_names[name] = p
        out = []

        def read_out():
            out.append(p.stdout.read())

        def read_err():
            for raw in iter(p.stderr.readline, b""):
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                with self._lock:
                    if logf:
                        logf.write(scrub(line) + "\n")
                        logf.flush()
                    else:
                        lines.append(line)
                    if not self.quiet:
                        sys.stderr.write(f"  [{name}] {line}\n")
                        sys.stderr.flush()

        readers = [threading.Thread(target=read_out, daemon=True), threading.Thread(target=read_err, daemon=True)]
        for t in readers:
            t.start()
        try:
            try:
                p.wait(timeout=bound + self.grace)
            except subprocess.TimeoutExpired:
                tree = name not in NO_TREE_STEPS
                self.say(f"{name}: still running {fmt_num(bound + self.grace)} s in (bound {fmt_num(bound)} s "
                         f"+ {fmt_num(self.grace)} s); stopping it: taskkill /PID {p.pid}{' /T' if tree else ''} /F")
                rec["stopped_by_orchestrator"] = True
                rec["kill"] = self.kill_tree(p, tree=tree)
        except KeyboardInterrupt:
            rec["kill"] = self.kill_tree(p, tree=name not in NO_TREE_STEPS)
            rec["error"] = "interrupted (Ctrl+C); the tool was stopped by PID"
            raise
        finally:
            for t in readers:
                t.join(10)
            if any(t.is_alive() for t in readers):
                rec["note"] = "a child of the tool still holds its output pipe; what it wrote after this is lost"
            with self._lock:
                self.live.pop(p.pid, None)
                if self.live_names.get(name) is p:
                    self.live_names.pop(name, None)
                if logf:
                    logf.close()
            rec["exit"] = p.returncode
            rec["seconds"] = round(time.time() - t0, 1)
        text = (out[0] if out else b"").decode("utf-8", "replace")
        rec["json"] = last_json(text)
        if rec["json"] is None and text.strip():
            rec["stdout_tail"] = text[-2000:]
        if rec.get("stopped_early"):
            rec["error"] = f"stopped by the orchestrator: {rec['stopped_early']}"
        elif rec["stopped_by_orchestrator"]:
            rec["error"] = f"stopped by the orchestrator {fmt_num(self.grace)} s past its {fmt_num(bound)} s bound"
        elif rec["json"] is None:
            rec["error"] = f"exit {rec['exit']} and no JSON object on stdout (contract §10.1)"
        elif rec["exit"] != 0:
            rec["error"] = rec["json"].get("error") or f"exit {rec['exit']}"
        rec["ok"] = (rec["exit"] == 0 and rec["json"] is not None and not rec["stopped_by_orchestrator"]
                     and not rec.get("stopped_early"))
        self.say(f"{name}: exit {rec['exit']} in {rec['seconds']} s" + ("" if rec["ok"] else f"  NOT OK: {rec['error']}"))
        return rec

    def stop_step(self, name, why):
        """Stop the running step `name` early (taskkill by PID and tree); None if it isn't running."""
        with self._lock:
            p = self.live_names.get(name)
            rec = next((r for r in reversed(self.steps) if r["step"] == name), None)
        if p is None or p.poll() is not None:
            return None
        if rec is not None:
            rec["stopped_early"] = why
        tree = name not in NO_TREE_STEPS
        self.say(f"{name}: stopping it early ({why}): taskkill /PID {p.pid}{' /T' if tree else ''} /F")
        k = self.kill_tree(p, tree=tree)
        if rec is not None:
            rec["kill"] = k
        return k

    def run_step(self, st, pid, granted, extra=()):
        extra = list(extra) + (["--pid", str(pid)] if pid is not None else []) + ["--run-dir", self.sub(st["name"])]
        if st["granted"]:
            extra += ["--granted", granted]
        return self.call(st["name"], st["tool"], st["args"] + extra, step_bound(st, self.bounds), st["kind"])


def summary(r):
    return {k: r.get(k) for k in ("step", "tool", "layer", "status", "exit", "ok", "seconds", "bound_s",
                                  "stopped_by_orchestrator", "error", "note")}


def base_result(cmd, granted=None):
    return {"tool": TOOL, "cmd": cmd, "contract": CONTRACT, "ok": False, "error": None, "pid": None,
            "run_dir": None, "granted": granted}


# =========================================================================== the verdict

def step_json(steps, source):
    """(json, why-not) of the first in_world step of `source` that finished clean."""
    why = f"no in_world step runs {source}"
    for r in steps:
        if r.get("kind") != "in_world" or r["tool"] != source:
            continue
        if r["status"] != "ran":
            why = f"{source} was skipped ({r.get('note')})"
        elif not r["ok"]:
            why = f"{source} did not finish clean ({r.get('error')})"
        else:
            return r["json"], None
    return None, why


def reading(steps, source, path):
    """(value, why-not) from the first in_world step of `source` that finished clean."""
    j, why = step_json(steps, source)
    if j is None:
        return None, why
    v = dig(j, path)
    if v is not None:
        return v, None
    parent = dig(j, path.rsplit(".", 1)[0]) if "." in path else None
    if isinstance(parent, dict) and isinstance(parent.get("why"), str) and parent["why"]:
        # null on purpose, and the tool says why (kilt-motion without --baseline: metric.verdict null)
        return None, f"{source} gives no {path}: {parent['why']}"
    return None, f"{source}'s JSON has no {path}"


def _quantile(sorted_vals, q):
    """Linear interpolation between the closest ranks (numpy's default)."""
    if not sorted_vals:
        return None
    pos = q * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo)


def _r4(v):
    return None if v is None else round(v, 4)


SAMPLE_COLUMNS = ("t_s", "hem_z_m", "waist_z_m")


def load_samples(path):
    """(rows, column indices for t_s/hem_z_m/waist_z_m, why-not) from layer 3's samples file:
    {"samples": [[t_s, hem_z_m, waist_z_m], ...], "sample_columns": [...]}. "rows" for "samples" and
    a bare list are accepted too; without sample_columns the order is the one above."""
    try:
        size = os.path.getsize(path)
        if size > SAMPLES_MAX_BYTES:
            return None, None, f"the samples file {path} is {size >> 20} MB, over {SAMPLES_MAX_BYTES >> 20} MB; not read"
        with open(path, encoding="utf-8-sig") as f:
            doc = json.load(f)
    except OSError as e:
        return None, None, f"the samples file could not be read ({e})"
    except ValueError as e:
        return None, None, f"the samples file is not JSON ({e})"
    if isinstance(doc, list):
        return doc, (0, 1, 2), None
    rows = next((doc[k] for k in ("samples", "rows") if isinstance(doc, dict) and isinstance(doc.get(k), list)), None)
    if rows is None:
        return None, None, f"the samples file {path} has no \"samples\" list"
    cols = doc.get("sample_columns")
    if cols is None:
        return rows, (0, 1, 2), None
    if not isinstance(cols, list) or not all(c in cols for c in SAMPLE_COLUMNS):
        return None, None, f"the samples file's sample_columns {cols!r} lack one of {', '.join(SAMPLE_COLUMNS)}"
    return rows, tuple(cols.index(c) for c in SAMPLE_COLUMNS), None


def standing_stats(rows, t0, rest, phases, names, skip, sign=1, idx=(0, 1, 2)):
    """Ratios sign * (waist_z - hem_z) / rest for the valid samples inside the named phases, each
    phase's first `skip` seconds left out. `idx` picks t_s, hem_z_m and waist_z_m out of a row; a row
    with a null there (layer 3 writes [t_s, null, null] when its rigid check fails) is invalid.
    Medians and percentiles only: a single-frame spike (about 1 in 800) must not decide anything."""
    wins = []
    for p in phases:
        if not isinstance(p, dict) or p.get("name") not in names:
            continue
        s, e = p.get("start_epoch"), p.get("end_epoch")
        if is_number(s) and is_number(e) and s + skip <= e:
            wins.append((p["name"], s + skip, e))
    per = [[] for _ in wins]
    vals, invalid = [], 0
    it, ih, iw = idx
    for row in rows:
        if (not isinstance(row, (list, tuple)) or len(row) <= max(idx)
                or not all(is_number(row[i]) and math.isfinite(row[i]) for i in idx)):
            invalid += 1
            continue
        ep = t0 + row[it]
        for i, (_, a, b) in enumerate(wins):
            if a <= ep <= b:
                r = sign * (row[iw] - row[ih]) / rest
                vals.append(r)
                per[i].append(r)
                break
    vals.sort()
    return {"n": len(vals), "median": _r4(_quantile(vals, 0.5)), "p10": _r4(_quantile(vals, 0.1)),
            "p90": _r4(_quantile(vals, 0.9)), "phases_used": [w[0] for w, v in zip(wins, per) if v],
            "per_phase": [{"name": w[0], "n": len(v), "median": _r4(_quantile(sorted(v), 0.5))} for w, v in zip(wins, per)],
            "phases_found": len(wins), "rows": len(rows), "rows_invalid": invalid, "skip_first_s": skip}


def step_record(steps, source):
    """The first in_world record of `source`, ran or skipped; None when no in_world step runs it."""
    return next((r for r in steps if r.get("kind") == "in_world" and r["tool"] == source), None)


def derive_standing(vb, steps):
    """None without a segments block. Otherwise {"case", "use", "standing", "why_not", "detail",
    "forced", "drive_aborted"}; `use` says what decides, `forced` is the verdict of an unjudged run:
      probe-missing  the probe absent or failed: use whole-run, whose reading fails too, so the
                     cross-check (camera only) or "loaded, needs eyes" decides, as without segments
      no-drive       the drive absent or skipped: the maintainer moved the operator, and the
                     whole-run median decides
      no-phases      the drive ran (any exit) but reached no phases: unjudged, "unclear"
      untimed        the drive has phases but the probe's samples can't be placed in them (a null
                     samples_t0_epoch or samples_file, ...): unjudged, "unclear"; no fallback
      too-few        under min_samples standing samples: unjudged, "unclear (too few standing
                     samples[; drive aborted])"; no fallback
      standing       the standing median over the phases the drive reached decides. Since layer
                     2's d4c547b its JSON carries the phases it reached even on an abort, so an
                     aborted drive is judged too (drive_aborted: true)."""
    seg = (vb or {}).get("segments")
    if not seg:
        return None
    src, dsrc = vb["source"], seg["from"]
    out = {"case": None, "use": "whole-run", "standing": None, "why_not": None, "detail": None,
           "forced": None, "drive_aborted": None}
    pj, why = step_json(steps, src)
    if pj is None:
        out.update(case="probe-missing", why_not=f"the probe is missing: {why}")
        return out
    drec = step_record(steps, dsrc)
    if drec is None or drec["status"] != "ran":
        out.update(case="no-drive", why_not="no drive: the maintainer moved the operator",
                   detail=f"{dsrc} was skipped ({drec.get('note')})" if drec else f"no in_world step runs {dsrc}")
        return out
    aborted = drec.get("exit") != 0 or bool(drec.get("stopped_by_orchestrator"))
    out.update(use="unjudged", forced="unclear", drive_aborted=aborted)
    if aborted:
        out["detail"] = (f"drive aborted ({dsrc} exit {drec.get('exit')}"
                         + (f": {drec['error']}" if drec.get("error") else "") + ")")
    dj = drec.get("json") if isinstance(drec.get("json"), dict) else {}
    phases = dj.get("phases")
    if not isinstance(phases, list) or not phases:
        out.update(case="no-phases", why_not="drive ran but reached no phases (abort before motion?)")
        return out

    def absent(key):                          # layer 3 always writes these keys; null = a failed locate
        return f"no {key} in {src}'s JSON" + (" (null: a failed locate?)" if key in pj else "")

    t0, sf = pj.get("samples_t0_epoch"), pj.get("samples_file")
    rb = pj.get("rest") if isinstance(pj.get("rest"), dict) else {}
    rest, sign = rb.get("hem_drop_m"), rb.get("sign", 1)
    bad = rows = idx = None
    if not is_number(t0):
        bad = absent("samples_t0_epoch")
    elif not is_number(rest) or rest <= 0:
        bad = f"no rest.hem_drop_m in {src}'s JSON"
    elif sign not in (1, -1) or isinstance(sign, bool):
        bad = f"rest.sign in {src}'s JSON is {sign!r}, not +1 or -1"
    elif not isinstance(sf, str) or not sf:
        bad = absent("samples_file")
    else:
        rows, idx, bad = load_samples(sf)
    if bad:
        out.update(case="untimed", why_not=f"{bad}; the probe's samples can't be placed in the drive's phases, "
                                           f"so the run is unjudged")
        return out
    st = out["standing"] = standing_stats(rows, t0, rest, phases, seg["phases"], seg["skip_first_s"], int(sign), idx)
    st.update(samples_file=sf, drive_aborted=aborted,
              phases_reached=[p.get("name") for p in phases if isinstance(p, dict)],
              rest={"hem_drop_m": rest, "sign": int(sign), "sign_given": "sign" in rb,
                    "axis": rb.get("axis"), "ratio": rb.get("ratio")})
    if st["n"] < seg["min_samples"]:
        none = f"; the drive reached none of {', '.join(seg['phases'])}" if st["phases_found"] == 0 else ""
        out.update(case="too-few", why_not=f"too few standing samples: {st['n']} < min_samples {seg['min_samples']}{none}",
                   forced="unclear (too few standing samples" + ("; drive aborted)" if aborted else ")"))
        return out
    out.update(case="standing", use="standing", forced=None)
    return out


def decide_verdict(spec, ctx, steps):
    vb = spec.get("verdict") or {}
    prim = cross = None
    forced = None
    derived = derive_standing(vb, steps) if vb else None
    if vb:
        whole, wwhy = reading(steps, vb["source"], vb["path"])
        case = derived["case"] if derived else None
        prim = {"source": vb["source"], "path": vb["path"], "basis": "whole-run", "case": case,
                "value": whole, "says": None, "why": wwhy}
        label = f"{vb['path']} = {fmt_num(whole)}" if is_number(whole) else None
        if case == "standing":
            st = derived["standing"]
            prim.update(path="derived.standing.median", basis="standing", value=st["median"], why=None)
            label = (f"standing median {fmt_num(st['median'])} (n {st['n']}, p10 {fmt_num(st['p10'])}, "
                     f"p90 {fmt_num(st['p90'])}; {', '.join(st['phases_used'])}, first {fmt_num(st['skip_first_s'])} s "
                     f"of each skipped" + (f"; {derived['detail']}, over the phases it reached" if derived["drive_aborted"] else "")
                     + ")")
        elif derived and derived["use"] == "unjudged":
            forced, label = derived["forced"], None
            prim.update(basis="unjudged", why="; ".join(x for x in (derived["why_not"], derived["detail"]) if x)
                        + f"; the whole-run median {fmt_num(whole) if is_number(whole) else '(none)'} is reported, not used")
        elif case == "no-drive" and label:
            label = f"{derived['why_not']}; whole-run median {fmt_num(whole)}"
        val = prim["value"]
        if label and is_number(val):
            prim["says"], prim["why"] = vb["else"], f"{label}: no rule matched"
            for rule in vb["rules"]:
                op = next(o for o in RULE_OPS if o in rule)
                if RULE_OPS[op](val, rule[op]):
                    prim["says"], prim["why"] = rule["say"], f"{label} ({op} {fmt_num(rule[op])})"
                    break
        elif not forced and val is not None:
            prim["why"] = f"{vb['path']} is not a number ({val!r})"
        if case == "no-drive":
            prim["why"] = (prim["why"] or derived["why_not"]) + f"; {derived['detail']}"
        cc = vb.get("cross_check")
        if cc:
            val, why = reading(steps, cc["source"], cc["path"])
            usable = isinstance(val, str) and val not in NEVER_USED
            mapped = cc["map"].get(val) if usable else None
            cross = {"source": cc["source"], "path": cc["path"], "value": val, "mapped": mapped,
                     "why": f"no cross-check ({why})" if val is None else (None if mapped else f"{val!r}: shown, never used")}
    out = {"verdict": "not-run", "why": None, "primary": prim, "cross_check": cross, "derived": derived}
    lo, eo = ctx.get("launch_outcome"), ctx.get("exit_outcome")
    if lo in ("hang", "crash"):
        out.update(verdict=lo, why=f"layer 1's launch watch: {lo} (the outcome comes first)")
        return out
    if not ctx.get("world"):
        out["why"] = f"the game never reached the {spec.get('until', 'world')} ({ctx.get('outcome')})"
        return out
    if ctx.get("outcome") == "prepare-failed":
        out["why"] = f"no known start, so no probe and no drive ({ctx.get('error')})"
        return out
    p = prim["says"] if prim else None
    m = cross["mapped"] if cross else None
    cc_txt = f"{cross['source']} {cross['path']} = {cross['value']!r}" if cross else None
    if forced:                            # an unjudged run: the camera is shown, never promoted
        out.update(verdict=forced, why=prim["why"] + (f"; {cc_txt} -> {m}, shown, not used" if m is not None else ""))
    elif p is not None:
        if m is not None and m != p:
            out.update(verdict=f"{p} (cross-check disagrees: {m})", why=f"{prim['why']}; but {cc_txt} -> {m}")
        else:
            out.update(verdict=p, why=prim["why"] + (f"; {cc_txt} agrees" if m is not None else ""))
    elif m is not None:
        out.update(verdict=f"{m} (camera only)",
                   why=f"no primary value ({prim['why'] if prim else 'no verdict block'}); {cc_txt} -> {m}")
    elif eo in ("hang", "crash"):
        out.update(verdict=eo, why=f"no reading, and the game {'hung' if eo == 'hang' else 'crashed'} at the end")
    else:
        out.update(verdict="loaded, needs eyes",
                   why=(prim["why"] if prim else "the run spec has no verdict block") or "no reading")
    if eo in ("hang", "crash") and (forced or p is not None or m is not None):
        out["why"] += f"; then the game {'hung' if eo == 'hang' else 'crashed'} at the end (exit_outcome)"
    return out


# =========================================================================== the sequence

def ask_maintainer_to_quit(H, spec, why):
    H.say(f"MAINTAINER: please quit GRB now (to the desktop). {why}. The harness waits up to "
          f"{fmt_num(spec['end_wait_minutes'])} min for the game to exit, then takes the test out.", loud=True)


def middle(H, spec, G, ctx):
    """Steps 2-5. Fills ctx; never runs the take-out itself."""
    hooks = spec["hooks"]
    if spec["putin"]:
        r = H.call("putin", LW, ["hook", "run", hooks, "putin", "--granted", G, "--run-dir", H.sub("putin")],
                   H.hook_bound("putin"), "putin")
        if not r["ok"]:
            ctx.update(outcome="putin-failed", error=f"the put-in failed ({r['error']}); the game was never launched")
            return
        r = H.call("check-launch", LW, ["check", hooks, "launch", "--run-dir", H.sub("check-launch")],
                   H.bounds["check"], "putin")
        if not r["ok"]:
            ctx.update(outcome="launch-check-failed",
                       error=f"check launch failed ({r['error']}); the game was never launched")
            return
    if spec["to_world"]:
        if to_world_unattended(H, spec, G, ctx):
            if ctx["world"]:
                in_world(H, spec, G, ctx)
            end_and_wait(H, spec, G, ctx)
        return
    # ---- 3: launch and watch
    args = ["watch", "--label", spec["label"], "--launch", spec["launch"], "--until", spec["until"],
            "--granted", G, "--kill-on-hang", "--takeout-after", "never",
            "--max-minutes", fmt_num(spec["watch_minutes"]), "--run-dir", H.sub("watch")]
    if spec["refs"]:
        args += ["--refs", spec["refs"]]
    ctx["unknown"] = True
    r = H.call("watch", LW, args, spec["watch_minutes"] * 60, "watch")
    j = r["json"] or {}
    wo = j.get("outcome") if (r["json"] is not None and not r["stopped_by_orchestrator"]
                              and r["exit"] not in (2, 4)) else None
    ctx["pid"] = j.get("pid") if is_number(j.get("pid")) else None
    if wo is None:
        ctx.update(outcome="watch-error", error=f"the launch watch gave no usable result ({r['error']})")
        return
    ctx.update(unknown=False, launch_outcome=wo)
    if r["exit"] == 5:
        ctx.update(outcome="watch-refused", error=f"the launch watch refused ({r['error']})")
        return
    alive = ctx["alive"] = watch_alive(H, j, wo)
    if alive and not ctx["pid"]:
        ctx.update(outcome="watch-error", error="the launch watch says the game is alive but names no pid")
        return
    if wo == "reached" and alive:
        ctx["world"] = True
        in_world(H, spec, G, ctx)
    elif wo == "reached":
        ctx.update(outcome="gone-after-world", error="the launch watch reached the world, but the game is not alive")
        return
    elif alive:                           # a timeout short of the world, or a hang the kill didn't end
        ctx["outcome"] = wo if wo in ("hang", "crash") else "not-in-world"
        H.notes.append(f"the launch watch ended ({wo}, phase {j.get('phase')}) with the game alive: "
                       f"no in-world tools, straight to the end")
    else:                                 # hang (killed), crash, exited, exited-before-game, no-process, timeout
        ctx.update(outcome=wo, error=f"the launch watch: {wo}" + (f" ({j.get('hang_rule')})" if j.get("hang_rule") else ""))
        return
    end_and_wait(H, spec, G, ctx)


def launch_watch_args(spec, G, H):
    args = ["watch", "--label", spec["label"], "--launch", spec["launch"], "--until", spec["until"],
            "--granted", G, "--kill-on-hang", "--takeout-after", "never",
            "--max-minutes", fmt_num(spec["watch_minutes"]), "--run-dir", H.sub("watch")]
    if spec["refs"]:
        args += ["--refs", spec["refs"]]
    return args


def wait_for_line(H, name, mark, max_s, thread):
    """Seconds until step `name`'s stderr log shows `mark`; None if its thread ended or max_s passed."""
    path = os.path.join(H.run_dir, f"{name}.stderr.log") if H.run_dir else None
    t0 = time.time()
    while time.time() - t0 < max_s:
        if path and os.path.exists(path):
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    if mark in f.read():
                        return round(time.time() - t0, 1)
            except OSError:
                pass
        if not thread.is_alive():
            return None
        time.sleep(0.1)
    return None


def to_world_unattended(H, spec, G, ctx):
    """Step 3 on the unattended route (to_world; the maintainer's §8 answer: the harness owns the
    machine). Layer 2's await-game listens first; layer 1 launches and guards the launch with its hang
    rules; once await-game hands over GRB's pid, layer 2's path takes GRB from the title to the world,
    and its screen classifier decides that the world is up. Then layer 1's watch is ended by its stop
    file, never by a kill of the game. A hang or crash layer 1 saw still comes first.
    True: go on (the in-world steps if ctx['world'], then the end step). False: no game to quit or
    no pid to quit it by: straight to the take-out gate, whose probe decides (after a settle when
    nothing proved the game gone: ctx['unknown'])."""
    tw = spec["to_world"]
    aw, path = tw["await"], tw["path"]
    info = {"await": None, "await_ready_line_s": None, "launched_after_s": None, "path": None, "watch": None,
            "watch_stopped": False, "abort": None}
    ctx["to_world"] = info
    box, t0 = {}, time.time()

    def bg(key, fn, *args):
        box[key] = fn(*args)

    def await_info():
        ra = box.get("await") or {}
        aj = ra.get("json") or {}
        info["await"] = {"ok": bool(ra.get("ok")), "abort_kind": aj.get("abort_kind"), "pid": aj.get("pid"),
                         "seconds": ra.get("seconds"), "stopped_early": ra.get("stopped_early")}
        if aj.get("abort_kind"):                          # a stop of ours is not layer 2's abort
            info["abort"] = {"step": "await", "kind": aj["abort_kind"]}
        return ra, aj

    def watch_gave_up():
        """The launch watch ended, and with no game to drive: a refusal, no game alive, or a hang or
        crash it saw (even one whose kill failed: that game is not driven)."""
        if wt is None or wt.is_alive():
            return False
        wr = box.get("watch") or {}
        wj = wr.get("json") or {}
        return wr.get("exit") == 5 or wj.get("alive") is not True or wj.get("outcome") in ("hang", "crash")

    wt = None
    # ---- 1: await-game first: it leaves out every window already open when it starts
    at = threading.Thread(target=bg, args=("await", H.run_step, aw, None, G), daemon=True)
    H.threads.append(at)
    at.start()
    info["await_ready_line_s"] = wait_for_line(H, aw["name"], AWAIT_READY_MARK, AWAIT_LEAD_MAX_S, at)
    if info["await_ready_line_s"] is not None:
        time.sleep(H.await_settle)                        # its snapshot of the windows already open
    if not at.is_alive():                                 # it ended before the launch: launch nothing
        at.join()
        ra, _aj = await_info()
        ctx.update(outcome="await-failed", error=f"await-game ended before the launch ({ra.get('error')}); "
                                                 f"nothing was launched")
        return False
    if info["await_ready_line_s"] is None:
        H.notes.append(f"await-game's ready line ({AWAIT_READY_MARK!r}) didn't show within "
                       f"{fmt_num(AWAIT_LEAD_MAX_S)} s; the launch went ahead anyway")
    # ---- 2: layer 1 launches and guards the launch, in the background, until its stop file
    stop = os.path.join(H.run_dir, "watch.STOP")
    ctx["unknown"] = True
    info["launched_after_s"] = round(time.time() - t0, 1)
    wt = threading.Thread(target=bg, args=("watch", H.call, "watch", LW,
                                           launch_watch_args(spec, G, H) + ["--stop-file", stop],
                                           spec["watch_minutes"] * 60, "watch"), daemon=True)
    H.threads.append(wt)
    wt.start()
    ctx["watch_thread"] = (wt, stop)                      # cmd_run's own cleanup ends it on an error
    # ---- 3: await-game hands over GRB's main window; a launch watch that gives up first stops it
    while at.is_alive():
        if watch_gave_up():
            H.stop_step(aw["name"], "the launch watch ended with no game to drive")
            break
        at.join(0.25)
    at.join(30)
    ra, aj = await_info()
    if ra.get("ok") and is_number(aj.get("pid")) and aj["pid"] > 0:
        ctx["pid"] = int(aj["pid"])
        if watch_gave_up():
            H.notes.append("the launch watch ended with no game to drive before the path could start; no path")
        else:
            # ---- 4: the path, title to world; layer 2's classifier is the authority for the world
            rp = H.run_step(path, ctx["pid"], G)
            pj = rp.get("json") or {}
            info["path"] = {"ok": rp["ok"], "abort_kind": pj.get("abort_kind"), "seconds": rp.get("seconds"),
                            "background": "--background" in path["args"]}
            psteps = [x for x in (pj.get("steps") if isinstance(pj.get("steps"), list) else []) if isinstance(x, dict)]
            for key in ("blip_aborted", "not_ready"):      # layer 2's per-step tallies (a touch mid-blip; a busy screen)
                info["path"][key] = sum(int(x.get(key) or 0) for x in psteps if is_number(x.get(key)))
            if rp["ok"]:
                ctx["world"] = True
            else:
                if pj.get("abort_kind"):
                    info["abort"] = {"step": "path", "kind": pj["abort_kind"]}
                ctx.update(outcome="path-failed",
                           error=f"layer 2's path to the world stopped ({pj.get('abort_kind') or rp.get('error')})")
    elif not ra.get("stopped_early"):
        ctx.update(outcome="await-failed", error=f"await-game: {aj.get('abort_kind') or ra.get('error') or 'no pid'}")
        # no pid from await-game: a launch may still be in flight (Ubisoft Connect holding it, Steam's
        # first GRB.exe already gone). Let layer 1's watch reach its own verdict first (its launch
        # timeout and hand-off grace); only a watch still following a game after that is stopped
        t_end = time.time() + H.launch_grace
        while wt.is_alive() and time.time() < t_end:
            wt.join(0.5)
    # ---- 5: end the launch watch: its stop file, a bounded wait, then by PID alone (layer 1's
    # watch is never killed with /T: with Steam not yet running, GRB could sit in its tree)
    stop_watch(H, wt, stop, info)
    rw = box.get("watch") or {}
    j = rw.get("json") or {}
    wo = j.get("outcome") if (rw.get("json") is not None and not rw.get("stopped_by_orchestrator")
                              and not rw.get("stopped_early") and rw.get("exit") not in (2, 4)) else None
    info["watch"] = {"outcome": wo, "phase": j.get("phase"), "world_signal": j.get("world_signal"),
                     "hang_rule": j.get("hang_rule"), "alive": j.get("alive"), "exit": rw.get("exit")}
    ctx["launch_outcome"] = wo
    if not ctx["pid"] and is_number(j.get("pid")) and j["pid"] > 0:
        ctx["pid"] = int(j["pid"])                       # for the end step, when await-game named none
    if rw.get("exit") == 5:
        ctx.update(world=False, outcome="watch-refused", error=f"the launch watch refused ({rw.get('error')})")
        ctx["unknown"] = False                           # it refused before launching anything
        return False
    alive = watch_alive(H, j, wo) if wo is not None else None
    if wo is None:
        H.notes.append(f"the launch watch gave no usable result ({rw.get('error')}); layer 2's steps decide")
    # our own stop proves nothing about a game that hasn't shown yet: only a verdict the watch reached
    # by itself, or a game it still follows, lets the gate skip its settle
    ctx["unknown"] = wo is None or (wo == "stopped" and alive is not True)
    ctx["alive"] = alive
    if wo in ("hang", "crash"):
        ctx.update(world=False, outcome=wo,
                   error=f"the launch watch: {wo}" + (f" ({j.get('hang_rule')})" if j.get("hang_rule") else ""))
        return bool(alive and ctx["pid"])                # a hang the kill didn't end: the end step quits it
    if alive is False:
        if ctx["world"]:
            H.notes.append(f"layer 2's path reached the world, but the launch watch ended {wo} with no game alive")
        ctx["world"] = False
        if not ctx.get("outcome"):
            ctx.update(outcome="game-gone" if wo == "stopped" else wo,
                       error=f"the launch watch: {wo}, no game alive")
        else:                                            # layer 2's stop stays the outcome; layer 1's verdict is a note
            H.notes.append(f"layer 1's launch watch ended {wo} with no game alive")
        return False
    if ctx["world"] and wo is not None and PHASE_RANK_WORLD.get(j.get("phase")) is None:
        H.notes.append(f"layer 2's path reached the world; layer 1's watch was at {j.get('phase')} when it was stopped")
    return ctx["pid"] is not None


def stop_watch(H, wt, stop, info=None):
    """End the background launch watch: its stop file, a bounded wait, then its PID alone."""
    if wt is None or not wt.is_alive():
        return
    try:
        with open(stop, "w", encoding="utf-8") as f:
            f.write("the orchestrator: the launch watch's part is done\n")
    except OSError as e:
        H.notes.append(f"the stop file could not be written ({e}); stopping the launch watch by PID")
    if info is not None:
        info["watch_stopped"] = True
    t_end = time.time() + H.stop_wait
    while wt.is_alive() and time.time() < t_end:
        wt.join(0.5)
    if wt.is_alive():
        H.notes.append(f"the launch watch didn't end within {fmt_num(H.stop_wait)} s of its stop file; "
                       f"stopped by its PID (never /T)")
        H.stop_step("watch", "it didn't honour its stop file")
        wt.join(30)

def watch_alive(H, j, outcome):
    """Layer 1's own `alive`; a pid alone is no proof (after a hand-off it can name an exited process)."""
    if isinstance(j.get("alive"), bool):
        return j["alive"]
    H.notes.append(f"the watch JSON has no 'alive' (outcome {outcome}); taken as alive unless the outcome says it ended")
    return outcome in ("reached", "timeout")


PHASE_RANK_WORLD = {"world?": 6, "world": 6}       # layer 1's phases at the world


def in_world(H, spec, G, ctx):
    """Step 4: the probe first; the drive after the probe's ready file (or its timeout, or its exit)."""
    iw = {}
    for role, st in spec["in_world"].items():
        if H.have(st["tool"]):
            iw[role] = st
        else:
            H.skip(st, "tool not on this branch")
    prep, probe, drive = iw.get("prepare"), iw.get("probe"), iw.get("drive")
    info = {"prepare": None, "probe": probe["name"] if probe else None, "drive": drive["name"] if drive else None,
            "ready_file": None, "probe_ready": None, "probe_not_ready": False, "probe_exited_before_ready": False,
            "ready_after_s": None, "drive_started_after_s": None, "cues": [],
            "ready_timeout_s": probe["ready_timeout"] if probe and probe["ready_file"] else None}
    ctx["in_world"] = info
    H.threads = []
    if prep:
        # a known start (layer 2): in the world, HUD, light, the pad acting, camera behind, standing.
        # Without it nothing is driven or measured: straight to the end step (a human touch, real_input,
        # included)
        rp = H.run_step(prep, ctx["pid"], G)
        pj = rp.get("json") or {}
        info["prepare"] = {"ok": rp["ok"], "abort_kind": pj.get("abort_kind"), "seconds": rp.get("seconds"),
                           "items": pj.get("prepare")}
        if not rp["ok"]:
            ctx.update(outcome="prepare-failed",
                       error=f"prepare stopped ({pj.get('abort_kind') or rp.get('error')}): no known start")
            if ctx.get("to_world") is not None:
                ctx["to_world"]["abort"] = ctx["to_world"]["abort"] or {"step": "prepare", "kind": pj.get("abort_kind")}
            ctx["prepare_abort"] = {"step": "prepare", "kind": pj.get("abort_kind")}
            for st in (probe, drive):
                if st:
                    H.skip(st, "prepare failed: no known start")
            return
    t0 = time.time()

    def cue(text):
        info["cues"].append({"at_s": round(time.time() - t0, 1), "text": text})
        H.say(f"MAINTAINER: {text}", loud=True)

    if probe and probe.get("cue_before"):
        cue(probe["cue_before"])
    if probe:
        extra = []
        if probe["ready_file"]:
            info["ready_file"] = os.path.join(H.sub(probe["name"]), "ready")
            extra = ["--ready-file", info["ready_file"]]
        pt = threading.Thread(target=H.run_step, args=(probe, ctx["pid"], G, extra), daemon=True)
        H.threads.append(pt)
        pt.start()
        if info["ready_file"] and drive:
            deadline = t0 + probe["ready_timeout"]
            while True:
                if os.path.exists(info["ready_file"]):
                    info.update(probe_ready=True, ready_after_s=round(time.time() - t0, 1))
                    break
                if not pt.is_alive():
                    info.update(probe_ready=False, probe_exited_before_ready=True)
                    H.notes.append(f"the probe exited before its ready file, after {time.time() - t0:.1f} s; "
                                   f"the drive starts anyway")
                    break
                if time.time() >= deadline:
                    info.update(probe_ready=False, probe_not_ready=True)
                    H.notes.append(f"probe_not_ready: no ready file within {fmt_num(probe['ready_timeout'])} s; "
                                   f"the drive starts anyway")
                    break
                time.sleep(0.1)
    if drive:
        if "--take-focus" not in drive["args"]:
            H.say(FOCUS_LINE, loud=True)
        info["drive_started_after_s"] = round(time.time() - t0, 1)
        dt = threading.Thread(target=H.run_step, args=(drive, ctx["pid"], G), daemon=True)
        H.threads.append(dt)
        dt.start()
    for t in H.threads:
        while t.is_alive():
            t.join(0.5)                   # a short join keeps Ctrl+C deliverable
    if probe and probe.get("cue_after"):
        cue(probe["cue_after"])


def end_and_wait(H, spec, G, ctx):
    end = spec["end"]
    why = None
    if not end:
        why = "The run spec has no end step"
    elif not H.have(end["tool"]):
        H.skip(end, "tool not on this branch")
        why = f"The quit script's tool ({end['tool']}) is not on this branch"
    else:
        r = H.run_step(end, ctx["pid"], G)
        if r["ok"]:
            ctx["quit_by"] = "script"     # layer 2's quit: exit 0 means the game exited; the gate's probe confirms
            ctx["alive"] = False
            if ctx["world"] and not ctx.get("outcome"):
                ctx["outcome"] = "completed"
            return
        why = f"The quit script did not end the game ({r['error']})"
    ask_maintainer_to_quit(H, spec, why)
    ctx["quit_by"] = "maintainer"
    m = spec["end_wait_minutes"]
    # --stall 600: the maintainer may sit in a static pause menu while asked to quit, and the default
    # frozen rule (120 s) would kill that as a hang; not-responding still covers a real hang here
    r = H.call("watch-exit", LW, ["watch", "--label", spec["label"] + "-exit", "--pid", str(ctx["pid"]),
                                  "--until", "exit", "--kill-on-hang", "--granted", G, "--max-minutes", fmt_num(m),
                                  "--takeout-after", "never", "--stall", fmt_num(EXIT_STALL_S),
                                  "--run-dir", H.sub("watch-exit")], m * 60, "watch")
    j = r["json"] or {}
    eo = j.get("outcome") if (r["json"] is not None and not r["stopped_by_orchestrator"]
                              and r["exit"] not in (2, 4)) else None
    ctx["exit_outcome"] = eo
    ctx["alive"] = watch_alive(H, j, eo) if eo is not None else None    # unknown: the gate's probe decides
    if ctx["alive"]:
        ctx["still_in"] = True
        ctx["error"] = (f"the game was still running after {fmt_num(m)} min" if eo == "timeout"
                        else f"the exit watch ended ({eo}) with the game still alive")
    elif eo is None:
        ctx.update(outcome="watch-error", error=f"the exit watch gave no usable result ({r['error']})")
    elif eo == "no-process":
        r["benign"] = "the game had already exited when the exit watch looked"
        if ctx["world"] and not ctx.get("outcome"):
            ctx["outcome"] = "completed"
    elif eo in ("hang", "crash"):
        ctx.update(outcome=eo, error=f"the exit watch: {eo}" + (f" ({j.get('hang_rule')})" if j.get("hang_rule") else ""))
    elif ctx["world"] and not ctx.get("outcome"):
        ctx["outcome"] = "completed"


def gate_and_takeout(H, spec, G, ctx, res):
    """Step 6: the take-out runs only when probe shows no GRB alive; then the end checks."""
    if ctx.get("unknown") and H.settle > 0:
        H.say(f"the launch watch ended without a usable result: waiting {fmt_num(H.settle)} s so a launch "
              f"in flight shows itself before the probe")
        t_end = time.time() + H.settle
        while time.time() < t_end:
            time.sleep(min(1.0, max(0.0, t_end - time.time())))
    r = H.call("probe-gate", LW, ["probe"], H.bounds["probe"], "takeout")
    grb = ((r["json"] or {}).get("running") or {}).get("grb") if r["ok"] else None
    if not spec["putin"]:
        # a vanilla run: nothing was put in, so nothing comes out; the end checks still show the install
        # is as it started, once the game is gone (they hash the forges)
        if ctx.get("alive") is True or not isinstance(grb, list) or grb:
            ctx["still_in"] = True
            ctx["error"] = "the game is still running (or probe could not confirm it closed): end checks not run"
            H.notes.append(ctx["error"])
            return
        c = H.call("check-end", LW, ["check", spec["hooks"], "end", "--run-dir", H.sub("check-end")],
                   H.bounds["check"], "takeout")
        res["takeout"] = {"ran": False, "ok": None, "end_checks_ok": c["ok"]}
        return
    if ctx.get("alive") is True or not isinstance(grb, list) or grb:      # both must say the game is gone
        ctx["still_in"] = True
        why = (f"GRB is alive (pid {grb})" if isinstance(grb, list) and grb else
               "layer 1's last watch says the game is alive" if ctx.get("alive") is True else
               f"probe could not confirm that GRB is closed ({r['error']})")
        ctx["error"] = f"take-out not run: {why}"
        H.notes.append(f"take-out NOT run: {why}")
        H.say(f"TAKE-OUT NOT RUN: {why}. The test is still in the install. The hub takes over: quit the game, "
              f"then run the take-out by hand.", loud=True)
        return
    t = H.call("takeout", LW, ["hook", "run", spec["hooks"], "takeout", "--granted", G, "--run-dir", H.sub("takeout")],
               H.hook_bound("takeout"), "takeout")
    c = H.call("check-end", LW, ["check", spec["hooks"], "end", "--run-dir", H.sub("check-end")],
               H.bounds["check"], "takeout")
    res["takeout"] = {"ran": True, "ok": t["ok"], "end_checks_ok": c["ok"]}
    if not (t["ok"] and c["ok"]):
        H.say("the take-out or the end checks FAILED: the install may not be back to its start state. Read "
              "takeout.stderr.log and check-end's JSON in report.json before anything else runs.", loud=True)


def cmd_run(spec_path, granted, run_root=None, H=None):
    t0 = time.time()
    H = H or Harness()
    res = base_result("run", granted or None)
    res.update({"label": None, "spec": os.path.abspath(spec_path), "outcome": None, "verdict": "not-run",
                "verdict_why": None, "probe_value": None, "verdict_primary": None, "verdict_cross_check": None,
                "derived": None,
                "watch_outcome": None, "exit_outcome": None, "quit_by": None, "staged": None,
                "in_world": None, "probe_not_ready": False, "putin_ran": False, "run_dir_visible": None,
                "to_world": None, "abort": None, "steam_input": None, "tool_pins": None,
                "takeout": {"ran": False, "ok": None, "end_checks_ok": None}, "install": "untouched",
                "steps": [], "notes": H.notes, "report": None, "started": now_iso(), "seconds": None})
    if LAYER1_IMPORT_ERROR:
        H.notes.append(f"grb_launch_watch.py could not be imported for memory_cap/scrub ({LAYER1_IMPORT_ERROR}); "
                       f"a local scrub was used")

    def done(code, outcome=None, error=None):
        if outcome:
            res["outcome"] = outcome
        if error and not res["error"]:
            res["error"] = error
        res["seconds"] = round(time.time() - t0, 1)
        res["steps"] = [summary(r) for r in H.steps]
        res["ok"] = code == 0
        if code != 0 and not res["error"]:
            bad = next((r for r in H.steps if r["status"] == "ran" and not r["ok"]), None)
            res["error"] = f"step {bad['step']} failed: {bad['error']}" if bad else f"outcome {res['outcome']}"
        if H.run_dir:
            try:
                write_reports(H, res)
            except Exception as e:
                res["notes"].append(f"the report could not be written: {type(e).__name__}: {e}")
            H.say(f"run folder: {H.run_dir}")
        H.close()
        return res, code

    if not granted:
        return done(5, "refused", "refused: run needs --granted \"<who said yes, when>\" (the hub's window and "
                                  "the maintainer's yes); nothing was done")
    try:
        spec, warnings = load_spec(spec_path)
    except SpecError as e:
        return done(2, "bad-spec", f"bad run spec: {e}")
    H.notes.extend(warnings)
    res["label"] = spec["label"]
    H.bounds = spec["bounds"]
    mn = machine_note(spec)
    if mn:
        H.notes.append(mn)
    # ---- static refusals, before any call
    if not H.have(LW):
        return done(5, "refused", f"refused: {LW} is not in {H.tools_dir}")
    missing = [s for s in spec_steps(spec) if not s["optional"] and not H.have(s["tool"])]
    if missing:
        return done(5, "refused", f"refused: {missing[0]['tool']} ({missing[0]['kind']} step {missing[0]['name']}) "
                                  f"is not in {H.tools_dir} and the step is not optional")
    if not os.path.isfile(spec["hooks"]):
        return done(5, "refused", f"refused: no hooks file at {spec['hooks']}")
    if spec["refs"] and not os.path.isfile(spec["refs"]):
        return done(5, "refused", f"refused: no refs file at {spec['refs']}")
    if spec["repack"] and H.have(spec["repack"]["tool"]) and repack_missing_paths(spec):
        return done(5, "refused", f"refused: a repack pair's path does not exist: {repack_missing_paths(spec)[0]}")
    if spec["pins"]:
        res["tool_pins"] = {"of": spec["pins"]["of"], "files": check_pins(spec, H.cwd)}
        bad = [x for x in res["tool_pins"]["files"] if not x["match"]]
        if bad:
            return done(5, "refused", f"refused: {bad[0]['file']} is not the pinned version ({spec['pins']['of']}; "
                                      f"pinned {bad[0]['pinned'][:12]}..., now {(bad[0]['now'] or 'missing')[:12]}...)"
                                      + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else "") + "; nothing was done")
    H.hooks_doc = read_json(spec["hooks"])
    hold = H.hooks_doc.get("hold") if isinstance(H.hooks_doc, dict) else None
    if hold:                              # a parked hooks file (staged on another baseline): before any call
        return done(5, "refused", f"refused: the hooks file is held ({hold}); nothing was done")
    run_dir = run_dir_path(run_root, spec["label"])
    why = guard_run_dir(run_dir)
    if why:
        return done(5, "refused", f"refused: {why}")
    # ---- 0: pre-flight, nothing written
    H.say(f"run {spec['label']}: pre-flight (nothing is written)")
    pr = H.call("probe", LW, ["probe"], H.bounds["probe"], "preflight")
    pj = pr["json"] or {}
    install = pj.get("install") if isinstance(pj.get("install"), str) else None
    if install and is_under(run_dir, install):
        return done(5, "refused", f"refused: the run folder {run_dir} is inside the install {install}")
    H.set_run_dir(run_dir)
    res["run_dir"] = run_dir
    H.say(f"run folder: {run_dir}")
    seen = H.child_sees(os.path.join(run_dir, "harness.log"))
    res["run_dir_visible"] = seen
    if seen is False:          # None (can't tell) passes
        return done(5, "refused", invisible_why(run_dir))
    if not pr["ok"]:
        return done(5, "refused", f"refused: probe did not answer cleanly ({pr['error']}); the guards can't be checked")
    running = pj.get("running") if isinstance(pj.get("running"), dict) else {}
    build = pj.get("build") if isinstance(pj.get("build"), dict) else {}
    grb, atk = running.get("grb"), running.get("atk")
    if build.get("ok") is not True:
        return done(5, "refused", f"refused: GRB.exe's build string is not the known one ({build.get('found')!r}); "
                                  f"Steam may have updated the game")
    if not isinstance(grb, list) or not isinstance(atk, list):
        return done(5, "refused", "refused: probe's JSON has no running.grb / running.atk lists")
    if grb:
        return done(5, "refused", f"refused: GRB is running (pid {grb}); a test starts with the game closed")
    if atk:
        return done(5, "refused", f"refused: AnvilToolkit is running (pid {atk}); a forge may be mid-repack")
    pins = {}
    for hk in (("putin", "takeout") if spec["putin"] else ()):
        r = H.call(f"hook-show-{hk}", LW, ["hook", "show", spec["hooks"], hk], H.bounds["hook_show"], "preflight")
        j = r["json"] or {}
        pins[hk] = {"exit": r["exit"], "match": j.get("match"), "pinned": j.get("pinned"), "sha256": j.get("sha256")}
    res["pins"] = pins
    bad = [hk for hk, p in pins.items() if not (p["exit"] == 0 and p["match"] is True)]
    if bad:
        return done(5, "refused", f"refused: the {' and '.join(bad)} hook's pin does not match, or its block was not "
                                  f"found: re-review the runbook and re-pin; nothing was done")
    if spec["steam_input"] == "off":
        # read-only, from probe (layer 1 reads the account's localconfig.vdf); never changed here
        si = pj.get("steam_input") if isinstance(pj.get("steam_input"), dict) else {}
        res["steam_input"] = si or None
        if si.get("off") is not True:
            return done(1, "preflight-failed",
                        f"pre-flight: Steam Input is not confirmed off for GRB ({si.get('why') or 'probe did not say'}). "
                        f"A pad run needs it off, or GRB's buttons never arrive: Steam > GRB > Properties > "
                        f"Controller > Disable Steam Input, set while GRB is closed. Nothing was put in")
    if spec["to_world"]:
        steam = running.get("steam")
        if not isinstance(steam, list) or not steam:
            return done(1, "preflight-failed",
                        "pre-flight: Steam is not running (probe's running.steam is "
                        f"{'empty' if isinstance(steam, list) else 'missing'}). Start Steam, signed in, before an "
                        "unattended run: started by the launch itself, Steam and GRB would sit in layer 1's process "
                        "tree. Nothing was put in")
    for st in spec["preflight"]:
        # the spec's own read-only checks, cheap ones before check start's hashing: a pad run asks
        # grb_drive_pad.py probe whether the bus is there, before anything is put in
        if not H.have(st["tool"]):
            H.skip(st, "tool not on this branch")      # only an optional step gets here (refused above)
            continue
        r = H.call(st["name"], st["tool"], st["args"] + ["--run-dir", H.sub(st["name"])], step_bound(st, H.bounds),
                   "preflight")
        if not r["ok"]:
            if st["optional"]:
                H.notes.append(f"pre-flight {st['name']} failed ({r['error']}); it is optional, so the run goes on")
                continue
            return done(1, "preflight-failed", f"pre-flight {st['name']} ({st['tool']}) failed: {r['error']}; "
                                               f"nothing was put in")
    cs = H.call("check-start", LW, ["check", spec["hooks"], "start", "--run-dir", H.sub("check-start")],
                H.bounds["check"], "preflight")
    if not cs["ok"]:
        code = 5 if cs["exit"] == 5 else 1
        return done(code, "refused" if code == 5 else "preflight-failed",
                    f"check start failed: the install is not in the state the put-in expects ({cs['error']})")
    # ---- 1: repack, one pair at a time, into staging (a failure stops here: nothing to take out)
    if spec["repack"]:
        st = spec["repack"]
        if not H.have(st["tool"]):
            H.skip(st, "tool not on this branch")
        else:
            res["staged"] = []
            for i, pair in enumerate(st["pairs"], 1):
                args = ["repack", pair["folder"], "--run-dir", H.sub("repack"), "--max-seconds",
                        fmt_num(st["max_seconds"])] + (["--force"] if st["force"] else [])
                r = H.call(f"repack-{i}", st["tool"], args, st["max_seconds"], "repack")
                fo = (r["json"] or {}).get("forge_out")
                if not r["ok"] or not isinstance(fo, str) or not fo:
                    return done(1, "repack-failed", f"the repack of {pair['folder']} failed "
                                f"({r['error'] or 'no forge_out in its JSON'}); nothing was put in, so nothing is taken out")
                r = H.call(f"compare-{i}", st["tool"], ["compare", fo, "--expected", pair["expected"], "--max-seconds",
                                                        fmt_num(st["compare_max_seconds"])],
                           st["compare_max_seconds"], "repack")
                res["staged"].append({"folder": pair["folder"], "expected": pair["expected"], "forge_out": fo,
                                      "equivalent": r["ok"]})
                if not r["ok"]:
                    return done(1, "repack-failed", f"the staged forge {fo} is not equivalent to {pair['expected']} "
                                f"({r['error']}); nothing was put in, so nothing is taken out")
    # ---- 2-5, then 6: from here on every path ends in the take-out, unless a GRB is alive
    ctx = {"outcome": None, "error": None, "world": False, "pid": None, "launch_outcome": None,
           "exit_outcome": None, "unknown": False, "still_in": False, "quit_by": None, "in_world": None,
           "alive": None, "to_world": None, "prepare_abort": None, "watch_thread": None}
    res["putin_ran"] = spec["putin"]
    internal = None
    try:
        middle(H, spec, granted, ctx)
    except KeyboardInterrupt:
        H.kill_all()
        for t in H.threads:
            t.join(15)
        H.kill_all()                      # a tool its thread started after the first sweep
        ctx["unknown"] = True             # a launch may be in flight: the gate waits before its probe
        ctx["outcome"] = "interrupted"
        ctx["error"] = "interrupted (Ctrl+C) during the test"
        H.notes.append("interrupted (Ctrl+C): the running tools were stopped by PID; going to the take-out")
        H.say("interrupted: going to the take-out (it runs only if no GRB is alive)", loud=True)
    except Exception as e:
        res["traceback"] = traceback.format_exc()
        if not H.quiet:
            sys.stderr.write(res["traceback"])
        wt_stop = ctx.get("watch_thread")
        if wt_stop:                       # the background launch watch, ended as on the route itself
            stop_watch(H, *wt_stop)
        H.kill_all()                      # anything else still running (by PID; layer 1's watches without /T)
        for t in H.threads:
            t.join(15)
        H.kill_all()
        ctx["unknown"] = True             # a launch may be in flight: the gate waits before its probe
        internal = f"internal error during the test: {type(e).__name__}: {e}"
        ctx["outcome"] = "harness-error"
        ctx["error"] = internal
        H.notes.append(internal + "; going to the take-out")
    if not ctx["still_in"]:
        gate_and_takeout(H, spec, granted, ctx, res)
    # ---- 7: the outcome, the verdict, the report
    res.update(pid=ctx["pid"], watch_outcome=ctx["launch_outcome"], exit_outcome=ctx["exit_outcome"],
               quit_by=ctx["quit_by"], in_world=ctx["in_world"], to_world=ctx["to_world"],
               probe_not_ready=bool(ctx["in_world"] and ctx["in_world"].get("probe_not_ready")))
    ab = (ctx["to_world"] or {}).get("abort") or ctx.get("prepare_abort")
    if not ab:
        for r in H.steps:                                 # the first layer-2 abort anywhere (the drive's too)
            k = (r.get("json") or {}).get("abort_kind") if r.get("layer") == 2 and r["status"] == "ran" else None
            if k:
                ab = {"step": r["step"], "kind": k}
                break
    res["abort"] = ab
    if ab and ab.get("kind") == "real_input":
        H.notes.append(f"a person touched the machine during {ab['step']} (real_input): that step stopped, "
                       f"nothing more was driven, and the run went to the end step")
    tk = res["takeout"]
    if spec["putin"]:
        outcome = "test-still-in" if ctx["still_in"] else (ctx["outcome"] or "unknown")
        res["install"] = ("test-still-in" if ctx["still_in"] else
                          "restored" if tk["ran"] and tk["ok"] and tk["end_checks_ok"] else "NOT restored")
    else:
        outcome = "game-still-running" if ctx["still_in"] else (ctx["outcome"] or "unknown")
        res["install"] = ("untouched (vanilla run; end checks passed)" if tk.get("end_checks_ok") else
                          "untouched (vanilla run; end checks not run)" if tk.get("end_checks_ok") is None else
                          "vanilla run, but the end checks FAILED")
    v = decide_verdict(spec, ctx, H.steps)
    res.update(verdict=v["verdict"], verdict_why=v["why"], verdict_primary=v["primary"],
               verdict_cross_check=v["cross_check"], derived=v["derived"],
               probe_value=v["primary"]["value"] if v["primary"] and is_number(v["primary"]["value"]) else None)
    if spec["verdict"] and spec["verdict"].get("note"):
        res["verdict_note"] = spec["verdict"]["note"]
    all_ok = all(r["ok"] or r.get("benign") for r in H.steps if r["status"] == "ran")
    if internal:
        return done(4, outcome, internal)
    if outcome == "completed" and all_ok and (res["install"] == "restored" if spec["putin"]
                                              else tk.get("end_checks_ok") is True):
        return done(0, outcome)
    return done(1, outcome, ctx["error"] if outcome != "completed" else None)


# =========================================================================== the report

def _md(s):
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ")


def write_reports(H, res):
    rd = H.run_dir
    res["report"] = os.path.join(rd, "report.md")
    full = dict(res)
    full["step_details"] = [dict(r) for r in H.steps]        # every step's JSON verbatim, argv, timings
    full["said"] = list(H.said)
    with open(os.path.join(rd, "report.json"), "w", encoding="utf-8") as f:
        json.dump(scrub_obj(full), f, indent=1, ensure_ascii=False)
    tk = res.get("takeout") or {}
    L = [f"# GRB harness: {res.get('label')}", "",
         f"**Outcome: {res.get('outcome')}.** **Verdict: {res.get('verdict')}**"
         + (f": {res['verdict_why']}" if res.get("verdict_why") else ""), ""]
    if res.get("error"):
        L.append(f"- why not ok: {res['error']}")
    L.append(f"- install: **{res.get('install')}**" + (
        f" (take-out {'ran clean' if tk.get('ok') else 'FAILED'}, end checks "
        f"{'passed' if tk.get('end_checks_ok') else 'FAILED'})" if tk.get("ran") else
        " (no take-out ran)" if res.get("putin_ran") else " (the put-in never ran)"))
    L.append(f"- granted: {res.get('granted')}")
    L.append(f"- started {res.get('started')}, {res.get('seconds')} s; game pid {res.get('pid')}; "
             f"launch watch: {res.get('watch_outcome')}; quit by: {res.get('quit_by')}; exit watch: {res.get('exit_outcome')}")
    for key, label in (("verdict_primary", "primary"), ("verdict_cross_check", "cross-check")):
        r = res.get(key)
        if r:
            said = r.get("says") if key == "verdict_primary" else r.get("mapped")
            L.append(f"- {label}: {r['source']} `{r['path']}` = {r['value']!r} -> {said}"
                     + (f" ({r['why']})" if r.get("why") else ""))
    d = res.get("derived")
    if d:
        st = d.get("standing")
        tail = {"standing": "**used for the verdict**", "no-drive": "the whole-run median decided",
                "probe-missing": "no probe reading"}.get(d.get("case"), f"the run is unjudged: {d.get('forced')}")
        if st:
            L.append(f"- standing ({', '.join(st['phases_used']) or 'no listed phase had samples'}; first "
                     f"{fmt_num(st['skip_first_s'])} s of each skipped): median {st['median']}, p10 {st['p10']}, "
                     f"p90 {st['p90']}, n {st['n']} of {st['rows']} rows ({st['rows_invalid']} invalid)"
                     + (f"; rest.sign {st['rest']['sign']:+d}{'' if st['rest']['sign_given'] else ' (assumed)'}, "
                        f"axis {st['rest']['axis']}" if st.get("rest") else "")
                     + (f"; {d['detail']}" if d.get("detail") else "") + "; "
                     + (tail if d.get("case") == "standing" else f"not used: {d['why_not']}; {tail}"))
            L.append("  - per phase: " + ", ".join(f"{p['name']} n {p['n']} median {p['median']}" for p in st["per_phase"])
                     + f" (the drive reached: {', '.join(str(x) for x in st.get('phases_reached') or []) or 'none'})")
        else:
            L.append(f"- standing: not computed ({d.get('why_not')}" + (f"; {d['detail']}" if d.get("detail") else "")
                     + f"); {tail}")
    if res.get("verdict_note"):
        L.append(f"- verdict note: {res['verdict_note']}")
    tw = res.get("to_world")
    if tw:
        aw, pa, wa = tw.get("await") or {}, tw.get("path") or {}, tw.get("watch") or {}
        L.append(f"- to the world (unattended): await-game {'ok' if aw.get('ok') else 'NOT ok'}"
                 + (f" ({aw.get('abort_kind')})" if aw.get("abort_kind") else "")
                 + f", pid {aw.get('pid')}, {aw.get('seconds')} s (its ready line after {tw.get('await_ready_line_s')} s; "
                 f"launched at +{tw.get('launched_after_s')} s); path "
                 + ("not run" if not pa else f"{'ok' if pa.get('ok') else 'NOT ok'}"
                    + (f" ({pa.get('abort_kind')})" if pa.get("abort_kind") else "") + f", {pa.get('seconds')} s"
                    + (f", in the background: blips aborted {pa.get('blip_aborted', 0)} (each retried at the next "
                       f"gap), not-ready looks {pa.get('not_ready', 0)}" if pa.get("background") else ""))
                 + f"; layer 1's watch {wa.get('outcome')} at {wa.get('phase')}"
                 + (f" (world by {wa.get('world_signal')})" if wa.get("world_signal") else "")
                 + (", ended by its stop file" if tw.get("watch_stopped") else ""))
    if res.get("abort"):
        ab = res["abort"]
        L.append(f"- layer 2 stopped: **{ab.get('kind')}** in {ab.get('step')}"
                 + (" (a person touched the machine)" if ab.get("kind") == "real_input" else ""))
    si = res.get("steam_input")
    if si:
        L.append(f"- Steam Input for GRB: {'off' if si.get('off') else 'NOT off'} ({si.get('why')})")
    tp = res.get("tool_pins")
    if tp:
        L.append(f"- tool pins ({tp.get('of')}): " + ", ".join(
            f"{x['file']} {'match' if x['match'] else 'MISMATCH'}" for x in tp["files"]))
    iw = res.get("in_world")
    if iw and iw.get("prepare"):
        pp = iw["prepare"]
        L.append(f"- prepare: {'ok' if pp.get('ok') else 'NOT ok'}"
                 + (f" ({pp.get('abort_kind')})" if pp.get("abort_kind") else "") + f", {pp.get('seconds')} s")
    if iw and iw.get("drive_started_after_s") is not None or (iw and iw.get("ready_after_s") is not None):
        L.append(f"- in the world: probe {iw['probe']}, ready {iw['probe_ready']} after {iw['ready_after_s']} s"
                 + (f" (waited up to {fmt_num(iw['ready_timeout_s'])} s)" if iw.get("ready_timeout_s") is not None else "")
                 + (" (**probe_not_ready**)" if iw["probe_not_ready"] else "")
                 + (" (the probe exited before it was ready)" if iw["probe_exited_before_ready"] else "")
                 + f"; drive {iw['drive']} started at +{iw['drive_started_after_s']} s")
    for s in res.get("staged") or []:
        L.append(f"- staged: `{s['forge_out']}` from `{s['folder']}`, equivalent to `{s['expected']}`: {s['equivalent']}")
    L += ["", "| # | Step | Tool | Status | Exit | OK | Seconds | Note |", "| ---: | --- | --- | --- | ---: | --- | ---: | --- |"]
    for i, r in enumerate(H.steps, 1):
        ok = "yes" if r["ok"] else ("—" if r["ok"] is None else "**no**")
        note = r.get("error") or r.get("note") or ""
        if r.get("stopped_by_orchestrator"):
            note = "stopped by the orchestrator (taskkill /PID /T /F). " + note
        L.append(f"| {i} | {_md(r['step'])} | {_md(r['tool'])} | {_md(r['status'])} | {_md(r['exit'])} | {ok} | "
                 f"{_md(r['seconds'])} | {_md(note)} |")
    if res.get("notes"):
        L += ["", "## Notes", ""] + [f"- {_md(n)}" for n in res["notes"]]
    L += ["", "Every step's JSON, argv and timing: `report.json`. Each step's stderr: `<step>.stderr.log`; "
              "the harness's own lines: `harness.log`."]
    with open(res["report"], "w", encoding="utf-8") as f:
        f.write(scrub("\n".join(L)) + "\n")


# =========================================================================== plan

def cmd_plan(spec_path, run_root=None, H=None):
    H = H or Harness()
    res = base_result("plan")
    res.update({"spec": os.path.abspath(spec_path), "label": None, "outcome": None, "verdict": None,
                "steps": [], "pins": {}, "tool_pins": None, "steam_input": None, "problems": [], "notes": H.notes,
                "calls": []})
    try:
        spec, warnings = load_spec(spec_path)
    except SpecError as e:
        res.update(outcome="bad-spec", error=f"bad run spec: {e}")
        return res, 2
    H.notes.extend(warnings)
    res["label"] = spec["label"]
    H.bounds = spec["bounds"]
    problems = res["problems"]
    mn = machine_note(spec)
    if mn:
        H.notes.append(mn)
    has_lw = H.have(LW)
    if not has_lw:
        problems.append(f"{LW} is not in {H.tools_dir}")
    hooks_ok = os.path.isfile(spec["hooks"])
    if not hooks_ok:
        problems.append(f"no hooks file at {spec['hooks']}")
    else:
        H.hooks_doc = read_json(spec["hooks"])
        if not isinstance(H.hooks_doc, dict):
            problems.append(f"the hooks file {spec['hooks']} is not a JSON object")
        else:
            if H.hooks_doc.get("hold"):
                problems.append(f"the hooks file is held ({H.hooks_doc['hold']}): a run would refuse (exit 5) "
                                f"before any call")
            for hk in ("putin", "takeout"):
                if hk not in (H.hooks_doc.get("hooks") or {}):
                    problems.append(f"the hooks file has no hooks.{hk}")
            for st_ in ("start", "launch", "end"):      # layer 1 exits 1 for a stage with no checks, by design
                if not ((H.hooks_doc.get("checks") or {}).get(st_)):
                    problems.append(f"the hooks file has no checks.{st_}: `check {st_}` verifies nothing and exits 1")
    if spec["refs"] and not os.path.isfile(spec["refs"]):
        problems.append(f"no refs file at {spec['refs']}")
    if spec["pins"]:
        res["tool_pins"] = {"of": spec["pins"]["of"], "files": check_pins(spec, H.cwd)}
        bad = [x["file"] + (" (missing)" if x["now"] is None else "") for x in res["tool_pins"]["files"] if not x["match"]]
        if bad:
            problems.append(f"{len(bad)} of {len(res['tool_pins']['files'])} pinned files are not at the pin "
                            f"({spec['pins']['of']}): {', '.join(bad)}; a run would refuse")
    if spec["steam_input"] == "off":
        si = H.steam_input()
        res["steam_input"] = si
        if si.get("off") is not True:
            problems.append(f"Steam Input is not confirmed off for GRB ({si.get('why')}): a run would stop at pre-flight")
    root = os.path.abspath(run_root or default_run_root())
    why = guard_run_dir(os.path.join(root, "x"))
    if why:
        problems.append(f"a run would refuse: {why}")
    if packaged_python() and under_appdata(root):
        problems.append(f"a run would likely refuse: the run root {root} is under %{under_appdata(root)}%, and this "
                        f"Python is the Microsoft Store build, which hides new files there from PowerShell; "
                        f"give --run-root outside AppData")
    G, P, R = "<granted>", "<pid>", "<run>"
    hooks, b = spec["hooks"], spec["bounds"]
    plan = []

    def add(phase, name, tool, args, bound, status="ready", note=None):
        plan.append({"phase": phase, "step": name, "tool": tool, "args": args, "bound_s": bound,
                     "status": status, "note": note})

    def status_of(st):
        if H.have(st["tool"]):
            return "ready", None
        if st["optional"]:
            H.notes.append(f"{st['name']} ({st['tool']}) would be skipped: tool not on this branch")
            return "skipped", "tool not on this branch"
        problems.append(f"{st['tool']} ({st['kind']} step {st['name']}) is not in {H.tools_dir} and is not optional")
        return "MISSING", "not optional"

    def add_step(phase, st, pid, pre=(), note=None):
        extra = list(pre) + (["--pid", P] if pid else []) + ["--run-dir", f"{R}\\{st['name']}"] + \
                (["--granted", G] if st["granted"] else [])
        status, why = status_of(st)
        add(phase, st["name"], st["tool"], st["args"] + extra, step_bound(st, b), status,
            "; ".join(x for x in (why, note) if x) or None)

    hb = lambda n: (H.hook_bound(n) if H.hooks_doc else b["hook_run"])
    put = spec["putin"]
    add("0 pre-flight", "probe", LW, ["probe"], b["probe"],
        note="also reads Steam Input for GRB; the run needs it off" if spec["steam_input"] == "off" else None)
    if put:
        add("0 pre-flight", "hook-show-putin", LW, ["hook", "show", hooks, "putin"], b["hook_show"])
        add("0 pre-flight", "hook-show-takeout", LW, ["hook", "show", hooks, "takeout"], b["hook_show"])
    for st in spec["preflight"]:
        add_step("0 pre-flight", st, False, note="the spec's own check; a failure stops the run before the put-in"
                 if not st["optional"] else "the spec's own check; optional")
    add("0 pre-flight", "check-start", LW, ["check", hooks, "start", "--run-dir", f"{R}\\check-start"], b["check"])
    rp = spec["repack"]
    if rp:
        status, why = status_of(rp)
        for p in repack_missing_paths(spec) if status == "ready" else []:
            problems.append(f"a repack pair's path does not exist: {p}")
        for i, pair in enumerate(rp["pairs"], 1):
            add("1 repack", f"repack-{i}", rp["tool"], ["repack", pair["folder"], "--run-dir", f"{R}\\repack", "--max-seconds",
                                                        fmt_num(rp["max_seconds"])] + (["--force"] if rp["force"] else []),
                rp["max_seconds"], status, why)
            add("1 repack", f"compare-{i}", rp["tool"], ["compare", "<forge_out>", "--expected", pair["expected"],
                                                         "--max-seconds", fmt_num(rp["compare_max_seconds"])],
                rp["compare_max_seconds"], status, why)
    if put:
        add("2 put-in", "putin", LW, ["hook", "run", hooks, "putin", "--granted", G, "--run-dir", f"{R}\\putin"],
            hb("putin"))
        add("2 put-in", "check-launch", LW, ["check", hooks, "launch", "--run-dir", f"{R}\\check-launch"], b["check"])
    wargs = ["watch", "--label", spec["label"], "--launch", spec["launch"], "--until", spec["until"], "--granted", G,
             "--kill-on-hang", "--takeout-after", "never", "--max-minutes", fmt_num(spec["watch_minutes"]),
             "--run-dir", f"{R}\\watch"] + (["--refs", spec["refs"]] if spec["refs"] else [])
    tw = spec["to_world"]
    if tw:
        add_step("3 launch (unattended)", tw["await"], False,
                 note=f"starts first, in the background; the launch waits for its line {AWAIT_READY_MARK!r}")
        add("3 launch (unattended)", "watch", LW, wargs + ["--stop-file", f"{R}\\watch.STOP"], spec["watch_minutes"] * 60,
            note="in the background: launches GRB and guards the launch; ended by its stop file after the path")
        add_step("3 launch (unattended)", tw["path"], True,
                 note="once await-game names GRB's pid: title to world; its classifier decides the world"
                 + ("; GRB stays in the background, focus only in blips at gaps in the maintainer's input"
                    if "--background" in tw["path"]["args"] else ""))
    else:
        add("3 launch", "watch", LW, wargs, spec["watch_minutes"] * 60)
    pp, pr, dr = spec["in_world"].get("prepare"), spec["in_world"].get("probe"), spec["in_world"].get("drive")
    if pp:
        add_step("4 in the world", pp, True, note="first: a known start; if it stops, nothing is driven or measured")
    if pr:
        add_step("4 in the world", pr, True,
                 ["--ready-file", f"{R}\\{pr['name']}\\ready"] if pr["ready_file"] else (),
                 f"starts first; the drive waits up to {fmt_num(pr['ready_timeout'])} s for its ready file"
                 if pr["ready_file"] else ("starts with the drive" if dr else "runs alone: no drive"))
    if dr:
        when = ("after the probe is ready" if pr and pr["ready_file"] else "with the probe" if pr
                else "after prepare; no probe" if pp else "first; no prepare and no probe")
        add_step("4 in the world", dr, True,
                 note=when + ("" if "--take-focus" in dr["args"] else ", and the line asking for a click into GRB"))
    if not (pp or pr or dr) and spec["until"] == "world":
        H.notes.append("nothing runs in the world (no in_world steps): the end step comes as soon as the world "
                       "is reached")
    if spec["end"]:
        add_step("5 end", spec["end"], True)
    m = spec["end_wait_minutes"]
    add("5 end", "watch-exit", LW, ["watch", "--label", spec["label"] + "-exit", "--pid", P, "--until", "exit",
                                    "--kill-on-hang", "--granted", G, "--max-minutes", fmt_num(m), "--takeout-after",
                                    "never", "--stall", fmt_num(EXIT_STALL_S), "--run-dir", f"{R}\\watch-exit"], m * 60,
        note="only if the quit script is missing or fails (the maintainer quits)")
    if put:
        add("6 take-out", "probe-gate", LW, ["probe"], b["probe"], note="the take-out runs only if this shows no GRB")
        add("6 take-out", "takeout", LW, ["hook", "run", hooks, "takeout", "--granted", G, "--run-dir", f"{R}\\takeout"],
            hb("takeout"))
    else:
        add("6 end checks", "probe-gate", LW, ["probe"], b["probe"],
            note="a vanilla run: nothing to take out; the end checks run once this shows no GRB")
    add("6 take-out" if put else "6 end checks", "check-end", LW, ["check", hooks, "end", "--run-dir",
                                                                    f"{R}\\check-end"], b["check"])
    if not has_lw:
        for s in plan:
            if s["tool"] == LW:
                s["status"] = "MISSING"
    res["steps"] = plan
    # ---- the pins: hook show is read-only
    if hooks_ok and has_lw and spec["putin"]:
        for hk in ("putin", "takeout"):
            r = H.call(f"hook-show-{hk}", LW, ["hook", "show", hooks, hk], b["hook_show"], "plan")
            j = r["json"] or {}
            res["pins"][hk] = {"exit": r["exit"], "match": j.get("match"), "pinned": j.get("pinned"),
                               "sha256": j.get("sha256"), "error": r["error"]}
            if not (r["exit"] == 0 and j.get("match") is True):
                problems.append(f"the {hk} hook's pin does not match, or its block was not found ({r['error']})")
    res["calls"] = [summary(r) for r in H.steps]
    res["outcome"] = "ready" if not problems else "not-ready"
    res["ok"] = not problems
    if problems:
        res["error"] = problems[0] + (f" (+{len(problems) - 1} more)" if len(problems) > 1 else "")
    if not H.quiet:
        w = sys.stderr.write
        w(f"\nplan {spec['label']} (lane {spec.get('lane')}, machine {spec.get('machine')})\n")
        if spec.get("about"):
            w(f"  {spec['about']}\n")
        for s in plan:
            w(f"  {s['phase']:<30} {s['step']:<18} {s['status']:<8} {fmt_num(s['bound_s']):>6} s  "
              f"{s['tool']} {' '.join(s['args'])}" + (f"   [{s['note']}]" if s["note"] else "") + "\n")
        for hk, p in res["pins"].items():
            w(f"  pin {hk:<8} {'MATCH' if p['match'] is True and p['exit'] == 0 else 'NO MATCH'}  now {p['sha256']}  pinned {p['pinned']}\n")
        if res.get("tool_pins"):
            w(f"  tool pins: {res['tool_pins']['of']}\n")
        for x in (res.get("tool_pins") or {}).get("files", []):
            w(f"    {x['file']:<38} {'MATCH' if x['match'] else 'MISMATCH'}  now {(x['now'] or 'missing')[:16]}  "
              f"pinned {x['pinned'][:16]}\n")
        if res.get("steam_input"):
            si = res["steam_input"]
            w(f"  steam input for GRB: {'off' if si.get('off') else 'NOT off'}  ({si.get('why')})\n")
        w("  problems: " + ("none" if not problems else "\n    - " + "\n    - ".join(problems)) + "\n")
        for n in H.notes:
            w(f"  note: {n}\n")
    return res, (0 if not problems else 1)


# =========================================================================== selftest

FAKE_TOOL = r'''#!/usr/bin/env python3
# A stand-in layer tool written by grb_harness.py --selftest. It prints contract JSON and exits
# with the code the scenario chose. It touches no game, no install and no window.
import json, os, sys, time

TOOL = os.path.splitext(os.path.basename(__file__))[0]
ARGV = sys.argv[1:]


def flag(name):
    if name in ARGV and ARGV.index(name) + 1 < len(ARGV):
        return ARGV[ARGV.index(name) + 1]
    return None


def signature():
    a = ARGV
    if TOOL == "grb_launch_watch" and a:
        if a[0] == "hook" and len(a) >= 4:
            return "hook " + a[1] + " " + a[3]
        if a[0] == "check" and len(a) >= 3:
            return "check " + a[2]
        if a[0] == "watch":
            return "watch exit" if "--pid" in a else "watch launch"
    if TOOL == "grb_drive" and flag("--script"):
        return "run " + flag("--script")
    return a[0] if a else "?"


def main():
    t0 = time.time_ns()
    key = TOOL + " " + signature()
    logdir = os.environ.get("GRB_HARNESS_FAKE_LOG")
    n = 0
    if logdir:
        for f in os.listdir(logdir):
            try:
                with open(os.path.join(logdir, f), encoding="utf-8") as fh:
                    n += json.load(fh).get("key") == key
            except (OSError, ValueError):
                pass
        with open(os.path.join(logdir, "%020d_%d.json" % (t0, os.getpid())), "w", encoding="utf-8") as fh:
            json.dump({"t": t0, "tool": TOOL, "key": key, "argv": ARGV}, fh)
    b = json.loads(os.environ.get("GRB_HARNESS_FAKE", "{}")).get(key, {})
    if isinstance(b, list):
        b = b[min(n, len(b) - 1)] if b else {}
    print("fake " + key + ": call " + str(n + 1), file=sys.stderr, flush=True)
    if b.get("stderr"):
        print(b["stderr"], file=sys.stderr, flush=True)
    rd = flag("--run-dir")
    if rd:
        os.makedirs(rd, exist_ok=True)
    rf, ra = flag("--ready-file"), b.get("ready_after", 0)
    if rf and ra is not None:
        time.sleep(float(ra))
        with open(rf, "w", encoding="utf-8") as fh:
            fh.write(str(time.time_ns()))
    time.sleep(float(b.get("sleep", 0)))
    sf, ws, stopped = flag("--stop-file"), b.get("wait_stop"), False
    if sf and ws:
        t_end = time.time() + float(ws)
        while time.time() < t_end and not os.path.exists(sf):
            time.sleep(0.05)
        stopped = os.path.exists(sf)
    code = int(b.get("exit", 0))
    if b.get("nojson"):
        print("no JSON from this one")
        sys.exit(code)
    out = {"tool": TOOL, "cmd": ARGV[0] if ARGV else None, "contract": 1, "ok": code == 0,
           "error": None if code == 0 else b.get("error", "fake failure"),
           "pid": int(flag("--pid")) if flag("--pid") else None, "run_dir": rd, "granted": flag("--granted")}
    out.update(b.get("json", {}))
    if stopped:
        out["outcome"] = "stopped"
    rows = b.get("samples_rows")
    if rows is not None and rd:
        sf = os.path.join(rd, "memprobe_kilt.json")
        doc = {b.get("samples_key", "samples"): rows}
        if b.get("samples_columns", True):
            doc["sample_columns"] = b.get("samples_columns") or ["t_s", "hem_z_m", "waist_z_m"]
        with open(sf, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        out["samples_file"] = sf
    print("progress on stdout {not json} that a reader must skip")
    print(json.dumps(out), flush=True)
    sys.exit(code)


main()
'''


def _k(s):
    return "grb_launch_watch " + s


PRE = [_k("probe"), _k("hook show putin"), _k("hook show takeout"), _k("check start")]
PUT = [_k("hook run putin"), _k("check launch")]
OUT = [_k("probe"), _k("hook run takeout"), _k("check end")]
WL, WX = _k("watch launch"), _k("watch exit")
PROBE, DRIVE = "grb_memprobe kilt", "grb_drive run kilt-motion"
INW = [PROBE, DRIVE]              # in order: the drive waits for the probe's ready file
QUIT = "grb_drive run quit"
REPACK, COMPARE = "atk_repack repack", "atk_repack compare"

_CLEAN_PROBE = {"json": {"install": "X:/fake/Ghost Recon Breakpoint", "build": {"ok": True, "found": "ChangeList:fake"},
                         "running": {"grb": [], "atk": [], "steam": [1234]},
                         "steam_input": {"app": "2231380", "off": True, "game": "0", "xbox_global": "1",
                                         "why": "fake: GRB's own setting"}}}
AWAIT, PATHK, PREP, PADPRE = ("grb_drive await-game", "grb_drive run tools/paths/launch-to-world-pad.json",
                              "grb_drive run prepare", "grb_drive_pad probe")
PATHBG = "grb_drive run tools/paths/launch-to-world-bg.json"
PAD_OVER = {
    # 1 s after its line: the fake watch (started after the line) logs its own start, after its
    # interpreter's, well before the path starts (once await-game ends), even under four workers
    AWAIT: {"stderr": "waiting up to 20 s for GRB's main window (read-only; Ubisoft Connect is only watched)",
            "sleep": 1.0, "json": {"pid": 4242, "hwnd": 77, "abort_kind": None}},
    _k("watch launch"): {"wait_stop": 20, "json": {"outcome": "timeout", "phase": "world", "world_signal": "minimap",
                                                   "hang_rule": None, "exit_code": None, "killed": False,
                                                   "alive": True, "report": None, "shots": 3, "pid": 4242}},
    PATHK: {"json": {"steps": [{"name": "title"}, {"name": "character"}, {"name": "load-world"}], "abort_kind": None}},
    PREP: {"json": {"prepare": {"world": "observed", "stance": "set"}, "abort_kind": None}},
    PADPRE: {"json": {"bus": "fake ViGEmBus", "plugged": False}},
}
HAPPY = {
    _k("probe"): _CLEAN_PROBE,
    _k("hook show putin"): {"json": {"hook": "putin", "sha256": "AB12", "pinned": "AB12", "match": True, "script": "# fake"}},
    _k("hook show takeout"): {"json": {"hook": "takeout", "sha256": "CD34", "pinned": "CD34", "match": True, "script": "# fake"}},
    _k("check start"): {"json": {"stage": "start", "results": [{"kind": "sha256", "about": "fake", "ok": True, "detail": "ok"}]}},
    _k("check launch"): {"json": {"stage": "launch", "results": [{"kind": "sync", "about": "fake", "ok": True, "detail": "IN SYNC"}]}},
    _k("check end"): {"json": {"stage": "end", "results": [{"kind": "sha256", "about": "fake", "ok": True, "detail": "ok"}]}},
    _k("hook run putin"): {"json": {"hook": "putin", "sha256": "AB12", "exit_code": 0, "script": "# fake", "log": "putin.log"}},
    _k("hook run takeout"): {"json": {"hook": "takeout", "sha256": "CD34", "exit_code": 0, "script": "# fake", "log": "takeout.log"}},
    WL: {"json": {"outcome": "reached", "phase": "world?", "hang_rule": None, "exit_code": None, "killed": False,
                  "alive": True, "report": None, "shots": 3, "pid": 4242}},
    WX: {"json": {"outcome": "exited", "phase": "world?", "hang_rule": None, "exit_code": 0, "killed": False,
                  "alive": False, "report": None, "shots": 1}},
    PROBE: {"ready_after": 0.05, "json": {"locator": {"fake": True}, "rest": {"hem_drop_m": 0.5},
                                          "stats": {"hem_drop_m": {"median": 0.15},
                                                    "ratio_to_rest": {"median": 0.3, "mean": 0.31}}}},
    DRIVE: {"json": {"steps": ["walk", "sprint", "turn"], "aborted": None, "abort_kind": None,
                     "metric": {"verdict": "rides_up"}}},
    QUIT: {"json": {"steps": ["quit"], "aborted": None, "exited": True}},
    REPACK: {"json": {"forge_out": "X:/fake/staging/DataPC_patch_01.forge", "in_sync": True}},
    COMPARE: {"json": {"equivalent": True}},
}

SELFTEST_SPEC = {
    "contract": 1, "label": "x", "lane": "selftest", "machine": os.environ.get("COMPUTERNAME") or "selftest",
    "hooks": "fake.hooks.json", "repack": None, "launch": "steam", "until": "world",
    "in_world": {"probe": {"tool": "grb_memprobe.py", "args": ["kilt", "--seconds", "1", "--hz", "10"], "optional": True,
                           "ready_file": True, "ready_timeout": 10},
                 "drive": {"tool": "grb_drive.py", "args": ["run", "--script", "kilt-motion"], "optional": True, "bound": 60}},
    "end": {"tool": "grb_drive.py", "args": ["run", "--script", "quit", "--wait-exit", "90"], "optional": True,
            "bound": 120, "fallback": "maintainer"},
    "end_wait_minutes": 10,
    "verdict": {"source": "grb_memprobe.py", "path": "stats.ratio_to_rest.median",
                "rules": [{"le": 0.3, "say": "rides-up"}, {"ge": 0.6, "say": "hangs-normally"}], "else": "unclear",
                "cross_check": {"source": "grb_drive.py", "path": "metric.verdict",
                                "map": {"hangs": "hangs-normally", "rides_up": "rides-up"}},
                "segments": {"from": "grb_drive.py", "phases": ["stand", "stop", "settle", "settle2"],
                             "min_samples": 20, "skip_first_s": 0.5}},
}

# kilt-motion fixtures for the standing-median cases: epochs, phases and hem samples at 10 Hz
T0_EPOCH, REST_DROP = 1764000000.0, 0.5875
STANDING = ("stand", "stop", "settle", "settle2")
KILT_PHASES = (("stand", 0, 3), ("walk", 3, 8), ("stop", 8, 10), ("sprint", 10, 14), ("settle", 14, 16),
               ("turn", 16, 19), ("settle2", 19, 21))
SHORT_PHASES = tuple((n, i, i + 1) for i, n in enumerate(("stand", "walk", "stop", "sprint", "settle", "turn", "settle2")))


def kilt_fixture(standing, moving, phases=KILT_PHASES, until=None, swing=None, spike_at=None, nulls=()):
    """(rows, the drive's phases JSON, whole-run median). Samples sit at x.x5 s, so none lands on a
    phase edge; `swing` fills each standing phase's first 0.5 s; `spike_at` is one frame at 0.02."""
    rows, ratios, end = [], [], phases[-1][2] if until is None else until
    i = 0
    while True:
        t = round(i * 0.1 + 0.05, 3)
        if t >= end:
            break
        name, s, _ = next(p for p in phases if p[1] <= t < p[2])
        r = standing if name in STANDING else moving
        if swing is not None and name in STANDING and t - s < 0.5:
            r = swing
        r += 0.004 * ((i % 5) - 2)
        if spike_at is not None and abs(t - spike_at) < 1e-6:
            r = 0.02
        if i in nulls:
            rows.append([t, None, None])            # layer 3's row when its rigid check fails
        else:
            hem = round(1.0 - r * REST_DROP, 6)
            rows.append([t, hem, 1.0])
            ratios.append((1.0 - hem) / REST_DROP)  # from the row, as layer 3's own stats are
        i += 1
    phases_json = [{"name": n, "start_epoch": T0_EPOCH + s, "end_epoch": T0_EPOCH + e} for n, s, e in phases]
    return rows, phases_json, round(_quantile(sorted(ratios), 0.5), 4)


def kilt_over(rows, phases_json, whole, key="samples", cam="hangs", with_phases=True):
    probe = {"ready_after": 0.05, "samples_rows": rows, "samples_key": key,
             "json": {"locator": {"fake": True}, "samples_t0_epoch": T0_EPOCH,
                      "rest": {"hem_drop_m": REST_DROP, "axis": "z", "sign": 1,
                               "ratio": "sign * (waist_z - hem_z) / hem_drop_m"},
                      "stats": {"ratio_to_rest": {"median": whole}}}}
    drive = {"json": {"steps": ["stand", "walk"], "aborted": None, "metric": {"verdict": cam}}}
    if with_phases:
        drive["json"]["phases"] = phases_json
    return {PROBE: probe, DRIVE: drive}


def _match_calls(keys, expected):
    """expected: strings in order, or a frozenset for calls that run side by side."""
    i = 0
    for e in expected:
        if isinstance(e, frozenset):
            got = frozenset(keys[i:i + len(e)])
            if got != e:
                return False
            i += len(e)
        else:
            if i >= len(keys) or keys[i] != e:
                return False
            i += 1
    return i == len(keys)


def selftest():
    tmp = tempfile.mkdtemp(prefix="grb_harness_selftest_")
    checks, fails = [0], []

    lock = threading.Lock()

    def ok(cond, msg):
        with lock:
            checks[0] += 1
            if not cond:
                fails.append(msg)
            sys.stderr.write(f"  {'ok  ' if cond else 'FAIL'} {msg}\n")
            sys.stderr.flush()
        return cond

    full, lwonly, nomem, nodrive = (os.path.join(tmp, d, "tools") for d in ("full", "lwonly", "nomem", "nodrive"))
    for d, tools in ((full, ("grb_launch_watch", "grb_drive", "grb_drive_pad", "grb_memprobe", "atk_repack")),
                     (lwonly, ("grb_launch_watch",)), (nomem, ("grb_launch_watch", "grb_drive")),
                     (nodrive, ("grb_launch_watch", "grb_memprobe"))):
        os.makedirs(d)
        for t in tools:
            with open(os.path.join(d, t + ".py"), "w", encoding="utf-8") as f:
                f.write(FAKE_TOOL)
    specdir, runs = os.path.join(tmp, "spec"), os.path.join(tmp, "runs")
    os.makedirs(specdir)
    pairs = []
    for name in ("DataPC_patch_01", "DataPC_TGT_WorldMap_Bootstrap_Split_patch_01"):
        folder, forge = os.path.join(tmp, "unpack", name + ".forge"), os.path.join(tmp, "expected", name + ".forge")
        os.makedirs(folder)
        os.makedirs(os.path.dirname(forge), exist_ok=True)
        open(forge, "wb").close()
        pairs.append({"folder": folder, "expected": forge})
    repack_spec = {"tool": "atk_repack.py", "optional": False, "force": True, "pairs": pairs}
    hk = {"name": "fake", "machine": "selftest",
          "hooks": {"putin": {"runbook": "x", "heading": "x", "block": 0, "timeout": 30, "sha256": "AB12"},
                    "takeout": {"runbook": "x", "heading": "x", "block": 0, "timeout": 30, "sha256": "CD34"}},
          "checks": {"start": [{"kind": "cmd"}], "launch": [{"kind": "cmd"}], "end": [{"kind": "cmd"}]}}
    with open(os.path.join(specdir, "fake.hooks.json"), "w", encoding="utf-8") as f:
        json.dump(hk, f)
    with open(os.path.join(specdir, "held.hooks.json"), "w", encoding="utf-8") as f:
        json.dump(dict(hk, hold="selftest: staged on another baseline"), f)
    G = "selftest grant, " + now_iso()
    # the happy path is a kilt-motion run that rides up: standing 0.1 while the walk reads 0.4
    happy = copy.deepcopy(HAPPY)
    happy.update(kilt_over(*kilt_fixture(0.1, 0.4), cam="rides_up"))

    def scenario(name, over=None, edit=None, tools=None, granted=G, run_root=None, explode=None, cmd="run", sees=None,
                 tweak=None):
        beh = copy.deepcopy(happy)
        beh.update(over or {})
        logdir = os.path.join(tmp, "calls", name)
        os.makedirs(logdir)
        spec = copy.deepcopy(SELFTEST_SPEC)
        spec["label"] = name
        if edit:
            edit(spec)
        sp = os.path.join(specdir, name + ".run.json")
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        H = Harness(tools or full, grace=1.0, settle=0.0, quiet=True, explode_at=explode)
        H.py_flags = ["-I", "-S"]
        H.env_extra = {"GRB_HARNESS_FAKE": json.dumps(beh), "GRB_HARNESS_FAKE_LOG": logdir}   # per scenario, not os.environ
        if sees is not None:                                 # else the real check: cmd.exe on the run folder
            H.child_sees = lambda p: sees
        H.await_settle, H.stop_wait, H.launch_grace = 0.05, 1.5, 2.0
        if tweak:
            tweak(H)
        H.steam_input = lambda: {"app": "2231380", "off": True, "why": "fake: GRB's own setting"}
        H.t_scenario = time.time()
        if cmd == "plan":
            res, code = cmd_plan(sp, run_root or runs, H=H)
        else:
            res, code = cmd_run(sp, granted, run_root or runs, H=H)
        calls = []
        for fn in sorted(os.listdir(logdir)):
            with open(os.path.join(logdir, fn), encoding="utf-8") as f:
                calls.append(json.load(f))
        return res, code, calls, H

    def expect(name, res, code, calls, H, want_code, want_calls, reports=True):
        keys = [c["key"] for c in calls]
        ok(code == want_code, f"{name}: exit {code} (want {want_code}) in {time.time() - H.t_scenario:.1f} s, {len(calls)} calls; "
                              f"outcome {res.get('outcome')}, error {res.get('error')}")
        ok(_match_calls(keys, want_calls), f"{name}: call order {keys}")
        # the rule, on every scenario: once the put-in ran, the take-out and the end checks follow,
        # unless the report says the test is still in; and never a take-out while it says so
        if _k("hook run putin") in keys:
            after = keys[keys.index(_k("hook run putin")) + 1:]
            ok(res["outcome"] == "test-still-in" or after[-2:] == [_k("hook run takeout"), _k("check end")],
               f"{name}: the put-in ran, so the take-out and end checks close the run (or test-still-in)")
        if res.get("outcome") == "test-still-in":
            ok(_k("hook run takeout") not in keys and res["install"] == "test-still-in",
               f"{name}: test-still-in runs no take-out")
        if reports:
            rd = res.get("run_dir")
            ok(bool(rd) and os.path.isfile(os.path.join(rd, "report.json")) and os.path.isfile(os.path.join(rd, "report.md")),
               f"{name}: report.json and report.md in the run folder")
            if rd and os.path.isfile(os.path.join(rd, "report.json")):
                rj = read_json(os.path.join(rd, "report.json")) or {}
                ok(len(rj.get("step_details", [])) == len(H.steps) and all("argv" in s for s in rj["step_details"]),
                   f"{name}: report.json carries every step with its argv")
        return keys

    def argv_of(calls, key):
        return next((c["argv"] for c in calls if c["key"] == key), [])

    def rec(H, step):
        return next((r for r in H.steps if r["step"] == step), {})

    t0 = time.time()
    try:
        # ---- units
        ok(last_json('noise {x\n{"a": {"b": 1}, "c": "}"}\n') == {"a": {"b": 1}, "c": "}"}, "last_json: nested, braces in strings, noise first")
        ok(last_json('{"a": 1}\n{"b": 2}\n') == {"b": 2}, "last_json: the last of two objects")
        ok(last_json("no json at all {") is None, "last_json: none")
        ok(step_bound({"bound_seconds": None, "args": ["kilt", "--seconds", "40"], "kind": "in_world"}, DEFAULT_BOUNDS) == 40.0,
           "bound: the step's own --seconds")
        ok(step_bound({"bound_seconds": 60.0, "args": ["--seconds", "40"], "kind": "in_world"}, DEFAULT_BOUNDS) == 60.0,
           "bound: bound_seconds wins")
        ok(step_bound({"bound_seconds": None, "args": [], "kind": "end"}, DEFAULT_BOUNDS) == DEFAULT_BOUNDS["end"],
           "bound: the default")
        ok(step_bound({"bound_seconds": None, "args": ["kilt", "--seconds", "40"], "kind": "in_world", "role": "probe"},
                      DEFAULT_BOUNDS) == 40.0 + PROBE_LOCATE_S, "bound: the probe's --seconds + 60 for the locate")
        # the rules and the cross-check on their own (no segments block: the whole-run value decides)
        vspec = {"until": "world", "verdict": norm_verdict(copy.deepcopy(
            {k: x for k, x in SELFTEST_SPEC["verdict"].items() if k != "segments"}))}
        vseg = {"until": "world", "verdict": norm_verdict(copy.deepcopy(SELFTEST_SPEC["verdict"]))}

        def vsteps(probe=None, cam=None, probe_ok=True):
            out = []
            if probe is not None:
                out.append({"kind": "in_world", "tool": "grb_memprobe.py", "status": "ran", "ok": probe_ok,
                            "json": {"stats": {"ratio_to_rest": {"median": probe}}}, "error": None if probe_ok else "x"})
            if cam is not False:
                out.append({"kind": "in_world", "tool": "grb_drive.py", "status": "ran", "ok": True,
                            "json": {"metric": {"verdict": cam}}, "error": None})
            return out

        W = {"world": True, "launch_outcome": "reached"}
        for probe, cam, want in ((0.3, "rides_up", "rides-up"), (0.9, "hangs", "hangs-normally"),
                                 (0.45, None, "unclear"), (0.3, "hangs", "rides-up (cross-check disagrees: hangs-normally)"),
                                 (None, "rides_up", "rides-up (camera only)"), (None, "unclear", "loaded, needs eyes"),
                                 (None, "indeterminate", "loaded, needs eyes"), (0.9, "unclear", "hangs-normally"),
                                 (None, False, "loaded, needs eyes")):
            got = decide_verdict(vspec, W, vsteps(probe, cam))["verdict"]
            ok(got == want, f"verdict: probe {probe}, camera {cam!r} -> {got!r} (want {want!r})")
        got = decide_verdict(vspec, W, vsteps(0.3, "rides_up", probe_ok=False))["verdict"]
        ok(got == "rides-up (camera only)", f"verdict: a probe that failed is no primary -> {got!r}")
        got = decide_verdict(vspec, {"world": False, "launch_outcome": "hang"}, vsteps(0.3, "rides_up"))["verdict"]
        ok(got == "hang", "verdict: the outcome comes first (launch hang)")
        got = decide_verdict(vspec, {"world": True, "launch_outcome": "reached", "exit_outcome": "crash"}, vsteps(None, None))["verdict"]
        ok(got == "crash", "verdict: no reading and a crash at the end -> crash")
        ok(guard_run_dir(os.path.join(REPO, "x")) is not None, "guard: a run folder inside the repo is refused")
        _la = os.environ.get("LOCALAPPDATA")
        ok(under_appdata(default_run_root()) is None
           and (not _la or under_appdata(os.path.join(_la, "x")) == "LOCALAPPDATA")
           and under_appdata(os.path.join(tempfile.gettempdir(), "x")) is None,
           f"run root: the default is outside AppData ({scrub(default_run_root())}); %LOCALAPPDATA% is "
           f"recognised, %TEMP% under it is not (it isn't redirected)")

        # ---- the standing median, unit by unit (the scenarios below take it end to end)
        udir = os.path.join(tmp, "units")
        os.makedirs(udir)
        rows, ph, _ = kilt_fixture(0.8, 0.5)

        def sfile(name, doc):
            p = os.path.join(udir, name)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            return p

        good = sfile("good.json", {"samples": rows, "sample_columns": list(SAMPLE_COLUMNS)})

        def dsteps(pj=None, dj=None, drive_exit=0, **probe):
            pj = dict({"samples_t0_epoch": T0_EPOCH, "samples_file": good, "rest": {"hem_drop_m": REST_DROP}}, **probe) if pj is None else pj
            out = [] if pj is False else [{"kind": "in_world", "tool": "grb_memprobe.py", "status": "ran", "ok": True,
                                           "exit": 0, "json": pj}]
            if dj is not False:
                out.append({"kind": "in_world", "tool": "grb_drive.py", "status": "ran", "ok": drive_exit == 0,
                            "exit": drive_exit, "error": None if drive_exit == 0 else "focus lost",
                            "json": {"phases": ph} if dj is None else dj})
            return out

        vb = vseg["verdict"]
        d = derive_standing(vb, dsteps())
        ok(d["case"] == "standing" and d["why_not"] is None and d["drive_aborted"] is False and d["standing"]["n"] == 70
           and d["standing"]["median"] == 0.8
           and d["standing"]["rest"] == {"hem_drop_m": REST_DROP, "sign": 1, "sign_given": False, "axis": None, "ratio": None},
           f"standing: four phases, 0.5 s skipped each -> n 70, median 0.8, a missing rest.sign taken as +1 ({d})")
        walk_only = {"phases": [{"name": "walk", "start_epoch": T0_EPOCH, "end_epoch": T0_EPOCH + 21}]}
        for why, case, use, steps in (
                ("the probe is missing", "probe-missing", "whole-run", dsteps(pj=False)),
                ("no drive: the maintainer moved the operator", "no-drive", "whole-run", dsteps(dj=False)),
                ("drive ran but reached no phases (abort before motion?)", "no-phases", "unjudged", dsteps(dj={"steps": []})),
                ("drive ran but reached no phases", "no-phases", "unjudged", dsteps(dj={"phases": []}, drive_exit=1)),
                ("no samples_t0_epoch in grb_memprobe.py's JSON", "untimed", "unjudged",
                 dsteps(pj={"samples_file": good, "rest": {"hem_drop_m": REST_DROP}})),
                ("no samples_t0_epoch in grb_memprobe.py's JSON (null: a failed locate?)", "untimed", "unjudged",
                 dsteps(samples_t0_epoch=None)),
                ("no samples_file in grb_memprobe.py's JSON (null: a failed locate?)", "untimed", "unjudged",
                 dsteps(samples_file=None)),
                ("rest.sign in grb_memprobe.py's JSON is 0", "untimed", "unjudged",
                 dsteps(rest={"hem_drop_m": REST_DROP, "sign": 0})),
                ("the samples file's sample_columns", "untimed", "unjudged",
                 dsteps(samples_file=sfile("nocol.json", {"samples": rows, "sample_columns": ["t_s", "z"]}))),
                ("too few standing samples: 0 < min_samples 20; the drive reached none of", "too-few", "unjudged",
                 dsteps(dj=walk_only))):
            d = derive_standing(vb, steps)
            ok((d["why_not"] or "").startswith(why) and d["case"] == case and d["use"] == use,
               f"standing not used: {d['case']}/{d['use']}, {d['why_not']!r} (want {case}/{use}, {why!r}...)")
        d = derive_standing(vb, dsteps(pj={"samples_file": good, "rest": {"hem_drop_m": REST_DROP}}))
        ok("null" not in d["why_not"], "standing: an absent samples_t0_epoch is not called a null")
        d = derive_standing(vb, dsteps(drive_exit=1))
        ok(d["case"] == "standing" and d["drive_aborted"] is True and d["standing"]["drive_aborted"] is True
           and "drive aborted (grb_drive.py exit 1: focus lost)" == d["detail"],
           f"standing: an aborted drive with phases is still judged, and says so ({d['detail']!r})")
        # e: the probe could not time its samples while the drive has phases -> unclear, no fallback
        v = decide_verdict(vseg, W, dsteps(samples_t0_epoch=None, stats={"ratio_to_rest": {"median": 0.8}}))
        ok(v["verdict"] == "unclear" and "(null: a failed locate?)" in v["why"]
           and "the whole-run median 0.8 is reported, not used" in v["why"] and v["primary"]["basis"] == "unjudged",
           f"verdict: an untimed probe is unjudged, not the whole run's 0.8 -> {v['verdict']!r}: {v['why']}")
        v = decide_verdict(vseg, W, dsteps(dj={"phases": [], "metric": {"verdict": "hangs"}},
                                           stats={"ratio_to_rest": {"median": 0.8}}))
        ok(v["verdict"] == "unclear" and "shown, not used" in v["why"],
           f"verdict: an unjudged run never becomes 'camera only' -> {v['verdict']!r}: {v['why']}")
        v = decide_verdict(vseg, W, dsteps(dj=False, stats={"ratio_to_rest": {"median": 0.8}}))
        ok(v["verdict"] == "hangs-normally" and v["why"].startswith("no drive: the maintainer moved the operator; whole-run median 0.8"),
           f"verdict: no drive -> the whole-run median decides -> {v['verdict']!r}: {v['why']}")
        # layer 3's --up -z: the hem sits above the waist on the flipped axis, rest.sign -1 turns it back
        flipped = sfile("flipped.json", {"samples": [[r[0], None, None] if r[1] is None else [r[0], 2.0 - r[1], 1.0] for r in rows],
                                         "sample_columns": list(SAMPLE_COLUMNS)})
        d = derive_standing(vb, dsteps(samples_file=flipped, rest={"hem_drop_m": REST_DROP, "sign": -1, "axis": "-z",
                                                                   "ratio": "sign * (waist_z - hem_z) / hem_drop_m"}))
        ok(d["why_not"] is None and d["standing"]["median"] == 0.8 and d["standing"]["rest"]["sign"] == -1
           and d["standing"]["rest"]["axis"] == "-z" and d["standing"]["rest"]["ratio"].startswith("sign *"),
           f"standing: rest.sign -1 applied, axis and formula recorded ({d['standing']})")
        swapped = sfile("swapped.json", {"samples": [[r[0], r[2], r[1]] for r in rows], "sample_columns": ["t_s", "waist_z_m", "hem_z_m"]})
        d = derive_standing(vb, dsteps(samples_file=swapped))
        ok(d["why_not"] is None and d["standing"]["median"] == 0.8, "standing: rows read by sample_columns, not by position")
        srows, sph, _ = kilt_fixture(0.8, 0.5, phases=SHORT_PHASES, swing=0.1)
        no_skip = standing_stats(srows, T0_EPOCH, REST_DROP, sph, STANDING, 0)
        skip = standing_stats(srows, T0_EPOCH, REST_DROP, sph, STANDING, 0.5)
        ok(no_skip["n"] == 40 and 0.3 < no_skip["median"] < 0.6 and skip["n"] == 20 and skip["median"] == 0.8,
           f"standing: without the skip the swing drags the median to {no_skip['median']}; with it {skip['median']}")

        # ---- the shipped run specs (tools/harness/*.run.json) load: a spec error or warning would
        # stop or muddy a real run, and nothing else exercises them before one
        hdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness")
        shipped = sorted(f for f in os.listdir(hdir) if f.endswith(".run.json")) if os.path.isdir(hdir) else []
        ok("s1a.run.json" in shipped, f"shipped run specs found: {shipped}")
        for f in shipped:
            try:
                sp, sw = load_spec(os.path.join(hdir, f))
                ok(not sw, f"shipped spec {f} loads without warnings: {sw}")
            except SpecError as e:
                ok(False, f"shipped spec {f} loads: {e}")
        ok(60.0 <= READY_TIMEOUT_S <= PROBE_LOCATE_S,
           f"the default ready wait is {READY_TIMEOUT_S:g} s: at least 60 (a fresh launch's locate took 30.9 s), "
           f"and no more than the probe's locate allowance ({PROBE_LOCATE_S:g} s)")
        for f in shipped:
            try:
                sp, _sw = load_spec(os.path.join(hdir, f))
            except SpecError:
                continue
            pr = sp["in_world"].get("probe")
            if pr and pr["ready_file"]:
                ok(pr["ready_timeout"] >= 60.0, f"shipped spec {f}: the probe's ready wait is {pr['ready_timeout']:g} s, at least 60")
        for f in ("s1a-pad.run.json", "vanilla-pad.run.json"):
            if f not in shipped:
                continue
            sp, _sw = load_spec(os.path.join(hdir, f))
            iw = sp["in_world"]
            steps_ = list((sp["to_world"] or {}).values()) + list(iw.values())
            ok(sp["to_world"] is not None and sp["steam_input"] == "off" and bool(sp["pins"])
               and all(not s_["optional"] for s_ in steps_) and iw.get("prepare") is not None
               and all("--take-focus" in iw[r]["args"] for r in ("prepare", "drive"))
               and "--take-focus" in sp["to_world"]["path"]["args"]
               and not any(iw[r].get("cue_before") or iw[r].get("cue_after") for r in iw)
               and sp["verdict"].get("segments", {}).get("from") == "grb_drive.py"
               and sp["putin"] is (f == "s1a-pad.run.json")
               and all(_flag_value(st_["args"], "--deadline-s") is not None
                       and _flag_value(st_["args"], "--deadline-s") < step_bound(st_, sp["bounds"])
                       for st_ in (sp["to_world"]["path"], iw["prepare"], iw["drive"])),
               f"{f}: unattended: await-game and the path, prepare, a drive that takes focus, every step required, "
               f"no cues, Steam Input off, layer 2 pinned; path, prepare and drive each stop themselves "
               f"(--deadline-s under the bound); judged on the standing phases"
               + ("" if f == "s1a-pad.run.json" else "; nothing put in"))
        for f in ("s1a-bg.run.json", "vanilla-bg.run.json"):
            if f not in shipped:
                continue
            sp, _sw = load_spec(os.path.join(hdir, f))
            iw, tw_ = sp["in_world"], sp["to_world"] or {}
            every = list(tw_.values()) + list(iw.values()) + ([sp["end"]] if sp["end"] else [])
            ok(tw_ and "--background" in tw_["await"]["args"] and "--background" in tw_["path"]["args"]
               and not any("--take-focus" in st_["args"] for st_ in every)
               and "--observe-only" in iw["prepare"]["args"] and "drive" not in iw and "probe" in iw
               and not iw["probe"]["ready_file"] and not any(st_["optional"] for st_ in every)
               and not any(iw[r].get("cue_before") or iw[r].get("cue_after") for r in iw)
               and sp["steam_input"] == "off" and bool(sp["pins"])
               and "tools/paths/launch-to-world-bg.json" in sp["pins"]["files"]
               and _flag_value(tw_["path"]["args"], "--deadline-s") is not None
               and _flag_value(tw_["path"]["args"], "--deadline-s") < step_bound(tw_["path"], sp["bounds"])
               and not sp["verdict"].get("segments") and not sp["verdict"].get("cross_check")
               and sp["putin"] is (f == "s1a-bg.run.json"),
               f"{f}: the background route: await-game and the path with --background, no --take-focus anywhere, "
               f"prepare observing only, the probe alone (no drive, no ready file, no cues), every step required, "
               f"Steam Input off, layer 2's bg path pinned, the path stopping itself under its bound, judged on the "
               f"whole-run median" + ("" if f == "s1a-bg.run.json" else "; nothing put in"))
        # lane 2B (Hill, R1, R2) and lane 4 on the pad route: S1a-pad's route and pins, no verdict block
        ref_ = load_spec(os.path.join(hdir, "s1a-pad.run.json"))[0] if "s1a-pad.run.json" in shipped else None
        for f in ("lane2b-hill-pad.run.json", "lane2b-r1-pad.run.json", "lane2b-r2-pad.run.json", "lane4-pad.run.json"):
            if f not in shipped:
                continue
            sp, _sw = load_spec(os.path.join(hdir, f))
            iw, tw_ = sp["in_world"], sp["to_world"] or {}
            b2 = f.startswith("lane2b-")
            every = list(tw_.values()) + list(iw.values()) + ([sp["end"]] if sp["end"] else [])
            ok(bool(tw_) and sp["putin"] is True and sp["verdict"] is None and sp["steam_input"] == "off"
               and bool(sp["pins"]) and not any(st_["optional"] for st_ in every)
               and (ref_ is None or (sp["pins"]["files"] == ref_["pins"]["files"]
                                     and tw_["path"]["args"] == ref_["to_world"]["path"]["args"]
                                     and tw_["await"]["args"] == ref_["to_world"]["await"]["args"]
                                     and sp["end"]["args"] == ref_["end"]["args"]))
               and (sorted(iw) == ["drive", "prepare"] and "kilt-motion" in iw["drive"]["args"] if b2 else iw == {})
               and all("--take-focus" in iw[r]["args"] and _flag_value(iw[r]["args"], "--deadline-s") is not None
                       and _flag_value(iw[r]["args"], "--deadline-s") < step_bound(iw[r], sp["bounds"]) for r in iw)
               and os.path.basename(sp["hooks"]) == (f.replace("-pad.run.json", ".hooks.json") if b2
                                                     else "lane4.hooks.json"),
               f"{f}: S1a-pad's route and layer-2 pins, every step required, no verdict block ('loaded, needs "
               f"eyes'), its own hooks file; "
               + ("prepare, then kilt-motion for its frames, no probe" if b2 else "nothing in the world"))

        if "t1-pad.run.json" in shipped and ref_ is not None:
            sp, _sw = load_spec(os.path.join(hdir, "t1-pad.run.json"))
            pr, rp = sp["in_world"]["probe"], ref_["in_world"]["probe"]
            av = pr["args"]
            ok(sp["putin"] is True and os.path.basename(sp["hooks"]) == "lane2a-t1.hooks.json"
               and sp["pins"]["files"] == ref_["pins"]["files"] and sp["to_world"] == ref_["to_world"]
               and sp["end"] == ref_["end"] and sp["steam_input"] == "off"
               and {r: sp["in_world"][r] for r in ("prepare", "drive")} == {r: ref_["in_world"][r] for r in ("prepare", "drive")}
               and {k: v for k, v in sp["verdict"].items() if k != "note"} == {k: v for k, v in ref_["verdict"].items() if k != "note"}
               and av[:2] == ["--mem-mb", "1024"] and av[2:7] == rp["args"][:5] and "--slots" in av
               and av.count("--asset-cloth") == 2 and av[av.index("--cloth") + 1] == av[av.index("--asset-cloth") + 1]
               and pr["ready_file"] and pr["ready_timeout"] == 75 and step_bound(pr, sp["bounds"]) == 240
               and "ASSET" in (sp["verdict"].get("note") or ""),
               "t1-pad.run.json: S1a-pad with T1's hooks and layer 3's one-call T1 probe (--cloth T1F --slots, "
               "--asset-cloth T1F and S1F, ready 75 s, bound 240 s); route, pins, prepare, drive, rules and "
               "segments unchanged; the verdict note says the asset block, not the verdict line, proves T1 loaded")

        def hooks_of(name):
            p = os.path.join(hdir, name)
            return read_json(p) if os.path.isfile(p) else None

        def sha_on(doc, stage, suffix):
            return {c["expect"].upper() for c in (doc.get("checks") or {}).get(stage, [])
                    if c.get("kind") == "sha256" and c["path"].lower().endswith(suffix)}

        l4 = hooks_of("lane4.hooks.json")
        for a2 in ("lane2a-s1.hooks.json",):          # T1 moved to the modded baseline (2026-12-05), below
            s1h = hooks_of(a2)
            if not (l4 and s1h):
                continue
            p01 = "\\datapc_patch_01.forge"
            v4 = sha_on(l4, "start", p01)
            ok(len(v4) == 1 and v4 == sha_on(s1h, "start", p01) and not (sha_on(s1h, "launch", p01) & v4)
               and len(sha_on(s1h, "launch", p01)) == 1
               and sha_on(l4, "end", p01) == v4 == sha_on(s1h, "end", p01)
               and sha_on(l4, "start", "\\backup\\datapc_patch_01.forge") == v4,
               f"lane 4 and {a2} share DataPC_patch_01: both start only from its one vanilla hash (the 2A put-in "
               f"changes it to its own launch hash, lane 4's DB repack changes it too) and both end on it, so each "
               f"refuses while the other is in; lane 4's start also checks the backup its take-out copies back")
        t1h = hooks_of("lane2a-t1.hooks.json")
        if t1h:
            # T1 on the modded baseline (2026-12-05): forges only, exact hashes; start and end are the modded
            # profile, in the install and in D:\GRB_Profiles\modded (the take-out's source)
            hk_ = t1h["hooks"]
            p01, b2 = "\\datapc_patch_01.forge", "\\datapc_tgt_worldmap_bootstrap_split_patch_01.forge"
            st1, en1, la1 = (sha_on(t1h, s_, p01) for s_ in ("start", "end", "launch"))
            ok(not t1h.get("hold") and set(hk_) == {"putin", "takeout"}
               and hk_["putin"]["runbook"] == hk_["takeout"]["runbook"]
               and hk_["putin"]["runbook"].lower().endswith("\\t1_modded_repacked\\readme.md")
               and all(h_["prelude"].get("heading") == "Variables" and "runbook" not in h_["prelude"]
                       and h_["prelude"].get("assignments_only") is True for h_ in hk_.values())
               and all(c["kind"] == "sha256" for st_ in ("start", "launch", "end") for c in t1h["checks"][st_])
               and len(st1) == 1 and st1 == en1 and la1 and not (la1 & st1)
               and "754F960E5E7F89E136A7400AE494CBFC596F06162BA1EFC1F3B029F9ECC98D75" not in st1
               and sha_on(t1h, "start", "\\grb_profiles\\modded" + p01) == st1
               and sha_on(t1h, "start", b2) == sha_on(t1h, "end", b2) and len(sha_on(t1h, "launch", b2)) == 1,
               "lane2a-t1 on the modded baseline: not held; put-in and take-out are T1_modded_repacked's README "
               "blocks with its own Variables prelude; forges only (every check an exact hash, no IN SYNC); start "
               "and end are the modded patch_01 (not vanilla), also checked at the take-out's source in "
               "GRB_Profiles\\modded; launch is T1's")
        if "t1-bg.run.json" in shipped and "t1-pad.run.json" in shipped and "s1a-bg.run.json" in shipped:
            tb, tp, sb = (load_spec(os.path.join(hdir, f))[0] for f in ("t1-bg.run.json", "t1-pad.run.json",
                                                                         "s1a-bg.run.json"))
            ok(os.path.basename(tb["hooks"]) == "lane2a-t1.hooks.json" and tb["to_world"] == sb["to_world"]
               and tb["in_world"]["prepare"] == sb["in_world"]["prepare"] and "drive" not in tb["in_world"]
               and tb["in_world"]["probe"]["args"] == tp["in_world"]["probe"]["args"]
               and not tb["in_world"]["probe"]["ready_file"]
               and step_bound(tb["in_world"]["probe"], tb["bounds"]) == 240 and tb["pins"] == sb["pins"]
               and {k: v for k, v in tb["verdict"].items() if k != "note"}
               == {k: v for k, v in sb["verdict"].items() if k != "note"}
               and "ASSET" in (tb["verdict"].get("note") or ""),
               "t1-bg.run.json: s1a-bg's background route and verdict, T1's hooks and t1-pad's probe (alone, no "
               "ready file, bound 240 s); the verdict note says the asset block proves T1 loaded")
            ok(all(all(k in (s_["verdict"].get("note") or "") for k in ("O1", "O2", "O3", "O3C", "O4B", "JITTER", "O5"))
                   for s_ in (tb, tp)),
               "t1-pad and t1-bg carry layer 3's outcome table as amended for polarity (2026-12-06): O1, O2, O3, "
               "O3C, O4B, the jitter row and O5 in each verdict note")
        # one layer-2 pin per route (2026-12-06): every pad spec pins the same files, every background spec the
        # same files, so a re-pin can't leave one behind (SylG5's copy sat at 87629c9 when the rest moved on)
        by_route = {}
        for f in shipped:
            sp_ = load_spec(os.path.join(hdir, f))[0]
            if sp_["pins"] and sp_["to_world"]:
                rt = "bg" if "--background" in sp_["to_world"]["path"]["args"] else "pad"
                by_route.setdefault(rt, {}).setdefault(json.dumps(sp_["pins"]["files"], sort_keys=True), []).append(f)
        ok(all(len(v) == 1 for v in by_route.values())
           and all(("tools/paths/launch-to-world-bg.json" in json.loads(next(iter(v)))) == (rt == "bg")
                   for rt, v in by_route.items()),
           f"every shipped spec on a route pins the same layer-2 files ({', '.join(f'{rt}: {sum(len(x) for x in v.values())} specs' for rt, v in sorted(by_route.items()))}), "
           f"and each route pins its own path")
        # T1' (2026-12-06): layer 3's test that discriminates (22355ef), built by layer 4 (71b8fa8). t1-pad / t1-bg
        # with T1''s hooks and T1' in the probe's references; everything else is T1's
        t1p_files = ("t1prime-pad.run.json", "t1prime-bg.run.json", "t1-pad.run.json", "t1-bg.run.json")
        if all(f in shipped for f in t1p_files):
            pp_, pb_, tp_, tb_ = (load_spec(os.path.join(hdir, f))[0] for f in t1p_files)

            def refs_of(sp_):
                a_ = sp_["in_world"]["probe"]["args"]
                return a_[a_.index("--cloth") + 1], [a_[k + 1] for k, x in enumerate(a_) if x == "--asset-cloth"]

            def flags_of(sp_):
                pr_ = sp_["in_world"]["probe"]
                return ([x for x in pr_["args"] if not x.lower().endswith(".data")],
                        {k: v for k, v in pr_.items() if k not in ("args", "note")})

            c_, ac_ = refs_of(pp_)
            ok(all(os.path.basename(s_["hooks"]) == "lane2a-t1prime.hooks.json" for s_ in (pp_, pb_))
               and all(a[k] == b[k] for a, b in ((pp_, tp_), (pb_, tb_)) for k in ("to_world", "pins", "end", "steam_input"))
               and {r: pp_["in_world"][r] for r in ("prepare", "drive")} == {r: tp_["in_world"][r] for r in ("prepare", "drive")}
               and pb_["in_world"]["prepare"] == tb_["in_world"]["prepare"] and "drive" not in pb_["in_world"]
               and all({k: v for k, v in a["verdict"].items() if k != "note"}
                       == {k: v for k, v in b["verdict"].items() if k != "note"} for a, b in ((pp_, tp_), (pb_, tb_)))
               and flags_of(pp_) == flags_of(tp_) and flags_of(pb_) == flags_of(tb_)
               and pb_["in_world"]["probe"]["args"] == pp_["in_world"]["probe"]["args"]
               and c_.lower().endswith("\\t1prime\\datapc_patch_01\\1_-_cloth_ftp_kilt.data")
               and ac_ == [c_, refs_of(tp_)[0]],
               "t1prime-pad / t1prime-bg: t1-pad / t1-bg with lane2a-t1prime's hooks and T1' in the probe (--cloth "
               "T1'F, --asset-cloth T1'F then T1F); route, pins, prepare, drive, end, the probe's flags and bound, and "
               "the verdict rules unchanged")
            ok(all(all(k in (s_["verdict"].get("note") or "") for k in ("O1'", "O2'", "O3'", "BLOW-UP", "O5", "ASSET",
                                                                         "1,530", "784"))
                   for s_ in (pp_, pb_)),
               "t1prime-pad and t1prime-bg carry layer 3's T1' outcome table (22355ef): O1', O2', O3', the blow-up row "
               "and O5, with the asset block's expected counts against T1 (1,530) and S1 (784)")
        t1ph, t1h_ = hooks_of("lane2a-t1prime.hooks.json"), hooks_of("lane2a-t1.hooks.json")
        if t1ph and t1h_:
            hp_ = t1ph["hooks"]
            q1, q2 = "\\datapc_patch_01.forge", "\\datapc_tgt_worldmap_bootstrap_split_patch_01.forge"
            ok(not t1ph.get("hold") and set(hp_) == {"putin", "takeout"}
               and hp_["putin"]["runbook"] == hp_["takeout"]["runbook"]
               and hp_["putin"]["runbook"].lower().endswith("\\t1prime_modded_repacked\\readme.md")
               and all(h_["prelude"] == t1h_["hooks"][k]["prelude"] for k, h_ in hp_.items())
               and t1ph["checks"]["start"] == t1h_["checks"]["start"] and t1ph["checks"]["end"] == t1h_["checks"]["end"]
               and all(c["kind"] == "sha256" for c in t1ph["checks"]["launch"])
               and all(len(sha_on(t1ph, "launch", q)) == 1
                       and not (sha_on(t1ph, "launch", q) & (sha_on(t1h_, "launch", q) | sha_on(t1h_, "start", q)))
                       for q in (q1, q2)),
               "lane2a-t1prime: lane2a-t1's start and end checks (the modded profile, so each refuses while the other's "
               "test is in), T1prime_modded_repacked's README blocks with its own Variables prelude, and launch hashes "
               "that are neither T1's nor the modded profile's")
        # the copy-in put-ins from layer 4's <step>_repacked folders: their variables come from the runbook
        # in the repo, and check launch pins the exact forge the block copies in
        for hf, fx in (("lane2b-hill.hooks.json", "\\datapc_resources_patch_01.forge"),
                       ("lane2b-r1.hooks.json", "\\datapc_resources_patch_01.forge"),
                       ("lane4.hooks.json", "\\datapc_patch_01.forge")):
            d = hooks_of(hf)
            if not d or "putin" not in (d.get("hooks") or {}):
                continue
            pu = d["hooks"]["putin"]
            ok(pu["runbook"].lower().endswith("_repacked\\readme.md")
               and (pu.get("prelude") or {}).get("runbook") == "<repo>\\meta\\next-session.md"
               and pu["prelude"].get("assignments_only") is True and len(sha_on(d, "launch", fx)) == 1
               and not (sha_on(d, "launch", fx) & sha_on(d, "start", fx)),
               f"{hf}: the put-in is a <step>_repacked README block with next-session.md's variables, and check "
               f"launch pins one forge hash that is not the start's")
        for s_ in ("hill", "r1", "r2"):
            d = hooks_of(f"lane2b-{s_}.hooks.json")
            if d:
                # step 0 is a fresh re-extract into $XR (since 2026-12-05 mods-restore's archive step removes the
                # pre-update folder, so nothing is moved aside): IN SYNC refuses on the old folder, a missing one
                # (forge_inspect exits 1) or one out of step
                c0 = (d["checks"].get("start") or [{}])[0]
                ok(c0.get("kind") == "sync" and "runbook step 0" in c0.get("about", "")
                   and c0["folder"].lower().endswith("\\extracted\\datapc_resources_patch_01.forge")
                   and not any("stale-pre" in json.dumps(c) for c in d["checks"]["start"]),
                   f"lane2b-{s_}: check start's first item is runbook step 0, $XR IN SYNC with the live forge "
                   f"(refuses on the pre-update folder or none); no check waits for a moved-aside folder")
        b2h = [hooks_of(f"lane2b-{s_}.hooks.json") for s_ in ("hill", "r1", "r2")]
        if all(b2h):
            fr = "\\datapc_resources_patch_01.forge"
            v2 = sha_on(b2h[0], "start", fr)
            ok(len({json.dumps(d["hooks"]["takeout"], sort_keys=True) for d in b2h}) == 1
               and all(len(v2) == 1 and sha_on(d, "start", fr) == v2 == sha_on(d, "end", fr)
                       and sha_on(d, "start", "\\live_backup" + fr) == v2 for d in b2h),
               "lane 2B's three hooks files share one take-out, start and end on the vanilla Resources patch, and "
               "check the live_backup copy the take-out restores before anything goes in")

        if "s1a.run.json" in shipped:
            sp0, _sw = load_spec(os.path.join(hdir, "s1a.run.json"))
            ok("drive" not in sp0["in_world"] and sp0["to_world"] is None,
               "s1a.run.json stays self-paced: no drive, no unattended route")

        # ---- the scenarios: independent, so they run four at a time (each fake is a Python start)
        blocks = []

        def block(fn):
            blocks.append(fn)
            return fn

        # ---- the brief's scenarios
        @block
        def _():
            n = "happy"
            res, code, calls, H = scenario(n)
            expect(n, res, code, calls, H, 0, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            ok(res["outcome"] == "completed" and res["install"] == "restored" and res["verdict"] == "rides-up",
               f"{n}: completed, restored, verdict {res['verdict']!r} (probe and camera agree)")
            ok(res["verdict_primary"]["basis"] == "standing" and res["verdict_primary"]["value"] == 0.1
               and res["verdict_cross_check"]["mapped"] == "rides-up", f"{n}: the report shows both readings")
            wl = argv_of(calls, WL)
            ok(all(x in wl for x in ("--launch", "steam", "--until", "world", "--kill-on-hang", "--takeout-after", "never", G))
               and wl[wl.index("--run-dir") + 1] == os.path.join(res["run_dir"], "watch"), f"{n}: the launch watch's argv")
            mp, dr = argv_of(calls, "grb_memprobe kilt"), argv_of(calls, "grb_drive run kilt-motion")
            ok(mp[mp.index("--pid") + 1] == "4242" and dr[dr.index("--pid") + 1] == "4242" and "--granted" in dr and "--granted" in mp,
               f"{n}: the in-world tools get --pid 4242, --run-dir and --granted")
            ok(argv_of(calls, _k("hook run putin"))[-4:] == ["--granted", G, "--run-dir", os.path.join(res["run_dir"], "putin")],
               f"{n}: hook run putin gets --granted and --run-dir")
            ok(FOCUS_LINE in H.said and not any("please quit" in s for s in H.said), f"{n}: the focus line, and no ask to quit")
            ok(all(os.path.isfile(r["stderr_log"]) for r in H.steps if r["status"] == "ran"), f"{n}: every call's stderr is teed to <step>.stderr.log")
            with open(os.path.join(res["run_dir"], "probe.stderr.log"), encoding="utf-8") as f:
                ok("fake grb_launch_watch probe" in f.read(), f"{n}: the pre-flight probe's stderr reached its log")

        @block
        def _():
            n = "hang-at-launch"
            res, code, calls, H = scenario(n, {WL: {"exit": 1, "error": "hang", "json": {
                "outcome": "hang", "phase": "splash", "hang_rule": "splash-timeout", "killed": True, "alive": False, "pid": 4242}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + OUT)
            ok(res["verdict"] == "hang" and res["outcome"] == "hang" and res["install"] == "restored", f"{n}: verdict hang, restored")

        @block
        def _():
            n = "putin-fails"
            res, code, calls, H = scenario(n, {_k("hook run putin"): {"exit": 1, "error": "the block failed"}})
            expect(n, res, code, calls, H, 1, PRE + [_k("hook run putin")] + OUT)
            ok(res["outcome"] == "putin-failed" and res["takeout"]["ran"], f"{n}: putin-failed, take-out ran")

        @block
        def _():
            n = "check-launch-fails"
            res, code, calls, H = scenario(n, {_k("check launch"): {"exit": 1, "error": "NOT IN SYNC"}})
            expect(n, res, code, calls, H, 1, PRE + PUT + OUT)
            ok(res["outcome"] == "launch-check-failed" and WL not in [c["key"] for c in calls], f"{n}: no watch")

        @block
        def _():
            n = "still-alive-at-end"
            res, code, calls, H = scenario(n, {QUIT: {"exit": 1, "error": "still_running", "json": {"aborted": "still_running"}},
                                               WX: {"exit": 1, "error": "timeout", "json": {"outcome": "timeout", "phase": "world?",
                                                                                            "alive": True}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT, WX])
            ok(res["outcome"] == "test-still-in" and not res["takeout"]["ran"] and any("please quit" in s for s in H.said),
               f"{n}: the maintainer was asked, then test-still-in, no take-out")

        @block
        def _():
            n = "check-start-fails"
            res, code, calls, H = scenario(n, {_k("check start"): {"exit": 1, "error": "not vanilla"}})
            expect(n, res, code, calls, H, 1, PRE)
            ok(res["outcome"] == "preflight-failed" and not res["putin_ran"], f"{n}: preflight-failed, no put-in")

        @block
        def _():
            n = "pin-mismatch"
            res, code, calls, H = scenario(n, {_k("hook show takeout"): {"exit": 5, "error": "pin mismatch", "json": {"match": False}}})
            expect(n, res, code, calls, H, 5, [_k("probe"), _k("hook show putin"), _k("hook show takeout")])

        @block
        def _():
            n = "no-granted"
            res, code, calls, H = scenario(n, granted=None)
            expect(n, res, code, calls, H, 5, [], reports=False)
            ok(res["run_dir"] is None and not os.listdir(os.path.join(tmp, "calls", n)), f"{n}: no calls, no run folder")

        @block
        def _():
            n = "bound-exceeded"
            res, code, calls, H = scenario(n, {PROBE: {"sleep": 8}}, edit=lambda s: s["in_world"]["probe"].update(bound=0.5))
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            r = rec(H, "grb_memprobe")
            ok(r.get("stopped_by_orchestrator") is True and r["seconds"] < 6 and r["kill"]["cmd"][:3] == ["taskkill", "/PID", str(r["kill"]["cmd"][2])]
               and "/IM" not in r["kill"]["cmd"], f"{n}: stopped by PID after {r.get('seconds')} s, recorded")
            ok(res["install"] == "restored" and res["verdict"] == "rides-up (camera only)", f"{n}: the run went on to the take-out; {res['verdict']!r}")

        @block
        def _():
            n = "optional-missing"
            res, code, calls, H = scenario(n, tools=lwonly)
            expect(n, res, code, calls, H, 0, PRE + PUT + [WL, WX] + OUT)
            ok(res["verdict"] == "loaded, needs eyes" and sum("tool not on this branch" in x for x in res["notes"]) == 3
               and any("please quit" in s for s in H.said) and FOCUS_LINE not in H.said,
               f"{n}: three skips noted, the maintainer asked to quit, verdict {res['verdict']!r}")

        @block
        def _():
            n = "takeout-refused-grb-alive"
            res, code, calls, H = scenario(n, {_k("probe"): [_CLEAN_PROBE, {"json": dict(_CLEAN_PROBE["json"], running={"grb": [4242], "atk": []})}]})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT, _k("probe")])
            ok(res["outcome"] == "test-still-in" and res["verdict"] == "rides-up", f"{n}: test-still-in, the verdict still stands")

        # ---- the coordinator's verdict cases (agree is the happy path)
        @block
        def _():
            n = "verdict-disagree"
            res, code, calls, H = scenario(n, {DRIVE: dict(happy[DRIVE], json=dict(happy[DRIVE]["json"], metric={"verdict": "hangs"}))})
            expect(n, res, code, calls, H, 0, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            ok(res["verdict"] == "rides-up (cross-check disagrees: hangs-normally)", f"{n}: {res['verdict']!r}")

        @block
        def _():
            n = "verdict-camera-only"
            res, code, calls, H = scenario(n, {PROBE: {"exit": 1, "error": "the kilt's cloth was not found", "ready_after": None}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            ok(res["verdict"] == "rides-up (camera only)", f"{n}: {res['verdict']!r}")
            ok(res["in_world"]["probe_exited_before_ready"] is True and not res["probe_not_ready"],
               f"{n}: the probe exited before its ready file, recorded; the drive still ran")

        # ---- the coordinator's ready-file cases
        @block
        def _():
            n = "probe-ready-delayed"
            res, code, calls, H = scenario(n, {PROBE: dict(happy[PROBE], ready_after=0.6)})
            expect(n, res, code, calls, H, 0, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            iw = res["in_world"]
            with open(iw["ready_file"], encoding="utf-8") as f:
                ready_ns = int(f.read())
            drive_ns = next(c["t"] for c in calls if c["key"] == DRIVE)
            ok(iw["probe_ready"] is True and iw["ready_after_s"] >= 0.5 and drive_ns > ready_ns,
               f"{n}: the drive started {(drive_ns - ready_ns) / 1e9:.2f} s after the ready file (ready at +{iw['ready_after_s']} s)")
            mp = argv_of(calls, PROBE)
            ok(mp[mp.index("--ready-file") + 1] == os.path.join(res["run_dir"], "grb_memprobe", "ready"),
               f"{n}: the probe got --ready-file <its run-dir>\\ready")

        @block
        def _():
            # no ready_timeout in the spec: the drive waits the default 60 s for the ready file, counted
            # from the probe's start; the report records the wait, and plan says it
            n = "probe-ready-default-wait"
            drop = lambda s: s["in_world"]["probe"].pop("ready_timeout", None)
            res, code, calls, H = scenario(n, {PROBE: dict(happy[PROBE], ready_after=0.6)}, edit=drop)
            iw = res.get("in_world") or {}
            drive_ns = next((c["t"] for c in calls if c["key"] == DRIVE), 0)
            with open(iw["ready_file"], encoding="utf-8") as f:
                ready_ns = int(f.read())
            ok(code == 0 and iw.get("ready_timeout_s") == READY_TIMEOUT_S == 60.0 and iw["probe_ready"] is True
               and drive_ns > ready_ns and "(waited up to 60 s)" in open(os.path.join(res["run_dir"], "report.md"),
                                                                        encoding="utf-8").read(),
               f"{n}: with no ready_timeout the drive waited for the ready file under the 60 s default: "
               f"ready_timeout_s {iw.get('ready_timeout_s')}, ready at +{iw.get('ready_after_s')} s")
            res, code, calls, H = scenario(n + "-plan", edit=drop, cmd="plan")
            note = next((st.get("note") or "" for st in res.get("steps", []) if st["tool"] == "grb_memprobe.py"), "")
            ok(code == 0 and "waits up to 60 s for its ready file" in note, f"{n}: plan says the 60 s wait: {note!r}")

        @block
        def _():
            n = "probe-never-ready"
            res, code, calls, H = scenario(n, {PROBE: dict(happy[PROBE], ready_after=None, sleep=2.0)},
                                           edit=lambda s: s["in_world"]["probe"].update(ready_timeout=0.5))
            expect(n, res, code, calls, H, 0, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            iw = res["in_world"]
            ok(res["probe_not_ready"] is True and iw["probe_exited_before_ready"] is False and 0.4 <= iw["drive_started_after_s"] < 2.0
               and res["verdict"] == "rides-up", f"{n}: probe_not_ready, the drive started at +{iw['drive_started_after_s']} s anyway")

        @block
        def _():
            n = "no-probe"
            res, code, calls, H = scenario(n, tools=nomem)
            expect(n, res, code, calls, H, 0, PRE + PUT + [WL, DRIVE, QUIT] + OUT)
            ok(res["in_world"]["drive_started_after_s"] < 0.5 and res["verdict"] == "rides-up (camera only)",
               f"{n}: the drive started at once; {res['verdict']!r}")

        # ---- more paths
        @block
        def _():
            # case b: the drive aborted before the motion, so it reached no phases
            n = "drive-aborts"
            res, code, calls, H = scenario(n, {DRIVE: {"exit": 1, "error": "aborted",
                                                       "json": {"aborted": "focus lost", "abort_kind": "focus_lost", "phases": []}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            why = res.get("verdict_why") or ""
            ok(res["verdict"] == "unclear" and res["install"] == "restored"
               and why.startswith("drive ran but reached no phases (abort before motion?); drive aborted (grb_drive.py exit 1: aborted)")
               and "the whole-run median" in why and "is reported, not used" in why,
               f"{n}: a layer-2 abort fails its step, the run goes on, unjudged: {res['verdict']!r}: {why}")

        @block
        def _():
            n = "crash-at-launch"
            res, code, calls, H = scenario(n, {WL: {"exit": 1, "json": {"outcome": "crash", "phase": "boot", "alive": False, "pid": 4242}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + OUT)
            ok(res["verdict"] == "crash", f"{n}: verdict crash")

        @block
        def _():
            n = "launch-timeout-in-menu"
            res, code, calls, H = scenario(n, {WL: {"exit": 1, "json": {"outcome": "timeout", "phase": "menu?", "alive": True, "pid": 4242}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL, QUIT] + OUT)
            ok(res["outcome"] == "not-in-world" and res["verdict"] == "not-run", f"{n}: no in-world tools, quit, take-out")

        @block
        def _():
            n = "launch-timeout-pid-exited"     # a hand-off timeout: the pid names an exited process
            res, code, calls, H = scenario(n, {WL: {"exit": 1, "json": {"outcome": "timeout", "phase": "splash", "alive": False, "pid": 4242}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + OUT)
            ok(res["outcome"] == "timeout" and res["quit_by"] is None, f"{n}: alive false wins over the pid: no quit, straight to the take-out")

        @block
        def _():
            n = "quit-script-fails"
            res, code, calls, H = scenario(n, {QUIT: {"exit": 1, "error": "quit_failed", "json": {"aborted": "quit_failed"}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT, WX] + OUT)
            ok(res["outcome"] == "completed" and res["quit_by"] == "maintainer" and any("please quit" in s for s in H.said),
               f"{n}: the maintainer quit; the failed step makes it exit 1")
            wx, wl = argv_of(calls, WX), argv_of(calls, WL)
            ok(wx[wx.index("--stall") + 1] == "600" and "--stall" not in wl and wx[wx.index("--pid") + 1] == "4242"
               and wx[wx.index("--max-minutes") + 1] == "10", f"{n}: the exit watch gets --pid, --max-minutes 10 and --stall 600; the launch watch keeps its defaults")
            ok(all(argv_of(calls, _k("check " + s))[-2:] == ["--run-dir", os.path.join(res["run_dir"], "check-" + s)]
                   for s in ("start", "launch", "end")), f"{n}: the checks write under <run>\\check-<stage>")

        @block
        def _():
            n = "maintainer-quit-fast"
            res, code, calls, H = scenario(n, {QUIT: {"exit": 3, "error": "no window"},
                                               WX: {"exit": 3, "error": "no process", "json": {"outcome": "no-process", "alive": False}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT, WX] + OUT)
            ok(res["outcome"] == "completed" and rec(H, "watch-exit").get("benign"),
               f"{n}: an exit watch that finds the game gone is benign (exit 1 is the quit script's)")

        @block
        def _():
            n = "exit-watch-hang-not-killed"
            res, code, calls, H = scenario(n, {QUIT: {"exit": 1},
                                               WX: {"exit": 1, "json": {"outcome": "hang", "hang_rule": "not-responding", "killed": False, "alive": True}}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT, WX])
            ok(res["outcome"] == "test-still-in", f"{n}: alive after the exit watch -> test-still-in, no gate, no take-out")

        @block
        def _():
            n = "exception-at-end"
            res, code, calls, H = scenario(n, explode="end")
            expect(n, res, code, calls, H, 4, PRE + PUT + [WL] + INW + [_k("probe")])
            ok(res["outcome"] == "test-still-in" and "alive" in (res["error"] or "") + " ".join(res["notes"]),
               f"{n}: the gate refuses on the launch watch's alive even though probe saw no GRB")

        @block
        def _():
            n = "watch-internal-error"
            res, code, calls, H = scenario(n, {WL: {"exit": 4, "nojson": True}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + OUT)
            ok(res["outcome"] == "watch-error", f"{n}: watch-error, then the take-out")

        @block
        def _():
            n = "exception-mid-run"
            res, code, calls, H = scenario(n, explode="watch")
            expect(n, res, code, calls, H, 4, PRE + PUT + OUT)
            ok(res["outcome"] == "harness-error" and res["takeout"]["ran"], f"{n}: exit 4, and the take-out still ran")

        @block
        def _():
            n = "takeout-fails"
            res, code, calls, H = scenario(n, {_k("hook run takeout"): {"exit": 1, "error": "copy failed"},
                                               _k("check end"): {"exit": 1, "error": "hash mismatch"}})
            expect(n, res, code, calls, H, 1, PRE + PUT + [WL] + INW + [QUIT] + OUT)
            ok(res["install"] == "NOT restored" and any("FAILED" in s for s in H.said), f"{n}: NOT restored, said loudly")

        @block
        def _():
            n = "repack"
            res, code, calls, H = scenario(n, edit=lambda s: s.update(repack=copy.deepcopy(repack_spec)))
            expect(n, res, code, calls, H, 0, PRE + [REPACK, COMPARE, REPACK, COMPARE] + PUT + [WL] + INW + [QUIT] + OUT)
            rps = [c["argv"] for c in calls if c["key"] == REPACK]
            cps = [c["argv"] for c in calls if c["key"] == COMPARE]
            ok(rps[0][:2] == ["repack", pairs[0]["folder"]] and rps[1][1] == pairs[1]["folder"]
               and rps[0][rps[0].index("--run-dir") + 1] == os.path.join(res["run_dir"], "repack") == rps[1][rps[1].index("--run-dir") + 1]
               and rps[0][rps[0].index("--max-seconds") + 1] == "600" and "--force" in rps[0]
               and not any(f in a for a in rps + cps for f in ("--pid", "--granted")),
               f"{n}: repack <folder> --run-dir <run>\\repack (shared) --max-seconds 600 --force; no --pid, no --granted")
            ok(cps[0][:4] == ["compare", "X:/fake/staging/DataPC_patch_01.forge", "--expected", pairs[0]["expected"]]
               and cps[0][cps[0].index("--max-seconds") + 1] == "300" and len(res["staged"]) == 2,
               f"{n}: compare <forge_out> --expected <forge> --max-seconds 300, one pair at a time")

        @block
        def _():
            n = "repack-fails"
            res, code, calls, H = scenario(n, {REPACK: {"exit": 1}},
                                           edit=lambda s: s.update(repack=dict(copy.deepcopy(repack_spec), force=False)))
            expect(n, res, code, calls, H, 1, PRE + [REPACK])
            ok(res["outcome"] == "repack-failed" and not res["putin_ran"] and "--force" not in calls[-1]["argv"],
               f"{n}: nothing put in, nothing to take out; no --force unless the spec says so")

        @block
        def _():
            n = "repack-compare-fails"
            res, code, calls, H = scenario(n, {COMPARE: {"exit": 1, "error": "not equivalent"}},
                                           edit=lambda s: s.update(repack=copy.deepcopy(repack_spec)))
            expect(n, res, code, calls, H, 1, PRE + [REPACK, COMPARE])
            ok(res["outcome"] == "repack-failed" and not any(c["key"].startswith(_k("hook run")) for c in calls)
               and res["staged"][0]["equivalent"] is False, f"{n}: the run stops before the put-in; no hook run in the call log")

        @block
        def _():
            n = "repack-path-missing"
            res, code, calls, H = scenario(n, edit=lambda s: s.update(repack={"tool": "atk_repack.py", "pairs": [
                {"folder": os.path.join(tmp, "no-such-folder"), "expected": pairs[0]["expected"]}]}))
            expect(n, res, code, calls, H, 5, [], reports=False)

        @block
        def _():
            for n, probe in (("atk-running", {"running": {"grb": [], "atk": [999]}}),
                             ("grb-running", {"running": {"grb": [4242], "atk": []}}),
                             ("unknown-build", {"build": {"ok": False, "found": "ChangeList:9999999"}})):
                res, code, calls, H = scenario(n, {_k("probe"): {"json": dict(_CLEAN_PROBE["json"], **probe)}})
                expect(n, res, code, calls, H, 5, [_k("probe")])

        @block
        def _():
            n = "missing-non-optional"
            res, code, calls, H = scenario(n, tools=lwonly, edit=lambda s: s["in_world"]["probe"].update(optional=False))
            expect(n, res, code, calls, H, 5, [], reports=False)

        @block
        def _():
            n = "run-root-in-repo"
            bad_root = os.path.join(REPO, "_grb_harness_selftest_must_not_exist")
            res, code, calls, H = scenario(n, run_root=bad_root)
            expect(n, res, code, calls, H, 5, [], reports=False)
            ok(not os.path.exists(bad_root), f"{n}: nothing was created in the repo")

        @block
        def _():
            n = "run-folder-in-install"
            res, code, calls, H = scenario(n, {_k("probe"): {"json": dict(_CLEAN_PROBE["json"], install=runs)}})
            expect(n, res, code, calls, H, 5, [_k("probe")], reports=False)
            ok(res["run_dir"] is None, f"{n}: no run folder inside the install")

        @block
        def _():
            n = "run-folder-invisible"           # S1a's first run: Store Python, the run root in %LOCALAPPDATA%
            res, code, calls, H = scenario(n, sees=False)
            expect(n, res, code, calls, H, 5, [_k("probe")])
            ok(res["run_dir_visible"] is False and "--run-root" in (res["error"] or "") and not res["putin_ran"]
               and res["install"] == "untouched",
               f"{n}: refused after the probe, before any hook, naming --run-root ({res['error']})")

        @block
        def _():
            n = "run-folder-visible"
            res, code, calls, H = scenario(n, {_k("probe"): {"exit": 3, "json": {"ok": False}}})
            ok(res["run_dir_visible"] is (True if IS_WIN else None),
               f"{n}: the real check sees a run folder in %TEMP% ({res['run_dir_visible']})")

        @block
        def _():
            n = "bad-spec"
            res, code, calls, H = scenario(n, edit=lambda s: s["in_world"]["probe"]["args"].extend(["--pid", "1"]))
            expect(n, res, code, calls, H, 2, [], reports=False)
        @block
        def _():
            n = "bad-spec-flat-in-world"
            res, code, calls, H = scenario(n, edit=lambda s: s.update(in_world=list(s["in_world"].values())))
            expect(n, res, code, calls, H, 2, [], reports=False)
            ok("in_world is an object" in (res["error"] or ""), f"{n}: says what the shape is now")

        # ---- the standing median end to end: layer 2's phases, layer 3's samples file
        def standing_run(n, over, edit=None, tools=None, want=0, want_calls=None):
            res, code, calls, H = scenario(n, over, edit=edit, tools=tools)
            expect(n, res, code, calls, H, want, want_calls or PRE + PUT + [WL] + INW + [QUIT] + OUT)
            rd = res.get("run_dir") or ""
            md = ""
            if os.path.isfile(os.path.join(rd, "report.md")):
                with open(os.path.join(rd, "report.md"), encoding="utf-8") as f:
                    md = f.read()
            return (res, (res.get("derived") or {}).get("standing") or {}, res.get("verdict_primary") or {},
                    res.get("verdict_why") or "", md, read_json(os.path.join(rd, "report.json")) or {})

        @block
        def _():
            n = "standing-used"
            rows, ph, whole = kilt_fixture(0.8, 0.5, nulls=(10, 50))
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole))
            ok(whole < 0.6 and res["verdict"] == "hangs-normally" and pr.get("basis") == "standing"
               and pr.get("path") == "derived.standing.median" and st.get("median") == 0.8 and st.get("n") == 69
               and st.get("rows_invalid") == 2 and st.get("phases_used") == list(STANDING)
               and why.startswith("standing median 0.8 (n 69"),
               f"{n}: the walk pulls the whole-run median to {whole} (unclear), the standing median "
               f"{st.get('median')} (n {st.get('n')}) decides -> {res['verdict']!r}: {why}")
            ok(dig(rj, "derived.standing.median") == 0.8 and dig(rj, "derived.standing.rest.axis") == "z"
               and "**used for the verdict**" in md, f"{n}: derived.standing in report.json and report.md")

        @block
        def _():
            n = "standing-rides-up"
            rows, ph, whole = kilt_fixture(0.1, 0.4)
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole, key="rows", cam="rides_up"))
            ok(0.3 < whole < 0.6 and res["verdict"] == "rides-up" and pr.get("basis") == "standing"
               and st.get("median") == 0.1 and "agrees" in why,
               f"{n}: whole run {whole} (unclear), standing {st.get('median')} -> {res['verdict']!r}: {why}")

        @block
        def _():
            # case b with a clean exit: no phases at all -> unclear, the whole run reported only
            n = "standing-no-phases"
            rows, ph, whole = kilt_fixture(0.8, 0.5)
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole, with_phases=False))
            ok(res["verdict"] == "unclear" and pr.get("basis") == "unjudged" and pr.get("value") == whole and not st
               and why.startswith("drive ran but reached no phases (abort before motion?); the whole-run median ")
               and "is reported, not used" in why and "-> hangs-normally, shown, not used" in why
               and "standing: not computed (drive ran but reached no phases" in md and "the run is unjudged: unclear" in md,
               f"{n}: unjudged, the whole-run {whole} only reported -> {res['verdict']!r}: {why}")

        @block
        def _():
            n = "standing-too-few"
            rows, ph, whole = kilt_fixture(0.8, 0.5, until=1.2)
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole))
            ok(res["verdict"] == "unclear (too few standing samples)" and pr.get("basis") == "unjudged" and st.get("n") == 7
               and why.startswith("too few standing samples: 7 < min_samples 20; the whole-run median ")
               and "is reported, not used" in why and "not used: too few" in md,
               f"{n}: n {st.get('n')}, no fallback to the whole-run {whole} -> {res['verdict']!r}: {why}")

        @block
        def _():
            # case a: the drive aborted after stop; layer 2 still reports the phases it reached
            n = "standing-drive-aborted"
            rows, ph, whole = kilt_fixture(0.8, 0.5, phases=KILT_PHASES[:3])
            over = kilt_over(rows, ph, whole)
            over[DRIVE].update(exit=1, error="focus lost")
            over[DRIVE]["json"]["aborted"] = "focus lost"
            res, st, pr, why, md, rj = standing_run(n, over, want=1)
            ok(res["verdict"] == "hangs-normally" and pr.get("basis") == "standing" and st.get("drive_aborted") is True
               and st.get("n") == 40 and st.get("phases_used") == ["stand", "stop"] and st.get("median") == 0.8
               and "drive aborted (grb_drive.py exit 1: focus lost), over the phases it reached" in why
               and st.get("phases_reached") == ["stand", "walk", "stop"],
               f"{n}: judged over stand and stop -> {res['verdict']!r}: {why}")

        @block
        def _():
            n = "standing-drive-aborted-too-few"
            rows, ph, whole = kilt_fixture(0.8, 0.5, phases=(("stand", 0, 1.2),))
            over = kilt_over(rows, ph, whole)
            over[DRIVE].update(exit=1, error="focus lost")
            res, st, pr, why, md, rj = standing_run(n, over, want=1)
            ok(res["verdict"] == "unclear (too few standing samples; drive aborted)" and pr.get("basis") == "unjudged"
               and st.get("n") == 7 and st.get("drive_aborted") is True
               and why.startswith("too few standing samples: 7 < min_samples 20; drive aborted (grb_drive.py exit 1: focus lost); "
                                  "the whole-run median ") and "is reported, not used" in why,
               f"{n}: no fallback to the whole-run {whole} -> {res['verdict']!r}: {why}")

        @block
        def _():
            # case c: no drive on this branch: the maintainer moved the operator, the whole run decides
            n = "standing-no-drive"
            rows, ph, whole = kilt_fixture(0.8, 0.8)
            res, st, pr, why, md, rj = standing_run(n, {PROBE: kilt_over(rows, ph, whole)[PROBE]}, tools=nodrive,
                                                    want_calls=PRE + PUT + [WL, PROBE, WX] + OUT)
            ok(res["verdict"] == "hangs-normally" and pr.get("basis") == "whole-run" and not st
               and (res.get("derived") or {}).get("case") == "no-drive"
               and why.startswith(f"no drive: the maintainer moved the operator; whole-run median {fmt_num(whole)} (ge 0.6)")
               and "grb_drive.py was skipped (tool not on this branch)" in why and "the whole-run median decided" in md,
               f"{n}: whole run {whole} -> {res['verdict']!r}: {why}")

        @block
        def _():
            # S1a's shape since layer 2's live input proved unreliable: no drive, the maintainer stands
            # still on cue while the probe samples, and the cues are said in order around the probe
            n = "maintainer-cues"
            cb, ca = "stand still, no crouch", "done sampling, you may move"
            res, code, calls, H = scenario(n, tools=nodrive, edit=lambda s: s["in_world"]["probe"].update(
                cue_before=cb, cue_after=ca))
            said = [m for m in H.said if m.startswith("MAINTAINER: ")]
            cues = (res.get("in_world") or {}).get("cues") or []
            ok(code == 0 and said[:2] == [f"MAINTAINER: {cb}", f"MAINTAINER: {ca}"]
               and [c["text"] for c in cues] == [cb, ca] and cues[0]["at_s"] <= cues[1]["at_s"],
               f"{n}: cues said before and after the probe, in order: {said[:2]}, {cues}")
            for k, edit in (("cue on the drive", lambda s: s["in_world"]["drive"].update(cue_before="x")),
                            ("empty cue", lambda s: s["in_world"]["probe"].update(cue_after="  "))):
                res, code, calls, H = scenario(f"{n}-{k}", edit=edit)
                ok(code == 2 and not calls, f"{n}: {k} is a spec error (exit 2, no calls): exit {code}")

        @block
        def _():
            # a pad run's pre-flight: grb_drive_pad.py probe (read-only: opens the bus, plugs nothing)
            # after the pins and before check start, so a missing ViGEm bus stops the run before the put-in
            n = "preflight-pad"
            PAD = "grb_drive_pad probe"
            pad_pf = lambda **kw: (lambda s: s.update(preflight=[dict({"tool": "grb_drive_pad.py", "args": ["probe"]}, **kw)]))
            res, code, calls, H = scenario(n, edit=pad_pf())
            keys = [c["key"] for c in calls]
            av = argv_of(calls, PAD)
            ok(code == 0 and PAD in keys and keys.index(_k("hook show takeout")) < keys.index(PAD) < keys.index(_k("check start")),
               f"{n}: the pad probe runs after the pins and before check start: {keys[:6]}")
            ok("--granted" not in av and "--pid" not in av and "--run-dir" in av and av[:1] == ["probe"],
               f"{n}: a pre-flight step gets --run-dir, never --pid or --granted, and its own args come first "
               f"(grb_drive_pad.py matches argv[:1] == ['probe']): {av}")
            res, code, calls, H = scenario(n + "-no-bus", {PAD: {"exit": 3, "error": "no compatible ViGEm bus found"}},
                                           edit=pad_pf())
            keys = expect(n + "-no-bus", res, code, calls, H, 1, PRE[:3] + [PAD])
            ok(res["outcome"] == "preflight-failed" and not res["putin_ran"]
               and "grb_drive_pad.py" in (res.get("error") or ""),
               f"{n}: no bus -> preflight-failed, no check start, no put-in: {res.get('error')}")
            res, code, calls, H = scenario(n + "-optional", {PAD: {"exit": 3, "error": "no bus"}}, edit=pad_pf(optional=True))
            # the run goes on to the end; like a failed optional drive, the failed step makes it exit 1
            ok(code == 1 and res["outcome"] == "completed" and res["takeout"]["ran"]
               and _k("hook run putin") in [c["key"] for c in calls]
               and any("optional, so the run goes on" in x for x in H.notes),
               f"{n}: an optional pre-flight step that fails is a note, the run completes, and exits 1 "
               f"(exit {code}, outcome {res['outcome']})")
            res, code, calls, H = scenario(n + "-missing", tools=nodrive, edit=pad_pf())
            ok(code == 5 and not calls and "grb_drive_pad.py" in (res.get("error") or ""),
               f"{n}: a required pre-flight tool that isn't there refuses before any call: {res.get('error')}")
            for k, edit in (("granted", pad_pf(granted=True)),
                            ("not a list", lambda s: s.update(preflight={"tool": "grb_drive_pad.py"})),
                            ("same name twice", lambda s: s.update(preflight=[{"tool": "grb_drive_pad.py", "args": ["probe"]}] * 2))):
                res, code, calls, H = scenario(f"{n}-{k}", edit=edit)
                ok(code == 2 and not calls, f"{n}: {k} is a spec error (exit 2, no calls): exit {code}, {res.get('error')}")
            res, code, calls, H = scenario(n + "-plan", edit=pad_pf(), cmd="plan")
            names = [st["step"] for st in res.get("steps", [])]
            ok(code == 0 and names[:5] == ["probe", "hook-show-putin", "hook-show-takeout", "pre-grb_drive_pad", "check-start"],
               f"{n}: plan lists it in the same place: {names[:5]}")

        @block
        def _():
            n = "standing-spike"
            rows, ph, whole = kilt_fixture(0.8, 0.5, spike_at=1.55)
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole))
            ok(res["verdict"] == "hangs-normally" and pr.get("basis") == "standing" and st.get("n") == 70
               and st.get("median") == 0.8 and (st.get("p10") or 0) >= 0.75,
               f"{n}: one frame at 0.02 moves nothing: median {st.get('median')}, p10 {st.get('p10')}")

        @block
        def _():
            n = "standing-skip-window"
            rows, ph, whole = kilt_fixture(0.8, 0.5, phases=SHORT_PHASES, swing=0.1)
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole))
            ok(res["verdict"] == "hangs-normally" and pr.get("basis") == "standing" and st.get("n") == 20
               and st.get("median") == 0.8 and st.get("skip_first_s") == 0.5,
               f"{n}: each phase's swinging first 0.5 s left out: n {st.get('n')}, median {st.get('median')}")

        @block
        def _():
            # layer 3's own selftest: a median over its rows reproduces stats.ratio_to_rest.median
            n = "standing-mirrors-layer3"
            rows, ph, whole = kilt_fixture(0.8, 0.5, nulls=(10, 50))

            def everything(s):
                s["verdict"]["segments"].update(phases=[p[0] for p in KILT_PHASES], skip_first_s=0)
            res, st, pr, why, md, rj = standing_run(n, kilt_over(rows, ph, whole), edit=everything)
            ok(pr.get("basis") == "standing" and st.get("n") == len(rows) - 2 and st.get("median") == whole,
               f"{n}: all seven phases, nothing skipped: standing median {st.get('median')} = the probe's whole-run {whole}")

        # ---- the unattended route (to_world): await-game, layer 1's launch, the path, prepare
        def pad_edit(putin=True, pins=None):
            def edit(sp):
                sp["to_world"] = {"await": {"tool": "grb_drive.py", "args": ["await-game", "--max-s", "20"]},
                                  "path": {"tool": "grb_drive.py",
                                           "args": ["run", "--script", "tools/paths/launch-to-world-pad.json", "--input",
                                                    "pad", "--take-focus", "--wait-focus", "60"], "bound": 30}}
                sp["in_world"] = {"prepare": {"tool": "grb_drive.py", "args": ["run", "--script", "prepare", "--input",
                                                                               "pad", "--take-focus"], "bound": 30},
                                  "probe": sp["in_world"]["probe"],
                                  "drive": dict(sp["in_world"]["drive"], args=["run", "--script", "kilt-motion",
                                                                               "--input", "pad", "--take-focus"])}
                sp["steam_input"] = "off"
                sp["preflight"] = [{"tool": "grb_drive_pad.py", "args": ["probe"]}]
                sp["pins"] = {"of": "the selftest's fake layer 2",
                              "files": pins or {"tools/grb_drive.py": pin_sha256(os.path.join(full, "grb_drive.py"))}}
                if not putin:
                    sp["putin"] = False
            return edit

        PRE_PAD = [_k("probe"), _k("hook show putin"), _k("hook show takeout"), PADPRE, _k("check start")]

        def pad_over(extra=None):
            o = copy.deepcopy(PAD_OVER)
            o.update(extra or {})
            return o

        @block
        def _():
            n = "pad-happy"
            res, code, calls, H = scenario(n, pad_over(), edit=pad_edit())
            keys = expect(n, res, code, calls, H, 0, PRE_PAD + PUT + [AWAIT, WL, PATHK, PREP] + INW + [QUIT] + OUT)
            wa, pa, aa = argv_of(calls, WL), argv_of(calls, PATHK), argv_of(calls, AWAIT)
            tw = res.get("to_world") or {}
            ok("--stop-file" in wa and "--pid" not in aa and pa[pa.index("--pid") + 1] == "4242" and "--take-focus" in pa,
               f"{n}: await-game has no --pid; layer 1's launch watch has --stop-file; the path gets await-game's pid")
            ok(tw.get("watch_stopped") is True and (tw.get("watch") or {}).get("outcome") == "stopped"
               and tw.get("await_ready_line_s") is not None and res["outcome"] == "completed",
               f"{n}: the launch waited for await-game's line, and the watch ended on its stop file ({tw})")
            ok(FOCUS_LINE not in " ".join(H.said) and res["verdict"] == "rides-up" and res["abort"] is None
               and (res.get("steam_input") or {}).get("off") is True
               and all(x["match"] for x in (res.get("tool_pins") or {}).get("files", [])),
               f"{n}: no click cue (the drive takes focus), the verdict {res['verdict']!r}, Steam Input off, pins match")
            ok(keys.index(PREP) < keys.index(PROBE) and ((res.get("in_world") or {}).get("prepare") or {}).get("ok") is True,
               f"{n}: prepare ran before the probe and the drive")

        @block
        def _():
            n = "pad-steam-input-on"
            probe_on = copy.deepcopy(_CLEAN_PROBE)
            probe_on["json"]["steam_input"] = {"off": False, "game": None, "xbox_global": "1",
                                               "why": "Steam Input is on for GRB (fake)"}
            res, code, calls, H = scenario(n, pad_over({_k("probe"): probe_on}), edit=pad_edit())
            expect(n, res, code, calls, H, 1, [_k("probe"), _k("hook show putin"), _k("hook show takeout")])
            ok(res["outcome"] == "preflight-failed" and "Steam Input" in (res["error"] or "") and not res["putin_ran"],
               f"{n}: Steam Input not off stops the run before the pad check and the put-in ({res['error']})")

        @block
        def _():
            n = "pad-pin-mismatch"
            res, code, calls, H = scenario(n, pad_over(), edit=pad_edit(pins={"tools/grb_drive.py": "0" * 64}))
            expect(n, res, code, calls, H, 5, [], reports=False)
            ok("not the pinned version" in (res["error"] or ""), f"{n}: a tool not at its pin refuses before any call")

        @block
        def _():
            n = "pad-await-fails"
            res, code, calls, H = scenario(n, pad_over({AWAIT: {"stderr": "waiting up to 20 s for GRB's main window",
                                                                "sleep": 0.3, "exit": 1,
                                                                "error": "connect showed a sign-in",
                                                                "json": {"abort_kind": "connect_screen"}}}),
                                           edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL, QUIT] + OUT)
            ok(res["outcome"] == "await-failed" and (res["abort"] or {}).get("kind") == "connect_screen"
               and argv_of(calls, QUIT)[argv_of(calls, QUIT).index("--pid") + 1] == "4242",
               f"{n}: no path; the end step quits GRB by layer 1's pid; then the take-out")

        @block
        def _():
            n = "pad-path-real-input"
            res, code, calls, H = scenario(n, pad_over({PATHK: {"exit": 1, "error": "a person touched the mouse",
                                                                "json": {"abort_kind": "real_input"}}}),
                                           edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL, PATHK, QUIT] + OUT)
            ok(res["outcome"] == "path-failed" and (res["abort"] or {}).get("kind") == "real_input"
               and res["verdict"] == "not-run" and any("real_input" in x for x in res["notes"]),
               f"{n}: a human touch on the path: nothing more driven, straight to quit and the take-out")

        @block
        def _():
            n = "pad-prepare-fails"
            res, code, calls, H = scenario(n, pad_over({PREP: {"exit": 1, "error": "stance unclear",
                                                               "json": {"abort_kind": "stance_unclear"}}}),
                                           edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL, PATHK, PREP, QUIT] + OUT)
            ok(res["outcome"] == "prepare-failed" and res["verdict"] == "not-run"
               and (res["abort"] or {}).get("kind") == "stance_unclear",
               f"{n}: no known start: no probe, no drive, quit, take-out; unjudged ({res['verdict_why']})")

        @block
        def _():
            n = "pad-launch-hang"
            res, code, calls, H = scenario(n, pad_over({
                AWAIT: {"stderr": "waiting up to 20 s for GRB's main window", "sleep": 30, "json": {"pid": 4242}},
                WL: {"sleep": 0.8, "exit": 1, "error": "hang", "json": {
                    "outcome": "hang", "phase": "splash", "hang_rule": "splash-timeout", "killed": True,
                    "alive": False, "pid": 4242}}}), edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL] + OUT)
            arec = next((r for r in H.steps if r["step"] == "await"), {})
            ok(res["outcome"] == "hang" and res["verdict"] == "hang" and bool(arec.get("stopped_early"))
               and res["abort"] is None and time.time() - H.t_scenario < 25,
               f"{n}: layer 1 killed a hung launch: await-game stopped early, no path, no quit, the take-out runs")

        @block
        def _():
            n = "pad-watch-ignores-stop"
            res, code, calls, H = scenario(n, pad_over({WL: {"sleep": 60, "json": {"outcome": "timeout", "alive": True}}}),
                                           edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL, PATHK, PREP] + INW + [QUIT] + OUT)
            wrec = next((r for r in H.steps if r["step"] == "watch"), {})
            ok(res["outcome"] == "completed" and bool(wrec.get("stopped_early")) and res["verdict"] == "rides-up"
               and any("stop file" in x for x in res["notes"]) and "/T" not in (wrec.get("kill") or {}).get("cmd", ["/T"]),
               f"{n}: a watch that ignores its stop file is stopped by PID; the path decides; exit 1 flags it")

        @block
        def _():
            n = "pad-await-dies-in-settle"         # the second reader: launch nothing once await-game is gone
            res, code, calls, H = scenario(n, pad_over({AWAIT: {"stderr": "waiting up to 20 s for GRB's main window",
                                                                "exit": 1, "error": "gone",
                                                                "json": {"abort_kind": "did_not_arrive"}}}),
                                           edit=pad_edit(), tweak=lambda H: setattr(H, "await_settle", 1.0))
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT] + OUT)
            ok(res["outcome"] == "await-failed" and WL not in [c["key"] for c in calls],
               f"{n}: await-game ended during the settle: nothing launched, the take-out runs")

        @block
        def _():
            n = "pad-await-fails-launch-in-flight"  # layer 1 reaches its own verdict; no stop file cuts it short
            res, code, calls, H = scenario(n, pad_over({
                AWAIT: {"stderr": "waiting up to 20 s for GRB's main window", "sleep": 0.3, "exit": 1,
                        "error": "Connect stuck", "json": {"abort_kind": "connect_stuck"}},
                WL: {"sleep": 1.0, "exit": 1, "json": {"outcome": "exited-before-game", "phase": "starting",
                                                       "alive": False, "pid": None}}}), edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL] + OUT)
            tw = res.get("to_world") or {}
            ok(res["outcome"] == "await-failed" and tw.get("watch_stopped") is False
               and (tw.get("watch") or {}).get("outcome") == "exited-before-game"
               and any("exited-before-game" in x for x in res["notes"]),
               f"{n}: the watch's own verdict, not our stop; await-failed stays the outcome; no quit (no game)")

        @block
        def _():
            n = "pad-await-fails-stopped-no-game"   # our stop proves nothing: the gate settles before its probe
            res, code, calls, H = scenario(n, pad_over({
                AWAIT: {"stderr": "waiting up to 20 s for GRB's main window", "sleep": 0.3, "exit": 1,
                        "error": "Connect stuck", "json": {"abort_kind": "connect_stuck"}},
                WL: {"wait_stop": 20, "json": {"outcome": "timeout", "phase": "starting", "alive": False, "pid": None}}}),
                edit=pad_edit(), tweak=lambda H: setattr(H, "settle", 0.3))
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL] + OUT)
            ok(res["outcome"] == "await-failed" and (res.get("to_world") or {}).get("watch_stopped") is True
               and any("a launch in flight shows itself" in x for x in H.said),
               f"{n}: a watch we stopped with no game alive: the gate waited before its probe")

        @block
        def _():
            n = "pad-hang-kill-failed"              # a hang whose kill failed: no path into a hung game
            res, code, calls, H = scenario(n, pad_over({
                AWAIT: {"stderr": "waiting up to 20 s for GRB's main window", "sleep": 30, "json": {"pid": 4242}},
                WL: {"sleep": 0.8, "exit": 1, "json": {"outcome": "hang", "phase": "boot", "hang_rule": "not-responding",
                                                       "killed": False, "alive": True, "pid": 4242}}}),
                edit=pad_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL, QUIT] + OUT)
            ok(res["outcome"] == "hang" and PATHK not in [c["key"] for c in calls],
               f"{n}: no path into a hung game; the end step quits it, then the take-out")

        @block
        def _():
            n = "pad-explode-path"                  # an internal error mid-route: the launch watch is ended
            res, code, calls, H = scenario(n, pad_over(), edit=pad_edit(), explode="path")
            expect(n, res, code, calls, H, 4, PRE_PAD + PUT + [AWAIT, WL] + OUT)
            wrec = next((r for r in H.steps if r["step"] == "watch"), {})
            ok(res["outcome"] == "harness-error" and (wrec.get("json") or {}).get("outcome") == "stopped"
               and not H.live, f"{n}: the background watch was ended by its stop file; nothing left running")

        @block
        def _():
            n = "pad-no-steam"
            probe_ns = copy.deepcopy(_CLEAN_PROBE)
            probe_ns["json"]["running"]["steam"] = []
            res, code, calls, H = scenario(n, pad_over({_k("probe"): probe_ns}), edit=pad_edit())
            expect(n, res, code, calls, H, 1, [_k("probe"), _k("hook show putin"), _k("hook show takeout")])
            ok(res["outcome"] == "preflight-failed" and "Steam is not running" in (res["error"] or ""),
               f"{n}: an unattended run needs a running Steam: stopped before the put-in")

        @block
        def _():
            n = "pad-spec-rules"
            bad = []
            for what, change in (("launch exe", lambda sp: sp.update(launch="exe")),
                                 ("no pins", lambda sp: sp.pop("pins")),
                                 ("no steam_input", lambda sp: sp.pop("steam_input")),
                                 ("deadline over bound",
                                  lambda sp: sp["to_world"]["path"]["args"].extend(["--deadline-s", "700"]))):
                res, code, calls, H = scenario(f"{n}-{what.replace(' ', '-')}", pad_over(),
                                               edit=lambda sp, c=change: (pad_edit()(sp), c(sp)))
                if not (code == 2 and res["outcome"] == "bad-spec" and not calls):
                    bad.append((what, code, res.get("error")))
            ok(not bad, f"{n}: to_world refuses launch exe, a missing pins block and a missing steam_input; any step "
                        f"refuses a --deadline-s at or over its bound ({bad})")

        @block
        def _():
            n = "cross-check-no-baseline"           # null on purpose: said as such, not as missing
            over = kilt_over(*kilt_fixture(0.1, 0.4), cam="rides_up")
            over[DRIVE]["json"]["metric"] = {"verdict": None, "why": "no --baseline given: frames saved"}
            res, code, calls, H = scenario(n, over)
            cc = res.get("verdict_cross_check") or {}
            ok(code == 0 and res["verdict"] == "rides-up" and cc.get("value") is None
               and (cc.get("why") or "").startswith("no cross-check (") and "no --baseline given" in cc["why"],
               f"{n}: a metric.verdict null with its why reads 'no cross-check (...)', the primary decides ({cc.get('why')})")

        def bg_edit(putin=True):
            def edit(sp):
                pad_edit(putin=putin)(sp)
                sp["to_world"]["await"]["args"] = ["await-game", "--background", "--max-s", "20"]
                sp["to_world"]["path"]["args"] = ["run", "--script", "tools/paths/launch-to-world-bg.json", "--input",
                                                  "pad", "--background", "--deadline-s", "25"]
                sp["in_world"] = {"prepare": {"tool": "grb_drive.py", "args": ["run", "--script", "prepare",
                                                                               "--observe-only"], "bound": 30},
                                  "probe": {"tool": "grb_memprobe.py", "args": ["kilt", "--seconds", "1", "--hz", "10"]}}
                sp["verdict"].pop("segments", None)
                sp["verdict"].pop("cross_check", None)
            return edit

        @block
        def _():
            n = "bg-route"                          # layer 2's background route: blips only, no drive
            res, code, calls, H = scenario(n, pad_over({
                PATHBG: {"json": {"steps": [{"name": "pass-title", "blip_aborted": 1, "not_ready": 0},
                                            {"name": "character", "blip_aborted": 0, "not_ready": 3}],
                                  "abort_kind": None}},
                PROBE: {"json": {"locator": {"fake": True}, "stats": {"ratio_to_rest": {"median": 0.94}}}}}),
                edit=bg_edit())
            keys = expect(n, res, code, calls, H, 0, PRE_PAD + PUT + [AWAIT, WL, PATHBG, PREP, PROBE, QUIT] + OUT)
            pa = ((res.get("to_world") or {}).get("path") or {})
            ok(DRIVE not in keys and FOCUS_LINE not in " ".join(H.said) and res["verdict"] == "hangs-normally"
               and "stats.ratio_to_rest.median = 0.94" in (res["verdict_why"] or "")
               and "--background" in argv_of(calls, AWAIT) and "--observe-only" in argv_of(calls, PREP)
               and pa.get("background") is True and pa.get("blip_aborted") == 1 and pa.get("not_ready") == 3,
               f"{n}: await-game and the path in the background, prepare observing, the probe alone, no drive, no "
               f"cue; the whole-run median judges; the path's blips are counted ({pa})")
            rd = res.get("run_dir")
            md = open(os.path.join(rd, "report.md"), encoding="utf-8").read() if rd else ""
            ok("blips aborted 1" in md, f"{n}: report.md says how many blips were aborted and retried")

        def frames_edit(drive=True):
            # lane 2B's shape (prepare, then kilt-motion for its frames, no probe) or lane 4's (nothing in the
            # world); neither has a verdict block
            def edit(sp):
                pad_edit()(sp)
                sp["in_world"] = ({"prepare": sp["in_world"]["prepare"], "drive": sp["in_world"]["drive"]}
                                  if drive else {})
                sp.pop("verdict", None)
            return edit

        @block
        def _():
            n = "pad-frames-only"                   # lane 2B: frames for a human, no reading
            res, code, calls, H = scenario(n, pad_over(), edit=frames_edit())
            keys = expect(n, res, code, calls, H, 0, PRE_PAD + PUT + [AWAIT, WL, PATHK, PREP, DRIVE, QUIT] + OUT)
            iw = res.get("in_world") or {}
            ok(PROBE not in keys and res["verdict"] == "loaded, needs eyes" and FOCUS_LINE not in " ".join(H.said)
               and iw.get("probe") is None and iw.get("probe_not_ready") is False and res["outcome"] == "completed",
               f"{n}: prepare, then the drive at once (no probe, no ready wait, no cue); 'loaded, needs eyes' "
               f"({res['verdict']!r}: {res['verdict_why']})")

        @block
        def _():
            n = "pad-frames-drive-fails"
            res, code, calls, H = scenario(n, pad_over({DRIVE: {"exit": 1, "error": "the frames show no motion",
                                                                "json": {"abort_kind": "did_not_arrive"}}}),
                                           edit=frames_edit())
            expect(n, res, code, calls, H, 1, PRE_PAD + PUT + [AWAIT, WL, PATHK, PREP, DRIVE, QUIT] + OUT)
            ok(res["verdict"] == "loaded, needs eyes" and res["install"] == "restored",
               f"{n}: a drive that stops is a failed step (exit 1), the verdict stays 'loaded, needs eyes', and "
               f"the take-out still runs ({res['verdict']!r}, {res['install']!r})")

        @block
        def _():
            n = "pad-world-only"                    # lane 4: reach the world, quit
            res, code, calls, H = scenario(n, pad_over(), edit=frames_edit(drive=False))
            keys = expect(n, res, code, calls, H, 0, PRE_PAD + PUT + [AWAIT, WL, PATHK, QUIT] + OUT)
            ok(not any(k in keys for k in (PREP, PROBE, DRIVE)) and res["verdict"] == "loaded, needs eyes"
               and res["outcome"] == "completed" and res["install"] == "restored",
               f"{n}: nothing in the world: the path, then quit and the take-out; 'loaded, needs eyes'")
            res, code, calls, H = scenario(n + "-plan", edit=frames_edit(drive=False), cmd="plan")
            ok(code == 0 and any("nothing runs in the world" in x for x in res["notes"])
               and not any(x["phase"].startswith("4") for x in res["steps"]),
               f"{n}: plan says nothing runs in the world (notes {res['notes']})")
            res, code, calls, H = scenario(n + "-plan2", edit=frames_edit(), cmd="plan")
            dr = [x for x in res["steps"] if x["phase"].startswith("4") and x["step"] != "prepare"]
            ok(code == 0 and len(dr) == 1 and (dr[0]["note"] or "").startswith("after prepare; no probe"),
               f"{n}: plan's drive line on lane 2B's shape says it starts after prepare, with no probe ({dr})")

        @block
        def _():
            n = "hooks-held"                        # 2026-12-05: hooks staged on vanilla, the install modded
            res, code, calls, H = scenario(n, edit=lambda s: s.update(hooks="held.hooks.json"))
            expect(n, res, code, calls, H, 5, [], reports=False)
            ok(res["outcome"] == "refused" and "held" in (res["error"] or "")
               and "another baseline" in (res["error"] or "") and not res["putin_ran"],
               f"{n}: a held hooks file refuses the run before any call, with the reason ({res['error']})")
            res, code, calls, H = scenario(n + "-plan", edit=lambda s: s.update(hooks="held.hooks.json"), cmd="plan")
            ok(code == 1 and any("held" in p and "another baseline" in p for p in res["problems"]),
               f"{n}: plan lists the hold as a problem ({res['problems']})")

        @block
        def _():
            n = "pad-vanilla"
            res, code, calls, H = scenario(n, pad_over(), edit=pad_edit(putin=False))
            expect(n, res, code, calls, H, 0, [_k("probe"), PADPRE, _k("check start"), AWAIT, WL, PATHK, PREP]
                   + INW + [QUIT, _k("probe"), _k("check end")])
            ok(not res["putin_ran"] and res["takeout"]["ran"] is False and res["takeout"]["end_checks_ok"] is True
               and res["install"].startswith("untouched") and res["outcome"] == "completed",
               f"{n}: a vanilla run (the calibration) puts nothing in, takes nothing out, and checks the end ({res['install']})")

        @block
        def _():
            n = "pad-plan"
            res, code, calls, H = scenario(n, edit=pad_edit(), cmd="plan")
            steps = [x["step"] for x in res["steps"]]
            wl = next(x for x in res["steps"] if x["step"] == "watch")
            ok(code == 0 and steps.index("await") < steps.index("watch") < steps.index("path") < steps.index("prepare")
               < steps.index("grb_memprobe") and "--stop-file" in wl["args"]
               and all(x["match"] for x in res["tool_pins"]["files"]) and res["steam_input"]["off"] is True,
               f"{n}: exit {code}; await-game, the watch with --stop-file, the path, prepare, then the probe; pins and "
               f"Steam Input shown ({steps}; problems {res['problems']})")

        # ---- plan
        @block
        def _():
            n = "plan-ready"
            res, code, calls, H = scenario(n, cmd="plan")
            ok(code == 0 and res["outcome"] == "ready" and res["pins"]["putin"]["match"] is True
               and [c["key"] for c in calls] == [_k("hook show putin"), _k("hook show takeout")]
               and all("--granted" not in c["argv"] for c in calls), f"{n}: exit {code}, only hook show ran")
        @block
        def _():
            n = "plan-not-ready"
            res, code, calls, H = scenario(n, {_k("hook show putin"): {"exit": 5, "json": {"match": False}}}, tools=lwonly, cmd="plan",
                                           edit=lambda s: s["in_world"]["probe"].update(optional=False))
            ok(code == 1 and len(res["problems"]) == 2 and any(s["status"] == "MISSING" for s in res["steps"]),
               f"{n}: exit {code}, problems {res['problems']}")
        @block
        def _():
            n = "plan-appdata-root"
            la = os.environ.get("LOCALAPPDATA")
            if not la:
                ok(True, f"{n}: no %LOCALAPPDATA% here; skipped")
                return
            root = os.path.join(la, "grb_harness_selftest_never_created")
            res, code, calls, H = scenario(n, cmd="plan", run_root=root)
            hit = [p for p in res["problems"] if "Microsoft Store" in p]
            ok(bool(hit) == packaged_python() and not os.path.exists(root),
               f"{n}: a run root in %LOCALAPPDATA% is a problem exactly when this Python is the Store build "
               f"({packaged_python()}); nothing created")
        @block
        def _():
            n = "plan-no-hooks"
            res, code, calls, H = scenario(n, cmd="plan", edit=lambda s: s.update(hooks="nope.hooks.json"))
            ok(code == 1 and not calls and "no hooks file" in res["problems"][0], f"{n}: exit {code}, no calls")

        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [(b, pool.submit(b)) for b in blocks]
        for b, f in futures:
            try:
                f.result()
            except Exception as e:
                ok(False, f"a scenario block raised {type(e).__name__}: {e} (line {e.__traceback__.tb_next.tb_lineno if e.__traceback__ and e.__traceback__.tb_next else '?'})")
        ok(len(blocks) == 79, f"all {len(blocks)} scenario blocks ran")
    except Exception as e:
        ok(False, f"the selftest itself raised {type(e).__name__}: {e}")
    secs = round(time.time() - t0, 1)
    res = base_result("selftest")
    res.update(ok=not fails, checks=checks[0], failed=len(fails), failures=fails, seconds=secs,
               error=None if not fails else f"{len(fails)} of {checks[0]} checks failed")
    if fails:
        res["kept"] = tmp
        sys.stderr.write(f"\nselftest: FAIL ({len(fails)} of {checks[0]}); kept {tmp}\n")
    else:
        shutil.rmtree(tmp, ignore_errors=True)
        sys.stderr.write(f"\nselftest: PASS ({checks[0]} checks, {secs} s)\n")
    return res, (0 if not fails else 1)


# =========================================================================== main

class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def parse(argv):
    ap = _Parser(prog="grb_harness.py", description="Run one in-game GRB test end to end (meta/test-harness.md §11).",
                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--tools-dir", help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", parser_class=_Parser)
    p = sub.add_parser("plan")
    p.add_argument("spec")
    p.add_argument("--run-root")
    p.add_argument("--tools-dir", help=argparse.SUPPRESS, default=argparse.SUPPRESS)
    r = sub.add_parser("run")
    r.add_argument("spec")
    r.add_argument("--granted")
    r.add_argument("--run-root")
    r.add_argument("--tools-dir", help=argparse.SUPPRESS, default=argparse.SUPPRESS)
    return ap.parse_args(argv)


def emit(res):
    sys.stdout.write(json.dumps(res, indent=1, ensure_ascii=False, default=str) + "\n")
    sys.stdout.flush()


def main(argv):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    memory_cap(1536)
    try:
        a = parse(argv[1:])
    except UsageError as e:
        res = base_result(None)
        res.update(outcome="usage", error=f"usage: {e}")
        emit(res)
        return 2
    cmd = "selftest" if a.selftest else a.cmd
    try:
        if a.selftest:
            res, code = selftest()
        elif a.cmd == "plan":
            res, code = cmd_plan(a.spec, a.run_root, H=Harness(a.tools_dir))
        elif a.cmd == "run":
            res, code = cmd_run(a.spec, a.granted, a.run_root, H=Harness(a.tools_dir))
        else:
            sys.stderr.write(__doc__)
            res = base_result(None)
            res.update(outcome="usage", error="usage: give plan SPEC, run SPEC --granted TEXT, or --selftest")
            code = 2
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        res = base_result(cmd)
        res.update(outcome="internal-error", error=f"internal error: {type(e).__name__}: {e}")
        code = 4
    emit(res)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
