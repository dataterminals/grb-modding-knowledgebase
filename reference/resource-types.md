# Reference — Resource types

Typed resources are what live inside `.data` containers (see [`docs/03-data-and-resources.md`](../docs/03-data-and-resources.md)). This is a catalog of the types relevant to GRB, what each is, and how ATK lets you work with it. Compiled from ATK's `README.txt` changelog (which enumerates GRB support explicitly) plus direct observation.

> "GRB-supported" below means ATK's changelog specifically lists GRB/Breakpoint support, or it was observed in GRB data. Anvil shares types across games, so some types exist in GRB data even where ATK's GRB editor support is partial.

## Geometry & rigging

| Type | Description | ATK workflow | GRB |
| --- | --- | --- | --- |
| **Mesh** | 3D geometry; primitives, vertex buffers (pos/normal/tangent/binormal/UVx5/color/weights), index buffer, material refs. | Mesh Viewer; export/import **glTF/GLB** | ✅ all GRB vertex formats |
| **Skeleton** | Bone hierarchy + bind transforms for skinned meshes. | Mesh Viewer; GLB / XML / BuildTable export | ✅ |
| **Cloth** (MotionCloth / `ClothPackage`) | Physics cloth simulation data (capes, coats, straps). **Format reverse-engineered** — see [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md) and [`cloth-section-types.md`](cloth-section-types.md). | ⚠️ **ATK's cloth features are gated off for GRB** (`SoftBody.SupportedGames` excludes GRB): **no** Mesh-Viewer / GLB / XML. ATK round-trips GRB cloth only as **opaque bytes** on repack. Edit at the raw-section level with [`motioncloth.py`](../tools/motioncloth.py) → `clothwrap.py` (writes the `.data` as Ubisoft does: Mermaid SuperFast, the 10 % raw rule) → repack. *(The XML "tune gravity/stiffness/wind" workflow holds for ATK's supported games, not GRB. And note: editing the per-cloth gravity fields showed **no in-game effect**, but that result is **confounded** by the forge shadow, a container-header bug (2026-10-09) and edits that changed 1 of 4 gravity copies (2026-11-30); **unresolved**, STEP 1 staged — see [`docs/11`](../docs/11-cloth-and-physics.md).)* | ⚠️ bytes only |
| **SoftBody** / **MotionSoftBody** | Soft-body physics deformables; `SoftBody` carries `ClothGenerationSettings` (generate cloth from a mesh) — **for ATK's supported games only**. | ⚠️ **not for GRB** — the SoftBody path (Mesh-Viewer / GLB / BuildTable-gen / cloth-generation) is gated off for GRB (`SoftBody.SupportedGames`). In GRB a BuildTable row attaches a cloth through a `SoftBody`-typed Handle, and ATK's `SoftBody` class is the one that reads `Cloth`; no standalone SoftBody resource was found in `DataPC.forge`. | ⚠️ no |
| **LiteRagdoll** | Bone-attached capsule sets: 637 nested resources, 88 distinct, all vanilla; one sits in every cloth container as its colliders. | ATK's reader excludes GRB. | ⚠️ no |
| **SoftBodySettings** | 192 B, in every cloth container beside the `Cloth`. | Bytes only. | ⚠️ bytes only |
| **MeshShape** | Collision mesh with a Havok tagfile bounding tree; see [`havok-meshshape.md`](havok-meshshape.md). | Bytes only. | ⚠️ bytes only |
| **FacialSolverData** | Facial-animation solver data. | supported (1.3.0) | ✅ |
| **HairMesh** | Hair geometry. ATK's class is a `Mesh` subclass (preview re-added in 1.3.1, for Unity and Syndicate). | ⚠️ **not for GRB**: `HairMesh.SupportedGames` is {Unity, Syndicate}. For GRB a double-click hands the file to Windows: no Mesh Viewer, no export. Even in its own games ATK only previews hair (Export and Replace are hidden). | ❌ none in ATK's GRB file list |

