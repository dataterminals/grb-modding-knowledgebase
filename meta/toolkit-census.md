# Toolkit census — what our tools are, layer by layer

**Status:** design input, written 2026-12-01. It describes `tools/` at `main` = `2e5ad2c`. Nothing in
`tools/` was changed or run to write it. Its companion, [`toolkit-design.md`](toolkit-design.md),
sketches the toolkit this census feeds.

**Why this exists.** The KB's long-term arc goes from research to a textbook to our own GRB-specific
dev tooling. That tooling would work the way the Anvil Toolkit (ATK) does, but it would be ours.
Before designing it, we need to know what we already own. This page records it: every tool, what it
reads and writes, which format layers it implements, how it proves itself, and what it leans on. It
then lists where the same layer was written more than once (and where the copies disagree), what
we still hand to ATK, and what we do that ATK cannot.

**How it was measured.**
- **Imports, flags, self-tests and file writes** were extracted mechanically. A throwaway script
  parsed every `tools/**/*.py` with Python's `ast` and grepped the sources (the script is not in the
  repo).
- **Each layer claim** was then checked by reading the function that implements it.
- **Results quoted from self-tests** come from `tools/README.md` and the research log, with their dates.
  None was re-run for this page.
- **The tool-fix branch** (`claude/vigilant-goldberg-017f95`, 13 commits on top of
  `2e5ad2c`) changes a few rows. They are flagged ⟳ where they matter. It merged into `main` on
  2026-12-02, so a ⟳ row describes `tools/` as it was before that merge; the
  [first 2026-12-01 entry](research-log.md#entry--2026-12-01--the-reader-audits-code-follow-ups-tool-fixes-a-link-checker-an-export-default-that-was-right-and-colours-blender-stopped-exporting)
  says what changed.

> **Verified** means read from the code at `2e5ad2c`. **Inferred** is marked where it appears.

---

## 1. The inventory at a glance

- **37 Python files, 15,817 lines:** 34 in `tools/` and 3 in `tools/blender/`. There are also 6 `.bat`
  launchers, one data file (`grw_materials_rules.json`) and two READMEs.
- **Three tools ship as `.exe` builds** through GitHub Actions and PyInstaller: Data, Forge and Cloth
  Inspector. The 2026-11-30 audit found the published Data Inspector release predates the 2026-09-16
  container-walk fix.
- **Dependencies are light.**
  - Most tools need only the standard library, plus the game's own `oo2core_7_win64.dll` for GRB
    containers.
  - `numpy` is used by 5 tools; `PIL` only by `tbf_read.py --png`.
  - `pythonnet` + .NET + an ATK install are needed by `atk_bridge.py` and whatever calls it.
  - ATK's native `Libs\lzo.dll` is needed for every Wildlands container read; `Libs\fast-lzma2.dll`
    only for `atk_hashes.py`.
  - Blender is needed for `tools/blender/`.
- **Everything is Windows-bound in practice.** Oodle is loaded with `ctypes.WinDLL`, and the memory
  cap is a Windows Job Object.
- **Nothing writes a `.forge`.** Every write path ends with "drop the file into an ATK unpack folder,
  back up the live forge yourself, repack with ATK". The one tool that writes into an install is
  `tbf_patch.py apply|revert`, and it writes terrain `.tbf` files, not forges (§2.8).

### Layer codes used below

| Code | Layer |
| --- | --- |
| `FI` | forge **index** walk: `scimitar` header → FileSets → 20-byte offset records + 192-byte info records |
| `FE` | forge **entry** read by offset, without unpacking |
| `CFD` / `CFDw` | `CompressedFileData` block codec, read / write (the two blocks of a `.data`) |
| `OD` / `OC` | Oodle decompress / compress, through the game's DLL |
| `LD` / `LDp` / `LCp` | LZO decompress through ATK's `lzo.dll` / pure-Python decompress / pure-Python compress |
| `DW` | `.data` files-block **walk**: `TypeId | len | nameLen | name | FileHeader | payload` frames |
| `DR` | `.data` **rebuild**: frames plus the metadata table (`u16 count | {ClassID, recordSize, k, k×u16}`) |
| `T32` | CRC32 type ids and name hashes (`TypeId = CRC32(typeName)`, bone hashes) |
| `ID` | 64-bit file/class IDs beyond reading them: resolving across forges, re-ID, rewriting references |
| `PF` | the PrefetchingFileInfos table (entry 145) |
| `ATK` | ATK's own readers/writers called through pythonnet |
| `GLB` | glTF binary |

Resource parsers are named in full: Mesh, Skeleton/Bone, Reflex3, MotionCloth, ClothMapping, BuildTable,
DB record, LODSelector, Havok tagfile, TextureMap/CompiledMip, Material/TextureSet, GRW entity layer,
TerrainMaterial, TBF.

---

## 2. Every tool

### 2.1 Containers and forges — the shared base

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`data_inspect.py`](../tools/data_inspect.py) (393) | a `.data`, or entries straight out of a forge (`--forge`, by name or decimal ID) | `--extract`: a matched entry's container bytes, unchanged | `FE` (via `forge_inspect`), `CFD` v3 (GRB) and v1 (GRW), `OD`, `LD`, `DW`, `T32` (41-name table) | **walk-completeness guard**: a walk that does not end on the last byte is reported INCOMPLETE | stdlib; Oodle DLL (found by walking up from the input); ATK `lzo.dll` for Wildlands |
| [`data_inspect_gui.py`](../tools/data_inspect_gui.py) (121) | as above | a saved report | front end (tkinter) | — | `data_inspect` |
| [`forge_inspect.py`](../tools/forge_inspect.py) (291) | a forge's index; `--folder` also streams payloads | `--csv` | `FI` (**two** walkers in one file: `parse_forge_index`, `forge_entries`), `T32` (50-name table) | `--folder`: unpack folder vs forge, byte for byte; exit 1 when out of sync | stdlib only |
| [`forge_inspect_gui.py`](../tools/forge_inspect_gui.py) (125) | as above | a saved report, CSV | front end (tkinter) | — | `forge_inspect` |
| [`prefetch_inspect.py`](../tools/prefetch_inspect.py) (212) | a forge's 145 entry, or one record file (`.bin` from a `grbmod` package) | — | `FE`, `LDp` (pure-Python LZO1X decoder), `PF` | the table must close exactly | stdlib only |
| [`prefetch_write.py`](../tools/prefetch_write.py) (209) | a forge or `.PrefetchInfo`, plus a donor forge | `-o out.PrefetchInfo` | `PF` write, `LCp` (pure-Python LZO1X encoder), Adler-32 seed 0 | **every block is round-tripped** through `prefetch_inspect`'s decoder before anything is written | stdlib only |
| [`id_census.py`](../tools/id_census.py) (257) | every forge and container of an install | `rows.bin`, `entries.tsv`, `classified.tsv` in an out dir | `FE`, `CFD`, `OD`, `LD`, `DW`, `ID` (inner-ID census across two installs) | — (memory cap 1,400 MB) | numpy; Oodle; `lzo.dll` |

