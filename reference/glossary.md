# Reference — Glossary

Short definitions of the terms used throughout this knowledgebase. Cross-references in **bold**.

| Term | Definition |
| --- | --- |
| **Anvil** (AnvilNext) | Ubisoft's in-house engine powering GRB and the Assassin's Creed line. Older codename **Scimitar**. |
| **Scimitar** | The engine's internal codename; the literal magic string `scimitar` at the start of every **forge**. |
| **`.forge`** | Top-level Anvil archive file. A virtual filesystem mapping 64-bit **file IDs** to compressed **data** entries. See [`docs/02-forge-file-format.md`](../docs/02-forge-file-format.md). |
| **`.data`** | One entry inside a forge — itself a container holding one or more **typed resources**. Unpacked as `<N>_-_<Name>.data`, where `<N>` is a positional index, not the ID (see **Leading number**). |
| **File ID** | A stable 64-bit handle identifying a resource — its embedded `ClassID`, mirrored in the forge index (`ForgeEntry.ID`). The *real* identity; override/reference is keyed on it. **Not** the number shown in an unpacked filename (that's a positional index / sort label — see **Leading number**). |
| **ClassID** | The 64-bit ID at the start of every resource payload (after its **FileHeader**). A forge entry is keyed by its first resource's ClassID, and a 64-bit **Handle** inside a record is the ClassID of its target. See [`resource-type-ids.md`](resource-type-ids.md). |
| **FileHeader** | The byte(s) before a resource's payload that neither length field counts — normally one `0x00`. An ATK-unpacked resource file is FileHeader + payload, so its ClassID sits at byte 1. See [`docs/03-data-and-resources.md`](../docs/03-data-and-resources.md). |
| **Leading number** | The `<N>` in an unpacked `<N>_-_<name>.ext`. A **positional index** (`SetIndex*5000+i` for forge entries; a counter inside a `.data`) or a modder label — used only for sort order, **not** the file ID. When two files in one unpack folder share a ClassID, ATK's repack keeps the lowest-numbered one. |
| **Typed resource** | The actual engine asset inside a `.data`: **Mesh**, **TextureMap**, **Material**, **BuildTable**, **Skeleton**, etc. |
| **CRC32 name hash** | Resource types, bone names, BuildTags and material parameters are stored as the CRC-32 of their names. ATK prints an unresolved one as `x<HEX>` (tags) or a bare number (bones). See [`resource-type-ids.md`](resource-type-ids.md). |
| **ATK** / **Anvil Toolkit** | The community .NET/WPF tool that reads/writes forges and resources. The reference implementation of the format (but gated off for GRB cloth and Reflex3). See [`docs/04-anvil-toolkit.md`](../docs/04-anvil-toolkit.md). |
| **Game Explorer** | ATK's file-explorer-style view of a forge as a navigable folder tree. |
| **Mesh Viewer** | ATK's 3D viewer for meshes/skeletons; the glTF import/export workspace. |
| **Texture Viewer** | ATK's texture editor; DDS/PNG/TGA/JPG export and replace. |
| **`Extracted\` (unpack folder)** | ATK's persistent working copy of a forge, inside the install. Every repack rebuilds the forge (or `.data`) from it, so a stale folder puts old files back. Check it with `forge_inspect.py --folder` / `db_patch.py --sync`. See [`docs/07-modding-workflow.md`](../docs/07-modding-workflow.md). |
| **`Backups\` / `_GRBbackups\`** | ATK's one-time copy of a forge or `.data` (it holds the **oldest** state ATK saw, so it is not a restore point on a modded install) / GRB Mod Manager's backups (a pristine copy from before it first wrote the forge, plus rolling copies). Make your own backup. |
| **BuildTable** | A data-driven "recipe" that assembles an entity/item from parts/meshes/materials by referencing other resources by ID. Its parts: **BuildColumn**s declare slots; **BuildRow**s fill them with `DynamicProperty` components; a **BuildTag** is a named tag whose `Tag` = CRC32(name). See [`buildtable-xml.md`](buildtable-xml.md). |
| **Handle** | A typed 64-bit reference to another resource, by its ClassID. In BuildTables a `GraphicObject` Handle names a mesh or LODSelector and a `SoftBody` Handle names a cloth. |
| **LODSelector** | The resource that groups an item's LOD meshes and picks one by distance. BuildTables and cloths point at it. |
| **EntityBuilder** | The typed resource that assembles an entity. A character's skeleton records sit beside it in its container, not inside it. |
| **`TEAMMATE_Template`** | The `DataPC_patch_01` container of character-customization BuildTables (it drives the player too). Repack it before its forge. See [`mod-anatomy.md`](mod-anatomy.md). |
| **TextureMap** | A single texture (with mips). | 
| **TextureSet** | Named bundle mapping material slots (DiffuseMap, NormalMap…) to TextureMaps. |
| **Material** | Shader parameters + texture references. |
| **Skeleton** | Bone hierarchy for skinned meshes. In GRB it also carries an inline **Reflex3** constraint blob. |
| **Reflex3** | GRB's per-bone physics: constraints in every skeleton that swing hair, straps and slings. Not tied to one mesh's vertices — route B of the project goal. See [`skeleton-reflex3-physics.md`](skeleton-reflex3-physics.md). |
| **LiteRagdoll** | Sets of bone-attached capsules: 637 nested resources, 88 distinct, all vanilla; one sits in every cloth container as the cloth's colliders. |
| **Joint4 / stride** | GRB garments skin with four bone influences per vertex (`Joint4` in the vertex format; an 8-influence `Joint8` exists on some meshes). Stride = bytes per vertex, 36 or 48 on the garments read. See [`docs/10-meshes-and-skeletons.md`](../docs/10-meshes-and-skeletons.md). |
| **LOD** (Level of Detail) | A mesh detail tier. `LOD0` = highest/closest; worn gear usually runs to `LOD4` (some items stop at `LOD3`). |
| **Mip / Mipmap** | A precomputed half-resolution texture level. `Mip0` = full res. |
| **MotionCloth / `Cloth`** | GRB garment cloth. A `Cloth` resource holds one `ClothPackage` per LOD; each is a list of `MotionBody`s, each a run of typed sections. ATK can't edit it for GRB. See [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md). |
| **§NNNN** | A MotionCloth section type ID (e.g. §4357 `ClothProperties`, §4398 `ClothPropertiesGravity`). See [`cloth-section-types.md`](cloth-section-types.md). A 1–2 digit §N is a section of a page. |
| **Cage (sim mesh) vs render mesh** | The small simulated point mesh stored inside a cloth vs the separate, larger, skinned garment mesh you see. |
| **Mapping (wrap) / rebind** | The per-render-vertex table that rebuilds the render mesh from the cage: decoded 2026-09-18 (`clothmap.py`), encoded 2026-11-29 (`clothbind.py`). A *rebind* writes it for a new mesh — the project goal ([`meta/project-goal.md`](../meta/project-goal.md)). |
| **Donor** | The vanilla resource an edit or new item is cloned from. |
| **Repack** | Writing an unpacked working folder back into a `.forge` (or `.data`). ATK writes the forge in place over the live one, and packs only top-level files with whitelisted extensions. |
| **Patch forge** | A `Data<base>_patch_<N>.forge`. GRB.exe finds it by wildcard and ranks it above its base; a higher N outranks a lower one (read from the exe, 2026-10-04; `_patch_02+` untested in game). Ubisoft ships only `_patch_01`, and mods are usually repacked into those. ⚠️ *For **shadowed** IDs (same ID in two base forges — most cloths, see **Forge shadow**) Ubisoft patches both families; whether one is enough is untested.* See [`docs/06-game-load-and-reassembly.md`](../docs/06-game-load-and-reassembly.md). |
| **Base forge** | The original `DataPC_<name>.forge` shipped with the game (no `_patch` suffix). |
| **Forge family** | A base forge plus its `_patch_NN` forges, e.g. `DataPC` + `DataPC_patch_01`. |
| **Forge shadow** | The same 64-bit ID present in **two base forges** (e.g. a cloth in both `DataPC.forge` and `DataPC_TGT_WorldMap_Bootstrap_Split.forge`). Which base copy the runtime resolves is **unresolved**. Ubisoft overrides a shadowed cloth in both families, and each family's copy keeps its own bytes (the kilt's two base copies differ in 2 header bytes; 2026-11-30). The July "single-patch override hangs" result is suspect (container-header bug, 2026-10-09). Affects 44 of 56 cloths (found 2026-07-03). |
| **The three forges** | The trio most cosmetic mods touch: `DataPC_patch_01` (items/`WI_`, and the gameplay database), `DataPC_extra_patch_01` (gunsmith `WG_` models and UI; not "gameplay", verified 2026-12-01), `DataPC_Resources_patch_01` (meshes/textures). |
| **`WI_` / `WG_`** | Field-reported roles: `WI_` = the **in-world** weapon (`DataPC_patch_01` or base `DataPC`), `WG_` = the **gunsmith** (menu) model (`DataPC_extra_patch_01`). Swapping only WG leaves the world model wrong. The letter expansions are still inferred. See [`weapon-attachments.md`](weapon-attachments.md). |
| **`TP_` / `FTP_`** | Inferred prefixes: **T**hird-**P**erson model / its female counterpart (seen on heads, hair, pants, holsters and cloth). |
| **`HDG`** | Inferred: **H**an**d**gun weapon class (e.g. the P12 pistol). |
| **`77777`** | A modder **filename label** (not a file ID) put on new, non-replacement resources during authoring; the real IDs are the files' distinct embedded ClassIDs. See [`docs/08-naming-conventions.md`](../docs/08-naming-conventions.md). |
| **Oodle** | The compression codec of GRB's `.data` container blocks (`oo2core_7_win64.dll`): Mermaid at level 1 (SuperFast), 32 KB blocks, a block stored raw unless compression saves ≥ 10 % (2026-11-30). The prefetch table uses LZO1X instead. |
| **Swizzle / Unswizzle** | Console GPU texture byte reordering. Off for PC GRB (`UnswizzleTextures = False`). |
| **GlobalMetaFile** | Forge-wide metadata sidecar (`.MetaFile`, forge entry ID 16): build tag, GUID, kind byte. |
| **PrefetchingFileInfos** | Streaming/prefetch sidecar (`.PrefetchInfo`, forge entry ID **145** — "table 145"): one record per entry listing the IDs it needs prefetched. ATK 1.3.1 repacks the table it unpacked, so new entries get no record; a world-cell override crashed without one (2026-10-10). See `tools/prefetch_inspect.py` / `prefetch_write.py`. |
| **DBContainer** (`DBContainerEntry_0X104634F921`) | The gameplay/AI database: one forge entry holding 61,426 records in base, 61,462 in the post-2026-10-08-update patch. The patch copy is a full copy, not a delta. See [`docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md). |
| **Game Bootstrap Settings** | Forge entry 0x800 in `DataPC_patch_01`: a large container of bootstrap settings that also names the start world. |
| **Ghost Room** | `DataPC_GRN_GhostRoom.forge`: a small world (a World, a Season and four cells) read at boot with the main menu. The menus are not drawn from its cells. |
| **MeshShape** | A collision mesh resource; its bounding tree is a Havok tagfile. See [`havok-meshshape.md`](havok-meshshape.md). |
| **GRB Mod Manager / `.grbmod`** | A community installer and its package format: whole new entries plus JSON merge operations, which version 1.15.x applies and repacks by itself. See [`grbmod-package-format.md`](grbmod-package-format.md). |
| **GRW / Wildlands** | Ghost Recon Wildlands: same engine and forge format (LZO instead of Oodle containers), one shared ID space with GRB; the source of the Bolivia port. |
| **`.tbf` / `.wmap` / `.wmp2`** | Non-forge GRB data blobs (terrain / world map) sitting beside the forges. |
| **SylDesk / SylG5** | The maintainer's two machines. SylG5 keeps GRB, ATK and the repo on `D:` (a modded, pre-update install when last read). SylDesk has the repo and GRB on `H:`, ATK on `E:`, Blender on `G:`, staging in `D:\GRB_Backups\`; its patch forges were reset by the 2026-10-08 game update. Results are per machine. |
| **Lane** | A research track in [`meta/next-session.md`](../meta/next-session.md): 1 tutorials, 2A cloth rebind, 2B Reflex3, 3 crowdfunds, 4 AI database, 5 runtime, 6 Bolivia port. |
| **STEP 1 / E1** | Lane 2A's staged, not-yet-run in-game tests: the kilt's gravity reversed / the kilt's mapping re-encoded by `clothbind.py`. |
| **Tier 1 Imports** | The primary active GRB modding community. |
