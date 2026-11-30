#!/usr/bin/env python3
"""
clothbind.py - ENCODE a cloth's render<->sim mapping: bind a render mesh to a donor cage.

The inverse of clothmap.py. clothmap reads the mapping a GRB cloth stores for its
visible mesh; this computes one from geometry - a render mesh plus a donor cloth's
simulation cage - and writes it back as GRB stores it: the per-LOD mapping block
and every MotionBody section that repeats it. That is the project goal's rebind
(meta/project-goal.md): keep a vanilla garment's cage, constraints and paint, and
drive a NEW mesh with it. Ubisoft shipped the same operation (Kropotkine's trench
coat on Blake's cage in GRB, the plastic poncho on the ghillie top's cage in
Wildlands), so the encoder is checked against their output before anything runs.

    python clothbind.py --selftest
    python clothbind.py check  34224_-_TP_WalkerCoat_Cloth.data --mesh 87874_-_TP_Tacvest_Walker_Coat_LOD0.data --lod 0
    python clothbind.py check  Cloth_bol_E_PonchoPlastic.data --grw-mesh bol_E_PonchoPlastic_LOD0.data
    python clothbind.py bind   donor_Cloth.data --mesh MyPoncho_LOD0.data --lod 0 --out rebound.Cloth
                               [--bind near:0.03|all|mesh|donor] [--vis-name NAME] [--mesh-id ID]
                               [--tie first|last|inside] [--binormal signed|txn|mesh|nxt] [--no-guard]
                               [--oodle oo2core_7_win64.dll]   (needed when the .data is outside the game tree)
                               [--donor-mesh-id ID]   (when the LOD tail has more than one VisualMesh candidate)

`check` re-encodes a SHIPPED mapping from its own mesh and reports how close the
bytes and the rebuilt geometry come to Ubisoft's. `bind` writes a decompressed
`.Cloth` resource (the bytes ATK's unpack writes for a cloth .data) with one LOD
rebound. READ-ONLY on every input; it never writes a forge or a .data.

Standard library only. Reading a GRB mesh .data needs ATK (atk_bridge.py); a
Wildlands mesh is read by grw_mesh.py; `--mesh-json` takes a plain vertex list
{"id": .., "name": .., "verts": [{"p": [x,y,z], "n": [..], "t": [..], "b": [..]}]}
in metres (positions AFTER Mesh.Scale).

WHAT IS WRITTEN (all decoded and corpus-verified - meta/research-log.md 2026-11-29 (third)):
  per LOD, after the ClothPackage and the cage arrays:
    i32 renderCount, then the block clothmap.py documents: header (bufferSize,
    tableOffset 18, recordsOffset), 16 quantization floats, u16 table[renderCount]
    padded to 4 bytes with 0x0000, and one 20-byte record per bound render vertex.
  i32 before the ClothPackage = its byte length (ATK's MotionSoftBodyLOD reads it).
  in the LOD tail: the VisualMesh handle, u8 0 | u64 render-mesh ID, followed by
    i16 LODIndex, i16 4, i16 4. Set to the new mesh's ID.
  in the MotionBody, the render mapping's group:
    §4374  i32 renderCount | i32 ? (kept) | u8 1 | i32 bound or 0 | u8 any-unbound | 5 B kept
    §4393  u16 cage-triangle index per record                     (decoded 2026-11-29)
    §4376/§4389  position (u,v): {scale, min, max} / u8 AoSoA-4   (§4389 decoded 2026-11-29)
    §4377/§4390  position h                                       (§4390 decoded 2026-11-29)
    §4379/§4391  normal (u,v)                                      (§4391 decoded 2026-11-29)
    §4380/§4392  normal h                                          (§4392 decoded 2026-11-29)
    §4403-§4410  tangent / binormal, the same way
    §4386  "<Mesh>_VIS_0x<suffix>_0"
    §4414  u32 render-vertex index per record - only when some vertex is unbound
           (decoded 2026-11-29: the table's inverse)
  The LOD<->LOD mapping groups map cage to cage; a rebind leaves them alone.

HOW A RECORD IS COMPUTED. Every rule below was measured on vanilla (Walker, Blake):
  triangle  the cage triangle nearest the vertex (Euclidean closest point), in
            index-buffer vertex order. Matches Ubisoft's §4393 on 98.8% of
            records (median per LOD, 114 LODs; min 83.4%, Hunter straps); the rest
            are ties or near-ties (theirs <= 65 um farther).
  position  (u, v, h) with P = sum w_i (x_i + h n_i), w = (u, v, 1-u-v), solved
            exactly (Newton). Ubisoft's values are NOT an exact inverse of the
            shipped mesh (+-1.6 quantization steps p10-p90), so their bytes cannot
            be matched exactly from the shipped mesh by any rule.
  directions  for each of normal, tangent, binormal d: the point Q = P + d (1 m
            away) solved as Q = sum w'_i x_i + h' unit(sum w_i n_i), against the
            position AS DECODED, so the decoder's own P and frame are used.
  binormal  the mesh's stored binormal with its sign forced onto T x N's side. The
            shipped binormal's sign follows T x N in all 114 LODs checked (99.92% of
            vertices) where the stored one does only 56.7% - that sign is UV handedness,
            which the mapping does not carry - but its direction stays nearer the stored
            binormal than T x N (Walker 1.6 vs 2.8 deg). "signed" is closest to Ubisoft's
            bytes; "txn" / "mesh" / "nxt" are kept as options.
  roots     P = X(u,v) + h N(u,v) is quadratic; Newton runs from three starts and the
            most interior root wins. A far (u,v) tail is clamped only when it stretches
            the range more than 5x (guard_range) - without that, ghillie normals decode
            at 47 degrees median, with it at 1.4.
  quantization  per attribute, u and v share {min, scale}, h has its own.
            min = data min, scale = (max - min) / 254, stored max = f32(min + 254.5
            scale) - the rule every one of 1,452 shipped headers satisfies.
            byte = round((x - min) / scale), 0..254.

NOT VERIFIED: that GRB loads a cloth written this way, and that the runtime drives
the render mesh from it. Lane 2 STEP 1 (meta/next-session.md) still gates shipping.
E1 (the kilts re-encoded with bind --bind donor, packed with clothwrap --pack) is
staged with STEP 1, not run (research-log 2026-11-30, third).
§4374's second i32 and its last byte are kept from the donor; their meaning is not
known. Writing the result into a .data is clothwrap.py's job, same length or not:
    python clothwrap.py donor_Cloth.data --oodle oo2core_7_win64.dll --pack rebound.Cloth --out rebound.data
§4356 (ClothDefinition) needs no change when §4414 comes or goes; its
MeshMappingsCount must equal the §4374 group count, and `bind` refuses to write
otherwise (definition_problems, 2026-11-30).
"""
import sys, os, struct, math, re, random

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import motioncloth as mc                                           # noqa: E402
import clothmap as cm                                              # noqa: E402

ATTRS = ("position", "normal", "tangent", "binormal")
RENDER_GROUP = (4374, 4393, 4376, 4389, 4377, 4390, 4379, 4391, 4380, 4392)
BODY_TB = {"tangent": (4403, 4404, 4405, 4406), "binormal": (4407, 4408, 4409, 4410)}
GROUP_QD = {"position": (4376, 4389, 4377, 4390), "normal": (4379, 4391, 4380, 4392)}


# ---------------------------------------------------------------- vectors

def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _len(a): return math.sqrt(_dot(a, a))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _unit(a):
    n = _len(a)
    return _mul(a, 1.0 / n) if n else a


def _lerp3(X, w):
    return (X[0][0] * w[0] + X[1][0] * w[1] + X[2][0] * w[2],
            X[0][1] * w[0] + X[1][1] * w[1] + X[2][1] * w[2],
            X[0][2] * w[0] + X[1][2] * w[1] + X[2][2] * w[2])


