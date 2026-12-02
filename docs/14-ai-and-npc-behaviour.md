# 14 — AI and NPC behaviour: the gameplay DB layer

> **Status:** First map of GRB's gameplay-logic layer — 2026-09-16. Everything in §1–§4 was
> **read out of SylG5's live install** (modded, before the 2026-10-08 game update) with
> [`../tools/db_inspect.py`](../tools/db_inspect.py) (written for this pass), and the §5 worked
> example is a byte-level diff of a mod installed on SylG5 against the vanilla records it replaces.
> SylDesk's post-update figures are added where they differ (2026-11-30). Field *semantics* are
> inferred and flagged as such.
> Provenance: [`../meta/research-log.md`](../meta/research-log.md) (2026-09-16 entry).
>
> ⚠️ **Corrected later on 2026-09-16.** The first walk of the container stopped at its first
> unnamed record, so the container totals and the base/patch comparison were counts over a
> prefix. They are corrected below (61,426 records, not 50,098). **Every per-type count in this
> document held up in the full walk.** §9's bytes 38–49 are corrected too. See the research-log
> entry *"The container walker was one byte off"*.

Every other doc in this repo is about *art* — meshes, textures, cloth, item definitions. This
one is about the other half of the game: **how enemies see, hear, think, call for help, and
die.** That layer exists, it is large, it is well-named, and it is barely touched by the
modding scene.

---

## 1. Where gameplay logic actually lives

Not in the item forges. GRB keeps its gameplay database in **one forge entry**:

```
DataPC.forge            / <N>_-_DBContainerEntry_0X104634F921.data     ← base
DataPC_patch_01.forge   / <N>_-_DBContainerEntry_0X104634F921.data     ← patch (override here)
```

That single 13.9 MB entry decompresses to ~57 MB and holds **61,426 records** in base
(308 of them unnamed).

> **Verified (2026-09-16).** `python tools/db_inspect.py <DBContainerEntry…data>` on SylG5's
> base container reports: 61,426 records — 23,914 `DB*`-named, 37,512 other —
> spanning **1,012 distinct DB types** over 830 type ids, and the walk ends exactly on the last
> byte of the block, agreeing with the container's own metadata index. SylDesk's base reads the
> same 61,426 (2026-11-30). SylG5's modded, pre-update patch copy held 61,446 on 2026-09-16; that
> figure belongs to that install only. **SylDesk's post-2026-10-08-update vanilla patch holds
> 61,462** (2026-11-30): against base, 105 changed, 36 added, none removed.

The records are simply this container's **resources**, framed like any other `.data`'s. The layer
stayed invisible to earlier passes of this knowledgebase because, until 2026-09-16,
[`data_inspect.py`](../tools/data_inspect.py) could not read past the first resource of *any*
container — not because the records are hidden or nested.

The 37,512 non-`DB*` records are the same database: spawn descriptors (`TGT_Heavy_Marks1`),
reinforcement waves (`WaveSetting_Hunt_UNI_BA_D01`, 198 of them), entity spawn descriptors
(`…_SpawnEntityDescriptor`, 225), quest and dialogue plumbing, and a long tail of effects
(`GFX_*`, `FX_*`), store and UI records.

### The record format

> **Verified — from ATK's source and from bytes.** The decompressed *files* block is a flat stream of:
>
> ```
> [uint32 typeId][int32 payloadLen][int32 nameLen][name bytes][FileHeader][payload]
> ```
>
> The FileHeader is counted by **neither** length. It is one `0x00` byte for almost every record;
> when that byte is `0x01` an object-block-allocator table follows and the header is `8 + 12N`
> bytes (17 `Animation` records here). Some records have no name at all (`nameLen == 0`). The
> payload starts with the record's own 64-bit ClassID. Record 0 is a `DBContainerEntry` resource;
> the rest are the database. An ATK-unpacked record file is FileHeader + payload — which is why the
> files are one byte longer than the payload.

`typeId` is the **schema**; the name is the **instance**. All 48 `DBNpcHealth_*` records carry
typeId `0xefb394e7` and are each exactly 408 B. 76 type ids are shared by more than one name
prefix — `DBSimpleFightingBehaviour` and `DBDefensiveStrafeBehaviour` are both `0x131086dd`,
`DBCircularSideBehaviour` and `DBAgressiveStrafeBehaviour` are both `0x6e77432e` — so **trust
the id for layout and the name for meaning.**

---

## 2. ATK cannot decode these — and that is the central constraint

> **Verified.** ATK's `AnvilToolkit.dll` exposes 1,245 types. **Zero** of them are `DB*`
> classes; nothing named `RadioCall`, `SpawnNpc`, or similar exists either. 350 classes declare
> a `WriteXml()` (`BuildTable`, `EntityBuilder`, `Cloth`, `Material`, …) — **no DB record type
> is among them.**

So the editable-XML round-trip documented in [`../reference/buildtable-xml.md`](../reference/buildtable-xml.md)
**does not exist for gameplay records**. ATK can still unpack the container into individual
per-record files and repack it — that part works, and installed mods prove it — but the record
bodies are opaque blobs to it.

**Consequence:** AI modding in GRB is a **binary-patching** discipline, not a config-editing
one. That sounds worse than it is, because of the next section.

---

## 3. Why binary patching is tractable here: fixed sizes and the game's own "off" switches

