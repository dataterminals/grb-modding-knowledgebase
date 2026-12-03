# Reference — Hex item swaps (re-pointing 64-bit object references)

A whole class of GRB gameplay mods needs **no ATK export, no XML, and no art**: you open a record in a hex editor and overwrite an 8-byte object reference with a different object's ID. That's it. Swapping the bandage slot for a syringe, the thrown bullet casing for a strike designator, bullet drop for syringes — all the same edit.

Three variants of the edit are documented here. All three rest on the same fact: **an object's ID is the 8 bytes at offset 1 of its file.**

| Variant | What changes | Example |
| --- | --- | --- |
| **A** — re-point a reference | one 8-byte ID *inside* a record | bandage slot → syringe (the procedure below) |
| **[B](#variant-b--re-point-or-add-a-weapon-attachment-tenebrae)** — re-point or **add** a weapon attachment | one ID in a weapon's `CompatibleAttachmentSet`, or a new 9-byte entry plus a count | trigger semi/burst → semi/full; add a scope |
| **[C](#variant-c--re-identify-a-resource-animation-swaps)** — re-identify a resource | a resource's *own* ID, so it stands in for another | knife takedown → bush takedown |

> **Source:** *Tier 1 Imports* `#mod-tutorials` thread **"How to swap out bandage slot for another item (and do hex item swaps in general)"** by **spncryn** (message `1481311357134704753`, 2026-03-11), requested by *steven*; with a critical clarification from **Tenebrae** in-thread. Byte values quoted below are spncryn's, read directly from the post. Provenance: [`../meta/research-log.md`](../meta/research-log.md).

## Why this works (and what it confirms)

[`../docs/03-data-and-resources.md`](../docs/03-data-and-resources.md) establishes that GRB data is a graph of **64-bit file IDs**, and that a BuildTable is "essentially a node graph of references." DB records are the same idea: a container record holds the IDs of the objects it points at. **Change the ID, change what it points at.**

spncryn states the principle plainly:

> "bytes 1-8 … are the ID of the object. *This information is very important for nearly all hex-based editing.*"

The three IDs used in the worked example decode as **little-endian uint64**, and land squarely in the same magnitude range as `ClassID`s verified elsewhere in this KB:

| Object | Bytes | LE uint64 |
| --- | --- | ---: |
| `DBItemSetting_HealingItemEssence_Bandages.DBToolSetting` | `53 D0 C7 E7 64 01 00 00` | `1532896989267` |
| `HealingItemEssence_HealingSyringes.HealingItemEssence` (Mk. 1) | `51 77 EB 97 43 01 00 00` | `1389823227729` |
| `HealingItemEssence_HealingSyringesUpgraded.HealingItemEssence` (Mk. 2) | `5B B4 BE B4 89 01 00 00` | `1690954544219` |

Compare verified ClassIDs from elsewhere in the KB: `1707208440119`, `1778867967382`, `1661865036083`. Same space, same encoding, same order of magnitude — **independent corroboration of the ID model from a completely different direction.** Note the shape: the high bytes are `00 00`, so IDs are typically ~10¹¹–10¹³ and the last two bytes of the 8 are always zero. That's what makes them easy to spot by eye in a hex dump.

> **✅ Offset — resolved 2026-09-16: spncryn is exactly right.** An ATK-unpacked resource file is `[FileHeader][payload]`, and the FileHeader is one `0x00` byte for almost every resource, so the ClassID occupies **bytes 1–8** (counting from 0). Verified from ATK's source and on real files: ATK's unpacked `1_-_PLAYER_SkelAddons.BuildTable` is a `00` byte followed byte-for-byte by the resource's payload. The one exception is a resource whose header starts `0x01` (it carries an object-block-allocator table — seen on 17 `Animation` records); there the header is `8 + 12N` bytes and the ClassID follows it. Layout: [`resource-type-ids.md`](resource-type-ids.md).

## Where item objects live

Two locations, and knowing which is which is most of the battle:

| Container | Holds | Example |
| --- | --- | --- |
| **`Game Bootstrap Settings`** (`0_-_Game Bootstrap Settings.data`) | The **slot/tool settings** — the wrapper that says "this wheel slot is a healing item" | `DBItemSetting_HealingItemEssence_Bandages.DBToolSetting` |
| **`DBContainer`** (e.g. `1_-_DBContainerEntry_0X104634F921.data`) | The **item objects themselves** — "nearly all of these can be found in DBContainer" | `HealingItemEssence_HealingSyringes.HealingItemEssence` |

Both sit inside `DataPC_patch_01.forge\Extracted`. `0_-_Game Bootstrap Settings.data` is the same entry documented in [`../docs/03-data-and-resources.md`](../docs/03-data-and-resources.md); this is the first place in the KB it's had a *purpose* attached.

Observed resource extensions, new to the KB: **`.DBToolSetting`**, **`.HealingItemEssence`**. Note also `DBContainerEntry_0X104634F921`: the `0X…` suffix is the entry's **own 64-bit ID** (`0x104634f921`), and the whole string is the name stored in the forge's own index, not something ATK adds (verified 2026-12-01) — not a name hash. (The kilt's `Cloth_0X193A6210EB9` is ClassID `1733659004601` = `0x193A6210EB9` the same way.)

## The procedure

> ⚠️ **Before any repack on this page, copy the live forge somewhere safe yourself.** ATK's
> `Backups\` is not a restore point on a modded install ([`docs/14` §6](../docs/14-ai-and-npc-behaviour.md)).
> For a DB container, first check the unpack folder with `db_patch.py <DB folder> --sync <forge>`.

Worked example: make the bandage slot dispense the **Syringe Mk. 2**. (In the original the slot has already been swapped to the Mk. 1 by the *Various Tweaks* mod's "Item wheel swap" component; the files are near-identical without it.) The only tool needed is a hex editor — **HxD** in the original.

1. **Find the container record** — the thing whose reference you're going to re-point. Here: `DBItemSetting_HealingItemEssence_Bandages.DBToolSetting`, in *Game Bootstrap Settings*. Open it in HxD.
2. **Find the object currently in the slot** — what you're swapping *out*. Here the Mk. 1 syringe, `HealingItemEssence_HealingSyringes.HealingItemEssence`, in *DBContainer*. Open it and **copy its first 8 bytes** (`51 77 EB 97 43 01 00 00`).
3. **Find the object you want instead** — what you're swapping *in*. Here `HealingItemEssence_HealingSyringesUpgraded.HealingItemEssence`. Note its first 8 bytes (`5B B4 BE B4 89 01 00 00`).
4. **Back in the container record, search for the step-2 bytes.** `Ctrl+F`, datatype **Hex-values**, direction **All**.
5. **Replace every hit with the step-3 bytes.** HxD shows altered bytes in red; they return to black once saved.
6. Save.
7. ⚠️ Repack the folders back into `.data` as usual — inner container first, then the forge ([`../docs/07-modding-workflow.md`](../docs/07-modding-workflow.md)).

That's the entire technique. Everything else is knowing which two files to open.

## ⚠️ The gotcha that costs people days

**The item wheel icon does not change. The function does.**

This is not in the original steps and it derailed the requester for several days — he swapped correctly, saw the Mk. 1 icon still sitting there, concluded it had failed, and started hex-editing at random trying to fix a mod that was already working. Tenebrae's diagnosis:

> "The guide probably should have clarified that the appearance on the item wheel won't change, but the function will. Think of it this way — it looks like a duck, but it quacks like a lion. … I'd recommend actually using the item and see if the functionality has changed."

Confirmed by the requester once he actually used it: *"i actually tested it and it worked!!!!"*

**Test by using the item, not by looking at it.** If you want the icon and name to match, that's a separate job — see [`../docs/12-localization-and-text.md`](../docs/12-localization-and-text.md) for text and the UI-map resources for icons.

## What can and can't be swapped

| Swap | Status |
| --- | --- |
| Bandages → syringe (Mk. 1 / Mk. 2) | ✅ the worked example |
| Bullet drop ↔ syringes | ✅ "exact same method" (spncryn) |
| Bandages → ration; bullet casing → strike designator | ✅ offered as practice exercises |
| Blowtorch ↔ rations | ✅ possible per Tenebrae, though a user attempting it got greyed-out unusable rations — i.e. **easy to get wrong** |
| **Stealth camo** → anything | ❌ "Highly unlikely, as its activation mechanics are very different from the other objects" (spncryn) |

The pattern: objects that share an **activation model** swap cleanly; ones with bespoke activation don't.

> **Learn it on the documented case first.** From the thread, to a user who jumped straight to their own swap and got broken items: *"Can you follow the guide as written for the items it talks about? If the answer is no, then trying on something else is probably never going to work because the fundamentals aren't there."* (Tenebrae)

## Variant B — re-point or add a weapon attachment (Tenebrae)

> **Source:** *Tier 1 Imports* `#mod-tutorials`, **Tenebrae**, *DBContainer trigger swap*, thread `1303186014897963068` (2024-11-04, 15 messages, 9 screenshots). It is a repost of a July 2023 tutorial from the ATK server: "I had just finished being the first person (that I know of) that had ever edited a DB file." Its follow-up, *adding* scopes, is thread `1328554622906011718`; the BuildTable half of that is in [`weapon-attachments.md`](weapon-attachments.md). The hex rows quoted below are read from Tenebrae's HxD screenshots.

**The trigger swap** turns the M4A1 Scout from semi/burst into semi/full:

1. In `DataPC_patch_01`, unpack `1_-_DBContainerEntry_0X104634F921.data` (55 MB in 2023; same name in 2025 listings).
2. Search `m4a1*sct` and open **`18287_-_ASR_M4A1_SCT.GR_WeaponDBEntry`** and **`51437_-_DBWeaponSmith_AttachmentPerWeaponSetting_M4A1SCT.…`** in HxD.
3. Search `trigger*attachment` and open the current and wanted triggers: `46054_-_TriggerAttachment_Single_Burst3.TriggerAttachmentDBEntry` and `46057_-_TriggerAttachment_FullAuto_Single.TriggerAttachmentDBEntry`.
4. Copy each trigger's ID: **its bytes 1–8**, `78 7F 55 D4 2F 00 00 00` and `7D 7F 55 D4 2F 00 00 00`. Tenebrae searched only the first six bytes.
5. In the WeaponDBEntry, replace the old ID with the new one. In the screenshot only one byte changes, at `0x997` (`78` → `7D`).
6. Do the same in the DBWeaponSmith file, **if the ID is there**. Tenebrae's correction downthread: "Consider the Weaponsmith file as the 'default' attachments on a weapon. Only some weapons have a suppressor equipped by default. … if it doesn't appear in the weaponsmith file, just skip that step."
7. Repack.

The same edit swaps **suppressors** ("I was able to swap a suppressor in-game", Umbra1-1; "Same process", Tenebrae). **Gotcha:** "If the weapon does not have a sound file for the firemode you are adding (like trying to make a full auto m1911) then the weapon will make no sound while firing. Enemies will still be alerted." The game card in the last screenshot shows the Scout with single and full-auto lit.

### What the bytes are (verified 2026-11-30)

Read against the record layout this KB already decodes (`u8 0 | u64 ID | u32 CRC32(class)` object headers, `0xF80000nn` file-local IDs, Handles written as `u8` + `u64`), with class names resolved through ATK's own name dictionary ([`../tools/atk_hashes.py`](../tools/atk_hashes.py), 276,087 names):

```
TriggerAttachmentDBEntry file
0x00  00                          FileHeader
0x01  78 7F 55 D4 2F 00 00 00     the trigger's own ID (u64 LE)
0x09  60 70 34 D6                 CRC32("TriggerAttachmentDBEntry") = 0xD6347060  ✓
      …embedded objects inside it resolve as StatModulation (0x3FAF7EA2),
      WeaponAttachmentSmithData (0xA10B8543), TriggerAttachmentDBEntry_SettingPerMode
      (0x7DECF6FC), TriggerModeDescriptor (0x9E399ECD)  ✓

GR_WeaponDBEntry, 0x986…
00 | 19 00 00 F8 00 00 00 00 | E1 72 21 46            | 01 00 00 00 | 00 78 7F 55 D4 2F 00 00 00 | 00 | 1A 00 00 F8 …
u8 | local ID 0xF8000019    | CompatibleAttachmentSet | count = 1   | Handle: u8 + u64 trigger ID | next object's header
```

`0x462172E1` is **`CRC32("CompatibleAttachmentSet")`**. A weapon's DB entry holds one such set per attachment category: **a `u32` count, then that many Handles**. The same file shows sets with counts 1, 3, 7 and 17 (`0x11`). In the count-7 set at `0x894`, the seven 9-byte entries end exactly where the next object's header begins (`0x8DB`/`0x8DC`). So:

- **Swapping** an attachment (Tenebrae's trigger, Umbra1-1's suppressor) overwrites one Handle's 8 ID bytes. The file size doesn't change.
- **Adding** an option (Tenebrae's scope tutorial, [`weapon-attachments.md`](weapon-attachments.md)) bumps the set's `count` by one and inserts a 9-byte Handle at the set's end. His "look backwards until `[##] 00 00 F8`" finds the set's header (its `0xF80000nn` local ID). The "first string after this" is the class hash, followed by the count he increments. The "ID string `[00 ## ## ## ## ## ## 00 00]`" is the Handle encoding: a `00` byte plus the 8-byte ID. It is also, byte for byte, the first 9 bytes of the attachment's own file (`FileHeader` + ID), which is why copying "byte 00 until byte 08" works. Inserting bytes changes the record's length. That this survives repack is field-proven by everyone who has followed the tutorial.

A DB walk over all 270 weapons confirms this set layout: 2,430 sets, 9 per weapon, with position giving the category. The rest of the weapon record (fire rate, damage, reload, calibre, magazines, trigger IDs) is mapped in [`weapon-stats.md`](weapon-stats.md#attachment-sets--lane-1s-check-6).

## Variant C — re-identify a resource (animation swaps)

> **Source:** *Tier 1 Imports* `#mod-tutorials`, **spncryn**, animation-swap tutorial, thread `1382120711602307112` (2025-06-10, 68 messages through 2026-10-06), with the step screenshots at `1382123356144402573` and `1382124289674711170`. The example mod is spncryn's *Moar Takedowns* (thread `1330333206930522274`).

Variants A and B change **what a record points at**. This one changes **what a resource *is***. The new resource takes over the old one's ID, so everything that pointed at the old one now gets the new one.

1. Animations are `.Animation` files in **`24_-_MIS_Y2E4_Katya_Maksimov.data`** in `DataPC_patch_01` (`mc` = player character, `nme` = enemies, `tm8` = teammates, `cqc` = takedowns; facial animation is separate). Some animations come in **pairs**: every takedown has a player half (`mcm_…`) and an NPC half (`npc_…`).
2. In the **old** animation (`mcm_CQC_Knife_stealth_back`), search Hex-values for **`7F 06 A3 0F`** and copy the **8 bytes before it** (`EE 07 33 BE 7F 01 00 00`).
3. In the **new** animation (`mcm_CQC_FromBushes_back`), find the same marker and overwrite the 8 bytes before it (`AB 1B 3A BE 7F 01 00 00`) with the old animation's.
4. Do the same for the other half of the pair.
5. Rename the edited file to the old file's name, so it replaces it, and repack Katya, then `DataPC_patch_01`.

> **Verified (this KB, 2026-11-30):** `7F 06 A3 0F` is **`CRC32("Animation")` = `0x0FA3067F`** in little-endian. HxD's own inspector in the screenshot reads it as `262342271`, and it is already in [`resource-type-ids.md`](resource-type-ids.md). So "the 8 bytes before it" are the object header's **`u64` ClassID**: `0x17FBE3307EE` = `1648163489774` for the knife takedown, `1648163953579` for the bush takedown. This is the same `ID | class hash` header as the trigger above, at `0x8C`/`0x94` here because `Animation` resources can carry the longer allocator-table header ([`resource-type-ids.md`](resource-type-ids.md), and the offset note at the top of this page).

**spncryn's open question, answered.** "I'm not entirely sure how this works, you may be able to get away with renaming the leading number to `1_-_` … feel free to let me know if it works." It should, and the mechanism is ATK's, not the engine's. After the edit, the new file and the old one carry **the same ClassID**, and ATK's repack keeps only the **lowest-numbered** copy of a ClassID in a folder, silently dropping the rest (verified 2026-09-16, [`../docs/08-naming-conventions.md`](../docs/08-naming-conventions.md)). So `1_-_…` beats the vanilla `3950_-_…`, and renaming to the old file's exact name overwrites the vanilla file on disk. Either way only the edited resource reaches the container. *(Mechanism verified; not yet tested on an animation in game.)*

Field notes from the thread:

- **Skeleton mismatch, disputed.** An emote swapped to a civilian smoking animation contorted the player. spncryn: "Likely because the civilian skeleton is different from the player skeleton." simmssity later got an NPC smoking animation working ("Might not be a skeleton issue afterall … Just had to find the correct file"), though it lacks the cigarette and locks you in until you fast travel.
- **Not every animation is in Katya.** "there are data files outside of the katya file that contain animations" (simmssity).
- Swapping Nomad's idles into emotes "works perfectly fine" (The Dark Messiah). `mcm_fm_std` / `mcm_fm_crh` = standing / crouched.
- Unanswered failures: a back-stealth → slope takedown swap that left the player and NPC "merging" and stuck. And an ATK console error after re-inserting an animation, *"count ('-2122219368') must be a non-negative value"* on `95_-_mca_emote_Karambit_Taunt.Animation`, though the repack then reported success.

## Open questions

- ~~The exact byte offset of the ID within these DB resource types.~~ **Resolved 2026-09-16** — bytes 1–8, as spncryn says (see the callout above).
- Why the swap works from the `DBToolSetting` side in *Game Bootstrap Settings* while the parallel `DBItemSetting_HealingItemEssence_HealingSyringes.DBToolSetting` in *DBContainer* is left untouched — spncryn poses this as an exercise rather than answering it.
- Whether the icon can be re-pointed by the same technique (a UI-map reference elsewhere in the record), which would close the "looks like a duck" gap.
- What determines swap compatibility, beyond the informal "similar activation mechanics."
