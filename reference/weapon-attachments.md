# Reference — Weapon attachments (scopes, lasers, triggers)

How a GRB weapon decides which attachments it can take, and how modders add new ones. It is two edits in two places, and every tutorial on the subject is about keeping them in step:

1. **The gameplay DB says which attachments are *allowed*.** The weapon's `GR_WeaponDBEntry` in `DBContainer` lists them by 64-bit ID, edited in a hex editor. See [`hex-item-swaps.md`](hex-item-swaps.md#variant-b--re-point-or-add-a-weapon-attachment-tenebrae).
2. **The weapon's BuildTables say how each option is *built*:** which mesh, on which skeleton bone, with which tag. These are edited as XML. See [`buildtable-xml.md`](buildtable-xml.md).

> **Sources.** *Tier 1 Imports* `#mod-tutorials`, read 2026-11-30 (replies and screenshots included):
>
> - **Tenebrae**, *adding scope options*: part 1 thread `1328554622906011718` (66 messages) and part 2, its own thread, `1328557678490026065` (130 messages), both 2025-01-13. The Darmflora, spncryn, Gazza2764 and k210. exchanges are in these threads.
> - **jur3uk**, *missing reticle*: thread `1345165233769025661` (2025-02-28, 340 messages through 2026-10-24, pinned).
> - **SamiPuma**, *gun laser via the Siderails table*: thread `1477499333900501133` (2026-02-28, 17 messages).
> - **Tenebrae**, *trigger swap*: thread `1303186014897963068`.
>
> Indexed in [`community-tutorials.md`](community-tutorials.md); provenance in the 2026-11-30 entry of [`../meta/research-log.md`](../meta/research-log.md). Practitioner claims are **field-reported** unless marked verified.

## Where a weapon's files are

| Prefix | What it is | Usually in |
| --- | --- | --- |
| **`WI_`** | The **in-world** weapon: what you carry and see in the field | `DataPC_patch_01` or the base `DataPC.forge` |
| **`WG_`** | The **gunsmith** model: the menu weapon you customise | `DataPC_extra_patch_01` |

"WG is the gunsmith model" (Shadadi_), and swapping only the WG files "leaves the world model wrong" (Pulzar, confirmed by junogrey, 2026-10-06). The two are separate sets of tables. Tenebrae's tutorial edits the **WI** side and says so: "this tutorial did not cover how to make it appear in gunsmith, this is a different set of buildtable in data PC extra."

Inside a weapon's `.data` there is one `EntityBuilder` and a **BuildTable per part category**. Two examples, verified as literal text from ATK screenshots:

```
28726_-_WI_SNR_Paladin9-Echelon.data           1_-_WG_ASR_DDM4V7.data  (DataPC_extra_patch_01)
  0_-_…Echelon.EntityBuilder                      0_-_WG_ASR_M4A1_TAC.EntityBuilder
  1_-_…_PARTS.BuildTable                          2_-_…_PARTS.BuildTable
  2_-_…_BARRELS        3_-_…_SCOPES               5_-_…_MAGAZINES   6_-_…_BARRELS   7_-_…_HANDGUARDS
  4_-_…_RECEIVERS      5_-_…_HANDGUARDS           8_-_…_RECEIVERS   9_-_WG_ASR_UGS_UNDERBARRELS
  6_-_…_GRIPS          7_-_…_UNDERBARRELS         10_-_…_SCOPES     11_-_…_MUZZLES  12_-_…_GRIPS
  8_-_…_STOCKS         9_-_…_SIDERAILS            13_-_…_IRONSIGHTS 14_-_…_SIDERAILS
                                                  4_-_W_Gunsmith_BaseWeapon.Entity, …KinoGraphData, *.Animation
```

Note the mod's container is named `DDM4V7` while its tables are `WG_ASR_M4A1_TAC_*`. Names inside a container don't have to match the container's name.

**Finding the right table is half the work.** Weapons with custom variants keep some tables in the **variant's** `.data`, not the base one. Field reports:

- **ACR:** "all of their parts buildtables are located in the data folder of the custom variants"; add tags to the base model's Entity and Parts tables, but "edit the scopes buildtable in the ACR Brown" (spncryn).
- **HK416:** its SCOPES table is in the *Blackice* variant (KrautFritz). The PARTS table names the variant that shares a missing table (SexyCouchPotato).
- **MK17:** its SCOPES table is in the GRFS or Gargoyle variant. The `extra_patch_01` copies of those are the gunsmith tables (Nemesis, jur3uk, Deef).
- **Any table not in the patch forge:** take the vanilla one from `DataPC.forge` (SB-4).

