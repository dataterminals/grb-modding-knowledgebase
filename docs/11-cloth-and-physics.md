# 11 — Cloth and physics (`.cloth` / MotionCloth)

Cloth (capes, coats, holsters, straps, pouches, loose fabric — anything that sways) is the GRB modder's white whale: it's the least-documented part of the pipeline and the active focus of the Tier 1 Imports community. This doc reverse-engineers the format **directly from ATK's own reader/writer code** (decompiled from `AnvilToolkit.dll` v1.3.1), so it is verified rather than inferred **for the sections ATK models**. The 22 sections ATK does not model, and the render↔sim mapping, were decoded from vanilla bytes instead (2026-08-09, 2026-09-18, 2026-11-29); see [`reference/cloth-section-types.md`](../reference/cloth-section-types.md).

> **Source:** `AnvilToolkit.FileTypes.AnvilNext.Physics.MotionCloth.*` and `…Physics.Cloth*` classes, decompiled with `ilspycmd`. The serialization (`Read`/`Write`) and XML (`ReadXml`/`ToXml`) methods in those classes **are** the file format. Method/field names are ATK's. See [`meta/sources.md`](../meta/sources.md).

> ## ⚠️ In-game status (updated 2026-12-06) — read before the ATK / tuning sections
> **Our cloth loads; the kilt's hem still hangs, and now we know why.** STEP 1 (S1: the kilt's gravity reversed in all four copies) ran on 2026-12-04. The game read our cloth from the patch override, and its values reached the live instance (*verified*, research log 2026-12-04). The hem hung anyway. On 2026-12-06 two causes were found ("For the pinned kilt hem", below):
> - **The hem is capped.** The runtime's per-particle limit is MaxDistance in §4365 `ClothConstraints`, buffer 4. Female kilt LOD0 caps at 3.2 cm, the tightest of 108 vanilla bodies, and the live particles sit at their caps (*verified*: ATK 1.3.7's builder, the bytes, and a live read).
> - **No gravity reaches it.** Kind 0 is most likely the per-vertex gravity factor, and it is 0 on every female LOD0 particle, so S1's +10 had nothing to act on (*inferred*).
>
> T1′ frees the cap and sets the gravity factor. It is built and wired, and waits for a live run. E1 (the kilt's mapping re-encoded by [`clothbind.py`](../tools/clothbind.py)) is staged on SylDesk in `D:\GRB_Backups\2026-11-30_lane2a\` and has not been run ([`../meta/next-session.md`](../meta/next-session.md), lane 2).
>
> Two things earlier drafts of this doc got wrong. Both are corrected inline below; this is the summary:
> 1. **ATK cannot structurally read GRB cloth.** Its cloth/softbody reader is gated off for GRB (`SoftBody.SupportedGames` excludes `GhostReconBreakpoint`), so there is **no** Mesh-Viewer, GLB export, XML export, or cloth-generation for GRB cloth — ATK only round-trips it as **opaque bytes** on repack. So wherever this doc says "export the cloth to XML/GLB and edit it," that is ATK's capability for its *supported* games, **not GRB**. Editing GRB cloth means raw-section work ([`../tools/motioncloth.py`](../tools/motioncloth.py)) + a **compressed** `.data` repack.
> 2. **Cloth-parameter edits show no in-game effect — but this is UNRESOLVED, confounded by a forge shadow.** Reversing/zeroing gravity (both the §4357 `ClothProperties` field *and* the dedicated §4398 `ClothPropertiesGravity`), zeroing stiffness (§4360), cranking wind (§4397), and freeing MaxDistance (*2026-12-06:* that test set the bare per-vertex paint arrays to 255, not §4365's runtime cap, so it never touched the limit the game enforces) all produced **zero** visible change on a genuinely-simulated Tactical Kilt, with edits confirmed read back from the *repacked* `DataPC.forge`. **⚠️ HOWEVER (2026-07-03):** ~44/56 cloths (incl. the kilt) are **duplicated across `DataPC.forge` and a WorldMap base forge** (`DataPC_TGT_WorldMap_Bootstrap_Split.forge`), and we only ever edited the `DataPC` copy. If the game loads the WorldMap copy, these nulls are **shadowing, not runtime-inertness**. So earlier "gravity/params are inert at runtime" claims (incl. the 2026-07-02 "DEFINITIVE") are **DOWNGRADED and unresolved**, pending a confirmed-loaded (complete patch-override) test. Also: patch-overriding a cloth in only one of its two base-forges' patches **hangs the load**. *(⚠️ **2026-10-09: suspect.** Those cloths were written by `clothwrap.py` while its container header carried a `0` where Ubisoft writes `32768`, a bug proven that day to freeze GRB by itself. The hang is better explained by the bug than by an incomplete override. Retest with the fixed writer; see the research log's 2026-10-09 (fourth) entry.)* Two more confounds found since: (a) the edited `DataPC` containers carried that same `0` header, yet the game booted, which fits the game never reading that copy (*inferred*); (b) each body stores gravity **four** times (§4357 ×2, §4398 ×2), equal in all 108 vanilla bodies, and each July test changed §4357 or §4398, never all four (2026-11-30). See [`../meta/research-log.md`](../meta/research-log.md) (2026-07-03, 2026-10-09 fourth, 2026-11-30 third) and [`../meta/project-goal.md`](../meta/project-goal.md).
>
> Reported 2026-07-02: a cloth `.data` with all-raw blocks, written by a scratchpad writer that has since been lost, crashed or hung GRB at load. ⚠️ **Suspect since 2026-10-09:** that writer may also have carried the `0` header. Vanilla itself stores a block raw whenever Mermaid SuperFast saves under 10 % (2026-11-30). Write cloth `.data` with [`clothwrap.py`](../tools/clothwrap.py), which reproduces Ubisoft's blocks byte for byte (361/361 vanilla self-tests). Full detail: [`../meta/research-log.md`](../meta/research-log.md) (2026-07-02, 2026-10-09 fourth, 2026-11-30 third).

## Two cloth lineages

The Anvil engine has had two cloth systems, and ATK implements both:

| System | Classes | Used by |
| --- | --- | --- |
| **Legacy cloth** | `Cloth`, `ClothLOD`, `ClothSettings`, `ClothState`, `ClothActionSettings` | older AC games (AC1/AC2–Rogue) |
| **MotionCloth** (modern) | `ClothPackage` → `MotionBody` → `MotionSection`s | **Unity, Syndicate, Origins/Odyssey-era and GRB** |

> **Corrected 2026-12-06:** this table used to put Unity and Syndicate under legacy cloth. ATK's own `ClothProperties.Write`, a MotionCloth section, truncates per game for Unity and Syndicate (see "Per-game truncation" below, verified by decompile). ATK's author's wiki also names Unity, Syndicate and Origins as MotionCloth games. ATK 1.3.1 still reads all of them through its `Cloth : SoftBody` class, which is why Unity and Syndicate appear in `SoftBody.SupportedGames` (see "The tooling gap" below).

**GRB uses MotionCloth.** ATK added `ClothPackage` support in v1.3.0, can load Cloth/SoftBody/MotionSoftBody in the Mesh Viewer, export them to GLB, and (per its changelog) "port Unity+ cloth to the older games." The rest of this doc focuses on **MotionCloth**, the GRB-relevant one.

## The resource hierarchy: `Cloth` → … → `ClothPackage`

The **top-level forge resource** for a GRB garment cloth is typed **`Cloth`** (resource-type id `3811591354` = `CRC32("Cloth")` — see [`reference/resource-type-ids.md`](../reference/resource-type-ids.md)), *not* `ClothPackage`. `ClothPackage` is a **nested sub-object**, three levels down. The full chain (verified from `Cloth`/`MotionClothState`/`MotionClothLOD` and confirmed empirically by parsing a real `_Cloth.data`):

```
Cloth                       (type id 3811591354 — the forge resource)
  └─ MotionClothState        (1629082830)
       └─ MotionClothLOD     (693470191)   ← one per LOD
            └─ ClothPackage                 ← nested; no id of its own
                 └─ MotionBody[] → MotionSection[]   ← the format below
```

(`SoftBody` `1263847064` and `MotionSoftBody` `2559966986` are sibling physics resource types for non-garment deformables. There is **no** `ClothPackage` resource-type id — it's always embedded in a LOD.) **Verified:** `1687_-_TP_Top_Bodark_Trench_Cloth.data` holds a resource whose embedded `Extension = 3811591354` (`Cloth`). Every cloth container walked since the 2026-09-16 walker fix (Walker, Blake, the kilt) holds **three**: the `Cloth`, a 192 B `SoftBodySettings` and a `LiteRagdoll`.

### Nested container: `ClothPackage`

Its binary layout (`ClothPackage.Read`/`Write`):

```
ClothPackage
├── int32   MotionBodyCount
└── for each MotionBody:
      ├── int32  blobLength        // length of this body's bytes
      └── byte[blobLength]         // a MotionBody, parsed independently
```

Each MotionBody is stored as a **length-prefixed blob** and parsed from its own sub-stream. ATK also exposes the whole package as **XML** (`ToXml`/`ReadXml`) with a `<List Name="MotionBodies">` — this XML is the human-editable form.

## A `MotionBody` is a list of sections

```
MotionBody  =  read sections until end-of-stream
```

`MotionBody.Read` simply loops `MotionSectionFactory.ReadSection(...)` until the sub-stream is exhausted. There is no body-level header — a body **is** its ordered list of sections.

## The section format (TLV chunks) — the core of the format

Every section is a tag-length-value chunk with an **8-byte header** (`MotionBody.Write` + `MotionSectionFactory.ReadSection`):

```
┌───────────────────────────────────────────────┐
│ uint16  SectionTypeID    // what kind of section│
│ uint16  0xECD7 (60631)   // magic; MUST match   │
│ int32   SectionSize      // INCLUDES the 8 bytes │
├───────────────────────────────────────────────┤
│ byte[SectionSize - 8]    // the section payload  │
└───────────────────────────────────────────────┘
```

- The constant **`60631` (0xECD7)** validates every section; ATK throws "Error reading Motion sections" if it's wrong. It's the reliable signature for "this is a MotionCloth section."
- `SectionSize` counts the header, so payload length = `SectionSize - 8`.
- **Unknown section types are preserved verbatim** (`UnknownSection`) — ATK round-trips sections it doesn't understand. This is great for safety: editing one section won't corrupt others.

### Sections are interdependent (counts precede buffers)

Many sections are **counters/sizes** that determine how to read a *later* buffer section. ATK looks **backward** through already-read sections to size the next one. Examples from `MotionSectionFactory`:

- `ClothConstraintsSizes` (4364) + `ClothStretchingConstraintsCount` (4381) → size `ClothConstraints` (4365).
- `ClothMeshIndexBufferSize` (4370) → size `ClothMeshIndexBuffer` (4371).
- `ClothUserData` (4354) `.UserVerticesCount` → size `ClothVerticesCurrentPosition` (4363) and `ClothMeshAABBTree` (4382).
- `ClothPerVertexDataCounters` (4530) → size the per-vertex buffers (4531/4532).

> **Practical consequence:** you cannot freely reorder sections or change vertex/constraint counts in isolation. The count sections and the buffer sections must stay consistent. Tuning *scalar properties* (gravity, stiffness, damping…) is structurally safe **if every copy is edited**: each body stores §4357 (and §4395) twice and gravity four times (§4357 ×2, §4398 ×2), equal in all 108 vanilla bodies (2026-11-30). Changing *topology* (vertex counts, constraints) means keeping every dependent buffer in sync.

## Section type catalogue

Full ID → class map is in [`reference/cloth-section-types.md`](../reference/cloth-section-types.md). The groups:

| ID range | Group | Purpose |
| --- | --- | --- |
| `513` | NamedObjectName | the body's name |
| `3073–3085` | **Body\*** | rigid-body data: type, transform, broadphase, color, island indices |
| `4353–4357` | **Cloth core** | `ClothType`, `ClothUserData`, **`ClothDefinition`** (feature flags), **`ClothProperties`** (tunables) |
| `4359–4366` | Constraints (enable/stiffness, engine loop, current positions, constraint buffers + SIMD) |
| `4369–4388` | Mesh constraints, index buffer, AABB trees, mesh-constraint buffers |
| `4394–4415` | Stretching constraints, **mesh mappings**, **LOD**, **Wind**, **Gravity**, azimuth/inclination/radius animation, constraint scale factor |
| `4433–4465` | **Presets** (named tuning presets), registered colliders count |
| `4529–4532` | Per-vertex data (definition, counters, buffer, SIMD) |
| `4561–4565` | **Additional vertices** — small per-triangle point set, barycentric on sim triangles (collision: present exactly when `UseAdditionalVerticesForCollision` is set, 2026-11-30; *not* the render binding — see the render↔sim section) |
| `4374, 4376, 4377, 4379, 4380, 4386, 4389–4393, 4403–4410, 4414` | **Render↔sim mesh mapping** (GRB-only, no ATK class) — one group per mapping, plus the render mapping's tangent/binormal at body level; see the reference |
| `4657–4662` | **Editor data** (cloth ID, visibility, enabled colliders, **preset names**) — authoring metadata |
| `4833–4834` | Strips-untwisting indices |

## The two sections that carry the tunables

> **⚠️ Runtime-effectiveness caveat (GRB) — UNRESOLVED.** The fields below are the *authored* tunables, verified from `ClothProperties.Read`. But **whether editing any of them changes GRB at runtime is unconfirmed.** Every parameter edit tested on the kilt — gravity (both the §4357 `ClothProperties` field *and* the dedicated §4398 `ClothPropertiesGravity`), stiffness (§4360), wind (§4397), and MaxDistance — showed **no in-game effect**, but **all of those nulls are confounded by the forge shadow** (2026-07-03): the kilt cloth is duplicated across `DataPC.forge` and a WorldMap base forge, and only the `DataPC` copy was ever edited (see the status banner at the top). So treat neither the §4357 struct fields **nor** the dedicated sibling sections (`ClothPropertiesGravity` 4398, `ClothPropertiesWind` 4397, `ClothPropertiesConstraintsStiffness` 4360 — see [`../reference/cloth-section-types.md`](../reference/cloth-section-types.md)) as confirmed live *or* inert. The July nulls are also confounded by the container-header bug and by single-copy gravity edits (see the status banner). The decisive test, STEP 1 (a both-patch-forge override with all four gravity copies changed, rebuilt with the fixed writer), was restaged 2026-11-30 and has not been run; see [`../meta/next-session.md`](../meta/next-session.md).

### `ClothProperties` (section 4357) — the authored simulation knobs

A flat struct of scalar/vector/bool fields (verified field order & defaults from `ClothProperties.Read`):

| Field | Type | Default | Meaning (best understanding) |
| --- | --- | --- | --- |
| `CollisionAgainstPrimitivesAlgorithm` | byte | 1 | collision algorithm selector |
| `VerticesNormalsComputationIsEnabled` | bool | true | recompute normals each frame |
| **`Gravity`** | Vec3 | (0,0,-10) | gravity vector (−Z = down). ⚠️ Editing this showed no in-game effect — but so did editing the dedicated §4398 copy; **both results are confounded by a forge shadow (2026-07-03) and unresolved** (see the status banner). Stored four times per body (§4357 ×2, §4398 ×2), equal in all 108 vanilla bodies (2026-11-30); no July test changed all four. |
| **`Damping`** | float | 0.05 | velocity damping (higher = stiffer/calmer) |
| `SkinWidth` | float | 0.2 | collision skin thickness |
| `BlendFactor` | float | 1.0 | blend toward animated/skinned pose |
| `StretchingConstraintsCoefficient` | float | 0 | stretch stiffness |
| `ContinuousCollisionIsEnabled` | bool | false | CCD |
| **`Friction`** | float | 0.01 | surface friction |
| `CollisionAgainstDeformableMeshIsEnabled` | bool | false | collide vs. deformable meshes |
| `CollisionAgainstClothIsEnabled` | bool | false | cloth-vs-cloth collision |
| `PriorityForClothClothCollision` | byte | 0 | cloth-cloth priority |
| **`TearingIsEnabled`** / `TearingThreshold` | bool/float | false / 0.01 | cloth tearing |
| `PruningExtent` | float | 10 | spatial pruning extent |
| **`MaxSpeed`** | float | 1000 | clamp on vertex speed |
| `RigidGroupsAreEnabled` | bool | false | rigid vertex groups |
| `MeshMappingTangentSpaceIsEnabled` | bool | false | tangent-space mapping |
| `CollisionWithStrandsIsEnabled` / `…ActivationThreshold` | bool/float | false / 1.1 | hair-strand collision |
| **`ClusteringIsEnabled`** / `ClusteringAligningEffect` / `ClusteringRepulsionForce` | bool/float/float | false / 0.5 / 1.0 | clustering solver |
| `BackStopLimitType` / `BackStopLimitAngle` | int/float | 0 / π | back-stop (prevents poke-through) |
| **`StripsUntwistingIsEnabled`** / `StripsUntwistingStiffness` | bool/float | false / 1.0 | anti-twist for straps |
| `UseSubstepping` / `SubstepTargetDT` / `UseInterpolation` | bool/float/bool | — | solver stepping |
| `ReferenceDisplacement*` (BiasVector, Threshold, BlendFactor, SearchStride) | Vec3/float/float/int | (1,1,1)/1/0/2 | reference-pose displacement |

> **Per-game truncation:** `ClothProperties.Write` stops early for older games — Unity omits everything after `RigidGroupsAreEnabled`; Syndicate omits everything after `MeshMappingTangentSpaceIsEnabled`. GRB writes the **full** struct. This is why ATK's "port cloth to older games" is lossy.
>
> **Forward/back-compatible reads:** `Read` guards every field after the core with `if (Position + n > EndOfSection) return;` — so a shorter section just leaves later fields at default. Lengthening/shortening the section is tolerated by design.

### `ClothDefinition` (section 4356) — the feature flags

40 B in GRB: mostly booleans declaring **which solver features the cloth uses**, plus `sbyte MeshMappingsCount` (byte 24) and two `f32`s (`ResolutionForAdditionalVertices` at 20–23, `ClusteringGridResolution` at 33–36). The flags: `UseStructuralConstraints`, `UseShearingConstraints`, `UseBendingConstraints`, `UseBackStopConstraints`, `UseMaxDistanceConstraints`, `UseStretchingConstraints`, `UseCollisionAgainstPrimitive/DeformableMesh/Cloth`, `UseWind`, `UseTearing`, `UseLod`, `UseClustering`, `UseClothOnGPU`, `UseStripsUntwisting`, `UseRegisteredColliders`, `MeshMappingsCount`, etc. (full list in the class).

~~These flags must **agree with the sections present**: e.g. `UseWind=true` implies a `ClothPropertiesWind` (4397) section exists; `UseClustering=true` pairs with the clustering fields in `ClothProperties`. Flipping a flag without providing/removing the matching data is a likely source of in-game breakage.~~

> **Measured 2026-11-30** on 108 vanilla bodies (56 cloths, `Extracted\DataPC.forge\`); byte map
> from ATK's `ClothDefinition.Read`:
> - **Two flags agree with the sections, both ways, in 108 of 108:**
>   - `MeshMappingsCount` (byte 24) equals the number of §4374 mapping groups;
>   - `UseAdditionalVerticesForCollision` (byte 18) is set exactly when §4561–4565 are present (20 bodies).
> - **`UseWind` (byte 8) does not gate §4397:** `ClothPropertiesWind` is present in all 108 bodies,
>   including the 16 with `UseWind` off.
> - **Nothing in §4356 tracks §4414** (the per-record render index). Five cloths carry it in one LOD
>   and not the other under byte-identical §4356.
>
> *Inferred, untested in game:* a body that breaks one of the two agreements is in a state vanilla
> never ships. `clothbind.py bind` keeps the first and never touches the second. See the 2026-11-30
> research-log entry.

## How ATK exposes cloth — for its *supported* games (⚠️ NOT GRB)

> **⚠️ None of the three surfaces below run for GRB.** ATK's cloth/softbody reader is gated off for GRB (`SoftBody.SupportedGames` — see "The tooling gap" below), so for GRB cloth these are unavailable; this is what ATK offers for the games it *does* support (AC2…Syndicate). For GRB, edit at the raw-section level ([`../tools/motioncloth.py`](../tools/motioncloth.py)) and repack a **compressed** `.data`.

1. **XML export/import.** Every section implements `ToXml`/`ReadXml`, with the element named for its base type and a `Type="<ConcreteClass>"` attribute. So a cloth resource exports to a readable XML tree of sections — where (for supported games) you tune gravity/damping/stiffness/wind by hand. Round-trips back to binary on import.
2. **Mesh Viewer (GLB).** ATK can load Cloth/SoftBody/MotionSoftBody into the Mesh Viewer and export to GLB to see/edit the cloth mesh geometry; it can also generate a SoftBody BuildTable from the Mesh Viewer.
3. **SoftBody → cloth generation.** The `SoftBody` class has `ClothGenerationSettings` (and `SimVertexDistance`) — ATK can generate cloth simulation data from a softbody/mesh, the likely path for *new* cloth rather than hand-writing every buffer section.

## The binding problem — why a vanilla `.cloth` "refuses to take on" a new mesh

This is the question the Tier 1 Imports community is stuck on (SamiPuma): *"we can reference [a `.cloth`] in buildtables, but it refuses to take on."* His test case was **Walker's coat** — weight-paint a new coat mesh, point the BuildTable at the vanilla cloth like the original does, and it simply doesn't simulate.

### Real example (verified on-disk)

Walker's coat is **three coupled resources** in `DataPC.forge` (note: cloth lives in the **main `DataPC` forge, not Resources**):

| Entry (unpack #) | Name | What it is |
| --- | --- | --- |
| `34223` | `TP_Tacvest_Walker_Coat` | small (~0.5 KB) definition — references the render mesh |
| `34224` | `TP_WalkerCoat_Cloth` | a **MotionCloth** resource — **72** sections (0xECD7 magic), ~101 KB |
| `35720` | `Cloth_WalkerCoat` | a **MotionCloth** resource — **102** sections, ~188 KB |

> The leading numbers here are the **unpacked positional indices** (`<N>_-_<Name>`), **not** the 64-bit file IDs — the real ID is each resource's embedded `ClassID`. See [`03-data-and-resources.md`](03-data-and-resources.md).

(Naming patterns across the game: `Cloth_<Name>` and `<Name>_Cloth`; many ghillie/coat/dress/strap items have them — `Cloth_HunterCoat`, `IanBlake_TrenchCoat_Cloth`, `FTciv_Dress_MontionCloth` (sic), etc.)

### Diffing the two Walker cloths — they are different-purpose, not redundant

Parsing both resources ([`tools/cloth_inspect.py`](../tools/cloth_inspect.py)) decodes the **body names**, which settle what each is for:

| Resource | Bodies (decoded names) | Purpose |
| --- | --- | --- |
| `34224 TP_WalkerCoat_Cloth` | 2 LODs (cages of 170 and 66 vertices, `motioncloth.py` 2026-07-01); the 2026-06-30 magic scan saw only **`Sim_TP_Tacvest_Walker_Coat_LOD1`** | the **gameplay / player-wearable** coat cloth |
| `35720 Cloth_WalkerCoat` | 2 bodies: **`Sim_TPri_CIN__LOD0`** + **`Sim_TPri_CIN_Walker_Coat_LOD1`** | the **cinematic** ("CIN") cloth for cutscene Walker |

So the pair isn't "two takes on the same cloth" — one drives the **wearable gear item** (`TP_Tacvest_Walker_Coat`), the other the **cinematic NPC** (`TPri` = third-person primary character, `CIN` = cinematic), at higher fidelity. The section makeup matches that split (approximate counts):

- **Wearable (`34224`)** carries the full **constraint solver buffers** — `ClothConstraintsSizes`, `ClothConstraints`, `ClothStretchingConstraints(+Count)`, `ClothMeshConstraintsSizes`, `ClothPresets` — and a **ragdoll bone-collider list** embedded in its editor data (`Ragdoll_Head…;LeftArm…Fore…Hand…Shoulder…Neck…Right…`), i.e. the skeleton bones the cloth collides against.
- **Cinematic (`35720`)** adds `ClothEngineLoop`, `BodyTransform`/`BodyColor`, and `ClothAABox` — and ships **two LODs** (LOD0 + LOD1). (This makeup list is from the approximate 2026-06-30 magic scan. §4397 wind is in **every** vanilla body, the wearable included, 2026-11-30.)

### A cloth body name records the mesh its cage was built from

Every body is named **`Sim_<MeshName>_LOD<n>`** (e.g. `Sim_TP_Tacvest_Walker_Coat_LOD1`). That names the mesh the **cage** was built from, which is not always the mesh the cloth drives: Bodark's cloth keeps Blake's `Sim_Tsec_IanBlake_Trench_LOD0` and drives Kropotkine's mesh. The driven mesh is named in §4386 (`<Mesh>_VIS_0x…`) and identified by each LOD tail's VisualMesh handle; `cloth_inspect.py` prints it. Practical consequences for modding:

- When modding the **wearable** coat, the cloth to study/reuse is **`TP_WalkerCoat_Cloth`** (the `TP_Tacvest_…` gameplay one), **not** the cinematic `Cloth_WalkerCoat`.
- Cloth is **per-LOD**: a garment that simulates at multiple LODs needs a cloth body per mesh LOD, each bound to that LOD's geometry.
- This is why a name-only BuildTable reference is insufficient (see below): the binding is per-mesh-per-LOD, baked into each LOD's mapping block, its body sections and its VisualMesh handle.

### How an item attaches a cloth — the BuildTable reference, exactly (verified 2026-09-16)

An item's build-table row assigns the cloth with a **`SoftBody`-typed Handle** pointing at the `.Cloth` resource, in the same row as the **`GraphicObject` Handle** for the mesh it simulates. From ATK's own XML export (`python tools/atk_bridge.py <container.data> --xml out.xml --resource <Table>`):

| Table | Mesh (`GraphicObject`) | Cloth (`SoftBody`) |
| --- | --- | --- |
| `TP_TACVEST_Walker_Coat_Cloth` — a sub-table the Walker vest (`TP_VestMedium_Walker`) references | Index 8 `TP_Tacvest_Walker_Coat` | Index 7 `TP_WalkerCoat_Cloth` |
| `TP_VestHeavy_RaidMedic` — the **"Golem Cape \| Field Medic"** | Index 5 `TP_Tacvest_Walker_Coat` | Index 10 `TP_WalkerCoat_Cloth` |
| `TP_PANT_Kilt` | Index 1 `TP_Pants_Tactical_Kilt` | Index 8 `Cloth_0X193A6210EB9` |
| `Tsec_IanBlake_Trench_Mcloth_MISSION` (Blake, NPC) | Index 1 `Tsec_IanBlake_Trench` | Index 5 `IanBlake_TrenchCoat_Cloth_MISSION` |

Two things follow:

- **Vanilla reuses one cloth from two items — with the same mesh.** The Golem cape *is* the Walker coat's mesh and cloth under Raid Medic materials. (An earlier note that the cape "has no `Cloth`/`SoftBody` resource" looked for a cloth named for it; there isn't one because it borrows the Walker coat's.)
- **Pointing a `SoftBody` Handle at a cloth is exactly Sami's "reference the cloth file in the item's pointers" step** — and it works in vanilla only because the mesh in the same row is the one the cloth was baked for. The rest of this section is why a *different* mesh breaks.

> ⚠️ **Bone hashes inside a cloth are not evidence that it drives bones.** Every cloth resource embeds `MeshBone` objects — class `0x9EF0E7A1` = CRC32("MeshBone") — a copy of its render mesh's bone palette, stored after each LOD's simulation package (36 in `TP_WalkerCoat_Cloth`, 88 in `IanBlake_TrenchCoat_Cloth_MISSION`).

### Why the BuildTable reference isn't enough

**A `.cloth` is bound to one specific mesh's vertex layout.** A BuildTable reference just *names* which cloth to attach; the actual binding lives **inside the cloth data**. What ties a cloth to its mesh is the **mapping**, per LOD and per render vertex (decoded 2026-09-18, below): the block after each `ClothPackage` (a `u16` table with one entry per vertex of the *vanilla* mesh, one record per bound vertex), the body sections that repeat it, and the LOD tail's VisualMesh handle holding the vanilla mesh's ID. The cage data below does **not** depend on the render mesh — Ubisoft's Bodark rebind kept it byte-identical — but a new mesh still has to be mapped onto it:

- `ClothUserData.UserVerticesCount` (4354) — a fixed simulation-vertex count.
- `ClothVerticesCurrentPosition` (4363) — those sim vertices' rest positions, in the **vanilla** mesh's space.
- `ClothConstraints` / `ClothStretchingConstraints` / `ClothMeshConstraints` / `ClothMeshIndexBuffer` — the spring network and sim topology, addressed **by vertex index**.
- `ClothAdditionalVertices*` (4561–4565) — a small set of extra points bound per sim **triangle** by barycentric coordinates (likely collision; *not* the render-mesh binding — see the correction note further below).
- `ClothPerVertexData*` (4529–4532) — per-vertex sim attributes indexed to those same vertices.

When you swap in a **new** coat mesh (different vertex count/order/positions — even if it looks similar), the mapping still describes the vanilla mesh's vertices, so it no longer fits your geometry → "refuses to take on." *Inferred, not observed:* what the runtime does when the mapping fits nothing. (ATK sets `IsGeneratedFromCloth` on the cage preview its `ToMesh` builds; it says nothing about GRB render meshes.)

### The "weight paint" is `MaxDistance`, stored as a vertex color

A key clarification for anyone weight-painting cloth: the value that controls cloth behavior per vertex is **`VertexMaxDistance`** — how far a vertex may move from the skinned/animated pose (**0 = fully pinned** to the body, **higher = free to swing**). In ATK 1.3.1's cloth/softbody GLB export, `VertexMaxDistance` is baked into vertex color `Color1` (verified in `SoftBody`/`MotionSoftBodyLOD` → GLB conversion); in 1.3.7 both exports write it to `Color0` (`Cloth.cs` as 255 − MaxDistance, `SoftBody.cs` raw; verified by decompile, 2026-12-06). Either way this cloth "paint" is a **vertex-color channel**, *not* an ordinary skin weight. ⚠️ **But that GLB export does not run for GRB** (the cloth reader is gated off, in 1.3.7 too — see "The tooling gap" below), so you can't currently get this Blender view for a GRB cloth through ATK. On GRB, the MaxDistance the game enforces lives in §4365 `ClothConstraints`, buffer 4 (corrected 2026-12-06, below); edit it at the section level. Either way, painting ordinary skin weights alone will not produce cloth motion.

> **How the paint is stored on GRB (verified 2026-07-03).** ATK's `MotionSoftBodyLOD` reader (for its *supported* games) expects the 6 per-sim-vertex paint arrays — `VertexMaxDistance`, `BackStop`, `GravityScale`, `Damping`, `SkinWidth`, `Friction` (in that order, MaxDistance first) — **length-prefixed**. GRB writes them **BARE instead: `6 × byte[V]` contiguous** (no length prefixes), the whole block ending exactly at the `ClothPackage`'s trailing `int32 blobLen`. So to locate/edit `VertexMaxDistance` in a GRB cloth, take the **first `V` bytes** of that `6·V` run. Verified on both Tactical Kilt cloths and both their LODs. (A spatial correlation to the §4363 sim positions was weak, so the paint uses a different vertex order than the position buffer.)

> **Corrected 2026-12-06: the limit the game enforces is not in these arrays.** ATK 1.3.7's new `MotionClothPackageBuilder` cooks MaxDistance into **§4365 `ClothConstraints`**. That section is six quantized byte buffers, concatenated:
>
> ```
> [structural, shearing, bending rest lengths, BackStop, MaxDistance, stretching rest lengths]
> ```
>
> They are followed by the stretching anchors: a `short` per vertex, padded `0xFF` to 16 B. §4364 holds the six sizes in 16 B units, and §4366 holds six `(Scale, Offset, Magic)` float triples, with value = byte × Scale + Offset. *Verified (decompile).*
> - Layer 3 read buffer 4 in all 108 vanilla bodies. The live kilt's particles track it one for one (Spearman 0.989, median +0.02 mm). *Verified* ([`../meta/notes-harness-memory.md`](../meta/notes-harness-memory.md), "MaxDistance lives in §4365").
> - The bare 6×V arrays above match ATK's `MotionClothLOD` editor arrays, so they are most likely editor-side data the runtime doesn't read. *Inferred.*
> - To change how far a particle may move, edit §4365 buffer 4 and its §4366 quantizer, not the first `V` bytes of the bare run.

> ✅ **Polarity closed (2026-12-06): MaxDistance 0 = pinned, on GRB too.** The question came from ATK's author's wiki (see [below](#what-atks-own-wiki-says-about-cloth-mapped-to-grb)), which authors Color 0 as **rigidity**: white (1) = pinned, black (0) = free, unpainted = pinned. Both conventions turn out to be one rule.
> - **ATK 1.3.7's code** (`MotionClothGenerator.BuildLod`) turns the authoring colour into MaxDistance on import.
>   - A vertex whose Colour 0 luminance is ≥ 0.999 is pinned: MaxDistance 0, gravity factor 0.
>   - A free vertex gets MaxDistance (1 − lum) × `ScaleMaxDistance` (default 0.5 m) and gravity factor `GravityScale`.
>
>   So the wiki's "white = pinned" and ATK's "MaxDistance 0 = pinned" are the same rule, inverted on import. *Verified (decompile).*
> - **GRB's bytes:** in all 101 vanilla bodies whose w flags mark attachment rows, those rows read MaxDistance 0 in §4365 buffer 4. *Verified.*
> - **Kind 0 was never MaxDistance.** In ATK 1.3.7 the per-vertex channels (§4529 / §4531 / §4532) are `{gravity factor, –, skin-width scale, –, –, –}`, and MaxDistance isn't one of them. *Inferred* for GRB: kind 0 is the gravity factor and kind 2 the skin-width scale. That makes the male kilt's kind 0 (0.99 at the waist → 0 at the hem, the reading that raised the question) a gravity factor that leaves its free hem weightless.
> - The census that leaned 5:2 before the decompile is kept for the record in the same notes.

### The tooling gap (why it "can't be used right now")

**ATK v1.3.1's hardcoded cloth reader is gated off for GRB** — so the Mesh-Viewer, GLB export, `ToMesh`, and cloth **generation** never run on GRB cloth. `Cloth : SoftBody` uses `SoftBody.Read`, whose very first line throws unless the game is in `SoftBody.SupportedGames` = {AC2, Brotherhood, Revelations, AC3, AC3Remastered, BlackFlag, Rogue, Unity, Syndicate} — **`GhostReconBreakpoint` is not in it**. The exception is caught and the resource is marked `Failed`, so its states/LODs/ClothPackage are never parsed by that path. In the GUI a GRB cloth never reaches the Mesh Viewer: `FileHandler.ProcessFile` first looks up the class's `SupportedGames` (for `Cloth`, the one it inherits from `SoftBody`) and, when the active game isn't in it, sends the file to the schema path below, which for GRB hands it to Windows. The Mesh-Viewer cloth action repeats the same check. *(Verified 2026-12-03: decompile, plus reflection on the loaded DLL, which finds `SoftBody`'s list on `Cloth`.)* **Still true in 1.3.7** *(verified 2026-12-06, decompile of `D:\ATK\v1.3.7\` on SylDesk)*: `SoftBody.SupportedGames` adds only `Origins`, and `MotionSoftBodyLOD`/`MotionSoftBodyState` support Unity, Syndicate and Origins. (This is also why the `MotionClothLOD`/`ClothLOD` LOD schemas don't describe GRB's bytes — both LOD families exclude GRB too; see the render↔sim section below.)

> **Two separate ATK paths, and neither runs for GRB cloth.** Beyond the hardcoded reader (gated off for GRB), ATK has a **schema-driven** XML export/import path (`FileHandler.HandleSchemaXML` → `DataStorage.ActiveSchema.ExportXml`/`ImportXml`) that serializes typed resources generically from a data schema, independent of `SoftBody.SupportedGames`. **For GRB it cannot run, because ATK has no GRB schema.** Every GRB cloth edit to date has gone through the raw-byte tools ([`../tools/motioncloth.py`](../tools/motioncloth.py)) and a compressed `.data` repack. *(And whether the runtime reads `ClothProperties.Gravity` at all is unresolved — see the status banner.)* ATK offers no GRB rebind; this repo's offline encoder ([`clothbind.py`](../tools/clothbind.py), 2026-11-29) is the route, untested in game.
>
> **Verified (ATK 1.3.1, decompiled; research log 2026-12-01 fourth, re-checked by running ATK's own code 2026-12-03):**
> - ATK embeds 14 `.schema` files, all for Assassin's Creed games. `DataStorage.SchemaFileNames` maps ten games to them, AC1 through Syndicate, and has no GRB key.
> - `LoadSchema` (and `LoadSchemaAsync`) sets `ActiveSchema` to null first and returns at once when the active game has no key. With GRB active, it returns and `ActiveSchema` stays null.
> - With no schema, `HandleSchemaXML` exports nothing and imports nothing: it passes the file to the Windows shell (`OpenInExplorer.OpenFile`). Forcing the schema path (Shift + double-click) changes nothing for GRB.
> - An XML marked as schema-made is refused at compile time with "Failed to compile XML." when `ActiveSchema` is null (`XmlUtils.CompileXml`).
> - The same gap stops the shader-graph export, a developer test entry in the explorer (`Context_TestCompileShader_Click`) that reads a `MaterialTemplate` through `ActiveSchema` without a null check.
>
> So "tune GRB cloth via ATK XML" is not an untested route: ATK 1.3.1 doesn't have one.

## What ATK's own wiki says about cloth, mapped to GRB

ATK's author keeps a tutorial wiki on GitHub (`Kamzik123/AnvilToolkit-Resources`). This section compares two of its pages with what this KB has on GRB:
- **Creating Custom Cloth**, edited 2026-08-01/02;
- **Cloth Settings**, 2026-04-09.

Compared on 2026-12-06 against wiki commit `a7ee3e0`.

**The wiki never mentions GRB.** Treat every row below as author documentation for other Anvil games: inferred for GRB unless the status says verified. The Cloth Settings page itself says it covers only AC1 to Rogue. So its `ClothSettings` fields, including `UseGravityBone`, `GravityBoneID` and `GravityBoneScale`, describe legacy cloth and have no known MotionCloth counterpart. The closest GRB analogue is Reflex3's gravity node ([`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)).

| Wiki concept (MotionCloth) | What the wiki says | GRB status in this KB |
| --- | --- | --- |
| Visual mesh driven by a small simulation mesh | A detailed mesh is projected onto a cage of about 50–200 points, and the cage must sit close to it | **Verified on GRB:** the render↔sim mapping (below) rebuilds the render mesh from the cage to 0.45 mm; the kilt's LOD0 cage has 262 particles |
| Both meshes skinned to one skeleton | Required | **Verified on GRB** (the sim cage and the render mesh are both skinned) |
| Manifold cage | Each cage edge is shared by at most two triangles, or MotionCloth rejects the cage | **New.** Checkable offline from `ClothMeshIndexBuffer` (4371) for every vanilla cage |
| "Dynamic" flag on the mesh | The visual mesh must carry it for cloth to work | **New, unchecked on GRB** |
| Colour 0: rigidity | White = pinned, black = free, unpainted = pinned; stay at 0.05 or above, since fully free points go unstable | **No conflict (closed 2026-12-06):** ATK 1.3.7 turns this colour into MaxDistance on import (white → 0 = pinned), and GRB's §4365 buffer 4 reads 0 on the attachment rows of all 101 flagged bodies. See [above](#the-weight-paint-is-maxdistance-stored-as-a-vertex-color) |
| Colours 1–4: BackStop, damping, skin width, friction | Optional per-point layers | **ATK 1.3.7 (verified, decompile):** Colour 1 becomes BackStop in §4365 buffer 3, and Colour 3 becomes the skin-width scale, per-vertex channel 2. Colours 2 and 4 (damping, friction) go only into the LOD's editor arrays: the package builder gives them no channel, and writes `ClothProperties.Damping`/`Friction` as the global value, or 0 when the per-vertex option is on. The kilt enables channels 0 and 2, exactly the builder's pair; its BackStop reads 5 mm everywhere on female LOD0 (verified, bytes) |
| Gravity Scale | One global multiplier, "not painted per point" | **Partly reconciled:** ATK 1.3.7 expands it per vertex into channel 0, the gravity factor: `GravityScale` where free, 0 where pinned (verified, decompile). *Inferred* for GRB: kind 0 is that factor, and it is 0 on every female LOD0 particle. Kind 2 (1.0 → 0.02 waist to hem) is the skin-width scale, not gravity. §4357 +26 is a length across all 108 bodies (census, 2026-12-06), likely the base skin width kind 2 scales (*inferred*) |
| Gravity (0, 0, −10), Z up | The default | **Verified stored and loaded:** four copies per body. S1's +10 reached the live instance, yet the hem still hangs, so whether the solver uses this field is open |
| Blend Factor, Max Speed | Higher blend hugs the animated pose; Max Speed caps runaway points | **Not at +34 (verified 2026-12-06):** §4357 +34 is a zero byte in all 108 vanilla bodies, so GRB's layout has shifted from ATK's there; the float at +35 reads 1.0–1.06. Where GRB keeps Blend Factor is open |
| Structural / Shearing / Bending / Stretching constraints | On / off / on / on by default | **Location verified** (§4356 flags); vanilla values not surveyed |
| Sphere Radius Scale | Not used by MotionCloth | **New** |
| Convert to Cloth | Needs ATK 1.3.7+ for MotionCloth games | **Not for GRB yet:** 1.3.7's cloth reader still gates GRB out ("The tooling gap" above; verified, decompile). Whether its convert menu runs with GRB active, and whether its builder writes GRB's layout, is untested. Its builder is still the best map of GRB's §4364–§4366 and §4529–§4532 bytes. See [`04`](04-anvil-toolkit.md) for the changelog |

**For the poncho** ([`../meta/project-goal.md`](../meta/project-goal.md)): the wiki's pipeline builds a fresh cage for a new mesh. Our rebind keeps the coat's cage, paint and constraints and regenerates only the mapping (approach 4 below). The wiki's rule that the visual mesh must sit close to its cage carries over: a poncho has to be fitted to the coat's cage. 1.3.7 still gates GRB out (verified). *Inferred:* even if it ran, its generator may not write GRB's layout. In 1.3.1 it produces `VisualVertexMappings`, which real GRB cloths leave empty; GRB uses the barycentric `ClothAdditionalVertices*` sections instead (research log, "`VisualVertexMappings` = 0").

**For the pinned kilt hem**, the wiki gave candidates and ATK 1.3.7's code settled the main one. Layer 3 worked through them on 2026-12-06, first with a census of all 108 vanilla cloth bodies, then with the 1.3.7 decompile. Details are in [`../meta/notes-harness-memory.md`](../meta/notes-harness-memory.md) and the research log's 2026-12-03 (seventh) addenda.
- **The hem is capped (verified).** Female kilt LOD0's MaxDistance (§4365 buffer 4) peaks at **3.2 cm**, the smallest of all 108 bodies (median 30 cm, up to 2 m). By band, waist to hem, it reads 0.4 / 3.0 / 5.9 / 12.0 / 20.4 mm. The live particles sit at their caps (Spearman 0.989 against W5's per-particle distances). The hem "hangs" because it can't go anywhere.
- **No gravity reaches it (inferred, strongly).** Kind 0, read as ATK 1.3.7's gravity-factor channel, is 0 on every female LOD0 particle and on the male kilt's free hem. So S1's +10 acted on nothing. Something else, likely collision against the body, presses the particles to their caps (inferred).
- **Polarity: closed.** See the ✅ callout [above](#the-weight-paint-is-maxdistance-stored-as-a-vertex-color).
- **Killed:** Blend Factor at +34 (a zero byte everywhere), and +26 as a gravity scale.
- **Kind 2 as a pin weight: retired.** It reads as the skin-width scale (1.0 at the hips → 0.02 at the hem; *inferred*), and T1′ leaves it as authored.
- **The test:** T1 as staged leaves MaxDistance alone, so it could lift the hem by 2–3 cm at most, inside stance noise. **T1′** keeps S1's +10 and makes two changes on both female LODs:
  - it frees buffer 4: 0 for the top 20% of rest height, rising to 0.5 m at 80% depth;
  - it sets kind 0 to 1.0 wherever a particle is free.

  It is built (784 bytes vs S1 per forge copy) and wired as `t1prime-pad` / `t1prime-bg`. Its outcome table is in the notes. Not yet run.
- **Still open:** an undecoded 192-byte `SoftBodySettings` that could hold a skinning floor.

## A practical approach to cloth modding (current best guidance)

> ⚠️ **Every route below ends in an ATK repack of a real forge.** Back up that forge first and verify the copy (size + hash). ATK's `Backups\` is not a restore point on a modded install: it keeps the oldest state it saw ([`07-modding-workflow.md`](07-modding-workflow.md)).

Ordered by reliability with today's tools. **None of them is confirmed in game.** Reshape-in-place (2) and the encoder route (4) are both untested in game; 2 ranks above 4 because it changes less of what the game shipped, not because either has been tried. This order gets revisited after lane 2A's STEP 1 and E1 ([`../meta/next-session.md`](../meta/next-session.md)): STEP 1 tests whether any cloth we write loads, and E1 whether a mapping we encode drives the mesh.

1. **Tune existing cloth (research lever, runtime-effect under test):** ATK **cannot XML-export GRB cloth**, so tuning is done by editing the raw MotionCloth sections directly ([`../tools/motioncloth.py`](../tools/motioncloth.py) reads/round-trips sections; [`../tools/clothwrap.py`](../tools/clothwrap.py) writes the cloth `.data`: fixed 2026-11-30, any length, byte-exact on vanilla; `--gravity X,Y,Z` sets all four gravity copies; `--pack` takes a `.Cloth`) and repacking a **compressed** `.data`. ⚠️ **Whether *any* cloth-parameter edit affects GRB at runtime is UNRESOLVED:** gravity (both §4357 and the dedicated §4398), stiffness (§4360), wind (§4397), and MaxDistance all showed **no in-game effect** — but those results are **confounded** by a forge shadow (the cloth is duplicated across `DataPC.forge` and a WorldMap base forge; we edited only one), the container-header bug and single-copy gravity edits, and remain unconfirmed. Not a reliable knob yet — see the status banner and [`../meta/next-session.md`](../meta/next-session.md).
2. **Reshape, don't re-topologize (the soundest route):** edit the **vanilla** garment mesh **keeping the same vertex count and order** (move/reskin/retexture, don't add/remove/reorder vertices). Keeping count and order keeps the mapping's table aligned. But each mapping record encodes the *vanilla* vertex relative to the cage, and the decode rebuilds the vanilla mesh from it to 0.45 mm. *Inferred, untested:* if the runtime drives the mesh from the mapping, moved vertices are pulled back toward the vanilla shape. To avoid that, re-encode the mapping for the reshaped mesh: `python tools/clothbind.py bind <donor .data> --mesh <reshaped mesh .data> --lod N --bind donor --out r.Cloth`, then `python tools/clothwrap.py <donor .data> --oodle <oo2core_7_win64.dll> --pack r.Cloth --out r.data`. E1 tests exactly this operation on an unchanged mesh; it is staged, not run. Silhouette changes are limited.
3. **Edit the cloth's `MaxDistance` paint (raw-section; ATK GLB path unavailable for GRB):** `VertexMaxDistance` (per-vertex pin↔free) is the drape/pinning control. ATK's GLB `Color1` route for editing it **does not run for GRB** (cloth reader gated off), so on GRB it must be edited in the raw per-vertex paint arrays at the section level. Runtime effect on GRB is **untested** (same open question as the tunables above).
4. **New mesh on a vanilla cage (encoder built offline, untested in game):** Ubisoft's Bodark cloth shows the operation — keep the cage, constraints and paint, and regenerate only the mapping. `clothbind.py bind` writes that mapping and `clothwrap.py --pack` writes the `.data`. No new-mesh rebind is staged yet, and Ubisoft's own pair differs by only 8 vertices, so a mesh far from the cage is untested. ATK has no GRB cloth generation. **This is the frontier.**

> **Bottom line for Sami:** the cloth didn't take on because `TP_WalkerCoat_Cloth`'s mapping describes the *vanilla* coat's vertices, not a name — your new mesh has different vertices, so the baked mapping no longer fits. The reliably-achievable win today is **reshape the vanilla garment while preserving its sim-cage vertex count and order** (constraints are index-addressed). Parameter *tuning* is possible only via raw-section edits + a compressed repack, and **whether ANY cloth-parameter edit moves GRB cloth at runtime is UNRESOLVED** — every param tested (gravity §4357/§4398, stiffness §4360, wind §4397, MaxDistance) showed no effect, but confounded by the forge shadow, the header bug and single-copy edits. Adding cloth to genuinely new topology needs a new mapping, which `clothbind.py` now writes offline (2026-11-29); whether GRB accepts it is untested (E1 staged). **But note (per Sami's actual goal, [`../meta/project-goal.md`](../meta/project-goal.md)): the real objective is *rebinding* cloth to a new mesh, not tuning — and a promising alternative is GRB's ATK-readable `.skeleton` bone-physics path.** *(Note: the XML/GLB cloth workflows this doc references are ATK's capability for its **supported** games — they don't run for GRB.)*

## The render↔sim remap — design, and what ATK already gives us

> ## ✅ DECODED 2026-09-18 — the render↔sim wrap, completely
>
> **The static blockers below are closed.** The stored wrap is a **per-render-vertex barycentric mesh
> mapping** for four attributes (position, normal, tangent, binormal). It rebuilds the real render mesh from the
> sim cage to a median of **0.45 mm** across **87 distinct cloth LODs / 489,472 vertices** (Walker LOD0:
> 0.38 mm, normal 3.8°, tangent 2.9°, binormal 1.6°). Every structural claim holds on **all 156** MotionBodies.
> Tool: [`../tools/clothmap.py`](../tools/clothmap.py). Provenance: the 2026-09-18 research-log entry.
>
> The block after each LOD's `ClothPackage` (after the TriQuad / sim positions / sim normals / sim indices
> arrays, an empty list and `i32 renderCount`):
>
> ```
> +0    u32 1, u32 0 ×12
> +52   u32 bufferSize          dwords, counted from +56
> +56   u32 tableOffset = 18    dwords from +56
> +60   u32 recordsOffset       dwords from +56 = 18 + ⌈renderCount/2⌉
> +64   f32 min_uv[4] · scale_uv[4] · min_h[4] · scale_h[4]      (position, normal, tangent, binormal)
> +128  u16 table[renderCount]  record index per render vertex, 0xFFFF = skinned only; padded to 4 B
>       record × bound, 20 B:   u8 u[4] | u8 v[4] | u8 h[4] | u16 sim[3] | u16 1
> ```
>
> - `value = min + byte × scale`, weights **`(u, v, 1 − u − v)`** on `(sim[0], sim[1], sim[2])`.
> - **position** `= Σ wᵢ · (xᵢ + h · nᵢ)`, with `nᵢ` the cage's vertex normals from the same arrays.
> - **normal / tangent / binormal** `= unit(Σ w'ᵢ · xᵢ + h' · unit(Σ wᵢ · nᵢ) − position)`. Each direction
>   point sits at unit distance from the position.
> - **The table is the record↔render-vertex map**, and records are in render-vertex order. The ~547 "0xFFFF
>   delimiters" read on 2026-07-01 are the 548 vertices the cloth does not drive.
> - The MotionBody stores the same numbers again (§4374, §4376, §4377, §4379, §4380, §4386, §4389–4393,
>   §4403–4410, §4414; see [`../reference/cloth-section-types.md`](../reference/cloth-section-types.md)), and
>   the LOD tail's VisualMesh handle holds the render mesh's ID. **A rebind must rewrite all of them.**
> - ⚠️ ATK's `Vertex.Position` is **before** `Mesh.Scale` (2.0 on these garments). Multiply, or the render
>   mesh sits at half size against its own cage.
>
> ### ⭐ Vanilla already contains a rebind
>
> `TP_Top_Bodark_Trench_Cloth` (Kropotkine) carries a sim cage **byte-identical** to Blake's
> `IanBlake_TrenchCoat_Cloth`, still named `Sim_Tsec_IanBlake_Trench_LOD0`. Its mapping, though, is
> **regenerated** for Kropotkine's own mesh. §4386 names `TP_Top_Bodark_Trench_LOD0_VIS`, 0 of 2,243
> records match Blake's, and it rebuilds Kropotkine's mesh to 0.42 mm. **Ubisoft put one garment's cloth
> physics onto another mesh by keeping the cage and regenerating the mapping.** That is the project goal's
> exact operation, and it tells a rebind which bytes to write: the mapping, not the cage.
>
> *What this does NOT settle:* whether a mapping **we** write is accepted at runtime. Lane 2 STEP 1 (does a
> modified cloth load at all?) still gates shipping.
>
> ### Encoder built 2026-11-29 (offline)
>
> - [`clothbind.py`](../tools/clothbind.py) re-encodes all 114 vanilla LODs (60 cloths) from their own meshes.
>   Table, §4414, section order and sizes are identical. The chosen triangle matches Ubisoft's on 98.8 % of
>   records (median per LOD). Position error is 0.332 mm median against Ubisoft's 0.443 mm.
> - It regenerates Ubisoft's Bodark rebind from Blake's cloth: table, §4414, cage and VisualMesh ID
>   identical, 99.38 % of triangles.
> - Measured rules: nearest cage triangle in index-buffer order, ties to the lowest index; direction points
>   sit 1 m from the position; quantization header `max == f32(min + 254.5 × scale)`.
> - *Inferred from measurements:* Ubisoft keeps the mesh's binormal and flips it onto `T × N`'s side.
> - *Inferred:* Ubisoft's mappings were computed from inputs that differ from the shipped meshes, which is
>   why their bytes can't be matched exactly.
> - The bound set is an authoring choice; `--bind near:D|all|mesh|donor` sets it.
> - **Not verified:** that GRB loads the result or drives the mesh from it. STEP 1 and E1 are staged, not
>   run. Provenance: the 2026-11-29 (third) and 2026-11-30 (third) research-log entries.

