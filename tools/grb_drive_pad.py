"""grb_drive_pad.py — a virtual Xbox 360 pad on the ViGEm bus, for the harness (opt-in).

Why: GRB takes keyboard input only from the front, and then not reliably (meta/notes-harness-input.md
§1.7). An XInput pad is polled, not routed by focus, so GRB *might* read one in the background. This
module is the pad. Live result (SylDesk, 2026-12-03, notes §1.8): GRB reads it only while GRB is in
front. That was 4 in-front runs out of 4; a background run moved nothing. `grb_drive.py run --script
kilt-motion --input pad` drives the kilt test with it (notes §1.9).

How: stdlib + ctypes, straight to the ViGEmBus driver's IOCTLs. It follows the protocol of
nefarius/ViGEmClient (vigem_connect, vigem_target_add, vigem_target_x360_update,
vigem_target_remove; MIT, archived 2023), so no ViGEmClient.dll is needed. Needs the ViGEmBus driver
installed (1.17 or later for the ready wait; SylDesk has 1.21.442.0).

Safety: a pad belongs to the bus handle that plugged it, and the driver unplugs it when that handle
closes, including when the process is killed. `--selftest` checks that with a kill round, so a
killed run can't leave a stick deflected or a button held. Pad.close() (also atexit) sends a neutral
report before it unplugs.

Usage:
  python tools/grb_drive_pad.py probe        # is the bus there and compatible? nothing is plugged
  python tools/grb_drive_pad.py --selftest   # plugs a pad for a few seconds: neutral and
                                             # sub-deadzone values only, then a kill round
Output: one JSON object on stdout. Exit 0 ok, 1 a check failed, 3 no bus, 4 internal error.
"""
import atexit
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import sys
import time

VERSION = "1"
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
cfg = ctypes.WinDLL("cfgmgr32")


class GUID(ctypes.Structure):
    _fields_ = [("Data1", wt.DWORD), ("Data2", wt.WORD), ("Data3", wt.WORD), ("Data4", ctypes.c_ubyte * 8)]


# {96E42B22-F5E9-42F8-B043-ED0F932F014F} GUID_DEVINTERFACE_BUSENUM_VIGEM
BUS_GUID = GUID(0x96E42B22, 0xF5E9, 0x42F8, (ctypes.c_ubyte * 8)(0xB0, 0x43, 0xED, 0x0F, 0x93, 0x2F, 0x01, 0x4F))
VIGEM_COMMON_VERSION = 0x0001


def _ctl(function, access):
    """CTL_CODE(FILE_DEVICE_BUS_EXTENDER, function, METHOD_BUFFERED, access)."""
    return (0x2A << 16) | (access << 14) | (function << 2)


_W, _RW = 2, 3                                           # FILE_WRITE_DATA, FILE_READ_DATA | FILE_WRITE_DATA
IOCTL_PLUGIN = _ctl(0x801, _W)
IOCTL_UNPLUG = _ctl(0x802, _W)
IOCTL_CHECK_VERSION = _ctl(0x803, _W)
IOCTL_WAIT_READY = _ctl(0x804, _W)
IOCTL_XUSB_SUBMIT = _ctl(0x801 + 0x201, _W)
IOCTL_XUSB_USER_INDEX = _ctl(0x801 + 0x206, _RW)

BUTTONS = {"UP": 0x0001, "DOWN": 0x0002, "LEFT": 0x0004, "RIGHT": 0x0008, "START": 0x0010, "BACK": 0x0020,
           "LS": 0x0040, "RS": 0x0080, "LB": 0x0100, "RB": 0x0200, "GUIDE": 0x0400,
           "A": 0x1000, "B": 0x2000, "X": 0x4000, "Y": 0x8000}


class _SizeSerial(ctypes.Structure):                     # VIGEM_UNPLUG_TARGET, VIGEM_WAIT_DEVICE_READY
    _fields_ = [("Size", wt.ULONG), ("SerialNo", wt.ULONG)]


class _CheckVersion(ctypes.Structure):
    _fields_ = [("Size", wt.ULONG), ("Version", wt.ULONG)]


