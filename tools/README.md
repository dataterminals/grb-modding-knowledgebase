# Tools

Stdlib Python readers and writers for GRB's formats (and Wildlands', for the Bolivia port), plus
three click-to-run inspectors that need no coding. Each tool's module docstring has its full usage;
the sections below walk through most of them.

- **Read** tools never change a file. Some also export what they read (OBJ, XML, GLB, extracted
  resources) to a path you give.
- **Write** tools produce game-format files for you to repack with ATK, wherever you point them.
  None of them repacks a forge. Don't point one at live game files ([`../CLAUDE.md`](../CLAUDE.md)).
- **`tbf_patch.py apply` is the one exception:** it patches the install's terrain `.tbf` files, and
  it refuses to run without a verified backup.
- **`atk_repack.py` repacks forges, but only copies:** it runs ATK's own engine headless and refuses
  an output inside a GRB install or ATK's folder. **`mods_rebase.py`** works the same way.
- **`grb_profile.py switch` is the other exception:** it writes the install's patch forges, but only
  whole, hash-checked forges stored in a profile, and only over a live forge whose bytes are stored
  too. It refuses while GRB runs.
- **Run ⚠️** tools are the test harness ([`../meta/test-harness.md`](../meta/test-harness.md)). They
  act on a running GRB: launch it, read its memory, capture its frames, send it input, close it.
  Every live run needs the maintainer at the keyboard and their explicit yes.

