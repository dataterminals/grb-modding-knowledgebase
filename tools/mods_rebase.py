#!/usr/bin/env python3
"""
mods_rebase.py - put installed mods back on top of a game update's new vanilla forges.

A Steam update replaces GRB's *_patch_01 forges with new vanilla ones, and every mod that was
repacked into them is gone. The mods usually still exist as ATK unpack folders (what the GRB Mod
Manager 1.0.6 fills) or as a modded forge backup. This rebuilds "new vanilla + every mod", the
way they were packed before, without reverting anything the update changed.

    python mods_rebase.py forge     --old OLD.forge --modded DIR --new DIR --out DIR
                                    [--exclude-id 0x...]... [--plan PLAN.json] [--dry-run]
    python mods_rebase.py container --entry NAME --old OLD.forge --new NEW.forge
                                    --modded MODDED.forge --out OUT.data --work DIR
    python mods_rebase.py pack      --folder DIR --old OLD.data --out OUT.data
    python mods_rebase.py verify    FORGE FOLDER
  every command: [--oodle DLL] [--atk DIR] [--mem-mb N]

  OLD     the vanilla forge the mods were packed on (ATK's Backups\\ copy of a pre-update
          install is exactly that)
  NEW     the update's vanilla forge (`forge` wants it unpacked: atk_repack.py unpack)
  MODDED  the modded unpack folder (`forge`), or a modded forge (`container`)

forge - forge level, one file per entry ID. Every packable top-level file gets ATK's entry ID
  (a .data's first ClassID; 16 for .MetaFile, 145 for .PrefetchInfo). ATK's repack keeps the
  first file per ID in leading-number order; that is replayed on the modded folder, and a
  duplicate ID whose files share the lowest number is a "tie" (ATK's order is undefined there;
  the first by name is taken, as atk_repack --pin orders ties). A winner is "vanilla" when its
  bytes equal some entry of OLD, else "mod". The output folder holds NEW's file for every ID,
  except where the modded folder's winner was a mod file. Losers stay out, as ATK left them
  out. Nested container folders are not read: ATK's forge repack packs top-level files only.
  Repack the output with atk_repack.py.

container - record level, for a container both the update and the mods changed (GRB's
  DBContainerEntry_0X104634F921 and TEAMMATE_Template). Records of OLD, NEW and MODDED's
  container are compared by ClassID: mod-changed records take MODDED's version, mod-added
  records are appended, mod-removed records are left out, everything else is NEW's, in NEW's
  order. A record both the update and the mods touched stops the run. The folder handed to
  ATK's own DataFile.Serialize holds one "<n>_-_<name>.T<typeid>" file per record, so ATK's
  sort keeps that order; the old metadata is NEW's container's, as the GUI's repack over a
  fresh unpack. The result is read back and must hold exactly the planned records, in order.
  Drop it into the `forge` output in place of NEW's container file.

pack - ATK's container repack, headless: one container unpack folder (ATK's layout, e.g.
  ...\\Extracted\\DataPC_patch_01.forge\\Extracted\\23_-_TEAMMATE_Template.data\\) into a new
  .data, with the old metadata taken from --old (the container it replaces), as the GUI does.
  The result is read back and must hold exactly what ATK's selection picks from the folder
  (first file per ClassID by leading number), in order. Then drop it into the forge folder
  and repack the forge (atk_repack.py repack).

verify - is a repacked forge its folder, byte for byte, matched by ID? Stricter than
  forge_inspect --folder where names cannot pair: a file named without "_-_" packs with an
  empty entry name, which atk_repack's name-based check reports as NOT IN SYNC.

SAFETY: reads its inputs only. --out and --work must not exist, and atk_repack's guard refuses
them inside a GRB install or an ATK folder. Nothing here writes a game install.
Exit codes: 0 done / verified; 1 verify or read-back failed; 2 usage; 5 refused.
See meta/research-log.md (2026-12-05) for the run that rebased 184 mods onto build 25349072.
"""
import sys, os, struct, hashlib, json, shutil, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data_inspect as di
from forge_inspect import forge_entries

PACK = {".data", ".metafile", ".prefetchinfo", ".193", ".4090", ".4088", ".rawmip",
        ".deletedfilesmanifest", ".prefetchingmanifest"}
FIXED = {".metafile": 16, ".prefetchinfo": 145}
BAD_NAME = set('<>:"/\\|?*') | {chr(c) for c in range(32)}


class Usage(Exception):
    pass


class Refused(Exception):
    pass


def say(msg):
    print(msg, file=sys.stderr, flush=True)


