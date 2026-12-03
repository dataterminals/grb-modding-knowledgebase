# Reference — BuildTable XML (ATK export format)

> **Status:** First structural reference for GRB BuildTables. Derived 2026-08-09 from **two screenshots of a real ATK XML export** (`0_-_TP_Pants_511Apex.xml`, `tool="AnvilToolkit" toolVersion="1.2.10"`) posted by **SAMIEVILPUMA** in *Tier 1 Imports* `#mod-tutorials`, thread *"Super short and simple way to move mods to another slot"* (message `1414435798090256437`, 2025-09-08; attachments `Screenshot_2025-06-17_211627.png` / `…211641.png`). **Element and attribute names below are read directly off those exports and are verified as literal text.** Their *semantics* are largely **inferred** and flagged where so. Provenance: [`../meta/research-log.md`](../meta/research-log.md) (2026-08-09).

> **Extended 2026-11-30** from **spncryn's BuildTable tutorial**, which is not in `#mod-tutorials` at all. It's an answer inside the `#help-with-mods` thread *"How To Change A Mods Model Choice?"* (thread `1328500299387900066`, opened by Deef 2025-01-13; tutorial messages `1328506746540658710`–`1328520406620966952`; 684 messages through 2026-05-22, all read, screenshots included). It's the "thorough" tutorial SamiPuma points to, and this KB had marked it "not yet found" since August. More ATK exports from that thread, from SamiPuma's laser tutorial and from MercerBlack's sling edit gave several further real samples, so the elements below are no longer attested by one pants export alone. The compiler's behaviour was checked against **ATK 1.3.1's decompiled source** (`BuildTable`, `BuildRow`, `BuildColumn`, `Handle`, `PropertyReader`, `PropertyRegistry`, `ScimitarClassReader`).

[`docs/03-data-and-resources.md`](../docs/03-data-and-resources.md) describes a BuildTable as the "recipe" that assembles an item from parts, and notes ATK can export one to XML. This file documents **what that XML actually looks like** — which matters because the community's standard technique for moving a mod between gear slots is a copy-paste inside this XML.

## Getting the XML in and out of ATK

| Direction | Action |
| --- | --- |
| **BuildTable → XML** | Double-click the `.buildtable` in ATK → it prompts to save → ATK writes a sibling `.xml` **in the same folder as the buildtable**. |
| **XML → BuildTable** | Right-click the `.xml` in ATK → **Compile**. ATK overwrites the existing BuildTable, or creates a new one, from the edited XML. |

Then repack normally: the inner container first (`TEAMMATE_Template`), then the outer forge (`DataPC_patch_01`). See [`../docs/07-modding-workflow.md`](../docs/07-modding-workflow.md).

> ⚠️ **Back up `DataPC_patch_01.forge` yourself before any repack on this page.** ATK's `Backups\`
> holds the oldest state it ever saved, not your modded one, so it is not a restore point on a
> modded install ([`docs/14` §6](../docs/14-ai-and-npc-behaviour.md)).

## Document skeleton (verified — names as they appear)

