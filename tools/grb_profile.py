#!/usr/bin/env python3
"""
grb_profile.py - switch a GRB install between stored, hash-checked sets of patch forges
("profiles"), e.g. a vanilla set for the test harness and a modded set for play.

    python grb_profile.py list                      [--profiles DIR]
    python grb_profile.py status                    [--install DIR] [--profiles DIR] [--json]
    python grb_profile.py verify  <profile>         [--profiles DIR]
    python grb_profile.py switch  <profile>         [--install DIR] [--profiles DIR] [--dry-run]
    python grb_profile.py save    <profile>         [--install DIR] [--profiles DIR]
                                                    [--forges NAME,NAME,...] [--from DIR]

A profile is a folder <profiles>\\<name>\\ holding whole forges plus SHA256SUMS.txt
("<sha256> *<file name>", one line per forge). Every profile must list the same forge
names: that list is the "managed set", the only files this tool ever writes in the install.
Default --profiles is D:\\GRB_Profiles; default --install is $GRB_INSTALL, else the first GRB
install atk_bridge finds. Every command that acts on an install prints which one.

SAFETY - what `switch` will and won't do:
  - It refuses while GRB.exe, GRB_vulkan.exe or AnvilToolkit.exe runs (or when tasklist fails),
    and checks again before every rename. Steam and Ubisoft Connect are not checked: they
    always run, and they write forges only during a game update, which the stat check before
    each rename and the final status catch.
  - One switch at a time: it takes <profiles>\\switch.lock (created exclusively) before its
    first check of the install, and holds it to the end.
  - Before writing anything it hashes every managed forge in the install. A live forge is
    only ever replaced when its exact bytes are STORED in some profile: the stored file must
    exist, have the live size, not be the live file itself (no links), and hash to the listed
    value (the hash is cached in <profile>\\verified.json, keyed by size, mtime and file ID,
    and redone when any of them changed). A live forge that is in no profile (a harness test's put-in, a Steam
    update, a hand repack) stops the switch before anything is written. Save it first (`save`).
  - Each forge is copied to "<forge>.profile-partial" beside the live one (created exclusively,
    never through a link), fsync'd, read back and hashed, and only then renamed over the live
    forge (os.replace, same volume, atomic; a plain rename, which cannot overwrite, when no
    live forge existed). The fsync is what puts the bytes on disk before the rename; the
    read-back may still come from the OS cache. A partial left by anything else makes it refuse.
  - Just before each rename it checks that the game and ATK are not running, then that the
    live forge has the size, mtime and file ID it had when it was hashed.
  - Free space is checked before each copy (target size + 1 GiB); forges that shrink go first.
  - If a copy fails (disk full, read error, Ctrl-C) its own partial is removed (it counts as
    its own from the moment the file is created) and the failure logged; the forges already switched stay switched, and every live forge still matches a
    profile, so the next run can finish or reverse it.
  - It touches no other file in the install. Every switch is logged to <profiles>\\switch-log.txt.
`save` copies the install's managed forges into a NEW profile folder; it refuses if the folder
exists, and removes its own half-written folder if a copy fails. `save --from DIR` takes them
from DIR instead: a modding workspace whose forges were repacked there, never in the install
(D:\\GRB_Profiles\\workspace on SylDesk). Then `switch` puts the new profile live. `status`/`verify` only read
(`verify` refreshes verified.json).

Exit codes: 0 done / install is on one profile; 1 a check failed, or `status` found the
install mixed, incomplete or unknown; 2 usage; 5 refused, nothing written (GRB running, a live
forge not stored anywhere, no space, a stale partial, another switch running).
"""
import os, sys, json, time, hashlib, shutil, subprocess, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

DEFAULT_PROFILES = r"D:\GRB_Profiles"
SUMS = "SHA256SUMS.txt"
STAMP = "verified.json"
PARTIAL = ".profile-partial"
LOCK = "switch.lock"
MARGIN = 1 << 30
NAME_OK = re.compile(r"^DataPC[\w\-]*\.forge$", re.I)
GAME_EXES = ("GRB.exe", "GRB_vulkan.exe", "AnvilToolkit.exe")   # the game, and ATK (it writes forges)
RESERVED = {"unknown", "mixed", "incomplete"}


class Refused(Exception):
    pass


class Usage(Exception):
    pass


def say(msg):
    print(msg, file=sys.stderr, flush=True)


