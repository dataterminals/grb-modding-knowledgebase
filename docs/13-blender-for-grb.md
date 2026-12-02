# 13 — Blender for GRB, from a standing start

A primer for someone who has rigged a player model before — in Garry's Mod, Source, or
anywhere else — but has never really used Blender. It assumes you understand **weight
painting** and **bones** conceptually, and skips explaining them. What it gives you is
**Blender's vocabulary and UI for things you already understand**, plus the handful of
GRB-specific rules that will bite you.

Read [`07-modding-workflow.md`](07-modding-workflow.md) for the pipeline this sits inside,
and [`10-meshes-and-skeletons.md`](10-meshes-and-skeletons.md) for what GRB wants from a
mesh. Tooling: [`../tools/blender/README.md`](../tools/blender/README.md).

---

## The translation table

Half of Blender's difficulty is that it names familiar things differently.

| You know it as | Blender calls it | Notes |
| --- | --- | --- |
| Skeleton / rig | **Armature** | An object type, like a mesh. Bones live inside it. |
| Bone weights on a vertex | **Vertex group** | One group *per bone*, named exactly like the bone. A vertex's weight in group `Spine2` is its weight to that bone. |
| Weight painting | **Weight Paint mode** | Same thing, and it edits vertex groups. |
| Binding a mesh to a rig | **Armature modifier** | A modifier on the mesh pointing at the armature. Without it, the weights exist but nothing moves. |
| Material / skin | **Material** | GRB cares how many you have — each becomes a separate draw primitive. |
| UV map | **UV map** | Same word. ATK's GLB carries 5 (padding the absent ones); a GRB mesh keeps at most 4. |
| Smoothing groups | **Shade Smooth / Auto Smooth** | Different mechanism, same purpose. |
| The model file | **`.blend`** | Your working file. Not what the game eats — that's GLB. |

**The one that trips everyone:** in Blender, vertex groups are *just named groups of
vertices with weights*. They only become bone weights because the Armature modifier
matches group names to bone names. Rename a bone and the link silently breaks.

---

## Moving around without rage

This is the actual first blocker, so it goes first.

| Do this | To |
| --- | --- |
| **Middle mouse drag** | Orbit |
| **Shift + middle mouse drag** | Pan |
| **Scroll wheel** | Zoom |
| **Numpad `.`** | **Frame the selected object** — the "where did my model go" fix |
| **Home** | Frame everything |
| **Numpad 1 / 3 / 7** | Front / side / top view |
| **Numpad 5** | Toggle perspective ↔ orthographic |

No middle mouse button? Preferences → Input → **Emulate 3 Button Mouse**, then Alt+drag
orbits.

**If you import something and see nothing:** it's almost always scale. Press `Numpad .`
with it selected. GRB assets can arrive very small or very large relative to Blender's
default grid.

---

## The five areas of the screen

- **3D Viewport** — the big one.
- **Outliner** (top right) — the scene tree. Every object, and the parent/child links.
  This is where you confirm your mesh is actually parented to the armature.
- **Properties editor** (bottom right) — tabs down its left edge. The two you'll live in:
  the **wrench** (Modifiers) and the **green triangle** (Object Data — where vertex groups
  and UV maps are listed).
- **Sidebar** — press **`N`** in the viewport. Item transforms, and where the
  [GRB add-on](../tools/blender/README.md) puts its panel.
- **Toolbar** — press **`T`**. Rarely needed.

Blender's tab bar along the very top (Layout, Modeling, UV Editing, **Scripting**…) swaps
whole screen layouts. They're presets, not modes; nothing is lost by switching.

---

## Object Mode vs Edit Mode

**Tab** toggles between them, and confusing them causes most beginner grief.

- **Object Mode** — you manipulate *whole objects*. Move, rotate, parent, add modifiers.
- **Edit Mode** — you manipulate *the vertices inside one object*. `1` / `2` / `3` switch
  between vertex, edge, and face selection.
- **Weight Paint Mode** — a third mode, for meshes bound to an armature.

