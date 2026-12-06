#!/usr/bin/env python3
"""grb_launch_watch.py — launch or attach to GRB, watch it load, sort the outcome, undo on a hang.

Layer 1 of the test harness designed in meta/test-harness.md. It turns "repack, launch, look"
into a run the hub can start with the maintainer's yes, and a report anyone can read afterwards.
Stdlib plus ctypes (Win32). It never reads or writes the game's memory, never injects, and never
sends input to the game.

WHAT IT WATCHES (all from outside the process)
  - GRB.exe / GRB_vulkan.exe: alive, exit code, CPU (in cores), working set, bytes read from disk.
    It follows the hand-off: Steam's GRB.exe exits after ~2 s and Ubisoft Connect starts a second
    one (research log 2026-10-10). The newest live process is the one followed.
  - The game's windows by class: "ScimitarSplashScreenWindow" (the splash), then
    "ScimitarEngineWindowClass" (the engine; read from ReShade.log on SylDesk). Responding or not
    (IsHungAppWindow).
  - Screenshots of the game window (PrintWindow, falling back to a screen copy) into the run
    folder, and a cheap "did the picture change" measure on every sample.
  - Ubisoft Connect's launcher_log.txt and api_r1_log.txt (appended lines only), which name the
    game's process id; and crash evidence: graphicstatedump.txt, <install>\\logs\\,
    %TEMP%\\Ubisoft\\*.breport, %LOCALAPPDATA%\\CrashDumps\\GRB*.dmp, UplayCrashReporter.exe.

PHASES (furthest one reached is the outcome's headline)
  starting -> splash -> boot -> menu? -> loading -> select? -> loading -> world? / world
  "menu?" and "world?" mean "settled at the read volume where the menu / the world sat on
  SylDesk in 2026-10": I/O alone can't tell the menu from the 34 % boot stall (568 MB vs 611 MB).
  Give --refs (labelled screenshots from an earlier run, see `ref add`) and the "?" goes away.
  THE WORLD BY ITS HUD MINIMAP (2026-12-04). From "boot" on, every grabbed frame goes through
  layer 2's minimap detector (grb_drive.py's minimap(), imported when it's there; --no-minimap
  turns it off). On two frames in a row it is "world", no question mark (world_signal minimap).
  Offline, on every layer-1 shot of four runs: seen in each in-world frame (ring 0.82-0.95,
  arrow 0.19-0.20) and in no other (splash, boot, menu, loading, character select: ring <= 0.29,
  arrow <= 0.011), 15-20 s before the reads eased. The HUD turned off, a black capture or no
  layer 2 leaves the read volume to decide, as below.
  CHARACTER SELECT. GRB reads ~1.6 GB before character select (1,601.5-1,605.8 MB in three runs)
  and settles there while it waits: M3a's watch called that "world?" at 1,605.8 MB. So
  --world-min-mb is 2560 (the worlds read 3,236-3,365 MB in five runs), and a load that settles
  or eases between --select-min-mb (1200) and it is "select?". Reads resuming from "select?"
  (or "loading-settled?") are the second load, back to "loading".
  The world never stops reading: it streams. Past --world-min-mb, "loading" turns "world?" when
  reads fall under --world-settle-mb per --settle-secs (25 MB per 20 s; S1a on 2026-12-03 read
  9-12 MB per 20 s standing in the world, against ~1700 MB per 20 s during the load; inferred
  from that one run). Under --world-min-mb only --settle-mb counts ("loading-settled?").
  The same edge applies from "boot", "menu?" and "menu" with the engine window up (from
  "select?" and "loading-settled?", resumed reads go through "loading" first): a maintainer who clicks through the title and the menu before reads settle goes
  from "boot" straight to the world (S1, 2026-12-04: still "boot" at 3,248 MB, in the world).
  The JSON's world_signal says what made it "world?" or "world": minimap, settle, stream,
  load-timeout or boot-timeout (below), attached (a --pid past the world threshold) or ref;
  minimap_used says whether the detector was on.

HANG RULES (each one is a reason in the report; only --kill-on-hang acts on them)
  splash-timeout   no engine window N s after the process started (vanilla: ~8 s)
  not-responding   a game window has been hung (IsHungAppWindow) for N s
  frozen           the picture has not changed and nothing was read for N s (not while minimized)
  stall-on-ref     settled on a screen that matches a "loading" reference for N s
  boot-timeout     never settled N s after the process started, and the read total is still
                   under --select-min-mb. Past it, a click-through is at character select
                   (select?, when reads ease there) or in the world: past --world-min-mb, an
                   engine window that answers is taken as "world?" (world_signal boot-timeout).
                   Neither is ever killed; a hung window is left to not-responding. (S1 on
                   2026-12-04 would have been killed in the world; the unattended route waits at
                   character select, ~1.6 GB, with the phase still boot.)
  load-timeout     reads resumed after the menu (a save load) and never settled within N s, and
                   the read total is still under --world-min-mb. Past it, a window that answers
                   is taken as "world?" (world_signal load-timeout) and never killed; a hung one
                   is left to not-responding. (S1a's watch killed GRB in the world at +301 s.)

USAGE
  python grb_launch_watch.py --selftest [--no-windows]
  python grb_launch_watch.py probe [--install DIR]
  python grb_launch_watch.py watch [--label S1a] [--launch none|steam|exe] [--pid P] [--granted TEXT]
        [--kill-on-hang] [--hooks tools/harness/lane2a.hooks.json] [--takeout-after hang|exit|never]
        [--until menu|world|exit] [--refs refs.json] [--run-root DIR | --run-dir DIR] [--install DIR]
        [--splash-timeout 90] [--boot-timeout 300] [--load-timeout 300] [--hung 60] [--stall 120]
        [--interval 2] [--shot-every 10] [--max-minutes 30]
        [--settle-secs 20] [--settle-mb 2] [--world-min-mb 2560] [--world-settle-mb 25]
        [--select-min-mb 1200] [--no-minimap] [--stop-file F]
  --stop-file F ends the watch once F exists: outcome stopped, exit 0, the game left as it is and never
  killed. The orchestrator's unattended route uses it: layer 2 drives GRB to the world while this watch
  guards the launch, and the orchestrator ends it once layer 2's path is done.
  python grb_launch_watch.py hook show HOOKS.json putin|takeout   # extract, check the pin; runs nothing
  python grb_launch_watch.py hook pin  HOOKS.json putin|takeout   # the hash to pin after reviewing
  python grb_launch_watch.py hook run  HOOKS.json putin|takeout --granted TEXT [--run-dir DIR]
  python grb_launch_watch.py check HOOKS.json start|launch|end [--run-dir DIR]   # read-only
  python grb_launch_watch.py ref add REFS.json LABEL RUN_DIR SHOT_NAME

  --launch none (the default) attaches: the maintainer clicks Play, the watcher picks GRB up.
  --launch steam opens steam://rungameid/2231380 (Steam may show its DX11/Vulkan picker first).
  --launch exe starts GRB.exe directly (what it does then is inferred: see meta/test-harness.md).
  --pid P watches exactly that process: no search by name, no hand-off. With --until exit it
  watches, hang rules on, until the process exits; --max-minutes ends it as `timeout`, game alive.
  A watch that launches, kills or runs a hook refuses without --granted "<who said yes, when>".
  A long watch outlives a 10-minute tool call: run it in the background and read report.md.

JSON AND EXIT CODES (the contract in meta/test-harness.md section 10)
  stdout carries exactly one JSON object, printed last (ASCII-escaped, so valid UTF-8); every
  human line goes to stderr. Common keys: tool, cmd, contract (1), ok, error, pid, run_dir,
  granted. Paths in the JSON are real and absolute; the report files keep C:\\Users\\<user>.
  Exit 0 ok / positive; 1 ran, negative (a check failed, hang, crash, exit, timeout); 2 usage
  error; 3 no such process or access denied; 4 internal error (traceback on stderr); 5 refused by
  a guard, nothing done (no --granted, a pin mismatch, GRB or ATK running, a run folder inside
  the install or the repo).

HOOKS FILE (schema 2)
  {"hooks": {"putin": {...}, "takeout": {"runbook", "heading", "block", "prelude": {"runbook"
  (optional, defaults to the hook's own), "heading", "block", "assignments_only"}, "cwd",
  "timeout", "sha256"}}, "checks": {"start": [], "launch": [], "end": []}, "hold": "<why>"
  (optional)}. `<repo>` in a runbook path stands for this repo's root. A watch verifies the pin of
  every hook present before it launches. A file with "hold" is parked: `hook run` and a watch given
  it refuse (exit 5) with the reason, while `hook show`, `hook pin` and `check` still read it (2026-12-05:
  the hooks staged on vanilla, once the install moved to the maintainer's modded profile for good).

SAFETY
  - Run folders go to %USERPROFILE%\\grb_harness\\runs\\ by default and are refused inside the
    install or the repo. Reports write C:\\Users\\<user> for the profile path.
  - A run folder is refused (exit 5, before any launch or hook) if cmd.exe can't see a file this
    tool just wrote in it. The Microsoft Store build of Python hides new files under %LOCALAPPDATA%
    and %APPDATA% from every other process, so PowerShell couldn't run a hook from there (S1a's
    first run, 2026-12-03: "-File … does not exist", exit 0xFFFD0000). %TEMP% and %USERPROFILE%
    are not redirected.
  - The take-out hook is extracted at run time from the lane's own runbook (README or
    next-session.md), never retyped here. It is pinned by SHA-256 and refuses to run if the
    runbook block changed since it was reviewed. The pin is checked BEFORE a launch, so a run
    never starts without a working undo. It runs only when no GRB process is alive.
  - The kill is `taskkill /F /T /IM GRB.exe` (or GRB_vulkan.exe) for the game; anything else
    (the selftest's stand-in) is killed by PID only.
  - It caps its own memory with a Job Object (1.5 GB per process, breakaway allowed so a game it
    starts is never capped).

ON SYLDESK (2026-12-03, verified by reading files, no launch): GRB.ini (in the OneDrive-redirected
Documents) has WindowMode=0 at 1584x861, and ReShade's log of the last launch shows a windowed
DX11 swap chain, so PrintWindow should capture it. ReShade (dxgi.dll) is in the process: its
screenshot key is PrintScreen and it saves into the install folder, so this tool never presses it.
"""

import argparse
import contextlib
import ctypes
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import zlib
from collections import deque

IS_WIN = os.name == "nt"
if IS_WIN:
    from ctypes import wintypes as wt
    import winreg

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
GAME_NAMES = ("GRB.exe", "GRB_vulkan.exe")
STEAM_APPID = 2231380
UBI_PRODUCT_ID = 62412            # launcher_log.txt, "started with product id 62412" (2026-10-10)
SPLASH_CLASS = "ScimitarSplashScreenWindow"
ENGINE_CLASS = "ScimitarEngineWindowClass"
BUILD_OFFSET = 0x50A8F90          # docs/15: the build string's offset in GRB.exe (2026-10-08 file)
BUILD_PREFIX = b"ChangeList:7793716"

PHASE_RANK = {"waiting": 0, "starting": 1, "splash": 2, "boot": 3, "menu?": 4, "menu": 4,
              "loading": 5, "loading-settled?": 5, "select?": 5, "world?": 6, "world": 6}

TOOL = "grb_launch_watch"
CONTRACT = 1
EXIT_OK, EXIT_NEGATIVE, EXIT_USAGE, EXIT_NOPROC, EXIT_INTERNAL, EXIT_REFUSED = 0, 1, 2, 3, 4, 5
COMMON_KEYS = ("tool", "cmd", "contract", "ok", "error", "pid", "run_dir", "granted")
HOOK_NAMES = ("putin", "takeout")
CHECK_STAGES = ("start", "launch", "end")
# Image names the guards refuse on. A dict so the selftest can point them at harmless names.
GUARD_NAMES = {"grb": list(GAME_NAMES), "atk": ["AnvilToolkit.exe"]}
NO_WINDOW = 0x08000000 if os.name == "nt" else 0      # CREATE_NO_WINDOW: a console child never shows one


# =========================================================================== exits and output

class ToolExit(Exception):
    """Ends a command with an exit code and a one-line error. The JSON is still printed;
    `fields` are merged into it."""
    code = EXIT_INTERNAL

    def __init__(self, msg, **fields):
        super().__init__(msg)
        self.fields = fields


class Negative(ToolExit):
    code = EXIT_NEGATIVE


class Usage(ToolExit):
    code = EXIT_USAGE


class NoProcess(ToolExit):
    code = EXIT_NOPROC


class Refused(ToolExit):
    code = EXIT_REFUSED


def say(*args, **kw):
    """Every human line goes to stderr: stdout carries only the JSON object."""
    kw.setdefault("file", sys.stderr)
    print(*args, **kw)


def one_line(text):
    return re.sub(r"\s*\n\s*", " | ", str(text).strip()) or None


def guard_running(kind):
    """[pid] of live processes the guard `kind` ('grb' or 'atk') refuses on."""
    names = {n.lower() for n in GUARD_NAMES[kind]}
    return [pid for pid, _, e in list_processes() if e.lower() in names]


# =========================================================================== small helpers

def now_iso():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def scrub(text):
    """Pseudonymity: the profile path and the account name never reach a report."""
    if not text:
        return text
    prof = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    user = os.environ.get("USERNAME") or os.path.basename(prof)
    if prof:
        text = re.sub(re.escape(prof), r"C:\\Users\\<user>", text, flags=re.I)
        text = re.sub(re.escape(prof.replace("\\", "/")), "C:/Users/<user>", text, flags=re.I)
    if user and len(user) >= 3:
        text = re.sub(r"(?i)(\\Users\\|/Users/|/c/Users/)" + re.escape(user) + r"\b", r"\1<user>", text)
    return text


def scrub_obj(o):
    """scrub() every string in a JSON-able structure. Scrub before json.dumps, never after: JSON doubles
    each backslash, so the profile path no longer matches in the encoded text."""
    if isinstance(o, str):
        return scrub(o)
    if isinstance(o, dict):
        return {k: scrub_obj(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [scrub_obj(v) for v in o]
    return o


# =========================================================================== run folders other processes can see

def packaged_python():
    """True for the Microsoft Store build of Python (an MSIX package under WindowsApps)."""
    return any("\\windowsapps\\" in os.path.normcase(p or "") for p in (sys.executable, sys.prefix))


def child_sees(path):
    """True if a non-Python process (cmd.exe; PowerShell for a path with a %) sees `path`, False if
    it doesn't, None if that can't be told. The Microsoft Store build of Python is an MSIX package:
    new files and folders it creates under %LOCALAPPDATA% or %APPDATA% go to the package's private
    LocalCache, so Python sees them and powershell.exe -File, cmd and Explorer don't (S1a's first
    run, 2026-12-03). %TEMP% and %USERPROFILE% are not redirected."""
    if not IS_WIN:
        return None
    path = os.path.abspath(path)
    try:
        if "%" in path:              # cmd would expand %NAME%; PowerShell's -LiteralPath takes it as is
            lit = path.replace("'", "''")
            argv = ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                    f"if (Test-Path -LiteralPath '{lit}') {{ exit 0 }} else {{ exit 7 }}"]
            p = subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=60)
        else:
            # one command-line string: a list would be re-quoted by list2cmdline, and cmd would
            # then look for a path with backslash-quotes in it (always "not there")
            comspec = os.environ.get("COMSPEC") or os.path.join(os.environ.get("SystemRoot", "C:\\Windows"),
                                                                "System32", "cmd.exe")
            p = subprocess.run(f'"{comspec}" /d /v:off /c if exist "{path}" (exit 0) else (exit 7)',
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return {0: True, 7: False}.get(p.returncode)


def invisible_why(path):
    """The refusal for a folder other processes can't see."""
    who = ("this Python is the Microsoft Store build, which hides new files under %LOCALAPPDATA% and "
           "%APPDATA% from every other process" if packaged_python() else
           "another process can't see what this one wrote there")
    return (f"refused: the run folder {scrub(path)} exists for Python but not for cmd.exe: {who}. PowerShell "
            f"couldn't run a hook from it, and nobody could open its logs. Give --run-root or --run-dir "
            f"outside AppData (the default, %USERPROFILE%\\grb_harness\\runs, works)")


def ensure_run_dir(run_dir):
    """Create the run folder, then check that a process other than Python sees a file in it.
    Refused (nothing done yet) if not; None from child_sees (can't tell) lets it pass."""
    os.makedirs(run_dir, exist_ok=True)
    probe = os.path.join(run_dir, ".visible")
    with open(probe, "w", encoding="utf-8") as f:
        f.write("a non-Python process must see this file\n")
    try:
        seen = child_sees(probe)
    finally:
        try:
            os.remove(probe)
        except OSError:
            pass
    if seen is False:
        raise Refused(invisible_why(run_dir), run_dir_visible=False)
    return seen


def mb(n):
    return None if n is None else round(n / 1048576.0, 1)


def is_under(path, root):
    if not root:
        return False
    try:
        p = os.path.normcase(os.path.realpath(path))
        r = os.path.normcase(os.path.realpath(root))
    except OSError:
        return False
    return p == r or p.startswith(r.rstrip("\\/") + os.sep)


def sha256_file(path, chunk=4 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest().upper()


# =========================================================================== memory cap

def memory_cap(mb_limit=1536):
    """Job Object cap on this process (and its children), per process, with breakaway allowed so
    a game started with CREATE_BREAKAWAY_FROM_JOB is never capped. Same pattern as grw2grb.py."""
    if not IS_WIN:
        return False
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_longlong), ("b", ctypes.c_longlong), ("LimitFlags", wt.DWORD),
                    ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wt.DWORD),
                    ("f", ctypes.c_size_t), ("g", wt.DWORD), ("h", wt.DWORD)]

    class Ext(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("IoInfo", ctypes.c_ulonglong * 6),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcess", ctypes.c_size_t), ("PeakJob", ctypes.c_size_t)]

    k32.CreateJobObjectW.restype = wt.HANDLE
    k32.GetCurrentProcess.restype = wt.HANDLE
    job = k32.CreateJobObjectW(None, None)
    if not job:
        return False
    info = Ext()
    info.Basic.LimitFlags = 0x100 | 0x800          # PROCESS_MEMORY | BREAKAWAY_OK
    info.ProcessMemoryLimit = mb_limit << 20
    ok = k32.SetInformationJobObject(wt.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info))
    ok = ok and k32.AssignProcessToJobObject(wt.HANDLE(job), wt.HANDLE(k32.GetCurrentProcess()))
    memory_cap._job = job
    return bool(ok)


# =========================================================================== Win32 layer

if IS_WIN:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    g32 = ctypes.WinDLL("gdi32", use_last_error=True)
    LRESULT = ctypes.c_ssize_t

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD),
                    ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                    ("szExeFile", wt.WCHAR * 260)]

    class IO_COUNTERS(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in
                    ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                     "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)] + \
                   [(n, ctypes.c_size_t) for n in
                    ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                     "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                     "PagefileUsage", "PeakPagefileUsage")]

    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                    ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                    ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                    ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]

    class BITMAPINFO(ctypes.Structure):
        _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wt.DWORD * 3)]

    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def _sig(dll, name, res, *args):
        fn = getattr(dll, name)
        fn.restype = res
        fn.argtypes = list(args)
        return fn

    _sig(k32, "CreateToolhelp32Snapshot", wt.HANDLE, wt.DWORD, wt.DWORD)
    _sig(k32, "Process32FirstW", wt.BOOL, wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
    _sig(k32, "Process32NextW", wt.BOOL, wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W))
    _sig(k32, "CloseHandle", wt.BOOL, wt.HANDLE)
    _sig(k32, "OpenProcess", wt.HANDLE, wt.DWORD, wt.BOOL, wt.DWORD)
    _sig(k32, "GetExitCodeProcess", wt.BOOL, wt.HANDLE, ctypes.POINTER(wt.DWORD))
    _sig(k32, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
    _sig(k32, "GetProcessTimes", wt.BOOL, wt.HANDLE, ctypes.POINTER(wt.FILETIME),
         ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME))
    _sig(k32, "GetProcessIoCounters", wt.BOOL, wt.HANDLE, ctypes.POINTER(IO_COUNTERS))
    _sig(k32, "K32GetProcessMemoryInfo", wt.BOOL, wt.HANDLE,
         ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wt.DWORD)
    _sig(u32, "EnumWindows", wt.BOOL, WNDENUMPROC, wt.LPARAM)
    _sig(u32, "GetWindowThreadProcessId", wt.DWORD, wt.HWND, ctypes.POINTER(wt.DWORD))
    _sig(u32, "GetClassNameW", ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
    _sig(u32, "GetWindowTextW", ctypes.c_int, wt.HWND, wt.LPWSTR, ctypes.c_int)
    _sig(u32, "IsWindowVisible", wt.BOOL, wt.HWND)
    _sig(u32, "IsIconic", wt.BOOL, wt.HWND)
    _sig(u32, "IsWindow", wt.BOOL, wt.HWND)
    _sig(u32, "IsHungAppWindow", wt.BOOL, wt.HWND)
    _sig(u32, "GetClientRect", wt.BOOL, wt.HWND, ctypes.POINTER(wt.RECT))
    _sig(u32, "GetWindowRect", wt.BOOL, wt.HWND, ctypes.POINTER(wt.RECT))
    _sig(u32, "ClientToScreen", wt.BOOL, wt.HWND, ctypes.POINTER(wt.POINT))
    _sig(u32, "GetDC", wt.HDC, wt.HWND)
    _sig(u32, "ReleaseDC", ctypes.c_int, wt.HWND, wt.HDC)
    _sig(u32, "PrintWindow", wt.BOOL, wt.HWND, wt.HDC, wt.UINT)
    _sig(g32, "CreateCompatibleDC", wt.HDC, wt.HDC)
    _sig(g32, "CreateCompatibleBitmap", wt.HBITMAP, wt.HDC, ctypes.c_int, ctypes.c_int)
    _sig(g32, "SelectObject", wt.HGDIOBJ, wt.HDC, wt.HGDIOBJ)
    _sig(g32, "DeleteObject", wt.BOOL, wt.HGDIOBJ)
    _sig(g32, "DeleteDC", wt.BOOL, wt.HDC)
    _sig(g32, "BitBlt", wt.BOOL, wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
         wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD)
    _sig(g32, "GetDIBits", ctypes.c_int, wt.HDC, wt.HBITMAP, wt.UINT, wt.UINT, ctypes.c_void_p,
         ctypes.POINTER(BITMAPINFO), wt.UINT)

    try:   # physical pixels from GetWindowRect, whatever the target's DPI awareness
        u32.SetProcessDpiAwarenessContext.restype = wt.BOOL
        u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except (AttributeError, OSError):
        pass

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
STILL_ACTIVE = 259


def _ft(ft):
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def list_processes():
    """[(pid, ppid, exe)] from a Toolhelp snapshot."""
    out = []
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == wt.HANDLE(-1).value:
        return out
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(e)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out.append((e.th32ProcessID, e.th32ParentProcessID, e.szExeFile))
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


def descendants(root_pid, procs):
    kids = {}
    for pid, ppid, _ in procs:
        kids.setdefault(ppid, []).append(pid)
    seen, todo = {root_pid}, [root_pid]
    while todo:
        for c in kids.get(todo.pop(), []):
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return seen


class Proc:
    """A query-only handle on one process: no VM_READ, no write, nothing that touches its memory."""

    def __init__(self, pid, exe):
        self.pid, self.exe = pid, exe
        self.h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid)
        self.created = None
        self.exit_code = None
        self.exited_at = None
        self.first_seen = time.time()
        self._last_cpu = None
        if self.h:
            c, e, kt, ut = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
            if k32.GetProcessTimes(self.h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut)):
                self.created = _ft(c) / 1e7 - 11644473600.0

    def alive(self):
        if not self.h:
            return False
        if self.exit_code is not None:
            return False
        if k32.WaitForSingleObject(self.h, 0) == 0:
            code = wt.DWORD()
            k32.GetExitCodeProcess(self.h, ctypes.byref(code))
            self.exit_code = code.value
            self.exited_at = time.time()
            return False
        return True

    def metrics(self):
        """{'cpu_s', 'read', 'write', 'reads', 'ws'}; any field may be None."""
        m = {"cpu_s": None, "read": None, "write": None, "reads": None, "ws": None}
        if not self.h:
            return m
        c, e, kt, ut = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
        if k32.GetProcessTimes(self.h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(kt), ctypes.byref(ut)):
            m["cpu_s"] = (_ft(kt) + _ft(ut)) / 1e7
        io = IO_COUNTERS()
        if k32.GetProcessIoCounters(self.h, ctypes.byref(io)):
            m["read"], m["write"], m["reads"] = io.ReadTransferCount, io.WriteTransferCount, io.ReadOperationCount
        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        if k32.K32GetProcessMemoryInfo(self.h, ctypes.byref(pmc), pmc.cb):
            m["ws"] = pmc.WorkingSetSize
        return m

    def close(self):
        if self.h:
            k32.CloseHandle(self.h)
            self.h = None


