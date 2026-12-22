# Reference — How the game picks worn gear

> **Status: verified from bytes, 2026-12-22,** except lines marked *inferred* or *field-reported*. Read from `TEAMMATE_Template` in a vanilla `DataPC_patch_01.forge` (Steam build 25349072, the 2026-10-08 update; SylDesk's stored copy, SHA-256 `754F960E…AD75`). How: [Method](#method).
>
> **Credit:** [DeckardX's BuildTable Guide](https://t1btguide.netlify.app/) laid this structure out first, and nearly all of it checked out. The one real difference is worth knowing: the app shows the game **with *Individual Buildtables* installed** ([below](#vanilla-and-individual-buildtables)). For the files behind one item, use the app.

Use this page when a mod works in one outfit and not in another. The usual reason is that the game keeps several lists for the same slot, and your mod is only in some of them.

## The pattern

Worn items are found through BuildTables in `TEAMMATE_Template`:

```
pick tag          tag_<Slot><Item>      what the menu choice switches on; holds no mesh
  → slot list     one row per item      pairs the tag with the item
    → item table  TP_<Slot>_<Item>      row 1 male, row 2 female
      → LODSelector                     the mesh, by distance
```

Most hats and helmets, all headsets and most glasses **skip the item table** in vanilla. Their list row names the LODSelector directly.

Above the slot lists sits `PLAYER_Custo`. Its one row points at four groups: `PLAYER_headCFG`, `PLAYER_UppBodyCFG` (vests, and everything a vest picks), `PLAYER_LowBodyCFG` (pants and shoes) and `PLAYER_VariationsCFG` (eye and hair colour, tattoos, faces).

## What picks what

| Slot | Lists | What chooses the list | What a row holds |
| --- | --- | --- | --- |
| **Tops** | 5: `Top_for…` | the vest | the top (Index 1), its tag (2), an arms list (3), usually a utility-belt list (6) |
| **Pants** | 1: `Pants` | — | the pants (16), and for some `PantsLegHolster` (18) and `PantsBelts` (20) |
| **Shoes** | 1: `Shoes` | — | the shoes |
| **Vests** | 1: `VestsCFG` | — | the vest (14), and the lists it switches to: tops (20), backpacks (13), loadout (12), sling (21) |
| **Gloves** | 13: `ArmsFor…` | the top | a glove, and usually the arms that go under it |
| **Backpacks** | 10: `Backpacks_…` | the vest | for most packs, a table made for that vest size (`…_NOVEST`, `…_MEDIUMVEST`, `…_HEAVYVEST`) |
| **Utility belts** | 2: `UtilityBelts`, `UtilityBelts_forNotpossible` | the top | the second list shows no belt at all |
| **Helmets and hats** | 28: `Hats_for…` | the mask | the headgear, plus lists for headset, hair, facial hair, straps and NVG |
| **Masks** | 1: `PLAYER_headCFG` | — | the mask, and the `Heads_for…`, `Hats_for…` and glasses lists to use with it |
| **Glasses** | 4: `GlassREGULAR`, `GlassGOGGLES`, `Glass_ForBalaclavaA`, `Glass_ForBalaclavaSniper` | the mask | the glasses |
| **Headsets** | 14: `headsets_…` | the hat or helmet | the headset mesh for that fit; half the lists also swap the hair |
| **NVGs** | 6: `NVG_For…` | the hat or helmet | the goggles and usually their helmet mount |

Index numbers belong to the list they're in. The tag sits at Index 2 in `Hats_forREGULAR` and at 4 in `Hats_forGOGGLES`.

Three pieces do most of the steering:

- **The vest** picks the lists for tops, backpacks, the loadout (gear on the vest) and the sling. With no vest, the lists are `Top_forNoVests` and `Backpacks_VestNone`.
- **The top** picks the arms, the gloves and the utility belt.
- **The mask** picks the head, the headwear and the glasses. The headwear then picks hair, headset, NVG and helmet straps.

## What that means for a mod

- **A top** needs its row in every `Top_for…` list the vanilla top is in. 110 of the 138 tops are in all five. Miss one, and it breaks only with some vests.
- **Gloves** sit in up to 11 of the 13 lists. A glove that's missing from a top's arms list can't show with that top.
- **A backpack** usually has its own table per vest size. Replace only one and the pack changes back when you change vests.
- **A hat or helmet** has its mesh named in 16 separate lists. In the other 12 it has a row that shows nothing, because the mask blocks headgear.
- **A headset** mostly has four meshes: plain, `ForBeanies`, `ForHelmet` and `ForClosedHelmet`.

## Vanilla and *Individual Buildtables*

**Vanilla has no per-item `_CFG` tables.** They come from *Individual Buildtables* ([Nexus 696](https://www.nexusmods.com/ghostreconbreakpoint/mods/696)), a five-part pack that many gear mods require (vests, helmets, headsets, NVGs, glasses). It moves what vanilla keeps inside shared list rows out into small files, one item at a time:

| | Vanilla | SylDesk's modded install (all five sets, among 184 mods) |
| --- | --- | --- |
| Tables named `…_CFG` | 0 | 1,162 |
| Vests that go through a CFG | 0 of 105 | 74 of 105 |
| Hat-list rows that show headgear | 951 name a mesh, 124 a table | 1,087 go through a CFG, 3 name a mesh |

In vanilla, swapping one helmet's mesh means editing 16 shared lists, and two mods that edit the same list can't both win. With the pack, each helmet has its own files, so mods for different helmets stop colliding. *(The structure is verified. That this is the pack's purpose is inferred.)*

**It also explains two common failures** *(inferred)*:

- **A mod's `…_CFG` files do nothing without the pack,** because no vanilla list points at them. That fits Kiekeyz' advice to always install all five sets (msg `1394123317438451772`).
- **A mod that ships its own `VestsCFG` or `Hats_for…` can undo the pack** for every item in that list.

When you move a mod to another slot, move its CFGs too, or hair, straps and headset fit will follow the old item. The manual steps are in [`buildtable-xml.md`](buildtable-xml.md#procedure--move-a-mod-to-another-gear-slot).

## Which lists the vests use

All 105 vests, from `VestsCFG`:

| List | Vests that switch to it |
| --- | --- |
| **Tops** | `Top_forVestsNLM` 64 · `Top_forVestsNoGhillie` 18 · `Top_forVestsLight` 14 · `Top_forVestsHeavy` 9 |
| **Backpacks** | `Backpacks_VestLightAndMedium` 67 · `Backpacks_VestHeavy` 27 · seven special lists 11 |
| **Loadout** | `LoadOut_VestNone` 61 · `LoadOut_VestMedium` 31 · `LoadOut_VestHeavy` 9 · `LoadOut_VestLight` 3 · `LoadOut_VestSmersh` 1 |
| **Sling** | `Sling_VestM` 70 · `Sling_VestH` 33 · `Sling_VestNL` 2 |

- **A vest's name doesn't tell you its lists.** `TP_VestHeavy_BlackhawkStrike` switches to `Backpacks_VestHeavy`, but to `Top_forVestsNLM` for tops. Look the vest up.
- **To test a top properly,** wear it with no vest and then with one vest from each of the other four lists.

## Leg holsters come from two places

Of the 114 pants in the `Pants` list:

- **52** get the shared `PantsLegHolster`. It is set in the pants' row of the **`Pants` list**, not in the pants' own table.
- **56** carry a holster mesh in their own table.
- **6** have neither: three Terminator rows, and the Sam Fisher, Fixit and Alicia Diaz icon pants. No pants have both.

This is the likely reason holster mods work on some pants and not on others (*inferred*). One edit to the shared table reaches the 52. Each of the 56 needs its own edit. What this means for hip-holster mods: [`mod-anatomy.md` §7](mod-anatomy.md#7-a-mod-other-mods-build-on-the-bison-belt).

The vanilla battle belt is simpler. 72 pants bring in `PantsBelts`, which holds one belt, `TP_BELT_Cobra`, and a "none" row. The community's belt remover is a single edited copy of `TP_BELT_Cobra` (field-reported, msg `1457827038378332401`).

## Method

- **Reading.** The container walks to its last byte: 2,459 resources, 2,452 of them BuildTables. A strict row reader followed the layout in ATK 1.3.1's `BuildRow.Read`. It accepts a table only if the declared row count matches and each row ends exactly where the next begins. **2,451 of 2,452 tables passed** (8,697 rows). The exception is `Animation_HasMediumOrHeavyVest`, which isn't gear.
- **Names** of meshes come from ATK's game file list, `Lists\GhostReconBreakpoint.gfl`.
- **To check one list yourself,** extract `TEAMMATE_Template` and run `python tools/atk_bridge.py TEAMMATE_Template.data --xml out.xml --resource VestsCFG`.
- **Before the update.** That update changed one record in this container, `TP_VestMedium_HSGI_Quartz` ([research log](../meta/research-log.md), 2026-12-05), so these lists were the same before it.

## Open

- How the engine follows a switch at runtime, and what the plain number columns in these lists do (`VestsCFG` 22 and 24, `Pants` 23).
- Whether NPCs use the same lists.
