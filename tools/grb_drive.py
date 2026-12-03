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
    python tools/grb_drive.py run --script quit --pid P --run-dir D --granted G [--wait-exit 90]
    python tools/grb_drive.py run --script path.json --refs refs.json --pid P --run-dir D --granted G
    python tools/grb_drive.py ref add NAME --refs refs.json [--region fx,fy,fw,fh ...]
    python tools/grb_drive.py where --refs refs.json [--frame shot.png]
    python tools/grb_drive.py hem --frames DIR --roi x,y,w,h --sample x,y,w,h [--bg x,y,w,h] \\
        --save-baseline base.json                    # calibrate on vanilla
    python tools/grb_drive.py hem --frames DIR --baseline base.json      # verdict for a run
    python tools/grb_drive.py release               # let go of keys a killed run left held down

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
no_window, usage.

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
    quit         posts WM_CLOSE to the game window (what its title-bar X does), then waits for
                 the process to exit. No focus or keys needed (--confirm-key adds one press).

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
    click:fx,fy  move the pointer to a fraction of the client area (absolute), then left-click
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
exit 1 and a saved frame. A retry presses again only while the screen is still
one the step expects. Path-level options: "groups" (a name for a list of
states), "refines" (child: parent, so a sub-state such as "kilt-highlighted"
wins over its list without being ambiguous), "popups" (a screen met while
waiting is dismissed with its own keys at most `max` times per run, or, with
"stop": true, stops the run: terms, store, disconnect), "stable" (polls in a
row before a target counts). Pseudo-states: "unknown" (nothing passes) and
"gone" (the game window no longer exists: the end of a quit path, after which
the run waits --wait-exit for the process).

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

# Exit codes: the harness contract v1 (meta/test-harness.md section 10.1, branch test-harness).
# The detail travels in the JSON as `abort_kind`.
EXIT_OK, EXIT_NEG, EXIT_USAGE, EXIT_NOGAME, EXIT_INTERNAL, EXIT_REFUSED = 0, 1, 2, 3, 4, 5