### 2.2 Cloth

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`motioncloth.py`](../tools/motioncloth.py) (347) | `.Cloth`, or a cloth `.data` (through `data_inspect`) | — (its `splice` is a library function used by the writers) | MotionCloth: every `ClothPackage`, MotionBody sections walked by their own sizes, `0xECD7` markers | `--roundtrip`: re-serialize byte for byte | stdlib; Oodle for `.data` |
| [`cloth_inspect.py`](../tools/cloth_inspect.py) (161) | as above | — | report on top of MotionCloth | — | `motioncloth` |
| [`cloth_inspect_gui.py`](../tools/cloth_inspect_gui.py) (126) | as above | a saved report | front end (tkinter) | — | `cloth_inspect` |
| [`clothmap.py`](../tools/clothmap.py) (516) | a cloth; optionally the render mesh (GRB through ATK, GRW through `grw_mesh`), found in the install with `--install` | — | ClothMapping **decode** (§4393/§4414 and the MotionBody copies), GRW `SoftBodyVertexMapping`, `FE` via `rig_census.Install` | **built-in checks**: block layout; 11 block↔body cross-checks (1,716 of 1,716 over 156 bodies); rebuild of the render mesh from the cage | stdlib; Oodle; ATK via `atk_bridge` for GRB meshes |
| [`clothbind.py`](../tools/clothbind.py) (1,200) | a donor cloth plus a render mesh (`--mesh` GRB `.data` via ATK, `--grw-mesh`, or `--mesh-json`) | `--out <x>.Cloth` (a decompressed resource, not a `.data`) | ClothMapping **encode**, MotionCloth splice, VisualMesh handle rewrite | `--selftest`: synthetic and offline (PASS 2026-12-01); `check`: re-encodes a shipped mapping against Ubisoft's; refuses to write a result `clothmap` cannot read back | stdlib; ATK only for `--mesh` |
| [`clothwrap.py`](../tools/clothwrap.py) (540) | a cloth `.data` or `.Cloth` | `--out` `.data` (gravity edits, diagnostics, `--pack` of any `.Cloth` into its donor's container) | `CFD`, `CFDw`, `OD`, `OC` (**Ubisoft policy**, §3.3), `DW`, `DR`, the wrap and §4357/§4398 gravity | `--selftest <vanilla .data…>`: identity, a gravity edit and four resizes must pack back to the input file byte for byte. 361 of 361 on 61 vanilla containers (2026-11-30) | stdlib; Oodle DLL (`--oodle`) |

### 2.3 Skeletons and Reflex3

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`skeleton_reflex.py`](../tools/skeleton_reflex.py) (188) | every Skeleton entry of a forge or install, or one `.data` | `--csv` | `FI` (**its own copy**, Skeleton-only), `FE`, `CFD`, `OD`, `DW`, Reflex3 blob size | — | stdlib; Oodle (⟳ the tool-fix branch fixes the folder-argument DLL search) |
| [`entity_skeletons.py`](../tools/entity_skeletons.py) (174) | a container's build tables; the install's skeletons (`--install`) | — | `DW`, BuildTable row components (scanned for Skeleton handles), `T32`, `ID` (an install-wide skeleton index, §3.6) | — | `data_inspect`, `skeleton_reflex`; Oodle |
| [`reflex3.py`](../tools/reflex3.py) (473) | a skeleton `.data` | — | Reflex3 read (all record types delimited), bone-name hashes (`--names`) | every blob reads to its last byte (204 distinct blobs, 2026-09-20) | stdlib; Oodle |
| [`reflex3_write.py`](../tools/reflex3_write.py) (516) | a skeleton `.data`, a JSON spec, a body rig | `--out` `.data` (edit, generate, `--append`, splice) | Reflex3 **write**, Bone records (`parse_bones`), `CFDw`, `OC` (**level-4 policy**, §3.3), `DR` (`splice_payload`, `_patch_meta`) | `--selftest <install>`: every Reflex3 blob in the install round-trips byte-exact (204 of 204); refuses a donor blob that does not; re-reads its own output | stdlib; Oodle |
| [`skeleton_bones.py`](../tools/skeleton_bones.py) (229) | a skeleton `.data`, a JSON spec | `--out` `.data` with added Bone records | Bone write (ATK's GRB `Bone` layout), subtree counts, new object IDs; container through `reflex3_write.splice_payload` | no command. Checked by hand: ATK's reader accepts the output and its writer re-serializes it byte for byte | `reflex3_write`; Oodle |
| [`rig_census.py`](../tools/rig_census.py) (550) | build tables, skeletons, meshes and LODSelectors straight out of an install's forges | `--csv` | `FE`, `CFD`, `OD`, `DW`, BuildTable rows (**through ATK**), Reflex3 heads, Mesh joint offset (own `VertexFormat` parse, cross-checked against ATK), LODSelector (64-bit scan), `ID` (install index, §3.6) | three verdict buckets, so "nothing to check" never passes as "drives nothing" | `atk_bridge` (pythonnet + ATK); Oodle |
| [`rebind_check.py`](../tools/rebind_check.py) (546) | a GLB, a skeleton `.data`, optionally a donor mesh `.data` and a spec | — (exit codes 0 / 2) | **own stdlib GLB reader**, Reflex3 heads, bone-name CRC32 (exact/lower/upper, all-digit names taken as the hash) | it is itself a check | stdlib; ATK only for `--donor` (⟳ tool-fix makes `--oodle` reach the donor read) |

### 2.4 Gameplay database

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`db_inspect.py`](../tools/db_inspect.py) (183) | the `DBContainerEntry` container | `--out`: record payloads as `.bin` | `CFD`, `OD`, `DW`, DB record frames, `--diff` field diffs | — | stdlib; Oodle |
| [`db_patch.py`](../tools/db_patch.py) (307) | ATK's nested unpack folder of the DB container, plus a container or forge | `--out`: one `1_-_<record>.<Type>` file | `FI`+`FE` (**its own copy**, entry by name substring), `CFD`, `OD`, `DW`, DB handles by type id | `--sync` replays ATK 1.3.1's `DataFile.Serialize` selection (reproduces all 61,446 live records, SylG5 2026-09-23); `--compare` predicts a repack; refuses ambiguous or type-mismatched repoints | stdlib; Oodle |