def _solve3(c0, c1, c2, r):
    """x with x0*c0 + x1*c1 + x2*c2 = r (Cramer). None if singular."""
    d = _dot(c0, _cross(c1, c2))
    if abs(d) < 1e-30:
        return None
    return (_dot(r, _cross(c1, c2)) / d, _dot(c0, _cross(r, c2)) / d, _dot(c0, _cross(c1, r)) / d)


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


# ---------------------------------------------------------------- the cage

class Cage:
    """A donor LOD's simulation cage: positions, vertex normals, triangles."""

    def __init__(self, pos, nrm, flat_indices):
        self.pos = [tuple(p) for p in pos]
        self.nrm = [tuple(n) for n in nrm]
        n = len(flat_indices) // 3
        self.tris = [tuple(flat_indices[3 * k:3 * k + 3]) for k in range(n)]
        self.sphere = []
        for a, b, c in self.tris:
            A, B, C = self.pos[a], self.pos[b], self.pos[c]
            ctr = _mul(_add(_add(A, B), C), 1.0 / 3)
            self.sphere.append((ctr, max(_len(_sub(A, ctr)), _len(_sub(B, ctr)), _len(_sub(C, ctr)))))

    @classmethod
    def from_lod(cls, buf, pkg):
        a = cm.after_package(buf, pkg.end)
        s, n = a["indices"]
        return cls(a["pos"], a["nrm"], struct.unpack_from(f"<{n}H", buf, s))


def closest_point_tri(p, a, b, c):
    """Ericson's closest point on triangle abc to p. -> (point, squared distance)."""
    ab, ac, ap = _sub(b, a), _sub(c, a), _sub(p, a)
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    if d1 <= 0 and d2 <= 0:
        q = a
    else:
        bp = _sub(p, b)
        d3, d4 = _dot(ab, bp), _dot(ac, bp)
        if d3 >= 0 and d4 <= d3:
            q = b
        else:
            vc = d1 * d4 - d3 * d2
            if vc <= 0 and d1 >= 0 and d3 <= 0:
                q = _add(a, _mul(ab, d1 / (d1 - d3)))
            else:
                cp = _sub(p, c)
                d5, d6 = _dot(ab, cp), _dot(ac, cp)
                if d6 >= 0 and d5 <= d6:
                    q = c
                else:
                    vb = d5 * d2 - d1 * d6
                    if vb <= 0 and d2 >= 0 and d6 <= 0:
                        q = _add(a, _mul(ac, d2 / (d2 - d6)))
                    else:
                        va = d3 * d6 - d5 * d4
                        if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
                            q = _add(b, _mul(_sub(c, b), (d4 - d3) / ((d4 - d3) + (d5 - d6))))
                        else:
                            den = 1.0 / (va + vb + vc)
                            q = _add(a, _add(_mul(ab, vb * den), _mul(ac, vc * den)))
    e = _sub(p, q)
    return q, _dot(e, e)


def nearest_triangles(cage, P, tie=1e-6):
    """-> (distance, [triangle indices within `tie` metres of the nearest])."""
    lbs = []
    for k, (c, r) in enumerate(cage.sphere):
        d = _len(_sub(P, c)) - r
        lbs.append(d if d > 0 else 0.0)
    order = sorted(range(len(lbs)), key=lbs.__getitem__)
    best, found = float("inf"), []
    for k in order:
        if lbs[k] > best + tie:
            break
        a, b, c = cage.tris[k]
        _q, d2 = closest_point_tri(P, cage.pos[a], cage.pos[b], cage.pos[c])
        d = math.sqrt(d2)
        found.append((d, k))
        best = min(best, d)
    return best, sorted(k for d, k in found if d <= best + tie)


def _outside(u, v):
    """How far the weights (u, v, 1-u-v) lie outside the triangle (0 = inside)."""
    return max(0.0, -u) + max(0.0, -v) + max(0.0, u + v - 1.0)


def solve_position(P, X3, N3, iters=40, best_effort=False):
    """(u, v, h) with P = sum w_i (x_i + h n_i), w = (u, v, 1-u-v). None if it fails.

    The system is quadratic in (u, v, h), so it can have more than one root: off
    a curved patch the normal lines cross. Newton runs from three starts (the flat
    projection, the clamped closest point, the centroid) and the most interior root
    wins - the one Ubisoft's encoder picks. A far root once stretched a kilt LOD's
    quantization range 5x (u = -7.5 for one vertex 12 cm off the surface).

    With `best_effort`, return the best end point even when no exact solution
    exists - a point the triangle's normal field never reaches, as 4 cm off a
    triangle whose vertex normals splay ~56 degrees (Blake LOD1)."""
    x0, x1, x2 = X3
    ea, eb = _sub(x0, x2), _sub(x1, x2)
    fn = _unit(_cross(ea, eb))
    s = _solve3(ea, eb, fn, _sub(P, x2))                        # flat projection
    if s is None:
        return None
    q, _d2 = closest_point_tri(P, x0, x1, x2)
    c = _solve3(ea, eb, fn, _sub(q, x2)) or s
    best = None
    for st in (s, (c[0], c[1], s[2]), (1 / 3, 1 / 3, s[2])):
        r = _newton(P, X3, N3, st, iters)
        if r is None:
            continue
        (u, v, h), f2 = r
        exact = f2 < 1e-14
        key = (not exact, _outside(u, v) if exact else f2, abs(h))
        if best is None or key < best[0]:
            best = (key, (u, v, h), exact)
    if best is None:
        return None
    return best[1] if (best[2] or best_effort) else None


def _newton(P, X3, N3, start, iters):
    """Damped Newton from `start`. -> ((u, v, h), |F|^2), or None if singular."""
    x0, x1, x2 = X3
    n0, n1, n2 = N3
    ea, eb = _sub(x0, x2), _sub(x1, x2)
    na, nb = _sub(n0, n2), _sub(n1, n2)

    def resid(u, v, h):
        Np = _add(n2, _add(_mul(na, u), _mul(nb, v)))
        return Np, _sub(_add(_add(x2, _add(_mul(ea, u), _mul(eb, v))), _mul(Np, h)), P)

    u, v, h = start
    Np, F = resid(u, v, h)
    f2 = _dot(F, F)
    for _ in range(iters):                    # Newton, damped by backtracking on |F|
        if f2 < 1e-24:
            break
        d = _solve3(_add(ea, _mul(na, h)), _add(eb, _mul(nb, h)), Np, F)
        if d is None:
            return None
        step = 1.0
        while step > 1e-4:
            un, vn, hn = u - step * d[0], v - step * d[1], h - step * d[2]
            Nn, Fn = resid(un, vn, hn)
            if _dot(Fn, Fn) < f2:
                u, v, h, Np, F, f2 = un, vn, hn, Nn, Fn, _dot(Fn, Fn)
                break
            step *= 0.5
        else:
            break
    return (u, v, h), f2


def solve_direction(Q, X3, NP):
    """(u, v, h) with Q = sum w_i x_i + h NP, w = (u, v, 1-u-v)."""
    x0, x1, x2 = X3
    return _solve3(_sub(x0, x2), _sub(x1, x2), NP, _sub(Q, x2))


def forward_position(X3, N3, u, v, h):
    w = (u, v, 1.0 - u - v)
    return _add(_lerp3(X3, w), _mul(_lerp3(N3, w), h)), _unit(_lerp3(N3, w))


# ---------------------------------------------------------------- quantization

def make_header(values):
    """-> (min, scale, max) as float32, the shipped rule (see the docstring)."""
    lo, hi = min(values), max(values)
    mn = f32(lo)
    span = hi - mn
    if span <= 0:
        span = max(abs(mn), 1.0) * 1e-6
    sc = f32(span / 254.0)
    while mn + 254 * sc < hi:              # float32 rounding must not push hi past 254
        sc = f32(sc * (1 + 2 ** -22))
    mx = f32(mn + f32(254.5 * sc))
    return mn, sc, mx


GUARD_TRIGGER = 5.0     # tuned on the 28 vanilla LODs the guard changes: 5 keeps every gain
                        # (kilt LOD1 2.16 -> 0.39 mm; ghillie normals 47 -> 1.4 deg median)
                        # and none of the costly clamps that 2-3 make (research log 2026-11-29, third)


