r"""
placeholder_poncho.py - a throwaway poncho mesh weighted to the rig in rig.json.

Runs INSIDE Blender through the bridge (no window):

    set PONCHO_SPEC=examples\poncho-rig\rig.json
    set PONCHO_OUT=<scratch>\placeholder_poncho.glb
    python tools\blender\grbblend.py run --script examples\poncho-rig\placeholder_poncho.py

What it builds. Everything is laid out in the body rig's frame (+x forward, +y left,
+z up, Hips at 0) and then moved into GRB's MESH space before export: the character
frame `W` the physics record uses (2026-09-20) - x = the character's left, y = its
back, z = height above the ground (body z + h, 0.964 m) - in metres. That is where
the samFisher top's own vertices sit (its `LocalExtent` is x -0.53..+0.54,
y -0.14..+0.20, z 1.04..1.67), and ATK's importer takes GLB coordinates as they
are, with no y-up turn (checked 2026-11-29), so the GLB is written z-up.
  * an armature: Spine2 plus every bone of rig.json, at its `_global` bind pose
  * six flat panels, one per strand, 0.56 m long down the strand's X axis, each
    weighted down its own chain: the top 8 cm to the static anchor `T_Poncho_*`,
    then each 12 cm to the link that pivots at its top, with a 6 cm linear
    blend across every pivot (two influences at most)
  * a yoke ring from the neck out to the shoulder line, weighted to Spine2 only
  * one UV map and one colour attribute, because ATK's importer asks for both

It is a test object, not a garment: panels do not join, nothing is UV-laid-out,
and no vanilla weights are borrowed. It exists so rebind_check.py can be run
against the generated skeleton, and so the first in-game test has something
painted on the new bones. Writes only PONCHO_OUT.
"""
import os, json, math
import bpy, bmesh
from mathutils import Vector, Quaternion

spec = json.load(open(os.environ["PONCHO_SPEC"], encoding="utf-8"))
out = os.environ["PONCHO_OUT"]
STRAND_LEN = 0.56
ROWS, COLS = 15, 5
WIDTH = {"F": 0.18, "B": 0.18, "S": 0.16}
BLEND = 0.03


def q_of(r):
    return Quaternion((r[3], r[0], r[1], r[2]))


H = float(spec.get("h", 0.964))
QW = Quaternion((0.0, 0.0, 1.0), -math.pi / 2)            # W's turn: body +x -> mesh -y


def to_mesh(p):
    """Body frame -> GRB mesh space: (x, y, z) -> (y, -x, z + h)."""
    return Vector((p[1], -p[0], p[2] + H))


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# ---------------------------------------------------------------- armature
s2 = spec["_spine2"]
glob = {"Spine2": (to_mesh(s2["pos"]), QW @ q_of(s2["rot"]))}
parent = {"Spine2": None}
for b in spec["bones"]:
    glob[b["name"]] = (to_mesh(b["_global"]["pos"]), QW @ q_of(b["_global"]["rot"]))
    parent[b["name"]] = b["parent"]

arm_data = bpy.data.armatures.new("PonchoRig")
arm = bpy.data.objects.new("PonchoRig", arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = {}
for name, (p, q) in glob.items():
    e = arm_data.edit_bones.new(name)
    e.head = p
    e.tail = p + (q @ Vector((1, 0, 0))) * (0.12 if name != "Spine2" else 0.15)
    e.align_roll(q @ Vector((0, 0, 1)))
    eb[name] = e
for name, par in parent.items():
    if par:
        eb[name].parent = eb[par]
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------------------------------------------------------- mesh
me = bpy.data.meshes.new("PlaceholderPoncho")
obj = bpy.data.objects.new("PlaceholderPoncho", me)
bpy.context.scene.collection.objects.link(obj)
bm = bmesh.new()
weights = []                        # per vertex: {bone: w}

strands = sorted({b["name"][len("T_Poncho_"):] for b in spec["bones"] if b["name"].startswith("T_Poncho_")})
for s in strands:
    anchor = f"T_Poncho_{s}"
    chain = [anchor] + [b["name"] for b in spec["bones"] if b["name"].startswith(f"RFX_Poncho_{s}_")]
    pivots = [0.0]
    for b in spec["bones"]:
        if b["name"] in chain[1:]:
            pivots.append(pivots[-1] + b["pos"][0])
    p0, q = glob[anchor]
    X, Y, Z = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0)), q @ Vector((0, 0, 1))
    w = WIDTH[s[0]]
    grid = []
    for i in range(ROWS):
        d = STRAND_LEN * i / (ROWS - 1)
        row = []
        for j in range(COLS):
            t = -w / 2 + w * j / (COLS - 1)
            row.append(bm.verts.new(p0 + X * d + Z * t + Y * 0.005))
            k = max(n for n, pv in enumerate(pivots) if pv <= d + 1e-9)
            wt = {chain[k]: 1.0}
            if k >= 1 and d - pivots[k] < BLEND:            # blend across the pivot above
                a = 0.5 + (d - pivots[k]) / (2 * BLEND)
                wt = {chain[k]: a, chain[k - 1]: 1 - a}
            elif k + 1 < len(pivots) and pivots[k + 1] - d < BLEND:   # and the one below
                a = 0.5 + (pivots[k + 1] - d) / (2 * BLEND)
                wt = {chain[k]: a, chain[k + 1]: 1 - a}
            weights.append(wt)
        grid.append(row)
    for i in range(ROWS - 1):
        for j in range(COLS - 1):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))

# yoke: a ring from the neck (r 0.09) to the shoulder line (r 0.22), Spine2 only
c_in, c_out = to_mesh((-0.02, 0.0, 0.60)), to_mesh((-0.02, 0.0, 0.565))
SEG = 16
inner, outer = [], []
for k in range(SEG):
    a = 2 * math.pi * k / SEG
    d = Vector((math.cos(a), math.sin(a), 0.0))
    inner.append(bm.verts.new(c_in + d * 0.09)); weights.append({"Spine2": 1.0})
    rx, ry = 0.24, 0.17                                     # an ellipse: wide across the shoulders (mesh x)
    outer.append(bm.verts.new(c_out + Vector((math.cos(a) * rx, math.sin(a) * ry, 0.0)))); weights.append({"Spine2": 1.0})
for k in range(SEG):
    n = (k + 1) % SEG
    bm.faces.new((inner[k], inner[n], outer[n], outer[k]))

bm.to_mesh(me)
bm.free()

for name in glob:
    obj.vertex_groups.new(name=name)
for vi, wt in enumerate(weights):
    for name, v in wt.items():
        obj.vertex_groups[name].add([vi], v, "REPLACE")

me.uv_layers.new(name="UVMap")
for poly in me.polygons:                                    # a planar projection; nothing depends on it
    for li in poly.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        me.uv_layers[0].data[li].uv = (co.x + 0.5, co.z - 0.9)
col = me.color_attributes.new(name="Col", type="BYTE_COLOR", domain="CORNER")
for c in col.data:
    c.color = (1.0, 1.0, 1.0, 1.0)

obj.parent = arm
mod = obj.modifiers.new("Armature", "ARMATURE")
mod.object = arm

export_glb(out, export_yup=False)                          # noqa: F821 - provided by the bridge
unweighted = sum(1 for wt in weights if not wt)
result = {"vertices": len(weights), "faces": len(me.polygons), "bones": len(glob),
          "strands": strands, "unweighted": unweighted, "out": out,
          "bounds": [[round(min(v.co[i] for v in me.vertices), 3), round(max(v.co[i] for v in me.vertices), 3)] for i in range(3)]}