### 2.5 ATK adapters

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`atk_bridge.py`](../tools/atk_bridge.py) (1,077) | `.data` (the container through `data_inspect`, loaded with `importlib`; the resource through ATK), GLB, ATK's `.gfl` | `--export` GLB, `--xml` XML (`Settings.Save()` is never called) | `ATK`: Mesh, Skeleton, BuildTable and the XML types; `CreateGLTF`; `FromGLTF` as a **dry** import check; `ToXml` on an STA thread; hash dictionary | seven documented gates, handled; read-only by policy (`ForgeFile.Serialize`, `Mesh.WriteToFile` and `DataFile` are never called) | pythonnet, .NET, ATK 1.3.1, Oodle (⟳ tool-fix: weights read at the `VertexFormat` joint offset, lazy `rig_census` import) |
| [`atk_hashes.py`](../tools/atk_hashes.py) (169) | `AnvilToolkit.dll`'s embedded `hashes.hl` (from the PE resource directory) | `-o hashes.txt` | fast-LZMA2 decompress (ATK's DLL) | — | an ATK install |

### 2.6 The Bolivia port (Wildlands → Breakpoint)

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`grw_mesh.py`](../tools/grw_mesh.py) (279) | a GRW mesh `.data`, or a forge entry | `--obj` | `CFD` v1, `LD`, `DW`, GRW Mesh (skinned strides 32/40) | each report line is a check (weights sum to 255, indices in range) | stdlib; `lzo.dll` |
| [`grw2grb.py`](../tools/grw2grb.py) (453) | both installs' forges | `1_-_<name>.data` GRB containers (`-o`) | `FE`, `CFD`, `LD`, `OD`, `DW`, `DR` (`build_container`), `CFDw`+`OC` (**borrowed** from `reflex3_write`), Mesh and TextureMap/CompiledMip GRW→GRB | `selftest`: convert every shared ID and compare with GRB's own bytes (153 meshes and 219 textures byte-identical); memory cap 2 GB | stdlib; Oodle; `lzo.dll` |
| [`grw_entities.py`](../tools/grw_entities.py) (1,637) | both installs | converted resources + a manifest | `FE`, `CFD`, `LD`, `OD`, `DW`, Entity / EntityGroup / LODSelector / GridCell / lights in both serializations, `ID` | `selftest` on twins (resources both games ship under one ClassID); memory cap 1,500 MB | stdlib; Oodle; `lzo.dll` |
| [`grw_materials.py`](../tools/grw_materials.py) (855) | both installs, or material/TextureSet `.bin` files | `OUT.bin`, `--ts-out`, the rules JSON | `FE`, `DW`, Material/TextureSet both games, `T32` (CRC32 of slot labels) | `selftest`: parsed materials rebuild byte-exact; memory cap 1,200 MB (borrowed from `id_census`) | stdlib; Oodle; `lzo.dll` |
| [`grw_reid.py`](../tools/grw_reid.py) (128) | — (pure functions) | — | `ID`: deterministic re-ID, 64-bit reference rewriting | `selftest`: 10,000 random IDs round-trip | numpy |
| [`havok_tag.py`](../tools/havok_tag.py) (213) | Havok TAG0 blobs | `-o` converted blob | Havok tagfile: sections, static tree, leaf boxes, GRB re-wrap | no command; results recorded (299 of 300 GRB blobs re-wrap byte-identically, 300 of 300 GRW convert) | stdlib |
| [`terrain_material.py`](../tools/terrain_material.py) (322) | GRW and GRB world cells' TerrainMaterialBank | converted bank + materials + `report.json` (`--out DIR`) | `FE`, `DW`, TerrainMaterialBank/TerrainMaterial | `selftest`: banks rebuild byte-exact | stdlib; Oodle; `lzo.dll` |
| [`tbf_read.py`](../tools/tbf_read.py) (500) | terrain `.tbf` (both games) | `--png` | TBF nodes, heights, RLE rasters; `OD` for GRB nodes | `selftest`: heights and RLE re-encode exactly | numpy, PIL; Oodle |
| [`tbf_patch.py`](../tools/tbf_patch.py) (281) | `.tbf` files + a GRW source rect | `build` → a patch dir; **`apply`/`revert` → the install's `.tbf` files** (`r+b`, truncate) | TBF via `tbf_read` | `check`; `apply` refuses unless the install is exactly the vanilla state the patch was built on and the backup folder matches by SHA-256; `revert` proves a full-file SHA match | numpy |
| [`grw_cell.py`](../tools/grw_cell.py) (791) | both installs, a **vanilla** patch forge (a backup copy), a census dir, a ground grid | a folder of GRB containers + the host's 145 table, for an unpack folder (`-o`) | everything above: `FE`, `CFD`, `LD`, `OD`, `CFDw`+`OC` (via `reflex3_write`), `PF` (via `prefetch_write`), Havok, `ID` (via `grw_reid`), entities, materials, TBF | refuses to write if any shipped reference dangles; `--dry`; memory cap 2,000 MB | numpy; Oodle; `lzo.dll` |

