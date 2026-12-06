# 04 — The Anvil Toolkit (ATK)

**ATK is the single most important tool in the GRB modding pipeline.** It is the community's reverse-engineered reader/writer for the Anvil/Scimitar `.forge` and `.data` formats, wrapped in a GUI that behaves like a file explorer purpose-built for game archives. Almost every mod in the wild was made with it.

> **Reference version for this doc:** `AnvilToolkit_Release_v1.3.1` (distributed as a zip; the studied copy is `AnvilToolkit_Release_v1.3.1-16-1-3-1-1753733025.zip`). Facts here come from ATK's bundled `README.txt`, its `AnvilToolkit.dll.config`, and its `Libs/` dependency set.

> **Newer releases exist (checked 2026-12-06); this KB has decompiled 1.3.7 for cloth only.** The Nexus page (Modding Tools, mod 455, by Kamzik123) lists **v1.3.7**, uploaded 2026-09-09, 26.4 MB. Its changelog entries for 1.3.2–1.3.7 that touch GRB or cloth are paraphrased here, read from the page, not from a decompile:
> - **1.3.2:** Origins Cloth and SoftBody support; GRB material hashes; some GRB vertex formats fixed.
> - **1.3.3:** GRB **vertex colour 3 no longer deleted on import**.
> - **1.3.5:** a UI to convert meshes to cloth; better porting of Unity+ cloth to older games; better GRB PrefetchingFileInfos support; Breakpoint pixel formats fixed.
> - **1.3.7:** custom cloth support for Unity and Syndicate; Unity+ cloth colours were being read incorrectly, now fixed.
>
> No entry names GRB for cloth.
>
> **The 1.3.7 decompile (2026-12-06).** It was downloaded from that page with the maintainer's yes and decompiled with `ilspycmd`, never run. The copy is in `D:\ATK\v1.3.7\` on SylDesk: the zip is 27,663,716 B, SHA-256 `2D6D02E8…E219`, and the DLL reports 1.3.7.0. *Verified (decompile):*
> - **GRB is still gated out of cloth.** `SoftBody.SupportedGames` adds only Origins to 1.3.1's list ([`11`](11-cloth-and-physics.md#the-tooling-gap-why-it-cant-be-used-right-now)).
> - **The new `MotionClothPackageBuilder` cooks a ClothPackage from authored paint.** Its layout matched GRB's §4364–§4366 and §4529–§4532 bytes in all 108 vanilla bodies, and it is how MaxDistance was found in §4365 ([`11`](11-cloth-and-physics.md#the-weight-paint-is-maxdistance-stored-as-a-vertex-color)).
>
> The rest of 1.3.7 (meshes, prefetch, textures) has not been compared with 1.3.1. *Inferred, untested:* a GRB mesh imported with 1.3.1 may lose its vertex colour 3, so check a 1.3.1 mesh import for that before trusting it.
>
> **ATK's author also keeps tutorials and file lists** in the GitHub repo `Kamzik123/AnvilToolkit-Resources` and its wiki: per-game `.gfl` file lists (including `GhostReconBreakpoint.gfl`, a compressed binary ATK reads), reference maps, and pages on cloth, skeletons, Reflex3, BuildTables and materials. What its cloth pages mean for GRB is mapped in [`11`](11-cloth-and-physics.md#what-atks-own-wiki-says-about-cloth-mapped-to-grb).

## What it is, technically

ATK is a **Windows desktop application** built on **.NET 9** (WPF GUI). It ships as a folder you run in place — there is no installer:

```
AnvilToolkit.exe                 launcher (~248 KB)
AnvilToolkit.dll                 the application (~16 MB — all the real logic)
AnvilToolkit.deps.json           .NET dependency manifest
AnvilToolkit.dll.config          default settings (userSettings)
AnvilToolkit.runtimeconfig.json  .NET runtime config
Libs/                            native + managed dependencies
README.txt                       documentation + full changelog
```

It creates `Settings.xml` and `Games.gsd` at runtime (and regenerates them if corrupted). Those hold your per-game paths and preferences, so they're not in the distributed zip.

### The dependency stack (what it tells us)

The `Libs/` folder is a precise map of ATK's capabilities:

| Dependency | Capability it provides |
| --- | --- |
| `Oodle` handling (game's `oo2core_7_win64.dll`) | Decompress/compress forge data |
| `EasyCompressor`, `fast-lzma2`, `K4os.Compression.LZ4`, `libzstd`, `lzo`, `SevenZip` | The full Anvil codec stack (LZMA, LZ4, Zstd, LZO, 7-zip) |
| `DirectXTexNet` / `DirectXTexNetImpl`, `DDSUnswizzle` | DDS texture read/write, format conversion, console **un-swizzling** |
| `SharpGLTF.Core` / `SharpGLTF.Toolkit` | **glTF/GLB import & export** — the Blender bridge |
| `HelixToolkit` / `HelixToolkit.Wpf.SharpDX`, `SharpDX.*` | The in-app **3D Mesh Viewer** (DirectX-rendered) |
| `Newtonsoft.Json` | JSON / settings / hash data |
| `LibGit2Sharp` + `git2-*.dll` | Git integration (versioning support) |
| `discord-rpc` | Discord Rich Presence ("Developing mods") |
| `Cyotek.Drawing.BitmapFont`, `Microsoft.Xaml.Behaviors` | UI |

The takeaway for an AI assistant: **ATK already contains correct, battle-tested code for every hard part of the format** (compression, DDS, vertex formats, hashes) — except where GRB is gated off or unsupported: cloth (`SoftBody.SupportedGames`), Reflex3 (Mirage-only), no `DB*` classes, and no prefetch-record regeneration in 1.3.1. It is the ground truth — prefer matching its behavior over re-deriving formats from scratch.

## The file-explorer model

The defining design idea of ATK is the **Game Explorer**: it presents an unpacked (or unpackable) forge as a **navigable folder tree**, exactly like Windows Explorer, but understanding game resources. From its README and changelog, the Game Explorer supports:

- Double-click a `.forge`/`.data` to **unpack**; right-click for **unpack/repack/export/replace** actions; an action panel on the right mirrors the context menu.
- **Cut / Copy / Paste / Delete / Rename** (F2) of entries, **create new folders**, **drag-and-drop** to move (hold Ctrl to copy) or to **replace a texture/mesh** by dropping a file onto it.
- **Backspace** = up a folder; **F5** = refresh.
- Wildcard search with history; tooltips; automatic scaling to screen size; resizable window.
- A **console/log** pane (timestamped) for operation feedback.

So when a modder says "open the file in ATK and replace it," they mean: navigate the forge as a folder tree, find the resource by name/ID, and use replace/import.

## Core capabilities relevant to GRB

### Unpack / repack
The fundamental loop. Unpack a forge to a working folder, change resources, repack — which rewrites the forge of the same name in place. Notes specific to GRB:
- ATK won't unpack if the destination unpacked folder already exists (avoids clobbering work).
- GRB data files: uncompressed-by-default historically; compression is now a setting (`EnableCompression = True` by default). **Keep it on for GRB** — compressed is the vanilla-like, safe choice (a 2026-07-02 test reported a raw cloth `.data` crashing the game at load; suspect since 2026-10-09, see [`02`](02-forge-file-format.md) "Compression"; not an optional preference — see [`02-forge-file-format.md`](02-forge-file-format.md) and [`07-modding-workflow.md`](07-modding-workflow.md)).
- Background-threaded and multithreaded unpacking for speed.

### Texture Viewer
Double-click a texture (TextureMap) to open it. You can **export** to DDS / PNG / TGA / JPG and **replace** with a new image (any image format accepted; **DDS recommended** for full control). Supports gamma settings (auto-updated on import), mip generation on import, cube maps, and a drop-preview UI. GRB TextureMap and TextureSet support are explicitly listed.

### Mesh Viewer
A real-time 3D viewer (HelixToolkit/SharpDX). Load Mesh and Skeleton resources; inspect bones; **export to glTF/GLB and import edited meshes back**. Rich GRB-specific handling: all GRB vertex formats, skinned meshes, up to 5 UV sets, vertex colors (with Blender-friendly naming), tangent/binormal recalculation on glTF import, automatic rescale, bone-limit checks. It can also generate **BuildTables** directly from a scene/mesh/skeleton.

> **⚠️ GRB caveat — Cloth/SoftBody do NOT load here for GRB.** The Mesh Viewer loads Cloth/SoftBody for the Anvil games ATK supports, but its cloth/softbody reader is **gated off for GRB** (`SoftBody.SupportedGames` excludes `GhostReconBreakpoint`), so viewing / GLB-export / generation never run on GRB cloth — ATK round-trips GRB cloth only as opaque bytes on repack. Mesh and Skeleton *are* GRB-enabled. See [`11-cloth-and-physics.md`](11-cloth-and-physics.md).

### XML export/import (schema-based)
Many resource types export to **XML** for editing and recompile back. For GRB specifically the changelog lists: **BuildTables, EntityBuilder, Materials, TextureSet, LocalizationPackage, PrefetchingFileInfos**, and (as of 1.3.0) a **schema-based exporter** for AC1–Syndicate that can be forced with Shift+double-click / Shift+context-menu.

### Hash Converter utility
Converts between names and hashes / file IDs (including generating a "64-bit File ID"). Because GRB references everything by ID/hash, this utility is how you find or mint the right identifiers.

## Settings worth knowing (from the shipped config)

The default `AnvilToolkit.dll.config` reveals behaviors a modder/AI should expect:

| Setting | Default | Why it matters |
| --- | --- | --- |
| `EnableCompression` | `True` | **Leave ON for GRB.** Repacked `.data` should be Oodle-compressed, as vanilla is (the 2026-07-02 "raw crashes the game" result is suspect since 2026-10-09; see [`02-forge-file-format.md`](02-forge-file-format.md) "Compression"). Not an optional preference for GRB. |
| `CreateBackups` / `CreateDataBackups` / `CreateFileBackups` | `True` | ATK makes a first-time copy into `Backups\` — **not** a safety net on a modded install (see `AddDateToBackups`). |
| `OverwriteFileBackups` | `True` | Scope not traced; forge and `.data` backups are copy-once (below, verified 2026-09-23). |
| `AddDateToBackups` | `False` | With this off, ATK copies a forge or `.data` into `Backups\` **only if no backup exists yet**, so `Backups\` keeps the oldest state forever (verified in `ForgeFile` / `DataFile.CreateBackup`, 2026-09-23). Restoring it wipes every mod since. |
| `IgnoredExtensions` | `dependency;bak;dds;obj;glb;xml;ignored` | Hides your working/export files from the Game Explorer. |
| `UnswizzleTextures` | `False` | PC textures aren't swizzled; this is for console formats. Per-game override exists. |
| `GenerateMipsWhenImporting` | `True` | New textures get a mip chain automatically. |
| `ForceConvert32BitIDsTo64Bit`, `ForceBigEndianReader` | `False` | Cross-game/console compatibility levers. |

ATK also auto-detects installed games from the registry and Steam library (1.3.0), so it can usually find a GRB install on its own.

## Internal architecture (from decompilation)

`AnvilToolkit.dll` is a .NET assembly and decompiles cleanly. On 2026-06-30 it was decompiled with **`ilspycmd`** (ILSpy's CLI: `ilspycmd -p -o <dir> AnvilToolkit.dll`) to read the exact file formats. This is the authoritative way to resolve any format question. Notable namespaces/classes:

| Namespace / class | Role |
| --- | --- |
| `AnvilToolkit.FileTypes.AnvilNext.Containers.ForgeFile` | Forge reader/writer — `Serialize27`/`Deserialize27` is the GRB forge format (see [`02-forge-file-format.md`](02-forge-file-format.md)). |
| `…Containers.ForgeEntry` | A forge index entry (`ID`, `Offset`, `LengthOnDisk`, `Extension` type, `Name`, …). |
| `…Containers.DataFile` | The `.data` container reader/writer (`CreateForgeEntry`, compression). |
| `…AnvilNext.ScimitarClassReader` | The core engine-object ("Scimitar class") deserializer. |
| `AnvilToolkit.BiendianBinaryReader/Writer` | Endian-aware binary IO (supports the `ForceBigEndianReader` console option). |
| `…AnvilNext.Physics.MotionCloth.*` | The **MotionCloth / `.cloth` format** (see [`11-cloth-and-physics.md`](11-cloth-and-physics.md)). |
| `…AnvilNext.Models.*` | Mesh, Skeleton, vertex formats, bone modifiers. |
| `…AnvilNext.Common.DynamicProperties.*` | The dynamic-property system used throughout BuildTables/Materials. |

The `Game` enum drives per-title behavior: GRB (`GhostReconBreakpoint`) shares the **version-27 forge serializer** with Black Flag/AC3/Unity/Syndicate/Origins/Odyssey/Steep, which is why those games' tooling transfers. Origins and Odyssey forges carry version number 28 on disk, but the layout is the same: `ForgeFile.Serialize27` writes 28 for those two games and 27 for the rest, and `Deserialize27` reads all of them (ATK 1.3.1, decompiled 2026-12-01; see [`02-forge-file-format.md`](02-forge-file-format.md)). Many format methods branch on this enum (e.g. cloth fields truncate for Unity/Syndicate).

> **For AI agents:** if you need a definitive answer about any GRB binary format, the fastest path is to decompile `AnvilToolkit.dll` and read the relevant `Read`/`Write`/`Serialize`/`Deserialize` method. The decompiled source is the ground truth this knowledgebase is built from.

## How an AI should treat ATK

- **It is authoritative for the format.** If you need the exact binary truth of a forge/mesh/texture, the answer is "what ATK does."
- **It is GUI-driven, not a CLI.** There is no documented command-line/automation interface in this version (`EnableCommands` defaults `False` and is an experimental console feature, not a public scripting API). The GUI has no CLI, but `AnvilToolkit.dll`'s readers do run headlessly from Python ([`tools/atk_bridge.py`](../tools/atk_bridge.py), read-only by policy; its repack and write paths are not used). Do not assume you can script ATK's *writes* headlessly without confirming.
- **Its README changelog is a dense knowledge source** — it names supported types, fixed quirks, and GRB-specific behaviors. A condensed version of the GRB-relevant entries is captured in [`reference/resource-types.md`](../reference/resource-types.md) and [`meta/sources.md`](../meta/sources.md).