def windows_of(pids):
    """Top-level windows owned by `pids`: [{hwnd, pid, cls, title, visible, iconic, w, h}]."""
    pids = set(pids)
    out = []

    def cb(hwnd, lp):
        pid = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value in pids:
            cls = ctypes.create_unicode_buffer(256)
            u32.GetClassNameW(hwnd, cls, 256)
            title = ctypes.create_unicode_buffer(256)
            u32.GetWindowTextW(hwnd, title, 256)
            r = wt.RECT()
            u32.GetWindowRect(hwnd, ctypes.byref(r))
            out.append({"hwnd": hwnd, "pid": pid.value, "cls": cls.value, "title": title.value,
                        "visible": bool(u32.IsWindowVisible(hwnd)), "iconic": bool(u32.IsIconic(hwnd)),
                        "w": r.right - r.left, "h": r.bottom - r.top})
        return True

    u32.EnumWindows(WNDENUMPROC(cb), 0)
    return out


def main_window(wins):
    """The window to judge: the engine window, else the splash, else the largest visible one."""
    vis = [w for w in wins if w["visible"]]
    for cls in (ENGINE_CLASS, SPLASH_CLASS):
        for w in vis:
            if w["cls"] == cls:
                return w
    vis.sort(key=lambda w: w["w"] * w["h"], reverse=True)
    return vis[0] if vis and vis[0]["w"] * vis[0]["h"] > 64 * 64 else None


def is_hung(hwnd):
    return bool(u32.IsHungAppWindow(hwnd))


# =========================================================================== capture and images

def capture(hwnd, method):
    """(w, h, bgra bytes) of the window's client area, or None. method: 'printwindow' or 'screen'."""
    r = wt.RECT()
    if not u32.GetClientRect(hwnd, ctypes.byref(r)):
        return None
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0 or w > 16384 or h > 16384:
        return None
    src = u32.GetDC(None if method == "screen" else hwnd)
    mem = g32.CreateCompatibleDC(src)
    bmp = g32.CreateCompatibleBitmap(src, w, h)
    old = g32.SelectObject(mem, bmp)
    try:
        if method == "screen":
            pt = wt.POINT(0, 0)
            u32.ClientToScreen(hwnd, ctypes.byref(pt))
            ok = g32.BitBlt(mem, 0, 0, w, h, src, pt.x, pt.y, 0x00CC0020 | 0x40000000)
        else:
            ok = u32.PrintWindow(hwnd, mem, 3)       # PW_CLIENTONLY | PW_RENDERFULLCONTENT
        if not ok:
            return None
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth, bmi.bmiHeader.biHeight = w, -h      # top-down
        bmi.bmiHeader.biPlanes, bmi.bmiHeader.biBitCount = 1, 32
        buf = ctypes.create_string_buffer(w * h * 4)
        if g32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bmi), 0) != h:
            return None
        return w, h, buf.raw
    finally:
        g32.SelectObject(mem, old)
        g32.DeleteObject(bmp)
        g32.DeleteDC(mem)
        u32.ReleaseDC(None if method == "screen" else hwnd, src)


def png_bytes(w, h, bgra):
    """A PNG (RGB, filter 0) from top-down BGRA. Stdlib only."""
    n = w * h
    rgb = bytearray(n * 3)
    rgb[0::3], rgb[1::3], rgb[2::3] = bgra[2::4], bgra[1::4], bgra[0::4]
    stride = w * 3
    raw = bytearray()
    for y in range(h):
        raw += b"\x00"
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


_GRID = {}


class Frame:
    """A captured frame as layer 2's detectors take it: w, h and top-down BGRA bytes."""
    __slots__ = ("w", "h", "data")

    def __init__(self, w, h, data):
        self.w, self.h, self.data = w, h, data


MINIMAP_FRAMES = 2      # HUD-minimap frames in a row for "world" (~2 s at --interval 2; layer 2 waits 3 s)


def load_minimap():
    """(detector, error): layer 2's minimap(frame) from grb_drive.py next to this file, or (None, why).
    Layer 2 owns the detector and its fit (GRB windowed at 1584x861, notes 1.x section 3.1); layer 1
    only calls it on frames it already grabs. Importing grb_drive sets no DPI mode and holds nothing:
    that happens only in its main()."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    try:
        from grb_drive import minimap as fn
        return fn, None
    except Exception as e:           # layer 2 missing or mid-edit: the read volume still decides
        return None, f"{type(e).__name__}: {e}"


def frame_stats(w, h, bgra):
    """Cheap picture statistics: mean luma, a 96x96 luma sample (for 'did it change'),
    a 17x9 block-mean thumbnail and a 144-bit difference hash (for matching references)."""
    key = (w, h)
    if key not in _GRID:
        xs = [min(w - 1, int((i + 0.5) * w / 96)) for i in range(96)]
        ys = [min(h - 1, int((j + 0.5) * h / 96)) for j in range(96)]
        _GRID[key] = [(y * w + x) * 4 for y in ys for x in xs]
    samples = bytearray(len(_GRID[key]))
    for i, o in enumerate(_GRID[key]):
        samples[i] = (bgra[o + 2] * 299 + bgra[o + 1] * 587 + bgra[o] * 114) // 1000
    # 17x9 thumbnail from the 96x96 sample grid
    thumb = []
    for ty in range(9):
        y0, y1 = ty * 96 // 9, (ty + 1) * 96 // 9
        for tx in range(17):
            x0, x1 = tx * 96 // 17, (tx + 1) * 96 // 17
            s = c = 0
            for y in range(y0, y1):
                row = y * 96
                for x in range(x0, x1):
                    s += samples[row + x]
                    c += 1
            thumb.append(s // max(c, 1))
    bits = 0
    for ty in range(9):
        for tx in range(16):
            bits = (bits << 1) | (1 if thumb[ty * 17 + tx] > thumb[ty * 17 + tx + 1] else 0)
    return {"luma": round(sum(samples) / len(samples), 1), "samples": bytes(samples),
            "thumb": bytes(thumb).hex(), "dhash": "%036x" % bits}


def change_fraction(a, b, tol=12):
    """Share of the 96x96 luma samples that moved by more than `tol`."""
    if not a or not b or len(a) != len(b):
        return None
    return sum(1 for x, y in zip(a, b) if abs(x - y) > tol) / len(a)


def hamming(h1, h2):
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


def match_ref(refs, dhash, max_bits=28):
    """(label, distance) of the nearest reference within max_bits, else (None, best distance)."""
    best = (None, None)
    for r in refs or []:
        d = hamming(r["dhash"], dhash)
        if best[1] is None or d < best[1]:
            best = (r["label"], d)
    if best[1] is not None and best[1] > max_bits:
        return None, best[1]
    return best


# =========================================================================== install, launcher, logs

def steam_dir():
    for hive, key in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")):
        try:
            with winreg.OpenKey(hive, key) as k:
                for name in ("SteamPath", "InstallPath"):
                    try:
                        p = winreg.QueryValueEx(k, name)[0]
                        if p and os.path.isdir(p):
                            return os.path.normpath(p)
                    except OSError:
                        pass
        except OSError:
            pass
    return None


_VDF_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])|(//[^\n]*)|([^\s{}"]+)')
STEAM_ID64_BASE = 76561197960265728          # SteamID64 - this = the account id, userdata's folder name


def vdf_load(text):
    """Valve's KeyValues text (localconfig.vdf, loginusers.vdf) as nested dicts of strings. Keys keep
    their case; of a repeated key the first wins. Raises ValueError on a broken file."""
    root, key = {}, None
    stack = [root]
    for m in _VDF_TOKEN.finditer(text):
        q, brace, comment, bare = m.groups()
        if comment is not None:
            continue
        if brace == "{":
            if key is None:
                raise ValueError("a { with no key before it")
            d = {}
            stack[-1].setdefault(key, d)              # a repeated key's block is parsed and dropped
            stack.append(d)
            key = None
        elif brace == "}":
            if key is not None or len(stack) == 1:
                raise ValueError("a key with no value, or an unmatched }")
            stack.pop()
        else:
            tok = q if q is not None else bare
            if q is not None:
                tok = re.sub(r"\\(.)", lambda e: {"n": "\n", "t": "\t"}.get(e.group(1), e.group(1)), tok)
            if key is None:
                key = tok
            else:
                stack[-1].setdefault(key, tok)
                key = None
    if len(stack) != 1 or key is not None:
        raise ValueError("the file ends inside a block")
    return root


def kv_get(d, key):
    """A KeyValues lookup, case-insensitive as Steam's own; None if absent or d isn't a block."""
    if not isinstance(d, dict):
        return None
    if key in d:
        return d[key]
    lk = key.lower()
    return next((v for k, v in d.items() if k.lower() == lk), None)


def steam_account(steam):
    """(account id, how) of the Steam account in use: the running client's ActiveUser, else
    loginusers.vdf's MostRecent. (None, why) if neither says. The id never leaves this process
    in a report: it names a folder under userdata."""
    if IS_WIN:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess") as k:
                v = int(winreg.QueryValueEx(k, "ActiveUser")[0] or 0)
            if v:
                return v, "the running Steam client's active user"
        except (OSError, ValueError, TypeError):
            pass
    try:
        with open(os.path.join(steam, "config", "loginusers.vdf"), encoding="utf-8", errors="replace") as f:
            users = kv_get(vdf_load(f.read()), "users") or {}
    except (OSError, ValueError):
        users = {}
    recent = [k for k, v in users.items() if kv_get(v, "MostRecent") == "1" and k.isdigit()]
    if len(recent) == 1:
        return int(recent[0]) - STEAM_ID64_BASE, "loginusers.vdf's most recent account"
    return None, "no Steam account in use found (Steam's ActiveUser is 0 and loginusers.vdf names no single most recent one)"


def steam_input_state(appid=STEAM_APPID, steam=None, account=None):
    """Is Steam Input off for GRB? Read-only, from the account's userdata\\<id>\\config\\localconfig.vdf:
      off True   GRB's own setting is "Disable Steam Input" (apps\\<appid>\\UseSteamControllerConfig
                 "0"; Steam > GRB > Properties > Controller), or GRB has none and Steam Input is off
                 for Xbox pads globally (SteamController_XBoxSupport "0");
      off False  anything else that is readable: GRB's setting is another value, or it has none and
                 the global Xbox support is on;
      off None   can't tell (no Steam, no account, no file, a broken file).
    Verified on SylDesk 2026-12-04: GRB's own "0" beside the global "1", the state in which pad
    buttons reached GRB (layer 2's notes, section 1.15). Which other values mean what is inferred,
    so only "0" counts as off. The JSON never carries the account id or the file's path."""
    out = {"app": str(appid), "off": None, "game": None, "xbox_global": None, "account_from": None, "why": None}
    steam = steam or steam_dir()
    if not steam:
        out["why"] = "Steam's folder was not found (HKCU\\Software\\Valve\\Steam SteamPath)"
        return out
    if account is None:
        account, how = steam_account(steam)
        if account is None:
            out["why"] = how
            return out
    else:
        how = "given"
    out["account_from"] = how
    lc = os.path.join(steam, "userdata", str(account), "config", "localconfig.vdf")
    try:
        if os.path.getsize(lc) > 64 << 20:
            out["why"] = "the account's localconfig.vdf is over 64 MB; not read"
            return out
        with open(lc, encoding="utf-8", errors="replace") as f:
            root = vdf_load(f.read())
    except OSError:
        out["why"] = "the account's localconfig.vdf could not be read"
        return out
    except ValueError as e:
        out["why"] = f"the account's localconfig.vdf did not parse ({e})"
        return out
    store = kv_get(root, "UserLocalConfigStore") or root
    game = kv_get(kv_get(kv_get(store, "apps"), str(appid)), "UseSteamControllerConfig")
    xbox = kv_get(store, "SteamController_XBoxSupport")
    game = game if isinstance(game, str) else None
    xbox = xbox if isinstance(xbox, str) else None
    out.update(game=game, xbox_global=xbox)
    if game == "0":
        out.update(off=True, why="GRB's own setting: Steam Input disabled (UseSteamControllerConfig \"0\")")
    elif game is None and xbox == "0":
        out.update(off=True, why="no setting of GRB's own; Steam Input off for Xbox pads globally")
    elif game is None and xbox is None:
        out["why"] = "neither GRB's own setting nor the global Xbox one is in localconfig.vdf"
    else:
        out.update(off=False, why=f"Steam Input is on for GRB (its setting {game!r}, the global Xbox support "
                                  f"{xbox!r}): Steam > GRB > Properties > Controller > Disable Steam Input")
    return out


def find_install(explicit=None):
    """GRB's folder: --install, $GRB_INSTALL, Steam's library folders, then the two known machines."""
    cands = [explicit, os.environ.get("GRB_INSTALL")]
    sd = steam_dir()
    if sd:
        lib = os.path.join(sd, "steamapps", "libraryfolders.vdf")
        try:
            for p in re.findall(r'"path"\s+"([^"]+)"', open(lib, encoding="utf-8", errors="replace").read()):
                cands.append(os.path.join(p.replace("\\\\", "\\"), "steamapps", "common", "Ghost Recon Breakpoint"))
        except OSError:
            pass
    cands += [r"H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint",     # SylDesk
              r"D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"]     # SylG5
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "GRB.exe")):
            return os.path.normpath(c)
    return None


def ubisoft_dir():
    for key in (r"SOFTWARE\WOW6432Node\Ubisoft\Launcher", r"SOFTWARE\Ubisoft\Launcher"):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
                p = winreg.QueryValueEx(k, "InstallDir")[0]
                if p and os.path.isdir(p):
                    return os.path.normpath(p)
        except OSError:
            pass
    p = r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher"
    return p if os.path.isdir(p) else None


def documents_dir():
    """The real Documents folder (on SylDesk it is redirected into OneDrive)."""
    if not IS_WIN:
        return os.path.expanduser("~/Documents")

    class GUID(ctypes.Structure):
        _fields_ = [("a", wt.DWORD), ("b", wt.WORD), ("c", wt.WORD), ("d", ctypes.c_ubyte * 8)]

    fid = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
    p = ctypes.c_wchar_p()
    sh = ctypes.WinDLL("shell32")
    ole = ctypes.WinDLL("ole32")
    try:
        if sh.SHGetKnownFolderPath(ctypes.byref(fid), 0, None, ctypes.byref(p)) == 0:
            return p.value
    finally:
        ole.CoTaskMemFree(p)
    return os.path.expanduser("~/Documents")


def grb_user_dir():
    return os.path.join(documents_dir(), "My Games", "Ghost Recon Breakpoint")


def read_ini(path):
    out = {}
    try:
        for line in open(path, encoding="utf-8-sig", errors="replace"):
            if "=" in line:
                k, v = line.strip().split("=", 1)
                out[k] = v
    except OSError:
        pass
    return out


def build_string(install):
    """The build string at docs/15's offset, or None if the exe moved it (i.e. it changed)."""
    try:
        with open(os.path.join(install, "GRB.exe"), "rb") as f:
            f.seek(BUILD_OFFSET)
            b = f.read(200)
    except OSError:
        return None
    if not b.startswith(b"ChangeList:"):
        return None
    return b.split(b"\x00")[0].decode("ascii", "replace")


class LogTail:
    """Reads only what a log gains after we start watching. Survives rotation (size shrinks)."""

    def __init__(self, path):
        self.path = path
        try:
            self.pos = os.path.getsize(path)
        except OSError:
            self.pos = 0
        self.lines = []

    def poll(self):
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return []
        if size < self.pos:
            self.pos = 0
        if size == self.pos:
            return []
        with open(self.path, "rb") as f:
            f.seek(self.pos)
            data = f.read(min(size - self.pos, 4 << 20))
        self.pos += len(data)
        new = data.decode("utf-8", "replace").splitlines()
        self.lines += new
        return new


LAUNCHER_RE = re.compile(r"Game with process id (\d+) (connected|disconnected|has been started with product id (\d+))")
API_R1_RE = re.compile(r"^\[\s*(\d+)\]\s+(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)")


def parse_launcher(lines):
    """[(pid, event, product_id)] from Ubisoft Connect's launcher_log.txt lines."""
    out = []
    for ln in lines:
        m = LAUNCHER_RE.search(ln)
        if m:
            ev = "started" if m.group(2).startswith("has been started") else m.group(2)
            out.append((int(m.group(1)), ev, int(m.group(3)) if m.group(3) else None))
    return out


def evidence_paths(install, ubi):
    """Files whose appearance or change says something about a crash or a launch."""
    pats = []
    if install:
        pats += [os.path.join(install, "graphicstatedump.txt"), os.path.join(install, "ReShade.log"),
                 os.path.join(install, "logs", "*")]
    tmp = os.environ.get("TEMP") or tempfile.gettempdir()
    pats += [os.path.join(tmp, "Ubisoft", "*")]
    la = os.environ.get("LOCALAPPDATA")
    if la:
        pats += [os.path.join(la, "CrashDumps", "GRB*.dmp")]
    ud = grb_user_dir()
    pats += [os.path.join(ud, "BOOT"), os.path.join(ud, "GRB.ini")]
    if ubi:
        pats += [os.path.join(ubi, "logs", "game_starter_log.txt"), os.path.join(ubi, "crashes", "*")]
    return pats


def evidence_snapshot(pats):
    import glob
    snap = {}
    for p in pats:
        for f in glob.glob(p):
            try:
                st = os.stat(f)
                if os.path.isfile(f):
                    snap[f] = (st.st_size, st.st_mtime)
            except OSError:
                pass
    return snap


def evidence_diff(before, after):
    out = []
    for f, v in after.items():
        if f not in before:
            out.append(("new", f, v[0]))
        elif before[f] != v:
            out.append(("changed", f, v[0]))
    return out


# =========================================================================== hooks: runbook blocks

FENCE_RE = re.compile(r"^(\s*)(```+|~~~+)\s*([\w+-]*)\s*$")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def extract_blocks(md_text, heading_sub):
    """Fenced code blocks under the first heading containing `heading_sub`, up to the next
    heading of the same or a higher level. Indented fences (inside list items) are dedented.
    Fences are tracked over the whole file, so a PowerShell `# comment` is never a heading."""
    lines = md_text.replace("\r\n", "\n").split("\n")
    level, blocks, cur, fence, indent = None, [], None, None, 0
    for ln in lines:
        f = FENCE_RE.match(ln)
        if fence is None:
            if f:
                fence, indent = f.group(2), len(f.group(1))
                cur = [] if level is not None else None
                continue
            h = HEAD_RE.match(ln)
            if h:
                if level is None:
                    if heading_sub.lower() in h.group(2).lower():
                        level = len(h.group(1))
                elif len(h.group(1)) <= level:
                    break
            continue
        if f and not f.group(3) and f.group(2)[0] == fence[0] and len(f.group(2)) >= len(fence):
            if cur is not None:
                blocks.append("\n".join(cur))
            fence, cur = None, None
            continue
        if cur is not None:
            cur.append(ln[indent:] if ln[:indent].strip() == "" else ln)
    if level is None:
        raise ValueError(f"no heading containing {heading_sub!r}")
    return blocks