### 2.7 The Blender bridge

| Tool (lines) | Reads | Writes | Layers | Self-test / guard | Depends on |
| --- | --- | --- | --- | --- | --- |
| [`blender/grbblend.py`](../tools/blender/grbblend.py) (381) | GLB (through Blender) | GLB (`transfer-weights --out`), JSON reports | host side: runs Blender headless as a subprocess, parses a sentinel-delimited JSON report | `doctor`; `selftest` touches no game files (PASS 2026-12-01) | Blender |
| [`blender/_inside.py`](../tools/blender/_inside.py) (610) | as above | as above | runs **inside** Blender: `bpy`/`bmesh` import, inspect, weight transfer, `export_glb` | `selftest` | Blender's Python |
| [`blender/grb_blender_addon.py`](../tools/blender/grb_blender_addon.py) (457) | the open scene | GLB export | the add-on: the checks from docs/10, one-click transfer and export | — | Blender; `bl_info` says ≥ 3.0 (⟳ tool-fix: (3, 2, 0), `MAX_UV_SETS` 4, export options) |

### 2.8 Who writes what, where

| Write target | Tools |
| --- | --- |
| stdout, CSV, reports | every inspector |
| an explicit output file or folder | `clothbind`, `clothwrap`, `reflex3_write`, `skeleton_bones`, `db_patch`, `db_inspect --out`, `prefetch_write`, `havok_tag`, `grw2grb`, `grw_entities`, `grw_materials`, `terrain_material`, `grw_cell`, `id_census`, `data_inspect --extract`, `atk_bridge --export/--xml`, `atk_hashes`, `grw_mesh --obj`, `tbf_read --png`, `tbf_patch build`, the Blender bridge |
| **the GRB install** | **`tbf_patch apply` / `revert` only** (terrain `.tbf`, SHA-guarded both ways) |
| **a `.forge`** | **none.** ATK repack is the hand-off for every forge |

