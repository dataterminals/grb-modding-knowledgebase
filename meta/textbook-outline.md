# Textbook outline: how Ghost Recon Breakpoint works, taught through modding

*Drafted 2026-12-01.* This is the second horizon of the KB's long-term arc: turn what the KB knows
into a book that teaches a stranger how GRB's data really works. It is a **teaching path, not a
reference index**. Each chapter assumes the ones before it, and the KB's pages stay the reference the
book points into.

Each chapter below lists:

- **Goals:** what the reader can do at the end.
- **Feeds:** the KB pages it is written from.
- **Worked example:** real work from this KB, never a made-up case.
- **Exercises:** things a reader can do safely, on copies. Read-only unless marked ⚠️.
- **Blocked by:** rows of [`coverage-map.md`](coverage-map.md) (A1 to J4) that keep the chapter
  thin or unverified. "None" means the KB already holds enough to write it.

## Who it is for

The reader plays GRB and has never opened a forge. They may know some Blender. By the end they
can:

- read any GRB container down to its bytes;
- make a cosmetic mod with a backup and a way back;
- patch a gameplay record and explain what changed;
- understand how cloth and bone physics bind to a mesh;
- design an in-game test that proves something.

## Conventions the book keeps

- **Every claim carries its status,** using the KB's own labels:

  | Tag | Means | KB callout |
  | --- | --- | --- |
  | ✅ | verified in game, in a launch the research log records | `Verified` + the launch |
  | 🔬 | verified offline: bytes, ATK's source or the exe | `Verified` |
  | 🗣️ | field-reported by a practitioner | *field-reported* |
  | 🧭 | inferred | `Inferred` |

  The book never upgrades a claim while paraphrasing it.
- **Every count says which machine and date** it came from (SylDesk or SylG5; pre- or post-update).
- **Every chapter ends with "Where the KB goes deeper"**, linking the pages it was written from.
- **Exercises run on copies.** The few steps that write a forge are marked ⚠️, and each one says
  how to restore.

---

## Contents

| Part | Chapters |
| --- | --- |
| I. Opening the box | 1 What modding GRB is · 2 Forges · 3 Containers and resources · 4 ATK and its limits · 5 Names, IDs and hashes |
| II. How the game loads your change | 6 Base, patch and three forges · 7 Load order, read from the exe · 8 The working folder and the repack · 9 Streaming sidecars · 10 How we know: tests and controls |
| III. What you see and hear | 11 Textures · 12 Materials and colour · 13 Meshes, LODs and variants · 14 Skeletons and skinning · 15 Blender for GRB · 16 Sound *(gap)* |
| IV. Putting an item together | 17 BuildTables · 18 Characters and slots · 19 Weapons and attachments · 20 Text · 21 Icons, menus and HUD *(gap)* |
| V. Gameplay as data | 22 The DB container · 23 Reading records without a schema · 24 AI · 25 Spawns, tiers, items and stats |
| VI. Things that move | 26 Bone physics: Reflex3 · 27 Cloth I: the format · 28 Cloth II: the mapping and the rebind · 29 Ragdolls and collision · 30 Animation *(gap)* |
| VII. The world | 31 Cells and streaming · 32 Putting something into the world · 33 Terrain, light and weather · 34 Case study: porting Bolivia |
| VIII. The running game | 35 The executable and runtime modding |
| IX. Your own tools | 36 Reading ATK's source and writing a reader |
| Appendices | A Glossary · B Type ids · C Tools · D One-page safety checklist · E An in-game test template |

---

## Part I — Opening the box

### 1. What modding GRB is: data, not code

- **Goals:** tell data modding from runtime modding; name the scene and its tools; state the
  three non-negotiables (your own backup, no repack from a stale folder, verified kept apart from
  inferred).
- **Feeds:** [`README.md`](../README.md), [docs/01](../docs/01-overview.md),
  [docs/07](../docs/07-modding-workflow.md) (the golden rule).
- **Worked example:** a modded install is the sum of its repacks: SylG5 carried about 200 mods in its
  forges in 2026-09. The 2026-10-08 game update replaced the `_patch_01` forges on SylDesk and
  silently dropped every repacked mod.
- **Exercises:** list your install's forges and sizes against
  [`forge-inventory.md`](../reference/forge-inventory.md). Copy `DataPC_patch_01.forge` to a folder
  *outside* the game folder and check the copy's SHA-256. Explain why a copy named
  `DataPC_patch_01_backup.forge` left in the game folder would be mounted
  ([docs/06](../docs/06-game-load-and-reassembly.md)).
- **Blocked by:** none.

### 2. Forges: the archive

- **Goals:** read the `scimitar` header; say what an index entry holds; explain why an entry's
  identity is its 64-bit ID alone.
