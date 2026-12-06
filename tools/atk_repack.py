#!/usr/bin/env python3
"""
atk_repack.py - unpack and repack a GRB .forge headlessly, through ATK 1.3.1's own engine.

    python atk_repack.py unpack  <forge>  [--out DIR]   [--run-dir RUN]
    python atk_repack.py repack  <folder> [--out FORGE] [--run-dir RUN] [--force]
    python atk_repack.py repack  <folder> ... --pin [--timestamp N] [--umac-root PATH]
                                                    [--ties-like FORGE]
    python atk_repack.py compare <forge> --expected FORGE [--strict-order]
    python atk_repack.py unpack-data <container.data> [--out DIR] [--run-dir RUN]
    python atk_repack.py repack-data <folder> [--out DATA] [--original DATA] [--force]
    python atk_repack.py --selftest [--run-dir RUN | --keep]
  every command: [--atk DIR] [--oodle DLL] [--max-seconds N] [--mem-mb N] [--granted TEXT]

This is the repack step of the GRB test harness without ATK's GUI. It does not
reimplement the forge format: it loads `AnvilToolkit.dll` the way
`atk_bridge.py` does and calls ATK's own `ForgeFile.Deserialize` (unpack) and
`ForgeFile.Serialize` (repack), the methods the GUI's Unpack and Repack actions
call. What this file adds is everything around them that the GUI used to supply:
the game, the settings, the Oodle DLL, the error check, and the safety rails.
`compare` checks a forge against an expected one by structure, since ATK's
output is not byte-reproducible (below).

OUTPUT follows the harness contract v1 (meta/test-harness.md, section 10): one
JSON object on stdout, printed last, also on failure; progress on stderr. Common
keys: tool, cmd, contract (1), ok, error, pid (always null: no game process is
involved), run_dir, granted. With --run-dir every file written goes under it:
a relative --out resolves there, the default --out is `<run-dir>\\unpacked\\<forge
name>` (unpack) or `<run-dir>\\staging\\<folder name>.forge` (repack), and an
--out outside it is a usage error; the selftest works in `<run-dir>\\selftest`
and keeps it. Exit codes:
    0  done, and the result is positive (IN SYNC; compare: equivalent)
    1  ran, and the result is negative: NOT IN SYNC, a dropped duplicate ID
       (with or without --no-verify), an index record that maps to no file,
       compare found differences or cannot read the forge it checks, or
       --max-seconds ran out (the JSON's `left_behind` names what is on disk).
       A repack's forge is deleted, an unpack's folder is kept for inspection
    2  usage error, nothing done: bad arguments (--max-seconds outside 0 to
       threading.TIMEOUT_MAX included), a missing input, not a forge, an
       --expected or --ties-like that cannot be read as one, an --oodle that
       is not there
    4  internal error: ATK failed or wrote where it should not, no ATK, no
       pythonnet / .NET 9; the traceback goes to stderr
    5  refused by a guard, nothing done: an output inside a GRB install or an
       ATK folder, an output spelled as a UNC, device or stream path, an output
       that exists (repack without --force; a stale <out>.partial too; an
       unpack folder; a selftest --work folder)
`--granted` is accepted and echoed; nothing here needs it, because nothing here
writes the install.

SAFETY - what keeps this off the game and off ATK (see meta/notes-harness-repack.md):
  - Output paths inside a GRB install or an ATK folder are refused, before ATK
    is loaded: the SylDesk paths below, plus whatever atk_bridge's search finds
    on this machine ($GRB_INSTALL, $GRB_ATK, the usual Steam and Ubisoft places).
    Three layers: outputs must be plain drive-letter paths (no \\\\server\\share,
    \\\\?\\, \\\\.\\, no ':' stream, no name ending in a space or dot); "inside"
    is tested by spelling after links are resolved AND by identity (any
    existing ancestor with the root's volume serial and file ID, which catches
    subst, mapped drives and \\\\localhost\\C$); and a folder the tool may delete
    (the selftest's work folder, an unpack's stage) is also refused when a
    protected root is inside it. There is no override. Whether a harness may
    ever write a live forge is the maintainer's decision, and the options are
    written down in the notes.
  - Nothing that exists is overwritten or deleted without --force: an
    existing --out, a stale <out>.partial, an unpack folder, a selftest work
    folder. --run-dir is created only by the step that writes into it.
  - ATK's own backup is an UNPACK step, not a repack step: `ForgeFile.Deserialize`
    copies the forge into `<forge's folder>\\Backups\\` once, when
    `CreateBackups` is on (the default). That is the forge's folder, not ATK's.
    Headless, ATK reads its compiled-in defaults - not the GUI's Settings.xml -
    so this tool sets `CreateBackups` (and the two data-backup switches) to
    False IN MEMORY before any call, never calls `Settings.Save()`, and checks
    afterwards that no `Backups\\` appeared or grew beside the forge.
  - The repack is written to `<out>.partial`, checked, then renamed onto <out>:
    ATK's own Serialize opens its target with FileMode.Create and truncates it.
  - ATK mostly swallows its own exceptions (Serialize catches everything;
    Deserialize prints "Finished unpacking" even for a missing forge, and skips
    silently when the unpack folder exists), so success is "ATK printed its
    Finished line AND the output is there AND forge_inspect's byte check says
    IN SYNC", never "no exception".
  - Oodle is loaded once, on this thread, before ATK runs. Serialize reads
    entries in parallel chunks, and ATK's Oodle loader is not thread-safe: on
    a cold start, a folder big enough for two chunks (over 500 files) failed
    with "A resolver is already set for the assembly" (2026-12-03). The GUI
    never races: opening a game loads Oodle on its UI thread first.

WHAT ATK'S REPACK DOES (1.3.1, decompiled; described, not copied):
  - packs every top-level file of the folder whose extension is one of
    .data .metafile .prefetchinfo .193 .4090 .4088 .rawmip
    .deletedfilesmanifest .prefetchingmanifest; anything else is skipped;
  - orders them by the number before "_-_" (a stable sort over a listing
    gathered in parallel, so files that share a number have no guaranteed
    order: reported here as "ties");
  - keys each entry by the ID inside it (a .data's first ClassID, 16 for the
    .MetaFile, 145 for the .PrefetchInfo) and silently drops any later file
    whose ID it has already seen: reported here as "dropped";
  - copies each file's bytes into the forge verbatim. Nothing is recompressed,
    so `EnableCompression` does not touch a forge repack; it is set True anyway
    (GRB's need, and what DataFile writes would use).
  - writes two fields per index record that do not come from the folder's
    bytes: `TimeStamp` (the repack time, one value for the whole run) and
    `UMACHash` (ATK's CRC64 of the file's ABSOLUTE path string).
  So three things vary from run to run: the time, the folder's path, and the
  order of files that share a number. Nothing else does.

TWO ENGINES. The default, "atk-serialize", is ATK's public `ForgeFile.Serialize`
exactly as the GUI calls it. `--pin` (implied by any of the three options
below) is "pinned": ATK's own `DataFile.CreateForgeEntry` for every file and
ATK's own private `ForgeFile.Serialize27` for the writing, with the glue
between them (sort, drop duplicates, chain offsets) replayed here and the three
run-dependent inputs fed in:
  --timestamp N      the TimeStamp (default: now, as ATK)
  --umac-root PATH   hash every file as PATH + "\\" + its name (default: the
                     real folder, as ATK). The GUI repacks from
                     `<forge's folder>\\Extracted\\<forge file name>`.
  --ties-like FORGE  order files that share a number as their IDs sit in FORGE
                     (default: by file name)
Pinned with ATK's own timestamp and path gives ATK's Serialize output byte for
byte (the selftest checks it). Pinned with the GUI's timestamp, path and order
gave the maintainer's two S1 GUI repacks byte for byte (2026-12-03; see
meta/notes-harness-repack.md).

CONTAINERS (unpack-data / repack-data) go through ATK's own DataFile, as the GUI's
"unpack/repack data file" do: DataFile(Game) + Deserialize / Serialize(stream, folder,
oldMetaData), with the GUI's state filled in headless - its ignored-extension list
(DataStorage.CheckIgnoredExtensions, else ATK packs .dds .obj .glb .xml), its name lists
loaded and waited for (a record's extension is its type name), CreateDataBackups off,
the original container's metadata carried over. They are checked BY RECORD with
db_patch.py (--sync after both; repack-data's JSON adds --compare against --original),
never by SHA-256: every container repack carries a SignatureBlock with ATK's name and
version, the write time (DateTime.Now.Ticks) and Settings.UserName, so no two are
byte-identical, the GUI's included. Two headless repacks of one folder differ only
inside the metadata block; the files block is byte-identical (selftest).

COMPARE splits each forge into its entries and its skeleton. Entries are
matched by ID (duplicates pair up in index order): same name, type
(Extension), length and data bytes (SHA-256 per entry), and the same
info-record bytes apart from TimeStamp, UMACHash and the two position fields.
The skeleton is every byte no entry's data, offset row or info row covers -
the header, the FileSet records, the folder table, reserved space, padding -
and it must sit in the same place (else `layout`) and match byte for byte
(`header_bytes` below offset 1,094, `other_bytes` after). Entry order is
reported but ignored unless --strict-order: ATK's tie order varies by run. It
also says whether the files are byte-identical, and whether they differ only
inside TimeStamp/UMACHash bytes. Lists in `differences` stop at 50 items;
`difference_counts` has the totals. Exit 0 equivalent, 1 not.

REQUIREMENTS: pythonnet + .NET 9 + an ATK 1.3.1 folder (atk_bridge finds it;
--atk to name it); Oodle (`oo2core_7_win64.dll`, --oodle, else $GRB_OODLE, else
found by walking up from the input or in a GRB install) - ATK decompresses each
.data's first block to read its ID. The selftest needs neither game data nor
Oodle: its synthetic containers are stored raw.

Memory: capped by a Windows Job Object (--mem-mb, default 1536, the contract's
1.5 GB). Measured peaks on the 832 MB DataPC_patch_01: 182-243 MB commit. ATK
handles the forge one entry at a time in both directions.
"""
import argparse
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
import threading
import time
import traceback
import zlib

_TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import atk_bridge as ab            # noqa: E402  loading only; atk_bridge stays read-only
import forge_inspect as fi         # noqa: E402

# Harness contract v1 (meta/test-harness.md section 10).
CONTRACT = 1
TOOL = "atk_repack"
EXIT_OK, EXIT_NEGATIVE, EXIT_USAGE, EXIT_INTERNAL, EXIT_REFUSED = 0, 1, 2, 4, 5

# Where SylDesk keeps them (CLAUDE.md, "Two machines"). atk_bridge's searches add
# whatever this machine has; these stay in the list even when the drive is absent.
KNOWN_INSTALLS = [r"H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"]
KNOWN_ATK = [r"E:\Anvil Toolkit"]

# ForgeFile.Serialize's whitelist (ATK 1.3.1), lower case.
PACKED_EXTS = {".data", ".metafile", ".prefetchinfo", ".193", ".4090", ".4088",
               ".rawmip", ".deletedfilesmanifest", ".prefetchingmanifest"}

# Set on ATK's Settings.Default before any call, in memory only.
HEADLESS_SETTINGS = {
    "CreateBackups": False,             # ForgeFile.Deserialize's copy-once forge backup
    "CreateDataBackups": False,         # DataFile.CreateBackup (not on these paths; belt and braces)
    "CreateFileBackups": False,
    "DisableAsyncDataFileWriting": True,  # unpack writes each entry before it returns
    "EnableCompression": True,          # as GRB needs; the forge layer copies containers verbatim
    "VerboseLogging": False,
    "ForceConvert32BitIDsTo64Bit": False,
    "ForceBigEndianReader": False,
    "CompileXMLWhenRepacking": False,   # the default, and the GUI's: .xml files are skipped, not compiled
}

# ATK 1.3.1's shipped IgnoredExtensions setting (AnvilToolkit.dll.config), which is also the
# GUI's Settings.xml value on SylDesk (read 2026-12-04) and db_patch.py's IGNORED.
GUI_IGNORED_EXTENSIONS = "dependency;bak;dds;obj;glb;xml;ignored"

FORGE_FILE = "AnvilToolkit.FileTypes.AnvilNext.Containers.ForgeFile"
INFO_RECORD = 192                       # GRB-era info record; UMACHash @+4, TimeStamp @+40