def sha256(path, progress=None):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(16 << 20)
            if not b:
                break
            h.update(b)
            n += len(b)
            if progress and n >= (2 << 30) and n % (2 << 30) < (16 << 20):
                say(f"    {progress}: {n / 2**30:.0f} GiB hashed")
    return h.hexdigest().upper()


def default_install():
    if os.environ.get("GRB_INSTALL"):
        return os.environ["GRB_INSTALL"]
    import atk_bridge as ab
    c = ab.candidate_grb_installs()
    if not c:
        raise Usage("no GRB install found; pass --install")
    return c[0]


def game_running():
    """Which of GAME_EXES run. A tasklist that fails counts as running: refuse, don't guess."""
    out = []
    for exe in GAME_EXES:
        try:
            r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe}", "/FO", "CSV", "/NH"],
                               capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as e:
            return [f"(tasklist failed: {e})"]
        if r.returncode != 0:
            return [f"(tasklist exited {r.returncode})"]
        if exe.lower() in r.stdout.lower():
            out.append(exe)
    return out


def inside(path, root):
    p, r = os.path.normcase(os.path.realpath(path)), os.path.normcase(os.path.realpath(root))
    return p == r or p.startswith(r.rstrip("\\/") + os.sep)


def load_profiles(pdir):
    """name -> {forge name: sha256}; raises if a list is malformed or the managed sets differ."""
    if not os.path.isdir(pdir):
        raise Usage(f"no profiles folder: {pdir}")
    profs = {}
    for name in sorted(os.listdir(pdir)):
        d = os.path.join(pdir, name)
        s = os.path.join(d, SUMS)
        if not (os.path.isdir(d) and os.path.isfile(s)):
            continue
        sums, seen = {}, set()
        for line in open(s, encoding="ascii"):
            line = line.strip()
            if not line:
                continue
            h, _, fn = line.partition(" ")
            fn = fn.lstrip("*")
            if not NAME_OK.match(fn) or not re.fullmatch(r"[0-9a-fA-F]{64}", h):
                raise Usage(f"{s}: bad line {line!r}")
            if fn.lower() in seen:
                raise Usage(f"{s}: {fn} is listed twice")
            seen.add(fn.lower())
            sums[fn] = h.upper()
        profs[name] = sums
    if not profs:
        raise Usage(f"no profiles (folders with {SUMS}) in {pdir}")
    sets = {frozenset(v) for v in profs.values()}
    if len(sets) != 1:
        raise Usage("profiles disagree on which forges they hold: " +
                    "; ".join(f"{k}: {sorted(v)}" for k, v in profs.items()))
    return profs


def managed(profs):
    return sorted(next(iter(profs.values())))


def stored_hash(pdir, prof, fn, profs):
    """The hash of the stored copy, from verified.json when its size and mtime still match,
    else computed now (and cached). None if the file is missing."""
    p = os.path.join(pdir, prof, fn)
    if not os.path.isfile(p):
        return None
    st = os.stat(p)
    sp = os.path.join(pdir, prof, STAMP)
    stamps = {}
    if os.path.isfile(sp):
        try:
            stamps = json.load(open(sp, encoding="utf-8"))
        except ValueError:
            stamps = {}
    e = stamps.get(fn)
    if e and (e.get("size"), e.get("mtime"), e.get("ino")) == (st.st_size, st.st_mtime_ns, st.st_ino):
        return e["sha256"]
    h = sha256(p, progress=f"{prof}\\{fn}")
    stamps[fn] = {"size": st.st_size, "mtime": st.st_mtime_ns, "ino": st.st_ino, "sha256": h}
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(stamps, fh, indent=1)
    return h


def identify(install, profs):
    """forge -> dict(path, exists, size, mtime, sha256, matches=[profile names whose LIST
    has this hash])."""
    out = {}
    for fn in managed(profs):
        p = os.path.join(install, fn)
        e = {"path": p, "exists": os.path.isfile(p)}
        if e["exists"]:
            st = os.stat(p)
            e.update(size=st.st_size, mtime=st.st_mtime_ns, ino=st.st_ino)
            e["sha256"] = sha256(p, progress=fn)
            e["matches"] = [k for k, v in profs.items() if v[fn] == e["sha256"]]
        else:
            e["matches"] = []
        out[fn] = e
    return out


def state_name(ident):
    if any(e["exists"] and not e["matches"] for e in ident.values()):
        return "unknown"
    if any(not e["exists"] for e in ident.values()):
        return "incomplete"
    names = None
    for e in ident.values():
        names = set(e["matches"]) if names is None else names & set(e["matches"])
    if names:
        return "/".join(sorted(names))
    return "mixed"