```xml
<?xml version="1.0" encoding="utf-16"?>
<?info tool="AnvilToolkit" toolVersion="1.2.10" type="0"?>
<BuildTable ID="1778867967382">                        ← real 64-bit resource ID. NEVER copy this line.
  <List Name="ForceBuilTableTOCOrder" Type="FileReference" />   ← sic: "Buil", ATK's own spelling
  <List Name="BuildColumns">
    <BuildColumn ID="4160749568" Index="1">
      <Value Name="Pass" Type="Enum" EnumName="BuildColumnPass"
             ValueName="PropertyModifications2">5</Value>
      <PropertyPath Name="TargetProperty" ID="4160749569">
        <List Name="Nodes" />
        <Value Name="TargetMustBeUnique" Type="Bool">True</Value>
        <Value Name="SetWholeArray"      Type="Bool">False</Value>
      </PropertyPath>
      <List  Name="EntityPositionSelections" Type="ScimitarClass" />
      <Value Name="HasTableRef" Type="Byte">1</Value>
      <List  Name="Components" Type="DynamicProperty">
        <DynamicProperty>
          <Value Name="DataType" Type="UInt32" HashName="GraphicObject">3966419799</Value>
          <Value Name="Type"     Type="UInt32">1835008</Value>
          <Value Name="Unk00"    Type="UInt32">0</Value>
          <Reference>
            <FileReference Name="Value" IsGlobal="0" Path="0">0</FileReference>
          </Reference>
        </DynamicProperty>
      </List>
    </BuildColumn>
    <BuildColumn ID="4160749570" Index="2"> … HashName="BuildTable">585940579 … </BuildColumn>
    <BuildColumn ID="4160749572" Index="10"> … </BuildColumn>
  </List>

  <List>                                               ← BuildRows
    <BuildRow>
      <List>
        <DynamicProperty Index="13">
          <Value Name="DataType" Type="UInt32" HashName="GraphicObject">3966419799</Value>
          <Value Name="Type"     Type="UInt32">1179648</Value>
          <Value Name="Unk00"    Type="UInt32">0</Value>
          <Handle>
            <Value Name="Value" Type="UInt64"
                   Path="DataPC\TP_Holster_Omnivor\TP_Holster_Omnivor.LODSelector">1661865036083</Value>
          </Handle>
        </DynamicProperty>
        <DynamicProperty Index="18"> … FTP_Casper_Holster.LODSelector">1746200992799 … </DynamicProperty>
      </List>
    </BuildRow>
  </List>

  <Value Name="ShuffleSelection" Type="Bool">False</Value>   ← copy boundary (see below)
  <BaseObject Name="DefaultSelections">
    <RowSelector ID="4160749580">
      <Value Name="BuildColumnMask"  Type="UInt32">0</Value>
      <Value Name="StableRandomSeed" Type="UInt32">0</Value>
      <BaseObject Name="SelectedTags">
        <BuildTags Name="Value" ID="4160749581"><List Name="Tags" /></BuildTags>
      </BaseObject>
      <List Name="Selections" />
      <Handle Name="AssociatedEntityBuilder">
        <Value Name="Value" Type="UInt64"
               Path="DataPC\TEAMMATE_Template\TP_Pants_511Apex.BuildTable">1778867967382</Value>
      </Handle>
      <List Name="AdditionalTables" />
    </RowSelector>
  </BaseObject>
  <Value Name="IgnoreDefaultSelectionsWhenUsingTags" Type="Bool">False</Value>
  <Value Name="AlwaysMergeDefaultSelections"         Type="Bool">False</Value>
  <Value Name="DynamicTable"                         Type="Bool">True</Value>
  <Value Name="x73B5D0A0"                            Type="Bool">False</Value>
  <List  Name="x67660D91">
    <Handle><Value … Path="DataPC\BODARK_RIFLEMAN_CAMO\tag_MAL.BuildTable">516281366872</Value></Handle>
    <Handle><Value … Path="DataPC\BODARK_RIFLEMAN_CAMO\tag_FEM.BuildTable">516281366871</Value></Handle>
  </List>
</BuildTable>
```

## Two ID spaces — don't confuse them (verified)

This is the single most important structural fact in the file, and it is why the slot-move procedure works.

| Where | Example | What it is |
| --- | --- | --- |
| `<BuildTable ID="…">` (root) and every `Handle`/`FileReference` value | `1778867967382`, `1661865036083` | A **real 64-bit resource ID** — the embedded `ClassID` (see [`../docs/03-data-and-resources.md`](../docs/03-data-and-resources.md)). Identity. Global. |
| `ID=` on `BuildColumn`, `PropertyPath`, `RowSelector`, `BuildTags` | `4160749568`…`4160749581` | A **file-local object handle**, allocated as a sequential counter. |

> **Verified:** the inner `ID`s are consecutive values starting at **`0xF8000000`** — `4160749568 = 0xF8000000`, `…569 = 0xF8000001`, `…570 = 0xF8000002`, `…580 = 0xF800000C`, `…581 = 0xF800000D`. They are per-file serialization handles, not resource IDs, and carry no meaning outside the document.

So the root `ID` line says *"which BuildTable this is"* — i.e. which item slot the game resolves — while everything under it says *"what that slot builds."* Swapping the body while keeping the root ID is exactly how you move a mod onto a different slot.

Note that `AssociatedEntityBuilder` near the bottom **re-states the root ID** (`1778867967382`) with a resolved path. It travels with the *original* slot, which is why the tail is left alone.

## Resolved `Path=` strings (verified)

ATK resolves handle targets to readable logical paths of the shape **`DataPC\<Container>\<Name>.<Type>`**:

```
DataPC\TEAMMATE_Template\TP_Pants_511Apex.BuildTable
DataPC\TP_Holster_Omnivor\TP_Holster_Omnivor.LODSelector
DataPC\FTP_Casper_Holster\FTP_Casper_Holster.LODSelector
DataPC\BODARK_RIFLEMAN_CAMO\tag_MAL.BuildTable
DataPC\BODARK_RIFLEMAN_CAMO\tag_FEM.BuildTable
```

Two things this independently confirms:

- **`TEAMMATE_Template` really is the container worn-gear item definitions route through** — previously established from mod folder names ([`mod-anatomy.md`](mod-anatomy.md)); here it appears inside live data, on a *pants* BuildTable. Reinforces that the "TEAMMATE" name is misleading and covers player gear.
- **Gender variants are handled by tag BuildTables**, `tag_MAL` / `tag_FEM`, carried in a list of `Handle`s at the document tail (IDs `516281366872` / `516281366871` — consecutive). This is the mechanism behind the `TP_`/`FTP_` pairing documented in [`mod-anatomy.md`](mod-anatomy.md).