> **Verified (ATK 1.3.1 decompile, and checked by reflection on the loaded `AnvilToolkit.dll`, 2026-12-03):**
> - `HairMesh` declares its own `SupportedGames`, {Unity, Syndicate}, which hides `Mesh`'s list (14 games, GRB among them).
> - `FileHandler.ProcessFile` fetches the `SupportedGames` field by name from the resource's class, and reflection returns `HairMesh`'s own list.
> - When the active game isn't in that list, `ProcessFile` calls `HandleSchemaXML` instead of the Mesh Viewer. With no GRB schema (see [`docs/11`](../docs/11-cloth-and-physics.md#the-tooling-gap-why-it-cant-be-used-right-now)), `HandleSchemaXML` passes the file to the Windows shell (`OpenInExplorer.OpenFile`, `ShellExecute`).
> - The Mesh Viewer itself collapses *Export* and *Replace* for a hair mesh (`MeshViewer`'s context menu, `MeshFrame.IsHairMesh`).
>
> **Verified (ATK's own GRB file list, offline):** `E:\Anvil Toolkit\Lists\GhostReconBreakpoint.gfl` (SylDesk's ATK; file dated 2025-10-20) stores one record per resource with its type id. It holds **1,053,342 resources over 1,852 type ids**, the same type count as the 2026-09-16 census of SylG5's install. **None** has `HairMesh`'s id `0x7E6BE629`.
>
> **Inferred:**
> - GRB ships no `HairMesh`. The list is ATK's author's, built from one GRB version, and keeps one record per ID.
> - GRB's hair is drawn by ordinary `Mesh` resources, as the hair mods' LOD0 Mesh-ID swaps imply ([`buildtable-xml.md`](buildtable-xml.md#where-practitioners-disagree-recorded-not-resolved), point 4).

## Textures & materials

| Type | Description | ATK workflow | GRB |
| --- | --- | --- | --- |
| **TextureMap** | One texture image + mip chain. | Texture Viewer; DDS/PNG/TGA/JPG export & replace | ✅ |
| **TextureSet** | Named slot bundle (DiffuseMap, NormalMap, …) → TextureMaps. | XML export/import (names on all slots) | ✅ |
| **Material** | Shader params + texture/TextureSet references. | XML export/import | ✅ |
| **MaterialTemplate** | Reusable material definition. | hashes resolved | ✅ (hashes added) |

## Definitions / data-driven assembly

| Type | Description | ATK workflow | GRB |
| --- | --- | --- | --- |
| **BuildTable** | Node graph assembling an entity/item from parts, meshes, materials, properties — references other resources by ID. | XML export/import; generate from Mesh Viewer | ✅ |
| **EntityBuilder** | Entity assembly definition. | XML export/import | ✅ |
| **EntityGroupBuilder** | Group of entities. | XML export/import | ✅ (Anvil-wide) |
| **LODSelector** | Groups an object's LOD meshes and picks one by distance. GRB's has 8 LOD slots. | ⚠️ **not for GRB**: `LODSelector.SupportedGames` is nine AC games (AC2 to Syndicate). No XML and no viewer: a double-click hands the file to Windows. ATK repacks it as bytes. GRB's layout is this KB's own ([`notes-entities`](../meta/notes-entities.md#lodselector), `grw_entities.py`). | ⚠️ bytes only; 23,462 in ATK's GRB file list |

> **Verified (ATK 1.3.1 decompile, and checked by reflection, 2026-12-03):** `LODSelector.SupportedGames` is AC2, Brotherhood, Revelations, AC3, AC3Remastered, BlackFlag, Rogue, Unity and Syndicate. For any other game its `Read` throws, catches the throw and marks the resource `Failed`; its `Write` does the same but only prints the message. The 2026-09-17 sweep saw exactly that on GRB's: `Failed=True`, every LOD null, and `WriteXml` then failing with a `NullReferenceException` (research log, 2026-09-17). In the GUI, `FileHandler.ProcessFile` sends the gated type to `HandleSchemaXML`, which for GRB passes the file to the Windows shell. Even ungated, ATK's reader models **five** LOD slots and per-game flag tails for the AC games only. GRB's layout has **eight** descriptors and a seven-byte flag run ([`notes-entities`](../meta/notes-entities.md#lodselector), 239 twins).
>
> **Verified in game (research log 2026-10-10 fourth; coverage map row B3):** ATK-repacked forges carrying this KB's own edited and transplanted `LODSelector`s load, and the tent's edited LOD0 drew the new mesh (W3).
>
> **Verified (ATK's GRB file list, offline, 2026-12-03):** 23,462 `LODSelector` records (`0x51DC6B80`), most of them in world-map forges (MaungaNui 9,749, Darkwood 3,693, Golem 2,989) and 6,763 in `DataPC`.

## Localization & UI

| Type | Description | ATK workflow | GRB |
| --- | --- | --- | --- |
| **LocalizationPackage** | Text/strings table. | XML export/import | ✅ (added 1.2.2) |
| UI assets (`UI_…`) | Inventory icons / maps, etc. | as TextureMaps | ✅ (observed) |

## Gameplay database records

Item, tool, and gadget definitions — the records behind the item wheel, class tools and consumables. They live in **`Game Bootstrap Settings`** and **`DBContainer`** inside `DataPC[_patch_01].forge`, and are commonly edited **in a hex editor** rather than through ATK, by re-pointing the 64-bit object references they hold. See [`hex-item-swaps.md`](hex-item-swaps.md).

| Type | Description | Notes |
| --- | --- | --- |
| **DBToolSetting** | Slot / tool setting — the wrapper binding a wheel slot to an item object. | Observed as `DBItemSetting_HealingItemEssence_Bandages.DBToolSetting` in `0_-_Game Bootstrap Settings.data`. |
| **HealingItemEssence** | A healing-item object (bandage, syringe tiers). | Observed in `DBContainer`; e.g. `HealingItemEssence_HealingSyringes` / `…SyringesUpgraded`. Sibling `*Essence` types for other item classes are implied but unenumerated. |
| **GR_WeaponDBEntry** | Weapon item definition. | Appears on disk as an **empty named directory** — see [`mod-anatomy.md`](mod-anatomy.md). |
| `DBContainerEntry_0X…` | The gameplay DB container entry ([`docs/14`](../docs/14-ai-and-npc-behaviour.md)). | The `0X<HEX>` suffix is the entry's own 64-bit ID (`0x104634F921`), and the whole string is the name stored in the forge's own index (verified 2026-12-01; ATK does not add it) — not a name hash. |

> *(observed, not enumerated)* — these come from community tutorials and one live folder listing, not from a dump of `ScimitarClassRegistry`. Their type ids are not yet recorded in [`resource-type-ids.md`](resource-type-ids.md); CRC-32 the type name to derive one.

## Container / streaming sidecars

| Type | Description | Notes |
| --- | --- | --- |
| **GlobalMetaFile** | Forge-wide metadata. | Written as `.MetaFile` (older ATK used `.data` — rename required). |
| **PrefetchingFileInfos** | Streaming/prefetch hints. | Written as `.PrefetchInfo`. GRB support added 1.2.9. Large ones can cause in-game errors if mishandled. |
| **Dependency** | Inter-resource dependency info. | `.dependency`; auto-deleted for games that don't need it; in ATK's ignored-extensions. |

## Audio (peripheral to cosmetic modding)

The install has a `sounddata\` directory and `.tbf`/sound blobs; ATK's GRB audio editing is not a focus of the changelog. Treat audio modding as **not yet characterized** here — see open questions in [`meta/research-log.md`](../meta/research-log.md).

## How to tell what a `.data` contains

1. Unpack the `.data` in ATK — the inner files carry **type-specific extensions** (`.BuildTable`, `.Mesh`, etc.) or resolve to a known type.
2. The **resolved name** hints at the type (`…DiffuseMap…` → TextureMap; `…_LOD0` → Mesh; `Head_…` BuildTable in a `_Template` → BuildTable).
3. When in doubt, the **hash/ID** plus ATK's recognition is authoritative.
