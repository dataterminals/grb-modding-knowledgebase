# Notes: driving and seeing GRB for the test harness (layer 2, 2026-12-03)

Working notes for layer 2 of the test harness: how a script can press keys in GRB, grab its
frames, tell which screen it is on, and turn a burst of frames into a number for the lane 2A kilt
test ([STEP 1](next-session.md#step-1--the-prerequisite-fork-still-un-run): does a kilt cloth with
reversed gravity make the hem ride up?). The tool is [`tools/grb_drive.py`](../tools/grb_drive.py);
its docstring has the full usage. The harness design page, `meta/test-harness.md`, belongs to layer 1
(branch `test-harness`) and is not edited here. Its §4 recon plan is what the live part below follows.

Everything was done on **SylDesk** (Windows 11 Pro 26200, GRB on `H:`, Python 3.13). Nothing in the
install was written. The offline parts ran against a test window of the tool's own.

## Results at a glance

| Question | Answer | Status | How we know |
| --- | --- | --- | --- |
| Do `SendInput` scan codes reach a DirectInput 8 keyboard? | Yes: down and up, all six keys tried, arrows included | **verified offline** | selftest: `IDirectInputDevice8::GetDeviceState` in a second process |
| …raw input (`WM_INPUT`)? | Yes. `MakeCode` = the scan code, `RI_KEY_E0` set for the E0 keys, `hDevice` = 0, `ExtraInformation` = our `dwExtraInfo` | **verified offline** | selftest |
| …`WM_KEYDOWN`? | Yes, with the scan code and the extended bit in `lParam` | **verified offline** | selftest |
| Does GRB itself act on them? | *pending the live window* | — | — |
| Which key numbering does GRB use? | DirectInput's `DIK_` codes: W = 17, Esc = 1, Up = 200 (0x80 \| 0x48) | **verified** (file) | `DefaultBindings.map` in the install, read-only |
| Which capture works on GRB? | DXGI duplication, BitBlt and PrintWindow all read a test window exactly, 15–20 ms a frame. On GRB: *pending* | offline verified, GRB pending | selftest |
| Windowed or borderless? | GRB runs windowed on SylDesk: `ScimitarEngineWindowClass`, caption style, client 1584×861 | **verified** (window query) | `grb_drive.py find` while a GRB session was up, 2026-12-03 12:0x |
| Does the hem metric separate "hangs" from "rides up"? | On synthetic frames, yes. On GRB: *pending calibration* | **inferred** for GRB | selftest and three synthetic bursts |

## How the harness calls it (contract v1)

The tool follows the harness contract v1, pinned by layer 1 in `meta/test-harness.md` §10.1 (branch
`test-harness`):

- stdout carries one JSON object, printed last, with `tool`, `cmd`, `contract`, `ok`, `error`, `pid`,
  `run_dir` and `granted`. Everything else goes to stderr.
- Exit codes: 0 positive; 1 negative (an abort, no usable frames, the game still up after `quit`);
  2 usage; 3 no GRB process or window; 4 internal error; 5 refused by a guard, nothing done.
- `abort_kind` names the case.
- Refusals and usage errors are raised before anything is written.

| Command | What it is for | Needs |
| --- | --- | --- |
| `run --script kilt-motion --pid P --run-dir D --granted G [--baseline B]` | the in-world step: stand, walk, stop, sprint, settle, a camera swing and back (~17 s). Half-size frames go under `D/motion`, labelled by phase; with a baseline, the hem verdict | GRB in front |
| `run --script quit --pid P --run-dir D --granted G [--wait-exit 90]` | the end step: `WM_CLOSE` to the game window, then a bounded wait for the process. **Untested on GRB**: until the live window, the harness keeps the maintainer quitting as the fallback | nothing in front |
| `run --script path.json --refs refs.json ...` | a menu path, step by step, each step checked by screen | GRB in front |
| `release --granted G` | key-ups for whatever a killed run left held down (every input command does this first, by itself) | nothing in front |
| `find`, `capture`, `where`, `ref`, `hem` | read-only window query, frames, screen check, reference screens, the metric | `capture --during` needs `--granted` |
| `--selftest [--no-window]` | the offline selftest; `--no-window` skips the window, focus, input and capture parts | none |

## 1. Input

### 1.1 What GRB reads (from files, read-only)

> **Verified (file):** `DefaultBindings.map` in the install root (23,232 B, dated 2025-09-30) is an
> INI of pad-emulation tables. Its `[KeyboardMouse2]` section binds `LeftStickUp=17`,
> `LeftStickDown=31`, `LeftStickLeft=30`, `LeftStickRight=32`, `Start=1`, `Button1=57` and
> `RightStickUp=200` / `Down=208` / `Left=203` / `Right=205`. Those are DirectInput `DIK_` numbers:
> W, S, A, D, Esc, Space, and the four arrows, which are E0 keys (`0x80 | scan code`).

> **Verified (file), by layer 1:** ReShade's log shows GRB opening DirectInput 8 for keyboard and
> mouse. ReShade (`dxgi.dll`, `InputProcessing=2`) swallows input while its overlay is open; Home
> toggles it.

> **Inferred:** the map is a legacy Anvil table and may not be what the PC game binds today. The
> real bindings live in game, and which key opens the gear menu is not in any file read here.

### 1.2 How the tool sends

- **Scan codes, not virtual keys.** Every key goes out through `SendInput` with
  `KEYEVENTF_SCANCODE`, plus `KEYEVENTF_EXTENDEDKEY` for the E0 keys. Scan codes are positional, so
  the keyboard layout doesn't matter, and they are what DirectInput keys on. A `vk:KEY` token sends a
  virtual-key-only event instead, for the A/B question in the recon plan.
- **Marked.** Every event carries `dwExtraInfo = 0x47524244` (`GRBD`). Raw input passes it through
  in `RAWKEYBOARD.ExtraInformation` (verified), so a reader can tell our events from anyone else's.
- **Never into the wrong window.** Before every event the tool checks that the target window is the
  foreground window and responding, and stops if not (exit 1, `focus_lost` or `window_hung`). It
  checks again right after the event, and names the window an event may have reached instead
  (`leaked_to`): the gap between the check and `SendInput` can be narrowed, not closed.
- **Focus.** It never takes focus by default: the game must already be in front, and the tool waits
  `--wait-focus` seconds for the maintainer to click it, then refuses (exit 5, `not_in_front`) with
  nothing sent. `--take-focus` pulls it forward, and only when nobody has touched the keyboard or
  mouse for 2 s. It never injects input to *get* focus. The guard is armed *before* any of this, and
  the first event waits for 0.5 s of quiet after the game comes to the front (exit 5, `not_quiet`).
- **The maintainer can always take over.** While a sequence runs, low-level keyboard and mouse hooks
  watch for input that isn't ours. Each of these stops the run (exit 1, `real_input`):
  - a real key or mouse button;
  - a hand on the mouse, meaning three moves within 0.25 s (one sensor jitter doesn't count);
  - keys or buttons injected by any other program;
  - a gamepad, polled through XInput.
- **Nothing stays held.** Keys and mouse buttons are recorded as held *before* they go out, in
  memory and in a held file in `%TEMP%`.
  - Every exit the process lives through lets go of them, Ctrl+Break and a closed console included.
  - A process killed from outside runs no Python at all. The next input command (or `release`)
    finds its held file and lets go.
  - Input stops by itself after `--deadline-s` (100 s; for a path run, its step budget plus
    60 s), so an outside timeout never has to kill a run with keys down.
  - Holds over 60 s are refused as a likely typo.
- **Keys it can't send:** Home (ReShade's overlay), PrintScreen and the Windows keys are not in its
  table.

### 1.3 Two Windows behaviours found on the way (verified offline, SylDesk)

> **Verified:** a process that registers **keyboard raw input** (`RIDEV_INPUTSINK`) stops receiving
> its own `WH_KEYBOARD_LL` callbacks. Its mouse hook keeps working. The same hook in a process
> without that registration saw every key, whether the focused window was its own or another
> process's. The live tool registers no raw input, so its guard is not affected; the selftest's test
> window runs in a child process for this reason.

> **Verified:** creating a DirectInput 8 keyboard device takes over the process's keyboard raw-input
> registration: the test window's `WM_INPUT` keyboard messages stopped while the device existed. The
> selftest therefore tests DirectInput in a second child round.

### 1.4 A safety review of the input path (2026-12-03)

A subagent reviewed the input path against the code and wrote before/after tests that stub out
every desktop call. Of 14 findings, these were the ones that mattered:

| # | Finding | Fix | Evidence |
| --- | --- | --- | --- |
| 1 | An aborted `lclick` left the left mouse button **down**: GRB's fire button, and drag-select everywhere else | buttons are tracked and let go of like keys | stubbed test: stuck before, released after |
| 2 | A killed process (an outside timeout, Ctrl+Break) left W or Shift down, system-wide | the held file, `release`, `--deadline-s`, a console handler | stubbed test of the held file; the console handler **not run** |
| 3 | A failed capture left the input thread driving blind for up to 30 s | `burst()` halts input at once | stubbed test: 3.04 s before, 0.04 s after |
| 4 | Windows removes a low-level hook that keeps missing `LowLevelHooksTimeout`, **without notice** | re-hook every second; our own events must come back through the hooks within 0.5 s (`guard_lost`) | stubbed deaf hook: stopped in 0.51 s; the re-hook timer **not run** |
| 5 | `release_all` raced the input thread: a key pressed in between was forgotten | one lock for check, send and release; a halt signal | stubbed test |

> **Verified (Microsoft Learn, `LowLevelKeyboardProc`):** on Windows 7 and later, a low-level hook
> that times out is removed silently, and the application can't tell. The 300 ms default timeout is
> **reported** by AutoHotkey's documentation. Our hook callbacks are Python and need the GIL, so a
> busy process can miss that window, which is why the guard checks itself.

**Still not run:** the re-hook timer, the XInput poll, the console handler, the hung-window check,
and the selftest's window round against the merged code. All of them need a window or input, so
they wait for a granted window.

### 1.5 What is known about GRB's keys and menus (from the web)

Collected by two subagents. Nothing here has been checked in the game yet.

| Fact | Status | Source |
| --- | --- | --- |
| Shift sprint (hold), N walk mode, Ctrl crouch, C prone, I inventory, L loadout, M TacMap, middle mouse switches shoulder | **reported** | Shacknews' launch-era list, fetched twice |
| A binding can be a press, a hold or a double-tap, so hold lengths and the gaps between taps carry meaning | **verified** | Ubisoft's accessibility article |
| Esc opens the menu; Esc → *Exit to Desktop* is the in-game quit; Alt+F4 also closes the game, with no dialog mentioned | **reported** | Steam threads, 2024 |
| Clothing is changed in *Customize*, which ignores gear level: Appearance, Gear (Head, Vests, Hands, Pants, Shoes), Accessories, Figures. Customize also has a *Reset to default* | **reported** (Reset **verified** from a Ubisoft help excerpt) | two player guides that agree |
| The kilt fills the Pants slot (build table `TP_PANT_Kilt`, mesh `TP_Pants_Tactical_Kilt`) | **verified** (KB byte work) | this KB |
| Players report menus that don't close with the key that opened them, and a "Discover AI Teammates" card that can freeze input until Alt+F4 | **reported** | Steam threads |
| Photo mode is F4 once enabled in Settings › Gameplay | **verified** only from a search excerpt (the page is gone) | Ubisoft's launch briefing |

> **Inferred:** `WM_CLOSE`, which `run --script quit` posts, is what Alt+F4 and the title-bar X end
> up as, so it should close GRB the same way. Whether a dialog follows is for the live window.

### 1.6 Anti-cheat

> **Verified (file listing, read-only, SylDesk, 2026-12-03):** the install root holds no BattlEye
> folder, `BEService` or `BE*` file. That agrees with
> [docs/15](../docs/15-runtime-and-photo-mode.md)'s record that BattlEye was removed from GRB in
> 2023. The Ubisoft Store page still carries the launch-era line that BattlEye "is automatically
> installed", which a subagent found and which is stale.

> **Inferred:** with no anti-cheat installed, nothing in the game is placed to treat injected input
> differently. Whether GRB acts on it at all is the live question in §1.7.

### 1.7 In GRB — *pending the live window*

*To be filled from the granted window:* scan-code Esc vs virtual-key-only Esc; the key that passes
the title screen; Enter on *Continue*; W held, Shift+W, stop; the gear-menu key; what a lost focus
does mid-script.

## 2. Capture

Three methods, all in the tool, all cropped to the window's client area:

| Method | What it reads | Needs | Offline result |
| --- | --- | --- | --- |
| `dxgi` | DXGI desktop duplication of the monitor holding the window, cropped on the GPU | window visible and unoccluded; BGRA8 desktop (no HDR) | exact, ~20 ms/frame |
| `bitblt` | GDI copy of the screen under the client rect | same | exact, ~16 ms/frame |
| `printwindow` | `PrintWindow(PW_CLIENTONLY \| PW_RENDERFULLCONTENT)`: asks the window | the window's message loop answering | exact, ~15 ms/frame |
| `wgc` | Windows.Graphics.Capture of the window's own DWM surface, cropped on the GPU, in `tools/grb_drive_wgc.py` | named explicitly (`--method wgc`), never tried by `auto`; Windows may draw a yellow border while it captures | **not run yet**: static checks only |

**Frame size and time.** Measured on SylDesk with synthetic frames, no window:

| Scale | Frame | PNG write | `hem_stats` | One kilt-motion burst (~175 frames) |
| --- | --- | --- | --- | --- |
| 1 | 1584×861 | 151 ms a frame | 12 ms a frame | ~950 MB held, ~28 s to save and score |
| 2 | 792×430 | 24 ms a frame | 3 ms a frame | ~240 MB held, ~5 s |

So `run --script kilt-motion` defaults to `--scale 2`. At full size it would pass the 900 MB in-memory
budget and spill PNGs to disk *during* the burst, which delays capture. A baseline must come from
frames of the same size, and `hem` refuses a mismatch.

`auto` keeps the first that returns a non-blank frame, in that order. Every frame gets a cheap
signature, so `frames.json` marks repeats (`dup`): a game that stops presenting, or drops to
`BackgroundFpsLimit=20` when it loses focus, shows up as runs of duplicates.

**Windows Graphics Capture (`wgc`).** It reads one window's own surface, so unlike `dxgi` and `bitblt`
it should not care what lies on top of the window. That is the one thing the other three can't
offer. A subagent wrote it in ctypes: WinRT activation, a free-threaded frame pool polled without a
dispatcher, and a client-area crop on the GPU.

> **Verified (static, no capture):** against the Windows SDK 10.0.26100.0 headers, all 14 interface
> IDs, 30 vtable slots, 30 call sites (argument counts and return types), 24 constants, 2 structs and
> 10 flat functions match, 142 checks in all. The checking script caught all six errors planted in a
> copy, so it can fail. On SylDesk, the DLLs export every function used, the four runtime classes are
> registered, and the OS's own WinMD holds all nine WinRT interface IDs.

> **Inferred, for the live test:**
> - the image starts at `DWMWA_EXTENDED_FRAME_BOUNDS`' corner (the first frame records it);
> - polling the pool without an event handler delivers frames;
> - an unpackaged `python.exe` can turn the yellow border off;
> - a covered window keeps updating, and a minimised one gives no frames.

`wgc` stays out of `auto` until it has run on a test window, then on GRB, in a granted window.

> **Verified (window query, no capture):** on SylDesk GRB runs **windowed**. `GRB.ini` has
> `WindowMode=0`, 1584×861. The live window has class `ScimitarEngineWindowClass`, style
> `0x14CF0000` (caption and frame), window rect (160, 90)–(1760, 990), client 1584×861 at (168, 121) on
> the primary 1920×1080 monitor. The process is `GRB.exe` (the DX11 exe), not elevated, so there is no
> UIPI barrier between it and an unelevated harness.

*On GRB — pending:* which method returns frames, whether PrintWindow sees anything but black (DX11
flip-model swap chains often defeat it), and whether a background GRB still updates.

## 3. Which screen is this? (`ref`, `where`, `run`)

A reference file holds, per named state, luminance thumbnails (32×18 cells by default) of chosen
regions, given as fractions of the client area so a different window size still lines up. `where`
scores a frame against every state by the worst region's Pearson correlation and mean absolute
difference. A state passes at ≥ 0.85 and ≤ 0.10 by default. The answer is the best passing state,
or `unknown`, or flagged `ambiguous` when two pass within 0.02.

`run PATH` walks a JSON list of steps:

```json
{"name": "title-to-world", "steps": [
  {"id": "continue", "expect": ["title"], "send": "ENTER", "until": ["loading", "world"], "timeout_s": 90},
  {"id": "settle",   "expect": ["loading"], "send": "wait:1000", "until": ["world"], "timeout_s": 180, "retries": 3}
]}
```

Each step first confirms the screen is one it `expect`s (or is already in `until`, and skips). Then
it sends, then waits for `until`. Anything else stops the run with exit 1 (`unknown_screen` before the
action, `did_not_arrive` after it). The frame it couldn't place is saved beside the step log.

> **Not the same file as layer 1's refs.** Layer 1 (`grb_launch_watch.py ref add`) matches whole
> screenshots by a 144-bit difference hash, for phases. This tool matches chosen regions by thumbnail,
> to tell menu pages apart. Use the same state names (`menu`, `loading`, `world`) in both, and
> `where --frame <png>` can classify layer 1's saved screenshots.

**Path options (added 2026-12-03, from the menu-path subagent's design).** The paths GRB needs led to
these additions. They were tested offline against a fake game model, 22 checks:
- **`popups`:** a screen met while waiting is dismissed with its own keys, at most `max` times,
  without eating the step's time. A rule with `"stop": true` (terms, store, a lost connection) stops
  the run (`stop_screen`) and presses nothing: accepting terms or buying is a person's call.
- **`groups`:** a name for a list of states, usable in `expect` and `until`.
- **`refines`:** child → parent, so a highlighted item wins over its list without reading as
  ambiguous.
- **`stable`:** this many polls in a row before a target counts.
- **Pseudo-states:** `unknown`, and `gone` (the window no longer exists). A path that ends at `gone`
  then waits `--wait-exit` for the process, as `quit` does.
- **No blind retries:** a retry presses again only from a screen the step expects. A blind second
  Esc would close the menu the first one opened.
- **Waits watch the guard:** a takeover stops a 300 s loading wait at once. They don't stop for a
  briefly unresponsive window, which loading screens can be.
- **`click:fx,fy`:** an absolute left click at a fraction of the client area, opt-in per step, for
  menus keys don't reach. Whether GRB's menu cursor follows an absolute injected move is a live
  question.
- **Checked first:** every usage error is raised before anything is sent. A draft step whose send is
  `TODO:<what>` fails here on purpose.

Three draft paths exist: title to world, equip the kilt, quit through the menu. So does a
capture-first checklist for the live window. They stay outside the repo until the live window has
checked them, because every key in them is still a guess. The two keys that could do harm if
guessed wrong are left as `TODO`, so those paths refuse to run: the Gear sub-tab (Customize has
*Reset to default*) and the move to *Exit to Desktop*.

*Pending:* the states and regions picked from GRB's real screens, and how far `run` gets.

## 4. The hem metric

### 4.1 Method

1. **Calibrate once on vanilla**, with the kilt on and the operator seen from behind in third person:
   `capture --burst 160 --interval-ms 50 --during "#stand wait:2000 #sprint LSHIFT+W:3000 #settle wait:3000"`.
   Then `hem --frames <dir> --roi x,y,w,h --sample x,y,w,h [--bg x,y,w,h] --save-baseline base.json`.
   - The **ROI** covers the character from the chest to below the knees.
   - The **sample** box sits on the kilt.
   - The **bg** box is on things that are not kilt: legs, boots, ground. It defaults to the bottom
     15 % of the ROI.
2. **Colour model.** An 8×8×8 RGB histogram of the sample box against the bg box, blurred by one bin.
   A bin counts as kilt when ≥ 0.2 % of the sample falls in it and kilt is ≥ 60 % likely there. The
   model is saved in the baseline, so a later run is judged with **vanilla's** model. A hem that rode
   up out of the sample box is still found.
3. **Per frame,** inside the ROI (every 2nd pixel):
   - the kilt coverage of each row;
   - the main run of kilt rows: its top and its bottom, the hem;
   - the kilt area and its centroid;
   - the frame-difference energy in the hem band and in the top fifth of the ROI, which is the
     camera reference.
4. **Static frames** are the `stand` and `settle` phases (everything but `sprint`/`move`). They give
   the position statistics. The band from 30 % of the kilt's length above vanilla's median hem down to
   the hem is the **hem band**, and its kilt coverage is stored.
5. **Verdict.**
   - `rides_up`: the run's median hem is higher than vanilla's by more than
     max(0.04, 2.5 × vanilla's half-sway) of the ROI height, or less than half of vanilla's hem band
     is still covered.
   - `hangs`: within that, and ≥ 70 % covered.
   - `unclear`: in between.
   - `indeterminate`: the kilt was found in fewer than half the static frames, its area fell
     under a quarter of vanilla's, or the character moved sideways by more than 15 % of the ROI
     width.
6. **Repeatability.** Calibration also judges the burst's two halves against the whole; both should
   read `hangs`.
7. **Exit codes.** `hem` exits 0 on `hangs` or `rides_up` (a clear answer either way) and 1 on
   `unclear` or `indeterminate`. In `run --script kilt-motion` the verdict travels in `metric.verdict`
   and does not set the exit code.

### 4.2 What it has been checked on

> **Verified (synthetic):** on drawn frames (a red/green checked "kilt" over legs and a torso),
> vanilla vs vanilla 12 % darker reads `hangs`, a ridden-up hem reads `rides_up` (rise 0.34 of the ROI),
> and a frame with no kilt reads `indeterminate`. That proves the arithmetic, nothing about GRB.

*Pending:* the vanilla calibration on GRB, and its two-halves self-check.

### 4.3 How robust it is (inferred until a real S1 run)

| Factor | Expected effect | Mitigation |
| --- | --- | --- |
| Camera | The ROI is fixed in screen space. It holds while the camera sits behind a standing operator, and stops holding when the camera is moved | Never send mouse input during a hem burst. Judge static phases only. `cx_shift` > 0.15 → `indeterminate` |
| Lighting / time of day | The colour model is tied to vanilla's light; bins are 32 levels wide and blurred | Calibrate and run at a similar time of day; a 12 % darker synthetic run still passed |
| Kilt colour vs legs | A kilt the colour of the trousers can't be separated | Wear a kilt variant that contrasts with the trousers for the test |
| Pose | Idle animations shift the hem by a few pixels | The threshold scales with vanilla's own sway |
| Occlusion (grass, HUD) | Coverage drops | Stand on open ground. `indeterminate` when the kilt is missing in most frames |
| A hem that floats *up* past the waist | Kilt pixels appear above the waist, and the hem row moves up | Covered by the hem-band coverage, which empties |
| A mis-set ROI or sample box | **Seen on synthetic frames:** boxes typed by hand that missed the drawn kilt gave a calibration that passed its own two-halves check, and then a confident `hangs` on the ridden-up burst | Check `hem_mask.png` after calibrating: the white must be the kilt. A guard for this is pending |

The memory probe (layer 3) measures the hem directly. This metric is its cross-check, not a
substitute.

## 5. Live window log

*Pending: the hub's window.*

## 6. A slip to record

On 2026-12-03 between 12:00:31 and about 12:05:40, offline selftest and debug runs of this tool
popped a small topmost window and took focus about seven times, 2–5 s each. They overlapped a GRB
session that had started at 12:00:25. Every key went to the tool's own window, each one
focus-checked; nothing was sent to or captured from GRB. The hub was told at once. Since then the
selftest skips its window parts while any GRB process exists (`--force-window` overrides), and
`--selftest --no-window` runs only the logic checks, for a desktop someone else is using.
