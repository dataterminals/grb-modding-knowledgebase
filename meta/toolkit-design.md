# Our own toolkit — a design sketch

> **Status: design notes, 2026-12-01. Nothing here is decided, and no code was written for it.**
> The language, the name and when the forge writer starts are the maintainer's decisions. They are
> listed in [§11](#11-decisions-for-the-maintainer). Recommendations are marked as such.
> The toolkit's name is a placeholder throughout: **`<toolkit>`**.

**Where this sits.** The KB's long-term arc has three horizons:
1. research how GRB works through modding;
2. write it up as a textbook;
3. build our own GRB-specific dev tooling.

The tooling would work the way the Anvil Toolkit (ATK) does, but it would be entirely ours. This page
starts the third horizon. It builds on [`toolkit-census.md`](toolkit-census.md), which records what
our 37 tools already implement and where they repeat or contradict each other. The near-term
objective inside the arc is unchanged ([`project-goal.md`](project-goal.md), the poncho). Nothing
here should pull install windows or attention away from lane 2's in-game tests.

**Ground rules this design keeps:**
- **The KB's docs are the specification we implement.** That means
  [docs/02](../docs/02-forge-file-format.md), [docs/03](../docs/03-data-and-resources.md),
  [docs/06](../docs/06-game-load-and-reassembly.md), the reference pages and the research log.
- **ATK's output is what we verify against, and its source is what we read.** We never copy its code.
- **Vanilla bytes are the gold standard.** ATK's output is the second opinion.
- **ATK gets the credit as the format reference.** It is Kamzik123's work, and most of the format
  knowledge in this KB was first read out of it.

---

## 1. ATK as a reference point (structure only)

ATK 1.3.1 (`E:\Anvil Toolkit\AnvilToolkit.dll` on SylDesk) was decompiled with `ilspycmd -p` into a
scratch folder on 2026-12-01: 896 files. What follows describes how it is organised, in our own
words. No decompiled code was copied into this repo.

### 1.1 How ATK carves up the work

| ATK area | What it holds | Our equivalent today |
| --- | --- | --- |
| `Containers` | forge reader/writer (one serializer per forge version, picked by a `Game` switch: 25, 27, 29, 42), `FileSet`, `ForgeEntry`, the `.data` container (`DataFile`), the block codec (`CompressedFileData`, `DataBlock`, `CompressionInfo`), container metadata blocks (names, signature), `PrefetchingFileInfos` | `forge_inspect`, `data_inspect`, `clothwrap`/`reflex3_write` builders, `prefetch_*` |
| `Compressions` | one dispatcher from the algorithm byte to a codec; Oodle through `DllImport` with a resolver pointed at the selected game's exe folder; LZO, LZMA2, Zstd, LZ4 | `data_inspect.Oodle`/`Lzo`, two Oodle compressors, the pure LZO in `prefetch_*` |
| The resource model (`ScimitarClass`, `ScimitarClassReader`, `ScimitarClassRegistry`) | every resource is a "Scimitar class": a CRC32 type hash, a 64-bit ID, a game, a header. A reader reads the header, then dispatches on the type hash through one static registry of about 320 types | nothing shared: each tool knows its own types |
| Per-type classes (`Models`, `Physics.MotionCloth`, `Tables`, `Materials`, …) | `Read`/`Write` per type. Each class declares statically what the GUI does with it (`FileActionType`: XML, mesh viewer, texture viewer…) and, optionally, which games it supports (`SupportedGames`) | `motioncloth`, `reflex3`, `grw_*`, … |
| `Schema` | a generic, schema-driven XML exporter for types with no hand-written class | none |
| `FileHandler` + `Windows` | the GUI: dispatch on the action type, the WPF Game Explorer and viewers | the tkinter inspectors, the Blender add-on |

### 1.2 What is worth imitating

- **One registry keyed by type id, with capability flags per type.** "What can be done with this
  resource, for which game" becomes data, not scattered `if`s. We would add the KB's own flag: is this
  codec **verified** (round-trips vanilla), **read-only**, or **inferred**?
- **Clean separation** of container, compression and resource. ATK's container code never needs to
  know what a Mesh is.
- **Version-dispatched serializers.** One reader and writer per on-disk version, chosen explicitly.
  This is how a Wildlands (CFD v1, LZO) and a Breakpoint (CFD v3, Oodle) container share one module.

### 1.3 What to avoid, each observed in the decompile or the bridge

| Trap | Where we met it |
| --- | --- |
| **Two sources for "which game"**: a `Game` parameter *and* a global `DataStorage.ActiveGame` that defaults to Black Flag | `atk_bridge` gate 4: the mesh importer silently drops a colour channel |
| **UI inside the library**: modal dialogs from import code, an STA requirement for XML, a relative-path file list that offers a download | `atk_bridge` gates 5–7 |
| **Readers that catch their own exceptions** and return a half-built object with `Failed` set | `atk_bridge` gate 3 |
| **The repack writes straight over the target forge** (`FileMode.Create` on the live file); no temp file, no backup of the forge | 2026-10-04 log entry; re-read 2026-12-01 |
| **Copy-once backups.** `Backups\` keeps the *oldest* state forever | 2026-09-23 log entry |
| **Non-reproducible output.** Each index record carries the repack time (`TimeStamp`) and a CRC64 of the **absolute path** of the unpacked file (`UMACHash`). The same folder repacked twice, or from another path, gives different bytes | re-read in `DataFile.CreateForgeEntry` / `FileSet.WriteToFile27`, 2026-12-01 |
| **The index is regenerated from scratch.** Ubisoft's per-entry fields (UMAC hash, revisions, flags) are not carried over, and a fixed 880,000-byte zeroed folder table follows the info table. The game boots with it anyway | 2026-10-04 log entry ("three writer layouts") |

### 1.4 Prior art beside ATK

The community's **GRB Mod Manager 1.15.7** (Fox77x) already repacks `*_patch_*` forges without ATK
([`grbmod-package-format.md`](../reference/grbmod-package-format.md#how-grb-mod-manager-1157-applies-it),
read, never run). Its safety sequence is a useful precedent:
1. a dry run of every operation;
2. a journal of the bytes it replaces;
3. pack, then verify;
4. an atomic swap;
5. SHA-1-verified backups, with a disk-space check before writing.

`<toolkit>` is a different thing: a research and authoring toolkit, not an end-user mod manager. It
should not fight the manager over the same forges (§6.6).

---

## 2. Principles

1. **The spec is the KB.** Each codec cites the doc section it implements. When code and doc disagree,
   one of them gets fixed in the same change, and the research log says which.
2. **Every codec proves itself on vanilla.** A writer ships with a round-trip test over real game data:
   parse, re-emit, compare byte for byte. The house already works this way: `clothwrap` 361/361,
   `reflex3_write` 204/204, `grw2grb`'s twins, `terrain_material`'s banks. The test runs from one
   command and records which corpus and which Oodle DLL it ran against.
3. **Deterministic output.** The same inputs give the same bytes, on any machine and from any path.
   That is what lets a hash prove a step, and lets a second run reproduce the first (`lane2a`'s
   `build_lane2a.py` already relies on it).
4. **Refuse, don't guess.** Stop with a named reason on:
   - an incomplete walk;
   - a table that disagrees with its data;
   - an ambiguous name;
   - an unresolved reference;
   - a shadowed ID being overridden in only one family.

   `clothwrap`, `db_patch` and `grw_cell` already do this.
5. **Read back before keeping.** Every writer re-reads what it wrote through the reader, and compares.
6. **The library has no UI and no globals.** Functions take an explicit context (game, install,
   Oodle). They raise on failure and report where a partial read stopped (`data_inspect.walk`). Only
   front ends print.
7. **Verified, inferred, untested in game** are first-class. A codec's status is data. The CLI prints
   it, and an untested-in-game write says so on every run.

---

## 3. The core library: layers and module boundaries

```
L5  front ends    cli/ (first)        gui/ (later)        blender bridge (sibling)
                     │                    │                     │
L4  install       discover · catalogue (docs/06 priority) · resolve · backup · apply (the only
                  code that may touch an install)
                     │
L3  resources     registry (type id → codec, status, games) · cloth · skeleton+reflex3 · db ·
                  mesh · texture · havok · world (the Wildlands port) · prefetch records
                     │
L2  container     forge (index, entry stream, writer) · cfd (block codec, v1/v3) · data (walk,
                  metadata table, rebuild) · prefetch table (145) · unpack folder (ATK's layout)
                     │
L1  codec         oodle (game DLL, compress policies) · lzo (pure, DLL optional) · adler32 seed 0
                     │
L0  base          ids (FileId, ClassId, TypeId, CRC32, CRC64) · type-name table · binio cursor ·
                  guards (memory cap, heavy-job lock, output-path guard) · manifest

side: oracle/atk  today's atk_bridge. ATK as a second opinion in tests, and a transitional reader
                  (Mesh, BuildTable, glTF) until our own codecs exist. Never a writer.
```

**Dependency rule.** A layer imports only from layers below it. That removes the three inversions
the census found (§3.7 there): the container module locating ATK, a mesh converter borrowing a
Reflex3 writer, the cloth reader borrowing the rig census.

**Packaging (an option, not a decision).** A package `tools/<toolkit>/` inside this repo, next to the
existing scripts. The scripts keep their names and CLIs and import from the package. They already
put `tools/` on `sys.path`, so nothing else changes for a user. A separate repository can come later,
once there is something to release.

### 3.1 Where today's code would move

| Target module | Comes from | Notes |
| --- | --- | --- |
| `base/ids` | the five CRC32 helpers; `rebind_check.name_to_hashes` (bone rules); a CRC64 matching ATK's `ComputeCRC64` for parity tests | one `crc32_name()` with a documented encoding; ASCII-only names stay an error |
| `base/types` | `data_inspect.KNOWN_TYPE_NAMES` ∪ `forge_inspect._TYPE_NAMES` ∪ the inline constants | **generated from** [`reference/resource-type-ids.md`](../reference/resource-type-ids.md), so the doc and the code cannot drift |
| `base/guard` | the three `memory_cap` copies; a new heavy-job lock; an output-path guard | applied by default in every front end, not opt-in per tool |
| `base/binio` | `grw2grb._R`, `grw_mesh.Reader` and the many `struct.unpack_from` cursors | small; worth it only once codecs move |
| `codec/oodle` | `data_inspect.Oodle`/`find_oodle`; `clothwrap._compressor`; `reflex3_write._compress_cfd` | compress takes an explicit **policy** (§7.2) |
| `codec/lzo` | `prefetch_inspect.lzo1x`, `prefetch_write.lzo1x_compress`; `data_inspect.Lzo` as an optional fast path | removes the ATK install as a dependency of Wildlands reads, if the pure decoder holds (census §3.4) |
| `container/cfd` | `data_inspect.read_cfd`; `clothwrap.build_cfd`; the `_compress_cfd` header code | one writer; the 32768/32768 header and the seed-0 Adler-32 become invariants (§6.5) |
| `container/data` | `data_inspect.walk`/`header_len`/`class_id`; `clothwrap.meta_rows`/`rebuild_container`; `reflex3_write.splice_payload`/`_patch_meta`; `grw2grb.build_container` | one `Container` object: frames + metadata rows, `replace(resource)`, `add(resource)`, `to_bytes(policy)` |
| `container/forge` | `forge_inspect.forge_entries`/`parse_forge_index`; `skeleton_reflex.skeleton_entries`; `db_patch._forge_entry` | one walker with filters; the **writer** is new (§5) |
| `container/prefetch` | `prefetch_inspect` (read), `prefetch_write` (write, `make_record`) | already clean; moves almost as is |
| `container/unpack` | `forge_inspect --folder` (sync); `db_patch --sync` (selection replay) | **one** model of ATK's unpack folder: naming, the nine-extension whitelist, lowest number wins |
| `resources/cloth` | `motioncloth`, `clothmap`, `clothbind`, `clothwrap`'s wrap/gravity code | `cloth_inspect` becomes a front end |
| `resources/skeleton` | `reflex3`, `reflex3_write` (blob codec), `skeleton_bones`, `skeleton_reflex` (survey) | |
| `resources/db` | `db_inspect`, `db_patch` (record codec and handle repoint) | |
| `resources/mesh` | `rig_census.joint_offset` (`VertexFormat`), `grw_mesh` | a GRB mesh codec of our own is a later milestone (§4, step 7) |
| `resources/havok` | `havok_tag` | |
| `resources/world` | `grw2grb`, `grw_entities`, `grw_materials`, `grw_reid`, `terrain_material`, `tbf_read`, `grw_cell` | the Bolivia port. It moves last and as a unit, because it is the most interlinked |
| `install/catalogue`, `install/resolve` | the seven indexes of census §3.6 | **one** rule: the priority from docs/06, with ties and shadows *reported*, never silently chosen |
| `install/discover` | `atk_bridge.find_atk`/`candidate_grb_installs`, `grbblend.find_blender`, the `GRB_INSTALL`/`GRW_INSTALL` defaults | |
| `install/backup`, `install/apply` | `tbf_patch apply/revert` (SHA-guarded both ways) is the model | new code otherwise |
| `oracle/atk` | `atk_bridge`, `atk_hashes` | |
| `cli` | every `main()` | `<toolkit> forge …`, `<toolkit> data …`, `<toolkit> cloth …` |

---

## 4. Extraction order: the current tools keep working at every step

The method is a strangler: each step moves code into the package and leaves a **shim** under the old
name, so `import data_inspect`, `data_inspect.walk(...)` and every documented command line keep
working. Each step has a **gate**: the outputs before and after must be identical, and the existing
self-tests must pass. No step changes behaviour. Where a step *finds* a behaviour worth changing
(§3.3 and §3.6 of the census), that change is a separate, logged step.

**Step 0: a golden harness (no moves).**
- **What it does:** runs the read-only commands over a fixed corpus and stores each output's
  SHA-256, plus the small text outputs, outside the repo.
- **The commands:** `data_inspect`, `forge_inspect --csv`, `reflex3 --raw`, `clothmap`,
  `prefetch_inspect`, `motioncloth --roundtrip`, `db_patch --compare`.
- **The corpus:** copies, never install paths. `D:\GRB_Backups\2026-11-30_lane2a\source\` already
  holds 8 extracted containers and four 145 tables. The poncho-rig staging holds skeletons. A few
  small forges can be copied in one announced install window.
- **Gate:** the harness runs twice with identical results.

**Step 1: `base` + `codec`.**
- **Moves:** one type table (generated from the KB page), one CRC32 helper, one memory cap, the
  Oodle decompressor and both compressors.
- **Policy rule:** each compressor is kept as a named policy under its current behaviour.
  `reflex3_write` keeps `LEGACY_NORMAL` for now.
- **Shims:** `data_inspect.Oodle`, `clothwrap._compressor`, `reflex3_write._compress_cfd`.
- **Gate:** the golden harness; `clothwrap --selftest` 361/361; `reflex3_write --selftest`
  204/204 (an install read: one hub window); `grw2grb selftest` unchanged.

**Step 2: `container`.**
- **Moves:** one forge walker, replacing the four (census §3.1), and one `.data` `Container`,
  replacing the three rebuilders (§3.2).
- **Shims:** `forge_inspect.forge_entries`/`parse_forge_index`,
  `skeleton_reflex.skeleton_entries`, `db_patch._forge_entry`, `clothwrap.rebuild_container`,
  `reflex3_write.splice_payload`, `grw2grb.build_container`.
- **Gate:**
  - `forge_inspect --csv` byte-identical on every forge of SylDesk's install (one window);
  - the golden harness;
  - every self-test;
  - a cloth and a skeleton rebuilt through the new `Container` give the same bytes as before.

**Step 3: `install/catalogue` + `resolve`.**
- **What it builds:** one resolver with the docs/06 priority. It returns the winning entry, every
  shadow, and an explicit `tie` when two priority-0 forges hold the same ID. The engine's winner
  for that case is still open.
- **First pass, report only:** run the old indexes and the new resolver side by side over both
  installs and list every ID whose answer differs. The census predicts `entity_skeletons`' base-first
  rule and the shadowed cloths.
- **Second pass, switch:** a logged, separate commit after the report is read.
- **Gate:** the difference report, explained line by line.

**Step 4: the resource registry, then the codecs, one family per step.**
- **The order:** prefetch → skeleton/Reflex3 → cloth → DB → Havok → the world port.
- **The gate is each family's own self-test:** `clothbind --selftest`, `clothwrap --selftest`,
  `reflex3_write --selftest`, the port's twin self-tests, and the golden outputs.
- **The cloth family moves only while no cloth test is staged,** or after STEP 1 / E1 have run, so
  a staged file can always be rebuilt by the code that made it.

**Step 5: the CLI.**
- **What it is:** one entry point, `<toolkit> <family> <verb>`.
- **The old scripts** become two-line shims that call it with the same arguments, and their
  documented examples stay valid.
- **`tools/README.md`** gains a table from old command to new.

**Step 6: the forge writer.** The milestone, in §5. It needs steps 1–3. It can start once step 2
has landed, in parallel with steps 4–5.

**Step 7 onward, the rest of ATK's ground:**
- unpack-folder write (ATK's layout, so ATK and our tools can share a folder);
- our own GRB Mesh codec, with ATK as the oracle, which retires the transitional readers;
- GLB import and export;
- DDS ↔ TextureMap;
- BuildTable read and write;
- a GUI.

**Timing.** Steps 1–5 touch most of `tools/`. They start only after the 2026-12-01 tool-fix branch
has merged (it merged on 2026-12-02), and they should never overlap a session that is editing `tools/`.

---

## 5. The forge writer: our biggest milestone

Repacking is the step we still hand to ATK, and every writer in the census ends there. Owning it means:
- a modder's whole round trip (edit → container → forge) runs through code we can read, test and fix;
- the prefetch records and the shadowed-ID rule can be applied at pack time instead of by hand;
- the output can be deterministic.

### 5.1 What it writes (from the KB, not from ATK's code)

The v27 layout is in [docs/02](../docs/02-forge-file-format.md#verified-header-layout-from-forgefileserialize27--deserialize27):
- the `scimitar` header, with the first FileSet at offset 1,094;
- FileSets of 20-byte offset records and 192-byte info records;
- the entry payloads;
- the file padded to a 32 KB boundary.

The 2026-10-04 log entry records **three writer layouts that the game accepts or ships**:

| Layout | FileSets | After the info table | Index fields |
| --- | --- | --- | --- |
| Ubisoft | 2, the second an empty reserve | a folder table with `_Lost&Found` | Ubisoft's own |
| Ubisoft's 2023 Vulkan forges | 1, capacity N+2 | — | — |
| ATK | 1 | an 880,000-byte zeroed folder table | `UMACHash` = CRC64 of the unpacked file's path; `EntriesCount` counts files ATK then drops |

The game boots with ATK's layout.

### 5.2 Two modes

- **ATK-parity mode.** This reproduces ATK 1.3.1's choices exactly:
  - the same file selection: top-level files, the nine-extension whitelist, sorted by the number
    before `_-_`, the lowest number winning an ID;
  - one FileSet, the 880,000-byte zeroed folder table, the same field values;
  - `TimeStamp` and `UMACHash` taken as **inputs**.

  Given ATK's timestamp (read from its output) and the same absolute path string, our bytes should
  equal ATK's **byte for byte**. This mode exists to prove the writer, not to be used day to day.
- **Preserve mode** (the default once proven). It writes like ATK where it must, but it **carries
  each unchanged entry's index record from the source forge** (Ubisoft's UMAC hash, revisions,
  timestamp, flags). It gives new and changed entries deterministic values: a fixed timestamp, and a
  path-independent hash, or none. Its output depends only on its inputs. **Inferred:** the game
  ignores these index fields, since ATK's regenerated ones boot. Preserve mode does not depend on it.
  It is simply the least surprising choice.

### 5.3 How it proves itself: a ladder, and no rung is skipped

| Rung | What runs | Where | Passes when |
| --- | --- | --- | --- |
| **P0** Re-emit vanilla | read a vanilla forge **copy**; write it back from its own entries in preserve mode | offline; copies on `D:\GRB_Backups\…` | byte-identical to the source, or every difference listed and explained (expect: the reserve FileSet and folder table, if we choose not to reproduce them; then reproduce them) |
| **P1** ATK parity | the maintainer repacks a **copied** unpack folder with ATK, into a forge file outside the install; we pack the same folder in parity mode | a staging folder outside the install; ATK run by the maintainer, not by a session | byte-identical to ATK's output |
| **P2** Cross-read | our forge read by our reader, by ATK's reader (`atk_bridge`, read-only), and checked by `forge_inspect --folder` | offline | three readers agree; `--folder` IN SYNC |
| **P3** In game | the maintainer swaps one tiny forge (a single texture override in a patch forge) into SylDesk's install with a verified backup in place; boot, load, look; restore the backup and confirm the original hash | install window, the maintainer at the keyboard | the game loads it; the restored forge's SHA-256 equals the backup |
| **P4** Install writes | only now does `install apply` gain forge writes, behind the flags in §6 | — | — |

**The P1 corpus, smallest first:**
1. an unmodified unpack of a small patch forge;
2. the same, plus one replaced `.data`;
3. the same, plus one **new** ID and its 145 record;
4. the DB container case;
5. `DataPC_Resources_patch_01`, streamed under a memory cap.

Each P1 case is also a regression test from then on.

### 5.4 Rules for the writer itself

- **Stream; never hold a forge in memory.** Copy each entry in chunks, and build the index
  separately. Forges run from KB to 23 GB base, and a heavily modded resources patch reached about
  38 GB.
- **Write to a new file. Never open an existing forge for writing.** The writer's output path must
  not exist (`--out`), or it is the temporary file of an `install apply` (§6.3).
- **Check the plan before writing a byte.** The checks:
  - every ID once;
  - every `.data` passes the container lint (§6.5);
  - every new ID has a 145 record, or the plan says why not;
  - every shadowed ID overridden in one family is flagged;
  - the filename follows docs/06's patch-forge rules (starts with `Data`, `_patch_<N>`).
- **Verify after writing:**
  - re-read the index;
  - hash every entry against the plan;
  - check the padding.
- **Out of scope for v1:** other forge versions (25, 29, 42), multi-FileSet output beyond what P0
  needs, and compression at the forge level (entries are already compressed containers).

---

## 6. The safety model

### 6.1 Write tiers

| Tier | Target | How it is reached |
| --- | --- | --- |
| T0 | stdout, reports | always |
| T1 | an explicit `--out` file or folder | any write command, after a dry run (§6.2) |
| T2 | a staging unpack folder **outside** the install | explicit `--out` |
| T3 | **the install** | only `<toolkit> install apply`, with `--write` and the target named |

**The output-path guard** refuses any T1/T2 output under a detected install root, including its
`Extracted\` tree. A tool can never write into the install by being handed a path. That is how the
toolkit keeps "never write into the install implicitly": not by policy text, but by a check that
runs first.

### 6.2 Dry-run by default

Every command that writes prints its **plan** and exits:
- each input, with its SHA-256;
- each output, with its size;
- what changes, per entry or resource.

`--write` carries the plan out. A plan can be saved (`--plan out.json`) and applied later. Applying
it re-checks every input hash first, so nothing changed in between goes unnoticed.

### 6.3 Install writes (T3)

`install apply` is the only code path that touches an install. It runs this sequence, and stops at
the first failure:
1. **Check what is running.** Refuse if `GRB.exe`, `GRB_vulkan.exe`, `AnvilToolkit.exe` or the mod
   manager is running. A forge edited while the game launched was read corrupt (2026-07-02).
2. **Back up, and verify the backup.**
   - Make our own copy of each target file: dated, with a SHA-256 manifest (§6.4).
   - Refuse if there is none, or if its hash does not match the live file. ATK's `Backups\` never
     counts.
3. **Check free disk space.** Count the new file, the backup, and the largest forge once more, the
   way the mod manager's formula does. A 38 GB forge needs real room.
4. **Write** to `<forge>.<toolkit>.tmp` on the same volume.
5. **Verify** the temporary file against the plan (§5.4).
6. **Swap atomically** (`os.replace`), and keep the previous file until the swap is confirmed.
7. **Re-hash** the live file and record it in the manifest.

`install restore` puts a backup back and proves a full-file hash match. That is `tbf_patch revert`'s
pattern, generalized.

### 6.4 Backups

- **They are ours, in a folder we own.** The default is `D:\GRB_Backups\<date>_<label>\` on SylDesk.
- **Each has a manifest:** file, size, SHA-256, source path, when, why.
- **They are never overwritten or deleted by the tool.** A backup is "verified" only when its hash
  matches the live file at the moment of the write.
- **The base case is checked too:** on a modded install, the forge's "original" state is not
  vanilla, so the manifest also records whether the install was vanilla.

### 6.5 Invariants learned in game become lint rules

Every rule the log learned the hard way becomes an automatic check, run on every write and available
on its own as `<toolkit> lint <file>`:
- a CFD header has version 3, algorithm 3 and **32768/32768**. A 0 froze GRB at the splash
  (2026-10-09).
- block Adler-32 is seeded 0;
- the walk ends on the last byte, and the metadata rows agree with the frames;
- no ATK MetaData trailer is left in a container we wrote;
- a new patch-forge entry has its 145 record. This is verified for world cells and inferred for the
  rest.
- a shadowed ID overridden in one family only is flagged. This was observed to hang, then made
  suspect; STEP 1 retests it.
- a patch-forge filename follows the parser's rules.

Each rule carries its status and the log entry it came from, so a rule that later proves wrong is
retired with a reason, not quietly dropped.

### 6.6 Living beside other tools

- **The mod manager.** If a forge carries the manager's records journal or `_GRBbackups\`, a forge
  write would drop its edits on the next ATK-style rebuild. The plan says so loudly. Exporting a
  `grbmod` package instead of packing a forge is a later option.
- **ATK unpack folders.** Before anything treats an unpack folder as the source of truth, the
  toolkit checks it with the unpack model (`container/unpack`): in sync with the forge, and nothing
  a repack would silently revert.

### 6.7 One heavy job at a time, with a memory cap

- **A lock file in a user-level folder** (not the repo, not the install) admits one heavy job at a
  time: a whole-install sweep, a forge write, a census. A second one waits or refuses.
- **Every front end applies a Job Object memory cap by default** (2 GB, configurable). This is the
  cap `grw2grb` has carried since a stray regex took about 11 GB.
- **IO streams.** No whole-file reads of forges, and no regex over a whole forge.

---

## 7. Oodle

### 7.1 Always the game's own DLL, never ours

- **Never ship it.** `<toolkit>` never ships, vendors, downloads or commits `oo2core_*_win64.dll`.
  Not in the repo, not in a release, not in an `.exe` build. It is licensed with the game, not with
  us. Every tool already follows this.
- **The resolver's order:**
  1. an explicit `--oodle`;
  2. an environment variable;
  3. the GRB install root (the folder of `GRB.exe`, which is where ATK resolves it too);
  4. a walk up from the input file.

  The DLL found, its version and its SHA-256 go into every manifest, because compressed output
  depends on the exact compressor.
- **Byte-exact claims name their DLL.** "Identical to vanilla" was measured with the DLL GRB ships on
  SylDesk (2026-11-30). A different DLL may compress differently. The self-tests record it.

### 7.2 Compressor policies

The three behaviours in census §3.3 become three named policies:

| Policy | Level | Raw rule | Use |
| --- | --- | --- | --- |
| `UBISOFT` | Mermaid SuperFast | raw unless ≥ 10 % saved | **the default**: reproduces vanilla |
| `ATK` | Mermaid SuperFast | raw unless smaller × `CompressionRatio` (1.0) | parity tests against ATK |
| `LEGACY_NORMAL` | Mermaid Normal (4) | raw unless smaller | what `reflex3_write`, `skeleton_bones`, `grw2grb` and `grw_cell` write today |

Moving those four tools from `LEGACY_NORMAL` to `UBISOFT` is a separate, logged step. Container
contents are unchanged by it; only the compressed bytes change. Anything already staged or tested in
game (the poncho rig, the Bolivia W-tests) keeps a record of which policy built it.

### 7.3 The other codecs

- **LZO (Wildlands).** Use our pure-Python LZO1X, with ATK's `lzo.dll` as an optional speed-up. That
  removes "an ATK install" from the requirements of every Wildlands read, once a sweep shows the pure
  decoder reproduces the DLL's output on every block.
- **fast-LZMA2** stays inside the ATK adapter. It exists only to read ATK's own dictionary.

---

## 8. Language and runtime

### 8.1 What the choice has to serve

1. **Speed on about 60 GB of forges.**
2. **Distribution** to modders who do not program.
3. **Reuse** of the 15,817 lines and the verification culture we have.

Where the time goes, from what the KB has measured:
- **IO-bound:** forge indexes ("opens in a moment" on the 23 GB resources forge), and a whole-install
  skeleton scan ("a couple of minutes").
- **Native Oodle and disk speed:** copying a 23–38 GB forge is disk-bound in any language, and
  compression already runs in the game's native DLL.
- **Pure Python, the likely slow parts:**
  - LZO in Python;
  - per-vertex geometry, where `clothbind` and `clothmap` loop in Python (numpy is available);
  - parsing 61,000 DB records.

None of this has been benchmarked. That should come before any rewrite (§8.4).

### 8.2 The options

| | A. Stay in Python | B. A .NET core | C. A Rust core with Python bindings | D. Python now, native core later |
| --- | --- | --- | --- | --- |
| **Speed** | fine where IO- or Oodle-bound; slow in pure-Python codecs and per-vertex loops (numpy helps) | fast | fast; no runtime | Python until a benchmark says otherwise; then the hot layers (L1–L2, the forge writer) go native |
| **Distribution** | PyInstaller `.exe` (we already ship three); a `pip` package for the comfortable | a single-file `.exe`; needs or bundles the .NET runtime | one static CLI binary plus Python wheels (maturin) | as A, then as C or B |
| **Reuse** | all of it, unchanged | a rewrite of everything; Python tools keep working only through pythonnet, whose seven gates we already know | a rewrite of the core layers; the Python resource codecs keep working on top | all of it now; only measured hot spots are rewritten |
| **Who can contribute** | the widest: modders, Blender users, and Blender's own Python | C# developers, the ATK community | the narrowest | as A |
| **Risk** | performance ceiling; looser typing (add type hints and checks) | **closest to ATK's code.** Same language, same idioms, so the pull to copy decompiled code is strongest. A GUI in WPF or Avalonia is natural | the highest effort; FFI to Oodle via `libloading` is routine | two languages later, but behind one tested API and one corpus |
| **Installed on SylDesk** | Python 3.13, numpy, pythonnet | .NET SDK 8 and 10 | Rust (cargo 1.99) | — |

### 8.3 What makes any option safe: a language-neutral test corpus

Whatever we pick, the proof is the corpus, not the code. That means:
- the golden outputs (step 0);
- the self-test corpora;
- the forge-writer ladder (P0–P2);
- the lint rules.

All of these are kept as **data plus expected hashes**, readable from any language. A Rust or .NET
core then has to pass the same corpus the Python one passes before it replaces anything.

### 8.4 Recommendation (the maintainer decides)

**Recommended: D.**
- **Build the core library in Python now,** with strict layer boundaries, type hints and the
  language-neutral corpus.
- **Benchmark once the forge writer passes P1.** The four cases: index all forges; stream-copy the
  resources forge; decompress and walk every container of `DataPC.forge`; bind a cloth.
- **Port only what the numbers point at.** If and when a native core is warranted, **prefer Rust with
  PyO3** over .NET:
  - it gives modders one static binary;
  - it keeps our code at arm's length from ATK's C# idioms;
  - the Python codecs keep working on top.
- **.NET's real advantage is a GUI.** If a GUI becomes the priority before speed does, that tips
  toward .NET (or toward a Python GUI), and is worth re-weighing then.

---

## 9. The name

A placeholder, **`<toolkit>`**, until the maintainer names it. Things to weigh when they do:
- **avoid "Anvil"** (ATK's) and Ubisoft's trademarks (Ghost Recon, Breakpoint) in the name itself;
- check it is free where we might publish it (PyPI, crates.io, GitHub);
- **keep it pseudonymous-safe:** nothing tied to a real name or handle.

## 10. Credit, provenance, licence

- **ATK credit.** ATK (Kamzik123) is credited as the format reference in the README and in each
  codec's docstring, beside the KB page it implements.
- **Code cites the KB, not ATK.** Code comments cite KB pages and log entries, not decompiled
  line numbers. The KB pages cite ATK.
- **The decompile stays out of the repo.** It lives in a session's scratch folder; it is never
  committed and never pasted.
- **Licence.** The repository has no `LICENSE` file today. A toolkit meant for other modders needs
  one. That is the maintainer's call.

---

## 11. Decisions for the maintainer

| Decision | Options | Recommendation |
| --- | --- | --- |
| **Language** | A Python · B .NET · C Rust + Python · D Python now, native later | **D**, with Rust + PyO3 if a native core is ever warranted (§8.4) |
| **Name** | — | the maintainer's |
| **When the forge writer starts** | (a) after extraction step 2 (one forge module to build on) · (b) now, standalone · (c) after lane 2's STEP 1 / E1 have run in game | **(a)**: P0 needs no install window and no ATK. It should not take an install window from lane 2 before STEP 1 / E1 have run |
| Where the code lives | `tools/<toolkit>/` in this repo · a new repository | in this repo until there is a release |
| Default compressor for our writers | keep `LEGACY_NORMAL` · move to `UBISOFT` | `UBISOFT`, as its own logged step |
| ATK-parity runs (P1) | the maintainer runs ATK on copies · a session drives ATK headlessly through `ForgeFile.Serialize` | the maintainer runs ATK. The bridge's read-only policy stays as it is |
| Licence | — | needed before any release |

## 12. Risks

- **Scope creep away from the poncho.** Mitigation: extraction runs in its own lane, and it takes no
  install windows while lane 2's tests are staged.
- **A refactor that changes behaviour silently.** Mitigation: the step-0 golden harness; shims; one
  behaviour change per logged step.
- **The temptation to copy ATK.** Mitigation: §10. The decompile is read to write KB pages, and code
  is written from KB pages.
- **Byte-exactness tied to one Oodle DLL.** Mitigation: manifests record the DLL. A game update
  re-runs the corpus.
- **Disk.** A forge write plus its backup can need about three times the forge's size. Mitigation:
  the free-space check (§6.3).

---

*Sources for this page: [`toolkit-census.md`](toolkit-census.md); [docs/02](../docs/02-forge-file-format.md),
[docs/04](../docs/04-anvil-toolkit.md), [docs/06](../docs/06-game-load-and-reassembly.md);
[`grbmod-package-format.md`](../reference/grbmod-package-format.md); the research log (2026-07-02,
2026-09-23, 2026-10-04, 2026-10-07 (second), 2026-10-09, 2026-11-30 (third)); ATK 1.3.1 decompiled
2026-12-01 (structure read for this page; nothing copied).*
