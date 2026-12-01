# Reference — Forge inventory (GRB install)

The `.forge` files present in a GRB install (Steam), with sizes and inferred roles. Sizes are from SylDesk's install on 2026-06-30, modded and before the 2026-10-08 game update: patch-forge sizes there are dominated by installed mods, and base sizes have not been re-measured since the update. **Roles marked (inferred)** are deduced from filenames + observed contents, not from engine documentation.

## Core data forges

| Forge | Size | Role (inferred) |
| --- | ---: | --- |
| `DataPC.forge` | 1.02 GB | Base game data: entities, missions, AI, animations, item/weapon definitions. |
| `DataPC_patch_01.forge` | 1.45 GB | Patch layer over `DataPC.forge`. **Primary mod target for item/inventory (`WI_`) defs + BuildTables.** |
| `DataPC_Resources.forge` | 23.6 GB | Base **resources**: meshes + textures for everything. The big one. |
| `DataPC_Resources_patch_01.forge` | 38.0 GB | Patch layer of resources. **Primary mod target for meshes/textures.** |

> **Post-update vanilla sizes (SylDesk):** `DataPC_patch_01` 831,782,912 B (2026-11-30);
> `DataPC_Resources_patch_01` 176,390,144 B, 1,437 entries (1,323 meshes, 86 textures, 26 mips, 2
> sidecars), no skeletons (2026-11-29); `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01` 42,663,936 B
> (2026-11-30). SylG5's modded Resources patch was 36.9 GB on 2026-10-07.

| `DataPC_extra.forge` | 70.3 MB | Base "extra" data: UI textures and `PhoenixData` widgets, the gunsmith's `WG_` skeletons, builders and materials, weapon sound banks (index read, SylDesk, 2026-12-01). |
| `DataPC_extra_patch_01.forge` | 36.9 MB | Patch layer. **Mod target for the gunsmith (`WG_`) builders and UI.** Post-update vanilla: 2,621,440 B, 281 entries (196 `WG_` `EntityBuilder`s, 68 `PhoenixData`). |

> **One update, two dates.** The "2026-09-29 update" ([`grbmod-package-format.md`](grbmod-package-format.md)) and
> the "2026-10-08 update" (docs/14 and this page) are the same Steam build, **25349072**. It was
> community-reported on 2026-09-29 and was queued on SylG5 as `TargetBuildID` 25349072 on 2026-10-07
> (research log). SylDesk installed it on 2026-10-08 05:36 EDT: its `appmanifest_2231380.acf` reads
> `buildid` 25349072, `LastUpdated` 1791452209, and the patch forges are dated 05:35 (read
> 2026-12-01). The SylG5 install was still on build 12284183 when the package page was checked.

## Render-backend variants

These mirror data per graphics API (DirectX 11 vs. Vulkan). Most cosmetic mods don't touch them.

| Forge | Size | Role (inferred) |
| --- | ---: | --- |
| `DataPC_dx11.forge` | 30.6 MB | DirectX 11 backend data. |
| `DataPC_vulkan.forge` | 116.9 MB | Vulkan backend data. |
| `DataPC_TGT_WorldMap_dx11.forge` | 5.5 MB | World-map data, DX11. |
| `DataPC_TGT_WorldMap_vulkan.forge` | 24.1 MB | World-map data, Vulkan. |

## World-map / streaming "Split" forges

Region/streaming data. Each has a base `_Split.forge` and a `_Split_patch_01.forge`.

| Forge (base + patch) | Base size | Note |
| --- | ---: | --- |
| `DataPC_TGT_WorldMap_MaungaNui_Split.forge` | 10.95 GB | Main island region — largest world forge. |
| `DataPC_TGT_WorldMap_Darkwood_Split.forge` | 1.29 GB | Region. |
| `DataPC_TGT_WorldMap_Golem_Split.forge` | 1.07 GB | Region. |
| `DataPC_TGT_WorldMap_Windy_Split.forge` | 554 MB | Region. |
| `DataPC_TGT_WorldMap_OrphanCells_Split.forge` | 530 MB | Streaming "orphan" cells. |
| `DataPC_TGT_WorldMap_Egg_Split.forge` | 146.8 MB | Region. |
| `DataPC_TGT_WorldMap_Bootstrap_Split.forge` | 136.8 MB | World bootstrap/init data. **Also *shadows* 41 `Cloth` resources** — same 64-bit IDs as in `DataPC.forge` (incl. the kilt, Walker/Hunter coats). Ubisoft's Bodark override patches both families; whether one family is enough is untested (the July hang is suspect, 2026-10-09). After the 2026-10-08 update the kilt cloths are in the two base forges only. See [`../docs/06-game-load-and-reassembly.md`](../docs/06-game-load-and-reassembly.md). |

## GhostRoom / misc forges

| Forge | Size | Note |
| --- | ---: | --- |
| `DataPC_GRN_GhostRoom.forge` | 229 KB | A small world (10 entries: World, Season, a MeshShape, 4 cells), read at boot with the main menu. The menus are not drawn from its cells; purpose unresolved (2026-10-10). |
| `DataPC_GRN_GhostRoom_dx11.forge` | 393 KB | DX11 variant. |
| `DataPC_GRN_GhostRoom_vulkan.forge` | 1.6 MB | Vulkan variant. |

## Non-forge data blobs (for completeness)

These sit beside the forges in the install and are **not** forge archives:

| File | Size | Note |
| --- | ---: | --- |
| `PCtgt_terrainlin1.tbf` | 5.97 GB | Terrain data (`.tbf`). |
| `tgt.wmap` | 892 MB | World map data. |
| `tgt.wmp2` | 254 MB | World map data (v2). |
| `PCtgt_terrainlin0.tbf` / `…lin2.tbf` | 33.8 MB / 6.5 MB | Terrain. |
| `compressed_oodle_compression_state.bin` | 1.04 MB | Oodle compression state (codec support). |
| `oo2core_7_win64.dll` | 1.03 MB | **Oodle** codec — confirms forge resource compression. |
| `GRB.exe` / `GRB_vulkan.exe` | 536 MB / 519 MB | Game executables (DX11 / Vulkan). |

## Backup folders observed in the install

The install carries backup copies of forges (created by ATK and/or by modders), confirming the "always back up before repacking" discipline:

- `Backups\` — contains `DataPC.forge`, `DataPC_patch_01.forge`, `DataPC_Resources.forge`, `DataPC_Resources_patch_01.forge`, `DataPC_extra*.forge`, world-map patch forges.
- `_GRBbackups\` — GRB Mod Manager's backup set (a pristine copy from before it first wrote the forge, plus rolling copies).

> ⚠️ **Neither is a restore point for your current state.** With `AddDateToBackups` False, ATK copies
> into `Backups\` only once, so it holds the **oldest** state it saw (the 2023 originals on SylG5; a
> 2025-10-20 pre-update copy on SylDesk). Restoring it wipes every installed mod. Make your own dated backup.
- `Extracted\` — ATK's unpacked working folders (per forge), plus `Extracted\GRBMods\` holding 150+ mod working folders.

> The **three primary mod targets** are highlighted above: `DataPC_patch_01.forge` (items), `DataPC_extra_patch_01.forge` (gunsmith `WG_` + UI), `DataPC_Resources_patch_01.forge` (meshes/textures). See [`docs/05-three-forge-model.md`](../docs/05-three-forge-model.md).
