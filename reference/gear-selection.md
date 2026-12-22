# Reference — How the game picks worn gear

> **Status:** Taken from [DeckardX's BuildTable Guide](https://t1btguide.netlify.app/) (web version, read 2026-12-22), which DeckardX built by scanning the game's forges. Its baseline is the game before the September 2026 update. The structure is theirs, retold in our words; counts marked *our count* were tallied from its pages. **This KB has not re-read the tables themselves.** Two of the counts match numbers we already had from other sources, see [Cross-checks](#cross-checks).
>
> For the files behind one specific item, use the app. This page explains the system and doesn't copy its item lists.

Use this page when a mod works in one outfit and not in another. The usual reason is that the game keeps several lists for the same slot, and your mod is only in some of them.

## The pattern

Every worn item is found through the same chain of BuildTables, all in `TEAMMATE_Template`:

```
pick tag          tag_<Slot><Item>      what the menu choice switches on; holds no mesh
  → slot list     one row per item      pairs the tag with the item's table
    → item table  TP_<Slot>_<Item>      row 1 male, row 2 female
      → LODSelector                     the mesh, by distance
```

Some slots add a **`_CFG` table** between the list and the item. It changes *other* slots to fit: a vest CFG picks the backpacks that sit right over that vest.

## What picks what

| Slot | Lists | What chooses the list | Extra step |
| --- | --- | --- | --- |
| **Tops** | 5: `Top_for…` | the vest | also brings an arms list and a utility-belt list |
| **Pants** | 1: `Pants` | — | may bring in `PantsLegHolster` and `PantsBelts` |
| **Shoes** | 1: `Shoes` | — | |
| **Vests** | 1: `VestsCFG` | — | most rows go through a CFG |
| **Gloves** | 13: `ArmsFor…` | the top | each row holds the glove **and** the arms under it |
| **Backpacks** | 10: `Backpacks_…` | the vest | one item table per vest size |
| **Utility belts** | 2: `UtilityBelts`, `UtilityBelts_forNotpossible` | the top | |
| **Pants belt, leg holster** | `PantsBelts`, `PantsLegHolster` | the pants | |
| **Helmets and hats** | 28: `Hats_for…` | the mask | one CFG per mask combination |
| **Masks** | `PLAYER_headCFG` | — | one row per mask and glasses pair; picks the `Heads_for…` and `Hats_for…` lists |
| **Glasses** | 4: `GlassREGULAR`, `GlassGOGGLES`, two `Glass_ForBalaclava…` | the mask | |
| **Headsets** | 14: `headsets_…` | the hat or helmet CFG | also swaps the hair for one that fits |
| **NVGs** | 6: `NVG_For…` | the helmet CFG | plus a battery-pack table |

So three pieces do most of the steering:

- **The vest** picks the lists for tops, backpacks, the loadout (magazines and pouches on the vest) and the sling.
- **The top** picks the arms, the gloves and the utility belt.
- **The mask** picks the head, the headwear and the glasses. The headwear then picks hair, headset, NVG and helmet straps.

## What that means for a mod

- **A top** needs its row in every `Top_for…` list the vanilla top is in. Miss one, and it breaks only with some vests.
- **Gloves** can sit in up to 13 lists. A glove that's missing from a top's arms list can't show with that top.
- **A backpack** has separate tables for no vest, light and medium vests, and heavy vests. Replace only one and the pack changes back when you change vests.
- **A helmet or hat** has one CFG per mask combination. The app counts 31 CFG files for the covered 6B47 alone. They share one mesh table, so a mesh swap is one edit, while hair, strap or headset fixes are many.
- **A headset** has a table per fit: bare head, beanie, helmet and closed helmet.
- **Moving a mod to another slot** has to move its CFGs too, or hair, straps and headset fit will follow the old item. [`buildtable-xml.md`](buildtable-xml.md#procedure--move-a-mod-to-another-gear-slot) has the manual steps.

## Which lists the vests use

*Our count, from the app's 105 vest entries.*

| List | Vests that switch to it |
| --- | --- |
| **Tops** | `Top_forVestsNLM` 64 · `Top_forVestsNoGhillie` 18 · `Top_forVestsLight` 14 · `Top_forVestsHeavy` 9 |
| **Backpacks** | `Backpacks_VestLightAndMedium` 67 · `Backpacks_VestHeavy` 27 · special lists for icon outfits 11 |
| **Loadout** | `LoadOut_VestNone` 61 · `LoadOut_VestMedium` 31 · `LoadOut_VestHeavy` 9 · `LoadOut_VestLight` 3 · `LoadOut_VestSmersh` 1 |

`Top_forNoVests` and `Backpacks_VestNone` serve the no-vest case. *(Inferred from their names.)*

- **A vest's name doesn't tell you its lists.** *Blackhawk Strike* switches to `Top_forVestsNLM` for tops but `Backpacks_VestHeavy` for backpacks. Look the vest up.
- **To test a top properly,** wear it with no vest and then with one vest from each of the other four lists.

## Leg holsters come from two places

*Our count, from the app's 114 pants entries.*

- **52 pants** bring in the shared `PantsLegHolster` table.
- **56 pants** carry a holster in their own table.
- **6** do neither. No pants do both.

This is the likely reason holster mods work on some pants and not on others (*inferred*). One edit to the shared table reaches the 52. Each of the 56 needs its own edit. What this means for hip-holster mods: [`mod-anatomy.md` §7](mod-anatomy.md#7-a-mod-other-mods-build-on-the-bison-belt).

The vanilla battle belt is simpler. 72 pants bring in `PantsBelts`, and the app lists only one belt there, `TP_BELT_Cobra`. The community's belt remover is a single edited copy of that table (msg `1457827038378332401`).

## Cross-checks

| Claim | The app | What we already had |
| --- | --- | --- |
| `Hats_for…` lists | 28 | 28, in a released package's target list ([`grbmod-package-format.md`](grbmod-package-format.md#the-ops-recordsrecordsjson)) |
| Vests with a CFG | 74 of 105 | 74 per-vest CFGs in *Individual Buildtables – Vests* ([`mod-anatomy.md`](mod-anatomy.md#6-variations--edge-cases)) |
| Slot tables | `Pants`, `Shoes`, `VestsCFG`, `PLAYER_headCFG` | the same names, in that package's target list |

## Open

- Read the slot lists ourselves from a vanilla backup, and confirm the chain from bytes.
- The September 2026 update may have added rows. The app scans the version before it.
- How the engine decides which list a CFG switches to. The app shows the links, not the mechanism.