## `DynamicProperty.DataType` is a CRC32 type id (verified)

`DataType` carries the **same 32-bit type-id space** as a `.data`'s typed-resource records — `CRC32(typeName)` — with ATK resolving it in the `HashName` attribute:

| Value | `HashName` | Check |
| ---: | --- | --- |
| `3966419799` | `GraphicObject` | `zlib.crc32(b"GraphicObject") = 3966419799` ✓ |
| `585940579` | `BuildTable` | already verified in [`resource-type-ids.md`](resource-type-ids.md) ✓ |

So a `DynamicProperty` is *"a slot of type T, pointing at resource R"*. See [`resource-type-ids.md`](resource-type-ids.md) for the full id↔type table and the method.

## Field notes (inferred unless marked)

| Element / attribute | Reading |
| --- | --- |
| `ForceBuilTableTOCOrder` | Spelled **`Buil`**, exactly as ATK 1.3.1 writes it (`BuildTable.WriteXml`). This page spelled it `Built` until 2026-11-30. A `FileReference` list. Name implies an explicit **table-of-contents ordering** override for built tables. Empty in every sample seen, and 0 on `PLAYER_Template`'s EntityBuilder, base and patch (research log, 2026-09-09). *(meaning inferred)* |
| `BuildRow` `ID`, `Weight`, `Tag`, `PossibleTags` | Every row seen in 1.2.10+ exports carries a file-local `ID`, a `Weight` (Single), a `BuildTag Name="Tag"` and a `BuildTags Name="PossibleTags"`. ATK 1.3.1's `BuildRow.ReadXml` **requires** the `ID` attribute (`XmlConvert.ToUInt64(GetAttribute("ID"))`). **Gendered gear has two rows**: male (`Weight 1`, `PossibleTags` `6356704`, an Index-2 `BuildTable` component → `tag_MAL` `516281366872`) and female (`Weight 0`, `PossibleTags` `1452062881`, → `tag_FEM` `516281366871`). Seen on the Taclite vest, a pants table and the Blackhawk backpack. Weapon part rows carry `Weight 0.2` and their own tags. *(Values verified as literal text from screenshots; the selection semantics are inferred.)* |
| Row components can be `Reference`s too | The 2026-09-16 note below says columns declare with a `Reference` and rows fill with a `Handle`. That holds for mesh and skeleton components. But the **Index-2 `BuildTable` component in a row** is written `Type 1835008` (`0x1C0000`) with a `<FileReference … Path="516281366872">516281366872</FileReference>`. That's a Reference carrying a real ID (backpack export, msg `1554206439231201350`). Material-parameter rows carry an inline value (`Type 0x0D0000` Vector4, `DataType 0`; see [`../docs/16-gear-colour-camo-and-dirt.md`](../docs/16-gear-colour-camo-and-dirt.md)). |
| `BuildColumn` `Index` | Observed `1`, `2`, `10` — sparse, so the index is a **meaningful column number**, not a position. **Verified 2026-09-16:** a row's `DynamicProperty Index="N"` fills the column with `Index="N"` — `PLAYER_SkelAddons` declares five `Skeleton` columns (Index 1–5) and its row fills them at 1, 5, 2, 4, 3. |
| `Pass` = `PropertyModifications2` (`5`) | Enum `BuildColumnPass`; which build pass the column applies in. *(inferred)* |
| `PropertyPath` / `Nodes` / `TargetMustBeUnique` / `SetWholeArray` | Addresses the target property the column writes into. `Nodes` empty in this sample. *(inferred)* |
| `HasTableRef` (Byte) | `1` on the columns seen; flags that the column references another table. *(inferred)* |
| `DynamicProperty` `Index` | Observed `13`, `18` on rows. **Verified 2026-09-16:** the Index of the column the component fills (above). In the binary it is an `i32` written **before** the property; column components carry an unused `u32` there instead (ATK writes `0x2CECF817`). ⚠️ ATK's `BuildRow.Read` keeps it only as a dictionary key, so a binary re-save through ATK would write `0` — edit through XML *(read in source, untested)*. The XML round trip itself is verified byte-exact: 2,443 of 2,444 base `TEAMMATE_Template` BuildTables recompile byte-identical (2026-09-17). |
| `Type` (UInt32) | **Resolved 2026-09-16 — the property's value type**, from ATK's `PropertyRegistry` (the byte in `<byte> << 16`): `0x00`–`0x10` scalars, vectors and matrices; `0x110000` ObjectID (u64); **`0x120000` Handle** (`u8` ignored + `u64` ID — a real target); `0x130000` Object; `0x140000` ObjectPtr; `0x150000` BaseObjectPtr; `0x160000` BaseObject; `0x190000` Enum; `0x1A0000` String; `0x1B0000` LString; **`0x1C0000` Reference** (`u8` kind + `u8` IsGlobal + `u64` ID). Columns declare their type with a `Reference`; rows fill them with a `Handle`. |
| `Unk00` | Named `Unk00` by ATK itself, i.e. unknown to the tool too. `0` throughout. |
| `Reference` / `FileReference IsGlobal="0" Path="0">0` | An **empty/null** reference — the "no target" form, contrasted with `Handle` which carries a real one. **Verified 2026-09-16** for skeleton columns: 2,046 of 2,046 `Skeleton` References across `PLAYER_Template` and `TEAMMATE_Template` are column declarations with ID 0. |
| `ShuffleSelection`, `DefaultSelections`, `RowSelector`, `BuildColumnMask`, `StableRandomSeed`, `SelectedTags`/`BuildTags` | Selection machinery — how the game picks a row (randomized/tagged variants). *(inferred)* |
| `DynamicTable` = `True` | *(inferred)* the table is resolved at runtime rather than fully baked. |
| `x73B5D0A0`, `x67660D91` | **Unresolved name hashes.** ATK prints `x<HEX>` when a field-name hash isn't in its dictionary (`0x73B5D0A0` = `1941295264`, `0x67660D91` = `1734741393`). `x67660D91` holds the gender-tag handles. Good candidates for the hash dictionary. |