def cmd_list(pdir):
    profs = load_profiles(pdir)
    for k, v in profs.items():
        d = os.path.join(pdir, k)
        size = sum(os.path.getsize(os.path.join(d, f)) for f in v if os.path.isfile(os.path.join(d, f)))
        print(f"{k:12} {len(v)} forges, {size / 2**30:.2f} GiB  ({d})")
    return 0


def cmd_status(install, pdir, as_json):
    profs = load_profiles(pdir)
    ident = identify(install, profs)
    st = state_name(ident)
    if as_json:
        print(json.dumps({"install": install, "state": st,
                          "forges": {k: {x: v.get(x) for x in ("exists", "size", "sha256", "matches")}
                                     for k, v in ident.items()}}, indent=1))
    else:
        print(f"install: {install}")
        for fn, e in ident.items():
            tag = ", ".join(e["matches"]) or ("MISSING" if not e["exists"] else "UNKNOWN - in no profile")
            print(f"  {fn:55} {e.get('size', 0):>15,}  {e.get('sha256', '-')[:8]}...  {tag}")
        print(f"install state: {st}")
    return 0 if st in profs or any(p in profs for p in st.split("/")) else 1


def cmd_verify(name, pdir):
    profs = load_profiles(pdir)
    if name not in profs:
        raise Usage(f"no profile {name!r}; have {sorted(profs)}")
    sp = os.path.join(pdir, name, STAMP)
    if os.path.isfile(sp):
        os.remove(sp)                            # verify always hashes from scratch
    bad = 0
    for fn, h in profs[name].items():
        got = stored_hash(pdir, name, fn, profs) or "MISSING"
        ok = got == h
        bad += not ok
        print(f"  {'OK ' if ok else 'BAD'} {fn}  {got[:8]}...")
    print(f"profile {name}: {'all forges match' if not bad else f'{bad} forge(s) do NOT match'}")
    return 0 if not bad else 1


def log_line(pdir, text):
    with open(os.path.join(pdir, "switch-log.txt"), "a", encoding="utf-8") as fh:
        fh.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")


def is_stored(pdir, prof, fn, live, profs):
    """True when profile `prof` really holds the live forge's bytes."""
    p = os.path.join(pdir, prof, fn)
    if not os.path.isfile(p) or os.path.getsize(p) != live["size"]:
        return False
    if os.path.samefile(p, live["path"]):
        return False
    return stored_hash(pdir, prof, fn, profs) == live["sha256"]


def copy_new(src, part, created=None):
    """Copy src to a NEW file `part` (never through an existing name or link), fsync'd to
    disk before it returns. `created()` is called the moment `part` exists, so a caller
    that fails mid-copy knows the partial is its own to remove."""
    with open(src, "rb") as fi:
        fo = open(part, "xb")
        if created:
            created()
        with fo:
            shutil.copyfileobj(fi, fo, 16 << 20)
            fo.flush()
            os.fsync(fo.fileno())


def take_lock(pdir, install, name):
    lock = os.path.join(pdir, LOCK)
    try:
        lfd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise Refused(f"refused: {lock} exists - another switch is running, or one crashed "
                      "(then delete the lock by hand)")
    os.write(lfd, f"{os.getpid()} {time.ctime()} {install} -> {name}\n".encode())
    os.close(lfd)
    return lock


def cmd_switch(name, install, pdir, dry):
    profs = load_profiles(pdir)
    if name not in profs:
        raise Usage(f"no profile {name!r}; have {sorted(profs)}")
    if inside(pdir, install) or inside(install, pdir):
        raise Refused(f"refused: the profiles folder {pdir} and the install {install} overlap")
    if not os.path.isfile(os.path.join(install, "GRB.exe")):
        raise Usage(f"{install} has no GRB.exe")
    say(f"install: {install}")
    run = game_running()
    if run:
        raise Refused(f"refused: {', '.join(run)} is running; close it first")
    lock = None if dry else take_lock(pdir, install, name)   # before any check that it guards
    try:
        return _switch(name, install, pdir, dry, profs)
    finally:
        if lock and os.path.exists(lock):
            os.remove(lock)


