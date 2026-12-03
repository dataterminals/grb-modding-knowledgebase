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
  starting -> splash -> boot -> menu? -> loading -> world?
  "menu?" and "world?" mean "settled at the read volume where the menu / the world sat on
  SylDesk in 2026-10": I/O alone can't tell the menu from the 34 % boot stall (568 MB vs 611 MB).
  Give --refs (labelled screenshots from an earlier run, see `ref add`) and the "?" goes away.

HANG RULES (each one is a reason in the report; only --kill-on-hang acts on them)
  splash-timeout   no engine window N s after the process started (vanilla: ~8 s)
  not-responding   a game window has been hung (IsHungAppWindow) for N s
  frozen           the picture has not changed and nothing was read for N s (not while minimized)
  stall-on-ref     settled on a screen that matches a "loading" reference for N s
  boot-timeout     never settled N s after the process started
  load-timeout     reads resumed after the menu (a save load) and never settled within N s

USAGE
  python grb_launch_watch.py --selftest
  python grb_launch_watch.py probe [--install DIR]
  python grb_launch_watch.py watch --label S1a [--launch none|steam|exe] [--granted TEXT]
        [--kill-on-hang] [--hooks tools/harness/lane2a.hooks.json] [--takeout-after hang|exit|never]
        [--until menu|world|exit] [--refs refs.json] [--run-root DIR] [--install DIR]
        [--splash-timeout 90] [--boot-timeout 300] [--load-timeout 300] [--hung 60] [--stall 120]
        [--interval 2] [--shot-every 10] [--max-minutes 30]
  python grb_launch_watch.py hook show HOOKS.json [NAME]   # extract, check the pin, print; runs nothing
  python grb_launch_watch.py hook pin  HOOKS.json [NAME]   # print the hash to pin after reviewing
  python grb_launch_watch.py check HOOKS.json PHASE        # run one set of checks (read-only)
  python grb_launch_watch.py ref add REFS.json LABEL RUN_DIR SHOT_NAME

  --launch none (the default) attaches: the maintainer clicks Play, the watcher picks GRB up.
  --launch steam opens steam://rungameid/2231380 (Steam may show its DX11/Vulkan picker first).
  --launch exe starts GRB.exe directly (what it does then is inferred: see meta/test-harness.md).
  A watch that launches, kills or runs a hook refuses without --granted "<who said yes, when>".
  A long watch outlives a 10-minute tool call: run it in the background and read report.md.

SAFETY
  - Run folders go to %LOCALAPPDATA%\\grb_harness\\runs\\ by default and are refused inside the
    install or the repo. Reports write C:\\Users\\<user> for the profile path.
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
import ctypes
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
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
              "loading": 5, "loading-settled?": 5, "world?": 6, "world": 6}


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


def runbook_path(spec):
    """A runbook path; `<repo>` stands for this repo's root (for runbooks kept in meta/)."""
    return os.path.normpath(spec["runbook"].replace("<repo>", REPO))


def build_hook_script(spec):
    """The script a hook runs: the prelude (variables) + the runbook block, both extracted from
    the runbook at run time. Returns (script_text, source_note)."""
    text = open(runbook_path(spec), encoding="utf-8-sig", errors="strict").read()
    parts, notes = [], []
    pre = spec.get("prelude")
    if pre:
        blk = extract_blocks(text, pre["heading"])[pre.get("block", 0)]
        if pre.get("assignments_only"):
            blk = "\n".join(l for l in blk.split("\n") if ASSIGN_RE.match(l))
        parts.append(blk)
        notes.append(f"prelude: {pre['heading']!r} block {pre.get('block', 0)}"
                     + (" (assignments only)" if pre.get("assignments_only") else ""))
    blk = extract_blocks(text, spec["heading"])[spec.get("block", 0)]
    parts.append(blk)
    notes.append(f"body: {spec['heading']!r} block {spec.get('block', 0)}")
    script = "\n".join(p.strip("\n") for p in parts) + "\n"
    return script, "; ".join(notes)


def hook_sha(script):
    return hashlib.sha256(script.replace("\r\n", "\n").encode("utf-8")).hexdigest().upper()


def load_hooks(path):
    spec = json.load(open(path, encoding="utf-8"))
    spec["_path"] = os.path.abspath(path)
    return spec


def resolve_cwd(c):
    if not c or c == "<repo>":
        return REPO
    return c