class Fail(Exception):
    code = EXIT_INTERNAL

    def __init__(self, msg, **extra):
        super().__init__(msg)
        self.extra = extra


class Usage(Fail):
    """Bad arguments or a missing input; nothing done."""
    code = EXIT_USAGE


class Refused(Fail):
    """A guard said no; nothing done."""
    code = EXIT_REFUSED


class AtkFailed(Fail):
    code = EXIT_INTERNAL


class EnvMissing(Fail):
    code = EXIT_INTERNAL


class CheckFailed(Fail):
    """Ran, and the result is negative."""
    code = EXIT_NEGATIVE


# --------------------------------------------------------------------------
# memory cap (same Job Object recipe as id_census.memory_cap)
# --------------------------------------------------------------------------

def memory_cap(mb):
    """Cap this process's committed memory: a runaway fails instead of swapping."""
    if os.name != "nt" or not mb:
        return
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)

    class IO(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ("a", "b", "c", "d", "e", "f")]

    class Basic(ctypes.Structure):
        _fields_ = [("t1", ctypes.c_longlong), ("t2", ctypes.c_longlong), ("flags", wintypes.DWORD),
                    ("mn", ctypes.c_size_t), ("mx", ctypes.c_size_t), ("apl", wintypes.DWORD),
                    ("aff", ctypes.c_size_t), ("pc", wintypes.DWORD), ("sc", wintypes.DWORD)]

    class Ext(ctypes.Structure):
        _fields_ = [("b", Basic), ("io", IO), ("pml", ctypes.c_size_t), ("jml", ctypes.c_size_t),
                    ("p1", ctypes.c_size_t), ("p2", ctypes.c_size_t)]
    k.CreateJobObjectW.restype = wintypes.HANDLE
    job = k.CreateJobObjectW(None, None)
    info = Ext()
    info.b.flags = 0x100                         # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    info.pml = mb << 20
    k.SetInformationJobObject(wintypes.HANDLE(job), 9, ctypes.byref(info), ctypes.sizeof(info))
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.AssignProcessToJobObject(wintypes.HANDLE(job), wintypes.HANDLE(k.GetCurrentProcess()))
    memory_cap.job = job


# --------------------------------------------------------------------------
# path guards
# --------------------------------------------------------------------------

def _strip_device(p):
    """For comparing only: \\\\?\\C:\\x and \\\\.\\C:\\x -> C:\\x, \\\\?\\UNC\\s\\x -> \\\\s\\x."""
    s = os.fspath(p)
    if s[:8].upper() in ("\\\\?\\UNC\\", "//?/UNC/"):
        return "\\\\" + s[8:]
    if s[:4] in ("\\\\?\\", "\\\\.\\", "//?/", "//./"):
        return s[4:]
    return s


def _norm(p):
    return os.path.normcase(os.path.realpath(os.path.abspath(_strip_device(p)))).rstrip("\\/")


