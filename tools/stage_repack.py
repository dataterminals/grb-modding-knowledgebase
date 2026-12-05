#!/usr/bin/env python3
r"""
stage_repack.py - build the GRB test harness's pre-repacked forges, one folder per test step,
from vanilla forge COPIES and each step's staged drop-in files, through ATK's own engine.

    python stage_repack.py run  SPEC [--step NAME ...] [--lane DIR] [--force] [--work DIR] [--keep-work]
    python stage_repack.py plan SPEC [--step NAME ...] [--lane DIR] [--force] [--work DIR]
                                     [--no-forge-hash]
    python stage_repack.py --selftest [--work DIR] [--keep-work]
  every command: [--atk DIR] [--oodle DLL] [--max-seconds N] [--mem-mb N] [--granted TEXT]

An unattended harness run should only COPY forges into the game. This tool makes them ahead of
time, for every step of a lane, in one folder per step:

    <lane>\<step>_repacked\<forge>            each repacked forge the step touches
    <lane>\<step>_repacked\<label>\...        schema 2: per forge, the files a put-in copies into
                                              the install's unpack folder to keep it in step (the
                                              forge drop-ins under their target names, and a
                                              repacked container)
    <lane>\<step>_repacked\<container>        schema 1, container steps: the repacked container
    <lane>\<step>_repacked\stage.json         the step's full result: checks, hashes, entry IDs
    <lane>\<step>_repacked\SHA256SUMS.txt     sha256sum format, every other file of the folder,
                                              paths relative with '/', e.g. DataPC_patch_01/1_-_X.data

Nothing here reads or writes the forge format itself. Every unpack, repack and check is
tools/atk_repack.py, imported as a module (one ATK load per run): `unpack`, `repack` with
`pin=True`, `compare`, and for container steps `unpack_data`, `repack_data`, `db_compare`.

THE SPEC (JSON, one per lane, tools/harness/<lane>.stage.json). Two schemas.

"stage_repack/1", one forge:

    {"schema": "stage_repack/1",
     "about": "...", "machine": "SylDesk",                      free text, optional
     "lane": "D:\\GRB_Backups\\2026-11-30_lane4-omniscience",    absolute; other paths may be
                                                                 relative to it
     "vanilla": {"path": "...\\DataPC_patch_01.forge", "sha256": "754F...",
                 "forge": "DataPC_patch_01.forge"},             forge = the output's file name
     "umac_root": "H:\\...\\Ghost Recon Breakpoint\\Extracted\\DataPC_patch_01.forge",
     "timestamp": 1796342400,                                   pinned TimeStamp (uint32)
     "container": {"name": "1_-_DBContainerEntry_0X104634F921.data", "sha256": "D0C9...",
                   "keep_names": false},
     "steps": [
      {"name": "omniscience",
       "drop_ins": [{"source": "edit\\1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig",
                     "sha256": "2585...", "into": "container"}],
       "expect_container": {"changed": ["SC_TGT_Rifleman_Marks1"], "added": [], "removed": []}}]}

"stage_repack/2", any number of forges built into one step folder:

    {"schema": "stage_repack/2", "lane": "D:\\GRB_Backups\\2026-11-30_lane2a",
     "forges": [
      {"label": "DataPC_patch_01",                              a folder name in the output
       "vanilla": {"path": "live_backup\\DataPC_patch_01.forge", "sha256": "754F...",
                   "forge": "DataPC_patch_01.forge"},
       "umac_root": "H:\\...\\Extracted\\DataPC_patch_01.forge", "timestamp": 1796342400,
       "ties_like": "S1_repacked\\DataPC_patch_01.forge",      optional, with its hash
       "ties_like_sha256": "69B4...",
       "container": null}, ...],
     "steps": [
      {"name": "S1", "timestamps": {"DataPC_patch_01": 1796315183},   optional, per forge
       "copy_unpack_files": true,                                     optional, default true
       "drop_ins": [{"forge": "DataPC_patch_01", "source": "S1_gravity\\DataPC_patch_01\\1_-_Cloth_FTP_Kilt.data",
                     "sha256": "fbd9...", "into": "forge"}, ...],
       "expect_container": {"<label>": {"changed": [...], "added": [], "removed": []}}}]}

  - `container` (or null) names a container .data in the forge's unpack folder that steps may
    edit; its sha256 may be null; `keep_names` is passed to unpack_data. `umac_root`,
    `timestamp` and `ties_like` feed atk_repack's pinned engine, so the same inputs give the same
    forge bytes on every run. umac_root is only hashed, never touched; the GUI's is
    `<forge's folder>\Extracted\<forge file name>`, and its last part must be the forge's name.
    `ties_like` (schema 2) orders files that share a number as their IDs sit in that forge, for
    the baseline and every step; its sha256 is required.
  - A drop-in: `source`; `sha256` (null = not made yet); `into`: "forge" or "container";
    schema 2: `forge`, the label of the forge it goes into; optional `target`, the file name it
    gets (default: the source's); or instead `target_glob`, a pattern that must match exactly
    one file already in the destination folder (case-insensitive), e.g.
    "*_-_PrefetchingFileInfos.PrefetchInfo" for the unpack's own PrefetchInfo, whatever its
    number; `replace`: true to overwrite that existing file (required with target_glob; without
    it an existing file is never overwritten); `about`.
  - `expect_container` (required exactly when a step has container drop-ins; in schema 2 keyed
    by the label of each forge whose container the step edits): record names, or ClassIDs as
    "0x...", that the container repack must change, add and remove. Nothing else may change.
  - Schema 2 steps: `timestamps` overrides a forge's timestamp for that step (the baseline keeps
    the forge's; compare ignores TimeStamp). `copy_unpack_files` (default true) copies each forge
    drop-in into `<step>_repacked\<label>\` under its target name, or under its `copy_as` when
    the put-in's unpack folder names that file differently from a fresh ATK unpack (a modded
    forge's PrefetchInfo sits at another position). A step's output holds only the forges its
    drop-ins touch.
  - Unknown keys are a usage error. Relative paths resolve against the spec's `lane`.

`--lane DIR` (run, plan) writes the outputs under DIR instead of the spec's lane, which it creates
if needed: a dry run into scratch. Relative sources, vanilla paths and ties_like still resolve
against the SPEC's lane, so a dry run reads the real staged inputs.

WHAT `run` DOES:
  1. Pre-flight, no writes. The spec is valid. Every output is under <lane>\<step>_repacked and
     passes atk_repack.guard_output (so not in a GRB install or an ATK folder, not a UNC, device
     or stream spelling). --work does not exist yet and is neither inside the lane nor holding
     it. No vanilla forge is in a protected root. Each selected step's drop-ins exist and hash as
     the spec says. No output exists, nor a stale `.partial` or `.replaced` beside it, unless
     --force. Every forge a ready step touches: its vanilla copy and its ties_like exist and hash
     as the spec says.
     A drop-in that is not there yet, or has a null sha256, makes THAT step refused; the other
     steps still run. Anything else that fails here refuses the whole run.
  2. Per forge a ready step touches, once: an unpack of the vanilla copy into
     <work>\<label>\unpacked\<forge> (IN SYNC checked inside); if a selected step edits its
     container, one unpack_data of it; and a BASELINE, a pinned repack of the untouched unpack
     (the forge's timestamp, umac_root and ties_like) into <work>\<label>\baseline\<forge>.
  3. Each step, one at a time, and in it each forge it touches:
     - copy the unpack folder to <work>\steps\<step>\<label>\<forge> (hard links where the
       volume allows, else copies; a file that gets replaced is unlinked first, so the shared
       unpack never changes, and that is checked after every step);
     - put the drop-ins in. A step is refused here when a target would overwrite a file without
       `replace`, `replace` finds nothing to replace, a target_glob matches no file or several,
       a forge drop-in carries an entry ID the vanilla forge already has (ATK keeps one file per
       ID and drops the other: replace that file instead), or a replacing file's ID differs from
       the ID of the file it replaces;
     - container steps: copy the container's folder too, put its drop-ins in,
       repack_data(..., original=<the vanilla container>), check it verified and its record
       change against `expect_container`, check the new container keeps the vanilla container's
       forge ID, and put it into the step's forge folder under the container's name;
     - repack the forge, pinned (the step's timestamp for it, else the forge's), into
       <lane>\<step>_repacked.partial\<forge>, and check:
         a. atk_repack's IN SYNC;
         b. compare(step forge, baseline): the entry-level differences (missing, extra, content,
            name, type, index_fields, duplicate_ids) involve exactly the IDs of the files that
            went in (atk.forge_entry_id of each, a PrefetchInfo is 145), each of them differs,
            and the entry count is the baseline's plus the new ones. Skeleton differences (size,
            layout, header_bytes, other_bytes) and order moves are expected when entries
            change: reported, never failed on;
         c. container steps: db_compare(new container, step forge) -> changed 0, added 0,
            removed 0 (the edit is in the forge);
     - schema 2: copy the unpack files into <label>\ (each checked against its hash);
     - write stage.json, then SHA256SUMS.txt, then rename the `.partial` folder onto
       <step>_repacked. With --force an existing <step>_repacked is renamed to `.replaced`,
       removed only once the new folder is in place, and put back if that rename fails.
     A failed check removes the `.partial` folder; the next step still runs.
  4. The work folder (default: a new temp folder) is deleted at the end unless --keep-work. On
     SylDesk the Store Python redirects new files under %LOCALAPPDATA%, so a kept temp folder may
     be invisible to other programs: give --work on a data drive to look at one afterwards. For
     a big forge, a --work on the lane's drive also keeps the unpack and baseline off C:.

`plan` is step 1 alone: no ATK, no writes. It hashes the drop-ins and, unless --no-forge-hash,
the vanilla copies and ties_like forges, and says what `run` would do. A target_glob, an
overwrite and an ID clash can only be checked against the unpack, so `plan` cannot see them.

OUTPUT: the harness contract v1 (meta/test-harness.md, section 10.1). stdout carries one JSON
object, printed last, also on failure; progress goes to stderr. Common keys: tool
("stage_repack"), cmd, contract (1), ok, error, pid (always null), run_dir (`run`: the lane
folder written, the --lane one if given; else null), granted (echoed; nothing here writes the
install). Plus `exit` and `peak_mb`. `run` adds spec, lane, spec_lane, forges, work, unpacks,
container_unpacks, baselines (each by label), steps (each: name, status built | refused |
failed, error, out_dir, files, drop_ins, forges {label: forge, timestamp, ties_like, work_copy,
container, forge_repack, vs_baseline, db_check}, checks), summary, atk. In schema 2 the check
names start with the forge's label. Exit codes:
    0  every selected step built (run) or ready (plan), every check passed
    1  ran, and the result is negative: a step failed a check, some steps were built or ready
       while others were refused, an unpack or baseline was not IN SYNC, or --max-seconds ran out
       (the JSON's `left_behind` names what is on disk)
    2  usage error, nothing done: bad arguments, a bad spec, an unknown --step, a missing lane
       folder, vanilla forge or ties_like, one that is not a .forge
    4  internal error: ATK failed, no ATK / pythonnet / .NET 9, atk_repack.py lacks the
       container functions a container step needs; the traceback goes to stderr
    5  refused by a guard, nothing done in the lane: an output or --work in a GRB install or an
       ATK folder or spelled as a UNC, device or stream path; a step name that would put its
       output outside the lane; a --work that exists or sits in the lane; a vanilla in a
       protected root; a vanilla, ties_like, container or drop-in hash mismatch; an existing
       output without --force; or every selected step refused

REQUIREMENTS: atk_repack.py's (pythonnet, .NET 9, ATK 1.3.1, Oodle for real game data).
Memory: a Windows Job Object caps this process at --mem-mb (default 1536, the contract's
1.5 GB). One heavy job at a time: run it alone.
"""
import argparse
import fnmatch
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import threading
import time
import traceback
import zlib
from datetime import datetime, timezone

_TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import atk_repack as ar            # noqa: E402  the engine, the guards, the exceptions
import db_patch                    # noqa: E402  ATK's container skip list (IGNORED)

TOOL = "stage_repack"
CONTRACT = ar.CONTRACT
EXIT_OK, EXIT_NEGATIVE, EXIT_USAGE, EXIT_INTERNAL, EXIT_REFUSED = (
    ar.EXIT_OK, ar.EXIT_NEGATIVE, ar.EXIT_USAGE, ar.EXIT_INTERNAL, ar.EXIT_REFUSED)
Fail, Usage, Refused, CheckFailed = ar.Fail, ar.Usage, ar.Refused, ar.CheckFailed

