#!/usr/bin/env python3
"""
make_spec.py - write rig.json, the poncho chain rig, from a few readable numbers.

    python examples/poncho-rig/make_spec.py <donor skeleton .data> > examples/poncho-rig/rig.json

One JSON drives both tools:

    python tools/skeleton_bones.py <donor> --spec rig.json --out bones.data
    python tools/reflex3_write.py bones.data --generate rig.json --body <Regular_Male_Body_Skl.data> --append --out 1_-_<donor name>.data

WHAT IT BUILDS (see README.md beside this file for why):
  six strands - front, side and back, left and right - each a static anchor bone
  `T_Poncho_<S>` under Spine2 at the shoulder line and four physics links
  `RFX_Poncho_<S>_01..04` below it: the first 8 cm from the anchor, then 12 cm apart.
  The records copy Tsec_Herzog_Hair_Skeleton's four-link strand (template 1 of
  reference/reflex3-chain-templates.md) value for value.

THE FRAME, copied from the hair rather than guessed. On all six four-link Herzog
strands the root link's local X runs down the strand, local +Y points out of the
head, and the strand's rest curvature bends about local Z. With the one-sided
fore-aft limit `[0, +25]` that reads as: swing 2 turns the link about Z, and its
positive side tilts the link toward +Y, away from the body. (Inferred from
geometry, not from the runtime.) So every strand here is built with X down the
panel, +Y out of the body and Z = X x Y, and one set of limits serves all six -
no sign is mirrored for the back panels.

The donor is only read for Spine2's bind transform (the anchors' parent), which
every Spine2-carrying rig copies from Regular_Male_Body_Skl. Positions are in the
body rig's frame: +x forward, +y the character's left, +z up, Hips at the origin.
Read-only; writes the spec to stdout.
"""
import sys, os, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

# ---------------------------------------------------------------- the readable part
LINK0 = 0.08            # anchor -> first physics link (the yoke over the shoulder stays put)
LINK = 0.12             # link to link; four links put the hem ~0.55 m below the anchor
STRANDS = [
    # name, anchor position (m), lean of the panel from straight down (deg), lean toward
    ("FL", (+0.14, +0.10, 0.56), 12.0, "front"),
    ("FR", (+0.14, -0.10, 0.56), 12.0, "front"),
    ("SL", (-0.02, +0.22, 0.58), 35.0, "left"),     # over the A-posed arm (~38 deg)
    ("SR", (-0.02, -0.22, 0.58), 35.0, "right"),
    ("BL", (-0.19, +0.10, 0.56), 10.0, "back"),
    ("BR", (-0.19, -0.10, 0.56), 10.0, "back"),
]
# template 1 (Tsec_Herzog_Hair_Skeleton, a four-link strand), root to tip
LINKS = [
    {"swing1": [-10, 10], "swing2": [0, 25], "mass": 0.4, "p3": 0.6},
    {"swing1": [-15, 15], "swing2": [-1, 30], "mass": 0.3, "p3": 0.6},
    {"swing1": [-20, 20], "swing2": [-3, 35], "mass": 0.2, "p3": 0.6},
    {"swing1": [-25, 25], "swing2": [-5, 40], "mass": 0.1, "p3": 0.6},
]
H = 0.964               # character-space lift of the regular male body (reflex3_write MALE_H)


# ---------------------------------------------------------------- maths (x, y, z, w quaternions)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qconj(q):
    return (-q[0], -q[1], -q[2], q[3])


def qrot(q, v):
    p = qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qconj(q))
    return p[:3]


