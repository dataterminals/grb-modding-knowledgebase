# 16 — Gear colour, camo and dirt

Three things decide how a worn item looks once it's in the game, and none of them is its texture alone:

1. **Which colour or camo the player picked** for the slot. This is BuildTables that write into the item's **material parameters**.
2. **Which parts of the item take the primary and secondary colour.** This is the item's **`Mask1Map`** masking.
3. **Whether the environment dirties it**, with snow, mud and dust. This is the mesh's **vertex colours**.

Modders run into all three as "my mod looks plasticky", "my mod won't take camo" or "my mod never gets dirty". This page collects what practitioners have worked out, and keeps their reports apart from what this KB has checked.

> **Sources.** *Tier 1 Imports* `#mod-tutorials`, read 2026-11-30 (replies and screenshots included):
>
> - **SamiPuma**, solid-colour camo tutorial, thread `1365050116020637786` (2025-04-24, 57 messages through 2026-10-11).
> - **jur3uk**, three dirt threads: `1314963943357415475` (story), `1314964081773514782` (the technique) and `1317088361084620850` (the dynamic-patches variant), December 2024.
> - **Shadadi_**, removing dirt, thread `1494826615329394799` (2026-04-17, 23 messages). Credited to **FlawlyBoy**.
>
> Each is indexed in [`../reference/community-tutorials.md`](../reference/community-tutorials.md), and provenance is in the 2026-11-30 entry of [`../meta/research-log.md`](../meta/research-log.md). Unless marked otherwise, a practitioner's claim here is **field-reported**: it worked for them in game, and this KB has not byte-verified it.

---

## 1. Solid colours are material-parameter BuildTables

### Where they live (field-reported)

The solid-colour slots are BuildTables inside **`MIS_Y2E4_Katya_Maksimov`**, a container in `DataPC_patch_01.forge`. To find it, search ATK for "maksi", unpack it, then search inside it for `solidcolor`. There is **one table per gear slot per colour**, named like:

```
10142_-_VAR_3-tops_solidColor_00-Red.BuildTable
VAR_<n>-<slot>_solidColor_<nn>-<Colour>.BuildTable        (pattern)
```

> "each solid color slot is connected to each gear slot, and if you wish to change "Olive Drab" lets say, and have it apply to all gear slots, you will have to make the change in all the respective files. It's not hard, but its tedious." — SamiPuma