def lp(p):
    p = os.path.abspath(p)
    return p if p.startswith("\\\\?\\") else "\\\\?\\" + p


def number(name):
    """ATK's sort key: the int before the first '_-_', else 0."""
    k = name.find("_-_")
    if k > 0:
        try:
            return int(name[:k])
        except ValueError:
            return 0
    return 0


def sha_file(path, algo="sha1"):
    h = hashlib.new(algo)
    with open(lp(path), "rb") as f:
        while True:
            b = f.read(16 << 20)
            if not b:
                return h.hexdigest()
            h.update(b)


class Ids:
    """ATK's entry ID of a packable file. Decodes only as much of a .data as it takes."""

    def __init__(self, oodle):
        self.oodle = oodle

    def first_class_id(self, path):
        with open(lp(path), "rb") as f:
            b = f.read(1 << 20)
            _meta, off, _ = di.read_cfd(b, 0, self.oodle)          # metadata descriptor
            if struct.unpack_from("<Q", b, off)[0] != di.MAGIC:
                raise ValueError(f"{path}: no files descriptor")
            o = off + 8 + 2 + 1 + 4
            nblocks, = struct.unpack_from("<i", b, o); o += 4
            infos = [struct.unpack_from("<ii", b, o + 8 * k) for k in range(nblocks)]
            o += 8 * nblocks
            out = bytearray()
            for un, cn in infos:
                if o + 4 + cn > len(b):
                    b += f.read(max(o + 4 + cn - len(b), 1 << 22))
                o += 4
                blk = b[o:o + cn]; o += cn
                out += blk if un == cn else self.oodle.decompress(blk, un)
                if len(out) >= 12:
                    _tid, _ln, slen = struct.unpack_from("<Iii", out, 0)
                    h = 12 + slen
                    if len(out) >= h + 8:
                        hl = di.header_len(out, h)
                        if len(out) >= h + hl + 8:
                            return struct.unpack_from("<Q", out, h + hl)[0]
        raise ValueError(f"{path}: could not reach the first ClassID")

    def __call__(self, path):
        ext = os.path.splitext(path)[1].lower()
        if ext in FIXED:
            return FIXED[ext]
        if ext != ".data":
            raise ValueError(f"{path}: no ID reader for {ext} files")
        return self.first_class_id(path)


def listing(folder):
    return sorted(n for n in os.listdir(lp(folder))
                  if os.path.isfile(os.path.join(lp(folder), n))
                  and os.path.splitext(n)[1].lower() in PACK)


def forge_hashes(path):
    out = {}
    with open(path, "rb") as f:
        for fid, _e, name, off, ln in forge_entries(path):
            f.seek(off)
            out[fid] = (name, ln, hashlib.sha1(f.read(ln)).hexdigest())
    return out


def guard(path, atk_dir, tree=True):
    """Refuse an output inside a GRB install or an ATK folder (atk_repack's guard), or one
    that already exists."""
    import atk_repack as ar
    try:
        ar.guard_output(path, atk_dir, tree=tree)
    except ar.Fail as e:
        raise Refused(str(e))
    if os.path.exists(path):
        raise Refused(f"refused: {path} exists")


def oodle_for(near, explicit):
    """Oodle from --oodle, else beside `near`, else from any GRB install on this machine."""
    cands = [di.find_oodle(near, explicit)]
    if not explicit:
        try:
            import atk_bridge as ab
            cands += [os.path.join(d, "oo2core_7_win64.dll") for d in ab.candidate_grb_installs()]
        except Exception:                        # noqa: BLE001 - the search is best effort
            pass
    for p in cands:
        if p and os.path.isfile(p):
            o = di.Oodle(p)
            if o.ok:
                return o, p
    raise Usage("no Oodle DLL (oo2core_7_win64.dll); pass --oodle")