---

## 3. Duplication — the same layer, written more than once

### 3.1 Forge index walkers: four copies of one walk

| Where | Used by | Differences |
| --- | --- | --- |
| `forge_inspect.forge_entries` | `data_inspect.forge_lookup`, `grw2grb`, `grw_cell`, `grw_entities`, `grw_materials`, `id_census`, `prefetch_inspect`, `rig_census` | the shared one: yields `(id, ext, name, offset, length)` |
| `forge_inspect.parse_forge_index` | `forge_inspect` (summary, diff, CSV) | same walk, drops offset and length; can skip names |
| `skeleton_reflex.skeleton_entries` | `skeleton_reflex`, `entity_skeletons`, `reflex3_write --selftest` | same walk, filtered to Skeleton |
| `db_patch._forge_entry` | `db_patch` | same walk; first entry whose name **contains** a substring; strict `latin-1`; raises `SystemExit` |

All four agree on the layout (verified against ATK's `Deserialize27`). They differ only in filtering and
error style, but a fix to one has to be made four times. None branches on the forge **version**
(`parse_forge_index` reads it and only reports it). They all assume the v27 layout. That is right for
GRB, and it has held for every Wildlands forge read so far.

### 3.2 The `.data` container: one reader, three rebuilders

- **Reader: one.** `data_inspect.read_cfd` / `read_container_bytes` / `walk` serve every tool.
  `motioncloth` dropped its own reader on 2026-10-08, after it was found losing the last byte. That
  consolidation is why the 2026-09-16 walker fix reached everything at once.
- **Rebuilders: three, plus a fourth that builds by hand.**

  | Where | Builds | Metadata handling |
  | --- | --- | --- |
  | `clothwrap.rebuild_container` (+ `meta_rows`, `build_cfd`) | a cloth container around a resized resource | validates every row against the walk; drops ATK's MetaData trailer and signature |
  | `reflex3_write.splice_payload` (+ `_patch_meta`, `_compress_cfd`) | a skeleton container around a new payload | resizes one row; drops the trailer |
  | `grw2grb.build_container` | a new container from frames | writes `{ClassID, size, k=0}` rows |
  | `grw_cell` (inline) | the host world cell | calls `reflex3_write._compress_cfd` directly |

### 3.3 Oodle: one decompressor, two compressors, and they disagree

| | Compressor / level | Stores a block raw when… | Matches vanilla bytes? | Used by |
| --- | --- | --- | --- | --- |
| **Ubisoft** (measured 2026-11-30, 2,378 blocks of 461 vanilla containers) | Mermaid **SuperFast** (1) | the block saves **less than 10 %** | — | — |
| `clothwrap._compressor` | Mermaid **SuperFast** (1) | `10·n ≥ 9·len` | **yes**: an unchanged vanilla cloth `.data` comes back identical | `clothwrap` |
| `reflex3_write._compress_cfd` | Mermaid **Normal** (4) | `n ≥ len` (any saving compresses) | **no**. It loads in game (a rebuilt 110 MB container, 2026-10-09), but never reproduces vanilla | `reflex3_write`, `skeleton_bones`, **`grw2grb`**, **`grw_cell`** |
| ATK 1.3.1 (`Manager.Compress` → `Oodle.Compress`) | Mermaid **SuperFast** | compressed `≥ len × CompressionRatio`, default **1.0** | no: different raw rule, and ATK appends a MetaData trailer and signature | ATK repacks |

So `reflex3_write`'s writer is shared by four tools and follows neither Ubisoft's rule nor ATK's. That
is harmless for loading. It matters for any "byte-identical to vanilla" claim made about those four
tools' *containers*. `grw2grb`'s *identical* count is not one of those: its `selftest` compares
resource **payloads**, which the compressor does not touch.

- **Decompression: one implementation,** `data_inspect.Oodle`. `tbf_read.load_oodle` and every
  other reader reuse it.
- **Finding the DLL: three strategies.**
  1. `data_inspect.find_oodle` walks up to 8 folders from the input.
  2. Six tools join `<install>\oo2core_7_win64.dll` themselves: `grw2grb`, `grw_cell`,
     `grw_entities`, `entity_skeletons`, `reflex3_write --selftest`, `skeleton_bones`.
  3. `rig_census` calls `find_oodle(root/_)` so the walk starts inside the install.

  `skeleton_reflex` started one folder too high for a folder argument; ⟳ tool-fix fixes it.
- **Shipping:** every tool loads the game's own DLL. None ships one.

### 3.4 LZO: two decoders, one encoder

| Where | Direction | Scope |
| --- | --- | --- |
| `data_inspect.Lzo` | decode through **ATK's `Libs\lzo.dll`** (LZO1X, LZO1X-999, LZO2A) | every Wildlands container |
| `prefetch_inspect.lzo1x` | decode, **pure Python** (LZO1X) | 145 tables |
| `prefetch_write.lzo1x_compress` | encode, **pure Python** (LZO1X) | 145 tables |

Every Wildlands read depends on finding an ATK install, only for its `lzo.dll`. Yet we already own an
LZO1X decoder. LZO1X-999 is a better *compressor* writing the same LZO1X stream, so the pure decoder
should read Wildlands' algorithm-1 blocks too *(inferred, untested; speed unmeasured; LZO2A, used in
no measured forge, would still need the DLL)*.

