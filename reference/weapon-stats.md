# Reference — Weapon and ballistics stats (`GR_WeaponDBEntry` and friends)

A weapon's gameplay numbers live in the **DB container**, the gameplay database (`DBContainerEntry_0X104634F921`, in `DataPC_patch_01.forge`; [`../docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md) covers the container). Each weapon has one `GR_WeaponDBEntry` record. That record holds its fire rate, damage, ranges, muzzle velocity, reload time and gunsmith display stats, plus handles to the records that hold the rest: ammo type, bullet, spread, recoil pattern, shoot sound, and the attachment lists.

This page is the field map: where each stat sits, its internal name, its type, and how sure we are about it. It absorbs three `#mod-tutorials` threads, White IVORson's stat-hex thread, Duke of Shao's M110 trigger swap and his hex primer, plus Tenebrae's DB-as-XML zip. Every offset below was checked by tool against the vanilla DB, not by eye.

> **Status words on this page.**
> - **Verified**: read from bytes by a tool on the vanilla DB. The internal field names come from Tenebrae's ATK XML export, resolved through ATK's own hash list (see [*How we know the names*](#how-we-know-the-names-check-7)).
> - **Field-reported**: a modder edited it and reports the in-game effect. It is not tested here.
> - **Inferred**: our reading of the names or the data, not tested.
>
> Data: the vanilla patch DB staged on SylDesk (post-2026-10-08 game update, 61,462 records, staged 2026-11-30). Nothing here was tested in game.

> ⚠️ **Before you edit.** Back up the `.data` or forge yourself and hash-check the copy. **ATK's `Backups\` folder is not a restore point**: with default settings it keeps the oldest version it ever saw, so restoring from it wipes every mod since ([`../AGENTS.md`](../AGENTS.md), [`../CLAUDE.md`](../CLAUDE.md)). To share an edit, ship the edited **record files**, not a pre-built whole `DBContainerEntry_0X104634F921.data`: a whole container replaces the entire database and wipes every other DB mod in the install ([`../docs/14-ai-and-npc-behaviour.md`](../docs/14-ai-and-npc-behaviour.md#8-the-patch-container-is-a-full-copy--and-what-that-means-for-stacking)).

## Reading the offsets

All offsets are **file offsets in the ATK-unpacked record**, the `.GR_WeaponDBEntry` file you open in HxD. Byte 0 is the `FileHeader` byte. Bytes 1–8 are the record's own ID, and 9–12 are `CRC32("GR_WeaponDBEntry")` = `0x530ACADB` ([`hex-item-swaps.md`](hex-item-swaps.md#what-the-bytes-are-verified-2026-11-30)).

- **Fixed offsets only hold within one layout.** The 270 vanilla weapon records come in **205 sizes** and several front-block layouts, because optional blocks come and go. The offsets below are the **standard layout**: AK47, M4A1, MK18, M110, TAC50, MPX and most others, 179 weapons in all with damage at `0x1E7`. Other layouts shift. The 416 family and the 4AC have damage at `0x173` (25 weapons), and handguns put the UI block 0x3C earlier. Each row says how to find its field by **anchor**, which works in every layout.
- **The back half shifts per weapon.** After the gunsmith block, offsets move with that block's size and with the length of the weapon's label string (`ASR_AK47` vs `SMG_MPX`). That is why reload sits at `0x7CA` on the AK47, M4A1 and MK18 and at `0x7C9` on the MPX. Across all weapons it ranges from `0x664` to `0x8FF` (146 of 269 fall in `0x7C0`–`0x7E0`).
- **Handles** are written as one `00` byte plus the 8-byte ID. The offsets below point at the 8 ID bytes.
- **Embedded objects** start with an 8-byte file-local ID `nn 00 00 F8 00 00 00 00` (`0xF80000nn`) and a 4-byte `CRC32(class name)`. A `00` byte comes before an object only when it sits in an array or behind a pointer. Inline object fields follow the previous field directly; the AK47's first `ContextualValue_U32` comes straight after a float.

## The field map (standard layout)

Example values are AK47 / MK18 / TAC50 unless noted. *Name* is the internal field name.

### Ballistics front block

| Offset | Name | Type | AK47 / MK18 / TAC50 | What it is | Status |
| --- | --- | --- | --- | --- | --- |
| `0x0E` | `v_iRateOfFire` | u16 | 600 / 800 / 110 | **Fire rate (RPM).** The real one; the gunsmith shows a separate float copy (below). Present in all 270 records | Verified. Effect field-reported (silasinator, goodguyblitz, KrautFritz `1402637239367766056`). AZER0's posted MK17_CQC sets 550 → 950 |
| `0x10` | `v_fMuzzleVelocity` | f32 | 709.15 / — / — | Non-pivot muzzle velocity | Verified name. Whether the game reads it is unknown (see [*Pivot fields*](#pivot-fields-vs-their-older-copies)) |
| `0x14`, value `0x28` | `v_iOptimalDamage` | `ContextualValue_U32` | 42 (AK47) | Non-pivot damage | Verified name. Same caveat |
| `0x2C` | `v_fPenetrationCapitalInMm` | f32 | 907.1 (AK47) | Penetration budget | Verified name |
| `0x30` | `v_fOptimalRange` | f32 | 140.45 (AK47) | Non-pivot optimal range | Verified name |
| `0x34` | `v_fMaxRange` | f32 | 255.9 (AK47) | Maximum range | Verified name |
| `0x38` | `v_fProjectileBreakingAngle` | f32 | 0.2618 (15°) | Ricochet/break angle | Verified name; meaning inferred |
| `0x3C` | `v_fMaxLifeTime` | f32 | 300 | Bullet lifetime | Verified name |
| `0x44` | `v_eVelocityMode` | enum | 4 | | Verified name |
| `0x4C` | `v_fMaxVelocity` | f32 | 3.4e38 (no cap) | | Verified name |
| `0x58` | `v_fVHCDamageMultiplier` | f32 | 1 | **Damage multiplier against vehicles** | Verified name; meaning inferred from it |
| `0x69` | `v_WeaponStatModulation` | `StatModulation` | (empty modifier) | Stat modifiers. Each is a condition, a `DBFloatStatDescriptor` handle, `v_fAdditive` and `v_fMultiplier`. Weapons carry one neutral modifier (`DBFloatStatDescriptor_None`, +0, ×1) | Verified |

### Range and damage (the edits everyone makes)

| Offset | Name | Type | AK47 / MK18 / TAC50 | What it is | Status |
| --- | --- | --- | --- | --- | --- |
| `0x103` | `v_fOptimalRange_Pivot` | `ContextualValue_Float` | 60 / 40 / — | The community's **"zero"** (silasinator). Likely the range up to which full damage applies | Verified name and value. Effect field-reported. White IVORson's MPX file sets it 40 → 55 |
| `0x11B` | `v_f0Range_Pivot` | `ContextualValue_Float` | 165 / 135 / — | The community's **"drop"** (silasinator). Likely where damage falloff ends | Verified name and value; meaning inferred from the name |
| `0x16B` | ↳ variation `DBRuleContext_IsInPVP` | u32 | 46 / 35 / 128 | PvP override of the damage below | Verified |
| `0x1A7` | ↳ variation `DBRuleContext_IsInRaid_IsBossFight` | u32 | 32 / 25 / 200 | Raid-boss override | Verified |
| `0x1E3` | ↳ variation `DBRuleContext_IsInFFA` | u32 | 46 / 35 / 138 | Free-for-all override. This is the **"number before damage"** the thread kept asking about. It is not penetration | Verified |
| **`0x1E7`** | **`v_iOptimalDamage_Pivot`** (default) | **u32** | **30 / 20 / 160** | **Damage.** The value the game uses outside PvP, raid-boss and FFA | Verified as u32 (see below). Effect field-reported (Stewart `1345010254773092472`, Nemesis, Siki3110 and many more) |
| `0x1FF` | `v_fPenetrationCapitalInMm_Pivot` | `ContextualValue_Float` | 2700 (AK47) | Penetration | Verified name |
| `0x203` | `m_PenetrationRatio` | f32 | 40 (AK47) | | Verified name |
| `0x253` | ↳ variation (a game-mode settings record) | f32 | 858 / 945 / 1320 | Game-mode override of the muzzle velocity. Usually ×1.2 of the base (159 of the 203 game-mode float variations in weapon records) | Verified |
| `0x257` | `v_fMuzzleVelocity_Pivot` (default) | f32 | 715 / 788 / 1100 | **Muzzle velocity** (m/s, inferred) | Verified name and value |

**Damage is a 4-byte integer.** Its variations are typed `0x00070000`, which is `Unsigned_32` in ATK's `PropertyRegistry` (decompiled), and the XML export says `Unsigned32`. Vanilla damage runs from 15 to 180 (median 30) across the 211 weapons where it was found, so the high bytes are always zero. "FF is the maximum" is true only if you edit the first byte. `2C 01 00 00` = 300 is a valid value; whether the game caps it is untested.

**Anchors, for any layout.** Search for the IsInFFA context ID, `30 C6 45 6B BF 01 00 00`. The FFA override sits `0x1C` after the first byte of that ID, and **damage sits `0x20` after it**. The PvP context is `13 C6 45 6B BF 01 00 00` and the raid-boss one `E8 6B C8 6E B9 01 00 00`. For muzzle velocity, search for a game-mode context ID (`2D B0 37 08 2E 01 00 00` *BenchmarkGameModeSettings*, `6A 82 E6 5C 6E 01 00 00` *PVPGameModeSettings*, or `A2 C2 F3 E1 8B 01 00 00` *FFAGameModeSettings*); the base value sits `0x20` after it. A survey script found damage this way in 211 of 270 weapons:

| Damage offset | Weapons |
| --- | --- |
| `0x1E7` | 179 |
| `0x173` | 25 (the 416 family and the 4AC, matching Neurosaboteur's "4AC damage address 173", `1403585192593068034`) |
| `0x2D7` | 3 |
| `0x183` | 2 |
| `0x1AB` | 2 |
| no IsInFFA variation | 59 (EXO suits, drones and vehicle guns; GRL, RPG-7; the Bivouac set; Maxim9, MK23, FAL) |

How a `ContextualValue` is laid out, read from the AK47's damage field and checked against the XML:

```
0x11F  u64  local ID 0xF8000007
0x127  u32  CRC32("ContextualValue_U32") = 0xB6599923
0x12B  u32  contextSpaceId = 3            (0 on the muzzle-velocity value)
0x12F  u32  variation count = 3
0x133  ┌ u32 property name 0x6F5991CD │ u32 CRC32("ContextualValueVariation") 0x378EDF6D
       │ u32 0x00130000 (Object)      │ u32 flags 0
0x143  │ u64 local ID  │ u32 class 0x378EDF6D │ u64 contextId → DBRuleContext_IsInPVP
0x157  │ u32 1 │ u32 CRC32("Value") 0xDCB67730 │ u32 0 │ u32 0x00070000 (Unsigned32) │ u32 0
0x16B  └ u32 46                           ← one variation = 60 bytes
0x16F  … IsInRaid_IsBossFight (value @0x1A7), IsInFFA (value @0x1E3)
0x1E7  u32  defaultValue = 30             ← written AFTER the variations
```

The XML lists `defaultValue` first and the variations after it. The bytes put the default **last**, and that is why the damage field moves when a weapon has a different number of variations.

### Gunsmith display block ("96 45")

| Offset | Name | Type | AK47 / MK18 / TAC50 | What it is | Status |
| --- | --- | --- | --- | --- | --- |
| `0x25B` | `v_fRecoilEnergy_Pivot` | f32 | 6 / 4.504 / 6.2 | Recoil energy (P320: 0.1) | Verified name and value |
| `0x25F` | `v_fAdjustementVariable_Pivot[0]` | f32 | 0 | Unused slot | Verified |
| `0x263` | `…[1]` | f32 | 35 / 40 / 70 | Gunsmith bar: **accuracy** | Verified array; labels field-reported (silasinator, agtvp, Mauricio M, Stewart) |
| `0x267` | `…[2]` | f32 | 36 / 55 / 24 | **handling** | as above |
| `0x26B` | `…[3]` | f32 | 54 / 39 / 90 | **range** | as above |
| `0x26F` | `…[4]` | f32 | 600 / 800 / 110 | **displayed fire rate** (Stewart: "4th XX XX is UI fire rate", `1344793816904765511`) | as above |
| `0x273` | `…[5]` | f32 | 25 / 30 / 15 | not labelled by anyone | Verified array |
| `0x277` | `…[6]` | f32 | 60 / 30 / 80 | not labelled by anyone | Verified array |
| `0x27B` | `…[7]` | f32 | 35 / 55 / 20 | **mobility** | as above |
| `0x27F` | `…[8]` | f32 | 25 / 62 / 25 | **recoil (control)** | as above |
| `0x283` | `…[9]` | f32 | 0 | Unused slot | Verified |
| `0x287` | `v_fTimeToAim_Pivot` | f32 | 0.315 (AK47) | Time to aim | Verified name |
| `0x291` | `v_WeaponUIConfig` | handle | → `DBWeaponUIConfig_*` | | Verified |

**"96 45" is the top half of a float.** Written little-endian, `00 00 96 45` is the f32 **4800.0**. The thread's stat-maxed files write 4800 (or `99 45` = 4896, White IVORson's MPX) into these slots. `D6 45` = 6848 and `D9 45` = 6944 also turn up.

> **What these slots change is disputed.** sirnicholas0, Tenebrae, goodguyblitz and others report that they change only the gunsmith bars. The bytes support a weaker claim: the **displayed** fire rate is a different field from the real one at `0x0E` (verified: they agree in 180 of the 222 weapons that have this block, and the 42 mismatches are mostly handguns, e.g. P320 1000 real vs 420 shown). The array's name, `v_fAdjustementVariable_Pivot`, does not settle it. Treat "UI only" as field-reported.

**Anchor:** the `v_WeaponUIConfig` handle (`U` = the offset of its 8 ID bytes). Recoil energy is at `U − 0x36`, the 10-float array spans `U − 0x32` to `U − 0x0E`, and time-to-aim is at `U − 0x0A`. `U` is `0x291` in 149 weapons, `0x255` in 31 (handguns), and `0x21D` in 18 (the 416 family).

### Handling, sound and ammo stock

| Offset | Name | Type | AK47 | What it is | Status |
| --- | --- | --- | --- | --- | --- |
| `0x299` | `v_iDifficultyLevel` | u32 | 5 | | Verified name |
| `0x29D` | `v_iInventoryCost` | u32 | 1 | | Verified name |
| `0x2A1` | `v_eCategory` | enum | 7 | Weapon class | Verified name |
| `0x2A7` | `m_AnimCategory` | handle | → `DBWeaponAnimCategory` | | Verified |
| `0x2C1` / `0x2C5` | `v_fBurdenFactor` / `v_fSwayFactor` | f32 | 1 / 1 | | Verified names |
| `0x2CA` / `0x2CE` | `v_fModulatedSpreadMax` / `…Min` | f32 | 1 / 0.056 | | Verified names |
| `0x2D7` / `0x2DB` | `v_fIronSightSpreadMultiplier` / `v_fOTSSpreadMultiplier` | f32 | 1 / 0.5 | Spread in ADS and over-the-shoulder | Verified names |
| `0x2F1`, `0x2FB`, `0x305` | three `XCurve` handles | handle | `SpreadGauss*` curves (iron sight, instinct, OTS) | KrautFritz's "Gauss entries" (`1453688344700649482`) are these spread curves | Verified |
| `0x326` / `0x32A` | `v_fRotativeMinRotationSpeedForShoot` / `v_fRotativeMaxRotationSpeed` | f32 | 40 / 60 | Spin-up for rotary guns | Verified names |
| `0x336` | `v_iChamberCapacity` | u32 | 1 | | Verified name |
| `0x374`, `0x38A`, `0x3A0` | `m_AmmoSettings`: `BulletStockForShort`, `…ForComfort`, `…ForExtra` | `ContextualValue_U16` ×3 | 100 / 240 / 240 | Per-weapon ammo-stock tiers. What reads them is unknown | Verified names and values |
| `0x3A3` | `v_RecoilSettings` | handle | → `GR_WeaponRecoilPatternDBEntry` | Recoil lives in its own record (Tenebrae) | Verified |
| `0x3AD` | (unnamed) | handle | → `WeaponAnimatedPartContainerDBEntry` | | Verified type |
| `0x3F2` | `v_ShootDBEntry` | handle | → `DBEntryWeaponShootSound` | silasinator: bytes `3F`/`40` change the gunshot sound | Verified |
| `0x404` | `v_iMaxBulletInMagazine` | u16 | 30 (AK47, M4A1) | A weapon-side magazine size. How it interacts with the magazine records (below) is open | Verified for AK47 and M4A1 only |
| `0x40A` | `v_iBulletPerBurst` | u8 | 3 | Burst length | Verified name |
| `0x41F` | `v_TacticalReloadThreshold` | f32 | 0.85 | | Verified name |
| `0x425` | `v_fWalkRunSpeedModifier_Pivot` | f32 | 0.945 | Movement speed while holding it | Verified name |
| `0x42D` | `v_fIronSightSpeedModifier_Pivot` | f32 | 0.75 | silasinator's **ADS speed** | Verified name; effect field-reported |
| `0x435` | `v_fRotationModifier_Pivot` | f32 | 0.9 | silasinator's **aim sensitivity** | Verified name; effect field-reported |
| `0x44A` | `v_fReferenceDetectionRange` | f32 | 100 | silasinator's **sound radius**: how far the shot alerts | Verified name; effect field-reported |
| `0x459` | `v_WeaponSmithData` | `WeaponSmithData` | | Links the `WG_` gunsmith model (`DataPC_extra`) and holds camera offsets (`Vector4` arrays). Its size varies, and everything after it shifts | Verified |

### Back block (offsets shift per weapon)

| AK47 offset | Name | Type | AK47 | What it is | Status |
| --- | --- | --- | --- | --- | --- |
| `0x78B` | `m_iWeaponUID` | u32 | 903681111 | | Verified name |
| `0x793` | `v_cWeaponLabel` | string | `ASR_AK47` | Its length shifts everything after it | Verified |
| `0x79E` / `0x7A2` | `v_fUnladenWeight` / `v_fFullLengthInMm` | f32 | 2.3 / 889 | | Verified names |
| `0x7AC` | `v_AmmoTypeDB` | handle | → `DBAmmoType_7_62` | **Calibre.** See the ammo table | Verified |
| `0x7B5` | `v_SpreadSettings` | handle | → `GR_WeaponSpreadDBEntry` | | Verified |
| `0x7BD` | `v_CompatibleAmmos` | u32 count + handles | 1 × `Ammo_ASR_BASE` | → `GR_BulletDBEntry` (tracer and casing FX, see below). Marksman rifles carry two | Verified (count matches the handles in 269/269) |
| `0x7CA` | **`v_fReloadDuration`** | **f32** | **3.25** (MK18 2.95, M4A1 3.1) | **Reload time, seconds** | Verified name. Effect field-reported (Stewart `1344805616635482132`; doxxity's P320 2.0 → 1.7) |
| `0x7CF` | `v_AIController` | handle | → `WeaponAiScriptDBEntry` | | Verified |
| `0x7D8…` | `v_CompatibleAttachmentsSets` | 9 × `CompatibleAttachmentSet` | | Which attachments fit, per category | Verified (next section) |
| after the sets | `m_MarkSet`, `m_Marks` | handles | 3 × `DBMark` | Variant marks Mk1/Mk2/Mk3 | Verified |

**Reload anchor:** `v_fReloadDuration` is the f32 **right after the last `GR_BulletDBEntry` handle**. The handle array is a `u32` count followed by `00` + 8-byte ID per entry, and marksman rifles list two bullets (`Ammo_SNIPER_BASE` and `Ammo_SNIPER_BASE_MarksmanSkill`). So searching for the first bullet ID and reading the next float gives the second handle on those rifles (−503208.0) instead of a reload time. Nemesis's key `AB D8 9A 0F 7A 00 00 00` is `Ammo_ASR_BASE`'s ID, which is why it works on rifles. Using the last handle, 256 of 269 weapons read 0.5–6 s; the rest are LMGs (7–8 s) and drone guns.

## Attachment sets — lane 1's check 6

The DB walk confirms the layout decoded in [`hex-item-swaps.md`](hex-item-swaps.md#what-the-bytes-are-verified-2026-11-30): `u64 0xF80000nn | u32 0x462172E1 | u32 count | count × (00 + u64 ID)`.

- **2,430 sets in the 270 weapons parse cleanly, with 0 failures.** Every weapon has exactly **9 sets**, and the XML export names the array `v_CompatibleAttachmentsSets`.
- **Position is the category.** In 267 of 270 weapons the order is Barrel, Magazine, Muzzle, Rail, Scope, Stock, Trigger, UnderBarrel, then a 9th set that is always empty. Each set holds only one attachment class. There are 281 empty sets in all; for example, three weapons leave a category empty in place instead of dropping it.
- **Per-category counts.** MK18: 1 / 3 / 8 / 5 / 7 / 18 / 2 / 15 / 0. M4A1_SCT: 1 / 3 / 5 / 3 / 7 / 17 / 1 / 14 / 0. The Scout's counts include the 1, 3, 7 and 17 read from Tenebrae's screenshot.

### Trigger IDs (fire modes)

| ID bytes | Record | Fire modes |
| --- | --- | --- |
| `78 7F 55 D4 2F 00 00 00` | `TriggerAttachment_Single_Burst3` | semi + 3-round burst |
| `7A 7F 55 D4 2F 00 00 00` | `TriggerAttachment_Single_Single` | semi only |
| `7C 7F 55 D4 2F 00 00 00` | `TriggerAttachment_FullAuto_Burst3` | full auto + 3-round burst |
| `7D 7F 55 D4 2F 00 00 00` | `TriggerAttachment_FullAuto_Single` | full auto + semi |
| `6B 92 92 0F 7A 00 00 00` | `TriggerAttachment_FullAuto_FullAuto` | |

Others in the DB: `Full_Burst2`, `Single_Burst2`, `Single_Single_HIDDEN`, `Burst3_Single_DPCTD`, `Rocket8`, `TriggerFake`. The swap itself is [`hex-item-swaps.md`](hex-item-swaps.md#variant-b--re-point-or-add-a-weapon-attachment-tenebrae) variant B: overwrite one handle's ID in the Trigger set (the 7th). If the weapon's default trigger is also in `DBWeaponSmith`, change it there too. The *Burst-B-Gone* M110 does exactly that, re-pointing local object `0x65` from `Single_Burst3` to `FullAuto_Single`.

**Duke of Shao's M110 tutorial still applies byte for byte.** The `F8` byte he points to at `0x985` belongs to the header of the M110's Trigger set in today's vanilla DB, and the trigger ID at `0x993` is still `Single_Burst3`.

## Ammo type, ammo cap and magazines

**Calibre** is the `v_AmmoTypeDB` handle. All six player calibres share the high bytes `21 D8 B1 01 00 00`; the first two bytes pick the calibre:

| ID bytes | Record | Max carried (u16 @ `0x38`) |
| --- | --- | --- |
| `6D 06 21 D8 B1 01 00 00` | `DBAmmoType_9mm` | 250 |
| `BD 06 21 D8 B1 01 00 00` | `DBAmmoType_45` | 300 |
| `0A 00 21 D8 B1 01 00 00` | `DBAmmoType_5_56` | 350 |
| `F3 05 21 D8 B1 01 00 00` | `DBAmmoType_7_62` | 350 |
| `31 0B 21 D8 B1 01 00 00` | `DBAmmoType_308` | 120 |
| `4D 0B 21 D8 B1 01 00 00` | `DBAmmoType_12g` | 100 |

Wildcard_Luke's calibre chart and the thread's AK swap (`F3 05` → `0A 00`, 7.62 → 5.56) match these IDs exactly. White IVORson's ".338 pistol" is an MPX re-pointed to `DBAmmoType_308`, the record the TAC50 uses. Its bullet is also swapped to `Ammo_SNIPER_BASE`, and its trigger to `FullAuto_Single`. The ammo-cap meaning of the u16 at `0x38` is KrautFritz's (field-reported); the six values are verified. A `db_inspect.py --diff` of two `DBAmmoType` records reports **no** fields, because the 6 bytes that differ are integers and IDs (see [*Tool notes*](#tool-notes-db_inspectpy---diff)).

**Magazine capacity** is in the magazine records (`MagazineAttachmentDBEntry`), and **magazines are shared between weapons** (KrautFritz). Editing one changes every weapon that uses it. In the 39 records of the common 161-byte size, capacity is a **u16 at `0x8D`**:

| Record | u16 @ `0x8D` |
| --- | --- |
| `Magazine_ASR_STD_BASE` | 30 |
| `Magazine_ASR_STD_20` | 20 |
| `Magazine_DMR_STD_BASE` | 15 |
| `Magazine_SNR_STD_BASE` | 5 |
| `Magazine_LMG_STD_BASE` | 100 |
| `Magazine_HDG_SPEC_P227` | 10 |
| `Magazine_HDG_SPEC_M1911` | 8 |
| `Magazine_STG_SPEC_KSG12` | 14 |

Larger records differ: `Magazine_ASR_EXTENDED_100` (697 B) has its 100 at `0x2A5`. To change **one** weapon's capacity, re-point the handles in its Magazine set (the 2nd set) to a different magazine record (silasinator's advice). AZER0's MK17_CQC file does this, re-pointing three magazine handles (verified by diff). KrautFritz warns that bigger magazines carry a recoil penalty (`1453480326473978018`). The weapon's own `v_iMaxBulletInMagazine` (above) is a second capacity field, and which one wins is untested.

## `GR_BulletDBEntry` is tracer and casing FX, not ballistics

The bullet handle **does not hold damage or velocity.** The 90 bullet records come in three shapes:

- **29 bases (503 B)**, such as `Ammo_ASR_BASE`. Each holds two `GR_BulletDBEntry_TrailFXPack`s (a main-actor tracer and a witness tracer, each with two `TrailFXSetting`s pointing at `Entity xBulletTrail_*`), plus the shell-casing FX handle (`FX_BulletShell_M`). `db_inspect.py --diff` across bases shows only trail parameters changing (`@86`: 220 → 250 → 150 …).
- **60 per-weapon children (31 B)**, such as `Ammo_ASR_223_5-56x45_NATO_M4A1`. Each is just the record's ID, a small header and one shell-casing FX handle.
- **`Ammo_SNIPER_BASE_MarksmanSkill` (647 B).** A child like the 31-byte ones (shell FX `FX_BulletShell_L`) plus a `StatModulation` with six modifiers, read as (additive, multiplier). Outside raid-boss fights: Damage +200 ×1, PenetrationCapital_Base +100000 ×2, RecoilEnergyModifier +0 ×1.7. In raid-boss fights: Damage +500 ×1, Range +100 ×1, PenetrationArmor +100 ×2. This is presumably the Marksman skill's bonus. The values and descriptors are verified; reading the pair as (additive, multiplier) comes from the same class's field names in the XML (`v_fAdditive`, `v_fMultiplier`).

So re-pointing a weapon's bullet (White IVORson's MPX, `Ammo_SMG_BASE` → `Ammo_SNIPER_BASE`) changes its **tracer and casing look**. On a weapon that takes the marksman bullet it also changes the skill bonus. Damage stays in the weapon record (inferred from the bullet records' contents; not tested in game).

## Projectile generators (launchers)

`ProjectileGeneratorDBEntry` (34 records) drives launchers: UBGL, rocket launchers, mortar, the Pathfinder drone, SAM, flare gun. Each holds a `ContextualValue_U32`, a `GR_SpawnEntityDescriptor` (what gets spawned), a `RecoilDescriptor`, and `ExplosionBallisticReaction`s pointing at `GR_DBExplosionParams` and the explosion FX. **None of the three threads edit them.** One `db_inspect.py --diff` (UBGL vs `RocketLauncherRPG7Test`, both 294 B) shows root floats at `@16` (225 → 20) and `@52` (70 → 602), still unnamed. Launcher damage presumably lives in `GR_DBExplosionParams`, which installed mods change (SylG5, [`install-edit-classes.md`](install-edit-classes.md)); that is a lead, not a reading.

## Pivot fields vs their older copies

Several stats appear twice: a plain field near the top (`v_fMuzzleVelocity` 709.15, `v_iOptimalDamage` 42, `v_fOptimalRange` 140.45) and a `_Pivot` field further down (715, 30, 60). Every community edit that reports an effect touches a `_Pivot` field or the fire rate, and fire rate has no pivot copy. The record also carries flags named `m_bNeedPostDeprecateBallisticPivot` and `…RecoilPivot`. Together that suggests the `_Pivot` fields replaced the plain ones (**inferred**). Editing a plain copy and seeing nothing happen would confirm it.

## Posted files checked against vanilla

| File | Result |
| --- | --- |
| ajaxf50's P320 (thread, 2025-03) | Byte-identical to today's vanilla P320, so the record has not changed since March 2025 |
| Duke of Shao's M110 offsets (2024-11) | Still exact (see *Trigger IDs*) |
| White IVORson's MPX | `v_fOptimalRange_Pivot` 40 → 55; UI floats 4896 (`99 45`); trigger `Single_Burst3` → `FullAuto_Single`; ammo `9mm` → `308`; bullet `Ammo_SMG_BASE` → `Ammo_SNIPER_BASE` |
| AZER0's MK17_CQC | Fire rate 550 → 950; three magazine handles re-pointed |
| Siki3110's M4A1_CQC and MK18 | Scope handles re-pointed |
| Tenebrae's AK47 and M4A1 XML (ATK 1.2.8, 2025-10) | Every non-zero field matches today's bytes in order (below) |

## How we know the names (check 7)

Tenebrae's zip (thread `1423456750438191154`, 2025-10-02) holds **ATK XML exports** stamped 1.2.8 (the weapons and the index), 1.2.9 and 1.3.0. Tenebrae says they can't make more. The files are the whole container's entry index plus single records: `GR_WeaponDBEntry` for the AK47 and the M4A1, a scope's unlock group and UI config, four `DBEntryWeaponShootSound`s, and three `SoundBanksLoadOnDemand`. The XML gives every field's **type and order**, but each field name only as a hash (`x46AAF418`).

1. **The names.** CRC32 over ATK's own name dictionary ([`../tools/atk_hashes.py`](../tools/atk_hashes.py)) resolves **158 of the 171** hashed names in the two weapon files: `x46AAF418` = `v_iRateOfFire`, `x3274119A` = `v_fReloadDuration`, and so on. As a check, every resolved name's Hungarian prefix matches the XML's leaf type: `v_i…` integers, `v_f…` floats, `v_e…` enums, `v_b…` bools, `v_c…` the string. The one odd case is `v_iLevelDamageModifierCurve`, which holds an `XCurve` reference. The field names left unresolved are seven bools, two `u8`s, two floats, and the `WeaponAnimatedPartContainerDBEntry` handle's field.
2. **The order.** A scratch aligner walked the XML leaves in order and searched for each value in today's vanilla bytes. **AK47: 160 non-zero leaves matched in order. M4A1: 191.** In each, 3 were "missed", and all are explained: one null handle, plus the two `ContextualValue` defaults that the bytes store after their variations. The aligner skipped the inside of `WeaponSmithData` (781 B on the AK47), because it doesn't parse the 49 `Vector4` camera offsets the XML lists there.
3. **The values.** Both records' values equal today's, so Tenebrae's export and our post-update DB agree for these two weapons.
4. **The index.** The 16 MB container XML is only `AllEntries`, 77,606 references. **48,966** of them (`ReferenceType 0`) are records in our patch DB. **28,352** (`ReferenceType 1`) point outside it; they are mostly `DBUnlockable`, `DBKnowledge*`, `DBShopTransactionRecipe` and `DBVoiceEntry`, which presumably live in the base DB. Our 12,496 records that the index doesn't list are non-`DBEntry` classes (`XCurve`, `FX`, `Entity`, voice nodes). Weapons: 267 in the index, 270 in ours. The three new ones are 25th-anniversary skins (`ASR_M4A1_Tactical_Brown_Skin_25thAnniversary`, `SNR_Victrix_Wolves_25thAnniversary`, `DMR_FRF2_Brown_25thAnniversary`).

Which ATK build or setting produced these exports is unknown, and Tenebrae says they can't be reproduced. The names in ATK 1.3.1's dictionary are what make them readable. The field names now live on this page.

> **This sits awkwardly with [`../docs/14`](../docs/14-ai-and-npc-behaviour.md#2-atk-cannot-decode-these--and-that-is-the-central-constraint) §2**, which found that no class in the decompiled ATK writes a DB record as XML. The files are stamped `tool="AnvilToolkit"` and look like a generic object serializer (`IsManaged`, `DynamicProperties`, `PointerType`), not a per-class `WriteXml`. Both can be true. Which ATK code path produced them is open.

## Tool notes (`db_inspect.py --diff`)

`--diff` works on fixed-size types, and it is how the bullet and launcher diffs above were made. Three limits showed up on weapons:

- **It reports only float-plausible fields.** Integer edits vanish: a posted MP7 edit differs from vanilla in 19 bytes and the tool lists 0 fields, and `DBAmmoType` 5.56 vs 308 differs in 6 bytes with 0 fields. Use a byte-level diff for IDs, `u16`/`u32` stats and handles.
- **It misreads the fire rate.** The `u16` at `0x0E` shows up as a float at `@13` (MK17_CQC "520.6 → 526.8" for 550 → 950).
- **Weapons come in 205 sizes**, so `--diff` is meaningful only between two versions of the **same** weapon (vanilla vs edited), not between two weapons.

These are follow-ups for the tool, not fixed here.

## Contradictions (recorded, not resolved)

1. **Duke of Shao's trigger labels.** His M110 tutorial calls `7C` "semi/burst". The record's name is `FullAuto_Burst3`. His "next F8 entry, 1A" is the next set's local ID; the trigger set is `0x19`.
2. **Mauricio M's 416 ASU recipe runs backwards.** It changes `7D` → `7C` at line `0x930`. Vanilla has `7C` (`FullAuto_Burst3`) at `0x938`, so the edit adds burst, not full auto. Wildcard_Luke's `7C` → `7D` is the one that matches the names.
3. **Mauricio M's "reload speed" label at `0x251`** falls inside the muzzle-velocity variation. Reload is `v_fReloadDuration`, after the bullet array.
4. **"UI only" vs "real" for the `96 45` slots.** See the callout in the gunsmith block.
5. **Byte vs integer damage.** Damage is a `u32`; "max FF" only applies to byte editing.
6. **What the "number before damage" is.** Some thought penetration; it is the FFA override of damage.
7. **sirnicholas0's fire-mode flip** came from an edit in a block no one has mapped. It is unexplained.

## Open questions

- Does the game read the plain (non-pivot) copies at all? (Edit one, test in game.)
- `v_iMaxBulletInMagazine` vs the magazine record's capacity: which one wins?
- The unlabelled gunsmith slots `[5]` and `[6]`, and whether `DBWeaponStatisticEquations` turns this array into the displayed bars.
- `ProjectileGeneratorDBEntry`'s root floats, and where launcher damage lives (`GR_DBExplosionParams`).
- The 13 hashed names ATK's dictionary doesn't resolve.

## Sources

- *Tier 1 Imports* `#mod-tutorials`: White IVORson, [`1343727167598759976`](https://discord.com/channels/1302392670181916722/1343727167598759976/1343727167598759976) (705 messages, 2025-02-24 → 2026-10-23); Duke of Shao, [`1302752877529534575`](https://discord.com/channels/1302392670181916722/1302752877529534575/1302752877529534575) (33 messages) and [`1302753691023052832`](https://discord.com/channels/1302392670181916722/1302753691023052832/1302753691023052832) (6 messages; the attached letter table has slips, such as `n-61` for `6E`, so use any ASCII chart instead); Tenebrae, [`1423456750438191154`](https://discord.com/channels/1302392670181916722/1423456750438191154/1423456750438191154) (6 messages plus the zip).
- Method and the full provenance: the 2026-12-03 (third) entry in [`../meta/research-log.md`](../meta/research-log.md).
- Related: [`hex-item-swaps.md`](hex-item-swaps.md) (handles, attachment sets), [`weapon-attachments.md`](weapon-attachments.md) (adding attachment options), [`community-tutorials.md`](community-tutorials.md).
