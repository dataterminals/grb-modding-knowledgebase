# The test harness: from "repack, launch, look" to a run the hub can start

> **Status, 2026-12-03:**
> - **Built:** the design, and a **layer 1 prototype**, [`tools/grb_launch_watch.py`](../tools/grb_launch_watch.py),
>   with lane hook files in [`tools/harness/`](../tools/harness/). The prototype passes its selftest,
>   which drives stand-in processes that open windows of the game's classes.
> - **Not yet:** nothing here has run against GRB. Layer 2 is a design plus a recon plan for a
>   granted window. Layers 3 and 4 are options only.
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
| **1 — launch, load, hang** | Launches or attaches. Follows the hand-off. Watches the process, windows, reads, screenshots and the launcher log. Sorts the outcome. Kills on a hang and runs the lane's take-out | **built** (prototype + selftest); untested against GRB |
| **2 — driving the game** | Synthetic keys to load the save, walk, and open the gear menu or photo mode | design + a recon plan for a granted window ([§4](#4-layer-2--driving-the-game-design-recon-only-in-a-granted-window)) |
| **3 — a read-only memory probe** | Reads cloth-simulation state, so a cloth test returns a number | design only ([§5](#5-layer-3--a-read-only-memory-probe-design-only)) |
| **4 — repacking without the GUI** | Takes the last click out of the loop | options only; the maintainer chooses ([§6](#6-layer-4--repacking-without-the-atk-gui-options-only)) |

## 3. Layer 1 — the watcher (built)

[`tools/grb_launch_watch.py`](../tools/grb_launch_watch.py) is stdlib plus ctypes. Its docstring
has the full usage; [`tools/README.md`](../tools/README.md#-grb_launch_watchpy--launch-grb-watch-it-load-sort-the-outcome) has a walkthrough.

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

`starting → splash → boot → menu? → loading → world?`

| Phase | Entered when | Default |
| --- | --- | --- |
| `splash` | the splash window exists, the engine window doesn't | — |
| `boot` | the engine window appears | vanilla: ~8 s after the splash (ReShade log) |
| `menu?` | ≥ `--boot-min-mb` read, then < `--settle-mb` read over `--settle-secs` | 200 MB, 2 MB, 20 s |
| `loading` | reads resume `--resume-mb` past the settle point: a save load | 50 MB |
| `world?` | settled again with ≥ `--world-min-mb` read in total | 1,536 MB (menu ~0.57 GB, world 3.96 GB) |
| `loading-settled?` | settled again **under** that threshold: a load stall, or a quick return to the menu | — |

A phase ending in `?` is a read-volume guess. A reference match turns `menu?` into `menu` and
`world?` into `world` ([§3.4](#34-references-how-menu-loses-its-question-mark)).

### 3.3 Hang rules

Each rule is a reason in the report. **Only `--kill-on-hang` acts on one.**

| Rule | Fires when | Default | Fits |
| --- | --- | --- | --- |
| `not-responding` | a game window has been hung for N s | 60 s | W5 |
| `splash-timeout` | no engine window N s after the process started | 90 s | the `0`-header freezes (38 MB, minutes on the splash) |
| `frozen` | from `boot` on, the picture hasn't changed **and** less than 2 MB was read for N s (never while minimized) | 120 s | a deadlock that still answers messages |
| `stall-on-ref` | settled on a screen that matches a **`loading`** reference for N s | 120 s | the 34 % boot stall, once a reference exists |
| `boot-timeout` | never settled N s after the process started | 300 s | a boot that crawls |
| `load-timeout` | `loading` for N s without settling | 300 s | a save load that crawls |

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

A lane's take-out stays the text the maintainer already reviewed in its runbook. The hooks file
([`tools/harness/lane2a.hooks.json`](../tools/harness/lane2a.hooks.json),
[`lane4.hooks.json`](../tools/harness/lane4.hooks.json)) names three things:
- **where the block lives**: a heading, a block index, and a prelude of the runbook's own `$VAR = …`
  lines;
- **the SHA-256 it was pinned at**;
- **the checks**, which are SHA-256 and `forge_inspect.py --folder` (exit 0 = IN SYNC), the same
  checks the runbooks run by hand.

| Lane | Take-out block | Prelude | Checks |
| --- | --- | --- | --- |
| 2A | `D:\GRB_Backups\2026-11-30_lane2a\README.md`, *Take a test out* | the README's *Variables* block | launch: both forges IN SYNC with their folders. End: both vanilla forge hashes, both vanilla 145 tables, both IN SYNC |
| 4 | [`next-session.md`](next-session.md#lane-4--the-gameplay--ai-database), lane 4 step 8, *Undo, always* | the `$G`/`$X`/`$DB`/`$ST`/`$PK` lines of step 2's block (assignments only; its copy and move lines are left out) | launch: IN SYNC + `db_patch --compare` "changed 0" (step 6). End: the vanilla forge, the vanilla DB `.data`, IN SYNC (step 9) |

- **Pinned 2026-12-03:** lane 2A at `940B654B…5522`, lane 4 at `4985E209…8C7F`. The session that
  wrote the harness pinned them after comparing `hook show`'s output line by line with both runbooks.
  **The hub re-reads `hook show` before the first live run.**
- **If a runbook block changes, the hook refuses** until it is re-reviewed and re-pinned. Lane 2A's
  README says to rename `114_-_` if the fresh unpack numbers the table differently; doing that changes
  the pin, by design.
- **The pin is checked before the launch,** so a run never starts without a working undo.
- **The take-out runs only when no `GRB.exe` is alive.** It runs from the repo root, as the runbooks
  assume. Its script and output are saved in the run folder.
- **The put-in is not a hook.** It ends in an ATK GUI repack (layer 4), so the hub and the maintainer
  run it as today, and the watcher's launch checks confirm that the repack landed.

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
- **Run folders** default to `%LOCALAPPDATA%\grb_harness\runs\`. They are refused inside the install
  or the repo. Reports write `C:\Users\<user>`.
- **The watcher caps its own memory** with a Job Object (1.5 GB per process, breakaway allowed).
  `--launch exe` starts the game outside that job or refuses. A capped game would die at 1.5 GB.
- **It never presses PrintScreen:** ReShade would save into the install folder.

### 3.7 What a lane 2A run would look like

The hub's window is granted, the maintainer says yes, and both are present.

1. **Put-in and repack, as today:** the README's *Put a test in* block, then the repack in ATK.
2. **Start the watch in the background.** A run outlives a 10-minute tool call.

   ```powershell
   python tools\grb_launch_watch.py watch --label S1a --launch steam --granted "hub window <time>, maintainer yes" --kill-on-hang --hooks tools\harness\lane2a.hooks.json --refs <refs.json>
   ```

   The pre-flight then:
   - checks the pin;
   - checks that ATK and GRB are closed;
   - checks the build string;
   - runs the launch checks (both IN SYNC).

   Then it launches.
3. **The maintainer plays.** They load the save, wear the kilt and look (layer 2 would take this
   over), then quit.
4. **The report sorts the outcome into the README's own table:**
   - hang at the splash or the boot → `hang` (`splash-timeout`, `boot-timeout`, `frozen`);
   - hang during the save load → `hang` (`load-timeout`, `not-responding`) or `crash`;
   - loads → `world?` or `world`, with screenshots.
5. **After a hang, automatically:** kill, take-out, end checks. **After a normal quit,** the hub runs
   the take-out (`check … end` verifies it), or passes `--takeout-after exit` to have the watcher do
   it.

### 3.8 Verified by the selftest vs untested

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
3. **The tool itself never writes to the install.** The only install writes are the lane's own
   take-out, verbatim from its runbook and pinned.
4. **Kill by image name only for the game.** It never runs `taskkill /IM python.exe`.
5. **Take-out only with no game process alive.** End checks after every take-out.
6. **Run folders stay out of the install and the repo.** Reports write `C:\Users\<user>`.
7. **A memory cap on the harness, never on the game.** `steam://` is the preferred launch: the game
   is Steam's child, not ours.
8. **Layer 2 aborts when the game loses focus.** Layer 3 reads only, from a known build.

## 8. Decisions for the maintainer

| Decision | Options | Recommendation |
| --- | --- | --- |
| **The first real run** | a vanilla calibration run (attach, no repack, nothing to take out) · straight to lane 2A S1a | **Calibration first.** It checks capture, records real read and CPU curves, and collects the `menu`, `world` and `loading` references. It writes nothing to the install |
| **The launch path** | attach (the maintainer clicks Play) · `steam://rungameid/2231380` · `GRB.exe` directly | attach for the calibration run; then `steam://`, with Steam's launch option set to DX11 so no picker appears |
| **Kill on a hang** | per run | on, for granted runs |
| **Take-out after a hang** | automatic (pinned hook) · the hub by hand | automatic. After a normal quit, the hub runs it (`--takeout-after hang`, the default) |
| **Window mode** | keep `WindowMode=0`, 1584×861 · borderless · exclusive fullscreen | keep windowed. Capture needs it, and the last launch already ran that way |
| **ReShade during tests** | keep (it has been in the process since 2025) · disable (moving `dxgi.dll` is an install write) | keep it, and note it in reports |
| **Where run folders live** | `%LOCALAPPDATA%\grb_harness\runs\` · `D:\GRB_Backups\harness-runs\` | either. `D:` keeps them next to the staging |
| **Layer 2** | a 20-minute recon window (§4) · not now | after the calibration run, with a test save prepared (kilt on) |
| **Layer 3** | go / no-go | pair it with lane 5's CE recon, which needs the same scans |
| **Layer 4** | (a) · (b) · (c) | (c) now, then (b) ([§6](#6-layer-4--repacking-without-the-atk-gui-options-only)) |

## 9. Next, in order

1. **The hub re-reads both hooks with `hook show`.** This needs no window.
2. **The calibration run** (needs a hub window and the maintainer; vanilla; attach):

   ```powershell
   python tools\grb_launch_watch.py watch --label calibration
   ```

   The maintainer loads the save, plays a minute, and quits. Then label the menu, world and loading
   screenshots with `ref add`, and compare the measured curves with [§1.2](#12-the-signatures-of-past-runs-research-log-2026-10-09-and-2026-10-10).
   Adjust the defaults if they disagree.
3. **Lane 2A S1a with the harness** ([§3.7](#37-what-a-lane-2a-run-would-look-like)).
4. **The layer 2 recon window** (§4), then a key script for the kilt test.
5. **Layer 3**, after lane 5's CE recon has found the player position.

---

*Sources: files on SylDesk read 2026-12-03:*
- *the install's `ReShade.log`, `ReShade.ini`, `graphicstatedump.txt`, `logs\`, `DefaultBindings.map`;*
- *the Steam manifest and the launch-option line of `localconfig.vdf`;*
- *Ubisoft Connect's `launcher_log.txt`, `api_r1_log.txt` and `game_starter_log.txt`;*
- *`GRB.ini`.*

*Also: the research log 2026-10-09 (third, fourth), 2026-10-10 (second, third, fourth);
[docs/15](../docs/15-runtime-and-photo-mode.md); [`toolkit-design.md`](toolkit-design.md); web
searches on offline mode and launch options (2026-12-03).*
