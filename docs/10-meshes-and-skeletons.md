# 10 — Meshes and skeletons

Meshes are the geometry of weapons, gear, bodies, hair, and props; skeletons rig the animated ones. This doc covers the mesh resource model and the glTF pipeline that bridges Blender and the game.

## The resource types

| Type | What it is |
| --- | --- |
| **Mesh** | Geometry: vertices (position, normals, tangents, binormals, UVs, vertex colors, weights) + index buffer, organized into primitives with material assignments. |
| **Skeleton** | Bone hierarchy (names, parent/child, bind transforms) that skinned meshes weight to. |
| **Cloth / SoftBody / MotionSoftBody** | Physics-deformable variants. ⚠️ For **other** Anvil games ATK can load/export these; for **GRB** its cloth/softbody reader is gated off (`SoftBody.SupportedGames` excludes GRB), so no Mesh-Viewer/GLB/generation — GRB cloth round-trips only as opaque bytes. See [`11-cloth-and-physics.md`](11-cloth-and-physics.md). |

## The glTF/GLB pipeline (the Blender bridge)

ATK exports and imports meshes as **glTF / GLB** (via SharpGLTF), with **GLB as the default**. This is the entire reason Blender works for GRB modding: GLB is a standard interchange format Blender reads and writes natively, and ATK translates between GLB and the game's internal mesh format.

**Export (game → Blender):** open a Mesh in ATK's Mesh Viewer, export to GLB, open in Blender. You get geometry, UVs, vertex colors, and (for skinned meshes) bones.

**Import (Blender → game):** export your edited mesh from Blender as GLB, import it in ATK's Mesh Viewer. ATK then:
- **Recalculates tangents and binormals** on import (1.3.0).
- **Quantizes** vertex data into the game's specific **vertex format** (improved quantization accuracy in 1.3.0).
- **Removes unused bones** on GRB import; normalizes vertex weights.
- Warns on **missing UVs** (and fills a default `(0,0)` if absent) and **missing vertex colors**.
- Can **replace** an existing mesh (matching ID) or load a **standalone GLB** as new content.
- Takes GLB coordinates as they are (no y-up turn): GRB mesh space is x = left, y = back, z = height, in metres (verified 2026-11-29; see [`13`](13-blender-for-grb.md), step 10).

## Vertex formats — the sharp edge

GRB uses **multiple, specific vertex formats** (ATK "Rewrote all GRB Vertex Formats" and fixed many GRB-format bugs, including ones where "some GRB mesh formats read vertex colors as UVs"). A vertex format defines exactly how each vertex's attributes are packed (which channels exist, their types, quantization). The practical consequences:

- The replacement mesh must end up in a vertex format the target slot accepts. ATK exposes a **Vertex Format option** on import — don't ignore it.
- **Vertex colors matter** in GRB and are easy to get wrong. ATK supports Blender's two vertex-color naming schemes and uses application-specific accessor names for round-tripping. If your mesh renders with corrupted colors or misread UVs, suspect a vertex-format/vertex-color mismatch.
- Missing/incorrect **tangents** were a classic crash ("Invalid Tangent"); ATK now recalculates them, but clean Blender normals/UVs make this reliable.

> **Match the donor.** The most reliable new mesh behaves like the one it replaces: same UV sets (ATK's GLB export always writes 5 UV and 5 colour sets, padding the absent ones; in a GRB mesh ATK keeps at most **4 UV sets and 3 colour sets** — read the donor's real counts from its vertex format: the Walker coat is 1 UV / 3 colour, the Madera coat and the kilt 4 / 3), same vertex-color usage, same rough vertex count budget, same skeleton if skinned.

## LODs (Level of Detail)

Meshes ship as a **LOD set**: `LOD0` (highest detail, close-up) through `LOD4` on most worn gear (some items stop at `LOD3`). See [`08-naming-conventions.md`](08-naming-conventions.md). Rules of thumb:

- Provide the LODs the original had. If you only replace `LOD0`, the asset reverts to the *old* shape at distance (or pops/disappears).
- A quick-and-dirty mod sometimes copies the high-detail mesh into all LOD slots; correct mods author progressively simpler LODs.
- For hair/face, remember LODs multiply with **headgear variants** (`ForGoggles`, `ForHelmetGoggles`, `ForGazMask`, `ForNVG`, …) — one hairstyle is *(variants × LODs)* mesh resources.

## Skeletons and skinning

