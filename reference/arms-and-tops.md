# Reference — How a top gets its arms, and why arms go missing

> **Status:** Field-reported, collected 2026-12-22 from *Tier 1 Imports* threads, one Nexus page and the web version of DeckardX's BuildTable Guide. **This KB has not checked any of it against bytes or in game.** Where a claim was read as literal text off someone's ATK export or file listing, it says so. Message IDs are under [Sources](#sources).

**The problem:** a short-sleeved top shows no arms. Sleeves and gloves are there, with nothing between them. It hits vanilla tops and older mods, on the player and sometimes on NPCs.

**The usual cause:** *Mac's Buildtable Edits* ([Nexus 1474](https://www.nexusmods.com/ghostreconbreakpoint/mods/1474)), or another mod that ships the same arm tables. It removes the shared arms on purpose. Any top that still relied on them goes armless.

## Quick fix

| Your situation | Do this |
| --- | --- |
| No mod you use needs Mac's arm tables | [Fix A](#fix-a--take-the-arm-tables-out): take them out |
| A mod you use needs them | [Fix B](#fix-b--keep-macs-and-give-the-top-its-own-arms): give each affected top its own arms |
| You're making a mod, and don't have Mac's installed | [Fix C](#fix-c--no-macs-change-one-tops-arms): change that one top's arms |
| You don't want to edit XML | Look for a ready-made table in the server's `#arm-fixes` forum (channel `1462173362624397352`) |

Every fix ends the same way: repack `TEAMMATE_Template` first, let it finish, then repack `DataPC_patch_01.forge` ([`../docs/07-modding-workflow.md`](../docs/07-modding-workflow.md)). Back up first.

## How a top gets its arms

A short-sleeved top's mesh has no arms in it. The game adds them from a separate BuildTable, picked in the same row as the top:

```
Top_for…            slot list: one row per top
 ├─ Index 1  → TP_Top_<Name>          the top itself
 └─ Index 3  → ArmsFor<Kind>          which gloves and arms go with it
                └─ TP_Arms_For_<Kind>…   → LODSelector of the arm mesh
```

- **There are five slot lists**, one per kind of vest: `Top_forNoVests`, `Top_forVestsLight`, `Top_forVestsNLM`, `Top_forVestsNoGhillie` and `Top_forVestsHeavy`. *(Names read off a file listing.)* Most tops have a row in all five, so an edit to one has to be made in every list that has the top.
- **Index 1 and Index 3** were read off an ATK export of the *Ferguson* row. Both are `BuildTable` references.
- **The arms tables**, by the ID that goes at Index 3:

  | Arms table | What shows | ID |
  | --- | --- | --- |
  | Arms for T-shirt | the whole arm, to the shoulder | `1536663934240` |
  | Arms for mid sleeves | up to the elbow | `1950483848336` |
  | Arms for long sleeves | hands only | `1536663816898` |

- **Under those sit the `TP_Arms_For_*` tables**, with variants for gloves (`…_For_Gloves(noHands)`). Each has a male and a female row that point at an arm LODSelector.

**The arms lists are also the glove lists.** Each row of an `ArmsFor<Kind>` table holds one glove and the arms that go under it. Under most gloves those are arms without hands, so the glove fits. So the top you wear decides which gloves can show as well. There are 13 such lists. *(From [DeckardX's BuildTable Guide](https://t1btguide.netlify.app/), read 2026-12-22. More in [`gear-selection.md`](gear-selection.md).)*

**Which vanilla tops depend on this.** DeckardX's BuildTable Guide names an arms table for 119 tops, icon outfits included. By our count of its web version on 2026-12-22, 35 use the T-shirt arms, 3 the tank-top arms, 2 the mid-sleeve arms and 65 the long-sleeve ones. The other 14 have special arms, though three of those list the T-shirt or tank-top arms as well. *(Inferred: those 43 are the most exposed, since long sleeves only ever showed hands.)*

## Why they disappear

*Mac's Buildtable Edits*, by MACXHIIN, went up on 2025-07-14 as a modders' resource. Before it, a long-sleeved mod could only replace a long-sleeved top; on a T-shirt slot the vanilla arms poked through the sleeves. Mac's empties the shared arms so any slot can take any sleeve.

It does that by replacing ten tables *(read off a file listing, 2026-03-09)*:

- `TP_Arms_For_Tshirt`, `TP_Arms_For_Tshirt_For_Gloves(noHands)`
- `TP_Arms_For_TankTop`, `TP_Arms_For_Tank_Top_For_Gloves(nohands)`, `TP_Arms_For_Tank_Top_For_WalkerGloves`
- `TP_Arms_For_Mid_Sleeves(handsOnly)`, `TP_Arms_For_Mid_Sleeves(nohands)`
- `TP_Arms_For_WalkerCostume`, `TP_Arms_For_WalkerCostume_For_Gloves(nohands)`
- `TP_Arms_For_Long_Sleeves(handsOnly)`

SamiPuma opened them and found the long-sleeve arms "hard-called" inside. The one export they posted (its filename isn't visible) shows both rows pointing at the **long-sleeve, hands-only** arms: `TP_Male_ArmsForLongSleeves(hands)` (`1439949423359`) and `FTP_Female_ArmsForLongSleeves(hands)` (`1439949489673`). The top's row still asks for T-shirt arms. It just gets hands.

**Common triggers:**

- You installed Mac's because another mod listed it as a requirement, then put on a vanilla or older top.
- One mod brought the same tables along. The *Thank you for 5K* shirt is the case people name most.
- You removed the mod, but its tables stayed in the unpack folder and got repacked. *(Inferred from the repack rule in [`../docs/08-naming-conventions.md`](../docs/08-naming-conventions.md): a leftover `1_-_` copy beats the vanilla one. One user's arms stayed missing after they rolled a mod back.)*

NPCs and icon outfits use the same tables, so they lose their arms too.

## Fix A — take the arm tables out

Remove the ten tables above from your unpacked `TEAMMATE_Template` folder, so the vanilla copies are packed again. If a mod overwrote the vanilla copies instead of adding `1_-_` files, put the vanilla files back.

Several people removed only `1_-_TP_Arms_For_Tshirt` and `1_-_TP_Arms_For_Tshirt_For_Gloves(noHands)` and got their T-shirt arms back.

> ⚠️ **The trade-off:** a long-sleeved mod on a T-shirt slot will then have arms poking through it. One user hit exactly that with a long-sleeve Crye G4.

## Fix B — keep Mac's, and give the top its own arms

From Seven (2025-09-18) and SamiPuma (2026-03-22), whose steps agree. The top's own table gets a new part, so it no longer needs the shared arms. XML basics are in [`buildtable-xml.md`](buildtable-xml.md).

1. Export the affected top's `TP_Top…` / `TP_Tops…` BuildTable to XML.
2. Add a column with an unused index, after the last `</BuildColumn>`. Both guides use 5:

   ```xml
   <BuildColumn ID="4160749572" Index="5">
       <Value Name="Pass" Type="Enum" EnumName="BuildColumnPass" ValueName="PropertyModifications2">5</Value>
       <PropertyPath Name="TargetProperty" ID="4160749573">
           <List Name="Nodes" />
           <Value Name="TargetMustBeUnique" Type="Bool">True</Value>
           <Value Name="SetWholeArray" Type="Bool">False</Value>
       </PropertyPath>
       <List Name="EntityPositionSelections" Type="ScimitarClass" />
       <Value Name="HasTableRef" Type="Byte">1</Value>
       <List Name="Components" Type="DynamicProperty">
           <DynamicProperty>
               <Value Name="DataType" Type="UInt32" HashName="GraphicObject">3966419799</Value>
               <Value Name="Type" Type="UInt32">1835008</Value>
               <Value Name="Unk00" Type="UInt32">0</Value>
               <Reference>
                   <FileReference Name="Value" IsGlobal="0" Path="0">0</FileReference>
               </Reference>
           </DynamicProperty>
       </List>
   </BuildColumn>
   ```

3. In **each** row's `Components` list, add the arms at the same index. The male row takes the male ID, the female row the female one:

   ```xml
   <DynamicProperty Index="5">
       <Value Name="DataType" Type="UInt32" HashName="GraphicObject">3966419799</Value>
       <Value Name="Type" Type="UInt32">1179648</Value>
       <Value Name="Unk00" Type="UInt32">0</Value>
       <Handle>
           <Value Name="Value" Type="UInt64" Path="0">1536663935142</Value>
       </Handle>
   </DynamicProperty>
   ```

   | Arms | Male LODSelector | Female LODSelector |
   | --- | --- | --- |
   | T-shirt, for gloves | `1536663935142` (`TP_Male_ArmsForTshirtForGloves_S8`) | `1536663935211` (`FTP_Female_ArmsForTshirtForGloves`) |
   | Tank top | `1536663477116` (`TP_Male_ArmsForTankTop_S8`) | `1439949489587` (`FTP_Female_ArmsForTankTop`) |

4. Compile the XML, then repack.

**Repeat it for every affected top.** One user followed the guide exactly and saw no change until they realised it covers one top at a time.

- The T-shirt arms here are the *for gloves* set, so they may look wrong with bare hands. *(Inferred from the name. One user says the arms need gloves on.)*
- For other arms, search `TEAMMATE_Template` for `Arm*for` in ATK and read the LODSelector out of the matching table. It sits at Index 1 there; use your own column's index when you copy it (SamiPuma).
- The pasted column's `ID` is also the first row's `ID` in the exports we've seen. People report that it works, which fits those IDs being [file-local handles](buildtable-xml.md#two-id-spaces--dont-confuse-them-verified).

## Fix C — no Mac's: change one top's arms

SamiPuma's lighter method for mod authors (2026-03-08). It leaves every other top alone:

1. In ATK, search `TEAMMATE_Template` for `Top*for` and export the five slot lists.
2. In each one, find your top's name. In that row, change the Index 3 ID to the arms you want, from the table [above](#how-a-top-gets-its-arms). For a long-sleeved mod on a T-shirt slot, use the long-sleeve ID.
3. Number the edited files `1_-_`, compile all five, and repack.

> ⚠️ **It can't bring arms back while Mac's is installed.** The row would ask for T-shirt arms and still get Mac's hands-only table. SamiPuma added this correction on 2026-03-22.

## Where people disagree

- **Does Mac's cause it or fix it?** Mostly it's reported as the cause. But one user (2025-07-27) said installing it brought arms back on vanilla T-shirts, and another (2026-10-06) thinks fixing arms is all it does. A partial or older copy of the tables from another mod could explain that. *(Inferred.)*
- **Which method should mods use?** Mac's changes ten shared tables once and affects every top. SamiPuma's changes one row in five tables and affects one top. Mods built for one don't expect the other.

## Open questions

- Compare Mac's ten tables with vanilla, byte for byte. We have seen one export, and it doesn't show which table it is.
- Read an `ArmsFor<Kind>` table ourselves, to confirm the glove rows from bytes.

## Sources

*Tier 1 Imports*, guild `1302392670181916722`. For a forum post the thread ID is also its opening message ID.

| Claim | Source |
| --- | --- |
| Fix B | Seven, `#mod-tutorials` thread `1418245642966405120` (2025-09-18); SamiPuma, `#arm-fixes` thread `1485333660398911560` (2026-03-22), tank-top IDs at `1525018803551998063` and `1525531191736799272` |
| Fix C, the five lists, the three arms IDs | SamiPuma, `#arm-fixes` thread `1480322603729031290` (2026-03-08); its limit with Mac's: `1485330413433127044` |
| Index 1 and Index 3 | export screenshot, `1480423307605180457` (2026-03-09); "the index 3 entry", `1433204347377815563` (2025-10-29) |
| Mac's ten tables; the hands-only export | `1480437462697382041`, `1480437616079016099` (2026-03-09) |
| What Mac's is for | [Nexus 1474](https://www.nexusmods.com/ghostreconbreakpoint/mods/1474), read 2026-12-22; `1413843716489085000` (2025-09-06); `1479215556770140323` (2026-03-05) |
| The 5K shirt; deleting only two tables | `1395770871452532878` (2025-07-18), `1399377772404805935` (2025-07-28), `1413861299716358186` (2025-09-06) |
| Arms poking through after Fix A | `1450132793366544596` (2025-12-15) |
| One top at a time; gloves needed | `1501227827192926339` (2026-05-05); `1462194083866087506` (2026-01-17) |
| Arms still gone after a rollback | `1566854356572176538` (2026-11-02) |
| NPCs and icon outfits | `1476829593435639932` (2026-02-27), `1524794811519865095` (2026-07-09) |
| The disagreement | `1399002978970505326` (2025-07-27), `1557134213197602872` (2026-10-06) |
| Which arms each vanilla top uses | [DeckardX's BuildTable Guide](https://t1btguide.netlify.app/), web version, read 2026-12-22 |