SCHEMA1, SCHEMA2 = "stage_repack/1", "stage_repack/2"
DB_FUNCS = ("unpack_data", "repack_data", "db_compare")
ENTRY_KINDS = ("missing", "extra", "content", "name", "type", "index_fields", "duplicate_ids")
SUFFIXES = ("_repacked", "_repacked.partial", "_repacked.replaced")
RESERVED = {"stage.json", "sha256sums.txt"}
_HEX64 = re.compile(r"[0-9A-Fa-f]{64}")
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.\-]*")       # step names and forge labels

SPEC1_KEYS = {"schema", "about", "machine", "lane", "vanilla", "umac_root", "timestamp",
              "container", "steps"}
SPEC2_KEYS = {"schema", "about", "machine", "lane", "forges", "steps"}
FORGE2_KEYS = {"label", "about", "vanilla", "umac_root", "timestamp", "ties_like",
               "ties_like_sha256", "container"}
VANILLA_KEYS = {"path", "sha256", "forge", "about"}
CONTAINER_KEYS = {"name", "sha256", "about", "keep_names"}
STEP1_KEYS = {"name", "about", "drop_ins", "expect_container"}
STEP2_KEYS = STEP1_KEYS | {"timestamps", "copy_unpack_files"}
DROP1_KEYS = {"source", "sha256", "into", "target", "target_glob", "replace", "about"}
DROP2_KEYS = DROP1_KEYS | {"forge", "copy_as"}
EXPECT_KEYS = {"changed", "added", "removed"}


class StepRefused(Refused):
    """One step cannot be built as specified; the other steps go on."""


def _say(msg):
    sys.stderr.write(f"[stage_repack] {msg}\n")
    sys.stderr.flush()


# What a --max-seconds timeout reports as left behind (atk_repack keeps its own list too).
_IN_FLIGHT = {}


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def _lp(p):
    """A path for file calls: DB record names run past MAX_PATH (db_patch._long)."""
    p = os.path.abspath(p)
    return "\\\\?\\" + p if os.name == "nt" and not p.startswith("\\\\") else p


def _sha(p):
    return ar.sha256(_lp(p))


def _same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _snapshot(folder):
    """relative name -> (size, mtime_ns), read through each file (not the directory entry, which
    NTFS updates lazily for hard links)."""
    out = {}

    def walk(d, rel):
        for e in os.scandir(_lp(d)):
            p, r = os.path.join(d, e.name), (rel + "\\" + e.name if rel else e.name)
            if e.is_dir(follow_symlinks=False):
                walk(p, r)
            else:
                st = os.stat(_lp(p))
                out[r] = (st.st_size, st.st_mtime_ns)
    walk(folder, "")
    return out


def _link_tree(src, dst):
    """Copy a folder as hard links where the volume allows, else as copies. -> (linked, copied).
    Safe only because nothing writes a file in place: a replaced file is unlinked first."""
    os.makedirs(_lp(dst))
    linked = copied = 0
    for e in os.scandir(_lp(src)):
        s, d = os.path.join(src, e.name), os.path.join(dst, e.name)
        if e.is_dir(follow_symlinks=False):
            n, c = _link_tree(s, d)
            linked, copied = linked + n, copied + c
            continue
        try:
            os.link(_lp(s), _lp(d))
            linked += 1
        except OSError:
            shutil.copy2(_lp(s), _lp(d))
            copied += 1
    return linked, copied


def _rmtree(p):
    if os.path.lexists(_lp(p)):
        shutil.rmtree(_lp(p), ignore_errors=True)


