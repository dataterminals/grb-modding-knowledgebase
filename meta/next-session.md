# Next session

> **🧭 Start here (2026-12-04).** The current map of the work is the lane table (*Six lanes*,
> below) and the latest research-log entries: 2026-11-29 (second) for lane 2B; 2026-11-29 (third)
> and 2026-11-30 (third) for lane 2A; 2026-11-30 (second) for lane 4; 2026-11-30 for lane 1;
> 2026-12-03 (fourth) to (eighth) and (tenth) for the test harness; 2026-12-03 (ninth) and
> 2026-12-04 for STEP 1's launches.
> Everything below is verified offline only, with one exception. **2A's STEP 1 ran in game twice
> (2026-12-03 and 2026-12-04):** GRB loads our modified kilt cloth, and its flipped gravity reaches
> the cloth instance in memory, but the hem still hangs normally
> ([STEP 1](#step-1--the-prerequisite-fork)). **Why, as of 2026-12-06:** MaxDistance caps the hem
> at 3.2 cm (verified), and no gravity factor reaches it (inferred). T1′ tests both: it is built and
> wired, and waits for a live run (STEP 1's "T1′ supersedes T1"). Nothing this repo's tools wrote
> for lanes 2B or 4 has been in game. The staged keyboard tests, all on SylDesk, each need the maintainer at
> the keyboard and their explicit yes. Run them in the [keyboard order](#keyboard-order-across-lanes-set-2026-12-01)
> below, one at a time:
>
> | Test | Staged in (SylDesk) | Forge it repacks | Steps |
> | --- | --- | --- | --- |
> | 2A STEP 1 (S1a, S1b), E1, control C0 | `D:\GRB_Backups\2026-11-30_lane2a\` | `DataPC_patch_01` + `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01` | lane 2, STEP 1 |
> | 2B — Hill → R1 → R2 | `D:\GRB_Backups\2026-11-29_poncho-rig\` | `DataPC_Resources_patch_01` | lane 2B, step 2 |
> | 4 — MK1 riflemen get `Miter_Omniscience` | `D:\GRB_Backups\2026-11-30_lane4-omniscience\` | `DataPC_patch_01` (DB container, then forge) | lane 4, step 2 |
> | 6 — Bolivia w8 → block9t | `D:\GRB_Backups\2026-10-10_bolivia-world\` | `DataPC_TGT_WorldMap_MaungaNui_Split_patch_01` (+ `.tbf`) | lane 6 |
> | 5 — photo-mode recon | nothing to stage | none (runtime only) | lane 5 |
>
> **Since 2026-12-03, a test harness can run these tests** ([`test-harness.md`](test-harness.md)).
> It launches GRB and sorts the outcome, reads the kilt's cloth from the running game's memory,
> captures frames, drives the operator with a virtual pad while GRB is in front, and repacks forge
> copies without ATK's GUI. Every run still needs the maintainer at the keyboard and their yes.
> Its first job was 2A STEP 1's S1a, run 2026-12-03 ([below](#step-1--the-prerequisite-fork)). Two
> harness bugs from that run are with layer 1: Store Python hides the default run folder from
> PowerShell (pass `--run-root` off `AppData`), and `world?` never fires in GRB's streaming open
> world.
>
> **Never:** repack from `Extracted\DataPC_patch_01.forge.stale-2026-07-03\`; repack SylDesk's stale
> `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` or
> `Extracted\DataPC_Resources_patch_01.forge\` without moving them aside and re-extracting; restore from
> ATK's `Backups\` (the oldest state — pre-update on SylDesk) or from the July
> `D:\GRB_KnownGood_ForgeBackup_2026-07-02\` copies (pre-update and modded). Lanes 2A and 4 repack the
> same forge from the same folder: run one test at a time, each starting and ending on
> `forge_inspect.py <forge> --folder <unpack folder>` IN SYNC. ~~SylDesk's install is vanilla except
> MaungaNui's split patch, which carries W7 (live since 2026-10-10). Where the 2A, 2B and 4 steps say
> "vanilla", they mean the forges those tests touch.~~
>
> **🔁 Since 2026-12-05 SylDesk's install runs the MODDED profile:** the maintainer's 184 mods,
> rebased onto the 2026-10-08 update ([research log, 2026-12-05](research-log.md)). After checking
> them in game the maintainer decided: *"we're not testing on vanilla anymore"*. The live baseline is
> now `DataPC_patch_01` `D4AB3374…`, `DataPC_Resources_patch_01` `33D5376A…` (38.26 GB),
> `DataPC_extra_patch_01` `D3AF1C0E…`. The Bootstrap patch is still vanilla (`FDC8EF01…`), and
> MaungaNui still carries W7. Every 2A, 2B and 4 step below that says "vanilla" or pins `754F960E…` /
> `8C295AFD…` was written for the old baseline, and its unpack folders are vanilla-based, so
> repacking them would wipe the mods. Restaging is the hub's call. `python tools/grb_profile.py
> status` says which profile is live; `switch vanilla` puts the vanilla set back, stored in
> `D:\GRB_Profiles\vanilla\`. **New mods go in through the workspace `D:\GRB_Profiles\workspace\`**
> (its `README.txt` has the loop). GRB Mod Manager 1.0.6 points there since 2026-12-05, not at
> `<install>\Extracted\`, whose `DataPC_patch_01.forge\` folder is the harness's
> ([research log, 2026-12-05 (second)](research-log.md)).
>
> The dated callouts that used to sit between here and the lane table (2026-08-31 to 2026-11-30)
> are in [*Provenance*](#provenance) at the end, text unchanged.

## Keyboard order across lanes (set 2026-12-01)

One test in the install at a time: a test's take-out runs, and its end check passes, before the next
test's put-in.

1. **Lane 2A:** [STEP 1](#step-1--the-prerequisite-fork). ~~S1a, then S1b or C0 if S1a's outcome
   calls for one → E1.~~ S1a ran 2026-12-03 and 2026-12-04. Our copy loads, and its gravity reaches
   the instance, but the hem hangs. Next: find what holds the hem, and reconsider S1b and E1 now that
   loading is proven (STEP 1).
2. **Lane 2B:** Hill → R1 → R2 ([step 2](#step-2--the-real-work-via-a-andor-b)).
3. **Lane 4:** MK1 riflemen get `Miter_Omniscience` ([step 2](#lane-4--the-gameplay--ai-database)).
4. **Lane 6:** the Bolivia builds, w8 → w9c → block9 → block9c → apply `terrain_block9` → block9t
   ([lane 6](#lane-6--the-bolivia-port-wildlands--breakpoint)).
5. **Lane 5:** the photo-mode recon in game ([lane 5](#lane-5--runtime-the-photo-mode)).

**Why 2A and 4 must never interleave:** both repack `DataPC_patch_01` from the same unpack folder,
`Extracted\DataPC_patch_01.forge\`. A put-in from one lane left in that folder rides along in the
other lane's repack, so neither launch would test one change. Each lane's steps start and end on
`forge_inspect.py <forge> --folder <dir>` IN SYNC, with `DataPC_patch_01` hashing to the vanilla
`754F960E…8D75`; finish one lane's take-out before the other lane's put-in. The other lanes don't share a forge with them:
2B repacks the Resources patch, lane 6 the MaungaNui split patch (and the `.tbf` files for block9t),
and lane 5 repacks nothing.

**Read [`project-goal.md`](project-goal.md) first** — Sami's north star, verbatim, and still the
reason this repo exists. Then the lane table and the latest entries named in *Start here* above.
*(Before 2026-11-29 this paragraph pointed at the 2026-08-09 and 2026-09-16 entries; the 2026-09-16
entry "The container walker was one byte off" is still the one that corrects 2026-08-14 to 09-16.)*

> **🖥️ Which machine are you on? (clarified 2026-09-10 — this is NOT path drift.)**
> This project is worked from **two** computers, and they disagree about drive letters:
>
> | | **SylG5** | **SylDesk** |
> | --- | --- | --- |
> | GRB install | `D:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` | `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint` |
> | ATK | `D:\Anvil Toolkit` | `E:\Anvil Toolkit` |
> | Blender | `D:\SteamLibrary\steamapps\common\Blender` | `G:\SteamLibrary\steamapps\common\Blender` |
> | This repo | `D:\Github Repositories\grb-modding-knowledgebase` | `H:\Github Repositories\grb-modding-knowledgebase` |
>
> The 2026-08-31 banner this replaces said "everything is on `D:` now" — true, on SylG5. Older
> research-log entries naming `H:` are equally true, on SylDesk. **Do not "fix" either set of
> drive letters**; they are records of a real machine, not rot. Forge backups live on `D:` on
> both.
>
> ✅ **The tooling no longer cares** (2026-09-10). `atk_bridge.py` searches for ATK and for the
> GRB install rather than hardcoding `D:` — `--atk <dir>` or `$GRB_ATK` to override. It had been
> SylG5-only since it was written; `tools/blender/grbblend.py` always searched.

---

## Six lanes. Know which one you're in.

| Lane | State | What it is |
| --- | --- | --- |
| **1 — Community tutorial absorption** | **resumed 2026-11-30**: 13 threads absorbed (10 new), the forum inventoried (87 threads), spncryn's BuildTable tutorial found in `#help-with-mods` | Working the *Tier 1 Imports* `#mod-tutorials` forum into the KB, thread by thread |
| **2A — Cloth→mesh rebind** | **⭐ ENCODER BUILT 2026-11-29**, offline; decoded 2026-09-18; **STEP 1 + E1 staged 2026-11-30** | The wrap is **decoded** (`clothmap.py`) and **encoded** (`clothbind.py`). Ubisoft's Bodark rebind is regenerated from Blake's cloth, and 114 vanilla LODs re-encode from their own meshes. The `.data` writer takes any length and is byte-exact on vanilla (2026-11-30). ~~Next: **the launches**, STEP 1 (does a cloth we wrote load?), then E1 (does our encoder's mapping drive the mesh?), staged in `D:\GRB_Backups\2026-11-30_lane2a\` (SylDesk).~~ **S1a ran 2026-12-03 and 2026-12-04: GRB loads our cloth** (resident byte for byte, gravity `(0,0,+10)` in the instance at `obj+0x180`), but the hem hangs normally (ratio 0.953, 0.955). Next: what holds the hem; then E1. ⛔ The ATK-side route is `MotionCloth`, **not** `SoftBody` (2026-09-08) |
| **2B — Skeleton bone-physics (Reflex3)** | **⭐ LIVE** — read side 2026-09-16; writer 2026-09-20, bone authoring 2026-09-21; **poncho rig generated, Hill → R1 → R2 staged 2026-11-29 (SylDesk), not run** | Same goal, different mechanism. Has a format, a corpus, vanilla exemplars, the exact record that assigns a rig, and mod precedents |
| **3 — Community record (crowdfunds)** | active 2026-08-23 → 2026-08-30; **caught up 2026-11-29** with #62–#65 and four closures | The funding system behind a large slice of the mod corpus, plus a live panel in a second repo |
| **4 — Gameplay / AI database** | **active 2026-09-16**; first write test **restaged for SylDesk 2026-11-30**, not yet run | How enemies see, hear, call for backup and cheat — `DBContainerEntry` records, binary-patched. The maintainer's own second track, not a detour from lane 2 |
| **5 — Runtime / photo mode** | **opened 2026-10-13**; offline prep done, in-game recon next | The first work inside the running game: "unchain" vanilla photo mode as a Cheat Engine table, then a DLL with free camera, time control and character posing. No forge is touched. [`docs/15`](../docs/15-runtime-and-photo-mode.md) |
| **6 — Bolivia port (Wildlands → Breakpoint)** | **opened 2026-10-10**; W7 loads in game; W8 to block9t built offline, **none tested** | Transplanting Wildlands' Bolivia cells into Breakpoint's world: meshes, entities, re-IDs, materials, collision, terrain heights. Assembled by `tools/grw_cell.py`; [lane 6](#lane-6--the-bolivia-port-wildlands--breakpoint) |

Lane 1 is not a detour — it turns the only real primary documentation GRB modding has into
something durable, and it produced independent corroboration of the 64-bit ID model from a
direction (hex editing) that had nothing to do with ATK. Lane 3 is provenance, not engine work: it
explains where a large slice of the catalogued mods came from and why so many of them never reached
Nexus. Lane 4 is gameplay, not art: the AI database, with its own doc tree and its own reasons to
exist. But **lane 2 is the north star**, and none of the others may be allowed to quietly become
the whole project.

**2026-08-14 changed which sub-lane is live.** Chasing an unrelated community question about
ragdolls surfaced **Reflex3**, GRB's per-bone physics system: present in every skeleton, carrying
real data in 512 of them (the 2026-08-14 sweep, before the update; SylDesk now reads 386 of 2,183), fully typed in ATK's source, and already used by vanilla to drive a
**flowing trench coat** with bones instead of cloth. Because bones are re-bindable by
weight-painting and cloth is not, **2B is now the shortest path to Sami's goal**. See
[`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).

> ⚠️ **Corrected 2026-09-16 (evening): the trench coat is cloth, not bones.** Its build-table row
> assigns a cloth *beside* `Tsec_Trench_AddonSkeleton`, and no LOD of either trench coat mesh
> carries any vertex weight on any bone the rig's Reflex3 records drive. Vanilla's bone physics does
> visibly move hair, backpack straps and vest rigs (meshes weighted to the driven bones); every
> flowing garment checked — both trench coats, the kilt, the Golem cape — is cloth. Route 2B is
> still mechanically sound, and weight-painting is still why it matters, but ~~**there is no vanilla
> bone-only flowing garment to copy**: a poncho on bones would be a new, hand-weighted chain rig.~~
> See the 2026-09-16 (evening) research-log entry.
>
> ⚠️ **Softened 2026-09-17 by the census** (below): no *flowing coat*, still true — but vanilla does
> move a garment **body** with bones. `Addon_body_samFisher` drives `Tpri_Top_SamFisher_LOD0` with
> **22** record heads (7 weighted, see below), 5,105 weight entries on record-head bones and **zero** on parents. The
> conclusion above rested on five rigs checked by hand; all 148 have now been checked.
>
> ⚠️ **Sharpened 2026-11-29:** of those 22 record heads only the **7 type-24 ball joints** carry the
> weight, and none is a type-21 swing record. It is a back-of-torso deformation rig, not a hanging
> garment. So *"a poncho on bones is a new, hand-authored chain rig"* stands. That rig now exists
> as files: [`examples/poncho-rig/`](../examples/poncho-rig/README.md).

---

## Lane 1 — keep working the forum

[`reference/community-tutorials.md`](../reference/community-tutorials.md) is the thread→page index
and the place to start. It records what's absorbed, what's known-but-not-absorbed, and the
five-step procedure for adding a thread. **Follow that procedure** — especially step 1 (fetch the
replies, not just the opening post; the corrections live there) and step 2 (read the attached
screenshots; several threads carry their key information only in images).

**13 threads are absorbed** (2026-11-30). The other ~74 known threads are inventoried in the index with topic and category, and its *Suggested next picks* line says where to go next. The maintainer intends to work through all of it.

### 2026-11-30 pass — done, and what to check offline

Absorbed: spncryn's BuildTable tutorial (`#help-with-mods`, 684 messages), Tenebrae's trigger swap and scope tutorials, jur3uk's reticle fix and dirt threads, spncryn's animation swap, SamiPuma's solid colours and laser, Shadadi_'s dirt removal, and MercerBlack's sling rig edit. New pages: [`docs/16`](../docs/16-gear-colour-camo-and-dirt.md) and [`reference/weapon-attachments.md`](../reference/weapon-attachments.md). Full write-up: the 2026-11-30 research-log entry.

**Offline checks this pass raised.** None needs the game running, and some need the base forge read-only:

1. **Female HEAVYVEST rig.** Does `Female_BP_BHCyaneDynamic_HEAVYVEST.Skeleton` exist, and under what ID? MercerBlack's line repeats the male `1788224495147` ([`skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md#field-precedent-a-released-mod-that-re-points-rigs-this-way)). Also confirm the other five sling IDs resolve to the names posted.
2. ~~**ATK's compile handler.** Trace what *Compile* does after `BuildTable.ReadXml` swallows an exception. Does it write the partial table?~~ **Done 2026-12-03:** yes. Nothing checks the failure. `BuildTable.Write` swallows its own errors too, so a failure in the column or row lists leaves a table cut off after `ShuffleSelection`, and Compile still reports success. A malformed tag inside `<BuildTable>` takes the same path, and *Import* reports its result backwards. With the default `OverwriteFileBackups`, the next compile overwrites the good `.bak`. Write-up: [`buildtable-xml.md`](../reference/buildtable-xml.md#what-compile-writes-after-an-import-xml-error-traced-2026-12-03); research log, 2026-12-03.
3. **What `1377104419531` is.** It's the mesh jur3uk's reticle fix points at, and participants imply the T5XI sliced mesh. Resolve it against `DataPC.forge`.
4. **Dirt round-trip.** Export → re-import a vanilla LOD0 and a modded LOD0 through ATK, then diff the three colour streams before and after. This tests whether jur3uk's "paint black" and Shadadi_'s "re-import unedited" land on the same data ([`docs/16`](../docs/16-gear-colour-camo-and-dirt.md#where-they-contradict-each-other)).
5. **`Layer2-Detail2/3/5-Color`.** Search the solid-colour tables for the precomputed CRC32s (`2328411128`, `750760012`, `1332708726`) to confirm the parameter names. Map which `VAR_*_solidColor_*` Index is primary in each slot.
6. ~~**A third DB hex dump decoded by tool, not eye.**~~ **DONE 2026-12-03.** All 270 `GR_WeaponDBEntry` records walked: 2,430 `CompatibleAttachmentSet`s parse with 0 failures, 9 per weapon, position = category (Barrel … UnderBarrel, then an empty 9th). The Scout's 1/3/7/17 are among its counts ([`weapon-stats.md`](../reference/weapon-stats.md#attachment-sets--lane-1s-check-6)).
7. ~~**Tenebrae's DB-as-XML zip**~~ **DONE 2026-12-03.** ATK-stamped XML of the AK47 and M4A1 records plus the container's entry index. Both records match today's vanilla bytes field for field, and ATK's hash list names 158 of 171 hashed fields (`v_iRateOfFire`, `v_iOptimalDamage_Pivot`, `v_fReloadDuration` …) ([`weapon-stats.md`](../reference/weapon-stats.md#how-we-know-the-names-check-7)).

### ~~The one test worth doing before more reading~~ — ANSWERED 2026-09-16, at ATK's repack

> **Yes, renumbering changes what reaches the game — through ATK, not the engine.** Both of ATK's
> repack paths (`DataFile.Serialize` for a container, `ForgeFile` for a forge) sort files by the
> number before `_-_` and **silently skip any file whose ClassID was already packed**. So when a
> vanilla copy and a mod copy of one resource share a folder, the **lower number wins** and the other
> is dropped without a message. Measured on SylG5's install: 259 ClassIDs with more than one file in
> the live `TEAMMATE_Template` unpack folder, and the container holds the lowest-numbered copy in
> **259 of 259**. Both field cases below fit it exactly — including *"the one that starts with 39 in
> patch01 … overwriting your edited ones"*. Source and measurement: the 2026-09-16 entry *"The
> container walker was one byte off"*; write-up in
> [`docs/08-naming-conventions.md`](../docs/08-naming-conventions.md). Re-running the vest case in
> game would confirm it, but no longer decides it.
>
> The original framing is kept below for provenance.

**Does renumbering a mod file to `1_-_` ever change in-game outcome?** There are now **two
independent field cases** where renumbering coincided with a behaviour change, and both are
confounded:

- The vest that showed UI-only until renumbered.
- The localization edits that compiled and repacked correctly but didn't appear, fixed by
  consolidating the XMLs into one container **renumbered to `1_-_`** — which bundles
  *consolidation* with *renumbering*, so it isolates neither.

The disk-collision mechanism explains both without any engine involvement: copying a mod file whose
exact `<N>_-_<Name>.<ext>` filename already exists in `Extracted\` silently replaces that entry.
The only plausible engine path is two entries sharing a real ID inside one forge, where write order
decides — but vanilla forges have zero duplicate IDs, and peer priority is still open.

**Test:** reproduce the vest case and use `data_inspect.py` to check for a filename collision
*before* renumbering. If there is one, the mystery is closed at the filesystem layer. To resolve
the localization case, separate the two variables — renumber without consolidating, and vice versa.

This matters beyond curiosity: mods ship advertised as *"renumbered to 1 to avoid replacing vanilla
files"*, and that claim is **wrong at the engine layer** — renaming protects the file on disk, but
only the embedded `ClassID` decides what the game replaces.

### Other open threads from 2026-08-09

- ~~**Locate spncryn's BuildTable tutorial.**~~ **FOUND and absorbed 2026-11-30.** It's an answer
  inside the `#help-with-mods` thread *"How To Change A Mods Model Choice?"*
  (`1328500299387900066`), not a forum post. It now lives in
  [`buildtable-xml.md`](../reference/buildtable-xml.md).
- ~~**ID byte offset in DB resources.** spncryn says "bytes 1-8"; our
  [`resource-type-ids.md`](../reference/resource-type-ids.md) layout says a payload begins with a
  `FileHeader` byte, putting the ClassID at offset 1. Either these types write no header byte or
  the phrasing is loose. Needs a hex check against a real `.DBToolSetting`.~~ **ANSWERED
  2026-09-16: both are right.** An ATK-unpacked resource file is `[FileHeader][payload]`; the
  header is one `00` byte for almost every resource, so the ClassID is at bytes 1–8. (In the
  container itself the header sits *between* the name and the counted payload.) Only resources
  carrying an object-block-allocator table — 17 `Animation`s in the DB container — have a longer
  header, putting the ClassID at 8 + 12N.
- **ATK 1.3.4 is in the wild, and 1.3.5 (2026-07-13, full PrefetchingFileInfos) and 1.3.7 are out**
  (community-reported, 2026-10-04 entry); this KB's format facts were decompiled from **1.3.1**.
  Confirm nothing relevant changed before treating 1.3.1 behaviour as current. *(Partly settled
  2026-08-09: the build installed on SylDesk — `E:\Anvil Toolkit\` — **is 1.3.1**, so KB facts match the
  tool actually in use. A 1.3.4 build still hasn't been examined.)* **2026-12-06:** Nexus lists
  **1.3.7** (2026-09-09) as current. Its changelog adds custom cloth for Unity/Syndicate and fixes
  GRB vertex colour 3 being deleted on import (1.3.3). **Decompiled later that day** (the
  maintainer's yes; `D:\ATK\v1.3.7\` on SylDesk, never run): GRB is still gated out of cloth,
  and its new ClothPackage builder mapped §4365 MaxDistance. The rest of 1.3.7 is unread
  ([`../docs/04-anvil-toolkit.md`](../docs/04-anvil-toolkit.md)).
- **BuildTable unknowns:** ~~the `Type` code~~ (resolved 2026-09-16; Vector4 `0x0D0000` added
  2026-11-30). Whether `ForceBuilTableTOCOrder` (ATK's spelling) is ever populated. Resolve
  field-name hashes `x73B5D0A0` / `x67660D91`. ~~Only one export seen~~: weapons, solid colours,
  backpacks, vests and hair CFGs are all sampled as of 2026-11-30.
- **Can the item-wheel icon be re-pointed** by the same hex technique? This closes the
  "looks like a duck, quacks like a lion" gap that cost the swap tutorial's requester days.

---

## Lane 2 — the cloth rebind (Sami's north star)

**The goal:** put an existing in-game garment's cloth physics onto a NEW mesh — a flowing coat
replaced with an outside-source poncho that keeps the coat's cloth physics. This is a **REBIND**
problem (bind vanilla `.cloth` to new geometry), **not** parameter tuning. Parameter tuning is a
side quest; don't let it become the objective again.

### STEP 1 — the prerequisite fork

Can a modified cloth take effect *at all*? Everything in route (A) depends on the answer. **For
loading, yes (2026-12-04):** the game reads our cloth file from the patch-forge override, and its
values reach the runtime instance. What a gravity flip *does* is still open.

> ✅ **T1′ supersedes T1 (2026-12-06).** ATK 1.3.7's decompile and layer 3's bytes closed the
> polarity question. MaxDistance is §4365 buffer 4, 0 = pinned (verified). Female kilt LOD0's cap
> is 3.2 cm, the tightest of 108 bodies, and the live particles sit at it (verified). Kind 0 is
> the gravity factor, 0 on every particle (inferred). T1 leaves the cap alone, so it can't free
> the hem. **T1′** frees buffer 4 (to 0.5 m) and sets the gravity factor. It is built
> (`D:\GRB_Backups\2026-11-30_lane2a\T1prime_modded_repacked\`, `8864A18F…` / `B2D140B1…`) and
> wired as `t1prime-pad` / `t1prime-bg`. Next: a live run on the maintainer's go. Whether T1
> still runs is the maintainer's call. See
> [`../docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md#the-weight-paint-is-maxdistance-stored-as-a-vertex-color).

> **🟢 2026-12-04 04:14–04:23: S1 again, with layer 3's read. Our cloth loads; the hem still
> hangs.** Research-log 2026-12-04 has the run in full.
> - **Resident package:** female LOD0 and LOD1 are our S1 bytes exactly. Each differs from vanilla
>   in the 4 gravity sign bytes (`41`), and from S1 in 0 bytes.
> - **Cloth instances:** both kilt instances (262 and 120 particles) hold gravity `(0, 0, +10)` at
>   `obj+0x180`. Vanilla holds `(0, 0, −10)` there.
> - **The hem:** ratio median **0.955**, hangs normally, as on 2026-12-03.
>
> **Ruled out:** "never read our copy" and "gravity never reaches the instance". **Open, inferred
> only:** whether the solver steps with `obj+0x180`, and if it does, what holds the hem: MaxDistance
> or other constraints, damping or a scale, or skinning. Layer 3 is listing what can be settled
> offline.
>
> **Back on the table:** E1 (does our encoder's mapping drive the mesh?), since loading is proven,
> and S1b (one forge only), since layer 3's read can now show which copy is resident.
> **Harness note:** a fast click-through left layer 1's watch stuck in `boot` (fix with layer 1),
> so this run's probe and close were done by hand.

> **🔶 2026-12-03 16:05: S1a ran. GRB loads with S1 in, and the kilt's hem hangs normally.**
> Research-log 2026-12-03 (ninth) has the run in full.
> - **Run:** the harness, self-paced. Live, SylDesk.
> - **S1 was in:** `check launch` found the S1 hashes, IN SYNC at 2,411 and 117 entries.
> - **The game:** it reached the world without a hang.
> - **The measurement:** the maintainer stood still in third person, and layer 3's probe read the
>   female kilt for 40 s, 400 of 400 samples valid. `ratio_to_rest` median **0.953** (p10 0.948,
>   p90 0.961): vanilla's standing range, verdict **hangs-normally**.
> - **The install:** back to vanilla; `check end` IN SYNC at 2,409 and 115.
>
> That is the staging README's **"Loads, no visible change"** row. Either gravity is not a field
> the runtime uses, or the game never read our copy. S1b and E1 were gated on the hem riding up,
> and C0 on a hang, so all three are off. **Next:** separate the two explanations.
> - **(a) A memory read of S1's bytes** on another S1 launch: the asset's gravity, or any byte S1
>   changed, in the live cloth-instance object or what it points to. Layer 3 is checking
>   feasibility offline.
> - **(b) The README's fallbacks:** MaxDistance, or a wrap collapse with §4393 edited to match
>   ([*Parked leads*](#parked-leads-dont-lose-these), item 3). These change something the
>   simulation or the render must honour, so a visible change would prove our copy was read.
>
> Every re-run needs `--run-root` off `AppData`, and a watch that tolerates the streaming open
> world. S1a's probe was run by hand because `world?` never fired.

> **⏸️ 2026-12-03: put in, repacked and verified, then taken out before any launch.** The
> maintainer repacked S1 in ATK's GUI: IN SYNC at 2,411 and 117 entries, both kilt records
> `[040000]` in each forge. Then they chose to build the test harness first. The exact repacked
> forges are saved in `D:\GRB_Backups\2026-11-30_lane2a\S1_repacked\`, with a copy-only put-in, so
> the next run needs no ATK. The harness runs it as S1a: `tools/harness/s1a.run.json` (self-paced:
> the maintainer stands still on cue) or `s1a-pad.run.json` (the virtual pad drives, GRB in front).
> **S1 has still never been launched.**

> **✅ 2026-11-30: rebuilt with the fixed writer and staged on SylDesk, NOT run.** Everything is in
> `D:\GRB_Backups\2026-11-30_lane2a\`. Its `README.md` has the exact keyboard steps, the hashes and
> what to look for, and `SHA256SUMS.txt` covers every file. In short:
>
> **Every test starts and ends on vanilla forges with unpack folders that
> `forge_inspect.py <forge> --folder <unpack>` (lane 4's check) reports IN SYNC.** Lane 4's test
> repacks `DataPC_patch_01` from the same folder, so the README's "take a test out" block puts the
> PrefetchInfo back explicitly, from `source\prefetch\`, and checks its hash. Between those two
> checks, "IN SYNC" against the *repacked* forge proves the cloths and the PrefetchInfo landed byte
> for byte. The put-in/take-out blocks were dry-run on a mock install: folders back to identical.
>
> 0. **Prepare.**
>    - Back up the live `DataPC_patch_01.forge` (831,782,912 B, SHA-256 `754F960E…8D75`) and
>      `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge` (42,663,936 B, `FDC8EF01…84CC`).
>    - `Extracted\DataPC_patch_01.forge\` is in sync. Its three parked
>      `0_-_Game Bootstrap Settings.data.*.ignored` start-world copies move to
>      `D:\GRB_Backups\2026-10-09_pre-startworld\from-unpack-folder\`, the same step and place as
>      lane 4's (silent if already moved). ATK wouldn't pack them anyway: its forge repack only takes
>      `.data` / `.metafile` / `.prefetchinfo` / `.193` / `.4090` / `.4088` / `.rawmip` /
>      `.deletedfilesmanifest` / `.prefetchingmanifest` (`ForgeFile.Serialize`, decompiled). The
>      move just leaves a folder of real entries, and both lanes' steps read the same.
>    - **Rename the stale `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` and
>      re-extract it.** It is from 2025-10-23 and still holds July's broken `90001`/`90002` cloths,
>      which as `.data` files ATK *would* pack.
> 1. **S1a — both forges.** Put each family's two `1_-_Cloth_*.data` (gravity `(0,0,+10)` in all 8
>    places per cloth) and its `.PrefetchInfo` into its unpack folder. Repack both, hash-check that
>    the entries landed, launch, and wear the Tactical Kilt (male or female; both cloths are
>    overridden). Outcomes as below.
> 2. **S1b — one forge, only if S1a's hem rode up:** restore the Bootstrap patch alone and launch.
>    The hem still riding up means a one-forge override is enough. Back to normal means the game
>    reads the Bootstrap copy. A hang means July's rule stands.
> 3. **E1 — the encoder:** the same placement, with the kilt's LOD0 and LOD1 **re-encoded from their
>    own meshes**. It should look and move exactly like vanilla, which is meaningful only after S1a's
>    hem rode up.
> 4. **C0 — only if S1a hangs:** the vanilla cloths (`C0_vanilla\`) as the same new entries with the
>    same prefetch records. This separates "override path refused" from "edit refused".
>
> **Changed from July's staging, and why:**
> - **The kilt cloths are new entries in both patch forges.** The 2026-10-08 update left them out of
>   both, so each patch forge gets their prefetch records, copied from its own base forge. A world-cell
>   override without its record crashed on 2026-10-10.
> - **Each family gets its own build.** July put one identical file into both folders. The DataPC and
>   Bootstrap_Split base copies differ in two header bytes, and Ubisoft's Bodark override keeps each
>   family's own.
> - **Gravity is reversed in all four copies per body.** July's tool edited the first §4398 of two
>   and neither §4357.
>
> The callouts below are kept for provenance; their blockers are resolved.

> ~~**You are on the desktop now — which is where this is staged.**~~ *(Superseded 2026-11-30: the
> July staging is void — `0` header — and SylDesk's Bootstrap unpack folder still holds it. Follow
> the ✅ steps above. This callout and the **Do:** line below are kept for provenance only; don't
> follow them.)* A **complete** Bodark-pattern
> override sits in `Extracted\DataPC_patch_01.forge\` **and**
> `Extracted\DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge\` (the gentle gravity-reversed kilt
> cloths `90001`/`90002`), with base `DataPC.forge` restored pristine. Earlier attempts patched
> only **one** of the two forges holding the cloth, which is the suspected reason they hung.

~~**Do:** repack **both** patch forges → launch → watch the kilt.~~ *(superseded, see above)*

> 🛑 **2026-10-09: DON'T run the staged files as they are.** They were written by `clothwrap.py`
> before its container header was fixed, so they carry the `0` that froze GRB on 2026-10-09. July's
> one-forge hang is now better explained by that bug than by the override being incomplete. The
> SylDesk copies sit in `Extracted\DataPC_patch_01.forge.stale-2026-07-03\`, and the live forges
> were reset by the 2026-10-08 update, so re-extract both patch forges fresh. Rebuild the two kilt
> cloths with the fixed `clothwrap.py`. Then STEP 1 is a clean test for the first time. Also
> retest a **one-forge** override: if it loads, the "complete override" requirement was never real.
>
> ~~🛑 **2026-11-29: `clothwrap.py` can't write a `.data` at the moment.** Its writer aborts on every
> input with `resource length changed (133337 != 133336)`. It compares the resource including its
> 1-byte FileHeader with the container's payload length. Fix that before rebuilding the kilt cloths.~~
> **Fixed 2026-11-30**, and the kilt cloths are rebuilt and staged (the ✅ callout above).

> ℹ️ **2026-09-20:** the eleven ghillie cloths modified on 2026-07-01 are *still live* in base
> `DataPC.forge` on SylG5 (`Backups\DataPC.forge.pre-clothtest-20260701` holds the originals), and
> the game has booted and run with them for eleven weeks. A lone modified cloth in `DataPC.forge`
> does not hang the game; whether that copy is ever read is the shadow question, unchanged.

- **Loads + hem lifts** → a modified cloth CAN take effect → **route (A) is alive**; go do it.
- **Loads + no change** → mechanism works, gravity genuinely inert → try MaxDistance next
  (stable), else lean to (B).
- **Hangs** → run C0 (the vanilla containers under the same drop-in names). C0 also hangs → the
  override path is refused, not the edit. C0 loads → the edit itself is refused → cloth-resource
  edits can't ship → **(A) is likely dead → pivot to (B).**

> ⚠️ Killing a hung GRB needs `taskkill /F /T`. Recover from the copies made at the start of the
> test (the staging README's restore block; `754F960E…8D75` / `FDC8EF01…84CC`). **Never** restore the
> July `.pre-coattest-backup` or `D:\GRB_KnownGood_ForgeBackup_2026-07-02\` (pre-update, modded), or
> ATK's `Backups\` (2025-10-20). Before repacking, check each folder with
> `forge_inspect.py <forge> --folder <dir>`.

### STEP 2 — the real work, via (A) and/or (B)

**(A) Cloth→mesh REBIND** (the render↔sim remap). The hard, long-standing problem — see
[`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md). The cloth is welded to the
coat's vertices; a poncho needs its binding recomputed. ~~Blocked on cracking the wrap/binding
encoding **and** on STEP 1.~~ **The encoding is cracked (2026-09-18)** — see the 2026-09-18 callout in
[*Provenance*](#provenance) and `tools/clothmap.py`. STEP 1 is now the only blocker between a written mapping and the game. The
encoder exists and is validated against vanilla (`clothbind.py`, 2026-11-29); E1 is its first
in-game test.

> ⛔ **2026-09-08 — one hoped-for shortcut is closed.** ATK cannot be talked into reading GRB
> cloth by appending GRB to `SoftBody.SupportedGames`. The formats are unrelated and the gate is
> load-bearing; opening it yields garbage, and merely exposes a chain of nested gates on
> `SoftBodyState`, `SoftBodyLOD`, `SoftBodyConstraint` and `SoftBodyVertexMapping`.
> **What that leaves standing is worth more than what it cost:** `SoftBody` also carries
> `ComputeBarycentric`, `ClosestPointOnTriangle`, `GetSimulationBones`, `ToMesh` and a
> `SoftBodyVertexMapping` type — a complete cloth→mesh rebind implementation, for AC-family
> formats. Something to **port**, not a switch to flip. It sharpens rather than replaces the
> 2026-07-01 finding that "ATK already has the algorithm". *(Corrected 2026-11-29: these are
> generic helpers, and `ToMesh*` only previews the cage. ATK's generator is `Cloth.FromMeshSet` →
> `GenerateVisualMapping`, whose unsigned area ratios can't express GRB's negative weights and
> heights; `clothbind.py` keeps the idea and solves it exactly.)*

**(B) The `.skeleton` bone-physics path.** ~~⭐ START HERE.~~ *(2026-08-14 framing, struck
2026-12-01: STEP 1 runs first, and the order across lanes is the
[keyboard order](#keyboard-order-across-lanes-set-2026-12-01) at the top.)* **As of 2026-08-14 this
has a name, a format, and a vanilla exemplar.** Sami's key lead: GRB's `.skeleton` secondary-motion **transfers
to new meshes via weight-paint**, and **ATK can read GRB skeletons** (unlike cloth). That system is
called **Reflex3**, and it is now characterized —
see [`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md).

What changed:

- **Every** GRB skeleton carries an inline `Reflex3SkeletonConstraints` (hash `2386539642`);
  **512 of 2,469** hold real per-bone constraint data. That was the 2026-08-14 sweep, before the
  2026-10-08 update; SylDesk after the update reads **386 of 2,183**
  ([`reference/skeleton-reflex3-physics.md`](../reference/skeleton-reflex3-physics.md)).
- The GRB blob header is `magic 0x12341234` + `version 3012000`, identical across all 512 — and it
  does **not** match ATK's Mirage constants, which is exactly why ATK stores it as an opaque
  Base64 blob instead of parsing it.
- `Reflex3Physics` (constraint type `10`) is fully typed in ATK source: constrained bone, swing
  axis, slide limits, **`Gravity`**, gravity node, **`WindFactor`**, collision toggle. Decoding the
  GRB blob is a **port of readers ATK already has**, not a reverse from nothing.
- **`Tsec_Trench_AddonSkeleton` carries 43,494 B of it** — ~~a vanilla flowing trench coat driven
  entirely by bones~~ an **addon** skeleton assigned beside the trench coat's **cloth**; the coat
  mesh is not weighted to any bone its Reflex3 records drive *(corrected 2026-09-16)*. Also
  `TP_HunterScarf_A_Skeleton` (9,991 B), hair rigs, backpack straps — which *are* skinned to their
  driven bones — and `Player_Kilt_Addon` (394 B, beside the kilt's cloth, likewise unweighted).

**The layer above is solved too** — *rewritten 2026-09-16; the 2026-08-14 version attributed the
references to whole containers and read the record from the wrong end.* A rig is assigned by a
**`BuildTable` row component**, verified from ATK's `BuildRow.Read` / `DynamicProperty` and from
ATK's own XML export:

```
i32 Index | u32 DataType (0x24AECB7C = Skeleton) | u32 Type (0x120000 = Handle) | u32 Unk00 | u8 (ignored) | u64 ClassID
```

`Index` is the `BuildColumn` the component fills; the table declares that column as an empty
`Skeleton` `Reference`. All 3,966 such Handles across `PLAYER_Template` and both
`TEAMMATE_Template` copies resolve to real skeletons. So **a rig assignment is a plain 64-bit ID**,
and `BuildTable` round-trips through ATK as XML:

```xml
<DynamicProperty Index="10">
  <Value Name="DataType" Type="UInt32" HashName="Skeleton">615435132</Value>
  <Value Name="Type" Type="UInt32">1179648</Value>
  <Value Name="Unk00" Type="UInt32">0</Value>
  <Handle>
    <Value Name="Value" Type="UInt64" Path="DataPC\Player_Kilt_Addon\Player_Kilt_Addon.Skeleton">1889064665537</Value>
  </Handle>
</DynamicProperty>
```

**Who assigns which rig:** the kilt's from **`TP_PANT_Kilt`** (Index 10, beside its mesh at 11); the
scarf's from eight mask/head tables; Blake's flowing trench coat's from
**`Tsec_IanBlake_Trench_Mcloth_MISSION`** and Kropotkine's from `MIS_Y2E4_Wassili_Kropotkine_Trench`
(both Index 4). `PLAYER_SkelAddons` carries only the five player-wide rigs. The trench rig is still
never assigned by a player template — but it is assigned by a *coat's* table, which is exactly the
shape a player garment would copy.

**Do next, in order:**

1. ~~**Get an ATK XML export of `PLAYER_Template`.**~~ **DONE 2026-09-09** —
   `python atk_bridge.py <PLAYER_Template.data> --xml out.xml`, 651 KB / 11,234 lines, headless.
   ⚠️ **It answered "which `EntityBuilder` field?" with "none".** The rigs are reached through a
   `BuildTable` named **`PLAYER_SkelAddons`** (`1898138514560`), referenced from
   `BuildRows → BuildRow → Components → DynamicProperty(Index 42, DataType=BuildTable)` and again
   from `SubTables`. **`PLAYER_Template` and `TEAMMATE_Template` share it.** It also **corrected**
   the 2026-08-14 claim that an EntityBuilder assigns skeletons: the EntityBuilder resource
   contains **zero** skeleton records — all 11 are elsewhere in the container.
1b. ~~**Find `PLAYER_SkelAddons.BuildTable`.**~~ **DONE 2026-09-09.** ATK's file list entry was
   the way in: `GameFileListEntry` is `{ForgeIndex, DataIndex, Name, Extension}` and its path is
   literally **forge / container / resource** — not an authoring path, which is how it was
   misread. `PLAYER_SkelAddons` is a `BuildTable` **inside the `TEAMMATE_Template.data`
   container** in `DataPC`. Verified in bytes: the record
   `int32 len(17) | "PLAYER_SkelAddons" | 0x00 | u64 1898138514560` sits at **offset 94,195** of
   the patch copy. *(The list holds 1,053,342 resources across 413,452 containers — a resource
   that is not its own container is the normal case, not an oddity.)*
1c. ~~**⭐ NEW step 1 — fix `data_inspect.py`'s container segmentation.**~~ **DONE 2026-09-16.**
   The walker never skipped the FileHeader byte between a resource's name and its payload, and
   stopped at unnamed resources. Fixed from ATK's source in `data_inspect.walk()`, which every tool
   now shares: `TEAMMATE_Template` walks to its last byte as 2,451 resources (3,963 live), confirmed
   against the container's own metadata index. `PLAYER_SkelAddons` reads and exports to XML:
   `python atk_bridge.py <TEAMMATE_Template.data> --xml out.xml --resource PLAYER_SkelAddons`.
2. **⭐ NOW step 1 — the goal-shaped experiment, retargeted to a garment's own build table.** Not
   the player template: a garment's rig comes from the garment's table (see above).
   - **Diff the two working precedents first.** `GRBMods\bisonbelt_mainfiles` moves
     `Player_Holster_NoSling_Addon` out of `PLAYER_SkelAddons` and into `TP_LEGHOLSTER_Platform`
     (Index 3); `GRBMods\Tactical Human Set` assigns it from `TP_TacticalHuman_Belt-Skeleton`. Both
     byte-match the live container, and both are rigid rigs, so they prove the assignment path
     but not bone physics. **Diffed 2026-09-20 (second): they prove more.** Each ships an *edited*
     skeleton — `Player_Holster_NoSling_Addon` with the holster bone re-parented from `RightUpLeg`
     to `Hips` — under a new ID, and *Sling Positions* overrides **124 vanilla backpack rigs by ID**
     with two bones moved and their 19–62 KB Reflex3 blobs intact. Modified skeletons carrying
     physics blobs load. The one untested step is a blob the game did not compile —
     [`reference/install-edit-classes.md`](../reference/install-edit-classes.md).
   - **⭐ The first write test, ready to run (2026-09-20, third).** One swing limit in one rig
     SylG5's install already overrides, nothing else:
     ```
     python tools\reflex3_write.py "<install>\Extracted\GRBMods\Sling Positions - 1 - Front Sling - 2 - Side Sling-803-1-1-1718027730\Alternate Holsters - 1FrontSling 2SideSling\Resources\45229_-_BP_wStraps_Hill_MEDIUMVEST.data" --set-swing 9650dc43 1 -30 30 --set-swing 9650dc43 2 -10 30 --out 1_-_BP_wStraps_Hill_MEDIUMVEST.data
     ```
     The pack body of the Hill backpack (mass 5, normally ±2°) gets ±30°. **On SylDesk, do step 0
     of the poncho-rig tests below first** (move the stale unpack folder aside, re-extract, back up,
     and check `forge_inspect.py <forge> --folder <dir>` reports IN SYNC), and take the file out with
     the same block afterwards. Drop the file as
     `1_-_…` into `Extracted\DataPC_Resources_patch_01.forge\`, **back up the live Resources
     patch forge** (SylG5: 36.9 GB, modded; SylDesk: 176,390,144 B vanilla), repack in ATK, launch, wear the Hill
     backpack with straps and sprint. **If the pack sways: a blob the game did not compile loads,
     and the poncho rig is a generate away.** If it hangs or the pack is rigid, the runtime
     rejects or ignores non-compiled blobs and route B needs ATK's Mirage-style source records
     instead. Either answer moves the wall.

     ⚠️ **On SylDesk (2026-11-29) use the vanilla-built file instead.** The 2026-10-08 update
     reset the live patch forges there. The Resources patch (168.2 MB, 1,437 entries) carries **no
     skeletons**, so *Sling Positions* is not live. The command above would bring that mod's two
     moved bones in with the edit: two changes, not one. Use
     `D:\GRB_Backups\2026-11-29_poncho-rig\H_hill\1_-_BP_wStraps_Hill_MEDIUMVEST.data` (20,474 B,
     SHA-256 `bed13081…751f8c`). It is the same edit, made from the vanilla `DataPC.forge` copy
     (`1950483585608`): 1 of 22 records changed, and ATK reads and re-writes it byte for byte. On
     SylG5, where *Sling Positions* is live, the command above is still the right one-change test.
   - **⭐ The poncho rig's first in-game tests — staged 2026-11-29, not run.** The rig is
     [`examples/poncho-rig/`](../examples/poncho-rig/README.md): six four-link strands generated
     into `Addon_body_samFisher` (ClassID `1934180672076`) beside its own 22 records. Run these in
     order, one repack each, **after the Hill test**:

     **0. Prepare once (SylDesk).**
     - The unpack folder `Extracted\DataPC_Resources_patch_01.forge\` (2,972 files) dates from
       before the 2026-10-08 update and carries old mod content. **Move it aside, don't delete it,
       and re-extract the live forge with ATK.**
     - **Back up the live `DataPC_Resources_patch_01.forge` yourself**: 176,390,144 B, 2026-10-08,
       SHA-256 `8c295afd5db73d11902050362f9c49cd12dc2060604d1ec3bf3a418c224813bf` on 2026-11-29.
       Copy it to `D:\GRB_Backups\2026-11-29_poncho-rig\live_backup\` and check the hash. Do **not**
       count on `Backups\DataPC_Resources_patch_01.forge`: it is the 2025-10-20 copy, from before the
       update, because ATK's backups never refresh.
     - The rig lives in base `DataPC.forge` and `DataPC_TGT_WorldMap_Bootstrap_Split.forge`, as
       identical copies, and in no patch forge. Overriding it from the Resources patch alone is the
       *Sling Positions* precedent: the Hill rig is shadowed the same way.

     **Put in, take out: every 2B test (Hill, R1, R2) starts and ends here.** Lane 4's shape, on the
     Resources patch. GRB and ATK closed, from the repo root:

     ```powershell
     $G  = "H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"
     $F  = "$G\DataPC_Resources_patch_01.forge"
     $XR = "$G\Extracted\DataPC_Resources_patch_01.forge"         # ATK's forge-level unpack folder
     $ST = "D:\GRB_Backups\2026-11-29_poncho-rig"                  # staged files and SHA256SUMS.txt
     # first time only: move the pre-update folder aside (don't delete it), then unpack the live forge fresh in ATK
     Rename-Item $XR "DataPC_Resources_patch_01.forge.stale-pre-2026-10-08"
     # clean start?
     python tools\forge_inspect.py $F --folder $XR                 # IN SYNC
     (Get-FileHash $F).Hash                                        # 8C295AFD5DB73D11902050362F9C49CD12DC2060604D1EC3BF3A418C224813BF
     # back up the live forge YOURSELF (first time; afterwards check the copy still hashes the same)
     New-Item -ItemType Directory -Force "$ST\live_backup" | Out-Null
     Copy-Item $F "$ST\live_backup\"
     (Get-FileHash "$ST\live_backup\DataPC_Resources_patch_01.forge").Hash   # the same 8C295AFD...
     ```

     - **Put in, one test at a time.** Check the staged file against `$ST\SHA256SUMS.txt`, then copy
       it in: Hill is `Copy-Item "$ST\H_hill\1_-_BP_wStraps_Hill_MEDIUMVEST.data" $XR`; R1 is
       `Copy-Item "$ST\R1_rig\1_-_Addon_body_samFisher.data" $XR`; R2 is R1's file plus the
       `1_-_Tpri_Top_SamFisher_LOD0.data` made in ATK's GUI (keep a copy in `$ST\R2_mesh\`). Repack
       the forge in ATK. Then `forge_inspect.py $F --folder $XR` → **IN SYNC** (the repacked forge is
       exactly the folder, so the file landed), and the forge no longer hashes to `8C295AFD…`. Launch.
     - **Take out, after every test, GRB closed:**

       ```powershell
       Copy-Item "$ST\live_backup\DataPC_Resources_patch_01.forge" $G
       Remove-Item "$XR\1_-_BP_wStraps_Hill_MEDIUMVEST.data", "$XR\1_-_Addon_body_samFisher.data", "$XR\1_-_Tpri_Top_SamFisher_LOD0.data" -ErrorAction SilentlyContinue
       python tools\forge_inspect.py $F --folder $XR               # IN SYNC: clean end
       (Get-FileHash $F).Hash                                      # 8C295AFD... again
       ```

       Undo by copying back, not through ATK: an ATK repack writes its own layout, so the forge would
       not hash back to `8C295AFD…`, and the next clean start would stop on it. A hang is taken out the
       same way, after `taskkill /F /T`.

     **R1 — the rig alone.** Drop `D:\GRB_Backups\2026-11-29_poncho-rig\R1_rig\1_-_Addon_body_samFisher.data`
     (6,595 B, SHA-256 `8144d384…697220c`) into the fresh `Extracted\DataPC_Resources_patch_01.forge\`.
     Repack, launch, and wear a top that uses the rig: `TP_Top_SamFisherIcon` (Sam Fisher's top;
     also `…_ForHeavyVest`), or `TP_Top_4thEchelon`, `TP_Top_4thEchelon_NoBackBone` or
     `TP_Top_Echelon`. ATK sorts the folder by the number before `_-_` and keeps the first file
     per ClassID. This ClassID has no other copy in that forge, so `1_-_` only follows the house
     rule, and it is packed beside the folder's own `1_-_…`.
     - **Pass:** the game reaches the world, and the top looks and moves exactly as it does in
       vanilla. Sprint, crouch and aim. That shows a skeleton with 30 bones we wrote and 24 records
       we generated loads, and samFisher's own records still run beside them. It does **not** show
       the new records running: nothing is painted on them yet.
     - **Hang at the splash or the load:** `taskkill /F /T`, restore the backup. That means a
       generated blob, or a 62-bone rig that keeps its 32-bone donor's `SkeletonKey` /
       `SkeletonHierarchyKey`, is refused. The holster mods only re-parented bones under unchanged
       keys and never added any, so the second is the one new risk here that the Hill test does
       not cover.

     **R2 — rig plus placeholder.** First make the mesh file at the keyboard (ATK GUI, by policy).
     Open `D:\GRB_Backups\2026-11-29_poncho-rig\R2_mesh\donor_1881031560047_-_Tpri_Top_SamFisher_LOD0.data`,
     import `placeholder_poncho.glb` into its Mesh, and save it as `1_-_Tpri_Top_SamFisher_LOD0.data`.
     Headless, `atk_bridge.py <that donor> --import placeholder_poncho.glb` already says
     `MATCHES DONOR True`, stride 48, all 31 bone names resolved to the skeleton's hashes. Put it
     beside the R1 file, repack, launch, and wear **`TP_Top_SamFisherIcon`** (only it and
     `…_ForHeavyVest` use this mesh). Look close up: LOD1–4 are still the vanilla top.
     - **Pass — the goal-shaped result:** six flat panels from the shoulders to the hips swing
       outward when you sprint, stop or turn, and settle back under gravity. **That is a new mesh
       moving like a garment, on a rig we wrote.**
     - **Panels rigid**, riding the torso and never lagging: the generated records are not run.
       Read it against the Hill result.
     - **Panels collapse, stretch to the ground or vanish:** the mesh's bones were not found. Our
       skeleton is not the one loaded (the shadow copies), or GRB minds the bone table shrinking
       from 87 to 31.
     - **Panels kick inward or jitter:** the frame reading is wrong (swing 2 about local Z, + =
       out of the body; inferred from the hair). Swap the axes or the sign in `make_spec.py` and
       regenerate.
     - The torso under the placeholder may show a hole. The placeholder is a test object, not a
       garment.

     **✅ The two checks on the placeholder: `--spec` is the one that holds (settled 2026-12-03).**
     `rebind_check --spec` passes it 24 of 24 (2026-11-29). With `--donor <the vanilla samFisher
     top>` it gives **FAIL** on 7 bones that the placeholder's skin does not contain at all. Those
     seven are samFisher's own **type-24 back units** (the [2026-12-03 entry](research-log.md#lane2b-preflight-2026-12-03)
     has every hash). *Verified:*
     - Each one is the zero-offset child of a type-19 driver that blends the spine. Three drivers sit
       under `Spine`, three under `Spine1` and one under `Spine2`. Each type-24 record targets a type-7
       `LookAt` sibling under the same driver.
     - On the vanilla top the seven hold 26 % of LOD0's skin weight, all of it on the back. Five of
       them cover 4 cm bands of a strip down the spine (x ±0.03 m); the top two cover broad
       upper-back zones.
     - None is in the placeholder's 31-bone table.

     They deform the top's own back, so a new chain inherits nothing from them. **Hold a new chain to
     its spec**, and read `--donor` as "what the replaced garment did here". **Don't paint the
     placeholder onto them:** its motion would then have two sources, and R2 would no longer show
     whether the generated type-21 records run. In R1 and R2 their records still run, but at LOD0
     they move nothing; LOD1–4 are still the vanilla top. *Verified:* vanilla does the same with this
     rig. 11 of the 14 LOD0 meshes in its rows leave every driven bone at 0, `TP_Top_Echelon_LOD0`
     among them. On the 4th Echelon tops, what the units move is a separate `…_Backbone` mesh.
     *Inferred:* the game treats our top the same.

     **⚠️ Prefetch (2026-12-03): R2's mesh has no record in the patch, and Ubisoft would give it one.**
     - `Tpri_Top_SamFisher_LOD0` (`1881031560047`) is in base `DataPC_Resources.forge` only, so in
       the Resources patch it is a **new** entry. Its base 145 record lists **11 textures**.
     - Ubisoft gives every one of the 1,303 mesh overrides in the vanilla Resources patch its own
       record. ATK repacks the stale 145, so R2 as staged has none, which is lane 2A's cloth shape.
     - **Proposal, not staged:** copy the record in with `prefetch_write.py`, and add the
       PrefetchInfo to R2's put-in and take-out. Whether it goes in before R2 is the hub's call.
     - Hill and R1 are skeletons. Ubisoft's record for every skeleton is empty, so no step is
       needed for them *(inferred)*.
     - Numbers and the proposal: [2026-12-03 entry](research-log.md#lane2b-preflight-2026-12-03).

     **How the Hill result changes this path.** *Sways:* a blob the game did not compile is read,
     so run R1, then R2. If R1 then hangs, the added bones or the kept keys are what was refused.
     *Hangs:* the runtime refuses a blob it did not compile. R1 and R2 would hang too, so **skip
     them**. Find what the runtime checks first: a hash over the blob, the keys, or ATK's
     Mirage-style source records. *Loads but the pack is rigid:* the values are ignored or cached
     somewhere else. R1 is still a useful load test, but expect R2's panels to be rigid. Check that
     the Hill entry really reached the forge before you blame the runtime.

     **A cheaper fallback confirmation: SCUBA CoD** ([research log, 2026-10-07](research-log.md#entry--2026-10-07--a-grbmod-package-read-end-to-end-new-items-by-merge-ops-an-edited-reflex3-blob-and-the-prefetch-table-decoded)).
     It is a published `grbmod` (Nexus 2164) whose vest rig, `BP_Scuba_TubeRig_P3`, is vanilla
     `BP_TacTailor_HydrAdvPack_MEDIUMVEST` with two Reflex3 values changed: `p3` 0 → 0.5 on two
     physics records. That is a blob the game did not compile, made by someone else, so it answers the
     Hill question without our writer. The entry's recipe: install it on a backed-up install, look at
     the vest's hose, then set the two values back to 0 and compare. ⚠️ It is cheaper to make, not to
     run. GRB Mod Manager 1.15.7 installs it by repacking `DataPC_patch_01`,
     `DataPC_Resources_patch_01` and the Bootstrap patch itself, so it touches lanes 2A's, 2B's and
     4's forges at once: run it outside their tests, from your own backups, and take all three out
     with their IN SYNC checks. It was read on SylG5 before the 2026-10-08 update, and what `p3` does
     is not known, so a visible difference is not guaranteed. *Community evidence only; nothing here
     has run it.*
   - **Then add one row component to a wearable garment's table**, pointing a `Skeleton` Handle at a
     physics-carrying rig and copying `TP_PANT_Kilt` (Index 10) or
     `Tsec_IanBlake_Trench_Mcloth_MISSION` (Index 4). Vanilla tables declare a same-typed column
     for every row Index, but both holster mods put a `Skeleton` Handle in a column declared
     `BuildTable` — so a matching column is *probably* not required, unverified either way. Edit
     through the XML round trip: ~~ATK's binary `BuildRow.Write` would write every Index as 0 *(read
     in source, untested)*.~~ **✅ TESTED 2026-09-17 — the XML route is byte-exact.** 2,443 of 2,444
     BuildTables in `TEAMMATE_Template` export and recompile byte-identical through
     `XmlUtils.CompileXml(Stream)`, Index values intact; a repoint changes only the handle's bytes,
     and adding a `Skeleton` Handle costs exactly **+25 B** (count bump + one 25-byte component) and
     reads back through ATK. The one exception is a row component that embeds an object
     (`Type 0x150000`) — not a shape any rig/mesh/cloth assignment uses. See the 2026-09-17 entry.
   - ⭐ **Pick the rig for what it moves, not its size** *(2026-09-16, evening; **the shortlist now
     exists**, 2026-09-17)*. Run [`tools/rig_census.py`](../tools/rig_census.py): of **148**
     physics-carrying rigs assigned by `TEAMMATE_Template`/`PLAYER_Template`, **117 drive a mesh**.
     Best candidates for a garment:

     | rig | driven bones | proven on | weights on driven |
     | --- | ---: | --- | ---: |
     | `Vest_Generic_Addon` | 9 | 197 meshes across **174 rows** | up to 41,944 |
     | `Addon_body_samFisher` | 22 heads; **7** weighted, all type 24 (2026-11-29) | `Tpri_Top_SamFisher_LOD0` (a torso garment) | 5,105, **0 on parents** |
     | `addon_collar_samFisher` | 11 | same top | 8,786 |
     | `Addon_Collar_PunkJacket` | 5 | `TP_Top_Metal_PunkJacketB_D0_LOD0` | 5,376 |

     ⚠️ And the census found the trench trap is **not a one-off**: `Addon_Collar_PunkJacket` moves
     one jacket variant and has **0** weight on its driven bones in another, as does
     `Addon_Collar_ArmyJacket` and `BodarkPlates_Addon`. A rig assignment in a build table does not
     mean the mesh is painted for it. Check with `rebind_check.py` before any launch.
   - ⚠️ **Number the edited file below the vanilla copy** (`1_-_…`). Both of ATK's repack paths keep
     the lowest-numbered file per ClassID and silently drop the rest.
   - ⚠️ **Back up the live `DataPC_patch_01.forge` yourself first.** SylG5: 1.63 GB, modded;
     `Backups\` holds the 2023 original, so restoring it wipes every mod. SylDesk: 831,782,912 B,
     vanilla; `Backups\` is the 2025-10-20 pre-update copy, so restoring it rolls the update back.
   - First end-to-end test of route 2B, and the first edit of ours that would be confirmed in game.
3. ~~**Finish the constraint-blob decode.**~~ **DONE 2026-08-14.** The blob is readable —
   [`tools/reflex3.py`](../tools/reflex3.py) prints the driven bone, its parent, swing limits in
   degrees, mass, spring, damping and gravity. **2026-09-20:** every one of the 204 distinct blobs
   now reads to its last byte with a self-delimiting parse (the August "204 of 205" test was
   vacuous — the scan always consumed everything).
   ~~confirm the 8-byte header is a bone-name hash~~ **also DONE** — it is
   `u32 BoneID | u32 ParentBoneID`, both **CRC32 of the exact-case bone name**, resolving against
   each skeleton's real bone list at **≈99.7 %** vs a 0.000 % null control. ~~What's left inside the
   blob: the tails of type 9 and type 6, and the meanings of `param[0..3]` / `param[5..8]`.~~
   **DONE 2026-09-20.** The physics record is five gated limit slots (slide X/Y/Z in metres, two
   swing axes in radians) plus nine parameters — mass\*, spring\*, slide damping\*, `p3`, gravity
   9.8, gravity factor\*, wind factor\*, 0, 0 (\* inferred) — and its five matrices are identified,
   the third derivable from the body rig. The hinge grammar is read; types 8 and 11 were found
   hiding in the old "tails"; bones can be named by string. Still open: `p3` and the pose-driven
   type-9 body. Vanilla chain recipes: [`reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md).
   - ~~**Cheap win available:** extract ATK's `hashes.hl` name table.~~ **DONE 2026-08-14** —
     [`tools/atk_hashes.py`](../tools/atk_hashes.py) pulls 276,087 names out of a local ATK install
     (Fast-LZMA2 text, one name per line), and `reflex3.py --names` uses it. ⚠️ It only covers ATK's
     Assassin's Creed lineage, so it resolves **4 %** of GRB's bone hashes — but those are the
     **attachment points**: the trench coat and the scarf hang off `Spine2`, the watch off
     `LeftForeArm`. GRB's own dangle-bone names are still bare numbers.
     - ~~**Open:** find a GRB-specific bone-name source.~~ **PARTLY DONE 2026-08-14** — GRB.exe's
       own string table + the 370,259 forge entry names yielded
       [`reference/grb-bone-names.tsv`](../reference/grb-bone-names.tsv): **126 names, 43 of them
       physics bones**, each tagged with its evidence. More useful than the names is the **grammar**:
       `RFX_` = the Reflex physics bones, `T_` = targets/attachment points, `L_` = no-roll helpers,
       `Prop_` = prop attach points, unprefixed = standard biped.
     - ⚠️ **If you extend this, run a null experiment first.** Brute-forcing candidates against
       2,491 target hashes scores ~20 chance hits per 18.7 M tries; 93 of this session's raw hits
       were discarded as collisions. Only ship names backed by a literal string, a numbered family
       of ≥3, or a contextual match to the skeleton that uses them.
     - **Still open — the long tail:** 2,365 hashes remain bare numbers, including most per-garment
       dangle bones. An ATK GLB export is probably a dead end (ATK names GLB nodes from the same
       dictionary). A modder's original Blender/FBX rig, or an animation resource storing track
       names as strings, are the better bets.
4. Then: a new mesh weight-painted to a physics-carrying rig. That step **is** the project goal,
   reached without touching `.cloth` at all. **The rig itself now has a recipe** (2026-09-20,
   inferred, untested): six four-link strands under `Spine2` with the hair strand's limits and
   mass taper, a generated blob carried into the skeleton through ATK's XML round trip (the blob
   is Base64 there) — [`reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md).
   **Both halves have tools now (2026-09-21):** `skeleton_bones.py --spec rig.json` adds the bones,
   `reflex3_write.py --generate rig.json --body <body rig>` adds the physics; the kilt with a five-bone
   test chain passes ATK's reader and ATK's writer re-serialises both files byte for byte. ~~A poncho
   rig is a spec away; only the launch is missing.~~ **2026-11-29: the spec exists and the rig is
   generated** — [`examples/poncho-rig/`](../examples/poncho-rig/README.md), ATK-checked, with a
   placeholder mesh that passes `rebind_check --spec`. Only the launches are missing: Hill, then R1
   and R2 in step 2.

**The pipeline, as of 2026-09-09:**

```
   ATK export  ──►  Blender transfer  ──►  rebind_check  ──►  ATK import  ──►  repack
   AUTOMATED        AUTOMATED             AUTOMATED          CHECKED          manual
   (09-01)          (08-31)               (09-01)            (09-09)          by policy

   rig bones:    skeleton_bones.py (add bones from a spec)  ──►  ATK reads it; ATK's writer re-emits it byte-exact
                 (09-21)

   rig physics:  reflex3.py (read)  ──►  reflex3_write.py (edit / generate / splice)  ──►  repack
                 EXACT, all 204          BYTE-EXACT round trip, verified splice          manual
                 (09-20)                 (09-20)                                         by policy
```

Everything up to the write runs headlessly on real garment data, and the import end now **tells you
when it would produce a wrong file** — `atk_bridge.py <donor.data> --import new.glb`, exit 2 on a
mismatch. Write-back *fidelity* was the 2026-09-08 blocker and is closed: the format and stride the
file would receive match the donor exactly, for four garments.

⚠️ **"Would match" is arithmetic, not evidence.** The mesh write-back is still unmade (R2 makes it
in ATK's GUI), and nothing of ours has been loaded. The final write into a `.data`/forge stays
manual **by policy, not capability**.

> ~~**Reading is done; writing is not.**~~ *(Superseded:)* the skeleton side writes now —
> `reflex3_write.py` and `skeleton_bones.py`, ATK-checked byte for byte (2026-09-20/21, 2026-11-29).
> Edited skeletons with physics blobs already load (SylG5 mods, 2026-09-20 second), and a container
> our tools rebuilt loaded on 2026-10-09/10. What is untested is a blob the game didn't compile (the
> Hill test).

⚠️ Skeletons are **forge-shadowed** like cloths (`Player_Kilt_Addon` sits in both
`DataPC.forge` and `DataPC_TGT_WorldMap_Bootstrap_Split.forge`), but *Sling Positions* overrides
them from the Resources patch alone, and that loads (SylG5).

---

## Lane 3 — the community record (crowdfunds)

**What it is.** [`reference/crowdfund-history.md`](../reference/crowdfund-history.md) — the funding
and distribution system behind a large slice of the mod corpus, with a Discord message id behind
every claim. It is in this repo because it answers a provenance question the corpus keeps raising:
*where did `CFLIONNESS_*` come from, and why can't I find it on Nexus?* The companion live panel is
a **separate repo**, `dataterminals/t1-crowdfunds` →
<https://dataterminals.github.io/t1-crowdfunds/>, which renders `data/crowdfunds.json`.

**⭐ The access refusal was worked around on 2026-08-30, and how is the reusable part.** A
moderator was asked for **the numbers** instead of **the channels** — and supplied vote tallies and
supporter counts for **40 crowdfunds**, the contents of exactly the channels the declined role
would have opened. It validated **11/11** against the votes readable here. Turnout went 11 → 40,
membership went from unmeasurable to 41 crowdfunds, #3 got its name, and a crowdfund nobody knew
existed (#58) turned up. **If a request for access is refused, the fact behind it may not be.**

**The two ask-lists live in [`crowdfund-asks.md`](crowdfund-asks.md)** — what a moderator can
*look at* and report back (the archive channels, the role list, the two unnamed projects), and which
modder to ask about which of their own crowdfunds. Neither list asks anyone to grant access or share
a file, which is why they survive the refusal in lead 4. Read it before opening any conversation
about this in the server.

**Panel and repo are in sync as of 2026-11-29, and the panel commit is pushed** (`22f887b` is on the
panel repo's `main` and `origin/main`, seen 2026-11-30). That pass found half the board turned over in seven weeks. It added four crowdfunds: #62
Crewmen (Modder A), #63 Hold My Bear (Modder P), #64 Quartermaster (Modder B) and #65 Diehard
(Modder O). It also recorded four removals. Dealer's Choice, Flash Point and JSOC went to supporters
by their creators' own threads, and Spiritus Invictus voted with no release yet. And it folded the
catalogue's "Modder F" into Modder A: one account had been given two letters. The panel commit is
`22f887b`, first made on branch `refresh-2026-11-29` in `H:\Github Repositories\t1-crowdfunds` and
since merged and pushed by the maintainer (pushing the public panel is their call). The 10-13 pass before it fixed a NUL byte in `index.html` that had put
`�b0` after every dashed pill in place of `°`. **Running `refresh.py` on SylDesk** needs `--port 38788` and `BRIDGE_TOKEN` set from the
sidecar's own `%APPDATA%\vesktop-claude-bridge\token`. The script's Python sees a different
`%APPDATA%`, so it reads a stale config pointing at port 8788 and a token the sidecar rejects (401). That is the case
the script's `token()` comment warns about.

**Before that, they were in sync as of 2026-09-22.** They had diverged: a 2026-09-10 session put #59 Spiritus
Invictus, #60 JSOC and Rangers Lead The Way's destination on the panel without touching this repo, and
the 09-22 pass — triggered by #61 The Great Pasta Heist going up — folded all of it back in. Both now
carry #59–#61, destinations for Rangers Lead The Way and GWOT Classics (both → supporters, from their
creators' own release threads), and a board read from 2026-09-23T03:31Z. Names go on the panel under
real handles; this repo keeps the Modder A–S pseudonyms. **Modder S** is new (Spiritus Invictus,
their first); **Modder R** co-created Step Brothers in Arms with Modder M — the first crowdfund with
two creators. When they diverge again, the panel's `tools/refresh.py` re-pulls
sign-ups and the cohort block but **deliberately never touches the catalogue**, so names, creators,
dates and outcomes are always a hand edit in both places — **and a panel-only edit is exactly how the
two drifted apart this time.** Update both in the same session, or write the debt down here.

### What is actually left

1. **⭐ Hidden channel names — live lead as of 2026-08-25.** A ShowHiddenChannels-type plugin is now
   enabled, so locked channels appear in the client's sidebar. **It does not reach the bridge:**
   `GuildChannelStore.getChannels` still returns the same 50 accessible channels, and reads on hidden
   channels still fail the client-side permission gate. But **the client demonstrably holds their
   names** — `#heavy-metal` and `#pastaslov` render as names inside crowdfund posts and neither is
   accessible from this account. Why it matters: **an era-1 project channel's name is a crowdfund
   name**, which is the standing open question below. Two routes, neither yet tried in bulk:
   - **`current_view` is ungated** and returns the full channel object for whatever is on screen, so
     clicking a hidden channel names it. One click per channel — fine for a handful, not for 45.
   - **Sidebar screenshots.** Expand the crowdfund categories and read the names off the image.
     Cheapest by far, and covers the whole list in two or three shots.
   - If someone does patch the bridge for this, the store to read is the same one `parentChannel`
     already uses — the client receives *every* guild channel in `GUILD_CREATE`, permissions or not.
2. **#3 and #7 are the last two unnamed**, both System 1, both announced without a name. See
   §7 open question 2 for what is known about each and why they resisted. Low expected yield from
   more text searching — the productive moves are lead 1 above, or asking a member who was buying in
   during December 2024.
3. **⭐ The cheapest unexplored lever: read the guild role list.** A crowdfund's role carries the
   crowdfund's *name*, and the Discord client caches **every** guild role — including ones the
   account does not hold. The VesktopClaudeBridge plugin already reads that store
   (`GuildRoleStore.getRolesSnapshot`, in `plugin/discord.ts`, used only to resolve `@role` mentions)
   but exposes no RPC method or HTTP route for the snapshot itself. One small addition would have
   answered the whole naming strand in a single call, and might reach System 1's roles too.
   ⚠️ Not a complete answer: at least one crowdfund role has been deleted (#39's,
   `1466647776396836874`, renders unresolved), so closed projects may be gone from the store.
   ⚠️ Also a different repo and a plugin change — it needs an Equicord rebuild and a Discord reload.
   Ask before starting it. **A moderator can also just paste it** from Server Settings → Roles,
   which costs them thirty seconds and grants nothing.
4. **~~Ask the moderators for read-only access.~~ DECLINED 2026-08-25 — do not re-pitch.** The ask
   was put to two staff members and turned down. It was the minimal version — one role, zero
   guild-level permissions, `View Channel` + `Read Message History` only, on the `*-confirmed`
   channels plus `#crowdfund-projects-legacy` (`1302441788585279570`) and `#crowdfund-votes`
   (`1303906293219856477`), explicitly **not** the `*-unconfirmed` channels because those are the
   confirmation channels and hold proof-of-support screenshots (a moderator disabled images there on
   2026-03-20 *"because users keep on posting personal info in their crowdfund payment posts"*,
   msg `1484600258473496628`). A read-once was offered as sufficient, and an export as an
   alternative to any grant. All of it was declined, so **treat confirmed-channel access as closed** and
   spend the effort on leads 1, 5 and 6 instead. Two things worth remembering rather than repeating:
   asking *staff* for access to *everyone's* channels is a different question from asking *one
   modder* about *their own* crowdfund (see lead 6), and the answer being no does not make the
   sample dishonest — it made the coverage caveat load-bearing. *(Superseded 2026-08-30: a moderator
   supplied the vote figures anyway. The caveat now applies only to the delivery table.)*
5. **⭐ Widen the *destination* column from public channels — the best remaining lead, and it needs
   nothing from anybody.** Turnout is locked at 11 forever, but **where a crowdfund's output landed**
   leaks constantly into channels this account already reads, and into two it holds by right:
   `#supporter-armory` (`1310257013430681600`, readable now) and `#mod-releases`, plus Nexus. Probed
   2026-08-25 and it is real — outcomes for crowdfunds well outside the readable 11:
   - **#26 To the Moon → supporters.** *"The people who crowdfunded that voted for it to be released
     only to T2 armory"* — Modder C, msg `1422746736690200616`.
   - **#23 Commando Diving Drysuit → supporters.** *"the scuba you can still obtain, it was voted to
     be released in Tier 2 armory"* — msg `1413651144026099755`. That one is **System 1**, where we
     have no vote data at all.
   - **#24 Vulcan/Malyuk → public.** *"crowdfunded and voted to go public last year"* — a moderator,
     msg `1478138630139543864`.
   - **#41 Cold Ops Carbonara → public**, its creator posting the Nexus links (`1507031310512685106`).
   - **#38 Tip of the Spear → public** (`1498457981350842450`), which agrees with the vote we can
     read — the method validating against a known answer.

   ⚠️ **Three disciplines, or this turns into the thing §5 already had to correct.**
   *(a)* This measures **destination, not turnout** — a different, weaker, broader column. Keep it
   in its own field; never merge it into the vote table or quote it as a tally.
   *(b)* Destination is not the same claim as "what the vote said" when the vote was scoped to part
   of a project — see the Snake Eater and Bad Boys note in §5.
   *(c)* **Weight the source.** The creator or a moderator stating an outcome is evidence; a member
   guessing is not. A real example of the failure mode: *"I guess it was voted to not go public"*
   about Snake Eater (msg `1532273474637135975`) is flatly wrong — we can read that vote, and the
   XOF suit went public. Had it been an unreadable crowdfund, that guess would have been recorded
   as fact.
6. **Ask the modders, not the staff.** A modder describing the outcome of **their own** crowdfund is
   answering a trivia question, not granting access to anyone's private channel — a completely
   different ask from the one that was declined, aimed at different people, and it is how several
   facts already in this file were obtained. Modders L, C and K are all active in public channels
   and all credited on the panel. Per-crowdfund, incremental, no permissions involved.
7. **Sign-up counts are only recoverable while a post is live.** The 👍 count for the 26 System 2
   crowdfunds whose post is gone cannot be recovered by any permission — the messages are deleted.
   But it stops getting worse the moment `tools/refresh.py` runs on a schedule — nobody's permission
   required, and it is the one gap that closes itself if the script is simply left running.
   **Proven 2026-09-22:** Rangers Lead The Way, GWOT Classics and Pastaslov came down between reads,
   and their last counts survive only because the script had run on 08-30 and 09-10. Posts are
   removed as projects close — the first removals actually observed — so the window is real and
   finite. A weekly run is the whole fix. **Cost of not having one, 2026-11-29:** four posts
   came down inside a seven-week gap. Their counts are stuck at the 10-13 read, while the posts that
   stayed grew by 23 to 91 each over the same weeks.
8. **Re-run the forward oracle when new forwards appear.** Discord's search index covers forwarded
   message snapshots, so a deleted post's verbatim text survives in whoever forwarded it. Method and
   the six known forwards are in §7. It named nothing new this time; it is the only route to a
   deleted post's exact wording if one is ever needed.
9. **Seven unread tallies.** #51, #53, #54, #55, #56 and #60 all have destinations from their
   creators' release threads but no vote figures. #59 Spiritus Invictus voted around 2026-11-28 and
   has no release yet; watch for its release thread, which would make the destination 54 of 65. The
   A9 shape (ask for the numbers, seven lines) is the route.
10. **Small catalogue debts, panel side, noticed 2026-11-29 and not fixed.** Three era-1 creators are
    still raw account ids on the panel (#13/#20, #14, #17/#24). Each maps to one KB letter, so no
    other F/A-style split is hiding there, but an author-scoped search would turn each into a handle.
    #5 Price Ghillie is Modder B in §4 here and creatorless on the panel; one of the two is wrong.
11. **A lead, not yet read: `#shadow-company-2026`.** It is readable from this account. Modder B posts
    Shadow Company "Sentinel" remaster builds there to a `@Shadow Killer` role, *"For my day 1's"*,
    ahead of a public release (msgs `1567085911345209414`, `1570376370541039628`). It is not a
    crowdfund post and had no `@everyone`, so it is not in the catalogue. But Shadow Company was an
    era-1 crowdfund subject (#4, #10, #12). If `Shadow Killer` is an era-1 backers' role, it
    contradicts §1's "System 1 had no per-project roles". Check what the role is before writing
    anything.

### Don't repeat

- **A query bound is not a measurement.** This cost the 2026-08-23 pass a false "the posts were
  deleted this week" claim built on a `limit=4` read. Before calling an absence observed, probe it —
  resolve the URL, search the channel, page with a real bound. The 2026-08-24 §7 note shows what an
  actual absence proof looks like.
- **An announcement's phrasing is not the crowdfund's name.** #26 was catalogued as "White Moon"
  because the announcement said *"White Moon assets"*; White Moon is the asset **vendor** and the
  crowdfund is **To the Moon**. #43 was catalogued as "Crye Baby" from an attachment *filename*;
  it is **Crye Babies**. Confirm a name against how members and the modder write it, not against
  the announcement alone.
- **Don't count a chat-only entry and an announcement entry as two projects without checking.**
  #6 and #8 are the same GZW crowdfund reached from two directions. #10/#12 may be another pair.
- **Searching a bot-heavy guild by keyword mostly returns the bot.** Scope by author.
- **The adjacent-community trick is exhausted.** All 85 readable guilds were enumerated; only Tier 1
  Imports and The Bivouac are GRB, and the Bivouac has nothing from 2026. Don't re-run it hoping.
- **A panel-only edit is a fork.** The 2026-09-10 refresh added two crowdfunds to the panel's
  `data/crowdfunds.json` and this repo did not hear about it for twelve days. Every catalogue change
  lands in both places in the same session, or is written down here as a debt.
- **Bind a creator by account or by role, never by display name.** By 2026-11 Modder P and Modder
  O were both posting under display names unlike the ones the panel credits. The binding that held
  was who posted the *previous* crowdfund's release thread. The same trap ran the other way
  for months. An announcement's mention that the client never resolved left #9 and #11's creator as a
  raw id. A resolved handle gave #38 a second letter, and "Modder F" and Modder A were one person.
  When a panel creator is a bare id, run an author-scoped search on it before assigning a letter.
- **A member's removal forecast is not a removal date.** On 2026-11-28 a member put Spiritus
  Invictus *"6 or 7 days away"* from coming down; it was gone within a day and a half.

---

## Lane 4 — the gameplay / AI database

**What it is.** How enemies see, hear, fight, call for backup and cheat lives in one forge entry,
`DBContainerEntry_0X104634F921.data` — **61,426** records in the base container, 61,446 in SylG5's
modded patch (2026-09-23), **61,462** in SylDesk's post-update vanilla patch (2026-11-30). Written up in [`docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md),
catalogued in [`reference/ai-db-records.md`](../reference/ai-db-records.md), read with
[`tools/db_inspect.py`](../tools/db_inspect.py). It exists because the maintainer plays with AI overhaul
mods installed (a forge-integrated Spartan port and Fear the Radio) and asked what else could be
changed. It is a second track in its own right, not a detour from lane 2.

**Verified so far (all 2026-09-16, read-only):**
- ATK has no `DB*` classes, so this layer is **binary patching**. It is tractable: 777 of the 1,012
  `DB*` types are fixed-size, and Ubisoft ships null variants (`_NoDetection`, `_NoCall`,
  `_NoCheat`) to diff against.
- **Fear the Radio** is `CallBodark`'s six-wave schedule transplanted onto `CallPMC`, with all six
  wave handles repointed at existing high-threat spawners.
- **Omniscience is a profile, not a flag:** `DBAICheatConfig_Miter_Omniscience` sets six grant
  flags, clears five honesty gates and raises three floats.
- A handle inside a record is its target's ClassID; index `payload[0:8]` over the container and
  every handle becomes a name.
- The patch container is a **full copy** of the database. DB mods still stack, because each ATK
  repack rebuilds it from the unpacked folder — but a mod that ships a whole
  `DBContainerEntry…data` wipes every other DB mod.
- ⚠️ The morning's "50,098 records" was a prefix — the walker stopped at the first unnamed record.
  Every per-type count in `docs/14` held up in the full walk; the container totals did not.
- **2026-09-20:** twenty `DB*` / `GR_*` record types are already modified in place by mods installed on SylG5
  and the game runs — radio call, sound detection, sensor shapes, spawn descriptors, player health
  among them. The one-handle repoint sits squarely inside precedent
  ([`reference/install-edit-classes.md`](../reference/install-edit-classes.md)).

**Do next, in order:**
1. ~~**Map NPCs to cheat configs.**~~ **DONE 2026-09-16 (evening)** — and the lead was wrong:
   `DBNpcGeneralConfig` holds no handles. A spawn descriptor points at a **soldier config**
   (`SC_TGT_*`, 463 B) whose 10-byte slots hold the general config (@15), health (@25), **cheat
   config (@75)**, sound/visual detection (@155/@165) and **radio call (@355)**. Only 119 of 639
   descriptors cheat at all; regular Wolves, Bodark and Sentinel troops are `NoCheat`. Also resolved:
   Fear the Radio's four `TGT_*_Marks*` files make Heavy MK1–3 and Rusher MK1 descriptors identical
   to `TGT_Caller`. See `docs/14` §10.
2. **⭐ The first write test — RESTAGED 2026-11-30 for SylDesk; not yet run.** MK1 Sentinel riflemen
   (`SC_TGT_Rifleman_Marks1`, behind `TGT_Fighter` and its variants) get the Terminator-event
   omniscience: cheat handle @75 `NoCheat` → `Miter_Omniscience`, 5 bytes of 463. Chosen over the
   radio slot because calling looks confined to dedicated caller configs (229 of 237 are `NoCall`),
   so a rifleman given `CallBodark` might do nothing even if the edit loads. ⚠️ Never edit the shared
   `DBAICheatConfig_NoCheat` (`0x1BC67BF6BD2`) itself: 193 `DBSoldierConfig` and 127
   `DBCivilianConfig` records point at it (the "320" of docs/14 §10).

   **Verified on SylDesk, read-only, 2026-11-30** (research-log 2026-11-30 (second)):
   - The live `DataPC_patch_01.forge` is the post-update vanilla file, SHA-256 `754F960E…8D75`. It
     is byte-identical to `D:\GRB_Backups\2026-10-09_pre-startworld\DataPC_patch_01.forge`.
   - The forge-level folder `Extracted\DataPC_patch_01.forge\` (the fresh unpack from 2026-10-09)
     still matches it: 2,409 of 2,409 entries byte-identical, nothing extra but three parked
     `.ignored` files. **The DB container inside it has never been unpacked**, so there is no DB
     folder to repack yet.
   - The live DB container has 61,462 records. `SC_TGT_Rifleman_Marks1` is `0x18bdbf04bae` at index
     9638, identical to base, with @75 = `NoCheat 0x1bc67bf6bd2`, exactly as on 2026-09-23.
   - The edit was built from that container with `db_patch.py --record/--repoint`, unchanged, on
     an ATK-style unpack of it in scratch (`--sync`: IN SYNC, all 61,462). It is staged in
     `D:\GRB_Backups\2026-11-30_lane4-omniscience\` with `SHA256SUMS.txt`, a byte copy of the vanilla
     DB `.data`, the proof logs and a README. `--compare` of the vanilla container against that
     folder with the edit dropped in: **changed 1, `SC_TGT_Rifleman_Marks1`, 5 bytes at @75..@79**,
     nothing added or removed. Repointing back reproduces the vanilla record byte for byte.

   The 2026-09-23 SylG5 steps are retired. That install was modded and pre-update, and its folder,
   backups and record count (61,446) don't carry over. Restage on SylG5 before running it there.

   **Steps — SylDesk, GRB and ATK closed, from the repo root.** Lane 2A's STEP 1 repacks the same
   forge from the same `$X` folder, and the two tests may run in either order. So this one **starts
   from a clean folder and leaves one**. Clean means `forge_inspect.py --folder` says `$X` is in sync
   with the live forge, and the forge is the vanilla `754F960E…`. Step 1 checks it, and so does
   step 9, after the undo.

   ```powershell
   $G  = "H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"
   $X  = "$G\Extracted\DataPC_patch_01.forge"                       # ATK's forge-level unpack folder
   $DB = "$X\Extracted\1_-_DBContainerEntry_0X104634F921.data"      # the DB folder step 3 creates
   $ST = "D:\GRB_Backups\2026-11-30_lane4-omniscience"              # staged edit, checksums, proof
   $PK = "D:\GRB_Backups\2026-10-09_pre-startworld\from-unpack-folder"   # where the .ignored leftovers go
   # 1. clean start?
   python tools\forge_inspect.py "$G\DataPC_patch_01.forge" --folder $X    # IN SYNC, 2,409 entries
   (Get-FileHash "$G\DataPC_patch_01.forge").Hash                    # 754F960E5E7F89E136A7400AE494CBFC596F06162BA1EFC1F3B029F9ECC98D75
   (Get-FileHash "$X\1_-_DBContainerEntry_0X104634F921.data").Hash   # D0C9A3A7C9167992929484A378CF7B16F205EED9B3ABFCD13033A007B1FFC624
   # 2. back up the live forge YOURSELF, and move the start-world leftovers out of $X
   New-Item -ItemType Directory -Force "$ST\backup", $PK | Out-Null
   Copy-Item "$G\DataPC_patch_01.forge" "$ST\backup\"
   (Get-FileHash "$ST\backup\DataPC_patch_01.forge").Hash            # the same 754F960E...
   Move-Item "$X\0_-_Game Bootstrap Settings.data.*.ignored" "$PK\"  # silent if lane 2A already moved them
   ```
   1. **Clean start?** All three must hold. `NOT IN SYNC` means the forge folder has drifted. Rename
      `$X` aside, unpack `DataPC_patch_01.forge` fresh in ATK (as on 2026-10-09), and re-run the
      check. A forge hash other than `754F960E…` means another test is still in the forge, maybe lane
      2A's. Run that test's undo first, so this launch tests one change. A different DB `.data` hash
      means the database itself moved since 2026-11-30: stop and restage. If `$DB` already exists
      from an earlier try, rename it aside, because step 3 needs a fresh one.
   2. **Why back up by hand:** ATK's own `Backups\DataPC_patch_01.forge` is from 2025-10-20
      (831,750,144 B), *before* the 2026-10-08 update. With `AddDateToBackups` off, ATK never
      refreshes it, so restoring it would roll the update back. The DB `.data` needs no copy of
      its own: `$ST\vanilla\` already holds it, hash-checked. **The three
      `0_-_Game Bootstrap Settings.data.*.ignored` files** (32 MB each) are parked copies from the
      2026-10-09 start-world tests. They are byte-identical to `control_`, `control-fixed_` and
      `ghost-fixed_2048_Game Bootstrap Settings.data` in `D:\GRB_Backups\2026-10-09_pre-startworld\`
      (hashes checked 2026-11-30). ATK's forge repack shouldn't take them (lane 2A read its extension
      whitelist), but a folder that holds only real entries leaves nothing to chance.
   3. **The fresh unpack, in ATK:** in `Extracted\DataPC_patch_01.forge\`, unpack
      `1_-_DBContainerEntry_0X104634F921.data`. Expect ~61,462 files in `$DB`, starting with
      `0_-_DBContainerEntry_0X104634F921.DBContainerEntry`, with the rifleman at
      `9638_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig`. Then
      `python tools\db_patch.py $DB --sync "$G\DataPC_patch_01.forge"` → expect **IN SYNC, 61,462**.
      **Why it must be fresh:** ATK rebuilds a container from its folder, not from the container, so
      anything the folder lacks is silently reverted ("Don't repeat → On repacking"). **Never unpack
      into, or repack from, `Extracted\DataPC_patch_01.forge.stale-2026-07-03\`.** Its DB folder
      (61,848 files) is the July state, with the mods' `1_-_`/`01_-_` drop-ins. It lacks at least the
      update's `SNR_Victrix_Wolves_25thAnniversary`. A repack from it would put July back without an
      error.
   4. **Drop the edit in and predict the repack:**
      `(Get-FileHash "$ST\edit\1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig").Hash` → `25851B6A…F540`;
      `Copy-Item "$ST\edit\1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig" $DB`;
      `python tools\db_patch.py --compare "$G\DataPC_patch_01.forge" $DB` → expect **changed 1**,
      `SC_TGT_Rifleman_Marks1`, 5 bytes at @75..@79. Leave the vanilla `9638_-_…` where it is: ATK
      packs the lower-numbered `1_-_` copy and skips it.
   5. **ATK: repack the `$DB` folder**, let it finish. It overwrites
      `$X\1_-_DBContainerEntry_0X104634F921.data`. Then
      `python tools\db_patch.py --compare "$ST\vanilla\1_-_DBContainerEntry_0X104634F921.data" "$X\1_-_DBContainerEntry_0X104634F921.data" --oodle "$G\oo2core_7_win64.dll"`
      → expect **changed 1**, `SC_TGT_Rifleman_Marks1`, 5 bytes at @75..@79, added 0, removed 0.
      Anything else: stop, and copy `$ST\vanilla\…data` back into `$X`. (`--oodle`: a `.data` on
      `D:` can't find the game's Oodle DLL by itself.)
   6. **ATK: repack `DataPC_patch_01.forge`.** Then
      `python tools\db_patch.py --compare "$X\1_-_DBContainerEntry_0X104634F921.data" "$G\DataPC_patch_01.forge"`
      → expect **changed 0**, meaning the edit is in the forge. Also run
      `python tools\forge_inspect.py "$G\DataPC_patch_01.forge" --folder $X` → expect **IN SYNC**:
      the forge is exactly the folder. Step 1 showed the folder matched the old forge, and only its
      DB `.data` was rewritten, so no other entry moved. Don't read anything into the forge's size.
      ATK writes one FileSet (830,308,352 B on 2026-10-09), and the DB entry may grow if ATK
      writes the container raw (as on SylG5, docs/14 §6 item 7). The two checks are what count.
   7. **Launch.** At a Sentinel patrol or outpost where MK1 riflemen stand with heavies, snipers or
      MK2/MK3 troops, stay hidden and out of line of sight, 50–150 m out (inside the ~250 m the
      cheat profile's @28 float suggests). No shots, no drone. MK1 riflemen should turn to you,
      close in or fire anyway. The other units at the same site should stay unaware. That is the
      built-in control: same site, same moment, one unit type changed. If every unit reacts, or none
      does, note which units and how far. *(What omniscience does in play is inferred from docs/14
      §9. Telling an MK1 rifleman apart in play is untested; use the class shown when tagged.)*
   8. **Undo, always, when the test is done** (GRB closed). It's a test, not a mod, and lane 2A's
      test expects a vanilla forge:

      ```powershell
      Copy-Item "$ST\backup\DataPC_patch_01.forge" $G
      Copy-Item "$ST\vanilla\1_-_DBContainerEntry_0X104634F921.data" $X
      Remove-Item "$DB\1_-_SC_TGT_Rifleman_Marks1.DBSoldierConfig"
      ```

      Undo by copying back, not through ATK. Deleting the edit and repacking also restores the
      records, but ATK writes its own layout, so the forge no longer hashes to `754F960E…`, and lane
      2A's first step would stop on it. **Never restore ATK's `Backups\DataPC_patch_01.forge`**
      (pre-update). `$DB` can stay: it is under `$X\Extracted\`, which neither ATK's forge repack
      nor `--folder` reads, and step 3's `--sync` re-checks it next time.
   9. **Clean end, the same checks as step 1:**
      `python tools\forge_inspect.py "$G\DataPC_patch_01.forge" --folder $X` → **IN SYNC, 2,409**.
      `(Get-FileHash "$G\DataPC_patch_01.forge").Hash` → **`754F960E…8D75`**. The folder is then as
      lane 2A's step 1 expects it, with the `.ignored` leftovers parked in `$PK`.

   Whatever happens, it answers something: **it works** → every behaviour slot in a soldier config
   is a tested lever (docs/14 §10 lists all 45); **no visible change but compare says it landed** →
   the edit loads and omniscience is subtler than inferred — try `NoPerception` on the same slot for
   the loud opposite; **hang or crash** → restore the backup and write down which step.
3. ~~**What the tier int scales.**~~ **Answered in the data, offline, 2026-11-30.** The engine side
   is still open. Verified on SylDesk's live container:
   - `DBNpcGeneralConfig` is six int32 at @13..@33. @25 is **0/1/2** on every `_MK1/2/3` record of
     the six tiered unit types. It is **3** on the VIP records, `Walker` and `VIP_SamFisher`, **4** on
     the two `_Boss` records, **2** on `Miter`, and 0 on plain `Fighter`/`Officer`/`Caller`/Wolves/
     Bodark. So it is a rank more than a tier *(meaning inferred)*. @33 is 2 everywhere except the
     two `Young` civilians (0), probably an age class *(inferred)*.
   - Across the eight `SC_TGT_*` MK1/2/3 triples, tier changes only four slots: general (@15),
     health (@25), loot (@45) and weapon usage (@85), plus spawned-item usage (@315) on the drone
     carrier. **The per-tier health and loot records are byte-identical** apart from embedded IDs.
   - **The only per-tier values are in `WeaponUsageData_*_Marks1/2/3`.** ASR `_Reload`: 100 → 115 →
     130, and a pair 4.2–5.0 → 4.4–5.2 → 5.0–5.8. SNR: a pair 4–6 → 3.5–5.5 → 3–5, and 52 → 53 → 54.
     MG: 150 → 160 → 180. Every other differing byte is a sub-object ID. What the values mean is
     not known.
   - `DBLootableCurrency_eSkreds_NMEdrops_MK1/2/3` hold 15/20/30 at @173. No DB record points at
     them except the container's index, and the loot configs are identical across tiers, so the
     drop is chosen outside the DB. Plausibly that's by the @25 int *(inferred)*.
   - **Next:** name the `WeaponUsageData` fields (1,078 B for ASR; diff against a `_NoX` variant or
     a mod that edits one). Whatever else the engine keys on the int (accuracy, damage, perception)
     is not in this data.
4. **The 1,557 `[MVET] AI_*` / `[VECN] AI_*` records** the old walker never reached. Unexamined;
   the names match the `[VE] AI_…` voice events seen on 2026-08-14, so dialogue plumbing is more
   likely than behaviour.
5. Which installed mod is the Spartan port — no folder under `Extracted\GRBMods\` is named for it.

---

## Lane 5 — runtime: the photo mode

Opened 2026-10-13 at the maintainer's request. The plan, the facts so far and the recon recipe are in
[`docs/15-runtime-and-photo-mode.md`](../docs/15-runtime-and-photo-mode.md). The provenance is in the
2026-10-13 (second) research-log entry. Scope: **built for a public release.** That means AOB
signatures only, a gate on the build string (`ChangeList:7793716`), patches in memory only, and
every patch can be switched back to vanilla.

**Next, in game (it needs the maintainer at the keyboard, solo, DX11 exe):**
1. Before launching, check that no other session is testing GRB or repacking forges.
2. Measure vanilla photo mode: its radius, whether it collides with walls, whether it pauses solo
   play, and its toggles.
3. Cheat Engine 7.6 (already installed): find the camera and player positions, then "find out what
   writes to" the camera position. That should lead to the range limit and the collision check.
4. Turn each code site into an AOB pattern and write it into `docs/15`, with how it was found.

**Then:** the CE table (Phase 1), in a separate repo whose name hasn't been chosen. Engine findings
stay in this KB.

---

## Lane 6 — the Bolivia port (Wildlands → Breakpoint)

*Added to this file 2026-11-30. The lane was worked on 2026-10-10 and until now was recorded only in
the research log and the `meta/notes-*.md` files. Lanes have gone missing from this file that way
before.*

**What it is.** Wildlands' Bolivia is ported into Breakpoint's world one cell at a time. Both games
use the same forge format and one 128 m cell grid (research-log 2026-10-08 (second)), and most asset
layers convert:
- meshes: `grw2grb.py`, `grw_mesh.py`
- entities: `grw_entities.py`
- materials: `grw_materials.py`
- ClassID collisions: `id_census.py`, `grw_reid.py`
- collision: `havok_tag.py`
- terrain heights: `tbf_patch.py`

`tools/grw_cell.py` assembles a build from them. The record is the research-log entries 2026-10-10
(second) to (ninth), plus [`notes-entities.md`](notes-entities.md),
[`notes-id-collisions.md`](notes-id-collisions.md), [`notes-materials.md`](notes-materials.md) and
[`notes-terrain-tbf.md`](notes-terrain-tbf.md). The (ninth) entry ends with a layer-by-layer table:
navmesh needs a format decode, and GI doesn't carry over.

**Verified in game:** **W7**, a whole Wildlands cell (Cell02757) transplanted into GRB's Cell45147,
loads and plays. Its groups float about 860 m up, from a snap bug that is fixed for W8.

**Built offline and never tested.** All of these are in `D:\GRB_Backups\2026-10-10_bolivia-world\`
on SylDesk, next to a vanilla copy of the patch forge:

| Build | What it is |
| --- | --- |
| `w8` | Cell02757 on Auroa ground (groups move rigidly, census re-IDs), no collision |
| `w9c` | w8 plus MeshShape collision |
| `block9` | the 3×3 block around Cell02757, no collision |
| `block9c` | block9 plus collision |
| `block9t` | block9c placed with `--shift`, for patched terrain; needs `terrain_block9` applied first |

**Keyboard order:** w8 → w9c → block9 → block9c → apply `terrain_block9` → block9t. In that order, a
crash at a collision build points at physics. `terrain_block9` rewrites GRB's `.tbf` files. It
reverts byte for byte, and a vanilla copy with checksums is in `tbf_vanilla\`, but applying it needs
the maintainer's explicit OK.

> ⚠️ **SylDesk's install is vanilla except MaungaNui's split patch, which carries W7 (live since
> 2026-10-10; checked 2026-11-30, file metadata only).** *(Since 2026-12-05 `DataPC_patch_01`,
> `DataPC_Resources_patch_01` and `DataPC_extra_patch_01` run the modded profile; MaungaNui and the
> Bootstrap patch are untouched by that. See Start here.)* The live
> `DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge` is 829,652,992 B, written 2026-10-10 14:06:
> W7, not the 779,780,096 B vanilla copy in the backup folder (SHA-256 `20BA95E3…8638`, re-hashed
> 2026-12-01). The `.tbf` files are untouched (2025-09-30). **W7 is this lane's clean state:** every
> test below starts and ends on it. W8 has sat staged in the ATK unpack folder since 2026-10-10; the
> first clean start takes it out.

**Put in, take out: every build starts and ends on W7.** Lane 4's shape. A build is a set of drop-in
files for the MaungaNui patch's unpack folder. The vanilla patch has 1,404 entries, with the
prefetch table (145) at position 1403 (read from the vanilla copy's index, 2026-12-01). So a build
overwrites `1403_-_PrefetchingFileInfos.PrefetchInfo` and adds everything from `1404_-_` up: the
host cell `Cell45147_DataBlock`, then the new entries (`tools/grw_cell.py` numbers them that way).
Copy only the `*_-_*` files: `w9c` and the three block builds also hold a `_build.log` and one or
two `_…_snapshot.py` files, which `--folder` would report as extra (`w7` and `w8` hold entries only). GRB and ATK closed, from the repo
root:

```powershell
$G  = "H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint"
$F  = "$G\DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge"
$XM = "$G\Extracted\DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge"   # ATK's forge-level unpack folder
$ST = "D:\GRB_Backups\2026-10-10_bolivia-world"
# 1. the folder back on W7: every build entry out (1404 and up), then W7's files in (the first time, this takes W8 out)
Get-ChildItem $XM -File | Where-Object { $_.Name -match '^(\d+)_-_' -and [int]$Matches[1] -ge 1404 } | Remove-Item
Copy-Item "$ST\w7\*_-_*" $XM
# 2. clean start?
python tools\forge_inspect.py $F --folder $XM      # IN SYNC
(Get-FileHash $F).Hash                             # the W7 hash (the first backup records it)
# 3. back up the live W7 forge YOURSELF (first time; afterwards check the copy still hashes the same)
New-Item -ItemType Directory -Force "$ST\live_w7_backup" | Out-Null
Copy-Item $F "$ST\live_w7_backup\"
(Get-FileHash "$ST\live_w7_backup\DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge").Hash
```

1. **Clean start.** `NOT IN SYNC` at the `# 2.` check means `w7\` is not exactly what the forge
   holds, or the vanilla part of the folder drifted. Stop, rename `$XM` aside, unpack the live forge
   fresh in ATK and re-run the check. The KB has no W7 hash yet: the first backup records it, so write it in
   here, and every later check compares with it.
2. **Put in a build** (`$B` = `w8`, `w9c`, `block9`, `block9c` or `block9t`):
   `Get-ChildItem $XM -File | Where-Object { $_.Name -match '^(\d+)_-_' -and [int]$Matches[1] -ge 1404 } | Remove-Item`,
   then `Copy-Item "$ST\$B\*_-_*" $XM`. Repack the MaungaNui split patch in ATK. Then
   `forge_inspect.py $F --folder $XM` → **IN SYNC** (the build landed) and the forge no longer hashes
   to W7's. Launch.
   - **block9t only, and only with the maintainer's explicit OK:** first
     `python tools\tbf_patch.py apply "$ST\terrain_block9" --backup-dir "$ST\tbf_vanilla"`. It
     rewrites GRB's three `PCtgt_terrainlin*.tbf` files and refuses to run unless the backup matches
     the vanilla SHA-256s in `tbf_vanilla\SHA256SUMS.txt`.
3. **Take out, after every build, GRB closed:**

   ```powershell
   Copy-Item "$ST\live_w7_backup\DataPC_TGT_WorldMap_MaungaNui_Split_patch_01.forge" $G
   Get-ChildItem $XM -File | Where-Object { $_.Name -match '^(\d+)_-_' -and [int]$Matches[1] -ge 1404 } | Remove-Item
   Copy-Item "$ST\w7\*_-_*" $XM
   python tools\forge_inspect.py $F --folder $XM   # IN SYNC: clean end
   (Get-FileHash $F).Hash                          # W7's hash again
   ```

   After block9t, also `python tools\tbf_patch.py revert "$ST\terrain_block9" --backup-dir "$ST\tbf_vanilla"`,
   then check the three `.tbf` hashes against `tbf_vanilla\SHA256SUMS.txt`. Undo by copying back,
   not through ATK, for the same reason as lane 4: an ATK repack would not hash back to W7.

---

## Parked leads (don't lose these)

Open threads that aren't captured above but stay relevant to the north star. Roughly ordered by
payoff.

**Directly on the rebind goal (route A):**

1. ~~**`§4395` + `§4658` are undecoded… plausibly the exact rebind lever.**~~ **CLOSED 2026-08-09 —
   negatively. Do not re-open.** Both decoded from ATK source + a 156-body corpus sweep: §4395 is a
   `bool[64]` **enable bitmap** (a gate, no binding data), §4658 is a **null-terminated string that
   is empty in every vanilla body**. Neither is the rebind lever. Full write-ups in
   [`cloth-section-types.md`](../reference/cloth-section-types.md).
1b. ~~**⭐ NEW top candidate — the 22 sections ATK does not model.**~~ **DONE 2026-09-18 — 13 of the 22 are
   the render↔sim mesh mapping**, and the 4403–4410 "counters" are quantization headers. See the
   2026-09-18 research-log entry. Original framing kept below. The same sweep found GRB cloths
   use **86** section types while ATK's `MotionSectionFactory` handles **64**; the other **22** hit
   `UnknownSection`. Since this KB's section knowledge was transcribed *from ATK*, they have never
   been looked at. Best sub-target: the **4403–4410 block** — four `12-byte counter → variable
   buffer` pairs, once per body in all 156, with `size(4404)==2×size(4406)` (paired index+payload
   arrays). ⚠️ **Render-scale but NOT one-per-render-vertex** — Walker LOD0 has 1816 render verts
   vs 636 elements in `4404`, so the obvious reading is already disproven. No ATK reader exists;
   decode from bytes, starting with the 12-byte counters (presumably 3×`int32`).
2. **Vanilla rebind precedent — the cheapest route-A experiment.**
   `1687_-_TP_Top_Bodark_Trench_Cloth` carries `Sim_Tsec_IanBlake_Trench_LOD0` at the identical
   **186-vert / 305-tri** geometry as `30291_-_IanBlake_TrenchCoat_Cloth` — confirmed 2026-08-09.
   ⚠️ **Refinement:** the sim-mesh name suffixes differ (`0x1DE8F05F3C9` vs `0x15FE3444A17`), so
   it is a **copy, not a shared reference** — vanilla does *not* demonstrate one cloth serving two
   items. Bodark also declares `MeshMappingsCount=1` and ships LOD0 only, vs IanBlake's `3` with
   two LODs. Still the cheapest experiment: try a **repoint** (make a second item reference an
   existing cloth whose sim mesh matches) before attempting to re-encode a wrap.
   **⚠️ Superseded 2026-09-16 (evening): vanilla *does* serve one cloth from two items.**
   `TP_WalkerCoat_Cloth` is assigned by the Walker vest's cloth sub-table
   (`TP_TACVEST_Walker_Coat_Cloth`) **and** by `TP_VestHeavy_RaidMedic` — the "Golem Cape | Field
   Medic" — each through a `SoftBody` Handle beside the same `TP_Tacvest_Walker_Coat` mesh, the cape
   with its own materials. So the repoint works in vanilla **when the mesh is the same**; a
   different mesh is still the rebind problem.
   **⭐ Upgraded 2026-09-18: the Bodark cloth IS a vanilla rebind.** Its cage is byte-identical to
   Blake's, but its mapping is **regenerated** for Kropotkine's own mesh (`TP_Top_Bodark_Trench_LOD0`,
   5,198 verts; §4386 names it; 0 of 2,243 records shared; rebuilds his mesh to 0.42 mm). Ubisoft
   did the project goal's exact operation — keep the cage, write a new mapping.
3. **Wrap-collapse validation on the kilt.** Once STEP 1 proves an override loads, run
   `clothwrap.py --diagnostic collapse/twist` on the kilt via the same both-patch pattern. If the
   visible mesh visibly scrambles, the wrap **is** the render driver (E1, staged, tests this more
   cleanly; the encoder was built 2026-11-29). This is the gate; it was never validly tested (ghillies were pinned/invalid, Walker
   isn't player-viewable).
   ⚠️ *(2026-11-30, read from the code)* `--diagnostic` edits only the three cage-vertex indices in
   the tail block's records. The body's §4393, which names each record's cage triangle, still names
   the original one. If the runtime takes the triangle from §4393, a collapse built this way shows
   nothing. E1 (STEP 1's staging) rewrites block and body consistently, so it is the cleaner test of
   "the mapping drives the mesh". A collapse meant to be visible needs §4393 edited to match.
4. ~~**Decode the wrap weight encoding** (the 6×u16 per-record) + the record↔render-vertex
   correspondence — the remaining blocker for a reskin encoder (only after lead 3 is green).~~
   **DONE 2026-09-18, without lead 3.** Twelve quantized bytes = `(u, v, h)` × (position, normal,
   tangent, binormal); the table in front of the records is the render-vertex map. Verified to a
   median 0.45 mm on 87 cloth LODs against their own meshes.
4b. ~~**⭐ Port ATK's `SoftBody` rebind maths** (new 2026-09-08).~~ **Closed 2026-11-29:** read in
   source, not portable as is (see the STEP 2 note); the encoder is `tools/clothbind.py`. `ComputeBarycentric`,
   `ClosestPointOnTriangle`, `GetSimulationBones`, `ToMesh`/`ToMeshNext`/`ToMeshOld` and
   `SoftBodyVertexMapping` are a working cloth→mesh binding implementation sitting in ATK's
   source — for AC-family formats, readable by decompile. They cannot be *run* on GRB data (the
   gate is load-bearing, see above), but the algorithm is exactly what lead 4 would otherwise
   reinvent from nothing. **Read them before writing an encoder.**

**On the skeleton path (route B):**

5. ~~**Golem Cape** — still the interesting path-B exemplar: it visibly flows but has **no
   `Cloth`/`SoftBody` resource** (07-02).~~ **CLOSED 2026-09-16 (evening) — it is cloth.** Its item
   table, `TP_VestHeavy_RaidMedic`, assigns the Walker coat mesh and **`TP_WalkerCoat_Cloth`** with
   Raid Medic materials; there was never a cloth named for the cape to find. Not a route-B exemplar.
6. ~~**Ragdoll bone-collider list** in `TP_WalkerCoat_Cloth`'s editor data.~~ **CLOSED 2026-08-14.**
   Decoded: a 550-char *(536 as first recorded; re-measured 2026-09-16)* semicolon-separated list of **13 garment-owned capsule colliders**, every one
   prefixed `TP_WalkerCoat_`, covering **upper body only** (Head, Neck, L/R Arm, ForeArm, Hand,
   LeftShoulder ×4 — no spine, pelvis or legs). It is the coat cloth's collision proxy set, named
   after the bones it follows. **Not** a death-ragdoll rig, and not a binding mechanism.
   *(Refined by the 2026-09-16 census: the list names 13 of the 23 capsules of
   `TP_WalkerCoat_Ragdoll`, a whole-body `LiteRagdoll` in the same container that the cloth references
   by ClassID — the upper-body subset, `LeftShoulder` ×4 included. Still collision, still not a death
   rig.)*

**~~Do not re-chase~~ REOPENED 2026-09-16, RE-ANSWERED by the census that night — the community ragdoll question (2026-08-14):**

> ⚠️ **The absence argument below does not hold.** All three legs of the original answer counted
> **forge entries**, which name only a container's first resource, so none of them could see a nested
> resource of any type. The census confirms it exactly: first-position `LiteRagdoll`s number **0** and
> first-position `Animation`s exactly **1,564** — the two numbers the answer rested on.
>
> **Re-answered 2026-09-16 (night): the resources are there; the switch is not found.** The census
> walked all 415,024 containers in 27 forges: 3,935,343 resources, every walk ending on its last
> byte. It found:
>
> - **`GR_MaleAverage`, a `RagdollSkeleton`:** 19 `RagdollBoneData`, 18 `RagdollConstraintData`, 4
>   `RagdollMotorParameters` and 1 `RagdollBoneDriveParameters`, over the standard biped bones. It is
>   referenced by 51 human `Entity` resources: `CHR_NPC_BASEENTITY`, the
>   `CHR_NPC-REGULARSKEL-SOLDIER_TARGET` family, Walker, Miter, civilians, cinematic NPCs,
>   **`CHR_PLAYER_TGT`**. *Inferred:* the powered physics ragdoll the human entities share.
> - **88 distinct `LiteRagdoll`s** (637 nested copies). They are capsule sets, not jointed rigs:
>   whole-body `DamageTriggerRagdoll_{default, Heavy, ArmoredBodark, RocketLauncher, WALKER, Miter…}`
>   per archetype (20–28 capsules); garment cloth colliders; animals; drones; raid bosses.
> - **A death and hit-reaction bank,** all inside the container named `MIS_Y2E4_Katya_Maksimov`:
>   - 188 generic-soldier deaths, `mil_gen_m_ale_ros_{std,crh}_V0_N_death_{regular, heavy, explosion,
>     electric, …}_‹region›_‹direction›`
>   - 172 zonal `_hit_{regular,heavy}_` reactions
>   - 77 downstate clips, 24 stumbles and one get-up
>
>   No `Animation` is named `*ragdoll*`.
>
> All of it is vanilla: byte-identical to, or present by ClassID in, the `Backups\` forges, which
> include the Sept 2023 pristine patch.
>
> **The answer for Releptive, as it now stands:** GRB ships a physics-ragdoll definition that its
> human entities share *and* a directional canned-death bank. What decides a clip versus the ragdoll
> — and whether that decision is data at all — is **not located**, so "can normal deaths ragdoll
> instantly?" is open, not "no". *(Inferred, unchanged since 2026-08-14: the hostage-guard drop
> could be the ragdoll taking over when no clip fits. There is still no data either way.)*
>
> **Next, in order:**
> 1. Decode `GR_MaleAverage`'s 4 `RagdollMotorParameters` and 1 `RagdollBoneDriveParameters` against
>    the `RagdollBoneProperty_ActivationBlendTime` / `_ActivationDelayed` / `_StiffnessFactor` /
>    `_…DriveMode` strings in `GRB.exe`.
> 2. Export `PMC_HEAVY_RagDoll` — the only `BuildTable` named for a ragdoll; it points at
>    `DamageTriggerRagdoll_Heavy` — with `atk_bridge.py --xml --resource`.
> 3. Search the DB container for records that name ragdoll, death or hit behaviour.
>
> Detail and layouts: the 2026-09-16 (night) research-log entry.

*Original answer (2026-08-14), superseded — kept for provenance:*

Releptive asked in `#shit-talk` whether GRB deaths could ragdoll instantly the way hostage-guard
kills do. **Answer: not with today's data surface, and the reason is absence, not difficulty.**
GRB ships **no `LiteRagdoll` resource** (ATK's `SupportedGames` excludes GRB; zero entries anywhere),
and **no combat animations at all** — all 1,564 `Animation` resources are ambient NPC acting clips,
and sweeps of all 415,177 forge entry names return zero hits for `ragdoll`, `hitreact`, `flinch`,
`stagger`, `getup`. Death-anim selection and ragdoll blend-out live in an animation state machine
that is not a forge resource. Full detail in the 2026-08-14 research-log entry.

**Prerequisite / infrastructure:**

7. **Full shadow-surface map.** Re-run `forge_inspect.py` base-vs-base across ALL forges (incl. the
   WorldMap `_Split` bases the 06-30 ID study skipped) to learn whether the shadow extends beyond
   `Cloth` to meshes/definitions. Cheap; de-risks every future override.
8. ~~**§4356 `ClothDefinition` flag↔section agreement** is an untested failure mode — a flag that
   disagrees with the sections present likely breaks load; load-bearing for any rebind that
   adds/removes sections.~~ **ANSWERED 2026-11-30 (offline, 108 vanilla bodies).** No §4356 byte
   tracks §4414. Five cloths carry it in one LOD and not the other under byte-identical §4356. The
   agreement that does hold: `MeshMappingsCount` (byte 24) = the number of §4374 mapping groups,
   108 of 108. `clothbind.py bind` never changes the group count and refuses to write a body where
   the two disagree. Whether the *runtime* minds a disagreement is still untested; no vanilla body
   has one.
9. **Reconcile the raw-block contradiction:** on 2026-07-01 raw-block `.data` staged into
   `DataPC.forge` and the game *booted*, yet 07-02 proved raw blocks hang. *(2026-11-30: vanilla
   containers hold raw blocks themselves, so raw blocks per se aren't refused; 07-02's result is
   suspect since 2026-10-09 (fourth). Untested.)* Either the 07-01 edit
   never loaded (shadowed) or raw tolerance is contextual — bears on trusting any "edit confirmed
   in forge" check.
10. **BuildTable side of binding:** ~~which property/node a BuildTable uses to reference a cloth~~
    **ANSWERED 2026-09-16 (evening):** a `SoftBody`-typed Handle row component pointing at the
    `.Cloth`, in the same row as the `GraphicObject` Handle for the mesh it simulates (Walker coat
    sub-table: SoftBody @7 + GraphicObject @8; trench coats: @5 + @1). Still open: whether the render
    mesh must carry `IsGeneratedFromCloth` + a matching `ClothEditorDataClothID`.
11. **Test in a fresh `_patch_02` forge instead of repacking `_patch_01`** (a lead from the
    [2026-10-04 entry](research-log.md#entry--2026-10-04--how-grbexe-finds-forges-patch-slots-are-a-wildcard-any-number-and-a-higher-number-wins)).
    GRB.exe mounts every `*_patch_<N>*.forge` beside its base and ranks it by N, so a `_patch_02`
    should outrank every `_patch_01` (read from the loader of SylG5's pre-update exe,
    `ChangeList:7793716`. SylDesk's post-update exe reports the same ChangeList and a 2023-09-11 link
    date, read live on 2026-12-03 ([`notes-harness-memory.md`](notes-harness-memory.md)), so the
    2026-10-08 update evidently kept the exe). ATK's author
    reports a working Resources `_patch_02` in which only the MetaFile's CL values had to differ;
    another modder's renamed copy, with the MetaFile unedited, hung. **Untested here whether the
    game loads one.** If it does, a test lives in a forge of its own, so taking it out becomes
    deleting one file, and `_patch_01` and its unpack folder never change. *(Inferred.)* The cheapest
    probe the entry names: a tiny `DataPC_Resources_patch_02.forge` holding one visible texture
    override, its GMF copied from `Resources_patch_01` and a matching 145, watched with Process
    Monitor. Needs the maintainer's go-ahead.

---

## Don't repeat

**On reading containers (added 2026-09-16):**

- **Don't quote a count from a walk that stopped early.** A container walk is complete only when it
  ends on the files block's last byte, and the metadata block's `u16` count is a free second check.
  The DB's "50,098 records, landing exactly on the end" was a 16.5 MB prefix of 56.8 MB, written up
  without that check being run.
- **Don't credit a byte-pattern hit to the nearest string or to the container's name.** Walk the
  container and name the resource that holds the bytes. "An `EntityBuilder` assigns skeletons" and
  "the precedents sit under `PLAYER_SkelAddons`" both came from that shortcut.
- **Don't treat a forge-entry sweep as a resource census.** A forge entry is a container named after
  its first resource. Nested resources are the normal case: 89.5 % of GRB's 3.9 M resources, and
  1,785 of its 1,852 resource types never come first (census, 2026-09-16). A sweep of entry names or
  extensions cannot see them. That is how "GRB ships no `LiteRagdoll`" and "no combat animations"
  got written. *(Per container the median is 1 resource and the mean 9.5; the "about 2.5" once
  quoted here does not hold install-wide.)*
- **Don't read an unsigned container as vanilla.** ATK's trailer marks what ATK wrote; the GRB Mod
  Manager writes containers without it, and most of SylG5's mods went in that way. In
  `DataPC_patch_01`, 2,140 of the 2,349 mod-changed resources sit in unsigned containers (2026-09-20).

**On repacking (added 2026-09-23):**

- **Don't count ATK's `Backups\` as a restore point.** With `AddDateToBackups` off — the shipped
  default — ATK backs a forge or `.data` up only when no backup exists yet, so on a modded install it
  holds the pristine original forever. Restoring it wipes every mod. Copy the live file yourself.
- **Don't repack a folder you haven't checked against the live container.** ATK rebuilds from the
  folder; anything written to the container since the unpack is silently reverted.
  `db_patch.py --sync` answers it for the DB container in half a minute; the same replay would work
  for any container. For a forge's own unpack folder, `forge_inspect.py <forge> --folder <dir>` is
  the byte check (added 2026-11-30). On SylDesk, ATK's `Backups\` copy is from *before* the
  2026-10-08 update, so restoring it rolls the game back as well.

**On the cloth work:**

- Don't test parameter tuning as the goal.
- ⛔ **Don't try to open ATK's cloth gate** by appending GRB to `SoftBody.SupportedGames`, at
  runtime or by patching the assembly. Tried 2026-09-08: it yields garbage, not cloth, and would
  do the same in the GUI. The gate is load-bearing because the two formats are unrelated.
- Don't conclude "params inert" without a shadow-free (confirmed-loaded) test. 44/56 cloths are
  duplicated across `DataPC.forge` **and** a WorldMap base forge — editing only the `DataPC` copy
  proves nothing.
- After any repack, **check it landed:** `forge_inspect.py <forge> --folder <dir>` reports IN SYNC
  against the folder you packed, and the forge hash changed. ATK packs every whitelisted top-level
  file, new numbers included (2026-11-30, third; `90001`/`90002` are leading numbers, not IDs, and
  `34793`/`34800` are positions in base `DataPC.forge`). The kilt cloths go in as new entries with
  their prefetch records.

**On the tutorial work:**

- Don't judge a practitioner's claim false on engine reasoning alone. The "renumber to 1" call was
  initially marked simply false; the engine reasoning was right but answered the wrong claim —
  SamiPuma meant filesystem overwrite in the unpacked working folder, not resource override.
  **Find out which layer someone is talking about before grading them.**
- Don't smooth over contradictions between practitioners. Where they disagree, or a fix worked
  without a known mechanism, that *is* the finding.
- Don't test a hex item swap by looking at it. A swap changes an item's **function but not its
  item-wheel icon** — test by *using* the item.
- Don't conclude a tutorial doesn't exist because `#mod-tutorials` lacks it. spncryn's BuildTable
  tutorial sat in `#help-with-mods` for 22 months while this KB called it "not yet found". Search
  the **guild** for a word from it.
- Don't wait for the bridge to list forum threads: it can't (`discord_threads` is unbuilt), and
  titles show only for cached threads. Find openers by search; a thread's ID is its opener's ID.
  Procedure: `reference/community-tutorials.md`, step 0.
- Don't grade a BuildTable "rule" by whether ATK compiles it. ATK's compiler checks almost nothing:
  duplicate index within one row, a row `ID`, list types. Field rules like "a row needs a column"
  are about the engine, and jur3uk's reticle fix is a working counter-example.
- Don't edit one localization container and assume you're done. English (US) is split across
  **seven**, items may appear in more than one, and a partial edit silently fails. And `&` must be
  `&amp;` — a raw ampersand corrupts the file.

---

## Provenance

The dated callouts that used to open this file, moved here on 2026-12-01 with their text unchanged.
Each also has a research-log entry. Inside them, "above" and "below" mean their old place, between
*Start here* and the lane table; the lanes, STEP 1 and lane 2B step 2 they point to all sit above
this section now. The file's own history comes first.

*Rewritten 2026-08-09; lane 3 added 2026-08-24; refreshed 2026-09-09 to fold in the 2026-09-08
round trip; **refreshed again 2026-09-16** — lane 4 (the gameplay/AI database) written down, lane
2B's container blocker closed, and the claims a one-byte walker bug had propped up struck. The
2026-07-03 version described only the cloth-rebind investigation, which has been parked since
2026-07-09 while later sessions went somewhere else entirely. Every lane is written down now, so
none of them gets lost again.*

> **🧊 New (2026-08-31): Blender is scriptable from the command line, and there is now a bridge
> for it** — [`tools/blender/`](../tools/blender/README.md). `doctor`, `selftest`, `inspect`,
> `transfer-weights`, `run`. Blender 5.2.1 LTS lives at
> `D:\SteamLibrary\steamapps\common\Blender` (SylG5; on SylDesk `G:\…`). **This is lane-2B tooling**: a scripted, checkable
> weight transfer is the Blender-side half of the bone-physics route. ~~The selftest passes on
> synthetic data; **no real GRB mesh has been through it yet** — that is the next cheap
> experiment.~~ **SUPERSEDED 2026-09-08** — the Walker coat has since been through the whole
> bridge, twice; see the 2026-09-08 callout below. The selftest still passes, 7/7.

> **⚙️ New (2026-09-01): ATK's format engine is CALLABLE from Python** —
> [`tools/atk_bridge.py`](../tools/atk_bridge.py). The 2026-08-31 finding said the types were
> *reflectable* and honestly flagged that nothing had been invoked. Now they have: ATK's own mesh
> reader runs headless and **agrees with this repo's independent parser** on the Walker coat
> (1816/3263 and 956/1631). Four gates, all silent when wrong — `Libs\` needs an `AssemblyResolve`
> handler, `DataStorage.GlobalScimitarClassReader` must be populated before anything is constructed,
> `Mesh.Read` swallows its own exceptions into a plausible-looking half-built object, and
> `DataStorage.ActiveGame` silently reads as `BlackFlag` until something sets it *(4th found
> 2026-09-09; `arm()` now handles it)*. **Three more are loud rather than silent, and all three
> are WPF** — `MeshFromGLTF` shows a modal dialog for a GLB with no colours/UVs; `ToXml` needs an
> **STA thread**; and `GameFileList` offers to *download* its file list unless
> `Lists/<Game>.gfl` resolves from the **working directory**. `import_gltf` and `export_xml`
> handle all three *(found 2026-09-09)*.
> ~~⚠️ **`Failed` is not a success signal** (ATK wants one byte past the payload)~~ **RESOLVED
> 2026-09-16 — that byte was our container slicer cutting off the payload's last byte; sliced
> correctly, `Failed` is False with no pad.** The bridge still deliberately never touches `DataFile`
> — its `Deserialize` writes to your install.
> ⚠️ **It also corrected a fact this KB carried as VERIFIED since 2026-07-01:** GRB garment meshes
> are **four-influence**, not two-bone. That matters directly to lane 2B's weight transfer.

> **🧵 New (2026-09-01): the lane-2B pre-flight check exists** —
> [`tools/rebind_check.py`](../tools/rebind_check.py). Point it at a physics-carrying skeleton and
> your candidate GLB and it answers *does the new mesh's weight painting reach the bones Reflex3
> actually drives?*, plus influences/coverage/UVs/vertex-colours. **It is the first thing here that
> needs ATK and this repo's own decoders at once** — ATK reads meshes but is gated out of Reflex3;
> `reflex3.py` reads Reflex3 but knows nothing about meshes.
> **Do this before any in-game test**, then spend the launch. ~~Tested on five inputs including
> the real Blender transfer output; **no real GRB garment has been through it**, because that
> still needs an ATK GLB export.~~ **SUPERSEDED the same day** — the ATK export got automated
> and a real garment went through it, which found two bugs, one of them a **false FAIL on
> known-good input**. ⚠️ **Scope it with `--donor`.** Unscoped, it checks your mesh against *every*
> bone the rig drives — hair, straps, other garments' bones — and fails a garment that is
> correct.

> **🔁 New (2026-09-08): the round trip RUNS, and ATK's cloth gate is dead as a route.** Three
> things landed, and one of them closes a lead rather than opening one.
>
> 1. **`AnvilGLTF.FromGLTF` was called for the first time.** One call is the whole import side — it
>    runs `LoadBoneNodes` and `MeshFromGLTF` itself. The Walker coat went out to GLB, came back in,
>    and was diffed against the original: **verts and faces round-trip exactly** (1816/3263). Three
>    deltas — bones **30 → 25** (the importer keeps only bones that carry weight), `VertexStride`
>    and `VertexBuffer` still `0` (the buffer isn't built until write, and `RemapBuffers` does
>    **not** rebuild it), and **`Col4ub` dropped** from the vertex format.
> 2. **⛔ `SoftBody` is the wrong door, and the gate is LOAD-BEARING.** `SoftBody` *is* ATK's cloth
>    class, and GRB is absent from its `SupportedGames` — but appending GRB at runtime does not
>    open it, it produces **garbage**: `Read` takes the leading `int32` as a state count, gets
>    **257**, and runs off the end of a 436 KB file. AC-era `SoftBody` is a list of `ObjectPtr`
>    states; GRB cloth is a `ClothPackage` of section streams. **Don't spend time patching that
>    list**, at runtime or in the assembly. What survives is the **72 ungated
>    `Physics.MotionCloth.*` types**, which [`tools/motioncloth.py`](../tools/motioncloth.py)
>    already reads independently.
> 3. **The mesh write-back loses a colour channel.** ~~`AnvilGLTF.MeshFromGLTF` rebuilds a
>    vertex with `ColorCount` **2** where the original had **3**; find why, and the write-back is
>    faithful.~~ **ANSWERED 2026-09-09, and it is worse than a colour channel — see the callout
>    below.**
>
> ⚠️ **Two numbers `inspect` reports are upper bounds, not measurements.** ATK's writer emits all
> five UV and all five colour channels unconditionally, padding the absent ones. The Walker coat's
> GLB carries five of each; the **mesh** holds `UVCount = 1`, `ColorCount = 3`. Both are true.
>
> ⚠️ **The phantom `Icosphere` is Blender's doing**, not the file's — its glTF importer
> synthesises a bone-display mesh for every skinned GLB. `inspect` filters it as of 2026-09-08;
> before that it raised a spurious *"no vertex colors"* warning on **every rigged GRB garment**,
> i.e. on exactly the files it exists to validate.
>
> 🖥️ **Blender is drivable live now**, not just headless: the official Blender Lab MCP add-on
> (`bl_ext.lab_blender_org.mcp`) is installed alongside this repo's `grb_blender_addon`. The
> Claude-side server was always running — the Blender-side add-on was the missing half, which is
> why `localhost:9876` was closed.

> **🎯 New (2026-09-09): the write-back does not reconstruct a vertex format — it NORMALISES
> one.** This answers yesterday's blocker and replaces it with a sharper rule.
>
> - **The dropped colour was an unset global.** `DataStorage.ActiveGame` is a `public static Game`
>   with **no initialiser**, and the sentinel `Game.Null` is **-1** — so unset it reads as
>   `(Game)0` = **`BlackFlag`**. Only ATK's GUI ever assigns it (`MainWindow`, `GameSelector`);
>   **68 files read it**. `MeshFromGLTF` is one, and its Black Flag branch carries
>   `if (Joints.Count != 0) Vertices[0].Color2 = null;` — which fires on every skinned GRB
>   garment. **Fixed:** [`atk_bridge.py`](../tools/atk_bridge.py)'s `arm()` now sets it. Treat this
>   as a **fifth silent gate** alongside the four already in that module's docstring.
> - **⚠️ But do NOT read the round trip as a reconstruction.** With the game set, *every* skinned
>   GRB mesh comes back as **`ColorCount 3, UVCount 4`** regardless of what went in — measured on
>   four garments. Most GRB garments already sit at (3, 4), so the round trip *looks* lossless;
>   the Walker coat, at (3, **1**), is the one that exposed it. Symmetric with the export, which
>   pads all five channels unconditionally: **nothing in the GLB distinguishes a real channel from
>   a pad.**
> - **⚠️ A second wrong-game trap sits on the write path.** `MeshFromGLTF` builds its Mesh with
>   `ScimitarClassReader.New(Game.BlackFlag, …)` and **never assigns `mesh.Version`**, while
>   `Mesh.WriteToFile` switches on `base.Version` in ten places. A re-imported mesh claims to be a
>   Black Flag mesh whatever the active game is. It is settable; set it.
> - **✅ Three corrections reproduce the Walker coat exactly** — `ActiveGame = GRB`,
>   `mesh.Version = GRB`, and clear the padded `TEXCOORD_1..4` on vertex zero: format
>   `…_Tex2s_Joint4_Col4ub`, game id 1, **stride 36**, identical to what is stored on disk.
>   Note the middle step *widens* the stride to 48 before the trim brings it back — fixing the
>   game alone lands **further** from the truth than the bug did.
>
> - **🛠️ There is now a tool for this.** `python atk_bridge.py <donor.data> --import new.glb`
>   runs the import, applies all three corrections and tells you whether the file would get the
>   donor's exact format and stride; exit 2 when it would not. It also survives a **sixth gate**
>   the other tools never hit — `MeshFromGLTF` opens a **WPF modal dialog** for a GLB with no
>   vertex colours or UVs, which kills a headless import outright. **Run this before any
>   write-back.**
>
> **The rule to carry forward: take the target vertex format from the donor `.data`, never from
> the round trip.** ⚠️ Still unwritten and unloaded — the format agrees with the original as
> computed by ATK's own write path; no bytes were produced and nothing was tested in game.
>
> Incidental: `RemapBuffers` rebuilds the vertex list from face traversal, so vertices no face
> references are dropped (`Tsec_Madera_Coat_LOD0`: 12,502 → 12,498). A vertex-count check alone
> will flag that as a loss; it isn't one.

> **✅ New (2026-09-17): the lane-2B EDIT is proven on paper, and the donor rig has a shortlist.**
> Two things landed, both read-only, neither needing the game.
>
> 1. **ATK's XML round trip is byte-exact on BuildTables.** `XmlUtils.CompileXml(Stream) → byte[]`
>    is an in-memory XML→binary compiler with **no output path**, so the whole edit path runs
>    headless with nothing on disk to overwrite. **2,443 of 2,444** BuildTables in
>    `TEAMMATE_Template` export and recompile byte-identical — so row-component `Index` values do
>    survive, and the *"binary `BuildRow.Write` writes every Index as 0"* worry does not apply here.
>    A rig repoint changes only that handle's bytes; **adding** a `Skeleton` Handle costs exactly
>    **+25 B** — a component-count bump plus one 25-byte component, which confirms the row-component
>    layout from the *write* side — and the result reads back through ATK with `Failed=False`.
>    ⚠️ One table in 2,444 is lossy: a row component that **embeds an object** (`Type 0x150000`) is
>    exported as an empty `<BaseObjectPtr />` and loses its payload. `Skeleton`, `GraphicObject` and
>    `SoftBody` assignments are all `Handle` (`0x120000`) and unaffected. Round-trip an unfamiliar
>    table unmodified before editing it.
>    ⚠️ `Directory.SetCurrentDirectory` moves the **process** CWD — a relative `open(…, "w")` during
>    an `export_xml`/`prime_filelist` window writes into your **ATK install**.
>
> 2. **117 of 148 physics rigs really do drive a mesh** — [`tools/rig_census.py`](../tools/rig_census.py),
>    47 s over `TEAMMATE_Template` + `PLAYER_Template`. The 2026-09-16 evening conclusion rested on
>    five rigs checked by hand; all 148 have now been checked, and it **softens**: no vanilla flowing
>    *coat* moves on bones, but `Addon_body_samFisher` drives a **torso garment** with 22 constrained
>    bones and zero weight on parents. *(2026-11-29: 22 record heads, 7 weighted, no chain, no type
>    21 — a back-of-torso deformation rig; see the "Sharpened" note under the lane table.)* The shortlist is in lane 2B step 2 below.
>    ⚠️ It also generalises the trench trap: three more rigs are assigned to garments that carry
>    **no** weight on their driven bones. **Assignment ≠ motion; weight painting is the real
>    assignment.**
>
> ⚠️ Still arithmetic, not evidence: nothing was written, nothing was repacked, nothing was loaded.

> **🧶 New (2026-09-18): the cloth wrap is DECODED, and vanilla ships a rebind.** Lane 2A had been
> parked since July on two static blockers — the wrap record's "6-u16 weight encoding" and which render
> vertex each record belongs to. Both are closed, and without a game launch.
>
> - **A record is twelve quantized bytes:** `(u, v, h)` on a sim triangle for each of **position,
>   normal, tangent and binormal**, weights `(u, v, 1−u−v)`, height along the cage's vertex normals.
>   The table in front of the records is per render vertex (`0xFFFF` = skinned only), and records are
>   in render-vertex order.
> - **Proven against the game's own meshes:** it rebuilds the real render mesh from the cage to a
>   median of **0.45 mm** across **87 cloth LODs / 489,472 vertices**. Every structural rule holds on
>   **all 156** bodies, and 1,716/1,716 block↔body cross-checks pass. Tool:
>   [`tools/clothmap.py`](../tools/clothmap.py).
> - **ATK's "22 unmodelled sections" were this all along.** §4403–4410 are quantization headers plus
>   SIMD copies of the wrap's tangent/binormal bytes; §4374–4380/4386 hold one group **per mesh
>   mapping**, which answers why `MeshMappingsCount` exceeds the §4395 slots.
> - **⭐ Kropotkine's trench coat is Blake's cloth, rebound.** The cage is byte-identical, and the
>   mapping is regenerated for Kropotkine's mesh. Ubisoft did Sami's operation in shipped content.
>
> **Next, still no launch:** ~~write the encoder (new mesh + donor cage → mapping block + body sections),
> then validate it by re-encoding vanilla~~ **Done 2026-11-29** (`clothbind.py`; see the 2026-11-29 callout): Walker, Blake and Bodark from their own meshes, compared
> with the shipped bytes and geometry. Only then spend the launch — STEP 1 below is still the gate on
> whether the game accepts a cloth we wrote.

> **🧩 New (2026-09-20): the Reflex3 physics record is fully decoded, and a rig has a recipe.**
> A self-delimiting parse of all 204 distinct blobs replaced the August scan, whose "204 of 205
> exact" test was vacuous. The physics record is `BoneInfo (5 matrices) | 5 gated limit slots
> (slide X/Y/Z in metres, two swing axes in radians) | 9 floats`; the floats read as mass\*,
> spring\*, slide damping\*, `p3`, gravity 9.8, gravity factor\*, wind factor\*, 0, 0 (\* inferred).
> The matrices are the bone's local bind (twice), the **parent's character-space frame** — a 90°
> turn plus 0.964 m over the male body rig, exact for five rigs — and the swing rest frame (twice).
> Bones can be referenced **by name string** (`Spine2`, `T_BackPack`); type 9's second byte is a
> count; types 8 and 11 were hiding in the old tails; the scarf and NVG straps use a different
> physics type (24). Hair strand, ponytail, kilt, backpack and trench recipes are tabulated in
> [`reference/reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md) with an inferred
> poncho recipe. Still open: `p3`, the type-9 body, whether the runtime reads the baked matrices.
> **Nothing was written or launched.**

> **🧱 New (2026-09-20, second): the wall is one step wide.** A content-hash diff of the live forges
> against SylG5's pristine copies shows what the game already loads from other people's mods (SylG5's
> install; on SylDesk the 2026-10-08 update reset the patch forges):
> 37 resource types added or modified — among them **124 backpack rigs overridden by vanilla ID with
> two bones moved and their 19–62 KB Reflex3 blobs intact** (*Sling Positions*), 65 weapon and
> holster rigs as edited copies under new IDs, the three holster rigs with the holster bone
> re-parented to `Hips`, twenty AI-database record types modified in place, and this repo's own
> eleven July test cloths still live in base `DataPC.forge` with the game booting on them. **Zero
> installed mods change a Reflex3 blob** *(2026-10-07: a published `grbmod`, SCUBA CoD, ships an edited
> blob; community evidence, untested here)*. So for lane 2B everything is proven by proxy except one thing: a blob
> the game did not compile. The generator's first test should change one swing limit in one rig the
> install already overrides, and nothing else. Also: the GRB Mod Manager writes containers *without*
> ATK's trailer, so unsigned no longer means vanilla.
> [`reference/install-edit-classes.md`](../reference/install-edit-classes.md).

> **🧷 New (2026-09-20, third): the writer exists.** `tools/reflex3_write.py` re-emits every one of
> the install's 204 blobs byte-exact, edits swing/slide limits and the nine parameters by bone,
> generates a physics-only blob from a JSON spec (regenerating the kilt and Casper hair from their
> own fields reproduces every matrix to the float), and splices the result into the skeleton's
> `.data` with both container blocks rebuilt and verified. The game is never touched. The first
> write test — one swing limit in the Hill backpack rig SylG5's install already overrides — is one
> command in lane 2B step 2 below.

> **🦴 New (2026-09-21): skeleton authoring works, judged by ATK itself.** `tools/skeleton_bones.py`
> appends bones to a GRB skeleton from a JSON spec (name, parent, local position). ATK cannot make a
> skeleton from a Blender glTF, but its reader accepts ours and its writer re-serialises the result
> **byte for byte** — on the kilt with an anchor and four 10 cm links added, and again after
> `reflex3_write.py --generate` put four physics records on the chain. `ChildrenCount` is the subtree
> size, not the direct-child count. The holster mods keep vanilla skeleton keys after re-parenting a
> bone, so the keys are not checked against the hierarchy. **Everything a poncho rig needs can now be
> written from one spec; nothing has been launched.**

> **🔀 Reconciled (2026-09-22): the five callouts dated 2026-09-17 to 2026-09-20 above come from two
> parallel lines.** SylDesk wrote the 2026-09-17 and 2026-09-18 ones, and SylG5 the three dated
> 2026-09-20. Both started from the 2026-09-16 state, and neither saw the other. Where they meet:
>
> - **The census holds on the new parser.** Re-run on the 2026-09-20 `reflex3.py`, it still finds
>   148 rigs, split 117 / 22 / 9, over 694 pairs. Eleven rigs' own counts moved, because the August
>   scan had invented two records and hidden the type-8/11 ones. See the 2026-09-22 research-log
>   entry.
> - **Compare the poncho recipe against `Addon_body_samFisher` before generating one from nothing.**
>   It is the census's vanilla garment body on bones (22 constrained bones, 0 weight on parents), and
>   the 2026-09-20 recipe was drafted without it. **DONE 2026-11-29:** no chain, no type 21; it gave
>   the poncho a donor and a painting rule, not numbers.
> - **The 2026-09-17 "nothing was loaded" is superseded** by 2026-09-20 (second): edited skeletons
>   carrying physics blobs already load. What remains is a blob the game did not compile, and the
>   first write test in lane 2B step 2 isolates exactly that.

> **🎛️ New (2026-09-23): lane 4's first write test is staged, and a repack is now predictable.**
> `tools/db_patch.py` replays ATK's container repack against the live forge (`--sync`), lists a
> record's handles (`--record`), makes one type-checked repoint (`--repoint`) and diffs containers
> after each repack (`--compare`). On SylG5 the DB unpack folder reproduces all 61,446 live records,
> and with the edit in, a repack changes exactly one: MK1 riflemen get `Miter_Omniscience`. Steps in
> lane 4 step 2. *(Those SylG5 steps were retired 2026-11-30; step 2 now holds the SylDesk restage.)* ⚠️ **Found on the way: ATK's automatic backups never refresh** (`AddDateToBackups`
> off, the shipped default) — `Backups\` holds the oldest copy ATK made (SylG5: the 2023 originals;
> SylDesk: a 2025-10-20 pre-update copy), and restoring it wipes every mod. Back up the live forge yourself, every time.

> **🔀 Reconciled again (2026-10-03): the 2026-09-21, 09-22 (crowdfund) and 09-23 callouts were a
> second parallel line.** SylG5 wrote them from the 2026-09-20 state, without the SylDesk merge just
> above, which had been pushed that morning. They are rebased onto it, and every entry is kept in
> date order. On the merged tree, `reflex3_write.py --selftest` is 204 of 204 byte-exact and every
> tool compiles and imports. SylDesk's `reflex3.py` change is a refactor (`load_blob` split around
> `blob_from_files`), and nothing the skeleton tool imports moved. **Not re-run:**
> `skeleton_bones.py`'s ATK byte-for-byte check and `db_patch.py --sync`. *(Both re-run since:
> 2026-11-29 (second) and 2026-11-30 (second).)* **Now possible:**
> `db_patch.py`'s private forge-entry reader can give way to `forge_inspect.forge_entries`, which
> arrived with the merge.

> **🦙 New (2026-10-08): Wildlands is a second cloth corpus, and it has ponchos.** GRW is installed on
> SylDesk at `D:\SteamLibrary\steamapps\common\Wildlands` (vanilla). It uses the same forge (v27),
> and its containers are LZO with `uint16` block info. ATK has no GRW. **Its 378 cloths include two
> ponchos** (`Cloth_UNP_ElYayo_Poncho`, `Cloth_bol_E_PonchoPlastic`). `motioncloth.py` round-trips
> them byte for byte, and their section types are a strict subset of GRB's: 54 shared, 32 GRB-only,
> the GRB-only ones being the whole quantized wrap among them. GRW stores the wrap as float
> `SoftBodyVertexMapping` objects (ATK's Unity/Syndicate layout), so a GRW poncho comes with its
> binding already computed. That makes it lane 2A's encoder input *and* a test oracle. **No
> Reflex3 in any of 7,444 GRW skeletons**, so lane 2B gains nothing. Read-only; nothing written or
> launched. See the 2026-10-08 research-log entry.
>
> **Same day, later: the tools read Wildlands, and the mapping is proven.** `data_inspect.py`
> decodes LZO containers and reads entries straight from a forge (`--forge`, `--extract`), and the
> cloth tools follow. **`grw_mesh.py`** reads Wildlands meshes without ATK and writes OBJ.
> `clothmap.py` decodes the Wildlands mapping (height + weights `(1−u−v, u, v)`) and rebuilds five
> garments' meshes from their cages to **0.12–0.45 mm** median; a shuffled-pairing null scores
> 452 mm. **⭐ Wildlands' plastic poncho runs on the ghillie top's cage, byte-identical, with a
> mapping for the poncho's own mesh:** a vanilla poncho rebind. **Next:** the encoder (mesh + cage →
> mapping), validated by regenerating these Wildlands mappings from geometry, and then GRB's
> quantized form. **Done 2026-11-29** (`clothbind.py`). See the 2026-10-08 (third) entry; the (second) entry compares the two worlds.
>
> **🧱 2026-10-09 (later): THE WALL MOVED, and our own writer had been building it.** The first
> in-game tests of the day froze GRB at its splash. A control proved why: `reflex3_write` and
> `clothwrap` wrote `0` in a container header field where Ubisoft writes `32768`. With that one
> constant fixed, a 110 MB container **rebuilt by our tools loaded into a live world**, the first
> time anything this repo wrote has run in game. **Every container written before the fix carried
> the bug, July's staged STEP 1 cloths included; rebuild them before testing.** July's "a
> single-patch cloth override hangs the load" is now better explained by this bug than by the
> forge shadow. See the 2026-10-09 (fourth) research-log entry.
>
> **🗺️ 2026-10-10: the start-world switch, tested.** Entry 0x800's first field set to
> `GRN_GhostRoom` (header-fixed container): GRB's boot load stalls at **34 %**, before the main
> menu. With `TGT_WorldMap` in the same field, it reaches the menu and loads Auroa. So the field
> drives the boot world; ~~the Ghost Room is a stub with nothing to load~~ *(corrected the same day:
> it is a small real world, so "nothing to stream" doesn't explain the stall, and it is not the menu
> scene; 2026-10-10 (third))*. Next for the map question:
> a world that *can* load. See the 2026-10-10 entry.
>
> **🗺️ 2026-10-09: what loads `TGT_WorldMap`.** Entry **0x800** `Game Bootstrap Settings`
> (`GameBootstrap`, in `DataPC` and its patch) names the start world in its first field and keeps a
> name→World registry. Wildlands' 0x800 has the same shape, pointing at `GRN_WorldMap`. Both exes
> also hardcode the IDs in one constructor. Cheapest in-game test, when the maintainer wants it:
> repoint that first field at `GRN_GhostRoom` and see where the game starts. **Done 2026-10-09/10**
> (the note above). See the 2026-10-09 entries.

> **🧥 New (2026-11-29): the poncho rig exists as files, and samFisher was not what we thought.**
> Lane 2B, on SylDesk, read-only on the game. Nothing was launched.
>
> - **The comparison the 2026-09-22 reconciliation asked for is done.** `Addon_body_samFisher` has
>   **no type-21 record**. It is seven back-of-torso units: a type-19 driver that follows a blend of
>   the spine, a type-7 aim helper and a type-24 ball joint with its cone off. Only the seven ball
>   joints carry weight (the census's 5,105). It has no chains and no 9.8 anywhere. So it lends the
>   poncho a **donor and a painting rule, not numbers**. The limits stay the hair's.
>   [`reflex3-chain-templates.md`](../reference/reflex3-chain-templates.md), Template 8 and *The
>   poncho rig*.
> - **The rig is generated.** Six four-link strands under `Spine2` (30 bones, 24 type-21 records)
>   go into a copy of `Addon_body_samFisher` beside its own 22 records, which are kept byte for byte
>   (`reflex3_write.py --append`, new). **ATK's reader accepts it, and ATK's writer re-emits it byte
>   for byte**, as it does the vanilla rig. A placeholder poncho is weighted to the chain in Blender:
>   `rebind_check --spec` passes 24 of 24 bones (new flag), and ATK's importer would write the
>   donor top's own vertex format. [`examples/poncho-rig/`](../examples/poncho-rig/README.md).
> - **⚠️ SylDesk's live DataPC, Resources and Bootstrap patch forges are post-update vanilla**
>   (2026-10-08); its MaungaNui patch still carries lane 6's W7. The Resources patch
>   holds no skeletons, so the "124 rigs overridden by ID" proof is SylG5's install. The Resources
>   unpack folder is stale.
> - **Fixed on the way:** `rebind_check --donor` read joints at fixed bytes 24/28, which is wrong for
>   any stride-48 donor.
> - **Next, at the keyboard:** Hill → R1 → R2, in lane 2B step 2 below. Files staged in
>   `D:\GRB_Backups\2026-11-29_poncho-rig\`. See the 2026-11-29 (second) research-log entry.

> **🪡 New (2026-11-29): the mapping ENCODER exists, and it reproduces Ubisoft's own rebind.**
> [`tools/clothbind.py`](../tools/clothbind.py) is `clothmap.py` in reverse. It binds a render mesh
> to a donor cloth's cage and writes the mapping block, every MotionBody section that repeats it,
> and the LOD's VisualMesh handle. **Verified, offline, against vanilla:**
>
> - **Ubisoft's Bodark rebind, regenerated from Blake's cloth.** Given Kropotkine's mesh and Ubisoft's
>   bound set, the table, §4414, the cage and the VisualMesh ID come out identical, and 99.38 % of
>   triangles match. Ours rebuilds his mesh to 0.23 mm median (max 0.73), theirs to 0.42 (max 13.3).
> - **The whole extracted GRB corpus re-encoded from its own meshes** (114 LODs): every result
>   re-reads cleanly and matches the shipped structure field for field. The triangle matches Ubisoft's
>   on 98.8 % of records (the rest are ties). Positions rebuild to 0.33 mm (median of medians)
>   against the shipped 0.44, and directions to 0.35–0.47° against 2.7–3.8°. The bytes themselves can't
>   match, because Ubisoft's values aren't an exact inverse of the mesh they shipped.
> - **Wildlands regenerated too:** the plastic poncho on the ghillie top's cage gets 99.64 % of
>   Ubisoft's triangles (untied vertices) and rebuilds exactly, and so do two capes, two plates, the
>   El Yayo poncho, Carter Reeds' coat, the ghillie top and a skirt.
> - **Decoded on the way:** §4389–4393 are each mapping group's own records (position, normal,
>   triangle index), §4414 is the per-record render index, and the LOD↔LOD groups rebuild the other
>   cage to 0.25 mm. The binormal's sign always follows `T × N` (114/114 LODs), so the mapping drops UV
>   handedness. Each LOD tail holds the render mesh's ID, and a rebind changes it.
>
> **Not verified:** that GRB loads any of it (STEP 1 below, still the gate), and the bound set, which
> is an authoring choice no rule recovers (`--bind near:0.03|all|mesh|donor`). ~~**Not built:**
> putting a `.Cloth` whose length changed back into a `.data`.~~ **Built 2026-11-30:**
> `clothwrap.py --pack`.
>
> ~~⚠️ **This blocks STEP 1 as written:** `clothwrap.py`'s `.data` writer aborts on *every* input~~
> **✅ Unblocked 2026-11-30 — see the 🧪 callout below.** All three steps of the old list are done
> or staged: the writer is fixed, STEP 1 is rebuilt, and the kilt re-encode is staged as E1.
>
> See the 2026-11-29 (third) research-log entry.

> **🎯 New (2026-11-30): lane 4's first write test is restaged for SylDesk, and is one ATK unpack
> from running.** The 2026-09-23 staging was for SylG5's modded install. SylDesk's live
> `DataPC_patch_01.forge` is the post-2026-10-08-update vanilla file (byte-identical to the
> 2026-10-09 backup). Its forge-level unpack folder still matches it entry for entry. The DB container
> inside was never unpacked. The edit is built from the live container, is the same 5 bytes at @75,
> and is staged with checksums in `D:\GRB_Backups\2026-11-30_lane4-omniscience\`. `--compare` predicts
> exactly one changed record. New checks for the run: `forge_inspect.py --folder` (is ATK's forge
> folder still the forge?) and `db_patch.py --compare` with a folder on one side (what a container
> repack will do, before running it). Steps in lane 4 step 2. They start and end on a clean folder,
> because lane 2A's STEP 1 repacks the same forge from it. **Also answered, offline:** what the
> MK1/2/3 tier changes in the data (lane 4 item 3). See the 2026-11-30 (second) research-log entry.

> **🧪 New (2026-11-30): lane 2A unblocked. STEP 1 and the encoder's first in-game test are staged,
> not run.** Files: `D:\GRB_Backups\2026-11-30_lane2a\` (SylDesk). Its `README.md` has the keyboard
> steps, and STEP 1 below has the summary. See the 2026-11-30 (third) research-log entry.
>
> - **The `.data` writer is fixed and byte-exact on vanilla.** It now rebuilds both container blocks,
>   so a cloth can change length, and it compresses the way Ubisoft does: Mermaid SuperFast, a block
>   kept raw unless it shrinks by 10 %. An unchanged vanilla cloth `.data` comes back **identical to
>   the input file**. `clothwrap.py --selftest` passes 361 of 361 cases on 61 vanilla containers.
>   `--pack` puts a `clothbind` `.Cloth` into its donor's container.
> - **Parked lead 8 is answered: no §4356 flag tracks §4414.** `MeshMappingsCount` equals the §4374
>   group count in 108 of 108 bodies, and `bind` now refuses a body where it doesn't.
> - **`--gravity` had edited one of four copies** (§4357 and §4398 sit twice per body). Fixed.
> - **New for the overrides:**
>   - The kilt cloths are in **neither** live patch forge, so the overrides are new entries, and each
>     patch forge needs their prefetch records (staged).
>   - The two base copies differ in two header bytes, so each family gets its own build, as
>     Ubisoft's Bodark override does.
>   - SylDesk's `Extracted\…Bootstrap_Split_patch_01.forge\` is stale and still holds July's broken
>     `90001`/`90002` cloths: move it aside and re-extract before any repack.

> **📍 Where this left us (2026-09-09 — superseded; see *Start here* and the lane table).**
>
> **What now works.** Export a real GRB garment to GLB, move weights in Blender, check the
> result against the rig's physics bones, import it back through ATK, and be told whether the
> file you would write is *structurally identical to the original* — all headless, all scripted,
> all read-only. Four garments have been through it end to end.
>
> **What that is NOT.** Nothing has been written into a `.data`. **No modified mesh and no
> modified skeleton has ever been confirmed to load in GRB** — that wall has not moved since
> July, and every tool built since assumes past it. "ATK's own arithmetic says the bytes would
> match" is a much weaker claim than "the game accepted it", and the gap between them is the
> whole remaining risk. **Moved since:** modded skeletons carrying physics blobs load (SylG5,
> 2026-09-20 second), and a container rebuilt by our tools loaded into a world (2026-10-09/10).
>
> **What to do next.** ~~Lane 2B step 1: get an ATK XML export of `PLAYER_Template`.~~
> **DONE 2026-09-09**, and the answer moved the target: a rig assignment is **not** an
> `EntityBuilder` field at all. `PLAYER_Template` reaches its rigs through a `BuildTable` named
> **`PLAYER_SkelAddons`** (ID `1898138514560`), which it **shares with `TEAMMATE_Template`**.
> ~~The new step 1 is: find where that BuildTable lives.~~ **FOUND, same day.** It is a
> `BuildTable` resource **inside the `TEAMMATE_Template.data` container** — verified in bytes at
> offset 94,195 of the patch copy. ~~**The new blocker is our own code:** `data_inspect.py`
> mis-parses that container, so the resource cannot yet be read or exported. See step 1c below.~~
> **CLOSED 2026-09-16.** The walker was one byte off: it never skipped the FileHeader byte between a
> resource's name and its payload. Fixed from ATK's source, `TEAMMATE_Template` walks to its last
> byte as 2,451 resources (3,963 live), and `PLAYER_SkelAddons` exports to XML headlessly
> (`atk_bridge.py … --xml out.xml --resource PLAYER_SkelAddons`).
>
> **And reading it moved the target again.** `PLAYER_SkelAddons` holds five **player-wide** rigs
> (FakeGun, ENVInfluence, Props, `Regular_Male_Reflex_SklAdd`, a default holster). **A garment's rig
> is assigned from the garment's own build table:** the kilt from `TP_PANT_Kilt` (Index 10), the
> scarf from eight mask/head tables, and Blake's flowing trench coat from
> `Tsec_IanBlake_Trench_Mcloth_MISSION` (Index 4). Two mods installed on SylG5, Bison Belt and Tactical Human
> Set, already assign rigs per item this way, in files that byte-match the live container. The next
> step is lane 2B step 2 below, retargeted.