def guard_range(values, tail=0.002, grow=0.5, trigger=None):
    """(lo, hi) for a (u, v) header that ignores a far tail - only when one exists.

    One vertex 11.6 cm off its triangle solved to u = -7.5 on a kilt LOD and
    stretched the range 5x, coarsening every other record's steps. When the full
    span is more than `trigger` x the [0.2%, 99.8%] core span, the range kept is
    that core widened by `grow` x its width on each side, and values beyond it are
    clamped (and counted). Otherwise nothing is clamped: a lone far vertex that
    does not stretch the range much costs the others little, and clamping it costs
    it a lot (88 mm on FTciv_Dress LOD0 with an unconditional guard). Ubisoft's own
    header on the kilt LOD stops at that vertex's clamped value, 18 mm off."""
    trigger = GUARD_TRIGGER if trigger is None else trigger
    s = sorted(values)
    n = len(s)
    if n < 50:
        return s[0], s[-1]
    lo, hi = s[int(tail * (n - 1))], s[int((1 - tail) * (n - 1))]
    w = hi - lo
    if w <= 0 or (s[-1] - s[0]) <= trigger * w:
        return s[0], s[-1]
    return max(s[0], lo - grow * w), min(s[-1], hi + grow * w)


def _clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def quantize(x, hdr):
    mn, sc, _ = hdr
    q = int(math.floor((x - mn) / sc + 0.5))
    return 0 if q < 0 else 254 if q > 254 else q


def dequantize(q, hdr):
    return hdr[0] + q * hdr[1]


def aosoa4(xs, ys):
    """AoSoA-4 interleave, every pad byte = the result's byte 0, padded to 16 (shipped rule)."""
    n = len(xs)
    m = (n + 3) // 4 * 4
    xs, ys = list(xs) + [None] * (m - n), list(ys) + [None] * (m - n)
    out = []
    for g in range(0, m, 4):
        out += xs[g:g + 4] + ys[g:g + 4]
    return _pad16(out)