class _PlugIn(ctypes.Structure):
    _fields_ = [("Size", wt.ULONG), ("SerialNo", wt.ULONG), ("TargetType", ctypes.c_int),
                ("VendorId", wt.USHORT), ("ProductId", wt.USHORT)]


class XusbReport(ctypes.Structure):
    _fields_ = [("wButtons", wt.USHORT), ("bLeftTrigger", ctypes.c_ubyte), ("bRightTrigger", ctypes.c_ubyte),
                ("sThumbLX", ctypes.c_short), ("sThumbLY", ctypes.c_short),
                ("sThumbRX", ctypes.c_short), ("sThumbRY", ctypes.c_short)]


class _Submit(ctypes.Structure):
    _fields_ = [("Size", wt.ULONG), ("SerialNo", wt.ULONG), ("Report", XusbReport)]


class _UserIndex(ctypes.Structure):
    _fields_ = [("Size", wt.ULONG), ("SerialNo", wt.ULONG), ("UserIndex", wt.ULONG)]


class _Overlapped(ctypes.Structure):
    _fields_ = [("Internal", ctypes.c_size_t), ("InternalHigh", ctypes.c_size_t), ("Offset", wt.DWORD),
                ("OffsetHigh", wt.DWORD), ("hEvent", wt.HANDLE)]


k32.CreateFileW.restype = wt.HANDLE
k32.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID, wt.DWORD, wt.DWORD, wt.HANDLE]
k32.DeviceIoControl.restype = wt.BOOL
k32.DeviceIoControl.argtypes = [wt.HANDLE, wt.DWORD, wt.LPVOID, wt.DWORD, wt.LPVOID, wt.DWORD,
                                ctypes.POINTER(wt.DWORD), ctypes.POINTER(_Overlapped)]
k32.GetOverlappedResult.restype = wt.BOOL
k32.GetOverlappedResult.argtypes = [wt.HANDLE, ctypes.POINTER(_Overlapped), ctypes.POINTER(wt.DWORD), wt.BOOL]
k32.CancelIoEx.restype = wt.BOOL
k32.CancelIoEx.argtypes = [wt.HANDLE, ctypes.POINTER(_Overlapped)]
k32.CreateEventW.restype = wt.HANDLE
k32.CreateEventW.argtypes = [wt.LPVOID, wt.BOOL, wt.BOOL, wt.LPCWSTR]
k32.WaitForSingleObject.restype = wt.DWORD
k32.WaitForSingleObject.argtypes = [wt.HANDLE, wt.DWORD]
k32.CloseHandle.argtypes = [wt.HANDLE]
cfg.CM_Get_Device_Interface_List_SizeW.argtypes = [ctypes.POINTER(wt.ULONG), ctypes.POINTER(GUID), wt.LPCWSTR,
                                                   wt.ULONG]
cfg.CM_Get_Device_Interface_ListW.argtypes = [ctypes.POINTER(GUID), wt.LPCWSTR, wt.LPWSTR, wt.ULONG, wt.ULONG]
INVALID_HANDLE = wt.HANDLE(-1).value
ERROR_IO_PENDING, ERROR_INVALID_PARAMETER, ERROR_DEVICE_NOT_CONNECTED = 997, 87, 1167


class PadError(Exception):
    def __init__(self, kind, reason):
        super().__init__(reason)
        self.kind, self.reason = kind, reason


def bus_paths():
    """The ViGEm bus's device-interface paths (present devices only)."""
    n = wt.ULONG(0)
    if cfg.CM_Get_Device_Interface_List_SizeW(ctypes.byref(n), ctypes.byref(BUS_GUID), None, 0) != 0 or n.value < 2:
        return []
    buf = ctypes.create_unicode_buffer(n.value)
    if cfg.CM_Get_Device_Interface_ListW(ctypes.byref(BUS_GUID), None, buf, n.value, 0) != 0:
        return []
    return [p for p in ctypes.wstring_at(ctypes.addressof(buf), n.value).split("\0") if p]


