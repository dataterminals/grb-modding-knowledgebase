#!/usr/bin/env python3
"""
clothwrap.py - read and experiment with a GRB cloth's render<->sim WRAP.

Background (see docs/11-cloth-and-physics.md):
A GRB physics garment is two meshes - a low-res *simulation cage* and the high-res
*visible mesh*. The visible mesh follows the cage via a stored "wrap": one 20-byte
record per bound visible vertex, each binding it to 3 cage (sim) vertices plus
quantized (u, v, h) coordinates on that triangle. This tool locates that wrap and can produce DIAGNOSTIC test cloths
that deliberately mis-point the wrap, so you can confirm in-game that the wrap
really drives the visible mesh (a decisive check before building a full reskin
encoder). It also just inspects the wrap.

*** THIS IS AN EXPERIMENTAL / RESEARCH TOOL. It edits cloth internals. ***
*** ALWAYS work on a copy and keep a verified backup of your forge. ***

Record layout - CORRECTED 2026-09-18, now fully decoded by clothmap.py:
  [u8 u[4]] [u8 v[4]] [u8 h[4]] [3x u16 sim-vertex index] [u16 1]   = 20 bytes
  (u, v, h) x (position, normal, tangent, binormal), each byte quantized by its own
  {scale, min}. This tool used to frame it as [u16 flag][6x u16 weights][3x u16
  sim index], one u16 EARLY: its "flag" of record 0 (0xFFFF) is really the last
  entry of the per-render-vertex table, and every other "flag" is the previous
  record's trailing 1. The three sim indices sit at the SAME absolute bytes under
  either framing, so --diagnostic always edited what it meant to. It still does
  not rebind a new mesh itself: `clothbind.py bind` writes the mapping and --pack
  puts that .Cloth into a container.

Input/output: a cloth **.data** (the entry ATK writes when you unpack a forge; pass
`--oodle <oo2core_7_win64.dll>`) or a decompressed **.Cloth**. When the input is a
.data, the output is a drop-in .data (rebuilt as Ubisoft builds it: Mermaid SuperFast, a block kept raw unless it
shrinks >= 10 %; July's "raw .data crashes GRB" came from a lost writer that may also
have had the 0-header bug - suspect, untested) — put it back in your unpacked forge folder under the SAME filename
and repack the forge in ATK. The edits here are same-size; --pack takes any length.
Every other resource in the container is carried byte for byte.

THE .data WRITER (fixed 2026-11-30; it aborted on every input from 2026-10-08 on with
"resource length changed (N+1 != N)" - see write_data's comment). It rebuilds both
container blocks, so the cloth resource may change length, and compresses with Mermaid
SuperFast, the level that reproduces Ubisoft's blocks: an unchanged vanilla cloth .data
comes back out IDENTICAL to the input file. `--selftest` proves that, plus a same-size
edit and four resizes, each packed back to the input file byte for byte.

  --pack REBOUND.Cloth          put a whole .Cloth (e.g. `clothbind.py bind` output, any
                                length) into the input .data's container, in place of
                                its Cloth resource.
  --selftest A.data [B.data …]  the writer's acid test on vanilla cloth .data files.
  --diagnostic twist|collapse   mis-point the wrap (twist = shift cage indices;
                                collapse = all -> cage vertex 0). Tests whether the
                                wrap actually drives the visible mesh. A null result is
                                inconclusive: §4393's per-record triangle is left as is.
  --gravity X,Y,Z               set the cloth's gravity on every LOD, in all four places a
                                body stores it: both ClothPropertiesGravity (4398) copies and
                                the Gravity field of both ClothProperties (4357) copies, which
                                all 108 vanilla bodies keep equal. (Until 2026-11-30 this edited
                                only the first 4398 copy.) NOTE: whether ANY gravity edit
                                affects GRB at runtime is UNRESOLVED - every param edit
                                tested (gravity 4357 AND 4398, stiffness 4360, wind 4397,
                                MaxDistance) showed no in-game effect, but all those nulls
                                are confounded by the FORGE SHADOW (the cloth is duplicated
                                across DataPC.forge and a WorldMap base forge; only the
                                DataPC copy was edited), the container-header bug fixed
                                2026-10-09 and, if made with this tool, its old one-of-four-
                                copies edit. Do NOT treat gravity as a proven
                                control until a shadow-free both-patch-forge override is
                                tested in-game (see meta/next-session.md).

*** IN-GAME STATUS (2026-07-03): the wrap-as-render-driver hypothesis is NOT yet
    validated in-game (ghillie tests were inconclusive). Cloth-parameter effectiveness is
    ALSO unresolved: every param edit (gravity 4357 & 4398, stiffness 4360, wind 4397,
    MaxDistance) read no in-game change, but all are confounded by a FORGE SHADOW - the
    cloth is duplicated across DataPC.forge and a WorldMap base forge, and only the DataPC
    copy was edited. A shadowed cloth must be overridden in BOTH families' patch forges
    (a single-patch override hangs the load - SUSPECT since 2026-10-09: the cloths in
    that test were written by this tool while its container header carried a 0 that
    freezes GRB, so the hang is better explained by that bug; retest with the fixed
    writer). See docs/11-cloth-and-physics.md and meta/next-session.md. ***

Usage:
  python clothwrap.py cloth.data --oodle oo2core_7_win64.dll                    # inspect
  python clothwrap.py cloth.data --oodle oo2core_7_win64.dll --gravity 0,0,10 --out g.data   # reverse gravity (all four copies)
  python clothwrap.py cloth.data --oodle oo2core_7_win64.dll --diagnostic collapse --out c.data
  python clothwrap.py donor.data --oodle oo2core_7_win64.dll --pack rebound.Cloth --out r.data
  python clothwrap.py --selftest a.data b.data --oodle oo2core_7_win64.dll
"""
import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motioncloth as mc