<details>
<summary>The July 2026 model of the wrap and its three dated notes (2026-07-01, 2026-07-01, 2026-07-02), superseded by the 2026-09-18 decode above — kept for provenance</summary>

> **⚠️ Update (2026-07-01, later) — the "4561–4565 is the render↔sim binding" claim below is WRONG; corrected here.** After parsing the real render mesh (`TP_Tacvest_Walker_Coat_LOD0.Mesh`) I can rule that model out. What actually holds:
> - **The render mesh is far larger than the cloth's "additional vertices."** Walker LOD0 render mesh = **1816 vertices / 3263 triangles** (verified three ways: vertex-buffer size ÷ stride, max index = 1815, `MeshPrimitive.NumVertices` = 1816); LOD1 = 956. The cloth's `ClothAdditionalVertices*` describe only **62** (LOD0) / 114 (LOD1) points. So `render ≠ sim + additional` (1816 ≠ 170 + 62), and **4561–4565 is *not* the full render↔sim binding.**
> - **The render mesh is an ordinary skeleton-skinned mesh.** Its per-vertex skinning is to a **skeleton**, not to the 170 sim vertices, so the render mesh does **not** store a per-vertex binding to the sim mesh. *(⚠️ **Corrected 2026-09-01:** this originally said the skinning was **two-bone** with indices spanning **0..23**. It is **four-influence** — `Joint4` at vertex bytes 24–31, four indices then four weights, `{1: 490, 2: 53, 3: 238, 4: 1035}` on LOD0 and indices 1..25 against a 30-bone list. The old reading parsed bytes 32–35, which are a **colour** channel. Verified against ATK's own reader running headless — see the 2026-09-01 research-log entry and [`../tools/atk_bridge.py`](../tools/atk_bridge.py). **The conclusion in this bullet is unaffected**: it rests on 1816 ≠ 170 + 62, which still holds.)*
> - The 62 "additional vertices" reconstruct (barycentric on sim triangles) to points **on the sim surface** but do **not** coincide with render vertices (nearest render vert ≈ 2% of mesh scale away, same offset as the sim verts themselves). They are a small **per-triangle** set — consistent with ATK's literal class name *"additional **collision** vertices."* Their exact role is unconfirmed.
> - What is **still correct** below and stands: ATK can't read GRB cloth at all (the `SoftBody.SupportedGames` gate); the byte-exact 4561–4565 **structure/sizing/decode** (CSR + the per-LOD-normalized quantization); and `tools/motioncloth.py`.
>
> **⚠️ IN-GAME UPDATE (2026-07-01): the model is UNTESTED in-game (inconclusive tests — a wrong-subset edit).** Live tests edited ghillie cloths (wrap twist/collapse, 10×-reversed gravity), verified applied to the running forge — all showed no visible change. But the edits covered only **11 of ~33 base ghillie cloths** (the wrapped subset), and the tester's specific ghillie very plausibly uses one of the other 22 (no patch/mod overrides the base ghillie cloths, so wrong-*file* is the likely cause). The tester confirms ghillie strands **do** respond to movement and wind — i.e. they **are** cloth-simulated — so an earlier "ghillie strands are skinned" note was **wrong and is retracted.** Net: the null results are **inconclusive (wrong subject/file), not disconfirming.** **"Wrap = render driver" is neither confirmed nor disproven — still untested.** To make it clean: edit *all* ghillie cloths (or the tester's exact item), gravity-control first (must billow a working cloth), then wrap-collapse. See [`meta/research-log.md`](../meta/research-log.md) (2026-07-01 "RETRACTION" entry). The static findings below stand; their runtime role is simply not yet validated. *(2026-11-30: `clothwrap.py --diagnostic` changes the block's cage indices but not §4393 or the body copies, so a collapse built with it may show nothing even if the mapping is read.)*
>
> **⚠️ Update (2026-07-02):** further testing sharpened two things here. (a) The ghillie strands are **pinned** (`VertexMaxDistance ≈ 0`) — they move from skinned motion, not free sim — so they were a poor wrap subject regardless. (b) The "run the `--gravity` control first" advice is now unreliable: editing the gravity field showed no in-game effect (later found to be confounded by a forge shadow, 2026-07-03 — see the status banner), so it can't serve as a positive control. Gravity testing has since been reframed: because the nulls are shadow-confounded, the open question isn't *which section* to edit but whether a **shadow-free** cloth edit (a complete both-patch-forge override) takes effect at all — see the status banner at the top and [`../meta/next-session.md`](../meta/next-session.md). The wrap-as-render-driver question remains **in-game unvalidated**.
>
> **Net (static analysis — now downgraded, see the in-game update above): the render↔sim wrap appears STORED in the cloth.** Each cloth LOD carries, *after* its sim `ClothPackage`, a large per-LOD block (~35 KB for Walker LOD0) holding the render mesh's data — including a **per-render-vertex binding to ~3 nearby sim vertices** (fixed ~20-byte records; the render vertex count 1816 prefixes it). Evidence: the region holds ~5833 sim-valued indices ≈ 1816 render verts × 3; the records are a **fixed 20-byte layout** — `[u16 flag][6× u16][3× u16 sim vertex index]` *(superseded 2026-09-18: `[12×u8][3×u16 sim][u16 1]`)* — and the 3 sim indices per record form **tight local triangles** (median spread ≈ 1.5 sim-edge-lengths, vs. mesh-scale for random triples). Reconstructing `Σ wₖ·simP[idxₖ]` lands ≈0.013 from a render vertex (the sim↔render frame offset). So the render mesh follows the sim mesh via a **stored wrap** (render vert → local sim triangle + weights), *not* runtime proximity. ~70% of render verts (**1268**/1816 — the exact record count confirmed below; an earlier phase-scan estimate of 1361 is superseded) are bound; the rest are likely rigid/skeleton-only. This is the real render↔sim binding — the `4561–4565` "additional vertices" are a separate small collision set. The block layout is `[small header][reindex-grouping table][1268 wrap records]`: exactly **1268 contiguous 20-byte records** (one per *bound* render vertex — ~70% of the 1816), preceded by a `0xFFFF`-delimited table that groups the 1268 record indices into ~547 buckets (loosely sim-vertex-related) *(superseded 2026-09-18: the table is one `u16` per render vertex, `0xFFFF` = skinned only)*. ~~**Still to decode:**~~ *(decoded 2026-09-18, above)* the **6-u16 weight encoding** (doesn't decode as a plain normalized barycentric — sums to ~1.2–1.5, ~0 correlation with the nearest render vert's barycentric) and the **record↔render-vertex correspondence** (records carry no render index; ordered by the grouping table, not mesh-buffer order). These are entangled and hit a static-analysis wall — the exact bucket key isn't pinned (169 buckets share a common sim vertex but only 72 distinct). ~~**Best path now: an in-game round-trip**~~ *(superseded 2026-09-18: encode and compare against vanilla first)* — write a best-effort encoder (new render vert → nearest sim triangle + barycentric, in the confirmed `[flag][weights][3 sim idx]` form) and validate by loading in GRB. See [`meta/research-log.md`](../meta/research-log.md) (the 2026-07-01 "hunt the wrap" / "Wrap record structure" / "Wrap block sub-structure" entries). The subsections below are kept for the verified 4561–4565 section-format details; their *interpretation* ("additional = render verts") is superseded.

</details>

This is the frontier task (bind a vanilla `.cloth` to a *new* garment mesh). The sections below document what's verified about the cloth's own data. The mechanism is decoded (2026-09-18) and encoded (2026-11-29); what's open is whether the runtime drives the mesh from it (E1, staged).

### Survey: which cloths carry additional vertices (4561–4565)

Extracting and scanning **all 56 `Cloth`-typed resources in `DataPC.forge`** (via the forge index + Oodle; see [`tools/`](../tools/README.md)) shows two groups. 20 of 108 bodies carry the additional-vertices sections — exactly those with `UseAdditionalVerticesForCollision` (§4356 byte 18) set, which supports the collision reading (2026-11-30):

- **Plain (majority)** — no `ClothAdditionalVertices*` (4561–4565) sections. Just the sim mesh + constraints. Examples: `IanBlake_TrenchCoat_Cloth` (186 sim verts / 305 tris), `JaceSkell_Jacket_Cloth`, most ghillies.
- **With additional-vertices (subset)** — also carries the `ClothAdditionalVertices*` sections: `A` extra points bound per-triangle to the sim mesh (barycentric). Examples: **`TP_WalkerCoat_Cloth`** (170 sim verts / 288 tris, `A`=62), `Cloth_HunterCoat`, `Tsec_Madera_Coat_Cloth`, `Cloth_Hunter_Hood`.

> ⚠️ *An earlier version of this section called these "direct vs barycentric render↔sim binding" schemes and claimed the second binds the render mesh to the sim mesh. That is wrong (see the correction note above): the render mesh is a separate, much larger, skeleton-skinned mesh in both cases, and the additional-vertices sections are a small per-triangle point set (likely collision), not the render binding.* What still holds for reskinning: constraints are addressed by sim-vertex index, and the cage lives inside the cloth, so reshaping the render mesh never touches it.

### The exact binding data (verified from `MotionSectionFactory`)

The sim mesh:
- `ClothUserData.UserVerticesCount` (4354) — sim vertex count `V`.
- `ClothVerticesCurrentPosition` (4363) — `Vector4[(V+15)&~15]`, sim vertex rest positions.
- `ClothMeshIndexBufferSize` (4370) → `ClothMeshIndexBuffer` (4371) — `Triangle[]`, sim topology.

**The `ClothAdditionalVertices*` sections** describe **`A` extra points bound per-triangle to the sim mesh** by barycentric coordinates. ⚠️ *These are a small set (62 on Walker LOD0), not the render mesh — see the correction note above; their role (likely collision) is unconfirmed.* The layout is a compact per-triangle (CSR) form, sized off `ClothAdditionalVerticesCounters` (4561 = `{AdditionalVerticesBufferSize N, AdditionalVerticesSIMDSize M}`). Verified on Walker LOD0 (170 sim verts, 288 sim tris): `N = 288 = triangle count`, `A = 62`, `M = 64`. The section format itself (below) is byte-exact and stands regardless of what the points are used for:
- `ClothAdditionalVerticesTriangleVerticesCount` (4562) — `byte[N]`, indexed **per sim triangle**: how many additional points sit on triangle *t*. `sum = A`.
- `ClothAdditionalVerticesTriangleFirstVertexIndex` (4563) — `ushort[N]`, indexed **per sim triangle**: the first additional-point index for triangle *t* (CSR offset into the `A`-length list). `4563[last] + 4562[last] = A`. Triangle *t*'s 3 sim verts are `IndexBuffer(4371)[3t .. 3t+2]`.
- `ClothAdditionalVerticesBarycentricCoordinatesParameters` (4564) — a `SIMDF8` = 3 floats `{Scale, Offset, Magic}`. `Scale` is a **per-LOD normalization** (`Scale = maxStoredWeight / 255`), and `Magic = Scale·255` = that max. It is **not** a fixed ½ bound: Walker LOD0 = `{0.0020564, ≈0, 0.5244}`, LOD1 = `{0.0029458, ≈0, 0.7512}`.
- `ClothAdditionalVerticesBarycentricCoordinatesData` (4565) — `ushort[M]`, **one ushort per additional vertex** (M = `A` padded up to a multiple of 8; tail padded with `0xFFFF`). **Decode:** split each ushort into two bytes; `weight = byte·Scale + Offset` gives **two** of the triangle's three barycentric weights (at fixed vertex slots, in the sim index-buffer's vertex order), and the third weight = `1 − u − v`. Verified on Walker: every stored weight is `≤ Magic` (0/62 and 0/114 exceed), the tail is all `0xFFFF`, and reconstructing each additional vertex's rest position from the sim rest positions (4363) lands **inside the sim-mesh bbox for all of them**. *(Inferred, needs the render mesh or an in-game trial to pin: the exact slot permutation — which two of the three vertices are stored, which byte is which, and which is derived. The derived third is **not** consistently the largest weight, so the encoding uses a fixed per-triangle vertex order, not magnitude sorting.)*