> ⚠️ **A vanilla copy can shadow your mod.** "you can't have the vanilla weapon file in the patch01 folder as it will overwrite the mod file" (Nemesis). Gazza's invisible scope came from a weapon `.data` moved into the wrong forge (`Resources_Patch_01`). Both fit the ATK repack rule: when two copies of one ClassID share a folder, **the lower leading number wins** ([`../docs/08-naming-conventions.md`](../docs/08-naming-conventions.md)).

## Procedure — add a scope option (Tenebrae)

> ⚠️ **Every procedure on this page ends in a repack. Copy each forge you will repack somewhere
> safe yourself first.** ATK's `Backups\` is not a restore point on a modded install
> ([`docs/14` §6](../docs/14-ai-and-npc-behaviour.md)). For the DBContainer, check the unpack
> folder with `db_patch.py <DB folder> --sync <forge>` before you edit.

Worked example: add the MSR's **Specter** to the **Paladin SNR**. Tools: ATK, HxD, a text editor.

**Part 1 — the DB (allow it).**

1. In `DataPC_patch_01`, unpack `1_-_DBContainerEntry_…`. Open the weapon's `GR_WeaponDBEntry` (`18289_-_Y1E3_SNR_PALADIN9`) and two scope entries in HxD: one the weapon already has (`46674_-_T5XI_SNR_PALADIN.ScopeAttachmentDBEntry`) and the one you want (`46873_-_SPECTER_SNR_MSR`).
2. Search the WeaponDBEntry for the existing scope's ID, its file's **bytes 1–8**. That lands inside the weapon's **scope `CompatibleAttachmentSet`**.
3. Increase the set's **count** by one (`07` → `08`).
4. Append the new scope as a 9-byte Handle, `00` + its 8-byte ID (`00 9A 0C 96 7A E0 01 00 00`), at the **end** of the set, right before the next object's `00 ## 00 00 F8`.