REC = 20  # bytes per wrap record


def _i32(b, o): return struct.unpack_from("<i", b, o)[0]
def _u16(b, o): return struct.unpack_from("<H", b, o)[0]


def _after_sim_fields(payload, body, pkg_end):
    """Forward-parse the sim fields that follow a ClothPackage; return the offset
    just past them (start of the header+table+records visual block), and counts."""
    o = pkg_end
    def buf(o, elt):
        c = _i32(payload, o); return o + 4 + c * elt
    o = buf(o, 2)    # TriQuadIndex   u16[]
    o = buf(o, 12)   # sim VertexPos  vec3[]
    o = buf(o, 12)   # sim VertexNormals vec3[]
    o = buf(o, 2)    # sim Indices    u16[]
    o += 4           # empty list (VisualVertexMappings count, =0 on GRB)
    rcount = _i32(payload, o); o += 4   # visible (render) vertex count
    return o, rcount


def _detect_records(payload, data_start, V, search=8000):
    """Locate the wrap-record run: the longest stretch of 20-byte records whose
    last 3 u16 are valid sim indices (< V)."""
    best = None
    limit = min(len(payload), data_start + search)
    for start in range(data_start, limit, 2):
        n, o = 0, start
        while o + REC <= len(payload) and all(_u16(payload, o + 14 + 2 * k) < V for k in range(3)):
            n += 1; o += REC
        if n >= 50 and (best is None or n > best[0]):
            best = (n, start)
    return best  # (n_records, start_offset) or None


def find_wraps(payload):
    """Return a list of {lod, sim_verts, render_verts, rec_start, n_records} for
    every LOD that has a wrap."""
    out = []
    for lod, pkg in enumerate(mc.locate_clothpackages(payload)):
        body = pkg.bodies[0]
        V = mc.sim_vertex_count(body)
        data_start, rcount = _after_sim_fields(payload, body, pkg.end)
        det = _detect_records(payload, data_start, V)
        if det:
            n, start = det
            out.append(dict(lod=lod, sim_verts=V, render_verts=rcount,
                            rec_start=start, n_records=n))
    return out


def _indices(payload, rec_start, i):
    o = rec_start + i * REC
    return (_u16(payload, o + 14), _u16(payload, o + 16), _u16(payload, o + 18))


