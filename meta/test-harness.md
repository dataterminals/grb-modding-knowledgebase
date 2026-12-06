# The test harness: from "repack, launch, look" to a run the hub can start

> **Status, 2026-12-03 (later the same day):**
> - **Four layers, four sessions.** Layers 2, 3 and 4 each have their own session, tool and notes
>   page. This branch keeps layer 1, the orchestrator and this page. Who owns what, and the JSON /
>   exit-code contract every tool keeps: [§10](#10-who-builds-what-and-the-interface-contract-v1-pinned-2026-12-03).
>   The orchestrator's sequence: [§11](#11-the-orchestrator-one-test-end-to-end).
> - **Built on this branch:**
>   - layer 1, [`tools/grb_launch_watch.py`](../tools/grb_launch_watch.py);
>   - the orchestrator, [`tools/grb_harness.py`](../tools/grb_harness.py);
>   - the hook files and S1a's run spec (self-paced), plus a pad option, in
>     [`tools/harness/`](../tools/harness/).
>
>   Both tools pass selftests driven by stand-ins.
> - **The first real target is lane 2A S1a,** from the saved ATK repack (`S1_repacked\`), so the
>   put-in needs no ATK.
> - **Not yet:** nothing here has run against GRB. A live launch goes through the hub's window, with
>   the maintainer present.
> - **Decisions:** the maintainer's, listed in [§8](#8-decisions-for-the-maintainer).
>
> Every fact about SylDesk below was read from files on 2026-12-03, with no launch and no install
> write. Each is marked **verified**, **community-reported** or **inferred**.

## 0. Why this exists

Every in-game test so far has been the maintainer at the keyboard. They put a test in, repack in
ATK's GUI, launch, judge by eye, and take it out again. Lane 2A STEP 1 is the current example: does
a kilt cloth with reversed gravity make the hem ride up?

In Vintage Story the same loop reports itself. The server console and the code-mod API say what
loaded and what broke. **GRB has neither:**
- no console;
- no mod API;
- no log during a hang (2026-10-09: "No log was written");
- no offline mode (community-reported, [§1.3](#13-community-reported-web-2026-12-03)).

So the harness has to watch from the outside. Layer 1 uses the process, its windows, its disk reads,
screenshots, and Ubisoft Connect's log. A later layer reads the game's memory, read-only, from the
inside (layer 3).

It fits the KB's arc toward our own tooling ([`toolkit-design.md`](toolkit-design.md)). Its first job
is narrow, though: let the hub run a staged keyboard test with the maintainer's yes, without the
maintainer watching every second, and leave a report that says what happened.

## 1. What GRB's launch looks like on SylDesk

### 1.1 Verified (files read 2026-12-03; no launch)

| Fact | How it is known |
| --- | --- |
| Steam app **2231380**, Ubisoft product **62412**. The install is `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint`. `GRB.exe` (DX11, 536,007,208 B) and `GRB_vulkan.exe` (519,231,016 B) were both rewritten by Steam on 2026-10-08 | `appmanifest_2231380.acf`; Ubisoft Connect's `launcher_log.txt`; file listing |
| The build string `ChangeList:7793716;Version:E450_1.24;…` is still at offset `0x50A8F90` of `GRB.exe` | 200-byte read ([docs/15](../docs/15-runtime-and-photo-mode.md#the-build-you-are-touching) found it there on 2026-10-13) |
| The Steam manifest reads buildid `25349072`, last updated 2026-10-08, `AutoUpdateBehavior 0` (keep updated). **Steam can rewrite the game between two runs**, so the watcher checks the build string before it launches | manifest |
| **The launch is a hand-off.** Steam's `GRB.exe` exits after about 2 s, `UbisoftGameLauncher` starts, and a **second** `GRB.exe` follows. That second one is the game | research log 2026-10-10 (second); this session matched its pid below |
| `launcher_log.txt` names the game's pid: `Game with process id 23280 connected` → `has been started with product id 62412` → `disconnected` (2026-10-10 09:08:02–09:14:22) | `C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\logs\launcher_log.txt` (81 such launches logged) |
| `api_r1_log.txt` (same folder) gains **one line per game launch**, stamped with the game's pid (an `InstallerInit` error line, 2026-10-10 09:08:03, pid 23280) | file read |
| **The game's windows have fixed classes.** `ScimitarSplashScreenWindow` was registered at 14:06:30 and `ScimitarEngineWindowClass` at 14:06:38. The D3D11 swap chain followed at 14:06:45: **windowed**, resized to **1584×861**, `SwapEffect 0`, `BufferCount 1` | `<install>\ReShade.log` (the 2026-10-10 14:06 launch; ReShade logs every window class it sees) |
| `GRB.ini` is in the **OneDrive-redirected** Documents folder. It sets `WindowMode=0`, `DisplayWidth=1584`, `DisplayHeight=861`, `BackgroundFpsLimit=20` and `FpsLimit=0`. Its neighbour `GRB-SylG5.ini` is `WindowMode=1` at 1920×1080 | file read. `0` = windowed is **inferred** from the swap chain above |
| One of the two Steam accounts on SylDesk sets the launch option `-popupwindow` for 2231380. What it does to GRB is unknown | `localconfig.vdf`, the launch-option line only |
| **ReShade 6.6.2 is in the game process** (`dxgi.dll`). `KeyScreenshot=44` (PrintScreen), `SavePath=.\` (**the install folder**), `KeyOverlay=36` (Home), `InputProcessing=2`. The log shows it hooking DirectInput 8 and creating keyboard and mouse devices | `ReShade.ini`, `ReShade.log` |
| **Crash evidence:** `<install>\graphicstatedump.txt` is rewritten by a crash. It holds the build string, empty contexts and the GPU, and was last written 2026-10-10 13:45. `<install>\logs\client_crash_reporter.txt` (2025) shows `UplayCrashReporter` with reports in `%TEMP%\Ubisoft\Exception_*.breport`. `%LOCALAPPDATA%\CrashDumps` holds no GRB dump, and WER `LocalDumps` is not configured for it | file reads; registry read |
| `Documents\My Games\Ghost Recon Breakpoint\BOOT` is one byte, `0x01`, written at 14:16 on 2026-10-10, a minute before `GRB.ini` (14:17, on exit). Its meaning is unknown; the watcher records it before and after | file read |
| `DefaultBindings.map` (install root) maps pad buttons to **DirectInput scan codes**: W/A/S/D = 17/30/31/32, arrows 200/208/203/205, Start = 1 (Esc), Select = 15 (Tab) | file read. Whether the game still reads this legacy-looking file is **inferred** |

### 1.2 The signatures of past runs (research log 2026-10-09 and 2026-10-10)

These set the watcher's defaults. All were measured on SylDesk with `ReadTransferCount` and the
working set, every 5–10 s.

| Run | Outcome | Read | Working set | CPU | Responding |
| --- | --- | ---: | ---: | --- | --- |
| vanilla 0x800 (run 3) | main menu | 332 MB by 17 s, settled at **568 MB** | ~1.9 GB | — | yes |
| fixed control (run 4) | menu, then **into the world** | 331 MB by 24 s; **3.96 GB** in the world | — | — | yes |
| `0`-header container (runs 1, 2) | **froze at the splash** | **38 MB**, then nothing for 2–6 min | 864–866 MB, flat | ~1 core | yes |
| Ghost Room world switch | **boot stall at 34 %** on the loading screen | **611–613 MB**, then 0 | ~2.0 GB | ~1.2 cores | yes |
| W1, W2a (cell override) | menu fine, then **crashed during the save load** | ~1.9 GB | — | — | crash handler files |
| W5 (meshes inline) | **hang during the save load** | ~1.81 GB | — | **zero** | **no**; no crash files |

> **Verified, and it shapes the design:** by read volume alone, the menu (568 MB) and the 34 % boot
> stall (611 MB) are indistinguishable. Telling them apart takes the picture. The watcher therefore
> labels a first settle **`menu?`**, and learns the real screens from labelled screenshots
> ([§3.4](#34-references-how-menu-loses-its-question-mark)).

### 1.3 Community-reported (web, 2026-12-03)

- **There is no offline mode.** GRB needs Ubisoft's servers even solo, and Ubisoft Connect's own
  offline mode doesn't help. Sources: Steam forum threads under app 2231380, Shacknews, Game Rant.
  An unattended run therefore needs Ubisoft Connect signed in. A sign-in prompt or an update shows up
  as "the first `GRB.exe` exited and no second one came" (`exited-before-game`).
- **Steam offers DX11 or Vulkan at launch,** through a picker unless the launch option is set. `-dx11`
  doesn't work, and a path-style launch option forces one exe. A `steam://` launch would stall on that
  picker, and the watcher reports it as `no-process`.

### 1.4 Inferred, untested

- **`GRB.exe` started directly** goes through Steam's or Ubisoft Connect's restart and ends in the
  same two-process pattern. The watcher follows the newest live `GRB.exe` whichever way it started.
- **`PrintWindow(PW_RENDERFULLCONTENT)` captures the windowed DX11 swap chain** (blt model, one
  buffer), and so does a screen copy while the window is on top. Exclusive fullscreen would not be
  capturable. A minimized game renders nothing, so the frozen-picture rule is off while it is
  minimized.

## 2. The layers at a glance

| Layer | What it does | State |
| --- | --- | --- |
| **1 — launch, load, hang** | Launches or attaches. Follows the hand-off. Watches the process, windows, reads, screenshots and the launcher log. Sorts the outcome. Kills on a hang and runs the lane's put-in and take-out hooks | **built** (selftest); untested against GRB |
| **orchestrator** | Chains pre-flight → put-in → (repack) → launch → probe and drive → quit → take-out → end checks for one test, and writes one report ([§11](#11-the-orchestrator-one-test-end-to-end)) | **built** (selftest on fake tools) |
| **2 — driving the game** | Synthetic keys, frame capture, a hem-motion metric | its own session, `tools/grb_drive.py`. First sketch here: [§4](#4-layer-2--driving-the-game-design-recon-only-in-a-granted-window) |
| **3 — a read-only memory probe** | Reads the kilt's cloth state, so a cloth test returns a number | its own session, `tools/grb_memprobe.py`. First sketch: [§5](#5-layer-3--a-read-only-memory-probe-design-only) |
| **4 — repacking without the GUI** | A headless ATK repack on **copies**, checked against `S1_repacked\` | its own session, `tools/atk_repack.py`. The options it came from: [§6](#6-layer-4--repacking-without-the-atk-gui-options-only) |

## 3. Layer 1 — the watcher (built)

[`tools/grb_launch_watch.py`](../tools/grb_launch_watch.py) is stdlib plus ctypes. Its docstring
has the full usage. Its commands and JSON keys, as the orchestrator calls them, are in
[§10.2](#102-what-the-orchestrator-calls).

### 3.1 What it watches, from outside the process

- **The process.** Alive, exit code, CPU in cores, working set, bytes read and written. It uses a
  query-only handle (`PROCESS_QUERY_LIMITED_INFORMATION`): no memory reads, no writes, nothing
  injected.
- **The hand-off.** It follows the newest live `GRB.exe` or `GRB_vulkan.exe`. A process that exits is
  given `--handoff-grace` (45 s) for a successor to appear.
- **The windows.** Top-level windows by class: `ScimitarSplashScreenWindow`, then
  `ScimitarEngineWindowClass`. Responding or not comes from `IsHungAppWindow`.
- **The picture.** A capture every sample (2 s), from `PrintWindow`, falling back to a screen copy.
  Each capture gets a 96×96 luma sample, used to measure change, and a 144-bit difference hash, used
  to match references. A PNG is saved every 10 s, at each phase change, and at the hang decision.
  **A capture runs in a worker thread with a 3 s limit.** A game too busy to answer cannot stall the
  watcher.
- **Ubisoft Connect's logs.** Only the lines appended during the run are read: the game's pid
  connecting, starting and disconnecting, and the `api_r1_log.txt` line for each launch.
- **Crash evidence.** These files are compared before and after the run:
  - `graphicstatedump.txt`, `ReShade.log` and `logs\*` in the install;
  - `%TEMP%\Ubisoft\*`;
  - `%LOCALAPPDATA%\CrashDumps\GRB*.dmp`;
  - `BOOT` and `GRB.ini`;
  - Ubisoft's `game_starter_log.txt` and `crashes\`.

  It also notes whether `UplayCrashReporter.exe` appears during the run.

### 3.2 Phases

`starting → splash → boot → menu? → loading → select? → loading → world?` (or `world`, by the
HUD minimap)

| Phase | Entered when | Default |
| --- | --- | --- |
| `splash` | the splash window exists, the engine window doesn't | — |
| `boot` | the engine window appears | vanilla: ~8 s after the splash (ReShade log) |
| `menu?` | ≥ `--boot-min-mb` read, then < `--settle-mb` read over `--settle-secs` | 200 MB, 2 MB, 20 s |
| `loading` | reads resume `--resume-mb` past the settle point: a save load, or from `select?` the second load | 50 MB |
| `select?` | a load settles, or eases under `--world-settle-mb`, between `--select-min-mb` and `--world-min-mb` read; or, the same, straight from `boot` (a click-through: the unattended route presses A before the title settles): character select | 1,200 MB (character select read 1,601.5–1,605.8 MB) |
| `world?` | ≥ `--world-min-mb` read in total, then reads under `--world-settle-mb` over `--settle-secs` (an open world streams), or settled under `--settle-mb` | **2,560 MB** (since 2026-12-04; was 1,536) (worlds read 3,236–3,365 MB); 25 MB per 20 s |
| `world` | GRB's HUD minimap on two grabbed frames in a row (layer 2's detector), or a `world` reference | — |
| `loading-settled?` | settled again **under** `--select-min-mb`: a load stall, or a quick return to the menu | — |

**The world by its HUD minimap (2026-12-04).** From `boot` on, layer 1 runs layer 2's `minimap()`
from `grb_drive.py` over every frame it already grabs. Two frames in a row with the minimap make it
`world`, without a question mark (`world_signal: minimap`). `--no-minimap` turns this off, and so
does a missing or broken `grb_drive.py`. Then, as with the HUD off or a black capture, the read
volume decides, as below. The JSON's `minimap_used` says which.
- **Verified (offline, layer 2's detector on every screenshot layer 1 saved in four runs):**
  - S1a 2026-12-03, record-launch, restart and M3a on 2026-12-04: 56 shots at GRB's 1584×861
    client size.
  - Every in-world frame read **minimap** (ring 0.82–0.95, arrow 0.19–0.20).
  - No other frame did: splash, boot, menu, loading, and M3a's character select (ring ≤ 0.292,
    arrow ≤ 0.011).
  - The minimap showed 15–20 s before the reads eased: S1a +93.8 s against +113.6 s, record-launch
    +122.3 against +139.4, restart +133.3 against +148.2.
- **Inferred:** the detector's geometry is layer 2's fit for GRB windowed at 1584×861. Another
  window size, a HUD turned off, or a map full of the arrow's blue (water?) reads as no minimap,
  and the reads still decide. That fails closed.

**Character select is not the world (M3a, 2026-12-04).** GRB reads about 1.6 GB before character
select and settles there while it waits. With `--world-min-mb` at 1,536, M3a's watch called that
`world?` ("reads settled at 1605.8 MB"), and layer 2's frames showed the path still waiting at
character select. An unattended run would have started its in-world steps there.
- **Verified (the watches' `samples.jsonl`):**
  - Character select read **1,601.5–1,605.8 MB** in record-launch, restart and M3a.
  - In the first two, the pad path waited there under 20 s, so no settle fired. M3a waited longer:
    0.5 MB in the last 20 s.
  - Every world read **3,236–3,365 MB** (S1a, S1's click-through, record-launch, restart).
- **Now:**
  - `--world-min-mb` is 2,560.
  - A load that settles, or eases under `--world-settle-mb`, between `--select-min-mb` (1,200) and
    that is `select?`. Reads that resume from it are the second load, back to `loading`.
  - An easing load in that band is never a `load-timeout`. Waiting at character select is not a
    hang.
- **Inferred:** 2,560 MB sits 1.6× above character select and 0.65 GB under the smallest world
  seen. A world that loads in under 2.5 GB, reached with the HUD off, would end up `select?` and
  the watch would run to `--max-minutes`, not `world?`. No such world is known.

A phase ending in `?` is a read-volume guess. A reference match turns `menu?` into `menu` and
`world?` into `world` ([§3.4](#34-references-how-menu-loses-its-question-mark)). Since S1a, a
reference is also checked during `loading`, so a `world` match ends a load.

**The world streams.** Before S1a, `world?` needed reads to settle under 2 MB per 20 s, as the menu
does. In the open world they never settle.
- **Verified (S1a, 2026-12-03, the watch's `samples.jsonl`):** the load read about 85 MB/s
  (678.8 → 3,240.7 MB in 30 s). Afterwards, while the maintainer stood in the world, every 20-s
  window from +130 s on read **9.2–12.0 MB** (111 windows). `world?` never fired.
- **Verified (an offline replay of those samples):** under the new edge, `world?` comes at +113.6 s,
  52 s into the load, with 17.4 MB read in the last 20 s. The watch had killed GRB at +362.8 s.
- **Inferred, from that one run:** 25 MB per 20 s sits about twice above the world standing still,
  and far under a load. A world read while driving or flying may stream harder; then
  `load-timeout` takes it as the world instead ([§3.3](#33-hang-rules)).

**A click-through skips `menu?` and `loading`.** The world edge first ran only from `loading`, and
`loading` needs `menu?` first. On S1's run of 2026-12-04, the maintainer clicked through the title
and the menu before reads settled, and the watch stayed at `boot` while GRB was in the world.
- **Verified (that run's `samples.jsonl`):** `boot` from +30.9 s. Between 200 and 1,536 MB, the
  quietest 20-s window still read 38.4 MB, so `menu?` (under 2 MB) never fired. 3,227.8 MB was read
  by +120 s, then 9.6–15.3 MB per 20 s in the world. At +161 s the phase was still `boot`. With
  `--kill-on-hang`, `boot-timeout` would have killed GRB in the world at about +316 s. The hub
  stopped the watch by hand.
- **Now:** the same edge (past `--world-min-mb`, under `--world-settle-mb`, the engine window up)
  also applies from `boot`, `menu?` and `menu`. The menu reads about 0.57 GB, so a phase past the
  world threshold can only be a world. Since 2026-12-04 it no longer applies from `select?` or
  `loading-settled?`. Resumed reads there go through `loading`, whose settle guard keeps a 20-s
  window that is still mostly idle at a load's first tick from reading as eased. A window round
  caught that on the stand-ins.
- **Verified (an offline replay):** on those samples, `world?` comes at +136.3 s, with 15.3 MB read
  in the last 20 s.

The watch's JSON says what made it `world?` or `world`: `world_signal` is `minimap`, `settle`,
`stream`, `load-timeout`, `boot-timeout`, `attached` (a `--pid` already past the world threshold)
or `ref`.

### 3.3 Hang rules

Each rule is a reason in the report. **Only `--kill-on-hang` acts on one.**

| Rule | Fires when | Default | Fits |
| --- | --- | --- | --- |
| `not-responding` | a game window has been hung for N s | 60 s | W5 |
| `splash-timeout` | no engine window N s after the process started | 90 s | the `0`-header freezes (38 MB, minutes on the splash) |
| `frozen` | from `boot` on, the picture hasn't changed **and** less than 2 MB was read for N s (never while minimized) | 120 s | a deadlock that still answers messages |
| `stall-on-ref` | settled on a screen that matches a **`loading`** reference for N s | 120 s | the 34 % boot stall, once a reference exists |
| `boot-timeout` | never settled N s after the process started, **with less than `--select-min-mb` read** | 300 s | a boot that crawls |
| `load-timeout` | `loading` for N s without settling, **with less than `--world-min-mb` read** | 300 s | a save load that crawls |

**Past the world threshold, `load-timeout` never kills.** S1a's watch killed GRB in the world at
+301 s of "loading", with `--kill-on-hang`, and its report said `hang`. Now a load that runs past
N s with `--world-min-mb` read and a window that answers is taken as `world?`
(`world_signal: load-timeout`, unconfirmed). A window that doesn't answer is left to
`not-responding`.

**`boot-timeout` follows the same rule (2026-12-04).** A process still in `boot` (or earlier) N s
after it started, with `--world-min-mb` read, the engine window up and answering, is taken as
`world?` (`world_signal: boot-timeout`, unconfirmed) and never killed. That covers a click-through
into a world that streams harder than `--world-settle-mb`.

A process that exits on its own is a **`crash`** if any of these hold:
- the exit code isn't 0;
- a crash file appeared;
- the crash reporter ran.

Otherwise it is **`exited`** (the maintainer quit). `exited-before-game` covers a first process that
left no successor: Ubisoft Connect waiting, or a launch that was refused. **`no-process`** means
nothing appeared at all.

> **Deliberately not a rule:** a settle with no reference is never called a hang. That is the 34 %
> stall at 611 MB against the menu at 568 MB. The report says `menu?` and points at the screenshots.

### 3.4 References: how `menu?` loses its question mark

After a run, look at its screenshots. Then label one with
`grb_launch_watch.py ref add refs.json menu <run folder> <shot name>`; `world` and `loading` work the
same way. Later runs given `--refs refs.json` match each settled capture by difference hash: within
28 of 144 bits counts as a match.

A match on `menu` or `world` confirms the phase. A match on `loading` arms `stall-on-ref`. **The first
vanilla run exists to collect these.**

### 3.5 Hooks: wrapping the runbooks, not rewriting them

A lane's put-in and take-out stay the text the maintainer already reviewed in its runbook. The hooks
file ([`tools/harness/lane2a-s1.hooks.json`](../tools/harness/lane2a-s1.hooks.json),
[`lane2a.hooks.json`](../tools/harness/lane2a.hooks.json),
[`lane4.hooks.json`](../tools/harness/lane4.hooks.json),
[`lane2b-hill.hooks.json`](../tools/harness/lane2b-hill.hooks.json), `lane2b-r1` and `lane2b-r2`; schema in [§10.3](#103-the-hooks-file-schema-2))
names three things:
- **where the block lives**: a heading, a block index, and a prelude of the runbook's own `$VAR = …`
  lines;
- **the SHA-256 it was pinned at**;
- **the checks**, which are SHA-256 and `forge_inspect.py --folder` (exit 0 = IN SYNC), the same
  checks the runbooks run by hand.

| Lane | Hook block | Prelude | Checks |
| --- | --- | --- | --- |
| 2A, S1 (`lane2a-s1`) | **put-in:** `D:\GRB_Backups\2026-11-30_lane2a\S1_repacked\README.md`, its one block. It copies the two forges as ATK repacked them on 2026-12-03 and keeps both unpack folders in step. **Take-out:** the lane README's *Take a test out* | the lane README's *Variables* block (`prelude.runbook`, one folder up) | start: both vanilla forges, both IN SYNC. Launch: S1's forges `69B41D46…5BA5` and `EBAFF45E…7AB4`, IN SYNC at 2,411 and 117. End: as the 2A row |
| 2A, T1 (`lane2a-t1`), **modded baseline** since 2026-12-05 | **put-in** and **take-out:** `D:\GRB_Backups\2026-11-30_lane2a\T1_modded_repacked\README.md`, its *Put T1 in* and *Take T1 out* blocks. Forges only: each copy goes to a `.harness-partial`, is hash-checked, then renamed over the live forge. The take-out copies back from `D:\GRB_Profiles\modded\` | the README's own *Variables* block | start: the modded patch_01 `D4AB3374…` and Bootstrap `FDC8EF01…`, in the install and at the take-out's source. Launch: T1's `7CC7C3BE…E23C` and `93466483…C877`. End: as start. Exact hashes only, no IN SYNC (§11.5) |
| 2A (`lane2a`, a put-in through ATK's GUI) | *Take a test out* | the README's *Variables* block | launch: both forges IN SYNC with their folders. End: both vanilla forge hashes, both vanilla 145 tables, both IN SYNC |
| 4 | [`next-session.md`](next-session.md#lane-4--the-gameplay--ai-database), lane 4 step 8, *Undo, always* | the `$G`/`$X`/`$DB`/`$ST`/`$PK` lines of step 2's block (assignments only; its copy and move lines are left out) | start (added 2026-12-04): step 1 (the vanilla forge, IN SYNC 2,409, the vanilla DB `.data`) and the backup and DB `.data` the take-out copies back. Launch: IN SYNC + `db_patch --compare` "changed 0" (step 6). End: the vanilla forge, the vanilla DB `.data`, IN SYNC (step 9). **Put-in** (2026-12-04): `omniscience_repacked\README.md`'s block, from layer 4's headless repack; launch adds its forge and container hashes (§11.3) |
| 2B, Hill / R1 / R2 (`lane2b-hill`, `-r1`, `-r2`) | [`next-session.md`](next-session.md), lane 2, STEP 2, the poncho rig's *Take out, after every test* (block 4 of STEP 2); the same in all three | the `$G`/`$F`/`$XR`/`$ST` lines of the *Put in, take out* block (block 3; its rename, backup and copy lines are left out) | start: the vanilla Resources patch `8C295AFD…`, IN SYNC, the `live_backup` copy, the step's staged files against `SHA256SUMS.txt`. Launch: the repacked forge's hash (Hill, R1), the step's file in the unpack folder, IN SYNC 1,438. End: `8C295AFD…`, IN SYNC. Start's first check is step 0: `$XR` a fresh extract, IN SYNC (refuses on the pre-update folder or none). **Put-in** (Hill, R1; 2026-12-04): `<step>_repacked\README.md`'s block; R2 has none yet (§11.3) |

- **Pinned 2026-12-03:**

  | Hook | Pin |
  | --- | --- |
  | lane 2A take-out | `940B654B…5522`, re-checked against the README later that day |
  | S1's put-in | `40072D61…F47C` |
  | lane 4 take-out | `4985E209…8C7F`, the same on main's `next-session.md` at `6cd01a8` |
  | T1's put-in (vanilla baseline, superseded) | `2757C387…F94A`, pinned 2026-12-04; lane 2A's take-out re-checked (`940B654B…5522`) |
  | T1 on the modded baseline: put-in, take-out | `68F42878…319C`, `9C0CC919…6F01`, pinned 2026-12-05 |
  | lane 2B put-ins: Hill, R1 | `B45EDB4A…B167`, `6D0FD7E4…CD2C`, pinned 2026-12-04 |
  | lane 4 put-in | `054DEE09…25BA`, pinned 2026-12-04 |
  | lane 2B take-out (all three steps) | `04BDFEAB…1624`, pinned 2026-12-04 from main's `next-session.md` at `8614bf1`; lane 4's re-checked |

  The session that wrote the harness pinned them after reading each extracted script line by line
  against its runbook. **The hub re-reads `hook show` before the first live run.**
- **If a runbook block changes, the hook refuses** until it is re-reviewed and re-pinned. Lane 2A's
  README says to rename `114_-_` if the fresh unpack numbers the table differently; doing that changes
  the pin, by design.
- **The pin is checked before the launch,** so a run never starts without a working undo.
- **The take-out runs only when no `GRB.exe` is alive.** It runs from the repo root, as the runbooks
  assume. Its script and output are saved in the run folder.
- **The put-in is a hook when it is file copies.** S1's is: the forges ATK already repacked are
  copied in. A put-in that ends in ATK's GUI repack (the plain `lane2a` file) stays with the hub and
  the maintainer, and the launch checks confirm the repack landed. Layer 4 may later make that a step
  too, on copies.
- **A held hooks file runs nothing** (`hold`, §10.3): every hooks file staged on vanilla is held since the install moved to the modded profile (§11.5).
- **A put-in runs only from the start state** (`checks.start`, the vanilla hashes and IN SYNC), with
  no `GRB.exe` and no `AnvilToolkit.exe` alive.

### 3.6 Guards

- **`--granted "<who said yes, when>"`.** Launching, killing or running a hook refuses without it. An
  attach-only watch is pure observation and needs none.
- **No launch while `AnvilToolkit.exe` runs.** The rule comes from [`toolkit-design.md` §6.3](toolkit-design.md#63-install-writes-t3).
  It fired for real during this session's own selftest: ATK was open on SylDesk. The selftest's
  stand-ins are now exempt.
- **No launch over a running GRB.** Attach instead.
- **The build string must be the known one,** or the run carries a warning (`--strict-build` refuses
  instead).
- **The kill is `taskkill /F /T /IM GRB.exe`** (or `GRB_vulkan.exe`) for the game. Anything else is
  killed only by PID; the selftest's stand-ins are `python3.13.exe`, like many other sessions'
  processes.
- **Run folders** default to `%USERPROFILE%\grb_harness\runs\`. They are refused inside the install
  or the repo. Reports write `C:\Users\<user>`.
- **A run folder must be visible to other processes.** SylDesk's `python.exe` is the Microsoft Store
  build. New files it creates under `%LOCALAPPDATA%` or `%APPDATA%` go to its package's private
  `LocalCache`: Python sees them, and PowerShell, cmd and Explorer don't. S1a's first run lost its
  put-in that way. Each tool writes a file into its new run folder and asks `cmd.exe` whether it is
  there; if not, it refuses with exit 5 before any launch or hook.
  - **Verified (SylDesk, 2026-12-03):** files Python created under `%LOCALAPPDATA%` and `%APPDATA%`
    were invisible to cmd and PowerShell. Under `%TEMP%` (which sits inside `%LOCALAPPDATA%`) and
    `%USERPROFILE%` they were visible.
- **The watcher caps its own memory** with a Job Object (1.5 GB per process, breakaway allowed).
  `--launch exe` starts the game outside that job or refuses. A capped game would die at 1.5 GB.
- **It never presses PrintScreen:** ReShade would save into the install folder.

### 3.7 What a lane 2A run would look like

**S1a asks one question:** with the kilt's cloth gravity reversed, does the hem ride up or float (the
modified cloth took effect), or hang normally (it didn't)? A hang at the splash or the load is an
answer too: the lane README then sends the next test to C0.

The hub's window is granted, the maintainer says yes, and both are present. The hub starts one
command in the background, because a run outlives a 10-minute tool call:

```powershell
python tools\grb_harness.py run tools\harness\s1a.run.json --granted "hub window <time>, maintainer yes"
```

It runs [§11](#11-the-orchestrator-one-test-end-to-end)'s sequence with
[`lane2a-s1.hooks.json`](../tools/harness/lane2a-s1.hooks.json) and
[`s1a.run.json`](../tools/harness/s1a.run.json):

1. **Pre-flight.**
   - GRB and ATK are closed.
   - The build string is the known one.
   - Both pins match.
   - The install is vanilla and IN SYNC.
2. **Put-in:** S1's two forges are copied in, then the launch checks run (S1's hashes, IN SYNC).
3. **Launch** through Steam. Layer 1 watches until the world has loaded, killing on a hang.
4. **In the world.** The test save already has the Tactical Kilt (`GEAR125_Kilt`) on.
   - The run's stderr says loudly: **stand still in third person, no walking, no crouching**, until it
     says the maintainer may move. The hub relays it.
   - Layer 3 then finds the kilt's buffer (12–22 s) and samples the hem for 40 s.
   - There is no drive: layer 2's injected input moved the character in only 2 of 6 live runs.
   - Until layer 3's tool is on this branch, the step is skipped as optional, and the maintainer looks
     instead.
5. **Quit:** layer 2's quit script (`WM_CLOSE`; it worked live, 3 s, no dialog), or the maintainer.
   Layer 1 watches the game exit.
6. **Take-out and the end checks:** vanilla and IN SYNC again.
7. **The verdict sorts the outcome into the README's own table:**
   - a hang at the splash or the boot → `hang` (`splash-timeout`, `boot-timeout`, `frozen`);
   - a hang during the save load → `hang` (`load-timeout`, `not-responding`) or `crash`;
   - a load → `rides-up`, `hangs-normally` or `unclear` from layer 3's number. With no number, the
     verdict is `loaded, needs eyes`, with screenshots.

The thresholds are provisional: layer 3's human-driven vanilla numbers back them (§11).

**The pad option.** [`s1a-pad.run.json`](../tools/harness/s1a-pad.run.json) is the same test, with
the same hooks, with scripted motion from layer 2's virtual pad. It is not the default. Step 4
changes:
- The cue asks the maintainer to stand on open ground in daylight, because foliage and night
  under-read `did_not_arrive`. They click into GRB at once, then keep their hands off the keyboard,
  the mouse and any pad for about two minutes.
- The cue reaches the maintainer late (about 29 s in Part A), so the drive waits up to 45 s for
  the click (`--wait-focus 45`; layer 2's default is 10 s, which would refuse a late click with
  exit 5 and no phases). It never pulls GRB forward itself: `--take-focus` would, and that is the
  maintainer's call. The probe samples 60 s, so the motion stays inside its window.
- Once layer 3 is sampling, the drive runs `kilt-motion` on the pad. The verdict is the standing
  median over its stand, stop, settle and settle2 phases, with layer 2's camera metric as the
  cross-check.
- The drive is `grb_drive.py run --script kilt-motion --input pad`, as layer 2 pinned it at
  `050fa24`. It has been tested offline only, never against GRB.
- **A pre-flight pad probe** (`grb_drive_pad.py probe`, which opens the ViGEm bus and plugs
  nothing) runs before `check start`. A machine without the bus stops there, before anything is put
  in. Without it, the drive would exit 4 `pad_unavailable` only once GRB had loaded.
- Since the four branches merged, `plan` shows every one of `s1a-pad`'s 15 steps ready, the pad
  probe included.

### 3.8 Verified by the selftest vs untested

> **The full layer 1 `--selftest` after the M5 follow-up: 116 checks, all passing, twice** (2026-12-04
> 09:36 and 09:37, GRB closed, after the hub's all-clear). The round before the fix of `select?`'s
> shortcut failed `select-world` (a `world?` in the first tick of the second load) and `boot-hang`
> (the new band held its reads). The orchestrator's selftest is **447** with the cross-check wording
> case.
>
> **Updated after the second reader's review of M5 (2026-12-04):** layer 1's `--no-windows` has **80
> checks**, all passing. The 80th: probe stays at exit 0 when the Steam Input read raises, and lists
> Steam's pids. The orchestrator's has **446**, seven new scenarios for the review's findings
> (§11.1). New stand-in, waiting for a window round: `click-select`, a click-through that waits at
> character select past `--boot-timeout`, expected `select?` and never killed.
>
> **Updated for the unattended route (M5, 2026-12-04):** layer 1's `--no-windows` has **79 checks**,
> all passing. The new ones:
> - `vdf_load` (nesting, escapes, comments, a repeated key, a broken file);
> - `steam_input_state` on a fake Steam tree: off, on and can't tell, with no account id or path in
>   its JSON;
> - `--stop-file` on a windowless child process: `stopped`, exit 0, the process untouched.
>
> The orchestrator's has **410** (§11.1). The full window round wasn't rerun for this change: it
> touches no stand-in scenario.
>
> **Updated after M3a's character select (2026-12-04):** `--no-windows` has **70 checks**, all
> passing. The orchestrator's has 354, unchanged.
> - The new unit checks: layer 2's detector loads; it sees a synthetic HUD minimap at 1584×861 and
>   not the same frame without one; the defaults put character select between the two thresholds.
> - The full `--selftest` adds three stand-in jobs:
>   - `select-world`: the stand-in settles at "character select", loads again and draws a HUD
>     minimap. That gives `select?` and then `world` by `minimap`, through layer 1's own
>     PrintWindow capture.
>   - `select-reads`: the same with `--no-minimap` gives `select?`, then `world?` by `stream`.
>   - `select-band`: an eased load in the band stays `select?`, never killed.
> - The first full round passed all but `load-hang`. That test's stand-in now eases inside the band,
>   so it is `select?` by design; the band is now emptied for it.
> - **The full `--selftest` after that fix: 105 checks, all passing** (SylDesk, 2026-12-04
>   08:11–08:12, with GRB closed, per the hub).
>
> **Updated after S1's click-through (2026-12-04):** the full `--selftest` has **98 checks**, all
> passing; `--no-windows` is still 67, and the orchestrator's 354. There are three new stand-ins
> that read straight from the boot into a streaming world, with no settle between:
> - `click-through` becomes `world?` by `stream`, with no `menu?` or `loading`;
> - `click-heavy`, past `--boot-timeout`, becomes `world?` by `boot-timeout` and is never killed;
> - `boot-hang`, with the same reads under the world threshold, is still a `boot-timeout` hang,
>   killed.
>
> **Updated after S1a's first runs (2026-12-03):** layer 1's `--selftest --no-windows` has **67
> checks**, and the full `--selftest` **95**, all passing. The orchestrator's has **354**.
> - New in layer 1: the default run root is outside `%LOCALAPPDATA%`; `cmd.exe` sees a file
>   written in `%TEMP%`; a path with `%` goes through PowerShell's `-LiteralPath`; a folder cmd
>   can't see is refused with exit 5.
> - Three new stand-ins keep reading after their load, as the open world does:
>   - `world-stream`: about 8 MB per 2 s becomes `world?` by `stream`;
>   - `world-heavy`: about 40 MB per 2 s, past `--load-timeout`, becomes `world?` by `load-timeout`
>     and is never killed, even with `--kill-on-hang`;
>   - `load-hang`: the same reads under the world threshold are still a `load-timeout` hang, killed.
> - The old `world` stand-in runs with `--world-settle-mb` at `--settle-mb`, so the settle path
>   keeps its own check.
> - New in the orchestrator: a run folder cmd can't see is refused after the probe, before any
>   hook. The real check sees a folder in `%TEMP%`. `plan` flags a run root under `%LOCALAPPDATA%`
>   on Store Python.
>
> **Updated later on 2026-12-03, after the contract work:**
> - **`--selftest --no-windows`: 60 checks, all pass.** They cover the units, every command's JSON
>   and exit codes, schema-2 hooks with an outside prelude, pin refusals and `check start`. Nothing
>   opens a window or captures.
> - **The full `--selftest`: 84 checks, all pass** (SylDesk, after the hub's all-clear). The
>   stand-ins now sit off-screen, past the right edge of the virtual desktop, and are no longer
>   topmost. They are captured with `PrintWindow` only, which does show an off-screen window's updates
>   (the check that a menu screenshot isn't black passes). The first version was topmost on the top
>   edge, and the maintainer saw it as colour blocks across their screen.
> - **Covered only by a live run:** the screen-copy fallback, and everything against the real GRB.
> - **The orchestrator's selftest: 346 checks on fake tools, all pass,** in 21–60 s depending on
>   load. They include every standing-phase and aborted-drive case, and the maintainer cues. They
>   also check that every shipped run spec in `tools/harness/` loads with no warnings.
>
> The 33-check run described next is the first version's.

**Verified (`--selftest`, 33 checks, SylDesk, 2026-12-03).** Stand-in processes register both game
window classes, read from disk, and then do one thing each:
- settle (→ `menu?`);
- load more (→ `world?`);
- sit on the splash (→ `splash-timeout`, killed by PID, take-out run from a pinned runbook block, end
  check run);
- stop answering (→ `not-responding`);
- stop changing their picture (→ `frozen`);
- exit with `0xC0000005` (→ `crash`);
- hand off to a child (→ the child is followed).

Also covered by unit checks:
- the PNG writer, the change measure and reference matching;
- runbook extraction, including fences indented inside list items;
- pin refusal after an edit;
- the log tail across rotation, the launcher-log parser;
- the guards.

`probe` ran read-only against the real install and launcher.

**Untested against GRB:**
- capture of the real DX11 window;
- the real hang thresholds;
- `--launch steam` with or without Steam's picker;
- `--launch exe`;
- the kill and the take-out on the real install;
- the `check` commands against the real forges.

Those last checks hash an 831 MB forge and read the unpack folder, which waits for an announced
window. ATK was open during this session.

## 4. Layer 2 — driving the game (design; recon only in a granted window)

> **Now its own session's work:** `tools/grb_drive.py` and `meta/notes-harness-input.md`, on their own
> branch. This section is the first sketch that work started from.

**The goal:** load the save, stand, walk, sprint, stop, and open the gear menu or photo mode, with no
hands on the keyboard. Then a cloth test's screenshots are taken the same way every time.

**What points the way (verified above):**
- The game uses **DirectInput 8** for keyboard and mouse (ReShade's log).
- Its default bindings are **DirectInput scan codes**.
- So `SendInput` would have to send `KEYEVENTF_SCANCODE` events: W = 0x11, Shift = 0x2A, Esc = 0x01,
  Enter = 0x1C, arrows with the extended flag. Virtual-key-only events are likely to be ignored
  (inferred).

**Why it is brittle, and the rules that follow:**
- **Focus.** `SendInput` goes to whichever window has focus, not to the game. If the game loses focus
  mid-script, the keys land in the maintainer's other windows, perhaps a terminal.
  **Rule:** check that `GetForegroundWindow()` is the game's engine window before every key, and
  abort otherwise. A background process can't reliably take focus. The maintainer clicks into the
  game once, or the script starts from the foreground.
- **Popups the harness can't predict.** GRB is always online. The menu can show news, rewards, a
  Ubisoft Connect overlay, or an EULA after a patch. Every step screenshots before and after, and
  stops on anything it doesn't recognise (references again).
- **Timing.** Load times vary, so the script waits on layer 1's phases, never on fixed sleeps.
- **Bindings and layout.** Keyboard only, never mouse coordinates: the window is 1584×861 on SylDesk
  and 1920×1080 fullscreen on SylG5. The bindings the maintainer actually uses must be read in game.
  **Which key opens the gear menu is not known from the files.**
- **ReShade** swallows input while its overlay is open (`InputProcessing=2`, Home toggles it). Keys
  are whitelisted: no Home, no PrintScreen, no Win key.
- **The other route is a virtual gamepad** (XInput; the game ships `xinput1_3.dll`). Menu navigation
  is focus-based, but it needs a driver (ViGEmBus, whose project is archived). That is an install on
  the maintainer's machine, so it is their decision.

**The cheapest big win needs no menus at all.** Prepare the test save once, by hand: kilt equipped,
operator standing in an open spot. The kilt test is then *Continue → wait for `world` → hold W, then
Shift+W, then stop, then turn*. No inventory navigation is needed.

**The recon plan for a granted window** (about 20 minutes, the maintainer present, vanilla install, no
repack; one key per step, screenshots before and after, the maintainer confirming each):
1. **Focus.** With the game in front, does a scan-code Esc open the pause menu? Does a
   virtual-key-only Esc?
2. **Title to world.** Which key passes the title screen, and does Enter on *Continue* load the save?
3. **Movement.** W held 2 s, then Shift+W, in the world. Does the character move?
4. **Gear menu.** The maintainer names the key, the script presses it, and a screenshot is taken.
   Esc backs out.
5. **Photo mode.** Its key, for a fixed camera (layer 3b).
6. **Loss of focus.** Alt-tab away mid-script. Does the foreground check stop it?

Write the outcome into this section: what works, what doesn't, and how often a run needed a human.

## 5. Layer 3 — a read-only memory probe (design only)

> **Now its own session's work:** `tools/grb_memprobe.py` and `meta/notes-harness-memory.md`, on their
> own branch. Its CLI, as pinned, is in [§10.2](#102-what-the-orchestrator-calls). This section is
> the first sketch.

**The goal:** a cloth test returns a number, not a judgement. For STEP 1: how far the kilt hem sits
above or below where vanilla's does.

**The basis:**
- [docs/15](../docs/15-runtime-and-photo-mode.md): BattlEye was removed in 2023 (verified, web).
- The build gate is `ChangeList:7793716`. Code is found by AOB signatures, never fixed addresses.
- Lane 5's Cheat Engine recon recipe teaches exactly the scans this needs.

**The measure (no skeleton needed):** hem lift = mean height of the hem particles − mean height of
the pinned particles.
- Pinned particles follow the body, so the difference cancels walking, stairs and crouching.
- Height is **Z** (inferred: the cloths' gravity is `(0,0,-10)`).
- Vanilla's hem hangs below its pins. STEP 1's reversed gravity should bring it up.

**What has to be found first, in order:**
1. **The particle buffer of the player's kilt.** Lane 5's step 3 finds the player's position first.
   The kilt cage's particle count N comes from the staged `.Cloth` (`cloth_inspect.py`, per piece).
   The scan then looks for N consecutive float triples or quads that:
   - move when the operator walks;
   - sit within a metre of the player;
   - keep the cage's rest shape (pairwise distances against `clothmap.py`'s decode).

   "Find out what writes to this address" leads to the solver's integrate step, and that site gets
   an AOB.
2. **The layout:**
   - the stride (12 or 16 bytes);
   - current vs previous positions (Verlet and PBD solvers keep both);
   - world vs model space.
3. **Particle order.** Does the buffer follow the `.Cloth`'s cage order? Check it by matching the rest
   shape. If it does, "hem" and "pinned" come straight from our own offline decode (the paint arrays
   and `MaxDistance`), which already exists.
4. **Which instance.** NPCs and teammates wear cloth too. The player's is the one nearest the player
   position.
5. **Stability.** ASLR moves the module and the heap moves the buffer. The probe re-finds the buffer
   every launch, from the signature-located code or a pointer path rooted in the module, never from a
   saved address.

**The probe itself (when built):**
- a separate tool, `PROCESS_VM_READ` and `ReadProcessMemory` only;
- it refuses unless the build string matches and every signature is found exactly once;
- no injection, no writes, no threads in the target;
- it samples at about 10 Hz for N seconds while layer 2 walks the operator, and prints the hem lift's
  mean and range;
- solo only, as docs/15 already requires.

**Layer 3b, the cheaper sibling:** photo mode with a fixed camera (layer 2), then the kilt region of
a screenshot diffed against the C0 control. The number is in pixels, with no memory work, but it
needs a camera that lands in the same place every time.

## 6. Layer 4 — repacking without the ATK GUI (options only)

> **Chosen on 2026-12-03:** a headless ATK unpack and repack **on copies**, checked against
> `S1_repacked\`. Its own session builds it: `tools/atk_repack.py` and `meta/notes-harness-repack.md`,
> on their own branch. That is option (a) below, kept off the live forge, which was the condition
> the recommendation set. The table is kept as the reasoning that led there.

The last click in the loop is ATK's repack. **The choice is the maintainer's.**

| | (a) `atk_bridge.py` drives ATK's repack headlessly | (b) our own forge writer | (c) keep the GUI |
| --- | --- | --- | --- |
| **What it is** | Call ATK 1.3.1's `ForgeFile.Serialize` through pythonnet, as the bridge already calls its readers | [`toolkit-design.md` §5](toolkit-design.md#5-the-forge-writer-our-biggest-milestone): parity and preserve modes, proven on the P0–P3 ladder | The maintainer clicks *Repack*; the harness does everything around it |
| **Policy today** | **The bridge is read-only by policy** ([toolkit-design §11](toolkit-design.md#11-decisions-for-the-maintainer)). This needs an explicit change | not started; the design recommends starting after extraction step 2, without taking windows from lane 2 | as now |
| **Known risks** | ATK writes **straight over the target** (`FileMode.Create`, no temp, no backup), so it would have to write a staging copy that we swap in ourselves. Its output isn't reproducible (`TimeStamp`, the `UMACHash` of the absolute path), so a hash can't be predicted, only IN SYNC checked. Then the bridge's known gates: the global `ActiveGame` (default Black Flag), STA, modal dialogs. It must never run alongside the GUI | the biggest milestone in the design. Until P3, an untested writer in the install | none new. It costs the maintainer a few minutes per test, and they are present for the yes anyway |
| **What the harness gains** | fully unattended put-in → repack → launch → take-out chains, soon | the same, and deterministic: a forge's hash proves the step. **The harness is the P3 rung's rig**: one swap, boot, look, restore, prove the hash | layer 1 now; layer 2 later |

> **Recommendation (the maintainer decides):**
> - **(c) now.** Every staged test can run with it today.
> - **(b) when it reaches P3,** with this harness as P3's rig.
> - **(a) only if unattended chains are wanted before (b) exists.** It would be a recorded policy
>   change for the bridge, writing to a staging copy only, never the live forge.

## 7. The safety model in one place

1. **Nothing launches, kills or runs a hook without the hub's window and the maintainer's yes**
   (`--granted`). One test in the install at a time, in the [keyboard order](next-session.md#keyboard-order-across-lanes-set-2026-12-01).
2. **Never during an ATK session.** A forge edited while the game launched was read corrupt
   (2026-07-02).
3. **The tools themselves never write to the install.** The only install writes are the lane's own
   put-in and take-out, verbatim from its runbook and pinned. A put-in runs only from the verified
   start state, and once it has run, every path ends in the take-out
   ([§11](#11-the-orchestrator-one-test-end-to-end)).
4. **Kill by image name only for the game.** It never runs `taskkill /IM python.exe`.
5. **Take-out only with no game process alive.** End checks after every take-out.
6. **Run folders stay out of the install and the repo.** Reports write `C:\Users\<user>`.
7. **A memory cap on the harness, never on the game.** `steam://` is the preferred launch: the game
   is Steam's child, not ours.
8. **Layer 2 aborts when the game loses focus.** Layer 3 reads only, from a known build.
9. **The install's start state is a stored profile** (added 2026-12-05). Since that day SylDesk
   runs the **modded** profile, and the maintainer has decided tests no longer run on vanilla. Before
   a put-in, `python tools\grb_profile.py status` must name the profile the lane was staged
   against. A lane's unpack folders must come from that profile's forges: a vanilla-based folder
   repacked over a modded forge wipes the mods. `grb_profile.py` refuses to switch while a put-in's
   bytes are live, because they are stored in no profile.

## 8. Decisions for the maintainer

| Decision | Options | Recommendation |
| --- | --- | --- |
| **The first real run** | a vanilla calibration run (attach, no repack, nothing to take out) · straight to lane 2A S1a | **Calibration first.** It checks capture, records real read and CPU curves, and collects the `menu`, `world` and `loading` references. It writes nothing to the install |
| **The launch path** | attach (the maintainer clicks Play) · `steam://rungameid/2231380` · `GRB.exe` directly | attach for the calibration run; then `steam://`, with Steam's launch option set to DX11 so no picker appears |
| **Kill on a hang** | per run | on, for granted runs |
| **Take-out after a hang** | automatic (pinned hook) · the hub by hand | automatic. After a normal quit, the hub runs it (`--takeout-after hang`, the default) |
| **Window mode** | keep `WindowMode=0`, 1584×861 · borderless · exclusive fullscreen | keep windowed. Capture needs it, and the last launch already ran that way |
| **ReShade during tests** | keep (it has been in the process since 2025) · disable (moving `dxgi.dll` is an install write) | keep it, and note it in reports |
| **Where run folders live** | `%USERPROFILE%\grb_harness\runs\` (the default) · `D:\GRB_Backups\harness-runs\` (`--run-root`) | either. `D:` keeps them next to the staging. **Not `%LOCALAPPDATA%`**, the old default: under Store Python, PowerShell can't see new files there (S1a's first run) |
| **Layers 2–4** | — | **decided 2026-12-03:** each has its own session ([§10](#10-who-builds-what-and-the-interface-contract-v1-pinned-2026-12-03)). Layer 4 is a headless ATK repack on copies |
| **The verdict's thresholds** | placeholders · calibrated | calibrate on a vanilla run first: layer 3's hem number with the kilt worn, unmodded |
| **Ending a normal run** | layer 2 quits the game · the maintainer quits · the harness kills it | layer 2's `WM_CLOSE` quit, which worked live (3 s, no dialog), with the maintainer as the fallback. The harness kills only on a hang |
| **Driving GRB without focus** (open 2026-12-03, **decided 2026-12-04**) | a virtual gamepad (a driver install) · the harness owning the machine for about 30 s per run · self-paced runs: the maintainer moves on cue while layer 3 samples | **Decided 2026-12-04: the harness owns the machine for the whole run.** Asked in layer 2's pane, "May the harness take focus and own the machine for the whole run?", the maintainer answered, verbatim: "Yes, it owns it". The unattended route is built on it ([§11.1](#111-the-unattended-route-m5-2026-12-04)); `s1a.run.json` stays the self-paced option. What follows is the history of the question. **Before that, the maintainer decided.** Injected keys moved the character in 2 runs of 6 even with GRB in front, and Esc never opened a menu. **Pad window, 2026-12-03:** a ViGEm X360 pad acted in 4 of 4 runs with GRB in front and 0 of 1 in the background. That puts scripted motion back on the table, but only with GRB in front and the maintainer hands-off for about a minute. Until the maintainer decides, S1a runs self-paced: the probe's cues, no drive. The pad version is written as an option, `s1a-pad.run.json`, and isn't the default. If scripted motion is chosen, one more choice follows: whether layer 2's `did_not_arrive` (the frames show no motion) forces a rerun, or counts as an idle-standing verdict, as the orchestrator reads it today |
| **A put-in from a fresh headless repack** | allowed, as a pinned hook under `--granted` · put-ins copy only saved forges the maintainer has seen, such as `S1_repacked\` | no recommendation yet. S1a doesn't need it. Layer 4's notes page holds the same question as its decision point 1 |

## 9. Next, in order

1. **The hub re-reads every hook with `hook show`,** and the S1a plan with
   `grb_harness.py plan tools\harness\s1a.run.json`. Neither needs a window.
2. **Merge the four layer branches.** The orchestrator skips layers 2–4 as optional until their tools
   are here.
3. **The calibration run** (needs a hub window and the maintainer; vanilla; attach):

   ```powershell
   python tools\grb_launch_watch.py watch --label calibration
   ```

   The maintainer loads the save, wears the kilt, walks a minute, and quits. Then:
   - label the menu, world and loading screenshots with `ref add`;
   - compare the measured curves with [§1.2](#12-the-signatures-of-past-runs-research-log-2026-10-09-and-2026-10-10),
     and adjust the defaults if they disagree;
   - if layer 3 is ready, take its vanilla hem number for the verdict's thresholds;
  - if layer 2 is ready, save its camera baseline from a `kilt-motion` run at the same scale. `hem`
    refuses frames of a different size.
4. **Lane 2A S1a with the harness** ([§3.7](#37-what-a-lane-2a-run-would-look-like)).

## 10. Who builds what, and the interface contract (v1, pinned 2026-12-03)

From 2026-12-03 each layer has its own session and branch. This page stays the overall design, and
each layer keeps its own notes page:

| Layer | Tool | Notes page | Merged |
| --- | --- | --- | --- |
| 1, launch and watch | `tools/grb_launch_watch.py` | this page, §1–§3 | 2026-12-03 |
| orchestrator | `tools/grb_harness.py` | this page, §11 | 2026-12-03 |
| 2, input, frame capture, hem-motion metric | `tools/grb_drive.py` | [`notes-harness-input.md`](notes-harness-input.md) | 2026-12-03 |
| 3, read-only memory probe for the kilt | `tools/grb_memprobe.py` | [`notes-harness-memory.md`](notes-harness-memory.md) | 2026-12-03 |
| 4, headless ATK repack on copies | `tools/atk_repack.py` | [`notes-harness-repack.md`](notes-harness-repack.md) | 2026-12-03 |

The notes pages and tools of layers 2–4 landed with their own branches, all merged on 2026-12-03. §4–§6 above were this page's
first sketches; where a notes page disagrees, the notes page wins.

### 10.1 Every tool

- **stdout carries exactly one JSON object,** printed last, in UTF-8. Progress, logs and human
  summaries go to **stderr**.
- **Common keys:**

  | Key | Type | Meaning |
  | --- | --- | --- |
  | `tool` | str | the tool's file name without `.py` |
  | `cmd` | str | the subcommand |
  | `contract` | int | `1` |
  | `ok` | bool | true exactly when the exit code is 0 |
  | `error` | str or null | one line saying why it is not ok |
  | `pid` | int or null | the game process the command looked at |
  | `run_dir` | str or null | where its files went |
  | `granted` | str or null | the `--granted` text it ran under |

- **Exit codes:**

  | Code | Meaning |
  | ---: | --- |
  | 0 | did what was asked, and the result is positive |
  | 1 | ran, and the result is negative: a check failed, nothing was found, a hang or crash outcome, an aborted step |
  | 2 | usage error; nothing was done |
  | 3 | no GRB process, or access to it was denied |
  | 4 | internal error; the JSON is still printed, with `error`, and the traceback goes to stderr |
  | 5 | refused by a guard; nothing was done. No `--granted`, a pin mismatch, ATK or GRB running when it must not be, a path inside the install, an unknown build |

- **Shared flags:**
  - **`--pid P`:** look at exactly that process. A tool given `--pid` never picks a `GRB.exe` by
    name.
  - **`--run-dir DIR`:** every file the tool writes goes under `DIR`, which it creates. The
    orchestrator gives each layer `<run>\<layer>\`.
  - **`--granted "<who said yes, when>"`:** required to launch, kill, send input, or write the
    install. Read-only commands don't need it.
  - **`--selftest`:** needs no game and no install. Exit 0 means pass; the JSON adds `checks` and
    `failed`. A selftest that opens windows or takes focus also offers a window-free variant
    (`--no-windows` or `--no-window`). Only that variant runs while a live window is open on the
    desktop.
- **Every wait has a bound,** set by the tool's own flag. The orchestrator stops a tool 60 s past its
  bound and records `stopped_by_orchestrator`.
- **Paths in the JSON are real and absolute,** because machines read them. Anything committed to the
  repo writes `C:\Users\<user>`.
- **Memory and load:** each tool caps its own Python at 1.5 GB with a Job Object. The orchestrator runs
  one heavy job at a time: forge hashes, `forge_inspect --folder`, repacks.

### 10.2 What the orchestrator calls

**Layer 1, `grb_launch_watch.py`.** Built on this branch.

| Command | JSON beyond the common keys | Exit |
| --- | --- | --- |
| `probe` | `install`, `build`: `{ok, found}`, `running`: `{grb: [pids], atk: [pids], steam: [pids]}`, `steam_input`: `{app, off, game, xbox_global, account_from, why}` (since 2026-12-04: off is `true` only for GRB's own `UseSteamControllerConfig "0"`, or none and the global `SteamController_XBoxSupport "0"`; `null` = can't tell; read-only, no account id or path) | 0 |
| `hook show HOOKS putin\|takeout` | `hook`, `sha256` (computed now), `pinned`, `match`, `script` (the text), `runbook`, `prelude_runbook` | 0 match; 5 mismatch or a block not found |
| `hook pin HOOKS putin\|takeout` | the same, without `script`. It **prints** the new hash and never writes it into the file, so a person reviews it between `show` and `pin` | 0; 5 a block not found |
| `check HOOKS start\|launch\|end` | `stage`, `results`: `[{kind, about, ok, detail}]` | 0 all pass; 1 any fails, **or the stage has no checks**, so an unverified install never counts as a start state |
| `hook run HOOKS putin\|takeout --granted G` | `hook`, `sha256`, `exit_code`, `script`, `log` | 0 the block ran clean; 1 it failed; 5 a pin mismatch, GRB or ATK running, or a run folder `cmd.exe` can't see (then also `run_dir_visible: false`) |
| `watch --label L --launch steam\|none --until world --granted G --kill-on-hang --takeout-after never` | `outcome`, `phase` (`world` by the HUD minimap, `world?` by reads; `select?` is character select, rank 5, short of the world), `world_signal` (`minimap`, `settle`, `stream`, `load-timeout`, `boot-timeout`, `attached`, `ref`, or null), `minimap_used`, `hang_rule`, `exit_code`, `killed`, `report`, `shots` | 0 reached `--until` with the game alive; 1 hang, crash, exit or timeout; 3 no process; 5 refused |
| the same with `--stop-file F` (the unattended route, §11.1) | the same; `outcome: stopped` once `F` exists, with the game left as it is | 0 stopped, nothing killed; otherwise as above |
| `watch --pid P --until exit --kill-on-hang --granted G --max-minutes M` | the same, and `alive`. The orchestrator reads `alive`, not `pid`, to know whether the game is up | 0 the game exited cleanly; 1 hang (killed if asked), crash, or still running at `M`; 3 no such pid |

**With `--pid`, the watcher kills by PID,** never by image name. **A late attach doesn't time the
game's start-up:**
- A process that started more than 5 s before the watch is timed from the moment of attaching.
- If it already shows the engine window and has read past `--world-min-mb`, it starts at `world?`.

So attaching to a game already in the world can't fire `boot-timeout`. The orchestrator passes
`--stall 600` to the end-of-run watch, so a pause menu left still while the maintainer is asked to
quit isn't killed as `frozen`; `not-responding` still catches a real hang.

**Layer 2, `grb_drive.py`.** Pinned by its session, 2026-12-03 (commit `da356dd` on its branch,
then `6854500`, `d4c547b`, `b97a288`, `62f49eb`, `7836105`, `4ffe757` and `050fa24`; its live
windows' results are below).

| Command | What it does | Exit |
| --- | --- | --- |
| `run --script kilt-motion --pid P --run-dir D --granted G [--baseline B]` | The in-world step. About 17 s from "world loaded", third person: stand, walk, stop, sprint, settle, a camera swing. A frame every 100 ms, at half size by default (`--scale 2`: about 240 MB and 33 s at worst, where full size would take about 950 MB and 56 s), goes under `D\motion\`. JSON: `script`, `steps`, `aborted`, `abort_kind`, `metric` (`verdict`: `hangs`, `rides_up`, `unclear` or `indeterminate`; null without `--baseline`). The orchestrator's bound: 60 s | 0 the motion ran clean. **The hem verdict doesn't set the exit code.** 1 aborted (`real_input`: someone touched the keys or mouse; `focus_lost`; `no_capture`; since `62f49eb`, `did_not_arrive`: the frames show no motion). 3 the pid has no window. 5 no `--granted`, or the game wasn't in front within `--wait-focus` (10 s); nothing is sent |
| `run --script quit --pid P --run-dir D --granted G [--wait-exit 90]` | The end step. It posts `WM_CLOSE` to the game window, as the title bar's X does, then waits for the process | 0 the game exited; 1 `still_running` or `quit_failed`. **Worked live** (2026-12-03): GRB exited in 3.0 s, with no dialog, so no `--confirm-key`. The run spec keeps `fallback: maintainer` for a run where it fails |
| `run --script kilt-motion --input pad …` (`050fa24`) | The same phases, from a virtual Xbox 360 pad on the ViGEm bus: stand 3 s, walk 2 s (left stick full forward), stop 2 s, sprint 3 s (stick forward + LS held; **inferred**, not seen live), settle 3.5 s, turn 0.8 + 0.8 s (right stick ±20000), settle2 2 s. The same JSON, plus `input`, `pad_index`, `pad_unplugged` and a `pad` step. The guard skips its own pad's XInput slot. GRB must stay in front. Worst case about 33 s. **Tested offline only** | as the keyboard version, plus 4 `pad_unavailable` (no bus, or no plug: nothing sent, no phases). `--input pad` with any other script, or an unknown `--input`: 2 |
| `grb_drive_pad.py probe` | Opens the ViGEm bus and checks its version; plugs nothing. The pad run's pre-flight. `probe` must be the first argument: later ones (the orchestrator's `--run-dir`) are ignored, and nothing is written. JSON: `tool`, `version`, `ok`, `bus`, `buses`, `xinput_slots`. Checked on SylDesk by layer 2 | 0 the bus is there; 3 no bus (`no_bus`); 4 internal. Never 1 |
| `find --pid P` · `capture --pid P …` · `hem --frames DIR …` | Read-only helpers: the window's state, a burst of frames, and the hem metric offline (`--save-baseline` calibrates it on vanilla) | — |

- **Since `d4c547b` on layer 2's branch,** the run JSON and `motion\frames.json` carry `phases`:
  `[{name, start_epoch, end_epoch}]` in wall-clock seconds.
  - There is one entry per phase mark, in order. Each phase ends where the next begins, and the last
    one ends with the sequence.
  - On an abort, the list holds the phases reached so far. It is `[]` if the run stopped before the
    motion began.
  - `frames.json` also has `anchor_epoch`, so a frame's time is `anchor_epoch + t_ms / 1000`.
  - Its selftest: 15 window-free checks.
- **Layer 2's live window, 2026-12-03, as it reported (GRB pid 55120):**
  - **Quit works.** `run --script quit --wait-exit 90` posted `WM_CLOSE`, and GRB exited in 3.0 s,
    with no dialog and no confirm key.
  - **Capture works in the background.** DXGI, BitBlt and PrintWindow all read GRB while it isn't in
    front, and it keeps rendering.
  - **Injected input is unreliable.** With GRB checked to be in front before every event, scan-code W
    moved the character in **2 runs of 6**. Two of the four failures were confirmed twice over: by
    layer 2's frames and by layer 3's buffer. What separates the runs that worked is unknown. Posting
    `WM_KEYDOWN` to a background GRB does nothing.
  - **So `kilt-motion`'s exit 0 means "the keys were sent", not "the character moved".**
  - The maintainer doesn't want GRB kept in front for the harness.
  - A guard fix that surfaced live is `b97a288`.

  **Consequence:** S1a has **no drive** step. The maintainer stands still on cue while layer 3
  samples ([§11](#11-the-orchestrator-one-test-end-to-end)). The quit stays, as the end step.
- **Since `62f49eb` on layer 2's branch, `kilt-motion` checks its own frames before it trusts a run.**
  - It compares the largest change in a walk, sprint or turn frame (against the last stand frame)
    with the largest change within stand. Under `--min-motion` (default 2.0) it exits 1 with
    `abort_kind: did_not_arrive`, and the reason names the ratio. A `moved` step carries `ratio`,
    `still_change` and `moving_change`; `phases` stay as before. `--min-motion 0` switches it off.
  - As layer 2 reported, from today's five live bursts: the ignored ones read 1.32, 1.48 and 1.33;
    the walked ones 2.61 and 4.97. Replaying the 1.32 run gives exit 1 `did_not_arrive` with all 7
    phases. **Inferred:** the 2.0 line comes from five bursts at one spot, and a walk into a wall
    could read as `did_not_arrive`, which costs a rerun.
  - **What the orchestrator does with it today (from its code, unchanged):** exit 1 is an aborted
    drive, and the standing median over the phases it reached decides, with "drive aborted" in
    `verdict_why`. Since nothing moved, that is an idle-standing reading, the same basis S1a uses on
    purpose. Whether `did_not_arrive` should force a rerun instead is part of the open decision on
    driving GRB without focus ([§8](#8-decisions-for-the-maintainer)); nothing is built on it yet.
- **Layer 2's pad window, 2026-12-03, as the hub and layer 2 reported it** (`grb_drive_pad.py`,
  `7836105`: a virtual Xbox 360 pad on the ViGEm bus; the window's results are layer 2's `4ffe757`):
  - **With GRB in front, the pad acted in 4 runs of 4.** In the background it acted in 0 of 1.
    **Inferred:** GRB reads the pad only while it is the active window.
  - Each in-front run plugged the pad, stood, pushed the left stick forward for 2 s, stopped, swung
    the right stick and unplugged. GRB said "Input device connected". In three runs a "Controller
    Connected" box, like Steam's overlay, was drawn into the frames at the bottom right.
  - In dense foliage the `did_not_arrive` check under-read two real walks: 1.99 and 1.92, against
    its 2.0 line. Ferns swaying by the camera raised the stand phase's change from about 10 to
    17–23, so the ratio's denominator grew. Layer 2 may make the check sturdier (a median or a
    centre crop); the contract and exit codes stay.
  - One run lost the foreground for about 2 s mid-run and got it back by itself. The cause wasn't
    logged.
  - **Pinned at `050fa24`:** `grb_drive.py run --script kilt-motion --input pad`, in the table
    above. Its guard skips its own pad's XInput slot, but still trips on the keyboard, the mouse
    and any other pad. Every non-neutral report is checked first (halt, guard, deadline, GRB in
    front). The pad goes neutral, then is unplugged, on every exit. On pad runs the motion check
    drops the bottom fifth of the frame, which takes out both toasts. Its selftest is
    `--no-window` 21/21 plus 1 skip, with a stand-in pad.
  - **Its first live window, Part A and Part B, 2026-12-03, as the hub relayed it:**
    - Run A1 ran all 7 phases, and the pad plugged and unplugged cleanly.
    - Its `did_not_arrive` was a false negative, 1.84 at night: the frames show a walk and a sprint.
    - A layer 2 bug cut the frame burst mid-sprint (`ops_ms` didn't count pad holds). It's fixed on
      layer 2's branch, for a follow-up merge.
    - Layer 3's sample missed the run: the cue reached the maintainer about 29 s late, a
      fresh-launch locate took 30.9 s, and a 30 s fallback started the drive first. The ready wait
      is now 60 s ([§11](#11-the-orchestrator-one-test-end-to-end)).
    - Part B posted fake activation to GRB in the background, and the character didn't move. GRB
      did show its "Input device connected" toast, which a plain background run never does. The
      cursor was never clipped.
    - B3, the same day: posting activation and focus messages to the background GRB
      (`WM_ACTIVATEAPP`, `WM_NCACTIVATE`, `WM_ACTIVATE`, `WM_SETFOCUS`) also got the toast, and no
      movement. **Background control stays open;** in front with the pad is the route that works.
  - **Darkness and flashes touch only the frames.**
    - At night, layer 2's `did_not_arrive` and its camera metric can't judge.
    - A lightning flash gave a false `moved` (ratio 22.62), because the check takes the maximum
      over the moving frames. Layer 2 will offer a sturdier check.
    - The orchestrator's verdict is layer 3's memory reading, which needs no light. A false
      `did_not_arrive` still gets the standing median over the phases reached, with "drive aborted"
      in `verdict_why`.
    - **A false `moved` is the quieter case.** A drive whose character never moved exits 0 as clean,
      so the standing median is plain idle standing, and nothing says so. The verdict's number is
      still right for the kilt; only the "after motion" part is unverified.
    - So brightness and flash guards belong in layer 2's frame checks, not in the orchestrator.
      Until then, `s1a-pad`'s cue asks for daylight.
    - **Inferred, not built:** layer 3's own samples could tell whether the character moved, free
      of light. In its vanilla calibration, `ratio_to_rest` spread 0.757–0.760 (p10–p90) standing
      and 0.721–0.893 walking. Comparing the walk and sprint phases' spread with the stand phase's
      would be a memory-side "did it move" check. That idea needs a live test first.

  **Consequence:** a scripted S1a is possible, with GRB in front and the maintainer hands-off for
  about a minute. It is written as an option,
  [`s1a-pad.run.json`](../tools/harness/s1a-pad.run.json), not as the default: the maintainer
  chooses ([§8](#8-decisions-for-the-maintainer)).
- **The game must be in front when the in-world step starts,** for a run that has a drive. The
  maintainer clicks into it, and the orchestrator asks them to on stderr.
- **Its selftest** is `--selftest --no-window` on a shared desktop. Plain `--selftest` opens a window
  and takes focus, so it runs only in a granted window.
- **The camera metric depends on where its boxes sit.** A box set wrong once gave a confident `hangs`
  on a synthetic ride-up. So **the verdict reads layer 3's number first, and layer 2's metric is the
  cross-check** until a vanilla calibration shows otherwise.

**Layer 3, `grb_memprobe.py`.** On contract v1 as its session pinned it, 2026-12-03:
- **The command:** `kilt --seconds N [--hz 10] --pid P --run-dir D [--ready-file F] [--cloth PATH] [--samples]`.
  `--ready-file F` is agreed: right after the first valid sample, the probe writes `F` atomically as
  `{t, pid, addr, found_by, locate_seconds}`. It never writes `F` when the buffer isn't found or no
  sample is valid, and the report adds `ready_file` and `ready_after_s`. It lands on layer 3's
  branch.
- **The JSON:** `locator`, `rest.hem_drop_m`, `live_buffers`, and `stats`, holding `hem_drop_m`,
  `ratio_to_rest` (mean, median, min, max…) and `reseated`. `--run-dir` also gets
  `memprobe_kilt.json` with every sample: `[t_s, hem_z_m, waist_z_m]`.
- **Exit codes:** 1 when the kilt's cloth isn't found. **5 is never used:** an unknown build falls back
  to a slower way of finding the buffer instead of refusing. `--granted` is recorded, not required.

`hem_drop` is waist height minus hem height, in metres; `ratio_to_rest` divides it by the rest drop.
It goes **below 0** when the hem rises above the waist.

**Since `30e1b4d` on layer 3's branch:**
- `kilt` also gives `samples_t0_epoch`, the wall-clock start of sampling, so a row's time is
  `samples_t0_epoch + t_s`. It also gives `samples_file`, the path of `memprobe_kilt.json`. Both are
  null when the buffer isn't found.
- **The sample file's rows** are `samples`: `[t_s, hem_z_m, waist_z_m]`. A row that fails the probe's
  rigid check is `[t_s, null, null]`, so a median over rows matches `stats`.
- **The formula is `ratio = rest.sign × (waist_z − hem_z) / rest.hem_drop_m`.** The JSON carries it
  as `rest.ratio`, with `rest.axis` and `rest.sign`. The sign is +1 unless `--up -z` is passed.
- Its selftest: 35 checks.
The probe reports numbers only. The verdict's thresholds live in the run spec (§11).

> **Reported by layer 3's session, live on vanilla, 2026-12-03** (GRB.exe DX11, the female kilt, the
> maintainer in game; not re-checked here):
> - `kilt --seconds 10` takes about 32 s in all. Finding the buffer takes 12–22 s of that.
> - The particle buffer is character-local, with Z up. Five live copies agree within about 5 mm.
> - Vanilla `ratio_to_rest`: 0.76 and 0.95 in two idle stretches, 0.59–0.92 walking, about 0.2
>   crouching.
>
> So fixed thresholds are guesses until a vanilla `kilt-motion` run, with no crouch in it, measures
> the normal spread.

> **Layer 3's vanilla calibration, reported 2026-12-03, not re-checked here.** A fresh launch with
> the female kilt, a human driving the operator, not `kilt-motion`. 899 of 900 samples valid, at
> 10 Hz; `rest_drop` 0.5875 m.
>
> | Phase | `ratio_to_rest`, median (p10–p90) | Waist z |
> | --- | --- | --- |
> | idle, as spawned | 0.758 (0.757–0.760) | 0.936 m |
> | walking | 0.836 (0.721–0.893), min 0.512 | — |
> | crouch, held | 0.303 (0.295–0.319) | 0.47 m |
> | standing again after moving | 0.970 (0.964–0.976) | 1.056 m |
>
> - **The hem sits at about 0.49 m in both standing phases; the waist is what moves.** The frame is
>   anchored at the root, not the pelvis, so a crouch lowers the waist.
> - **About one sample in 800 is a single-frame spike,** with the waist jumping 0.47 m. Only medians
>   and p10–p90 are safe to judge by.
> - **Vanilla standing never read below 0.75.**
> - Ready file on that launch: 22.4 s.
>
> So the verdict judges **standing phases only** ([§11](#11-the-orchestrator-one-test-end-to-end)).

**Layer 4, `atk_repack.py`.** Pinned by its session, 2026-12-03 (commit `e3b810c` on its branch;
`ce9291e` added to it after a code review, with the commands unchanged).

| Command | What it does | Exit |
| --- | --- | --- |
| `repack <folder> --run-dir D [--max-seconds 600]` | Repacks one unpack folder into `D\staging\<folder name>.forge` through ATK's own serializer. The folder is only read. JSON: `forge_out`, `sha256`, `size`, `entries`, `in_sync`, `dropped`, `ties`, `atk_log`, `seconds`… | 0 IN SYNC; 1 not IN SYNC or a duplicate ID dropped (the forge is deleted); 4 ATK or environment failure; 5 an output inside an install or ATK's folder, or an existing output without `--force` |
| `compare <staging forge> --expected <forge> [--strict-order]` | Matches entries by ID: name, type, length, data SHA-256, and the index bytes except `TimeStamp`, `UMACHash` and the two position fields. Order is ignored by default, because ATK's tie order varies by run. JSON: `equivalent`, `byte_identical`, `differences`, `difference_counts`, `order`… | 0 equivalent; 1 not |

- **Measured on SylDesk, on copies,** for S1's two forges:
  - repack: 20 s and 1.5 s;
  - compare: 7–13 s and under 1 s;
  - peak commit: 243 MB or less.

  Against `S1_repacked\` both came out equivalent. The Bootstrap forge's three tied `1_-_` entries came
  out in a different order, so `--strict-order` fails there.
- **The expected forge must itself be an ATK repack.** Against a Ubisoft-built forge, every record
  differs in three index fields: ATK writes `IsHidden` 1 and 2/2 where Ubisoft writes 0 and 4/4.
- `pid` is always null, and exit 3 is never used. No command writes the install, so none needs
  `--granted`.
- **Since `ce9291e`:**
  - `compare` also checks the bytes outside every entry. `differences` gains `other_bytes` (FileSet
    records, the folder table, reserved space and padding) and `layout` (the first span of the
    file's skeleton that differs). Both make a forge "not equivalent". The skeleton is
    byte-identical across ATK runs of the S1 forges, so `S1_repacked\` raises no false alarm.
  - **Exit 1 also covers:** a dropped duplicate ID, even under `--no-verify`; a forge under check
    that can't be read.
  - **Exit 2 also covers:** an out-of-range or NaN `--max-seconds` (it used to run unbounded); an
    unreadable `--expected`.
  - **Exit 5 also covers:** a stale `<out>.partial` without `--force`; output paths spelled as UNC,
    `\\?\`, `\\.\` or an alternate stream; a folder the tool may delete that holds a protected root.
  - `--run-dir` is created only by a step that writes into it, so a usage error leaves nothing
    behind.

  The orchestrator stops on any non-zero exit from `repack` or `compare`, so none of this changes
  how a run goes.

In a run spec, the `repack` step lists `{folder, expected}` pairs. The orchestrator runs each repack
and then each compare, one at a time, before the put-in. A failure stops the run there, with nothing
written to the install. S1a's spec leaves `repack` out, because its put-in copies the saved
`S1_repacked\` forges. **Open:** a put-in that copies the staging forges would need the hook to take
the staging path as a variable, and the hooks don't take one yet. The design agreed with layer 4 for
when a test needs it:
- **The orchestrator prepends assignment lines** to the hook's script:
  `$StagingForge = '<forge_out>'` and `$StagingSha256 = '<sha256>'`, copied verbatim from `repack`'s
  JSON.
- **The values are PowerShell single-quoted literals,** with any `'` doubled. An unpinned line can
  then do nothing but set a value.
- **The pinned block is unchanged,** so its pin still holds. The prepended lines land in the script
  that `hook run` records, so the report shows exactly which forge went in. The block can hash-check
  the staging forge before copying it, as lane 2A's README does for `S1_repacked\`.
- **Whether a harness may copy a staging forge into the install at all is the maintainer's call**
  ([§8](#8-decisions-for-the-maintainer)). `atk_repack.py` never does it, and keeps refusing install
  paths.

### 10.3 The hooks file (schema 2)

```json
{
 "name": "…", "about": "…", "machine": "SylDesk",
 "hooks": {
  "putin":   {"runbook": "…", "heading": "…", "block": 0,
              "prelude": {"runbook": "…", "heading": "Variables", "block": 0, "assignments_only": true},
              "cwd": "<repo>", "timeout": 900, "sha256": "…"},
  "takeout": {"…": "the same fields"}
 },
 "checks": {"start": [], "launch": [], "end": []},
 "hold": "…why it is parked (optional)…"
}
```

- **`prelude.runbook`** is new. It defaults to the hook's own runbook. S1's put-in block lives in
  `S1_repacked\README.md`, but its variables live in the lane README one folder up.
- **`checks.start`** is the state a put-in expects: vanilla. `launch` is the state after the put-in;
  `end` is the state after the take-out.
- Check kinds are unchanged: `sha256`, `sync` (`forge_inspect --folder`, exit 0 = IN SYNC) and `cmd`.
- **`hold`** (2026-12-05) parks a hooks file staged on a baseline the install has left.
  - `hook run`, a watch given the file, and an orchestrator run all refuse it (exit 5, nothing
    written, the reason in the error). The orchestrator refuses before its first call.
  - `plan` lists the hold as a problem.
  - `hook show`, `hook pin` and `check` still read it, so a held file can be reviewed and re-pinned
    while it is restaged.
  - See §11.5.

## 11. The orchestrator: one test, end to end

`grb_harness.py run SPEC --granted G` runs one test from a run spec, `tools/harness/<test>.run.json`.
`plan SPEC` prints the steps and checks the pins and files without acting.

```json
{
 "contract": 1, "label": "S1a", "lane": "2A", "machine": "SylDesk",
 "hooks": "lane2a-s1.hooks.json",
 "repack": null,
 "launch": "steam", "until": "world",
 "in_world": {
  "probe": {"tool": "grb_memprobe.py", "args": ["kilt", "--seconds", "40", "--hz", "10"],
            "optional": true, "ready_file": true, "ready_timeout": 60,
            "cue_before": "Stand still in third person … until the harness says you may move",
            "cue_after": "Probe done: you may move. The harness quits the game next."}
 },
 "end": {"tool": "grb_drive.py", "args": ["run", "--script", "quit", "--wait-exit", "90"],
         "optional": true, "fallback": "maintainer"},
 "verdict": {"source": "grb_memprobe.py", "path": "stats.ratio_to_rest.median",
             "rules": ["…thresholds, calibrated on vanilla first…"],
             "cross_check": {"source": "grb_drive.py", "path": "metric.verdict"}}
}
```

**The sequence:**
0. **Pre-flight, no writes.**
   - ATK and GRB are closed.
   - The build string is the known one.
   - Both hooks' pins match.
   - The spec's own `preflight` steps pass, if it has any (`s1a-pad`: the pad's bus is there).
   - `check start` passes.

   Any failure stops the run here, with nothing written.
1. **Repack,** only if the spec asks: layer 4, on copies, into staging.
2. **Put-in:** `hook run putin`, then `check launch`. If either fails, go straight to step 6; the
   game was never launched.
3. **Launch and watch** until `world`, with kill-on-hang on and the watcher's own take-out off. A hang,
   crash or exit goes to step 6.
4. **In the world.** Both tools get the pid from step 3.
   - **The probe's `cue_before` is said first**, loudly on stderr, and its `cue_after` once both
     tools are done. S1a uses them to have the maintainer stand still while the probe samples. Its
     spec has no drive, because injected input proved unreliable live (§10.2).
   - **The probe starts first,** started by the orchestrator itself, and writes its ready file once
     it samples. Finding the buffer takes 12–22 s, and took 30.9 s on a fresh launch (layer 2's
     Part A, 2026-12-03): longer than the whole walk.
   - **Then the drive starts.** The orchestrator first asks the maintainer to click into GRB.
   - **If the ready file doesn't come within 60 s** (`ready_timeout`; the default since Part A),
     the drive starts anyway, and the report says `probe_not_ready`. The wait counts from the
     probe's own start, never from a chat message. In Part A the cue reached the maintainer about
     29 s after it was said, and a 30 s fallback ran the drive before the probe sampled. The
     report records the wait as `in_world.ready_timeout_s`.
   - **Cues travel through the hub, so they arrive late.** Brief the maintainer with a spec's cues
     before the launch; the live cue then only confirms. A drive that needs a click waits for it
     with a `--wait-focus` long enough for the relay (`s1a-pad`: 45 s).
5. **The end:** layer 2's quit script, or the maintainer quits (the orchestrator says so on stderr).
   Then `watch --pid P --until exit`, with hang rules on. If the game is still alive at the bound, the
   run stops with `outcome: test-still-in` and exit 1, and **no take-out runs**. The hub takes over.
6. **Take-out:** `hook run takeout`, only with no `GRB.exe` alive, then `check end`.
7. **The report:** `report.json` and `report.md` in the run folder. They carry every step's JSON
   verbatim, the timings and the verdict.

> **The rule the sequence keeps:** once the put-in has run, every path ends in the take-out and the
> end checks. The one exception is a game that is still alive, and then the report says the test is
> still in.

**Built:** [`tools/grb_harness.py`](../tools/grb_harness.py), with `plan`, `run` and `--selftest` (446
checks on fake tools; the unattended route is §11.1). [`tools/harness/s1a.run.json`](../tools/harness/s1a.run.json) is the first run
spec. The tool's docstring lists every spec key. Choices the sequence above left open:
- **The run folder** is `%USERPROFILE%\grb_harness\runs\<stamp>_<label>\` unless `--run-root` says
  otherwise. Right after the probe, the orchestrator asks `cmd.exe` whether it sees the
  `harness.log` it just wrote there. If not, the run is refused (exit 5, `run_dir_visible: false`)
  before any hook. S1a's first run, with the old `%LOCALAPPDATA%` default on Store Python, failed at
  the put-in instead ([§3.6](#36-guards)).
- **The take-out gate:** the take-out runs only when the last watch's `alive` is not true **and** a
  fresh `probe` lists no `GRB.exe`.
- **A launch watch that times out with the game alive** skips the in-world tools and goes to the end
  step, so the take-out can still run.
- **A hang in the end watch** decides the verdict only when there is no probe reading.
- **A spec's own pre-flight steps** (`preflight: [step, …]`) run after the pins and before `check
  start`. They are read-only: never `--pid`, never `--granted`. A required one that fails stops the
  run (`preflight-failed`) with nothing put in. An optional one that fails is a note, and the run
  goes on, exiting 1 like any run with a failed step.
- **The verdict judges standing phases only.**
  - It reads the probe's samples that fall inside the spec's listed phases, skipping each phase's
    first 0.5 s while the hem still swings, and takes their median `ratio_to_rest`. The list was
    `stand`, `stop`, `settle` and `settle2`.
  - **Since 2026-12-04 the pad specs list only `stand` and `settle2`.** This was layer 2's
    suggestion (its notes §4.4); the reasoning is ours:
    - `stop` and `settle` come straight after a walk and a sprint, where the hem can still swing past
      the 0.5 s skip.
    - `stand` follows `prepare` and the probe's locate. `settle2` comes 5 s or more after the sprint.
    - That is about 40 samples (25 + 15) at 10 Hz.
  - **Layer 3's three vanilla standing readings are stances, not swings** (0.758, 0.862, 0.970). They
    differ in the waist height (0.936–1.056 m), with the hem at about 0.49 m in each. No choice of
    phases removes that spread, and all three sit far above the 0.6 line.
  - It lines the two up by wall-clock time: layer 3's `samples_t0_epoch` and layer 2's
    `phases[].start_epoch`/`end_epoch` (layer 3 `30e1b4d`, layer 2 `d4c547b`).
  - **When the median falls short:**

    | Case | Verdict |
    | --- | --- |
    | the drive ran, even if it aborted, and reached some phases | the standing median over those phases. Fewer than 20 samples is `unclear`, never the whole-run fallback |
    | the drive ran but reached no phases | `unclear`. The whole-run median is reported, not used: a mostly idle run would read as "hangs normally" for the wrong reason |
    | the probe couldn't time its samples | `unclear` |
    | **no drive at all** (the maintainer moved the operator) | the whole-run median decides, and `verdict_why` says so |

    The sampling window covers the motion. `kilt-motion` is about 17.5 s and starts within about
    10.5 s of the ready file (the click prompt, then at most 10 s of focus wait), so it ends within
    about 28 s of the probe's 40.
  - The rules stay `≤ 0.3` → rides-up and `≥ 0.6` → hangs-normally. Vanilla standing never went below
    0.75. A crouch reads 0.30, on the rides-up line, so `kilt-motion` has none. **Provisional** until a
    `kilt-motion` calibration run.
- **Tools that overrun their bound are stopped by PID with `/T`,** never by image name. A game started
  with `--launch exe` would be in the watcher's tree, so orchestrated runs launch through Steam.

### 11.1 The unattended route (M5, 2026-12-04)

**The decision it rests on.** The maintainer answered §8's question, "May the harness take focus and
own the machine for the whole run?", in layer 2's pane, verbatim: "Yes, it owns it". So a run
spec with a `to_world` block runs from GRB closed to the report with nobody at the machine. It
takes focus where layer 2 needs it and gives no cues.

**The route, in order** (`tools/harness/s1a-pad.run.json`; `vanilla-pad.run.json` is the same with
`putin: false`):
0. **Pre-flight:**
   - `probe`: GRB and ATK closed, the build known;
   - the tool pins: every file of layer 2 the route uses, by SHA-256 (below);
   - `hook show` ×2;
   - **Steam Input off for GRB**, read by layer 1's `probe` from the logged-in account's
     `localconfig.vdf`, read-only and never changed;
   - `grb_drive_pad.py probe` (the ViGEm bus);
   - `check start`.

   A tool pin that doesn't match refuses (exit 5) before any call. Steam Input not confirmed off,
   or **Steam not running**, stops the run (`preflight-failed`) with nothing put in. If the launch
   itself starts Steam, Steam and GRB sit in layer 1's process tree. A `to_world` spec must launch
   through Steam (`exe` is refused) and must carry `pins` and `steam_input: "off"`.
1. **Put-in** and `check launch`, as in §11 (none in a vanilla run).
2. **`await-game` starts first, in the background.** Layer 2 leaves out every window already open
   when it starts, so the orchestrator waits for its stderr line "… for GRB's main window", printed
   right before that snapshot. It waits up to 30 s, then 2 s more, and **launches only if
   `await-game` is still running** then.
3. **Layer 1 launches and guards the launch, in the background:** `watch --launch steam --until world
   --kill-on-hang --stop-file <run>\watch.STOP`. Its hang rules still kill a hung launch. If it
   ends with no game to drive (a refusal, no game alive, or a hang or crash, even one whose kill
   failed), `await-game` is stopped early and no path runs.
4. **The path, once `await-game` names GRB's pid:** `run --script
   tools/paths/launch-to-world-pad.json --input pad --pid P --take-focus --wait-focus 60
   --deadline-s 600`, bound 660 s. **Its screen classifier decides the world.** Layer 1's read volume
   can't tell character select (~1.6 GB) from the world without the HUD minimap
   ([§3.2](#32-phases)).

   **Each layer-2 step stops itself before its bound** (`--deadline-s`, layer 2's advice): the path
   at 600 s of 660, `prepare` and `kilt-motion` at 100 s of 120. A stuck load then ends neutral and
   unplugged, with its JSON, instead of being killed by the orchestrator. The path's own default
   deadline would be its step budget, 1,083 s worst case (1,143 s with grace). M3b took about 110 s.
   `load_spec` refuses a `--deadline-s` at or over its step's bound.
5. **Layer 1's watch is ended by its stop file** (outcome `stopped`, exit 0, the game untouched).
   - If it doesn't end within 30 s, it is stopped by its PID alone. Layer 1's watches are never
     stopped with `/T`, on any path, Ctrl+C and errors included.
   - **When `await-game` failed** (no pid), no stop file is written at first. Layer 1 gets up to
     180 s to reach its own verdict (its 120 s launch timeout and 45 s hand-off grace), since
     Ubisoft Connect may still be holding a launch.
   - **If layer 1 saw a hang or crash, that comes first.**
   - If it ended with no game alive, the run goes straight to the take-out gate. A layer-2 outcome
     (`await-failed`, `path-failed`) stays the outcome, with layer 1's verdict as a note.
   - **Our own stop proves nothing** about a game that hasn't shown yet. A watch we stopped with no
     game alive makes the gate wait 60 s before its probe, as a watch with no usable result does.
6. **In the world:**
   - `prepare` runs first: in the world, HUD, light, the pad acting, camera behind, standing.
   - Then the probe (ready file) and `kilt-motion --take-focus`, as in §11, with no cues and no
     click line.
   - If `prepare` stops, the probe and the drive are skipped and the run is unjudged
     (`prepare-failed`, verdict `not-run`).
7. **The end, the take-out gate, the take-out:** as in §11. A vanilla run takes nothing out; once
   the probe shows no GRB, it runs `check end`, and its install reads `untouched (vanilla run; end
   checks passed)`.

**An error or Ctrl+C mid-route** ends the background launch watch by its stop file (or its PID),
then any other running tool by PID, and the gate waits before its probe.

**A human touch.** Layer 2 stops with `real_input` the moment anyone touches the machine, and
unplugs its pad. In `await-game`, the path or `prepare`, the run goes straight to the end step (quit,
then the take-out). In the drive, the probe still runs out its seconds: it is read-only, and the
phases reached are still judged. `report.json` carries the first layer-2 stop as `abort: {step,
kind}`, and the notes name `real_input`.

**The outcomes it adds:**
- `await-failed`: `connect_screen`, `connect_stuck` or `did_not_arrive`;
- `path-failed`: `unknown_screen`, `stop_screen`, `screen_changed`, `did_not_arrive`,
  `click_blocked` or `real_input`;
- `prepare-failed`;
- `watch-refused`, `game-gone`;
- `game-still-running` in a vanilla run, where a put-in run would say `test-still-in`.

Each exits 1, and each takes the end path the rule asks for.

**Tool pins.** `pins: {of, files: {"tools/<file>": "<SHA-256>"}}` pins the exact files a spec's steps
run. Each is hashed with CRLF read as LF, so `core.autocrlf` doesn't matter. `s1a-pad` and
`vanilla-pad` pin layer 2 at **`87629c9`** (`claude/harness-drive-day`). In it, every script's
`run.json` keeps the guard's trip details. It sits on top of `73760a8`, a pointer wiggle that wakes
GRB's mouse mode before the character-select click, and `7ad4203`, its second reader's two fixes.
The pin was first `3abfccf`, then `7ad4203` (the done run), then `73760a8` (the two S1a-pad runs):
- `grb_drive.py` and `grb_drive_pad.py`;
- `paths/launch-to-world-pad.json`, `paths/grb-launch-screens.json` and `paths/connect-screens.json`.

Since 2026-12-06 every pinned spec pins layer 2 at `f703a17`, on main since `7c36f86` (§11.6).
Later that day `grb_drive.py` moved to `afffbf9`, which is not on main yet (§11.7).

> **Verified (2026-12-04, offline):**
> - **The orchestrator's selftest: 446 checks on fake tools, all passing** (410 before the second
>   reader's review; its seven new scenarios are in the research log). Ten of the first scenarios
>   cover this route:
>   - the happy run: `await-game` before the launch, the stop file, the path given `await-game`'s
>     pid, `prepare` before the probe, no click line;
>   - Steam Input on: stopped before the put-in;
>   - a pin mismatch: refused before any call;
>   - `await-game` failing: quit by layer 1's pid, then the take-out;
>   - `real_input` on the path, and `prepare` failing;
>   - a hung launch killed by layer 1: `await-game` stopped early, no quit, the take-out;
>   - a watch that ignores its stop file: stopped by PID, and the path still decides;
>   - a vanilla run;
>   - `plan`.
> - **`plan` on both specs from this branch** lists every step in order, both hook pins match, and
>   Steam Input reads off. Four of the five tool pins don't match, because layer 2's branch isn't
>   merged yet. On a copy of the tools with `7ad4203`'s files in place (the state after the merge),
>   both plans are ready, with every pin matching. Layer 1's minimap import works against it too.
> - **Layer 1's `steam_input_state`** reads SylDesk's real `localconfig.vdf` as off: GRB's own
>   `UseSteamControllerConfig "0"` beside the global `SteamController_XBoxSupport "1"`. Its JSON
>   names no account id or path.
> - **`--stop-file`** ends a watch `stopped`, exit 0, with the process untouched. That was checked on
>   a windowless child process.
>
> **Live once (2026-12-04, 09:21, `vanilla-pad`, the done run, from main `4834176`; the hub's
> report and the run's `report.json`):**
> - The outcome was completed, with 12 of 12 steps at exit 0.
> - The verdict was `hangs-normally`: standing median 0.9469, n 49. That is the first scripted
>   vanilla baseline.
> - The install was untouched, and the end checks passed.
> - Layer 1's phases: `boot` at +32.5 s, then `menu?` at +98.3 s, which was really character select
>   (1,606.3 MB settled straight from `boot`). Then `loading` at +100.8 s, and `world` by the
>   minimap at +122.7 s (3,156.6 MB).
>   - Main's layer 1 lacks the follow-up's boot → `select?` rule. With it, the same reads give
>     `select?` at 1,606.3 MB: the rule comes first, 1,200 ≤ 1,606.3 < 2,560, and the reads had
>     settled.
> - The probe wrote no ready file within 60 s (`probe_not_ready`), and the drive started at
>   +60.1 s; layer 3 is looking into it.
> - The cross-check had no `metric.verdict`, on purpose: `kilt-motion` ran without `--baseline`.
>   The report now says "no cross-check (…)" instead of "has no".
>
> **Inferred:** only `UseSteamControllerConfig "0"` is read as off. Which other values mean what is
> not documented by Steam, so the check fails closed on them.

### 11.2 The background route (2026-12-04)

**Why.** The unattended route (§11.1) owns the machine for about six minutes. The background route
runs while the maintainer works:
- GRB stays behind their windows;
- focus is borrowed only in two short **blips** (pad A at the title, about 1 s; the click on the
  character card, about 2 s), each at a 2 s gap in their input;
- their keystrokes during a blip are swallowed (decision D1: "Yes, swallow them").

Between blips they may use the PC freely. Layer 2 built it (its notes §3.4; `d865acf`, reviewed by
its second reader, with the never-stick checks 56/56 live). The specs are `s1a-bg.run.json` and
`vanilla-bg.run.json` (`putin: false`, this route's own calibration).

**The route, against §11.1:**

| Step | Background route | Unattended route |
| --- | --- | --- |
| pre-flight | the same (Steam running, Steam Input off, ViGEm, pins) | |
| put-in | the same (none in `vanilla-bg`) | |
| `await-game` | `--background`: each launch window's first grab of the front is given back | as is |
| layer 1's launch watch | the same, ended by its stop file | |
| the path | `launch-to-world-bg.json --input pad --background --deadline-s 1200`, bound 1,260 s | `launch-to-world-pad.json --take-focus` |
| `prepare` | `--observe-only`: the world, HUD and light read from frames; nothing sent | sets the stance by a sprint |
| the measurement | layer 3's probe alone, 60 s, GRB in the background | the probe, and `kilt-motion` |
| the verdict | the probe's **whole-run** median: every sample is the spawn stance, standing still | the standing median over `stand` and `settle2` |
| quit, take-out | the same (`WM_CLOSE` worked in the background: 7.0 s, window W) | |

- **No drive, no cues, no camera cross-check:** the camera isn't behind her.
- **The path's time:** by `grb_drive`'s own formula its budget is 1,818 s worst case (1,071 s of
  steps, 747 s of room for gaps in the maintainer's input), at `d865acf`. At `f703a17` it is 3,020 s,
  with the ready waits from behind counted (§11.6). So `--deadline-s 1200` sits under a
  1,260 s bound: twenty minutes to reach the world, then it stops itself with its JSON.
- **A touch mid-blip:** it is swallowed, the blip aborts, and it is retried at the next gap, up to 5
  times; after that the path stops `did_not_arrive`.
- **The report** counts the path's aborted blips and not-ready looks, from its per-step tallies.

**What it needed from the orchestrator:** nothing new in the flow.
- A `to_world` spec with `prepare` and a probe alone was already supported, and so was a verdict
  with no segments. Every exit path is §11.1's.
- New: the specs, the report's blip line, `plan`'s notes for a background path and a probe that runs
  alone, and selftest coverage. That's a `bg-route` scenario on fakes, plus checks on the shipped
  pair: `--background` on `await-game` and the path, no `--take-focus` anywhere, `prepare
  --observe-only`, no drive, no cues, every step required, the path stopping itself under its bound,
  and the background path pinned.

> **Verified (2026-12-04, offline):** the orchestrator's selftest has 458 checks, all passing. On a
> scratch copy of the tools with layer 2's `d865acf` files and main's own `grb_memprobe.py`, `plan`
> has no problems for `s1a-bg`, `vanilla-bg`, `s1a-pad`, `vanilla-pad` and `s1a`, with every tool
> pin matching.
>
> **Not yet run live:** the blips (layer 2's W3, W4 and W6), and so the route. Window W (11:03–11:24)
> showed what it rests on: covered capture, focus round-trips, the cloth simulating in the
> background (layer 3: 0.944 behind, 0.921 in front), and a background quit.

### 11.3 Lane 2B and lane 4 on the pad route (2026-12-04)

**What they are.** The other staged keyboard tests, written to ride the unattended route (§11.1):
- `lane2b-hill-pad`, `lane2b-r1-pad` and `lane2b-r2-pad`: the poncho rig's tests, in order (next-session
  lane 2, STEP 2, "The poncho rig's first in-game tests");
- `lane4-pad`: MK1 riflemen get `Miter_Omniscience` (lane 4, step 2).

Each uses S1a-pad's route and S1a-pad's layer-2 pins (`d865acf`): `await-game`, the pad path, quit by
`WM_CLOSE`, the take-out. None has a verdict block.

| Spec | In the world | Automated verdict | Left to a person |
| --- | --- | --- | --- |
| `lane2b-*-pad` | `prepare` (a known start), then `kilt-motion` for its frames; no probe | the world without a hang or crash, then "loaded, needs eyes" with `kilt-motion`'s frames of the operator in third person, still (`stand`, `stop`, `settle`, `settle2`) and moving (`walk`, `sprint`, the camera turn) | whether the straps, the rig's bones or the six panels swing right |
| `lane4-pad` | nothing: quit once the world is reached | the world without a hang or crash, then "loaded, needs eyes" | what the riflemen do (step 7, at a Sentinel site) |

- **Why no reading for 2B:** no layer reads bone motion. `kilt-motion`'s camera metric measures a
  kilt's hem region, so it is not used.
- **A drive that stops** (`did_not_arrive`, `real_input`) is a failed step, and the run exits 1. The
  verdict stays "loaded, needs eyes", with the frames it took.
- **The loadout is a precondition** the harness can't check or change. For Hill the operator wears
  the Hill backpack with its straps; for R1 and R2, `TP_Top_SamFisherIcon`. Each spec's `note` says
  so.
- **R2 shows only LOD0's placeholder.** That `kilt-motion`'s third-person distance shows LOD0 is
  *inferred*.
- **Lane 4 quits at once,** so a crash that comes only when riflemen spawn near the operator would be
  missed. A crash at the load would not: the DB is read before the world *(inferred)*.

**Shared forge: lane 4 and lane 2A's S1 refuse each other.** Both put in to `DataPC_patch_01`.
- Lane 4's hooks file had no start checks, so `check start` would have stopped every run. It now has
  runbook step 1 (the vanilla `754F960E…` forge, IN SYNC 2,409, the vanilla DB `.data`) and the two
  files its take-out copies back.
- `lane2a-s1` already starts only from `754F960E…`, and S1's put-in changes it, as does lane 4's.
  So each test's start check fails while the other is in.
- Lane 2B's Resources patch is touched by neither.

The selftest checks all of this on the shipped files.

**The put-in: copied in from layer 4's headless repacks.** §3.5's rule is that the put-in is a hook
only when it is file copies, and the runbooks put in through ATK's GUI. The hub decided on lane 2A's
S1 pattern on 2026-12-04:
- Each step is repacked once, without a launch, into `<step>_repacked\`.
- A README "copy in" block puts it in, the hooks pin that block, and its hashes become the launch
  checks.
- Layer 4 built the folders headlessly (`4bc5104`, `stage_repack.py`; its hand-over is
  `harness-repack-2026-12-04.md` in the shared notes).

| Step | Folder | Put-in block copies | Pinned | Launch checks |
| --- | --- | --- | --- | --- |
| Hill | `2026-11-29_poncho-rig\H_hill_repacked\` | the forge to `$G`; `H_hill\`'s file to `$XR` | `B45EDB4A…B167` | the forge `2FA5794A…33A0`, the file's hash in `$XR`, IN SYNC 1,438 |
| R1 | `2026-11-29_poncho-rig\R1_rig_repacked\` | the forge to `$G`; `R1_rig\`'s file to `$XR` | `6D0FD7E4…CD2C` | the forge `882DBE84…1C30`, the file's hash in `$XR`, IN SYNC 1,438 |
| lane 4 | `2026-11-30_lane4-omniscience\omniscience_repacked\` | the forge to `$G`; the DB container to `$X` | `054DEE09…25BA` | the forge `FB88AABC…9658`, the container `07797A2E…E8F3`, IN SYNC, `db_patch --compare` "changed 0" |

- **The prelude stays in the repo.** Each block is in a README on `D:`, but its variables come from
  `next-session.md` (schema 2's `prelude.runbook`). For 2B that is block 3 of STEP 2; for lane 4,
  step 2's block.
- **Lane 4's pins are one build's.** ATK's `SignatureBlock` stamps the write time into a container
  repack, so a rebuild hashes differently. Hill and R1 are forge-only and reproducible.
- **Lane 4's copy-in replaces runbook steps 3–6.** The GUI route would stop at step 3: ATK's container
  unpack loses 317 record names, which layer 4's `--keep-names` keeps.
- **Lane 4's take-out on this route.** Its last line removes the edit from `$DB`, which this route
  never creates. It prints "cannot find path", and the hook still exits 0. (Tested here:
  `powershell -File` exits 0 on that error.)

**What still stops a run, before anything goes in:**
- **Lane 2B: the install's Resources unpack folder is not a fresh extract yet.**
  - Runbook step 0 makes it one. That is an install write, so it is the hub's job, with the
    maintainer.
  - Since 2026-12-05, mods-restore's archive step removes the pre-update folder from `H:`. So step 0 is
    a fresh re-extract of the live forge into `Extracted\DataPC_Resources_patch_01.forge\`, not a move.
  - Each 2B hooks file's first start check is step 0: `$XR` IN SYNC with the live forge. It refuses
    while the folder is the pre-update one (old mod content), missing (`forge_inspect` exits 1), or out
    of step.
  - A first version (2026-12-04) waited for a moved-aside `…stale-pre-2026-10-08` folder. It would
    never have passed once the archive step took over, so it was dropped.
  - It sits in `check start`, the last pre-flight step, so the run stops there as `preflight-failed`,
    with nothing put in.
- **The install's profile (planned, not built).** The maintainer's MODDED profile can be live; the
  session mods-restore switches it with `grb_profile.py`. While it is, every harness run and put-in is
  held.
  - The pre-flight could call `grb_profile.py status` and refuse with "modded profile live", rather
    than fail on a start hash.
  - This waits until mods-restore's branch is merged, and is coordinated through the hub.
- **Lane 4: `backup\DataPC_patch_01.forge` doesn't exist yet.** The take-out copies it back, so the
  start check that hashes it refuses until it is there at `754F960E…`.
- **R2** has no put-in until its mesh `.data` comes out of ATK's GUI import. Layer 4 has its
  PrefetchInfo staged and pinned.

**The background route** (§11.2) can replace the pad route once it is merged and live.
- Lane 4 switches with no loss.
- Lane 2B would keep only the load verdict. The background route takes no focus, so there is no
  `kilt-motion` and no frames, until layer 2 has a background motion script.

> **Verified (2026-12-04, offline):**
> - Lane 4's take-out pin (`4985E209…8C7F`) still matches `next-session.md`. Lane 2B's take-out is
>   pinned at `04BDFEAB…1624`, after reading the extracted script line by line against the runbook.
> - Every file in the three `<step>_repacked\` folders hashes as its `SHA256SUMS.txt` says.
> - The three put-ins were pinned after reading each extracted script against its README.
> - The orchestrator's selftest has 499 checks, all passing, including fake runs of both shapes and
>   a drive that stops.
> - On a scratch copy with layer 2's `d865acf` files, `plan` has no problems for Hill, R1 and lane 4.
>   R2's only problem is its missing put-in.
>
> **Not run:** any of them. A run from main also waits for layer 2's `d865acf` (§11.4).

### 11.4 T1 on the pad route (2026-12-04)

**What it is.** `t1-pad.run.json` with `lane2a-t1.hooks.json`: S1a-pad, with T1 put in and layer 3's
one-call T1 probe.
- T1 is S1's +10 gravity, with the female kilt's LOD0 kind 0 freed to a height gradient and kind 2
  set to 1.0.
- Its outcomes, O1–O5, are pre-registered in
  [`notes-harness-memory.md`](notes-harness-memory.md) ("What T1 should show under each
  hypothesis").

**The put-in is the first from a headless repack.**
- Layer 4's `atk_repack.py` (`5a2f721`) wrote `T1_repacked\` into staging, never into the install.
  Its route was proven first: S1, rebuilt the same way, came out byte-identical to the GUI's
  `S1_repacked`.
- The README block copies both forges into the install, and the two cloth files and the 145 table
  into each unpack folder. The cloth files are `T1_maxdist\`'s; the 145 tables are the same ones S1
  uses.
- The take-out is S1's. It removes the same two cloth files and puts both vanilla tables back.

**What differs from S1a-pad:** only the hooks, the probe and the verdict note.
- **The probe:** `--mem-mb 1024 kilt --seconds 60 --hz 10 --cloth T1F --slots --asset-cloth T1F
  --asset-cloth S1F`, with `ready_timeout` 75 and a bound of 240 s (layer 3's row for window C).
  The `slots` and `asset` blocks land in the probe's JSON in the run folder.
- **The route, the drive, the rules** (≤ 0.3 rides-up, ≥ 0.6 hangs-normally) and the segments are
  S1a-pad's.

**The verdict line does not read the `asset` block.**
- A T1 reading counts only once `asset` shows a framed copy identical to T1, for female LOD0 and
  LOD1. Without that the run is O5, `not-loaded`, whatever the verdict line says.
- O2 and O3 both read `hangs-normally`. They differ only in `slots` (bands 3–4 above 50 mm, or at
  most ~32 mm).
- The spec's verdict note says both. A gate the orchestrator can apply would need a summary field
  from layer 3, such as "a framed, identical copy of reference *k*". It is proposed, not built.

**It runs when layer 2 is at `d865acf`.** Like S1a-pad on this branch, it pins layer 2 at `d865acf`.
(Superseded: layer 2 is on main at `f703a17`, and every spec pins that since 2026-12-06, §11.6.)
(T1′, layer 3's test that discriminates, is §11.7: `t1prime-pad` and `t1prime-bg`. T1 as staged
can't free the hem, inferred.)
Main still has `87629c9`, so a run from main refuses on two pins until layer 2's branch is merged.
A `t1-bg` spec follows the background route once that route is merged. It would keep the probe's
reads and lose `kilt-motion`.

> **Verified (2026-12-04, offline):**
> - All nine files in `T1_repacked\` hash as its `SHA256SUMS.txt` says. The two 145 tables are
>   byte-identical to `prefetch\`'s.
> - Both pins match: the put-in `2757C387…F94A`, after reading the extracted script against the
>   README, and the take-out `940B654B…5522`.
> - The selftest has 493 checks, all passing. They include `t1-pad` against S1a-pad, `lane2a-t1`
>   against `lane2a-s1`, and lane 4's mutual refusal with T1.
> - `plan` on a scratch copy with `d865acf`'s layer 2 and main's `grb_memprobe.py` (which takes
>   every flag the probe uses) reports no problems.
>
> **Not run.**

### 11.5 The modded baseline (2026-12-05)

**What changed.** The maintainer keeps the MODDED install for good: "not testing on vanilla anymore".
That's post-update vanilla plus 184 Mod Manager mods, swapped in by `grb_profile.py` (session
mods-restore; the tool is not yet merged).

| Forge | Live (modded) | What the vanilla-staged hooks expect |
| --- | --- | --- |
| `DataPC_patch_01` | `D4AB3374…`, 1,402,404,864 B | `754F960E…` (lane 2A S1/T1, lane 4) |
| `DataPC_Resources_patch_01` | `33D5376A…`, 38,259,720,192 B | `8C295AFD…` (lane 2B) |
| `DataPC_extra_patch_01` | `D3AF1C0E…` | — |
| `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01` | `FDC8EF01…` (vanilla, the same in both profiles) | `FDC8EF01…` (lane 2A) |

`D:\GRB_Profiles\{vanilla,modded}\` hold both sets, each with SHA256SUMS.

**Every vanilla-staged hooks file is held.** They are `lane2a-s1`, `lane2a`, `lane2a-t1`, the three
`lane2b-*` files and `lane4`.
- Their start checks would refuse anyway, since the hashes differ. A hold also stops a direct
  `hook run putin`, which checks no start state. On this install, a 2B or lane 4 put-in would copy a
  vanilla-based forge over a modded one.
- Every shipped run spec inherits its file's hold: `plan` reports it, and a run refuses before its
  first call.
- Nothing was deleted. Lanes 2B and 4 and S1/E1 wait for the maintainer's word. T1 is restaged first,
  on layer 4's `T1_modded_repacked`.

**T1's take-out on the modded baseline: copy directly, not through a test profile.** The take-out
copies `D:\GRB_Profiles\modded\`'s patch_01 back. The source is hash-checked at `D4AB3374…` in check
start, and the same block restores the unpack-folder files. Why direct:
- **Cost.** A profile must hold every managed forge, and `grb_profile.py` wants the same four names
  in each. Saving T1 as a profile means another copy of the 38.26 GB Resources forge per test state.
  The direct route copies only what T1 touched: patch_01, 1.4 GB.
- **One undo path.** The take-out stays a pinned runbook block, run by layer 1 behind its guards and
  followed by the end checks, like every other lane's. The harness's undo doesn't come to depend on
  a second, unmerged tool.
- **The switch stays a guard.** While T1 is in, the live patch_01 is in no profile, so
  `grb_profile.py switch` refuses by design. The direct take-out is what makes `status` read
  "modded" again. The end check pins the profile's own hashes.
- **What the switch does better** is an atomic replace: a partial file, then a rename.
  - The take-out block can do the same: copy to a partial beside the forge, check its hash, then
    `Move-Item -Force`.
  - Even a torn copy is recoverable. The source stays on `D:`, the end check catches it, and a re-run
    repeats the copy.

**T1, restaged on the modded baseline (2026-12-05).** Layer 4 rebuilt T1 on the modded patch_01
(`8e83ccf`, `T1_modded_repacked\`):
- patch_01 is `7CC7C3BE…E23C` (1,403,060,224 B);
- the Bootstrap patch is `93466483…C877`, the same bytes as the vanilla-based T1's;
- its record shows patch_01 IN SYNC at 2,486 entries (the modded build's 2,484 plus T1's two cloth
  files), with only `0x91`, `0x193A6210EB9` and `0x193A621768E` differing from the modded baseline.

- **The install's unpack folder, read on 2026-12-05.** `Extracted\DataPC_patch_01.forge\` is the
  vanilla unpack: IN SYNC with the vanilla profile's `754F960E…`, 2,409 of 2,409 byte-identical,
  nothing left over. Its 145 table and DB container are vanilla's, and no S1/T1 or lane 4 leftovers
  are present.
  - It cannot back an IN SYNC check against the modded forge.
  - An ATK repack from it over the modded forge would wipe the mods.
- **Option (a), forges only, as the hub preferred.** The put-in and the take-out copy whole forges and
  touch no unpack folder. Each copy goes to `<forge>.harness-partial`, is hashed, and only then
  renamed over the live forge. A wrong hash stops the block with the live forge untouched; this was
  tested on scratch files under `powershell -File`: exit 1, the target unchanged.
- **Exact hashes instead of IN SYNC checks.** With no hook writing a folder, an IN SYNC check against
  a static staging copy of the modded build folder would only re-prove the hash. It would cost a
  1.4 GB read per check, plus two 1.4 GB staging copies (the build, and the build plus T1). Layer 4
  proved IN SYNC once, at build time, and the hash pins those bytes.
- **The checks:**
  - start: the modded patch_01 and Bootstrap in the install, and the same two at the take-out's
    source in `D:\GRB_Profiles\modded\`;
  - launch: T1's two hashes;
  - end: the modded pair again.
- **`t1-pad`** is unchanged apart from its put-in and notes. T1_modded's cloth files are
  `T1_maxdist\`'s, so the probe's `T1F`/`S1F` references hold.
- **`t1-bg`** is new: `s1a-bg`'s route and verdict with T1's hooks and T1's probe, alone. With no
  drive nothing swings the hem, so it can tell O1 from the rest, not O2 from O3. It runs once layer
  2's background route is merged and live.
- **Not checked live:** the install's patch_01 hash. The hub reported `D4AB3374…`, and check start
  will hash it at run time. Layer 2's screens and detectors were calibrated on vanilla, and the hub
  re-checks them on a modded window first.

**Planned, not built: a profile check in pre-flight.** It would call `grb_profile.py status` and
refuse with "modded profile live" (or the wrong profile for the spec) before any start hash. It waits
for mods-restore's branch, coordinated through the hub.

> **Verified (2026-12-05, offline):**
> - Layer 1's `--no-windows` selftest passes, with six new hold checks: show and check read, both
>   `hook run`s and a watch refuse, and nothing is written.
> - The orchestrator's selftest has 503 checks, all passing, including `hooks-held` for both a run
>   and `plan`.
> - Under heavy load (GRB running, 253 s) `pad-launch-hang` failed once and then passed twice. It is
>   timing-sensitive, and is noted as a follow-up.
> - `plan` reports the hold for all ten shipped specs. The only other problem is R2's missing put-in.

### 11.6 Layer 2 re-pinned at `f703a17` (2026-12-06)

(Superseded for `grb_drive.py` the same day by `afffbf9`, §11.7. The rest of this section holds.)

**What changed.** Main `7c36f86` merged layer 2's background route through `f703a17`, plus its modded
first look (`36b83e9`, notes only). Every spec still pinned `d865acf`, and SylG5's
`vanilla-pad.sylg5` pinned `87629c9`. So `plan` refused on main: `grb_drive.py` and both paths no
longer matched. All eleven pinned specs now pin `f703a17`:

| File | At `f703a17` (the same on main `7c36f86`) |
| --- | --- |
| `tools/grb_drive.py` | `305EF7DB…8039` |
| `tools/paths/launch-to-world-pad.json` | `913768DB…DFB7` |
| `tools/paths/launch-to-world-bg.json` | `518E997B…670C` |
| `grb_drive_pad.py`, `grb-launch-screens.json`, `connect-screens.json` | unchanged |

**What's new in layer 2 since `d865acf`.** Each pin's `of` lists it:
- **The spinner gate** (`45ee8a4`). The character click waits, with looks only, until character
  select is loaded: no spinner ring, and the operator model up. Before, it waited for the card's
  popup.
- **The zero-move guard exception** (`87a5b64`, reviewed in `08fae9b`). An unmarked mouse move that
  moves nothing, at our own point and at the real cursor, within 5 s of our own move, is logged in
  `ignored_warps` instead of tripping as a hand. At most 20 in a run; off between blips.
- **The keeper fixes** (`2d0b0d5`, reviewed in `7da85da`). The focus keepers send back every launch
  window that takes the front by itself, follow the maintainer's window from the start, and back off.
- **The two-click character step** (`6a61aa2`). A click loads only with the card's popup open, and
  otherwise opens it, so there are two clicks. A gate that finds connecting or loading presses nothing
  and counts it as arrival.
- **The fast in-blip gate** (`f703a17`). Inside a blip, classify runs at half scale, and frames are
  written after the blip.

**What the specs' notes now say.**
- **The pad path's own budget** is 1,311 s worst case: 1,071 s of steps, the 60 s grace, and 180 s of
  ready waits at character select. `--deadline-s 600` is unchanged.
- **The background path's** is 3,020 s: 1,053 s of steps, the 60 s grace, 900 s of ready waits from
  behind, and 1,007 s of room for gaps.
  - `--deadline-s 1200` is unchanged, under its 1,260 s bound.
  - How long character select takes to load behind is open: not within ~80 s of blips at
    `d865acf`, but within ~16 min in probe B. So a stop with `did_not_arrive` inside the twenty
    minutes is possible. The deadline stays until a live background run says more.
- **The background `await-game` note** describes the fixed keepers.
- **Not yet seen live,** marked in every pin:
  - this pad path end to end at `f703a17`, so the two-click step;
  - the blips W3, W4 and W6, the ready waits from behind, and the two clicks in one blip;
  - the modded install's title and character select, and `charsel_busy` on the modded operator.
    Layer 2's re-armed watch is collecting them.

  Since `d865acf`, only a scratch probe on `08fae9b` has run live, with GRB held in front: the
  spinner gate on a loaded screen (13:51), and two clicks in one hold (13:58).

**T1's specs.**
- **Layer 3's amended outcome table** (`meta/notes-harness-memory.md`, 2026-12-06) is in both verdict
  notes: O1, O2, O4B, O3, O3C, O4, the jitter row and O5. Each gives its band pattern and what the
  verdict line reads.
  - The verdict line reads only the hem ratio.
  - The slots bands tell O3 from O3C and O4B.
  - The asset block still decides O5.
- **The open polarity call** opens both specs' notes. The maintainer hasn't decided whether to settle
  kind 0's polarity first or run T1 as staged. The two ways to settle it are an ATK 1.3.7 decompile
  (which needs their download yes) or R3.
  - It is a flag, not enforced: T1 and its hooks are unchanged, and `plan` is clean for both specs.
- **On `t1-bg`,** nothing swings the hem, so a freed band may show less standing still (inferred).
  O1 against the rest is what that route tells surely.

**The rest of the specs.**
- The lane 2B and lane 4 notes now name `f703a17` for the background route.
- Their hooks stay held, and so do lane 2A's S1 and the vanilla calibrations. `vanilla-pad` and
  `vanilla-bg` start from vanilla.
- SylG5's `vanilla-pad.sylg5` takes `vanilla-pad`'s pins, as its own about asks ("a change to any of
  them belongs in both files").

**Open: no modded calibration spec.** On this install the vanilla calibrations stay held. A modded
twin would be `vanilla-pad`'s route with nothing put in, and start and end on `D4AB3374…`. It would
give a baseline reading on the modded install before T1. T1's band comparisons use vanilla W5. The
kilt's cloth is the base forge's in both profiles, since the modded patch_01 carries no kilt cloth.
Not built; the hub's call.

> **Verified (2026-12-06, offline):**
> - **`plan` on every run spec,** from this branch at main `7c36f86`:
>   - all eleven pinned specs match their pins, 5 of 5;
>   - `t1-pad`, `t1-bg` and `vanilla-pad.sylg5` report no problems;
>   - the rest report only their held hooks file, and R2 also its missing put-in.
> - **The pins' hashes** are taken from `git show f703a17:<file>`, CRLF read as LF. They equal the
>   working tree at `7c36f86` and the prefixes the hub reported.
> - **The orchestrator's selftest:** 508 checks, all passing. Two are new:
>   - every shipped spec on a route pins the same layer-2 files, and each route pins its own path;
>   - both T1 verdict notes carry the amended table.
>
>   A mutation of each fails exactly its own check: SylG5's old `grb_drive.py` pin put back, and O4B
>   dropped from `t1-bg`.
>
> **Not run:** anything live. The maintainer was playing GRB, with layer 2's read-only watch riding
> along.

### 11.7 T1′ wired, and `grb_drive.py` re-pinned at `afffbf9` (2026-12-06)

**The re-pin.**
- **What changed:** layer 2's `afffbf9` is on `claude/harness-drive-day`, one commit past main's
  `f703a17`. It fixes the spinner gate's model cue:
  - "lit" is now luma > 12, with a floor of 0.10;
  - it was luma > 40 with a floor of 0.30;
  - the modded operator's black mask and dark top read 0.25–0.31 under the old cue, so a loaded
    character select read busy.
- **What it moves among the pinned files:** only `grb_drive.py`, from `305EF7DB…8039` to
  `467AE0B6…3515`. Both paths are unchanged (pad `913768DB…`, background `518E997B…`), checked
  against `git show afffbf9`. `grb_drive`'s budget formula is unchanged, so the path notes' budgets
  stand (1,311 s pad, 3,020 s background).
- **Where it applies:** all eleven pinned specs and the two new ones pin `afffbf9`. Main doesn't have
  it yet. On any branch without it, `plan` lists `grb_drive.py`, and a run refuses until layer 2's
  branch is merged.
- **What each pin's `of` now says:**
  - **Seen, read-only:** layer 2's watcher rode the maintainer's own launch of the modded install
    (2026-12-06) and sent nothing.
    - The modded title, connecting, loading, character select and world classify as on vanilla, at
      both scales.
    - ReShade 6.6.2 is on that install.
    - The fixed cue reads that launch's busy and loaded frames right, offline.
  - **Not yet seen live:**
    - this pad path end to end, with its two-click step and the spinner gate passing the modded
      operator in a drive;
    - the blips W3, W4 and W6.

**T1′, the test that discriminates.**
- **The spec is layer 3's** (`22355ef`, `claude/memprobe-atk137-473e1e`). ATK 1.3.7's builder, decompiled
  with the maintainer's yes, puts MaxDistance in §4365 buffer 4. The female kilt's cap is about 2 cm,
  the tightest of 108 bodies.
- **T1′ is S1's +10**, plus the female kilt's LOD0 and LOD1:
  - MaxDistance: 0 for the top 20% of rest height, then linear to 0.5 m at 80% depth;
  - kind 0, the gravity factor: 1.0 wherever MaxDistance is above 0.
- **The build is layer 4's** (`71b8fa8`, `claude/harness-repack-74d200`, stage
  `lane2a-t1prime-modded.stage.json`), in `D:\GRB_Backups\2026-11-30_lane2a\T1prime_modded_repacked\`:

  | Forge | Size | SHA-256 |
  | --- | ---: | --- |
  | `DataPC_patch_01` | 1,403,060,224 | `8864A18F…D59D` |
  | `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01` | 44,105,728 | `B2D140B1…EC8E` |

  Its `DataPC_patch_01` is built on `T1_modded_repacked`'s forge. Against T1's forge, only the female
  kilt differs.

**What was added.**
- **`T1prime_modded_repacked\README.md`.** There was no README there, so the harness wrote one,
  modelled on T1's (§11.5). It has three sections: `Variables`, `Put T1prime in` and `Take T1prime out`.
  - Forges only: each copy goes to a `.harness-partial`, is hashed, then renamed over the live
    forge.
  - The take-out is T1's, word for word: it copies the modded profile back from `D:\GRB_Profiles\modded\`.
- **`lane2a-t1prime.hooks.json`:**
  - its start and end checks are `lane2a-t1`'s (the modded profile), so each refuses while the
    other's test is in;
  - launch is T1′'s two hashes;
  - the put-in is pinned at `E315E28D…3EDE`, after reading the extracted script, and the take-out at
    `8BCFFB69…CDE3`.
- **`t1prime-pad` and `t1prime-bg`** are `t1-pad` and `t1-bg` with the new hooks and T1′ in the
  probe: `--cloth T1′F --slots --asset-cloth T1′F --asset-cloth T1F`.
  - **Why T1 is the second reference:** the base `DataPC_patch_01` held T1's kilt before T1′ was
    swapped in. A copy identical to T1 says T1's kilt loaded.
  - **The asset block's expected counts**, from the reference files with the probe's own `AssetRef`:
    - a T1′ copy differs from T1 by 1,530 bytes over the two packages (1,131 in LOD0, 399 in LOD1);
    - against S1 it differs by 784 (621 and 163), layer 4's and layer 3's count.
  - **The route, the drive, the probe's flags and bound, and the verdict rules** are T1's (≤ 0.3
    rides-up, ≥ 0.6 hangs-normally).
  - **The verdict notes** carry layer 3's T1′ table: O1′, O2′, O3′, a blow-up row and O5. A T1′
    reading counts only with a framed copy identical to T1′.
  - **On `t1prime-bg`** (inferred): standing still, +10 still acts on the free particles, so O1′
    needs no motion. A free hem under O2′ may hang near its rest and look like O3′; `t1prime-pad`
    separates them.
- **T1's specs.** The polarity flag that opened their notes is marked superseded in part: the
  ATK 1.3.7 decompile settled it. T1 as staged leaves MaxDistance alone and can't free the hem
  (inferred). T1 stays staged, with its amended table kept, and whether it runs is the maintainer's
  call.

> **Verified (2026-12-06, offline):**
> - **Hashes:**
>   - `grb_drive.py` at `afffbf9` is `467AE0B6…3515`, the hub's;
>   - the other five pinned files equal main's;
>   - T1′'s two forges hash as `SHA256SUMS.txt` and the hub say;
>   - T1′'s female kilt is `C681F104…`, and its Bootstrap copy's packages equal the DataPC copy's.
> - **`plan`, two ways:**
>   - **From this branch alone,** every pinned spec matches 4 of 5, with `grb_drive.py` the miss.
>     `t1prime-pad` and `t1prime-bg` report nothing else: both hook pins match.
>   - **In a throwaway preview worktree:** `5bd4921` with `claude/harness-drive-day`,
>     `claude/harness-repack-74d200` and `claude/memprobe-atk137-473e1e` merged, plus this change.
>     Only the research log conflicted, and no file under `tools/` did.
>     - All 13 pinned specs match 5 of 5.
>     - `t1prime-pad`, `t1prime-bg`, `t1-pad`, `t1-bg` and `vanilla-pad.sylg5` are ready, with no
>       problems.
>     - The rest report only their held hooks, and R2 also its missing put-in.
>     - The preview worktree was removed.
> - **The orchestrator's selftest:** 514 checks, all passing, on this branch and in the preview.
>   Three checks are new:
>   - T1′'s specs against T1's;
>   - T1′'s outcome table and expected counts in both verdict notes;
>   - `lane2a-t1prime` against `lane2a-t1`.
>
>   The new specs add three more checks: two loads and a ready wait. A mutation of each new check
>   fails exactly that check: S1 as the second reference, O3′ dropped, and a vanilla start hash.
>
> **Not run:** anything live. Nothing was written to the install.

**Open.**
- Whether T1 still runs before T1′, or T1′ replaces it, is the maintainer's call.
- Layer 3's T1′ on vanilla's −10, which would split O2′'s two readings, is not built.
- The merge batch comes after this report, on the maintainer's word: `claude/harness-drive-day`,
  `claude/harness-repack-74d200`, `claude/memprobe-atk137-473e1e` and this branch.