### What a reskin encoder needed — built 2026-11-29

An earlier draft here described an encoder that recomputes `ClothAdditionalVertices*` for a new render mesh. **That plan was based on the wrong model** (see the correction note above): 4561–4565 is a small per-triangle point set, not the render mesh's binding, so re-encoding it would not rebind a new garment. The genuine binding was since **located** (see the "Net" note above): the cloth stores a **per-render-vertex wrap** — ~1268 fixed 20-byte records — in the per-LOD block *after* the sim `ClothPackage`, each binding a render vertex to ~3 local sim vertices (+ weights). Two things still block a reskin encoder: ~~**(1)** the record's **weight encoding** and the record↔render-vertex correspondence are only partly decoded~~ *(**closed 2026-09-18**, see the decoded block above)*, and **(2)** the wrap's role as the actual runtime render driver is **in-game unvalidated** (the one direct edit-test hit pinned ghillie strands — an invalid subject — see the in-game update above). The encoder was since built offline and validated against vanilla (see the callout above); (2) is what E1 tests, staged and not run.

**Still-useful pieces for whenever the mechanism is settled:**
- **The GRB render `Mesh` format is now parseable** (see the research log): `Mesh` → `CompiledMesh` → `ClusteredMeshData`, vertex format `Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Joint4_Col4ub` (stride 36; position = `int16 × QuantizationFactor`), **four-influence** skeleton skinning at bytes 24–31. This is what let us disprove the model, and it's the tool for validating any future binding hypothesis against real geometry. Since 2026-09-01 there is a second, independent way to read it: [`../tools/atk_bridge.py`](../tools/atk_bridge.py) calls **ATK's own** mesh reader headlessly, and the two agree on vertex/triangle counts.
- **ATK's generator** (`Cloth.FromMeshSet` → `GenerateVisualMapping`) can't be ported as is: its unsigned area ratios never go negative and it drops the height, while GRB mappings are full of negative weights and non-zero heights (decompiled 2026-11-29). `clothbind.py` keeps the idea and solves `P = Σwᵢ(xᵢ + h·nᵢ)` exactly instead.
- **The 4561–4565 section encoding is byte-exact** (CSR + per-LOD-normalized quantization, above) via [`tools/motioncloth.py`](../tools/motioncloth.py), should those points ever need editing.