def _pad16(vals):
    fill = vals[0] if vals else 0
    vals = [fill if b is None else b for b in vals]
    vals += [fill] * ((len(vals) + 15) // 16 * 16 - len(vals))
    return bytes(vals)


# ---------------------------------------------------------------- the encoder

class Encoded:
    """One LOD's mapping, ready to serialize."""

    def __init__(self, render_count, table, recs, hdr, stats):
        self.render_count = render_count
        self.table = table            # u16 per render vertex
        self.recs = recs              # list of dicts: r, tri, sim, bytes (12), floats
        self.hdr = hdr                # {attr: (uv header, h header)}
        self.stats = stats

    @property
    def bound(self):
        return len(self.recs)


def bound_mask(cage, verts, policy, donor_table=None):
    """Which render vertices the cloth drives. -> list of bools.

    donor   the donor's own table (same vertex count only - for re-encoding vanilla)
    all     every vertex
    mesh    a per-vertex "bound" flag carried in the --mesh-json (an artist's choice)
    near:D  vertices within D metres of the cage surface (default 0.03). Vanilla's
            own choice is an authoring decision this does not recover; see the
            research log for how well distance predicts it."""
    if policy == "donor":
        if donor_table is None or len(donor_table) != len(verts):
            raise ValueError("--bind donor needs a donor table with the mesh's vertex count")
        return [t != 0xFFFF for t in donor_table]
    if policy == "all":
        return [True] * len(verts)
    if policy == "mesh":
        if any("bound" not in v for v in verts):
            raise ValueError("--bind mesh needs a 'bound' flag on every vertex of the --mesh-json")
        return [bool(v["bound"]) for v in verts]
    m = re.fullmatch(r"near(?::([0-9.eE+-]+))?", policy)
    if not m:
        raise ValueError(f"unknown bind policy {policy!r}")
    dmax = float(m.group(1) or 0.03)
    return [nearest_triangles(cage, tuple(v["pos"]))[0] <= dmax for v in verts]


def choose(cage, P, tie_rule="first", tie=1e-6):
    """Nearest cage triangle for P, with ties broken by `tie_rule` -> (k, tied list)."""
    _d, ks = nearest_triangles(cage, P, tie)
    if len(ks) == 1 or tie_rule == "first":
        return ks[0], ks
    if tie_rule == "last":
        return ks[-1], ks
    best = None                              # "inside": the most interior exact solution
    for k in ks:
        t = cage.tris[k]
        s = solve_position(P, [cage.pos[j] for j in t], [cage.nrm[j] for j in t])
        if s is None:
            continue
        score = min(s[0], s[1], 1 - s[0] - s[1])
        if best is None or score > best[0]:
            best = (score, k)
    return (best[1] if best else ks[0]), ks


def encode(cage, verts, mask, tie_rule="first", binormal="signed", triangles=None, guard=True):
    """Bind `verts` (dicts with pos/normal/tangent/binormal, metres) to `cage`.

    `triangles`, if given, forces each bound vertex's cage triangle (used by
    `check` to measure the values separately from the triangle choice).
    `guard` clamps a far tail of each (u, v) range (see guard_range)."""
    stats = {"ties": 0, "fallback": 0}
    recs = []
    for r, v in enumerate(verts):
        if not mask[r]:
            continue
        P = tuple(v["pos"])
        if triangles is not None:
            k, ks = triangles[len(recs)], [triangles[len(recs)]]
        else:
            k, ks = choose(cage, P, tie_rule)
        stats["ties"] += len(ks) > 1
        s = None
        for kk in [k] + [x for x in ks if x != k]:     # a tie whose solve fails: take the other
            sim = cage.tris[kk]
            X3 = [cage.pos[j] for j in sim]
            N3 = [cage.nrm[j] for j in sim]
            s = solve_position(P, X3, N3)
            if s is not None:
                k = kk
                break
        if s is None:                        # no exact solution: the least-squares best point
            stats["fallback"] += 1
            sim = cage.tris[k]
            X3 = [cage.pos[j] for j in sim]
            N3 = [cage.nrm[j] for j in sim]
            s = solve_position(P, X3, N3, iters=200, best_effort=True) or (1 / 3, 1 / 3, 0.0)
        recs.append(dict(r=r, tri=k, sim=sim, X3=X3, N3=N3, f={"position": s}, v=v))
    stats["clipped"] = {a: 0 for a in ATTRS}
    if guard and recs:                       # clamp a far tail of position (u, v), re-solve h
        lo, hi = guard_range([x for c in recs for x in c["f"]["position"][:2]])
        for c in recs:
            u, v_, h = c["f"]["position"]
            if not (lo <= u <= hi and lo <= v_ <= hi):
                u, v_ = _clamp(u, lo, hi), _clamp(v_, lo, hi)
                w = (u, v_, 1 - u - v_)
                N = _lerp3(c["N3"], w)
                h = _dot(_sub(tuple(c["v"]["pos"]), _lerp3(c["X3"], w)), N) / max(_dot(N, N), 1e-12)
                c["f"]["position"] = (u, v_, h)
                stats["clipped"]["position"] += 1
    hdr = {}
    hdr["position"] = (make_header([x for c in recs for x in c["f"]["position"][:2]] or [0.0]),
                       make_header([c["f"]["position"][2] for c in recs] or [0.0]))
    for c in recs:
        hu, hh = hdr["position"]
        u, v_, h = c["f"]["position"]
        qb = [quantize(u, hu), quantize(v_, hu), quantize(h, hh)]
        c["q"] = {"position": qb}
        Pd, NPd = forward_position(c["X3"], c["N3"], dequantize(qb[0], hu), dequantize(qb[1], hu),
                                   dequantize(qb[2], hh))
        vv = c["v"]
        n = _unit(tuple(vv["normal"][:3]))
        t = _unit(tuple(vv["tangent"][:3]))
        if binormal == "mesh":
            b = _unit(tuple(vv["binormal"][:3]))
        elif binormal == "nxt":
            b = _unit(_cross(n, t))
        elif binormal == "signed":           # the stored binormal, flipped onto T x N's side
            b = _unit(tuple(vv["binormal"][:3]))
            if _dot(b, _cross(t, n)) < 0:
                b = _mul(b, -1.0)
        else:                                # "txn"
            b = _unit(_cross(t, n))
        c["NPd"], c["Q"] = NPd, {}
        for a, d in (("normal", n), ("tangent", t), ("binormal", b)):
            c["Q"][a] = _add(Pd, d)
            s = solve_direction(c["Q"][a], c["X3"], NPd)
            c["f"][a] = s if s is not None else (1 / 3, 1 / 3, 1.0)
    for a in ATTRS[1:]:
        if guard and recs:                   # the same guard for the direction points
            lo, hi = guard_range([x for c in recs for x in c["f"][a][:2]])
            for c in recs:
                u, v_, h = c["f"][a]
                if not (lo <= u <= hi and lo <= v_ <= hi):
                    u, v_ = _clamp(u, lo, hi), _clamp(v_, lo, hi)
                    h = _dot(_sub(c["Q"][a], _lerp3(c["X3"], (u, v_, 1 - u - v_))), c["NPd"])
                    c["f"][a] = (u, v_, h)
                    stats["clipped"][a] += 1
        hdr[a] = (make_header([x for c in recs for x in c["f"][a][:2]] or [0.0]),
                  make_header([c["f"][a][2] for c in recs] or [0.0]))
        for c in recs:
            hu, hh = hdr[a]
            u, v_, h = c["f"][a]
            c["q"][a] = [quantize(u, hu), quantize(v_, hu), quantize(h, hh)]
    for c in recs:
        q = c["q"]
        c["bytes"] = bytes([q[a][0] for a in ATTRS] + [q[a][1] for a in ATTRS] + [q[a][2] for a in ATTRS])
        for k in ("X3", "N3", "v", "NPd", "Q"):
            del c[k]
    table = [0xFFFF] * len(verts)
    for i, c in enumerate(recs):
        table[c["r"]] = i
    return Encoded(len(verts), table, recs, hdr, stats)


# ---------------------------------------------------------------- serialization

def block_bytes(enc):
    """The mapping block, from the u32 1 that opens it (clothmap's `map_start`)."""
    rc = enc.render_count
    tbytes = (2 * rc + 3) // 4 * 4
    rec_off = 18 + tbytes // 4
    size = rec_off + 5 * enc.bound
    out = bytearray(struct.pack("<13I", 1, *([0] * 12)))
    out += struct.pack("<3I", size, 18, rec_off)
    out += struct.pack("<4f", *[enc.hdr[a][0][0] for a in ATTRS])      # min_uv
    out += struct.pack("<4f", *[enc.hdr[a][0][1] for a in ATTRS])      # scale_uv
    out += struct.pack("<4f", *[enc.hdr[a][1][0] for a in ATTRS])      # min_h
    out += struct.pack("<4f", *[enc.hdr[a][1][1] for a in ATTRS])      # scale_h
    out += struct.pack(f"<{rc}H", *enc.table) + b"\0" * (tbytes - 2 * rc)
    for c in enc.recs:
        out += c["bytes"] + struct.pack("<3HH", *c["sim"], 1)
    assert len(out) == 56 + 4 * size
    return bytes(out)


def _hdr12(h):
    mn, sc, mx = h
    return struct.pack("<3f", sc, mn, mx)


def section_payloads(enc, header4374, vis_name):
    """{section type: payload} for the render mapping. `header4374` is the donor's §4374."""
    recs = enc.recs
    h = bytearray(header4374)
    unbound = enc.bound < enc.render_count
    struct.pack_into("<i", h, 0, enc.render_count)
    struct.pack_into("<i", h, 9, enc.bound if unbound else 0)
    h[13] = 1 if unbound else 0
    out = {4374: bytes(h), 4393: struct.pack(f"<{len(recs)}H", *[c["tri"] for c in recs])}
    col = {a: k for k, a in enumerate(ATTRS)}
    for a, (suv, duv, sh, dh) in list(GROUP_QD.items()) + list(BODY_TB.items()):
        k = col[a]
        out[suv] = _hdr12(enc.hdr[a][0])
        out[duv] = aosoa4([c["bytes"][k] for c in recs], [c["bytes"][4 + k] for c in recs])
        out[sh] = _hdr12(enc.hdr[a][1])
        out[dh] = _pad16([c["bytes"][8 + k] for c in recs])
    out[4386] = vis_name.encode("latin-1") + b"\0"
    out[4414] = struct.pack(f"<{len(recs)}I", *[c["r"] for c in recs]) if unbound else None
    return out


def rebind_body(body, enc, vis_name):
    """A new MotionBody with the render mapping's sections replaced."""
    secs = list(body.sections)
    starts = [i for i, s in enumerate(secs) if s.type == 4374]
    rg = [i for i in starts if secs[i].payload[8] == 1]
    if len(rg) != 1:
        raise ValueError(f"body has {len(rg)} render mapping groups, expected 1")
    lo = rg[0]
    nxt = [i for i in starts if i > lo]
    hi = nxt[0] if nxt else len(secs)
    pay = section_payloads(enc, secs[lo].payload, vis_name)
    per_body = {t for ts in BODY_TB.values() for t in ts} | {4414}   # once per body, anywhere
    has4414 = any(s.type == 4414 for s in secs)
    anchor = 4386 if any(s.type == 4386 for s in secs[lo:hi]) else 4410
    new, seen = [], set()
    for i, s in enumerate(secs):
        t = s.type
        mine = (t in per_body) or (lo <= i < hi and t in pay)
        if mine and t not in seen:
            seen.add(t)
            if pay[t] is not None:
                new.append(mc.Section(t, pay[t]))
            if t == anchor and (t != 4386 or lo <= i < hi) and pay[4414] is not None and not has4414:
                new.append(mc.Section(4414, pay[4414]))      # first unbound vertex: add §4414
                seen.add(4414)
            continue
        new.append(s)
    missing = [t for t, p in pay.items() if p is not None and t not in seen]
    if missing:
        raise ValueError(f"donor body lacks sections {missing} in its render group")
    return mc.MotionBody(new)


def definition_problems(body):
    """Does the body's §4356 ClothDefinition agree with the sections present?

    Measured 2026-11-30 on 108 vanilla bodies (56 cloths): `MeshMappingsCount`
    (§4356 byte 24, ATK's ClothDefinition.Read) equals the number of §4374 mapping
    groups in 108/108. No §4356 byte tracks §4414: five cloths carry §4414 in one
    LOD and not the other under byte-identical §4356, and Ubisoft's Blake -> Bodark
    rebind changed only byte 24 (3 -> 1, the two LOD groups it dropped). So adding
    or removing §4414 needs no flag; adding or removing a mapping group would."""
    d = body.find(4356)
    groups = sum(1 for s in body.sections if s.type == 4374)
    if d is None or len(d.payload) < 25:
        return ["no §4356 ClothDefinition of the GRB length"]
    mmc = struct.unpack_from("<b", d.payload, 24)[0]
    return [] if mmc == groups else [f"§4356 MeshMappingsCount {mmc} != {groups} §4374 mapping groups"]


def find_visual_mesh(buf, start, end, lod):
    """Offsets of `u8 0 | u64 id | i16 lod | i16 4 | i16 4` in a LOD tail (the VisualMesh handle)."""
    pat = struct.pack("<hhh", lod, 4, 4)
    return [t for t in range(start + 1, end - 13) if buf[t + 8:t + 14] == pat and buf[t - 1] == 0]


def rebind(buf, lod, enc, vis_name=None, mesh_id=None, donor_mesh_id=None):
    """Return a new resource payload with LOD `lod` rebound to `enc`. -> (payload, notes)."""
    pkgs = mc.locate_clothpackages(buf)
    p = pkgs[lod]
    m = cm.read_mapping(buf, p.end)
    if m["problems"]:
        raise ValueError("donor mapping does not parse: " + "; ".join(m["problems"]))
    body = p.bodies[0]
    notes = []
    if vis_name is None:
        vis_name = cm_vis_name(body)
    newbody = rebind_body(body, enc, vis_name)
    newpkg = mc.ClothPackage(p.start, p.end, [newbody] + p.bodies[1:]).to_bytes()
    if struct.unpack_from("<i", buf, p.start - 4)[0] != p.end - p.start:
        raise ValueError("the i32 before the ClothPackage is not its length - unknown layout")
    nxt = pkgs[lod + 1].start if lod + 1 < len(pkgs) else len(buf)
    tail = bytearray(buf[m["end"]:nxt])
    if mesh_id is not None:
        hits = find_visual_mesh(buf, m["end"], nxt, lod)
        if donor_mesh_id is not None:
            hits = [t for t in hits if struct.unpack_from("<Q", buf, t)[0] == donor_mesh_id]
        if len(hits) != 1:
            raise ValueError(f"VisualMesh handle: {len(hits)} candidates in the LOD tail; "
                             "pass --donor-mesh-id to pick one")
        old = struct.unpack_from("<Q", buf, hits[0])[0]
        struct.pack_into("<Q", tail, hits[0] - m["end"], mesh_id)
        notes.append(f"VisualMesh 0x{old:X} -> 0x{mesh_id:X}")
    out = (buf[:p.start - 4] + struct.pack("<i", len(newpkg)) + newpkg
           + buf[p.end:m["start"] - 4] + struct.pack("<i", enc.render_count)
           + block_bytes(enc) + bytes(tail) + buf[nxt:])
    return out, notes


def render_section(body, t):
    """Payload of section `t` in the render mapping's group (or the body's only copy)."""
    inside = False
    for s in body.sections:
        if s.type == 4374:
            inside = s.payload[8] == 1
        elif s.type == t and (inside or t in (4414,) or 4403 <= t <= 4410):
            return s.payload
    return None


def cm_vis_name(body):
    s = None
    for x in body.sections:
        if x.type == 4374:
            s = x.payload[8] == 1
        if x.type == 4386 and s:
            return x.payload.rstrip(b"\0").decode("latin-1")
    return None


def default_vis_name(body, mesh_name):
    """`<mesh>_VIS_0x<suffix>_0`, the suffix taken from the body name (Ubisoft's pattern)."""
    mm = re.search(r"_(0x[0-9A-Fa-f]+)_\d+$", mc.body_name(body) or "")
    return f"{mesh_name}_VIS_{mm.group(1) if mm else '0x0'}_0"


# ---------------------------------------------------------------- Wildlands

def encode_grw(cage, verts, tie_rule="first"):
    """Wildlands' float SoftBodyVertexMapping per vertex: (tri, sim, h, u, v).
    Weights applied as (1-u-v, u, v) on sim (clothmap.read_vvm)."""
    out = []
    for v in verts:
        P = tuple(v["pos"])
        k, ks = choose(cage, P, tie_rule)
        sim = cage.tris[k]
        s = solve_position(P, [cage.pos[j] for j in sim], [cage.nrm[j] for j in sim])
        if s is None:
            s = (1 / 3, 1 / 3, 0.0)
        u, vv, h = s                     # GRB weights (u, vv, 1-u-vv) == GRW (1-a-b, a, b)
        out.append(dict(tri=k, sim=sim, h=h, u=vv, v=1 - u - vv, ties=len(ks)))
    return out


# ---------------------------------------------------------------- mesh inputs

def verts_from_atk(path, oodle=None):
    import atk_bridge as ab
    mesh = ab.read_mesh(path, oodle_dll=oodle)
    sc = float(mesh.Scale)
    out = []
    for v in mesh.Vertices:
        out.append(dict(pos=(v.Position.x * sc, v.Position.y * sc, v.Position.z * sc),
                        normal=(v.Normals.x, v.Normals.y, v.Normals.z),
                        tangent=(v.Tangents.x, v.Tangents.y, v.Tangents.z),
                        binormal=(v.Binormals.x, v.Binormals.y, v.Binormals.z)))
    name = str(mesh.Name) if mesh.Name else None
    if not name or name.isdigit():
        mm = re.match(r"\d+_-_(.+)\.data$", os.path.basename(path))
        name = mm.group(1) if mm else os.path.splitext(os.path.basename(path))[0]
    return dict(id=int(mesh.ID), name=name, verts=out)


def verts_from_json(path):
    import json
    d = json.load(open(path))
    def g(v, *ks):
        for k in ks:
            if k in v:
                return tuple(v[k][:3])
        return (0.0, 0.0, 1.0)
    verts = [dict(pos=g(v, "pos", "p"), normal=g(v, "normal", "n"), tangent=g(v, "tangent", "t"),
                  binormal=g(v, "binormal", "b")) for v in d["verts"]]
    for v, src in zip(verts, d["verts"]):
        if "bound" in src:
            v["bound"] = src["bound"]
    return dict(id=d.get("id"), name=d.get("name"), verts=verts)


def verts_from_grw(path):
    import grw_mesh
    name, payload = grw_mesh.load(path=path)
    vs = grw_mesh.vertices(payload, grw_mesh.parse(payload))
    return dict(id=struct.unpack_from("<Q", payload, 0)[0], name=name,
                verts=[dict(pos=v["pos"], normal=v["normal"], tangent=v["tangent"],
                            binormal=v["binormal"]) for v in vs])


# ---------------------------------------------------------------- checking against vanilla

def _pct(xs, p):
    s = sorted(xs)
    return s[min(len(s) - 1, int(p / 100.0 * len(s)))] if s else float("nan")


def rebuild_errors(m, verts):
    """Rebuild every bound vertex from a decoded mapping (clothmap) -> errors (mm, degrees).

    The binormal is compared with the stored binormal, sign forced onto T x N's side -
    what the shipped mappings carry (see the module docstring)."""
    pos, ang = [], {a: [] for a in ATTRS[1:]}
    for r, i in enumerate(m["table"]):
        if i == 0xFFFF:
            continue
        P, *dirs = cm.skin_record(m, i)
        v = verts[r]
        pos.append(1000 * _len(_sub(P, v["pos"])))
        n, t = _unit(tuple(v["normal"][:3])), _unit(tuple(v["tangent"][:3]))
        b = _unit(tuple(v["binormal"][:3]))
        if _dot(b, _cross(t, n)) < 0:
            b = _mul(b, -1.0)
        for a, d, ref in zip(ATTRS[1:], dirs, (n, t, b)):
            c = max(-1.0, min(1.0, _dot(d, ref)))
            ang[a].append(math.degrees(math.acos(c)))
    return pos, ang


def check_grb(path, lod, mesh, tie_rule="first", binormal="signed", quiet=False, guard=True, oodle=None):
    """Re-encode a shipped GRB mapping from its own mesh and compare. -> dict."""
    buf = mc.load_resource_payload(path, oodle)
    p = mc.locate_clothpackages(buf)[lod]
    ship = cm.read_mapping(buf, p.end)
    verts = mesh["verts"]
    if len(verts) != ship["after"]["render_count"]:
        raise ValueError(f"mesh has {len(verts)} vertices, the mapping {ship['after']['render_count']}")
    cage = Cage.from_lod(buf, p)
    mask = [t != 0xFFFF for t in ship["table"]]
    enc = encode(cage, verts, mask, tie_rule, binormal, guard=guard)
    tidx = {}
    for k, t in enumerate(cage.tris):
        tidx.setdefault(t, k)
    ship_tri = [tidx[r[1]] for r in ship["records"]]
    agree = sum(1 for c, t in zip(enc.recs, ship_tri) if c["tri"] == t)
    # values on Ubisoft's own triangles, to separate value error from triangle choice
    enc_t = encode(cage, verts, mask, tie_rule, binormal, triangles=ship_tri, guard=guard)
    gap = []                                  # how much farther Ubisoft's triangle is, where we differ
    for c, t in zip(enc.recs, ship_tri):
        if c["tri"] != t:
            P = verts[c["r"]]["pos"]
            d = [math.sqrt(closest_point_tri(P, *[cage.pos[j] for j in cage.tris[k]])[1]) for k in (c["tri"], t)]
            gap.append(1e6 * (d[1] - d[0]))
    rep = dict(name=os.path.basename(path), lod=lod, render=len(verts), bound=enc.bound,
               tri_agree=agree / max(1, enc.bound), ties=enc.stats["ties"],
               fallback=enc.stats["fallback"], clipped=enc.stats["clipped"], tri_gap_um=(_pct(gap, 50), max(gap)) if gap else (0, 0))
    # bytes
    exact, near1 = [0] * 12, [0] * 12
    for c, (raw, _s, _t) in zip(enc_t.recs, ship["records"]):
        for k in range(12):
            d = abs(c["bytes"][k] - raw[k])
            exact[k] += d == 0
            near1[k] += d <= 1
    n = max(1, enc.bound)
    rep["bytes_exact"] = [x / n for x in exact]
    rep["bytes_within1"] = [x / n for x in near1]
    theirs = [0] * 12                       # our values, quantized with THEIR header
    for c, (raw, _s, _t) in zip(enc_t.recs, ship["records"]):
        for k, a in enumerate(ATTRS):
            q = ship["quant"][a]
            hu = (q["min_uv"], q["scale_uv"], 0)
            hh = (q["min_h"], q["scale_h"], 0)
            for j, hd in ((0, hu), (1, hu), (2, hh)):
                theirs[4 * j + k] += quantize(c["f"][a][j], hd) == raw[4 * j + k]
    rep["bytes_exact_their_header"] = [x / n for x in theirs]
    # steps between our float values and Ubisoft's dequantized values (their header)
    steps = {a: [] for a in ATTRS}
    for c, i in zip(enc_t.recs, range(len(ship["records"]))):
        vals, _ = cm.dequantize(ship, i)
        for a in ATTRS:
            q = ship["quant"][a]
            for j, sc in ((0, q["scale_uv"]), (1, q["scale_uv"]), (2, q["scale_h"])):
                steps[a].append(abs(c["f"][a][j] - vals[a][j]) / sc if sc else 0.0)
    rep["value_steps_median"] = {a: _pct(steps[a], 50) for a in ATTRS}
    # geometry: write the encoding into the payload, decode it with clothmap
    newbuf, _ = rebind(buf, lod, enc, vis_name=cm_vis_name(p.bodies[0]))
    np_ = mc.locate_clothpackages(newbuf)[lod]
    mine = cm.read_mapping(newbuf, np_.end)
    rep["layout_problems"] = mine["problems"]
    chk = cm.check_sections(np_.bodies[0], mine)
    rep["clothmap_checks"] = (sum(chk.values()), len(chk))
    ours_p, ours_a = rebuild_errors(mine, verts)
    ship_p, ship_a = rebuild_errors(ship, verts)
    rep["pos_mm"] = dict(ours=(_pct(ours_p, 50), _pct(ours_p, 99), max(ours_p) if ours_p else 0),
                         shipped=(_pct(ship_p, 50), _pct(ship_p, 99), max(ship_p) if ship_p else 0))
    rep["deg_median"] = {a: (_pct(ours_a[a], 50), _pct(ship_a[a], 50)) for a in ATTRS[1:]}
    rep["deg_flipped"] = {a: (sum(x > 90 for x in ours_a[a]) / n, sum(x > 90 for x in ship_a[a]) / n)
                          for a in ATTRS[1:]}
    # structure against the shipped body
    sb = p.bodies[0]
    nb = np_.bodies[0]
    same = {}
    for t in (4393, 4414):
        a_, b_ = render_section(sb, t), render_section(nb, t)
        same[t] = (a_ is None and b_ is None) or (a_ is not None and b_ is not None and a_ == b_)
    same["table"] = mine["table"] == ship["table"]
    same["section order"] = [s.type for s in sb.sections] == [s.type for s in nb.sections]
    same["section sizes"] = [len(s.payload) for s in sb.sections] == [len(s.payload) for s in nb.sections]
    same["payload length"] = len(newbuf) == len(buf)
    rep["same_as_shipped"] = same
    pk = mc.locate_clothpackages(buf)
    nxt = pk[lod + 1].start if lod + 1 < len(pk) else len(buf)
    hits = find_visual_mesh(buf, ship["end"], nxt, lod)
    ids = [struct.unpack_from("<Q", buf, t)[0] for t in hits]
    rep["visual_mesh"] = (len(hits), mesh.get("id") in ids if mesh.get("id") is not None else None)
    hdr = {}
    for a in ATTRS:
        q = ship["quant"][a]
        hdr[a] = ((enc_t.hdr[a][0][0], enc_t.hdr[a][0][1]), (q["min_uv"], q["scale_uv"]))
    rep["headers_uv"] = hdr
    if not quiet:
        print_grb(rep)
    return rep


def print_grb(r):
    print(f"\n  {r['name']}  LOD{r['lod']}: {r['render']} render verts, {r['bound']} bound")
    print(f"    triangle = Ubisoft's §4393: {r['tri_agree']:.2%}   (ties on a shared edge/vertex: "
          f"{r['ties']}; fallback solves: {r['fallback']}; where we differ, theirs is farther by "
          f"median {r['tri_gap_um'][0]:.1f} um, max {r['tri_gap_um'][1]:.1f} um)")
    if any(r["clipped"].values()):
        print("    range guard clamped (records): " + ", ".join(f"{a} {n}" for a, n in r["clipped"].items() if n))
    be, b1, bt = r["bytes_exact"], r["bytes_within1"], r["bytes_exact_their_header"]
    print("    bytes on Ubisoft's triangles: exact / within 1 [exact with THEIR header]:")
    for k, a in enumerate(ATTRS):
        print(f"      {a:<9} u {be[k]:.0%}/{b1[k]:.0%} [{bt[k]:.0%}]  v {be[4 + k]:.0%}/{b1[4 + k]:.0%} "
              f"[{bt[4 + k]:.0%}]  h {be[8 + k]:.0%}/{b1[8 + k]:.0%} [{bt[8 + k]:.0%}]   "
              f"(median |ours - theirs| = {r['value_steps_median'][a]:.2f} steps)")
    po, ps = r["pos_mm"]["ours"], r["pos_mm"]["shipped"]
    print(f"    rebuilt position vs the mesh, median / p99 / max mm:  ours {po[0]:.3f} / {po[1]:.2f} / "
          f"{po[2]:.2f}   shipped {ps[0]:.3f} / {ps[1]:.2f} / {ps[2]:.2f}")
    print("    rebuilt directions, median degrees (ours / shipped):  " + "   ".join(
        f"{a} {o:.2f} / {s:.2f}" for a, (o, s) in r["deg_median"].items()))
    fl = {a: v for a, v in r["deg_flipped"].items() if v[0] > 0.01 or v[1] > 0.01}
    if fl:
        print("    anti-parallel (>90 deg), ours / shipped: " + "   ".join(
            f"{a} {o:.0%} / {s:.0%}" for a, (o, s) in fl.items()))
    print(f"    written and re-read by clothmap: layout {'OK' if not r['layout_problems'] else r['layout_problems']}, "
          f"block<->body checks {r['clothmap_checks'][0]}/{r['clothmap_checks'][1]}")
    print("    same as shipped: " + ", ".join(f"{k} {'yes' if v else 'NO'}" for k, v in r["same_as_shipped"].items()))
    n, hit = r["visual_mesh"]
    print(f"    VisualMesh handle candidates in the LOD tail: {n}; the mesh's own ID among them: {hit}")


def check_grw(path, lod, mesh, tie_rule="first", quiet=False):
    """Regenerate a shipped Wildlands mapping from geometry and compare. -> dict."""
    buf = mc.load_resource_payload(path)
    p = mc.locate_clothpackages(buf)[lod]
    ship = cm.read_vvm(buf, p.end)
    verts = mesh["verts"]
    if len(verts) != len(ship["records"]):
        raise ValueError(f"mesh has {len(verts)} vertices, the mapping {len(ship['records'])}")
    cage = Cage.from_lod(buf, p)
    ours = encode_grw(cage, verts, tie_rule)
    agree = sum(1 for o, s in zip(ours, ship["records"]) if o["tri"] == s["tri"])
    dw, dh = [], []
    pe_o, pe_s = [], []
    for k, (o, s) in enumerate(zip(ours, ship["records"])):
        if o["tri"] == s["tri"]:
            dw.append(max(abs(o["u"] - s["u"]), abs(o["v"] - s["v"])))
            dh.append(1000 * abs(o["h"] - s["h"]))
        X3 = [cage.pos[j] for j in o["sim"]]; N3 = [cage.nrm[j] for j in o["sim"]]
        w = (1 - o["u"] - o["v"], o["u"], o["v"])
        P = _add(_lerp3(X3, w), _mul(_lerp3(N3, w), o["h"]))
        pe_o.append(1000 * _len(_sub(P, verts[k]["pos"])))
        pe_s.append(1000 * _len(_sub(cm.vvm_position(ship, k), verts[k]["pos"])))
    rep = dict(name=os.path.basename(path), lod=lod, verts=len(verts), tri_agree=agree / max(1, len(ours)),
               ties=sum(o["ties"] > 1 for o in ours),
               weight_diff=(_pct(dw, 50), _pct(dw, 99)), h_diff_mm=(_pct(dh, 50), _pct(dh, 99)),
               pos_mm=dict(ours=(_pct(pe_o, 50), _pct(pe_o, 99), max(pe_o)),
                           shipped=(_pct(pe_s, 50), _pct(pe_s, 99), max(pe_s))),
               skin=sum(s["skin"] for s in ship["records"]))
    if not quiet:
        print(f"\n  {rep['name']}  LOD{lod} [Wildlands]: {rep['verts']} verts, UseVisualSkinning on {rep['skin']}")
        print(f"    triangle = Ubisoft's TriangleIndex: {rep['tri_agree']:.2%}  (ties: {rep['ties']})")
        print(f"    on the same triangle: weights differ median {rep['weight_diff'][0]:.2e}, p99 "
              f"{rep['weight_diff'][1]:.2e};  h differs median {rep['h_diff_mm'][0]:.4f} mm, p99 "
              f"{rep['h_diff_mm'][1]:.3f} mm")
        po, ps = rep["pos_mm"]["ours"], rep["pos_mm"]["shipped"]
        print(f"    rebuilt position vs the mesh, median / p99 / max mm:  ours {po[0]:.4f} / {po[1]:.3f} / "
              f"{po[2]:.3f}   shipped {ps[0]:.3f} / {ps[1]:.2f} / {ps[2]:.2f}")
    return rep


# ---------------------------------------------------------------- selftest

def _synthetic(seed=7, nx=7, ny=6):
    """A curved, non-uniform cage and a render mesh around it."""
    rnd = random.Random(seed)
    pos, idx = [], []
    for j in range(ny):
        for i in range(nx):
            x, y = 0.06 * i + rnd.uniform(-0.01, 0.01), 0.07 * j + rnd.uniform(-0.01, 0.01)
            pos.append((x, y, 0.15 * math.sin(3 * x) + 0.1 * y * y))
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
            idx += [a, b, d, a, d, c]
    acc = [(0.0, 0.0, 0.0)] * len(pos)
    for k in range(0, len(idx), 3):
        a, b, c = idx[k:k + 3]
        fn = _cross(_sub(pos[b], pos[a]), _sub(pos[c], pos[a]))
        for v in (a, b, c):
            acc[v] = _add(acc[v], fn)
    nrm = [_unit(n) for n in acc]
    cage = Cage(pos, nrm, idx)
    verts = []
    for _ in range(300):
        k = rnd.randrange(len(cage.tris))
        t = cage.tris[k]
        w1, w2 = rnd.random(), rnd.random()
        if w1 + w2 > 1:
            w1, w2 = 1 - w1, 1 - w2
        P, NP = forward_position([cage.pos[j] for j in t], [cage.nrm[j] for j in t], w1, w2,
                                 rnd.uniform(-0.012, 0.012))
        tt = _unit(_cross(NP, (0.3, 1.0, 0.2)))
        verts.append(dict(pos=P, normal=_unit(_add(NP, (rnd.uniform(-.2, .2), rnd.uniform(-.2, .2), 0))),
                          tangent=tt, binormal=_unit(_cross(tt, NP))))
    verts.append(dict(pos=(0.2, 0.2, 0.6), normal=(0, 0, 1), tangent=(1, 0, 0), binormal=(0, 1, 0)))  # far away
    return cage, verts


def _lod_buffer(cage, enc):
    """The bytes clothmap.read_mapping expects after a ClothPackage, for a synthetic cage."""
    out = bytearray(struct.pack("<i", 0))
    out += struct.pack("<i", len(cage.pos)) + b"".join(struct.pack("<3f", *p) for p in cage.pos)
    out += struct.pack("<i", len(cage.nrm)) + b"".join(struct.pack("<3f", *n) for n in cage.nrm)
    flat = [j for t in cage.tris for j in t]
    out += struct.pack("<i", len(flat)) + struct.pack(f"<{len(flat)}H", *flat)
    out += struct.pack("<ii", 0, enc.render_count)
    return bytes(out) + block_bytes(enc)


def selftest():
    fails = []

    def ok(cond, what):
        print(f"  [{'ok' if cond else 'FAIL'}] {what}")
        if not cond:
            fails.append(what)

    cage, verts = _synthetic()
    # 1. the inverse is exact where it should be
    worst = 0.0
    for k in range(len(cage.tris)):
        t = cage.tris[k]
        X3, N3 = [cage.pos[j] for j in t], [cage.nrm[j] for j in t]
        for (u, v, h) in ((0.2, 0.3, 0.01), (-0.3, 1.1, -0.02), (0.6, 0.1, 0.0)):
            P, _ = forward_position(X3, N3, u, v, h)
            s = solve_position(P, X3, N3)
            worst = max(worst, max(abs(s[0] - u), abs(s[1] - v), abs(s[2] - h)) if s else 1)
    ok(worst < 1e-9, f"solve_position inverts the forward rule (worst {worst:.1e})")
    # 1b. splayed normals give several roots; the most interior one must win
    X3 = [(0.0, 0.0, 0.0), (0.1, 0.0, 0.0), (0.0, 0.1, 0.0)]
    ctr = (0.1 / 3, 0.1 / 3, 0.0)
    N3 = [_unit(_add(_mul(_sub(x, ctr), 12.0), (0, 0, 1))) for x in X3]
    bad = 0
    for u in (0.1, 0.3, 0.6):
        for v in (0.1, 0.3):
            for h in (-0.15, -0.08, 0.08, 0.15):
                P, _ = forward_position(X3, N3, u, v, h)
                s = solve_position(P, X3, N3)
                if s is None or _len(_sub(forward_position(X3, N3, *s)[0], P)) > 1e-7 \
                        or _outside(s[0], s[1]) > _outside(u, v) + 1e-9:
                    bad += 1
    ok(bad == 0, f"several roots: the most interior one is chosen ({bad} of 24 wrong)")
    # 2. quantization headers follow the shipped rule
    hdr = make_header([-0.31, 0.2, 1.17])
    ok(f32(hdr[0] + f32(254.5 * hdr[1])) == hdr[2] and quantize(1.17, hdr) == 254 and quantize(-0.31, hdr) == 0,
       "header: max = f32(min + 254.5*scale), data span 0..254")
    # 3. encode, serialize, decode with clothmap, rebuild
    mask = bound_mask(cage, verts, "near:0.05")
    ok(mask[-1] is False and sum(mask) == len(verts) - 1, "near:0.05 leaves the far vertex skinned only")
    enc = encode(cage, verts, mask)
    buf = _lod_buffer(cage, enc)
    m = cm.read_mapping(buf, 0)
    ok(not m["problems"], "clothmap reads the block: " + ("layout OK" if not m["problems"] else "; ".join(m["problems"])))
    ok(m["table"][-1] == 0xFFFF and m["bound"] == enc.bound, "table: 0xFFFF for skinned-only, records in order")
    pe, ang = rebuild_errors(m, verts)
    ok(_pct(pe, 50) < 0.2 and max(pe) < 1.0, f"position rebuilt to median {_pct(pe, 50):.3f} mm, max {max(pe):.3f} mm")
    ok(all(_pct(ang[a], 50) < 1.0 for a in ATTRS[1:]),
       "directions rebuilt to median " + ", ".join(f"{a} {_pct(ang[a], 50):.2f} deg" for a in ATTRS[1:]))
    ok(all(c["tri"] == choose(cage, verts[c["r"]]["pos"])[0] for c in enc.recs), "triangle = nearest cage triangle")
    # 4. MotionBody sections: build a body in the shipped section order, run clothmap's checks
    pay = section_payloads(enc, bytes(19), "Synthetic_LOD0_VIS_0x1_0")
    order = [4374, 4393, 4376, 4389, 4377, 4390, 4379, 4391, 4380, 4392,
             4403, 4404, 4405, 4406, 4407, 4408, 4409, 4410, 4386, 4414]
    head = bytearray(pay[4374]); head[8] = 1
    body = mc.MotionBody([mc.Section(t, bytes(head) if t == 4374 else pay[t]) for t in order if pay.get(t) is not None])
    chk = cm.check_sections(body, m)
    ok(all(chk.values()), f"clothmap's block<->body checks {sum(chk.values())}/{len(chk)}")
    ok(struct.unpack_from(f"<{enc.bound}I", pay[4414], 0) == tuple(r for r, t in enumerate(m["table"]) if t != 0xFFFF),
       "§4414 = render index of each record")
    ok(list(struct.unpack_from(f"<{enc.bound}H", pay[4393], 0)) == [c["tri"] for c in enc.recs],
       "§4393 = cage triangle of each record")
    ok(all(len(pay[t]) % 16 == 0 for t in (4389, 4390, 4391, 4392, 4404, 4406, 4408, 4410)),
       "SIMD sections padded to 16 bytes")
    # 5. rebind_body keeps foreign sections and swaps the group
    donor = mc.MotionBody([mc.Section(513, b"Sim_X_LOD0_0x1_0\0")] + [mc.Section(t, b"\x01" * 19 if t == 4374 else b"old")
                                                                     for t in order[:-1]] + [mc.Section(4357, b"keep")])
    donor.sections[1] = mc.Section(4374, bytes(8) + b"\x01" + bytes(10))
    nb = rebind_body(donor, enc, "N_VIS_0x1_0")
    ok([s.type for s in nb.sections] == [513] + order + [4357] and nb.sections[-1].payload == b"keep",
       "rebind_body: same order, §4414 inserted after §4386, other sections untouched")
    # 6. Wildlands floats
    g = encode_grw(cage, verts[:-1])
    pe = [1000 * _len(_sub(_add(_lerp3([cage.pos[j] for j in o["sim"]], (1 - o["u"] - o["v"], o["u"], o["v"])),
                                     _mul(_lerp3([cage.nrm[j] for j in o["sim"]], (1 - o["u"] - o["v"], o["u"], o["v"])), o["h"])),
                                verts[k]["pos"])) for k, o in enumerate(g)]
    ok(max(pe) < 1e-6, f"Wildlands (1-u-v, u, v) floats rebuild exactly (max {max(pe):.1e} mm)")
    print("selftest:", "PASS" if not fails else f"FAIL ({len(fails)})")
    return 0 if not fails else 1


# ---------------------------------------------------------------- CLI

def _opt(args, name, default=None, conv=str):
    if name in args:
        k = args.index(name)
        v = conv(args[k + 1])
        del args[k:k + 2]
        return v
    return default


def _int(x):
    return int(x, 0)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    args = list(argv[1:])
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 1
    if args[0] == "--selftest":
        return selftest()
    cmd = args.pop(0)
    lod = _opt(args, "--lod", 0, int)
    tie = _opt(args, "--tie", "first")
    binormal = _opt(args, "--binormal", "signed")
    guard = "--no-guard" not in args
    oodle = _opt(args, "--oodle")          # oo2core_7_win64.dll, for a donor .data outside the game tree
    if not guard:
        args.remove("--no-guard")
    mesh_path = _opt(args, "--mesh")
    json_path = _opt(args, "--mesh-json")
    grw_path = _opt(args, "--grw-mesh")
    if mesh_path:
        mesh = verts_from_atk(mesh_path, oodle)
    elif json_path:
        mesh = verts_from_json(json_path)
    elif grw_path:
        mesh = verts_from_grw(grw_path)
    else:
        print("give the render mesh: --mesh <GRB mesh.data> | --mesh-json <file> | --grw-mesh <GRW mesh.data>")
        return 1
    if cmd == "check":
        for path in args:
            if grw_path:
                check_grw(path, lod, mesh, tie)
            else:
                check_grb(path, lod, mesh, tie, binormal, guard=guard, oodle=oodle)
        return 0
    if cmd == "bind":
        out = _opt(args, "--out")
        policy = _opt(args, "--bind", "near:0.03")
        vis = _opt(args, "--vis-name")
        mesh_id = _opt(args, "--mesh-id", mesh.get("id"), _int)
        donor_id = _opt(args, "--donor-mesh-id", None, _int)
        if not args or not out:
            print("bind needs a donor cloth and --out <file.Cloth>")
            return 1
        buf = mc.load_resource_payload(args[0], oodle)
        p = mc.locate_clothpackages(buf)[lod]
        donor = cm.read_mapping(buf, p.end)
        cage = Cage.from_lod(buf, p)
        mask = bound_mask(cage, mesh["verts"], policy, donor["table"])
        enc = encode(cage, mesh["verts"], mask, tie, binormal, guard=guard)
        if vis is None:
            pk = mc.locate_clothpackages(buf)
            nxt = pk[lod + 1].start if lod + 1 < len(pk) else len(buf)
            old_ids = [struct.unpack_from("<Q", buf, t)[0] for t in find_visual_mesh(buf, donor["end"], nxt, lod)]
            name = mesh.get("name") or ""
            if mesh_id is not None and mesh_id in old_ids:
                vis = cm_vis_name(p.bodies[0])          # the donor's own mesh: keep its name
            elif not name or name.isdigit():
                vis = cm_vis_name(p.bodies[0])
                print(f"  NOTE: the mesh has no usable name ({name!r}); §4386 kept as the donor's. "
                      "Pass --vis-name <Mesh>_VIS_0x<suffix>_0 to set it.")
            else:
                vis = default_vis_name(p.bodies[0], name)
        newbuf, notes = rebind(buf, lod, enc, vis, mesh_id, donor_id)
        np_ = mc.locate_clothpackages(newbuf)[lod]
        mine = cm.read_mapping(newbuf, np_.end)
        chk = cm.check_sections(np_.bodies[0], mine)
        pe, ang = rebuild_errors(mine, mesh["verts"])
        if mine["problems"] or not all(chk.values()):
            print("REFUSING to write: the result does not re-read cleanly:", mine["problems"],
                  [k for k, v in chk.items() if not v])
            return 2
        defs = definition_problems(np_.bodies[0])
        if defs:
            print("REFUSING to write: " + "; ".join(defs))
            return 2
        open(out, "wb").write(newbuf)
        print(f"  bound {enc.bound} of {enc.render_count} render vertices ({policy}) to "
              f"{len(cage.pos)}-vertex cage, LOD{lod}; §4386 = {vis}")
        for n in notes:
            print("  " + n)
        if any(enc.stats["clipped"].values()):
            print("  range guard clamped (records): " + ", ".join(f"{a} {n}" for a, n in enc.stats["clipped"].items() if n))
        print(f"  rebuilt from the cage: position median {_pct(pe, 50):.3f} mm, max {max(pe) if pe else 0:.2f} mm; "
              + ", ".join(f"{a} {_pct(ang[a], 50):.2f} deg" for a in ATTRS[1:]))
        print(f"  wrote {out} ({len(newbuf)} bytes; donor {len(buf)}). NOT tested in game.")
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