def _same_dir(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _inside(path, root):
    """Is `path` `root` or under it? Two tests:
    - by spelling, after links are resolved (junctions, symlinks, case, `..`);
    - by identity: an existing ancestor of `path` that IS `root` (same volume serial and file
      ID). That catches the spellings string checks miss: a subst or mapped drive, or
      \\\\localhost\\C$, all naming the same folder (found by a second-reader review, 2026-12-03)."""
    p, r = _norm(path), _norm(root)
    if p == r or p.startswith(r + os.sep):
        return True
    if not os.path.isdir(_strip_device(root)):
        return False
    cur = os.path.abspath(_strip_device(path))
    while True:
        if os.path.isdir(cur) and _same_dir(cur, _strip_device(root)):
            return True
        parent = os.path.dirname(cur)
        if parent == cur:
            return False
        cur = parent


def _odd_spelling(path):
    """Why an output path is not a plain local drive path, or None."""
    s = os.fspath(path).replace("/", "\\")
    if s.startswith("\\\\"):
        return "a UNC or device path (\\\\server\\share, \\\\?\\, \\\\.\\)"
    for t in (s, os.path.abspath(s)):
        if ":" in os.path.splitdrive(t)[1]:
            return "an alternate data stream (a ':' after the drive)"
    for part in s.split("\\"):
        if part not in ("", ".", "..") and part != part.rstrip(" ."):
            return f"a name ending in a space or a dot ({part!r}), which Windows trims"
    return None


def protected_roots(atk_dir=None):
    """Every GRB install and ATK folder this machine is known to have."""
    roots = list(KNOWN_INSTALLS) + list(KNOWN_ATK)
    for finder in (ab.candidate_grb_installs, ab.candidate_atk_dirs):
        try:
            roots += finder()
        except Exception:                        # noqa: BLE001 - a search must not block the guard
            pass
    if atk_dir:
        roots.append(atk_dir)
    out, seen = [], set()
    for r in roots:
        k = _norm(r)
        if k not in seen:
            seen.add(k)
            out.append(os.path.abspath(r))
    return out


def guard_output(path, atk_dir=None, tree=False):
    """Refuse a write at `path` that could land in a GRB install or an ATK folder.
    tree=True is for a folder this tool may delete: it also refuses a `path` that holds one."""
    why = _odd_spelling(path)
    if why:
        raise Refused(f"refusing to write {path}: it is {why}. Outputs must be plain local "
                      "drive-letter paths.", path=str(path))
    for root in protected_roots(atk_dir):
        if _inside(path, root):
            raise Refused(f"refusing to write {path}: it is inside {root}. This tool never "
                          "writes into a GRB install or an ATK folder (see the notes for "
                          "the maintainer's options).", path=str(path), protected=root)
        if tree and _inside(root, path):
            raise Refused(f"refusing to use {path}: it holds {root}, and this tool may delete "
                          "the folder it is given here.", path=str(path), protected=root)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(8 << 20)
            if not b:
                break
            h.update(b)
    return h.hexdigest().upper()


def leading_number(name):
    """The sort key ForgeFile.Serialize uses: the int before the first '_-_', else 0."""
    k = name.find("_-_")
    if k > 0:
        try:
            return int(name[:k])
        except ValueError:
            return 0
    return 0


def folder_listing(folder):
    """(packed, skipped, subdirs): what ATK's repack would take from `folder`."""
    packed, skipped, subdirs = [], [], []
    for n in os.listdir(folder):
        p = os.path.join(folder, n)
        if os.path.isdir(p):
            subdirs.append(n)
        elif os.path.splitext(n)[1].lower() in PACKED_EXTS:
            packed.append(n)
        else:
            skipped.append(n)
    return sorted(packed), sorted(skipped), sorted(subdirs)


def tie_groups(packed):
    by = {}
    for n in packed:
        by.setdefault(leading_number(n), []).append(n)
    return {str(k): sorted(v) for k, v in sorted(by.items()) if len(v) > 1}


def dir_state(path):
    """name -> (size, mtime) of a folder's files, or None when it does not exist."""
    if not os.path.isdir(path):
        return None
    out = {}
    for base, _dirs, files in os.walk(path):
        for n in files:
            p = os.path.join(base, n)
            st = os.stat(p)
            out[os.path.relpath(p, path)] = (st.st_size, st.st_mtime_ns)
    return out


def index_records(path):
    """Every index record of a forge: id, offset, length, umac, timestamp, name, and
    where its info record sits (for the parity rewrite). Same walk as forge_inspect."""
    recs = []
    with open(path, "rb") as f:
        if f.read(8) != b"scimitar":
            raise ValueError(f"{path}: not a .forge")
        f.seek(9)
        struct.unpack("<I", f.read(4))
        hdrsize = struct.unpack("<Q", f.read(8))[0]
        f.seek(hdrsize + 32)
        fs_count = struct.unpack("<I", f.read(4))[0]
        pos, seen = struct.unpack("<q", f.read(8))[0], 0
        size = os.fstat(f.fileno()).st_size
        if fs_count > 4096:
            raise ValueError(f"{path}: implausible FileSet count {fs_count}")
        while pos != -1 and seen < fs_count:
            f.seek(pos)
            count = struct.unpack("<I", f.read(4))[0]
            if count * 20 > size:
                raise ValueError(f"{path}: implausible entry count {count} in a FileSet")
            f.read(4)
            off_tbl = struct.unpack("<q", f.read(8))[0]
            nxt = struct.unpack("<q", f.read(8))[0]
            f.read(8)
            info_tbl = struct.unpack("<q", f.read(8))[0]
            f.seek(off_tbl)
            ob = f.read(count * 20)
            f.seek(info_tbl)
            ib = f.read(count * INFO_RECORD)
            for r in range(count):
                offset, fid, ln = struct.unpack_from("<qQi", ob, r * 20)
                b = r * INFO_RECORD
                umac = struct.unpack_from("<Q", ib, b + 4)[0]
                ts = struct.unpack_from("<I", ib, b + 40)[0]
                nm = ib[b + 44:b + 44 + 128]
                z = nm.find(0)
                recs.append({"id": fid, "offset": offset, "length": ln, "umac": umac,
                             "timestamp": ts,
                             "name": nm[:z if z >= 0 else 128].decode("latin-1", "replace"),
                             "off_at": off_tbl + r * 20, "info_at": info_tbl + b})
            seen += 1
            pos = nxt
    return recs


def _tail(text, n=12):
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    return lines[-n:]


def _say(msg):
    """Progress for people: stderr, so stdout stays one JSON object."""
    sys.stderr.write(f"[atk_repack] {msg}\n")
    sys.stderr.flush()


# What a --max-seconds timeout reports as left behind (set while a step writes).
_IN_FLIGHT = {}


# --------------------------------------------------------------------------
# ATK, headless
# --------------------------------------------------------------------------

class Atk:
    """One loaded ATK with the GUI-only state filled in.

    atk_bridge.start/arm do the loading (Libs probing, the class reader, the
    ActiveGame trap). This adds the settings, Oodle, and a captured console."""

    def __init__(self, atk_dir=None, oodle=None, near=None):
        try:
            self.System, self.asm = ab.start(atk_dir)
        except EnvironmentError as e:
            raise EnvMissing(str(e))
        except ImportError as e:
            raise EnvMissing(f"pythonnet is not importable ({e}); pip install pythonnet")
        except Exception as e:                   # noqa: BLE001 - CLR bring-up failures vary
            raise EnvMissing(f"could not start .NET / load ATK: {e}")
        ab.arm()
        self.dir = ab.find_atk(atk_dir)
        self.game = ab.game()
        from System.IO import StringWriter
        self._sw = StringWriter()
        self.System.Console.SetOut(self._sw)       # ATK talks on Console; our stdout is JSON
        self.System.Console.SetError(self._sw)
        self.settings = self._settings()
        self.oodle = self._oodle(oodle, near)
        self.version = str(self.asm.GetName().Version)

    def _settings(self):
        S = ab.T("AnvilToolkit.Properties.Settings")
        st = S.GetProperty("Default").GetValue(None)
        was, now = {}, {}
        for k, v in HEADLESS_SETTINGS.items():
            p = S.GetProperty(k)
            if p is None:
                continue
            was[k] = bool(p.GetValue(st))
            p.SetValue(st, v)                    # in memory; Settings.Save() is never called
            now[k] = bool(p.GetValue(st))
        if now.get("CreateBackups") is not False or now.get("CreateDataBackups") is not False:
            raise AtkFailed("could not switch ATK's CreateBackups/CreateDataBackups off in memory")
        ratio = S.GetProperty("CompressionRatio")
        # What a container repack skips. The GUI's MainWindow replaces DataStorage's
        # hard-coded list at startup with CheckIgnoredExtensions(Settings.IgnoredExtensions);
        # headless nothing does, and the hard-coded list differs (it packs .dds .obj .glb
        # .xml, skips .dependency_test .datapart). Install the GUI's list the GUI's way.
        ds = ab.T("AnvilToolkit.Utils.DataStorage")
        if not ds.GetMethod("CheckIgnoredExtensions").Invoke(None, [GUI_IGNORED_EXTENSIONS]):
            raise AtkFailed("ATK refused the ignored-extension list")
        ignored = sorted(str(x) for x in ds.GetField("IgnoredExtensions").GetValue(None))
        return {"set_in_memory": now, "defaults_were": was, "saved": False,
                "CompressionRatio": float(ratio.GetValue(st)) if ratio else None,
                "ignored_extensions": ignored}

    def _oodle(self, explicit, near):
        if explicit:
            e = os.path.join(explicit, "oo2core_7_win64.dll") if os.path.isdir(explicit) else explicit
            if not os.path.isfile(e):
                raise Usage(f"--oodle: no oo2core_7_win64.dll at {explicit}")
        cands = [explicit, os.environ.get("GRB_OODLE")]
        if near:
            d = os.path.dirname(os.path.abspath(near))
            for _ in range(8):
                cands.append(os.path.join(d, "oo2core_7_win64.dll"))
                nd = os.path.dirname(d)
                if nd == d:
                    break
                d = nd
        try:
            cands += [os.path.join(i, "oo2core_7_win64.dll") for i in ab.candidate_grb_installs()]
        except Exception:                        # noqa: BLE001
            pass
        for c in cands:
            if not c:
                continue
            if os.path.isdir(c):
                c = os.path.join(c, "oo2core_7_win64.dll")
            if os.path.isfile(c):
                ds = ab.T("AnvilToolkit.Utils.DataStorage")
                ds.GetField("OodleLocation").SetValue(None, os.path.dirname(os.path.abspath(c)))
                # Warm Oodle up on THIS thread. ForgeFile.Serialize reads entries in
                # parallel chunks (5 for 2,411 files, 1 for 117), and every Oodle use
                # calls OodleDllResolver.TryResolveFrom, whose set-the-resolver-once
                # step has no lock until a version is initialised: the loser throws
                # "A resolver is already set for the assembly" and the repack dies
                # (seen 2026-12-03 on DataPC_patch_01). The GUI never races because
                # opening a game resolves Oodle on its UI thread (GameExplorer's
                # constructor); this does the same.
                mgr_t = ab.T("AnvilToolkit.Compressions.Manager")
                mgr = self.System.Activator.CreateInstance(mgr_t, [False])
                try:
                    mgr_t.GetProperty("Oodle").GetValue(mgr)
                except Exception as e:           # noqa: BLE001
                    raise EnvMissing(f"ATK could not load Oodle from {c}: {str(e)[:200]}")
                return os.path.abspath(c)
        return None

    def take_log(self):
        text = self._sw.ToString()
        self._sw.GetStringBuilder().Clear()
        return text

    def forge_file(self):
        return self.System.Activator.CreateInstance(ab.T(FORGE_FILE))

    def crc64(self, s):
        from System import Array, Type, String
        m = ab.T("AnvilToolkit.Utils.CRC64").GetMethod(
            "ComputeCRC64", Array[Type]([String("").GetType()]))
        return int(m.Invoke(None, [s]))

    def forge_entry_id(self, path):
        """ATK's own read of one file's entry ID (DataFile.CreateForgeEntry)."""
        m = ab.T("AnvilToolkit.FileTypes.AnvilNext.Containers.DataFile").GetMethod("CreateForgeEntry")
        from System import UInt32
        return int(m.Invoke(None, [path, UInt32(0), self.game]).ID)

    def prime_names(self):
        """Load what a container unpack names files with, as the GUI has it loaded when a
        game is open: the hash->name dictionary (each record's extension is its type
        name) and the game file list (a record without a name gets its ID's). Both
        load on a Task.Run in ATK; atk_bridge waits for a plateau. A short count would
        mean wrong extensions without an error, so it is a failure here."""
        if getattr(self, "_names", None):
            return self._names
        hashes = ab.prime_hashes()
        files = ab.prime_filelist(atk_dir=self.dir)
        if hashes < 800_000 or files < 1_000_000:
            raise AtkFailed(f"ATK's name lists loaded short: {hashes} hashes (expect ~820,000), "
                            f"{files} file names (expect ~1,053,000)")
        self._names = {"hashed_strings": hashes, "game_file_list": files}
        return self._names

    def set_setting(self, name, value):
        """Set one of ATK's settings in memory (never saved); returns the old value."""
        S = ab.T("AnvilToolkit.Properties.Settings")
        st, p = S.GetProperty("Default").GetValue(None), S.GetProperty(name)
        old = p.GetValue(st)
        p.SetValue(st, value)
        return old

    def describe(self):
        return {"dir": self.dir, "version": self.version, "oodle": self.oodle,
                "settings": self.settings}


# --------------------------------------------------------------------------
# unpack
# --------------------------------------------------------------------------

def unpack(forge, out, atk_dir=None, oodle=None, verify=True, atk=None):
    t0 = time.time()
    forge, out = os.path.abspath(forge), os.path.abspath(out).rstrip("\\/")
    if not os.path.isfile(forge):
        raise Usage(f"no such forge: {forge}")
    with open(forge, "rb") as f:
        if f.read(8) != b"scimitar":
            raise Usage(f"{forge} is not a .forge (no scimitar magic)")
    stage = out + ".atk-unpack"
    guard_output(out, atk_dir, tree=True)
    guard_output(stage, atk_dir, tree=True)      # removed again on failure
    if os.path.exists(out):
        raise Refused(f"{out} already exists; unpack only into a new folder", path=out)
    if os.path.exists(stage):
        raise Refused(f"{stage} is in the way (a stale run?); remove it first", path=stage)
    backups = os.path.join(os.path.dirname(forge), "Backups")
    backups_before = dir_state(backups)

    atk = atk or Atk(atk_dir, oodle, near=forge)
    os.makedirs(stage)
    _IN_FLIGHT["unpack_stage"] = stage
    produced = os.path.join(stage, os.path.basename(forge))
    _say(f"unpacking {forge} ({os.path.getsize(forge):,} bytes) with ATK's Deserialize")
    try:
        ff = atk.forge_file()
        ab.T(FORGE_FILE).GetMethod("Deserialize").Invoke(ff, [stage, forge, atk.game])
        log = atk.take_log()
        if "Finished unpacking" not in log or not os.path.isdir(produced):
            raise AtkFailed("ATK did not finish the unpack", atk_log=_tail(log))
        stray = [n for n in os.listdir(stage) if n != os.path.basename(forge)]
        if stray:
            raise AtkFailed(f"ATK left more than the unpack folder in {stage}", stray=stray)
        os.rename(produced, out)
        # Listed until this function returns: a timeout during the check below leaves a
        # complete but unchecked folder, and the JSON must say so.
        _IN_FLIGHT["unpack_out_unchecked"] = out
        os.rmdir(stage)
        _IN_FLIGHT.pop("unpack_stage", None)
    except Fail:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    except Exception as e:                       # noqa: BLE001 - a reflection call failed
        shutil.rmtree(stage, ignore_errors=True)
        raise AtkFailed(f"ATK's unpack threw: {str(e)[:400]}")

    if dir_state(backups) != backups_before:
        raise AtkFailed(f"a Backups folder beside the forge changed: {backups}", backups=backups)

    files = sorted(os.listdir(out))
    res = {"forge": forge, "forge_sha256": sha256(forge), "folder_out": out,
           "files": len(files), "atk": atk.describe(), "atk_log": _tail(log),
           "backups_beside_forge": "unchanged" if backups_before is not None else "none, none made"}
    if verify:
        _say(f"checking {len(files)} files against the forge (forge_inspect --folder)")
        text, ok = fi.folder_sync(forge, out)
        res["entries"] = sum(1 for _ in fi.forge_entries(forge))
        res["in_sync"] = ok
        res["folder_sync"] = [ln for ln in text.splitlines() if ln.strip()][1:]
        if not ok:
            res["seconds"] = round(time.time() - t0, 1)
            raise CheckFailed("forge_inspect --folder: NOT IN SYNC after the unpack", **res)
    _IN_FLIGHT.pop("unpack_out_unchecked", None)
    res["seconds"] = round(time.time() - t0, 1)
    return res


# --------------------------------------------------------------------------
# repack
# --------------------------------------------------------------------------

def _ref_positions(forge):
    """id -> position in a reference forge's index (for --ties-like)."""
    return {r["id"]: i for i, r in enumerate(index_records(forge))}


def _write_pinned(atk, folder_str, packed, partial, timestamp, umac_root, ties_like):
    """ForgeFile.Serialize's steps with its three run-dependent inputs fed in.

    ATK's own code does the format work: DataFile.CreateForgeEntry reads each
    file (ID, type, length) and ForgeFile.Serialize27 / FileSet.WriteToFile27
    write the forge. What is replayed here is only the glue Serialize puts
    between them (ATK 1.3.1): sort by the number before '_-_', keep the first
    file per ID, chain each entry's offset onto the previous one, one FileSet,
    and EntriesCount = the number of files listed (before the drop). What is
    fed in instead of taken from the run: the TimeStamp (Serialize: UtcNow),
    the path UMACHash hashes (Serialize: the folder's), and the order of files
    that share a number (Serialize: whatever its parallel listing produced).
    Returns the list order used."""
    from System import Activator, Array, Int32, UInt32, UInt64
    from System.IO import BufferedStream, FileMode, FileStream
    from System.Reflection import BindingFlags
    np_ = BindingFlags.NonPublic | BindingFlags.Instance
    cfe = ab.T("AnvilToolkit.FileTypes.AnvilNext.Containers.DataFile").GetMethod("CreateForgeEntry")
    fe_t = ab.T("AnvilToolkit.FileTypes.AnvilNext.Containers.ForgeEntry")
    fs_t = ab.T("AnvilToolkit.FileTypes.AnvilNext.Containers.FileSet")
    ff_t = ab.T(FORGE_FILE)

    made = {}
    for n in sorted(packed):
        e = cfe.Invoke(None, [folder_str + "\\" + n, UInt32(timestamp), atk.game])
        if umac_root is not None:
            e.UMACHash = UInt64(atk.crc64(umac_root + "\\" + n))
        made[n] = e
    ref = _ref_positions(ties_like) if ties_like else {}
    big = 1 << 62
    order = sorted(packed, key=lambda n: (leading_number(n), ref.get(int(made[n].ID), big), n))
    kept, seen = [], set()
    for n in order:
        e = made[n]
        if int(e.ID) in seen:
            continue
        if kept:
            e.Offset = kept[-1].Offset + kept[-1].LengthOnDisk
        kept.append(e)
        seen.add(int(e.ID))

    entries = Array.CreateInstance(fe_t, len(kept))
    for i, e in enumerate(kept):
        entries.SetValue(e, i)
    fs = Activator.CreateInstance(fs_t)
    fs_t.GetProperty("Entries").SetValue(fs, entries)
    sets = Array.CreateInstance(fs_t, 1)
    sets.SetValue(fs, 0)
    ff = atk.forge_file()
    ff_t.GetProperty("FileSets", np_).SetValue(ff, sets)
    ff_t.GetProperty("EntriesCount", np_).SetValue(ff, Int32(len(order)))
    bw = Activator.CreateInstance(ab.T("AnvilToolkit.BiendianBinaryWriter"),
                                  [BufferedStream(FileStream(partial, FileMode.Create), 10485760)])
    try:
        ff_t.GetMethod("Serialize27", np_).Invoke(ff, [bw])
    finally:
        bw.Dispose()
    return order


def repack(folder, out, atk_dir=None, oodle=None, force=False, pin=False, timestamp=None,
           umac_root=None, ties_like=None, verify=True, atk=None):
    t0 = time.time()
    folder = os.path.abspath(folder).rstrip("\\/")
    out = os.path.abspath(out)
    partial = out + ".partial"
    pin = pin or timestamp is not None or umac_root is not None or ties_like is not None
    if not os.path.isdir(folder):
        raise Usage(f"no such folder: {folder}")
    if not out.lower().endswith(".forge"):
        raise Usage(f"--out must name a .forge file: {out}")
    guard_output(out, atk_dir)
    guard_output(partial, atk_dir)
    if _inside(out, folder):
        raise Refused("the output forge must not be inside the folder being packed")
    if os.path.isdir(out):
        raise Usage(f"{out} is a folder")
    if os.path.exists(out) and not force:
        raise Refused(f"{out} exists; pass --force to replace it", path=out)
    if os.path.exists(partial) and not force:
        raise Refused(f"{partial} exists (a stale run?); pass --force or remove it", path=partial)
    if timestamp is not None and not (0 <= timestamp < 2 ** 32):
        raise Usage("--timestamp must fit a uint32")
    if ties_like is not None:
        ties_like = os.path.abspath(ties_like)
        if not os.path.isfile(ties_like):
            raise Usage(f"--ties-like: no such forge: {ties_like}")
        try:
            if not _ref_positions(ties_like):
                raise ValueError("its index has no entries")
        except (OSError, ValueError, struct.error) as e:
            raise Usage(f"--ties-like: cannot read {ties_like} as a forge: {e}")
    if umac_root is not None:
        umac_root = umac_root.rstrip("\\/")
    packed, skipped, subdirs = folder_listing(folder)
    if not packed:
        raise Usage(f"nothing ATK would pack in {folder}")

    atk = atk or Atk(atk_dir, oodle, near=folder)
    from System.IO import DirectoryInfo
    # The GUI passes DirectoryInfo.FullName; UMACHash hashes this string + "\" + name.
    folder_str = str(DirectoryInfo(folder).FullName).rstrip("\\")
    root_hashed = umac_root if umac_root is not None else folder_str
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(partial):
        os.remove(partial)
    log = ""
    _IN_FLIGHT["repack_partial"] = partial
    _say(f"repacking {len(packed)} files from {folder} with "
         f"{'the pinned engine' if pin else 'ATK Serialize'}")
    try:
        if pin:
            ts = timestamp if timestamp is not None else int(time.time())
            _write_pinned(atk, folder_str, packed, partial, ts, umac_root, ties_like)
            log = atk.take_log()
            if not os.path.isfile(partial):
                raise AtkFailed("ATK's Serialize27 wrote nothing", atk_log=_tail(log))
        else:
            task = ab.T(FORGE_FILE).GetMethod("Serialize").Invoke(
                atk.forge_file(), [folder_str, partial, atk.game])
            task.Wait()
            log = atk.take_log()
            if "Finished repacking" not in log or not os.path.isfile(partial):
                raise AtkFailed("ATK did not finish the repack", atk_log=_tail(log))

        # Map every index record back to its file through the hash of its path.
        recs = index_records(partial)
        by_umac = {}
        for n in packed:
            by_umac.setdefault(atk.crc64(root_hashed + "\\" + n), []).append(n)
        clash = [v for v in by_umac.values() if len(v) > 1]
        if clash:
            raise CheckFailed("two files share a UMACHash; cannot map records to files", clash=clash)
        by_umac = {k: v[0] for k, v in by_umac.items()}
        unmapped = [r["name"] for r in recs if r["umac"] not in by_umac]
        if unmapped:
            raise CheckFailed("index records that map to no file", records=unmapped[:20])
        in_index = {by_umac[r["umac"]] for r in recs}
        dropped = []
        for n in packed:
            if n not in in_index:
                fid = atk.forge_entry_id(folder_str + "\\" + n)
                kept = [by_umac[r["umac"]] for r in recs if r["id"] == fid]
                dropped.append({"file": n, "id": fid, "kept": kept[0] if kept else None})
        stamps = sorted({r["timestamp"] for r in recs})
        ties = tie_groups(packed)
        tied = {n for v in ties.values() for n in v}
        res = {"engine": "pinned" if pin else "atk-serialize",
               "folder": folder, "forge_out": out,
               "packed_files": len(packed), "entries": len(recs),
               "skipped_files": skipped, "subfolders_ignored": subdirs,
               "dropped": dropped, "ties": ties,
               "tie_order_in_forge": [by_umac[r["umac"]] for r in recs
                                      if by_umac[r["umac"]] in tied],
               "timestamp": stamps[0] if len(stamps) == 1 else stamps,
               "umac_root": root_hashed, "ties_like": ties_like,
               "atk": atk.describe(), "atk_log": _tail(log)}
        if dropped:
            # ATK skips a file whose ID it has already packed, without a word. That is a
            # lost file whether or not the byte check runs (--no-verify included).
            raise CheckFailed(f"ATK dropped {len(dropped)} file(s) whose ID an earlier file "
                              "already has; the forge was deleted", **res)
        if verify:
            _say(f"checking the {len(recs)}-entry forge against the folder (forge_inspect --folder)")
            text, ok = fi.folder_sync(partial, folder)
            res["in_sync"] = ok
            res["folder_sync"] = [ln for ln in text.splitlines() if ln.strip()][1:]
            if not ok:
                raise CheckFailed("forge_inspect --folder: the repack is NOT IN SYNC with the "
                                  "folder; the forge was deleted", **res)
        os.replace(partial, out)
        # Listed until this function returns: a timeout while hashing leaves a complete,
        # checked forge whose hash nobody reported, and the JSON must say so.
        _IN_FLIGHT["repack_out_unhashed"] = out
        _IN_FLIGHT.pop("repack_partial", None)
    except Fail:
        if os.path.exists(partial):
            os.remove(partial)
        raise
    except Exception as e:                       # noqa: BLE001
        if os.path.exists(partial):
            os.remove(partial)
        raise AtkFailed(f"ATK's repack threw: {str(e)[:400]}", atk_log=_tail(log or atk.take_log()))
    res["size"] = os.path.getsize(out)
    res["sha256"] = sha256(out)
    _IN_FLIGHT.pop("repack_out_unhashed", None)
    res["seconds"] = round(time.time() - t0, 1)
    return res


# --------------------------------------------------------------------------
# containers: unpack-data / repack-data, through ATK's own DataFile
# --------------------------------------------------------------------------
#
# A container .data is two compressed blocks: its metadata (the record table and
# MetaData blocks, LZMA inside) and its files (the records, verbatim). ATK's
# DataFile.Serialize always adds a SignatureBlock to the metadata: ATK's name and
# version, Date = DateTime.Now.Ticks at write time, and Settings.UserName with its
# CRC64; it keeps earlier signatures by other named users. So no two container
# repacks are byte-identical, the GUI's included, and the proof is by record
# (db_patch.py --sync / --compare), never by SHA-256. (ATK 1.3.1, decompiled
# 2026-12-04; DataFile.GetFileSignature, the "Repacked using ... on <date>" text,
# has no caller.)

DATA_FILE = "AnvilToolkit.FileTypes.AnvilNext.Containers.DataFile"
META_DATA = "AnvilToolkit.FileTypes.AnvilNext.Containers.Data.MetaData"
SIGNATURE_BLOCK = "AnvilToolkit.FileTypes.AnvilNext.Containers.Data.SignatureBlock"
_CFD_MAGIC_BYTES = struct.pack("<Q", 0x1004FA9957FBAA33)   # a GRB .data starts with it


def _db_patch():
    import db_patch                       # a sibling tool; read-only on everything
    return db_patch


def db_sync(folder, target, oodle=None):
    """db_patch.py --sync: would repacking `folder` reproduce `target`'s records?"""
    import contextlib
    import io
    dp = _db_patch()
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            rc = dp.sync(folder, target, dp.DB_ENTRY, oodle)
    except SystemExit as e:                  # db_patch reports unreadable input this way
        raise CheckFailed(f"db_patch could not read: {e}", target=os.path.abspath(target))
    lines = [ln.rstrip() for ln in buf.getvalue().splitlines() if ln.strip()]
    return {"in_sync": rc == 0, "lines": lines[:60]}


_BAD_NAME_CHARS = set('<>:"/\\|?*')


def _restore_names(atk, folder, data):
    """Rename the record files whose names ATK's unpack lost back to the container's own.

    ATK's DataFile.Deserialize names each file `<k>_-_<name>.<type>` through
    Path.GetFileNameWithoutExtension(name), so a name with a dot loses everything
    after its last dot, and a record with an EMPTY name gets one made up from the
    game file list. Serialize takes the name back from the file name, so a GUI
    repack renames those records (317 of 61,462 in GRB's vanilla DB container,
    2026-12-04). Here the file gets the full name, or `unnamed`, which Serialize
    turns back into an empty name. The GUI does not do this."""
    dp = _db_patch()
    try:
        picked, _ = dp.atk_selection(folder)
        live = dp.by_cid(dp.container(data, dp.DB_ENTRY, atk.oodle))
    except SystemExit as e:
        raise CheckFailed(f"db_patch could not read: {e}", data=data)
    renamed, kept_lossy = [], []
    for cid, p in picked.items():
        rec = live.get(cid)
        if rec is None or rec.name == p.name:
            continue
        want = rec.name or "unnamed"
        ext = p.file.rsplit(".", 1)[-1]
        new = f"{p.number}_-_{want}.{ext}"
        why = None
        if any(ch in _BAD_NAME_CHARS or ord(ch) < 32 for ch in want) or want != want.rstrip(" ."):
            why = "not a valid file name"
        elif rec.name and rec.name.lower() == "unnamed":
            why = "a record literally named 'unnamed' would read back as empty"
        elif os.path.exists(dp._long(os.path.join(folder, new))):
            why = f"{new} exists"
        if why:
            kept_lossy.append({"cid": cid, "file": p.file, "name": rec.name, "why": why})
            continue
        os.rename(dp._long(os.path.join(folder, p.file)), dp._long(os.path.join(folder, new)))
        renamed.append({"cid": cid, "from": p.file, "to": new})
        picked[cid] = p._replace(file=new, name=rec.name)
    return renamed, kept_lossy, _sync_picked(picked, live)


def _sync_picked(picked, live):
    """db_patch.sync's verdict from records already read (one pass over the folder, not
    two): the same fields, the same order test."""
    only_f = [c for c in picked if c not in live]
    only_c = [c for c in live if c not in picked]
    changed = [c for c, p in picked.items() if c in live and
               (live[c].payload, live[c].name, live[c].type_id, live[c].header) !=
               (p.payload, p.name, p.type_id, p.header)]
    order = list(live) == list(picked)
    lines = [f"folder   : ATK would pack {len(picked):,} records",
             f"container: {len(live):,} records",
             f"  only in folder {len(only_f)} | only in container {len(only_c)} | "
             f"differ {len(changed)} | order identical {order}"]
    lines += [f"    differs: 0x{c:x} {picked[c].file}" for c in changed[:20]]
    ok = not (only_f or only_c or changed) and order
    lines.append("IN SYNC" if ok else "NOT IN SYNC")
    return {"in_sync": ok, "lines": lines}


def db_compare(a, b, oodle=None, entry=None, limit=200):
    """db_patch.py --compare as data. Either side: a container .data, a forge (the
    container entry inside it, the DB by default) or a records folder."""
    dp = _db_patch()
    ent = entry or dp.DB_ENTRY
    try:
        ra, rb = dp.records(a, ent, oodle), dp.records(b, ent, oodle)
    except SystemExit as e:                  # db_patch reports unreadable input this way
        raise CheckFailed(f"db_patch could not read: {e}", a=os.path.abspath(a), b=os.path.abspath(b))
    added = [c for c in rb if c not in ra]
    removed = [c for c in ra if c not in rb]
    changed = [c for c in rb if c in ra and (ra[c].payload, ra[c].name, ra[c].type_id, ra[c].header)
               != (rb[c].payload, rb[c].name, rb[c].type_id, rb[c].header)]
    rows = []
    for c in changed[:limit]:
        x, y = ra[c].payload, rb[c].payload
        offs = [i for i in range(min(len(x), len(y))) if x[i] != y[i]]
        rows.append({"cid": c, "cid_hex": f"0x{c:x}", "name": rb[c].name, "bytes": len(offs),
                     "first": offs[0] if offs else None, "last": offs[-1] if offs else None,
                     "size_a": len(x), "size_b": len(y),
                     "renamed_from": ra[c].name if ra[c].name != rb[c].name else None,
                     "type_or_header": (ra[c].type_id, ra[c].header) != (rb[c].type_id, rb[c].header)})
    return {"a": os.path.abspath(a), "b": os.path.abspath(b),
            "records_a": len(ra), "records_b": len(rb),
            "identical": len(rb) - len(added) - len(changed),
            "changed": len(changed), "added": len(added), "removed": len(removed),
            "changed_records": rows,
            "added_records": [{"cid": c, "name": rb[c].name} for c in added[:limit]],
            "removed_records": [{"cid": c, "name": ra[c].name} for c in removed[:limit]]}


def _is_container(path):
    with open(path, "rb") as f:
        return f.read(8) == _CFD_MAGIC_BYTES


def _clr():
    import clr                            # noqa: F401 - pythonnet, loaded by Atk
    from System import Activator, Array, Boolean, String, Type
    from System.Reflection import BindingFlags
    return clr, Activator, Array, Boolean, String, Type, BindingFlags


def _data_file(atk):
    _, Activator, *_ = _clr()
    return Activator.CreateInstance(ab.T(DATA_FILE), [atk.game])     # DataFile(Game): no GUI, no Task


def _read_metadata(atk, df, path):
    """DataFile.GetMetaData on a container, read the way the GUI reads the one it overwrites."""
    from System.IO import BinaryReader, File, MemoryStream
    br = BinaryReader(MemoryStream(File.ReadAllBytes(path)))
    try:
        return ab.T(DATA_FILE).GetMethod("GetMetaData").Invoke(df, [br])
    finally:
        br.Dispose()


def _signatures(atk, path):
    """The SignatureBlocks in a container's metadata, read back from their fields (the
    properties fall back to now and to this machine's setting, the fields don't)."""
    import datetime
    df = _data_file(atk)
    md = _read_metadata(atk, df, path)
    if md is None:
        return {"blocks": 0, "list": []}
    sig_t = ab.T(SIGNATURE_BLOCK)
    blocks = ab.T(META_DATA).GetMethod("GetAllBlocks").MakeGenericMethod(sig_t).Invoke(md, None)
    out = []
    for b in blocks:
        def f(name):
            return sig_t.GetField(name).GetValue(b)
        ticks = int(f("_date"))
        when = None
        if ticks > 0:
            when = (datetime.datetime(1, 1, 1) + datetime.timedelta(microseconds=ticks // 10)).isoformat()
        user = str(f("_username") or "")
        out.append({"tool": str(f("_toolname") or ""),
                    "version": f"{int(f('_majorVersion'))}.{int(f('_minorVersion'))}.{int(f('_buildVersion'))}",
                    "date_ticks": ticks, "date_local": when,
                    "user": f"(set, {len(user)} chars)" if user else "(none)",
                    "user_crc": int(f("_usercrc"))})
    return {"blocks": len(out), "list": out}


def unpack_data(data, out, atk_dir=None, oodle=None, verify=True, atk=None, keep_names=False):
    """Unpack a container .data into its records folder with ATK's DataFile.Deserialize,
    into the GUI's own layout (<stage>\\Extracted\\<name>.data, so side files get the
    GUI's names), then move that folder to `out`. keep_names: afterwards, give back the
    record names ATK's naming loses (see _restore_names); the GUI does not."""
    t0 = time.time()
    data, out = os.path.abspath(data), os.path.abspath(out).rstrip("\\/")
    if not os.path.isfile(data):
        raise Usage(f"no such container: {data}")
    if not _is_container(data):
        raise Usage(f"{data} is not a GRB container .data (no compressed-data magic at its start)")
    stage = out + ".atk-unpack"
    guard_output(out, atk_dir, tree=True)
    guard_output(stage, atk_dir, tree=True)      # removed again on failure
    if os.path.exists(out):
        raise Refused(f"{out} already exists; unpack only into a new folder", path=out)
    if os.path.exists(stage):
        raise Refused(f"{stage} is in the way (a stale run?); remove it first", path=stage)
    backups = os.path.join(os.path.dirname(data), "Backups")
    backups_before = dir_state(backups)

    atk = atk or Atk(atk_dir, oodle, near=data)
    _, _, Array, _, String, Type, BindingFlags = _clr()
    names = atk.prime_names()
    extract = os.path.join(stage, "Extracted", os.path.basename(data))
    os.makedirs(os.path.dirname(extract))
    _IN_FLIGHT["unpack_data_stage"] = stage
    _say(f"unpacking container {data} ({os.path.getsize(data):,} bytes) with ATK's DataFile.Deserialize")
    log = ""
    try:
        t = ab.T(DATA_FILE)
        df = _data_file(atk)
        t.GetField("ExtractFolder", BindingFlags.NonPublic | BindingFlags.Instance).SetValue(df, extract)
        r = t.GetMethod("Deserialize", Array[Type]([String("").GetType()])).Invoke(df, [data])
        failed, msg = bool(r.Item1), str(r.Item2)
        log = atk.take_log()
        if failed or not msg.startswith("Finished unpacking") or not os.path.isdir(extract):
            raise AtkFailed(f"ATK did not finish the container unpack: {msg}", atk_log=_tail(log))
        stray = [os.path.relpath(os.path.join(b, n), stage)
                 for b, ds, fs in os.walk(stage) for n in ds + fs
                 if not os.path.join(b, n).startswith(extract)
                 and os.path.join(b, n) != os.path.dirname(extract)]
        if stray:
            raise AtkFailed(f"ATK left more than the unpack folder in {stage}", stray=stray[:20])
        os.rename(extract, out)
        _IN_FLIGHT["unpack_data_out_unchecked"] = out
        shutil.rmtree(stage)
        _IN_FLIGHT.pop("unpack_data_stage", None)
    except Fail:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    except Exception as e:                       # noqa: BLE001 - a reflection call failed
        shutil.rmtree(stage, ignore_errors=True)
        raise AtkFailed(f"ATK's container unpack threw: {str(e)[:400]}", atk_log=_tail(log or atk.take_log()))

    if dir_state(backups) != backups_before:
        raise AtkFailed(f"a Backups folder beside the container changed: {backups}", backups=backups)
    restored = sync = None
    if keep_names:
        _say("giving back the record names ATK's unpack lost (--keep-names), and checking the "
             "records in the same pass")
        renamed, lossy, sync = _restore_names(atk, out, data)
        restored = {"renamed": len(renamed), "examples": renamed[:10], "not_restorable": lossy[:20],
                    "not_restorable_count": len(lossy)}
    listing = sorted(os.listdir(out))
    res = {"data": data, "data_sha256": sha256(data), "folder_out": out, "files": len(listing),
           "keep_names": keep_names, "names_restored": restored,
           "side_files": [n for n in listing if os.path.splitext(n)[1].lower() in (".prefetchdata", ".filtertable")],
           "names_loaded": names, "atk": atk.describe(), "atk_log": _tail(log),
           "backups_beside_data": "unchanged" if backups_before is not None else "none, none made"}
    if verify or keep_names:
        if sync is None:
            _say(f"checking {len(listing)} files against the container (db_patch --sync)")
            sync = db_sync(out, data, atk.oodle)
        s = sync
        res["in_sync"], res["sync"] = s["in_sync"], s["lines"]
        if not s["in_sync"]:
            res["seconds"] = round(time.time() - t0, 1)
            raise CheckFailed("db_patch --sync: the unpack folder does not reproduce the container", **res)
    _IN_FLIGHT.pop("unpack_data_out_unchecked", None)
    res["seconds"] = round(time.time() - t0, 1)
    return res


def repack_data(folder, out, original=None, atk_dir=None, oodle=None, force=False, verify=True, atk=None):
    """Pack a records folder into a container .data with ATK's DataFile.Serialize, as the
    GUI's "repack data file" does: GetFiles order, stable sort on the number before '_-_',
    first file per ClassID, the GUI's ignored extensions; the metadata of `original` (the
    container the folder came from, which the GUI reads before it overwrites it) passed as
    oldMetaData. Written to <out>.partial, checked, renamed."""
    t0 = time.time()
    folder = os.path.abspath(folder).rstrip("\\/")
    out = os.path.abspath(out)
    partial = out + ".partial"
    if not os.path.isdir(folder):
        raise Usage(f"no such folder: {folder}")
    if not out.lower().endswith(".data"):
        raise Usage(f"--out must name a .data file: {out}")
    guard_output(out, atk_dir)
    guard_output(partial, atk_dir)
    if _inside(out, folder):
        raise Refused("the output container must not be inside the folder being packed")
    if os.path.isdir(out):
        raise Usage(f"{out} is a folder")
    if os.path.exists(out) and not force:
        raise Refused(f"{out} exists; pass --force to replace it", path=out)
    if os.path.exists(partial) and not force:
        raise Refused(f"{partial} exists (a stale run?); pass --force or remove it", path=partial)
    if original is not None:
        original = os.path.abspath(original)
        if not os.path.isfile(original):
            raise Usage(f"--original: no such container: {original}")
        if not _is_container(original):
            raise Usage(f"--original: {original} is not a GRB container .data")
    if not any(os.path.isfile(os.path.join(folder, n)) for n in os.listdir(folder)):
        raise Usage(f"nothing to pack in {folder}")

    atk = atk or Atk(atk_dir, oodle, near=original or folder)
    clr, _, Array, Boolean, String, Type, _ = _clr()
    from System.IO import FileAccess, FileMode, FileShare, FileStream, Stream
    t = ab.T(DATA_FILE)
    df = _data_file(atk)
    old_md = _read_metadata(atk, df, original) if original else None
    ser = t.GetMethod("Serialize", Array[Type]([clr.GetClrType(Stream), String("").GetType(),
                                                ab.T(META_DATA), Boolean(False).GetType()]))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if os.path.exists(partial):
        os.remove(partial)
    _IN_FLIGHT["repack_data_partial"] = partial
    _say(f"repacking container from {folder} with ATK's DataFile.Serialize")
    log = ""
    try:
        fs = FileStream(partial, FileMode.Create, FileAccess.Write, FileShare.Read)
        try:
            r = ser.Invoke(df, [fs, folder, old_md, False])
        finally:
            fs.Dispose()
        failed, msg = bool(r.Item1), str(r.Item2)
        log = atk.take_log()
        if failed or not msg.startswith("Finished repacking") or not os.path.isfile(partial):
            raise AtkFailed(f"ATK did not finish the container repack: {msg}", atk_log=_tail(log))
        res = {"folder": folder, "data_out": out, "original": original,
               "atk": atk.describe(), "atk_log": _tail(log)}
        if verify and original:
            # Two 14 MB containers instead of every file again (each pass over 61,462 fresh
            # files costs 10-30 min on SylDesk, 2026-12-04). Anything ATK packed that the
            # caller did not mean shows up here as added, removed or changed.
            res["verified_by"] = "record compare with --original (the caller checks the change)"
            res["compare"] = db_compare(original, partial, atk.oodle)
            res["compare"]["b"] = out
            res["records"] = res["compare"]["records_b"]
        elif verify:
            _say("checking the container against the folder (db_patch --sync)")
            s = db_sync(folder, partial, atk.oodle)
            res["verified_by"] = "db_patch --sync of the folder"
            res["in_sync"], res["sync"] = s["in_sync"], s["lines"]
            if not s["in_sync"]:
                raise CheckFailed("db_patch --sync: the new container is not what the folder says; "
                                  "it was deleted", **res)
        os.replace(partial, out)
        _IN_FLIGHT["repack_data_out_unhashed"] = out
        _IN_FLIGHT.pop("repack_data_partial", None)
    except Fail:
        if os.path.exists(partial):
            os.remove(partial)
        raise
    except Exception as e:                       # noqa: BLE001
        if os.path.exists(partial):
            os.remove(partial)
        raise AtkFailed(f"ATK's container repack threw: {str(e)[:400]}", atk_log=_tail(log or atk.take_log()))
    res["size"] = os.path.getsize(out)
    res["sha256"] = sha256(out)
    res["signature"] = _signatures(atk, out)
    if original and "compare" not in res:
        res["compare"] = db_compare(original, out, atk.oodle)
        res["records"] = res["compare"]["records_b"]
    _IN_FLIGHT.pop("repack_data_out_unhashed", None)
    res["seconds"] = round(time.time() - t0, 1)
    return res


# --------------------------------------------------------------------------
# compare: is this forge the expected one, apart from what ATK varies per run?
# --------------------------------------------------------------------------

# Info-record bytes that depend on the run or on the entry's position, not on
# the folder: UMACHash (+4, 8 bytes), TimeStamp (+40, 4 bytes), and two int32s
# ATK reads and discards: +28 the next entry's position, +32 the previous one's
# (Ubisoft ends the chain with -1; ATK writes the entry count as the last
# "next"). Not masked, on purpose: SCCStatusData (+172), SCCStatusAttributes
# (+184) and IsHidden (+188). ATK writes 2, 2, 1 on every entry, Ubisoft's
# forges carry 4, 4, 0, so an ATK forge against a Ubisoft-built one reports
# them under index_fields; ATK against ATK, they match (2026-12-03).
_RUN_FIELDS = ((4, 12), (40, 44))
_POSITION_FIELDS = ((28, 36),)


def _masked(raw):
    b = bytearray(raw)
    for a, z in _RUN_FIELDS + _POSITION_FIELDS:
        b[a:z] = bytes(z - a)
    return bytes(b)


def _entry_table(path):
    """(records, id -> [entries in index order]); a list per ID, in case of duplicates."""
    recs = index_records(path)
    out = {}
    with open(path, "rb") as f:
        for pos, r in sorted(enumerate(recs), key=lambda pr: pr[1]["offset"]):
            f.seek(r["info_at"])
            raw = f.read(INFO_RECORD)
            f.seek(r["offset"])
            h, n = hashlib.sha256(), r["length"]
            while n > 0:
                b = f.read(min(n, 8 << 20))
                if not b:
                    break
                h.update(b)
                n -= len(b)
            out.setdefault(r["id"], []).append({
                "pos": pos, "name": r["name"], "ext": struct.unpack_from("<I", raw, 16)[0],
                "length": r["length"], "sha": h.hexdigest(), "info": _masked(raw),
                "timestamp": r["timestamp"], "umac": r["umac"]})
    for v in out.values():
        v.sort(key=lambda e: e["pos"])
    return recs, out


def _skeleton(path, recs):
    """The spans of a forge no entry accounts for: not any entry's data, offset row or info
    row. That is the header, the FileSet records, the folder table, reserved space and
    padding. In ATK's output none of it depends on the run (2026-12-03 byte diffs)."""
    size = os.path.getsize(path)
    cover = sorted([(r["offset"], r["offset"] + max(r["length"], 0)) for r in recs]
                   + [(r["off_at"], r["off_at"] + 20) for r in recs]
                   + [(r["info_at"], r["info_at"] + INFO_RECORD) for r in recs])
    spans, pos = [], 0
    for a, z in cover:
        a, z = max(0, min(a, size)), max(0, min(z, size))
        if a > pos:
            spans.append((pos, a))
        pos = max(pos, z)
    if pos < size:
        spans.append((pos, size))
    return spans


def _clip(spans, lo, hi):
    return [(max(a, lo), min(z, hi)) for a, z in spans if min(z, hi) > max(a, lo)]


def _diff_spans(a, b, spans, limit):
    """(first `limit` differing offsets, total count) over `spans`, read from both files."""
    offs, count = [], 0
    with open(a, "rb") as fa, open(b, "rb") as fb:
        for s, e in spans:
            fa.seek(s)
            fb.seek(s)
            pos = s
            while pos < e:
                n = min(8 << 20, e - pos)
                x, y = fa.read(n), fb.read(n)
                if x != y:
                    for k in range(0, min(len(x), len(y)), 4096):
                        if x[k:k + 4096] != y[k:k + 4096]:
                            for j in range(k, min(k + 4096, len(x), len(y))):
                                if x[j] != y[j]:
                                    count += 1
                                    if len(offs) < limit:
                                        offs.append(pos + j)
                pos += n
    return offs, count


def _same_but_run_fields(a, b, recs_b):
    """True when the two files differ only inside TimeStamp/UMACHash bytes."""
    if os.path.getsize(a) != os.path.getsize(b):
        return False
    import bisect
    spans = sorted((r["info_at"] + x, r["info_at"] + z) for r in recs_b for x, z in _RUN_FIELDS)
    starts = [s for s, _ in spans]

    def masked(off):
        i = bisect.bisect_right(starts, off) - 1
        return i >= 0 and off < spans[i][1]

    with open(a, "rb") as fa, open(b, "rb") as fb:
        pos = 0
        while True:
            x, y = fa.read(8 << 20), fb.read(8 << 20)
            if not x:
                return not y
            if x != y:
                for k in range(0, len(x), 4096):
                    if x[k:k + 4096] != y[k:k + 4096]:
                        for j in range(k, min(k + 4096, len(x))):
                            if x[j] != y[j] and not masked(pos + j):
                                return False
            pos += len(x)


HEADER_BYTES = 1094                     # scimitar header up to the first FileSet


def compare(actual, expected, strict_order=False, limit=50):
    t0 = time.time()
    for p in (actual, expected):
        if not os.path.isfile(p):
            raise Usage(f"no such forge: {p}")
        with open(p, "rb") as f:
            if f.read(8) != b"scimitar":
                raise Usage(f"{p} is not a .forge (no scimitar magic)")
    actual, expected = os.path.abspath(actual), os.path.abspath(expected)
    _say(f"comparing {os.path.basename(actual)} with {os.path.basename(expected)}")
    try:
        recs_b, tb = _entry_table(expected)
    except (OSError, ValueError, struct.error) as e:
        raise Usage(f"--expected: cannot read {expected} as a forge: {e}")
    try:
        recs_a, ta = _entry_table(actual)
    except (OSError, ValueError, struct.error) as e:
        raise CheckFailed(f"cannot read the forge's index: {e}", forge=actual, expected=expected,
                          equivalent=False)

    d = {"header_bytes": [], "other_bytes": [], "layout": None, "size": None,
         "missing": [], "extra": [], "content": [], "name": [], "type": [],
         "index_fields": [], "duplicate_ids": []}
    counts = {}
    sa, sb = os.path.getsize(actual), os.path.getsize(expected)
    if sa != sb:
        d["size"] = {"actual": sa, "expected": sb}

    # The skeleton: compared byte for byte where both forges have it in the same place.
    sk_a, sk_b = _skeleton(actual, recs_a), _skeleton(expected, recs_b)
    if sk_a != sk_b:
        first = next(((x, y) for x, y in zip(sk_a, sk_b) if x != y), None)
        d["layout"] = {"actual_spans": len(sk_a), "expected_spans": len(sk_b),
                       "first_difference": {"actual": first[0], "expected": first[1]} if first else
                       "one forge has more spans"}
        hb = _clip(sk_b, 0, HEADER_BYTES) if _clip(sk_a, 0, HEADER_BYTES) == _clip(sk_b, 0, HEADER_BYTES) else []
    else:
        hb = _clip(sk_b, 0, HEADER_BYTES)
        d["other_bytes"], n = _diff_spans(actual, expected, _clip(sk_b, HEADER_BYTES, sb), limit)
        if n:
            counts["other_bytes"] = n
    d["header_bytes"], n = _diff_spans(actual, expected, hb, limit)
    if n:
        counts["header_bytes"] = n

    for fid in sorted(set(ta) | set(tb)):
        la, lb = ta.get(fid, []), tb.get(fid, [])
        if len(la) != len(lb) and la and lb:
            d["duplicate_ids"].append({"id": fid, "name": lb[0]["name"],
                                       "actual": len(la), "expected": len(lb)})
        if not la:
            d["missing"].append({"id": fid, "name": lb[0]["name"]})
            continue
        if not lb:
            d["extra"].append({"id": fid, "name": la[0]["name"]})
            continue
        for x, y in zip(la, lb):            # duplicates pair up in index order
            if x["name"] != y["name"]:
                d["name"].append({"id": fid, "actual": x["name"], "expected": y["name"]})
            if x["ext"] != y["ext"]:
                d["type"].append({"id": fid, "name": y["name"], "actual": x["ext"], "expected": y["ext"]})
            if x["sha"] != y["sha"] or x["length"] != y["length"]:
                d["content"].append({"id": fid, "name": y["name"], "actual_length": x["length"],
                                     "expected_length": y["length"]})
            elif x["info"] != y["info"]:
                d["index_fields"].append({"id": fid, "name": y["name"],
                                          "info_offsets": [i for i in range(INFO_RECORD)
                                                           if x["info"][i] != y["info"][i]]})
    for k, v in d.items():
        if isinstance(v, list) and v and k not in ("header_bytes", "other_bytes"):
            counts[k] = len(v)
    d = {k: (v[:limit] if isinstance(v, list) else v) for k, v in d.items()}

    # Order: the k-th occurrence of an ID in one index against its k-th in the other.
    def keyed(recs):
        seen, out = {}, []
        for r in recs:
            k = seen.get(r["id"], 0)
            seen[r["id"]] = k + 1
            out.append((r["id"], k))
        return out
    ka, kb = keyed(recs_a), keyed(recs_b)
    pos_a = {k: i for i, k in enumerate(ka)}
    moved = [{"id": k[0], "name": recs_b[i]["name"], "actual_pos": pos_a[k], "expected_pos": i}
             for i, k in enumerate(kb) if k in pos_a and pos_a[k] != i]
    same_order = ka == kb
    structural = not any(v for v in d.values())
    equivalent = structural and (same_order or not strict_order)
    byte_identical = sa == sb and sha256(actual) == sha256(expected)
    except_run = byte_identical or (same_order and structural and
                                    _same_but_run_fields(actual, expected, recs_b))
    res = {"forge": actual, "expected": expected,
           "equivalent": equivalent, "strict_order": strict_order,
           "byte_identical": byte_identical,
           "identical_except_run_fields": except_run,
           "entries": {"actual": len(recs_a), "expected": len(recs_b)},
           "differences": d, "difference_counts": counts,
           "order": {"same": same_order, "moved": moved[:limit], "moved_count": len(moved)},
           "run_fields": {
               "timestamp": {"actual": sorted({r["timestamp"] for r in recs_a})[:5],
                             "expected": sorted({r["timestamp"] for r in recs_b})[:5]},
               "umac_differs": sum(1 for fid, lb in tb.items() if fid in ta
                                   and ta[fid][0]["umac"] != lb[0]["umac"])},
           "ignored": ["TimeStamp", "UMACHash", "entry offsets and next/prev positions"]
           + ([] if strict_order else ["entry order"]),
           "seconds": round(time.time() - t0, 1)}
    if not equivalent:
        what = [k for k, v in d.items() if v] + ([] if same_order or not strict_order else ["order"])
        raise CheckFailed("not equivalent: " + ", ".join(what), **res)
    return res


# --------------------------------------------------------------------------
# selftest: a tiny synthetic forge, no game data, no Oodle
# --------------------------------------------------------------------------

_CFD_MAGIC = 0x1004FA9957FBAA33


def _cfd(payload, block=32768):
    """One CompressedFileData with every block stored raw (sizes equal = no codec)."""
    blocks = [payload[i:i + block] for i in range(0, len(payload), block)] or [b""]
    out = struct.pack("<QhBHHi", _CFD_MAGIC, 3, 3, 32768, 32768, len(blocks))
    out += b"".join(struct.pack("<ii", len(b), len(b)) for b in blocks)
    out += b"".join(struct.pack("<I", zlib.adler32(b, 0) & 0xFFFFFFFF) + b for b in blocks)
    return out


def synthetic_data(class_id, type_name, name, body_len):
    """A minimal GRB-layout .data: a metadata block, then one resource frame
    (type id, payload length, name, one-byte FileHeader, payload starting with
    ClassID and type id). Enough for ATK's CreateForgeEntry; not a real resource."""
    tid = zlib.crc32(type_name.encode("ascii"))
    body = bytes((class_id + i) & 0xFF for i in range(body_len))
    payload = struct.pack("<QI", class_id, tid) + body
    nm = name.encode("ascii")
    files = struct.pack("<Iii", tid, len(payload), len(nm)) + nm + b"\x00" + payload
    meta = struct.pack("<iQI", 1, class_id, tid)   # not read by the forge layer
    return _cfd(meta) + _cfd(files)


def _record(cid, type_id, body):
    """A record file as ATK unpacks one: a 1-byte FileHeader, the ClassID, the type, the body."""
    return b"\x00" + struct.pack("<QI", cid, type_id) + body


def _selftest_containers(atk, work, check, step):
    A, B, C = 0x0000019300000D01, 0x0000019300000D02, 0x0000019300000D03
    TA, TC = 0xABCD0001, 0xABCD0002
    src = os.path.join(work, "records")
    os.makedirs(src)
    files = {
        "0_-_RecA.SelftestType": _record(A, TA, bytes(range(40))),
        "0_-_RecB_override.SelftestType": _record(B, TA, b"\xEE" * 300),   # beats 1_-_RecB: same ClassID
        "1_-_RecB.SelftestType": _record(B, TA, b"\x11" * 3000),
        "2_-_RecC.OtherType": _record(C, TC, b"xyz12"),
        "notes.xml": b"<not a record/>",                                   # skipped: the GUI's list
    }
    for n, b in files.items():
        with open(os.path.join(src, n), "wb") as f:
            f.write(b)
    old = atk.set_setting("EnableCompression", False)
    try:
        c1 = os.path.join(work, "c1.data")
        r1 = step("repack-data", lambda: repack_data(src, c1, atk=atk))
        if r1:
            check("repack-data: IN SYNC (db_patch --sync), 3 records from 5 files",
                  r1.get("in_sync") and any("3 records" in ln for ln in r1["sync"]), sync=r1["sync"][:3])
            sig = r1["signature"]["list"][-1] if r1["signature"]["blocks"] else {}
            check("repack-data: one SignatureBlock, ATK's name, no user",
                  r1["signature"]["blocks"] == 1 and sig.get("tool") == "AnvilToolkit"
                  and sig.get("user") == "(none)" and sig.get("date_ticks", 0) > 0, signature=sig)
        u1 = os.path.join(work, "records_back")
        ru = step("unpack-data", lambda: unpack_data(c1, u1, atk=atk)) if r1 else None
        if ru:
            back = sorted(os.listdir(u1))
            want = {"0_-_RecA": files["0_-_RecA.SelftestType"],
                    "1_-_RecB_override": files["0_-_RecB_override.SelftestType"],
                    "2_-_RecC": files["2_-_RecC.OtherType"]}
            got = {os.path.splitext(n)[0]: open(os.path.join(u1, n), "rb").read() for n in back}
            check("unpack-data: IN SYNC, the 3 packed records back byte for byte, override kept",
                  ru.get("in_sync") and got == want, files=back)
        c2 = os.path.join(work, "c2.data")
        r2 = step("repack-data again", lambda: repack_data(u1, c2, original=c1, atk=atk)) if ru else None
        if r2:
            cmp_ = r2["compare"]
            check("repack-data again: records identical to the first container",
                  cmp_["identical"] == 3 and cmp_["changed"] == cmp_["added"] == cmp_["removed"] == 0)
            a, b = open(c1, "rb").read(), open(c2, "rb").read()
            k = a.find(_CFD_MAGIC_BYTES, 8)
            check("repack-data again: only the metadata block (the signature) differs",
                  k > 0 and k == b.find(_CFD_MAGIC_BYTES, 8) and a[k:] == b[k:] and a[:k] != b[:k],
                  files_block_at=k)
            u2 = os.path.join(work, "records_edit")
            shutil.copytree(u1, u2)
            with open(os.path.join(u2, "0_-_RecC_edit.OtherType"), "wb") as f:
                f.write(_record(C, TC, b"xyZ12"))
            c3 = os.path.join(work, "c3.data")
            r3 = step("repack-data with an edit", lambda: repack_data(u2, c3, original=c2, atk=atk))
            if r3:
                ch = r3["compare"]["changed_records"]
                check("repack-data with an edit: changed 1, the one byte",
                      r3["compare"]["changed"] == 1 and ch and ch[0]["cid"] == C and ch[0]["bytes"] == 1,
                      changed=ch)
        if ru:
            try:
                unpack_data(c1, u1, atk=atk)
                check("unpack-data: refuses an existing folder", False)
            except Refused:
                check("unpack-data: refuses an existing folder", True)
        if r1:
            try:
                repack_data(src, c1, atk=atk)
                check("repack-data: refuses an existing output without --force", False)
            except Refused:
                check("repack-data: refuses an existing output without --force", True)
        try:
            unpack_data(os.path.join(src, "notes.xml"), os.path.join(work, "nope"), atk=atk)
            check("unpack-data: refuses a file that is not a container", False)
        except Usage:
            check("unpack-data: refuses a file that is not a container", True)
    finally:
        atk.set_setting("EnableCompression", old)


def selftest(atk_dir=None, oodle=None, work=None, keep=False):
    checks = []

    def check(name, ok, **detail):
        checks.append(dict(name=name, ok=bool(ok), **detail))
        return ok

    def step(name, fn):
        """Run one step; a failure becomes a failed check, not an abort."""
        try:
            return fn()
        except Fail as e:
            check(name, False, error=str(e), exit=e.code,
                  **{k: v for k, v in e.extra.items() if k in ("folder_sync", "atk_log", "dropped")})
        except Exception as e:                   # noqa: BLE001
            check(name, False, error=f"{type(e).__name__}: {e}")
        return None

    # The work folder is deleted at the end unless kept, so it must be one this run makes:
    # an existing folder is refused, and so is any path that holds a protected root
    # (`--work H:\SteamLibrary` once passed the guard; second-reader review, 2026-12-03).
    if work:
        work = os.path.abspath(work)
        guard_output(work, atk_dir, tree=True)
        if os.path.exists(work):
            raise Refused(f"{work} exists; the selftest deletes its work folder, so it only "
                          "uses a new one", path=work)
        os.makedirs(work)
    else:
        work = tempfile.mkdtemp(prefix="atk_repack_selftest_")
        guard_output(work, atk_dir, tree=True)
    src = os.path.join(work, "src")
    os.makedirs(src)
    ids = {"A": 0x0000019300000A01, "B": 0x0000019300000B02, "C": 0x0000019300000C03}
    blobs = {
        "0_-_GlobalMetaFile.MetaFile": b"GMF\x00" * 16,
        "1_-_Selftest_A.data": synthetic_data(ids["A"], "TextureMap", "Selftest_A", 200),
        "2_-_Selftest_B.data": synthetic_data(ids["B"], "BuildTable", "Selftest_B", 70000),
        "3_-_Selftest_C.data": synthetic_data(ids["C"], "Cloth", "Selftest_C", 1),
        "4_-_PrefetchingFileInfos.PrefetchInfo": b"PFI\x01" * 10,
    }
    for n, b in blobs.items():
        with open(os.path.join(src, n), "wb") as f:
            f.write(b)

    atk = Atk(atk_dir, oodle, near=None)
    atk_before = dir_state(atk.dir)

    # 1. the guards refuse protected roots before doing anything
    for root in protected_roots(atk_dir):
        probe = os.path.join(root, "atk_repack_selftest_refuse.forge")
        try:
            repack(src, probe, atk_dir=atk_dir, atk=atk)
            check(f"refuses {root}", False)
        except Refused:
            check(f"refuses {root}", not os.path.exists(probe))

    # 2. default repack: ATK's own Serialize, checked by forge_inspect --folder
    f1 = os.path.join(work, "default.forge")
    r1 = step("repack default", lambda: repack(src, f1, atk_dir=atk_dir, atk=atk))
    recs = index_records(f1) if r1 else []
    if r1:
        check("repack default: IN SYNC, 5 entries", r1.get("in_sync") and r1["entries"] == 5)
        check("repack default: IDs 16, A, B, C, 145 in order",
              [r["id"] for r in recs] == [16, ids["A"], ids["B"], ids["C"], 145],
              ids=[r["id"] for r in recs])
        check("repack default: index names",
              [r["name"] for r in recs] == ["GlobalMetaFile", "Selftest_A", "Selftest_B",
                                            "Selftest_C", "PrefetchingFileInfos"])
        check("repack default: UMACHash is ATK's CRC64 of the absolute path",
              all(r["umac"] == atk.crc64(r1["umac_root"] + "\\" + n)
                  for r, n in zip(recs, sorted(blobs))))

    # 3. pinned: given ATK's own run's timestamp and real path, the pinned glue must
    #    give ATK's Serialize output byte for byte (no ties here, so the order is fixed)
    f0 = os.path.join(work, "pinned_as_atk.forge")
    r0 = step("repack pinned as ATK", lambda: repack(src, f0, atk_dir=atk_dir, atk=atk,
                                                     timestamp=r1["timestamp"])) if r1 else None
    if r0:
        check("pinned == ATK Serialize, same timestamp and path", r0["sha256"] == r1["sha256"],
              pinned=r0["sha256"], atk=r1["sha256"])

    # 4. parity: fixed timestamp + virtual root -> identical bytes on every run
    kw = dict(atk_dir=atk_dir, atk=atk, timestamp=1700000000, umac_root=r"X:\virtual\Extracted\t.forge")
    f2, f3 = os.path.join(work, "parity1.forge"), os.path.join(work, "parity2.forge")
    r2 = step("repack parity 1", lambda: repack(src, f2, **kw))
    r3 = step("repack parity 2", lambda: repack(src, f3, **kw))
    if r1 and r2 and r3:
        check("parity: two runs byte-identical", r2["sha256"] == r3["sha256"], sha256=r2["sha256"])
        with open(f1, "rb") as a, open(f2, "rb") as b:
            x, y = a.read(), b.read()
        allowed = set()
        for r in recs:
            allowed.update(range(r["info_at"] + 4, r["info_at"] + 12))
            allowed.update(range(r["info_at"] + 40, r["info_at"] + 44))
        diffs = [i for i in range(min(len(x), len(y))) if x[i] != y[i]]
        check("parity: differs from default only in UMACHash/TimeStamp bytes",
              len(x) == len(y) and diffs and all(i in allowed for i in diffs),
              differing_bytes=len(diffs))

        # 4b. compare: those two are equivalent; a changed data byte is not
        rc = step("compare default vs parity", lambda: compare(f1, f2))
        if rc:
            check("compare: equivalent, identical except run fields, not byte-identical",
                  rc["equivalent"] and rc["identical_except_run_fields"] and not rc["byte_identical"],
                  umac_differs=rc["run_fields"]["umac_differs"])
        rs = step("compare --strict-order", lambda: compare(f1, f2, strict_order=True))
        if rs:
            check("compare --strict-order: same order, equivalent", rs["equivalent"] and rs["order"]["same"])
        bad = os.path.join(work, "tampered.forge")
        shutil.copy(f2, bad)
        rb = next(r for r in index_records(bad) if r["id"] == ids["B"])
        with open(bad, "r+b") as f:
            f.seek(rb["offset"] + rb["length"] // 2)
            one = f.read(1)
            f.seek(-1, 1)
            f.write(bytes([one[0] ^ 0xFF]))
        try:
            compare(bad, f2)
            check("compare: a changed data byte is a difference", False)
        except CheckFailed as e:
            cont = e.extra.get("differences", {}).get("content", [])
            check("compare: a changed data byte is a difference",
                  [c["id"] for c in cont] == [ids["B"]] and not e.extra.get("equivalent"),
                  content=cont)
        except Fail as e:
            check("compare: a changed data byte is a difference", False, error=str(e))

        # a byte no entry accounts for (the reserved space after the index) also counts
        gap = next(((a, z) for a, z in _skeleton(f2, index_records(f2)) if a >= HEADER_BYTES), None)
        if gap:
            bad2 = os.path.join(work, "tampered_gap.forge")
            shutil.copy(f2, bad2)
            with open(bad2, "r+b") as f:
                f.seek((gap[0] + gap[1]) // 2)
                one = f.read(1)
                f.seek(-1, 1)
                f.write(bytes([one[0] ^ 0xFF]))
            try:
                compare(bad2, f2)
                check("compare: a changed byte outside every entry is a difference", False)
            except CheckFailed as e:
                dc = e.extra.get("difference_counts", {})
                check("compare: a changed byte outside every entry is a difference",
                      dc == {"other_bytes": 1}, counts=dc, gap=list(gap))
            except Fail as e:
                check("compare: a changed byte outside every entry is a difference", False,
                      error=str(e))
        else:
            check("compare: a changed byte outside every entry is a difference", False,
                  error="the synthetic forge has no gap past the header")

    # 5. unpack the parity forge: every packed file comes back byte for byte
    u = os.path.join(work, "unpacked")
    ru = step("unpack", lambda: unpack(f2, u, atk_dir=atk_dir, atk=atk)) if r2 else None
    if ru:
        back = sorted(os.listdir(u))
        same = all(open(os.path.join(u, n), "rb").read() == blobs.get(n) for n in back)
        check("unpack: IN SYNC", ru.get("in_sync"))
        check("unpack: same names, same bytes", same and back == sorted(blobs), files=back)
        check("unpack: no Backups beside the forge", not os.path.exists(os.path.join(work, "Backups")))
        try:
            unpack(f2, u, atk_dir=atk_dir, atk=atk)
            check("unpack: refuses an existing folder", False)
        except Refused:
            check("unpack: refuses an existing folder", True)

    # 6. a file ATK does not pack is skipped (and forge_inspect, stricter, would flag it)
    txt = os.path.join(work, "txt")
    shutil.copytree(src, txt)
    with open(os.path.join(txt, "notes.txt"), "wb") as f:
        f.write(b"not packed\n")
    r5 = step("skip: repack", lambda: repack(txt, os.path.join(work, "txt.forge"), atk_dir=atk_dir,
                                             atk=atk, verify=False))
    if r5:
        check("skip: notes.txt skipped, 5 entries",
              r5["skipped_files"] == ["notes.txt"] and r5["entries"] == 5)

    # 7. a duplicate ID that also ties on its number: ATK keeps the first, drops the
    #    second; the byte check then fails and no forge is left behind. Pinned
    #    breaks the tie by name, so it always keeps 1_-_Selftest_A.data.
    dup = os.path.join(work, "dup")
    shutil.copytree(src, dup)
    shutil.copy(os.path.join(src, "1_-_Selftest_A.data"), os.path.join(dup, "1_-_Selftest_A_copy.data"))
    for label, extra in (("atk", {}), ("pinned", {"pin": True})):
        dupf = os.path.join(work, f"dup_{label}.forge")
        try:
            repack(dup, dupf, atk_dir=atk_dir, atk=atk, **extra)
            check(f"duplicate ID ({label}): reported and refused", False)
        except CheckFailed as e:
            d = e.extra.get("dropped", [])
            good = len(d) == 1 and d[0]["id"] == ids["A"] and not os.path.exists(dupf)
            if label == "pinned":
                good = good and d[0]["kept"] == "1_-_Selftest_A.data"
            check(f"duplicate ID ({label}): reported and refused", good,
                  dropped=d, ties=e.extra.get("ties"))
        except Fail as e:
            check(f"duplicate ID ({label}): reported and refused", False, error=str(e))

    # 8. containers: ATK's DataFile, compression off in memory so no Oodle is needed
    _selftest_containers(atk, work, check, step)

    check("ATK folder untouched", dir_state(atk.dir) == atk_before, atk_dir=atk.dir)
    failed = [c["name"] for c in checks if not c["ok"]]
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    return {"work": work, "kept": keep, "checks": checks, "failed": failed, "atk": atk.describe()}


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

COMMANDS = ["unpack", "repack", "compare", "unpack-data", "repack-data"]

# Filled in by main(). _emit reads it, so even an argument error prints the common keys.
_CTX = {"cmd": None, "run_dir": None, "granted": None}
_EMIT_LOCK = threading.Lock()


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        _emit({"error": message, "usage": self.format_usage().strip()}, EXIT_USAGE)


def peak_mb():
    """This process's peak commit and peak working set, in MB (Windows)."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD),
                    ("peak_ws", ctypes.c_size_t), ("ws", ctypes.c_size_t),
                    ("a", ctypes.c_size_t), ("b", ctypes.c_size_t),
                    ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                    ("commit", ctypes.c_size_t), ("peak_commit", ctypes.c_size_t)]
    try:
        k = ctypes.WinDLL("kernel32")
        k.GetCurrentProcess.restype = wintypes.HANDLE
        k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        c = PMC()
        c.cb = ctypes.sizeof(c)
        if not k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb):
            return None
        return {"commit": round(c.peak_commit / 2 ** 20), "working_set": round(c.peak_ws / 2 ** 20)}
    except Exception:                            # noqa: BLE001 - a measurement must not break the JSON
        return None


def _emit(obj, code, from_thread=False):
    """Print the one JSON object of contract v1 and exit with `code`. The first
    caller wins: a --max-seconds timeout and a finishing main thread never both print."""
    if not _EMIT_LOCK.acquire(blocking=not from_thread):
        return
    try:
        ok = code == EXIT_OK
        err = obj.pop("error", None)
        if err:                                  # the contract's `error` is one line
            err = " | ".join(ln.strip() for ln in str(err).splitlines() if ln.strip())
        out = {"tool": TOOL, "cmd": _CTX["cmd"] or "", "contract": CONTRACT, "ok": ok,
               "error": None if ok else (err or f"exit {code}"),
               "pid": None, "run_dir": _CTX["run_dir"], "granted": _CTX["granted"]}
        for k, v in obj.items():
            out.setdefault(k, v)
        out["exit"] = code
        out["peak_mb"] = peak_mb()
        if not ok:
            _say(f"exit {code}: {out['error']}")
        sys.stdout.write(json.dumps(out, indent=2, default=str) + "\n")
        sys.stdout.flush()
        sys.stderr.flush()
    except BaseException:                        # noqa: BLE001 - never hang holding the lock
        try:
            traceback.print_exc(file=sys.stderr)
        except BaseException:                    # noqa: BLE001
            pass
        os._exit(code if code != EXIT_OK else EXIT_INTERNAL)
    if from_thread or ab._state.get("started"):
        os._exit(code)          # skip the CLR's interpreter-exit teardown; nothing is left to flush
    sys.exit(code)


def _on_timeout(seconds):
    left = {k: v for k, v in _IN_FLIGHT.items() if os.path.exists(v)}
    _emit({"error": f"--max-seconds {seconds:g} ran out; the step was abandoned"
                    + (" and left files behind" if left else ""),
           "timed_out": True, "left_behind": left}, EXIT_NEGATIVE, from_thread=True)


def _resolve_out(cmd, source, out, run_dir):
    """The output path. With --run-dir: relative resolves under it, the default is
    named for the input (unpacked\\<forge name>, staging\\<folder name>.forge), and
    anything outside it is a usage error."""
    if run_dir is None:
        if not out:
            raise Usage(f"{cmd} needs --out, or --run-dir (which gives a default --out)")
        return os.path.abspath(out)
    if not out:
        base = os.path.basename(os.path.abspath(source).rstrip("\\/"))
        if cmd in ("unpack", "unpack-data"):
            out = os.path.join("unpacked", base)
        else:
            ext = ".data" if cmd == "repack-data" else ".forge"
            out = os.path.join("staging", base if base.lower().endswith(ext) else base + ext)
    p = os.path.abspath(out if os.path.isabs(out) else os.path.join(run_dir, out))
    if not _inside(p, run_dir) or _norm(p) == _norm(run_dir):
        raise Usage(f"--out {p} is not inside --run-dir {run_dir}")
    return p


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    _CTX["cmd"] = ("selftest" if "--selftest" in argv
                   else next((x for x in argv if x in COMMANDS), None))
    p = _Parser(prog="atk_repack.py",
                description="Headless unpack/repack of a GRB .forge through ATK 1.3.1's own engine, "
                            "and a structural compare of two forges. Harness contract v1.")
    p.add_argument("--selftest", action="store_true", help="round-trip a tiny synthetic forge")
    p.add_argument("--work", help="selftest without --run-dir: work folder (default: a new temp folder)")
    p.add_argument("--keep", action="store_true", help="selftest without --run-dir: keep the work folder")
    p.add_argument("--run-dir", help="every file written goes under this folder, which is created")
    p.add_argument("--granted", help="echoed in the JSON; nothing here needs it")
    p.add_argument("--max-seconds", type=float, default=1800,
                   help="give up after this long: exit 1, JSON says what was left (default 1800; 0 = none)")
    p.add_argument("--atk", help="ATK folder (default: atk_bridge's search, $GRB_ATK)")
    p.add_argument("--oodle", help="oo2core_7_win64.dll or its folder (default: $GRB_OODLE, "
                                   "walk up from the input, a GRB install)")
    p.add_argument("--mem-mb", type=int, default=1536, help="Job Object memory cap (0 = none)")
    p.add_argument("command", nargs="?", choices=COMMANDS)
    p.add_argument("source", nargs="?", help="unpack: the .forge; repack: the unpacked folder; "
                                             "compare: the forge to check")
    p.add_argument("--out", help="unpack: the folder to create; repack: the .forge to write")
    p.add_argument("--force", action="store_true", help="repack: replace an existing --out")
    p.add_argument("--pin", action="store_true",
                   help="repack: the pinned engine (ATK's CreateForgeEntry + Serialize27 with the "
                        "inputs below fed in; files sharing a number ordered by name)")
    p.add_argument("--timestamp", type=int, help="repack, pinned: TimeStamp for every index record")
    p.add_argument("--umac-root", help="repack, pinned: hash paths as if the folder were here "
                                       "(the GUI's is <forge dir>\\Extracted\\<forge name>)")
    p.add_argument("--ties-like", metavar="FORGE",
                   help="repack, pinned: order files that share a number as their IDs sit in FORGE")
    p.add_argument("--no-verify", action="store_true", help="unpack/repack: skip the forge_inspect byte check")
    p.add_argument("--expected", metavar="FORGE", help="compare: the forge it should match")
    p.add_argument("--keep-names", action="store_true",
                   help="unpack-data: give back the record names ATK's unpack loses (an empty name, "
                        "or one with a dot), so a repack keeps them; the GUI does not")
    p.add_argument("--original", metavar="DATA",
                   help="repack-data: the container the folder came from (its metadata is carried "
                        "over, as the GUI does, and the JSON compares the records with it)")
    p.add_argument("--strict-order", action="store_true",
                   help="compare: entries in a different order also make it not equivalent")
    a = p.parse_args(argv)
    _CTX["cmd"] = "selftest" if a.selftest else a.command
    _CTX["granted"] = a.granted

    if not (0 <= a.max_seconds <= threading.TIMEOUT_MAX):   # also false for NaN
        p.error(f"--max-seconds must be 0 (no bound) to {threading.TIMEOUT_MAX:.0f}")
    memory_cap(a.mem_mb)
    if a.max_seconds:
        t = threading.Timer(a.max_seconds, _on_timeout, args=(a.max_seconds,))
        t.daemon = True
        t.start()
    try:
        run_dir = None
        if a.run_dir:
            # Guarded now, created only by the step that writes into it, so a usage
            # error leaves nothing behind.
            run_dir = os.path.abspath(a.run_dir).rstrip("\\/")
            _CTX["run_dir"] = run_dir
            guard_output(run_dir, a.atk)
        if a.selftest:
            if a.command:
                raise Usage("--selftest takes no command")
            work, keep = a.work, a.keep
            if run_dir:
                if a.work:
                    raise Usage("--work and --run-dir: give one")
                work, keep = os.path.join(run_dir, "selftest"), True
                if os.path.exists(work):
                    raise Usage(f"{work} exists; give the selftest a fresh --run-dir")
            res = selftest(a.atk, a.oodle, work, keep)
            n = len(res["failed"])
            if n:
                res["error"] = (f"{n} of {len(res['checks'])} checks failed: "
                                + "; ".join(res["failed"][:5]))
            _emit(res, EXIT_NEGATIVE if n else EXIT_OK)
        if not a.command or not a.source:
            raise Usage("need: unpack <forge> | repack <folder> | compare <forge> --expected <forge> "
                        "| unpack-data <container> | repack-data <folder> | --selftest")
        repack_only = [f for f, v in (("--pin", a.pin), ("--timestamp", a.timestamp is not None),
                                      ("--umac-root", a.umac_root), ("--ties-like", a.ties_like)) if v]
        if a.command != "repack" and repack_only:
            raise Usage(", ".join(repack_only) + ": repack options only")
        if a.force and a.command not in ("repack", "repack-data"):
            raise Usage("--force: repack and repack-data only")
        if a.original and a.command != "repack-data":
            raise Usage("--original: repack-data only")
        if a.keep_names and a.command != "unpack-data":
            raise Usage("--keep-names: unpack-data only")
        if a.command == "compare":
            if not a.expected:
                raise Usage("compare needs --expected FORGE")
            if a.out or a.no_verify:
                raise Usage("compare writes nothing: no --out, no --no-verify")
            res = compare(a.source, a.expected, strict_order=a.strict_order)
        else:
            if a.expected or a.strict_order:
                raise Usage("--expected and --strict-order are compare options")
            out = _resolve_out(a.command, a.source, a.out, run_dir)
            if a.command == "unpack":
                res = unpack(a.source, out, a.atk, a.oodle, verify=not a.no_verify)
            elif a.command == "unpack-data":
                res = unpack_data(a.source, out, a.atk, a.oodle, verify=not a.no_verify,
                                  keep_names=a.keep_names)
            elif a.command == "repack-data":
                res = repack_data(a.source, out, original=a.original, atk_dir=a.atk, oodle=a.oodle,
                                  force=a.force, verify=not a.no_verify)
            else:
                res = repack(a.source, out, a.atk, a.oodle, force=a.force, pin=a.pin,
                             timestamp=a.timestamp, umac_root=a.umac_root, ties_like=a.ties_like,
                             verify=not a.no_verify)
        _emit(res, EXIT_OK)
    except Fail as e:
        if e.code == EXIT_INTERNAL:
            traceback.print_exc(file=sys.stderr)
        _emit(dict(e.extra, error=str(e)), e.code)
    except MemoryError:
        traceback.print_exc(file=sys.stderr)
        _emit({"error": f"memory cap of {a.mem_mb} MB reached"}, EXIT_INTERNAL)
    except Exception as e:                       # noqa: BLE001 - the contract is JSON, always
        traceback.print_exc(file=sys.stderr)
        _emit({"error": f"unexpected {type(e).__name__}: {str(e)[:400]}"}, EXIT_INTERNAL)


if __name__ == "__main__":
    main()