### 3.5 Hashes, type ids and the type-name table

- **CRC32 name-hash helpers: five definitions.**

  | Helper | Encoding |
  | --- | --- |
  | `grw2grb._crc`, `grw_mesh._crc` | ASCII |
  | `grw_entities.crc` | UTF-8, by default |
  | `reflex3_write.crc`, `skeleton_bones.crc` | UTF-8, `& 0xFFFFFFFF` |

  `rebind_check.name_to_hashes` adds the bone-specific rules (exact/lower/upper case; an all-digit
  name *is* the hash). There are also about 15 inline `zlib.crc32(...)` type-id constants. The helpers
  agree on ASCII input. The ASCII ones raise on anything else.
- **Type-name tables: two that differ.**
  - `data_inspect.KNOWN_TYPE_NAMES` has 41 names.
  - `forge_inspect._TYPE_NAMES` has 50.
  - 13 names are in only one of them:
    - only in `data_inspect`: `GraphicObject`, `LiteRagdoll`;
    - only in `forge_inspect`: `DataLayer`, `FX`, `GameplayTag`, `GlobalMetaFile`,
      `MaterialTemplate`, `PrefetchingFileInfos`, `SceneData`, `SplashFX`, `TextureMapSpec`,
      `TheaterData`, `WaveSpawner`.

  So the same type id prints as a name in one tool and as `#<number>` in the other. Neither table is
  generated from [`../reference/resource-type-ids.md`](../reference/resource-type-ids.md), the KB's own,
  larger list.

