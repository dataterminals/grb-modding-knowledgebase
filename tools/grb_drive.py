#!/usr/bin/env python3
"""
grb_drive.py - the test harness's hands and eyes for GRB (harness layer 2).

Synthetic input, window capture, a screen-state check, a scripted menu path,
and a hem-motion metric for the kilt cloth test (lane 2A, STEP 1). Stdlib plus
ctypes, Windows only. It never reads or writes game files: it sees the screen
and presses keys, nothing else.

    python tools/grb_drive.py --selftest            # no game needed; takes focus for ~3 s
    python tools/grb_drive.py find                  # GRB's window: rect, mode, focus, elevation
    python tools/grb_drive.py capture --out DIR     # one frame (PNG + frames.json)
    python tools/grb_drive.py capture --out DIR --burst 120 --interval-ms 50
    python tools/grb_drive.py capture --out DIR --burst 160 --interval-ms 50 \\
        --during "#stand wait:2000 #sprint LSHIFT+W:3000 #settle wait:3000"
    python tools/grb_drive.py send ESC wait:800 "W:1500"      # keys into GRB (it must be in front)
    python tools/grb_drive.py ref add NAME --refs refs.json [--region fx,fy,fw,fh ...]
    python tools/grb_drive.py where --refs refs.json
    python tools/grb_drive.py run path.json --refs refs.json --out DIR
    python tools/grb_drive.py hem --frames DIR --roi x,y,w,h --sample x,y,w,h [--bg x,y,w,h] \\
        --save-baseline base.json                    # calibrate on vanilla
    python tools/grb_drive.py hem --frames DIR --baseline base.json      # verdict for a run

Every command prints ONE JSON object on stdout and exits with:

    0 ok                    4 state not recognised (a step stopped cleanly)
    1 error / selftest fail 5 aborted: real keyboard or mouse input seen
    2 usage                 6 GRB not in front (focus lost or never given)
    3 no GRB window         7 capture failed (blank or no frames)
                            8 metric indeterminate (kilt not found, misregistered)

Global options (before the command): --exe NAME (default GRB.exe and GRB_vulkan.exe),
--hwnd N (any window, e.g. Notepad for a dry run), --mem-mb N (Job Object cap, 1536).

INPUT. Keys go out through SendInput as set-1 scan codes (KEYEVENTF_SCANCODE,
plus EXTENDEDKEY for the E0 keys), the codes GRB's own DefaultBindings.map uses
(W=17, Esc=1, Up=200 = 0x80|0x48, DirectInput's DIK numbering). Each event
carries dwExtraInfo 0x47524244 ('GRBD'). Before every event the tool checks
that the target window is the foreground window and stops (exit 6) if not, so a
key never lands in someone else's window. While input runs, low-level keyboard
and mouse hooks watch for REAL input (events without the injected flag): any
real key or mouse event stops the run (exit 5), and every key this tool holds
is released on any exit. The maintainer takes control back by touching the
keyboard or mouse. Sequence tokens:

    W            tap (60 ms)            W:2000       hold 2 s
    LSHIFT+W:3000  chord, held 3 s      wait:500     pause
    mouse:dx,dy  relative move          lclick rclick  wheel:+1
    vk:ESC       a virtual-key-only tap (no scan code), for the A/B question
    #name        phase mark (frames.json labels each frame with the phase it fell in)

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
exit 4 and a saved frame.

HEM METRIC. A colour model of the kilt (a back-projected 8x8x8 RGB histogram:
kilt sample box vs. a not-kilt box, blurred one bin) marks kilt pixels inside a
fixed ROI around the character's lower body. Per frame: kilt rows (coverage per
row), the hem row (bottom of the main kilt run), the top row, the area, and
frame-difference energy in the hem band and in a reference band. `--save-baseline`
stores the colour model and the vanilla statistics; a later run is judged with
that same model, so a hem that rode up out of the sample box is still found.
Verdict: `rides_up` (the hem's median is higher than vanilla's by more than
max(0.04, 2.5 x vanilla sway) of the ROI height, or less than half of vanilla's
hem band is still covered), `hangs` (within that and >= 70 % covered), else
`unclear`. Calibrated thresholds are a first guess: see meta/notes-harness-input.md.

READ-ONLY with respect to the game install. Written 2026-12-03 for the lane 2A
harness; what was verified live and what is inferred is in
meta/notes-harness-input.md and the research log.
"""
import argparse
import atexit
import ctypes
import json
import os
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

EXIT_OK, EXIT_ERROR, EXIT_USAGE, EXIT_NOWINDOW = 0, 1, 2, 3
EXIT_UNKNOWN_STATE, EXIT_ABORTED, EXIT_FOCUS, EXIT_CAPTURE, EXIT_INDETERMINATE = 4, 5, 6, 7, 8

TAP_MS = 60
FRAME_BUDGET = 900 << 20             # bytes of frames held in memory before spilling to disk


class Abort(Exception):
    """A clean stop with an exit code (real input, focus lost, unknown state...)."""

    def __init__(self, code, reason, **extra):
        super().__init__(reason)
        self.code, self.reason, self.extra = code, reason, extra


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


def find_target(exes=GRB_EXES, hwnd=None):
    """The target window: --hwnd as given, else the biggest visible window of a GRB process."""
    if hwnd:
        return window_info(hwnd) if user32.IsWindow(hwnd) else None
    exes = tuple(e.lower() for e in exes)
    best, area = None, -1
    for h in top_windows():
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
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


def wait_focus(hwnd, seconds):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        if foreground() == hwnd:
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


