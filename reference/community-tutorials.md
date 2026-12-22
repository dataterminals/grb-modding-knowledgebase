# Reference — Community tutorial index

The *Tier 1 Imports* `#mod-tutorials` forum is the closest thing GRB modding has to primary documentation. This file is the **map from those threads to the pages in this KB that absorbed them**, so knowledge is traceable back to its source and we can tell at a glance what has and hasn't been captured yet.

> **Why this exists:** the KB's rule is that provenance is never lost ([`../meta/research-log.md`](../meta/research-log.md)). Discord threads move, get edited, and are invisible to search engines. When a thread is absorbed here, it gets a row below with its message ID so anyone can go back to the original.

**Server:** *Tier 1 Imports*, guild `1302392670181916722` · **Forum:** `#mod-tutorials`, channel `1302692674863763586`
For a forum post, the **thread ID equals its opening message ID** — the link form is `discord.com/channels/<guild>/<threadId>/<messageId>`.

> **Tutorials also live outside the forum.** The most-cited BuildTable tutorial on the server, spncryn's, is an answer inside a **`#help-with-mods`** thread (`1328500299387900066`), which is why it went "not yet found" for months. When a practitioner refers to a guide that the forum doesn't seem to have, search the whole guild for a word from it, not just the forum.

## Absorbed