# ---------------------------------------------------------------- forge
def cmd_forge(o):
    old, modded, new, out = o["--old"], o["--modded"], o["--new"], o["--out"]
    dry = o.get("--dry-run")
    if not dry:
        guard(out, o.get("--atk"))
    if o.get("--plan"):                          # a file we write, dry run or not
        guard(o["--plan"], o.get("--atk"), tree=False)
    oodle, _ = oodle_for(old, o.get("--oodle"))
    ids = Ids(oodle)
    excl = set(o.get("--exclude-id", []))
    pre = forge_hashes(old)
    pre_sizes = {e[1] for e in pre.values()}
    pre_set = {(e[1], e[2]) for e in pre.values()}

    mfiles = listing(modded)
    say(f"reading IDs of {len(mfiles)} files in {modded}")
    by_id = collections.defaultdict(list)
    for n in mfiles:
        by_id[ids(os.path.join(modded, n))].append(n)
    win, ties, losers = {}, [], []
    for fid, ns in by_id.items():
        ns = sorted(ns, key=number)                       # stable over the name-sorted listing
        low = [n for n in ns if number(n) == number(ns[0])]
        if len(low) > 1:
            same = len({sha_file(os.path.join(modded, n)) for n in low}) == 1
            ties.append({"id": hex(fid), "files": low, "identical_bytes": same, "taken": ns[0]})
        win[fid] = ns[0]
        losers += [{"id": hex(fid), "file": n, "lost_to": ns[0]} for n in ns[1:]]
    # vanilla or mod, by bytes against every OLD entry (not by ID: robust to any entry whose
    # index ID is not the ClassID its file is keyed by)
    cls = {}
    for fid, n in win.items():
        p = os.path.join(modded, n)
        sz = os.path.getsize(lp(p))
        cls[fid] = "vanilla" if sz in pre_sizes and (sz, sha_file(p)) in pre_set else "mod"

    nfiles = listing(new)
    nby = collections.defaultdict(list)
    for n in nfiles:
        nby[ids(os.path.join(new, n))].append(n)
    plan = {fid: (new, ns[0], "new-vanilla") for fid, ns in nby.items()}
    replacing, added = [], []
    for fid, n in win.items():
        if fid in excl or cls[fid] != "mod":
            continue
        if fid in plan:
            replacing.append({"id": hex(fid), "new_file": plan[fid][1], "mod_file": n})
        else:
            added.append(n)
        plan[fid] = (modded, n, "mod")
    names = collections.Counter(n.lower() for _s, n, _w in plan.values())   # NTFS ignores case
    clashes = sorted(n for n, c in names.items() if c > 1)
    rep = {"modded_files": len(mfiles), "modded_ids": len(win), "modded_losers": losers,
           "modded_ties": ties, "new_files": len(nfiles),
           "new_duplicate_ids": {hex(k): v for k, v in nby.items() if len(v) > 1},
           "mod_winners": sum(v == "mod" for v in cls.values()),
           "mods_replacing_new_vanilla": replacing, "mods_added": len(added),
           "excluded_ids": [hex(x) for x in sorted(excl)], "file_name_clashes": clashes,
           "out_entries": len(plan)}
    if o.get("--plan"):
        full = dict(rep, plan={hex(k): list(v) for k, v in plan.items()})
        with open(o["--plan"], "x", encoding="utf-8") as fh:
            json.dump(full, fh, indent=1)
    if clashes:
        raise Refused(f"refused: {len(clashes)} file name(s) would collide in the output: {clashes[:5]}")
    if not dry:
        os.makedirs(out)
        for k, (src, n, _w) in enumerate(plan.values(), 1):
            shutil.copyfile(lp(os.path.join(src, n)), lp(os.path.join(out, n)))
            if k % 500 == 0:
                say(f"  copied {k}/{len(plan)}")
        rep["out"] = out
    print(json.dumps({k: (v if not isinstance(v, list) or len(v) <= 8 else
                          {"count": len(v), "first": v[:8]}) for k, v in rep.items()}, indent=1))
    return 0


# ---------------------------------------------------------------- container
def _same(a, b):
    return (a.payload, a.header, a.name, a.type_id) == (b.payload, b.header, b.name, b.type_id)