class Pad:
    """One virtual Xbox 360 pad. Plug, send reports, close (neutral first, then unplug)."""

    def __init__(self):
        self.h, self.serial, self.path, self.index = None, None, None, None
        for p in bus_paths():
            h = k32.CreateFileW(p, 0xC0000000, 3, None, 3, 0x80 | 0x20000000 | 0x80000000 | 0x40000000, None)
            if h in (None, INVALID_HANDLE):
                continue
            self.h = h
            ok, err = self._io(IOCTL_CHECK_VERSION, _CheckVersion(ctypes.sizeof(_CheckVersion), VIGEM_COMMON_VERSION))
            if ok:
                self.path = p
                break
            k32.CloseHandle(h)
            self.h = None
        if self.h is None:
            raise PadError("no_bus", "no compatible ViGEm bus found (is ViGEmBus installed and running?)")
        atexit.register(self.close)

    def _io(self, code, inp, out=None, timeout_ms=3000):
        ov = _Overlapped()
        ov.hEvent = k32.CreateEventW(None, True, False, None)
        try:
            ok = k32.DeviceIoControl(self.h, code, ctypes.byref(inp), ctypes.sizeof(inp),
                                     ctypes.byref(out) if out is not None else None,
                                     ctypes.sizeof(out) if out is not None else 0, None, ctypes.byref(ov))
            if not ok:
                err = ctypes.get_last_error()
                if err != ERROR_IO_PENDING:
                    return False, err
            if k32.WaitForSingleObject(ov.hEvent, timeout_ms) != 0:
                k32.CancelIoEx(self.h, ctypes.byref(ov))
                k32.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(wt.DWORD()), True)
                return False, "timeout"
            n = wt.DWORD()
            if k32.GetOverlappedResult(self.h, ctypes.byref(ov), ctypes.byref(n), False):
                return True, 0
            return False, ctypes.get_last_error()
        finally:
            k32.CloseHandle(ov.hEvent)

    def plug(self, tries=64):
        """Plug an Xbox 360 pad (045E:028E) in the first free serial, wait until it takes reports, and
        bring it to a verified neutral. Returns the XInput slot (0-3).

        Verified on SylDesk (ViGEmBus 1.21.442.0): a fresh pad reads as sticks (-3356, -1869) and
        (-3255, -848) through XInput, every time, and all-zero reports don't change that; one non-zero
        report followed by neutral does. So plug() nudges (LX = 1, far inside any deadzone), sends
        neutral, and checks that XInput reads all zero, or unplugs and raises."""
        for s in range(1, tries + 1):
            ok, err = self._io(IOCTL_PLUGIN, _PlugIn(ctypes.sizeof(_PlugIn), s, 0, 0x045E, 0x028E))
            if not ok:
                continue
            self.serial = s
            ok, err = self._io(IOCTL_WAIT_READY, _SizeSerial(ctypes.sizeof(_SizeSerial), s), timeout_ms=5000)
            if not ok and err != ERROR_INVALID_PARAMETER:         # pre-1.17 drivers have no ready wait
                self.unplug()
                raise PadError("pad_not_ready", f"the pad on serial {s} never reported ready ({err})")
            self.index = self.user_index()
            if self.index is None:
                self.unplug()
                raise PadError("no_xinput_slot", "the pad never showed up in XInput")
            self.send(lx=1)
            time.sleep(0.02)
            self.send()
            end = time.perf_counter() + 1.0
            while xinput_read(self.index)[1] != NEUTRAL and time.perf_counter() < end:
                time.sleep(0.01)
            if xinput_read(self.index)[1] != NEUTRAL:
                self.unplug()
                raise PadError("not_neutral", "the pad would not settle to neutral")
            return self.index
        raise PadError("no_free_slot", f"no free serial in 1..{tries}")

    def user_index(self, timeout=3.0):
        """XInput's slot (0-3) for this pad, once Windows has assigned one and XInput answers on it;
        None if that never happens. (The bus knows the slot a moment before XInputGetState does.)"""
        end = time.perf_counter() + timeout
        while time.perf_counter() < end:
            q = _UserIndex(ctypes.sizeof(_UserIndex), self.serial, 0)
            ok, _err = self._io(IOCTL_XUSB_USER_INDEX, q, q, timeout_ms=1000)
            if ok and q.UserIndex < 4 and xinput_read(q.UserIndex)[0]:
                return q.UserIndex
            time.sleep(0.05)
        return None

    def send(self, buttons=0, lt=0, rt=0, lx=0, ly=0, rx=0, ry=0):
        """Submit one report. Buttons: an int mask or names ("A", "LB", ...); sticks -32768..32767."""
        if self.serial is None:
            raise PadError("not_plugged", "send before plug")
        if not isinstance(buttons, int):
            buttons = sum(BUTTONS[b.upper()] for b in buttons)

        def st(v):
            return max(-32768, min(32767, int(v)))

        def tr(v):
            return max(0, min(255, int(v)))
        r = XusbReport(buttons & 0xFFFF, tr(lt), tr(rt), st(lx), st(ly), st(rx), st(ry))
        ok, err = self._io(IOCTL_XUSB_SUBMIT, _Submit(ctypes.sizeof(_Submit), self.serial, r))
        if not ok:
            raise PadError("report_failed", f"the bus refused a report ({err})")

    def unplug(self):
        if self.serial is None:
            return True
        ok, _err = self._io(IOCTL_UNPLUG, _SizeSerial(ctypes.sizeof(_SizeSerial), self.serial))
        self.serial = None
        return ok

    def close(self):
        if self.h is None:
            return
        try:
            if self.serial is not None:
                try:
                    self.send()                       # neutral before it goes
                except PadError:
                    pass
                self.unplug()
        finally:
            k32.CloseHandle(self.h)
            self.h = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# --------------------------------------------------------------------------- XInput, to read it back

