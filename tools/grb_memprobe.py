#!/usr/bin/env python3
"""
grb_memprobe.py - a READ-ONLY memory probe for a running Ghost Recon Breakpoint.

Layer 3 of the in-game test harness (see meta/notes-harness-memory.md). It turns a
cloth test's outcome into a number: for the worn Tactical Kilt it finds the cloth
simulation's particle buffer in GRB's memory and reports how far the hem hangs
below the waist, over time. Lane 2A STEP 1 reverses the kilt's gravity, so the
number separates "hem hangs" (ratio to rest ~1) from "hem rides up" (ratio well
below 1, negative once the hem passes the waist).

    python grb_memprobe.py --selftest                    # no game needed
    python grb_memprobe.py fingerprint                   # the kilt values it looks for
    python grb_memprobe.py kilt --seconds 10 --pid P     # needs GRB running, kilt worn
    python grb_memprobe.py kilt --locate-only --pretty   # recon: where is it, which cloths run?
    python grb_memprobe.py asset [--cloth F.data] [--instance]   # which cloth data did it load?
    python grb_memprobe.py slots [--v 262] [--seconds 20]          # what pins each cloth's particles?
    python grb_memprobe.py regions                       # recon helpers ...
    python grb_memprobe.py scan --hex "53 69 6d 5f ?? 50" | --ascii S | --utf16 S
                                | --f32 X,Y,Z [--tol T] | --u64 N | --u32 N
                                | --ptr ADDR [--window N]
    python grb_memprobe.py read ADDR [--len N] [--as hex|f32|u32|u64]
    python grb_memprobe.py chain BASE OFF1 OFF2 ...      # [[BASE+OFF1]+OFF2]...
    python grb_memprobe.py watch ADDR [--as f32] [--count N] [--seconds S] [--hz H]
    python grb_memprobe.py hot [--passes 3] [--interval 0.25]
    python grb_memprobe.py ps

ADDR / BASE accept 0x-hex, decimal, or MODULE+0xOFF (e.g. GRB.exe+0x5a3b10).
The target is GRB.exe or GRB_vulkan.exe unless --pid or --name says otherwise.

READ-ONLY, BY CONSTRUCTION:
  * The only process right ever requested is PROCESS_VM_READ | PROCESS_QUERY_INFORMATION.
  * The only kernel32 calls are OpenProcess, VirtualQueryEx, ReadProcessMemory,
    K32QueryWorkingSetEx, K32EnumProcessModulesEx/GetModuleBaseNameW/GetModuleInformation,
    the Toolhelp process list, CloseHandle and the Job Object calls that cap THIS
    process. Nothing writes to, protects, or starts code in another process; the
    selftest checks this file's own source for it.
  * By default only pages already resident in the target's working set are read
    (K32QueryWorkingSetEx), so a scan never pages the game's memory back in.
    --all-pages turns that off.
  * Every read first checks, region by region, that the span is committed, readable
    and holds NO guard page: reading a PAGE_GUARD page from outside can clear the
    guard, and a thread whose stack guard is gone crashes later.
  * This process caps itself with a Job Object (default 1536 MB, --mem-mb), and
    reads in 8 MB chunks; it never buffers the whole target.

OUTPUT CONTRACT (for the harness): every command prints ONE JSON object on stdout
(diagnostics go to stderr). Keys always present: tool, contract (1), cmd, ok,
error, pid, run_dir, granted. Non-finite floats are written as null.
Exit codes: 0 ok; 1 ran but found nothing / a check failed; 2 usage error;
3 no target process or access denied (or the game exited mid-run); 4 internal error.

THE KILT LOCATOR (`kilt`). The fingerprint comes from the vanilla cloth resources
(decoded with motioncloth.py): per cloth LOD the particle count V, the rest
positions (section 4363 ClothVerticesCurrentPosition, Vector4[]), and the
triangles (section 4371). Seen live on 2026-12-03 (GRB.exe DX11, build 7793716):
each simulated cloth is an object whose first qword points at GRB.exe+0x4B28850
(a vtable), then (1, V), then five {ptr, count} slots; slot 0 is the particle
buffer: Vector4[] in cloth-local space, Z up. One pass over resident private
read-write memory looks for:
  L0 "vtable" - that vtable pointer, only if the running image's own
                "ChangeList:" string reads 7793716 and the RVA still points at a
                vtable into GRB.exe's code (another build skips L0); then the
                slots of each instance whose V matches. Slot 0 is preferred.
                Sampling re-reads the slot pointer and re-checks the instance's
                vtable every sample (a torn-down instance counts as instance_lost).
                Verified across two launches of build 7793716.
  L2 "header" - the u64 just before the buffer: its byte size + 0x13.
Every hit is checked for the cloth's SHAPE (waist particles rigid within 15 %,
mesh edges within 0.4-1.6 x rest; translation/rotation-free), then read twice:
"live" (changing), "static", or "rest_copy" (the loaded resource, not the sim).
Fallbacks when nothing live turns up: L3 "geo" (--geometric), every aligned
offset of pages that keep changing, layouts aos16/soa8x4/soa4x4 (+aos12, soa8x3
with --layouts); L1 "wlane" (--wlane), the male rest file's w = -1 flags (junk
in GRB: kept for offline tests). Default: LOD0 fingerprints only (--lod all).
Only static copies found -> exit 1 (--allow-static samples them anyway).
--ready-file PATH is written once the buffer is found and a valid sample is read.
See meta/notes-harness-memory.md for what is verified and what is inferred.

WHICH DATA LOADED (`asset`). GRB keeps each cloth LOD's decompressed package
resident as raw bytes (verified from launch 1: the body name and the rest pose sat
exactly their payload distance apart). `asset` finds each LOD's body name (section
513) in resident memory, reads the package around it, and diffs it byte by byte
against a reference cloth .data: every differing byte range is named by section.
It also reads every gravity field (section 4357 at +2, section 4398 at +0) and
reports its top byte: c1 for (0,0,-10), 41 for (0,0,+10). --instance also dumps
each matching cloth-instance object (0x200 B) and what its pointers point at
(0x100 B each) into the run file, listing gravity-like float triples it sees.

WHAT PINS A CLOTH (`slots`). Each cloth instance holds five {ptr, count} buffer slots.
Slot 0 is the particle positions; slot 1 sat within 1 mm of it (the previous frame,
inferred); slot 3 (V entries) sat 1-14 mm from it on the kilt, whatever gravity's sign
(the skinned target, inferred). `slots` samples slots 0, 1 and 3 of every instance (or
--v / --instance) and keeps, per particle, the largest and mean |slot0 - slot3| and the
largest |slot0 - slot1|, plus every non-zero w lane. With a reference cloth (--cloth;
default the staged vanilla kilt) it matches each instance to a cloth LOD (V, then the
scalar at +0xBC) and reports, per rest-height band and per per-vertex kind (sections
4529/4531/4532: value = byte * Scale + Offset), how far the particles stray from slot 3.
A tick whose median particle sits over 0.10 m from both slot 1 and the last good tick is a
torn read of slot 0 (glitch_ticks) and is dropped; the per-particle maximum reported is the
two-tick-confirmed one (W5's background read had single ticks up to 1.6 m off).
--instances-from <memprobe_kilt.json> reuses the instances a kilt run on the same pid
found (its cloth_instances), so sampling starts within a second instead of after a
~45 s search; --ready-file is written once a sample is valid, as for kilt.

ONE PROBE CALL FOR A RUN. The harness's in_world has one probe step, so `kilt` can carry the
other reads: --slots samples slots 0, 1 and 3 of the instances its locate found on the same
ticks as the hem (a `slots` block, as `slots` reports it), and --asset-cloth F (repeatable)
runs the which-data-loaded diff after sampling (an `asset` block; it stops once every
reference has a framed copy). The verdict path, stats.ratio_to_rest, is unchanged.

Stdlib + ctypes only. Windows only (it reads another Windows process).
"""
import sys, os, re, json, time, math, struct, zlib, argparse, subprocess, threading

_HERE = os.path.dirname(os.path.abspath(__file__))

TOOL = "grb_memprobe"
OK, NOT_FOUND, USAGE, NO_PROCESS, INTERNAL = 0, 1, 2, 3, 4

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
ACCESS = PROCESS_VM_READ | PROCESS_QUERY_INFORMATION      # the ONLY rights this tool asks for

MEM_COMMIT = 0x1000
MEM_PRIVATE, MEM_MAPPED, MEM_IMAGE = 0x20000, 0x40000, 0x1000000
TYPE_NAMES = {MEM_PRIVATE: "private", MEM_MAPPED: "mapped", MEM_IMAGE: "image"}
PAGE_NOACCESS, PAGE_GUARD = 0x01, 0x100
READABLE = {0x02, 0x04, 0x08, 0x20, 0x40, 0x80}
WRITABLE = {0x04, 0x08, 0x40, 0x80}
PAGE = 4096
CHUNK = 8 << 20
DEFAULT_NAMES = ("GRB.exe", "GRB_vulkan.exe")

# The vanilla kilt cloths as staged on SylDesk (lane 2A, 2026-11-30). On another
# machine pass --cloth (a cloth .data or ATK's unpacked .Cloth) or --fingerprint.
KILT_IDS = {1733659004601: "male (TP_Pants_Tactical_Kilt)",
            1733659031182: "female (FTP_Pants_Tactical_Kilt)"}
DEFAULT_KILT_CLOTHS = [
    r"D:\GRB_Backups\2026-11-30_lane2a\source\DataPC.forge\1733659004601_-_Cloth_0X193A6210EB9.data",
    r"D:\GRB_Backups\2026-11-30_lane2a\source\DataPC.forge\1733659031182_-_Cloth_FTP_Kilt.data",
]
DEFAULT_OODLE = [r"H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint\oo2core_7_win64.dll",
                 r"D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint\oo2core_7_win64.dll"]

# Particle-buffer layouts the geometric search knows: (lanes per block, components).
# Component c of particle i sits at float index (i//L)*L*C + c*L + i%L.
LAYOUTS = {"aos16": (1, 4), "aos12": (1, 3), "soa8x4": (8, 4), "soa8x3": (8, 3), "soa4x4": (4, 4)}
LAYOUT_STEP = {"aos16": 4, "aos12": 1, "soa8x4": 4, "soa8x3": 4, "soa4x4": 4}   # alignment, in floats (16 B = SSE)
DEFAULT_GEO_LAYOUTS = ("aos16", "soa8x4", "soa4x4")

# The u64 just before each of GRB's kilt particle buffers (5/5 in the first live launch,
# 2026-12-03) was the buffer's byte size + 0x13: 0x1113 for 272 x 16, 0x1073 for 262 x 16.
# Read as an allocator header (inferred). The fast locator searches for it.
HEADER_FLAGS = 0x13

# Every simulated cloth in GRB is an object whose first qword is this vtable (live,
# 2026-12-03, build ChangeList 7793716 / E450_1.24, GRB.exe DX11): +0x08 u32 1, +0x0C u32 V
# (particles), then five {u64 ptr, u32 count} slots, 16 B apart - three of V rounded up to
# 16, two of V. Slot 0 holds the particle positions (Vector4[], cloth-local, Z up). The RVA
# is build-specific: the probe checks that it still points at a vtable into GRB.exe's code
# and otherwise falls back to the header search.
CLOTH_VTABLE_RVA = {"grb.exe": 0x4B28850}
CLOTH_VTABLE_CL = 7793716          # the ChangeList the RVA above was read from (live, 2026-12-03)
# The build string's file offset in each exe at that ChangeList (docs/15: static read, 2026-10-13).
BUILD_STRING_FILE_OFF = {"grb.exe": 0x50A8F90, "grb_vulkan.exe": 0x50C6BA0}
CONTRACT = 1

RIGID_TOL = 0.15          # waist particles: |d/d_rest - 1| below this
RIGID_PASS = 0.8          # ... for this share of the waist pairs
EDGE_BAND = (0.4, 1.6)    # every mesh edge: d/d_rest inside this band
EDGE_PASS = 0.85          # ... for this share of the edges


class ProbeError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def hexaddr(a):
    return None if a is None else f"0x{a:x}"


# =========================================================================== RAM cap

def memory_cap(mb):
    """Put THIS process in a Job Object with a hard per-process memory limit."""
    if os.name != "nt" or not mb:
        return None
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_longlong), ("b", ctypes.c_longlong), ("LimitFlags", wintypes.DWORD),
                    ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wintypes.DWORD),
                    ("f", ctypes.c_size_t), ("g", wintypes.DWORD), ("h", wintypes.DWORD)]

    class Ext(ctypes.Structure):
        _fields_ = [("Basic", Basic), ("IoInfo", ctypes.c_ulonglong * 6),
                    ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                    ("PeakProcess", ctypes.c_size_t), ("PeakJob", ctypes.c_size_t)]

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.GetCurrentProcess.restype = wintypes.HANDLE
    job = k.CreateJobObjectW(None, None)
    info = Ext()
    info.Basic.LimitFlags = 0x100                         # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    info.ProcessMemoryLimit = int(mb) << 20
    ok = (k.SetInformationJobObject(wintypes.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info))
          and k.AssignProcessToJobObject(wintypes.HANDLE(job), wintypes.HANDLE(k.GetCurrentProcess())))
    if not ok:
        log(f"warning: memory cap not applied (winerror {ctypes.get_last_error()})")
        return None
    memory_cap.job = job
    return mb


# =========================================================================== Win32 (read-only)

_W = None


def win():
    global _W
    if _W is None:
        if os.name != "nt":
            raise ProbeError(INTERNAL, "grb_memprobe reads a Windows process; run it on Windows")
        _W = _Win32()
    return _W


