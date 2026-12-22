# Coverage map: what the KB knows, against what the game holds

*Written 2026-12-01.* This is the research backlog for a general "how GRB works" lane, the first
horizon of the KB's long-term arc. It lists the game's subsystems, says how far this KB has got
with each, and ranks the white space. The textbook outline, [`textbook-outline.md`](textbook-outline.md),
names the rows below that block each of its chapters.

**Sources.** Everything here comes from what the KB already holds:
[`resource-types.md`](../reference/resource-types.md),
[`resource-type-ids.md`](../reference/resource-type-ids.md),
[`forge-inventory.md`](../reference/forge-inventory.md), the 2026-09-16 nested-resource census and
the in-game entries of [`research-log.md`](research-log.md),
[`install-edit-classes.md`](../reference/install-edit-classes.md), and the forum inventory in
[`community-tutorials.md`](../reference/community-tutorials.md). A fresh decompile of ATK 1.3.1
supplied the class census below. No install was read and nothing was launched for this page. Every
count says which machine and date it comes from; counts don't carry over between SylDesk and SylG5
(see [`next-session.md`](next-session.md)).

## How to read a row

| Coverage | Means |
| --- | --- |
| **none** | The KB doesn't name it, or names it only in passing. |
| **mentioned** | Named, located or counted. No format or behaviour is written up. |
| **documented** | Format or behaviour is written up from bytes, ATK's source, the exe or practitioners, but has not been seen working in one of our own launches. |
| **verified in game** | The research log records one of our launches in which this behaved as the KB says. Only the claim that launch tested counts as verified, and the row names it. |

> **Proof of load is not "verified in game".** SylG5's install ran with about two hundred community
> mods, and [`install-edit-classes.md`](../reference/install-edit-classes.md) lists the resource types
> they changed. That proves the game accepts *some* edit of those types. It does not test any claim
> of ours, so those rows say **proof of load (SylG5)** and stay "documented".

The last column is always an **offline** step: no launch and no write to an install. Steps that read
a forge or folder inside an install (read-only) are marked *(install read)*. They need a window from
the hub's install lane. Everything else needs only the repo, the ATK decompile, Discord, or a copy
already staged outside the install. On SylDesk, three staged copies cover most of the gameplay rows:

