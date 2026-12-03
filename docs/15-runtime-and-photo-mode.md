# 15 — Runtime modding and the photo-mode project

Every other page in this KB covers the **data side**: forges, `.data` containers, and the resources
inside them. This page covers the **runtime side**: code and memory inside the running `GRB.exe`.
The first runtime project is an extended **photo mode**: a free camera with no range limit, then
time control, then posing and animating the character.

> **Status (2026-10-13): planning plus offline recon.** Nothing on this page has been observed in a
> running game yet. The verified facts come from static reads of the exes and forge indexes. The
> in-game recon is the next step (see [Recon recipe](#recon-recipe-phase-0)).
>
> **Update (2026-12-03):** the first live read of GRB's memory has happened, for the test harness
> rather than photo mode. See [Reading the running game](#reading-the-running-game-the-harness-memory-probe).

## Why runtime work is possible now

> **Verified (web, logged 2026-10-04):** BattlEye was removed from GRB in 2023. Code running inside
> the game process is no longer fighting an anti-cheat.

> **Verified (Nexus mod pages, re-read 2026-12-01):** other modders already change GRB at runtime.
> - *First Person View* ([Nexus 532](https://nexusmods.com/ghostreconbreakpoint/mods/532), uploaded
>   2023-11-24, updated 2025-04-01) is a Cheat Engine table (`.ct`). Its install steps say to launch
>   GRB in DirectX 11, not Vulkan, and attach Cheat Engine to `GRB.exe`.
> - *Easy First Person* ([Nexus 2053](https://www.nexusmods.com/ghostreconbreakpoint/mods/2053),
>   uploaded 2026-08-13, updated 2026-08-17) installs through Vortex with a FOMOD and says it handles
>   DX11 itself. It was **not** run for this KB.
>
> *Provenance:* these lines were first written with the 2026-10-13 (second) log entry, which doesn't
> record the Nexus reads. On 2026-12-01 the mod 2053 page's description did not say how the mod hooks
> the game, so the earlier "DLL-style" reading is **inferred**. Its virus-scan badge then read "Some
> manually verified files", not the "some suspicious files" quoted before; the badge may have changed
> since October. The Files tab sat behind a bot check and wasn't read.

> **Inferred:** GRB still needs a connection to Ubisoft's services. Keep runtime experiments to solo
> play, never PvP. A web guide says vanilla photo mode is disabled in PvP anyway.

## The build you are touching

> **Verified (memory-mapped string search, SylDesk, 2026-10-13):** both executables embed the same build
> string:
>
> ```
> ChangeList:7793716;Version:E450_1.24;User:silex-buildfarm;Branch://tgt-streams/Y2E4.5.0;…
> ```
>
> It sits at file offset `0x50a8f90` in `GRB.exe` (536,007,208 B) and at `0x50c6ba0` in
> `GRB_vulkan.exe` (519,231,016 B). Steam rewrote both files on 2026-10-08, but the ChangeList is
> the same as the one read on 2026-10-04. That rewrite did not change the code build.

> **Inferred:** branch `Y2E4.5.0` matches title update 4.5.0, which was reported in 2022 as the
> game's last major update. Code addresses are therefore probably stable. Steam still rewrites the
> files, though, so runtime tools should find code by **byte signature (AOB)**, never by a fixed
> address, and should refuse to patch when the build string isn't one they know.

## What the files say about photo mode

**The executable has almost no readable names.** A case-insensitive search of `GRB.exe` for
`photo`, `freecam`, `debugcam` and `spectat` finds only the strings below. Anvil hashes its class
names, so the camera code can't be found by name. It has to be traced at runtime.

```
StateFlowPhotoMode
%s/photobooth_%s.bmp   %s/photobooth_%s.jpg   %s/photobooth_%s.png
ACTIVITY_SPECTATE
```

**The photo-mode UI is data.** Index-only reads (`tools/forge_inspect.py`, no payload decoded):

| Forge | Entry (64-bit ID) | Type | Notes |
| --- | --- | --- | --- |
| `DataPC_extra` | `PhotoModeGameContext` (`0x1b350c06014`) | `#3683486083` | UI game context |
| `DataPC_extra` | `PhotoModeMainContainer`, `PhotoModeMenu`, `PhotoModeGrid`, `PhotoModeSubCategoryItemList`, `PhotoModeListButtonContainer*`, `PhotoModeNonEditableButtonsLoader`, `PhotomodeTabNav*` | `#3683486083` | UI widgets. Each name carries a GUID suffix |
| `DataPC_extra` + `DataPC_extra_patch_01` | `PhotoModeDescription` (`0x1b350c11c72`) | `#3683486083` | Overridden in the patch forge **by Ubisoft**: the same ID sits in SylDesk's post-update vanilla `DataPC_extra_patch_01` (written by the 2026-10-08 update and not since; index read 2026-12-01) |
| `DataPC_extra` | `UI_ICO_PhotoMode_{Camera,Effects,Shutter,WorldSettings}_MapDesc` | `TextureMapSpec` | Tab icons |
| `DataPC` | `Entity_ObserverCamera` (`0x132c56d5d30`) | `Entity` | Not opened |

Type `#3683486083` is **`PhoenixData`**, the UI records' type (CRC32 of the name, checked 2026-12-01).

> **Verified (2026-12-03, offline):** ATK 1.3.1 has no reader for `PhoenixData`. Neither its
> 322-class registry nor any of its decompiled source names the type or its id, so ATK knows the
> name only through its CRC32 dictionary. ATK's own GRB file list (`Lists\GhostReconBreakpoint.gfl`)
> counts 4,916 `PhoenixData` records: 4,907 in `DataPC_extra` and 9 in `DataPC_extra_patch_01`
> (the list file is dated 2025-10-20, before the 2026-10-08 update; SylDesk's post-update patch
> holds 68, research log 2026-12-01 second).

> **Inferred:**
> - The icon names suggest four photo-mode tabs: Camera, Effects, Shutter and World Settings.
> - `Entity_ObserverCamera` may be the camera entity that photo mode or spectating drives.
> - No record is named for photo-mode camera limits. If the range limit and collision are
>   data-driven, they sit inside a record named for something else.
>
> *(Until 2026-12-01 this list also called type `#3683486083`'s name unresolved. It is `PhoenixData`.)*

## Plan: "unchained" vanilla photo mode first

Vanilla photo mode already has a free camera, FOV, filters and a hidden HUD. We believe two things
hold it back: a **range limit around the player** and **camera collision**. Neither has been
measured yet. Removing both gives a usable noclip camera with the least new code, and it shows
whether the approach works.

| Phase | Deliverable |
| --- | --- |
| 0 | Recon: measure vanilla photo mode, find the camera and player transforms, and find the code sites for the range limit and the collision check |
| 1 | A Cheat Engine table: patches found by `aobscanmodule`, gated on the build string, each one switching back to vanilla cleanly |
| 2 | A DLL: ImGui overlay, our own free camera, HUD and FOV control, time freeze and single-frame step |
| 3 | The character: move and rotate the player, trigger emotes, play any `Animation` (type `0x0FA3067F`) with a scrub slider |
| 4 | A per-bone pose editor using [`grb-bone-names.tsv`](../reference/grb-bone-names.tsv); AI teammates as extra models |
| 5 | Extras: time of day, weather, camera paths, supersampled capture |

Constraints, because the goal is a public release:
- Patches live **in memory only**. Never patch `GRB.exe` on disk.
- No forge is touched, so no repack is needed.
- Unknown builds fail cleanly.
- DX11 first, since the existing community tools and our earlier static reads were all on the DX11
  exe. Vulkan comes later.

**A data-side alternative for poses:** write a static pose into an emote's `Animation` clip, so that
triggering the emote plays the pose. Animation clips have already been edited in place by mods
installed on SylG5 ([`install-edit-classes.md`](../reference/install-edit-classes.md): 22 clips). The `Animation`
binary format is not decoded here yet, and **ATK does not read GRB animations**: mods that edit
clips work on the bytes, not through ATK's reader.

> **Verified (ATK 1.3.1, decompiled and checked by reflection, 2026-12-03):**
> - ATK has an `Animation` class with a binary reader, a writer and XML both ways, but its
>   `SupportedGames` list is **empty**. Its `Read` throws for every game, GRB included, and marks the
>   resource `Failed`.
> - In the GUI, `FileHandler.ProcessFile` sends `Animation` to `HandleSchemaXML`, which passes any
>   file with the `Animation` extension to the Windows shell before it even looks for a schema.
> - The reader has one layout with no per-game branches, and the source doesn't say which game it
>   was written for.
> - ATK's own GRB file list (`Lists\GhostReconBreakpoint.gfl`) counts 23,039 `Animation` records
>   (`0x0FA3067F`), 21,333 of them in `DataPC`.
>
> **Inferred:** that reader's layout is a lead for GRB's format, not a description of it. Holding it
> against one GRB clip's bytes is the first step ([coverage map](../meta/coverage-map.md), row F1).

## Recon recipe (Phase 0)

1. Launch GRB **solo** with the DX11 exe. Check that no forge edit or ATK repack is running at the
   same time.
2. Open vanilla photo mode. Record how far the camera can get from the player, whether it collides
   with walls, whether the world pauses in solo, and which toggles it offers.
3. In Cheat Engine, find the camera position: an unknown-value float scan, then move the camera and
   rescan for changed or unchanged values. Do the same for the player position.
4. On the camera position, run "Find out what writes to this address". Expect the range limit to be
   a length compare followed by a scale-back toward the player. Expect the collision check to be a
   probe that pulls the camera inward.
5. Record each code site as an AOB pattern, with how it was found.

> **Inferred caution:** if CE's default debugger interface trips the game, switch CE to its VEH
> debugger. Nobody has tested this on GRB yet.

## Reading the running game: the harness memory probe

[`tools/grb_memprobe.py`](../tools/grb_memprobe.py) is a read-only probe. It opens GRB with
`PROCESS_VM_READ | PROCESS_QUERY_INFORMATION` only, and reads only pages already resident. It scans
for byte patterns, typed values and pointers, and follows pointer chains (`scan`, `read`, `chain`,
`watch`, `hot`). Its `kilt` command reports the worn Tactical Kilt's hem height, for the in-game
test harness. Full notes: [`../meta/notes-harness-memory.md`](../meta/notes-harness-memory.md).

> **Verified (live, SylDesk, 2026-12-03, two launches of GRB.exe DX11):**
> - Opening the process read-only works; no anti-cheat interfered.
> - **The running build can be read from memory.** The image's
>   `ChangeList:7793716;Version:E450_1.24;` string sits at RVA `0x50AA990`, which is the file offset
>   above mapped through the PE section table. The PE header's TimeDateStamp is `0x64FF3174`
>   (2023-09-11).
> - Each simulated cloth seen so far (ten per launch, in both launches) is an object whose first
>   qword points at GRB.exe+0x4B28850. That address is in a read-only image section and points
>   into code, so it is read as a vtable. The object holds `(1, V)` at `+0x08`, then five
>   `{ptr, count}` slots.
> - Slot 0 is the particle buffer: `Vector4[]`, cloth-local (root-anchored), Z up.
> - The RVA held across a relaunch (ASLR moved only the base).
>
> **The rule for runtime tools**, the same as for the photo-mode patches planned above: find a
> structure by its RVA *and* check what sits there.
> - `grb_memprobe.py` gates its RVA on the running image's ChangeList, then checks the page
>   protections.
> - It also never reads a `PAGE_GUARD` page. A read-only tool can still crash a game thread by
>   clearing its stack guard. Cheat Engine skips guard pages for the same reason.

## Tooling on the reference machine (SylDesk, 2026-10-13)

- Cheat Engine 7.6 is installed.
- Visual Studio Build Tools 2022 (17.14) is installed, for the Phase 2 DLL.
- x64dbg and Ghidra are not installed. Phase 1 doesn't need them.