> **Verified.** 777 of the 1,012 DB types have a **single fixed record size** across every
> instance. `DBNpcHealth` is always 408 B; `DBSoldierVisualDetectionConfig` always 525 B;
> `DBSoldierSoundDetectionConfig` always 303 B; `DBSoldierAimingModifierConfig` always 29 B.

Two records of a fixed-size type are therefore **field-aligned**: byte 84 means the same thing
in both. You get the schema without having a schema — diff two variants and the differing
offsets *are* the fields.

Better: Ubisoft shipped **null variants** of most AI configs — `_NoDetection`, `_NoCall`,
`_NoConfidence`, `_NoReactionPack`, `_Civilian_Invincible`. Diffing a live config against its
own null variant lights up the entire tunable surface at once.

`tools/db_inspect.py --diff` on the sound-detection pair does exactly that. This is the tool's own
output, unedited: the two records were extracted with `--grep … --out` from the post-update
vanilla `DataPC_patch_01` container (a backup copy on SylDesk, 61,462 records) on 2026-12-01.

```
$ python db_inspect.py --diff DBSoldierSoundDetectionConfig_Default.bin DBSoldierSoundDetectionConfig_NoDetection.bin
DBSoldierSoundDetectionConfig_Default.bin  vs  DBSoldierSoundDetectionConfig_NoDetection.bin   (303 B / 303 B)
  125 differing bytes (the first 8 are the record's own ClassID)
    @1         -0.01414   ->         -1285
    @24               1   ->             0
    @28               3   ->             0
    @32               8   ->             0
    @36              15   ->             0
    @44               1   ->             0
    @77              50   ->             0
    @81             135   ->             0
    @85             150   ->             0
    @90               4   ->             0
    @98              10   ->             0
    @102             10   ->             0
    @106             10   ->             0
    @110             10   ->             0
    @114             10   ->             0
    @118             10   ->             0
    @122             10   ->             0
    @126             10   ->             0
    @135              1   ->             0
    @139              1   ->             0
    @143              1   ->             0
    @147              1   ->             0
    @151              1   ->             0
    @155              1   ->             0
    @159              1   ->             0
    @167             25   ->             0
    @171             25   ->             0
    @175             25   ->             0
    @179             25   ->             0
    @183             25   ->             0
    @187             25   ->             0
    @191             25   ->             0
    @199            100   ->             0
    @203            100   ->             0
    @207            100   ->             0
    @211            100   ->             0
    @215            100   ->             0
    @219            100   ->             0
    @223            100   ->             0
    @263             10   ->             0
    @267             15   ->             0
    @271             15   ->             0
    @275             15   ->             0
    @279             15   ->             0
    @283             25   ->             0
    @287             50   ->             0
    @291            150   ->             0
    @295             75   ->             0
    @299             25   ->             0
    (49 differing float-plausible fields)
```

Read past `@1`: it falls inside bytes 0–7, the record's own ClassID, so it isn't a field. Every
other value is a clean human-scaled number, and most of them come in **runs**: 10 ×8 at @98–@126,
1 ×7 at @135–@159, 25 ×7 at @167–@191, 100 ×7 at @199–@223, and 15 ×4 at @267–@279 (research log,
2026-09-16, which reported the same 125 bytes from the base container; this page's earlier
condensed block left out the 1 ×7 run and the fields at @44 and @90).

> **Inferred:** these are hearing radii in metres, banded across seven levels (alert states, or
> sound classes), with the 1 ×7 run perhaps an on/off or weight per level. The runs of seven are
> verified; what the seven mean is not. The
> singletons (50 / 135 / 150 at @77–@85, and 10 / 15 / 25 / 50 / 150 / 75 / 25 at @263–@299)
> read like per-sound-type ranges — gunshot, suppressed shot, footstep, body fall.

A first experiment that needs no theory at all: halve every value in the run at @199–@223 and
listen for whether enemies react later.

---

## 4. What is actually in there — the AI subsystem

The full catalogue is in [`../reference/ai-db-records.md`](../reference/ai-db-records.md). The
shape of it:

| Cluster | Types | What it governs |
| --- | --- | --- |
| **Perception** | `DBSoldierVisualDetectionConfig` (9×525 B), `DBSoldierSoundDetectionConfig` (5×303 B), `DBNpcPerceptionConfig` (6×40 B), `DBAISoundDetection` (7×305 B), `DBSoldierDetectorConfig` | Sight cones and ranges, hearing radii, what an NPC is allowed to notice |
| **Reaction & escalation** | `DBAIRadioCallConfig`, `DBAIConfidenceConfig`, `DBAIReactionConfig`, `DBFeedbackAlertStateSettings`, `DBPlayerAlertNotifierConfig`, `DBNPCStateNotifierConfig` | Calling for backup, alert-state transitions, how bold a unit is |
| **Reinforcement** | `DBHunt` (66), `WaveSetting_Hunt_*` (198), `DBSpawnDescList` (39), `TGT_*_Marks*` spawn descriptors (54) | Who shows up, in what waves, at what tier |
| **Fighting** | `DBCustomFightingBehaviour` (149), `DBSimpleFightingBehaviour` (43), `DBStaticFightingBehaviour` (24), `DBAgressiveStrafeBehaviour` (19), `DBDefensiveStrafeBehaviour` (26), `DBCircularSideBehaviour` (54), `DBChargeBehaviour`, `DBFollowTargetFightingBehaviour` | Movement-under-fire patterns — flanking, strafing, charging |
| **Tactics** | `DBAIAssaultConfig` (17×63 B), `DBAICoverConfig` (16×134 B), `DBAIChaseConfig`, `DBAIVantageConfig`, `DBAIStaticDefendConfig`, `DBCoverSearch` (22×73 B), `DBSoldierInvestigateSearch`, `DBSoldierRetrenchConfig` | Assault vs. hold, cover selection, chasing, searching after losing you |
| **Gunplay** | `DBSoldierWeaponUsageConfig` (93), `DBSoldierAimingModifierConfig` (6×29 B), `DBSoldierGrenadeConfig`, `DBSoldierTurretConfig`, `DBAIWeaponManagementConfig` | Fire discipline, burst length, aim behaviour, grenade use |
| **Durability** | `DBNpcHealth` (48×408 B), `DBHumanHealth` (44), `DBHealthLogic` (30), `DBArmorType` (42), `DBBodyPartDescriptor` (155), `DBSoldierRevivalConfig` | Health pools, armour, hit zones, whether a downed NPC gets revived |
| **The cheat layer** | `DBAICheatConfig` (44×162 B) — instances include `_Walker`, `_Children`, **`_Miter_Omniscience`**, `_BlackGate` | Named, per-encounter. The engine has an explicit knob for AI knowing things it should not |
| **Squad / faction** | `DBAITeamsConfig`, `DBFactionFightNotifierConfig`, `DBFactionWarfareSettings`, `DBFactionsSettings`, `DBNPCSignalConfig` | Group coordination, who fights whom |
| **Drones & machines** | `DBDroidFightingConfig` (32), `DBDroidVisualDetectionConfig`, `DBDroidSoundDetectionConfig`, `DBDroidAlertState`, `DBDroneConfiguration`, `DBMechanicalAIHierarchyConfig` (53), `DBAutonomousElement*` (186 across 19 types) | The entire drone/turret/Behemoth AI, structured in parallel to the human one |
| **Patrols & ambience** | `DBPatrolConfig`, `DBPatrolConfigSettings`, `DBAirPatrolSettings` (15, incl. per-drone-type), `DBWildPatrolConfigSettings`, `DBTrafficPatrolPath` | Where units walk when they have not seen you |

Most types are **named per faction and per tier** — `_Wolves`, `_Bodark`, `_Miter`, `_Fighter`,
`_Vantage` (snipers), `_Rusher`, `_Heavy`, `_MK1`/`_MK2`/`_MK3`. That naming is the whole point:
it means you can make a change that hits *one faction at one tier* rather than the whole game.

### Two findings that save wasted effort

> **Verified — NPC tier is not in `DBNpcHealth`.** `DBNpcHealth_Rifleman_MK1` and
> `DBNpcHealth_Rifleman_MK3` differ only in IDs: the record's own ClassID (@0) and an embedded
> object ID (@13). No values differ (re-read 2026-11-30). Tier is chosen by which `SC_TGT_*`
> soldier config a spawn descriptor points at, and the only per-tier values found are in
> `WeaponUsageData_*_Marks1/2/3` (§7). **Do not go hunting for a health multiplier in
> `DBNpcHealth`.**

> **Verified — some "different" configs are byte-identical.** `DBSoldierVisualDetectionConfig_Wolves`
> and `_Vantage` differ by **5 bytes**, all ClassID. The Wolves and the snipers genuinely share
> one sight config. Where two named variants differ for real (`_Fighter` vs `_Wolves`: 33 bytes)
> the differences are **64-bit handles, not floats** — that record is a bundle of references to
> sub-configs, so you retarget it rather than tune it. `DBSoldierSoundDetectionConfig` is the
> opposite: raw numbers. **Check which kind you have before planning an edit.**

---

## 5. Worked example — what "Fear the Radio" actually does

The `FearTheRadio_DBContainer` mod, installed on SylG5 (read 2026-09-16), ships five records into
`DataPC_patch_01.forge / DBContainerEntry_0X104634F921.data`:

```
1_-_DBAIRadioCallConfig_CallPMC.DBAIRadioCallConfig        225 B
1_-_TGT_Heavy_Marks1.GR_SpawnNpcDescriptor                 272 B
1_-_TGT_Heavy_Marks2.GR_SpawnNpcDescriptor                 272 B
1_-_TGT_Heavy_Marks3.GR_SpawnNpcDescriptor                 272 B
1_-_TGT_Rusher_Marks1.GR_SpawnNpcDescriptor                272 B
```

`DBAIRadioCallConfig` is one of the 235 **variable-size** types. Vanilla ships three:

| Record | Size | Content |
| --- | ---: | --- |
| `DBAIRadioCallConfig_NoCall` | 20 B | empty — the "off" switch |
| `DBAIRadioCallConfig_CallPMC` | 54 B | **one** call entry |
| `DBAIRadioCallConfig_CallBodark` | 224 B | **six** call entries |

The mod's `CallPMC` is **225 B**. Strip the leading byte ATK writes and it is 224 B — and a
byte-for-byte compare against vanilla `CallBodark` differs in **31 of 224 bytes**.

> **Verified.** The mod is vanilla **`CallBodark`'s body transplanted onto `CallPMC`**: one
> differing byte keeps `CallPMC`'s own ClassID, and the other 30 are **six 5-byte runs — one
> 64-bit handle per wave, all six repointed.** Timings and wave sizes are Bodark's, unchanged.