- `D:\GRB_Backups\2026-11-30_lane4-omniscience\vanilla\` holds the post-update vanilla DB container.
- `D:\GRB_Backups\2026-10-09_pre-startworld\` holds the post-update vanilla `DataPC_patch_01.forge`
  and its entry 0x800 (`live_2048_Game Bootstrap Settings.data`).
- `D:\GRB_Backups\2026-10-10_bolivia-phaseA\` holds a Ghost Room forge. Check its hash against
  vanilla before treating it as one.

## What ATK 1.3.1 reads for GRB

> **Verified (decompiled 2026-12-01):** `ilspycmd -p` on SylDesk's `E:\Anvil Toolkit\AnvilToolkit.dll`
> (ATK 1.3.1, 896 source files). A script read `ScimitarClassRegistry` and each class's
> `SupportedGames` list.
>
> - The registry maps **322** type ids to classes. For 316 of them the id is `CRC32(class name)`.
> - **66** classes carry a `SupportedGames` gate. Only **12** of them include
>   `GhostReconBreakpoint`: `TextureMap`, `CompiledTextureMap`, `CompiledMip`, `Material`,
>   `TextureSet`, `Mesh`, `Skeleton`, `BuildTable`, `EntityBuilder`, `EntityGroupBuilder`,
>   `LocalizationPackage` and `Universe`.
> - **54** gates leave GRB out. Besides the cloth, soft-body and `LiteRagdoll` families the KB
>   already records, they include `LODSelector`, `HairMesh` (Unity and Syndicate only), `Animation`
>   and its `AnimTrack*` classes, `ConvexVerticesShape`, `TagRules`, `UniverseTagRules`,
>   `TagDictionnaries`, `UIInventoryItem`, `UIInventoryPage`, `InventoryItemSettings`,
>   `LineIdToSoundLengthPackage`, `FastTravelManager`, `EconomicSystemSettings`,
>   `MissionStateAICondition` and the `Spawn*Params` classes.
> - `Animation`, `ConvexVerticesShape` and `CustomActionPack` have an **empty** list, so their
>   readers throw for every game. `ConvexVerticesShape.Read` even has a GRB branch.
> - The other **256** classes have no gate. They are nested objects (dynamic properties, Reflex3
>   records, bones, sub-meshes), read only through a parent's reader. "No gate" does not mean "reads
>   GRB".
> - **What a gated type does in the GUI** (2026-12-03): `FileHandler.ProcessFile` reads the class's
>   `SupportedGames` by reflection before anything else. When the active game isn't in it, the file
>   goes to `HandleSchemaXML`, which, with no GRB schema, hands it to the Windows shell. So for GRB a
>   double-click on a `LODSelector`, `HairMesh`, `Cloth` or `Animation` opens no viewer and exports
>   nothing.
> - ATK embeds 14 `.schema` files but maps only ten games to them, AC1 through Syndicate
>   (`DataStorage.SchemaFileNames`). **GRB has neither a file nor a mapping**, and `LoadSchema`
>   leaves `ActiveSchema` null for it. So the schema-driven XML path (`HandleSchemaXML`) can't run
>   for GRB, and neither can the shader-graph exporter, which reads its graph through the schema.
>   Two GRB shader operators still ship as OSL snippets (`OSL_GhostReconBreakpoint_DynamicRamp`,
>   `…_FX_TimeSource`, loaded by `ShaderCustomOperator`).
>
> **Against the game:** the 2026-09-16 census (SylG5, modded, pre-update) found **1,852** resource
> type ids in GRB. ATK's own GRB file list (`Lists\GhostReconBreakpoint.gfl`, 1,053,342 resources,
> one per ID) holds exactly 1,852 too (2026-12-03). **31** of them are named from ATK's classes. ATK's 12 GRB readers cover the
> cosmetic core. Everything else on this page is decoded by this KB's own tools or not decoded at all.

---

## The map

**Tally:** 50 rows. 11 have at least one claim verified in game, 21 are documented, 17 are only
mentioned, and 1 is not covered at all.

### A. Containers, loading and identity

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| A1 | Forge archive and index | **verified in game** that ATK-repacked forges carrying our entries load, ATK's own index quirks included (2026-10-09 run 4; W2b and W3, 2026-10-10) | [docs/02](../docs/02-forge-file-format.md), [docs/06](../docs/06-game-load-and-reassembly.md), [`forge_inspect.py`](../tools/forge_inspect.py) | Nothing directly: it is the shipping box | A forge writer of our own (ATK writes every forge byte today) | Write a forge serializer and prove it byte-exact against ATK's repack of the same folder, on copies |
| A2 | `.data` containers and compression | **verified in game:** the files block's first size field must be `32768`; a 110 MB container rebuilt by our writer ran into the world (2026-10-09, four launches) | [docs/02](../docs/02-forge-file-format.md), [docs/03](../docs/03-data-and-resources.md), [resource-type-ids](../reference/resource-type-ids.md) | What a container holds; how it is compressed | Whether raw blocks load in every context (the 2026-07-02 crash is suspect); what the world-map tables' `k × u16` values mean | Compare the `k` values of world-map metadata rows with the cell dependency lists in the 145 records of the same cells *(install read, or a copied cell)* |
| A3 | Load order, patch slots and the MetaFile | **verified in game** for `_patch_01` overriding a base entry by ID (W2b, and every mod). The slot and priority rule is read statically from `GRB.exe` | [docs/05](../docs/05-three-forge-model.md), [docs/06](../docs/06-game-load-and-reassembly.md) | Ship a mod as its own `_patch_02` | `_patch_02` and above untested in game; tie order among the `_patch_01`s; the set-scoped lookups; which MetaFile fields the engine checks (community: CodeCL, DataCL, SoundCL) | Diff the GlobalMetaFile (ID 16) of every base and patch forge and sort the differing fields into "per family" and "per version" *(install read; 54 small sidecars)* |
| A4 | Prefetch table (ID 145) | **verified in game:** a world-cell override with no record of its own crashed the save load (W2a); with the base record copied in, it played (W2b) | [docs/06](../docs/06-game-load-and-reassembly.md), [`prefetch_inspect.py`](../tools/prefetch_inspect.py), [`prefetch_write.py`](../tools/prefetch_write.py), [grbmod-package-format](../reference/grbmod-package-format.md) | Make new entries stream | Records are trees (2026-10-10 fifth), but those whose tail has a middle byte of 2 don't parse: 281 of 1,421 in the MaungaNui patch, 1,000 of 67,336 in its base (SylDesk). What the 11-byte heads mean is open. Whether non-cell entries need a record | Decode the 281 failing records in the vanilla MaungaNui patch copy (`D:\GRB_Backups\2026-10-10_bolivia-world\`) |
| A5 | Forge shadow (one ID in two base forges) | **documented:** 44 of 56 cloths are shadowed (2026-07-03) | [docs/06](../docs/06-game-load-and-reassembly.md), [docs/11](../docs/11-cloth-and-physics.md) | Where an override has to go | Whether the shadow reaches meshes and definitions; which base copy the runtime reads | A base-against-base ID diff across all 27 forges with `forge_inspect.py` *(install read; parked lead 7 in next-session)* |
| A6 | Hashes, names and type ids | **documented**, verified offline | [resource-type-ids](../reference/resource-type-ids.md), [glossary](../reference/glossary.md), [docs/08](../docs/08-naming-conventions.md), [`atk_hashes.py`](../tools/atk_hashes.py) | Resolve and mint names | 339 of the 1,852 type ids have no name (SylG5 census) | CRC32 the unnamed ids against string candidates pulled from the exe and from component names *(needs the type census chip first, then offline)* |
| A7 | IDs, minting and collisions | **documented.** The re-ID rules were exercised in the W5–W7 launches | [docs/03](../docs/03-data-and-resources.md), [docs/08](../docs/08-naming-conventions.md), [notes-id-collisions](notes-id-collisions.md), [`grw_reid.py`](../tools/grw_reid.py) | Add content without colliding with Ubisoft's IDs | Whether the engine keys inner objects globally: one `LODSelector` ClassID has copies in 148 world containers (inferred risk, 2026-10-10 fourth) | Count ClassIDs held by more than one container with differing bytes *(install read; the census walk already does it)* |

### B. Geometry and rigging

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| B1 | Meshes and vertex formats | **verified in game** for new mesh entries written by `grw2grb.py`: Wildlands meshes render (W3, W6b, W7). The ATK GLB-import path is proven by community mods, not by our launches | [docs/10](../docs/10-meshes-and-skeletons.md), [docs/13](../docs/13-blender-for-grb.md), [`grw2grb.py`](../tools/grw2grb.py), [`atk_bridge.py`](../tools/atk_bridge.py) | Shape, UVs, vertex colour, weights | `Joint8` meshes; the *Replace* that resets `Scale` to 1 (field-reported); the "Is Hideable" flag | Absorb Fulc's "Is Hideable" thread and find that flag's bytes in a vanilla `Mesh` (Discord, then a copied mesh) |
| B2 | Skeletons and skinning | **documented.** Proof of load (SylG5: 124 vanilla rigs overridden with moved bones). Our bone writer matches ATK's byte for byte (2026-09-21), but no skeleton of ours has run (Hill and R1 staged) | [docs/10](../docs/10-meshes-and-skeletons.md), [skeleton-reflex3-physics](../reference/skeleton-reflex3-physics.md), [`skeleton_bones.py`](../tools/skeleton_bones.py), [`rig_census.py`](../tools/rig_census.py), [grb-bone-names.tsv](../reference/grb-bone-names.tsv) | Add or move bones; re-point a rig | Bind-pose rules for new bones; bone hashes no dictionary names | CRC32 candidate names built from the `rfx_*` and side/index patterns against the unnamed bone hashes (offline) |
| B3 | LOD selection (`LODSelector`) | **documented** in part: the GRB layout is twin-validated in `grw_entities.py` (239 twins). **Verified in game** for one claim: pointing a tent's LOD0, and the prop set's direct reference, at a new mesh with a 5000 m reach drew the new mesh (W3). Which of the two edits did it was not isolated | [notes-entities](notes-entities.md#lodselector), [docs/08](../docs/08-naming-conventions.md), [docs/10](../docs/10-meshes-and-skeletons.md) | Pop-in distances; which mesh each LOD draws | ATK has no GRB reader for it (gated, above); the KB has no page on it | Write a `reference/lodselector.md` from `grw_entities.py`'s layout, checked on one item LODSelector from a staged copy (offline) |
| B4 | Heads, hair and faces | **mentioned:** naming and the `For…` headgear variants; `HairMesh` and `FacialSolverData` are only named | [docs/08](../docs/08-naming-conventions.md), [resource-types](../reference/resource-types.md), [mod-anatomy](../reference/mod-anatomy.md) | Faces, hair, makeup, tattoos | What `FacialSolverData` drives. *(`HairMesh` is settled: ATK's GRB file list holds none of its 1,053,342 resources, and ATK's `HairMesh` support is Unity and Syndicate only; 2026-12-03)* | Absorb KrautFritz's hair-colour thread (`Buyer.data` dynamic properties) and kong5517's tattoo lookup (Discord) |

### C. Surfaces

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| C1 | Textures and mips | **verified in game:** Wildlands `TextureMap`s and `CompiledMip`s render as new entries (W3, W6b). Proof of load (SylG5: 5,446 `TextureMap`s added) | [docs/09](../docs/09-textures.md), [docs/08](../docs/08-naming-conventions.md) | Retextures, camo, patches, icons | `TextureMapArray` and `TextureMapSpec` are seen, not read; `TextureDataScaleSettings` is gated off in ATK | Read one `TextureMapSpec` (the photo-mode tab icons, [docs/15](../docs/15-runtime-and-photo-mode.md)) against `TextureMap`'s reader, on a copy |
| C2 | Materials and TextureSets | **verified in game:** a material on `SHD_BAS_DielectricMetallic_v2_TEMP` needs a `TextureSet` or it renders magenta (W6 to W6b) | [notes-materials](notes-materials.md), [docs/09](../docs/09-textures.md), [docs/16](../docs/16-gear-colour-camo-and-dirt.md), [`grw_materials.py`](../tools/grw_materials.py) | Shader parameters, texture slots | Parameter names per template; the `Mask1Map` colour channels (field-reported) | Tabulate parameter hashes per template from `grw_materials.py templates` and resolve them against ATK's dictionary (offline) |
| C3 | Shaders and material templates | **mentioned:** templates appear as conversion targets; the `_dx11`/`_vulkan` forges hold 279 containers and 395 resources together with the Ghost Room forges (SylG5 census) | [notes-materials](notes-materials.md), [forge-inventory](../reference/forge-inventory.md), [research-log](research-log.md) (2026-09-16 night) | New looks; template choice | What a `MaterialTemplate` holds; what the backend forges hold; ATK ships two GRB shader operators as OSL, but its shader-graph exporter needs a schema GRB lacks | Type histogram of `DataPC_dx11.forge` and `DataPC_vulkan.forge` with `forge_inspect.py` *(install read; 30.6 MB and 116.9 MB)* |
| C4 | Gear colour, camo and dirt | **documented** (field-reported; the CRC32s verified) | [docs/16](../docs/16-gear-colour-camo-and-dirt.md), [buildtable-xml](../reference/buildtable-xml.md) | Solid colours, camo channels, dirt | Practitioners disagree on how dirt works | Lane 1's check 4: diff the three colour streams of a LOD0 before and after an ATK export and re-import, on copies ([next-session](next-session.md), lane 1) |

### D. Assembly

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| D1 | BuildTables | **documented.** ATK's XML round trip is byte-exact (2026-09-17). Proof of load (SylG5: 1,819 added, 239 modified) | [docs/03](../docs/03-data-and-resources.md), [buildtable-xml](../reference/buildtable-xml.md), [mod-anatomy](../reference/mod-anatomy.md), [weapon-attachments](../reference/weapon-attachments.md) | What an item is built from; slot moves; skeleton and cloth rows | Tag rules (`TagRules` is gated off in ATK); the other BuildTable kinds | Absorb Shadow Slayer's `LoadOut_Vest` thread (Discord). *(Seven's "missing arms" is done: [arms-and-tops](../reference/arms-and-tops.md).)* |
| D2 | Entities, components and builders | **verified in game:** converted Entities, EntityGroups (after the `SoundAmbienceStamperComponent` fix) and GridCell registration load and render (W6, W7) | [notes-entities](notes-entities.md), [`grw_entities.py`](../tools/grw_entities.py) | Place, add or remove objects and their components | About 15 component types per vehicle; the FX, sound, Houdini-instancer and GI-volume components have no layout | Map the most common unmapped GRB component from GRB-only samples, as was done for `PropsPropertiesComponent` *(install read)* |
| D3 | Character templates (`PLAYER_`, `TEAMMATE_Template`) | **documented** | [mod-anatomy](../reference/mod-anatomy.md), [docs/07](../docs/07-modding-workflow.md), [research-log](research-log.md) (2026-09-09 third) | Heads, outfits and slots for the player and teammates. Which lists each slot draws from: [gear-selection](../reference/gear-selection.md) (app-reported) | How the engine follows a CFG's switch at runtime | Confirm those lists from bytes: export `TEAMMATE_Template`'s slot tables with `atk_bridge.py --xml` from the `DataPC_patch_01` backup on `D:`, and list which tables each slot can draw from |
| D4 | Weapons and attachments (assembly) | **documented** (field-reported, plus bytes) | [weapon-attachments](../reference/weapon-attachments.md), [hex-item-swaps](../reference/hex-item-swaps.md), [USP case study](../examples/case-study-usp-tactical.md) | Scopes, lasers, triggers, parts | Lane 1's offline checks 1 and 3 (check 6 done 2026-12-03: 2,430 `CompatibleAttachmentSet`s, 9 per weapon, position = category; see [weapon-stats](../reference/weapon-stats.md)) | Lane 1's check 3: resolve `1377104419531`, the mesh jur3uk's reticle fix points at, against `DataPC.forge` |

### E. Physics

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| E1 | Cloth (MotionCloth) | **documented:** decoded (2026-09-18), encoded (2026-11-29), writer byte-exact on vanilla (2026-11-30). Our 2026-07 cloth launches were null and are confounded (the shadow, the header bug, single-copy gravity) | [docs/11](../docs/11-cloth-and-physics.md), [cloth-section-types](../reference/cloth-section-types.md), [project-goal](project-goal.md), [`clothbind.py`](../tools/clothbind.py) | Rebind a cloth to a new mesh; tune it; paint it | Does a cloth we write load (STEP 1)? Does our mapping drive the mesh (E1)? | Lane 2A: staged, waiting on launches, not white space |
| E2 | Reflex3 bone physics | **documented:** decoded, writer byte-exact, chain templates, poncho rig generated. Proof of load (SylG5: *Sling Positions* carries blobs byte for byte). A published mod edits a blob (*SCUBA CoD*, community) | [skeleton-reflex3-physics](../reference/skeleton-reflex3-physics.md), [reflex3-chain-templates](../reference/reflex3-chain-templates.md), [poncho rig](../examples/poncho-rig/README.md) | Swing, stiffness, new chains | Does the runtime accept a blob we compiled (Hill, R1, R2)? | Lane 2B: staged, waiting on launches |
| E3 | Ragdolls and damage capsules | **documented:** 88 `LiteRagdoll`s and `GR_MaleAverage` decoded from bytes (SylG5 census) | [research-log](research-log.md) (2026-09-16 night), [resource-type-ids](../reference/resource-type-ids.md), [next-session](next-session.md) (parked leads) | Hit zones, cloth colliders, death behaviour | What picks a death clip over the ragdoll; the four capsule class names | Decode `GR_MaleAverage`'s `RagdollMotorParameters` against the `RagdollBoneProperty_*` strings in `GRB.exe` *(install read: the exe)* |
| E4 | Collision shapes (`MeshShape`, Havok) | **documented:** Havok 2016.1 to 2018.2 converter; the tree codec is unchanged. Not run in game (the W launches stripped physics) | [havok-meshshape](../reference/havok-meshshape.md), [notes-entities](notes-entities.md#physics-shapes-and-collision-materials), [`havok_tag.py`](../tools/havok_tag.py) | Collision for new objects | Whether a converted shape collides; `BoxShape`, `CylinderShape`, `ConvexVerticesShape` | Lane 6: the collision build (`w9c`) is staged |
| E5 | Rigid bodies and destruction | **mentioned:** `RigidBodyComponent`, `Inert`, `MergedPhysics` and `GameplayDestructible` were stripped from the port | [notes-entities](notes-entities.md), [research-log](research-log.md) (2026-10-10 fifth) | Breakable and physics props | Layouts; how debris spawns | Map `cGameplayDestructibleComponent` from GRB samples *(install read)* |

### F. Animation and cinematics

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | Animation clips | **mentioned:** the type id; 1,564 first-position clips; a death and hit bank inside `MIS_Y2E4_Katya_Maksimov` (all SylG5); 22 clips modified in place and 38 added by mods (SylG5); a hex re-ID swap | [hex-item-swaps](../reference/hex-item-swaps.md#variant-c--re-identify-a-resource-animation-swaps), [install-edit-classes](../reference/install-edit-classes.md), [docs/15](../docs/15-runtime-and-photo-mode.md) | Emotes, idles, poses for photo mode, weapon handling | The format. ATK 1.3.1 has a full `Animation` reader with XML export, but its game list is empty, so it runs for no game | Hold ATK's `Animation.Read` and `AnimTrackData` against one GRB clip's bytes from a copied container (decompile plus one copy) |
| F2 | Cinematics | **mentioned:** cinematic (`CIN`) cloth bodies; `KinoGraphData` and `KinoExternalResourceHolder` added by mods (SylG5) | [docs/11](../docs/11-cloth-and-physics.md), [install-edit-classes](../reference/install-edit-classes.md) | Cutscene outfits and staging | Everything | Count the `Kino*` types and the containers they sit in *(install read)* |

### G. Gameplay data

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| G1 | The DB container | **documented.** Proof of load (SylG5's played install, with two DB mods in a raw ATK-repacked container). Our first write test is staged (lane 4) | [docs/14](../docs/14-ai-and-npc-behaviour.md), [ai-db-records](../reference/ai-db-records.md), [`db_inspect.py`](../tools/db_inspect.py), [`db_patch.py`](../tools/db_patch.py) | Any gameplay record | Records that change size: none of ours yet, but they load. *Fear the Radio*'s `CallPMC` grew 54 → 224 B and runs on SylG5 (proof of load), and Tenebrae's scope add, a 9-byte Handle inserted into a weapon's DB entry, is field-proven ([install-edit-classes](../reference/install-edit-classes.md), corrected 2026-12-01 second) | Lane 4: staged, waiting on a launch |
| G2 | AI perception, behaviour and cheats | **documented**; field meanings partly inferred | [docs/14](../docs/14-ai-and-npc-behaviour.md) §3–§10, [ai-db-records](../reference/ai-db-records.md) | Sight, hearing, aggression and cheats, per faction and tier | The seven sound bands; most behaviour fields | `db_inspect.py --diff` each behaviour type against its `_No*` null variant on the staged DB copy |
| G3 | Spawns, waves and tiers | **documented**; the data side was answered 2026-11-30 | [docs/14](../docs/14-ai-and-npc-behaviour.md) §5, §7, §10 | Who shows up, how many, how hard | What the engine reads the @25 int for; the `WeaponUsageData` field names | Diff the `WeaponUsageData_*_Marks1/2/3` triples across weapon classes and name fields by their value patterns (staged DB copy) |
| G4 | Items, unlocks, loot and economy | **mentioned:** the hex item swaps; the unlock, health and credit mods | [hex-item-swaps](../reference/hex-item-swaps.md), [resource-types](../reference/resource-types.md), [mod-catalog](../examples/mod-catalog.md) | The item wheel, class tools, unlocks, prices, drops | The `DBUnlockable*` layouts; loot tables; the store | List every `DBUnlock*`, `DBLoot*`, `Shop*` and `Store*` type with its size and fixed-size flag (staged DB copy) |
| G5 | Weapon and ballistics stats | **documented** (2026-12-03): `GR_WeaponDBEntry` field-mapped from bytes, with internal names from Tenebrae's ATK XML resolved through ATK's hash list (158 of 171). Fire rate, damage and its PvP/raid/FFA overrides, ranges, muzzle velocity, reload, gunsmith bars, calibre, magazines, triggers. `GR_BulletDBEntry` turns out to be tracer and casing FX. Effects are field-reported; none tested in our own launch | [weapon-stats](../reference/weapon-stats.md), [hex-item-swaps](../reference/hex-item-swaps.md), [install-edit-classes](../reference/install-edit-classes.md) | Damage, recoil, fire rate, bullet type, weapon colour | Do the plain (non-`_Pivot`) copies do anything? Weapon vs magazine capacity; launcher damage (`GR_DBExplosionParams`); the recoil-pattern and spread records | Map `GR_WeaponRecoilPatternDBEntry` and `GR_WeaponSpreadDBEntry` (99 B, fixed) with `db_inspect.py --diff` (staged DB copy) |
| G6 | Player and difficulty | **mentioned:** `DBPlayerHealth_Default`, edited by *4HealthBars* | [mod-catalog](../examples/mod-catalog.md), [install-edit-classes](../reference/install-edit-classes.md) | Health, regeneration, difficulty | Everything | Diff the `DBPlayerHealth_*` variants (staged DB copy) |
| G7 | Global settings and registries | **mentioned:** entry 0x800, `Game Bootstrap Settings`, a 55,020-resource container (SylDesk) that names the start world and holds tool settings and sound ambiences. ATK reads `Universe` for GRB (a list of component handles); the KB has never opened one | [glossary](../reference/glossary.md), [resource-types](../reference/resource-types.md), [research-log](research-log.md) (2026-10-09 third) | Global defaults | What `Universe` lists; the type make-up of 0x800 | Type histogram of `live_2048_Game Bootstrap Settings.data` (staged copy), then find `Universe` (type id `2554550883`) in the `D:` backup and export it with `atk_bridge.py --xml` |

### H. The world

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | World grid, cells and streaming | **verified in game:** a cell override with its prefetch record (W2b) and a transplanted Wildlands cell (W7) load and play | [research-log](research-log.md) (2026-10-08 second, 2026-10-10 fourth and fifth), [notes-entities](notes-entities.md) | Place, move or remove world objects | MultiForge bookkeeping beyond what W7 needed; the long-range layer | Lane 6: W8 to block9t built offline, staged |
| H2 | Start world | **verified in game** for one claim: entry 0x800's first field is read at boot, and pointed at the Ghost Room the boot load stalls at 34 % (2026-10-10). The Ghost Room is read at boot, but the menus are not drawn from its cells | [research-log](research-log.md) (2026-10-09 third and fourth, 2026-10-10, 2026-10-10 third) | Boot into another world | A world that loads; where the menu scene comes from | Check whether `TGT_PhotomatonWorld` lives inside a container, on the `D:` backup (the open item from 2026-10-10) |
| H3 | Terrain | **documented:** the `.tbf` height codec verified offline (600 GRW and 150 GRB nodes); a reversible height patch is built, not applied | [notes-terrain-tbf](notes-terrain-tbf.md), [`tbf_read.py`](../tools/tbf_read.py), [`tbf_patch.py`](../tools/tbf_patch.py), [`terrain_material.py`](../tools/terrain_material.py) | Ground height, terrain materials | v16's BC1 and BC7 maps; v14's image predictor | Lane 6: the terrain block is staged |
| H4 | World map files (`.wmap`, `.wmp2`) | **mentioned:** headers only | [research-log](research-log.md) (2026-10-08 second), [forge-inventory](../reference/forge-inventory.md) | The in-game map image | The chunk codec | Try LZ4, zstd, the LZO variants and Oodle's other decoders on a few chunks copied out of `tgt.wmp2` *(install read, a few MB)* |
| H5 | Navmesh | **mentioned:** one `PilotNavMeshResource` per cell; the header shape | [research-log](research-log.md) (2026-10-10 ninth) | AI paths | The Pilot format | Compare the headers of 20 cells' Pilot resources with their cell numbers and sizes *(install read)* |
| H6 | Lights and GI | **documented** for lights (Spot, Omni and Area layouts twin-validated). GI is **mentioned** (`GIDyn_N` in the short-range layer) | [notes-entities](notes-entities.md), [research-log](research-log.md) (2026-10-10 ninth) | Light placement, colour and strength | GI formats | Lights: lane 6. GI: list `GIDyn` sizes per cell *(install read)* |
| H7 | Weather, time of day and seasons | **mentioned:** a `Season` resource in Bootstrap and in the Ghost Room; photo mode's "World Settings" tab | [research-log](research-log.md) (2026-10-08 second, 2026-10-10 second), [docs/15](../docs/15-runtime-and-photo-mode.md) | Weather, sky, time | Everything | Walk the Ghost Room copy's `Season` resource and resolve its handles (staged copy, 229 KB forge) |
| H8 | FX and particles | **mentioned:** `GFX_*` and `FX_*` records in the DB; `FXComponent` and `WorldParticlesEmitterComponent` block the converter | [docs/14](../docs/14-ai-and-npc-behaviour.md) §1, [notes-entities](notes-entities.md) | Tracers, muzzle flash, smoke | Everything | Absorb Deef's two tracer and smoke threads, then list the FX record types in the staged DB copy |
| H9 | Vehicles | **mentioned:** 13 vehicle twins each need about 15 unmapped component types; the corpus's vehicle mods are cosmetic | [notes-entities](notes-entities.md), [mod-catalog](../examples/mod-catalog.md) | Handling, speed, seats, looks | Everything beyond looks | List the drive-physics component types on one car entity, with their sizes *(install read)* |

### I. Story, text, UI and audio

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| I1 | Missions, quests and dialogue | **mentioned:** name prefixes (`RA01_`, `MQ_ACT…`, `milM_Act_`); 1,557 `[MVET]`/`[VECN] AI_*` records; `DIA_*` records; quest plumbing in the DB | [docs/08](../docs/08-naming-conventions.md), [docs/14](../docs/14-ai-and-npc-behaviour.md) §1 and §7, [install-edit-classes](../reference/install-edit-classes.md) | Mission logic, rewards, dialogue triggers | Where mission logic lives: DB records, another resource family, or code. ATK's `MissionStateAICondition` is gated off | Group the DB's records by name prefix and type id to find the mission families and their sizes (staged DB copy) |
| I2 | Localisation | **documented** (the community procedure; ATK's XML round trip) | [docs/12](../docs/12-localization-and-text.md) | Any visible text | What the suffixes mean (`_E015`, `_1L2`…); which container wins when two hold one String ID | List String IDs shared between the seven English (US) containers *(install read)* |
| I3 | UI, HUD and menus | **mentioned:** `UI_*` textures; the UI widgets are **`PhoenixData`** records (`#3683486083`, named by CRC32, 2026-12-01 second): 4,907 in base `DataPC_extra` and 68 in its post-update patch (SylDesk), photo mode's among them; `DBGhostRoom`'s UI slots. ATK has no `PhoenixData` class, and its `UIInventory*` readers are gated off | [docs/15](../docs/15-runtime-and-photo-mode.md), [docs/05](../docs/05-three-forge-model.md), [research-log](research-log.md) (2026-10-10 third, 2026-12-01 second, 2026-12-03), [community-tutorials](../reference/community-tutorials.md) | Icons, menu backgrounds, loading screens, HUD | `PhoenixData`'s format; where the menu scene comes from | Absorb the UI threads (𝕸𝕬𝕿, ED.GRT, Dyzdar, Appa), then diff `PhotoModeDescription`'s base and patch copies, which Ubisoft overrode, as a first `PhoenixData` layout (Discord, then a staged copy) |
| I4 | Audio | **mentioned:** a `sounddata\` folder; ambience IDs resolve by ID, and W7 loaded with GRB's 57-byte `SoundAmbienceStamperComponent`; forum threads on `.pck`/`.wem` replacement and on DB sound swaps (unabsorbed) | [resource-types](../reference/resource-types.md) (Audio), [research-log](research-log.md) (2026-10-10 ninth), [community-tutorials](../reference/community-tutorials.md) (inventory) | Weapon sounds, music, voice, ambience | The bank format; how a sound is named and found. *Inferred from the thread titles alone:* Wwise (`.pck` packages, `.wem` media) | List `sounddata\` by extension and size *(install read; a folder listing)*, then absorb the three sound threads |

### J. Runtime and the executable

| # | Subsystem | Coverage | Where | A modder could change | Open | First offline step |
| --- | --- | --- | --- | --- | --- | --- |
| J1 | The executable, read statically | **documented:** forge discovery traced in code (2026-10-04); the build string | [docs/06](../docs/06-game-load-and-reassembly.md#how-grbexe-finds-forges-verified-from-the-executable-2026-10-04), [docs/15](../docs/15-runtime-and-photo-mode.md) | Nothing on disk; runtime patches stay in memory | The order forge sets are opened in; `workingdir`; DLC gating | Trace the set open order in the forge manager *(install read: the exe)* |
| J2 | Runtime memory and photo mode | **documented** as a plan; first live reads 2026-12-03: the running exe's build string and the kilt's cloth particle buffer ([notes](notes-harness-memory.md)) | [docs/15](../docs/15-runtime-and-photo-mode.md) | Camera, time, posing | Phase 0, the recon | Lane 5: needs a launch |
| J3 | Saves and profile | **none** | — | Loadouts, progression | Everything | Find the save folder and read one save's header from a copy (a local read outside the install) |
| J4 | Livepatch and DLC routes | **documented** statically: the livepatch manifest deletes forges it doesn't name; `dlc_*` folders are enumerated | [docs/06](../docs/06-game-load-and-reassembly.md) | Livepatch is not a mod slot; the DLC route is unknown | DLC gating | Trace the "Downloadable content %ls corrupted" check in the exe *(install read: the exe)* |

Mod packaging and managers ([`grbmod-package-format.md`](../reference/grbmod-package-format.md),
[`mod-anatomy.md`](../reference/mod-anatomy.md)) are documented too. They are how mods travel rather
than a subsystem of the game, so they have no row.

---

## Ranking the white space

The ranking covers rows at **none** or **mentioned**, plus two documented rows with a large hole
(B3, G7). Rows inside an active lane (E1, E2, E4, G1, H1, H3) are not white space: they wait on
launches.

- **Modding value** comes from what the community asks for (the forum inventory's topics and the mod
  corpus) and from how many chapters of the textbook a row blocks.
- **First-step cost** is *cheap* when the step needs only the repo, Discord or a staged copy, *medium*
  when it needs an install read, and *costly* when it needs a new decode before anything shows.

**One infrastructure chip comes first.** Publish the 2026-09-16 type census as a reference table: each
of the 1,852 type ids with its name, count, forge family, first-position count and ATK class. The
walk exists, but its output stayed in a session scratch. It needs one install read. After it, every
"mentioned" row here can say how big its subsystem is, and A6 can start.

| Rank | Row | Value | First step | Why now |
| ---: | --- | --- | --- | --- |
| 1 | **G5** weapon and ballistics stats | high: seven forum threads, the most-asked gameplay edit | cheap | **Done 2026-12-03:** [weapon-stats](../reference/weapon-stats.md). What's left is the recoil and spread records (see the G5 row) |
| 2 | **I4** audio | high: three forum threads; sound swaps are a common ask | cheap | The KB has nothing. One folder listing says what the format is |
| 3 | **I3** UI, HUD and menus | high: four UI threads, plus loading screens | cheap | Every new item needs an icon (the USP mod ships one). The widget type is named (`PhoenixData`); its format is what's open |
| 4 | **F1** animation | high: emotes, photo-mode posing (lane 5 phase 3), the ragdoll question | cheap to medium | ATK's decoder already exists. Only its game list is empty |
| 5 | **G7** global settings and `Universe` | high for this lane: *inferred* to be a game-made index of global components | cheap (0x800 copy), then medium | It could name subsystems this map doesn't know exist |
| 6 | **B3** LOD selection | medium to high: every item and every world object | cheap | The layout is known and twin-validated, but no page explains it |
| 7 | **H8** FX and particles | medium: tracer and smoke mods exist | cheap | Two threads and a type list |
| 8 | **I1** missions, quests and dialogue | high, but deep | cheap census, costly decode | The census says whether missions are data at all |
| 9 | **G4** items, unlocks, loot and economy | medium to high | cheap | Same tool, same staged copy as G5 |
| 10 | **H7** weather, time of day and seasons | medium (photo-mode phase 5, visuals) | cheap | One small resource in a staged forge |
| 11 | **C3** shaders and templates | medium | medium | Two small forges to histogram |
| 12 | **B4** heads, hair and faces | high in the corpus, but ATK already serves the cosmetic path | cheap (Discord) | The two threads show how hair and tattoos are really modded (the `HairMesh` question is settled: none in GRB, 2026-12-03) |
| 13 | **E3** ragdoll switch | medium (a standing community question) | medium | The exe's strings name the parameters |
| 14 | **H9** vehicles | medium | medium, then costly | About 15 component layouts per vehicle |
| 15 | **J3** saves | low to medium | cheap | Nothing is known yet |
| — | H4 world map, H5 navmesh, H6 GI, F2 cinematics, E5 destruction | low for most modders | medium to costly | Lane 6 needs some of these; keep them there |

## For the hub: pages the decompile contradicted (all three fixed 2026-12-03)

This session wrote new files only, so these went to whoever next edited the pages. All three were
re-checked against ATK 1.3.1 and fixed on 2026-12-03 (research log, the 2026-12-03 (second) entry):

1. ~~[`resource-types.md`](../reference/resource-types.md) marks `LODSelector` "✅ (Anvil-wide)" and
   `HairMesh` "✅" in its GRB column.~~ Both rows now say ATK gates them away from GRB. ATK's own GRB
   file list holds no `HairMesh` and 23,462 `LODSelector`s.
2. ~~[`docs/11`](../docs/11-cloth-and-physics.md) says the schema-driven XML path is "not confirmed to
   work for GRB `Cloth`".~~ It now says the path cannot run for GRB: ATK has no GRB schema, and
   without one `HandleSchemaXML` hands the file to Windows.
3. ~~[`docs/15`](../docs/15-runtime-and-photo-mode.md) says "ATK's source is where to start" for the
   `Animation` format.~~ It now says ATK does not read GRB animations: the reader's game list is
   empty, and the GUI hands any `Animation` to Windows.