def inspect(payload):
    L = ["=" * 66, "CLOTH WRAP (render<->sim binding)"]
    wraps = find_wraps(payload)
    if not wraps:
        L.append("  No wrap records found - this cloth may bind the visible mesh")
        L.append("  directly (sim mesh == visible mesh), or isn't a GRB garment cloth.")
        return "\n".join(L) + "\n"
    for w in wraps:
        pct = 100.0 * w["n_records"] / w["render_verts"] if w["render_verts"] else 0
        L.append(f"  LOD{w['lod']}: sim cage = {w['sim_verts']} points; "
                 f"visible mesh = {w['render_verts']} points")
        L.append(f"     wrap: {w['n_records']} bound visible points "
                 f"({pct:.0f}% of the mesh) each tied to 3 cage points")
        L.append(f"     (records at offset {w['rec_start']}, 20 bytes each)")
    L.append("")
    L.append("  Plain terms: the visible garment follows the low-res cage through")
    L.append("  this baked list. A brand-new mesh needs this list rebuilt for it.")
    return "\n".join(L) + "\n"


def diagnostic(payload, mode):
    """Return a modified payload that deliberately mis-points the wrap, for an
    in-game confirmation that the wrap drives the visible mesh. Same size, so
    everything else is byte-identical."""
    buf = bytearray(payload)
    wraps = find_wraps(payload)
    if not wraps:
        raise SystemExit("no wrap records to modify")
    edited = 0
    for w in wraps:
        V = w["sim_verts"]
        for i in range(w["n_records"]):
            o = w["rec_start"] + i * REC
            i0, i1, i2 = _u16(payload, o + 14), _u16(payload, o + 16), _u16(payload, o + 18)
            if mode == "collapse":
                # every bound visible point follows a single cage point -> the
                # bound region should visibly bunch/collapse in-game.
                n0 = n1 = n2 = 0
            elif mode == "twist":
                # shift each binding to a different cage point -> the bound region
                # should look scrambled/torn if the wrap drives rendering.
                n0 = (i0 + 40) % V; n1 = (i1 + 40) % V; n2 = (i2 + 40) % V
            else:
                raise SystemExit(f"unknown diagnostic mode: {mode}")
            struct.pack_into("<H", buf, o + 14, n0)
            struct.pack_into("<H", buf, o + 16, n1)
            struct.pack_into("<H", buf, o + 18, n2)
            edited += 1
    print(f"  diagnostic '{mode}': mis-pointed {edited} wrap records "
          f"(same file size; all other bytes unchanged)")
    return bytes(buf)


def set_gravity(payload, gx, gy, gz):
    """Return a modified payload with the cloth's gravity set to (gx,gy,gz) EVERYWHERE it
    is stored: every ClothPropertiesGravity (section 4398, a bare Vector3) and the Gravity
    field of every ClothProperties (section 4357, Vector3 at offset 2 - ATK's
    ClothProperties.Read: u8, bool, Vector3 Gravity, ...). Same size.

    FIXED 2026-11-30: each body carries §4357 and §4398 TWICE, and in all 108 vanilla
    bodies checked the four gravity vectors are equal. This used body.find(4398), which
    edited only the FIRST §4398 and never §4357 - a state no vanilla cloth is in. It now
    keeps them equal. Whether any of them is runtime-effective is UNRESOLVED - the in-game
    nulls are confounded by the forge shadow and by this one-copy edit; Lane 2 STEP 1
    (meta/next-session.md) is the test. (Tip: reverse gravity by negating the vanilla
    vector, e.g. (0,0,-10) -> (0,0,10), for an unmissable hem-up vs hem-down tell.)"""
    buf = payload; n98 = n57 = 0
    for pkg in reversed(mc.locate_clothpackages(buf)):     # back to front: offsets stay valid
        changed = False
        for body in pkg.bodies:
            for s in body.sections:
                if s.type == 4398 and len(s.payload) >= 12:       # ClothPropertiesGravity
                    pl = bytearray(s.payload); struct.pack_into("<3f", pl, 0, gx, gy, gz)
                    s.payload = bytes(pl); changed = True; n98 += 1
                elif s.type == 4357 and len(s.payload) >= 14:     # ClothProperties.Gravity
                    pl = bytearray(s.payload); struct.pack_into("<3f", pl, 2, gx, gy, gz)
                    s.payload = bytes(pl); changed = True; n57 += 1
        if changed:
            nb = pkg.to_bytes()
            assert len(nb) == pkg.end - pkg.start, "gravity edit changed length"
            buf = buf[:pkg.start] + nb + buf[pkg.end:]
    print(f"  gravity set to ({gx},{gy},{gz}) in {n98} ClothPropertiesGravity (4398) and "
          f"{n57} ClothProperties (4357) section(s)")
    if n98 + n57 == 0:
        print("  (note: no section 4398 or 4357 found in this cloth; nothing changed.)")
    return buf