The mode dropdown sits top-left of the viewport if the keyboard shortcuts don't stick.

---

## Selected vs Active — this one matters

Blender distinguishes **selected** (orange outline) from **active** (brighter, near-white
outline). The active object is the *last* one you clicked.

Operations that go "from one thing to another" — including **weight transfer** — read
direction from this. The rule for our purposes:

> Click your **new mesh** first. Then **Shift-click the vanilla garment** last, so it is
> active. Data flows **from active → to selected**.

Get this backwards and you'll wipe the donor's weights instead of copying them. It's
undoable (`Ctrl+Z`), but know which way round it goes.

---

## The ten operations you'll actually repeat

1. **Import a GLB** — File → Import → glTF 2.0. This is what ATK gives you.
2. **Frame it** — `Numpad .`
3. **Look at its vertex groups** — Properties → green triangle → Vertex Groups. For a GRB
   garment this list *is* the bone list. Expect most names to be bare numbers (220 of the Walker
   coat's 271 joints): ATK writes a bone whose name its dictionary lacks as the CRC32 of that
   name, so the number *is* the bone. Don't rename these groups.
4. **Look at its UV maps** — same panel, just below. Match the donor's real count, read from its
   vertex format (ATK pads its GLB to 5; a GRB mesh keeps at most 4).
5. **Check vertex colors** — same panel, Color Attributes. **GRB uses these**; a mesh
   missing them imports with corrupted-looking shading.
6. **Enter Weight Paint mode** — select the mesh, mode dropdown → Weight Paint. Pick a
   vertex group to see its weights. Red = 1.0, blue = 0.0.
7. **Add an Armature modifier** — Properties → wrench → Add Modifier → Deform → Armature,
   then set its Object to the armature.
8. **Parent a mesh to an armature** — select mesh, Shift-select armature, `Ctrl+P` → With
   Automatic Weights (or Empty Groups if you're transferring weights yourself).
9. **Transfer weights** — the GRB add-on's button, or Object → Link/Transfer Data →
   Transfer Mesh Data.
10. **Export a GLB** — File → Export → glTF 2.0, or the add-on's *Export GLB for ATK*
    button, which presets tangents, colours, every UV set, all bone influences and **+Y Up**,
    and exports the **whole scene** (delete the vanilla garment first: the add-on's transfer
    keeps it; the CLI drops it unless `--keep-source`). Both are options in the export
    dialog's sidebar: *+Y Up*, and *Selected only*, which also takes the armatures the selected
    meshes are skinned to (Blender's own *Selected Objects* with only the mesh selected writes
    no skin; verified on Blender 5.2.1, 2026-12-01).

    **Up axis.** ATK's importer takes GLB coordinates as they are, with no y-up turn. GRB mesh
    space is x = left, y = back, z = height above the ground, in metres (verified 2026-11-29: a
    placeholder exported y-up landed in ATK with its height on y). +Y Up undoes Blender's own
    import turn, so it suits a mesh lined up with a donor imported from ATK's GLB (verified
    2026-12-01: ATK 1.3.1's exporter writes the positions raw too, with only `Mesh.Scale` on
    the node, and a GLB imported into Blender 5.2.1 and exported with +Y Up keeps every
    position exactly; with +Y Up off it comes out turned 90°). A mesh modelled directly in
    GRB's frame needs +Y Up off — `export_glb(path, export_yup=False)`, as
    [`examples/poncho-rig/placeholder_poncho.py`](../examples/poncho-rig/placeholder_poncho.py) does.

    **Vertex colours.** Blender 4.2 replaced the glTF exporter's `export_colors` with *Use Vertex
    Color* (default *Material*) and *Export All Vertex Colors* (default on). With those defaults,
    Blender 5.2.1 writes fake white `COLOR_0`/`COLOR_1` (and `COLOR_2` when the mesh has a
    material) ahead of the real sets. ATK reads colour set *n* from `COLOR_n` before `_COLOR_n`,
    so it imports white (traced in the 2026-12-01 (second) entry of
    [`../meta/research-log.md`](../meta/research-log.md#fact-check-2026-12-01); ATK's lookup order is in its decompiled
    `AnvilGLTF.GetVertexColor`). The add-on's button and `grbblend.py` now export every colour
    set where ATK looks. The mesh's first colour attribute, in the order the Color Attributes
    panel lists them, goes out as `COLOR_0`, and the next ones as `_COLOR_1` … `_COLOR_4`. The
    attribute names are put back afterwards (verified 2026-12-01 on Blender 5.2.1 and 5.3.0: three
    sets in, the same three out, in order, with or without a material). Exporting by hand from
    File → Export, set *Use Vertex Color* to *Active*, untick *Export All Vertex Colors*, and tick
    *Attributes*. That writes the active colour as `COLOR_0`, and the other sets only if their
    names start with `_`. Rename them `_COLOR_1`, `_COLOR_2` first, or only one set reaches ATK.
    *(Inferred: that ATK, which reads colours through SharpGLTF, imports the `_COLOR_n` sets as
    written. No GLB exported this way has been through ATK's importer yet.)*

---

## GRB's rules, condensed

These come from [`10-meshes-and-skeletons.md`](10-meshes-and-skeletons.md). The
[GRB add-on](../tools/blender/README.md) checks UV sets, vertex colours and material count live,
and influences and unweighted vertices behind **Check Weights**. Matching the donor and doing
every LOD are on you.

| Rule | Why |
| --- | --- |
| **Keep UV maps.** Match the donor's count (at most 4 in a GRB mesh). | Missing UVs → ATK fills `(0,0)` and shading breaks. |
| **Keep vertex colors.** | GRB reads them. This is the classic corrupted-import bug. |
| **≤4 bone influences per vertex.** | Vanilla garments are `Joint4`. Blender's stock glTF export drops anything past four; this repo's add-on and `export_glb()` write the extras to a second `JOINTS_1` set instead, which a `Joint4` donor's format can't carry (`rebind_check.py` flags it). |
| **No unweighted vertices.** | They will not deform. Ever. |
| **Watch the material count.** | Each material becomes a primitive with its own bone limit. |
| **Match the donor.** | Same UV sets, same vertex-color usage, same skeleton, similar vertex budget as the mesh you're replacing — counts read from the donor's vertex format (ATK's Import Options footer or `atk_bridge.py`), not from Blender. |
| **Do every LOD.** | Replace only LOD0 and your asset reverts to the old shape at distance. |

> **The one number to watch:** after any weight transfer, *how many vertices ended up with
> no weight at all*. Vertex groups can transfer successfully while large parts of your mesh
> get nothing — and those parts won't move in game. The add-on reports this and can select
> the offending vertices for you.

---

## Undo, and not losing work

- `Ctrl+Z` undoes, generously. Blender's undo stack is deep.
- **Save early as a `.blend`** (`Ctrl+S`). The `.blend` is your working file; GLB is an
  export format and loses things (modifier stacks, unapplied edits, your selection state).
- Blender writes a `.blend1` backup beside your save automatically.
- GLB export does **not** overwrite your `.blend`. They're separate.

---

## The Scripting tab

Blender's entire interface is Python, and the **Scripting** workspace gives you a console
and a text editor with the whole API live. You don't need it to model — but it means any
operation can be handed to you as a snippet to paste and run, rather than as a list of
clicks to follow. Useful when something needs to be done to 400 vertices identically, or
when you want it done exactly the same way twice.

There is no Lua anywhere in Blender; it's Python throughout.

---

## When something looks wrong

| Symptom | Look at |
| --- | --- |
| Imported nothing / empty scene | Wrong file, or it's tiny — press `Numpad .` |
| Mesh is there but black or weirdly shaded | Missing vertex colors, or missing/flipped normals |
| Mesh doesn't move with the rig | No Armature modifier, or its Object field is empty |
| Parts of the mesh stay behind when posed | Unweighted vertices — the add-on can select them |
| Deforms, but wrongly | Bone name mismatch between vertex groups and armature |
| Export rejected by ATK | Vertex format, or missing tangents/UVs |