Each wave entry is the `f8 00 00 00 00` marker, 4 bytes identical in every entry
(`34 c4 61 39`), an int32 count, two floats, two bytes (`01 00`), then a 64-bit handle at
marker + 23. *(Inferred 2026-09-16 from ATK's serializer, which writes an embedded object as a
file-local ID `0xF80000nn` followed by a class hash — a pattern checked byte by byte in build tables
and in §9: the "marker" is the top five bytes of each wave object's ID and `34 c4 61 39` its class
hash. The offsets are unchanged.)* **The handles resolve** — see *Resolving a handle*
below — so here is what each config actually summons:

| Wave | Floats | Count | vanilla `CallBodark` → | Fear the Radio `CallPMC` → |
| ---: | --- | ---: | --- | --- |
| 0 | 15, 45 | −1 | `WaveSetting_TGT_CallerBodark_Wave1` | `WaveSpawner_TGT_Y1E3MM08_Ambush_FatBoy` |
| 1 | 10, 55 | −1 | `WaveSetting_TGT_CallerBodark_Wave2` | `PvEE_WaveSpawner_Basic` |
| 2 | 10, 55 | 5 | `WaveSetting_TGT_CallerBodark_Wave3` | `WaveSetting_Hunt_TGT_GQ250_AmbushMaoriFort` |
| 3 | 10, 55 | 6 | `WaveSetting_TGT_CallerBodark_Wave4` | `WaveSetting_Hunt_TGT_OnFootBackup_MQ190_3HNTR-RFLM` |
| 4 | 10, 55 | 6 | `WaveSetting_TGT_CallerBodark_Wave5` | `PvEE_WaveSpawner_Warfare_Wolf` |
| 5 | 20, 45 | 3 | `WaveSetting_TGT_CallerBodark_Wave6` | `WaveSpawner_WildHunt_VHC` |

Vanilla `CallPMC` has one entry — floats (20, 180), count −1 — pointing at
`WaveSetting_TGT_CallerBackup`.

> **Verified:** all 13 handles above resolve to exactly one record each. So the mod is not "give
> PMCs Bodark's backup" — it is **Bodark's escalation schedule, aimed at the nastiest spawners the
> game already has**: two mission ambushes, a quest on-foot hunter squad, two PvE-Elite wave
> spawners (one of them Wolves warfare), and a vehicle Wild Hunt. That is why calling for backup
> becomes so dangerous.
>
> **Not referenced:** the four `TGT_*_Marks*` spawn descriptors the mod also ships are **not**
> what `CallPMC` points at — none of the six handles is theirs. They are a separate edit.
>
> **Resolved (2026-09-16, evening) — they turn heavies and rushers into radio callers.** In SylG5's
> modded live container `TGT_Heavy_Marks1/2/3` and `TGT_Rusher_Marks1` are **byte-identical to vanilla
> `TGT_Caller`** apart from their ClassIDs (`TGT_Rusher_Marks2`, which the mod does not ship, is
> not). A descriptor picks its unit through a soldier config (§10), so these four now resolve to
> `SC_TGT_Caller_Default` → `Caller_MK1`. *Inferred:* Heavy MK1–3 and Rusher MK1 spawns become
> callers — more of the regular army radios for help, and each call runs Bodark's six-wave
> schedule. The attribution to Fear the Radio rests on the file list above.
>
> **Inferred:** the float pairs are delay-before-call and cooldown in seconds, and `count` is units
> per wave with −1 meaning "the spawner's own default". On that reading vanilla PMCs make one
> call and wait three minutes; the mod gives them six waves on ~10–55 s cooldowns.

### Resolving a handle

> **Verified.** A 64-bit handle inside a record is the **ClassID of its target**, and every
> record's payload *begins* with its own ClassID. So index `payload[0:8]` across the container —
> 61,452 ClassIDs across base and SylG5's 2026-09-16 patch — and every handle becomes a name by lookup. No schema
> needed, and it works for any record type.

### The generalisable technique

Fear the Radio is an instance of a pattern that works across this whole layer:

1. **Find a record that already does the thing you want, on somebody else.** Ubisoft built the
   six-wave escalation schedule for Bodark; the mod gave it to the regular army.
2. **Copy its body over the weaker record**, preserving the target's first 8 bytes (its
   ClassID) so it keeps its identity.
3. **Repoint the handles** at whatever you want the behaviour to summon — resolve them first
   so you know what you are replacing. Any record in the container is a valid target by ClassID.
4. **Ship any other records you changed**, alongside.

This is the gameplay-layer twin of the community's "move a mod to another slot" XML copy-paste
([`../reference/buildtable-xml.md`](../reference/buildtable-xml.md)) — same instinct, done in
hex because ATK gives no XML here.

For **fixed-size** types the cheaper variant applies: keep the record, edit fields in place
against an offset map you got from `--diff` (§3). No size change means no container reflow.

---

## 6. How to actually do it

