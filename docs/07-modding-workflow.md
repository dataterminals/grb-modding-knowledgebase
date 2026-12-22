# 07 — The end-to-end modding workflow

This is the practical loop a GRB modder runs: from an idea in Blender to patch forges in the game directory. It ties together the concepts from docs 02–06. Steps that mutate real game data carry a ⚠️.

> **Golden rule:** never repack or overwrite a forge without a backup. Copy the forge yourself and hash-check the copy before any ⚠️ step. ATK's `Backups\` is not a restore point on a modded install: it keeps the oldest state it ever saw (see *Backups* in step 4).

## Overview

```
 (1) AUTHOR            (2) EXPORT            (3) IMPORT                (4) REPACK            (5) LIVE
 Blender model    →    glTF/GLB + DDS   →   import into the forge →  repack the forge   →  already in your
 / texture edit        (standard formats)    via ATK (replace/add)    in place via ATK      GRB install
```

## 1. Author the asset (Blender)

Cosmetic mods start in **Blender**: model a new mesh, or edit an existing one exported from the game, and/or paint textures. Reference assets come *out of the game first* — you unpack a forge, find the original mesh/texture, export it, and use it as the basis so your replacement matches the game's scale, UVs, and rigging.

Key constraints to respect (because the engine and ATK enforce them):
- **Vertex data**: meshes need correct normals/tangents/binormals and UVs. ATK recalculates tangents/binormals on glTF import and warns on missing UVs/vertex colors, but clean Blender data avoids surprises.
- **Skinning**: skinned meshes must weight to the correct **skeleton/bones**; ATK enforces per-primitive bone limits and removes unused bones on GRB import.
- **LODs**: the game expects multiple levels of detail (`LOD0` highest → `LOD4` lowest on most worn gear; some items stop at `LOD3`). See [`10-meshes-and-skeletons.md`](10-meshes-and-skeletons.md).
- **Vertex colors**: GRB uses them; Blender's two color-naming schemes are both handled by ATK, but be deliberate about them.

## 2. Export to interchange formats

- **Meshes → glTF / GLB.** GLB is ATK's default mesh format. This is the Blender↔ATK bridge (via SharpGLTF). Export with the conventions ATK expects (application-specific vertex-color accessor names for best round-tripping — ATK handles this on its side).
- **Textures → DDS (recommended) / PNG / TGA / JPG.** DDS is preferred because it gives explicit control over **pixel format**, **mips**, and **gamma** (see [`09-textures.md`](09-textures.md)). ATK will accept any image format and can generate mips on import, but DDS is the controlled path.

## 3. Import into the forge ⚠️

Import your authored asset into the game's data via ATK. Mechanically:

1. **Unpack** the relevant base/working forge in ATK (or work in an existing unpacked mod folder).
2. Find the target resource by name/ID in the Game Explorer.
3. **Replace** it: double-click a texture to open the Texture Viewer and *Replace*, or drag-and-drop the new file onto the entry; for meshes, use the **Mesh Viewer** to import the GLB (it can replace a mesh with a matching ID, or load a standalone GLB).
4. For new content, **mint IDs** (Hash Converter) and create the entries; generate/patch the **BuildTable** so the game knows how to assemble your asset. The Mesh Viewer can export a BuildTable from a scene/mesh/skeleton. To edit one by hand, double-click it in ATK to get an XML export and right-click → **Compile** to go back — the format, and the standard "move a mod to another gear slot" copy-paste, are documented in [`../reference/buildtable-xml.md`](../reference/buildtable-xml.md).
5. Keep the three layers consistent (item / gunsmith / resources) — see [`05-three-forge-model.md`](05-three-forge-model.md).

> **Why it's more than a copy:** the raw Blender output isn't game data; ATK *converts and embeds* it — quantizing vertices into the game's vertex format, packing the DDS into a TextureMap with the right header/mips/gamma, and writing it into the container with a file ID. That conversion-and-embedding is what "import" means here.

## 4. Repack ⚠️

