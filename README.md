# GRB Modding Knowledgebase

A human- **and** AI-readable knowledgebase for modding **Tom Clancy's Ghost Recon: Breakpoint** (GRB) — the Ubisoft *Anvil* engine, its `.forge` archives, the **Anvil Toolkit (ATK)**, and the asset-replacement pipeline the modding community uses.

> **Status:** Living research project. First established 2026-06-30. Maintained primarily through the *Tier 1 Imports* modding community. Expect rapid expansion — see [`meta/research-log.md`](meta/research-log.md) for what is **verified** vs. **inferred**, and the current open questions.

---

## Why this repo exists

GRB's official modding tools are effectively gone; the scene survives through a handful of skilled people who built **ATK** and a body of hard-won, mostly-undocumented tribal knowledge living in Discord threads. The goal here is to **capture that knowledge in a structured form** so that:

1. **Humans** new to GRB modding have a real reference instead of scattered chat logs.
2. **AI coding agents** (Claude Code and others) can load this repo as context and meaningfully *assist* with — or eventually *automate* — GRB modding tasks.

## Where this is going

The KB's long-term arc has three horizons:

1. **Research how GRB really works, through the lens of modding.** What its data is, how the engine reads it, and how we change it. Breadth and accuracy first: a trustworthy map, with every claim marked verified or inferred.
2. **A textbook that teaches it.** The verified knowledge, put in an order a stranger can learn from.
3. **Our own GRB-specific dev tooling.** ATK-like, but entirely ours. The stdlib readers and writers in [`tools/`](tools/README.md) are where it starts.

The arc's planning pages: a [coverage map](meta/coverage-map.md) of GRB's subsystems and how much the KB knows about each, a [textbook outline](meta/textbook-outline.md), a [census of our tools](meta/toolkit-census.md), and a [design sketch](meta/toolkit-design.md) for the toolkit. All four were written on 2026-12-01 and are plans, not decisions.

The current concrete objective inside that arc is the **poncho rebind** ([`meta/project-goal.md`](meta/project-goal.md)): give a new mesh an existing in-game garment's cloth physics. It steers the cloth and bone-physics work, but it is not the KB's only end goal. What is being worked on now, lane by lane, is in [`meta/next-session.md`](meta/next-session.md).

## What modding GRB actually is (the 60-second version)