| Thread | Author | Date | Captured in |
| --- | --- | --- | --- |
| [Super short and simple way to move mods to another slot](https://discord.com/channels/1302392670181916722/1414435798090256437/1414435798090256437) | SAMIEVILPUMA | 2025-09-08 | [`buildtable-xml.md`](buildtable-xml.md) — BuildTable XML anatomy + the slot-move procedure. *61 replies after 2026-08-10 checked 2026-11-30: no corrections; see below.* |
| [Renaming ingame items (or basically any visible text you could think of)](https://discord.com/channels/1302392670181916722/1485672994138358001/1485672994138358001) | ViruS | 2026-03-23 | [`../docs/12-localization-and-text.md`](../docs/12-localization-and-text.md) |
| [How to swap out bandage slot for another item (and do hex item swaps in general)](https://discord.com/channels/1302392670181916722/1481311357134704753/1481311357134704753) | spncryn | 2026-03-11 | [`hex-item-swaps.md`](hex-item-swaps.md) |
| **[How To Change A Mods Model Choice?](https://discord.com/channels/1302392670181916722/1328500299387900066/1328500299387900066)** — in **`#help-with-mods`** | Deef (asker); **spncryn's BuildTable tutorial** at `1328506746540658710`–`1328520406620966952` | 2025-01-13 | [`buildtable-xml.md`](buildtable-xml.md) — swap and add procedures, ATK-compiler checks, disagreements. All 684 messages read. *Absorbed 2026-11-30.* |
| [DBContainer trigger swap (M4A1 Scout)](https://discord.com/channels/1302392670181916722/1303186014897963068/1303186014897963068) | Tenebrae | 2024-11-04 | [`hex-item-swaps.md`](hex-item-swaps.md#variant-b--re-point-or-add-a-weapon-attachment-tenebrae) — `CompatibleAttachmentSet` decoded. *2026-11-30* |
| [Animation swap (`7F 06 A3 0F`)](https://discord.com/channels/1302392670181916722/1382120711602307112/1382120711602307112) | spncryn | 2025-06-10 | [`hex-item-swaps.md`](hex-item-swaps.md#variant-c--re-identify-a-resource-animation-swaps) *2026-11-30* |
| [Adding scope options, part 1](https://discord.com/channels/1302392670181916722/1328554622906011718/1328554622906011718) and [part 2](https://discord.com/channels/1302392670181916722/1328557678490026065/1328557678490026065) (two threads) | Tenebrae | 2025-01-13 | [`weapon-attachments.md`](weapon-attachments.md) *2026-11-30* |
| [Missing reticle: DynamicProperty Index 88](https://discord.com/channels/1302392670181916722/1345165233769025661/1345165233769025661) | jur3uk | 2025-02-28 | [`weapon-attachments.md`](weapon-attachments.md) *2026-11-30* |
| [Gun laser via the Siderails BuildTable](https://discord.com/channels/1302392670181916722/1477499333900501133/1477499333900501133) | SamiPuma | 2026-02-28 | [`weapon-attachments.md`](weapon-attachments.md) *2026-11-30* |
| [Solid-colour camo via the Katya `solidColor` BuildTables](https://discord.com/channels/1302392670181916722/1365050116020637786/1365050116020637786) | SamiPuma | 2025-04-24 | [`../docs/16-gear-colour-camo-and-dirt.md`](../docs/16-gear-colour-camo-and-dirt.md) *2026-11-30* |
| Dirt-capable modded clothes — [intro](https://discord.com/channels/1302392670181916722/1314963943357415475/1314963943357415475), [steps](https://discord.com/channels/1302392670181916722/1314964081773514782/1314964081773514782), [dynamic patches](https://discord.com/channels/1302392670181916722/1317088361084620850/1317088361084620850) (three threads) | jur3uk | 2024-12-07/13 | [`../docs/16-gear-colour-camo-and-dirt.md`](../docs/16-gear-colour-camo-and-dirt.md) *2026-11-30* |
| [Removing dirt from modded clothing](https://discord.com/channels/1302392670181916722/1494826615329394799/1494826615329394799) | Shadadi_ (via FlawlyBoy) | 2026-04-17 | [`../docs/16-gear-colour-camo-and-dirt.md`](../docs/16-gear-colour-camo-and-dirt.md) *2026-11-30* |
| [Slings: edit the skeleton line in backpack BuildTables](https://discord.com/channels/1302392670181916722/1536268485506637976/1536268485506637976) | MercerBlack™ | 2026-08-10 | [`skeleton-reflex3-physics.md`](skeleton-reflex3-physics.md#field-precedent-a-released-mod-that-re-points-rigs-this-way) *2026-11-30* |
| [Weapon stat hex edits ("96 45")](https://discord.com/channels/1302392670181916722/1343727167598759976/1343727167598759976) — pinned | White IVORson | 2025-02-24 | [`weapon-stats.md`](weapon-stats.md). All 705 messages read (through 2026-10-23), with the posted files diffed against vanilla. *2026-12-03* |
| [M110 trigger swap via WeaponDBEntry `F8` entries](https://discord.com/channels/1302392670181916722/1302752877529534575/1302752877529534575) — the earliest DB tutorial in the forum | Duke of Shao | 2024-11-03 | [`weapon-stats.md`](weapon-stats.md#trigger-ids-fire-modes). Offsets still exact; his `7C` label is wrong. 33 messages. *2026-12-03* |
| [Hex primer; decoding weapon DB files](https://discord.com/channels/1302392670181916722/1302753691023052832/1302753691023052832) | Duke of Shao | 2024-11-03 | [`weapon-stats.md`](weapon-stats.md#reading-the-offsets). 6 messages; the letter table has slips. *2026-12-03* |
| [DB files converted to XML (zip)](https://discord.com/channels/1302392670181916722/1423456750438191154/1423456750438191154) | Tenebrae | 2025-10-02 | [`weapon-stats.md`](weapon-stats.md#how-we-know-the-names-check-7). The field names, resolved through ATK's hash list; lane 1's check 7. *2026-12-03* |
| [Fix missing arms after installing *Mac's Buildtable Edits*](https://discord.com/channels/1302392670181916722/1418245642966405120/1418245642966405120) | Seven | 2025-09-18 | [`arms-and-tops.md`](arms-and-tops.md#fix-b--keep-macs-and-give-the-top-its-own-arms). 19 messages. *2026-12-22* |
| Arms per top, **without** Mac's — [thread](https://discord.com/channels/1302392670181916722/1480322603729031290/1480322603729031290) in **`#arm-fixes`** | SamiPuma | 2026-03-08 | [`arms-and-tops.md`](arms-and-tops.md#fix-c--no-macs-change-one-tops-arms) *2026-12-22* |
| Arms per top, **with** Mac's — [thread](https://discord.com/channels/1302392670181916722/1485333660398911560/1485333660398911560) in **`#arm-fixes`** | SamiPuma | 2026-03-22 | [`arms-and-tops.md`](arms-and-tops.md#fix-b--keep-macs-and-give-the-top-its-own-arms), with the tank-top IDs from its replies *2026-12-22* |

Non-forum sources absorbed alongside these:

| Source | Author | Captured in |
| --- | --- | --- |
| Install-routing guide, `#on-topic` (posted ≥4×: `1525051213945503844`, `1525059603858194462`, `1525174023540179047`, `1525198009800065235`) | SAMIEVILPUMA | [`mod-anatomy.md`](mod-anatomy.md) — extension-routing table |
| "Renumber to 1" practice — ~151 messages server-wide; key: `1532105102658244873`, `1533008421249482883`, `1532445093724684360`, `1534303468192530723` | various | [`../docs/08-naming-conventions.md`](../docs/08-naming-conventions.md) |
| *Improved Sling Positions* release thread `1490019701487697970` (Q&A for the slings tutorial) | MercerBlack™ and users | [`skeleton-reflex3-physics.md`](skeleton-reflex3-physics.md#field-precedent-a-released-mod-that-re-points-rigs-this-way) |
| **DeckardX's BuildTable Guide + BT Swapper Tool** ([thread](https://discord.com/channels/1302392670181916722/1584061775840681994/1584061775840681994), 2026-12-19; [web version](https://t1btguide.netlify.app/), read 2026-12-22) | DeckardX | How gear is picked: [`gear-selection.md`](gear-selection.md), since confirmed from vanilla bytes. The app shows the game with *Individual Buildtables* installed. Arms and gloves: [`arms-and-tops.md`](arms-and-tops.md). Fabric, glass and paints: [`../docs/16-gear-colour-camo-and-dirt.md`](../docs/16-gear-colour-camo-and-dirt.md#3-fabric-glass-and-paint-tables). Its 912 item cards, fabric descriptions and 150-row glass list are not copied: use the app. The weapon guide in it is Gazza2764's and isn't absorbed. |

### Slot-move thread after 2026-08-10 (checked 2026-11-30)

61 messages through 2026-11-06. Nothing corrects the procedure. New field claims:

- Copy only the lines **after** the `BuildTable ID` line up to just before `ShuffleSelection`; including the ID line makes the move fail. Works for tops, vests and backpacks (96kamiro零, msg `1542542204814237757`). Agrees with [`buildtable-xml.md`](buildtable-xml.md).
- **The original slot keeps showing the mod** after a move, because both tables now point at the same mesh. To revert, delete the modded BuildTable, give the vanilla one a lower leading number, or let another mod take the slot (96kamiro零, 2026-08-28). The lower-number fix is the ATK repack rule from 2026-09-16 at work ([`../docs/08-naming-conventions.md`](../docs/08-naming-conventions.md)).
- **WG vs WI:** WG files are the gunsmith model, WI the in-world model. Swapping only WG leaves the world model wrong (Pulzar, 2026-10-06, confirmed by junogrey). See [`weapon-attachments.md`](weapon-attachments.md).

## Forum inventory — known, not yet absorbed

Swept 2026-11-30 by search (the bridge cannot list forum threads; see *How to add a thread*). **87 verified openers** were found, an estimated 85–90 % of the forum. The absorbed threads above are not repeated here. The categories are a first-pass guess from the opening post. **No thread in the forum is about cloth or physics.** "physics" returns nothing, and "cloth" only matches clothing textures.

| Thread | Author | Date | Topic | Cat. |
| --- | --- | --- | --- | --- |
| `1303172013942112256` | YourMomsChestHair | 2024-11-04 | Custom camo, 15 image steps | camo |
| `1305533670979014686` | The Dark Messiah | 2024-11-11 | Weapon sound swap via DBEntry IDs | sound |
| `1311467900112207965` | 🌨️ | 2024-11-27 | Unlock Everything + pre-patch DBContainer merge | install |
| `1314144525941346354` | Wouldsyde | 2024-12-05 | AWS + IGS sound compatibility guide | sound |
| `1318341084908097616` | A_BetterWay_ToDie | 2024-12-16 | Kiekeyz "ultimate mod guide" video | video |
| `1320512655383068692` | Deef | 2024-12-22 | Video guide + corrections, tracer files | video |
| *opener not found* | ViruS | ~2024-12-22 | Blender mesh edit / ATK Blender preset (replies exist) | meshes |
| `1327790154563457076` | CommanderVeers7789 | 2025-01-11 | Custom patch (`CP_Patch` diffuse / normal / UI) | textures |
| `1344680966966349884` | BossGamer | 2025-02-27 | Windows optimisation for lag | install |
| `1346789135293218816` | Deef | 2025-03-05 | Tracer/smoke mod fix after a Windows 11 update | install |
| `1354013452871667756` | MercerBlack™ | 2025-03-25 | (joke post) | — |
| `1356225119340466317` | Splinter | 2025-03-31 | Sound `.pck`/`.wem` replacement (FusionTools/quickbms) | sound |
| `1359576975663956139` | Kiekeyz | 2025-04-09 | Unlock Everything video | video |
| `1360357910382776522` | Kiekeyz | 2025-04-11 | Installing 60+ mods video | video |
| `1369300822441201695` | Linux Cola | 2025-05-06 | Custom patch video | video |
| `1369706058272210984` | DeckardX | 2025-05-07 | 7 GB camo/texture resource pack | camo |
| `1369874146321760318` | Linux Cola | 2025-05-07 | Custom camo video | video |
| `1370717854584017037` | Shadow Slayer | 2025-05-10 | Remove loadout vests by deleting `LoadOut_Vest` BuildTables | BuildTable |
| `1375085370068435005` | KrautFritz | 2025-05-22 | Hair colour via `Buyer.data` dynamic properties | BuildTable |
| `1385919994650693632` | AZER0 | 2025-06-21 | Q: restore tattoo after a gear mod | question |
| `1389207870431690845` | Szamanskyy | 2025-06-30 | Q: faction overhauls | question |
| `1389312877583925381` | Ember96 | 2025-06-30 | Q: tutorials beyond patches/camos | question |
| `1392466544545501284` | Kiekeyz | 2025-07-09 | Beginner mod guide video | video |
| `1392467892859043840` | Kiekeyz | 2025-07-09 | Spartan mod / Cheat Engine install video | video |
| `1394123317438451772` | Kiekeyz | 2025-07-13 | PSA: install all 5 individual BuildTable sets | install |
| `1394133730473410650` | Kiekeyz | 2025-07-13 | "3 tips" video | video |
| `1394250846484562123` | Kiekeyz | 2025-07-14 | *Sling Positions* install fix (MAIN file → patch_01) | install |
| `1397152523936071690` | Kiekeyz | 2025-07-22 | Vulkan vs DirectX stability | install |
| `1398237523368738816` | Deef | 2025-07-25 | Starter pack (pre-patch forges, MetaFiles) | install |
| `1398909027651682416` | SamiPuma | 2025-07-27 | Blender: separating a part within one material (video) | meshes |
| `1404542262398029946` | OddlySpecifik | 2025-08-11 | Q: change IDs / slot overwrites | question |
| `1409447419778699344` | Insurance | 2025-08-25 | Q: faction cosmetics | question |
| `1411402488510152747` | W3rze | 2025-08-30 | Lens colour via `Glass.Material` XYZW | textures |
| `1416549799242498124` | Kiekeyz | 2025-09-13 | "Easiest way" video | video |
| `1419480576418648135` | 𝕸𝕬𝕿 | 2025-09-21 | Custom UI icon in 7 steps | UI |
| `1420171963858419903` | Bethuel | 2025-09-23 | TeamSpeak radio effect (off-topic) | — |
| `1431356475288326235` | ED.GRT | 2025-10-24 | UI icon tutorial (multi-part) | UI |
| `1443565807891124379` | ajaxf50 | 2025-11-27 | Q: identify tops BuildTable names | question |
| `1443826461537603724` | Cosmo_Zaza1 | 2025-11-27 | Q: *Fear The Radio* reinforcements | question |
| `1461197647191998588` | beadsgaming | 2026-01-14 | Q: first-edit tips | question |
| `1461506199852683555` | ajaxf50 | 2026-01-15 | Suppressor swap via WeaponDBEntry hex | DB hex |
| `1466611379850055851` | CaramelNinja | 2026-01-29 | Scope reticle texture swap | textures |
| `1466891627170758778` | Kiekeyz | 2026-01-30 | "ONLY guide" video | video |
| `1467669715815104742` | Kiekeyz | 2026-02-01 | Deef's file pack video | video |
| `1468759768704356412` | Kiekeyz | 2026-02-04 | NPC overhauls showcase video | video |
| `1477853343136092200` | SamiPuma | 2026-03-01 | Camo secondary colour via `Backpack_Bivouac` BuildTables | BuildTable |
| `1484630637007863858` | Kiekeyz | 2026-03-20 | Back to vanilla without reinstall (video) | video |
| `1486092835525627954` | DeckardX | 2026-03-24 | Photo-mode posing by freezing animations | animation |
| `1486511952032436374` | Dylan | 2026-03-25 | Mods-folder organisation | install |
| `1487115215391821975` | Fulc | 2026-03-27 | Mesh "Is Hideable" flag to stop clipping | meshes |
| `1489591988826407092` | ForrestBrns | 2026-04-03 | Q: modding on Steam Deck | question |
| `1490061550550253668` | noahjstein | 2026-04-04 | Lossless Scaling / FPS | install |
| `1492993670666916058` | Zombiecookie45 | 2026-04-12 | Q: make a mask scarf accept camo | question |
| `1494190104477175829` | BarryZIO | 2026-04-16 | Q: repair an incomplete outfit in Blender | question |
| `1502009734088364122` | Dyzdar | 2026-05-07 | Q: SR25 bullet type / damage hex | question |
| `1502876836047097946` | YourMomsChestHair | 2026-05-09 | Flag/rank/name patch PSDs | textures |
| `1503480340885536819` | Dyzdar | 2026-05-11 | Helmet UI icon for a different slot | UI |
| `1506014435494592542` | kong5517 | 2026-05-18 | Tattoo UI lookup guide | UI |
| `1511058551022293055` | Defalt | 2026-06-01 | Dirt/snow-capable mods + pink/white fixes (video) | video |
| `1515395076086562957` | KrautFritz | 2026-06-13 | Metallic weapon colour via specular DB hex | DB hex |
| `1516256878278213773` | zoner | 2026-06-15 | ATK on Linux / Steam Deck via Proton | install |
| `1528560214687617104` | DeckardX (also shown as Deckard47; one account) | 2026-07-19 | All 65 vanilla camo + UI files, swap guide | camo |
| `1531414971936805026` | KrautFritz | 2026-07-27 | RGB→hex converter for `DBWeaponColorEntry` | DB hex |
| `1541743258865246288` | 96kamiro零 | 2026-08-25 | Bulk delete / re-index mod files (PowerShell) | install |
| `1550223853538517123` | Andris | 2026-09-17 | GameHex editor for WeaponDBEntry | DB hex |
| `1571392173557944350` | Appa | 2026-11-15 | "Material Basics" video | textures |
| `1572107003671748749` | Appa | 2026-11-16 | Custom loading screens / menu background | UI |
| `1573777532757741608` | lancio2324 | 2026-11-21 | Q: bring sling closer to chest | question |

Other known-but-unabsorbed material:

| Thread / topic | Why it matters |
| --- | --- |
| **Various Tweaks** ([Nexus 537](https://www.nexusmods.com/ghostreconbreakpoint/mods/537)) | A large gameplay-mod package (item wheel, class tools, NPC triggers, camera). Its "Item wheel swap" component is the working context for [`hex-item-swaps.md`](hex-item-swaps.md). Worth a case study. |
| `#help-with-mods` and `#mod-creation-help` forums | Not swept. The model-choice thread shows they hold tutorial-grade answers. An inventory pass like the one above is the next cheap win. |

**Suggested next picks**, by payoff: Shadow Slayer and KrautFritz hair (BuildTables); SamiPuma's camo secondary colour (extends docs/16); Fulc's "Is Hideable" flag (meshes).

## How to add a thread

0. **Finding threads.** *(This step uses the maintainer's own Discord bridge: private tools that read their own Discord client, not something this repo ships. Without it, use Discord's own search inside the forum channel, `in:` the channel plus a content word, and open each thread by hand.)* The Discord bridge cannot list forum threads or show their titles, except for a few the client happens to have cached. Use `discord_search` with `guildId` plus `channelId=1302692674863763586` and a content word or a `has:` filter, sorted `asc`. A message ID is a thread opener if and only if `discord_history channelId=<that id>` succeeds and returns that message first. Titles stay unknown unless cached, so the tables above describe the topic instead.
1. Fetch the full opening post **and** its replies — the replies routinely contain the corrections and gotchas that make the tutorial usable, and are often more valuable than the steps.
2. Fetch attached screenshots and read them; several threads carry their key information only in images. *(The bridge's `discord_fetch_attachment` returns only the first of two attachments with the same filename, e.g. two `image.png`s. Note which ones were missed.)*
3. Write it into a topic page (new or existing), preserving the KB's **verified / inferred / field-reported** distinction. A tutorial author's claim is *field-reported* until byte-verified — say so.
4. Add a row above, and an entry in [`../meta/research-log.md`](../meta/research-log.md) with message IDs.
5. Record contradictions rather than smoothing them over. Where practitioners disagree, or a fix worked without a known mechanism, that *is* the finding.