ASSIGN_RE = re.compile(r"^\s*\$\w+\s*=")


def resolve_path(p):
    """A path from a hooks file; `<repo>` stands for this repo's root (for runbooks kept in meta/)."""
    return os.path.normpath(p.replace("<repo>", REPO))


def runbook_path(spec):
    """The hook's runbook path, `<repo>` resolved."""
    return resolve_path(spec["runbook"])


def prelude_path(spec):
    """The prelude's runbook (schema 2's `prelude.runbook`), defaulting to the hook's own."""
    pre = spec.get("prelude") or {}
    return resolve_path(pre["runbook"]) if pre.get("runbook") else runbook_path(spec)


def _block(text, heading, idx, path):
    blocks = extract_blocks(text, heading)
    if not 0 <= idx < len(blocks):
        raise ValueError(f"{path}: the heading containing {heading!r} has {len(blocks)} fenced block(s); "
                         f"block {idx} not found")
    return blocks[idx]


def _read_runbook(path):
    return open(path, encoding="utf-8-sig", errors="strict").read()


def build_hook_script(spec):
    """The script a hook runs: the prelude (variables) + the runbook block, both extracted from
    their runbooks at run time. The prelude reads `prelude.runbook` if given, else the hook's own
    runbook. Returns (script_text, source_note)."""
    path = runbook_path(spec)
    text = _read_runbook(path)
    parts, notes = [], []
    pre = spec.get("prelude")
    if pre:
        ppath = prelude_path(spec)
        ptext = text if os.path.normcase(ppath) == os.path.normcase(path) else _read_runbook(ppath)
        blk = _block(ptext, pre["heading"], pre.get("block", 0), ppath)
        if pre.get("assignments_only"):
            blk = "\n".join(l for l in blk.split("\n") if ASSIGN_RE.match(l))
        parts.append(blk)
        notes.append(f"prelude: {pre['heading']!r} block {pre.get('block', 0)}"
                     + (" (assignments only)" if pre.get("assignments_only") else "")
                     + (f" of {os.path.basename(ppath)}" if ptext is not text else ""))
    blk = _block(text, spec["heading"], spec.get("block", 0), path)
    parts.append(blk)
    notes.append(f"body: {spec['heading']!r} block {spec.get('block', 0)}")
    script = "\n".join(p.strip("\n") for p in parts) + "\n"
    return script, "; ".join(notes)


def hook_sha(script):
    return hashlib.sha256(script.replace("\r\n", "\n").encode("utf-8")).hexdigest().upper()


def load_hooks(path):
    """The hooks file as a dict. A file that can't be read or isn't a hooks file is a usage error."""
    try:
        spec = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Usage(f"cannot read the hooks file {path}: {type(e).__name__}: {e}")
    if not isinstance(spec, dict) or not isinstance(spec.get("hooks", {}), dict) \
            or not isinstance(spec.get("checks", {}), dict):
        raise Usage(f"{path} is not a hooks file (want an object with 'hooks' and 'checks')")
    spec["_path"] = os.path.abspath(path)
    return spec


def resolve_cwd(c):
    if not c or c == "<repo>":
        return REPO
    return c


class HookError(ValueError):
    """A hook that cannot be used: missing, its block not found, unpinned, or drifted."""


def hook_script(spec, name):
    """(script, note) for hook `name`, extracted now; HookError if it or its block isn't there."""
    hooks = spec.get("hooks") or {}
    if name not in hooks:
        raise HookError(f"no hook {name!r} in {spec.get('_path', 'the hooks file')}")
    try:
        return build_hook_script(hooks[name])
    except HookError:
        raise
    except (OSError, ValueError, KeyError) as e:
        raise HookError(f"hook {name!r}: {type(e).__name__}: {e}")


def verify_hook(spec, name):
    """(script, note) if the runbook block still hashes to its pin; raises HookError otherwise."""
    h = spec["hooks"].get(name) if isinstance(spec.get("hooks"), dict) else None
    script, note = hook_script(spec, name)
    got = hook_sha(script)
    want = (h.get("sha256") or "").upper()
    if not want:
        raise HookError(f"hook {name!r} has no pin; review it with `hook show` and pin it with `hook pin`")
    if got != want:
        raise HookError(f"hook {name!r}: the runbook block changed since it was pinned "
                        f"(pinned {want[:12]}…, now {got[:12]}…). Re-review and re-pin before any run.")
    return script, note


def run_hook(spec, name, run_dir, log=say):
    """Verify the pin, write the script into `run_dir`, run it with PowerShell (no window, no
    stdin), its output into a log there. 'exit' is None if it ran past the hook's timeout."""
    script, note = verify_hook(spec, name)
    h = spec["hooks"][name]
    ps1 = os.path.abspath(os.path.join(run_dir, f"hook_{name}.ps1"))
    with open(ps1, "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(script)
    out = os.path.abspath(os.path.join(run_dir, f"hook_{name}.log"))
    log(f"[{now_iso()}] hook {name}: {note}; running {os.path.basename(ps1)} in {scrub(resolve_cwd(h.get('cwd')))}")
    t0 = time.time()
    code, timed_out = None, False
    with open(out, "w", encoding="utf-8") as fo:
        try:
            p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                                "-File", ps1], cwd=resolve_cwd(h.get("cwd")), stdout=fo, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=h.get("timeout", 900))
            code = p.returncode
        except subprocess.TimeoutExpired:
            timed_out = True
    if timed_out:
        log(f"[{now_iso()}] hook {name}: stopped after its timeout of {h.get('timeout', 900)} s")
    return {"name": name, "exit": code, "timed_out": timed_out, "seconds": round(time.time() - t0, 1),
            "log": out, "script": ps1, "note": note, "sha256": hook_sha(script)}