def cmd_container(o):
    import db_patch as dp
    ent, out, work = o["--entry"], o["--out"], o["--work"]
    guard(work, o.get("--atk"))
    guard(out, o.get("--atk"))
    guard(out + ".partial", o.get("--atk"))
    _oo, oo_path = oodle_for(o["--old"], o.get("--oodle"))
    old = dp.records(o["--old"], ent, oo_path)
    new = dp.records(o["--new"], ent, oo_path)
    mod = dp.records(o["--modded"], ent, oo_path)
    changed = [c for c in mod if c in old and not _same(old[c], mod[c])]
    added = [c for c in mod if c not in old]
    removed = [c for c in old if c not in mod]
    upd = ({c for c in new if c in old and not _same(old[c], new[c])}
           | (set(new) - set(old)) | (set(old) - set(new)))
    clash = sorted(set(changed + added + removed) & upd)
    rep = {"entry": ent, "old": len(old), "new": len(new), "modded": len(mod),
           "mod_changed": len(changed), "mod_added": len(added), "mod_removed": len(removed),
           "update_touched": len(upd), "clash": [hex(c) for c in clash]}
    say(json.dumps(rep))
    if clash:
        raise Refused(f"refused: {len(clash)} record(s) changed by both the update and the mods: "
                      f"{rep['clash'][:8]}")
    rem, chg = set(removed), set(changed)
    order = [mod[c] if c in chg else r for c, r in new.items() if c not in rem]
    order += [mod[c] for c in added]

    folder = os.path.join(work, "folder")
    os.makedirs(lp(folder))
    for i, r in enumerate(order):
        nm = r.name or "unnamed"                 # ATK maps "unnamed" back to an empty name
        if any(ch in BAD_NAME for ch in nm):
            raise Refused(f"refused: record name {nm!r} cannot be a file name")
        # a trailing space or dot is safe: the extension follows, and ATK reads the name back
        # with GetFileNameWithoutExtension
        with open(lp(os.path.join(folder, f"{i}_-_{nm}.T{r.type_id:08X}")), "wb") as fh:
            fh.write(r.header + r.payload)
    new_data = os.path.join(work, "new_vanilla.data")
    with open(lp(new_data), "wb") as fh:
        fh.write(dp._forge_entry(o["--new"], ent))

    partial = out + ".partial"
    atk_serialize(folder, new_data, partial, o.get("--atk"), oo_path)
    got = dp.container(partial, ent, oo_path)
    ok = len(got) == len(order) and all(
        (x.payload, x.header, x.name, x.type_id) == (y.payload, y.header, y.name, y.type_id)
        for x, y in zip(got, order))
    rep.update(records_out=len(got), records_match_plan_in_order=ok)
    if not ok:
        print(json.dumps(rep, indent=1))
        say(f"read-back failed; {partial} left for inspection")
        return 1
    os.rename(partial, out)
    rep.update(out=out, out_bytes=os.path.getsize(out), out_sha256=sha_file(out, "sha256").upper(),
               first_record=f"0x{di.class_id(got[0]):x} {got[0].name}")
    print(json.dumps(rep, indent=1))
    return 0


# ---------------------------------------------------------------- pack
def atk_serialize(folder, old_data, partial, atk_dir, oo_path):
    """Write `partial` from container folder `folder` with ATK's own DataFile.Serialize,
    taking the old metadata (signature blocks) from `old_data`, as the GUI does."""
    import atk_repack as ar
    import atk_bridge as ab
    atk = ar.Atk(atk_dir, oo_path)
    import clr
    from System import Array, Type, Boolean, String
    from System.IO import Stream, BinaryReader, MemoryStream, File, FileStream, FileMode, FileAccess, FileShare
    DF = ab.T("AnvilToolkit.FileTypes.AnvilNext.Containers.DataFile")
    MD = ab.T("AnvilToolkit.FileTypes.AnvilNext.Containers.Data.MetaData")
    df = atk.System.Activator.CreateInstance(DF, [atk.game])
    br = BinaryReader(MemoryStream(File.ReadAllBytes(os.path.abspath(old_data))))
    old_meta = DF.GetMethod("GetMetaData").Invoke(df, [br])
    br.Close()
    if old_meta is None:
        raise SystemExit(f"ATK could not read the metadata of {old_data}")
    ser = DF.GetMethod("Serialize", Array[Type]([clr.GetClrType(Stream), clr.GetClrType(String), MD,
                                                 clr.GetClrType(Boolean)]))
    fs = FileStream(os.path.abspath(partial), FileMode.CreateNew, FileAccess.Write, FileShare.Read)
    try:
        res = ser.Invoke(df, [fs, os.path.abspath(folder), old_meta, False])
    finally:
        fs.Close()
    log = atk.take_log()
    if bool(res.Item1) or "Finished repacking" not in str(res.Item2):
        raise SystemExit("ATK's DataFile.Serialize failed:\n" + log[-2000:])