1. **Back up first — yourself.** [`../CLAUDE.md`](../CLAUDE.md) rule 1 is not optional, and
   **ATK's automatic backup will not cover a modded install.** With `AddDateToBackups` off (ATK
   1.3.1's shipped default) it copies a forge or `.data` into `Backups\` only when no backup is
   there yet, so `Backups\` holds the **oldest** state ATK ever saved, and restoring it wipes
   every mod made since. *(Verified 2026-09-23 in `ForgeFile` / `DataFile.CreateBackup` source.
   On SylG5 both `Backups\DataPC_patch_01.forge` and the DB `.data` backup are the 2023
   originals. On SylDesk `Backups\DataPC_patch_01.forge` is a 2025-10-20 copy from before the
   2026-10-08 game update, so restoring it would also roll the update back.)* Copy the live
   `DataPC_patch_01.forge` somewhere safe before repacking it.
2. In ATK, open `DataPC_patch_01.forge` → unpack → find `DBContainerEntry_0X104634F921.data` →
   unpack **that** too. You get one file per record, named `<N>_-_<name>.<TypeName>` (a
   decimal type id where ATK has no name for the type), in
   `Extracted\DataPC_patch_01.forge\Extracted\1_-_DBContainerEntry_0X104634F921.data\`.
3. **Check the folder is in sync with the live container** before changing anything:
   `python tools/db_patch.py <that folder> --sync <install>\DataPC_patch_01.forge`. ATK rebuilds the
   container from the folder, not from the container, so a folder that has fallen behind (the GRB
   Mod Manager writes containers directly) would silently revert whatever it missed. Check the
   forge-level folder the forge repack reads too:
   `python tools/forge_inspect.py <install>\DataPC_patch_01.forge --folder <install>\Extracted\DataPC_patch_01.forge`
   should say IN SYNC. An unpack folder from before a game update puts the old database back. On
   SylDesk, never unpack into or repack from `Extracted\DataPC_patch_01.forge.stale-2026-07-03\`:
   its DB folder (61,848 files) is the July state with mod drop-ins.
4. **Make the edit.** For a handle — which config a unit uses — `db_patch.py <DB folder> --record
   <name> --repoint OLD=NEW --out <dir>` writes a checked `1_-_` copy (same type only, one
   occurrence only). For a field, edit the bytes in a hex editor, using `tools/db_inspect.py --diff`
   first to know which offsets matter. Every @offset on this page and from these tools is a
   **payload** offset: in an ATK-unpacked file add 1 for the FileHeader byte (@75 is file offset 76).
5. **Mind the number in front of the file.** ATK's repack keeps the **lowest-numbered** file per
   ClassID and silently drops the rest — so if you save your edit as a copy beside the vanilla file
   (rather than overwriting it), give the copy a lower number, the way installed mods ship
   `1_-_…` files. See [`08-naming-conventions.md`](08-naming-conventions.md). Deleting the copy and
   repacking undoes the edit.
6. **Repack inside-out**: the `DBContainerEntry` container first, let it finish, *then*
   `DataPC_patch_01.forge`. This is the same two-stage rule as `TEAMMATE_Template` and
   `Dbcontainer` — see [`../reference/mod-anatomy.md`](../reference/mod-anatomy.md) §5. The
   container repack overwrites `Extracted\DataPC_patch_01.forge\1_-_DBContainerEntry_0X104634F921.data`
   — copy that file aside first, and `db_patch.py --compare <copy> <new>` afterwards should show
   exactly the records you meant to change (add `--oodle <install>\oo2core_7_win64.dll` when the
   copy sits outside the install). After the forge repack, `--compare <new .data>
   <install>\DataPC_patch_01.forge` should show no changes at all: that is the edit in the forge.
7. Compression: the cloth work found raw/uncompressed blocks hang GRB at load
   ([`../meta/research-log.md`](../meta/research-log.md), 2026-07-02) — but SylG5's DB
   container is already fully raw after ATK's repack and reportedly plays, so the rule is narrower
   than it sounds (§8).

To read a record without ATK:

```bash
python tools/db_inspect.py "<install>/Extracted/DataPC.forge/<N>_-_DBContainerEntry_0X104634F921.data" --grep '^DBSoldier' --out ./out
```

> **Untested:** nothing in this document has been repacked and launched. The read path is
> verified end to end; the **write** path is inferred from how the installed mods are shaped.
> The first in-game test should be a single-field change to one fixed-size record, so a failure
> is unambiguous.
>
> **Staged 2026-09-23 — every step short of the repack is verified.** `SC_TGT_Rifleman_Marks1`
> (the MK1 rifleman behind `TGT_Fighter` and its five variants) with its cheat handle @75 repointed
> from `NoCheat` to `Miter_Omniscience`: 5 bytes of 463 change, type-checked. The unpack folder on
> SylG5 was in sync with its live forge (all 61,446 records reproduced), and a copy of it with
> the edit dropped in predicts exactly one changed record on repack. No installed mod touches any
> soldier config, so the edit is the only change. *Retired 2026-11-30:* that install was modded
> and pre-update; restage before running it there.
>
> **Restaged 2026-11-30 for SylDesk** (post-2026-10-08-update vanilla, 61,462 records): the same
> record, slot and 5 bytes, built from the live container. Before any repack there, unpack the DB
> container fresh and check both levels: `forge_inspect.py <forge> --folder <forge folder>` and
> `db_patch.py <DB folder> --sync <forge>`. `db_patch.py --compare <forge> <DB folder>` predicts the
> container repack. Staged files: `D:\GRB_Backups\2026-11-30_lane4-omniscience\` (SylDesk).
> **Not yet repacked or launched.** Steps: `meta/next-session.md`, lane 4 step 2.

---

## 7. Open questions

- ~~**Where does MK1/2/3 tier scaling live?** Not `DBNpcHealth` (§4). Check `TGT_*_Marks*`
  (`GR_SpawnNpcDescriptor`, 54 records, 278–483 B) — Fear the Radio shipped exactly these.~~
  **Answered in the data 2026-11-30** — see *What does the tier value scale?* below.
- **What are the 1,557 `[MVET] AI_*` and `[VECN] AI_*` records?** 940 and 617 of them, one type id
  each, named per mission (`[MVET] AI_TU_2E4_MIS_Z03_…`, `[VECN] AI_TGT_SYS_NME_SPE_INT_…`). The
  first walk never reached them. Their naming matches the `[VE] AI_…` voice events found on
  2026-08-14, so dialogue plumbing is more likely than behaviour — *inferred from names only*.
- **What are the seven bands** in `DBSoldierSoundDetectionConfig`? Alert states or sound classes.
- ~~**Which cheat config does a given NPC use?**~~ **Answered 2026-09-16 — §10.** Not through
  `DBNpcGeneralConfig`, which holds no handles at all: a spawn descriptor points at a soldier config,
  and the soldier config holds the cheat config (@75) *beside* the general config (@15).
- **What does the tier value scale?** *Data side answered 2026-11-30 (research log, second entry of that date).* Across the
  `SC_TGT_*` MK1/2/3 triples, tier swaps four slots: general, health, loot and weapon usage. Health
  and loot are identical bodies. The only per-tier values are in `WeaponUsageData_*_Marks1/2/3`
  (e.g. ASR 100 → 115 → 130, MG 150 → 160 → 180, a sniper pair 4–6 → 3–5; field names unknown) and
  the eSkreds drop (15/20/30). **Still open:** what the engine reads the @25 int for.

*(The "full copy or delta?" and "do two AI mods conflict?" questions that stood here were
answered on 2026-09-16 — see §8. "What does `DBAICheatConfig` grant?" was answered too — §9.)*

---

## 8. The patch container is a FULL COPY — and what that means for stacking

> **Which install:** every "live" and "pristine" figure in this section is **SylG5's** modded,
> pre-update install, read on 2026-09-16. SylDesk's post-update patch is vanilla and compressed
> (the last table row).

> **Verified (2026-09-16), three ways.** The patch `DBContainerEntry` carries the entire
> database, not a set of overrides:
>
> | Container | Records | Entry size | Blocks |
> | --- | ---: | ---: | --- |
> | base `DataPC.forge` | 61,426 | 13,908,748 B | all Oodle-compressed (ratio 0.24) |
> | **pristine** `DataPC_patch_01.forge` (SylG5's Sept 2023 backup, pre-modding) | **61,452** | 13,911,655 B | all Oodle-compressed (ratio 0.27) |
> | **live, modded** `DataPC_patch_01.forge` (SylG5) | **61,446** | 57,688,741 B | **all raw/uncompressed** (ratio 1.00) |
> | **post-update vanilla** `DataPC_patch_01.forge` (SylDesk, 2026-10-08 update; read 2026-11-30) | **61,462** | 13,908,044 B | compressed (Oodle, as shipped) |
>
> Matched by ClassID against base, the live patch container reproduces **61,030 records
> byte-for-byte**, changes 390, adds 26 and drops 6. Ubisoft's own untouched 2023 patch container
> is the same shape — against base it changes 71 and adds 26 — and the installed mods account for
> the rest: **319 changed, 6 removed, none added.** So there is no record-level override mechanism
> here: the whole container wins by ID, the way any forge entry does
> ([`06-game-load-and-reassembly.md`](06-game-load-and-reassembly.md)).
>
> *(Corrected 2026-09-16: the first version of this table came from walks that stopped early and
> compared records by name — 50,098 / 50,121 / 50,434 records, and 49,265 identical, 160 changed,
> 597 added, 264 dropped. The conclusion did not change.)*

### But mods *do* stack — verified

Both installed DB mods are live in that one container simultaneously:

- `DBAIRadioCallConfig_CallPMC` is **224 B** in the patch (vanilla is 54 B) — Fear the Radio.
- `DBUnlockEverything (1…235)` records are present — the UE 2.0 unlock mod.

They coexist because of *how* the install works, not because the format merges anything: each
ATK repack rewrites the container **from its current on-disk state**, so dropping new records
into the already-modded container accumulates them. This is the same "an install accumulates
mods in its forges over time" model as the rest of GRB modding.

> **The actual conflict risk** is therefore narrower than "two AI mods clobber each other", and
> sharper: **a mod that ships a pre-built whole `DBContainerEntry_0X104634F921.data` (a ~14–58 MB
> file rather than a folder of small records) will replace the entire database and silently wipe
> every other DB mod you have.** Both mods examined here ship *individual records* to be dropped
> into your own container, which is the safe pattern — and the pattern to insist on.

### Side effect worth knowing: ATK's repack drops the compression

The pristine container is Oodle-Mermaid compressed; the live one is **entirely raw** — all 27
meta blocks and all 1,734 file blocks have `uncompressed == compressed`. The repack inflated
the entry 4.1× (13.9 MB → 57.7 MB) and the whole `DataPC_patch_01.forge` from 831 MB to 1.63 GB.

> **This narrows an earlier finding.** [`../meta/research-log.md`](../meta/research-log.md)
> (2026-07-02) concluded that a `.data` written with **raw/uncompressed** blocks makes GRB
> crash or hang at load, and [`../reference/mod-anatomy.md`](../reference/mod-anatomy.md) §5
> repeats it as a general rule. That was established on **cloth** `.data`. Here is a 57.7 MB
> fully-raw DB container sitting in an install that is played with these mods — so the rule is
> **not universal**; it holds for cloth and does not hold for this container.
>
> *Verified:* the block flags and sizes, read from the live forge index. *Resting on the
> modder's report:* that this install launches and plays. Someone should establish where the
> boundary actually is before the rule is restated as general.

## 9. Worked example 2 — `DBAICheatConfig`, field-mapped

44 records, all exactly **162 B**, so they are field-aligned (§3) and the game ships a null
variant, `_NoCheat`. That is the ideal subject, and the answer to "is *enemies always know
where you are* one byte?" is **no — it is a coordinated profile.**

> **Verified.** Across all 44 records only **46 of 162 bytes ever vary**, and the 44 records
> collapse to **22 distinct profiles** once the 8-byte ClassID is ignored. **18 of them share
> one identical body** — `_NoCheat`, `_SC_TGT_Grenadier`, `_BlackGate`, the Goliath/Ogre arms,
> the autonomous turrets and mortar, the Cherubims. That is the "honest" default. *(Corrected
> 2026-09-16: `_Suicide` was listed here too, but it sets byte 161 — see the flag-bank row below.)*

Layout, read off a `_NoCheat` vs `_Miter_Omniscience` hex diff:

| Offset | Content |
| --- | --- |
| 0–7 | ClassID (identity) |
| 8–12 | `9f cb be 07 01` — the typeId echoed, then a constant. Identical in all 44. |
| 13, 18, 19, 35, 36, 37 | **group A** single-byte flags — `0` in the default |
| 14, 20, 28 | three floats. A fourth at **24** is used by exactly one record (`_Miter_Omniscient_InFight`, = 10). |
| 38–49 | `00 00 00 f8 00 00 00 00` + `b9 a6 e0 c8`: an **embedded object's header** — file-local ID `0xF8000000` and class hash `0xC8E0A6B9`. **Identical in all 44** because every cheat config embeds one object of the same class, not because they share a target. *(Corrected 2026-09-16; first published as "a handle marker + a 64-bit handle".)* |
| 50–55 | **group B** single-byte flags — all `1` in the default. Omniscience clears **51–55**; byte 50 is `1` in 43 of 44 (only `_FactionWarfare` clears it). |
| 56, 57, 58 | three more flags — `_NoPerception` sets 56, `_Children` and `_LE2_Low_Stim` set 57, `_FactionWarfare` sets 57 and 58 |
| 59–161 | zero in **40** of 44. A sparse further flag bank at 62, 63, 73, 78, 81, 83, 88, 108, 115, 123, 129, 143, 148, 160, 161, used only by `_Children`, `_LE2_Low_Stim`, `_FactionWarfare` and `_Suicide`. |

The two flag groups move in **opposite directions**:

| Record | 13 | 18 | 19 | 35 | 36 | 37 | 51–55 | @14 | @20 | @28 |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | ---: | ---: | ---: |
| `_NoCheat` (and 17 others) | 0 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | 100 |
| `_Walker` | 1 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | **75** |
| `_Teammate` | 1 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | 100 |
| `_Omniscience_OnMarked` | 1 | 0 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | 2 | 0 | 100 |
| `_DC_TGT_Dragonfly_Ambush` | 1 | 1 | 0 | 0 | 0 | 0 | `1 1 1 1 1` | **5** | **30** | **800** |
| `_FactionWarfare` | 1 | 0 | 0 | 0 | 0 | 0 | `1 0 0 0 0` | 2 | 0 | 100 |
| **`_Miter_Omniscience`** | **1** | **1** | **1** | **1** | **1** | **1** | **`0 0 0 0 0`** | **10** | **22** | **250** |
| `_Miter_Omniscience_Ambush` | 1 | 1 | 0 | 1 | 0 | 1 | `0 0 0 0 0` | 10 | **40** | **200** |
| `_Miter_Omniscient_InFight` | 1 | 0 | 1 | 1 | 1 | 1 | `0 0 0 0 0` | 10 | 22 | 250 |

> **Inferred — but strongly patterned.** Group A reads as **cheat grants** (off by default, all
> six set for full omniscience) and group B as **honesty gates** that omniscience *clears*.
> Byte 13 looks like a master "this unit cheats at all" switch: it is set on the Omniscience
> family, the scripted boss `_Walker`, the Behemoths — **and on `_Teammate`**, which fits, since
> your AI squad has to spot things for you.
>
> `@28` behaves like a **distance in metres** and scales exactly as you'd expect a cheat radius
> to: `_Walker` 75, Goliath 80, turrets 120, `_RAID_BlackGates` 200, omniscient Miter 250,
> ambushing Dragonfly 800, and **0** for the plain `_DC_TGT_Ogre_base` / `_Dragonfly_base`.
> None of the three floats' units are verified.

### What this buys you

Making a unit omniscient is not a byte flip, but it *is* a one-record change: **transplant
`_Miter_Omniscience`'s 154-byte body onto the target's cheat config, keeping the target's own
8-byte ClassID** — the same technique Fear the Radio used (§5). Going the other way is just as
easy: paste the `_NoCheat` body over `_Walker` or a Behemoth to strip a scripted boss's
advantage.

~~What is still missing is §7's open question~~ — answered in §10: which cheat config a soldier
uses is a handle at offset 75 of its **soldier config**, so "make the Wolves omniscient" means
repointing that handle, not editing a cheat record.

## 10. Worked example 3 — which cheat config an NPC actually gets

> **Verified (2026-09-16).** Traced over the base, pristine-2023 and live containers, with the
> load-bearing reads re-checked by hand. The first hypothesis — a handle in `DBNpcGeneralConfig` —
> was **wrong**: those 38-byte records hold six int32 fields and no handles.

```
GR_SpawnNpcDescriptor  (TGT_*)                       handle near its end
  └─ DBSoldierConfig / DBCivilianConfig  (SC_TGT_*)  240 × 463 B / 143 × 233 B
        @15  DBNpcGeneralConfig          @25  DBNpcHealth
        @75  DBAICheatConfig             @155 DBSoldierSoundDetectionConfig
        @165 DBSoldierVisualDetectionConfig
        @355 DBAIRadioCallConfig