Repack the unpacked folder back into its `.forge` — **in your actual game install**. In the normal workflow ATK is pointed straight at the GRB install and rewrites the forge *in place*, so for your own machine repacking **is** installing (see step 5). Notes for GRB:
- **Keep `EnableCompression` ON.** Compressed is the vanilla-like, safe choice. A 2026-07-02 cloth test reported raw blocks crashing/hanging the game at load; that result is suspect since 2026-10-09 (its writer may also have had the container-header bug), and ATK's own container repack writes the DB container raw (about 44 MB larger) on an install that plays (SylG5); see [`02-forge-file-format.md`](02-forge-file-format.md). (Historical note: ATK once serialized GRB data uncompressed by default, then made compression a setting; for GRB you must leave it on.)
- **The unpacked folder is a *persistent* working source, not a per-edit scratch.** Unpack a forge to `Extracted\<forge>\` **once**, then edit/add/remove entries there and repack **from it incrementally over time** — you do *not* re-unpack each session (ATK won't unpack over an existing folder). ⚠️ **Before repacking a forge you have *not* been actively maintaining in `Extracted\`, verify `Extracted\` still matches the *live* forge** — `python tools/forge_inspect.py <forge> --folder <Extracted\<forge>>` (exit 1 = out of sync; for the DB container use `db_patch.py --sync`), and again after the repack to confirm the change landed (a stale working folder whose live forge gained mods by another path will **revert those mods** on repack — a real incident, 2026-07-02). If it has diverged, re-extract that one forge once to resync, then edit incrementally. See [`meta/research-log.md`](../meta/research-log.md).
- **Nested containers repack inside-out.** Gear BuildTables live in the `TEAMMATE_Template` container and weapon DB records in `Dbcontainer` — both are `.data` containers *inside* `DataPC_patch_01.forge`. Repack the **inner container first and let it finish**, then repack the outer forge; otherwise the forge is rebuilt around a stale container. (Community standard practice — see [`../reference/mod-anatomy.md`](../reference/mod-anatomy.md).)
- **Watch for filename collisions when copying mod files into `Extracted\`.** Entries unpack as `<N>_-_<Name>.<ext>`; copying in a mod file whose exact filename already exists silently replaces that entry. The forge repack packs only top-level files with the extensions listed in [`03`](03-data-and-resources.md), so renaming a file to `.ignored` (or moving it into a subfolder) parks it safely. The community fix is to renumber incoming mod files to `1_-_` (and optionally append a keyword) before copying. It does not change *which* resource your mod overrides — that is keyed on the embedded `ClassID` — but it does decide the repack: **when two files in the folder carry the same `ClassID`, ATK packs the lowest-numbered one and silently drops the rest** (verified in ATK's source and on a real install, 2026-09-16). A mod copy numbered above the vanilla copy is thrown away. See [`08-naming-conventions.md`](08-naming-conventions.md).
- You repack the forge that holds the target entries — usually the `*_patch_01` set for gear/weapons (see [`05-three-forge-model.md`](05-three-forge-model.md)). (Cloth is a special case: it lives in the base `DataPC.forge` **and**, for ~44 of 56 cloths, is *shadowed* by a copy of the same ID in a WorldMap base forge — `DataPC_TGT_WorldMap_Bootstrap_Split.forge`. Overriding a shadowed cloth is done in **both** families' patch forges (as Ubisoft does for Bodark), each built from that family's base copy, since the two differ in 2 bytes (2026-11-30), and each *inferred* to need its prefetch record; a `DataPC_patch_01`-only cloth override hung the load. *(⚠️ Suspect since 2026-10-09: the cloths in that test were written by this repo's `clothwrap.py` with a container-header bug that freezes GRB on its own, so the hang is better explained by the bug. Retest with the fixed writer. See the research log's 2026-10-09 (fourth) entry.)* See [`11-cloth-and-physics.md`](11-cloth-and-physics.md) and the forge shadow in [`06-game-load-and-reassembly.md`](06-game-load-and-reassembly.md).)

Backups: ATK writes `.bak` files and/or `Backups` folders (`CreateBackups`, `CreateDataBackups`, `CreateFileBackups` default `True`). With `AddDateToBackups` off (the default), ATK copies a forge or `.data` into `Backups\` **only when no backup exists yet**, so `Backups\` holds the oldest state it ever saw; restoring it wipes every mod since (and, after a game update, rolls the update back). Verified in ATK's source, 2026-09-23. Forges are multi-GB original game data; keep your own clean copy of anything irreplaceable.

## 5. Install ⚠️ (usually already done)

In practice there's **no separate install step**: modders point ATK at their real GRB install and unpack/repack its forges directly, so a mod is live the moment you repack (step 4). Over time a working install just **accumulates many mods repacked into the same forge files** — that's what a "modded install" *is* (e.g. SylG5's install had about 200 mods repacked into its forges in 2026-09).

- **GRB Mod Manager is the other common route:** 1.0.6 copies files into `Extracted\` for you to repack in ATK; 1.15.7 repacks by itself ([`reference/grbmod-package-format.md`](../reference/grbmod-package-format.md)).
  - ⚠️ **1.0.6 and the 2026-10-08 update.** Its built-in target table names the gear container by its pre-update unpack position, `Extracted/23_-_TEAMMATE_Template.data`. A fresh unpack of the post-update `DataPC_patch_01` numbers it **45**, so the manager's extraction check fails. Rename the container file and its folder back to `23_-_`. ATK's repack only sorts by that number and keys by ClassID, so every entry comes out the same by ID; only its position in the forge moves. Also, each manifest stores its own `gamePath`, `sourcePath` and source files as absolute paths, so moving the install or the unpack folder means rewriting them too. *(The table and the check are read from 1.0.6's `app.asar`. The 45 is verified on SylDesk, 2026-12-05. The manager has not been run against a renamed folder yet. How SylDesk was repointed: [research log, 2026-12-05 (second)](../meta/research-log.md).)*
- ⚠️ **An official game update replaces the `_patch_01` forges and silently drops every repacked mod** (seen 2026-09-29/10-08).
- **After every game update, re-extract; never repack a pre-update `Extracted\`.** The update rewrites the forges, but ATK's unpack folders still hold the old state. Repacking one brings your mods back, and it also reverts whatever the update itself changed in that forge, without an error. Move each old unpack folder aside, unpack the updated forge fresh, add your mods' `.data` files to the fresh folder, and check it with `python tools/forge_inspect.py <forge> --folder <dir>` before the first repack. After the 2026-09-29 update, people restored their setups by repacking from their `Extracted\` folders (community-reported, [research log, 2026-10-04](../meta/research-log.md#entry--2026-10-04--how-grbexe-finds-forges-patch-slots-are-a-wildcard-any-number-and-a-higher-number-wins)); that is exactly what this rules out. *Verified on SylDesk, twice:*
  - **2026-11-30:** lane 2A found `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` dated 2025-10-23, its PrefetchInfo 4,135 B against the live 4,173 B, and still holding July's broken `90001`/`90002` test cloths. A repack from it would have put both back ([research log, 2026-11-30 (third)](../meta/research-log.md#entry--2026-11-30-third--lane-2a-unblocked-the-cloth-data-writer-is-byte-exact-on-vanilla-4356-is-answered-and-step-1-is-staged)).
  - **2026-10-09:** `Extracted\DataPC_patch_01.forge\` lacked 38 live entries, among them the update's `DBUnlockable_25thAnniversary_*` records and the gameplay `DBContainerEntry`, and held 93 files from old mod work ([2026-10-09 (third)](../meta/research-log.md#entry--2026-10-09-third--first-start-world-test-the-ghost-room-switch-hangs-grb-at-the-splash)).
  - **The fix, as a tool:** [`tools/mods_rebase.py`](../tools/README.md#-after-a-game-update-mods_rebasepy-and-grb_profilepy) does this per entry ID, and per record inside the containers both the update and your mods edited (`DBContainerEntry_0X104634F921`, `TEAMMATE_Template`). It also reports every mod-vs-mod conflict ATK resolved silently. It put SylDesk's 184 mods back on build 25349072 on 2026-12-05 ([research log](../meta/research-log.md)).

- **You edit the install's forges in place**, not a standalone file. Whole forge files are rarely passed around — they're huge and represent your machine's accumulated state.
- **Sharing a mod** means sharing its **`.data` entries** (often as an unpacked mod folder, like the Nexus corpus). Whoever installs it imports those entries into *their* forges with ATK and repacks — the same in-place flow.
- **Combining mods is the normal, cumulative case**, not an edge case: you keep adding entries to the same forge and repacking. Because everything lands in one forge, **two mods that change the same file ID truly conflict** — only one can win. Check for that up front by diffing the two mods' forges with the **Forge Inspector** ([`tools/`](../tools/README.md)).
- **Always keep your own clean backup** of each forge before you start repacking into it, outside the game folder's top level — a bad repack otherwise means re-downloading multi-GB files. `Backups\` (ATK) and `_GRBbackups\` (GRB Mod Manager; its `pristine.bak` is the forge before the manager first wrote it, not vanilla) are not restore points for your current state.

## 6. Test in-game

Never write a forge while GRB is running; close it fully before repacking.


Launch GRB and verify the asset appears correctly at all LODs/distances and under the headgear/attachment variants it has (faces and hair have many variants — `ForGoggles`, `ForHelmetGoggles`, `ForGazMask`, `ForNVG`, etc.; see [`08-naming-conventions.md`](08-naming-conventions.md)). If it's invisible or wrong, the usual suspects are: mismatched IDs across forges, missing LOD/variant entries, wrong vertex format, or a BuildTable still pointing at old resources.

**Arms missing on short-sleeved tops** is its own problem with a known cause, usually *Mac's Buildtable Edits*. See [`../reference/arms-and-tops.md`](../reference/arms-and-tops.md).

## The loop, compressed

> **First time on a forge:** back up the forge → unpack it once to a persistent `Extracted\<forge>\` working folder.
> **Each edit thereafter:** find by ID → export reference → edit in Blender → export glTF/DDS → import/replace in ATK (compression ON) → fix BuildTable + IDs (keep the layers consistent) → repack **from the same working folder** in place → test → repeat.
>
> You **re-unpack only** if the working folder has drifted from the live forge (see the ⚠️ in step 4) — not every session.