TAP_MS = 60
MAX_HOLD_MS = 60000                  # the longest hold a sequence token may ask for
FRAME_BUDGET = 900 << 20             # bytes of frames held in memory before spilling to disk
HEARTBEAT_S = 0.5                    # our own events must come back through the guard's hooks within this
QUIET_S = 0.5                        # no real input for this long (and this long after focus) before the first event
IDLE_BEFORE_TAKE_S = 2.0             # don't pull GRB to the front if the keyboard/mouse was used this recently
DEADLINE_S = 100.0                   # input stops by itself before a caller's 120 s tool timeout can kill us
HELD_DIR = os.environ.get("GRB_DRIVE_HELD_DIR") or tempfile.gettempdir()   # grb_drive_held_<pid>.json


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
        raise Abort(EXIT_USAGE, str(e), kind="usage")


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
        elif low.startswith("click:"):                  # absolute left click at a fraction of the client area
            fx, fy = (float(v) for v in tok[6:].split(","))
            if not (0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0):
                raise ValueError(f"{tok!r}: a click position is a fraction of the client area (0..1)")
            ops.append(("aclick", fx, fy))
        elif low.startswith("wheel:"):
            ops.append(("wheel", int(tok[6:])))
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

    def __init__(self, mouse=True, foreign=True):
        self.mouse, self.foreign = mouse, foreign
        self.real, self.ours, self.other = [], 0, 0
        self.ours_kb = self.ours_ms = 0
        self.seen_real = self.jitter = self.stale_ups = self.rehooks = 0
        self.last_real = 0.0
        self.ok = False
        self._tid = None
        self._ready = threading.Event()
        self._t = None
        self._downs = set()
        self._moves = []
        self._xi = None
        self._pad_next = 0.0
        self._pad_skip, self._pad_base = {}, {}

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
            if msg.message == 0x0113 and not msg.hwnd and self.ok:   # WM_TIMER: re-arm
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
            self.real.append(ev)

    def _kb(self, n, wp, lp):
        if n >= 0:
            k = ctypes.cast(lp, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            up = wp in (0x0101, 0x0105)                               # WM_KEYUP, WM_SYSKEYUP
            if k.flags & 0x10:                                        # LLKHF_INJECTED
                if k.dwExtraInfo == MARK:
                    self.ours += 1
                    self.ours_kb += 1
                else:
                    self.other += 1
                    if self.foreign:
                        self._trip({"kind": "key-injected", "vk": k.vkCode, "sc": k.scanCode, "msg": int(wp),
                                    "extra": int(k.dwExtraInfo or 0)})
            else:
                self.last_real = time.perf_counter()
                if up and k.vkCode not in self._downs:
                    self.stale_ups += 1
                else:
                    if not up:
                        self._downs.add(k.vkCode)
                    self._trip({"kind": "key", "vk": k.vkCode, "sc": k.scanCode, "msg": int(wp)})
        return user32.CallNextHookEx(None, n, wp, lp)

    def _ms(self, n, wp, lp):
        if n >= 0:
            m = ctypes.cast(lp, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
            move = wp == 0x0200                                       # WM_MOUSEMOVE
            if m.flags & 0x01:                                        # LLMHF_INJECTED
                if m.dwExtraInfo == MARK:
                    self.ours += 1
                    self.ours_ms += 1
                else:
                    self.other += 1
                    if self.foreign and not move:
                        self._trip({"kind": "mouse-injected", "msg": int(wp), "extra": int(m.dwExtraInfo or 0)})
            elif move:
                now = self.last_real = time.perf_counter()
                self._moves = [t for t in self._moves[-16:] if now - t < self.MOVE_WINDOW_S] + [now]
                if len(self._moves) >= self.MOVE_TRIP:
                    self._trip({"kind": "mouse", "msg": int(wp), "pt": [m.pt.x, m.pt.y]})
                else:
                    self.jitter += 1
            else:
                self.last_real = time.perf_counter()
                self._trip({"kind": "mouse", "msg": int(wp), "pt": [m.pt.x, m.pt.y]})
        return user32.CallNextHookEx(None, n, wp, lp)

    def pad_moved(self):
        """A connected XInput pad changed from how it was at arming (a button, a trigger, a stick
        beyond its dead zone). Polled at most every 0.1 s; an empty slot is skipped for 3 s."""
        now = time.perf_counter()
        if now < self._pad_next:
            return False
        self._pad_next = now + 0.1
        if self._xi is None:
            self._xi = _xinput() or False
        if not self._xi:
            return False
        for i in range(4):
            if self._pad_skip.get(i, 0.0) > now:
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
        self._moves = []
        self._pad_base = {}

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
        self._kb_times, self._ms_times = [], []                       # send times, for the guard heartbeat
        self.log = []
        self.t0 = time.perf_counter()
        self.lock = threading.RLock()
        self.stop = threading.Event()
        self._halt = None
        self.deadline = time.perf_counter() + deadline_s if deadline_s else None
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
            if g.tripped or g.pad_moved():
                raise Abort(EXIT_NEG, "input that isn't ours seen (keyboard, mouse, pad): control handed back",
                            kind="real_input", real=g.real[:5])
            if not g.alive:
                raise Abort(EXIT_NEG, "the real-input guard's thread or hooks are gone", kind="guard_lost")
            now = time.perf_counter()
            lost = [dev for dev, times, seen, on in (("keyboard", self._kb_times, g.ours_kb, True),
                                                     ("mouse", self._ms_times, g.ours_ms, g.mouse))
                    if on and seen < len(times) and now - times[seen] > HEARTBEAT_S]
            if lost:
                raise Abort(EXIT_NEG, f"the guard's {'/'.join(lost)} hook stopped seeing our own events "
                            "(Windows drops a hook that misses LowLevelHooksTimeout): real input would go unseen",
                            kind="guard_lost", sent=[len(self._kb_times), len(self._ms_times)], seen=[g.ours_kb, g.ours_ms])

    def check(self):
        self.check_guard()
        if self.deadline and time.perf_counter() > self.deadline:
            raise Abort(EXIT_NEG, "input deadline reached (--deadline-s): stopped before an outside timeout "
                        "could kill the process with keys held", kind="deadline")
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

    def _press(self, item, down, check=True):
        inp, dev = self._event(item, down)                            # built first: less time after the check
        with self.lock:
            if down:
                self.held.append(item)                                # recorded (and on disk) before it goes
                _persist_held()                                       # out, and before the check, not between
            try:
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

    def button(self, which, down, check=True):
        """A mouse button ('l', 'r', 'm'), tracked like a key: a press is always let go of."""
        self._press(("button", which, None), down, check)

    def mouse(self, dx=0, dy=0, flags=0x0001, data=0):
        """A relative move or a wheel turn (nothing that stays down: buttons go through button())."""
        inp = INPUT(type=0)
        inp.u.mi = MOUSEINPUT(dx, dy, data & 0xFFFFFFFF, flags, 0, MARK)
        with self.lock:
            self.check()
            self._raw(inp, "ms")

    def click_at(self, fx, fy):
        """Put the pointer on a fraction of the target's client area (absolute, virtual desktop), then
        left-click through button(), so an abort between down and up still lets go of the button."""
        if self.dry or not self.hwnd:
            self.check()
            return
        x0, y0, w, h = client_rect_screen(self.hwnd)
        x, y = x0 + min(w - 1, int(fx * w)), y0 + min(h - 1, int(fy * h))
        vx, vy, vw, vh = (user32.GetSystemMetrics(i) for i in (76, 77, 78, 79))     # SM_*VIRTUALSCREEN
        self.mouse(((x - vx) * 65535) // max(1, vw - 1), ((y - vy) * 65535) // max(1, vh - 1),
                   0x0001 | 0x8000 | 0x4000)                                         # MOVE|ABSOLUTE|VIRTUALDESK
        self.sleep(50)
        self.button("l", True)
        time.sleep(0.06)
        self.button("l", False)

    def sleep(self, ms):
        end = time.perf_counter() + ms / 1000.0
        while True:
            self.check()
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
                elif kind == "aclick":
                    self.note("aclick", fx=op[1], fy=op[2])
                    self.click_at(op[1], op[2])
                elif kind == "wheel":
                    self.note("wheel", clicks=op[1])
                    self.mouse(0, 0, 0x0800, 120 * op[1])
        finally:
            self.release_all()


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
        if not got and not wait_focus(hwnd, wait_s):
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


def classify(f, refs, refines=None):
    """Best-matching state that passes its thresholds, or 'unknown'; every state's score beside it.
    `refines` {child: parent}: when a child passes, its parents (which then pass too) step aside."""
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


def path_check(path, refs):
    """Every usage error in a path JSON, found before anything is sent: names, groups, refines, keys."""
    states, groups, refines = set(refs.get("states", {})), path.get("groups", {}), path.get("refines") or {}
    known = states | set(PSEUDO_STATES)

    def bad(msg):
        raise Abort(EXIT_USAGE, msg, kind="usage")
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
        seq([rule.get("send", "")])
    for st in path["steps"]:
        seq([st.get("send", "")])                           # fail on a typo before touching anything
        for s in st.get("expect", []) + st.get("until", []):
            if s not in known and s not in groups:
                bad(f"step {st.get('id')}: state {s!r} has no reference")


def run_path(path, refs, grab, keys, out_dir=None, poll_s=0.4, log=None, alive=None):
    """Walk the steps; each confirms where it is, acts, and confirms where it got. Abort on doubt.
    `alive()` says whether the game window still exists; without it, "gone" never happens."""
    log = [] if log is None else log
    groups, refines = path.get("groups", {}), path.get("refines") or None
    popups = {rule["state"]: rule for rule in path.get("popups", [])}
    dismissed = {}
    GONE = {"state": "gone", "ambiguous": False, "scores": {}}

    def keep(f, tag):
        if out_dir and f is not None:
            p = os.path.join(out_dir, f"{len(log):02d}_{tag}.png")
            png_write(p, f)
            return p
        return None

    def arrived(c, targets):
        return c["state"] in targets and not c["ambiguous"] and c.get("stable", True)

    def frame_state():
        if alive is not None and not alive():
            return None, GONE
        keys.check_guard()                              # a takeover stops a long wait now, not at the next key
        try:
            f = grab()
        except OSError:
            if alive is not None and not alive():
                return None, GONE
            raise
        return f, classify(f, refs, refines)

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
                    keys.run(parse_seq([rule.get("send", "")]))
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

    def send(step, sid, until):
        try:
            keys.run(parse_seq([step.get("send", "")]))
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
        tries, c2 = 1 + int(step.get("retries", 0)), c
        for attempt in range(tries):
            if attempt and not arrived(c2, expect):
                # Press again only from a screen the step expects: a toggle key (Esc) pressed blind
                # from somewhere else undoes what the last press did.
                log.append({"step": sid, "result": "stopped: drifted", "state": c2["state"],
                            "expected": sorted(expect | until), "scores": c2["scores"], "frame": keep(f, "drifted")})
                raise Abort(EXIT_NEG, f"step {sid}: screen is {c2['state']!r}, not one to press again from",
                            kind="did_not_arrive", log=log)
            send(step, sid, until)
            if not until:
                break
            f, c2 = look(until, step.get("timeout_s", 15), sid, need)
            if arrived(c2, until):
                break
        if until and not arrived(c2, until):
            log.append({"step": sid, "result": "stopped: did not arrive", "state": c2["state"],
                        "expected": sorted(until), "scores": c2["scores"], "frame": keep(f, "stuck")})
            raise Abort(EXIT_NEG, f"step {sid}: still {c2['state']!r} after the action", kind="did_not_arrive",
                        log=log)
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

def burst(grabber, n, interval_ms, ops=None, target=None, dry=False, spill_dir=None, scale=1, guard=None,
          deadline_s=None):
    """Capture n frames on a fixed clock; optionally drive input on a side thread meanwhile.

    The input thread is the only one that presses, and it lets go itself before it ends. If the
    capture loop fails (a grab error, MemoryError, Ctrl+C) the input is halted at once instead of
    running on blind; the guard stays armed until the input thread is done; and a thread that
    outlives the burst is halted, never raced."""
    frames, err = [], {}
    keys = th = None
    if ops:
        if guard is None and not dry:
            guard = Guard()
            if not guard.start():
                guard.stop()
                raise Abort(EXIT_INTERNAL, "could not install the real-input guard hooks", kind="guard_failed")
        keys = Keys(target["hwnd"], guard, dry, deadline_s)

        def work():
            try:
                keys.run(ops)
            except Abort as e:
                err.update(code=e.code, reason=e.reason, kind=e.kind)
            except BaseException as e:  # noqa: BLE001 - reported in the JSON
                err.update(code=EXIT_INTERNAL, reason=repr(e), kind="internal")
            finally:
                keys.release_all(final=True)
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
            if err:
                break
            f = grabber.grab()
            if scale > 1:
                f = f.downscale(scale)
            f.t = f.t - t0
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
    seq = feed([title, title, menu, menu, blank])
    fake_keys = Keys(None, None, dry=True)
    path = {"steps": [{"id": "open", "expect": ["title"], "send": "ESC", "until": ["menu"], "timeout_s": 0.1},
                      {"id": "next", "expect": ["menu"], "send": "ENTER", "until": ["title"], "timeout_s": 0.05}]}
    try:
        run_path(path, refs, lambda: next(seq), fake_keys, poll_s=0.0)
        ok("runner stops on an unrecognised screen", False)
    except Abort as e:
        ok("runner stops on an unrecognised screen", e.code == EXIT_NEG and e.kind == "did_not_arrive"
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


# --------------------------------------------------------------------------- CLI (harness contract v1)

# The kilt test's motion, from "world loaded", camera behind the operator. Phases label the frames;
# the hem metric's position statistics use the still ones (stand, stop, settle, settle2) only.
KILT_MOTION = ("#stand wait:3000 #walk W:2000 #stop wait:2000 #sprint LSHIFT+W:3000 #settle wait:3500 "
               "#turn mouse:500,0 wait:1200 mouse:-500,0 #settle2 wait:2000")
MOVING_PHASES = ("walk", "sprint", "move", "run", "turn")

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


def emit(obj, code=EXIT_OK, cmd=None):
    out = {"tool": "grb_drive", "cmd": cmd, "contract": 1, "ok": code == EXIT_OK, "error": None,
           "pid": CTX["pid"], "run_dir": CTX["run_dir"], "granted": CTX["granted"]}
    out.update(obj)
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
    """Write a burst as NNNN.png + frames.json under d; returns the per-frame records."""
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
        elif op[0] == "mouse":
            ms += 10 * max(1, max(abs(op[1]), abs(op[2])) // 40)
        elif op[0] in ("click", "wheel"):
            ms += 80
        elif op[0] == "aclick":
            ms += 150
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
            "frames": recs, "input_log": ilog, "input_error": err or None, "real_input": real,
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
        return emit({"states": {n: {"regions": s["regions"], "samples": len(s["samples"])}
                                for n, s in refs["states"].items()}}, cmd="ref list")
    if a.action == "drop":
        refs["states"].pop(a.name, None)
        refs_save(a.refs, refs)
        return emit({"state": a.name}, cmd="ref drop")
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
    n = ref_add(refs, a.name, f, regions, (a.grid[0], a.grid[1]), a.corr_min, a.mad_max)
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


def script_kilt_motion(a, t, rd, steps):
    """From 'world loaded': stand, walk, stop, sprint, settle, swing the camera, settle; frames + metric."""
    guard = _arm(t, a)
    g = None
    try:
        g, tried = open_grabber(a.method, t)
        f0 = g.grab()
        ok0 = not f0.blank()
        _step(steps, "precheck", ok0, _shot(rd, "precheck", f0.downscale(a.scale)), method=g.name,
              fallbacks_tried=tried)
        if not ok0:
            raise Abort(EXIT_NEG, "the first frame is blank: capture can't see the game", kind="no_capture")
        ops = seq([a.sequence or KILT_MOTION])
        n = max(2, (ops_ms(ops) + 800) // a.interval_ms)
        mdir = os.path.join(rd, "motion")
        os.makedirs(mdir, exist_ok=True)
        log(f"kilt-motion: {n} frames every {a.interval_ms} ms while the sequence runs (~{ops_ms(ops) / 1000:.1f} s)")
        frames, ilog, err, real = burst(g, n, a.interval_ms, ops, t, False, mdir, a.scale, guard,
                                        _deadline(a))
    finally:
        if g:
            g.close()
        guard.stop()
    recs = _save_frames(frames, mdir, ilog)
    with open(os.path.join(mdir, "frames.json"), "w", encoding="utf-8") as fh:
        json.dump({"tool": "grb_drive", "version": VERSION, "method": g.name, "window": t, "scale": a.scale,
                   "interval_ms": a.interval_ms, "frames": recs, "input_log": ilog, "input_error": err or None,
                   "real_input": real}, fh, indent=1)
    settle = [r for r in recs if r["phase"] == "settle"] or recs
    shot = os.path.join(mdir, settle[len(settle) // 2]["file"])
    _step(steps, "motion", not err, shot, frames=len(frames), frames_dir=mdir,
          duplicate_frames=sum(1 for f in frames if f.dup), aborted=err.get("reason") if err else None)
    if err:
        raise Abort(err.get("code", EXIT_NEG), err.get("reason", "input stopped"), kind=err.get("kind"))
    metric = None
    if a.baseline:
        with open(a.baseline, encoding="utf-8") as fh:
            base = json.load(fh)
        full = [f if f.data else png_read(os.path.join(mdir, r["file"])) for f, r in zip(frames, recs)]
        if [full[0].w, full[0].h] != base["frame_size"]:
            metric = {"verdict": "indeterminate", "why": f"frame size {full[0].w}x{full[0].h} is not the "
                      f"baseline's {base['frame_size']} (window size or --scale differ)"}
        else:
            phases = [r["phase"] for r in recs]
            static = {p for p in phases if p and p not in MOVING_PHASES}
            _per, summ = hem_stats(full, tuple(base["roi"]), base["lut"], phases, static, tuple(base["band"]))
            verdict, detail = hem_verdict(summ, base)
            metric = {"verdict": verdict, "detail": detail, "run": summ, "baseline": a.baseline}
        _step(steps, "metric", metric["verdict"] in ("hangs", "rides_up"), None, verdict=metric["verdict"])
    else:
        metric = {"verdict": None, "why": "no --baseline given: frames saved; run `hem` on them after calibration"}
    return metric


def script_quit(a, t, rd, steps):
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


def script_path(a, t, rd, steps):
    """A JSON path of verified steps (see run_path) with its reference screens."""
    with open(a.script, encoding="utf-8") as fh:
        path = json.load(fh)
    refs = refs_load(a.refs or path.get("refs"))
    path_check(path, refs)
    hwnd = t["hwnd"]
    proc = None
    if any("gone" in expand(st.get("until", []), path.get("groups", {})) for st in path["steps"]):
        _sig(kernel32, "WaitForSingleObject", wt.DWORD, wt.HANDLE, wt.DWORD)
        proc = kernel32.OpenProcess(0x00100000, False, t["pid"])            # SYNCHRONIZE, to wait for the exit
    guard = _arm(t, a)
    try:
        g, _ = open_grabber(a.method, t)
    except BaseException:
        guard.stop()
        if proc:
            kernel32.CloseHandle(proc)
        raise
    # A path waits through loading screens: its input deadline is its own step budget, unless given.
    budget = sum(float(st.get("settle_s", 6)) + float(st.get("timeout_s", 15)) * (1 + int(st.get("retries", 0)))
                 for st in path["steps"]) + 60.0
    keys = Keys(hwnd, guard, False, _deadline(a, budget))
    plog = []
    try:
        run_path(path, refs, g.grab, keys, rd, log=plog, alive=lambda: bool(user32.IsWindow(hwnd)))
    finally:
        keys.release_all(final=True)
        if guard:
            guard.stop()
        g.close()
        for s in plog:
            _step(steps, s["step"], s["result"] in ("ok", "already there", "popup dismissed",
                                                    "window closed during the key"), s.get("frame"),
                  result=s["result"], state=s.get("state") or s.get("to"))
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


SCRIPTS = {"kilt-motion": script_kilt_motion, "quit": script_quit}


def cmd_run(a):
    _granted(a, "run")                     # refused, or a usage error, before anything is written
    if a.script not in SCRIPTS and not os.path.isfile(a.script):
        raise Abort(EXIT_USAGE, f"unknown script {a.script!r}: one of {sorted(SCRIPTS)} or a path JSON file",
                    kind="usage")
    t = _target(a)
    rd = _run_dir(a)
    steps, aborted, metric, code = [], None, None, EXIT_OK
    try:
        metric = (SCRIPTS.get(a.script) or script_path)(a, t, rd, steps)
    except Abort as e:
        if e.code in (EXIT_USAGE, EXIT_REFUSED, EXIT_NOGAME) and not steps:
            raise
        aborted, code = {"reason": e.reason, "kind": e.kind}, e.code
    res = {"script": a.script, "steps": steps, "aborted": aborted["reason"] if aborted else None,
           "abort_kind": aborted["kind"] if aborted else None, "metric": metric,
           "error": aborted["reason"] if aborted else None}
    with open(os.path.join(rd, "run.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    return emit(res, code, "run")


def cmd_hem(a):
    files, phases, meta = load_burst(a.frames)
    if not files:
        raise Abort(EXIT_USAGE, f"no frames in {a.frames}", kind="usage")
    rd = _run_dir(a, required=False)
    static = set(a.static.split(",")) if a.static else None
    if static is None and phases and any(phases):
        static = {p for p in phases if p and p not in MOVING_PHASES}
    frames = [png_read(p) for p in files]
    mask = a.mask or (os.path.join(rd, "hem_mask.png") if rd else None)
    if a.baseline:
        with open(a.baseline, encoding="utf-8") as fh:
            base = json.load(fh)
        roi, lut = tuple(a.roi or base["roi"]), _lut(base["lut"])
        if [frames[0].w, frames[0].h] != base["frame_size"]:
            raise Abort(EXIT_NEG, f"frame size {frames[0].w}x{frames[0].h} differs from the baseline's "
                        f"{base['frame_size']}: same window size and --scale, please", kind="indeterminate")
        per, summ = hem_stats(frames, roi, lut, phases, static, tuple(base["band"]))
        verdict, detail = hem_verdict(summ, base)
        if mask:
            mask_png(mask, frames[len(frames) // 2], roi, lut)
        code = EXIT_OK if verdict in ("hangs", "rides_up") else EXIT_NEG
        return emit({"verdict": verdict, "detail": detail, "run": summ, "mask": mask,
                     "error": None if code == EXIT_OK else f"verdict {verdict}",
                     "baseline": {k: base["stats"][k] for k in ("hem_rel", "length_rel", "area", "band_cov")},
                     "per_frame": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in p.items() if k != "rows"}
                                   for p in per] if a.per_frame else None}, code, "hem")
    if not (a.roi and a.sample):
        raise Abort(EXIT_USAGE, "calibration needs --roi and --sample (and ideally --bg)", kind="usage")
    x, y, w, h = a.roi
    bg = a.bg or [(x, y + int(0.85 * h), w, h - int(0.85 * h))]
    cal = [f for f, p in zip(frames, phases or [None] * len(frames)) if static is None or p in static][:8] or frames[:8]
    lut_s = color_model(cal, a.sample, bg)
    lut = _lut(lut_s)
    _per, s0 = hem_stats(frames, a.roi, lut, phases, static)
    if not s0["hem_rel"]:
        raise Abort(EXIT_NEG, "no kilt found with this sample box / ROI", kind="indeterminate", stats=s0)
    band = (round(s0["hem_rel"]["median"] - 0.3 * s0["length_rel"]["median"], 4),
            round(s0["hem_rel"]["median"] - 0.02, 4))
    _per, summ = hem_stats(frames, a.roi, lut, phases, static, band)
    base = {"tool": "grb_drive", "version": VERSION, "kind": "hem-baseline", "source": os.path.abspath(a.frames),
            "frame_size": [frames[0].w, frames[0].h], "roi": list(a.roi), "sample": [list(b) for b in a.sample],
            "bg": [list(b) for b in bg], "static_phases": sorted(static) if static else None,
            "band": list(band), "lut": lut_s, "stats": summ}
    half = len(frames) // 2
    checks = {}
    for name, part in (("first_half", frames[:half]), ("second_half", frames[half:])):
        ph = (phases[:half] if name == "first_half" else phases[half:]) if phases else None
        _p, s = hem_stats(part, a.roi, lut, ph, static, band)
        checks[name] = hem_verdict(s, base)
    if a.save_baseline:
        with open(a.save_baseline, "w", encoding="utf-8") as fh:
            json.dump(base, fh, indent=1)
    if mask:
        mask_png(mask, frames[len(frames) // 2], a.roi, lut)
    repeat_ok = all(v[0] == "hangs" for v in checks.values())
    return emit({"baseline": a.save_baseline, "stats": summ, "band": band, "mask": mask,
                 "self_check": {k: {"verdict": v[0], **v[1]} for k, v in checks.items()},
                 "kilt_bins": lut_s.count("1"),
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
    p = sub.add_parser("where", parents=[shared], help="which reference screen is showing")
    common(p)
    p.add_argument("--refs", required=True)
    p.add_argument("--frame", help="classify this PNG instead of the screen")
    p.add_argument("--save", help="also save the frame here")
    p = sub.add_parser("run", parents=[shared], help="run a named script (kilt-motion, quit) or a path JSON")
    common(p, True)
    p.add_argument("--script", required=True, help="kilt-motion | quit | path.json")
    p.add_argument("--refs", help="reference screens for a path JSON")
    p.add_argument("--baseline", help="kilt-motion: the vanilla hem baseline, for a verdict")
    p.add_argument("--interval-ms", type=int, default=100, help="kilt-motion: frame interval (default 100)")
    p.add_argument("--sequence", help="kilt-motion: override the motion sequence")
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
    p.add_argument("--static", help="phases to use for position stats (default: all but walk/sprint/turn)")
    p.add_argument("--mask", help="write a debug PNG of the kilt mask on the middle frame")
    p.add_argument("--per-frame", action="store_true")
    p = sub.add_parser("release", parents=[shared],
                       help="let go of keys a killed run left held down (needs --granted, unless --dry-run)")
    p.add_argument("--dry-run", action="store_true", help="list them, send nothing")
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
        a.scale = 2 if a.cmd == "run" and getattr(a, "script", None) == "kilt-motion" else 1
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
                "run": cmd_run, "hem": cmd_hem, "release": cmd_release}[a.cmd](a)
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