class XinputGamepad(ctypes.Structure):
    _fields_ = [("wButtons", wt.WORD), ("bLeftTrigger", ctypes.c_ubyte), ("bRightTrigger", ctypes.c_ubyte),
                ("sThumbLX", ctypes.c_short), ("sThumbLY", ctypes.c_short),
                ("sThumbRX", ctypes.c_short), ("sThumbRY", ctypes.c_short)]


class XinputState(ctypes.Structure):
    _fields_ = [("dwPacketNumber", wt.DWORD), ("Gamepad", XinputGamepad)]


def _xinput():
    for name in ("xinput1_4", "xinput9_1_0"):
        try:
            f = ctypes.WinDLL(name).XInputGetState
        except (OSError, AttributeError):
            continue
        f.restype, f.argtypes = wt.DWORD, [wt.DWORD, ctypes.POINTER(XinputState)]
        return f
    return None


def xinput_read(i):
    """(connected, dict of the pad's values) for XInput slot i."""
    f = _xinput()
    s = XinputState()
    if f is None or f(i, ctypes.byref(s)) != 0:
        return False, None
    g = s.Gamepad
    return True, {"buttons": g.wButtons, "lt": g.bLeftTrigger, "rt": g.bRightTrigger, "lx": g.sThumbLX,
                  "ly": g.sThumbLY, "rx": g.sThumbRX, "ry": g.sThumbRY}


NEUTRAL = dict.fromkeys(("buttons", "lt", "rt", "lx", "ly", "rx", "ry"), 0)


def xinput_slots():
    return [i for i in range(4) if xinput_read(i)[0]]


# --------------------------------------------------------------------------- selftest

SUB_DEADZONE = {"lx": 1200, "lt": 10}        # under XInput's own deadzones (7849 stick, 30 trigger)
PROBE_BUTTONS = ("A", "B", "START", "LS")      # the buttons GRB has been sent live (title, crouch, menu, sprint)


def game_running():
    """Is GRB up? Then the selftest sends no button: a real button bit would reach it once it is in front."""
    try:
        out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return True                              # can't tell: assume it is
    names = {line.split('","')[0].strip('"').lower() for line in out.splitlines() if line.strip()}
    return bool(names & {"grb.exe", "grb_vulkan.exe"})