Why those bytes are what they are, offsets included, is decoded in [`hex-item-swaps.md`](hex-item-swaps.md#what-the-bytes-are-verified-2026-11-30). Two gotchas from the replies:

- **The count is hex.** "if it's 10 selection it's not straight *10*, it's 0A. my problem was that when i crashed" (R_). Tenebrae: read it with HxD's data inspector (`UInt8`) and add one.
- **Several new scopes stack.** Append each one before the set's end. "The ## 00 00 F8 is the end of the scope 'section' … So all of them need to be before that point" (Tenebrae).

A broken DB edit shows up as **the game not launching** (spncryn).

**Part 2 — the BuildTables (build it).**

5. Export the weapon's **Entity**, **PARTS** and **SCOPES** tables to XML. Also export the **source** weapon's SCOPES table (`7_-_WI_SNR_MSR_SCOPES`), from `DataPC.forge` if needed.
6. Copy the scope's whole `BuildRow` from the source SCOPES table into the target's. Note its **`Tag`** (`3430543828`, `TagName="WPN_AT_SCOPE_SPECTER"`).
7. In the target's **PARTS** table, add a line to the long `BuildTag` list: a new `ID` (the last one + 1) with that `Tag`/`TagName`. Do the same in the **Entity** table.
8. Compile all three XMLs. Repack the weapon's `.data`, the DBContainer and the forge.

"If you want to add an attachment that isn't a scope, same process. However, do check that the tag isn't already in the list. If it is, only the DBContainer portion is needed."

> **Verified (2026-11-30): a BuildTag's `Tag` is `CRC32(TagName)`.** `zlib.crc32(b"WPN_AT_SCOPE_T5XI") = 288083099`, `…SPECTER = 3430543828`, `…TA31H = 2331027419`, `…G28 = 960388354` and `WPN_AT_MAGAZINE_STANDARD = 2261473796` all match the screenshots. ATK 1.2.10 prints the name where it knows it and the decimal otherwise. 1.3.1 prints unknown names as `x<HEX>` (`TagName="x8AF0A7DB"` = `2331027419`), so **a text search for "scope" finds nothing in a 1.3.1 export**. Search the number instead.

## Skeletons in scope rows — why lasers and magnifiers float

A scope row is more than its mesh. Real rows pair the `GraphicObject` (the scope's LODSelector) with **`Skeleton`** components. These are verified as literal text from several exports:

| Skeleton | ID | Role |
| --- | ---: | --- |
| `WI_AT_Laser_ATPIAL_2Top.Skeleton` | `1475600030954` | the top-rail laser mount most scope rows carry |
| `WI_AT_Laser_ATPIAL_2Side.Skeleton` | `1475600030949` | side variant, on some weapons' rows (Mk17 CQC, M110) |
| `WI_AT_Scope_EXPS3_withMagnifier.Skeleton` | `1377104428131` | the magnifier's own rig, in the EXPS3 + G33 row |

> "All scopes have a laser skeleton ID paired with the actual scope stuff that needs to be present otherwise the laser will float." — Gazza2764. "The magnifier is the same thing so it needs its skeleton added too."

So when a row moves between weapons, its Skeleton components must land in the **target table's** Skeleton columns, whose Index numbers differ from weapon to weapon. The worked fix for a floating magnifier on the HoneyBadger (Gazza and k210., 2025-03-05):

1. Look at the target's columns. Here Index 1 = `GraphicObject` and Index **4** = `Skeleton`.
2. Change the pasted row's laser-skeleton component from `Index="2"` to `4`.
3. The row needs a *second* Skeleton for the magnifier, and the GraphicObject column can't take it. So **add a second Skeleton column**: copy the existing Skeleton column and give it a free Index (any but 1 or 4; k210. used 2). Point the magnifier component at it.
4. Compile. The first try failed with *"The 'List' start tag on line 5 position 6 does not match the end tag of 'BuildColumn'. Line 46, position 6."* The paste had a doubled `</BuildColumn>`. Deleting it fixed the compile, and the magnifier sat correctly.

This is the rule from [`buildtable-xml.md`](buildtable-xml.md): a row component fills the column with its Index, and the column's type decides what it can hold. Darmflora's pinned note says the same in one line: "When copying the scope buildrow, you may need to adjust the index for the skeleton/LODSelector properties. Else it may lead to freefloating rail attachments." Some handguards lack the top-rail bone altogether ("416 ASU etc."); copy the ATPIAL Skeleton component from another scope row. The other explanation, "the model itself might also need a bone attached to its skeleton" (spncryn), went untested.

Related field notes: "The scopes are all tied to one bone", so moving a scope forward is "a skeleton bone edit" (SexyCouchPotato). Gazza thinks a reticle sitting low in ADS is "every gun having their own camera placement as part of the sights". He picks a source weapon of the same archetype instead, as Tenebrae does: "I try to stay in the same archetype".

## The missing-reticle fix (jur3uk) — a row component with no column

Modded scopes on some weapons lose their reticle. jur3uk's fix (pinned, 340 messages) adds **one row component to each affected scope row, with no matching column**:

```xml
<DynamicProperty Index="88">
    <Value Name="DataType" Type="UInt32" HashName="GraphicObject">3966419799</Value>
    <Value Name="Type" Type="UInt32">1179648</Value>
    <Value Name="Unk00" Type="UInt32">0</Value>
    <Handle>
        <Value Name="Value" Type="UInt64" Path="1377104419531">1377104419531</Value>
    </Handle>
</DynamicProperty>
```

> "You don't need to change anything else and use only this dynamic property in buildrow, without top buildcolumn (here is the catch btw..).. Same tehnique is also usable for missing glass, emissive and other materials.." — jur3uk

It works in the field. Users confirmed it, and Nexus mod pages tell people to "apply the Missing reticle?? FIX from jur3uk on Tier 1". It also directly contradicts the rule others state, that a row index must match a column ("a row index without a column can't get in", SamiPuma; Darmflora and Gazza likewise). **What this KB can add:** ATK's compiler never cross-checks row indexes against columns ([`buildtable-xml.md`](buildtable-xml.md#what-atks-xml-compiler-checks--and-what-it-doesnt-verified-from-source)), so a column-less component compiles. That it then *does something* in game is field-reported, many times over. The engine evidently attaches a row's components whether or not a column declares them, at least for `GraphicObject` handles. *(Inferred; that is the open engine question.)*

Refinements and failures from the thread:

- **Which mesh to point at.** KrautFritz: "You have to reference an unmodded scope sliced file … For most people the Paladin9 Scope is not modded". He uses `Index="77"` → `WI_AT_Scope_Paladin9-Echelon_Sliced_LOD0.Mesh` `1685318367003`, and jur3uk and alyemp later recommend that version. jur3uk on the original: "you need to have t5xi scope unmodded, indeed just sliced mesh". Nobody in the thread states what `1377104419531` is; participants treat it as the T5XI sliced mesh. *(Offline check.)*
- **Wrong row = no fix.** Two users who pasted it into the iron-sight row instead of the scope's row saw no change until they moved it.
- **Glass.** The same trick restores missing lens glass: `Index="22"` → `1677776150673` and `Index="33"` → `1881031809481`, "in invoked buildtable", including clothing and helmet tables and magazine tables for blue windowed mags (jur3uk, Deef).
- **Unresolved:** glass missing in ADS on a modded SpecterDR whose `.data` ships a glass material no table references (Defalt).

## Lasers and other rail parts (SamiPuma)

The same row model drives the **Siderails** table. To put a mod's laser on a gun:

1. Find the gun mod's `.data` whose name starts with **`WG`** and has no `LOD` in it (e.g. `1_-_WG_ASR_DDM4V7`). Double-click it and open its `SIDERAILS` BuildTable as XML.
2. Paste the laser mod's posted IDs into a siderail row. "If it ends in .mesh add it there / if it ends in .skeleton, add it to the line underneath it."
3. Compile, then repack the `.data` and its forge.

His screenshot shows the shape: a row with `Weight 0.2`, a `GraphicObject` → `WG_AT_Laser_RangeFinder_LOD0.Mesh` `1475599229025`, and a `Skeleton` → `WG_AT_Laser_MAWL.Skeleton` `1475600030391`. In that row the Skeleton component sits *above* the mesh, not underneath. The text says the gun `.data` "usually" goes in `DataPC_Patch_01`, but the screenshot's is in `DataPC_extra_patch_01`. Note too that a `WG_` table is the gunsmith side (above).

- "Yes any gun parts except for muzzle attachments. Those aren't dealt through buildtables but rather replacement of the vanilla mesh and textures" (SamiPuma, 2026-10-07).
- Unanswered in the thread: a stock moved between two KAC rifles that shows in Gunsmith but not on the in-world model. This fits the WG/WI split above. *(Inferred.)*

## Contradictions (recorded, not resolved)

1. **Row-only components.** "Must match a column" (Darmflora, Gazza, SamiPuma) against "without top buildcolumn" (jur3uk, KrautFritz, the glass fix, and a VKS SCOPES table that declares only column 1 yet carries `Index="88"` in all seven rows). ATK compiles both. The game honours at least the latter.
2. **Where `WI_ASR_R4C`'s SCOPES table lives.** jur3uk's opener says `DataPC_patch_01`. Others found 28741 only in `DataPC.forge`, with no SCOPES table in it. The SCOPES table's own `AssociatedEntityBuilder` path names `WI_ASR_R4C_Brown`, a variant. "Usually … DataPC_Patch_01 … depends on mod" (jur3uk).
3. **Copy the weapon file into the patch forge, or not.** Step 5 says to take it from `DataPC.forge` if needed. Nemesis warns a vanilla copy in patch01 overrides the mod's. Tenebrae later says a copy already in Resources "probably not" needs copying.
4. **`Type` vs `Index`.** To fix a mis-filled component, k210. proposed changing `Type 1179648` to `1835008`; Gazza changed the `Index` instead, and that worked. The rule from bytes is that columns declare with `1835008` (Reference) and rows fill with `1179648` (Handle), so Gazza's was the right lever.
5. **Does the source weapon matter?** Tenebrae: "No", but he stays within one archetype. R_ got a glitched EXPS3 copying from the Mk14 to the SRS-A1, and it was fixed by copying from the Mk14 *Assault*, which has a riser.

## Open questions and offline checks

- What `1377104419531` is (participants imply the T5XI sliced mesh). Resolve it against the base forge.
- Whether ATK's 1.3.1 export can be searched by `TagName` at all once names resolve, or only by number.
- The gunsmith (`WG_` / `DataPC_extra`) half of adding a scope. Nobody has written it up: "Same principle, I let you figure it out" (Tenebrae).
- The other `CompatibleAttachmentSet`s in a `GR_WeaponDBEntry` (counts 1, 3, 7, 10, 17 seen). Which set is which category is visible only by the attachments' IDs.