def seq(tokens):
    """parse_seq for the CLI: a bad token is a usage error (exit 2), caught before any key is sent."""
    try:
        return parse_seq(tokens)
    except ValueError as e:
        raise Abort(EXIT_USAGE, str(e))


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
        elif low.startswith("wheel:"):
            ops.append(("wheel", int(tok[6:])))
        elif low.startswith("vk:"):                     # virtual-key-only event, for the A/B recon
            name, _, ms = tok[3:].partition(":")
            name = ALIASES.get(name.upper(), name.upper())
            if name not in SCANCODES:
                raise ValueError(f"unknown key {name!r} in {tok!r}")
            ops.append(("vkey", name, int(ms) if ms else TAP_MS))
        else:
            keys, _, ms = tok.partition(":")
            names = [ALIASES.get(k, k) for k in keys.upper().split("+")]
            for n in names:
                if n not in SCANCODES:
                    raise ValueError(f"unknown key {n!r} in {tok!r}")
            ops.append(("keys", names, int(ms) if ms else TAP_MS))
    return ops


class Guard:
    """Low-level keyboard + mouse hooks that notice REAL input (no injected flag) while we drive."""

    def __init__(self, mouse=True):
        self.mouse = mouse
        self.real, self.ours, self.other = [], 0, 0
        self.ok = False
        self._tid = None
        self._ready = threading.Event()
        self._t = None

    def start(self):
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        self._ready.wait(2.0)
        return self.ok

    def _run(self):
        self._tid = kernel32.GetCurrentThreadId()
        hmod = kernel32.GetModuleHandleW(None)
        self._kp, self._mp = HOOKPROC(self._kb), HOOKPROC(self._ms)
        hk = user32.SetWindowsHookExW(13, self._kp, hmod, 0)          # WH_KEYBOARD_LL
        hm = user32.SetWindowsHookExW(14, self._mp, hmod, 0) if self.mouse else None
        self.ok = bool(hk) and (bool(hm) or not self.mouse)
        self._ready.set()
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        if hk:
            user32.UnhookWindowsHookEx(hk)
        if hm:
            user32.UnhookWindowsHookEx(hm)

    def _kb(self, n, wp, lp):
        if n >= 0:
            k = ctypes.cast(lp, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if k.flags & 0x10:                                        # LLKHF_INJECTED
                if k.dwExtraInfo == MARK:
                    self.ours += 1
                else:
                    self.other += 1
            else:
                self.real.append({"kind": "key", "vk": k.vkCode, "sc": k.scanCode, "msg": int(wp)})
        return user32.CallNextHookEx(None, n, wp, lp)

    def _ms(self, n, wp, lp):
        if n >= 0:
            m = ctypes.cast(lp, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            if m.flags & 0x01:                                        # LLMHF_INJECTED
                if m.dwExtraInfo == MARK:
                    self.ours += 1
                else:
                    self.other += 1
            else:
                self.real.append({"kind": "mouse", "msg": int(wp), "pt": [m.pt.x, m.pt.y]})
        return user32.CallNextHookEx(None, n, wp, lp)

    @property
    def tripped(self):
        return bool(self.real)

    def stop(self):
        if self._tid:
            user32.PostThreadMessageW(self._tid, 0x0012, 0, 0)       # WM_QUIT
        if self._t:
            self._t.join(2.0)


_ACTIVE_KEYS = []


def _release_everything():
    for k in list(_ACTIVE_KEYS):
        k.release_all()


atexit.register(_release_everything)


class Keys:
    """SendInput scan codes into one window, refusing to send when it isn't in front."""

    def __init__(self, hwnd=None, guard=None, dry=False):
        self.hwnd, self.guard, self.dry = hwnd, guard, dry
        self.held = []
        self.sent = 0
        self.log = []
        self.t0 = time.perf_counter()
        _ACTIVE_KEYS.append(self)

    def check(self):
        if self.guard is not None and self.guard.tripped:
            raise Abort(EXIT_ABORTED, "real keyboard/mouse input seen: control handed back",
                        real=self.guard.real[:5])
        if self.hwnd and not self.dry and foreground() != self.hwnd:
            raise Abort(EXIT_FOCUS, "target window is no longer in front", foreground=foreground())

    def _raw(self, inp):
        if self.dry:
            return
        n = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if n != 1:
            raise Abort(EXIT_ERROR, f"SendInput refused the event (error {ctypes.get_last_error()})")
        self.sent += 1

    def key(self, name, down, check=True, vk=False):
        """One key event: a scan code (KEYEVENTF_SCANCODE), or with vk=True a virtual key only."""
        if check:
            self.check()
        sc, ext = SCANCODES[name]
        up = 0 if down else 0x0002
        inp = INPUT(type=1)
        if vk:
            inp.u.ki = KEYBDINPUT(vk_of(name), 0, (0x0001 if ext else 0) | up, 0, MARK)
        else:
            inp.u.ki = KEYBDINPUT(0, sc, 0x0008 | (0x0001 if ext else 0) | up, 0, MARK)
        self._raw(inp)
        if down:
            self.held.append((name, vk))
        elif (name, vk) in self.held:
            self.held.remove((name, vk))

    def mouse(self, dx=0, dy=0, flags=0x0001, data=0):
        self.check()
        inp = INPUT(type=0)
        inp.u.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, MARK)
        self._raw(inp)

    def sleep(self, ms):
        end = time.perf_counter() + ms / 1000.0
        while True:
            self.check()
            left = end - time.perf_counter()
            if left <= 0:
                return
            time.sleep(min(0.015, left))

    def release_all(self):
        for name, vk in reversed(list(self.held)):
            try:
                self.key(name, False, check=False, vk=vk)
            except Abort:
                pass
        self.held.clear()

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
                    down, up = (0x0002, 0x0004) if op[1] == "l" else (0x0008, 0x0010)
                    self.note("click", button=op[1])
                    self.mouse(0, 0, down)
                    time.sleep(0.06)
                    self.mouse(0, 0, up)
                elif kind == "wheel":
                    self.note("wheel", clicks=op[1])
                    self.mouse(0, 0, 0x0800, 120 * op[1])
        finally:
            self.release_all()


def drive(target, ops, wait_s=15.0, dry=False, take=True, guard_mouse=True):
    """Focus the game (or wait for the maintainer to click it), arm the guard, run ops."""
    hwnd = target["hwnd"]
    if not dry:
        if not (take and take_focus(hwnd)) and not wait_focus(hwnd, wait_s):
            raise Abort(EXIT_FOCUS, "target window never came to the front", foreground=foreground())
        time.sleep(0.5)                       # let the click that gave focus finish before arming
    guard = None
    if not dry:
        guard = Guard(mouse=guard_mouse)
        if not guard.start():
            raise Abort(EXIT_ERROR, "could not install the real-input guard hooks")
    keys = Keys(hwnd, guard, dry)
    try:
        keys.run(ops)
    finally:
        if guard:
            guard.stop()
    return keys, guard


# --------------------------------------------------------------------------- frames and PNG

class Frame:
    __slots__ = ("w", "h", "data", "t", "dup")

    def __init__(self, w, h, data, t=0.0, dup=False):
        self.w, self.h, self.data, self.t, self.dup = w, h, data, t, dup

    def rgb(self, x, y):
        k = (y * self.w + x) * 4
        d = self.data
        return d[k + 2], d[k + 1], d[k]

    def crop(self, x, y, w, h):
        rows = [self.data[((y + j) * self.w + x) * 4:((y + j) * self.w + x + w) * 4] for j in range(h)]
        return Frame(w, h, b"".join(rows), self.t, self.dup)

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


METHODS = ("dxgi", "bitblt", "printwindow")


def open_grabber(method, target):
    """A grabber for the target's client area; `auto` keeps the first method with a non-blank frame."""
    rect = target["client"]
    tried = {}
    for m in (METHODS if method == "auto" else (method,)):
        g = None
        try:
            g = {"dxgi": lambda: DxgiGrabber(rect), "bitblt": lambda: GdiGrabber(rect),
                 "printwindow": lambda: PrintWindowGrabber(target["hwnd"])}[m]()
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
    raise Abort(EXIT_CAPTURE, "no capture method returned a usable frame", tried=tried)


# --------------------------------------------------------------------------- state check

def thumb(f, box=(0.0, 0.0, 1.0, 1.0), grid=(32, 18)):
    """Luminance thumbnail of a fractional box: each cell the mean of 3x3 samples."""
    fx, fy, fw, fh = box
    x0, y0 = int(fx * f.w), int(fy * f.h)
    W, H = max(1, int(fw * f.w)), max(1, int(fh * f.h))
    gw, gh = grid
    d, fw_ = f.data, f.w
    out = []
    for j in range(gh):
        for i in range(gw):
            s = 0
            for sy in (0.2, 0.5, 0.8):
                y = min(f.h - 1, y0 + int((j + sy) * H / gh))
                for sx in (0.2, 0.5, 0.8):
                    x = min(f.w - 1, x0 + int((i + sx) * W / gw))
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
    if va < 1e-6 or vb < 1e-6:                         # a flat region: only the level can match
        corr = 1.0 if abs(ma - mb) < 8 else 0.0
    else:
        corr = sum((p - ma) * (q - mb) for p, q in zip(a, b)) / (va * vb) ** 0.5
    return corr, mad


def refs_load(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {"version": VERSION, "tool": "grb_drive", "states": {}}


def refs_save(path, refs):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(refs, fh, indent=1)


def ref_add(refs, name, f, regions, grid, corr_min, mad_max):
    st = refs["states"].setdefault(name, {"regions": regions, "grid": list(grid), "samples": [],
                                          "corr_min": corr_min, "mad_max": mad_max})
    if st["regions"] != regions:
        raise ValueError(f"state {name!r} already uses regions {st['regions']}")
    st["samples"].append([thumb(f, tuple(r), tuple(st["grid"])) for r in st["regions"]])
    refs["frame_size"] = [f.w, f.h]
    return len(st["samples"])


def classify(f, refs):
    """Best-matching state that passes its thresholds, or 'unknown'; every state's score beside it."""
    scores = {}
    for name, st in refs.get("states", {}).items():
        best = None
        live = [thumb(f, tuple(r), tuple(st["grid"])) for r in st["regions"]]
        for sample in st["samples"]:
            cs = [compare(a, b) for a, b in zip(live, sample)]
            corr, mad = min(c for c, _ in cs), max(m for _, m in cs)
            if best is None or corr - mad > best[0] - best[1]:
                best = (corr, mad)
        if best:
            scores[name] = {"corr": round(best[0], 3), "mad": round(best[1], 3),
                            "pass": best[0] >= st["corr_min"] and best[1] <= st["mad_max"]}
    passing = sorted((s["corr"] - s["mad"], n) for n, s in scores.items() if s["pass"])
    state = passing[-1][1] if passing else "unknown"
    ambiguous = len(passing) > 1 and passing[-1][0] - passing[-2][0] < 0.02
    return {"state": state, "ambiguous": ambiguous, "scores": scores}


def run_path(path, refs, grab, keys, out_dir=None, poll_s=0.4, log=None):
    """Walk the steps; each confirms where it is, acts, and confirms where it got. Abort on doubt."""
    log = [] if log is None else log

    def look(targets, timeout):
        end = time.perf_counter() + timeout
        while True:
            f = grab()
            c = classify(f, refs)
            if c["state"] in targets and not c["ambiguous"]:
                return f, c
            if time.perf_counter() >= end:
                return f, c
            time.sleep(poll_s)

    def keep(f, tag):
        if out_dir:
            p = os.path.join(out_dir, f"{len(log):02d}_{tag}.png")
            png_write(p, f)
            return p
        return None

    for i, step in enumerate(path["steps"]):
        sid = step.get("id", f"step{i}")
        expect, until = set(step.get("expect", [])), set(step.get("until", []))
        f, c = look(expect | until, step.get("settle_s", 6))
        if c["state"] in until and c["state"] not in expect:
            log.append({"step": sid, "result": "already there", "state": c["state"]})
            continue
        if c["state"] not in expect or c["ambiguous"]:
            log.append({"step": sid, "result": "stopped: not where expected", "state": c["state"],
                        "ambiguous": c["ambiguous"], "expected": sorted(expect), "scores": c["scores"],
                        "frame": keep(f, "unexpected")})
            raise Abort(EXIT_UNKNOWN_STATE, f"step {sid}: screen is {c['state']!r}, expected {sorted(expect)}",
                        log=log)
        tries = 1 + int(step.get("retries", 0))
        for attempt in range(tries):
            keys.run(parse_seq([step.get("send", "")]))
            if not until:
                break
            f, c2 = look(until, step.get("timeout_s", 15))
            if c2["state"] in until and not c2["ambiguous"]:
                break
        else:
            c2 = c2 if until else c
        if until and c2["state"] not in until:
            log.append({"step": sid, "result": "stopped: did not arrive", "state": c2["state"],
                        "expected": sorted(until), "scores": c2["scores"], "frame": keep(f, "stuck")})
            raise Abort(EXIT_UNKNOWN_STATE, f"step {sid}: still {c2['state']!r} after the action", log=log)
        log.append({"step": sid, "result": "ok", "from": c["state"], "to": c2["state"] if until else None,
                    "attempts": attempt + 1, "frame": keep(f, sid)})
    return log


# --------------------------------------------------------------------------- hem metric

def _bin(r, g, b):
    return ((r >> 5) << 6) | ((g >> 5) << 3) | (b >> 5)


def hist_boxes(frames, boxes, step=2):
    h = [0.0] * 512
    for f in frames:
        d, W = f.data, f.w
        for (x, y, w, hh) in boxes:
            for yy in range(y, y + hh, step):
                base = yy * W
                for xx in range(x, x + w, step):
                    k = (base + xx) * 4
                    h[((d[k + 2] >> 5) << 6) | ((d[k + 1] >> 5) << 3) | (d[k] >> 5)] += 1
    return h


def _blur(h):
    out = [v * 0.5 for v in h]
    for i, v in enumerate(h):
        if not v:
            continue
        r, g, b = i >> 6, (i >> 3) & 7, i & 7
        nb = [((r + dr) << 6) | ((g + dg) << 3) | (b + db)
              for dr, dg, db in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
              if 0 <= r + dr < 8 and 0 <= g + dg < 8 and 0 <= b + db < 8]
        for j in nb:
            out[j] += v * 0.5 / len(nb)
    return out


def color_model(frames, sample_boxes, bg_boxes):
    hk, hb = _blur(hist_boxes(frames, sample_boxes)), _blur(hist_boxes(frames, bg_boxes))
    sk, sb = sum(hk) or 1.0, sum(hb) or 1.0
    lut = []
    for i in range(512):
        pk, pb = hk[i] / sk, hb[i] / sb
        lut.append(1 if pk > 0.002 and pk / (pk + pb + 1e-12) > 0.6 else 0)
    return "".join(map(str, lut))


def _lut(lut):
    """The kilt LUT as 512 ints, from the baseline's '0'/'1' string or a list."""
    return [int(c) for c in lut] if isinstance(lut, str) else lut


def analyse(f, roi, lut, step=2):
    x, y, w, h = roi
    d, W = f.data, f.w
    cols = range(x, x + w, step)
    nc = len(cols)
    rows, tot, sy, sx = [], 0, 0, 0
    for yy in range(y, y + h, step):
        base, c, s = yy * W, 0, 0
        for xx in cols:
            k = (base + xx) * 4
            if lut[((d[k + 2] >> 5) << 6) | ((d[k + 1] >> 5) << 3) | (d[k] >> 5)]:
                c += 1
                s += xx
        rows.append(c / nc)
        tot += c
        sy += c * yy
        sx += s
    res = {"area": tot / (len(rows) * nc), "rows": rows}
    if not tot:
        return res
    thr = max(0.12, 0.35 * max(rows))
    runs, cur = [], None
    for i, v in enumerate(rows):                 # kilt-row runs, bridging gaps of <= 2 sampled rows
        if v >= thr:
            if cur and i - cur[1] <= 3:
                cur[1] = i
            else:
                cur = [i, i]
                runs.append(cur)
    if not runs:
        return res
    i0, i1 = max(runs, key=lambda r: sum(rows[r[0]:r[1] + 1]))
    res.update(top_rel=(i0 * step) / h, hem_rel=(i1 * step + step - 1) / h,
               cy_rel=(sy / tot - y) / h, cx_rel=(sx / tot - x) / w)
    return res


def gray_grid(f, roi, step=4):
    x, y, w, h = roi
    d, W = f.data, f.w
    return [[(d[k + 2] * 2 + d[k + 1] * 5 + d[k]) >> 3
             for k in [((yy * W) + xx) * 4 for xx in range(x, x + w, step)]]
            for yy in range(y, y + h, step)]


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


def hem_stats(frames, roi, lut, phases=None, static=None, band=None, step=2):
    """Per-frame analysis plus summaries. `static` = phases used for the position stats."""
    lut = _lut(lut)
    per, grids = [], []
    for i, f in enumerate(frames):
        a = analyse(f, roi, lut, step)
        ph = phases[i] if phases else None
        a["phase"] = ph
        if band and "hem_rel" in a:
            n = len(a["rows"])
            lo, hi = int(band[0] * n), max(int(band[0] * n) + 1, int(band[1] * n))
            a["band_cov"] = sum(a["rows"][lo:hi]) / max(1, hi - lo)
        elif band:
            a["band_cov"] = 0.0
        per.append(a)
        grids.append(gray_grid(f, roi))
    # frame-difference energy: hem band vs top band (camera / whole-body motion reference)
    nrow = len(grids[0]) if grids else 0
    hb = band or (0.55, 0.85)
    b0, b1 = int(hb[0] * nrow), max(int(hb[0] * nrow) + 1, int(hb[1] * nrow))
    t0, t1 = 0, max(1, nrow // 5)
    for i in range(1, len(grids)):
        g0, g1 = grids[i - 1], grids[i]

        def e(r0, r1):
            s = n = 0
            for r in range(r0, min(r1, nrow)):
                s += sum(abs(p - q) for p, q in zip(g0[r], g1[r]))
                n += len(g0[r])
            return s / max(1, n)
        per[i]["e_hem"], per[i]["e_top"] = round(e(b0, b1), 2), round(e(t0, t1), 2)
    use = [a for a in per if (static is None or a["phase"] in static)]
    found = [a for a in use if "hem_rel" in a]
    summ = {
        "frames": len(per), "static_frames": len(use), "kilt_found": len(found),
        "hem_rel": _stats([a["hem_rel"] for a in found]),
        "top_rel": _stats([a["top_rel"] for a in found]),
        "length_rel": _stats([a["hem_rel"] - a["top_rel"] for a in found]),
        "area": _stats([a["area"] for a in use]),
        "cx_rel": _stats([a["cx_rel"] for a in found]),
        "band_cov": _stats([a.get("band_cov") for a in use]) if band else None,
    }
    by_phase = {}
    for a in per:
        if a.get("e_hem") is not None:
            by_phase.setdefault(a["phase"] or "all", {"e_hem": [], "e_top": []})
            by_phase[a["phase"] or "all"]["e_hem"].append(a["e_hem"])
            by_phase[a["phase"] or "all"]["e_top"].append(a["e_top"])
    summ["energy"] = {k: {"e_hem": _stats(v["e_hem"]), "e_top": _stats(v["e_top"])} for k, v in by_phase.items()}
    return per, summ


def hem_verdict(run, base):
    """Compare a run's summary with the vanilla baseline's. Thresholds: first guesses, see the notes."""
    bs = base["stats"]
    if not run["hem_rel"] or run["kilt_found"] < max(3, 0.5 * run["static_frames"]):
        return "indeterminate", {"why": "kilt not found in most frames (ROI, occlusion, colour model?)"}
    if run["area"]["median"] < 0.25 * bs["area"]["median"]:
        return "indeterminate", {"why": "kilt area under a quarter of vanilla's"}
    sway = max(0.005, (bs["hem_rel"]["p90"] - bs["hem_rel"]["p10"]) / 2)
    thr = max(0.04, 2.5 * sway)
    rise = bs["hem_rel"]["median"] - run["hem_rel"]["median"]
    reg = abs(run["cx_rel"]["median"] - bs["cx_rel"]["median"])
    band_ratio = None
    if run.get("band_cov") and bs.get("band_cov") and bs["band_cov"]["median"] > 0:
        band_ratio = run["band_cov"]["median"] / bs["band_cov"]["median"]
    detail = {"rise": round(rise, 4), "threshold": round(thr, 4), "vanilla_sway": round(sway, 4),
              "band_ratio": None if band_ratio is None else round(band_ratio, 3),
              "cx_shift": round(reg, 4)}
    if reg > 0.15:
        detail["why"] = "character not where it was in the baseline (camera/pose): position stats unreliable"
        return "indeterminate", detail
    if rise > thr or (band_ratio is not None and band_ratio < 0.5):
        return "rides_up", detail
    if abs(rise) <= thr and (band_ratio is None or band_ratio >= 0.7):
        return "hangs", detail
    return "unclear", detail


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


def mask_png(path, f, roi, lut):
    """A debug picture: the frame with kilt pixels in magenta and the ROI framed in yellow."""
    d = bytearray(f.data)
    x, y, w, h = roi
    lut = _lut(lut)
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            k = (yy * f.w + xx) * 4
            if lut[_bin(d[k + 2], d[k + 1], d[k])]:
                d[k:k + 3] = b"\xff\x00\xff"
            elif xx in (x, x + w - 1) or yy in (y, y + h - 1):
                d[k:k + 3] = b"\x00\xff\xff"
    png_write(path, Frame(f.w, f.h, bytes(d)))


# --------------------------------------------------------------------------- burst capture

def burst(grabber, n, interval_ms, ops=None, target=None, dry=False, spill_dir=None):
    """Capture n frames on a fixed clock; optionally drive input on a side thread meanwhile."""
    frames, err = [], {}
    keys = guard = None
    if ops:
        guard = None if dry else Guard()
        if guard and not guard.start():
            raise Abort(EXIT_ERROR, "could not install the real-input guard hooks")
        keys = Keys(target["hwnd"], guard, dry)

        def work():
            try:
                keys.run(ops)
            except Abort as e:
                err.update(code=e.code, reason=e.reason)
            except Exception as e:  # noqa: BLE001 - reported in the JSON
                err.update(code=EXIT_ERROR, reason=repr(e))
        th = threading.Thread(target=work, daemon=True)
    t0 = time.perf_counter()
    if keys:
        keys.t0 = t0
        th.start()
    held = 0
    prev_sig = None
    try:
        for i in range(n):
            wait = t0 + i * interval_ms / 1000.0 - time.perf_counter()
            if wait > 0:
                time.sleep(wait)
            if err.get("code") == EXIT_ABORTED:
                break
            f = grabber.grab()
            f.t = f.t - t0
            s = f.sig()
            f.dup = f.dup or (s == prev_sig)
            prev_sig = s
            if spill_dir and held + len(f.data) > FRAME_BUDGET:
                png_write(os.path.join(spill_dir, f"{i:04d}.png"), f)
                frames.append(Frame(f.w, f.h, b"", f.t, f.dup))
            else:
                held += len(f.data)
                frames.append(f)
    finally:
        if keys:
            th.join(30)
            keys.release_all()
        if guard:
            guard.stop()
    return frames, (keys.log if keys else []), err, (guard.real[:5] if guard else [])


def phase_of(t_ms, log):
    ph = None
    for e in log:
        if e["what"] == "phase" and e["t_ms"] <= t_ms:
            ph = e["phase"]
    return ph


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


def selftest(no_input=False, keep_dir=None, force_window=False):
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
    seq = feed([title, title, menu, menu, blank])
    fake_keys = Keys(None, None, dry=True)
    path = {"steps": [{"id": "open", "expect": ["title"], "send": "ESC", "until": ["menu"], "timeout_s": 0.1},
                      {"id": "next", "expect": ["menu"], "send": "ENTER", "until": ["title"], "timeout_s": 0.05}]}
    try:
        run_path(path, refs, lambda: next(seq), fake_keys, poll_s=0.0)
        ok("runner stops on an unrecognised screen", False)
    except Abort as e:
        ok("runner stops on an unrecognised screen", e.code == EXIT_UNKNOWN_STATE
           and [s["result"] for s in e.extra["log"]] == ["ok", "stopped: did not arrive"])

    # hem metric on synthetic bursts
    roi, sample, bg = (100, 70, 120, 170), (140, 110, 40, 40), (100, 205, 120, 30)
    van = [_synth(hem=0.70, sway=0.015 * ((-1) ** i) * (i % 3) / 2, seed=10 + i) for i in range(8)]
    lut = color_model(van[:4], [sample], [bg])
    _per, base = hem_stats(van, roi, lut)
    lo = base["hem_rel"]["median"] - 0.3 * base["length_rel"]["median"]
    band = (round(lo, 4), round(base["hem_rel"]["median"] - 0.02, 4))
    _per, base = hem_stats(van, roi, lut, band=band)
    baseline = {"stats": base, "band": band}
    _per, again = hem_stats([_synth(hem=0.70, sway=0.01, light=0.88, seed=50 + i) for i in range(6)], roi, lut, band=band)
    v1, _ = hem_verdict(again, baseline)
    _per, up = hem_stats([_synth(ride=True, seed=60 + i) for i in range(6)], roi, lut, band=band)
    v2, d2 = hem_verdict(up, baseline)
    _per, none = hem_stats([_synth(kilt=False, seed=70 + i) for i in range(6)], roi, lut, band=band)
    v3, _ = hem_verdict(none, baseline)
    ok("hem metric: vanilla vs vanilla (12% darker) -> hangs", v1 == "hangs", verdict=v1)
    ok("hem metric: ridden-up hem -> rides_up", v2 == "rides_up", verdict=v2, rise=d2.get("rise"))
    ok("hem metric: no kilt -> indeterminate", v3 == "indeterminate", verdict=v3)

    if not IS_WIN:
        skip("windows parts", "not Windows")
        return checks
    running = grb_running()
    if running and not force_window:
        skip("windows parts", f"GRB is running (pid {running}): the selftest won't pop a window or take focus "
                              "from a live session (--force-window to override)")
        return checks
    # -- a real window in a child process (as GRB is): input, then capture ----------------------
    names = ["W", "A", "LSHIFT", "SPACE", "UP", "ESC"]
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


def selftest_child(mode):
    """Child side: a test window (and a DirectInput keyboard) that records what arrives, until STOP."""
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


# --------------------------------------------------------------------------- CLI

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


def emit(obj, code=EXIT_OK):
    obj["exit"] = code
    sys.stdout.write(json.dumps(obj, indent=1, default=str) + "\n")
    sys.stdout.flush()
    return code


def _target(a):
    t = find_target(tuple(a.exe) if a.exe else GRB_EXES, a.hwnd)
    if not t:
        raise Abort(EXIT_NOWINDOW, "no target window (is GRB running? --exe / --hwnd to aim elsewhere)")
    return t


def cmd_find(a):
    t = _target(a)
    me = proc_elevated()
    t["self_elevated"] = me
    t["uipi_blocked"] = bool(t["elevated"]) and not me
    return emit({"command": "find", "window": t})


def cmd_capture(a):
    t = _target(a)
    ops = seq(a.during) if a.during else None
    os.makedirs(a.out, exist_ok=True)
    if ops and not a.dry_run:
        if not (take_focus(t["hwnd"]) or wait_focus(t["hwnd"], a.wait_focus)):
            raise Abort(EXIT_FOCUS, "target window never came to the front", foreground=foreground())
        time.sleep(0.5)
        t = _target(a)
    g, tried = open_grabber(a.method, t)
    try:
        frames, log, err, real = burst(g, a.burst, a.interval_ms, ops, t, a.dry_run, a.out)
    finally:
        g.close()
    out = []
    for i, f in enumerate(frames):
        name = f"{i:04d}.png"
        if f.data:
            png_write(os.path.join(a.out, name), f)
        out.append({"i": i, "file": name, "t_ms": round(f.t * 1000, 1), "dup": f.dup,
                    "phase": phase_of(f.t * 1000, log) if log else None})
    blanks = sum(1 for f in frames if f.data and f.blank())
    meta = {"tool": "grb_drive", "version": VERSION, "method": g.name, "fallbacks_tried": tried,
            "window": t, "rect": t["client"], "interval_ms": a.interval_ms, "frames": out,
            "input_log": log, "input_error": err or None, "real_input": real,
            "blank_frames": blanks, "duplicate_frames": sum(1 for f in frames if f.dup),
            "spilled": sum(1 for f in frames if not f.data)}
    with open(os.path.join(a.out, "frames.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    code = err.get("code", EXIT_OK) if err else EXIT_OK
    if not frames or blanks == len(frames):
        code = EXIT_CAPTURE
    res = {k: meta[k] for k in ("method", "fallbacks_tried", "rect", "blank_frames", "duplicate_frames", "input_error")}
    if len(frames) > 1:
        ts = [f.t for f in frames]
        res["achieved_interval_ms"] = round((ts[-1] - ts[0]) * 1000 / (len(ts) - 1), 1)
    return emit(dict(command="capture", out=os.path.abspath(a.out), frames=len(frames), window_mode=t["mode_guess"],
                     **res), code)


def cmd_send(a):
    t = _target(a)
    ops = seq(a.seq)
    keys, guard = drive(t, ops, a.wait_focus, a.dry_run, not a.no_take_focus, not a.keys_only)
    return emit({"command": "send", "sent_events": keys.sent, "log": keys.log,
                 "dry_run": a.dry_run, "own_events_seen_by_guard": guard.ours if guard else None})


def cmd_ref(a):
    refs = refs_load(a.refs)
    if a.action == "list":
        return emit({"command": "ref list", "states": {n: {"regions": s["regions"], "samples": len(s["samples"])}
                                                       for n, s in refs["states"].items()}})
    if a.frame:
        f = png_read(a.frame)
    else:
        t = _target(a)
        g, _ = open_grabber(a.method, t)
        try:
            f = g.grab()
        finally:
            g.close()
    if a.action == "drop":
        refs["states"].pop(a.name, None)
        refs_save(a.refs, refs)
        return emit({"command": "ref drop", "state": a.name})
    regions = [list(r) for r in (a.region or [[0.0, 0.0, 1.0, 1.0]])]
    n = ref_add(refs, a.name, f, regions, (a.grid[0], a.grid[1]), a.corr_min, a.mad_max)
    refs_save(a.refs, refs)
    frame_dir = os.path.splitext(a.refs)[0] + ".frames"
    os.makedirs(frame_dir, exist_ok=True)
    keep = os.path.join(frame_dir, f"{a.name}_{n:02d}.png")
    if not a.frame:
        png_write(keep, f)
    c = classify(f, refs)
    return emit({"command": "ref add", "state": a.name, "samples": n, "frame": None if a.frame else keep,
                 "now_classifies_as": c["state"], "scores": c["scores"]})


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
    return emit(dict(command="where", method=method, **c), EXIT_OK if c["state"] != "unknown" else EXIT_UNKNOWN_STATE)


def cmd_run(a):
    with open(a.path, encoding="utf-8") as fh:
        path = json.load(fh)
    refs = refs_load(a.refs or path.get("refs"))
    for st in path["steps"]:
        seq([st.get("send", "")])                           # fail on a typo before touching anything
        for s in st.get("expect", []) + st.get("until", []):
            if s not in refs["states"]:
                raise Abort(EXIT_USAGE, f"step {st.get('id')}: state {s!r} has no reference")
    t = _target(a)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
    if not a.dry_run and not (take_focus(t["hwnd"]) or wait_focus(t["hwnd"], a.wait_focus)):
        raise Abort(EXIT_FOCUS, "target window never came to the front", foreground=foreground())
    time.sleep(0.5)
    g, _ = open_grabber(a.method, t)
    guard = None if a.dry_run else Guard()
    if guard and not guard.start():
        raise Abort(EXIT_ERROR, "could not install the real-input guard hooks")
    keys = Keys(t["hwnd"], guard, a.dry_run)
    log = []
    try:
        run_path(path, refs, g.grab, keys, a.out, log=log)
    except Abort as e:
        e.extra["log"] = log
        raise
    finally:
        keys.release_all()
        if guard:
            guard.stop()
        g.close()
    return emit({"command": "run", "path": path.get("name", a.path), "steps": log})


def cmd_hem(a):
    files, phases, meta = load_burst(a.frames)
    if not files:
        raise Abort(EXIT_USAGE, f"no frames in {a.frames}")
    static = set(a.static.split(",")) if a.static else None
    if static is None and phases and any(phases):
        static = {p for p in phases if p and p not in ("sprint", "move", "walk", "run")}
    frames = [png_read(p) for p in files]
    if a.baseline:
        with open(a.baseline, encoding="utf-8") as fh:
            base = json.load(fh)
        roi, lut = tuple(a.roi or base["roi"]), base["lut"]
        if [frames[0].w, frames[0].h] != base["frame_size"]:
            raise Abort(EXIT_INDETERMINATE, f"frame size {frames[0].w}x{frames[0].h} differs from the baseline's "
                        f"{base['frame_size']}: same window size, please")
        lut = [int(c) for c in lut]
        per, summ = hem_stats(frames, roi, lut, phases, static, tuple(base["band"]))
        verdict, detail = hem_verdict(summ, base)
        if a.mask:
            mask_png(a.mask, frames[len(frames) // 2], roi, lut)
        code = EXIT_OK if verdict in ("hangs", "rides_up") else EXIT_INDETERMINATE
        return emit({"command": "hem", "verdict": verdict, "detail": detail, "run": summ,
                     "baseline": {k: base["stats"][k] for k in ("hem_rel", "length_rel", "area", "band_cov")},
                     "per_frame": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items() if k != "rows"}
                                   for p in per] if a.per_frame else None}, code)
    if not (a.roi and a.sample):
        raise Abort(EXIT_USAGE, "calibration needs --roi and --sample (and ideally --bg)")
    x, y, w, h = a.roi
    bg = a.bg or [(x, y + int(0.85 * h), w, h - int(0.85 * h))]
    cal = [f for f, p in zip(frames, phases or [None] * len(frames)) if static is None or p in static][:8] or frames[:8]
    lut_s = color_model(cal, a.sample, bg)
    lut = [int(c) for c in lut_s]
    _per, s0 = hem_stats(frames, a.roi, lut, phases, static)
    if not s0["hem_rel"]:
        raise Abort(EXIT_INDETERMINATE, "no kilt found with this sample box / ROI", stats=s0)
    band = (round(s0["hem_rel"]["median"] - 0.3 * s0["length_rel"]["median"], 4),
            round(s0["hem_rel"]["median"] - 0.02, 4))
    per, summ = hem_stats(frames, a.roi, lut, phases, static, band)
    base = {"tool": "grb_drive", "version": VERSION, "kind": "hem-baseline", "source": os.path.abspath(a.frames),
            "frame_size": [frames[0].w, frames[0].h], "roi": list(a.roi), "sample": [list(b) for b in a.sample],
            "bg": [list(b) for b in bg], "static_phases": sorted(static) if static else None,
            "band": list(band), "lut": lut_s, "stats": summ}
    # repeatability: the burst's two halves judged against the whole
    half = len(frames) // 2
    checks = {}
    for name, part in (("first_half", frames[:half]), ("second_half", frames[half:])):
        ph = (phases[:half] if name == "first_half" else phases[half:]) if phases else None
        _p, s = hem_stats(part, a.roi, lut, ph, static, band)
        checks[name] = hem_verdict(s, base)
    if a.save_baseline:
        with open(a.save_baseline, "w", encoding="utf-8") as fh:
            json.dump(base, fh, indent=1)
    if a.mask:
        mask_png(a.mask, frames[len(frames) // 2], a.roi, lut)
    return emit({"command": "hem calibrate", "baseline": a.save_baseline, "stats": summ, "band": band,
                 "self_check": {k: {"verdict": v[0], **v[1]} for k, v in checks.items()},
                 "kilt_bins": lut_s.count("1")})


def cmd_selftest(a):
    checks = selftest(a.no_input, a.keep, a.force_window)
    failed = [c["name"] for c in checks if c["ok"] is False]
    skipped = [c["name"] for c in checks if c["ok"] is None]
    return emit({"command": "selftest", "result": "fail" if failed else "pass", "failed": failed,
                 "skipped": skipped, "checks": checks}, EXIT_ERROR if failed else EXIT_OK)


def build_parser():
    ap = argparse.ArgumentParser(prog="grb_drive.py", description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true", help="run the offline selftest (takes focus ~3 s)")
    ap.add_argument("--no-input", action="store_true", help="selftest: skip the keyboard/mouse part")
    ap.add_argument("--keep", help="selftest: keep the captured test frames here")
    ap.add_argument("--force-window", action="store_true",
                    help="selftest: pop the test window even while GRB runs (it takes focus)")
    ap.add_argument("--selftest-child", help=argparse.SUPPRESS)
    ap.add_argument("--exe", action="append", help="process image to target (default GRB.exe, GRB_vulkan.exe)")
    ap.add_argument("--hwnd", type=lambda s: int(s, 0), help="target this window handle instead")
    ap.add_argument("--mem-mb", type=int, default=1536, help="Job Object memory cap (default 1536)")
    sub = ap.add_subparsers(dest="cmd")

    def common(p, focus=False):
        p.add_argument("--method", default="auto", choices=("auto",) + METHODS)
        if focus:
            p.add_argument("--wait-focus", type=float, default=15.0,
                           help="seconds to wait for GRB to be in front (the maintainer clicks it)")
            p.add_argument("--dry-run", action="store_true", help="parse and log, send nothing")

    sub.add_parser("find", help="locate GRB's window")
    p = sub.add_parser("capture", help="grab frames of the game window")
    common(p, True)
    p.add_argument("--out", required=True)
    p.add_argument("--burst", type=int, default=1)
    p.add_argument("--interval-ms", type=int, default=100)
    p.add_argument("--during", nargs="+", help="input sequence to run while capturing")
    p = sub.add_parser("send", help="send an input sequence to GRB")
    common(p, True)
    p.add_argument("seq", nargs="+")
    p.add_argument("--no-take-focus", action="store_true", help="only wait for the maintainer to click GRB")
    p.add_argument("--keys-only", action="store_true", help="guard watches the keyboard only")
    p = sub.add_parser("ref", help="manage reference screens")
    common(p)
    p.add_argument("action", choices=("add", "list", "drop"))
    p.add_argument("name", nargs="?")
    p.add_argument("--refs", required=True)
    p.add_argument("--region", action="append", type=_fbox)
    p.add_argument("--grid", type=int, nargs=2, default=(32, 18))
    p.add_argument("--corr-min", type=float, default=0.85)
    p.add_argument("--mad-max", type=float, default=0.10)
    p.add_argument("--frame", help="take the sample from this PNG instead of the screen")
    p = sub.add_parser("where", help="which reference screen is showing")
    common(p)
    p.add_argument("--refs", required=True)
    p.add_argument("--frame", help="classify this PNG instead of the screen")
    p.add_argument("--save", help="also save the frame here")
    p = sub.add_parser("run", help="walk a scripted path of verified steps")
    common(p, True)
    p.add_argument("path")
    p.add_argument("--refs")
    p.add_argument("--out")
    p = sub.add_parser("hem", help="hem metric: calibrate on vanilla, or judge a run")
    p.add_argument("--frames", required=True)
    p.add_argument("--roi", type=_box)
    p.add_argument("--sample", type=_box, action="append")
    p.add_argument("--bg", type=_box, action="append")
    p.add_argument("--baseline")
    p.add_argument("--save-baseline")
    p.add_argument("--static", help="phases to use for position stats (default: all but sprint/move)")
    p.add_argument("--mask", help="write a debug PNG of the kilt mask on the middle frame")
    p.add_argument("--per-frame", action="store_true")
    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)
    if not IS_WIN:
        return emit({"error": "Windows only"}, EXIT_ERROR)
    capped = memory_cap(a.mem_mb)
    dpi = set_dpi_aware()
    try:
        if a.selftest_child:
            return selftest_child(a.selftest_child)
        if a.selftest:
            return cmd_selftest(a)
        if not a.cmd:
            ap.print_help(sys.stderr)
            return EXIT_USAGE
        if a.cmd == "ref" and a.action in ("add", "drop") and not a.name:
            raise Abort(EXIT_USAGE, "ref add/drop needs a state name")
        return {"find": cmd_find, "capture": cmd_capture, "send": cmd_send, "ref": cmd_ref, "where": cmd_where,
                "run": cmd_run, "hem": cmd_hem}[a.cmd](a)
    except Abort as e:
        return emit(dict(command=a.cmd or "selftest", error=e.reason, **e.extra), e.code)
    except MemoryError:
        return emit({"command": a.cmd, "error": f"memory cap ({a.mem_mb} MB) reached", "capped": capped}, EXIT_ERROR)
    except Exception as e:  # noqa: BLE001 - one JSON object on stdout, always
        import traceback
        return emit({"command": a.cmd, "error": repr(e), "trace": traceback.format_exc().splitlines()[-6:]},
                    EXIT_ERROR)
    finally:
        _release_everything()
        _ = dpi


if __name__ == "__main__":
    sys.exit(main())