def quat_from_axes(X, Y, Z):
    """Unit quaternion whose rotation sends local x, y, z to the given global axes."""
    m00, m01, m02 = X[0], Y[0], Z[0]
    m10, m11, m12 = X[1], Y[1], Z[1]
    m20, m21, m22 = X[2], Y[2], Z[2]
    tr = m00 + m11 + m22
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = ((m21 - m12) / s, (m02 - m20) / s, (m10 - m01) / s, 0.25 * s)
    elif m00 > m11 and m00 > m22:
        s = math.sqrt(1.0 + m00 - m11 - m22) * 2
        q = (0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s)
    elif m11 > m22:
        s = math.sqrt(1.0 + m11 - m00 - m22) * 2
        q = ((m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s)
    else:
        s = math.sqrt(1.0 + m22 - m00 - m11) * 2
        q = ((m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s)
    n = math.sqrt(sum(c * c for c in q))
    q = tuple(c / n for c in q)
    return q if q[3] >= 0 else tuple(-c for c in q)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def strand_axes(lean_deg, toward):
    """X down the panel (leaning `toward` by lean_deg), +Y out of the body, Z = X x Y."""
    s, c = math.sin(math.radians(lean_deg)), math.cos(math.radians(lean_deg))
    out = {"front": (1, 0, 0), "back": (-1, 0, 0), "left": (0, 1, 0), "right": (0, -1, 0)}[toward]
    X = tuple(s * o for o in out[:2]) + (-c,)
    Y = tuple(c * o for o in out[:2]) + (s,)
    return X, Y, cross(X, Y)


def r6(v):
    return [round(float(x), 6) for x in v]


# ---------------------------------------------------------------- spine2 from the donor
def spine2_of(path):
    import reflex3_write as W
    from data_inspect import read_cfd, walk, Oodle, find_oodle
    oodle = Oodle(find_oodle(path))
    if not oodle.ok:
        raise SystemExit("no Oodle DLL found beside the donor or above it")
    raw = open(path, "rb").read()
    _, o, _ = read_cfd(raw, 0, oodle); files, _, _ = read_cfd(raw, o, oodle)
    pay = next(r.payload for r in walk(files)[0] if r.type_id == W.SKELETON_TYPE)
    s2 = W.crc("Spine2")
    b = next((b for b in W.parse_bones(pay) if b["name"] == s2), None)
    if b is None:
        raise SystemExit("the donor skeleton has no Spine2")
    return tuple(b["gpos"][:3]), tuple(b["grot"][:4])


def build(spine2_pos, spine2_rot):
    """`_global` on each bone is the bind transform in the body frame - what the
    placeholder mesh script builds from. Both tools ignore keys they do not read."""
    inv = qconj(spine2_rot)
    bones, records = [], []
    for name, pos, lean, toward in STRANDS:
        X, Y, Z = strand_axes(lean, toward)
        qa = quat_from_axes(X, Y, Z)
        rel = tuple(p - q for p, q in zip(pos, spine2_pos))
        anchor = f"T_Poncho_{name}"
        bones.append({"name": anchor, "parent": "Spine2", "pos": r6(qrot(inv, rel)), "rot": r6(qmul(inv, qa)),
                      "_global": {"pos": r6(pos), "rot": r6(qa)}})
        parent, gpos = anchor, pos
        for k, rec in enumerate(LINKS, 1):
            link = f"RFX_Poncho_{name}_{k:02d}"
            step = LINK0 if k == 1 else LINK
            gpos = tuple(p + step * x for p, x in zip(gpos, X))
            bones.append({"name": link, "parent": parent, "pos": [step, 0.0, 0.0],
                          "_global": {"pos": r6(gpos), "rot": r6(qa)}})
            records.append(dict({"bone": link, "parent": parent}, **rec))
            parent = link
    return {
        "_comment": "Poncho chain rig: six four-link strands under Spine2, template-1 (hair strand) limits. "
                    "Generated by examples/poncho-rig/make_spec.py; feeds tools/skeleton_bones.py --spec "
                    "and tools/reflex3_write.py --generate. Inferred, not tested in game.",
        "h": H,
        "_spine2": {"pos": r6(spine2_pos), "rot": r6(spine2_rot)},
        "bones": bones,
        "records": records,
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__); return 1
    pos, rot = spine2_of(argv[1])
    spec = build(pos, rot)
    json.dump(spec, sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