```

Each slot is 10 bytes: `01 00` and a handle, or `03 00` and zeros for "none". For example,
`SC_TGT_Rifleman_Wolves_Default` → general `Rifleman_Wolves`, health `Rifleman_Wolves`, cheat
**`NoCheat`**, sound `Default`, visual `Wolves`, radio **`NoCall`** — Wolves riflemen neither cheat
nor call for backup.

> **Verified 2026-09-23 — the whole record is slots.** A soldier config is its 13-byte head and
> **45 slots**, tags at @13 + 10k and handles at @15 … @455, each resolving by ClassID
> (`db_patch.py --record <name>` lists them). Beyond the six above they select toxic gas, loot,
> teams, weapon usage, grenades, targeting, cover, bush use, vantage, retrench, static defence,
> approach, chase, escape, assault, investigation, turret use, revival, hostage handling, special
> ability, optical camo, aiming, fidgets, reactions, hit reactions, sound threat, locomotion, vehicle
> use, confidence and marking. Choosing which of these a unit gets is a repoint, not a field edit;
> tuning one is an edit to the config it points at. Across the 237 `SC_TGT_*` configs the radio slot
> is **`NoCall` in 229**, `CallPMC` in 2, `CallBodark` in 1 and empty in 5: calling for backup
> belongs to a handful of dedicated caller configs, so giving an ordinary rifleman a call config may
> not be enough on its own to make the unit radio *(inferred)*.

| Who | Cheat config |
| --- | --- |
| Regular army, Wolves, Bodark rank-and-file (Rifleman/Rusher/Sniper/Heavy MK1–3, callers, officers) | `NoCheat` — a few Wolves use `BlackGate` (body identical to `NoCheat`), and 4 descriptors use `FactionWarfare` |
| The one cheating Wolf | `TGT_MQ310_Walker` → `Rifleman_Wolves_Boss` → `Walker` |
| Miter (soldier configs) | `Miter_Omniscience` ×16, `_Ambush` ×4, `_Blackgate` ×2, `NoCheat` ×1 |
| Your AI teammates | `Teammate` |
| Some civilians and allies | `NoPerception`, `Suicide`, `LE2_Low_Stim`, `Children` |

Only **119 of 639** spawn descriptors get a cheat body other than `NoCheat`. Drones and turrets reach
their cheat configs through their own records (`DBDroidConfig` @65, `DBAutonomous*ElementConfig` @55).

> ⚠️ **There are two byte-identical `DBAICheatConfig_NoCheat` records.** Soldiers use
> **`0x1BC67BF6BD2`** — 320 configs point at it (193 `DBSoldierConfig`, 127 `DBCivilianConfig`; recounted 2026-11-30); `0x1BC67BF6B7F` serves three drones.
> Pasting an omniscient body over the shared record would change all 320 at once.

**So, to make one unit type omniscient:** repoint offset 75 of *its* soldier config
(`SC_TGT_Rifleman_Wolves_Default`, …) at `DBAICheatConfig_Miter_Omniscience`'s ClassID, and ship that
soldier config. One 8-byte change per unit type, no cheat record touched. *(Untested in game, like
everything in this document.)*

*Inferred field meanings of `DBNpcGeneralConfig`:* @13 alignment (3 = hostile), @17 faction
(1 regular army, 2 Wolves, 3 Homesteader, 4 Outcast, 5 Skell, 6 Bodark), @21 unit type, @25 tier
(0/1/2 = MK1/2/3; 3 on VIPs, `Walker` and Sam Fisher, 4 on the two bosses, 2 on Miter, so closer to
a rank — values verified 2026-11-30), @29 female, @33 age class (2, or 0 on the two `Young`
civilians).

## See also

- [`../reference/ai-db-records.md`](../reference/ai-db-records.md) — the type catalogue
- [`../tools/db_inspect.py`](../tools/db_inspect.py) — the walker/extractor/differ
- [`03-data-and-resources.md`](03-data-and-resources.md) — `.data` containers and nesting
- [`../reference/mod-anatomy.md`](../reference/mod-anatomy.md) — install/repack mechanics
- [`../reference/hex-item-swaps.md`](../reference/hex-item-swaps.md) — hex-editing precedent