### 3.6 "Which copy wins": seven install indexes, four rules

The engine's rule is verified from `GRB.exe` ([docs/06](../docs/06-game-load-and-reassembly.md#how-grbexe-finds-forges-verified-from-the-executable-2026-10-04)):
- a patch forge's priority is `1 + N`, where `N` is the number after `_patch_`;
- base forges and WorldMap split bases are priority 0;
- the sort is stable, and among equal priorities the most recently opened forge wins;
- set-scoped lookups also exist.

None of our indexes implements that rule.

| Where | Order | Who wins | DLC folders | Notes |
| --- | --- | --- | --- | --- |
| `grw2grb.install_index` (also `grw_cell`) | `"_patch_" in path`, then alphabetical | the **last** forge read: patches over bases | yes | skips `ext == 0` sidecars |
| `grw_entities` (own copy, two places) | same as `grw2grb` | last | yes | — |
| `rig_census.Install` (also `clothmap`) | `"patch" in basename.lower()`, then alphabetical | last | no | keeps sidecars; `by_name` is last-wins too |
| `grw_materials._entries` | `"patch" in basename.lower()`, then alphabetical (lower-case) | last | yes | skips `vulkan` forges |
| `entity_skeletons.index_skeletons` | alphabetical | the **first**: `DataPC.forge` beats `DataPC_patch_01.forge` | no | **a base copy wins over its patch**; disagrees with every row above |
| `clothmap._find_grw_mesh` | patches first, then alphabetical | the first hit: patches over bases | yes | — |
| `prefetch_inspect --install` | alphabetical | first (`setdefault`) | no | names only, harmless |

Consequences:
- **`entity_skeletons` reports a skeleton's base copy when a patch overrides it.** Its physics size
  column can then describe the unpatched rig *(inferred from the code; DataPC_patch_01 holds 2
  skeletons on SylDesk, so it rarely bites today)*.
- **Shadowed IDs are decided silently.** The forge shadow is the same ID in two priority-0 bases
  (`DataPC.forge` and a WorldMap split; 44 of 56 cloths). The game's winner for it is an open
  question. Every index above resolves it by alphabetical order and says nothing.
- **A `_patch_10` would sort below `_patch_2`** in every alphabetical index, where the engine ranks
  it higher. No such forge exists today.

### 3.7 Smaller duplicates

- **The memory cap.** Three copies of the Windows Job Object code exist (`grw2grb.memory_cap`,
  `grw_entities.memory_cap`, `id_census.memory_cap`); `grw_cell` and `grw_materials` borrow one. The
  heavy *GRB* readers have none: `rig_census`, `skeleton_reflex`, `reflex3_write --selftest`,
  `clothbind`. The cap was added on 2026-10-10 after a throwaway analysis script took about 11 GB
  (`grw2grb.memory_cap`'s docstring).
- **Finding things.**
  - ATK: `atk_bridge.find_atk`, reused by `data_inspect.find_lzo`, `grw_mesh` and `id_census`;
    `atk_hashes` takes an explicit folder.
  - The GRB install: `atk_bridge.candidate_grb_installs` (by `GRB.exe`).
  - The rest: `grw2grb`/`grw_cell`/`tbf_patch` default to SylDesk's paths unless `--grw/--grb` or
    `GRW_INSTALL`/`GRB_INSTALL` is given; the others take `--install`.
- **GLB readers: three.** `rebind_check`'s own stdlib reader, ATK's SharpGLTF via `atk_bridge`, and
  Blender's via the bridge.
- **The unpack-folder model: two partial replays.**
  - `forge_inspect --folder` counts top-level files outside ATK's `IgnoredExtensions`.
  - `db_patch --sync` replays `DataFile.Serialize`'s lowest-number-wins selection.
  - ATK's forge repack takes a different set from either: a nine-extension **whitelist**. Both
    docstrings say so.
- **Vertex-format parsing.** `rig_census.joint_offset` tokenizes ATK's `VertexFormat` names (⟳ the
  tool-fix branch reuses it in `atk_bridge.summarize`). `grw_mesh` has its own Wildlands layouts.
- **Layering inversions.**
  - The container module (`data_inspect.find_lzo`) imports the ATK adapter to locate `lzo.dll`.
  - A Wildlands mesh converter (`grw2grb`) imports a Reflex3 writer for its container compressor.
  - The cloth mapping reader (`clothmap`) imports the rig census for its install index.
  - ⟳ The tool-fix branch adds `atk_bridge` → `rig_census`.

  None of these is a bug. They show which shared layers are missing.