def selftest():
    checks = []

    def ok(name, cond, **d):
        checks.append(dict(name=name, ok=bool(cond), **d))

    ok("ioctl codes match ViGEmClient's", (IOCTL_PLUGIN, IOCTL_XUSB_SUBMIT, IOCTL_XUSB_USER_INDEX)
       == (0x2AA004, 0x2AA808, 0x2AE81C) and ctypes.sizeof(_Submit) == 20 and ctypes.sizeof(_PlugIn) == 16)
    before = xinput_slots()
    with Pad() as p:
        idx = p.plug()
        ok("plugged, and XInput gives it a new slot", idx is not None and idx not in before, serial=p.serial,
           index=idx, slots_before=before)
        got0 = xinput_read(idx)[1]
        ok("plug() leaves it at a verified neutral (a fresh pad isn't: see Pad.plug)", got0 == NEUTRAL, got=got0)
        p.send(**SUB_DEADZONE)
        time.sleep(0.05)
        got = xinput_read(idx)[1] if idx is not None else None
        ok("a sub-deadzone report reads back exactly", got and got["lx"] == 1200 and got["lt"] == 10, got=got)
        p.send()
        if game_running():
            ok("buttons: skipped, GRB is running (a button bit would reach it in front)", True, skipped=True)
        else:
            p.send(buttons=list(PROBE_BUTTONS))
            time.sleep(0.05)
            gb = xinput_read(idx)[1] if idx is not None else None
            want = sum(BUTTONS[b] for b in PROBE_BUTTONS)
            p.send()
            ok("buttons read back as XINPUT_GAMEPAD_* bits (A, B, START, LS)", gb and gb["buttons"] == want,
               want=hex(want), got=hex(gb["buttons"]) if gb else None)
    time.sleep(0.3)
    ok("close unplugs: the slot is gone", idx is not None and not xinput_read(idx)[0], slots_after=xinput_slots())

    # kill round: a child plugs and holds a sub-deadzone value; killing it must unplug the pad
    child = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--child-hold"], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, text=True)
    try:
        line = child.stdout.readline()
        cidx = json.loads(line).get("index") if line.strip() else None
        held = xinput_read(cidx)[1] if cidx is not None else None
        child.kill()
        child.wait(5)
        t0 = time.perf_counter()
        while cidx is not None and xinput_read(cidx)[0] and time.perf_counter() - t0 < 3.0:
            time.sleep(0.02)
        gone = cidx is not None and not xinput_read(cidx)[0]
        ok("a killed process's pad is unplugged by the driver", held and held["lx"] == 1200 and gone,
           index=cidx, held=held, gone_after_s=round(time.perf_counter() - t0, 2))
    finally:
        if child.poll() is None:
            child.kill()
    return checks


def child_hold():
    p = Pad()
    idx = p.plug()
    p.send(**SUB_DEADZONE)
    print(json.dumps({"index": idx}), flush=True)
    time.sleep(30)                                    # killed long before this


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        if argv[:1] == ["--child-hold"]:
            child_hold()
            return 0
        if argv[:1] == ["probe"]:
            paths = bus_paths()
            p = Pad()
            res = {"ok": True, "bus": p.path, "buses": len(paths), "xinput_slots": xinput_slots()}
            p.close()
        elif argv[:1] == ["--selftest"]:
            checks = selftest()
            res = {"ok": all(c["ok"] for c in checks), "checks": checks}
        else:
            print(__doc__, file=sys.stderr)
            return 2
        print(json.dumps(dict(tool="grb_drive_pad", version=VERSION, **res), indent=1))
        return 0 if res["ok"] else 1
    except PadError as e:
        print(json.dumps({"tool": "grb_drive_pad", "ok": False, "error": e.reason, "kind": e.kind}, indent=1))
        return 3 if e.kind == "no_bus" else 1
    except Exception as e:  # noqa: BLE001 - reported
        print(json.dumps({"tool": "grb_drive_pad", "ok": False, "error": repr(e), "kind": "internal"}, indent=1))
        return 4


if __name__ == "__main__":
    sys.exit(main())