GRB stores nearly all of its game data inside large **`.forge`** archive files. A `.forge` is a Ubisoft *Anvil* engine container (engine codename **"Scimitar"** — it's literally the magic string at the top of every forge). Inside a forge are many **`.data`** entries; each `.data` is itself a small container holding one or more **typed resources** — meshes, textures, materials, build tables, skeletons, and so on.

**ATK** (the Anvil Toolkit) is a Windows `.NET`/WPF application that acts as a **specialized file explorer for forges**: it unpacks a `.forge` into a browsable folder of `.data` files, lets you view/replace textures and meshes, exports resources to standard formats (**DDS**, **glTF/GLB**, **XML**), re-imports edited versions, and **repacks** everything back into a forge the game will load.

A finished asset-replacement mod is, in practice, a small set of **entries** repacked into the install's **patch forges** (`*_patch_01.forge`), which the game loads *on top of* its base forges, overriding specific entries by ID. Most cosmetic mods touch three forges together:

| Forge | Holds |
| --- | --- |
| `DataPC_patch_01.forge` | Item / inventory definitions (`WI_…`), BuildTables, entity data |
| `DataPC_extra_patch_01.forge` | Gunsmith definitions (`WG_…`, the menu weapon model) and UI |
| `DataPC_Resources_patch_01.forge` | The heavy resources: meshes (`…_LOD0–4`) and textures (`…_Mip0–N`) |

The authoring loop is: **model/texture in Blender → export to glTF/DDS → import into the forge with ATK → repack the forge in place in your install.** (You point ATK at your GRB install and repack its forges directly — there's no separate "drop a file in" step; a modded install just accumulates mods in its forges over time.) See [`docs/07-modding-workflow.md`](docs/07-modding-workflow.md).

## How to use this repo

### If you are a human
Start with [`docs/01-overview.md`](docs/01-overview.md), then read the docs in order. The research goal behind the cloth and skeleton work is [`meta/project-goal.md`](meta/project-goal.md); what is being worked on now, lane by lane, is [`meta/next-session.md`](meta/next-session.md). Use [`reference/glossary.md`](reference/glossary.md) when a term is unfamiliar. The [`examples/`](examples/) folder walks through real mods end-to-end.

### If you are an AI agent
Read [`CLAUDE.md`](CLAUDE.md) first — it is the orientation file written for you. It tells you the safety rules (e.g. **never touch a forge without a backup**), the mental model, and where to find authoritative facts. `AGENTS.md` points here too.

## Repo map

```
docs/        Conceptual documentation, numbered in reading order
reference/   Lookup tables: forge inventory, resource types, glossary, cloth section types
examples/    Worked case studies of real mods, plus the studied mod corpus
tools/       Stdlib Python readers and writers for GRB's formats (index: tools/README.md)
meta/        Research provenance, verification status, sources, open questions
```

| Doc | Topic |
| --- | --- |
| [`docs/01-overview.md`](docs/01-overview.md) | Anvil/Scimitar engine, GRB, the modding scene |
| [`docs/02-forge-file-format.md`](docs/02-forge-file-format.md) | The `.forge` archive format (binary layout, what's verified) |
| [`docs/03-data-and-resources.md`](docs/03-data-and-resources.md) | `.data` containers, typed resources, file IDs, nesting |
| [`docs/04-anvil-toolkit.md`](docs/04-anvil-toolkit.md) | ATK deep dive: tech stack, features, the file-explorer model |
| [`docs/05-three-forge-model.md`](docs/05-three-forge-model.md) | base vs. patch forges; the three-forge mod structure |
| [`docs/06-game-load-and-reassembly.md`](docs/06-game-load-and-reassembly.md) | How GRB merges many forges into one index at load |
| [`docs/07-modding-workflow.md`](docs/07-modding-workflow.md) | End-to-end: Blender → glTF/DDS → import → repack → install |
| [`docs/08-naming-conventions.md`](docs/08-naming-conventions.md) | Prefixes, LOD/Mip suffixes, the `77777` convention, ID formats |
| [`docs/09-textures.md`](docs/09-textures.md) | DDS, pixel formats, swizzling, mips, gamma |
| [`docs/10-meshes-and-skeletons.md`](docs/10-meshes-and-skeletons.md) | Vertex formats, LODs, the glTF pipeline, skeletons |
| [`docs/11-cloth-and-physics.md`](docs/11-cloth-and-physics.md) | The `.cloth` / MotionCloth format, reverse-engineered from ATK source — sections, tunable properties, how to mod cloth |
| [`docs/12-localization-and-text.md`](docs/12-localization-and-text.md) | Renaming items, weapons, and any in-game text via `LocalizationPackage` XML |
| [`docs/13-blender-for-grb.md`](docs/13-blender-for-grb.md) | Blender from a standing start, for someone who has rigged a player model before |
| [`docs/14-ai-and-npc-behaviour.md`](docs/14-ai-and-npc-behaviour.md) | The gameplay DB layer — enemy perception, fighting behaviour, reinforcement waves, health; how to read and patch it |
| [`docs/15-runtime-and-photo-mode.md`](docs/15-runtime-and-photo-mode.md) | The runtime side — code and memory in the running game; the extended photo-mode project |
| [`docs/16-gear-colour-camo-and-dirt.md`](docs/16-gear-colour-camo-and-dirt.md) | Solid colours as material-parameter BuildTables; environmental dirt as vertex colour — and where practitioners disagree |

Lookup tables of note: [`reference/forge-inventory.md`](reference/forge-inventory.md) · [`reference/resource-types.md`](reference/resource-types.md) · [`reference/resource-type-ids.md`](reference/resource-type-ids.md) · [`reference/buildtable-xml.md`](reference/buildtable-xml.md) · [`reference/cloth-section-types.md`](reference/cloth-section-types.md) · [`reference/ai-db-records.md`](reference/ai-db-records.md) · [`reference/mod-anatomy.md`](reference/mod-anatomy.md) · [`reference/grbmod-package-format.md`](reference/grbmod-package-format.md) · [`reference/install-edit-classes.md`](reference/install-edit-classes.md) · [`reference/havok-meshshape.md`](reference/havok-meshshape.md) · [`reference/grb-bone-names.tsv`](reference/grb-bone-names.tsv) · [`reference/glossary.md`](reference/glossary.md)

Skeleton bone physics (route B of the project goal): [`reference/skeleton-reflex3-physics.md`](reference/skeleton-reflex3-physics.md) (the Reflex3 format and what vanilla moves with it) · [`reference/reflex3-chain-templates.md`](reference/reflex3-chain-templates.md) (vanilla chain recipes)

Examples: [`examples/case-study-usp-tactical.md`](examples/case-study-usp-tactical.md) (a real mod, end to end) · [`examples/mod-catalog.md`](examples/mod-catalog.md) (the studied mod corpus) · [`examples/poncho-rig/`](examples/poncho-rig/README.md) (a generated poncho bone rig, untested in game)

Provenance: [`meta/research-log.md`](meta/research-log.md) (dated findings, verified vs inferred) · [`meta/sources.md`](meta/sources.md)

Techniques and sources: [`reference/hex-item-swaps.md`](reference/hex-item-swaps.md) (swap what an item *does*, a weapon's attachments, or an animation, in a hex editor) · [`reference/weapon-attachments.md`](reference/weapon-attachments.md) (add scopes, lasers and triggers: the DB half and the BuildTable half) · [`reference/gear-selection.md`](reference/gear-selection.md) (which lists the game picks each piece of gear from, and why a mod shows with one vest and not another) · [`reference/arms-and-tops.md`](reference/arms-and-tops.md) (why tops lose their arms, and the fixes) · [`reference/community-tutorials.md`](reference/community-tutorials.md) (index of absorbed Tier 1 Imports tutorials) · [`reference/crowdfund-history.md`](reference/crowdfund-history.md) (how the community funds mods, and why a third of the results never reach Nexus) · [live panel](https://dataterminals.github.io/t1-crowdfunds/)

## Tools

Every tool, one line each, is in the [table at the top of `tools/README.md`](tools/README.md#tools). Five of them carry the poncho rebind, none tested in game yet:

- **Cloth route (A):** [`clothmap.py`](tools/README.md#-clothmappy--read-a-cloths-rendersim-mapping-and-prove-it) decodes a cloth's render↔sim mapping, [`clothbind.py`](tools/README.md#-clothbindpy--write-a-cloths-mapping-put-a-garments-cloth-on-a-new-mesh) encodes a new one for a new mesh, and [`clothwrap.py`](tools/README.md#-grb-cloth-inspector--what-is-this-cloth) `--pack` puts the result back into its `.data`.
- **Bone route (B):** [`reflex3_write.py`](tools/README.md#-reflex3-writer--edit-generate-and-splice-bone-physics-never-into-the-game) writes Reflex3 bone physics (the poncho chain rig), and [`rebind_check.py`](tools/README.md#-rebind_checkpy--will-this-rebound-garment-actually-move) checks a new mesh's weight painting against the bones that rig drives.

The three click-to-run inspectors, for modders who don't code:

- **🧵 Cloth Inspector** ([`tools/`](tools/README.md)) — a click-to-run tool (window, drag-and-drop, or a standalone `.exe`) that reads a GRB cloth (`.Cloth` or `.data`) and tells you, in plain language, what it is: its cloth pieces (LODs), the size of each simulation cage, and **which visible mesh each piece drives** (read from the decoded render↔sim mapping). Backed by the exact MotionCloth reader (`motioncloth.py`). **No coding needed.** See [`tools/README.md`](tools/README.md).
- **🔎 Data Inspector** ([`tools/`](tools/README.md)) — a click-to-run tool (window, drag-and-drop, or a standalone `.exe`) that lists the typed resources inside any GRB `.data` (name, **type**, ClassID, size), Oodle-decompressing via the game's DLL. **No coding needed.** See [`tools/README.md`](tools/README.md).
- **🗂️ Forge Inspector** ([`tools/`](tools/README.md)) — a click-to-run tool (window, drag-and-drop, or a standalone `.exe`) that reads a whole `.forge` by its index (fast, no unpacking) to show its resource-type histogram, or **diff two forges by real file ID** to find mod conflicts/overrides, and check an ATK unpack folder against its forge, byte for byte, before you repack (`--folder`). **No coding needed.** See [`tools/README.md`](tools/README.md).

> The standalone `.exe` builds on the Releases page date from 2026-06-30/07-01 and predate later fixes (the
> Data Inspector build misreads every multi-resource container, fixed 2026-09-16). Use the `.bat`
> launchers or the Python scripts until they are rebuilt.

Three command-line tools worth knowing by name:

- **🧵 Rebind Check** ([`tools/rebind_check.py`](tools/rebind_check.py)) — you have put a vanilla garment's weight painting onto a new mesh and you are about to repack. This answers, **from files alone**, the question a rebind actually fails on: *does the new mesh's weight painting reach the bones Reflex3 actually drives?* Plus influence count, weight coverage, UV sets and vertex colours. Catches a dead dangle-chain before you spend a game launch on it. No Blender needed; the skeleton read uses the game's Oodle DLL, and `--donor` uses ATK via the ATK Bridge.
- **🧠 DB Inspector** ([`tools/db_inspect.py`](tools/db_inspect.py)) — walks the gameplay records inside GRB's `DBContainerEntry` (61,426 in base `DataPC.forge`, 61,462 in the post-2026-10-08-update patch) (AI perception, fighting behaviour, reinforcement waves, NPC health, loot, economy). Lists them, extracts them by regex, and `--diff`s two records of the same fixed-size type to reveal the field layout **without a schema** — which matters because ATK ships no `DB*` classes at all. See [`docs/14-ai-and-npc-behaviour.md`](docs/14-ai-and-npc-behaviour.md).
- **⚙️ ATK Bridge** ([`tools/atk_bridge.py`](tools/atk_bridge.py)) — calls **ATK's own** format engine from Python, headlessly. ATK has no command line, but `AnvilToolkit.dll` is an ordinary .NET library and the app is only a shell over it, so the community's reference implementation can be used as a second opinion against this repo's parsers. Also resolves bone names via ATK's dictionary: 820,037 entries, which are its 276,087 names each keyed three ways (as written, lower- and upper-case; verified 2026-12-01). Needs an ATK install and `pythonnet`. **Read-only by policy.**

## Community

- **Tier 1 Imports** — the primary active GRB modding community.
- **Anvil Toolkit Discord** — `https://discord.gg/vsuGFEapdq` (from ATK's README; tool support & updates).

### Used by

- **[DeckardX's BuildTable Guide + BT Swapper Tool](https://discord.com/channels/1302392670181916722/1584061775840681994/1584061775840681994)** (2026-12-19) — a Windows app, with a [web version](https://t1btguide.netlify.app/), that shows the BuildTables behind every worn item, scans an unpack folder for mod conflicts, and moves mods between slots. This KB's first credit: *"The GRB modding knowledgebase by dataterminals helped in the creation of this tool."*

## A note on accuracy

This knowledgebase is assembled by inspecting a real GRB install, the ATK distribution, and a large corpus of community mods on the maintainer's two machines (SylG5 and SylDesk; their drive letters differ, see [`meta/next-session.md`](meta/next-session.md)). Wherever a claim is **observed and verified**, we say so. Wherever it is **inferred** from naming, structure, or general Anvil-engine knowledge, we flag it as such. If you can confirm or correct something, update [`meta/research-log.md`](meta/research-log.md) and the relevant doc. Treat unverified claims as hypotheses, not gospel.