| Tool | Area | Role | What it does |
| --- | --- | --- | --- |
| [`data_inspect.py`](#-grb-data-inspector--whats-inside-any-data) (+ GUI) | any resource | read | Lists the typed resources inside a `.data`, GRB or Wildlands; reads entries straight from a forge (`--forge`, `--extract`) |
| [`forge_inspect.py`](#️-grb-forge-inspector--whats-in-a-forge-and-do-two-mods-conflict) (+ GUI) | any forge | read | A forge's index: type histogram, a diff of two forges by file ID, and `--folder` (is an ATK unpack folder still its forge, byte for byte?) |
| [`prefetch_inspect.py`](#-prefetch_inspectpy--what-a-forge-preloads-alongside-each-entry) | any forge | read | A forge's PrefetchingFileInfos table (entry 145): what loads alongside each entry |
| [`prefetch_write.py`](#️-prefetch_writepy--give-new-or-overriding-entries-their-prefetch-records) | any forge | write | Prefetch records for new or overriding entries, copied from a donor forge |
| [`atk_bridge.py`](#️-atk_bridgepy--call-atks-own-readers-from-python) | ATK | read | Calls ATK's own readers from Python, headless: mesh summaries, GLB export, the `--import` write-back check, BuildTable XML |
| [`atk_hashes.py`](#-atk-hash-dictionary--turn-bone-numbers-into-bone-names) | ATK | read | Extracts ATK's name dictionary (276,087 names) to turn bone hashes into names |
| [`linkcheck.py`](#️-tools-documented-elsewhere) | the KB | read | Checks every relative link and `#anchor` in the KB's Markdown |
| [`cloth_inspect.py`](#-grb-cloth-inspector--what-is-this-cloth) (+ GUI) | cloth, lane 2A | read | Plain-language report on a cloth: its pieces, their cages, and the mesh each one drives |
| [`motioncloth.py`](#-grb-cloth-inspector--what-is-this-cloth) | cloth, lane 2A | engine | The exact MotionCloth reader and writer the cloth tools share; round-trips byte for byte |
| [`clothmap.py`](#-clothmappy--read-a-cloths-rendersim-mapping-and-prove-it) | cloth, lane 2A | read | Decodes a cloth's render↔sim mapping and proves it by rebuilding the visible mesh from the cage |
| [`clothbind.py`](#-clothbindpy--write-a-cloths-mapping-put-a-garments-cloth-on-a-new-mesh) | cloth, lane 2A | write | Encodes a new mapping: binds a render mesh to a donor cloth's cage (the rebind) |
| [`clothwrap.py`](#-grb-cloth-inspector--what-is-this-cloth) | cloth, lane 2A | write | Test edits to a cloth (gravity, diagnostics), and `--pack`: a `.Cloth` back into its donor's `.data` |
| [`skeleton_reflex.py`](#-skeleton-reflex-scanner--which-skeletons-carry-bone-physics) | bones, lane 2B | read | Finds the skeletons that carry Reflex3 bone physics |
| [`entity_skeletons.py`](#-entity-skeletons--what-rigs-does-this-character-or-item-use) | bones, lane 2B | read | Which skeletons a container assigns, and which resource assigns each |
| [`reflex3.py`](#-reflex3-decoder--read-a-skeletons-bone-physics-in-degrees) | bones, lane 2B | read | Decodes a skeleton's Reflex3 constraints: swing limits in degrees, mass, spring, gravity |
| [`reflex3_write.py`](#-reflex3-writer--edit-generate-and-splice-bone-physics-never-into-the-game) | bones, lane 2B | write | Round-trips, edits, generates and splices Reflex3 blobs |
| [`skeleton_bones.py`](#-skeleton-bones--add-bones-to-a-grb-skeleton-never-into-the-game) | bones, lane 2B | write | Adds bones to a skeleton from a JSON spec |
| [`rig_census.py`](#-rig_censuspy--which-bone-physics-rigs-actually-move-a-mesh) | bones, lane 2B | read | Which physics rigs actually move a mesh (weight painting, not assignment) |
| [`rebind_check.py`](#-rebind_checkpy--will-this-rebound-garment-actually-move) | bones, lane 2B | read | Does a rebound mesh's weight painting reach the bones Reflex3 drives? |
| [`blender/grbblend.py`](#-blender-bridge--drive-blender-from-a-terminal) | Blender | bridge | Drives Blender from a terminal: inspect, transfer weights, export a GLB for ATK |
| [`db_inspect.py`](#️-tools-documented-elsewhere) | gameplay DB, lane 4 | read | Lists, extracts and field-diffs the records in `DBContainerEntry` |
| [`db_patch.py`](#️-db-patch--one-checked-edit-to-an-aigameplay-record-never-into-the-game) | gameplay DB, lane 4 | write | One checked record edit, and what an ATK repack will change, before and after |
| [`grw_mesh.py`](#-grw_meshpy--read-a-ghost-recon-wildlands-mesh-no-atk-needed) | Wildlands, lane 6 | read | Reads a Wildlands mesh without ATK; writes OBJ |
| [`grw2grb.py`](#-grw2grbpy--convert-wildlands-meshes-and-textures-into-grbs-formats) | Wildlands, lane 6 | write | Converts Wildlands meshes and textures into GRB's formats |
| [`grw_entities.py`](#️-tools-documented-elsewhere) | Wildlands, lane 6 | write | Converts Wildlands world objects (Entity, EntityGroup, GridCell…) into GRB's serialization |
| [`grw_materials.py`](#️-tools-documented-elsewhere) | Wildlands, lane 6 | write | Converts Wildlands Materials and TextureSets to GRB templates |
| [`grw_reid.py`](#️-tools-documented-elsewhere) | Wildlands, lane 6 | write | Deterministic re-IDs for ported objects, and a rewriter for the references inside them |
| [`id_census.py`](#️-tools-documented-elsewhere) | Wildlands, lane 6 | read | Every ClassID in an install, and which IDs two installs share |
| [`havok_tag.py`](#-havok_tagpy--read-havok-tagfiles-convert-wildlands-meshshape-collision-to-breakpoints) | Wildlands, lane 6 | write | Reads Havok tagfiles; converts Wildlands MeshShape collision to GRB's |
| [`terrain_material.py`](#️-tools-documented-elsewhere) | Wildlands, lane 6 | write | Reads terrain materials in both games; converts Wildlands' onto GRB templates |
| [`tbf_read.py`](#️-tools-documented-elsewhere) | Wildlands, lane 6 | read | Reads and re-encodes terrain `.tbf` files, both games |
| [`tbf_patch.py`](#️-tbf_patchpy--lay-wildlands-terrain-into-breakpoints-as-a-reversible-patch) | Wildlands, lane 6 | write ⚠️ | Lays Wildlands terrain into GRB's `.tbf` heights; `apply` patches the install, behind a backup check |
| [`grw_cell.py`](#-grw_cellpy--transplant-whole-wildlands-cells-into-a-breakpoint-cell) | Wildlands, lane 6 | write | Assembles a Wildlands cell transplant into a GRB cell, as files for an ATK unpack folder |
| [`grb_launch_watch.py`](#️-tools-documented-elsewhere) | test harness, layer 1 | run ⚠️ | Launches or attaches to GRB, watches it load, screenshots it and sorts the outcome; undoes a lane's put-in on a hang |
| [`grb_harness.py`](#️-tools-documented-elsewhere) | test harness | run ⚠️ | The orchestrator: runs one test from a run spec, from put-in to take-out, and gives a verdict |
| [`grb_drive.py`](#️-tools-documented-elsewhere) | test harness, layer 2 | run ⚠️ | Captures GRB's frames, sends it input only while it's in front, and scores hem motion |
| [`grb_drive_pad.py`](#️-tools-documented-elsewhere) | test harness, layer 2 | run ⚠️ | A virtual Xbox 360 pad on the ViGEm bus, for `grb_drive.py --input pad` |
| [`grb_drive_wgc.py`](#️-tools-documented-elsewhere) | test harness, layer 2 | run ⚠️ | A Windows.Graphics.Capture grabber for `grb_drive.py --method wgc`; never run live |
| [`grb_memprobe.py`](#️-tools-documented-elsewhere) | test harness, layer 3 | run ⚠️ | Reads a running GRB's memory, never writes it: the kilt's cloth particles, as a hem number |
| [`atk_repack.py`](#️-tools-documented-elsewhere) | test harness, layer 4 | write | Unpacks and repacks forge copies through ATK's own engine, headless, and compares two forges by structure |
| [`mods_rebase.py`](#-after-a-game-update-mods_rebasepy-and-grb_profilepy) | mods, any forge | write | Puts installed mods back on a game update's new vanilla forges: forge level, record level (ATK's own container writer), and a by-ID check of the result |
| [`grb_profile.py`](#-after-a-game-update-mods_rebasepy-and-grb_profilepy) | install | write ⚠️ | Switches the install between stored, hash-checked sets of patch forges (vanilla for the harness, modded for play) |

The poncho rebind ([`../meta/project-goal.md`](../meta/project-goal.md)) runs through five of them:
`clothmap` → `clothbind` → `clothwrap --pack` on the cloth route, and `reflex3_write` →
`rebind_check` on the bone route.

---

## 🧵 GRB Cloth Inspector — what is this cloth?

A little tool that reads a **Ghost Recon: Breakpoint cloth file** and tells you, in
plain language, **what that cloth is** — how many cloth pieces (LODs) it has, the exact
**mesh + LOD** each is bound to (via its `Sim_<Mesh>_LOD<n>` name), and the size of the
simulated "cage" mesh.

It's aimed at modders — **you do not need to know any coding to use it.**

> **⚠️ Reskin reality check:** the *visible* garment is a **separate**, larger,
> skeleton-skinned mesh that follows the low-res simulation **cage** via a stored wrap.
> That mapping is decoded and checked offline ([`clothmap.py`](#-clothmappy--read-a-cloths-rendersim-mapping-and-prove-it)),
> and [`clothbind.py`](#-clothbindpy--write-a-cloths-mapping-put-a-garments-cloth-on-a-new-mesh)
> writes a new one, but **no rebound or edited cloth has been loaded in game yet** (the
> first tests are staged). Reshaping the vanilla garment while keeping the cage's vertex
> **count and order** is untested too.
> *(An earlier version labeled cloths "DIRECT/BARYCENTRIC" as a "reskin route" — that
> rested on a since-disproven binding model; see [`../docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md).)*

> Why this helps: GRB cloth is baked to one specific mesh at one specific LOD. This
> tool shows you that binding at a glance (e.g. a body named
> `Sim_TP_Tacvest_Walker_Coat_LOD1` is the *wearable* Walker coat cloth at LOD1),
> so you can tell which `.cloth` goes with which garment before you start. Full
> background: [`../docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md).

---

### What you need first

1. **A cloth file to look at.** Cloth resources are the entries whose names contain
   **`Cloth`** — e.g. `TP_WalkerCoat_Cloth` or `Cloth_WalkerCoat` — living in
   `DataPC.forge`. Unpack that `.forge` with **ATK** and look in its `Extracted` folder.
   You can point this tool at either the cloth **`.data`** entry *or* (best) the
   decompressed **`.Cloth`** file you get by unpacking that `.data` one level further.
2. **A way to run the tool** — pick one:
   - **Easiest (no setup):** download **`ClothInspector.exe`** from this repo's
     [Releases](https://github.com/dataterminals/grb-modding-knowledgebase/releases)
     (if a release is available) and just double-click it. Nothing else to install.
   - **Or install Python once** (free, ~2 min): get it from
     <https://www.python.org/downloads/> and **tick “Add python.exe to PATH”** during
     setup. Then use the `.bat` launchers below.

---

### How to use it (three ways, easiest first)

#### 1. The window (recommended)
Double-click **`Cloth Inspector (GUI).bat`** (or `ClothInspector.exe`). A window opens:

- Click **“Open a cloth file…”** and pick a cloth `.data` → it prints the report.
- Click **“Compare two cloth files…”** to see two cloths side by side.
- **“Save report…”** writes the text to a file you can paste into Discord.

#### 2. Drag-and-drop
Drag **one or two** cloth `.data` files onto **`Cloth Inspector (drag files here).bat`**.
One file = inspect it; two files = compare them. A console window shows the result.

#### 3. Command line (for the comfortable)
```
python cloth_inspect.py  yourcloth.data
python cloth_inspect.py  clothA.data  clothB.data
```

---

### What the report tells you

```
FILE: TP_WalkerCoat_Cloth.Cloth
  2 cloth LOD(s), 2 simulated piece(s).

  A piece named  Sim_<Mesh>_LOD<n>  was built from that mesh's cage. The mesh it
  actually DRIVES is listed per piece - usually the same, not always (Kropotkine's
  trench cloth still carries Blake's cage name). Sim_TP_... is the wearable one.

  - LOD0: Sim_TP_Tacvest_Walker_Coat_LOD0   [gameplay / wearable cloth]
      simulation cage: 170 points, 288 triangles
      drives the visible mesh: TP_Tacvest_Walker_Coat_LOD0
```

- **Cloth pieces (LODs)** = the separate simulated pieces in the file.
- **Piece name** `Sim_<Mesh>_LOD<n>` = **the mesh and LOD this cloth drives.** If it says
  `..._CIN_...`/`TPri_...` it's a **cinematic** (cutscene) cloth; `Sim_TP_<gear>` is the
  **wearable** one you want for player gear. **Identifying this cloth↔garment binding is
  the practical takeaway.**
- **simulation cage** size = the low-res physics mesh (not the visible garment — see the
  reskin reality check up top).

### Good to know

- The tool is **read-only** — it never changes your files. Safe to point at anything.
- Counts are **exact now** — it uses the precise MotionCloth reader (`motioncloth.py`),
  which walks each data section by its real size (the old version magic-scanned and could
  miscount).
- It reads both a decompressed **`*.Cloth`** file (what ATK writes when you unpack a cloth
  `.data`) **and** a cloth **`.data`** directly — for a `.data` it auto-decompresses with
  the game's `oo2core_7_win64.dll`, found by searching up from the file, so open a `.data`
  under your install's `Extracted\` (there is no Oodle option here; `motioncloth.py --oodle` has
  one). `*.Cloth` needs no DLL.

### Build the standalone .exe yourself (optional)

If you'd rather hand people a single `.exe` (no Python needed), build it with
[PyInstaller](https://pyinstaller.org/):

```
pip install pyinstaller
pyinstaller --onefile --windowed --name ClothInspector cloth_inspect_gui.py
```

The result is `dist/ClothInspector.exe`. This repo also has a GitHub Actions workflow
([`../.github/workflows/build-cloth-inspector.yml`](../.github/workflows/build-cloth-inspector.yml))
that builds it for you in the cloud — run it from the repo's **Actions** tab and
download the `ClothInspector-exe` artifact.

---

*Files here:* `motioncloth.py` (the exact MotionCloth reader/writer engine — locates every
ClothPackage, walks sections by their real sizes, round-trips byte-for-byte),
`cloth_inspect.py` (the plain-language report on top of it), `cloth_inspect_gui.py` (the
window), and the two `.bat` launchers — these are **read-only**. Also here:
`clothwrap.py` — an **experimental / research** tool that *writes* modified cloths (locates
the render↔sim wrap; can set the cloth's gravity — all four places a body stores it, §4357 and
§4398 twice each — for in-game tests; `--pack` puts a whole `.Cloth`, such as a
`clothbind.py bind` result of any length, into its donor's container; rebuilds a
**Oodle-compressed** `.data` at vanilla's own level; no edited one has been loaded in game yet). **The `.data` writer was broken from 2026-10-08 to
2026-11-30** (it aborted on every input with `resource length changed (N+1 != N)`). Since the
fix it rebuilds both container blocks, compressing the way Ubisoft does (Mermaid SuperFast,
blocks kept raw unless they shrink by 10 %). An unchanged vanilla cloth `.data` comes back
**identical to the input file**:

```
python clothwrap.py --selftest <vanilla cloth .data …> --oodle "<install>\oo2core_7_win64.dll"
python clothwrap.py <donor.data> --oodle <dll> --pack rebound.Cloth --out rebound.data
```

The selftest runs identity, a same-size gravity edit and four resizes on each file, and checks
that every one packs back to the input file byte for byte. It passed 361 of 361 on 61 vanilla
containers (2026-11-30). Because the tool edits cloth internals, **always work on a backed-up
copy**, and copy the live forge yourself before repacking — ATK's `Backups\` is not a restore point on a modded install: it holds the oldest copy ATK ever made (see DB Patch below). Most cloths are also *shadowed*: the same ID sits in `DataPC.forge` **and** a WorldMap
base forge. An entry new to a patch forge also needs its own prefetch record
(`prefetch_write.py`, below; proven for world cells, assumed for cloth). The old rule "a
single-patch override hangs the load" came from containers written with a since-fixed header
bug; a retest is staged (STEP 1 in [`../meta/next-session.md`](../meta/next-session.md)). See
[`../docs/06-game-load-and-reassembly.md`](../docs/06-game-load-and-reassembly.md).

---

## 🔎 GRB Data Inspector — what's inside any `.data`?

Opens **any** GRB `.data` container and lists the typed resources inside it — each
resource's **name**, **type** (Mesh, TextureMap, BuildTable, Cloth, …), 64-bit
**ClassID**, and size. Like the Cloth Inspector, **you don't need to know any coding.**

### How to use it (three ways, easiest first)

**1. The window (recommended).** Double-click **`Data Inspector (GUI).bat`** (or
`DataInspector.exe`). Click **“Open .data file(s)…”**, pick one or more `.data`, and
read the report. **“Save report…”** writes it to a file you can paste into Discord.

**2. Drag-and-drop.** Drag one or more `.data` files onto
**`Data Inspector (drag files here).bat`**.

**3. Command line.**
```
python data_inspect.py  30091_-_WI_HDG_P12_Main.data
python data_inspect.py  a.data b.data c.data         # several at once (cmd/PowerShell don't expand *.data; Git Bash does)
python data_inspect.py  23_-_TEAMMATE_Template.data --all   # every resource, not the first 40
python data_inspect.py  foo.data --oodle "D:\...\Ghost Recon Breakpoint\oo2core_7_win64.dll"
```

**Containers are often bigger than their name.** `TP_WalkerCoat_Cloth.data` holds a Cloth, its
SoftBodySettings *and* a LiteRagdoll; `TEAMMATE_Template.data` holds 2,451 resources. Above 40
resources the report prints a count per type and the first 40; `--all` lists every one. The walk
must end on the last byte of the container — if it doesn't, the report says
**INCOMPLETE** rather than presenting a partial list.

> ⚠️ **Fixed 2026-09-16.** Earlier versions read every resource after the first one byte early
> (they missed the header byte between a resource's name and its payload), so any container with
> more than one resource showed up as one resource plus garbage. Other tools now share this
> walker (`data_inspect.walk()`), so the fix reaches all of them. See
> [`../meta/research-log.md`](../meta/research-log.md).

### Oodle note (important)
GRB `.data` payloads are Oodle-compressed (Mermaid, 32 KB blocks), so the tool needs
the game's **`oo2core_7_win64.dll`** to read them. It **auto-finds** the DLL by
searching up from the file you open (the DLL lives in your GRB folder, and `.data`
files sit under it in `Extracted\`). If it can't, use **“Set Oodle DLL…”** in the
window, or pass `--oodle` on the command line. The DLL is **not** bundled with the
`.exe` (it's Ubisoft's). The tool is **read-only**.

### Ghost Recon Wildlands (added 2026-10-08)
Wildlands uses the same forge format, but its containers are LZO-compressed (with block sizes
stored as 16-bit numbers instead of 32-bit), and ATK can't unpack Wildlands at all. The tool reads
both: for LZO it borrows **ATK's own `Libs\lzo.dll`**, found the way `atk_bridge.py` finds ATK
(`$GRB_ATK`, then a search; or pass `--lzo`). Since there's no ATK unpack to give you `.data`
files, read a container **straight out of a forge** by entry name or decimal ID, and `--extract`
copies its bytes unchanged into a folder so the other tools can read it:
```
python data_inspect.py --forge "D:\...\Wildlands\DataPC.forge" Cloth_UNP_ElYayo_Poncho 406584141038
python data_inspect.py --forge "D:\...\Wildlands\DataPC.forge" Cloth_UNP_ElYayo_Poncho --extract grw
python motioncloth.py grw\Cloth_UNP_ElYayo_Poncho.data --roundtrip
```
The first line selects **two** entries: the cloth by name, and `406584141038`, which is the poncho's
*mesh* (`CN_Primary_ElYayo_Poncho_LOD0`). The cloth's own ID is `1232441844093`. (The other GRW
poncho: `Cloth_bol_E_PonchoPlastic` is `372745116739`, its mesh `bol_E_PonchoPlastic_LOD0`
`372745115222`. All four from a read of the Wildlands `DataPC.forge` index on SylDesk, 2026-12-01.)
`--forge` works on GRB forges too. `motioncloth.py`, `cloth_inspect.py` and `clothmap.py` read
Wildlands cloth, and [`grw_mesh.py`](grw_mesh.py) reads Wildlands meshes. Background: the
2026-10-08 entries in [`../meta/research-log.md`](../meta/research-log.md).

### Get / build the `.exe`
- **Download:** grab **`DataInspector.exe`** from
  [Releases](https://github.com/dataterminals/grb-modding-knowledgebase/releases)
  (if a build has been published), or from the **Actions** tab
  ([`build-data-inspector.yml`](../.github/workflows/build-data-inspector.yml)) →
  the `DataInspector-exe` artifact.
- **Build it yourself:** `pip install pyinstaller` then, in `tools/`,
  `pyinstaller --onefile --windowed --name DataInspector data_inspect_gui.py`
  → `dist/DataInspector.exe`.

Background: [`../reference/resource-type-ids.md`](../reference/resource-type-ids.md),
[`../docs/02-forge-file-format.md`](../docs/02-forge-file-format.md).

---

## 🗂️ GRB Forge Inspector — what's in a `.forge`, and do two mods conflict?

Reads a whole `.forge` by its **index only** (no unpacking, no Oodle), so even the
23 GB resources forge opens in a moment. Two jobs:

- **Inspect one forge** → version, entry count, and a **resource-type histogram**
  (how many Meshes / TextureMaps / BuildTables / Animations / … it holds), keyed on
  the **real 64-bit file IDs**.
- **Compare two forges** → a **diff by file ID**. Shared IDs mean: **overrides** (if
  one is a patch of the other), **conflicts** (if they're two mods — only one can
  win), or a **forge shadow** (if they're two *base* forges — the same resource
  intentionally duplicated, e.g. cloth in `DataPC.forge` and a WorldMap `_Split` base;
  see [`../docs/06-game-load-and-reassembly.md`](../docs/06-game-load-and-reassembly.md)).
  This is the mod-conflict / merge / shadow checker.

### How to use it (three ways, easiest first)
1. **Window (recommended):** double-click **`Forge Inspector (GUI).bat`** (or
   `ForgeInspector.exe`) → “Open a forge…”, “Compare two forges…”, or “Save entries
   as CSV…”.
2. **Drag-and-drop:** drop one `.forge` (summary) or two `.forge` files (diff) onto
   **`Forge Inspector (drag files here).bat`**.
3. **Command line:**
   ```
   python forge_inspect.py  DataPC_patch_01.forge
   python forge_inspect.py  DataPC_patch_01.forge  DataPC.forge      # diff by ID
   python forge_inspect.py  DataPC_Resources.forge --csv out.csv     # dump every entry
   python forge_inspect.py  DataPC_patch_01.forge --folder "<install>\Extracted\DataPC_patch_01.forge"
   ```
   `--folder` is the check to run before an ATK forge repack. It confirms the unpack folder
   still holds every entry byte for byte, with nothing extra, so a repack can't silently
   revert anything. It reads payloads (streamed) and exits 1 when out of sync. It is stricter than
   ATK: a stray non-packable file (a `.txt`) reports NOT IN SYNC although a repack would skip it,
   and it does not read nested folders (for the DB container use `db_patch.py --sync`). Then copy
   the live forge yourself before the repack (ATK's `Backups\` warning is under DB Patch).

### Get / build the `.exe`
- **Download** `ForgeInspector.exe` from
  [Releases](https://github.com/dataterminals/grb-modding-knowledgebase/releases)
  or the **Actions** tab
  ([`build-forge-inspector.yml`](../.github/workflows/build-forge-inspector.yml)) →
  `ForgeInspector-exe` artifact.
- **Build:** `pip install pyinstaller` then, in `tools/`,
  `pyinstaller --onefile --windowed --name ForgeInspector forge_inspect_gui.py`.

Background: [`../docs/06-game-load-and-reassembly.md`](../docs/06-game-load-and-reassembly.md),
[`../reference/resource-type-ids.md`](../reference/resource-type-ids.md).

---

## 🦴 Skeleton Reflex Scanner — which skeletons carry **bone physics**?

Not every flowing thing in GRB is cloth. Hair, ponytails, backpack straps, weapon
slings, scarves — and the **Bodark trench coat** — move via **Reflex3**, Anvil's
per-bone secondary-motion system (swing/slide constraints with gravity and wind).
This tool tells you which skeletons carry it and how much.

**Why you care:** `.cloth` is bound to one specific mesh's vertices, so moving it to a
new garment means re-encoding that binding (`clothbind.py`, below; untested in game).
**Bone physics needs no re-encoding** — you weight-paint the new mesh to the same bones.
That makes Reflex3 the other route for "put this motion on my mesh" (no vanilla flowing
coat moves on bones, though: a poncho on bones is a new chain rig). Full write-up:
[`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).

```
python skeleton_reflex.py "<install>" --oodle "<install>\oo2core_7_win64.dll"
python skeleton_reflex.py DataPC.forge --csv skeletons.csv
python skeleton_reflex.py 1889064665537_-_Player_Kilt_Addon.data
```

Reads forge indexes directly (no unpacking) and decompresses only the skeleton
entries, so a whole install scans in a couple of minutes. Needs the game's
`oo2core_7_win64.dll` — auto-found next to a forge or `.data`; for an install **folder** pass
`--oodle` (the search starts one level above a folder argument).
**Read-only; it never writes to the game.**

What the report means:

- **blob = 8 B** → header only → that skeleton has **no** bone physics.
- **blob > 8 B** → real per-bone constraints. Bigger = more constrained bones.
- Names ending `_Reflex` or `_Addon` are the physics layer for a character or a
  garment. ⚠️ A big blob does not mean the garment moves by bones:
  `Tsec_Trench_AddonSkeleton` (43,494 B) sits beside the trench coat's cloth, and the
  coat mesh is not weighted to any bone it drives *(2026-09-16)*. A mesh moves with a
  rig only if it is weighted to the rig's driven bones — `rebind_check.py` checks that.

⚠️ Skeletons are **forge-shadowed** like cloths — the same ID lives in
`DataPC.forge` *and* a WorldMap `_Split` base. Until it's known which copy the game
reads, put an override into both families' patch forges (*inferred*, as for cloth).

---

## 🧍 Entity Skeletons — what rigs does this character or item use?

Walks a `.data` container and prints its skeleton build sheet: every rig assigned in
it, **which build table assigns it**, the column Index, and which rigs carry bone
physics.

```
python entity_skeletons.py "28830_-_TSec_MIS_Blake(184).data" ^
    --install "D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"
python entity_skeletons.py 23_-_TEAMMATE_Template.data --install "…" --grep Kilt
```

```
 held by                                  index  skeleton                        bone physics
 TP_Blake_Skeleton                            2  Regular_Male_Reflex_SklAdd         107,350 B
 TP_Blake_Skeleton                            1  Regular_Male_Body_Skl                      -
 TP_Blake_Skeleton                            4  Player_Props_Addon                         -
 TSec_CIN_Blake_Head                          2  Skeleton_IanBlake_Head                     -
 Tsec_IanBlake_Trench_Mcloth_MISSION          4  Tsec_Trench_AddonSkeleton           43,494 B
```

A character is a plain base rig **plus a stack of add-on rigs**, and the ones with
physics are the parts that move — hair, straps, a beard, a coat. Note *who* assigns
Blake's trench coat rig: the **coat's own build table**. That is the rule — the kilt's
rig comes from `TP_PANT_Kilt`, not from the player template.

**Why it matters:** an assignment is a `BuildTable` row component holding a plain
64-bit ID, so it's re-pointable — the same trick as the community's hex item swaps.
And ATK round-trips `BuildTable` as XML for GRB, so you don't have to do it in hex:
`python atk_bridge.py <container.data> --xml out.xml --resource <TableName>`. Record
format and the evidence:
[`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).

> ⚠️ **Rewritten 2026-09-16.** The old version printed a "slot" that was really the *next*
> component's index, and credited each rig to the nearest name in the file instead of the
> table that holds it. The IDs it printed were right.

Without `--install` it still lists the holders, indexes and raw ClassIDs — you just
don't get names or physics sizes. **Read-only.**

---

## 🪢 Reflex3 Decoder — read a skeleton's bone physics in degrees

`skeleton_reflex.py` tells you *whether* a rig has bone physics. This one tells
you **what the physics actually says**.

```
python reflex3.py 1889064665537_-_Player_Kilt_Addon.data
```

```
  1 constraint record(s); 1 delimited exactly, 0 located by scan
  by type: 21=1 (Physics (swing/slide/gravity))
  skeleton declares 4 bone(s); 1/1 constraint BoneIDs resolve to one of them
      #        bone  <- parent  swing 1     swing 2     slide  mass* spring* damp*   p3  grav  height
      0*   b99cb525   92941bb9  [-15,+15]   [-5,+5]     -        0.2       0     0    0   9.8    0.96
```

The kilt is one bone at hip height that swings ±15° one way and ±5° the other,
under normal gravity. Hair reads as a chain — `+` marks a record whose parent is
the previous record's bone — with limits widening and mass falling toward the tip:

```
  0*   3451cb89   ad589a33  [-10,+10]   [+0,+25]    -        0.4       0     0  0.6   9.8    1.62
  1*+  4356fb1f   3451cb89  [-15,+15]   [-1,+30]    -        0.3       0     0  0.6   9.8    1.58
  2*+  dd326ebc   4356fb1f  [-20,+20]   [-3,+35]    -        0.2       0     0  0.6   9.8    1.54
  3*+  04b9192e   dd326ebc  [-25,+25]   [-5,+40]    -        0.1       0     0  0.6   9.8    1.49
```

Stiff and heavy at the root, light and loose at the tip — and the fore-aft swing
is one-sided, which is what keeps hair out of the head: no physics record carries
a collision shape. `height` is where the bone's parent sits on the character
(hair ≈ 1.6 m, kilt 0.96 m). Columns marked `*` are inferred names.

Add `--raw` for every record — hinges, pose-driven orientation records, and the
body bones a rig attaches to by name (`body bones referenced by name:
T_SpineTrenchCoat`) — and `--names ..\reference\grb-bone-names.tsv` (or the
`atk_hashes.py` dictionary) to see names instead of hashes.

**ATK cannot do this.** Its Reflex3 parser checks Mirage's magic numbers and is
gated behind `Version != Game.Mirage`, so for Breakpoint it keeps the whole thing
as an opaque Base64 lump. Format, and the evidence behind it:
[`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md);
the vanilla chain recipes:
[`../reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md).

⚠️ Reading is solid — every one of the install's 204 distinct blobs reads to its
last byte, and the physics, hinge and three other record types delimit themselves
(2026-09-20). `reflex3.py` only reads; writing is `reflex3_write.py` (next section). A
skeleton put into a forge inherits the forge-shadow question documented for cloth.
**Read-only.**

---

## 🧷 Reflex3 Writer — edit, generate and splice bone physics (never into the game)

`reflex3.py` reads a rig's bone physics. This one **writes** it — into a scratch
copy of the skeleton's `.data`, which you then place into an unpacked forge folder
and repack yourself.

```
python reflex3_write.py --selftest "D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"
  204 distinct blobs; 204 round-trip byte-exact; 0 do not
```

That is the writer's acid test: every Reflex3 blob in the install, parsed and
re-emitted, comes back byte for byte. Physics records are rebuilt from their
fields; every other record type is carried through verbatim.

**Edit** a rig — swing limits in degrees, slide limits in metres, the nine
parameters by index (0 is mass). The input below is the *Sling Positions* mod's copy of the Hill
rig from SylG5's `Extracted\GRBMods\` (sling bones moved, blob vanilla), not a vanilla file:

```
python reflex3_write.py 45229_-_BP_wStraps_Hill_MEDIUMVEST.data --set-swing 9650dc43 1 -30 30 --set-swing 9650dc43 2 -10 30 --out 1_-_BP_wStraps_Hill_MEDIUMVEST.data
  blob 50,587 B -> 50,587 B; 2 physics record(s) edited; changed
  wrote 1_-_BP_wStraps_Hill_MEDIUMVEST.data (... B container); re-read and verified.
```

**Generate** a whole physics blob from a JSON spec of records (bone, parent, the
two swing ranges, mass and the rest), taking each bone's transforms from the
skeleton the rig will live in and the character-space frame from a body rig:

```
python reflex3_write.py --example-spec > poncho.json          # the hair-strand pattern
python reflex3_write.py MyPoncho_Addon.data --generate poncho.json --body Regular_Male_Body_Skl.data --out 1_-_MyPoncho_Addon.data
```

Regenerating the kilt and the Casper hair rig from their own decoded fields
reproduces every matrix to the float; the Herzog and Layla hair rigs come back
within 3 mm on the character-space frame (they were compiled against a
different character, `--h` sets the lift).

**`--append`** (2026-11-29) keeps every record the skeleton already has, byte for
byte, and adds the generated ones after them. Without it the generated blob
replaces the old one. That is how the poncho rig goes into
`Addon_body_samFisher` without taking away the 22 records the tops already have (a
back-of-torso deformation rig with no physics chain, 2026-11-29):

```
python reflex3_write.py bones.data --generate rig.json --body Regular_Male_Body_Skl.data --append --out 1_-_Addon_body_samFisher.data
  appended after the skeleton's own 22 record(s) (21,381 B kept verbatim): blob 21,381 -> 30,645 B
```

It refuses a donor blob that does not round-trip byte-exact. The worked example
is [`../examples/poncho-rig/`](../examples/poncho-rig/README.md).

**Splice** happens with `--out`: the new blob goes into the Skeleton resource,
the resource and metadata lengths are fixed up, both container blocks are
rebuilt with the game's own Oodle DLL, and the result is read back and compared
before it is kept. A no-op edit reproduces the original container's content
exactly.

⚠️ **The game is never touched.** Putting the file into a forge is the manual
step: number it *below* the copy you are replacing (`1_-_...`) in the unpacked
forge folder, copy the live forge somewhere safe yourself, repack with ATK. What
SylG5's modded install has already proven about such files (on SylDesk none of those
overrides is live), and what it has not:
[`../reference/install-edit-classes.md`](../reference/install-edit-classes.md).
The recipes: [`../reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md).

---

## 🦴 Skeleton Bones — add bones to a GRB skeleton (never into the game)

A physics rig for a new garment needs bones no vanilla skeleton has. ATK cannot
make a skeleton from a Blender glTF (its glTF importer only reads bone nodes for
meshes), so this writes the `Bone` records directly, in the layout ATK's own
`Bone.Read` / `Bone.Write` define for GRB, and leaves the rest of the skeleton
byte for byte as it was.

```
python skeleton_bones.py 1889064665537_-_Player_Kilt_Addon.data --spec rig.json --out kilt_plus.data
  added 5 bone(s); payload 969 -> 1,554 B
    T_Test_Anchor (9297f346) <- Hips           local (0.0, 0.0, 0.2)  global (0.0, 0.0, 0.2)  id 0xf8000005
    RFX_Test_01 (a1890137)   <- T_Test_Anchor  local (0.1, 0.0, 0.0)  global (0.1, 0.0, 0.2)  id 0xf8000006
    ...
```

The spec's `bones` list gives each bone a name (hashed with CRC32 exactly as the
game does), a parent (a bone already in the skeleton, or one earlier in the list)
and a local position, optionally a local rotation. Global transforms are composed
down the parent chain, the parents' subtree counts are recomputed (ATK's
`ChildrenCount` is the size of the subtree, not the number of direct children),
and new bones take the next free local object IDs. Keys and the Reflex3 blob are
untouched.

**Checked against the reference implementation, headlessly.** ATK's own skeleton
reader accepts the result with the right bones, parents, indices and positions,
and ATK's writer re-serialises the file **byte for byte**, exactly as it does
the vanilla kilt. The same spec then feeds `reflex3_write.py --generate`, so one
JSON describes a whole rig: the bones, then the physics on them. The recipe:
[`../reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md).

⚠️ Read-only on the game; writes only `--out`. Nothing produced this way has been
loaded in game yet.

---

## 🎛️ DB Patch — one checked edit to an AI/gameplay record (never into the game)

GRB's gameplay database (how enemies see, hear, cheat and call for backup) is
one container of 61,000+ records that ATK can unpack and repack but not decode —
see [`../docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md).
`db_inspect.py` reads it. This makes the edit, and tells you what a repack will
change **before** you run one.

The unpack folder is ATK's, one level deeper than you might expect:
`<install>\Extracted\DataPC_patch_01.forge\Extracted\1_-_DBContainerEntry_0X104634F921.data\`.

**1. Is the folder safe to repack?** ATK rebuilds the container from this folder,
not from the container, so anything that wrote the container since you unpacked it
would be silently reverted:

(SylG5's modded install, 2026-09-23; a post-2026-10-08 vanilla container has 61,462 records.)

```
python db_patch.py <unpack folder> --sync "<install>\DataPC_patch_01.forge"
  folder   : 61,819 files -> ATK would pack 61,446 records (373 lose to a lower-numbered file)
  container: 61,446 records  (DataPC_patch_01.forge)
    only in folder 0 | only in container 0 | differ 0 | order identical True
  IN SYNC - repacking this folder as it stands reproduces the container byte for byte
```

**2. What does a record point at?** Every handle, resolved by name:

```
python db_patch.py <unpack folder> --record SC_TGT_Rifleman_Marks1
  SC_TGT_Rifleman_Marks1  0x18bdbf04bae  type 0x2a1ff55d  463 B  <- 9638_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig
    @15    0x1bfb3e016c3  DBNpcGeneralConfig_Rifleman_MK1  (type 0x0eddf5f8)
    @75    0x1bc67bf6bd2  DBAICheatConfig_NoCheat  (type 0x07becb9f)
    ...
```

**3. Repoint one handle** — refused unless the old target occurs exactly once, the
new one is unambiguous, and both have the same type id (a cheat slot can only get
a cheat config):

```
python db_patch.py <unpack folder> --record SC_TGT_Rifleman_Marks1 --repoint DBAICheatConfig_NoCheat=DBAICheatConfig_Miter_Omniscience --out out
  @75: 0x1bc67bf6bd2 DBAICheatConfig_NoCheat  ->  0x1b513a784f3 DBAICheatConfig_Miter_Omniscience
  5 byte(s) changed of 463; size, ClassID and type unchanged
  wrote out\1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig
```

The `1_-_` number makes ATK pack your copy and skip the vanilla one. Delete it
and repack to undo.

**4. What did the repack change?** Compare containers — `.data` files, or a
`.forge` (its DB entry):

```
python db_patch.py --compare <old .data> <new .data>
python db_patch.py --compare "<install>\DataPC_patch_01.forge" <unpack folder>   # before the repack
```

After the container repack you want one changed record; after the forge repack,
the forge against the `.data` should be identical. Either side may also be an unpack
folder, read as what ATK's container repack would pack from it, so the second line
predicts the repack before you run it.

Checked on SylG5 (2026-09-23): `--sync` replays ATK 1.3.1's `DataFile.Serialize`
selection and reproduces all 61,446 live records; on a copy of the folder with
the edit dropped in it predicts exactly one changed record; `--compare` of base
against live finds the 390 payload changes docs/14 §8 records. On SylDesk
(2026-11-30, post-update vanilla, 61,462 records), the same edit compared against the
vanilla container from an unpack folder: changed 1, 5 bytes at @75..@79.

⚠️ **ATK will not back up your modded forge for you.** With `AddDateToBackups`
off (the default) it copies a forge or `.data` into `Backups\` only if no backup
is there yet — so it holds the OLDEST copy ATK ever made (the 2023 original on SylG5, a
2025-10-20 pre-update copy on SylDesk), and restoring it wipes every mod. Copy the live forge yourself before repacking.

---

## 🔤 ATK Hash Dictionary — turn bone numbers into bone names

Anvil names things by **CRC32 of the name**, so a skeleton stores `LeftForeArm`
as `220238864`. ATK ships the reverse lookup as a compressed resource inside its
own assembly. This pulls it out of **your** install:

```
python atk_hashes.py "E:\Anvil Toolkit" -o hashes.txt
python reflex3.py Watch_Skeleton.data --names hashes.txt
```

276,087 names, ~2 minutes. The dictionary is ATK's data and is **not shipped with
this repo** — extract your own.

⚠️ **Coverage is partial, and usefully so.** The list targets ATK's primary games
(the Assassin's Creed line), so it resolves the **standard biped bones** GRB
shares with them — about 4% of GRB's skeleton bone hashes — but not GRB's own
dangle-bone names (coat panels, hair strands). The ones it does resolve are the
attachment points, which is what you want to know:

| Rig | hangs off |
| --- | --- |
| Bodark trench coat | `Spine2` |
| Hunter scarf | `Spine2` |
| Watch | `LeftForeArm` |

A watch on the left forearm, a coat on the spine. **Read-only** on the toolkit.

For GRB's *own* bone names — the ones ATK never had — this repo ships
[`../reference/grb-bone-names.tsv`](../reference/grb-bone-names.tsv) (126 names
recovered from their hashes, each tagged with the evidence behind it). `--names`
accepts it directly:

```
python reflex3.py Tsec_Trench_AddonSkeleton.data --names ..\reference\grb-bone-names.tsv
```

The prefixes are the part worth memorising: **`RFX_`** is Reflex — the physics
bones themselves — `T_` are targets/attachment points, `L_` are no-roll helpers,
`Prop_` are prop attach points, and unprefixed names are the standard biped.

---

## 🧊 Blender bridge — drive Blender from a terminal

Everything above reads **game files**. This one drives **Blender**, the other end of
the authoring pipeline.

Blender ships its own Python and runs with no window at all, so importing a mesh,
transferring weight painting and exporting a GLB can all be scripted — repeatable,
diffable, and drivable by an assistant working alongside you.

```
python blender\grbblend.py doctor            # is Blender here, and does it have what we need?
python blender\grbblend.py selftest          # prove the bridge works, touching no game files
python blender\grbblend.py inspect Coat.glb  # UV sets, vertex colors, bones, weights, warnings
python blender\grbblend.py transfer-weights --source Coat.glb --target Poncho.glb ^
       --out Bound.glb --with-colors
```

**There is no GRB-specific Blender add-on to hunt down, and none is needed** — the
connector is **glTF**. ATK exports and imports GLB; Blender reads and writes GLB
natively. What was missing was tooling around that seam.

`inspect` checks the failure modes
[`../docs/10-meshes-and-skeletons.md`](../docs/10-meshes-and-skeletons.md) names by
hand — missing UVs, more than 5 UV sets, missing vertex colours, more than 4 bone
influences per vertex, unweighted vertices, multiple materials.

`transfer-weights` is [Sami's move](../meta/project-goal.md) scripted: take the weight
painting off a vanilla garment and put it on a new mesh. It reports **what percentage
of the new mesh's vertices actually got a weight** — anything under 100 % means
geometry that will not deform in game.

⚠️ **Read-only with respect to your GRB install** — it only touches the files you point
it at. The ATK export/import clicks at either end stay manual; ATK has no CLI.

⚠️ This does **not** do the `.cloth` rebind — that is `clothbind.py`'s job (below; not yet
tested in game). Where it helps the north star is the **bone-physics route**, which transfers
precisely because it is weight-painted:
[`../reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).

Full guide: [`blender/README.md`](blender/README.md).

---

## ⚙️ `atk_bridge.py` — call ATK's own readers from Python

ATK has no command line, but `AnvilToolkit.dll` is an ordinary .NET library and
the app is only a WPF shell over it. This loads that library into CPython through
pythonnet, so ATK — **the community's reference implementation of these formats**
— can be used as a second, independent opinion against the parsers in this folder.

```
python atk_bridge.py 87874_-_TP_Tacvest_Walker_Coat_LOD0.data
```

```
  ClassID       1707208439117
  VertexFormat  Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Joint4_Col4ub
  Vertices      1816
  Faces         3263
  index range   0..1815
  Bones         30
  influences/vertex  {1: 490, 2: 53, 3: 238, 4: 1035}
```

It also **exports a garment to GLB with no ATK GUI at all** — the click at the
front of the authoring pipeline, automated:

```
python atk_bridge.py 87874_-_TP_Tacvest_Walker_Coat_LOD0.data --export Coat.glb
```

It finds the rigs itself. A GRB garment needs **two** — a character skeleton plus a
garment addon (the Walker coat: 24 bones from one, 6 from `Vest_Generic_Addon`) —
and `CreateGLTF` refuses a skinned mesh whose bones it cannot find. ⚠️ Auto-discovery
picks by bone coverage alone, so ties between character rigs break arbitrarily; names
and hierarchy will be right, **rest pose may not be**. Pass `--skeleton` to choose. It searches
`<GRB>\Extracted\DataPC.forge\` and `…\DataPC_Resources.forge\` (ATK's unpack folders); if those
forges were never unpacked, pass `--skeleton`.

### `--import` — check a mesh write-back before you believe it

The other direction, and the one with traps. `--import` runs your GLB through ATK's own
`AnvilGLTF.FromGLTF` and reports **what vertex format the file would actually get** —
without writing anything.

```
python atk_bridge.py <donor.data> --import new.glb
```

```
  file carries  1816 verts, 1 mesh(es), colours=True uvs=True
  Bones         25   (donor has 30)
  donor         colours=3 uvs=1  …_Tex2s_Joint4_Col4ub / stride 36
  corrected     colours=3 uvs=1 vertex.Version=3 game=GhostReconBreakpoint
  would write   Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Joint4_Col4ub
                game format id 1, stride 36
  MATCHES DONOR True
```

**Give it the donor.** `FromGLTF` on its own does not reconstruct a vertex format — it
**normalises** one: every skinned GRB mesh comes back as *3 colours / 4 UVs* whatever went
in, because ATK's glTF *writer* pads all five colour and all five UV channels
unconditionally and nothing in the GLB says which were real. Most GRB garments already sit
at (3, 4) and so appear to round-trip perfectly; the Walker coat, at (3, **1**), is the one
that exposes it. The donor `.data` is where the true channel counts come from. Without one
the tool still runs and says so, loudly — and reports stride **48** for a coat whose real
stride is **36**.

It also corrects two things you would otherwise never see: `DataStorage.ActiveGame` (unset,
it reads as **BlackFlag**, and the importer drops a colour channel from any skinned mesh)
and `mesh.Version` (hardcoded to `Game.BlackFlag` by `MeshFromGLTF` and never assigned,
while `Mesh.WriteToFile` switches on it in ten places). Exit status is **2** when the result
does not match the donor.

⚠️ **It suppresses a modal dialog to work at all.** `MeshFromGLTF` calls
`WpfMessageBox.Show` when a GLB has no vertex colours or no UVs — i.e. on exactly the
fresh-from-Blender mesh you are most likely to bring — and headless there is no dispatcher,
so the import dies in `WpfMessageBox..ctor()`. The bridge borrows
`Settings.SuppressMeshViewerImportErrorMessages` for the call and hands it straight back,
then reports the same two conditions itself. **`Settings.Save()` is never called** and must
not be; that would write ATK's user config.

⚠️ **Nothing is written.** You get a live in-memory `Mesh`. Getting it into a `.data` and
repacking a forge is still manual and still needs a verified backup — by policy, not by
capability.

### `--xml` — ATK's editable round-trip, without ATK

Some resource types declare `FileActionType.Xml`: `EntityBuilder`, `BuildTable`, `Material`,
`TextureSet`, `LODSelector`. Those are the community's editable surface, and this reaches
them without the application.

```
python atk_bridge.py <file.data> --xml out.xml
python atk_bridge.py 23_-_TEAMMATE_Template.data --xml out.xml --resource PLAYER_SkelAddons
```

Without `--resource` it exports the container's first resource. With it, any resource inside
the container — which matters, because the tables worth editing usually live inside someone
else's container (`PLAYER_SkelAddons` and every garment table sit in `TEAMMATE_Template.data`).

Verified 2026-09-09 on `PLAYER_Template` — 651 KB, 11,234 lines, both the base and the patch
copy — and 2026-09-16 on `PLAYER_SkelAddons` and `TP_PANT_Kilt` from inside
`TEAMMATE_Template`. Add types to `ATK_XML_TYPES` as you need them.

Two WPF gates sit on this path, and both are handled:

- **`ToXml` needs an STA thread.** It recurses into `Handle.ToXml` →
  `XmlUtils.WriteToXMLRef` → `GameFileList.GetFileReference`, which reaches `WpfMessageBox`,
  and WPF refuses to initialise outside a single-threaded apartment. pythonnet's CLR thread
  is MTA, so the export dies with *"The calling thread must be STA"* before writing a byte.
- **`GameFileList` looks for its list at a *relative* path** — `Lists/<ActiveGame>.gfl`,
  relative to the process working directory — and on a miss offers to **download** it in a
  dialog. ATK ships `<ATK>/Lists/GhostReconBreakpoint.gfl` (6.8 MB), so `prime_filelist()`
  points the working directory there for the call and restores it after.

**That second one is not just a workaround.** With the list primed — 1,053,342 entries —
every 64-bit reference in the XML renders as a real path:

```xml
<FileReference Name="Value" IsGlobal="0"
    Path="DataPC\TEAMMATE_Template\PLAYER_SkelAddons.BuildTable">1898138514560</FileReference>
```

Without it you get `1898138514560` and nothing else. Like `HashedData.CheckStrings`, the list
loads inside a `Task.Run` and has to be waited for.

Needs `pythonnet`, the .NET 9 runtime, and an ATK install. **It finds ATK itself**
(2026-09-10) — every drive root plus `Program Files`, `Games`, `Modding`, `Tools`
and your user folders, for anything named `*anvil*` holding `AnvilToolkit.dll`;
`--atk <dir>` or `$GRB_ATK` overrides, and the same search finds the GRB install
(by `GRB.exe`) for `find_skeletons_for`. It used to hardcode `D:`, which meant it
only ran on one of the two machines this repo is worked on. The container layer
stays **ours** — `data_inspect.py`
decompresses and walks the `.data`, and only one resource's header + payload (the
same bytes ATK's own unpack would write to a file) goes to ATK. That is what makes
the two readers independent. It also needs the game's `oo2core_7_win64.dll`, found by walking
up from the `.data`, so run it on files inside the game folder (e.g. its `Extracted\` tree);
library callers can pass `oodle_dll=` (2026-11-30), the CLI has no flag for it.

Seven gates — four silent, three very loud. All seven are handled here: 1–4 are explained in
the module docstring, 5–7 in `import_gltf`, `_on_sta` and `prime_filelist`. The docstring also
covers an eighth, silent trap: `HashedData.CheckStrings` returns before its dictionary loads.

1. ATK's dependencies live in `Libs\`, which .NET will not probe on its own.
2. `DataStorage.GlobalScimitarClassReader` is a static only the GUI populates.
3. `Mesh.Read` **catches its own exceptions** and hands back a half-built object
   that looks plausible.
4. `DataStorage.ActiveGame` has **no initialiser**, and `Game.Null` is -1 — so unset
   it reads as `(Game)0` = **BlackFlag**, a real game with real, wrong code paths.
   The read helpers dodge it by passing the game explicitly, but 68 files consult
   the global; `AnvilGLTF.MeshFromGLTF` is one, and its Black Flag branch silently
   drops a colour channel from any skinned GRB mesh. *(Found 2026-09-09.)*
5. `MeshFromGLTF` opens a **WPF modal dialog** for a GLB with no vertex colours or
   no UVs, which cannot work headless — this one is loud, not silent, and it kills
   the import outright. `import_gltf` suppresses it and reports the condition
   instead. *(Found 2026-09-09.)*
6. `ScimitarClass.ToXml` needs an **STA thread**; pythonnet's is MTA. *(2026-09-09.)*
7. `GameFileList` resolves its file list from a **relative** path and offers to
   download it in a dialog when it misses. *(2026-09-09.)*

⚠️ **Do not read a vertex format off `FromGLTF`'s output.** The importer preps
`Vertices[0]` and *then* calls `RemapBuffers`, which rebuilds the list in
face-traversal order — so the one prepped vertex is wherever that put it. Measured:
the Walker coat's stayed at index 0, the selftest poncho's landed at index **67**.
Writing self-corrects (`WriteToFile` re-preps index 0); only inspection is fooled.

~~⚠️ **`mesh.Failed` is not a success signal** for GRB meshes in ATK 1.3.1 — the
reader wants exactly one byte past the resource payload. The bridge pads one zero
byte; the geometry is identical either way.~~ **Resolved 2026-09-16:** that "extra
byte" was our slicer cutting off the payload's last byte. Sliced correctly, ATK
reads the mesh with `Failed = False` and no padding.

⚠️ **Read-only by policy, and not incidentally.** `ForgeFile.Serialize` and
`Mesh.WriteToFile` sit in the same object graph, and ATK's backup defaults are
*application* settings that do **not** apply to direct library calls. The bridge
also never calls `DataFile` — its `Deserialize` runs `CreateBackup` and unpacks
to an `Extracted\` folder, i.e. it writes to your install.

This is how the 2026-09-01 correction was found: ATK reads GRB garment skinning
as **four-influence**: at vertex bytes 24–31 on the stride-36 Walker coat (not two-bone at
32–35, which is a colour channel there); stride-48 garments carry them at 32–39. See [`../meta/research-log.md`](../meta/research-log.md).

---

## 🧵 `rebind_check.py` — will this rebound garment actually move?

The pre-flight check for [the project goal](../meta/project-goal.md). You have
taken a vanilla garment's weight painting onto a new mesh and you are about to
import the GLB and repack. **Launching the game is the expensive step** — a hung
GRB needs `taskkill /F /T` — so this answers, from files alone, the question a
rebind actually fails on:

> Does the new mesh's weight painting reach the bones Reflex3 actually drives?

```
python rebind_check.py --skeleton Tsec_Trench_AddonSkeleton.data --mesh MyPoncho.glb
python rebind_check.py --skeleton Player_Kilt_Addon.data --mesh New.glb ^
       --donor 87874_-_TP_Tacvest_Walker_Coat_LOD0.data
```

*(The second command only shows where `--donor` goes. As written it pairs the kilt's rig with
the Walker coat, which most likely trips the hard stop, "This skeleton drives NONE of the bones
your donor uses": the coat weights its own dangle bones, and the kilt rig drives the kilt's.
Untested as a pair. For a real check, pass the donor garment that the skeleton belongs to.)*

```
[  ok  ] Influences per vertex within GRB's Joint4 limit
[ FAIL ] Weight coverage 75.00% - 3 of 12 vertices have NO weight
[ FAIL ] 1 bones the donor uses are in the rig but carry NO weight
           These chains will not move, and ATK 'removes unused bones' on GRB
           import - so they may vanish from the mesh entirely and take the
           physics with them.
[ FAIL ] 1 bones the donor uses are absent from the GLB's skin
```

(with `--donor`; without one these two lines say "the rig drives" and are WARN, not FAIL)

**Why this tool can exist here and nowhere else.** ATK reads GRB meshes and
skeletons but **cannot parse Reflex3** — its parser validates Mirage's constants
and is gated behind `Version != Game.Mirage`, so for GRB it keeps the constraint
blob as an opaque Base64 lump. This repo decodes it ([`reflex3.py`](reflex3.py)).
The question above needs *both halves at once*, and only this repo has both.

Its GLB reader is stdlib only (no Blender). Reading the skeleton needs the game's Oodle DLL
(found by walking up from the file, or `--oodle`), and `--donor` needs ATK through
`atk_bridge.py`. Exit code is `0` on pass/warn, `2` on fail, for scripting.

### How bone names are matched — the bit that makes it work at all

Reflex3 addresses bones by **CRC32 of the exact-case bone name**, and most of
GRB's per-garment dangle bones are *not* in ATK's dictionary (only 8 of 30 resolve
on the Walker coat). So ATK writes those glTF nodes with the **number** as the
name — `HashedData.GetHashedString` falls back to `id.ToString()`.

That fallback is load-bearing: **a numeric node name IS the bone hash.** A name is
taken literally when it is all digits and CRC32-ed otherwise (exact/lower/upper,
matching how ATK builds its map); Blender's `.001` suffixes are stripped. Names
that match nothing are reported as a warning — the tool degrades to *"I cannot
check this"*, never to a silent pass.

> **Inferred, not verified:** that a Blender round trip keeps ATK's numeric node names verbatim.

**Pass `--donor` (the vanilla garment's `.data`).** It scopes the physics check to the
bones the *original* garment actually used. Without it the whole rig is in scope — and
a character rig drives hair, straps and other garments, so a perfectly good coat gets
reported as failing dozens of bones it was never meant to touch. Findings drop to
warnings when no donor is given, because the tool genuinely cannot tell the difference.

**Pass `--spec rig.json` for a chain you wrote yourself** (2026-11-29). No vanilla mesh
is painted for a new chain, so `--donor` cannot scope it. `--spec` puts the bones the
spec's records drive in scope instead, and with both flags the scope is the union:

```
python rebind_check.py --skeleton 1_-_Addon_body_samFisher.data --mesh Poncho.glb --spec rig.json
[  ok  ] 24 of the 24 bones the spec drives carry weight from your mesh
```

⚠️ **Fixed 2026-11-29: the donor read assumed the Walker coat's layout.** It read the
joints at vertex bytes 24/28 whatever the stride. On a stride-48 top (joints at 32) it
read UV bytes as joints. The samFisher top came back as "87 of 87 bones weighted" with
2 single-influence vertices, against the true 78 bones and 2,276. The offset is now
parsed from `VertexFormat` with `rig_census.joint_offset`, and ATK decodes any format it
cannot parse. Any `--donor` check run on a stride-48 garment before 2026-11-29 used the wrong
bone set: re-run it.

⚠️ **It checks files, not the game.** It cannot tell you whether a modified
skeleton loads at all. No edited Reflex3 blob of ours has been confirmed in game yet (lane 2B
step 2 in [`../meta/next-session.md`](../meta/next-session.md)).

---

## 🎪 `rig_census.py` — which bone-physics rigs actually **move** a mesh?

`rebind_check.py` above answers *"will my new mesh move on this rig?"*. This one
answers the question that comes **before** it: *"which rig should I even be
copying?"*

It matters because a rig can carry 62 KB of Reflex3 constraints and move nothing
visible. `Tsec_Trench_AddonSkeleton` is 43 KB of bone physics assigned right next
to a flowing trench coat — and **no LOD of that coat carries any weight on any
bone the rig drives**. The coat flows because of its *cloth*. A plan built on
"copy the trench coat's rig" is built on a rig that, as far as that coat is
concerned, does nothing.

```
python rig_census.py --install "H:/SteamLibrary/steamapps/common/Ghost Recon Breakpoint"
python rig_census.py --install <GRB> 28398_-_TEAMMATE_Template.data --csv out.csv
python rig_census.py --install <GRB> --grep Backpack --all-lods
```

With no container given it censuses `TEAMMATE_Template` and `PLAYER_Template`,
which between them hold every player-wearable item's build table.

### What it joins

Three things that had only ever been joined by hand:

```
BuildTable row  ──►  Skeleton handle      the rig          (entity_skeletons.py)
                └─►  GraphicObject        the meshes
Skeleton        ──►  Reflex3 driven bones                  (reflex3.py)
Mesh            ──►  per-bone Joint weights                (ATK, via atk_bridge.py)
```

and then intersects: **do any of this row's meshes carry weight on the bones this
row's rig actually drives?**

### The three verdicts, and why there are three

| bucket | means |
| --- | --- |
| **MOVES A MESH** | a mesh in the same row weights bones the rig's Reflex3 records *drive*. This is the donor shortlist. |
| **NO WEIGHT ON ANY DRIVEN BONE** | meshes were found and checked, and none of them touch a driven bone. Weight on a record's **parent** is reported separately — that is the chain's anchor, and a mesh hanging off it does not swing. |
| **NO MESH IN THE ROW** | the row assigns a rig but no mesh reachable from it. **Not evidence either way** — it is a gap in what can be seen, not a finding. |

That third bucket exists deliberately. Collapsing "we found nothing to check" into
"it drives nothing" is how a rig gets written off for the wrong reason.

### Things it gets right that are easy to get wrong

- **Per row, never per table.** `Hats_forREGULAR` holds hundreds of rows, each a
  different hat with its own rig and mesh. Pairing across the whole table would
  invent motion that is not there, so rows are read through ATK's own `BuildTable`
  reader and paired only within a row.
- **Sub-tables are followed one level.** A garment's mesh is not always in the row
  that names the rig — the Walker coat's mesh and cloth live in
  `TP_TACVEST_Walker_Coat_Cloth`, a sub-table of `TP_VestMedium_Walker`.
- **The joint offset is parsed, not assumed.** GRB garments use at least strides
  32, 36 and 48, with the joint block at 24, 24 and **32**. A fixed offset reads a
  stride-48 backpack's normals as weights and reports a fully skinned mesh as
  carrying none. The offset comes out of `VertexFormat`, the parsed tokens must add
  up to the mesh's own stride, and the result is cross-checked against ATK's own
  `PackedJoints` decode before it is believed — with a per-vertex fallback through
  ATK when they disagree.
- **Record head, not record parent.** A Reflex3 record is
  `u32 BoneID | u32 ParentBoneID`; `BoneID` is the constrained bone. Counting both
  would score a garment as moving because it is anchored.

### Limits, stated rather than hidden

- LOD0 only unless `--all-lods`.
- A `GraphicObject` handle usually points at a `LODSelector`, and **ATK's own
  LODSelector reader fails on GRB** (`Failed=True`, every LOD null, and `WriteXml`
  then throws). The mesh IDs are recovered by scanning the LODSelector payload for
  64-bit values that are `Mesh` containers — which finds all five kilt LODs.
- Only rigs *assigned by a table in the containers given* can appear. A physics rig
  nothing assigns is invisible to this.
- **Record heads only.** Types 9 and 11 carry a count and constrain up to twelve
  bones per record (the 2026-09-20 grammar), but the census counts each record's
  head bone. Counting all of them raises the driven count of 115 of the 148 rigs
  and, checked on 2026-09-22, changes no verdict.
- **It reads files, not the game.** "This mesh is weighted to bones this rig drives"
  is a much stronger statement than the trench-coat premise it replaced, and still
  not the same as having watched it move.

READ-ONLY: containers are read straight out of the forges by offset. Nothing is
unpacked, nothing is written, no forge is opened for writing.

---

## 🧶 `clothmap.py` — read a cloth's render↔sim mapping, and prove it

A physics garment in GRB is two meshes: a low-detail **simulation cage** that swings, and the
**visible mesh** you see. The visible mesh follows the cage through a stored mapping — one record
for every render vertex the cloth moves. This tool reads that mapping completely and, if it can find
the garment's own render mesh, **rebuilds the mesh from the cage** so you can see it's right.

```
python clothmap.py 34224_-_TP_WalkerCoat_Cloth.data
python clothmap.py 34224_-_TP_WalkerCoat_Cloth.data --install "H:/SteamLibrary/steamapps/common/Ghost Recon Breakpoint"
python clothmap.py cloth.data --mesh 87874_-_TP_Tacvest_Walker_Coat_LOD0.data --lod 0
python clothmap.py staging\cloth.data --oodle "<install>\oo2core_7_win64.dll"   # a .data outside the game tree
```

```
  LOD0  body Sim_TP_Tacvest_Walker_Coat_LOD0_0x18D7D8D7DBB_0
    sim cage 170 verts; render mesh 1816 verts, 1268 cloth-driven (70%), 548 skinned only
    position  u,v in [-0.2631, 1.08]   h in [-0.0276, 0.02937]
    ...
    layout: OK
    MotionBody carries the same numbers: 11/11 checks
    rebuilt from the cage vs the real mesh (1268 vertices):
      position  median 0.384 mm   p99 1.15 mm   max 3.55 mm
      normal    median  3.84 deg
```

**What a record is.** Twelve quantized bytes plus a sim triangle: a `(u, v, h)` point on that
triangle for each of **position, normal, tangent and binormal**, i.e. barycentric weights
`(u, v, 1−u−v)` plus a height along the cage's normals. The table in front of the records says which
render vertex each record belongs to, and records are in render-vertex order. The full layout is in
the module docstring and in [`../docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md).

**What the checks mean.**
- `layout` — the block's own dword offsets, the table and every record agree with each other.
- `MotionBody carries the same numbers` — 11 cross-checks between the block and the body's §4374,
  §4376–4380 and §4403–4410, which store the same quantization and the tangent/binormal bytes a second
  time. **All 1,716 pass** across the game's 156 cloth bodies.
- `rebuilt from the cage` — needs ATK (via [`atk_bridge.py`](atk_bridge.py)) to read the mesh.
  `--install` finds the mesh from the body's `Sim_<Mesh>_LOD<n>` name.

**Why this matters.** Putting a garment's cloth onto a **new** mesh means writing a new mapping, and
vanilla already does it once. Kropotkine's trench coat runs on a sim cage byte-identical to Blake's,
with a mapping regenerated for his own mesh. This tool is the reader half; [`clothbind.py`](#-clothbindpy--write-a-cloths-mapping-put-a-garments-cloth-on-a-new-mesh) (below) is the writer.

### Ghost Recon Wildlands cloths (added 2026-10-08)
Wildlands keeps the same mapping in an older form: one plain-float `SoftBodyVertexMapping` per
visible vertex, in the slot GRB leaves empty, and no quantized block. `clothmap.py` reads both and
says which one it found. The Wildlands mesh check reads the mesh with
[`grw_mesh.py`](grw_mesh.py) (ATK can't read Wildlands) and finds it in the install's forges.
```
python data_inspect.py --forge "D:\...\Wildlands\DataPC.forge" Cloth_UNP_ElYayo_Poncho --extract grw
python clothmap.py grw\Cloth_UNP_ElYayo_Poncho.data --install "D:\...\Wildlands"
```
```
  LOD0  body Sim_CN_Primary_ElYayo_Poncho_LOD0(0x6957BBF7E7)   [Wildlands layout: SoftBodyVertexMapping objects]
    sim cage 456 verts; render mesh 525 verts, UseVisualSkinning on 85
    h in [-0.000529, 0.0119] m   weights applied as (1-u-v, u, v)
    layout: OK
    rebuilt from the cage vs the real mesh (525 vertices):
      position  median 0.124 mm   p99 1.96 mm   max 3.40 mm
```
A record's three floats are a height and two weights, applied in the order `(1−u−v, u, v)`, which
is rotated against GRB's. When the cage is named for a different mesh than the one it drives (a
**rebound** cloth: Wildlands' plastic poncho runs on the ghillie top's cage), `--install` finds the
wrong mesh and says so; pass the real one with `--mesh`.

⚠️ **Reads files, not the game.** Sub-millimetre agreement with the shipped meshes is strong evidence
the decode is right. It is not evidence that the game accepts a mapping *you* write — that is still the
in-game gate in [`../meta/next-session.md`](../meta/next-session.md). READ-ONLY.

---

## 🪡 `clothbind.py` — WRITE a cloth's mapping: put a garment's cloth on a new mesh

The other half of `clothmap.py`. Give it a **donor cloth** (whose simulation cage, constraints and
paint you want to keep) and a **render mesh**, and it computes the mapping from geometry and writes it
back the way GRB stores it. That is the project's goal in one command: the coat's cloth, your poncho.

```
python clothbind.py --selftest
python clothbind.py check 34224_-_TP_WalkerCoat_Cloth.data --mesh 87874_-_TP_Tacvest_Walker_Coat_LOD0.data --lod 0
python clothbind.py bind  30291_-_IanBlake_TrenchCoat_Cloth.data --mesh MyPoncho_LOD0.data --lod 0 --out poncho.Cloth
```

**`check`** re-encodes a mapping Ubisoft shipped, from that garment's own mesh, and says how close it
comes. Walker's coat, LOD0:
```
    triangle = Ubisoft's §4393: 98.90%   (ties on a shared edge/vertex: 76; ... theirs is farther by median 0.0 um, max 5.8 um)
    rebuilt position vs the mesh, median / p99 / max mm:  ours 0.198 / 0.60 / 0.75   shipped 0.384 / 1.15 / 3.55
    rebuilt directions, median degrees (ours / shipped):  normal 0.71 / 3.84   tangent 0.84 / 2.94   binormal ...
    written and re-read by clothmap: layout OK, block<->body checks 11/11
    same as shipped: 4393 NO, 4414 yes, table yes, section order yes, section sizes yes, payload length yes
```
It picks the same cage triangle as Ubisoft for about 99 % of vertices (98.8 % median per LOD over
114 LODs; the rest are ties or near-ties, Ubisoft's pick at most 65 µm farther),
writes a resource whose structure matches the shipped one field for field, and rebuilds the mesh
**closer** than the shipped mapping does. The bytes themselves differ: Ubisoft's values are not an exact
inverse of the mesh they shipped, so no exact-inverse encoder can reproduce them from that mesh
(why their inputs differ is *inferred*). The research log
has the numbers over the whole game.

**`bind`** writes a decompressed `.Cloth` (what ATK's unpack writes for a cloth `.data`) with one LOD
rebound. It rewrites the mapping block, every MotionBody section that repeats it, and the LOD's
VisualMesh handle (the render mesh's ID). It changes nothing else, and it refuses to write a result that
`clothmap` can't read back cleanly. Which render vertices the cloth drives is your choice:
`--bind near:0.03` (within 3 cm of the cage, the default), `all`, `mesh` (a `bound` flag per vertex in
`--mesh-json`), or `donor` (keep the donor's table; same vertex count only).

The mesh comes from `--mesh` (a GRB mesh `.data`, read through ATK), `--grw-mesh` (Wildlands, read by
`grw_mesh.py`) or `--mesh-json` (a plain vertex list in metres, for meshes straight out of Blender).
The new VisualMesh ID comes from `--mesh`/`--grw-mesh`, the JSON's `id`, or `--mesh-id`; with none,
the donor's ID is kept. If the LOD tail holds more than one candidate (10 of 114 vanilla LODs),
`bind` stops; pick one with `--donor-mesh-id`.

⚠️ **Nothing this writes has been loaded by the game.** Whether GRB accepts a cloth we wrote is lane 2
STEP 1 in [`../meta/next-session.md`](../meta/next-session.md), and it still needs a launch. E1, the
encoder's first in-game test (both kilts re-encoded with `bind --bind donor`, packed with
`clothwrap.py --pack`, 134/134 offline checks), is staged with STEP 1 on SylDesk and has not been
run. `bind` writes a `.Cloth`, not a `.data`; `clothwrap.py --pack` puts it into the donor's
container, any length (2026-11-30). Both `clothbind.py` and `clothwrap.py` take
`--oodle <oo2core_7_win64.dll>` for a donor or mesh `.data` outside the game folder.
To rebind several LODs, chain the calls: the `.Cloth` from one `bind` is the donor of the next.

`bind` keeps §4356 (`ClothDefinition`) as the donor's. Measured on 108 vanilla bodies, no flag in
it tracks whether §4414 is present. Its `MeshMappingsCount` equals the number of §4374 mapping
groups in 108 of 108, and `bind` refuses to write a body where that breaks. READ-ONLY on every
input.

---

## 🦙 `grw_mesh.py` — read a Ghost Recon Wildlands mesh, no ATK needed

ATK can't open Wildlands at all, so this reads a Wildlands render mesh itself (no ATK *reader*; it
does need ATK's `Libs\lzo.dll` for the LZO blocks, found the way `atk_bridge.py` finds ATK — as does
every Wildlands read in this README): positions, normals,
UVs, skinning and triangles. It can write an **OBJ** you can drop straight into Blender.
```
python grw_mesh.py --forge "D:\...\Wildlands\DataPC.forge" CN_Primary_ElYayo_Poncho_LOD0
python grw_mesh.py grw\CN_Primary_ElYayo_Poncho_LOD0.data --obj poncho.obj
```
```
MESH: CN_Primary_ElYayo_Poncho_LOD0
  525 vertices, 911 triangles, stride 32, format byte 0  (clustered)
  QuantizationFactor 2.0   UVQuantizationFactor 0.994766
  bounds  x [-0.366, 0.331]  y [-0.257, 0.162]  z [0.802, 1.603]
  skin weights per vertex sum to [255]
  index max 524 (of 525 vertices)
  submeshes 1; bones per submesh 23
```
**How it knows the layout.** ATK's own GRB mesh readers fit Wildlands with one `u32` fewer in
each of `ClusteredMeshData` and `MeshData` (the fields are in the module docstring). Its vertex is GRB's 32-byte garment
vertex, or 40 bytes with eight bone influences. Careful: the format byte means different things in
the two games. Wildlands' `1` is 8 influences; GRB's `1` adds a colour channel. Each line of the
report doubles as a check: weights must sum to 255 and indices must stay inside the vertex count,
or the report says which assumption broke.

**What it covers.** A census of the whole install parses the structure of all 46,609 distinct
meshes. Vertices decode for the skinned layouts (garments, characters: strides 32 and 40). Static
props and world geometry use six other layouts that aren't mapped yet, and the tool says so
instead of guessing.

**Why it's trustworthy.** The scales were confirmed against independent data. The game's cloth
stores each visible vertex's UV as floats, and these decode to match them to 1.5e-5. Rebuilding
the positions from the cloth cage lands within 0.12–0.45 mm (median) on five garments. READ-ONLY.

---

## 🌎 `grw2grb.py` — convert Wildlands meshes and textures into GRB's formats

The first piece of the Bolivia port. Both games ship 6,202 of the same entry IDs, so the same asset
exists in both formats. Every rule in this tool was worked out from those pairs. It checks itself the
same way: convert the Wildlands copy, compare it with GRB's own file.
```
python grw2grb.py selftest
python grw2grb.py mesh    ENV-ARI-ALT-LAN-CIV-SantaMuerteBig-A_LOD0 --drop-uv1 -o out
python grw2grb.py texture ENV-SPE-Religious-SantaMuerte-A-BonesDecals_DiffuseMap --with-mips -o out
```
```
Mesh        1315 shared entries: re-baked 819, same length 343, identical 153
TextureMap  1378 shared entries: same length 735, re-baked 424, identical 219
PASS - 'identical' means byte-for-byte GRB; the rest differ in content Ubisoft re-baked
```
**What "identical" proves.** 153 meshes and 219 textures come out byte-for-byte equal to GRB's
files. The others differ only where Ubisoft re-exported the asset (new vertex counts, re-encoded
pixels, a re-assigned category), never in a field the converter writes wrong.

**What it converts.**
- **Meshes:** header fields renumbered and inserted; vertex and index data copied as they are.
  `--drop-uv1` handles Wildlands' 28-byte two-UV layout, which has no byte-identical GRB twin.
- **TextureMaps:** a header field dropped, a size field added, pixel-format numbers shifted.
- **Top mips** (`--with-mips`): copied unchanged; the pixel data is identical in both games.

Each output is a GRB container named `1_-_<name>.data`, ready for an ATK unpack folder.

**What it doesn't (yet).** Materials are re-templated, not converted. GRB moved Wildlands materials
onto new shaders and kept the same textures; the library's `transplant_material` clones a real GRB
material and points its texture slots at the Wildlands textures. Entities (`grw_entities.py`), collision (`havok_tag.py`,
`grw_cell.py --collision`), terrain heights (`tbf_patch.py`), terrain materials (`terrain_material.py`)
and learned material conversion (`grw_materials.py`) came after. Navmesh is not ported; GI and sound
were surveyed offline (2026-10-10, ninth).

It caps its own memory (2 GB by default, `--max-mb` to change) so a bad input can't take the machine
down. READ-ONLY on both installs; install paths from `--grw`/`--grb` or `GRW_INSTALL`/`GRB_INSTALL`, else
the SylDesk defaults `D:\SteamLibrary\steamapps\common\Wildlands` and
`H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` (the same holds for `grw_cell.py` and
`tbf_patch.py`).

---

## 📦 `prefetch_inspect.py` — what a forge preloads alongside each entry

Every forge carries one **PrefetchingFileInfos** table (entry ID 145): for each entry, the other IDs
the game loads with it. An item that only exists in a mod needs its own record there. This reads the
table from any forge, or one record file such as a `grbmod` package's `records/bin/prefetch/*.bin`.

```
python prefetch_inspect.py "D:/.../Ghost Recon Breakpoint/DataPC.forge"
python prefetch_inspect.py "D:/.../DataPC.forge" 0x1ACBFE0A150 --install "D:/.../Ghost Recon Breakpoint"
python prefetch_inspect.py DataPC_patch_01_000001F01C1B0200.bin --install "D:/.../Ghost Recon Breakpoint"
```

```
FILE: DataPC.forge   PrefetchingFileInfos 581,208 B
  50 LZO1X block(s) -> 1,607,232 B; frame ends at 581,208 of 581,208
  48,705 record(s); table closes exactly: True
  TP_Top_ScubaDiver (0x1acbfe0a150): 4 item(s)
    0x000001acbfe0a28f  [010000]  TP_Top_ScubaDiver_LOD1
    ...
```

The table is **LZO1X**-compressed, not Oodle, so it needs no game DLL. `--install` indexes every
forge in the folder so listed IDs print with names. The format and what's still unknown are in the
module docstring and in [`../reference/grbmod-package-format.md`](../reference/grbmod-package-format.md#prefetch-records).
READ-ONLY.

## 🧱 `grw_cell.py` — transplant whole Wildlands cells into a Breakpoint cell

The assembler behind the 2026-10-10 world tests (W5–W8 in
[`../meta/research-log.md`](../meta/research-log.md)), promoted from scratch scripts. It brings the
objects a GRW cell's GridCell activates, plus everything they reach, converts them, and writes files
for the host world's `_patch_01` unpack folder.

```
python grw_cell.py port Cell02757_DataBlock --host Cell45147_DataBlock ^
    --patch-forge "<backup>/DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge" ^
    --anchor=-4651.07,6228.54,233.67 --offset=-30.4,48.6 ^
    [--ground grid.npy --ground-origin=-4801,6078 --ground-step 0.5] [--census DIR] -o out_dir
```

It applies every rule learned in game: physics stripped and `ResetData` nulled; **no inline meshes in
GRB cells** (each mesh becomes an entry carrying its materials); a **TextureSet on every material**
(synthesized when GRW had none); rigid group placement from content, not group origins; AutoGroup props
seated on a ground grid (`tbf_read.Heightfield`); GridCell activation-boundary insert; re-ID of every
shipped ClassID found in GRB (entry index, plus the full inner-ID census with `--census`); and 145
records (the host's tree record gains the new mesh dependencies). It refuses to write if any shipped
reference doesn't resolve, and it names each dangling target and the resource that holds it.
`--patch-forge` must be the **vanilla** patch forge; it numbers the output files. Use a verified copy
of the current, unmodded patch forge, not ATK's `Backups\` copy (on a modded install that can be the
oldest, pre-update state). Copying the output into the unpack folder and repacking mutates the live
forge, so make a verified backup of it first. Materials default to
the W6b-proven clone path; `--materials learned` uses `grw_materials.convert_pair` (not yet tested in
game). Read-only on both installs; writes only `-o`.

Several cells at once work: pass them all, and `--ground-tbf` samples GRB's own terrain under every
object. A 3×3 block around Cell02757 (cells 2628–2630, 2756–2758, 2884–2886) assembles with 0 dangling
references. It brings 64 objects, 70 mesh entries, 32 textures and 60 mips, with 8 re-IDs. This is
offline only; it has not been tried in game yet. The block added three rules:
- **Per-instance material overrides are dropped.** GRW rocks that blend into the terrain carry a
  `MaterialOverrider` and `MeshInstanceMaterialInfo.InstanceMaterial` refs to `BLE_*_TER-*#` materials
  stored in the GRW cell. Those overrides are removed, and `InstanceMaterial` falls back to the mesh's
  own material.
- **TextureSet slots come in two forms.** A slot is `01 01 <id>` in mesh-entry copies of a set and
  `01 02 <id>` in cell copies. Either form is nulled when its texture isn't shipped.
- **Diffuse and normal maps come from the material's TextureSet first.** Textures named in the material
  itself (terrain-blend and detail inputs) are used only where the set has none.

GRW power-line `wires` entities are skipped because there is no layout for them yet.

`--collision` (needs `--census`) keeps static collision. The RigidBody, Inert and MergedPhysics
components stay, and destructibles still go. Primitive shapes go inline into the host. MeshShapes
become their own `_RT`-style entries with the Havok blob converted by `havok_tag.py`, and each one is
listed in the host's 145 record. Collision materials keep their GRW IDs, because GRB has the GRN
library under the same IDs: each entry embeds GRB's own copy of the material it uses. Cell02757 keeps
15 InertComponents, 6 inline shapes and 4 MeshShape entries. The 3×3 block keeps 71, 15 and 15
(35,166 collision triangles, every one inside its tree leaf). This has not been tried in game yet.

`--shift=dx,dy,dz` (write it with `=` when dx is negative, as `--anchor=` above) replaces `--anchor`
and seating with one rigid move for everything. Pair it with
`tbf_patch.py`, which lays GRW's ground in under the block with the same shift; props then keep their
exact height above their own terrain.

## ⛰️ `tbf_patch.py` — lay Wildlands terrain into Breakpoint's, as a reversible patch

It moves GRW's ground under a transplanted block by the same `(dx, dy, dz)` as its props, and feathers
it into Auroa over a smoothstep band.
- **Only heights change.** Every node the region touches, at all 10 levels, gets a re-encoded height
  chunk and a recomputed min/max entry. Its material, FE and 00 rasters, BC1 colour, BC7 map and
  trailer stay byte for byte.
- **Nothing else is touched.** Nodes outside the band are left alone.

```
python tbf_patch.py build --src-rect 512,-5632,896,-5248 --shift=-5005.068,11668.535,-734.5 --feather 64 -o patch_dir
python tbf_patch.py check patch_dir
python tbf_patch.py apply  patch_dir --backup-dir <folder with the vanilla PCtgt_terrainlin*.tbf>   # mutates GRB
python tbf_patch.py revert patch_dir --backup-dir <same>
```

`build` and `check` are read-only. `build` and `grw_cell.py --ground`/`--ground-tbf` need numpy.

`apply` appends the new nodes to the file holding each node, then rewrites that node's 8-byte offset
entry and the min/max entries in all three files. It refuses to run unless the install is exactly the
vanilla state the patch was built on, and the backup folder holds files with the same SHA-256.

`revert` truncates the files back, restores the entries, and proves a full-file SHA match with the
backups.

For the 3×3 Bolivia block, the patch rewrites 131 nodes (80 at the leaf level) in 8 MB. The largest
height change is 53 m. Offline checks:
- **Props:** 76 prop pieces sit at the same height above the patched ground as above GRW's own,
  within 0.010 m.
- **Edges:** outside the band, the ground is bit-identical to vanilla.
- **Rehearsal:** apply and revert were rehearsed on copies of the 6 GB files. Every node read back
  exactly, and revert restored them byte-identical.
- **Not yet known:** whether GRB builds terrain collision from these heights. That needs a game test.

## 🧊 `havok_tag.py` — read Havok tagfiles, convert Wildlands MeshShape collision to Breakpoint's

A MeshShape's collision tree is a Havok binary tagfile: SDK 2016.1 in GRW, carrying its own types,
and SDK 2018.2 in GRB, pointing at a type compendium (`TCRF`). The tree codec is the same in both.
The SDK changes are only layout: the SIMD-tree root moves up by 8 bytes, GRB adds a flag byte,
SIMD nodes grow to 128 bytes, and the patch offsets move. Details are in
[`../reference/havok-meshshape.md`](../reference/havok-meshshape.md).

```
python havok_tag.py inspect <blob.tag> ...       # sections, SDK, items (type names when the file has them), patches
python havok_tag.py convert <grw.tag> -o <grb.tag>
```

As a library: `parse(blob)`, `static_tree(blob)` → (domain, nodes, count), `leaf_boxes(domain, nodes)`
→ {triangle: boxes}, `grb_blob(...)` and `convert(grw_blob)`.
- **Verified:** `grb_blob()` re-wraps 299 of 300 GRB samples byte-identically. The 300th has no tree
  at all.
- **Verified:** all 300 GRW samples convert, and in both games every leaf box holds its triangle
  under the same decoding rule.
- Writes only `-o`.

## ✍️ `prefetch_write.py` — give new or overriding entries their prefetch records

**Every entry you add to a GRB patch forge needs a record in that forge's own 145 table** —
**verified for a world-cell override** (2026-10-10, W2a/W2b in
[`../meta/research-log.md`](../meta/research-log.md)): without its record it crashed GRB on the save
load, and with the base record copied in it loaded and played. For other entries (a cloth override)
it is *inferred* from Ubisoft giving every patch entry one. ATK 1.3.1 repacks the stale 145 it
unpacked, so it never adds them.

```
python prefetch_write.py <forge or .PrefetchInfo> <donor forge> <ID> [<ID> ...] -o out.PrefetchInfo
```

Use the live forge (or an unpack folder `forge_inspect.py --folder` reports in sync) as the source,
never a stale unpack: its `.PrefetchInfo` silently lacks records the live forge has.

As a library, `add_records()` copies donor records and `add_raw(wrapped, {ID: bytes})` adds hand-built
ones. `make_record([(ID, TAIL_TEMPLATE | TAIL_TEXTURE), ...])` builds the vanilla Mesh pattern, and
`make_record([])` the empty record TextureMaps and CompiledMips carry. Existing records stay byte for
byte. New rows are inserted in ID order, and the table is wrapped like Ubisoft's: 32 KB LZO1X blocks
from a small built-in encoder, each block's check Adler-32 seeded 0 over the compressed bytes.
Every block is round-tripped through `prefetch_inspect`'s decoder before anything is written. Drop
the output file over the unpacked `<N>_-_PrefetchingFileInfos.PrefetchInfo` (back it up first) and
repack with ATK, after a verified backup of the live forge (ATK's `Backups\` is not a restore point on a modded install: it holds the oldest copy ATK ever made). Writes only the `-o` file.

---

## 🔁 After a game update: `mods_rebase.py` and `grb_profile.py`

A Steam update replaces GRB's `*_patch_01` forges with new vanilla ones, and every mod repacked
into them disappears from the game. The mods usually survive on disk: as ATK unpack folders (the GRB
Mod Manager 1.0.6 fills `Extracted\`), in a modded forge backup, or both. Repacking those old
folders brings the mods back, but it also reverts whatever the update changed
([`../docs/07-modding-workflow.md`](../docs/07-modding-workflow.md#5-install-️-usually-already-done)).
`mods_rebase.py` builds **new vanilla + every mod** instead. `grb_profile.py` then lets one
install alternate between that and plain vanilla, which the test harness needs.

**`mods_rebase.py`** (writes only to a new folder you name; refuses one inside an install or ATK):

```
python mods_rebase.py forge     --old OLD.forge --modded DIR --new DIR --out DIR [--dry-run]
python mods_rebase.py container --entry NAME --old OLD.forge --new NEW.forge --modded MODDED.forge --out OUT.data --work DIR
python mods_rebase.py pack      --folder DIR --old OLD.data --out OUT.data
python mods_rebase.py verify    FORGE FOLDER
```

- `OLD` is the vanilla forge the mods were packed on. On an install that ATK touched before the
  update, ATK's `Backups\` copy is exactly that. `NEW` is the update's vanilla, unpacked with
  `atk_repack.py unpack`.
- `forge` works per entry ID. It replays ATK's repack rule on the modded folder (leading-number
  order, first file per ID wins). It classifies each winner as vanilla or mod **by its bytes**
  against `OLD`. The output holds `NEW`'s file for every ID, except where a mod file won, so the
  update's own changes all survive. It reports every duplicate ID ATK silently dropped, and every
  *tie* (two different files, one ID, the same number, so ATK's choice is undefined; the first by
  name is taken).
- `container` is for a container both the update and the mods edited. On GRB that's the gameplay
  `DBContainerEntry_0X104634F921` and `TEAMMATE_Template`. It merges by record ClassID and stops on
  any record both sides touched. Then it writes the container with ATK's own `DataFile.Serialize`,
  reads the result back, and requires exactly the planned records, in order.
- `pack` is ATK's container repack without the GUI: one container's unpack folder becomes a new
  `.data`, using ATK's own `DataFile.Serialize`, with the old container's metadata. It reads the
  result back, and it must hold exactly the records ATK's selection picks from the folder. A
  record file named without `_-_` packs with an **empty** name, as ATK does.
- `verify` checks a repacked forge against its folder **by ID**. `atk_repack.py`'s byte check
  pairs files by name, so it reports NOT IN SYNC for mod files named without `_-_` (ATK packs those
  with an empty entry name). `verify` doesn't care about names.

**`grb_profile.py`** (`status`, `switch`, `save`, `verify`, `list`; default store
`D:\GRB_Profiles`). A profile is a folder of whole forges plus `SHA256SUMS.txt`. `save --from DIR`
promotes the forges of a modding workspace (repacked there, never in the install) into a new
profile. `switch` refuses
while GRB runs, and refuses before writing anything if any live forge's bytes are not stored in some
profile (a harness put-in, a new update, a hand repack). It copies to a `.profile-partial`,
fsyncs and hash-checks it, and renames it over the live forge. It holds a lock, and logs every
step. Two read-only second-reader reviews shaped it. The first found a data-loss path in the
first draft. The second found four hardening gaps:
- a failed copy could leave its partial behind;
- ATK was not checked, and the process check sat inside the stat-to-rename window;
- nothing was fsync'd before the rename;
- `mods_rebase --plan` could overwrite any file.

All of them are closed. Its behaviour is checked on a fake install with faults injected: 37 cases.

**Adding a mod afterwards, without touching the install.** The loop runs in a workspace:
1. GRB Mod Manager 1.0.6 installs into the workspace.
2. `mods_rebase.py pack` repacks any record container the mod touched.
3. `atk_repack.py repack` repacks the forge into the workspace.
4. `mods_rebase.py verify` checks it.
5. `grb_profile.py save <name> --from <workspace>`, then `switch <name>`.

One trap: 1.0.6's target table hard-codes the pre-update unpack position
`Extracted/23_-_TEAMMATE_Template.data`, and each installed mod's manifest carries its own
`gamePath`. Repointing the manager means rewriting both, plus its `backup_state.json`. The research
log (2026-12-05 (second)) records how that was done on SylDesk.

**The run that made them** (SylDesk, 2026-12-05; 184 mods onto Steam build 25349072). The update
changed few things, and no mod touched any of them. Everything here is verified offline; the
in-game check is in the research log.

| forge | built from | result |
| --- | --- | --- |
| `DataPC_patch_01` | the July modded forge, record-level | 2,484 entries: vanilla + 75 mod entries; DB container +720 changed, +1, −6 records; `TEAMMATE_Template` +226 changed, +1,510 records |
| `DataPC_Resources_patch_01` | the Mod Manager's unpack folder | 3,004 entries (1,437 vanilla, 20 of them replaced by mods, + 1,567 mod entries); 78 files ATK had dropped in July, 32 real mod-vs-mod ties |
| `DataPC_extra_patch_01` | the Mod Manager's unpack folder | 307 entries: 13 vanilla `WG_` builders replaced, 26 added |

Method and numbers: [`../meta/research-log.md`](../meta/research-log.md) (2026-12-05).

---

## 🗃️ Tools documented elsewhere

These have no section above. Each one's module docstring has its usage (the hand-rolled CLIs print
it when run with no arguments; `grw_materials.py`, `terrain_material.py` and `tbf_read.py` take
`--help`), and the linked note has the method and the results.

| Tool | What it does | Written up in |
| --- | --- | --- |
| [`db_inspect.py`](db_inspect.py) | list, extract and field-diff the gameplay records in GRB's `DBContainerEntry` | [`../docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md) |
| [`grw_entities.py`](grw_entities.py) | convert Wildlands world objects (Entity, EntityGroup, LODSelector, GridCell…) into Breakpoint's serialization | [`../meta/notes-entities.md`](../meta/notes-entities.md) |
| [`grw_materials.py`](grw_materials.py) | convert Wildlands Materials and TextureSets to Breakpoint templates, by rules learned from shared assets | [`../meta/notes-materials.md`](../meta/notes-materials.md) |
| [`grw_reid.py`](grw_reid.py) | deterministic re-ID of ported Wildlands objects, and a rewriter for the 64-bit references inside them | [`../meta/notes-id-collisions.md`](../meta/notes-id-collisions.md) |
| [`id_census.py`](id_census.py) | every resource ClassID in an install, and which IDs two installs share | [`../meta/notes-id-collisions.md`](../meta/notes-id-collisions.md) |
| [`linkcheck.py`](linkcheck.py) | check every relative link and `#anchor` in the KB's Markdown, by GitHub's heading-slug rules: `python tools/linkcheck.py <repo root>`. Reads Markdown only; exit 1 when a link is broken. No flags beyond `-h`/`--help` | [`../meta/research-log.md`](../meta/research-log.md) (the 2026-11-30 reader audit) |
| [`terrain_material.py`](terrain_material.py) | read `TerrainMaterialBank` / `TerrainMaterial` in both games and convert Wildlands terrain materials | [`../meta/notes-materials.md`](../meta/notes-materials.md), [`../meta/notes-terrain-tbf.md`](../meta/notes-terrain-tbf.md) |
| [`tbf_read.py`](tbf_read.py) | read and re-encode terrain `.tbf` files (both games); the reader behind `tbf_patch.py` and `grw_cell.py --ground` | [`../meta/notes-terrain-tbf.md`](../meta/notes-terrain-tbf.md) |
| [`grb_launch_watch.py`](grb_launch_watch.py) | launch or attach to GRB, follow Steam's hand-off to Ubisoft Connect, screenshot it and sort the outcome; on a hang it kills the game, and with `--granted` it runs a lane's pinned put-in and take-out | [`../meta/test-harness.md`](../meta/test-harness.md) |
| [`grb_harness.py`](grb_harness.py) | run one test from a run spec (`harness/*.run.json`): pre-flight, put-in, launch, probe and drive, quit, take-out, end checks, verdict | [`../meta/test-harness.md`](../meta/test-harness.md) §11 |
| [`grb_drive.py`](grb_drive.py) | capture GRB's frames (DXGI, BitBlt, PrintWindow); send input only with `--granted` and only while GRB is in front, handing control back at any real key or mouse move; walk menu paths; score hem motion for the kilt test | [`../meta/notes-harness-input.md`](../meta/notes-harness-input.md) |
| [`grb_drive_pad.py`](grb_drive_pad.py) | a virtual Xbox 360 pad on the ViGEm bus (stdlib + ctypes; needs the ViGEmBus driver installed). GRB reads it only while it's in front | [`../meta/notes-harness-input.md`](../meta/notes-harness-input.md) |
| [`grb_drive_wgc.py`](grb_drive_wgc.py) | a Windows.Graphics.Capture grabber for `grb_drive.py --method wgc`; header-checked, never run live, may draw a yellow border while capturing | [`../meta/notes-harness-input.md`](../meta/notes-harness-input.md) |
| [`grb_memprobe.py`](grb_memprobe.py) | read-only memory probe: finds the live kilt's cloth particle buffer through its cloth instance, gated on the running build's ChangeList, and reports the hem's drop against its rest pose | [`../meta/notes-harness-memory.md`](../meta/notes-harness-memory.md) |
| [`atk_repack.py`](atk_repack.py) | headless unpack and repack of a `.forge` through ATK 1.3.1's own engine, and a structural `compare` against an expected forge. Copies only: it refuses outputs in a GRB install or an ATK folder. `--selftest` needs no game data | [`../meta/notes-harness-repack.md`](../meta/notes-harness-repack.md) |