def verify_hook(spec, name):
    """(script, note) if the runbook block still hashes to its pin; raises otherwise."""
    h = spec["hooks"][name]
    script, note = build_hook_script(h)
    got = hook_sha(script)
    want = (h.get("sha256") or "").upper()
    if not want:
        raise ValueError(f"hook {name!r} has no pin; review it with `hook show` and pin it with `hook pin`")
    if got != want:
        raise ValueError(f"hook {name!r}: the runbook block changed since it was pinned "
                         f"(pinned {want[:12]}…, now {got[:12]}…). Re-review and re-pin before any run.")
    return script, note


def run_hook(spec, name, run_dir, log=print):
    script, note = verify_hook(spec, name)
    h = spec["hooks"][name]
    ps1 = os.path.join(run_dir, f"hook_{name}.ps1")
    with open(ps1, "w", encoding="utf-8-sig", newline="\r\n") as f:
        f.write(script)
    out = os.path.join(run_dir, f"hook_{name}.log")
    log(f"[{now_iso()}] hook {name}: {note}; running {os.path.basename(ps1)} in {scrub(resolve_cwd(h.get('cwd')))}")
    t0 = time.time()
    with open(out, "w", encoding="utf-8") as fo:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-File", ps1], cwd=resolve_cwd(h.get("cwd")), stdout=fo, stderr=subprocess.STDOUT,
                           timeout=h.get("timeout", 900))
    return {"name": name, "exit": p.returncode, "seconds": round(time.time() - t0, 1),
            "log": out, "note": note, "sha256": hook_sha(script)}