def cmd_pack(o):
    """Repack one container's unpack folder (ATK's layout) into a new .data."""
    import db_patch as dp
    folder, old, out = o["--folder"], o["--old"], o["--out"]
    guard(out, o.get("--atk"), tree=False)
    guard(out + ".partial", o.get("--atk"), tree=False)
    _oo, oo_path = oodle_for(old, o.get("--oodle"))
    picked, files = dp.atk_selection(folder)
    order = list(picked.values())
    say(f"packing {len(order):,} records ({len(files) - len(order)} lose to an earlier file) "
        f"from {folder}")
    partial = out + ".partial"
    atk_serialize(folder, old, partial, o.get("--atk"), oo_path)
    got = dp.container(partial, "", oo_path)
    ok = len(got) == len(order) and all(
        (x.payload, x.header, x.name, x.type_id) == (y.payload, y.header, y.name, y.type_id)
        for x, y in zip(got, order))
    if not ok:
        say(f"read-back does not match the folder's selection; {partial} left for inspection")
        return 1
    os.rename(partial, out)
    print(json.dumps({"out": out, "records": len(got), "lost_to_earlier_file": len(files) - len(order),
                      "out_bytes": os.path.getsize(out), "first_record": f"0x{di.class_id(got[0]):x} {got[0].name}",
                      "read_back_matches_folder": True}, indent=1))
    return 0


# ---------------------------------------------------------------- verify
def cmd_verify(forge, folder, o):
    oodle, _ = oodle_for(forge, o.get("--oodle"))
    ids = Ids(oodle)
    ent = collections.defaultdict(list)
    with open(forge, "rb") as f:
        for fid, _e, name, off, ln in forge_entries(forge):
            f.seek(off)
            h, left = hashlib.sha256(), ln
            while left:
                b = f.read(min(left, 16 << 20)); h.update(b); left -= len(b)
            ent[fid].append((name, ln, h.hexdigest()))
    dup = [hex(k) for k, v in ent.items() if len(v) > 1]
    files = listing(folder)
    seen, bad, missing, unnamed = set(), [], [], 0
    for n in files:
        p = os.path.join(folder, n)
        fid = ids(p)
        if fid not in ent:
            missing.append(n); continue
        if fid in seen:
            bad.append((n, "a second file with this ID")); continue
        name, ln, h = ent[fid][0]
        if os.path.getsize(lp(p)) != ln or sha_file(p, "sha256") != h:
            bad.append((n, "bytes")); continue
        unnamed += name != os.path.splitext(n)[0].split("_-_", 1)[-1]
        seen.add(fid)
    extra = [hex(k) for k in ent if k not in seen]
    ok = not (dup or bad or missing or extra) and len(seen) == len(files)
    print(f"forge entries {sum(len(v) for v in ent.values()):,} | folder files {len(files):,} | "
          f"matched by ID and bytes {len(seen):,} | entry name differs from the file's {unnamed}")
    print(f"duplicate IDs in the forge {len(dup)} | bytes differ {len(bad)} | file ID not in the "
          f"forge {len(missing)} | forge entries with no file {len(extra)}")
    for x in (dup[:5] + bad[:5] + missing[:5] + extra[:5]):
        print("   ", x)
    print("VERIFIED - the forge is the folder, byte for byte, by ID" if ok else "NOT VERIFIED")
    return 0 if ok else 1


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 0 if argv else 2
    cmd, rest = argv[0], argv[1:]
    o, pos, i = {"--exclude-id": []}, [], 0
    while i < len(rest):
        a = rest[i]
        if a == "--exclude-id":
            o[a].append(int(rest[i + 1], 16)); i += 2
        elif a == "--dry-run":
            o[a] = True; i += 1
        elif a in ("--old", "--modded", "--new", "--out", "--plan", "--entry", "--work",
                   "--folder", "--oodle", "--atk", "--mem-mb"):
            o[a] = rest[i + 1]; i += 2
        elif a.startswith("--"):
            raise Usage(f"unknown flag {a}")
        else:
            pos.append(a); i += 1
    import atk_repack as ar
    ar.memory_cap(int(o.get("--mem-mb", 6144)))
    if cmd == "forge":
        for k in ("--old", "--modded", "--new", "--out"):
            if k not in o:
                raise Usage(f"forge needs {k}")
        return cmd_forge(o)
    if cmd == "container":
        for k in ("--entry", "--old", "--new", "--modded", "--out", "--work"):
            if k not in o:
                raise Usage(f"container needs {k}")
        return cmd_container(o)
    if cmd == "pack":
        for k in ("--folder", "--old", "--out"):
            if k not in o:
                raise Usage(f"pack needs {k}")
        return cmd_pack(o)
    if cmd == "verify":
        if len(pos) != 2:
            raise Usage("verify FORGE FOLDER")
        return cmd_verify(pos[0], pos[1], o)
    raise Usage(f"unknown command {cmd}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        sys.exit(main(sys.argv[1:]))
    except Usage as e:
        print(f"usage error: {e}", file=sys.stderr); sys.exit(2)
    except Refused as e:
        print(str(e), file=sys.stderr); sys.exit(5)