The same container holds the animations that [`../reference/hex-item-swaps.md`](../reference/hex-item-swaps.md#variant-c--re-identify-a-resource-animation-swaps) swaps. **Backpacks are elsewhere**: their colours and per-camo secondaries are in **`26_-_TP_BackPacks_Bivouac`**, also in `DataPC_patch_01`. A user who could only find olive and black in the Katya tables was pointed there and confirmed it (2026-10-07).

### What the table looks like (verified as literal text, hashes verified)

These are two column screenshots and one row screenshot of an ATK export, transcribed verbatim. They show a **second kind of BuildTable column**, different from the mesh and skeleton columns in [`../reference/buildtable-xml.md`](../reference/buildtable-xml.md). This one doesn't assemble parts. It **writes a value into a material parameter**.

```xml
<BuildColumn ID="4160749568" Index="26">
  <Value Name="Pass" Type="Enum" EnumName="BuildColumnPass" ValueName="PropertyModifications1">4</Value>
  <PropertyPath Name="TargetProperty" ID="4160749569">
    <List Name="Nodes">
      <PropertyPathNode ID="4160749570">                  ← node 1: WHICH material
        <Value Name="Index" Type="Int16">0</Value>
        …Condition / Condition2 / TargetPropertyID all 0…
        <MaterialPropertyPathNodeSolver ID="4160749571">
          <Value Name="UseFlagMask" Type="Bool">True</Value>
          <Mask16 ID="4160749572">
            <Value Name="MaterialMatchMask" Type="Byte[]">00 00 01 00 00 00 00 00 00 00 00 00 00 00 00 00</Value>
          </Mask16>
          <Handle Name="TargetMaterial"><Value Name="Value" Type="UInt64" Path="0">0</Value></Handle>
          <Handle Name="TargetMaterialTemplate">
            <Value Name="Value" Type="UInt64" Path="DataPC\CHR_Cloth_V2\CHR_Cloth_V2.MaterialTemplate">1439948785395</Value>
          </Handle>
        </MaterialPropertyPathNodeSolver>
      </PropertyPathNode>
      <PropertyPathNode ID="4160749573">                  ← node 2: WHICH parameter
        <Value Name="Index" Type="Int16">-1</Value>
        <Value Name="MatchAllConditions" Type="Bool">True</Value>
        <Value Name="TargetPropertyID" Type="UInt32" HashName="Layer2-Detail1-zColor">2578555680</Value>
      </PropertyPathNode>
    </List>
    …
</BuildColumn>
…
<BuildRow ID="4160749610">
  <Value Name="Weight" Type="Single">1</Value>
  <BuildTag Name="Tag" ID="4160749611" Tag="3643683489" TagName="3643683489" />
  <List Name="Components" Type="DynamicProperty">
    <DynamicProperty Index="26">
      <Value Name="DataType" Type="UInt32" HashName="0">0</Value>
      <Value Name="Type" Type="UInt32">851968</Value>
      <Value Name="Unk00" Type="UInt32">0</Value>
      <Vector4><Vector4><X>0.4156862745098039</X><Y>0.7450980392156863</Y><Z>0.7450980392156863</Z><W>1</W></Vector4></Vector4>
    </DynamicProperty>
    …
```

Read it as: *in every material built from the `CHR_Cloth_V2` template whose flags match the mask, set the parameter `Layer2-Detail1-zColor`; the value comes from the row.*

> **Verified (this KB, 2026-11-30):**
> - `TargetPropertyID` is **CRC32 of the parameter name**, case-sensitive: `zlib.crc32(b"Layer2-Detail1-zColor") = 2578555680` and `zlib.crc32(b"Layer2-Detail4-Color") = 3910700738`. Both match the screenshots. This is the same hash space as resource type ids ([`../reference/resource-type-ids.md`](../reference/resource-type-ids.md)).
> - `Type 851968` = `0x0D0000` is **`Vector4`**, type 13 in ATK 1.3.1's `PropertyRegistry` (`0` Bool … `10` Float, `11` Vector2, `12` Vector3, `13` Vector4). It extends the `Type` table in [`../reference/buildtable-xml.md`](../reference/buildtable-xml.md#field-notes-inferred-unless-marked).
> - `DataType` is `0` on these row components. They carry an inline value and point at no resource, unlike the `GraphicObject` and `Skeleton` handles elsewhere.
> - A row component fills the column with the same `Index`, as everywhere else (verified 2026-09-16).

### The colour channels (field-reported, hashes verified)

| Parameter (`TargetPropertyID`) | CRC32 | Index in the example table | Role, per SamiPuma |
| --- | ---: | ---: | --- |
| `Layer2-Detail1-zColor` | `2578555680` ✓ | 26 | **Primary**: "parts of your outfit that are camoable" |
| `Layer2-Detail4-Color` | `3910700738` ✓ | 23 | **Secondary** |
| `Layer2-Detail2-Color` | `2328411128` | — | "Some outfits and mods use other ones like detail2,3,5" |
| `Layer2-Detail3-Color` | `750760012` | — | 〃 |
| `Layer2-Detail5-Color` | `1332708726` | — | 〃 |

The last three CRC32s are **computed from the names**, not seen in a file. They tell you what to search for. The thread never names their parameters directly. The spelling follows the pattern of `Detail4`, and that pattern is *inferred*.

**Index numbers are per file.** 26 and 23 belong to the table in the screenshots. Each table declares its own columns, so look the number up at the top of the file you're editing. The example row also fills Indexes 22 and 24, with no 25.

### The procedure (SamiPuma, condensed)

> ⚠️ **Every procedure on this page ends in a repack.** Copy each forge you will repack outside the
> install first. On a modded install ATK's `Backups\` holds the *oldest* state it saw, so restoring it
> wipes every installed mod ([`07-modding-workflow.md`](07-modding-workflow.md)).

1. In `DataPC_patch_01.forge`, unpack `##_-_MIS_Y2E4_Katya_Maksimov.data` and search inside it for `solidcolor`.
2. Double-click the colour/slot BuildTable you want, press **Save**, and open the sibling `.xml`.
3. Search for `Layer2-Detail1-zColor` and look up to its `BuildColumn Index`. Do the same for `Layer2-Detail4-Color`.
4. Scroll down (or search `buildrow`) to the row's `DynamicProperty` blocks with those Indexes.
5. Set `X Y Z` to the colour's **R G B divided by 255** (e.g. 147 → `0.5764705882352941`). **Leave `W` at 1.**
6. *Tip:* also paste your secondary colour into the row's **other** colour Indexes. "Most clothing uses Zcolor as primary anyways", and doing this prevents surprise secondaries on items that use Detail 2, 3 or 5.
7. Save, right-click the XML → **Compile**, repack the Katya container, then `DataPC_patch_01`.
8. Do it again for every gear slot that should take the colour.

### Limits and open points

- **It doesn't work for "None".** SamiPuma, 2025-12-20: "this method in this tutorial does not work for 'none' only for actual color slots." To change how an item looks with no colour selected, edit that item's own `.Material`.
- **Which parts are primary and which are secondary is decided by the item's `Mask1Map`**, not by these tables. To recolour a part (the Velcro on a helmet, a dump pouch), that part "has to be masked the same way as the other parts that take primary". SamiPuma called `Mask1Map` and `.material` editing "a whole other tutorial". Later he said "im pretty sure I explained this in the tutorial". It isn't in the steps; it's only in his replies.
- **`W` is untested.** Kamzik123 asked whether `W` controls camo opacity, and nobody tried. Kamzik did report that lowering the **alpha of a texture camo's `Mask1Map`** made the camo semi-transparent.
- **Turning camo off entirely.** In the backpack tables, "each build row contains a modifier entry in which setting 0 or 1 would turn another entry on or off … setting that to 0 takes off camo no matter what". *(Field-reported, SamiPuma; no XML shown.)*
- **Weapons work differently.** Where weapon solid colours live: "I've never looked into it" (SamiPuma, 2026-03-24). They are database records, see [§3](#how-a-weapon-paint-is-built).
- **Emissive colour** (NVG and helmet lights) is a separate lever: open the `*_emissive.material` as XML and edit the `XYZ` of **"color 5"**. Many helmets share one emissive material ID, so the colour can leak between them. Re-log while wearing the edited one, or give it its own material ID in both the XML's top line and the `.mesh`'s material list. *(Field-reported, SamiPuma, 2025-08-22.)*
- **Camo patterns themselves** are textures: "replace the camo jpg of another camo in game" (SamiPuma). This matches the resource-only fingerprint in [`../reference/mod-anatomy.md`](../reference/mod-anatomy.md) and the texture rules in [`09-textures.md`](09-textures.md). SamiPuma's separate secondary-colour tutorial for camos edits the `26_-_TP_BackPacks_Bivouac` tables instead (thread `1477853343136092200`, not yet absorbed).

---

## 2. Environmental dirt is vertex colour

GRB dirties gear with snow, mud and dust as you crawl, and it decides *where* from the mesh's **vertex colours**. Vanilla gear does it, and modded gear often doesn't. Three practitioners have worked this from different ends, and **they do not agree on the mechanism**.

### What ATK shows you (verified as literal text)

Shadadi_'s screenshots of ATK's Mesh Viewer show the **Replace → Import Options** dialog exactly:

| | | |
| --- | --- | --- |
| ☑ Positions *(locked)* | ☑ Vertex Color 0 | ☑ UV Coordinates 0 |
| ☑ Normals *(locked)* | ☑ Vertex Color 1 | ☑ UV Coordinates 1 |
| ☑ Tangents | ☑ Vertex Color 2 | ☑ UV Coordinates 2 |
| ☑ Binormals *(locked)* | ☐ Vertex Color 3 | ☐ UV Coordinates 3 |
| ☑ Skin data | ☐ Vertex Color 4 *(disabled)* | ☐ UV Coordinates 4 *(disabled)* |
| ☑ Automatic Rescale *(locked)* | | |

The footer shows the vertex format of the mesh being replaced, a modded top's LOD0:

```
Pos3s_Col1s_Norm3ub_Col1ub_Tan4ub_Binorm4ub_Tex2s_Tex2s_Tex2s_Joint8_Col4ub
```

Note the **`Joint8`**: eight bone influences per vertex. Every vanilla garment this KB has read carries `Joint4` ([`10-meshes-and-skeletons.md`](10-meshes-and-skeletons.md)). Whether this top is `Joint8` because of how the modder exported it, or because some vanilla tops are `Joint8` too, wasn't checked.

That is **three colour streams** (`Col1s`, `Col1ub`, `Col4ub`) and three UV sets, which is consistent with Vertex Color 0–2 and UV 0–2 being the ticked boxes. *(The stream→checkbox mapping is inferred.)* In Blender the first three colour attributes arrive as **`Col`**, **`_COLOR_1`** and **`_COLOR_2`** (jur3uk). ATK's string table carries both `COLOR_` and `_COLOR_` prefixes, which fits glTF's `COLOR_0` plus application-specific `_COLOR_n` attributes. *(Verified as strings in `AnvilToolkit.dll` 1.3.1; the naming behaviour itself is from [`10-meshes-and-skeletons.md`](10-meshes-and-skeletons.md).)*

### Technique A: make modded gear *take* dirt (jur3uk, December 2024)

1. The mod has to be built properly: "clothes should have all 5 LODs from LOD0 to LOD4 … and you cannot just copy lod to lod". The five tiers are real; see [`08-naming-conventions.md`](08-naming-conventions.md).
2. Export the **LOD0** mesh to GLB and open it in Blender.
3. Paint the **first three vertex colour channels black**: `Col`, `_COLOR_1`, `_COLOR_2`.
4. Export a GLB with what he calls the "ATK operator profile" for **Blender 4.0** (undefined in the thread; presumably a saved glTF-export preset, *inferred*) (he used 4.0.3; "newer seems to have problems").
5. In ATK, replace the mesh with the new GLB, **selecting the first three vertex colours**, and save.
6. "**YOU DO THIS ONLY IN LOD0** … LOD0 controls dirt and weather effects, other LODs give you camo on top, like layers."
7. Repack.

He says painting is selective: "you can even control, where dirt stick and where not". He tested it only on YourMomsChestHair's gear.

### Technique B: dirt *and* dynamic patches (jur3uk, 2024-12-13)

FlawlyBoy pointed out at once that painting black kills **dynamic patches** (the swappable insignia). jur3uk's diagnosis: "dynamic patches and dirt reside on the same channel, they cannot work together as black is interpreted as alpha." His workaround:

1. Duplicate the working LOD0 mesh, set **only `_COLOR_2`** to black on the duplicate, and give it a **new ID**.
2. Reference the duplicate in the item's BuildTable wherever its LOD0 or its `LODSelector` (the resource that groups an item's LOD meshes and picks one by distance) is referenced. This adds a second mesh, the same way [`../reference/buildtable-xml.md`](../reference/buildtable-xml.md#procedure--add-an-object-to-an-item-spncryn) adds a scrim.
3. Two identical meshes Z-fight. Offset the dirt mesh slightly (e.g. `0.001` on Z, or scale it up a touch).
4. Repack. It can be applied to other LODs too, "to achieve proper dirt effects on distant AI teammates".

His screenshots show snow and mud on the outfit with a shoulder patch still visible. Nobody else reported testing it.

### Technique C: *remove* dirt (Shadadi_, via FlawlyBoy, 2026-04-17)

1. Unpack the item's `.data` (both `TP_` and `FTP_` if the mod ships both) and open its **`LOD0.Mesh`** in the Mesh Viewer.
2. **Export** the mesh to `.glb`.
3. **Replace** the mesh with *that same exported GLB*, using the import options above.
4. ⚠️ "Keep an eye on the 'Scale' … the scale is supposed to be 2, upon replacing it is at 1." **Set it back.**
5. Save, repack, install.

There is **no Blender step and no painting**. The before/after property panels in the screenshots show more than the scale changing: **Vertices 4069 → 4064** and **Bones 69 → 68**.

> Both drops match importer behaviour this KB has verified. `RemapBuffers` rebuilds the vertex list by walking the faces, so a vertex that no face uses is dropped: the Madera coat went 12,502 → 12,498 ([research log 2026-09-09](../meta/research-log.md#entry--2026-09-09--the-dropped-colour-channel-is-an-unset-global-and-the-importer-does-not-reconstruct-a-vertex-format-at-all)). The importer also keeps only bones that carry weight: the Walker coat went 30 → 25 ([2026-09-08](../meta/research-log.md#entry--2026-09-08--live-blender-bridge-installed-atks-gltf-importer-called-for-the-first-time-the-cloth-gate-is-load-bearing)) and the samFisher top 87 → 31 ([2026-11-29](../meta/research-log.md#entry--2026-11-29-second--samfisher-is-a-deformation-rig-and-the-poncho-rig-is-generated-into-it)). So C's 4069 → 4064 and 69 → 68 are most likely five unused vertices and one weightless bone, not changes to the shape. *(Inferred: the modded mesh itself wasn't read.)*

### Field reports

| Who | Item | Result |
| --- | --- | --- |
| DeadEyeDevil | modded clothing, technique A | "enables them to adopt dirt or snow or mud when in prone camo" |
| Mauricio M | AUS SOF TBAS V5 vest, technique C | used to turn white instantly in snowy bivouacs; now "slowly takes snow/dirt effects". "Works for vests" |
| EugeneKim | modded weapon, technique C on the **WI** model (WG is the gunsmith model) | still gets dirty but cleans within 5–15 s; "Suppressors and other attachments work flawlessly" |
| Retro | — | "works for modded items, but not for vanilla items" |
| Shadadi_ | headsets | need more than one LOD changed, because helmet and cap variants are separate resources |

<a id="where-they-contradict-each-other"></a>
### ⚠️ Where they contradict each other

These are recorded as findings, not resolved:

1. **Same operation, opposite stated purpose.** A and C both touch only LOD0 and both import Vertex Color 0–2. A paints them black to make gear *take* dirt. C re-imports them unedited and calls it *removing* dirt. Mauricio's report under C describes dirt arriving gradually instead of instantly, which reads more like *fixing* dirt than removing it.
2. **Which channel carries dirt.** A paints all three. B says dirt and patches share `_COLOR_2`. Elsewhere on the server, FlawlyBoy says "paint vertex color 2 and col black" (msg `1331412318416015410`), and YourMomsChestHair says "Painting that area white in the vertex paint on colors 1 and 2" (msg `1332105779624415333`). Neither was read in context.
3. **LOD0 only, or not.** A says "ONLY IN LOD0". B says apply it to other LODs for distant teammates. C says LOD0 only, except headsets.
4. **Tooling.** A was done in Blender 4.0.3 ("newer seems to have problems"). C needs no Blender.

**What this KB can say:** technique C is an ATK round-trip, and the round-trip is **not identity**. It changed vertex count, bone count and scale on the one mesh shown. The vertex and bone drops match two verified importer behaviours (see [technique C](#technique-c-remove-dirt-shadadi_-via-flawlyboy-2026-04-17)), so the scale and the colour streams are what's left to explain. Whatever C does, it does through what ATK writes back for the three colour streams, and it's plausible that A and C land on similar colour data from different directions. *(Inferred, untested.)* The check is cheap and offline: export, re-import, and diff the three colour streams of a vanilla LOD0, a mod's LOD0, and both after the round-trip. It's on the lane-1 check list in [`../meta/next-session.md`](../meta/next-session.md).

### Related, not yet absorbed

- **Defalt**, *"Make Any Custom Mod Dirtable (Properly) & Fix Issues"*, a video tutorial (thread `1511058551022293055`, 2026-06-01). It covers instant-white-in-snow, pink/purple/black items after vertex painting, and custom snow build-up. A reply from Raven: make the diffuse "a dark grey instead of a 50%" so items read darker under camo.
- jur3uk's original reveal (thread `1314623966178054216`) is not readable from this account.

---

## 3. Fabric, glass and paint tables

> **Source:** [DeckardX's BuildTable Guide](https://t1btguide.netlify.app/) (web version, read 2026-12-22), retold in our words. DeckardX's fabric descriptions come from looking at each one in game; the game stores no names. **This KB has not checked these against bytes.** The app has the per-ID descriptions and the full glass list, so look single entries up there.

### Five fabric slots per gear material

A gear material has five slots, and each is set to a fabric ID. The **alpha channel of the item's `Mask1Map`** decides which slot each part of the surface uses:

| Slot | Mask alpha | 0–255 |
| --- | --- | ---: |
| 1 | `#000000` | 0 |
| 5 | `#808080` | 128 |
| 2 | `#b3b3b3` | 179 |
| 3 | `#e6e6e6` | 230 |
| 4 | `#ffffff` | 255 |

This is why practitioners say a proper `Mask1Map` alpha needs "a bunch of grey values" (Raven, msg `1513348342548005014`).

> **Inferred, untested:** these five slots are the five `Layer2-Detail1…5` layers in [§1](#the-colour-channels-field-reported-hashes-verified). There, `Detail1` is the primary colour and `Detail4` the secondary. If the numbers line up, black alpha takes the primary colour and white alpha the secondary.
>
> **One report points the other way.** AV 47 says to paint a part *black* in the `Mask1Map` alpha to make it unpaintable (msg `1529893714837901435`, 2026-07-23). That was about a mod SamiPuma thought had no detail map, so it may be a different kind of material. A test settles it: one item, five bands of alpha, one primary and one secondary colour.

### Fabric IDs 0–45, by family

| Family | IDs |
| --- | --- |
| Knits, jersey, fleece | 0, 1, 6, 10, 11, 24, 30, 31 |
| Woven cotton, twill, denim, linen | 2, 3, 4, 8, 17, 32 |
| Ripstop | 9, 21, 28 |
| Nylon, Cordura, taffeta | 22, 23, 29 |
| Leather, vinyl, suede-like | 12, 13, 14, 16, 18, 19, 35, 43, 45 |
| Mesh and padding | 20, 26, 37 |
| Rubber, grip, hard plastic | 15, 25, 33, 38, 41, 42, 44 |
| Other | 27 carbon fibre · 34 netting · 36 flecked · 39 stretch · 40 dusty |

- **Avoid 5 and 7.** Both showed placeholder text in game.
- **40, 41, 42 and 44 have tan dust baked in.** They look dirty whatever the weather does.

### Glass

The app lists 150 vanilla glass materials: lenses, visors, scope glass, windows and lights. Each is a finished `.Material`, so the easy way to get working glass is to **point your mesh's lens part at an existing one's ID**.

| Shader | Materials |
| --- | ---: |
| `CHR_ComplexGlass` | 71 |
| `CHR_SimpleGlass` | 43 |
| `SHD_BAS_Glass` | 25 |
| `SHD_W_Scope_Lens` | 7 |
| `CHR_MiterGlassLight` | 3 |
| `VEH_Lights_Glass` | 1 |

### How a gear paint is built

One **paint table per gear slot** has a row for every paint. The row sets the camo texture, its strength, and which colour table to use. For a camo, that colour table gives the second colour; for a solid paint, it gives the whole colour. Those are the `solidColor` tables from [§1](#where-they-live-field-reported).

The colour tables come in 11 sets, one per slot: `VAR_3-tops`, `VAR_4-pants`, `VAR_5-headgear`, `VAR_6-ScarfsBalaclavas`, `VAR_7-tacvests`, `VAR_8-Shoes`, `VAR_9-backpacks`, `VAR_10-Glasses`, `VAR_11-Gloves`, `VAR_12-headsets` and `VAR_12-NVG`.

### How a weapon paint is built

Weapon paints don't use BuildTables. They are gameplay-database records:

```
DBUnlockable_WeaponPaint_…        what the paint menu lists
  → <Paint>.DBVisualPreset        picks a base colour, a camo and a finish, plus the camo's strength
      → W_COLOR_….DBWeaponColorEntry          the base colour
      → W_CAMO_….DBWeaponCamoTextureEntry     points at the WI_CAMO texture
      → W_COLOR_…Specular.DBWeaponColorEntry  the finish: how it shines
```

The preset picks each part **by its position in the WeaponSmith lists**, not by ID. *(Inferred: so adding an entry in the middle of a list would shift every preset after it. Add at the end.)* This also answers part of an open point in §1: weapon solid colours are the `W_COLOR` entries.