## Procedure — move a mod to another gear slot

Source: SAMIEVILPUMA, thread above. Positioned as the **quick path for like-for-like moves** (vest → another vest slot). For cross-category moves that need precision (e.g. scarf → face paint), he points to **Spncryn's** longer BuildTable tutorial instead. That tutorial is now absorbed: see [*swap the mesh*](#procedure--swap-the-mesh-an-item-uses-spncryn) and [*add an object*](#procedure--add-an-object-to-an-item-spncryn) below. Step numbering normalized (the original has two step 3s).

1. In ATK, double-click the `.buildtable` **the mod shipped** — the one you want to move.
2. Click **save**; ATK writes an `.xml` beside it. Open the XML.
3. **Start the highlight directly under the `<BuildTable ID="…">` line.** That ID line and everything above it is never copied and never overwritten.
4. **End the highlight directly above the `<Value Name="ShuffleSelection" …>` line.** `ShuffleSelection` and everything below stays as-is — it's not important to the move, but keeping it documents what the original table was for.
5. Copy the highlighted block.
6. Open the `.buildtable` of the **destination gear slot** the same way (steps 1–2). These live in **`TEAMMATE_Template`**.
7. In the destination XML, highlight **the exact same region** — under its own `ID` line, down to above its own `ShuffleSelection`.
   > ⚠️ The highlights must match in shape on both sides. Formatting matters; follow the boundaries above precisely.
8. Paste. It should overwrite all of those lines. Save the XML.
9. In ATK, right-click the saved XML → **Compile**. ATK overwrites the BuildTable, or writes a new one, with your edits.
10. ⚠️ Repack `TEAMMATE_Template`, then repack `DataPC_patch_01`.

**Why it works:** the destination keeps its own root `ID` — so the game still resolves *that* slot — while the body it builds becomes the mod's. Consistent with the ID-keyed override model in [`../docs/06-game-load-and-reassembly.md`](../docs/06-game-load-and-reassembly.md).

**What it does not cover:** mods that ship only `.data` files (camo, textures, faces, UI). There is no BuildTable to edit — SamiPuma's answer in-thread is to open the target's **DiffuseMap and replace it** instead. Matches the resource-only fingerprint in [`mod-anatomy.md`](mod-anatomy.md).

**Fan-out warning:** some slots are not one BuildTable. Beards, like hair, are split by headgear compatibility — *"the beard that shows up when you're wearing a facemask, a balaclava, helmet with straps, etc are all different, meaning you have to add it to all relevant buildtables"* (SAMIEVILPUMA, same thread). Doing one is not doing the slot. "Not hard, just tedious."

## Columns and rows, in spncryn's words

> "BuildTables are structured exactly as their name would imply, as Tables, consisting of Rows (BuildRows) and Columns (BuildColumns). … BuildColumns are used to initialise (ie create) elements and occasionally certain fixed properties (for example, texture swaps used on unique weapons), whereas [BuildRows] are used to actually define the assets (DynamicProperties) used in each element." — spncryn, msg `1328511712948916414` (the post says "BuildColumns" twice; the second clearly means rows)

What to look at in a column is its **`Index`** and its component's **`HashName`**: `GraphicObject` for meshes, `Skeleton`, `BuildTable`, and others. Whatever sits in a row's `DynamicProperty` with the same `Index` is an object of that type. This matches the rule verified from bytes on 2026-09-16 (*Field notes*, below). SamiPuma's version for newcomers: a column "gives index number … like a ticket", and a row "then grabs that ticket".

## Procedure — swap the mesh an item uses (spncryn)