- A **Skeleton** resource defines the bones. ATK supports GRB skeletons, opens them in the Mesh Viewer by default, shows a bones list/treeview, and can set a "main skeleton."
- **Skinned meshes** weight vertices to bones. ATK enforces a **per-primitive bone limit** and warns/errors if exceeded — split or re-weight if you hit it.
- **Four influences per vertex.** GRB garments carry `Joint4`: four bone indices, then four weights summing to 255. They sit at bytes 24–31 on the stride-36 Walker coat (`…_Tex2s_Joint4_Col4ub`) and at 32–39 on the stride-48 samFisher top, which is stored at `Scale` 2.0 (verified 2026-09-01 and 2026-11-29). An 8-influence `Joint8` layout also exists (a modded top, [`16`](16-gear-colour-camo-and-dirt.md)). The pre-2026-09-01 "two-bone, indices 0..23" reading was a colour channel.
- **Bone physics** (hair, straps, slings) lives in the skeleton's Reflex3 constraints, not in the mesh: see [`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).
- ATK can **update bone transforms from a GLB** and export skeletons to GLB/XML/BuildTable. Skinned-mesh import handles weights and bind matrices (several historical fixes around bind matrices and weight writing).
- **Exporting a garment can take two rigs.** ATK's GLB export (`AnvilGLTF.CreateGLTF`) refuses a skinned mesh whose bones it can't find, and a garment's bones can be split across skeletons. The Walker coat's 30 bones come 24 from a character skeleton and 6 from `Vest_Generic_Addon`, so no single skeleton covers it. `python tools/atk_bridge.py <mesh.data> --export out.glb` finds both itself, but it picks by bone coverage, so pass `--skeleton` when the rest pose matters. *Verified 2026-09-01:* [research log, 2026-09-01 (second)](../meta/research-log.md#entry--2026-09-01-second--the-atk-export-click-is-automated-and-a-real-garment-went-through-the-validator).
- **The importer shrinks the bone table.** On a GRB import ATK keeps only the bones that carry weight: the Walker coat came back with 25 of its 30 bones, all 5 dropped ones weightless. A new mesh replaces the donor's table with its own weighted bones: the poncho placeholder, imported over the samFisher top, takes the table from 87 to 31. *Verified headless with ATK's own importer:* [2026-09-08](../meta/research-log.md#entry--2026-09-08--live-blender-bridge-installed-atks-gltf-importer-called-for-the-first-time-the-cloth-gate-is-load-bearing) and [2026-11-29 (second)](../meta/research-log.md#entry--2026-11-29-second--samfisher-is-a-deformation-rig-and-the-poncho-rig-is-generated-into-it); [`../examples/poncho-rig/`](../examples/poncho-rig/README.md). **Untested:** whether GRB minds a shorter table. If it indexes a mesh's bone table by position, it might.
- If a skinned replacement deforms wrongly, suspect: wrong skeleton, bad weights, exceeded bone limit, or a bind-pose mismatch between Blender and the game skeleton.

## BuildTables from the Mesh Viewer

The Mesh Viewer can **generate a BuildTable** from a scene, a mesh, or a skeleton. This is a major convenience for new content: rather than hand-authoring the definition that tells the game how to assemble your asset, you can have ATK emit a starting BuildTable from your imported scene. (BuildTables: [`03-data-and-resources.md`](03-data-and-resources.md).)

> **Note (GRB):** ATK can also generate a BuildTable from a **SoftBody**, but that path — like all of ATK's SoftBody/cloth handling — is **gated off for GRB** (`SoftBody.SupportedGames` excludes GRB), so BuildTable-from-SoftBody is not available for GRB. Mesh/skeleton generation is GRB-enabled. See [`11-cloth-and-physics.md`](11-cloth-and-physics.md).

## Replacing a mesh — the short version

1. In ATK's Mesh Viewer, **export the original mesh (all LODs/variants) to GLB**; note its vertex format, UV sets, vertex-color usage, and skeleton.
2. Edit/replace in Blender, preserving UVs, scale, and rig.
3. Export GLB from Blender.
4. Import in the Mesh Viewer, choosing the right **Vertex Format**; replace the matching ID (or load as new content and generate a BuildTable). Then check `Scale` is still 2 (below). Before repacking, `python tools/atk_bridge.py <donor.data> --import new.glb` reports the format ATK would write.
5. Handle **every LOD and headgear variant** the original had.
6. Repack the resources forge (and patch the BuildTable / definition forges if needed); test up close *and* at distance, and under relevant headgear.

> ⚠️ **Back up first.** Copy each forge you will repack outside the install before repacking. On an
> install that already carries mods, ATK's `Backups\` holds the *oldest* state it saw, not your last
> good one, so restoring it wipes every installed mod ([`07-modding-workflow.md`](07-modding-workflow.md)).


## Common failure modes

- **Vertex colors read as UVs / corrupted shading** → vertex-format or vertex-color-naming mismatch.
- **Modded gear never gets dirty, or turns white the instant it snows** → its vertex colours. Per practitioners, GRB drives environmental dirt from them. Practitioners have three techniques, and they disagree about the mechanism; see [`16-gear-colour-camo-and-dirt.md`](16-gear-colour-camo-and-dirt.md).
- **Scale reads 1 after a Mesh Viewer *Replace*, where it was 2** → set it back before saving (field-reported, Shadadi_; 2.0 is also the vanilla value on the samFisher top, where `Position × Scale` = `LocalExtent`, verified 2026-11-29). The same round-trip also changed the vertex and bone counts on the one mesh shown.
- **"Invalid Tangent" / crash on import** → bad/missing tangents or UVs in the source.
- **Asset reverts at distance** → missing LOD replacements.
- **Hair looks wrong only with certain headgear** → unhandled `For…` variant.
- **Bad deformation when animated** → skeleton/weight/bone-limit problem.