**Reshape-in-place** (untested in game) needs none of the cage work: for cloths where you keep the vanilla **sim** mesh's vertex count and index order (constraints are index-addressed), you can move/reskin/retexture — the "reshape, don't retopologize" path documented above.

## Open questions (cloth-specific)

Tracked in [`meta/research-log.md`](../meta/research-log.md):

1. **How does a GRB MotionCloth drive its render mesh? — DECODED 2026-09-18, ENCODED 2026-11-29 (`clothbind.py`); in-game UNVALIDATED.** *(The rest of this item is the 2026-07 framing, kept for provenance.)* The render mesh is a separate, larger, skeleton-skinned mesh (Walker LOD0: 1816 verts vs 170 sim). The cloth stores a strong candidate for the render↔sim binding as a **per-render-vertex wrap** in its per-LOD block after the sim `ClothPackage`: ~1268 fixed 20-byte records, each tying a render vert → ~3 nearby sim vertices (+ weights), supported by the local-triangle geometry test (see the "Net" note above). **Not yet confirmed as the runtime driver** — the one direct in-game edit-test hit pinned ghillie strands (an invalid subject), so the wrap's live role is still open. Remaining: (a) validate in-game on a genuinely-simulated, player-viewable garment; ~~(b) decode the record **weight encoding** + the render-vertex-order correspondence~~ **(b) DONE 2026-09-18** — see the decoded block above — and the encoder is built (2026-11-29). Remaining: (a), which E1 tests (staged 2026-11-30, not run). Verified along the way: the GRB render `Mesh` format is parseable (`ClusteredMeshData`, `Pos3s` stride-36, int16×QuantizationFactor, four-influence skeleton skinning — corrected 2026-09-01 from "two-bone", see the research log).
2. ~~**Two cloth resources per garment**~~ — **answered** (see the Walker diff above): they are different-purpose (gameplay-wearable vs. cinematic), each with per-LOD bodies named `Sim_<Mesh>_LOD<n>`.
3. ~~**A fully accurate MotionCloth parser.**~~ — **built.** [`tools/motioncloth.py`](../tools/motioncloth.py) walks sections by their self-declared sizes (validated against `MotionSectionFactory`'s counter→buffer rules in [`reference/cloth-section-types.md`](../reference/cloth-section-types.md)) and round-trips byte-for-byte. The Cloth Inspector uses it (accurate counts + additional-vertices detection). The write/encode side is built too: `clothbind.py` (2026-11-29) and `clothwrap.py`'s writer (any length, 2026-11-30).
4. ~~**The ragdoll bone-collider list** found in the wearable cloth's editor data.~~ — **answered 2026-08-14; what it names verified 2026-09-16.** Extracted in full from `TP_WalkerCoat_Cloth`: a **550-char, semicolon-separated list of 13 collider names**, each `‹ragdoll›_‹Bone›_‹CRC32(Bone)›` (`TP_WalkerCoat_Ragdoll_Head_130111906` ×2, then `…_LeftArm_3951233754`, `…_LeftForeArm_2310617728`, `…_LeftHand_3061183340`, `…_LeftShoulder_759586984` ×4, `…_Neck_2149808493`, `…_RightArm_1806956327`, `…_RightForeArm_1918345642`, `…_RightHand_1979272496`). They cover the **upper body only** — no spine, pelvis or legs. It is cloth **collision geometry**, not a character binding and not a death-ragdoll definition. **What the names point at (verified 2026-09-16, census of nested resources):** the `TP_WalkerCoat_Cloth.data` container holds a `LiteRagdoll` resource, **`TP_WalkerCoat_Ragdoll`** (3,573 B), beside the `Cloth` and its `SoftBodySettings`, and the cloth references it by ClassID. That ragdoll is a **whole-body set of 23 bone capsules**. The list selects exactly its 13 upper-body capsules, multiplicities included (`Head` ×2, `LeftShoulder` ×4), and leaves out the 10 on legs, hips, spine and holster. GRB ships 88 distinct `LiteRagdoll`s; 19 are garment collider sets like this one, each referenced by `Cloth` resources. *(Corrected 2026-09-16: the 2026-08-14 write-up said "536-char", dropped the `TP_WalkerCoat_` prefix from the first name, and said GRB ships no `LiteRagdoll` — the sweep behind that could not see nested resources.)* See [`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) and the 2026-09-16 (night) research-log entry.
5. ~~**BuildTable side:** the exact property/node a BuildTable uses to reference a cloth~~ — **answered 2026-09-16:** a `SoftBody`-typed Handle beside the mesh's `GraphicObject` Handle (above). The cloth → mesh link runs through the VisualMesh handle (2026-11-29). `ClothEditorDataClothID` is empty in all 156 bodies, so it is no link. Open: whether the runtime checks that handle against the row's mesh.
6. ~~**`Extension` (resource-type) id** for a ClothPackage in the forge entry table~~ — **answered**: the forge resource is typed **`Cloth`** (`3811591354`); `ClothPackage` is nested and has no id. See the hierarchy above and [`reference/resource-type-ids.md`](../reference/resource-type-ids.md).
7. **Empirical validation (UNRESOLVED — confounded by the forge shadow):** every cloth-parameter edit tested in-game — gravity (§4357 *and* the dedicated §4398), wind (§4397), stiffness (§4360), and the per-vertex **`MaxDistance`** paint — showed **no effect on the kilt**, but all of those nulls are **confounded by the forge shadow** (2026-07-03): the cloth is duplicated across `DataPC.forge` and a WorldMap base forge, and only the `DataPC` copy was edited, so none of these is established as live *or* inert. (Also settled: there is **no ATK XML path** for GRB cloth, so "XML-tuned `ClothProperties`" was never the test — edits go through raw-section tools + a compressed `.data` repack.) They are also confounded by the container-header bug and by single-copy gravity edits. The decisive test, STEP 1 (a both-patch-forge override with all four gravity copies changed, rebuilt with the fixed writer), was restaged 2026-11-30 and has not been run — see [`../meta/next-session.md`](../meta/next-session.md).