def run_checks(spec, phase, run_dir=None, log=print):
    """Run the hooks file's checks for `phase` ('launch' or 'end'). Read-only: SHA-256 of a file,
    forge_inspect.py --folder (exit 0 = IN SYNC), or a command and its exit code."""
    results = []
    for c in spec.get("checks", {}).get(phase, []):
        kind, ok, detail = c["kind"], False, ""
        try:
            if kind == "sha256":
                got = sha256_file(c["path"])
                ok = got == c["expect"].upper()
                detail = f"{os.path.basename(c['path'])} {got[:8]}…{got[-4:]} (want {c['expect'][:8]}…)"
            elif kind == "sync":
                p = subprocess.run([sys.executable, os.path.join(HERE, "forge_inspect.py"), c["forge"],
                                    "--folder", c["folder"]], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", cwd=REPO, timeout=1800)
                ok = p.returncode == 0
                last = [l for l in p.stdout.splitlines() if "SYNC" in l or "entries" in l]
                detail = f"{os.path.basename(c['forge'])}: " + " | ".join(x.strip() for x in last[-2:])
            elif kind == "cmd":
                p = subprocess.run(c["argv"], capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", cwd=resolve_cwd(c.get("cwd")), timeout=c.get("timeout", 1800))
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
    def __init__(self, a, log=print):
        self.a, self.log = a, log
        self.procs = {}                 # pid -> Proc
        self.target = None
        self.target_since = None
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
        self.last_shot_t = -1e9
        self.ended = None               # (outcome, reason)
        self.refs = json.load(open(a.refs, encoding="utf-8"))["refs"] if a.refs else []
        self.last_ref = (None, None)
        self.last_frame = None
        self.crash_reporter_seen = False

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
                for pid, ppid, exe in plist:
                    if exe.lower() in names and pid not in self.procs and (allowed is None or pid in allowed):
                        if a.attach_only_new and pid in a.preexisting:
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
                        if self.target is not None:
                            self.event(t, f"hand-off: now following pid {tgt.pid}")
                        else:
                            self.event(t, f"following pid {tgt.pid}")
                        self.target, self.target_since = tgt, now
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
                if self.phase in ("starting", "splash") and has_splash and not has_engine:
                    self.set_phase(t, "splash")
                if has_engine and PHASE_RANK.get(self.phase, 0) < PHASE_RANK["boot"]:
                    self.set_phase(t, "boot", f"engine window after {age:.1f} s")
                if self.phase == "boot" and read_total >= a.boot_min_read and prog is not None and prog < a.settle_bytes:
                    self.settle_read = read_total
                    self.set_phase(t, "menu?", f"reads settled at {mb(read_total)} MB")
                elif self.phase in ("menu?", "menu") and self.settle_read is not None \
                        and read_total - self.settle_read > a.resume_bytes:
                    self.loading_since = now
                    self.set_phase(t, "loading", f"reads resumed past {mb(self.settle_read)} MB")
                elif self.phase == "loading" and prog is not None and prog < a.settle_bytes \
                        and now - self.loading_since >= a.settle_secs:
                    self.settle_read = read_total
                    if read_total >= a.world_min_read:
                        self.set_phase(t, "world?", f"reads settled at {mb(read_total)} MB")
                    else:
                        self.set_phase(t, "loading-settled?", f"settled at {mb(read_total)} MB, under the world threshold")
                # ---- picture
                change, stats, frame, cap_state = None, None, None, None
                if mw and not mw["iconic"] and not hung:
                    frame, cap_state = self.grab(mw["hwnd"])
                    if frame:
                        stats = frame_stats(*frame)
                        change = change_fraction(self.prev_samples, stats["samples"])
                        if self.prev_samples is None or (change is not None and change > a.frozen_change):
                            self.last_change_t = now
                        self.prev_samples = stats["samples"]
                        self.last_frame = (frame, stats)
                        if self.refs and self.phase in ("menu?", "menu", "world?", "world", "loading-settled?"):
                            self.last_ref = match_ref(self.refs, stats["dhash"], a.ref_bits)
                            lab = self.last_ref[0]
                            if lab in ("menu", "world") and self.phase != lab:
                                self.set_phase(t, lab, f"matches reference '{lab}' at {self.last_ref[1]} bits")
                # ---- hang rules
                reason = None
                if self.hung_since and now - self.hung_since >= a.hung:
                    reason = ("not-responding", f"window not responding for {now - self.hung_since:.0f} s")
                elif self.phase in ("starting", "splash") and age > a.splash_timeout:
                    reason = ("splash-timeout", f"no engine window {age:.0f} s after the process started "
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
                elif PHASE_RANK.get(self.phase, 0) <= PHASE_RANK["boot"] and age > a.boot_timeout:
                    reason = ("boot-timeout", f"not settled {age:.0f} s after the process started "
                              f"(read {mb(read_total)} MB)")
                elif self.phase == "loading" and now - self.loading_since > a.load_timeout:
                    reason = ("load-timeout", f"loading for {now - self.loading_since:.0f} s (read {mb(read_total)} MB)")
                # ---- record
                rec = {"t": round(t, 1), "pid": tp.pid, "phase": self.phase, "cpu": cpu,
                       "ws_mb": mb(m["ws"]), "read_mb": mb(m["read"]), "write_mb": mb(m["write"]),
                       "hung": hung, "windows": classes,
                       "title": mw["title"] if mw else None, "size": [mw["w"], mw["h"]] if mw else None,
                       "iconic": mw["iconic"] if mw else None,
                       "change": None if change is None else round(change, 4),
                       "luma": stats["luma"] if stats else None, "capture": cap_state}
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
                    self.ended = ("hang",) + (f"{reason[0]}: {reason[1]}",)
                    self.hang_kind = reason[0]
                    break
                if a.until == "menu" and PHASE_RANK.get(self.phase, 0) >= 4:
                    self.ended = ("reached", f"phase {self.phase}; --until menu")
                    break
                if a.until == "world" and PHASE_RANK.get(self.phase, 0) >= 6:
                    self.ended = ("reached", f"phase {self.phase}; --until world")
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

def kill_command(exe, pid):
    """The game is killed by image name, as the KB's runbooks do; anything else only by PID."""
    if exe and exe.lower() in {n.lower() for n in GAME_NAMES}:
        return ["taskkill", "/F", "/T", "/IM", exe]
    return ["taskkill", "/F", "/T", "/PID", str(pid)]


def kill_and_wait(watch, log, timeout=30):
    tp = watch.target
    cmd = kill_command(tp.exe if tp else None, tp.pid if tp else 0)
    log(f"[{now_iso()}] kill: {' '.join(cmd)}")
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    t0 = time.time()
    names = {n.lower() for n in watch.a.exe_names}
    while time.time() - t0 < timeout:
        alive = [pid for pid, _, e in list_processes() if e.lower() in names and pid in watch.procs]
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
           "outcome": out, "reason": kind, "furthest_phase": furthest, "bucket": bucket,
           "phase_at_s": w.phase_at, "events": w.events, "last_sample": last,
           "processes": [{"pid": p.pid, "exe": p.exe, "exit_code": p.exit_code,
                          "lived_s": None if not p.exited_at else round(p.exited_at - (p.created or p.first_seen), 1)}
                         for p in w.procs.values()],
           "evidence": [{"what": e[0], "file": scrub(e[1]), "size": e[2]} for e in ev],
           "shots": [s["name"] for s in w.shots], "capture_method": w.capture_method,
           "thresholds": {k: getattr(a, k) for k in ("interval", "splash_timeout", "boot_timeout", "load_timeout",
                                                    "hung", "stall", "settle_secs", "settle_bytes", "resume_bytes",
                                                    "boot_min_read", "world_min_read", "frozen_change", "max_seconds")},
           "argv": scrub(" ".join(sys.argv))}
    rep.update(extra)
    with open(os.path.join(run_dir, "report.json"), "w", encoding="utf-8") as f:
        f.write(scrub(json.dumps(rep, indent=1)))
    L = [f"# GRB launch watch — {a.label}", "",
         f"**OUTCOME: {out}** — {kind}", "",
         f"- furthest phase: **{furthest}** (bucket: {bucket})",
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
    return os.path.join(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir(), "grb_harness", "runs")


def guard_run_dir(path, install):
    if install and is_under(path, install):
        raise SystemExit(f"refused: the run folder {scrub(path)} is inside the GRB install")
    if is_under(path, REPO):
        raise SystemExit(f"refused: the run folder {scrub(path)} is inside the repo (screenshots don't belong there)")


def cmd_watch(a, log=print):
    install = a.install or find_install()
    a.ubisoft_dir = a.ubisoft_dir if hasattr(a, "ubisoft_dir") else ubisoft_dir()
    if getattr(a, "evidence", None) is None:          # the selftest passes [] to stay off the real logs
        a.evidence = evidence_paths(install, a.ubisoft_dir)
    a.max_seconds = getattr(a, "max_seconds", None) or a.max_minutes * 60
    acts = a.launch != "none" or a.kill_on_hang or a.hooks
    if acts and not a.granted:
        raise SystemExit("refused: launching, killing or running a hook needs --granted \"<who said yes, when>\" "
                         "(the hub's window and the maintainer's yes)")
    stamp = time.strftime("%Y-%m-%d_%H%M%S")
    run_dir = os.path.join(a.run_root or default_run_root(), f"{stamp}_{re.sub(r'[^A-Za-z0-9_.-]+', '-', a.label)}")
    guard_run_dir(run_dir, install)
    os.makedirs(run_dir, exist_ok=True)
    notes = []
    extra = {"hooks": [], "checks": [], "notes": notes}
    flog = open(os.path.join(run_dir, "watch.log"), "w", encoding="utf-8")

    def log2(s):
        log(s)
        flog.write(scrub(s) + "\n")
        flog.flush()

    log2(f"[{now_iso()}] run folder {scrub(run_dir)}")
    spec = load_hooks(a.hooks) if a.hooks else None
    # ---- pre-flight: everything that must hold before a launch
    if spec and "takeout" in spec.get("hooks", {}):
        verify_hook(spec, "takeout")      # raises if the runbook block drifted: never launch without an undo
        log2(f"[{now_iso()}] take-out hook verified against its pin")
    if a.launch in ("steam", "exe") or a.check_launch:
        busy = [e for _, _, e in list_processes() if e.lower() in ("anviltoolkit.exe",)]
        if busy:
            raise SystemExit("refused: AnvilToolkit.exe is running (a forge may be mid-repack)")
    if a.launch in ("steam", "exe"):
        running = game_running(a.exe_names)
        if running:
            raise SystemExit(f"refused: GRB is already running (pid {running}); use --launch none to attach")
        if install and a.exe_names == list(GAME_NAMES):
            bs = build_string(install)
            if not bs or not bs.encode().startswith(BUILD_PREFIX):
                msg = f"GRB.exe's build string is not the known one at 0x{BUILD_OFFSET:X} ({bs!r}): Steam may have updated the game"
                if a.strict_build:
                    raise SystemExit("refused: " + msg)
                notes.append(msg)
                log2(f"[{now_iso()}] WARNING {msg}")
    if spec and (a.check_launch or a.launch in ("steam", "exe")):
        res = run_checks(spec, "launch", run_dir, log2)
        extra["checks"] += res
        if not all(r["ok"] for r in res):
            raise SystemExit("refused: a launch check failed (see above); the install is not in the state this test expects")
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
            raise SystemExit(f"refused: GRB.exe could not be started outside this process's job ({e}); "
                             f"a game inside it would inherit the memory cap. Use --launch steam.")
    elif a.launch == "cmd":                     # selftest only: start a stand-in (small; no breakaway needed)
        p = subprocess.Popen(a.launch_cmd)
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
    flog.close()
    log(f"report: {scrub(os.path.join(run_dir, 'report.md'))}")
    return rep, run_dir


def cmd_probe(a):
    install = a.install or find_install()
    ubi = ubisoft_dir()
    print(f"install          {install or 'NOT FOUND'}")
    if install:
        for n in GAME_NAMES:
            p = os.path.join(install, n)
            if os.path.exists(p):
                st = os.stat(p)
                print(f"  {n:<16} {st.st_size:,} B, modified {time.strftime('%Y-%m-%d %H:%M', time.localtime(st.st_mtime))}")
        bs = build_string(install)
        print(f"  build string   {bs[:60] + '…' if bs else 'NOT at the known offset: the exe changed since 2026-10-08'}")
        has_rs = os.path.exists(os.path.join(install, "dxgi.dll")) and os.path.exists(os.path.join(install, "ReShade.ini"))
        if has_rs:
            ini = read_ini(os.path.join(install, "ReShade.ini"))
            print(f"  ReShade        present (dxgi.dll); screenshot key {ini.get('KeyScreenshot', '?')}, "
                  f"saves to {ini.get('SavePath', '?')} (relative = the install folder; never press it)")
        sd = steam_dir()
        man = os.path.join(os.path.dirname(os.path.dirname(install)), f"appmanifest_{STEAM_APPID}.acf")
        if os.path.exists(man):
            t = open(man, encoding="utf-8", errors="replace").read()
            g = {k: (re.search(rf'"{k}"\s+"([^"]*)"', t) or [None, None])[1]
                 for k in ("buildid", "StateFlags", "LastUpdated", "AutoUpdateBehavior")}
            lu = time.strftime("%Y-%m-%d %H:%M", time.localtime(int(g["LastUpdated"]))) if g["LastUpdated"] else "?"
            print(f"  steam manifest buildid {g['buildid']}, StateFlags {g['StateFlags']} (4 = installed, no update pending), "
                  f"last updated {lu}, AutoUpdateBehavior {g['AutoUpdateBehavior']}")
        print(f"  steam          {scrub(sd) if sd else 'not found'}")
    ud = grb_user_dir()
    ini = read_ini(os.path.join(ud, "GRB.ini"))
    print(f"settings         {scrub(ud)}")
    if ini:
        print(f"  GRB.ini        WindowMode={ini.get('WindowMode')} {ini.get('DisplayWidth')}x{ini.get('DisplayHeight')}, "
              f"BackgroundFpsLimit={ini.get('BackgroundFpsLimit')}  (0 = windowed, as the last launch's swap chain showed)")
    print(f"ubisoft connect  {scrub(ubi) if ubi else 'not found'}")
    procs = list_processes()
    for n in ("steam.exe", "UbisoftConnect.exe", "UbisoftGameLauncher.exe", "UbisoftGameLauncher64.exe",
              "AnvilToolkit.exe", "UplayCrashReporter.exe") + GAME_NAMES:
        pids = [p for p, _, e in procs if e.lower() == n.lower()]
        print(f"  running  {n:<26} {pids if pids else '-'}")
    for pid in [p for p, _, e in procs if e.lower() in {x.lower() for x in GAME_NAMES}]:
        pr = Proc(pid, "")
        m = pr.metrics()
        print(f"  GRB pid {pid}: read {mb(m['read'])} MB, ws {mb(m['ws'])} MB, cpu {m['cpu_s']} s")
        for wd in windows_of([pid]):
            print(f"    window {wd['cls']!r} {wd['title']!r} {wd['w']}x{wd['h']} visible={wd['visible']} "
                  f"iconic={wd['iconic']} hung={is_hung(wd['hwnd'])}")
        pr.close()
    print("evidence files (what a run compares before/after):")
    for f, (size, mt) in sorted(evidence_snapshot(evidence_paths(install, ubi)).items()):
        print(f"  {time.strftime('%Y-%m-%d %H:%M', time.localtime(mt))} {size:>10,} B  {scrub(f)}")


def cmd_hook(a):
    spec = load_hooks(a.hooks)
    names = [a.name] if a.name else list(spec.get("hooks", {}))
    for n in names:
        h = spec["hooks"][n]
        script, note = build_hook_script(h)
        got = hook_sha(script)
        pin = (h.get("sha256") or "").upper()
        if a.action == "show":
            print(f"=== hook {n}: {note}\n    runbook {scrub(runbook_path(h))}\n    cwd {scrub(resolve_cwd(h.get('cwd')))}")
            print("--- script (what would run) ---")
            print(script, end="")
            print("--- end ---")
            print(f"sha256 now    {got}\npinned        {pin or '(none)'}\n"
                  f"{'MATCHES the pin' if got == pin else 'DOES NOT match the pin: review before re-pinning'}")
        else:
            print(f"{n}: {got}")


def cmd_check(a):
    spec = load_hooks(a.hooks)
    res = run_checks(spec, a.phase)
    sys.exit(0 if res and all(r["ok"] for r in res) else 1)


def cmd_ref(a):
    shots = [json.loads(l) for l in open(os.path.join(a.run_dir, "shots.jsonl"), encoding="utf-8")]
    s = next((x for x in shots if x["name"] == a.shot), None)
    if not s:
        raise SystemExit(f"no shot {a.shot!r} in {a.run_dir}")
    data = json.load(open(a.refs, encoding="utf-8")) if os.path.exists(a.refs) else {"refs": []}
    data["refs"].append({"label": a.label, "dhash": s["dhash"], "thumb": s["thumb"],
                         "from": f"{os.path.basename(os.path.normpath(a.run_dir))}/{a.shot}", "size": [s["w"], s["h"]]})
    with open(a.refs, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    print(scrub(f"added reference {a.label!r} ({len(data['refs'])} in {a.refs})"))


# =========================================================================== the stand-in game (selftest)

FAKE_SLOTS = ("menu", "world", "splash-hang", "not-responding", "frozen", "crash", "handoff")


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
    state = {"n": 0}

    def wndproc(hwnd, msg, wp, lp):
        if msg == 0x000F:                                   # WM_PAINT
            ps = PAINTSTRUCT()
            hdc = u32.BeginPaint(hwnd, ctypes.byref(ps))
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
            u32.EndPaint(hwnd, ctypes.byref(ps))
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

    def make(cls, x):
        # a small topmost popup in the corner that never takes focus (NOACTIVATE | TOOLWINDOW | TOPMOST)
        h = u32.CreateWindowExW(0x08000000 | 0x00000080 | 0x00000008, cls, "GRB harness selftest", 0x80000000,
                                x, 0, 160, 90, None, None, hinst, None)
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
        x = 20 + FAKE_SLOTS.index(scenario) * 170 if scenario in FAKE_SLOTS else 20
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
                takeout_after="hang", until="exit", refs=None, run_root=None, install=None,
                splash_timeout=90.0, boot_timeout=300.0, load_timeout=300.0, hung=60.0, stall=120.0,
                interval=2.0, shot_every=10.0, max_minutes=30.0, max_seconds=None, settle_secs=20.0,
                settle_bytes=2 << 20, resume_bytes=50 << 20, boot_min_read=200 << 20,
                world_min_read=1536 << 20, frozen_change=0.002, ref_bits=28, handoff_grace=45.0,
                launch_timeout=120.0, exe_names=list(GAME_NAMES), descendants_of=None, capture="auto",
                attach_only_new=False, strict_build=False, check_launch=False, launch_cmd=None,
                ubisoft_dir=None, evidence=[])
    base.update(kw)
    return argparse.Namespace(**base)


def selftest():
    fails = []

    def ok(cond, what):
        print(f"  {'ok  ' if cond else 'FAIL'} {what}")
        if not cond:
            fails.append(what)

    tmp = tempfile.mkdtemp(prefix="grb_harness_selftest_")
    try:
        print("unit checks")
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
           kill_command("python.exe", 5) == ["taskkill", "/F", "/T", "/PID", "5"],
           "the game is killed by image name; anything else only by pid")
        try:
            guard_run_dir(os.path.join(tmp, "inst", "runs", "x"), os.path.join(tmp, "inst"))
            ok(False, "a run folder inside the install is refused")
        except SystemExit:
            ok(True, "a run folder inside the install is refused")
        try:
            guard_run_dir(os.path.join(REPO, "runs"), None)
            ok(False, "a run folder inside the repo is refused")
        except SystemExit:
            ok(True, "a run folder inside the repo is refused")
        prof = os.environ.get("USERPROFILE", "")
        ok(not prof or "<user>" in scrub(prof + r"\AppData\Local\Temp"), "reports write C:\\Users\\<user>")
        ok(_ns(launch="steam", granted=None, label="x") is not None, "namespace builds")
        try:
            cmd_watch(_ns(launch="steam", granted=None), log=lambda s: None)
            ok(False, "a launch without --granted is refused")
        except SystemExit as e:
            ok("--granted" in str(e), "a launch without --granted is refused")

        if not IS_WIN:
            print("end-to-end scenarios need Windows; skipped")
            return fails
        # ---- end to end, against a stand-in process
        print("end-to-end (stand-in windows flash in the top-left corner for ~20 s; they never take focus)")
        fast = dict(interval=0.4, splash_timeout=4.0, boot_timeout=25.0, load_timeout=20.0, hung=2.0, stall=3.0,
                    settle_secs=2.0, settle_bytes=1 << 20, resume_bytes=10 << 20, boot_min_read=20 << 20,
                    world_min_read=60 << 20, shot_every=3.0, max_seconds=30.0, handoff_grace=4.0,
                    launch_timeout=6.0, exe_names=[own_image()], run_root=tmp)
        me = os.path.abspath(__file__)

        def scen(name, **kw):
            args = _ns(**{**fast, **kw})
            args.launch = "cmd"
            args.launch_cmd = [sys.executable, me, "_fakegame", name, "40"]
            args.label = f"st-{name}"
            out = []
            rep, rd = cmd_watch(args, log=lambda s: out.append(s))
            return name, rep, rd, out

        os.environ["GRBH_MARK"] = mark
        jobs = [("menu", dict(until="menu")), ("world", dict(until="world")),
                ("splash-hang", dict(kill_on_hang=True, hooks=hooks_json)),
                ("not-responding", dict(kill_on_hang=True)), ("frozen", dict(kill_on_hang=True)),
                ("crash", dict()), ("handoff", dict(until="menu"))]
        results = {}
        threads = []

        def runner(n, kw):
            try:
                results[n] = scen(n, **kw)
            except BaseException as e:      # noqa: BLE001 — a selftest reports, it doesn't die
                results[n] = (n, {"outcome": "error", "reason": repr(e)}, None, [])

        for n, kw in jobs:
            th = threading.Thread(target=runner, args=(n, kw))
            th.start()
            threads.append(th)
            time.sleep(0.3)
        for th in threads:
            th.join(90)
        r = {n: {"shots": [], "processes": [], "events": [], **v[1]} for n, v in results.items()}

        def show(n):
            v = r.get(n, {})
            return f"{v.get('outcome')} / {v.get('furthest_phase')} — {v.get('reason')}"

        ok(r["menu"]["outcome"] == "reached" and r["menu"]["furthest_phase"] == "menu?",
           f"menu: splash -> boot -> menu? ({show('menu')})")
        ok(r["menu"].get("phase_at_s", {}).get("splash") is not None, "menu: the splash window was seen first")
        ok(len(r["menu"]["shots"]) >= 1 and r["menu"]["capture_method"] in ("printwindow", "screen"),
           f"menu: screenshots written ({len(r['menu']['shots'])}, via {r['menu']['capture_method']})")
        ok(r["world"]["outcome"] == "reached" and r["world"]["furthest_phase"] == "world?",
           f"world: menu? -> loading -> world? ({show('world')})")
        sh = r["splash-hang"]
        ok(sh["outcome"] == "hang" and sh["reason"].startswith("splash-timeout"), f"splash hang ({show('splash-hang')})")
        ok(bool(sh.get("kill")) and sh["kill"]["gone_after_s"] is not None, "splash hang: killed by pid, process gone")
        ok(any(hk["name"] == "takeout" and hk["exit"] == 0 for hk in sh.get("hooks", [])) and os.path.exists(mark),
           "splash hang: the take-out hook ran from the runbook block after the kill")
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
        np_rep, _ = cmd_watch(_ns(**{**fast, "exe_names": ["no_such_game_123.exe"], "label": "st-noproc",
                                     "granted": None}), log=lambda s: None)
        ok(np_rep["outcome"] == "no-process", f"no process: {np_rep['outcome']} — {np_rep['reason']}")
        rdir = results["menu"][2]
        ok(os.path.exists(os.path.join(rdir, "report.md")) and os.path.exists(os.path.join(rdir, "samples.jsonl")),
           "report.md and samples.jsonl written")
        refs_path = os.path.join(tmp, "refs.json")
        cmd_ref(argparse.Namespace(refs=refs_path, label="menu", run_dir=rdir, shot=r["menu"]["shots"][-1]))
        ok(json.load(open(refs_path))["refs"][0]["label"] == "menu", "ref add: a screenshot becomes a reference")
        for n, v in results.items():
            if v[1].get("outcome") == "error" or any(f.startswith(n) for f in fails):
                print(f"--- {n} watch log (last lines)")
                print("\n".join(v[3][-12:]))
        # stand-ins that were left running (the "reached" runs leave the game up, as a real run does)
        ours = {x["pid"] for v in results.values() for x in v[1].get("processes", [])}
        alive = {p for p, _, _ in list_processes()} & ours
        for p in alive:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p)], capture_output=True)
        return fails
    finally:
        os.environ.pop("GRBH_MARK", None)
        time.sleep(0.5)
        shutil.rmtree(tmp, ignore_errors=True)