# ---- write the modified resource back into a .data container GRB can LOAD ----
# Vanilla blocks are Oodle Mermaid SuperFast, raw only when compression saves < 10 %
# (2026-11-30); July's "raw crashes GRB" result is suspect (2026-10-09). So we re-compress each 32 KB chunk (Oodle Mermaid) with
# per-block checksum = adler32(compressed, seed=0). See docs/02 + meta/research-log.md
# (2026-07-02: "the real load-blocker was RAW vs Oodle-compressed .data").
#
# REWRITTEN 2026-11-30. From 2026-10-08 to 2026-11-30 this writer aborted on EVERY
# input with "resource length changed (N+1 != N)": load_resource_payload had started
# returning the resource WITH its 1-byte FileHeader (the byte data_inspect.walk()
# learned to skip on 2026-09-16), and this writer still spliced from the FileHeader
# and compared against the payload length alone. It now takes the resource exactly as
# load_resource_payload returns it (FileHeader + payload, the bytes of a .Cloth file),
# walks the container with data_inspect.walk(), and rebuilds BOTH blocks, so the
# resource may change length: its frame's `len` and its metadata row's recordSize are
# rewritten, every other resource is carried byte for byte.
#
# Compression level: Mermaid SuperFast (level 1). Measured 2026-11-30, it reproduces
# Ubisoft's compressed blocks byte for byte (levels 2-9 do not), so an unmodified
# vanilla cloth .data comes back out of this writer IDENTICAL to the input file. That
# is the writer's acid test (--selftest). Until 2026-11-30 it used level 4 (Normal),
# which GRB also loads (reflex3_write.py's level-4 container reached a live world on
# 2026-10-10), but which never reproduces vanilla bytes.

import zlib, ctypes
import data_inspect as di

_DATA_MAGIC = di.MAGIC
_BLK = 32768
_MERMAID, _SUPERFAST = 9, 1          # OodleLZ compressor 9 = Mermaid, level 1 = SuperFast
_CLOTH_TYPE = zlib.crc32(b"Cloth")


def _compressor(dll):
    """chunk -> stored bytes: Oodle Mermaid SuperFast, or the chunk itself (stored raw,
    uncomp == comp) unless compressing saves at least 10 %. Ubisoft's rule, measured
    2026-11-30 on 2,378 blocks of 461 vanilla containers: every compressed block is
    SuperFast's output byte for byte; the highest ratio they compressed is 0.89996 and
    the lowest they left raw 0.90143."""
    oo = ctypes.WinDLL(dll)
    comp = oo.OodleLZ_Compress
    comp.restype = ctypes.c_longlong
    comp.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_longlong, ctypes.c_char_p,
                     ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                     ctypes.c_void_p, ctypes.c_longlong]

    def one(chunk):
        dst = ctypes.create_string_buffer(len(chunk) + 1024)
        n = comp(_MERMAID, chunk, len(chunk), dst, _SUPERFAST, None, None, None, None, 0)
        return chunk if (n <= 0 or 10 * n >= 9 * len(chunk)) else dst.raw[:n]
    return one