---

## 4. What we still hand to ATK

| Step | ATK piece (1.3.1) | What we have instead |
| --- | --- | --- |
| **Repack a forge** | `ForgeFile.Serialize`, GUI | **nothing.** Every writer stops at "repack with ATK" |
| Unpack a forge to a folder | `ForgeFile.Deserialize`, GUI | in-place reads (`data_inspect --forge --extract`, `rig_census`); no unpack-folder writer |
| Rebuild a container from its unpack folder (the DB container) | `DataFile.Serialize` | `db_patch --sync/--compare` **predict** it; cloth, skeleton and GRW containers we already build ourselves |
| Write an edited mesh into a `.data` | `MeshFromGLTF` + `Mesh.WriteToFile`, GUI | `atk_bridge --import` is a dry check only |
| Export a mesh to GLB | `CreateGLTF` | ATK's code, driven headlessly by `atk_bridge --export` |
| Texture import/export (DDS ↔ TextureMap) | Texture Viewer, GUI | nothing (`grw2grb` converts GRW TextureMaps but has no DDS codec) |
| XML round trip (BuildTable, EntityBuilder, Material, TextureSet, LODSelector) | `ToXml` / import | export headless via `atk_bridge --xml`; import is GUI-only |
| Read GRB Mesh, Skeleton, BuildTable | ATK's readers | partial own: the `VertexFormat` joint offset, Bone records, BuildTable row scans |
| Name dictionary, file list | `hashes.hl`, `Lists\GhostReconBreakpoint.gfl` | `atk_hashes` extracts the first; `reference/grb-bone-names.tsv` is ours |
| LZO for Wildlands | `Libs\lzo.dll` | a pure-Python LZO1X decoder already exists (§3.4) |
| Backups | `Backups\`, copy-once | **not a restore point**. We copy the live forge ourselves |

## 5. What we do that ATK does not

| Area | Ours | ATK 1.3.1 |
| --- | --- | --- |
| **Cloth** | full MotionCloth read and byte-exact rewrite; render↔sim mapping **decode** (`clothmap`) and **encode** (`clothbind`); gravity edits; cloth containers rebuilt **identical to vanilla** (`clothwrap`) | its cloth reader is gated off for GRB (`SoftBody.SupportedGames`); GRB cloth repacks as opaque bytes |
| **Reflex3** | read every record type; write, edit, generate, `--append`, splice (`reflex3`, `reflex3_write`) | Mirage-only parser; GRB keeps an opaque blob |
| **Skeleton bones** | add Bone records from a spec (`skeleton_bones`) | its glTF importer reads bones only for meshes |
| **Gameplay DB** | decode the `DBContainerEntry` records, typed repoints, repack prediction (`db_inspect`, `db_patch`) | unpacks and repacks it, no `DB*` classes |
| **Prefetch (145)** | read and **write** records (`prefetch_inspect`, `prefetch_write`) | 1.3.1 repacks the stale table it unpacked (1.3.5 is reported to support it) |
| **Wildlands** | read containers and meshes; convert meshes, textures, entities, materials, terrain materials and collision; transplant world cells; re-ID; terrain `.tbf` read and patch | no Wildlands at all |
| **Havok** | read TAG0; convert GRW MeshShape trees to GRB's SDK layout | — |
| **Cross-checks** | forge diff and conflicts by ID; unpack-folder sync check; rig census; rebind pre-flight; ID census across installs | — |
| **Vanilla-exact containers** | `clothwrap`'s compressor reproduces Ubisoft's blocks | its compressor writes a different raw rule plus its own trailer |

---

## 6. What this means for the design

- **The base layers exist, scattered.** All of these are written and proven, mostly more than once:
  forge index, entry read, `CFD` read and write, Oodle both ways, LZO both ways, `.data` walk and
  rebuild, prefetch, type ids. A core library starts by **consolidating**, not writing.
- **The two writer disagreements must be settled before anything builds on them:**
  - the compressor policy (§3.3);
  - the "which copy wins" rule (§3.6).
- **The single biggest gap is the forge writer.** The second is mesh and texture write-back. Both are
  ATK's today.
- **The house's verification culture is the asset to keep.** Byte-exact round-trips over vanilla,
  refuse-don't-guess, read-back-before-keep, and twin comparisons are why these tools can be trusted.
  The design keeps every one of them as a gate.

Next: [`toolkit-design.md`](toolkit-design.md).