- **Feeds:** [docs/02](../docs/02-forge-file-format.md),
  [`forge-inventory.md`](../reference/forge-inventory.md), [`forge_inspect.py`](../tools/forge_inspect.py).
- **Worked example:** the first 32 bytes of `DataPC_patch_01.forge`, field by field (docs/02). The
  first 1,050 bytes are identical in all 27 forges (SylG5, 2026-10-04): "patch-ness" lives only in
  the filename.
- **Exercises:** run `forge_inspect.py` on a copy of the 229 KB Ghost Room forge. Find entries 16
  and 145. Compare the first 1,050 bytes of two forges.
- **Blocked by:** none.

### 3. Containers and typed resources

- **Goals:** hold the model forge → `.data` → typed resources; walk a container record by record;
  explain the FileHeader, `type id = CRC32(name)`, and why a sweep of forge entries is not a type
  census (89.5 % of resources are nested; SylG5 census).
- **Feeds:** [docs/03](../docs/03-data-and-resources.md),
  [`resource-type-ids.md`](../reference/resource-type-ids.md),
  [`resource-types.md`](../reference/resource-types.md), [`data_inspect.py`](../tools/data_inspect.py).
- **Worked example:** the walker that was one byte off (2026-09-16). Putting the FileHeader inside
  the payload made `TEAMMATE_Template` look like one resource, and fixing it re-read six conclusions.
- **Exercises:** run `data_inspect.py` on a copied container. Compute `zlib.crc32(b"Mesh")` and find
  it in the bytes. Read the ClassID at byte 1 of an unpacked resource file.
- **Blocked by:** A6 (339 unnamed type ids) and the type-census chip
  ([`coverage-map.md`](coverage-map.md), "Ranking the white space").

### 4. ATK: the file explorer and its limits