def build_cfd(content, compress):
    """One CompressedFileData block: 32 KB chunks, per-block adler32 seeded 0 (zlib's
    default seed is 1 - GRB seeds 0; that detail matters)."""
    chunks = [content[i:i + _BLK] for i in range(0, len(content), _BLK)] or [b""]
    stored = [(len(c), compress(c)) for c in chunks]
    # ver=3, algo=3, then both u16 size fields = 32768, as in every Ubisoft container.
    # This wrote 0 in the first one until 2026-10-09, when a container with that 0
    # froze GRB at its splash and the same container with 32768 reached the menu.
    # Every cloth this tool wrote before then carried the 0 (see the research log).
    hdr = struct.pack("<QhBHHi", _DATA_MAGIC, 3, 3, _BLK, _BLK, len(stored))
    hdr += b"".join(struct.pack("<ii", un, len(cc)) for un, cc in stored)
    body = b"".join(struct.pack("<I", zlib.adler32(cc, 0) & 0xffffffff) + cc for _un, cc in stored)
    return hdr + body


def meta_rows(meta):
    """The metadata table: u16 count | rows {u64 ClassID | i32 recordSize | u16 k | k x u16}.
    -> ([(offset, class_id, record_size)], end of table). Bytes after `end` are ATK's
    MetaData trailer when ATK wrote the container (never in vanilla)."""
    n, o, rows = struct.unpack_from("<H", meta, 0)[0], 2, []
    for _ in range(n):
        cid, size, k = struct.unpack_from("<QiH", meta, o)
        rows.append((o, cid, size))
        o += 14 + 2 * k
    return rows, o


def _record(files, r):
    """The resource's whole frame: TypeId | len | nameLen | name | FileHeader | payload."""
    slen = struct.unpack_from("<i", files, r.offset + 8)[0]
    return files[r.offset:r.offset + 12 + slen + len(r.header) + len(r.payload)]


def cloth_index(res):
    """Which resource load_resource_payload reads: the first `Cloth`, else the first."""
    return next((i for i, r in enumerate(res) if r.type_id == _CLOTH_TYPE), 0)


def _split_resource(resource):
    """A .Cloth's bytes (FileHeader + payload) -> (header, payload)."""
    hl = di.header_len(resource, 0)
    if hl > len(resource):
        raise SystemExit("the new resource is shorter than its own FileHeader")
    return resource[:hl], resource[hl:]


def rebuild_container(raw, new_resource, oodle_dll):
    """Rebuild a cloth .data around `new_resource` (FileHeader + payload, any length).

    Returns (container bytes, notes). The cloth resource's frame gets the new `len`,
    its metadata row the new recordSize; every other resource and row is copied byte
    for byte. Both blocks are recompressed (Mermaid SuperFast). Refuses anything it
    does not fully understand: an incomplete walk, a table that disagrees with it."""
    oodle = di.Oodle(oodle_dll)
    meta, off1, _ = di.read_cfd(raw, 0, oodle)
    files, off2, _ = di.read_cfd(raw, off1, oodle)
    res, end = di.walk(files)
    if end != len(files) or not res:
        raise SystemExit("container walk is incomplete; refusing to rebuild it")
    rows, tend = meta_rows(meta)
    if len(rows) != len(res):
        raise SystemExit(f"metadata table has {len(rows)} rows for {len(res)} resources; refusing")
    for (_o, cid, size), r in zip(rows, res):
        if cid != di.class_id(r) or size != len(_record(files, r)):
            raise SystemExit("metadata table disagrees with the container walk; refusing")
    notes = []
    if tend != len(meta):
        notes.append(f"dropped ATK's {len(meta) - tend}-byte MetaData trailer (not vanilla)")
    if off2 != len(raw):
        notes.append(f"dropped {len(raw) - off2} bytes after the files block (an ATK signature)")
    k = cloth_index(res)
    r = res[k]
    header, payload = _split_resource(new_resource)
    slen = struct.unpack_from("<i", files, r.offset + 8)[0]
    name = files[r.offset + 12:r.offset + 12 + slen]
    frames = [_record(files, q) for q in res]
    frames[k] = struct.pack("<Iii", r.type_id, len(payload), len(name)) + name + header + payload
    new_files = b"".join(frames)
    new_meta = bytearray(meta[:tend])
    struct.pack_into("<i", new_meta, rows[k][0] + 8, len(frames[k]))
    new_meta = bytes(new_meta)
    compress = _compressor(oodle_dll)
    out = build_cfd(new_meta, compress) + build_cfd(new_files, compress)
    # read it back before anyone keeps it
    m2, o1, _ = di.read_cfd(out, 0, oodle)
    f2, o2, _ = di.read_cfd(out, o1, oodle)
    res2, end2 = di.walk(f2)
    rows2, tend2 = meta_rows(m2)
    ok = (m2 == new_meta and f2 == new_files and o2 == len(out) and end2 == len(f2)
          and tend2 == len(m2) and len(res2) == len(res)
          and res2[k].header + res2[k].payload == new_resource
          and all(_record(f2, a) == _record(files, b) for i, (a, b) in enumerate(zip(res2, res)) if i != k)
          and all(cid == di.class_id(q) and size == len(_record(f2, q)) for (_o, cid, size), q in zip(rows2, res2)))
    if not ok:
        raise SystemExit("round-trip check FAILED - not writing a bad .data")
    d = len(payload) - len(r.payload)
    notes.insert(0, f"{r.name}: {len(r.payload):,} -> {len(payload):,} B payload ({d:+,}); "
                    f"container {len(raw):,} -> {len(out):,} B; "
                    f"{len(res) - 1} other resource(s) carried byte for byte")
    return out, notes