def run_checks(spec, phase, run_dir=None, log=say):
    """Run the hooks file's checks for `phase` ('start', 'launch' or 'end'). Read-only: SHA-256 of
    a file, forge_inspect.py --folder (exit 0 = IN SYNC), or a command and its exit code."""
    results = []
    for c in spec.get("checks", {}).get(phase, []):
        kind, ok, detail = c.get("kind"), False, ""
        try:
            if kind == "sha256":
                got = sha256_file(c["path"])
                ok = got == c["expect"].upper()
                detail = f"{os.path.basename(c['path'])} {got[:8]}…{got[-4:]} (want {c['expect'][:8]}…)"
            elif kind == "sync":
                p = subprocess.run([sys.executable, os.path.join(HERE, "forge_inspect.py"), c["forge"],
                                    "--folder", c["folder"]], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", cwd=REPO, timeout=1800,
                                   stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
                ok = p.returncode == 0
                last = [l for l in p.stdout.splitlines() if "SYNC" in l or "entries" in l]
                detail = f"{os.path.basename(c['forge'])}: " + " | ".join(x.strip() for x in last[-2:])
            elif kind == "cmd":
                p = subprocess.run(c["argv"], capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", cwd=resolve_cwd(c.get("cwd")), timeout=c.get("timeout", 1800),
                                   stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
                ok = p.returncode == c.get("expect_exit", 0)
                if ok and c.get("expect_regex"):
                    ok = re.search(c["expect_regex"], p.stdout) is not None
                detail = f"exit {p.returncode}"
            else:
                detail = f"unknown check kind {kind!r}"
        except Exception as e:           # a check that cannot run is a failed check
            detail = f"{type(e).__name__}: {e}"
        results.append({"phase": phase, "kind": kind, "ok": ok, "detail": scrub(detail), "about": c.get("about", "")})
        log(f"[{now_iso()}] check {phase}: {'OK  ' if ok else 'FAIL'} {kind} {scrub(detail)}")
    return results


# =========================================================================== the watcher

class Watch:
    def __init__(self, a, log=say):
        self.a, self.log = a, log
        self.procs = {}                 # pid -> Proc
        self.target = None
        self.target_since = None
        self.followed = []              # pids in the order they were followed
        self.hang_kind = None
        self.events = []                # (t, text)
        self.samples = []
        self.shots = []
        self.reads = deque()            # (t, read bytes) of the current target
        self.phase, self.furthest = "waiting", "waiting"
        self.phase_at = {}
        self.hung_since = None
        self.last_change_t = None
        self.prev_samples = None
        self.capture_method = a.capture if a.capture != "auto" else None
        self.capture_busy = False
        self.capture_failed = 0
        self.settle_read = None
        self.loading_since = None
        self.world_by = None            # what put the watch in the world: settle, stream, load-timeout,
                                        # boot-timeout, attached, ref
        self.last_shot_t = -1e9
        self.ended = None               # (outcome, reason)
        self.refs = json.load(open(a.refs, encoding="utf-8"))["refs"] if a.refs else []
        self.last_ref = (None, None)
        self.last_frame = None
        self.crash_reporter_seen = False
        # the world by GRB's HUD minimap (layer 2's detector), unless --no-minimap; a selftest may pass
        # a.minimap_fn. None: the read volume alone decides, as before 2026-12-04
        if getattr(a, "no_minimap", False):
            self.minimap, self.minimap_error = None, "off (--no-minimap)"
        elif getattr(a, "minimap_fn", None):
            self.minimap, self.minimap_error = a.minimap_fn, None
        else:
            self.minimap, self.minimap_error = load_minimap()
        self.minimap_run, self.last_minimap = 0, None

    # ---- bookkeeping
    def event(self, t, text):
        self.events.append((round(t, 1), text))
        self.log(f"[{now_iso()}] +{t:6.1f}s {text}")

    def set_phase(self, t, ph, why=""):
        if ph == self.phase:
            return
        self.phase = ph
        self.phase_at.setdefault(ph, round(t, 1))
        if PHASE_RANK.get(ph, 0) >= PHASE_RANK.get(self.furthest, 0):
            self.furthest = ph
        self.event(t, f"phase -> {ph}" + (f" ({why})" if why else ""))
        self.want_shot = True

    def read_progress(self, now, window):
        """Bytes read over the last `window` seconds, or None if we haven't watched that long."""
        if not self.reads or now - self.reads[0][0] < window:
            return None
        base = None
        for t, r in self.reads:
            if t <= now - window:
                base = r
            else:
                break
        return None if base is None else self.reads[-1][1] - base

    # ---- capture with a timeout: a capture must never stall the watcher
    def grab(self, hwnd, timeout=3.0):
        if self.capture_busy:
            return None, "busy"
        methods = [self.capture_method] if self.capture_method else ["printwindow", "screen"]
        res = {}

        def work():
            try:
                for m in methods:
                    try:
                        r = capture(hwnd, m)
                    except Exception:
                        r = None
                    if r and any(r[2][2::4][::997]):        # not all black
                        res["v"], res["m"] = r, m
                        return
                    if r and "v" not in res:
                        res["v"], res["m"] = r, m
            finally:
                self.capture_busy = False                   # a parked capture frees the slot when it returns

        self.capture_busy = True
        th = threading.Thread(target=work, daemon=True)
        th.start()
        th.join(timeout)
        if th.is_alive():
            return None, "blocked"          # the thread stays parked until the window answers
        if "v" not in res:
            return None, "failed"
        if not self.capture_method and res["m"] and self.a.capture == "auto":
            lum = frame_stats(*res["v"])["luma"]
            if lum > 1:
                self.capture_method = res["m"]
        return res["v"], res["m"]

    def save_shot(self, t, frame, stats, why):
        w, h, bgra = frame
        name = f"{len(self.shots):03d}_{int(t):05d}s_{self.phase.replace('?', 'q')}.png"
        path = os.path.join(self.run_dir, "shots", name)
        with open(path, "wb") as f:
            f.write(png_bytes(w, h, bgra))
        rec = {"name": name, "t": round(t, 1), "phase": self.phase, "why": why, "w": w, "h": h,
               "luma": stats["luma"], "dhash": stats["dhash"], "thumb": stats["thumb"],
               "ref": self.last_ref[0], "ref_dist": self.last_ref[1]}
        self.shots.append(rec)
        with open(os.path.join(self.run_dir, "shots.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        self.last_shot_t = t

    # ---- the loop
    def run(self, run_dir):
        a = self.a
        self.run_dir = run_dir
        os.makedirs(os.path.join(run_dir, "shots"), exist_ok=True)
        self.start = time.time()
        self.want_shot = False
        names = {n.lower() for n in a.exe_names}
        ubi = a.ubisoft_dir
        self.tails = {}
        if ubi:
            for n in ("launcher_log.txt", "api_r1_log.txt"):
                p = os.path.join(ubi, "logs", n)
                if os.path.exists(p):
                    self.tails[n] = LogTail(p)
        self.ev_before = evidence_snapshot(a.evidence)
        last_exit_t = None
        ever_target = False
        sample_f = open(os.path.join(run_dir, "samples.jsonl"), "w", encoding="utf-8")
        try:
            while True:
                now = time.time()
                t = now - self.start
                plist = list_processes()
                if any(e.lower() == "uplaycrashreporter.exe" for _, _, e in plist) and not self.crash_reporter_seen:
                    self.crash_reporter_seen = True
                    self.event(t, "UplayCrashReporter.exe is running")
                allowed = descendants(a.descendants_of, plist) if a.descendants_of else None
                only = getattr(a, "pid", None)          # --pid: exactly that process, never by name
                for pid, ppid, exe in plist:
                    if pid in self.procs:
                        continue
                    if only is not None:
                        if pid != only:
                            continue
                    elif not (exe.lower() in names and (allowed is None or pid in allowed)):
                        continue
                    elif a.attach_only_new and pid in a.preexisting:
                        continue
                    p = Proc(pid, exe)
                    self.procs[pid] = p
                    self.event(t, f"process {exe} pid {pid} (parent {ppid}) seen")
                live = []
                for p in self.procs.values():
                    if p.alive():
                        live.append(p)
                    elif p.exited_at and not getattr(p, "_logged", False):
                        p._logged = True
                        last_exit_t = p.exited_at - self.start
                        self.event(t, f"process pid {p.pid} exited, code {p.exit_code} (0x{p.exit_code:08X}), "
                                      f"after {p.exited_at - (p.created or p.first_seen):.1f} s")
                for n, tail in self.tails.items():
                    for ln in tail.poll():
                        if n == "launcher_log.txt":
                            for pid, ev, prod in parse_launcher([ln]):
                                self.event(t, f"Ubisoft Connect: game pid {pid} {ev}" + (f" (product {prod})" if prod else ""))
                        else:
                            m = API_R1_RE.match(ln)
                            if m:
                                self.event(t, f"api_r1_log: new line from pid {m.group(1)}")
                # follow the newest live process
                live.sort(key=lambda p: (p.created or p.first_seen))
                tgt = live[-1] if live else None
                if tgt is not self.target:
                    if tgt is not None:
                        # a process that started before this watch: its start-up can't be timed
                        tgt.late = bool(tgt.created and tgt.created < self.start - 5)
                        if self.target is not None:
                            self.event(t, f"hand-off: now following pid {tgt.pid}")
                        else:
                            self.event(t, f"following pid {tgt.pid}"
                                          + (f" (running for {now - tgt.created:.0f} s before this watch)"
                                             if tgt.late else ""))
                        self.target, self.target_since = tgt, now
                        self.followed.append(tgt.pid)
                        self.reads.clear()
                        self.hung_since = None
                        self.last_change_t = None
                        self.prev_samples = None
                        self.settle_read = None
                        self.loading_since = None
                        if self.phase == "waiting":
                            self.set_phase(t, "starting")
                        ever_target = True
                    else:
                        self.target = None
                if self.target is None:
                    if ever_target and last_exit_t is not None and t - last_exit_t > a.handoff_grace:
                        lastp = max(self.procs.values(), key=lambda p: p.exited_at or 0)
                        code = lastp.exit_code
                        ev = evidence_diff(self.ev_before, evidence_snapshot(a.evidence))
                        crashy = [e for e in ev if re.search(r"graphicstatedump|\\logs\\|breport|\.dmp$|crashes", e[1], re.I)]
                        if code not in (0, None) or crashy or self.crash_reporter_seen:
                            self.ended = ("crash", f"pid {lastp.pid} exited with code 0x{(code or 0):08X}"
                                          + (f"; crash evidence: {len(crashy)} file(s)" if crashy else "")
                                          + ("; UplayCrashReporter ran" if self.crash_reporter_seen else ""))
                        elif PHASE_RANK.get(self.furthest, 0) <= PHASE_RANK["starting"]:
                            self.ended = ("exited-before-game", f"pid {lastp.pid} exited (code 0) and no other game "
                                          f"process appeared within {a.handoff_grace:.0f} s: Ubisoft Connect may be "
                                          f"waiting (sign-in, update) or the launch was refused")
                        else:
                            self.ended = ("exited", f"pid {lastp.pid} exited normally (code 0)")
                        break
                    if not ever_target and t > a.launch_timeout:
                        self.ended = ("no-process", f"no {'/'.join(a.exe_names)} within {a.launch_timeout:.0f} s"
                                      + (" (Steam's DX11/Vulkan picker, a Steam or Ubisoft Connect update, or a sign-in?)"
                                         if a.launch != "none" else ""))
                        break
                    if getattr(a, "stop_file", None) and os.path.exists(a.stop_file):
                        self.ended = ("stopped", "the stop file appeared before any game process; nothing done")
                        break
                    if t > a.max_seconds:
                        self.ended = ("timeout", f"watch reached {a.max_seconds:.0f} s with no game process")
                        break
                    time.sleep(a.interval)
                    continue
                # ---- sample the target
                tp = self.target
                m = tp.metrics()
                if m["read"] is not None:
                    self.reads.append((now, m["read"]))
                    while len(self.reads) > 2 and now - self.reads[1][0] > max(a.stall, a.settle_secs) + 30:
                        self.reads.popleft()
                cpu = None
                if m["cpu_s"] is not None and tp._last_cpu:
                    dt = now - tp._last_cpu[1]
                    cpu = round((m["cpu_s"] - tp._last_cpu[0]) / dt, 2) if dt > 0 else None
                if m["cpu_s"] is not None:
                    tp._last_cpu = (m["cpu_s"], now)
                age = now - (tp.created or tp.first_seen)
                # the start-up rules (splash-timeout, boot-timeout) time a late-attached process
                # from when this watch began following it, not from its real start
                start_age = now - self.target_since if getattr(tp, "late", False) else age
                wins = windows_of([tp.pid])
                classes = sorted({w["cls"] for w in wins})
                mw = main_window(wins)
                hung = bool(mw and is_hung(mw["hwnd"]))
                if hung:
                    self.hung_since = self.hung_since or now
                else:
                    self.hung_since = None
                # ---- phases from windows and reads
                has_engine = any(w["cls"] == ENGINE_CLASS for w in wins)
                has_splash = any(w["cls"] == SPLASH_CLASS for w in wins)
                read_total = m["read"] or 0
                prog = self.read_progress(now, a.settle_secs)
                if getattr(tp, "late", False) and not getattr(tp, "classified", False):
                    tp.classified = True
                    if has_engine and read_total >= a.world_min_read:
                        # already read past the world threshold: it has loaded a world, so the
                        # start-up and load rules don't apply to it
                        self.settle_read = read_total
                        self.world_by = "attached"
                        self.set_phase(t, "world?", f"attached to a running game, {mb(read_total)} MB "
                                                    f"read: past the world threshold")
                if self.phase in ("starting", "splash") and has_splash and not has_engine:
                    self.set_phase(t, "splash")
                if has_engine and PHASE_RANK.get(self.phase, 0) < PHASE_RANK["boot"]:
                    self.set_phase(t, "boot", f"engine window after {age:.1f} s")
                # not from select? or loading-settled?: reads resuming there go through "loading",
                # whose settle guard keeps a 20-s window that is still mostly idle at the load's first
                # tick from reading as eased (the window round of 2026-12-04 09:33 caught it)
                skipped = self.phase in ("boot", "menu?", "menu")
                if skipped and has_engine and read_total >= a.world_min_read and prog is not None \
                        and prog < a.world_settle_bytes:
                    # past the world threshold without a "loading" phase: the maintainer clicked through
                    # the title and the menu before reads settled (S1, 2026-12-04: still "boot" at
                    # 3,248 MB, in the world). The menu never reads 1.5 GB, so this is a world
                    self.settle_read = read_total
                    self.world_by = "settle" if prog < a.settle_bytes else "stream"
                    self.set_phase(t, "world?", f"reads eased to {mb(prog)} MB per {a.settle_secs:g} s at "
                                                f"{mb(read_total)} MB, past the world threshold, straight from "
                                                f"{self.phase} (no menu settle and load seen: a fast click-through)")
                elif self.phase == "boot" and has_engine and prog is not None and prog < a.world_settle_bytes \
                        and a.select_min_read <= read_total < a.world_min_read:
                    self.settle_read = read_total
                    self.set_phase(t, "select?", f"reads {'settled' if prog < a.settle_bytes else 'eased'} at "
                                                 f"{mb(read_total)} MB straight from boot (no menu settle seen: a "
                                                 f"click-through), past --select-min-mb: character select, by "
                                                 f"read volume")
                elif self.phase == "boot" and read_total >= a.boot_min_read and prog is not None and prog < a.settle_bytes:
                    self.settle_read = read_total
                    self.set_phase(t, "menu?", f"reads settled at {mb(read_total)} MB")
                elif self.phase in ("menu?", "menu", "select?", "loading-settled?") and self.settle_read is not None \
                        and read_total - self.settle_read > a.resume_bytes:
                    # from select? this is the second load, character select -> the world (M3a, 2026-12-04)
                    self.loading_since = now
                    self.set_phase(t, "loading", f"reads resumed past {mb(self.settle_read)} MB")
                elif self.phase == "loading" and prog is not None and now - self.loading_since >= a.settle_secs \
                        and (prog < a.settle_bytes
                             or (read_total >= min(a.select_min_read, a.world_min_read)
                                 and prog < a.world_settle_bytes)):
                    self.settle_read = read_total
                    if read_total >= a.world_min_read and prog < a.settle_bytes:
                        self.world_by = "settle"
                        self.set_phase(t, "world?", f"reads settled at {mb(read_total)} MB")
                    elif read_total >= a.world_min_read:
                        # the open world never stops streaming (S1a, 2026-12-03: 9-12 MB per 20 s while
                        # the maintainer stood in the world, against ~1700 MB per 20 s during the load)
                        self.world_by = "stream"
                        self.set_phase(t, "world?", f"reads eased to {mb(prog)} MB per {a.settle_secs:g} s at "
                                                    f"{mb(read_total)} MB, past the world threshold "
                                                    f"(an open world streams)")
                    elif read_total >= a.select_min_read:
                        # GRB reads ~1.6 GB before character select and settles there while it waits
                        # (M3a, 2026-12-04: "world?" at 1,605.8 MB was character select). Not the world
                        self.set_phase(t, "select?", f"reads {'settled' if prog < a.settle_bytes else 'eased'} at "
                                                     f"{mb(read_total)} MB, past --select-min-mb and under the "
                                                     f"world threshold: character select, by read volume")
                    else:
                        self.set_phase(t, "loading-settled?", f"settled at {mb(read_total)} MB, under the world threshold")
                elif self.phase == "loading" and now - self.loading_since > a.load_timeout \
                        and read_total >= a.world_min_read and not hung:
                    # past the world threshold and the window answers: a world streaming harder than
                    # world_settle_bytes, not a hang. Never killed; a hung window is not-responding's to judge
                    self.settle_read = read_total
                    self.world_by = "load-timeout"
                    self.set_phase(t, "world?", f"still reading {mb(prog or 0)} MB per {a.settle_secs:g} s after "
                                                f"{now - self.loading_since:.0f} s of loading, at {mb(read_total)} MB: "
                                                f"past the world threshold and the window answers, so taken "
                                                f"as the world, unconfirmed")
                elif PHASE_RANK.get(self.phase, 0) <= PHASE_RANK["boot"] and start_age > a.boot_timeout \
                        and has_engine and read_total >= a.world_min_read and not hung:
                    # boot-timeout's twin of the case above: a click-through into a world that streams
                    # harder than world_settle_bytes. Never killed; a hung window is not-responding's
                    self.settle_read = read_total
                    self.world_by = "boot-timeout"
                    self.set_phase(t, "world?", f"still reading {mb(prog or 0)} MB per {a.settle_secs:g} s "
                                                f"{start_age:.0f} s after the start, still in {self.phase} at "
                                                f"{mb(read_total)} MB: past the world threshold and the window "
                                                f"answers, so taken as the world, unconfirmed")
                # ---- picture
                change, stats, frame, cap_state, mm_now = None, None, None, None, None
                if mw and not mw["iconic"] and not hung:
                    frame, cap_state = self.grab(mw["hwnd"])
                    if frame:
                        stats = frame_stats(*frame)
                        change = change_fraction(self.prev_samples, stats["samples"])
                        if self.prev_samples is None or (change is not None and change > a.frozen_change):
                            self.last_change_t = now
                        self.prev_samples = stats["samples"]
                        self.last_frame = (frame, stats)
                        if self.minimap and PHASE_RANK["boot"] <= PHASE_RANK.get(self.phase, 0) \
                                and self.phase != "world":
                            mm = mm_now = self.minimap(Frame(*frame))
                            self.last_minimap = mm
                            self.minimap_run = self.minimap_run + 1 if mm.get("seen") else 0
                            if self.minimap_run >= MINIMAP_FRAMES:
                                # GRB's HUD minimap (layer 2's detector): only the world draws it. Seen in
                                # every in-world shot of four runs and in no other (splash, boot, menu,
                                # loading, character select), 15-20 s before the reads eased
                                self.settle_read = read_total
                                self.world_by = "minimap"
                                self.set_phase(t, "world", f"the HUD minimap on {self.minimap_run} frames in a row "
                                                           f"(ring {mm.get('ring')}, arrow {mm.get('arrow')}), "
                                                           f"at {mb(read_total)} MB")
                        if self.refs and self.phase in ("menu?", "menu", "loading", "world?", "world",
                                                        "loading-settled?", "select?"):
                            self.last_ref = match_ref(self.refs, stats["dhash"], a.ref_bits)
                            lab = self.last_ref[0]
                            if lab in ("menu", "world") and self.phase != lab:
                                if lab == "world":
                                    self.world_by = "ref"
                                self.set_phase(t, lab, f"matches reference '{lab}' at {self.last_ref[1]} bits")
                # ---- hang rules
                reason = None
                if self.hung_since and now - self.hung_since >= a.hung:
                    reason = ("not-responding", f"window not responding for {now - self.hung_since:.0f} s")
                elif self.phase in ("starting", "splash") and start_age > a.splash_timeout:
                    reason = ("splash-timeout", f"no engine window {start_age:.0f} s after the process "
                              f"{'was attached' if getattr(tp, 'late', False) else 'started'} "
                              f"(read {mb(read_total)} MB)")
                elif PHASE_RANK.get(self.phase, 0) >= PHASE_RANK["boot"] and self.last_change_t \
                        and stats is not None and now - self.last_change_t >= a.stall \
                        and (self.read_progress(now, a.stall) or 0) < a.settle_bytes and not mw["iconic"]:
                    reason = ("frozen", f"picture unchanged and < {mb(a.settle_bytes)} MB read for "
                              f"{now - self.last_change_t:.0f} s (at {mb(read_total)} MB)")
                elif self.last_ref[0] == "loading" and self.settle_read is not None \
                        and (self.read_progress(now, a.stall) or 0) < a.settle_bytes \
                        and now - self.start - (self.phase_at.get(self.phase) or 0) >= a.stall:
                    reason = ("stall-on-ref", f"settled on a 'loading' screen for {a.stall:.0f} s at {mb(read_total)} MB")
                elif PHASE_RANK.get(self.phase, 0) <= PHASE_RANK["boot"] and start_age > a.boot_timeout \
                        and read_total < a.select_min_read:
                    # past --select-min-mb a long "boot" is a click-through: character select (select?)
                    # or the world (world? above); hung, it is left to not-responding (S1, 2026-12-04,
                    # would have been killed in the world at 300 s; the unattended route sits at character
                    # select ~1.6 GB with the phase still boot)
                    reason = ("boot-timeout", f"not settled {start_age:.0f} s after the process "
                              f"{'was attached' if getattr(tp, 'late', False) else 'started'} "
                              f"(read {mb(read_total)} MB, under --select-min-mb)")
                elif self.phase == "loading" and now - self.loading_since > a.load_timeout \
                        and read_total < a.world_min_read:
                    # past the world threshold a long load is taken as the world above (or, hung,
                    # left to not-responding): S1a's watch killed GRB in the world at +301 s of "loading"
                    reason = ("load-timeout", f"loading for {now - self.loading_since:.0f} s (read {mb(read_total)} MB, "
                                              f"under the world threshold)")
                # ---- record
                rec = {"t": round(t, 1), "pid": tp.pid, "phase": self.phase, "cpu": cpu,
                       "ws_mb": mb(m["ws"]), "read_mb": mb(m["read"]), "write_mb": mb(m["write"]),
                       "hung": hung, "windows": classes,
                       "title": mw["title"] if mw else None, "size": [mw["w"], mw["h"]] if mw else None,
                       "iconic": mw["iconic"] if mw else None,
                       "change": None if change is None else round(change, 4),
                       "luma": stats["luma"] if stats else None, "capture": cap_state,
                       "minimap": None if mm_now is None else bool(mm_now.get("seen"))}
                sample_f.write(json.dumps(rec) + "\n")
                sample_f.flush()
                self.samples.append(rec)
                if frame and (self.want_shot or t - self.last_shot_t >= a.shot_every or reason):
                    self.save_shot(t, frame, stats, "hang" if reason else ("phase" if self.want_shot else "interval"))
                    self.want_shot = False
                if self.capture_method is None and cap_state == "failed":
                    self.capture_failed += 1
                if int(t) // 30 != int(t - a.interval) // 30:
                    self.log(f"[{now_iso()}] +{t:6.1f}s {self.phase:<16} pid {tp.pid} cpu {cpu} cores, "
                             f"ws {mb(m['ws'])} MB, read {mb(m['read'])} MB, hung {hung}, windows {classes}")
                if reason:
                    self.ended = ("hang", f"{reason[0]}: {reason[1]}")
                    self.hang_kind = reason[0]
                    break
                if a.until == "menu" and PHASE_RANK.get(self.phase, 0) >= 4:
                    self.ended = ("reached", f"phase {self.phase}; --until menu")
                    break
                if a.until == "world" and PHASE_RANK.get(self.phase, 0) >= 6:
                    self.ended = ("reached", f"phase {self.phase}; --until world")
                    break
                if getattr(a, "stop_file", None) and os.path.exists(a.stop_file):
                    # the orchestrator's other tools took over (layer 2 drove GRB into the world): end the
                    # watch as asked, the game left as it is, never killed
                    self.ended = ("stopped", f"the stop file appeared in phase {self.phase}; game left as it is")
                    break
                if t > a.max_seconds:
                    self.ended = ("timeout", f"watch reached {a.max_seconds:.0f} s in phase {self.phase}; game left running")
                    break
                time.sleep(a.interval)
        finally:
            sample_f.close()
        self.event(time.time() - self.start, f"OUTCOME {self.ended[0]}: {self.ended[1]}")
        return self.ended


# =========================================================================== kill and wait

def kill_command(exe, pid, by_pid=False):
    """The game is killed by image name, as the KB's runbooks do; anything else only by PID.
    A watch given --pid kills by PID too (by_pid): it never picks a GRB.exe by name."""
    if not by_pid and exe and exe.lower() in {n.lower() for n in GAME_NAMES}:
        return ["taskkill", "/F", "/T", "/IM", exe]
    return ["taskkill", "/F", "/T", "/PID", str(pid)]


def kill_and_wait(watch, log, timeout=30):
    tp = watch.target
    cmd = kill_command(tp.exe if tp else None, tp.pid if tp else 0, by_pid=getattr(watch.a, "pid", None) is not None)
    log(f"[{now_iso()}] kill: {' '.join(cmd)}")
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    t0 = time.time()
    while time.time() - t0 < timeout:
        alive = [pid for pid, _, e in list_processes()
                 if pid in watch.procs and e.lower() == watch.procs[pid].exe.lower()]
        if not alive:
            return {"cmd": cmd, "exit": p.returncode, "gone_after_s": round(time.time() - t0, 1)}
        time.sleep(0.5)
    return {"cmd": cmd, "exit": p.returncode, "gone_after_s": None}


def game_running(names, only=None):
    return [pid for pid, _, e in list_processes() if e.lower() in {n.lower() for n in names}
            and (only is None or pid in only)]


# =========================================================================== report

def write_report(run_dir, a, w, extra):
    out, kind = w.ended
    furthest = w.furthest
    bucket = ("world" if PHASE_RANK.get(furthest, 0) >= 6 else "menu" if PHASE_RANK.get(furthest, 0) >= 4
              else "splash" if PHASE_RANK.get(furthest, 0) >= 2 else "none")
    ev = evidence_diff(w.ev_before, evidence_snapshot(a.evidence))
    last = w.samples[-1] if w.samples else {}
    for p in w.procs.values():          # pick up exits that happened after the watch (a kill)
        p.alive()
    rep = {"label": a.label, "granted": a.granted, "started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(w.start)),
           "outcome": out, "reason": kind, "furthest_phase": furthest, "bucket": bucket, "world_signal": w.world_by,
           "phase_at_s": w.phase_at, "events": w.events, "last_sample": last,
           "processes": [{"pid": p.pid, "exe": p.exe, "exit_code": p.exit_code,
                          "lived_s": None if not p.exited_at else round(p.exited_at - (p.created or p.first_seen), 1)}
                         for p in w.procs.values()],
           "evidence": [{"what": e[0], "file": scrub(e[1]), "size": e[2]} for e in ev],
           "shots": [s["name"] for s in w.shots], "capture_method": w.capture_method,
           "minimap": {"used": w.minimap is not None, "error": w.minimap_error, "last": w.last_minimap},
           "thresholds": {k: getattr(a, k) for k in ("interval", "splash_timeout", "boot_timeout", "load_timeout",
                                                    "hung", "stall", "settle_secs", "settle_bytes", "resume_bytes",
                                                    "boot_min_read", "select_min_read", "world_min_read",
                                                    "world_settle_bytes",
                                                    "frozen_change", "max_seconds")},
           "argv": scrub(" ".join(sys.argv))}
    rep.update(extra)
    with open(os.path.join(run_dir, "report.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(scrub_obj(rep), indent=1, default=str))
    L = [f"# GRB launch watch — {a.label}", "",
         f"**OUTCOME: {out}** — {kind}", "",
         f"- furthest phase: **{furthest}** (bucket: {bucket})"
         + (f"; world by: {w.world_by}" if w.world_by else ""),
         f"- started {rep['started']}; granted: {a.granted or '(attach only, no grant needed)'}",
         f"- last sample: {json.dumps(last)}"]
    if extra.get("kill"):
        L.append(f"- killed: `{' '.join(extra['kill']['cmd'])}` → exit {extra['kill']['exit']}, "
                 f"gone after {extra['kill']['gone_after_s']} s")
    for hk in extra.get("hooks", []):
        L.append(f"- hook {hk['name']}: exit {hk['exit']} in {hk['seconds']} s ({hk['note']}); log `{os.path.basename(hk['log'])}`")
    for c in extra.get("checks", []):
        L.append(f"- check {c['phase']}: {'OK' if c['ok'] else 'FAIL'} {c['kind']} {c['detail']}")
    for n in extra.get("notes", []):
        L.append(f"- note: {n}")
    L += ["", "## Timeline", ""] + [f"- +{t:.1f} s — {x}" for t, x in w.events]
    L += ["", "## Processes", ""] + [f"- pid {p['pid']} {p['exe']}: exit {p['exit_code']}, lived {p['lived_s']} s"
                                     for p in rep["processes"]]
    L += ["", "## Evidence files that appeared or changed", ""] + \
         ([f"- {e['what']}: `{e['file']}` ({e['size']} B)" for e in rep["evidence"]] or ["- none"])
    L += ["", f"## Screenshots ({len(w.shots)}, capture: {w.capture_method or 'none worked'})", ""] + \
         [f"- `shots/{s['name']}` +{s['t']} s, {s['phase']}, luma {s['luma']}"
          + (f", ref {s['ref']} ({s['ref_dist']} bits)" if s.get("ref") else "") for s in w.shots]
    L += ["", "Samples: `samples.jsonl`. Thresholds: `report.json`. Phases ending in `?` are read-volume guesses;",
          "check them against the screenshots, then label one with `ref add` so later runs can tell."]
    with open(os.path.join(run_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write(scrub("\n".join(L)) + "\n")
    return rep


# =========================================================================== commands

def default_run_root():
    """%USERPROFILE%\\grb_harness\\runs. Not %LOCALAPPDATA%: under the Microsoft Store build of
    Python, new files there are hidden from PowerShell and Explorer (see child_sees)."""
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    if not home or home == "~":
        home = tempfile.gettempdir()
    return os.path.join(home, "grb_harness", "runs")


def guard_run_dir(path, install):
    if install and is_under(path, install):
        raise Refused(f"refused: the run folder {scrub(path)} is inside the GRB install")
    if is_under(path, REPO):
        raise Refused(f"refused: the run folder {scrub(path)} is inside the repo (screenshots don't belong there)")


def make_run_dir(a, default_label, install):
    """--run-dir exactly as given, else <run-root>\\<stamp>_<label>, guarded (inside the install
    or the repo is refused). Returns its absolute path; the caller creates it once every guard
    has passed."""
    if getattr(a, "run_dir", None):
        run_dir = os.path.abspath(a.run_dir)
    else:
        stamp = time.strftime("%Y-%m-%d_%H%M%S")
        root = getattr(a, "run_root", None) or default_run_root()
        run_dir = os.path.abspath(os.path.join(root, f"{stamp}_{re.sub(r'[^A-Za-z0-9_.-]+', '-', default_label)}"))
    guard_run_dir(run_dir, install)
    return run_dir


def cmd_watch(a, log=say, ctx=None):
    """Watch one launch or attach. Returns (report dict, run folder, JSON fields for the contract).
    Raises Refused (a guard), NoProcess (--pid not there) or Usage before anything is launched.
    `ctx` (a dict) receives run_dir and pid as soon as they are known, for a JSON on refusal."""
    ctx = {} if ctx is None else ctx
    install = a.install or find_install()
    a.ubisoft_dir = a.ubisoft_dir if hasattr(a, "ubisoft_dir") else ubisoft_dir()
    if getattr(a, "evidence", None) is None:          # the selftest passes [] to stay off the real logs
        a.evidence = evidence_paths(install, a.ubisoft_dir)
    a.max_seconds = getattr(a, "max_seconds", None) or a.max_minutes * 60
    pid = getattr(a, "pid", None)
    if pid is not None and a.launch != "none":
        raise Usage("--pid attaches to a running process: it can't be combined with --launch steam|exe")
    acts = a.launch != "none" or a.kill_on_hang or a.hooks
    if acts and not a.granted:
        raise Refused("refused: launching, killing or running a hook needs --granted \"<who said yes, when>\" "
                      "(the hub's window and the maintainer's yes)")
    spec = load_hooks(a.hooks) if a.hooks else None
    if spec and spec.get("hold"):                     # before any run folder or process is touched
        raise Refused(f"refused: the hooks file is held ({spec['hold']}); nothing was launched")
    label = a.label or (os.path.basename(os.path.normpath(a.run_dir)) if getattr(a, "run_dir", None)
                        else f"pid-{pid}" if pid is not None else "watch")
    a.label = label
    run_dir = make_run_dir(a, label, install)         # guarded now, created once every guard passed
    if pid is not None:                               # exactly that process, or exit 3
        ctx["pid"] = pid
        exe = next((e for p, _, e in list_processes() if p == pid), None)
        if exe is None:
            raise NoProcess(f"no process with pid {pid}")
        probe_h = Proc(pid, exe)
        err = ctypes.get_last_error() if IS_WIN else 0
        if not probe_h.h:
            raise NoProcess(f"pid {pid} ({exe}) can't be opened for querying: access denied "
                            f"(OpenProcess error {err})")
        probe_h.close()
        a.exe_names = [exe]
        a.descendants_of = None
        a.attach_only_new = False
        a.handoff_grace = min(a.handoff_grace, 3.0)   # no hand-off to wait for: just let crash files land
        a.launch_timeout = min(a.launch_timeout, 10.0)
    # ---- pre-flight, nothing written yet: every hook's pin, ATK, a running GRB, the build
    verified = []
    for name in (spec or {}).get("hooks", {}):
        try:
            verify_hook(spec, name)       # never launch without an undo that still matches its review
        except HookError as e:
            raise Refused(f"refused: {e}")
        verified.append(name)
    if a.launch in ("steam", "exe") or a.check_launch:
        busy = guard_running("atk")
        if busy:
            raise Refused(f"refused: AnvilToolkit.exe is running (pid {busy}; a forge may be mid-repack)")
    notes = []
    if a.launch in ("steam", "exe"):
        running = game_running(a.exe_names)
        if running:
            raise Refused(f"refused: GRB is already running (pid {running}); use --launch none to attach",
                          pid=running[0])
        if install and a.exe_names == list(GAME_NAMES):
            bs = build_string(install)
            if not bs or not bs.encode().startswith(BUILD_PREFIX):
                msg = f"GRB.exe's build string is not the known one at 0x{BUILD_OFFSET:X} ({bs!r}): Steam may have updated the game"
                if a.strict_build:
                    raise Refused("refused: " + msg)
                notes.append(msg)
    ensure_run_dir(run_dir)                           # Refused if PowerShell couldn't see it
    ctx["run_dir"] = run_dir
    extra = {"hooks": [], "checks": [], "notes": notes}
    flog = open(os.path.join(run_dir, "watch.log"), "w", encoding="utf-8")
    try:
        return _watch_body(a, log, flog, run_dir, install, spec, verified, notes, extra)
    finally:
        flog.close()


def _watch_body(a, log, flog, run_dir, install, spec, verified, notes, extra):
    def log2(s):
        log(s)
        flog.write(scrub(s) + "\n")
        flog.flush()

    log2(f"[{now_iso()}] run folder {scrub(run_dir)}")
    for name in verified:
        log2(f"[{now_iso()}] {name} hook verified against its pin")
    for msg in notes:
        log2(f"[{now_iso()}] WARNING {msg}")
    if spec and (a.check_launch or a.launch in ("steam", "exe")):
        res = run_checks(spec, "launch", run_dir, log2)
        extra["checks"] += res
        if not all(r["ok"] for r in res):
            raise Refused("refused: a launch check failed (see watch.log); the install is not in the state "
                          "this test expects")
    a.preexisting = set(game_running(a.exe_names)) if a.attach_only_new else set()
    # ---- launch
    if a.launch == "steam":
        log2(f"[{now_iso()}] launch: steam://rungameid/{STEAM_APPID}")
        os.startfile(f"steam://rungameid/{STEAM_APPID}")
    elif a.launch == "exe":
        exe = os.path.join(install, a.exe_names[0])
        log2(f"[{now_iso()}] launch: {exe} (direct; the hand-off through Steam/Ubisoft Connect is inferred)")
        try:   # out of our memory-cap job: a capped game would die at 1.5 GB
            subprocess.Popen([exe], cwd=install, creationflags=0x01000000 | 0x00000008)   # BREAKAWAY | DETACHED
        except OSError as e:
            raise Refused(f"refused: GRB.exe could not be started outside this process's job ({e}); "
                          f"a game inside it would inherit the memory cap. Use --launch steam.")
    elif a.launch == "cmd":                     # selftest only: start a stand-in (small; no breakaway needed)
        p = subprocess.Popen(a.launch_cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        a.descendants_of = p.pid
        log2(f"[{now_iso()}] launch (stand-in): pid {p.pid}")
    w = Watch(a, log2)
    w.run(run_dir)
    # ---- after the watch
    if w.ended[0] == "hang" and a.kill_on_hang and w.target:
        extra["kill"] = kill_and_wait(w, log2)
    elif w.ended[0] == "hang":
        notes.append("hang detected but --kill-on-hang was not given: the game was left running")
    still = game_running(a.exe_names, only=set(w.procs))
    want_takeout = spec and "takeout" in spec.get("hooks", {}) and (
        (a.takeout_after == "hang" and w.ended[0] == "hang" and extra.get("kill")) or
        (a.takeout_after == "exit" and w.ended[0] in ("hang", "exited", "crash", "exited-before-game")))
    if want_takeout and still:
        notes.append(f"take-out NOT run: the game is still running (pid {still})")
        want_takeout = False
    if want_takeout:
        try:
            extra["hooks"].append(run_hook(spec, "takeout", run_dir, log2))
            extra["checks"] += run_checks(spec, "end", run_dir, log2)
        except Exception as e:
            notes.append(f"take-out failed to start: {e}")
            log2(f"[{now_iso()}] take-out failed to start: {e}")
    rep = write_report(run_dir, a, w, extra)
    log(f"report: {scrub(os.path.join(run_dir, 'report.md'))}")
    return rep, run_dir, watch_fields(a, w, extra, run_dir)


def watch_exit(outcome, until):
    """The contract's exit code for a watch outcome: 0 reached --until (or, for --until exit, a
    clean exit), or stopped by --stop-file; 1 hang / crash / exit / timeout; 3 no process."""
    if outcome in ("reached", "stopped") or (outcome == "exited" and until == "exit"):
        return EXIT_OK
    if outcome == "no-process":
        return EXIT_NOPROC
    return EXIT_NEGATIVE


def watch_fields(a, w, extra, run_dir):
    """The JSON keys a watch adds to the common ones (meta/test-harness.md section 10.2)."""
    last = w.procs.get(w.followed[-1]) if w.followed else None
    if last is not None:
        last.alive()
    alive = bool(game_running(a.exe_names, only=set(w.procs)))
    kill = extra.get("kill")
    outcome, reason = w.ended
    return {"outcome": outcome, "reason": reason, "phase": w.furthest, "phase_now": w.phase,
            "world_signal": w.world_by, "minimap_used": w.minimap is not None,
            "hang_rule": w.hang_kind if outcome == "hang" else None,
            "exit_code": None if last is None else last.exit_code,
            "killed": bool(kill and kill.get("gone_after_s") is not None), "alive": alive,
            "pid": last.pid if last is not None else getattr(a, "pid", None),
            "report": os.path.join(run_dir, "report.json"), "report_md": os.path.join(run_dir, "report.md"),
            "shots": len(w.shots), "until": a.until,
            "hooks": [{"hook": h["name"], "exit_code": h["exit"], "script": h.get("script"), "log": h["log"]}
                      for h in extra.get("hooks", [])],
            "checks": [{"stage": c["phase"], "kind": c["kind"], "about": c["about"], "ok": c["ok"],
                        "detail": c["detail"]} for c in extra.get("checks", [])],
            "notes": list(extra.get("notes", []))}


def cmd_probe(a, out):
    """Read-only: the install, the build string, Steam and Ubisoft Connect, what is running.
    JSON: install (null if not found), build {ok, found}, running {grb, atk}. Always exit 0."""
    install = a.install or find_install()
    if install:
        install = os.path.abspath(install)
    ubi = ubisoft_dir()
    bs = None
    say(f"install          {install or 'NOT FOUND'}")
    if install:
        for n in GAME_NAMES:
            p = os.path.join(install, n)
            if os.path.exists(p):
                st = os.stat(p)
                say(f"  {n:<16} {st.st_size:,} B, modified {time.strftime('%Y-%m-%d %H:%M', time.localtime(st.st_mtime))}")
        bs = build_string(install)
        say(f"  build string   {bs[:60] + '…' if bs else 'NOT at the known offset: the exe changed since 2026-10-08'}")
        has_rs = os.path.exists(os.path.join(install, "dxgi.dll")) and os.path.exists(os.path.join(install, "ReShade.ini"))
        if has_rs:
            ini = read_ini(os.path.join(install, "ReShade.ini"))
            say(f"  ReShade        present (dxgi.dll); screenshot key {ini.get('KeyScreenshot', '?')}, "
                  f"saves to {ini.get('SavePath', '?')} (relative = the install folder; never press it)")
        sd = steam_dir()
        man = os.path.join(os.path.dirname(os.path.dirname(install)), f"appmanifest_{STEAM_APPID}.acf")
        if os.path.exists(man):
            t = open(man, encoding="utf-8", errors="replace").read()
            g = {k: (re.search(rf'"{k}"\s+"([^"]*)"', t) or [None, None])[1]
                 for k in ("buildid", "StateFlags", "LastUpdated", "AutoUpdateBehavior")}
            lu = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(g["LastUpdated"]))) if g["LastUpdated"] else "?"
            say(f"  steam manifest buildid {g['buildid']}, StateFlags {g['StateFlags']} (4 = installed, no update pending), "
                  f"last updated {lu}, AutoUpdateBehavior {g['AutoUpdateBehavior']}")
        say(f"  steam          {scrub(sd) if sd else 'not found'}")
    ud = grb_user_dir()
    ini = read_ini(os.path.join(ud, "GRB.ini"))
    say(f"settings         {scrub(ud)}")
    if ini:
        say(f"  GRB.ini        WindowMode={ini.get('WindowMode')} {ini.get('DisplayWidth')}x{ini.get('DisplayHeight')}, "
              f"BackgroundFpsLimit={ini.get('BackgroundFpsLimit')}  (0 = windowed, as the last launch's swap chain showed)")
    say(f"ubisoft connect  {scrub(ubi) if ubi else 'not found'}")
    procs = list_processes()
    for n in ("steam.exe", "UbisoftConnect.exe", "UbisoftGameLauncher.exe", "UbisoftGameLauncher64.exe",
              "AnvilToolkit.exe", "UplayCrashReporter.exe") + GAME_NAMES:
        pids = [p for p, _, e in procs if e.lower() == n.lower()]
        say(f"  running  {n:<26} {pids if pids else '-'}")
    for pid in [p for p, _, e in procs if e.lower() in {x.lower() for x in GAME_NAMES}]:
        pr = Proc(pid, "")
        m = pr.metrics()
        say(f"  GRB pid {pid}: read {mb(m['read'])} MB, ws {mb(m['ws'])} MB, cpu {m['cpu_s']} s")
        for wd in windows_of([pid]):
            say(f"    window {wd['cls']!r} {wd['title']!r} {wd['w']}x{wd['h']} visible={wd['visible']} "
                  f"iconic={wd['iconic']} hung={is_hung(wd['hwnd'])}")
        pr.close()
    say("evidence files (what a run compares before/after):")
    for f, (size, mt) in sorted(evidence_snapshot(evidence_paths(install, ubi)).items()):
        say(f"  {time.strftime('%Y-%m-%d %H:%M', time.localtime(mt))} {size:>10,} B  {scrub(f)}")
    grb = sorted(p for p, _, e in procs if e.lower() in {x.lower() for x in GUARD_NAMES["grb"]})
    atk = sorted(p for p, _, e in procs if e.lower() in {x.lower() for x in GUARD_NAMES["atk"]})
    try:
        si = steam_input_state()
    except Exception as e:            # informational: the take-out gate's probe must never fail on it
        si = {"app": str(STEAM_APPID), "off": None, "game": None, "xbox_global": None, "account_from": None,
              "why": f"the Steam Input read failed ({type(e).__name__})"}
    say(f"steam input      for GRB: {'off' if si['off'] else 'ON' if si['off'] is False else 'unknown'} ({si['why']})")
    steam_pids = sorted(p for p, _, e in procs if e.lower() == "steam.exe")
    out.update({"install": install, "build": {"ok": bool(bs and bs.encode().startswith(BUILD_PREFIX)), "found": bs},
                "running": {"grb": grb, "atk": atk, "steam": steam_pids}, "pid": grb[0] if len(grb) == 1 else None,
                "steam_input": si})
    return EXIT_OK                    # informational: a missing install is install null, build.ok false


def cmd_hook(a, out):
    """hook show|pin|run HOOKS NAME. show: extract, compare with the pin, runs nothing (0 match,
    5 mismatch or block not found). pin: the hash to pin after a review (0; 5 if the block isn't
    there). run: --granted, the pin, no GRB and no ATK alive, then the block (0 clean, 1 not)."""
    spec = load_hooks(a.hooks)
    out["hook"] = a.name
    out["hold"] = spec.get("hold") or None
    h = (spec.get("hooks") or {}).get(a.name) or {}
    pin = (h.get("sha256") or "").upper() or None
    if out["hold"]:
        say(f"HELD: {out['hold']}" + ("" if a.action in ("show", "pin") else "\n  so `hook run` refuses"))
    if a.action in ("show", "pin"):
        try:
            script, note = hook_script(spec, a.name)
        except HookError as e:
            raise Refused(str(e), pinned=pin, sha256=None, match=False)
        got = hook_sha(script)
        out.update({"sha256": got, "pinned": pin, "match": got == pin, "note": note,
                    "runbook": runbook_path(h),
                    "prelude_runbook": prelude_path(h) if h.get("prelude") else None,
                    "cwd": os.path.abspath(resolve_cwd(h.get("cwd")))})
        if a.action == "pin":
            say(f"{a.name}: {got}" + ("" if got == pin else f"   (the file pins {pin or 'nothing'})"))
            return EXIT_OK
        out["script"] = script
        say(f"=== hook {a.name}: {note}\n    runbook {scrub(runbook_path(h))}"
            + (f"\n    prelude {scrub(prelude_path(h))}" if h.get("prelude") else "")
            + f"\n    cwd {scrub(resolve_cwd(h.get('cwd')))}")
        say("--- script (what would run) ---")
        say(script, end="")
        say("--- end ---")
        say(f"sha256 now    {got}\npinned        {pin or '(none)'}\n"
            f"{'MATCHES the pin' if got == pin else 'DOES NOT match the pin: review before re-pinning'}")
        if got != pin:
            raise Refused(f"hook {a.name!r} does not match its pin (pinned {(pin or 'nothing')[:12]}, "
                          f"now {got[:12]}): review it, then re-pin")
        return EXIT_OK
    # ---- run: every guard before anything is written
    if out["hold"]:
        raise Refused(f"refused: the hooks file is held ({out['hold']}); nothing was run", pinned=pin)
    if not a.granted:
        raise Refused("refused: running a hook needs --granted \"<who said yes, when>\"")
    try:
        verify_hook(spec, a.name)
    except HookError as e:
        raise Refused(f"refused: {e}", pinned=pin)
    grb = guard_running("grb")
    if grb:
        raise Refused(f"refused: GRB is running (pid {grb}); a hook runs only with no GRB.exe alive", pid=grb[0])
    atk = guard_running("atk")
    if atk:
        raise Refused(f"refused: AnvilToolkit.exe is running (pid {atk}; a forge may be mid-repack)")
    run_dir = make_run_dir(a, f"hook-{a.name}", a.install or find_install())
    out["run_dir"] = run_dir
    ensure_run_dir(run_dir)                           # Refused before the hook if PowerShell couldn't see it
    res = run_hook(spec, a.name, run_dir)
    out.update({"sha256": res["sha256"], "pinned": pin, "exit_code": res["exit"], "script": res["script"],
                "log": res["log"], "seconds": res["seconds"], "timed_out": res["timed_out"], "note": res["note"]})
    say(f"hook {a.name}: exit {res['exit']} in {res['seconds']} s; log {scrub(res['log'])}")
    if res["timed_out"]:
        raise Negative(f"hook {a.name!r} ran past its timeout of {h.get('timeout', 900)} s and was stopped")
    if res["exit"] != 0:
        raise Negative(f"hook {a.name!r} exited {res['exit']} (see its log)")
    return EXIT_OK


def cmd_check(a, out):
    """check HOOKS start|launch|end: read-only. 0 all pass; 1 any fails, or the stage has none."""
    spec = load_hooks(a.hooks)
    out["stage"] = a.stage
    flog = None
    if getattr(a, "run_dir", None):
        run_dir = make_run_dir(a, f"check-{a.stage}", a.install or find_install())
        out["run_dir"] = run_dir
        ensure_run_dir(run_dir)
        flog = open(os.path.join(run_dir, f"check_{a.stage}.log"), "w", encoding="utf-8")

    def log(s):
        say(s)
        if flog:
            flog.write(scrub(s) + "\n")
            flog.flush()

    try:
        res = run_checks(spec, a.stage, out.get("run_dir"), log)
    finally:
        if flog:
            flog.close()
    out["results"] = [{"kind": r["kind"], "about": r["about"], "ok": r["ok"], "detail": r["detail"]} for r in res]
    if not res:
        raise Negative(f"the hooks file has no {a.stage!r} checks: nothing was verified")
    bad = [r for r in res if not r["ok"]]
    if bad:
        raise Negative(f"{len(bad)} of {len(res)} {a.stage} check(s) failed: "
                       + "; ".join(f"{r['kind']} {r['about'] or r['detail']}" for r in bad[:3]))
    return EXIT_OK


def cmd_ref(a, out):
    """ref add REFS LABEL RUN_DIR SHOT: a screenshot of a run becomes a labelled reference."""
    try:
        shots = [json.loads(l) for l in open(os.path.join(a.run_dir, "shots.jsonl"), encoding="utf-8")]
    except OSError as e:
        raise Negative(f"no shots.jsonl in {a.run_dir} ({type(e).__name__})")
    s = next((x for x in shots if x["name"] == a.shot), None)
    if not s:
        raise Negative(f"no shot {a.shot!r} in {a.run_dir}")
    data = json.load(open(a.refs, encoding="utf-8")) if os.path.exists(a.refs) else {"refs": []}
    data["refs"].append({"label": a.label, "dhash": s["dhash"], "thumb": s["thumb"],
                         "from": f"{os.path.basename(os.path.normpath(a.run_dir))}/{a.shot}", "size": [s["w"], s["h"]]})
    with open(a.refs, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    out.update({"refs": os.path.abspath(a.refs), "label": a.label, "shot": a.shot, "count": len(data["refs"])})
    say(scrub(f"added reference {a.label!r} ({len(data['refs'])} in {a.refs})"))
    return EXIT_OK


def cli_watch(a, out):
    """watch: the contract's JSON and exit code around cmd_watch."""
    a.settle_bytes, a.resume_bytes = a.settle_mb << 20, a.resume_mb << 20
    a.boot_min_read, a.world_min_read = a.boot_min_mb << 20, a.world_min_mb << 20
    a.world_settle_bytes = a.world_settle_mb << 20
    a.select_min_read = a.select_min_mb << 20
    a.exe_names, a.descendants_of, a.launch_cmd, a.evidence = list(GAME_NAMES), None, None, None
    a.ubisoft_dir = ubisoft_dir()
    a.max_seconds = a.max_minutes * 60
    try:
        _rep, _run_dir, fields = cmd_watch(a, ctx=out)
    except ToolExit as e:
        e.fields.setdefault("pid", out.get("pid"))
        raise
    out.update(fields)
    code = watch_exit(fields["outcome"], a.until)
    if code != EXIT_OK:
        out["error"] = one_line(f"{fields['outcome']}: {fields['reason']}")
    return code


def cli_selftest(a, out):
    checks = selftest(no_windows=a.no_windows)
    failed = [c["name"] for c in checks if not c["ok"]]
    out.update({"no_windows": bool(a.no_windows), "checks": checks, "failed": failed,
                "not_covered": SELFTEST_LIVE_ONLY + (SELFTEST_WINDOWS_ONLY if a.no_windows else [])})
    say(f"\nselftest{' --no-windows' if a.no_windows else ''}: {'PASS' if not failed else 'FAIL'} "
        f"({len(checks)} checks, {len(failed)} failed)")
    if failed:
        raise Negative(f"{len(failed)} of {len(checks)} selftest checks failed: " + "; ".join(failed[:3]))
    return EXIT_OK


# =========================================================================== the stand-in game (selftest)

FAKE_SLOTS = ("menu", "world", "splash-hang", "not-responding", "frozen", "crash", "handoff", "stream",
              "stream-heavy", "clickthrough", "clickthrough-heavy", "select", "clickselect")
FAKE_MINIMAP = (0.8355, 0.7578, 0.130)      # grb_drive.MINIMAP: centre x, y (of w, h), the ring's radius (of h)


def fake_hud_rects(w, h, geo=FAKE_MINIMAP):
    """A stand-in's HUD minimap: (x, y, w, h, COLORREF) rectangles. A dark square under the map,
    and a blob of the player arrow's blue at its centre (B 255, G 120, R 0): 3x3 at 160x90."""
    cx, cy, r = geo[0] * w, geo[1] * h, geo[2] * h
    pad, b = int(r) + 5, max(1, round(r * 0.08))
    return [(int(cx) - pad, int(cy) - pad, 2 * pad + 1, 2 * pad + 1, 0x00141414),
            (int(cx) - b, int(cy) - b, 2 * b + 1, 2 * b + 1, 0x00FF7800)]


def fake_hud_ring(w, h, geo=FAKE_MINIMAP):
    """The minimap's thin light ring: pixels at the radius, on 384 angles (every 4th is one of the
    96 the detector samples)."""
    cx, cy, r = geo[0] * w, geo[1] * h, geo[2] * h
    return sorted({(int(round(cx + r * math.cos(2 * math.pi * i / 384))),
                    int(round(cy + r * math.sin(2 * math.pi * i / 384)))) for i in range(384)})


def fake_hud_frame(w, h, hud=True):
    """The same picture as top-down BGRA bytes, for checks without a window."""
    d = bytearray(w * h * 4)
    for k in range(0, len(d), 4):
        d[k:k + 4] = b"\x50\x60\x70\xff"
    if hud:
        for x0, y0, wd, ht, col in fake_hud_rects(w, h):
            px = bytes(((col >> 16) & 255, (col >> 8) & 255, col & 255, 255))
            for y in range(max(0, y0), min(h, y0 + ht)):
                for x in range(max(0, x0), min(w, x0 + wd)):
                    d[(y * w + x) * 4:(y * w + x) * 4 + 4] = px
        for x, y in fake_hud_ring(w, h):
            if 0 <= x < w and 0 <= y < h:
                d[(y * w + x) * 4:(y * w + x) * 4 + 4] = b"\xff\xff\xff\xff"
    return bytes(d)


def fake_game(scenario, life=60.0):
    """A stand-in for GRB.exe: a splash window, an engine window, disk reads, then one behaviour.
    Every stand-in exits by itself after `life` seconds, so a failed selftest leaves nothing behind."""
    t_end = time.time() + life
    if scenario == "handoff":
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "_fakegame", "menu", str(life)])
        time.sleep(1.0)
        os._exit(0)
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", wt.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                    ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                    ("lpszClassName", wt.LPCWSTR)]

    class PAINTSTRUCT(ctypes.Structure):
        _fields_ = [("hdc", wt.HDC), ("fErase", wt.BOOL), ("rcPaint", wt.RECT), ("fRestore", wt.BOOL),
                    ("fIncUpdate", wt.BOOL), ("rgbReserved", ctypes.c_byte * 32)]

    _sig(k32, "GetModuleHandleW", wt.HMODULE, wt.LPCWSTR)
    _sig(u32, "DefWindowProcW", LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
    _sig(u32, "RegisterClassW", wt.ATOM, ctypes.POINTER(WNDCLASSW))
    _sig(u32, "CreateWindowExW", wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int,
         ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID)
    _sig(u32, "DestroyWindow", wt.BOOL, wt.HWND)
    _sig(u32, "ShowWindow", wt.BOOL, wt.HWND, ctypes.c_int)
    _sig(u32, "BeginPaint", wt.HDC, wt.HWND, ctypes.POINTER(PAINTSTRUCT))
    _sig(u32, "EndPaint", wt.BOOL, wt.HWND, ctypes.POINTER(PAINTSTRUCT))
    _sig(u32, "FillRect", ctypes.c_int, wt.HDC, ctypes.POINTER(wt.RECT), wt.HBRUSH)
    _sig(u32, "InvalidateRect", wt.BOOL, wt.HWND, ctypes.c_void_p, wt.BOOL)
    _sig(u32, "SetTimer", ctypes.c_size_t, wt.HWND, ctypes.c_size_t, wt.UINT, ctypes.c_void_p)
    _sig(u32, "KillTimer", wt.BOOL, wt.HWND, ctypes.c_size_t)
    _sig(u32, "PeekMessageW", wt.BOOL, ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT, wt.UINT)
    _sig(u32, "TranslateMessage", wt.BOOL, ctypes.POINTER(wt.MSG))
    _sig(u32, "DispatchMessageW", LRESULT, ctypes.POINTER(wt.MSG))
    _sig(g32, "CreateSolidBrush", wt.HBRUSH, wt.COLORREF)
    _sig(g32, "SetPixel", wt.COLORREF, wt.HDC, ctypes.c_int, ctypes.c_int, wt.COLORREF)
    _sig(u32, "GetSystemMetrics", ctypes.c_int, ctypes.c_int)
    state = {"n": 0, "hud": False}

    def paint(hwnd, hdc):
        r = wt.RECT()
        u32.GetClientRect(hwnd, ctypes.byref(r))
        n = state["n"]
        br = g32.CreateSolidBrush((n * 53 % 256) | ((n * 97 % 256) << 8) | ((n * 31 % 256) << 16))
        u32.FillRect(hdc, ctypes.byref(r), br)
        half = wt.RECT(0, 0, r.right // 2, r.bottom)
        br2 = g32.CreateSolidBrush(0x00FFFFFF if n % 2 else 0x00202020)
        u32.FillRect(hdc, ctypes.byref(half), br2)
        g32.DeleteObject(br)
        g32.DeleteObject(br2)
        if state["hud"]:
            for x, y, wd, ht, col in fake_hud_rects(r.right, r.bottom):
                b = g32.CreateSolidBrush(col)
                u32.FillRect(hdc, ctypes.byref(wt.RECT(x, y, x + wd, y + ht)), b)
                g32.DeleteObject(b)
            for x, y in fake_hud_ring(r.right, r.bottom):
                g32.SetPixel(hdc, x, y, 0x00FFFFFF)

    def wndproc(hwnd, msg, wp, lp):
        if msg == 0x000F:                                   # WM_PAINT
            ps = PAINTSTRUCT()
            hdc = u32.BeginPaint(hwnd, ctypes.byref(ps))
            paint(hwnd, hdc)
            u32.EndPaint(hwnd, ctypes.byref(ps))
            return 0
        if msg == 0x0318:                                   # WM_PRINTCLIENT: PrintWindow's own path
            paint(hwnd, wt.HDC(wp))
            return 0
        if msg == 0x0113:                                   # WM_TIMER
            state["n"] += 1
            u32.InvalidateRect(hwnd, None, False)
            return 0
        return u32.DefWindowProcW(hwnd, msg, wp, lp)

    proc = WNDPROC(wndproc)
    hinst = k32.GetModuleHandleW(None)
    for cls in (SPLASH_CLASS, ENGINE_CLASS):
        wc = WNDCLASSW()
        wc.lpfnWndProc, wc.hInstance, wc.lpszClassName = proc, hinst, cls
        u32.RegisterClassW(ctypes.byref(wc))

    # Off the visible desktop: past the right edge of the virtual screen (every monitor), so the
    # maintainer never sees a stand-in. Still shown, so its class enumerates and IsHungAppWindow
    # and PrintWindow work on it.
    v_right = u32.GetSystemMetrics(76) + u32.GetSystemMetrics(78)   # SM_XVIRTUALSCREEN + SM_CXVIRTUALSCREEN
    v_top = u32.GetSystemMetrics(77)                                 # SM_YVIRTUALSCREEN

    def make(cls, slot):
        # a small popup that never takes focus (NOACTIVATE | TOOLWINDOW; not topmost)
        h = u32.CreateWindowExW(0x08000000 | 0x00000080, cls, "GRB harness selftest", 0x80000000,
                                v_right + 200 + 170 * slot, v_top, 160, 90, None, None, hinst, None)
        u32.ShowWindow(h, 4)                                # SW_SHOWNOACTIVATE
        return h

    msg = wt.MSG()

    def pump(secs):
        end = min(time.time() + secs, t_end)
        while time.time() < end:
            while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                u32.TranslateMessage(ctypes.byref(msg))
                u32.DispatchMessageW(ctypes.byref(msg))
            time.sleep(0.01)

    blob = os.path.join(tempfile.gettempdir(), f"grb_harness_fake_{os.getpid()}.bin")
    with open(blob, "wb") as f:
        f.write(os.urandom(1 << 20) * 4)                    # 4 MB

    def read_mb(total, secs):
        n = max(1, total // 4)
        for _ in range(n):
            with open(blob, "rb", buffering=0) as f:
                while f.read(1 << 20):
                    pass
            pump(secs / n)

    try:
        x = FAKE_SLOTS.index(scenario) if scenario in FAKE_SLOTS else 0
        splash = make(SPLASH_CLASS, x)
        if scenario == "splash-hang":
            pump(life)
            return
        pump(1.2)
        u32.DestroyWindow(splash)
        eng = make(ENGINE_CLASS, x)
        u32.SetTimer(eng, 1, 120, None)
        read_mb(32 if scenario != "crash" else 8, 1.5)
        if scenario == "crash":
            pump(1.0)
            os.remove(blob)
            os._exit(-1073741819)                           # 0xC0000005, an access violation's code
        if scenario == "not-responding":
            pump(1.5)

            def keep_reading():                             # disk activity, so only "not responding" can fire
                while time.time() < t_end:
                    try:
                        with open(blob, "rb", buffering=0) as f:
                            f.read(1 << 20)
                    except OSError:
                        return
                    time.sleep(0.1)

            threading.Thread(target=keep_reading, daemon=True).start()
            time.sleep(max(0.0, t_end - time.time()))       # stop pumping: Windows calls it hung after ~5 s
            return
        if scenario == "frozen":
            u32.KillTimer(eng, 1)
            pump(life)
            return
        if scenario == "world":
            pump(3.0)
            read_mb(40, 1.5)
        if scenario in ("stream", "stream-heavy"):          # an open world: the load, then reads never stop
            pump(3.0)
            read_mb(40, 1.5)
            gap = 1.0 if scenario == "stream" else 0.2      # 4 MB a gap: ~8 or ~40 MB per 2 s
            while time.time() < t_end:
                read_mb(4, gap)
            return
        if scenario == "select":                        # M3a: a settle at character select, then the world
            pump(3.0)                                       # the menu settles
            read_mb(16, 1.0)                                # the first load ...
            pump(4.0)                                       # ... settles at "character select"
            state["hud"] = True                             # the world's HUD, while the second load still reads
            read_mb(40, 3.0)
            while time.time() < t_end:
                read_mb(4, 1.0)                             # the world streams
            return
        if scenario == "clickselect":                   # A pressed before the title settled, then character select
            read_mb(16, 1.0)                                # no settle since the boot: the phase is still boot
            pump(life)                                      # waits there, reads settled
            return
        if scenario in ("clickthrough", "clickthrough-heavy"):   # no settle between the boot and the world
            read_mb(40, 1.5)
            gap = 1.0 if scenario == "clickthrough" else 0.2
            while time.time() < t_end:
                read_mb(4, gap)
            return
        pump(life)
    finally:
        try:
            os.remove(blob)
        except OSError:
            pass


# =========================================================================== selftest

def own_image():
    """This interpreter's image name as Windows lists it (the Store alias python.exe runs as
    python3.13.exe), which is also what the stand-ins it starts are called."""
    me = os.getpid()
    return next((e for p, _, e in list_processes() if p == me), os.path.basename(sys.executable))


def _ns(**kw):
    base = dict(label="selftest", launch="none", granted="selftest", kill_on_hang=False, hooks=None,
                takeout_after="hang", until="exit", refs=None, run_root=None, run_dir=None, pid=None, install=None,
                splash_timeout=90.0, boot_timeout=300.0, load_timeout=300.0, hung=60.0, stall=120.0,
                interval=2.0, shot_every=10.0, max_minutes=30.0, max_seconds=None, settle_secs=20.0,
                settle_bytes=2 << 20, resume_bytes=50 << 20, boot_min_read=200 << 20,
                world_min_read=2560 << 20, select_min_read=1200 << 20, world_settle_bytes=25 << 20,
                no_minimap=False, minimap_fn=None, stop_file=None, frozen_change=0.002, ref_bits=28,
                handoff_grace=45.0,
                launch_timeout=120.0, exe_names=list(GAME_NAMES), descendants_of=None, capture="auto",
                attach_only_new=False, strict_build=False, check_launch=False, launch_cmd=None,
                ubisoft_dir=None, evidence=[])
    base.update(kw)
    return argparse.Namespace(**base)


# What a selftest run does not cover, reported in its JSON as `not_covered`.
SELFTEST_LIVE_ONLY = [
    "the screen-copy capture fallback: the selftest captures with PrintWindow only (live run)",
    "the real GRB: DX11 capture, the hang thresholds, --launch steam|exe, the kill, and the hooks and "
    "checks on the real install (live run)",
]
SELFTEST_WINDOWS_ONLY = [
    "the stand-in scenarios (phases, hang rules, kill, take-out after a hang, hand-off, crash), "
    "watch --pid on a stand-in, the watch JSON of real runs, probe (full selftest)",
]


def _absent_pid():
    """A pid that no process has right now (a multiple of 4: Windows ignores a pid's low two bits)."""
    pids = {p for p, _, _ in list_processes()}
    cand = (max(pids | {0}) // 4 + 1000) * 4
    while cand in pids:
        cand += 4
    return cand


def _contract_shape(code, j):
    """True if `j` carries the common keys of meta/test-harness.md section 10.1 consistently with `code`."""
    try:
        json.dumps(j)
    except (TypeError, ValueError):
        return False
    return (isinstance(j, dict) and all(k in j for k in COMMON_KEYS) and j["tool"] == TOOL
            and j["contract"] == CONTRACT and isinstance(j["cmd"], str)
            and j["ok"] is (code == EXIT_OK) and ((j["error"] is None) == (code == EXIT_OK))
            and (j["error"] is None or (isinstance(j["error"], str) and "\n" not in j["error"]))
            and (j["pid"] is None or isinstance(j["pid"], int))
            and (j["run_dir"] is None or os.path.isabs(j["run_dir"]))
            and (j["granted"] is None or isinstance(j["granted"], str)))


def _selftest_contract(ok, cli, child, tmp, md, rb, spec, hooks_json):
    """Hooks schema 2 and the JSON / exit-code contract of every subcommand except watch on a live
    process and probe. Starts no stand-in, opens no window, captures nothing: the only child
    processes are console ones (python, powershell) started with CREATE_NO_WINDOW."""
    me_img = own_image() if IS_WIN else "python.exe"
    nosuch = ["no_such_game_123.exe"]
    # ---- schema 2: a put-in whose prelude lives in another runbook
    s1 = os.path.join(tmp, "S1_repacked")
    os.makedirs(s1, exist_ok=True)
    rb_put = os.path.join(s1, "README.md")
    md_put = ("# S1\n\n## Put a test in\n\n```powershell\nWrite-Output \"put in $A\"\n"
              "New-Item -ItemType File -Force \"$env:GRBH_PUTIN\" | Out-Null\n```\n")
    with open(rb_put, "w", encoding="utf-8") as f:
        f.write(md_put)
    put = {"runbook": rb_put, "heading": "Put a test in", "cwd": tmp, "timeout": 120,
           "prelude": {"runbook": rb, "heading": "Variables", "assignments_only": True}}
    script_put, _ = build_hook_script(put)
    ok(script_put == '$A = "alpha"   # a\n$B = "beta"\nWrite-Output "put in $A"\n'
                     'New-Item -ItemType File -Force "$env:GRBH_PUTIN" | Out-Null\n',
       "schema 2: a put-in's prelude.runbook is read from another file (the lane README)")
    ok(resolve_path("<repo>" + os.sep + "meta" + os.sep + "x.md") == os.path.join(REPO, "meta", "x.md"),
       "schema 2: `<repo>` resolves in a runbook path")
    put["sha256"] = hook_sha(script_put)
    spec["hooks"]["putin"] = put
    state = os.path.join(tmp, "state.bin")
    with open(state, "wb") as f:
        f.write(b"vanilla")
    spec["checks"]["start"] = [
        {"kind": "sha256", "about": "the vanilla state file", "path": state, "expect": sha256_file(state)},
        {"kind": "cmd", "about": "stand-in for forge_inspect --folder", "argv": [sys.executable, "-c", "print('IN SYNC')"],
         "expect_regex": "IN SYNC"}]
    spec["checks"]["launch"] = [{"kind": "sha256", "about": "the test state (not put in)", "path": state,
                                 "expect": "0" * 64}]
    with open(hooks_json, "w", encoding="utf-8") as f:
        json.dump(spec, f)
    # a hooks file whose take-out block fails, and one with a block that isn't there
    rb_fail = os.path.join(tmp, "FAIL.md")
    with open(rb_fail, "w", encoding="utf-8") as f:
        f.write("# F\n\n## Fails\n\n```powershell\nWrite-Output 'failing on purpose'\nexit 3\n```\n")
    fail_hook = {"runbook": rb_fail, "heading": "Fails", "cwd": tmp, "timeout": 120}
    fail_hook["sha256"] = hook_sha(build_hook_script(fail_hook)[0])
    fail_json = os.path.join(tmp, "fail.hooks.json")
    with open(fail_json, "w", encoding="utf-8") as f:
        json.dump({"hooks": {"takeout": fail_hook}, "checks": {}}, f)
    bare_json = os.path.join(tmp, "bare.hooks.json")
    with open(bare_json, "w", encoding="utf-8") as f:
        json.dump({"hooks": {"takeout": {"runbook": rb, "heading": "Take a test out", "block": 7}}, "checks": {}}, f)

    # ---- hook show / pin, both names
    for name in HOOK_NAMES:
        h = spec["hooks"][name]
        code, j = cli("hook", "show", hooks_json, name)
        ok(code == 0 and j.get("hook") == name and j.get("match") is True and j.get("sha256") == h["sha256"]
           and j.get("pinned") == h["sha256"] and j.get("script") == build_hook_script(h)[0]
           and j.get("runbook") == os.path.abspath(h["runbook"]),
           f"hook show {name}: exit 0, matches its pin, the JSON carries the script", cli.err)
        code, j = cli("hook", "pin", hooks_json, name)
        ok(code == 0 and j.get("hook") == name and j.get("sha256") == h["sha256"] and j.get("match") is True,
           f"hook pin {name}: exit 0 and the hash to pin", cli.err)
    code, j = cli("hook", "show", hooks_json, "putin")
    ok(j.get("prelude_runbook") == os.path.abspath(rb) and j.get("runbook") == os.path.abspath(rb_put),
       "hook show putin: names both runbooks, the block's and the prelude's", cli.err)
    pin_put = put["sha256"]
    # drift in the put-in's own block, then in its prelude's file
    for what, path, text, edit in (("its block", rb_put, md_put, ("put in", "put IN")),
                                   ("its prelude's runbook", rb, md, ('"beta"', '"BETA"'))):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(*edit))
        try:
            code, j = cli("hook", "show", hooks_json, "putin")
            ok(code == 5 and j.get("match") is False and j.get("pinned") == pin_put and j.get("sha256") != pin_put,
               f"hook show putin after an edit to {what}: exit 5, match false", cli.err)
            code, j = cli("hook", "pin", hooks_json, "putin")
            ok(code == 0 and j.get("sha256") not in (None, pin_put) and j.get("match") is False,
               f"hook pin putin after an edit to {what}: exit 0 with the new hash to review", cli.err)
            rd = os.path.join(tmp, "run_drift")
            code, j = cli("hook", "run", hooks_json, "putin", "--granted", "selftest", "--run-dir", rd)
            ok(code == 5 and "pin" in (j.get("error") or "") and not os.path.exists(rd),
               f"hook run putin after an edit to {what}: refused (exit 5), nothing written", cli.err)
        finally:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    code, j = cli("hook", "show", bare_json, "takeout")
    ok(code == 5 and "block 7 not found" in (j.get("error") or ""), "hook show: a block that isn't there -> exit 5",
       cli.err)
    code, j = cli("hook", "show", bare_json, "putin")
    ok(code == 5 and "no hook" in (j.get("error") or ""), "hook show: a hook the file doesn't have -> exit 5", cli.err)
    # ---- a held hooks file (2026-12-05: hooks staged on vanilla, the install on the modded profile):
    # show and check still read it; hook run and a watch given it refuse, nothing written
    held_json = os.path.join(tmp, "held.hooks.json")
    with open(held_json, "w", encoding="utf-8") as f:
        json.dump(dict(spec, hold="selftest: staged on another baseline"), f)
    code, j = cli("hook", "show", held_json, "takeout")
    ok(code == 0 and j.get("match") is True and j.get("hold") == "selftest: staged on another baseline",
       "hook show on a held file: exit 0, and the JSON names the hold", cli.err)
    code, j = cli("hook", "show", hooks_json, "takeout")
    ok(code == 0 and "hold" in j and j["hold"] is None, "hook show on a file without one: hold null", cli.err)
    for hk in HOOK_NAMES:
        rdh = os.path.join(tmp, f"run_held_{hk}")
        code, j = cli("hook", "run", held_json, hk, "--granted", "selftest", "--run-dir", rdh)
        ok(code == 5 and "held" in (j.get("error") or "") and "another baseline" in (j.get("error") or "")
           and not os.path.exists(rdh),
           f"hook run {hk} on a held file: refused (exit 5) with the reason, no run folder written", cli.err)
    rdh = os.path.join(tmp, "run_held_watch")
    code, j = cli("watch", "--pid", os.getpid(), "--hooks", held_json, "--granted", "selftest", "--run-dir", rdh)
    ok(code == 5 and "held" in (j.get("error") or "") and not os.path.exists(rdh),
       "watch --hooks on a held file: refused (exit 5) before any run folder", cli.err)
    code, j = cli("check", held_json, "start")
    ok(code == 0 and j.get("results"), "check on a held file still reads (exit 0)", cli.err)

    # ---- check start | launch | end
    rdc = os.path.join(tmp, "run_check")
    code, j = cli("check", hooks_json, "start", "--run-dir", rdc)
    ok(code == 0 and j.get("stage") == "start" and len(j.get("results", [])) == 2
       and all(set(r) == {"kind", "about", "ok", "detail"} and r["ok"] for r in j["results"])
       and j.get("run_dir") == os.path.abspath(rdc) and os.path.isfile(os.path.join(rdc, "check_start.log")),
       "check start: exit 0, results [{kind, about, ok, detail}], its log in --run-dir", cli.err)
    code, j = cli("check", hooks_json, "launch")
    ok(code == 1 and j.get("results") and j["results"][0]["ok"] is False and j.get("run_dir") is None,
       "check launch with a failing check: exit 1, and no folder without --run-dir", cli.err)
    code, j = cli("check", hooks_json, "end")
    ok(code == 0 and j.get("stage") == "end" and len(j.get("results", [])) == 1, "check end: exit 0", cli.err)
    code, j = cli("check", bare_json, "start")
    ok(code == 1 and j.get("results") == [], "check: a stage with no checks verifies nothing -> exit 1", cli.err)
    inst = os.path.join(tmp, "inst")
    os.makedirs(inst, exist_ok=True)
    rd_in = os.path.join(inst, "runs", "c")
    code, j = cli("check", hooks_json, "start", "--install", inst, "--run-dir", rd_in)
    ok(code == 5 and not os.path.exists(rd_in), "check --run-dir inside the install: refused (exit 5), nothing written",
       cli.err)

    # ---- hook run: the refusals, then a clean block and a failing one
    mark_put = os.path.join(tmp, "putin.ran")
    os.environ["GRBH_PUTIN"] = mark_put
    saved = {k: list(v) for k, v in GUARD_NAMES.items()}
    try:
        GUARD_NAMES["grb"], GUARD_NAMES["atk"] = list(nosuch), list(nosuch)
        rd = os.path.join(tmp, "run_nogrant")
        code, j = cli("hook", "run", hooks_json, "putin", "--run-dir", rd)
        ok(code == 5 and "--granted" in (j.get("error") or "") and not os.path.exists(rd) and not os.path.exists(mark_put),
           "hook run without --granted: refused (exit 5), nothing written or run", cli.err)
        GUARD_NAMES["grb"] = [me_img]
        rd = os.path.join(tmp, "run_grb")
        code, j = cli("hook", "run", hooks_json, "takeout", "--granted", "selftest", "--run-dir", rd)
        ok(code == 5 and "GRB is running" in (j.get("error") or "") and isinstance(j.get("pid"), int)
           and not os.path.exists(rd), "hook run with a game alive: refused (exit 5), its pid in the JSON", cli.err)
        GUARD_NAMES["grb"], GUARD_NAMES["atk"] = list(nosuch), [me_img]
        rd = os.path.join(tmp, "run_atk")
        code, j = cli("hook", "run", hooks_json, "putin", "--granted", "selftest", "--run-dir", rd)
        ok(code == 5 and "AnvilToolkit" in (j.get("error") or "") and not os.path.exists(rd),
           "hook run with ATK alive: refused (exit 5)", cli.err)
        GUARD_NAMES["atk"] = list(nosuch)
        code, j = cli("hook", "run", hooks_json, "putin", "--granted", "selftest", "--install", inst,
                      "--run-dir", os.path.join(inst, "runs", "h"))
        ok(code == 5 and not os.path.exists(os.path.join(inst, "runs")) and not os.path.exists(mark_put),
           "hook run --run-dir inside the install: refused (exit 5)", cli.err)
        rd = os.path.join(tmp, "run_putin")
        code, j = cli("hook", "run", hooks_json, "putin", "--granted", "selftest", "--run-dir", rd)
        ok(code == 0 and j.get("hook") == "putin" and j.get("exit_code") == 0 and j.get("sha256") == pin_put
           and j.get("run_dir") == os.path.abspath(rd) and j.get("granted") == "selftest"
           and os.path.isfile(j.get("script") or "") and os.path.dirname(j["script"]) == j["run_dir"]
           and os.path.isfile(j.get("log") or "") and os.path.exists(mark_put),
           "hook run putin: exit 0, the block ran, script and log in --run-dir", cli.err)
        rd = os.path.join(tmp, "run_fail")
        code, j = cli("hook", "run", fail_json, "takeout", "--granted", "selftest", "--run-dir", rd)
        ok(code == 1 and j.get("exit_code") == 3 and "exited 3" in (j.get("error") or ""),
           "hook run: a block that exits 3 -> exit 1, exit_code 3", cli.err)
    finally:
        GUARD_NAMES.clear()
        GUARD_NAMES.update(saved)

    # ---- watch: the refusals and the exit codes that need no process
    absent = _absent_pid() if IS_WIN else 999996
    if IS_WIN:
        rd = os.path.join(tmp, "run_w_absent")
        code, j = cli("watch", "--pid", absent, "--until", "exit", "--run-dir", rd)
        ok(code == 3 and j.get("pid") == absent and "no process" in (j.get("error") or "") and not os.path.exists(rd),
           "watch --pid with no such process: exit 3, nothing watched or written", cli.err)
        rd = os.path.join(tmp, "run_w_denied")
        code, j = cli("watch", "--pid", 0, "--until", "exit", "--run-dir", rd)
        ok(code == 3 and "access denied" in (j.get("error") or "") and not os.path.exists(rd),
           "watch --pid on a process it can't open (pid 0): exit 3, access denied", cli.err)
        rd = os.path.join(tmp, "run_w_nogrant")
        code, j = cli("watch", "--pid", absent, "--kill-on-hang", "--run-dir", rd)
        ok(code == 5 and "--granted" in (j.get("error") or "") and not os.path.exists(rd),
           "watch --kill-on-hang without --granted: refused (exit 5)", cli.err)
        code, j = cli("watch", "--pid", absent, "--launch", "steam")
        ok(code == 2, "watch --pid with --launch steam: a usage error (exit 2)", cli.err)
        code, j = cli("watch", "--pid", absent, "--granted", "selftest", "--install", inst,
                      "--run-dir", os.path.join(inst, "runs", "w"))
        ok(code == 5 and not os.path.exists(os.path.join(inst, "runs")),
           "watch --run-dir inside the install: refused (exit 5)", cli.err)
    ok(watch_exit("reached", "world") == 0 and watch_exit("reached", "menu") == 0
       and watch_exit("exited", "exit") == 0 and watch_exit("exited", "world") == 1
       and all(watch_exit(o, "exit") == 1 for o in ("hang", "crash", "exited-before-game", "timeout"))
       and watch_exit("no-process", "world") == 3,
       "watch exit codes: 0 reached / clean exit under --until exit, 1 hang crash exit timeout, 3 no process")

    # ---- usage errors (2) and an internal error (4)
    for argv, what in ((("hook", "show"), "hook show without its arguments"),
                       (("hook", "run", hooks_json, "nobody"), "an unknown hook name"),
                       (("check", hooks_json, "bogus"), "an unknown check stage"),
                       (("check", hooks_json, "start", "--no-such-flag"), "an unknown flag"),
                       (("hook", "show", os.path.join(tmp, "missing.hooks.json"), "putin"), "a hooks file that isn't there"),
                       ((), "no command at all")):
        code, j = cli(*argv)
        ok(code == 2 and j.get("error"), f"usage error, {what}: exit 2 with the JSON", cli.err)
    keep = COMMANDS["hook show"]
    COMMANDS["hook show"] = lambda a, out: 1 // 0
    try:
        code, j = cli("hook", "show", hooks_json, "putin")
    finally:
        COMMANDS["hook show"] = keep
    ok(code == 4 and "ZeroDivisionError" in (j.get("error") or "") and "Traceback" in cli.err,
       "an internal error: exit 4, the JSON still printed, the traceback on stderr", cli.err)

    # ---- the real stdout of a child interpreter (CREATE_NO_WINDOW: no window)
    code, j, raw, err = child("hook", "show", hooks_json, "putin")
    ok(code == 0 and isinstance(j, dict) and j.get("ok") is True and raw.strip().count(b"\n") == 0
       and raw.isascii() and "--- script" in err,
       "a child process: stdout is one JSON object on one line (ASCII-escaped), the human lines on stderr", err)
    code, j, raw, err = child("check", hooks_json, "bogus")
    ok(code == 2 and isinstance(j, dict) and j.get("ok") is False and j.get("error") and "usage" in err,
       "a child process: an argparse error is one JSON object, exit 2, the usage on stderr", err)
    code, j, raw, err = child("--help")
    ok(code == 0 and isinstance(j, dict) and j.get("cmd") == "help" and "usage" in err.lower(),
       "a child process: --help prints to stderr, exit 0, JSON on stdout", err)


def selftest(no_windows=False):
    """[{name, ok}] for every check. no_windows: only the checks that start no process with a
    window and capture nothing (the unit checks, hooks, the JSON contract, the refusals)."""
    checks = []

    def ok(cond, what, why=None):
        cond = bool(cond)
        say(f"  {'ok  ' if cond else 'FAIL'} {what}")
        if not cond and why:
            say("       " + "\n       ".join(str(why).rstrip().splitlines()[-12:]))
        checks.append({"name": what, "ok": cond})
        return cond

    seen = []

    def cli(*argv):
        """run_cli in this process, its human lines kept in cli.err (shown when a check fails)."""
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            code, j = run_cli([str(x) for x in argv])
        cli.err = buf.getvalue()
        seen.append((argv, code, j))
        return code, j

    cli.err = ""
    me = os.path.abspath(__file__)

    def child(*argv):
        p = subprocess.run([sys.executable, me] + [str(x) for x in argv], capture_output=True,
                           stdin=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=120)
        try:
            j = json.loads(p.stdout.decode("utf-8"))
        except ValueError:
            j = None
        return p.returncode, j, p.stdout, p.stderr.decode("utf-8", "replace")

    def shapes(where):
        bad = [f"{' '.join(str(x) for x in argv)} -> {code}" for argv, code, j in seen if not _contract_shape(code, j)]
        ok(not bad, f"{where}: every JSON carries the common keys, ok exactly when exit 0, a one-line error "
                    f"exactly when not ({len(seen)} commands)", "\n".join(bad))
        seen.clear()

    tmp = tempfile.mkdtemp(prefix="grb_harness_selftest_")
    stand_ins = []
    try:
        say("unit checks")
        # PNG round trip
        w, h = 7, 3
        bgra = b"".join(bytes([x * 30 % 256, y * 80 % 256, (x + y) * 20 % 256, 0]) for y in range(h) for x in range(w))
        png = png_bytes(w, h, bgra)
        idat = png[png.index(b"IDAT") + 4:png.index(b"IEND") - 8]
        raw = zlib.decompress(idat)
        rgb_back = b"".join(raw[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h))
        want = b"".join(bytes([bgra[i + 2], bgra[i + 1], bgra[i]]) for i in range(0, len(bgra), 4))
        ok(png.startswith(b"\x89PNG") and rgb_back == want, "PNG writer round-trips BGRA -> RGB")
        # picture stats and references
        W, H = 320, 180
        img_a = bytes(b"".join(bytes([0, 0, 255 if x < W // 2 else 20, 0]) for y in range(H) for x in range(W)))
        img_b = bytes(b"".join(bytes([0, 0, 20 if x < W // 2 else 255, 0]) for y in range(H) for x in range(W)))
        sa, sb = frame_stats(W, H, img_a), frame_stats(W, H, img_b)
        ok(change_fraction(sa["samples"], sa["samples"]) == 0.0 and change_fraction(sa["samples"], sb["samples"]) > 0.9,
           "change measure: 0 for the same frame, ~1 for a different one")
        refs = [{"label": "menu", "dhash": sa["dhash"]}, {"label": "loading", "dhash": sb["dhash"]}]
        ok(match_ref(refs, sa["dhash"])[0] == "menu" and match_ref(refs, sb["dhash"])[0] == "loading",
           "reference matching picks the nearest labelled screen")
        # runbook extraction, assignments-only prelude, pin
        md = ("# T\n\n## Variables (x)\n\n```powershell\n$A = \"alpha\"   # a\n$B = \"beta\"\nWrite-Output nope\n```\n\n"
              "## Take a test out — always\n\n```powershell\nWrite-Output \"took out $A $B\"\n"
              "New-Item -ItemType File -Force \"$env:GRBH_MARK\" | Out-Null\n```\n\n## Next\n\n```\nnot me\n```\n\n"
              "## Lane 4\n\n1. step\n   ```powershell\n   $G = \"g\"\n   Copy-Item x y\n   ```\n8. **Undo**\n\n"
              "      ```powershell\n      Write-Output \"undo $G\"\n      ```\n")
        rb = os.path.join(tmp, "README.md")
        with open(rb, "w", encoding="utf-8") as f:
            f.write(md)
        ok(extract_blocks(md, "Lane 4") == ['$G = "g"\nCopy-Item x y', 'Write-Output "undo $G"'],
           "fenced blocks inside list items are found and dedented")
        spec = {"hooks": {"takeout": {"runbook": rb, "heading": "Take a test out",
                                      "prelude": {"heading": "Variables", "assignments_only": True}}}}
        script, _ = build_hook_script(spec["hooks"]["takeout"])
        ok(script == '$A = "alpha"   # a\n$B = "beta"\nWrite-Output "took out $A $B"\n'
                     'New-Item -ItemType File -Force "$env:GRBH_MARK" | Out-Null\n',
           "hook script = assignment lines of the prelude + the runbook block, nothing else")
        try:
            verify_hook(spec, "takeout")
            ok(False, "an unpinned hook is refused")
        except ValueError:
            ok(True, "an unpinned hook is refused")
        spec["hooks"]["takeout"]["sha256"] = hook_sha(script)
        ok(verify_hook(spec, "takeout")[0] == script, "a pinned hook verifies")
        with open(rb, "w", encoding="utf-8") as f:
            f.write(md.replace("took out", "took OUT"))
        try:
            verify_hook(spec, "takeout")
            ok(False, "a runbook block edited after pinning is refused")
        except ValueError:
            ok(True, "a runbook block edited after pinning is refused")
        with open(rb, "w", encoding="utf-8") as f:
            f.write(md)
        hooks_json = os.path.join(tmp, "selftest.hooks.json")
        mark = os.path.join(tmp, "takeout.ran")
        spec["checks"] = {"end": [{"kind": "cmd", "argv": [sys.executable, "-c", "print('IN SYNC')"],
                                   "expect_regex": "IN SYNC", "about": "stand-in for forge_inspect --folder"}]}
        with open(hooks_json, "w", encoding="utf-8") as f:
            json.dump(spec, f)
        # logs
        lp = os.path.join(tmp, "launcher_log.txt")
        with open(lp, "w", encoding="utf-8") as f:
            f.write("old line\n")
        tail = LogTail(lp)
        with open(lp, "a", encoding="utf-8") as f:
            f.write("[ 1]  2026-10-10 09:08:02      [ 2]     INFO       ApiProcessConnection.cpp (138)    "
                    "Game with process id 23280 has been started with product id 62412 (branch: 'default').\n")
        new = tail.poll()
        ok(len(new) == 1 and parse_launcher(new) == [(23280, "started", 62412)],
           "launcher log: only appended lines are read, and the game's pid is parsed")
        with open(lp, "w", encoding="utf-8") as f:
            f.write("x\n")
        ok(tail.poll() == ["x"], "launcher log: a rotated (shorter) log is read from the start")
        ok(API_R1_RE.match("[ 42804]  2026-10-10 14:06:30      [  6620]     ERROR   x").group(1) == "42804",
           "api_r1_log: the pid of a launch line is parsed")
        # guards
        ok(kill_command("GRB.exe", 5) == ["taskkill", "/F", "/T", "/IM", "GRB.exe"] and
           kill_command("python.exe", 5) == ["taskkill", "/F", "/T", "/PID", "5"] and
           kill_command("GRB.exe", 5, by_pid=True) == ["taskkill", "/F", "/T", "/PID", "5"],
           "the game is killed by image name, anything else (and any watch --pid) only by pid")
        try:
            guard_run_dir(os.path.join(tmp, "inst", "runs", "x"), os.path.join(tmp, "inst"))
            ok(False, "a run folder inside the install is refused")
        except Refused:
            ok(True, "a run folder inside the install is refused")
        try:
            guard_run_dir(os.path.join(REPO, "runs"), None)
            ok(False, "a run folder inside the repo is refused")
        except Refused:
            ok(True, "a run folder inside the repo is refused")
        prof = os.environ.get("USERPROFILE", "")
        ok(not prof or "<user>" in scrub(prof + r"\AppData\Local\Temp"), "reports write C:\\Users\\<user>")
        ok(_ns(launch="steam", granted=None, label="x") is not None, "namespace builds")
        try:
            cmd_watch(_ns(launch="steam", granted=None), log=lambda s: None)
            ok(False, "a launch without --granted is refused")
        except Refused as e:
            ok("--granted" in str(e), "a launch without --granted is refused")

        say("run folders other processes can see (S1a's first run: Store Python hid the put-in from PowerShell)")
        dr = default_run_root()
        la = os.environ.get("LOCALAPPDATA")
        ok(not (la and is_under(dr, la)) and dr.endswith(os.path.join("grb_harness", "runs")),
           f"the default run root is outside %LOCALAPPDATA% ({scrub(dr)})")
        vis = os.path.join(tmp, "visible_check")
        vis_seen = ensure_run_dir(vis)
        ok(vis_seen is (True if IS_WIN else None) and not os.path.exists(os.path.join(vis, ".visible")),
           f"ensure_run_dir: cmd.exe sees a file written in %TEMP% ({vis_seen}); its probe file is removed")
        if IS_WIN:
            ok(child_sees(os.path.join(tmp, "no such file here")) is False, "child_sees: a missing file is False")
            pct = os.path.join(tmp, "100%_done")
            os.makedirs(pct, exist_ok=True)
            ok(child_sees(pct) is True, "child_sees: a path with % goes to PowerShell's -LiteralPath and is seen")
        real_cs = globals()["child_sees"]
        try:
            globals()["child_sees"] = lambda p: False
            try:
                ensure_run_dir(os.path.join(tmp, "hidden_check"))
                ok(False, "ensure_run_dir refuses a folder cmd.exe can't see")
            except Refused as e:
                ok("--run-root" in str(e) and e.code == EXIT_REFUSED and e.fields.get("run_dir_visible") is False,
                   "ensure_run_dir refuses a folder cmd.exe can't see (exit 5, names --run-root)")
            globals()["child_sees"] = lambda p: None
            ok(ensure_run_dir(os.path.join(tmp, "unknown_check")) is None, "ensure_run_dir: can't tell -> passes")
        finally:
            globals()["child_sees"] = real_cs
        ok(isinstance(packaged_python(), bool), f"packaged_python answers ({packaged_python()})")

        say("the world by its HUD minimap (layer 2's detector) and character select by read volume")
        mfn, merr = load_minimap()
        ok(mfn is not None, f"layer 2's minimap detector loads from grb_drive.py ({merr or 'ok'})")
        if mfn:
            hud = mfn(Frame(1584, 861, fake_hud_frame(1584, 861, True)))
            bare = mfn(Frame(1584, 861, fake_hud_frame(1584, 861, False)))
            ok(hud.get("seen") is True and bare.get("seen") is False,
               f"a synthetic HUD minimap at GRB's 1584x861 is seen ({hud}), the same frame without it isn't")
        ns = _ns()
        ok(ns.world_min_read == 2560 << 20 and ns.select_min_read == 1200 << 20
           and ns.select_min_read < (1601 << 20) and (1606 << 20) < ns.world_min_read < (3236 << 20),
           "defaults: --world-min-mb 2560 (worlds 3,236-3,365 MB), --select-min-mb 1200 (character "
           "select 1,601.5-1,605.8 MB sits between them)")

        say("Steam Input for GRB from localconfig.vdf (read-only), and --stop-file")
        doc = vdf_load('// a comment\n"Root"\n{\n\t"a"\t\t"1"\n\t"Blk" { "k" "v \\"q\\"" }\n'
                       '\t"a"\t\t"2"\n\t"Blk" { "k" "dropped" }\n}\n')
        ok(doc == {"Root": {"a": "1", "Blk": {"k": 'v "q"'}}} and kv_get(doc["Root"], "blk") == {"k": 'v "q"'},
           "vdf_load: nested blocks, escapes and comments; the first of a repeated key wins; lookups ignore case")
        try:
            vdf_load('"x" { "y" "z"')
            ok(False, "vdf_load refuses a file that ends inside a block")
        except ValueError:
            ok(True, "vdf_load refuses a file that ends inside a block")
        fake_steam = os.path.join(tmp, "steam")

        def fake_lc(body):
            d = os.path.join(fake_steam, "userdata", "424242", "config")
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "localconfig.vdf"), "w", encoding="utf-8") as f:
                f.write('"UserLocalConfigStore"\n{\n\t"Software" { "Valve" { "Steam" { "apps" { "2231380" '
                        '{ "LastPlayed" "1" } } } } }\n' + body + '}\n')
            return steam_input_state(STEAM_APPID, steam=fake_steam, account=424242)
        cases = [
            ('\t"apps" { "2231380" { "UseSteamControllerConfig" "0" } }\n\t"SteamController_XBoxSupport" "1"\n',
             True, "GRB's own 0 beside the global 1 (SylDesk's state, 2026-12-04) -> off"),
            ('\t"SteamController_XBoxSupport" "0"\n', True, "no setting of GRB's own, the global Xbox support 0 -> off"),
            ('\t"apps" { "2231380" { "UseSteamControllerConfig" "2" } }\n\t"SteamController_XBoxSupport" "0"\n',
             False, "GRB's own 2 -> on, whatever the global says"),
            ('\t"SteamController_XBoxSupport" "1"\n', False, "no setting of GRB's own, the global 1 -> on"),
            ('', None, "neither setting -> can't tell"),
        ]
        for body, want, what in cases:
            got = fake_lc(body)
            flat = json.dumps(got)
            ok(got["off"] is want and "424242" not in flat and fake_steam not in flat,
               f"steam_input_state: {what} (off {got['off']}); the JSON names no account id or path")
        if guard_running("grb"):
            # probe opens GRB's process and lists its windows: never during a live window
            ok(True, "probe with a Steam Input read that raises: SKIPPED, GRB is running (a live window)")
        else:
            real_si = globals()["steam_input_state"]
            try:
                def _boom(*args, **kw):
                    raise TypeError("a non-int ActiveUser")
                globals()["steam_input_state"] = _boom
                pout = {}
                pcode = cmd_probe(_ns(install=None), pout)
            finally:
                globals()["steam_input_state"] = real_si
            ok(pcode == EXIT_OK and (pout.get("steam_input") or {}).get("off") is None
               and isinstance((pout.get("running") or {}).get("steam"), list),
               "probe: a Steam Input read that raises leaves probe at exit 0 (off null), and running.steam lists "
               "Steam's pids: the take-out gate's probe never fails on it")
        missing = steam_input_state(STEAM_APPID, steam=fake_steam, account=7)
        ok(missing["off"] is None and "could not be read" in missing["why"],
           "steam_input_state: an account with no localconfig.vdf -> can't tell")
        if IS_WIN:
            sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
            try:
                sf = os.path.join(tmp, "watch.STOP")
                threading.Timer(1.5, lambda: open(sf, "w").close()).start()
                args = _ns(pid=sleeper.pid, until="world", stop_file=sf, kill_on_hang=True, interval=0.4,
                           exe_names=[own_image()], max_seconds=20.0, splash_timeout=60.0, boot_timeout=60.0,
                           run_dir=os.path.join(tmp, "run_stop"), label="st-stop", no_minimap=True)
                rep_, _rd, fields = cmd_watch(args, log=lambda m: None)
                ok(rep_["outcome"] == "stopped" and fields.get("killed") is False and sleeper.poll() is None
                   and watch_exit("stopped", "world") == EXIT_OK,
                   f"--stop-file: a watch (--pid on a windowless child) ends 'stopped', exit 0, the process "
                   f"untouched ({rep_['outcome']}: {rep_.get('reason')})")
            finally:
                sleeper.kill()

        say("hooks schema 2 and the JSON contract (no windows, no capture)")
        _selftest_contract(ok, cli, child, tmp, md, rb, spec, hooks_json)
        shapes("contract checks")
        if no_windows:
            say("--no-windows: the stand-in scenarios, watch --pid on a stand-in and probe are left to the full selftest")
            return checks
        if not IS_WIN:
            say("end-to-end scenarios need Windows; skipped")
            return checks
        # ---- end to end, against a stand-in process
        say("end-to-end (stand-in windows sit past the right edge of the virtual screen, out of sight; "
            "they never take focus; capture is PrintWindow only)")
        fast = dict(interval=0.4, splash_timeout=4.0, boot_timeout=25.0, load_timeout=20.0, hung=2.0, stall=3.0,
                    settle_secs=2.0, settle_bytes=1 << 20, resume_bytes=10 << 20, boot_min_read=20 << 20,
                    world_min_read=60 << 20, select_min_read=40 << 20, world_settle_bytes=16 << 20,
                    shot_every=3.0, max_seconds=30.0,
                    handoff_grace=4.0,
                    launch_timeout=6.0, exe_names=[own_image()], run_root=tmp, capture="printwindow")

        def scen(name, game=None, **kw):
            args = _ns(**{**fast, **kw})
            args.launch = "cmd"
            args.launch_cmd = [sys.executable, me, "_fakegame", game or name, "40"]
            args.label = f"st-{name}"
            out = []
            rep, rd, fields = cmd_watch(args, log=lambda s: out.append(s))
            return name, rep, rd, out, fields

        os.environ["GRBH_MARK"] = mark
        jobs = [("menu", dict(until="menu")),
                ("world", dict(until="world", world_settle_bytes=1 << 20)),   # the old rule: settle only
                ("splash-hang", dict(kill_on_hang=True, hooks=hooks_json)),
                ("not-responding", dict(kill_on_hang=True)), ("frozen", dict(kill_on_hang=True)),
                ("crash", dict()), ("handoff", dict(until="menu")),
                # S1a, 2026-12-03: the open world streams, so reads never "settle" after a load
                ("world-stream", dict(game="stream", until="world")),
                ("world-heavy", dict(game="stream-heavy", until="world", load_timeout=6.0, kill_on_hang=True)),
                # select_min_read at world_min_read: no character-select band, so easing reads stay "loading"
                ("load-hang", dict(game="stream", world_min_read=400 << 20, select_min_read=400 << 20,
                                   load_timeout=6.0, kill_on_hang=True)),
                # the same reads with the band (40-400 MB): an eased load there is select?, never killed
                ("select-band", dict(game="stream", world_min_read=400 << 20, load_timeout=6.0, kill_on_hang=True,
                                     max_seconds=12.0)),
                # S1, 2026-12-04: a click-through, the menu never settles, so no menu? and no loading
                ("click-through", dict(game="clickthrough", until="world")),
                ("click-heavy", dict(game="clickthrough-heavy", until="world", boot_timeout=8.0, kill_on_hang=True)),
                # select_min_read at world_min_read: no character-select band, so boot-timeout still applies
                ("boot-hang", dict(game="clickthrough-heavy", world_min_read=400 << 20, select_min_read=400 << 20,
                                   boot_timeout=8.0, kill_on_hang=True)),
                # M3a, 2026-12-04: a settle at character select (~1.6 GB) is not the world
                ("select-world", dict(game="select", until="world")),
                # the second reader, 2026-12-04: the unattended route reaches character select still in boot
                ("click-select", dict(game="clickselect", until="world", boot_timeout=6.0, kill_on_hang=True,
                                      max_seconds=12.0)),
                ("select-reads", dict(game="select", until="world", no_minimap=True))]
        results = {}
        threads = []

        def runner(n, kw):
            try:
                results[n] = scen(n, **kw)
            except BaseException as e:      # noqa: BLE001 — a selftest reports, it doesn't die
                results[n] = (n, {"outcome": "error", "reason": repr(e)}, None, [], {})

        for n, kw in jobs:
            th = threading.Thread(target=runner, args=(n, kw))
            th.start()
            threads.append(th)
            time.sleep(0.3)
        for th in threads:
            th.join(90)
        r = {n: {"shots": [], "processes": [], "events": [], **v[1]} for n, v in results.items()}
        jf = {n: v[4] for n, v in results.items()}

        def show(n):
            v = r.get(n, {})
            return f"{v.get('outcome')} / {v.get('furthest_phase')} — {v.get('reason')}"

        ok(r["menu"]["outcome"] == "reached" and r["menu"]["furthest_phase"] == "menu?",
           f"menu: splash -> boot -> menu? ({show('menu')})")
        ok(r["menu"].get("phase_at_s", {}).get("splash") is not None, "menu: the splash window was seen first")
        ok(len(r["menu"]["shots"]) >= 1 and r["menu"]["capture_method"] == "printwindow",
           f"menu: screenshots written ({len(r['menu']['shots'])}, via {r['menu']['capture_method']})")
        lumas = []
        if results["menu"][2]:
            try:
                lumas = [json.loads(l)["luma"] for l in open(os.path.join(results["menu"][2], "shots.jsonl"), encoding="utf-8")]
            except OSError:
                pass
        ok(any(x > 1 for x in lumas), f"menu: PrintWindow renders the off-screen stand-in (not black; luma {lumas[:4]})")
        ok(r["world"]["outcome"] == "reached" and r["world"]["furthest_phase"] == "world?",
           f"world: menu? -> loading -> world? ({show('world')})")
        ok(r["world"].get("world_signal") == "settle" and jf["world"].get("world_signal") == "settle",
           f"world: with --world-settle-mb at --settle-mb (the old rule), reads that settle give world_signal "
           f"settle ({r['world'].get('world_signal')})")
        ws = r["world-stream"]
        ok(ws["outcome"] == "reached" and ws["furthest_phase"] == "world?" and ws.get("world_signal") == "stream",
           f"world-stream: a world that keeps reading ~8 MB per 2 s (over --settle-mb, under --world-settle-mb) "
           f"is world? by stream ({show('world-stream')}; by {ws.get('world_signal')})")
        hv, hvf = r["world-heavy"], jf["world-heavy"]
        ok(hv["outcome"] == "reached" and hv.get("world_signal") == "load-timeout" and not hv.get("kill")
           and hvf.get("killed") is False and hvf.get("alive") is True,
           f"world-heavy: loading past --load-timeout and past the world threshold, the window answering: world?, "
           f"never killed even with --kill-on-hang ({show('world-heavy')}; killed {hvf.get('killed')}, "
           f"alive {hvf.get('alive')})")
        lh, lhf = r["load-hang"], jf["load-hang"]
        ok(lh["outcome"] == "hang" and str(lh.get("reason", "")).startswith("load-timeout")
           and lhf.get("hang_rule") == "load-timeout" and bool(lh.get("kill")) and lh["kill"]["gone_after_s"] is not None,
           f"load-hang: the same reads under the world threshold are still a load-timeout hang, killed "
           f"({show('load-hang')})")
        ct = r["click-through"]
        ok(ct["outcome"] == "reached" and ct["furthest_phase"] == "world?" and ct.get("world_signal") == "stream"
           and not any(k in ct.get("phase_at_s", {}) for k in ("menu?", "loading")),
           f"click-through: reads never settle between the boot and the world, so boot -> world? by stream, "
           f"no menu? or loading ({show('click-through')}; phases {sorted(ct.get('phase_at_s', {}))})")
        ch, chf = r["click-heavy"], jf["click-heavy"]
        ok(ch["outcome"] == "reached" and ch.get("world_signal") == "boot-timeout" and not ch.get("kill")
           and chf.get("killed") is False and chf.get("alive") is True,
           f"click-heavy: still in boot past --boot-timeout and past the world threshold, the window answering: "
           f"world?, never killed even with --kill-on-hang ({show('click-heavy')}; killed {chf.get('killed')}, "
           f"alive {chf.get('alive')})")
        bh, bhf = r["boot-hang"], jf["boot-hang"]
        ok(bh["outcome"] == "hang" and str(bh.get("reason", "")).startswith("boot-timeout")
           and bhf.get("hang_rule") == "boot-timeout" and bool(bh.get("kill")) and bh["kill"]["gone_after_s"] is not None,
           f"boot-hang: the same reads under the world threshold are still a boot-timeout hang, killed "
           f"({show('boot-hang')})")
        sw, swf = r["select-world"], jf["select-world"]
        pa = sw.get("phase_at_s", {})
        ok(sw["outcome"] == "reached" and sw["furthest_phase"] == "world" and sw.get("world_signal") == "minimap"
           and swf.get("minimap_used") is True and "select?" in pa and "world?" not in pa
           and pa.get("world", 0) > pa.get("select?", 1e9),
           f"select-world: a settle at character select is select?, then the HUD minimap (layer 2's detector, "
           f"through layer 1's PrintWindow capture) makes it world ({show('select-world')}; phases {pa})")
        sr, srf = r["select-reads"], jf["select-reads"]
        pr = sr.get("phase_at_s", {})
        ok(sr["outcome"] == "reached" and sr["furthest_phase"] == "world?" and sr.get("world_signal") == "stream"
           and srf.get("minimap_used") is False and pr.get("world?", 0) > pr.get("select?", 1e9)
           and (sr.get("last_sample", {}).get("read_mb") or 0) >= 60,
           f"select-reads: with --no-minimap, the settle under --world-min-mb is select?, not world?; the "
           f"second load makes it world? by stream ({show('select-reads')}; phases {pr})")
        cs, csf = r["click-select"], jf["click-select"]
        ok(cs["outcome"] == "timeout" and cs["furthest_phase"] == "select?" and "menu?" not in cs.get("phase_at_s", {})
           and not cs.get("kill") and csf.get("alive") is True,
           f"click-select: a click-through waiting at character select (boot -> select?, past --select-min-mb) "
           f"outlives --boot-timeout and is never killed ({show('click-select')})")
        sb, sbf = r["select-band"], jf["select-band"]
        ok(sb["outcome"] == "timeout" and sb["furthest_phase"] == "select?" and not sb.get("kill")
           and sbf.get("alive") is True,
           f"select-band: reads easing between --select-min-mb and --world-min-mb are select? (the wait at "
           f"character select), so no load-timeout kill ({show('select-band')})")
        ok(all(jf[n].get("minimap_used") is True for n in ("menu", "world", "world-stream")),
           "the minimap detector is on by default in every other watch, and never fired without a HUD")
        sh = r["splash-hang"]
        ok(sh["outcome"] == "hang" and sh["reason"].startswith("splash-timeout"), f"splash hang ({show('splash-hang')})")
        ok(bool(sh.get("kill")) and sh["kill"]["gone_after_s"] is not None, "splash hang: killed by pid, process gone")
        ok(any(hk["name"] == "takeout" and hk["exit"] == 0 for hk in sh.get("hooks", [])) and os.path.exists(mark),
           "splash hang: both pins verified, the take-out hook ran from the runbook block after the kill")
        ok(any(c["ok"] for c in sh.get("checks", [])), "splash hang: the end checks ran after the take-out")
        ok(r["not-responding"]["outcome"] == "hang" and r["not-responding"]["reason"].startswith("not-responding"),
           f"not responding ({show('not-responding')})")
        ok(r["frozen"]["outcome"] == "hang" and r["frozen"]["reason"].startswith("frozen"),
           f"frozen picture ({show('frozen')})")
        ok(r["crash"]["outcome"] == "crash" and "0xC0000005" in r["crash"]["reason"], f"crash ({show('crash')})")
        ho = r["handoff"]
        ok(ho["outcome"] == "reached" and len(ho["processes"]) >= 2 and ho["processes"][0]["exit_code"] == 0
           and any("hand-off" in x for _, x in ho["events"]),
           f"hand-off: the first process exits, the second is followed ({show('handoff')})")
        # the contract's JSON for these runs
        m, s, c = jf.get("menu", {}), jf.get("splash-hang", {}), jf.get("crash", {})
        ok(watch_exit(m.get("outcome"), "menu") == 0 and m.get("alive") is True and m.get("shots", 0) >= 1
           and os.path.isfile(m.get("report") or "") and m.get("phase") == "menu?" and isinstance(m.get("pid"), int),
           "watch JSON, reached: exit 0, alive, shots counted, report.json path, pid")
        ok(watch_exit(s.get("outcome"), "exit") == 1 and s.get("hang_rule") == "splash-timeout" and s.get("killed") is True
           and s.get("alive") is False and len(s.get("hooks", [])) == 1,
           "watch JSON, hang: exit 1, hang_rule, killed, not alive, the take-out listed")
        ok(watch_exit(c.get("outcome"), "exit") == 1 and c.get("exit_code") == 0xC0000005 and c.get("hang_rule") is None,
           "watch JSON, crash: exit 1, the game's exit code 0xC0000005")
        np_rep, _, np_f = cmd_watch(_ns(**{**fast, "exe_names": ["no_such_game_123.exe"], "label": "st-noproc",
                                           "granted": None}), log=lambda s: None)
        ok(np_rep["outcome"] == "no-process" and watch_exit(np_f["outcome"], "exit") == 3,
           f"no process: {np_rep['outcome']} -> exit 3 — {np_rep['reason']}")
        rdir = results["menu"][2]
        ok(rdir and os.path.exists(os.path.join(rdir, "report.md")) and os.path.exists(os.path.join(rdir, "samples.jsonl")),
           "report.md and samples.jsonl written")
        refs_path = os.path.join(tmp, "refs.json")
        if rdir and r["menu"]["shots"]:
            cmd_ref(argparse.Namespace(refs=refs_path, label="menu", run_dir=rdir, shot=r["menu"]["shots"][-1]), {})
        ok(os.path.exists(refs_path) and json.load(open(refs_path))["refs"][0]["label"] == "menu",
           "ref add: a screenshot becomes a reference")
        for n, v in results.items():
            if v[1].get("outcome") == "error" or any(c_["name"].startswith(n) and not c_["ok"] for c_ in checks):
                say(f"--- {n} watch log (last lines)")
                say("\n".join(v[3][-12:]))
        # stand-ins that were left running (the "reached" runs leave the game up, as a real run does)
        ours = {x["pid"] for v in results.values() for x in v[1].get("processes", [])}
        alive = {p for p, _, _ in list_processes()} & ours
        for p in alive:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p)], capture_output=True, creationflags=NO_WINDOW)

        # ---- watch --pid through the CLI, on stand-ins it did not start
        say("watch --pid on stand-ins (off-screen)")

        def stand_in(scenario, life):
            p = subprocess.Popen([sys.executable, me, "_fakegame", scenario, str(life)],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            stand_ins.append(p)
            return p

        late = stand_in("world", 60)            # attached ~15 s later, long past its reads
        quick = stand_in("menu", 12)            # exits by itself (code 0) after 12 s
        fastcli = ["--interval", "0.4", "--splash-timeout", "4", "--boot-timeout", "25", "--load-timeout", "20",
                   "--hung", "2", "--stall", "3", "--settle-secs", "2", "--settle-mb", "1", "--resume-mb", "10",
                   "--boot-min-mb", "20", "--world-min-mb", "60", "--shot-every", "3", "--capture", "printwindow"]
        code, j = cli("watch", "--pid", quick.pid, "--until", "exit", "--kill-on-hang", "--granted", "selftest",
                      "--max-minutes", "1", "--run-dir", os.path.join(tmp, "run_pid_exit"), *fastcli)
        ok(code == 0 and j.get("outcome") == "exited" and j.get("pid") == quick.pid and j.get("exit_code") == 0
           and j.get("killed") is False and j.get("shots", 0) >= 1 and os.path.isfile(j.get("report") or ""),
           f"watch --pid --until exit: the stand-in exits cleanly -> exit 0 ({j.get('outcome')}: {j.get('reason')})",
           cli.err)
        code, j = cli("watch", "--pid", late.pid, "--until", "world", "--run-dir", os.path.join(tmp, "run_pid_late"),
                      *fastcli, "--world-min-mb", "20")
        ok(code == 0 and j.get("outcome") == "reached" and j.get("phase") == "world?" and j.get("alive") is True,
           f"watch --pid on a game already past the world threshold: world? at once, no start-up timeout "
           f"({j.get('outcome')}: {j.get('reason')})", cli.err)
        code, j = cli("watch", "--pid", late.pid, "--until", "exit", "--max-minutes", "0.1",
                      "--run-dir", os.path.join(tmp, "run_pid_timeout"), *fastcli)
        ok(code == 1 and j.get("outcome") == "timeout" and j.get("alive") is True and j.get("killed") is False,
           f"watch --pid --max-minutes: outcome timeout, exit 1, the game left alive ({j.get('outcome')})", cli.err)
        # ---- probe, against a stand-in install folder
        fake_inst = os.path.join(tmp, "fake_install")
        os.makedirs(fake_inst, exist_ok=True)
        with open(os.path.join(fake_inst, "GRB.exe"), "wb") as f:
            f.write(b"MZ")
        code, j = cli("probe", "--install", fake_inst)
        ok(code == 0 and j.get("install") == os.path.abspath(fake_inst) and j.get("build") == {"ok": False, "found": None}
           and isinstance(j.get("running", {}).get("grb"), list) and isinstance(j.get("running", {}).get("atk"), list),
           "probe: exit 0, install, build {ok, found}, running {grb, atk}", cli.err)
        shapes("end-to-end CLI")
        return checks
    finally:
        os.environ.pop("GRBH_MARK", None)
        os.environ.pop("GRBH_PUTIN", None)
        for p in stand_ins:
            if p.poll() is None:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True, creationflags=NO_WINDOW)
        time.sleep(0.5)
        shutil.rmtree(tmp, ignore_errors=True)


# =========================================================================== main

class _ParserExit(Exception):
    def __init__(self, status):
        super().__init__(status)
        self.status = status


class _Parser(argparse.ArgumentParser):
    """argparse that raises instead of exiting, so a usage error still ends in the JSON (exit 2)
    and --help in one too (exit 0). Its text goes to stderr."""

    def error(self, message):
        self.print_usage(sys.stderr)
        raise Usage(f"{self.prog}: {message}")

    def exit(self, status=0, message=None):
        if message:
            say(message, end="")
        raise _ParserExit(status)


def parse(argv):
    ap = _Parser(prog="grb_launch_watch.py",
                 description="Launch or attach to GRB, watch it load, sort the outcome.",
                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--no-windows", action="store_true",
                    help="with --selftest: only the checks that start no windowed process and capture nothing")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("probe")
    p.add_argument("--install")
    w = sub.add_parser("watch")
    w.add_argument("--label")
    w.add_argument("--launch", choices=("none", "steam", "exe"), default="none")
    w.add_argument("--pid", type=int, help="watch exactly this process: no search by name, no hand-off")
    w.add_argument("--granted")
    w.add_argument("--kill-on-hang", action="store_true")
    w.add_argument("--hooks")
    w.add_argument("--takeout-after", choices=("hang", "exit", "never"), default="hang")
    w.add_argument("--check-launch", action="store_true", help="run the hooks file's launch checks even when attaching")
    w.add_argument("--until", choices=("menu", "world", "exit"), default="exit")
    w.add_argument("--refs")
    w.add_argument("--ref-bits", type=int, default=28)
    w.add_argument("--run-root")
    w.add_argument("--run-dir", help="use exactly this folder (created) instead of <run-root>\\<stamp>_<label>")
    w.add_argument("--install")
    w.add_argument("--capture", choices=("auto", "printwindow", "screen"), default="auto")
    w.add_argument("--strict-build", action="store_true")
    w.add_argument("--attach-only-new", action="store_true", help="ignore a GRB already running when the watch starts")
    w.add_argument("--stop-file",
                   help="end the watch (outcome stopped, exit 0, nothing killed) once this file exists")
    w.add_argument("--no-minimap", action="store_true",
                   help="don't use layer 2's HUD-minimap detector as the world signal; the read volume alone decides")
    for name, default in (("splash-timeout", 90.0), ("boot-timeout", 300.0), ("load-timeout", 300.0),
                          ("hung", 60.0), ("stall", 120.0), ("interval", 2.0), ("shot-every", 10.0),
                          ("max-minutes", 30.0), ("settle-secs", 20.0), ("handoff-grace", 45.0),
                          ("launch-timeout", 120.0), ("frozen-change", 0.002)):
        w.add_argument("--" + name, type=float, default=default)
    for name, default in (("settle-mb", 2), ("resume-mb", 50), ("boot-min-mb", 200), ("world-min-mb", 2560),
                          ("world-settle-mb", 25), ("select-min-mb", 1200)):
        w.add_argument("--" + name, type=int, default=default)
    h = sub.add_parser("hook")
    h.add_argument("action", choices=("show", "pin", "run"))
    h.add_argument("hooks")
    h.add_argument("name", choices=HOOK_NAMES)
    h.add_argument("--granted", help="run: who said yes, when")
    h.add_argument("--run-dir", help="run: use exactly this folder (created) for the script and its log")
    h.add_argument("--run-root")
    h.add_argument("--install")
    c = sub.add_parser("check")
    c.add_argument("hooks")
    c.add_argument("stage", choices=CHECK_STAGES)
    c.add_argument("--run-dir", help="write the check log into this folder (created)")
    c.add_argument("--install")
    r = sub.add_parser("ref")
    r.add_argument("action", choices=("add",))
    r.add_argument("refs")
    r.add_argument("label")
    r.add_argument("run_dir")
    r.add_argument("shot")
    fg = sub.add_parser("_fakegame")
    fg.add_argument("scenario")
    fg.add_argument("life", nargs="?")
    return ap.parse_args(argv)


def command_name(a):
    if a.selftest:
        return "selftest"
    if a.cmd in ("hook", "ref"):
        return f"{a.cmd} {a.action}"
    return a.cmd or ""


def _guess_cmd(argv):
    """The command named on a command line that may not parse (for the JSON of a usage error)."""
    if "--selftest" in argv:
        return "selftest"
    pos = [x for x in argv if not x.startswith("-")]
    if not pos:
        return ""
    if pos[0] in ("hook", "ref") and len(pos) > 1:
        return f"{pos[0]} {pos[1]}"
    return pos[0]


COMMANDS = {"probe": cmd_probe, "watch": cli_watch, "hook show": cmd_hook, "hook pin": cmd_hook,
            "hook run": cmd_hook, "check": cmd_check, "ref add": cmd_ref, "selftest": cli_selftest}
_CAPPED = []


def run_cli(argv):
    """(exit code, JSON object) for one command line. Prints nothing on stdout: every human line
    goes to stderr. main() prints the object."""
    out = {"tool": TOOL, "cmd": _guess_cmd(argv), "contract": CONTRACT, "ok": False, "error": None,
           "pid": None, "run_dir": None, "granted": None}
    code = EXIT_INTERNAL
    with contextlib.redirect_stdout(sys.stderr):
        try:
            a = parse(argv)
            out["cmd"] = command_name(a)
            out["granted"] = getattr(a, "granted", None)
            if a.no_windows and not a.selftest:
                raise Usage("--no-windows goes with --selftest")
            fn = COMMANDS.get(out["cmd"])
            if fn is None:
                say(__doc__)
                raise Usage("no command given: probe, watch, hook, check, ref add, or --selftest")
            if not IS_WIN and out["cmd"] not in ("selftest", "hook show", "hook pin"):
                raise Usage("this tool drives Windows processes and windows; it runs on Windows only")
            if not _CAPPED:
                _CAPPED.append(memory_cap(1536))
            code = fn(a, out)
        except _ParserExit as e:
            code = EXIT_OK if not e.status else EXIT_USAGE
            if code == EXIT_OK:
                out["cmd"] = "help"
        except ToolExit as e:
            code = e.code
            out.update(e.fields)
            out["error"] = one_line(e)
        except KeyboardInterrupt:
            code = EXIT_INTERNAL
            out["error"] = "interrupted"
        except (Exception, SystemExit) as e:      # noqa: BLE001 — the JSON must still be printed
            traceback.print_exc(file=sys.stderr)
            code = EXIT_INTERNAL
            out["error"] = one_line(f"internal error: {type(e).__name__}: {e}")
    out["ok"] = code == EXIT_OK
    if out["ok"]:
        out["error"] = None
    elif not out["error"]:
        out["error"] = f"exit {code}"
    return code, out


def emit(obj):
    """The one JSON object on stdout, last, ASCII-escaped (valid UTF-8 whatever reads it)."""
    sys.stdout.write(json.dumps(obj, ensure_ascii=True, default=str) + "\n")
    sys.stdout.flush()


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(argv) >= 2 and argv[1] == "_fakegame":
        fake_game(argv[2], float(argv[3]) if len(argv) > 3 else 60.0)
        return 0
    code, out = run_cli(argv[1:])
    emit(out)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