def _switch(name, install, pdir, dry, profs):
    target = profs[name]
    for fn in target:
        part = os.path.join(install, fn + PARTIAL)
        if os.path.lexists(part):
            raise Refused(f"refused: a stale {part} is in the way; inspect it and delete it by hand")
    say(f"hashing the install's {len(target)} managed forges ...")
    ident = identify(install, profs)
    unknown = [fn for fn, e in ident.items() if e["exists"] and not e["matches"]]
    if unknown:
        raise Refused("refused, nothing written: these live forges match no stored profile and "
                      "would be lost: " + ", ".join(unknown) +
                      ". Save them first (grb_profile.py save <name>) or put them back by hand.")
    todo = [fn for fn in target if ident[fn].get("sha256") != target[fn]]
    for fn in todo:                               # the live bytes must really be stored
        e = ident[fn]
        if e["exists"] and not any(is_stored(pdir, k, fn, e, profs) for k in e["matches"]):
            raise Refused(f"refused, nothing written: live {fn} is listed in "
                          f"{', '.join(e['matches'])} but no stored copy holds its bytes "
                          "(missing, resized, a link to the live file, or changed). "
                          "Run grb_profile.py verify, or save it first.")
    for fn in todo:                               # and the target's copy must be what it says
        if stored_hash(pdir, name, fn, profs) != target[fn]:
            raise Refused(f"refused, nothing written: the stored {name}\\{fn} does not hash to "
                          "its SHA256SUMS line; run grb_profile.py verify " + name)
    todo.sort(key=lambda fn: os.path.getsize(os.path.join(pdir, name, fn)) - ident[fn].get("size", 0))
    before = state_name(ident)
    if not todo:
        print(f"install {install} is already on profile {name}")
        return 0
    free = shutil.disk_usage(install).free
    for fn in todo:                               # simulate the space, in order
        need = os.path.getsize(os.path.join(pdir, name, fn))
        if free < need + MARGIN:
            raise Refused(f"refused, nothing written: {fn} needs {need / 2**30:.1f} GiB + 1 GiB free "
                          f"on the install's drive at that step; {free / 2**30:.1f} GiB would be free")
        free -= need - ident[fn].get("size", 0)
    plan = [f"{fn}: {('/'.join(ident[fn]['matches']) or 'missing')} -> {name}" for fn in todo]
    if dry:
        print(f"dry run on {install}; would switch:\n  " + "\n  ".join(plan))
        return 0

    log_line(pdir, f"switch {install}: {before} -> {name}: start; " + "; ".join(plan))
    for fn in todo:
        src, dst = os.path.join(pdir, name, fn), os.path.join(install, fn)
        part = dst + PARTIAL
        need = os.path.getsize(src)
        if shutil.disk_usage(install).free < need + MARGIN:
            log_line(pdir, f"switch -> {name}: STOPPED before {fn}: not enough free space")
            print(f"STOPPED before {fn}: not enough free space now; forges done so far stay switched")
            return 1
        say(f"copying {fn} ({need / 2**30:.2f} GiB) ...")
        made = []
        try:
            copy_new(src, part, created=lambda: made.append(True))   # ours from the first byte
            got = sha256(part, progress=fn + PARTIAL)
            if got != target[fn]:
                raise RuntimeError(f"the copy hashed {got[:8]}..., want {target[fn][:8]}...")
            run = game_running()                 # before the last stat, not inside its window
            if run:
                raise RuntimeError(f"{', '.join(run)} started while this ran")
            e = ident[fn]
            if e["exists"]:
                st = os.stat(dst)
                if (st.st_size, st.st_mtime_ns, st.st_ino) != (e["size"], e["mtime"], e["ino"]):
                    raise RuntimeError("the live forge changed while this ran")
                os.replace(part, dst)
            else:
                os.rename(part, dst)             # fails, rather than overwrite, if one appeared
            made.clear()
        except BaseException as ex:              # incl. Ctrl-C: remove our own partial
            if made and os.path.lexists(part):
                os.remove(part)
            log_line(pdir, f"switch -> {name}: ABORTED at {fn}: {ex!r}")
            print(f"ABORTED at {fn}: {ex}. That live forge was left as it was; "
                  "forges done before it stay switched.")
            if not isinstance(ex, Exception):
                raise
            return 1
        log_line(pdir, f"switch -> {name}: {fn} done ({got[:8]}...)")
    after = state_name(identify(install, profs))
    log_line(pdir, f"switch {install}: {before} -> {name}: finished, install state {after}")
    print(f"install {install} state: {after}")
    return 0 if name in after.split("/") else 1