def write_data(orig_data_path, new_resource, out_path, oodle):
    """Rebuild `orig_data_path` (a compressed cloth .data) around `new_resource` - the
    cloth resource as load_resource_payload returns it (FileHeader + payload, i.e. the
    bytes of a .Cloth file), same length or not - and write `out_path`. The result is
    re-read and checked before it is written. Drop it into your unpacked forge folder
    and repack the forge in ATK."""
    out, notes = rebuild_container(open(orig_data_path, "rb").read(), new_resource, oodle)
    open(out_path, "wb").write(out)
    if mc.load_resource_payload(out_path, oodle) != new_resource:     # and once more, as a reader would
        os.remove(out_path)
        raise SystemExit("round-trip check FAILED - not writing a bad .data")
    for n in notes:
        print("  " + n)
    return out_path


# ---- selftest: the writer's acid test, on real vanilla containers ----

def _grow(resource, n):
    """A length-changed copy of a cloth resource for the container test: n zero bytes
    added at the end (n > 0), or the last -n bytes dropped. Container-level only -
    nobody should load it."""
    return resource + b"\0" * n if n >= 0 else resource[:n]


def selftest(paths, oodle):
    """Every case on every vanilla cloth .data given:
      identity   rebuild with the resource unchanged  -> the INPUT FILE, byte for byte
      same-size  gravity reversed (all four copies): re-read, only the gravity floats differ;
                 then the original packed back       -> the input file, byte for byte
      resized    +1, +3, +32,769 and -5 bytes, each re-read, then the original packed
                 back into the resized container     -> the input file, byte for byte
    Returns True when every case on every file passes."""
    import io, contextlib
    fails, n_ok = [], 0
    for p in paths:
        raw = open(p, "rb").read()
        name = os.path.basename(p)
        try:
            orig = mc.load_resource_payload(p, oodle)
            out, _ = rebuild_container(raw, orig, oodle)
            if out != raw:
                fails.append(f"{name}: identity rebuild is not the input file"); continue
            n_ok += 1
            g = [s for pkg in mc.locate_clothpackages(orig) for b in pkg.bodies
                 for s in b.sections if s.type in (4357, 4398)]
            if any(s.type == 4398 for s in g):
                gx, gy, gz = struct.unpack_from("<3f", next(s for s in g if s.type == 4398).payload, 0)
                with contextlib.redirect_stdout(io.StringIO()):
                    edited = set_gravity(orig, gx, gy, -gz if gz else 10.0)
                diff = sum(a != b for a, b in zip(edited, orig))
                if len(edited) != len(orig) or not 0 < diff <= 12 * len(g):
                    fails.append(f"{name}: gravity edit is not a clean same-size edit ({diff} B)"); continue
                e_out, _ = rebuild_container(raw, edited, oodle)      # re-read inside
                b_out, _ = rebuild_container(e_out, orig, oodle)
                if b_out != raw:
                    fails.append(f"{name}: same-size edit and back is not the input file"); continue
                n_ok += 1
            for d in (1, 3, _BLK + 1, -5):
                big = _grow(orig, d)
                g_out, _ = rebuild_container(raw, big, oodle)
                f2 = di.read_container_bytes(g_out, di.Oodle(oodle))[1]
                res2, _e = di.walk(f2)
                if res2[cloth_index(res2)].header + res2[cloth_index(res2)].payload != big:
                    fails.append(f"{name}: resized {d:+} does not read back"); break
                s_out, _ = rebuild_container(g_out, orig, oodle)
                if s_out != raw:
                    fails.append(f"{name}: resized {d:+} and back is not the input file"); break
                n_ok += 1
        except SystemExit as e:
            fails.append(f"{name}: {e}")
    for f in fails:
        print("  FAIL", f)
    print(f"  {len(paths)} container(s), {n_ok} case(s) byte-exact, {len(fails)} failure(s)")
    return not fails