Worked example: put the scrim from the *Ops-Core Fast XP Scrim* mod ([Nexus 830](https://www.nexusmods.com/ghostreconbreakpoint/mods/830)) onto the **Safari Delta X** helmet.

1. **Get the ID of the thing you're swapping in.** In the mod's `Resources_Patch_01` files, open its **LOD0** `.data` (here `121348_-_TP_Helmet_OpsCoreFastXP_Visor_LOD0.data`), then double-click the `.Mesh` inside to open ATK's Mesh Viewer. The viewport may look empty; middle-mouse pans. Expand **Scene → Meshes** and click the mesh. The right panel's **ID** field is the Mesh ID (`8628689775088`). Note it down.
2. **Find the item's BuildTable** in `DataPC_patch_01 → Extracted → TEAMMATE_Template`. "The most difficult part … many of the BuildTables have names that are inconsistent with their in-game names." This one is honestly named: `TP_Helmet_SafariDeltaX`. *(spncryn promised a spreadsheet mapping in-game names to BuildTable names. It never appeared in the thread.)*
3. Double-click it, press **Save**, and open the `.xml` in a text editor.
4. Find the row's `GraphicObject` component and **replace the number**, not the `Path`:
   ```xml
   <Value Name="Value" Type="UInt64" Path="DataPC\TP_Helmet_SafariDeltaX\TP_Helmet_SafariDeltaX.LODSelector">1733659777657</Value>
   →                                                                                                   >8628689775088</Value>
   ```
5. Right-click the XML → **Compile**. Repack `TEAMMATE_Template`, then `DataPC_patch_01`.

"The actual edit takes like ten seconds, max", and it "works for basically everything" (tops and pants too).

> ⚠️ **Mesh ID or LODSelector ID?** The tutorial drops a **LOD0 Mesh ID** into a slot that held a **LODSelector** ID. Several practitioners corrected this downthread for anything with real LODs:
> - YourMomsChestHair: "any mod that has 5 lods you will never use the lod0 mesh id to swap … Lod selectors also contain info linked to skeletons and bone counts".
> - 𝙱𝙾𝙽47: a mesh ID "will have distance issue".
> - SexyCouchPotato traced missing textures to "the mesh ID where the LOD selector ID should be".
>
> The tutorial's case works because "the only time 1 lod is ever used is for helmets because they only have one bone shared across the 5 lods" (YMCH). To find a LODSelector's ID, open it in HxD and read **bytes 1–8** as a 64-bit integer. That is the same "bytes 1–8 are the ID" rule verified in [`hex-item-swaps.md`](hex-item-swaps.md). It is "usually one or 2 numbers difference than the lod0 meshid" (YMCH, field-reported).

## Procedure — add an object to an item (spncryn)

Swapping replaces what a slot builds. **Adding** builds one more thing in the same slot. The scrim is a separate piece "intentionally", so this is how it gets onto a helmet that has none:

1. **Add a column.** Copy one whole `<BuildColumn>…</BuildColumn>` block and paste it as a sibling. **Change only `Index`**, to a number no other column in the table uses. spncryn uses "unusual values (57, 999, whatever)" and picked `21`. Keep the `HashName`: `GraphicObject` for a mesh.
2. **Fill it.** In the row, add a `DynamicProperty` with `Index="21"`, of the same `GraphicObject` / `Type 1179648` shape, holding the new Mesh ID. In spncryn's screenshot it is a second component **inside the existing `<BuildRow>`**, not a new row, and its `Path` reads `"THIS IS THE HELMET SCRIM"`.
3. Compile and repack as above.

> "MAKE SURE YOU COPY THE BLOCK CORRECTLY AND COMPLETELY! If you copy too much or too little of it, it will cause a crash (and ATK will flag an error like 'Unable to read beyond the end of stream' when you try to compile it)." — spncryn

For **gendered gear**, a table has a male row and a female row (*Field notes*). Add the component to both, or the item changes for one sex only. Several downthread fixes come down to this, including a vest that showed male on female characters; the fix was copying the male row's components into the female row. *(Field-reported, SamiPuma and Darkstrand.)*

## What ATK's XML compiler checks — and what it doesn't (verified from source)

Read from ATK **1.3.1**'s decompiled `BuildTable`, `BuildRow`, `BuildColumn`, `Handle`, `PropertyReader` and `ScimitarClassReader` on 2026-11-30. Engine behaviour is a separate question; this section is about what **Compile** does.

| Practitioner claim | ATK 1.3.1 |
| --- | --- |
| "the Path field is not read by the compiler, and you can type anything you want in it" (spncryn) | ✅ **True.** `Handle.ReadXml` reads only the `Name` attribute and the element's text. `Path` is never read. On export ATK *writes* `Path` from its game file list, `Lists/GhostReconBreakpoint.gfl` (1,053,342 entries, research log 2026-09-09). Without that file, or for a mod-minted ID that isn't in it, the `Path` prints as the bare number. That is the likely answer to the unanswered "my buildtables don't display like that" and "everything's labeled graphic object" questions in the forum. *(Inferred for their machines.)* |
| Two components with the same `Index` **in one row** break Compile ("two index 6 in one buildrow bracket", SamiPuma) | ✅ **True.** A row's components are read into a `Dictionary<int, DynamicProperty>` keyed by `Index`, and a duplicate key throws. |
| "buildcolumns that have the same index" break Compile (spncryn) | ❌ **Not at Compile.** Columns are a plain `List` and nothing checks their indexes for uniqueness. What the game makes of two columns sharing an index is untested. Shipped mods also routinely repeat a column's `ID` (e.g. `4160749568` on every copied column), and they work in the field. |
| "a graphic object buildrow line without having a graphic object buildcolumn index" breaks Compile (SamiPuma) | ❌ **Not at Compile.** Nothing cross-checks a row's `Index` against the columns. jur3uk's working reticle fix (row-only `Index="88"`, see [`weapon-attachments.md`](weapon-attachments.md)) depends on exactly that. Whether the engine *uses* such a component is the open question. |
| The error is "Exception has been thrown by the target of an invocation." | ✅ **That's the wrapper, not the cause.** `ScimitarClassReader` builds every column and row with `Activator.CreateInstance(type, reader, …)`, and the row's constructor runs `ReadXml`. **Any** exception inside a column or row arrives as .NET's generic `TargetInvocationException`, and `BuildTable.ReadXml` shows that message in an **"Import XML"** box. Causes include a duplicate row index, a missing row `ID` attribute, and a list whose `Type` attribute doesn't match ("Unknown list type"). |
| "it still replaces it for you but … it's not gonna work"; a compile that "lost 80% of the code lines" (SamiPuma, Localmotivator) | ✅ **True, traced to the write (2026-12-03).** `BuildTable.ReadXml` **catches** the exception, shows the box and returns. The object is constructed anyway, holding whatever was read before the failure, and no failure flag is set. Nothing after it checks: Compile writes that partial table, and when the failure came before `DefaultSelections` the file is also cut short (see [*What Compile writes after an "Import XML" error*](#what-compile-writes-after-an-import-xml-error-traced-2026-12-03) below). **After any "Import XML" error, the BuildTable on disk is partial.** Restore the `.bak` before you compile again (*Recovery*, below the table). |
| Malformed XML (a stray `</BuildColumn>`, a second `<List Name="BuildRows">` pasted mid-file) | The XML parser catches it, with a positioned message: *"The 'List' start tag on line 48 position 6 does not match the end tag of 'BuildTable'. Line 103, position 3."* (screenshot, msg `1361955898880168159`). **But it is not caught earlier.** .NET's parser reads as it goes, inside `BuildTable.ReadXml`, so a mismatch inside `<BuildTable>` lands in the same catch, the same "Import XML" box, and the same partial write. After a parse error, .NET's `XmlReader` sits in `ReadState.Error` and every further `Read()` returns false (run 2026-12-03), so ATK's reader just stops and the write goes ahead. If the parser trips while a column or row is being read, the box shows the invocation wrapper instead. spncryn's *"Unable to read beyond the end of stream"* is a `BinaryReader` message: what reading a cut-off table produces. *(The mechanism is verified below; that it is what spncryn hit is inferred.)* |

**Recovery, field-reported:** Compile writes a **`.bak`** beside the BuildTable, and right-click → **Restore** puts it back. "IF you don't see a .bak, that means you never compiled" (SamiPuma). For a clean vanilla copy, take the table from `DataPC.forge`, which "has 'backups'/vanilla versions of every file" (spncryn).

> **Verified (ATK 1.3.1 source, 2026-12-03):** `ScimitarFile.CreateBackup` runs before every compile or import write, when `CreateFileBackups` is on and the target file exists. With `OverwriteFileBackups` on, it copies the target to `<target>.bak` **every time**, replacing the previous `.bak`. With it off, it keeps the first `.bak` and never refreshes it. Both settings default to `True` and are `True` in SylDesk's ATK. *Restore* on a `.bak` copies it over the original and deletes the `.bak`.
>
> **So, with the defaults, the `.bak` is the table as it was before the *latest* compile.** After a failed compile, Restore **before** compiling again: a second compile copies the partial table over the good `.bak`. *Compile* writes to `<xml name>.BuildTable` in the XML's own folder, so a `.bak` appears only when a file of that name was already there, which fits SamiPuma's rule.

> **Caveat (verified, research log 2026-06-30 and 2026-09-16):** the base forge holds the game's *launch* version, not the current one. Ubisoft's own `_patch_01` forges override base entries by ID: 2,321 IDs in `DataPC`, 1,961 in `Resources` and 268 in `extra`, some of them repurposed for new content. The database container, for one, holds 61,426 records in base and 61,452 in the pristine patch. So when a table also sits in Ubisoft's `DataPC_patch_01` (or the matching `_patch_01`), that patch copy is the current vanilla, and restoring the base copy rolls the table back to launch. Entries a patch *added* are not in the base forge at all. The base forge can also stop being vanilla: on the research install a mod edited 1,734 records in place in base `DataPC.forge` ([`install-edit-classes.md`](install-edit-classes.md)). Use a backup of the patch forge taken before modding, and check it by hash.

**Schema drift between ATK versions** (verified as literal text from screenshots). XML from **1.2.7** uses `List Name="Template"`, `HasEntityTemplate`, a row-level `IsFiltered` and a root `RowSelector` with `BuildTableRef`/`SelectedRow`. XML from **1.2.10+** uses `ForceBuilTableTOCOrder`, `HasTableRef`, `DefaultSelections`/`AssociatedEntityBuilder`, `DynamicTable` and `x73B5D0A0`. Mods distributed as XML from old ATK versions may not compile cleanly in new ones. *(Untested.)*

### What Compile writes after an "Import XML" error (traced 2026-12-03)

Traced in ATK 1.3.1's decompiled `XmlUtils.CompileXml`, `ScimitarClassReader.Read`, `ScimitarFile.Serialize`, `BuildTable.ReadXml`/`Write`, `BaseObject` and `FileHandler`. The write itself was then run, in memory, through ATK's own code via `atk_bridge` (lane 1's offline check 2).

> **Verified:**
> - **Nothing between the read and the write looks at the failure.** `CompileXml` asks `ScimitarClassReader.Read` for the object, gets the half-read BuildTable back, and passes it to `ScimitarFile.Serialize`. That method copies the existing file to `.bak` first (*Recovery*, above), serializes the table in memory, then writes the file.
> - **`BuildTable.Write` swallows its own errors too.** It prints the message to ATK's console and returns, keeping every byte written before the error. So `Serialize` reports success, and Compile prints *"Finished compiling XML"*.
> - **What the table holds depends on where the read stopped.** The XML runs `ForceBuilTableTOCOrder`, `BuildColumns`, `BuildRows`, then `ShuffleSelection`, `DefaultSelections`, four flags and `SubTables` (the order `WriteXml` exports).
>   - **The read stopped in the column or row lists:** that covers a duplicate row `Index`, a missing row `ID`, an unknown list type, or a tag mismatch there. The table keeps the columns and rows read so far. `DefaultSelections` is still the empty default, whose inner object is null, so `Write` hits a null reference just after `ShuffleSelection` and stops. **The file is cut off**: no `DefaultSelections`, no flags, no `SubTables` count.
>   - **The read stopped in `SubTables`:** every earlier field is written, and `SubTables` holds the handles read so far. The table is well-formed but short. *(Read from source, not run.)*
> - **Run (2026-12-03, in memory, nothing written to disk):** a GRB BuildTable left in the first state serializes without an exception, as **22 bytes**: ClassID, type hash `63 BE EC 22`, GRB's leading `01`, 0 columns, 0 rows, `ShuffleSelection = 00`, and then nothing. ATK's console shows *"Object reference not set to an instance of an object."* A full table would continue with `DefaultSelections`, four flag bytes and a `u32` count.
> - **The *Import* route reports backwards.** *Import* on a typed `.BuildTable` (rather than *Compile* on an `.xml`) shows a *"Saving Error: Failed to compile XML."* box when the write **succeeded**, and stays silent when it failed. Its check is inverted: in the IL, `brfalse` jumps past the throw when `CompileXml` returns false. Since `BuildTable.Write` never throws, every BuildTable Import that reaches the write shows that error. *(Not seen in the GUI: this session didn't run ATK.)*
> - **Compile-on-repack** (`CompileXMLWhenRepacking`, off by default and on SylDesk) runs the same read and write on any `.xml` in the unpack folder, straight into the container, with no `.bak`.
>
> **Inferred:**
> - SamiPuma's "it still replaces it for you" and Localmotivator's "lost 80% of the code lines" are this partial write. The inverted Import message may explain some "it errored but replaced it anyway" reports.
> - What the game does with a cut-off table is untested. ATK's own `BuildTable.Read` would run out of bytes at `DefaultSelections` and mark it `Failed`.

## Where practitioners disagree (recorded, not resolved)

From the 684-message thread. Each is attributed; where ATK's source settles the Compile half, see the table above.

1. **New rows: allowed or not?** spncryn's text says to duplicate "the existing block" for rows. His screenshot adds a component *inside* the existing row. SamiPuma says "You CANNOT make a whole brand new buildrow BRACKET … only … replace one whole bracket or just replace the ID numbers". ATK keeps rows in a plain list and has no such limit. The failure that prompted SamiPuma's rule was a malformed paste: a second `BuildRows` list, caught by the XML parser. Rows are selected by tag and weight (*Field notes*), so an extra row is plausibly an extra *variant*, not an extra *part*. *(Inferred.)*
2. **Do you need a new column at all?** The tutorial adds one. SamiPuma and beep beep say rows can often reuse existing column indexes: "buildcolumn you'll only need if theres not enough index numbers to use". Both can be right. A column is a typed slot, and if the table already declares a spare one of the right type, a row can fill it.
3. **Hoodies.** YMCH: hoodie mods are "all linked to the vanilla mesh ids … even swapping those is gonna break the way the entire mod loads", so you'd need "another vanilla piece with the same bone count". spncryn: "You can manually change the mesh IDs of every one of those meshes and relink them in the buildtables". SamiPuma called it "conflicting" at the time.
4. **Hair: BuildTables or meshes?** spncryn recommends the older direct method for hair: overwrite the modded LOD0's Mesh ID with the vanilla mesh's, no BuildTables, because hair fans out across headgear variants (`*ForHeadsets*`, `ForNVG`, …; base hair tables in `Y1LE3MM20_Buyer`, CFG tables in TEAMMATE). For glasses, SamiPuma says "the way to do this is through buildtables … not through .data".
5. **Pink or purple in game.** Four explanations, all field-reported:
   - "missing the .material file, texture file would be blue" (SamiPuma)
   - "materials are included in the LOD files, and their IDs are linked to the mesh" (spncryn)
   - a Mesh ID where a LODSelector ID belongs (SexyCouchPotato)
   - "needs those other LOD files" (Barricade)
6. **Duplicate IDs across mods.** SamiPuma: "the game doesn't like when there's two of the same ID's even if they were in different slots". His fix re-numbers the whole chain. spncryn gave the order: *TextureSet → new TextureMap IDs; Material → new TextureSet ID; Mesh → new Material ID; LODSelector → new Mesh IDs; BuildTable → new LODSelector ID*. This matches the KB's reference-graph model ([`../docs/03-data-and-resources.md`](../docs/03-data-and-resources.md)); the chain order itself is field-reported. Compare [`../meta/notes-id-collisions.md`](../meta/notes-id-collisions.md).
7. **Custom LODSelectors.** 𝙱𝙾𝙽47 relays "it was limited due to atk". YMCH says it's possible via a DB edit ("macs succesfully done it with t141").

## Other kinds of BuildTable

The gear tables above assemble **parts**. Two more kinds turned up in the 2026-11-30 pass:

- **Material-parameter tables.** Columns whose `PropertyPath` walks to a material parameter by CRC32 name, and rows that carry an inline value instead of a resource ID. Examples: the solid-colour tables (`Layer2-Detail1-zColor`, `Vector4`), and a vest `_CFG` column that sets `MaterialDisabled` (`2942651674`) on a pouch material to a Bool. See [`../docs/16-gear-colour-camo-and-dirt.md`](../docs/16-gear-colour-camo-and-dirt.md).
- **Weapon part tables** (`WG_*_PARTS`, `_SCOPES`, `_SIDERAILS`, …), which live beside the weapon's `EntityBuilder` and pair meshes with per-part skeletons. See [`weapon-attachments.md`](weapon-attachments.md).

## Open questions

- ~~The `Type` code (`0x1C0000` / `0x120000`) on `DynamicProperty`.~~ **Resolved 2026-09-16** — the property's value type (`0x1C0000` Reference on columns, `0x120000` Handle on rows); see *Field notes*.
- Whether `ForceBuilTableTOCOrder` is ever populated, and what ordering it forces — potentially relevant to the entry-ordering question in [`../docs/08-naming-conventions.md`](../docs/08-naming-conventions.md).
- Resolve `x73B5D0A0` / `x67660D91` against ATK's hash dictionary.
- Whether the copy boundaries hold for **non-gear** BuildTables (weapons via `dbcontainer`, solid-colour mods) — the procedure is only attested for `TEAMMATE_Template` gear slots.
- ~~Only one export has been seen (a pants item, ATK 1.2.10).~~ **Settled 2026-11-30:** more samples across several categories now: helmets, vests (incl. a `_CFG`), pants, a backpack, hair CFG, weapon siderails, solid-colour tables. The document skeleton above holds across them. The new kinds are material-parameter columns (`PropertyModifications1`, `PropertyPathNode` chains) and gendered row pairs.
- **What the engine does** with the cases ATK's compiler lets through: a row component with no matching column (jur3uk's reticle fix says it *works*), and two columns sharing an index. Only an in-game test settles these.
- More hash names seen in the 2026-11-30 samples, all CRC32-verified: `TextureBase` `535104481` (a row component pointing at a `TextureMap`, in a hair CFG) and `MaterialDisabled` `2942651674` (a material-parameter target).