def cmd_save(name, install, pdir, forges, from_dir=None):
    if not re.fullmatch(r"[\w\-]+", name):
        raise Usage("profile names are letters, digits, _ and -")
    if name.lower() in RESERVED:
        raise Usage(f"{name!r} is a state name status prints; pick another profile name")
    d = os.path.join(pdir, name)
    if os.path.lexists(d):
        raise Refused(f"refused: {d} exists")
    if inside(pdir, install) or inside(install, pdir):
        raise Refused(f"refused: the profiles folder {pdir} and the install {install} overlap")
    existing = None
    try:
        existing = managed(load_profiles(pdir))
    except Usage:
        existing = None                          # no profiles yet
    names = forges.split(",") if forges else existing
    if not names:
        raise Usage("no profiles exist yet: name the forges with --forges")
    if existing and sorted(n.lower() for n in names) != sorted(n.lower() for n in existing):
        raise Usage(f"--forges must be the managed set the other profiles hold: {existing}")
    if existing:
        names = existing
    if len({n.lower() for n in names}) != len(names):
        raise Usage("a forge is named twice")
    source = from_dir or install
    if from_dir and (inside(from_dir, install) or inside(install, from_dir)):
        raise Refused(f"refused: --from {from_dir} overlaps the install; save from the install without --from")
    if from_dir and inside(d, from_dir):
        raise Refused(f"refused: the new profile {d} would sit inside --from {from_dir}")
    for fn in names:
        if not NAME_OK.match(fn) or not os.path.isfile(os.path.join(source, fn)):
            raise Usage(f"not a forge in {source}: {fn}")
    run = game_running()
    if run:
        raise Refused(f"refused: {', '.join(run)} is running")
    need = sum(os.path.getsize(os.path.join(source, fn)) for fn in names)
    os.makedirs(pdir, exist_ok=True)
    if shutil.disk_usage(pdir).free < need + MARGIN:
        raise Refused(f"refused: saving needs {need / 2**30:.1f} GiB + 1 GiB free beside {pdir}")
    say(f"saving from: {source}")
    os.makedirs(d)
    lines = []
    try:
        for fn in names:
            src = os.path.join(source, fn)
            h0 = sha256(src, progress=fn)
            copy_new(src, os.path.join(d, fn))
            h1 = sha256(os.path.join(d, fn), progress=fn + " copy")
            if h0 != h1 or sha256(src) != h0:
                raise RuntimeError(f"{fn} changed during the copy")
            lines.append(f"{h1.lower()} *{fn}")
    except BaseException as ex:
        shutil.rmtree(d, ignore_errors=True)     # our own, new, half-written folder
        print(f"save {name} failed ({ex}); nothing kept")
        if not isinstance(ex, Exception):
            raise
        return 1
    with open(os.path.join(d, SUMS), "w", encoding="ascii", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    log_line(pdir, f"save {name} from {source}: {', '.join(names)}")
    print(f"saved profile {name}: {len(names)} forges in {d}")
    return 0


def main(argv):
    args, opts = [], {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--install", "--profiles", "--forges", "--from"):
            if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
                raise Usage(f"{a} needs a value")
            opts[a] = argv[i + 1]; i += 2
        elif a in ("--json", "--dry-run"):
            opts[a] = True; i += 1
        elif a in ("-h", "--help"):
            print(__doc__); return 0
        elif a.startswith("--"):
            raise Usage(f"unknown flag {a}")
        else:
            args.append(a); i += 1
    if not args:
        print(__doc__.split("A profile is")[0].strip()); return 2
    cmd, rest = args[0], args[1:]
    if opts.get("--dry-run") and cmd != "switch":
        raise Usage("--dry-run is for switch only")
    pdir = opts.get("--profiles", DEFAULT_PROFILES)
    if cmd == "list":
        return cmd_list(pdir)
    install = opts.get("--install") or (default_install() if cmd in ("status", "switch", "save") else None)
    if cmd == "status":
        return cmd_status(install, pdir, opts.get("--json"))
    if cmd in ("verify", "switch", "save") and len(rest) != 1:
        raise Usage(f"{cmd} takes one profile name")
    if cmd == "verify":
        return cmd_verify(rest[0], pdir)
    if cmd == "switch":
        return cmd_switch(rest[0], install, pdir, opts.get("--dry-run"))
    if cmd == "save":
        return cmd_save(rest[0], install, pdir, opts.get("--forges"), opts.get("--from"))
    raise Usage(f"unknown command {cmd}")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Usage as e:
        print(f"usage error: {e}", file=sys.stderr); sys.exit(2)
    except Refused as e:
        print(str(e), file=sys.stderr); sys.exit(5)