def _write_json(path, obj):
    with open(_lp(path), "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1, default=str)
        f.write("\n")


def _count(v):
    if isinstance(v, (list, tuple, set, dict)):
        return len(v)
    return int(v) if v is not None else None


def _hex(i):
    return f"0x{i:X}"


def _entry_name(fname):
    """The index name ATK gives a file: the text after the first '_-_', without the extension."""
    return os.path.splitext(fname.split("_-_", 1)[-1])[0]


def _db_ready():
    return all(callable(getattr(ar, f, None)) for f in DB_FUNCS)


def _db(fn, *a, **k):
    """Call a container function. db_patch reports an unreadable container with SystemExit;
    atk_repack's db_sync/db_compare convert it now, and this stays as a second net so a
    SystemExit is a failed check, never an exit without the JSON."""
    try:
        return fn(*a, **k)
    except SystemExit as e:
        raise CheckFailed(f"{getattr(fn, '__name__', 'db_patch')}: {str(e).strip(' !')}")


def _is_forge(p):
    with open(p, "rb") as f:
        return f.read(8) == b"scimitar"


# --------------------------------------------------------------------------
# the spec: read and normalised, no file system access beyond the spec itself.
# Both schemas become one model: forges [{label, forge, vanilla, umac_root, timestamp,
# ties_like, container}] and steps whose drop-ins each name a forge label.
# --------------------------------------------------------------------------

def _keys(obj, allowed, where, required=()):
    if not isinstance(obj, dict):
        raise Usage(f"spec: {where} must be a JSON object")
    extra = sorted(set(obj) - allowed)
    if extra:
        raise Usage(f"spec: {where} has unknown key(s) {extra}; allowed: {sorted(allowed)}")
    missing = [k for k in required if k not in obj]
    if missing:
        raise Usage(f"spec: {where} needs {missing}")


def _plain_name(s, where):
    if not isinstance(s, str) or not s or s != s.strip() or any(c in s for c in "\\/:"):
        raise Usage(f"spec: {where} must be a plain file name, got {s!r}")
    if s in (".", "..") or s != s.rstrip(" ."):
        raise Usage(f"spec: {where} must not end in a dot or a space: {s!r}")
    return s


def _hash_field(v, where, nullable=True):
    if v is None and nullable:
        return None
    if not isinstance(v, str) or not _HEX64.fullmatch(v):
        raise Usage(f"spec: {where} must be 64 hex digits" + (" or null" if nullable else ""))
    return v.upper()


def _path_field(v, lane, where):
    if not isinstance(v, str) or not v.strip():
        raise Usage(f"spec: {where} must be a path")
    v = v.replace("/", "\\") if os.name == "nt" else v
    return os.path.abspath(v if os.path.isabs(v) else os.path.join(lane, v))


def _lane_field(v, where):
    if not isinstance(v, str) or not v.strip():
        raise Usage(f"{where} must be a path")
    v = v.replace("/", "\\") if os.name == "nt" else v
    if not os.path.isabs(v) or (os.name == "nt" and not os.path.splitdrive(v)[0]):
        raise Usage(f"{where} must be an absolute path with a drive letter: {v!r}")
    return os.path.abspath(v).rstrip("\\/")


def _ts_field(v, where):
    if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v < 2 ** 32:
        raise Usage(f"spec: {where} must be an integer that fits a uint32")
    return v


def _parse_forge(f, where, spec_lane, label=None):
    """One forge: the /1 top level, or a /2 `forges` entry (where = 'forges[i].')."""
    van = f["vanilla"]
    _keys(van, VANILLA_KEYS, f"{where}vanilla", ("path", "sha256", "forge"))
    forge = _plain_name(van["forge"], f"{where}vanilla.forge")
    if not forge.lower().endswith(".forge"):
        raise Usage(f"spec: {where}vanilla.forge must name a .forge: {forge!r}")
    umac = f["umac_root"]
    if not isinstance(umac, str) or not os.path.isabs(umac.replace("/", "\\")):
        raise Usage(f"spec: {where}umac_root must be an absolute path (the GUI's "
                    "<forge's folder>\\Extracted\\<forge file name>)")
    umac = umac.replace("/", "\\").rstrip("\\")
    if os.path.basename(umac).lower() != forge.lower():
        raise Usage(f"spec: {where}umac_root must end in the forge's name {forge!r}, as the GUI's "
                    f"Extracted\\<forge file name> does: {umac!r}")
    cont = f.get("container")
    if cont is not None:
        _keys(cont, CONTAINER_KEYS, f"{where}container", ("name",))
        cname = _plain_name(cont["name"], f"{where}container.name")
        if not cname.lower().endswith(".data"):
            raise Usage(f"spec: {where}container.name must name a .data: {cname!r}")
        kn = cont.get("keep_names", False)
        if not isinstance(kn, bool):
            raise Usage(f"spec: {where}container.keep_names must be true or false")
        cont = {"name": cname, "entry": _entry_name(cname),
                "sha256": _hash_field(cont.get("sha256"), f"{where}container.sha256"),
                "keep_names": kn}
    ties = None
    if f.get("ties_like") is not None:
        ties = {"path": _path_field(f["ties_like"], spec_lane, f"{where}ties_like"),
                "sha256": _hash_field(f.get("ties_like_sha256"), f"{where}ties_like_sha256",
                                      nullable=False)}
    elif f.get("ties_like_sha256") is not None:
        raise Usage(f"spec: {where}ties_like_sha256 without ties_like")
    return {"label": label or os.path.splitext(forge)[0], "forge": forge,
            "vanilla": {"path": _path_field(van["path"], spec_lane, f"{where}vanilla.path"),
                        "sha256": _hash_field(van["sha256"], f"{where}vanilla.sha256", nullable=False)},
            "umac_root": umac, "timestamp": _ts_field(f["timestamp"], f"{where}timestamp"),
            "ties_like": ties, "container": cont}


def _parse_expect(exp, where):
    _keys(exp, EXPECT_KEYS, where)
    for k in EXPECT_KEYS:
        v = exp.get(k, [])
        if not isinstance(v, list) or not all(isinstance(x, str) and x for x in v):
            raise Usage(f"spec: {where}.{k} must be a list of names")
    return {k: list(exp.get(k, [])) for k in ("changed", "added", "removed")}


def load_spec(path, lane=None):
    """The spec, normalised. `lane` (--lane) moves the outputs; sources stay with the spec's lane."""
    path = os.path.abspath(path)
    try:
        with open(path, "rb") as f:
            raw = f.read()
        spec = json.loads(raw.decode("utf-8-sig"))
    except FileNotFoundError:
        raise Usage(f"no such spec: {path}")
    except (OSError, UnicodeDecodeError, ValueError) as e:
        raise Usage(f"cannot read {path} as a JSON spec: {e}")
    if not isinstance(spec, dict):
        raise Usage("spec: must be a JSON object")
    schema = spec.get("schema", SCHEMA1)
    if schema not in (SCHEMA1, SCHEMA2):
        raise Usage(f"spec: schema is {schema!r}; this tool reads {SCHEMA1!r} and {SCHEMA2!r}")
    v2 = schema == SCHEMA2
    _keys(spec, SPEC2_KEYS if v2 else SPEC1_KEYS, "the spec",
          ("lane", "forges", "steps") if v2 else ("lane", "vanilla", "umac_root", "timestamp", "steps"))
    spec_lane = _lane_field(spec["lane"], "spec: lane")
    out_lane = _lane_field(lane, "--lane") if lane else spec_lane

    if v2:
        fl = spec["forges"]
        if not isinstance(fl, list) or not fl:
            raise Usage("spec: forges must be a non-empty list")
        forges = []
        for i, f in enumerate(fl):
            w = f"forges[{i}]"
            _keys(f, FORGE2_KEYS, w, ("label", "vanilla", "umac_root", "timestamp"))
            lab = f["label"]
            if not isinstance(lab, str) or not _NAME.fullmatch(lab) or lab.endswith("."):
                raise Usage(f"spec: {w}.label {lab!r}: letters, digits, '_', '-' and '.' only")
            forges.append(_parse_forge(f, w + ".", spec_lane, lab))
    else:
        forges = [_parse_forge(spec, "", spec_lane)]
    labels = [f["label"].lower() for f in forges]
    names = [f["forge"].lower() for f in forges]
    if len(set(labels)) != len(labels) or len(set(names)) != len(names):
        raise Usage("spec: forge labels and forge file names must each be unique")
    clash = (set(labels) & set(names)) | ((set(labels) | set(names)) & RESERVED)
    if clash:
        raise Usage(f"spec: {sorted(clash)} would name two things in a step folder")
    by_label = {f["label"]: f for f in forges}

    steps = spec["steps"]
    if not isinstance(steps, list) or not steps:
        raise Usage("spec: steps must be a non-empty list")
    out_steps, seen = [], set()
    for i, st in enumerate(steps):
        where = f"steps[{i}]"
        _keys(st, STEP2_KEYS if v2 else STEP1_KEYS, where, ("name", "drop_ins"))
        name = st["name"]
        if not isinstance(name, str) or not name:
            raise Usage(f"spec: {where}.name must be a string")
        outs = {s: os.path.normpath(os.path.join(out_lane, name + s)) for s in SUFFIXES}
        for o in outs.values():
            if not _same(os.path.dirname(o), out_lane) or not ar._inside(o, out_lane):
                raise Refused(f"refusing step {name!r}: its output {o} would not be a folder "
                              f"directly in the lane {out_lane}; outputs go only under "
                              "<lane>\\<step>_repacked", path=o)
        if not _NAME.fullmatch(name) or name.endswith("."):
            raise Usage(f"spec: {where}.name {name!r}: letters, digits, '_', '-' and '.' only")
        if name.lower() in seen:
            raise Usage(f"spec: two steps are named {name!r}")
        seen.add(name.lower())

        drops = st["drop_ins"]
        if not isinstance(drops, list) or not drops:
            raise Usage(f"spec: {where}.drop_ins must be a non-empty list")
        norm, literal = [], set()
        for j, d in enumerate(drops):
            dw = f"{where}.drop_ins[{j}]"
            _keys(d, DROP2_KEYS if v2 else DROP1_KEYS, dw,
                  ("source", "sha256", "into") + (("forge",) if v2 else ()))
            label = d["forge"] if v2 else forges[0]["label"]
            if label not in by_label:
                raise Usage(f"spec: {dw}.forge {label!r} is not one of the spec's forge labels "
                            f"{list(by_label)}")
            fo = by_label[label]
            into = d["into"]
            if into not in ("forge", "container"):
                raise Usage(f"spec: {dw}.into must be \"forge\" or \"container\"")
            if into == "container" and fo["container"] is None:
                raise Usage(f"spec: {dw} goes into the container of {label}, and the spec names none")
            src = _path_field(d["source"], spec_lane, f"{dw}.source")
            replace = d.get("replace", False)
            if not isinstance(replace, bool):
                raise Usage(f"spec: {dw}.replace must be true or false")
            if "target" in d and "target_glob" in d:
                raise Usage(f"spec: {dw}: give target or target_glob, not both")
            glob = d.get("target_glob")
            target = None
            if glob is not None:
                _plain_name(glob, f"{dw}.target_glob")
                if not replace:
                    raise Usage(f"spec: {dw}: target_glob names a file that is already there, "
                                "so it needs \"replace\": true")
            else:
                target = _plain_name(d.get("target") or os.path.basename(src), f"{dw}.target")
                ext = os.path.splitext(target)[1].lower()
                if into == "forge" and ext not in ar.PACKED_EXTS:
                    raise Usage(f"spec: {dw}: ATK's forge repack skips {ext or 'no extension'} "
                                f"files, so {target} would never reach the forge")
                if into == "container" and ext in db_patch.IGNORED:
                    raise Usage(f"spec: {dw}: ATK's container repack skips {ext} files")
                key = (label, into, target.lower())
                if key in literal:
                    raise Usage(f"spec: {where} puts two files at {label}\\{into}\\{target}")
                literal.add(key)
            copy_as = d.get("copy_as")
            if copy_as is not None:
                copy_as = _plain_name(copy_as, f"{dw}.copy_as")
            norm.append({"forge": label, "source": src,
                         "sha256": _hash_field(d["sha256"], f"{dw}.sha256"),
                         "into": into, "target": target, "target_glob": glob,
                         "replace": replace, "copy_as": copy_as, "about": d.get("about")})
        used = [f["label"] for f in forges if any(d["forge"] == f["label"] for d in norm)]
        conts = [lb for lb in used if any(d["forge"] == lb and d["into"] == "container" for d in norm)]
        for lb in conts:
            cn = by_label[lb]["container"]["name"].lower()
            if any(d["forge"] == lb and d["into"] == "forge" and (d["target"] or "").lower() == cn
                   for d in norm):
                raise Usage(f"spec: {where} both replaces the container of {lb} and edits it")
        exp = st.get("expect_container")
        if v2:
            if exp is None:
                expect = {}
            else:
                if not isinstance(exp, dict):
                    raise Usage(f"spec: {where}.expect_container must be an object keyed by label")
                expect = {lb: _parse_expect(v, f"{where}.expect_container.{lb}")
                          for lb, v in exp.items()}
            if set(expect) != set(conts):
                raise Usage(f"spec: {where}.expect_container must have exactly the labels whose "
                            f"container the step edits: {conts}, got {sorted(expect)}")
        else:
            if conts and exp is None:
                raise Usage(f"spec: {where} edits the container, so it needs expect_container")
            if not conts and exp is not None:
                raise Usage(f"spec: {where} has expect_container but no container drop-in")
            expect = {conts[0]: _parse_expect(exp, f"{where}.expect_container")} if conts else {}
        tss = st.get("timestamps", {}) if v2 else {}
        if not isinstance(tss, dict):
            raise Usage(f"spec: {where}.timestamps must be an object keyed by label")
        for lb, v in tss.items():
            if lb not in used:
                raise Usage(f"spec: {where}.timestamps.{lb}: the step puts nothing into that forge")
            _ts_field(v, f"{where}.timestamps.{lb}")
        cuf = st.get("copy_unpack_files", True) if v2 else False
        if not isinstance(cuf, bool):
            raise Usage(f"spec: {where}.copy_unpack_files must be true or false")
        out_steps.append({"name": name, "about": st.get("about"), "drop_ins": norm,
                          "forges": used, "containers": conts, "expect_container": expect,
                          "timestamps": dict(tss), "copy_unpack_files": cuf,
                          "out": outs["_repacked"], "partial": outs["_repacked.partial"],
                          "replaced": outs["_repacked.replaced"]})
    return {"path": path, "sha256": ar.sha256(path), "schema": schema, "about": spec.get("about"),
            "machine": spec.get("machine"), "lane": out_lane, "spec_lane": spec_lane,
            "lane_override": bool(lane), "forges": forges, "steps": out_steps}


def select_steps(spec, names):
    if not names:
        return list(spec["steps"])
    by = {s["name"]: s for s in spec["steps"]}
    unknown = [n for n in names if n not in by]
    if unknown:
        raise Usage(f"--step: no step named {unknown} in the spec; it has {list(by)}")
    want = set(names)
    return [s for s in spec["steps"] if s["name"] in want]


def _rel_dir(spec, label):
    """Where a forge's unpack-folder files go in a step folder: the top (/1) or <label>\\ (/2)."""
    return "" if spec["schema"] == SCHEMA1 else label


def _head(spec):
    return {"spec": {"path": spec["path"], "sha256": spec["sha256"], "schema": spec["schema"]},
            "lane": spec["lane"], "spec_lane": spec["spec_lane"],
            "forges": [dict(f) for f in spec["forges"]]}


# --------------------------------------------------------------------------
# pre-flight: no writes, no ATK
# --------------------------------------------------------------------------

def preflight(spec, selected, force=False, work=None, atk_dir=None, hash_forges=True):
    lane = spec["lane"]
    # Guards first: a path in a protected root is refused before anything is read.
    ar.guard_output(lane, atk_dir)
    for s in selected:
        for k in ("out", "partial", "replaced"):
            ar.guard_output(s[k], atk_dir, tree=True)       # each may be deleted (--force, failure)
    if work:
        work = os.path.abspath(work)
        ar.guard_output(work, atk_dir, tree=True)
        if os.path.lexists(work):
            raise Refused(f"--work {work} exists; the run deletes its work folder, so it only "
                          "uses a new one", path=work)
        if ar._inside(work, lane) or ar._inside(lane, work):
            raise Refused(f"--work {work} must not be inside the lane {lane} (only "
                          "<step>_repacked goes there), nor hold it", path=work)
    for f in spec["forges"]:
        for root in ar.protected_roots(atk_dir):
            if ar._inside(f["vanilla"]["path"], root):
                raise Refused(f"the vanilla forge {f['vanilla']['path']} is inside {root}; this "
                              "tool works only from a copy outside the install",
                              path=f["vanilla"]["path"], protected=root)
    if not os.path.isdir(lane) and (not spec["lane_override"] or os.path.lexists(lane)):
        raise Usage(f"no such lane folder: {lane}")       # a --lane that is missing is made later
    outputs = [s[k] for s in selected for k in ("out", "partial", "replaced")]
    inputs = ([f["vanilla"]["path"] for f in spec["forges"]]
              + [f["ties_like"]["path"] for f in spec["forges"] if f["ties_like"]]
              + [d["source"] for s in selected for d in s["drop_ins"]])
    for p in inputs:
        for o in outputs:
            if ar._inside(p, o):
                raise Refused(f"{p} is inside the output folder {o}, which a run may delete",
                              path=p)

    steps, mismatches, existing = {}, [], []
    for s in selected:
        why, drops = [], []
        for d in s["drop_ins"]:
            st = {"forge": d["forge"], "source": d["source"], "into": d["into"],
                  "target": d["target"], "target_glob": d["target_glob"],
                  "replace": d["replace"], "sha256": d["sha256"],
                  "exists": os.path.lexists(d["source"]), "sha256_ok": None}
            if not st["exists"]:
                why.append(f"{d['source']} is not there yet")
            elif not os.path.isfile(d["source"]):
                raise Usage(f"drop-in {d['source']} is not a file")
            if d["sha256"] is None:
                why.append(f"{d['source']}: the spec's sha256 is null (not made yet)")
            elif st["exists"]:
                got = _sha(d["source"])
                st["sha256_ok"] = got == d["sha256"]
                if not st["sha256_ok"]:
                    mismatches.append({"step": s["name"], "source": d["source"],
                                       "actual": got, "expected": d["sha256"]})
            drops.append(st)
        there = [s[k] for k in ("out", "partial", "replaced") if os.path.lexists(s[k])]
        if not why and there and not force:
            existing.extend(there)
        steps[s["name"]] = {"name": s["name"], "status": "refused" if why else "ready",
                            "why": why, "out_dir": s["out"], "out_exists": os.path.lexists(s["out"]),
                            "forges": s["forges"], "timestamps": s["timestamps"],
                            "copy_unpack_files": s["copy_unpack_files"],
                            "drop_ins": drops, "expect_container": s["expect_container"]}
    if mismatches:
        raise Refused(f"{len(mismatches)} drop-in(s) do not hash as the spec says: "
                      + "; ".join(f"{m['source']} is {m['actual'][:12]}..., spec {m['expected'][:12]}..."
                                  for m in mismatches), mismatches=mismatches)
    if existing:
        raise Refused(f"{len(existing)} output(s) exist; pass --force to rebuild them: "
                      + "; ".join(existing), existing=existing)

    # The forges the ready steps touch: there, forges, and (unless plan --no-forge-hash) hashed.
    needed = {lb for s in selected if steps[s["name"]]["status"] == "ready" for lb in s["forges"]}
    finfo = []
    for f in spec["forges"]:
        fi_ = {"label": f["label"], "forge": f["forge"], "needed": f["label"] in needed,
               "vanilla": f["vanilla"]["path"], "vanilla_sha256_ok": None,
               "ties_like": f["ties_like"]["path"] if f["ties_like"] else None,
               "ties_like_sha256_ok": None}
        finfo.append(fi_)
        if f["label"] not in needed:
            continue
        pairs = [("vanilla", f["vanilla"])] + ([("ties_like", f["ties_like"])] if f["ties_like"] else [])
        for what, ref in pairs:
            if not os.path.isfile(ref["path"]):
                raise Usage(f"{f['label']}: no such {what} forge: {ref['path']}")
            if not _is_forge(ref["path"]):
                raise Usage(f"{f['label']}: {ref['path']} is not a .forge (no scimitar magic)")
            if not hash_forges:
                continue
            _say(f"{f['label']}: hashing the {what} forge {ref['path']} "
                 f"({os.path.getsize(ref['path']):,} bytes)")
            got = ar.sha256(ref["path"])
            fi_[f"{what}_sha256_ok"] = got == ref["sha256"]
            if got != ref["sha256"]:
                raise Refused(f"{f['label']}: the {what} forge {ref['path']} hashes to {got}, not "
                              f"the spec's {ref['sha256']}", path=ref["path"], actual=got,
                              expected=ref["sha256"])
    return {"work": work, "steps": steps, "forges": finfo,
            "needed": [f["label"] for f in spec["forges"] if f["label"] in needed],
            "forges_hashed": hash_forges}


def _verdict(statuses, good):
    """Exit code and error for a list of step statuses ('built' or 'ready' is good)."""
    n_good = sum(1 for s in statuses if s == good)
    failed = sum(1 for s in statuses if s == "failed")
    refused = sum(1 for s in statuses if s == "refused")
    if failed:
        return EXIT_NEGATIVE, f"{failed} of {len(statuses)} step(s) failed a check"
    if refused and not n_good:
        return EXIT_REFUSED, f"every selected step ({refused}) was refused"
    if refused:
        return EXIT_NEGATIVE, (f"{refused} of {len(statuses)} step(s) refused; "
                               f"{n_good} {good}")
    return EXIT_OK, None


def plan_spec(spec_path, step_names=None, force=False, work=None, atk_dir=None, lane=None,
              hash_forges=True):
    spec = load_spec(spec_path, lane)
    selected = select_steps(spec, step_names)
    pre = preflight(spec, selected, force=force, work=work, atk_dir=atk_dir,
                    hash_forges=hash_forges)
    w = pre["work"] or "<a new temp folder>"
    ready = [s for s in selected if pre["steps"][s["name"]]["status"] == "ready"]
    by_label = {f["label"]: f for f in spec["forges"]}
    todo = []
    for lb in pre["needed"]:
        f = by_label[lb]
        todo.append(f"{lb}: unpack {f['vanilla']['path']} -> {w}\\{lb}\\unpacked\\{f['forge']} "
                    "(IN SYNC check)")
        if any(lb in s["containers"] for s in ready):
            c = f["container"]["name"]
            todo.append(f"{lb}: unpack_data {c} -> {w}\\{lb}\\container\\{c}"
                        + (" (keep_names)" if f["container"]["keep_names"] else ""))
        todo.append(f"{lb}: baseline, pinned repack -> {w}\\{lb}\\baseline\\{f['forge']} (timestamp "
                    f"{f['timestamp']}, umac_root {f['umac_root']}"
                    + (f", ties_like {f['ties_like']['path']}" if f["ties_like"] else "") + ")")
    for s in selected:
        info = pre["steps"][s["name"]]
        if info["status"] != "ready":
            todo.append(f"step {s['name']}: REFUSED, " + "; ".join(info["why"]))
            continue
        for lb in s["forges"]:
            f = by_label[lb]
            puts = []
            for d in s["drop_ins"]:
                if d["forge"] != lb:
                    continue
                tgt = d["target"] or f"the one file matching {d['target_glob']}"
                puts.append(f"{d['source']} -> {d['into']}\\{tgt}" + (" (replacing)" if d["replace"] else ""))
            line = f"step {s['name']}, {lb}: put in " + "; ".join(puts)
            if lb in s["containers"]:
                line += f"; repack the container, expecting {s['expect_container'][lb]}"
            line += (f"; pinned repack (timestamp {s['timestamps'].get(lb, f['timestamp'])}) -> "
                     f"{s['partial']}\\{f['forge']}; checks")
            if s["copy_unpack_files"]:
                line += f"; copy the forge drop-ins to {s['partial']}\\{lb}\\"
            todo.append(line)
        todo.append(f"step {s['name']}: stage.json, SHA256SUMS.txt; rename -> {s['out']}"
                     + (" (replacing the existing one)" if info["out_exists"] else ""))
    code, err = _verdict([pre["steps"][s["name"]]["status"] for s in selected], "ready")
    res = dict(_head(spec), work=pre["work"], forges_checked=pre["forges"],
               forges_hashed=pre["forges_hashed"],
               steps=[pre["steps"][s["name"]] for s in selected], would_do=todo,
               needs_container_functions=any(s["containers"] for s in ready),
               container_functions_present=_db_ready())
    if err:
        res["error"] = err
    return res, code


# --------------------------------------------------------------------------
# run
# --------------------------------------------------------------------------

def _prepare_forge(f, atk, work, need_container, atk_dir, oodle):
    """One forge, once per run: unpack, the container's unpack if needed, the baseline."""
    lb, forge = f["label"], f["forge"]
    base = os.path.join(work, lb)
    fc = {"f": f, "label": lb, "forge": forge, "container": None, "container_unpack": None}
    u = ar.unpack(f["vanilla"]["path"], os.path.join(base, "unpacked", forge), atk_dir, oodle,
                  verify=True, atk=atk)
    fc["unpacked"] = u["folder_out"]
    fc["unpack"] = {k: u.get(k) for k in ("folder_out", "files", "entries", "in_sync", "seconds")}
    if need_container:
        c = f["container"]
        vc = os.path.join(fc["unpacked"], c["name"])
        if not os.path.isfile(vc):
            raise Refused(f"{lb}: the vanilla unpack has no {c['name']}: the spec's container is "
                          "not in this forge", path=vc)
        got = ar.sha256(vc)
        if c["sha256"] and got != c["sha256"]:
            raise Refused(f"{lb}: the vanilla container {c['name']} hashes to {got}, not the "
                          f"spec's {c['sha256']}", actual=got, expected=c["sha256"])
        _say(f"{lb}: unpacking the container {c['name']}")
        cu = _db(ar.unpack_data, vc, os.path.join(base, "container", c["name"]), atk_dir, oodle,
                 verify=True, atk=atk, keep_names=c["keep_names"])
        if cu.get("in_sync") is not True:
            raise CheckFailed(f"{lb}: the container unpack of {c['name']} is not IN SYNC",
                              container_unpack=cu)
        fc["container"] = {"name": c["name"], "entry": c["entry"], "vanilla": vc,
                           "sha256": got, "dir": cu["folder_out"], "id": atk.forge_entry_id(vc)}
        fc["container_unpack"] = {k: cu.get(k) for k in ("data", "data_sha256", "folder_out",
                                                         "files", "in_sync", "keep_names",
                                                         "names_restored", "seconds")}
    ties = f["ties_like"]["path"] if f["ties_like"] else None
    b = ar.repack(fc["unpacked"], os.path.join(base, "baseline", forge), atk_dir, oodle,
                  pin=True, timestamp=f["timestamp"], umac_root=f["umac_root"], ties_like=ties,
                  atk=atk)
    fc["baseline"] = b["forge_out"]
    fc["baseline_res"] = {k: b.get(k) for k in ("forge_out", "sha256", "size", "entries",
                                                "in_sync", "timestamp", "umac_root", "ties_like",
                                                "seconds")}
    fc["vanilla_ids"] = {r["id"]: r["name"] for r in ar.index_records(f["vanilla"]["path"])}
    fc["snap"] = {"unpack": _snapshot(fc["unpacked"])}
    if fc["container"]:
        fc["snap"]["container"] = _snapshot(fc["container"]["dir"])
    return fc


def _resolve(d, listing, where):
    """The drop-in's target name in a folder listing, and whether a file of that name is there."""
    if d["target_glob"]:
        hits = [n for n in listing if fnmatch.fnmatchcase(n.lower(), d["target_glob"].lower())]
        if len(hits) != 1:
            raise StepRefused(f"target_glob {d['target_glob']!r} matches {len(hits)} files in the "
                              f"{where} folder ({hits[:5]}); it must match exactly one")
        target = hits[0]
        ext = os.path.splitext(target)[1].lower()
        if where.endswith("forge") and ext not in ar.PACKED_EXTS:
            raise StepRefused(f"{target}: ATK's forge repack skips {ext} files")
        return target, True
    low = {n.lower(): n for n in listing}
    hit = low.get(d["target"].lower())
    return (hit or d["target"]), hit is not None


def _container_change(cmp, expect):
    """(what changed, problems): the record-level change against expect_container."""
    def is_(rec, want):
        if want == rec.get("name"):
            return True
        cid = rec.get("cid")
        try:
            return cid is not None and want.lower().startswith("0x") and int(want, 16) == int(cid)
        except ValueError:
            return False
    got, problems = {}, []
    for k in ("changed", "added", "removed"):
        recs = list(cmp.get(f"{k}_records") or [])
        n = _count(cmp.get(k))
        got[k] = [r.get("name") or (_hex(r["cid"]) if r.get("cid") is not None else "?") for r in recs]
        want = expect[k]
        if n != len(want):
            problems.append(f"{k} {n}, expected {len(want)} ({want})")
        left = list(recs)
        for w in want:
            hit = next((r for r in left if is_(r, w)), None)
            if hit is None:
                problems.append(f"{k}: {w!r} is not among {got[k][:10]}")
            else:
                left.remove(hit)
    return got, problems


def _vs_baseline(forge, baseline, expected_ids, new_count):
    """compare(step forge, baseline), read at entry level. -> (summary, problems)."""
    try:
        r = ar.compare(forge, baseline)
        return ({"equivalent": True, "ids_expected": [_hex(i) for i in sorted(expected_ids)],
                 "ids_differing": []},
                ["the step's forge is equivalent to the baseline: no drop-in changed anything"])
    except CheckFailed as e:
        r = e.extra
        if "differences" not in r:
            return {"error": str(e)}, [f"compare could not read the step's forge: {e}"]
    d, counts = r["differences"], r.get("difference_counts", {})
    entry = {k: list(d.get(k) or []) for k in ENTRY_KINDS}
    ids = {i["id"] for v in entry.values() for i in v}
    problems = []
    cut = [k for k in ENTRY_KINDS if counts.get(k, 0) > len(entry[k])]
    if cut:
        problems.append(f"more entries differ than compare lists ({cut}): far more than the drop-ins")
    unexpected, unchanged = ids - expected_ids, expected_ids - ids
    if unexpected:
        names = {i["id"]: i.get("name") for v in entry.values() for i in v}
        problems.append("entries no drop-in accounts for differ from the baseline: "
                        + ", ".join(f"{_hex(i)} {names.get(i)}" for i in sorted(unexpected)[:10]))
    if unchanged:
        problems.append("files that went in changed nothing in the forge: "
                        + ", ".join(_hex(i) for i in sorted(unchanged)))
    ents = r.get("entries") or {}
    if ents.get("actual") != (ents.get("expected") or 0) + new_count:
        problems.append(f"the forge has {ents.get('actual')} entries; the baseline's "
                        f"{ents.get('expected')} plus {new_count} new would be "
                        f"{(ents.get('expected') or 0) + new_count}")
    summary = {"equivalent": False,
               "ids_expected": [_hex(i) for i in sorted(expected_ids)],
               "ids_differing": [_hex(i) for i in sorted(ids)],
               "entries": ents,
               "entry_differences": {k: v for k, v in entry.items() if v},
               "skeleton": {"size": d.get("size"), "layout": d.get("layout"),
                            "header_bytes": counts.get("header_bytes", 0),
                            "other_bytes": counts.get("other_bytes", 0)},
               "order": {"same": (r.get("order") or {}).get("same"),
                         "moved_count": (r.get("order") or {}).get("moved_count")},
               "difference_counts": counts}
    return summary, problems


def _finish(partial, out, replaced):
    """Rename the complete .partial onto <step>_repacked; an old one (and a stale
    `.replaced` from a run that died between two renames) goes only after."""
    had = os.path.lexists(out)
    if had:
        if os.path.lexists(replaced):
            _rmtree(replaced)                    # older than `out`, which is complete
        os.rename(out, replaced)
        try:
            os.rename(partial, out)
        except OSError:
            os.rename(replaced, out)
            raise
    else:
        os.rename(partial, out)
    if os.path.lexists(replaced):
        _rmtree(replaced)
    return had


def _stage_forge(s, lb, ctx, sw, r, check, px):
    """In the work folder only: the step's copy of one forge's unpack with its drop-ins in, and
    for a container step the new container. Refusals happen here, before the lane is written."""
    fc, atk = ctx["forges"][lb], ctx["atk"]
    atk_dir, oodle = ctx["atk_dir"], ctx["oodle"]
    fr = r["forges"][lb]
    drops = [d for d in s["drop_ins"] if d["forge"] == lb]
    listing = sorted(os.listdir(fc["unpacked"]))
    cdir = fc["container"]["dir"] if lb in s["containers"] else None
    clisting = sorted(os.listdir(_lp(cdir))) if cdir else []

    # Where each drop-in goes, and what it replaces: all checked before anything is copied.
    placed, seen = [], set()
    for d in drops:
        fol = fc["unpacked"] if d["into"] == "forge" else cdir
        target, there = _resolve(d, listing if d["into"] == "forge" else clisting,
                                 f"{px}{d['into']}")
        if there and not d["replace"]:
            raise StepRefused(f"{px}{d['source']} would overwrite {d['into']}\\{target}, and the "
                              "spec does not say replace: true")
        if d["replace"] and not there:
            raise StepRefused(f"{px}{d['source']}: replace: true, but the {d['into']} folder has "
                              f"no {target} to replace")
        if (d["into"], target.lower()) in seen:
            raise StepRefused(f"{px}two drop-ins of the step go to {d['into']}\\{target}")
        seen.add((d["into"], target.lower()))
        p = {"forge": lb, "source": d["source"], "sha256": d["sha256"], "into": d["into"],
             "target": target, "copy_as": d.get("copy_as"), "replaced": there,
             "size": os.path.getsize(d["source"])}
        if d["into"] == "forge" and there:
            p["replaces_id"] = atk.forge_entry_id(os.path.join(fol, target))
        placed.append(p)
    r["drop_ins"].extend(placed)

    # The step's own copy of the unpack, with the forge drop-ins in.
    sforge = os.path.join(sw, lb, fc["forge"])
    linked, copied = _link_tree(fc["unpacked"], sforge)
    fr["work_copy"] = {"hard_links": linked, "copies": copied}
    for p in placed:
        if p["into"] != "forge":
            continue
        dest = os.path.join(sforge, p["target"])
        if p["replaced"]:
            os.remove(_lp(dest))                 # unlink: it may be a hard link into the unpack
        shutil.copyfile(_lp(p["source"]), _lp(dest))
        if _sha(dest) != p["sha256"]:
            raise StepRefused(f"{px}{p['source']} changed since the pre-flight hash")
        p["id"] = atk.forge_entry_id(dest)
    forge_drops = [p for p in placed if p["into"] == "forge"]
    ids = {}
    for p in forge_drops:
        if p["id"] in ids:
            raise StepRefused(f"{px}{p['target']} and {ids[p['id']]} carry the same entry ID "
                              f"{_hex(p['id'])}; ATK would pack one and drop the other")
        ids[p["id"]] = p["target"]
        if p["replaced"]:
            if p["id"] != p["replaces_id"]:
                raise StepRefused(f"{px}{p['target']}: the drop-in's entry ID {_hex(p['id'])} is "
                                  f"not the replaced file's {_hex(p['replaces_id'])}")
        elif p["id"] in fc["vanilla_ids"]:
            name = fc["vanilla_ids"][p["id"]]
            holder = [n for n in listing if _entry_name(n) == name]
            raise StepRefused(f"{px}{p['target']} carries entry ID {_hex(p['id'])}, which the vanilla "
                              f"forge already has ({holder[0] if holder else name}); ATK keeps "
                              "one file per ID and drops the other. Replace that file instead "
                              f"(target_glob \"*_-_{name}.*\", replace: true)")
    for p in forge_drops:
        p["id_hex"] = _hex(p["id"])
    expected = set(ids)
    new_count = sum(1 for p in forge_drops if not p["replaced"])

    # Container steps: the records folder, its drop-ins, ATK's container repack, its checks.
    new_container = None
    if cdir:
        c = fc["container"]
        scf = os.path.join(sw, lb, "container", c["name"])
        _link_tree(cdir, scf)
        for p in placed:
            if p["into"] != "container":
                continue
            dest = os.path.join(scf, p["target"])
            if p["replaced"]:
                os.remove(_lp(dest))
            shutil.copyfile(_lp(p["source"]), _lp(dest))
            if _sha(dest) != p["sha256"]:
                raise StepRefused(f"{px}{p['source']} changed since the pre-flight hash")
        new_container = os.path.join(sw, lb, "container_out", c["name"])
        os.makedirs(os.path.dirname(new_container))
        _say(f"step {s['name']}: {px}repacking the container {c['name']}")
        rd = _db(ar.repack_data, scf, new_container, original=c["vanilla"], atk_dir=atk_dir,
                 oodle=oodle, verify=True, atk=atk)
        cmp = rd.get("compare") or {}
        got, problems = _container_change(cmp, s["expect_container"][lb])
        fr["container"] = {"name": c["name"], "id": _hex(c["id"]),
                           "sha256": rd.get("sha256"), "size": rd.get("size"),
                           "records": rd.get("records"), "in_sync": rd.get("in_sync"),
                           "verified_by": rd.get("verified_by"), "signature": rd.get("signature"),
                           "vanilla_sha256": c["sha256"], "expected": s["expect_container"][lb],
                           "change": got, "compare": cmp}
        # atk_repack verifies a repack with --original by the record compare (one pass less
        # over 61k files); that compare is what the next check holds to the spec.
        check(f"{px}container repack verified", rd.get("in_sync") is True
              or str(rd.get("verified_by", "")).startswith("record compare"),
              verified_by=rd.get("verified_by"))
        check(f"{px}container change as expected", not problems, problems=problems)
        dest = os.path.join(sforge, c["name"])
        os.remove(_lp(dest))                     # unlink the vanilla container's hard link
        shutil.copyfile(new_container, dest)
        cid = atk.forge_entry_id(dest)
        check(f"{px}the new container keeps the vanilla container's entry ID", cid == c["id"],
              vanilla=_hex(c["id"]), new=_hex(cid))
        expected.add(cid)
    return {"sforge": sforge, "expected": expected, "new_count": new_count,
            "new_container": new_container, "placed": placed}


def _repack_forge(s, lb, st, ctx, r, check, px):
    """Into <step>_repacked.partial: the forge, its checks, and its unpack-folder files.
    -> (forge file entries, sub-folder file entries) as (relative path, sha256, size)."""
    spec, fc, atk = ctx["spec"], ctx["forges"][lb], ctx["atk"]
    f, fr, partial = fc["f"], r["forges"][lb], s["partial"]
    rel = _rel_dir(spec, lb)
    ts = s["timestamps"].get(lb, f["timestamp"])
    ties = f["ties_like"]["path"] if f["ties_like"] else None
    fr.update(forge=f["forge"], timestamp=ts, ties_like=ties)
    subs = []

    def put(src, name, want=None):
        dst = os.path.join(partial, rel, name)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.lexists(dst):
            raise CheckFailed(f"{px}two files would land at {os.path.join(rel, name)} in the step folder")
        shutil.copyfile(_lp(src), _lp(dst))
        h = _sha(dst)
        if want and h != want:
            raise CheckFailed(f"{px}the copy of {src} does not hash as the spec says")
        subs.append(((rel + "/" if rel else "") + name, h, os.path.getsize(dst)))

    if st["new_container"]:
        put(st["new_container"], fc["container"]["name"])
    out_forge = os.path.join(partial, f["forge"])
    rp = ar.repack(st["sforge"], out_forge, ctx["atk_dir"], ctx["oodle"], pin=True, timestamp=ts,
                   umac_root=f["umac_root"], ties_like=ties, atk=atk)
    fr["forge_repack"] = {k: rp.get(k) for k in (
        "sha256", "size", "entries", "packed_files", "in_sync", "engine", "timestamp",
        "umac_root", "ties_like", "dropped", "ties", "tie_order_in_forge", "skipped_files",
        "subfolders_ignored", "seconds")}
    check(f"{px}forge repack IN SYNC", rp.get("in_sync") is True)
    vs, problems = _vs_baseline(out_forge, fc["baseline"], st["expected"], st["new_count"])
    fr["vs_baseline"] = vs
    check(f"{px}vs baseline: exactly the IDs of the files that went in differ", not problems,
          problems=problems, ids=vs.get("ids_differing"))
    if st["new_container"]:
        dc = _db(ar.db_compare, st["new_container"], out_forge, oodle=atk.oodle,
                 entry=fc["container"]["entry"])
        fr["db_check"] = {k: dc.get(k) for k in ("records_a", "records_b", "identical",
                                                 "changed", "added", "removed")}
        n = {k: _count(dc.get(k)) for k in ("changed", "added", "removed")}
        check(f"{px}the container in the forge is the new one (changed 0, added 0, removed 0)",
              n == {"changed": 0, "added": 0, "removed": 0}, counts=n)
    if s["copy_unpack_files"]:
        for p in st["placed"]:
            if p["into"] == "forge":
                # copy_as: the name the put-in's own unpack folder uses for this file, when it
                # differs from a fresh ATK unpack's (a PrefetchInfo numbered by another layout)
                put(p["source"], p.get("copy_as") or p["target"], p["sha256"])
    return [(f["forge"], rp["sha256"], rp["size"])], subs


def _build_step(s, ctx, force, keep_work):
    t0 = time.time()
    spec, atk = ctx["spec"], ctx["atk"]
    v2 = spec["schema"] == SCHEMA2
    r = {"name": s["name"], "about": s["about"], "status": None, "error": None,
         "out_dir": s["out"], "files": [], "drop_ins": [],
         "forges": {lb: {} for lb in s["forges"]}, "checks": []}

    def check(name, ok, **detail):
        r["checks"].append(dict(name=name, ok=bool(ok), **detail))
        if not ok:
            why = "; ".join(str(v) for v in detail.get("problems") or [])
            raise CheckFailed(f"{name}: {why}" if why else name)
        return ok

    sw = os.path.join(ctx["work"], "steps", s["name"])
    partial, done = s["partial"], False
    _say(f"step {s['name']}: preparing")
    try:
        if force and os.path.lexists(partial):
            _say(f"step {s['name']}: --force, removing the stale {partial}")
            _rmtree(partial)                     # never a finished output; `.replaced` waits
        staged = {lb: _stage_forge(s, lb, ctx, sw, r, check, f"{lb}: " if v2 else "")
                  for lb in s["forges"]}

        # From here on the lane is written: only into <step>_repacked.partial.
        os.makedirs(spec["lane"], exist_ok=True)     # a --lane folder may not exist yet
        os.makedirs(partial)
        _IN_FLIGHT["partial"] = partial
        tops, subs = [], []
        for lb in s["forges"]:
            t, sb = _repack_forge(s, lb, staged[lb], ctx, r, check, f"{lb}: " if v2 else "")
            tops += t
            subs += sb

        for lb in s["forges"]:
            fc = ctx["forges"][lb]
            if _snapshot(fc["unpacked"]) != fc["snap"]["unpack"]:
                raise ar.AtkFailed(f"{lb}: the shared unpack folder changed during the step; later "
                                   "steps would not start from vanilla", folder=fc["unpacked"])
            if fc["container"] and _snapshot(fc["container"]["dir"]) != fc["snap"]["container"]:
                raise ar.AtkFailed(f"{lb}: the shared container folder changed during the step",
                                   folder=fc["container"]["dir"])
        check("the shared unpack folders are unchanged", True)

        # The record of the step, then its checksums, then the rename.
        files = tops + subs
        r["files"] = [{"name": n, "path": os.path.join(s["out"], *n.split("/")), "sha256": h,
                       "size": z} for n, h, z in files]
        r["status"] = "built"
        r["seconds"] = round(time.time() - t0, 1)
        stage = dict(_head(spec), tool=TOOL, contract=CONTRACT,
                     made_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     baselines={lb: {k: ctx["forges"][lb]["baseline_res"][k]
                                     for k in ("sha256", "size", "entries")} for lb in s["forges"]},
                     atk={"version": atk.version, "dir": atk.dir, "oodle": atk.oodle},
                     step=r)
        _write_json(os.path.join(partial, "stage.json"), stage)
        files.append(("stage.json", _sha(os.path.join(partial, "stage.json")), None))
        with open(os.path.join(partial, "SHA256SUMS.txt"), "w", encoding="utf-8", newline="\n") as f:
            for n, h, _z in files:
                f.write(f"{h.lower()} *{n}\n")
        r["replaced_old_output"] = _finish(partial, s["out"], s["replaced"])
        done = True
        _IN_FLIGHT.pop("partial", None)
        _say(f"step {s['name']}: built {s['out']}")
    except StepRefused as e:
        r.update(status="refused", error=str(e))
        _say(f"step {s['name']}: refused: {e}")
    except CheckFailed as e:
        r.update(status="failed", error=str(e))
        if e.extra:
            r["failure"] = {k: v for k, v in e.extra.items()
                            if k in ("folder_sync", "dropped", "atk_log", "sync", "compare")}
        _say(f"step {s['name']}: failed: {e}")
    except Fail as e:
        r.update(status="failed", error=str(e), internal=True, exit=e.code)
        if e.code == EXIT_INTERNAL:
            traceback.print_exc(file=sys.stderr)
    except Exception as e:                       # noqa: BLE001 - one step's bug must not lose the JSON
        traceback.print_exc(file=sys.stderr)
        r.update(status="failed", error=f"unexpected {type(e).__name__}: {str(e)[:400]}",
                 internal=True, exit=EXIT_INTERNAL)
    finally:
        if not done and os.path.lexists(partial):
            _rmtree(partial)
        _IN_FLIGHT.pop("partial", None)
        if not keep_work:
            _rmtree(sw)
    r["seconds"] = round(time.time() - t0, 1)
    return r


def run_spec(spec_path, step_names=None, force=False, work=None, keep_work=False,
             atk_dir=None, oodle=None, atk=None, lane=None):
    t0 = time.time()
    spec = load_spec(spec_path, lane)
    _CTX["run_dir"] = spec["lane"]
    selected = select_steps(spec, step_names)
    pre = preflight(spec, selected, force=force, work=work, atk_dir=atk_dir)
    res = dict(_head(spec), work=None, unpacks={}, container_unpacks={}, baselines={},
               steps=[], summary=None, atk=None)
    results = {s["name"]: {"name": s["name"], "about": s["about"], "status": "refused",
                           "error": "not ready: " + "; ".join(pre["steps"][s["name"]]["why"]),
                           "out_dir": s["out"], "drop_ins": pre["steps"][s["name"]]["drop_ins"]}
               for s in selected if pre["steps"][s["name"]]["status"] != "ready"}
    ready = [s for s in selected if s["name"] not in results]
    for n in results:
        _say(f"step {n}: {results[n]['error']}")

    def collect():
        res["steps"] = [results.get(s["name"]) or {"name": s["name"], "status": "not_run"}
                        for s in selected]
        res["summary"] = {k: [x["name"] for x in res["steps"] if x["status"] == k]
                          for k in ("built", "refused", "failed", "not_run")}

    if not ready:
        collect()
        code, err = _verdict([x["status"] for x in res["steps"]], "built")
        res["error"] = err
        res["seconds"] = round(time.time() - t0, 1)
        return res, code
    need_c = {lb for s in ready for lb in s["containers"]}
    if need_c and not _db_ready():
        raise ar.EnvMissing("a selected step edits a container, and atk_repack.py has no "
                            + "/".join(f for f in DB_FUNCS if not callable(getattr(ar, f, None))))
    by_label = {f["label"]: f for f in spec["forges"]}
    atk = atk or ar.Atk(atk_dir, oodle, near=by_label[pre["needed"][0]]["vanilla"]["path"])
    res["atk"] = atk.describe()
    if pre["work"]:
        work = pre["work"]
        os.makedirs(work)
    else:
        work = tempfile.mkdtemp(prefix="stage_repack_")
        ar.guard_output(work, atk_dir, tree=True)
    winfo = res["work"] = {"path": work, "kept": keep_work}
    _IN_FLIGHT["work"] = work
    try:
        fcs = {}
        for lb in pre["needed"]:
            fc = _prepare_forge(by_label[lb], atk, work, lb in need_c, atk_dir, oodle)
            fcs[lb] = fc
            res["unpacks"][lb] = fc["unpack"]
            res["baselines"][lb] = fc["baseline_res"]
            if fc["container_unpack"]:
                res["container_unpacks"][lb] = fc["container_unpack"]
        ctx = {"spec": spec, "atk": atk, "atk_dir": atk_dir, "oodle": oodle, "work": work,
               "forges": fcs}
        for s in ready:
            r = _build_step(s, ctx, force, keep_work)
            results[s["name"]] = r
            if r.get("internal"):
                break
    except Fail as e:
        collect()
        for k, v in res.items():
            if v is not None:
                e.extra.setdefault(k, v)
        raise
    finally:
        if not keep_work:
            _rmtree(work)
        winfo["exists"] = os.path.lexists(work)
        if not winfo["exists"]:
            _IN_FLIGHT.pop("work", None)
    collect()
    internal = next((x for x in res["steps"] if x.get("internal")), None)
    if internal:
        res["error"] = f"step {internal['name']}: {internal['error']}"
        code = internal.get("exit", EXIT_INTERNAL)
    else:
        code, err = _verdict([x["status"] for x in res["steps"]], "built")
        if err:
            bad = [f"{x['name']}: {x['error']}" for x in res["steps"] if x["status"] != "built"]
            res["error"] = err + ": " + " | ".join(bad)
    res["seconds"] = round(time.time() - t0, 1)
    return res, code


# --------------------------------------------------------------------------
# selftest: synthetic vanilla forges and lanes, no game data
# --------------------------------------------------------------------------

def _synthetic_container(records):
    """A container .data from (class_id, type_name, name, body) records: the metadata table
    (u16 count | rows {u64 ClassID | i32 frame size | u16 0}, clothwrap.meta_rows' layout) and
    the frames, both stored raw. -> (container bytes, {name: record file bytes})."""
    frames, rows, files = [], [], {}
    for cid, tname, name, body in records:
        tid = zlib.crc32(tname.encode("ascii"))
        payload = struct.pack("<QI", cid, tid) + body
        nm = name.encode("ascii")
        frame = struct.pack("<Iii", tid, len(payload), len(nm)) + nm + b"\x00" + payload
        frames.append(frame)
        rows.append(struct.pack("<QiH", cid, len(frame), 0))
        files[name] = b"\x00" + payload            # FileHeader + payload, as ATK unpacks a record
    meta = struct.pack("<H", len(records)) + b"".join(rows)
    return ar._cfd(meta) + ar._cfd(b"".join(frames)), files


def selftest(atk_dir=None, oodle=None, work=None, keep=False):
    checks, skipped = [], []

    def check(name, ok, **detail):
        checks.append(dict(name=name, ok=bool(ok), **detail))
        return ok

    def attempt(fn):
        try:
            res, code = fn()
            return res, code
        except Fail as e:
            return dict(e.extra, error=str(e)), e.code

    if work:
        work = os.path.abspath(work)
        ar.guard_output(work, atk_dir, tree=True)
        if os.path.lexists(work):
            raise Refused(f"{work} exists; the selftest deletes its work folder, so it only uses "
                          "a new one", path=work)
        os.makedirs(work)
    else:
        work = tempfile.mkdtemp(prefix="stage_repack_selftest_")
        ar.guard_output(work, atk_dir, tree=True)
    atk = ar.Atk(atk_dir, oodle, near=None)
    atk_before = ar.dir_state(atk.dir)
    db = _db_ready()

    def build_forge(folder, files, out, root):
        os.makedirs(folder)
        for n, b in files.items():
            with open(os.path.join(folder, n), "wb") as f:
                f.write(b)
        ar.repack(folder, out, atk_dir, oodle, pin=True, timestamp=1600000000, umac_root=root,
                  atk=atk)

    def write(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return ar.sha256(path)

    def spec_file(name, obj, mutate=None):
        sp = json.loads(json.dumps(obj))
        if mutate:
            mutate(sp)
        p = os.path.join(work, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(sp, f, indent=1)
        return p

    def outputs_ok(lane_dir, n, want_files):
        """The step folder holds exactly want_files + SHA256SUMS.txt + stage.json, and every
        line of SHA256SUMS.txt ('/'-relative) checks out."""
        d = os.path.join(lane_dir, n + "_repacked")
        if not os.path.isdir(d):
            return False, {"missing": d}
        have = sorted(os.path.relpath(os.path.join(b, x), d).replace("\\", "/")
                      for b, _ds, fs in os.walk(d) for x in fs)
        sums = {}
        with open(os.path.join(d, "SHA256SUMS.txt"), encoding="utf-8") as f:
            for ln in f:
                m = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", ln.rstrip("\n"))
                if not m:
                    return False, {"bad_line": ln}
                sums[m.group(2)] = m.group(1)
        good = all(ar.sha256(os.path.join(d, *k.split("/"))).lower() == v for k, v in sums.items())
        with open(os.path.join(d, "stage.json"), encoding="utf-8") as f:
            stage = json.load(f)
        ok = (have == sorted(want_files + ["SHA256SUMS.txt", "stage.json"]) and good and
              sorted(sums) == sorted(want_files + ["stage.json"]) and
              stage["step"]["status"] == "built" and stage["step"]["name"] == n)
        return ok, {"files": have, "sums": sorted(sums), "stage": stage}

    # 1. a synthetic vanilla forge: MetaFile, three .data, a container, a PrefetchInfo
    ids = {"A": 0x0000019300000A01, "B": 0x0000019300000B02, "C": 0x0000019300000C03,
           "D": 0x0000019300000D04, "R1": 0x000001930000E101, "R2": 0x000001930000E202,
           "R3": 0x000001930000E303, "QA": 0x0000019300001A01, "QB": 0x0000019300001B02,
           "QX": 0x0000019300001C03, "QY": 0x0000019300001D04}
    recs = [(ids["R1"], "DBSoldierConfig", "SelftestRec_One", bytes(range(40))),
            (ids["R2"], "DBSoldierConfig", "SelftestRec_Two", bytes(range(50, 90))),
            (ids["R3"], "DBSoldierConfig", "SelftestRec_Three", bytes(range(100, 140)))]
    cblob, crecs = _synthetic_container(recs)
    gmf = b"GMF\x00" * 16
    vanilla = os.path.join(work, "vanilla", "T.forge")
    try:
        build_forge(os.path.join(work, "src"), {
            "0_-_GlobalMetaFile.MetaFile": gmf,
            "1_-_Selftest_A.data": ar.synthetic_data(ids["A"], "TextureMap", "Selftest_A", 200),
            "2_-_Selftest_B.data": ar.synthetic_data(ids["B"], "BuildTable", "Selftest_B", 3000),
            "3_-_Selftest_C.data": ar.synthetic_data(ids["C"], "Cloth", "Selftest_C", 10),
            "4_-_SelftestDB.data": cblob,
            "5_-_PrefetchingFileInfos.PrefetchInfo": b"PFI\x01" * 10}, vanilla,
            r"X:\made\Extracted\T.forge")
    except Fail as e:
        check("synthetic vanilla forge", False, error=str(e))
        return {"work": work, "kept": keep, "checks": checks, "failed": [c["name"] for c in checks],
                "skipped": skipped, "atk": atk.describe()}
    vanilla_c_sha = ar.sha256(os.path.join(work, "src", "4_-_SelftestDB.data"))

    # 2. a synthetic lane with drop-ins, and its /1 spec
    lane = os.path.join(work, "lane")

    def put(rel, data):
        return write(os.path.join(lane, rel), data)

    h_new = put(r"new\1_-_Selftest_D.data", ar.synthetic_data(ids["D"], "Mesh", "Selftest_D", 300))
    h_b = put(r"rep\Selftest_B_mod.data", ar.synthetic_data(ids["B"], "BuildTable", "Selftest_B", 3001))
    h_pf = put(r"rep\PrefetchingFileInfos.PrefetchInfo", b"PFI\x02" * 12)
    h_sh = put(r"shadow\1_-_Selftest_C_again.data", ar.synthetic_data(ids["C"], "Cloth", "Selftest_C", 11))
    h_cl = put(r"clobber\x.data", ar.synthetic_data(ids["C"], "Cloth", "Selftest_C", 12))
    put(r"later\made_but_unhashed.data", ar.synthetic_data(0x19300000F05, "Mesh", "Later", 5))
    edited = bytearray(crecs["SelftestRec_Three"])
    edited[1 + 12 + 5] ^= 0xFF                    # one body byte of record Three
    h_db = put(r"db\1_-_SelftestRec_Three.DBSoldierConfig", bytes(edited))
    T, T2 = 1700000000, 1700000555
    base_spec = {
        "schema": SCHEMA1, "about": "stage_repack selftest", "lane": lane,
        "vanilla": {"path": vanilla, "sha256": ar.sha256(vanilla), "forge": "T.forge"},
        "umac_root": r"X:\virtual\Extracted\T.forge", "timestamp": T,
        "container": {"name": "4_-_SelftestDB.data", "sha256": vanilla_c_sha},
        "steps": [
            {"name": "new_entry", "drop_ins": [
                {"source": r"new\1_-_Selftest_D.data", "sha256": h_new, "into": "forge"}]},
            {"name": "replace", "drop_ins": [
                {"source": r"rep\Selftest_B_mod.data", "sha256": h_b, "into": "forge",
                 "target_glob": "*_-_Selftest_B.data", "replace": True},
                {"source": r"rep\PrefetchingFileInfos.PrefetchInfo", "sha256": h_pf, "into": "forge",
                 "target_glob": "*_-_PrefetchingFileInfos.PrefetchInfo", "replace": True}]},
            {"name": "not_yet", "drop_ins": [
                {"source": r"later\not_made.data", "sha256": "0" * 64, "into": "forge"}]},
            {"name": "null_sha", "drop_ins": [
                {"source": r"later\made_but_unhashed.data", "sha256": None, "into": "forge"}]},
            {"name": "shadow", "drop_ins": [
                {"source": r"shadow\1_-_Selftest_C_again.data", "sha256": h_sh, "into": "forge"}]},
            {"name": "clobber", "drop_ins": [
                {"source": r"clobber\x.data", "sha256": h_cl, "into": "forge",
                 "target": "3_-_Selftest_C.data"}]}]}
    if db:
        base_spec["steps"].append(
            {"name": "db_edit", "drop_ins": [
                {"source": r"db\1_-_SelftestRec_Three.DBSoldierConfig", "sha256": h_db,
                 "into": "container"}],
             "expect_container": {"changed": ["SelftestRec_Three"], "added": [], "removed": []}})
    else:
        why = ("atk_repack.py has no " + "/".join(f for f in DB_FUNCS if not callable(getattr(ar, f, None)))
               + " yet: the container steps were not run")
        skipped.append(why)
        check("container steps", True, skipped=why)

    spec = spec_file("selftest.stage.json", base_spec)
    lane_before = set(os.listdir(lane))
    kw = dict(atk_dir=atk_dir, oodle=oodle, atk=atk)

    # 3. plan: no writes; the two unready steps refused, the rest ready
    pr, pc = attempt(lambda: plan_spec(spec, atk_dir=atk_dir))
    st = {x["name"]: x["status"] for x in pr.get("steps", [])}
    check("plan: exit 1, not_yet and null_sha refused, the rest ready", pc == EXIT_NEGATIVE and
          st.get("not_yet") == "refused" and st.get("null_sha") == "refused" and
          all(v == "ready" for k, v in st.items() if k not in ("not_yet", "null_sha")),
          exit=pc, statuses=st)
    check("plan: wrote nothing", set(os.listdir(lane)) == lane_before)

    # 4. run every step: built, refused per step, and the rest still built
    rr, rc = attempt(lambda: run_spec(spec, **kw))
    st = {x["name"]: x for x in rr.get("steps", [])}
    want_built = ["new_entry", "replace"] + (["db_edit"] if db else [])
    check("run all: exit 1 (some refused), the good steps built", rc == EXIT_NEGATIVE and
          all(st.get(n, {}).get("status") == "built" for n in want_built),
          exit=rc, statuses={k: v.get("status") for k, v in st.items()}, error=rr.get("error"))
    for n, frag in (("not_yet", "not there yet"), ("null_sha", "sha256 is null"),
                    ("shadow", "already has"), ("clobber", "would overwrite")):
        x = st.get(n, {})
        check(f"run all: {n} refused ({frag})", x.get("status") == "refused" and
              frag in (x.get("error") or "") and not os.path.lexists(os.path.join(lane, n + "_repacked")),
              error=x.get("error"))
    new_dirs = set(os.listdir(lane)) - lane_before
    check("run all: the lane gained exactly the built steps' folders",
          new_dirs == {n + "_repacked" for n in want_built}, new=sorted(new_dirs))
    check("run all: the work folder is gone", not os.path.lexists((rr.get("work") or {}).get("path") or "?"),
          work=rr.get("work"))

    ok, det = outputs_ok(lane, "new_entry", ["T.forge"])
    check("new_entry: forge, SHA256SUMS (verified), stage.json", ok,
          files=det.get("files"), missing=det.get("missing"))
    vs = ((det.get("stage") or {}).get("step", {}).get("forges", {}).get("T") or {}).get("vs_baseline") or {}
    check("new_entry: vs baseline, exactly D differs, as a new entry",
          vs.get("ids_differing") == [_hex(ids["D"])] and
          [e["id"] for e in vs.get("entry_differences", {}).get("extra", [])] == [ids["D"]] and
          (vs.get("entries") or {}).get("actual") == 7, vs=vs.get("ids_differing"),
          entries=vs.get("entries"))
    f_new = os.path.join(lane, "new_entry_repacked", "T.forge")
    recs_new = ar.index_records(f_new) if os.path.isfile(f_new) else []
    check("new_entry: the forge's index holds D, pinned timestamp and umac root",
          ids["D"] in [r["id"] for r in recs_new] and {r["timestamp"] for r in recs_new} == {T} and
          all(r["umac"] != 0 for r in recs_new), entries=len(recs_new))
    ok, det = outputs_ok(lane, "replace", ["T.forge"])
    vs = ((det.get("stage") or {}).get("step", {}).get("forges", {}).get("T") or {}).get("vs_baseline") or {}
    check("replace: B and the PrefetchInfo (145) differ, nothing else, same entry count",
          ok and sorted(vs.get("ids_differing") or []) == sorted([_hex(ids["B"]), _hex(145)]) and
          (vs.get("entries") or {}).get("actual") == 6, vs=vs.get("ids_differing"))
    tg = [p.get("target") for p in (det.get("stage") or {}).get("step", {}).get("drop_ins", [])]
    check("replace: target_glob found the unpack's own file names", tg ==
          ["2_-_Selftest_B.data", "5_-_PrefetchingFileInfos.PrefetchInfo"], targets=tg)
    if db:
        ok, det = outputs_ok(lane, "db_edit", ["T.forge", "4_-_SelftestDB.data"])
        stp = (det.get("stage") or {}).get("step", {})
        frt = (stp.get("forges") or {}).get("T") or {}
        check("db_edit: forge, container (at the top in /1), SHA256SUMS, stage.json", ok,
              files=det.get("files"))
        check("db_edit: container changed SelftestRec_Three only",
              (frt.get("container") or {}).get("change", {}).get("changed") == ["SelftestRec_Three"],
              change=(frt.get("container") or {}).get("change"))
        cid = (frt.get("container") or {}).get("id")
        check("db_edit: vs baseline, exactly the container's ID differs",
              cid and (frt.get("vs_baseline") or {}).get("ids_differing") == [cid],
              vs=(frt.get("vs_baseline") or {}).get("ids_differing"), container_id=cid)
        check("db_edit: the container landed (changed 0, added 0, removed 0)",
              any(c["name"].startswith("the container in the forge") and c["ok"]
                  for c in stp.get("checks", [])))

    # 5. an existing step folder: refused without --force, rebuilt identically with it
    before = ar.dir_state(os.path.join(lane, "new_entry_repacked"))
    sha1 = ar.sha256(f_new) if os.path.isfile(f_new) else None
    r2, c2 = attempt(lambda: run_spec(spec, ["new_entry"], **kw))
    check("existing output without --force: exit 5, untouched", c2 == EXIT_REFUSED and
          ar.dir_state(os.path.join(lane, "new_entry_repacked")) == before, exit=c2,
          error=r2.get("error"))
    r3, c3 = attempt(lambda: run_spec(spec, ["new_entry"], force=True, **kw))
    check("--force: exit 0, rebuilt, the same forge bytes (pinned)", c3 == EXIT_OK and
          os.path.isfile(f_new) and ar.sha256(f_new) == sha1 and
          not os.path.lexists(os.path.join(lane, "new_entry_repacked.replaced")) and
          not os.path.lexists(os.path.join(lane, "new_entry_repacked.partial")),
          exit=c3, error=r3.get("error"), sha256=sha1)
    rp, cp = attempt(lambda: plan_spec(spec, ["new_entry"], force=True, atk_dir=atk_dir))
    check("plan one ready step with --force: exit 0", cp == EXIT_OK, exit=cp, error=rp.get("error"))

    # 6. refusals that stop the whole run before anything is written
    snap = ar.dir_state(lane)

    def bad_hash(sp):
        sp["steps"][0]["drop_ins"][0]["sha256"] = "1" * 64
    r4, c4 = attempt(lambda: run_spec(spec_file("bad_hash.json", base_spec, bad_hash), ["new_entry"],
                                      force=True, **kw))
    check("a drop-in with a bad hash: exit 5", c4 == EXIT_REFUSED and "hash" in (r4.get("error") or ""),
          exit=c4, error=r4.get("error"))

    def bad_vanilla(sp):
        sp["vanilla"]["sha256"] = "2" * 64
    r5, c5 = attempt(lambda: run_spec(spec_file("bad_vanilla.json", base_spec, bad_vanilla),
                                      ["new_entry"], force=True, **kw))
    check("a vanilla with a bad hash: exit 5", c5 == EXIT_REFUSED, exit=c5, error=r5.get("error"))

    def escape(sp):
        sp["steps"][0]["name"] = "..\\escape"
    r6, c6 = attempt(lambda: run_spec(spec_file("escape.json", base_spec, escape), **kw))
    check("a step whose output would leave the lane: exit 5", c6 == EXIT_REFUSED and
          not os.path.lexists(os.path.join(work, "escape_repacked")), exit=c6, error=r6.get("error"))
    r7, c7 = attempt(lambda: run_spec(spec, ["new_entry"], force=True,
                                      work=os.path.join(lane, "w"), **kw))
    check("--work inside the lane: exit 5", c7 == EXIT_REFUSED and
          not os.path.lexists(os.path.join(lane, "w")), exit=c7, error=r7.get("error"))
    for root in (atk.dir, ar.KNOWN_INSTALLS[0]):
        probe = os.path.join(root, "stage_repack_selftest_lane")

        def protected(sp, probe=probe):
            sp["lane"] = probe
            for s in sp["steps"]:
                for d in s["drop_ins"]:
                    d["source"] = os.path.join(lane, d["source"])
        r8, c8 = attempt(lambda: run_spec(spec_file("protected.json", base_spec, protected),
                                          ["new_entry"], **kw))
        check(f"a lane inside {root}: exit 5, nothing made", c8 == EXIT_REFUSED and
              not os.path.lexists(probe), exit=c8, error=r8.get("error"))
        r8b, c8b = attempt(lambda: run_spec(spec, ["new_entry"], force=True, lane=probe, **kw))
        check(f"--lane inside {root}: exit 5, nothing made", c8b == EXIT_REFUSED and
              not os.path.lexists(probe), exit=c8b, error=r8b.get("error"))
        wp = os.path.join(root, "stage_repack_selftest_work")
        r9, c9 = attempt(lambda: run_spec(spec, ["new_entry"], force=True, work=wp, **kw))
        check(f"--work inside {root}: exit 5", c9 == EXIT_REFUSED and not os.path.lexists(wp),
              exit=c9, error=r9.get("error"))
    r10, c10 = attempt(lambda: run_spec(spec, ["no_such_step"], **kw))
    check("an unknown --step: exit 2", c10 == EXIT_USAGE, exit=c10, error=r10.get("error"))
    check("the refused runs changed nothing in the lane", ar.dir_state(lane) == snap)

    # 7. schema /2: two forges into one step folder, a per-step timestamp, ties_like, the
    #    <label>\ copies, '/' paths in SHA256SUMS, and a --lane dry run
    qa = ar.synthetic_data(ids["QA"], "Mesh", "Q_A", 120)
    qb = ar.synthetic_data(ids["QB"], "Mesh", "Q_B", 130)
    qx = ar.synthetic_data(ids["QX"], "Cloth", "X", 140)
    qy = ar.synthetic_data(ids["QY"], "Cloth", "Y", 150)
    vanilla_q = os.path.join(work, "vanilla", "Q.forge")
    lane2 = os.path.join(work, "lane2")
    ref_q = os.path.join(lane2, "ref", "Q.forge")
    try:
        build_forge(os.path.join(work, "src_q"), {
            "0_-_GlobalMetaFile.MetaFile": gmf, "1_-_Q_A.data": qa, "2_-_Q_B.data": qb,
            "3_-_PrefetchingFileInfos.PrefetchInfo": b"PFQ\x01" * 8}, vanilla_q,
            r"X:\made\Extracted\Q.forge")
        # the ties_like reference: Y, X, Q_A in that order, as a GUI repack might have put them
        build_forge(os.path.join(work, "src_ref"), {
            "0_-_GlobalMetaFile.MetaFile": gmf, "1_-_Y.data": qy, "2_-_X.data": qx,
            "3_-_Q_A.data": qa, "4_-_Q_B.data": qb,
            "5_-_PrefetchingFileInfos.PrefetchInfo": b"PFQ\x02" * 8}, ref_q,
            r"X:\made\Extracted\Q.forge")
    except Fail as e:
        check("/2: synthetic forges", False, error=str(e))
    h2 = {"D": write(os.path.join(lane2, "T_patch", "1_-_Selftest_D.data"),
                     ar.synthetic_data(ids["D"], "Mesh", "Selftest_D", 300)),
          "PF": write(os.path.join(lane2, "prefetch", "T_patch", "5_-_PrefetchingFileInfos.PrefetchInfo"),
                      b"PFI\x03" * 11),
          "DB": write(os.path.join(lane2, "db", "1_-_SelftestRec_Three.DBSoldierConfig"), bytes(edited)),
          "X": write(os.path.join(lane2, "Q_patch", "1_-_X.data"), qx),
          "Y": write(os.path.join(lane2, "Q_patch", "1_-_Y.data"), qy)}
    drops2 = [{"forge": "T_patch", "source": r"T_patch\1_-_Selftest_D.data", "sha256": h2["D"],
               "into": "forge"},
              {"forge": "T_patch", "source": r"prefetch\T_patch\5_-_PrefetchingFileInfos.PrefetchInfo",
               "sha256": h2["PF"], "into": "forge", "replace": True},
              {"forge": "Q_patch", "source": r"Q_patch\1_-_X.data", "sha256": h2["X"], "into": "forge"},
              {"forge": "Q_patch", "source": r"Q_patch\1_-_Y.data", "sha256": h2["Y"], "into": "forge"}]
    step2 = {"name": "both", "timestamps": {"Q_patch": T2}, "drop_ins": drops2}
    if db:
        drops2.append({"forge": "T_patch", "source": r"db\1_-_SelftestRec_Three.DBSoldierConfig",
                       "sha256": h2["DB"], "into": "container"})
        step2["expect_container"] = {"T_patch": {"changed": ["SelftestRec_Three"]}}
    spec2_obj = {
        "schema": SCHEMA2, "about": "stage_repack selftest, two forges", "lane": lane2,
        "forges": [
            {"label": "T_patch", "vanilla": {"path": vanilla, "sha256": ar.sha256(vanilla),
                                             "forge": "T.forge"},
             "umac_root": r"X:\virtual\Extracted\T.forge", "timestamp": T,
             "container": {"name": "4_-_SelftestDB.data", "sha256": vanilla_c_sha}},
            {"label": "Q_patch", "vanilla": {"path": vanilla_q, "sha256": ar.sha256(vanilla_q),
                                             "forge": "Q.forge"},
             "umac_root": r"X:\virtual\Extracted\Q.forge", "timestamp": T,
             "ties_like": r"ref\Q.forge", "ties_like_sha256": ar.sha256(ref_q)}],
        "steps": [step2]}
    spec2 = spec_file("selftest2.stage.json", spec2_obj)
    pr2, pc2 = attempt(lambda: plan_spec(spec2, atk_dir=atk_dir, hash_forges=False))
    fch = pr2.get("forges_checked") or []
    check("/2 plan --no-forge-hash: exit 0, both forges needed and not hashed", pc2 == EXIT_OK and
          len(fch) == 2 and all(f["needed"] and f["vanilla_sha256_ok"] is None for f in fch),
          exit=pc2, error=pr2.get("error"), forges=fch)
    rr2, rc2 = attempt(lambda: run_spec(spec2, **kw))
    check("/2 run: exit 0, the step built", rc2 == EXIT_OK, exit=rc2, error=rr2.get("error"))
    want2 = ["T.forge", "Q.forge", "T_patch/1_-_Selftest_D.data",
             "T_patch/5_-_PrefetchingFileInfos.PrefetchInfo", "Q_patch/1_-_X.data",
             "Q_patch/1_-_Y.data"] + (["T_patch/4_-_SelftestDB.data"] if db else [])
    ok, det = outputs_ok(lane2, "both", want2)
    check("/2: both forges at the top, <label>\\ copies, SHA256SUMS with '/' paths (verified), "
          "stage.json", ok, files=det.get("files"), sums=det.get("sums"), missing=det.get("missing"))
    out2 = os.path.join(lane2, "both_repacked")
    copies = [("Q_patch", "1_-_X.data", "X"), ("Q_patch", "1_-_Y.data", "Y"),
              ("T_patch", "1_-_Selftest_D.data", "D"),
              ("T_patch", "5_-_PrefetchingFileInfos.PrefetchInfo", "PF")]
    check("/2: the <label>\\ copies are the drop-ins byte for byte",
          all(os.path.isfile(os.path.join(out2, a, b)) and
              ar.sha256(os.path.join(out2, a, b)) == h2[k] for a, b, k in copies))
    ft, fq = os.path.join(out2, "T.forge"), os.path.join(out2, "Q.forge")
    rt = ar.index_records(ft) if os.path.isfile(ft) else []
    rq = ar.index_records(fq) if os.path.isfile(fq) else []
    check("/2: timestamps, the forge's for T, the step's for Q",
          {r["timestamp"] for r in rt} == {T} and {r["timestamp"] for r in rq} == {T2},
          t=sorted({r["timestamp"] for r in rt}), q=sorted({r["timestamp"] for r in rq}))
    check("/2: ties_like ordered Q's tied 1_-_ files as the reference forge has them (Y, X, Q_A)",
          [r["id"] for r in rq] == [16, ids["QY"], ids["QX"], ids["QA"], ids["QB"], 145],
          order=[_hex(r["id"]) for r in rq])
    frs = ((det.get("stage") or {}).get("step") or {}).get("forges") or {}
    want_t = {_hex(ids["D"]), _hex(145)} | ({(frs.get("T_patch", {}).get("container") or {}).get("id")}
                                            if db else set())
    check("/2: vs baseline per forge, exactly the IDs that went in",
          set((frs.get("T_patch", {}).get("vs_baseline") or {}).get("ids_differing") or []) == want_t and
          set((frs.get("Q_patch", {}).get("vs_baseline") or {}).get("ids_differing") or []) ==
          {_hex(ids["QX"]), _hex(ids["QY"])},
          t=(frs.get("T_patch", {}).get("vs_baseline") or {}).get("ids_differing"),
          q=(frs.get("Q_patch", {}).get("vs_baseline") or {}).get("ids_differing"))
    names2 = [c["name"] for c in ((det.get("stage") or {}).get("step") or {}).get("checks", [])]
    check("/2: check names carry the forge's label",
          "T_patch: forge repack IN SYNC" in names2 and "Q_patch: forge repack IN SYNC" in names2,
          names=names2)
    lane2_after = ar.dir_state(lane2)
    scratch = os.path.join(work, "scratch", "lane2_dry")          # does not exist yet
    rr3, rc3 = attempt(lambda: run_spec(spec2, lane=scratch, **kw))
    fq3 = os.path.join(scratch, "both_repacked", "Q.forge")
    check("/2 --lane: exit 0, the outputs in the new override folder, sources read from the "
          "spec's lane, which is untouched", rc3 == EXIT_OK and os.path.isfile(fq3) and
          rr3.get("lane") == scratch and rr3.get("spec_lane") == lane2 and
          ar.dir_state(lane2) == lane2_after, exit=rc3, error=rr3.get("error"))
    check("/2 --lane: Q.forge byte-identical to the lane run's (pinned)",
          os.path.isfile(fq3) and os.path.isfile(fq) and ar.sha256(fq3) == ar.sha256(fq))

    def bad_label(sp):
        sp["steps"][0]["drop_ins"][0]["forge"] = "No_such_label"
    r11, c11 = attempt(lambda: run_spec(spec_file("bad_label.json", spec2_obj, bad_label), **kw))
    check("/2: a drop-in naming an unknown forge label: exit 2", c11 == EXIT_USAGE, exit=c11,
          error=r11.get("error"))

    def bad_ts(sp):
        sp["steps"][0]["timestamps"] = {"Q_patch": -1}
    r12, c12 = attempt(lambda: run_spec(spec_file("bad_ts.json", spec2_obj, bad_ts), **kw))
    check("/2: a step timestamp outside uint32: exit 2", c12 == EXIT_USAGE, exit=c12,
          error=r12.get("error"))

    check("ATK folder untouched", ar.dir_state(atk.dir) == atk_before, atk_dir=atk.dir)
    _CTX["run_dir"] = None                       # the runs above set it to the synthetic lanes
    failed = [c["name"] for c in checks if not c["ok"]]
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    return {"work": work, "kept": keep, "checks": checks, "failed": failed, "skipped": skipped,
            "container_functions_present": db, "atk": atk.describe()}


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

_CTX = {"cmd": None, "run_dir": None, "granted": None}
_EMIT_LOCK = threading.Lock()


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        _emit({"error": message, "usage": self.format_usage().strip()}, EXIT_USAGE)


def _emit(obj, code, from_thread=False):
    """Print the one JSON object of contract v1 and exit with `code` (atk_repack's pattern:
    the first caller wins, so a timeout and a finishing main thread never both print)."""
    if not _EMIT_LOCK.acquire(blocking=not from_thread):
        return
    try:
        ok = code == EXIT_OK
        err = obj.pop("error", None)
        if err:
            err = " | ".join(ln.strip() for ln in str(err).splitlines() if ln.strip())
        out = {"tool": TOOL, "cmd": _CTX["cmd"] or "", "contract": CONTRACT, "ok": ok,
               "error": None if ok else (err or f"exit {code}"),
               "pid": None, "run_dir": _CTX["run_dir"], "granted": _CTX["granted"]}
        for k, v in obj.items():
            out.setdefault(k, v)
        out["exit"] = code
        out["peak_mb"] = ar.peak_mb()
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
    if from_thread or ar.ab._state.get("started"):
        os._exit(code)          # skip the CLR's interpreter-exit teardown
    sys.exit(code)


def _on_timeout(seconds):
    left = {k: v for k, v in list(_IN_FLIGHT.items()) + list(ar._IN_FLIGHT.items())
            if v and os.path.lexists(v)}
    _emit({"error": f"--max-seconds {seconds:g} ran out; the run was abandoned"
                    + (" and left files behind" if left else ""),
           "timed_out": True, "left_behind": left}, EXIT_NEGATIVE, from_thread=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    _CTX["cmd"] = ("selftest" if "--selftest" in argv
                   else next((x for x in argv if x in ("run", "plan")), None))
    p = _Parser(prog="stage_repack.py",
                description="Build pre-repacked forges for the GRB test harness, one folder per "
                            "test step, through atk_repack.py. Harness contract v1.")
    p.add_argument("--selftest", action="store_true", help="synthetic forges and lanes, no game data")
    p.add_argument("command", nargs="?", choices=["run", "plan"])
    p.add_argument("spec", nargs="?", help="the lane's spec (tools/harness/<lane>.stage.json)")
    p.add_argument("--step", action="extend", nargs="+", metavar="NAME",
                   help="only these steps (default: every step of the spec)")
    p.add_argument("--lane", metavar="DIR",
                   help="write the outputs under DIR instead of the spec's lane (a dry run); "
                        "relative sources still resolve against the spec's lane")
    p.add_argument("--force", action="store_true",
                   help="rebuild a step whose <step>_repacked exists (replaced only once the new one is complete)")
    p.add_argument("--work", help="the work folder to create (default: a new temp folder)")
    p.add_argument("--keep-work", action="store_true", help="keep the work folder")
    p.add_argument("--no-forge-hash", action="store_true",
                   help="plan only: check the vanilla and ties_like forges are there, without hashing them")
    p.add_argument("--granted", help="echoed in the JSON; nothing here writes the install")
    p.add_argument("--max-seconds", type=float, default=3600,
                   help="give up after this long: exit 1, the JSON says what was left (default 3600; 0 = none)")
    p.add_argument("--atk", help="ATK folder (default: atk_bridge's search, $GRB_ATK)")
    p.add_argument("--oodle", help="oo2core_7_win64.dll or its folder (default: atk_repack's search)")
    p.add_argument("--mem-mb", type=int, default=1536, help="Job Object memory cap (0 = none)")
    a = p.parse_args(argv)
    _CTX["cmd"] = "selftest" if a.selftest else a.command
    _CTX["granted"] = a.granted

    if not (0 <= a.max_seconds <= threading.TIMEOUT_MAX):   # also false for NaN
        p.error(f"--max-seconds must be 0 (no bound) to {threading.TIMEOUT_MAX:.0f}")
    ar.memory_cap(a.mem_mb)
    if a.max_seconds:
        t = threading.Timer(a.max_seconds, _on_timeout, args=(a.max_seconds,))
        t.daemon = True
        t.start()
    try:
        if a.selftest:
            if a.command or a.spec or a.step or a.force or a.lane or a.no_forge_hash:
                raise Usage("--selftest takes no command, spec, --step, --lane, --force or "
                            "--no-forge-hash")
            res = selftest(a.atk, a.oodle, a.work, a.keep_work)
            n = len(res["failed"])
            if n:
                res["error"] = f"{n} of {len(res['checks'])} checks failed: " + "; ".join(res["failed"][:5])
            _emit(res, EXIT_NEGATIVE if n else EXIT_OK)
        if not a.command or not a.spec:
            raise Usage("need: run SPEC | plan SPEC | --selftest")
        if a.command == "plan":
            if a.keep_work:
                raise Usage("plan writes nothing: no --keep-work")
            res, code = plan_spec(a.spec, a.step, force=a.force, work=a.work, atk_dir=a.atk,
                                  lane=a.lane, hash_forges=not a.no_forge_hash)
        else:
            if a.no_forge_hash:
                raise Usage("--no-forge-hash is for plan only: a run always hashes its forges")
            res, code = run_spec(a.spec, a.step, force=a.force, work=a.work, keep_work=a.keep_work,
                                 atk_dir=a.atk, oodle=a.oodle, lane=a.lane)
        _emit(res, code)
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