class _Win32:
    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes
        H, D, B = wintypes.HANDLE, wintypes.DWORD, wintypes.BOOL
        vp, sz = ctypes.c_void_p, ctypes.c_size_t

        class MBI(ctypes.Structure):
            _fields_ = [("BaseAddress", vp), ("AllocationBase", vp), ("AllocationProtect", D),
                        ("PartitionId", wintypes.WORD), ("RegionSize", sz), ("State", D),
                        ("Protect", D), ("Type", D)]

        class MODULEINFO(ctypes.Structure):
            _fields_ = [("lpBaseOfDll", vp), ("SizeOfImage", D), ("EntryPoint", vp)]

        class PE32(ctypes.Structure):
            _fields_ = [("dwSize", D), ("cntUsage", D), ("th32ProcessID", D),
                        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", D),
                        ("cntThreads", D), ("th32ParentProcessID", D), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", D), ("szExeFile", ctypes.c_wchar * 260)]

        self.MBI, self.MODULEINFO, self.PE32 = MBI, MODULEINFO, PE32
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k = k
        k.OpenProcess.argtypes = [D, B, D]
        k.OpenProcess.restype = H
        k.CloseHandle.argtypes = [H]
        k.ReadProcessMemory.argtypes = [H, vp, vp, sz, ctypes.POINTER(sz)]
        k.ReadProcessMemory.restype = B
        k.VirtualQueryEx.argtypes = [H, vp, ctypes.POINTER(MBI), sz]
        k.VirtualQueryEx.restype = sz
        k.K32QueryWorkingSetEx.argtypes = [H, vp, D]
        k.K32QueryWorkingSetEx.restype = B
        k.K32EnumProcessModulesEx.argtypes = [H, ctypes.POINTER(vp), D, ctypes.POINTER(D), D]
        k.K32EnumProcessModulesEx.restype = B
        k.K32GetModuleBaseNameW.argtypes = [H, vp, wintypes.LPWSTR, D]
        k.K32GetModuleBaseNameW.restype = D
        k.K32GetModuleInformation.argtypes = [H, vp, ctypes.POINTER(MODULEINFO), D]
        k.K32GetModuleInformation.restype = B
        k.GetExitCodeProcess.argtypes = [H, ctypes.POINTER(D)]
        k.GetExitCodeProcess.restype = B
        k.CreateToolhelp32Snapshot.argtypes = [D, D]
        k.CreateToolhelp32Snapshot.restype = H
        k.Process32FirstW.argtypes = [H, ctypes.POINTER(PE32)]
        k.Process32FirstW.restype = B
        k.Process32NextW.argtypes = [H, ctypes.POINTER(PE32)]
        k.Process32NextW.restype = B

    def processes(self):
        ct = self.ct
        snap = self.k.CreateToolhelp32Snapshot(0x2, 0)            # TH32CS_SNAPPROCESS
        if not snap or snap == ct.c_void_p(-1).value:
            raise ProbeError(INTERNAL, "CreateToolhelp32Snapshot failed")
        out = []
        try:
            e = self.PE32()
            e.dwSize = ct.sizeof(e)
            ok = self.k.Process32FirstW(snap, ct.byref(e))
            while ok:
                out.append({"pid": e.th32ProcessID, "name": e.szExeFile, "ppid": e.th32ParentProcessID})
                ok = self.k.Process32NextW(snap, ct.byref(e))
        finally:
            self.k.CloseHandle(snap)
        return out


class Region:
    __slots__ = ("base", "size", "protect", "type", "alloc_base")

    def __init__(self, base, size, protect, type_, alloc_base):
        self.base, self.size, self.protect, self.type, self.alloc_base = base, size, protect, type_, alloc_base

    def info(self):
        return {"base": hexaddr(self.base), "size": self.size, "protect": hex(self.protect),
                "type": TYPE_NAMES.get(self.type, hex(self.type))}


class Proc:
    """A read-only view of another process."""

    def __init__(self, pid):
        w = win()
        self.w, self.pid = w, pid
        self.h = w.k.OpenProcess(ACCESS, False, pid)
        if not self.h:
            err = w.ct.get_last_error()
            raise ProbeError(NO_PROCESS, f"OpenProcess(pid {pid}, VM_READ|QUERY_INFORMATION) failed: winerror {err}")
        self._buf = None
        self._mods = None

    def close(self):
        if self.h:
            self.w.k.CloseHandle(self.h)
            self.h = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def alive(self):
        code = self.w.wt.DWORD()
        return bool(self.w.k.GetExitCodeProcess(self.h, self.w.ct.byref(code))) and code.value == 259

    # ---- reading
    def safe_span(self, addr, n):
        """True if every page of [addr, addr+n) is committed, readable and NOT a guard page.
        Reading a PAGE_GUARD page from outside can clear the guard; a thread whose stack guard is gone
        crashes the next time its stack grows. So no read ever touches one (checked per region)."""
        ct, w = self.w.ct, self.w
        mbi = w.MBI()
        a, end = addr, addr + n
        while a < end:
            if not w.k.VirtualQueryEx(self.h, ct.c_void_p(a), ct.byref(mbi), ct.sizeof(mbi)):
                return False
            if (mbi.State != MEM_COMMIT or (mbi.Protect & 0xFF) not in READABLE
                    or (mbi.Protect & PAGE_GUARD) or not mbi.RegionSize):
                return False
            a = (mbi.BaseAddress or 0) + mbi.RegionSize
        return True

    def read(self, addr, n):
        """All-or-nothing read; None if any byte is unreadable, uncommitted or a guard page."""
        ct = self.w.ct
        if n <= 0:
            return b""
        if not self.safe_span(addr, n):
            return None
        if n > 2 * CHUNK:                  # a one-off big read: don't keep a buffer that size around
            buf = ct.create_string_buffer(n)
        else:
            if self._buf is None or len(self._buf) < n:
                self._buf = ct.create_string_buffer(max(n, 1 << 16))
            buf = self._buf
        got = ct.c_size_t(0)
        if not self.w.k.ReadProcessMemory(self.h, ct.c_void_p(addr), buf, n, ct.byref(got)) or got.value != n:
            return None
        return ct.string_at(buf, n)

    def read_runs(self, addr, n):
        """Read [addr, addr+n); on failure fall back to pages. Yields (addr, bytes) runs."""
        data = self.read(addr, n)
        if data is not None:
            yield addr, data
            return
        run_a, parts = None, []
        a, end = addr, addr + n
        while a < end:
            step = min(PAGE - (a % PAGE), end - a)
            d = self.read(a, step)
            if d is None:
                if parts:
                    yield run_a, b"".join(parts)
                run_a, parts = None, []
            else:
                if run_a is None:
                    run_a = a
                parts.append(d)
            a += step
        if parts:
            yield run_a, b"".join(parts)

    def u64(self, addr):
        d = self.read(addr, 8)
        return None if d is None else struct.unpack("<Q", d)[0]

    # ---- layout
    def regions(self, types=(MEM_PRIVATE, MEM_MAPPED, MEM_IMAGE), writable=False, max_region=None):
        ct, w = self.w.ct, self.w
        mbi = w.MBI()
        out, addr = [], 0
        while addr < (1 << 47):
            if not w.k.VirtualQueryEx(self.h, ct.c_void_p(addr), ct.byref(mbi), ct.sizeof(mbi)):
                break
            base = mbi.BaseAddress or 0
            size = mbi.RegionSize
            if size == 0:
                break
            prot = mbi.Protect & 0xFF
            if (mbi.State == MEM_COMMIT and prot in READABLE and not (mbi.Protect & PAGE_GUARD)
                    and mbi.Type in types and (not writable or prot in WRITABLE)
                    and (max_region is None or size <= max_region)):
                out.append(Region(base, size, mbi.Protect, mbi.Type, mbi.AllocationBase or 0))
            addr = base + size
        return out

    def region_of(self, addr):
        ct, w = self.w.ct, self.w
        mbi = w.MBI()
        if not w.k.VirtualQueryEx(self.h, ct.c_void_p(addr), ct.byref(mbi), ct.sizeof(mbi)):
            return None
        return Region(mbi.BaseAddress or 0, mbi.RegionSize, mbi.Protect, mbi.Type, mbi.AllocationBase or 0)

    def resident_runs(self, addr, n):
        """Runs of [addr, addr+n) whose pages are in the target's working set."""
        ct = self.w.ct
        first = addr - addr % PAGE
        npages = (addr + n - first + PAGE - 1) // PAGE
        arr = (ct.c_uint64 * (2 * npages))()
        for i in range(npages):
            arr[2 * i] = first + i * PAGE
        if not self.w.k.K32QueryWorkingSetEx(self.h, arr, ct.sizeof(arr)):
            return [(addr, n)]                       # can't tell: read it all
        runs, start = [], None
        for i in range(npages):
            valid = arr[2 * i + 1] & 1
            if valid and start is None:
                start = i
            elif not valid and start is not None:
                runs.append((start, i))
                start = None
        if start is not None:
            runs.append((start, npages))
        out = []
        for s, e in runs:
            a = max(addr, first + s * PAGE)
            b = min(addr + n, first + e * PAGE)
            if b > a:
                out.append((a, b - a))
        return out

    def modules(self):
        if self._mods is not None:
            return self._mods
        ct, wt, k = self.w.ct, self.w.wt, self.w.k
        need = wt.DWORD()
        arr = (ct.c_void_p * 2048)()
        if not k.K32EnumProcessModulesEx(self.h, arr, ct.sizeof(arr), ct.byref(need), 3):
            self._mods = []
            return self._mods
        mods = []
        for i in range(min(need.value // ct.sizeof(ct.c_void_p), 2048)):
            hm = arr[i]
            name = ct.create_unicode_buffer(260)
            k.K32GetModuleBaseNameW(self.h, hm, name, 260)
            mi = self.w.MODULEINFO()
            k.K32GetModuleInformation(self.h, hm, ct.byref(mi), ct.sizeof(mi))
            mods.append({"name": name.value, "base": mi.lpBaseOfDll or 0, "size": mi.SizeOfImage})
        self._mods = mods
        return mods

    def module_of(self, addr):
        for m in self.modules():
            if m["base"] <= addr < m["base"] + m["size"]:
                return f"{m['name']}+0x{addr - m['base']:x}"
        return None

    def parse_addr(self, s):
        s = str(s).strip()
        if "+" in s and not s.lower().startswith("0x"):
            mod, off = s.rsplit("+", 1)
            for m in self.modules():
                if m["name"].lower() == mod.strip().lower():
                    return m["base"] + int(off, 0)
            raise ProbeError(USAGE, f"module {mod!r} not loaded in pid {self.pid}")
        return parse_int(s)


def parse_int(s):
    s = str(s).strip()
    try:
        return int(s, 0)
    except ValueError:
        try:
            return int(s, 16)                        # CE habit: bare hex
        except ValueError:
            raise ProbeError(USAGE, f"not an address or number: {s!r}")


def find_targets(names=DEFAULT_NAMES, pid=None):
    if pid is not None:
        return [{"pid": pid, "name": None}]
    want = {n.lower() for n in names}
    return [p for p in win().processes() if p["name"].lower() in want]


def open_target(args):
    names = [n.strip() for n in (args.name or ",".join(DEFAULT_NAMES)).split(",") if n.strip()]
    hits = find_targets(names, args.pid)
    if not hits:
        raise ProbeError(NO_PROCESS, f"no process named {', '.join(names)} is running")
    if len(hits) > 1:
        log(f"note: {len(hits)} matching processes; using pid {hits[0]['pid']}")
    return Proc(hits[0]["pid"])


def select_regions(proc, args, writable=None):
    types = {"private": MEM_PRIVATE, "mapped": MEM_MAPPED, "image": MEM_IMAGE}
    want = tuple(types[t] for t in args.types.split(",")) if getattr(args, "types", None) else (MEM_PRIVATE, MEM_IMAGE)
    if writable is None:
        writable = getattr(args, "writable", False)
    return proc.regions(want, writable=writable, max_region=getattr(args, "max_region", None))


# =========================================================================== scanning engine

def scan_regions(proc, regions, matchers, overlap=0, resident=True, chunk=CHUNK, deadline=None, stop=None):
    """Feed every readable chunk of `regions` to each matcher(addr, data, limit).
    A match starting at or past `limit` belongs to the next chunk (the overlap).
    stop(), if given, is asked after every chunk; True ends the scan (stopped_early)."""
    st = {"regions": len(regions), "bytes_read": 0, "bytes_skipped_nonresident": 0, "timed_out": False}
    if stop is not None:
        st["stopped_early"] = False
    for r in regions:
        off = 0
        while off < r.size:
            if deadline and time.time() > deadline:
                st["timed_out"] = True
                return st
            n = min(chunk, r.size - off)
            a = r.base + off
            ext = min(overlap, r.size - off - n)
            limit = a + n
            runs = proc.resident_runs(a, n + ext) if resident else [(a, n + ext)]
            st["bytes_skipped_nonresident"] += (n + ext) - sum(x[1] for x in runs)
            for ra, rn in runs:
                if ra >= limit:
                    continue
                for da, data in proc.read_runs(ra, rn):
                    st["bytes_read"] += len(data)
                    for m in matchers:
                        m(da, data, limit)
            off += n
            if stop is not None and stop():
                st["stopped_early"] = True
                return st
    return st


class Matcher:
    def __init__(self, name, align=1, max_hits=200):
        self.name, self.align, self.max_hits = name, align, max_hits
        self.hits, self.count = [], 0

    def add(self, addr, extra=None):
        self.count += 1
        if len(self.hits) < self.max_hits:
            self.hits.append(addr if extra is None else (addr, extra))

    def result(self):
        return {"name": self.name, "count": self.count, "truncated": self.count > len(self.hits),
                "hits": [hexaddr(h) if isinstance(h, int) else [hexaddr(h[0]), h[1]] for h in self.hits]}


class LiteralMatcher(Matcher):
    def __init__(self, name, needle, align=1, max_hits=200, delta=0):
        super().__init__(name, align, max_hits)
        self.needle, self.delta = needle, delta

    def __call__(self, base, data, limit):
        i = data.find(self.needle)
        while i >= 0:
            if base + i >= limit:
                break
            addr = base + i + self.delta
            if addr % self.align == 0:
                self.add(addr)
            i = data.find(self.needle, i + 1)


class RegexMatcher(Matcher):
    def __init__(self, name, rx, align=1, max_hits=200, delta=0, check=None):
        super().__init__(name, align, max_hits)
        self.rx, self.delta, self.check = rx, delta, check

    def __call__(self, base, data, limit):
        for m in self.rx.finditer(data):
            if base + m.start() >= limit:
                break
            addr = base + m.start() + self.delta
            if addr % self.align:
                continue
            if self.check is not None:
                extra = self.check(data, m.start() + self.delta, addr)
                if extra is False:
                    continue
                self.add(addr, None if extra is True else extra)
            else:
                self.add(addr)


def hex_pattern(s):
    """'48 8B ?? 05' -> (regex, length). ?? or ** is any byte."""
    toks = s.replace(",", " ").split()
    if len(toks) == 1 and len(toks[0]) > 2:                   # "488b??05"
        t = toks[0]
        toks = [t[i:i + 2] for i in range(0, len(t), 2)]
    parts = []
    for t in toks:
        if t in ("??", "**", "?"):
            parts.append(b".")
        else:
            parts.append(re.escape(bytes([int(t, 16)])))
    return re.compile(b"(?s)" + b"".join(parts)), len(toks), all(p != b"." for p in parts)


def f32_range_bits(v, tol):
    """Float range [v-tol, v+tol] -> list of (lo_bits, hi_bits) unsigned ranges."""
    lo, hi = v - tol, v + tol
    out = []

    def bits(x):
        return struct.unpack("<I", struct.pack("<f", x))[0]
    if lo >= 0:
        out.append((bits(lo), bits(hi)))
    elif hi <= 0:
        out.append((bits(hi), bits(lo)))             # negative floats: bigger magnitude = bigger bits
    else:
        out.append((bits(0.0), bits(hi)))
        out.append((bits(-0.0), bits(lo)))
    return out


class F32Matcher(Matcher):
    """Finds a run of floats each within tol of the wanted values (stride = 4 * spacing)."""

    def __init__(self, name, values, tol, spacing=1, align=4, max_hits=200):
        super().__init__(name, align, max_hits)
        self.values, self.tol, self.spacing = values, tol, spacing
        highs = set()
        for lo, hi in f32_range_bits(values[0], tol):
            for h in range(lo >> 16, (hi >> 16) + 1):
                highs.add(h)
        if len(highs) > 4096:
            raise ProbeError(USAGE, "tolerance too wide for the first value; narrow --tol")
        alts = b"|".join(re.escape(struct.pack("<H", h)) for h in sorted(highs))
        self.rx = re.compile(b"(?s)(?:" + alts + b")")
        self.fmt = "<" + "f" * ((len(values) - 1) * spacing + 1)

    def __call__(self, base, data, limit):
        need = 4 * ((len(self.values) - 1) * self.spacing + 1)
        for m in self.rx.finditer(data):
            s = m.start() - 2
            if base + s >= limit:
                break
            if s < 0 or (base + s) % self.align or s + need > len(data):
                continue
            vals = struct.unpack_from(self.fmt, data, s)[::self.spacing]
            if all(abs(a - b) <= self.tol for a, b in zip(vals, self.values)):
                self.add(base + s)


class PtrMatcher(Matcher):
    """u64 values in [target - window, target] (pointers to target or just before it)."""

    def __init__(self, name, target, window=0, align=8, max_hits=200):
        super().__init__(name, align, max_hits)
        self.lo, self.hi = target - window, target
        self.needles = [struct.pack("<Q", h << 16)[2:] for h in range(self.lo >> 16, (self.hi >> 16) + 1)]

    def __call__(self, base, data, limit):
        for nd in self.needles:
            i = data.find(nd)
            while i >= 0:
                s = i - 2
                if base + s >= limit:
                    break
                if s >= 0 and (base + s) % self.align == 0:
                    v = struct.unpack_from("<Q", data, s)[0]
                    if self.lo <= v <= self.hi:
                        self.add(base + s, None if v == self.hi else f"target-0x{self.hi - v:x}")
                i = data.find(nd, i + 1)


# =========================================================================== hot pages

def page_crcs(proc, regions, resident=True):
    """{(region base, size): {page addr: crc32}} for the readable pages."""
    out = {}
    for r in regions:
        d = {}
        off = 0
        while off < r.size:
            n = min(CHUNK, r.size - off)
            runs = proc.resident_runs(r.base + off, n) if resident else [(r.base + off, n)]
            for ra, rn in runs:
                for da, data in proc.read_runs(ra, rn):
                    mv = memoryview(data)
                    first = da + (-da) % PAGE
                    for p in range(first - da, len(data) - PAGE + 1, PAGE):
                        d[da + p] = zlib.crc32(mv[p:p + PAGE])
            off += n
        out[(r.base, r.size)] = d
    return out


def hot_pages(proc, regions, passes=3, interval=0.25, resident=True):
    """Pages whose contents changed between EVERY pair of consecutive snapshots."""
    snaps = []
    for i in range(passes):
        if i:
            time.sleep(interval)
        snaps.append(page_crcs(proc, regions, resident))
    hot = None
    for a, b in zip(snaps, snaps[1:]):
        changed = set()
        for key, da in a.items():
            db = b.get(key)
            if not db:
                continue
            for p, c in da.items():
                cb = db.get(p)
                if cb is not None and cb != c:
                    changed.add(p)
        hot = changed if hot is None else (hot & changed)
    total = sum(len(d) for d in snaps[0].values())
    return sorted(hot or ()), total


def merge_pages(pages):
    runs = []
    for p in pages:
        if runs and runs[-1][0] + runs[-1][1] == p:
            runs[-1][1] += PAGE
        else:
            runs.append([p, PAGE])
    return runs


# =========================================================================== cloth fingerprints

def _dist(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


class Fingerprint:
    """What one cloth LOD's particle buffer looks like, from its rest pose."""

    def __init__(self, key, label, V, rest, tris, res_id=None, body_name=None, source=None):
        self.key, self.label, self.V = key, label, V
        self.rest = [tuple(p) for p in rest]               # >= V tuples (x, y, z, w)
        self.tris = [tuple(t) for t in tris]
        self.res_id, self.body_name, self.source = res_id, body_name, source
        edges = set()
        for t in self.tris:
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                if a != b and a < V and b < V:
                    edges.add((min(a, b), max(a, b)))
        self.edges = sorted(e for e in edges if _dist(self.rest[e[0]], self.rest[e[1]]) > 1e-4)
        self.edge_len = [_dist(self.rest[a], self.rest[b]) for a, b in self.edges]
        self.pinned = [i for i in range(V) if self.rest[i][3] != 0.0]
        k = max(6, V // 10)
        order = sorted(range(V), key=lambda i: self.rest[i][2])
        self.hem = order[:k]
        self.waist = self.pinned if len(self.pinned) >= 4 else order[-k:]
        wset = set(self.waist)
        rigid = [(a, b) for (a, b) in self.edges if a in wset and b in wset]
        if len(rigid) < 6:                                  # not enough waist edges: use waist pairs
            ws = self.waist
            rigid = [(ws[i], ws[j]) for i in range(len(ws)) for j in range(i + 1, len(ws))]
            rigid = [p for p in rigid if _dist(self.rest[p[0]], self.rest[p[1]]) > 0.03]
        rigid.sort(key=lambda p: -_dist(self.rest[p[0]], self.rest[p[1]]))
        self.rigid = rigid[:48]
        self.rigid_len = [_dist(self.rest[a], self.rest[b]) for a, b in self.rigid]
        self.rest_drop = self.drop([p[:3] for p in self.rest[:V]], 2, 1.0)
        # two long rigid pairs that share no particle, for the cheap pre-check
        q = [self.rigid[0]]
        for p in self.rigid[1:]:
            if not set(p) & set(q[0]):
                q.append(p)
                break
        if len(q) < 2 and len(self.rigid) > 1:
            q.append(self.rigid[1])
        self.quick = q

    def drop(self, pts, axis=2, sign=1.0):
        w = sum(pts[i][axis] for i in self.waist) / len(self.waist)
        h = sum(pts[i][axis] for i in self.hem) / len(self.hem)
        return sign * (w - h)

    def span_floats(self, layout):
        L, C = LAYOUTS[layout]
        return ((self.V + L - 1) // L) * L * C

    @staticmethod
    def fidx(layout, i, c):
        L, C = LAYOUTS[layout]
        return (i // L) * L * C + c * L + i % L

    def positions(self, blob, layout):
        """bytes of span_floats*4 -> list of V (x, y, z)."""
        if layout == "aos16":
            return [p[:3] for p in struct.iter_unpack("<4f", blob[:self.V * 16])]
        if layout == "aos12":
            return list(struct.iter_unpack("<3f", blob[:self.V * 12]))
        fl = memoryview(blob)[:len(blob) // 4 * 4].cast("f")
        L, C = LAYOUTS[layout]
        return [(fl[(i // L) * L * C + i % L], fl[(i // L) * L * C + L + i % L],
                 fl[(i // L) * L * C + 2 * L + i % L]) for i in range(self.V)]

    def verify(self, pts):
        """Shape scores of a candidate's positions."""
        for p in pts:
            for c in p:
                if not (abs(c) < 1e6):                     # also rejects NaN / inf
                    return {"ok": False, "rigid": 0.0, "edges": 0.0, "why": "non-finite"}
        good, err = 0, 0.0
        for (a, b), L0 in zip(self.rigid, self.rigid_len):
            e = abs(_dist(pts[a], pts[b]) / L0 - 1.0)
            err += e
            if e < RIGID_TOL:
                good += 1
        rigid = good / len(self.rigid)
        good = 0
        lo, hi = EDGE_BAND
        for (a, b), L0 in zip(self.edges, self.edge_len):
            if lo < _dist(pts[a], pts[b]) / L0 < hi:
                good += 1
        edges = good / max(1, len(self.edges))
        return {"ok": rigid >= RIGID_PASS and edges >= EDGE_PASS, "rigid": round(rigid, 3), "edges": round(edges, 3),
                "rigid_err": round(err / len(self.rigid), 5)}

    def is_rest_copy(self, pts):
        return all(abs(p[c] - r[c]) < 1e-6 for p, r in zip(pts, self.rest) for c in range(3))

    def wlane_regex(self, need=6):
        """Regex for an AoS16 buffer whose w lanes repeat the pinned flags. (regex, delta)."""
        if len(self.pinned) < 4:
            return None
        P = self.pinned[:max(need, 4)]
        parts = [re.escape(struct.pack("<f", self.rest[P[0]][3]))]
        for a, b in zip(P, P[1:]):
            parts.append(b".{%d}" % ((b - a) * 16 - 4))
            parts.append(re.escape(struct.pack("<f", self.rest[b][3])))
        return re.compile(b"(?s)" + b"".join(parts)), -(P[0] * 16 + 12)

    def summary(self):
        return {"key": self.key, "label": self.label, "res_id": self.res_id, "body": self.body_name,
                "particles": self.V, "triangles": len(self.tris), "edges": len(self.edges),
                "pinned_w_flags": len(self.pinned), "waist_set": len(self.waist), "hem_set": len(self.hem),
                "rest_hem_drop_m": round(self.rest_drop, 4),
                "rest_z_range": [round(min(p[2] for p in self.rest[:self.V]), 4),
                                 round(max(p[2] for p in self.rest[:self.V]), 4)],
                "wlane_signature": self.wlane_regex() is not None}

    def to_json(self):
        return {"key": self.key, "label": self.label, "V": self.V, "rest": self.rest, "tris": self.tris,
                "res_id": self.res_id, "body_name": self.body_name, "source": self.source}

    @classmethod
    def from_json(cls, d):
        return cls(d["key"], d["label"], d["V"], d["rest"], d["tris"], d.get("res_id"), d.get("body_name"),
                   d.get("source"))


def _motioncloth():
    if _HERE not in sys.path:
        sys.path.insert(0, _HERE)
    import motioncloth as mc
    return mc


def _cloth_res_id(payload, base):
    # The resource header embeds the file ID as a u64 at byte 1 (both kilt cloths); a
    # repacked or staged copy's file name may carry only ATK's positional index.
    res_id = struct.unpack_from("<Q", payload, 1)[0] if len(payload) > 9 else None
    if res_id not in KILT_IDS:
        m = re.match(r"(\d+)_-_", base)
        res_id = int(m.group(1)) if m and int(m.group(1)) > 1 << 20 else res_id
    return res_id


def _cloth_key(res_id, name, lod, base):
    who = "female" if name and "FTP_" in name else "male" if name else "cloth"
    return f"{who}{lod}" if res_id in KILT_IDS else f"{res_id or base}:{lod}"


def fingerprints_from_cloth(path, oodle=None):
    """One Fingerprint per cloth LOD in a cloth .data / .Cloth (via motioncloth.py)."""
    if _HERE not in sys.path:
        sys.path.insert(0, _HERE)
    import motioncloth as mc
    if oodle is None and path.lower().endswith(".data"):
        oodle = next((p for p in DEFAULT_OODLE if os.path.isfile(p)), None)
    payload = mc.load_resource_payload(path, oodle)
    base = os.path.basename(path)
    res_id = _cloth_res_id(payload, base)
    out = []
    for lod, pkg in enumerate(mc.locate_clothpackages(payload)):
        body = pkg.bodies[0]
        V = mc.sim_vertex_count(body)
        s = body.find(4363)
        t = body.find(4371)
        if not (V and s and t):
            continue
        rest = [struct.unpack_from("<4f", s.payload, 16 * i) for i in range(len(s.payload) // 16)]
        tris = [struct.unpack_from("<3H", t.payload, 6 * i) for i in range(len(t.payload) // 6)]
        name = mc.body_name(body)
        key = _cloth_key(res_id, name, lod, base)
        out.append(Fingerprint(key, f"{KILT_IDS.get(res_id, base)} LOD{lod}", V, rest, tris, res_id, name, base))
    return out


def load_fingerprints(args):
    fps = []
    if getattr(args, "fingerprint", None):
        with open(args.fingerprint, "r", encoding="utf-8") as f:
            fps = [Fingerprint.from_json(d) for d in json.load(f)["fingerprints"]]
    elif getattr(args, "synthetic", False):
        fps = [synthetic_fingerprint()]
    else:
        paths = args.cloth or [p for p in DEFAULT_KILT_CLOTHS if os.path.isfile(p)]
        if not paths:
            raise ProbeError(USAGE, "no kilt cloth found: pass --cloth <cloth .data/.Cloth> or --fingerprint FILE")
        for p in paths:
            fps += fingerprints_from_cloth(p, getattr(args, "oodle", None))
    lod = getattr(args, "lod", None)
    if lod == "lod0":                      # the kilt default: only LOD0 was simulated in game
        fps = [f for f in fps if f.key.endswith("0")] or fps
    elif lod and lod != "all":
        want = set(lod.split(","))
        fps = [f for f in fps if f.key in want]
    if not fps:
        raise ProbeError(USAGE, "no cloth fingerprint left (check --lod)")
    return fps


def synthetic_fingerprint(rings=6, segs=10, radius=0.2, top=1.10, step=0.12):
    """A kilt-shaped test cloth: a cylinder, top ring pinned (w = -1), z up."""
    rest, tris = [], []
    for r in range(rings):
        for s in range(segs):
            a = 2 * math.pi * s / segs
            rest.append((radius * math.cos(a), radius * math.sin(a), top - r * step, -1.0 if r == 0 else 0.0))
    V = len(rest)
    while len(rest) % 16:
        rest.append((0.0, 0.0, 0.0, 0.0))
    for r in range(rings - 1):
        for s in range(segs):
            a, b = r * segs + s, r * segs + (s + 1) % segs
            c, d = a + segs, b + segs
            tris += [(a, c, b), (b, c, d)]
    return Fingerprint("synthetic0", "selftest cylinder", V, rest, tris, None, "Sim_Selftest_0", "synthetic")


# =========================================================================== kilt locator

def geo_scan_run(fp, layout, base, data, found, max_found=64):
    """Test every aligned offset of `data` (at address base) for fp's shape."""
    nfl = len(data) // 4
    if base % 4:
        return
    fl = memoryview(data)[:nfl * 4].cast("f")
    span = fp.span_floats(layout)
    step = LAYOUT_STEP[layout]
    k0 = ((-base) % (step * 4)) // 4
    fx = fp.fidx
    (a, b), (c, d) = fp.quick[0], fp.quick[-1]
    ia = (fx(layout, a, 0), fx(layout, a, 1), fx(layout, a, 2))
    ib = (fx(layout, b, 0), fx(layout, b, 1), fx(layout, b, 2))
    ic = (fx(layout, c, 0), fx(layout, c, 1), fx(layout, c, 2))
    idd = (fx(layout, d, 0), fx(layout, d, 1), fx(layout, d, 2))
    L1 = _dist(fp.rest[a], fp.rest[b]) ** 2
    L2 = _dist(fp.rest[c], fp.rest[d]) ** 2
    lo1, hi1 = L1 * (1 - RIGID_TOL) ** 2, L1 * (1 + RIGID_TOL) ** 2
    lo2, hi2 = L2 * (1 - RIGID_TOL) ** 2, L2 * (1 + RIGID_TOL) ** 2
    ax, ay, az = ia
    bx, by, bz = ib
    for k in range(k0, nfl - span + 1, step):
        dx = fl[k + ax] - fl[k + bx]
        dy = fl[k + ay] - fl[k + by]
        dz = fl[k + az] - fl[k + bz]
        d2 = dx * dx + dy * dy + dz * dz
        if not (lo1 <= d2 <= hi1):
            continue
        ex = fl[k + ic[0]] - fl[k + idd[0]]
        ey = fl[k + ic[1]] - fl[k + idd[1]]
        ez = fl[k + ic[2]] - fl[k + idd[2]]
        e2 = ex * ex + ey * ey + ez * ez
        if not (lo2 <= e2 <= hi2):
            continue
        pts = fp.positions(bytes(fl[k:k + span]), layout)
        v = fp.verify(pts)
        if v["ok"]:
            found.append((base + 4 * k, layout, fp.key, "geo"))
            if len(found) >= max_found:
                return


def classify(proc, fp, addr, layout, gap=0.12):
    span = fp.span_floats(layout) * 4
    b1 = proc.read(addr, span)
    if b1 is None:
        return None
    time.sleep(gap)
    b2 = proc.read(addr, span)
    pts = fp.positions(b2 if b2 is not None else b1, layout)
    v = fp.verify(pts)
    if fp.is_rest_copy(pts):
        kind = "rest_copy"
    elif b2 is not None and b2 != b1:
        kind = "live"
    else:
        kind = "static"
    reg = proc.region_of(addr)
    return {"addr": hexaddr(addr), "layout": layout, "fp": fp.key, "kind": kind, "rigid": v["rigid"],
            "edges": v["edges"], "rigid_err": v.get("rigid_err"), "shape_ok": v["ok"],
            "drop_now_m": round(fp.drop(pts), 4),
            "module": proc.module_of(addr),
            "region": reg.info() if reg else None, "_addr": addr}


def locate(proc, fps, args, report):
    """Run the locator passes. Returns classified candidates (best first)."""
    resident = not args.all_pages
    t0 = time.time()
    lt = getattr(args, "locate_timeout", None)
    deadline = (t0 + lt) if lt else None
    regions = proc.regions((MEM_PRIVATE,), writable=True, max_region=args.max_region)
    report["search"] = {"regions": len(regions), "bytes": sum(r.size for r in regions)}
    byk = {fp.key: fp for fp in fps}
    raw = []
    # ---- pass 1: the allocation-header signature (+ the w-lane signature with --wlane,
    # + static anchors with --anchors), one read of memory
    matchers, wl, hd = [], [], []
    sizes = {}
    for fp in fps:                         # male0 and female0 share sizes: one search each
        for size in (fp.V * 16, ((fp.V + 15) // 16) * 16 * 16):
            sizes.setdefault(size, [])
            if fp not in sizes[size]:
                sizes[size].append(fp)
    for size, group in sorted(sizes.items()):
        m = LiteralMatcher(f"header:{size}", struct.pack("<Q", size + HEADER_FLAGS), align=16,
                           max_hits=4096, delta=8)
        m.fps = group
        matchers.append(m)
        hd.append(m)
    vt = cloth_vtable(proc, report)
    vtm = None
    if vt:
        vtm = LiteralMatcher("vtable", struct.pack("<Q", vt), align=8, max_hits=512)
        matchers.append(vtm)
    for fp in fps:
        w = fp.wlane_regex() if getattr(args, "wlane", False) else None
        if w:
            rx, delta = w
            m = RegexMatcher(f"wlane:{fp.key}", rx, align=4, delta=delta, max_hits=256)
            m.fp = fp
            matchers.append(m)
            wl.append(m)
    anchors = []
    if args.anchors:
        for fp in fps:
            if fp.body_name:
                anchors.append(LiteralMatcher(f"name:{fp.key}", fp.body_name.encode("ascii")))
            anchors.append(LiteralMatcher(f"rest_v0:{fp.key}", struct.pack("<3f", *fp.rest[0][:3])))
        for rid in sorted({fp.res_id for fp in fps if fp.res_id}):
            anchors.append(LiteralMatcher(f"res_id:{rid}", struct.pack("<Q", rid), max_hits=64))
    if matchers or anchors:
        ov = max([fp.V * 16 for fp in fps] + [64])
        early = (vtm is not None and not anchors and not wl and not args.geometric
                 and not getattr(args, "no_early_stop", False) and not getattr(args, "all_buffers", False))
        checked = set()

        def kilt_slot0_found():
            # The vtable path is the locator that matters: once an instance with a kilt V has a shape-ok
            # slot 0, the rest of memory can only add worse candidates. A slow, contended scan (the
            # vanilla-pad run of 2026-12-04 timed out at 60 s, 6 of 10 GB covered) ends here instead.
            for o in vtm.hits:
                if o in checked:
                    continue
                checked.add(o)
                b = proc.read(o, 0x20)
                if b is None:
                    continue
                V = struct.unpack_from("<I", b, 0x0C)[0]
                a0, n0 = struct.unpack_from("<Q", b, 0x10)[0], struct.unpack_from("<I", b, 0x18)[0]
                for fp in fps:
                    if fp.V == V and n0 in (fp.V, ((fp.V + 15) // 16) * 16) and _shape_ok(proc, fp, a0, "aos16"):
                        return True
            return False

        st = scan_regions(proc, regions, matchers + anchors, overlap=ov, resident=resident, deadline=deadline,
                          stop=kilt_slot0_found if early else None)
        report["pass1"] = {"seconds": round(time.time() - t0, 2), **st,
                           "header": [{"name": m.name, "count": m.count} for m in hd],
                           "wlane": [{"name": m.name, "count": m.count} for m in wl]}
        if anchors:
            report["anchors"] = [a.result() for a in anchors]
        if vtm is not None:
            insts = []
            for o in vtm.hits:
                b = proc.read(o, 0x60)
                if b is None:
                    continue
                V = struct.unpack_from("<I", b, 0x0C)[0]
                slots = [(struct.unpack_from("<Q", b, 0x10 + 16 * k)[0], struct.unpack_from("<I", b, 0x18 + 16 * k)[0])
                         for k in range(5)]
                insts.append({"object": hexaddr(o), "particles": V,
                              "slots": [[hexaddr(a), n] for a, n in slots]})
                for fp in fps:
                    if fp.V != V:
                        continue
                    for k, (a, n) in enumerate(slots):
                        if n in (fp.V, ((fp.V + 15) // 16) * 16):
                            raw.append((a, "aos16", fp.key, f"vtable:slot{k}"))
                            report.setdefault("_slot_ptr", {}).setdefault(a, o + 0x10 + 16 * k)
                            report.setdefault("_slot_inst", {}).setdefault(a, o)
            report["cloth_instances"] = insts[:64]
        for m in hd:
            for h in m.hits:
                for fp in m.fps:
                    raw.append((h, "aos16", fp.key, "header"))
        for m in wl:
            for h in m.hits:
                raw.append((h, "aos16", m.fp.key, "wlane"))
    raw = [r for r in raw if _shape_ok(proc, byk[r[2]], r[0], r[1])]
    cands = _classify_all(proc, byk, raw)
    # ---- pass 3: geometry over hot pages
    want3 = args.geometric or not any(c["kind"] == "live" and c["shape_ok"] for c in cands)
    if want3 and deadline and time.time() > deadline:
        report["pass3"] = {"skipped": "locate timeout"}
        report["locate_timed_out"] = True
    elif want3:
        t1 = time.time()
        hot, total = hot_pages(proc, regions, passes=args.passes, interval=args.interval, resident=resident)
        runs = merge_pages(hot)
        layouts = args.layouts.split(",") if args.layouts else list(DEFAULT_GEO_LAYOUTS)
        found = []
        maxspan = max(fp.span_floats(l) * 4 for fp in fps for l in layouts)
        maxspan += (-maxspan) % PAGE
        for a, n in runs:
            # A buffer can start on a page that does not change (its first particles may be
            # the still waist), so scan from one buffer-span before the hot run to one after.
            # Resident pages only (no page-ins forced on the game), read in CHUNK windows with a
            # buffer-span of overlap; Proc.read itself refuses guard and uncommitted pages.
            if deadline and time.time() > deadline:
                report["locate_timed_out"] = True
                break
            for ra, rn in proc.resident_runs(max(0, a - maxspan), n + 2 * maxspan):
                w = ra
                while w < ra + rn:
                    wn = min(CHUNK + maxspan, ra + rn - w)
                    for da, data in proc.read_runs(w, wn):
                        for fp in fps:
                            for lay in layouts:
                                geo_scan_run(fp, lay, da, data, found)
                    w += CHUNK
        found = list(dict.fromkeys(found))
        report["pass3"] = {"seconds": round(time.time() - t1, 2), "pages_seen": total, "hot_pages": len(hot),
                           "hot_runs": len(runs), "layouts": layouts, "geo_hits": len(found)}
        seen = {(c["_addr"], c["layout"]) for c in cands}
        cands += _classify_all(proc, byk, [f for f in found if (f[0], f[1]) not in seen])
    slot_ptr = report.pop("_slot_ptr", {})
    slot_inst = report.pop("_slot_inst", {})
    for c in cands:
        if c["found_by"].startswith("vtable:") and c["_addr"] in slot_ptr:
            c["_follow"] = slot_ptr[c["_addr"]]
            c["slot_ptr"] = hexaddr(slot_ptr[c["_addr"]])
            if vt and c["_addr"] in slot_inst:
                c["_follow_check"] = (slot_inst[c["_addr"]], vt)
    return _rank_candidates(cands)


def _rank_candidates(cands):
    """Best first. The instance's own slot 0 (found through the verified vtable, shape ok) is the particle
    buffer even when it reads static: a resting sim doesn't change between the classifier's reads, while
    the slot-3 target (the animated pose, inferred) still moves with the idle animation. Before this rule
    the vanilla-pad run (2026-12-04) sampled slot 3. Slots 1-4 rank below every other live candidate."""
    for c in cands:
        if c["found_by"] == "vtable:slot0" and c["shape_ok"] and c["kind"] == "static":
            c["kind"], c["resting"] = "live", True
    order = {"live": 0, "static": 1, "rest_copy": 2}
    slot_rank = lambda f: 0 if f == "vtable:slot0" else 2 if f.startswith("vtable:slot") else 1
    cands.sort(key=lambda c: (not c["shape_ok"], order[c["kind"]], slot_rank(c["found_by"]),
                              -c["rigid"], -c["edges"], c.get("rigid_err") or 0.0))
    return cands


def pe_sections(proc, base):
    """(TimeDateStamp, SizeOfImage, [(name, va, vsize, raw_ptr, raw_size)]) from a mapped module's headers."""
    h = proc.read(base, PAGE)
    if not h or h[:2] != b"MZ":
        return None
    pe = struct.unpack_from("<I", h, 0x3C)[0]
    if pe + 24 > len(h) or h[pe:pe + 4] != b"PE\0\0":
        return None
    nsec, stamp = struct.unpack_from("<HI", h, pe + 6)
    optsz = struct.unpack_from("<H", h, pe + 20)[0]
    size_img = struct.unpack_from("<I", h, pe + 24 + 56)[0]
    secs, o = [], pe + 24 + optsz
    for i in range(nsec):
        if o + 40 > len(h):
            break
        name = h[o:o + 8].rstrip(b"\0").decode("ascii", "replace")
        vsz, va, rsz, rptr = struct.unpack_from("<IIII", h, o + 8)
        secs.append((name, va, vsz, rptr, rsz))
        o += 40
    return stamp, size_img, secs


def build_info(proc, main):
    """Which build is running: the exe's own 'ChangeList:N;Version:V;' string, read from the mapped image.
    Its file offset (from the KB, docs/15) is mapped to an RVA through the section table, and a 1 MB window
    around it is searched, so a nearby shift still finds it. Read-only; one header page plus <= 1 MB."""
    info = {"module": main["name"], "changelist": None, "version": None}
    pe = pe_sections(proc, main["base"])
    if not pe:
        info["why"] = "PE headers unreadable"
        return info
    stamp, size_img, secs = pe
    info.update({"timedatestamp": hex(stamp), "size_of_image": hex(size_img)})
    off = BUILD_STRING_FILE_OFF.get(main["name"].lower())
    rva = None
    for name, va, vsz, rptr, rsz in secs:
        if off is not None and rptr <= off < rptr + rsz:
            rva = va + (off - rptr)
            lo, hi = va, va + max(vsz, rsz)
            break
    if rva is None:
        info["why"] = "no section holds the known file offset"
        return info
    a = max(lo, rva - (512 << 10))
    n = min(hi, rva + (512 << 10)) - a
    rx = re.compile(rb"ChangeList:(\d+);Version:([^;\x00]{1,40});")
    for ra, data in proc.read_runs(main["base"] + a, n):
        m = rx.search(data)
        if m:
            info.update({"changelist": int(m.group(1)), "version": m.group(2).decode("ascii", "replace"),
                         "rva": hex(ra - main["base"] + m.start())})
            return info
    info["why"] = "build string not found near the mapped offset"
    return info


def cloth_vtable(proc, report):
    """The cloth-instance vtable's address in this process, if this build's RVA checks out.
    Gate: the running exe's ChangeList must be the one the RVA was read from. If the build string can't be
    found, the structural guard alone decides (read-only image page, slots into code) and that is reported."""
    mods = proc.modules()
    main = mods[0] if mods else None
    rva = CLOTH_VTABLE_RVA.get(main["name"].lower()) if main else None
    if rva is None:
        report["vtable"] = {"module": main["name"] if main else None, "check": False, "why": "no RVA for this exe"}
        return None
    b = build_info(proc, main)
    report["build"] = b
    if b["changelist"] is not None and b["changelist"] != CLOTH_VTABLE_CL:
        report["vtable"] = {"module": main["name"], "rva": hex(rva), "check": False,
                            "why": f"RVA is for ChangeList {CLOTH_VTABLE_CL}, this exe is {b['changelist']}"}
        return None
    va = main["base"] + rva
    lo, hi = main["base"], main["base"] + main["size"]
    r = proc.region_of(va)
    ok = bool(r and r.type == MEM_IMAGE and (r.protect & 0xFF) == 0x02)
    for i in range(4):
        s = proc.u64(va + 8 * i)
        rs = proc.region_of(s) if s else None
        ok = ok and bool(s and lo <= s < hi and rs and (rs.protect & 0xFF) in (0x10, 0x20, 0x40, 0x80))
    report["vtable"] = {"module": main["name"], "rva": hex(rva), "va": hexaddr(va), "check": ok,
                        "build_gate": "changelist" if b["changelist"] is not None else "structural only"}
    return va if ok else None


def _shape_ok(proc, fp, addr, layout):
    """One read, no wait: does addr hold fp's shape? (Filters signature hits before classify.)"""
    b = proc.read(addr, fp.span_floats(layout) * 4)
    return b is not None and fp.verify(fp.positions(b, layout))["ok"]


def _classify_all(proc, byk, raw):
    out, seen = [], set()
    for addr, layout, key, how in raw:
        if (addr, layout, key) in seen:
            continue
        seen.add((addr, layout, key))
        c = classify(proc, byk[key], addr, layout)
        if c:
            c["found_by"] = how
            out.append(c)
    return out


def _stats(xs):
    if not xs:
        return None
    s = sorted(xs)
    n = len(s)

    def pct(p):
        return s[min(n - 1, max(0, int(round(p * (n - 1)))))]
    return {"mean": round(sum(s) / n, 4), "median": round(pct(0.5), 4), "min": round(s[0], 4),
            "max": round(s[-1], 4), "p10": round(pct(0.1), 4), "p90": round(pct(0.9), 4)}


def sample(proc, fp, addr, layout, seconds, hz, axis=2, sign=1.0, follow=None, info=None, on_first=None,
           follow_check=None, on_tick=None):
    """Read the buffer at hz for `seconds`. A sample is valid while the waist stays rigid
    (the buffer still holds this cloth); the hem is free to go anywhere. With follow=ptr_addr
    (a cloth instance's slot), the buffer address is re-read from it before every sample.
    on_first(addr) is called once, right after the first valid sample. follow_check=(instance, vtable):
    a sample is invalid while the instance no longer starts with that vtable or its slot is empty
    (the cloth was torn down). `unchanged` counts samples byte-identical to the one before (a frozen
    buffer: paused game, or a dead copy). on_tick() runs after every sample (kilt --slots); it can't stop
    the sampling."""
    span = fp.span_floats(layout) * 4
    rows, unreadable, reseated, lost, unchanged, prev = [], 0, 0, 0, 0, None
    t0 = time.time()
    period = 1.0 / hz
    nxt = t0
    while True:
        now = time.time()
        if now - t0 > seconds:
            break
        gone = False
        if follow_check is not None:
            gone = proc.u64(follow_check[0]) != follow_check[1]
        if follow is not None and not gone:
            a = proc.u64(follow)
            if not a:
                gone = True
            elif a != addr:
                addr, reseated = a, reseated + 1
        if gone:
            lost += 1
            rows.append((round(now - t0, 3), None, None, False))
            nxt += period
            time.sleep(max(0.0, nxt - time.time()))
            continue
        blob = proc.read(addr, span)
        if blob is not None:
            if blob == prev:
                unchanged += 1
            prev = blob
        if blob is None:
            unreadable += 1
            if unreadable > 3 and not rows:
                break
        else:
            pts = fp.positions(blob, layout)
            v = fp.verify(pts)
            if v.get("why") == "non-finite":
                rows.append((round(now - t0, 3), None, None, False))
            else:
                wz = sum(pts[i][axis] for i in fp.waist) / len(fp.waist)
                hz_ = sum(pts[i][axis] for i in fp.hem) / len(fp.hem)
                rows.append((round(now - t0, 3), round(hz_, 4), round(wz, 4), v["rigid"] >= RIGID_PASS * 0.9))
                if on_first is not None and rows[-1][3]:
                    on_first(addr)
                    on_first = None
        if on_tick is not None:
            try:
                on_tick()
            except Exception as e:                     # the hem rows come first
                log(f"warning: on_tick failed, slots sampling stops: {e}")
                on_tick = None
        nxt += period
        time.sleep(max(0.0, nxt - time.time()))
    good = [r for r in rows if r[3]]
    drops = [sign * (r[2] - r[1]) for r in good]
    ratio = [d / fp.rest_drop for d in drops] if fp.rest_drop else []
    return {"n": len(rows), "valid": len(good), "invalid": len(rows) - len(good), "unreadable": unreadable,
            "reseated": reseated, "instance_lost": lost, "unchanged": unchanged, "t0_epoch": round(t0, 3),
            "hem_drop_m": _stats(drops), "ratio_to_rest": _stats(ratio)}, rows


def _export_rows(rows):
    """[t_s, hem, waist] per sample; hem and waist are null when the sample was not valid, so a
    reader computing medians from the rows gets exactly the samples the stats used."""
    return [[r[0], r[1], r[2]] if r[3] else [r[0], None, None] for r in rows]


# =========================================================================== which cloth data loaded

OBJ_SPAN, PTR_SPAN = 0x200, 0x100          # --instance: bytes read at the object / at each pointee


class AssetRef:
    """One cloth LOD package of a reference cloth resource: the bytes the game holds after loading it
    (verified on launch 1: the decompressed package is resident as raw bytes, at payload distances)."""

    def __init__(self, key, pkg, bodies, source, V=None):
        self.key, self.pkg, self.source, self.V = key, bytes(pkg), source, V
        self.sections = []                 # (payload offset in pkg, payload length, type, body)
        self.framing = [(0, 4)]            # i32 bodyCount, i32 body lengths, 8-byte section headers
        o = 4
        for bi, body in enumerate(bodies):
            self.framing.append((o, 4))
            o += 4
            for sec in body.sections:
                self.framing.append((o, 8))
                self.sections.append((o + 8, len(sec.payload), sec.type, bi))
                o += 8 + len(sec.payload)
        if o != len(self.pkg):
            raise ValueError(f"{key}: the section walk ends at {o}, the package is {len(self.pkg)} bytes")
        ns = next((x for x in self.sections if x[2] == 513 and x[3] == 0), None)
        if ns is None:
            raise ValueError(f"{key}: no body name (section 513)")
        raw = self.pkg[ns[0]:ns[0] + ns[1]]
        z = raw.find(b"\0")
        self.name = raw[:z if z >= 0 else len(raw)].decode("latin-1")
        self.needle = raw[:z + 1] if z >= 0 else raw     # name + NUL: no longer name matches
        self.name_off = ns[0]
        # gravity: ClothProperties (4357) holds it at +2, ClothPropertiesGravity (4398) at +0
        self.gravity, seen = [], {}
        for off, n, t, bi in self.sections:
            if t in (4357, 4398) and n >= (14 if t == 4357 else 12):
                k = seen.get((t, bi), 0)
                seen[(t, bi)] = k + 1
                self.gravity.append((t, bi, k, off + (2 if t == 4357 else 0)))

    def where(self, off):
        for a, n, t, bi in self.sections:
            if a <= off < a + n:
                return f"body{bi} \u00a7{t} +{off - a}"
            if a - 8 <= off < a:
                return f"body{bi} \u00a7{t} header"
        return "package framing"

    def summary(self):
        return {"key": self.key, "name": self.name, "bytes": len(self.pkg), "V": self.V,
                "source": self.source, "gravity_fields": len(self.gravity)}


def asset_refs_from_cloth(path, oodle=None):
    """One AssetRef per cloth LOD package of a cloth .data / .Cloth."""
    mc = _motioncloth()
    if oodle is None and path.lower().endswith(".data"):
        oodle = next((p for p in DEFAULT_OODLE if os.path.isfile(p)), None)
    payload = mc.load_resource_payload(path, oodle)
    base = os.path.basename(path)
    res_id = _cloth_res_id(payload, base)
    out = []
    for lod, pkg in enumerate(mc.locate_clothpackages(payload)):
        body = pkg.bodies[0]
        out.append(AssetRef(_cloth_key(res_id, mc.body_name(body), lod, base), payload[pkg.start:pkg.end],
                            pkg.bodies, base, mc.sim_vertex_count(body)))
    return out


def synthetic_asset(flip_gravity=False, name=b"Sim_Selftest_Kilt_LOD0_0x5E1F7E57_0"):
    """A deterministic cloth package for the selftest: (package bytes, bodies, V). Gravity is
    (0,0,-10) in two ClothProperties and two ClothPropertiesGravity copies, like GRB's; flipped,
    (0,0,+10) everywhere, like STEP 1."""
    mc = _motioncloth()
    fp = synthetic_fingerprint()
    g = 10.0 if flip_gravity else -10.0
    props = b"\x02\x01" + struct.pack("<3f", 0.0, 0.0, g) + struct.pack("<4f", 0.5, 0.01, math.pi, 1 / 60)
    props += bytes(124 - len(props))
    grav = struct.pack("<3f", 0.0, 0.0, g)
    secs = [mc.Section(513, name + bytes(8 - len(name) % 8)), mc.Section(4354, struct.pack("<i", fp.V)),
            mc.Section(4357, props), mc.Section(4398, grav),
            mc.Section(4363, b"".join(struct.pack("<4f", *r) for r in fp.rest)),
            mc.Section(4357, props), mc.Section(4398, grav)]
    body = mc.MotionBody(secs)
    return mc.ClothPackage(0, 0, [body]).to_bytes(), [body], fp.V


def load_asset_refs(args):
    if getattr(args, "fingerprint", None):
        raise ProbeError(USAGE, "asset compares raw bytes: pass the cloth .data (--cloth), not a fingerprint JSON")
    if getattr(args, "synthetic", False):
        pkg, bodies, V = synthetic_asset()
        refs = [AssetRef("synthetic0", pkg, bodies, "synthetic", V)]
    else:
        paths = args.cloth or [p for p in DEFAULT_KILT_CLOTHS if os.path.isfile(p)]
        if not paths:
            raise ProbeError(USAGE, "no reference cloth found: pass --cloth <cloth .data/.Cloth>")
        refs = []
        for p in paths:
            refs += asset_refs_from_cloth(p, getattr(args, "oodle", None))
    lod = getattr(args, "lod", None)
    if lod == "lod0":
        refs = [r for r in refs if r.key.endswith("0")]
    elif lod and lod != "all":
        want = set(lod.split(","))
        refs = [r for r in refs if r.key in want]
    if not refs:
        raise ProbeError(USAGE, "no reference package left (check --lod)")
    return refs


def asset_compare(proc, ref, base, name_addr, max_ranges=64, resident=True):
    """Diff the bytes at base against ref.pkg; read the gravity fields. Reads only resident pages
    (unless resident=False) and never a guard page (Proc.read)."""
    n = len(ref.pkg)
    spans = proc.resident_runs(base, n) if resident else [(base, n)]
    runs, got, diff_bytes, ranges = [], 0, 0, []
    for sa, sn in spans:
        for ra, data in proc.read_runs(sa, sn):
            rel = ra - base
            runs.append((rel, data))
            got += len(data)
            refp = ref.pkg[rel:rel + len(data)]
            if data == refp:
                continue
            for b0 in range(0, len(data), 4096):           # compare 4 KB blocks, walk only the odd ones
                d, rp = data[b0:b0 + 4096], refp[b0:b0 + 4096]
                if d == rp:
                    continue
                for i in range(len(d)):
                    if d[i] != rp[i]:
                        o = rel + b0 + i
                        diff_bytes += 1
                        if ranges and ranges[-1][0] + ranges[-1][1] == o:
                            ranges[-1][1] += 1
                            if len(ranges[-1][2]) < 16:
                                ranges[-1][2].append(d[i])
                        else:
                            ranges.append([o, 1, [d[i]]])

    def mem_at(off, k):
        for rel, data in runs:
            if rel <= off and off + k <= rel + len(data):
                return data[off - rel:off - rel + k]
        return None

    # a copy is "framed" when every count, body length and section header matches the reference: a real
    # package, not a bare name string or a freed fragment that happens to follow one
    framed = all(mem_at(o, k) == ref.pkg[o:o + k] for o, k in ref.framing)
    grav = []
    for t, bi, k, off in ref.gravity:
        b, rb = mem_at(off, 12), ref.pkg[off:off + 12]
        e = {"section": t, "body": bi, "copy": k, "offset": off,
             "reference": [round(x, 4) for x in struct.unpack("<3f", rb)], "reference_sign_byte": f"{rb[11]:02x}"}
        if b is None:
            e.update(value=None, sign_byte=None, same=None)
        else:
            e.update(value=[round(x, 4) for x in struct.unpack("<3f", b)], sign_byte=f"{b[11]:02x}", same=b == rb)
        grav.append(e)
    return {"addr": hexaddr(base), "name_addr": hexaddr(name_addr), "bytes": n, "read_bytes": got,
            "unread_bytes": n - got, "framed": framed, "diff_bytes": diff_bytes,
            "identical": got == n and diff_bytes == 0,
            "diff_ranges_total": len(ranges),
            "diff_ranges": [{"off": o, "len": ln, "where": ref.where(o), "ref": ref.pkg[o:o + min(ln, 16)].hex(),
                             "mem": bytes(m).hex()} for o, ln, m in ranges[:max_ranges]],
            "gravity": grav}


def _gravity_like(data, prefix):
    """4-byte-aligned float triples that look like a gravity vector: two lanes ~0, one of 5..50."""
    out = []
    for i in range(0, len(data) - 11, 4):
        x, y, z = struct.unpack_from("<3f", data, i)
        if not all(math.isfinite(c) for c in (x, y, z)):
            continue
        small = [abs(c) < 1e-3 for c in (x, y, z)]
        big = [5.0 <= abs(c) <= 50.0 for c in (x, y, z)]
        if sum(small) == 2 and sum(big) == 1:
            out.append({"path": f"{prefix}+{hex(i)}", "value": [round(x, 4), round(y, 4), round(z, 4)]})
    return out


def _read_whole(proc, addr, n, resident):
    if resident and proc.resident_runs(addr, n) != [(addr, n)]:
        return None
    return proc.read(addr, n)


def instance_dump(proc, hits, refs, resident=True, max_objects=64):
    """Each cloth-instance object whose V matches a reference: its first OBJ_SPAN bytes, and PTR_SPAN
    bytes at every private-memory pointer in them (one level). Returns (summary, hex dumps)."""
    Vs = {r.V for r in refs if r.V}
    out, dumps = [], []
    for o in hits[:max_objects]:
        obj = _read_whole(proc, o, OBJ_SPAN, resident)
        if obj is None:
            continue
        V = struct.unpack_from("<I", obj, 0x0C)[0]
        if Vs and V not in Vs:
            continue
        found = _gravity_like(obj, "obj")
        followed = 0
        dumps.append({"object": hexaddr(o), "V": V, "hex": obj.hex()})
        for q in range(0, OBJ_SPAN - 7, 8):
            ptr = struct.unpack_from("<Q", obj, q)[0]
            if not (0x10000 <= ptr < (1 << 47)):
                continue
            r = proc.region_of(ptr)
            if not r or r.type != MEM_PRIVATE:
                continue
            d = _read_whole(proc, ptr, PTR_SPAN, resident)
            if d is None:
                continue
            followed += 1
            found += _gravity_like(d, f"obj+{hex(q)} -> ")
            dumps.append({"object": hexaddr(o), "at": hex(q), "ptr": hexaddr(ptr), "hex": d.hex()})
        out.append({"object": hexaddr(o), "V": V, "pointers_followed": followed, "gravity_like": found[:32],
                    "gravity_like_total": len(found)})
    return out, dumps


def _framed_at(proc, ref, base):
    for o, k in ref.framing:
        if proc.read(base + o, k) != ref.pkg[o:o + k]:
            return False
    return True


def asset_scan(proc, refs, args, report, vt=None, stop_when_found=False):
    """One pass over resident memory for every reference's body name (and the cloth vtable when vt
    is given); then a byte diff of the package around every name hit. stop_when_found ends the pass
    once every reference has a framed copy (kilt --asset-cloth: which data loaded, not how many copies)."""
    resident = not getattr(args, "all_pages", False)
    wide = getattr(args, "wide", False)
    regions = proc.regions((MEM_PRIVATE, MEM_MAPPED) if wide else (MEM_PRIVATE,), writable=not wide,
                           max_region=getattr(args, "max_region", None))
    t0 = time.time()
    to = getattr(args, "timeout", None)
    matchers = []
    for r in refs:
        m = LiteralMatcher(f"name:{r.key}", r.needle, max_hits=32)
        m.ref = r
        matchers.append(m)
    vtm = LiteralMatcher("vtable", struct.pack("<Q", vt), align=8, max_hits=512) if vt else None

    def all_framed():
        for m in matchers:
            if getattr(m, "framed_seen", False):
                continue
            for h in m.hits[getattr(m, "checked", 0):]:
                if _framed_at(proc, m.ref, h - m.ref.name_off):
                    m.framed_seen = True
                    break
            m.checked = len(m.hits)
            if not getattr(m, "framed_seen", False):
                return False
        return True

    st = scan_regions(proc, regions, matchers + ([vtm] if vtm else []),
                      overlap=max(len(r.needle) for r in refs) + 8, resident=resident,
                      deadline=(t0 + to) if to else None, stop=all_framed if stop_when_found else None)
    report["search"] = {"seconds": round(time.time() - t0, 2), "regions": len(regions),
                        "bytes": sum(r.size for r in regions), **st}
    pkgs, ncopies, nframed, nident, signs = [], 0, 0, 0, {}
    mx = getattr(args, "max_diffs", 64)
    for m in matchers:
        r = m.ref
        copies = [asset_compare(proc, r, h - r.name_off, h, mx, resident) for h in m.hits]
        copies.sort(key=lambda c: (not c["framed"], c["diff_bytes"]))      # real packages first
        for c in copies:
            ncopies += 1
            nident += bool(c["identical"])
            if not c["framed"]:
                continue
            nframed += 1
            for g in c["gravity"]:
                if g["sign_byte"]:
                    signs[g["sign_byte"]] = signs.get(g["sign_byte"], 0) + 1
        pkgs.append({"key": r.key, "name": r.name, "name_hits": m.count, "truncated": m.count > len(m.hits),
                     "framed_copies": sum(c["framed"] for c in copies), "copies": copies})
    report["packages"] = pkgs
    # a package counts as resident when a framed copy of it was found; sign bytes are tallied over framed copies
    report["summary"] = {"packages_resident": sum(1 for p in pkgs if p["framed_copies"]), "packages": len(pkgs),
                         "name_hits": ncopies, "copies": nframed, "copies_identical": nident,
                         "gravity_sign_bytes": signs}
    dumps = None
    if vtm is not None:
        report["instances"], dumps = instance_dump(proc, vtm.hits, refs, resident)
        report["summary"]["instances_dumped"] = len(report["instances"])
    return dumps


# =========================================================================== what pins a cloth (slots)

def _inst_header(proc, o):
    """A cloth instance's first 0x190 bytes, decoded: vtable, (1, V), five {ptr, count} slots, the +0xBC
    scalar, and the gravity vector the instance holds at +0x180 (verified live on vanilla and S1)."""
    b = proc.read(o, 0x190)
    if b is None:
        return None
    one, V = struct.unpack_from("<II", b, 0x08)
    return {"vt": struct.unpack_from("<Q", b, 0)[0], "one": one, "V": V,
            "slots": [struct.unpack_from("<QI", b, 0x10 + 16 * k) for k in range(5)],
            "bc": struct.unpack_from("<f", b, 0xBC)[0], "grav": struct.unpack_from("<3f", b, 0x180),
            "grav_sign": b[0x18B]}


def _inst_ok(h, vt=None):
    if not h or h["one"] != 1 or not (4 <= h["V"] <= 65536) or (vt and h["vt"] != vt):
        return False
    (a0, n0), (a3, n3) = h["slots"][0], h["slots"][3]
    return bool(a0) and bool(a3) and n0 >= h["V"] and n3 >= h["V"]


def find_instances(proc, args, report, vt):
    """Every object in resident private read-write memory whose first qword is the cloth vtable."""
    regions = proc.regions((MEM_PRIVATE,), writable=True, max_region=getattr(args, "max_region", None))
    t0 = time.time()
    to = getattr(args, "timeout", None)
    m = LiteralMatcher("vtable", struct.pack("<Q", vt), align=8, max_hits=512)
    st = scan_regions(proc, regions, [m], overlap=8, resident=not getattr(args, "all_pages", False),
                      deadline=(t0 + to) if to else None)
    report["search"] = {"seconds": round(time.time() - t0, 2), "bytes": sum(r.size for r in regions), **st,
                        "vtable_hits": m.count}
    return m.hits


def pervertex_from_cloth(path, oodle=None):
    """Per cloth LOD of a cloth .data / .Cloth: rest Z, the body's per-vertex data and the +26 scalar.
    Per-vertex data: 4529 = bool[6] kinds on; 4531 = one channel of bytes per kind on, in kind order;
    4532 = per kind {i32 blocks, f32 Scale, f32 Offset, f32 Magic}; value = byte * Scale + Offset.
    4357 +26 is the scalar kind 2 paints (copy 1: kind 2's maximum); the instance holds it at +0xBC."""
    mc = _motioncloth()
    if oodle is None and path.lower().endswith(".data"):
        oodle = next((p for p in DEFAULT_OODLE if os.path.isfile(p)), None)
    payload = mc.load_resource_payload(path, oodle)
    base = os.path.basename(path)
    res_id = _cloth_res_id(payload, base)
    out = []
    for lod, pkg in enumerate(mc.locate_clothpackages(payload)):
        body = pkg.bodies[0]
        V = mc.sim_vertex_count(body)
        sec = {}
        for x in body.sections:
            sec.setdefault(x.type, []).append(x.payload)
        kinds = {}
        on = list(sec.get(4529, [b""])[0])
        buf, q = sec.get(4531, [b""])[0], sec.get(4532, [b""])[0]
        en = [k for k, x in enumerate(on) if x]
        if en and buf and len(q) >= 16 * (max(en) + 1):
            nb = len(buf) // len(en)
            for j, k in enumerate(en):
                _, sc, off, _ = struct.unpack_from("<i3f", q, 16 * k)
                kinds[k] = [buf[j * nb + i] * sc + off for i in range(V)]
        rest = sec[4363][0]
        p26 = sec.get(4357, [b""])[0]
        out.append({"key": _cloth_key(res_id, mc.body_name(body), lod, base), "V": V, "source": base,
                    "rest_z": [struct.unpack_from("<f", rest, 16 * i + 8)[0] for i in range(V)], "kinds": kinds,
                    "p26": struct.unpack_from("<f", p26, 26)[0] if len(p26) >= 30 else None})
    return out


def synthetic_pervertex():
    """The selftest cylinder as a per-vertex reference: kind 0 = depth below the top (0 top .. 1 hem)."""
    fp = synthetic_fingerprint()
    z = [r[2] for r in fp.rest[:fp.V]]
    zt, zb = max(z), min(z)
    return [{"key": "synthetic0", "V": fp.V, "source": "synthetic", "rest_z": z, "p26": None,
             "kinds": {0: [(zt - v) / (zt - zb) for v in z]}}]


def load_pervertex(args):
    if getattr(args, "fingerprint", None):
        raise ProbeError(USAGE, "slots needs the cloth .data (--cloth) for per-vertex data, not a fingerprint JSON")
    if getattr(args, "synthetic", False):
        return synthetic_pervertex()
    paths = args.cloth or [p for p in DEFAULT_KILT_CLOTHS if os.path.isfile(p)]
    refs = []
    for p in paths:
        refs += pervertex_from_cloth(p, getattr(args, "oodle", None))
    return refs


def _match_ref(refs, h):
    """The reference LOD for an instance: same V; if several, the one whose +26 scalar equals +0xBC."""
    same = [r for r in refs if r["V"] == h["V"]]
    if len(same) > 1:
        same = [r for r in same if r["p26"] is not None and abs(r["p26"] - h["bc"]) < 1e-4] or same
    return same[0] if len(same) == 1 else None


def _rank(a):
    order = sorted(range(len(a)), key=lambda i: a[i])
    r, i = [0.0] * len(a), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and a[order[j + 1]] == a[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def _pearson(x, y):
    n = len(x)
    if n < 3:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxx, syy = sum((a - mx) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    if sxx <= 0 or syy <= 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sxx * syy)


def _spearman(x, y):
    return _pearson(_rank(x), _rank(y))


def _qs(a):
    s = sorted(a)
    pick = lambda p: s[min(len(s) - 1, int(round(p * (len(s) - 1))))]
    return {"p50": round(pick(0.5), 5), "p90": round(pick(0.9), 5), "max": round(s[-1], 5)} if s else None


def slots_sample(proc, insts, seconds, hz, on_first=None):
    """Sample each instance's slots 0, 1 and 3 at hz for seconds (the slot pointers re-read every sample).
    Per particle: the largest and the summed |slot0 - slot3|, and the largest |slot0 - slot1|; and every
    non-zero w lane seen in slots 0 and 3. on_first() runs once, after the first tick with a valid sample.
    Returns ({object: state}, samples taken, lost)."""
    st = slots_state(insts)
    dt, t0, n, lost = 1.0 / hz, time.time(), 0, False
    while True:
        due = t0 + n * dt
        now = time.time()
        if now - t0 >= seconds:
            break
        if due > now:
            time.sleep(due - now)
        n += 1
        if not proc.alive():
            lost = True
            break
        if slots_tick(proc, insts, st) and on_first is not None:
            try:
                on_first()
            except Exception as e:                     # never lose the sampling over the signal file
                log(f"warning: ready signal failed: {e}")
            on_first = None
    return st, n, lost


def slots_state(insts):
    st = {}
    for o, h in insts:
        V = h["V"]
        st[o] = {"V": V, "valid": 0, "bad": 0, "reseated": 0, "slot0": h["slots"][0][0], "vt": h["vt"],
                 "max03": [0.0] * V, "sum03": [0.0] * V, "max01": [0.0] * V, "n01": 0, "w": {},
                 "crc0": None, "crc3": None, "chg0": 0, "chg3": 0,
                 "cmax03": [0.0] * V, "prev03": None, "prevP0": None, "glitch": 0}
    return st


GLITCH_STEP_M = 0.10      # median particle, metres; see _glitch_tick


def _glitch_tick(d01, dpv):
    """True for a torn read of slot 0. Window W5's background glitch ticks (2026-12-04) moved the median
    particle about 0.27 m away from BOTH slot 1 (the previous solver frame, within 1 mm of slot 0 in every
    dump) and slot 3, while clean ticks never moved any particle 15.5 mm from slot 1 nor 32 mm from slot 3
    in 600 ticks. So: the median particle more than GLITCH_STEP_M from slot 1 AND from the last good tick.
    Real fast motion still agrees with slot 1; a bad slot 1 alone leaves slot 0 agreeing with the last good
    tick; a cloth far from its slot-3 target (a freed hem, T1) is never judged here. Without slot 1, the
    last good tick alone decides, at 2.5 x the step (a tick is 0.1 s at 10 Hz, several solver frames)."""
    if dpv is None:
        return False                               # nothing to compare yet: the two-tick max covers it
    mpv = sorted(dpv)[len(dpv) // 2]
    if d01 is None:
        return mpv > 2.5 * GLITCH_STEP_M
    return sorted(d01)[len(d01) // 2] > GLITCH_STEP_M and mpv > GLITCH_STEP_M


def slots_tick(proc, insts, st):
    """One sample of every instance into st (see slots_sample). True if any instance read validly."""
    anyv = False
    for o, _ in insts:
        s = st[o]
        V = s["V"]
        h = _inst_header(proc, o)
        if not h or h["V"] != V or h["vt"] != s["vt"]:
            s["bad"] += 1
            continue
        (a0, n0), (a1, n1), _, (a3, n3), _ = h["slots"]
        if a0 != s["slot0"]:
            s["reseated"] += 1
            s["slot0"] = a0
        b0 = proc.read(a0, 16 * V) if a0 and n0 >= V else None
        b3 = proc.read(a3, 16 * V) if a3 and n3 >= V else None
        if b0 is None or b3 is None:
            s["bad"] += 1
            continue
        # per-tick change: a resting sim leaves slot 0 still while the animated slot 3 moves; a paused
        # game loop (e.g. in the background) leaves both still
        c0, c3 = zlib.crc32(b0), zlib.crc32(b3)
        if s["crc0"] is not None:
            s["chg0"] += c0 != s["crc0"]
            s["chg3"] += c3 != s["crc3"]
        s["crc0"], s["crc3"] = c0, c3
        P0, P3 = struct.unpack(f"<{4 * V}f", b0), struct.unpack(f"<{4 * V}f", b3)
        if not (all(map(math.isfinite, P0)) and all(map(math.isfinite, P3))):
            s["bad"] += 1
            continue
        b1 = proc.read(a1, 16 * V) if a1 and n1 >= V else None
        P1 = struct.unpack(f"<{4 * V}f", b1) if b1 is not None else None
        if P1 is not None and not all(map(math.isfinite, P1)):
            P1 = None
        dist = lambda A, B, k: math.sqrt((A[k] - B[k]) ** 2 + (A[k + 1] - B[k + 1]) ** 2 + (A[k + 2] - B[k + 2]) ** 2)
        d03 = [dist(P0, P3, 4 * i) for i in range(V)]
        d01 = [dist(P0, P1, 4 * i) for i in range(V)] if P1 is not None else None
        pv = s["prevP0"]
        dpv = [dist(P0, pv, 4 * i) for i in range(V)] if pv is not None else None
        if _glitch_tick(d01, dpv):
            s["glitch"] += 1                       # a torn read of slot 0: dropped, and it breaks the
            s["prev03"] = None                     # two-tick chain so the next tick can't pair with it
            continue
        mx, sm, m1, cm, prev = s["max03"], s["sum03"], s["max01"], s["cmax03"], s["prev03"]
        for i in range(V):
            d = d03[i]
            sm[i] += d
            if d > mx[i]:
                mx[i] = d
            if prev is not None:                   # confirmed: what two consecutive ticks both reached
                c = d if d < prev[i] else prev[i]
                if c > cm[i]:
                    cm[i] = c
            if d01 is not None and d01[i] > m1[i]:
                m1[i] = d01[i]
        s["prev03"], s["prevP0"] = d03, P0
        if P1 is not None:
            s["n01"] += 1
        for name, arr in (("slot0", P0), ("slot3", P3)):
            for i in range(V):
                w = arr[4 * i + 3]
                if w != 0.0:
                    key = f"{name}:{w:.6g}"
                    if key in s["w"] or len(s["w"]) < 16:
                        s["w"][key] = s["w"].get(key, 0) + 1
        s["valid"] += 1
        anyv = True
    return anyv


def slots_report(o, h, s, ref):
    """One instance's summary; per-particle arrays go to the run file. per_particle_max (and by_height,
    by_kind, the file's max03) is the two-tick-confirmed maximum: what two consecutive good ticks both
    reached, so no single torn read can raise it. per_particle_max_raw keeps the plain maximum."""
    V, nv = s["V"], max(1, s["valid"])
    mean03 = [x / nv for x in s["sum03"]]
    e = {"object": hexaddr(o), "V": V, "bc": round(h["bc"], 5),
         "gravity_obj180": [round(x, 4) if math.isfinite(x) else None for x in h["grav"]],
         "gravity_sign_byte": f"{h['grav_sign']:02x}", "samples": s["valid"], "bad": s["bad"],
         "changed_ticks": {"slot0": s["chg0"], "slot3": s["chg3"], "of": max(0, s["valid"] - 1)},
         "glitch_ticks": s["glitch"],
         "reseated": s["reseated"], "slot0_to_slot3_m": {"per_particle_max": _qs(s["cmax03"]),
                                                         "per_particle_max_raw": _qs(s["max03"]),
                                                         "per_particle_mean": _qs(mean03)},
         "slot0_to_slot1_m": {"per_particle_max": _qs(s["max01"]), "samples": s["n01"]} if s["n01"] else None,
         "w_nonzero": s["w"] or None, "matched": ref["key"] if ref else None}
    if ref and s["valid"]:
        z = ref["rest_z"]
        zt, zb = max(z), min(z)
        groups = {}                                 # band 0 = top (waist) .. 4 = hem, by rest Z
        for i in range(V):
            groups.setdefault(min(4, int((zt - z[i]) / (zt - zb + 1e-9) * 5)), []).append(i)
        e["by_height"] = [{"band": b, "z": [round(min(z[i] for i in idx), 3), round(max(z[i] for i in idx), 3)],
                           "n": len(idx), "max03_mean": round(sum(s["cmax03"][i] for i in idx) / len(idx), 5),
                           "max03_max": round(max(s["cmax03"][i] for i in idx), 5)}
                          for b, idx in sorted(groups.items())]
        e["by_kind"] = {}
        for k, vals in sorted(ref["kinds"].items()):
            e["by_kind"][str(k)] = {"range": [round(min(vals), 4), round(max(vals), 4)],
                                    "spearman_vs_max03": (lambda r: None if r is None else round(r, 3))(
                                        _spearman(vals, s["cmax03"]))}
    parts = {"object": hexaddr(o), "V": V, "max03": [round(x, 5) for x in s["cmax03"]],
             "max03_raw": [round(x, 5) for x in s["max03"]],
             "mean03": [round(x, 5) for x in mean03], "max01": [round(x, 5) for x in s["max01"]]}
    return e, parts


# =========================================================================== commands

def _finite(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: _finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_finite(v) for v in o]
    return o


def out(obj, code, args=None, file_extra=None):
    """Print the one JSON object (harness contract v1). With --run-dir, also write it there
    (plus `file_extra`, e.g. every sample) as memprobe_<cmd>.json. Non-finite floats become null."""
    obj = _finite({"tool": TOOL, "contract": CONTRACT, **obj})
    file_extra = _finite(file_extra) if file_extra else None
    obj["ok"] = code == OK
    obj.setdefault("error", None)
    obj.setdefault("pid", None)
    run_dir = getattr(args, "run_dir", None) if args is not None else None
    obj["run_dir"] = os.path.abspath(run_dir) if run_dir else None
    obj["granted"] = getattr(args, "granted", None) if args is not None else None
    has_samples = bool(file_extra) and file_extra.get("samples") is not None
    if run_dir:
        path = os.path.abspath(os.path.join(run_dir, f"memprobe_{obj.get('cmd') or 'run'}.json"))
        if "samples_file" in obj:
            obj["samples_file"] = path if has_samples else None
        try:
            os.makedirs(run_dir, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump({**obj, **(file_extra or {})}, f, indent=1, default=str)
            obj["file"] = path
        except OSError as e:
            log(f"warning: could not write to --run-dir: {e}")
            if "samples_file" in obj:
                obj["samples_file"] = None
    indent = 1 if (args is not None and getattr(args, "pretty", False)) else None
    print(json.dumps(obj, indent=indent, default=str))
    return code


def cmd_ps(args):
    names = [n.strip() for n in (args.name or "").split(",") if n.strip()]
    procs = win().processes()
    if names:
        want = {n.lower() for n in names}
        procs = [p for p in procs if p["name"].lower() in want]
    else:
        procs = [p for p in procs if p["name"].lower() in {n.lower() for n in DEFAULT_NAMES}]
    return out({"cmd": "ps", "processes": procs}, OK if procs else NOT_FOUND, args)


def cmd_regions(args):
    with open_target(args) as p:
        regs = select_regions(p, args)
        summ = {}
        for r in regs:
            k = f"{TYPE_NAMES.get(r.type)}/{hex(r.protect & 0xFF)}"
            s = summ.setdefault(k, {"regions": 0, "bytes": 0})
            s["regions"] += 1
            s["bytes"] += r.size
        res = None
        if args.resident:
            res = 0
            for r in regs:
                off = 0
                while off < r.size:
                    n = min(CHUNK, r.size - off)
                    res += sum(x[1] for x in p.resident_runs(r.base + off, n))
                    off += n
        mods = p.modules()
        main = mods[0] if mods else None
        o = {"cmd": "regions", "pid": p.pid, "regions": len(regs), "bytes": sum(r.size for r in regs),
             "resident_bytes": res, "by_type": summ,
             "main_module": {"name": main["name"], "base": hexaddr(main["base"]), "size": main["size"]} if main else None}
        if args.list:
            o["list"] = [r.info() for r in regs[:args.list]]
        return out(o, OK, args)


def cmd_scan(args):
    with open_target(args) as p:
        regs = select_regions(p, args)
        if args.hex:
            rx, n, literal = hex_pattern(args.hex)
            m = RegexMatcher("hex", rx, args.align or 1, args.max_hits)
            ov = n
        elif args.ascii:
            m = LiteralMatcher("ascii", args.ascii.encode("latin-1"), args.align or 1, args.max_hits)
            ov = len(m.needle)
        elif args.utf16:
            m = LiteralMatcher("utf16", args.utf16.encode("utf-16-le"), args.align or 2, args.max_hits)
            ov = len(m.needle)
        elif args.u64 is not None:
            m = LiteralMatcher("u64", struct.pack("<Q", parse_int(args.u64)), args.align or 1, args.max_hits)
            ov = 8
        elif args.u32 is not None:
            m = LiteralMatcher("u32", struct.pack("<I", parse_int(args.u32) & 0xFFFFFFFF), args.align or 1, args.max_hits)
            ov = 4
        elif args.f32:
            vals = [float(x) for x in args.f32.split(",")]
            if args.tol or args.spacing != 1:
                m = F32Matcher("f32", vals, args.tol, args.spacing, args.align or 4, args.max_hits)
            else:
                m = LiteralMatcher("f32", struct.pack("<%df" % len(vals), *vals), args.align or 4, args.max_hits)
            ov = 4 * len(vals) * args.spacing
        elif args.ptr:
            tgt = p.parse_addr(args.ptr)
            m = PtrMatcher("ptr", tgt, args.window, args.align or 8, args.max_hits)
            ov = 8
        else:
            raise ProbeError(USAGE, "scan needs one of --hex --ascii --utf16 --u64 --u32 --f32 --ptr")
        t0 = time.time()
        st = scan_regions(p, regs, [m], overlap=ov, resident=not args.all_pages,
                          deadline=(t0 + args.timeout) if args.timeout else None)
        r = m.result()
        if args.modules:
            r["hits_module"] = [p.module_of(int(h if isinstance(h, str) else h[0], 16)) for h in r["hits"]]
        o = {"cmd": "scan", "pid": p.pid, "seconds": round(time.time() - t0, 2), **st, **r}
        return out(o, OK if r["count"] else NOT_FOUND, args)


def cmd_read(args):
    with open_target(args) as p:
        a = p.parse_addr(args.addr)
        d = p.read(a, args.len)
        if d is None:
            return out({"cmd": "read", "pid": p.pid, "addr": hexaddr(a), "error": "unreadable"}, NOT_FOUND, args)
        o = {"cmd": "read", "pid": p.pid, "addr": hexaddr(a), "len": len(d), "module": p.module_of(a)}
        o["values"] = decode_as(d, args.as_)
        return out(o, OK, args)


def decode_as(d, kind):
    if kind == "hex":
        return [d[i:i + 16].hex(" ") for i in range(0, len(d), 16)]
    fmt = {"f32": "f", "u32": "I", "i32": "i", "u64": "Q"}[kind]
    n = len(d) // struct.calcsize(fmt)
    vals = struct.unpack_from("<%d%s" % (n, fmt), d)
    if kind == "f32":
        return [round(v, 6) if math.isfinite(v) else str(v) for v in vals]
    if kind == "u64":
        return [hexaddr(v) for v in vals]
    return list(vals)


def cmd_chain(args):
    with open_target(args) as p:
        a = p.parse_addr(args.base)
        offs = [parse_int(o) for o in args.offsets]
        steps = [{"addr": hexaddr(a), "module": p.module_of(a)}]
        for o in offs[:-1]:
            v = p.u64(a + o)
            if v is None:
                return out({"cmd": "chain", "pid": p.pid, "steps": steps,
                            "error": f"unreadable at {hexaddr(a + o)}"}, NOT_FOUND, args)
            steps.append({"read_at": hexaddr(a + o), "value": hexaddr(v), "module": p.module_of(v)})
            a = v
        final = a + (offs[-1] if offs else 0)
        d = p.read(final, args.len)
        return out({"cmd": "chain", "pid": p.pid, "steps": steps, "final": hexaddr(final),
                    "values": decode_as(d, args.as_) if d is not None else None},
                   OK if d is not None else NOT_FOUND, args)


def cmd_watch(args):
    with open_target(args) as p:
        a = p.parse_addr(args.addr)
        size = struct.calcsize({"f32": "f", "u32": "I", "i32": "i", "u64": "Q", "hex": "B"}[args.as_]) * args.count
        rows, t0 = [], time.time()
        nxt = t0
        while time.time() - t0 <= args.seconds:
            d = p.read(a, size)
            rows.append([round(time.time() - t0, 3), decode_as(d, args.as_) if d is not None else None])
            nxt += 1.0 / args.hz
            time.sleep(max(0.0, nxt - time.time()))
        changed = len({json.dumps(r[1]) for r in rows}) > 1
        return out({"cmd": "watch", "pid": p.pid, "addr": hexaddr(a), "samples": rows, "changed": changed},
                   OK if any(r[1] is not None for r in rows) else NOT_FOUND, args)


def cmd_hot(args):
    with open_target(args) as p:
        regs = p.regions((MEM_PRIVATE,), writable=True, max_region=args.max_region)
        t0 = time.time()
        hot, total = hot_pages(p, regs, args.passes, args.interval, not args.all_pages)
        runs = merge_pages(hot)
        runs.sort(key=lambda r: -r[1])
        return out({"cmd": "hot", "pid": p.pid, "seconds": round(time.time() - t0, 2), "pages_seen": total,
                    "hot_pages": len(hot), "hot_bytes": len(hot) * PAGE, "runs": len(runs),
                    "largest_runs": [[hexaddr(a), n] for a, n in runs[:args.max_hits]]},
                   OK if hot else NOT_FOUND, args)


def cmd_fingerprint(args):
    fps = load_fingerprints(args)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump({"tool": TOOL, "fingerprints": [fp.to_json() for fp in fps]}, f)
    o = {"cmd": "fingerprint", "fingerprints": [fp.summary() for fp in fps], "written": args.out}
    if args.detail:
        for fp, s in zip(fps, o["fingerprints"]):
            s["pinned"] = fp.pinned
            s["waist"] = fp.waist
            s["hem"] = fp.hem
            s["rest_first4"] = [[round(c, 5) for c in p] for p in fp.rest[:4]]
    return out(o, OK, args)


def cmd_kilt(args):
    if args.lod is None and not args.addr:
        args.lod = "lod0"
    if args.up.lstrip("+-") not in ("x", "y", "z") or len(args.up.lstrip("+-")) != 1:
        raise ProbeError(USAGE, f"--up must be x, y or z with an optional sign, not {args.up!r}")
    if not args.hz > 0 or args.seconds < 0 or args.max_buffers < 1:
        raise ProbeError(USAGE, "--hz must be > 0, --seconds >= 0, --max-buffers >= 1")
    if args.ready_file and os.path.exists(args.ready_file):
        os.remove(args.ready_file)         # a leftover from an earlier run must not signal this one
    fps = load_fingerprints(args)
    byk = {fp.key: fp for fp in fps}
    axis = "xyz".index(args.up.lstrip("+-"))
    sign = -1.0 if args.up.startswith("-") else 1.0
    with open_target(args) as p:
        rep = {"cmd": "kilt", "pid": p.pid, "samples_t0_epoch": None, "samples_file": None,
               "fingerprints": [fp.summary() for fp in fps]}
        t0 = time.time()
        if args.addr:
            if not args.layout or len(fps) != 1:
                raise ProbeError(USAGE, "--addr needs --layout and exactly one fingerprint (--lod)")
            fp = fps[0]
            c = classify(p, fp, p.parse_addr(args.addr), args.layout)
            cands = [dict(c, found_by="addr")] if c else []
        else:
            cands = locate(p, fps, args, rep)
        rep["locate_seconds"] = round(time.time() - t0, 2)
        shown = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cands[:20]]
        rep["candidates"] = shown
        usable = [c for c in cands if c["shape_ok"] and c["kind"] != "rest_copy"]
        if not usable:
            rep["error"] = "kilt particle buffer not located"
            return out(rep, NOT_FOUND, args)
        live = [c for c in usable if c["kind"] == "live"]
        if not live and not args.allow_static:
            rep["error"] = ("only static copies of the kilt found (paused game, or the sim is not running); "
                            "--allow-static samples them anyway")
            return out(rep, NOT_FOUND, args)
        live = live or usable
        rep["locator"] = {k: v for k, v in live[0].items() if not k.startswith("_")}
        if args.locate_only:
            return out(rep, OK, args)
        picks = live[:args.max_buffers]
        rep["live_buffers"] = len([c for c in usable if c["kind"] == "live"])
        per, prim_rows = [], None
        sl = None                                   # --slots: [(object, header)] and their state
        if args.slots:
            vt_s = None if args.slots_instance else cloth_vtable(p, {})
            objs = ([p.parse_addr(a) for a in args.slots_instance.split(",") if a.strip()] if args.slots_instance
                    else [p.parse_addr(c["object"]) for c in rep.get("cloth_instances") or []])
            got = []
            for o in objs:
                h = _inst_header(p, o)
                if _inst_ok(h, vt_s):
                    got.append((o, h))
            if got:
                sl = (got[:16], slots_state(got[:16]))
            else:
                rep["slots_error"] = "no cloth instance to sample: the locate found none through the vtable"

        def ready(addr):
            # Tell the orchestrator sampling has started: the buffer is found and one valid sample read.
            # Written atomically; never written when the locate fails or no sample is valid.
            if not args.ready_file:
                return
            path = os.path.abspath(args.ready_file)
            now = time.time()
            try:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path + ".tmp", "w", encoding="utf-8") as f:
                    json.dump({"t": round(now, 3), "pid": p.pid, "addr": hexaddr(addr),
                               "found_by": rep["locator"].get("found_by"),
                               "locate_seconds": rep["locate_seconds"]}, f)
                os.replace(path + ".tmp", path)
                rep["ready_file"] = path
                rep["ready_after_s"] = round(now - t0, 2)
            except OSError as e:               # never lose the samples over the signal file
                rep["ready_error"] = str(e)

        for c in picks:
            st, rows = sample(p, byk[c["fp"]], c["_addr"], c["layout"], args.seconds / len(picks)
                              if (args.split and args.all_buffers) else args.seconds, args.hz, axis, sign,
                              follow=c.get("_follow"), on_first=ready if prim_rows is None else None,
                              follow_check=c.get("_follow_check"),
                              on_tick=(lambda: slots_tick(p, sl[0], sl[1])) if (sl and prim_rows is None) else None)
            e = {"addr": c["addr"], "fp": c["fp"], "layout": c["layout"], **st}
            if prim_rows is None:
                prim_rows = _export_rows(rows)
                rep["samples_t0_epoch"] = st["t0_epoch"]
            if args.samples:
                e["samples"] = _export_rows(rows)
            per.append(e)
            if not args.all_buffers:
                break
        prim = per[0]
        rep["rest"] = {"hem_drop_m": round(byk[picks[0]["fp"]].rest_drop, 4), "up": args.up,
                       "axis": "xyz"[axis], "sign": sign,
                       "ratio": "sign * (waist - hem) / hem_drop_m, waist and hem along `axis`"}
        rep["stats"] = {k: prim[k] for k in ("n", "valid", "invalid", "unreadable", "reseated", "instance_lost",
                                             "unchanged", "hem_drop_m", "ratio_to_rest")}
        extra = {"samples": prim_rows, "sample_columns": ["t_s", "hem_z_m", "waist_z_m"]}
        if sl:
            try:
                pv = load_pervertex(args)
            except ProbeError as e:
                pv, rep["slots_refs_error"] = [], e.msg if hasattr(e, "msg") else str(e)
            except Exception as e:                      # a reference that won't load must not cost the run
                pv, rep["slots_refs_error"] = [], str(e)
            summ, parts = [], []
            for o, h in sl[0]:
                e_, pp = slots_report(o, h, sl[1][o], _match_ref(pv, h))
                summ.append(e_)
                parts.append(pp)
            rep["slots"] = summ
            extra["slots_particles"] = parts
        if not p.alive():
            rep["error"] = "the game exited during sampling"
            return out(rep, NO_PROCESS, args, file_extra=extra)
        if args.asset_cloth or args.asset_synthetic:
            try:
                arefs = []
                if args.asset_synthetic:
                    pk, bd, Vs = synthetic_asset()
                    arefs.append(AssetRef("synthetic0", pk, bd, "synthetic", Vs))
                for f in args.asset_cloth or []:
                    arefs += asset_refs_from_cloth(f, getattr(args, "oodle", None))
                arep = {}
                asset_scan(p, arefs, _NS(wide=False, all_pages=args.all_pages, max_region=args.max_region,
                                         timeout=args.asset_timeout, max_diffs=16), arep, None, stop_when_found=True)
                rep["asset"] = {"references": [r.summary() for r in arefs], "search": arep.get("search"),
                                "summary": arep.get("summary"), "packages": arep.get("packages")}
            except Exception as e:                      # the verdict's rows are already in hand
                rep["asset"] = {"error": f"{type(e).__name__}: {e}"}
        if args.samples:
            rep["samples"] = prim_rows
        if len(per) > 1:
            rep["buffers"] = per
        if not prim["valid"]:
            rep["error"] = "no valid sample: the buffer stopped holding the cloth"
        return out(rep, OK if prim["valid"] else NOT_FOUND, args, file_extra=extra)


def cmd_asset(args):
    if args.max_diffs < 0 or (args.timeout is not None and args.timeout < 0):
        raise ProbeError(USAGE, "--max-diffs and --timeout must be >= 0")
    refs = load_asset_refs(args)
    with open_target(args) as p:
        rep = {"cmd": "asset", "pid": p.pid, "references": [r.summary() for r in refs]}
        vt = None
        if args.instance:
            vt = cloth_vtable(p, rep)
            if not vt:
                rep["instances_skipped"] = "no verified cloth vtable for this exe (see vtable / build)"
        dumps = asset_scan(p, refs, args, rep, vt)
        found = rep["summary"]["packages_resident"] > 0
        if not found:
            rep["error"] = ("no reference cloth package found in the scanned memory: "
                            + ("the body name is there, but no copy has the package's framing"
                               if rep["summary"]["name_hits"] else "no body name hit"))
        return out(rep, OK if found else NOT_FOUND, args, file_extra={"instance_dumps": dumps} if dumps else None)


def cmd_slots(args):
    if args.seconds <= 0 or args.hz <= 0 or args.max_instances <= 0:
        raise ProbeError(USAGE, "--seconds, --hz and --max-instances must be > 0")
    want = {int(x) for x in args.v.split(",")} if args.v else None
    if args.instance and args.instances_from:
        raise ProbeError(USAGE, "--instance and --instances-from are exclusive")
    if args.ready_file and os.path.exists(args.ready_file):
        os.remove(args.ready_file)             # a leftover from an earlier run must not signal this one
    refs = load_pervertex(args)
    with open_target(args) as p:
        rep = {"cmd": "slots", "pid": p.pid, "references": [{"key": r["key"], "V": r["V"], "source": r["source"],
                                                             "kinds": sorted(r["kinds"]), "p26": r["p26"]} for r in refs]}
        vt = cloth_vtable(p, rep)
        t_start = time.time()
        if args.instances_from:
            try:
                with open(args.instances_from, encoding="utf-8") as f:
                    src = json.load(f)
            except (OSError, ValueError) as e:
                raise ProbeError(USAGE, f"--instances-from: cannot read {args.instances_from}: {e}")
            if src.get("pid") != p.pid:
                raise ProbeError(USAGE, f"--instances-from holds pid {src.get('pid')}, not {p.pid}: addresses "
                                        "from another process mean nothing here")
            listed = src.get("cloth_instances") or src.get("instances") or []
            addrs = [p.parse_addr(e["object"]) for e in listed if e.get("object")]
            rep["instances_from"] = {"file": os.path.abspath(args.instances_from), "listed": len(addrs)}
        elif args.instance:
            addrs = [p.parse_addr(a) for a in args.instance.split(",") if a.strip()]
        elif vt:
            addrs = find_instances(p, args, rep, vt)
        else:
            rep["error"] = "no verified cloth vtable for this exe (see vtable / build); pass --instance"
            return out(rep, NOT_FOUND, args)
        insts = []
        for o in addrs:
            h = _inst_header(p, o)
            if _inst_ok(h, None if args.instance else vt) and (want is None or h["V"] in want):
                insts.append((o, h))
        rep["instances_found"] = len(insts)
        insts = insts[:args.max_instances]
        if not insts:
            rep["error"] = "no cloth instance to sample" + (f" with V in {sorted(want)}" if want else "")
            return out(rep, NOT_FOUND, args)

        def ready():
            if not args.ready_file:
                return
            path = os.path.abspath(args.ready_file)
            now = time.time()
            try:
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path + ".tmp", "w", encoding="utf-8") as f:
                    json.dump({"t": round(now, 3), "pid": p.pid, "instances": len(insts),
                               "found_by": "instances-from" if args.instances_from else
                               "instance" if args.instance else "vtable",
                               "search_seconds": (rep.get("search") or {}).get("seconds")}, f)
                os.replace(path + ".tmp", path)
                rep["ready_file"] = path
                rep["ready_after_s"] = round(now - t_start, 2)
            except OSError as e:
                rep["ready_error"] = str(e)

        st, n, lost = slots_sample(p, insts, args.seconds, args.hz, on_first=ready)
        rep["sampling"] = {"seconds": args.seconds, "hz": args.hz, "ticks": n}
        summ, parts = [], []
        for o, h in insts:
            e, pp = slots_report(o, h, st[o], _match_ref(refs, h))
            summ.append(e)
            parts.append(pp)
        rep["instances"] = summ
        if lost:
            rep["error"] = "the game exited during sampling"
            return out(rep, NO_PROCESS, args, file_extra={"particles": parts})
        ok = any(e["samples"] for e in summ)
        if not ok:
            rep["error"] = "no valid sample"
        return out(rep, OK if ok else NOT_FOUND, args, file_extra={"particles": parts})


# =========================================================================== selftest

def _child_main(argv):
    """Selftest target: hold known values in memory, animate a fake kilt, wait for stdin EOF."""
    import ctypes
    fp = synthetic_fingerprint()
    marker = os.urandom(16)
    blk = ctypes.create_string_buffer(65536)                   # a big block: its middle page is all ours
    ctypes.memmove(ctypes.addressof(blk) + 32768, marker, 16)
    text = b"grb_memprobe selftest " + marker.hex().encode()
    sbuf = ctypes.create_string_buffer(text)
    wtext = ("GRB probe \u2713 " + marker.hex()[:8]).encode("utf-16-le")
    wbuf = ctypes.create_string_buffer(wtext)
    vec = (ctypes.c_float * 4)(1234.5, -987.25, 42.0625, 1.0)
    u64v = int.from_bytes(os.urandom(8), "little") | (1 << 62)
    u64b = (ctypes.c_uint64 * 2)(u64v, 0)
    mid = (ctypes.c_uint64 * 4)(0, ctypes.addressof(vec), 0, 0)    # [mid+0x8] -> vec
    root = (ctypes.c_uint64 * 8)()
    root[3] = ctypes.addressof(mid)                                # [root+0x18] -> mid
    Vp = len(fp.rest)

    keep = []

    def aligned(ctype, n, align=32, header=None):                  # SIMD-style 32-byte alignment
        raw = ctypes.create_string_buffer(ctypes.sizeof(ctype) * n + align + 16)
        keep.append(raw)
        a = ctypes.addressof(raw) + 16                             # room for an allocator-style header
        a += (-a) % align
        if header is not None:
            ctypes.c_uint64.from_address(a - 8).value = header
        return (ctype * n).from_address(a)
    aos = aligned(ctypes.c_float, Vp * 4, header=Vp * 16 + HEADER_FLAGS)   # like GRB's: size + 0x13
    aos_b = aligned(ctypes.c_float, Vp * 4)                                # a second copy, no header
    soa = aligned(ctypes.c_float, ((fp.V + 7) // 8) * 32)
    # a GRB-style cloth instance: vtable, (1, V), five {ptr, count} slots; slot 0 swaps A <-> B
    fake_vt = 0x7FF6_0000_0000 | (int.from_bytes(os.urandom(4), "little") << 4)
    inst = (ctypes.c_uint64 * 16)(fake_vt, (fp.V << 32) | 1, ctypes.addressof(aos), Vp,
                                  ctypes.addressof(soa), Vp, 0, Vp, 0, fp.V, 0, fp.V)
    # slot 3: a static "skinned target", the rest pose under the same yaw/T without the fold
    target = aligned(ctypes.c_float, Vp * 4)
    inst[8] = ctypes.addressof(target)
    # one pointer away from the instance: a params block holding gravity (0, 0, -10) at +4
    params = (ctypes.c_float * 8)(0.25, 0.0, 0.0, -10.0, 0.5, 3.14159, 0.0, 0.0)
    inst[12] = ctypes.addressof(params)

    def odd_copy(b):                                               # raw package bytes at an odd address
        raw = ctypes.create_string_buffer(len(b) + 8)
        keep.append(raw)
        a = ctypes.addressof(raw) + 3
        ctypes.memmove(a, b, len(b))
        return a
    asset_a = odd_copy(synthetic_asset()[0])                       # as loaded from the reference
    asset_b = odd_copy(synthetic_asset(flip_gravity=True)[0])      # STEP 1-style: gravity +10
    restb = ctypes.create_string_buffer(b"".join(struct.pack("<4f", *r) for r in fp.rest))
    yaw, T = math.radians(37.0), (1500.25, -2300.5, 118.75)
    cy, sy = math.cos(yaw), math.sin(yaw)
    ztop = max(r[2] for r in fp.rest[:fp.V])
    zbot = min(r[2] for r in fp.rest[:fp.V])
    stop = threading.Event()

    def pose(t):
        f = (t % 2.0) / 1.0
        f = f if f <= 1.0 else 2.0 - f                             # triangle wave 0..1..0, period 2 s
        zf = zbot + f * (ztop - zbot) / 2.0                        # fold line: hem .. mid-height
        pts = []
        for x, y, z, w in fp.rest[:fp.V]:
            if z < zf:                                             # fold the part below up (a cuff)
                z = 2 * zf - z
                rr = math.hypot(x, y)
                x, y = x * (rr + 0.02) / rr, y * (rr + 0.02) / rr
            pts.append((cy * x - sy * y + T[0], sy * x + cy * y + T[1], z + T[2], w))
        return pts

    def animate():
        t0 = time.time()
        nswap = 0
        while not stop.is_set():
            t = time.time() - t0
            pts = pose(t)
            for i, (x, y, z, w) in enumerate(pts):
                aos[4 * i], aos[4 * i + 1], aos[4 * i + 2], aos[4 * i + 3] = x, y, z, w
                aos_b[4 * i], aos_b[4 * i + 1], aos_b[4 * i + 2], aos_b[4 * i + 3] = x, y, z, w
                b, l = (i // 8) * 32, i % 8
                soa[b + l], soa[b + 8 + l], soa[b + 16 + l], soa[b + 24 + l] = x, y, z, w
            if int(t / 0.5) != nswap:                              # reseat slot 0 every 0.5 s
                nswap = int(t / 0.5)
                inst[2] = ctypes.addressof(aos_b) if nswap % 2 else ctypes.addressof(aos)
            time.sleep(1 / 60)

    for i, (x, y, z, w) in enumerate(fp.rest[:fp.V]):
        target[4 * i], target[4 * i + 1] = cy * x - sy * y + T[0], sy * x + cy * y + T[1]
        target[4 * i + 2], target[4 * i + 3] = z + T[2], w
    th = threading.Thread(target=animate, daemon=True)
    th.start()
    time.sleep(0.05)
    info = {"pid": os.getpid(), "marker": marker.hex(), "marker_addr": ctypes.addressof(blk) + 32768,
            "block_addr": ctypes.addressof(blk), "ascii": text.decode(), "ascii_addr": ctypes.addressof(sbuf),
            "utf16": wtext.decode("utf-16-le"), "utf16_addr": ctypes.addressof(wbuf),
            "vec_addr": ctypes.addressof(vec), "u64": u64v, "u64_addr": ctypes.addressof(u64b),
            "chain_root": ctypes.addressof(root), "chain_offsets": [0x18, 0x8, 0x0],
            "aos16_addr": ctypes.addressof(aos), "aos16_b_addr": ctypes.addressof(aos_b),
            "soa8x4_addr": ctypes.addressof(soa), "rest_addr": ctypes.addressof(restb),
            "fake_vtable": fake_vt, "instance_addr": ctypes.addressof(inst),
            "asset_a_addr": asset_a, "asset_b_addr": asset_b, "params_addr": ctypes.addressof(params)}
    sys.stdout.write(json.dumps(info) + "\n")
    sys.stdout.flush()
    threading.Timer(180, lambda: os._exit(0)).start()             # never outlive a stuck parent
    sys.stdin.read()
    stop.set()
    os._exit(0)


class _NS:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def selftest():
    checks = []

    def check(name, ok, detail=None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        log(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail is not None else ""))
        return ok

    # 0. the read-only guarantee, checked on this file's own source
    src = open(os.path.abspath(__file__), "r", encoding="utf-8").read()
    banned = ["Write" + "ProcessMemory", "Virtual" + "ProtectEx", "Create" + "RemoteThread",
              "Virtual" + "AllocEx", "NtWrite" + "VirtualMemory", "Set" + "ThreadContext",
              "Queue" + "UserAPC", "PROCESS_VM_" + "WRITE", "PROCESS_VM_" + "OPERATION",
              "PROCESS_CREATE_" + "THREAD", "PROCESS_ALL_" + "ACCESS"]
    check("source names no write/inject API", not [b for b in banned if b in src],
          [b for b in banned if b in src] or None)
    check("access mask is VM_READ|QUERY_INFORMATION", ACCESS == 0x0410, hex(ACCESS))

    me = os.path.abspath(__file__)
    child = subprocess.Popen([sys.executable, me, "_child"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL)
    try:
        line = child.stdout.readline()
        info = json.loads(line)
        pid = info["pid"]
        check("child started", pid == child.pid, pid)
        with Proc(pid) as p:
            regs = p.regions()
            r = p.region_of(info["marker_addr"])
            check("regions walk sees the marker's region", any(x.base <= info["marker_addr"] < x.base + x.size
                                                              for x in regs), r.info() if r else None)
            check("modules list the interpreter", any(m["name"].lower().startswith("python") for m in p.modules()))
            pe = pe_sections(p, p.modules()[0]["base"])
            bi = build_info(p, p.modules()[0])
            check("PE headers parse from the mapped image; no build string for a non-GRB exe",
                  bool(pe and pe[1] > 0 and pe[2]) and bi["changelist"] is None and "timedatestamp" in bi,
                  {"sections": [s[0] for s in pe[2]] if pe else None, "why": bi.get("why")})

            def scan1(m, ov):
                scan_regions(p, regs, [m], overlap=ov, resident=False)
                return m.hits

            mk = bytes.fromhex(info["marker"])
            pat = " ".join([mk[:4].hex(" "), "??", "??", mk[6:].hex(" ")])
            rx, n, _ = hex_pattern(pat)
            check("hex scan with wildcards finds the marker", info["marker_addr"] in scan1(RegexMatcher("hex", rx), n))
            check("ascii scan", info["ascii_addr"] in scan1(LiteralMatcher("a", info["ascii"].encode()), 64))
            check("utf16 scan", info["utf16_addr"] in scan1(LiteralMatcher("w", info["utf16"].encode("utf-16-le"), 2), 64))
            check("f32 scan with tolerance", info["vec_addr"] in scan1(F32Matcher("f", [1234.49, -987.26, 42.06], 0.02), 12))
            check("u64 scan", info["u64_addr"] in scan1(LiteralMatcher("q", struct.pack("<Q", info["u64"])), 8))
            mid_ptr = p.u64(info["chain_root"] + 0x18)
            hits = scan1(PtrMatcher("p", mid_ptr), 8)
            check("pointer scan (exact)", info["chain_root"] + 0x18 in [h if isinstance(h, int) else h[0] for h in hits])
            hits = scan1(PtrMatcher("p", info["vec_addr"] + 0x8, window=0x10), 8)
            check("pointer scan (window)", any((h if isinstance(h, int) else h[0]) == mid_ptr + 0x8 for h in hits))
            a = info["chain_root"]
            for o in info["chain_offsets"][:-1]:
                a = p.u64(a + o)
            a += info["chain_offsets"][-1]
            vals = struct.unpack("<3f", p.read(a, 12))
            check("pointer chain resolves to the vector", a == info["vec_addr"] and vals[0] == 1234.5, hexaddr(a))
            check("unreadable address reads as None", p.read(8, 8) is None)
            fp = synthetic_fingerprint()
            b1 = p.read(info["aos16_addr"], 64 * 16)
            time.sleep(0.15)
            b2 = p.read(info["aos16_addr"], 64 * 16)
            check("watch sees the animated buffer change", b1 != b2)
            priv = p.regions((MEM_PRIVATE,), writable=True)
            hot, total = hot_pages(p, priv, passes=3, interval=0.2, resident=False)
            hs = set(hot)
            a0 = info["aos16_addr"]
            pgs = set(range(a0 - a0 % PAGE, a0 + 64 * 16, PAGE))       # every page the buffer covers
            still = info["marker_addr"] - info["marker_addr"] % PAGE
            check("hot pages: the animated buffer is hot", pgs & hs, f"{len(hot)} of {total} pages hot")
            check("hot pages: a static page is not", still not in hs)
            check("resident filter keeps the marker", any(a0 <= info["marker_addr"] < a0 + n0
                                                         for a0, n0 in p.resident_runs(info["block_addr"], 65536)))
            # the kilt locator, end to end, on the synthetic cloth. GRB's vtable RVA means
            # nothing in python.exe, so the guard is stood in for by the child's fake vtable.
            global cloth_vtable
            real_vt = cloth_vtable
            cloth_vtable = lambda proc, report: info["fake_vtable"]
            try:
                args = _NS(all_pages=False, max_region=None, anchors=False, geometric=False, passes=3,
                           interval=0.2, layouts=None, wlane=False)
                rep = {}
                cands = locate(p, [fp], args, rep)
            finally:
                cloth_vtable = real_vt
            by = {c["_addr"]: c for c in cands}
            a0 = p.u64(info["instance_addr"] + 0x10)
            check("kilt vtable path: the instance is found, slot 0 is the locator",
                  cands and cands[0]["found_by"] == "vtable:slot0" and cands[0]["kind"] == "live"
                  and cands[0]["_addr"] in (info["aos16_addr"], info["aos16_b_addr"])
                  and rep.get("cloth_instances", [{}])[0].get("particles") == fp.V, (a0 and hexaddr(a0)))
            # the header path on a full pass 1 (the call above may stop early once slot 0 is found)
            cloth_vtable = lambda proc, report: info["fake_vtable"]
            try:
                rep = {}
                cands = locate(p, [fp], _NS(all_pages=False, max_region=None, anchors=False, geometric=False,
                                            passes=3, interval=0.2, layouts=None, wlane=False, no_early_stop=True), rep)
            finally:
                cloth_vtable = real_vt
            check("kilt header signature finds the buffer behind a size+0x13 header (full pass 1)",
                  any(c["_addr"] == info["aos16_addr"] and c["found_by"] in ("header", "vtable:slot0")
                      for c in cands) and rep["pass1"]["header"][-1]["count"] >= 1
                  and rep["pass1"].get("stopped_early") is None, rep["pass1"]["header"])
            args = _NS(all_pages=False, max_region=None, anchors=True, geometric=True, passes=3, interval=0.2,
                       layouts=None, wlane=True)
            rep = {}
            cands = locate(p, [fp], args, rep)
            kinds = {(c["_addr"], c["layout"]): c["kind"] for c in cands}
            check("kilt L1 (w lanes) finds the live AoS buffer",
                  kinds.get((info["aos16_addr"], "aos16")) == "live")
            check("kilt labels the rest-pose copy rest_copy", kinds.get((info["rest_addr"], "aos16")) == "rest_copy")
            check("kilt L3 (geometry) finds the SoA-8 buffer", kinds.get((info["soa8x4_addr"], "soa8x4")) == "live",
                  rep.get("pass3"))
            st, rows = sample(p, fp, info["aos16_addr"], "aos16", 2.2, 20)
            rt = st["ratio_to_rest"] or {}
            check("kilt sampling: hanging reads ~1, folded reads ~0",
                  st["valid"] >= 30 and rt.get("max", 0) > 0.9 and rt.get("min", 1) < 0.35, rt)
            st3, _ = sample(p, fp, info["aos16_addr"], "aos16", 1.3, 20, follow=info["instance_addr"] + 0x10)
            check("kilt sampling follows a reseated slot", st3["reseated"] >= 1 and st3["valid"] >= 15,
                  {"reseated": st3["reseated"], "valid": st3["valid"]})
            st2, _ = sample(p, fp, info["soa8x4_addr"], "soa8x4", 0.5, 20)
            check("kilt sampling works on SoA-8 too", st2["valid"] >= 5, st2["ratio_to_rest"])
            # the vanilla-pad run's candidates (2026-12-04): slot 3 live, slots 0/1 static (a resting sim)
            vp = [{"found_by": "vtable:slot3", "kind": "live", "shape_ok": True, "rigid": 1.0, "edges": 0.989,
                   "rigid_err": 0.0},
                  {"found_by": "vtable:slot0", "kind": "static", "shape_ok": True, "rigid": 1.0, "edges": 1.0,
                   "rigid_err": 0.00181},
                  {"found_by": "vtable:slot1", "kind": "static", "shape_ok": True, "rigid": 1.0, "edges": 1.0,
                   "rigid_err": 0.0018},
                  {"found_by": "header", "kind": "live", "shape_ok": True, "rigid": 0.99, "edges": 0.98, "rigid_err": 0.01}]
            rk = _rank_candidates(vp)
            check("kilt ranking: a resting slot 0 beats a live slot 3; slots 1-4 rank below a header hit",
                  rk[0]["found_by"] == "vtable:slot0" and rk[0]["kind"] == "live" and rk[0].get("resting")
                  and [c["found_by"] for c in rk[1:3]] == ["header", "vtable:slot3"], [c["found_by"] for c in rk])
            calls = []
            sst2 = scan_regions(p, regs[:50], [LiteralMatcher("x", b"\xde\xad")], stop=lambda: calls.append(1) or True)
            check("scan stop(): asked after the first chunk, ends the scan", sst2.get("stopped_early") is True
                  and len(calls) == 1, {k: sst2.get(k) for k in ("stopped_early", "bytes_read")})
            # which cloth data loaded: the raw package, found by its body name and diffed byte by byte
            pa, bodies, Va = synthetic_asset()
            aref = AssetRef("synthetic0", pa, bodies, "synthetic", Va)
            pb = synthetic_asset(flip_gravity=True)[0]
            lp = _motioncloth().locate_clothpackages(pa)
            want = ["body0 \u00a74357 +13", "body0 \u00a74398 +11"] * 2
            off_diff = [aref.where(i) for i in range(len(pa)) if pa[i] != pb[i]]
            check("asset: the synthetic package parses; vanilla vs flipped = 4 sign bytes, named by section",
                  len(lp) == 1 and (lp[0].start, lp[0].end) == (0, len(pa)) and off_diff == want
                  and [g[3] for g in aref.gravity] == [o + (2 if t == 4357 else 0) for o, _, t, _ in aref.sections
                                                         if t in (4357, 4398)],
                  off_diff)
            args = _NS(all_pages=False, wide=False, max_region=None, timeout=60.0, max_diffs=64)
            rep = {}
            dumps = asset_scan(p, [aref], args, rep, vt=info["fake_vtable"])
            cps = {int(c["addr"], 16): c for c in rep["packages"][0]["copies"]}
            ca, cb = cps.get(info["asset_a_addr"]), cps.get(info["asset_b_addr"])
            check("asset: the reference copy is found by its name and reads identical",
                  ca is not None and ca["identical"] and ca["framed"] and ca["unread_bytes"] == 0
                  and all(g["sign_byte"] == "c1" and g["same"] for g in ca["gravity"]),
                  {"copies": len(cps), "summary": rep["summary"]})
            check("asset: the flipped copy differs in exactly the 4 gravity sign bytes (c1 -> 41)",
                  cb is not None and cb["framed"] and cb["diff_bytes"] == 4
                  and [d["where"] for d in cb["diff_ranges"]] == want
                  and all(d["ref"] == "c1" and d["mem"] == "41" for d in cb["diff_ranges"])
                  and [g["sign_byte"] for g in cb["gravity"]] == ["41"] * 4
                  and all(g["reference_sign_byte"] == "c1" and g["value"] == [0.0, 0.0, 10.0] for g in cb["gravity"]),
                  cb and {"diff_bytes": cb["diff_bytes"], "where": [d["where"] for d in cb["diff_ranges"]]})
            mine = [i for i in rep.get("instances", []) if int(i["object"], 16) == info["instance_addr"]]
            check("asset --instance: the object is dumped and gravity (0,0,-10) is seen one pointer deep",
                  mine and any(g["path"] == "obj+0x60 -> +0x4" and g["value"] == [0.0, 0.0, -10.0]
                               for g in mine[0]["gravity_like"])
                  and any(d.get("at") == "0x60" for d in dumps or []),
                  mine and mine[0]["gravity_like"][:4])
            pk, bd, _ = synthetic_asset(name=("Sim_Absent_" + os.urandom(6).hex()).encode())
            absent = AssetRef("absent0", pk, bd, "synthetic")
            rep = {}
            asset_scan(p, [absent], args, rep)
            # slots (R1-R3): positions against the slot-3 target, per particle
            hits = find_instances(p, _NS(max_region=None, all_pages=False, timeout=60.0), {}, info["fake_vtable"])
            h = _inst_header(p, info["instance_addr"])
            sst, _, _ = slots_sample(p, [(info["instance_addr"], h)], 2.2, 20)
            ss = sst[info["instance_addr"]]
            zr = [r[2] for r in fp.rest[:fp.V]]
            top = [i for i in range(fp.V) if zr[i] > (max(zr) + min(zr)) / 2 + 0.03]
            check("slots: instance found by vtable; slot 0 meets the slot-3 target above the fold, not at the hem",
                  info["instance_addr"] in hits and _inst_ok(h) and ss["valid"] >= 20
                  and max(ss["max03"][i] for i in top) < 1e-4 and min(ss["max03"][i] for i in fp.hem) > 0.05,
                  {"valid": ss["valid"], "top_max": round(max(ss["max03"][i] for i in top), 6),
                   "hem_min": round(min(ss["max03"][i] for i in fp.hem), 4)})
            se, _ = slots_report(info["instance_addr"], h, ss, synthetic_pervertex()[0])
            check("slots: w lanes reported (the pinned ring's -1), height bands rise to the hem, kind 0 correlates",
                  set(k.split(":")[1] for k in (se["w_nonzero"] or {})) == {"-1"}
                  and len(se["gravity_obj180"]) == 3 and len(se["gravity_sign_byte"]) == 2
                  and se["changed_ticks"]["slot0"] >= se["changed_ticks"]["of"] // 2
                  and se["changed_ticks"]["slot3"] == 0
                  and se["by_height"][0]["max03_max"] < 1e-4 and se["by_height"][-1]["max03_mean"] > 0.05
                  and (se["by_kind"]["0"]["spearman_vs_max03"] or 0) > 0.5,
                  {"w": se["w_nonzero"], "kind0": se["by_kind"]["0"], "bands": [b["max03_mean"] for b in se["by_height"]]})
            check("slots: a garbage slot 1 (the child's SoA buffer) never gates a tick", ss["glitch"] == 0,
                  {"glitch": ss["glitch"], "valid": ss["valid"]})

            # injected glitches: a scripted process, tick by tick (no game, no child)
            class _Scripted:
                def __init__(self, V, frames, slot1=True):
                    self.frames, self.k = frames, 0
                    self.A0, self.A1, self.A3, self.O = 0x10000, 0x20000, 0x30000, 0x40000
                    hdr = bytearray(0x190)
                    struct.pack_into("<QII", hdr, 0, 0x7FF600001000, 1, V)
                    for kk, a in ((0, self.A0), (1, self.A1 if slot1 else 0), (3, self.A3)):
                        struct.pack_into("<QI", hdr, 0x10 + 16 * kk, a, V)
                    struct.pack_into("<3f", hdr, 0x180, 0.0, 0.0, -10.0)
                    self.hdr = bytes(hdr)

                def read(self, a, n):
                    if a == self.O:
                        return self.hdr[:n]
                    f = self.frames[self.k]
                    b = {self.A0: f[0], self.A1: f[1], self.A3: f[2]}.get(a)
                    return None if b is None else b[:n]

            NV = 20
            base = [(0.1 * math.cos(i), 0.1 * math.sin(i), 1.0 - 0.025 * i, 0.0) for i in range(NV)]
            pk = lambda pts: b"".join(struct.pack("<4f", *q) for q in pts)
            mv = lambda pts, idx, dx: [(q[0] + dx, q[1], q[2], q[3]) if i in idx else q for i, q in enumerate(pts)]
            ALL, HEM, MID = set(range(NV)), set(range(15, 20)), set(range(5, 9))
            B = pk(base)
            frames = []
            for t in range(12):
                if 3 <= t <= 5:                       # a real, sustained hem displacement (slot 1 agrees)
                    p0 = pk(mv(base, HEM, 0.3)); frames.append((p0, p0, B))
                elif t == 6:                          # a torn read: the whole of slot 0 1.5 m off
                    frames.append((pk(mv(base, ALL, 1.5)), B, B))
                elif t == 9:                          # a partial tear: 4 particles 1.5 m off, median unmoved
                    frames.append((pk(mv(base, MID, 1.5)), B, B))
                elif t >= 10:                         # T1-like: the whole cloth 0.6 m from its target, moving
                    p0 = pk(mv(base, ALL, 0.6)); frames.append((p0, p0, B))
                else:
                    frames.append((B, B, B))
            sp = _Scripted(NV, frames)
            hs = _inst_header(sp, sp.O)
            sts = slots_state([(sp.O, hs)])
            for t in range(len(frames)):
                sp.k = t
                slots_tick(sp, [(sp.O, hs)], sts)
            g = sts[sp.O]
            near = lambda a, b: abs(a - b) < 1e-4
            check("slots glitch gate: a whole-buffer torn read is dropped; a T1-like far-from-target cloth is kept",
                  g["glitch"] == 1 and g["valid"] == 11 and all(near(g["cmax03"][i], 0.6) for i in range(NV))
                  and max(g["max03"][i] for i in range(NV) if i not in MID) < 0.61,
                  {"glitch": g["glitch"], "valid": g["valid"], "cmax": [round(x, 3) for x in g["cmax03"]]})
            check("slots two-tick max: a partial tear raises only the raw max (1.5 m), never the confirmed one",
                  all(near(g["max03"][i], 1.5) for i in MID) and max(g["cmax03"]) < 0.61
                  and all(near(g["cmax03"][i], 0.6) for i in MID),
                  {"raw_mid": [round(g["max03"][i], 3) for i in sorted(MID)],
                   "confirmed_mid": [round(g["cmax03"][i], 3) for i in sorted(MID)]})
            se2, _ = slots_report(sp.O, hs, g, {"key": "scripted", "V": NV, "rest_z": [q[2] for q in base],
                                                 "kinds": {}, "p26": None, "source": "scripted"})
            check("slots report: per_particle_max is the confirmed one, the raw stays, glitch_ticks counted",
                  near(se2["slot0_to_slot3_m"]["per_particle_max"]["max"], 0.6)
                  and near(se2["slot0_to_slot3_m"]["per_particle_max_raw"]["max"], 1.5)
                  and se2["glitch_ticks"] == 1, se2["slot0_to_slot3_m"])
            # without slot 1, the last good tick decides at 0.25 m
            fr2 = [(B, None, B), (B, None, B), (pk(mv(base, ALL, 1.5)), None, B), (B, None, B),
                   (pk(mv(base, ALL, 0.2)), None, B), (pk(mv(base, ALL, 0.2)), None, B)]
            sp2 = _Scripted(NV, fr2, slot1=False)
            hs2 = _inst_header(sp2, sp2.O)
            st2 = slots_state([(sp2.O, hs2)])
            for t in range(len(fr2)):
                sp2.k = t
                slots_tick(sp2, [(sp2.O, hs2)], st2)
            g2 = st2[sp2.O]
            check("slots glitch gate without slot 1: a 1.5 m jump is dropped, a 0.2 m move is kept",
                  g2["glitch"] == 1 and g2["valid"] == 5 and all(near(x, 0.2) for x in g2["cmax03"]),
                  {"glitch": g2["glitch"], "valid": g2["valid"], "cmax": round(max(g2["cmax03"]), 3)})
            check("asset: a name the process never held gives no copies",
                  rep["summary"]["name_hits"] == 0 and rep["summary"]["packages_resident"] == 0, rep["summary"])
            bare = [c for c in cps.values() if not c["framed"]]
            check("asset: a bare name hit (no package around it) is reported unframed and kept out of the tally",
                  bare and all(not c["identical"] for c in bare),
                  {"unframed": len(bare), "framed": sum(c["framed"] for c in cps.values())})
        # the CLI contract, end to end
        def cli(*a):
            r = subprocess.run([sys.executable, me, *a], capture_output=True, text=True, timeout=120)
            try:
                return r.returncode, json.loads(r.stdout)
            except Exception:
                return r.returncode, {"_raw": r.stdout[:200], "_err": r.stderr[-300:]}
        code, j = cli("scan", "--pid", str(pid), "--ascii", info["ascii"], "--all-pages")
        check("CLI scan: JSON, exit 0, hit at the address",
              code == 0 and j.get("ok") and hexaddr(info["ascii_addr"]) in j.get("hits", []), code)
        code, j = cli("scan", "--pid", str(pid), "--hex", "de ad be ef 13 37 c0 de 99 88 77 66 55 44 33 22 11 00 aa bb")
        check("CLI scan: nothing found -> exit 1", code == 1 and j.get("ok") is False, code)
        import tempfile
        rf = os.path.join(tempfile.mkdtemp(prefix="memprobe_"), "ready")
        code, j = cli("kilt", "--pid", str(pid), "--synthetic", "--seconds", "1", "--hz", "20", "--ready-file", rf,
                      "--run-dir", os.path.dirname(rf))
        check("CLI kilt --synthetic: exit 0 with stats", code == 0 and j.get("stats", {}).get("valid", 0) >= 5
              and j.get("contract") == CONTRACT,
              (code, j.get("stats", {}).get("ratio_to_rest"), j.get("error")))
        try:
            with open(rf, encoding="utf-8") as f:
                rj = json.load(f)
        except (OSError, ValueError):
            rj = {}
        check("CLI kilt --ready-file is written after the first sample", rj.get("pid") == pid
              and j.get("ready_file") == os.path.abspath(rf), rj)
        try:
            with open(j.get("samples_file") or "", encoding="utf-8") as f:
                fj = json.load(f)
        except (OSError, ValueError):
            fj = {}
        t0e, srows = j.get("samples_t0_epoch"), fj.get("samples") or []
        good = [r for r in srows if r[1] is not None]
        check("CLI kilt: samples_file + samples_t0_epoch line the rows up; row ratio = the stats' median",
              isinstance(t0e, (int, float)) and abs(t0e - rj.get("t", 0)) < 1.0 and len(good) == j["stats"]["valid"]
              and abs(sorted((r[2] - r[1]) / j["rest"]["hem_drop_m"] for r in good)[int(round(0.5 * (len(good) - 1)))]
                      - j["stats"]["ratio_to_rest"]["median"]) < 0.005,
              {"t0": t0e, "rows": len(srows), "valid": j.get("stats", {}).get("valid")})
        ad = tempfile.mkdtemp(prefix="memprobe_asset_")
        code, j = cli("asset", "--pid", str(pid), "--synthetic", "--run-dir", ad)
        sm = j.get("summary") or {}
        check("CLI asset --synthetic: exit 0, contract 1, both copies, sign bytes c1 and 41, run file",
              code == 0 and j.get("contract") == CONTRACT and sm.get("copies_identical", 0) >= 1
              and sm.get("gravity_sign_bytes", {}).get("41", 0) >= 4
              and sm.get("gravity_sign_bytes", {}).get("c1", 0) >= 4
              and os.path.isfile(os.path.join(ad, "memprobe_asset.json")),
              (code, sm, j.get("error")))
        code, j = cli("slots", "--pid", str(pid), "--instance", hexaddr(info["instance_addr"]), "--synthetic",
                      "--seconds", "1", "--hz", "20", "--run-dir", ad)
        si = (j.get("instances") or [{}])[0]
        try:
            with open(j.get("file") or "", encoding="utf-8") as f:
                sj = json.load(f)
        except (OSError, ValueError):
            sj = {}
        check("CLI slots --instance --synthetic: exit 0, matched, kind 0 correlates, per-particle arrays in the file",
              code == 0 and si.get("matched") == "synthetic0" and si.get("samples", 0) >= 10
              and ((si.get("by_kind") or {}).get("0") or {}).get("spearman_vs_max03", 0) > 0.5
              and len(((sj.get("particles") or [{}])[0]).get("max03") or []) == fp.V,
              (code, si.get("samples"), si.get("by_kind"), j.get("error")))
        kj = os.path.join(ad, "kilt_like.json")
        with open(kj, "w", encoding="utf-8") as f:
            json.dump({"pid": pid, "cloth_instances": [{"object": hexaddr(info["instance_addr"]), "particles": fp.V}]}, f)
        srf = os.path.join(ad, "slots.ready")
        open(srf, "w").write("stale")
        code, j = cli("slots", "--pid", str(pid), "--instances-from", kj, "--synthetic", "--seconds", "1", "--hz", "20",
                      "--ready-file", srf)
        try:
            with open(srf, encoding="utf-8") as f:
                sr = json.load(f)
        except (OSError, ValueError):
            sr = {}
        check("CLI slots --instances-from + --ready-file: the stale file replaced after the first valid sample",
              code == 0 and sr.get("pid") == pid and sr.get("found_by") == "instances-from"
              and j.get("ready_file") == os.path.abspath(srf) and (j.get("instances") or [{}])[0].get("samples", 0) >= 10,
              (code, sr, j.get("ready_after_s"), j.get("error")))
        with open(kj, "w", encoding="utf-8") as f:
            json.dump({"pid": pid + 1, "cloth_instances": [{"object": hexaddr(info["instance_addr"])}]}, f)
        code, j = cli("slots", "--pid", str(pid), "--instances-from", kj, "--seconds", "1")
        check("CLI slots --instances-from another pid's JSON -> usage, exit 2", code == 2, (code, j.get("error")))
        code, j = cli("slots", "--pid", str(pid), "--seconds", "1")
        check("CLI slots on a non-GRB exe without --instance -> exit 1, no vtable", code == 1
              and "vtable" in (j.get("error") or ""), (code, j.get("error")))
        code, j = cli("asset", "--pid", str(pid), "--fingerprint", "x.json")
        check("CLI asset --fingerprint -> usage, exit 2", code == 2 and j.get("ok") is False, code)
        import tempfile as _tf
        kd = _tf.mkdtemp(prefix="memprobe_combo_")
        code, j = cli("kilt", "--pid", str(pid), "--synthetic", "--seconds", "1.5", "--hz", "20", "--slots",
                      "--slots-instance", hexaddr(info["instance_addr"]), "--asset-synthetic", "--run-dir", kd)
        sl0 = (j.get("slots") or [{}])[0]
        asum = (j.get("asset") or {}).get("summary") or {}
        try:
            with open(os.path.join(kd, "memprobe_kilt.json"), encoding="utf-8") as f:
                kf = json.load(f)
        except (OSError, ValueError):
            kf = {}
        check("CLI kilt --slots --asset-cloth: one call gives the ratio, slot 0 vs 3 per band, and which data loaded",
              code == 0 and j.get("stats", {}).get("valid", 0) >= 10 and sl0.get("matched") == "synthetic0"
              and sl0.get("samples", 0) >= 10 and (sl0.get("by_height") or [{}])[-1].get("max03_mean", 0) > 0.05
              and asum.get("packages_resident", 0) >= 1 and asum.get("copies", 0) >= 1
              and len(((kf.get("slots_particles") or [{}])[0]).get("max03") or []) == fp.V
              and len(kf.get("samples") or []) >= 10,
              (code, j.get("error"), sl0.get("samples"), asum, (j.get("asset") or {}).get("search")))
        code, j = cli("read", "--pid", "4", "0x1000")
        check("CLI no access -> exit 3", code == 3 and j.get("ok") is False, code)
        code, j = cli("scan", "--pid", str(pid))
        check("CLI usage error -> exit 2", code == 2 and j.get("ok") is False, code)
        code, j = cli("chain", "--pid", str(pid), hexaddr(info["chain_root"]), "0x18", "0x8", "0x0", "--len", "12")
        check("CLI chain", code == 0 and j.get("values", [None])[0] == 1234.5, j.get("final"))
    finally:
        try:
            child.stdin.close()
            child.wait(timeout=10)
        except Exception:
            child.kill()
    ok = all(c["ok"] for c in checks)
    return out({"cmd": "selftest", "passed": sum(c["ok"] for c in checks), "total": len(checks),
                "failed": [c["name"] for c in checks if not c["ok"]],
                "checks": checks}, OK if ok else NOT_FOUND)


# =========================================================================== CLI

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        print(json.dumps({"tool": TOOL, "cmd": None, "contract": CONTRACT, "ok": False,
                          "error": f"usage: {message}", "pid": None, "run_dir": None, "granted": None}))
        sys.exit(USAGE)


def build_parser():
    ap = _Parser(prog="grb_memprobe.py", description="Read-only memory probe for a running GRB.",
                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__.split("READ-ONLY")[0])
    ap.add_argument("--selftest", action="store_true", help="scan a child process this starts; no game needed")
    ap.add_argument("--mem-mb", type=int, default=1536, help="hard RAM cap for this process (Job Object)")
    sub = ap.add_subparsers(dest="cmd")

    def common(p):
        p.add_argument("--run-dir", help="write memprobe_<cmd>.json (with every sample) under this folder")
        p.add_argument("--granted", help="harness contract: who granted the window (recorded, not required)")
        p.add_argument("--pretty", action="store_true")

    def target(p):
        p.add_argument("--pid", type=int, help="exactly this process; never pick by name when given")
        p.add_argument("--name", help=f"process name(s), comma-separated (default {','.join(DEFAULT_NAMES)})")
        common(p)

    def space(p):
        p.add_argument("--types", help="region types: private,image,mapped (default private,image)")
        p.add_argument("--writable", action="store_true", help="only read-write regions")
        p.add_argument("--max-region", type=int, help="skip regions larger than this many bytes")
        p.add_argument("--all-pages", action="store_true", help="also read pages not in the working set")

    p = sub.add_parser("ps"); p.add_argument("--name"); common(p)
    p = sub.add_parser("regions"); target(p); space(p)
    p.add_argument("--list", type=int, default=0, help="also list the first N regions")
    p.add_argument("--resident", action="store_true", help="count working-set bytes (slower)")
    p = sub.add_parser("scan"); target(p); space(p)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--hex"); g.add_argument("--ascii"); g.add_argument("--utf16")
    g.add_argument("--u64"); g.add_argument("--u32"); g.add_argument("--f32"); g.add_argument("--ptr")
    p.add_argument("--tol", type=float, default=0.0, help="f32: tolerance per value")
    p.add_argument("--spacing", type=int, default=1, help="f32: values every N floats (4 = vec4 x of each)")
    p.add_argument("--window", type=lambda s: int(s, 0), default=0, help="ptr: also values up to N below")
    p.add_argument("--align", type=int, default=0)
    p.add_argument("--max-hits", type=int, default=100)
    p.add_argument("--modules", action="store_true", help="name the module of each hit")
    p.add_argument("--timeout", type=float, default=0)
    p = sub.add_parser("read"); target(p); p.add_argument("addr")
    p.add_argument("--len", type=lambda s: int(s, 0), default=64)
    p.add_argument("--as", dest="as_", default="hex", choices=["hex", "f32", "u32", "i32", "u64"])
    p = sub.add_parser("chain"); target(p); p.add_argument("base"); p.add_argument("offsets", nargs="*")
    p.add_argument("--len", type=lambda s: int(s, 0), default=16)
    p.add_argument("--as", dest="as_", default="f32", choices=["hex", "f32", "u32", "i32", "u64"])
    p = sub.add_parser("watch"); target(p); p.add_argument("addr")
    p.add_argument("--as", dest="as_", default="f32", choices=["hex", "f32", "u32", "i32", "u64"])
    p.add_argument("--count", type=int, default=4)
    p.add_argument("--seconds", type=float, default=2.0)
    p.add_argument("--hz", type=float, default=10.0)
    p = sub.add_parser("hot"); target(p)
    p.add_argument("--passes", type=int, default=3); p.add_argument("--interval", type=float, default=0.25)
    p.add_argument("--max-region", type=int); p.add_argument("--all-pages", action="store_true")
    p.add_argument("--max-hits", type=int, default=40)

    def cloth(p):
        p.add_argument("--cloth", action="append", help="cloth .data / .Cloth (repeatable); default: the staged vanilla kilt")
        p.add_argument("--fingerprint", help="a JSON written by `fingerprint --out`")
        p.add_argument("--oodle", help="oo2core_7_win64.dll, to read a cloth .data")
        p.add_argument("--lod", help="only these fingerprints, e.g. male0,female0; 'all' for every LOD "
                                     "(kilt default: LOD0 only)")
        p.add_argument("--synthetic", action="store_true", help=argparse.SUPPRESS)

    p = sub.add_parser("fingerprint"); cloth(p); common(p)
    p.add_argument("--out"); p.add_argument("--detail", action="store_true")
    p = sub.add_parser("kilt"); target(p); cloth(p)
    p.add_argument("--seconds", type=float, default=5.0)
    p.add_argument("--hz", type=float, default=10.0)
    p.add_argument("--samples", action="store_true", help="include every sample [t, hem_z, waist_z]")
    p.add_argument("--ready-file", help="write this file ({t, pid, addr}) once the buffer is found and the "
                                        "first valid sample is read; never written on a failed locate")
    p.add_argument("--locate-only", action="store_true")
    p.add_argument("--allow-static", action="store_true",
                   help="sample a static copy when no live buffer is found (default: exit 1)")
    p.add_argument("--locate-timeout", type=float, default=60.0,
                   help="seconds the locator may take; the geometry pass is skipped past it (default 60)")
    p.add_argument("--anchors", action="store_true", help="also report static anchors (names, rest bytes, ids)")
    p.add_argument("--wlane", action="store_true", help="also try the w-lane signature (male cloth; noisy in GRB)")
    p.add_argument("--geometric", action="store_true", help="always run the hot-page geometry pass")
    p.add_argument("--slots", action="store_true",
                   help="also sample slots 0, 1 and 3 of the cloth instances the locate found, on the same ticks "
                        "(a `slots` block, as the slots command reports it)")
    p.add_argument("--slots-instance", help="--slots: these instance address(es) instead of the locate's")
    p.add_argument("--asset-cloth", action="append",
                   help="after sampling, diff the resident cloth packages against this .data (repeatable; an "
                        "`asset` block; stops once every reference has a framed copy)")
    p.add_argument("--asset-timeout", type=float, default=60.0, help="seconds the --asset-cloth search may take")
    p.add_argument("--asset-synthetic", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--no-early-stop", action="store_true",
                   help="scan all of memory in pass 1 even after the vtable path finds the kilt's slot 0")
    p.add_argument("--layouts", help=f"geometry layouts (default {','.join(DEFAULT_GEO_LAYOUTS)}; all: {','.join(LAYOUTS)})")
    p.add_argument("--passes", type=int, default=3); p.add_argument("--interval", type=float, default=0.25)
    p.add_argument("--max-region", type=int); p.add_argument("--all-pages", action="store_true")
    p.add_argument("--addr", help="skip locating: the buffer address (needs --layout and --lod)")
    p.add_argument("--layout", choices=list(LAYOUTS))
    p.add_argument("--up", default="z", help="up axis: z (default), y, x, or -z ...")
    p.add_argument("--all-buffers", action="store_true", help="sample every live candidate, not just the best")
    p.add_argument("--split", action="store_true", help="with --all-buffers: share --seconds between them")
    p.add_argument("--max-buffers", type=int, default=4)
    p = sub.add_parser("asset"); target(p); cloth(p)
    p.add_argument("--instance", action="store_true",
                   help="also dump each matching cloth-instance object and its pointees (one level) into the "
                        "run file, listing gravity-like float triples (needs the verified vtable)")
    p.add_argument("--max-diffs", type=int, default=64, help="list at most N differing byte ranges per copy")
    p.add_argument("--wide", action="store_true", help="also scan mapped and read-only private memory")
    p.add_argument("--max-region", type=int); p.add_argument("--all-pages", action="store_true")
    p.add_argument("--timeout", type=float, default=90.0, help="seconds the name search may take (default 90)")
    p = sub.add_parser("slots"); target(p); cloth(p)
    p.add_argument("--seconds", type=float, default=20.0)
    p.add_argument("--hz", type=float, default=10.0)
    p.add_argument("--v", help="only instances with these particle counts, e.g. 262,120")
    p.add_argument("--instance", help="skip the vtable search: instance object address(es), comma-separated")
    p.add_argument("--instances-from", help="skip the search: the cloth_instances of a kilt run's JSON "
                                            "(memprobe_kilt.json) on this same pid")
    p.add_argument("--ready-file", help="write this file ({t, pid, instances}) once a sample is valid; "
                                        "a stale one is removed at start")
    p.add_argument("--max-instances", type=int, default=16)
    p.add_argument("--max-region", type=int); p.add_argument("--all-pages", action="store_true")
    p.add_argument("--timeout", type=float, default=90.0, help="seconds the vtable search may take (default 90)")
    p = sub.add_parser("_child")
    return ap


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["_child"]:
        return _child_main(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = build_parser()
    args = ap.parse_args(argv)
    memory_cap(args.mem_mb)
    try:
        if args.selftest:
            return selftest()
        cmds = {"ps": cmd_ps, "regions": cmd_regions, "scan": cmd_scan, "read": cmd_read, "chain": cmd_chain,
                "watch": cmd_watch, "hot": cmd_hot, "fingerprint": cmd_fingerprint, "kilt": cmd_kilt,
                "asset": cmd_asset, "slots": cmd_slots}
        if args.cmd not in cmds:
            raise ProbeError(USAGE, "give a command (see --help) or --selftest")
        return cmds[args.cmd](args)
    except ProbeError as e:
        return out({"cmd": args.cmd, "ok": False, "error": str(e), "pid": getattr(args, "pid", None)}, e.code, args)
    except MemoryError:
        return out({"cmd": args.cmd, "ok": False, "error": f"hit the {args.mem_mb} MB RAM cap",
                    "pid": getattr(args, "pid", None)}, INTERNAL, args)
    except Exception as e:                                         # keep the contract: JSON + exit 4
        import traceback
        traceback.print_exc()
        return out({"cmd": args.cmd, "ok": False, "error": f"{type(e).__name__}: {e}",
                    "pid": getattr(args, "pid", None)}, INTERNAL, args)


if __name__ == "__main__":
    sys.exit(main())