# =========================================================================== main

def parse(argv):
    ap = argparse.ArgumentParser(description="Launch or attach to GRB, watch it load, sort the outcome.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("probe")
    p.add_argument("--install")
    w = sub.add_parser("watch")
    w.add_argument("--label", required=True)
    w.add_argument("--launch", choices=("none", "steam", "exe"), default="none")
    w.add_argument("--granted")
    w.add_argument("--kill-on-hang", action="store_true")
    w.add_argument("--hooks")
    w.add_argument("--takeout-after", choices=("hang", "exit", "never"), default="hang")
    w.add_argument("--check-launch", action="store_true", help="run the hooks file's launch checks even when attaching")
    w.add_argument("--until", choices=("menu", "world", "exit"), default="exit")
    w.add_argument("--refs")
    w.add_argument("--ref-bits", type=int, default=28)
    w.add_argument("--run-root")
    w.add_argument("--install")
    w.add_argument("--capture", choices=("auto", "printwindow", "screen"), default="auto")
    w.add_argument("--strict-build", action="store_true")
    w.add_argument("--attach-only-new", action="store_true", help="ignore a GRB already running when the watch starts")
    for name, default in (("splash-timeout", 90.0), ("boot-timeout", 300.0), ("load-timeout", 300.0),
                          ("hung", 60.0), ("stall", 120.0), ("interval", 2.0), ("shot-every", 10.0),
                          ("max-minutes", 30.0), ("settle-secs", 20.0), ("handoff-grace", 45.0),
                          ("launch-timeout", 120.0), ("frozen-change", 0.002)):
        w.add_argument("--" + name, type=float, default=default)
    for name, default in (("settle-mb", 2), ("resume-mb", 50), ("boot-min-mb", 200), ("world-min-mb", 1536)):
        w.add_argument("--" + name, type=int, default=default)
    h = sub.add_parser("hook")
    h.add_argument("action", choices=("show", "pin"))
    h.add_argument("hooks")
    h.add_argument("name", nargs="?")
    c = sub.add_parser("check")
    c.add_argument("hooks")
    c.add_argument("phase", choices=("launch", "end"))
    r = sub.add_parser("ref")
    r.add_argument("action", choices=("add",))
    r.add_argument("refs")
    r.add_argument("label")
    r.add_argument("run_dir")
    r.add_argument("shot")
    sub.add_parser("_fakegame").add_argument("scenario")
    return ap.parse_known_args(argv)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(argv) >= 2 and argv[1] == "_fakegame":
        fake_game(argv[2], float(argv[3]) if len(argv) > 3 else 60.0)
        return 0
    a, _ = parse(argv[1:])
    memory_cap(1536)
    if a.selftest:
        fails = selftest()
        print(f"\nselftest: {'PASS' if not fails else 'FAIL'} ({len(fails)} failed)")
        return 0 if not fails else 1
    if not IS_WIN:
        raise SystemExit("this tool drives Windows processes and windows; it runs on Windows only")
    if a.cmd == "probe":
        cmd_probe(a)
    elif a.cmd == "watch":
        a.settle_bytes, a.resume_bytes = a.settle_mb << 20, a.resume_mb << 20
        a.boot_min_read, a.world_min_read = a.boot_min_mb << 20, a.world_min_mb << 20
        a.exe_names, a.descendants_of, a.launch_cmd, a.evidence = list(GAME_NAMES), None, None, None
        a.ubisoft_dir = ubisoft_dir()
        a.max_seconds = a.max_minutes * 60
        rep, _ = cmd_watch(a)
        return 0 if rep["outcome"] in ("reached", "exited", "timeout") else 2
    elif a.cmd == "hook":
        cmd_hook(a)
    elif a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "ref":
        cmd_ref(a)
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