- **Goals:** drive the Game Explorer; know the 12 classes ATK reads for GRB and what it carries only
  as bytes (cloth, Reflex3, the DB, animation, LODSelector); know that a double-click on a type ATK
  gates away from GRB hands the file to Windows; know the settings that matter
  (`EnableCompression`, `AddDateToBackups`, `IgnoredExtensions`, and `OverwriteFileBackups`, which
  decides what a compile's `.bak` holds).
- **Feeds:** [docs/04](../docs/04-anvil-toolkit.md), [`coverage-map.md`](coverage-map.md) ("What
  ATK 1.3.1 reads for GRB"), [`atk_bridge.py`](../tools/atk_bridge.py).
- **Worked example:** answering a format question by decompiling ATK: the cloth gate,
  `SoftBody.SupportedGames`, which leaves GRB out ([docs/11](../docs/11-cloth-and-physics.md)).
- **Exercises:** decompile `AnvilToolkit.dll` with `ilspycmd` and read the `SupportedGames` lists of
  `Mesh`, `LODSelector` and `HairMesh`. Explain why `HairMesh`, a `Mesh` subclass, still isn't read
  for GRB (it declares its own list). Read a copied mesh with `atk_bridge.py` (read-only).
- **Blocked by:** none.

### 5. Names, IDs and hashes

- **Goals:** tell the leading number from the file ID; read the `77777` label; resolve CRC32 names
  for types, bones and tags; mint a new ID without colliding.
- **Feeds:** [docs/08](../docs/08-naming-conventions.md), [docs/03](../docs/03-data-and-resources.md),
  [`notes-id-collisions.md`](notes-id-collisions.md), [`atk_hashes.py`](../tools/atk_hashes.py),
  [glossary](../reference/glossary.md).
- **Worked example:** two `77777_-_…` files with different ClassIDs; Ubisoft repurposing an ID
  (`WI_DMR_MK14_Stock_Collapsed_LOD0` → `WI_DMR_JAEM1A_Stock_LOD0`); W7 shipping a Material under an
  ID Ubisoft uses inside `DataPC_Resources` (2026-10-10 fifth).
- **Exercises:** read the embedded ClassID of a `77777_` mod file. Resolve a bone hash through
  ATK's dictionary.
- **Blocked by:** A7 (whether the engine keys inner objects globally).

## Part II — How the game loads your change

### 6. Base, patch and the three forges

- **Goals:** explain override by ID; tell the three-forge layout (a convention) from the
  mechanism (any mounted forge works).
- **Feeds:** [docs/05](../docs/05-three-forge-model.md), [docs/06](../docs/06-game-load-and-reassembly.md),
  [`mod-anatomy.md`](../reference/mod-anatomy.md).
- **Worked example:** the [USP Tactical case study](../examples/case-study-usp-tactical.md): three
  folders, one per forge.
- **Exercises:** diff a base and its patch by ID with `forge_inspect.py`. Count the shared IDs and
  find the repurposed ones.
- **Blocked by:** none.

### 7. Load order, read from the executable

- **Goals:** say how `GRB.exe` finds forges (a wildcard; priority 1 + N; ties to the forge opened
  last); apply the filename rules; know why livepatch is not a mod slot; meet the forge shadow.
- **Feeds:** [docs/06](../docs/06-game-load-and-reassembly.md#how-grbexe-finds-forges-verified-from-the-executable-2026-10-04),
  [`research-log.md`](research-log.md) (2026-10-04).
- **Worked example:** a stray `DataPC_patch_01 - Copy.forge` mounted at priority 2; 44 of 56 cloths
  shadowed in two base forges.
- **Exercises:** given a list of filenames, predict which ones mount and at what priority. Find the
  IDs that `DataPC.forge` and `…Bootstrap_Split.forge` share (read-only).
- **Blocked by:** A3 (`_patch_02` untested in game), A5 (which shadowed copy wins).

### 8. The working folder and the repack

- **Goals:** keep `Extracted\` as a persistent source; check it against the live forge before and
  after a repack; repack inside-out; apply the same-ID rule (the lowest leading number is packed);
  know the forge repack's extension whitelist; explain "renumber to 1".
- **Feeds:** [docs/07](../docs/07-modding-workflow.md), [docs/08](../docs/08-naming-conventions.md),
  [`mod-anatomy.md`](../reference/mod-anatomy.md), `forge_inspect.py --folder`, `db_patch.py --sync`.
- **Worked example:** SylDesk's July unpack folder in 2026-10: 38 live entries missing, 93 stale
  files, and a repack would have reverted the game update (2026-10-09 third). In a modded
  `TEAMMATE_Template`, 259 of 259 duplicate ClassIDs repacked as the lowest-numbered file.
- **Exercises:** run `forge_inspect.py <forge copy> --folder <unpack copy>` and read the verdict. On
  paper, predict which of two same-ClassID files a repack keeps.
- **Blocked by:** none.

### 9. Streaming sidecars: the prefetch table and the MetaFile

- **Goals:** say what table 145 holds; read a record as a tree; know when a new entry needs one, and
  that ATK 1.3.1 doesn't regenerate it; know the MetaFile's family "kinds" and the community's
  `_patch_02` report.
- **Feeds:** [docs/06](../docs/06-game-load-and-reassembly.md), [`prefetch_inspect.py`](../tools/prefetch_inspect.py),
  [`prefetch_write.py`](../tools/prefetch_write.py), [`grbmod-package-format.md`](../reference/grbmod-package-format.md).
- **Worked example:** W2a crashed the save load; W2b, the same cell plus one copied record, played
  (2026-10-10 fourth).
- **Exercises:** dump a 145 table with `prefetch_inspect.py`. Find a mesh's record and read its
  tails (`01` templates, `02` textures).
- **Blocked by:** A4 (the records that don't parse), A3 (which MetaFile fields are checked).

### 10. How we know: tests, controls and the log

- **Goals:** keep verified, field-reported and inferred apart; change one variable per launch; run a
  control; restore and hash-check; read a freeze from read volume and working set; give the three
  readings of a null result (false, invalid subject, wrong copy edited).
- **Feeds:** [`research-log.md`](research-log.md) (2026-07-01 corrections and retraction,
  2026-10-09 third and fourth), [docs/11](../docs/11-cloth-and-physics.md) (the status banner),
  [`install-edit-classes.md`](../reference/install-edit-classes.md) (proof of load is not
  verification).
- **Worked example:** the container header. Run 1 froze. The control, with vanilla content, froze
  the same way. Vanilla booted. The control with one field fixed went into the world. One field,
  `0` against `32768`, and July's cloth hang got a better explanation.
- **Exercises:** sort a forum post's claims into verified, field-reported and inferred. On paper,
  design a two-launch test of "a `_patch_02` loads", with backup, control and restore.
- **Blocked by:** none.

## Part III — What you see and hear

### 11. Textures

- **Goals:** read a DDS header (format, mips, sRGB or linear); replace a texture that matches its
  donor; know when a look isn't a texture at all.
- **Feeds:** [docs/09](../docs/09-textures.md), [docs/16](../docs/16-gear-colour-camo-and-dirt.md).
- **Worked example:** W3's Wildlands canvas textures drawn in Auroa as new `TextureMap` and
  `CompiledMip` entries.
- **Exercises:** export a `TextureMap` from a copy and read its format, size, gamma and mip count.
- **Blocked by:** C1 (`TextureMapSpec` and `TextureMapArray` unread).

### 12. Materials, TextureSets and colour

- **Goals:** follow material → TextureSet → TextureMaps; meet templates; resolve a parameter by its
  CRC32; see colours as material parameters set by BuildTables; explain magenta.
- **Feeds:** [`notes-materials.md`](notes-materials.md), [docs/16](../docs/16-gear-colour-camo-and-dirt.md),
  [docs/09](../docs/09-textures.md).
- **Worked example:** W6's walls rendered magenta with null TextureSets; W6b gave each one a set and
  they rendered textured. SamiPuma's `solidColor` tables.
- **Exercises:** export a Material and its TextureSet to XML from a copy. Resolve one parameter hash
  with `zlib.crc32`.
- **Blocked by:** C2 (parameter names), C3 (what a template holds), C4 (the dirt disagreement).

### 13. Meshes, vertex formats, LODs and variants

- **Goals:** read a vertex format (stride, `Joint4`, `Scale`); keep every LOD and every `For…`
  headgear variant; check an import before you repack.
- **Feeds:** [docs/10](../docs/10-meshes-and-skeletons.md), [docs/08](../docs/08-naming-conventions.md),
  [`notes-entities.md`](notes-entities.md#lodselector), [`atk_bridge.py`](../tools/atk_bridge.py).
- **Worked example:** `Joint4` at bytes 24–31 on the stride-36 Walker coat and 32–39 on the stride-48
  samFisher top, stored at `Scale` 2.0; a hairstyle as variants × LODs.
- **Exercises:** run `atk_bridge.py <donor copy> --import new.glb` for its report. List a garment's
  LOD0 to LOD4.
- **Blocked by:** B3 (no LODSelector page), B4 (`FacialSolverData`; GRB has no `HairMesh`, so hair
  is taught as ordinary meshes), B1 (the "Is Hideable" flag).

### 14. Skeletons and skinning

- **Goals:** read bones as CRC32 names; check a rebind's weights against the bones a rig drives;
  know what a skeleton override has been seen to do.
- **Feeds:** [docs/10](../docs/10-meshes-and-skeletons.md),
  [`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md),
  [`grb-bone-names.tsv`](../reference/grb-bone-names.tsv), [`rebind_check.py`](../tools/rebind_check.py).
- **Worked example:** *Sling Positions* overriding 124 vanilla rigs with two moved bones (proof of
  load, SylG5); the holster mods re-parenting a bone from `RightUpLeg` to `Hips`.
- **Exercises:** list a copied skeleton's bones. Run `rebind_check.py` on the placeholder poncho in
  [`examples/poncho-rig/`](../examples/poncho-rig/README.md).
- **Blocked by:** B2 (no skeleton of ours has run in game).

### 15. Blender for GRB

- **Goals:** get around Blender; carry a donor's weights; export with GRB's axes and colour sets.
- **Feeds:** [docs/13](../docs/13-blender-for-grb.md), [`tools/blender/README.md`](../tools/blender/README.md).
- **Worked example:** the bridge's round trip and its coat-and-poncho self-test.
- **Exercises:** import a donor GLB, transfer weights to a new mesh, export it.
- **Blocked by:** none.

### 16. Sound *(gap chapter)*

- **Goals (provisional):** find a sound; say what format holds it; swap one.
- **Feeds:** [`resource-types.md`](../reference/resource-types.md) (Audio, "not yet characterized"),
  [`community-tutorials.md`](../reference/community-tutorials.md) (three unabsorbed sound threads).
- **Worked example:** none yet. The nearest is W7, where a sound component's size decided whether a
  converted EntityGroup loaded.
- **Exercises:** none until the chapter has a feed.
- **Blocked by:** **I4**. Outline only.

## Part IV — Putting an item together

### 17. BuildTables

- **Goals:** read columns, rows and `DynamicProperty`s; tell the two ID spaces apart; compile; know
  what ATK's compiler checks, and that after an "Import XML" error it still writes a partial table,
  usually cut off;
  move a mod to another slot.
- **Feeds:** [`buildtable-xml.md`](../reference/buildtable-xml.md), [docs/03](../docs/03-data-and-resources.md),
  [`mod-anatomy.md`](../reference/mod-anatomy.md).
- **Worked example:** spncryn's mesh swap; SamiPuma's slot move, and why the old slot keeps showing
  the mod.
- **Exercises:** export a copied BuildTable to XML, compile it back, and byte-compare it with the
  original (ATK's round trip is byte-exact, 2026-09-17).
- **Blocked by:** D1 (tag rules; the other BuildTable kinds), G7 (`Universe`).

### 18. Characters: templates and slots

- **Goals:** find a character's tables; follow the row that assigns a skeleton; know the inside-out
  repack for `TEAMMATE_Template`.
- **Feeds:** [`mod-anatomy.md`](../reference/mod-anatomy.md),
  [`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md#field-precedent-a-released-mod-that-re-points-rigs-this-way),
  [`research-log.md`](research-log.md) (2026-09-09 third).
- **Worked example:** MercerBlack's sling fix, which edits the skeleton line in backpack BuildTables.
- **Exercises:** in a copy, find the row that gives a backpack its skeleton. List
  `TEAMMATE_Template`'s tables.
- **Blocked by:** D3.

### 19. Weapons and attachments

- **Goals:** tell the WI (in-world), WG (gunsmith) and resource layers apart; add a scope option;
  fix a missing reticle; re-point an attachment set.
- **Feeds:** [`weapon-attachments.md`](../reference/weapon-attachments.md),
  [`hex-item-swaps.md`](../reference/hex-item-swaps.md), [USP case study](../examples/case-study-usp-tactical.md).
- **Worked example:** Tenebrae's scope option; jur3uk's reticle fix (`DynamicProperty` Index 88).
- **Exercises:** map the USP mod's files to their roles. Find `CompatibleAttachmentSet` in a copied
  `GR_WeaponDBEntry`.
- **Blocked by:** D4 (lane 1's offline checks), G5 (stats).

### 20. Text: localisation

- **Goals:** find a string; edit it safely (escaping, every duplicate); troubleshoot an edit that
  doesn't show.
- **Feeds:** [docs/12](../docs/12-localization-and-text.md).
- **Worked example:** ViruS's rename tutorial, and ryan1662's case, read against the repack's
  lowest-number rule.
- **Exercises:** export a copied `LocalizationPackage` to XML, find a `String ID`, escape an `&`.
- **Blocked by:** I2 (which container wins).

### 21. Icons, menus and HUD *(gap chapter)*

- **Goals (provisional):** give a new item its icon; replace a menu background or loading screen.
- **Feeds:** [docs/15](../docs/15-runtime-and-photo-mode.md) (photo mode's widgets, which are
  `PhoenixData` records; ATK has no reader for the type),
  [docs/05](../docs/05-three-forge-model.md) (the USP UI map),
  [`community-tutorials.md`](../reference/community-tutorials.md) (unabsorbed UI threads).
- **Worked example:** `79779_-_UI_HDG_P12_Map`, the USP mod's icon.
- **Exercises:** find an item's `UI_` texture by its name pattern.
- **Blocked by:** **I3**. Outline only, beyond icons-as-textures.

## Part V — Gameplay as data

### 22. The DB container

- **Goals:** know the one entry and its 61,426 records; say why the patch copy is a full copy and
  how mods still stack; ship records, never a whole container; expect ATK's repack to store it raw.
- **Feeds:** [docs/14](../docs/14-ai-and-npc-behaviour.md) §1, §2 and §8,
  [`ai-db-records.md`](../reference/ai-db-records.md), [`db_inspect.py`](../tools/db_inspect.py),
  [`db_patch.py`](../tools/db_patch.py).
- **Worked example:** two DB mods live in one container on SylG5, and the 13.9 MB → 57.7 MB raw
  repack.
- **Exercises:** run `db_inspect.py` on a copy of the container. Count the types and confirm that
  `DBNpcHealth` is always 408 bytes.
- **Blocked by:** G1 (our first write test is staged, not run).

### 23. Reading records without a schema

- **Goals:** use fixed-size types and null variants to find fields; tell a bundle of handles from a
  block of numbers; resolve a handle.
- **Feeds:** [docs/14](../docs/14-ai-and-npc-behaviour.md) §3 and §5, [`hex-item-swaps.md`](../reference/hex-item-swaps.md).
- **Worked example:** sound detection, Default against NoDetection: 125 bytes differ, and the values
  come in runs (10 × 8, 25 × 7, 100 × 7). The Wolves and Vantage sight configs differ only in their
  ClassID.
- **Exercises:** diff two `DBSoldierVisualDetectionConfig` variants. Decide whether a record is
  numbers or references.
- **Blocked by:** none.

### 24. AI: perception, reaction and cheats

- **Goals:** trace a spawn descriptor to its soldier config to its cheat config; change one faction
  at one tier.
- **Feeds:** [docs/14](../docs/14-ai-and-npc-behaviour.md) §4, §9 and §10,
  [`ai-db-records.md`](../reference/ai-db-records.md).
- **Worked example:** what *Fear the Radio* really does; `DBAICheatConfig`'s omniscience profile.
- **Exercises:** follow one rifleman's chain on a copy of the container.
- **Blocked by:** G2 (most field meanings inferred).

### 25. Spawns, tiers, items and weapon stats

- **Goals:** find what a tier changes; swap a tool slot; know where weapon stats live.
- **Feeds:** [docs/14](../docs/14-ai-and-npc-behaviour.md) §5 and §7,
  [`hex-item-swaps.md`](../reference/hex-item-swaps.md), [`mod-catalog.md`](../examples/mod-catalog.md).
- **Worked example:** MK1, MK2 and MK3 swap four slots, and only `WeaponUsageData` changes values;
  spncryn's bandage-slot swap.
- **Exercises:** diff an `SC_TGT_*` MK1 against its MK3 on a copy. Re-point a `DBToolSetting` in a
  copy, without repacking.
- **Blocked by:** G3, G4, **G5**, G6. The stats section stays thin until G5 is worked.

## Part VI — Things that move

### 26. Bone physics: Reflex3

- **Goals:** read a Reflex3 record; reuse a vanilla chain recipe; generate a rig from a spec; check
  that a mesh's weights reach the driven bones.
- **Feeds:** [`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md),
  [`reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md),
  [`install-edit-classes.md`](../reference/install-edit-classes.md),
  [`examples/poncho-rig/`](../examples/poncho-rig/README.md).
- **Worked example:** the trench coat correction (it is cloth, not bones); samFisher as a
  deformation rig; the poncho rig built into it.
- **Exercises:** dump a vanilla hair rig's records from a copy. Rebuild the poncho rig in a scratch
  folder with the README's commands, which read two vanilla containers without unpacking, and
  compare your file's SHA-256 with the published one. The build is deterministic.
- **Blocked by:** **E2.** Hill, R1 and R2 are staged, not run, so this chapter teaches a rig nobody
  has seen move. It opens with that status, the way docs/11 opens with its banner.

### 27. Cloth I: the MotionCloth format

- **Goals:** walk `Cloth` → state → LOD → package → bodies → sections; find the tunables and every
  copy of them; tell a wearable cloth from a cinematic one.
- **Feeds:** [docs/11](../docs/11-cloth-and-physics.md), [`cloth-section-types.md`](../reference/cloth-section-types.md),
  [`motioncloth.py`](../tools/motioncloth.py), [`cloth_inspect.py`](../tools/cloth_inspect.py).
- **Worked example:** Walker's two cloths, the wearable and the cinematic; gravity stored four times
  in every body.
- **Exercises:** run `cloth_inspect.py` on a copy of the kilt cloth. Find both §4357 copies and both
  §4398 copies.
- **Blocked by:** **E1** (whether a cloth we write loads at all).

### 28. Cloth II: the render↔sim mapping and the rebind

- **Goals:** decode a mapping record; rebuild a render mesh from its cage; explain why a cloth
  "refuses to take on" a new mesh; write a new mapping.
- **Feeds:** [docs/11](../docs/11-cloth-and-physics.md), [`clothmap.py`](../tools/clothmap.py),
  [`clothbind.py`](../tools/clothbind.py), [`clothwrap.py`](../tools/clothwrap.py),
  [`project-goal.md`](project-goal.md).
- **Worked example:** Bodark's cloth is Ubisoft's own rebind of Blake's cage, and `clothbind.py`
  regenerates it (99.38 % of triangles). Wildlands' two ponchos carry GRB's cloth without the wrap
  (2026-10-08).
- **Exercises:** run `clothmap.py --mesh` on a copy and read the rebuild error. Regenerate Bodark
  from Blake with `clothbind.py` and compare the bytes.
- **Blocked by:** **E1.** STEP 1 and E1 are staged, not run. The chapter is the book's deepest and
  least verified, and it says so first.

### 29. Ragdolls, colliders and collision

- **Goals:** read a `LiteRagdoll`'s capsules; see how a cloth names its colliders; know what a
  `MeshShape`'s Havok blob holds and how it converts.
- **Feeds:** [`research-log.md`](research-log.md) (2026-09-16 night),
  [`resource-type-ids.md`](../reference/resource-type-ids.md),
  [`havok-meshshape.md`](../reference/havok-meshshape.md),
  [`notes-entities.md`](notes-entities.md#physics-shapes-and-collision-materials).
- **Worked example:** `TP_WalkerCoat_Ragdoll` as the coat's collider set; a Wildlands `MeshShape`
  converted to GRB's Havok version.
- **Exercises:** list the capsules in a copied cloth container. Round-trip a copied `MeshShape`
  through `havok_tag.py`.
- **Blocked by:** E3 (the ragdoll switch), E4 (no converted shape tested), E5.

### 30. Animation *(gap chapter)*

- **Goals (provisional):** find a clip; swap one by ID; read its tracks; pose a character.
- **Feeds:** [`hex-item-swaps.md`](../reference/hex-item-swaps.md#variant-c--re-identify-a-resource-animation-swaps),
  [`install-edit-classes.md`](../reference/install-edit-classes.md), [docs/15](../docs/15-runtime-and-photo-mode.md).
- **Worked example:** spncryn's animation re-ID swap; the death and hit bank inside
  `MIS_Y2E4_Katya_Maksimov`.
- **Exercises:** find the `Animation` type id's bytes, `7F 06 A3 0F`, in a copied container.
- **Blocked by:** **F1.** Outline only.

## Part VII — The world

### 31. Cells and streaming

- **Goals:** turn a world position into a cell number; tell the three streaming layers apart; follow
  a cell across the forges that share it.
- **Feeds:** [`research-log.md`](research-log.md) (2026-10-08 second), [`notes-entities.md`](notes-entities.md),
  [`forge-inventory.md`](../reference/forge-inventory.md).
- **Worked example:** GRB's 87,381-cell quadtree against Wildlands' 21,845; GRB moving every mesh out
  of its cells.
- **Exercises:** compute the leaf cell for a landmark's coordinates. List one cell's MultiForge pieces
  (read-only).
- **Blocked by:** H1 (MultiForge bookkeeping), A7.

### 32. Putting something into the world

- **Goals:** override a cell with every record it needs; add meshes as entries, never inline; give
  materials a TextureSet; register objects in the GridCell.
- **Feeds:** [`research-log.md`](research-log.md) (2026-10-10 third, fourth and fifth),
  [`notes-entities.md`](notes-entities.md), [`grw_entities.py`](../tools/grw_entities.py),
  [`grw_cell.py`](../tools/grw_cell.py), [`prefetch_write.py`](../tools/prefetch_write.py).
- **Worked example:** the W series as one story. W1 and W2a crashed, W2b played, W3 drew the statue,
  W5 hung on inline meshes, W6 rendered magenta, W6b rendered textured, and W7 loaded once a sound
  component had the right size.
- **Exercises:** read a cell's 145 record. On paper, list every entry and record a one-object
  override needs.
- **Blocked by:** D2 (unmapped components), H1, E4.

### 33. Terrain, light and weather

- **Goals:** read a `.tbf` height node; patch heights reversibly; know what lights hold; know what
  is still unknown (map overlay, navmesh, GI, weather).
- **Feeds:** [`notes-terrain-tbf.md`](notes-terrain-tbf.md), [`tbf_read.py`](../tools/tbf_read.py),
  [`notes-entities.md`](notes-entities.md), [`research-log.md`](research-log.md) (2026-10-10 ninth).
- **Worked example:** the shared height codec, Wildlands v14 against Breakpoint v16.
- **Exercises:** sample the height at a known landmark with `tbf_read.py`, on a copy of the
  terrain file.
- **Blocked by:** H3 (the patch is unapplied), H4, H5, H6, H7.

### 34. Case study: porting Bolivia

- **Goals:** see every layer of the book at work in one project, with its failures.
- **Feeds:** [`notes-entities.md`](notes-entities.md), [`notes-materials.md`](notes-materials.md),
  [`notes-id-collisions.md`](notes-id-collisions.md), [`notes-terrain-tbf.md`](notes-terrain-tbf.md),
  [`havok-meshshape.md`](../reference/havok-meshshape.md), [`research-log.md`](research-log.md)
  (2026-10-08 to 2026-10-10).
- **Worked example:** the whole port, layer by layer, from the "Where the port stands" table.
- **Exercises:** trace one W step's evidence back through the log. Readers who own Wildlands can run
  `grw_entities.py selftest` read-only.
- **Blocked by:** H1, H3, E4, H5, H6.

## Part VIII — The running game

### 35. The executable and runtime modding

- **Goals:** find the build string; explain why runtime tools match byte signatures and not
  addresses; know the photo-mode plan and its rules (solo play, patches in memory only, never on
  disk).
- **Feeds:** [docs/15](../docs/15-runtime-and-photo-mode.md),
  [docs/06](../docs/06-game-load-and-reassembly.md#how-grbexe-finds-forges-verified-from-the-executable-2026-10-04).
- **Worked example:** the static trace of the forge manager (2026-10-04).
- **Exercises:** find the build string in a copy of `GRB.exe`.
- **Blocked by:** J1, **J2** (nothing observed in a running game yet).

## Part IX — Your own tools

### 36. Reading ATK's source and writing a reader

- **Goals:** decompile ATK and read a `Read` method; write a container walker that ends on the last
  byte; prove a writer against vanilla, byte for byte.
- **Feeds:** [docs/04](../docs/04-anvil-toolkit.md), [`tools/README.md`](../tools/README.md),
  [`coverage-map.md`](coverage-map.md) (the class census).
- **Worked example:** `clothwrap.py` reproducing Ubisoft's containers byte for byte, 10 % raw rule
  included (2026-11-30). This chapter leads into the third horizon, the KB's own toolkit.
- **Exercises:** write a short container walker from docs/03 and check that it ends exactly on the
  last byte of a copied container.
- **Blocked by:** none.

## Appendices

- **A. Glossary:** [`reference/glossary.md`](../reference/glossary.md), as is.
- **B. Type ids:** [`resource-type-ids.md`](../reference/resource-type-ids.md), plus the type-census
  table once it exists.
- **C. Tools:** [`tools/README.md`](../tools/README.md), cut down to what the exercises use.
- **D. One-page safety checklist:** the notes below.
- **E. An in-game test template:** backup and hash, one change, a control, the launch log (read
  volume, working set, how far it got), restore and hash, a log entry. Chapter 10 teaches it.

---

## The three biggest gaps

1. **The deep chapters teach procedures nobody has seen work.** Reflex3 (26), cloth (27, 28) and
   DB writes (22 to 25) end in edits that are staged but not run: Hill, R1 and R2; STEP 1 and E1;
   lane 4's write test. The book's capstones wait on launches, not on writing.
2. **Animation (30) has no feed.** The format isn't decoded. ATK's reader exists but runs for no
   game. It also blocks photo-mode posing (lane 5, phases 3 and 4).
3. **Sound, icons and menus, and missions (16, 21, and the game's story layer) are only
   mentioned.** They are the layers a player notices most. The book's account of how the game
   plays stops at the AI database.

## Delivery, compared (not built)

| Option | For | Against |
| --- | --- | --- |
| **A `book/` folder of markdown** | No tooling at all. Same review and merge flow as the KB, and the link checker already covers it. | No search, no sidebar, no previous and next. GitHub's renderer is the only view, and there is no single printable document. |
| **mdBook on GitHub Pages** (MkDocs is the Python alternative) | The same markdown, under `book/src/`. `SUMMARY.md` is this outline's contents table. One GitHub Action builds a site with search, a sidebar and a print view that saves the whole book as a PDF. The repo already runs Actions. | One build step. mdBook publishes only `book/src/`, so links into `docs/` and `reference/` must be absolute GitHub URLs. GitHub's `> [!NOTE]` callouts need a preprocessor or plain blockquotes. Publishing the site is the maintainer's call. |
| **A PDF** (pandoc or LaTeX) | Offline, citable, fixed. | Stale on the first correction, and this KB corrects itself weekly. Diffs of it are unreadable. |

**Recommendation: mdBook built from a `book/` folder.** The chapters stay plain markdown, readable on
GitHub and checked by the same link checker. The site adds search and navigation, and its print view
gives a PDF whenever a frozen edition is wanted. The KB stays the source of truth: chapters teach and
link out, and they never copy a reference table they would then have to keep in sync.

## Teaching safety

These go in the book's front matter and again in appendix D. Chapter 1 teaches the first three.

1. **Back up before every write, yourself.** Copy the forge outside the game folder, check the copy's
   hash, and restore from it. ATK's `Backups\` keeps the *oldest* state it ever saw, so on a modded
   install restoring it wipes every mod. A backup left in the game folder under a `*_patch_*` name
   gets mounted as a live patch ([docs/06](../docs/06-game-load-and-reassembly.md)).
2. **Never repack a pre-update `Extracted\`.** An official update replaces the `_patch_01` forges. An
   unpack folder from before it still holds the old state, and repacking it puts that state back,
   reverting the update and dropping its new entries (SylDesk, 2026-10-09: 38 live entries missing,
   93 stale files). Run `forge_inspect.py <forge> --folder <unpack>` before and after every repack,
   and re-extract after every game update.
3. **Keep verified and inferred apart.** Use the four tags. Never let a paraphrase promote a claim.
   A chapter that teaches an untested procedure opens by saying so, as docs/11 does.
4. **Exercises run on copies,** with read-only tools. A step that writes a forge is marked ⚠️ and
   comes with its restore.
5. **Close the game before writing a forge,** and never write while GRB runs.
6. **Ship DB records, never a whole DB container.** A whole container replaces every other DB mod
   the reader has ([docs/14](../docs/14-ai-and-npc-behaviour.md) §8).
7. **Runtime work stays solo and in memory.** Never patch `GRB.exe` on disk
   ([docs/15](../docs/15-runtime-and-photo-mode.md)).
8. **Don't redistribute Ubisoft's files.** Exercises point at the reader's own install. The book
   quotes bytes, not assets.
9. **Every number carries its machine and date.** Counts from one install don't carry over to
   another.
