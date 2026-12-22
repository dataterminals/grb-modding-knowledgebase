# Research log

The provenance and verification ledger for this knowledgebase. **This is the most important file for anyone (human or AI) continuing the work**: it records what was actually observed vs. inferred, the environment it came from, and the open questions worth chasing next. Append, don't rewrite history.

---

## Entry — 2026-06-30 — Initial establishment

### Environment snapshot
- **Machine:** Windows 11 Pro researcher workstation (user `<user>`, GitHub `dataterminals`).
- **Game:** GRB install at `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` (Steam). Forges patched to current as of this date (`DataPC_Resources_patch_01.forge` dated 2026-01-15).
- **ATK:** `AnvilToolkit_Release_v1.3.1` from `C:\Users\user\Downloads\AnvilToolkit_Release_v1.3.1-16-1-3-1-1753733025.zip` (only copy on machine; not installed/extracted elsewhere). Extracted to a scratchpad for inspection.
- **Mod corpus:** `…\Ghost Recon Breakpoint\Extracted\GRBMods\` — 150+ community mod working folders.
- **Tooling:** `gh` 2.89.0 (authed `dataterminals`, `repo` scope), git 2.53.0. Repo created at `H:\Github Repositories\grb-modding-knowledgebase`.

### How this knowledge was gathered (methodology)
1. Directory listings of the GRB install and `Extracted\` tree (sizes, names, structure).
2. Read ATK's bundled `README.txt` (full changelog 1.0.0 → 1.3.1) — primary source for capabilities and GRB-specific behaviors.
3. Read ATK's `AnvilToolkit.dll.config` (default settings) and `Libs/` listing (dependency/codec stack).
4. Hex-dumped real files: `DataPC_patch_01.forge` header; a `.BuildTable` resource.
5. Inspected representative mod folders: `Sheva_resources`, `Sheva_buildtables`, `USP Tactical + Burris FF3`.

### VERIFIED facts (directly observed this session)
- Forge magic string = ASCII **`scimitar`** at offset 0; version field = **27** (`0x1B`), little-endian, 64-bit offsets.
- Forges come in **base + `_patch_01` pairs** across the whole install (verified file list + sizes — see [`reference/forge-inventory.md`](../reference/forge-inventory.md)).
- Unpacked forge entries are named **`<decimalFileID>_-_<Name>.data`**.
- A **`.data` is a nested container**: observed `23_-_TEAMMATE_Template.data\295_-_Head_Hisp_Kunal.BuildTable`.
- **BuildTable** is a binary object graph with recurring 8-byte (64-bit) file references.
- The **three-forge mod structure** is real: `USP Tactical + Burris FF3` ships `DataPC_patch_01` (WI defs), `DataPC_extra_patch_01` (WG defs), `DataPC_Resources_patch_01` (meshes + UI), with exact IDs/sizes recorded in the [case study](../examples/case-study-usp-tactical.md).
- **`77777`** is used as a shared placeholder file ID for all new mesh resources in that mod.
- **LOD0–3** (mesh) and **Mip0–N** (texture) suffixes; hair **`For…` headgear variants** each with full LOD sets; face sub-meshes (`eyebrow`/`eyeShadow`/`eyelashes`); weapon component split (`Receiver`/`Barrel`/`Magazine`/`Muzzle`).
- ATK capabilities & GRB support (from its own README): glTF/GLB mesh import-export, DDS texture replace, XML export/import for BuildTables/EntityBuilder/Materials/TextureSet/LocalizationPackage/PrefetchingFileInfos, Oodle + LZMA/LZ4/Zstd/LZO codecs, DirectXTex DDS, HelixToolkit 3D viewer, LibGit2Sharp.
- ATK is **GUI-driven** (.NET 9 / WPF); `EnableCommands` is an experimental, off-by-default console feature, **not** a public CLI/automation API.
- GRB data files historically serialized **uncompressed**; compression later became a toggle (`EnableCompression` ships `True`).
- PC GRB textures are **not swizzled** (`UnswizzleTextures = False`).
- `oo2core_7_win64.dll` + `compressed_oodle_compression_state.bin` present in install → **Oodle** is the resource codec.

### INFERRED / hypothesized (reasonable, NOT yet confirmed)
- Prefix expansions: `TP_`=Third-Person, `FTP_`=Face/Female-Third-Person, `WG_`=Weapon-Gameplay, `WI_`=Weapon-Item, `UI_`=User-Interface, `HDG`=Handgun, `ENV-`=Environment. *(Patterns verified; the letter expansions are educated guesses.)*
- Game load model: forges mount into a **single ID-keyed index**; **patches override base by ID**. Strongly implied by the mod mechanism, but the **exact priority rule** is unconfirmed.
- Base GRB resource entries are **Oodle-compressed** (indirect evidence only).
- `WG_` = world model vs `WI_` = inventory/preview model (consistent with the USP mod, not proven general).

### OPEN QUESTIONS (highest-value first)
1. **Forge index/priority rule** — when a file ID exists in multiple mounted forges, what determines the winner? (Filename order? a manifest? newest mount?) This governs mod load order and conflict resolution. *(Best path: read ATK's forge mount/reader code, or test empirically with two patches.)*
2. **Full forge binary layout** past offset `0x0D` — table offsets, counts, index-record field layout, per-entry compression descriptor. *(Best path: ATK's `AnvilToolkit.dll` forge reader; or QuickBMS/community Anvil forge specs.)*
3. **The `77777` resolution mechanism** — how duplicate placeholder IDs become real references at repack/load. Does ATK reassign? Does the BuildTable resolve by name? Does the game tolerate dupes in patch context?
4. **Combining mods** — the correct procedure to merge multiple mods that each write `DataPC_Resources_patch_01.forge` (entry-level merge; conflict detection on shared IDs). Is there a community tool/mod manager?
5. **New content vs. replacement** — exact steps + ID minting (Hash Converter) to add a genuinely new item rather than hijack an existing slot.
6. **GlobalMetaFile / PrefetchingFileInfos** — schemas, and whether a mod must update them for new content (vs. pure replacement).
7. **LOD fallback** — does the engine fall back to base LODs when a patch supplies only `LOD0` (as the USP mod does)? Visible at distance?
8. **Patch chain** — does GRB support `_patch_02+`, and how does numbering affect priority?
9. **Audio modding** — `sounddata\`, `.tbf` sound blobs: completely uncharacterized here.
10. **World-map `_Split` / `Bootstrap` forges** — role in streaming; are they ever mod targets?

### Suggested next steps for a future session
- Decompile / inspect `AnvilToolkit.dll` (it's .NET — ILSpy/dnSpy/`monodis`) to extract the **exact forge + mesh + texture binary schemas** and the mount/priority logic. This single step would convert most "inferred" items to "verified."
- Add a worked **texture-only** case study and a **BuildTable-only** case study to complement the USP weapon one.
- Capture screenshots / a walkthrough of an actual ATK session (Game Explorer, Mesh Viewer, Texture Viewer) into `assets/`.
- Confirm prefix expansions with the Tier 1 Imports community and update [`docs/08-naming-conventions.md`](../docs/08-naming-conventions.md).

---

## Entry — 2026-06-30 — Decompiled ATK; forge format verified; `.cloth` cracked; Sami's feedback

### What I did
- Decompiled `AnvilToolkit.dll` v1.3.1 with **`ilspycmd`** (`ilspycmd -p -o <dir> AnvilToolkit.dll`; .NET 8 SDK, ilspycmd already installed at `C:\Users\user\.dotnet\tools`). 1119 classes; full project source dumped to scratchpad.
- Read the forge container code (`ForgeFile`, `ForgeEntry`, `DataFile`) and the entire `MotionCloth` namespace.
- Incorporated community feedback from **SamiPuma (Tier 1 Imports)** relayed via the user, plus the maintainer's own notes on its reception.

### VERIFIED (new — promoted from inferred)
- **Forge header (v27) layout** confirmed from `ForgeFile.Serialize27/Deserialize27`: `scimitar\0`, uint32 version (GRB=27; Origins/Odyssey=28; Mirage/Valhalla=29; Ezio/AC1=25), int64 HeaderSize=1050, constants, EntriesCount, FileSetCount, FirstFileSetOffset=1094. Entries split into **FileSets of ≤5000**. Details in [`docs/02-forge-file-format.md`](../docs/02-forge-file-format.md).
- **`ForgeEntry` record:** `{Offset int64, ID uint64, LengthOnDisk int32}` (192-byte record, 188 for old games) + a metadata table (`UMACHash`, `EngineVersion`, **`Extension`=resource-type id**, `Parent`, `TimeStamp`, `Name` padded to 127, `MetaFileKey`, `IsHidden`). **An entry is identified by ID alone — nothing binds it to a forge.** This settles the "split" question below.
- **GRB cloth = MotionCloth.** `ClothPackage` (int count + length-prefixed `MotionBody` blobs) → `MotionBody` (sections to end-of-stream) → **TLV sections**: `uint16 TypeID` + `uint16 0xECD7(60631)` + `int32 sizeInclHeader` + payload. Unknown sections preserved verbatim. Full section map: [`reference/cloth-section-types.md`](../reference/cloth-section-types.md); format: [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md).
- **Cloth tunables** (`ClothProperties`, section 4357): Gravity (def 0,0,−10), Damping (0.05), Friction (0.01), MaxSpeed (1000), tearing, stiffness, wind, clustering, strips-untwisting, etc., all round-tripping to **XML**. Fields **truncate per game** (Unity/Syndicate write fewer). `ClothDefinition` (4356) = feature-flag bank that must agree with present sections.

### Questions ANSWERED
- ✅ Forge header & entry binary layout (was open Q2 / doc-02 Qs 1–2).
- ✅ "Is the three-forge split required?" — **No.** Convention, not requirement; the engine merges mounted forges by ID. (Sami was right.) Docs [`05`](../docs/05-three-forge-model.md) and [`06`](../docs/06-game-load-and-reassembly.md) updated.
- ✅ `.cloth` overall structure and tunable parameters (was the user's headline goal).

### Questions OPENED / still open
- Cloth **mesh/skeleton binding** (`ClothPropertiesMeshMappings` 4395 + `ClothEditorDataClothID` 4658) — how a cloth body attaches to a garment + bones. **Top cloth priority next.**
- Reliable **new-cloth authoring** path (SoftBody `ClothGenerationSettings` vs. transplanting an existing cloth).
- The **`Extension` (resource-type id) → type** table, incl. which id = ClothPackage. (`DataFile` + a file-type registry is the next read.)
- Per-`.data` **compression descriptor** layout (read `DataFile`).
- Still open from before: exact forge **mount priority** rule; whether a *new* (non-`DataPC*`) forge filename auto-mounts; patch chain beyond `_patch_01`.
- Empirically validate XML-tuned `ClothProperties` in-game.

### Reception (community)
Repo was shared in Tier 1 Imports. The maintainer, posting there, highlighted the USP "perfect mod" case study and the "three-forge model"; SamiPuma flagged the split-not-required nuance (now incorporated) and asked specifically about `.cloth` files — which became this session's focus.

---

## Entry — 2026-06-30 — Cloth binding: why a `.cloth` "refuses to take on" a new mesh

### Prompt
SamiPuma: *"we can reference [a `.cloth`] in buildtables, but it refuses to take on."* Test case: **Walker's coat** — new weight-painted mesh + vanilla cloth reference, no simulation.

### What I did
Located the real Walker coat resources on disk and read the cloth binding classes (`ClothAdditionalVerticesBarycentricCoordinatesData`, `ClothUserData`, `ClothPropertiesMeshMappings`, `ClothEditorDataClothID`), `Mesh.cs`, and `SoftBody.ClothGenerationSettings`.

### VERIFIED (new)
- **Walker coat = 3 coupled resources in `DataPC.forge`** (cloth lives in DataPC, *not* Resources): `34223 TP_Tacvest_Walker_Coat` (~0.5 KB def), `34224 TP_WalkerCoat_Cloth` (MotionCloth, **72** sections), `35720 Cloth_WalkerCoat` (MotionCloth, **102** sections). Confirmed by counting 0xECD7 section magics in the raw `.data`.
- **Cloth is welded to a specific mesh's vertices**: `ClothAdditionalVerticesBarycentricCoordinatesData` (4565) maps render verts→sim triangles by barycentric coords baked for the vanilla mesh; plus `ClothUserData.UserVerticesCount`, vertex positions, constraints, per-vertex data — all index-addressed to the vanilla topology.
- **`Mesh.IsGeneratedFromCloth`** flag exists — render mesh and cloth sim mesh are produced together.
- **Cloth "weight" = `VertexMaxDistance`** (0=pinned, higher=free), exported by ATK into **GLB vertex color `Color1`**. It is *not* a skin weight.
- **ATK cloth generation is NOT wired for GRB:** `SoftBody.ClothGenerationSettings`'s host `SoftBody.SupportedGames` = AC2…Syndicate only. So ATK can read/export/edit/repack GRB cloth but **cannot regenerate** sim+mapping for new geometry. This is why GRB cloth "can't be used right now."

### Answer for Sami (the why + the what-works)
The BuildTable reference only *names* the cloth; the binding lives inside the cloth, baked to the vanilla coat's vertices. A new mesh has different vertices → mapping invalid → cloth dropped. Achievable today: (1) **tune** vanilla cloth via XML, (2) **reshape vanilla mesh keeping vertex count/order**, (3) **repaint `MaxDistance` (Color1)**. Brand-new topology needs a regeneration/remap step ATK lacks for GRB. Written up in [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md) → "The binding problem".

### New top open question
Build/define the **render↔sim remap** (recompute barycentric 4565 + per-vertex data for a new mesh) — this is the single highest-value cloth task; it would unblock new-garment cloth on GRB.

---

## Entry — 2026-06-30 — Diffed the two Walker cloth resources

### What I did
Wrote an approximate MotionCloth parser ([`tools/cloth_inspect.py`](../tools/cloth_inspect.py)) and diffed `34224 TP_WalkerCoat_Cloth` vs `35720 Cloth_WalkerCoat` by decoding body names + a section-type histogram from the raw uncompressed `.data`.

### VERIFIED (new)
- **The two cloths are different-purpose, not redundant.** Body names decode cleanly:
  - `34224 TP_WalkerCoat_Cloth` → 1 body `Sim_TP_Tacvest_Walker_Coat_LOD1` = **gameplay/wearable** coat cloth. Carries full constraint buffers (ClothConstraints/Sizes, StretchingConstraints, MeshConstraintsSizes, Presets) + a **ragdoll bone-collider list** (`Ragdoll_Head…;LeftArm…Fore…Hand…Shoulder…Neck…Right…`).
  - `35720 Cloth_WalkerCoat` → 2 bodies `Sim_TPri_CIN__LOD0` + `Sim_TPri_CIN_Walker_Coat_LOD1` = **cinematic** (CIN) cloth; adds ClothPropWind×4, ClothEngineLoop, BodyTransform/Color, ClothAABox; ships LOD0+LOD1.
- **Cloth body name = `Sim_<TargetMeshName>_LOD<n>`** — the human-readable trace of the per-mesh-per-LOD binding. So modding the wearable coat means targeting `TP_WalkerCoat_Cloth`, not the cinematic one.
- **MotionCloth section header nuance:** header is small (type u16 + magic 0xECD7 + a size field); buffer sections (constraints, vertex data) are sized from **earlier counter sections** (per `MotionSectionFactory`), not a self-contained length — so a naive size-field or magic-scan walk is only approximate. Exact parsing needs the counter→buffer dependency logic.

### New open questions
- Build a **fully accurate MotionCloth parser** (counter→buffer sizing) for exact `ClothProperties` value diffs.
- Decode the **ragdoll bone-collider list** structure in the wearable cloth's editor data.

### Deliverables
`tools/cloth_inspect.py` (approximate inspector/differ, with documented limits); `docs/11` → "Diffing the two Walker cloths".

---

## Entry — 2026-06-30 — Closed two format gaps: `.data` compression descriptor + resource-type-id table

### What I did
Re-decompiled `AnvilToolkit.dll` v1.3.1 (`ilspycmd`, .NET 8) on a **new machine** (game now at `D:\SteamLibrary\...`, was `H:\`). Read `DataFile`, `CompressedFileData`, `DataBlock`, `CompressionInfo`, `Manager`, `HashedData`, `CRC32`, `ScimitarClassRegistry`, and the `Cloth`/`SoftBody`/`MotionSoftBody` classes. **Then verified empirically** by writing a from-scratch `.data` parser and Oodle-decompressing real files with the game's `oo2core_7_win64.dll` via ctypes.

### VERIFIED (new — resolves doc-02 open Qs 3 & 4)
- **Per-`.data` compression descriptor.** A `.data` payload = two `CompressedFileData` blocks (metadata/index, then file payloads). Each block: `uint64 Magic=1154322941026740787`, 7-byte `CompressionInfo` (int16 ver, byte algo, uint16, uint16), `int32 blockCount`, `blockCount×(int32 uncomp,int32 comp)` block-info, then blocks of `[uint32 adler32][comp bytes]`; block stored raw iff uncomp==comp. **GRB = Version 3, Algorithm 3, 32 768-byte blocks.** `Manager.GetCompressionAlgorithm` for GRB: 0=LZO1X,1=LZO1X999,2=LZO2A,**3=Oodle Mermaid SuperFast (default)**,4=Oodle Mermaid Optimal3. → confirms & refines the old "Oodle" inference (it's Oodle **Mermaid**, at the `.data` layer, 32 KB chunks, per-block adler32). Verified against `1687_-_TP_Top_Bodark_Trench_Cloth.data`. Doc: [`02`](../docs/02-forge-file-format.md).
- **Resource-type id = `CRC32(typeName)`** (standard zlib CRC-32, ASCII). Verified: `CRC32("BuildTable")=585940579`, `CRC32("Mesh")=1096652136` match ids embedded in real resources. Authoritative id→class map = `ScimitarClassRegistry` (dumped). Name resolution = `HashedData.GetHashedString` (embedded `hashes.hl` CRC-32 list + `AnvilExtensions` fallback). Typed-resource on-disk layout: `[FileHeader][uint64 ClassID][uint32 Extension=TypeId][…]`. New table: [`reference/resource-type-ids.md`](../reference/resource-type-ids.md).
- **GRB garment cloth is typed `Cloth`** (id `3811591354`), **not** `ClothPackage`. Full hierarchy: `Cloth → MotionClothState (1629082830) → MotionClothLOD (693470191) → ClothPackage (nested, no id) → MotionBody → MotionSection`. `SoftBody` (1263847064) / `MotionSoftBody` (2559966986) are sibling non-garment physics types. Verified: `TP_Top_Bodark_Trench_Cloth` embedded `Extension=3811591354`. Docs [`11`](../docs/11-cloth-and-physics.md) corrected (it previously called the top-level a "ClothPackage").

### Questions ANSWERED
- ✅ doc-02 Q3 (per-`.data` compression descriptor) and Q4 (`Extension` id→type table, incl. "which id = cloth").
- ✅ doc-11 Q6 (ClothPackage's `Extension` id) — reframed: the resource is `Cloth`; ClothPackage is nested.

### Deliverables
- `reference/resource-type-ids.md` (CRC-32 mechanism, on-disk layout, curated id table incl. full cloth/physics family).
- `tools/data_inspect.py` — lists typed resources + resolved types inside any GRB `.data`, Oodle-decompressing via the game DLL (auto-located). Tested on cloth/texture/mesh.
- Doc updates: [`02`](../docs/02-forge-file-format.md), [`03`](../docs/03-data-and-resources.md), [`11`](../docs/11-cloth-and-physics.md).

### Still open
- Per-`.data` **GlobalMetaFile**/**PrefetchingFileInfos** schemas (doc-02 Q5).
- Forge **mount/priority** rule; note observed: the same decimal entry id (e.g. `34224`) appears in *different* forges for unrelated resources, so ids are **not globally unique across all forges** — refine the load/override model in [`06`](../docs/06-game-load-and-reassembly.md) accordingly. **⚠️ RETRACTED — see the 2026-06-30 "leading number is not the file ID" entry below: `34224` was a positional *index*, not a file ID, so this observation is invalid.**
- Cloth **render↔sim remap** (the highest-value cloth task) — unchanged.

---

## Entry — 2026-06-30 — The leading number is NOT the file ID (corrects a foundational error + answers the `77777` question)

### What I did
While investigating "forge mount/priority + ID uniqueness," I compared entry names across the unpacked forges and noticed `DataPC_Resources.forge` was numbered `0..123568` with **zero gaps** — a dead giveaway for a positional index, not sparse 64-bit IDs. Read `FileSet.cs` / `DataFile.cs` / `ForgeFile.cs` / `DataFile.CreateForgeEntry`, then verified against real files with `tools/data_inspect.py` (Oodle).

### VERIFIED (new — and it CORRECTS earlier docs)
- **The leading number in `<N>_-_<name>.ext` is a positional index / sort label, NOT the file ID.** Forge unpack writes `SetIndex*5000 + i` (`FileSet.cs`); `.data` unpack writes a counter `k` (`DataFile.cs`); mod folders use a modder label. It's used only to **sort** on repack (`ForgeFile` `OrderBy(GetUntilOrEmptyInt("_-_"))`).
- **The real 64-bit file ID is each resource's embedded `ClassID`** (right after the file header), mirrored in the forge index as `ForgeEntry.ID`. On repack ATK reads it from the bytes (`CreateForgeEntry → ReadClassID`), ignoring the filename number. Verified: `3476_-_TP_Tacvest_Walker_Coat_LOD1.data` → embedded ClassID `1707208440119` (≠ 3476); `100000_-_UI_Emblem_Placeholder_Map.data` → `1822825930679`.
- **`77777` is a filename label, not a shared ID (answers a long-standing open question).** Two real `77777_-_…_LVAW_40R_LOD0.data` files have *different* embedded ClassIDs (`77444146123331`, `183219380011`). So there is no "77777 → real ID" reassignment mechanism: modders label new files `77777`; ATK uses the embedded ClassID at repack.

### Questions ANSWERED
- ✅ "How does `77777` resolve to real IDs at repack/load?" — it doesn't need to; IDs come from the embedded `ClassID`. (Was open in doc-08 / USP case study.)

### RETRACTED
- ❌ The prior entry's note that "the same decimal entry id (`34224`) appears in different forges ⇒ ids not globally unique." That compared **positional indices**, not IDs. The claim is withdrawn. **True ID uniqueness/override across forges is still unmeasured** — it must be studied via embedded ClassIDs (or forge-index `ForgeEntry.ID`), not filenames.

### Docs corrected
[`02`](../docs/02-forge-file-format.md), [`03`](../docs/03-data-and-resources.md), [`08`](../docs/08-naming-conventions.md) (leading-number + `77777` sections), [`reference/glossary.md`](../reference/glossary.md), [`examples/case-study-usp-tactical.md`](../examples/case-study-usp-tactical.md). Also fixed a `tools/data_inspect.py` console-encoding crash on resources whose names contain non-cp1252 bytes.

### Still open
- The **mount/priority** rule and real cross-forge **ID uniqueness/override** — now correctly framed around embedded `ClassID` / `ForgeEntry.ID`, needing a forge-index or ClassID scan to measure.

---

## Entry — 2026-06-30 — Forge ID study: real IDs are globally unique; patches override by ID

### What I did
Built a forge-**index** parser (reads `ForgeEntry.ID`/`Extension`/`Name` for every entry without decompressing payloads — layout from `ForgeFile.Deserialize27` + `FileSet` + `ForgeEntry`) and ran a cross-forge ID study on the real install. Packaged it as the **Forge Inspector** tool.

### VERIFIED (new)
- **IDs are unique within every forge** (0 duplicates): `DataPC.forge` 48 707, `DataPC_Resources.forge` 123 571, all patches — no dup IDs.
- **Real IDs don't collide across forge families.** Cross-family overlap is only the reserved sidecar IDs **16** (`GlobalMetaFile`) and **145** (`PrefetchingFileInfos`): `Resources ∩ DataPC = 2`, `Resources ∩ extra = 2`, etc. The rare extra match carries the *same ID and name* (same logical resource shipped in two forges). **No "same ID, different resource" across families** → a 64-bit ID identifies one resource game-wide.
- **Patches override their base by ID.** Base∩patch shared IDs: `DataPC` 2321, `Resources` 1961, `extra` 268 — mostly matching names (same resource updated). The name-differ cases are Ubisoft **repurposing an ID for new content** (`WI_DMR_MK14_Stock_Collapsed_LOD0`→`WI_DMR_JAEM1A_Stock_LOD0`; `MSR`→`JAE700` sniper parts) or typo-fix renames (`TP_FaceHair…`→`TP_FacialHair…`). Confirms the replacement-mod mechanism from real data.

### Questions ANSWERED / advanced
- ✅ Cross-forge **ID uniqueness** — real IDs are effectively globally unique (definitively kills the retracted "34224 collision" note, which was a positional index).
- ◑ **Override rule** — confirmed keyed on the real 64-bit ID; a patch overrides its base. **Still open:** priority *order* when the same ID sits in two *peer* forges (two mods, or mod vs. official patch) — a game-runtime mount-order question needing an in-game A/B test. Also still open: whether a novel (non-`DataPC*`) forge filename auto-mounts.

### Deliverables
- `tools/forge_inspect.py` (+ GUI, 2 launchers, `build-forge-inspector.yml`) — **Forge Inspector**: summarize a forge's types by real ID, or **diff two forges by ID to find mod conflicts/overrides**. Index-only, so fast on the 23 GB forge; no Oodle needed.
- Doc: [`06`](../docs/06-game-load-and-reassembly.md) "Verified: real IDs are globally unique, and patches override by ID".

---

## Entry — 2026-07-01 — Cloth render↔sim remap: characterized the binding, found ATK already has the algorithm

### What I did
Read the MotionCloth binding classes + `MotionSectionFactory` (exact section sizing) and the `Cloth` generation path. Extracted and scanned **all 56 `Cloth`-typed resources in `DataPC.forge`** directly (forge index → offset/len → Oodle-decompress → section scan) to characterize the binding across the real cloth population.

### VERIFIED (new)
- **Two render↔sim binding schemes.** Most GRB garment cloths are **direct** (no `ClothAdditionalVertices*` 4561–4565; sim verts == render verts). A subset use the **barycentric** scheme (4561–4565): a low-res sim mesh drives extra render vertices via per-vertex *triangle + barycentric*. `TP_WalkerCoat_Cloth` (wearable) is barycentric (170 sim / 288 tri); `IanBlake_TrenchCoat_Cloth` is direct (186/305). List includes `Cloth_HunterCoat`, `Tsec_Madera_Coat_Cloth`, `Cloth_Hunter_Hood`.
- **Exact binding layout + sizing** (from `MotionSectionFactory`): sim mesh = `ClothUserData.UserVerticesCount`(4354) + `ClothVerticesCurrentPosition`(4363, `Vector4[(V+15)&~15]`) + `ClothMeshIndexBufferSize`(4370)/`ClothMeshIndexBuffer`(4371). Barycentric binding sized off `ClothAdditionalVerticesCounters`(4561 = `{BufferSize N, SIMDSize}`): 4562 `byte[N]`, 4563 `ushort[N]` (index into sim index buffer), 4564 `SIMDF8` dequant params, 4565 `ushort[SIMDSize]` weights.
- **ATK already contains the remap algorithm** — `Cloth.FromMeshSet` → `GenerateVisualMapping` → `FindNearestTriangleWithIndices` + `computeTriBarycentricCoords` (per render vertex: nearest sim triangle + barycentric coords). It is **GRB-gated** (`SoftBody.SupportedGames` = AC2…Syndicate, checked in `FileHandler`) and emits the `SoftBodyVertexMapping` form, whereas GRB writes the packed `ClothAdditionalVertices*` sections. Two gaps: the gate, and a mapping→packed-section encoder.

### Design produced
The remap recipe (keep vanilla sim mesh; for each new render vertex compute nearest-triangle + barycentric with ATK's math; re-encode 4561–4565) is written up in [`docs/11`](../docs/11-cloth-and-physics.md) → "The render↔sim remap". The geometry is solved; remaining is an accurate section writer + encoder + **in-game validation**.

### Questions answered / advanced
- ◑ Q1 render↔sim remap — **characterized** (algorithm known = ATK's; encoding target known; two schemes identified). Build (accurate writer + encoder + in-game test) pending.
- ◑ Q3 accurate MotionCloth parser — sizing rules transcribed from `MotionSectionFactory` ([`reference/cloth-section-types.md`](../reference/cloth-section-types.md)); now a transcription job.

### Notes for next session
Build the accurate MotionCloth section reader/writer (parse ClothPackage via the ScimitarClass graph to reach sections cleanly), then the mapping encoder; validate on `TP_WalkerCoat_Cloth`. Consider surfacing "direct vs barycentric" + sim/render counts in the cloth tooling (and give `cloth_inspect.py` Oodle support, which it currently lacks).

---

## Entry — 2026-07-01 — Built the accurate MotionCloth reader/writer (`motioncloth.py`); upgraded Cloth Inspector

### What I did
Built `tools/motioncloth.py` — the exact ClothPackage reader/writer that the remap encoder needs — and rewired the Cloth Inspector to use it (accurate + plain-language + `.data`/Oodle support).

### VERIFIED (new)
- **Exact parse + byte-for-byte round-trip.** `motioncloth.py` locates every ClothPackage in a resource (one per LOD), walks each MotionBody's sections by their self-declared size (validating the `0xECD7` marker), decodes them, and re-serializes **byte-identical** to the input. Verified on: `IanBlake_TrenchCoat_Cloth` (direct, 2 LODs 186/305 + 138/227), `TP_WalkerCoat_Cloth` (barycentric, 2 LODs 170/288 + 66/100), and `1687_-_TP_Top_Bodark_Trench_Cloth.data` (Oodle path). Coverage checked: all `0xECD7` section markers fall inside located packages (bar one chance byte in Walker's bone-weight data).
- **Multi-ClothPackage resources confirmed.** A cloth resource holds one ClothPackage per LOD, with MotionClothLOD/state/skinning data (and the ScimitarClass wrapper) between/around them; `splice()` preserves all of that when editing one package.
- Incidental: `1687_-_TP_Top_Bodark_Trench_Cloth` reuses the **`Sim_Tsec_IanBlake_Trench`** sim mesh (same 186/305) — Bodark trench and IanBlake trench share the coat model.

### How it reads (for reuse)
Accepts a decompressed `*.Cloth` resource (what ATK writes when you unpack a cloth `.data`) or a cloth `.data` (auto-Oodle via the game DLL). Locate = find a `0xECD7` section, treat preceding 8 bytes as ClothPackage `count`+`body0len`, validate by parsing `count` bodies that consume exactly — robust against chance markers.

### Deliverables
- `tools/motioncloth.py` — accurate reader/writer engine (locate/parse/round-trip/splice + decoders).
- Upgraded `tools/cloth_inspect.py` (+ GUI text/filters) to delegate to it: exact counts, `.data`/`.Cloth` input, and a plain-language **DIRECT vs BARYCENTRIC** attachment call-out so modders know their reskin route. Rebuilt `ClothInspector.exe`.
- Docs: [`11`](../docs/11-cloth-and-physics.md) (remap "Progress"; open Q3 = built), [`tools/README`](../tools/README.md), main README.

### Still open (next)
The **write/encode** side: compute new barycentric bindings for a new render mesh (ATK's `computeTriBarycentricCoords` math) and encode them into the `ClothAdditionalVertices*` sections via `motioncloth`'s writer — then **in-game validation** on the Walker coat.

---

## Entry — 2026-07-01 — Encoder dig: the cloth binding model needs correcting (encoder paused)

### What I did
Started the render↔sim encoder. First step was to crack the barycentric quantization by decoding it and checking it reconstructs a known ground truth. Read the full LOD binary structure (`MotionSoftBodyLOD.Read` + `MotionClothLOD.Read`), `SIMDF8`, `Triangle`, `Handle`, `MeshBone`, `ScimitarClass`/`ScimitarClassReader`, and empirically walked real cloths (`TP_WalkerCoat_Cloth`, `IanBlake_TrenchCoat_Cloth`) extracted from `DataPC.forge`.

### VERIFIED (new)
- **Full GRB cloth-LOD layout.** Each MotionClothLOD (one per LOD) contains, in order: `Settings`; six per-**sim**-vertex `byte[]` paint arrays — **`VertexMaxDistance`**, `VertexBackStopDistance`, `VertexGravityScale`, `VertexDamping`, `VertexSkinWidthScale`, `VertexFriction`; the **ClothPackage** (length-prefixed blob; blob length int32 immediately precedes it — verified == parsed end); `TriQuadIndex`; **`VertexPos`** (sim, count == `ClothUserData.UserVerticesCount`); `VertexNormals`; `Indices` (sim tris×3); then visual/other fields; then (MotionClothLOD) `BoneIndices`/`BoneWeights`, `VisualVertexPos`, `VisualBoneIndices`/`VisualBoneWeights`, `MeshBones`/`VisualMeshBones`.
- **Sim mesh is skinned to the skeleton** (`BoneIndices`/`BoneWeights` + `MeshBones`; `MeshBone` = bind `Matrix4x4` + hashed bone name). ATK's `ToMesh` exports **only the sim mesh** (MaxDistance→`Color1`, per-vertex data→`Color2/3`), flagged `IsGeneratedFromCloth`.
- **`VisualVertexMappings` (SoftBodyVertexMapping list) = 0** in real GRB cloths (Walker + IanBlake). ATK's generator (`FromMeshSet`/`GenerateVisualMapping`) produces *this* form — so it does not match GRB's on-disk representation.
- **`SIMDF8` = 3 floats** {Scale, Offset, MagicValue}. Nested ScimitarClass header (GRB) = `ClassID`(u64,8) + `Hash`(u32,4).
- **`ClothAdditionalVertices*` (4561–4565) count == sim *triangle* count** for Walker LOD0 (288 == 288). Strongly suggests these are **per-triangle "additional collision vertices"**, not the per-render-vertex binding.

### CORRECTION (supersedes earlier)
The earlier claim (doc-11) that **`ClothAdditionalVerticesBarycentricCoordinatesData` (4565) is the render↔sim binding** is now **doubtful**. Evidence: `VisualVertexMappings` empty, 4561==triangle-count, sim/visual are separate skeleton-skinned meshes. doc-11's remap section now carries an ⚠️ "under revision" note. Not yet replaced with a confirmed model — flagged, not asserted.

### OPEN (the crux, blocks the encoder)
**How does a GRB MotionCloth drive its render mesh, given `VisualVertexMappings` is empty?** Candidates: (a) the separate render `Mesh` resource carries its own cloth-skinning to sim vertices; (b) `VisualVertexPos`+`VisualBoneIndices/Weights` at the LOD level; (c) 4561–4565 after all. Must resolve before the encoder.
- Secondary: my per-LOD walk **desyncs right after `Indices`** — a `BaseObject[]` array (read via `ClassReader.Read`) doesn't parse with the ClassID+Hash+data size I derived (Hash reads as 0, which ATK would reject). There's a nested-serialization subtlety (the exact `ClassReader` path / possible null handling) I haven't cracked. Needed to reach `VisualVertexPos`/`VisualBoneIndices` and to build a full LOD reader/writer.

### Deliverables / state
- No encoder yet (correctly — the model was wrong). `tools/motioncloth.py` (ClothPackage reader/writer, byte-exact round-trip) is solid and unaffected.
- Docs: doc-11 remap section flagged under revision.

### Next
Resolve the nested-`BaseObject`/`ClassReader` serialization to finish the LOD walk (get `VisualVertexPos`/`VisualBoneIndices` counts) and settle the render→sim mechanism — likely via reading `ClassReader.Read` exactly, or by having ATK export a Walker cloth to GLB and inspecting. Then re-scope the encoder around the confirmed mechanism.

---

## Entry — 2026-07-01 — Cracked the LOD-walk desync: ATK has NO GRB cloth reader; the binding IS 4561–4565 (with quantization decoded)

### What I did
Re-decompiled `AnvilToolkit.dll` v1.3.1 and read the **whole** cloth class family to settle "how does a GRB MotionCloth drive its render mesh" (the blocker from the prior encoder-dig). Traced the reader dispatch (`ScimitarClassReader.Read` → `ScimitarClass.Deserialize` → `ReadClassID`/`ReadClassHash`), the LOD classes (`SoftBodyLOD`/`ClothLOD` "old" family; `MotionSoftBodyLOD`/`MotionClothLOD` "next" family), their `SupportedGames` guards, `SoftBody`/`Cloth` (the resource class), and `FileHandler`. Then **verified empirically** by extracting the real Walker (`TP_WalkerCoat_Cloth`) and IanBlake (`IanBlake_TrenchCoat_Cloth`) cloths from `DataPC.forge` (index→offset/len→Oodle) and parsing them with `tools/motioncloth.py`.

### VERIFIED (new — this is a correction)
- **ATK v1.3.1 has no game-enabled structured reader for GRB cloth — it cannot parse a GRB `Cloth` at all.** `Cloth : SoftBody` (id `3811591354`, registry-confirmed → `typeof(Cloth)`) uses `SoftBody.Read`, whose first line throws unless the game is in `SoftBody.SupportedGames` = {AC2, Brotherhood, Revelations, AC3, AC3Remastered, BlackFlag, Rogue, Unity, Syndicate} — **`GhostReconBreakpoint` is not in it**. The exception is caught and `Failed = true` is set, so states/LODs/ClothPackage are never read. `FileHandler`'s cloth Mesh-Viewer (case 0, line 286) and XML-export (case 1, `if (Data.Failed) return ""`) both bail for GRB. So ATK's *structured* cloth features (viewer, XML/GLB export, generation) are all off for GRB; it only round-trips the cloth as **opaque container bytes** on repack. (Corrects the earlier "ATK can read/export/edit GRB cloth" and "ClothProperties round-trip to XML for GRB" claims — those hold for the games ATK supports, not GRB.)
- **This is why the prior per-LOD walk desynced right after `Indices`.** That walk reconstructed the *wrong game family's* schema (`MotionSoftBodyLOD`/`MotionClothLOD`, gated to {Unity, Syndicate}) onto GRB bytes. GRB's on-disk cloth is the engine's native MotionCloth serialization, which ATK models for other games but not GRB; the field lists diverge past `Indices`, so the "`VisualVertexMappings` empty" reading is meaningless (that field belongs to a class that never runs for GRB). The nested `BaseObject` header assumption was fine: for GRB, `ReadClassID` = **u64 (8 bytes)**, `ReadClassHash` = **u32 (4 bytes)** that must equal the expected hash — so the desync was upstream, not in the header.
- **The render↔sim binding IS the `ClothAdditionalVertices*` family (4561–4565), inside the ClothPackage.** Reverses the prior "doubtful/under revision" note. Verified byte-exact on real cloths:
  - **DIRECT** (IanBlake, 186 sim/305 tri both LODs): no 4561–4565 → render mesh == sim mesh.
  - **BARYCENTRIC** (Walker LOD0: 170 sim verts, 288 sim tris): render mesh = sim mesh **+ A extra ("additional") vertices**, each barycentric-bound to a sim triangle.
    - `4561 Counters {AdditionalVerticesBufferSize N, AdditionalVerticesSIMDSize M}`: **N == sim-triangle count (288)**, M = 64.
    - `4562 TriangleVerticesCount byte[N]` + `4563 TriangleFirstVertexIndex ushort[N]` = **per-sim-triangle CSR adjacency** (how many additional verts sit on triangle *t*, and the first index into the additional-vertex list). `A = sum(4562) = 62`, and `4563[last] + 4562[last] = 62` (exactly consistent). *(Corrects doc-11's earlier "byte[N] = sim verts per binding (typically 3)" / "start index into the sim index buffer" — the arrays are indexed per sim triangle, not per render vertex.)*
    - `4565 BarycentricCoordinatesData ushort[M]` = **one quantized-barycentric ushort per additional vertex**, with **M = A padded up to a multiple of 8** (SIMD width; 62→64, 114→120). Tail padding = `0xFFFF`.
  - So the "4561–4565 count == triangle count" the prior session flagged is just the CSR adjacency (4562/4563), **not** evidence against the binding.
- **Quantization decoded (unblocks the encoder).** `4564 BarycentricCoordinatesParameters` = `SIMDF8` = 3 floats {Scale, Offset, Magic}; for Walker LOD0 = {0.0020564, ≈0, 0.52335}. Each 4565 ushort splits into two bytes; **coord = byte × Scale + Offset** gives the two smaller barycentric weights (each ≤ Magic ≈ Scale·255 ≈ 0.523; the dominant weight = `1 − u − v`). This decode yields **62/62 valid barycentrics** (all coords in [0,1]). The additional vertex → triangle → 3 sim verts chain resolves via the CSR arrays + the sim index buffer (4371, `ushort[3·tri]`).

### Questions answered
- ✅ "How does a GRB MotionCloth drive its render mesh, given the ATK LOD walk desyncs / `VisualVertexMappings` is empty?" — The premise was an artifact of reading the wrong game family. GRB drives its render mesh via the **direct** scheme (render == sim) or the **barycentric** `ClothAdditionalVertices*` sections (render = sim + additional verts bound to sim triangles). The encoder is **re-scoped and now fully specified** (below).
- ✅ The nested-`BaseObject`/`ClassReader.Read` serialization (header = u64 ID + u32 hash for GRB).

### Encoder — now fully specified (build pending)
For a barycentric reskin, keep the vanilla sim mesh + triangles; the new render mesh = **sim verts (same order) + additional verts**. Per additional render vertex: find its sim triangle + barycentric (ATK's `computeTriBarycentricCoords`), take the two smaller weights, `byte = round((w − Offset)/Scale)` clamped [0,255], pack hi/lo → one ushort. Rebuild CSR (4562/4563) grouping additional verts by sim triangle, set 4561 `N = tri count`, `M = A padded to ×8` (pad 4565 with `0xFFFF`), and write 4564 `Scale = maxWeight/255, Offset ≈ 0`. Remaining unknowns before a **byte-exact** writer: the exact vertex-order convention (which of the 3 tri verts each byte maps to; u↔v order) and confirming the "two smaller weights, drop the max" rule — both settle by cross-decoding 4565 against the real render `Mesh` (`TP_Tacvest_Walker_Coat_LOD0.Mesh`, predicted **232** verts = 170 sim + 62 additional). `tools/motioncloth.py` (byte-exact ClothPackage reader/writer) is unaffected and is the substrate for the encoder.

### Deliverables / state
- No repo tool changes yet; findings only. doc-11's remap section updated (the "under revision" doubt is resolved; CSR semantics + quantization corrected). Scratchpad verification scripts (`verify_binding.py`, `probe_quant.py`) are session-temporary.

### Next
Confirm the vertex-slot convention against the render `Mesh` (positions of `TP_Tacvest_Walker_Coat_LOD*.Mesh`), then build the mapping→section encoder in `motioncloth.py` and validate in-game on the Walker coat. Note: GRB `Mesh` *is* game-enabled in ATK (`Mesh.SupportedGames` includes GRB, unlike cloth), so a render-mesh parser is feasible — but it's a real sub-project (Mesh→CompiledMesh→MeshData vertex streams).

### Refinement (same session, corrects the quantization detail above)
Characterized 4565 statistically on Walker (both LODs) without the render mesh. Corrections to the "two smaller weights" wording above:
- **`Scale` is a per-LOD normalization** (`Scale = maxStoredWeight/255`, so `Magic = Scale·255` = that max), **not** a fixed ½ bound. Walker LOD0 `Magic` = 0.524, **LOD1 `Magic` = 0.751** — a stored weight can exceed ½, so the two stored are **not** "the two smaller."
- Verified instead: **every stored weight ≤ `Magic`** (0/62 and 0/114 exceed), the **tail is all `0xFFFF`**, and **all** reconstructed additional-vertex rest positions (from sim positions 4363 + index buffer 4371 + decoded barycentric) fall **inside the sim-mesh bbox**.
- The derived third (`1−u−v`) is **not** consistently the largest weight (LOD0: 40 max / 14 mid / 8 min of 62) → the encoding stores two weights at **fixed per-triangle vertex slots** (index-buffer order), not magnitude-sorted. The remaining unknown is just that slot permutation (~6 candidates), which needs render-mesh positions or an in-game trial — everything else about the encoding is pinned.

---

## Entry — 2026-07-01 — GRB Mesh parser DISPROVES the "4561–4565 is the render binding" model

### What I did
Built a minimal GRB render-`Mesh` position reader to pin the cloth binding's slot convention (the one open detail from the previous entry). It ended up **disproving the binding model** instead. Read the GRB mesh path in ATK (`Mesh.ReadFromFile` → `CompiledMesh.ReadFromFile` → `ClusteredMeshData`/`MeshData`, `MeshPrimitive`, `VertexFormatsMap`) — note `Mesh.SupportedGames` **includes** GRB, so meshes (unlike cloth) are game-enabled. Then extracted `TP_Tacvest_Walker_Coat_LOD0/LOD1.Mesh` from `DataPC_Resources.forge` and parsed vertex positions + skinning.

### VERIFIED (new)
- **GRB render mesh format.** `Mesh` (wrapper: flags, SubMeshes, Bones, extents) → `CompiledMesh` → **`ClusteredMeshData`** (GRB uses clustered; `MeshData`'s own buffers are empty). Layout reached by scanning the `ClusteredMeshData` class hash (3276926531): `DataVersion, formatByte, VertexStride(int32), ClusterCount, Center(v3), HalfExtend(v3), DrawPrimsCount, ClusterCountPerDrawPrim[], VertexOffsetPerDrawPrim[], IsFixedClusterSize, <u32>, VertexBufferData, IndexBufferData, PrimitiveDescData`. Vertex format = `Pos3s_Norm4ub_Col4ub_Tex2s_Tex2s_Color4ub_Joint`, **stride 36**: position = 3×int16 at offset 0, `world = int16 × QuantizationFactor` (≈6.10e-5 here, ≈ mesh extent / int16 range; no center offset). Last 4 bytes = **two-bone skinning** `[idx0, w0, idx1, w1]`, `w0+w1 = 255`.
- **Walker LOD0 render mesh = 1816 verts / 3263 tris** (verified 3 ways: `vlen 65376 / stride 36`, `max index = 1815`, `MeshPrimitive.NumVertices = 1816`). LOD1 = 956 / 1631.
- **The render mesh is an ordinary skeleton-skinned mesh.** Two-bone weights sum to 255 for **all 1816** verts; bone indices span only **0..23** — a skeleton, not the 170 sim vertices. So the render mesh carries **no per-vertex binding to the sim mesh**.

### CORRECTION (supersedes the two prior 2026-07-01 entries' conclusion)
- **`render ≠ sim + additional`.** 1816 render verts ≠ 170 sim + 62 additional (=232). The `ClothAdditionalVertices*` (4561–4565) sections describe only **62** (LOD0) / 114 (LOD1) points — a small per-triangle set — **not** the render mesh. So **"4561–4565 is the render↔sim binding" is WRONG.** (The byte-exact section *format/decode* from the prior entry still stands as facts about those sections; only the interpretation is wrong.)
- The 62 additional points reconstruct (barycentric on sim triangles) onto the **sim surface** but do **not** coincide with render vertices (nearest render vert ≈ 2% of mesh scale away, same offset as the sim verts). Consistent with ATK's literal class name *"additional **collision** vertices."* Role unconfirmed.
- Prior claims withdrawn: "render mesh = sim verts + A additional verts (sim first)"; "the encoder is fully specified / un-blocked"; the "direct vs barycentric render↔sim binding" framing.

### OPEN (the real blocker, reopened)
**How does a GRB MotionCloth drive its 1816-vertex render mesh?** The render mesh is skeleton-skinned with no sim binding; the cloth stores only the sim mesh + 62 additional points. So the sim→render map is either (a) **runtime-computed by proximity** (render vert → nearest sim triangle, nothing authored — which would make 4561–4565 genuinely just collision points), or (b) **stored somewhere not yet located** (a wrap/skin section, or in the mesh's SubMesh/Bone data I skipped). Settle this before any reskin encoder. Next probes: decode the render mesh's `Bones`/`MeshBones` names (skeleton vs cloth), and look for a per-render-vertex sim-wrap in the mesh or a cloth section not yet mapped.

### Deliverables / state
Docs corrected (doc-11 render↔sim section carries a prominent correction note; `reference/cloth-section-types.md` reframed; open-question #1 reopened). No repo tool yet from the mesh parser (scratchpad `mesh_parse.py`/`subset_test.py`, session-temporary). `tools/motioncloth.py` unaffected.

---

## Entry — 2026-07-01 — Hunt the wrap: the render↔sim binding IS STORED in the cloth

### What I did
Followed up the mesh-parser correction by hunting for how the cloth actually drives its render mesh. Examined the cloth's per-LOD bytes **after** the sim `ClothPackage` (the region `motioncloth.py` treats as opaque, and where the old hand-walk desynced), using the render mesh facts (1816 verts, sim 170) as anchors.

### VERIFIED (new — answers the reopened blocker)
- **The render↔sim wrap is STORED in the cloth, not runtime-computed.** Each cloth LOD carries a large per-LOD block after its sim `ClothPackage` (Walker LOD0: ~35 KB between package0@[2945–40358] and package1@[83290–105475]). Layout after the sim package parses cleanly: `TriQuadIndex(288)`, sim `VertexPos(170)`, sim `VertexNormals(170)`, sim `Indices(864)`, an **empty list (count 0)** — *this is the "VisualVertexMappings empty" the earlier entry saw* — then a **count = 1816 (render vertex count)** followed by per-render-vertex data.
- **That per-render-vertex data binds each render vert to ~3 nearby sim vertices.** The region holds **~5833 sim-valued u16 indices ≈ 1816 × 3**. Parsing at a **20-byte stride**, 1361/1816 records carry 3 valid sim indices that (a) **track render order** (render200→sim(0,2,3), render1000→(92,114,113), render1400→(163,164,150)) and (b) form **tight local triangles**: median 3-vertex spread **0.131 ≈ 1.5 sim-edge-lengths** (sim edge 0.085), vs. mesh-scale 0.56 for random triples. Random data cannot produce spatially-local, order-correlated sim triples, so this is a genuine stored wrap (render vert → local sim triangle + weights). The `4561–4565` "additional vertices" are a separate small (62) collision set, consistent with ATK's class name.
- **GRB render `Mesh` decode** (built this session, reused here): `Mesh`→`CompiledMesh`→`ClusteredMeshData`; vertex `Pos3s_Norm4ub_…` stride 36; position = int16 × QuantizationFactor (≈6.10e-5); two-bone **skeleton** skinning (bone idx 0..23) — i.e. the mesh's own skinning is to the skeleton; its cloth-following comes from the stored wrap in the cloth.

### INFERRED / still to decode
- Exact wrap record layout: the ~20-byte record appears to be `[flag/count][6× u16 weight data][3× u16 sim index]`; weight encoding not yet cracked (a first float-weight reconstruction failed). ~25% of records don't parse at the fixed 20-byte stride → the buffer may be **variable-length** (0xFFFF-delimited runs seen elsewhere in the block), not a flat array.
- A **render-vertex-order remap** between the cloth's ordering and the render `Mesh`'s vertex-buffer order: index-matched position reconstruction was poor (median 0.39) even though per-record sim triples are local — i.e. the binding is real but cloth-render-vert *i* ≠ mesh-vert *i*.

### Why it matters (modding)
The reskin path is now correctly scoped: to put a new render mesh on a cloth garment, **regenerate this wrap** (for each new render vert: nearest sim triangle + barycentric weights — exactly ATK's `computeTriBarycentricCoords`), keep the sim mesh, and write the records. So the mechanism is both **understood and regenerable in principle** — the remaining work is cracking the record encoding + the vertex-order remap, then an encoder + in-game test.

### Deliverables / state
Docs updated (doc-11 "Net" note now says the wrap is stored + located; open-question #1 reframed to "mechanism found, format to decode"). Scratchpad probes (`wrap_test.py`, `wrap_test2.py`) session-temporary. `tools/motioncloth.py` unaffected (this wrap lives in the LOD bytes *outside* the ClothPackage it parses).

---

## Entry — 2026-07-01 — Wrap record structure cracked (20-byte format); weight encoding hits a correspondence wall

### What I did
Pushed to fully decode the stored render↔sim wrap for an encoder. Pinned the record layout by histogramming the gaps between "local sim-triple" positions in the LOD0 visual block, then tried to crack the weight encoding by reconstructing render positions and regressing stored fields against true barycentric.

### VERIFIED (new)
- **Wrap record = 20 bytes, fixed stride.** Gap histogram between local sim-index triples is dominated by **20** (1144×) → fixed 20-byte records. Layout: **`[u16 flag][6× u16][3× u16 sim vertex index]`** (indices in the last 6 bytes, verified by a consistent phase). The 3 sim indices per record are valid (`< V`) local triangles.
- **The binding reconstructs to render vertices.** Using the 3 sim indices + any reasonable weights, `Σ wₖ·simP[idxₖ]` lands **≈0.013 from a render vertex** (= the sim↔render frame offset) for essentially all clean records. Confirms render vert → 3 sim verts is the real mechanism.
- **~75% of render verts are cloth-bound.** At the correct 20-byte phase, **1361 / 1816** records carry valid sim indices; the rest are likely null/rigid (skeleton-only) verts — physically sensible for a coat (upper rigid, lower swinging).

### WALL (offline analysis can't finish this alone)
- The **6 middle u16 don't decode as plain barycentric weights**: `stored/65535` sums to ~1.2–1.5 (too big for an in-plane barycentric), and regressing all 6 stored fields against the nearest-render-vert barycentric gives **~0 correlation** (|r|<0.18). Two non-exclusive reasons: (a) the encoding isn't a simple normalized-u16 barycentric (maybe weights+normal-offset, a different scale, or skin-style weights renormalized at runtime); (b) the exact **record ↔ render-vertex correspondence is unknown** — records carry no render index, so they must be in the cloth's own render-vertex order, which differs from the render `Mesh` buffer order, and the sim triangles are too small (~6 render verts each) to disambiguate geometrically. Can't crack the weights without the correspondence, can't pin the correspondence without the weights.

### Paths to finish (next)
1. Decode the **render-vertex-order remap** buffer — elsewhere in the same block there's an ascending-render-index + `0xFFFF`-delimited structure (seen ~offset 48814) that likely maps cloth render-order ↔ mesh order (or groups render verts per sim vert). Cracking it gives the correspondence, which unlocks the weight regression.
2. Or an **in-game round-trip**: write records with straightforward computed barycentric weights (nearest sim triangle) and see whether the cloth drapes correctly — the fastest way to validate the encoding empirically (the maintainer's in-game testing).

### Deliverables / state
Record structure documented (doc-11). Scratchpad probes (`crack_weights.py` and the gap/regression scripts) session-temporary. No encoder yet — correctly, pending the weight encoding. `tools/motioncloth.py` unaffected (wrap is outside the ClothPackage).

---

## Entry — 2026-07-01 — Wrap block sub-structure mapped; correspondence still needs in-game

### What I did
Attacked the record↔render-vertex correspondence (the wall from the previous entry) by decoding the rest of the LOD0 visual block — the goal being to unlock the weight encoding. Mapped the block into its sub-buffers.

### VERIFIED (new — block layout)
After the LOD0 sim `ClothPackage` + sim mesh fields, the visual block is: `[u16 flag / small header ~46766][reindex-grouping table 46894–50524][1268 wrap records 50524+]`.
- **Wrap records:** exactly **1268 contiguous 20-byte records** at offset 50524, **all 1268 with valid sim indices** — i.e. one record per *bound* render vertex (not per render vertex; the render mesh has 1816, ~70% are cloth-bound).
- **Reindex/grouping table (46894–50524):** a `0xFFFF`-delimited list whose values are a **clean permutation of 0..1267** (globally ascending → literally 0,1,2,…), partitioned into **547 buckets** (282 non-empty). So it groups the 1268 record indices into buckets. The buckets loosely relate to sim vertices — 169 non-empty buckets have all their records sharing a common sim vertex — but it is **not** a clean 1:1 (only 72 distinct shared verts across 282 buckets), so the exact bucket key isn't pinned.

### STILL OPEN (unchanged blocker)
- **Record ↔ render-mesh-vertex correspondence.** Records appear ordered by a sim-vertex-ish grouping (via the reindex table), which is why identity-to-mesh-order fails. Recovering the exact per-record mesh vertex would need either fully decoding the grouping-table semantics (a deep nested structure) or a bijection solve against render positions (ambiguous given the ~0.012 sim↔render surface offset ≈ 10% of a sim triangle).
- **6-u16 weight encoding** — still entangled with the above.

### Recommendation (revised next step)
Offline decode of this nested structure has hit steeply diminishing returns. The efficient path to a working reskin encoder is now an **in-game round-trip**: build a best-effort encoder (per new render vert → nearest sim triangle + barycentric weights, written in the confirmed `[flag][weights][3 sim idx]` record form, weights as normalized u16 since the game likely renormalizes) and validate by loading the modified cloth in GRB. That empirically settles the weight scale and whether the game rebuilds the grouping table itself. The maintainer runs in-game tests, so this fits the workflow.

### Deliverables / state
Block layout documented (doc-11 already carries the "still to decode" caveat). Scratchpad probes session-temporary. No encoder yet.

---

## Entry — 2026-07-01 — Built `clothwrap.py` (wrap locator + in-game diagnostic); designed the confirmation test

### What I did
Built a first tool on the wrap findings and designed the in-game test that settles the remaining unknowns (weight scale, whether the game rebuilds the grouping table).

### Deliverable: `tools/clothwrap.py` (experimental / research-tier)
- **Robust wrap locator** — forward-parses the sim fields after each LOD's `ClothPackage` (TriQuadIndex, VertexPos, VertexNormals, Indices, empty list, render-count), then detects the 20-byte record run (longest stretch whose last 3 u16 are valid sim indices). No hardcoded offsets. Verified it finds Walker **LOD0: 1268 records @50524** and **LOD1: 956 records @109921** (LOD1 is 100% bound; LOD0 ~70%).
- **`inspect`** — plain-language summary (sim cage size, visible mesh size, % bound).
- **Diagnostic generators** (`--diagnostic twist|collapse`) — deliberately mis-point every record's 3 sim indices (twist = shift by 40 mod V; collapse = all → cage vertex 0). Edits are **same-size, in-place**: verified byte-identical to vanilla except exactly the sim-index low-bytes (0 unintended changes across 133 336 bytes). Input/output a decompressed `.Cloth` (or `.data` via `--oodle`).

### The in-game confirmation test (why it's decisive)
Editing only the **sim indices** uses the one part of the record we're 100% sure of, so it's a clean test of the *mechanism* (independent of the still-unknown weight encoding). If a twisted/collapsed Walker coat visibly distorts in-game → the wrap **is** what drives the visible mesh (confirms the whole render↔sim finding live). If it looks normal → we're wrong and must reconsider. This gates any weight-encoder work.

### Apply pipeline (for the tester)
Back up the forge → unpack `TP_WalkerCoat_Cloth` in ATK → run `clothwrap.py … --diagnostic twist` → re-import the modified `.Cloth` and repack (ideally into a patch forge on a backed-up install) → load GRB and view the Walker coat. Open question for the tester: easiest way to see the Walker coat in-game (player outfit vs. NPC/cutscene); if awkward, retarget an easily-equippable garment (the locator is generic, though only verified on Walker).

### Next
Run the in-game diagnostic. If confirmed, extend `clothwrap.py` with the weight-writing encoder (new render mesh → nearest sim triangle + barycentric) and iterate the weight scale in-game.

---

## Entry — 2026-07-01 — IN-GAME TEST: editing the wrap records had NO visible effect (wrap-as-driver NOT confirmed)

### What I did
Ran the first live in-game test of the render↔sim "wrap" hypothesis. Used `tools/clothwrap.py` + a raw-block `.data` repacker to produce modified ghillie cloths (which have wraps on player-equippable gear), staged them into `DataPC.forge`, and had the maintainer repack and observe on female Nomad. Two edits tested: **twist** (shift every record's 3 sim indices by +40) and **collapse** (all indices → sim vertex 0). Verified the modified cloth was actually present in the live forge each time (e.g. `Cloth_Shoulder_Sniper_GhillieThreads1` record0 idx = (0,0,0) after collapse), and confirmed no patch forge overrides these cloth IDs.

### RESULT (verified in-game)
- **Editing the 20-byte wrap records produced NO visible change** — not in the loadout/bivouac menus, and not in live gameplay with full movement (sprint/roll/jump), across all equippable ghillie items. Even a full **collapse** of a **100%-LOD0-bound** wrap (`Cloth_Shoulder_Sniper_GhillieThreads1`, 2996/2996) left the shoulder tufts looking completely normal.

### What this means (honest downgrade)
- **The "20-byte wrap records drive the visible mesh at runtime" conclusion is NOT confirmed and is now doubtful.** The static evidence that these records are *geometrically* a render→sim binding still stands (per-render-vertex → 3 local sim verts, reconstructs onto render vertices), but a binding that the runtime renderer actually uses would visibly break when collapsed. It didn't. So the records are more likely **editor/build/derived data** (an authoring-side or precompute representation the runtime doesn't consult) than the live render driver — OR the runtime uses a *baked* form not affected by editing this source.
- **Caveat (why this isn't a clean disproof for coats):** only **ghillie** cloths were tested (they were the equippable, viewable option). Ghillie strands may be **skeleton-skinned** rather than cloth-render-driven, which would make any ghillie cloth edit invisible regardless. So this disproves "wrap drives the ghillie render mesh" but leaves the **coat** case (the original Walker/Sami question) formally untested in-game.
- **Methodological lesson:** the extensive static analysis produced a self-consistent geometric story that a single in-game test overturned. Weight this: static "it looks like a render→sim binding" ≠ "the runtime renders from it."

### Deliverables / state
Forge reverted to the pre-test backup (`Backups/DataPC.forge.pre-clothtest-20260701`), install clean. `tools/clothwrap.py` still valid as a wrap *locator/inspector*; its framing as "the render↔sim binding" is downgraded pending a coat test. doc-11 flagged.

### Next (candidates, no more speculative offline decoding)
1. One clean **coat** test: collapse an equippable, viewable *coat* cloth with a wrapped LOD0 (e.g. `Cloth_HunterCoat` if equippable) — coats are more likely genuinely cloth-render-driven than ghillie strands. This is the real disambiguator.
2. If coats also show nothing → the runtime render→sim path is elsewhere (a baked/compiled buffer, possibly in the render `Mesh` or a compiled cloth form); the 20-byte records are authoring data. Re-open "how does a GRB cloth drive its render mesh" accordingly.

---

## Entry — 2026-07-01 — Ghillie strands are SKINNED, not simulated → the ghillie tests were an invalid subject (wrap model UNTESTED, not disproven)

### What I did
Ran a control test to check whether the ghillie cloth is even physics-simulated at render time: set `ClothProperties.Gravity` (section 4357) from the default `(0,0,-15)` to **`(120,0,150)`** (reversed + ~10× magnitude) on all 11 equippable ghillie cloths, staged into `DataPC.forge`. Verified the flipped gravity was present in the *running* forge (`Cloth_Shoulder_Sniper_GhillieThreads1` 4357 gravity = (120,0,150) live).

### RESULT (verified in-game)
- **Reversing + amplifying gravity 10× produced NO visible change** on the ghillie strands in gameplay. Gravity is the most fundamental simulation input, so no response means the visible ghillie strands are **not driven by live cloth simulation** — they are **skinned** (or `VertexMaxDistance`-pinned so tightly they never deviate from the skinned pose). Either way, **a ghillie's visible strands don't move via cloth sim.**

### CORRECTION (supersedes the prior "IN-GAME TEST … wrap NOT confirmed" entry's implication)
- The ghillie was an **invalid test subject.** Since ghillie strands aren't cloth-simulated, *no* cloth edit (wrap twist, wrap collapse, gravity flip) could ever show — which fully explains the earlier null results **without bearing on the wrap hypothesis at all.**
- So the earlier downgrade ("wrap-as-driver is doubtful") is itself corrected: the ghillie negatives are **uninformative**, not disconfirming. The wrap model (static: the 20-byte records are geometrically a render→sim binding) is **neither confirmed nor disproven — it remains IN-GAME UNTESTED**, because no *equippable + viewable + genuinely cloth-simulated* garment was available this session (ghillies skinned; Walker/named-character coats not player-viewable; female Nomad has no other cloth garment).
- **New verified fact (useful in its own right):** GRB **ghillie suits render their strands via skinning, not live cloth**, at the LODs/poses the player sees. Good to know for modders — reskinning a ghillie is a mesh/skin-weight job, not a cloth job.
- **Meta:** two layers of misread here (static self-consistency ≠ runtime; and a null in-game result can mean "invalid subject," not "hypothesis false"). Both worth remembering.

### Next (for a future session — no more ghillie tests)
1. Find/obtain a **player-equippable, close-up-viewable, genuinely cloth-simulated** garment (a coat/cape whose strands visibly sway in gameplay), then re-run the wrap collapse on it — the only clean in-game validator.
2. Or accept in-game is blocked and pursue the runtime path in data: check whether the render `Mesh`/`CompiledMesh` carries a baked cloth-skinning buffer (the actual runtime render→sim link) that the 20-byte records feed at build time.

### Deliverables / state
`tools/clothwrap.py` + the scratchpad raw-`.data` repacker + a `ClothProperties.Gravity` editor all work (verified end-to-end: edits reach the running game). Forge revert pending (GRB was still holding the file open) — restore `Backups/DataPC.forge.pre-clothtest-20260701` once the game is closed.

---

## Entry — 2026-07-01 — RETRACTION: ghillie strands ARE simulated; the null tests only covered 11 of 33 ghillie cloths (inconclusive)

### Correction (retracts the previous "ghillie strands are SKINNED" entry)
The tester (who plays the game) reports the ghillie strands **visibly respond to character movement and environmental wind** — i.e. they **are** live cloth-simulated. So the prior conclusion "ghillie strands are skinned/pinned" is **WRONG and retracted.**

### Why the tests still showed nothing (the actual gap)
- The in-game edits (wrap twist/collapse, gravity flip) were applied to only **11 of the ~33 base ghillie cloths** — the subset that had *wraps*. The gravity test reused that same 11.
- No patch/mod overrides the base ghillie cloths (checked all three patch forges: 0 Cloth-typed ghillie overrides), so the base files *are* what loads — but the tester's specific ghillie item very plausibly uses one of the **other 22 ghillie cloths that were never edited.** That produces a "no change" that is **wrong-file, not wrong-hypothesis.**
- So all the ghillie null results are **INCONCLUSIVE**, not disconfirming — for *both* the wrap and the gravity. The wrap model is still **untested**, and the one thing we can say is confirmed is that GRB ghillie strands **are** cloth-simulated (contrary to the retracted entry).

### Fix for next time (makes it a clean test)
1. Edit **all ~33 ghillie cloths** (or, better, have the tester name the exact ghillie item so we target its cloth) — for both the gravity control and the wrap collapse. Then any equipped ghillie is guaranteed affected, and a single look is decisive.
2. Gravity control first (does flipping gravity on the *right* cloth billow the strands? → confirms we're editing the live sim), then the wrap collapse (→ tests whether the 20-byte records are the render path).

### Meta
Third correction in this thread. Compounding lesson: a null in-game result can mean (a) hypothesis false, (b) invalid subject, or (c) **wrong file/subset edited** — rule out (c) by ensuring the edit demonstrably covers what's on screen (e.g. a gravity control that *must* move a working cloth).

---

## Entry — 2026-07-02 — In-game cloth-gravity tests; forge *append*-edits are NOT launch-safe (ATK repack required); real-mod corpus survey begun

### Environment
- Same researcher workstation as 2026-06-30 (H:\ Steam install, user `<user>`, GitHub `dataterminals`). Disk was critically low (~4.5 GB free); freed to ~14 GB before forge work. Repo pulled up-to-date (was 21 commits behind — the cloth-wrap research had advanced on another machine).

### What we did
- Resumed the project and ran the **first substantial in-game cloth tests**, driving edits through a custom *append-repoint* forge writer (scratchpad `forge_stage.py`) + `clothwrap.py` gravity edits — then, on the tester's advice, **pivoted to the standard ATK repack workflow**.

### VERIFIED (new)
- **Cloth resources live only in `DataPC.forge`.** All **56** `Cloth`-typed entries are there; the sole patch-forge copy is `TP_Top_Bodark_Trench_Cloth` (overridden in **both** `DataPC_patch_01.forge` and `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge`). So a cloth edit targets `DataPC.forge` — the exception to the usual "cosmetic mods don't touch DataPC" rule (meshes/textures live in Resources; DataPC holds BuildTables + logic + cloth).
- **`ClothProperties` gravity (section 4357) is freely editable and round-trips**; negating/scaling the vector reads back live through Oodle decompression. (Editable ≠ visibly effective — the render effect is the open question below.)
- **⚠️ KEY FINDING — *append-repoint* forge editing is NOT launch-safe for GRB.** *(⚠️ **RETRACTED same day** — see the later 2026-07-02 entry: the real cause was **RAW vs Oodle-compressed `.data` blocks**, not the packing method; a clean ATK repack fails identically when fed raw-block cloths.)* A writer that appends modified entries to the end of a `.forge` and re-points the index yields a forge that *parses* correctly (Forge Inspector reads it; the game even booted one such edit once) but the game then **repeatedly fails to launch — dying at the pre-app, borderless-logo splash, before the engine window opens.** That pre-engine timing implicates a **startup data-integrity/structure check** that a clean rebuild passes and an append+dead-space+raw-block forge fails (seemingly intermittently). **A proper ATK repack of the unpacked forge folder is the correct, launch-safe way to edit GRB forges** (the community's standard method). ⇒ do NOT ship a naive forge-*writer* tool; document ATK repack as required. (Caveat: the tester reports GRB/Ubisoft-Connect launches are semi-flaky *independent* of edits — retry the splash a couple times before concluding.)
- **The Golem Cape ("Golem Cape | Field Medic", a vest-slot skin) is genuinely cloth-simulated** — video-confirmed: the long coat flares/swings/lags with movement in gameplay and hangs straight down at rest. It's an **equippable, close-up-viewable, truly-simulated** control subject — exactly what every prior in-game cloth test lacked (ghillies were skinned/inconclusive).
- **Mid-write hazard confirmed:** editing forge files while the game is launching/running corrupts what it reads (crash). Always edit with the game fully closed (added a `GRB.exe`-running guard to the staging scripts).

### Method note — the effective gravity value
- First tests used `(120,0,150)` — gravity **reversed and ~12× over-cranked** (magnitude ~192 vs default 10–15). We initially blamed this for a crash ("sim blow-up"), but the crash is at the *pre-engine* splash, so that theory is **wrong** (cloth isn't loaded yet). Switched to **per-cloth vector negation** (same magnitude, reversed direction) as the stable, clean control value regardless.

### OPEN / in progress
- **THE control test (in progress):** does editing a cloth's gravity visibly move a genuinely-simulated garment? Reversed-gravity now delivered the right way — edited the 56 cloth `.data` files **in the tester's `Extracted\DataPC.forge\` working folder** (originals backed up), for a normal **ATK repack**. Awaiting the in-game result on the Golem Cape (menu-standing pose is the clearest tell: hem hangs **down** vs. lifts **up**). Outcome decides whether cloth edits reach the render at all, and retroactively makes the ghillie null meaningful or not.
- Ghillie gravity flip showed **no visible change** — but ghillies appear skinned/pinned (invalid subject); inconclusive pending the coat/cape control.

### Deliverables / state
- Scratchpad only (NOT for the repo as-is): `forge_stage.py` append-repoint writer **(launch-unsafe — see above)**, `prep_*`/`stage_*` batch cloth-gravity pipelines, an ffmpeg-based video→contact-sheet frame extractor for reviewing in-game clips. The **working** delivery path = reverse gravity on the cloth `.data` in the Extracted working dir → ATK repack (the tool's designed path; raw/uncompressed `.data` blocks are ATK- and game-readable).

### Side thread (started) — real-mod corpus
- Began surveying the tester's **207-mod** corpus (`Downloads` + `Extracted\GRBMods`) to write a **"GRB mod anatomy"** reference note (working-folder → forge-family mapping, BuildTable+resources split, the `23_-_TEAMMATE_Template` item-def container, install-by-ATK-repack). Confirmed on two samples: `CFLIONNESS_JPCVest` = BuildTable (DataPC) + mesh/UI (`DataPC_Resources_patch_01`); `APC9 RepScorpionCQC` = `dbcontainer/ extra/ resources/` split. Cataloging workflow running; note to be added under `reference/` when it lands.

---

## Entry — 2026-07-02 (later) — DEFINITIVE: GRB cloth runtime IGNORES `ClothProperties.Gravity`; the real load-blocker was RAW vs Oodle-compressed `.data` (append-repoint theory RETRACTED)

A full day of in-game testing produced two definitive results and two retractions.

### Headline
1. **The load-blocker was the `.data` BLOCK FORMAT, not the forge-packing method.** A cloth `.data` written with **RAW/uncompressed** blocks (what `clothwrap.write_data` produces) makes GRB **crash or hang at load**. The *same* edit written as **Oodle-compressed** loads fine. Both a custom append-repoint writer **and** a clean ATK repack fail with raw-block cloths and both succeed with compressed ones — so the packing method was never the cause.
2. **GRB's cloth runtime completely IGNORES the per-cloth `ClothProperties.Gravity` (section 4357).** Proven on a genuinely *loose* garment (Tactical Kilt, `Cloth_FTP_Kilt`): reversing gravity (direction) → **0 visible change**; setting gravity to **(0,0,0)** (magnitude) → **0 visible change**. The edit was confirmed **live in the repacked forge (Z read back +10, then 0) and NOT patch-shadowed**. So GRB applies a global/scene gravity to cloth; that field is inert authoring metadata at runtime.

### VERIFIED (new)
- **Game-loadable compressed cloth `.data` spec** (the writer GRB needs): keep the 1st `CompressedFileData` (metadata) verbatim; rebuild the 2nd CFD as `u64 magic 1154322941026740787` + `CompressionInfo{i16 ver=3, u8 algo=3, u16, u16 blk=32768}` + `i32 blockCount` + `blockCount×(i32 uncomp, i32 comp)` + per block `[u32 checksum][comp bytes]`, where **checksum = `adler32(compressed_bytes, seed=0)`** (zlib's default seed is 1 — GRB seeds 0), each 32 KB chunk compressed with **Oodle Mermaid (codec 9)** via the game's `oo2core_7_win64.dll::OodleLZ_Compress`; store a block raw iff comp≥uncomp. Verified: a no-op compressed round-trip decompresses byte-identical through the game DLL, and single/edited compressed cloths **launch**. ⇒ **`tools/clothwrap.py` must be changed to compress — its current raw-block writer produces unloadable cloths.**
- **Edit pipeline + the community workflow (corrected by the maintainer).** Modders extract a forge to `Extracted\<forge>\` **once**, then edit/add/remove there **incrementally over time and repack from it** — you do NOT re-unpack per edit (ATK skips the unpack if the folder exists, and only re-backs-up the forge on a *fresh* extract, i.e. after you delete the folder). So `Extracted\` is the **persistent source of truth**, not something you regenerate each session. **The pitfall we hit** wasn't "didn't re-extract" — it was a forge whose *live* copy had **DIVERGED** from its Extracted folder: `DataPC.forge`, which this user "doesn't normally touch," so its Extracted was the original first-unpack while the live forge had gained unlock+clothing mods **via another path**. Repacking that stale Extracted silently **reverted those mods** (re-locked items, broke buildtable↔resource links → crash-on-mouseover). **Rule:** before repacking a forge you haven't been maintaining in `Extracted`, **verify `Extracted`==live thoroughly** (all entry sizes + byte-compare the BuildTable/unlock records — a 16-sample check falsely passed the stale folder); if diverged, **re-extract that one forge once** to resync (ATK re-backs-up on the fresh extract), then edit incrementally. Once in sync: edit the cloth `.data` **compressed** in place → **ATK repack** → launch; mods preserved.
- **Cloth↔garment identification:** every `Cloth` carries an internal **`Sim_<TargetMesh>_LOD<n>`** body name = the authoritative garment map (dumped for all 56). Two garments people assume are cloth are not: the **"Golem Cape / Field Medic" raid vest cape has NO `Cloth`/`SoftBody` resource** (there are **zero** `SoftBody`/`MotionSoftBody` entries in `DataPC.forge`) → skinned/bone secondary-motion; **ghillie strands are pinned** (`VertexMaxDistance`≈0 — move from motion, not gravity). Neither was a fair gravity subject; the Kilt (loose hem) was.
  > ⚠️ **Corrected 2026-09-16 (evening): the Golem Cape is cloth.** Its item table,
  > `TP_VestHeavy_RaidMedic`, assigns the Walker coat mesh and **`TP_WalkerCoat_Cloth`** under Raid
  > Medic materials. No cloth is *named* for the cape because it borrows the Walker coat's — so it
  > was a fair subject after all, provided `TP_WalkerCoat_Cloth` is the cloth edited. See *"What the
  > rigs actually move"*.

### RETRACTED
- ❌ Earlier-today's "**append-repoint forge editing is NOT launch-safe; ATK repack is the launch-safe way**" (the ⚠️ KEY FINDING in the earlier 2026-07-02 entry). Both methods behave identically: raw cloth → fails, compressed cloth → loads. The forge structure was never the issue.
- ◑ "`ClothProperties` (incl. gravity) is tunable for GRB" — as implied by [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md) and [[grb-forge-and-atk-facts]]. True for ATK's *supported* games; **for GRB at runtime, gravity is not read.** (Other fields untested — see open.)

### OPEN / next (the actually-useful levers)
- Whether **other** `ClothProperties` fields (**stiffness, damping, friction, wind**) or the per-vertex **`VertexMaxDistance`** paint ARE runtime-effective. Gravity being ignored does not imply all cloth params are; these are what a modder would tune to change drape/stiffness, and they're **untested**. Same pipeline; a floppy-vs-stiff kilt is the tell.
- Fold the compressed-`.data` writer into `tools/clothwrap.py`.

### Deliverables / state
- Scratchpad: game-format compressed cloth `.data` writer (Oodle compress + `adler32` seed-0), the re-edit/verify pipeline, an ffmpeg video→contact-sheet reviewer. User's forge restored to the pristine modded backup; a **hash-verified tangible backup** at `D:\GRB_KnownGood_ForgeBackup_2026-07-02\`.
- New KB draft: [`reference/mod-anatomy.md`](../reference/mod-anatomy.md) (18-mod survey; `23_-_TEAMMATE_Template` = player **and** teammate customization, not teammate-only).

---

## Entry — 2026-07-02 (end) — CORRECTION: the gravity we edited was section 4357's copy; a dedicated `ClothPropertiesGravity` (4398) was never touched

Caught at session's end, before starting fresh next time. Gravity exists in **two** places per cloth: the `ClothProperties` (**4357**) struct field we edited all day (offset 2, `Vector3`), **AND a dedicated `ClothPropertiesGravity` section, type 4398** — a 12-byte `Vector3` carrying the *same* value — which **we never edited.** Verified both present with identical values in `Cloth_HunterCoat`, `Cloth_FTP_Kilt`, `Cloth_ArcturusWarrior_Ghillie_JacketBody2` (all default `(0,0,-10)` / `(0,0,-15)`).

⇒ **The "GRB ignores cloth gravity" headline (the DEFINITIVE entry above) is DOWNGRADED.** Confirmed: 4357's gravity field is inert. **Untested:** section **4398**, which is the *likely* runtime field. The kilt null is fully consistent with "we edited the wrong copy," not "gravity is ignored." Same pattern almost certainly applies to the other params — dedicated sibling sections (**4397** Wind, **4360** `ClothPropertiesConstraintsStiffness`, …) probably hold the live values, not the 4357 struct fields (see [`reference/cloth-section-types.md`](../reference/cloth-section-types.md)). **This likely explains ALL the day's nulls: every gravity edit hit 4357.**

**Next session, step 1 (see [`meta/next-session.md`](next-session.md)):** reverse/zero gravity in **section 4398** (12-byte Vector3, floats @ 0/4/8) on the Tactical Kilt, leave 4357 alone, run the proven pipeline. If the hem moves → gravity is a live lever after all and the "ignored" conclusion is retracted.

---

## Entry — 2026-07-03 — Params all null on the kilt; discovered a FORGE SHADOW; patch-override HANGS; Sami's real goal reframes the effort

### Environment
Same desktop workstation (H:\ Steam install). Resumed the 2026-07-02 "STEP 1" plan (re-test gravity in the dedicated section **4398**).

### VERIFIED (in-game this session)
Ran a full battery of cloth-parameter edits on the **Tactical Kilt** — a **confirmed genuinely-simulated** garment (the maintainer verified the hem sways/lags like normal Ubisoft cloth). Each edit was derived from pristine bytes, byte-verified (only the target section changed), Oodle-compressed, and **confirmed read back live from the *repacked* `DataPC.forge`**:
- **Gravity §4398** (dedicated `ClothPropertiesGravity`) reversed `(0,0,+10)` → **no visible change.**
- **Stiffness §4360 → `(0,0,0)` + Wind §4397 `WindVelocity → (100,0,0)`** (combined screen) → **no visible change.**
- **MaxDistance (per-vertex paint) → fully free (255)** → **no visible change.**

So: edits reach the game, the subject genuinely simulates, yet nothing moves. Provisional read was "runtime uses a compiled cloth, ignores the editable resource" — **but a confound overturns that:**

### 🚨 THE FORGE SHADOW (overturns prior "inert" conclusions)
- **44 of 56 `Cloth` resources are DUPLICATED across two *base* forges:** `DataPC.forge` **and** a WorldMap region forge — `DataPC_TGT_WorldMap_Bootstrap_Split.forge` (41, incl. the kilt / both Walker coats / HunterCoat), `_Darkwood_Split` (3), `_MaungaNui_Split` (2). Same 64-bit ID + name in both. Only **9** cloths are DataPC-only (all NPC/civilian — IanBlake trench, FTciv dress, kids). `TP_Top_Bodark_Trench_Cloth` is the lone cloth in **4** forges (both bases + both patches).
- **We had only ever edited the `DataPC.forge` copy.** If the game loads the WorldMap-base copy (or it mounts with priority), every null — this session's **and last session's "4357 gravity inert DEFINITIVE"** — is **SHADOWING, not runtime-inertness.** Last session's "confirmed live, not patch-shadowed" only proved the edit was *in* DataPC.forge, not that the game *loads* that copy, and it checked only *patch* forges, missing the WorldMap *base* duplication.
- **⇒ DOWNGRADE: "GRB cloth gravity/params are runtime-inert" is no longer supported.** Confounded by the shadow; unresolved. (doc-11's gravity claims reconciled accordingly.)

### Patch-override (the proper mod path) → HANGS
Per the maintainer (practitioner): normal cloth-mod path = a **patch-forge override** (overrides base by ID → sidesteps which-base-wins). Template: Bodark cloth ships as an override in **both** `DataPC_patch_01` and `Bootstrap_Split_patch_01`.
- Override of the 2 kilt cloths into `DataPC_patch_01` only (combined: reversed gravity + free MaxDistance) → **game HANGS ~34% into the post-title load** (1.98 GB, CPU spinning, Responding-but-stalled; no crash report ⇒ hang, not crash). Recovered.
- Retried a **gentle STABLE** override (reversed gravity only, pinning intact — verified stable) in `DataPC_patch_01` only → **hangs identically.** A stable edit hanging **rules out sim-instability** → the hang is the **override mechanism** itself, most likely an **incomplete override** (base copy in 2 forges, patched in only 1 → conflicting versions).
- **STAGED, NOT YET RUN:** the *complete* Bodark-pattern override — gentle gravity in **both** patch forges, base `DataPC.forge` restored pristine (confound removed). This is the decisive **"can a modified cloth take effect at all?"** test. Files staged in both patch `Extracted\` folders on the desktop; awaiting a 2-patch repack + launch.

### 🎯 SAMI'S REAL GOAL — reframes everything (verbatim in [`project-goal.md`](project-goal.md))
The north star is **NOT parameter tuning.** SamiPuma wants to **replace a flowing coat with an outside-source poncho and give the poncho the coat's cloth physics** — i.e. **REBIND vanilla cloth to NEW geometry.** His method (weight-paint transfer + point the item at the coat's `.cloth`) fails because the `.cloth` is **welded to the coat's exact vertices**. **KEY LEAD:** GRB's separate **`.skeleton`** bone-physics (rigid hanging items — thermoses) **DOES** transfer to new meshes via weight-paint, and **ATK can read GRB skeletons** (unlike cloth). ⇒ Real levers: **(A) cloth→mesh rebind** (render↔sim remap; hard) and **(B) the `.skeleton` bone-cloth path** (maybe more practical). Parameter tuning is orthogonal — but the param/shadow/override tests remain a **prerequisite**: can a *modified* cloth take effect in-game *at all*? (= the staged both-patches test.) If never → (A) is dead, pivot to (B).

### Technical facts nailed
- **GRB per-vertex cloth paint layout:** the 6 per-sim-vertex byte arrays (`VertexMaxDistance`, BackStop, GravityScale, Damping, SkinWidth, Friction — MaxDistance first, order from ATK `MotionSoftBodyLOD`) are stored **BARE `byte[V]` contiguous in GRB** — NOT length-prefixed as ATK's supported-game reader expects — as `6×V` bytes ending exactly at the ClothPackage's `int32 blobLen`. Verified both kilt cloths/LODs. (Spatial correlation to §4363 positions was weak → paint uses a different vertex order than the position buffer.)
- From ATK source: `§4360 ClothPropertiesConstraintsStiffness` = `float[3]` (default 1.5s; kilt 0.5/0.6/0.5); `§4397 ClothPropertiesWind` = `bool WindIsEnabled` + `Vec3 WindVelocity` + 2 densities + 3 rotation vecs (57 B); `ClothDefinition.UseWind` = byte 8 (kilt: true, WindVelocity=0).

### Deliverables / state
- New [`meta/project-goal.md`](project-goal.md); doc-11 gravity claims downgraded (shadow confound); this entry.
- Scratchpad (desktop, temporary): staging/edit/verify scripts, extracted ATK dll + decompiles, staged variants under `Extracted\_kilt_cloth_tests\`, the both-patches override in the patch `Extracted\` folders. Base `DataPC.forge` + `DataPC_patch_01` restored clean this session. Backups: `D:\GRB_KnownGood_ForgeBackup_2026-07-02\`.

### Next session (reoriented — see [`next-session.md`](next-session.md))
1. (If in-game) run the staged **both-patches** override → does a modified cloth take effect / even load? Fork to (A) or (B).
2. **Pivot to Sami's goal:** (A) cloth→poncho rebind and/or (B) the ATK-readable `.skeleton` bone-cloth path. **Stop parameter-tuning.**

---

## Entry — 2026-07-09 — Session resume: repo re-verified, staged both-patch test confirmed NOT run, KB reconciled to the 2026-07-03 shadow findings

### What I did
Resumed on the same H:\ workstation. Confirmed the local clone is current with GitHub (`main` @ `d6b1ee0`; the `docs/cloth-2026-07-02-corrections` branch is now **merged** — its "4357 gravity inert" claim was properly downgraded by the later shadow-confound commit `7a7e7f7`, so the old "don't merge yet" hold is resolved). Ran a full re-read of the KB + an on-disk state check, then reconciled every passage that still asserted the downgraded param claims or the one-base-copy-per-ID model.

### VERIFIED (new — on-disk state)
- **The decisive both-patch-forge kilt test has NOT been run.** SHA256 of all three live forges (`DataPC.forge`, `DataPC_patch_01.forge`, `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge`) is **byte-identical** to the `D:\GRB_KnownGood_ForgeBackup_2026-07-02\` known-good set. The staged `90001`/`90002` override is NOT live; the forges are in the clean restored state (the 2026-07-03 03:12 mtimes are from that restore, not a landed edit).
- **The staged override is intact and ready.** `90001_-_Cloth_FTP_Kilt.data` (304,860 B) + `90002_-_Cloth_0X193A6210EB9.data` (318,759 B), byte-identical pairs, sit in BOTH `Extracted\DataPC_patch_01.forge\` and `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` (sizes +1/+3 B vs pristine — single-field edit).
- **Backups intact:** D:\ set hash-verifies; plus `.pre-coattest-backup` / `.pre-ghillietest-backup` files and `_kilt_4398_test_ORIGINALS`. Rollback fully covered.
- **`Extracted\` root =** `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint\Extracted\`. `_kilt_cloth_tests\` holds **8** variant folders (README documents 6; `6_paint_PIN_all0` + `7_paint_FREE_all255` were added 07-03 01:48).
- ~~⚠️ **The AnvilToolkit executable was not found on disk** (only the `AnvilToolkit_Release_v1.3.1-…` zip in Downloads) — likely needs re-extracting before the next repack.~~ **WRONG — corrected 2026-08-09:** ATK is installed and in active use at **`E:\Anvil Toolkit\AnvilToolkit.exe`** (v1.3.1). The 07-09 search simply never covered `E:\`. No re-extraction is needed before a repack.

### Reconciliation (docs corrected this session)
Rewrote every passage still asserting "gravity §4357 verified inert" or framing §4398 as "the untested live-candidate" — all now read: nulls **confounded by the forge shadow, unresolved**. Files: `docs/11` (runtime caveat, render↔sim update, open-question 7), `meta/sources.md`, `tools/clothwrap.py` (docstrings + prints), `tools/README.md`. Added the **forge-shadow caveat** to the one-base-copy-per-ID model in `docs/06` (new callout + consequence-rule-1 exception + open-question), `docs/07`, `reference/forge-inventory.md`, `reference/mod-anatomy.md`, `reference/glossary.md` (+ a new **"Forge shadow"** glossary term), and `examples/case-study-usp-tactical.md`. Documented GRB's **BARE `6×byte[V]`** per-vertex paint layout in `docs/11` and `reference/cloth-section-types.md`, and an ATK-vs-GRB divergence caveat in `AGENTS.md`. Added `4359`/`4360`/`4398` to `tools/motioncloth.py` `SECTION_NAMES`. Folded **10 parked leads** into `meta/next-session.md`.

### Questions answered / opened
- **Answered:** Is the staged test run? **No** (hashes prove it). Are backups safe? **Yes.**
- **Open (unchanged):** the decisive both-patch-forge test still needs an in-game run; re-extract the ATK exe first; and after the repack, **hash-verify the patch forges actually changed** — ATK dropping never-before-seen IDs (90001/90002) is an unverified risk (fallback = overwrite the existing kilt IDs 34800/34793 rather than mint new ones).

---

## Entry — 2026-08-09 — BuildTable XML structure; the "renumber to 1" practice, disambiguated

### What I did
Followed up a *Tier 1 Imports* screenshot the user asked about ("renumber mod files to 1"), then read the source material via the Discord bridge. Primary sources, all **Tier 1 Imports** (guild `1302392670181916722`):

- **`#mod-tutorials`** thread *"Super short and simple way to move mods to another slot"* — msg/thread `1414435798090256437`, by **SAMIEVILPUMA**, 2025-09-08, 38 👍. Full 10-step procedure + **two screenshots of a real ATK BuildTable XML export** (`Screenshot_2025-06-17_211627.png`, `…211641.png` — `0_-_TP_Pants_511Apex.xml`, `tool="AnvilToolkit" toolVersion="1.2.10"`). Both images read directly.
- **`#on-topic`** install guide, posted ≥4× — msgs `1525051213945503844`, `1525059603858194462`, `1525174023540179047`, `1525198009800065235`. The "Small advice" renumbering block is the tail of *this* guide, not of the slot-move thread.
- Renumbering field reports: `1532105102658244873` (SamiPuma states the mechanism), `1533008421249482883` (adrian), `1533475170650685440` / `1533475558418157600` (Jen Jen), `1532445093724684360` (DeckardX, ATK renumbers on drag-drop), `1534303468192530723` (Lucklens release note). A guild search for "renumber" returns **151** hits — this is high-traffic practice, not a fringe habit.

### VERIFIED (new)
- **BuildTable XML has two distinct ID spaces.** The root `<BuildTable ID="1778867967382">` and every `Handle`/`FileReference` value are **real 64-bit resource IDs** (embedded `ClassID`s). But `ID=` on `BuildColumn` / `PropertyPath` / `RowSelector` / `BuildTags` is a **file-local serialization handle**, allocated as a sequential counter from **`0xF8000000`**: observed `4160749568/69/70/71/72` = `0xF8000000`–`0xF8000004` and `4160749580/81` = `0xF800000C`/`0xF800000D`. This is exactly why the slot-move procedure works — you swap the body, keep the root ID, and the game still resolves the destination slot.
- **`CRC32(typeName)` type ids appear inside BuildTable XML**, in `DynamicProperty` → `<Value Name="DataType" … HashName="…">`. Confirmed `zlib.crc32(b"GraphicObject") = 3966419799` matching `HashName="GraphicObject"`, and `BuildTable = 585940579` (already known). Added **`GraphicObject` / `3966419799` / `0xEC6AC357`** to [`reference/resource-type-ids.md`](../reference/resource-type-ids.md).
- **ATK prints unresolved *field-name* hashes as `x<HEX>`** — `x73B5D0A0` (`1941295264`), `x67660D91` (`1734741393`) in the same export. Distinct from a resolved `HashName`.
- **`TEAMMATE_Template` confirmed from live data, not folder names.** A *pants* BuildTable resolves its own handle to `Path="DataPC\TEAMMATE_Template\TP_Pants_511Apex.BuildTable"`. Also visible: gender variants as `tag_MAL` / `tag_FEM` BuildTable handles (IDs `516281366872` / `…871`).
- **ATK's XML round-trip is: double-click `.buildtable` → save → sibling `.xml`; right-click `.xml` → Compile → BuildTable.**
- **Nested containers repack inside-out** — `TEAMMATE_Template` / `Dbcontainer` first, wait, *then* `DataPC_patch_01.forge`. Explicit in the install guide; was absent from our workflow docs.
- **ATK assigns its own leading numbers on drag-and-drop into the Game Explorer**, so an in-ATK import and a plain file-copy into `Extracted\` do not behave the same way.

### INFERRED (new)
- The `Type` UInt32 on `DynamicProperty` (`0x1C0000`, `0x120000` — both `<byte> << 16`) is a slot/usage code. Unknown.
- `BuildColumn`/`DynamicProperty` `Index` values are sparse (`1, 2, 10`; `13, 18`) → meaningful slot numbers, not positions.
- `ForceBuiltTableTOCOrder` (empty in this sample) implies an explicit TOC-ordering override for built tables.

### Questions answered / opened
- **Corrected an over-strong claim made earlier this session.** I initially judged *"renumber to 1 so mod files won't overtake vanilla files"* simply **false**, reasoning that override is `ClassID`-keyed and the leading number is only a sort label. The engine-level reasoning is right, but it answers the wrong claim: SamiPuma means **filesystem overwrite in the unpacked working folder** — *"if you renumber/rename you won't ever overwrite vanilla files"* (`1532105102658244873`). Copying a mod file whose exact `<N>_-_<Name>.<ext>` filename already exists in `Extracted\` silently replaces that entry. Renaming genuinely prevents that. Both layers are now written up in [`docs/08-naming-conventions.md`](../docs/08-naming-conventions.md).
- **Still an overstatement in the other direction:** mods shipped as *"renumbered to 1 to avoid replacing vanilla files"* (`1534303468192530723`) will still override vanilla if their resources carry vanilla `ClassID`s. Renaming protects the file on disk; only the embedded `ClassID` decides what the game replaces.
- **Open — does renumbering ever change in-game outcome?** Field reports conflict (a vest that showed UI-only until renumbered, vs. mods that work either way, vs. mods that fail even after). The disk-collision mechanism explains the positive report without engine involvement. The only plausible engine path is two entries sharing a real ID inside one forge, where write order (which the leading number controls) decides — but vanilla forges have zero duplicate IDs, and peer priority is still open. **Test:** reproduce the vest case, use `data_inspect.py` to check for a filename collision before renumbering.
- **Open (BuildTable):** the `Type` code; whether `ForceBuiltTableTOCOrder` is ever populated; resolve `x73B5D0A0`/`x67660D91`; whether the copy boundaries hold for non-gear BuildTables (weapons via `dbcontainer`, solid-colour mods). Only one export (pants, ATK 1.2.10) has been seen — a second category would confirm which elements are universal.
- **Beards fan out like hair** across headgear-compatibility variants — every relevant BuildTable must be edited. Recorded in [`reference/mod-anatomy.md`](../reference/mod-anatomy.md); no sample in the 18-mod corpus.
- **Bridge limitation noted:** Discord message bodies truncated at ~1500 chars until the user updated VCB mid-session; the full procedure came through afterwards.

### Docs written this session
New: [`reference/buildtable-xml.md`](../reference/buildtable-xml.md). Updated: `docs/03` (cross-link), `docs/07` (nested repack order, collision warning, BuildTable XML pointer), `docs/08` (new "Renumber your mod files to 1" section), `reference/resource-type-ids.md` (`GraphicObject` + BuildTable-XML usage), `reference/mod-anatomy.md` (TEAMMATE_Template confirmation, beards row, extension-routing table + inside-out repack), `README.md` (reference index).

---

## Entry — 2026-08-09 (second) — Localization/renaming and hex item swaps; two new technique classes

### What I did
Continued absorbing *Tier 1 Imports* `#mod-tutorials` threads (guild `1302392670181916722`, forum `1302692674863763586`). The user intends to work through the whole forum, so this session also established [`reference/community-tutorials.md`](../reference/community-tutorials.md) as the thread→page index. Sources:

- **"Renaming ingame items (or basically any visible text you could think of)"** — thread/msg `1485672994138358001`, **ViruS**, 2026-03-23, 14 👍. Full post + 25 replies. Attachment `image.png` on msg `1517910027392909473` read directly (a live `DataPC_patch_01.forge\Extracted` listing).
- **"How to swap out bandage slot for another item (and do hex item swaps in general)"** — thread/msg `1481311357134704753`, **spncryn**, 2026-03-11, requested by *steven*. Full post + 25 replies, including Tenebrae's clarification.

### VERIFIED (new)
- **The 64-bit ID model holds in DB records, and the encoding is little-endian.** spncryn's three worked IDs decode as LE uint64: `53 D0 C7 E7 64 01 00 00` → `1532896989267`; `51 77 EB 97 43 01 00 00` → `1389823227729`; `5B B4 BE B4 89 01 00 00` → `1690954544219`. Same magnitude band as ClassIDs verified from other angles (`1707208440119`, `1778867967382`, `1661865036083`). **Independent corroboration of the ID model from hex editing rather than ATK.** Characteristic shape: trailing `01 00 00` / `00 00`, so IDs are visually obvious in a dump.
- **`0_-_Game Bootstrap Settings.data` has a known purpose now.** It holds `DBToolSetting` slot/tool records (e.g. `DBItemSetting_HealingItemEssence_Bandages.DBToolSetting`); the item objects themselves (`*.HealingItemEssence`) live in `DBContainer`. The entry was previously only a name in `docs/03`.
- **Live `DataPC_patch_01.forge\Extracted` listing** (13 items, ATK **1.3.4**): `0_-_Game Bootstrap Settings.data`, `1_-_DBContainerEntry_0X104634F921.data`, `23_-_TEAMMATE_Template.data`, `24_-_MIS_Y2E4_Katya_Maksimov.data`, `26_-_TP_BackPacks_Bivouac.data`, `28627_-_WI_ASR_Mk17_CQC.data`, and the seven `LocalizationPackage_English(US)*` containers at `29523 / 44689 / 45089 / 45346 / 45470 / 47002 / 47602`. Independently confirms `23_-_TEAMMATE_Template` and the `Extracted\<forge>.forge\Extracted\` working layout.
- **English (US) localization is split across seven containers** with stable suffixes `(none) / _E015 / _1L2 / _1E2 / _1E3 / _1L3 / _2E4`. Items are scattered across them and **may appear in more than one** — a partial edit silently fails.
- **`&` in a localization string corrupts the file** (raw ampersand is invalid XML); the fix is `&amp;`, not avoidance. Cost one modder their work.
- **ATK renders unresolved *name* hashes as `0X<HEX>`** (`DBContainerEntry_0X104634F921`) — the same convention as `x<HEX>` for field names in BuildTable XML.

### INFERRED (new)
- The localization suffixes (`_E015`, `_1L2`, `_2E4`, …) look like content/expansion partitions — episode and title-update batches. Unconfirmed.
- Item swaps succeed between objects sharing an **activation model** and fail otherwise (stealth camo is called out as not swappable). Informal, from practitioner experience.

### Questions answered / opened
- **Answered — a major usability trap:** a hex item swap changes an item's **function but not its item-wheel icon**. *"it looks like a duck, but it quacks like a lion"* (Tenebrae). The tutorial's requester lost days to this, concluded a working swap had failed, and broke his install trying to fix it. **Test by using the item, not by looking at it.**
- **Second field case on the renumbering question** (see the first 2026-08-09 entry). Localization edits compiled and repacked correctly but didn't appear; the fix was consolidating the XMLs into one container **renumbered to `1_-_`**, and it worked. Still confounded — the fix bundles consolidation with renumbering — but it's now two independent reports where the leading number coincided with an in-game behaviour change. Recorded in `docs/08` and `docs/12`. **This raises the priority of the controlled test.**
- **Open — ID byte offset in DB resources.** spncryn says "bytes 1-8"; our `resource-type-ids.md` layout says a payload begins with a `FileHeader` byte, putting the ClassID at offset 1. Either these types write no header byte, or the phrasing is loose. Needs a hex check against a real `.DBToolSetting`.
- **Open — ATK 1.3.4 is in the wild**; this KB's format facts were decompiled from **1.3.1**. Worth confirming nothing relevant changed before treating 1.3.1 behaviour as current.
- **Open — Spncryn's BuildTable tutorial** is referenced as the thorough method for cross-category slot moves but has not been located. Tracked in `community-tutorials.md`.
- **Open — can the item-wheel icon be re-pointed** by the same hex technique, closing the "looks like a duck" gap?

### Docs written this session
New: [`docs/12-localization-and-text.md`](../docs/12-localization-and-text.md), [`reference/hex-item-swaps.md`](../reference/hex-item-swaps.md), [`reference/community-tutorials.md`](../reference/community-tutorials.md). Updated: `docs/08` (second field case), `reference/resource-types.md` (new "Gameplay database records" section), `README.md`.

---

## Entry — 2026-08-09 (third) — §4395 and §4658 decoded and BOTH ruled out as the rebind lever; found ATK's 22-section blind spot

### What I did
Took parked lead #1 ("`§4395 ClothPropertiesMeshMappings` + `§4658 ClothEditorDataClothID` are undecoded… plausibly the exact rebind lever"). Answered it two ways: decompiled the two classes out of `AnvilToolkit.dll`, and swept the whole on-disk cloth corpus to see what vanilla actually stores. Corpus = every `*Cloth*.data` under `…\Ghost Recon Breakpoint\Extracted\`: **205 files seen, 81 containing real `ClothPackage`s, 156 `MotionBody`s**.

### VERIFIED (new)
- **§4395 `ClothPropertiesMeshMappings` is `bool[64]`** — ATK's reader is `for (i=0;i<64;i++) MeshMappingsEnabled[i]=br.ReadBoolean();`. Payload is **64 bytes in all 156 bodies**. It is an **enable bitmap, not a mapping table** — it contains no binding data whatsoever. Vanilla uses only two values: slot `0` alone (129 bodies) or slots `0`+`1` (27 bodies). Slots `2–63` are never used → the engine supports up to **64** mesh mappings per body while shipped content uses 1–2.
- **§4356 `ClothDefinition` carries `sbyte MeshMappingsCount` at offset 24**, 40-byte payload in all 156 bodies, values ∈ {1 (6 bodies), 2 (123), 3 (27)}. Correlation with §4395 is deterministic: `MMC=1`→slot{0}, `MMC=2`→slot{0}, `MMC=3`→slots{0,1}. `UseMeshMappingTangentSpace` is **true in all 156**.
- **§4658 `ClothEditorDataClothID` is a null-terminated STRING, and it is EMPTY in all 156 vanilla bodies** (payload = a single `0x00`). It is not a numeric ID, not a `ClassID`, and references nothing. The old table entry "the cloth's editor ID (attachment)" implied a binding role it does not have.
- **Both sections occur TWICE per `MotionBody`** (paired with the two §4357 `ClothProperties` blocks), and both copies are byte-identical in every body. A tool editing only the first copy yields an inconsistent resource.
- **ATK's section map is complete for ATK but NOT for GRB.** `MotionSectionFactory.ReadSection` has **64** `case` entries; the corpus uses **86** distinct section types. **22 types are populated in real GRB cloths with no ATK class at all** — they fall through to `UnknownSection`. Because this KB's cloth-section knowledge was transcribed *from ATK*, these 22 have never been examined. Full list + size profile now in [`reference/cloth-section-types.md`](../reference/cloth-section-types.md).
- **The 4403–4410 block is the leading unexamined structure.** Four `12-byte counter → variable buffer` pairs, exactly once per body in all 156. `size(4404)==size(4408)`, `size(4406)==size(4410)`, and `size(4404)==2×size(4406)` — two parallel index+payload arrays, echoing the 1–2 enabled §4395 slots.
- **ATK on this machine is v1.3.1** (`E:\Anvil Toolkit\`, README changelog ends at 1.3.1) — the same build every format fact here was decompiled from. **Corrects the 2026-07-09 entry's "AnvilToolkit executable was not found on disk"**, which was wrong: that search never covered `E:\`.
- **Bodark-trench precedent, refined.** `1687/42/47351_-_TP_Top_Bodark_Trench_Cloth` all carry `Sim_Tsec_IanBlake_Trench_LOD0` at **186 verts / 305 tris** — geometrically identical to `30291_-_IanBlake_TrenchCoat_Cloth` LOD0, confirming the parked lead #2 claim. But the sim-mesh name suffixes **differ** (`0x1DE8F05F3C9` vs `0x15FE3444A17`), so it is a **copy, not a shared reference**; and Bodark declares `MeshMappingsCount=1` with only LOD0, vs IanBlake's `3` with LOD0+LOD1.

### INFERRED (new)
- The 4403–4410 buffers are **render-scale, not sim-scale**, and are the most plausible home for the render↔sim mapping. **Not confirmed — the one decisive check available came out negative:** `TP_WalkerCoat` LOD0 has **1816** render verts (per the KB) but only **636** elements in `4404`, so this is *not* a one-entry-per-render-vertex table. Its meaning is unknown.
- Why `MeshMappingsCount` exceeds the enabled-slot count for `MMC∈{2,3}` is unresolved; possibly the final declared slot is implicit/reserved.

### Questions answered / opened
- **Answered — parked lead #1 is CLOSED, negatively.** Neither §4395 nor §4658 is the rebind lever. §4658 has nothing to repoint; §4395 is a gate, not a binding. This removes a lead that had been flagged "top cloth priority" since 2026-06-30 and twice deferred.
- **Answered — ATK version in use is 1.3.1**, so 1.3.1-derived facts are current *for this machine*. The separate open question ("1.3.4 is in the wild") is unchanged: a 1.3.4 build has still not been examined.
- **Opened — what are the 22 unmodeled sections?** No ATK reader exists to crib from, so decoding means working from bytes directly. Suggested start: the 12-byte counters (`4403`/`4405`/`4407`/`4409`, presumably 3×`int32`) and whether their fields predict the buffer lengths.
- **Unchanged:** lane 2 STEP 1 (the both-patch kilt repack) is still un-run, and remains the gate on whether *any* cloth-resource edit can ship. Today's work narrows *where* to look; it does not change that dependency.

### Docs written this session
Updated: [`reference/cloth-section-types.md`](../reference/cloth-section-types.md) (completeness caveat; §4395 and §4658 decoded write-ups; §4356 `MeshMappingsCount`; new "Sections GRB uses that ATK does not model" section with the 22-type size profile and the 4403–4410 analysis), [`tools/motioncloth.py`](../tools/motioncloth.py) (`SECTION_NAMES` synced to all 64 ATK classes — was missing 37 — plus a new `UNMODELED_BY_ATK` set; round-trip re-verified byte-exact), [`meta/next-session.md`](next-session.md).

---

## Entry — 2026-08-14 — Chasing a ragdoll question, found route B's mechanism: **Reflex3 skeleton bone-physics**

### What I did
Started from a community question, not from the KB's own backlog. In *Tier 1 Imports* `#shit-talk`
(2026-08-14, ~15:11 ET) **Releptive** observed that Bodarks standing over hostages "legit js DROP…
full on ragdoll drop" when shot, and asked why normal deaths can't do that; **96kamisama** noted
Ready or Not achieves it "not really altering the animation, but it makes the animation transition
faster into ragdolling." The user asked whether it's possible.

Two questions fell out, and both got answered: **(a)** is there any *data surface* in GRB for
death-ragdoll behaviour, and **(b)** what physics systems does GRB actually expose on skeletons.
Method: an index-only sweep of **all 27 forges / 415,177 entries**, a full `ilspycmd -p` decompile
of `AnvilToolkit.dll` v1.3.1, then targeted extraction and Oodle-decompression of real skeleton and
cloth resources straight out of the `.forge` files. **Read-only throughout — nothing in the install
was modified.**

### VERIFIED (new)

**On the ragdoll question — the answer is negative, and cleanly so:**

> ⚠️ **Corrected 2026-09-16 — reopened.** GRB *does* ship `LiteRagdoll` resources, nested inside
> containers (`TP_WalkerCoat_Ragdoll` in `TP_WalkerCoat_Cloth.data`, one each in `PLAYER_Template`
> and `TEAMMATE_Template`). Every absence argument below counts **forge entries**, which name only a
> container's first resource. See the 2026-09-16 entry *"The container walker was one byte off"*.
> **Re-answered 2026-09-16 (night)** by a census of nested resources: 637 `LiteRagdoll`s (88
> distinct), a `RagdollSkeleton` (`GR_MaleAverage`) that the human entities share, and a nested
> death and hit-reaction bank. See the entry *"The nested-resource census"*. What sends a death to
> the ragdoll instead of a clip is still unlocated.
- **GRB ships no ragdoll resource.** ATK registers `LiteRagdoll` (`2299544533`) plus
  `LiteRagdollCapsule` / `Shape` / `CapsuleGroupFlags` / `ExternalCapsule`, but
  `LiteRagdoll.SupportedGames` lists twelve Assassin's Creed titles and **excludes
  `Game.GhostReconBreakpoint`**. Zero forge entries carry any of those type ids, and none appear
  inside any sampled skeleton payload.
- **No combat animations exist as forge resources.** All **1,564** `Animation` entries
  (`262342271`) are ambient NPC "acting" clips — prefixes `milM`/`CivM`/`civM`/`homM`/`homF`/`outM`/
  `kidM` plus a few creature idles (`Ogre`, `SkyCherubim`, `AirDroidMed`). **0 of 1,564** fall
  outside that set. Keyword sweeps over all 415,177 entry names return **zero** hits for `ragdoll`,
  `hitreact`, `flinch`, `stagger`, `getup`, `takedown`, `rappel`, `aimdown`; `death` matches only
  `[VE] AI_…` **voice** events and DB records. The player/enemy locomotion-death-reaction bank is
  not in the forges.
- **Parked lead #6 is CLOSED.** The `Ragdoll_…` string in `TP_WalkerCoat_Cloth` is a
  semicolon-separated list of **garment-owned collider names**:
  `Ragdoll_Head_130111906;TP_WalkerCoat_Ragdoll_Head_…;…_LeftArm_…;_LeftForeArm_…;_LeftHand_…;
  _LeftShoulder_…(×4);_Neck_…;_RightArm_…;_RightForeArm_…;_RightHand_…` (536 chars, 13 entries).
  Every collider is prefixed **`TP_WalkerCoat_`** and the set is **upper-body only** — no spine,
  pelvis or legs. These are capsule colliders the *coat's cloth* collides against, named after the
  bones they follow. Ubisoft's naming, not a death-ragdoll rig.
  *(⚠️ 2026-09-16 (night): the string is 550 chars and begins `TP_WalkerCoat_Ragdoll_Head_130111906;`.
  The names are 13 of the 23 capsules of `TP_WalkerCoat_Ragdoll`, a whole-body `LiteRagdoll` the
  cloth references. See the census entry, correction 9.)*

**On skeletons — a whole system this KB had never seen:**
- **Every GRB `Skeleton` carries an inline `Reflex3SkeletonConstraints` object** (hash
  `2386539642`). `Skeleton.SupportedGames` includes GRB, and `Skeleton.Read()` reads the field
  under an explicit `version == Game.GhostReconBreakpoint` branch. Confirmed in **all 2,469**
  skeletons across all forges.
- **512 of 2,469 skeletons carry real constraint data** (blob > 8 B); the other 1,957 hold the
  8-byte header only.
- **The GRB blob header is a new constant**: all 512 begin byte-identically with
  `34 12 34 12 a0 f5 2d 00` = `uint32` magic **`0x12341234`** + `uint32` version **`3012000`**.
- **This is exactly why ATK can't read it.** ATK validates
  `Reflex3SkeletonConstraintMagic = 19620929`, `Version = 2`, `ConstraintMagic = 5000004` — none of
  which occur anywhere in GRB's blobs — and gates the parse behind
  `base.Version != Game.Mirage`, so the GRB variant was never validated. ATK still **reads,
  round-trips and Base64-exports** the blob for GRB; it just doesn't interpret it.
- **The constraint model is fully typed in ATK.** `Reflex3ConstraintTypeRegistry`:
  `0` Attachment, `1` BallJoint, `3` BoundingVolume, `6` HingeVector, `7` LookAt, `9` Orientation,
  **`10` Physics**, `11` Position (ids `2`,`4`,`5`,`8` unmapped). `Reflex3Physics` carries
  `ConstrainedObject` (the bone), `UseSwing`, `SwingAxis`, `UseSlide` + `SlideMin`/`SlideMax`,
  **`Gravity`** (default `9.8`), `UseGravityNode`/`GravityNode`/`IsGravityLocal`,
  `UseCollisionInfo`, **`WindFactor`**, and optimized slide/swing info blocks. A complete
  jiggle-bone description.
- **Blob body, partially decoded:** an 8-byte header, then a **constant 9-byte record preamble**,
  then `4×4` `float32` matrices, orthonormal with a `(0,0,0,1)` final row — bone transforms.
  Preamble differs per skeleton (`Player_Kilt_Addon`: `15 25 b5 9c b9 b9 1b 94 92`;
  `TP_HunterScarf_A_Skeleton`: `05 6f e3 82 aa 1f b7 69 7d`).
- **The corpus points straight at the project goal.** `Tsec_Trench_AddonSkeleton` carries
  **43,494 B** of bone constraints — **a flowing trench coat driven entirely by bones, on an
  *addon* skeleton.**
  > ⚠️ **Corrected 2026-09-16 (evening):** the trench coat's build-table row assigns a **cloth**
  > beside this rig, and no LOD of either trench coat mesh is weighted to any bone the rig drives.
  > See *"What the rigs actually move"*. Also: `TP_HunterScarf_A_Skeleton` 9,991 B, hair rigs 10–12 KB, backpacks with
  straps 48–62 KB, character `*_Reflex` layers 99–114 KB, and **`Player_Kilt_Addon` 394 B — the
  kilt has bone physics *as well as* its `.cloth`.**
- **Skeletons are forge-shadowed exactly like cloths** — `Player_Kilt_Addon` (id
  `1889064665537`) appears in both `DataPC.forge` and
  `DataPC_TGT_WorldMap_Bootstrap_Split.forge`, byte-identical. Any skeleton override must patch
  both families.

### INFERRED (new)
- The 9-byte preamble reads most naturally as a `uint64` (high-entropy, bone-name-hash shaped) plus
  one tag/type byte. **Unconfirmed** — needs checking against a real bone-name hash from the same
  skeleton.
- In `Player_Kilt_Addon` the first two 4×4 matrices are byte-identical; plausibly a rest/current
  pair, but that is a guess from one specimen.
- Why the hostage-guard kill ragdolls while a normal death plays a canned animation is still
  unexplained by anything on disk. The likeliest reading — a scripted pose with no matching death
  animation falling through to physics — remains **speculation**; no data was found either way.

### Questions answered / opened
- **Answered — ragdoll-on-death is not moddable with today's data surface.** Not "hard": the
  resources aren't there. No `LiteRagdoll`, no death animations, no hit-reaction data in any forge.
  It would need the animation state machine, which isn't shipped as a forge resource. This closes
  the community question honestly rather than leaving it as a maybe.
- **Answered — parked lead #6** (`Ragdoll_…` bone-collider string): decoded, it's garment cloth
  collision, not a ragdoll rig. Remove from the parked list.
- **Opened — ⭐ the strongest route-B lead this project has had.** `Reflex3` is a *bone*-driven
  physics system, and bones are re-bindable by weight-painting — the exact thing `.cloth` cannot
  do. `Tsec_Trench_AddonSkeleton` is a vanilla flowing coat implemented this way. The decode is a
  **port of readers ATK already has**, not a reverse from nothing.
- **Opened — finish the blob decode**: identify the 9-byte preamble, then the per-constraint record
  framing, then map onto `Reflex3ConstraintTypeRegistry` so `Reflex3Physics` fields become
  readable/writable.
- **Opened — constraint type ids 2, 4, 5, 8** are unmapped by ATK. Same species of blind spot as
  the 22 unmodeled MotionCloth sections.
- **Unchanged:** lane 2 STEP 1 (the both-patch kilt repack) is still un-run. Whether a modified
  *skeleton* loads is a separate, equally untested question — and it inherits the same
  shadow-copy and hang-on-load hazards.

### Docs written this session
New: [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) (the whole
Reflex3 write-up — GRB blob header, constraint type table, `Reflex3Physics` field list, the
512-skeleton corpus, class-hash table, reproduction steps). Updated:
[`reference/resource-type-ids.md`](../reference/resource-type-ids.md) (Reflex3/ragdoll/skeleton
hashes), [`meta/next-session.md`](next-session.md).

---

## Entry — 2026-08-14 (second) — The layer above the skeleton: `EntityBuilder` names it by 64-bit ID

### What I did
Raven asked in `#shit-talk` (17:18 ET) — of the earlier Reflex3 finding — "yes but it must inherit
those physics from something," and the maintainer asked what the next step up the hierarchy is. Answered it
**empirically instead of by inference**: since Anvil stores cross-resource references as bare
little-endian `uint64` ClassIDs, whatever assigns a skeleton must contain that skeleton's ID
verbatim. Decompressed **every resource in `DataPC.forge`, `DataPC_extra.forge` and both patches —
66,899 resources, 8 unreadable** — and searched for the IDs of four skeletons. Then decoded the
record the ID sits in, and validated the decode. **Read-only throughout.**

### VERIFIED (new)
- **The physics is not inherited. It is embedded in the skeleton resource itself** (established in
  the previous entry: `Reflex3SkeletonConstraints` is an *inline* object, `ObjectPtr` tag 0/4).
  What gets assigned is the **skeleton**.
> ⚠️ **Corrected 2026-09-16.** The hits below were attributed to whole containers (named after their
> first resource, an `EntityBuilder`) and to the nearest string. Walked properly, skeletons are
> assigned by **`BuildTable` row components** — the kilt by `TP_PANT_Kilt`, Blake's trench coat by
> `Tsec_IanBlake_Trench_Mcloth_MISSION` — and each record **starts** with an `i32 Index`; the
> "`u32 Slot`" read after the ClassID is the next component's Index. ClassIDs were right. See the
> 2026-09-16 entry *"The container walker was one byte off"*.

- **`EntityBuilder` is the assigning layer — nothing else assigns a skeleton.** 37 references
  found; **32 of the 35 non-`Entity` hits are `EntityBuilder`s** (the rest: 3 `Entity`, 2
  `#1767772698` cinematic configs). No standalone `BuildTable` references any of the four.
- **The typed reference record, decoded:**
  ```
  u32  TypeHash   0x24AECB7C == CRC32("Skeleton")   (0xEC6AC357 = GraphicObject, …)
  u16  0x0000
  u8   0x12                                          record tag
  6×   0x00
  u64  ClassID                                       the referenced resource
  u32  Slot                                          attachment slot index
  ```
  **Validated, not assumed:** extracting *every* `Skeleton`-typed record from two builders gave
  **16 records → 16 ClassIDs → 16/16 resolving to real skeletons** in the independent
  2,469-skeleton sweep. **Zero false positives.**
- **A character is a base rig plus a stack of physics-carrying add-on rigs.** `TSec_MIS_Blake(184)`
  assigns 5 skeletons: `Regular_Male_Body_Skl` (no physics), `Regular_Male_Reflex_SklAdd`
  (107,350 B), `Skeleton_IanBlake_Head`, `Player_Props_Addon`, and **`Tsec_Trench_AddonSkeleton`
  (43,494 B) at slot 5, sitting beside `Tsec_IanBlake_Trench_Mcloth_MISSION`**. `PLAYER_Template`
  assigns 11, of which 5 carry physics — including `Watch_Skeleton` (5,556 B),
  `Tpri_Schultz_Beard_Addon` (2,710 B) and `Tpri_Schultz_gloves_addon` (1,166 B).
- **`TEAMMATE_Template` contains a node literally named `PLAYER_SkelAddons`** (at payload offset
  `0x00f35f`), with `Regular_Male_Reflex_SklAdd`'s reference 602 bytes later. Item-level skeleton
  references sit inside the item's own node — the kilt's 803 B after the string `TP_PANT_Kilt`,
  the scarf's after `TP_FullMask_Flycatcher`.
- **`EntityBuilder` is editable through supported tooling.** `EntityBuilder.SupportedGames`
  includes `Game.GhostReconBreakpoint` and its `FileActionType` is **`Xml`** — ATK exports the
  builder to XML and re-imports it. The class is BuildTable-shaped (`BuildColumns`/`BuildRows`)
  **plus** `Template`, `ReplicaTemplate`, `TemplateOverrides`, `Tables`, `Dependencies`, so
  [`buildtable-xml.md`](../reference/buildtable-xml.md) largely applies.
- **⚠️ The trench rig is NPC-only.** `Tsec_Trench_AddonSkeleton` is referenced by exactly three
  builders — `TSec_MIS_Blake(184)`, `TSec_CIN_Blake(184)`, `MIS_Y2E4_Wassili_Kropotkine` — and
  **never** by `PLAYER_Template` or `TEAMMATE_Template`. It is wired into characters, not into a
  wearable gear slot. The player-wearable precedents are `Player_Kilt_Addon` and
  `TP_HunterScarf_A_Skeleton`, both of which **are** in `TEAMMATE_Template`.

### INFERRED (new)
- Which `EntityBuilder` field the records live in is not pinned down — `Dependencies`
  (`List<ulong>`) and the `BuildRows` object graph are both candidates. The record shape is
  verified; its *owning field* is not. Getting an ATK XML export of `PLAYER_Template` would settle
  it immediately and is the cheapest next check.
- `Slot` values are mostly small (1–12) but some are large and byte-aligned (2816, 3328, 4864,
  1792 = multiples of 256). Plausibly a packed slot+flags word rather than a plain index.
  Unconfirmed.

### Questions answered / opened
- **Answered — the hierarchy question.** Full chain:
  `EntityBuilder → (Skeleton, 64-bit ClassID, slot) record → add-on Skeleton → inline Reflex3
  constraints`. Raven's instinct was half right: something *does* assign it, but the physics data
  itself is not inherited from anywhere.
- **Answered — is it re-pointable?** Yes in principle: it is a plain 64-bit ID at a fixed offset in
  a fixed-shape record — the same shape as the community's documented hex item swaps — and ATK
  supports XML round-trip on EntityBuilders for GRB, so it need not be done in hex.
- **Answered — parked lead #10** (which property a BuildTable uses to reference a resource) is
  substantially resolved for skeletons: typed reference records inside the `EntityBuilder`. The
  cloth half is still open, but `TP_TACVEST_Walker_Coat_Cloth` and
  `Tsec_IanBlake_Trench_Mcloth_MISSION` both appear as named nodes in the same builders, so the
  same method will find it.
- **Opened — the goal-shaped experiment.** Add (or re-point) a skeleton record in the **player**
  template aiming at a physics-carrying add-on rig, copying the kilt/scarf entries as the pattern.
  That is the first end-to-end test of route 2B.
- **Opened — `data_inspect.py` mis-parses large EntityBuilder containers.** On
  `TEAMMATE_Template.data` (5.65 MB payload, 173 file blocks) its resource-record walker desyncs
  after the first resource and reports a garbage name and an impossible ClassID
  (`11812857376716750848`). Harmless here — it did surface the `PLAYER_SkelAddons` string — but the
  walker needs a bounds/sanity check.
- **Unchanged:** whether a modified skeleton or builder actually loads is still untested, and
  inherits the shadow-copy and hang-on-load hazards from the cloth work.

### Docs written this session
Updated: [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) (new
"The layer above" section — how the reference was found, the record format, the validation, two
build sheets, the full chain, and the NPC-only caveat on the trench rig),
[`meta/next-session.md`](next-session.md), [`tools/README.md`](../tools/README.md). New:
[`tools/entity_skeletons.py`](../tools/entity_skeletons.py) — prints a character's or item's
skeleton build sheet with physics sizes.

---

## Entry — 2026-08-14 (third) — The Reflex3 constraint blob is DECODED

### What I did
Took the open lead from this morning's entry ("finish the blob decode"). Rather than eyeball hex,
used structural detectors: a 4×4-affine validator (orthonormal 3×3 + `(0,0,0,1)` bottom row), a
type-byte survey across every blob, and an exact-consumption walk as the acid test. Corpus = **205
unique non-empty blobs** (the earlier "512" counted shadow duplicates across forges; 205 is the
distinct count). **Read-only throughout.**

### VERIFIED (new)
- **Blob grammar:**
  `blob := u32 magic 0x12341234 | u32 version 3012000 | record*`, and
  `record := u8 type | u8×(H−1) header | M × 64-byte 4×4 affine | tail`.
- **`H` and `M` are constant per type.** Every blob's first record is unambiguous (starts at byte
  8), giving 205 independent samples — **the vote was unanimous for all nine types**:
  H = 9 for types 5/6/7/19/20/21/24, **10** for type 9, **5** for type 23; M = 4 for most,
  **5** for type 21, **1** for type 23.
- **The type byte is genuinely the constraint type.** Three of the nine observed values land
  exactly on ATK's `Reflex3ConstraintTypeRegistry`: **6 = HingeVector, 7 = LookAt, 9 = Orientation**.
  The other six (5, 19, 20, 21, 23, 24) are types GRB uses that ATK never modelled.
- **Acid test: the walk consumes 204 of 205 blobs EXACTLY** — landing on the final byte with
  nothing left over.
- **The matrices are 4×4 row-major affines** — orthonormal 3×3, translation in column 3, bottom row
  `(0,0,0,1)`. The first probe missed most of them because it wrongly demanded zero translation.
- **Type 21 is the physics record, decoded field by field and validated over all 1,354 in the
  game:** `tail := u8×3 flags | { u8 gate ; if gate: f32 lo, f32 hi }* | f32×9 params`.
  - **`param[4]` == 9.8 in 1,344/1,354 (99.3 %)** → `Reflex3Physics.Gravity`, whose ATK default is
    `9.8f`. `param[5]`/`param[6]` == 1.0 in 1,344/1,338; `param[7]`/`param[8]` == 0.0 in
    1,353/1,349; `param[0]` == 0.2 in 1,096; `param[2]` takes 0.95/0.98 — damping-shaped.
  - **The limits are radians.** Values include exactly `−1.5708` (−π/2) and `3.1416` (π), the range
    is `[−π, +π]`, and the **median |limit| is 15.00°**. 44 % of pairs are symmetric.
  - Gate counts: **2 pairs in 1,262 records**, 1 in 72, 0 in 20 — matching the bool-gated model.
- **Real readings.** `Player_Kilt_Addon` = one bone swinging **±15° and ±5°**, gravity 9.8, damping
  0.2, 394/394 bytes accounted. `Tsec_Trench_AddonSkeleton` = **48 records — 36 HingeVector, 2
  Orientation, 10 Physics** — the physics bones limited −20°→0° and 0°→+20° (panels hinging fore and
  aft), 43,494/43,494 bytes accounted.
- **Correction to this morning's entry:** the "constant 9-byte record preamble" is really
  `u8 type + 8 more header bytes`, and it is **not** constant — type 9 uses 10 and type 23 uses 5.
  The earlier claim came from sampling only types whose H happens to be 9.

### INFERRED (new)
- The 8 bytes after the type byte are high-entropy and read most naturally as a **bone-name hash**.
  **Not checked** against a real bone hash from the same skeleton — that is the next cheap test.
- `param[0]` ≈ damping, `param[1]` ≈ stiffness, `param[2]` ≈ a damping coefficient (0.95/0.98 are
  the classic values). Shape-guesses from value distributions, not confirmed.
- Record boundaries for types other than 21/23 come from a forward-scan heuristic. It yields exact
  *total* consumption, which is good evidence, but individual boundaries are not independently
  verified, and those types' tails (hundreds to thousands of bytes) are undecoded.

### Questions answered / opened
- **Answered — the blob is readable.** GRB's per-bone physics can now be inspected in engineering
  units: which constraint type, how many bones, what angular limits in degrees, what gravity.
- **Opened — the write side.** Reading is done; nothing here has been *written* back yet, and the
  hang-on-load and forge-shadow hazards from the cloth work all still apply to skeletons.
- **Opened — confirm the bone hash**, then constraint records can be tied to named bones, which is
  what a rebind ultimately needs.
- **Opened — decode the non-21 tails**, especially type 9 (Orientation, 1,400 records — the most
  common in the game) and type 6 (HingeVector, 472 — 36 of them in the trench coat alone).

### Docs written this session
New: [`tools/reflex3.py`](../tools/reflex3.py) — decodes a skeleton's constraints and prints swing
limits in degrees, gravity and damping. Updated:
[`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) (full grammar,
the type/H/M table, the type-21 field table with per-field evidence counts, sample output),
[`tools/README.md`](../tools/README.md), [`meta/next-session.md`](next-session.md).

---

## Entry — 2026-08-14 (fourth) — CONFIRMED: the record head is `BoneID | ParentBoneID`, and bone names are CRC32

### What I did
Closed the one item the previous entry left marked *inferred*. Four independent lines of evidence,
then a fix to the one type that didn't fit. **Read-only throughout.**

### VERIFIED (new)
- **ATK settles the shape.** `Reflex3BoneInfo` is
  `{ uint BoneID; uint ParentBoneID; Matrix4x4 InitTransform }` and `Bone.Name` is a `uint32` —
  exactly the "8 bytes then a 64-byte matrix" observed in the blob. The first matrix in every record
  is `InitTransform`.
- **Bone names are `CRC32(exact-case name)` — 9 of 9.** GRB bakes the hash into its collider names
  (`TP_WalkerCoat_Ragdoll_LeftForeArm_2310617728`), so they are self-verifying. All nine
  (`Head`, `Neck`, `LeftArm`, `LeftForeArm`, `LeftHand`, `LeftShoulder`, `RightArm`, `RightForeArm`,
  `RightHand`) matched plain CRC32. **crc32-lower, crc32-upper, CRC-32/BZIP2 and no-final-xor each
  matched 0 of 9.**
- **`Bone.Name` sits 4 bytes after the `Bone` class hash (`2507411529`)** in a Skeleton payload —
  found by scanning candidate offsets and taking the one that resolves the constraint IDs.
  `Player_Kilt_Addon`: **1/1** BoneID and **1/1** ParentBoneID. `Tsec_Herzog_Hair_Skeleton`:
  **28/28 and 28/28**.
- **Game-wide, by record type:** BoneID resolves **100.0 %** for types 7, 9, 19, 20, 21, 24;
  **99.8 %** for type 6; **96.2 %** for type 5. **≈99.7 % overall (3,850-ish of 3,860)** against a
  **0.000 %** null control — random `uint32`s never hit the 1,274-hash bone-name set.
- **Type 9 explained.** It initially scored **0 %** — because its bone IDs sit at header offset **+1**,
  behind one extra constant `0x01` byte. At +1 it scores **100.0 % / 99.9 %**. That single byte is
  precisely why type 9's header is 10 bytes while every other type's is 9. The anomaly and the fix
  are the same fact.
- **The decode produces authored-looking data.** `Tsec_Herzog_Hair_Skeleton`'s records form
  **bone chains** — each record's `ParentBoneID` is the previous record's `BoneID` — and down each
  4-bone strand the swing limits **widen** (±10° → ±15° → ±20° → ±25°) while damping **falls**
  (0.4 → 0.3 → 0.2 → 0.1), then reset when a new strand starts. Stiff at the root, floppy at the
  tip: that is how an animator authors hair, and it is much stronger evidence than byte statistics.
- Across all types, 364/3,655 consecutive record pairs chain (10 %) — high within hair/strand rigs,
  low in rigs whose bones hang in parallel.

### INFERRED (new)
- The earlier "body-skeleton" explanation for the missing 36 % was **wrong** — only 1 of 1,403
  misses resolved in a body/reflex rig. The real cause was the type-9 offset, now fixed.
- `param[0]` and `param[3]` behave like damping terms (they vary smoothly down a hair strand), but
  the naming is still a shape-guess.
- `RBTYPE_LEFTFOREARM` exists as a string inside `AnvilToolkit.dll` — a rigid-body type enum,
  presumably the ragdoll capsule taxonomy. Not pursued; noted because it is the only ragdoll-shaped
  identifier found in the toolkit.

### Questions answered / opened
- **Answered — the record head is `BoneID | ParentBoneID`, both CRC32 of the bone name.** Constraints
  can now be tied to named bones, which is what a rebind needs.
- **Opened — a bone-name dictionary.** ATK embeds `AnvilToolkit.Resources.hashes.hl` (a hash→string
  table) and exposes `Name.GetHashedString()`. Extracting it would turn every hash in the tooling
  into a readable bone name. Not attempted — it is an embedded .NET resource, not a loose file.
- **Unchanged:** tails for types other than 21/23 are undecoded, and nothing is written back yet.

### Docs written this session
Updated: [`tools/reflex3.py`](../tools/reflex3.py) (extracts BoneID/ParentBoneID incl. the type-9
offset, reads the skeleton's real bone list, flags which constraints resolve),
[`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) (record head in
the grammar, the CRC32 proof, the per-type resolution table, the hair-strand walkthrough),
[`tools/README.md`](../tools/README.md), [`meta/next-session.md`](next-session.md).

---

## Entry — 2026-08-14 (fifth) — Extracted ATK's hash→name dictionary; bone names resolve

### What I did
Took the "cheap win" flagged in the previous entry: get `AnvilToolkit.Resources.hashes.hl` out of
ATK and use it to turn Reflex3 bone hashes into names. **Read-only on the toolkit.**

### VERIFIED (new)
- **Format, from ATK's `HashedData.CheckStrings()`:** `hashes.hl` is an embedded, **Fast-LZMA2**
  compressed **plain-text list, one name per line**. ATK decompresses it by P/Invoking
  `Libs/fast-lzma2.dll` (`FL2_findDecompressedSize` + `FL2_decompressMt`) and keys it by `CRC32`
  of each line **plus its lower- and upper-case forms** — which is why a name can resolve under
  three different hashes.
- **Extracted: 1,294,015 B compressed → 6,610,946 B → 276,087 names.** Two independent routes agree
  **byte-for-byte**: a C# `System.Reflection.Metadata` reader (exact, via the ManifestResource
  table) and a pure-Python scan of the PE's Resources data directory. The Python one is what ships.
- **Coverage against GRB is partial and its shape is informative.** The list targets ATK's primary
  games (the Assassin's Creed line): **51 of 1,274** GRB skeleton-declared bone hashes resolve
  (4 %), and **none** of the Reflex3 constraint bones themselves. But the ones that resolve are
  exactly the **attachment points**:
  - `Tsec_Trench_AddonSkeleton` → parent **`Spine2`**
  - `TP_HunterScarf_A_Skeleton` (5 records) → parent **`Spine2`**
  - `Watch_Skeleton` → parent **`LeftForeArm`**

  A coat and a scarf hanging off the spine, a watch off the left forearm. Anatomically correct, and
  an **end-to-end check on the whole chain** — forge → skeleton → constraint record → bone hash →
  name.
- The unresolved hashes are each rig's *own* invented bones (coat panels, hair strands). Only a
  GRB-specific name source would cover those; ATK's dictionary never will.

### INFERRED (new)
- Nothing material. The one judgement call: the extractor identifies the dictionary by
  *decompressing candidates and checking the output is a newline-separated ASCII list*, because no
  ranking heuristic survived a 14 MB resource directory — random bytes in the metadata tables make
  `FL2_findDecompressedSize` report plausible sizes, and the real blob ranked 69th by size. The
  exhaustive check is slower (~108 s) but deterministic.

### Questions answered / opened
- **Answered — the hash dictionary is obtainable**, and bone names resolve for the standard biped.
- **Opened — a GRB-specific name list.** Every dangle bone in the game is currently a bare number.
  Anything that yields real GRB bone-name strings (an ATK GLB skeleton export, a modder's Blender
  file, an animation-side resource) would fill the gap; the CRC32 is trivial to invert once the
  candidate string exists.
- **Unchanged:** tails for types other than 21/23 are undecoded, and nothing is written back.

### Docs written this session
New: [`tools/atk_hashes.py`](../tools/atk_hashes.py) — extracts and decompresses the dictionary from
a local ATK install. The dictionary itself is **not committed** (it is ATK's data). Updated:
[`tools/reflex3.py`](../tools/reflex3.py) (`--names` flag), [`tools/README.md`](../tools/README.md),
[`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md),
[`meta/next-session.md`](next-session.md).

---

## Entry — 2026-08-14 (sixth) — GRB-specific bone names recovered from their hashes

### What I did
ATK's dictionary only covers its Assassin's Creed lineage (4 % of GRB's bone hashes), so I went
looking for a GRB source. Two approaches: **harvest** literal strings and CRC32-match them, then
**generate** candidates from the grammar the harvest revealed. Crucially, I also ran a **null
experiment** to measure how many "hits" brute force produces by chance. **Read-only throughout.**

### VERIFIED (new)
- **Targets:** 2,491 distinct bone hashes across all 205 physics-carrying skeletons — 2,484
  declared in bone lists, 649 referenced by Reflex3 constraints.
- **Harvest sources:** `GRB.exe` (536 MB → ~892,000 strings), all **370,259** forge entry names, and
  every string inside a skeleton payload (32,305). Matching those literally resolved **63** hashes
  and, more importantly, exposed the naming grammar.
- **⚠️ Measured false-positive rate.** Replaying the generator against **2,491 random hashes**
  produced **20 spurious "hits" per 18.7 M candidates**. Generated matches are therefore worthless
  on their own — a fact that changed how the whole result is reported.
- **Three independent evidence types**, and only names carrying at least one are shipped:
  - **`literal` (70)** — read verbatim from GRB.exe / a forge entry name / a skeleton payload.
  - **`family` (51)** — member of a numbered run of ≥3 (`T_Zipper01`…`T_Zipper07`,
    `T_Strap01`…`06`). Per stem we test ~24 variants at P≈1.4 × 10⁻⁵; a six-long run is not chance.
  - **`context` (16)** — the name's distinctive token matches a skeleton that *uses* that hash:
    `RFX_Watch` and `T_Watch` in **`Watch_Skeleton`**, `T_Scarf` in **`TPri_CIN_Hawkins_Scarf`**,
    `RFX_BackPack`/`T_BackPack` in backpack rigs, `DRN_UGV_Goliath-Rig-{FL,FR,BL,BR}` in
    **`DRN_UGV_Goliath`**. This evidence is independent of the hash entirely.
- **93 isolated generated hits were discarded** as probable collisions — consistent with the
  measured null rate.
- **Result: 126 names, 43 of them Reflex3 physics bones** →
  [`reference/grb-bone-names.tsv`](../reference/grb-bone-names.tsv), with the evidence tier recorded
  per row.
- **The naming grammar, which is the more reusable finding:**
  - **`RFX_`** = **Reflex — the physics bones** (`RFX_LeftShoulderRoll`, `RFX_Watch`, `RFX_BackPack`)
  - `T_` = targets/attachment points (`T_Strap01…06`, `T_Zipper01…07`, `T_Scarf`)
  - `L_` = link/no-roll helpers (`L_LeftArmNoRoll`, `L_NeckNoRoll`)
  - `Prop_` = prop attach points; `Reflex_<bone>_Sphere` = collision primitives
  - unprefixed = standard biped (`Hips`, `Spine2`, `LeftForeArm`, `RightHandRing2`)
- `RBTYPE_LEFTFOREARM` in `AnvilToolkit.dll` (noted last entry) fits this scheme as a rigid-body
  type enum, not a bone.

### INFERRED (new)
- The `T_` prefix reads as "target" and `RFX_` as "Reflex", from context rather than documentation.
- `rfx_l_topwristctrl_1…7` and `SIM_TORCH02_*` survive on family coherence and are probably real,
  but their exact casing is a guess — the generator tests exact/lower/upper and the lower-case form
  is what hit.

### Questions answered / opened
- **Answered — a GRB bone-name source exists**: GRB.exe's own string table plus the forge entry
  names, and they are enough to recover the grammar even where they don't contain a given name.
- **Opened — the long tail.** 2,365 of 2,491 hashes are still numbers, including most per-garment
  dangle bones (coat panels, hair strands). Nothing searched so far contains them. Remaining ideas:
  an ATK **GLB skeleton export** (ATK names GLB nodes via `GetHashedString`, so an export would only
  echo hashes it already knows — probably a dead end), a modder's original Blender/FBX rig, or an
  animation-side resource that stores track names as strings.
- **Methodological note worth keeping:** any future hash-cracking in this KB should run the null
  experiment first. Without it, this session's 214 raw "hits" would have been reported as fact when
  ~40 % were noise.

### Docs written this session
New: [`reference/grb-bone-names.tsv`](../reference/grb-bone-names.tsv) (126 names with per-row
evidence). Updated: [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)
(method, the null-run caveat, the evidence table, the naming grammar),
[`tools/reflex3.py`](../tools/reflex3.py) (`--names` now also accepts the TSV),
[`tools/README.md`](../tools/README.md), [`meta/next-session.md`](next-session.md).

## Entry — 2026-08-23 — Tier 1 Imports crowdfund history; the two funding systems

### What I did
Not a game-file session. Documented the **funding and distribution system** behind a large slice of
the mod corpus, because folder names in [`examples/mod-catalog.md`](../examples/mod-catalog.md)
(`CFLIONNESS_*`, `acostabisonbattlebelt_*`, `AKM_KYPK`, `Kalashnikova_SR1`, `SA58`) are crowdfund
output and nothing here explained what that meant. Read *Tier 1 Imports* (guild `1302392670181916722`)
through the Discord bridge on the maintainer's account: `#announcements` end to end (94 messages, 2024-12-03 →
2026-08-19), `#crowdfund-projects`, the 11 readable `*-confirmed` channels, `#kingslayer-polls`, and
guild search on "buy-in" / "crowdfund project" / "unconfirmed". New doc:
[`reference/crowdfund-history.md`](../reference/crowdfund-history.md).

### VERIFIED (new)
- **Two systems, changeover dateable to 2025-07-29.** System 1 ("buy-in", 2024-11 → 2025-07):
  variable price set per project as a *share of the modder's commission* ($60 gun / 12 people / $5
  each — msg `1302780729121570906`), opt in by voting in `#crowdfund-votes`, manual channel adds.
  System 2 ("the reaction-role system's way", 2025-07-29 →): flat $10 minimum, 👍 reaction grants a
  `<Name> unconfirmed` role, supporting the project swaps it for `<Name>` plus the `-confirmed` channel and the
  permanent **Supporter** role.
- **The changeover was never announced.** `#announcements` was read in full and contains no post
  describing it; the new channel and post format simply appeared.
- **Reaction-role automation is T1 Carl** (`235148962103951360`), the sole bot reactor on every
  crowdfund post — which also means every raw 👍 count is inflated by exactly one.
- **Per-project roles are public on the profile**, and the community polices "unconfirmed" tags
  socially (msgs `1441914698940284990`, `1432329575764856934`, `1442081888226246750`). This replaced
  System 1's only lever, which was threatening bans (msg `1313256555994681406`).
- **Tier naming changed twice.** The crowdfund reward was "Tier 1 Armory" (Mar 2025) → "Tier 2"
  (May 2025) → **Supporter**; the earned role became **Kingslayer** by poll on 2026-03-24, 149 votes
  (msg `1485007498162475028`). Pre-mid-2025 "T1 Armory" references mean today's supporter armoury.
- **`#crowdfund-projects` does not keep its history** — it holds six posts, oldest 2026-04-12;
  `before=`/`around=` return nothing past that, and ~20 `@everyone` links into it are dead.
  **Corrected later the same day:** I first wrote that CYBERSAMI and Heavy Metal were *deleted*
  between 08-19 and 08-23 and called it observed. It was not — a `limit=4` query mistaken for the
  channel's contents. Both are still posted. No deletion has been observed; the mechanism (rolling
  removal vs. a one-off purge) is **unestablished**, and two of the six are months past their end
  date and still up. Caught only because `tools/refresh.py` re-read the board with a real limit —
  a reminder that a query bound is not a measurement.
- **Release votes are readable and are a hard floor on paid membership** (only payers can see the
  channel). 11 measured: 1,118 votes total, range 48–275. **7 of 11 voted to stay supporter-only** —
  i.e. roughly two thirds of crowdfunded work never reaches Nexus, which is the answer to "why can't
  I find this mod publicly".
  **⚠️ Superseded 2026-08-30 — the generalisation was backwards.** The 11 measurements stand; the
  inference from them does not. A destination sweep across 45 of 57 found **two thirds reaching the
  public**, not two thirds staying private. The 11 are the crowdfunds this one account backed, all
  from a five-month window in the era that keeps the most behind the supporter role. See that day's
  entry.
- **Backer base is wide and shallow.** Exact reactor lists for all six posted crowdfunds: **812
  distinct humans, 1,318 sign-ups, 67.9% backed only one**, and just 14 people are on all six.

### INFERRED (new)
- The **March 2025 leak** ("an edgelord tried to leak buy in mods", msg `1352106850715308134`; buy-ins
  halted same day, msg `1351884110330859531`) plausibly drove the move to auditable per-project roles.
  Adjacent in time and theme; **no message states the causal link.** Flagged as hypothesis in the doc.
- System 1 item #12 (SC Wolves / Wolves Overhaul) may be the same project as #10 (Shadow Rusher) —
  Modder C linked the Shadow Rusher channel while naming it "SC Wolves".

### Questions answered / opened
- ✅ What the two systems were, and exactly how each worked.
- ✅ Provenance for the `CF*`-prefixed corpus folders.
- ❌ **How many System 1 crowdfunds existed** — 23 recovered, true count higher.
  `#crowdfund-projects-legacy` and `#crowdfund-votes` (`1303906293219856477`) both return `forbidden`.
- ❌ **Eight System 2 crowdfunds cannot be named** — post deleted, channel invisible. Anyone holding
  those roles could name them instantly, since the role name *is* the crowdfund name.
- ❌ Release split across all 55 — only 11 measurable from this account.

### Follow-up (same day) — The Bivouac, and a name recovered from outside
- **Tier 1 grew out of The Bivouac** (guild `981599102523539466`), a GRB modding community running
  since mid-2022. **Verified:** T1 founded 2024-11-02; the Bivouac's ownership transfers to
  a new owner 2024-11-06 (msg `1303731106599796817`); T1's co-creator posts an invite into the
  Bivouac's own chat 2024-11-08 (msg `1304532626023120966`) and is not removed for it; Modder M routes
  Bivouac members to T1 for crowdfunds 2024-11-23 (msg `1309919966497214525`). The Bivouac is now
  largely inactive (msg `1503318552331948113`).
- **The structural difference is the funding model, and it is still visible in the channel lists.**
  The Bivouac runs commissions — `#request-commission`, `#commission-guidelines` — one person paying
  one modder. T1 was built on day one to split that cost across many. **Inferred / unresolved:**
  whether T1 was a deliberate *split*. Founding, handover and recruitment fall inside one week, but
  no message states a cause and the recruitment was public and tolerated.
- **Method worth reusing: adjacent communities remember what a self-deleting channel does not.**
  Crowdfund #28, unnamed since its post was lost, was recovered by searching *The Bivouac* — a member
  there listing what was live on 2025-09-24: *"the Metal Gear Solid/XOF and the Steyr Crowdfund"*
  (msg `1420518885261836368`). Eight crowdfunds remain unnamed; the same trick may reach some of them.

### Docs written this session
New: [`reference/crowdfund-history.md`](../reference/crowdfund-history.md). Updated:
[`README.md`](../README.md) (link).

Also published the live panel — **[dataterminals/t1-crowdfunds](https://github.com/dataterminals/t1-crowdfunds)**
→ <https://dataterminals.github.io/t1-crowdfunds/> — which renders this dataset and carries
`tools/refresh.py` to re-pull sign-ups and backer overlap from the bridge. The narrative stays here;
the panel is the living view of it.

## Entry — 2026-08-24 — Naming the lost crowdfunds; how a deleted channel still talks

### What I did
Follow-up to the 2026-08-23 crowdfund work. Eight catalogue entries had `"name": null` because the
crowdfund post was deleted and `#crowdfund-projects` is invisible from a member account. **Five of
the eight are now named**, plus a sixth in System 1, plus two name corrections to entries that were
never flagged as doubtful. Everything below is from *Tier 1 Imports* (`1302392670181916722`) and
*The Bivouac* (`981599102523539466`) through the bridge on the maintainer's account. Updated:
[`reference/crowdfund-history.md`](../reference/crowdfund-history.md).

### VERIFIED (new)
- **The five unnamed System 2 crowdfunds.** #39 **Recce** (Modder L), #40 **Blackbird** (Modder O),
  #41 **Cold Ops Carbonara** (Modder K), #42 **Step Brothers in Arms** (Modder M **+ Modder R** —
  the first two-creator crowdfund on record), #46 **Forgotten Weapons** (Modder L). Each is a third
  party naming the project while it ran; #40, #41, #42 and #46 are additionally bound to their own
  post id by someone posting that link beside the name. Full citations in §4 of the write-up.
- **#8 is the GZW (Gray Zone Warfare) gear pack.** Modder E calls it *"my gzw project"*
  (msg `1320189637448433747`). **Inferred (strong):** #6 and #8 are therefore the same crowdfund
  counted twice — Modder B lists exactly three open buy-ins on 2024-12-18 including *"the latest gzw
  assortment"* (msg `1318754880512327691`), six days after #8's announcement, with no fourth project
  running. Era 1 is now **23 rows, 22 distinct**.
- **#26 is "To the Moon", not "White Moon".** The announcement says *"Some beautiful White Moon
  assets"* (msg `1407147347590250516`) and an earlier pass read the vendor as the project name.
  **White Moon Studio is an asset seller** (msg `1327944649083584522`). The channel pair, the role
  and every member reference say *To the Moon* — including one that links #26's own post id
  (msg `1409099156320161794`). A caution for this whole file: an announcement's phrasing is not
  always the crowdfund's name.
- **#43 is "Crye Babies", not "Crye Baby"** — the singular came from the attachment filename
  `CRYE_BABY.png`; Modder B's own release header is *"CRYE BABIES SUPPORTER RELEASE"*
  (msg `1487141790770532525`).
- **#2's creator is Modder E, not Modder B.** The announcement names no modder; the release
  announcement does — *"The Alex Crowdfund by the legendary [Modder E] is now live on nexus"*
  (msg `1320181570610659340`). #33's creator is Modder O and #34's is Modder L, both now cited.
- **The deletions are real, and this time actually probed.** Resolving the five dead post links by
  URL returns the channel's *oldest surviving* message every time — a fetch falling through to the
  channel floor, not a paging limit. They are absent from the search index too. This is the check
  the 2026-08-23 `limit=4` mistake should have had.
- **Only two GRB communities are readable from this account.** All 85 guilds were enumerated by
  channel listing: Tier 1 Imports and The Bivouac, and the Bivouac mentions no 2026 crowdfund. The
  "ask an adjacent community" method that named #28 is **exhausted, not untried** — worth stating so
  nobody re-runs it hoping.

### Method (new, reusable)
- **Author-scoped search beats keyword search in a bot-heavy guild.** `content=crowdfund` returns
  hundreds of Carl-bot autoresponses a month; the same query scoped to the five or six people who
  answer *"what's live"* returns almost nothing but the enumerations. One such message named three
  crowdfunds at once.
- **Search a post's own URL** to find every message that ever pointed at it. A deleted post keeps a
  stable id, so this attaches a name to a *specific* crowdfund instead of to a date.
- **Discord's search index covers forwarded-message snapshots.** A forward carries the original's
  full text and stays searchable after the original is deleted — while the bridge renders it as
  empty content, so it is invisible unless you search for words it does not appear to contain.
  Pairing a fixed stem with a candidate word turns the six forwards in Tier 1 into an oracle. All
  six resolved to already-named crowdfunds, so it named nothing new, but it is the only known route
  to a deleted post's verbatim text.
- **Forum thread names are indexed as well** — a URL-only message matched words that appear only in
  its thread's title.
- **Announcement GIFs and title cards are the puzzle, not decoration.** "Time for some cold pasta" →
  Cold Ops Carbonara; a *let's do this team* GIF → a two-modder crowdfund; an **FW** monogram →
  Forgotten Weapons. Useful for generating a hypothesis, never sufficient to confirm one — each was
  only accepted once a member had written the name down.

### Questions answered / opened
- ✅ All 32 System 2 crowdfunds are now named.
- ❌ **#3 and #7 remain unnamed** (System 1, both announced without a name and never named in public
  chat). #7 is missing from Modder B's own open-buy-ins list six days after its announcement, so it
  may have collapsed early — one crowdfund is described doing exactly that that month.
- ❌ How many System 1 crowdfunds existed. Unchanged: the legacy channels are `forbidden` and at
  least one project channel is deleted outright (`1309056687801503805` now 404s).
- 🆕 **The cheapest possible fix for all of this is a guild role-list read.** The role name *is* the
  crowdfund name, and the Discord client caches every guild role including ones the account does not
  hold — the bridge already reads that store for mention resolution but exposes no endpoint for the
  snapshot. Caveat: at least one crowdfund role has since been deleted (#39's, `1466647776396836874`,
  renders unresolved), so it would not be a complete answer for closed projects.

### Docs written this session
Updated: [`reference/crowdfund-history.md`](../reference/crowdfund-history.md) (§1 counts, §4 both
tables plus a naming-provenance block, §5 and §7 coverage caveat, §7 rewritten),
[`meta/next-session.md`](next-session.md). The panel repo
**[dataterminals/t1-crowdfunds](https://github.com/dataterminals/t1-crowdfunds)** was left untouched
and now lags this file by six names and two corrections — see next-session.

## Entry — 2026-08-25 — Crowdfund #56 caught live, and what a first-hour sample actually measures

### What I did
Short session. A new crowdfund went up while we were working on the previous entry, so it is in the
catalogue from the day it was posted rather than reconstructed later — the first one that has been.
Also fixed a statistic that the seventh post quietly broke.

### VERIFIED (new)
- **#56 — Flash Point**, Modder O, posted **2026-08-25T06:52Z** (post `1541701813349253190`,
  `@everyone` msg `1541702858146320394`, *"Another [Modder O] Masterclass"*). Spiritus Systems LV-119
  and an FN Five-Seven MK3. Modder O's **third** crowdfund after Dual Sig (#33) and Blackbird (#40).
- **Board snapshot 2026-08-25T07:12Z, seven live posts:** Rangers Lead The Way 399, GWOT Classics
  321, CYBERSAMI 200, Heavy Metal 176, Pastaslov 134, Dealer's Choice 126, Flash Point 11.
  **837 distinct people, 1,367 sign-ups.**
- **The wide-and-shallow finding is stable, not a fluke of one read.** 67.9 % backed exactly one
  crowdfund across six posts on 08-23, and **67.9 %** across seven posts on 08-25 — a seventh
  crowdfund and 25 more people, same figure to a decimal. Only 5 people of 837 are on all seven.
- **Creator concentration, recomputed.** Modder B has run **14 of the 56** — a quarter of every
  crowdfund the server has held — and it is **7 in each era**, so the share survived the changeover
  rather than being a legacy of the early days. ⚠️ The previous text said *"~14 of the 32 System 2
  projects (~29 %)"*, which put the all-era numerator against the era-2 denominator. Corrected.
- **Cadence is unchanged across the system change:** System 1 ≥2.5/mo (22 distinct over ~9 months),
  System 2 2.6/mo (33 over ~13 months). Everything about the funding model changed; the rate did not.

### INFERRED (new) — and the measurement trap it exposed
- **A crowdfund's first hour recruits nobody.** Flash Point was 20 minutes old when read, and
  **10 of its first 11 backers already back at least one other live crowdfund** — the exact inverse
  of the 46–55 % fresh-backer share the mature crowdfunds show. Reading that as "this crowdfund
  isn't recruiting" would be wrong: it is a **sampling-order artefact**. The people watching the
  board when a post lands are the regulars; fresh backers arrive over the following weeks.
- This was not hypothetical — `tools/refresh.py` picks the *newest* crowdfund for the panel's
  new-blood figure, so it selected Flash Point and would have rendered **"0 of Flash Point's 9
  backers appear on none of the other 6 — each crowdfund recruits largely fresh"**, a sentence that
  states the opposite of its own evidence. Fixed at the source: the script now **skips any crowdfund
  less than seven days old** and logs which it skipped and why. It picked GWOT Classics (45 days,
  149 of 321 fresh). Same family of error as the `limit=4` mistake — a number that is technically
  correct and answers a different question than the prose around it.

### Questions answered / opened
- ✅ #56 named and dated at source.
- 🆕 **Hidden channel names may be reachable.** A ShowHiddenChannels-type plugin was enabled mid-
  session so locked channels appear in the client's sidebar. It does **not** reach the bridge:
  `GuildChannelStore.getChannels` still returns the same 50 accessible channels, and reads on hidden
  channels still fail the client-side permission gate. But **the client demonstrably holds their
  names** — `#heavy-metal` and `#pastaslov` render as names inside crowdfund posts and neither is
  accessible from this account. Two routes remain: `current_view` is **ungated** and returns the
  full channel object for whatever is on screen (one channel per click), or a few sidebar
  screenshots. Worth pursuing: an era-1 project channel's *name* is a crowdfund name, which is the
  standing open question for #3 and #7.

### Follow-up (same day) — the access ask was declined, and what replaces it
- **Read-only access to the paid channels is closed.** The minimal role — zero guild-level
  permissions, `View Channel` + `Read Message History`, `*-confirmed` channels only, explicitly not
  the confirmation channels, read-once sufficient, export offered as an alternative — was put to **two
  staff members and turned down**. Recorded in [`next-session.md`](next-session.md) as
  **do not re-pitch**. The **turnout** column is therefore fixed at 11 of 56 permanently.
- **Destination is a different question, and it is reachable.** Where a crowdfund's output *landed*
  leaks into public chat, `#supporter-armory` (readable) and Nexus. Probed the same day and it
  returns outcomes for crowdfunds well outside the 11, including **System 1**, where there is no
  vote data at all: To the Moon → supporters (msg `1422746736690200616`), Commando Diving Drysuit →
  supporters (`1413651144026099755`), Vulcan/Malyuk → public (`1478138630139543864`), Cold Ops
  Carbonara → public (`1507031310512685106`). Validated against a known answer: Tip of the Spear →
  public (`1498457981350842450`) matches the vote we can read.
- ⚠️ **Keep destination and turnout in separate columns.** Destination is broader and weaker, it is
  not always what the vote said (the vote is sometimes scoped to part of a project), and **the
  source has to be weighted** — a member's *"I guess it was voted to not go public"* about Snake
  Eater (`1532273474637135975`) is flatly wrong, and only detectable as wrong because that vote
  happens to be readable. On an unreadable crowdfund it would have been recorded as fact.
- **Asking one modder about their own crowdfund is not the ask that was declined.** Different
  question, different people, no permissions involved.

### Docs written this session
Updated: [`reference/crowdfund-history.md`](../reference/crowdfund-history.md) (§1, §4 catalogue,
§5 sign-ups / overlap / cadence / creator concentration, §7 counts and open question 4),
[`meta/next-session.md`](next-session.md), and in the panel repo `data/crowdfunds.json` plus
`tools/refresh.py`.

## Entry — 2026-08-30 — The destination sweep, and a headline claim that was backwards

### What I did
Ran the destination sweep proposed after the access refusal: for each of the 57 crowdfunds, harvest
every message naming it from channels this account already reads — public chat, `#mod-releases`,
`#supporter-armory`, and Nexus links posted by the creators — and work out **where its output
landed**. Machine-tagged the evidence, judged every row by hand. New doc:
[`meta/crowdfund-asks.md`](crowdfund-asks.md) was written the same day (the two ask-lists).

### VERIFIED (new)
- **Destination is now known for 45 of 57**, up from 11. **30 public, 13 supporters, 2 private**;
  8 still open on the board; 4 unknown (#3, #7, #10, #16). Every row is a named person saying where
  a named crowdfund went, cited by message id in `data/crowdfunds.json`.
- **⚠️ The "two thirds stay private" claim was backwards.** The 2026-08-23 entry generalised
  *7 of 11 voted supporter-only* into *"roughly two thirds of crowdfunded work never reaches
  Nexus"*. Across 45 it is close to the reverse: **two thirds reaches the public.** The 11
  measurements were never wrong — the inference from them was. Annotated in place at that entry
  rather than edited away.
- **Why the 11 misled, which is the reusable part.** They are the crowdfunds *this one account
  backed*, all from 2025-09 → 2026-01. That is a narrow window **and** the wrong era. This is the
  first time the 11-of-57 caveat has actually caught something, which is a good argument for having
  stated it twice.
- **The two eras behave differently, and that is the real finding.** System 1: **79 % public**
  (15/2/2 of 19 decided). System 2: **58 % public** (15/11 of 26). System 2 keeps roughly twice as
  much behind the supporter role. Coherent with §3: once supporting *any* crowdfund grants a
  permanent role with a standing armoury attached, "supporters" stops meaning locked away and starts
  meaning the reward that makes the role worth holding, so voting that way costs a backer less.
- **#45 Wolf Pack's creator is Modder O** — three Nexus mods posted in a row with *"thank everyone
  in wolfpack!"* (msg `1502850378373271692`). The catalogue had no creator for it. That makes five
  crowdfunds for Modder O, level with Modder L.
- **#6/#8 GZW stayed private for a stated reason:** *"GZW stuff … was kept private due to legal
  reason"* (msg `1541641511165370488`) — which matches §4's copyright note from 2025.

### INFERRED / method
- **Destination is a weaker and different claim than turnout, and the data says which.** New field
  `destination {where, confidence, src, note}`, deliberately **separate** from `release`.
  `confidence` is `vote` (11, read in the channel), `strong` (24, creator or moderator said so) or
  `moderate` (10, members only). The panel renders a **solid** pill for a read vote and a **dashed**
  one for a reconstruction — they must not look alike.
  - ⚠️ Caught while wiring that up: two entries (#1, #6) carried a `release` value reconstructed
    from chat *before* this field existed, so keying the solid pill on `release` would have claimed
    a vote nobody ever read. It keys on `vote` now.
- **Public rarely means all of it.** Almost every public crowdfund retained exclusives — Forgotten
  Weapons kept a working RMR back; Snake Eater went public on the sneaking suit while *"a majority
  of the items … were exclusive to those that supported it"* (msg `1532274964785266778`).
- **Search keys, not catalogue names.** Discord ANDs the tokens in `content`, so a full name like
  *"Shadow Rusher outfit"* matches almost nothing. The first sweep returned zero hits for several
  crowdfunds purely because of that; each needs a short distinctive key.
- **The failure mode this had to dodge**, recorded because it will recur: a member writing *"I guess
  it was voted to not go public"* about Snake Eater (msg `1532273474637135975`) is flatly wrong, and
  the only reason that is detectable is that Snake Eater is one of the readable 11. On any of the
  other 46 it would have gone in as fact. Ordinary words make it worse — `Steyr`, `Recce`, `WMD`,
  `Warfare` are all common, and a search for `wolf pack` returns the unrelated *Hound Wolf Squad*.

### Questions answered / opened
- ✅ Destination across the catalogue — §7 open question 4, now largely closed.
- ❌ **Turnout stays at 11 and always will**; a tally exists only inside the channel that held the
  vote, and access was declined on 2026-08-25.
- ❌ **#10 Shadow Rusher and #16 Next Generation Ghost's Gear have no destination** and no public
  trace at all. #16 nearly got one in error: a creator's Nexus release post crediting a crowdfund
  role looked like it, but the role's snowflake dates to 2025-05-16 — one day after the **Warfare**
  announcement, not #16's. Both belong on the modder-ask list.

### Docs written this session
New: [`meta/crowdfund-asks.md`](crowdfund-asks.md). Updated:
[`reference/crowdfund-history.md`](../reference/crowdfund-history.md) (§5 gains *Where the mods
actually went*; §7 open question 4 closed), and in the panel repo `data/crowdfunds.json` (the
`destination` field on 45 entries) plus `index.html` (the two-grade pill).

## Entry — 2026-08-30 (second) — A moderator supplied the numbers the declined role would have shown

### What I did
Five days after the read-only role was refused, the user asked a moderator for **the figures**
rather than for **the channels** — explicitly noting that the staff objection had been to channel
privacy, not to the data. He agreed on the spot, said he would *"collect them all manually"*, and 1 h 39 m later
sent a 7 KB text file covering every completed crowdfund. Largest single data drop in the strand.

> **⚠️ Correction, 2026-08-31 — I claimed this file showed signs of being machine-generated. It
> does not, and the reasoning was bad.** The compiler was asked outright and said: *"no I manually
> looked through all the channels and in some cases counted the individual members in the channels
> … then just copied and pasted everything and changed numbers to fit the CF"*, adding that he chose
> *"the harder and non lazy way"* over using AI (msgs `1543794401896038420`, `1543794505105412216`).
> Both of my "tells" have innocent explanations, and I had already seen one of them:
> - `Agent\/07` is **that modder's actual Discord display name**, backslash included — verified against
>   the user record, and printed in this very session hours earlier while resolving creator IDs.
>   It was never JSON escaping.
> - A UTF-8 BOM is what Windows Notepad writes by default. Evidence of nothing.
>
> **The user floated the possibility and I over-confirmed it** rather than testing it — I went
> looking for support and stopped when I found some, which is the same failure as the `limit=4`
> read, in a different costume.
>
> **What survives, and is now better explained.** *Take the tally, never the summary sentence.* His
> actual method — copy-paste a line per crowdfund and edit the numbers into it — is a **better**
> account of the one error than an agent skimming would be: the numbers get edited, the trailing
> sentence gets missed. That is exactly the Blackbird failure, and it means the rule holds for
> human-compiled data too, not just machine-compiled.

### VERIFIED (new)
- **11 of 11 exact.** Every release vote this account can read first-hand appears in the file with
  **both numbers identical** — Lioness 132/143, Snake Eater 59/35/5, Op Chesthair 97/47, and the
  other eight. Nothing needed reconciling, which is why the remaining 29 are carried at the same
  confidence instead of being hedged as one person's recollection. **A free accuracy test on a
  whole batch, from the overlap alone.**
- **Turnout goes from 11 crowdfunds to 40; 1,118 votes to 2,991.**
- **`members` is an entirely new metric — the confirmed channel's membership, i.e. who actually
  paid.** 41 crowdfunds, **4,936 paid memberships**. This retires a standing caveat: turnout was
  only ever a *floor* on paid membership, and §7 recorded Lioness as "bounded (≥275) but not
  known". It is **435**.
- **Participation scales inversely with size.** Median **63 %**; crowdfunds with 150+ members vote
  at a median of 59 %, those under 60 members at 71 %, topping out at 89 % (Kalashnikov SR1, 25 of
  28). The largest, Warfare at 205 members, was decided by **39 %** of its backers.
- **The release split, settled on votes: 28 public / 12 supporters.** Same shape the public-record
  sweep reached by a different route, so the "two thirds stay private" correction is now closed
  from both directions. Era 1 **12 public / 2 supporters**, era 2 **16 / 10**.
- **#3 is named — SB-4's MCX Spear LT** (10 buy-ins cap, no confirmed channel, public, Nexus 1125).
  The 2026-08-24 pass had listed the Spear LT as one of three candidates in flight that month
  without being able to choose. **#7 is now the only unnamed crowdfund in the catalogue.**
- **A crowdfund nobody here had ever seen: #58, Modder B's Salomon X4 Ultra Mid GTX**, 18 buy-ins,
  released public. It appears in no announcement readable from this account. Direct proof the era-1
  count is still a floor. Numbered 58 because catalogue numbers are identifiers, not a
  chronological rank — renumbering would break every citation in the file.
- **Creators filled:** #4 and #49 → Modder B. Modder B is now **17 of 58 (29 %)**, up from 14.
- **#1 is really a three-way build vote.** "Crowdfund Project 1" pooled 34 buy-ins and voted on
  *which* to make: Ghost Nightwar 18, Gaz Road Warrior 13, Capt Price 3.

### Corrections and conflicts (all recorded, none smoothed)
- **#28 Steyr flips supporters → public.** The destination sweep had it as supporters from three
  members saying a Steyr DMR sits in the armoury; the ballot in fact offered only **public or
  private** (64/20). The vote decides it, and both can be true — an item in the armoury need not
  have arrived by that vote. **This is the sweep's error rate made visible: one in forty-five.**
- **#40 Blackbird is the file's single internal contradiction** — it records 40 public against 15
  supporter and then states the result as Supporter Armory. The tally agrees with the independent
  public-record evidence, so the result line is read as a slip and Blackbird stays **public**,
  flagged in the data with the disagreement written out. **Settled 2026-08-31 with a screenshot of
  the poll itself** — *"Where to release."*, Public **40 (73 %)**, Tier 2 **15 (27 %)**, 55 votes,
  closed (msg `1543793745684603011`). The tally was right and the sentence beside it was stale. He
  also supplied the reason members called it public but could not find it: Modder O released the
  items **individually rather than under the Blackbird name**.
- **#5 Price Ghillie downgraded to unknown.** The sweep called it public off a Nexus *Price's
  Ghillied Up*; the file has the Price taking 3 votes of 34 inside Crowdfund Project 1, with *"I
  don't think Chest ended up making the Price"*. The Nexus mod may be unrelated.
- **#6 ≡ #8 is reopened but not overturned.** The moderator recalls **two** GZW crowdfunds, one per
  modder, *"both never finished and kept private due to legal reasons"* — but hedges it as memory,
  with question marks, because both posts are deleted. Weak evidence against a strong inference:
  the merge stands and the doubt is written down.
- **#4 may be #12, not #10.** The file calls #4 *"Shadow Company Heavies as Wolves"*, which is the
  language this catalogue records separately as #12. Both ambiguities are now live.

### The method finding, which is the transferable part
**Asking for a fact is not asking for access, and the difference decided this.** The same people who
refused a role — one with no guild permissions, view-and-read-history on the confirmed channels
only, explicitly not the confirmation channels, read-once accepted — handed over the contents of those
channels' votes when asked for the numbers instead. That distinction was written up in
[`crowdfund-asks.md`](crowdfund-asks.md) the same week as a hypothesis about how to work around the
refusal; it is now the strand's best-evidenced technique. What did **not** transfer: the delivery
table is still 11 of 58, because a drop leaves no trace and nobody keeps a tally of them the way
they keep a vote result.

### Questions answered / opened
- ✅ Turnout, membership, and the release split across the catalogue.
- ✅ #3 named. ❌ **#7 remains the only unnamed crowdfund**, absent from the moderator's list too.
- ❌ #10 Shadow Rusher still has no destination; #5 now has none either.
- 🆕 **Era 1's true count is still open and now demonstrably a floor** — #58 was invisible from here.
  `#crowdfund-projects-legacy` and `#crowdfund-votes` remain the only places the real number lives.

### Docs written this session
Updated: [`reference/crowdfund-history.md`](../reference/crowdfund-history.md) (§1, §4 catalogue and
notes, §5 turnout rewritten around 40 votes plus membership and participation, destination section
reconciled against the votes, §7 consequences and open questions),
[`meta/crowdfund-asks.md`](crowdfund-asks.md), [`meta/next-session.md`](next-session.md), and in the
panel repo `data/crowdfunds.json` (vote blocks, `members`, #58) plus `index.html` (membership beside
turnout, a paid-memberships KPI, and the retired "hard floor" line).

---

---

> **Template for future entries:**
> ```
> ## Entry — YYYY-MM-DD — <topic>
> ### What I did
> ### VERIFIED (new)
> ### INFERRED (new)
> ### Questions answered / opened
> ```

---

## Entry — 2026-08-31 — Blender is scriptable from here; built the bridge and proved it end to end

### Environment change (record it before anything else)
**The install and the repo moved off `H:` onto `D:`.** Every path in the 2026-06-30 snapshot is
stale. Current, verified by listing this session:

| Thing | Now at |
| --- | --- |
| GRB install | `D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` |
| ATK | `D:\Anvil Toolkit` (has run — a crash log dated 2025-10-23 sits beside it) |
| This repo | `D:\Github Repositories\grb-modding-knowledgebase` |
| Blender | `D:\SteamLibrary\steamapps\common\Blender` (Steam listing; `5.0` and `5.2` resource dirs, `blender.exe` is **5.2.1 LTS**) |
| Host Python | 3.12.10, on PATH |

Forges are all present and the six main ones are already unpacked under `Extracted\`.

### What I did
The user asked what we actually have for authoring mods with Blender, and whether a "Blender
connector" already exists. Answered both by checking rather than recalling, then built the piece
that was genuinely missing and tested it.

### VERIFIED (new)
- **Blender runs headless on this machine and is fully scriptable.** `blender.exe --background
  --python <script>` works; bundled interpreter is **Python 3.13.13**; `io_scene_gltf2` is present
  and enabled. This is the whole basis for driving Blender from a terminal — or from an assistant.
- **There is no GRB-specific Blender add-on to find, and none is needed.** The connector *is*
  glTF: ATK exports/imports GLB (via SharpGLTF, per [`docs/10`](../docs/10-meshes-and-skeletons.md)),
  and Blender reads/writes GLB natively. Both ends already speak the same format; what was missing
  was tooling around the seam, not a plugin.
- **Blender is Python-only — there is no Lua in it.** (The user's Garry's Mod modelling background
  is where the Lua association comes from.)
- **ATK still has no command-line interface.** Re-checked its `README.txt`: every "batch" reference
  is multi-select *inside the GUI*. So the two ends of the pipeline — export the donor GLB, import
  the finished one — stay manual clicks. Everything between them is now scriptable. This is
  consistent with the 2026-06-30 finding that `EnableCommands` is an experimental off-by-default
  console toggle, not an automation API.
- **The local mod corpus contains no 3-D source files at all.** 205 mod folders, 4,424 files,
  **zero** `.glb` / `.gltf` / `.fbx` / `.blend` / `.obj` / `.dae` / `.ma` / `.max`. Mods ship as
  repacked forge data only; nobody's working rig survives in what we hold.
  **This closes one of the leads listed on 2026-08-14 and again in
  [`next-session.md`](next-session.md) for recovering GRB's own bone names** — "a modder's original
  Blender/FBX rig" is not available *from this corpus*. It would have to come from a modder
  directly.

### Built: `tools/blender/` — a two-part Blender bridge
`grbblend.py` runs on the host and finds Blender (explicit `--blender`, then `GRB_BLENDER`, then a
sweep of Steam and Program Files locations on every drive letter). `_inside.py` runs inside Blender
and prints a JSON report between sentinels so the host can find it among Blender's console output.
Four commands: `doctor`, `selftest`, `inspect`, `transfer-weights`, plus a `run` escape hatch for
arbitrary Python with the helpers in scope.

Two deliberate design choices worth keeping:
- **Operator keywords are filtered against what the installed Blender actually accepts**
  (`op.get_rna_type().properties.keys()`). glTF export options get renamed between Blender
  releases; asking beats assuming. This is the "compatibility layer" the user floated, at the
  layer where it earns its keep.
- **`inspect` checks the failure modes [`docs/10`](../docs/10-meshes-and-skeletons.md) names by
  hand** — missing UVs, >5 UV sets, missing vertex colours, >4 influences per vertex, unweighted
  vertices, multiple materials. The doc listed them as prose; they are now assertions.

### VERIFIED — the selftest passes end to end
`selftest` touches no game files. It builds a rigged, weight-painted, vertex-coloured cylinder
("coat") and a differently-shaped, differently-tessellated cone with no rig ("poncho"), writes both
to GLB, runs the real `transfer-weights` code, re-exports, reloads, and checks the result. All seven
checks pass: weights land (3 of 3 groups), **100 % weight coverage** on the new mesh, vertex colours
come across, the armature survives, and the GLB round trip preserves both the groups and the
complete coverage.

Two things the test caught that are worth writing down:
- **A weight transfer copies weights and nothing else.** The donor's vertex colours stay behind
  unless asked for — and a GRB mesh arriving without the vertex colours its slot expects is exactly
  the "corrupted shading / colours read as UVs" failure `docs/10` describes. Hence `--with-colors`
  and `--with-uvs`, each a separate `data_transfer` pass. Note the domain split: vertex groups are
  point data and take `vert_mapping`; UVs and corner colours are loop data and take `loop_mapping`.
- **The number that matters is unweighted-vertex count, not group count.** Groups can transfer while
  large parts of the new mesh get nothing, and those vertices simply will not deform in game. The
  report leads with coverage percent for that reason.

### NOT verified — say so plainly
- **No real GRB mesh has been through this yet.** The selftest proves the *machinery*; it does not
  prove the *pipeline*. A garment exported from ATK, transferred, re-imported, and seen in game is
  the open experiment, and per `docs/10` the vertex-format choice on ATK import is the step most
  likely to bite.
- **This does not touch the `.cloth` rebind** (lane 2A) and does not claim to. Cloth is welded to
  one mesh's exact vertices and ATK's GRB cloth reader is gated off. Where weight transfer *does*
  serve the north star is **lane 2B, the bone-physics route** — Reflex3 secondary motion is
  transferable precisely because it is weight-painted rather than vertex-welded
  ([`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)). A scripted,
  reproducible, checkable weight transfer is the Blender-side half of that route.

### Open questions this raises
1. **What does a real GRB garment GLB look like through `inspect`?** UV set count, vertex-colour
   naming scheme, influences per vertex, bones per primitive. Cheap to answer — one ATK export.
2. **Does a `transfer-weights` result import into ATK without complaint, and which vertex format
   does the donor slot want?** The first genuine pipeline test.
3. **Does a Reflex3-driven garment's bone set survive the ATK → Blender → ATK trip intact?** ATK
   "removes unused bones" on GRB import; a dangle-bone chain that the new mesh weights to only
   partially could lose bones silently.
4. **Can `inspect` on a real skinned garment recover GRB bone *names* that `grb-bone-names.tsv`
   does not have?** ATK's GLB export writes bone names as strings. That is a third route to the
   name-recovery problem, and unlike the mod corpus it is available right now.

---

## Entry — 2026-08-31 (second) — ATK's format engine loads headlessly from Python; the GUI is a shell over a callable library

### What I did
The user asked whether a compatibility layer between an assistant and ATK is worth building.
Rather than answer from the standing assumption — *"ATK is GUI-only, therefore the ends of the
pipeline are manual"* — I tested it. That assumption is **true of the application and false of the
library**, and the difference is large.

### VERIFIED (new) — the assembly loads and its format types are reachable
Loaded `D:\Anvil Toolkit\AnvilToolkit.dll` into **CPython 3.12 via pythonnet**, using
`clr_loader.get_coreclr(runtime_config="AnvilToolkit.runtimeconfig.json")` to bring up the same
.NET 9 runtime ATK itself targets.

- **The assembly loads.** `Assembly.LoadFrom` → `AnvilToolkit 1.3.1.0`.
- **1,235 types enumerate.** `GetTypes()` throws `ReflectionTypeLoadException` — expected, since
  some types reference WPF assemblies that don't resolve outside the app — but the exception
  **carries the successfully-loaded types**, and the format code is among them. The UI types are
  the ones that fail; `FileTypes.*` is a separate namespace tree and survives.
- **Everything needed is already on this machine, unplanned:** `.NET 9.0.10` +
  `Microsoft.WindowsDesktop.App 9.0.10` runtimes, `ilspycmd`, and **pythonnet already installed**.
  Zero new dependencies to test this.

### VERIFIED (new) — the API surface is exactly the pipeline
Reflected over the public methods of three types:

| Type | Public methods (abridged) |
| --- | --- |
| `…Models.AnvilGLTF` | `CreateGLTF`, `FromGLTF`, `MeshFromGLTF`, `BonesFromGLTF`, `ShapeFromGLTF`, `AnimationsFromGLTF`, `CreateBones`, `RecomputeTangents`, `RecomputeDuplicateVertices`, `RemapBuffers`, `GetVertexColor`, `GetMeshCenter` |
| `…Models.Mesh` | `Read`, `ReadFromFile`, `Write`, `WriteToFile`, `ReadVertexData`, `WriteVertexData`, `ReadIndexData`, `WriteIndexData`, `ReadXml`, `WriteXml`, `MergeMeshes`, `GetBoneByID`, `ConvertToTriangleMesh`, `GenerateShadowPrimitives` |
| `…Containers.ForgeFile` | `Deserialize`, `DeserializeAsync`, `Serialize`, `SerializeAsync` |

`Mesh` constructors take `(ScimitarClass)`, `(BinaryReader, ScimitarClass)`, or
`(XmlReader, ScimitarClass)`.

**`AnvilGLTF` is the Blender bridge, and it is a plain callable class.** The glTF conversion,
tangent recomputation and vertex-format handling that `docs/10` describes as "what ATK does on
import" are library calls, not GUI behaviour. So is forge serialisation.

### What this changes
The KB has said since 2026-06-30 that ATK is GUI-driven and `EnableCommands` is an experimental
off-by-default console toggle, "not a public CLI/automation API". **That remains exactly true and
is not retracted** — but it was being used to support a stronger conclusion than it licenses.
*ATK has no CLI* does not entail *ATK's capabilities are unautomatable*. The application is a WPF
shell; the engine underneath is an ordinary .NET library that a Python process can load and call.

This reframes the pipeline diagram in [`tools/blender/README.md`](../tools/blender/README.md),
which currently says the ATK export and import clicks "stay manual, and that's not going away
soon." That sentence is now **provisional** — see the honest limit below before rewriting it.

### NOT verified — and the gap is the whole question
- **No call has been made.** Types and method signatures were reflected over; **nothing was
  invoked.** Whether `Mesh.ReadFromFile` or `AnvilGLTF.CreateGLTF` actually succeed outside the
  application depends on state the GUI may set up first — `ScimitarClass` construction, the game
  registry (`ScimitarClassRegistry`), the loaded `Games.gsb`, `Lists\GhostReconBreakpoint.gfl`,
  settings from `AnvilToolkit.dll.config`. **Reflection proving a method exists is not the same as
  that method working.** This is precisely the error pattern the 2026-08-30 correction names —
  finding support and stopping — so it is written down as untested on purpose.
- **The first real test is read-only and cheap:** load one known `.data`, call the mesh read path,
  and compare the result against what this repo's own independent Python parsers already say about
  the same file. Two independent readers agreeing is a real check; one reader running is not.

### ⚠️ Safety — the write path is live
`ForgeFile.Serialize` and `Mesh.WriteToFile` are **in this surface**. A pythonnet layer therefore
has, in principle, the ability to rewrite forges **without ATK's GUI safeguards** — and ATK's
backup defaults (`CreateBackups`, `CreateDataBackups`, `CreateFileBackups`, all `True`) are
*application settings*, not library behaviour. There is no reason to assume they apply to a direct
library call.

**Rule for any work down this path: read-only until proven otherwise, and never a write to a real
forge without a verified backup and an explicit instruction** — CLAUDE.md safety rules 1 and 2,
which this does not weaken but makes considerably easier to violate by accident.

### Open questions
1. **Does `Mesh.ReadFromFile` work on a real GRB `.data` outside the app?** The cheap decisive test.
2. **What does `ScimitarClass` need to be constructed?** Probably the gate on everything else.
3. **Does `AnvilGLTF.CreateGLTF` produce a GLB byte-identical to the GUI's export?** If yes, the
   export click is genuinely automatable and the pipeline diagram changes.
4. **What does `EnableCommands` actually expose?** Still unexamined; now lower priority, because
   direct library calls would be a better interface than a console anyway.
5. **Is `Reflex3SkeletonConstraints` readable this way?** ATK's Reflex3 parser is gated behind
   `Version != Game.Mirage` for Breakpoint (see
   [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)), so this
   would likely reproduce the gate rather than bypass it — `reflex3.py` stays the tool for GRB.

---

## Entry — 2026-09-01 — ATK's mesh reader RUNS headlessly, and it corrects a "verified" fact about GRB skinning

### What I did
Ran the cheap decisive test the 2026-08-31 (second) entry specified and left open:
*load one known `.data`, call the mesh read path, and compare the result against this repo's own
Python parsers on the same file.* That entry was careful to record that **nothing had been invoked**
— only reflected over. It has now been invoked, on `TP_Tacvest_Walker_Coat_LOD0` and `LOD1`.

### VERIFIED (new) — ATK's `Mesh` reader works outside the application, and agrees
Two independent readers, same files, same numbers:

| | LOD0 (this repo, 2026-07-01) | LOD0 (ATK, headless) | LOD1 (repo) | LOD1 (ATK) |
| --- | --- | --- | --- | --- |
| Vertices | 1816 | **1816** | 956 | **956** |
| Triangles | 3263 | **3263** | 1631 | **1631** |
| Vertex stride | 36 | **36** | 36 | **36** |
| Max index | 1815 | **1815** | — | **955** |

Container-layer facts agree too: file-header length (1 B), `ClassID` `1707208439117`, class hash
`1096652136`. ATK's own `DataFile.ReadFileHeader` computes the header length by exactly the rule
[`resource-type-ids.md`](../reference/resource-type-ids.md) states (`12·n + 8` when the lead byte is
`1`, else 1) — an independent confirmation of a format note this KB derived separately.

**So `AnvilGLTF`/`Mesh`/`ForgeFile` are not merely reflectable, they are callable.** The reframing
in the 2026-08-31 entry survives contact with a real call.

### VERIFIED (new) — three things gate it, and each is silent when wrong
The 2026-08-31 entry guessed the gate would be `ScimitarClass` construction or the game registry.
It is neither. It is:

1. **`<ATK>\Libs` is not on .NET's probe path.** Without an `AssemblyResolve` handler pointing
   there, `GetTypes()` throws `ReflectionTypeLoadException`. The prior session read that as
   "expected, the WPF types fail" and moved on with 1235 types. **With the handler, 1245 types load
   and there are zero loader exceptions** — so the exception was a missing-dependency artifact, not
   an inherent WPF limit. Ten types were being lost silently.
2. **`DataStorage.GlobalScimitarClassReader` is a public static that only the GUI populates.**
   `ScimitarClass.ClassReader` is a *field initializer* reading it, so every instance built while it
   is null carries a null reader. `Mesh.ReadFromFile` then dies on its first `ClassReader.Read(...)`
   — at byte 24, immediately after reading the bone count. It is a plain parameterless class;
   constructing one and assigning the static is the whole fix, but it must happen **before** any
   `ScimitarClass` is constructed.
3. **`Mesh.Read` catches its own exceptions**, prints to `Console` and sets `Failed = true`. A
   failed read therefore returns a *half-built object that looks plausible* — the first attempt
   reported a real `VertexFormat` and a real `UVScale` off a mesh that had parsed 11 bytes. Capture
   `Console.Out` or you get no message at all.

### ⚠️ `Failed` is not a success signal for GRB meshes in ATK 1.3.1

> ⚠️ **Resolved 2026-09-16 — it was our slicer, not ATK.** The container walk started each payload
> one byte early and so cut off its last byte; the pad replaced it. Sliced correctly, the read ends
> exactly on the payload with `Failed = False` and no pad. See the 2026-09-16 entry *"The container
> walker was one byte off"*.

Even on a fully correct read, ATK wants **exactly one byte more** than the resource payload holds:
it ends at `88089/88089` with *"Unable to read beyond the end of the stream"* and `Failed = True`.
Append a single zero byte and `Failed` is `False` with byte-identical geometry. Confirmed on both
LODs. **Whether that byte is an ATK over-read or a container subtlety is UNRESOLVED** — flagging it
rather than picking the flattering explanation.

Also noted: `Mesh.ReadIndexData()` **appends** to `Faces` instead of clearing, and on the successful
path `ReadFromFile` already calls it — so calling it again silently doubles the triangle count
(3263 → 6526). Caught only because 6526 = 2×3263 was too tidy to be geometry.

### ⚠️ CORRECTION — GRB garment meshes are FOUR-influence, not two-bone
This supersedes a claim carried as **VERIFIED** since 2026-07-01 and repeated in
[`docs/11`](../docs/11-cloth-and-physics.md) three times.

**The old claim:** *"Last 4 bytes = two-bone skinning `[idx0, w0, idx1, w1]`, `w0+w1 = 255` … for
all 1816 verts; bone indices span only 0..23."*

**What is actually there.** ATK reports the format as
`Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Joint4_Col4ub`, which accounts for all 36 bytes:

```
0      6       8         11       12       16          20      24       32      36
| Pos3s | Col1s | Norm3ub | Col1ub | Tan4ub | Binorm4ub | Tex2s | Joint4 | Col4ub |
                                                                 ^^^^^^   ^^^^^^
                                                    4 idx + 4 weights     read as
                                                                          skinning
```

Skinning lives at **bytes 24–31** — four bone indices then four weights — and bytes 32–35 are a
colour channel. The 2026-07-01 parse read the colour channel.

- **Influences per vertex, LOD0:** `{1: 490, 2: 53, 3: 238, 4: 1035}`. The majority of vertices use
  **four** bones. LOD1: `{1: 204, 2: 32, 3: 133, 4: 587}`.
- Weights at 24–31 sum to 255 for **all** 1816 vertices; indices span **1..25** against a 30-entry
  `Bones` list (LOD1: 0..24 against 25).
- **The clincher:** ATK exposes bytes 32–35 as vertex `Color2`. On vertex 0 it reads
  `(0.02745, 0.02353, 0.02353, 0.97647)` — ×255 = `(7, 6, 6, 249)` = the raw bytes `07 06 06 f9`,
  exactly. Meanwhile ATK reads that same vertex as rigidly bound to bone 9 at weight 255, from
  `09 00 00 00 | ff 00 00 00` at 24–31.

**Why the old check passed, which is the part worth keeping.** The test used was *"do the two
weights sum to 255?"* — and they do, 1816/1816. But so do the real weights at 24–31, and the
complementary pair inside a normalized colour channel satisfies it too. Both hypotheses score
1816/1816; both keep their "bone indices" inside the bone count (0..23 and 0..22 against a 30-bone
list), so even a range check does not separate them. **A test that a wrong model also passes is not
evidence.** What separated them was byte-budget accounting (under the old model, bytes 24–31 —
14,528 bytes on LOD0 — were entirely unexplained) and reading the same bytes through the reference
implementation. This is the identical failure mode the 2026-08-14 bone-name work guarded against
with its null control, arrived at from a different direction.

Practical consequences: the render mesh is still *skeleton-skinned with no per-vertex sim binding*,
so **the conclusion that disproved "4561–4565 is the render↔sim binding" is unaffected** — it
rested on 1816 ≠ 170 + 62, which still holds. What changes is anything downstream of influence
count. For **lane 2B** that is direct: a weight transfer onto a GRB garment must carry up to four
influences per vertex, and `tools/blender/`'s `inspect` warns above four — the right threshold,
confirmed rather than assumed. `PackedJoints.MaxCount` is 8, so ATK itself can carry more.

### Built: [`tools/atk_bridge.py`](../tools/atk_bridge.py)
The loader recipe, packaged, so this is reproducible by a stranger. `start()` / `arm()` /
`resources()` / `read_mesh()` / `summarize()`, plus a CLI. The container layer stays **ours**
(`data_inspect.py` decompresses and slices the payload) and only the payload goes to ATK — that is
what keeps the two readers independent.

⚠️ It never calls `DataFile`. `DataFile.Deserialize` calls `CreateBackup` and unpacks to an
`Extracted\` folder — it **writes to the install**, which is not what "read-only test" means. The
docstring says so, at length, because the write path (`ForgeFile.Serialize`, `Mesh.WriteToFile`)
sits in the same object graph with none of ATK's application-level backup settings applying.

### Open questions
1. **The one-byte tail.** ATK over-read, or is the resource payload one byte longer than the record
   length says? Check a non-Mesh type through the same path — if `Skeleton` also wants +1, it is the
   container; if only `Mesh` does, it is the reader.
2. **`SubMeshes` is 0 on both LODs** while `Bones` is 30/25. Expected, or another silent gate?
3. **Does `AnvilGLTF.CreateGLTF` run headlessly too?** That is the one that matters — it would make
   the ATK export click automatable and change the pipeline diagram in
   [`tools/blender/README.md`](../tools/blender/README.md), which currently calls it manual. Same
   three gates presumably apply; the GLB it writes can be diffed against a GUI export.
4. **Re-check the other numbers 2026-07-01 derived from that hand parse** — `QuantizationFactor`,
   the position decode, the LOD1 figures. Two of its claims about the same vertex layout were wrong;
   the rest were verified three ways and stand, but they came from the same scratch parser.

### Addendum (same session) — `AnvilGLTF.CreateGLTF` gets all the way in, and a FOURTH silent gate

Pushed one step further than the mesh read, because any design built on top of this needs to know
whether the *export* half is automatable. Short answer: **yes, apparently** — the remaining failure
is a missing input, not a missing environment.

**Gate 4 — `HashedData.CheckStrings()` is a startup race.** Every hash→name lookup routes through
it, and it kicks its load off inside a `Task.Run` and **returns immediately**:

```csharp
public static void CheckStrings() {
    if (HashedStrings != null) return;
    Task.Run(delegate { HashedStrings = new Dictionary<uint, string>(); ... });
}
```

So the first caller dereferences a still-null dictionary → `NullReferenceException`. The GUI wins
the race by loading early; a headless caller loses it. This is the same failure that made
`ScimitarClass.ClassName` throw during the mesh test — recorded there as "cosmetic", which was
wrong: it is the same gate, and it blocks glTF export outright. `atk_bridge.prime_hashes()` starts
the load and waits for the count to settle.

> **⚠️ Inferred, not verified:** the settle-detection is a plateau check (two equal readings 0.3 s
> apart). ATK exposes no completion flag. A slower machine could plateau early and under-load.

**VERIFIED — `CreateGLTF` runs.** With hashes primed, the call reaches
`AnvilGLTF.ToGLTFS4(Mesh, Bones, ModelRoot, Scene)` and fails with
`Missing skeleton! Bone "LeftArm" not found.` — i.e. it got through argument marshalling, into the
real converter, and stopped because **I passed an empty skeleton list** for a skinned mesh. That is
correct behaviour on bad input, not an environment failure. **The remaining work to automate the
ATK export click is "locate and pass the garment's `Skeleton` resource", not "make the library
work."** ⚠️ Still unproven end to end: no GLB has been written yet, and nothing has been diffed
against a GUI export.

**VERIFIED — ATK's embedded dictionary is 820,037 names, ~3× what we extract by hand.** *(Corrected [2026-12-01](#fact-check-2026-12-01).)*
[`atk_hashes.py`](../tools/atk_hashes.py) pulls **276,087** names out of `hashes.hl`; ATK's own
loader on the same install produces **820,037**. Our extractor is getting well under half of it.
Worth re-checking whether the missing ~544 k changes the 4 % GRB bone-hash resolution rate quoted
on 2026-08-14 — though the result below suggests not.

**The bone-name question, answered against the full dictionary.** `MeshBone` carries `Name` (a
CRC32) and `NameString` (resolved). On `TP_Tacvest_Walker_Coat_LOD0`, **8 of 30 resolve**:

```
LeftArm, RightArm, LeftShoulder, RightShoulder, Neck, Spine1, Spine, Hips
```

All eight are standard biped — consistent with the naming grammar in
[`grb-bone-names.tsv`](../reference/grb-bone-names.tsv) (unprefixed = biped). The other **22 stay
bare numbers**, and they are the ones that matter: bones 0–4 (the resolved arm/shoulder/neck set)
have `IsUsedBySubMeshes = False`, while nearly every *used* bone is unresolved.

This **hardens a lead rather than opening one**. The 2026-08-31 entry closed off "a modder's
original rig" as a source (no 3-D files in the local corpus). This closes off the richer dictionary
too: even ATK's complete 820 k table does not contain GRB's garment bone names, so the shortfall
was never our extractor. An animation resource storing track names as strings remains the best
untried bet.

**Practical upshot for tooling:** `atk_bridge.py` gained `prime_hashes()` and `hashed_string()`, and
`summarize()` now reports resolved bone names — which makes it, incidentally, a bone-name recovery
tool for any GRB mesh, not just a cross-check harness.

### Addendum 2 (same session) — built the pre-flight rebind validator

With the ATK bridge working, the first thing built on it is
[`tools/rebind_check.py`](../tools/rebind_check.py): given a physics-carrying
skeleton and a candidate GLB, does the new mesh's weight painting reach the bones
Reflex3 actually drives? Chosen over automating ATK's export/import clicks because
clicks cost minutes and a silent rigging failure costs a game launch — and a hung
GRB needs `taskkill /F /T`.

**It is the first thing in this project that needs both halves at once.** ATK reads
GRB meshes and skeletons but cannot parse Reflex3 (gated behind `Version !=
Game.Mirage`); `reflex3.py` parses Reflex3 but knows nothing about meshes. The check
is the intersection, which is why it could not have been written before today.

**VERIFIED — the name-matching trick that makes it work.** Reflex3 addresses bones by
CRC32 of the exact-case name, and GRB's dangle bones are absent from ATK's dictionary
— so `HashedData.GetHashedString` falls back to `id.ToString()` and ATK writes those
glTF nodes with **the number as the name**. A numeric node name therefore *is* the
bone hash, which sidesteps the unresolved-names problem entirely for this purpose.
Non-numeric names are CRC32-ed exact/lower/upper (ATK's own map convention), Blender's
`.001` suffixes stripped, and anything still unmatched is reported as a warning — the
tool degrades to "cannot check", never to a silent pass.

**Checks:** influences ≤ 4 (the `Joint4` limit corrected earlier today — a `JOINTS_1`
set is caught as up-to-8), weight coverage, UV sets (>5 rejected), vertex colours, and
the physics cross-reference. The physics result distinguishes two failures that need
different fixes: a driven bone **present in the skin but carrying no weight** (chain
will not move, *and* it is the bone most at risk from ATK's "removes unused bones" on
import) versus one **absent from the skin entirely** (wrong rig transferred).

**Tested** against `TP_HunterScarf_A_Skeleton` (6 driven bones, constraint types 5, 6,
24 — note **none** of type 21, so a Reflex3 rig need not contain a single
`Reflex3Physics` record) on five inputs: a synthetic clean case (PASS), a synthetic
case with 75 % coverage plus one unweighted and one missing driven bone (all three
caught), a two-`JOINTS`-set case (caught), the real Blender weight-transfer output
`_selftest_result.glb` (correctly FAILs — its synthetic `Coat_Root` names match no GRB
bone, and the warning says exactly that), and the unrigged poncho (correctly FAILs on
no skin). The GLB reader is stdlib-only and parses real `io_scene_gltf2` output.

> **⚠️ Not verified:** no *real* GRB garment has been through the full loop yet, because
> that still needs an ATK GLB export — which is the next thing the bridge could
> automate. The validator's own logic is tested; the pipeline it guards is not.

**Documentation gap found while wiring this up — two numbering spaces, one word.**
`Reflex3Physics` is **id 10** in ATK's `Reflex3ConstraintTypeRegistry` but the physics
record's **type byte in a GRB blob is 21** (`PHYSICS_TYPE` in
[`reflex3.py`](../tools/reflex3.py)). Both numbers are correct and the KB already holds
both — the 2026-08-14 (third) entry identified byte 21 as physics *empirically*
(`param[4] == 9.8` in 1,344/1,354 records, matching `Reflex3Physics.Gravity`'s ATK
default), not by matching ATK's registry. But
[`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) prints ATK's
registry table without saying it is a *different space* from the blob's type byte, so a
reader who greps a real blob for "type 10" finds nothing and a reader who sees "21" in
tool output cannot find it in the table. Ids 6/7/9 coincide across both spaces, which
makes the trap worse, not better. Noted in the reference doc.

---

## Entry — 2026-09-01 (second) — The ATK export click is automated, and a real garment went through the validator

### What I did
Finished the thread the previous entry left at *"the remaining work is to locate and pass the
garment's `Skeleton` resource, not to make the library work."* It was exactly that.

### VERIFIED — a real GRB garment exported to GLB with no ATK GUI
`AnvilGLTF.CreateGLTF` now returns cleanly and writes a valid file.
`TP_Tacvest_Walker_Coat_LOD0` → **351,640 B GLB**, generator `SharpGLTF 1.0.11`, containing:

| | |
| --- | --- |
| Geometry | **1816 verts / 3263 tris** — matches the raw read, and the 2026-07-01 parse |
| Skin joints | 271 — **51 named biped bones, 220 bare numbers** |
| UV sets | **5** (`TEXCOORD_0..4`) — exactly at the limit `docs/10` documents |
| Colour sets | **5** (`COLOR_0` + `_COLOR_1.._COLOR_4`) |
| Skinning | one `JOINTS_0`/`WEIGHTS_0` set |

**The 220 bare numbers are the point.** They are the dictionary fallback predicted in the previous
entry, arriving intact through a real export — which is what `rebind_check.py`'s whole
name-matching strategy rests on. That assumption is now observed rather than inferred.

**A garment needs TWO rigs, not one.** `CreateGLTF` refuses a skinned mesh whose bones it cannot
find, and the coat's 30 bones are split: 24 come from a character skeleton and the other **6** from
`Vest_Generic_Addon` (28 bones). No single skeleton in the install covers a garment. This is why
the first attempt failed with `Missing skeleton! Bone "LeftArm" not found` — an empty list.

### VERIFIED — the four-influence correction, confirmed a second way
The GLB's `JOINTS_0`/`WEIGHTS_0` accessors give the influence histogram
`{1: 490, 2: 53, 3: 238, 4: 1035}` — **identical** to the histogram read straight out of the raw
vertex buffer at bytes 24–31. Two entirely different paths (glTF accessors written by SharpGLTF vs
our own byte offsets) agreeing on the same numbers. The morning's correction is now doubly attested.

### The validator met real data, and real data found two bugs
Running `rebind_check.py` on the exported coat did what testing on synthetic GLBs could not.

1. **Colour sets were undercounted 5 → 1.** ATK/SharpGLTF writes the 2nd–5th colour set as the
   *custom* attributes `_COLOR_1.._COLOR_4` (glTF only standardises `COLOR_n`, so extras take an
   underscore prefix). The check counted `COLOR_`-prefixed keys only. A real garment would have been
   told it had one colour set when it had five — and since a missing colour set is exactly the
   "corrupted shading" failure `docs/10` names, that is a check that would have lied in the
   dangerous direction.
2. **⚠️ The physics check was scoped wrong, and this is the important one.** It compared the mesh
   against *every* bone the skeleton drives. Run against a real character rig, the vanilla coat —
   which is by definition correct — was reported as **FAIL: 61 driven bones carry no weight**,
   because `Skeleton_Harmony_Reflex` drives 74 bones including hair, straps and other garments'.
   A coat is never meant to weight them all.

   The honest reference set is **the driven bones the donor garment actually weights**, so
   `--donor` now scopes the check. Re-run: *"8 of the 8 bones the donor uses carry weight"*, 66
   correctly ignored, **PASS**. Without `--donor` the findings drop from FAIL to WARN and say so,
   because the tool genuinely cannot tell "you lost the coat's physics" from "the rig also drives
   somebody's hair".

   This was a **false FAIL on known-good input** — the failure mode that trains you to ignore the
   tool. Caught only by running it on something whose answer was already known.

3. Added a guard for the vacuous case: if a skeleton drives **none** of the donor's bones, the
   scoped set is empty and the old logic would have reported a cheerful PASS. It now hard-stops
   with "wrong skeleton for this garment".

### Tooling
- `atk_bridge.py`: `read_typed()` / `read_skeleton()`, `find_skeletons_for()` (greedy cover over
  every candidate rig), `export_gltf()`, and `--export out.glb` on the CLI. Auto-discovery works
  end to end: it located both rigs itself and exported.
  > ⚠️ It picks by **bone coverage alone** and several character rigs share biped bone names, so
  > ties break arbitrarily — it chose `Skeleton_Female_Cinematic_162_Reflex` where I had picked
  > `Harmony_Reflex`. Names and hierarchy are right, **rest pose may not be**. Pass `--skeleton`
  > explicitly if you care how it looks in Blender.
- **Fixed a genuine bug in both tools:** `read_typed` raised `SystemExit` on a missing resource.
  `SystemExit` derives from `BaseException`, so a sweep wrapped in `except Exception` was killed
  outright by the first container holding something else — which is precisely what happened while
  scanning 110 skeletons. Now `ResourceNotFound(LookupError)`.

### Where this leaves the pipeline
```
   ATK export  ──►  Blender transfer  ──►  rebind_check  ──►  ATK import  ──►  repack
   AUTOMATED        automated             automated          still manual     still manual
   (this entry)     (2026-08-31)          (this session)     FromGLTF untested
```
The front half runs headlessly end to end. **`FromGLTF`/`MeshFromGLTF` — the return trip — has not
been touched**, and the repack is deliberately still manual.

> **⚠️ Unchanged and still the wall:** nobody has confirmed a modified skeleton loads in game. Every
> bit of this assumes it. See [`next-session.md`](next-session.md).

---

## Entry — 2026-09-08 — Live Blender bridge installed; ATK's glTF *importer* called for the first time; the cloth gate is load-bearing

### Environment snapshot
- **Blender:** 5.2.1 LTS, `D:\SteamLibrary\steamapps\common\Blender` (Steam), bundled Python 3.13.13. Both 5.0 and 5.2 are installed; 5.2 is the one in use.
- **NEW — live control.** The official **Blender Lab MCP** add-on is now installed (`bl_ext.lab_blender_org.mcp`, from the `https://lab.blender.org/` extension repository), alongside this repo's own `grb_blender_addon`. The connector's Claude-side server was already running; only the Blender-side add-on was missing, which is why `localhost:9876` was closed. An assistant can now inspect and drive a *running* Blender session, not just the headless CLI. `grb_blender_addon` registers 4 operators (`analyze`, `transfer_weights`, `select_unweighted`, `export_glb`) and 3 panels.
- **ATK:** 1.3.1 at `D:\Anvil Toolkit`. `ilspycmd` available at `C:\Users\<user>\.dotnet\tools\ilspycmd`.
- `grbblend.py doctor` and `selftest` both pass on this machine (7/7).

### Experiment 1 — the headless GLB round trip

**Method.** `atk_bridge.export_gltf` on `87874_-_TP_Tacvest_Walker_Coat_LOD0.data` → GLB in a scratch dir → back through **`AnvilGLTF.FromGLTF`**, which had never been invoked before this session → diffed against `read_mesh` of the same `.data`. Nothing was written outside the scratch directory; the install was read-only throughout.

> **Verified:** `AnvilGLTF.FromGLTF(string)` returns `(List<Mesh> meshes, List<ConvexVerticesShape> shapes)` and performs the **entire** import internally — it calls `LoadBoneNodes` and `MeshFromGLTF` itself. One call is the whole import side. Skeletons auto-resolved to `29770_-_Skeleton_Female_Cinematic_162_Reflex.data` and `29792_-_Vest_Generic_Addon.data`.

| field | original `.data` | round-tripped | |
| --- | --- | --- | --- |
| Vertices | 1816 | 1816 | PASS |
| Faces | 3263 | 3263 | PASS |
| SubMeshes | 0 | 0 | PASS |
| **Bones** | **30** | **25** | **DIFF** |
| VertexFormat | `…_Tex2s_Joint4_Col4ub` | `…_Tex2s_Joint4` | `Col4ub` dropped |
| VertexStride | 36 | 0 | buffer not yet built |
| VertexBuffer | 65,376 B | 0 B | buffer not yet built |
| IsUsingClusteredData | True | False | |

> **Verified — the export is faithful; nothing is lost on the way out.** Direct parse of the GLB's JSON chunk: 1 mesh, 15 attributes — `POSITION`, `NORMAL`, `TANGENT`, `TEXCOORD_0..4` (**5 UV sets**), `COLOR_0` + `_COLOR_1..4` (**5 colour sets**), `JOINTS_0`, `WEIGHTS_0`; no glTF extensions; 262 nodes, 1 skin, 0 unreachable nodes. Blender agrees independently: 5 UV sets, 5 colour layers, max 4 influences/vertex, **0 unweighted vertices**.

What actually changes is on **re-import**:

- **Bones 30 → 25.** The importer keeps only bones that carry weights (Blender: "260 vertex groups, **25 actually used**"). The 5 lost bones were weightless entries in the original mesh's bone table.
- **`VertexStride`/`VertexBuffer` are 0** because the buffer is not serialized until it is written. **`RemapBuffers` does *not* rebuild it** — verified from decompiled source, it only reorders `Vertices` into face-traversal order and rewrites face indices. The format/buffer step is elsewhere.
- **The `Col4ub` drop is the importer's own format guess**, and is exactly the vertex-format choice [`docs/10-meshes-and-skeletons.md`](../docs/10-meshes-and-skeletons.md) warns is the step most likely to bite on import.

> **Inferred, NOT verified:** whether the 5 dropped bones or the format guess actually break a garment in game. Untested. The point of the round trip is that both are now **measurable before anything ships**, instead of surfacing as a corrupted garment with no way to localise the cause.

> **Note on the pipeline claim.** [`tools/blender/README.md`](../tools/blender/README.md) says "the two ends stay manual, and that's not going away soon." Since 2026-09-01 the export end is scripted; as of today the import end is **demonstrably callable too**. Only the final write-back into a `.data`/forge remains manual — and that one stays manual by policy, not capability.

### A false positive in this repo's own inspector — the phantom `Icosphere`

`grbblend.py inspect` reported a **second** mesh, `Icosphere` (42 verts, 80 tris), and warned that it had no vertex colours. It is not in the GLB — the JSON chunk has `meshes=1`, no extensions, and no unreachable nodes.

> **Verified by control experiment:** importing `_selftest/_selftest_coat.glb` (**rigged**) into a genuinely empty scene produces an `Icosphere`; importing `_selftest/_selftest_poncho.glb` (**not rigged**) does not. **Blender's own glTF importer synthesises it for skinned GLBs** as a bone-display shape. It is unparented, at the origin, with no materials, no vertex groups, and no custom properties.

**Consequence:** `inspect` raises a spurious *"no vertex colors — GRB uses them"* warning on **every rigged GRB garment**, i.e. on exactly the files it is meant to validate. The fix is to filter the importer's bone-shape object out of the report. (Also checked: `_inside.py`'s `reset_scene()` *is* called by `cmd_inspect` — the scene is clean; the Icosphere is genuinely the importer's doing.)

### Experiment 2 — the cloth gate is LOAD-BEARING, and `SoftBody` is the wrong door

**Method.** `34800_-_Cloth_FTP_Kilt.data` — one `Cloth` resource, **type id 3811591354**, 436,220 B. Built the `ScimitarClass` base through the same path `read_typed` uses, then constructed `SoftBody` over it, before and after appending GRB to the gate list. **In memory only — `AnvilToolkit.dll` on disk was never modified.**

> **Verified:** ATK's own hash dictionary resolves this resource's class name to **`'Cloth'`** (hash 3811591354), and `SoftBody.FileActionType` is `MeshViewerCloth`. `SoftBody` *is* ATK's cloth class — so this is the right door to try, and the gate is what closes it.

> **Verified from source** (`ilspycmd -t …Physics.SoftBody`) — the gate is **inside `Read`**, and the throw is **swallowed** into `Failed = true`. In outline: `Read` begins with `if (!SupportedGames.Contains(base.Version)) throw new Exception("This file format is unsupported for this game");` and the whole body is wrapped in a `try`/`catch` that does `Console.WriteLine(ex.Message); Failed = true;`. Another silent-when-wrong path of exactly the kind [`atk_bridge.py`](../tools/atk_bridge.py)'s docstring already catalogues.

`SoftBody.SupportedGames` = `[AC2, Brotherhood, Revelations, AC3, AC3Remastered, BlackFlag, Rogue, Unity, Syndicate]` — **GRB absent**. It is a `public static List<Game>` with `IsInitOnly=False`, so it *can* be appended at runtime. A sweep of every type in a `*.Physics*` namespace found **zero** that admit `GhostReconBreakpoint`. And `AnvilGLTF.CreateGLTF`'s 4th parameter is `List<SoftBody> clothObjects` — so GRB cloth **structurally cannot reach the glTF exporter** either; `export_gltf` passing an empty list is a consequence, not an oversight.

| | `Failed` | `SoftBodyStates` | ATK console |
| --- | --- | --- | --- |
| **A.** as shipped | True | 0 | `This file format is unsupported for this game` |
| **B.** GRB appended in memory | True | **257** | same message *(from a nested type's gate)*, then `Unable to read beyond the end of the stream.` |

> **Verified conclusion: the gate is load-bearing, not merely conservative.** Ground truth for this file, from this repo's own `cloth_inspect`, is **2 cloth LODs** with simulation cages of 262 pt/482 tri and 120 pt/210 tri. With the gate open, `SoftBody.Read` interprets the leading `int32` as a state count and gets **257**, then runs off the end of a 436 KB stream. The two formats are unrelated: AC-era `SoftBody` is a list of `ObjectPtr` states, whereas GRB cloth is a `ClothPackage` of `MotionBody` **section streams** — each section `uint16 TypeID | uint16 0xECD7 | int32 SizeIncludingHeader` (see [`reference/cloth-section-types.md`](../reference/cloth-section-types.md)). The residual "unsupported for this game" in run **B** comes from *nested* gates: `SoftBodyState`, `SoftBodyLOD`, `SoftBodyConstraint` and `SoftBodyVertexMapping` are gated to `AC2..Rogue` only, so opening the top gate merely exposes a chain of them.

**What this kills.** The hope that ATK's GRB cloth support is one static-list edit away. It is not. Appending GRB to `SupportedGames` — at runtime, or by patching the assembly — produces garbage, and would produce the same garbage in the GUI. **Do not spend time on it.**

**What this leaves standing.** The **72** `Physics.MotionCloth.*` section types carry **no `SupportedGames` field at all** — they are ungated and fully modelled, just not reachable through `SoftBody`. The route to ATK-side GRB cloth is wiring *those* up, which [`tools/motioncloth.py`](../tools/motioncloth.py) already does independently. And the **22 sections GRB uses that ATK does not model at all** (2026-08-09 sweep) remain the most plausible home of the render↔sim binding.

**A reference implementation worth porting.** `SoftBody` exposes `ComputeBarycentric`, `ClosestPointOnTriangle`, `GetSimulationBones` and `ToMesh`/`ToMeshNext`/`ToMeshOld`, and there is a `SoftBodyVertexMapping` type. That is a complete cloth→mesh rebind implementation — for AC-family formats. It is something to **port**, not a switch to flip. This sharpens, rather than replaces, the 2026-07-01 finding that "ATK already has the algorithm".

### Open questions raised here
- Where does the importer actually decide `VertexFormat`? Grepping the decompiled `AnvilGLTF` for `VertexFormat` returns **nothing** — it is set elsewhere (in `Mesh`, or by the GUI's format picker). Worth pinning down before any write-back, since it is the documented failure point.
- Do the 5 weightless dropped bones matter in game? GRB may index a mesh's bone table positionally.
- Are the 22 unmodelled GRB sections where the binding lives? (Carried forward from 2026-08-09; unchanged by today's work, but now the *only* live route on the ATK side.)

---

## Entry — 2026-09-08 (second) — Where `VertexFormat` is decided; corrects the "importer's format guess" claim from this morning

Answers the first open question left by the entry above, and **corrects that entry**: it
described the round trip's `Col4ub` loss as "the importer's own format guess". That is wrong.
Nothing guesses. The format is derived deterministically from a table lookup, and the loss is
caused by something else entirely. Per house style the earlier entry is left standing; this is
the correction.

### The chain, verified from decompiled source

**1. `Mesh.VertexFormat` is not stored on the mesh.** It is a facade over `CompiledMesh`:

- **getter** — returns `((CompiledMesh)CompiledMesh).VertexFormat`, or, when `CompiledMesh` is
  null, a **hardcoded** `Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Joint4`.
- **setter** — `if (CompiledMesh != null) { … }` and **nothing otherwise**. A silent no-op.

**2. It is assigned at *write* time, from vertex zero alone.** In `Mesh.WriteToFile`:

```
VertexFormat = Vertices[0].Format;
int gsvf = VertexFormatsMap.GetGameSpecificVertexFormat(base.Version, VertexFormat);
VertexStride = (byte)VertexFormatSizes.GetVertexFormatSize(base.Version, gsvf);
```

The same three lines appear in `WriteToFileAC1` and `WriteToFileRPG`. There is no format
picker in `AnvilGLTF` at all — grepping the decompiled `AnvilGLTF` for `VertexFormat` returns
nothing, which is why the first search missed it.

**3. `WriteToFile` mutates vertex zero per game first, and GRB has its own case:**

```
case Game.GhostReconBreakpoint:  Vertices[0].Version = 3; UVScale = 16f;  break;
…
case Game.GhostReconBreakpoint:  Vertices[0].Color3    = null;
                                 Vertices[0].Color4    = null;
                                 Vertices[0].TEXCOORD_4 = null;  break;
```

**4. `Vertex.Format` is a dictionary lookup.** `AnvilToolkit.Common.Vertex` computes a
descriptor and hands it to `VertexFormats.GetVertexFormat`:

```
_Format => (Position != null, Normals != null, Tangents != null, Binormals != null,
            Color: ColorCount, UV: UVCount, Skinning: JointCount, Version: Version)
```

`ColorCount` and `UVCount` are plain counts of non-null `COL_0..COL_4` / `TEXCOORD_0..TEXCOORD_4`.
`VertexFormats.Types` holds **62** entries; a descriptor not among them returns
`VertexFormat.Null`.

### What that means for the Walker coat — measured

> **Verified 2026-09-08** by reading the real mesh and the re-imported mesh and evaluating the
> descriptor at each stage (in-memory; nothing written):

| stage | descriptor `(P,N,T,B,Color,UV,Skin,Ver)` | resulting format |
| --- | --- | --- |
| original, as read from the forge | `(T,T,T,T,3,1,4,`**`0`**`)` | `Null` — **not in the table** |
| original, after the GRB write prep | `(T,T,T,T,3,1,4,`**`3`**`)` | `…_Tex2s_Joint4_Col4ub` ✅ correct |
| round-tripped, as `FromGLTF` returns it | `(T,T,T,T,`**`2`**`,1,4,0)` | `…_Tex2s_Joint4` |
| round-tripped, after the GRB write prep | `(T,T,T,T,`**`2`**`,1,4,3)` | `…_Tex2s_Joint4` — still wrong |

**The write path is self-consistent.** Setting `Vertices[0].Version = 3` is precisely what
lifts the vanilla descriptor into the table, and it resolves to the coat's true original
format. A vanilla GRB mesh would write its format back correctly. GRB's nulling of `Color3`,
`Color4` and `TEXCOORD_4` is a **no-op on this mesh** — those slots are already empty.

> **The defect is upstream, in `AnvilGLTF.MeshFromGLTF`:** it rebuilds a vertex with
> `ColorCount` **2** where the original had **3**. That single unreconstructed colour channel
> is the entire cause of the `Col4ub` loss, and it survives the write because the descriptor
> is what selects the format. **The fix target is the importer's colour reconstruction, not a
> format picker** — which is what the earlier entry got wrong.

### Two silent-failure paths worth naming

1. **`VertexFormat.Null` is returned, not thrown.** `GetVertexFormat` falls back to `Null` for
   any unmapped descriptor, and `WriteToFile` assigns it without checking — then computes
   `VertexStride` from it. No exception, no log line.
2. **The `VertexFormat` setter no-ops when `CompiledMesh` is null**, so
   `VertexFormat = Vertices[0].Format` can quietly not happen while the getter keeps returning
   the hardcoded default. (Not what happened in the round trip — the re-imported mesh *does*
   have a `CompiledMesh` — but it is live in this code path.)

### The UV/colour counts in `inspect` are an upper bound, not a measurement

> **Verified:** `AnvilGLTF.CreateGLTF` writes vertex data through `Vertex.GetUVs()` and
> `Vertex.GetColors()`, which return `new PackedUV()` / `PackedRGBA(1,1,1,1)` for **null**
> slots. So the writer emits **all five** UV and **all five** colour channels unconditionally,
> padding the absent ones.

That resolves an apparent contradiction in the entry above: Blender reported 5 UV sets and 5
colour layers on a mesh whose `VertexFormat` names a single `Tex2s`. Both are true — the GLB
carries five, the vertex buffer holds **`UVCount = 1` and `ColorCount = 3`**, on both sides of
the round trip. The earlier entry's "the GLB carries everything: 5 UV sets, 5 colour sets"
is therefore right about the *file* and misleading about the *mesh*.
[`tools/blender/README.md`](../tools/blender/README.md) now says so at both places a reader
would meet those numbers.

### Still open
- **Why does `MeshFromGLTF` reconstruct only 2 colour channels?** The importer reads all five
  (`GetVertexColor(0)` … `GetVertexColor(4)`); something downstream of that assigns fewer.
  This is now the single concrete blocker on a faithful mesh write-back.
- Do the 5 weightless dropped bones matter in game? (unchanged)
- `VertexFormatsMap.GetGameSpecificVertexFormat` and `VertexFormatSizes.GetVertexFormatSize`
  were not read this session — they map the format to a per-game id and a stride, and they sit
  directly on the write path.

---

## Entry — 2026-09-09 — The dropped colour channel is an unset global, and the importer does not reconstruct a vertex format at all

Answers the blocker the 2026-09-08 (second) entry left as *"Why does `MeshFromGLTF`
reconstruct only 2 colour channels?"* — and **corrects that entry twice over**. It named
"the importer's colour reconstruction" as the fix target. The reconstruction is fine; it
writes all five channels unconditionally. And the deeper answer is that the importer does
not reconstruct the format in *any* sense — it normalises every skinned GRB mesh to the
same descriptor. Per house style the earlier entry is left standing; this is the correction.

### What I did
Decompiled `AnvilGLTF`, `AnvilToolkit.Common.Vertex`, `Mesh`, `DataStorage` and the `Game`
enum from `AnvilToolkit.dll` 1.3.1, then measured the round trip through
[`tools/atk_bridge.py`](../tools/atk_bridge.py) on four real garments. Everything was
in-memory or into a scratch directory; the install was read-only throughout.

### VERIFIED — the colour is dropped by a *game branch*, not by the reconstruction

`MeshFromGLTF`'s per-vertex loop assigns **all five** colour and **all five** UV slots
unconditionally, substituting a default when the GLB has no such accessor:

```
vertex.Color0 = (list6 != null) ? new PackedRGBA(...) : new PackedRGBA(1,1,1,1);
vertex.Color1 = (list7 != null) ? new PackedRGBA(...) : new PackedRGBA(1,1,1,1);
vertex.Color2 = (list8 != null) ? new PackedRGBA(...) : new PackedRGBA(0,0,0,0);
…  and the same shape for TEXCOORD_0..4
```

Nothing is lost there. The loss happens afterwards, in a `switch (DataStorage.ActiveGame)`
that nulls slots on **`Vertices[0]` only** — the vertex whose descriptor selects the
format:

| branch | nulls on vertex zero |
| --- | --- |
| `GhostReconBreakpoint` | `Color3`, `Color4`, `TEXCOORD_4` |
| `BlackFlag`/`Rogue`/`AC2`/`Brotherhood`/`AC3`/`AC3Remastered` | `TEXCOORD_1..4`, `Color3`, `Color4`, **and `Color2` when `Joints.Count != 0`** |

> **Verified:** the Walker coat is skinned, so under the Black Flag branch that last clause
> fires and takes `Color2` with it. `ColorCount` **3 → 2**. That one clause is the whole of
> the "importer drops a colour channel" defect.

### VERIFIED — why the Black Flag branch ran at all: a global nobody set

```
public static Game ActiveGame;          // AnvilToolkit.Utils.DataStorage
public enum Game { Null = -1, BlackFlag, Rogue, AC2, … }
```

No initialiser, and the sentinel `Game.Null` is **-1** — so an unset field reads as
`(Game)0`, which is **`BlackFlag`**: a real game with real, wrong code paths. Nothing
throws. It is assigned in exactly **two** places, `MainWindow.cs:325` and
`GameSelector.cs:182` — i.e. only when a human picks a game in ATK's GUI — and **68 files
read it**, including `Schema`, `XmlUtils`, `Reference`, `Object`, the compression manager
and `AnvilGLTF`.

The bridge's read helpers were never affected, because they pass `game()` explicitly to
each constructor. Anything that consults the global was.

> **⚠️ A fifth silent gate, of the same family as the four already catalogued in
> [`atk_bridge.py`](../tools/atk_bridge.py)'s docstring.** Wrong value, valid enum, plausible
> output, no error. **Fixed** — `arm()` now sets `DataStorage.ActiveGame` alongside
> `GlobalScimitarClassReader`, which is exactly its job: make ATK's GUI-only statics look
> like a game is open.

### VERIFIED — and the bigger finding: the importer NORMALISES, it does not reconstruct

With the global set, the coat comes back with `ColorCount = 3`, matching the original. That
is **coincidence, not fidelity.** The GRB branch always leaves exactly `Color0..2` and
`TEXCOORD_0..3` standing, so *every* skinned GRB mesh returns from `FromGLTF` as
**`ColorCount 3, UVCount 4`** whatever went in. Measured on four garments:

| mesh | original (col/uv) | round-tripped | |
| --- | --- | --- | --- |
| `TP_Tacvest_Walker_Coat_LOD0` | 3 / **1** | 3 / **4** | DIFFERS |
| `TP_Tacvest_Walker_Coat_LOD1` | 3 / **1** | 3 / **4** | DIFFERS |
| `Tsec_Madera_Coat_LOD0` | 3 / 4 | 3 / 4 | matches — it was already at the constant |
| `TP_Pants_Tactical_Kilt_LOD0` | 3 / 4 | 3 / 4 | matches — it was already at the constant |

**That is how this stays invisible.** Most GRB garments already sit at (3, 4), so the round
trip looks lossless; the Walker coat, at (3, 1), is what exposed it.

The cause is symmetric with the export. `CreateGLTF` writes all five UV and all five colour
channels unconditionally through `GetUVs()`/`GetColors()`, padding absent ones (2026-09-08),
so the GLB cannot distinguish a real channel from a pad — and the importer, reading it back,
has nothing to distinguish them by either. **The target format must come from the donor
`.data`, not be inferred from the round trip.**

### VERIFIED — a second wrong-game trap, on the write path

`MeshFromGLTF` builds its result with `ScimitarClassReader.New(Game.BlackFlag, 1096652136u)`
and **never assigns `mesh.Version`**. `Mesh.WriteToFile` switches on `base.Version` — not on
`ActiveGame` — in ten places, including `GetGameSpecificVertexFormat(base.Version, …)` and
`GetVertexFormatSize(base.Version, …)`. So a re-imported mesh claims to be a Black Flag mesh
no matter what the active game is. Measured: `mesh.Version = BlackFlag` with `ActiveGame`
unset **and** with it set to GRB. The property is settable, so a caller can correct it.

### VERIFIED — three corrections reproduce the original exactly

Evaluating `WriteToFile`'s own three lines (`VertexFormat = Vertices[0].Format` →
`GetGameSpecificVertexFormat` → `GetVertexFormatSize`) without writing anything:

| stage | col | uv | format | game id | stride |
| --- | --- | --- | --- | --- | --- |
| original on disk | 3 | 1 | `…_Tex2s_Joint4_Col4ub` | 1 | **36** |
| round trip as the bridge ran it | 2 | 1 | `…_Tex2s_Joint4` | 0 | 32 |
| `+ ActiveGame = GRB`, `+ mesh.Version = GRB` | 3 | 4 | `…_Tex2s_Tex2s_Tex2s_Joint4_Col4ub_Tex2s` | 5 | 48 |
| `+ padded TEXCOORD_1..4 cleared on vertex zero` | 3 | 1 | `…_Tex2s_Joint4_Col4ub` | **1** | **36** ✅ |

The third row is worth staring at: fixing the game **widens** the stride from 32 to 48,
further from the truth than the bug was, because the padded UV channels are now believed.
Only trimming them to the donor's real count lands on 36.

### NOT verified
- **Whether any of this matters in game.** No mesh has been written back. The stride and
  format now agree with the original *as computed by ATK's own write path*; no bytes were
  produced and nothing was loaded.
- **Whether trimming by donor UV count is right in general.** It is right when the donor's
  count is known. Nothing here recovers a *new* mesh's intended channel count.

### Incidental — `RemapBuffers` drops orphan vertices
`Tsec_Madera_Coat_LOD0` came back **12,498** vertices against the original's **12,502**.
`RemapBuffers` rebuilds the list from face traversal, so any vertex no face references is
gone. Four in that mesh. Not a defect, but it means vertex counts can legitimately shrink
across a round trip, and a count check alone will flag it.

### Addendum (same session) — built the write-back checker, and found a sixth gate that is *loud*

Built [`import_gltf()`](../tools/atk_bridge.py) — the import-side counterpart to
`export_gltf`, and the thing the entry above left in its open questions. It runs a GLB
through `AnvilGLTF.FromGLTF`, applies the three corrections, and reports **what vertex
format the file would actually get**, without writing anything. `python atk_bridge.py
<donor.data> --import new.glb`; exit status 2 when it does not match the donor.

Supporting pieces: `_write_prep()` replicates `Mesh.WriteToFile`'s prologue without a
stream, `write_preview()` evaluates its three format lines, and `_glb_summary()` reads a
GLB's JSON chunk directly for the two things ATK will not report — the vertex count as the
*file* has it, and whether any colour/UV channels exist at all.

> **Verified — trimming vertex zero alone is correct, and not a shortcut.**
> `Mesh.WriteVertexData` writes *every* vertex as
> `vertex.WriteToFile(bw, VertexFormat, …)` — one mesh-level format, taken from vertex zero.
> Slots trimmed there are simply not written; slots missing on other vertices are padded by
> `GetUVs()`/`GetColors()`. The buffer is uniform by construction, which is what makes a
> single `VertexStride` meaningful.

### ⚠️ A SIXTH gate — and unlike the other five it is not silent, it is fatal

`MeshFromGLTF` calls **`WpfMessageBox.Show`** when the GLB carries no vertex colours, and
again when it carries no UVs. Headless there is no WPF dispatcher, so `WpfMessageBox..ctor()`
throws and the entire import dies — on exactly the fresh-from-Blender mesh a modder is most
likely to bring. Reproduced on `_selftest/_selftest_poncho.glb`.

> **Verified:** its own guard flag is useless here. `FromGLTF` begins with
> `VertexColorMessageShown = false;`, so pre-setting the static is undone on entry.
> (`TexCoordMessageShown` is *not* reset — an inconsistency in ATK, not in us.) The only
> lever that works for both is
> `AnvilToolkit.Properties.Settings.Default.SuppressMeshViewerImportErrorMessages`.

`import_gltf` borrows that setting for the call and restores the previous value in a
`finally`, then reports the same two conditions itself from the GLB. **`Settings.Save()` is
never called** — an in-memory property set does not touch ATK's user config, and calling
Save would.

### ⚠️ VERIFIED — `RemapBuffers` moves the prepped vertex, so vertex zero is not reliable

`MeshFromGLTF` normalises `Vertices[0]` and *then* calls `RemapBuffers`, which rebuilds the
list in face-traversal order. The prepped vertex goes wherever that puts it. Counting the
per-vertex `(ColorCount, UVCount)` distribution across a whole mesh shows exactly one
outlier:

| GLB | distribution | prepped vertex ends up at |
| --- | --- | --- |
| Walker coat | 1815 × (5,5), 1 × (3,4) | index **0** |
| selftest poncho | 623 × (5,5), 1 × (3,4) | index **67** |

**Writing is unaffected** — `WriteToFile` re-preps whatever is at index 0 by then, which is
why this has never broken anything. **Inspection is fooled**, and that is worth knowing: it
retro-explains why the 2026-09-08 round-trip table was legible at all (the coat's prepped
vertex happened to stay at index 0; a mesh like the poncho would have reported a raw
`(5, 5)` and told a different story). `import_gltf`'s report labels those numbers
`at index 0 … (raw)` rather than "as imported".

### Tested on five inputs, including a negative

| input | donor | result |
| --- | --- | --- |
| Walker coat LOD0 round trip | itself | **MATCH** — `…_Tex2s_Joint4_Col4ub`, stride 36 |
| Walker coat LOD1 round trip | itself | **MATCH** — same format, stride 36 |
| `Tsec_Madera_Coat_LOD0` round trip | itself | **MATCH** — 4-UV format, stride 48 |
| `TP_Pants_Tactical_Kilt_LOD0` round trip | itself | **MATCH** — stride 48 |
| unrigged selftest poncho | Walker coat | **MISMATCH**, exit 2 — and the warnings say why: no vertex colours, no bones, `stride 24 vs 36` |
| Walker coat round trip | *none* | runs, and says loudly that stride **48** is the normalised constant, not a measurement |

The negative case is the one that matters: an unrigged mesh against a skinned donor is the
most likely real-world mistake, and it now fails with three specific reasons instead of a
plausible-looking `Mesh` object.

### Still not done
- **Nothing is written.** `import_gltf` hands back a live in-memory `Mesh`. Getting it into
  a `.data` and repacking a forge stays manual, backed-up, and deliberate — CLAUDE.md rules
  1 and 2. No mesh has been through the game.
- The donor supplies channel *counts*, not channel *meaning*. Nothing here recovers what a
  genuinely new mesh's channels ought to be.

### Open questions
- Does GRB index a mesh's bone table positionally? (unchanged — bears on the 5 weightless
  bones the importer drops)
- The **22 unmodelled GRB cloth sections** remain the live ATK-side cloth route (unchanged).
- ~~Should `import_gltf()` exist in the bridge?~~ **BUILT, same session** — see the addendum
  above. What it cannot do is decide what a genuinely new mesh's channels *should* be; it
  only carries the donor's counts across.

---

## Entry — 2026-09-09 (third) — Lane 2B step 1 is done: `PLAYER_Template` exports to XML, and it does **not** assign skeletons

Step 1 of lane 2B, un-run since 2026-08-14: *"Get an ATK XML export of `PLAYER_Template`.
Cheapest possible check — it settles which `EntityBuilder` field the reference records live
in, and gives an editable round-trip path."* Done. The answer is **none of them**, and the
route to a rig assignment is one level further out than this KB has been assuming.

### VERIFIED — the XML export runs headlessly, and it took two more gates

| | base `28359_-_PLAYER_Template.data` | patch `22_-_PLAYER_Template.data` |
| --- | --- | --- |
| EntityBuilder payload | 63,625 B | 63,625 B |
| `Failed` | False | False |
| XML | 651,239 chars / 11,234 lines | 652,906 chars / 11,262 lines |

> **⚠️ Gate 6 — `WriteXml` needs an STA thread.** `ScimitarClass.ToXml` recurses into
> `Handle.ToXml` → `XmlUtils.WriteToXMLRef` → `GameFileList.GetFileReference`, which reaches
> `WpfMessageBox`; WPF refuses to initialise outside a single-threaded apartment, and
> pythonnet's CLR thread is MTA. It dies with *"The calling thread must be STA"* before
> writing a byte. Fix: run the call on a `Thread` with `SetApartmentState(STA)`.

> **⚠️ Gate 7 — `GameFileList` looks for its list at a RELATIVE path, and asks to download it
> when it cannot find one.** `GameFileList.CheckStrings()` opens
> `"Lists/" + DataStorage.ActiveGame + ".gfl"` — relative to the **process working
> directory** — and on a miss calls `WebUtils.CheckWebsite` and then
> `WpfMessageBox.Show("Game File List", "…do you want to download it now?")`. On an STA
> thread that dialog now *constructs*, and dies on a missing XAML resource instead. ATK ships
> the file at `D:\Anvil Toolkit\Lists\GhostReconBreakpoint.gfl` (6.8 MB, dated Oct 2025), so
> the fix is to point the working directory at the ATK folder for the call. Then it loads —
> **1,053,342 entries** — and no dialog is ever built.

**That second one is worth more than a workaround.** With the list primed, every 64-bit
reference in the XML renders as a real path. Without it they are bare decimal numbers:
technically correct, unreadable, and useless for the editing this step exists to enable.
Note it is also loaded in a `Task.Run` and must be waited for, exactly like
`HashedData.CheckStrings` (2026-09-01).

### VERIFIED — where a rig assignment actually lives

`PLAYER_Template`'s `EntityBuilder`, by field:

| field | base | patch |
| --- | --- | --- |
| `BuildColumns` | 6 | 6 |
| `BuildRows` | 3 | 3 |
| `SubTables` | **2,885** | **2,893** |
| `Template` | 1536663478066 | 1536663478066 |
| `TemplateOverrides` / `Tables` / `Dependencies` / `ForceBuilTableTOCOrder` | 0 | 0 |

The rigs are reached through a **`BuildTable` named `PLAYER_SkelAddons`**, ID
**1898138514560**, which appears **four times** — three inside `BuildRows`, once in
`SubTables`:

```xml
<DynamicProperty Index="42">
  <Value Name="DataType" Type="UInt32" HashName="BuildTable">585940579</Value>
  <Value Name="Type" Type="UInt32">1835008</Value>
  <Value Name="Unk00" Type="UInt32">0</Value>
  <Reference>
    <FileReference Name="Value" IsGlobal="0"
        Path="DataPC\TEAMMATE_Template\PLAYER_SkelAddons.BuildTable">1898138514560</FileReference>
  </Reference>
</DynamicProperty>
```

So the chain is `EntityBuilder → BuildRows → BuildRow → Components → DynamicProperty(Index 42,
DataType `BuildTable`) → Reference → FileReference`. **`PLAYER_SkelAddons` is the editable
surface**, not `PLAYER_Template` itself.

> **Two side-effects of reading this.** (1) `Type` here is **1835008 = `0x1C0000`** — the same
> unexplained `Type` UInt32 that [`buildtable-xml.md`](../reference/buildtable-xml.md) lists as
> open from the lane-1 pants export. A second sighting, in a different category, with a
> `DataType` of `BuildTable`. (2) The path string says `DataPC\TEAMMATE_Template\…` while the
> *player* template references it, so **`PLAYER_Template` and `TEAMMATE_Template` share one
> skeleton-addon table.** That softens the 2026-08-14 framing of "player-wearable precedents"
> as a property of `TEAMMATE_Template`: they are the same list.

### ⚠️ CORRECTION — an `EntityBuilder` does not contain the skeleton records

The 2026-08-14 entry says: *"An **`EntityBuilder`** assigns skeletons — nothing else does."*
Measured today, that is not right about the **resource**:

> **Verified:** the `EntityBuilder` payload — all **63,625 B** of it, parsed cleanly by ATK's
> own reader with `Failed = False` — contains **zero** occurrences of the 19-byte skeleton
> reference prefix. The whole decompressed container is **188,342 B** and
> [`entity_skeletons.py`](../tools/entity_skeletons.py) finds **11** in it.

So the records are real, and they are in the container, but **outside the typed
`EntityBuilder` resource**. `data_inspect` reports the container as holding exactly one typed
resource, so ~125 KB of it is not accounted for as a typed resource at all. The 2026-08-14
sweep decompressed whole resources and matched a byte pattern — which finds the records
correctly and attributes them to the wrong owner. **What holds them is now open.**

### The 11 rigs, and which ones move

> ⚠️ **Corrected 2026-09-16.** The `slot` column is misread — each value belongs to the *next*
> component. The real Indexes: Reflex 2, BodyUp 11, Watch 10, Beard 2, gloves 5, head 2, body 1,
> props 4, costume head 2, hat 9, weapon-attach 12. And these 11 are assigned by
> `TPri_Schultz_*` / `TPri_CIN_Hawkins_Head_Costume` build tables inside the container, not by the
> player. `Regular_Male_Reflex_SklAdd` does reach the player — through `PLAYER_SkelAddons`, Index 4.
> See the 2026-09-16 entry *"The container walker was one byte off"*.

Unchanged between base and patch:

| slot | skeleton | Reflex3 blob |
| --- | --- | --- |
| 1 | `Regular_Male_Reflex_SklAdd` | **107,350 B** |
| 12 | `BodyUp_Skeleton` | 10,443 B |
| 11 | `Watch_Skeleton` | 5,556 B |
| 1792 | `Tpri_Schultz_Beard_Addon` | 2,710 B |
| 3328 | `Tpri_Schultz_gloves_addon` | 1,166 B |
| 5 / 4 / 2816 / 3 / 10 / 4864 | head, body, props, costume head, hat, weapon-attach rigs | — |

**`Regular_Male_Reflex_SklAdd` carries 107,350 B of bone physics and is referenced by the
PLAYER.** That is **2.5×** the `Tsec_Trench_AddonSkeleton` blob (43,494 B) which 2026-08-14
called the vanilla flowing-coat exemplar *and* flagged as NPC-only. The largest bone-physics
rig found so far is on the player already.

### ⚠️ `PLAYER_Template` is forge-shadowed too

Base 188,206 B vs patch 188,342 B, and `SubTables` **2,885 → 2,893**. The patch copy is the
live one. Same hazard as cloths and skeletons: an edit must target the patch, or both.

### NOT verified / open
- **Where `PLAYER_SkelAddons.BuildTable` (1898138514560) actually lives.** It is **not** a
  top-level entry in `DataPC`, `DataPC_patch_01`, `DataPC_extra_patch_01` or
  `DataPC_Resources` — all four indexes were dumped and searched. ATK's file list knows a path
  for it, so it exists; it is presumably a resource inside another container. Finding it is
  the next concrete step, because it is what a rig-assignment edit would target.
- **Which part of the container holds the 11 skeleton records** (see the correction above).
- `TEAMMATE_Template`'s container holds a second resource of unknown type `#444870144`,
  **15,973,783 B**, which `data_inspect` mis-slices (its name field reads as binary). Not
  chased.

### Tooling
[`atk_bridge.py`](../tools/atk_bridge.py) gains `prime_filelist()` (gate 7, with the
plateau-wait), `_on_sta()` (gate 6) and `export_xml()`, plus `--xml out.xml` on the CLI and an
`ATK_XML_TYPES` map of the resource types that declare `FileActionType.Xml`. **Read-only
against the install; it writes only the XML path you name.**

### Addendum (same session) — found it: an ATK file-list path is `forge / container / resource`

The entry above left "where does `PLAYER_SkelAddons.BuildTable` live?" open, having searched
four forge indexes for its ID and found nothing. The search was wrong, not the question: it is
not a top-level forge entry, and **the path ATK printed was already the answer** — I read it as
an authoring path.

> **Verified from source and confirmed with controls.** `GameFileListEntry` holds
> `{int ForgeIndex, int DataIndex, string Name, uint Extension}` and
> `GetPath(ForgeFiles, DataFiles)` is
> `Path.Combine(ForgeFiles[ForgeIndex], DataFiles[DataIndex], Name) + "." + Extension.GetHashedString()`.
> So every path in the list decomposes as **forge / container / resource-name . type**.

Reading the fields back by reflection for three IDs:

| ID | forge | container | name |
| --- | --- | --- | --- |
| 1898138514560 | `DataPC` | **`TEAMMATE_Template`** | `PLAYER_SkelAddons` |
| 1536663434687 *(control)* | `DataPC` | `PLAYER_Template` | `PLAYER_Template` |
| 1707208439117 *(control)* | `DataPC_Resources` | `TP_Tacvest_Walker_Coat_LOD0` | `TP_Tacvest_Walker_Coat_LOD0` |

The two controls are resources that *are* their own container, which is the common case and
exactly why the distinction was easy to miss. `PLAYER_SkelAddons` is not: **it is a
`BuildTable` resource inside the `TEAMMATE_Template.data` container.**

The list holds **1,053,342 resources across 413,452 containers and 27 forges** — about 2.5
resources per container, so this is not a rare shape.

### VERIFIED in bytes

Searching the decompressed container for the exact 30-byte record
`int32 len(17) | "PLAYER_SkelAddons" | 0x00 | u64 1898138514560`:

| copy | payload our slicer yields | exact record |
| --- | --- | --- |
| base `DataPC.forge\28398_-_TEAMMATE_Template.data` | 236,119 B | **0** |
| patch `DataPC_patch_01.forge\23_-_TEAMMATE_Template.data` | 8,342,705 B | **1**, at offset 94,195 |

The little-endian ID `80 34 df f1 b9 01 00 00` follows the name directly, so the record is
name-then-ClassID — the same shape as the `EntityBuilder` skeleton records from 2026-08-14.

> **Inferred, NOT verified:** that the base copy lacks it. Our slicer is demonstrably wrong on
> this container (below), so 236,119 B is not a trustworthy reading of what the base holds.
> What is verified is that the record **is** in the patch copy — which is the live one anyway.
>
> ⚠️ **Corrected 2026-09-16:** the base copy has it too — resource 2 of 2,451, 679 B, holding five
> rigs where the live copy (modded by the Bison Belt mod) holds four. The slicer below was off by
> one byte; see the 2026-09-16 entry *"The container walker was one byte off"*.

### ⚠️ Our own container slicer mis-parses `TEAMMATE_Template.data`

`data_inspect.py` reports this container as **2** typed resources: an `EntityBuilder`, and a
second whose name field decodes as binary garbage and whose "type id" differs between the two
copies (`#3971900160` base, `#444870144` patch) at 173,858 B and 8,340,098 B. Those are not
two readings of the same thing; the segmentation is lost after the first resource.

For scale on what is being missed: the `BuildTable` type id **585940579 appears 34,636 times**
in the patch payload. This container is a large bundle of build tables — the player/teammate
customization set — and we currently see one resource of it.

**This is now the blocker.** `PLAYER_SkelAddons` is located, but it cannot be cleanly *read* —
let alone exported to XML through `export_xml()` — until the container layer can address a
resource inside a multi-resource container by name or ID. That is a `data_inspect.py` fix, in
our own code, not an ATK gate.

---

## Entry — 2026-09-10 — `atk_bridge.py` finds ATK instead of hardcoding it; and the `D:`/`H:` split was never drift

Two machines, not one, and the KB had been treating the difference as rot.

### VERIFIED — the drive letters are per-machine, and both sets of docs are right

Confirmed by the maintainer: this project is worked from **two** computers.

| Machine | Layout |
| --- | --- |
| **SylG5** | everything under `D:` — GRB install, ATK, this repo |
| **SylDesk** | repo + GRB on `H:`, ATK on `E:`, Blender on `G:` |

So [`next-session.md`](next-session.md)'s 2026-08-31 banner (*"everything is on `D:` now"*) is
**correct for SylG5**, and the older research-log entries naming `H:` are **correct for
SylDesk**. Neither is stale. What they lack is a machine name — a future session should add
one rather than "fixing" the drive letters, which would just break them for the other machine.

> **This corrects a claim made earlier today**, before the maintainer clarified: that the D: paths were
> drift to be cleaned up. They are not.

### VERIFIED — but the tooling *was* genuinely broken on one machine

`atk_bridge.py` hardcoded `D:` in two places — `ATK_DIR` (via `GRB_ATK`, defaulted to
`D:\Anvil Toolkit`) and `DEFAULT_SEARCH` (two `D:` forge `Extracted\` paths). On SylDesk that
is not a wrong default, it is a **non-functional tool**: every entry point starts with
`start()`, which resolved a path that does not exist. Everything the 2026-09-01 → 09-09
sessions built on top of it — `export_gltf`, `import_gltf`, `export_xml`, `rebind_check`'s ATK
half — was therefore SylG5-only, silently.

`tools/blender/grbblend.py` already had this right: it *searches* for Blender across every
drive rather than naming one. The fix ports that approach.

### Fixed — the bridge searches, the way the Blender bridge already did

- **`candidate_atk_dirs()` / `find_atk(explicit=None)`.** `$GRB_ATK` → cache → search: every
  drive root plus `Program Files`, `Program Files (x86)`, `Games`, `Modding`, `Tools`, and
  `~/Desktop`, `~/Downloads`, `~/Documents`, for any folder whose name contains *anvil* and
  which holds `AnvilToolkit.dll`. The **directory** is the unit, not the exe — `Libs\` (gate 1)
  and `Lists\` (gate 7) resolve relative to it. Resolved once and cached in `_state`.
- **`candidate_grb_installs()` / `default_search_dirs()`.** Finds the game by `GRB.exe` across
  the Steam/Ubisoft layouts, then offers each install's `Extracted\DataPC.forge` and
  `…\DataPC_Resources.forge` to `find_skeletons_for`. Checking for `GRB.exe` — not for the
  directory — is what makes it correct: this machine has an empty
  `F:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint\` stub holding one orphaned DLL, and
  the search rejects it.
- **`--atk <dir>`** on the CLI, which seeds the same cache, so every downstream call sees it.
- A failure now names **everywhere it looked**. That is deliberate: a 2026-07-09 session
  searched three directories, concluded ATK *"was not found on disk"*, and wrote that into this
  log as a blocker on the staged in-game cloth test, where it sat for a month.

### Measured on SylDesk

| | |
| --- | --- |
| ATK found | `E:\Anvil Toolkit` (the only candidate) |
| GRB found | `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` (F: stub correctly rejected) |
| search cost | **0.01 s** for both searches |
| `atk_bridge.py <coat>.data` | runs — 1816 verts / 3263 faces, stride 36, format `…_Tex2s_Joint4_Col4ub`, influences `{1: 490, 2: 53, 3: 238, 4: 1035}` |

Those numbers are **identical to the ones recorded on SylG5** on 2026-09-01 and 2026-09-08, so
this is the first confirmation that the ATK bridge reproduces across machines rather than
across sessions on one machine.

> **Verified, not inferred:** the bridge was run end to end on SylDesk against the real install.
> Still read-only — nothing was written, and the write-back remains untested in game.

### Tooling

[`tools/atk_bridge.py`](../tools/atk_bridge.py): `_drive_roots()`, `candidate_atk_dirs()`,
`find_atk()`, `candidate_grb_installs()`, `default_search_dirs()`, the `--atk` flag, and a
`__main__` that prints an `EnvironmentError` as a message instead of a stack trace.
`ATK_DIR` and `DEFAULT_SEARCH` are gone; nothing outside the module referenced either.

---

## Entry — 2026-09-16 — Found GRB's gameplay/AI database: 50,098 records in one forge entry, and decoded what "Fear the Radio" does

**Trigger:** the maintainer asked what else could be done to NPC behaviour, given two AI mods already
installed (a forge-integrated Spartan port, and "Fear the Radio"). This knowledgebase had
**nothing** on gameplay logic — 13 docs, all about art. It does now.

### VERIFIED — the gameplay DB is one nested forge entry, and it was hiding in plain sight

> ⚠️ **Corrected later the same day.** The walk below stopped at the first unnamed record, 16.5 MB
> into the 56.8 MB block: the container holds **61,426** records (23,914 `DB*`-named, 37,512 other;
> 1,012 `DB*` types over 830 type ids; 777 fixed-size), and they are the container's own resources,
> not a nested stream. Every per-type AI count in this entry holds in the full walk. See *"The
> container walker was one byte off"*.

`DataPC.forge / 5_-_DBContainerEntry_0X104634F921.data` (13.9 MB, decompressing to ~57 MB)
holds **50,098 named records**: 23,617 `DB*`-named across **1,008 types** over 825 type ids,
plus 26,481 others (`TGT_*_Marks*` spawn descriptors, 198 `WaveSetting_Hunt_*`, 225
`*_SpawnEntityDescriptor`, quest/dialogue). `DataPC_patch_01.forge` carries the same entry —
that is the override target, and it is where the installed AI mods write.

It stayed invisible because `data_inspect.py` correctly reports **one** typed resource here and
stops: the records are nested one level deeper, in their own stream, framed as

```
[uint32 typeId][int32 payloadLen][int32 nameLen][name bytes][0x00][payload]
```

The `0x00` after the name is **not counted by `nameLen`**. Without it the walk desyncs on record
0; with it, it consumes all 50,098 records and lands exactly on the end of the block. Record 0
is the container's own header.

`typeId` is the schema, the name is the instance. **76 type ids are shared by more than one name
prefix** (`DBSimpleFightingBehaviour` / `DBDefensiveStrafeBehaviour` both `0x131086dd`), so the
id gives layout and the name gives meaning.

### VERIFIED — ATK has no schema for any of it

`AnvilToolkit.dll` exposes 1,245 types; **zero** are `DB*`. Of the 350 classes declaring
`WriteXml()`, none is a DB record. So the BuildTable XML round-trip
(`reference/buildtable-xml.md`) **does not extend to gameplay records** — ATK unpacks and
repacks the container fine, but the bodies are opaque to it. AI modding here is binary patching.

### VERIFIED — why that is still tractable

**775 of the 1,008 DB types have a single fixed record size**, so instances of one type are
field-aligned and diff cleanly. And Ubisoft ships **null variants** (`_NoCall`, `_NoDetection`,
`_NoConfidence`, `_NoGrenade`, `_NoRevive`, `_NoChase`, ...) — diffing a live config against its
own "off" twin exposes the whole tunable surface.

`DBSoldierSoundDetectionConfig_Default` vs `_NoDetection` (303 B each, 125 differing bytes,
49 float-plausible fields) comes out as clean human-scale numbers in **runs of seven**:
50/135/150, then 10 x8, 25 x7, 100 x7, then 10/15/15/15/15/25/50/150/75/25.
*Inferred:* hearing radii in metres, banded by alert state or sound class. The shape is
verified; the meaning of the seven is not.

### VERIFIED — what "Fear the Radio" actually is (byte-level)

The installed mod ships 5 records. Vanilla has three radio configs: `_NoCall` (20 B), `_CallPMC`
(54 B, **one** call entry, floats 20/180), `_CallBodark` (224 B, **six** entries). The mod's
`CallPMC` is 225 B — strip ATK's leading byte and it is 224 B, differing from vanilla
`CallBodark` in **31 of 224 bytes**: one byte keeping CallPMC's own ClassID, plus **six** 64-bit
handles, one per wave, all repointed. *(Corrected before publication — see the last entry of
the day: a first draft said five handles, aimed at the `TGT_*_Marks*` descriptors the mod
ships. Both were wrong.)*

So the mod is **vanilla Bodark's escalation schedule transplanted onto the regular army**, aimed
at harder spawners. Its float pairs are (15,45) (10,55) x4 (20,45) against vanilla's single
(20,180). *Inferred:* delay and cooldown in seconds. The counts and values are verified; the
units are not.

That generalises into a technique worth naming: **find a record that already does what you want
on somebody else, copy its body, preserve the target's ClassID, repoint the handles.** It is the
gameplay-layer twin of the community's "move a mod to another slot" XML copy-paste — done in hex
because ATK gives no XML here.

### VERIFIED — two negative results that save wasted effort

- **NPC tier scaling is NOT in `DBNpcHealth`.** `_Rifleman_MK1` vs `_Rifleman_MK3` differ by
  **2 bytes**, both inside the ClassID. The MK1/2/3 health records are otherwise identical.
  Tier is resolved elsewhere — the `TGT_*_Marks1/2/3` spawn descriptors are the obvious
  candidate, and Fear the Radio ships edits to exactly those, but that is unverified.
- **Some named variants are byte-identical.** `DBSoldierVisualDetectionConfig_Wolves` vs
  `_Vantage` differ by **5 bytes**, all ClassID — the Wolves and the snipers share one sight
  config. Where that type does differ for real (`_Fighter` vs `_Wolves`, 33 bytes) the
  differences are **handles, not floats**: it is a bundle of references, so you retarget it
  rather than tune it. `DBSoldierSoundDetectionConfig` is the opposite — raw numbers. Check
  which kind a record is before planning an edit.

### Corrected

`examples/mod-catalog.md` listed **`UE Update`** as an *"engine/update package containing forge
data"*. It is **"UE 2.0" = Unlock Everything** — 235 `DBUnlockableGroup` records. Fixed, and the
gameplay/AI mods (`FearTheRadio`, `4HealthBarsAllClasses` -> `DBPlayerHealth`,
`behemoth_42kcredits` -> `DBLootableCurrency`) are now their own catalogue section instead of
being filed under "UI / quality-of-life".

No mod folder named for **Spartan** exists in this install's `Extracted/GRBMods/`; whatever the
forge-integrated Spartan port was installed as, it is under another name. Unresolved.

### UNTESTED — the write path

Everything above is **read-only**: nothing was repacked and nothing was launched. The write path
is inferred from the shape of the installed mods. The first in-game test should be a single-field
change to one fixed-size record so a failure is unambiguous. Repack rules are unchanged: inner
`DBContainerEntry` first, then `DataPC_patch_01.forge`; keep edited `.data` compressed.

### Open

- Where MK1/2/3 tier scaling actually lives (`TGT_*_Marks*` is the lead).
- What the seven bands in `DBSoldierSoundDetectionConfig` are.
- What `DBAICheatConfig` grants — 44 records x 162 B, one named **`_Miter_Omniscience`**.
  Diffing that against a mundane instance is the obvious next move.
- **Is the patch `DBContainerEntry` a full copy or a delta?** Fear the Radio puts 5 records in
  it. If the patch container must carry all 50,098, then two AI mods that both touch it will
  clobber each other — which would explain a good deal of community conflict reports. This one
  matters most: it decides whether AI mods can stack at all.

### Tooling

New: [`tools/db_inspect.py`](../tools/db_inspect.py) — walks the nested record stream (reusing
`data_inspect.read_cfd`, so the container format and the Oodle search stay in one place),
summarises types, extracts records by regex to a directory, and `--diff`s two same-size records
into an offset map. Read-only on the game; only ever writes the `--out` directory named.
New docs: [`docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md) and the
217-type catalogue [`reference/ai-db-records.md`](../reference/ai-db-records.md) (2,674
instances), generated by that tool.

---

## Entry — 2026-09-16 — The patch DBContainer is a FULL COPY; DB mods still stack; ATK's repack silently drops Oodle compression

**Trigger:** the open question left by this morning's entry — whether the patch
`DBContainerEntry` carries the whole database or only overrides. It decides whether two AI mods
can coexist. Answered, plus two findings that were not being looked for.

### VERIFIED — full copy, not a delta, and that is Ubisoft's own shape

> ⚠️ **Corrected later the same day.** These counts come from walks that stopped early. Full walks:
> base **61,426**, pristine 2023 patch **61,452**, live **61,446**; by ClassID, base → live is 61,030
> identical, 390 changed, 26 added, 6 dropped, and the installed mods account for 319 changed and 6
> removed. The full-copy conclusion stands. See *"The container walker was one byte off"*.

| Container | Records | Entry size | Blocks |
| --- | ---: | ---: | --- |
| base `DataPC.forge` | 50,098 | 13,908,748 B | all Oodle-compressed (0.24) |
| **pristine** `DataPC_patch_01.forge` (`Backups/`, Sept 2023, pre-modding) | **50,121** | 13,911,655 B | all Oodle-compressed (0.27) |
| **live modded** `DataPC_patch_01.forge` | **50,434** | 57,688,741 B | **all raw** (1.00) |

Record-by-record, the live patch container reproduces **49,265 of the base's records
byte-for-byte**, changes 160, adds 597, drops 264. The untouched 2023 Ubisoft container is the
same shape. There is **no record-level override mechanism** — the whole entry wins by ID like
any forge entry.

The pristine copy matters: it rules out "a mod inflated it into a full copy". Ubisoft ships it
this way.

### VERIFIED — mods nevertheless stack, and the real conflict risk is a different one

Both installed DB mods are live in that single container at once:

- `DBAIRadioCallConfig_CallPMC` is **224 B** in the patch (vanilla 54 B) -> Fear the Radio.
- `DBUnlockEverything (1..235)` records present -> UE 2.0.

They coexist because each ATK repack rewrites the container **from its current on-disk state**,
so records dropped into an already-modded container accumulate. Same model as the rest of GRB
modding.

So the risk is not "two AI mods clobber each other". It is: **a mod that ships a pre-built whole
`DBContainerEntry_0X104634F921.data` instead of a folder of individual records replaces the
entire database and silently wipes every other DB mod.** Both mods examined ship individual
records. That is the pattern to insist on, and the thing to check before installing a third.

### VERIFIED — ATK's repack drops the container from compressed to raw

Pristine: 27 meta + 1,734 file blocks, all Oodle-Mermaid. Live: the same block counts, every
one with `uncompressed == compressed`. The entry inflated 4.1x (13.9 MB -> 57.7 MB) and
`DataPC_patch_01.forge` went 831 MB -> 1.63 GB. Nothing but ATK touched it.

### This NARROWS the 2026-07-02 compression rule

That entry concluded a `.data` with **raw/uncompressed** blocks makes GRB crash/hang at load,
and `reference/mod-anatomy.md` §5 repeats it as a general rule. It was established on **cloth**.
A 57.7 MB fully-raw DB container is sitting in an install that is played with these mods, so the
rule is **not universal** — it holds for cloth and does not hold here.

> *Verified:* the block flags and sizes, read out of the live forge index and the 2023 backup.
> *Resting on the modder's report, not on a launch I observed:* that this install runs.
> Where the boundary actually lies is unestablished and should not be guessed at. `mod-anatomy.md`
> §5 and `docs/14` §8 now both carry the narrowing rather than the blanket claim.

### Method note

The 2023 `Backups/DataPC_patch_01.forge` was the load-bearing artifact — without a pristine
copy, "full copy" and "a mod inflated it" are indistinguishable. Worth remembering that this
install keeps ATK backups going back to first use.

### Tooling

`tools/db_inspect.py` gained `--oodle DLL`: the auto-search walks up from the `.data`'s own
path, which fails the moment you extract an entry out of the forge to somewhere neutral —
exactly what reading the pristine backup required.

---

## Entry — 2026-09-16 — `DBAICheatConfig` field-mapped: omniscience is a profile, not a flag

**Trigger:** the open question from this morning — *"what does `DBAICheatConfig` actually grant,
and is 'enemies always know where you are' one byte?"* Answer: **no, it is a coordinated
profile** — six flags set, five cleared, three numbers raised.

### VERIFIED — the shape

44 records, all exactly **162 B**, so field-aligned, and the game ships a null variant
(`_NoCheat`). Across all 44 only **46 of 162 bytes ever vary**, and ignoring the 8-byte ClassID
the 44 collapse to **22 distinct profiles**. **18 share one identical body** — `_NoCheat`,
`_SC_TGT_Grenadier`, `_BlackGate`, the Goliath/Ogre arms, the autonomous turrets and mortar,
`_Suicide`, the Cherubims. That is the honest default.

Two flag groups move in **opposite directions** between `_NoCheat` and `_Miter_Omniscience`:

| | 13 | 18 | 19 | 35 | 36 | 37 | 51–55 | @14 | @20 | @28 |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | ---: | ---: | ---: |
| `_NoCheat` (+17) | 0 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | 100 |
| `_Walker` | 1 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | 75 |
| `_Teammate` | 1 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | 100 |
| `_DC_TGT_Dragonfly_Ambush` | 1 | 1 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 5 | 30 | 800 |
| `_FactionWarfare` | 1 | 0 | 0 | 0 | 0 | 0 | `1 0 0 0 0` | 2 | 0 | 100 |
| `_Miter_Omniscience` | 1 | 1 | 1 | 1 | 1 | 1 | `0 0 0 0 0` | 10 | 22 | 250 |

Invariant in all 44: bytes 8–12 (typeId echo + a constant) and **38–49** — the handle marker
plus a 64-bit handle, i.e. every cheat config references the same target.

> ⚠️ **Corrected later the same day.** Bytes 38–49 are `00 00 00 f8 00 00 00 00 | b9 a6 e0 c8`: an
> embedded object's header (file-local ID `0xF8000000` + class hash `0xC8E0A6B9`), not a handle.
> Every cheat config embeds one object of the same class; nothing says they share a target.

### Inferred, but strongly patterned

Group A (13/18/19/35/36/37) reads as **cheat grants**, off by default; group B (51–55) as
**honesty gates** that omniscience clears. Byte 13 looks like a master "this unit cheats at all"
switch — set on the Omniscience family, the scripted boss `_Walker`, the Behemoths, **and on
`_Teammate`**, which fits: your AI squad has to spot things for you.

`@28` behaves like a **distance in metres** and scales the way a cheat radius would: `_Walker`
75, Goliath 80, turrets 120, `_RAID_BlackGates` 200, omniscient Miter 250, ambushing Dragonfly
800, and **0** for plain `_DC_TGT_Ogre_base` / `_Dragonfly_base`. None of the floats' units are
verified.

### Two claims corrected during the pass

A first draft of the layout table asserted bytes 59–161 are zero in every record and that
38–50 is invariant. Both were wrong and are fixed in `docs/14` §9: **59–161 is zero in 40 of 44**
— `_Children`, `_LE2_Low_Stim`, `_FactionWarfare` and `_Suicide` use a sparse further flag bank
out there (62, 63, 73, 78, 81, 83, 88, 108, 115, 123, 129, 143, 148, 160, 161) — and the
invariant handle region is **38–49**, not 38–50, because byte 50 is a group-B flag that
`_FactionWarfare` clears. There is also a fourth float at offset **24**, used by exactly one
record (`_Miter_Omniscient_InFight` = 10).

### Practical

Granting omniscience is a **one-record transplant**: copy `_Miter_Omniscience`'s 154-byte body
onto a target cheat config, keeping the target's own 8-byte ClassID — the §5 technique. The
reverse (paste `_NoCheat` over `_Walker` or a Behemoth) strips a scripted boss's advantage.

**Still missing:** `DBAICheatConfig` has no `_Wolves` or `_Rifleman` instance, so which config a
regular soldier uses is decided by a handle in `DBNpcGeneralConfig` (61 records x 38 B).
Resolving it is what stands between this and "make the Wolves omniscient" — and as the next entry
shows, handles resolve by a plain ClassID lookup, so that is a lookup nobody has run yet rather
than an open research problem.

---

## Entry — 2026-09-16 — Handles resolve by ClassID lookup; Fear the Radio's real targets (a correction)

**Caught before publication.** Earlier entries today said Fear the Radio repointed *five* handles
at the `TGT_*_Marks*` descriptors it ships. That was an unchecked inference. Six distinct handles
cannot map onto four records, and none matched their ClassIDs.

### VERIFIED — how to resolve a handle

A 64-bit handle inside a record is the **ClassID of its target**, and every record's payload
begins with its own ClassID. Index `payload[0:8]` across base + patch (50,436 ClassIDs) and every
handle becomes a name. All 13 radio-call handles resolved to exactly one record each.

### VERIFIED — what the radio configs actually summon

Wave entry: `f8 00 00 00 00` marker, 4 constant bytes, int32 count, two floats, `01 00`, then the
handle at marker + 23. Vanilla `CallPMC`: one wave -> `WaveSetting_TGT_CallerBackup`. Vanilla
`CallBodark`: six waves -> `WaveSetting_TGT_CallerBodark_Wave1..6`.

Fear the Radio keeps Bodark's timings and counts **exactly** and repoints all six waves at:
`WaveSpawner_TGT_Y1E3MM08_Ambush_FatBoy`, `PvEE_WaveSpawner_Basic`,
`WaveSetting_Hunt_TGT_GQ250_AmbushMaoriFort`, `WaveSetting_Hunt_TGT_OnFootBackup_MQ190_3HNTR-RFLM`,
`PvEE_WaveSpawner_Warfare_Wolf`, `WaveSpawner_WildHunt_VHC`. Bodark's schedule, aimed at the
nastiest spawners the game already has. The shipped `TGT_*_Marks*` descriptors are a separate,
still-unlinked edit.

Corrected in place: `docs/14` §4/§5/§7/§9, `examples/mod-catalog.md`, and this day's earlier
entries. Consequence: the `DBNpcGeneralConfig` -> cheat-config mapping is a lookup nobody has run
yet, not an open research problem.

> ⚠️ **Corrected later the same day** — see *"The container walker was one byte off"* below: the
> container holds 61,426 records, not 50,098; the records are the container's own resources, not a
> nested stream; the handle index spans 61,452 ClassIDs; and cheat-config bytes 38–49 are an
> embedded object's header, not a handle. The per-type AI counts and the Fear the Radio decode stand.

---

## Entry — 2026-09-16 — The container walker was one byte off; fixing it from ATK's source re-reads six conclusions

**Trigger:** lane 2B step 1c. `data_inspect.py` reported `TEAMMATE_Template.data` as two resources,
so `PLAYER_SkelAddons` could not be read. This morning's `db_inspect.py` had found an uncounted byte
after each record name; `data_inspect.py` never skipped it. Following that byte through every tool
that walks a container turned up errors in six places, including this morning's database totals.
Read-only throughout. ATK 1.3.1 was decompiled into the session scratchpad (`ilspycmd -p`) so each
question below is answered from source, then checked against real files.

### VERIFIED — the container frame, from ATK's source and from bytes

```
files block: { u32 TypeId | i32 len | i32 nameLen | name | FileHeader | payload[len] } x count
FileHeader:  00                                  normally (1 B)
             01 | u16 2 | u8 0 | i32 N | N x 12  object-block-allocator table follows (8 + 12N B)
meta block:  u16 count | count x { u64 ClassID | i32 recordSize | u16 0 }
```

- **The byte after the name is a header flag, not a NUL.** `ScimitarFile.WriteHeader` writes
  `objectBlockAllocator != null`; `DataFile.ReadFileHeader` returns one byte, or `12 * int32@+4 + 8`
  bytes when that byte is 1. `DataFile.Deserialize` reads `TypeId, len, ReadStringEnc32` (length +
  bytes, no terminator), then the header, then `len` bytes — so **neither length counts the
  header**, and for GRB the counted payload begins directly with the resource's own u64 ClassID.
  Unnamed resources (`nameLen == 0`) exist and still carry the header.
  *(Other AnvilNext games write a further `01` byte inside the counted payload. GRB does not, which
  is where the KB's old "payload begins [FileHeader][ClassID]" layout came from — don't copy byte
  layouts from Assassin's Creed tooling.)*
- **The long form is real.** 17 resources in the gameplay DBContainer carry it, all `Animation`
  (`RamonPC_RTA_opening`, `ProtectNodes_01`, …). ATK's own unpacked
  `50431_-_RamonPC_RTA_opening.Animation` is 1,370 B = the 44 B header + the 1,326 B payload.
- **The old reading was exactly one byte early.** The "garbage" type id `data_inspect.py` printed
  for base `TEAMMATE_Template` was `3971900160` = `0xECBE6300` — `BuildTable`'s `0x22ECBE63` read
  one byte early.
- **Handled properly, every walk ends on the last byte, and the metadata block agrees with every
  one.** On 9 containers, original and ATK-repacked, the meta block's `u16` count equals the walk's
  count and every `(ClassID, recordSize = 12 + nameLen + header + len)` entry matches. ATK-repacked
  containers carry 98 more bytes after the index; original ones carry none.
- **An ATK-unpacked resource file is FileHeader + payload.** `1_-_PLAYER_SkelAddons.BuildTable` in
  ATK's unpack folder is 655 B: `00`, then byte-for-byte the 654 B payload the walk slices out of the
  live container. So spncryn's "bytes 1-8 are the ID" is exact whenever the flag is 0; after a long
  header the ClassID starts at 8 + 12N.

| container | resources — **walked** (previously reported) |
| --- | --- |
| `TP_Tacvest_Walker_Coat_LOD0.data` | **3**: Mesh, Material, TextureSet (1) |
| `TP_WalkerCoat_Cloth.data` | **3**: Cloth, SoftBodySettings, LiteRagdoll (1) |
| `PLAYER_Template.data` | **44** (1) |
| `TEAMMATE_Template.data`, base / live | **2,451 / 3,963** (2 / 2) |
| `DBContainerEntry_0X104634F921.data`, base / live / pristine 2023 patch | **61,426 / 61,446 / 61,452** (50,098 / 50,434 / 50,121) |

### ⚠️ CORRECTIONS

1. **The gameplay database is 61,426 records, not 50,098 — and "lands exactly on the end" was never
   true.** This morning's walker handled the header byte but stopped at the first resource with no
   name, 16.5 MB into a 56.8 MB block, and reported what it had read as the container. Full walk,
   base: **23,914 `DB*`-named + 37,512 other; 1,012 `DB*` types over 830 type ids (76 shared); 777
   fixed-size.** What lay past the stop is mostly not tuning (`GFX_*` 1,672, `StoreObjectInfo_*`
   1,469, `FX_*` 1,018, `ColMat*`, `Evidence*`, 308 unnamed), and **every per-type count quoted in
   `docs/14`, and all 217 rows of `reference/ai-db-records.md`, come out identical in the full
   walk.** The AI findings stand; the container totals and comparisons did not.
2. **The records are not "nested one level deeper".** They are that container's own resources,
   framed like any other `.data`'s. It only looked like nesting because the old `data_inspect.py`
   could not read past any container's first resource.
3. **The base → patch comparison** (this morning: 49,265 identical, 160 changed, 597 added, 264
   dropped — by name, over partial walks) is, **by ClassID over full walks: base → live 61,030
   identical, 390 changed, 26 added, 6 dropped.** Ubisoft's own 2023 patch against base: 71
   changed, 26 added. The installed mods on top of that: **319 changed, 6 removed, none added.** The
   conclusion — a full copy, not a delta — is unchanged. The handle index covers **61,452**
   ClassIDs, not 50,436.
4. **`DBAICheatConfig` bytes 38–49 are not "a handle marker plus a 64-bit handle".** They are
   `00 00 00 f8 00 00 00 00 | b9 a6 e0 c8`: the header of an **embedded object** — file-local ID
   `0xF8000000` plus class hash `0xC8E0A6B9`. Identical in all 44 because each cheat config embeds
   one object of the same class, **not** because they all point at one target (see the `f8`
   explanation below). The flag and float findings are unaffected.
5. **`atk_bridge.py`'s "ATK wants one byte more than the payload" (2026-09-01) was our slicer.**
   Starting one byte early, every slice lost the payload's last byte and the zero pad stood in for
   it (the Walker coat's last payload byte is `0x00`, hence the "byte-identical" reads). Handed
   FileHeader + full payload, ATK reads the mesh with `Failed = False` and no pad, geometry
   identical. Resolved; `pad` now defaults to 0.
6. **"GRB ships no `LiteRagdoll` resource" (2026-08-14) is wrong.** `TP_WalkerCoat_Ragdoll` (3,573 B,
   type `2299544533` = CRC32("LiteRagdoll")) sits inside `TP_WalkerCoat_Cloth.data`;
   `LiteRagdoll_0X1540F8CCAB7` inside `PLAYER_Template.data`; `LiteRagdoll_0X146CEDA57E` inside
   `TEAMMATE_Template.data`. The 2026-08-14 absence arguments — zero forge entries of that type,
   1,564 `Animation` entries, keyword sweeps of 415,177 entry names — all examine **forge entries,
   which name only a container's first resource**; none of them can see a nested one. The ragdoll
   question is **reopened, not re-answered**: a census of nested resources is what would answer it.

Skeleton "slots" and their owners were also wrong (2026-08-14, 2026-09-09) — next two sections.

### VERIFIED — how a rig is assigned (ATK `BuildRow.Read`, `DynamicProperty`, `PropertyRegistry`, and ATK's own XML)

A `BuildTable` declares typed **columns** and fills them from **rows**:

```
BuildColumn component:  u32 (ATK writes 0x2CECF817) | DynamicProperty
BuildRow component:     i32 Index                   | DynamicProperty
DynamicProperty:        u32 DataType | u32 Type | u32 Unk00 | value, sized by Type
  Type 0x120000  Handle     u8 (ignored) | u64 ClassID          -> 25 B with its Index
  Type 0x1C0000  Reference  u8 kind | u8 IsGlobal | u64 ID      -> 26 B
```

- **A skeleton assignment is a `Handle` in a row component, and its `Index` comes first.** Exported
  with the fixed bridge, `PLAYER_SkelAddons` declares **five `Skeleton` columns (Index 1–5)** as
  empty `Reference`s, and its row fills them:
  `<DynamicProperty Index="1">` … `<Handle><Value Name="Value" Type="UInt64" Path="DataPC\Player_FakeGun_Addon\Player_FakeGun_Addon.Skeleton">1439949280727</Value></Handle>`.
  **`Index` is the column a component fills.**
- **The old "u32 Slot after the ClassID" was the next component's Index** — or, after a row's last
  component, the start of whatever follows. Checked byte by byte for `PLAYER_SkelAddons`' `3328`:
  it is `00 0d 00 00`, the table's `u8 Shuffle` followed by the low bytes of its `RowSelector`'s
  local ID `0xF800000D` (then `8a 7b bd f5` = CRC32("RowSelector")). The other stray values (1792,
  2816, 4864) have the same shape.
- **Columns and rows split cleanly.** Across `PLAYER_Template` and both `TEAMMATE_Template`
  copies: **3,966 `Skeleton` Handles — every one a row component, every one resolving to a real
  skeleton**; **2,046 `Skeleton` References — every one a column declaration with ID 0.**
- **`f8 00 00 00 00` is not a marker.** It is the top five bytes of a file-local object ID
  `0xF80000nn`, and the four bytes after it are that object's class hash — `ScimitarClass.Serialize`
  writes `WriteClassID(ID); Write(Hash)`. `45 53 bd 11` after one = CRC32("BuildTags"). The same
  reading explains the DB wave entries' "marker" and correction 4 above.
- **Read in source, not tested:** `BuildRow.Read` keeps a component's Index only as a dictionary key,
  but `Write` emits the property's own Index field, which a binary read never sets. A direct binary
  re-save through ATK would write Index 0 everywhere; the XML round trip preserves it.

### VERIFIED — who assigns which rig

| rig | assigned by (resource, Index) |
| --- | --- |
| `Player_FakeGun_Addon`, `ENVInfluence_Addon`, `Player_Props_Addon`, `Regular_Male_Reflex_SklAdd` (107,350 B), `Player_Holster_NoSling_Addon` | `PLAYER_SkelAddons` — 1, 5, 2, 4, **3** (base) |
| `Player_Kilt_Addon` (394 B) | **`TP_PANT_Kilt`**, Index 10 — next to its `GraphicObject` at 11 |
| `TP_HunterScarf_A_Skeleton` (9,991 B) | 8 mask/head tables: `TP_FullMask_Flycatcher`, `_Rosebud`, `_RaidSniper`, `_RaidMedic`, `TP_Mask_RaidIngineer`, `TP_FullMaskBodark_E`, `Head_Fyodor_Archinov_Icon`, `Head_Katya_Maksimov_Icon` |
| `Tsec_Trench_AddonSkeleton` (43,494 B) | **`Tsec_IanBlake_Trench_Mcloth_MISSION`** (in `TSec_MIS_Blake(184)`) and `MIS_Y2E4_Wassili_Kropotkine_Trench`, both Index 4 — nothing in either player template |
| `Delta_Holster_Addon` | `TP_PANT_Bodark_A`, `TP_VestLight_AliceChestRig` — Index 3 |
| `PLAYER_Template`'s 11 | `TPri_Schultz_*` and `TPri_CIN_Hawkins_Head_Costume` tables inside that container |

So the flowing trench coat's rig is assigned **by the coat's own build table** (2026-08-14 had it
"sitting beside" it), and the "player-wearable precedents under a node named `PLAYER_SkelAddons`"
were attributed by nearest string: **the shared table holds five player-wide rigs; a garment's rig
comes from the garment's own table.** That retargets lane 2B's goal experiment from the player
template to a garment's BuildTable — and gives it three vanilla patterns to copy (kilt, scarf,
trench), all through ATK's supported XML round trip.

*Inferred:* Index 3 is the holster column — vanilla assigns holster rigs at 3 from item tables, and
the shared table's default holster sits at 3.

### VERIFIED — installed mods already make this edit

The live `PLAYER_SkelAddons` differs from base and from the pristine 2023 patch in exactly two
places: the row's component count `05 → 04`, and one 25-byte component removed —
`Player_Holster_NoSling_Addon` at Index 3. That file is shipped verbatim by
**`GRBMods\bisonbelt_mainfiles`**, together with a `TP_LEGHOLSTER_Platform.BuildTable` that now
assigns the same rig at Index 3. **`GRBMods\Tactical Human Set`** ships
`TP_TacticalHuman_Belt-Skeleton.BuildTable`, which assigns `Player_Holster_NoSling_Addon` and a
`Player_Holster_Tactical-Human_Addon` skeleton at Index 3. Each shipped file byte-matches its live
resource after the FileHeader byte. A per-item rig assignment in a working install: lane 2B step 2's
template. *(These are rigid rigs with no Reflex3 data — they prove the assignment path, not the
flowing-garment one.)*

### VERIFIED — the leading number decides ATK's repack (lane 1's open test)

Both repack paths sort files by the integer before `_-_` and **silently skip any file whose ID was
already packed**:

```csharp
list = list.OrderBy((string file) => file.GetUntilOrEmptyInt("_-_")).ToList();   // DataFile and ForgeFile
if (dictionary2.ContainsKey(key)) { biendianBinaryReader2.Close(); continue; }      // DataFile.Serialize
if (ReadIDs.TryGetValue(forgeEntry.ID, out value)) continue;                         // ForgeFile
```

Measured on this install's ATK unpack folder for the live `TEAMMATE_Template`: 4,234 files, 3,963
distinct ClassIDs, 3,963 resources in the container. **259 ClassIDs have more than one file, and in
259 of 259 the container holds the lowest-numbered one** (e.g. `1_-_TP_BalaclavaC-Nomad` over
`1228_-_TP_BalaclavaC-Nomad`).

**So renumbering a mod file to `1_-_` does change what reaches the game** — at ATK's repack, not in
the engine: when a vanilla copy and a mod copy of one resource share a folder, the lower number is
packed and the other is dropped without a word. Both field cases in `docs/08` — the vest that showed
UI-only until renumbered, and localization edits beaten by "the one that starts with 39 in
patch01" — fit this exactly. *(Mechanism read in source and measured on disk; neither case was
re-run in game.)* The same repack gives unnamed resources names: base DB 308 unnamed, live 0.

### NOT verified / open
- **Nothing written has been loaded in game.** Everything above is read-only.
- ~~A census of nested resources across all forges (`LiteRagdoll`, `Animation`) — the honest way to
  re-answer the ragdoll question.~~ **Done 2026-09-16 (night)** — see the census entry.
- 940 `[MVET] AI_*` and 617 `[VECN] AI_*` records past the old stop, unexamined. Named like the
  `[VE] AI_…` voice events of 2026-08-14, so plausibly dialogue plumbing rather than behaviour
  (inferred from names only).
- ~~What the 98 bytes after an ATK-repacked metadata index are (they begin `5d 00 00 40 00`,
  LZMA-header-shaped).~~ **Answered 2026-09-16 (night):** ATK's own LZMA `MetaData` trailer, ended by
  `i32 size | u64 MetaData.EndMagic` — see the census entry.

### Tooling
- [`tools/data_inspect.py`](../tools/data_inspect.py): `walk()` — both header forms, unnamed
  resources, reports where it stopped — plus `header_len()`, `read_container()`, `class_id()`. Above
  40 resources it prints a per-type summary; `--all` lists everything. **Every other tool now walks
  containers through it.**
- [`tools/db_inspect.py`](../tools/db_inspect.py): uses `walk()` and warns when a walk is incomplete.
- [`tools/entity_skeletons.py`](../tools/entity_skeletons.py): rewritten — row-component Handles
  only, with the holding resource and Index for each; `--grep`.
- [`tools/atk_bridge.py`](../tools/atk_bridge.py): `resources()` goes through `walk()` and refuses a
  partial one; ATK is handed FileHeader + payload; `pad` defaults to 0; `read_typed(name=…)`,
  `export_xml(name=…)` and **`--resource NAME`**:
  `python atk_bridge.py 23_-_TEAMMATE_Template.data --xml out.xml --resource PLAYER_SkelAddons`.
- Regression, all on real files: single-resource ClassIDs and sizes unchanged; `skeleton_reflex`
  and `reflex3` output identical; `PLAYER_Template` still exports to 651,239 chars / 11,234 lines;
  the Walker coat's GLB export → import still reports `MATCHES DONOR True`.

### Method note
**A walk that does not end on the last byte is not a count.** This morning's 50,098 was written up
as landing "exactly on the end of the block" without that check being run. Every container carries
its own check — the metadata block's count and per-resource sizes — and `walk()` now reports where
it stopped.

---

## Entry — 2026-09-16 (evening) — What the rigs actually move: bones swing danglers, cloth moves the coats

**Trigger:** preparing lane 2B step 2 (assign a physics rig from a garment's own build table). The
plan leaned on `Tsec_Trench_AddonSkeleton` as *"a vanilla flowing trench coat driven entirely by
bones"* (2026-08-14). Now that garment tables can be read and exported, that premise was checked
directly — against the tables, the meshes' vertex weights, and the rigs' Reflex3 records. Read-only;
tables exported to XML with `atk_bridge.py --resource` into the session scratchpad only.

### VERIFIED — a garment row pairs the mesh, the cloth and the rig

ATK's XML of the tables, row components by Index:

| table | GraphicObject (mesh) | SoftBody (cloth) | Skeleton (rig) |
| --- | --- | --- | --- |
| `Tsec_IanBlake_Trench_Mcloth_MISSION` (Blake) | 1 `Tsec_IanBlake_Trench`, 7 `…TrenchBelt` | 5 `IanBlake_TrenchCoat_Cloth_MISSION`, 8 `…TrenchBelt_Cloth_MISSION` | 4 `Tsec_Trench_AddonSkeleton` |
| `MIS_Y2E4_Wassili_Kropotkine_Trench` | 1 `TP_Top_Bodark_Trench` | 5 `TP_Top_Bodark_Trench_Cloth` | 4 `Tsec_Trench_AddonSkeleton` |
| `TP_PANT_Kilt` | 1 `TP_Pants_Tactical_Kilt` (+ legs, holsters) | 8 `Cloth_0X193A6210EB9` | 10 `Player_Kilt_Addon` |
| `TP_TACVEST_Walker_Coat_Cloth` (sub-table of `TP_VestMedium_Walker`) | 8 `TP_Tacvest_Walker_Coat` | 7 `TP_WalkerCoat_Cloth` | — (the vest row assigns `Vest_Generic_Addon`) |
| `TP_VestHeavy_RaidMedic` ("Golem Cape \| Field Medic") | 1 `TP_Tacvest_Walker`, 5 `TP_Tacvest_Walker_Coat` | 10 `TP_WalkerCoat_Cloth` | 4 `Vest_Generic_Addon` / `Female_Vests_generic_Addon` |

- **A cloth is attached by a `SoftBody`-typed Handle in the item's row,** beside the `GraphicObject`
  Handle for the mesh it simulates. This answers parked lead #10 (*which property a BuildTable uses
  to reference a cloth*), on a player item and on NPC coats.
- **Both vanilla trench coats carry a cloth *and* the rig, in the same row.** So does the kilt.

### VERIFIED — which bones the meshes are actually weighted to

Every vertex's four `Joint4` indices/weights, read through ATK's mesh reader, against each rig's
Reflex3 records (`reflex3.py`: record-head `BoneID`, and `ParentBoneID`):

| mesh | rig | weight entries on Reflex3 **head** bones |
| --- | --- | ---: |
| `FTP_Hair_PonytailBforGoogles_LOD0` | `FTP_Casper_Hair_Skeleton` | **1,137** (2 bones) |
| `TP_Backpack_wStraps_Hill_LOD0` / `TP_Backpack_Hill_LOD0` | `BP_Hill_MEDIUMVEST` | **1,885** / **2,552** |
| `TP_Tacvest_Walker_LOD0` / `TP_Tacvest_Walker_Coat_LOD0` | `Vest_Generic_Addon` | 11,635 / 825 |
| `TP_Pants_Tactical_Kilt_LOD0` and the other kilt-row meshes | `Player_Kilt_Addon` | **0** |
| `Tsec_IanBlake_Trench_LOD0`…`LOD4`; `TP_Top_Bodark_Trench_LOD0` | `Tsec_Trench_AddonSkeleton` | **0**, on every LOD |

- The trench rig has 118 bones; 48 head a Reflex3 record and 35 more are only parents. Blake's coat
  LOD0 is weighted to 36 of the rig's bones — 24 of them parents, **none a record head**; LOD1 to
  39 (25 parents, no head); LOD2–4 to 2–3.
- Hair, backpacks and the vest rig confirm the decoder's reading: meshes there *are* weighted to
  record-head bones, so "BoneID = the constrained bone" holds where it can be tested.

### ⚠️ CORRECTIONS

1. **`Tsec_Trench_AddonSkeleton` is not "a flowing coat driven entirely by bones"** (2026-08-14).
   The coat row assigns a cloth next to it, and no LOD of either trench mesh carries any weight on
   any bone the rig's Reflex3 records drive. *Inferred:* the coats' visible flow comes from the
   cloth. What the trench rig's 48 constrained bones do is **open** — nothing examined here is
   skinned to them.
2. **The Golem Cape is cloth, not bone motion** (2026-07-02, later entry). `TP_VestHeavy_RaidMedic`
   assigns the Walker coat mesh and **`TP_WalkerCoat_Cloth`**, re-materialed. The "no Cloth/SoftBody
   resource → skinned/bone secondary motion" conclusion came from looking for a cloth named for the
   cape and for `SoftBody`-typed forge entries; the item simply reuses the Walker coat's. The
   earlier same-day observation — video shows it cloth-simulated — stands.
3. **Parked lead #2's "vanilla does not demonstrate one cloth serving two items"** is out of date:
   `TP_WalkerCoat_Cloth` is assigned by `TP_TACVEST_Walker_Coat_Cloth` *and* by
   `TP_VestHeavy_RaidMedic`, both with the same mesh.
4. **Bone hashes inside a cloth are not evidence that the cloth drives bones.** Each cloth resource
   embeds `MeshBone` objects (class `0x9EF0E7A1` = CRC32("MeshBone")), a copy of its render mesh's
   bone palette, stored after each LOD's simulation package: 36 in `TP_WalkerCoat_Cloth`, 88 in
   `IanBlake_TrenchCoat_Cloth_MISSION`. That is why the trench cloth "references" every rig bone its
   mesh is weighted to — a palette, not a driver. (A same-session hypothesis that the trench cloth
   drives bones was withdrawn on this evidence before being written up.)
5. **Index ↔ column is not always matched.** In the vanilla tables checked (`PLAYER_SkelAddons`,
   both trench tables, the Walker coat sub-table, base `TP_LEGHOLSTER_Platform`) every row
   component's Index matches a same-typed column declaration. The two installed holster mods do not:
   `bisonbelt_mainfiles`' `TP_LEGHOLSTER_Platform` and `TP_TacticalHuman_Belt-Skeleton` put a
   `Skeleton` Handle at Index 3, a column declared `BuildTable`, and drop the holster meshes. Whether
   those rigs attach in game is unverified, so the earlier "a matching column is required" stays an
   inference at best.

### VERIFIED — no player item is one row away from the trench coat

The trench meshes, cloths and rig are referenced only from NPC containers (`TSec_MIS_Blake(184)`,
`TSec_CIN_Blake(184)`, `MIS_Y2E4_Wassili_Kropotkine`) — nothing in either `TEAMMATE_Template` copy
or `PLAYER_Template`. The player "Vassili Kropotkine" costume preset
(`CostumePreset_Conquest_Wassili_Kropotkine`) selects items **by BuildTag hash** — each slot record
embeds a `BuildTag` object (local ID, `0xB332698E`, `u32 Tag`) — and its tags resolve to ordinary
items (`tag_Top_Bodark_Boss_Icon`, `tag_VestMedium_Wassili_Kropotkine_Icon`), not the trench.

### What this means for Sami's poncho
- **Route B (bones):** vanilla uses Reflex3 to swing *danglers* — hair, straps, vest rigs. No vanilla
  garment found here flows by bones alone; the flowing ones (trench coats, the kilt, the Golem cape)
  are cloth. A poncho on a bone rig is still mechanically possible — meshes demonstrably follow
  Reflex3-driven bones — but it would be a new, hand-weighted chain rig, not a copy of a vanilla
  flowing garment.
- **Route A (cloth):** reusing a cloth from a second item works in vanilla **when the mesh is the
  same** (the Golem cape). A different mesh still needs the render↔sim rebind (`docs/11`).

### NOT verified / open
- What `Tsec_Trench_AddonSkeleton`'s 48 constrained bones drive.
- Whether the engine honours a row component whose Index has no same-typed column.
- `TP_HunterScarf_A_Skeleton` is assigned by `TP_FullMask_Flycatcher`, whose only mesh is the
  helmet (no weight on the rig's head bones) — the scarf case is inconclusive.
- Nothing was repacked or launched.

---

## Entry — 2026-09-16 (evening, second) — Which cheat config an NPC gets: the chain runs through the soldier config

**Trigger:** lane 4's open question — `DBAICheatConfig` has no `_Wolves` or `_Rifleman` instance, so
how does a soldier get one? The working hypothesis was a handle inside `DBNpcGeneralConfig`. Traced
by a background agent over the base, pristine-2023 and live containers (all walks complete);
the load-bearing claims were re-checked by hand. Read-only.

### ⚠️ The hypothesis was wrong — `DBNpcGeneralConfig` holds no handles

All 62 records (61 + `[TEST]`) are `ClassID | f8 f5 dd 0e 01 | six int32 @13…@33 | u8 @37`, and no
u64 in them resolves to a record. `DBNpcGeneralConfig_Rifleman_Wolves` is
`… 03 00 00 00 | 02 00 00 00 | 01 00 00 00 | 00 00 00 00 | 00 00 00 00 | 02 00 00 00 | 01`.
*Inferred field meanings:* @13 alignment (3 = hostile), @17 faction (1 regular army, 2 Wolves, 3
Homesteader, 4 Outcast, 5 Skell, 6 Bodark), @21 unit type, @25 tier (0/1/2 = MK1/2/3), @29 female.

### VERIFIED — the real chain

```
GR_SpawnNpcDescriptor  (TGT_*)        handle near its end (len − 18)
  └─ DBSoldierConfig / DBCivilianConfig  (SC_TGT_*; 240 × 463 B / 143 × 233 B)
        @15  DBNpcGeneralConfig        @25  DBNpcHealth
        @75  DBAICheatConfig           @155 DBSoldierSoundDetectionConfig
        @165 DBSoldierVisualDetectionConfig   @355 DBAIRadioCallConfig
```

Slots are 10 bytes: `01 00` + handle, or `03 00` + zeros for none. Checked by hand on
`SC_TGT_Rifleman_Wolves_Default`: general `Rifleman_Wolves`, health `Rifleman_Wolves`, cheat
**`NoCheat`**, sound `Default`, visual `Wolves`, radio **`NoCall`**. Drones and turrets reach cheat
configs through their own records (`DBDroidConfig` @65, `DBAutonomous*ElementConfig` @55).

- **Only 119 of 639 descriptors get a cheat body other than `NoCheat`:** teammates 34, Miter 20,
  civilians 60, faction warfare 4, and one Wolf — `TGT_MQ310_Walker` (`Rifleman_Wolves_Boss` +
  `Walker`). Regular Wolves, Bodark and Sentinel troops are honest. (`BlackGate`, used by a few
  Wolves, has a body identical to `NoCheat`.)
- **There are two byte-identical `DBAICheatConfig_NoCheat` records.** Soldiers use
  **`0x1BC67BF6BD2`** (320 soldier configs); `0x1BC67BF6B7F` serves 3 drones. Editing the shared one
  would change 320 configs at once — repoint the @75 handle of the soldier configs you mean instead.

### VERIFIED — Fear the Radio's four descriptors, resolved

The `TGT_*_Marks*` files the mod ships (§5 of `docs/14` left the link unresolved) make
**`TGT_Heavy_Marks1/2/3` and `TGT_Rusher_Marks1` byte-identical to vanilla `TGT_Caller` apart from
their ClassIDs** — re-checked by hand; `TGT_Rusher_Marks2`, which the mod does not ship, is not.
They now resolve to `SC_TGT_Caller_Default` → `Caller_MK1` + `NoCheat`. *Inferred:* Heavy MK1–3 and
Rusher MK1 spawns become radio callers — and with `CallPMC` carrying Bodark's six-wave schedule,
more of the regular army calls, and each call escalates harder. The mod's attribution rests on its
file list. The cheat profile is untouched.

### Also
- `docs/14` §9 listed `_Suicide` among the 18 cheat configs sharing `_NoCheat`'s body; it differs at
  byte 161 (the same section's flag-bank row says so). The count of 18 was right.
- Tier (MK1/2/3) is an int in `DBNpcGeneralConfig` (@25, inferred), selected through the soldier
  config. What the tier value scales is still open.
- Vanilla quirk: `TGT_Heavy_Marks1` points at `SC_TGT_Heavy_Marks2`.

Scripts and full tables (descriptor → soldier config → general/cheat, per container): session
scratchpad `npc_cheat\`.

---

## Entry — 2026-09-16 (night) — The nested-resource census: 88 LiteRagdolls, a physics ragdoll the human entities share, and the death bank

**Trigger:** this morning's walker fix reopened the community ragdoll question (2026-08-14) and named
what would answer it: a census of *nested* resources. Every container in all 27 `.forge` files of
the SylG5 install was walked with `data_inspect.read_cfd()` + `walk()`, each entry read straight out
of its forge by offset (the `skeleton_reflex.py` method). The install's `Backups\` forges were
walked the same way for provenance. **Read-only on the game**; all output went to the session
scratchpad.

### VERIFIED — the census

| | |
| --- | ---: |
| forge entries | 415,078 |
| — sidecars, not containers | 54: `GlobalMetaFile` ×27 (no `CompressedFileData` magic), `PrefetchingFileInfos` ×27 (the magic, then a layout `read_cfd()` does not parse) |
| — **containers walked** | **415,024** (385,406 distinct IDs) |
| **resources** | **3,935,343** (1,059,762 distinct ClassIDs) |
| **walks that did not end on the files block's last byte** | **0** |
| resource type ids | 1,852 — 31 named from ATK's classes, 1,482 by CRC32 against ATK's 276,087-name dictionary (`atk_hashes.py`), 339 unnamed |

| forge family | base: containers / resources | `_patch_01`: containers / resources |
| --- | ---: | ---: |
| `DataPC` | 48,705 / 262,312 | 2,440 / 184,967 |
| `DataPC_extra` | 15,432 / 19,905 | 304 / 4,623 |
| `DataPC_Resources` | 123,569 / 340,722 | 2,894 / 18,453 |
| `…WorldMap_MaungaNui_Split` | 67,336 / 1,997,478 | 1,402 / 366,493 |
| `…WorldMap_OrphanCells_Split` | 107,479 / 189,903 | 2 / 5 |
| `…WorldMap_Darkwood_Split` | 11,006 / 173,431 | 168 / 20,640 |
| `…WorldMap_Golem_Split` | 9,298 / 147,434 | 145 / 26,542 |
| `…WorldMap_Windy_Split` | 7,193 / 80,435 | 130 / 11,718 |
| `…WorldMap_Bootstrap_Split` | 15,616 / 59,475 | 112 / 7,770 |
| `…WorldMap_Egg_Split` | 1,481 / 19,730 | 33 / 2,912 |
| seven shader / GhostRoom forges (`*_dx11`, `*_vulkan`, `GRN_GhostRoom*`) | 279 / 395 | — |

- **Every metadata table agrees with its walk.** Row for row, ClassID and `recordSize` match, and
  the table ends on its last byte (or on ATK's trailer, below): 410,869 containers under this
  morning's frame, the other 4,155 under the refinement below.
- **A forge entry's `Extension` is its container's first resource type in 415,024 of 415,024.**
  (Names differ in 88,087 — 87,254 of them in world-map base forges, e.g. an entry named
  `File_0x…` over an unnamed first resource.)
- **89.5 % of all resources are nested,** not a container's first. **1,785 of the 1,852 type ids
  never occur first**, so no sweep of forge entries can see them at all — 1,496,942 resources,
  including `BoxShape`, `CollisionMaterial`, `TheaterData`, `FX`, `LiteRagdoll` and
  `RagdollSkeleton`.
- Containers hold a median of **1** resource and a mean of **9.5**. 229,460 hold one; 185,564 hold
  more. By family the mean is 2.8 in the resources forges (median 3), 14.0 in the world-map forges,
  and 7.0 elsewhere.
- **The 2026-08-14 numbers fall straight out of this.** First-position `Animation`s number exactly
  **1,564** (782 distinct): the "1,564 `Animation` entries" of that sweep. First-position
  `LiteRagdoll`s number **0**.

### VERIFIED — the metadata block, twice refined

1. **A metadata row is variable-length:** `u64 ClassID | i32 recordSize | u16 k | k × u16`. This
   morning's `… | u16 0` is the `k = 0` case. The 4,155 containers that failed the fixed-stride
   check are all in world-map forges, with rows where `k` = 1 (125,223 rows), 2 (6,344), 3 (125)
   or 4 (11). With `2k` bytes skipped, all 4,155 tables match their walks exactly. What the extra
   values mean is open.
2. **The "98 bytes after an ATK-repacked index" (open this morning) are ATK's own `MetaData`
   trailer.** ATK's `DataFile` reads a GRB metadata block's `u16` count and nothing else of the
   table, then checks the block's last 12 bytes for `i32 size | u64 MetaData.EndMagic`
   (`2570475414025252254`) and LZMA-decompresses the `size − 12` bytes before them. On disk,
   **218** containers end that way: 97, 98 or 114 B, the size field equal to the trailer's length,
   the body starting `5d 00 00 40 00`. All 218 are in patch forges.
3. **ATK also signs what it writes, after the files block.** **5,543** containers carry bytes after
   their second `CompressedFileData`, and every one decodes to an ATK signature: 4,174 read "File
   created using AnvilToolkit v1.2.6/v1.2.7 ‹date›" and 1,369 "Repacked using AnvilToolkit 1.2.8 …
   1.3.0 rev16 on ‹date›", stored either LZMA-compressed or byte-shifted. **No trailing bytes of any
   other kind exist**, so this is a per-container "written by ATK" marker.
   - On this install, live base `DataPC.forge` holds **4,172** signed containers (3,994 named
     `DBUnlockable…`). `Backups\DataPC.forge` has the same 48,705 containers and 262,312 resources,
     and **none signed**. So "base" on SylG5 is not pristine. The ragdoll resources below are
     byte-identical to their backup copies; the animations are present there by ClassID.

### VERIFIED — `LiteRagdoll`: 637 nested resources, 88 distinct, all vanilla

- **637** occurrences, **88** distinct ClassIDs, **0** in first position, 167–14,442 B: `DataPC` 326,
  `DataPC_patch_01` 291, `WorldMap_Bootstrap_Split` 12 (+1 in its patch), `_Darkwood_Split` 5,
  `_MaungaNui_Split` 2. All occurrences of one ClassID are byte-identical.
- **Provenance:** all 88 have a byte-identical copy in the unsigned `Backups\` forges, which include
  the Sept 2023 pristine `DataPC_patch_01`.
- **Format, decoded from bytes.** ATK has no GRB reader (`LiteRagdoll.SupportedGames` excludes GRB),
  and its `LiteRagdollCapsule` / `LiteRagdollShape` layouts do not fit:

  ```
  LiteRagdoll := u64 ClassID | u32 0x891043D5 | u8 1 | i32 count | capsule × count | u32 0
  capsule     := u8 0 | u64 localID (0xF8000000 + 2i) | u32 classHash | i32 nameLen | name | u8 0
                 | u32 boneHash | 64 B 4×4 matrix
                 | u64 localID + 1 | u32 0x13E073F6 (LiteRagdollCapsuleGroupFlags) | 16 × bool
                 | tail — 0x110E5EC2: 28 B · 0xDEB49ABC: 32 B · 0xCAF8497C: 40 B · 0x2AB905F4: 34 B
  ```

  All 637 payloads are consumed to the last byte (5,791 capsules). **`boneHash` = CRC32(name)**
  wherever the name is a bone; 242 of the 958 distinct capsules are named `undefined` and carry the
  hash alone (`LeftUpLeg`, `Hips`, `rfx_l_topwristctrl_1`, …). Class `0x2AB905F4` stores, at tail
  +26, the ClassID of a separate collision shape resource in **464 of 464**: `MeshShape` ×428,
  `ConvexVerticesShape` ×31, `BoxShape` ×4, `CylinderShape` ×1 (e.g. `DRN_UGV_Goliath_RT`).
- *Inferred:* the other three classes are primitives. From tail +24, class `0x110E5EC2` has one
  non-zero float in 10 of 10, `0xDEB49ABC` two in 433 of 439, `0xCAF8497C` three in 45 of 45. That
  reads as sphere / capsule / box. The class names are unresolved.

**Who references them** (the ClassID found inside the referencing payload; `DataPC.forge`):

| family | distinct | capsules each | referenced by |
| --- | ---: | ---: | --- |
| `DamageTriggerRagdoll_*`: `default`, `Heavy`, `ArmoredBodark`, `RocketLauncher`, `WALKER`, `Miter`, `Miter_weakHuman`, `Miter_skeleton` | 8 | 20–28 | human `Entity`s. `_default` by `CHR_NPC_BASEENTITY`, `CHR_NPC-REGULARSKEL-SOLDIER_TARGET` (+ `_TALK…`), civilians, **`CHR_PLAYER_TGT`, `CHR_TEAMMATE_TGT`**. `_Heavy`, `_ArmoredBodark`, `_RocketLauncher`, `_WALKER`, `_Miter` by their archetype's entity (`…_TARGET_HEAVY`, `…_ARMOREDBODARK`, …); `_Heavy` also by the `BuildTable` **`PMC_HEAVY_RagDoll`**; the three `_Miter*` by Miter design tables |
| garment colliders (`TP_WalkerCoat_Ragdoll`, `TGT_Hunter_Ragdoll`, `TSec_Blake_Coat*_Ragdoll*`, `TP_Top_Bodark_Trench_Ragdoll`, kilts, lab coats, dresses, …) | 19 | 2–23 | `Cloth` resources (`TGT_Hunter_Ragdoll` by six, e.g. `Cloth_HunterCoat`, `Cloth_Sniper_Top_Ghillie01`) |
| animals (`LiteRagdoll_Albatross` … `_WildHog`) | 19 | 1–3 | their `AI_*` entities |
| drones, robots, turrets (`Ogre_*`, `Goliath_*`, `Wasp`, `Drone_*`, …) | 26 | 1–37 | their `Entity` / `EntityGroup` resources |
| raid-boss `*_ColContainer*` | 12 | 1–91 | boss entities |
| on humans: `LiteRagdoll_CameraSensor` (`Spine1`, `Hips`), `LiteRagdoll_WhistlingBullet` (`Hips`) | 2 | 1–2 | human NPC entities (the camera one also by player and teammate) |
| `PLAYER_Template` / `TEAMMATE_Template`: `…_0X1540F8CCAB7` (`Hips`), `…_0X146CEDA57E` (`Neck`) | 2 | 1 | `CHR_PLAYER_TGT` (both), `CHR_TEAMMATE_TGT` (`Neck`) |

- **The damage-trigger sets cover the whole body.** `DamageTriggerRagdoll_default` has 20 capsules:
  both legs, up-legs, feet, shoulders, arms, forearms and hands, plus `Spine`, `Spine1`, `Spine2`,
  `Neck`, `Head` and `Reference`.
- **The Walker coat's collider list is a view onto `TP_WalkerCoat_Ragdoll`.** `TP_WalkerCoat_Cloth`
  references that ragdoll by ClassID. Its 13-entry list (`TP_WalkerCoat_Ragdoll_‹Bone›_‹CRC32›`)
  names exactly the ragdoll's 13 upper-body capsules, multiplicities included (`Head` ×2,
  `LeftShoulder` ×4). The ragdoll itself has 23 capsules; the 10 legs/hips/spine/`Holster_RightUpLeg`
  ones are not listed. It shares its length (3,573 B) and bone list with `TGT_Hunter_Ragdoll`, though
  245 bytes differ.
- Not every cloth container carries one: 47 of the 107 containers holding a `Cloth` (counted per
  forge copy) also hold a `LiteRagdoll`. Others reference one held elsewhere
  (`Cloth_Sniper_Top_Ghillie01` → `TGT_Hunter_Ragdoll`), and some reference none of the 88
  (`Cloth_ArcturusGhostGhillieHood`).

### VERIFIED — a physics ragdoll: `RagdollSkeleton` `GR_MaleAverage`

- **One distinct resource** of type `1273385935` = CRC32("RagdollSkeleton"): **`GR_MaleAverage`**,
  6,070 B, nested at index 24 of the container named `MIS_Y2E4_Katya_Maksimov` in `DataPC.forge`
  (index 26 in `DataPC_patch_01`'s copy). It is byte-identical in live, `Backups\DataPC.forge` and
  the Sept 2023 pristine patch. ATK has no class for this type; the name is a dictionary match.
- **It embeds 42 objects with gap-free local IDs `0xF8000000`–`0xF8000029`,** in this order:
  **19** × `0x5385AB10` = CRC32("RagdollBoneData"), **18** × `0x32F11261` =
  CRC32("RagdollConstraintData"), **4** × `0xFC802986` = CRC32("RagdollMotorParameters"), **1** ×
  `0x791DF766` = CRC32("RagdollBoneDriveParameters"). The names are dictionary matches, four of four
  on one theme.
- **The `u32`s in it that resolve to names are 19 standard biped bones:** `Reference`, `Hips`,
  `Spine`, `Spine1`, `Spine2`, `Neck`, `Head`, and left/right `Shoulder`, `Arm`, `ForeArm`, `UpLeg`,
  `Leg`, `Foot`.
- **The human character entities reference it:** 51 `Entity` resources under 25 names. They are
  `CHR_NPC_BASEENTITY`; `CHR_NPC-REGULARSKEL-SOLDIER_TARGET` with its `_HEAVY`, `_ARMOREDBODARK`,
  `_ROCKETLAUNCHER` and `_TALK…` variants; `CHR_NPC-SOLDIER_TARGET_WALKER`; `CHR_NPC_Miter`;
  `CHR_NPC-CIV_*`; `CHR_CIN_NPC_*`; `CHR_Narration_Puppet`; and **`CHR_PLAYER_TGT` and
  `CHR_TEAMMATE_TGT`**.
- Same container: `Human_Ragdoll_Material` (`CollisionMaterial`, 97 B), which references
  `Physics_Human_Ragdoll_Material` (`PhysicsCollisionMaterial`, 53 B). Both are byte-identical to
  the backups.
- *Inferred:* 19 bodies, 18 joints, motor and drive parameters is the shape of a **powered
  rigid-body ragdoll** for the adult male rig, shared by the human entities. `GRB.exe` carries the
  matching runtime vocabulary as literal strings: `hknpRagdoll`, `hkbPoweredRagdollControlsModifier`,
  `Physic::LiteRagdollComponent::Update`, and `RagdollBoneProperty_ActivationBlendTime`,
  `_ActivationDelayed`, `_StiffnessFactor` and `_…DriveMode`. Which data feeds them is not
  established, and **no field of `GR_MaleAverage` has been decoded.**

### VERIFIED — the death and hit-reaction bank exists, nested

- `Animation`: **92,605** occurrences, **23,043** distinct. **22,261** distinct clips occur only
  nested; the 782 first-position ones are 2026-08-14's ambient acting clips.
- Matched by name pattern. Every one below is inside `MIS_Y2E4_Katya_Maksimov`:

  | family | distinct | pattern |
  | --- | ---: | --- |
  | generic soldier deaths | **188** | `mil_gen_m_ale_ros_{std,crh}_V0_N_death_{regular,heavy,explosion,electric,swimming,pintle}_‹region›_{front,back,left,right}_NN`: regions `chest`, `head`, `ArmLeft`, `LegRight`, …, plus `_legacy` and spinning `vrille` variants |
  | zonal hit reactions | **172** | `{pmc_rif, vip_miter, pmc_rus, mil_hg}_m_ale_ros_std_V0_N_hit_{regular,heavy}_‹region›_‹dir›` (62 / 50 / 31 / 29) |
  | `MCH_` heavy hits | 36 | `MCH_{AR,HG}_{Std,Crh}_V0_Hit_Heavy_‹dir›` |
  | downstate | 77 | `mca_ar_std_V0_downstate_gazdeath`, `TerM_V0_N_col_fm_Downstate_to_Death`, … |
  | stumbles | 24 | `Mcm_PrnFU_NoAimStumble_V0_N_‹dir›_out_WallImpact`, … |
  | get-up | **1** | `vip_miter_col_fm_V0_N_getup_01` |
  | any `Animation` named `*ragdoll*` | **0** | — |

  A broad keyword pass also matches animal, drone, boss and cinematic deaths: 449 distinct on death
  words and 716 on hit/react/impact words. The full lists are in the scratchpad.
- **Provenance:** all 449 death-word clips and the get-up are present, by ClassID, in
  `Backups\DataPC.forge` and in the Sept 2023 pristine patch. The 28 hit-word clips absent from the
  backups sit only in `WorldMap_MaungaNui_Split` and its patch, which have no backup copy.

### VERIFIED — skeletons the 2026-08-14 Reflex3 corpus could not see

- **9,649 `Skeleton` resources, 7,192 of them nested.** 1,613 distinct skeletons occur first in a
  container, the population the 2026-08-14 sweep read by `Extension`. **285 more occur only nested.**
- Of those 285, **4 carry Reflex3 data**: `Addon_collar_midas` 15,234 B, `DRN_CIV-Farmer-Crane`
  7,138 B, `Addon_Accessories_Midas` 780 B, `Addon_hair_midas` 394 B. **221** hold the 8-byte
  header only. In **60** the `Reflex3SkeletonConstraints` hash does not occur at all; they are mostly
  `*_RTA` / `*RTAONLY` drone and boss rigs (`DRN_CERBERUS_*_RTA`, `DRN_BAAL_*_RTA`) in world cells
  and cinematic configs. *Inferred:* a null pointer; not checked field by field.

### ⚠️ CORRECTIONS

1. **"GRB ships no `LiteRagdoll` resource" (2026-08-14).** It ships 637, 88 distinct, all vanilla.
   This morning flagged the claim; this entry counts them.
2. **"No combat animations exist as forge resources… all 1,564 `Animation` resources are ambient
   NPC acting clips… the player/enemy locomotion-death-reaction bank is not in the forges"
   (2026-08-14).** Wrong. 1,564 was the first-position count. Nested beneath it are 22,261 more
   distinct clips, including 188 directional generic-soldier deaths, 172 zonal hit reactions and a
   get-up.
3. **"Ragdoll-on-death is not moddable with today's data surface… the resources aren't there"
   (2026-08-14).** The resources are there: a `RagdollSkeleton` referenced by 25 human entity
   types, player included; per-archetype damage-trigger `LiteRagdoll`s; ragdoll collision
   materials; and a death bank. **What decides a canned death versus the ragdoll is still not
   located.** So the answer moves from "absent" to "present and unmapped", not to "moddable".
4. **Parked lead #6 (2026-08-14): "13 garment-owned capsule colliders … upper body only".** The
   list is upper-body, but it names capsules of a 23-capsule whole-body `LiteRagdoll` that the cloth
   references. It is still the coat's collision set, not a death rig.
5. **This morning's metadata frame** `… | i32 recordSize | u16 0` is `… | u16 k | k × u16` (above).
6. **"Nested resources are the normal case, about 2.5 per container"** (`next-session.md`, *Don't
   repeat*). Install-wide the median is 1 and the mean 9.5; 45 % of containers hold more than one,
   and 89.5 % of resources are nested. 2.8 is the resources-forge mean. The rule the line supports
   stands; the line is corrected in place.
7. **`skeleton-reflex3-physics.md`: the four `LiteRagdoll*` sub-classes "live inside one".** GRB
   capsules use four other class hashes. Only `LiteRagdollCapsuleGroupFlags` occurs, embedded in
   every capsule, and no resource is typed `LiteRagdollCapsule`, `Shape`, `CapsuleGroupFlags` or
   `ExternalCapsule`.
8. **"All 2,469 skeletons contain exactly one inline `Reflex3SkeletonConstraints` object"
   (2026-08-14)** holds for those forge-entry skeletons, not for all of GRB's: 60 nested-only
   skeletons carry none, and the physics corpus gains 4 (above).
9. **The Walker coat collider list as transcribed on 2026-08-14** — "536-char", starting
   `Ragdoll_Head_130111906;…` — is **550 chars and starts `TP_WalkerCoat_Ragdoll_Head_130111906;`**.
   Re-extracted from `DataPC.forge`: 13 names whose lengths plus 12 separators sum to 550.

### NOT verified / open

- **What sends a death to the ragdoll instead of a clip.** Nothing is located. The next things to
  read are `GR_MaleAverage`'s `RagdollMotorParameters` / `RagdollBoneDriveParameters` (against the
  exe's `ActivationBlendTime` / `ActivationDelayed` vocabulary), the `PMC_HEAVY_RagDoll` table, and
  the DB container.
- The field layouts of `RagdollBoneData`, `RagdollConstraintData`, `RagdollMotorParameters` and
  `RagdollBoneDriveParameters`.
- In `LiteRagdoll`: the `u8 1`, the 16 group flags, the leading 24 tail bytes (mostly zero), and the
  primitive class names.
- The meaning of the world-map metadata rows' `k` values.
- Whether damage-trigger capsules pick the region-named death and hit clips. Suggestive naming only.
- Nothing was written, repacked or launched.

### Docs updated

- [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md): the
  class-hash table, the nested-only skeletons note, the sweep recipe's blind spot, and the "not a
  death ragdoll" callout.
- [`reference/resource-type-ids.md`](../reference/resource-type-ids.md): a new *Ragdolls & collision
  capsules* table replaces the `LiteRagdoll*` "never" rows; the Reflex3 row gains the nested-only
  skeletons; the metadata row is now `u16 k | k × u16`; and "the `Extension`" is pinned to the first
  record.
- [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md): open question 4's collider note
  goes from *inferred* to verified, with the transcription fixed (correction 9).
- [`meta/next-session.md`](next-session.md): the ragdoll block, parked lead #6, and the *Don't
  repeat* line (correction 6).

### Tooling

No repo tool changed. The census scripts live in the session scratchpad only:
- `census.py`: forge index → entry bytes by offset → `read_cfd` ×2 → `walk()` → metadata
  cross-check, CSV per chunk. With 4 worker processes, 78.9 GB took about four minutes on NVMe.
- `analyze.py`, `verify_meta.py`, `ragdoll_decode.py`, `anim_keywords.py` and `provenance.py`.

The method needs nothing beyond `tools/data_inspect.py` and the forge-index layout in
`tools/forge_inspect.py`.

### Method note

**A cross-check that fails is a lead, not noise.** The metadata comparison failed on 4,155
containers whose walks were complete. Following it rather than filtering it out gave the
variable-length row. Following the leftover trailing bytes gave ATK's per-container signature,
which turned "is this vanilla?" into a byte test.

---

## Entry — 2026-09-17 — ATK's XML round trip is byte-exact on BuildTables; lane 2B's edit path is now testable without launching the game

**Trigger:** the question was *what can we test that does not need a game launch?* Lane 2B step 2
(add a `Skeleton` Handle to a garment's own build table) rested on an assumption recorded on
2026-09-16 but never run: *"Edit through the XML round trip: ATK's binary `BuildRow.Write` would
write every Index as 0 (read in source, untested)."* Whether the XML path preserves a table is
decidable from files alone. Read-only throughout; every output went to the session scratchpad.

### VERIFIED — ATK has an in-memory XML→binary compiler that cannot write to your install

`ScimitarFile.ImportXml(FileModel)` — the GUI's *Import XML* — is an `OpenFileDialog` wrapped around
`XmlUtils.CompileXml(string file, string outputFileName)`, which writes the compiled resource to a
path. There is a **second overload**:

```csharp
public static byte[] CompileXml(Stream fstream)
```

It reads the processing instruction, falls through to the generic branch, dispatches on the root
element's **CRC32** through `ScimitarClassRegistry`, builds the object with
`ScimitarClassReader.Read(XmlReader, Game)`, and returns `ScimitarFile.SerializeStream(ActiveGame)`
— `WriteHeader` + `Data.Serialize`, i.e. `[FileHeader][payload]`, exactly the bytes ATK's own unpack
writes to a file. **The overload has no output path at all**, so the whole edit path can be
exercised with nothing on disk to overwrite.

> ⚠️ **The file-path overload's return value is inverted.** `ImportXml` reads
> `if (XmlUtils.CompileXml(openFile.FileName, Model.Path)) throw new Exception("Failed to compile
> XML.")` — **`true` means failure.**

> ⚠️ **`Directory.SetCurrentDirectory` moves the *process* working directory.** `export_xml` and
> `prime_filelist` point it at the ATK folder to satisfy the `GameFileList` gate. A plain Python
> `open(path, "w")` with a relative path during that window lands in the **ATK install**, not your
> scratchpad. Three files were written into `E:\Anvil Toolkit\` this session before it was noticed,
> and moved back out; nothing was overwritten.

### VERIFIED — 2,443 of 2,444 BuildTables recompile byte-identical

Every `BuildTable` in the base `TEAMMATE_Template` container (`28398_-_TEAMMATE_Template.data`,
`DataPC.forge`) was exported with `WriteXml`, recompiled with `CompileXml(Stream)`, and compared
against `header + payload` from this repo's own container walk:

| | |
| --- | ---: |
| BuildTables in the container | 2,444 |
| **byte-identical after export → recompile** | **2,443** |
| genuinely different | **1** |
| errored | 0 |
| wall clock | 815 s |

Sizes ranged from 466 B to `PLAYER_headCFG` at 381,753 B. **This settles the open question:** through
XML, row-component `Index` values survive — the binary `BuildRow.Write` concern does not apply to
this path.

### VERIFIED — an edit produces exactly the intended byte delta, and reads back

Two edits on `TP_PANT_Kilt` (1,182 B), applied to the exported XML and recompiled in memory:

1. **Repoint.** The Index-10 `Skeleton` Handle, `Player_Kilt_Addon` (1889064665537) →
   `Vest_Generic_Addon` (1439949285021). Result: **same size, 5 bytes differ, at offset 791** — and
   those 5 are precisely the bytes in which the two ClassIDs differ (both share the high
   `01 00 00`). Nothing else moved.
2. **Add a rig where there was none.** A new `Skeleton` Handle at Index 30 appended to row 0.
   Result: **+25 B**, 1,055 of 1,182 bytes untouched (89.3 %). The delta is a 4-byte row
   component-count bump `07 00 00 00` → `08 00 00 00` at offset 669, plus a clean 25-byte append:

   ```
   1e 00 00 00 | 7c cb ae 24 | 00 00 12 00 | 00 00 00 00 | 00 | 9d 66 aa 43 4f 01 00 00
   Index 30    | Skeleton    | Handle      | Unk00       |    | ClassID 1439949285021
   ```

   That is the row-component layout recorded on 2026-09-16 — `i32 Index | u32 DataType |
   u32 Type | u32 Unk00 | u8 | u64 ClassID` — **confirmed from the write side**, having previously
   been read out of `BuildRow.Read` and out of existing bytes only. 25 B is its exact size.

Feeding the edited bytes back through ATK's own reader: `Failed=False`, `ID` preserved, 2 rows, row 0
now carrying **8** components with `Skeleton` handles at Index 10 *and* 30, row 1 untouched at 7.

### ⚠️ CORRECTION — four of the sweep's five "differences" were the sweep's own bug

The first full sweep reported 5 differing tables. Four were an artefact: `export_xml` selects a
resource by `name` and takes `index=0`, while the comparison loop walked resources — and **4 names in
this container are used by 2 resources each** (`Head_R6_Mozzie`, `TP_CurlyCrewForHelmetGoggles`,
`TP_SidePartForHelmetGoggles`, `TP_CrewForHelmetGoggles`). So copy A's recompiled bytes were being
diffed against copy B's original; `Head_R6_Mozzie` "grew" 466 B → 1,317 B, which is just the other
copy's size. Re-run with the index matched to the ClassID, **all eight of those resources are
byte-identical**.

*Carry forward:* **select a resource by ClassID, not by name.** A name is not unique inside a
container, and a name-keyed comparison invents differences that are not there.

### VERIFIED — the one real exception, and what class of component it is

`Animation_HasMediumOrHeavyVest` (ClassID 1181262884888): **383 B → 282 B**, first 280 bytes
identical, 101 bytes lost. Its row carries a component with

```
DataType 3646974326 (KinoReplaceIdentifier) | Type 0x150000 | Unk00 512 | <BaseObjectPtr/>
```

`Type 0x150000` is an **embedded object**, not a Handle — and ATK's XML writer emits it as an empty
`<BaseObjectPtr />`, so the recompile has nothing to rebuild it from. The lost 101 bytes include a
16-byte GUID and three 32-bit hashes.

Only **2** of the 2,444 tables carry a `KinoReplaceIdentifier`/`0x150000` component, and the other,
`tag_VestNONE`, round-trips fine: its one is a *column declaration* with a genuinely empty pointer,
so nothing is dropped.

> **The rule this gives:** the XML round trip is lossless for `Handle` (`0x120000`) and `Reference`
> (`0x1C0000`) components — which is what `Skeleton`, `GraphicObject` and `SoftBody` assignments are,
> i.e. everything lane 2B and the cloth work edit — and **lossy for a row component that embeds an
> object (`0x150000`) with real content**. Before editing an unfamiliar table, check it for
> `0x150000` row components, or simply round-trip it unmodified first and compare.

### NOT verified / open

- **Nothing was written and nothing was loaded.** This is still ATK's arithmetic, not the engine's
  opinion. The wall from 2026-09-09 has not moved: no modified mesh, skeleton or table has ever been
  confirmed to load in GRB.
- Whether the engine honours a row component whose `Index` has no same-typed column declaration
  (still open from 2026-09-16; both installed holster mods do it).
- Only `TEAMMATE_Template`'s base copy was swept. The patch copy and `PLAYER_Template` are untested,
  as are the other XML-backed types (`Material`, `TextureSet`, `EntityBuilder`).
- `LODSelector` is **not** XML-round-trippable: ATK's reader fails on GRB's version outright
  (`Failed=True`, every LOD null, and `WriteXml` then throws a `NullReferenceException`). Discovered
  incidentally; see the rig-census entry.

### Tooling

- [`tools/atk_bridge.py`](../tools/atk_bridge.py): `read_object(header, payload, atk_type)` split out
  of `read_typed`, so a caller holding a resource's bytes — from a forge, never unpacked — can use
  ATK's readers without a path. `read_typed` now delegates to it; the Walker coat still reads
  1816/3263, `Failed=False`.
- Scratchpad only: `xml_roundtrip.py` (one resource), `xml_sweep.py` (a whole container),
  `xml_edit_test.py` (substitute text in the XML, recompile, localise the byte delta),
  `xml_add_test2.py` (add a row component, then read the result back through ATK).

### Method note

**A sweep that reports failures is worth more than one that reports none — but only after the
failures are attributed.** Five differences turned into one real finding and one bug in the
measuring instrument. Quoting "2,439 identical" without chasing the other five would have understated
ATK and hidden the `0x150000` caveat, which is the only part of this that can actually bite a modder.

---

## Entry — 2026-09-17 (second) — The rig census: 117 of 148 physics rigs really do move a mesh, and vanilla *does* move a garment body with bones

**Trigger:** the 2026-09-16 (evening) correction left route 2B with a hole in it. The trench-coat
exemplar was gone — `Tsec_Trench_AddonSkeleton` drives bones no trench mesh is weighted to — and the
conclusion written down was *"no vanilla bone-only flowing garment to copy; a poncho would be a new,
hand-weighted chain rig."* That was based on **five rigs checked by hand**. The obvious next move is
to check all of them, which needs no game launch. New tool:
[`tools/rig_census.py`](../tools/rig_census.py). Read-only; containers read straight out of the
forges by offset, nothing unpacked, nothing written.

### VERIFIED — the census

Every `BuildTable` row in `TEAMMATE_Template` (base) and `PLAYER_Template` that assigns a `Skeleton`
Handle, joined to that rig's Reflex3 record-head bones and to the per-bone weights of the meshes in
the same row:

| | |
| --- | ---: |
| BuildTables that assign a Skeleton | 1,007 + 6 |
| **physics-carrying rigs assigned** | **148** |
| — **drive a mesh** (weight on a record-head bone) | **117** |
| — drive none of the meshes in their own rows | 22 |
| — no mesh reachable from the row (*not evidence either way*) | 9 |
| rig ↔ mesh pairs measured | 694 |
| rigs whose Reflex3 blob parsed only partially | **0** |
| mesh reads where the parsed joint offset disagreed with ATK's own decode | **0** |
| wall clock | 47.5 s |

### VERIFIED — vanilla moves a garment BODY with bones, not only danglers

The 2026-08-14 → 2026-09-16 picture was "Reflex3 swings hair, straps and vest rigs." It swings more
than that. Highest weight-on-driven-bones, per rig, for garment-shaped rigs:

| rig | physics | driven bones | mesh | verts | weights on **driven** | on parents |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| `Vest_Generic_Addon` / `Female_Vests_generic_Addon` | 40,403 B | 9 | `TP_Tacvest_DEVGRU_NJPC_ATAK_LOD0` | 60,344 | **41,944** | 0 |
| `Nomad_Vest_511_PlateCarrier_Addon` | 41,699 B | 9 | `TP_NOMAD_LoadOut_LOD0` | 26,354 | 25,860 | 0 |
| `addon_collar_samFisher` | 7,540 B | 11 | `Tpri_Top_SamFisher_LOD0` | 11,978 | 8,786 | 31 |
| `Addon_Collar_PunkJacket` | 4,428 B | 5 | `TP_Top_Metal_PunkJacketB_D0_LOD0` | 5,755 | 5,376 | 498 |
| **`Addon_body_samFisher`** | **21,381 B** | **22** | `Tpri_Top_SamFisher_LOD0` | 11,978 | **5,105** | **0** |
| `ShoulderPads_Addon` | 7,387 B | 4 | `TP_Shoulder_OutcastC_B_LOD0` | 6,815 | 3,627 | 3,397 |
| `BodarkPlates_Addon` | 26,510 B | 21 | `TP_Tacvest_Sniper_ForFleeingMan_LOD0` | 4,810 | 2,238 | 2,839 |

- **`Addon_body_samFisher` is the find.** 22 constrained bones driving a **torso garment**
  (`Tpri_Top_SamFisher_LOD0`), 5,105 weight entries on record-head bones and **zero** on parents —
  so the mesh is painted onto the chain itself, not merely anchored to it. Together with
  `addon_collar_samFisher` (11 more bones on the same top) this is the nearest vanilla analogue to a
  soft outer garment moved by a bone chain.
- **`Vest_Generic_Addon` is the best-trodden path,** not the most dramatic: 9 driven bones, assigned
  from **174 rows** across 197 distinct meshes, with 0 weight on parents everywhere. If a player
  garment is going to hang off an existing physics rig, this is the one vanilla exercises hardest.
- The backpack family dominates by volume — 46–62 KB of constraints, 9–33 driven bones, and their
  own packs weighted to them (`TP_Backpack_Fixit_LOD0`, 30,213 entries; `…Nomad_AMP24`, 29,686).

### VERIFIED — a rig assignment does NOT imply the mesh is painted for it

The same rig moves one garment and not another, in vanilla:

| rig | mesh | weights on driven | on parents |
| --- | --- | ---: | ---: |
| `Addon_Collar_PunkJacket` | `TP_Top_Metal_PunkJacketB_D0_LOD0` | 5,376 | 498 |
| `Addon_Collar_PunkJacket` | `TP_Top_PunkJacketB_D7_LOD0` | **0** | 1,104 |
| `Addon_Collar_ArmyJacket` | `TP_Top_ArmyJacket_D7_LOD0` | **0** | 1,966 |
| `BodarkPlates_Addon` | `TP_Tacvest_Sniper_ForFleeingMan_LOD0` | 2,238 | 2,839 |
| `BodarkPlates_Addon` | `TP_Top_VKBO_heavyNPC_LOD0` | **0** | 1,407 |

So "vanilla assigns this rig to that item" is **not** evidence the item moves. That is the same trap
the trench coat set, and it is not a one-off. **Weight painting is the assignment that matters**;
the build-table row only makes the rig available.

`Player_Kilt_Addon` re-confirms it from the census rather than by hand: 394 B, 1 driven bone, and
**0** weight on it across all four meshes in the kilt's row — the kilt moves by cloth.

### ⚠️ CORRECTION — a first run of this census said 23 of 148, and it was wrong

The first pass read joint indices and weights at a **fixed** vertex-buffer offset (24 and 28), taken
from the Walker coat. That is right for stride 36 and wrong for most garments: GRB uses at least

| stride | joint block at | example |
| ---: | ---: | --- |
| 32 | 24 | `TP_Backpack_UsGov_MolleII_Rucksack_LOD0` |
| 36 | 24 | `TP_Tacvest_Walker_Coat_LOD0` |
| 48 | **32** | `TP_Backpack_wStraps_Hill_LOD0`, `Tsec_IanBlake_Trench_LOD0` |

At stride 48 the fixed offset reads part of the normal/tangent block as weights, and a fully skinned
mesh comes back with **zero** weighted bones. `TP_Backpack_wStraps_Hill_LOD0` — measured at 1,885
weight entries by hand on 2026-09-16 — read as 0, which is what exposed it.

**Fixed:** the offset is now parsed out of `VertexFormat` (`Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_
Binorm4ub_Tex2s_Joint4_Col4ub` etc., `JointN` = N index bytes then N weight bytes), the parsed tokens
must sum to the mesh's own stride, and the result is cross-checked against ATK's own `PackedJoints`
decode before it is used — with a per-vertex ATK fallback when they disagree. In this census all 694
mesh reads took the fast path and **all 694 agreed**.

*Carry forward:* **a vertex-buffer offset is per-format, never per-game.** The single hardcoded
offset in `atk_bridge.summarize()`'s influence histogram has the same shape of bug and should be
read with that in mind (it reports influence counts, not identities, so it degrades to noise rather
than to a wrong name).

### NOT verified / open

- **Nothing was launched.** "This mesh carries weight on bones this rig drives" is much stronger than
  the trench-coat premise it replaces, and still not the same as watching it move.
- **What the 22 "drives nothing in its own rows" rigs are for** is open — including
  `Tsec_Trench_AddonSkeleton`'s 48 constrained bones, unchanged since 2026-09-16.
- The 9 "no mesh in the row" rigs include `Regular_Male_Reflex_SklAdd` (107,350 B, **72** driven
  bones, the largest in the game) — assigned player-wide from `PLAYER_SkelAddons`, whose rows carry
  no mesh at all. What it drives is unmeasured here, not absent.
- LOD0 only. `--all-lods` exists and was not run over the whole corpus.
- Only `TEAMMATE_Template` (base) and `PLAYER_Template` were censused; NPC containers were not.

### Tooling

- **New:** [`tools/rig_census.py`](../tools/rig_census.py) — the whole join, three verdict buckets
  (*moves* / *no weight* / *no mesh to check*), `--csv`, `--grep`, `--all-lods`, `--limit`.
  Documented in [`tools/README.md`](../tools/README.md).
- [`tools/forge_inspect.py`](../tools/forge_inspect.py): new `forge_entries(path)` — every entry with
  its **offset and length**, so a container can be read out of a forge without unpacking.
  `parse_forge_index` deliberately drops those; `skeleton_reflex.skeleton_entries` is the
  Skeleton-only version of the same walk.
- [`tools/data_inspect.py`](../tools/data_inspect.py): new `read_container_bytes(b, oodle)`;
  `read_container(path, …)` now delegates to it.
- [`tools/reflex3.py`](../tools/reflex3.py): new `blob_from_files(files)`; `load_blob(path, …)` now
  delegates to it.
- [`tools/atk_bridge.py`](../tools/atk_bridge.py): `read_object(header, payload, atk_type)` (see the
  first 2026-09-17 entry).

### Method note

**Three buckets, not two.** "No mesh was reachable from this row" is not "this rig drives nothing",
and collapsing them would have written off `Regular_Male_Reflex_SklAdd` — 72 driven bones — on the
strength of having found nothing to look at. The bucket that says *I could not check* is the one
that keeps the other two honest.

**And a measurement that contradicts a hand result is the measurement's problem first.** The
backpack that read as unweighted had been counted by hand three weeks earlier. Trusting the older,
smaller, slower number over the new automated one is what turned a wrong headline (23 of 148) into
the right one (117 of 148).

---

## Entry — 2026-09-18 — The render↔sim wrap is DECODED: four quantized barycentric mappings, a per-vertex table, and a vanilla rebind

**Trigger:** lane 2A's parked lead #1b — *"the 22 sections ATK does not model… best sub-target: the
4403–4410 block"* — picked because it needs no game launch. It went much further than the block:
it closed the two static blockers the wrap has carried since 2026-07-01 (*"the 6-u16 weight
encoding"* and *"the record↔render-vertex correspondence… hit a static-analysis wall"*). Read-only
throughout; cloths read from the unpacked `Extracted\` tree, render meshes straight out of the forges
through ATK's reader. New tool: [`tools/clothmap.py`](../tools/clothmap.py).

### VERIFIED — the "12-byte counters" are quantization headers, and the buffers are u8

The 2026-08-09 table called §4403/4405/4407/4409 *"12-byte counters"* and §4404/4408 *"4-byte
elements"*. Neither is right. Each 12-byte section is three **floats** `{scale, min, max}`, and in
every header `(max − min) / scale = 254.5` to four digits. The buffers are **u8**, dequantized as
`min + byte × scale`, and every one of them spans **exactly 0…254**. §4376, §4377, §4379 and §4380
(ATK-unmodelled, "12 B constant") are **four more** headers of the same form.

### VERIFIED — §4404–§4410 are a SIMD-packed copy of half of each wrap record (156/156 bodies)

Walker LOD0's §4406 holds exactly **1,268** values and the stored wrap has **1,268** records; LOD1:
**956** and **956**. Byte for byte, in every one of the 156 bodies:

| section | = | layout |
| --- | --- | --- |
| §4406 | the wrap record's byte 10, record order | planar |
| §4410 | the wrap record's byte 11 | planar |
| §4404 | record bytes 2 and 6 | **AoSoA-4**: `[b2 of rec 0..3][b6 of rec 0..3][b2 of rec 4..7]…` |
| §4408 | record bytes 3 and 7 | AoSoA-4 |

Every pad byte — the partial last AoSoA block and the tail up to a multiple of 16 — is **the section's
own byte 0**. (A first sweep reported §4404 matching in only 24 bodies; the partial-block rule was the
difference, and the corpus is what found it.)

### VERIFIED — the wrap record is 12 independent quantized bytes, not six u16s

That is why it never decoded as a normalized barycentric (*"sums to ~1.2–1.5"*, 2026-07-01): it was
being read as six little-endian `u16`s, pairing bytes that belong to different quantities. The 12 bytes
are a **3 × 4 matrix** — rows `u, v, h`, columns **position, normal, tangent, binormal** — the four
vertex attributes of GRB's render format (`Pos…Norm…Tan…Binorm…`):

```
record (20 B):  u8 u[pos,nrm,tan,bin] | u8 v[pos,nrm,tan,bin] | u8 h[pos,nrm,tan,bin] | u16 sim[3] | u16 1
```

Headers: position `(u,v)` = §4376, `h` = §4377; normal §4379/§4380; tangent §4403/§4405; binormal
§4407/§4409. The same 16 floats are also stored in the wrap block itself (below), and they equal the
sections in **156/156** bodies — once each body's *right* §4374 group is used (next heading).

### VERIFIED — the geometry: this rebuilds the real render mesh from the sim cage

Decode, for a record with sim triangle `(x₀, x₁, x₂)`, cage vertex normals `(n₀, n₁, n₂)`:

```
weights  w = (u, v, 1 − u − v)                     ← NOT (1−u−v, u, v)
position P = Σ wᵢ · (xᵢ + h · nᵢ)
N̂_P      = unit(Σ wᵢ · nᵢ)                          (at the POSITION's barycentrics)
normal / tangent / binormal = unit( Σ w'ᵢ · xᵢ + h' · N̂_P − P )     their points sit at |Q−P| ≈ 1
```

Checked against the render mesh through the table (next heading) — the exact correspondence, not a
nearest-neighbour guess:

| | Walker LOD0 (1,268 verts) | corpus: 87 distinct cloth LODs, 489,472 verts |
| --- | ---: | --- |
| position | median **0.384 mm**, p99 1.14, max 3.55 | per-cloth median 0.035–1.36 mm, **median 0.45 mm** |
| normal | 3.8° | median-of-medians 3.9°, none flipped |
| tangent | 2.9° | ~3° typical |
| binormal | 1.6° | ~2° typical; **anti-parallel (~174°) in 32 cloths**, almost all ghillie |

The losing conventions were ruled out, not assumed: `A + u(B−A) + v(C−A)` is ~12 mm — no better than
the sim-triangle-centroid control at 13 mm — and offsetting along the flat face normal instead of the
interpolated vertex normals leaves a 4 mm p90. The render/binormal convention differs in 32 cloths;
normals and tangents agree there, so it is a sign convention, not a decode error.

> ⚠️ **ATK's `Vertex.Position` is BEFORE `Mesh.Scale`.** These garment meshes have `Scale = 2.0`;
> without it the render mesh sits at exactly half size against its own cage. Anything comparing ATK
> positions to cloth, skeleton or world data must multiply.

**Why LOD1 is looser (1.36 mm vs 0.38 mm on the Walker coat):** a coarser cage (66 vs 170 vertices)
puts render vertices far outside their triangles, so position `u,v` spans [−2.4, 3.2] instead of
[−0.26, 1.08] and the same 8 bits step ~4× coarser. The worst cloths are ghillie arms (p99 up to
31 mm); every median is under 1.4 mm.

### VERIFIED — the table in front of the records is the record↔render-vertex map

The 2026-07-01 reading was *"a 0xFFFF-delimited table that groups the 1268 record indices into ~547
buckets… not mesh-buffer order"*. It is `u16 table[renderCount]` — **one entry per render vertex**:
that vertex's record index, or `0xFFFF` = *not cloth-driven, skinned only*. The "~547 delimiters" are
the **548** unbound vertices (1,816 − 1,268). The non-`FFFF` entries run 0, 1, 2… in order in
**156/156** bodies, so **records are in render-vertex order**.

`clothwrap.py` had the table one `u16` short: its record 0 "flag" (`0xFFFF`) is the table's last entry,
and the per-record "flag" is really a trailing `u16` that is `1` in all 868,875 records. The bytes its
`--diagnostic` edits (the three sim indices) are the same bytes either way, so the 2026-07-01 ghillie
edits changed what they meant to.

### VERIFIED — the block is self-describing, in dwords (156/156)

```
+0    u32 1, u32 0 ×12
+52   u32 bufferSize          dwords, counted from +56
+56   u32 tableOffset = 18    dwords from +56
+60   u32 recordsOffset       dwords from +56  = 18 + ⌈renderCount / 2⌉
+64   f32 min_uv[4] · scale_uv[4] · min_h[4] · scale_h[4]      (pos, nrm, tan, bin)
+128  u16 table[renderCount], padded to 4 bytes
      record × bound (20 B)
```

Walker LOD0: `7266 = 5 × 1268 + 926`, `926 = 18 + ⌈1816/2⌉`. Offsets in 32-bit words and quantization
in vec4 groups is a **GPU-buffer layout** — *inferred:* the render mesh is deformed by a compute shader
reading this block as-is. An odd `renderCount` (e.g. the ghillie hood's 40,317) is what exposes the
4-byte table padding; the Walker coat's counts are even.

### VERIFIED — `MeshMappingsCount` counts §4374…§4380 groups; exactly one is the render mapping

Bodies carry 1, 2 or 3 groups of `§4374, §4376, §4377, §4379, §4380` (plus §4389–§4393), in the
proportions **{1: 6, 2: 123, 3: 27}** — exactly the §4356 `MeshMappingsCount` distribution recorded on
2026-08-09, and `6 + 2·123 + 3·27 = 333`, the occurrence count of every one of these sections. So:

- **One group per mesh mapping.** Exactly one per body has §4374 byte 8 = `1`: the render mapping.
  §4374 = `i32 renderCount | i32 ? | u8 1 | i32 bound (0 when every vertex is bound) | …`; byte 13 is
  `1` iff some vertex is unbound. Render count 156/156; bound 127 + 29 = 156/156.
- **The others are LOD↔LOD cage mappings.** In all 177 flag-0 groups, the first `i32` is **another
  LOD's sim vertex count**, and where they carry a §4386 name (27) it is the other LOD's `Sim_…` body.
- **§4386 is each mapping's target-mesh name**: `<Mesh>_VIS_0x…` for every render mapping (156/156).
- It is not always group 0: in 16 bodies the render mapping is group 1. Looking only at the first copy
  is what made 16 bodies "fail" the header comparison in the first sweep.

This answers the 2026-08-09 open question *why `MeshMappingsCount` exceeds the §4395 enabled slots*:
§4395 enables the **render** mappings (always slot 0); the extra count is the LOD↔LOD mappings.

### ⭐ VERIFIED — vanilla ships a cloth REBIND, and it shows how

The 2026-08-09 note said the Bodark trench cloth was *"a copy, not a shared reference"* of Blake's.
Decoded, it is more than that:

| | `IanBlake_TrenchCoat_Cloth` | `TP_Top_Bodark_Trench_Cloth` |
| --- | --- | --- |
| sim body name | `Sim_Tsec_IanBlake_Trench_LOD0_…A17` | `Sim_Tsec_IanBlake_Trench_LOD0_…3C9` |
| sim cage (positions, normals, triangles) | 186 verts | **byte-identical** |
| §4386 mapping target | `Tsec_IanBlake_Trench_LOD0_VIS` | **`TP_Top_Bodark_Trench_LOD0_VIS`** |
| render verts / cloth-driven | 5,206 / 2,243 | 5,198 / 2,243 |
| rebuilds | Blake's mesh, median 0.377 mm | **Kropotkine's mesh, median 0.417 mm** |
| records identical to Blake's | — | **0 of 2,243**; different quantization header |

**Ubisoft kept Blake's simulation cage and regenerated only the mapping** for a different render mesh.
That is Sami's north star — *put an existing garment's cloth physics onto a new mesh* — done in
shipped content, and it bounds exactly what a rebind has to rewrite: the mapping block, §4374,
§4376–4380, §4386, §4403–4410. Not the cage, not the constraints. (The two meshes are close variants —
8 vertices apart — so this proves the mechanism, not that an arbitrary mesh will look good.)

### ⚠️ CORRECTIONS

1. **§4403/4405/4407/4409 are not counters** and §4404/4408 hold u8, not 4-byte elements
   (2026-08-09, `reference/cloth-section-types.md`). The "size(4404) == 2 × size(4406)" rule is
   approximate: both are padded to 16 separately (2,544 vs 1,280 on Walker LOD0).
2. **The wrap's "6-u16 weight encoding"** (2026-07-01) is 12 u8 quantized values; **"records carry no
   render index… not mesh-buffer order"** is wrong — the table is the index and the order *is*
   mesh-buffer order. **The record layout** `[u16 flag][6×u16][3×u16]` is
   `[12×u8][3×u16][u16 1]`, one `u16` later.
3. **"The render mesh does not store a per-vertex binding"** (2026-07-01) still holds — the binding is
   stored in the *cloth*, per render vertex, which is what makes a rebind a cloth-side edit.

### NOT verified / open

- **Nothing was launched.** This is a static decode verified against the game's own meshes to
  sub-millimetre; whether the engine *drives* the render mesh from it at runtime is still in-game
  unvalidated, and lane 2 STEP 1 (does a modified cloth load at all?) still gates any shipping edit.
  The layout (dword offsets, vec4 quantization) makes a GPU skinning path the natural reading.
- §4374's second `i32` (Walker LOD0 1,432, LOD1 840) and its last bytes.
- **§4389–§4393** occur 333 times — once per mapping group, like §4374–§4380 — and are small
  (multiples of 16). *Inferred:* per-mapping data; not decoded.
- Where the LOD↔LOD mappings' own records live; only their headers were seen.
- Why only tangent and binormal get SIMD copies in the MotionBody, while position and normal get only
  headers there.
- The 32 anti-parallel binormal cloths: which sign the engine uses.

### Tooling

- **New:** [`tools/clothmap.py`](../tools/clothmap.py) — decodes the block, dequantizes, cross-checks
  it against the MotionBody (11 checks per body; **1,716/1,716 pass** across 156 bodies), and with
  `--install` or `--mesh` rebuilds the render mesh from the cage and reports the error. Stdlib for the
  decode; ATK only for reading the mesh.
- [`tools/clothwrap.py`](../tools/clothwrap.py): docstring corrected to the decoded layout; behaviour
  unchanged (its edits already hit the right bytes).
- [`tools/motioncloth.py`](../tools/motioncloth.py): names for the 13 sections decoded here.
- [`tools/cloth_inspect.py`](../tools/cloth_inspect.py) (and the GUI's tip): no longer says a
  `Sim_<Mesh>_LOD<n>` piece *"is bound to that exact mesh"* — the Bodark cloth disproves it. It now prints
  the mesh each piece actually drives, from §4386 (`drives the visible mesh: TP_Top_Bodark_Trench_LOD0`).

### Method note

**The coincidence was the way in, and the corpus was the referee.** The first hypothesis — that
§4404's 1,272 `u16`s *were* the wrap — died in the first dump, but it put the Walker's record count
next to §4406's length, and 1,268 = 1,268 did the rest. After that, every "that fits" was run against
all 156 bodies before it was believed; that is what found the table padding, the AoSoA pad rule and
the multi-group §4374 — each of which looked like a failure of the decode on first sight, and each of
which was a rule the Walker coat alone could never have shown.

---

## Entry — 2026-09-20 — The Reflex3 physics record is fully decoded, the blob's grammar is read, and vanilla chain recipes are extracted

**Trigger:** lane 2B needs a poncho rig *authored*, not copied (2026-09-16: no vanilla garment
flows on bones alone), and authoring needs the whole physics record. The 2026-08-14 decode had left
`param[0..3]`, `param[5..8]`, every non-physics type and the record boundaries as guesses. Corpus:
every Reflex3 blob in the SylG5 install — 512 skeleton entries carry one, 204 distinct — pulled by
forge index and Oodle-decompressed into the session scratchpad; ATK 1.3.1 decompiled with
`ilspycmd -p`; the `GRB.exe` string table. **Read-only on the game.**

### VERIFIED — the record grammar, from a self-delimiting parse of all 204 blobs
- **The August acid test was vacuous.** "The walk consumes 204 of 205 blobs exactly" was true by
  construction: record ends came from scanning for the next record head, so the last record always
  ran to the end of the blob. Nothing about the boundaries in between had been checked.
- **A bone in a record is 264 bytes, not 72:** `u32 BoneID | u32 ParentBoneID | 4 × matrix`, and a
  record carries one such BoneInfo per constrained bone **and per target**. The physics record's
  constrained bone has five matrices.
- **Type 9's "extra constant `0x01`" is a count** — 1 in 790 records, 5 in 476, 12 in 114, 4 and 2
  in the rest: the number of constrained BoneInfos that follow. The trench coat's two type-9 records
  each orient twelve bones under `Spine2` and the shoulders.
- **Bones are also referenced by name.** A BoneID of `0xFFFFFFFF` is followed by a length-prefixed
  string — `Spine2`, `LeftShoulder`, `LeftForeArm`, `T_BackPack`, `T_SpineTrenchCoat`,
  `L_LeftArmNoRoll` — with the parent hash still present (`LeftForeArm`'s parent is `LeftArm`, CRC32
  confirmed). Pose names are strings too: `Default`, `left`, `back`, `right`, `down`, `up`, `Pose_6`,
  inside type-9 records.
- **Two record types were hiding in the old "tails": 11 (218 records) and 8 (1).** Type 11 has a
  count byte like type 9; every one of its BoneIDs resolves to a bone of its skeleton.
- **Self-delimiting grammars, checked by landing on the next record's type byte:** type 21 (1,353 of
  1,362; the other nine land on a type-8/11 record), type 6 (470 of 472), type 19 (115 of 115), type
  5 (167 of 174), type 24 (15 of 19). Types 7, 9, 11, 20 and 23 are still located by scanning. **All
  204 blobs now read to their last byte** — 4,505 records, BoneID resolving for 4,081 of 4,088
  against each skeleton's declared bones.
- **Hinge (type 6):** `BoneInfo | u8 n | n × { BoneInfo target ; f32 weight } | u8 u8 | unit quat |
  u8 | u32`. Weights are percentages (50 + 50, 30 + 70, 100).
- **Type 23** is a 69-byte marker — `u32 2` (or 3) and an identity matrix — that sits before type-9
  records; four weapon rigs open with one. The 84 "type-23 records" of August that carried a bone
  hash and a tail were bytes inside other records.
- **Type 24** is what the scarf (five records) and the NVG straps use instead of the swing record:
  one target, one limited angle pair, three `±π` pairs, a quaternion and a matrix; 677 bytes.

### VERIFIED — the physics record (type 21), all 1,362
```
u8 21 | u32 BoneID | u32 ParentBoneID | 5 × matrix
| 5 × { u8 gate ; if 1: f32 min, f32 max }     slide X, Y, Z (metres) ; swing 1, swing 2 (radians)
| f32 × 9                                       [p0 … p8]
| [matrix]                                      5 records only; unannounced
```
- The "three flag bytes" of August are the first three gates. The light-machine-gun rigs have them
  set: slide limits of ±0.5 mm and 2.5 mm, spring 20, damping 0.95/0.98. Slot patterns: two swings
  1,272; one swing 68; slide X+Y 15; slide X+Y+Z plus one swing 5.
- **Matrices:** `m0 = m1 =` the bone's local bind transform from the skeleton's own `Bone` record
  (1,314 of 1,362; the rest a rotation away); `m3 = m4` always, `= m0` in 1,194, a pure rotation
  from it in 146, **scaled** in 7; **`m2` = the parent bone's transform in character space** —
  `W · G_body(attach) · G_addon(parent)` with `W` a 90° turn about the vertical axis and a lift of
  0.964 m, exact to 2 cm for every record of the kilt, Casper hair, Rosa hair, the trench coat and
  the Hill backpack against `Regular_Male_Body_Skl`; the Herzog and Layla rigs fit the same `W` with
  lifts of 0.758 and 0.845 m.
- **`p4` = 9.8 (1,352), `p5` = 1.0 (1,352), `p6` = 1.0 (1,348), `p7` = `p8` = 0.** `p6` is 0 on
  seven knife and rifle rigs and one backpack.
- **Parameter presets, by rig:** hair strands `(0.4→0.1, 0, 0, 0.6)`; every backpack body
  `(5.0, 0 or 25, 0 or 1, 1.0)`; zipper pulls, straps, kilt, trench panels `(0.2, 0, 0, 0)`; ponytail
  `(0.2, 0, 0, 0.8)`; slide records `(0.8, 20, 0.95, 0.95 or 0)`.
- **A GRB `Bone` record** is `u8 | u64 local ID | u32 hash 2507411529 | u32 Name | ObjectPtr Parent |
  ObjectPtr Mirror | Vector4 GlobalPosition | Quat GlobalRotation | Vector4 LocalPosition | Quat
  LocalRotation | u8 | u8 | i32 | …` (ATK `Bone.Read`, GRB branch); a null pointer is the single byte
  `03`, a link is `02` + `u64`. Add-on skeletons put their attach bone (`Hips`, `Head`, `Spine2`) at
  the origin as their root.

### INFERRED — parameter names
| # | name | why |
| ---: | --- | --- |
| 0 | mass | 5.0 on every whole backpack, 0.2 on zipper pulls and hair, 0.4 → 0.1 down a strand, 0.8 on gun parts. A damping term does not take the value 5 on the heaviest object in the set |
| 1 | spring constant | 20 on every slide record, 25 on backpacks (spring-returned), 100 twice; ATK's `SpringConstant` |
| 2 | slide damping | 0.95 / 0.98 only with slide on; ATK's `DampingConstant` |
| 3 | unresolved | 0 default, 0.6 hair, 0.8 ponytail, 1.0 backpacks, 0.95/0.98 with slide — swing damping or centre of mass both fit |
| 5, 6 | gravity factor, wind factor | 1.0 defaults; wind 0 on knives |

`GRB.exe` carries `gravityFactor`, `springConstant`, `centerOfMass` and `blendWeight` as strings, but
they sit in Havok's reflection tables, not next to the `Reflex3_*_Constraint` names — the exe did
not settle the order. The thirteen Reflex3 class names it does carry include four ATK lacks:
`RotationExpression`, `Double_BallJoint`, `Measurement`, `Engine`.

### ⚠️ CORRECTIONS
1. "Type 9 carries one extra constant `0x01`" (2026-08-14, fourth) — a count.
2. "`tail := u8×3 flags | gated pairs | f32×9`" (2026-08-14, third) — five gated slots, no flag bytes.
3. "The walk consumes 204 of 205 blobs exactly" — vacuous, see above.
4. "`param[0]` … damping-shaped" — mass-shaped; the hair strand's `0.4 → 0.1` is the same gradient
   read as mass.
5. "The record head is `BoneID | ParentBoneID | InitTransform`" — the head is a full four-matrix
   BoneInfo, and targets carry one each; `InitTransform` is the first of the four.
6. `reflex3.py`'s 2026-08-14 physics decoder mis-read the 20 slide records (it skipped three bytes,
   then hit a gate value it did not expect) — fixed.

### NOT verified / open
- `p3`, `p7`, `p8`. What feeds the wind factor.
- Whether the runtime reads `m2` and `m3/m4` or recomputes them from the skeleton.
- The type-9 body beyond its shape: the 87-byte entries (three bytes, four vec4, five floats) and the
  pose blocks. Types 20 and 8. The 22-byte and 131-byte trailers of types 5 and 24.
- Nothing was written, repacked or launched.

### Docs and tools
- [`tools/reflex3.py`](../tools/reflex3.py) rewritten: self-delimiting parse for types 21, 6, 5, 19,
  24, scan for the rest; the five-slot physics layout with inferred names; by-name bones; chain
  marker and character-space height in the table; `--raw` lists every record with its targets.
  `rebind_check.py` keeps working unchanged.
- [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md): grammar,
  physics record and sample output rewritten.
- New: [`reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md) — the hair,
  ponytail, kilt, backpack, trench and slide recipes, and an inferred poncho recipe.
- [`meta/next-session.md`](next-session.md), [`tools/README.md`](../tools/README.md) updated.

### Method note
**A parse that cannot fail is not a test.** The scan-based walk always consumed every byte; the
question it seemed to answer was never asked. Making each record delimit itself from its own fields
and checking that it lands on a type byte turned the same corpus into a real test — and found the
count byte, the four-matrix bone info, two record types and 218 hidden records within an hour.

---

## Entry — 2026-09-20 (second) — The install is a proof-of-load corpus: modified skeletons with physics blobs already run

**Trigger:** the wall — no edit of ours has ever been confirmed to load — and the morning's
observation that this install boots with about two hundred community mods repacked into its forges.
Every one of them is an edit the game has accepted. A content-hash diff of the live forges against the
pristine copies the install keeps says which resource types; a bone-by-bone comparison says what the
skeleton mods actually changed. **Read-only on the game.**

### VERIFIED — the diff (live vs pristine, by sha1 of every resource)
- **Pristine copies and method:** `Backups\DataPC.forge` (Oct 2025, unsigned; the same size as ATK's
  own `_backupdatafiles` copy), `Backups\DataPC_patch_01.forge` (**Sept 2023**), the Oct 2025 `extra`
  and `Bootstrap` patch backups, and both `DataPC_Resources_patch_01` backups (Sept 2023 in `Backups\`,
  Oct 2025 in ATK's `_backupdatafiles`) unioned. Every entry read by index offset, Oodle-decompressed,
  walked with `data_inspect.walk`, `sha1(header + payload)` per resource — 42 GB in three minutes with
  four workers. The 23.6 GB base `DataPC_Resources.forge` was not hashed (byte-for-byte the same size
  as its backup).
- **Install-wide, 37 resource types are found added or modified**: textures (5,446 added), materials
  (2,374 / 10), texture sets (2,089), build tables (1,819 / 239), `DBUnlockable` (1,734 modified —
  the *UE Update* mod in base `DataPC.forge`), meshes (1,205 / 5), **skeletons (278 added to the
  patch forges)**, animations (38 / 22), entity builders (32 / 7), and **twenty `DB*` / `GR_*` record
  types modified in place** — radio call, sound detection, sensor shapes, spawn descriptors, player
  health, bullet, explosion, lootables, unlockables. Never touched by any mod: `Cloth` (added),
  `SoftBody`, `MotionCloth`, `LiteRagdoll`, `RagdollSkeleton`. Full table:
  [`reference/install-edit-classes.md`](../reference/install-edit-classes.md).
- **Eleven modified `Cloth` resources sit in the live base `DataPC.forge`:** the ghillie set from the
  2026-07-01 test, never restored (`Backups\DataPC.forge.pre-clothtest-20260701` holds the originals).
  The game has booted and run with them for eleven weeks. They are shadowed by WorldMap copies, so
  whether the modified copy is read is unknown; that a lone modified cloth in `DataPC.forge` does not
  hang the game is now an observation, not a hope.
- **Skeletons, bone by bone** — 277 in the patch forges match no backup copy; against the vanilla
  skeleton of the same name (indexed from the base forges):
  - **124 backpack rigs, vanilla IDs, two bones moved, Reflex3 blob (19–62 KB) byte-identical to
    vanilla** — the *Sling Positions* mod (enabled), overriding base `DataPC_Resources` entries by ID
    from the Resources patch. The moved bones are `48674e6d` and `776266e1` under `86395627`, shifted
    about half a metre: the sling attach points.
  - 37 vanilla-ID weapon rigs with re-positioned parts and no physics; 62 new-ID copies with moved
    bones (weapons, and the three holster rigs); 50 new weapon parts with no namesake; 3 re-serialised
    copies with identical bones and blob.
  - **`WI_ASR_AK47` from *AKM_KYPK*: twelve bones moved 2–3 cm, including `f46825bf`, the bone its
    one physics record drives — with the blob, and so that bone's baked local matrices, unchanged.**
    The game runs with a physics record whose matrices disagree with the skeleton by 3 cm. It does not
    crash; whether the sling sits 3 cm off is a look in game away.
  - **The three holster mods** (*Acosta – The Bison Belt*, *Tactical Human Set*, *Eva Modern Outfit*)
    each ship `Player_Holster_NoSling_Addon` (1,560 B, 12 bones, header-only blob) under a new ID —
    `999930102020999`, `8538993526999`, `888830102028888` — with the holster bone `a33f821d`
    re-parented from `RightUpLeg` to `Hips` and moved to the belt. Their build tables assign it at
    Index 3.
- **Zero installed mods change a Reflex3 blob.** 125 carry one unchanged through an edited skeleton.
- **The GRB Mod Manager writes containers without ATK's trailer.** In `DataPC_patch_01`, 2,140 of
  the 2,349 changed resources sit in unsigned containers (`TEAMMATE_Template`,
  `DBContainerEntry_0X104634F921`, `MIS_Y2E4_Katya_Maksimov`, the weapon build tables); in the
  Resources patch, 1,804 of 11,652. The manager keeps per-file originals under `_GRBbackups\originals\`
  — 113 entries of `DataPC_patch_01`, 106 of them build tables inside `TEAMMATE_Template`.

### INFERRED
- "The game loads it" here means: the mod is enabled in the manager, the game boots, and the user
  plays with it. The visible effect of any single rig — the sling on the front, the holster on the
  belt — was not looked at for this entry.
- `Delta_Holster_Addon` is *Eva Modern Outfit*'s rig, not vanilla: it exists only in the live
  Resources patch under `888830102028888`, so the two tables that assign it are the mod's.

### ⚠️ CORRECTIONS
1. The 2026-09-16 rig-assignment table lists `Delta_Holster_Addon` beside vanilla rigs; it is mod
   content. Corrected in `reference/skeleton-reflex3-physics.md`.
2. "Both … are rigid rigs, so they prove the assignment path but not bone physics" (2026-09-16 /
   next-session): each holster mod also ships an *edited* skeleton, and *Sling Positions* ships 124
   edited skeletons with physics blobs. The precedent is wider than the assignment path.
3. The 2026-09-16 census's ATK trailer is a "written by ATK" marker only. An unsigned container can
   be modded; most of this install's mods went in through the mod manager.

### What this does to the wall
Of the steps an authored rig needs — a rewritten skeleton resource, bones added or moved, a Reflex3
blob carried inside it, a table assignment, an override by ID, a repack — the install has already
loaded every one except the last: **a blob the game did not compile.** That is the only thing the
generator's first test has to prove, and the cheapest version isolates it: one changed swing limit in
one vanilla rig the install already overrides, nothing else.

### NOT verified / open
- Any visible in-game effect. The `RoadEvents_MainIsland_RegionLayout` modification in the Bootstrap
  patch (source unknown). Whether all 524 "modified" resources of `DataPC_patch_01` are mods, given a
  2023 pristine copy. The base `DataPC_Resources.forge`.
- Nothing was written, repacked or launched.

### Docs
- New: [`reference/install-edit-classes.md`](../reference/install-edit-classes.md).
- Corrected: [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)
  (the Delta row; open questions). Updated: [`meta/next-session.md`](next-session.md) (lanes 2A, 2B,
  4; don't-repeat), the README lookup list.
- Scratch only: `moddiff.py` (the hashing walk), `moddiff_analyze.py`, `moddiff_followup.py`,
  `modskel_vs_vanilla.py`. The method needs nothing beyond `tools/data_inspect.py` and the forge index.

### Method note
**Look for the experiment someone else already ran.** Two hundred mods are two hundred load tests
with the result on file. Hashing them against the pristine copies took three minutes and moved the
wall further than eleven weeks of planning our own first write.

---

## Entry — 2026-09-20 (third) — The Reflex3 writer: byte-exact round trip, edits, generation from a spec, and a verified splice

**Trigger:** the morning decode gave the physics record's full layout and the afternoon diff showed
the install already loads everything an authored rig needs except a blob the game did not compile.
The missing piece was a writer. **Read-only on the game**: every output went to the session
scratchpad and was read back before it was kept.

### VERIFIED
- **Round trip.** [`tools/reflex3_write.py`](../tools/reflex3_write.py) parses a blob with
  `reflex3.parse_blob`, rebuilds physics records from their fields and carries every other record
  through verbatim. `--selftest` over the install: **204 distinct blobs, 204 byte-exact.**
- **Splice.** The new blob replaces the length-prefixed one inside the Skeleton resource; the
  resource frame's length and the metadata row's `recordSize` are fixed up; both
  `CompressedFileData` blocks are rebuilt with the game's `oo2core_7_win64.dll` (32 KB Mermaid
  chunks, adler32 seeded 0 — the recipe `clothwrap.py` proved on cloth containers); the result is
  read back and compared before it is written. A no-op edit of `Player_Kilt_Addon` reproduces the
  original metadata and files blocks exactly (the container shrinks from 584 to 558 B only because
  the vanilla one carries trailing bytes). A real edit (`--set-swing … 1 -40 40 --set-mass … 0.5`)
  reads back changed and nothing else.
- **Generation.** `--generate spec.json --body <body rig .data>` builds a physics-only blob: `m0 =
  m1 = m3 = m4 =` the bone's local bind transform from its `Bone` record, `m2 = W · G_body(root) ·
  G_addon(parent)`. Regenerating five vanilla rigs from their own decoded fields and diffing
  against the real blobs:

  | rig | records | ids, slots, params | max \|Δm0\| | max \|Δm2\| | max \|Δm3\| |
  | --- | ---: | --- | ---: | ---: | ---: |
  | `Player_Kilt_Addon` | 1 | identical | 0.0000 | 0.0000 | 0.0000 |
  | `FTP_Casper_Hair_Skeleton` | 8 | identical | 0.0000 | 0.0000 | 0.0000 |
  | `Tter_ponytail_layla` (h 0.845) | 4 | identical | 0.0000 | 0.0025 | 0.0000 |
  | `Tsec_Herzog_Hair_Skeleton` (h 0.758) | 28 | identical | 0.0000 | 0.0006 | 0.3413 |
  | `Tpri_Hair_Addon_Rosa` | 28 | identical | 0.0000 | 0.0870 | 0.3413 |

  The kilt and Casper come back **to the float** — the matrix rules are complete for a rig whose
  swing rest frame is its bind pose and whose character frame is the plain male `W`. Herzog's and
  Rosa's `m3` residual is the authored rest-frame rotation the morning entry counted (146 records);
  Rosa's `m2` residual is that rig's 5° yaw in `W`. Both are inputs the spec does not carry yet.
- **The first-test artifact.** From the *Sling Positions* mod's own
  `45229_-_BP_wStraps_Hill_MEDIUMVEST.data` (50,587 B blob, 22 records, a container with ATK's
  trailer): `--set-swing 9650dc43 1 -30 30 --set-swing 9650dc43 2 -10 30` changes only the pack-body
  record (mass 5, vanilla ±2° / −1…+2°); the other 21 records are byte-identical; the container
  re-reads with the new blob. It sits in the session scratchpad; the command regenerates it.

### INFERRED
- That a swaying pack after repack means the runtime accepts a blob it did not compile. The
  alternative outcomes (a hang, or a rigid pack) would say it rejects or ignores one.

### NOT verified / open
- Nothing generated or edited has been loaded in game. The splice has been checked against this
  repo's readers and ATK's container layout, not against ATK's own unpack.
- The spec cannot yet express an authored swing rest frame (`m3` ≠ bind) or a per-rig `W` twist.
- Nothing was written into the install, repacked or launched.

### Docs and tools
- New: [`tools/reflex3_write.py`](../tools/reflex3_write.py); README section.
- Updated: [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)
  (open questions), [`reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md)
  (the write path), [`meta/next-session.md`](next-session.md) (the first write test, the pipeline
  diagram).

### Method note
**Regenerate what exists before generating what does not.** The generator was trusted only after it
rebuilt five vanilla rigs from their own decoded fields; two came back to the float, and the three
that did not named exactly the two inputs the spec is still missing.

---

## Entry — 2026-09-21 — Skeleton authoring: new bones written in the game's layout, and ATK's writer agrees byte for byte

**Trigger:** the physics generator needs bones that no vanilla skeleton has. ATK cannot make a
skeleton from a Blender glTF — `AnvilGLTF` only reads bone nodes for meshes (checked in the
decompiled source) — so the bones have to be written into a Skeleton resource directly.
**Read-only on the game:** every output went to the session scratchpad.

### VERIFIED
- **The GRB `Bone` record**, as ATK's `Bone.Read` / `Bone.Write` define it and as the kilt carries
  it: `u8 0 | u64 local ID | u32 hash 2507411529 | u32 Name | ObjectPtr Parent | ObjectPtr Mirror |
  Vector4 GlobalPosition | Quat GlobalRotation | Vector4 LocalPosition | Quat LocalRotation | u8
  SolvingPriority | u8 EnvInfluence | i32 MirroringType | i32 modifiers | i32 dependencies | i32
  WrinkleCategory | f32 WrinkleFactor | u16 Index | u16 ChildrenCount` — 109 bytes for a root, 117
  with a parent link (`02` + `u64`); a null pointer is the single byte `03`. The payload before the
  bones is `u64 ClassID | u32 class hash | u8 1 | u32 SkeletonType | u32 count`.
- **`ChildrenCount` is the subtree size, not the number of direct children.** The kilt's `Hips` has
  one direct child and a count of 3; ATK's `CalculateChildrenCount` recomputes it recursively on
  write. The first version of the writer stored direct counts, and ATK's writer disagreed in exactly
  those bytes — which is how the meaning was found.
- **[`tools/skeleton_bones.py`](../tools/skeleton_bones.py)** appends bones from a JSON spec (name,
  parent, local position, optional local rotation): global transforms composed down the chain, the
  next free local object IDs, subtree counts recomputed, everything else byte for byte. On the kilt
  plus a five-bone test chain (an anchor 20 cm under `Hips` and four 10 cm links): **ATK's reader
  accepts the file** (`Failed = False`, 9 bones, the right parents, indices, positions, subtree
  counts `[8, 2, 1, 0, 4, 3, 2, 1, 0]`), and **ATK's `Skeleton.Write` re-serialises it byte for
  byte** (1,542 of 1,542), as it does the vanilla kilt (957 of 957).
- **The same spec then feeds the physics generator:** `reflex3_write.py --generate rigtest.json
  --body Regular_Male_Body_Skl.data` writes four physics records onto the new chain (frame heights
  0.964 → 1.264 m), and the finished `.data` reads back through `reflex3.py` (4 of 4 exact) and
  through ATK (9 bones, a 1,552 B opaque blob), with ATK's writer again byte-identical.
- **The three mod-shipped holster rigs keep the vanilla `SkeletonKey` and `SkeletonHierarchyKey`**
  (`0x1210cfa0`, both, same as `Player_Holster_NoSling_Addon`) after re-parenting a bone, and the
  game runs with them. The keys are therefore not validated against the hierarchy at load, or a
  mismatch is tolerated; an authored rig can keep its donor's.
- Through pythonnet, ATK's `Vector4` exposes `x`, `y`, `z` in lower case and `Bone.Parent.ID` is the
  parent's local ID; `read_skeleton` needs the Oodle DLL beside the file or in the install.

### INFERRED
- That "ATK's writer re-serialises it byte for byte" means "game-loadable". ATK's writer is what the
  modders used for the 278 mod-written skeletons the install loads, so it is the best proxy short of
  a launch. It is still a proxy.

### NOT verified / open
- Nothing authored has been loaded in game.
- New local IDs are appended past the highest in use rather than kept contiguous with the bones, as
  vanilla keeps them. No reader has objected; the runtime has not been asked.
- Bones with modifiers or dependencies are refused, not modelled. The spec has no mirror bones.

### Docs and tools
- New: [`tools/skeleton_bones.py`](../tools/skeleton_bones.py); README section.
- [`tools/reflex3_write.py`](../tools/reflex3_write.py): `splice_payload` (any-size payload
  replacement, shared by both tools); `parse_bones` records each bone's offset.
- Updated: [`reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md),
  [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md),
  [`meta/next-session.md`](next-session.md).

### Method note
**When the reference implementation has a writer, make it the judge.** ATK could not create the
bones, but it could re-serialise ours, and "byte-identical to what ATK would write" is a stronger
claim than any amount of reading our own file back.

---

## Entry — 2026-09-22 — Two parallel lines merged: the rig census holds on the self-delimiting parser

**Trigger:** the three entries dated 2026-09-17/18 were written on SylDesk and the three dated
2026-09-20 on SylG5. Both lines started from the 2026-09-16 (night) state and neither saw the other.
Merging them put `rig_census.py`, written against the August `reflex3.py`, on top of the 2026-09-20
parser rewrite. Every census figure it carries was measured again before the merge was kept.
Read-only: the SylDesk install, with scratch copies of both tool trees.

### VERIFIED — the census headline does not depend on the parser

| | August scan (as run 2026-09-17) | 2026-09-20 parser |
| --- | ---: | ---: |
| physics-carrying rigs assigned | 148 | 148 |
| drive a mesh / none in their own rows / no mesh to check | 117 / 22 / 9 | 117 / 22 / 9 |
| rig ↔ mesh pairs | 694 | 694 |
| rigs whose blob parsed only partially | 0 | 0 |

Eleven rigs' own figures moved, each one because of where a record starts and ends:

- **The August scan invented two records.** In `BP_Nomad_AMP24_*` it read a target BoneInfo inside
  a type-19 record as a type-5 record head, and that bone is an anchor. Those packs carry **17,113**
  weight entries on driven bones, not 29,686, and 12,573 on parents. Inside a physics record of
  `Hair_R6_Ash_Skel` it found a "record" whose bone, `0x17000000`, is not in the skeleton. That rig has
  **9** driven bones, not 10, and its weights are unchanged.
- **The type-11 and type-8 records the scan hid in its tails now count.** `Regular_Male_Reflex_SklAdd`
  has **93** driven bones, not 72. `BP_DroneCarrier_MEDIUMVEST` and `_NPCVEST` have 13, carrying 5,055
  weight entries (was 11 and 2,302). `Watch_Skeleton` has 5 (was 3), and `BodyUp_Skeleton` has 3,
  carrying 641 (was 2 and 420).

`reflex3_write.py --selftest` on this install gives **204 distinct blobs, 204 byte-exact**. That matches
the SylG5 count, so the writer's acid test holds on both installs.

### Checked in scratch — counting every constrained bone changes no verdict

Types 9 and 11 carry a count and constrain up to twelve bones per record (2026-09-20). The census
counts only each record's head. *Inferred layout:* the other `count − 1` bones follow the head as
four-matrix BoneInfos. Reading them that way (2,944 read, 1 failed) raises the driven count of
**115 of the 148** rigs: 103 backpack rigs gain exactly 27, and `Vest_Generic_Addon` goes from 9 to 16.
No verdict moves, and the census is still 148 / 117 / 22 / 9. None of the 148 rigs names a
record-head bone by string.

### ⚠️ CORRECTIONS

1. **2026-09-17 (second):** `…Nomad_AMP24` carries 17,113 weight entries on driven bones, not 29,686,
   and 12,573 on parents. `Regular_Male_Reflex_SklAdd` has 93 driven bones, not 72.
   `Hair_R6_Ash_Skel` has 9, not 10; that one is also fixed in
   [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).
2. **2026-09-17 (second), open questions:** `Tsec_Trench_AddonSkeleton` is **not** one of the 22
   rigs that drive none of the meshes in their own rows. It is not in the census at all: it is
   assigned only from NPC mission tables (see the 2026-09-16 assignment table), outside
   `TEAMMATE_Template` and `PLAYER_Template`.

### What the two lines say to each other

- **The poncho recipe (2026-09-20) was drafted without the donor shortlist (2026-09-17).**
  `Addon_body_samFisher` is the closest vanilla precedent for a garment body on bones: 22 constrained
  bones painted into a torso garment, with 0 weight on parents. `reflex3.py` can now read all of it.
  Compare the inferred recipe against its records before generating one from nothing.
- **The wall moved between them.** The 2026-09-17 entry still says no modified skeleton has been
  confirmed to load. 2026-09-20 (second) found 124 edited skeletons with untouched physics blobs
  already loading. What is still unproven is a blob the game did not compile.
- **Lane 2B has two write paths.** A table edit goes through the XML round trip, byte-exact on
  BuildTables (2026-09-17). A skeleton edit goes through the writer's splice (2026-09-20). Neither
  has been loaded in game.

### NOT verified / open

- The trench rig's other 22 constrained bones, in two type-9 records of count 12, have not been
  checked against the trench meshes. The 2026-09-16 **0** covers its 48 record heads only.
- Whether a pose-driven orientation bone (type 9) or a position-constrained bone (type 11) moves a
  mesh in the census's sense. The census counts every record head.
- Nothing was written, repacked or launched.

### Docs and tools

- [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md): a note on the
  re-run, the `Hair_R6_Ash_Skel` row, and which rigs the trench row covers.
- [`tools/rig_census.py`](../tools/rig_census.py) and its [README](../tools/README.md) section: a new
  limit saying that only record heads are counted. Behaviour is unchanged.
- [`meta/next-session.md`](next-session.md): the 2026-09-17/18 callouts moved into date order, plus a
  reconciliation callout.
- Scratch only: `parser_diff.py` (both parsers on one blob) and `census_ext.py` (a census that counts
  every constrained bone).

### Method note

**A merge is a measurement.** Two sessions that never saw each other's work each left numbers the
other side's code could re-derive. One census re-run on the other session's parser took a minute.
It separated the figures that belong to the game from the ones that belonged to the August scan.

---

## Entry — 2026-09-22 — Crowdfund #61 caught live, the write-up catches up with the panel, and the first post removals are observed

### What I did
The maintainer flagged a new crowdfund. Read it off the board through the bridge, added it to both the panel
and the write-up, and found the two had drifted: a 09-10 panel refresh had added #59 and #60 and
Rangers Lead The Way's destination without touching this repo. Folded that in, re-read the board
with a reactor expansion, and recorded three posts that have come down since 08-30.

### VERIFIED (new)
- **#61 — The Great Pasta Heist**, Modder K, posted **2026-09-22T16:43:53Z** by a moderator (post
  `1551997476741849128`; `@everyone` msg `1551998584717836320` at 16:48:17Z, *"You guys gotta earn
  that payday in the Great Pasta Heist"*). Six items: *"MRGSS S"* (the attachment is named for the
  Geissele VSASS MRGG-S), an Arc'teryx hoodie, cargo pants, a balaclava, an AR57, a *"Spiffy Suit"*.
  Minimum pledge $10, no end date stated. Modder K's fourth after #22, #41 and #51, and their third
  pasta name. Its unconfirmed channel (`1547677982909538416`) was created 2026-09-10T18:39Z, twelve
  days before the post.
- **#59 Spiritus Invictus** (**Modder S**, new to the file; post `1545322260452220939`,
  2026-09-04T06:38Z; announcement `1545323100491743264`, *"Making Their Crowdfund Debut"*; MARSOC
  kit) and **#60 JSOC** (Modder B; post `1547722231516504195`, 2026-09-10T21:35Z; announcement
  `1547723127604117677`, *"JSOC would like a word"*; Delta Force kit) — on the panel since 09-10, in
  this repo only now.
- **Board read 2026-09-23T03:31Z, eight posts, exact reactor lists:** CYBERSAMI 234, Spiritus
  Invictus 216, Dealer's Choice 214, Flash Point 214, Heavy Metal 213, JSOC 205, WMD 193, The Great
  Pasta Heist 45. **782 distinct people, 1,534 sign-ups; 61.5 % on exactly one post; 10 on all
  eight.** Flash Point and WMD doubled since 08-30.
- **Three posts have left the board — the first removals actually observed.** Rangers Lead The Way
  (on the board 08-30 at 420, gone by 09-10), GWOT Classics (357 on 09-10, gone by 09-22), Pastaslov
  (145 on 09-10, gone by 09-22). Checked with a `limit=10` read that returned the channel's full
  eight posts, floor still CYBERSAMI `1493032233727033454`. All three had closed: Rangers' supporter
  release went up 09-01 (`1544464453163024507`); GWOT Classics' creator opened a *"GWOT Classics |
  Supporters Release"* thread 09-08 — *"yet another CF making its way to Supporters Armory"*
  (`1546978784757026827`); members had asked since 09-01 whether Pastaslov had ended
  (`1544521390416207913`). Retires §7's "no deletion has actually been observed".
- **#54 GWOT Classics → supporters** (creator statement, strong). Destination now **49 of 61**;
  System 2 destinations **16 public / 12 supporters**; the overall split stays two thirds public
  (33 / 14 / 2).
- **The channel pair is created days to weeks before the post.** From the snowflakes of the
  unconfirmed channels the live posts link to: WMD 32 days ahead, JSOC 26, Spiritus Invictus 16,
  Flash Point 12, The Great Pasta Heist 12, Dealer's Choice 1.
- **Role recovery policy** (2026-09-21, msg `1551538095709618227`): after a wave of hijacked
  accounts, a member who regains one has *"30 Days to get your roles back automatically through
  Carl Bot's Sticky Roles"*; after that *"proof of purchase per CF will have to be provided"* and
  staff re-add roles by hand. Also 2026-09-10 (`1547725287847100446`): attachments and link embeds
  removed from the confirmation channels, same reason as the March image ban.
- **First-day repeat pattern, second instance.** 37 of The Great Pasta Heist's first 45 backers
  already back another live crowdfund; their median backer is on five of the eight live posts. Flash
  Point was 10 of 11 on its first day. `refresh.py` skipped it for the new-blood figure as designed
  and used JSOC (12 days, 39 of 205 fresh).

### INFERRED (new)
- **The one-and-done share tracks the board's age mix.** Arithmetically the "1 of k" bucket is the
  sum of every post's fresh backers, and within this read fresh share rises with age — 18 % at
  eleven hours, 19–22 % at two to three weeks, 23–31 % at a month, 43 % at nearly four months, 56 %
  at five. So swapping the three oldest posts for three young ones is enough to move 65 % to 61 %
  without the base narrowing. Also: a post's fresh share is measured against whichever other posts
  are live, so figures compare within one read, not across reads — Dealer's Choice read 32 %, 28 %
  and 31 % on three boards of different make-up.
- Posts come down as projects close, but the trigger is not a date — CYBERSAMI is ten weeks past
  its stated end and still up. Release, vote, or a periodic tidy remain the candidates (ask A7).

### Questions answered / opened
- ✅ #59–#61 named and dated at source; #54's destination.
- ✅ A7 half-answered: removal is rolling, not a one-off purge.
- 🆕 **Pastaslov (#51) closed with nothing public.** Its post is gone, members have asked since
  09-01 whether it had ended, and no release thread is searchable. Modder K, or the A9 ask.
- 🆕 The tallies for #51, #53, #54 — three lines, the A9 shape.

### Docs written this session
Updated: [`reference/crowdfund-history.md`](../reference/crowdfund-history.md) (status, §1, two §3
callouts, §4 catalogue and two callouts, §5 sign-ups / overlap / destination / cadence /
concentration, §7), [`meta/crowdfund-asks.md`](crowdfund-asks.md),
[`meta/next-session.md`](next-session.md), the README's one-line description of the crowdfund file
(it still said two thirds *never* reach Nexus — the claim §5 reversed on 08-30); in the panel repo
`data/crowdfunds.json` (#61, #54's destination, #51's note, refreshed cohort) and `README.md` counts.

### Method note
**A panel-only edit is a fork.** The 09-10 session refreshed the panel and added two crowdfunds
there, and this repo did not hear about it for twelve days. Two files that claim to be the same
dataset have to move in the same session, or the debt gets written down where the next session
reads first.

---

## Entry — 2026-09-23 — Lane 4's first write test is staged: a checked repoint, a proven-safe repack, and ATK's backups do not cover a modded install

**Trigger:** lane 4 step 2 — change one 8-byte handle in one soldier config. Before handing over a
file to repack, find out exactly what that repack would do to the live database. **Read-only on the
game:** the edited record, and a copy of the whole unpack folder, went to the session scratchpad.

### VERIFIED
- **The DB unpack folder is nested one level deeper than docs/14 said:**
  `Extracted\DataPC_patch_01.forge\Extracted\1_-_DBContainerEntry_0X104634F921.data\` — 61,820
  files. ATK's container repack writes its result to
  `Extracted\DataPC_patch_01.forge\1_-_DBContainerEntry_0X104634F921.data` (`DataFile.Serialize`:
  the folder's grandparent + the folder's name), which the forge repack then packs.
- **How ATK 1.3.1 builds a container from that folder** (`DataFile.Serialize`, decompiled): files
  from `GetFiles("*.*")` minus the `IgnoredExtensions` setting (`dependency;bak;dds;obj;glb;xml;ignored`
  in the shipped config, replacing `DataStorage`'s hardcoded list); a stable sort on the number
  before `_-_`; for each file the FileHeader, then the ClassID and type id **read from the file's own
  bytes**; the first file per ClassID is packed and later ones skipped; the record's **name comes
  from the filename** after `_-_` (extension stripped, `unnamed` → empty). The extension plays no
  part — the mod-shipped `…CallPMC.DBAIRadioCallConfig` and the vanilla `…CallPMC.4037536590` are
  the same type.
- **The folder is in sync with the live forge.** The live `DataPC_patch_01.forge` DB entry and the
  extracted `.data` are byte-identical (57,688,741 B), and replaying ATK's selection on the folder
  reproduces all **61,446** live records — payload, name, type id, FileHeader and order — with the
  373 surplus files being exactly the ones ATK drops. So a repack of the untouched folder changes
  nothing, and no mod would be reverted by one.
- **The edit.** `SC_TGT_Rifleman_Marks1` (`0x18bdbf04bae`, general config `Rifleman_MK1`: alignment
  3, faction 1, tier 0) is referenced by 25 records — `TGT_Fighter` and its `_EVENTS`, `_GUERILLA`,
  `_LONER`, `_MISSION`, `_WARFARE` variants, `TGT_Rifleman_Marks1` and its five voice archetypes, and
  a handful of mission NPCs. Its handle @75 repointed from `DBAICheatConfig_NoCheat`
  (`0x1bc67bf6bd2`) to `DBAICheatConfig_Miter_Omniscience` (`0x1b513a784f3`), both type
  `0x07becb9f`: **5 bytes of 463 change** (the two ids share their top three bytes). Written as
  `1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig`.
- **A copy of the unpack folder with that file dropped in predicts exactly one changed record** on
  repack, nothing added or removed. Repointing back by ClassID reproduces the vanilla file byte for
  byte.
- **No installed mod touches a soldier config:** all 240 `DBSoldierConfig` records in the live
  container match the pristine 2023 patch.
- **The soldier config is all slots:** a 13-byte head and 45 slots (tags @13 + 10k, handles @15 …
  @455), every one resolving by ClassID. Radio slot across the 237 `SC_TGT_*` configs: `NoCall`
  229, `CallPMC` 2, `CallBodark` 1, empty 5. Cheat slot: `NoCheat` 190, `Miter_Omniscience` 16,
  `Teammate` 7, `SC_TGT_Grenadier` 5, `BlackGate` 4, `NoPerception` 4, `FactionWarfare` 4,
  `Miter_Omniscience_Ambush` 4, `Miter_Omniscience_Blackgate` 2, `Walker` 1.
- **⚠️ ATK's automatic backups do not protect a modded install.** With `AddDateToBackups` False — the
  shipped default and this machine's setting — both `ForgeFile` and `DataFile.CreateBackup` copy the
  file into `Backups\` **only if no backup exists there yet**. On this install both already exist
  and both are unmodded: `Backups\DataPC_patch_01.forge` (831,750,144 B, the 2023 original) and
  `Extracted\DataPC_patch_01.forge\Backups\1_-_DBContainerEntry_0X104634F921.data` (13,911,655 B,
  compressed, i.e. vanilla). Repacking will not refresh them, and restoring from them would wipe
  every installed mod. This is why the next-session note found "only the pristine 2023 copy".
- `--compare` of base against live finds **390** payload changes, 26 added and 6 removed — the
  figures docs/14 §8 recorded — plus 376 records that differ only in name or FileHeader.

### INFERRED
- That `Miter_Omniscience` will be visible in play: the MK1 riflemen of a Sentinel patrol should
  detect the player without line of sight, inside the ~250 m the cheat profile's @28 float suggests
  (docs/14 §9, unverified units). Other units at the same site stay honest — a built-in control.
- `Miter` is the Terminator event's faction: the 16 soldier configs already on this cheat config are
  named `…endoskeleton` and `…human`. From names only.
- That a rifleman given a radio call config would still not radio, since calling looks confined to
  dedicated caller configs. Untested — which is why the first test is the cheat slot, not the radio.

### NOT verified / open
- **Nothing has been repacked or launched.** The test is staged: next-session lane 4 step 2.
- Whether the game minds the edited record moving to the front of the container (the `1_-_` file is
  packed first). Mods do this constantly; not checked separately.

### Tooling
- New: [`tools/db_patch.py`](../tools/db_patch.py) — `--sync` (replay ATK's container repack
  against a `.data` or the live forge), `--record` (every resolvable handle in a record),
  `--repoint OLD=NEW` (one handle, same type only, refuses ambiguity and a copy ATK would not pack),
  `--compare` (records added/removed/changed between two containers). README section. It carries a
  private forge-entry reader for now; upstream's `forge_inspect.forge_entries` should replace it
  once `origin/main` is merged.
- Updated: [`docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md) §6 (backup, the
  nested folder, the sync check, the edit, the compare after each repack) and §10 (the slot map and
  usage counts); [`meta/next-session.md`](next-session.md).

### Method note
**Before handing over a file to repack, replay the repack.** ATK rebuilds a container from a folder,
so what reaches the game is the folder's state, not the one file you changed. Replaying the
selection against the live forge turned "drop this in and repack" from a hope into a prediction
with a checkable answer: one record, five bytes.

---

## Entry — 2026-10-03 — Two parallel lines again: SylG5's 09-21 to 09-23 work rebased onto SylDesk's merge

**Trigger:** a routine pull found `main` diverged. SylDesk pushed the 2026-09-22 merge (`f1b463d`)
at 07:24 EDT that day. SylG5 then committed the 09-22 crowdfund entry at 23:44 EDT and the 09-21
skeleton-authoring entry the next night, both on the pre-merge 2026-09-20 state. The 09-23 lane-4
session was never committed at all. Its files sat in the working tree until today.

### What was done
- Rebased the two SylG5 commits onto `f1b463d`, then committed the 09-23 session on top. Every
  entry and callout from both lines is kept, in date order. The only conflicts were in this log and
  `next-session.md`, where both sides had appended at the same place. The 09-22 merge callout's
  "the five callouts above" is now pinned to their dates, since the 09-21 callout sits between.

### VERIFIED (on the merged tree)
- `reflex3_write.py --selftest` on this install: **204 distinct blobs, 204 round-trip byte-exact**.
- Every `tools/*.py` compiles, and `skeleton_bones`, `reflex3_write`, `rig_census` and `clothmap`
  import together.
- SylDesk's change to `reflex3.py` splits `load_blob` around a new `blob_from_files` with the same
  behaviour. `reflex3_write.py` imports `parse_blob`, `is_matrix`, `REFLEX3_HASH_PAT`, `BLOB_MAGIC`
  and `BLOB_VERSION` from it, and none of them changed.

### NOT verified / open
- `skeleton_bones.py`'s ATK byte-for-byte check and `db_patch.py --sync` were not re-run.
- `db_patch.py` still carries the private forge-entry reader that its 09-23 entry meant to retire
  once `origin/main` was merged. `forge_inspect.forge_entries` is here now.

### Method note
**Pull before the first edit, every session.** The first split took a deliberate merge to undo, and
the second began sixteen hours after that merge was pushed. A session that starts with `git pull`
can fork only against work pushed while it runs. One that ends without committing leaves the next
merge a third line to carry.

---

## Entry — 2026-10-04 — How GRB.exe finds forges: patch slots are a wildcard, any number, and a higher number wins

**Trigger:** the maintainer asked whether a modder could ship a whole user-made forge — their own patch —
instead of repacking mods into the shipped `_patch_01` forges. That turns on how the game decides
which forge files to mount, which docs/06 had listed as open since June. **Read-only on the game:**
nothing was written to the install, nothing was launched, nothing was repacked. Machine: **SylG5**
(`D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint`). Five research lanes ran in parallel
(exe, ATK source, forge headers, web, Discord). Every lane except Discord was re-derived by an
independent adversarial verifier.

### Environment — this install has not taken the 2026-09-29 update, and Steam has it queued
- `appmanifest_2231380.acf`: `StateFlags` 6 (update required), `buildid` 12284183 →
  `TargetBuildID` 25349072, `AutoUpdateBehavior` 0 (always keep updated), `ScheduledAutoUpdate`
  1791365530 = **2026-10-07 05:32 EDT**. Live forge mtimes: `DataPC_patch_01` and
  `Resources_patch_01` 2026-01-13, `extra_patch_01` 2025-12-31, `DataPC.forge` 2026-07-01.
- Community-reported (Tier 1 Imports, ViruS, 2026-09-29): that update replaced `DataPC.forge`
  and the `_patch_01` forges for `extra`, `patch`, `Resources` and `WorldMap_Bootstrap_Split`,
  wiping repacked mods. People restored their setups by repacking from their `Extracted\` folders.
  With the 2026-09-23 finding that ATK's `Backups\` hold only 2023 vanilla copies, an unattended
  update would cost this install its ~200 mods and the July test cloths.

### VERIFIED — from GRB.exe (static analysis; build `ChangeList:7793716`, linked 2023-09-11)
- **Protected but analyzable.** Section names are shuffled. The real code is the section named
  `.rsrc` (VA 0x1000, RX, entropy 6.58) and the real `.rdata` is `.xcode` (VA 0x4526000), which
  starts with the original IAT. The exception directory (RVA 0x1fb2f150, ~374k entries) gives
  function bounds. Imports were resolved through the original IAT (e.g. 0x45269c0 =
  `FindFirstFileW`).
- **No forge filename list.** No `DataPC`/`GRN_GhostRoom`/`TGT_WorldMap` literals.
  `"%sData%s.%sforge"` (rva 0x45674e0, fn 0x19ffd0, which also truncates the name at the first `(`)
  composes names from the platform table at 0x50a5c30 (`PC`, …; `_dx11`, `_vulkan`, …) plus suffix
  getters (`_extra` 0x2634b0, `_Resources` 0x2634c0, `_extra_chr` 0x263490) or a world name from
  data. Bases are checked by exact name (`GetFileAttributesW`).
- **Patch scan** (fn 0x197b50, called for every base inside `OpenForge` 0x1b4960, vtable slot
  +0xb8): `sprintf("*%s%s*.forge", name, "_patch_")` → `FindFirstFileW`/`FindNextFileW`. Per hit:
  if `strstr(name,"Data")`, skip 4 chars from the start; find `_patch_` case-insensitively; skip 7
  chars and spaces; accumulate decimal digits as N. Priority = base priority (0) + 1 + N
  (`mov ecx,[r13+0x200]; inc ecx; add ecx,ebx` at 0x197e74). Directories are skipped.
- **One list, stable sort, first hit wins.** 0x199980 stores the priority at forge+0x50 and
  inserts each new forge at index 0. 0x1895d0 stable-sorts the whole manager list, highest first,
  at the end of every `OpenForge`. The global resolver 0x1b29c0 (slot +0x198) returns the first
  forge whose index holds the ID. ⇒ `_patch_02` (3) outranks every set's `_patch_01` (2). Ties go
  to the most recently opened forge.
- **Other lookups exist:** 0x19f280 (slot +0xf8) tests one forge plus its attached patches and
  split siblings, ignoring priority; 0x1a2020 (slot +0x160) reads by explicit forge index.
- **Split scan** (0x189350): `"%s%s%s_*_Split.forge"` plus the std::regex `%s_[a-zA-Z]+_Split`, used
  only when no exact `Data<name>.forge` exists. The callback gives sort key 2 to `_Bootstrap`, 1 to
  `_OrphanCells`, 0 otherwise.
- **No `*.forge` scan of the game folder.** The only standalone `*.forge` (0x469b3c0) is used
  inside `game:` + `dlc_*` folders (0x1141ef0, 0x1130481). Stems that start with `PC` and end in
  `_dlc` go to `OpenForge` (via 0x1130da0). The gating is untraced, and the install has no `dlc_*`.
- **Livepatch** (0x197890, 0x278550, 0x2790f0): the game probes
  `%LOCALAPPDATA%\My Games\Ghost Recon Breakpoint\livepatch\Data<name>_livepatch.forge`. The
  manifest name `livePatch.bin` is XOR-hidden; the manifest holds version 2 and changelist
  7793716. The game deletes every `*_livepatch.forge` that a valid manifest does not name, and
  deletes files recursively under that root once it reaches ≥ 1 GiB. The folder exists and is
  empty.
- **Switches** (0x371f7ba): `workingdir` (sets the CWD that forge paths resolve against, default
  the exe folder; 0x3723173), `nolivepatch`, `installdlc`, and others. No switch names a forge.
- `GRB_vulkan.exe`: same strings, same patch-scan function (0x195b50). `Uyuni.tgt` is 17 bytes, an
  online ID string read by UbiServices code; unrelated to forges. `dbdata.dll` is a Uplay loader.

### VERIFIED — from the forges and ATK 1.3.1 source
- First 1050 bytes identical in all 27 live forges and 6 backup originals. No field names the
  forge, links a sibling, or flags a patch. Three writer layouts are present: Ubisoft (2 FileSets
  with an empty reserve, folder table with `_Lost&Found`); Ubisoft's 2023 Vulkan forges (1
  FileSet, cap N+2); ATK (1 FileSet, 880,000-byte zeroed folder table, UMACHash = CRC64 of the
  extracted file's path, `EntriesCount` counting the files ATK then drops). The game boots with
  ATK's layout at the existing filenames.
- ATK's repack builds every byte from the folder and never reads the original forge. Create Folder
  `Extracted\<Name>.forge` + Repack writes `<Name>.forge` with `FileMode.Create`, no backup. A
  headless `ForgeFile.Serialize` also needs `DataStorage.OodleLocation` set, and
  `atk_bridge.arm()` does not set it, so as written it would fail quietly.
- **GlobalMetaFile (16):** build tag (`tgt-data/Y2E4.1.0/` base, `Y2E4.5.0/` patch and the
  reissued Vulkan forges), build numbers (1474467 base, 1507941 patch), one GUID, class tables,
  and a trailing kind byte (0 DataPC, 1 Resources, 2 extra, 3 Bootstrap, 4 regions, 5 GhostRoom,
  6 dx11/vulkan; a patch has its base's kind). `DataPC` and `DataPC_Resources` share GUID
  `f9dc440d-…`; their patches share `4934f499-…`. No GMF GUID appears in any game binary.
- **PrefetchingFileInfos (145):** a stored/LZO-wrapped table, ID-sorted, one record per entry in the
  forge (minus 16/145) in every Ubisoft-written forge. The modded forges still carry Ubisoft's
  original 145 byte for byte, so it is stale. The size depends on how it is counted: 1490 / 26 /
  57 entries (Resources / extra / DataPC patch) are missing from their own forge's 145, and
  685 / 17 / 35 have no record in any forge. The game boots anyway.
- **ATK's `.gfl` ID list credits an overridden ID to the base forge,** the opposite of the game's
  override. `rig_census.py`'s "ATK path for an ID" therefore says where an ID lives, not which copy
  the game uses.
- Smallest Ubisoft forge: `OrphanCells_Split_patch_01` (98,304 B) = header + 1 FileSet + GMF
  (52,757 B) + PFI (179 B) + 2 content overrides. The minimal real template.

### Community-reported (Tier 1 Imports; paraphrased, message ids in the lane output)
- **Kamzik123 (ATK's author):** a resources `_patch_02` working (2025-07-06). "You can make a
  custom resources_patch02" to add content (2025-09-14). Recipe (2026-03-06): only the MetaFile has
  to differ, specifically its CodeCL/DataCL/SoundCL ints; he said from memory that GRB's metafile
  holds both previous and current CL values. MetaFile + PrefetchingData is all a forge needs.
  Textures worked; prefetch-dependent files crashed. BuildTables in `_patch_01` can drive new
  resources in `_patch_02`. ATK 1.3.5 (2026-07-13) "fully" supports PrefetchingFileInfos; 1.3.7 is
  out. This repo uses 1.3.1.
- **ViruS:** a renamed copy of the patch folders, MetaFile unedited, hung in an infinite load
  (2026-03-06).
- Deef's *Play With Vanilla Players* (Nexus 1237) swaps vanilla metafiles into modded patch forges
  so modded players can matchmake. The metafile acts as a version gate.
- Priler's *GRB Tweaks* ModLoader (Nexus 2032) serves mods at runtime from `<game>\mods\` without
  repacking. Users report it handles replacements but is unreliable for additions; Tier 1
  supports only ATK.
- Nobody has published a working `_patch_02` with files, tried a new-name forge, tried a patch for
  a patchless base, or compared `_patch_01` and `_patch_02` on one ID.

### Engine-family precedent (web; UplayDB depot manifests and mod pages)
- Official `_patch_02`+ ship in Steep, AC Unity, AC Origins, AC Shadows (later build) and Skull and
  Bones. GRB and GRW never pass `_patch_01`. AC Odyssey and Mirage mods ship as
  `DataPC_patch_02.forge`. WildlandsToolkit (GRW) writes user forges into slots 02–99; its GMF
  parser does not fit GRB's grammar. GRB's BattlEye was removed in 2023.

### INFERRED
- A valid `Data<base>_patch_<N>.forge` (N ≥ 2) loads and overrides `_patch_01` in game. The
  mechanism is decoded and Kamzik reports it working for Resources, but this repo has not observed
  it.
- Bases without a shipped patch (`DataPC_dx11`, `DataPC_vulkan`, `GhostRoom*`, WorldMap
  `_dx11`/`_vulkan`) get the same scan. Every base goes through 0x197b50, but how those sets are
  opened was not traced.
- The set-scoped lookups may explain the forge-shadow hang better than priority does.
- Trailing text after the number parses (`_patch_05_MyPoncho`). Read from the digit loop; not run.

### NOT verified / open
- Any in-game test. The cheapest one is a tiny `DataPC_Resources_patch_02.forge` holding one
  visible texture override, with the GMF copied from `Resources_patch_01` and a matching 145,
  watched with Process Monitor. It needs the maintainer's go-ahead. Do it after the update question is
  settled, since the update changes the version values the MetaFile has to match.
- Where CodeCL/DataCL/SoundCL sit in the GMF, and which value the engine compares.
- The order the sets are opened in (tie-breaks), the `dlc_*` gating, and the trigger of the "A
  corruption of the game files was detected" dialog.
- Whether the 2026-09-29 update ships a new exe. If it does, re-find these functions; the RVAs
  above are for CL 7793716.

### Method note
**When the data can't tell you, read the loader.** Months of forge-side evidence (headers,
sidecars, a census of every ID) could only show that nothing *in* a forge marks it as a patch. The
answer was in how the exe names and finds files, and the exe's strings pointed at the exact
function to disassemble. A protector does not stop this when the real code section is plain: use
the exception directory for function bounds and the original IAT for imports.

---

## Entry — 2026-10-07 — A `grbmod` package read end to end: new items by merge ops, an edited Reflex3 blob, and the prefetch table decoded

**Trigger:** the maintainer downloaded *SCUBA CoD 1.0.0* by fox77x
([Nexus 2164](https://www.nexusmods.com/ghostreconbreakpoint/mods/2164), zip
`SCUBA CoD 1.0.0 2164 1 2026-10-05T16-18Z mPuXwwD40.zip`, 191,510,252 B, files dated 2026-10-03)
and asked what could be learned from it. **Read-only:** the zip was unpacked to a scratch folder;
nothing was installed, written to the game, repacked or launched. Machine: SylG5, install
`D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` (pre-2026-09-29-update build). Write-up:
[`../reference/grbmod-package-format.md`](../reference/grbmod-package-format.md).

### Sources that could not be read
- The Nexus page: the in-app browser stopped at a Cloudflare human check (not clicked through)
  and plain fetches got HTTP 403. The author's description, requirements and install notes are
  unknown.
- Web search found nothing on `grbmod.json` or on this mod.

### VERIFIED — the package
- **A new format.** `grbmod.json` (`formatVersion` 1, `id` `fox77x.scuba`) + `forge/<Forge>.forge/`
  whole new entries (named by real decimal ID) + `forge/DataPC_patch_01.forge/Extracted/<container>/`
  new resources to append (53) + `records/records.json` (**290 ops**: `list_add`, `string_add`,
  `prefetch_add`) + `records/bin/{rows,dicts,groups,prefetch}` payloads.
- **The installed GRB Mod Manager cannot read it.** `D:\Anvil Toolkit\_grbmm\resources\app.asar`
  is `grb-mod-manager` **1.0.6** (2025-10-14) and contains none of `records.json`, `list_add`,
  `prefetch_add`, `formatVersion`. (Its 9 hits for "grbmod" are all `com.grbmods.manager`.)
- **Targets, all resolved and all vanilla.** 51 records: 42 in `TEAMMATE_Template` (the
  EntityBuilder, `PLAYER_Custo` / `UppBodyCFG` / `LowBodyCFG` / `headCFG`, `Pants`, `Shoes`,
  `GlassGOGGLES`, `VestsCFG`, five `Top_for…`, 28 `Hats_for…`); 8 in `DBContainerEntry_0X104634F921`
  (the container root and the `CharacterSmithEntryContainer` categories TOPS, PANTS, VESTS, SHOES,
  GLASSES, FACE MASKS, HEAD PROTECTION); and **`TagDictionnaries` (record `0xBD6`) in Game
  Bootstrap Settings (entry `0x800`)**. All 51 exist in the pristine 2023 `DataPC_patch_01`, as do
  the 38 tag dictionaries the ops add to and the 20 `after:` anchors. Type names were resolved by
  CRC32 through ATK's dictionary (`tools/atk_hashes.py`): `TagDictionnaries` `0xFFC5A970`,
  `TagDictionnary` `0x0196529F`, `TagDescriptor` `0xA31AA51D`, `BuildRow` `0x348B28D6`,
  `BuildTags` `0x11BD5345`, `CharacterSmithEntryContainer` `0x4CD967BE`, `DBContainerEntry`
  `0x5768183B`, `TextureMapSpec` `0x989DC6B2` (what a UI `…_MapDesc` is), `LODDescriptor`
  `0xA360319A`.
- **Closure.** All 53 `Extracted/` resources are reachable: 35 from an op, 18
  (`TP_Helmet_ScubaHelmet_*_CFG` ×17 and `TP_Vest_ScubaVest_CFG`) from the build-row payloads the
  ops insert, one helmet config per headgear context table. The 11 IDs the ops reference but
  `Extracted/` lacks are the new `TagDictionnary` objects, which ship under `records/bin/dicts`.
- **140 new IDs, none in the install's 385,408.** Ranges: `0x1F01C1B02x0` LODSelector / `…x1`
  mesh, `0xC0DE…`, `0x0FEEDBEEF…`.
- **Built from donors.** Each of the 9 `LODSelector`s equals its donor's vanilla `LODSelector` byte
  for byte except its own ID (offset 0) and the main-mesh pointer (offset 308 → the new `…_LOD0`).
  So every item shows the donor's vanilla LOD1–4 at a distance. Donors: `TP_Top_ScubaDiver`,
  `TP_Pants_ScubaDiver`, `TP_Balaclava_511-Nomad` (hood and hood + net), `TP_Helmet_OpsCoreFastXP`,
  `TP_Goggles_Scuba_Diving_Mask`, `TP_Tacvest_511_PlateCarrier`, `TP_Shoes_RangerBoots` (boots and
  fins). Each LODSelector ships into `DataPC_patch_01` **and** the Bootstrap patch, byte-identical
  in both, the same way the donors are shadowed across `DataPC` and the Bootstrap base.
- **New meshes bundle their textures.** Each `…_LOD0.data` holds Mesh + three TextureMaps +
  TextureSet + Material (the top's maps are 22,369,772 B each).
- **The rig: `BP_Scuba_TubeRig_P3` (`0xC0DE5370001`) is vanilla
  `BP_TacTailor_HydrAdvPack_MEDIUMVEST` with 8 bytes changed** (diffed against pristine
  `Backups\DataPC.forge`; the other four HydrAdvPack variants differ by thousands): the skeleton's
  ID, and two floats in the 48,525-byte Reflex3 blob (blob offsets 46,574 and 46,960). Decoded
  with `tools/reflex3.py`: **`p3` 0 → 0.5 on physics records 0 and 1** (chain
  `276e5795 → 3678b950` under `7dcd5e11`). Nothing else in the blob moved. The rig is assigned by
  the shipped `TP_Vest_ScubaVest` BuildTable.
- **The `.bin` payloads are serialized engine objects.** `rows/` = a `BuildRow` tree (`BuildRow`,
  `BuildTag`, `BuildTags`, n × `BuildTag`); `dicts/` = a `TagDescriptor`; `groups/` =
  `TagGroupDescriptor` → `BuildTags` → `BuildTag`; `prefetch/` = one PFI record. Every object
  carries a container-local `0xF800xxxx` number. 39 of 40 row files use numbers above all of their
  target table's. **The `GlassGOGGLES` row uses `0x51`–`0x56`, and vanilla `GlassGOGGLES` already
  has `0x51` (`RowSelector`) and `0x52` (`BuildTags`)**, in the 2023 pristine patch and in this
  install. Whether the manager renumbers, or the table ends up with duplicates, is unknown.
- **GRB Mod Manager 1.0.6 never repacks.** From its `app.asar`: it copies mod files into ATK's
  `Extracted\` tree (`gamePath` = `…\Ghost Recon Breakpoint\extracted`), then logs "Installation
  finished. Please repack the following files in AnvilTool". Its `launchAnvilTool()` only opens
  the ATK window. Backups are "ownership-aware": an original is saved under
  `_GRBbackups\originals\` only when no other mod owns the file yet. 113 `.BuildTable` files are
  written by more than one installed mod (e.g. `var_facepaints` by three shemagh/facepaint mods,
  `PMC_patch` by eight SC_Revamp_PMC mods). This install's `Extracted\DataPC_patch_01.forge\Extracted\`
  holds unpacked folders for exactly the three containers SCUBA's ops edit (Game Bootstrap
  Settings, `DBContainerEntry_0X104634F921`, `TEAMMATE_Template`) plus `MIS_Y2E4_Katya_Maksimov`.
- **This install's `TEAMMATE_Template` has a different forge-entry ID.** Pristine 2023
  `DataPC_patch_01` keeps it at entry `0x165C84D83A1` (917,279 B). The live `DataPC_patch_01` has
  no such entry. The container is keyed `0x19D30A1CAEC` (8.4 MB, 3,963 resources, first resource
  `OUT_RIFLEMAN`) and holds the EntityBuilder `0x165C84D83A1`. The ops name `0x165C84D83A1` as
  their `entry`.

### VERIFIED — PrefetchingFileInfos (ID 145), decoded
- **Frame:** `u64 0x1004FA9957FBAA33 | u16 3 | u8 0 (LZO1X) | u16 0x8000 | u16 0`, then blocks
  `{u8 1 | u32 comp | u32 uncomp | u32 check | data}` and a closing `u8 0`. A block whose comp
  equals uncomp is stored raw. The per-block `more` byte is why `read_cfd()` could not parse it
  (2026-09-16 (night) census note). `check` is not zlib's adler32 of either side.
- **Table:** `u32 n | n × {u64 ID, u32 size, u32 offset} | u32 data_size | data`. **Record:**
  `u16 0 | u16 k | k × {u64 ID, 3 bytes}`.
- **Proof:** on nine forges (`DataPC`, `DataPC_extra`, `DataPC_Resources`, the Bootstrap base,
  `DataPC_patch_01`, `extra_patch_01`, `Resources_patch_01`, `Bootstrap_Split_patch_01`,
  `OrphanCells_Split_patch_01`), every
  frame ends on the entry's last byte and every table ends on the last decoded byte. Record counts
  are the entry count minus the two sidecars (`DataPC_Resources` 123,569; `DataPC` 48,705). The
  LZO1X decoder is a plain port of the reference state machine, now in
  [`../tools/prefetch_inspect.py`](../tools/prefetch_inspect.py).
- **The package's 45 prefetch records:** 27 are byte-identical to vanilla records (the
  LODSelector's lists the donor's LOD1–4, the mesh's lists the donor's textures). 9 are empty (UI
  icons, as in vanilla). 9 are new, each MapDesc → its own icon, in the vanilla pattern. The mod's
  own textures appear in none: they sit inside the mesh's container.

### INFERRED
- **The recipe for a brand-new appearance item** is the union of what this package touches: mesh
  container, UI icon + `TextureMapSpec`, LODSelector (in both shadowed forges), item BuildTables,
  slot-table subtables/rows/tags, CharacterSmith entry + menu placement, `TagDictionnaries`
  registration, a string, and prefetch records. Leaving any one layer out has not been tested.
- The ops format exists so mods survive an update that replaces the `_patch_01` forges (the
  2026-09-29 update did). Ops against vanilla records can be re-applied; whole replaced
  containers cannot.
- The edited chain is the drinking hose: it is the rig's one unpaired chain. The other two sit
  mirror-image at ±z. Bone names do not resolve.
- `p3` = 0.5 was set on purpose, by hand or with a tool. 0.5 is not among the vanilla `p3`
  values in `reference/skeleton-reflex3-physics.md`.

### What this does to the wall (bone physics, lead B)
The 2026-09-20 (second) entry found that no installed mod changes a Reflex3 blob, and that the one unproven
step for an authored rig was "a blob the game did not compile". **This is a published mod that
ships one**, with the smallest possible edit: two values of one parameter, everything else
vanilla, under a new ID, assigned through a new BuildTable. If it runs for its users, the runtime
accepts edited constraint values. That is community evidence only; nobody here has run it. The
cheapest confirmation is to install it on a backed-up install, look at the vest hose, then swap
the 0.5 back to 0 and compare.

### NOT verified / open
- Any in-game behaviour; which manager and version reads `grbmod`; how that manager resolves an
  `entry` whose forge-entry ID has drifted (as `TEAMMATE_Template`'s has here).
- The 3-byte tail of a prefetch item (`01 00 00` on gear, `04 00 00` on the OrphanCells weapon
  parts); the PFI `check` algorithm; the 57 new tag names (not CRC32s of the obvious names); what
  `p3` controls.

### Environment
- Steam still has the 2026-09-29 update queued for this install at 02:57 local today:
  `StateFlags` 6, `TargetBuildID` 25349072, `BytesDownloaded` 0, `ScheduledAutoUpdate`
  1791365530 (05:32 the same morning). Every check above ran against build 12284183.

---

## Entry — 2026-10-07 (second) — GRB Mod Manager 1.15.7 read: it repacks by itself, re-applies merges, and looks `entry` up strictly by ID

**Trigger:** the maintainer downloaded the manager that reads `grbmod`:
`GRB Mod Manager 1.15.7 1602 1.15.7 2026-10-06T02-30Z ps6mMMAE2.zip` (117,246,111 B, Nexus 1602).
**Read, not run:** unpacked to scratch, nothing executed, the bundled `python.exe` included.
Write-up: [`../reference/grbmod-package-format.md`](../reference/grbmod-package-format.md#how-grb-mod-manager-1157-applies-it).

### VERIFIED — from the code
- **Same author as SCUBA CoD:** `package.json` `"author": "Fox77x"`, `"name": "grb-mod-manager"`,
  `"productName": "Ghost Recon Breakpoint Mod Manager"`. `grbpkg.js` `SUPPORTED_FORMAT = 1`.
- **Self-repacking:** `main.js` "Rebuilds the packed patch forge with tools/repack/manager_repack.py;
  no AnvilToolkit step is needed". `autoRepack` defaults to true. Base forges are never rewritten.
  A container gaining pages is rebuilt "from its packed bytes with only these pages changed".
- **Record edits** (`records.js`, `main.js` `repackForges`, `records_apply.pyc`):
  1. every step is dry-run first (no `--swap`);
  2. then apply → journal under userData `records\<mod>\<forge>\` → pack → verify → atomic swap;
  3. undo replays the journal;
  4. after any rebuild of a forge, every other enabled package's ops on it are re-applied
     (`apply --reapply`).

  Duplicate items are refused with "(another mod?)" messages.
- **`entry` is a forge-entry ID, strictly.** Disassembled `Entries.__init__` builds
  `index = {e[0]: (k, e) for k, e in enumerate(F.entries)}`. `Entries.get` raises
  `Refused(f"{basename(forge)} has no entry {entry:016X}")` when the ID is absent, with no fallback.
  `main.js` words it "… doesn't have a game record this mod adds to (made for another game
  version?)". **So SCUBA CoD is refused on this install**: `DataPC_patch_01` holds
  `TEAMMATE_Template` under `0x19D30A1CAEC`, not `0x165C84D83A1` (first entry of the day).
- **Rows are renumbered:** `records_tmpl.add` calls `_reseq` (uses `object_ids`, `pack_into`)
  after inserting, and refuses a table "not numbered in sequence". This resolves the
  `GlassGOGGLES` numbering overlap noted in the first entry.
- **Fingerprints:** after every write, `_GRBbackups\forges\index.json` `current[forge]` = SHA-1 +
  size. A mismatch before the next write or restore throws `FORGE_CHANGED_MSG` ("… probably a game
  update or another tool … remove them from the list and add them again"). The exception
  (`rebaseline`) is an install into a forge no other managed mod uses.
- **Backups:** one permanent `<forge>.pristine.bak` (first write; never pruned) + `FORGE_BACKUPS_KEEP = 2`
  rolling copies, SHA-1-verified. The space check before a repack is Σ(size × 2 if no pristine
  yet, else × 1) + rebuild growth + largest forge + 256 MiB. Here: the first operation touching
  `DataPC_Resources_patch_01` (36,889,690,112 B) needs ≈ 111 GB; SCUBA's four forges ≈ 115 GB.
  D: had 88.1 GiB free when this was read. (SCUBA would stop at the `entry` check first; the dry
  run comes before the space check.)
- **Wider format:** `plugins` (`.dll`/`.asi`, PE export check, a `dinput8.dll` loader with marker
  `GRB_LOADER_MARKER_1`), `config` `.ini`, `requires`/`conflicts`, `options/`, `dataFolder`,
  `keepOnUpdate`, `overlayHost`. On first start it copies a legacy userData folder
  (`Ghost Recon Breakpoint Mod Manager`, `GRB Mod Manager`, `GRB-Mod-Manager`) into its own.

### Method — reading CPython 3.14 bytecode without a 3.14
- `marshal.loads` in 3.12 accepts most 3.14 code objects, but `co_code` comes back de-optimized
  through **3.12's** opcode table, which garbles it. Two modules use 3.14's new slice type
  (`:`) and do not load at all.
- Fix: a 60-line marshal reader that keeps the raw code bytes (`m314.py` in the session scratch).
  Then rebuild `opmap` from the bundled `Lib/_opcode_metadata.pyc`: its dict literal compiles to
  `LOAD_CONST name, LOAD_SMALL_INT value` pairs (238 names, no collisions; `LOAD_CONST` = 82,
  `LOAD_SMALL_INT` = 94, `RESUME` = 128). Disassemble with 3.14's inline-cache sizes (`LOAD_ATTR`
  9, `LOAD_GLOBAL` 4, `BINARY_OP` 5, `CALL`/`CALL_KW` 3, `TO_BOOL` 3, `STORE_ATTR` 4, jumps and
  compares 1). The output reads cleanly end to end, which is the check that the table and cache sizes are right.

### NOT verified / open
- Nothing was run: the manager's behaviour in practice, its forge writer's output, and whether
  the game loads what it writes.
- What re-keyed this install's `TEAMMATE_Template` entry, and how common that is in modded installs.

---

## Entry — 2026-10-08 — Wildlands read against GRB: the same forge, LZO containers, and two ponchos whose cloth is GRB's cloth without the wrap

**Trigger:** the maintainer installed *Ghost Recon Wildlands* (GRW, Steam) and asked how it holds up
against this repo's GRB work. Machine: **SylDesk**, install `D:\SteamLibrary\steamapps\common\Wildlands`
(311 files, 77.3 GB, every file dated 2026-10-08, so vanilla). **Read-only:** nothing was written to
the install, nothing was launched. All reads went through throwaway scripts in the session scratch.
Container decompression called `lzo1x_decompress_safe` from ATK's own `Libs\lzo.dll` (native x64 LZO2)
through ctypes. GRB comparisons used the SylDesk GRB install (`H:\SteamLibrary\…`).

### VERIFIED — forge layer: unchanged
- **19 forges, all `scimitar` version 27**, the same as GRB. `forge_inspect.forge_entries` reads every
  one unmodified: 236,145 entries, 0 duplicate IDs, **1 FileSet each** (GRB's Ubisoft-written forges
  have 2).
- **No `DataPC_Resources`.** Meshes and textures live in `DataPC` (7.7 GB) and `DataPC_GRN_WorldMap`
  (20.4 GB, plus a 14 GB patch). DLC ships as `dlc_<N>\DataPC_<N>_dlc.forge` and
  `dlc_<N>\DataPC_GRN_WorldMap_<N>_dlc.forge` (N = 2, 27, 28, 29, 30), not as patch slots.
  No `oo2core_*.dll` ships with the game.

### VERIFIED — container layer: one field narrower, a different codec
- Same `CompressedFileData` magic, same 7-byte CompressionInfo, 32 KB blocks. **Version 1** (GRB: 3).
  **Algorithm 1 (LZO1X-999) in base and patch forges, 0 (LZO1X) in DLC forges** (GRB: 3, Oodle
  Mermaid), sampled at about 60 entries per forge across all 19.
- **v1 block-info entries are `uint16` pairs** `(uncompressed, compressed)`, where v3 uses `int32`
  pairs. Hex of `Cloth_bol_E_PonchoPlastic`: `nblocks 1`, `2c 00 26 00` (44 → 38 B), adler32,
  38 B, then the second descriptor's magic at byte 65, exactly where that layout puts it.
- **The decompressed files block is GRB's.** `data_inspect.walk()` reads it unchanged: the same
  `TypeId | len | nameLen | name | FileHeader | payload` framing, FileHeader `00`. A census over
  every container in all 19 forges (skipping only texture, terrain, shape, sound and
  streamed-animation payload types) decompressed and walked **every one to its last byte**, with zero
  failures. It found 1,107 inner resource types.
- **ATK 1.3.1 has no Wildlands.** `AnvilToolkit.Utils.Game` (22 values) has no GRW member;
  `DataStorage.DataVersions` lists only Steep `(2, 5, 32768…)`, Origins `(2, 8, 262144…)` and GRB
  `(3, 3, 32768…)`. ATK cannot unpack GRW, and nothing in `atk_bridge.py` applies to it.

### VERIFIED — what is where
- Forge-level types: 134 in GRW, 68 in GRB. GRB's top-level `DB*` gameplay records (`DBUnlockable`,
  `DBKnowledge`, …) are absent at GRW's forge level (GRW keeps `DBLootConfig`, `DBLocationInfos`
  and others *inside* containers), and GRW adds about 50 `*DLCAddon` types. **`Skeleton`: 0 at forge
  level vs GRB's 2,183**, but 7,444 inside containers. `Animation`: 0 vs 1,564 (40,399 inside).
  **`Cloth`: 378 vs 107.**
- **GRW ships two ponchos with cloth physics:** `Cloth_UNP_ElYayo_Poncho` (mesh
  `CN_Primary_ElYayo_Poncho_LOD0`, 1232441844093) and `Cloth_bol_E_PonchoPlastic` (mesh
  `bol_E_PonchoPlastic_LOD0`, 372745116739). Also capes (`Cloth_civ_f/h_diablada_cape`), a ghillie
  cloak, coats, aprons, skirts, and cloth on hair braids, necklaces, hat strings and backpack straps
  (`Cloth_Backpack_TheDivision_Straps`).
- **A GRW cloth container holds the same three resources as GRB's:** `Cloth` + `SoftBodySettings` +
  `LiteRagdoll` (GRB checked on Walker, Blake and the kilt). GRB's `SoftBodySettings` is 192 B in all
  three; GRW's are 157, 165 and 189 B, so that resource changed layout between the games.

### VERIFIED — the cloth: GRB's `ClothPackage` minus the wrap
- **`motioncloth.py` parses GRW's `ClothPackage` and rewrites it byte for byte**
  (`--roundtrip OK`). El Yayo poncho: 1 LOD, a 456-point / 810-triangle cage, 66 sections. The
  plastic poncho has a 2,680-point / 2,144-triangle cage, and the diablada cape 205 / 354.
- **Section types: GRW ⊂ GRB.** Over three GRW cloths and four GRB cloths (Walker, Blake trench and
  belt, kilt): **54 shared, 0 GRW-only, 32 GRB-only**. The GRB-only ones are §3085, the whole
  **§4374–4410 MeshMapping run** (`clothmap.py`'s quantized wrap), §4386, §4389–4393, §4414,
  §4415, §4444–4445, **§4530–4532** (per-vertex data) and **§4561–4565** (additional-vertex
  barycentrics). GRB cloths carry 2 bodies of 101–109 sections; GRW's carry 1 body of 64–66.
- **The LOD around the package is ATK's `MotionSoftBodyLOD` (Unity/Syndicate branch), almost
  field for field.** Six per-vertex byte arrays (MaxDistance 456, BackStop 0, GravityScale 456,
  Damping 456, SkinWidth 0, Friction 0) end exactly on the package's `i32` length, then
  `TriQuadIndex` 810, `VertexPos` 456, `VertexNormals` 456, `Indices` 2,430, and then
  **`VisualVertexMappings`: 525 objects**. GRB's cloths hold 0 there. This confirms from data what
  `clothwrap.py`'s comment had inferred from ATK's layout: the "empty list" before GRB's render
  count is the vestigial `VisualVertexMappings` slot.
- **A mapping is a 37-byte object:** a 12-byte header `{u32 0xF8000000|id, u32 0, u32 0x62BA80E1}`
  (`0x62BA80E1` = CRC32 `SoftBodyVertexMapping`), then exactly ATK's Unity/Syndicate fields:
  `bool UseVisualSkinning | u16 TriangleIndex | f32 Offset | u16 Indices[3] | f32 Weights[3]`.
  **`TriangleIndex` names the cage triangle whose vertices are `Indices`, in order, in every record
  of all three cloths (525/525, 858/858, 798/798).** `Offset` is 0.0 in every record.
  `UseVisualSkinning` is set on 85/525, 399/858 and 414/798.
- **A GRW cloth LOD carries its own copy of the render mesh.** Straight after the mappings (with
  no `TrueDuplicateVertices` or `CollapsedVertices` counts; GRW omits both lists) come
  `VisualIndices` 2,733 (911 triangles, max index 524, starting `0,1,2, 2,3,0`),
  `VisualTextureCoords` 525 `vec2` and `VisualVertexColors` 0. Further on: **911
  `SoftBodyFaceNTRange`** objects (28 B, one per visual triangle), **37 `MeshBone`** and **3
  `MotionClothLOD`**. Object IDs run on from 1 to 1,476 across all four runs.

### VERIFIED — skeletons: no Reflex3 in Wildlands
- **0 of 7,444** GRW `Skeleton` resources contain the `Reflex3SkeletonConstraints` hash
  (2386539642) or the blob magic `0x12341234`. The control: the same byte search finds both in
  **291 of the first 300** GRB skeletons in `DataPC.forge`.
- No inner type name matches reflex, jiggle, spring, constraint or secondary motion.
  Physics-flavoured types are `LiteRagdoll` (367) and `RagdollNew` (3).

### INFERRED
- **`Weights` reads as `(h, u, v)` with the third weight 1−u−v, GRB's convention, not ATK's three
  weights.** The first float is small and signed (−0.036 to +0.032; median 0.003, −0.001, −0.003),
  which fits a height along the normal. The other two sum to a median of 0.97, 0.74 and 0.70, and
  overshoot 1 at the edges as extrapolation would. **Untested:** it needs the render mesh's
  positions, which need a GRW mesh reader.
- **The engine moved the wrap between the games.** GRW maps render vertices with float
  `SoftBodyVertexMapping` objects *outside* the package. GRB left that list empty and put a quantized
  copy *inside* the MotionBody (§4374–4410) plus a GPU-buffer block after the package.
- **`UseVisualSkinning` is GRW's version of GRB's `0xFFFF` table entries** (a vertex that skins
  and does not follow the cage). Unchecked.
- **Wildlands has no bone physics, so GRB's Reflex3 is new in GRB.** That would explain why GRW
  puts hair, necklaces and straps on cloth where GRB moves hair, straps and vests with Reflex3 bones.

### What this means for the lanes
- **2A (cloth rebind) gains a second corpus and a poncho.** A GRW poncho is a cage plus a
  **ready-made binding** to its own mesh (cage triangle and weights per render vertex). To port one
  into GRB, keep the 54 shared sections and **synthesise the 32 GRB-only ones and the mapping block
  from the GRW records**. That is the encoder `next-session.md` already asks for, except that the
  binding is given rather than computed. GRW is also a second test oracle: an encoder that
  re-derives GRW's own `SoftBodyVertexMapping`s from geometry has been checked against Ubisoft's
  answer. ATK's `SoftBody` rebind code (`ComputeBarycentric`, `ClosestPointOnTriangle`) emits this
  exact object.
- **2B (Reflex3) gains nothing.** GRW has no Reflex3 to compare against.
- **Do not copy GRW assets into this repo** (rule 3). Document them; point at the install.

### NOT verified / open
- **A GRW mesh reader.** It would test the `(h, u, v)` reading and is needed for any port.
  `atk_bridge` cannot help, because ATK has no GRW.
- The bytes between `VisualVertexColors` and the first `SoftBodyFaceNTRange` (about 17 KB in the El
  Yayo poncho), the `SoftBodyFaceNTRange` fields, and the `MeshBone`/`MotionClothLOD` tail.
- Whether GRB would accept a cloth built from GRW data. Nothing was written and nothing was
  launched, and lane 2A's STEP 1 (does a modified cloth load?) still gates any port.
- GRW's `GR_PLAYER_Template`, `CharacterSmith*` and `DB*` records, the lane-2B and lane-4
  analogues, were seen by type only.
- ~~The scratch reader is not a repo tool. `data_inspect.read_cfd` would need two changes to read
  GRW: `uint16` block info when the version is 1, and an LZO path for algorithms 0 to 2.~~
  **Done the same day**, see the addendum below.

### Addendum, same day: the repo's tools read Wildlands
- **`data_inspect.read_cfd` reads both versions.** It reads `uint16` block info when the version
  is 1, and decodes algorithms 0–2 with ATK's `lzo.dll` (`lzo1x_decompress_safe` for 0 and 1,
  `lzo2a_decompress_safe` for 2), found on first need through `atk_bridge.find_atk()`. Every tool
  built on `read_cfd` or `read_container*` reads Wildlands with no change of its own.
  `--forge <forge> <name|id>…` reads a container straight out of a forge (GRB or GRW), and
  `--extract <dir>` copies its bytes unchanged, which stands in for the ATK unpack Wildlands lacks.
- **`motioncloth.load_resource_payload` now delegates its `.data` path to `data_inspect`.** It had
  its own Oodle-only reader that returned the first resource's `len` bytes counted from the
  FileHeader: one byte early, the slice `data_inspect` fixed on 2026-09-16. So every cloth read
  from a `.data` lost its last byte. **Nothing read that byte.** On 16 GRB cloth containers,
  `motioncloth` (report and `--roundtrip`), `clothmap` and `cloth_inspect` print byte-identical
  output before and after (64 runs). 20 GRB containers through `data_inspect` also print
  identically, apart from the reworded algorithm label.
- On the extracted GRW ponchos, `motioncloth --roundtrip` and `cloth_inspect` work. ~~`clothmap`
  detects the populated `VisualVertexMappings` slot and says it does not decode that layout yet.~~
  It decodes it as of the 2026-10-08 (third) entry.

---

## Entry — 2026-10-08 (second) — How the two worlds are built: one 128 m cell grid, packaged two ways

**Trigger:** the maintainer asked whether Bolivia (GRW) and Auroa (GRB) are implemented the same way.
**Read-only**, both installs, SylDesk. A research subagent did the survey; its scratch scripts and
outputs (`regionmap_grb.txt`, `cellpos.json`, `entries_*.json`, …) stayed in the session scratch and
are not in the repo. The `.wmap`/`.tbf` headers and the quadtree arithmetic below were re-checked
by hand. **GRB caveat:** the install is modded, but its `_Split` base forges are dated 2025-09-30
and were treated as Ubisoft's; patch-forge counts may include mod content.

### VERIFIED — the same grid technology
- **Both worlds are a 128 m leaf-cell grid indexed as a quadtree,** streamed in
  `GridCellDataBlock` containers. `Cell<N>` is a linear quadtree index: deepest level first, the
  root last, row-major within a level. The cell payload stores N as a `u32`, and a cell's ID is
  its family's base ID + N.
- **The `World` header gives the grid.** GRW: corner (−8192, −8192), 128 leaves per side,
  8 levels, 21,845 cells, root `Cell21844`, 16.4 km square. GRB: (−16384, −16384), 256 per side,
  9 levels, 87,381 cells, root `Cell87380`, 32.8 km square (4× the area). 21,845 and 87,381 are
  exactly full 8- and 9-level quadtrees. The grid formula fitted entity positions in all 217 GRW
  and 44 GRB sampled leaf cells.
- **Leaves present:** GRW 16,384 of 16,384. GRB 60,693 of 65,536, of which 71 % are `OrphanCells`
  (open ocean).
- **Three streaming layers in both games:**
  - **Main layer:** per-cell pilot navmesh `PilotResources_N`, particles, ambience.
  - **Short range** (leaf cells only): prop sets, `AutoGroup_MediumObject`.
  - **Long range** (coarse levels): `longRange`, `CoverFakeEntity`.

  GRW tells the layers apart only by ID family. GRB names them `_ShortGrid` and `_LongGrid`, and
  puts dynamic GI (`GIDyn_N`) in the short layer, where GRW keeps its GI probes in the main one.

### VERIFIED — what changed in GRB
- **Packaging.** GRW has one world forge pair: `DataPC_GRN_WorldMap` (21.35 GB, 63,351 entries) +
  `_patch_01` (14.67 GB), holding all 20,893 distinct cells, plus four DLC world forges. The DLC
  forges reuse cell numbers for small overlay layers (`Cell05750_DLC29_DataBlock`). GRB splits by
  region into seven `DataPC_TGT_WorldMap_<Region>_Split` forges (about 14.7 GB of bases):
  - **MaungaNui:** 10,445 leaves, 171 km², the main island.
  - **Darkwood:** north of MaungaNui.
  - **Windy:** south-west.
  - **Golem:** far north-east, about 10–14.7 km out. Its content matches the Golem Island raid.
  - **Egg:** 2.2 km².
  - **OrphanCells:** the ocean.
  - **Bootstrap:** no leaf cells; it carries the `World`, the coarse cells, Seasons and the root's
    content.

  The names are internal codenames.
- **Meshes and textures moved out of the world.** 60 sampled GRW cells embed 2,351 `Mesh` and 251
  `TextureMap` resources. 60 GRB cells embed none: their 2,436 `LODSelector`s point at 6,202 meshes
  in `DataPC_Resources.forge`, and 0 references resolve inside the cell.
- **The `World` reaches cells differently.** GRW's `World` lists all 28,658 base cell IDs. GRB's
  lists only Bootstrap's 4,074; every other cell is injected by its region forge.
- **GRB assembles a cell from several forges ("MultiForge").**
  - `MultiForgeOriginalTargetInjectionInfo` (86,926; 22 B each): one per cell, sitting beside the
    cell (86,909 of 86,926). ID = `0x8000000000000000 | (cellID << 20)`, and the payload points
    back to the cell.
  - `MultiForgeObjectDataContainer` (12,152): named `MFD_GridCellDataBlock_CellN_DataBlock(0xID)`,
    each holding one forge's share of a cell's objects.
  - `ForgeObjectDataInfo`: one per Split forge, indexing it (Windy 241, Darkwood 309).
  - 2,917 cells exist in 2 to 6 base forges.

  GRW has none of these types. Its `WorldDLCContentData` already uses the derived-ID scheme.
- **Root cell.** GRW's `Cell21844` is 84 MB decompressed, with `Player_Start` and `Terrain_001`.
  GRB's root is a 139-byte stub copied into 6 forges. The real content sits in per-forge pieces:
  Bootstrap's holds `Player_Start`, `Terrain_TGTWorldMap` and about 1,300 terrain-material
  resources.
- **World files outside the forges (headers re-checked by hand).**
  - **`gr.wmap` / `gr_h.wmap`** (GRW): a header `32768, 256, 128, 7`, then raw data.
    715,784,208 B = 16 + exactly a 32768² BC1 image with 7 mips, i.e. 0.5 m/pixel over the grid.
  - **`tgt.wmap` / `tgt.wmp2`** (GRB): magic `0xFFFFAB41`, then `1, 2, 65536, 512, 128, 7`, then an
    offset table of 349,504 (= 16 × 21,844) chunks, compressed with something not identified
    (Oodle guesses failed). `wmp2` is sparse: 58,875 chunks.
  - **`.tbf`:** magic `FBT\0`, **v1 in GRW** (`PCgr_terrainlin0/1`), **v2 in GRB**
    (`PCtgt_terrainlin0/1/2`). Each holds a node table for an exact quadtree, and its first data
    offset is header + table: GRW 87,381 nodes (9 levels, 8 B records), GRB 349,525 (10 levels,
    16 B records). `lin1` is the full set; `lin0` and GRB's `lin2` are subsets.

### INFERRED
- `gr.wmap` is a world map or macro texture (its size and mip count fit an image exactly; not
  decoded).
- The terrain quadtree runs one level deeper than the cell grid, which suggests 64 m terrain tiles.
- MaungaNui as the main island rests on its Erewhon cinematics. Only Golem's name matches an
  in-game place outright.

### For modders
- **GRW:** a world edit goes into `DataPC_GRN_WorldMap_patch_01`. Cells are self-contained, so
  geometry and placement change together. ATK cannot unpack it.
- **GRB:** geometry and textures go into `DataPC_Resources_patch_01`. Placement goes into the
  `_patch_01` of the right `_Split` forge, and since a cell's objects can be spread over several
  forges, the edit has to find the forge that holds the object. Global content lives in
  Bootstrap's root piece.

### NOT verified / open
- The `tgt.wmap` codec, the `.tbf` record contents, and the GRB region names' in-game meanings.
- Nothing was written or launched.

---

## Entry — 2026-10-08 (third) — A Wildlands mesh reader, the mapping proven against five meshes, and a poncho rebound in vanilla


**Trigger:** the maintainer asked for a Wildlands mesh reader, to test the first entry's inferred
`(h, u, v)` reading. **Read-only**, SylDesk. Source of the layout: ATK 1.3.1's `CompiledMesh`,
`ClusteredMeshData`, `MeshData`, `MeshPrimitive`, `MeshInstancingData`, `Vertex`,
`PackedS16Vector4` and `PackedUV`, decompiled. New tool: [`../tools/grw_mesh.py`](../tools/grw_mesh.py).
`clothmap.py` gained the Wildlands branch.

### VERIFIED — a Wildlands mesh is ATK's GRB mesh minus two `u32`s
- **`CompiledMesh` follows ATK's GRB branch to the byte**, `UVQuantizationFactor` included (ATK
  reads that field for GRB only): `Data`, a `!= 3` byte, `ClusteredMeshData`, `MeshData`, the
  instancing list, `PlatformVersion 26`, `SDKVersion 7`, `QuantizationFactor 2.0`,
  `UVQuantizationFactor 0.9948` (El Yayo poncho).
- **`ClusteredMeshData` and `MeshData` both lack the `u32` GRB reads before `VertexBufferData`.**
  In `ClusteredMeshData` that is why the vertex buffer's length sat 4 bytes early against GRB's
  layout. In `MeshData`, El Yayo's bytes after the shadow primitive are exactly two zero dwords
  (VB and IB lengths), then the instancing count `1` and its object header. The parser checks
  every object header it walks into, so a third dword would have failed it.
- **`MeshInstancingData` is GRB's branch:** 274 B per submesh, with the bone table padded to 256 B.
- **Vertices:** GRB's garment vertex without the trailing `Col4ub`, 32 B
  (`Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Joint4`), or 40 B with eight influences. On
  the stride-40 plastic poncho, eight weights sum to 255 on all 858 vertices. **The format byte does
  not carry over:** Wildlands' `1` is the 40-byte `Joint8` layout, GRB's `1` is `Joint4_Col4ub`
  (36 B).
- **Scales:** position = `i16 / 32767 × QuantizationFactor`, UV = `i16 / 32767 ×
  UVQuantizationFactor`, ATK's normalisation. Against the cloth's own float UVs for the same 525
  vertices, the median error is 1.5e-5 with `/32767` and 3.1e-5 with `/32768`. With the factor, UVs
  pair cloth visible vertex *i* with mesh vertex *i*. The index buffer is a plain triangle list
  (every index below the vertex count), and the El Yayo poncho renders as a clean poncho in
  Blender from the exported OBJ.
- **Census of the whole install** (every container outside texture, cell, sound, Phoenix and
  streamed-animation types; each mesh counted once by ClassID + size): **46,609 distinct meshes,
  62.9 M vertices; the structure parses on all 46,609, with 0 failures.** Format byte / stride /
  buffer:

  | format | stride | buffer | meshes |
  | ---: | ---: | --- | ---: |
  | 8 | 20 | clustered | 17,579 |
  | 0 | 32 | clustered | 10,654 |
  | 6 | 24 | clustered | 6,440 |
  | 2 | 44 | clustered | 5,745 |
  | 16 | 16 | clustered | 5,181 |
  | 7 | 28 | `MeshData` | 686 |
  | 8 | 20 | `MeshData` | 246 |
  | 9 | 24 | clustered | 36 |
  | 7 | 28 | clustered | 28 |
  | 1 | 40 | clustered | 7 |
  | 6 | 24 | `MeshData` | 6 |
  | 3 | 52 | clustered | 1 |

  The two skinned layouts (0/32 and 1/40) are the ones `grw_mesh.vertices()` decodes, and every
  sampled weight set in them (up to 256 vertices per mesh) sums to 255. The other strides are
  static props and world geometry, with layouts not mapped here; the tool refuses them rather than
  guess. **One mesh's indices exceed its vertex count:** `CIN_UNI_Support_Heli_LOD0` (70,549
  vertices, stride 44, more than a 16-bit index reaches). How such a mesh indexes is open; the
  census did not count how many other meshes pass 65,535 vertices.

### VERIFIED — the Wildlands mapping, against the meshes
- **The three "Weights" are `(h, u, v)`, applied as `(1−u−v, u, v)`** to the cage triangle `sim[]`,
  with `P = Σ w_k (x_k + h·n_k)` (GRB's rule, GRB's height). Rebuilt from the cage vs the real mesh:

  | cloth → mesh | verts | median | p90 | max |
  | --- | ---: | ---: | ---: | ---: |
  | El Yayo poncho | 525 | 0.124 mm | 0.67 mm | 3.40 mm |
  | diablada cape (male) | 798 | 0.302 mm | 1.09 mm | 2.73 mm |
  | diablada cape (female) | 798 | 0.271 mm | 1.07 mm | 2.19 mm |
  | Carter Reeds coat | 4,211 | 0.445 mm | 2.83 mm | 24.1 mm |
  | plastic poncho (rebound, below) | 858 | 0.413 mm | 1.94 mm | 8.04 mm |

  On the El Yayo poncho, the alternatives score: GRB's order `(u, v, 1−u−v)` 46.3 mm, ATK's three
  plain weights 34.7 mm median / 1,225 mm p90, ATK's weights normalised 3.5 mm / 38.9 mm. **Null
  control:** the winning reconstruction against a shuffled vertex pairing scores **452 mm**.
- The order is **rotated against GRB's** `(u, v, 1−u−v)`, each relative to its own record's
  `sim[]`.

### VERIFIED — Wildlands ships a poncho rebind
- `Cloth_bol_E_PonchoPlastic`'s body is `Sim_Bol_E_GhillieTop_B_LOD0`. **Its 2,680 cage positions
  are byte-identical to `Cloth_bol_E_GhillieTop_B`'s** (the packages differ elsewhere), and its 858
  mappings rebuild `bol_E_PonchoPlastic_LOD0` to 0.413 mm. Paired with the ghillie top's own mesh
  instead, it scores 368 mm. Wildlands ran Sami's operation on a poncho: the same pattern as
  Kropotkine's trench coat on Blake's cage in GRB (2026-09-18).
- `clothmap.py --install` finds a mesh by its cage name, so it finds the ghillie top here. It
  reports the vertex-count mismatch and says to pass the driven mesh with `--mesh`.

### INFERRED
- **An encoder can be checked against Ubisoft's answers before any launch.** Generate a mapping from
  (mesh, cage) geometry and compare it with the shipped `SoftBodyVertexMapping`s: five garments, one
  of them rebound. GRB's quantized form is then a re-encoding with known quantization (clothmap's
  header) plus the normal/tangent/binormal records Wildlands does not store.

### NOT verified / open
- The other `MeshData`/`ClusteredMeshData` buffers (`PrimitiveDescData`, the cluster tables), the
  Mesh wrapper in front of `CompiledMesh` (the parser locates `CompiledMesh` and does not read the
  wrapper), and meshes embedded in world cells (not in the census).
- The bytes between `VisualVertexColors` and the `SoftBodyFaceNTRange` run in a GRW cloth, still.
- Nothing was written or launched.

---

## Entry — 2026-10-09 — One ID space across both games, and worlds named by data

**Trigger:** the maintainer asked whether Wildlands' map could load in GRB. Read-only, SylDesk,
index-level reads of both installs (GRB's is modded, so its counts may include mod entries).

### VERIFIED
- **World forges are named after `World` resources.** Every `World` in both installs sits in
  `DataPC_<World name>[_<Region>_Split].forge`:
  - GRW: `GRN_WorldMap` (45517505207), `GRN_GhostRoom` (246945625870), `GRN_TitleScreen`
    (677625974291).
  - GRB: `TGT_WorldMap` (1403620829240), in Bootstrap, and **`GRN_GhostRoom` with the same ID as
    Wildlands', 246945625870**. GRB's copy is a 13,502 B stub; GRW's is 8.5 MB (10.7 MB patched).
  - This fits the 2026-10-04 reading of GRB.exe: no forge-name literals, names composed by
    `"%sData%s.%sforge"` from the platform table plus suffix getters *or a world name from data*.
- **The two games share one ID space.** 169,397 GRW entry IDs and 384,690 GRB ones (sidecars 16
  and 145 excluded) share 6,202:
  - **3,396 under the same name:** `TextureMapSpec` 1,496, `TextureMap` 786, `Mesh` 239,
    `CompiledMip` 222, `Entity` 49, `MaterialTemplate` 24, …, led by the engine defaults
    (`Default Normal Texture`, `UnitSphere`).
  - **2,806 under a different name.** Many are visibly one asset renamed: `VEG-Des-AtlasPricklyCactus01_*`
    → `VEG-Res-…`, `VEG-Des-Grass-PricklyCactusA_LOD0..2` → `VEG-Res-Pickup-PricklyPearCactus_LOD0..2`,
    `VEG-Ari-Grass-FrailejonA_LOD0` → `VEG-Res-Pickup-RosalesA_LOD0`.

### INFERRED
- GRB was built on Wildlands' asset database, not beside it. Wildlands content could keep its own
  IDs in a GRB forge with little collision risk, apart from the 2,806 IDs that mean something else
  in GRB now.
- **Which world GRB opens is decided by data.** A port would not have to touch the exe, but nothing
  here shows what selects `TGT_WorldMap` at start-up. That is the cheapest next question.
  **Answered in the next entry.**

### What a map port would still need (from the 2026-10-08 entries)
- **Static meshes.** World geometry is mostly strides 16, 20, 24, 28, 44 and 52; `grw_mesh` does
  not decode those layouts.
- **Materials.** GRW materials point at GRW shader templates.
- **Terrain.** `.tbf` changed from v1 to v2.
- **The map texture.** `tgt.wmap` uses a codec nobody has identified.
- **Assembly.** GRB's per-region MultiForge layout, where GRW's world is one forge.
- **Navmesh.** Per-cell `PilotResources`.
- **Gameplay.** Missions, factions and DB records would not come along.

---

## Entry — 2026-10-09 (second) — What loads `TGT_WorldMap`: entry 0x800 names it, and the exe carries it too

**Trigger:** the maintainer asked what makes GRB load `TGT_WorldMap`. **Read-only**, SylDesk:
both installs, `GRB.exe` and `GRW.exe` read as files. No disassembler was installed; the
instructions below were decoded by hand from the bytes.

### VERIFIED — the data: `Game Bootstrap Settings`, entry 0x800, in both games
- **Where:** entry **2048 (0x800)**, container and resource named `Game Bootstrap Settings`, type
  `GameBootstrap` (`0xE5A83560`), in `DataPC.forge` and `DataPC_patch_01.forge`. The GRB copy is
  37,344 B in both forges; GRW's is 71,736 B. This is the same entry the SCUBA `grbmod` edits
  (`TagDictionnaries`, 2026-10-07).
- **Its first field is the start world.** Payload: `u64 ClassID 2048 | u32 0xE5A83560 | 01 00 |
  u64 World`. The `World` is `TGT_WorldMap` (1403620829240) in GRB and **`GRN_WorldMap`
  (45517505207) in GRW**. In GRB a count of 12 follows, then `01 00 + u64` handles to other
  settings entries (the first four: `0x8AE`, `0xBEA`, `0xBE0`, `0x804`); GRW's count is 10.
- **It also holds a world registry: name → World ID.** Each element is
  `u32 0xFBB63E47 (World) | object header (0xF80002xx, 0) | u32 0x830B78C0 (LoadInfo) |
  i32 length | name, NUL | u64 World ID`:
  - GRB: `TGT_WorldMap` 1403620829240, `GRN_GhostRoom` 246945625870,
    `TGT_PhotomatonWorld` 0x19C825396DC, **`GRN_TitleScreen` 677625974291** (a Wildlands World
    GRB does not ship), `PhotomatonWorld` 0x17FB8EF0EBD, `PhotomatonWorld_SPW` 0x1A62CF6041E.
  - GRW: `GRN_WorldMap`, `GRN_TitleScreen`, `GRN_YoTest`, `Real_Extract_Rebel_PacKatari`, …, and
    a second registry of `MissionRoot`s that names `GRN_ALPHA` (377957697354).
  - `LoadInfo` is a generic name + ID pair. GRW's 0x800 uses it for many other lists too,
    including leftover Assassin's Creed 3 layer names (`AC3_Worlds`, `DebugEntities_AC2_DoNotUse`).

### VERIFIED — the exe: a constructor with the world IDs as constants
- **`GRB.exe` contains `TGT_WorldMap`'s ID exactly once.** File offset 112,491,861, inside function
  RVA `0x6fa36e0–0x6fa376a` (bounds from the exception directory). The function stores a vtable
  at `+0`, a pointer at `+0x10`, initialises five 12-byte members at `+0x18…+0x48`, then:
  `mov rax, 0x9DC8C3A20F; lea rax, [rax-0x31BD3FC]` (= 677625974291, `GRN_TitleScreen`)
  → `[rbx+0x58]`; `mov rax, 1403620829240` → `[rbx+0x60]`. Neither `GRN_GhostRoom`'s nor any
  Wildlands-only ID appears.
- **`GRW.exe` has the same constructor with one more field:** `GRN_ALPHA` (the `MissionRoot`)
  → `+0x58`, `GRN_TitleScreen` → `+0x60`, `GRN_WorldMap` → `+0x68`. GRB's is that struct with the
  `MissionRoot` slot removed, which fits GRB having no forge-level `MissionRoot`.
- No RTTI: the slot before the vtable points into code padding, so the class has no recoverable
  name. GRW.exe also keeps forge-filename literals (`DataPC_GRN_GhostRoom.forge`, …); GRB.exe does
  not (2026-10-04).

### VERIFIED — what else names the world (GRB, every container outside `DataPC_Resources`)
80,312 references to the two Worlds' IDs or names:
- **`TGT_WorldMap` by ID:** `PilotNavMeshResource` 62,249, `GIDynResource` 10,486,
  `QuestManagerCampaign` 3,180, `DBFastTravelEntry` 1,328, an unnamed type `#2780020384` 570,
  `DBGameArea` 120, `World` 44, `DBGameModeVariation` 14, `GameBootstrap` 4.
- **`TGT_WorldMap` by name:** `Entity` 2,264, `MultiForgeObjectDataContainer` 18,
  `GameBootstrap` 2.
- **`GRN_GhostRoom`:** only `GameBootstrap`, `DBGhostRoom` and its own `World`.

### INFERRED
- The bootstrap's first field picks the world the game starts in. Its registry supplies the name
  GRB.exe composes world forge names from (2026-10-04: names come from "a world name from data").
  The registry names match the forge names exactly, but the read of that name was not traced in
  code.
- The exe constructor seeds defaults for the same settings, and the data overrides them on load.
  This fits GRB's dangling `GRN_TitleScreen`: a Wildlands default nobody cleaned up. It is not
  traced either.
- **For a world port:** entry 0x800 is the switch, and it is already a modded entry. But navmesh,
  GI, quests, fast travel, game areas and game modes all name `TGT_WorldMap` by ID, so swapping
  the start world would leave them pointing at a world that is no longer loaded.

### NOT verified / open
- **The cheapest in-game test** (it needs the maintainer's go-ahead and a launch): override
  entry 0x800 in a patch forge with the first field repointed to `GRN_GhostRoom`, a world GRB
  already ships, and see where the game starts. **Run the same day; see the next entry.**
- The fields of `GameBootstrap` beyond the first, and which code reads the registry.
- Nothing was written or launched.

---

## Entry — 2026-10-09 (third) — First start-world test: the Ghost Room switch hangs GRB at the splash

**Trigger:** the maintainer chose the start-world test. **This entry records a write to the live
install and a launch**, on SylDesk, with the maintainer's go-ahead at each step; the install was
restored afterwards. Install state: Steam rewrote `GRB.exe` and most patch forges on 2026-10-08
05:35, so `DataPC_patch_01.forge` was Ubisoft's (831,782,912 B, 2 FileSets).

### What was done, in order
1. **Backup:** `D:\GRB_Backups\2026-10-09_pre-startworld\DataPC_patch_01.forge`, SHA-256
   `754F960E…8D75`, identical to the live file.
2. **The edit, built from the live forge.** Entry 0x800 is a **55,020-resource container** (110.6 MB
   decompressed, 33,288,189 B stored), not one resource. In its `GameBootstrap` record, the first
   field (files-block byte 50) changed from `TGT_WorldMap` to `GRN_GhostRoom` (6 bytes differ). The
   other 1,603 occurrences of `TGT_WorldMap`'s ID in the container were left alone. The metadata
   block was copied verbatim, and the files block was recompressed with `reflex3_write._compress_cfd`
   (Oodle Mermaid, 32 KB blocks): 32,298,687 B, SHA-256 `4996BE5B…`.
3. **The stale unpack folder was not repackable.** `Extracted\DataPC_patch_01.forge\` (newest file
   2026-07-03) lacked 38 live entries, among them the update's `DBUnlockable_25thAnniversary_*` and
   the gameplay `DBContainerEntry`. It also held 93 files matching no live entry (old mod work:
   KryptekRaid, HK416D SMR, Azrael drone). A repack would have reverted the update. It was renamed
   to `DataPC_patch_01.forge.stale-2026-07-03` (68,459 files, intact).
4. **Fresh ATK unpack** (by the maintainer): 2,409 files ↔ 2,409 live entries, 0 missing, 0 extra,
   0 duplicates. ATK did **not** overwrite its own `Backups\DataPC_patch_01.forge` (still 2025). The
   0x800 file was parked as `.bak` (skipped by ATK's repack) and the edit placed under its name.
5. **ATK repack** (by the maintainer): 830,308,352 B, ATK layout (1 FileSet). **2,408 of 2,409
   entries byte-identical to the backup**; only entry 2048 changed, and it equals the built
   container.
6. **Launch:** GRB sat on its splash window. After about 6 minutes: responding, 864 MB working set
   (flat), about one core busy, **38 MB read from disk in total and 0 bytes in a 5-second sample**.
   No log was written (`logs\` holds only a 2025 crash report). Killed with `taskkill /F /T`.
7. **Restore:** the backup was copied back (SHA-256 `754F960E…`, identical), and the unpack folder's
   0x800 file returned to vanilla (`16166FA8…`), so folder and forge match again. The test forge is
   kept as `…\DataPC_patch_01.forge.startworld-ghostroom`.

### VERIFIED
- With entry 0x800's first field pointing at `GRN_GhostRoom`, GRB **hangs at the splash** before
  reading more than 38 MB. That is about the size of the 0x800 container plus the exe's first reads.

### INFERRED, and why it is not yet a result
- Two explanations fit:
  - **(a)** The field is read at boot and chooses the start world, and GRB's 13,502 B
    `GRN_GhostRoom` stub cannot be started in.
  - **(b)** The game rejects our recompressed container whatever it contains. Our Oodle settings
    produce 32.3 MB where Ubisoft's produce 33.3 MB.
- Vanilla's own read volume at the splash was not measured, so the 38 MB has no baseline either.

### Next — the control (staged, not run) — **run the same day: it hung too; see the next entry**
- `control_2048_Game Bootstrap Settings.data` in the backup folder: the same recompression with **no
  edit**. 32,298,688 B, SHA-256 `8a31f2aa…`, decompressing to the vanilla bytes exactly. It goes
  through the same cycle: swap it into the fresh folder, ATK repack, launch.
  - **It boots:** the hang came from the world switch, and (a) holds.
  - **It hangs too:** our container recipe is the problem, and every container this repo rebuilds
    (`reflex3_write`, `skeleton_bones`, `clothwrap`) inherits it.

  Measure the read volume either way, as the baseline.

---

## Entry — 2026-10-09 (fourth) — Our container writer froze the game: one header field, `0` instead of `32768`

**Trigger:** the control from the previous entry. **Writes and launches on the live install**,
SylDesk, with the maintainer's go-ahead at each step. Every run used the same cycle: swap one 0x800
file into the fresh unpack folder (hash-checked), ATK repack, verify 2,408 of 2,409 entries
byte-identical to the backup, launch, log `ReadTransferCount` and working set every 5–10 s, kill,
restore. The backup (`754F960E…`) was restored and verified after each failed run.

### VERIFIED — four launches
| run | 0x800 file | files-block header | result |
| --- | --- | --- | --- |
| 1 (previous entry) | Ghost Room, our recipe | `3, 3, 0, 32768` | froze at splash: 38 MB read, 866 MB, flat |
| 2 | control: vanilla content, our recipe | `3, 3, 0, 32768` | froze identically: 38 MB at 14 s, then nothing for 2+ min |
| 3 | vanilla (Ubisoft's container) | `3, 3, 32768, 32768` | main menu: 332 MB by 17 s, settled at 568 MB / ~1.9 GB |
| 4 | control with the header fixed | `3, 3, 32768, 32768` | main menu, then **into the world**: 331 MB by 24 s, 3.96 GB read |

- **The cause is the files block's first `u16` size field.** Ubisoft writes `32768` in both size
  fields, in all four CompressedFileData blocks checked (meta and files, in the 0x800 container).
  `reflex3_write._compress_cfd` and `clothwrap.py`'s writer packed `struct.pack("<hBHH", 3, 3, 0,
  BLK)`, putting `0` in the first. Runs 2 and 4 differ **only** in that field (decompressed bytes
  identical to vanilla in both). The per-block checksum was ruled out: Ubisoft's blocks use adler32
  seeded **0** (3,399 of 3,399), as ours do.
- **Run 4 is the first time anything this repo's tools wrote has run in game.** It is a 110 MB
  container rebuilt by `_compress_cfd`, carried through ATK's repack, past the menu and into a
  loaded world.
- **The freeze signature:** responding, one core busy, working set flat, reads stopped at
  ~38 MB, 14 s into the boot. That is before the game reads anything near its normal ~330 MB.
- **Run 1 is void as a world test.** It froze on the header, so the world question is reopened.
  The header-fixed Ghost Room container (`ghost-fixed_2048_…`, SHA-256 `1E4BCE25…`) is repacked
  into the live forge, verified (only entry 2048 differs; first field `GRN_GhostRoom`), and **not
  yet launched**.
- **Fixed in the tools:** `reflex3_write.py` (and `skeleton_bones.py`, which writes through it) and
  `clothwrap.py` now write `32768, 32768`. The control files are kept as evidence in
  `D:\GRB_Backups\2026-10-09_pre-startworld\`: `control_…` (`0`) and `control-fixed_…` (`32768`).

### INFERRED — July's cloth record, re-read
- **2026-07-02:** compressed cloth edits written into base `DataPC.forge` "loaded fine" and had no
  effect. Those containers already carried the `0`. The forge shadow (2026-07-03) explains both:
  the game reads the WorldMap copy, so the edited container was never decompressed.
- **2026-07-03:** "a `DataPC_patch_01`-only cloth override **hangs** ~34 % into the post-title load
  (CPU spinning, Responding-but-stalled)". The patch override forces the read, and the hang
  matches today's signature. **This is now better explained by the header bug than by an
  "incomplete override".** The forge shadow can still be true; the rule "a single-patch override
  hangs the load" is unsupported.
- **The STEP 1 cloths staged in July** (Bodark pattern, kilt cloths 90001/90002) were written with
  the `0` header and would have hung too. They must be rebuilt with the fixed writer before STEP 1
  means anything. On SylDesk they sat in the unpack folder now renamed
  `DataPC_patch_01.forge.stale-2026-07-03`.
- 2026-07-02's "RAW blocks crash or hang at load" came from an earlier, lost scratchpad writer.
  Whether it also wrote the `0` is unknown, so that conclusion is suspect too, but untested.

### NOT verified / open
- ~~The Ghost Room run with the fixed header: the actual world test.~~ **Run 2026-10-10; see the
  next entry.**
- The STEP 1 cloth test, rebuilt with the fixed writer. Lane 2A's gate is open again, cleanly.
- Why the field matters (presumably a buffer sized from it), and whether the second field is read.

---

## Entry — 2026-10-10 — The start-world field works: pointed at the Ghost Room, GRB's boot load stalls at 34 %

**Trigger:** the world test the previous two entries set up. **A launch on a modified live
install**, SylDesk, with the maintainer's go-ahead. The forge was the header-fixed Ghost Room repack
from 2026-10-09: verified the morning of the test, with only entry 2048 differing from the backup
and its first field `GRN_GhostRoom`. Nothing had changed overnight (`GRB.exe` still dated
2026-10-08).

### VERIFIED
- **Launch path:** Steam started `GRB.exe`, which exited after 2 s while `UbisoftGameLauncher`
  started. A second `GRB.exe` (pid 23280) followed at 09:08:00. The first process is a hand-off,
  not a crash, and loggers must follow the second.
- **It does not reach the main menu.** The boot load stalls at **34 %** on the loading screen. From
  09:08:56: 611–613 MB read, then **0 reads**, working set flat at ~2.0 GB, about 1.2 cores busy,
  responding. It was killed at 09:14 and the vanilla backup restored (SHA-256 `754F960E…`
  identical), with the unpack folder's 0x800 file back to vanilla. The test forge is kept as
  `…\DataPC_patch_01.forge.startworld-ghostroom-fixed`.
- **The comparison is one field.** The fixed control (2026-10-09, same recompression, same
  header, `TGT_WorldMap` in the field) reached the main menu at ~569 MB / 1.9 GB and loaded into
  the world (3.96 GB read). This run differs only in the six bytes of that field, and stalls before
  the menu.

### INFERRED
- **Entry 0x800's first field names the world GRB loads during boot, before the main menu.** The
  menu itself waits for it. The Ghost Room stalls the load because GRB's `GRN_GhostRoom` is a
  13,502 B stub World with a 229 KB forge, so there is nothing to stream. "The field selects the
  start world" fits every observation, but a world that loads would prove it; none did.
- **The 34 % stall matches July's** (2026-07-03: "~34 % into the post-title load, 1.98 GB, CPU
  spinning, Responding-but-stalled"). The likely reading: 34 % is where the boot load streams
  world-dependent data, and anything unreadable there spins rather than crashing. That covers a
  `0`-header cloth in July and a world with no content now.
- **For the Bolivia question:** the switch is data, not code. A start world GRB *can* load would
  need real content: converted cells, terrain and a populated World. A stub is not enough.

### NOT verified / open
- A positive test: point the field at a world that exists and loads. The registry's
  `TGT_PhotomatonWorld`, `PhotomatonWorld` and `PhotomatonWorld_SPW` have no forge-level `World`
  entry in GRB; whether they live inside a container was not checked.
- Whether the loading screen showed anything Ghost-Room-specific (not observed).
- ⚠️ **Corrected the same day (next entry):** GRB's `GRN_GhostRoom` is not a stub. Its forge holds
  a small, real world, so "nothing to stream" does not explain the stall.

---

## Entry — 2026-10-10 (second) — Porting Bolivia: every asset layer measured, and a mesh converter that reproduces GRB's own bytes

**Trigger:** the maintainer set the goal "see if we can port Bolivia from GRW into GRB". **Read-only
on both installs** until the staged test at the end, SylDesk. Scratch scripts stayed in the session
scratch. Method: the two games share 6,202 entry IDs, so the same asset exists in both serializations.
Every format rule below was derived from those pairs and then checked by converting the Wildlands copy
and comparing it with GRB's.

### Correction — GRB's Ghost Room is a real world, and it looks like the main-menu scene
- `DataPC_GRN_GhostRoom.forge` (229 KB) holds 10 entries: the `World` (container 13,502 B; the
  `World` payload alone is 10,728 B), a `Season`, a `MeshShape`, and four cells (`Cell00119`,
  `Cell00120`, `Cell00136`, `Cell00340`). These hold 59 entities, lights, `Player_Start`, the menu
  particle FX `GFX_UI_Menu-Swamp/Forest/Dust/Ashes`, a `BGFTUESpawner`, `Placeholder_Avatar_*` and
  keylight/rebound rigs named CHR/FAC/LOA/SKI/GAS/MEN. The `_dx11`/`_vulkan` forges add the compiled
  shader `SHD_UI_GhostRoom_Emissive`.
- The only geometry is one mesh, `ENV-TPL-GhostRoom_LOD0` (in `DataPC_Resources.forge`; a ±45 m
  emissive shell), drawn through LODSelector `ENV-TPL-GhostRoom` and entity `TPL-GhostRoom_001`
  in `Cell00119`.
- Its World, Season and cell IDs equal Wildlands' Ghost Room's (e.g. `Cell00120` 252563259930).
- **Inferred:** this is the scene behind GRB's main menu and character screens (the FX and light rig
  names). The previous entry's "13 KB stub" reading was the container size, not the world. The
  34 % stall is therefore unexplained. One candidate is the start world and the menu world being the
  same world.

### VERIFIED — what Bolivia is made of
`DataPC_GRN_WorldMap.forge` + `_patch_01`: 63,351 + 31,025 entries, 4,407,097 + 4,255,451
resources, 36.2 + 26.5 GB decompressed, **106 types, 0 decode errors, every walk complete**.
- **By bytes:** `PilotNavMeshResource` (navmesh) 17.5 GB, `CompiledMip` 9.2, `EntityGroup` 8.3,
  `Mesh` 6.3, `#2285005914` 3.7 (23,040, about one per cell; inferred baked GI, since GRB's twin
  carries `GIDynResource` instead), `TextureMap` 3.0, `BulkMesh` 2.4, `Entity` 2.0, `SplashFX` 1.9,
  `MeshShape` 1.8, `BulkActionPack` 1.6, `MaterialTemplate` 1.35 (counts summed over both forges,
  so patched assets count twice).
- **Absent from the two GRB world forges sampled** (Bootstrap, Windy): `BulkMesh`, the `Bulk*`
  animation packs, `ShadowRigidBody`, the `Cinematic*` and `AtomReplace*` families. `Mesh`,
  `TextureMap` and `CompiledMip` are absent too, but only because GRB keeps them in
  `DataPC_Resources` (2026-10-08).

### VERIFIED — textures port almost as-is
- **`CompiledMip` (pixel data) is byte-identical** in the three shared samples small enough to diff
  (262,174 to 1,048,606 B).
- `TextureMap`: one u32 moves (GRW has an extra u32 near offset 42; GRB adds one near the end of the
  header). `TextureMapSpec`: one GRW-only u32, plus an enum byte that reads 9 in GRW and 10 in GRB
  in three places.
- **A `TextureMap` converter, validated on the 1,378 shared textures:** **219 byte-identical**, 169
  more that differ only in `UserCategory`, 391 only in pixel data or `UserCategory`, 424 re-encoded
  by Ubisoft at a different size. The remainder differ in re-baked top-mip IDs, pixel data and flags. The rules:
  - Drop the GRW-only `Category` u32 after `MapType` (payload offset 45).
  - In the inline `CompiledTextureMap` object (type `0x13237FE9`; per ATK's GRB reader 12 × u32
    `PlatformVersion … Alignment`, then the pixel blob), GRB inserts a u32 = `4 + L` before the blob's
    `i32 L`. That is the same skip-size pattern as the mesh rules. Fields can follow the blob.
  - **Pixel formats 0–8 keep their number; 9 and up shift by one** (GRB inserted a format at 9).
    Seen: 9 → 10 in 709 same-size textures, 10 → 11, 11 → 12, 14 → 15, 19 → 20. The remap applies
    in the header (offset 25) and inside the `CompiledTextureMap`.
- **`TextureSet`: same format.** 305 of 717 shared sets are byte-identical. The rest differ in a
  reference's kind byte (`01 01 <id>` vs `01 02 <id>`). GRB itself uses both kinds (614 and 735 of
  its references, all to top-level entries), so it is a per-reference choice and sets cross over
  unchanged.
- **Ubisoft's own template remap, from 400 material pairs of shared meshes:** `SHD_Basic` →
  `SHD_BAS_DielectricMetallic_v2_TEMP` (273) or `SHD_BAS_Dielectric` (158); `SHD_Basic_Metallic*`
  and `SHD_Blend_*` → `SHD_BAS_DielectricMetallic_v2_TEMP`; `SHD_Nat_Veg_*` → `SHD_NAT_Veg_*`;
  `SHD_Weapon_*` → `SHD_W_Body_Main`; `VEH_Body*` → `TGT_VHC_Body`. **GRB's material for a shared
  prop points at the same TextureMap IDs as its Wildlands twin**: Ubisoft kept the textures and
  swapped the templates, and the GRB templates use the diffuse and normal maps (GRW specular maps
  drop out). Both target templates are top-level entries in `DataPC.forge`, and their compiled
  shaders are in `DataPC_vulkan`/`dx11`.

### VERIFIED — meshes convert mechanically (1,315 shared meshes)
- **Rules:**
  - Drop the GRW-only u32 at payload offset 13.
  - Renumber the vertex format and copy the vertex and index buffers.
  - `ClusteredMeshData` and `MeshData` each gain a u32 holding the byte size of the length-prefixed
    blobs that follow (`3008 = 2000 + 960 + 36 + 3 × 4`).
  - Tail: GRW `8 bools | 2 GRW-only bools | i32 DecalType | 3 bools | 2 × i32 | i32 UserCategory`
    (29 B); GRB `8 bools | i32 DecalType | 3 bools | 3 × i32 | u8 | i32 UserCategory` (32 B).
- **Result: 153 meshes convert byte-for-byte identical to GRB's file.** Every other difference
  falls inside vertex/index data, extents or `UserCategory`, all of which Ubisoft re-baked. About
  860 meshes have different vertex counts in GRB. No systematic difference is left.
- **Format map, where the layout is the same:** GRW 0 → GRB 0 (32 B), 2 → 4 (44), 6 → 10 (24),
  8 → 12 (20), 9 → 13 (24), and inferred 1 → 2 (40, Joint8). **Not GRW 7 → GRB 11:** both are
  28 B, but GRB 11 is `pos | normal | color | color | uv | uv` (no tangent; bytes 12–15 are not
  unit vectors), while GRW 7 is `pos | normal | tangent | color | uv | uv`.
- **Static vertex position = `xyz × w / 32767`, with `|w|` = QuantizationFactor.** The sign of `w`
  flips per vertex and xyz flips with it, so the sign is free to carry the bitangent handedness
  (inferred). `UnitSphere` stores `(−5604, 0, −15396, −2)` in GRW and `(5604, 0, 15396, 2)` in
  GRB: the same point. (`grw_mesh.py`'s skinned decode is unaffected.)
- **Draw-primitive descriptor (36 B):** `vec3 center | vec3 half | u32 stride | u8 1 + u24 index
  count | u32 start index`. `VertexOffsetPerDrawPrim` is in 4-byte units (vertex index × stride / 4).

### VERIFIED — materials are keyed by name
- ATK's GRB `Material` reader ends with `i32 n` × `{u32 nameHash, DynamicProperty}`, so parameters
  are looked up by name, not by position. GRB packs a mesh's `Material`s and `MaterialTemplate`
  inside the mesh's own container.
- About 150 GRW templates (entry level) against 124 in GRB. **27 share a name** (`SHD_Basic`,
  `SHD_Basic_Metallic`, `SHD_ProxyLOD`, the `VEH_*`, `CHR_*` and weapon-scope ones). GRB's compiled
  shaders are `CompiledMaterialTemplateContainer`s named like their template (123 of 124), in
  `DataPC_dx11/vulkan` and the per-world `_dx11/_vulkan` forges. GRW embeds compiled shaders in the
  template (1.35 GB).
- **Inferred:** Wildlands materials move by remapping about 150 templates onto GRB's (by name and
  category) and carrying the parameters across by name hash. Reusing GRW's compiled shaders is
  not plausible.

### VERIFIED — terrain is the same technology, one version apart
- `.tbf` header: `FBT\0 | u32 version | u32 | u32 | u32 | f32 | u32 nodes`. GRW `1, 16, 2048, 1024,
  3000.0, 87381`; GRB `2, 32768, 65536, 64, 1500.0, 349525`. GRW has one table of u64 offsets per
  node. GRB has 699,050 entries, exactly two tables of 349,525.
- **Every node payload in both games is `ED FE | u16 version | 01 | u32 length | zlib chunks`**, with
  version **14 in GRW and 16 in GRB**. A GRW node decompresses to roughly 120 KB in about six
  chunks, among them 33,808-byte and 8,452-byte ones.
- **Inferred:** 33,808 = a 130 × 130 u16 heightmap (128 + 2 border) + 8 bytes, which makes both
  games 64 m tiles at 0.5 m per sample. The trees differ by one level because GRB's map is twice
  as wide, so Bolivia's level L lands on GRB's level L + 1 with an index offset.
- The world-colour maps (`gr.wmap` raw BC1, `tgt.wmap` unknown codec) are unchanged from
  2026-10-08.
- **Node anatomy, from exact node spans** (node table offsets sorted; GRW 87,381 distinct offsets,
  median span 66,886 B; GRB 348,433, median 7,192 B):
  - **GRW v14:** frame, then a header zlib chunk (34,854–38,538 B out, starting `ff 7f`). Then **a
    20-byte table of five u32 chunk sizes**: the last four equal the next chunks' compressed
    lengths exactly (`19683, 3403, 1247, 8238` on node 0). Then zlib rasters of 33,808 / 8,452 /
    8,452 / 33,808 B, a length-prefixed run-length layer (`ff <count> <value>` runs of small values,
    inferred material indices), a 33,808 B layer that is mostly `ff`, and a trailing raw block.
  - **GRB v16:** frame and header chunk, then **no size table**: a length-prefixed run-length layer
    follows straight away. The second half of GRB's node table also holds values that are not file
    offsets. So v14 → v16 reorganized the node, it did not just renumber it. Not decoded further.

### Staged — Phase A: the Santa Muerte statue in GRB's menu scene (not yet run)
- **Subject:** `ENV-ARI-ALT-LAN-CIV-SantaMuerteBig-A_LOD0` (276140946872), a 30.6 m robed figure
  on a steel lattice tower, in GRW format 7. Converted to GRB format 10 by dropping each vertex's
  second UV set (stride 28 → 24; strides in the clustered header and descriptors, vertex offsets
  ×6/7). All four submeshes use GRB's `TPL_Ghostroom` material, so the statue renders with the
  menu room's own emissive shader. Decoded back as GRB format 10: 7,980 vertices, 0 non-unit
  normals or tangents, every index in range, and the bounding box equals the header's. A rendered
  silhouette shows the statue intact.
- **Files** (also in `D:\GRB_Backups\2026-10-10_bolivia-phaseA\`, next to a verified backup of the
  vanilla forge, SHA-256 `70ED54BE…F473`):
  - `1_-_ENV-ARI-ALT-LAN-CIV-SantaMuerteBig-A_LOD0.data` (153,909 B, `085BA095…`): the converted
    mesh plus byte-identical copies of `TPL_Ghostroom` and `SHD_UI_GhostRoom_Emissive`.
  - `Cell00119_DataBlock.data` (733 B, `0C330ADC…`): GRB's cell with the LODSelector's LOD0 and the
    entity's mesh reference retargeted to the statue, and the LOD0 distance raised from 20 to
    5000 m. Same sizes, same metadata block.

### Staged — Phase B: the same statue with its own Bolivia textures (not yet run)
- The statue Mesh keeps its own material IDs. Its four materials are clones of GRB's
  `BAS_GEN_MetalRustA`, Ubisoft's own conversion of the statue's first material
  (`BLE_ENV-GEN-MetalBareSteel-A_MetalRustBase-A`), on `SHD_BAS_DielectricMetallic_v2_TEMP`. In
  each clone the ClassID, the TextureSet reference and the diffuse/normal slots (payload 650 / 719)
  are pointed at the statue's textures. The decal material gets `Default Normal Texture` (id 9,
  identical in both games), and the bolts keep their null TextureSet.
- Package: the mesh container (mesh, 4 materials, the template, 4 TextureSets), 7 converted
  TextureMaps, the 10 top-mip `CompiledMip`s they reference (copied unchanged), and the same
  `Cell00119` as Phase A. 19 files, 13,593,191 B, in
  `D:\GRB_Backups\2026-10-10_bolivia-phaseA\phase_b\`.
- **Known compromises:** the bolts' and decals' alpha test is not carried over (the skeleton is
  opaque), and the blend material shows only its rust layer.

### Tool — `tools/grw2grb.py`
- The mesh and texture rules above, the container builder (32768/32768 header), the format-7
  UV drop, `transplant_material`, and a `selftest` that re-runs the comparison over both installs
  (memory-capped at 2 GB). Selftest result: Mesh 153 identical / 343 same length / 819 re-baked;
  TextureMap 219 / 735 / 424; 0 conversion errors. Its `mesh` and `texture` commands reproduce the
  Phase B files byte for byte.

### NOT verified / open
- Phase A in game: does GRB draw a converted Wildlands mesh, and does a mesh in a new Ghost Room
  forge entry resolve by ID? Phase B adds textures and materials on top. **Run the same day; see
  the next entry.**

---

## Entry — 2026-10-10 (third) — In game: the Ghost Room is not the menu scene, and a statue in Auroa crashed the load

**Trigger:** the staged Phase A/B tests. **Writes to the live install and five launches**, SylDesk,
with the maintainer repacking in ATK each time. Every forge was backed up first (SHA-256 verified),
and every repack was compared with its backup entry by entry before launch. Both forges touched
are vanilla again at the end (verified).

### VERIFIED — GRB accepts hand-built containers as new forge entries
- Each repack matched the staged files byte for byte. All untouched entries were identical, and
  every new entry was keyed by its first resource's ClassID: Ghost Room 18 new entries; MaungaNui
  patch 19 new + 1 overriding a base-forge cell.
- **GRB booted and loaded the world normally three times** with modified Ghost Room forges (A, A2,
  A3). The read curve matched vanilla (~570 MB / 1.9 GB at the menu, ~3.9 GB in the world). A
  missing prefetch record for a new entry did not matter.
- Windows' last-access times show `DataPC_GRN_GhostRoom.forge` and its `_dx11` forge read at boot,
  with the menu.

### VERIFIED — the menus are not built from the Ghost Room's cells
- The statue was placed at the room origin (A), 8 m behind the character placeholder (A2), and
  centred on it (A3). A3 also moved the five `GRN_Ghostroom_MEN_*` light entities 1000 m up.
  **Nothing changed** on the main menu, Identity, Customize or Loadout: no statue, and the
  character's lighting was identical to before. The menus' dark studio comes from somewhere else.
- `DBGhostRoom` (gameplay DB, `DataPC_patch_01`) is a table of UI slots pointing at the Ghost
  Room's `Placeholder_*` entities. `TGT_PhotomatonWorld` has no forge; "Photomaton" appears only
  in an item-icon texture name.

### VERIFIED — the Auroa test crashed while the save loaded
- **W1:** the Phase B statue replaced the tent at Sunken Clipper Bay bivouac (MaungaNui
  `Cell45147`, prop set `ENV-GLO-PROPSET_Bivouac-Props_B_004`). The tent's LODSelector LOD0 and
  the prop set's direct mesh reference point at the statue, with a 5000 m LOD0 reach. The cell went
  into `MaungaNui_Split_patch_01` (it has no patch copy in vanilla), with the original metadata
  block kept (4 of its 381 rows carry a dependency index).
- GRB reached the menu normally, then **crashed while loading the save** at that bivouac (crash
  handler files at 12:09:15, with reads at ~1.9 GB). `graphicstatedump.txt` holds no state.
- **Ruled out:** the vertex layout. The tent is also format 10 / 24 B / 4 draw prims / 4
  submeshes, and GRB's own tent confirms `VertexOffsetPerDrawPrim` = vertex index × 6 and a
  descriptor stride of 24, as written.
- **Candidates:**
  - (1) overriding a whole cell in a patch forge without updating the patch's MultiForge
    bookkeeping;
  - (2) the statue's IDs present in two forges at once (the Ghost Room still held A3);
  - (3) content: materials (one null TextureSet), textures, or the 5000 m reach.
- **Next:** control **W2a** puts Ubisoft's untouched `Cell45147` bytes into the patch forge, with
  no statue and the Ghost Room restored. A crash there means (1).
- Entity, EntityGroup, LODSelector, collision and light layouts. The Ghost Room twins differ by
  inserted and removed fields, mixed with content changes. Not yet separated.
- Terrain node v14 → v16 contents, GI, navmesh, `BulkMesh`, and GRB's 34 % stall when booting a
  non-Auroa world.

## Entry — 2026-10-10 (fourth) — A Wildlands statue renders in Breakpoint's world: a cell override needs its own prefetch record

**Trigger:** the W2a control from the previous entry. **Writes to the live install and three
launches** (W2a, W2b, W3), SylDesk, with the maintainer repacking `MaungaNui_Split_patch_01` in ATK
1.3.1 each time. The vanilla patch forge stays backed up (SHA-256 `20BA95E3…8638`), and every
repack was compared with it entry by entry before launch. At the time of writing the install holds
**W3**, and the Ghost Room forge is vanilla.

### VERIFIED — the packaging crashed W1, not the statue
- **W2a** = Ubisoft's untouched `Cell45147_DataBlock` bytes as a new patch entry, with no statue
  and the Ghost Room restored. **It crashed the same way as W1** (menu fine, then the save load
  died at ~1.9 GB read). With zero content changes, candidate (1) family wins: the override's
  packaging.
- **What Ubisoft ships with a cell override:** nothing but the cell. 571 cell numbers appear in
  the vanilla patch only as their `GridCellDataBlock`. The patch has no
  `MultiForgeOriginalTargetInjectionInfo`, although the base has exactly one per cell (23,990 of
  each).
- **The difference is the prefetch table:** all 607 of Ubisoft's cell overrides have a record in
  the *patch's* own `PrefetchingFileInfos` (145), and each one is byte-identical to the base
  record. The only patch entries without a record are the sidecars 16 and 145. ATK 1.3.1 repacks
  the stale 145 it unpacked, so our cell had none. (Its base record is 5,099 B.)
- **W2b** = W2a plus `Cell45147`'s base record added to the patch 145 (and nothing else).
  **It loaded and played:** 5.2 GB streamed, all menus and the bivouac fine. So **a world-cell
  override in a patch forge needs its own 145 record in that forge.** This corrects the previous
  entry's "a missing prefetch record for a new entry did not matter": the Ghost Room's new entries
  were simply never loaded.

### VERIFIED — W3: GRW geometry and textures render in a GRB world cell
- **Contents:** W1's cell edit (tent LODSelector LOD0 and the prop set's direct mesh reference →
  statue, LOD0 reach 5000 m), plus the statue mesh, 7 TextureMaps and 10 CompiledMips as new
  entries. The 145 table got 19 new records: the cell (its base record with the tent mesh ID at
  offset 1557 swapped for the statue's), the statue mesh (template + its 7 textures, vanilla Mesh
  pattern), and empty records for every TextureMap and mip (as vanilla's are).
- **Container cleanup** before W3: the Phase B statue container carried an inline copy of GRB's
  global template `SHD_BAS_DielectricMetallic_v2_TEMP` under its global ID (dropped; vanilla
  meshes list the template in their 145 record instead). `ENV-GEN-MetalBareSteel-A_Set` pointed at
  three GRW-only textures (dropped; the blend material now uses `ENV-GEN-MetalRustBase-A_Set`).
  The MetalRust set's specular slot pointed at a GRW-only texture (nulled). A scan of every
  ClassID in the 19 entries against GRB's index found only the intended `Cell45147` collision.
- **Result:** no crash (~4.5 GB streamed). The maintainer saw the statue on the **bivouac menu's
  background, where the tent stood**: beige canvas-textured beams in an X pattern, i.e. Wildlands
  `FabricCanvasDirt` diffuse + normal maps on Wildlands geometry, drawn by a GRB shader template.
  This is the first Wildlands asset seen rendering inside Breakpoint.

### VERIFIED — prefetch (145) format, now writable
- **Block check = Adler-32 seeded 0 over the compressed bytes** (ATK's `lzo_adler32`). It holds on
  all 740 blocks of `MaungaNui_Split`, its patch, `DataPC_patch_01` and `DataPC_GRN_GhostRoom`.
  Vanilla frames end on the last block's last byte: **there is no closing `u8 0`**, contrary to
  the 2026-10-07 note. No vanilla block is stored raw, and blocks hold ≤ 32,768 decompressed bytes.
- ATK 1.3.1's own 145 writer differs from Ubisoft's: one LZO1X-999 block holding the whole table,
  the table length where Ubisoft writes 0x8000, and no closing byte.
- **Record patterns:** a GRB Mesh lists its MaterialTemplates (tail `01 00 00`) and TextureMaps
  (`02 00 00`). TextureMaps and CompiledMips have empty 4-byte records. A cell record lists its
  direct dependencies: `Cell45147` names the tent mesh, not the tent's textures. **GRW uses the
  identical record format.** The GRW statue record = 2 templates + 9 textures, same tails, so
  Bolivia's own records can be ported with a re-ID.
- About a third of records (509 of 1,402 in the MaungaNui patch, cells among them) start with a
  non-zero u16 and use a grouped layout that is not decoded yet. Copying them verbatim works (W2b).
- New tool [`../tools/prefetch_write.py`](../tools/prefetch_write.py): adds records (donor copies
  or hand-built) without touching existing ones, and wraps the table like Ubisoft does (32 KB
  LZO1X blocks from its own literal + M3-match encoder, round-tripped through `prefetch_inspect`).

### VERIFIED — what ATK 1.3.1 writes into a forge index (decompiled `ForgeEntry` / `FileSet`)
- The 192-byte info record: `LengthOnDisk | UMACHash u64 | EngineVersion | Extension |
  RevisionNumberData | RevisionNumberAttributes | next | prev | Parent | TimeStamp | Name[128] |
  SCCStatusData | MetaFileKey u64 | SCCStatusAttributes | IsHidden`.
- ATK rebuilds **every** entry on repack: `IsHidden = 1`, both SCC fields `2`, `UMACHash` = CRC64 of
  the file *name*, `TimeStamp` = now, one fileset. The last entry's `next` = entry count instead
  of −1: `WriteToFile27` tests `if (i == Entries.Length)`, which can never be true. Ubisoft's
  forges carry `4 / 4 / 0`, a second empty fileset reserving the next index range, and −1 on the
  last entry.
- W2b and W3 ran with all of that, so none of it blocks a world patch forge.

### INFERRED
- `LODSelector 1640144874229` has per-cell copies in 148 world containers. Our edited copy
  displayed in W3, but if the engine keys objects by ClassID, an edit under a shared ClassID could
  be shadowed by a neighbour's copy elsewhere. Giving edited objects a fresh ClassID (built as
  W4, not needed here, shelved) is the robust rule for the port.
- W3 changed two things at once: the prefetch records and the container cleanup. W2b shows the
  records alone stop the crash for unchanged content. Whether the cleanup was also needed is
  untested.

### NOT verified / open
- How much of the statue renders: so far it has been seen only from the menu camera, and not yet
  in the open world. Its bone decals and metal parts are unchecked. The tent's collision shapes are
  still in place.
- The grouped 145 record layout. The meaning of the 3-byte tails beyond 01 (template) and
  02 (texture).
- **For the port:** every entry shipped into a GRB patch forge needs a 145 record there. GRW's
  records convert with the re-ID, and `prefetch_write.py` builds the table.

## Entry — 2026-10-10 (fifth) — A whole Bolivia cell into a GRB cell: GRB cells carry no inline meshes

**Trigger:** one statue proves the assets, not Bolivia, so the next unit is a whole GRW world cell.
**Writes to the live install, one launch so far (W5)**. Backups as before. A W5b rebuild is
staged at the time of writing.

### VERIFIED — the cell and its conversion (offline)
- **Cell choice:** GRW's own 145 tables list each cell's direct mesh dependencies, so cells
  holding the Santa Muerte statue can be found without decompressing anything. 6 cells name it,
  and **`Cell02757_DataBlock`** (`DataPC_GRN_WorldMap_patch_01`) is the smallest: a roadside with
  the statue, wooden electric poles, stone-wall crash barriers and an "Uma Marca / Libertad"
  direction sign.
- **Entity layer:** `grw_entities.py convert --drop-grw-only` (Agent 848 support's tool) converts
  all of it once PropsPropertiesComponent is mapped: 20 Entities, 4 EntityGroups (3 of them
  AutoGroups), 20 LODSelectors and the GridCell. The imposter (PropsImposterProperties) is dropped:
  GRW writes uninitialized memory into bytes 512–3072 of it.
- **Meshes:** all 43 (21 external entries + 22 cell-local) go through `grw2grb.convert_mesh`, with
  0 failures. 42 are direct and 1 uses `drop_uv1` (the statue's format 7).
- **GRW's GridCell** activates `Objects[:NumberOfObjectsToActivate]`: 9 of 13 here (the 4 groups +
  5 barriers). The destructible walls' debris pieces are not activated; their destructible spawns
  them.
- **Transplant (W5):** the activated objects were converted and stripped of physics
  (RigidBody, Inert, MergedPhysics, GameplayDestructible). `ResetData` was nulled wherever a
  component was removed, because its DescBuffer still names the removed component IDs; null is a
  form GRB itself uses. One horizontal shift kept the cell's layout beside the bivouac, with each
  top-level object snapped to bivouac ground. The objects were then added to `Cell45147` and
  inserted into its GridCell at the activation boundary (114 of 124 → 123 of 133). New entries:
  meshes, textures, mips. Materials are the W3-style clone of `BAS_GEN_MetalRustA`, with
  diffuse/normal picked from the GRW TextureSet by texture name. 7 IDs that collide with GRB were
  re-ID'd (the electric-pole textures and a template normal map that GRB reuses for different
  objects).
- **Checks before launch:** no reference resolves to an unshipped GRW object (prefix-free scan), no
  shipped ID collides, every container round-trips, and the entity payloads decode and re-encode
  identically.

### VERIFIED — prefetch records are trees
- Layout: `u16 nHeads | nHeads × 11-byte head | u16 k | k items`. An item is `u64 ID + 3-byte
  tail {u8 kind, u8 has_children, u8}`, and when `has_children == 1` it is followed by `u16 m` and m
  child items, recursively. Plain records are simply nHeads = 0.
- It parses 66,336 / 67,336 MaungaNui base records, 1,140 / 1,421 of its patch, 30,945 / 31,023 of
  GRW's `WorldMap_patch_01`, and every record in `DataPC_patch_01` / `Resources_patch_01`. The
  failures have a tail middle byte of 2 (a second child kind, open).
- Tail kinds seen in cell records: Mesh / MeshShape / MultiForge injection info `01`, TextureMap
  `02` (sometimes `01`), LODSelector / Skeleton `04`. A cell's own
  `MultiForgeOriginalTargetInjectionInfo` (a derived ID) is its first item.

### VERIFIED — W5 hung GRB, and GRB cells never hold a Mesh inline
- **W5 result:** the menu was normal. Loading the save stopped at ~1.81 GB read with **zero CPU from
  then on, not responding, and no crash files**, i.e. a hang (every thread waiting), not a crash.
- **The structural difference:** a whole-map census (every 40th cell) found **0 of 321 GRB
  MaungaNui cells holding a Mesh**, against 257 of 600 GRW cells (162 also hold TextureMaps). GRB
  moved every mesh out of the cells into its own entry. W5 had put 9 cell-local meshes inline.
- Container metadata dependency lists are not it: only 4 rows in 401 GRB cells carry one (all in
  `Cell45147`, all pointing at its own GridCell), so new rows with `k = 0` are normal.
- **W5b** (staged): every cell-local mesh becomes its own entry, carrying its Materials and
  TextureSets the way GRW's external mesh containers do. Each is listed in the host cell's 145
  record and gets a Mesh record. The host gains only LODSelector 8, Entity 5 and EntityGroup 4.

### INFERRED
- The hang is the mesh streamer waiting for IDs that exist only inside a cell container, never as
  forge entries. W5b tests that.
- **Rule for the port:** converted cells may carry Entities, EntityGroups, LODSelectors, lights and
  the GRB-native cell data. Meshes and textures always ship as entries.

### VERIFIED — W5b and W6: groups crash, Entities render (magenta)
- **W5b** (meshes promoted): **no hang, but a crash** on the cell load at ~1.92 GB
  (`graphicstatedump.txt` written). Promoting the meshes fixed the hang.
- **W6** = W5b without the 4 converted EntityGroups (just the 5 crash-barrier Entities, their 3
  LODSelectors, 9 mesh entries, 4 textures, 8 mips). **It loads and plays.** The maintainer
  found the **Bolivia stone walls standing beside the bivouac with the right geometry**:
  wall bodies and the crumbled stones along the top. So the crash is in the **converted
  EntityGroups**: the sign group and AutoGroups 10890/10891/11147. No EntityGroup twin validates the
  GRB encoding yet (handed to Agent 848 support).
- **The walls render magenta**, the engine's missing-texture colour. Every W6 wall material had a
  **null TextureSet** (12 of 12), while **158 of 158 GRB materials** sampled on
  `SHD_BAS_DielectricMetallic_v2_TEMP` reference one. GRW's blend (`BLE_`) materials reference
  their textures directly, with no set. Pixel formats are normal (10, one 2).
- **W6b** (staged): each material without a set gets a synthesized one. It uses the W3 statue's
  `FabricCanvasDirt_Set` layout (which rendered), with diffuse and normal in slots 1–2, the rest
  null, ClassID = material ID | 1<<45, carried in the mesh container.

- **W6b result: the walls render fully textured.** Bolivian dry-stone walls with their Wildlands
  diffuse and normal maps, standing in Auroa's jungle (screenshot by the maintainer). This is the
  first complete Bolivia object path verified end to end in game: a GRW cell's Entities and
  LODSelectors converted, its meshes, textures and mips converted to entries, materials on GRB's
  template with a TextureSet, re-ID, transplant into a GRB cell, GridCell registration, prefetch
  records, ATK repack.

### VERIFIED — W7: the whole cell loads (EntityGroup crash fixed)
- Agent 848 support found the group crash: GRB's `SoundAmbienceStamperComponent` is 57 bytes
  (`comp(3) | SmallArray<inline {Handle Ambience | 16 B}>`), and the converter wrote GRW's 25.
  Verified on all 172 GRB instances. Only the 3 AutoGroups carry it, which matches the bisect.
  2,289 GRB EntityGroups decode and re-encode byte-identically.
- **W7** (all 9 activated objects, groups regenerated with the fix) **loads and plays** (10+ min,
  10.9 GB streamed). The maintainer saw the **"Libertad" direction sign standing in Breakpoint**,
  floating because every object was snapped to the bivouac's height.
- **The statue and poles were not visible:** their AutoGroups landed ~860 m in the air. AutoGroups
  keep their own origin at z = 0 while their children sit at world height (~860 m in Bolivia), and
  the snap used the group origin. Fixed for W8: groups move rigidly, with the height shift taken from
  their content (children) only.
- **A real ID gap:** the build's collision check covered only GRB **entry** IDs. The full GRB
  ClassID census (entries + inner objects, 1,053,400 IDs; GRW agent work) shows W7 shipped the
  electric pole's Material `68310988285` and TextureSet `68310988260` under IDs Ubisoft uses
  inside `DataPC_Resources`. W8 re-IDs every shipped ClassID found in the census outside the forges
  our tests wrote (9 in this cell).

### VERIFIED (by W6 → W6b)
- A material on this template needs a TextureSet: without one the mesh renders magenta, and with a
  synthesized one it renders correctly. The direct slot references at 650 / 719 alone are not
  enough.

## Entry — 2026-10-10 (sixth) — A 3×3 Bolivia block assembles offline; GRW's terrain-blend rocks carry per-instance materials

### What I did
- Promoted the W-builder to `tools/grw_cell.py` and pointed it at nine GRW cells at once: the 3×3
  block around Cell02757 (cells 2628–2630, 2756–2758, 2884–2886; the GRW grid is 128 m cells, 128 per
  row). The block was placed 350 m east of the bivouac, the evenest dry site within 350 m on GRB's own
  terrain (`--ground-tbf`).
- The first dry run refused to write: 22 dangling references. The tool now names each one, with the
  resource that holds it and what it points at.

### VERIFIED (offline, by reading both installs)
- **20 of the 22 were per-instance material overrides.** GRW rocks re-skinned to blend into the
  terrain (`ENV-ARS-ROC-*_TER-BRO#` Entities) carry a `MaterialOverrider` component. Its
  `OverrideDefinition` pairs map the mesh's material (for example `BLE_ENV-GLO-ROC-Small-A`) to a
  blend material (`BLE_ENV-ARS-ROC-Small-A-TER-BRO#`, shader `SHD_Nat_Rock_Z_TerrainAlbedoBlend`).
  The same IDs appear again in the Visual's `MeshInstanceMaterialInfo.InstanceMaterial`. The blend
  materials are stored inside the GRW cell, not in the mesh entries.
- **Pointer kinds differ inside `MeshInstanceMaterialInfo`.** `MeshMaterial` is a handle
  (`u8 0 | u64 id`), while `InstanceMaterial` is a ref (`u8 1 | u8 0 | u64 id`).
- **TextureSet slots have two forms.** The same GRW set (`ENV-GLO-SPE-Rock-RoughD_Set`) writes its
  slots as `01 02 <id>` in a cell copy and as `01 01 <id>` in the mesh-entry copy. The converter only
  nulled `01 02` slots, so two unshipped textures leaked through in the mesh-entry copy.
- GRB cells do carry per-instance materials too. In 7 cells around Cell45147 there are 102 inline
  Materials and one `InstanceMaterial` that differs from its mesh material and is cell-local. Most
  GRB Entities there still fail to decode under the current layouts (82), so this survey is thin.

### What changed in the tool
- Overrides that point at unshipped GRW materials are dropped. An `OverrideDefinition` whose
  `NewMaterial` isn't shipped is removed, and so is a `MaterialOverrider` left with none (nulling
  `ResetData`). `InstanceMaterial` falls back to the mesh material. In the block that was 24
  overrides, 12 components and 35 instance materials.
- Both slot forms are nulled when their texture isn't shipped.
- Diffuse and normal maps are picked from the material's TextureSet first. The material's own
  texture refs are terrain-blend and detail inputs, used only where the set has no map of that kind.
- Result: **dangling 0, re-ID 8**. The block brings 64 objects, 20 LODSelectors, 70 mesh entries,
  32 textures and 60 mips (162 new entries, 145 +163 records). Every written container decodes, every
  new entry has a 145 record, the 145 blocks check, and every object's first piece is within 3 m of
  GRB ground (108–161 m across the block). Cell02757 alone still assembles (0 dangling).

### INFERRED
- Dropping the overrides should render those rocks with their plain mesh material instead of the
  terrain-blended look. Under the clone material path both would look like ordinary rock anyway.
  Not seen in game.
- `01 01` versus `01 02` in a TextureSet slot is probably a ref sub-type (load or ownership mode), and
  the converter keeps whichever one GRW wrote. Untested in GRB.

### Still open
- The in-game test of W8 (single cell on Auroa ground) and then this block (backed up as `block9` next
  to the W-builds). The block is a superset, so test W8 first. If W8 loads, the block is the next
  repack.
- GRW `wires` (power lines, `grw:0xf36a2fb9`) have no layout and are skipped.
- Collision (MeshShape Havok 2016.1 → 2018.2), learned materials, terrain.

## Entry — 2026-10-10 (seventh) — MeshShape collision converts: same tree codec, new wrapper; GRB kept GRW's collision materials

### What I did
- Pulled the Havok blob out of the Ghost Room twin `TPL_Ground_64m` in both games and wrote a tagfile
  reader. Then measured random `_RT` MeshShapes, 60 and then 300 per game.
- Promoted the reader to [`tools/havok_tag.py`](../tools/havok_tag.py), with a converter, and wired it
  into `grw_cell.py --collision`. The format write-up is in
  [`reference/havok-meshshape.md`](../reference/havok-meshshape.md).

### VERIFIED (offline)
- **Both games store the same object graph.** That is an `hknpExternMeshShapeData` root, a
  `hkcdStaticTree` of `Codec3Axis6` nodes and an `hkcdSimdTree` of 2 nodes, at the same DATA
  offsets. The SIMD tree is an empty sentinel in every sample of both games.
- **The packaging differs.** GRW (SDK 2016.1) carries its own types. GRB (SDK 2018.2) points at a
  type compendium (`TCRF` `1bb87a285a374916`, the same on every sample) that I couldn't find on disk.
  The layout changes are small:
  - the SIMD-tree array moves from root+88 to root+80;
  - GRB adds a byte at root+96 (always 1);
  - SIMD nodes grow from 112 to 128 bytes, with the extra 16 always 0;
  - the patch offsets follow.
- **The tree codec is the same.** One decoding rule puts every leaf box around its triangle in 300 of
  300 GRW and 299 of 299 GRB samples:
  - bounds: `min = parent.min + h²·extent/226`, `max = parent.max − l²·extent/226`;
  - the right child sits at this + 2 × (leaves in the left subtree).
- **The GRB wrapper is exact.** `havok_tag.grb_blob()` re-wraps GRB's own trees byte-identically in
  299 of 300 samples. The 300th is a shape with no tree at all, which the converter refuses.
- **GRB has GRW's GRN collision-material library under the same IDs.** This comes from the census:
  `GRN_Rock` and `Physics_GRN_Rock` sit in 2,069 entries, `GRN_Wood_Weak` in 4,121,
  `GRN_Metal_Fence` in 2,867, `GRN_Concrete` (`0x11f1a6a5ff`) in 10,020, and so on. GRB embeds copies
  next to the shapes that use them. That replaces the earlier note that `GRN_Rock` is "unknown in
  GRB", which came from Cell45147 alone. `0x1523930094` lives in a global `DBContainerEntry` and is
  referenced, not embedded, from both games' `_RT` entries.
- **How `_RT` entries are stored and listed.** A GRB `_RT` entry is `[MeshShape (+ CollisionMaterial +
  PhysicsCollisionMaterial)]` with an empty 145 record (`00000000`). A GRB cell's 145 record lists
  every `_RT` entry its bodies use, with tail `01 00 00` (16 of 16 in Cell45147, 9 of 9 in
  Cell45146).
- **`grw_cell.py --collision` builds pass every offline check.**
  - Cell02757: 15 InertComponents kept (static prop collision), 6 inline shapes, 4 MeshShape entries,
    3 materials as GRB's own copies, 1 global, 0 re-pointed.
  - 3×3 block: 71 InertComponents kept, 15 inline shapes, 15 MeshShape entries (35,166 triangles, 0
    outside their leaves), 4 GRB copies, 0 re-pointed.
  - Both builds have 0 dangling references, every container decodes, every new entry has a 145
    record, and every MeshShape re-encodes under GRB's layout.
- Fixed a shadowed variable in `strip()` that removed Inert components from child Entities.

### INFERRED
- GRB's root+96 byte is probably `hkcdSimdTree::m_isCompact`.
- Since the codec and the item graph match, GRB's Havok should accept GRW's tree in the 2018.2
  wrapper. Untested in game.
- The InertComponent conversion rules are inferred in `grw_entities.py`, so the collision builds can
  fail in game where the plain ones load.

### Builds ready (backed up, hash-verified, in `…\2026-10-10_bolivia-world\`)
- `w8`: Cell02757 on Auroa ground, no collision (still staged in the unpack folder).
- `w9c`: Cell02757 with collision.
- `block9`: the 3×3 block, no collision.
- `block9c`: the 3×3 block with collision.

Suggested order: w8 → w9c → block9 → block9c. A crash at a collision build then points at physics,
not placement.

## Entry — 2026-10-10 (eighth) — Bolivia's ground under the block: a reversible `.tbf` height patch

### What I did
- Wrote [`tools/tbf_patch.py`](../tools/tbf_patch.py) (build / check / apply / revert). It lays GRW's
  terrain under a transplanted block, moved by the same `(dx, dy, dz)` as the props, feathered into
  Auroa over a smoothstep band. It builds on `tbf_read.py`'s byte-exact height codec and the v16 node
  layout in [`notes-terrain-tbf.md`](notes-terrain-tbf.md).
- Added `grw_cell.py --shift dx,dy,dz`, a rigid move for everything instead of anchoring and seating.
- Block: GRW rect x 512…896, y −5632…−5248 (Cells 2628–2886). Shift (−5005.068, 11668.535,
  −734.5) puts its centre 350 m east of the bivouac. That dz minimises the seam: Auroa minus Bolivia
  along the block border averages −734.5 m, with a 19.5 m standard deviation. Feather 64 m.

### VERIFIED (offline)
- **The block's own relief.** Its GRW ground spans 813–926 m (112 m range). On GRB's unpatched
  ground, the same props miss by 8.2 m (median) and up to 41 m.
- **The patch.** 131 nodes are rewritten: levels 0–9, with 1/1/1/2/4/4/4/9/25/80 per level. The
  largest height change is 53.4 m. Only each node's height chunk and its min/max entry change. The
  min/max table is identical in all three GRB files for every touched node, so all three get the new
  entry. Every rewritten node strictly re-parses, and its heights round-trip.
- **Props on the patched ground.** 76 prop pieces in the core sit at the same height above the
  patched ground as above GRW's own ground (median difference 0.000 m, max 0.010 m).
- **The seam.** The largest 1 m step at the feather's outer edge is 1.21 m. Beyond it, the ground
  equals vanilla exactly.
- **apply / revert rehearsal on copies of the three files.**
  - Apply leaves all three files patched; 132 of 132 node copies read back byte-identical, and every
    file's min/max entries are updated.
  - 300 sampled untouched nodes are identical.
  - Revert restores all three files to a full-SHA match with the vanilla backup.
- The vanilla `PCtgt_terrainlin0/1/2.tbf` are backed up in
  `…\2026-10-10_bolivia-world\tbf_vanilla\` with `SHA256SUMS.txt`, matching the install.
- GRB nodes are packed with no alignment (about 25 % of offsets are divisible by 4), so appended
  nodes need none.

### INFERRED / UNKNOWN
- The height chunk is re-zlibbed at Python's default level, not the game's. Any valid stream should
  decode, but this is untested in game.
- Unknown: whether GRB derives terrain collision from these heights at run time. If it bakes them
  elsewhere, the player would walk on the old surface. Also unknown: whether navmesh, GI or cell data
  assume the old ground. The trailer floats (meaning unknown) are kept as they were.

### Builds ready
- `block9t`: the 3×3 block with collision, placed with `--shift`.
- `terrain_block9`: the matching `.tbf` patch.

These go together: block9t without the terrain patch would float or sink by up to 41 m. Suggested
order after w8 / w9c / block9c: apply `terrain_block9` (with the maintainer's OK; `revert` undoes it
byte-exactly), then stage `block9t`.

## Entry — 2026-10-10 (ninth) — Sound, navmesh and GI: what ports, what doesn't (offline survey)

### VERIFIED (offline)
- **Sound ambiences resolve in GRB by ID.** The 3×3 block's 64 transplanted objects carry 21
  `SoundAmbienceStamperComponent`s (GRB layout from Agent 848 support) and one
  `SoundPointsComponent`. The stampers reference only **2 distinct ambience IDs** (`0x3e5d4e0e04`,
  `0x42e0a508af`). Both exist in GRB under the same IDs, in its global `Game Bootstrap Settings` entry
  (census). So the transplanted ambience stamps point at live GRB objects. Whether they sound like
  Bolivia (wind, altiplano) or like whatever GRB repurposed the IDs for can only be heard in game.
- **The navmesh lives inside each cell, in both games.** It is one `PilotNavMeshResource`
  (CRC32-named) per cell DataBlock: GRW `PilotResources_02757` (702,540 B), GRB
  `PilotResources_45147` (1,296,094 B). Our transplants never bring it, because it is a cell
  resource, not an activated object. The host keeps Auroa's navmesh, so AI in the block paths on
  Auroa's original layout.
  - Both payloads share a header shape: `u8 1 | u32 a | u32 b | u32 cell number | u32 c | …`. GRW
    has a = 2, b = 295, cell 2757, c = 4; GRB has a = 6, b = 336, cell 45147, c = 1.
  - Both hold world-space `f32` coordinates (GRB's payload has 120 values in its own cell's x range).
- **GI does not carry over.** GRW cells carry `GIProbes_<cell>` (type `#2285005914`, 131,320 B in
  Cell02757). GRB's cells carry no resource of that type (none in Cell45147 or Cell45146); GRB's GI is
  `GIDynResource` elsewhere (census, entry "(second)").

### INFERRED
- **Navmesh.** The `a` field (2 vs 6) is probably a Pilot format version. Porting navmesh means
  decoding the Pilot format and transforming its coordinates by the block's shift: a
  reverse-engineering project of its own. Without it, AI won't use Bolivia's paths, but nothing
  should crash, since the host's own navmesh is untouched.
- **GI.** GRW's probe format has no GRB counterpart and GRB's GI is baked by Ubisoft's tools. The
  block should be lit by Auroa's GI for that spot. Expect plausible but not Bolivian lighting, and
  possibly light leaks inside GRW interiors.

### Where the port stands, layer by layer
| Layer | State |
| --- | --- |
| Meshes, textures, materials | in game (W3, W6b) |
| Whole cell (entities, groups, LODs) | in game (W7: loads; objects visible) |
| Placement on ground | offline (W8, block9) |
| Collision | offline (`havok_tag`, w9c / block9c) |
| Terrain heights | offline (`tbf_patch`, terrain_block9 + block9t; apply needs the maintainer's OK) |
| Sound ambiences | offline, by reference |
| Navmesh | not ported (format decode needed) |
| GI | not portable as such |
| Terrain surface (colour, materials) | not attempted; route A/B in `notes-terrain-tbf.md` |

---

## Entry — 2026-10-13 — Crowdfund registry: a quiet board, Pastaslov goes public, and a prediction that failed

### What I did
The maintainer asked for the crowdfund registry to be brought up to date while they were away. I
read the board and `#announcements` through the bridge, ran the panel's `tools/refresh.py`, searched
the release forums and chat for anything that had closed since 09-22, and updated the panel
(`dataterminals/t1-crowdfunds`: `data/crowdfunds.json`, `README.md`, a one-character `index.html`
fix) and this repo (`reference/crowdfund-history.md` §4, §5 and §7, `meta/crowdfund-asks.md`, lane 3
of `meta/next-session.md`) in the same session, per the rule that a panel-only edit is a fork.

### VERIFIED (new)
- **The board is unchanged.** A `limit=25` read of `#crowdfund-projects` returned eight posts, the
  same eight as on 2026-09-22, floor still CYBERSAMI `1493032233727033454`. No crowdfund was announced
  in the interval. `#announcements` carried only Ubisoft's anniversary-update repack notice
  (`1554518453208088597`, 09-29) and a staff position on AI-built modding tools
  (`1558543315136286856`, 10-10).
- **Board read 2026-10-13T22:57Z, exact reactor lists:** JSOC 284, Spiritus Invictus 276, Dealer's
  Choice 252, Flash Point 247, CYBERSAMI 245, Heavy Metal 226, WMD 221, The Great Pasta Heist 150
  (raw 👍 minus T1 Carl, no list truncated). **922 distinct, 1,901 sign-ups, 59.3 % on exactly one
  post, 23 on all eight** (09-22, same posts: 782, 1,534, 61.5 %, 10).
- **#51 Pastaslov → public, at strong confidence.** Modder K posted it to `#mod-releases` on
  2026-10-02 as two Nexus mods, *Pastaslov - Gear* (mod 2167, `1555619602338287676`) and *Pastaslov -
  Weaponry* (mod 2169, `1555619458066812948`), which between them cover all four advertised items.
  Members still call some of its gear exclusive (`1557215949210517617`). Destination is now **50 of
  61**: 34 public / 14 supporters / 2 private; System 2 is 17 / 12. Evidence grade 39 vote / 10 strong
  / 1 moderate.
- **#56 Flash Point's release vote was run on 2026-10-11** — a moderator: *"I held the vote for
  Flash point"* (`1558723499101659177`). The result is in a confirmed channel this account cannot
  read. The post was still up two days later.
- **Pastaslov's post came down before its release landed.** It was gone by 09-22; the public release
  is 10-02. So the release is not what takes a post off the board (ask A7, narrowed).
- **Panel bug: a NUL byte in `index.html`.** The dashed-pill marker's CSS escape `\0b0` (U+00B0)
  had lost its backslash, leaving a literal NUL plus `b0`. The live page rendered `"�b0"` (U+FFFD)
  after every dashed pill; checked with `getComputedStyle` on the live site before fixing. The NUL
  had also made git treat the file as binary, so its blob carries raw CRLF. The fix was staged with
  `core.autocrlf=false` to keep the diff to one line.

### INFERRED (revised)
- **The 09-22 age-mix prediction failed at three weeks.** It said one-and-done would read *higher*
  once the young posts aged. On the same board it reads lower (61.5 % → 59.3 %). Only the youngest
  posts' fresh share rose (The Great Pasta Heist 18 → 27 %, JSOC 19 → 21 %). Every older post fell
  two to four points. Revised reading: on a fixed board, a young post gains fresh backers, but every
  post's fresh share erodes as its backers join other live posts. Over these three weeks the erosion
  won. The original inference is kept in §5, marked as tested.

### Questions answered / opened
- ✅ #51's destination.
- ✅ A7 narrowed: not the release; the vote closing or a periodic tidy remain.
- 🆕 Flash Point's tally joins #51, #53 and #54 as an A9-shape ask, four lines.
- **Running `refresh.py` on SylDesk:** pass `--port 38788` and set `BRIDGE_TOKEN` from the sidecar's
  `%APPDATA%\vesktop-claude-bridge\token`. The script's Python sees a different `%APPDATA%` (stale
  port 8788 and a token the sidecar rejects with 401).

---

## Entry — 2026-10-13 (second) — A runtime lane opens: photo mode, the build string, and what the files say

### What I did
The maintainer asked whether GRB could get a full photo mode: noclip camera, a movable and animatable
character, frame-by-frame control. We brainstormed it and settled on a first target: **"unchain"
vanilla photo mode** (remove its range limit and collision), first as a Cheat Engine table, built
to public-release standards from the start. This is the KB's first **runtime** work. Everything
before it was on the data side. New page:
[`docs/15-runtime-and-photo-mode.md`](../docs/15-runtime-and-photo-mode.md). This session was
offline prep only. GRB was not launched. I checked that no GRB or ATK process was running before
and after every forge read.

### VERIFIED (new)
- **Build string, both exes.** A memory-mapped search found
  `ChangeList:7793716;Version:E450_1.24;User:silex-buildfarm;Branch://tgt-streams/Y2E4.5.0` in
  `GRB.exe` at file offset `0x50a8f90` and in `GRB_vulkan.exe` at `0x50c6ba0`.
  - The ChangeList is the same as on 2026-10-04, although Steam rewrote both exes on 2026-10-08
    (timestamp 05:35). That rewrite did not change the code build.
  - A second, template copy (`ChangeList:…Branch:…Project Name:…Version:`) sits next to the
    `Screenshot` and `Bookmark.abk` strings.
- **The exe has almost no readable photo-mode names.** A case-insensitive search for `photo`,
  `freecam`, `debugcam` and `spectat` found only these:
  - `StateFlowPhotoMode`
  - `%s/photobooth_%s.{bmp,jpg,png}`
  - `ACTIVITY_SPECTATE`

  Class names are hashed, so the camera code has to be traced at runtime.
- **The photo-mode UI is data in `DataPC_extra`** (forge index read, payloads not decoded).
  - Records of type `#3683486083`, each named with a GUID suffix: `PhotoModeGameContext`,
    `PhotoModeMainContainer`, `PhotoModeMenu`, `PhotoModeGrid`, `PhotoModeSubCategoryItemList`,
    `PhotoModeListButtonContainer*`, `PhotoModeNonEditableButtonsLoader`, `PhotomodeTabNav*`.
  - Icons `UI_ICO_PhotoMode_{Camera,Effects,Shutter,WorldSettings}`.
  - `PhotoModeDescription` (`0x1b350c11c72`) is overridden in `DataPC_extra_patch_01`. Whether by
    Ubisoft or by an installed mod was not checked.
- **One camera-side lead in `DataPC`:** `Entity_ObserverCamera` (`0x132c56d5d30`, `Entity`). No
  forge entry is named for photo-mode camera limits.
- **Toolchain on SylDesk:** Cheat Engine 7.6 and VS Build Tools 2022 (17.14) are installed. x64dbg
  and Ghidra are not.

### INFERRED
- Vanilla photo mode keeps the camera within a radius of the player and has camera collision. This
  is the premise of Phase 1 and hasn't been measured. We also don't know whether it pauses solo play.
- Branch `Y2E4.5.0` matches the 4.5.0 title update reported as the last major one (2022). Code
  addresses are therefore probably stable. Still use AOB signatures and gate on the build string.
- `Entity_ObserverCamera` may be the camera that photo mode or spectating drives.
- If the radius and collision are data-driven, they sit inside a record named for something else.

### Questions opened
- What is vanilla photo mode's actual radius, does it collide with walls, and does it pause solo
  play? (Phase 0, in game.)
- What is the name of type `#3683486083`?
- Which mod (if any) overrides `PhotoModeDescription` in `DataPC_extra_patch_01`?
- What is the `Animation` binary format? This is needed only for the data-side pose route.

---

## Entry — 2026-11-29 — Crowdfund registry: half the board turns over, three closures go to supporters, and Modder F was Modder A

### What I did
The hub put up a catch-up pass, seven weeks after the 10-13 read. I read the board and
`#announcements` through the bridge and searched for release threads and vote chatter since 10-10.
I added the four new crowdfunds to the panel's `data/crowdfunds.json` by hand and ran its
`tools/refresh.py` (`--port 38788`, `BRIDGE_TOKEN` from the sidecar's own token file). Then I updated
this repo (`reference/crowdfund-history.md` status, §1, §3, §4, §5 and §7; `meta/crowdfund-asks.md`;
lane 3 of `meta/next-session.md`) in the same session. The panel's changes are commit `22f887b` on a
new local branch, `refresh-2026-11-29`, in the panel repo. **Not pushed.**

### VERIFIED (new)
- **The board still holds eight posts, and four are new.** A `limit=50` read returned eight posts,
  floor still CYBERSAMI `1493032233727033454`. `#announcements` since 10-10 is seven messages: four
  crowdfund `@everyone`s, a photo contest and its winners, and a mod-posting rules change
  (`1576558728474529803`). So nothing was announced and then removed between reads.
  - **#62 Crewmen**, Modder A. Post `1564983163866841219`, 2026-10-28T12:44Z; announcement
    `1564983762003951686`. 160th SOAR / SWCC kit.
  - **#63 Hold My Bear**, Modder P. Post `1568660986469027915`, 2026-11-07T16:18Z; announcement
    `1568662062010208326`. Eight Kalashnikov-family items. Another member takes the payments
    because the creator has no PayPal (`1569140787357159615`), the first separate payment handler
    this file has seen.
  - **#64 Quartermaster**, Modder B. Post `1570372284751945879`, 2026-11-12T09:38Z; announcement
    `1570372936039141487`. NATO / EU kit; Modder B's nineteenth.
  - **#65 Diehard**, Modder O. Post `1571140947499032629`, 2026-11-14T12:33Z; announcement
    `1571141655443283968`. The *Die Hard* guns; Modder O's sixth.
- **Creators bound by account or by role, not by display name.** Crewmen's post mentions an account
  (its raw user id redacted 2026-12-01), and an author-scoped search on it returns the Tip of the Spear release
  (`1495137338014044345`). Hold My Bear's and Diehard's posts credit display names that differ from
  the panel's. Each was bound by who posted the creator's *previous* crowdfund's supporter release
  (`1564771460705157160`, `1561575146890858557`), plus that account's own Diehard exclusive thread
  (`1575797797868015677`). Members also name Modder P for Hold My Bear (`1571133177031032904`).
- **"Modder F" is Modder A.** The panel held #9 and #11's creator as a raw user id
  (redacted 2026-12-01). That is the same account as #38's handle, and the pseudonym pass had given
  the two forms two letters. `meta/crowdfund-asks.md` already listed #9 and #11 under Modder A. The
  label F is retired and left as a gap; the panel now credits all four by handle. The other raw-id
  creators on the panel (#13/#20, #14, #17/#24) each map to one KB letter, so the split was a
  one-off.
- **Four posts came down:** Dealer's Choice, Flash Point, Spiritus Invictus and JSOC. Resolving the
  Flash Point, Spiritus Invictus and JSOC post links returns the neighbouring posts with the target
  missing. Dealer's Choice's post id was never recorded.
- **Three of those went to supporters, each by the creator's own release thread.** Flash Point on
  10-19T03:02Z (`1561575146890858557`). JSOC on 10-26: *"You guys picked to share it here amongst the
  supporters"* (`1564390527980408923`). Dealer's Choice on 10-27 (`1564771460705157160`). **Destination
  is now 53 of 65: 34 public / 17 supporters / 2 private.** System 2 is 17 / 15. The evidence grade
  is 39 vote / 13 strong / 1 moderate.
- **Spiritus Invictus voted with no release yet.** Members put the vote's close around
  2026-11-28T02:00Z (`1576021871546077277`, `1576046434308849767`). The post was gone at the
  11-29T11:56Z read. A member had forecast its removal as *"6 or 7 days away"* at 11-28T08:37Z
  (`1576155050508816405`), which was wrong.
- **Flash Point's removal timing.** A member asked *"why did they just delete flash point"* at
  2026-10-18T04:37Z (`1561236809311191071`), seven days after the vote (`1558723499101659177`) and
  22 hours before the release. Another kept the unconfirmed role *"until flash point was removed
  from #crowdfund-projects entirely"* (`1561632966772269057`).
- **Board read 2026-11-29T11:56Z, exact reactor lists, none truncated:** WMD 282, CYBERSAMI 268,
  Heavy Metal 267, The Great Pasta Heist 241, Crewmen 206, Hold My Bear 159, Quartermaster 140,
  Diehard 87. That is **868 distinct people and 1,650 sign-ups, with 64.7 % on exactly one post and 26
  on all eight.** The four removed posts survive only at their 10-13 counts (JSOC 284, Spiritus
  Invictus 276, Dealer's Choice 252, Flash Point 247), and those are floors.
- **Channel pairs ahead of posts:** Crewmen 27 days, Diehard 17, Quartermaster 14, Hold My Bear 2.
  Diehard's and Quartermaster's channels were created ten minutes apart on 10-28.
- **Cadence:** no post for 36 days (09-22 → 10-28), the second-longest gap in System 2, then four
  in seventeen days. System 2 is 41 crowdfunds in about 16 months, still 2.6 a month.

### INFERRED (new, flagged in the docs)
- **The vote closing takes a post down,** after a lag of one to seven days. Every removal whose
  timing can be placed (Pastaslov, Flash Point, Spiritus Invictus) falls after the vote and before
  the release. No staff statement says so, so ask A7 stays open.
- **The post and the unconfirmed role may be removed in one step.** The only support is one member's
  remark and the moderator's older *"when the CF ends we just delete the Unconfirmed role"*.
- **A recent tilt toward supporters:** five of the last six destinations. That is a short run on
  the weaker column, recorded as a trend to watch. Member remarks about resellers and Nexus are
  quoted as context, not cause.
- **Every survivor's fresh share rose** (WMD 22 → 37 %), but that follows from arithmetic, not from
  the backers. Four posts holding 1,059 of the 10-13 sign-ups left, so their co-backers now count as
  fresh on the survivors. This doesn't test the 10-13 erosion reading either way.

### Questions answered / opened
- ✅ Destinations for #55, #56 and #60.
- ✅ A7 narrowed again: the vote closing fits every timed case.
- 🆕 Seven unread tallies in the A9 shape (#51, #53–#56, #59, #60). #59 needs its release thread
  first.
- 🆕 `#shadow-company-2026`, a readable channel where Modder B posts remaster builds to a
  `@Shadow Killer` role "for my day 1's". If that is an era-1 backers' role, it bears on §1's "System 1
  had no per-project roles". Not yet read.
- 🆕 Panel-side debts: three raw-id era-1 creators, and #5's creator disagrees between the two repos.

### Method note
**A seven-week gap between reads cost four final counts.** The 08-30 and 09-10 runs saved three
closures' counts by luck. This time four posts came and went inside one gap, and the survivors'
growth (23 to 91 each) shows how much the frozen floors may undercount. A weekly `refresh.py` run is
still the whole fix, and still nobody's permission.

---

## Entry — 2026-11-29 (second) — samFisher is a deformation rig, and the poncho rig is generated into it

**Trigger:** the 2026-09-22 reconciliation asked for the inferred poncho recipe (2026-09-20) to be
compared with `Addon_body_samFisher` before a rig was generated from nothing. The census
(2026-09-17) had put that rig forward as vanilla's garment body on bones. The task, from the FTC hub:
make the comparison, turn the recipe into a real spec, generate the rig, check it with ATK, and,
time allowing, weight a placeholder mesh to it. **Read-only on the game.** SylDesk. Nothing was
written to the install, repacked or launched. Containers were read straight out of the forges by
offset, and every job ran under a 1.5–1.8 GB memory cap.

### VERIFIED — what `Addon_body_samFisher` is

- **No type-21 record.** Its 22 records are 8 × type 19, 7 × type 7 (`LookAt`) and 7 × type 24. It
  is rooted at `Reference`, with 32 bones, and carries `Hips`, `Spine`, `Spine1` and `Spine2` at the
  body rig's bind pose.
- **Seven identical units up the back**, on the centre line. Their drivers sit at x −0.13 to −0.19
  m (the body rig's +x is forward; its toes are at +x) and 13–41 cm above `Hips`. Each unit is:
  - a driver bone under `Spine`, `Spine1` or `Spine2`, with a type-19 record blending two to four
    by-name targets (bottom `Hips` 0.60 + `Spine` 0.32 + `Spine1` 0.08; top `Spine1` 0.12 +
    `Spine2` 0.88);
  - a zero-offset child with a type-7 `LookAt`;
  - a zero-offset child with a type-24 record whose target is that `LookAt` bone.

  The moving bones point **up** the spine.
- **The weight goes on the type-24 bones only:** 1,492 + 651 + 458 + 1,071 + 416 + 592 + 425 = the
  census's 5,105. Drivers and aim helpers carry 0. An eighth driver at 48 cm (`Spine2` 0.8 +
  `LeftShoulder` 0.1 + `RightShoulder` 0.1) has no physics, but its zero-offset child `49cb4d4c`
  carries **2,052** entries. No record names that bone, so the census counts it nowhere.
- **Type 24 next to the scarf's.** In `TP_HunterScarf_A_Skeleton` the first vec4 is (θ, ≈0,
  30–42°, 0), with θ = 0, ±90° and ±130° around the neck, the byte after the target is `01`, and the
  target is `Neck` by name. In samFisher the vec4 is all zero, that byte is `00`, and the target is
  the unit's own aim helper. Both have three ±180° pairs and an identity matrix; the trailing `u32`
  is 0 in the scarf and 2 in samFisher. **No type-24 record in either rig contains the float 9.8.**
- **Where `Tpri_Top_SamFisher_LOD0`'s skin goes:** 37,901 weight entries on 78 bones (11,978
  vertices, stride 48, joints at byte 32, `Scale` 2.0). That splits as:
  `Regular_Male_Reflex_SklAdd` 16,276 (43 %), `addon_collar_samFisher` 8,786 (23 %, all on its 11
  **type-20** record heads), `Addon_body_samFisher` 7,157 (19 %), body bones 4,157 (11 %), and four
  bones in none of these 1,525 (4 %).
- **Five tops assign it**, in both the live patch copy of `TEAMMATE_Template` and the base copy:
  `TP_Top_SamFisherIcon`, `TP_Top_SamFisherIcon_ForHeavyVest`, `TP_Top_4thEchelon`,
  `TP_Top_4thEchelon_NoBackBone` and `TP_Top_Echelon`. Only the first two reference the
  `Tpri_Tops_SamFisher` LODSelector.
- **The body frame:** +x forward, +y left, +z up, `Hips` at 0 (from the body rig's toes and legs).
  On all six four-link `Tsec_Herzog_Hair_Skeleton` strands, the root link's local X runs down the
  strand. Local +Y is 2–25° from the outward direction (against a rough skull centre), and the rest
  curvature bends about local Z (Z-component of the bend axis −0.76 to −1.00).

### VERIFIED — the poncho rig, generated and judged by ATK

- **The spec** ([`examples/poncho-rig/rig.json`](../examples/poncho-rig/rig.json), written by
  `make_spec.py` from readable numbers): six strands FL/FR/SL/SR/BL/BR. Each has a static
  `T_Poncho_*` anchor under `Spine2` at the shoulder line and four `RFX_Poncho_*_01…04` links: the
  first 8 cm below the anchor, then 12 cm apart. The limits are template 1 exactly. That makes 30
  bones and 24 records. None of the 30 CRC32s collides with the 458 bone hashes of the rigs in play
  or `grb-bone-names.tsv`.
- **Bones:** `skeleton_bones.py` takes samFisher from 32 bones to 62 and its payload from 25,232 B to
  28,742 B. **Physics:** `reflex3_write.py --generate … --append` (new) keeps samFisher's 21,381 B
  blob as an exact prefix and adds 9,264 B, giving 30,645 B and a 6,595 B container. A physics-only
  variant (no `--append`) is built too.
- **ATK's reader accepts all three files** (bones-only, append, physics-only): `Failed = False`, 62
  bones, each new bone's parent and global position as specified, and subtree counts with
  `Reference` 61 and `Spine2` 39. **ATK's `Skeleton.Write` re-serialises all three byte for byte**
  (28,730 / 37,994 / 16,621 B, equal to `payload[12:]`), as it does vanilla samFisher (25,220 B)
  and the kilt (957 B).
- `reflex3.py` reads the spliced blob as 46 records: 0 errors, 46 of 46 BoneIDs resolving, and all
  24 type-21 records delimiting themselves. Both variants round-trip byte-exact.
- **`m2` for a `Reference`-rooted rig** is the same quantity as for a `Spine2`-rooted one (parent
  global × W). The formula regenerates the Spine2-rooted Hill backpack to 0.0001 and the kilt to 0.
  The generated frames sit at 0.964 m + the parent's height (anchors at 1.52–1.54 m).
- **Deterministic:** a second build from the same inputs gives the same SHA-256 (`8144d384…`). The
  `DataPC.forge` and `Bootstrap_Split` copies of samFisher and of the Hill rig are identical.
- **The placeholder** (`placeholder_poncho.py` through `grbblend.py run`): 482 vertices, 352 faces
  and 31 bones, with 0 unweighted vertices and at most two influences. **`rebind_check --spec`
  (new): 24 of 24 chain bones present and weighted, PASS.** ATK's importer, headless, against the
  samFisher top:
  - all 31 bone names resolve to exactly the CRC32 hashes the skeleton carries;
  - it would write `…_Joint4_Col4ub_Tex2s` at stride 48, the donor's own format
    (`MATCHES DONOR True`);
  - the bone table goes 87 → 31.
- **GRB's mesh space, from the donor:** ATK's `Position` × `Scale` (2.0) = the top's
  `LocalExtent`: x −0.53…+0.54, y −0.14…+0.20, z 1.04…1.67. That is the character frame `W`: x =
  left, y = back, z = height above the ground, in metres. **ATK's importer takes GLB coordinates
  raw, with no y-up turn.** The first placeholder, exported y-up, landed with height on y. Rebuilt
  z-up in `W`, it lands at x ±0.55, y −0.26…+0.29, z 0.97…1.56.

### VERIFIED — the SylDesk install, and a Hill file that suits it

- Every live patch forge is dated 2026-10-08 05:35 (the update the 2026-10-09 note records).
  `DataPC_Resources_patch_01.forge` is 176,390,144 B with 1,437 entries (1,323 meshes, 86
  textures, 26 mips, 2 sidecars) and **no skeletons**. Its SHA-256 on 2026-11-29 was `8c295afd…`.
  Its unpack folder has 2,972 files, including holster and weapon skeletons the live forge lacks.
  `Backups\DataPC_Resources_patch_01.forge` is 164,757,504 B from 2025-10-20.
- `Addon_body_samFisher` is in no patch forge, only in base `DataPC.forge` and
  `DataPC_TGT_WorldMap_Bootstrap_Split.forge`.
- From the vanilla `BP_wStraps_Hill_MEDIUMVEST` (`1950483585608`, base), the lane-2B edit
  (`9650dc43` to ±30° / −10…+30°) changes 1 record of 22. ATK reads the result and re-writes it
  byte for byte.

### ⚠️ CORRECTIONS

1. **2026-09-17 (second) / 2026-09-22:** *"22 constrained bones driving a torso garment … the nearest
   vanilla analogue to a soft outer garment moved by a bone chain."* There are 22 record heads, of
   which 7 are weighted, and there is no chain and no type 21. It is a back-of-torso deformation
   rig. Fixed in [`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md) and
   [`next-session.md`](next-session.md). The census figure itself (5,105, 0 on parents) stands.
2. **`tools/rebind_check.py --donor`** read joints at fixed bytes 24/28, which is the stride-36
   Walker layout. On the stride-48 samFisher top it reported "87 of 87 bones weighted", with 2
   single-influence vertices. The true values are 78 bones and 2,276 such vertices (histogram
   {1: 2,276, 2: 486, 3: 2,211, 4: 7,005}). The offset is now parsed with
   `rig_census.joint_offset`. Any `--donor` run on a stride-48 garment before today scoped its check
   with a wrong bone set.
3. **[`install-edit-classes.md`](../reference/install-edit-classes.md)** is SylG5's install. On
   SylDesk none of the 124 *Sling Positions* skeleton overrides is live, and the next-session Hill
   command, pointed at that mod's copy, would bring two moved bones in with the edit. Noted on both
   pages; a vanilla-built Hill file is staged.

### INFERRED

- That type-24's leading vec4 is a gated cone (direction, min, max). That samFisher's is off. That
  type 24 simulates something other than gravity swing.
- **The swing-axis reading:** swing 2 turns a link about local Z, and + tilts it toward +Y, away
  from the body. It is read from the hair's geometry and limits, not from the runtime. The poncho's
  frames are built on it.
- That the poncho's anchor positions and leans keep the panels out of the body in bind pose. They
  were placed against body-rig joint positions and samFisher's back-surface bones, not a body mesh.
- That ATK's writer will store the placeholder in the space its importer reads. Checked only up to
  the in-memory import.

### NOT verified / open

- **Nothing has been loaded in game.** Not the Hill edit, not the rig, not the placeholder. The test
  order (Hill → R1 rig alone → R2 rig + placeholder), what to look for, and how the Hill result
  reroutes it are in [`next-session.md`](next-session.md), lane 2B step 2.
- **A new risk for R1:** the rig grows from 32 to 62 bones under samFisher's unchanged
  `SkeletonKey` / `SkeletonHierarchyKey`. The holster precedent only re-parented bones.
- Whether GRB minds a mesh whose bone table shrinks from 87 to 31.
- Type 19's encoding, needed for a blended anchor. Types 7 and 20.
- The bone-name CRC32s were not checked against the whole skeleton corpus (about 10⁻⁴ odds of a hit).

### Files

- Staged on SylDesk outside the install and the repo, with `SHA256SUMS.txt`:
  `D:\GRB_Backups\2026-11-29_poncho-rig\` (`R1_rig\`, `R2_mesh\`, `H_hill\`, `reference\`).
- New: [`examples/poncho-rig/`](../examples/poncho-rig/README.md) (`make_spec.py`, `rig.json`,
  `placeholder_poncho.py`, README).
- Tools: `reflex3_write.py --append`; `rebind_check.py --spec` and the donor-offset fix. Both are
  documented in [`tools/README.md`](../tools/README.md).
- Docs: [`reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md) (Template 8; *A
  poncho recipe* becomes *The poncho rig*), [`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md),
  [`install-edit-classes.md`](../reference/install-edit-classes.md), [`next-session.md`](next-session.md).

### Method note

**Read the exemplar's records, not its scorecard.** The census ranked samFisher on one join:
weight on record-head bones. That join is sound, and it still hid what the rig is, because "record
head" covered three different record types. Five minutes in `reflex3.py --raw` turned the closest
vanilla poncho analogue into a donor and a painting rule, not a template. The same habit caught the
placeholder lying sideways: the GLB passed every file check, and only the donor's own extents showed
the space was wrong.

---

## Entry — 2026-11-29 (third) — The mapping encoder: a rebind written from geometry, checked against Ubisoft's own

**Trigger:** lane 2A's next step from the 2026-09-18 callout: write the encoder (render mesh +
donor cage → mapping block + body sections) and validate it by re-encoding vanilla before any
launch. A work session started from the FTC hub. **Read-only towards both installs.** GRB was read
only through already-extracted small files under the SylDesk `Extracted\` tree (cloths from
`DataPC*.forge\`, meshes from `DataPC_Resources*.forge\`, ≈ 50 MB in all) and ATK 1.3.1's mesh
reader. No forge was opened, nothing was written outside the session scratchpad, ATK's GUI was not
run, nothing was repacked or launched. New tool: [`../tools/clothbind.py`](../tools/clothbind.py).

### VERIFIED — what ATK's rebind code actually does (decompiled, `ilspycmd -t`)
- **`SoftBody` holds no binding logic.** `ComputeBarycentric` and `ClosestPointOnTriangle` are static
  helpers (Ericson's closest point; a standard barycentric solve returning `(1−u−v, u, v)`), and
  `ToMesh` / `ToMeshNext` / `ToMeshOld` only build a preview `Mesh` of the **cage** (`MaxDistance`
  painted into `Color1`). `GetSimulationBones` returns an empty list.
- **The generator is `Cloth.FromMeshSet` → `GenerateVisualMapping`.** Per visible vertex it takes the
  50 nearest cage vertices, picks the first combination of three whose triangle area exceeds
  0.001, and computes weights as **unsigned area ratios** after a flat projection
  (`computeTriBarycentricCoords`, method 1). It then drops the height (`Offset = 0`) and sets
  `UseVisualSkinning` when all three cage vertices carry flag 1. `RecomputeBarycentric` re-solves
  weights on stored triangles the same way.
- **`Cloth.iterateOnTriangle` is GRB's model, but nothing calls it.** It is a damped fixed-point
  inversion of *point = surface point + h × interpolated vertex normal*.
- **So ATK's generator cannot be ported as is.** Unsigned area ratios never go negative, and shipped
  GRB mappings are full of negative weights and non-zero heights. The encoder keeps ATK's idea (pick
  a cage triangle, invert along the interpolated normals) and solves it exactly.

### VERIFIED — the rules a mapping encoder needs, measured on vanilla
Corpus for everything below: every GRB-layout cloth body under `Extracted\`, **60 distinct cloth
resources, 114 bodies (LODs), 669,179 bound render vertices**. That is smaller than the 2026-09-18
sweep (81 / 156), which read a larger extracted tree.
- **The record's three cage vertices are a cage triangle in index-buffer order:** 114/114 bodies,
  no rotations, no permutations.
- **The triangle is the cage triangle nearest the vertex** (Euclidean closest point). Ties on a
  shared edge or vertex go to the **lowest triangle index**. That rule matches Ubisoft's choice
  better than the highest index or "most interior" (Walker LOD0 98.90 / 95.11 / 97.56 %, Blake LOD0
  99.42 / 96.61 / 98.17 %), and better than any wider tie tolerance. Ubisoft's remaining picks are
  ties they broke the other way or near-ties a few µm apart, which reads like float32 noise in
  their distance code. *(That last part is inferred.)*
- **Direction points sit 1 m from the position:** `|Q − P|` decoded from the shipped normal,
  tangent and binormal records has a median of 1.00–1.02 m.
- **Quantization headers: `max == f32(min + 254.5 × scale)` in all 1,452 headers.** The stored max
  is derived, not measured, and byte 254 decodes to `min + 254 × scale`. The encoder uses
  `min = data min` and `scale = (max − min) / 254`, which gives the same header shape.
- **The table pads with `0x0000`** (33 of 33 bodies with an odd render count).
- **⭐ The binormal's sign is `T × N`'s, not the mesh's.** Decoded, the shipped binormal lies on
  `T × N`'s side (from the mesh's own normal and tangent) in **all 114 LODs, 99.92 % of vertices**.
  The mesh's stored binormal does so on only 56.7 %, because its sign carries UV handedness. That is
  the "anti-parallel binormal in 32 cloths" from 2026-09-18 (39 LODs in this corpus): the mesh
  disagreeing with `T × N`, not the mapping disagreeing with itself.
  - **Its direction stays the stored binormal's:** Walker LOD0's shipped binormal is 1.60° from it
    and 2.81° from `T × N`.
  - **So Ubisoft keeps the stored binormal and flips it onto `T × N`'s side**, dropping handedness
    without re-orthogonalising. Encoding it that way (`--binormal signed`, the default) comes closest
    to their bytes: median 1.98 / 0.85 / 1.33 quantization steps from theirs on Walker LOD0, Blake LOD0
    and kilt LOD1, against 3.02 / 1.08 / 2.34 for `T × N`. *(The rule is inferred from those
    measurements.)*
- **The decode family for directions is right.** On Walker and Blake, `Q = Σ w′x + h′·N̂_P`
  against `P` (clothmap's rule), the same against the surface point `Σ w x`, and with `N̂_P`
  un-normalised all decode within 0.1° of each other (3.8° median to the mesh normal on Walker
  LOD0). Putting `h′` along the vertex normals at `w′`, or along the flat face normal, decodes 10–40°
  worse.

### VERIFIED — six more sections decoded: each mapping group carries its own records
§4389–4393, "not decoded" since 2026-08-09, and §4414 (one of the 22 ATK-unmodelled sections):

| section | holds | checked |
| --- | --- | --- |
| §4389 / §4390 | position `(u,v)` (AoSoA-4) / `h` bytes of this group's records | 114/114 render groups, byte for byte |
| §4391 / §4392 | normal `(u,v)` / `h` bytes | 114/114 |
| §4393 | `u16` cage-triangle index per record | 114/114 |
| §4414 | `u32` render-vertex index per record (the table's inverse) | 86/86 bodies with an unbound vertex; absent in all 28 others |

- **The LOD↔LOD mappings' records are in their own groups.** Decoded with that group's
  §4376/§4377 headers and §4393 triangles, each flag-0 group rebuilds the **other LOD's cage** from
  this one to a **median 0.25 mm** (135 groups; worst median 1.07 mm, `FTciv_Dress`). That
  closes "where the LOD↔LOD mappings' own records live" and "why only tangent and binormal get SIMD
  copies" from 2026-09-18. Position and normal live in every group; tangent and binormal exist only
  for the render mapping.
- **§4374's last byte is `1` in 112 of 114 render groups.** It is `0` on `Cloth_Puri` and
  `Tpri_Harmony_Vest`, which differ in no other way found. Its second `i32` is still unknown: it is
  not unique positions, faces, edges, distinct records or bone counts, and Bodark keeps Blake's
  2,530 despite a different vertex count.

### VERIFIED — one field outside the body: the VisualMesh handle
- Each LOD tail, after the mapping block, holds **the render mesh's own ID** as
  `u8 0 | u64 ID | i16 LODIndex | i16 4 | i16 4 | bool | bool`. The field order matches ATK's
  `VisualMesh`, `LODIndex`, `NbVertexPerBone…` ×2 and two `…HasSameSimulationMesh` bools; the names
  are ATK's, inferred to apply. Blake's cloth carries Blake's mesh `0x131AC0908AB`; **Ubisoft's Bodark
  rebind carries Kropotkine's `0x1DE8F05F305`.** Walker carries `0x18D7D8D754D` at tail +388.
- **What else Ubisoft changed in their rebind.** A section-by-section diff of Blake LOD0 against
  Bodark, outside the mapping, finds:
  - the body name's ID suffix;
  - §4356 `MeshMappingsCount` 3 → 1 (the LOD groups dropped, since Bodark ships one LOD) and one §4395
    slot;
  - §4414;
  - in the tail, the mesh ID, the LOD-neighbour bytes (Blake `01 ff ff 02 ff`, Bodark `00 ff ff ff ff`)
    and the second bool. Both of those fit dropping LOD1.

  The cage arrays are byte-identical, and nothing in the tail is render-sized. Bodark's 10 KB tail is
  cage-sized: 744 = 186 × 4 bone indices, then weights.
- The pattern `… i16 lod, 4, 4` is unique in 104 of 114 tails. In the other 10, a writer has to
  confirm the donor mesh's ID: the mesh's own ID is among the candidates in 114/114.

### VERIFIED — the encoder, re-encoding the whole GRB corpus from its own meshes
`clothbind.py check` keeps each body's shipped bound set (to compare like with like), encodes every
vertex, writes the result into the resource, and decodes it again with `clothmap.py`. All
**114 LODs** (60 cloths, 669,179 records), with the final encoder:

| | ours | shipped |
| --- | --- | --- |
| written, then re-read by `clothmap` (layout OK, 11/11 block↔body checks) | 114 / 114 | — |
| table, §4414, section order, section sizes, payload length identical to shipped | 114 / 114 each | — |
| triangle = Ubisoft's §4393 | **98.8 %** median per LOD (98.6 % of all records); ≥ 98 % in 98 LODs, min 83.4 % (Hunter straps). Where we differ, theirs is ≤ 65 µm farther | — |
| position vs the mesh, median of per-LOD medians | **0.332 mm** (lower than shipped in 109/114) | 0.443 mm |
| position p99 / max, median over LODs | 0.76 / 1.34 mm | 1.23 / 3.92 mm |
| position max, worst LOD | 37.6 mm (lower than shipped in 93/114) | 105.8 mm |
| normal / tangent / binormal, median of per-LOD medians | **0.46° / 0.47° / 0.35°** (lower in 114/114 each) | 3.77° / 3.10° / 2.72° |
| the same, worst LOD | 2.29° / 2.30° / 1.77° | 62.6° / 40.4° / 22.3° |

- **Bytes.** Quantized with **Ubisoft's** header, our values give the same byte (median over LODs)
  for position `u` 67 %, `v` 51 %, `h` 87 %; normal 27 / 26 / 14 %; tangent 34 / 29 / 23 %; binormal
  28 / 24 / 20 %. With our own headers fewer match, since the ranges differ (position `h`: 70 % exact,
  100 % within one step).
- **Where ours is worse.** In five LODs our median is higher, every one by under 0.08 mm: Hunter
  straps LOD0 (0.052 vs 0.035 mm), kilt LOD0 (0.471 vs 0.391, two copies), LabCoat LOD0 (0.546 vs
  0.513) and ArcturusWarrior hoodie LOD0 (0.469 vs 0.437).
- **Solver.** 877 records in 42 LODs have no exact root and take the least-squares point. The range
  guard fires in 16 LODs: 2 position, 143 normal, 88 tangent and 43 binormal records clamped.
- **§4393 differs from shipped in every LOD** only because the ~1 % of tie-broken triangles differ.
  Its length and placement are identical.
- **A same-mesh `bind` keeps the resource length.** Walker LOD0 comes out at 133,337 B and kilt LOD1
  at 436,221 B, both equal to the donor. So a re-encode can ride a same-size `.data` writer, once
  one works again (below). A first version of `bind` lost 14 bytes on Walker: it built §4386 from a
  numeric mesh name. It now keeps the donor's §4386 when the mesh is the donor's own (same
  VisualMesh ID) or has no usable name.

### VERIFIED — Ubisoft's own rebind, regenerated from the donor
`clothbind.py bind`, with **Blake's** cloth as donor and Kropotkine's mesh with Ubisoft's bound set
as per-vertex flags, compared with the Bodark cloth Ubisoft shipped:
- **Identical:** the table (2,243 of 5,198 bound), §4414, the cage arrays, the VisualMesh ID
  (`0x131AC0908AB` → `0x1DE8F05F305`, as theirs).
- **Triangles:** 99.38 % of records (and of §4393) agree.
- **Geometry against Kropotkine's mesh:** ours 0.233 mm median, 0.61 p99, 0.73 max, with directions
  at 0.53° / 0.78° / 0.35° (binormal against the stored binormal, sign-corrected, as everywhere in this entry). Ubisoft's:
  0.417 / 1.20 / 13.25 mm and 4.44° / 5.25° / 2.34°.
- **Different by choice:** §4386's ID suffix (Ubisoft minted a new asset ID, `0x1DE8F05F3C9`; we keep
  the donor body's), the body name, and the LOD groups and LOD1, which Ubisoft dropped and `bind`
  leaves alone.

### VERIFIED — two encoder bugs the corpus found, fixed before the final run
- **The position equation can have several roots.** `P = X(u,v) + h·N(u,v)` is quadratic. On
  `Cloth_FTP_Kilt` LOD1, one vertex 11.6 cm from its triangle has only a far exact root (u = −7.5).
  That one record stretched the shared `(u,v)` range 5×, and the LOD decoded at 2.16 mm median
  against Ubisoft's 0.58. Ubisoft's value for that vertex is an **inexact near point** (18.3 mm off)
  sitting exactly at their header's extremes. The fix: Newton from three starts, keep the most
  interior root, and a range guard. The guard clamps the far 0.2 % tail of a `(u,v)` range
  (re-solving `h`), but **only when the full span exceeds 5 × the [0.2 %, 99.8 %] core span**.
  Kilt LOD1 then decodes at 0.391 mm median, its one clamped vertex at 27.75 mm.
  - **The trigger is tuned, not guessed.** On the 28 vanilla LODs an unconditional guard changes,
    trigger 5 keeps every gain and none of the losses. Triggers of 2–3 also clamp lone vertices that
    cost the others little: `FTciv_Dress` LOD0's max goes from 1.59 to 88 mm, kilt LOD0's from 1.92
    to 16 mm.
  - **The guard fixes directions far more than positions.** Without it, a few far direction points
    stretch the normal and tangent ranges on ghillie LODs until the steps are useless. Normal
    medians run 47.3° (`ArcturusGhost_Ghillie` LOD0), 48.8° (`SnowWoods_GhillieA` LOD0) and 18.2°
    (`SC-Cobra_Ghillie_Arms` LOD0). With it they are 1.38°, 1.45° and 1.54°.
- **Some vertices have no exact solution at all.** Eight vertices on Blake LOD1 lie 4 cm off a
  triangle whose vertex normals splay ~56° from its face. They now take the least-squares best
  point (8.77 → 2.56 mm max).

### VERIFIED — the bound set is an authoring choice
Neither distance nor paint reproduces which render vertices vanilla leaves "skinned only".
- **Distance:** LOD0s have unbound vertices lying *on* the cage (0.0 mm), while bound ones reach
  21–42 mm. Every threshold from 1 to 4 cm misses or adds vertices (Walker LOD0 at 3 cm: 0 missed,
  126 extra; Blake LOD0: 0 / 436).
- **Paint:** none of the six bare paint arrays (all-three-zero on the vertex's triangle) separates
  them.
- Blake LOD1 alone separates cleanly, at 6.0–6.1 cm. Walker LOD1 binds all 956 vertices, up to
  33 cm away.

So `bind` takes the choice as an option: `near:D` (default 3 cm), `all`, `mesh` (a flag per vertex
in `--mesh-json`) or `donor`.

### VERIFIED — Wildlands' mappings regenerated from geometry, the plastic poncho included
The FTC hub gave a go for a targeted read, and this session made it. One index scan per GRW forge
(names only), then 33 small entries (cloths and their LOD0 meshes) copied to the session
scratchpad: read-only, nothing written to `D:`. `clothbind.py check --grw-mesh` regenerates each
float `SoftBodyVertexMapping` list (the same triangle rule and solver, weights rotated to Wildlands'
`(1−u−v, u, v)`) and compares it with the shipped one. Wildlands stores floats, so there is no
quantization: ours rebuilds every mesh exactly, except where no exact root exists.

| cloth → mesh | verts | triangle = Ubisoft's, untied vertices | ties: theirs among ours | rebuilt position, shipped median (max) |
| --- | ---: | --- | --- | --- |
| **plastic poncho on the ghillie top's cage** | 858 | **99.64 %** of 831 | 27 of 27 | 0.415 mm (8.04) |
| El Yayo poncho | 525 | 98.29 % of 293 | 96 % of 232 | 0.124 mm (3.40) |
| diablada cape, male | 798 | 99.47 % of 755 | 43 of 43 | 0.305 mm (2.73) |
| diablada cape, female | 798 | 99.59 % of 740 | 58 of 58 | 0.271 mm (2.19) |
| diablada plates, male | 2,155 | 97.48 % of 1,901 | 96 % of 254 | 1.230 mm (60.9) |
| diablada plates, female | 1,995 | 89.67 % overall | — | 1.827 mm (97.3) |
| Carter Reeds coat | 4,211 | 97.41 % of 3,711 | 92 % of 500 | 0.445 mm (24.1) |
| ghillie top B | 2,680 | — (its render mesh *is* its cage) | 2,153 of 2,153 at 0.1 mm | 0.052 mm (0.09) |
| diablada skirt | 563 | — (335 vertices on cage vertices) | 563 of 563 at 0.1 mm | 0.034 mm (0.80) |

- **Ours rebuilds every one of these meshes to 0.000 mm median.** The exception is the Carter coat's
  vertices with no exact root (max 19.4 mm, least-squares; shipped max 24.1).
- **Ubisoft's floats are not exact inverses either.** On the same triangle, their weights differ from
  ours by a median of 0.003–0.024 and their heights by 0.02–0.45 mm. That is why their own mapping
  rebuilds the meshes at 0.03–1.8 mm rather than zero.
- **Where triangles disagree, it is a tie.** On the ghillie top and the skirt, render vertices sit on
  cage vertices within mesh quantization, so every adjacent triangle gives the same point. Ubisoft's
  pick is among those in 100 % of cases at a 0.1 mm tolerance. Wildlands breaks such ties by no rule
  tried: lowest index, highest index and "most interior" each match 28–88 %. GRB's ties go to the
  lowest index.
- **`UseVisualSkinning` is not regenerated.** It is on for 85–2,906 vertices per cloth, and no rule
  for it was looked for here. ATK's generator sets it when all three cage vertices carry flag 1.
- One Wildlands entry name has a space where its siblings have an underscore:
  `Cloth_civ_f diablada_plates` (ID 582780868154), against `Cloth_civ_h_diablada_plates`. A script
  that splits filenames on whitespace will lose it.

### Found on the way — `clothwrap.py`'s `.data` writer aborts on every input
`clothwrap.py … --gravity 0,0,-10 --oodle … --out <scratch>` stops with
`resource length changed (133337 != 133336); edits must be same-size` on a same-size edit.
`write_data` compares the resource *with* its 1-byte FileHeader (what `load_resource_payload`
returns since 2026-10-08) against the container's payload length. Nothing was written, and this
session did not fix it. Any cloth `.data` this repo writes needs that writer, and a rebind also
needs it for a length change. **→ Fixed 2026-11-30**, any length, byte-exact on vanilla (next
entry).

### INFERRED
- **Ubisoft's mappings were computed from inputs that differ from the shipped meshes.** Decoded,
  their normals sit 3.8–4.7° from the mesh's (median) and 2–3.4° off orthogonal to their own
  tangents, against 0.3° in the mesh. They are not pulled toward the cage normal or seam-averaged.
  Our encoding, from the same mesh, decodes to 0.3–0.5°. An earlier mesh state or a lower-precision
  pipeline would explain it; neither is shown. **This is why their bytes cannot be matched:** with
  their own header, our position bytes equal theirs 51–87 % of the time (median over LODs), and the
  direction bytes only 14–34 %.
- **Ubisoft clamps far outliers** (the kilt vertex), much as the range guard does.

### NOT verified / open
- **Nothing was loaded by the game.** Lane 2 STEP 1, whether GRB accepts a cloth we wrote, still
  gates everything. A `bind` output is a `.Cloth` and has never been in a `.data`.
- §4374's second `i32` and last byte. `bind` keeps the donor's values.
- Whether the game reads §4386, the body name's ID suffix or the LOD groups when a cloth is
  rebound. Ubisoft re-IDs both names; `bind` keeps the donor's suffix.
- Why the bound set is what it is (an authoring mask is the likely reading).
- The 10 LOD tails with more than one VisualMesh-shaped candidate: which field the extra ones are.

### Tooling
- **New:** [`../tools/clothbind.py`](../tools/clothbind.py). `--selftest` has 15 checks on a
  synthetic curved cage: exact inverse, root choice, header rule, read back by `clothmap`, 11/11
  body checks, §4393/§4414, padding, section order, Wildlands floats. `check` re-encodes a shipped
  mapping (GRB or Wildlands) and reports triangle and byte agreement and geometry. `bind` writes a
  rebound `.Cloth`. Standard library; ATK only to read a GRB mesh.
- [`../tools/motioncloth.py`](../tools/motioncloth.py): names for §4389–4393 and §4414.
- [`../tools/clothmap.py`](../tools/clothmap.py): docstring points at the new sections; behaviour
  unchanged.
- [`../reference/cloth-section-types.md`](../reference/cloth-section-types.md): §4389–4393 and §4414
  decoded, the VisualMesh handle, the header rule, the extended editing rule.

---

## Entry — 2026-11-30 — Lane 1 resumes: spncryn's BuildTable tutorial was never in the forum; ten threads absorbed, the forum inventoried

### What I did
Resumed lane 1 after 16 weeks idle, under the hub's direction. This was read-only work on Discord through the maintainer's local bridge, and nothing was posted or reacted to. It never touched the GRB install. Server *Tier 1 Imports* (guild `1302392670181916722`). Every thread below was read **in full, replies included**, and its screenshots were read. Seven readers ran in parallel, one per thread or pair of threads, and each returned a digest with message IDs and verbatim transcriptions. The KB writing and every check below are mine.

| Thread | Author | Messages | Landed in |
| --- | --- | ---: | --- |
| `1328500299387900066` *How To Change A Mods Model Choice?* — **in `#help-with-mods`** — spncryn's BuildTable tutorial `1328506746540658710`–`1328520406620966952` | Deef / spncryn | 684 | `reference/buildtable-xml.md` |
| `1303186014897963068` DBContainer trigger swap | Tenebrae | 15 | `reference/hex-item-swaps.md` (variant B) |
| `1382120711602307112` animation swap | spncryn | 68 | `reference/hex-item-swaps.md` (variant C) |
| `1328554622906011718` + `1328557678490026065` adding scopes, parts 1 and 2 | Tenebrae | 66 + 130 | `reference/weapon-attachments.md` (new) |
| `1345165233769025661` missing reticle | jur3uk | 340 | `reference/weapon-attachments.md` |
| `1477499333900501133` gun laser via Siderails | SamiPuma | 17 | `reference/weapon-attachments.md` |
| `1365050116020637786` solid-colour camo | SamiPuma | 57 | `docs/16-gear-colour-camo-and-dirt.md` (new) |
| `1314963943357415475`, `1314964081773514782`, `1317088361084620850` dirt (three threads) | jur3uk | 8 + 18 + 1 | `docs/16` |
| `1494826615329394799` removing dirt | Shadadi_ | 23 | `docs/16` |
| `1536268485506637976` slings skeleton edit, + release thread `1490019701487697970` | MercerBlack™ | 1 + Q&A | `reference/skeleton-reflex3-physics.md` |

I also inventoried `#mod-tutorials` (87 verified threads) and checked the three August threads for replies after 2026-08-10. The results are in `reference/community-tutorials.md`.

### Method (new)
- **The bridge can't list forum threads or show their titles.** `VesktopClaudeBridge` has `discord_threads` as an open TODO. A title shows only when the client has the thread cached. Search does return forum posts. A forum thread's ID equals its opener's message ID, so `discord_history channelId=<msg id>` succeeding is the opener test. The procedure is in `community-tutorials.md`, step 0.
- **The "missing" tutorial wasn't missing from the server, only from the forum.** A guild-wide search for `buildcolumn` found it in `#help-with-mods`. Lesson recorded on the index page: when a practitioner cites a guide the forum lacks, search the guild.
- `discord_fetch_attachment` returns only the first of two same-named attachments (`image.png` ×2). Each digest lists the ones it missed.
- `discord_current_view` was gated by a pending confirmation in the maintainer's client. Left alone; not needed.

### VERIFIED (new)
- **ATK 1.3.1's BuildTable XML compiler, from its decompiled source** (`BuildTable`, `BuildRow`, `BuildColumn`, `Handle`, `PropertyReader`, `PropertyRegistry`, `ScimitarClassReader`):
  - `Handle.ReadXml` reads only `Name` and the element text, so **`Path=` is ignored on compile**. spncryn is right.
  - A row's components are a `Dictionary<int,…>` keyed by `Index`, so **a duplicate index in one row throws**. SamiPuma is right.
  - Columns are a plain list, and **nothing checks column indexes for uniqueness or rows against columns**. spncryn's "same column index" and SamiPuma's "row without column" are therefore **not** Compile errors.
  - Columns and rows are built with `Activator.CreateInstance(type, reader, …)`, so **every inner error surfaces as "Exception has been thrown by the target of an invocation."** in an "Import XML" box.
  - `BuildTable.ReadXml` **swallows** that exception. The object is constructed anyway with what was read, and no failure flag is set. That matches "lost 80% of the code lines" and "it still replaces it for you but it's not gonna work". That the compile handler then writes it is inferred, not traced.
  - `BuildRow.ReadXml` requires an `ID` attribute.
  - The `Type` code table is `n << 16`: Bool 0 … Float 10, Vector2 11, Vector3 12, **Vector4 13** (`851968` in the solid-colour rows), ObjectID 0x11, Handle 0x12 … Reference 0x1C.
- **`7F 06 A3 0F` = `CRC32("Animation")` LE**, so spncryn's animation swap overwrites the resource's own ClassID. Example IDs: `1648163489774` (knife back) and `1648163953579` (bush back).
- **A weapon's attachments are `CompatibleAttachmentSet` objects.** `0x462172E1` resolves through ATK's name dictionary (`tools/atk_hashes.py`, 276,087 names) to `CompatibleAttachmentSet`. Layout read off three independent HxD dumps (Tenebrae's M4A1 Scout, his Paladin, UZZI-9013's M110): `u8 0 | u64 0xF80000nn | u32 0x462172E1 | u32 count | count × (u8 0 + u64 ID)`.
  - Tenebrae's "count byte" is that `count`.
  - His "ID string `[00 ## … 00 00]`" is a Handle, and it is byte-identical to the first 9 bytes of the attachment's own file.
  - A swap overwrites one ID. An add increments `count` and inserts 9 bytes.
  - Trigger-file hashes resolve the same way: `TriggerAttachmentDBEntry`, `…_SettingPerMode`, `TriggerModeDescriptor`, `StatModulation`, `WeaponAttachmentSmithData`.
- **BuildTag `Tag` = `CRC32(TagName)`**, checked on five weapon tags (`WPN_AT_SCOPE_T5XI` = `288083099`, etc.). ATK 1.3.1 prints unknown tag names as `x<HEX>`, so text searches for "scope" fail in its exports.
- **Material-parameter BuildTables exist.** The solid-colour columns use `Pass = PropertyModifications1 (4)` and a `PropertyPath` of two nodes: a `MaterialPropertyPathNodeSolver` (template `CHR_Cloth_V2` `1439948785395`, `Mask16`), then a `TargetPropertyID` that is `CRC32(parameter name)`. Verified: `Layer2-Detail1-zColor` = `2578555680` and `Layer2-Detail4-Color` = `3910700738`. Rows carry inline `Vector4`s with `DataType 0`. Also seen: `MaterialDisabled` = `2942651674` (a vest `_CFG` turning a pouch material off), `TextureBase` = `535104481` and `BoundingVolume` = `1256993910`, all CRC32 ✓.
- **Row components can be `Reference`s.** The Index-2 `BuildTable` component in gendered rows is `Type 0x1C0000` + `FileReference` to `tag_MAL`/`tag_FEM`. This refines the 2026-09-16 "rows fill with Handles" note.
- **Gendered gear = two rows**: male `Weight 1`, `PossibleTags 6356704`, → `tag_MAL`; female `Weight 0`, `1452062881`, → `tag_FEM`. Seen on a vest, pants and a backpack. The values are literal text; the selection semantics are inferred.
- **ATK's Mesh Viewer Import Options**, read off a screenshot: Vertex Color 0–4 and UV 0–4, with 0–2 ticked by default for a modded top. Its vertex format is `Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Tex2s_Tex2s_Joint8_Col4ub`. ATK's string table carries both `COLOR_` and `_COLOR_`, consistent with jur3uk's Blender names `Col`, `_COLOR_1`, `_COLOR_2`.
- **Worn gear runs `LOD0`–`LOD4`**, from our own `.grbmod` donor analysis and the trench coat. `docs/08`, `docs/10` and `glossary.md` said `LOD3`, and are corrected. jur3uk's "all 5 LODs" was right.
- **The KB misspelled `ForceBuilTableTOCOrder`** (ATK writes `Buil`). Corrected in `buildtable-xml.md`. The 2026-08-09 entries above keep the old spelling as written.

### INFERRED (new)
- The engine attaches a row's components whether or not a column declares them, at least `GraphicObject` handles. jur3uk's column-less reticle fix (`Index="88"`), KrautFritz's `77`, the glass components `22`/`33`, and a vanilla-derived VKS table with one column but `Index="88"` in every row all work in the field.
- Forum users who see bare numbers instead of `Path`s ("my buildtables don't display like that") lack ATK's `Lists/GhostReconBreakpoint.gfl`, or are looking at mod-minted IDs (see 2026-09-09, Gate 7).
- Shadadi_'s "remove dirt" round-trip works through what ATK writes back for the three colour streams. That round-trip is not identity: Scale 2→1, Vertices 4069→4064, Bones 69→68 on the one mesh shown.
- spncryn's untested question — can an animation swap rename to `1_-_` instead of the old filename? — should be yes, by the 2026-09-16 ATK repack rule (lowest leading number per ClassID wins).
- Backpack tables put their rig at `Index 3`, which weakens the old inference that Index 3 is specifically a holster column.

### Contradictions recorded (not resolved)
- **Row without column:** "can't get in" (SamiPuma, Darmflora, Gazza) vs. "without top buildcolumn" (jur3uk). ATK compiles both.
- **New BuildRows:** forbidden (SamiPuma) vs. "duplicate the existing block" (spncryn's text). His screenshot adds a component inside the existing row.
- **Dirt:** jur3uk paints Vertex Color 0–2 black on LOD0 to make gear *take* dirt. Shadadi_ re-imports an unedited LOD0 with the same three ticked to *remove* it. They also disagree on which channel (all three, or `_COLOR_2` shared with patches) and on LOD0-only.
- Also: hoodie relinking (YMCH vs spncryn); the cause of pink textures (four explanations); hair via BuildTables vs direct mesh-ID swaps; the reticle reference mesh (`1377104419531` vs an unmodded sliced `1685318367003`); where `WI_ASR_R4C`'s SCOPES table lives; `W` in solid colours (untested).
- **MercerBlack's female HEAVYVEST skeleton line repeats the male path and ID** (`1788224495147`). It is probably a typo, and nobody in either thread noticed.

### Questions answered / opened
- **Answered — "Locate spncryn's BuildTable tutorial"** (open since 2026-08-09). It is in `#help-with-mods`, not `#mod-tutorials`.
- **Answered —** the BuildTable "second category" question. Material-parameter tables, weapon part tables, backpacks, hair CFGs and gendered rows are all now sampled.
- **Answered for the cloth lane:** the forum has **no** cloth or physics tutorial. "physics" returns 0 hits, and "cloth" matches clothing textures only.
- **Opened —** offline checks for the hub, listed in `meta/next-session.md` lane 1.
- **Opened — lane 4 lead:** Tenebrae posted the DB files converted to XML (`1423456750438191154`, 2025-10-02).

### Docs written this session
New: `docs/16-gear-colour-camo-and-dirt.md`, `reference/weapon-attachments.md`. Extended: `reference/buildtable-xml.md` (spncryn's procedures, ATK compiler checks, disagreements, field notes), `reference/hex-item-swaps.md` (variants B and C; stale open question closed), `reference/skeleton-reflex3-physics.md` (sling field precedent), `reference/community-tutorials.md` (rebuilt: 13 absorbed, 87-thread inventory, method). Corrected: `docs/08`, `docs/10`, `glossary.md` (LOD4); `README.md` (docs 15 and 16 were missing from the table; weapon page).

---

## Entry — 2026-11-30 (second) — Lane 4's write test restaged for SylDesk, and what MK1/2/3 actually change in the data

**Trigger:** the 2026-09-23 staging of lane 4's first write test (MK1 riflemen get
`Miter_Omniscience`) was for SylG5's modded, pre-update install, and was never run. The maintainer is
on SylDesk, whose patch forges the 2026-10-08 update reset. Restage it here, and, offline, take lane 4
item 3 (what the tier int scales). **Read-only on the game:** one read window, agreed with the hub
session, capped at 2 GB by a Job Object (peak 228 MB). No GRB process was running at any check. One
14 MB copy left the install: the forge-level folder's DB `.data`, to
`D:\GRB_Backups\2026-11-30_lane4-omniscience\vanilla\`. Everything after that ran on the copy.
Nothing was repacked or launched.

### VERIFIED — what SylDesk's install holds
- **The live `DataPC_patch_01.forge` is the post-update vanilla file:** 831,782,912 B, dated
  2026-10-08 05:35, SHA-256 `754F960E5E7F89E136A7400AE494CBFC596F06162BA1EFC1F3B029F9ECC98D75`. It is
  byte-identical to `D:\GRB_Backups\2026-10-09_pre-startworld\DataPC_patch_01.forge`. The 2026-10-09
  start-world restores held.
- **The forge-level unpack folder is not stale.** `Extracted\DataPC_patch_01.forge\` is the fresh
  unpack of 2026-10-09. Hashed entry by entry against the live forge, all **2,409 of 2,409** entries
  have a same-named, byte-identical file, and no other packable file is there (three parked
  `0_-_Game Bootstrap Settings.data.*.ignored` files are skipped by ATK's `IgnoredExtensions`).
  **The DB container inside it has never been unpacked**: there is no `Extracted\` under it, so
  there is no DB folder to repack.
- **The stale folder is the danger.** `Extracted\DataPC_patch_01.forge.stale-2026-07-03\` still holds
  a DB unpack: 61,848 files, 403 of them sharing the number 1 (`1_-_` / `01_-_`: the record at
  index 1 and the mod drop-ins). It lacks at least
  `SNR_Victrix_Wolves_25thAnniversary`, which the live container has. (Some other records missing from
  base, such as `TGT_Quartz_Costume_Cap_Anniversary`, are in it. They predate the update, and base
  `DataPC.forge` simply lacks them.) Directory listing only.
- **How ATK numbered that DB unpack.** 61,446 distinct numbers, 0 to 61,451 (six gaps). Only the
  number 1 is shared. `0_-_` is the container's own `DBContainerEntry` record, and
  `SC_TGT_Rifleman_Marks1` is `9638_-_`, which is also its index in today's live container. Read as
  *numbered by position* (inferred from this one folder; ATK's unpack code wasn't read).
- **The DB container** (`DBContainerEntry_0X104634F921`, id `0x104634f921`, 13,908,044 B stored, SHA-256
  `D0C9A3A7…C624`): **61,462 records** live, 61,426 in base `DataPC.forge`. Base → live: **105
  changed, all in the payload; 36 added; 0 removed.** The added ones are 25th-anniversary and Quartz
  cosmetics, cinematic choice descriptors and three store offers. SylG5's 2026-09-23 figures (61,446
  records; 390/26/6 against base) were a modded, pre-update install and don't carry over.
- **The rifleman is where 2026-09-23 found it:** `SC_TGT_Rifleman_Marks1` `0x18bdbf04bae`, type
  `0x2a1ff55d`, 463 B, identical to base. Its 45 slots resolve as on 2026-09-23, with @75 =
  `DBAICheatConfig_NoCheat` `0x1bc67bf6bd2`. It is referenced by the same 25 records (`TGT_Fighter`
  and its five variants among them). All 240 `DBSoldierConfig` records are identical to base. The
  @75 census over the 237 `SC_TGT_*` configs repeats 2026-09-23's exactly (`NoCheat` 190,
  `Miter_Omniscience` 16, …).
- **Who shares `NoCheat 0x1bc67bf6bd2`:** 193 `DBSoldierConfig` and 127 `DBCivilianConfig`
  (`0xbeee7a84` = CRC32 of the name) records, plus the container's index: the "320" of docs/14 §10.
  Its twin `0x1bc67bf6b7f` has 3 other users (type `0x6b56bde2`). Both twins and `Miter_Omniscience` are identical to base.

### VERIFIED — the staged edit
- **An ATK-style unpack of the live container, made in scratch** (`<index>_-_<name>.<ext>`, FileHeader
  + payload, with the extension ATK gave the same name in the stale folder, or the type's usual one):
  `db_patch.py --sync` → **IN SYNC**, 61,462 records reproduced in bytes, names, types, headers and
  order. So it stands in for the fresh unpack, and the unchanged tool ran on it.
- `--record` / `--repoint DBAICheatConfig_NoCheat=DBAICheatConfig_Miter_Omniscience` wrote
  `1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig` (464 B, SHA-256 `25851B6A…F540`). @75: `0x1bc67bf6bd2` →
  `0x1b513a784f3`, 5 bytes: `d2 6b bf 67 bc` → `f3 84 a7 13 b5`.
- **`--compare` of the vanilla container against that folder with the edit dropped in:** identical
  61,461, **changed 1** (`SC_TGT_Rifleman_Marks1`, 5 bytes at @75..@79), added 0, removed 0.
- Repointing back by ClassID (`…=0x1bc67bf6bd2`, needed because two records are named `NoCheat`)
  reproduces the vanilla record **byte for byte**.
- Staged in `D:\GRB_Backups\2026-11-30_lane4-omniscience\`: `edit\`, `vanilla\` (the DB `.data`),
  `SHA256SUMS.txt` (`sha256sum -c` OK), `proof\` (every run above) and `README.txt`.

### VERIFIED — what MK1/2/3 change in the data (lane 4 item 3, offline, on the copy)
- **`DBNpcGeneralConfig` is six int32 at @13..@33.** @25 is 0/1/2 on every `_MK1/2/3` record of the
  six tiered unit types (Rifleman, Heavy, Sniper, Rusher, RocketLauncher, DroneCarrier). It is 3 on
  every VIP-named record, on `Walker` and on `VIP_SamFisher`, 4 on `Rifleman_Boss` and
  `Rifleman_Wolves_Boss`, and 2 on `Miter`. Plain `Fighter`, `Officer`, `Caller_*` and the other
  Wolves and Bodark records are 0. @33 is 2 on all 62 live records except the two `…Young…` civilians (0).
- **Across the eight `SC_TGT_*` MK1/2/3 triples, tier changes only four slots:** @15 general (7
  triples), @25 health (8), @45 loot (6) and @85 weapon usage (7), plus @315 spawned-item usage on the
  drone carrier. The grenadier triple differs only at @25.
- **The per-tier health and loot records carry no different values.** `DBAILootConfig_*_MK1` vs
  `_MK3`: every byte after the ClassID is equal (both point at the same two `DBAmmoLoot` records).
  `DBNpcHealth_Rifleman_MK1` vs `_MK3` differ at @0 (the ClassID) and @13, and the Heavy pair also at
  @49. Those positions are embedded IDs, not values: the same pattern as below.
- **The values live in `WeaponUsageData_*_Marks1/2/3`** (type `0xf7c92fe4`, reached through
  `DBSoldierWeaponUsageConfig_*_Marks1/2/3` @85). Most differing bytes are sequential sub-object IDs
  (`81c7, 82c7, …` vs `0ace, 0bce, …`). The rest are float32s:
  - `ASR_Marks#_Reload`: @150 **100 → 115 → 130**, beside an unchanged 100 at @146; @1074/@1078
    **4.2–5.0 → 4.4–5.2 → 5.0–5.8**, then an unchanged 4.0.
  - `SNR_Marks#`: @129/@133 **4–6 → 3.5–5.5 → 3–5** (it falls), @137 **52 → 53 → 54**. 15, 300 and
    100 beside them are unchanged.
  - `MG_Marks#`: @150 **150 → 160 → 180**, beside an unchanged 120 at @146.
  - `STG_Marks#`: only IDs in the window read.
- **eSkreds drops scale too:** `DBLootableCurrency_eSkreds_NMEdrops_MK1/2/3` hold **15 / 20 / 30**
  at @173. No record in the DB refers to them except the container's index record (record 0, which
  lists every record).

### INFERRED
- That @25 is a rank rather than a pure tier: 0–2 for MK1–3, with 3 and 4 kept for VIPs and bosses.
  From values and names only. @33 as an age class, from the two `Young` records only.
- That the `WeaponUsageData` pairs are min–max ranges and the singles are thresholds. Plausible
  readings include burst or reload timing in seconds (4–6) and engagement distances in metres
  (100–180). **Field names are not known**; nothing here says which is which.
- That the eSkreds drop is picked outside the DB by the tier. The loot slot can't do it (identical
  across tiers), and nothing in the DB points at the tiered records. Code or another forge entry
  does, possibly keyed on @25.
- That an ATK container repack writes the container raw, so the forge's DB entry grows by ~44 MB. It
  did on SylG5 (docs/14 §6 item 7), and that install played.
- What `Miter_Omniscience` will look like in play: unchanged from 2026-09-23 (docs/14 §9).

### NOT verified / open
- **Nothing has been repacked or launched.** The steps are next-session lane 4 step 2, for SylDesk.
- That ATK's real unpack of the container matches the mimic in more than what its repack reads
  (extensions for 334 records were inferred). `--sync` after the real unpack settles it, and is step 3.
- What the engine reads the tier int for (accuracy, damage, perception) is outside the data.

### VERIFIED — the new folder check, and the shared folder (second window, same day)
- **`forge_inspect.py --folder` against a 10-entry forge with planted faults** (on `D:`) caught all
  four: a flipped byte, a missing file, a stray `.data`, and an `.ignored` file it rightly skipped.
- **Against the live forge** (a second read window agreed with the hub; GRB check first, 2 GB
  cap): `DataPC_patch_01.forge` ↔ `Extracted\DataPC_patch_01.forge\` → **IN SYNC, 2,409 of 2,409,
  exit 0**, 28 MB peak. It agrees with the hand-written check of the first window.
- **The three `0_-_Game Bootstrap Settings.data.*.ignored` files** in that folder (32,298,687–688 B,
  2026-10-09) are byte-identical to `control_`, `control-fixed_` and
  `ghost-fixed_2048_Game Bootstrap Settings.data` in `D:\GRB_Backups\2026-10-09_pre-startworld\`.
  Lane 2A read ATK 1.3.1's `ForgeFile.Serialize` the same day and found the forge repack packs only
  top-level files with whitelisted extensions, so they are never packed. Lane 4's steps move them to
  `…\2026-10-09_pre-startworld\from-unpack-folder\` anyway, at the hub's request. The move is silent
  if they are already gone.
- **Lane 2A's STEP 1 repacks the same forge from the same folder.** Lane 4's steps now start and end
  on the same three checks: `--folder` IN SYNC, forge `754F960E…`, and the DB `.data` `D0C9A3A7…`
  (start only). The undo is a byte copy-back, not an ATK repack, so the forge hash returns exactly.
- `--folder` is stricter than ATK: it counts any top-level file outside `IgnoredExtensions`, while
  ATK's forge repack takes only the whitelist. A stray non-whitelisted file makes it report NOT IN
  SYNC although a repack would skip that file. Stated in its docstring.

### Tooling
- [`../tools/db_patch.py`](../tools/db_patch.py): `--compare` takes an unpack folder on either side,
  read as the records ATK's container repack would pack. `--compare <forge> <folder>` predicts a
  repack before it runs. The docstring's "verified on this install" now says SylG5.
- [`../tools/forge_inspect.py`](../tools/forge_inspect.py): `--folder <dir>` checks ATK's forge-level
  unpack folder against the forge, entry by entry, by bytes. It streams one entry and one file at a
  time, exits 1 when out of sync, and skips ATK's ignored extensions. It is a byte check, not a
  replay of `ForgeFile.Serialize`.
- [`next-session.md`](next-session.md): lane 4 step 2 rewritten for SylDesk (the SylG5 steps are
  retired), item 3 answered in the data, a callout, and a line under "On repacking".

### Method note
**Check the folder before believing it is stale.** The brief said SylDesk's unpack folders were
stale. The forge-level one turned out byte-perfect, and the real gap was one level down: a DB
container that was never unpacked. Hashing the folder against the forge turned "redo everything in
ATK" into one unpack and two commands.

---

## Entry — 2026-11-30 (third) — Lane 2A unblocked: the cloth `.data` writer is byte-exact on vanilla, §4356 is answered, and STEP 1 is staged

**Trigger:** the FTC hub's lane 2A card. The 2026-11-29 encoder entry found `clothwrap.py`'s `.data`
writer aborting on every input, which blocked STEP 1 and the encoder's first in-game test. A work
session on its own branch. **Read-only towards the GRB install.** Development ran on the existing
`Extracted\DataPC.forge\` copies (files, not forges). The forge reads below were made after the
hub's go, read-only and under a 1 GB Job Object cap. Nothing was written to the install, ATK's GUI
was not run, nothing was repacked or launched. The staged files sit in
`D:\GRB_Backups\2026-11-30_lane2a\`.

### VERIFIED — why the writer broke, and the fix
- **The cause is the one the task guessed.** `write_data` read `len` and `nameLen` from the files
  block, spliced the new resource in **at the FileHeader byte**, and compared its length with `len`.
  Since 2026-10-08, `motioncloth.load_resource_payload` returns the resource **with** its 1-byte
  FileHeader (what an ATK-unpacked `.Cloth` file holds). So every input was `len + 1` bytes, and the
  writer aborted on its own same-size check, `133337 != 133336` on Walker. It is the byte
  `data_inspect.walk()` learned to skip on 2026-09-16; the writer never did. Read from the code.
- **The new writer** (`clothwrap.rebuild_container`) walks the container with `data_inspect.walk()`.
  It refuses an incomplete walk or a metadata table that disagrees with it. It rebuilds the Cloth
  resource's frame with the new `len` and its metadata row with the new `recordSize`, and copies
  every other frame and row byte for byte. It recompresses both blocks and reads the result back
  before writing. The resource may change length. The 2026-10-09 header fix (`32768, 32768`) is
  kept. A cloth container's metadata row `recordSize` is the whole frame,
  `12 + nameLen + FileHeader + len`, in all three rows of both kilt containers (as the 2026-09-16
  census found for every container).

### VERIFIED — Ubisoft's compression rule, which makes a vanilla round trip byte-exact
- **Every compressed block in vanilla is Oodle Mermaid at level 1 (SuperFast), byte for byte:**
  1,610 of 1,610 compressed blocks in 461 vanilla containers from `Extracted\DataPC.forge\` (all
  the cloth containers plus 400 picked at random). On the male kilt's 15 blocks, levels 2–4
  reproduce 1 each and levels 5–9 none. The other compressor ids tried (8, 10, 11, 13), at any
  level, match at most the 2 raw blocks. Level 1 reproduces all 15. The old writer used level 4.
- **A block is stored raw unless SuperFast shrinks it by at least 10 %.** Over those 2,378 blocks,
  the highest SuperFast ratio Ubisoft compressed is **0.89996**, and the lowest it left raw is
  **0.90143**. `Cloth_FTP_Kilt`'s block 10 shows the rule: SuperFast saves 6 % (30,797 of
  32,768 B), and Ubisoft stored it raw. Encoded as `10·n < 9·len`.
- **So an unchanged vanilla cloth `.data` comes out of the writer identical to the input file.**
  `clothwrap.py --selftest` runs five cases on each file:
  - identity;
  - a same-size gravity edit, re-read, then the original packed back;
  - four resizes of the Cloth resource (+1, +3, +32,769 and −5 bytes), each re-read, then the
    original packed back into the resized container.

  Every case must end on the input file byte for byte. On **all 61 `*cloth*` containers** under
  `Extracted\DataPC.forge\` it passes **361 of 361** (61 identity, 56 gravity, 244 resize). On the
  four kilt containers read straight out of the live base forges, both families, it passes 24 of 24.
- *Not shown:* that GRB loads a container written at level 1 rather than 4. It is the level of every
  vanilla block, and a level-4 container already reached a live world on 2026-10-10.

### VERIFIED — §4356 `ClothDefinition` and §4414 (parked lead 8)
Field map from ATK's `ClothDefinition.Read` (decompiled, `ilspycmd -t`). The section is 40 B in GRB
(108 of 108 bodies here):

| byte | field | byte | field |
| ---: | --- | ---: | --- |
| 0–8 | Structural, Shearing, Bending, BackStop, MaxDistance, Blend, CollisionAgainstPrimitive, VerticesNormals, **Wind** | 24 | **`MeshMappingsCount`** (sbyte) |
| 9 | a legacy byte ATK only uses when `MeshMappingsCount` is −1 | 25–28 | ClothOnGPU, Lod, StretchingConstraintsAttachedPointsCount, RigidGroups |
| 10, 12 | skipped by ATK | 29 | MeshMappingTangentSpace |
| 11 | Stretching | 30–32 | PermanentlyAttachedVertices, CollisionWithStrands, Clustering |
| 13–19 | RayCast, ContinuousCollision, CollisionAgainstDeformableMesh, CollisionAgainstCloth, Tearing, AdditionalVerticesForCollision, RegisteredColliders | 33–36 | ClusteringGridResolution (f32) |
| 20–23 | ResolutionForAdditionalVertices (f32) | 37–39 | StripsUntwisting, MappingOnGPU, ContactPointsForCollisions |

Measured over **108 bodies in the 56 cloths** among those 61 containers (80 with §4414, 28 without):
- **No §4356 byte separates bodies with §4414 from bodies without.** Every value the 28 bodies
  without §4414 take also occurs among the 80 with it.
- **Five cloths carry §4414 in one LOD and not the other, under byte-identical §4356:** ArcturusWarrior
  JacketBody2 (and its `_ForHeavyVest` copy), `TP_WalkerCoat_Cloth`, SnowWoods GhillieHood and
  GhillieBody. In the other two such cloths, the LODs' §4356 differ only in bytes unrelated to the
  mapping:
  - TopSniper Ghillie: `MeshMappingsCount` 3 vs 2;
  - Blake's TrenchBelt MISSION: three collision bits.
- **`MeshMappingsCount` equals the number of §4374 mapping groups in 108 of 108 bodies**
  (3 ↔ 3: 27, 2 ↔ 2: 77, 1 ↔ 1: 4). **This is the flag↔section agreement that exists.** It also
  explains Ubisoft's Bodark rebind: Blake → Bodark changes §4356 in byte 24 only, 3 → 1, the two LOD
  groups it dropped. Both carry §4414.
- **So `clothbind.py bind` needs no flag change when it adds or removes §4414.** It never adds or
  removes a mapping group. It now refuses to write a body whose `MeshMappingsCount` disagrees with its
  group count (`definition_problems`). That check flags 0 of the 108 vanilla bodies.
- This supersedes the open question in `reference/cloth-section-types.md` §4395 ("why the count
  exceeds the enabled-slot total"). `MeshMappingsCount` counts §4374 groups, the render mapping plus
  each LOD↔LOD mapping. §4395 enables slots, and its relation to the count stays as recorded.
- **Two more flags checked against the sections, same 108 bodies:**
  - `UseAdditionalVerticesForCollision` (byte 18) is set exactly when §4561–4565 are present, both
    ways (20 set, 88 not).
  - `UseWind` (byte 8) does **not** gate §4397: `ClothPropertiesWind` is in all 108 bodies,
    including the 16 with the flag off. That corrects `docs/11`'s example "`UseWind=true` implies a
    §4397", which was never measured and holds only vacuously.

### VERIFIED — `--gravity` edited one of four copies
- **Each body stores its gravity four times:** §4357 (`ClothProperties`, a `Vector3` at offset 2 per
  ATK's `ClothProperties.Read`) twice, and §4398 (`ClothPropertiesGravity`) twice. In **all 108**
  vanilla bodies the four are equal. Both kilts carry `(0, 0, −10)` in all four.
- `clothwrap.set_gravity` used `body.find(4398)`, which returns the **first** §4398 only. So every
  gravity edit this tool made changed one copy of four, a state no vanilla cloth is in. It now sets
  all four. On the male kilt, `(0,0,+10)` changes exactly 8 bytes: the sign byte of eight
  `−10.0f`.
- *Inferred:* the July in-game gravity nulls carry this confound as well as the forge shadow and the
  header bug, **if** they were made with this function. The July entries say "staging/edit/verify
  scripts" in a scratchpad, so which code made them is not recorded.

### VERIFIED — the kilt pair, as STEP 1 and the encoder test use it
| cloth | ClassID | LOD0 binds | LOD1 binds | sim / render / bound |
| --- | --- | --- | --- | --- |
| `Cloth_0X193A6210EB9` (male; `TP_PANT_Kilt` row Index 8) | `1733659004601` | `TP_Pants_Tactical_Kilt_LOD0` `0x193A62102EB` | `…_LOD1` `0x193A62103D0` | LOD0 262 / 6,727 / 6,098; LOD1 79 / 3,954 / 3,701 |
| `Cloth_FTP_Kilt` (female) | `1733659031182` | `FTP_Pants_Tactical_Kilt_LOD0` `0x193A6212BC4` | `…_LOD1` `0x193A6212C1F` | LOD0 262 / 6,846 / 6,395; LOD1 120 / 4,071 / 2,395 |

Each container holds three resources: the Cloth, a 192-byte `SoftBodySettings` and a 1,871-byte
`LiteRagdoll` (`TP_/FTP_Pants_Tactical_Kilt_Ragdoll`). All four LODs carry §4414 and
`MeshMappingsCount` 2.

### VERIFIED — where the kilt cloths live after the 2026-10-08 update (SylDesk, read-only)
The hub gave a go for index scans of six forges, 8 entry extracts, two streaming hashes and four
table-145 reads. Each ran alone, under a 1 GB Job Object cap, after a check that no GRB process was
running.
- **Neither live patch forge holds a kilt cloth.** Both sit in base `DataPC.forge` (positions 34793 /
  34800, ClassIDs as the table above) and base `DataPC_TGT_WorldMap_Bootstrap_Split.forge` (9171 /
  9178), and in no patch forge. Bodark's cloth (`2055393899463`) is in all four, as the 2026-07-03
  shadow study found. The kilt meshes are only in base `DataPC_Resources.forge` (positions 89766,
  4412, 89769, 4423, the same as the old unpack). The Resources patch (1,437 entries) has none.
- **The two base copies of each kilt cloth are not identical.** The container framing, the
  `SoftBodySettings` and the `LiteRagdoll` match. In the Cloth resource, at equal length, exactly
  **2 bytes** differ, both in its object header before the first ClothPackage (offsets in the
  `.Cloth`, FileHeader included):

  | offset | DataPC | Bootstrap_Split | position |
  | ---: | :---: | :---: | --- |
  | 18 | `00` | `04` | just before the u64 ID of the cloth's `SoftBodySettings` |
  | 31 | `01` | `00` | just before `01 04` + the u64 ID of the garment's `LODSelector` |

  Every section, the mapping and the paint are identical. The meaning of the two bytes is not
  decoded.
- **Ubisoft's two-forge cloth override keeps each family's bytes.** Bodark's cloth, read from the
  unpack folders, has `00`/`01` in `Extracted\DataPC.forge\` and `Extracted\DataPC_patch_01.forge\`,
  and `04`/`00` in `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\`. *Caveat:* the
  last folder is the stale 2025-10-23 unpack, though its Bodark file has the live entry's size,
  81,662 B. The hub reports the `DataPC_patch_01` unpack is in sync with the live forge.
- **Table 145.** Each kilt cloth has a 15-byte record in **both** base tables, identical across
  them: `u16 0 | u16 1 | u64 <its LODSelector> | 04 00 00`. The LODSelectors are
  `TP_Pants_Tactical_Kilt` `0x193A62102E9` and `FTP_Pants_Tactical_Kilt` `0x193A6212BC2`. **Neither
  patch table has them.** Bodark's cloth has the same shape of record, pointing at
  `TP_Top_Bodark_Trench` (`0x1DE8F05F303`), byte-identical in all four tables. The tables:

  | forge | records | wrapped table size |
  | --- | ---: | ---: |
  | `DataPC.forge` | 48,705 | 581,208 B |
  | `DataPC_patch_01` | 2,407 | 157,240 B |
  | `Bootstrap_Split` | 15,616 | 164,347 B |
  | `Bootstrap_Split_patch_01` | 113 | 4,173 B |

  Each is the forge's entry count minus the two sidecars, and each closes exactly.
- **Hashes, 2026-11-30.**
  - `DataPC_patch_01.forge`: 831,782,912 B, SHA-256
    `754f960e5e7f89e136a7400ae494cbfc596f06162ba1efc1f3b029f9ecc98d75`, the value lane 4 reports
    for the 2026-10-09 vanilla backup.
  - `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge`: 42,663,936 B,
    `fdc8ef0177ad7afa678e27c355848ad5d9ed7f45bd7324039bce016cb6fb84cc`.

  Both are dated 2026-10-08 05:35.
- **The unpack folders.**
  - `Extracted\DataPC_patch_01.forge\` matches the live forge (its PrefetchInfo equals the live
    table byte for byte). It also holds three 32 MB `0_-_Game Bootstrap Settings.data.*.ignored`
    files from 2026-10-09. They are rebuilt variants of entry 0x800 (the 2026-10-09 controls and the
    Ghost Room start world), all numbered `0_-_` like the real entry.
  - **`Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` is stale.** Its files date from
    2025-10-23, and its PrefetchInfo is 4,135 B against the live 4,173 B. It still holds July's
    `90001_-_Cloth_FTP_Kilt.data` and `90002_-_Cloth_0X193A6210EB9.data`, written with the `0`
    header. A repack from that folder would put them back in.
- **What ATK's forge repack packs** (`ForgeFile.Serialize`, ATK 1.3.1, decompiled with `ilspycmd -t`):
  - only the folder's **top-level** files (`GetFiles("*.*")`, no recursion);
  - and of those, only the ones ending in `.data`, `.metafile`, `.prefetchinfo`, `.193`, `.4090`,
    `.4088`, `.rawmip`, `.deletedfilesmanifest` or `.prefetchingmanifest`, case-insensitive;
  - ordered by the integer before `_-_`.

  So the three `.ignored` files and the `Backups\` / `Extracted\` subfolders are never packed. July's
  `90001`/`90002` `.data` files are.

### VERIFIED — STEP 1 and the encoder test, built and checked offline (not run)
`D:\GRB_Backups\2026-11-30_lane2a\`:
- `source\`: the 8 extracted containers, byte for byte as they sit in the live forges, and the four
  145 tables.
- `S1_gravity\`, `E1_encoder\`, `C0_vanilla\` (the control: the vanilla containers under the
  drop-in names), `prefetch\`: the test files.
- `build\`: `build_lane2a.py`, which rebuilds every test file from `source\` with the repo tools'
  own CLIs and logs each command (a second run reproduced every file byte for byte), and
  `verify_lane2a.py`.
- `README.md` with the keyboard steps, and `SHA256SUMS.txt`, which covers 38 files.
- **The steps start and end on IN SYNC folders**, at the hub's request: lane 4 repacks
  `DataPC_patch_01` from the same unpack folder.
  - Each test is "put in", repack, launch, "take out".
  - "Take out" restores both forges, deletes the two cloths, and copies the vanilla PrefetchInfo
    back from `source\prefetch\`, checking its hash.
  - `forge_inspect.py --folder` (lane 4's check) is the bookend at both ends, and also the
    landing check after a repack.
  - Both blocks were dry-run on a mock install in a scratch folder. The folders came back identical,
    and the undo hashes match.

- **S1 (STEP 1):** both kilt cloths with gravity `(0,0,−10)` → `(0,0,+10)` in all 8 places per cloth,
  one build per family, from that family's base copy. Each differs from its source in exactly **8
  bytes** (the sign bytes).
- **E1 (the encoder's first in-game test):** both kilt cloths with LOD0, then LOD1, re-encoded from
  their own meshes (`clothbind.py bind --bind donor`) and packed with `clothwrap.py --pack`. One
  build per family. Every length is unchanged.

  | cloth | LOD | position median (max) | normal / tangent / binormal |
  | --- | --- | --- | --- |
  | male | 0 | 0.208 mm (0.50) | 0.51 / 0.41 / 0.40° |
  | male | 1 | 0.263 mm (0.78) | 0.33 / 0.31 / 0.28° |
  | female | 0 | 0.471 mm (1.92) | 0.54 / 0.40 / 0.37° |
  | female | 1 | 0.391 mm (27.75) | 0.89 / 0.50 / 0.30° |

  Rebuilt from the cage against the real meshes. The female LOD1 maximum is the one vertex the range
  guard clamps (the 2026-11-29 entry's vertex; Ubisoft's record for it is 18.3 mm off). 167,289 bytes
  of the male cloth and 154,224 of the female differ from vanilla, **all inside the mapping block or
  its body sections**.
- **Prefetch:** each patch forge's live table with the two kilt records copied in from its own base
  forge (`prefetch_write.py`): 2,407 → 2,409 and 113 → 115 records. Every existing record is
  byte-identical.
- **`verify_lane2a.py`: 134 of 134 checks pass.** Among them:
  - `C0_vanilla` is the source byte for byte, and the writer rebuilds each vanilla source exactly;
  - container framing and the 32768 size fields;
  - the metadata table matching the walk;
  - `SoftBodySettings` and `LiteRagdoll` byte-identical to vanilla;
  - the family header bytes kept;
  - section order and sizes identical to vanilla;
  - §4356 = §4374 group count;
  - each E1 mapping re-reading 11/11 with vanilla's table and tail;
  - the writer re-creating every staged file exactly from its own resource.

### INFERRED
- **A cloth override needs its prefetch record, as a world cell's does.** That is shown only for world
  cells (2026-10-10, W2a/W2b). Ubisoft gives every patch entry one, Bodark's two-forge cloth
  override included, so the staging does too. C0 in the README separates "override path refused"
  from "edit refused" if S1a hangs.
- **July's both-forge staging carried one family's header bytes into the other forge.** The
  2026-07-09 entry calls the two folders' files "byte-identical pairs". So one of them held the other
  family's bytes 18/31, a state Ubisoft's Bodark override avoids. Whether the game minds is unknown.
- Bytes 18 and 31 read like a reference-kind byte and a flag in the cloth's object header, set
  differently when each family's forge was built. Not decoded.

### NOT verified / open
- **Nothing was launched.** Whether GRB loads a cloth container compressed at SuperFast, a cloth as a
  new patch entry with its prefetch record, the gravity edit, or our encoder's mapping: all of it is
  STEP 1 / E1, at the keyboard.
- Which family's copy the game reads (S1b answers it).
- ~~Whether ATK's repack picks up the `*.ignored` files in the `DataPC_patch_01` unpack folder.~~
  Answered above from ATK's source: it doesn't.
- `forge_inspect.py --folder` is lane 4's addition, not on this branch. The README's bookends need it
  merged first.
- The Bodark Bootstrap-patch comparison used the stale unpack, not the live entry.
- `clothwrap --diagnostic` changes the tail block's cage indices but not §4393's triangle per
  record. A collapse test built with it may show nothing even if the mapping is read (noted at
  parked lead 3).

### Tooling
- [`../tools/clothwrap.py`](../tools/clothwrap.py):
  - the `.data` writer rewritten: `rebuild_container`, any length, Mermaid SuperFast with Ubisoft's
    10 % rule, read back before writing;
  - `--pack <.Cloth>`;
  - `--selftest <vanilla .data …>`;
  - `set_gravity` now sets all four copies.
- [`../tools/clothbind.py`](../tools/clothbind.py):
  - `--oodle`, for donors and meshes outside the game folder;
  - `definition_problems()`, which makes `bind` refuse a body whose `MeshMappingsCount` ≠ its §4374
    group count.
- [`../tools/atk_bridge.py`](../tools/atk_bridge.py): `resources` / `read_typed` / `read_mesh` take
  an optional `oodle_dll`.
- `reference/cloth-section-types.md` (§4356, §4395, §4398), `docs/11-cloth-and-physics.md`
  (`ClothDefinition` agreement, measured), `tools/README.md`, `meta/next-session.md` (STEP 1 staged,
  parked leads 3 and 8).

### Method note
`data_inspect.walk()` was the right base for the writer. The container format now lives in one
reader and one writer. Testing the writer **against Ubisoft's own files** found the compression
rule. Comparing the two base copies before building found the family bytes. Reading table 145
before staging found the missing records. None of the three shows up when you check a tool only
against itself.

---

## Entry — 2026-11-30 (fourth) — A reader audit: what a stranger was told after the log had moved on

**Trigger:** the FTC hub's card, at the maintainer's request: audit the whole reader-facing KB as a
stranger would meet it — correct, current, clear — fix what is wrong on a branch, and bring back what
needs the maintainer's judgement. Done with subagents, as asked: nine read-only auditors, one per area
(root + docs 01–07; authoring docs; cloth; skeleton/Reflex3; AI DB + runtime + items; general
reference + crowdfunds; `tools/README.md` in two halves with the tools' docstrings and argument
parsing; `meta/next-session.md`). Each got a shared brief with a ledger of 30 known corrections and
their log entries. Every finding was cross-checked by this session against the log or the code before
anything changed; the fixes are this session's. **Read-only towards both installs**: no forge was
read, nothing was repacked or launched. Scope: `README.md`, `CLAUDE.md`, `AGENTS.md`, `docs/`,
`reference/`, `examples/`, `tools/README.md` and the tools' docstrings and help text,
`meta/next-session.md` and `meta/project-goal.md`. No earlier entry of this log was edited.

### What was checked
- Every reader-facing claim against the latest entries (2026-11-29 to this one's siblings), and the
  30 known supersessions (two-bone → four-influence; trench coat = cloth; LiteRagdoll withdrawn; the
  2026-09-16 walker; 61,462 records; the fixed writer; samFisher; LOD4; `Buil`; the copy-once
  `Backups\`; the raw-block and single-patch-hang results; and so on).
- Verified/inferred labels; every relative link and `#anchor` (a checker over all 743 relative
  links); every tool a page names; every command line against the tool's own argument handling.
- Numbers repeated across pages; machine attribution of every "this install" claim; undefined
  jargon and navigation; pseudonymity; back-up-first wording on every forge-touching procedure.

### VERIFIED — found on the way (new)
- **One anchor was broken on GitHub:** `next-session.md` linked `docs/16`'s emoji heading without
  the heading's invisible U+FE0F. All other 742 relative links resolve.
- **The Releases `.exe` builds predate the fixes:** tags `data-inspector-v1.0` (2026-06-30),
  `forge-inspector-v1.0` (2026-06-30) and `cloth-inspector-v1.1` (2026-07-01). `data-inspector-v1.0`
  does not contain `32ce9a7` (the 2026-09-16 walker fix), so it misreads every multi-resource
  container. README now says so; rebuilding is the maintainer's call.
- **Three documented commands fail as shown.** `skeleton_reflex.py <install folder>` starts its
  Oodle search one folder *above* a folder argument (`data_inspect.find_oodle` takes the dirname
  first), so the README's first command printed "no Oodle DLL found" (read from the code; an
  auditor confirmed it on a mock folder). `data_inspect.py *.data` is not expanded by cmd or
  PowerShell. `tbf_patch.py … --shift -5005.068,…` and `grw_cell.py`'s docstring `--anchor -4651.07,…`
  are read by argparse as flags; the `=` form works. The docs now show working forms; the code was
  not changed.
- **The panel commit is pushed.** `22f887b` (2026-11-29) is on `t1-crowdfunds`' `main` and
  `origin/main`, and `main` matches origin (read 2026-11-30, `git branch -a --contains`). The
  2026-11-29 hand-over and `next-session.md` called it unpushed.
- `examples/poncho-rig/README.md`'s rebuild could not work as written: `make_spec.py` has no
  `--oodle`, the one-liner imported `tools` from the current folder, and Windows PowerShell 5.1's `>`
  writes UTF-16 while `skeleton_bones.py` and `reflex3_write.py` read the spec as UTF-8.
- `reference/community-tutorials.md` gave spncryn's thread as `1323432648311570573`; every other page
  and the 2026-11-30 entry give `1328500299387900066`. The first number has no provenance here
  (possibly the channel's ID); the page now uses the second.

### ⚠️ CORRECTIONS (to pages, each against its source)
1. **`WI_` / `WG_` were the wrong way round** in `docs/08`, the glossary and the USP case study
   (inferred 2026-06-30 as item/inventory vs gameplay/world). Field reports already absorbed in
   `reference/weapon-attachments.md` (2026-10-06, 2026-11-30): `WI_` is the in-world weapon, `WG_`
   the gunsmith model. Corrected and labelled field-reported. The "three forges" layer names that
   rest on the old reading are left for the maintainer (below).
2. **Pseudonymity.** `next-session.md` mapped Modder S and Modder R to real handles;
   `crowdfund-history.md` carried Modder O's display name and a short form, a nickname for Modder B
   in a quote, a handle fragment beside Modder L's debut, and a nickname for Modder N in a quoted
   title. All
   redacted to the labels. Practitioners in the tutorial pages keep their public handles.
3. **`docs/11` and `reference/cloth-section-types.md`** still described the July binding model in
   places ("fails to bind and is dropped", "the rebind isn't solved", "worth building an encoder").
   Now: the mapping is decoded (2026-09-18) and encoded (2026-11-29), nothing written has been loaded
   (STEP 1, E1 staged). The gravity nulls carry three confounds (forge shadow 2026-07-03, header bug
   2026-10-09 fourth, single-copy edits 2026-11-30 third). §4395 does **not** "enable render
   mappings only": 27 bodies enable two slots and every body has one render mapping (2026-09-18 and
   the page's own table). Cloth containers hold three resources, not one (2026-09-16).
4. **The raw-block rule** ("a raw `.data` crashes GRB", 2026-07-02, presented as verified in docs 02,
   04, 07, 11, mod-anatomy and clothwrap's docstring) is kept as history and narrowed everywhere:
   suspect since 2026-10-09 (fourth), contradicted for the DB container (2026-09-16), and vanilla
   stores blocks raw below a 10 % saving (2026-11-30 third). The "single-patch override hangs" rule
   gets the same caveat in docs 06, 07, the glossary, forge-inventory, mod-anatomy and the case study.
5. **ATK's `Backups\`** was called "your safety net" (CLAUDE.md, docs 04, 07) or "the pristine
   original" (docs/14, tools README). It is copy-once, so it holds the oldest state: the 2023
   originals on SylG5, a 2025-10-20 pre-update copy on SylDesk (2026-09-23; 2026-11-29 second).
   Back-up-first callouts added to the procedures that lacked one (docs 09, 10, 11, 12, 16;
   buildtable-xml, hex-item-swaps, weapon-attachments, mod-anatomy, skeleton-reflex3-physics, tools).
6. **Machine and version.** Many "this install" / "live" numbers were SylG5's modded, pre-update
   install (61,446 records, a raw 57.7 MB container, 124 Sling Positions overrides, the 2026-09-16
   Fear the Radio reads, 1.63 GB / 36.9 GB forges) or SylDesk's pre-update one (the 2026-06-30
   forge sizes). Each now names its machine; SylDesk's post-update figures sit beside them.
7. **Numbers:** six hair strands, not seven (6×4 + 2×2 = 28, `reflex3-chain-templates`); 19–62 KB
   blobs and 63 new-ID rigs (`install-edit-classes`, its own table); `DBDroid*` 23 types / 266 (the
   page gave 19/186, which is `DBAutonomousElement*`); the sound-detection runs are 10 ×8, 25 ×7,
   100 ×7 (2026-09-16); 777 of 1,012 fixed-size types (`db_inspect.py`); 98.8 % triangle agreement
   (`clothbind.py` said 99.4–99.9 %); Snake Eater's public count 59 (2026-08-30); System 1 is 23
   distinct crowdfunds; Flash Point was Modder O's fifth; the backpack container is
   `26_-_TP_BackPacks_Bivouac` (2026-08-09 listing); 27 forges, not ~25.
8. **The `0X…` suffix** in `DBContainerEntry_0X104634F921` is the entry's own ID, not an unresolved
   name hash (`resource-types`, `hex-item-swaps`): the kilt's `Cloth_0X193A6210EB9` is ClassID
   `1733659004601` = `0x193A6210EB9`.
9. **Up axis and UV counts** (`docs/10`, `docs/13`, Blender README): ATK's importer takes GLB
   coordinates raw and GRB mesh space is z-up (2026-11-29 second), while the add-on exports +Y Up and
   the whole scene; "up to 5 UV sets" is ATK's padded GLB, a GRB mesh keeps at most 4 (2026-09-09).
   The Blender README's `Col4ub` callout gained its 2026-09-09 correction.

### INFERRED
- **ATK's "820,037-name dictionary" is most likely 820,037 hash entries over the same 276,087 names.**
  The 2026-08-14 (fifth) entry read in `HashedData.CheckStrings` that ATK keys every line under three
  CRC32s (as written, lower- and upper-case); 276,087 × 3 = 828,261, and names whose cases coincide
  collapse. The 2026-09-01 entry's "~3× what we extract … our extractor is getting well under half"
  is therefore probably a misreading. Not verified: counting the dictionary's distinct *values* in a
  live ATK would settle it. Pages now say "entries", labelled inferred.

### Left alone, for the maintainer
Recorded in the audit's report to the hub (a list with file:line and why), among them: whether to
restructure `next-session.md` further (a *Start here* block was added; the 450 lines of dated
callouts stay); the "three forges" layer names; `GRB-Installed-Mods.md` (unlinked, unattributed);
rebuilding the Releases `.exe`s; Modder A's raw Discord id in `crowdfund-history`; two mentions of
Modder O's display name in this log (lines 1384 and 1589, history, not edited); re-identification through crowdfund
titles; and several unresolved number conflicts the files can't settle.

### Code left as follow-ups (not changed here)
`skeleton_reflex.py`'s folder Oodle search; `atk_bridge.summarize`'s fixed byte-28 influence count
(stride-48 meshes, the same bug class as the 2026-11-29 `--donor` fix); `rebind_check --oodle` not
reaching the donor read; `reflex3_write.py` still compressing at level 4; `--help` handling in the
hand-rolled CLIs; Joint8 donors in `rebind_check`; the add-on's `bl_info` minimum version.

### Files
Nine commits on the audit branch, one per area: AI DB and runtime; skeleton and Reflex3; cloth; entry
points, core docs and glossary; authoring and examples; reference and crowdfunds; tools; next-session;
and this entry. Nothing outside the repo was written except the session's own scratch files.

---

## Entry — 2026-12-01 — The reader audit's code follow-ups: tool fixes, a link checker, an export default that was right, and colours Blender stopped exporting

**Trigger:** the FTC hub's tool-fixes card. The 2026-11-30 (fourth) reader audit left eight code
follow-ups. The maintainer accepted the hub's recommendation to do them, holding two back:
`reflex3_write`'s level-1 compressor port waits for lane 2B's in-game runs, and the `.exe` releases
wait for the merge. Neither was touched. Structure and fact-check work ran in parallel sessions. One
more fix came in mid-session: the fact-check session traced lost vertex colours in Blender 5.2.1's
GLB export, and the hub routed the fix here. Real-file reads ran on SylDesk in one window the hub
granted, one job at a time, each under a Windows Job Object memory cap (1–1.5 GB).

### VERIFIED — ATK's GLB exporter writes the frame its importer reads, so +Y Up is right for donor work
- **Source:** ATK 1.3.1 `AnvilGLTF`, decompiled with `ilspycmd -t` from SylDesk's
  `E:\Anvil Toolkit\AnvilToolkit.dll`. `ToGLTFS4`/`ToGLTFS8` write each vertex's `Position.ToVec3`
  unchanged, and the mesh node's only transform is `CreateScale(Mesh.Scale)`. `MeshFromGLTF` reads
  the `POSITION` accessor unchanged and takes only the scale back from the node. The 2026-11-29
  (second) finding ("the importer takes GLB coordinates raw") now holds in both directions, and
  `docs/13`'s *inferred* note is settled.
- **Blender 5.2.1 LTS and 5.3.0, headless:** a GLB imported and exported again with +Y Up keeps
  every accessor position. With +Y Up off, `(0, 0.3, 2)` comes back as `(0, −2, 0.3)`.
- **So:** a mesh lined up with a donor imported from ATK's GLB needs +Y Up. That covers the
  add-on's own transfer and `grbblend transfer-weights`, which goes GLB in, GLB out. A mesh modelled
  upright in GRB's frame needs +Y Up off; `placeholder_poncho.py` already exports that way. The
  audit asked whether +Y Up was a wrong default. It isn't, and flipping it would turn every transfer
  output 90°.
- **Selection:** glTF's *Selected Objects*, with only a skinned mesh selected, writes the mesh with
  **no skin** (`skins: 0`). With the armature also selected, it writes one skin and leaves the
  unselected donor out.
- **Changed:** the defaults stay (+Y Up, whole scene). The add-on's *Export GLB for ATK* now offers
  both in the file dialog: *+Y Up*, and *Selected only*. *Selected only* also selects the armatures
  the selected meshes are skinned to (through the modifier or the parent), then restores the
  selection. Tested on both Blenders: whole scene writes `Donor`+`New` with 1 skin; selected only
  writes `New` with 1 skin and deselects the rig again. Add-on version 1.1.0.

### VERIFIED — a GRB mesh keeps at most 4 UV sets (ATK source)
`MeshFromGLTF` reads `TEXCOORD_0..4`. Its `GhostReconBreakpoint` write-prep branch then nulls
`TEXCOORD_4`, `Color3` and `Color4` on vertex 0 before the format lookup, as `docs/10` says. The
add-on's `MAX_UV_SETS` is now 4. ATK's GLB export pads every mesh to 5, so the panel shows a fifth
set as *info* ("GRB keeps 4"); 0 sets, or more than 5, are errors. The bridge's `inspect` keeps its
> 5 threshold but no longer claims "GRB meshes carry up to 5".

### VERIFIED — Blender 4.2+ glTF export lost GRB's vertex colours; fixed
- **Cause** (traced by the fact-check session, full table in the [2026-12-01 (second)](#fact-check-2026-12-01) entry;
  reproduced here): the exporter no longer has
  `export_colors`, so the bridge's `op_kwargs` dropped it without a word. The new defaults,
  `export_vertex_color='MATERIAL'` and `export_all_vertex_colors=True`, write fake white sets in
  front of the real ones. ATK's `GetVertexColor(n)` looks for `COLOR_n`, then `COL.00n`, then
  `_COLOR_n`, then `_COL.00n` (decompiled), so it read the white sets.
- **Reproduced on 5.2.1:** a triangle carrying three mid-range colour sets, imported from an
  ATK-shaped GLB (`COLOR_0..2`), and exported through both the bridge and the add-on. ATK's lookup
  finds white, white, then set 2. With a material it finds white ×3, with set 2 pushed to slot 3.
  The first two sets never reach the file. No combination of the exporter's own colour options
  gives all three in order. *Active* with *all* off and *Attributes* on works only when the other
  sets' names start with `_`. A GLB imported into Blender names them `Color.001`, `Color.002`, so
  with those names only the active set survives.
- **Fix** (`atk_colour_sets`, in `_inside.py` and copied into the one-file add-on): only for the
  length of the export, colour attribute 0 becomes the active and render colour and is written as
  `COLOR_0` (`ACTIVE`, *all* off). Attributes 1..4 are renamed `_COLOR_1..4`, which
  `export_attributes` writes under exactly that name. Names and the active and render colours are
  restored afterwards. A clash with an existing attribute name is reported before anything is
  renamed. Exporters that still have `export_colors` keep using it; that path is untested, since
  SylDesk has no Blender older than 5.2.1.
- **After, on 5.2.1 and 5.3.0:** ATK's lookup finds sets 0, 1 and 2 in order with their own values
  (0.2 → 0.202, byte rounding only; linear on both paths), with or without a material, through both
  export routes. The mesh's state comes back unchanged. *Inferred, not run in ATK this session:* that
  SharpGLTF's `AsColorArray`, which ATK calls, decodes the normalized `u16` `VEC4` Blender writes.

### The fixes, each its own commit
| Fix | How it was exercised |
| --- | --- |
| `skeleton_reflex.py`: a folder looks for Oodle inside itself (`find_oodle(<folder>\_)`) | offline: the old lookup misses a stub DLL in a folder, the new one finds it. R1 below |
| `atk_bridge.summarize`: influences read at the `VertexFormat`'s joint offset (`rig_census.joint_offset`, imported lazily because rig_census imports atk_bridge). Falls back to ATK's per-vertex decode, and reports unskinned meshes as unskinned | offline: stub meshes (stride 36, stride 48, an unparseable format, an unskinned mesh) all come out right. R2 below |
| `rebind_check`: `--oodle` reaches the donor read | offline: a stubbed `read_mesh` receives the DLL path, or `None` without the flag. R3 below |
| `-h`/`--help` in `forge_inspect`, `clothwrap`, `data_inspect` | before: all three die with `FileNotFoundError: '--help'`. After: usage, exit 0 |
| `clothmap --oodle` (cloth and `--mesh` reads; `--install` still uses the install's DLL) | offline: a stubbed payload read receives the DLL path. R4 below |
| Blender add-on `bl_info` 3.2 (`Mesh.color_attributes`) | the add-on registers on 5.2.1 and 5.3.0 (3.0 and 3.1 not available to test) |
| `grbblend doctor` honours `--blender` (it used to ignore the flag and probe the auto-detected Blender) | `--blender G:\…\blender.exe doctor` reports 5.3.0 where it used to report the C: 5.2.1; a bad path exits 1 |
| `tools/linkcheck.py`, moved in from the audit's hub notes | identical output to the original on a fixture of good and broken links; the KB: 0 problems |
| colour sets in GLB export (above) | R5 below |

`linkcheck.py`'s checking logic is unchanged. Around it come a docstring, `-h`, exit 1 when a link
is broken, and UTF-8 stdout; the original crashed on a cp1252 console when it printed a target
holding U+FE0F. The original parsed `--all` and never read it, so the flag is gone.

### Real-file reads (SylDesk, one window from the hub)
- **R1, `skeleton_reflex.py <install folder>`:** the base copy (2e5ad2c) prints "no Oodle DLL
  found". The fix scans all 27 forges in 2 s and reads **2,183 skeletons, 0 unreadable, 386 with a
  Reflex3 blob**, every blob `0x12341234` / `3012000`. 2,183 matches the forge-level `Skeleton`
  count the 2026-10-08 Wildlands entry recorded for this install. The KB's **2,469 / 512** come from
  the 2026-08-14 sweep, before the game's 2026-10-08 update. **Inferred:** the update (or the other
  machine) accounts for the 286 fewer skeletons and 126 fewer blobs; this run doesn't say which.
  `DataPC_patch_01` holds 2 skeletons and the MaungaNui split patch (Bolivia W7) holds none, so
  neither explains it. Where a page gives 2,469 / 512 as if it were the current count
  (`reference/skeleton-reflex3-physics.md`, `reference/resource-type-ids.md`,
  `meta/next-session.md`), that is the 2026-08-14 pre-update sweep. On SylDesk's post-update
  install it is 2,183 / 386. Those pages were left to the merge.
- **R2, `influence_histogram` on staged stride-48 meshes** (`D:\GRB_Backups\…`, Oodle from the
  install): on the samFisher top (11,978 vertices) and `TP_Pants_Tactical_Kilt_LOD0` (6,727), the
  new histogram equals ATK's per-vertex decode exactly, weights at byte 36 of 48. The old fixed byte
  28 gave `{1: 2, 2: 11162, 3: 54, 4: 760}` on the top and called the kilt fully unweighted
  (`{0: 6727}`).
- **R3, `rebind_check` with `--skeleton R1_rig\…samFisher --mesh placeholder_poncho.glb --donor
  <samFisher top> --oodle`:** the base copy's donor read fails ("no Oodle DLL available") and falls
  back to whole-rig scope. With the fix, the donor is profiled: 11,978 vertices, 87 bones, 78
  weighted, the same histogram as R2. **Note for lane 2B:** under donor scope the verdict is
  **FAIL**, because 7 rig-driven bones that the vanilla top weights carry no weight from the
  placeholder: `806876648` (`0x3017F5E8`), `930755057` (`0x377A31F1`), `1081934183`
  (`0x407D0167`), `2837357650` (`0xA91EA452`), `2926796875` (`0xAE73604B`), `3648278749`
  (`0xD97450DD`), `3726218436` (`0xDE1994C4`). The hashes are the only names they have: none is in
  ATK's 276,087-name dictionary (extracted with `atk_hashes.py`, CRC32 of each name as written,
  lower- and upper-case) or in [`../reference/grb-bone-names.tsv`](../reference/grb-bone-names.tsv).
  That fits samFisher's own dangle bones, which that dictionary doesn't cover. The 2026-11-29 runs
  used `--spec`, where it passes 24/24. Which scope fits a new chain is a lane-2B question, not a
  tool defect.
- **R4, `clothmap --oodle` on the staged `Cloth_FTP_Kilt`:** the base copy can't decompress it.
  With the fix: 2 LODs, layout OK, 11/11 body checks. With `--mesh
  FTP_Pants_Tactical_Kilt_LOD0 --lod 0`, the cage rebuilds the 6,395 cloth-driven vertices to
  median 0.391 mm, p99 1.14 mm, max 9.63 mm (normals 2.18°, tangents 1.71°, binormals 1.82°).
- **R5, colour sets:** as above. No game files.

### Left for later
- `atk_bridge.py`'s CLI has no `--oodle`, so `summarize` and `--export` can't read a staged `.data`
  outside the game tree (R2 called `read_mesh(..., oodle_dll=)` directly).
- The audit's Joint8-donor note on `rebind_check` wasn't in this card.
- Whether ATK, which reads colours through SharpGLTF, imports the new `_COLOR_n` layout as
  expected: one `atk_bridge.py <donor.data> --import <exported.glb>` run would settle it.

---

<a id="fact-check-2026-12-01"></a>
## Entry — 2026-12-01 (second) — Fact-check: the reader audit's open facts, settled from ATK's source, the panel's data and the log

**Trigger:** the 2026-11-30 (fourth) audit left a list of "facts the files can't settle". The
maintainer accepted the hub's split of the follow-ups into three sessions (structure, this
fact-check, tool fixes). This session took the facts. It worked offline first: ATK 1.3.1 decompiled
with `ilspycmd -t`, ATK's own dictionary and game file list read from `E:\Anvil Toolkit\`, the
crowdfund panel's `data/crowdfunds.json` (the `t1-crowdfunds` repo, commit `22f887b`), and this log.
It then took **one read-only window on SylDesk from the hub**: four jobs, run one at a time, each
under a 2 GB Job Object cap, with the process list checked for GRB and ATK before every job. Jobs 1
and 2 read forge indexes only. Job 3 read the lane-4 backup copy of the DB container, not the
install's file, and loaded the install's Oodle DLL read-only. Job 4 ran Blender 5.2.1 headless and
wrote only to the scratchpad. Nothing was written to either install or to `D:\GRB_Backups\`.

### VERIFIED — from ATK 1.3.1's source
- **Origins and Odyssey use the v27 serializer.** `ForgeFile.Serialize` and `Deserialize` send
  Origins, Odyssey, Steep, GRB and the AC games from Black Flag to Syndicate to
  `Serialize27`/`Deserialize27`. `Serialize27` writes version 27, or 28 when the active game is
  Origins or Odyssey. docs/02's "Origins/Odyssey = 28" and docs/04's "the v27 serializer" were both
  right; both pages now say how they fit.
- **An unpack name is the stored name, not a dictionary lookup.** `ForgeEntry.ReadInfo` reads the
  127-byte `Name` from the index and uses it, after stripping illegal characters. Only an empty name
  calls `GameFileList.GetOriginalFileName(id)`, which looks the 64-bit ID up in ATK's **Game File
  List** (`Lists\<Game>.gfl`, LZMA, downloaded from ATK's resources repository on first use) and
  otherwise returns the ID as 16 hex digits. Valhalla and Mirage forges carry no names, so they
  always go through the list. Inside a `.data`, `DataFile` names a typed resource by its own stored
  name string, with ` (0)` … ` (49)` suffixes removed. The CRC32 dictionary (`hashes.hl`) supplies
  only the **extension**, the type id resolved by `GetHashedString`.
- **ATK's GRB game file list** (`E:\Anvil Toolkit\Lists\GhostReconBreakpoint.gfl`, 6,763,362 B,
  dated 2025-10-20) decodes to 61,817,363 B: 27 forges, 413,452 `.data` paths, 1,053,342 ID → name
  entries. It names `0x104634F921` `DBContainerEntry_0X104634F921` and `0x193A6210EB9`
  `Cloth_0X193A6210EB9`, the same strings the unpack folders show.
- **ATK's dictionary is 820,037 entries over 276,087 lines.** `HashedData.CheckStrings` keys every
  line of `hashes.hl` three ways: as written, `ToLower()`, and that `ToUpper()`. Each key is
  `CRC32(ASCII bytes)`, and the first one in wins. Two counts agree:
  - Simulating `CheckStrings` on the 276,087 lines `atk_hashes.py` extracts gives exactly
    **820,037** keys.
  - Loading ATK's own table through `atk_bridge.prime_hashes()` gives `HashedStrings.Count` =
    **820,037**. Its 820,037 values fold to **275,110** case-insensitive names: 977 lines differ from
    another only by case.

  So the 2026-09-01 reading, "~3× what we extract … our extractor is getting well under half", was
  wrong. The extractor gets every name. The 2026-11-30 (fourth) entry's inference is now verified.
  `README.md`, `atk_bridge.py` and `rebind_check.py` drop "inferred".
- **technique C's count drops** (docs/16) match two importer behaviours already in this log.
  `RemapBuffers` drops orphan vertices (2026-09-09: the Madera coat went 12,502 → 12,498). The
  importer keeps only weighted bones (2026-09-08: 30 → 25; 2026-11-29 (second): 87 → 31).

### VERIFIED — against the crowdfund panel's data (`data/crowdfunds.json`, 2026-11-29 refresh)
- **#32 Bad Boys: public = 32.** Its vote, read first-hand and corroborated by the moderator, was
  "Publicly?" 32 against "Tier 2" 40, a total of 72. It covers only the Exfil helmets, police vests and belt.
- **40 vs 41.** 41 crowdfunds have a membership count, 4,950 people in all. 40 of them also have a
  vote. #2 has 14 members and no readable vote, which is how 4,936 supporters come to sit across
  the 40 votes.
- **39 vs 40.** The vote table has 40 rows. The destination grade "vote" covers 39. The 40th, #3 MCX
  Spear LT, is graded "strong", from the moderator's list and its Nexus link. The data doesn't say
  why it wasn't graded by its own 10-vote tally.
- **Modder B: 19.** The data credits Modder B with 19 crowdfunds, 9 in era 1 and 10 in era 2. §4's
  tables name them on a 20th row, #5 Price Ghillie, which the data leaves without a creator.
- **Modder Q** is #31 Enfield Tea Set's drop poster in the delivery records. #31's announced creator
  was never recorded. It is the only one of the 11 delivery rows where the poster isn't a recorded
  creator.

### VERIFIED — from this log and git
- **The level-4 container's first live world was 2026-10-09** (the 2026-10-09 (fourth) entry, run 4),
  as `reflex3_write.py` says. `clothwrap.py`'s comment said 2026-10-10 and is fixed. The 2026-11-30
  (third) entry repeats 10-10; it's left as history and corrected here.
- **The mod corpus is SylDesk's** (the 2026-06-30 environment snapshot puts `Extracted\GRBMods\` on
  the `H:` install).
- **Base `DataPC.forge` is launch vanilla.** Ubisoft's patches override base by ID: 2,321 / 1,961 /
  268 shared IDs (2026-06-30), and 61,426 base vs 61,452 pristine-patch DB records (2026-09-16).
  `buildtable-xml.md` now carries that caveat beside spncryn's "vanilla versions of every file".
- **Size-changing records have precedents.** Fear the Radio's `CallPMC` grew 54 → 224 B
  (2026-09-16) and runs on SylG5. Tenebrae's scope add inserts a 9-byte Handle.
  `install-edit-classes.md`'s "every precedent keeps the same length" was wrong.
- **The Nexus claims in docs/15** were written with the 2026-10-13 (second) entry, but that entry
  doesn't record the reads (commit `4641d9b`). Re-read today in the maintainer's Chrome. Mod 532,
  *First Person View*, is a Cheat Engine `.ct`: launch DirectX 11, not Vulkan, then attach to
  `GRB.exe`. Mod 2053, *Easy First Person*, installs through Vortex with a FOMOD. Its description
  doesn't say how it hooks the game, and its scan badge now reads "Some manually verified files".
  The Files tab sat behind a Cloudflare bot check and wasn't read.

### VERIFIED — the install window (SylDesk, 2026-12-01)
- **`DataPC_extra_patch_01` is the gunsmith and UI layer, not "gameplay".** The post-update vanilla
  file is 2,621,440 B, written by the update at 2026-10-08 05:35 and not since. Its 281 entries:
  - 196 `WG_` `EntityBuilder`s (`WG_HDG_P227`, `WG_SMG_MP5`, `WG_ASR_AK74`, …)
  - 68 `PhoenixData` UI records
  - 13 `TextureMapSpec`s and 2 materials
  - no `DB*` or `GR_*` record

  The base `DataPC_extra` (15,437 entries) holds:
  - 9,150 `TextureMapSpec`s, 6,328 of them `UI_`
  - 4,907 `PhoenixData`
  - 493 sound banks
  - the gunsmith's 463 `WG_` skeletons, 196 builders and 177 materials

  `CLAUDE.md:18`, `docs/05`, the glossary, `forge-inventory`, `README` and `docs/07` now say
  gunsmith/UI. `DataPC_patch_01` also carries the gameplay database.
- **`PhotoModeDescription` (`0x1b350c11c72`) is Ubisoft's override.** The same ID sits in that
  vanilla `extra_patch_01` and in base `extra`. Type `#3683486083` is `PhoenixData`, by CRC32.
- **Forge entry names are stored, not filled in.** `DataPC.forge` has 48,707 entries and
  `DataPC_patch_01` 2,409, and none of them has an empty `Name`. `DBContainerEntry_0X104634F921` and
  `Cloth_0X193A6210EB9` are in the index as written. So the `0X<HEX>` names are Ubisoft's own. The
  2026-08-09 (second) note "ATK renders unresolved *name* hashes as `0X<HEX>`" is wrong, and so is the later
  wording "ATK writes the ID into the name" (docs/02, resource-types, hex-item-swaps; all fixed).
- **One update, two dates.** SylDesk's `appmanifest_2231380.acf` reads `buildid` 25349072,
  `StateFlags` 4 and `LastUpdated` 1791452209 (2026-10-08 05:36 EDT). 25349072 is the
  `TargetBuildID` SylG5 had queued on 2026-10-07 for the update the community reported on 09-29. So
  the "2026-09-29 update" and the "2026-10-08 update" are the same build. One sentence in
  `forge-inventory` says so. (The MaungaNui patch's 2026-10-10 mtime is W7, the Bolivia port's
  write, not the update.)
- **`_RT` entries: 15,600, all `MeshShape`, over 8,676 distinct IDs** (8,555 distinct names), across
  the TGT world-map forges:

  | Forge | `_RT` entries |
  | --- | ---: |
  | MaungaNui | 7,905 |
  | Golem | 2,770 |
  | Darkwood | 2,644 |
  | Windy | 1,643 |
  | Egg | 493 |
  | OrphanCells | 141 |
  | Bootstrap | 3 |
  | Golem patch | 1 |

  All are base forges except Golem's patch. The modded MaungaNui patch holds none. havok-meshshape's
  "9,409" matches no count and is replaced. `grw_cell.py`'s comment too.
- **The GRW poncho IDs.** Read from the Wildlands `DataPC.forge` index (29,640 entries):

  | Entry | Type | ID |
  | --- | --- | ---: |
  | `Cloth_UNP_ElYayo_Poncho` | Cloth | `1232441844093` |
  | `CN_Primary_ElYayo_Poncho_LOD0` | Mesh | `406584141038` |
  | `Cloth_bol_E_PonchoPlastic` | Cloth | `372745116739` |
  | `bol_E_PonchoPlastic_LOD0` | Mesh | `372745115222` |

  So `tools/README.md` and `data_inspect.py` each passed a *mesh* ID as a second selector, one per
  poncho; neither is the cloth. The 2026-10-08 entry's line, "(mesh `CN_Primary_ElYayo_Poncho_LOD0`,
  1232441844093)", reads as if the number were the mesh's; it is the cloth's.
- **The real `db_inspect.py --diff`.** The two records came from the vanilla patch container
  (61,462 records, both 303 B), and the output now stands in docs/14 unedited: 125 differing bytes,
  49 float-plausible fields. It adds what the condensed block left out:
  - a fourth run, `1` ×7 at @135–@159
  - singletons at @44 and @90
  - `15` ×4 at @267–@279
  - an `@1` artefact inside the ClassID
- **Blender 5.2.1 drops colours with this repo's export settings.** The glTF operator has no
  `export_colors` any more, so `op_kwargs` drops the repo's flag without a word. The defaults left in
  charge are `export_vertex_color='MATERIAL'` and `export_all_vertex_colors=True`. A traced cube
  carried `Col` = red, `_COLOR_1` = green and `_COLOR_2` = blue (byte colours, corner domain). Through
  `export_glb()` it came out as:

  | Variant | `COLOR_n` in the GLB | `_COLOR_n` in the GLB |
  | --- | --- | --- |
  | repo settings, no material | 0 white, 1 white, 2 blue | 1 green, 2 blue |
  | repo settings, a material | 0, 1, 2 white; 3 blue | 1 green, 2 blue |
  | `export_vertex_color='ACTIVE'` + `export_all_vertex_colors=False` (other sets named `_COLOR_1`, `_COLOR_2`) | 0 red | 1 green, 2 blue |

  `export_vertex_color='NAME'` with the name `Col` gives the same as the last row. ATK 1.3.1's
  `AnvilGLTF.GetVertexColor(n)` tries `COLOR_n`, then `COL.00n`, then `_COLOR_n`. So with the repo
  settings ATK reads white for sets 0–1, or for all three sets when the mesh has a material. The last
  row's setting gives ATK red, green and blue in order, but only because the trace already named
  the other sets `_COLOR_1`/`_COLOR_2`. That setting writes the active set as `COLOR_0`, and the
  others only through `export_attributes`, which takes only names starting with `_`. On a GLB
  imported into Blender they arrive as `Color.001`/`Color.002`, and the same export then wrote
  `COLOR_0` alone (the tool-fix session's window, 2026-12-01). Their fixed export renames the sets
  to `_COLOR_n` for the export and puts the names back afterwards. Red, `Col`'s colour, is missing from every
  repo-settings export.
  - *Not run:* an ATK import of these GLBs, and a re-export of a real ATK GLB (whose colour attributes
    may arrive with another type or domain).
  - The code fix (`_inside.py` `export_glb()`, `grb_blender_addon.py`) and its docs note (docs/13
    step 10, the Blender bridge README's export bullet) are the tool-fix session's; see the
    first 2026-12-01 entry, which is theirs.

### INFERRED
- docs/08's 259-of-259 TEAMMATE measurement is SylG5's. The 2026-09-16 entry names no machine; the
  same day's night entry walks "the SylG5 install".
- Easy First Person being "DLL-style" (docs/15): nothing on its page today says so.

### Not settled
- **install-edit-classes: 278 added skeletons vs 277 compared.** The 2026-09-20 entry gives both
  numbers and nothing between them. A recount on SylG5 with that diff would settle it; SylDesk's
  patch forges were reset by the 2026-10-08 update.
- **havok-meshshape's "22 of 50 in 40 samples"** has no source in the log or the commit that added
  it (`2e6c66e`). Re-sampling 40 `_RT` containers would settle it. That's a payload read.
- **The changelog's "around 35000 new hashes"**: which table it grew isn't stated. The name suggests
  `hashes.hl`.

### Left alone, as the brief asked
`reference/community-tutorials.md:16`, `docs/06:84`, `reference/hex-item-swaps.md:102`,
`GRB-Installed-Mods.md`, the crowdfund page's "On names" callout and line 193, `CLAUDE.md:5`, the
top and the closing table of `tools/README.md`, and the rest of `clothwrap.py`. One lead for the
maintainer's `docs/06:84` decision: `DataFile`'s unpack loop strips ` (0)` … ` (49)` from resource
names (above). Whether that is the community's "(2)" trick isn't known.

---

## Entry — 2026-12-01 (third) — The maintainer's calls on the reader audit, and the KB's long-term arc in its entry points

**Trigger:** on 2026-12-01 the maintainer accepted the recommendation on every judgement call the
2026-11-30 (fourth) reader audit left open, and set the KB's long-term arc: research how GRB really
works through the lens of modding, then a textbook that teaches it, then our own GRB-specific dev
tooling, ATK-like but entirely ours. The poncho rebind (`meta/project-goal.md`) is the current
concrete objective inside that arc. This session applied the structure and pseudonymity calls and put
the arc into the entry points. **Offline only:** nothing in the install was read or written, nothing
was repacked or launched. Machine: SylDesk. The reads below are of backup and staging copies under
`D:\GRB_Backups\`, not of the install.

### What changed, by item
- **The arc.** `README.md` opens on it (a *Where this is going* section in place of "we do not have
  one single end goal"), and presents the poncho as the current objective rather than the only end
  goal. `meta/project-goal.md` gains the same arc in a short section. `CLAUDE.md`'s dated status line
  is now one line on the arc and a pointer to `next-session.md`'s *Start here* block. README also
  names the five tools on the poncho path (clothmap, clothbind, clothwrap, rebind_check,
  reflex3_write) and links the tools table. The arc's planning files are other sessions' work and are
  not linked from here.
- **Pseudonymity, approved by the maintainer for old entries too, as typo-class fixes.** Modder A's
  raw Discord user id is redacted in `reference/crowdfund-history.md` (the 2026-11-29 correction) and
  in this log's 2026-11-29 crowdfund entry (two lines); message ids stay, so every claim is still checkable. Modder
  O's display name is replaced with "Modder O" in the 2026-08-25 and 2026-08-30 (second) entries
  (once inside a quoted post title, as `[Modder O]`). crowdfund-history's "On names" callout now says
  the labels make individuals less prominent but don't anonymize them, and that crowdfund titles are
  public product names, so they stay.
- **`meta/next-session.md`.** In order of the commits:
  - a cross-lane keyboard order (2A STEP 1 → E1; 2B Hill → R1 → R2; lane 4 MK1; lane 6 w8 → … →
    block9t; lane 5 photo-mode recon), with the reason 2A and 4 never interleave: both repack
    `DataPC_patch_01` from the same unpack folder;
  - the 2026-08-14 "(B) … ⭐ START HERE" struck, its text kept;
  - "vanilla" claims now read "vanilla except MaungaNui's split patch, which carries W7 (live since
    2026-10-10)", and lane 6 no longer proposes restoring the vanilla forge;
  - take-out blocks and IN SYNC start/end bookends for lane 2B and lane 6, in lane 4's shape;
  - SCUBA CoD as lane 2B's cheaper fallback confirmation (2026-10-07);
  - parked lead 11: a test in a fresh `_patch_02` forge (2026-10-04);
  - the dated callouts of the top ~420 lines moved, text unchanged, to a *Provenance* section at the
    end. The machine table stays on top, because `CLAUDE.md` and `README.md` point at it.
- **`tools/README.md`** is titled "Tools" and opens on a one-line-per-tool table (33 rows: area, read
  or write, what it does, a link to its section). The cloth inspector is its own section. The
  `linkcheck.py` row is unlinked, because the tool arrives with the 2026-12-01 tool-fix branch.
- **Docs.** `docs/11`'s *A practical approach* keeps its order but says reshape-in-place and the
  encoder route are both untested in game, and that the order gets revisited after STEP 1 and E1; the
  July 2026 wrap model and its three dated notes are folded into `<details>`. `docs/10`'s skeleton
  section gains the two-rig export note (2026-09-01 (second)) and the importer's bone-table shrink
  (2026-09-08; 2026-11-29 (second)). `docs/07` takes a stance: after every game update, re-extract,
  and never repack a pre-update `Extracted\`, citing lane 2A's stale Bootstrap unpack (2026-11-30
  (third)), the 2026-10-09 (third) stale `DataPC_patch_01` unpack, and the community's habit of
  repacking the old folder (2026-10-04).
- **`assets/` removed.** No Markdown link reached it; it held only a README pointing at "research-log
  next steps". README's repo map lost its line. The `.gitignore` allowances for `assets/` images stay.

### VERIFIED — read from the staging and backup copies, 2026-12-01
- **The Hill test file:** `D:\GRB_Backups\2026-11-29_poncho-rig\H_hill\1_-_BP_wStraps_Hill_MEDIUMVEST.data`
  is **20,474 B**, SHA-256 `bed130816f2ac4f2c4570379a9e474e7051b3704c15db7e85097010c00751f8c`, the same
  as the staging folder's `SHA256SUMS.txt` and the `bed13081…751f8c` quoted in `next-session.md`
  lane 2B. This is the log line that size and hash lacked.
- **The vanilla MaungaNui split patch copy:**
  `D:\GRB_Backups\2026-10-10_bolivia-world\DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge` is
  779,780,096 B, SHA-256 `20BA95E350852BD5A48658F928F2B6B01C5BC224FE818C5131B0F82CFD088638`, the
  full form of the `20BA95E3…8638` in the 2026-10-10 (fourth) entry. Its index (read with
  `forge_inspect.forge_entries`) has **1,404 entries**: GlobalMetaFile (16) at position 1402,
  PrefetchingFileInfos (145) at 1403, and no `Cell45147_DataBlock` (the host cell's override is a
  new entry).
- **The Bolivia builds are drop-in sets that start at 1403.** `w7` and `w8` hold 89 entry files each
  and nothing else, starting `1403_-_PrefetchingFileInfos.PrefetchInfo`, `1404_-_Cell45147_DataBlock.data`.
  `w9c` holds 89, `block9` 164, `block9c` and `block9t` 179, each with a `_build.log` and one or two
  `_…_snapshot.py` files beside them. That matches `tools/grw_cell.py`'s docstring: the 145 file
  under its vanilla index, then the host cell, then one file per new entry.
- **`tbf_vanilla\SHA256SUMS.txt`** lists the three vanilla `PCtgt_terrainlin0/1/2.tbf`, and
  `terrain_block9\manifest.json` targets `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint`.

### INFERRED
- **Lane 6's put-in and take-out.** "Remove every top-level file numbered 1404 and up, then copy a
  build's `*_-_*` files in" puts the unpack folder on exactly one build, and doing it with `w7\`
  returns it to the live W7 state. It rests on the index and the folder listings above and on
  `grw_cell.py`'s numbering, but no build has been put in or taken out this way yet: the first clean
  start's `forge_inspect.py --folder` check is what tests it. The KB has no W7 hash; the first backup
  records it.
- **Lane 2B's bookends** copy lane 4's verified pattern onto the Resources patch. They have not been
  run either.

### Not done here, and why
- The four items still waiting on the maintainer are untouched: `reference/community-tutorials.md:16`,
  `docs/06:84`, `reference/hex-item-swaps.md:102` and `GRB-Installed-Mods.md`.
- `CLAUDE.md:18` is the fact-check session's. The arc's planning files are linked by the hub at merge.
- `next-session.md` still quotes the 2026-08-14 pre-update skeleton counts (2,469 / 512) as current,
  and doesn't yet carry the tool-fix session's `rebind_check --donor` result for the placeholder
  poncho. Both rest on other 2026-12-01 branches, and the hub's merge notes take them.
- Heading: this entry uses the log's house form, `## Entry — 2026-12-01 — …`, like the other
  2026-12-01 entries, so the hub can number them at merge.

### Files
Sixteen commits on this branch: the redactions; the tools table; the arc in the entry points;
`assets/`; one each for docs/11, docs/10 and docs/07 (and a second for docs/07's community citation);
six for `next-session.md` (order, vanilla wording, bookends, SCUBA, the `_patch_02` lead, the move)
and one correction to it; and this entry. `linkcheck.py` reports 0 problems.

---

## Entry — 2026-12-01 (fourth) — A coverage map of the game, a textbook outline, and what ATK 1.3.1 really reads for GRB

**Trigger:** the FTC hub's card for the long-term arc the maintainer set on 2026-12-01: keep
researching how all of GRB works (horizon 1), and turn it into a textbook (horizon 2). This session
starts both. **New files only**, because three audit sessions are editing the existing pages:
[`coverage-map.md`](coverage-map.md), [`textbook-outline.md`](textbook-outline.md) and this entry.
**Read-only towards both installs:** no forge was read and nothing was launched. ATK 1.3.1 was
decompiled from SylDesk's `E:\Anvil Toolkit\AnvilToolkit.dll` into the session scratch
(`ilspycmd -p`, 896 source files, 23 s).

### What was done
- **The coverage map.** 50 subsystem rows in ten bands, from containers and loading to the runtime.
  Each row gives a coverage level, where the KB covers it, what a modder could change through it,
  what is open, and one offline first step. A row counts as **verified in game** only for a claim one
  of our launches tested, as this log records. Community proof of load (SylG5's installed mods) is
  noted beside the level, not counted as verification.
- **The tally:** 11 rows have at least one claim verified in game, 21 are documented, 17 are only
  mentioned, and 1 (saves) is not covered at all.
- **The textbook outline.** 36 chapters in nine parts, in teaching order from "what is a forge" to the
  cloth mapping, Reflex3 chains, AI records and the world. Each chapter lists goals, the pages that
  feed it, a worked example from real KB work, exercises on copies, and the map rows that block it.
  Delivery options are compared, and teaching-safety notes are drafted.

### VERIFIED — what ATK 1.3.1 reads for GRB (decompile)
- `ScimitarClassRegistry` maps 322 type ids to classes; for 316 the id is `CRC32(class name)`.
- 66 classes carry a `SupportedGames` gate, and **only 12 include GRB:** `TextureMap`,
  `CompiledTextureMap`, `CompiledMip`, `Material`, `TextureSet`, `Mesh`, `Skeleton`, `BuildTable`,
  `EntityBuilder`, `EntityGroupBuilder`, `LocalizationPackage` and `Universe`. 54 gates leave GRB out,
  among them `LODSelector`, `HairMesh` (Unity and Syndicate only), `Animation`, the `TagRules`
  family, the `UIInventory*` classes and `LineIdToSoundLengthPackage`. The other 256 classes have no
  gate; they are nested objects read through a parent.
- **`Animation`'s list is empty** (as are `ConvexVerticesShape`'s and `CustomActionPack`'s): ATK has a
  full animation reader with XML export, and it runs for no game.
- **ATK has no GRB schema.** It embeds 14 `.schema` files, and `DataStorage.SchemaFileNames` maps ten
  games (AC1 through Syndicate) to them. For any other game `LoadSchema` leaves `ActiveSchema` null.
  So the schema-driven XML path and the shader-graph exporter cannot run for GRB. This settles the
  question `docs/11` left open ("not confirmed to work for GRB `Cloth`").
- ATK still ships two GRB shader operators as OSL snippets (`OSL_GhostReconBreakpoint_DynamicRamp`,
  `…_FX_TimeSource`), which `ShaderCustomOperator` loads by game name.
- Against the game: the 2026-09-16 census (SylG5) found 1,852 type ids, 31 of them named from ATK's
  classes.

### ⚠️ Pages these findings contradict (not edited here; for the hub)
1. `reference/resource-types.md` marks `LODSelector` "✅ (Anvil-wide)" and `HairMesh` "✅" in its GRB
   column. ATK gates both away from GRB. GRB's LODSelector layout comes from `grw_entities.py`;
   whether GRB ships any `HairMesh` is unmeasured.
2. `docs/11`'s schema-path paragraph can say "cannot run for GRB" instead of "not confirmed".
3. `docs/15`'s "ATK's source is where to start" for `Animation` holds, with the empty gate noted.

### INFERRED
- `Universe`, which ATK reads for GRB as a list of component handles, may be a game-made index of
  global components. The KB has never opened one. It is chip 5 of the ranking.
- GRB's audio is Wwise (`.pck` packages, `.wem` media). This rests only on the titles of unabsorbed
  forum threads.

### The ranking, and what the outline lacks
- **First, one infrastructure chip:** publish the 2026-09-16 type census as a reference table. Its
  output stayed in a session scratch. One install read makes every "mentioned" row measurable.
- **Then:** weapon and ballistics stats (G5), audio (I4), UI and menus (I3), animation (F1), and the
  global registries with `Universe` (G7). All five are high-value, and the first step is cheap or
  medium. Most DB steps can run on the vanilla container staged in
  `D:\GRB_Backups\2026-11-30_lane4-omniscience\vanilla\` (SylDesk).
- **The outline's three biggest gaps:**
  1. Its deepest chapters (Reflex3, cloth, DB writes) teach procedures that are staged but not run.
  2. Animation has no feed.
  3. Sound, UI and missions are only mentioned.

### Not done
- No count was taken from an install. Steps marked *(install read)* in the map need a window from
  the hub's install lane.
- Nothing is built: no `book/` folder and no site. The outline recommends mdBook built from a `book/`
  folder; whether to publish one is the maintainer's call.
- The two new files are not yet linked from `README.md` or `project-goal.md`. The hub wires them in
  at merge.

---

<a id="toolkit-design-2026-12-01"></a>
## Entry — 2026-12-01 (fifth) — Toolkit census and design sketch: what our 37 tools own, where they repeat, and what ATK still does for us

**Trigger:** the FTC hub's card for the arc's third horizon (our own GRB-specific dev tooling, in the
way ATK works). Design notes only: no code was written, and `tools/` was not changed, because a
tool-fix session was editing it. Read-only towards both installs: no forge was read, nothing was
repacked or launched. Write-up: [`toolkit-census.md`](toolkit-census.md) (what we have) and
[`toolkit-design.md`](toolkit-design.md) (the sketch, with options and recommendations, no decisions).

### Method
- Every `tools/**/*.py` at `2e5ad2c` was parsed with Python's `ast`: imports, top-level definitions,
  flags, self-test entry points, file writes. Each layer claim was then read in the function that
  implements it. Self-test results are quoted from `tools/README.md` and this log, not re-run.
- ATK 1.3.1 (`E:\Anvil Toolkit\AnvilToolkit.dll`, SylDesk) was decompiled with `ilspycmd -p` into the
  session's scratch folder (896 files). Its structure was read; nothing was copied into the repo.

### VERIFIED — from our code (`2e5ad2c`)
- **37 Python files, 15,817 lines.** No tool writes a `.forge`. The only tool that writes into an
  install is `tbf_patch.py apply|revert` (terrain `.tbf`, SHA-256-guarded both ways).
- **Our Oodle compressors disagree.**
  - `clothwrap._compressor`: Mermaid SuperFast, raw unless 10 % is saved. It reproduces vanilla.
  - `reflex3_write._compress_cfd`: Mermaid Normal (4), any saving compresses. It is also used by
    `skeleton_bones`, `grw2grb` and `grw_cell`.

  Both load in game. Only the first is vanilla-identical.
- **Four forge-index walkers** implement one layout: `forge_inspect` (two), `skeleton_reflex`,
  `db_patch`.
- **Three `.data` rebuilders:** `clothwrap`, `reflex3_write`, `grw2grb`. `grw_cell` builds a fourth
  container inline.
- **Two type-name tables** differ by 13 names: `data_inspect` 41, `forge_inspect` 50. Neither is
  generated from `reference/resource-type-ids.md`.
- **Five CRC32 helpers.** They agree on ASCII input.
- **Three Job Object memory-cap copies.** The heavy GRB readers have no cap.
- **Seven install-wide indexes use four different "which copy wins" rules.** None implements the
  exe's `1 + N` patch priority, and none reports a same-priority tie. `entity_skeletons.index_skeletons`
  keeps the **first** forge alphabetically, so `DataPC.forge` wins over `DataPC_patch_01.forge`,
  unlike every other index.
- **We already own a pure-Python LZO1X decoder** (`prefetch_inspect`). Yet every Wildlands container
  read still needs ATK's `lzo.dll`.
- `grw2grb selftest`'s "identical" count compares resource payloads, not containers, so the
  compressor difference does not affect it.

### VERIFIED — from the ATK 1.3.1 decompile (structure)
- **The compression rule.** ATK compresses with Mermaid **SuperFast**. It keeps the compressed block
  only if it is smaller than `raw × CompressionRatio`. `CompressionRatio` defaults to 1.0
  (`AnvilToolkit.dll.config` and the settings class).
- **Where ATK finds Oodle.** Its resolver loads `oo2core_<N>_win64.dll` from the selected game's exe
  folder (`DataStorage.OodleLocation` = the directory of `PathToExe`).
- **ATK's repack output is not reproducible as it stands.**
  - Every index record's `TimeStamp` is the repack time.
  - Every `UMACHash` is a CRC64 over the ASCII **absolute path** of the unpacked file.
  - So the same folder gives different bytes at another time or from another path. A parity test
    has to feed both values in (`toolkit-design.md` §5.2).
- **ATK's resource model.** One static registry maps a CRC32 type hash to a class (about 320 types).
  Each class declares its GUI action (`FileActionType`) and, optionally, `SupportedGames`. The GUI
  dispatches on those two.

### INFERRED
- The pure LZO1X decoder should read Wildlands' LZO1X-999 blocks, since 999 changes only the
  compressor. Untested, and its speed is unmeasured.
- `entity_skeletons`' base-first rule rarely bites today: `DataPC_patch_01` holds 2 skeletons on
  SylDesk.

### What the design recommends (decisions left to the maintainer)
- **Language:** a layered Python core library now, with a language-neutral test corpus. A native core
  (Rust + PyO3 preferred over .NET) only if benchmarks after the forge writer's P1 rung call for it.
- **Extraction order:**
  0. a golden-output harness;
  1. `base` + `codec`;
  2. `container`;
  3. one install resolver with the docs/06 priority;
  4. codecs by family;
  5. one CLI.

  Old scripts stay as shims, and every step is gated on identical outputs and the existing
  self-tests.
- **The forge writer** has two modes (ATK-parity, preserve) and a proof ladder:
  - P0: re-emit a vanilla copy;
  - P1: byte-match ATK's repack of a copied folder, with ATK run by the maintainer;
  - P2: cross-read;
  - P3: one in-game swap with a verified backup;
  - P4: only then, install writes.
- **Safety:**
  - dry-run by default;
  - an output-path guard so nothing reaches an install except `install apply`;
  - our own SHA-256-verified backups;
  - write-to-temp + atomic swap;
  - one heavy job at a time, under a default 2 GB cap;
  - every in-game lesson (the 32768 header, seed-0 Adler, 145 records, shadowed IDs) becomes a lint
    rule.
- **Oodle:** always the game's own DLL, never shipped; its SHA-256 goes into every manifest.

### Not done / open
- No benchmark was run; the speed trade-off in `toolkit-design.md` §8 is qualitative.
- The name is a placeholder (`<toolkit>`).
- The repository has no `LICENSE` file, which a released toolkit would need.

### Files
`meta/toolkit-census.md`, `meta/toolkit-design.md`, and this entry. Nothing in `tools/`, `docs/` or
`next-session.md` was edited. The decompile stays in the session's scratch folder.

---

<a id="lane2b-preflight-2026-12-03"></a>
## Entry — 2026-12-03 — Lane 2B pre-flight: the seven unnamed bones are samFisher's back units, and R2's mesh wants a prefetch record

**Trigger:** an FTC card from the hub to settle two open questions before lane 2B's keyboard tests
(Hill → R1 → R2):
1. Which `rebind_check` scope fits the placeholder poncho. `--spec` passes it; `--donor` fails it
   on seven bones with no names.
2. Whether 2B's three entries need records in the Resources patch's `PrefetchingFileInfos` (145).

SylDesk. Most of both questions was read offline:
- the staged files in `D:\GRB_Backups\2026-11-29_poncho-rig\`;
- lane 2A's copies in `D:\GRB_Backups\2026-11-30_lane2a\`: the vanilla `DataPC_patch_01` backup
  and the live `DataPC.forge` 145 table, copied out of the install on 2026-11-30;
- the July `DataPC.forge` copy (`D:\GRB_KnownGood_ForgeBackup_2026-07-02\`), for its index.

Then one read-only install window from the hub, for three reads: the two Resources forges' indexes
and 145 tables, and a `rig_census.py` run on samFisher's rigs. Nothing under `Extracted\` was read.

The Oodle DLL was an earlier session's copy of the install's `oo2core_7_win64.dll` (SHA-256
`abc990aa…db7bdef`), held in this session's scratch folder. Nothing was written to the install,
repacked or launched, and no staged test file was changed. The scratch scripts ran under a 1.5 GB
Job Object cap (1.8 GB in the window).

### VERIFIED — the seven are samFisher's type-24 back units

R3 of the [first 2026-12-01 entry](#entry--2026-12-01--the-reader-audits-code-follow-ups-tool-fixes-a-link-checker-an-export-default-that-was-right-and-colours-blender-stopped-exporting)
reproduces on the staged files: `rebind_check --skeleton R1_rig\… --mesh placeholder_poncho.glb
--donor R2_mesh\donor_…Tpri_Top_SamFisher_LOD0.data --oodle …` gives **FAIL**. The tool's exact
finding is "7 bones the donor uses are **absent from the GLB's skin**": the placeholder's
31-joint table (`Spine2` plus the 30 poncho bones) holds none of them.

Matched against vanilla `Addon_body_samFisher` (`reflex3.py`'s parser, with `parse_bones` from
`reflex3_write.py`), each of the seven is a type-24 record head. They are the seven units the
[2026-11-29 (second) entry](#entry--2026-11-29-second--samfisher-is-a-deformation-rig-and-the-poncho-rig-is-generated-into-it)
described without hashes. Listed bottom to top:

| bone (dec / hex) | parent = the unit's driver | driver under | depth | driver height | driver's type-19 blend | type-24 target (`LookAt` sibling) |
| --- | --- | --- | ---: | ---: | --- | --- |
| `806876648` / `3017F5E8` | `5deb52a9` | `Spine` | 3 | 0.128 m | `Hips` 0.60 + `Spine` 0.32 + `Spine1` 0.08 | `096f58a8` |
| `2837357650` / `A91EA452` | `c4e20313` | `Spine` | 3 | 0.166 m | `Hips` 0.33 + `Spine` 0.45 + `Spine1` 0.22 | `90660912` |
| `3726218436` / `DE1994C4` | `b3e53385` | `Spine` | 3 | 0.207 m | `Hips` 0.31 + `Spine` 0.07 + `Spine1` 0.54 + `Spine2` 0.07 | `e7613984` |
| `1081934183` / `407D0167` | `2d81a626` | `Spine1` | 4 | 0.251 m | `Hips` 0.06 + `Spine` 0.32 + `Spine1` 0.47 + `Spine2` 0.15 | `7905ac27` |
| `930755057` / `377A31F1` | `5a8696b0` | `Spine1` | 4 | 0.298 m | `Spine` 0.19 + `Spine1` 0.51 + `Spine2` 0.30 | `0e029cb1` |
| `2926796875` / `AE73604B` | `c38fc70a` | `Spine1` | 4 | 0.355 m | `Spine` 0.02 + `Spine1` 0.47 + `Spine2` 0.52 | `970bcd0b` |
| `3648278749` / `D97450DD` | `b488f79c` | `Spine2` | 5 | 0.413 m | `Spine1` 0.12 + `Spine2` 0.88 | `e00cfd9d` |

Notes on the table:
- **Depth** counts from `Reference` = 0. In this add-on rig `Spine` hangs off `Reference`, beside
  `Hips`, not under it.
- **Driver height** is the driver's global z in the rig's frame, above `Hips`. The x of every driver
  is −0.125 to −0.192 m, behind the body.
- **Each unit, checked byte by byte:**
  - the type-24 bone and the `LookAt` bone are zero-offset siblings under the driver;
  - both records give the driver as their `ParentBoneID`;
  - the type-24 record's one target is the `LookAt` sibling;
  - all seven type-24 records delimit themselves exactly, and the seven `LookAt` records are found
    by scan;
  - each vec4 is (0, 0, 0, 0), and each trailing `u32` is 2.
- **R1 keeps them as they were:** all seven are among R1's 62 bones, and the records on them are
  still type 24 only.

**Why `--donor` lands on exactly these seven.** `rebind_check` counts every record head of any type
as "driven": 46 in R1 (types 7, 19, 21 and 24). Under `--donor` it keeps the heads the vanilla top weights.
On samFisher those are the seven type-24 bones and nothing else, because:
- the drivers and the `LookAt` helpers carry 0 weight;
- `49cb4d4c`, which the top does weight, heads no record.

**Where their weight lands on the vanilla top** (LOD0 through ATK's reader; `Position` × `Scale`
2.0, in the character frame `W`, where x = left, y = back and z = height):

| bone | entries | weight sum | vertices with ≥ 0.5 | x, p10–p90 | y, p10–p90 | z, p10–p90 |
| --- | ---: | ---: | ---: | --- | --- | --- |
| `3017F5E8` | 416 | 263.7 | 241 | −0.03…+0.03 | +0.11…+0.13 | 1.13…1.17 |
| `A91EA452` | 592 | 295.4 | 271 | −0.03…+0.03 | +0.12…+0.14 | 1.17…1.21 |
| `DE1994C4` | 425 | 267.3 | 259 | −0.03…+0.03 | +0.14…+0.16 | 1.21…1.26 |
| `407D0167` | 651 | 398.2 | 376 | −0.03…+0.04 | +0.15…+0.17 | 1.26…1.31 |
| `377A31F1` | 458 | 195.1 | 172 | −0.02…+0.02 | +0.17…+0.19 | 1.32…1.37 |
| `AE73604B` | 1,071 | 781.7 | 785 | −0.03…+0.45 | −0.04…+0.19 | 1.14…1.42 |
| `D97450DD` | 1,492 | 911.7 | 939 | −0.46…+0.39 | −0.06…+0.18 | 1.13…1.48 |

In total:
- **5,105 of the top's 37,901 weight entries (13.5 %)**, the census's figure;
- **3,113 of its 11,978 units of weight (26.0 %)**, since each vertex's weights sum to 1;
- spread over 3,572 vertices (29.8 %). 3,099 of those take at least half their weight from the
  seven, and 2,594 of the 3,099 lie behind the body's mid-plane (y > 0).

The bottom five each paint a band about 4 cm tall of one narrow strip down the centre of the back,
stacked in the order of their drivers. The top two paint broad upper-back zones. The rest of the
weight on those vertices sits mostly on `49cb4d4c` (187) and on `bdba5c10` (177), a bone in no rig
this run read.

### VERIFIED — vanilla already leaves them unweighted (install read, `rig_census.py --grep samFisher`)

One read-only window from the hub. The census read `TEAMMATE_Template` and `PLAYER_Template` and
the LOD0 meshes in every row that assigns samFisher's rigs (8.1 s, under a 1.8 GB cap).
`Addon_body_samFisher` is assigned in **9 rows** of 5 tables (`TP_Top_SamFisherIcon`,
`…_ForHeavyVest`, `TP_Top_4thEchelon`, `…_NoBackBone`, `TP_Top_Echelon`), and those rows hold **14**
LOD0 meshes. Weight on its 22 record-head bones:

| mesh (LOD0) | vertices | entries on the record heads |
| --- | ---: | ---: |
| `Tpri_Top_SamFisher_LOD0` | 11,978 | 5,105 |
| `TP_Top_4thEchelon_Backbone_LOD0` | 3,946 | 2,393 |
| `FTP_Top_4thEchelon_Backbone_LOD0` | 3,946 | 2,393 |
| `TP_Top_4thEchelon_NoBackbone_LOD0`, `FTP_…` | 8,039 / 8,042 | 0 |
| `TP_Top_Echelon_LOD0`, `FTP_…` | 14,714 / 14,730 | 0 |
| the samFisher and 4th Echelon tac vests, the watches, `Tpri_Top_Backlight_SamFisher_LOD0` (7 meshes) | 828–6,111 | 0 |

So **11 of the 14 meshes this rig rides over leave every one of its driven bones at 0**, among them
two whole tops, and vanilla ships them that way. The placeholder under samFisher's rig is in the
same position as `TP_Top_Echelon_LOD0`. On the 4th Echelon tops, what the units drive is a
**separate mesh named `…_Backbone`**, which the `NoBackBone` variant leaves out. The samFisher top's
LOD0 lists a `Tpri_Top_SamFisher_Spine_*` texture set in its prefetch record (below).
`addon_collar_samFisher` gives the same picture: 3 of its 14 meshes weight its 11 type-20 heads.

### INFERRED — what the seven are for

- **A back-deformation layer for a spine piece**: the "backbone" a 4th Echelon top carries as its
  own mesh, and the samFisher top carries in its LOD0 (the centre strip above, textured by the
  `…_Spine_*` set), plus the upper back. It is not a garment physics a new mesh could inherit.
  Which bones of the seven the `Backbone` meshes weight was not broken down; the census counts
  record heads.
- **Unweighted, they are harmless in game.** Their 22 records keep running in R1 and R2 and move no
  LOD0 vertex. LOD1–4 are still the vanilla top and still use them. The configuration is vanilla
  (verified above); that the game treats it the same under a top we wrote is the inference.

### The scope call

**A new chain is checked with `--spec`.** `--donor` answers a different question: did a rebind keep
the vanilla garment's own weights? Here that garment is the samFisher top, and its own weights are
the seven back units. The placeholder replaces the top, so the donor FAIL only says that the top's
back deformation is gone at LOD0. **The placeholder should not be painted onto the seven:** R2 has
to show whether the 24 generated type-21 records run, and motion from the type-24 units would then
be mixed into the panels'. A real poncho could later paint its yoke onto them, for the top's back
deformation under it. That is a design option, not a gate. Lane 2B step 2 in
[`next-session.md`](next-session.md) and the [poncho-rig README](../examples/poncho-rig/README.md)
now say so.

A small reconciliation: the README's "482 vertices" is the Blender count. The GLB holds **514**
vertices on 482 unique positions, because glTF splits vertices at seams. That is why `rebind_check`
reports 514.

### VERIFIED — prefetch (145): what Ubisoft's tables give a skeleton

- **The live `DataPC.forge` table** (lane 2A's 2026-11-30 copy, 581,208 B):
  - 50 LZO1X blocks and 48,705 records, closing exactly.
  - Its ID set equals the July `DataPC.forge` copy's index minus the sidecars 16 and 145: no record
    missing and none extra. So the base's entry set has not changed since that copy, and the copy's
    index can name the records.
- **Every one of `DataPC.forge`'s 1,054 Skeleton entries has an empty record** (`u16 0 | u16 0`,
  4 B, no items). That includes `BP_wStraps_Hill_MEDIUMVEST` (`1950483585608`), the Hill file's ID,
  and `Addon_body_samFisher` (`1934180672076`), R1's.
- **Vanilla `DataPC_patch_01`** (lane 2A's `live_backup`, SHA-256 `754F960E…8D75`, the vanilla hash):
  - 2,409 entries and 2,407 records; every entry but the two sidecars has one.
  - Its **2 Skeleton overrides carry empty records in the patch's own table.**
  - Of its 2,328 entries that override `DataPC.forge` entries, 2,246 carry a record byte-identical
    to the base's, and 82 carry a different one. 79 entries are new to the family.
- **`Tpri_Tops_SamFisher`** (LODSelector `1881031560046`, in `DataPC.forge`) has a 5-item record.
  It lists `1881031560047`, the `Tpri_Top_SamFisher_LOD0` that R2 replaces, and `1881031560355`
  to `…358`, which the Resources index (below) names `Tpri_Top_SamFisher_LOD1` to `LOD4`.
- **Neither `DataPC.forge` nor `DataPC_patch_01` holds `1881031560047`.** The R2 mesh lives in a
  Resources forge.

### VERIFIED — the Resources forges (install read, the same window)

Indexes and 145 tables only, no payloads, under a 1.8 GB cap.
- **`DataPC_Resources_patch_01.forge`**, still SHA-256 `8C295AFD…13BF` (vanilla):
  - 1,437 entries: 1,323 Mesh, 86 TextureMap, 26 CompiledMip and the 2 sidecars.
  - Its 145 is 13,443 B in 2 blocks, with 1,435 records that close exactly. **Every entry has a
    record**, and every record belongs to an entry.
  - **It holds none of 2B's three IDs**, and no Skeleton at all.
  - 1,379 of its entries override `DataPC_Resources.forge`: 1,303 meshes, 66 textures and 10 mips.
    1,362 of those carry a record byte-identical to the base's, 17 a different one, and none lacks
    one. 56 entries are new to the family.
  - Its mesh records list TextureMaps almost entirely: 7,888 of 8,351 items. The other 463 are
    IDs that neither Resources forge holds.
- **`DataPC_Resources.forge`** (23.6 GB, 2025-09-30): 123,571 entries. Its 145 is 835,276 B in 80
  blocks, with 123,569 records that close exactly and none missing.
  - **`Tpri_Top_SamFisher_LOD0` (`1881031560047`) is here and only here.**
  - Its record is 125 B, with **11 items**, every one tailed `01 00 00`:
    - the top's `Mask1`, `Diffuse` and `Normal` maps;
    - `LIB_CAMO_Splinter_DiffuseMap`;
    - `Tpri_Top_SamFisher_Decals_DiffuseMap_PC`;
    - the `Tpri_Top_SamFisher_Spine_` `Mask1`, `Diffuse` and `Normal` maps;
    - `0x14F43A3F3AF`, in neither Resources forge (other top meshes list it too);
    - `LIB_Cloth_Bandages_DiffuseMap` and `…_NormalMap`.
  - LOD1–4 (`1881031560355`–`358`) carry the same 11 items.

### What this means for each 2B entry

| test | entry put in the Resources patch | in vanilla Resources patch? | the record Ubisoft's tables give it | a step? |
| --- | --- | --- | --- | --- |
| Hill | `BP_wStraps_Hill_MEDIUMVEST` (`1950483585608`), from base `DataPC.forge` | no: a **new** entry, overriding across families | **empty** (base; every skeleton) | none needed *(inferred)* |
| R1 | `Addon_body_samFisher` (`1934180672076`), from base `DataPC.forge` | no: **new**, across families | **empty** (base; every skeleton) | none needed *(inferred)* |
| R2 | R1's file + `Tpri_Top_SamFisher_LOD0` (`1881031560047`), from base `DataPC_Resources.forge` | no: **new**, overriding its own family's base | **11 textures** | **add the record** *(recommended)* |

- **Hill and R1.** An ATK repack keeps the stale 145, so the two skeletons get no record. The
  record Ubisoft writes for any skeleton is empty, in the base and in `DataPC_patch_01`'s own
  skeleton overrides alike. So the patch lacks only an empty list. *Inferred:* the game loads a
  missing record as it loads an empty one. The cell crash
  ([2026-10-10 (fourth)](#entry--2026-10-10-fourth--a-wildlands-statue-renders-in-breakpoints-world-a-cell-override-needs-its-own-prefetch-record))
  was a cell with a 5,099 B base record. SylG5's modded forges booted with 1,490 entries missing from
  the Resources patch's own table (2026-10-04), and *Sling Positions*' skeleton overrides loaded
  there. Both of those points are SylG5's, and neither was re-checked here.
- **R2.** This is the shape that needs a record: a new patch entry whose base record is not empty.
  It is the same shape as lane 2A's kilt cloths, and Ubisoft gives every one of its 1,303 mesh
  overrides in this forge a record. **Without one, R2 changes two things at once:** the mesh, and a
  missing 11-texture record. A hang would then not say which of them failed. *Inferred, and
  untested either way:* the same textures are also listed by LOD1–4 and fetched with them, so a
  missing LOD0 record may well be harmless. The staged put-in has no prefetch step, so adding one is
  a proposal (below), not a change made here.

### Proposals, not made (in the hand-over note)

- **R2: add the mesh's record before the test (recommended).** Copy `1881031560047`'s record from
  `DataPC_Resources.forge` into the Resources patch's 145 with
  [`prefetch_write.py`](../tools/prefetch_write.py), as lane 2A does for its cloths: 1,435 → 1,436
  records. R2's put-in copies that PrefetchInfo into the unpack folder, and its take-out puts the
  vanilla one back. Our 145 writer has loaded in game before (W2b, W3).
- **Hill and R1: their empty records (optional).** This would match Ubisoft's pattern exactly at no
  cost beyond the same copy step. If the maintainer keeps these two without records, a Hill hang
  has one more suspect besides the blob, the missing record, and re-running Hill with the empty
  record tells the two apart.
- Building either needs one more read of `DataPC_Resources.forge`'s 145 (or the record rebuilt from
  the 11 items above). A copy of the vanilla patch's 145 (SHA-256 `F43465CA…CFF3`) is in this
  session's scratch folder, which a reboot can clear.

### Files

- Edited:
  - lane 2B step 2 in [`next-session.md`](next-session.md): the "two checks" paragraph, settled,
    and a prefetch note on R2;
  - [`examples/poncho-rig/README.md`](../examples/poncho-rig/README.md): the scope section, a
    prefetch note and the vertex count;
  - Template 8 in [`reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md): the
    seven hashes.
- Nothing in `tools/`, the staging folder or the install was changed. The scratch scripts
  (`seven.py`, `seven_where.py`, `pfi_2b.py`) stay in the session's scratch folder.

### Not verified / open

- Anything in game. Whether a missing 145 record loads like an empty one is still inferred, for
  skeletons and for meshes.
- Which of the seven the `…_Backbone` meshes weight, and the bone `bdba5c10`.
- **The 3-byte tail of a prefetch item.** The 2026-10-10 (fourth) entry read a mesh record's `01 00
  00` as a MaterialTemplate and `02 00 00` as a TextureMap, on MaungaNui's world meshes. Here all
  11 items of the samFisher top's record are TextureMap entries by the forge index, and every one
  is tailed `01 00 00`, as are the Resources patch's mesh records shown above. So that reading does
  not hold for gear meshes, and the tail's meaning stays open, as `prefetch_inspect.py` says.
- **Tool follow-ups, not made** (`tools/` was off this card's limits). `rebind_check` could:
  - print each flagged bone's record type and parent, so a FAIL like this one explains itself;
  - with `--spec` and `--donor` both given, report bones that only the donor uses as INFO. Its FAIL
    text, "the rig you transferred from is not the rig this skeleton drives", misleads for a new
    chain.

### Method note

**Ask the bone's neighbours before its name.** No dictionary had these seven hashes, and none
needed to. Their parents, the records that name them, and where their weight lands on the top
answered the question that mattered: what they do and whether a new chain owes them anything.

---

## Entry — 2026-12-03 (second) — ATK's GRB gates re-checked: `HairMesh`, `LODSelector`, the schema path, `Animation`, and what Compile writes after an error

**Trigger:** the FTC hub's card for five fact-check items:
- the three pages the 2026-12-01 (fourth) session found contradicting ATK 1.3.1's source;
- the coverage map's `#3683486083` row, and any rows the earlier 2026-12-01 entries had changed;
- lane 1's offline check 2.

**Offline only:** nothing in either install was read or written, nothing was repacked or launched,
and ATK's GUI was not run. Machine: SylDesk. ATK 1.3.1 (`E:\Anvil Toolkit\AnvilToolkit.dll`) was
decompiled with `ilspycmd -p` (11.1.0) into the session scratch (896 files), and one method's IL was
read with `ilspycmd -il`. Four small read-only probes loaded the DLL through `atk_bridge.start()`
(pythonnet). They checked reflection results and ran two methods in memory. One more script read
ATK's own `Lists\GhostReconBreakpoint.gfl` under a 1 GB Job Object cap. ATK's logic is described
here in our own words; no code is copied.

### VERIFIED — what ATK's GUI does with a type gated away from GRB
- `FileHandler.ProcessFile` reads the resource class's `SupportedGames` field by reflection (public,
  static, flatten-hierarchy) before it looks at the class's action. When the active game isn't in
  the list, it calls `HandleSchemaXML`.
- `HandleSchemaXML` passes any `Animation` or `AnimTrackBuiltinTracksTable` file straight to the
  Windows shell. It does the same with everything else when `ActiveSchema` is null, which for GRB it
  always is (item 2). The hand-off is `OpenInExplorer.OpenFile`, a `ShellExecute` of the file, so
  Windows opens it with whatever program owns the extension.
- Reflection on the loaded DLL shows which list the dispatcher actually finds:

  | Class | List found on | GRB in it | List |
  | --- | --- | --- | --- |
  | `HairMesh` | `HairMesh` | no | Unity, Syndicate |
  | `Mesh` | `Mesh` | yes | 14 games |
  | `LODSelector` | `LODSelector` | no | AC2, Brotherhood, Revelations, AC3, AC3Remastered, BlackFlag, Rogue, Unity, Syndicate |
  | `Cloth` | `SoftBody` | no | `SoftBody`'s nine |
  | `Animation` | `Animation` | no | empty |

### VERIFIED — item 1: `HairMesh` and `LODSelector`
- **`HairMesh`** is a `Mesh` subclass that declares its own list, hiding `Mesh`'s. Its reader is
  `Mesh`'s, but the GUI never sends a GRB hair mesh to it. Even in Unity and Syndicate the Mesh
  Viewer only previews hair: Export and Replace are hidden for a hair frame.
- **`LODSelector`**'s `Read` throws for any game outside its list, catches the throw and marks the
  resource `Failed`. Its `Write` prints the error instead. That is the `Failed=True` the 2026-09-17
  sweep saw on GRB. The reader models five LOD slots and per-game flag tails for the AC games.
  GRB's layout has eight descriptors and a seven-byte flag run
  ([`notes-entities.md`](notes-entities.md#lodselector)).
- **GRB's data, from ATK's own GRB file list.** `Lists\GhostReconBreakpoint.gfl` is 6,763,362 B,
  dated 2025-10-20, and decodes (LZMA) to 61,817,363 B. Per `GameFileList.Load`, it holds one record
  per resource (type id, 64-bit ID, name) under forge and container headers. It lists **1,053,342
  resources over 1,852 type ids**, exactly the type count of the 2026-09-16 census on SylG5:

  | Type | Type id | Records | Where most sit |
  | --- | --- | ---: | --- |
  | `HairMesh` | `0x7E6BE629` | **0** | — |
  | `LODSelector` | `0x51DC6B80` | 23,462 | MaungaNui 9,749; `DataPC` 6,763; Darkwood 3,693; Golem 2,989 |
  | `Animation` | `0x0FA3067F` | 23,039 | `DataPC` 21,333 |
  | `PhoenixData` | `0xDB8D8983` | 4,916 | `DataPC_extra` 4,907; `DataPC_extra_patch_01` 9 |
  | `Mesh` | `0x415D9568` | 74,204 | `DataPC_Resources` 74,184 |
  | `BuildTable` | `0x22ECBE63` | 7,855 | `DataPC` 6,370; `DataPC_extra` 1,474 |

- [`resource-types.md`](../reference/resource-types.md)'s two rows now say what ATK does and doesn't
  do for GRB, with these counts.

### VERIFIED — item 2: the schema path cannot run for GRB
- ATK embeds 14 `.schema` files, all for Assassin's Creed games. `DataStorage.SchemaFileNames` has
  ten keys, AC1 to Syndicate.
- **Run through ATK's own code:** with GRB active, `LoadSchema` returns and `ActiveSchema` stays
  null. The Syndicate control gets past the key check and into `Schema.Deserialize`, which then
  needs GUI state the probe doesn't set.
- `XmlUtils.CompileXml` refuses a schema-made XML with "Failed to compile XML." when `ActiveSchema`
  is null.
- The shader-graph export is a developer test entry (`Context_TestCompileShader_Click`). It reads a
  `MaterialTemplate` through the schema without a null check, and writes to a hard-coded
  `E:\Mods\Assassin's Creed IV Black Flag\…` path.
- `docs/11`'s paragraph now says "cannot run". The tooling-gap paragraph above it now also says that
  a GRB cloth never reaches the Mesh Viewer, because the dispatcher diverts it first.

### VERIFIED — item 3: ATK reads no GRB animation
- `Animation` has a binary reader, a writer and XML both ways, but its `SupportedGames` is empty, so
  `Read` throws for every game. The reader has one layout and no per-game branch. In the GUI an
  `Animation` goes to the shell.
- `docs/15` now says ATK does not read GRB animations; the 22 clips edited in place by mods
  (`install-edit-classes.md`) stand.
- `docs/15`'s stale "the name of `#3683486083` is unresolved" bullet is replaced. A verified note
  now says ATK has no `PhoenixData` class: neither its registry nor any decompiled source names the
  type or its id.

### VERIFIED — item 4: the coverage map and the outline, against the 2026-12-01 entries
- **I3:** the widgets are `PhoenixData` (4,907 in base, 68 in the post-update patch, SylDesk). The
  open item is now the format, and the first step diffs `PhotoModeDescription`'s base and patch
  copies. Ranking row 3 follows.
- **B4** and ranking row 12: `HairMesh` is settled (none in ATK's GRB list).
- **G1:** "records that change size" now cites the 2026-12-01 (second) correction: `CallPMC`
  (proof of load, SylG5) and Tenebrae's scope add (field-proven).
- **The header** gains how the GUI handles gated types, and the `.gfl`'s 1,852 type ids. *For the
  hub* marks its three items fixed.
- **The outline:** chapter 4 (the shell hand-off; `OverwriteFileBackups`; `HairMesh`'s own list as
  an exercise), 13 (B4 without `HairMesh`), 17 (the partial write) and 21 (`PhoenixData`).
- **Checked and left alone:** A6, B1, B2, B3, C3, E4, F1, G7 and the rest of the outline. None of
  them contradicts the first, second or third 2026-12-01 entry. G5 belongs to another session and
  wasn't touched.

### VERIFIED — item 5: what Compile does after `BuildTable.ReadXml` swallows an exception
- **Two routes reach the same code.**
  - *Compile* on an `.xml` (`FileHandler`, the `xml` case) calls `XmlUtils.CompileXml(path)`, which
    writes `<xml name>.BuildTable` beside the XML.
  - *Import* on a typed `.BuildTable` (`ScimitarFile.ImportXml`) calls `CompileXml(xml, target)`.
- **Nothing checks the failure.** `CompileXml` builds the object with `ScimitarClassReader.Read`,
  which returns the half-read BuildTable, and hands it to `ScimitarFile.Serialize`.
  `BuildTable.ReadXml` sets no `Failed` flag.
- **The write goes ahead.** `Serialize` calls `CreateBackup`, serializes in memory, then opens the
  target. `BuildTable.Write` catches its own exceptions and only prints them, so `Serialize` returns
  true and *Compile* prints "Finished compiling XML".
- **A failure in the column or row lists cuts the file short.** It leaves `DefaultSelections` as the
  parameterless `BaseObject`, whose `Value` is null, and `Write` hits that just after
  `ShuffleSelection`.
  - **Run in memory:** a GRB BuildTable in that state serializes to 22 bytes, with no exception: the
    ClassID, `63 BE EC 22`, `01`, 0 columns, 0 rows, `00`. ATK's console shows "Object reference not
    set to an instance of an object."
  - A failure inside `SubTables` writes a well-formed but short table (from source, not run).
- **A malformed tag goes the same way.** The streaming parser raises it inside `ReadXml`, so the same
  catch swallows it. **Run:** after a parse error, .NET's `XmlReader` sits in `ReadState.Error` and
  `Read()` returns false, so ATK's skip loop ends and the write goes ahead.
- **The *Import* route's check is inverted.** In the closure's IL, `CompileXml(…)` is followed by a
  `brfalse` that jumps past `throw new Exception("Failed to compile XML.")`. So *Import* shows
  "Saving Error: Failed to compile XML." when it wrote the file, and nothing when it didn't.
- **The `.bak`.** `CreateBackup` copies the target only when the target exists and
  `CreateFileBackups` is on. With `OverwriteFileBackups` on, it copies every time.
  - Both settings default to `True` (the `[DefaultSettingValue]` attributes and the shipped
    `.dll.config`), and both are `True` in SylDesk's ATK (`Settings.xml`).
  - *Restore* copies the `.bak` back and deletes it.
  - So the `.bak` holds the table as it was before the *latest* compile. Restore before compiling
    again.
- **Compile-on-repack.** `CompileXMLWhenRepacking` (default `False`, `False` on SylDesk) runs the
  same compile on `.xml` files at repack, straight into the container, with no `.bak`.
- [`buildtable-xml.md`](../reference/buildtable-xml.md#what-compile-writes-after-an-import-xml-error-traced-2026-12-03)
  has the trace in a new subsection, and its two table rows and recovery note are corrected. Lane
  1's check 2 is marked done in `next-session.md`.

### INFERRED
- GRB ships no `HairMesh` (the list covers one GRB version, one record per ID), and its hair is
  ordinary `Mesh`.
- Three field reports match this partial write, or a later read of a cut-off table: "it still
  replaces it", "lost 80% of the code lines" and "Unable to read beyond the end of stream". The
  inverted *Import* message may explain reports of "it errored but replaced it".

### Not verified / left open
- **No GUI run.** The message boxes and console lines are read from source, not seen. The in-memory
  `Write` run skipped `ReadXml`, whose catch opens a WPF box.
- What the game does with a cut-off BuildTable.
- **A lead for the hub: the type census can largely be built offline.** ATK's `.gfl` carries every
  resource's type id, forge and container, so most of the coverage map's "type census"
  infrastructure chip needs no install read, only ATK's folder. The list has no sizes,
  first-position counts or duplicates (one record per ID). It describes the GRB version ATK's author
  listed, not either install.
- **Two `resource-types.md` rows outside this brief.** `MaterialTemplate` is marked ✅, but ATK has
  no `MaterialTemplate` class: the ✅ only means its name is in the dictionary. `FacialSolverData`
  has no gate. Neither row was edited.

### Files
`reference/resource-types.md`, `docs/11-cloth-and-physics.md`, `docs/15-runtime-and-photo-mode.md`,
`meta/coverage-map.md`, `meta/textbook-outline.md`, `reference/buildtable-xml.md`,
`meta/next-session.md` (lane 1's check 2 only), and this entry. `linkcheck.py` reports 0 problems.
The probe scripts and the decompile stay in the session scratch.

---

## Entry — 2026-12-03 (third) — Weapon stats (G5): `GR_WeaponDBEntry` field-mapped and named, lane 1's checks 6 and 7 closed

**Question.** Coverage-map row G5 was "mentioned": the forum's weapon-stat edits were hex folklore
(offsets, "96 45", "the number before damage"). Can the offsets be confirmed by tool, the fields
named, and the community's claims sorted into verified, field-reported and wrong?

**Sources.** *Tier 1 Imports* `#mod-tutorials`, read in full, replies and screenshots included:
- White IVORson's stat-hex thread `1343727167598759976`: 705 messages, 2025-02-24 → 2026-10-23.
  Key replies: Stewart `1344793816904765511` (UI fire rate), `1344805616635482132` (reload is a
  float), `1345010254773092472` (damage at `1E7`); Nemesis `1348802062057603094` (reload "in the
  7C0 or 7D0 line"); KrautFritz `1402637239367766056` (fire rate), `1453480326473978018` (big
  magazines add recoil), `1453688344700649482` (the "Gauss entries"); Neurosaboteur
  `1403585192593068034` (4AC damage at `173`); AZER0 `1505265661809659954` (magazine capacity).
- Duke of Shao's M110 trigger swap `1302752877529534575` (33 messages) and hex primer
  `1302753691023052832` (6 messages).
- Tenebrae's DB-as-XML zip `1423456750438191154` (6 messages plus `DB_files.zip`, 1,004,358 B,
  SHA-256 `7c4e90c6…6cda`). It was saved to its own scratch folder and read only in memory
  (`zipfile`, Python `-I`); nothing in it was run or extracted.

**Method (SylDesk, offline).**
- **Data.** The staged vanilla patch DB from 2026-11-30: post-2026-10-08 update, 61,462 records,
  copied to scratch and hash-checked against the staging copy. The staging folder was not touched.
- **Extraction.** Every weapon-related type was extracted ATK-style (`00` FileHeader + payload)
  with `db_inspect.records()` and the game's own Oodle DLL.
- **Survey.** Scratch scripts located fields by anchors (context IDs, handle types, class CRC32s)
  rather than fixed offsets, because the 270 weapons come in 205 sizes.
- **Diffs.** `tools/db_inspect.py --diff` ran on `GR_BulletDBEntry`, `ProjectileGeneratorDBEntry`
  and `DBAmmoType` pairs, with a byte-run diff alongside.
- **XML alignment.** A scratch aligner walked the XML's typed leaves in order and found each value
  in today's bytes.
- **Names.** The XML's hashed names were resolved by CRC32 over ATK 1.3.1's name dictionary
  (`tools/atk_hashes.py`).
- **Type codes.** ATK's `PropertyRegistry` was decompiled (ilspycmd) for the dynamic-property
  type codes.

### VERIFIED (tool output on the vanilla DB)
- **Damage** is `v_iOptimalDamage_Pivot`, a `ContextualValue_U32`.
  - Its default is written **after** its three variations (`IsInPVP`, `IsInRaid_IsBossFight`,
    `IsInFFA`). It sits at `0x1E7` in 179 weapons and `0x173` in 25; it was found in 211 of 270.
  - Width: `u32`. The variation tag is `0x00070000`, which is `Unsigned_32` in ATK's
    `PropertyRegistry`, and the XML says `Unsigned32`. Vanilla range 15–180.
  - The "number before damage" (`0x1E3`) is the FFA override.
- **Fire rate** is the `u16` `v_iRateOfFire` at `0x0E` in all 270 records. The gunsmith's fire
  rate is a different float, equal to it in 180 of 222 weapons.
- **"96 45"** is the upper half of the float `00 00 96 45` = 4800.0. It is written into
  `v_fAdjustementVariable_Pivot`, a 10-float array: slots 1–4 and 7–8 are the gunsmith bars the
  community labels accuracy, handling, range, displayed fire rate, mobility and recoil.
- **Reload** is `v_fReloadDuration`, the float right after the **last** `GR_BulletDBEntry` handle.
  The handle array is a `u32` count plus handles; the count matches the handles in 269/269.
  Marksman rifles carry two bullets, so "the float after the bullet ID" misreads on them.
- **Zero/drop** (silasinator) are `v_fOptimalRange_Pivot` and `v_f0Range_Pivot`. The "speed"
  float is `v_fMuzzleVelocity_Pivot`; its game-mode variation is ×1.2 in 159 of 203.
- **Calibre and magazines.**
  - Calibre is the `v_AmmoTypeDB` handle. The six player calibres share their high ID bytes.
    Wildcard_Luke's chart is exact.
  - `DBAmmoType` holds a `u16` at `0x38`: 9mm 250, .45 300, 5.56 350, 7.62 350, .308 120,
    12g 100.
  - Magazine capacity is a `u16` at `0x8D` in the 39 records of 161 bytes.
- **`CompatibleAttachmentSet` (check 6).** 2,430 sets parse with 0 failures, 9 per weapon. In 267
  of 270 the order is Barrel, Magazine, Muzzle, Rail, Scope, Stock, Trigger, UnderBarrel, then an
  empty 9th. The trigger IDs `…78/7A/7C/7D 7F 55 D4 2F` are `Single_Burst3`, `Single_Single`,
  `FullAuto_Burst3` and `FullAuto_Single`.
- **`GR_BulletDBEntry` is cosmetic.** The 29 bases are tracer `TrailFXPack`s plus shell-casing FX;
  the 60 children are only a shell-FX handle. The one exception, `Ammo_SNIPER_BASE_MarksmanSkill`,
  carries a `StatModulation`. Outside raid-boss fights: damage +200, penetration capital +100000
  ×2, recoil energy ×1.7. In them: damage +500, range +100, armour penetration +100 ×2.
- **Tenebrae's XML (check 7).**
  - Names: ATK's dictionary resolves 158 of 171 hashed names, and every resolved prefix agrees with
    its leaf type.
  - Order: the AK47 and M4A1 records align with today's bytes leaf for leaf (160 and 191 non-zero
    leaves; 3 explained misses each). So their values have not changed since 2025-10.
  - Index: the container XML is `AllEntries` only. 48,966 of its 77,606 references are records in
    our patch DB; 28,352 point outside it.
- **Posted files.**
  - ajaxf50's P320 is byte-identical to vanilla.
  - Duke of Shao's M110 offsets are still exact.
  - White IVORson's MPX, AZER0's MK17_CQC and Siki3110's re-points are diffed field by field in
    `weapon-stats.md`.

### FIELD-REPORTED (not tested here)
- What each edit does in game: damage, fire rate, zero/drop, reload, ADS speed, aim sensitivity,
  sound radius, calibre swap.
- That the "96 45" slots change only the gunsmith display (sirnicholas0, Tenebrae, goodguyblitz).
- That magazines are shared between weapons (KrautFritz).

### INFERRED
- The `_Pivot` fields replaced older plain copies (`v_iOptimalDamage` 42 vs `…_Pivot` 30 on the
  AK47). Evidence: flags named `m_bNeedPostDeprecate*Pivot`, and every effective community edit
  touches a pivot field or the fire rate.
- Re-pointing a bullet changes only tracer and casing look, plus the marksman bonus.
- Launcher damage lives in `GR_DBExplosionParams`.

### Contradictions recorded (in `weapon-stats.md`)
- Duke of Shao labels `7C` "semi/burst"; it is `FullAuto_Burst3`.
- Mauricio M's 416 recipe (`7D` → `7C`) runs backwards against vanilla.
- Mauricio M's "reload" at `0x251` is the muzzle-velocity variation.
- Damage: byte vs `u32`.
- Tenebrae's ATK-stamped XML of DB records vs docs/14 §2's finding that no ATK class writes DB
  records as XML. Both can be true; the code path is open.

### Tool follow-ups (not fixed; `tools/` left alone)
- `db_inspect.py --diff` reports only float-plausible fields, so integer and ID edits vanish: a
  posted MP7 differs in 19 bytes with 0 fields listed, and `DBAmmoType` in 6 bytes with 0.
- It shows the `u16` fire rate at `0x0E` as a float at `@13`.
- It can't compare two weapons, since `GR_WeaponDBEntry` comes in 205 sizes.
- A weapon-aware walker should locate fields by anchors as `weapon-stats.md` does: the context IDs,
  the UI-config handle, the last bullet handle.

### Files
`reference/weapon-stats.md` (new); one paragraph in `reference/hex-item-swaps.md`;
`reference/community-tutorials.md` (four rows absorbed, inventory and next picks trimmed);
`meta/coverage-map.md` (G5 and its ranking row); `meta/next-session.md` (lane 1 checks 6 and 7
only); this entry. The scratch scripts and the zip stay in the session's scratch folder.

---

## Entry — 2026-12-03 (fourth) — A test harness for "repack, launch, look": how GRB launches on SylDesk, and a watcher that sorts the outcome

**Trigger:** the FTC hub's card. Turn the keyboard tests into runs the hub can start with the
maintainer's yes. Layer 1 (watch the launch) is built; layer 2 (input) and layer 3 (a memory probe)
are designs; layer 4 (repacking without the GUI) lists options. Write-up:
[`test-harness.md`](test-harness.md). Tool:
[`../tools/grb_launch_watch.py`](../tools/grb_launch_watch.py).

**Nothing was launched, repacked or written to the install.** Every install read was a file or
registry read on SylDesk. ATK was open throughout, so no forge was hashed or read.

### VERIFIED — files read on SylDesk
- **IDs and exes.** Steam app **2231380**, Ubisoft product **62412**. `GRB.exe` (DX11) and
  `GRB_vulkan.exe` were both rewritten by Steam on 2026-10-08.
  - The manifest reads buildid `25349072` and `AutoUpdateBehavior 0`.
  - The build string `ChangeList:7793716` is still at `0x50A8F90` of `GRB.exe` (a 200-byte read).
- **The launch is a hand-off, and Ubisoft Connect's log names the game's pid.** `launcher_log.txt`
  logs each run as:

  ```
  Game with process id N connected
  has been started with product id 62412
  disconnected
  ```

  It holds 81 launches. `api_r1_log.txt` gains one line per launch, stamped with the same pid. This
  matches the two-`GRB.exe` pattern logged 2026-10-10 (second).
- **The game's window classes are fixed.** From `ReShade.log`:
  - `ScimitarSplashScreenWindow`, then `ScimitarEngineWindowClass`, 8 s apart;
  - then a **windowed** D3D11 swap chain at 1584×861, `SwapEffect 0`, `BufferCount 1`.
- **Window settings.** `GRB.ini` is in the OneDrive-redirected Documents folder: `WindowMode=0`,
  1584×861, `BackgroundFpsLimit=20`. `GRB-SylG5.ini` next to it is `WindowMode=1` at 1920×1080.
- **ReShade 6.6.2 runs in the game as `dxgi.dll`.** It hooks DirectInput 8.
  - `KeyScreenshot=44` (PrintScreen) with `SavePath=.\`, so a ReShade screenshot lands in the install
    folder. The harness never presses it.
  - `KeyOverlay=36` (Home).
- **Crash evidence and where it goes:**
  - `<install>\graphicstatedump.txt` (rewritten by a crash; last 2026-10-10 13:45);
  - `<install>\logs\client_crash_reporter.txt`, pointing at `%TEMP%\Ubisoft\Exception_*.breport`;
  - no GRB dump in `%LOCALAPPDATA%\CrashDumps`, and no WER `LocalDumps` key for it.
- **A one-byte `BOOT` file** (`0x01`) in `Documents\My Games\Ghost Recon Breakpoint`. Its meaning is
  unknown; the watcher records it before and after a run.
- **Default bindings use DirectInput scan codes.** `DefaultBindings.map` maps W/A/S/D = 17/30/31/32
  and Esc = 1. So synthetic keys would have to be `KEYEVENTF_SCANCODE` events.

### VERIFIED — the watcher, by its selftest (33 checks, SylDesk)
Stand-in processes register both window classes and act out each case:
- menu;
- world;
- splash hang: killed by PID, a pinned take-out run, the end check run;
- not responding;
- a frozen picture;
- a `0xC0000005` crash;
- a hand-off to a child process.

Also checked:
- the PNG writer, the change measure and reference matching;
- runbook-block extraction, including fences indented in list items;
- pin refusal after an edit;
- the log tail across rotation;
- the guards.

`probe` ran read-only against the real install and launcher. It found the build string, the window
mode, and ATK running.

### COMMUNITY-REPORTED (web, 2026-12-03)
- **No offline mode.** GRB needs Ubisoft's servers even solo. An unattended run needs Ubisoft Connect
  signed in.
- **Steam offers a DX11/Vulkan picker at launch.** `-dx11` is reported not to work, so a `steam://`
  launch would wait on the picker unless the launch option forces one exe.

### INFERRED, untested
- `PrintWindow(PW_RENDERFULLCONTENT)` captures the windowed DX11 swap chain.
- Starting `GRB.exe` directly ends in the same two-process pattern.
- What `WindowMode=0` means (windowed is inferred from the swap chain), and what `-popupwindow` does.
  One SylDesk Steam account sets `-popupwindow` for 2231380.
- Past runs set the hang thresholds, and they overlap in one place: the menu (568 MB read) and the
  34 % boot stall (611 MB) look the same by read volume. So a first settle is labelled `menu?`
  until a labelled screenshot confirms it.

### Built
- `tools/grb_launch_watch.py`: `--selftest`, `probe`, `watch`, `hook show|pin`, `check`, `ref add`.
  It writes a run folder outside the install and the repo: `report.md`, `report.json`, samples,
  PNGs.
- Hooks for lane 2A and lane 4: `tools/harness/lane2a.hooks.json` and `lane4.hooks.json`.
  - Each hook is the runbook's own take-out block, extracted at run time and pinned by SHA-256.
  - The launch and end checks repeat the runbooks' IN SYNC and hash checks.

### Not done / open
- **Never run against the game.** Real capture, real thresholds, `--launch`, the kill and the
  take-out on the install are untested.
- **The `check` commands were not run on the real forges.** They need an announced window, and ATK
  was open.
- Layer 2 recon needs a granted window with the maintainer present (`test-harness.md` §4). Layer 3 is
  a design waiting on lane 5's CE recon. Layer 4 is the maintainer's choice; the recommendation is
  (c) now, then (b) with the harness as the forge writer's P3 rig.

### Files
`meta/test-harness.md`, `tools/grb_launch_watch.py`, `tools/harness/lane2a.hooks.json`,
`tools/harness/lane4.hooks.json`, and this entry. A `tools/README.md` row and section were written,
then withdrawn later the same day: the hub adds README rows at merge (next entry).

## Entry — 2026-12-03 (fifth) — The harness splits into four layers: the interface contract, S1's put-in as a hook, and an orchestrator

**Trigger:** two hub messages after the entry above.
1. The first test the harness exists for is **lane 2A S1a**. The maintainer wants the harness finished
   before it runs. S1 had been put in, repacked in ATK, verified, and taken out again **before any
   launch**. The exact ATK-repacked forges were saved to `S1_repacked\`, with a put-in block that is
   file copies only.
2. **The maintainer put more sessions on the harness.** Layers 2 (input), 3 (memory probe) and 4
   (headless repack on copies) each have a session, a tool and a notes page. This branch keeps
   layer 1, the orchestrator and the design page. The maintainer also asked for each layer to fan out
   its own subagents. Here, one wrote layer 1's contract conformance and one wrote the orchestrator.

A live window for layer 3 was open during this work, with the maintainer playing GRB. So nothing here
attached to GRB, screenshotted it, ran a hook, ran a heavy job, or ran a selftest that opens windows.

### VERIFIED — files read on SylDesk (no install reads)
- **`S1_repacked\README.md`** (the hub's, 2026-12-03):
  - the S1 forges are `69B41D46…5BA5` (831,913,984 B) and `EBAFF45E…7AB4` (44,105,728 B);
  - they were IN SYNC at 2,411 and 117 entries when saved;
  - **S1 has never been launched**;
  - the put-in block copies both forges, the S1 `.data` and the edited 145 tables into the install and
    its unpack folders, under the lane README's variables.
- **Pins,** computed with the watcher's own extraction code:

  | Hook | Pin | Note |
  | --- | --- | --- |
  | S1's put-in, with the lane README's `Variables` assignments as its prelude | `40072D61…F47C` | the extracted script was read line by line against both READMEs |
  | lane 2A's take-out | `940B654B…5522` | unchanged since it was pinned |
  | lane 4's take-out, against main's `next-session.md` at `6cd01a8` | `4985E209…8C7F` | the same as this branch's copy, so merging doesn't disturb it |

### Decided (by the hub, for the maintainer)
- **Layer 4 is a headless ATK repack on copies,** checked against `S1_repacked\`: option (a) of
  `test-harness.md` §6, kept off the live forge.
- **`tools/README.md` rows are added by the hub at merge.** This branch's README edits were withdrawn.

### Built
- **The interface contract v1** (`test-harness.md` §10). Every tool:
  - prints one JSON object on stdout and logs to stderr;
  - carries the keys `tool`, `cmd`, `contract`, `ok`, `error`, `pid`, `run_dir` and `granted`;
  - shares `--pid`, `--run-dir`, `--granted` and `--selftest`;
  - uses exit codes 0 ok, 1 negative, 2 usage, 3 no GRB, 4 internal, 5 refused by a guard. Codes 0–4
    are layer 3's proposal; 5 was added so a refusal is never mistaken for a failed test.

  It went to the three layer sessions directly. A copy for reading before merge is in the hub's notes
  folder.
- **Hooks schema 2:**
  - `hooks.putin` alongside `takeout`;
  - `prelude.runbook`, so S1's put-in block can take its variables from the lane README one folder up;
  - `checks.start`, the state a put-in expects.

  `tools/harness/lane2a-s1.hooks.json` is the first file on it: start = vanilla, launch = S1's hashes
  and IN SYNC, end = vanilla.
- **The orchestrator's sequence** (`test-harness.md` §11), in which every path after a put-in ends in
  the take-out:
  1. pre-flight;
  2. put-in, then the launch checks;
  3. launch and watch until the world;
  4. layers 2 and 3 side by side;
  5. quit, and watch until exit;
  6. take-out, then the end checks;
  7. the verdict.

  The one exception: a game still alive at the end stops the run as `test-still-in`, with no take-out.

- **Layer 1 on the contract** (a subagent's work, reviewed here):
  - every command emits JSON with exit codes;
  - `hook run` for `putin` and `takeout`;
  - `watch --pid` with `--until exit`;
  - `--run-dir`;
  - a window-free selftest.

  Read here: the kill paths (the game by image name only without `--pid`, everything else by PID),
  the guards, and the stand-in windows.
- **Two bugs found while building the orchestrator, both fixed:**
  - A late attach was timed from the game's start. Attaching to a game already in the world would
    have fired `boot-timeout` on the first sample, and with kill-on-hang on it would have killed a
    healthy game at the end of every run. It is now timed from the attach, and starts at `world?`
    when the engine window exists and reads are past the world threshold.
  - `report.json` was scrubbed **after** `json.dumps`. JSON doubles each backslash, so the profile
    path slipped through (checked here with a direct test: the old code leaks it, the new doesn't).
    It now scrubs every string before dumping.
- **The stand-in windows of the first selftest were the maintainer's "colour blocks".** They showed
  over ATK earlier the same day. Each was a 160×90 topmost popup on the top edge, half white or dark
  grey and half a cycling colour. They now sit past the right edge of the virtual desktop, not
  topmost, captured with `PrintWindow` only.
- **The orchestrator,** `tools/grb_harness.py` (a subagent's work, reviewed here):
  - `plan` and `run`;
  - the take-out gate (the last watch's `alive` is not true and `probe` lists no GRB);
  - a ready-file handshake, so layer 2's walk starts only once layer 3 samples, since finding the
    buffer takes 12–22 s;
  - a primary verdict from layer 3, with layer 2's camera metric as a reported cross-check;
  - S1a's spec, `tools/harness/s1a.run.json`.

### VERIFIED — by selftest on SylDesk (no game)
- `grb_launch_watch.py --selftest --no-windows`: **60/60**.
- **The full `grb_launch_watch.py --selftest`: 84/84,** after the hub's all-clear, with the
  stand-ins off-screen. `PrintWindow` does show an off-screen window's updates: the "menu screenshot
  isn't black" check passes.
- `grb_harness.py --selftest`: **346/346** on fake tools, 21–60 s depending on load. That includes
  every §11 path, the bound overrun, both ready-file cases, the repack failure, every
  standing-phase and aborted-drive case, and the maintainer cues. It also loads every shipped
  `tools/harness/*.run.json`. On its first run that caught `s1a.run.json` with two warnings: its
  cross-check and segments read `grb_drive.py`, which no in-world step of a no-drive spec runs.
  Both moved to the pad option.
- `plan` on `s1a.run.json` and `s1a-pad.run.json`, once the four harness branches had merged:
  both pins **MATCH**, no problems, every step ready (13 and 15 steps). Before the merge,
  `s1a-pad` reported its pre-flight tool `grb_drive_pad.py` missing, as it should.
- `grb_harness.py plan tools/harness/s1a.run.json` (read-only `hook show` only): both pins **MATCH**
  against the real runbooks, no problems. Layers 2 and 3 are noted as skipped until their branches
  merge.

### REPORTED BY THE LAYER SESSIONS (pinned into §10.2, not re-checked here)
- **Layer 2:** `grb_drive.py run --script kilt-motion` (about 17 s of motion, half-size frames by
  default) and `run --script quit`, which posts `WM_CLOSE`.
- **Layer 2's live window** (GRB pid 55120):
  - The quit **worked**: GRB exited 3.0 s after `WM_CLOSE`, with no dialog and no confirm key.
  - Capture works with GRB in the background.
  - **Injected keys are unreliable.** With GRB checked to be in front before every event, scan-code W
    moved the character in **2 runs of 6**. In one failed run, layer 2's frames and layer 3's buffer
    independently showed no motion. Posting `WM_KEYDOWN` to a background GRB does nothing. What
    separates the two runs that worked is unknown.
  - The maintainer doesn't want GRB kept in front.
  - **So S1a has no drive.** The orchestrator gained `cue_before` and `cue_after` on the probe step,
    lines said loudly on stderr for the hub to relay. The maintainer stands still in third person
    while the probe samples, and the whole-run median, which is then a standing median, decides.
- **Layer 2, after the window (`62f49eb`):** `kilt-motion` now checks its own frames. If the largest
  change in a walk, sprint or turn frame is under `--min-motion` (2.0) times the largest change
  within stand, it exits 1 with `abort_kind: did_not_arrive`. Offline against the five live bursts:
  ignored 1.32, 1.48, 1.33; walked 2.61, 4.97. The 2.0 line is **inferred** from five bursts at one
  spot. The orchestrator, unchanged, reads that exit 1 as an aborted drive and judges the standing
  phases it reached, which are then idle standing. Whether it should force a rerun instead waits on
  the decision about driving GRB without focus.
- **Layer 2's pad window** (`grb_drive_pad.py`, `7836105`, a ViGEm Xbox 360 pad, relayed by the
  hub):
  - With GRB in front the pad acted in 4 runs of 4; in the background, 0 of 1. **Inferred:** GRB
    reads the pad only while it is the active window.
  - In dense foliage `did_not_arrive` under-read two real walks (1.99, 1.92).
  - A "Controller Connected" box was drawn into the frames in three runs.
  - One run lost the foreground for about 2 s.
  - Layer 2 then pinned `grb_drive.py run --script kilt-motion --input pad` (`050fa24`). It uses
    the same phase names and JSON, its guard skips its own pad's slot, and it exits 4
    `pad_unavailable` with no bus. It has been tested offline only. The option spec
    `s1a-pad.run.json` uses it. S1a's default stays self-paced until the maintainer chooses.
  - The orchestrator gained a spec-level `preflight` list, read-only steps run before `check
    start`. `s1a-pad` uses it for `grb_drive_pad.py probe`, so a machine without the ViGEm bus
    stops before the put-in, not after a launch.
  - **Layer 2's Part A** (`--input pad`, live, relayed by the hub) missed layer 3's sample. The cue
    reached the maintainer about 29 s late, a fresh launch's locate took 30.9 s (19–22 s that
    morning), and a 30 s fallback ran the drive before the probe sampled. Part A also gave a
    false `did_not_arrive` at night (1.84).
  - So the orchestrator's default ready wait went from 45 s to **60 s**, as layer 3 asked,
    still counted from the probe's own start. Both shipped specs now use 60 s.
  - `s1a-pad` asks for the click in its first cue and gives the drive `--wait-focus 45`, since
    10 s would refuse a late click. It samples 60 s, and its cue asks for daylight too.
  - The selftest checks the default, the shipped specs and a run with no `ready_timeout`:
    346/346. **Inferred:** 60 s and 45 s fit one morning's numbers, and a slower machine or
    relay may need more.
  - Part A's run A1 otherwise ran all 7 phases, and the pad plugged and unplugged cleanly. A layer 2
    bug (`ops_ms` didn't count pad holds) cut its frame burst mid-sprint; it's fixed on layer 2's
    branch. Part B's fake activation with GRB in the background moved nothing, though GRB showed
    its "Input device connected" toast.
  - Night hurts only layer 2's frame checks. The verdict is layer 3's memory reading, so a
    brightness guard belongs in layer 2, and `s1a-pad`'s cue asks for daylight meanwhile.
  - B3: activation and focus messages posted to the background GRB got the toast, no movement.
    Background control stays open; in front with the pad works.
  - A lightning flash gave layer 2 a false `moved` (ratio 22.62: the check takes the max over the
    moving frames). The verdict reads layer 3, so it isn't affected, but a false `moved` hides a
    no-motion run as clean. **Inferred:** layer 3's spread per phase (0.757–0.760 standing,
    0.721–0.893 walking, in its calibration) could check motion without light; not built.
- **Layer 3, live on vanilla:**
  - `kilt --seconds 10` took about 32 s, 12–22 s of it locating the buffer;
  - the buffer is character-local, with Z up;
  - `ratio_to_rest` read 0.76 and 0.95 idle, 0.59–0.92 walking, about 0.2 crouching;
  - `--ready-file` is agreed.

  So the verdict thresholds (rides-up ≤ 0.3, hangs-normally ≥ 0.6) are placeholders.
- **Layer 3's vanilla calibration** (a fresh launch, the female kilt, human-driven, 899 of 900
  samples valid, `rest_drop` 0.5875 m). `ratio_to_rest` medians:

  | Phase | Median | Spread |
  | --- | --- | --- |
  | idle as spawned | 0.758 | — |
  | walking | 0.836 | p10–p90 0.721–0.893 |
  | crouch, held | 0.303 | — |
  | standing after moving | 0.970 | — |

  - The hem sits at about 0.49 m in both standing phases, and the waist moves. The frame is anchored
    at the root, not the pelvis.
  - About one sample in 800 is a single-frame waist spike.
  - **So the verdict now judges standing phases only,** by the median. Layer 3 (`30e1b4d`) and
    layer 2 (`d4c547b`) added wall-clock anchors so the samples line up with the phases. Vanilla
    standing never went below 0.75, which leaves the ≥ 0.6 line some margin.
  - **A drive that aborted is judged on the phases it reached,** or is `unclear`. It never falls back
    to the whole-run median: a mostly idle run would read as "hangs normally" for the wrong reason.
    Only a run with no drive at all, the maintainer moving the operator, is judged by the whole-run
    median.
- **Layer 4:** `atk_repack.py repack` and `compare` on copies. S1's two forges came out equivalent to
  `S1_repacked\`, except for the tie order of three entries. The expected forge must itself be an
  ATK repack.

### Not done / open
- **Still never run against GRB.** No harness launch yet, and the `check` stages have never hashed
  the real install. Only the selftests and `plan` (read-only) have run.
- **The verdict's thresholds are provisional.** Layer 3's human-driven vanilla numbers back them
  (standing never under 0.75); a scripted calibration run waits on the open decision about driving
  GRB without focus (`test-harness.md` §8).
- The notes pages of layers 2–4 are named in code, not linked, until their branches merge.

### Files
`meta/test-harness.md` (status, the layer table, §3.5, §3.7, §3.8, §6, §7, §8, §9, and the new §10–§11),
`tools/grb_launch_watch.py`, `tools/grb_harness.py`, `tools/harness/lane2a-s1.hooks.json`,
`tools/harness/s1a.run.json`, `tools/harness/s1a-pad.run.json`, and this entry. `tools/README.md` is back to its state at `6ab413b`.

---

## Entry — 2026-12-03 (sixth) — Headless ATK repack (harness layer 4): ATK's own engine without the GUI, every differing byte explained, and a structural compare

**Question.** Every in-game test starts with the maintainer repacking in ATK's GUI. Can the
harness do that step from a command line, through ATK 1.3.1's own code, on copies, without ATK
writing anywhere it shouldn't? And since ATK's repack isn't byte-reproducible, how does a harness
tell that a repack came out right?

**Method (SylDesk, copies only, no ATK GUI, no game launch).**
- **Loading ATK.** `AnvilToolkit.dll` was loaded through `atk_bridge.start()`/`arm()`
  (pythonnet). ATK's own `ForgeFile.Deserialize` and `ForgeFile.Serialize` were called by
  reflection, the methods the GUI's Unpack and Repack call. The headless settings were set in
  memory and never saved. Oodle came from a hash-checked scratch copy of the game's DLL.
- **Inputs.** Scratch copies of the vanilla `DataPC_patch_01` and `Bootstrap_Split` patch forges
  from `D:\GRB_Backups\2026-11-30_lane2a\live_backup\`, hash-checked. The S1 put-in was done into
  copies of the unpack folders, as the lane 2A README does it.
- **The answer key.** The maintainer's two GUI repacks in `S1_repacked\`.
- **Byte diff.** A scratch differ classified each differing byte by where it sits in the answer
  key's layout. ATK's decompiled source (`ilspycmd`: `ForgeFile`, `FileSet`, `ForgeEntry`,
  `DataFile.CreateForgeEntry`, `CRC64`, `OodleDllResolver`) explained each class of difference.
- **The ATK folder.** Snapshotted before and after: names, sizes and write times. ATK's
  `user.config` and `%LOCALAPPDATA%` were checked too.
- **The tool.** The result is [`tools/atk_repack.py`](../tools/atk_repack.py). It is built to the
  harness contract v1 (`meta/test-harness.md` §10 on branch `test-harness`) and was run the way
  the orchestrator would call it.

### VERIFIED (tool output on copies)
- **Headless unpack.** IN SYNC, 2,409 and 115 entries. The PrefetchInfo hashes match the lane 2A
  README.
- **Headless repack of the S1 folders.** IN SYNC, 2,411 and 117 entries. `prefetch_inspect` shows
  both kilt records `[040000]` in both forges, and the sizes equal the GUI's to the byte.
- **Three things differ from the GUI's forges, and nothing else:**
  - each record's `TimeStamp`: the repack time, one value per run;
  - each record's `UMACHash`: ATK's CRC64 of the file's absolute path, `FullName + "\" + name`,
    ASCII, case-exact;
  - in `Bootstrap_Split`, the order of the three files numbered `1_-_`. ATK sorts on that number
    after a parallel listing, so ties land in varying order: 1 run in 7 differed.

  `DataPC_patch_01` differs in 23,975 bytes (UMACHash 19,153, TimeStamp 4,822).
  `Bootstrap_Split` differs in 302,019, almost all of it the swapped kilt and hair entries.
  135 UMACHash bytes agree by chance: the CRC is affine, and the 81 name lengths give one XOR value
  each.
- **Fed the three inputs, ATK's engine gives the GUI's bytes.** The "pinned" engine is ATK's own
  `CreateForgeEntry` and private `Serialize27`. Fed the GUI's timestamp, its path
  (`…\Ghost Recon Breakpoint\Extracted\<forge>`) and its tie order, it gave both `S1_repacked`
  forges byte-identical: `69B41D46…5BA5` and `EBAFF45E…7AB4`.
- **ATK's backup is an unpack step.** `Deserialize` copies the forge once into
  `<forge's folder>\Backups\`. A control run with `CreateBackups` on proved the location.
  `Serialize` makes no backup. With the switch off in memory, nothing was written into
  `E:\Anvil Toolkit\` (138 entries unchanged), nor into `user.config` or `%LOCALAPPDATA%`.
- **ATK's Oodle loader isn't thread-safe.** A cold repack of the 2,411-file folder failed with "A
  resolver is already set for the assembly": `Serialize` reads in parallel chunks, and two chunks
  raced in `OodleDllResolver`. Loading Oodle once up front fixed it. The GUI never races. Opening
  a game sets `OodleLocation` to the game exe's folder. Then `GameExplorer`'s constructor resolves
  Oodle on the UI thread (`new Manager(initialize: true)`) before any forge action. So the race is
  headless-only, and the fix does what the GUI does. A second-reader subagent found this in the
  decompile; I re-checked it.
- **Headless ATK reads its compiled-in defaults,** not the GUI's `Settings.xml`. That file has
  `EnableCompression = False` and `CompressionRatio = 0`, and it was saved 25 minutes before the
  S1 GUI repack, so that repack ran under them. A forge repack copies containers verbatim, so
  neither setting touches it. Later the same day the maintainer chose to turn compression back on
  (`True`, `1`); the notes record this as decision point 4, resolved.
- **ATK's index constants.** `ForgeEntry`'s info record (192 bytes) holds, after `Name`:
  `SCCStatusData` `+172`, `MetaFileKey` `+176`, `SCCStatusAttributes` `+184`, `IsHidden` `+188`.
  - Every record of every ATK-built forge here has `2, 2, 1`: the GUI's and ours, seven forges'
    worth.
  - Every record of both vanilla patch forges has `4, 4, 0`.
  - The two int32s at `+28`/`+32`, which ATK discards on read, are the next and previous
    positions. Ubisoft ends the chain with `-1`; ATK writes the count.
- **`compare`, the harness's check.** It matches entries by ID and checks name, type, length,
  data SHA-256, the info bytes apart from the run and position fields, the header and the size.
  - Our default-engine forges are equivalent to `S1_repacked`. `DataPC_patch_01` is identical
    except for the run fields.
  - `Bootstrap_Split` is equivalent with the order ignored, and not equivalent under
    `--strict-order`.
  - The pinned forges are byte-identical.
  - Vanilla against `S1_repacked` is not equivalent: 2 records missing, the PrefetchInfo changed,
    and all 2,408 shared records flagged under `index_fields` at `+172/+184/+188`.
- **The guards.** An output inside the install or ATK's folder gives exit 5, checked against the
  real install path. An `--out` outside `--run-dir` gives exit 2. A `--max-seconds` timeout gives
  exit 1 and names the `.partial` it left.
- **A second-reader code review caught two safety holes, fixed the same day.**
  - `--selftest --work <existing folder>` deleted that folder at the end. The guard never asked
    whether a protected root sat inside the path, so `--work H:\SteamLibrary` would have deleted
    the install.
  - `\\?\` and `\\localhost\C$` spellings got past the guard.

  The guard now refuses UNC, device and stream spellings. It also tests "inside" by volume and
  file ID. And it refuses any folder the tool may delete when that folder holds a protected
  root. Nine smaller findings were fixed too; one is that `compare` now checks the skeleton,
  every byte outside the entries, byte for byte. A probe re-ran each finding: 26 of 26 pass. No
  probe touched an install or ATK. Re-run with the skeleton check, every S1 compare is
  unchanged: `DataPC_patch_01` default is equivalent and differs only in the run fields, and the
  pinned forge is byte-identical (after the hub's all-clear, copies only).
- **The selftest.** 21 checks on a synthetic raw-block forge, all pass, with no game data and no
  Oodle needed.
- **Memory.** Peaks of 182–243 MB commit for the 832 MB forge, under the contract's 1.5 GB cap.

### INFERRED
- The game ignores `UMACHash`, `TimeStamp`, `IsHidden` and the SCC status fields. ATK rewrites
  them all, and modded forges load. Not isolated.
- The game doesn't care about entry order within a forge, since identity is the ID. Not tested in
  game.
- *Withdrawn:* the first draft inferred that the GUI could hit the Oodle race too. The decompile
  says it can't; see VERIFIED above.

### Open, for the maintainer (written down, not decided)
The notes page lists seven decision points. Among them:
- whether a harness may ever write a live forge (today: never, no override);
- which engine the harness uses;
- how put-in files are numbered, so the tie order is determined;
- how strict the harness's check is.

The GUI's compression settings were point 4. The maintainer resolved it on 2026-12-03 by turning
compression back on.

### Files
[`tools/atk_repack.py`](../tools/atk_repack.py) (new) and
[`meta/notes-harness-repack.md`](notes-harness-repack.md) (new), with the method, the byte-diff
tables, the backup control and the decision points; this entry. `tools/atk_bridge.py` is
unchanged. Scratch scripts and forges stay in the session's scratch folder.

---

## Entry — 2026-12-03 (seventh) — The harness memory probe: the kilt's particle buffer read live, and the cloth-instance object behind it

**Question.** The in-game test harness (layer 3) needs STEP 1's outcome as a number, not a
judgement by eye. Can a read-only probe find the worn Tactical Kilt's cloth particles in the
running game, and report how far the hem hangs below the waist?

**Method.**
- `tools/grb_memprobe.py`: new; stdlib + ctypes; read-only.
  - `OpenProcess(VM_READ | QUERY_INFORMATION)` only.
  - Reads only pages resident in the game's working set, in 8 MB chunks.
  - Capped at 1.5 GB by a Job Object.
  - Its selftest (32/32 at first, 34/34 after the review) scans a child process holding a fake,
    animated kilt.
- The fingerprint was decoded offline with `motioncloth.py` from the staged vanilla cloths
  (`D:\GRB_Backups\2026-11-30_lane2a\source\`).
- One live session on SylDesk, with the maintainer in game: `GRB.exe` DX11, vanilla install, a
  female Ghost in the kilt, solo. Commands: `regions`, `kilt --locate-only`, `read`, `scan --ptr`,
  `scan --u64`, and sampling while the character stood, walked and crouched.

### VERIFIED (bytes, offline)
- §4363 is `Vector4[]`, padded to a multiple of 16 with zero entries.
- On the male cloth, `w = −1` marks the 32 (LOD0) and 16 (LOD1) topmost particles, the waist.
  They are not the MaxDistance paint (111 zeros on LOD0).
- The female cloth carries no `w` flags.
- Gravity is `(0, 0, −10)` in all four copies of all four bodies, and `BodyTransform` is the identity.
- **The eight staged STEP 1 cloths keep the vanilla rest pose and triangles byte for byte**, with
  gravity `(0, 0, +10)` in every copy. So one locator measures both the vanilla run and STEP 1.
- A cloth resource's header carries its 64-bit file ID at byte 1.

### VERIFIED (live, one launch, build 7793716)
- **The particle buffer is `Vector4[]`, cloth-local, Z up.**
  - Walking doesn't translate it; crouching lowers the waist by ~0.3 m.
  - The waist particles stay rigid (score 1.0 in every sample).
  - `hem_drop` read 0.44–0.56 m standing, down to 0.10 m in a crouch.
- **Every simulated cloth is an object with a vtable pointer to GRB.exe+0x4B28850.**
  - That address is in a read-only image section and points into GRB.exe code.
  - The object has `(1, V)` at `+0x08`, then five `{ptr, count}` slots (three × V rounded up to
    16, two × V).
  - **Slot 0 is the particle buffer.** It held one address for 1,111 reads over 3 s.
  - Ten instances in that scene: V = 262 (the kilt's LOD0), 120 (its LOD1, static all session),
    368 ×2, 319 ×2, 168 ×2, 88 ×2.
- **The `u64` before each buffer is its byte size + `0x13`** (5/5 buffers).
- **Five live copies** of the kilt's LOD0 positions exist; their hem drops agree within 5–8 mm.
- **Only the worn gender's cloth is resident.**
- The male `w`-lane signature matched 3,073 times on unrelated memory: none of them a cloth.
- **Locate time** fell from 322 s to 12–22 s (L0 vtable + L2 header, LOD0 fingerprints).
  `kilt --seconds 10` runs in 32 s end to end.

### INFERRED
- "vtable" and "allocation header" are readings of the structure; the probe uses them as byte
  patterns behind a shape check.
- The RVA and the `0x13` flag will survive a relaunch of the same build. Not yet checked: the
  stable-locator check needs a second launch.
- Slots 1–4 hold other solver stages (previous or predicted positions). Not needed for the number.
- The male kilt's instance looks the same (V = 262). Not seen live.

### Consequence for STEP 1
Vanilla's standing ratio varied from 0.76 to 0.95 with the idle pose, and a crouch pulled it down
to ~0.2. A STEP 1 reading needs a vanilla run under the same walk script, without crouching. The
probe reports numbers only; the thresholds sit in the harness's run spec.

### Files
`tools/grb_memprobe.py` (new); `meta/notes-harness-memory.md` (new: method, the fingerprint, the
live structure, the locators, the readings, what's left); a pointer in
`docs/15-runtime-and-photo-mode.md`; this entry. `tools/README.md` and `meta/test-harness.md` are
left to the hub and the integrator.

### Addendum, same day: a second launch, a review, and the calibration
The maintainer gave a second live window: a fresh `GRB.exe`, the female operator in the kilt.

Before that window, two read-only subagents went over the probe:
- **A code review.** Its main catch: the L3 geometry fallback read a window outside its region
  list, which could take in a thread's stack `PAGE_GUARD` page. **Inferred:** reading a guard page
  from outside clears the guard, and the thread then crashes when its stack next grows. Cheat Engine
  skips guard pages for this reason. Fixed: every read now refuses guard, uncommitted and
  unreadable pages. The other real findings were fixed too:
  - no unbounded reads;
  - a static-only locate exits 1;
  - sampling re-checks the cloth instance every sample;
  - a male/female tie-break;
  - NaN becomes null in the JSON;
  - usage exit codes.
- **A KB sweep.** It found that the vtable RVA wasn't tied to a build. The probe now reads the
  running image's own `ChangeList:` string and gates L0 on it.

**VERIFIED (live, second launch, a fresh process):**
- **The build, from memory.** `ChangeList:7793716;Version:E450_1.24;` sits at RVA `0x50AA990`,
  which is docs/15's file offset `0x50A8F90` mapped through the PE section table. TimeDateStamp is
  `0x64FF3174` (2023-09-11 15:25:40 UTC); SizeOfImage is `0x2038E000`.
- **The stable-locator check passes (step 6).**
  - The vtable is at the same RVA, GRB.exe+0x4B28850. Its guard and the ChangeList gate both pass.
  - The `size + 0x13` header matched 52 and 81 times.
  - The locator is `vtable:slot0` on female LOD0. The locate took 18.8 s.
  - The `--ready-file` fired 22.4 s after start.
- **Calibration**, the maintainer at her own pace, 90 s at 10 Hz, 899 of 900 valid. Ratio to rest,
  median (p10–p90):

  | Phase | Ratio | Waist Z |
  | --- | --- | --- |
  | Spawn-idle stand | 0.758 (0.757–0.760) | 0.936 |
  | Walk | 0.836 (0.721–0.893) | |
  | Held crouch | 0.303 (0.295–0.319) | 0.472 |
  | Standing after moving | 0.970 (0.964–0.976) | 1.056 |

  - The spawn-idle value repeats the first launch's 0.756–0.760.
  - The cloth frame is root-anchored: the waist's Z follows the stance.
- **Single-frame spikes.** About one sample in 800 puts the waist 0.47 m higher for one frame, with
  the hem unchanged.
- **A failed run worth recording.** Before the calibration, a run with cues given in the chat saw
  no motion at all: hem SD 0.4 mm over 70 s. The operator can't read cues in another window while
  driving the game. Self-paced runs, split by the motion afterwards, work.

**INFERRED:** the spike is a read that lands while the solver uses the buffer as scratch space.

**Consequence for STEP 1:**
- A vanilla crouch (0.30) sits on the harness's placeholder "rides up" line, so kilt-motion
  shouldn't crouch, or should judge phases separately.
- Vanilla standing never read below 0.75. A hem that rides up should show up as a standing median
  near or below 0.
- Use medians or p10/p90, not min/max.

Files: `tools/grb_memprobe.py` (the fixes, `--ready-file`, `--allow-static`, `--locate-timeout`,
the build gate), `meta/notes-harness-memory.md` (the second launch, the calibration table,
*Reading safely*), `docs/15-runtime-and-photo-mode.md` (the build-from-memory fact and the
guard-page rule).

**Later the same day: harness part C.** Layer 2's two kilt-motion attempts (C1, C1b) were sampled
by this probe at the known address. The ready file came 0.15 s and 0.22 s after each cue.
- GRB ignored the injected keys (layer 2's diagnosis), so both are standing samples.
- **VERIFIED:** a third vanilla standing stance. The ratio was 0.862 (p10–p90 0.860–0.864), with
  the waist at 0.996 m and the hem at 0.49 m.
- Vanilla standing has read 0.76, 0.86 and 0.97, never below 0.75.
- The scripted motion baseline is still open; it waits on layer 2's input path.

**Third launch: harness part A.** A fresh `GRB.exe`; layer 2 drove kilt-motion with a virtual pad.
- **VERIFIED:** the locator held on a third launch (ChangeList 7793716; `vtable:slot0`; header
  hits 47 and 71). The locate took 30.9 s, slower than the 19–22 s before.
- **VERIFIED:** sampling missed the motion. Layer 2's run (about 18 s; its frames show the operator
  moving) ended 11.8 s before sampling began. The chat cue took about 29 s to arrive, and the
  locate about 31 s.
- **VERIFIED:** A1 is a post-motion standing sample: ratio 0.952 (p10–p90 0.947–0.959), waist
  1.055 m, hem 0.496 m.
- **INFERRED:** it is the standing-after-moving stance (same waist height), with the hem about
  1 cm higher.
- **Consequence:** the scripted motion baseline is still missing. Next time the orchestrator
  should start the probe itself and wait for the ready file before any motion, with no timeout
  counted from a chat message.

**Follow-up (offline): can memory show which cloth data loaded?** S1a's probe reading, ratio 0.953,
was the "loads, no visible change" case.
- **VERIFIED (bytes):** S1 differs from vanilla in exactly 8 bytes per cloth file: the gravity Z
  sign byte (`c1`→`41`) at §4357 +13 and §4398 +11, ×2 each, in LOD0 and LOD1. Nothing else
  changed.
- **VERIFIED (launch 1's anchor capture, offline arithmetic):** the decompressed cloth package is
  resident as raw bytes. In memory the female LOD0 name and rest-pose hit were 121,219 B apart, and
  the LOD1 pair 48,704 B apart: in both cases the payload distance, byte for byte. One rest hit is
  at an odd address.
- **Consequence:** the probe can read the four sign bytes per LOD at fixed offsets from the body
  name and so tell "vanilla data loaded" (`c1`) from "our copy loaded" (`41`). The offsets are
  tabled in `meta/notes-harness-memory.md`.
- **INFERRED:** the package is still resident on a fresh launch; only launch 1 looked. The asset
  bytes don't show what the solver uses. A third reading, gravity applied but held by constraints,
  needs the solver's own copy, which a vanilla window would look for.

**Follow-up (offline build): `grb_memprobe.py asset`.**

What it does:
- It finds each cloth LOD's body name in resident memory.
- It diffs the package around each hit against a reference cloth `.data`, byte by byte. Every
  differing range is named by section.
- It reads all four gravity fields per LOD, with their sign bytes (`c1` vanilla, `41` S1).
- A copy counts as a package only when all its framing matches the reference (counts, body
  lengths, section headers). Bare name strings and freed fragments are listed but not tallied.
- `--instance` dumps each matching cloth-instance object, and one pointer level beneath it, into
  the run file. It lists gravity-like float triples. It is read-only, with the same 0x410 access
  mask.

Evidence:
- **VERIFIED (selftest, 43/43):** on a synthetic package held twice by a child process:
  - the reference copy reads identical;
  - the flipped copy reads exactly `body0 §4357 +13` and `body0 §4398 +11`, twice each, all `c1`
    → `41`;
  - a bare name hit reads unframed;
  - an absent name gives nothing;
  - the instance dump sees (0, 0, −10) one pointer from the object.
- **VERIFIED (offline, the lane 2A backups):** the tool's reference walk of the real kilt cloths
  matches the tabled package sizes and sign-byte offsets for all four LODs. S1 vs vanilla is
  4 bytes per LOD.
- **Not run on GRB.** The vanilla window and the next S1 launch each need their own grant.

**Vanilla window (live, the same day).** This was one read-only `asset --instance` run on a fresh
vanilla launch on SylDesk (pid 49816), with a female operator in the kilt. It ran under a 768 MB
cap and took 51 s.
- **VERIFIED:** the decompressed package is resident on a fresh launch, one framed copy per LOD in
  use:
  - female LOD0: 139,529 B, 0 bytes differ from vanilla;
  - female LOD1: 57,138 B, 0 bytes differ.

  All 8 gravity sign bytes read `c1`. The male LODs are not resident.
- **VERIFIED:** the reference (the base forge) is byte-identical offline to both vanilla
  patch-forge copies, per LOD. The build gate passed again (CL 7793716).
- **VERIFIED:** each kilt cloth-instance object holds a gravity vector inline at `obj+0x180`: (0, 0,
  −10), sign byte `c1` at `obj+0x18B`. This holds for both female LOD0 (V 262) and LOD1 (V 120).
  - The object also carries per-LOD cloth data: `obj+0xBC` equals each LOD's own §4357 +26 value
    (1.0082 for LOD0, 1.0161 for LOD1).
  - No gravity-like triple was found one pointer deep.
- **INFERRED:** `obj+0x180` is the gravity the solver steps with. In vanilla, a copy of the asset
  and an engine default of −10 look the same.
- **Consequence:** the next S1 launch can decide between the three readings from two bytes, the
  package's sign bytes and `obj+0x18B`:
  - package `c1`: S1 wasn't loaded;
  - package `41`, instance `c1`: S1's gravity is ignored;
  - package `41`, instance `41`: gravity is applied, but held by constraints.

**S1 window (live, 2026-12-04): the third case.** The orchestrator ran STEP 1 (S1a) again with S1
put in (SylDesk, pid 56328, female operator in the kilt). The hub's kilt probe ran first:
- the locate took 57.5 s (`vtable:slot0`, female LOD0);
- 40 s of samples, 399/399 valid;
- ratio_to_rest median 0.955 (p10 0.950, p90 0.962), hem drop median 0.561 m.

The hem hung. Then came one read-only `asset --instance` pass, against the vanilla and the S1
cloths together (768 MB cap, 45 s).
- **VERIFIED:** our S1 copy is what the game loaded:
  - female LOD0 (139,529 B) and LOD1 (57,138 B) each differ from vanilla in 4 bytes, exactly the
    gravity sign bytes (`c1` → `41`), and from S1 in 0;
  - all 8 sign bytes read `41`;
  - the male LODs are not resident.
- **VERIFIED:** both kilt instances took the authored gravity: `obj+0x180` = (0, 0, +10), with `41`
  at `obj+0x18B`. These are the instances the kilt probe found.
  - The configured constants around it are unchanged from vanilla.
  - The other differing dwords are pointers or runtime/padding words.
- **INFERRED:** if the solver steps with `obj+0x180`, upward gravity doesn't lift the hem.
  Something else holds it: the MaxDistance/skinning constraints, or a later stage. If it doesn't
  step with `obj+0x180`, the solver's gravity is elsewhere.
- **Consequence for STEP 1:** "the game ignores our cloth file" is ruled out. The file loads, and
  its gravity reaches the instance. The next question is what pins the hem, and that's for a
  cloth test, not the probe.

**Follow-up (offline, 2026-12-04): what holds the hem.** This used the two windows' run files,
the kilt cloths from the lane 2A backups, and ATK's `Read` methods (decompiled). No game reads.
- **VERIFIED (run files):** the female LOD0 particles track a target, whatever gravity does.
  - The instance's slot 3 (V entries) sits 0.7–14 mm from slot 0, the sim positions. Slot 1 is
    within 1 mm, most likely the previous frame.
  - For 16 particles (rest Z 0.50–0.99, two in the hem set), the slot 0 − slot 3 offset vectors
    match between vanilla (−10) and S1 (+10) to 0.2–1.6 mm, and in Z to under 0.6 mm. The
    particles themselves moved 2–5 cm between the poses.
  - In the same stance, the S1 hem sits 2 mm *lower* than vanilla's (0.4941 m against 0.4963 m).
- **VERIFIED (bytes):** each body's per-vertex data. §4529 `bool[6]`; §4531 holds one channel per
  enabled kind, equal to the preset's §4445; §4532 holds ATK `SIMDF8` quantizers (value = byte ×
  Scale + Offset).
  - Female LOD0: kind 0 = **0 on all 262 particles** (degenerate Scale 2^20), and kind 2 runs
    1.0 → 0.02 from waist to hem.
  - Female LOD1: kind 0 runs 0 → 0.99, kind 2 1.0 → 0.02.
  - Male LOD0 and LOD1: kind 0 only, 0.99 → 0.
  - §4357 +26 is the scalar that kind 2 paints. Male: 0.01.
  - §4356 turns on the MaxDistance, Blend and BackStop constraints.
  - ATK's §4357 field order fits GRB only through about +34.
- **INFERRED:** the kinds follow ATK's paint order (MaxDistance, BackStop, GravityScale, …). Then
  the simulated female LOD0 kilt is pinned by MaxDistance 0 on every particle. That is the leading
  cause. A per-vertex GravityScale (0.02 at the hem) adds to it, but can't be the only cause: a
  particle with 0.67 didn't respond either.
- **Never tested:** July's "MaxDistance → 255" null edited the bare pre-package arrays, never the
  in-body per-vertex data.
- **Next:**
  - Memory reads R1–R3: full-buffer slot 0 vs slot 3 under motion; every cloth instance and its
    w lanes; a male operator, to correlate freedom with kind 0.
  - Then cloth test T1: gravity +10, kind 0 freed and kind 2 set to 1.0.

  Details are in `meta/notes-harness-memory.md`, under "What holds the hem?".

**Built offline (2026-12-04): `slots` and T1.**
- **`grb_memprobe.py slots`:** read-only. It samples slots 0, 1 and 3 of every cloth instance (or
  `--v` / `--instance`). Per particle it keeps the largest and mean |slot 0 − slot 3| and the
  largest |slot 0 − slot 1|, plus every non-zero w lane.
  - It pairs instances with reference cloth LODs by V, then by `obj+0xBC`.
  - It reports by rest-height band and by per-vertex kind (Spearman).
  - **VERIFIED (selftest 47/47):** a synthetic static target at slot 3 reads 0.0 above the fold
    and ≥ 0.59 m at the hem; the synthetic kind 0 correlates at 0.93.
  - **VERIFIED (offline):** the matcher pairs all four kilt LODs correctly from the live
    `obj+0xBC` values.
- **T1 staged** in `D:\GRB_Backups\2026-11-30_lane2a\T1_maxdist\` (SylDesk). It is S1, plus
  the female kilt's LOD0 kind 0 as a gradient by height (top 20% pinned, up to 1.0) and kind 2 =
  1.0 on both LODs.
  - **VERIFIED (offline):** packed with `clothwrap.py --pack`, the round trip is byte-exact.
    1,128 bytes differ from S1, all inside the packages, and the packages are identical across
    both forges. The gravity sign bytes still read `41`.
  - Not installed or launched.

**Windows specified (2026-12-04).** `slots` gains `--instances-from <memprobe_kilt.json>`
(sampling starts within 1 s, with no ~45 s search) and `--ready-file`. Selftest 49/49.
The windows are written against the unattended route (test-harness §11.1):
- **A** (vanilla, female): R1 + R2, plus the scripted vanilla baseline.
- **B** (vanilla, male): R3.
- **C** (T1 put in): `asset` proves the load, `kilt` gives the verdict, `slots` shows the bands.

Each keeps `kilt` as the probe. The extra layer-3 steps run after the drive: `asset`, and `slots`
with its own kilt-motion. Supporting them in the orchestrator is the integrator's call.
Priority: C, then A, then B (B needs a male Ghost at character select). Details are in
`meta/notes-harness-memory.md`.

**The unattended vanilla-pad run, read offline (2026-12-04).** All steps exited 0, and the verdict
was hangs-normally (0.9469). From the run folder:
- **VERIFIED:** the locate ran into its own 60 s limit. Pass 1 covered 6 of 10.2 GB at about
  100 MB/s (the second launch did about 530 MB/s), and saw 1 instance where launches usually
  show 10. The ready file came at +60.82 s against a 60 s ready timeout.
  - **INFERRED:** contention (Vintage Story was open). It isn't sampled.
- **VERIFIED:** n 49 is expected. The stand phase began 0.37 s after sampling did, and kept all
  30 rows.
- **VERIFIED:** settle2's 0.65 is a held lower stance. The waist dropped 0.90 → 0.61 m and the hem
  0.47 → 0.23 m about 1.5 s into settle, then both held to ±3 mm for 47 s. That isn't swing.
  Crouch, cover or slope is layer 2's to say.
  - **Suggested:** count standing rows by waist height (≥ 0.85 m), not by phase name.
- **VERIFIED, a bug:** the run sampled `vtable:slot3`, the target. Slot 0 classified static (a
  resting sim, inferred) and slot 3 live, and the ranking only preferred slot 0 within a kind.
  - **Fixed:** a resting slot 0 counts as live, and slots 1–4 rank last.
  - **Added:** pass 1 stops early once the kilt's slot 0 is found.
  - Selftest 51/51. This must be merged before T1, or T1 would read the target.

**The windows as run specs (2026-12-04, after M5).** The orchestrator has one probe step, so
`kilt` now carries every layer-3 read:
- `--slots` samples slots 0/1/3 on the hem's ticks;
- `--asset-cloth F` runs the which-data-loaded diff after sampling, stopping once every reference
  has a framed copy.

Selftest 52/52. The specs:
- **C (T1):** put in `t1-pad`. Needs the maintainer's ATK repack of `T1_maxdist` and a
  `lane2a-t1` hooks file.
- **A (R1 + R2 + baseline):** `vanilla-pad` with `--slots --no-early-stop`.
- **B (R3):** a vanilla run with a male operator.

Probe args, timeouts and what counts are in `meta/notes-harness-memory.md`.

**S1a-pad args (same day):** `kilt --slots --no-early-stop --locate-timeout 75` with two female
`--asset-cloth` references, vanilla and S1. `ready_timeout` 90, `bound` 240. The `slots` block now
also reports each instance's `obj+0x180` gravity. **Correction:** the vanilla-pad run's p10 of
0.653 is the held lower stance (about 79% of the rows), not the slot-3 pick, which is worth at
most about 0.03.

**Window W5 (live, 2026-12-04): GRB keeps simulating in the background.** This was vanilla, female
operator, pid 56288, with two read-only `kilt --slots` reads of 60 s each.
- **VERIFIED:** slot 0 changed on 588 of 599 ticks in BG and 581 in FG; slot 3 on 588 and 580.
  The hem was live in both (step median 0.2 mm, s.d. 2.5 and 2.3 mm). The mean slot-0 → slot-3
  distance per particle is the same in both: 4.8 vs 4.5 mm median, 14.5 vs 16.2 mm p90.
- **VERIFIED:** BG alone had a few glitch ticks, with per-particle maxima up to 1.59 m (FG: 32 mm).
- **VERIFIED:** the ratio was 0.944 in BG and 0.921 in FG, a stance difference.
- **INFERRED:** the glitches are reads landing while the solver rewrites its buffers.
- `slots` gained its `changed_ticks` counters for this window (commit `88401cd`).

**Glitch-proof `slots` statistics (offline, same day).**
- W5's background glitches were torn reads of slot 0: the per-particle slot-0 → slot-1 and
  slot-0 → slot-3 maxima match, 1.588 vs 1.588 m. They hit the whole buffer: the median
  particle was about 0.27 m off.
- A tick is now dropped when the median particle is over 0.10 m from both slot 1 and the last
  good tick (0.25 m from the last good tick when slot 1 is missing).
- `per_particle_max` is now the two-tick-confirmed maximum. The raw one is kept as
  `per_particle_max_raw`.
- A cloth legitimately far from its slot-3 target (T1) is never judged by the gate.
- Selftest 57/57, including injected whole-buffer and partial tears.

**What pins the hem, ranked (offline, "start 2", 2026-12-04).**
- **VERIFIED (captures):**
  - The hem drifts the same under +10 as under −10: S1 −0.085 mm/s, vanilla −0.078 and
    −0.070 mm/s. No upward creep.
  - Live w = 0 in slots 0 and 3 (W5).
  - W5's per-particle slot 0 → slot 3 residual grows from 0.6 to 17.5 mm, waist to hem (Spearman
    against depth 0.95). It shows no relation to the bare paint arrays.
- **VERIFIED (files):**
  - LOD0's sim maps to the LOD0 VIS mesh, and LOD1's to LOD1's.
  - §4357 +34 reads −0.0 in both copies (BlendFactor, if ATK's order holds there).
- **The constraint:** the offset's Z didn't flip between −10 and +10 (under 0.6 mm). So the hem is
  pinned to within about 0.3 mm, or the solver doesn't apply this gravity.
- **Ranked:**
  1. MaxDistance 0 (per-vertex kind 0);
  2. the solver's gravity isn't this field;
  3. inverse mass 0 (w);
  4. the bare paint arrays as the live MaxDistance;
  5. an inverted blend (kind 2);
  6. gravity scaling or damping: **killed** as the cause;
  7. the sim LOD isn't the visible LOD: **killed**;
  8. collision or stiffness alone: **killed**; likely the source of the residual.
- **T1's outcomes are pre-registered:** O1 (rides up), O2 (free but hangs), O3 (unchanged), O4 (the
  waistband frees too), O5 (not loaded). Bands 3–4 count as freed above a 50 mm confirmed maximum.
  Don't use the Spearman against kind 0: vanilla's residual already follows depth.
- Details are in `meta/notes-harness-memory.md`, under "The ranking, revisited".

**Polarity risk for T1 (offline, 2026-12-06).** The ATK author's wiki (Unity-era MotionCloth; not
GRB; inferred for us) says Color 0 is *rigidity*: 1 = pinned, unpainted = pinned, don't go below
0.05. Our "kind 0 = MaxDistance (0 = pinned)" rests on ATK 1.3.1's paint order. A census of all 108
cloth bodies in the base forge's ATK unpack:
- **VERIFIED:**
  - Per-vertex data is in 9 bodies only. The w flags (−1/−2) mark the top attachment rows in 101.
  - At the free bottom, kind 0 ≈ 1 in the Arcturus jacket (×4) and female LOD1 (0 top → 0.99 hem,
    confirmed by band), and ≈ 0 in the male kilt (×2).
  - 7 bodies have no w flags. Only the female kilt among them has per-vertex data.
  - §4357 +34 is a zero byte in all 108; the float at +35 is 1.0–1.06 (2.0 in two).
  - +26 is a small length with equal copies in 106 bodies.
  - The bare arrays show no height structure.
- **INFERRED:**
  - The census leans MaxDistance (A) 5:2 by garment logic. A also explains female LOD0's all-zero
    kind 0 as fully pinned. Not settled.
  - A new risk, C: kind 2 as a pin weight. With 17 engine steps per frame, even 0.02 holds; T1's
    kind 2 = 1.0 would then pin everything.
- **T1's outcome table is amended:**
  - O4B: the waistband frees and the hem stays pinned → rigidity.
  - O3C: every band tighter than vanilla → kind 2 pins.
  - A jitter/blow-up row (glitch_ticks > 10%, bad > 0, valid < 80%, or a band > 1 m).
- **Settle polarity first:** decompile ATK 1.3.7 (needs the maintainer's yes), or R3 (a male
  operator, read-only). A T1-B (kind 0 1.0 → 0.05, kind 2 as authored) is offered, not built.

**ATK 1.3.7 read; MaxDistance found in §4365 (offline, same day).** ATK 1.3.7 was decompiled with
the maintainer's yes; I read its builder.
- **VERIFIED (code):**
  - MaxDistance and BackStop are §4365 buffers 4 and 3, not per-vertex kinds.
  - The per-vertex channels are `{gravity factor, –, skin-width scale, –, –, –}`.
  - §4364 holds the sizes, in 16 B units; §4366 the `(Scale, Offset, Magic)` triples.
- **VERIFIED (bytes):**
  - The six-buffer layout fits all 108 bodies.
  - The w-flagged attachment rows read MaxDistance 0 in 101 of 101, so 0 = pinned.
  - Female kilt LOD0's largest MaxDistance is **0.032 m**, the smallest of 108 bodies (the median
    is 0.30 m). The hem band reads 20.4 mm.
  - W5's live per-particle residual matches it: **Spearman 0.989, median difference +0.02 mm**.
    The particles sit at their caps.
- **INFERRED:**
  - Kind 0 is the gravity factor. It's 0 on all female LOD0 particles and on the male kilt's free
    hem, so S1's +10 acts on nothing.
  - Kind 2 is a skin-width scale.
- **Re-ranked:**
  1. MaxDistance caps the hem at about 2 cm (verified);
  2. no gravity factor (inferred).
- **Consequence for T1 as staged:** it can't free the hem; MaxDistance is untouched.
- **T1′ is specified:** S1, plus buffer 4 at 0 (top 20%) → 0.5 m, plus kind 0 at 1.0 where free.
  784 bytes, checked in a dry run in memory. Not built; layer 4 builds on the maintainer's go.

---

## Entry — 2026-12-03 (eighth) — Harness layer 2: synthetic input, frame capture, a menu-path engine and a hem metric, built offline to contract v1

**Question.** Layer 2 of the lane 2A test harness has to press keys in GRB, see its frames, know
which screen it is on, and turn a burst of frames into a hem verdict for the kilt test (STEP 1).
What works on Windows, and what can be proven without touching the maintainer's game?

**Sources and method (SylDesk, offline).**
- **The tool.** `tools/grb_drive.py`, stdlib plus ctypes. It has a selftest that drives a test
  window of its own, in child processes, plus synthetic frames.
- **The interface.** It follows the harness contract v1, which layer 1 pinned (`meta/test-harness.md`
  §10–§11 on branch `test-harness`).
- **Subagents.** At the maintainer's request ("let those layers get their own dynamic subagents
  running"), four subagents worked in parallel:
  - a Windows.Graphics.Capture grabber;
  - a safety review of the input path;
  - a stress test of the hem metric;
  - GRB's menus and the path engine.

  They read, researched and wrote code in scratch only. No window, input, capture or game, and each
  capped at 512 MB. I merged their work three-way and re-ran their tests on the merged file.
- **Read only:** `DefaultBindings.map` and `GRB.ini` in the install, a listing of the install root,
  and GRB's live window properties through `GetWindowLong` and `GetClientRect`. Nothing was written
  in the install. No input or capture reached the game.

### VERIFIED (offline, SylDesk)
- **Scan codes reach every input layer.** `SendInput` with `KEYEVENTF_SCANCODE` (plus
  `EXTENDEDKEY` for E0 keys) reaches all three, down and up, arrows included:
  - `WM_KEYDOWN`;
  - raw input (`WM_INPUT`): `MakeCode` = the scan code, `RI_KEY_E0` set, `hDevice` = 0, and
    `ExtraInformation` = our `dwExtraInfo` mark;
  - a DirectInput 8 keyboard's `GetDeviceState` in another process.
- **GRB's key numbering** in `DefaultBindings.map` is DirectInput's `DIK_` set: W = 17, Esc = 1,
  Up = 200.
- **Two Windows behaviours:**
  - a process that registers keyboard raw input (`RIDEV_INPUTSINK`) stops getting its own
    `WH_KEYBOARD_LL` callbacks, while its mouse hook keeps working;
  - creating a DirectInput 8 keyboard device takes over the process's keyboard raw-input
    registration.
- **Capture.** DXGI desktop duplication, a GDI BitBlt and PrintWindow all read the test window
  exactly, at 15–20 ms a frame.
- **GRB's window** on SylDesk: windowed (`WindowMode=0`), class `ScimitarEngineWindowClass`, a 1584×861
  client, `GRB.exe` (DX11), not elevated.
- **Frame cost.** A PNG at 1584×861 takes 151 ms; at half size, 24 ms. So kilt-motion saves
  half-size frames, and a burst holds ~240 MB, not ~950 MB.
- **WGC (static only).** The grabber's 14 interface IDs, 30 vtable slots, 30 call sites,
  24 constants, 2 structs and 10 flat functions match the Windows SDK 10.0.26100.0 headers:
  142 checks. The checker caught all six errors planted in a copy.
- **Input-path review (stubbed tests).** Before the fixes:
  - an aborted click left the left mouse button down;
  - a killed run left keys down system-wide;
  - a failed capture left input running blind for 3.04 s;
  - a hook Windows had dropped went unnoticed;
  - a release from another thread raced a new key press.

  After the fixes, each case lets go, or stops: in 0.04 s for the capture case, 0.51 s for the
  dropped hook.
- **Path engine (fake game model, 22 checks):** popups, groups, refines, stable polls, `gone`, no
  blind retries, and usage errors raised before any send.
- **Hem metric v2 (synthetic, 53 stress cases):** confident wrong verdicts drop from 10 (v1) to 0.
  Right verdicts go from 33 to 50. ROI and sample boxes that missed the kilt made v1 read a
  ridden-up burst as `hangs`; v2 answers `unclear` there.
- **No BattlEye in the install.** The install root holds no BattlEye folder, `BEService` or `BE*`
  file (read-only listing). That agrees with docs/15's record that it was removed in 2023. The
  Ubisoft Store page's line that it "is automatically installed" is stale.

### VERIFIED (documentation)
- A low-level hook that misses `LowLevelHooksTimeout` is removed silently on Windows 7 and later,
  and "There is no way for the application to know" (Microsoft Learn, `LowLevelKeyboardProc`). The
  guard therefore re-hooks every second and checks that our own events come back through it.

### REPORTED (web, not tested here)
- **Keys:** Shift sprint (hold), N walk, Ctrl crouch, C prone, I inventory, L loadout, M TacMap
  (Shacknews' launch list, fetched twice).
- **Quitting:** Esc opens the menu, and Esc → *Exit to Desktop* quits. Alt+F4 also closes the game,
  with no dialog mentioned.
- **Clothing** is changed in *Customize*, Gear › Pants for the kilt. Customize also has a *Reset to
  default*.
- **Menus:** some don't close with the key that opened them, and a "Discover AI Teammates" card can
  freeze input.

### INFERRED
- `WM_CLOSE`, which `run --script quit` posts, is what Alt+F4 and the title-bar X become, so it
  should close GRB the same way. Whether a dialog follows is untested.
- With no anti-cheat installed, nothing in the game is placed to treat injected input differently.
  Whether GRB acts on scan codes, or on virtual keys only, is the first live A/B test.
- Every hem threshold is a first guess fitted on drawn frames, and so is the frame model.

### Not yet run (they need a window or input)
- The selftest's window round against the merged code.
- The guard's re-hook timer, the XInput poll, the console handler and the hung-window check.
- WGC.
- All of GRB live: capture methods, scan code vs virtual key, the three draft menu paths, `quit`,
  and the vanilla hem calibration.

### A slip
Between 12:00:31 and about 12:05:40, offline selftests popped their topmost test window and took
focus about seven times, 2–5 s each. That fell during a GRB session the maintainer had started at
12:00:25. Every key went to the tool's own window, each focus-checked, and nothing reached GRB.
The hub was told at once. Since then:
- the selftest skips its window while any GRB process exists;
- `--selftest --no-window` runs the logic alone;
- the tool never takes focus unless asked (`--take-focus`).

### Files
- `tools/grb_drive.py` (new) and `tools/grb_drive_wgc.py` (new, opt-in, never run).
- `meta/notes-harness-input.md` (new): the method, results, verified vs inferred, the contract
  commands.
- This entry.
- In the shared session notes, outside the repo: the WGC header checker and its table, the three
  draft menu paths, the live checklist, the UI research, and the hem stress kit.

### Addendum, same day: the live window (SylDesk, 13:43–14:00)

The hub granted layer 2's window, and the maintainer said yes to input. The setup:
- GRB pid 55120 (DX11, windowed), with a female operator in the Tactical Kilt.
- The maintainer sat at the machine, hands off.
- Layer 3's memory probe ran beside the kilt-motion attempts, on cues.

The per-run table is in [`notes-harness-input.md`](notes-harness-input.md) §5.

**VERIFIED (live).**
- **Capture.** DXGI duplication, BitBlt and PrintWindow all read GRB, also while it is in the
  background, and a background GRB keeps rendering. PrintWindow is not black on this DX11 window.
- **Quit.** `WM_CLOSE` (`run --script quit`) closed GRB 3.0 s after the post. There was no dialog,
  so no confirm key is needed.
- **Input is unreliable.** GRB acted on injected input in only 2 runs out of 6, even though each run
  checked, before every event, that GRB's window was in front.
  - Scan-code W walked the operator twice.
  - Four runs had no effect at all: scan-code and virtual-key Esc, W, Shift+W and mouse moves.
  - Esc never opened a menu.
  - In the failed `kilt-motion` run, layer 3's buffer was flat too (ratio 0.859–0.865 for 40 s).
    So two independent readers saw no motion.
- **A background GRB takes no input.** `WM_KEYDOWN`/`WM_KEYUP` posted to its window did nothing.
  `SendInput` reaches only the window in front, by design. With Windows-level input, nothing drives
  GRB unless it is in front.
- **A guard bug, found live and fixed (`b97a288`).** The guard thread read `msg.hwnd` on its 1 s
  re-hook timer, but ctypes names the field `hWnd`, so the thread died on its first tick. The input
  side saw `guard_lost` and sent nothing, as designed.
- **The guard otherwise worked.** It handed control back twice on the maintainer's real mouse, and
  the maintainer confirmed both were their own.

**INFERRED.**
- **What separates the working runs is unknown.**
  - Not the focus route: B1–B3 used `--take-focus`, but C1b failed without it.
  - Not a fresh click: one success came right after a click, the other with none, and C1b failed
    about 20 s after a click.
  - Candidates: an internal GRB state (the last input device, a UI layer).
- **For the harness,** scripted motion needs a route that works without focus. The maintainer does
  not want to keep GRB in front for the harness. The candidates are a virtual XInput pad (a driver
  install, untested), the harness owning the machine while nobody is at it, or self-paced human
  motion with layer 3's probe. That choice belongs to the maintainer and the hub.
- Before the window, `run --script kilt-motion` exited 0 when its sequence was sent, whether or not
  GRB acted on it. It now checks its own frames (`--min-motion`, default 2.0). A run whose picture
  didn't move exits 1 `did_not_arrive`.
  - The five live bursts split cleanly: ignored 1.32–1.48, walked 2.61–4.97 (verified offline on
    the live frames).
  - The line itself is inferred.

**Not run:**
- The two remaining kilt-motion runs, and with them the vanilla hem baseline.
- The selftest's window round, WGC, and the draft menu paths.

**Also today:** `d4c547b` added wall-clock `phases` (epoch start and end per phase) to
`kilt-motion`'s run JSON, so the orchestrator can line them up with layer 3's samples.

### Addendum, same day: the pad window (SylDesk, 14:27–14:53)

**Why.** The maintainer doesn't want to keep GRB in front for the harness. So the next route was a
virtual XInput pad, which is polled rather than routed by focus.
- `7836105` added [`tools/grb_drive_pad.py`](../tools/grb_drive_pad.py). It talks straight to
  ViGEmBus's IOCTLs, with stdlib and ctypes.
- ViGEmBus 1.21.442.0 was already on SylDesk, so nothing was installed.

**The window.** The hub granted it, and GRB ran as pid 50792. There were five runs, each the same
fixed sequence: plug, stand, walk, stop, turn, settle, unplug. PrintWindow took the frames, so no
frame needed focus. Per-run table: [`notes-harness-input.md`](notes-harness-input.md) §1.8.

**VERIFIED (live).**
- **GRB reads the pad only in front.** In the background (P1), nothing moved: walk 1.1, turn 1.05,
  and GRB showed no toast. In front (P2–P5), the pad walked the operator and turned the camera in all
  four runs, judged by eye from the frames.
- **GRB's "Input device connected." toast** appears in every in-front run. In P2 it first showed at
  the first stick input, not at the plug.
- **A "Controller Connected / Xbox 360 controller" box** appears from P3 on. It is drawn into GRB's
  own picture.
- **Unplugging held.** The pad was unplugged after every run, and XInput showed no slots each time.
- **The motion check under-reads in dense foliage.** P4 and P5 walked but scored 1.99 and 1.92: the
  sway of ferns right by the camera raised the still change from about 10 to 17–23.

**INFERRED.**
- GRB reads XInput only while its window is active.
- The box looks like Steam's overlay.
- In front, the pad looks more dependable than the keyboard: 4 of 4 runs, against 2 of 6.

**Unexplained.** In P4, GRB lost the foreground for about 2 s mid-run, with nobody at the keys, and
then got it back. What took it wasn't logged.

**Not run.** The keyboard cursor test; the maintainer skipped it.

**Next (untested).** A fake activation message (`WM_ACTIVATEAPP`/`WM_ACTIVATE`) to GRB's window,
to see whether it keeps reading the pad from behind. It needs its own granted window.

**Later the same day.** In front the pad works, so layer 1 asked for it as an option for S1a.
`grb_drive.py` gained `run --script kilt-motion --input pad`
([`notes-harness-input.md`](notes-harness-input.md) §1.9).
- The phases and the JSON are the same as the keyboard version's.
- The guard ignores only our own pad's slot.
- Neutral follows every hold, and the pad is unplugged before the command returns.
- **Verified offline** (selftest).
- **Sprint on the stick click is inferred.**

### Addendum, same day: the pad route live, and a fake activation (SylDesk, 15:34–15:38)

The hub granted a third window against the same GRB (pid 50792). Details are in
[`notes-harness-input.md`](notes-harness-input.md) §1.9 and §1.10.

**VERIFIED (live).**
- **`kilt-motion --input pad` ran on GRB.** All seven phases ran, the pad plugged in 71 ms and was
  unplugged at the end, and the guard didn't trip.
- **It exited 1 `did_not_arrive`, ratio 1.84.** Two causes:
  - It was night in-game, so the frames were nearly black, even though the operator moved (the
    hub's eye: the scene and the minimap marker).
  - A bug cut the frames off mid-sprint: `ops_ms()` didn't count pad holds. Fixed the same day.
- **A fake activation in the background** (`WM_ACTIVATEAPP`/`WM_ACTIVATE` posted, GRB not in front,
  2 runs) did not move the character: walk ratios 0.39 and 0.42.
- **But GRB showed its "Input device connected." toast** in both runs, about 0.75 s after the
  first stick input. In the plain-background run P1 it never appeared.
- **The cursor was never clipped,** and GRB never came to the front.

**INFERRED.**
- With the fake activation, GRB's input-device layer reads the pad, but gameplay movement is gated
  on real focus.
- The motion check can't judge night scenes.

**Not run.**
- A layer 3 overlap: its locate took 30.9 s, and its samples began 11.8 s after the drive ended.

**Then B3 (15:41, its own short window).** The B2 sequence, with `WM_NCACTIVATE(TRUE)` and
`WM_SETFOCUS` posted as well.
- **Verified (live):** the character didn't move, the toast appeared, the cursor was never clipped,
  and GRB was never in front.
- **A false positive:** the raw walk ratio was 22.62, but frames 12–14 are a flash, inferred to be
  lightning (brightness 2 → 56 → 43 → 35 → 2). Every other frame stays at the standing level.
- **Inferred:** movement needs the real foreground or real keyboard focus. The motion check needs a
  median, or a brightness-normalized measure, to survive flashes.

**Later that evening: a sturdier motion check (offline, on the recorded frames).** Details are in
[`notes-harness-input.md`](notes-harness-input.md) §1.11.
- **What changed.** `kilt-motion`'s check compares coarse, brightness-free fingerprints, and takes
  medians instead of maxima:
  - **The fingerprint.** Green's cell means on a 32-column grid, z-scored. The distance is 1 − r.
  - **The reference.** The stand phase's medoid frame.
  - **The rule.** Still `--min-motion` 2.0, with a floor of 0.04.
  - **Flat frames** (black, a fade) fail closed.
  - **The JSON** keeps the `moved` step's keys, and its exit codes. It adds `flat_frames`,
    `by_phase` and `why`.
- **VERIFIED (offline, the tool's code on all 14 recorded runs):**
  - Every run now falls on the side the eye saw: moved runs read 4.21 and up, the rest 0.66 and
    below. The old check had overlapped, from 1.84 to 22.62.
  - The night run A1 now reads 4.21 (it was 1.84), the lightning run 0.07 (it was 22.62), and the
    fern walks P4 and P5 read 7.20 and 12.82.
  - Under made-up night, flashes on up to 40 % of the moving frames, night lightning and flashes on
    30 % of the stand frames, there were no misses: moved runs read 4.18 and up, the rest 0.95 and
    below.
  - A flash on 60 % of the moving frames does fool it (2.38).
  - `cmd_run` replays with stubs give the right exit and `abort_kind` for C1b and A1, also at night
    and blacked out.
- **INFERRED:**
  - A pitch-dark scene, where only the HUD shows, may under-read a real walk. That is the safe
    direction, and untested.
  - The floor and the line are fitted on 14 runs from one machine.

**Later still (16:57–16:59, after S1a in the ninth entry): a daylight pad window.** The maintainer
asked for it, and the hub granted it: 3 runs of `kilt-motion --input pad` against a GRB the
maintainer launched for it, on a vanilla install. Details are in
[`notes-harness-input.md`](notes-harness-input.md) §1.12.
- **VERIFIED (live):**
  - All 3 runs exited 0 `moved`, at 5.72, 3.92 and 9.51. It is the first live use of the median
    check, and it agrees with the eye.
  - Every run filmed its turn, and the pad plugged and unplugged cleanly. The guard never tripped.
  - The picture starts to drift 0.41–0.48 s after the stick goes forward.
  - **The sprint phase did not sprint.** On the minimap, which scrolls at ground speed under a fixed
    arrow, sprint moved at 0.83× and 0.98× the walk's pace (D1, D2), while stand, stop and settle
    read about 0.
  - The operator was crouched in the stand frames and after the turn, so the walk was a crouched
    walk.
- **INFERRED:**
  - LS held with the stick from a standstill isn't how GRB starts a sprint. It may want a click
    while already moving, or crouch may block it.
  - Fixing it needs pad reports chained without the neutral gap between tokens, and a live check.
  - The hem calibration should start from a standing operator.

**Then (evening, offline): pad chains, and a sprint that clicks while moving.** Details are in
[`notes-harness-input.md`](notes-harness-input.md) §1.13.
- **Built:** a `pad:` token can now chain segments with `/`
  (`pad:ls=0,32767:600/ls=0,32767+LS:150/ls=0,32767:2250`). There is no neutral report between
  segments, so the stick never lets go, and neutral comes only at the chain's end or on an abort.
  `KILT_MOTION_PAD`'s sprint is now a chain: the stick forward, then `LS` pressed 0.6 s into the
  move and held with the stick to 3 s. Launch-era lists disagree on press or hold for L3 (Shacknews,
  Gamepressure; **reported**), and a hold begins with the press. A click variant stays available.
- **VERIFIED (selftest):**
  - The reports go out in exactly the chain's order, with neutral only at the end.
  - An abort mid-chain ends at neutral.
  - Bad chains are refused.
  - The sprint has the intended shape.
  - Single tokens are unchanged.
- **INFERRED, to check live:** that GRB sprints on the hold (or the click). The check needs
  daylight and the operator standing; the minimap speed tells a sprint from a walk.

**Then (offline): from the title to the world on the pad, with nobody at the machine.** Details are
in [`notes-harness-input.md`](notes-harness-input.md) §3.1.
- **VERIFIED (S1a's launch screenshots, read-only):** GRB's launch shows a 466×310 splash window,
  then the title ("Press [Space] to start", from +30 s), a "Connecting to Ubisoft servers" dialog with
  "[Esc] CANCEL" (+55 s), loading hints with a "BROWSE HINTS" strip (+61 s), and the world (+93 s).
  No main menu was captured between the dialog and loading.
- **Built:**
  - Reference screens from those shots (`tools/paths/grb-screens.json`): the title by its words,
    not its key glyph or its logo (which changes); the dialog by its text; loading by BROWSE HINTS.
  - A **minimap detector** for `world`. It needs the ring at a fixed radius and the blue player
    arrow at the centre. World frames from 10 recorded runs, one at night, read ring ≥ 0.49, and
    every launch screen ≤ 0.23.
  - `run PATH --input pad`.
  - A path that presses A at the title and nothing after, never B.
  - Path runs save each screen they meet.
- **VERIFIED (offline):**
  - A leave-one-out confusion check: 0 wrong of 35 shots and 224 world frames.
  - `tools/paths/replay_s1a.py` plays the path against a fake GRB made of the shots, 5 cases of 5:
    the presses, a retry, a stop at neutral on an unknown screen, a late start, no title.
- **INFERRED:** that pad A passes the title, and that nothing between the dialog and loading
  needs input. One live run of the path from a fresh launch would show both, and save the missing
  frames.

**Then (offline): a known start before driving, `run --script prepare --input pad`.** Details are in
[`notes-harness-input.md`](notes-harness-input.md) §1.14. An unattended run, and what to leave
alone, is in §7.
- **Why:** §1.12's runs began crouched unnoticed, and the hem calibration needs a standing operator.
- **Built:**
  - `prepare` reports, as observed, set or flagged:
    - the world (the minimap, checked again before every press);
    - the HUD (kept on);
    - the light (night flagged; `--need-day` stops on it);
    - GRB acting on the pad (a 0.9 s walk must move the picture);
    - the camera behind (that walk);
    - standing and third person.
  - Anything it can't establish stops the run, neutral and unplugged.
  - **The stance** isn't read from a single frame, which is shaky. `prepare` presses crouch (B) and
    measures how far the operator's patch moves against a patch of scene. A press that lowered them,
    then one that raised them, proves they stand. That takes 2 presses from standing, 3 from a
    crouch and 4 from prone.
- **VERIFIED (offline):**
  - A fake GRB runs the whole script: from standing (+0.111, −0.097, observed) and from a crouch
    (set); a dead B, no HUD and an ignored pad each stop it.
  - Still frames from S1a and D1–D3 read 0 in every pair once fits flatter than 1.3 are discarded.
    S1a's first world frame, still brightening, had read +0.144 before that gate.
  - Selftest: 27 passed and 1 skipped.
- **INFERRED, needs ~1 min of a live window:** that the operator's patch (`STANCE_OP`) holds the
  operator in GRB's third-person camera, that a real crouch moves them past 0.03 of the height, and
  that a 150 ms B is a crouch, not prone.
- **Disagreement noted:** the roadmap asked for the HUD off. It stays on. The minimap is our only
  in-world check before a B press (B is "back" on menus), and it is the §1.12 speed gauge.

**Then (offline): a second reader's review of the pad, path and `prepare` code.** A read-only
subagent was given the code, not our conclusions. It found no path that leaves the pad held or sends
input out of focus. Four findings held up, and are fixed (notes §1.14, §3.1):
- **A gap before the press.** The world check came ~0.5 s before B, and a path's A came a second
  after its screen was seen. Now the screen is looked at again right before any button goes down:
  `prepare` on the newest captured frame (≤ 0.35 s old), a path on a fresh grab. A changed screen
  stops the run with nothing pressed (`not_in_world`, `screen_changed`).
- **The minimap detector passed random noise** (ring 0.48, arrow 0.18). A third cue fixes it: the
  arrow's blue must be absent from an annulus around the arrow. World frames read ≤ 0.014 on 248
  frames from every recorded run, night included; noise reads 0.14–0.17. The confusion check is
  still 0 wrong. A reference screen now always wins over the detector, so a dialog over the world
  is the dialog.
- **A confident wrong "standing".** With no operator in the patch, a crouch could read as a rise.
  Both patches moving the same way now reads 0. A big drop with a small rise (a press taken as the
  prone hold) now stops.
- **Smaller ones:** `--deadline-s` now bounds the whole of `prepare`; its cleanup can't skip the
  unplug; a stopped guard forgets its thread id; `--sequence` is refused with `prepare`.
- **VERIFIED (selftest):** each fix has a case. 27 passed and 1 skipped; replay 5/5.
- **Still open, live:** whether GRB pauses when our pad unplugs between `prepare` and `kilt-motion`.

**2026-12-04 (offline): `record`, to watch one launch by hand.** The maintainer asked not to have to
open GRB and click into the world by hand any more. A path from the Steam launch needs every screen
on the way and the button that passes each, and only S1a's few screenshots exist. So `record`
watches one launch done by hand (notes §3.2):
- **It only watches.** It sends nothing and takes no focus.
- **Frames.** At ~3 Hz it crops GRB's and Ubisoft Connect's windows from a monitor grab, half size,
  skipping unchanged frames. With another app in front, it saves nothing.
- **Stops.** At the world (the HUD minimap held 3 s), at a stop file, or at `--max-s`.
- **`--log-input`** was approved by the maintainer, through the hub, exactly as scoped:
  - the guard's hooks, observe-only;
  - XInput button edges, with no sticks or triggers;
  - only while `record` runs, and only while GRB's or Connect's window is in front;
  - navigation keys by name, every other key as `char key`;
  - clicks and wheel with their position as a fraction of the window, inside those windows only;
  - no mouse moves;
  - the injected flag.

  The redaction happens in the hook callback. With an observer the guard keeps no event of its own,
  so no key identity is stored, even in memory.
- **VERIFIED (selftest, a fake desktop on a fake clock, fake hook events, a fake XInput):**
  - the windows grabbed, and the ones never grabbed;
  - nothing saved with another app in front;
  - the four stops;
  - the redaction and the scoping;
  - pad edges;
  - an observing guard keeping nothing.

  28 passed, 1 skipped. A read-only look at this desktop: DXGI grabs a 1796×1031 monitor in ~8 ms
  after a 342 ms first grab.
- **INFERRED until the live window:**
  - how the splash, Connect and GRB's main window come and go;
  - that DXGI survives GRB's mode switches (BitBlt takes over if not);
  - that 3 Hz catches every screen held ~2 s.
- **Then: the hub's note after the S1 window.** That morning the maintainer clicked from the title to
  the world so fast that layer 1's watch never saw a menu settle. Neither the path nor record leans
  on the watch's phases.
  - Every path step reads the screen, and one whose screen has passed skips itself.
  - Record's world stop is its own minimap reading.
  - **VERIFIED (replay, 7/7):** two new cases on S1a's shots. A start on the dialog and a start in
    the world each press nothing.
  - **Found:** a path started while only the splash is up aims at the splash and stops after 180 s,
    nothing pressed. Its start condition is GRB's main window, which `find` shows (notes §3.1).

## Entry — 2026-12-03 (ninth) — STEP 1 (S1a) launched for the first time: GRB loads the gravity-reversed kilt, and the hem hangs normally

**Question.** STEP 1 asks whether a modified cloth takes effect at all. S1a tests it with the kilt.
Both families' kilt cloths get gravity `(0,0,+10)` in all 8 places per cloth, as new entries in
both patch forges with their prefetch records. Then GRB launches, and the hem is read live.

**Sources and method (SylDesk, live).**
- **The grant.** The maintainer said "run STEP 1 through the harness", then "Go".
- **The run.** The hub ran `python tools/grb_harness.py run tools/harness/s1a.run.json` from `main`
  at 913a584, using the self-paced spec: the maintainer stood still in third person with the kilt
  on. The put-in copied the forges saved in `S1_repacked\` (no ATK).
- **The probe, run by hand.** The orchestrator's in-world step never ran, because the launch watch
  never reached `world?` (harness findings below). So the hub ran layer 3's probe by hand, with the
  spec's arguments plus the pid: `grb_memprobe.py kilt --pid 54096 --seconds 40 --hz 10`.

### VERIFIED (live, SylDesk)
- **S1 was in.** `check launch` at 15:59:19–22 found both forges at the S1 hashes, `69B41D46…5BA5`
  and `EBAFF45E…7AB4`. Both were IN SYNC with their unpack folders, at 2,411 and 117 entries.
- **GRB loaded into the world with S1 in.** No hang at the splash or the load, and Windows never
  reported the game not responding.
  - The watch saw splash at +10.1 s, boot at +18.4 s, `menu?` at +55.1 s (568.9 MB read), and
    loading from +61.5 s.
  - The maintainer reported being in the game and standing still.
  - This is the first kilt cloth override that reached the world. The 2026-10-09 attempt froze on
    `clothwrap.py`'s old header bug, and July's hang is better explained by that same bug.
- **The kilt hung normally.**
  - **Locate:** 27.73 s through `vtable:slot0` (ChangeList 7793716). The `female0` fingerprint
    matched: `FTP_Pants_Tactical_Kilt` LOD0, 262 particles, rigid 1.0. There were five live
    buffers, in two cloth instances of 120 and 262 particles.
  - **Samples:** 16:04:40.7–16:05:20.7, 400 of 400 valid, none reseated or lost.
  - **`ratio_to_rest`:** median 0.9533 (p10 0.9484, p90 0.961, min 0.9404, max 0.9654). The hem
    drop's median was 0.5601 m, against a rest drop of 0.5875 m.
  - **Verdict, by the spec's rule** (≤ 0.3 rides-up, ≥ 0.6 hangs-normally): **hangs-normally.** The
    reading sits in vanilla's standing-after-moving range (0.95–0.97). It shows no partial effect
    either: a working flip would put the hem near or above the waist.
- **The install is back to vanilla.**
  - At 16:05:29 the watch killed GRB, 8.3 s after the samples ended (harness findings below).
  - The take-out ran in 11.3 s.
  - `check end` (16:05:42–45) found both forges at `754F960E…8D75` and `FDC8EF01…84CC`, and both
    PrefetchInfos at `A3CCBF46…20B3` and `EC888557…1A14`. Both were IN SYNC, at 2,409 and 115
    entries.

### INFERRED
- **This is the staging README's "Loads, no visible change" row.** Two explanations fit, and this
  run can't tell them apart:
  - gravity is not a field the runtime simulation uses;
  - the game never read our copy of the cloth.

  E1 can't separate them either, so S1b and E1 stay off; both were gated on the hem riding up. The
  README's next step for this row is the MaxDistance or wrap-collapse ideas in
  [`next-session.md`](next-session.md).
- **A memory read might separate them.** The live cloth-instance object, or what it points to, may
  hold the asset's gravity, or bytes in which S1 differs from vanilla. On a future S1 launch, those
  would show whether our copy was read. Layer 3 has been asked whether that's feasible offline.

### Harness findings (verified)
- **Store Python hides the run folder from PowerShell.** The first try (15:57:35) failed before
  writing anything. Our `python.exe` is the Microsoft Store build, which redirects writes under
  `%LOCALAPPDATA%` into its package's `LocalCache`. The default run folder sits there, so the
  `hook_putin.ps1` it wrote was invisible to `powershell.exe`:
  ```
  The argument '...\putin\hook_putin.ps1' to the -File parameter does not exist.
  ```
  The put-in and take-out both exited `4294770688` (`0xFFFD0000`) in 0.4 s. I hashed both forges
  afterwards: vanilla, timestamps unchanged. The try's folder exists only under
  `%LOCALAPPDATA%\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\Local\grb_harness\runs\`.
  The rerun passed `--run-root D:\GRB_Backups\harness-runs`.
- **`world?` never fired, and `load-timeout` killed GRB in the world.**
  - Standing still in the open world, GRB kept reading about 15 MB every 30 s (3,261.9 MB at
    +120 s, 3,324.4 MB at +242 s). The settle rule asks for under 2 MB in 20 s.
  - After 301 s of loading, `--kill-on-hang` ended it as `hang: load-timeout` (3,386.5 MB read).
  - The report's "Outcome: hang" is therefore wrong for this run: the game was in the world and
    responsive. Only the hand-run probe's timing saved the reading.
  - Both findings are with layer 1, for a fix on its branch.

### Files
- `D:\GRB_Backups\harness-runs\20261203-155910_S1a\`: `report.md`, `report.json`, `watch\`,
  `check-launch\`, `check-end\`, and `probe-by-hand\memprobe_kilt.json` (every sample).

---

## Entry — 2026-12-03 (tenth) — Harness fixes after S1a: a run folder PowerShell can see, and a world that streams

**Trigger:** the hub's report on STEP 1 (S1a), the entry above this one on main's side (ninth). The
first try lost its put-in to the run folder. On the rerun, layer 1's watch killed GRB in the world
as `load-timeout`. Both bugs are layer 1's and the orchestrator's. The fixes are on the
`test-harness` branch. Nothing here touched the install or launched the game.

### VERIFIED (SylDesk)
- **The Microsoft Store build of Python hides new files under AppData from every other process.**
  - `sys.executable` is `…\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\python.exe`,
    and `sys.prefix` is under `C:\Program Files\WindowsApps\`.
  - Sentinel files that Python created under `%LOCALAPPDATA%` and `%APPDATA%` were invisible to
    `cmd /c if exist` and to PowerShell's `Test-Path`.
  - Under `%TEMP%` and `%USERPROFILE%` they were visible, though `%TEMP%` sits inside
    `%LOCALAPPDATA%`. That is also why every selftest, all run in `%TEMP%`, passed.
  - An edit Python made to a file that already existed under `%APPDATA%` (a shared notes file)
    reached the real file.
  - The test's first version passed cmd's command line as a list. Python re-quoted it, and every
    folder read "not there". One command-line string fixed that.
- **The open world never stops reading** (S1a's watch, `samples.jsonl`, pid 54096):
  - `menu?` at 568.9 MB, +55 s. `loading` from +61.5 s, at about 85 MB/s (678.8 → 3,240.7 MB in
    30 s).
  - From +130 s on, with the maintainer standing in the world, every 20-s window read 9.2–12.0 MB
    (111 windows). The settle rule asks for under 2 MB, so `world?` never fired.
  - `load-timeout` fired at +362.8 s ("loading for 301 s, read 3386.5 MB"), and `--kill-on-hang`
    ran `taskkill /F /T /IM GRB.exe`.
- **The fix, replayed offline on those samples:** with the new edge (25 MB per 20 s past 1,536 MB),
  `world?` comes at +113.6 s, with 17.4 MB in the last 20 s. 15 MB would give +115.7 s, and 40 MB
  +107.5 s.
- **Selftests:** layer 1's `--no-windows` 67/67, full 95/95; the orchestrator's 354/354.

### What changed
- **Run folders:**
  - Both tools now default to `%USERPROFILE%\grb_harness\runs\` (it was `%LOCALAPPDATA%`).
  - Layer 1 writes a probe file into each new run folder (watch, hook run, check), asks `cmd.exe`
    whether it is there, and refuses with exit 5 if not, before any launch or hook. A path with `%`
    goes through PowerShell's `-LiteralPath`, since cmd would expand it.
  - The orchestrator asks the same of its `harness.log` right after the probe
    (`run_dir_visible`).
  - `plan` flags a run root under `%LOCALAPPDATA%` or `%APPDATA%` (not `%TEMP%`) on Store Python.
- **The world edge (layer 1):**
  - Past `--world-min-mb`, `loading` turns `world?` when reads fall under `--world-settle-mb`
    (default 25) per `--settle-secs`. Under it, only `--settle-mb` counts, as before.
  - `load-timeout` is now a hang only under `--world-min-mb`. Past it, a window that answers is
    taken as `world?`, never killed; a hung one is left to `not-responding`.
  - References are now also checked during `loading`, so a `world` match ends a load. None exist
    yet.
  - The watch's JSON and report carry `world_signal`: `settle`, `stream`, `load-timeout`,
    `attached` or `ref`.

### INFERRED
- **25 MB per 20 s fits one run, standing still.** Driving, flying or a fast camera may stream more
  than that. Such a world reaches `world?` only through `load-timeout`, 300 s after the load
  started.
- **Only new files are redirected.** That is consistent with both results here (new files hidden,
  an edit to an existing file passed through); it is not taken from Microsoft's documentation.
- **A load that stalls past 1,536 MB with an animated loading screen** now reads as `world?`,
  where it used to be a `load-timeout` hang. Reads alone can't tell them apart; a `world` or
  `loading` reference can.

### Files
- `tools/grb_launch_watch.py`, `tools/grb_harness.py`, `meta/test-harness.md` §3.2, §3.3, §3.6, §3.8,
  §8, §10.2, §11.

## Entry — 2026-12-04 — STEP 1 answered in part: GRB loads our modified kilt cloth, the flipped gravity reaches the cloth instance, and the hem still hangs

**Question.** S1a (2026-12-03, ninth) left two explanations for the hanging hem: the game never
read our copy, or gravity isn't a runtime field. Layer 3 then found a third possibility, and a way
to read all three: the resident cloth package and each instance's gravity at `obj+0x180`
(2026-12-03, its addendum under (seventh) and its vanilla window). This launch put S1 in again and
read all of it.

**Sources and method (SylDesk, live, 04:14–04:23).**
- **The grant.** The maintainer said "S1 now".
- **The run.** The hub ran the harness from `main` at 481411d, with a scratch copy of
  `s1a.run.json`. The copy has no quit step, so layer 3's read could follow the kilt probe.
- **Two reads on GRB pid 56328.** The hub ran `grb_memprobe.py kilt --pid 56328 --seconds 40
  --hz 10` by hand. Then layer 3 ran its `asset` read (branch `claude/memprobe-asset-473e1e`,
  read-only): the package's gravity sign bytes, diffs against the vanilla and S1 references, and
  `obj+0x180` on each kilt instance.
- **The close and take-out.** The hub closed GRB with `grb_drive.py run --script quit`, then ran
  the pinned take-out and `check end` by hand, for the reason under the harness finding below.

### VERIFIED (live, SylDesk)
- **S1 was in.** The put-in took 16.6 s, and `check launch` passed.
- **GRB loaded into the world with S1 in**, for the second time.
- **The hem hung normally, as on 2026-12-03.**
  - The hub's kilt probe located `female0` in 57.53 s through `vtable:slot0`, and found two kilt
    instances, of 262 and 120 particles.
  - Samples from 04:19:53.8, 399 of 399 valid: `ratio_to_rest` median **0.955** (p10 0.950,
    p90 0.962), against 0.953 on 2026-12-03.
  - The hem drop's median was 0.5611 m, against a rest drop of 0.5875 m.
- **The game read our copy** (layer 3's `asset` read, as reported to the hub).
  - Female LOD0 (139,529 B) and LOD1 (57,138 B) are resident in full. Each reads `41 41 41 41` in
    its four gravity sign bytes.
  - Each differs from vanilla in exactly those 4 bytes, and from the S1 file in 0 bytes.
  - The male LODs weren't resident: the maintainer's operator is female.
- **The flipped gravity reached both cloth instances.** Instance `0x2144d8af030` (262 particles,
  female LOD0) and `0x214a0ba5440` (120 particles, female LOD1) both hold `(0, 0, +10)` at
  `obj+0x180`. In the vanilla window (2026-12-03) the same field held `(0, 0, −10)`.
- **The install is back to vanilla.** The take-out ran by hand in 15.0 s. `check end` found both
  forges at `754F960E…8D75` and `FDC8EF01…84CC`, both PrefetchInfos at `A3CCBF46…` and
  `EC888557…`, and IN SYNC at 2,409 and 115 entries.

### What this settles
- **Verified: a modified GRB cloth file loads, from a patch-forge override.** The game read our
  bytes, and they reached the runtime cloth instance. Two earlier steps line up with this: a new
  entry in both patch forges, with prefetch records copied from each base forge (2026-11-30), and
  `clothwrap.py`'s fixed writer. Route A's first gate, "can a modified cloth take effect at
  all?", is now answered for loading.
- **Ruled out:** "the game never read our copy", and "the asset's gravity never reaches the
  instance".
- **Still open:** why `+10` in `obj+0x180` leaves the hem hanging.

### INFERRED
- **Not verified: that the solver steps with `obj+0x180`.** It could be a copy kept for another
  use, while the solver reads a global or world gravity.
- **If the solver does use it,** something later holds the hem: MaxDistance or another per-particle
  constraint, a damping or scale factor, or a skinning blend that dominates the simulated
  position. Layer 3 has been asked which of these vanilla captures and the cloth file can settle
  offline, and which need a live read.
- **S1b and E1 are worth revisiting.** S1b (the one-forge override) and E1 (the re-encoded mapping)
  were gated on the hem riding up. Loading is now proven, and layer 3's read can show which
  forge's copy is resident. E1's open question is whether our encoder's mapping drives the mesh,
  which no longer depends on gravity.

### Harness finding (verified)
- **The watch never left `boot`.** The maintainer clicked through the title screen and the menu
  quickly, so reads never settled in the menu: `menu?` never fired, and `loading` was never
  entered.
  - The phases were `starting` at +4.0 s, `splash` at +18.4 s and `boot` at +30.9 s.
  - Reads were at 3,227.8 MB by +120 s, with the maintainer in the world.
  - 2026-12-03's world rules only run from `loading`, so `world?` couldn't fire, and `boot-timeout`
    (300 s after the process started) would have killed GRB in the world at about 04:21.
- **The hub stopped the watch process only** (04:18:48). The orchestrator then did as designed:
  it saw no usable watch result, waited 60 s, found GRB alive at the probe gate, printed
  "TAKE-OUT NOT RUN", and handed over to the hub.
- **The fix is with layer 1:** a boot past the world threshold should be able to reach `world?`,
  and `boot-timeout` should never kill a responsive game past it.

### Files
- `C:\Users\<user>\grb_harness\runs\20261204-041450_S1a-read\`: `report.json`, `watch\`,
  `probe-by-hand\` (every sample), `quit-by-hand\`, `takeout-by-hand\`, `check-end-by-hand\`.
  Layer 3's read and its JSON are on its branch.
- The scratch run spec (`s1a.run.json` with `"end": null`) was not committed.

---

## Entry — 2026-12-04 (second) — The watch after a click-through: from `boot` straight to the world

**Trigger:** the hub's report on S1's run of 2026-12-04 04:14. That run is the entry above this one
on main's side. The watch never left `boot`, though GRB was in the world. The fix is on the
`test-harness` branch. Nothing here touched the install or launched the game.

### VERIFIED (the run's `watch\samples.jsonl`, SylDesk, pid 56328)
- `splash` at +18.4 s, `boot` at +30.9 s (the engine window after 15.6 s).
- The maintainer clicked through the title and the menu before reads settled:
  - Between 200 and 1,536 MB read, the quietest 20-s window still read **38.4 MB** (at +68.9 s,
    ~600 MB). `menu?` needs under 2 MB, so it never fired, and nor did `loading`.
  - 572.9 MB at +60 s, 1,809.8 MB at +91 s, 3,227.8 MB at +120 s; then **9.6–15.3 MB per 20 s**
    from +136 s, in the world.
- The phase was still `boot` at +161 s. The world edge from the day before ran only from `loading`.
  With `--kill-on-hang`, `boot-timeout` (300 s after the process started at +16.3 s) would have
  killed GRB in the world at about +316 s. The hub stopped the watch by hand at 04:18:48.
- **Replayed offline:** with the edge also running from `boot`, `world?` comes at **+136.3 s**, with
  15.3 MB in the last 20 s.
- **Selftests:** layer 1 `--no-windows` 67/67, full **98/98**; the orchestrator 354/354.

### What changed (layer 1)
- The world edge (past `--world-min-mb`, under `--world-settle-mb` per `--settle-secs`) now also
  applies from `boot`, `menu?`, `menu` and `loading-settled?`, with the engine window up.
  `world_signal` is `stream` (or `settle`), and the reason names the skipped phase.
- `boot-timeout` is a hang only under `--world-min-mb`. Past it, an engine window that answers is
  taken as `world?` (`world_signal: boot-timeout`) and never killed; a hung one is left to
  `not-responding`. This is the same rule `load-timeout` got the day before.
- Three new stand-ins read straight from the boot into a streaming world: `click-through`,
  `click-heavy` and `boot-hang`.

### INFERRED
- **The menu never reads 1.5 GB.** On SylDesk the menu sat at ~0.57 GB in 2026-10, at 568.9 MB in
  S1a, and around 600 MB here. A phase past `--world-min-mb` is taken as a world on that basis.
  A future menu that streams more (a new season's assets, say) would need the threshold raised.
- **The menu doesn't always settle either.** Here it read at least 38 MB per 20 s, though the
  maintainer moved through it quickly. Whether an idle menu settles under 2 MB is shown only by
  S1a (0.5 MB windows), not by this run.

### Files
- `tools/grb_launch_watch.py`, `meta/test-harness.md` §3.2, §3.3, §3.8, §10.2.

---

## Entry — 2026-12-04 (third) — Live: Steam Input was eating every pad button; with it off, the held LS sprints

**Where:** SylDesk, vanilla install (S1 taken out; check end passed 04:23), 04:28–05:13, harness
layer 2 (`tools/grb_drive.py`, branch `claude/harness-drive-day`). The window was granted by the
hub on the maintainer's word at each step. Full run table: `meta/notes-harness-input.md` §1.15.

**The question.** No pad button had ever been seen to work in GRB. Sticks had: walks and camera
turns in every pad run since 2026-12-03. But D1–D3's LS didn't sprint, and today `prepare`'s B
didn't crouch.

- **VERIFIED (live), the cause: Steam Input.**
  - It is on globally for Xbox pads (`SteamController_XBoxSupport=1`), and GRB had no per-game
    override.
  - With it on, START twice opened nothing (92 frames, the minimap never left). That was after GRB
    had taken the pad, as its own toast shows.
  - After the maintainer turned Steam Input off for GRB **and restarted GRB**, START opened the
    Loadout menu and B closed it.
  - Turned off while GRB was running, GRB stopped seeing a newly plugged pad at all.
- **VERIFIED (live): the held LS sprints.** This is `SPRINT_HOLD`: the stick, then LS held from
  0.6 s to 3 s.
  - On the minimap speedometer (notes §1.12), the walk read 2.49 px/s and the sprint 4.22 px/s, a
    ratio of 1.69. D1/D2 had read 0.83–0.98.
  - By eye, the sprint frames show a running gait, the rifle low, and the sprint camera: pulled in,
    with motion blur at the edges.
  - She started kneeling, so the walk is a crouched walk.
- **VERIFIED (live): GRB takes a newly plugged pad ~2 s after the plug.** Its "Input device
  connected." toast and Steam's "Controller Connected" both show it. `prepare`'s 0.6 s stand walked
  into nothing, so both scripts now stand 3 s first.
- **NOT ESTABLISHED: the stance.**
  - B (twice) and R3 each changed nothing in the world; R3 did nothing visible at all.
  - GRB's live bindings aren't on disk in readable form: `DefaultBindings.map` is a device map.
  - She also walks upright and kneels at every stop, so whether she was crouched at all was open.
    Next: the maintainer reads crouch in GRB's controller settings.
  - **Answered after the window, offline, from the sprint run's own frames.** She kneels at the stop
    after the crouched walk (frame 80). She stands, and stays standing, after the sprint: through
    the 3.5 s settle, the camera swing and the run's end (frames 120, 147, 179). So she was crouched,
    and a sprint stands her up. That makes a short sprint a viable "stand up" for `prepare`, with no
    crouch button needed. It rests on one sample, from a crouch; inferred for prone and standing.
- **`record` ran once live.** It took 264 frames (Connect, the splash, GRB's main window) and the
  presses in them, redacted. It saw the world at +130.1 s, but another app came to the front 0.9 s
  before its 3 s hold, so it was stopped by its STOP file. Open: a hold that survives a switch to
  another app.
- **Tool changes in the window:**
  - `d5b3df4`: a 3 s stand before prepare's walk;
  - `7cb7859`: the walk lasts 2 s;
  - `be64605`: the walk check gets its own line (1.2), and prepare's bursts save frame times;
  - `6aa02fd`: the pad selftest reads buttons back;
  - `bc7b197`: `--pad-repeat-ms`, a held report resent every 16 ms, untested live;
  - `84cec5a`: take-focus watches for idle through the whole wait;
  - `a20c0ed`: `--stance-button`.

  `--no-window` selftest: 29 passed, 1 skipped.
- **For the hem metric:** the 05:12 sprint run is a vanilla burst in daylight, with walk, sprint and
  turn: a candidate first vanilla baseline. It is at
  `D:\GRB_Backups\harness-runs\20261204-051201_sprint1-hold\motion`.

**Then (offline): `prepare` stands her up with a sprint.** The maintainer asked to build it in. Notes
§1.16 has the details.
- `--stand-by sprint` is now the default. After the walk comes the held sprint and a stop. The
  minimap's ground speed must reach 1.25× the walk's, or the run stops `stance_unclear`, naming Steam
  Input as the likely cause.
- The stance is then set to standing: GRB ends a sprint standing (seen live from a crouch).
- `--stand-by crouch` keeps the toggle-and-watch for when the crouch button is known.
- **VERIFIED (offline):** the speedometer, now in the tool as `ground_speed()`, reads sprint ÷ walk
  0.86, 1.00 and 0.85 on D1–D3 (LS ignored) and 1.58 on 05:12's sprint. 1.25 is their middle, as a
  ratio. The selftest's fake GRB got a scrolling minimap of its own: the sprint is confirmed from a
  crouch and from prone, and refused when GRB ignores LS. 30 passed, 1 skipped; replay 7/7.
- **INFERRED, until a live run:** standing from prone or from standing, a ratio over 1.25 from a
  standing start, and open ground ahead.

**Then (offline): what the morning's recorded launch shows** (notes §3.3).
- **VERIFIED (from the record):** Ubisoft Connect, already signed in, needed no input. It showed its
  launch splash ("Synchronizing your Achievements/save games with the cloud") for 5.6 s and closed
  itself.
- **VERIFIED (from the record):** GRB shows a **character select** between two loadings. The
  title-to-world pad path didn't know it and would stop there. One mouse click on the character card
  loaded the character.
- **INFERRED:** S1a's launch had the same menu, between shots taken seconds apart.
- **The plan** toward the maintainer's unattended run is M1–M5 in notes §3.3. In short: a read-only
  `await-game` that never clicks Connect, a path v2 through character select, and the chain
  `prepare`, `kilt-motion`, `quit`, each with its smallest live window, then an interface for the
  orchestrator.

**Then (offline): M2 and M3 built, toward the unattended run** (notes §3.3). The maintainer and the
hub approved Connect as watch-only and a gated click at character select.
- **`await-game`:** from a Steam launch until GRB's main window is up. Read-only, and it never clicks
  Connect. A Connect screen other than its launch splash stops it, and so does Connect stuck up.
- **Path v2,** `tools/paths/launch-to-world-pad.json`: pad A at the title, then one gated mouse click
  on the character card, then the world. A pad path now waits 3 s after the plug.
- **VERIFIED (offline):**
  - Reference screens now carry their scale. `classify()` decimates a larger live frame first. S1a's
    word-sized regions had read 0.27 on the record's half-size frames.
  - A real bug in `compare()` is fixed: a region flat on one side only matched on its level, and a
    black boot frame read "connecting".
  - The new screen set reads the record's launch end to end, and S1a's full-size shots across the
    scale.
  - `await-game`: 6 selftest cases, and the record's own timeline.
  - Path v2: 9 of 9 cases on a fake GRB made of the record's frames, B never sent.
  - Selftest 32 passed, 1 skipped.
- **INFERRED, until M3a's window:** that pad A passes the title, that character select looks the same
  to its label regions in pad mode, and that the click acts the same in pad mode.

**Then (offline): a second reader's review of M2/M3, and the fixes** (notes §3.3). A read-only
reviewer, given the code and the rules, found no way for `await-game` to send input or touch Connect,
and no stop that leaves anything held.
- **Its main finding:** the click was gated on the screen, not on where GRB's cursor is. If GRB
  didn't follow the move, the button could have gone down on another menu item, or on the hover
  popup's Delete character.
- **The fix:** the click is now gated on `charselect_hover`, GRB's hover popup beside the card,
  which GRB shows only while the pointer rests there. No popup, no click.
- **Also fixed:**
  - the window under the point must be GRB's right before the button goes down (`click_blocked`);
  - `await-game` never hands over GRB while a Connect screen waits on a person;
  - no sending step may expect `unknown`;
  - the pad settle watches only the guard.
- **VERIFIED (offline):**
  - hover frames read 1.0 on the new state and plain character select 0.28–0.39;
  - `replay_record.py` 10/10, including a GRB that never follows the pointer: no click, the run
    stops;
  - selftest 32 passed, 1 skipped; S1a's replay 7/7.
- **INFERRED, until M3a:** that GRB follows our pointer after the pad was used, and shows the popup.
  M3a's `hover-check` proves it without a click.

**Then (live, 06:41–06:46): M3a** (notes §3.3). GRB was closed. The hub launched it through layer
1's watch; `await-game` and `launch-to-charselect-pad.json` ran. Run dir
`D:\GRB_Backups\harness-runs\20261204-064152_m3a`.
- **VERIFIED (live):**
  - `await-game` handed over GRB's main window (pid 40720) after 69.5 s with no input: Connect for
    ~2 s, GRB's splash not handed over.
  - **Pad A passes GRB's title.**
  - The path waited through the connecting dialog, the title coming back, and loading.
- **FOUND:** character select read as unknown. The three label regions scored 0.97, 0.84 and 0.80,
  under the 0.85 line. Decimated one pixel to the right, the same frame scores 0.995, 0.955 and
  0.945: the record's crop and the live frame keep different pixels when every second one is taken.
  After ~2.5 min on "unknown" the maintainer touched the machine, and the guard tripped and handed
  back. No click ever went out.
- **FIXED (offline):**
  - `classify()` takes each state's best over every decimation phase (`thumb()` reads the full frame
    at a phase, without copying it). The live character select reads `charselect`.
  - Every other recorded frame was checked with it, and nothing new passes: S1a, the record, today's
    prepare, probe and sprint frames, D1–D3.
  - A long unknown keeps a frame every 10 s, where before one state name hid 2.5 min of screens.
  - An abort's details (the guard's events) reach `run.json`.
- **NOT PROVEN YET:** character select in pad mode, and the hover check. They wait for the next M3a.

**Then (live, 07:00–08:10): the full window, a click at character select, and the chain** (notes
§3.3). The maintainer said "Go, full window". Run dir `D:\GRB_Backups\harness-runs\20261204-070056_full`.
- **VERIFIED (live):**
  - `await-game`, again exit 0, ready after 38.5 s with no input. Connect's launch splash was
    recognized and let pass.
  - M3a again: pad A passed the title, and **character select read `charselect`** after the phase
    fix. Its `hover-check` then failed: **GRB never registers our pointer as a hover.** Its own
    cursor follows ours (the maintainer saw it on the card), but no popup and no list focus came from
    an absolute move, a 3 px jiggle or a slow seek.
  - Probes at character select, each gated, none with a retry, Del never sent: the pad (d-pad, A,
    stick) and the arrow keys do nothing there without list focus. Relative `SendInput` moves are
    accelerated by Windows and not confined: a seek swept above the card.
  - **One injected left click on the card selects the character** (the maintainer: "either click it
    or press space"), gated on character select and on GRB's window being under the point. Loading
    and the world followed.
  - **M4 on the pad, back to back:** `prepare` exit 0 (the stance set by the sprint route, 1.65× the
    walk, from standing), `kilt-motion` exit 0 (moved 8.21), `quit` exit 0 (3.0 s).
  - The guard stopped two runs for a person's touch (06:46, 08:05), both the maintainer's.
- **FOUND, and fixed (offline):** a seek stopped `guard_lost` on 168 of 169 of our own mouse events
  seen. The heartbeat now tolerates a deficit of one in 100 (at least one); more still trips it.
- **DECIDED:** the character step is one gated click, and the hover gate is gone (GRB never shows
  the popup for us). M3a's path drops `hover-check`. A light dimming overlay that leaves the labels
  readable would pass the gate; a modal over the card would take the click, and the step then stops.
  Accepted on the live evidence.
- **INFERRED:** crouch may be B after all. GRB's own on-screen hint names it, and the earlier B
  presses ran while Steam Input still ate every button. The sprint route doesn't need it.
- **NOT PROVEN YET:** the whole path from the title to the world in one run (M3b), then the
  orchestrator (M5).

**Then (live, 08:21–08:30): M3b and M4, from a Steam launch to GRB closed** (notes §3.3). The maintainer
said "go for M3b, im ready", then "Yes, run M4". The hub launched through layer 1's watch. Run dir
`D:\GRB_Backups\harness-runs\20261204-082141_m3b`.
- **VERIFIED (live):**
  - `await-game` exit 0 after 44.5 s. `launch-to-world-pad.json` exit 0, all six steps `ok`, from the
    title to the world in 1 min 50 s, **with nobody touching**.
  - `prepare` (the stance by a sprint, 2.43×), `kilt-motion` (moved 3.41) and `quit` (3.5 s): all
    exit 0 on the same GRB.
  - So every step of the unattended run has now run live, in two goes with one go between them. Only
    M5, the orchestrator that runs them as one command, is left.
  - Character select's first frames are busy: two spinners mid-screen and no operator model. In the
    record that lasts 3.7 s.
- **INFERRED:** GRB ignores a click while character select is busy. Loading came 37 s after
  character select showed, past the first attempt's 30 s timeout; after the 08:05 click it came within
  10 s. The first click went out ~3 s in.
- **FIXED (offline):**
  - The character step waits 5 s, then makes up to 4 clicks, 17 s apart, each gated as before.
  - It takes the connecting dialog as arrival, and `load-world` expects connecting or loading.
  - A path step's JSON now carries `attempts`, `sent_s` and `at_s`.
  - The record replay models the busy start and a click that goes through connecting.

**Then (offline): the hem metric calibrated on a real vanilla burst** (notes §4.4). The operator wears
the Tactical Kilt, so the day's pad runs are vanilla kilt bursts. Only the 08:28 one (after M3b) shows
her standing with the whole kilt in view; 08:08's camera sat too close, and the 2026-12-03 runs have her
kneeling. Baseline: ROI from the waist to the feet, `stand` and `settle2`, saved under
`D:\GRB_Backups\harness-runs\hem-baselines\`.
- **VERIFIED (offline, real frames):**
  - The burst against itself: `hangs`, both halves; drop 1.71 (p10–p90 1.52–1.87).
  - The same frames with the hem painted ~13 %, ~26 %, ~47 % shorter: `unclear`, `rides_up`,
    `rides_up`. No confident `hangs` on a hem that rose.
  - Another session in fog: `unclear`. A baseline holds for its own place and light.
  - Crouched bursts: `rides_up`, the same direction as layer 3's crouch reading.
- **FOUND, and fixed:**
  - GRB's camera still moves in `stop` and early `settle`, so the hem's place in the frame swings from
    0.42 to 0.98 of the ROI. Those phases are no longer static by default.
  - The backpack is the kilt's colour: the ROI starts at the waist.
  - With the camera pulled in, the torso read as a hanging kilt: a confident `hangs` for the wrong
    reason. Now a `hangs` needs the kilt's top seen inside the ROI, else `indeterminate`.
  - Selftest 35 + 1 skip.
- **NOT YET:** a real ride. Only the modded run can show one.

**Then (offline): a second reader's review of the guard and the click, and the fixes** (notes §3.3).
A read-only reviewer, briefed by the hub, found no blockers and confirmed the gates, the release path,
and that Delete is unreachable.
- **FIXED (should-fix):**
  - The click's window check now runs after the screen gate, right before the down, together with a
    check that the pointer is still within 2 px of where it landed. Before, a toast that appeared
    during the gate's look could have taken the click.
  - Before any click, the guard must have seen our own pointer move. The heartbeat's slack let a deaf
    mouse hook (1 sent, 0 seen) pass before the first click.
- **FIXED (nits):** the heartbeat's slack stops at 3 events. `path_check` refuses bad step numbers,
  which the run used to read only after the pad was plugged.
- **VERIFIED (offline):** selftest 37 + 1 skip, with the new cases.

---

## Entry — 2026-12-04 (fourth) — Character select is not the world: a higher threshold, `select?`, and the HUD minimap as the world signal

**Trigger:** the hub's report on M3a (pid 40720, `C:\Users\<user>\grb_harness\runs\20261204-m3a\watch`).
Layer 1 said `world?` at +118.6 s ("reads settled at 1605.8 MB"). Layer 2's frames showed GRB still
at character select. The fix is on the `test-harness` branch. It reads only saved run folders;
nothing touched the install or launched the game.

### VERIFIED (saved watches on SylDesk, read offline)
- **Character select reads about 1.6 GB, and the world twice that.**
  - From the `samples.jsonl` of five watches, character select read 1,601.5 MB (restart),
    1,602.4 MB (record-launch) and 1,605.8 MB (M3a).
  - The worlds read 3,236–3,365 MB: S1a 2026-12-03, S1's click-through, record-launch, restart.
  - In record-launch and restart, layer 2's pad path waited at character select under 20 s (a flat
    1,602 MB from +82 s to +98.7 s), so no settle fired and the load ran on into the world. M3a
    waited longer: 0.5 MB in the last 20 s, past the old 1,536 MB threshold, so `world?`.
- **GRB's HUD minimap separates them by picture.** I ran layer 2's `minimap()` (`grb_drive.py`)
  over all 56 PNG shots layer 1 saved in S1a, record-launch, restart and M3a. They are the
  1584×861 client area, the size layer 2 fitted it on.
  - Every in-world frame read **seen**: ring 0.82–0.95, arrow 0.19–0.20, around 0.
  - No frame before the world did: splash, boot, menu, loading, and M3a's character select at
    +118.6 s (ring 0.281, arrow 0). The highest of them read ring 0.292, arrow 0.011.
  - The minimap showed 15–20 s before the reads eased: S1a +93.8 s against +113.6 s,
    record-launch +122.3 against +139.4, restart +133.3 against +148.2.
- **Importing `grb_drive.py` from layer 1 has no side effects that matter.** Its DPI awareness is
  set only in its `main()`, and its atexit hook releases only what it holds, which here is
  nothing.
- **Selftests:**
  - layer 1 `--no-windows` 70/70; the orchestrator 354/354.
  - One full round: 103 of 104. The one failure was `load-hang`: its stand-in now eases inside the
    character-select band, so it is `select?` by design. The test was fixed afterwards.
  - That round ran while GRB (pid 40720, M3a's) was still up. I hadn't checked first; the hub was
    told. The stand-ins are off-screen Python windows, followed, captured and killed by their own
    pids, so nothing reached GRB.
  - **The rerun, with GRB closed (08:11–08:12, after the hub's all-clear): 105/105.** The new jobs
    gave these phases:
    - `select-world`: `select?` +8.9 s, then `world` by minimap +11.5 s;
    - `select-reads`: `select?` +8.9 s, then `world?` by stream +15.8 s;
    - `select-band`: still `select?` at the 12-s limit, not killed;
    - `load-hang`: still a `load-timeout` kill.

### What changed (layer 1)
- **The world by its HUD minimap.**
  - From `boot` on, each frame layer 1 already grabs goes through layer 2's detector. Two frames
    in a row make it `world` (no question mark), `world_signal: minimap`.
  - `--no-minimap`, a missing `grb_drive.py`, the HUD off or a black capture leave it to the
    reads. The JSON's `minimap_used` and each sample's `minimap` say which.
- **`--world-min-mb` is 2,560** (was 1,536).
- **New `select?`.** A load that settles, or eases under `--world-settle-mb`, between
  `--select-min-mb` (1,200) and the world threshold is character select. Reads resuming from it
  (or from `loading-settled?`) are the second load, back to `loading`. An eased load in that band is
  never a `load-timeout`.
- **A stand-in that settles at "character select", loads again and draws a minimap** at layer 2's
  geometry. Through layer 1's PrintWindow capture, layer 2's detector finds it.

### INFERRED
- **2,560 MB is a midpoint between two plateaus,** fitted to one install and one character's spawn
  points. A world loaded in under 2.5 GB with the HUD off would stay `select?`, never `world?`. No
  such world is known.
- **The minimap's fit is for GRB windowed at 1584×861.** Another size reads as no minimap, which
  fails closed.

### Files
- `tools/grb_launch_watch.py`, `meta/test-harness.md` §3.2, §3.8, §10.2.

---

## Entry — 2026-12-04 (fifth) — M5: the unattended run, wired into the orchestrator

**Trigger:** the hub assigned M5, the last milestone of layer 2's unattended-run plan (notes
§3.3). The steps had all run live in two goes (M3b, then M4); only the one command that runs them was
missing. **The decision it rests on:** the maintainer answered `test-harness.md` §8 ("May the
harness take focus and own the machine for the whole run?") in layer 2's pane, verbatim: "Yes,
it owns it". Built offline on `test-harness` from `177c553`; nothing launched.

### What was built
- **The orchestrator's unattended route** (a spec's `to_world` block, `test-harness.md` §11.1):
  1. Layer 2's `await-game` starts first. It leaves out every window already open when it starts, so
     the launch waits for its "waiting up to" line.
  2. Layer 1 launches through Steam and guards the launch in the background, with its hang rules.
  3. Layer 2's path takes GRB from the title through character select into the world. Its classifier
     is the authority for the world.
  4. A new `--stop-file` ends layer 1's watch without a kill.
  5. A new `in_world.prepare` sets a known start before the probe and `kilt-motion --take-focus`.
  6. Then quit, the take-out gate, the take-out.
- **Fail-closed pre-flight:**
  - tool pins: SHA-256 of each layer-2 file the route runs, at `7ad4203`; a mismatch refuses
    before any call;
  - Steam Input confirmed off for GRB;
  - the ViGEm bus;
  - GRB closed.
- **`putin: false`:** a vanilla run that puts nothing in, takes nothing out, and runs the end checks.
  `vanilla-pad.run.json` is the done run and the scripted vanilla calibration in one.
- **Layer 1:** `--stop-file`; `probe` reports `steam_input`, read from the logged-in Steam account's
  `localconfig.vdf` by a small KeyValues reader.

### VERIFIED
- **Where Steam keeps GRB's Steam Input setting** (SylDesk, read-only): `userdata\<account>\config\
  localconfig.vdf` → `UserLocalConfigStore` → `apps` → `2231380` → `UseSteamControllerConfig "0"`,
  beside the global `SteamController_XBoxSupport "1"`.
  - That is the state in which pad buttons reached GRB (layer 2's notes §1.15), and it matches the
    hub's earlier read.
  - The account is the running client's `ActiveUser` (HKCU), else `loginusers.vdf`'s most recent one.
- **`await-game` leaves out windows already open** and logs "waiting up to …" right before
  `await_loop` (`grb_drive.py` at `3abfccf` and `7ad4203`, `cmd_await`). That's why it must start
  before the launch. The orchestrator waits for the words "for GRB's main window", which only
  `await-game` prints.
- **Selftests:**
  - the orchestrator: **410** on fake tools, ten of them for the route;
  - layer 1 `--no-windows`: **79**, including `--stop-file` on a windowless child process and the
    Steam Input reader on fake Steam trees.
- **`plan` on `s1a-pad` and `vanilla-pad`:**
  - from this branch, every step is in order and Steam Input is off. Four of the five tool pins
    mismatch, because layer 2's branch isn't merged.
  - On a copy of the tools with `7ad4203`'s files in place, both plans are ready, with no problems.
  - Layer 1's minimap import also works against `7ad4203`'s `grb_drive.py`.
- **The pin moved once.** It was first `3abfccf`. Layer 2's branch then went on: `28b1e0b`, the hem
  metric, and `7ad4203`, its second reader's two should-fix items (the click re-checks its spot right
  before the button goes down; no click until the mouse hook has seen the pointer move). Each
  changed `grb_drive.py` only, and no exit kind changed. At the hub's word the specs pinned
  `7ad4203`; the other four files are the same as at `3abfccf`.
- **The pin moved again, after the done run, to `73760a8`** (one commit on main `4834176`).
  - Its change: a pointer wiggle that wakes GRB's mouse mode before the character-select click. In
    both pad-route runs the first click did nothing (M3b ~3 s in; the done run ~8 s in, past the
    record's 3.7 s of busy spinners), and the retry loaded.
  - Changed: `grb_drive.py` (`88579664…4E1779`) and `paths/launch-to-world-pad.json`
    (`95AEC323…2F9719`), verified from `git show 73760a8:<file>`; the other three are unchanged.
  - The path's step budget is unchanged at 1,083 s: only the click's `send` string changed, with the
    same 5 s of waits. `await-game`'s line and `minimap()` are unchanged.
  - On a scratch copy of the tools with `73760a8`'s files, `plan` has no problems for `s1a`,
    `s1a-pad` and `vanilla-pad`, and layer 1's minimap import works.
- **And to `87629c9`** (one commit on main `a11e507`): every script's `run.json` keeps the guard's
  trip details, and each trip says how it was sent.
  - Both of the day's S1a-pad trips were the maintainer: a mouse touch, then a media key (vk 176)
    injected with no mark. The guard was right both times.
  - Only `grb_drive.py` changed (`3D8F1F9B…62DFF4`, verified from `git show`). The abort kinds pass
    through as before, and `await-game`'s line and `minimap()` are unchanged.
  - `plan` on an `87629c9` copy of the tools has no problems for all three specs.

### The standing median: `stand` and `settle2` only (the orchestrator's call, 2026-12-04)
- **Layer 2's suggestion,** relayed by the hub (notes §4.4): judge on `stand` and `settle2`, not on
  `stand`, `stop`, `settle` and `settle2`.
- **Taken for both pad specs.**
  - `stop` and `settle` follow a walk and a sprint by 0.5 s, and the hem can still swing there.
  - `stand` (after `prepare` and the probe's locate) and `settle2` (5 s or more after the sprint)
    are the calm windows. That is about 40 samples, over `min_samples` 20.
- **The reasoning is not "idle versus after moving".** Layer 3's three vanilla standing readings
  (0.758, 0.862, 0.970, its notes "Vanilla readings") are stances.
  - They differ in the waist height (0.936, 0.996, 1.056 m), with the hem at about 0.49 m in each,
    and they persisted (384 samples at 0.970).
  - No choice of phases removes that spread. All three sit far above the 0.6 line, and a ride-up
    would read near 0.3 or below.
- **No layer-3 run** has yet sampled the kilt during a scripted `kilt-motion`. The only two probe
  files were self-paced: S1a's (2026-12-03) and S1's (2026-12-04). So the per-phase effect is
  inferred, not measured.
- **The camera metric's first vanilla baseline** (layer 2, 2026-12-04 08:28, standing, daylight) is
  valid only for its own place and light. The pad specs therefore don't pass it to the drive, and the
  camera's word stays a cross-check: shown, never used.

### INFERRED
- **Only `UseSteamControllerConfig "0"` is taken as off.** Which other values mean what isn't
  documented by Steam, so the check fails closed on them.

### A second reader's review of `09a80bd`, and the fixes (2026-12-04)
A read-only reviewer had the code and the rules, not our conclusions. It found eight problems; each
was confirmed by reading the code, and the path's budget by grb_drive's own formula. All are fixed,
each with a selftest scenario:
1. **The take-out could race a launch still in flight.**
   - `await-game` could end during the 2 s settle, and the launch still went ahead.
   - After a failed `await-game`, the stop file cut layer 1's launch verdict short. Its `stopped`
     with no game alive then let the gate skip its settle.
   - **Now:** the launch happens only while `await-game` runs. After a failure, layer 1 gets up to
     180 s for its own verdict. A watch we stopped with no game alive makes the gate wait. A layer-2
     outcome stays the outcome.
2. **An error mid-route left the background launch watch running,** armed with `--kill-on-hang`,
   for up to 20 min. **Now:** the error and Ctrl+C paths end it (stop file, then PID), sweep twice,
   and the gate waits.
3. **A `/T` kill of layer 1's watch could reach GRB:** with `--launch exe`, or a Steam that the
   launch itself started. **Now:** `to_world` is Steam-only, Steam must be running at pre-flight,
   and layer 1's watches are never killed with `/T` on any path.
4. **The path's bound (660 s) was under its own budget:** 1,083 s of steps, a 1,143 s input
   deadline. **Now:** the path gets `--deadline-s 600` under its 660 s bound, so it stops itself
   with its JSON. That was layer 2's advice, of the reviewer's two options. `prepare` and
   `kilt-motion` stop themselves at 100 s of their 120 s bounds. `load_spec` refuses a
   `--deadline-s` at or over a step's bound. The launch watch runs 30 min.
5. **Layer 1 could kill a healthy GRB waiting at character select as a `boot-timeout`.** The route
   presses A before the title settles, so the phase stays `boot` up to ~1.6 GB, under the raised
   2,560 MB. **Now:** `boot-timeout` only under `--select-min-mb`, and `boot` can go straight to
   `select?`.
6. **The path still ran after a hang whose kill failed.** **Now:** a hang or crash layer 1 saw stops
   `await-game` and skips the path.
7. **A Steam Input read that raised could take the take-out gate's probe down** (exit 4, so
   test-still-in). **Now:** the probe catches any error there and reports `off: null`.
8. **Minor:** our own stop of `await-game` showed as a layer-2 abort with no kind. And `load_spec`
   didn't require `pins` and `steam_input` on a `to_world` spec. Both fixed.

Its list of what checked out fine:
- the verdict's tool lookups;
- Ctrl+C on the other paths;
- every alive path ending test-still-in;
- `putin: false` writing nothing;
- the Steam Input read;
- the pins refusal.

**Layer 2's own review of the wiring** (relayed by the hub): it matches their interface. Two nits
were folded in:
- the deadlines above;
- `vanilla-pad`'s pre-flight note, which credited the pad probe with layer 1's checks (GRB closed,
  Steam Input).

**After the fixes** (rebased onto main `4834176`): the orchestrator's selftest is 446, three runs in
a row. A fake ordering race in the selftest was steadied: the fake `await-game` now holds 1 s.
Layer 1's `--no-windows` was 80 before the done run began, and is not rerun while a window is live:
its `probe` check, which opens GRB's process, now skips itself when GRB is running. Layer 1's new
stand-in (`click-select`, a click-through waiting at character select past `--boot-timeout`) needs a
full window round.

### The done run (2026-12-04, 09:21; the hub's report, and the run's `report.json`)
- **`vanilla-pad` ran unattended from main `4834176`** (M5 without the follow-up), on the
  maintainer's "Go, done run".
  - It completed, with 12 of 12 steps at exit 0, and the install was untouched; end checks passed.
  - Verdict `hangs-normally`: the standing median over `stand` and `settle2` is **0.9469**, n 49.
    That's the first scripted vanilla baseline for STEP 1's rules.
- **Layer 1's trail:**
  - `boot` (+32.5 s); `menu?` at +98.3 s, which was character select (1,606.3 MB, settled straight
    from `boot`); `loading` (+100.8 s); `world` by the HUD minimap (+122.7 s, 3,156.6 MB).
  - The boot-timeout risk didn't bite: reads settled at character select, so `menu?` fired.
  - With the follow-up's rule, the same reads give `select?`, since the boot → `select?` rule comes
    before boot → `menu?`.
- **`probe_not_ready`:** no ready file within 60 s; the drive started at +60.1 s. The standing
  median still had 49 samples. Layer 3 is looking.
- **The cross-check:** `grb_drive.py`'s `metric` was `{"verdict": null, "why": "no --baseline given:
  …"}`, null on purpose. The report said "has no metric.verdict". It now says "no cross-check (…)",
  from the tool's own `why`.
  - `--baseline` stays off. Layer 2 found `settle2` junk for the camera (it never came back behind
    her after the turn). The baseline holds for its own place and light, and a disagreeing
    cross-check would still change the verdict's wording.

### The follow-up's window rounds (2026-12-04, after the hub's all-clear)
- **The first full layer 1 round (09:33) failed two checks:**
  - **`select-world`, a real flaw.** The shortcut to the world also ran from `select?`. At the first
    tick of the second load, the 20-s window was still mostly idle at character select, so the reads
    read as eased while the total crossed the threshold. That gave a `world?` the `loading` phase's
    own settle guard would have stopped. At real scale the threshold sits 954 MB above character
    select, so it can't happen there; the stand-in's 10 MB gap exposed it. **Now:** the shortcut runs
    only from `boot`, `menu?` and `menu`.
  - **`boot-hang`,** the old test against the new rule: its 40–400 MB band held the reads. It now
    runs with an empty band, like `load-hang`.
- **Then:** the full round passed 116/116 twice (09:36, 09:37), `--no-windows` 80, and the
  orchestrator 447.

### Not yet run live
- The character step's 5 s wait and retries (`3abfccf`): the done run's character select took one
  click. The follow-up's own rules (`a39035a` and after) haven't run live.

### Files
- `tools/grb_harness.py`, `tools/grb_launch_watch.py`, `tools/harness/s1a-pad.run.json`,
  `tools/harness/vanilla-pad.run.json` (new), `meta/test-harness.md` §3.8, §8, §10.2, §11, §11.1.

**Then (live, 09:21–09:28): the done run** (notes §3.3). The integrator's orchestrator ran
`vanilla-pad.run.json` from main on the maintainer's go: outcome `completed`, all 12 steps exit 0,
verdict `hangs-normally`. From GRB closed to the report, nobody touched the machine.
- **VERIFIED (live):** the unattended run works end to end. Layer 2's steps: `await-game` 43.8 s, the
  path 100.8 s, `prepare` 42.8 s, `kilt-motion` 79.2 s (moved 9.59), `quit` 8.9 s.
- **FOUND:** the first click at character select did nothing again (attempts 2; ~8 s in, past the
  record's spinners). The retry loaded the character.
- **INFERRED:** after pad A, GRB is in gamepad mode and wakes its mouse mode on relative motion. The
  absolute move before each click didn't help; the one first-try click (08:05) followed small
  relative moves.
- **CHANGED (offline):** the character step points onto the card and wiggles 4 px relatively before
  the click. Mouse steps may send relative moves of up to 20 px. Each click's gate frame is kept.
  The record replay models the gamepad mode. A re-pin is needed.

**Then (live, 10:31–10:35): S1a-pad, stopped by the maintainer's touch** (notes §3.3). The put-in, the
launch, `await-game` and the path ran; `prepare` stopped on `real_input` ("i touched the mouse"). The
take-out and the end checks then passed: vanilla, in sync, the run unjudged.
- **VERIFIED (frames):** the character step's kept gate frames. At the first click (~7 s into
  character select) a loading spinner still turns mid-screen. At the second (~25 s) there is none, the
  card's hover popup shows, and the click loads. Character select stays busy longer than the record's
  3.7 s.
- **FIXED (offline):** `prepare`'s `run.json` had no abort details. `burst()`'s input thread dropped
  them; now it keeps them, `prepare` and `kilt-motion` re-raise with them, and each real event the
  guard records has an `epoch`. Selftest 39 + 1 skip.
- **Then the rerun (10:41)** stopped in the path's character step on `real_input`: the maintainer
  ("Yes, that was me"). The path's `run.json` had kept the trip: two injected `vk` 176 (Media Next
  Track) events without our mark. Trip records now also carry `flags`, `extra` (the sender's mark) and,
  for mouse events, `from_ours_px`.

**Then (offline): a background route, designed** (notes §3.4). The maintainer wants runs on SylDesk
while they keep working. The design:
- GRB stays behind their windows. Focus is borrowed only for two short blips (pad A at the title, the
  click at character select), each waiting for a 2 s gap in their input and giving focus and the
  pointer back.
- During a blip, real input is swallowed (bounded to 3 s, decision D1) and aborts the blip, which
  retries at the next gap. Nothing is ever pressed into their window.
- No driving in the world: layer 3 measures the standing hem with GRB in the background.
- Captures come through `printwindow`, which reads GRB's own surface.
- **INFERRED, until window W** (7 short checks): that `printwindow` reads a covered GRB; that focus
  round-trips cleanly; that GRB registers a pad plugged while it's unfocused and takes a 1 s blip's A;
  that the cloth simulates the same behind other windows (GRB drops to 20 fps there). Nothing is built
  yet.

**Then (live, 11:03–11:24): window W, the background route's no-code half** (notes §3.4). The
maintainer kept working; GRB 56288 was launched by the hub.
- **VERIFIED (live):**
  - `printwindow` and `wgc` read GRB through a window covering it (`dxgi` saw the cover); this was
    `wgc`'s first live run.
  - Focus round-trips: 5 of 5, under 0.08 s each way.
  - **Behind the maintainer's window the cloth simulates as in front:** layer 3 saw 588 vs 581 of
    599 ticks change, ratios 0.944 vs 0.921. GRB didn't pause and kept rendering.
  - `WM_CLOSE` quits a background GRB (7.0 s).
  - The click at character select took 2 attempts again: a spinner at the first, the card's popup at
    the second.
- **So the background route holds.** Still to build and check: the blips (W3, W4, W6), and a click
  gated on the popup.

**Then (offline, layer 2): the background route, built** (notes §3.4, "Built"). Swallow mode in the
guard (held back from every window, at most 3 s, the deadline read inside the hook; ups always pass),
`Keys.blip()`, background mode (between blips any outgoing event is refused and the maintainer's input
stops nothing), a focus keeper that stands back only after a real click or Alt/Win/Tab,
`await-game --background`, path steps with `"focus": "blip"`, `run --background`,
`prepare --observe-only`, and `launch-to-world-bg.json`.
- **The character click now waits for the card's popup** (`press_on`) on both routes: the spinner is
  no longer clicked into.
- **VERIFIED (offline):** selftest 41 + 1 skip (blip, abort, swallow deadline, refusal between blips,
  the launch keeper, `press_on`, blip retries); record replay 14/14; S1a 7/7.
- **NOT YET RUN:** the never-stick checks (window round: kill, stall, an exception in a blip) and W3, W4
  and W6. Both need a granted window, and a second reader reviews the swallow and blip code before the
  merge.
- **Then the second reader's review of `687b6c2`:** swallow mode can't stick (confirmed). Four
  should-fixes, all fixed and selftested (notes §3.4):
  - the focus keeper remembers a choice until the front leaves GRB, counts Alt/Win ups, never restores
    a minimised window, never adopts shell windows;
  - a watchdog halts the run and gives the front back if a blip outlasts its swallow window; a refused
    give-back pushes GRB behind and stops the run;
  - no blip with a mouse button or modifier held;
  - the up of a held-back down is held back too.
  - Selftest 44 + 1 skip; replays 14/14 and 7/7.
- **Then the reader's re-check of `d034f01`:** fixed A (a choice is only a click that landed on GRB or
  the taskbar, Alt+Tab, or the front coming from the shell; AltGr typing is no choice), B (a refused
  give-back minimises GRB, asynchronously, and no cross-thread window call runs under the keeper's
  lock), C (an up the system has down is never held back), and the small items (the watchdog at most
  once a second; no front window at a blip's start minimises GRB). `blip_overrun` halts the run, on
  purpose. Selftest 44 + 1 skip; replays 14/14 and 7/7.
- **Then the reader's last look at `6949180`:** "Safe for the never-stick live window: yes". Fixed the
  one should-fix: a choice of GRB needs a window picker (taskbar buttons, Alt-Tab, task view); the
  desktop and Start/Search are shell but no picker. Also: no window in front at a blip's start halts the
  run; `_top_at` uses DWM's visible frame; swapped mouse buttons are mapped. Selftest 44 + 1 skip.
- **Then (live, 12:32): the never-stick window.** The full selftest window round on `d865acf`: 56/56.
  Input flowed again after the swallowing process was killed, while its hook was hung, and after an
  exception inside a blip. Swallow mode can't stick.
- **Then (live, 12:34–12:38): the blip checks.** W3 passed: a 1.0 s blip with pad A passed the title.
  W4 found that character select's busy spinner never clears with only 2 s blips of focus (20 blips,
  ~80 s; with GRB in front it cleared within ~25 s), so the background route can't cross character
  select as built. A keeper flaw: GRB's main window held the front for 53 s after the launch. W6 not
  done. Open: how to cross character select (notes §3.4).
- **Then (offline): the keeper flaw, read and fixed.** The first reading ("the splash, resized") was
  wrong. GRB's main window is its own window (`ScimitarEngineWindowClass`). The launch keeper's one
  try for it was refused, and it never tried again: it marked a window as handled before trying. Then
  the run started with GRB in front and took that for the maintainer's choice. Now the launch keeper
  is the run's keeper on its own thread (every self-raise, the same choice rules, retried each second).
  Neither keeper takes a GRB or Connect window for the maintainer's. A run that starts with GRB in front
  sends it back to their topmost window. Not yet seen live: whether the title comes up and a pad is
  taken with GRB behind, since in the blip checks both happened with GRB in front.
- **Then (live, ~12:55): probe B, a foreground hold at character select.** Before the front was taken,
  GRB, still behind, already showed character select with no spinner: it finishes loading in the
  background, given time (~16 min here; not within W4's 80 s). Held in front, the foreground character
  step looked 10 times over ~41 s and the card's popup never showed, so nothing was clicked. Then one
  non-injected mouse move with no movement, at exactly our pointer, stopped the run (`real_input`).
  No world; the front was given back (notes §3.4).
- **Then (offline): the second reader on the keeper fix.** Four confirmed findings, all fixed:
  - the launch keeper was blind before any launch window was listed;
  - a choice of GRB was dropped when GRB's next window came up unlisted;
  - a window of theirs that was gone left GRB in front;
  - the selftest didn't test the run's wiring.
  One plausible finding: give-backs had no limit, and now back off to 2, 4, then 8 s apart. Four
  mutations of the old lines each fail the check (notes §3.4).
- **Then (offline): the spinner gate.** The character click now waits for character select to be loaded
  (`press_when: charsel_loaded`), not for the card's popup: no cyan spinner ring AND the operator model up,
  on 3 looks in a row. The waiting is looks only: nothing is sent, and in the background route there's no
  blip. Two busy looks are on record, the cyan ring (M3b, W, the blip checks) and no model at all (the 04:28
  record, which reads 0 cyan); every loaded frame reads 0 cyan and 51–64 % lit. GRB 45348 stays parked
  (notes §3.4).
- **Then (offline): the zero-move guard exception, built, not yet reviewed or live.** An unmarked,
  not-injected mouse move is ignored when it moves nothing (its point is the last the hook saw), lands
  exactly at our own last marked point, and comes within 5 s of our last marked mouse event. The 21st in
  a run trips. Everything else trips as before. Why 5 s: probe B's trip came ~3.5 s after our last move,
  and the guard counts three moves within 0.25 s before it trips (notes §3.4).
- **Then (offline): the second reader on the zero-move exception: "nothing serious".** Their suggestions
  are taken. The real cursor must also be at the point (`GetCursorPos`). Trip records carry how far each
  event moved the cursor, and a `MOVE_TRIP` carries all its moves, since probe B's record can't show that
  all three moved nothing. Every command reports `ignored_warps`. Between blips in background mode the
  exception is off. Seven mutations each fail the check (notes §3.4).
- **Then (live, ~13:51): the character-select retest.** The spinner gate passed at once and one click
  landed on the card, but character select stayed: the click highlighted the card and opened its popup
  (Select, Delete character), and nothing more. Inferred: a second click loads the character, which fits
  the done run's 2 attempts and 11:13. The popup is the card's selected state, not a ready signal. The
  classifier reads today's popup as plain charselect (notes §3.4).
- **Then (live, ~13:56): one more click.** No world. The popup from 13:51 had closed while GRB was behind
  (the frame before the front was taken shows none), so the click was a first click again and only
  reopened it. The card's selection resets when GRB loses the front. Still to test: two clicks within one
  stretch in front (notes §3.4).
- **Then (live, ~13:58): two clicks in one hold, and the world.** The popup was still open this time, so
  click 1 loaded the character, and the gate refused click 2 because the screen had already moved on to
  connecting. The probe gave the front back; a read-only look found GRB in the world within a minute,
  loaded with GRB behind. A click loads when the card's popup is open, and only opens it otherwise.
  Proposal: two clicks in one hold (one blip), and the gate counts a screen already on `until` as arrival
  (notes §3.4).
- **Then (offline): the two-click step.** classify costs ~0.8 s per full-size frame. So the spinner gate's
  3-look check inside a blip would have overrun the 3 s window (a bug caught before any live background
  run), and two gated clicks can't share one blip. Now:
  - the gate takes one look right after a fresh ready wait, and always in a blip;
  - a gate that finds connecting or loading counts it as arrival;
  - the pad path clicks twice in one hold;
  - the background path clicks once per blip and tries again after 6 s.

  Replays and the selftest cover today's two-click card (notes §3.4).
- **Then (offline): the fast in-blip gate, so two clicks fit one blip.** The hub's concern: the selection
  can reset behind, so one click per blip could loop forever. Inside a blip the gate now classifies at half
  scale, the reference screens' own scale (~40 ms against ~165 ms full, measured at 96–100 % CPU). It trusts
  that answer only for the step's own screens and goals, never `unknown`. Frames kept during the blip are
  written after it. The background path clicks twice in one blip, measured through the real gate code at
  ~2.3 s of the 3 s window (notes §3.4).
- **2026-12-05 (live, read-only): the modded install's first look.** Layer 2 moved to the modded install
  (the maintainer's decision). A watcher rode along, sending nothing. It got ten looks at the running GRB,
  a night scene in the world, and all read `world` at both scales. The maintainer didn't launch again
  within its 4 h, so the title, character select and `charsel_busy` on modded are still unseen.
  - **Verified:** the minimap detector passes, but with a thin arrow margin: 0.040 full and 0.035 half,
    against a 0.02 floor. Vanilla day reads 0.216 and 0.235.
  - **Verified:** the arrow pointed up-left (the operator's facing, not the camera's). Most of its blue is
    too dark for the test's `B > 140`; a relaxed test reads 0.13–0.14.
  - **Inferred:** night, a mod or a post-process darkens it.

  The colour test is not retuned on two frames. Next: modded world frames on the next window (notes §3.4).
- **2026-12-06 (live, read-only, then offline): the modded install's first launch, watched; the spinner
  gate's model cue fixed.** The re-armed watcher rode the maintainer's own launch (about 74 s from the title
  to the world), then took 20 world samples, sending nothing.
  - **Verified:** every screen reads the same at full and half scale (58 looks). The modded title,
    connecting, loading and character select match the vanilla references.
  - **Verified:** ReShade 6.6.2 is on the modded install. Its compile banner is on the first frames.
  - **Verified:** the modded operator (black mask, dark top) reads a lit share of only 0.25–0.31 at
    luma > 40. Under the old floor of 0.30, a loaded character select read busy.
  - **The fix:** "lit" is now luma > 12, with a floor of 0.10. Busy frames with no model read 0.0
    (box max luma 5); vanilla loaded reads 0.58–0.70, the modded 0.49.
  - **Verified:** all 23 modded world frames read `world` at both scales. The arrow is 0.042–0.325 (0.035
    on 12-05), low only when turned. Off-world, the minimap is never seen.
  - **Inferred:** ReShade darkens the arrow. It is not retuned.

  Selftest 50 + 1 skip; replays 18/18 (plus the two modded frames) and 7/7 (notes §3.4).

---

## Entry — 2026-12-04 (sixth) — Headless container repacks, a wrapper for pre-repacked steps, and T1 built headlessly (S1 reproduced byte for byte first)

**Question.** The harness wants pre-repacked forges for its staged tests, so unattended runs only
copy files in. Can layer 4 build them headlessly?
- Lane 4 edits a record inside the DB container, so it needs ATK's container unpack and repack,
  not only the forge-level ones.
- Lane 2A's T1 has S1's shape. Is a headless build trustworthy enough to stand in for the GUI's?

**Method (SylDesk; copies and staging folders only; GRB running and never touched).**
- **Two new commands** in [`tools/atk_repack.py`](../tools/atk_repack.py), `unpack-data` and
  `repack-data`, on ATK 1.3.1's own `DataFile` (`Deserialize`, and `Serialize` with the original's
  metadata). They are checked by record with `db_patch.py`.
- **The decompile** of `DataFile`, `SignatureBlock`, `MetaData`, `HashedData` and `DataStorage`,
  plus an IL scan for callers.
- **A per-step wrapper,** [`tools/stage_repack.py`](../tools/stage_repack.py), with specs in
  `tools/harness/`. A subagent wrote it to a brief; it was reviewed here.
- **A real container round trip** on a scratch copy of lane 4's vanilla DB container
  (`D0C9A3A7…`, 61,462 records).
- **The S1 proof:** a dry run of S1 through the wrapper into scratch, against the GUI's
  `S1_repacked`.

### VERIFIED
- **S1 headless = S1_repacked, byte for byte, through the wrapper.** Inputs: the GUI's timestamps
  (1796315183 and 1796315188, read from S1_repacked's index), its unpack path
  (`…\Ghost Recon Breakpoint\Extracted\<forge>`) and its tie order (`ties_like`, because S1's
  `1_-_` files tie with vanilla's own `1_-_` entry). Results: `69B41D46…5BA5` and
  `EBAFF45E…7AB4`, both identical. With those three inputs given, a headless forge repack is
  exactly the GUI's.
- **T1 built headlessly** into `D:\GRB_Backups\2026-11-30_lane2a\T1_repacked\`. Its four inputs
  matched `T1_maxdist\SHA256SUMS.txt`. The checks:
  - both forges IN SYNC, 2,411 and 117 entries;
  - against an untouched pinned baseline, exactly the two cloth IDs and 145 differ;
  - `prefetch_inspect`: both kilt records `[040000]` in both forges;
  - against `S1_repacked`, only `Cloth_FTP_Kilt`'s content differs (T1 changes only the female
    kilt), with the same tie order and the same UMACHash.

  | file | size | SHA-256 |
  | --- | ---: | --- |
  | `DataPC_patch_01.forge` | 831,913,984 | `BBF604C45B1B66488514A5092C4049EDCB619E06883A368B5259D2D389130551` |
  | `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge` | 44,105,728 | `93466483C537E9737B13A463E52D79D2404F338257DD1847957F5FF119D2C877` |

  Pinned at 1796342400 (2026-12-04T00:00:00Z), with the GUI's unpack path and S1_repacked's tie
  order. `T1_repacked\` also holds the unpack-folder files a put-in copies, under
  `DataPC_patch_01\` and `Bootstrap_Split_patch_01\`, plus `stage.json` and `SHA256SUMS.txt`.
- **A container repack is never byte-identical, the GUI's included.** `DataFile.Serialize` always
  adds a `SignatureBlock`: ATK's name and version, `Date` = `DateTime.Now.Ticks` at write time,
  and `Settings.UserName` with its CRC64. It keeps older signatures only from other named users.
  - On the real container, two untouched repacks differ in 17 bytes, all inside the metadata
    block; the 13.6 MB files block is identical.
  - `DataFile.GetFileSignature`, the "Repacked using … on <date>" text quoted in that morning's
    feasibility note, has **no caller**.
  - The GUI's `UserName` is empty on SylDesk, so no name is stamped.
- **Headless ATK diverges from the GUI in two more ways, both fixed in the tool:**
  - `DataStorage.IgnoredExtensions` stays at its hard-coded list, because only `MainWindow` applies
    the setting. A headless container repack would have packed `.dds`, `.obj`, `.glb` and `.xml`
    files. The tool now applies the GUI's list through ATK's own `CheckIgnoredExtensions`.
  - `HashedData.CheckStrings()` loads on a `Task.Run`, so the first headless unpack threw a
    NullReferenceException. The tool waits for the name lists, about 820,000 hashes and
    1,053,000 file names, and treats a short count as a failure.
- **ATK's container unpack loses 317 of the vanilla DB's 61,462 record names,** and a repack
  writes the loss in:
  - 308 records with an empty name get one made up from the game file list, such as
    `98C814C505D00000`;
  - 9 names with a dot lose everything after it: `DBAmmoTypeUIConfig_.45` becomes
    `DBAmmoTypeUIConfig_`, and `5.11_ Flag Bearer Cap` becomes `5`.

  Measured: an untouched unpack and repack gives `changed 317`, every one a name, 0 payload bytes.
  The GUI calls the same `Deserialize`. So lane 4's runbook, which expects `--sync` IN SYNC at
  step 3 and `changed 1` at step 5, would stop at step 3 in the GUI. The 2026-11-30 "ATK-style
  unpack" was a Python imitation that kept the full names. `unpack-data --keep-names` renames those
  files back to the container's names (or `unnamed`), so a repack keeps them.
- **R2's PrefetchInfo is staged** at `D:\GRB_Backups\2026-11-29_poncho-rig\R2_mesh\` (`E893FBFD…C5E1`,
  1,436 records). It keeps the hub's vanilla backup's 1,435 records byte for byte, plus
  `1881031560047`'s record copied from `DataPC_Resources.forge` (read index-only, read-shared):
  125 B, 11 texture items, equal to the base's.
- **Each first read of a freshly written file costs about 30 ms on SylDesk;** a second read in the
  same process costs about 1 ms. A pass over a fresh 61,462-file folder therefore takes 10 to 30
  minutes. The commands keep those passes few.
- **Selftests:** `atk_repack.py` 30 of 30; `stage_repack.py` 46 of 46.

### INFERRED
- The game doesn't read DB record names. Every ATK-repacked DB mod carries the 317 renames, and
  those load (SylG5's modded container among them). That is also why `db_patch --sync` was IN SYNC
  on SylG5 on 2026-09-23.
- A GUI container repack's record blocks equal a headless one's. Same code, same settings (True
  and 1 since decision 4), and a sequential `GetFiles` listing. One GUI repack would confirm it.

### VERIFIED, later the same day: lane 2B and lane 4 built
- **Lane 2B, from the hub's vanilla backup `8C295AFD…`:**
  - `H_hill_repacked\` `2FA5794A…33A0` and `R1_rig_repacked\` `882DBE84…1C30`;
  - each forge IN SYNC at 1,438 entries;
  - against the baseline, exactly its one new ID differs (`0x1C621E19A48`, `0x1C25626E24C`).
- **Lane 4,** `omniscience_repacked\`: forge `FB88AABC…C9658` and container `07797A2E…E8F3`.
  - `--keep-names` restored 317 of 317 names, and the unpack is IN SYNC with the vanilla
    container.
  - The repacked container: changed 1, `SC_TGT_Rifleman_Marks1`, 5 bytes at @75..@79. 61,461
    identical, added 0, removed 0.
  - The forge: IN SYNC; against the baseline only the container's ID differs; the new container
    is the one inside.
  - 1,468 s, peak 1,025 MB commit.

### Not done
- R2 still waits on the mesh `.data` from ATK's GUI import.
- Lane 4's runbook still describes the GUI route, which stops at step 3 on the 317 lost names.
  That is the hub's to fix.

### Files
`tools/atk_repack.py` (`unpack-data`, `repack-data`, `--keep-names`, the headless fixes),
`tools/stage_repack.py` (new), `tools/harness/lane2a.stage.json`, `lane2b.stage.json` and
`lane4.stage.json` (new), and
[`meta/notes-harness-repack.md`](notes-harness-repack.md) (the Containers and Pre-repacked steps
sections). Outside the repo: `T1_repacked\` and `R2_mesh\PrefetchingFileInfos.PrefetchInfo`.

---

## Entry — 2026-12-04 (seventh) — The background route's specs, and layer 2 pinned at `d865acf`

**Trigger:** the hub, after layer 2 built the background route and its second reader called it safe;
the never-stick window round passed 56/56 live. Built offline on `test-harness` from main `8614bf1`;
nothing launched.

### What was built
- **`s1a-bg.run.json` and `vanilla-bg.run.json`:** the no-drive background route from layer 2's
  notes §3.4.
  - Steps: `await-game --background`; the path `launch-to-world-bg.json --input pad --background
    --deadline-s 1200` (bound 1,260 s); `prepare --observe-only`; layer 3's probe alone, 60 s;
    quit by `WM_CLOSE`; the take-out (none in `vanilla-bg`).
  - Verdict: the probe's whole-run median, with no segments and no camera cross-check.
  - No cues: every input is a focus blip, at a gap in the maintainer's input.
- **The pad pair re-pinned at `d865acf`.** The character click now waits for the card's popup.
- **The orchestrator:**
  - the report counts the path's aborted blips and not-ready looks (layer 2's per-step tallies);
  - `plan` notes a background path and a probe that runs alone;
  - a `bg-route` selftest scenario, and checks on the shipped background pair.

### VERIFIED (offline)
- **The hashes**, from `git show d865acf:<file>` (SHA-256, CRLF read as LF), match the hub's list:
  - `grb_drive.py` `8A357594…02B6B6`;
  - `launch-to-world-pad.json` `FB4C0683…EFCE1E3`;
  - the new `launch-to-world-bg.json` `C137140E…CB3E6A8`;
  - `grb_drive_pad.py`, `grb-launch-screens.json` and `connect-screens.json` unchanged. The
    background path reads `grb-launch-screens.json`.
- **Layer 2's interface at `d865acf`:**
  - `await-game --background` still prints its "… for GRB's main window" line;
  - `run --background` refuses `kilt-motion` itself;
  - `prepare --observe-only` needs no `--input pad`;
  - each path step's JSON carries `not_ready`, `blip_aborted` and `trips`;
  - `minimap()` is unchanged.
- **The paths' budgets,** by `grb_drive`'s own formula:
  - background: 1,071 s of steps plus 747 s of room for gaps, so 1,818 s, and a default deadline
    of 1,878 s. Hence the explicit `--deadline-s 1200` under the 1,260 s bound.
  - the pad path: 1,131 s. Its `--deadline-s 600` under 660 still holds.
- **The orchestrator needed no new flow:** a probe-only world and a whole-run verdict were already
  supported, with every exit path as on the unattended route. Its selftest has 458 checks.
- **`plan`,** on a scratch copy of the tools with layer 2's `d865acf` files and main's own
  `grb_memprobe.py`: no problems for `s1a-bg`, `vanilla-bg`, `s1a-pad`, `vanilla-pad` and `s1a`. Every
  tool pin matches, and Steam Input reads off.
  - Main's `grb_memprobe.py` is newer than `d865acf`'s. Layer 2 never touched it, so the merge keeps
    main's.

### Not yet run live
- The blips (W3, W4, W6), and so the background route itself.
- The spawn stance's background number is window W5's 0.944. `vanilla-bg` is the route's own
  calibration.

---

## Entry — 2026-12-04 (eighth) — Lane 2B and lane 4 written for the harness, and the put-in they lack

**Trigger:** the hub passed on the maintainer's "start 1": run specs so the other staged keyboard
tests can ride the unattended harness, the pad route for now. Built offline on `test-harness` from
main `8614bf1` during layer 2's live window (W3, W4, W6); nothing launched, no install file read
beyond the staging folders on `D:`.

### What was built
- **Lane 2B's hooks:** `lane2b-hill`, `lane2b-r1` and `lane2b-r2`.
  - All three share one take-out: the poncho rig's *Take out, after every test* block (lane 2, STEP 2,
    block 4), with the `$G`/`$F`/`$XR`/`$ST` lines of the *Put in, take out* block as its prelude.
    It is pinned at `04BDFEAB…1624`.
  - Start: the vanilla Resources patch `8C295AFD…`, IN SYNC, the `live_backup` copy the take-out
    restores, and the step's staged files against `SHA256SUMS.txt`.
  - Launch: the step's file in the unpack folder, and IN SYNC. R2's mesh file is not made yet.
  - End: `8C295AFD…` and IN SYNC. An extra file left in the folder reads NOT IN SYNC: `forge_inspect`
    counts packable left-overs.
- **Lane 4's hooks gained start checks:** runbook step 1, plus the backup and the vanilla DB `.data`
  its take-out copies back. Without them, `check start` exits 1 ("no 'start' checks") and every run
  would have stopped at pre-flight.
- **The run specs:** `lane2b-hill-pad`, `lane2b-r1-pad`, `lane2b-r2-pad` and `lane4-pad`.
  - Each uses S1a-pad's route, end step and layer-2 pins (`d865acf`), and none has a verdict block.
  - 2B runs `prepare`, then `kilt-motion` for its frames, with no probe.
  - Lane 4 runs nothing in the world.
- **The orchestrator:**
  - `plan`'s drive line says when the drive starts when there is no probe;
  - `plan` notes a spec with nothing in the world;
  - three fake-tool scenarios: frames only, frames with a drive that stops, and world only;
  - static checks on the four specs and the hooks files.

### VERIFIED (offline)
- **Lane 4's take-out pin** `4985E209…8C7F` still matches `next-session.md`.
- **Lane 2B's extracted take-out** matches the runbook line for line. The prelude keeps the four
  assignments and drops the rename, `New-Item` and `Copy-Item` lines.
- **Lane 4 and lane 2A's S1 refuse each other.** Both start only from `DataPC_patch_01`'s vanilla
  `754F960E…`, and both put-ins change it. The selftest asserts it on the shipped files: one start
  hash, the same in both, absent from S1's launch hashes, and the end hash of both. Lane 2B's
  Resources patch is in neither.
- **A run with no verdict block** that reaches the world reads "loaded, needs eyes". A drive that
  stops is a failed step (exit 1), the verdict is unchanged, and the take-out still runs. These were
  checked on fakes.
- **The selftest has 488 checks,** all passing.
- **`plan`,** on a scratch copy with layer 2's `d865acf` files:
  - every tool pin matches;
  - the one problem for each of the four new specs is the missing `hooks.putin`;
  - `s1a-pad`, `s1a-bg`, `vanilla-pad` and `vanilla-bg` still have no problems.

### The put-in (open, then decided)
- **Neither runbook has a put-in a hook can run.** `test-harness.md` §3.5's rule is that the put-in is
  a hook only when it is file copies.
  - Lane 4 puts in by three ATK GUI steps: unpack the DB container, repack it, repack the forge.
  - Lane 2B needs a fresh ATK unpack once, then an ATK repack per step. R2 also needs the mesh file
    made in the GUI, and the prefetch call is still open.
- **Nothing pre-repacked is staged.** When this was written, neither backup existed either. Later
  the same day the hub reported lane 2B's `live_backup\DataPC_Resources_patch_01.forge`. Re-hashed
  here, it is `8C295AFD…` (176,390,144 B), at the path the take-out and the checks already use.
  Lane 4's `backup\` doesn't exist yet.
- **Layer 4 as it stood didn't close the gap.** It repacks forges into staging only, and its `compare`
  needs an expected forge.
- **Decided by the hub, 2026-12-04: lane 2A's S1 pattern.**
  - Each step is repacked once, without a launch, and saved as `<step>_repacked\` (the forge plus the
    unpack-folder files, with their hashes).
  - A README "copy in" block puts them in, and the hooks pin it.
  - Layer 4, with the maintainer's yes, is building headless `unpack-data` / `repack-data` and a
    per-step wrapper. These produce lane 4's and 2B's Hill and R1 folders into `D:\GRB_Backups`.
  - R2's mesh stays an import in ATK's GUI.
  - The README blocks follow once the folders exist.

### INFERRED, not checked
- `kilt-motion`'s third-person distance shows LOD0, so R2's frames show the placeholder.
- A lane 4 crash would come at the load, since the DB is read before the world. One that comes only
  when riflemen spawn near the operator would be missed, because the run quits at once.

### Not run
- Any of the four.

---

## Entry — 2026-12-04 (ninth) — T1 written for the harness, from layer 4's first headless repack

**Trigger:** the hub, once layer 4 had built `T1_repacked\` headlessly (`5a2f721` on
`claude/harness-repack-74d200`). Built offline on `test-harness`, which merged main `748f578`
first: layer 3's hem ranking and T1's pre-registered outcomes. GRB was running in the world by the
maintainer's choice. Nothing here touched it, and nothing was launched.

### What was built
- **`T1_repacked\README.md`**, in `D:\GRB_Backups\2026-11-30_lane2a\`: the "copy in" block, in S1's
  shape.
  - It copies both forges into the install.
  - It copies each folder's two cloth files and 145 table into its unpack folder.
  - It then shows both forge hashes and the two IN SYNC counts (2,411 and 117).
- **`lane2a-t1.hooks.json`:** `lane2a-s1` with the put-in pointed at that block, pinned
  `2757C387…F94A`. The launch checks are T1's forges (`BBF604C4…0551`, `93466483…C877`) and IN SYNC.
  The take-out, the start and end checks, and the prelude are S1's.
- **`t1-pad.run.json`:** S1a-pad with T1's hooks and layer 3's probe for window C.
  - The probe: `--mem-mb 1024 kilt --seconds 60 --hz 10 --cloth T1F --slots --asset-cloth T1F
    --asset-cloth S1F`, with `ready_timeout` 75 and a bound of 240 s.
  - The route, drive, rules and segments are unchanged.
- **The orchestrator's selftest:**
  - `t1-pad` checked against S1a-pad;
  - `lane2a-t1` checked against `lane2a-s1`;
  - lane 4's mutual-refusal check covers T1 as well as S1.

### VERIFIED (offline)
- **`T1_repacked\`:**
  - all nine files hash as its `SHA256SUMS.txt` says, the forges included;
  - the cloth files carry `T1_maxdist\`'s digests;
  - both 145 tables are byte-identical to `prefetch\`'s.
- **The extracted put-in** is the README block exactly, with the lane's *Variables* lines as its
  prelude.
- **Lane 2A's take-out** (`940B654B…5522`) still matches. It removes T1's files too: T1 uses the
  same two cloth names as S1.
- **The selftest has 493 checks,** all passing.
- **`plan`:**
  - On a scratch copy with layer 2 at `d865acf` and main's `grb_memprobe.py`, it reports no problems.
    That `grb_memprobe.py` takes `--mem-mb`, `--cloth`, `--slots` and `--asset-cloth` on `kilt`.
  - In place, layer 2 is main's `87629c9`, and two pins mismatch, as they do for `s1a-pad` on this
    branch.

### OPEN
- **The verdict line can't see whether T1 loaded.** The `asset` block is per reference: a list of
  copies with `identical` and `framed`. No dotted path gives one value to gate on.
  - The spec's verdict note says a reading counts only with a framed, identical T1 copy for LOD0 and
    LOD1; else it's O5, `not-loaded`.
  - A real gate needs a summary field from layer 3. That's proposed to the hub, not built.
- **T1 needs layer 2 at `d865acf` merged** before a run from main.
- **`t1-bg`** waits for the background route.

### Not run
- T1.

---

## Entry — 2026-12-04 (tenth) — Lane 2B (Hill, R1) and lane 4 get put-ins from layer 4's headless repacks

**Trigger:** the hub, once layer 4 had built `H_hill_repacked\`, `R1_rig_repacked\` and
`omniscience_repacked\` (`4bc5104`). Built offline on `test-harness`, nothing launched. GRB was
running in the world by the maintainer's choice, and nothing here touched it.

### What was built
- **Three "copy in" READMEs on `D:`,** in S1's shape.
  - **Hill and R1:** the forge into the install, and the staged step file into `$XR`, as the
    runbook's own put-in does.
  - **Lane 4:** the forge, and the repacked DB container beside it in `$X`.
  - Each block shows its hashes and IN SYNC, and gives the variables from `next-session.md`.
- **The hooks:**
  - `lane2b-hill` and `lane2b-r1` gained their put-ins and the repacked forge's hash at launch.
  - `lane4` gained its put-in, and the forge's and container's hashes at launch.
  - The three put-ins are pinned at `B45EDB4A…B167`, `6D0FD7E4…CD2C` and `054DEE09…25BA`.
- **A step-0 check on all three 2B files:** check start refuses until the pre-update Resources unpack
  folder has been moved aside as `…stale-pre-2026-10-08`.
- **The selftest** checks each put-in's shape, prelude and launch pin, and the step-0 check. It now
  has 499 checks.

### VERIFIED (offline)
- **Every file in the three folders** hashes as its `SHA256SUMS.txt` says:
  - Hill: 176,455,680 B, `2FA5794A…33A0`;
  - R1: 176,455,680 B, `882DBE84…1C30`;
  - lane 4: the forge, 831,291,392 B, `FB88AABC…9658`, and the container, 13,908,173 B,
    `07797A2E…E8F3`.
- **Each extracted put-in** is its README block, with the right prelude.
- **The step-0 check exits 1 today:** no stale folder exists, so `$XR` is still the pre-update one.
- **`powershell -File` exits 0** when a `Remove-Item` of a missing path is its last line. So lane 4's
  take-out passes on this route, where `$DB` never exists. Tested in scratch.
- **`plan`** on a scratch copy with layer 2 at `d865acf`:
  - no problems for `lane2b-hill-pad`, `lane2b-r1-pad`, `lane4-pad`, `t1-pad` and `s1a-pad`;
  - `lane2b-r2-pad`'s only problem is its missing put-in.

### Before a run (not ours to do)
- **2B, runbook step 0:** move the pre-update `$XR` aside and re-extract the live forge. That is an
  install write, so it falls to the hub and the maintainer.
- **Lane 4:** `backup\DataPC_patch_01.forge` must exist at `754F960E…`. The take-out copies it back,
  and check start refuses until it does.
- **Layer 2 at `d865acf` merged,** for a run from main.
- **R2:** the mesh `.data` from ATK's GUI.

### INFERRED, not checked
- After step 0, a GUI unpack of the live forge plus the step file reads IN SYNC against layer 4's
  forge (1,438). Layer 4 checked it against its own unpack, at 1,437 plus 1. The launch check settles
  it at run time.

---

## Entry — 2026-12-05 — Mods back on SylDesk: the 2026-10-08 update was small, no mod collided with it, and 184 mods are rebased onto it

**Trigger:** the hub asked for the maintainer's mods to work again on SylDesk without losing the
harness's vanilla baseline. The maintainer chose: swappable profiles, the mods rebased onto the update
(not rolled back to July), all 184 enabled mods. Diagnosis was read-only (2026-12-04). The builds ran
on copies on `D:` and `C:` only. The install was written twice, both under the maintainer's grant,
relayed to the hub: one folder deleted after a verified archive copy, then one profile switch. Tools:
[`../tools/mods_rebase.py`](../tools/mods_rebase.py) and [`../tools/grb_profile.py`](../tools/grb_profile.py)
([README](../tools/README.md#-after-a-game-update-mods_rebasepy-and-grb_profilepy)).

### VERIFIED — what "broken" was
- **The update overwrote the mods, it did not break them.** All four live patch forges hashed to
  post-update vanilla: `DataPC_patch_01` `754F960E…8D75`, the Bootstrap patch `FDC8EF01…84CC`,
  `DataPC_Resources_patch_01` `8C295AFD…13BF` (176,390,144 B), and `DataPC_extra_patch_01`
  `BFA1B111…ED44` (2,621,440 B). `GRB.exe` kept ChangeList 7793716 (known since 2026-12-03).
- **The update is small.** Payload diff of ATK's `Backups\` copies (pre-update vanilla, 2025-09-30 /
  2025-10-20) against the live forges, entry by entry:
  - `DataPC_patch_01`: 9 entries changed, 25 added, 2 removed, plus the two sidecars. Inside it:
    `DBContainerEntry_0X104634F921` changed 41 records and added 10, all **25th Anniversary**
    content (Galvion and ScottMitchell masks, HSGI vest, Clifden glasses, Brown M4A1/FRF2, Victrix
    Wolves, JetFlag, Taipan). `TEAMMATE_Template` changed one record (`TP_VestMedium_HSGI_Quartz`).
  - Resources: 22 changed, 31 added. Extra: one `TextureMapSpec` added. Bootstrap: the
    `TGT_WorldMap` root record (9 bytes, same size) and one Material.
- **No mod touched anything the update changed.**
  - Record level, against the July modded forge: DB container, mods 720 changed / 1 added /
    6 removed, overlap 0. `TEAMMATE_Template`, mods 226 changed / 1,510 added, overlap 0.
  - Forge level: the Mod Manager's unpack folders show 0 collisions in Resources (all 1,406
    pre-update entries byte-intact, 1,634 mod names) and 0 in extra.
  - The six records the mods removed are `TurnOnSpot` motion records (`DBMicroInputModel_*`,
    `MM_TurnOnSpot_*`). The one added is `DBAIRadioCallConfig_CallOutcastPrisoner`.
- **Where the mod state lived on SylDesk:**
  - GRB Mod Manager **1.0.6** at `E:\Anvil Toolkit\_grbmm\`, with userData under
    `C:\Users\<user>\AppData\Roaming\grb-mod-manager\` (188 manifests, the last 2026-01-15). Its
    `gamePath` is `<install>\Extracted`. It never repacks.
  - Its library `Extracted\GRBMods\` (5,175 files, 41.9 GB) is missing the sources of 34 mods;
    their files survive only applied. **Corrected in the next entry:** the 34 manifests point at
    `F:`, but every one of their source files is in this library on `H:`, at the same path.
  - Whole modded forges existed only for `patch_01` (`3BA923E3…`, 1,453,326,336 B) and the
    Bootstrap (`A6BC6CDD…`), in `D:\GRB_KnownGood_ForgeBackup_2026-07-02\`. For Resources and
    extra only the unpack folders survived.
  - **MK18Mjolnir also wrote the BASE `DataPC_extra.forge`** (3 files, 2025-12-20). The update
    never touched base forges, so that part stayed live throughout.
- **The July Bootstrap held one hand-added edit,** `RoadEvents_MainIsland_RegionLayout`
  39,971 → 116,205 B, from no manifest. It was left out; the maintainer chose the 184 mods.

### VERIFIED — the TEAMMATE re-key, explained
ATK keys a container's forge entry by its **first record's** ClassID (`CreateForgeEntry` →
`ReadClassID`; docs/03), and orders records by the number before `_-_`. Vanilla
`TEAMMATE_Template` starts with its own EntityBuilder `0x165C84D83A1`. In the July forge, record 0
is `OUT_RIFLEMAN` `0x19D30A1CAEC`, which *Guerilla Outcasts* / *Less stupid looking outcasts* add,
and the EntityBuilder is record 1. That is the key the 2026-10-07 (second) entry found on SylG5
(*inferred*: same cause there). This answers that entry's open question. A rebuild that keeps
vanilla's record order keeps the vanilla key, and ours does.

### VERIFIED — the build (offline; ATK 1.3.1's engine, headless)
| forge | how | entries | SHA-256 | bytes |
| --- | --- | ---: | --- | ---: |
| `DataPC_patch_01` | post-update unpack + 75 mod entries from the July forge + both containers rebuilt by record (`mods_rebase.py container`, ATK's own `DataFile.Serialize`) | 2,484 | `D4AB3374…1CB9` | 1,402,404,864 |
| `DataPC_Resources_patch_01` | `mods_rebase.py forge` on the Mod Manager's unpack folder | 3,004 | `33D5376A…EC73` | 38,259,720,192 |
| `DataPC_extra_patch_01` | the same | 307 | `D3AF1C0E…0BAE4D` | 36,864,000 |
| Bootstrap | post-update vanilla | 115 | `FDC8EF01…84CC` | 42,663,936 |

- **Every forge checked two ways.** By name (`atk_repack` IN SYNC, for patch_01 and extra), and by
  ID (`mods_rebase.py verify`: every build file is the forge entry of its ID, byte for byte, for
  all three).
- **The containers read back.** Against post-update vanilla, `db_patch --compare` shows exactly the
  mods' changes: DB 720/+1/−6, `TEAMMATE` 226/+1,510. Against July it shows exactly the update's:
  DB 41/+10, `TEAMMATE` 1.
- **The rebuilt containers are compressed.** ATK's `EnableCompression` is on headless, so the DB
  container is 13.9 MB, not July's 57.7 MB, and `TEAMMATE_Template` 1.3 MB, not 8.4 MB. That is
  why the new `patch_01` is 50 MB smaller than July's.
- **What ATK did silently in July.** In the Resources folder, 78 files lost to an earlier file
  with the same ID. 36 IDs were *ties*: two or three files with the same number, so ATK's order is
  undefined. 4 of those ties are byte-identical. **32 are real mod-vs-mod conflicts**, mostly the
  three Gazza MP5 mods (MP5A2, MP5K, MP5SD) sharing part IDs, plus G28 scopes, MK17 vs PorqChop
  suppressors, MP7 vs MPX silencers, P320 vs VEKR, and a DDM4A1 pair. The first file by name was
  taken. July's actual pick is unknowable: the July `patch_01` folder had no differing-byte tie to
  learn ATK's order from. ATK's own ID read agreed with ours on all 142 contested files.
- **82 Resources mod files are named without `_-_`** (`1_FTP_TacHuman_Top.data`,
  `1_-Crye_Backpannel3DMA.data`). ATK packs them with an empty entry name, as it did in July.
  `atk_repack`'s name-based byte check calls that NOT IN SYNC and deletes the forge, so it ran with
  `--no-verify` and the by-ID check above took its place.
- **A false alarm, recorded so nobody chases it:** vanilla `extra_patch_01` holds two entries
  named `UI_SPW_VHC_GT_Jetflag_Police_Quartz_MapDesc` (`0x1E2A89C7BD7`, `0x1EF7293CDA1`). A
  name→ID lookup collapses them.

### VERIFIED — the install writes, and the result in game
1. **The July Resources unpack folder was archived, then removed from `H:`.** Robocopy took it to
   `D:\GRB_Profiles\archive\Extracted-2026-01-15\` (3,270 files, 0 failed). The archive compared
   IDENTICAL: 3,270 files, 39,803,045,992 B on each side, by path, size and SHA-256. The `H:`
   original was rechecked (same count and bytes) and deleted. `H:` went from 11.2 to 48.2 GB free.
2. **`grb_profile.py switch modded`.** `--dry-run` named exactly three forges. The run took
   05:44:32–05:53:59. Each copy was hash-checked before its rename, and `status` reads `modded`
   on all four. No `.profile-partial` was left.
3. **In game: the maintainer reports "everythings fixed".** The mods show, and the game runs.
   *(Their words; which items they checked isn't recorded.)*
4. **Then the maintainer decided: "we're not testing on vanilla anymore".** The install stays on
   the modded profile. Vanilla stays stored in `D:\GRB_Profiles\vanilla\` (verified).

### VERIFIED — the profile tool's safety
A read-only second reader found one data-loss path in the first draft: `switch` trusted a hash
*listed* in `SHA256SUMS.txt` rather than bytes actually *stored*. It also found a race between
concurrent switches, a dangling-link partial, the game starting mid-switch, stale partials after a
crash, and `save --forges` able to wedge every later command. A second review, the hub's, of
commit `b9e2824` found no overwrite of unstored bytes. It did find four gaps:
- a copy that failed halfway left its partial behind;
- `AnvilToolkit.exe` wasn't checked, and the process check sat inside the stat-to-rename window;
- there was no `fsync` before the rename;
- `mods_rebase --plan` could open any path for writing.

All were fixed, along with five of its nits. They're exercised on a fake install with faults
injected (a copy dying halfway, ATK appearing before the rename, `tasklist` failing): 37 of 37
cases pass.

### INFERRED
- The 25th Anniversary items now sit alongside the mods. They're in the forges, but nobody looked
  for them in game.
- Two of the three Gazza MP5 guns probably show some parts from a sibling mod, as they would have
  in July.

### Open
- Restaging lanes 2A, 2B and 4 against the modded forges (the hub's call). Their staged folders and
  pinned hashes are vanilla-based.
- Whether to keep the July RoadEvents edit (record-level, no overlap with the update; one
  `mods_rebase.py container` run on `TGT_WorldMap` would carry it).
- The GRB Mod Manager 1.0.6 still points at `<install>\Extracted\`. Its `DataPC_patch_01.forge\`
  folder there is now the harness's, and its Resources folder is archived. Don't use its
  install/uninstall on SylDesk before repointing it. **Answered the same day:** it now points at
  a workspace on `D:` (next entry).

### Where things are (SylDesk)
- `D:\GRB_Profiles\` holds `vanilla\`, `modded\` (both with `SHA256SUMS.txt` and `verified.json`),
  `archive\`, `build\` (plans, logs, the patch_01 and extra build folders) and `switch-log.txt`.
- The Resources build folder is `C:\Users\<user>\GRB_Build\resources\`: 3,004 files, 36 GB,
  verified by ID against the live modded forge. *(Deleted later that day at the maintainer's
  request; the workspace's Resources folder, next entry, is the same 3,004 files.)*

---

## Entry — 2026-12-05 (second) — A modding workspace on `D:`, and GRB Mod Manager 1.0.6 repointed at it

**Trigger:** after the switch, the manager still pointed at `<install>\Extracted\`. Its
`DataPC_patch_01.forge\` folder there belongs to the harness now, and its Resources folder was
archived. Installing a mod there would write into the harness's folder, and packing from there
would lose the mods. The maintainer chose a separate workspace with the manager repointed at it.
Nothing was written to the install, GRB was not launched, and ATK's GUI was not used. The writes
went to `D:\GRB_Profiles\workspace\` (new) and to the manager's userData, which was backed up
first. Its loop is in [`../tools/README.md`](../tools/README.md#-after-a-game-update-mods_rebasepy-and-grb_profilepy)
and in the workspace's own `README.txt`.

### VERIFIED — what 1.0.6 stores, and why a repoint touches three places
Read from 1.0.6's `app.asar` (`main.js`) and its userData on SylDesk:
- **`gamePath` is stored twice.** It is in `settings.json`, and every manifest carries its own
  copy. Of the 188 manifests, 154 say `h:/…/extracted` and 34 say `f:/…/extracted`. The 34 were
  installed while the manager's `gamePath` was on `F:`.
- **Each manifest also names its sources.** `sourcePath` is the mod's folder in the library
  (`…\extracted\GRBMods\<mod>`), and each `fileMap` value is the source file for one target. For
  the 34, all of these said `f:\…`, which doesn't exist on SylDesk. That is why the previous entry
  called their sources missing. They aren't: every one of the 1,741 `f:` source paths exists on
  `H:` at the same path, so the library moved from `F:` to `H:` with the install.
- **`backup_state.json` holds full paths.**
  - `ownershipStack` and `originalBackups` are keyed by lowercase full paths with forward slashes
    (3,854 keys in `ownershipStack`).
  - The values of `originalBackups` are backslash paths to
    `dirname(gamePath)\_GRBbackups\originals\<rel>`. There are 215 of them: 153 recorded under
    `h:` and 62 under `f:`. All 215 files are on `H:`.
- **New mods are cached in `<gamePath>\GRBMods\<mod>`.**
- **The target table hard-codes unpack positions:**
  - `Extracted/23_-_TEAMMATE_Template.data`
  - `Extracted/1_-_DBContainerEntry_0X104634F921.data`
  - `Extracted/0_-_Game Bootstrap Settings.data`
  - `2_-_TGT_WorldMap.data`, for the base Bootstrap forge.

  `checkForgeExtraction` wants the destination folder to exist; Resources is exempt. A
  post-update unpack numbers TEAMMATE **45**, so the workspace's container and its record folder
  are named `23_-_` again ([docs/07](../docs/07-modding-workflow.md)).
- **Uninstalling restores each file in turn.** It takes the next owner's cached copy, else the
  original, else deletes the file.

### VERIFIED — the workspace (`D:\GRB_Profiles\workspace\`)
| folder | built from | check |
| --- | --- | --- |
| `Extracted\DataPC_patch_01.forge\` | the profile's build (post-update unpack + 75 mod entries); the two containers' record folders from the July folder, with the update's record changes applied as files (DB: 41 changed, 10 added as `61452_-_…`–`61461_-_…`; `TEAMMATE`: `1000_-_TP_VestMedium_HSGI_Quartz.BuildTable`) | `mods_rebase.py verify`: = the live forge by ID, 2,484 entries; both record folders select exactly the live containers (DB 61,457 records) |
| `Extracted\DataPC_Resources_patch_01.forge\` | `mods_rebase.py forge` on the archived July folder | = the live forge by ID, 3,004 entries; 82 names differ (the files without `_-_`) |
| `Extracted\DataPC_extra_patch_01.forge\` | the same | = the live forge by ID, 307 entries |
| `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` | unpack | 115 entries, IN SYNC |
| the four forges, at the top | copies of the modded profile | SHA-256 = the profile's `SHA256SUMS.txt` |

### VERIFIED — the repoint
1. **A script backed up the manager's state.** `settings.json`, `backup_state.json` and the 188
   manifests went to `workspace\_grbmm-userdata-before-repoint\`.
2. **It copied the 215 originals.** They went to `workspace\_GRBbackups\originals\`, and the count
   was checked.
3. **It rewrote the paths.** Both drive variants went to the workspace, in UTF-8 without a BOM.
   Node's `JSON.parse` rejects a BOM, which is why the encoding matters. *(The BOM claim is
   general Node behaviour; the manager's use of `JSON.parse` is read from `main.js`.)* Every
   pattern was counted first: they were the only drive paths in the files.
4. **A PowerShell bug left `settings.json`'s own `gamePath` unchanged.** In
   `@('a' + $x + 'b', 'c' + $y)` the comma binds tighter than `+`, so the pair became one string
   that matched nothing. The validator caught it. It was fixed by an exact, single-match replace.
5. **The 34 `F:` manifests' source paths were pointed at `H:`.** Exactly 1,741 occurrences of the
   `f:\…\extracted\GRBMods\` prefix were rewritten, and nothing else. Afterwards all 4,250 source
   paths in the 188 manifests exist, so the manager can re-enable every mod again. The libraries
   stay where they are: the 188 old mods read from `<install>\Extracted\GRBMods\`, and new ones are
   cached in `workspace\Extracted\GRBMods\`.
6. **The validator (read-only) reads clean.**
   - All 188 manifests, all 3,854 keys and all 215 originals point into the workspace.
   - No original is missing, and no file has a BOM.
   - Of the 4,010 files the enabled mods own, 3,871 are in the workspace.
7. **The 139 that aren't there:**
   - **63 Resources files** (18 mods, the Gazza MP5 trio first) and **`2442_-_OUT_RIFLEMAN.data`**
     are July losers. They were never in any forge. The OUT_RIFLEMAN file shares ID
     `0x19D30A1CAEC` with the re-keyed July `TEAMMATE_Template`, and 23 sorts before 2442. The
     patch_01 build plan lists it under `modded_losers`. The record itself is inside `TEAMMATE`.
   - **72 vest CFGs** (*Individual Buildtables – Vests*) are there under positional names,
     `2459_-_TP_TacVest_Armored_HomesteaderD_CFG.BuildTable` onward, while the manifest says
     `9999_-_…`. The July folder already had those names, dated 2025-10-20, the day that mod went
     in. So uninstalling that mod would leave its 72 records in place.
   - **3 MK18Mjolnir files** in the base `DataPC_extra.forge` are outside the workspace, which holds
     the patch forges only. They are still in `<install>\Extracted\DataPC_extra.forge\`.

### VERIFIED — the tools
- **`db_patch.atk_selection` misnamed files without `_-_`.** ATK names a record
  `GetAfterOrEmpty("_-_")` of the file stem. So `VAR_Sentinel_Snow.BuildTable` and its sibling in
  `TEAMMATE` pack **nameless**, and the selection took the whole stem. The new `pack` read-back
  caught it on two records. Since the fix, `pack` and `--compare` match the live container exactly.
- **`mods_rebase.py pack` is new.** It repacks one container's record folder headless, through
  ATK's own `DataFile.Serialize`, the same code `container` now shares. It reads the result back,
  record by record (payload, header, name, type), against ATK's selection from the folder. It
  writes to a partial and renames, and it refuses an existing output.
- **`grb_profile.py save NAME --from DIR` is new.** It stores a profile from a folder other than
  the install. It refuses a `DIR` that overlaps the install, and a profile folder inside `DIR`. The
  fake-install tests pass, 42 of 42.

### INFERRED
- **The manager should work against the workspace.** Everything it reads is in place, but it has
  not installed or uninstalled anything there yet. The first real install will tell.
- **The vest CFGs' positional names likely come from a re-unpack** of `TEAMMATE` in ATK after that
  install.

### Where things are (SylDesk)
- **`D:\GRB_Profiles\workspace\`** holds the four forges, `Extracted\`, `_GRBbackups\originals\`,
  `_grbmm-userdata-before-repoint\` and `README.txt`.
- **To undo the repoint,** close the manager and copy `settings.json`, `backup_state.json` and
  `manifests\` from `_grbmm-userdata-before-repoint\` back to
  `C:\Users\<user>\AppData\Roaming\grb-mod-manager\`.
- **`C:\Users\<user>\GRB_Build\` is gone.** C: has 127 GB free.

---

## Entry — 2026-12-05 (third) — T1 restaged on the modded baseline; the modded patch's prefetch table is vanilla's

**Question.** Since 2026-12-05 SylDesk keeps its modded install. Can T1 be restaged on the modded
`DataPC_patch_01` and checked by ID against the hub's verified unpack folder? And what does the
PrefetchInfo become when it is rebuilt from the modded forge's own table?

**Method (offline; profile and backup copies only).** `tools/stage_repack.py run
tools/harness/lane2a-modded.stage.json`. The source is `D:\GRB_Profiles\modded\DataPC_patch_01.forge`
(`D4AB3374…1CB9`); the inputs are T1_maxdist's cloths and a rebuilt PrefetchInfo
(`prefetch_write.py`). The checks were read-only scripts over the index, entry 145 and the hub's
folder.

### VERIFIED
- **The modded forge carries neither kilt cloth ID,** as an entry or as a prefetch record. It has
  2,484 entries, 75 more than vanilla's 2,409, and no duplicate IDs.
- **The modded forge's PrefetchingFileInfos table is vanilla's, byte for byte:** 157,240 B,
  2,407 records. None of the 75 mod entries has a prefetch record. ATK's repack keeps the table
  it unpacked, so the modded install already runs with 75 entries the table doesn't list.
  - So the PrefetchInfo rebuilt "from the modded table" equals S1's: `33669BF5…2E9C`, 2,409
    records.
  - It was built with `prefetch_write.py`: the modded table, plus both kilt records from
    `T1_repacked`'s forge. The install wasn't read.
- **The modded layout moves the sidecars.** A fresh ATK unpack puts the MetaFile at 2476 and the
  PrefetchInfo at 2477, with 6 mod entries after them. The hub's verified folder
  (`D:\GRB_Profiles\build\patch01\build\`, 2,484 files) names them `2407_-_` and `2408_-_`, and
  holds two files numbered `1_-_`: the DB container and a mod's
  `WI_HDG_Glock19G5_Receiver_LOD0`.
  - So the put-in copies of the PrefetchInfo take the folder's name, through the wrapper's new
    `copy_as`. A second ID-145 file there would make ATK's next repack keep the stale table.
- **`T1_modded_repacked\`:**
  - `DataPC_patch_01.forge` `7CC7C3BE…E23C` (1,403,060,224 B, 2,486 entries).
  - `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge` `93466483…C877`, byte-identical to
    `T1_repacked`'s, as the same pins predict.
  - The checks:
    - IN SYNC;
    - against a pinned modded baseline, exactly `0x91` and the two cloth IDs differ;
    - both kilt records `[040000]`;
    - by ID, the hub's folder with the put-in files laid over it in memory holds exactly the
      forge's 2,486 entries, byte for byte, none doubled.

### Files
`tools/stage_repack.py` (`copy_as`), `tools/harness/lane2a-modded.stage.json` (new), and
[`meta/notes-harness-repack.md`](notes-harness-repack.md). Outside the repo:
`D:\GRB_Backups\2026-11-30_lane2a\prefetch_modded\` and `T1_modded_repacked\`.

---

## Entry — 2026-12-05 (fourth) — Lane 2B's step 0 becomes a re-extract, and the profile switch holds every run

**Trigger:** the hub's heads-up.
- The install is switching to the maintainer's MODDED profile. The session mods-restore does it with
  `grb_profile.py` (`status`, `switch vanilla`, `switch modded`), on its own branch.
- Every harness run and put-in is held until the profile is back to vanilla.
- mods-restore's archive step removes the stale `Extracted\DataPC_Resources_patch_01.forge\` folder
  from `H:`.

Offline, on `test-harness`; the install was not read.

### What changed
- **Lane 2B's step-0 check.** Yesterday's version (the 2026-12-04 (tenth) entry) waited for the
  pre-update folder to be moved aside as `…stale-pre-2026-10-08`. Once the archive step removes that
  folder instead, nothing will ever be moved there, so that check would have refused forever.
  - It is dropped.
  - The start IN SYNC check, `$XR` against the live forge, now comes first and is named for step 0.
  - It refuses in each bad state: the pre-update folder (old mod content, NOT IN SYNC), no folder,
    and a folder out of step.
- **The `H_hill_repacked\` and `R1_rig_repacked\` READMEs** now say step 0 is a fresh re-extract into
  that path. Only prose outside the pinned blocks changed, and both put-in pins still match.
- **The selftest** checks the new rule, with 499 checks, all passing.

### VERIFIED (offline)
- `forge_inspect.py --folder` on a missing folder exits 1. It was tried against
  `H_hill_repacked\`'s forge on `D:`, not the install. So a sync check refuses when `$XR` is absent.

### Planned, not built
- **A pre-flight call to `grb_profile.py status`** that refuses with "modded profile live" before any
  start hash. This is the hub's design note, to be coordinated once mods-restore's branch merges.
- **`next-session.md`'s lane 2B block 3** still carries step 0's `Rename-Item` line. It sits in the
  prelude, which runs assignments only, so the hooks never execute it. But a person following the
  runbook would hit a missing folder. That's for the runbook's owner.

---

## Entry — 2026-12-05 (fifth) — The modded baseline: vanilla-staged hooks held, and T1's take-out route

**Trigger:** the hub. The maintainer keeps the MODDED install for good. Live: patch_01 `D4AB3374…`,
Resources `33D5376A…`, extra `D3AF1C0E…`, Bootstrap `FDC8EF01…` (vanilla). Layer 4 is restaging T1 on
the modded patch_01. Lanes 2B and 4 and S1/E1 wait for the maintainer's word. Offline, on
`test-harness`. GRB was running, modded, and nothing here touched it.

### What was built
- **`hold`, an optional hooks-file key.**
  - Layer 1: `hook run`, and a watch given the file, refuse it (exit 5) with the reason before any
    run folder.
  - The orchestrator refuses a run before its first call, and `plan` lists the hold as a problem.
  - `hook show`, `hook pin` and `check` still read a held file.
- **Seven hooks files held:** `lane2a-s1`, `lane2a`, `lane2a-t1`, the three `lane2b-*` and `lane4`. One
  line was added after `about`, and nothing else changed. All ten shipped run specs inherit a hold.
- **Selftests:** layer 1's `--no-windows` suite passes, with six hold checks. The orchestrator's has
  503 checks, including a `hooks-held` scenario.

### Why a hold and not only a note
- The start checks would refuse an orchestrated run anyway.
- But `hook run putin` checks only its pin and that GRB and ATK are closed. It does not check the
  start state. On the modded install, a direct 2B or lane 4 put-in would copy a vanilla-based forge
  over a modded one. The hold closes that.

### T1's take-out: a direct copy from `D:\GRB_Profiles\modded\`
- **Not a saved test profile.**
  - A profile must hold all four managed forges, so saving one would copy the 38.26 GB Resources
    forge again for every test state.
  - The harness's undo would also come to depend on an unmerged second tool.
  - `switch`'s refusal while T1 is live is a guard worth keeping.
- **The direct route** hash-checks the source in check start, and can copy to a partial and rename,
  as the switch does. Details are in `test-harness.md` §11.5.

### VERIFIED (offline)
- `D:\GRB_Profiles\modded\SHA256SUMS.txt` and `verified.json` list the four live hashes above.
  `switch-log.txt` shows vanilla → modded finishing at 05:53:59.
- `grb_profile.py`'s own header (in the mods-restore worktree, uncommitted) says three things:
  - it refuses a switch while a live forge matches no stored profile;
  - every profile lists the same managed forges;
  - `save` copies all of them unless `--forges` is given.
- The modded patch_01 was built from `D:\GRB_Profiles\build\patch01\build\` (2,484 entries). The
  install's `Extracted\DataPC_patch_01.forge\` is the vanilla unpack (2,409).
- `pad-launch-hang` failed once under load (253 s, GRB running), then passed twice. It is
  timing-sensitive.

### OPEN
- **Which unpack folder T1's IN SYNC checks use on the modded baseline,** and so what the take-out
  restores into it. That's the hub's and layer 4's call, once `T1_modded_repacked` lands.
- **The `grb_profile.py status` pre-flight,** after mods-restore merges.
- **`pad-launch-hang`'s timing margin.**

---

## Entry — 2026-12-05 (sixth) — T1 restaged on the modded baseline: forges only, exact hashes

**Trigger:** the hub, once layer 4 had rebuilt T1 on the modded patch_01 (`8e83ccf`,
`D:\GRB_Backups\2026-11-30_lane2a\T1_modded_repacked\`). Offline. GRB was running, modded, and
nothing here touched the game or wrote the install.

### VERIFIED
- **The install's `Extracted\DataPC_patch_01.forge\` is the vanilla unpack.** Read only, at
  below-normal priority:
  - `forge_inspect --folder` against `D:\GRB_Profiles\vanilla\DataPC_patch_01.forge` (`754F960E…`)
    reads IN SYNC: 2,409 of 2,409 byte-identical, nothing left over;
  - its 2408 PrefetchInfo (`A3CCBF46…`) and DB container (`D0C9A3A7…`) are vanilla's;
  - no `1_-_Cloth_*` leftovers and no DB folder.

  So it can't stand for the modded forge (`D4AB3374…`). That one was built from
  `D:\GRB_Profiles\build\patch01\build\` (2,484 entries).
- **All nine files in `T1_modded_repacked\`** hash as its `SHA256SUMS.txt` says:
  - patch_01 is `7CC7C3BE…E23C`, 1,403,060,224 B;
  - the Bootstrap patch is `93466483…C877`;
  - the cloth files carry `T1_maxdist\`'s digests.
- **The take-out's sources** in `D:\GRB_Profiles\modded\` hash `D4AB3374…` (patch_01) and
  `FDC8EF01…` (Bootstrap).
- **The modded build's own 2408 table is byte-identical to vanilla's** (`A3CCBF46…`), so T1's table
  adds only the kilt records over the mods.
- **Layer 4's `stage.json`:** patch_01 IN SYNC at 2,486. Against the modded baseline only
  `0x91`, `0x193A6210EB9` and `0x193A621768E` differ.
- **The copy-to-partial, hash, then rename pattern** was tested under `powershell -File` on scratch
  files:
  - a matching hash replaces the target, exit 0;
  - a wrong hash exits 1, and the target is unchanged.

### What was built
- **`T1_modded_repacked\README.md`** has three blocks: *Variables*, *Put T1 in* and *Take T1 out*.
  - The put-in copies T1's two forges in.
  - The take-out copies `D:\GRB_Profiles\modded\`'s two back.
  - Each copy goes through a hash-checked `.harness-partial`, and no unpack folder is touched.
- **`lane2a-t1.hooks.json`** is rewritten for the modded baseline, and its hold is lifted.
  - Both hooks are pinned (`68F42878…319C` for the put-in, `9C0CC919…6F01` for the take-out).
  - Every check is an exact hash.
  - The vanilla T1 hooks stay in git (`231f28a`).
- **`t1-pad`:** only its put-in and notes changed.
- **`t1-bg`** is new: the background route with T1's probe, alone.
- **The selftest** has 504 checks, all passing.
- **`plan`** on a scratch copy with layer 2 at `d865acf` reports no problems for `t1-pad` or `t1-bg`.

### Decided
- **Option (a), forges only.** The install's unpack folder stays vanilla and unused by T1.
- **No IN SYNC check.** Against a static staging copy it would only re-prove the hash, at a 1.4 GB
  read per check. Layer 4 proved IN SYNC once, at build time.

### Not checked
- The live patch_01's hash. The hub reported it, and check start hashes it at run time.
- Layer 2 on the modded install: its screens and detectors need the hub's modded window first.

---

## Entry — 2026-12-06 — ATK's author's wiki on cloth, mapped to GRB; ATK is at 1.3.7; which way kind 0 points is open

**Why:** the maintainer asked the hub to clone ATK's repo, then to dig into what it says about cloth.
ATK's source isn't public. Its author publishes `Kamzik123/AnvilToolkit-Resources` (tutorials,
per-game file lists, reference maps) and a GitHub wiki.

**Done (offline, nothing run against GRB):**
- **Cloned on SylDesk** into `H:\Github Repositories\`, next to this repo:
  - `AnvilToolkit-Resources`, blobless (full history, current files only; head `5147058`, 2.47 GB on disk);
  - `AnvilToolkit-Resources.wiki` (head `a7ee3e0`).
- **Nexus** (Modding Tools, mod 455), read in the browser: the current release is **1.3.7**
  (2026-09-09, 26.4 MB). The 1.3.2–1.3.7 changelog entries for GRB and cloth are in
  [`../docs/04-anvil-toolkit.md`](../docs/04-anvil-toolkit.md).
  - None names GRB for cloth.
  - 1.3.3 stops GRB vertex colour 3 being deleted on import.
  - 1.3.5 adds a mesh-to-cloth UI.
  - 1.3.7 adds Unity and Syndicate custom cloth and fixes Unity+ cloth colours being read wrongly.
  - Not downloaded: the maintainer's "not yet".
- **A read-only helper compared** the wiki's Creating Custom Cloth and Cloth Settings pages
  with `docs/11`, `reference/cloth-section-types.md` and this log. The hub checked the claims it
  wrote up against the sources. The full table is now in
  [`../docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md#what-atks-own-wiki-says-about-cloth-mapped-to-grb).

**Verified:**
- The wiki's cloth pages never mention GRB.
- The Cloth Settings page scopes itself to AC1–Rogue (legacy cloth), so its gravity-bone and
  skinning fields don't describe MotionCloth.
- `docs/11`'s lineage table wrongly put Unity and Syndicate under legacy cloth. ATK's
  `ClothProperties.Write` already truncates per game for both (decompile), and the wiki agrees.
  Corrected.

**Inferred (needs GRB bytes, a live read or a 1.3.7 decompile):**
- **Kind 0's polarity.** The wiki authors Colour 0 as rigidity (white = pinned, unpainted =
  pinned). This KB reads GRB's kind 0 as ATK 1.3.1's MaxDistance (0 = pinned), by array order.
  - The male kilt's kind 0 runs 0.99 at the waist → 0 at the hem (2026-12-04). Read as
    rigidity, that's natural. Read as MaxDistance, it's backwards.
  - If GRB stores rigidity, T1's gradient frees the waist and pins the hem harder. Its
    pre-registered outcomes would then misread the result.
  - The hub flagged this to layer 3, with the maintainer's go, before T1 runs. What settles it:
    R3 (read-only), the attachment rows across all vanilla cloths (offline), or a 1.3.7
    decompile.
- **New, unchecked on GRB:** the manifold-cage rule and the mesh's "Dynamic" flag.
- **Conflict:** the wiki's single global Gravity Scale vs the per-vertex `GravityScale` array in
  ATK's format (the female kilt paints it 1.0 → 0.02).
- **Correction to the hub's own first read:** `UseGravityBone` isn't a lead for the kilt.
  It belongs to legacy `ClothSettings`.

**Next:**
- ~~Layer 3 amends T1's outcome table~~ Done the same day (the 2026-12-03 (seventh) addendum):
  a 108-body census leans MaxDistance 5:2 without settling it. It kills +34 as Blend Factor
  and +26 as a gravity scale, and raises kind 2 as a possible pin weight. T1's table now reads
  each pattern three ways, with a jitter row. `docs/11` is updated to match.
- ~~A 1.3.7 download and decompile waits for the maintainer's word~~ Done the same day (below).

**Addendum, same day: ATK 1.3.7 downloaded and decompiled (the hub).**

**Trigger:** the maintainer said yes, and signed in to Nexus themselves.

**Where it is:**
- the zip: `D:\ATK\v1.3.7\download\`, 27,663,716 B, SHA-256 `2D6D02E8…E219`;
- the DLL: 1.3.7.0;
- the decompile: `ilspycmd 11.1`, 996 `.cs` files, in `D:\ATK\v1.3.7\decompiled\` on SylDesk.

Nothing was executed. `E:\Anvil Toolkit\` (1.3.1) is untouched.

### VERIFIED (code)
- **GRB is still gated out of cloth.** `SoftBody.SupportedGames` is AC2…Rogue, Unity, Syndicate and now Origins. `MotionSoftBodyLOD` and `MotionSoftBodyState` support Unity, Syndicate and Origins.
- **The import convention.** `MotionClothGenerator.BuildLod` reads Colour 0's luminance per sim vertex:
  - at 0.999 or above, the vertex is pinned: MaxDistance byte 0, gravity 0;
  - otherwise, MaxDistance = (1 − lum) × `ScaleMaxDistance`.

  The wiki's "rigidity" is the authoring colour, inverted on import, so it is the same rule as MaxDistance 0 = pinned.
- **Where each colour goes:**
  - Colours 2 and 4 (damping, friction) go only to the LOD's editor arrays.
  - `MotionClothPackageBuilder` writes `ClothProperties.Damping` and `Friction` as the global value, or 0 when the per-vertex option is on.
- **The exports.** Both now write MaxDistance to `Color0`, where 1.3.1 used `Color1`:
  - `Cloth.cs` writes 255 − MaxDistance;
  - `SoftBody.cs` writes it raw, defaulting to 255.
- **The ClothPackage.** `MotionClothPackageBuilder` cooks it: the per-vertex channels and §4365's six quantized buffers. Layer 3 matched that layout to GRB's bytes (the 2026-12-03 (seventh) addendum, "ATK 1.3.7 read").

### Not checked
- Whether 1.3.7's Convert to Cloth menu runs with GRB active.
- Whether 1.3.7's mesh, prefetch or texture code differs from 1.3.1's for GRB.

`docs/04` and `docs/11` are updated with the merge batch that brought in layer 3's `22355ef`.

---

## Entry — 2026-12-06 (second) — T1′ built headlessly on the modded baseline (layer 4)

**Trigger:** the hub, relaying the maintainer's "build T1′". The spec is layer 3's
(`meta/notes-harness-memory.md`, "T1′, the test that discriminates", commit `22355ef` on
`claude/memprobe-atk137-473e1e`). Offline: GRB closed, nothing read from the install or from
`D:\GRB_Profiles\modded\`, no ATK GUI.

### VERIFIED (offline, SylDesk)
- **The T1′ `.data` files** (`D:\GRB_Backups\2026-11-30_lane2a\T1prime\`) are S1's female kilt
  with the spec applied to LOD0 and LOD1, in both forges' copies.
  - **784 payload bytes differ from S1 in each copy**, all inside the six spec regions (§4365
    buffer 4, §4366 entry 4, §4531 ch 0, §4445 #0, §4532 entry 0, §4444 #0). Layer 3's dry run in
    memory gave the same count.
  - **Decoded back through motioncloth's section walk** (not the offsets that wrote it):
    - MaxDistance: each byte the spec's, monotone from waist to hem, 0.5 m at the hem;
    - 80 of 262 and 42 of 120 particles at byte 0: the top 20% (78 and 41), plus the few just
      below it that round to 0;
    - kind 0: only 0 or 1.0, and 0 exactly where MaxDistance is 0;
    - kind 2, §4357, §4398, the stretching data and every other section are S1's bytes;
    - gravity sign bytes `41` ×4 per LOD.
  - The packed payload equals the edited one. The packages are identical across the two forges.
  - Female `.data`: `C681F104…38CF` (DataPC copy) and `5678EC7C…05B9` (Bootstrap copy). The male
    cloth is S1's file.
- **`T1prime_modded_repacked\`** (`tools/harness/lane2a-t1prime-modded.stage.json`, 24 s):
  - `DataPC_patch_01.forge`: 1,403,060,224 B, `8864A18F1F08454AFCE2FEDA8D92A2D9315B57A25B84995DB08B204EC201D59D`;
  - `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge`: 44,105,728 B,
    `B2D140B12CB2DDA5C9E89F94E5796B4C850C5B3704821EE43ACCF064235CEC8E`.

  The checks:
  - both forges are IN SYNC;
  - **by ID, the hub's verified modded folder with both put-ins laid over it equals the DataPC
    forge**, 2,486 of 2,486 entries;
  - against T1 (`T1_modded`'s DataPC, `T1_repacked`'s Bootstrap), only `Cloth_FTP_Kilt`'s content
    differs, with the same IDs, order and names;
  - the 145 tables equal T1's, both kilt records `[040000]` included.

### Decided
- **DataPC's base is `T1_modded_repacked`'s forge**, because the modded profile was off limits.
  It holds the modded forge plus T1, and T1's male cloth and 145 table are byte for byte T1′'s. So
  the step swaps only the female kilt, and the `DataPC_patch_01\` put-in copy holds that file
  alone. Bootstrap is built from vanilla with T1's pins.

### Not checked
- Anything in game. The run waits for the integrator's t1prime spec and the maintainer's go.

---

## Entry — 2026-12-06 (third) — Layer 2 re-pinned at `f703a17`; T1's specs carry the amended outcome table

**Trigger:** the hub, after main `7c36f86` merged layer 2's background route through `f703a17`.
Every spec still pinned `d865acf`, or `87629c9` in SylG5's copy, so `plan` refused on main.
Offline. The maintainer was playing GRB, so nothing was launched and nothing was written to the
install.

### VERIFIED
- **Layer 2's files at `f703a17`,** hashed from `git show` with CRLF read as LF, equal the working
  tree at `7c36f86`:
  - `grb_drive.py` is `305EF7DB…8039`;
  - `launch-to-world-pad.json` is `913768DB…DFB7`;
  - `launch-to-world-bg.json` is `518E997B…670C`;
  - `grb_drive_pad.py` and both screen files are unchanged.
- **`grb_drive`'s own input budget** (its formula at `f703a17`, run on the path files):
  - pad path: 1,311 s worst case (1,071 s of steps, the 60 s grace, 180 s of ready waits);
  - background path: 3,020 s (1,053 s of steps, the 60 s grace, 900 s of ready waits, 1,007 s of
    room for gaps).

  The same formula at `d865acf`, which didn't count ready waits, gives 1,131 s and 1,878 s. The
  orchestrator reads only `blip_aborted` and `not_ready` from the path's steps, and both tallies are
  unchanged at `f703a17`.
- **`plan` on every run spec:**
  - all eleven pinned specs match, 5 of 5;
  - `t1-pad`, `t1-bg` and `vanilla-pad.sylg5` report no problems;
  - the rest report only their held hooks, and R2 also its missing put-in.
- **The orchestrator's selftest:** 508 checks, all passing. Two are new: one layer-2 pin per route
  across every shipped spec, and the amended table in both T1 verdict notes. Each fails under a
  mutation: SylG5's old pin put back, and O4B dropped.

### What was changed
- **Every pinned spec now pins `f703a17`:** eight pad specs (SylG5's included) and three background
  specs. Each pin's `of` names what changed since `d865acf`:
  - the spinner gate (`45ee8a4`);
  - the zero-move exception (`87a5b64`, reviewed in `08fae9b`);
  - the keeper fixes (`2d0b0d5`, `7da85da`);
  - the two-click step (`6a61aa2`);
  - the fast in-blip gate (`f703a17`).

  It also marks what is not yet seen live: the blips W3, W4 and W6, and the modded title and
  character select.
- **The path notes and the background `await-game` note** describe `f703a17`'s steps and budgets.
  `--deadline-s 600` (pad) and `1200` (background) are unchanged.
- **`t1-pad` and `t1-bg`:**
  - their verdict notes carry layer 3's amended outcome table: O1, O2, O4B, O3, O3C, O4, the jitter
    row and O5;
  - their notes open with the maintainer's open call on settling polarity first (an ATK 1.3.7
    decompile, or R3);
  - T1 and its hooks are unchanged.

### INFERRED, open
- **How long character select takes to load with GRB behind.** It didn't within ~80 s of blips, and
  did within ~16 min in probe B. With `--deadline-s 1200`, a background run may stop
  `did_not_arrive` before it loads.
- **On `t1-bg`,** with no drive, a freed band may show less standing still than under `kilt-motion`.

### Next
- Live: the blips and the modded title and character select (layer 2's watch), then a T1 run once
  the maintainer decides on polarity.
- Offered, not built: a modded calibration spec, since the vanilla calibrations stay held on this
  install.

---

## Entry — 2026-12-06 (fourth) — T1′ wired (`t1prime-pad`, `t1prime-bg`); `grb_drive.py` re-pinned at `afffbf9`

**Trigger:** the hub, on the maintainer's go. Offline: no launch, no install writes, and no layer's
branch merged into this one.

### VERIFIED
- **Layer 2's `afffbf9`** (`claude/harness-drive-day`), hashed from `git show` with CRLF read as LF:
  - `grb_drive.py` is `467AE0B6…3515`, as the hub said;
  - the pad and background paths, `grb_drive_pad.py` and both screen files equal main's.

  The commit moves only the model cue (luma > 12, floor 0.10), so `grb_drive`'s budget formula is
  unchanged.
- **T1′'s forges** in `T1prime_modded_repacked\`:
  - `DataPC_patch_01` is `8864A18F…D59D`, 1,403,060,224 B;
  - the Bootstrap patch is `B2D140B1…EC8E`, 44,105,728 B.

  Both match `SHA256SUMS.txt` and the hub. The female kilt is `C681F104…`.
- **The asset block's expected counts**, from the reference files through `grb_memprobe`'s own
  `AssetRef`:
  - a T1′ copy differs from T1 by 1,530 bytes over female LOD0 and LOD1 (1,131 and 399);
  - from S1 by 784 (621 and 163), equal to layer 4's build count and layer 3's dry run;
  - from T1′'s Bootstrap copy by 0.
- **`plan`:**
  - **From this branch alone,** the pinned specs match 4 of 5 (`grb_drive.py` is the miss), and
    `t1prime-pad` and `t1prime-bg` have no other problem.
  - **In a throwaway preview merge** (this branch with `claude/harness-drive-day`,
    `claude/harness-repack-74d200` and `claude/memprobe-atk137-473e1e`; only the research log
    conflicted), all 13 pinned specs match 5 of 5.
    - `t1prime-pad`, `t1prime-bg`, `t1-pad`, `t1-bg` and `vanilla-pad.sylg5` are ready.
    - The rest report only their held hooks.
- **The orchestrator's selftest:** 514 checks, all passing. Three are new, and each fails under its
  own mutation.

### What was changed
- **Every pinned spec pins `grb_drive.py` at `afffbf9`.** Each pin's `of` records:
  - the model-cue fix;
  - the read-only sight of the modded install's screens (2026-12-06);
  - what is still not seen live: the pad path end to end and the blips W3, W4 and W6.
- **New:** `t1prime-pad`, `t1prime-bg` and `lane2a-t1prime.hooks.json`, with
  `T1prime_modded_repacked\README.md` holding the put-in and take-out blocks.
  - The probe reads `--cloth T1′F --slots --asset-cloth T1′F --asset-cloth T1F`.
  - The verdict notes carry layer 3's T1′ table (O1′, O2′, O3′, a blow-up row, O5).
- **T1's specs:** the open polarity flag is marked superseded in part by layer 3's decompile.

### INFERRED, open
- **T1 as staged can't free the hem** (layer 3, 22355ef). Whether it still runs is the maintainer's
  call.
- **On `t1prime-bg`,** O2′ may look like O3′ with nothing moving; `t1prime-pad` separates them.

### Next
- The merge batch, then a live T1′ run, each on the maintainer's word.

## Entry — 2026-12-22 — A two-question eval of this KB: missing arms and the Bison Belt; the first credit

### What I did
The maintainer asked two questions that the KB and Discord should answer between them. Each was
answered from the KB alone first, then researched in *Tier 1 Imports* (read-only), on two Nexus
pages, and in the web version of DeckardX's BuildTable Guide. No game file was opened.

| Question | KB alone | What was missing |
| --- | --- | --- |
| What makes the bison belts such an important mod? | **partly** | the eye-colour picker, the mods that build on it, the conflicts |
| What is the recurring issue with disappearing arms? | **missed** | everything: one index row, with the wrong trigger |

### FIELD-REPORTED
- **Missing arms come from *Mac's Buildtable Edits*** (Nexus 1474, 2025-07-14), or a mod that ships the
  same ten `TP_Arms_For_*` tables. They hand every top the long-sleeve, hands-only arms. Mechanism,
  fixes, IDs and message IDs: [`reference/arms-and-tops.md`](../reference/arms-and-tops.md).
- **The Bison Belt** (Nexus 1064, 2024-11-16) picks its loadout through eye colour, in
  `VAR_EyeColors`. Other belt mods build on it:
  [`reference/mod-anatomy.md`](../reference/mod-anatomy.md) §7.

### VERIFIED (read as text)
- **A top and its arms share a slot-list row:** the arms table at Index 3, the top's table at Index 1.
  Read off an ATK export of the *Ferguson* row (msg `1480423307605180457`).
- **An export posted as one of Mac's tables points both rows at `ArmsForLongSleeves(hands)`**
  (msg `1480437616079016099`). Its filename isn't visible, so which of the ten it is stays open.
- **The first credit to this KB.** DeckardX's app came out on 2026-12-19 (thread `1584061775840681994`)
  and credits the KB twice: in the pinned second message, `1584061796866728111`, and on the app's own
  Modder Resources page. The post's credit line includes the maintainer's Discord handle, so it isn't
  quoted here.
- **DeckardX and Deckard47 are one account.** Message `1528560214687617104` shows under both names.

### INFERRED
- **What the app took from the KB.** Neither credit says. The closest matches are in its File Types
  Guide: ATK can't open Breakpoint's LODSelectors, and of two files with one ID the lowest number is
  packed. The numbering habit was common knowledge before this KB. The weapon guide, the Blender preset
  and the item scan are credited to others or to DeckardX.

### CORRECTIONS
1. `reference/crowdfund-history.md` listed the `*bisonbelt*` set as crowdfund output, and the
   2026-08-23 entry above repeats it (`acostabisonbattlebelt_*`). It is a free Nexus mod, public 14
   months before the crowdfund it was credited to.
2. The tutorial index said Seven's thread fixes arms "after a BuildTable edit". It means after
   installing *Mac's Buildtable Edits*.

### Open
- Compare Mac's ten arm tables with vanilla, byte for byte.
- What `ArmsFor<Kind>` contains, and whether gloves pick the variant.
- `#arm-fixes` was read only in the threads cited, not swept.

## Entry — 2026-12-22 (second) — DeckardX's BuildTable Guide absorbed: how gear is picked, fabric slots, paints

### What I did
Read the app's web version (<https://t1btguide.netlify.app/>): the diagram on each of its 15 item tabs, the
lists on its item cards, the File Types Guide and the fabric IDs. The 150-row glass list was only skimmed, and
the weapon guide wasn't read. The desktop app was not downloaded, and no game file was opened. The page shows no reuse terms, so facts were taken in our own words
with credit, and its large lookup lists were linked, not copied.

### APP-REPORTED
- **Every worn slot follows one chain:** pick tag, slot list, item table, LODSelector, sometimes with a
  CFG between. The vest, the top and the mask choose the other slots' lists. New page:
  [`reference/gear-selection.md`](../reference/gear-selection.md).
- **The `ArmsFor…` lists are also the glove lists,** 13 of them. That answers the previous entry's open question
  about what they contain.
- **Leg holsters:** 52 of 114 pants use the shared `PantsLegHolster`, 56 carry their own, 6 neither (our
  count). That likely explains why holster mods work on some pants only (*inferred*).
- **Gear materials have five fabric slots,** chosen by the `Mask1Map` alpha. With the fabric families, the
  glass shaders and both paint chains: [docs/16](../docs/16-gear-colour-camo-and-dirt.md) §3.

### VERIFIED (against sources we already had)
- **28 `Hats_for…` lists** in the app, and 28 in the SCUBA package's target list.
- **74 vests with a CFG** in the app, and 74 per-vest CFGs in *Individual Buildtables – Vests*.

### INFERRED
- **Fabric slots 1–5 are `Layer2-Detail1…5`.** The count and the numbering fit; one field report about
  black alpha doesn't. Untested.

### CORRECTIONS
1. `arms-and-tops.md` guessed that `ArmsFor<Kind>` picks between a bare-hand and a gloved arm table. It
   holds a row per glove, each with its own arms.
2. The same page called 40 tops exposed to missing arms. Three more list the T-shirt or tank-top arms
   beside their own, so it's 43.
3. `mod-anatomy.md` had `VestsCFG` as something that registers a category. It is the vest slot's list.

### Open
- Read the slot lists from a vanilla backup and confirm the chain from bytes.
- Test the five alpha bands on one item.

## Entry — 2026-12-22 (third) — The gear lists read from vanilla bytes: the app holds up, and shows a modded game

### What I did
Checked the previous entry's app-reported claims against our own files. Read `TEAMMATE_Template` from
two stored copies of `DataPC_patch_01.forge` on SylDesk, opened read-only: vanilla (Steam build
25349072, SHA-256 `754F960E…AD75`, re-hashed afterwards and unchanged) and the modded profile. The
install wasn't touched. A strict row reader, written to ATK 1.3.1's `BuildRow.Read` layout, read 2,451
of 2,452 vanilla BuildTables (8,697 rows). It is a scratch script and isn't in `tools/` yet.

### VERIFIED — what held up
- **The lists:** 5 for tops, 13 for arms and gloves, 10 for backpacks, 28 for hats, 14 for headsets, 6
  for NVGs, 4 for glasses.
- **Vests:** 105, with the same top, backpack and loadout counts as the app, number for number.
- **Pants:** 56 with their own holster, 52 with the shared one, 6 with neither, 72 with the battle belt.
- **The arms and glove lists,** and every arm ID in
  [`arms-and-tops.md`](../reference/arms-and-tops.md).

### VERIFIED — what didn't
- **Vanilla has no per-item `_CFG` tables.** In vanilla, 0 of 105 vests go through one. In the modded
  profile, with all five *Individual Buildtables* sets, 74 do. The app's CFG layer is that pack. *(Inferred:
  the app was scanned from the server's "starter forges", which ship with the pack inside.)*
- **In vanilla, hats and helmets have no shared mesh table.** The mesh is named in 16 separate lists.

### VERIFIED — which of Mac's tables we saw
The export in msg `1480437616079016099` has row tags `4035553550` and `1770059956`. In vanilla they
belong to `TP_Arms_For_Tshirt`, whose rows point at the real T-shirt arms. Mac's copy points at the
hands-only ones.

### CORRECTIONS
1. **The previous entry's "74 vests with a CFG" cross-check was not independent.** Both numbers come from
   the same mod pack. It showed what the app had scanned, not what the game does.
2. `gear-selection.md` said a helmet's CFGs share one mesh table, so a mesh swap is one edit. That is
   true only with the pack.
3. `arms-and-tops.md`: 59 of 138 tops are exposed, counted per menu choice from bytes. The earlier 43 was a
   count of the app's cards, and it missed the arms-with-covers and Walker lists.
4. The leg holster is set in the `Pants` list row, not in each pants' own table.

### Open
- What the plain number columns in the slot lists do.
- docs/16 §3 (fabric slots, glass, paints) is still app-reported.