def _is_data(path):
    raw = open(path, "rb").read(8)
    return len(raw) >= 8 and struct.unpack("<Q", raw)[0] == _DATA_MAGIC


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if "-h" in argv[1:] or "--help" in argv[1:]:   # before any flag eats it as a value
        print(__doc__)
        return
    oodle = None
    if "--oodle" in argv:
        k = argv.index("--oodle"); oodle = argv[k + 1]; del argv[k:k + 2]
    out = None
    if "--out" in argv:
        k = argv.index("--out"); out = argv[k + 1]; del argv[k:k + 2]
    mode = None
    if "--diagnostic" in argv:
        k = argv.index("--diagnostic"); mode = argv[k + 1]; del argv[k:k + 2]
    grav = None
    if "--gravity" in argv:
        k = argv.index("--gravity"); grav = tuple(float(x) for x in argv[k + 1].split(",")); del argv[k:k + 2]
    pack = None
    if "--pack" in argv:
        k = argv.index("--pack"); pack = argv[k + 1]; del argv[k:k + 2]
    args = argv[1:]
    if not args:
        print(__doc__); return
    if args[0] == "--selftest":
        paths = args[1:]
        if not paths or not oodle:
            raise SystemExit("--selftest needs --oodle <oo2core_7_win64.dll> and vanilla cloth .data files")
        print("clothwrap .data writer self-test: rebuild every container, compare with the input file")
        sys.exit(0 if selftest(paths, oodle) else 2)
    src = args[0]
    payload = mc.load_resource_payload(src, oodle)

    if not mode and grav is None and pack is None:
        print(inspect(payload)); return

    # apply the requested edit(s)
    tag = "edit"
    newp = payload
    if pack is not None:
        if not _is_data(src):
            raise SystemExit("--pack needs the donor cloth's .data as the input (its container is rebuilt)")
        newp = open(pack, "rb").read()          # a .Cloth: FileHeader + payload, as clothbind writes
        if not mc.locate_clothpackages(newp):
            raise SystemExit(f"{pack} holds no ClothPackage - is it a .Cloth resource?")
        tag = "packed"
    if grav is not None:
        newp = set_gravity(newp, *grav); tag = "grav"
    if mode:
        newp = diagnostic(newp, mode); tag = mode

    # write out - a .data if the source was a .data (drop-in for forge repack), else a .Cloth
    is_data = _is_data(src)
    if not out:
        base = os.path.splitext(src)[0]
        out = f"{base}.{tag}.data" if is_data else f"{base}.{tag}.Cloth"
    if is_data:
        write_data(src, newp, out, oodle)
    else:
        open(out, "wb").write(newp)
    print(f"  wrote {out}")
    print("  -> put this in your unpacked forge folder (same filename as the original")
    print("     entry), repack the forge in ATK on a BACKED-UP install, and load GRB.")
    print("     NOTE: most cloths are SHADOWED (same ID in DataPC.forge AND a WorldMap base")
    print("     forge) - to actually override one, place the edit in BOTH families' patch")
    print("     forges. (The old 'single-patch override hangs' rule is suspect: that hang")
    print("     came from containers this tool wrote with a since-fixed header bug.) Whether any cloth")
    print("     param edit takes effect in-game is unresolved (see meta/next-session.md).")


if __name__ == "__main__":
    main(sys.argv)
