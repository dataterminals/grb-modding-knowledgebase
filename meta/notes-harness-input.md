# Notes: driving and seeing GRB for the test harness (layer 2, 2026-12-03)

Working notes for layer 2 of the test harness: how a script can press keys in GRB, grab its
frames, tell which screen it is on, and turn a burst of frames into a number for the lane 2A kilt
test ([STEP 1](next-session.md#step-1--the-prerequisite-fork): does a kilt cloth with
reversed gravity make the hem ride up?). The tool is [`tools/grb_drive.py`](../tools/grb_drive.py);
its docstring has the full usage. The harness design page, [`test-harness.md`](test-harness.md), belongs to layer 1
and is not edited here. Its §4 recon plan is what the live part below follows.

Everything was done on **SylDesk** (Windows 11 Pro 26200, GRB on `H:`, Python 3.13). Nothing in the
install was written. The offline parts ran against a test window of the tool's own.

## Results at a glance

| Question | Answer | Status | How we know |
| --- | --- | --- | --- |
| Do `SendInput` scan codes reach a DirectInput 8 keyboard? | Yes: down and up, all six keys tried, arrows included | **verified offline** | selftest: `IDirectInputDevice8::GetDeviceState` in a second process |
| …raw input (`WM_INPUT`)? | Yes. `MakeCode` = the scan code, `RI_KEY_E0` set for the E0 keys, `hDevice` = 0, `ExtraInformation` = our `dwExtraInfo` | **verified offline** | selftest |
| …`WM_KEYDOWN`? | Yes, with the scan code and the extended bit in `lParam` | **verified offline** | selftest |
| Does GRB itself act on them? | **Sometimes.** With GRB verified in front before every event, scan-code W moved the character in 2 runs of 6. The other 4 had no effect at all, Esc never opened a menu, and nothing found so far separates the two | **verified** (live, unreliable) | §5 |
| Does a GRB in the background take input? | No. `WM_KEYDOWN`/`WM_KEYUP` posted to its window did nothing, and `SendInput` reaches only the window in front | **verified** (live) | §5, run B6 |
| Does GRB read a virtual XInput pad? | **Only in front.** In front, the pad walked the operator and turned the camera in 4 runs of 4, then in 3 of 3 full `kilt-motion --input pad` runs in daylight. In the background, nothing moved and GRB showed no toast. **Buttons only with Steam Input off for GRB** (and GRB restarted): with it on, no button ever reached GRB (B, START ×2, D1–D3's LS); with it off, START opened the Loadout menu, B closed it, and the held LS sprinted (1.69× the walk on the minimap) | **verified** (live) | §1.8, §1.12, §1.15 |
| …from the background, if told it's active (`WM_ACTIVATEAPP`/`WM_ACTIVATE` posted, then `WM_NCACTIVATE`/`WM_SETFOCUS` too)? | **Partly.** GRB shows its "Input device connected." toast, but the character doesn't move (3 runs of 3). The cursor was never clipped | **verified** (live) | §1.10 |
| Can `kilt-motion` tell from its own frames whether the character moved? | **Yes, on all 14 recorded runs**, also at night, in ferns and through a lightning flash, since the check became median-based and brightness-free. Runs that moved read 4.21 and up, the rest 0.66 and below (line 2.0). Live in daylight: 3 of 3 pad runs `moved` (3.92–9.51) | **verified** offline on the live frames, then live; pitch dark untested | §1.11, §1.12 |
| Which key numbering does GRB use? | DirectInput's `DIK_` codes: W = 17, Esc = 1, Up = 200 (0x80 \| 0x48) | **verified** (file) | `DefaultBindings.map` in the install, read-only |
| Which capture works on GRB? | All three: DXGI duplication, BitBlt and PrintWindow each read GRB, also with GRB in the background, and a background GRB keeps rendering | **verified** (live) | §5, run A |
| Can a run get from the title to the world with nobody at the machine? | **Yes, live, twice:** M3b (2026-12-04 08:21–08:24), then **the done run** (09:21–09:28, the orchestrator, all 12 steps exit 0). In M3b: a Steam launch, `await-game` (44.5 s), then the path from the title to the world, exit 0, nobody touching; `prepare`, `kilt-motion` and `quit` then ran exit 0 on the same GRB. Pad A passes the title. GRB has a character select, which takes neither the pad nor keys without list focus and never sees our pointer's hover; **a gated left click on the card selects**, once its busy spinners are gone. Any other screen stops the run, neutral and unplugged. Replayed offline on the 04:28 record's frames and on S1a's screenshots | **verified live** (twice end to end); **verified offline** | §3.1, §3.3 |
| Can a run make sure the operator stands, in third person, camera behind, before driving? | **Yes, live, by a sprint.** In the world, HUD, light, the pad acting and the camera behind were all established live (2026-12-04). The crouch toggle never set the stance: neither B nor R3 changed it, though those presses ran while Steam Input still ate every button. She was crouched, and a sprint stood her up for good. `prepare` now stands her up that way by default: a 2 s walk, then a held sprint, checked on the minimap (§1.16). **That route ran live once** (2026-12-04 08:08, §3.3), from a standing start: exit 0, the sprint 1.65× the walk, then `kilt-motion` and `quit` exit 0 right after it. Third person isn't checked on that route (GRB's default). Light is read and night flagged. The HUD stays on. Anything it can't establish stops the run, neutral and unplugged | **verified live** on the sprint route; standing up from a crouch by sprint seen live once (05:12) | §1.14–§1.16, §3.3 |
| Can we see every screen from the Steam launch to the world, and what gets past each? | **Ran once, live** (2026-12-04): 264 frames of Connect, the splash and GRB, and the presses in them; it saw the world at +130 s but was stopped by its STOP file, since another app came to the front before the 3 s hold. `record` watches a launch done by hand: frames of GRB's and Connect's windows only, and with `--log-input` the presses in them, redacted. It stops at the world by itself | **verified offline** (fake desktop and hooks); the capture and the world reading **verified live** | §3.2, §1.15 |
| Does `WM_CLOSE` quit GRB? | Yes. It exited 3.0 s after the post, with no dialog and no confirm key | **verified** (live) | §5, run Q |
| Windowed or borderless? | GRB runs windowed on SylDesk: `ScimitarEngineWindowClass`, caption style, client 1584×861 | **verified** (window query) | `grb_drive.py find` while a GRB session was up, 2026-12-03 12:0x |
| Does the hem metric separate "hangs" from "rides up"? | On 53 synthetic stress cases v2 makes no confident wrong call (v1 made 10). **Calibrated on a real vanilla burst** (2026-12-04 08:28, standing, daylight): a hem cut ~26 % or ~47 % shorter on those frames reads `rides_up`, ~13 % reads `unclear`, never `hangs`. Another session in fog reads `unclear`, so a baseline holds for its own place and light. Two fixes from the real frames: `stop` and `settle` are no longer static (GRB's camera still moves), and no `hangs` without the kilt's top in view | **verified offline** on real frames (the rides drawn); a real ride not yet seen | §4.2, §4.4 |

## How the harness calls it (contract v1)

The tool follows the harness contract v1, pinned by layer 1 in [`test-harness.md`](test-harness.md) §10.1:

- stdout carries one JSON object, printed last, with `tool`, `cmd`, `contract`, `ok`, `error`, `pid`,
  `run_dir` and `granted`. Everything else goes to stderr.
- Exit codes: 0 positive; 1 negative (an abort, no usable frames, the game still up after `quit`);
  2 usage; 3 no GRB process or window; 4 internal error; 5 refused by a guard, nothing done.
- `abort_kind` names the case.
- Refusals and usage errors are raised before anything is written.

| Command | What it is for | Needs |
| --- | --- | --- |
| `run --script kilt-motion --pid P --run-dir D --granted G [--baseline B]` | the in-world step: stand, walk, stop, sprint, settle, a camera swing and back (~17 s). Half-size frames go under `D/motion`, labelled by phase; with a baseline, the hem verdict. A motion check exits 1 `did_not_arrive` when the picture didn't move (§1.7; since §1.11 median-based and brightness-free) | GRB in front |
| `run --script kilt-motion --input pad --pid P --run-dir D --granted G` | the same step, phases and JSON, driven by a virtual Xbox 360 pad instead of keys (§1.9). Adds `input`, `pad_index` and `pad_unplugged` to the JSON, and a `pad` step. No ViGEm bus: exit 4 `pad_unavailable`, nothing sent. **Ran live 5 times with its own sequence** (and 4 times as a probe with `--sequence`, §1.15). A1 (§1.9): all phases ran, but at night the motion check of the time gave a false `did_not_arrive` (§1.11's check reads the same frames as moved, 4.21). D1–D3 (§1.12), in daylight: exit 0 `moved`, turn filmed, but the sprint phase didn't sprint. Since §1.13 the sprint holds `LS` once moving, in a chain. **It sprinted live** on 2026-12-04 at 05:12 with Steam Input off for GRB (sprint ÷ walk 1.69, §1.15). In the 08:08 chain after `prepare`: exit 0, moved 8.21 (§3.3). `--pad-repeat-ms` sets how often a held report is resent (default 16; 0 = once) | GRB in front; ViGEmBus; Steam Input off for GRB |
| `run --script prepare --input pad --pid P --run-dir D --granted G [--need-day]` | a known start before driving (§1.14): in the world, HUD, light (night flagged; `--need-day` stops on it), GRB acting on the pad, camera behind, standing, third person. Each item in the JSON's `prepare` as observed, set or flagged; `stance_presses` has each press's measure. Frames under `D/prepare`, with each burst's `frames.json`. ~17–28 s. `--stand-by sprint` (the default) stands her up with a held sprint checked on the minimap (§1.16); `--stand-by crouch` toggles `--stance-button` (default B). **Ran live 5 times** on the crouch route (§1.15): all but the stance established; the stance never was. **On the sprint route, live once** (08:08, §3.3): exit 0, everything set or observed, the stance by a 1.65× sprint (from standing) | GRB in front, in the world; ViGEmBus |
| `run --script quit --pid P --run-dir D --granted G [--wait-exit 90]` | the end step: `WM_CLOSE` to the game window, then a bounded wait for the process. **Verified on GRB** (2026-12-03): it exited after 3.0 s with no dialog, so `--confirm-key` isn't needed | nothing in front |
| `run --script path.json --refs refs.json ...` | a menu path, step by step, each step checked by screen | GRB in front |
| `run --script tools/paths/title-to-world-pad.json --input pad --pid P --run-dir D --granted G` | from GRB's title to the world on the virtual pad (§3.1): A at the title, nothing after. Saves each screen it meets (`seen_NN_<state>.png`); stops at neutral, unplugged, on any screen it doesn't know. **Not run live** | GRB's main window up and in front; ViGEmBus |
| `record --run-dir D --granted G [--log-input] [--max-s 600]` | watches a launch done by hand, to build a path from (§3.2). It sends nothing and takes no focus. While GRB's or Ubisoft Connect's window is in front, it saves their windows' frames at ~3 Hz, half size, unchanged ones skipped; with another app in front, nothing. It stops at the world (HUD minimap held 3 s), the stop file `D/STOP`, or `--max-s`. `--log-input` adds what was pressed in those windows, scoped and redacted (§3.2). **Not run live** | nothing; the maintainer at the machine |
| `await-game --run-dir D --granted G [--max-s 300]` | from a Steam launch until GRB's main window is up (§3.3), read-only: it sends nothing, takes no focus, never clicks Ubisoft Connect. A Connect screen other than its launch splash held 30 s stops it (`connect_screen`), Connect up 120 s stops it (`connect_stuck`); GRB's main window (not its splash) held two looks is ready, with `pid` and `hwnd` in the JSON. **Ran live twice, exit 0** (69.5 s and 38.5 s; Connect's splash recognized and let pass, §3.3) | GRB launching; nothing in front |
| `run --script tools/paths/launch-to-world-pad.json --input pad --pid P --take-focus --run-dir D --granted G` | from GRB's title to the world (§3.3): pad A at the title; at character select one left click on the card, gated on character select and on GRB's window being under the point; nothing else. Screens from the 2026-12-04 record (`grb-launch-screens.json`). Replayed 10 of 10 on the record's frames (`tools/paths/replay_record.py`). `launch-to-charselect-pad.json` stops at character select instead, pressing nothing there (M3a). **Ran live end to end twice** (M3b 08:22–08:24, and the done run 09:22–09:24, §3.3): exit 0, from the title to the world, nobody touching; the first click took neither time, the retry did. Since then the character step wakes GRB's mouse mode with a small relative wiggle before the click. Since then the click waits 5 s for character select's busy spinners and may repeat 3 times; each step's JSON has `attempts`, `sent_s` and `at_s` | GRB's main window (from `await-game`); ViGEmBus; Steam Input off for GRB |
| `release --granted G` | key-ups for whatever a killed run left held down (every input command does this first, by itself) | nothing in front |
| `find`, `capture`, `where`, `ref`, `hem` | read-only window query, frames, screen check, reference screens, the metric | `capture --during` needs `--granted` |
| `--selftest [--no-window]` | the offline selftest; `--no-window` skips the window, focus, input and capture parts | none |

**Phases on the wall clock.** The run JSON of `kilt-motion` (and `D/motion/frames.json`) carries
`phases`, so the orchestrator can line our phases up with layer 3's samples:

```
"phases": [{"name": "stand", "start_epoch": 1733220000.123, "end_epoch": 1733220003.125}, ...]
```

- **The anchor.** `burst()` reads `time.time()` beside its `perf_counter()` start (t0). The input
  log's phase marks are converted with it. `frames.json` also keeps the anchor as `anchor_epoch`, so
  a frame's wall-clock time is `anchor_epoch + t_ms / 1000`.
- **One entry per `#name` mark, in order.** Each phase ends where the next begins. The last one ends
  at the input thread's `end` mark, when the sequence finishes.
- **On an abort,** the list holds the phases reached so far, and the last of them ends at the abort.
  Phases never reached are absent. A refusal before anything ran (exit 2, 3 or 5 with no steps)
  prints the plain error object, with no `phases` key.
- **The clock.** Epoch seconds, rounded to the millisecond. On Python 3.13 on Windows, `time.time()`
  is `GetSystemTimePreciseAsFileTime` (0.1 µs resolution). The anchor's two reads sit a few
  microseconds apart.
- **Verified offline** in the selftest:
  - a stubbed log;
  - a dry burst (no window, no input): the spans are contiguous and lie inside the burst's own
    `time.time()` window, and the last one ends within 2 ms of the `end` mark;
  - a capture failure mid-sequence: it keeps the first phase, ended at the abort.

  A stub run also checked that `run.json` keeps `phases` on an abort. **Not yet seen against a live
  GRB run.**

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

### 1.7 In GRB (live, 2026-12-03)

> **Verified (live, SylDesk):** injected input reaches GRB only some of the time. Every run below
> checked, before each event, that GRB's window was in front.
>
> - **Moved:** scan-code W moved the character twice (B4 and B5 in §5).
> - **No effect:** four runs did nothing at all (B1–B3, C1b): scan-code and virtual-key Esc, W, Shift+W
>   and mouse moves.
> - **Esc** never opened a menu, as a scan code or as a virtual key.
> - **Cross-check:** in C1b, layer 3's memory probe read the cloth buffer through the same seconds
>   and saw no motion either. The frames are not hiding a move.

> **Verified (live):** a GRB in the background takes no input from its message queue.
> `WM_KEYDOWN`/`WM_KEYUP` for W, posted to its window for 1.5 s, moved nothing. And `SendInput` goes
> only to the window in front, by design. So with Windows-level input, nothing drives GRB unless it is
> in front.

> **Inferred:**
> - **Not the focus route.** B1–B3 took focus with `--take-focus`, but C1b failed without it.
> - **Not a fresh activation.** B4 worked about 1 s after the maintainer's own title-bar click, but B5
>   worked with no click at all, and C1b failed about 20 s after one.
> - **Not the cursor.** It sat inside GRB's picture during B5. Its position during C1b wasn't recorded.
> - **Still unknown.** GRB may gate keyboard input on an internal state, such as the last input device
>   or a UI layer.
>
> Untested: how GRB reads the keyboard (raw input, DirectInput or other). The scan-code and VK runs
> failed and succeeded alike, so the numbering isn't the problem.

**What this means for the harness.** The maintainer does not want to keep GRB in front for the
harness. So scripted input needs another route. The candidates, each a decision for the maintainer
and the hub:
- **A virtual XInput pad** (ViGEmBus). A pad is polled rather than routed by focus, so GRB *might*
  read it in the background. Tried in §1.8: GRB reads it only in front. (The driver turned out to be
  on SylDesk already, so nothing was installed.)
- **The harness owning the machine** for the ~30 s of a run, with nobody at it.
- **Self-paced human motion** with layer 3's probe, which has worked.

**A motion check (added after the window, `--min-motion`, default 2.0).** C1b exited 0 while the
operator stood still, so `run --script kilt-motion` now checks its own frames before it trusts a run.
- **The measure.** It compares the biggest change in a walk, sprint or turn frame (against the last
  stand frame) with the biggest change within stand (against the first stand frame).
- **The rule.** Under 2.0×, the run exits 1 with `did_not_arrive`, so the harness treats it as
  unjudged. 0 switches the check off.

> **Verified (offline, on the live frames):** all five live bursts with key timings fall on the right
> side of 2.0.
>
> | Run | What happened | Ratio |
> | --- | --- | ---: |
> | C1b | ignored | 1.32 |
> | B3 | ignored | 1.48 |
> | B6 | ignored | 1.33 |
> | B4 | walked, 1.5 s of W | 2.61 |
> | B5 | walked | 4.97 |
>
> Replayed through `cmd_run`, C1b now exits 1 `did_not_arrive`.

> **Inferred:** the line is fitted on five bursts from one spot. A run into a wall, or in a scene that
> barely shifts, may read as "did not move". That costs a rerun, not a wrong verdict.
>
> **Verified (live, the pad window, §1.8):** it does happen. Dense ferns by the camera put two real
> walks at 1.99 and 1.92.
>
> **Replaced in §1.11.** The measure here (the largest change, on raw pixels) also read a night walk
> as standing and a lightning flash as a walk. The check is now median-based and brightness-free,
> with the same flag, line, JSON keys and exit.

Not yet tried: the key that passes the title screen, Enter on *Continue*, the gear-menu key.

### 1.8 A virtual pad (live, 2026-12-03, 14:27–14:53)

[`tools/grb_drive_pad.py`](../tools/grb_drive_pad.py) plugs a virtual Xbox 360 pad on the ViGEm bus.
- **The driver.** SylDesk already had ViGEmBus 1.21.442.0, installed with DS4Windows. HidHide is
  there too, with nothing hidden. Nothing was installed or reconfigured for this window.
- **The script.** For each run, a scratch script plugged a pad, ran a fixed sequence, and unplugged:
  - 2 s plugged, then 1.5 s stand;
  - the left stick full forward for 2 s (walk), then 1.5 s stop;
  - the right stick right for 0.8 s, then left for 0.8 s (turn);
  - 1 s settle.
- **The frames.** PrintWindow took them at half size, about every 250 ms, so no frame needed focus.
- **The checks.** Each run went through the motion check of §1.7 (walk and turn, each against
  stand), and through the frames by eye.
- **The setup.** The hub granted the window. The maintainer sat at the machine and clicked GRB's
  title bar themself before the in-front runs. A read-only wait started each run only after GRB had
  been in front for 2 s. The script never took focus.
- **Unplugging.** The pad was unplugged after every run, and XInput listed no pad slots afterwards
  each time.

> **Verified (live, SylDesk):** GRB reads the pad only while it is in front.
>
> | Run | Time | GRB | Walk ratio | Turn ratio | By eye |
> | --- | --- | --- | ---: | ---: | --- |
> | P1 | 14:27 | background (another app in front) | 1.1 | 1.05 | Nothing moved; no toast |
> | P2 | 14:32 | in front, after the maintainer's click | 4.99 | 4.6 | Walked; the camera turned and came back |
> | P3 | 14:51 | in front | 2.57\* | 2.38\* | Walked and turned |
> | P4 | 14:52 | in front, except 5.5–7.7 s into the run | 1.99 | 2.57 | Walked and turned |
> | P5 | 14:52 | in front | 1.92 | 2.32 | Walked and turned |
>
> \* P3 got only 2 stand frames, and the check needs 3. Its ratios count the plugged frames as
> still too.

> **Verified (live):** what GRB shows.
> - **GRB's own toast,** "Input device connected.", appears in every in-front run. In P2 it first
>   shows at the first stick input (the frame at 4.1 s), not at the plug.
> - **No toast in P1,** the background run.
> - **A second box,** "Controller Connected / Xbox 360 controller", appears at the bottom right from
>   P3 on. PrintWindow captured it, so it is drawn into GRB's own picture.

> **Inferred:**
> - **GRB reads XInput only while its window is active,** or drops what it reads otherwise. That is
>   a common game pattern. P1 shows no sign that GRB even noticed the device.
> - **The "Controller Connected" box** looks like Steam's overlay notification.
> - **In front, the pad looks reliable:** 4 runs of 4, against 2 of 6 for keyboard input (§1.7).
>   Four runs are not a rate.

**What the window showed about the tools.**
- **The motion check under-reads in dense foliage.** P4 and P5 walked by eye but scored 1.99 and
  1.92.
  - **The cause.** The change between consecutive frames at neutral stick rose from about 10 in P2
    to 17–23 in P5, as the operator walked into ferns right by the camera. Their sway counts as
    still change.
  - **The cost.** As §1.7 expected, a false "did not move" costs a rerun, not a wrong verdict.
  - **For `kilt-motion`,** stand on open ground, or make the check sturdier (a median, or a centre
    crop).
- **PrintWindow is slower with GRB in front.** Grabs took 300–1200 ms, against about 250 ms in the
  background.

**Oddities, unexplained.**
- **In P4,** GRB was not the foreground window for frames 8–14 (5.5–7.7 s into the run), with nobody
  at the keys. Then it came back on its own. What took the foreground wasn't logged.
- **In P2,** the script's first foreground check read "not in front" about 0.3 s after the wait had
  seen GRB in front for 2 s. It didn't recur in P3–P5.

**Not run:** the cursor test for keyboard input (W with the cursor inside the picture against on
another monitor). The maintainer skipped it.

**For the harness.** The pad gives no input without focus.
- **The next idea** (untested, a new experiment for a granted window): post a fake activation
  (`WM_ACTIVATEAPP`/`WM_ACTIVATE`) to GRB's window, so that it keeps reading XInput from behind.
- **In front, it works,** so layer 1 asked for it as an option: §1.9.

### 1.9 `run --script kilt-motion --input pad`

Layer 1 drafted a pad version of S1a (`tools/harness/s1a-pad.run.json` on `test-harness`). It is an
option, not the default, and its drive step is this command.

- **The sequence** is `KILT_MOTION_PAD`:
  - The phases are `stand`, `walk`, `stop`, `sprint`, `settle`, `turn` and `settle2`, the same names
    as the keyboard version. Layer 1 judges the still phases among them.
  - `walk` holds the left stick full forward for 2 s.
  - `sprint` was, until §1.13, the stick forward with `LS` (the stick click) held, both from a
    standstill. That didn't sprint (§1.12). Since §1.13 it is a chain: the stick forward, then `LS`
    pressed 0.6 s into the move and held with the stick to 3 s.
  - `turn` holds the right stick at 20000, 0.8 s each way.
- **New `pad:` tokens.** `pad:ls=0,32767:2000` holds the left stick forward for 2 s, then sends
  neutral. Since §1.13, segments joined by `/` form a chain with no neutral between them.
  - The parts, joined by `+`: the sticks `ls=X,Y` and `rs=X,Y`; the triggers `lt=N` and `rt=N`; and
    the buttons by name.
  - **Refused (exit 2):** `GUIDE`, which opens Steam's overlay or the Game Bar, and out-of-range
    values.
  - **No mixing.** A sequence is either keys and mouse or pad, never both (exit 2).
- **The order of a run:**
  1. Arm the guard.
  2. Wait for GRB in front, then quiet (unchanged).
  3. Plug the pad, which settles to a verified neutral.
  4. Put its XInput slot in the guard's `own_pads`.
  5. Run the sequence.
  6. Unplug.
- **Every report is checked.** Each deflection is checked like a key-down: halt, guard, deadline and
  GRB in front. So a focus loss stops the run with `focus_lost`, and the phases reached so far stay
  in the JSON.
- **Back to neutral.** Neutral follows every hold, and any abort ends at neutral. The unplug comes
  last, and the driver unplugs on a kill too.
- **The guard still trips** on the keyboard, the mouse and any other pad. It skips only our own slot.
- **The motion check skips the bottom fifth of the picture.** That strip holds GRB's "Input device
  connected." toast and the "Controller Connected" box.
- **The JSON adds:**
  - `input` (`keys` or `pad`);
  - `pad_index` and `pad_unplugged`;
  - a `pad` step with `index` and `plug_ms`.
- **Errors.**
  - An unknown `--input` value, or `--input pad` with another script, is exit 2 before anything is
    written.
  - No ViGEm bus, or a pad that won't plug, is exit 4 `pad_unavailable`, with nothing sent.

> **Verified (offline, selftest):**
> - the token grammar and its refusals, and the keys/pad split;
> - the phase names match the keyboard sequence;
> - the guard ignores our own slot moving and trips on another pad's;
> - with a stand-in pad, every report is followed by neutral, and a deadline abort mid-hold ends at
>   neutral.
>
> Also verified from the command line: an unknown `--input` value, and `--input pad` with `quit`,
> both exit 2 with nothing written.

> **Verified (live, SylDesk, 2026-12-03 15:34, run A1, GRB pid 50792 in front):** the whole command
> ran on GRB.
> - **All seven phases ran:** stand 3.23 s, walk 2.18, stop 2.02, sprint 3.04, settle 3.51, turn 1.70,
>   settle2 2.01.
> - **The pad** plugged in 71 ms and was unplugged at the end (`pad_unplugged: true`, XInput slots
>   empty).
> - **The guard** didn't trip.
> - **The exit was 1 `did_not_arrive`** (ratio 1.84).
>
> **Why it read "did not move" (verified from the frames):**
> - **It was night in-game.** The frames are nearly black, so standing changed the picture by 3.64
>   and moving only by 6.71.
> - **The operator moved.** The hub's eye on frames 0020 and 0100: the scene changes, and the
>   minimap's waypoint marker moves from beside the arrow to behind it.
> - **The turn wasn't filmed.** That was a bug in `ops_ms()`, which didn't count pad holds, so the
>   burst budgeted about 10.5 s of frames and stopped mid-sprint. It is fixed in the commit after
>   `050fa24`: the pad sequence now counts as 17.3 s (keys: 17.0 s), and the selftest checks it.
>
> **Inferred (at the time):** the motion check can't judge a night scene. It works on pixel
> differences, and in the dark those stay small whatever happens. A false `did_not_arrive` costs a
> rerun, as before. For the kilt test, run in daylight.
>
> **Since §1.11** the check removes brightness first, and reads these same frames as moved (4.21).
> The hem metric (§4) still needs light.

> **Not yet verified:**
> - **A judged pad run.** That means daylight, with the turn on film. (Daylight and the turn: done,
>   §1.12. A hem verdict still needs a baseline.)
> - **Sprint on the stick click** (inferred from common controller layouts; §1.12: as sent, it
>   didn't sprint). The night frames can't
>   show it.
> - ~~**Whether the bottom-fifth crop** keeps the foliage problem in check.~~ Foliage is handled by the
>   coarse fingerprint of §1.11; the crop is only for the toasts.

> **As the hub relayed it (S1a, 2026-12-03, self-paced, no pad or input):**
> - The kilt hung normally with S1 in: memprobe ratio 0.953.
> - The launch watch never reached `world?`, because GRB's open world kept streaming reads. A pad run
>   (`s1a-pad`) gated on `world?` would never have started its drive. That gate is layer 1's, and the
>   integrator has the bug. Nothing in `grb_drive.py` changes.
>
> **Inferred, not built:** a frame-based gate could stand in. `where` (§3) scores a frame against
> reference screens, and the calibration run is to collect `world`, `menu` and `loading`
> references. It is untested on GRB's real screens.

### 1.10 Background input through a fake activation (live, 2026-12-03 15:37)

The pad works only with GRB in front (§1.8). The idea was to tell GRB's window it was active
without moving the focus, so that it would keep reading the pad from behind.

**The setup.**
- The hub granted the window, with a stop rule: the run stops at once and lets go if GRB clips the
  cursor or takes the foreground.
- GRB stayed in the background. The maintainer kept the Claude app in front, and kept Vintage Story,
  which was also running, out of the front.
- A scratch script posted `WM_ACTIVATEAPP(TRUE)` and `WM_ACTIVATE(WA_ACTIVE)` to GRB's window.
- Then the pad ran stand 1.5 s, the left stick forward for 2 s, and stop 1.5 s.
- At the end, the script posted the deactivation and unplugged the pad.
- PrintWindow took the frames, about every 250 ms.

> **Verified (live, SylDesk):**
>
> | Run | Posts | Walk ratio | Cursor clip | GRB in front | GRB's "Input device connected." toast |
> | --- | ---: | ---: | --- | --- | --- |
> | P1 (§1.8, no activation) | 0 | 1.1 | not checked | no | in 0 of 32 frames |
> | B1 | 1 | 0.39 | the whole virtual screen, on all 21 checks | 0 of 21 checks | in 11 of 20 frames, from about 0.75 s after the first stick input |
> | B2 | 9 (one every 0.5 s) | 0.42 | the whole virtual screen, on all 21 checks | 0 of 21 checks | the same: from frame 8–9, about 0.5–0.75 s after the first stick input |
> | B3 (15:41), B2 plus `WM_NCACTIVATE(TRUE)` and `WM_SETFOCUS` | 9 | 22.62 raw: a lightning flash. Without it, ~1 | the whole virtual screen, on all 29 checks | 0 of 29 checks | yes, during the walk (by frame 15; frames 12–14 are washed out by the flash) |
>
> **B3 in detail.**
> - **The messages.** It posts them in the order of a real activation: `WM_ACTIVATEAPP`,
>   `WM_NCACTIVATE`, `WM_ACTIVATE`, `WM_SETFOCUS`. The release is `WM_KILLFOCUS`,
>   `WM_NCACTIVATE(FALSE)`, `WM_ACTIVATE(WA_INACTIVE)`, `WM_ACTIVATEAPP(FALSE)`.
> - **A gate.** A focus message might make GRB read the keyboard, so B3 starts only after 3 s with no
>   keyboard or mouse input.
> - **The flash.** Frames 12–14 have a mean brightness of 56, 43 and 35 against about 2. That is a
>   flash fading over 0.75 s, inferred to be lightning in a night storm. Every other walk and stop
>   frame differs from the last stand frame by 1.0–1.4, as in B1 and B2.
> - **The minimap and a centre crop confirm it.** Each frame was compared with the last stand
>   frame:
>   - In P2, which moved, the minimap changes by about 19 and the centre by about 60, and the change
>     lasts.
>   - In B1 and B2, every frame stays at 1.8–3.2 for the minimap and 0.7 for the centre.
>   - In B3, every frame stays at those levels too, except the flash frames. Those spike, then fall
>     straight back, so nothing persists.
>
>   The hub's eye agrees: the waypoint square holds its place beside the arrow throughout.
> - **A "real input" flag** fired during B3. `GetLastInputInfo` counts any input on the system, so it
>   was either the maintainer's input to the app in front, or Windows counting the pad as activity.
>   The script had no hooks to tell which. Nothing but the posted messages and the pad's reports went
>   to GRB.
> - **A second try** was refused by the gate: the keyboard and mouse never went quiet within 60 s.
>   Nothing was posted.
>
> - **What moved.** By eye, the scene and the minimap stayed the same in B1 and B2.
> - **The toast.** It was measured on every frame: the brightest white pixel in the toast's box. P2
>   (in front) shows it from the first walk frame.
> - **Safety.** The cursor was never clipped, and no release was needed. The pad was unplugged after
>   each run.

> **Inferred:**
> - **GRB notices the pad but doesn't move.** With the fake activation, GRB's input-device layer sees
>   the pad, so the toast appears. Gameplay movement is gated elsewhere, likely on real focus: on
>   `GetForegroundWindow`, or on `WM_SETFOCUS` and keyboard focus.
> - **`WM_NCACTIVATE` and `WM_SETFOCUS` (B3) don't change that.** So movement seems to need the
>   real foreground or the real keyboard focus. The tool will not take either behind the
>   maintainer's back (no `SetFocus`, `AttachThreadInput` or `SetForegroundWindow`).
> - **A flash fools the motion check.** It takes the most a moving frame differs from standing, so a
>   single bright frame reads as motion. A sturdier check would take a median, or normalize
>   brightness first. That's a follow-up, to be re-checked on every recorded burst. (Done: §1.11.)
>
> So background control stays open. In front, the pad works.

### 1.11 A sturdier motion check (offline, 2026-12-03, evening)

The check of §1.7 failed live three ways:
- **Foliage under-read real walks:** P4 at 1.99 and P5 at 1.92 (§1.8).
- **Night under-read a real walk and sprint:** A1 at 1.84 (§1.9).
- **A lightning flash read as motion:** B3 of §1.10 at 22.62.

All three come from how it measured. It took the maximum, it worked on raw pixel levels, and it compared fine-grained pixels.

**What `motion_sample` and `motion_check` do now** (`tools/grb_drive.py`):
- **The fingerprint.** Each frame is divided into square cells, 32 across (about 25 px at half size).
  The fingerprint is green's mean in each cell, z-scored over the frame (mean 0, spread 1):
  - Cells that size average out swaying grass.
  - The z-score removes brightness and contrast, so night, dusk and a flash that only brightens the
    picture don't count as motion.
  - What's left is the picture's layout, which a walk or a camera turn moves.
- **The distance.** 1 − r, where r is the Pearson correlation of two fingerprints. 0 means the same
  layout, about 1 an unrelated one.
- **The levels.** The reference is the stand phase's medoid: the stand frame most like the others,
  so a flash in a few stand frames can't be the reference.
  - `still_change` is the median stand frame's distance from it.
  - `moving_change` is the median walk, sprint or turn frame's distance from it.
  - They are medians, not maxima. A flash covers a few frames; a walk covers most of them.
  - The moving phases are the hem metric's set: walk, sprint and turn, plus `move` and `run` in a
    custom `--sequence`. It always was at run time: a later alias overrode the check's own tuple,
    and is now gone.
- **The rule.** It is unchanged: `ratio = moving_change / max(still_change, 0.04)`, and the run counts
  as moved at `--min-motion` (default 2.0) or more. The floor of 0.04 is in the new units. In a calm
  scene it sets the bar at 0.08: the median moving frame must lose 8 % of its correlation with
  standing.
- **Flat frames.** A frame whose cells spread less than 0.5 green levels (black, or a fade) is left
  out. If fewer than 3 stand frames or no moving frames are left, the check fails closed: `moved`
  false, `ratio` null, and exit 1 `did_not_arrive`. The reason then says the frames can't show
  whether anything moved, not that GRB ignored the input.
- **The JSON.** The `moved` step keeps its keys: `ratio`, `min_ratio`, `still_change`,
  `moving_change`, `still_frames` and `moving_frames`. It adds three:
  - `flat_frames`;
  - `by_phase`, each moving phase's own median as a ratio;
  - `why`, the line the abort reason quotes.

  `still_change` and `moving_change` are now in 1 − r, not pixel levels. The exit codes and abort kinds
  are unchanged.
- **The cost.** 2–5 ms a frame, so under 0.6 s for a 113-frame run.

**How it was chosen.** Nine fingerprints × five ways to take the levels were scored on every
recorded run. The scoring used scratch scripts that are not in the repo.
- With today's check, runs that moved and runs that didn't overlapped: moved down to 1.84, not-moved
  up to 22.62.
- This version gave the widest gap: moved 16.2 and up, not-moved 1.6 and below, before the floor
  was tuned.
- Fingerprints of raw pixel levels never got past a gap of ×1.4.

> **Verified (offline, on the live frames; the tool's own code):** every recorded run, as the eye
> called it.
>
> | Run | What happened (by eye) | Old check | New check | New, by phase |
> | --- | --- | ---: | ---: | --- |
> | C1b (§1.7) | keys ignored | 1.32 | 0.55 | walk 0.45, sprint 0.43, turn 0.97 |
> | B3 (§5) | keys ignored | 1.48 | 0.38 | |
> | B6 (§5) | keys posted to the background, ignored | 1.33 | 0.33 | |
> | B4 (§5) | walked | 2.61 | 11.35 | |
> | B5 (§5) | walked | 4.97 | 7.73 | |
> | P1 (§1.8) | pad, GRB in the background, nothing | 1.12 | 0.66 | |
> | P2 | pad, walked and turned | 5.13 | 16.47 | walk 9.47, turn 18.56 |
> | P3 | pad, walked and turned | no call (2 stand frames) | 13.53 | its plugged frames counted as stand |
> | P4 | pad, walked and turned, ferns | 2.75 (walk alone 1.99 live) | 7.20 | walk 4.09, turn 8.02 |
> | P5 | pad, walked and turned, ferns | 2.39 (walk alone 1.92 live) | 12.82 | walk 10.1, turn 16.28 |
> | B1 of §1.10 | fake activation, toast only | 0.39 | 0.03 | |
> | B2 of §1.10 | the same, reposted | 0.42 | 0.08 | |
> | B3 of §1.10 | the same plus focus messages, lightning | **22.62** | 0.07 | |
> | A1 (§1.9) | pad, walked and sprinted, night | **1.84** | 4.21 | walk 1.17, sprint 5.77 |
>
> - **As recorded:** not-moved up to 0.66, moved from 4.21. The old check's P runs are measured over
>   walk and turn together, with the bottom-fifth crop, so its walk-alone numbers differ from §1.8's
>   live ones.
> - **Under made-up stress, every run against its true answer:**
>   - **Night:** every byte divided by 10.
>   - **A day flash:** each byte `2v + 80`, clipped, on 3 frames in a row, or on 40 % of the moving
>     frames.
>   - **Night lightning:** the night version, with 3 moving frames lit back to the recorded ones.
>   - **A stand flash:** on the last 30 % of the stand frames.
>
>   No miss. Not-moved runs read up to 0.95 (C1b, flashes on 40 %), and moved runs read from 4.18
>   (A1, the same).
> - **Where it breaks:** a flash on 60 % of the moving frames makes P1 read 2.38, a false `moved`.
>   A median can't see through a flash that covers most of the moving frames.
> - **End to end:** `cmd_run` replays, with GRB, the grabber, the guard and the pad stubbed:
>   - C1b exits 1 `did_not_arrive` (0.55) with all 7 phases, also at night;
>   - with `--min-motion 0` it exits 0;
>   - A1 exits 0 with `moved` (4.21, or 4.23 at night);
>   - A1 blacked out exits 1 `did_not_arrive`, "85 of 85 stand and moving frames are flat".
> - **The selftest** (22 + 1 skip, 8 runs of 8 clean) now has synthetic scenes for each failure. On
>   those scenes the old check fails 3 of 6:
>   - a flash on two idle walk frames read 40.79, a false `moved`;
>   - a flash on a stand frame hid a real walk (1.00);
>   - a walk at night read 1.07.
>
>   The new check gets all six right.
> - **A1's walk was real and ramped.** Against the stand medoid:
>   - The picture starts to drift 0.5 s after the stick goes forward (frame 37, 3.78 s; input at 3.27 s).
>   - It climbs to 0.14 by the end of the walk and holds at 0.15–0.16 through the stop.
>   - It rises through the sprint to 0.31.
>
>   Half of the 2 s walk is that ramp, so walk alone reads 1.17. The call over walk, sprint and turn
>   together is the gate; `by_phase` is a diagnostic.

> **Inferred, not verified:**
> - **Pitch dark.** The §1.10 runs had a mean brightness of about 2: the fingerprint there is mostly
>   the HUD. Whether a real walk in that dark reads as moved is untested. If not, it's a false
>   `did_not_arrive`, the safe direction. A1, dark but not black, reads fine.
> - **A storm** whose flashes cover half the moving frames or more would read as `moved`.
> - **A custom `--sequence` with only a short walk** may under-read at night, as A1's walk phase
>   alone does.
> - **A fade or a loading screen** in the moving phases, with something animated on it, could read
>   as motion, as with the old check. Not seen live.
> - **The tuning.** The floor (0.04) and the line (2.0) are fitted on 14 runs at a handful of spots
>   on SylDesk. In calm scenes the bar sits at 0.08: between the not-moved runs' highest median
>   under stress (0.035) and A1's 0.17.
> - **The bottom-fifth crop** still applies to pad runs. Foliage no longer needs it.

### 1.12 A daylight pad window (live, 2026-12-03, 16:57–16:59)

**The setup.**
- The maintainer asked for the window, and the hub granted it: up to 3 runs of
  `run --script kilt-motion --input pad`, with no keys or mouse, nothing written to the install or
  the saves, and no quit. The install was vanilla.
- The maintainer launched GRB (pid 49816) for the window, and stood in daylight in a forest clearing
  with ferns, in third person.
- The tools matched main at `481411d`. `grb_drive_pad.py probe` found the bus, with no XInput slot
  in use.
- Each run waited for GRB to be in front (1.5 s for D1, 5 s for D2 and D3), then ran the 17.3 s
  sequence with frames every 100 ms. Run folders: `live-pad-day\D1..D3` in the hub's notes folder
  (outside the repo).

> **Verified (live, SylDesk):**
>
> | Run | Exit | Ratio | by_phase | Phases (s) | Frames | Pad |
> | --- | --- | ---: | --- | --- | ---: | --- |
> | D1 | 0, `moved` | 5.72 | walk 1.63, sprint 8.37, turn 6.24 | 3.01 / 2.17 / 2.13 / 3.27 / 3.53 / 2.07 / 2.03 | 180 | plugged in 124 ms, unplugged |
> | D2 | 0, `moved` | 3.92 | walk 1.07, sprint 4.03, turn 8.04 | 3.01 / 2.08 / 2.06 / 3.07 / 3.51 / 1.83 / 2.01 | 180 | 65 ms, unplugged |
> | D3 | 0, `moved` | 9.51 | walk 2.35, sprint 10.15, turn 14.25 | 3.01 / 2.04 / 2.02 / 3.04 / 3.51 / 1.72 / 2.00 | 180 | 138 ms, unplugged |
>
> - **All three runs moved, by §1.11's check and by eye.** It is the first live use of that check.
> - **Every run filmed its turn.** The `ops_ms` fix holds.
> - **The guard never tripped,** and no XInput slot was in use afterwards. GRB was left running.
> - **The picture starts to drift 414–478 ms after the stick goes forward** (A1 at night: 847 ms).
>   The tool's fingerprint, compared with the frame 0.5 s earlier, measures it.
> - **The operator was crouched** in every stand frame, and again after the turn (D1 frames 0028,
>   0150–0179; D3 0029, 0144–0172, by eye). So "stand" was a crouch, and "walk" a crouched walk.
> - **Sprint on LS did not happen.** The minimap scrolls under a fixed arrow at a fixed scale, so its
>   shift is ground speed. A 56×56 patch was matched between frames 1 s apart. In px/s:
>
>   | Run | Stand | Walk | Stop | Sprint | Settle | Sprint ÷ walk |
>   | --- | ---: | ---: | ---: | ---: | ---: | ---: |
>   | D1 | 0.04 | 2.2 | 0.04 | 1.83 | 0.01 | 0.83 |
>   | D2 | 0.02 | 2.3 | 0.04 | 2.26 | 0.06 | 0.98 |
>
>   Stand, stop and settle read about 0, which checks the method. D3's matches are poor: ferns show
>   through the semi-transparent minimap. The "sprint" moved at the walk's crouched pace, and the
>   operator stayed crouched.
> - **Why walk alone reads low** (1.07–2.35): the 0.4–0.5 s start-up, and a crouched pace. The whole
>   run's call, with sprint and turn, is what decides `moved`.

> **Inferred, not verified:**
> - **Why LS didn't sprint.** GRB may want the click while the operator is already moving, or a click
>   (a press and release) rather than a hold. Or crouch blocks it. `KILT_MOTION_PAD` sends the stick
>   and LS in the same report, from a standstill, and holds both for 3 s.
> - **What a fix needs.** "Stick held, then a click" can't be written today: each `pad:` token ends in
>   a neutral report, which would stop the operator between tokens. That needs a way to chain
>   reports without the neutral gap, then a live window to check it. The chain is built in §1.13.
> - **For the hem calibration:** a crouch changes how the kilt hangs. The calibration run should
>   start with the operator standing, which today the maintainer has to set before "ready".

### 1.13 Pad chains, and a sprint that clicks while moving (offline, 2026-12-03, evening)

§1.12 showed that `LS` held with the stick, from a standstill, doesn't sprint. To try a click while
the operator is already moving, the tool needed a way to hold the stick across several reports.

- **A chain** is one `pad:` token with segments joined by `/`. Each segment is written like a single
  token (`parts:ms`):
  ```
  pad:ls=0,32767:600/ls=0,32767+LS:150/ls=0,32767:2250
  ```
  - The segments go out one after another, with **no neutral report between them**, so a stick held
    through all of them never lets go. Only the chain's end sends neutral.
  - Each segment's report goes through the same checks as a single token: halt, guard, deadline and
    focus. An abort mid-chain still ends at neutral, and the pad is unplugged as before.
  - The input log has one `pad` line per segment, marked `seg: "2/3"`.
  - **Refused (exit 2):** an empty segment (`pad:A:10/`, `pad:/A`, `pad:A//B`), `GUIDE` in any
    segment, and a chain longer than 60 s in all.
- **Which reading of L3.** Launch-era control lists disagree. Shacknews gives the Xbox left stick
  "Press: Sprint". Gamepressure's Xbox page captions a control "(press 2x) Automatic movement / (hold)
  Sprint", without naming the button in its text. Neither says whether the stick must already be
  moving. Both are from 2019 and **reported**, not checked against today's PC build.
- **The new sprint** in `KILT_MOTION_PAD` (`SPRINT_HOLD`): the stick forward for 0.6 s, then `LS`
  pressed and **held** with the stick to 3 s:
  ```
  pad:ls=0,32767:600/ls=0,32767+LS:2400
  ```
  A hold begins with the press, so it covers both readings. The press falls after the 0.41–0.48 s it
  took the operator to start moving in §1.12. The sprint phase still lasts 3 s, and the whole sequence
  is still 17.3 s of frames.
- **The click reading** (`SPRINT_CLICK`), for a live window through `--sequence`: `LS` pressed for
  150 ms while moving, then the stick alone, `pad:ls=0,32767:600/ls=0,32767+LS:150/ls=0,32767:2250`.

> **Verified (selftest, offline):** a chain sends exactly stick, stick + `LS`, stick, neutral. A
> deadline abort mid-chain ends at neutral, with no neutral before it. All five bad chains above are
> refused. The sprint's shape is checked: 600 ms of stick, then stick + `LS` for 2400 ms; the click
> variant's too. Single `pad:` tokens parse and send as before. 23 checks passed and 1 skipped.

> **Inferred, not verified:** that GRB sprints on either. It needs a live window: daylight, open
> ground, the operator **standing** before "ready" (a crouch may block the sprint, §1.12). The
> minimap speed method of §1.12 then tells a sprint from a walk. If
> neither the hold nor the click sprints standing up, GRB may use a different control on this pad.

### 1.14 A known start before driving: `run --script prepare --input pad` (offline, 2026-12-03, evening)

§1.12's three runs started crouched, and nobody noticed until the frames were read by eye. The hem
calibration needs the operator standing, in third person, with the camera behind them, ideally in
daylight. `prepare` runs before any motion. It checks each of those, sets what it can, and reports
each item in the run JSON's `prepare`, as `{"status", "value", "how"}`. An item it can't establish
stops the run (exit 1) with the reason. The pad then goes neutral and unplugs, as on every exit.

| Item | How | Status | Stops with |
| --- | --- | --- | --- |
| in the world | §3.1's minimap detector, on a fresh frame before the first move and before each move, and on the newest captured frame (≤ 0.35 s old) right before **every** B goes down (B on a menu goes back; on the connecting dialog it cancels) | observed | `not_in_world`, nothing pressed |
| HUD | the minimap is drawn; kept on (see below) | observed | — |
| light | the picture's bright tail: the 90th-percentile luma over the top 4/5, the minimap's corner left out. Day ≥ 80, night < 30, dusk between. Recorded runs: day 97–195, night 1–17. The median can't say: jungle shade is dark at noon (D1's median was 21.6 in full daylight) | observed if day, else flagged | `not_day`, only with `--need-day` |
| GRB acts on the pad | a 0.9 s walk forward. §1.11's fingerprint check compares frames from 0.5 s after the stick goes forward with the stand frames before it | observed | `did_not_arrive` |
| camera behind | the same walk: GRB turns the operator to face where the camera looks | set | — |
| standing | toggle and watch, below | observed (2 presses), or set (3–4) | `stance_unclear` |
| third person | the operator's body moved with each press, in the spot where the third-person operator stands | observed with the stance | (as the stance) |

**Stance from one frame is shaky, so `prepare` doesn't try.** By eye on S1a's and D1–D3's frames,
the head sits at 0.32–0.37 of the picture's height when standing and 0.42–0.44 when crouched. But
nothing in a single frame finds the head reliably: foliage, the camera's pitch and the shoulder swap
all move it. Instead, `prepare` presses crouch and watches what happens. If layer 3 finds a stance
field in memory, that is a better source, and the hub can broker it.

**Toggle and watch.**
- **The press.** B for 150 ms. The 2019 control lists give B "Press: Crouch; Hold: Prone"
  (**reported**). Each press gets 0.5 s of frames before it. After it, frames count from 1.0 s on,
  up to 1.6 s.
- **The measure.**
  - Two patches:
    - **the operator's:** `STANCE_OP`, x 0.31–0.41 and y 0.28–0.72 of the client area, left of centre, where the third-person operator stood in S1a and D1–D3;
    - **the scene's:** `STANCE_BG`, upper right.
  - It reports how far the operator's patch moved vertically, minus how far the scene's moved, as a fraction of the height. + means down.
  - A crouch lowers the head, and the camera's own drop moves the scene up, so both add. A camera pitch moves both patches alike and cancels.
- **The matching.**
  - The cost is the mean green difference, capped at 30. The cap lets the operator, who fills most of
    the patch, outweigh a bright scene behind them.
  - A coarse search on a 3 px grid that goes through 0: ±14 % of the height vertically and ±1.5 % of
    the width sideways. Then a fine search, ±2 px. A tie goes to the smaller shift.
  - Up to 3 before/after pairs, taken from the end, and their median.
  - **Sharpness** is the median cost over the search divided by the best cost. Under 1.3, a fit can't
    say where the patch went: the operator's shift then reads 0, and so does the scene's.
- **The rule.** B toggles between crouch and stand; from prone it goes to a crouch.
  - A press that lowered the operator (≥ +0.03) followed by one that raised them (≤ −0.03) proves
    they now stand.
  - From standing that takes 2 presses (down, up): **observed**. From a crouch, 3 (up, down, up), and
    from prone, 4 (up, up, down, up): **set**.
  - A single "up" can't tell crouch → stand from prone → crouch. That is why a crouch costs one extra
    crouch-and-stand.
  - A press that moves the operator less than 0.03 stops the run: B didn't change the stance (a
    vehicle, water, a menu), or the picture was too soft to match. So does a run with no
    down-then-up after 4 presses.
  - **The down and the up must match** within 1.6×. Stand → crouch and back are about the same size.
    A press GRB took as the prone hold (stand → prone, then prone → crouch) is a big drop and a
    smaller rise, and would leave the operator crouched. That stops the run too.
  - **Both patches moving the same way** (by 2 px or more) reads 0, flagged `same_way`. That is the
    camera, not the operator. With no operator in the patch (a shoulder swap, a first-person view),
    a crouch lowers the camera, near ground outruns far scene, and the crouch would read as a rise.
    Without this, from standing that gave up, down, up → "standing", with the operator left crouched
    (the second reader's case). A real crouch moves the operator down and the scene up.
  - **With only two frame pairs,** the one nearer 0 counts.
- **Time.** ~14 s from standing and ~25 s from prone, saving included. At half size (792×430) a pair
  takes 0.37 s to measure, and a press ~1.1 s. `--deadline-s` (100 s) bounds the whole script, not
  each move.

> **Verified (offline):**
> - **The selftest** checks the light levels, and the rule on seven shift lists.
> - **A fake GRB.** It is 264×144, with a textured scene and an operator whose top sits at 0.33 of
>   the height standing, 0.42 crouched and 0.55 prone. Its camera drops 3–6 px with a crouch. The
>   whole `prepare` script runs against it:
>   - from standing: 2 presses (+0.111, −0.097), **observed**;
>   - from a crouch: 3 presses, **set**;
>   - a B that does nothing: `stance_unclear` after 1 press;
>   - no HUD: `not_in_world` before anything is pressed;
>   - a GRB that ignores the pad: `did_not_arrive` after the walk, with no B sent;
>   - a dialog that hides the HUD between the world check and the press: `not_in_world`, no B sent;
>   - `--deadline-s 1`: `deadline`.
>
>   Every run ended neutral and unplugged, with the guard stopped. A frame shifted up whole (both
>   patches the same way) reads 0, `same_way`. A big drop with a small rise (+0.20, −0.08) stops. 27
>   checks passed and 1 was skipped.
> - **Real frames with no press.** Every pair read `rel` 0.0, at operator sharpness 1.47–1.93:
>   - S1a's world frames, 10 s apart;
>   - D1–D3's stand frames, 1.5 s and 2.4 s apart.
>
>   One pair didn't, before the gate. S1a's first world frame, still brightening after the load, read
>   +0.144 with nobody moving. Its sharpness was 1.19, and the gate turns it to 0.

> **Inferred, needs one live window:**
> - That `STANCE_OP` holds the operator in GRB's default third-person camera.
> - That a real crouch moves the operator past 0.03 at sharpness ≥ 1.3. The fake moved them 0.09; by
>   eye, the two stances' head heights differ by ~0.07–0.10.
> - That B for 150 ms crouches rather than going prone.
> - What fails closed: a camera swapped to the right shoulder (RB) or a first-person view puts no
>   operator in `STANCE_OP`. The camera's own drop then moves both patches the same way, which reads
>   0, so `stance_unclear` (inferred; built from the reviewer's geometry, not seen live).
> - Whether unplugging the pad at the end of `prepare` makes GRB pause ("controller disconnected")
>   before `kilt-motion` plugs its own. D1–D3 plugged and unplugged three times back to back, and each
>   run moved. That is weak evidence against a pause that blocks: the maintainer clicked GRB to the
>   front before D2 and D3, and a click may also dismiss one. One live look settles it.
> - **The calibration** takes about a minute of a window, using the `stance_presses` in the JSON (`rel` and `op_sharp` for each press) and the frames under `D/prepare/stance*`:
>   1. The maintainer stands the operator in daylight, in third person.
>   2. One `run --script prepare --input pad`.
>   3. Once more, starting crouched.

**HUD: kept on, against the roadmap's "HUD off".** The minimap is our only evidence that GRB is in
the world and not on a menu. It is checked before every press, because B is "back" everywhere else.
The minimap's ground speed is also how a sprint is told from a walk (§1.12). And `kilt-motion`'s
motion check already skips the bottom fifth of the picture.

If the hem metric needs a clean picture, the HUD can go off **after** `prepare`. That is a menu
path, though. GRB has no single HUD key on the pad that we know of, so it needs its screens
captured first.

### 1.15 The record window: pad buttons, Steam Input, and the first sprint (live, 2026-12-04, 04:28–05:13)

SylDesk, vanilla install (S1 taken out; check end passed at 04:23). The window was granted by the
hub with the maintainer's "Yes, all of that", "open it now", "take focus", "try R3" and "just run
the sprint". Daylight, rain, jungle. GRB pid 22056, then 26080 after a restart. Every run unplugged
the pad at its end, and nothing was written to the install or the saves.

| Time | Run | Result |
| --- | --- | --- |
| 04:28 | `record --log-input` (§3.2) | Stopped by its STOP file, exit 0: 264 frames over 172 s, 6 keys and 6 clicks kept, hooks never lost. The world was detected from +130.1 s, but another app came to the front at +133.1 s, 0.9 s before the 3 s hold |
| 04:32 | `prepare` | Exit 5 `not_in_front`: the maintainer was away from GRB and nothing came forward. Nothing sent |
| 04:34 | `prepare --take-focus` | Exit 1 at the walk check (0.13). The 0.9 s walk went out before GRB took the new pad: its "Input device connected." toast came ~1.8 s in. Fixed by a 3 s stand (`d5b3df4`) |
| 04:38 | the same, 3 s stand | Exit 1 at the walk check (1.98 < 2.0), a false negative: both toasts came during the stand, the prompt switched to the pad's glyph, and she walked. Fixed by a 2 s walk (`7cb7859`) and a walk line of 1.2 (`be64605`) |
| 04:42 | the same | The walk passed (6.14). Then **B didn't change the stance** (+0.002), `stance_unclear` |
| 04:50 | START probe: START ×2 | **Nothing.** The minimap held in all 92 frames; GRB had taken the pad |
| 04:56 | the same, Steam Input off (no restart) | Exit 5: the maintainer was busy in Steam, and take-focus only checked idleness at its start. Fixed in `84cec5a` |
| 04:58 | the same | Nothing, but GRB never took the pad (no toast of its own): turning Steam Input off live cut GRB off from it |
| 05:05 | restarted GRB (26080), Steam Input off: walk 0.8 s, START ×2 | She walked. **START 1: nothing. START 2: the Loadout menu opened** |
| 05:07 | B ×2 | **B 1 closed the menu** (the minimap is back ~0.6 s later). B 2, in the world: no stance change (0.0) |
| 05:10 | `prepare --stance-button RS` | The walk passed (5.21). R3: no stance change, and nothing else visible either |
| 05:12 | `kilt-motion --input pad` (the sprint hold) | Exit 0, `moved` 8.31. **She sprinted**: sprint ÷ walk 1.69 on the minimap (§1.12's speedometer) |

> **Verified (live):**
> - **With Steam Input on, no pad button reached GRB:** B in the world, then START twice. That
>   covers D1–D3's LS too, which didn't sprint (§1.12): every button we have sent (B, START ×2, LS)
>   was eaten, while sticks passed every time.
> - **With Steam Input off for GRB, and GRB restarted, buttons arrive.** START opened the Loadout
>   menu and B closed it. The setting is Steam > GRB > Properties > Controller. Globally, Steam
>   Input is on for Xbox pads (`SteamController_XBoxSupport=1`, the hub's read of
>   `localconfig.vdf`), and GRB had no per-game override until the maintainer set one.
> - **Changing that setting while GRB runs is worse than either:** GRB stopped seeing a newly
>   plugged pad at all (no toast).
> - **The held LS sprints** (`SPRINT_HOLD`) with Steam Input off. Speed on the minimap: walk
>   2.49 px/s, sprint 4.22 px/s, ratio 1.69, against 0.83–0.98 in D1/D2 (Steam Input on). By eye
>   the sprint frames show a running gait, the rifle low, and the sprint camera: pulled in, with
>   motion blur at the edges. She started kneeling, so the walk is a crouched walk.
> - **GRB takes a new pad ~2 s after the plug** (its toast and Steam's). A walk before then is lost.
>   Both scripts now stand 3 s first.
> - **GRB did not pause on any unplug:** each next run found the HUD.

> - **A sprint stands her up, and she stays standing at rest** (run 1's own frames, checked offline
>   after the window).
>   - Frame 80, the stop after the crouched walk: she kneels.
>   - Frames 120 (0.6 s after the sprint ends), 147 (the end of the 3.5 s settle) and 179 (after the
>     camera swing, the run's end): she stands upright, with the kilt hanging full length.
>
>   So the kneel at every earlier stop was the crouch: the same stop after a sprint is upright.

> **Not established:**
> - **Which button changes the stance.** In the world, neither B (twice) nor R3 changed it, and R3
>   did nothing visible at all. GRB's bindings aren't readable on disk (`DefaultBindings.map` is a
>   device map), so it waits for the maintainer to read Settings > Controls > Controller.
> - **A sprint as `prepare`'s "stand up".** Built since, as the default route (§1.16). It is viable
>   on this evidence: the held LS works, and it left her standing. That is one sample, from a crouch, on open ground.
>   - Inferred: from prone and from standing it also ends standing.
>   - Inferred: a ~1 s LS hold is enough. Run 1 held it 2.4 s.
>   - A sprint moves her several metres, so it needs open ground ahead.
>   - It can be confirmed in the frames by the minimap's speed (sprint ÷ walk), with no crouch button
>     needed.
> - **Why START 1 was lost at 05:05** while START 2 worked. At 05:07, the first button after the
>   plug (B 1) worked, so it isn't a rule.

**What changed in the tool, all in this window** (selftest `--no-window` after each: 28, then 29
passed, and 1 skipped):
- `d5b3df4`, `7cb7859`, `be64605`: prepare stands 3 s, walks 2 s, scores the walk against 1.2, and
  saves each burst's frame times (`frames.json`).
- `6aa02fd`: the pad selftest reads buttons back through XInput (A+B+START+LS = 0x3050). It skips
  that part while GRB runs, and has not run yet.
- `bc7b197`: `--pad-repeat-ms` (default 16). A held segment resends its report every 16 ms, like a
  real pad; 0 keeps one report per segment. Every run in this window used one report per segment
  (from 04:56 on through `--pad-repeat-ms 0`), so the resend mode is still untested live.
- `84cec5a`: `--take-focus` watches for 2 s of idle through the whole wait, not only at its start.
- `a20c0ed`: `--stance-button` (default B).

### 1.16 `prepare` stands her up with a sprint (offline, 2026-12-04, after the window)

The window found no pad button that changes the stance, but it did show that a held sprint stands the
operator up for good (§1.15). So `prepare` now has two routes to "standing":

```
run --script prepare --input pad ... [--stand-by sprint|crouch] [--stance-button B]
```

- **`--stand-by sprint`, the default.**
  - After the walk, `kilt-motion`'s held sprint: the stick, then LS held from 0.6 s to 3 s
    (`SPRINT_HOLD`, the variant that sprinted live). Then a 2.5 s stop. The burst is saved under
    `D/prepare/sprint`, and LS goes past the same world check as any press.
  - The minimap's ground speed is measured over the sprint and over the walk:
    - pairs of frames 1 s apart, starting every 250 ms;
    - for the walk, from 0.7 s in (GRB takes ~0.45 s to start);
    - for the sprint, from 1 s in (LS goes down at 0.6 s).
  - If the sprint covered ground at least **1.25×** as fast as the walk, the stance is set to
    standing. The JSON's `stand_sprint` holds both speeds and the ratio.
  - Otherwise the run stops `stance_unclear`, and the reason names Steam Input, the likely cause.
  - Third person is flagged, not checked, on this route. It takes ~13 s.
- **`--stand-by crouch`:** the toggle-and-watch of §1.14, with `--stance-button`. It is kept for when
  GRB's crouch button is known.

**The speedometer** is now `ground_speed()` and `minimap_shift()` in the tool, ported from §1.12's
script.
- Its patch, its search and its arrow mask are fractions of the minimap's radius, taken from the
  detector's geometry. At half size on SylDesk they come to §1.12's 28, 16 and 9 px.
- The patch is centred on the detector's fitted centre, (662, 326), one pixel from the script's.

> **Verified (offline, on the recorded runs):**
>
> | Run | LS | Walk px/s | Sprint px/s | Sprint ÷ walk |
> | --- | --- | ---: | ---: | ---: |
> | D1 (2026-12-03, Steam Input on) | ignored | 2.15 | 1.85 | 0.86 |
> | D2 | ignored | 2.31 | 2.32 | 1.00 |
> | D3 (ferns over the minimap) | ignored | 17.56 | 14.91 | 0.85 |
> | 2026-12-04 05:12 (Steam Input off) | sprinted | 2.69 | 4.24 | 1.58 |
>
> Standing still reads 0.04. 1.25 sits at the middle, as a ratio, of 1.00 and 1.58. D3's speeds are
> wrong (ferns show through the semi-transparent minimap), but its ratio still reads "no sprint".
>
> **Verified (selftest):** a fake GRB now has a minimap of its own, which scrolls 12 px/s walking and
> 20 px/s sprinting. LS while moving stands the operator up. Three cases:
> - from a crouch: the sprint is confirmed, the stance is set, she ends standing, and no crouch press
>   goes out;
> - from prone: the same;
> - a GRB that ignores LS: `stance_unclear` (about 0.97), neutral and unplugged.
>
> Over three runs the fake read walk 11.4–12.2 and sprint 19.6–20.6 px/s. 30 passed, 1 skipped.
>
> Getting there took two fixes to the fake, not to the tool:
> - its map texture was a linear hash, which tiles, and a tiled map can't say how far it moved: a 1 px
>   shift read (−1.6, −5);
> - its map moved in whole pixels, so a walk read either 10 or 15 px/s.

> **Inferred, until a live run:**
> - that a sprint ends standing from prone and from standing, as it did from a crouch;
> - that sprint ÷ walk stays over 1.25 when she starts standing (then the walk is a standing jog, not
>   a crouched walk);
> - that there is open ground ahead for ~3 s of sprint.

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

> **Verified (live, 2026-12-03, run A):** all three methods read GRB, each five frames at 200 ms,
> half size, with GRB in the background. None was blank, and none repeated a frame: a background GRB
> keeps rendering. PrintWindow is not black on this DX11 window. DXGI reads the screen, so it sees
> GRB only where nothing covers it. BitBlt and PrintWindow read the window itself.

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

### 3.1 Launch to world on the pad (offline, 2026-12-03, evening)

The goal: a run goes from launch to the world with nobody at the machine. Layer 1 launches GRB; this
path takes it from the title to the world on the virtual pad.

**The screens, from S1a's screenshots.** Layer 1's launch watch saved 36 screenshots of the S1a
launch (SylDesk, `D:\GRB_Backups\harness-runs\20261203-155910_S1a\watch\shots`, about one every
10 s). Read by eye, read-only:

> **Verified (S1a screenshots):**
>
> | Shots | Time | Screen |
> | --- | --- | --- |
> | 000–001 | +10 s, +18 s | a 466×310 splash window with the logo (a different window from the game's) |
> | 002–004 | +30 s to +50 s | the title: the logo over a moving map, and "Press [Space] to start". The glyph is the keyboard's Space |
> | 005 | +55 s | a dialog: "CONNECTING… Connecting to Ubisoft servers, please wait…", with "[Esc] CANCEL" |
> | 006–008 | +61 s to +82 s | loading: a hint panel at the bottom left ("GAS FILTERS …", "107/116 ◄ ► BROWSE HINTS"), and a toast "You are now online…" |
> | 009–035 | +93 s on | the world: the operator standing, the HUD minimap at the bottom right |
>
> No main menu was captured between the dialog (+55 s) and loading (+61 s).

> **Inferred:** GRB goes from the dialog straight to loading the last session, with no main menu.
> Whether the maintainer pressed anything in those 6 s wasn't recorded.

**How each screen is recognised** (`tools/paths/grb-screens.json`, built with `ref add --frame` from
the shots above):

| State | Recognised by | Samples |
| --- | --- | ---: |
| `title` | the words "Press" (`0.4577,0.7154,0.0278,0.0279`) and "to start" (`0.5063,0.7166,0.0360,0.0267`), never the key's glyph, which changes with the input device. The logo was tried and dropped: it changes between shots (grey at +30 s, white later), so the shots matched each other at only 0.59–0.86 | 3 |
| `connecting` | the dialog's heading (`0.4545,0.4286,0.0909,0.0337`) and message (`0.3845,0.5076,0.2304,0.0279`) | 1 |
| `loading` | the words BROWSE HINTS (`0.1793,0.8537,0.0619,0.0244`). That strip stays put while the hint above it grows; the counter and the ◄ ► glyphs are left out | 3 |
| `world` | **a detector**, `minimap`, with no samples | — |

**The minimap detector.** GRB's in-world minimap scrolls and turns, so no thumbnail of it holds. Three
things on it don't change:
- **The ring.** At 96 angles, the ring at radius 0.130 × the height, centred at (0.8355, 0.7578), is
  checked for being lighter than a few pixels inside and outside it. The bezel's letters and ticks turn
  with the camera; the ring doesn't.
- **The player arrow.** It is fixed at the centre, pointing up, in a blue the jungle doesn't have.
- **Nothing else in that blue around it.** An annulus from 0.3 to 0.75 of the radius must be nearly
  free of the arrow's blue (≤ 0.05). Added after the second reader's review: fine texture alone
  passes the first two. Random noise read ring 0.48 and arrow 0.18, so it would have been "the world".

All three must pass (ring ≥ 0.40, arrow ≥ 0.02, around ≤ 0.05). The centre and radius were fitted on an
S1a frame and a daylight pad frame, and both fits agreed. In `classify`, the detector's state is only
picked when no reference screen passes. A dialog drawn over the world with the HUD still showing is
the dialog: the ring's score and a reference's corr − mad aren't on one scale, so they aren't ranked
against each other.

> **Verified (offline, recorded frames):**
>
> | Frames | Ring | Arrow | Around |
> | --- | ---: | ---: | ---: |
> | S1a splash, title, connecting, loading (9) | 0.00–0.23 | 0.00 | ≤ 0.012 |
> | world, 10 runs (S1a, D1–D3, A1 at night, P1, P2, P5, B5, C1b) | ≥ 0.49 | ≥ 0.03 | ≤ 0.014 (248 frames, also B1–B6, PB1–PB3, A) |
> | random noise, 3 frames (the reviewer's case) | 0.34–0.51 | 0.13–0.17 | 0.14–0.17 |
>
> **The confusion check.** Every S1a shot was classified, with its own sample left out where it was
> one, plus every 5th frame of the 9 other world runs (224 frames). 0 wrong, 0 ambiguous. Without its
> own sample, the one connecting shot is claimed by no other state, which is all one sample can show.

> **Inferred:** a HUD turned off reads as "not the world", so the path would stop at the end of the
> load. Every recorded run had the HUD on. **Untested:** no recorded frame shows a pause menu, the
> map, or a dialog over the world. If the minimap draws water in the arrow's blue, standing by a lake
> may read as "not the world" (fails closed).

**The path** (`tools/paths/title-to-world-pad.json`), run as
`run --script tools/paths/title-to-world-pad.json --input pad --pid P --run-dir D --granted G`:

| Step | Expects | Presses | Then waits for | Timeout |
| --- | --- | --- | --- | ---: |
| `pass-title` | `title` (up to 180 s for it to show) | wait 1 s, then A for 150 ms; once more if the title is still there | `connecting`, `loading` or `world` | 30 s, 2 retries |
| `connect` | `connecting` (skips itself if already past) | nothing, never B (B would most likely cancel) | `loading` or `world` | 120 s |
| `load` | `loading` | nothing | `world`, 3 polls in a row | 300 s |
| `settle` | `world` | nothing | `world`, 3 polls in a row | 15 s |

- **Anything else is unknown** (a main menu, a news or rewards card, terms, a lost connection, the
  Ubisoft overlay), so the step waiting there times out and the run stops.
- **The stop is closed:** the pad goes neutral and is unplugged, the frame is saved, and the run exits 1
  (`did_not_arrive` or `unknown_screen`).
- **A look right before each press.** The step's screen is classified on a fresh frame right before
  its button goes down, not only when the step starts (A goes out a second after the title is seen).
  If it is no longer the step's screen, nothing is pressed and the run stops `screen_changed`. A
  popup's press gets the same look. Keys and mouse buttons in a key path get it too.
- **The pad** is plugged only after the guard is armed and GRB is in front, as in `kilt-motion`.
- **Every screen the run meets** is saved once, as `seen_NN_<state>.png` (40 at most), unknown ones
  included. One run gathers the reference frames it lacks.
- **Start the path once GRB's main window exists.** The splash before it is another window.
  - **Nothing else gates the start**, no launch phase from layer 1's watch included. Every step reads
    the screen, and the world is the minimap detector. A step whose screen has already passed logs
    "already there" and skips itself.
  - So a path started late presses nothing it shouldn't. That covers a start on the dialog, in
    loading, or in the world after a fast click-through. On 2026-12-04 the maintainer clicked from
    the title to the world so fast that the watch never saw a menu settle.
  - **Too early fails closed, slowly.** `run` aims at the process's biggest visible window. Started
    while only the 466×310 splash is up, it aims at the splash, reads `gone` once the splash closes,
    and stops after the first step's 180 s with nothing pressed. Poll `find` (read-only) until the
    window is the main one (1584×861 on SylDesk).

> **Verified (offline):**
> - **`tools/paths/replay_s1a.py`** plays the path against a fake GRB made of the S1a shots, with a
>   stand-in pad. All 7 cases behave:
>   - *happy*: the pad sends A, then neutral, nothing else;
>   - *a_missed*: A is pressed again, from the title only;
>   - *menu*: an unknown screen after the dialog stops the run at neutral;
>   - *late*: started during loading, the first two steps skip themselves;
>   - *no_title*: it stops before any press;
>   - *on_dialog* (added 12-04): started after the title was clicked past, the title step skips
>     itself, nothing pressed;
>   - *in_world* (added 12-04): started with the world already up, three steps skip themselves and
>     the last confirms the world held, nothing pressed.
>
>   B is never sent.
> - **The selftest** (synthetic, runs anywhere) checks the minimap detector (random noise included), a
>   dialog drawn over the world, a pad path's presses, retry and stop, a screen that changes between
>   the look and the press (no press), the saved screens, and that a pad path refuses keys and a key
>   path refuses `pad:`. 27 passed, 1 skipped (since the review).
> - **The confusion check, rerun with the third cue:** still 0 wrong on S1a and on D1–D3, A1 and C1b.

> **Inferred, for a live window:** that pad A passes the title (it asked for Space; the pad's glyph is
> unseen), and that nothing waits for input between the dialog and loading.

**Screens to capture, in one live window.** One run of the path from a fresh launch saves most of
these by itself (`seen_*`). The maintainer launches, sees GRB's title come up, and steps away.
1. **The title with the pad's glyph** (after the pad is plugged): 2 frames. Do the words still match?
2. **The connecting dialog:** 2–3 more frames (there is 1).
3. **Whatever comes between the dialog and loading, if anything:** a main menu, a character or
   session choice, a news, rewards or "Discover AI Teammates" card, terms after a patch. Each gets a
   frame, and the button that moves past it, read from its own prompts.
4. **Loading with the pad's glyphs:** 2 frames.
5. **The first minute in the world:** any card or toast that needs a button.
6. **Not needed now:** the pause menu, the Customize menus and the quit dialog. `quit` uses
   `WM_CLOSE` (verified, no dialog).

### 3.2 Watching a launch by hand: `record` (offline, 2026-12-04)

The maintainer asked to stop opening GRB and clicking into the world by hand before every run. A
path that does it needs every screen between the Steam launch and the world, and the button that
gets past each one. Only S1a's few screenshots exist. So `record` watches one launch by hand, end
to end, and a path is built from it offline afterwards.

```
python tools/grb_drive.py record --run-dir D --granted G [--log-input] [--max-s 600] [--world-s 3] [--hz 3]
                                 [--stop-file F] [--method auto|dxgi|bitblt] [--scale 1|2|4]
```

**What it does.**
- **It only watches.** It sends no input, opens no window, takes no focus and never touches GRB's
  process. It starts before the launch and needs no GRB to be running.
- **About 3 times a second** it lists the visible top-level windows and the window in front.
  - If a window of GRB (`GRB.exe`, `GRB_vulkan.exe`) or Ubisoft Connect (`upc.exe`,
    `UbisoftConnect.exe`, `UplayWebCore.exe`) is in front, each of their windows is cropped from a
    grab of its monitor and saved at half size. DXGI duplication is used per monitor, and BitBlt if
    DXGI fails, at the start or mid-run.
  - A window's frame is saved only when it differs from that window's last one.
  - Minimised, cloaked and tiny windows (under 64 px either way) are skipped.
- **With any other app in front, nothing is saved.** The index notes only that "other" came to the
  front. Other apps' windows are never grabbed or named, whatever is in front.
- **The crop is what is on screen.** Something drawn over GRB's window (a toast, the Steam overlay)
  is in the crop.
- **It stops by itself:**
  - at the world: GRB's largest window shows the HUD minimap (§3.1's detector) for `--world-s` (3 s)
    in a row;
  - when the stop file appears (`D/STOP` by default; it refuses to start if one is there already);
  - at `--max-s` (600 s);
  - at 4000 frames;
  - on Ctrl+C;
  - after 10 ticks in a row with every grab failing.

  The world stop is record's own reading of GRB's frames, so it needs no launch phase from layer 1.

**What it writes, all under `D/record/`.**
- **`frames/NNNNN_<t>s_<exe>.png`:** one file per saved frame, written as it is taken. No frame is
  held in memory past its tick, under the usual 1.5 GB Job Object cap.
- **`index.jsonl`:**
  - a line for each saved frame: time, file, exe, window handle, title of that GRB or Connect
    window, client rect, and whether it was the window in front;
  - a line for each change of the app in front (`grb.exe`, `ubisoftconnect.exe` or `other`);
  - a line for each failed grab;
  - the `world` line.
- **`input.jsonl`:** only with `--log-input`.
- **`record.json`**, and the same in the JSON on stdout:
  - how it stopped, the duration and the wall-clock anchor;
  - ticks, and ticks with another app in front;
  - frames, and frames skipped as unchanged;
  - when the world was seen;
  - each window met (exe, title, size, first time, frames);
  - the input counts.
- **Exit codes:**
  - 0 at the world or the stop file;
  - 1 for `did_not_arrive` (`--max-s` or 4000 frames), `halted` (Ctrl+C) and `capture_failed`;
  - 4 `guard_failed` if the hooks for `--log-input` couldn't be installed (nothing recorded);
  - 5 without `--granted`.

**`--log-input`: what it keeps, exactly as the maintainer approved it (2026-12-04, through the hub).**
- **Where it comes from:**
  - the guard's own low-level keyboard and mouse hooks, used only to observe;
  - XInput, polled about 60 times a second, for button edges only.
- **Observe-only.** Every hook event is passed on to Windows unchanged (`CallNextHookEx`), and
  nothing is blocked or delayed. With an observer, the guard trips on nothing and keeps no event of
  its own (selftest).
- **When:** only while `record` runs. The hooks are installed after the run directory is checked
  and removed on every way out, Ctrl+C included.
- **Only while GRB's or Connect's window is in front.** Each event carries the window in front at
  its moment. It is kept only if that window belongs to GRB or Ubisoft Connect.
- **Input in another app** leaves one line per tick, `input elsewhere`, with its time and nothing
  else: no key, no button, no position.
- **Keys.** Navigation keys are kept by name: Enter, Esc, Space, Tab, Backspace, the arrows, Home,
  End, PageUp, PageDown, Insert, Delete, Shift, Ctrl, Alt (and left and right), the Windows and Menu
  keys, CapsLock, Pause, PrintScreen, F1–F24.
  - Any other key (a letter, a digit, punctuation, the numpad) is kept only as `char key`, with no
    identity.
  - The redaction happens inside the hook callback, so which character key it was is never stored,
    not even in memory.
  - Down and up are both kept.
- **The mouse.** Clicks (left, right, middle, side) and the wheel (its signed delta) are kept.
  - Their position is kept as a fraction of the window they fall in (`at: [x, y]`), and only if
    that is a GRB or Connect window.
  - Anywhere else it is `outside GRB's and Connect's windows`, with no coordinates.
  - Mouse moves are never observed, so never kept.
- **The pad.** Button edges are kept by name (A, B, X, Y, LB, RB, START, BACK, LS, RS and the
  d-pad), down and up, with the XInput slot. Sticks and triggers are not read.
- **The injected flag.** Each key, click and wheel event says whether Windows marked it as
  injected by software (Steam Input, a remapper) rather than a device.
- **Hooks that go deaf.** If the hook thread dies mid-run, `input.jsonl` says `hooks lost` once,
  from that time. Frames go on.

> **Verified (offline):** the selftest drives `record_loop` with a fake desktop (Steam, Discord,
> Connect, a GRB splash, GRB) on a fake clock, and an input log fed with fake hook events and a fake
> XInput. It checks:
> - frames only of Connect's and GRB's windows, only while one of them is in front;
> - no grab at all of Steam's or Discord's windows;
> - an unchanged frame isn't saved twice;
> - the four stops (world after the HUD is held, `--max-s`, the stop file, every grab failing);
> - Enter kept by name and a letter as `char key`;
> - one `input elsewhere` line, with nothing else from that app;
> - a click's position inside Connect's window, and none for a click outside it;
> - wheel delta 120;
> - pad A down then up;
> - `hooks lost` once;
> - an observing guard, called with made-up events, passes them on, observes the key and the
>   click but not the move, and keeps nothing itself.
>
> 28 passed, 1 skipped.
>
> A read-only look at this desktop (window list, one monitor grab, no pixels kept) listed 12 visible
> windows in 3.7 ms. The DXGI grab of a 1796×1031 monitor took 342 ms the first time, then about
> 8 ms.

> **Live (2026-12-04 04:28, §1.15):** one launch by hand, 172 s, 264 frames: Connect's window (15
> frames, from +21.7 s), GRB's 466×310 splash (1), and GRB's main window (248, from +45.3 s). The
> input log kept 6 keys and 6 clicks, and noted 11 ticks of input elsewhere; the hooks never dropped.
> DXGI grabbed throughout, with no fallback. The minimap detector saw the world from +130.1 s (ring
> 0.60–0.73, arrow ~0.20), but another app came to the front at +133.1 s, 0.9 s before the 3 s hold,
> and the hold resets then. So the hub stopped it with the STOP file. **Open:** let the hold survive
> a switch to another app, or shorten it.

> **Inferred, until the live window** (the first two now answered by the run above):
> - that GRB's splash, Connect's sign-in and the title each get their own window, or come and go in
>   GRB's main one;
> - that DXGI keeps working through GRB's mode switches (BitBlt takes over if not, and
>   `fallbacks` says so);
> - that 3 Hz catches every screen the maintainer pauses on for ~2 s.

**After the recording (offline).** Read `index.jsonl` and `input.jsonl` side by side. For each
screen: its frames, how long it stayed, and what was pressed to leave it. Then:
- add reference screens with `ref add`;
- extend `tools/paths/title-to-world-pad.json` back to the Steam launch, or write a sibling path;
- replay it on the recorded frames, as `replay_s1a.py` does for S1a.

### 3.3 What the recorded launch shows, and the plan for an unattended run (offline, 2026-12-04)

**The goal** (the maintainer's, through the hub): from GRB closed, one command, with no input from
the maintainer, runs these steps and then reports on each:
1. Steam launches GRB.
2. The pad gets through Ubisoft Connect, the title and the menus into the world.
3. `prepare` sets the start.
4. `kilt-motion` runs.
5. GRB quits.

The rules:
- Steam Input stays off for GRB.
- Nothing is injected into the game.
- The guard stays.
- Any login, terms or unknown screen stops the run, which reports why. Credentials are never typed
  and agreements never accepted.

**The recorded launch, 2026-12-04 04:28** (`record --log-input`, read offline; times from the start
of recording):

| Time | Window in front | Screen | Input kept |
| --- | --- | --- | --- |
| 21.7–27.3 s | Ubisoft Connect, 714×454 | its launch splash: GRB's key art, "Synchronizing your Achievements with the cloud", then "…your save games…", a spinner (15 frames) | none |
| 27.3–29.7 s | another app | (not recorded, by design) | — |
| 29.7 s | GRB's splash, 466×310 | the logo | none |
| 45.3 s | GRB's main window, 1584×861 | white | none |
| 49.7–70.7 s | GRB | the title | at 70.5 s a click on the prompt (0.516, 0.592), then Space |
| 71.7–80.7 s | GRB | the connecting dialog over the dimmed title | none |
| 81.0–82.0 s | GRB | **the title again**, with a toast "You are now online. You are connected to Ubisoft servers." It moves on by itself | none |
| 82.3–89.3 s | GRB | loading, then a dark second | none |
| 90.3–112.7 s | GRB | **character select:** the character card, two empty "NEW" slots, Store, Ubisoft Connect, Options, FAQ, Log out, Quit to desktop; news tiles on the right | at 110.9 s a click on the character model (no effect); **at 112.3 s a click on the card (0.209, 0.159)** |
| 113.7–129.7 s | GRB | loading (from 126 s a fade the screens read as unknown) | none |
| 130.1 s | GRB | the world (minimap) | — |

> **Verified (from the record):**
> - **Ubisoft Connect needed no input.** Already signed in, it showed its launch splash for 5.6 s
>   and closed itself, untouched.
> - **GRB shows a character select between two loadings.** S1a's path assumed none. Its shots were
>   seconds apart, so the menu probably fell between them (inferred). The path as it stands would stop there as an
>   unknown screen.
> - **One click on the character card loads the character.** A popup beside the card, showing
>   Select and Delete character, appears on hover (at 111.7 s, before that click). The click on the
>   card was followed by loading within a second.
>
> The card shows the character's name, which is tied to the maintainer's handle. No reference
> screen samples that region, and the name appears in nothing committed.

**Connect: watch only, never click.** Proposed before building:
- **No input of any kind to Ubisoft Connect, ever.**
- A read-only stage (`await-game`) watches from the Steam launch until GRB's main window exists.
  It sends nothing and takes no focus.
- It recognises Connect's launch splash from the record's frames. Any other Connect screen held for
  more than 30 s, or Connect in front for more than 120 s, stops the run (`connect_screen` or
  `connect_stuck`) with the frame. That covers a sign-in, terms, an update and a cloud-save
  conflict: a person decides those.
- It hands the orchestrator GRB's pid and window once the 466×310 splash has given way to the main
  window, so the path never aims at the splash (§3.1).

**Character select: two ways, chosen after one live capture.**
- **(i) One mouse click at the card's fraction (0.209, 0.159).** This is exactly what the record
  shows working.
  - A path step may say `"input": "mouse"` (refused today: a pad path takes only `pad:` tokens).
  - The click goes past the same screen gate as a press. It is a marked SendInput click, so the
    guard knows it as ours.
  - The step then expects loading. The popup's Delete is elsewhere, and only appears on hover.
- **(ii) The pad: A on the focused card.** Where the pad's focus starts on this screen, and which
  button Select and Delete take on the pad, are unseen. So this waits for a frame of the screen in
  pad mode.

I'd build (i) and capture (ii) in the same first window, then keep whichever is unambiguous.

**Milestones.** Each has offline checks first and the smallest live window that proves it. Every
window needs the maintainer's go, and a heads-up to the hub first.

| # | What | Offline | Smallest live window |
| --- | --- | --- | --- |
| M1 | `prepare` stands her up with a sprint (§1.16) | **Done:** `16acb30`, selftest 30 + 1 skip, the speedometer replayed on D1–D3 and 05:12 | ~20 s, GRB in the world and her crouched: one `prepare` |
| M2 | `await-game`: Steam launch to GRB's main window, read-only, Connect watched (above) | a fake desktop in the selftest (Connect's splash, a stuck Connect, a sign-in-sized window, the splash, the main window); a replay of this morning's window timeline | none of its own: it rides along with M3a, read-only. **Live twice, exit 0** (06:41, 07:01) |
| M3 | path v2, title to world on the pad: A at the title (retries only while the title shows), the connecting dialog, loading, character select (i), loading, the world. **A 3 s pad settle after the plug before the first press**, since GRB takes a pad ~2 s after it is plugged (§1.15) | reference screens from the record's frames (title, connecting, loading, character select away from the card, the world); a replay against a fake GRB built from the record's frames (happy path, a lost A, a late start, an unknown popup, a stop at character select); S1a's replay kept | **M3a** (~3 min, mostly waiting): the hub launches; `await-game` and the path run to character select and stop there, saving it in pad mode (no press on it); the maintainer finishes by hand. **M3b** (~3 min): the full path, title to world. **Live in pieces, 07:00–08:10:** pad A at the title, character select read, and one click on the card selects (character select is a click now, below). **M3b live, 08:22–08:24: title to world in one run, exit 0, nobody touching** |
| M4 | `prepare` → `kilt-motion` → `quit`, back to back on the pad (each plugs its own pad and stands 3 s) | all built; check the handoffs and timings in one dry chain | ~1 min, right after M3b reaches the world. **Live twice, all three exit 0** (08:08–08:10; 08:28–08:30 right after M3b) |
| M5 | the integrator's orchestrator: layer 1's launch, then M2–M4, then one report | the interface below | **the done run:** the maintainer says go, and touches nothing until the report |

**The interface the orchestrator needs from layer 2.** Every command prints one contract-v1 JSON
object.

| Step | Command | Exit 0 means | Stops (exit 1) with |
| --- | --- | --- | --- |
| wait for GRB | `await-game --run-dir D --granted G [--max-s 300]` | GRB's main window is up; the JSON has its `pid` and `hwnd` | `connect_screen`, `connect_stuck`, `did_not_arrive` |
| to the world | `run --script tools/paths/launch-to-world-pad.json --input pad --pid P --take-focus ...` | the world is up | `unknown_screen`, `stop_screen`, `screen_changed`, `did_not_arrive`, `click_blocked` |
| start state | `run --script prepare --input pad --pid P --take-focus ...` | in the world, HUD, standing; night flagged | `not_in_world`, `stance_unclear`, `did_not_arrive`, `not_day` with `--need-day` |
| the test | `run --script kilt-motion --input pad --pid P --take-focus ...` | the motion ran; `phases` in the JSON | `did_not_arrive` |
| the end | `run --script quit --pid P ...` | GRB exited | `still_running` |

Preconditions are GRB closed and Steam Input off for GRB. The orchestrator keeps the pid across
steps. Every step unplugs its pad and lets go of everything on any exit.

**M2 and M3, built offline (2026-12-04, after the window).** Both were approved as proposed: Connect
is watch-only, and character select gets (i), the click, until a pad-mode capture shows the pad's
focus.

- **Reference screens now carry their scale.**
  - **The problem:** S1a's set was made on full-size frames from regions as small as one word, and
    the record saves half-size frames. So the record's title read 0.27, not over 0.85.
  - **The fix:** a set keeps its `frame_size`. `classify()` decimates a frame about k times larger by
    k before comparing (`to_ref_scale`, the same `Frame.downscale` that `record` uses), and
    `ref_add()` does the same before adding.
- **A real bug fixed in `compare()`.** A region flat on one side only (a black boot frame against the
  connecting dialog's dark box) matched on its mean level alone: corr 1.0, and a boot frame read
  "connecting". Now only two flat regions can match by level.
- **New screen sets, rebuilt by `tools/paths/build_launch_screens.py` from the record:**
  - `grb-launch-screens.json` has title, connecting and loading (S1a's regions), and **charselect**:
    the static labels Ubisoft Connect, Options and Quit to desktop. No region covers the character
    card, which shows the name. The world uses the minimap detector.
  - `connect-screens.json` has Connect's launch splash: the title bar and GRB's logo, not the
    changing "Synchronizing" line.
- **`await-game` (M2)**, as specified above.
- **Path v2 (M3):**
  - `tools/paths/launch-to-world-pad.json`: A at the title, then the connecting dialog, loading,
    **one click on the card at (0.209, 0.159)**, loading, the world.
  - `tools/paths/launch-to-charselect-pad.json` (M3a): the same up to character select, then it
    stops there with nothing pressed, keeping the screen in pad mode.
  - A path step may say `"input": "mouse"`. It then takes only `click:`, `wait:` and `#phase`; every
    other step of a pad path stays pad-only. The click's button-down goes past the screen gate like a
    press, and it is a marked SendInput click.
  - A pad path waits 3 s after the plug before its first step (`PAD_SETTLE_MS`).

> **Verified (offline):**
> - **The new set reads the record's launch end to end:** title, connecting, the title again,
>   loading, character select, loading, the world.
> - **It reads S1a's full-size shots correctly** through the decimation: title, connecting, loading,
>   the world. That is a cross-scale check.
> - **The Connect set** reads every splash frame (23.0–27.0 s) as the splash, and no GRB frame as
>   it.
> - **`await-game`'s selftest** (a fake desktop on a fake clock) covers six cases:
>   - a launch;
>   - a Connect screen that isn't the splash (`connect_screen`);
>   - Connect stuck on its splash (`connect_stuck`);
>   - a launcher window left open before the start, which is ignored;
>   - nothing arriving (`did_not_arrive`);
>   - GRB's splash alone, which is never handed over.
> - **On the record's own window timeline** with its real Connect frames: a half-drawn Connect frame
>   (unknown), the splash, "Connect gone", GRB's splash seen and not handed over, then ready on the
>   main window.
> - **`tools/paths/replay_record.py`** plays a fake GRB made of the record's frames through the real
>   engine, paths and screens. It ran 9 cases of 9 before the review; after it, the 10 cases listed
>   further down pass:
>   - the happy path: one A, one click;
>   - a lost A: A again from the title only;
>   - a lost click: one more click from character select only;
>   - dead clicks: two clicks, then a stop;
>   - a start during loading or at character select: no A;
>   - a start in the world: nothing sent;
>   - an unknown screen in character select's place: a stop, nothing clicked;
>   - M3a: A, then a stop at character select, nothing clicked.
>
>   B is never sent. The script takes ~3.5 min. Character select's frames 00201–00203 are left out:
>   there the maintainer's cursor rested on a menu label, which made the labels read unknown, and a
>   run moves the cursor straight to the card.
> - **The selftest:** 32 passed, 1 skipped, including both shipped paths checked against their
>   shipped screens and the mouse-step refusals. S1a's replay is still 7 of 7.
> - **A flaky check, made fair.** `pad repeat` counted resends, and under load (GRB running, other
>   sessions working) a 16 ms sleep stretched past 30 ms. It now checks that held states are resent
>   at all and that an abort ends at neutral, with no exact counts.

> **Inferred, until a live window:**
> - that pad A passes the title (the record used a click and Space);
> - that character select in pad mode keeps the three labels as they are (a focus highlight on one
>   would make the step wait, then stop);
> - that GRB follows our absolute pointer move and shows its hover popup after the pad was used. If
>   not, the run stops before any click: M3a's `hover-check` proves it either way;
> - that the click acts the same with GRB in pad mode. If GRB spends the first click switching back
>   to mouse mode, the `select` step's one retry clicks again while the popup still shows;
> - that `await-game` sees a live launch as it saw the record's.
>
> M3a is the window that answers the first three.

**A second reader's review, and what changed (2026-12-04).** A read-only reviewer had the code and
the rules, not our conclusions. It found no way for `await-game` to send input, take focus or
touch Connect, and no stop that leaves a key, a button or the stick held. Its findings, most severe
first:

1. **The click was gated on the screen, not on where GRB's cursor is.** If GRB didn't follow the
   absolute move, the button could go down wherever its cursor sat, on Log out, a news tile, or the
   hover popup's Delete character, and the gate (three menu labels) would still pass.
   - **Now:** GRB shows its hover popup (Select, Delete character) only while the pointer rests on
     the card, so it is the proof. A new state, `charselect_hover`, is the three labels plus the
     popup's two rows. It never covers the popup's header, which shows the name. Hover frames read
     1.0 on it and plain character select 0.28–0.39, and it refines `charselect`.
   - The path points at the card already during the loading before character select, with
     `point:fx,fy` (a marked pointer move, no button). At character select it points again and waits
     for the popup. The click is a step of its own, `select`, whose gate requires `charselect_hover`
     right before the button goes down.
   - No popup, no click: the run stops.
2. **`click_at` didn't check what was under the point.** A topmost toast or another app's popup
   over the card would have taken the click.
   - **Now:** right before the button goes down, `WindowFromPoint`, then its root, must be GRB's
     window, or the run stops `click_blocked` with nothing clicked.
3. **`await-game` could call GRB ready while a Connect sign-in sat beside it.**
   - **Now:** nothing is ready while a new Connect window shows anything but its splash. That case
     ends `connect_screen` instead (a selftest case).
4. **`path_check` let a step that sends something expect `unknown`.**
   - **Now:** refused, so every press and click is gated on a screen the step knows (selftest).
5. **The 3 s pad settle stopped on a briefly hung window,** and the main window is still white just
   after `await-game` hands it over.
   - **Now:** the settle watches only the guard (a halt, a takeover). Waits inside a step's `send`
     still need the window responsive and in front, since they sit between presses.
6. **A light dimming overlay could still read as character select.** The click needs the hover
   popup now, which a modal overlay would cover.

The minor ones: `pad repeat` again checks that the stick segments are resent, without exact counts.
A pointer resting on a menu label at character select is moved onto the card during loading.

M3a's path (`launch-to-charselect-pad.json`) now ends with a `hover-check` step: after the pad-mode
frames, it points at the card until the popup shows, and clicks nothing. That proves live, safely,
that GRB follows the pointer.

> **Verified (offline, after the review):**
> - **Selftest:** 32 passed, 1 skipped. It covers a Connect sign-in beside GRB's window, `unknown`
>   refused in a sending step, `point:` parsed and range-checked, and the shipped paths against the
>   rebuilt screens.
> - **`replay_record.py`** now moves a fake pointer: the hover frames show only while it is on the
>   card. 10 of 10 pass (~4 min). S1a's replay is still 7 of 7. New cases:
>   - `no_hover`: GRB doesn't follow the pointer. **No click at all**, and the run stops.
>   - `pointer_elsewhere`: a start at character select with the pointer off the card. It moves, the
>     popup shows, then one click.
>   - M3a: it ends at the popup with no click.
> - The window-under-point check needs a real desktop, so it rests on code reading and the live
>   window.

**M3a, live (2026-12-04, 06:41–06:46, SylDesk, vanilla install, Steam Input off for GRB).** The
maintainer said "im ready" with GRB closed. The hub launched it through layer 1's watch
(`--launch steam`, no kill), the route the unattended run will use. Run dir
`D:\GRB_Backups\harness-runs\20261204-064152_m3a`.

| Step | Result |
| --- | --- |
| `await-game` | **exit 0, ready after 69.5 s, with no input.** Connect's 714×454 window showed for ~2 s: a blank frame, one unknown frame, gone (no splash this time, well under the 30 s rule). GRB's 466×310 splash was seen and not handed over. Then the main window, 1584×861, pid 40720 |
| `launch-to-charselect-pad.json` | **Pad A passed the title** (title, then connecting). The path waited through the connecting dialog, the title coming back and loading. Then character select came up and **read as unknown**, so the path sat in its `load` step. After ~2.5 min the maintainer, seeing it stuck, touched the machine: the guard tripped (`real_input`), the pad was unplugged, **no click ever went out** |

> **Verified (live):**
> - `await-game` hands over GRB's main window from a real launch, read-only, past Connect and the
>   splash.
> - **Pad A passes GRB's title** (the record had used a click and Space).
> - The guard hands control back the moment a person touches anything.

> **Found, and fixed offline:**
> - **Character select read as unknown because of the decimation phase.**
>   - A read-only capture after the stop scores 0.97, 0.84 and 0.80 on the three label regions, under
>     the 0.85 line.
>   - The same frame, decimated one pixel to the right, scores 0.995, 0.955 and 0.945. The record's
>     crop and the live frame pick different pixels when every second one is kept, and word-sized text
>     is all edges.
>   - **Now:** `thumb()` reads a full-size frame as if decimated at any pixel phase, without copying
>     it, and `classify()` takes each sample state's best over the n×n phases.
>   - The live character select now reads `charselect` (0.945), at ~0.2 s a classify.
> - **The long unknown saved one frame.** `seen_*` saved only on a change of state name, so 2.5 min
>   of "unknown" (black, then character select) kept only the black frame, and the pad-mode capture
>   M3a was for was lost.
>   - **Now:** a state that stays unknown keeps a frame every 10 s as well (`SEEN_UNKNOWN_S`).
> - **The guard's details were dropped.** `cmd_run` kept only an abort's reason.
>   - **Now:** its details (for `real_input`, the guard's first events) go into the JSON and
>     `run.json` as `abort_detail`.

Not proven yet: character select in pad mode, and the hover check. The next M3a window covers both.

**The full window: a click at character select, then the chain (live, 2026-12-04, 07:00–08:10,
SylDesk, vanilla install, Steam Input off for GRB).** The maintainer said "Go, full window". Run dir
`D:\GRB_Backups\harness-runs\20261204-070056_full`.

| Time | Step | Result |
| --- | --- | --- |
| 07:00 | `quit` on M3a's GRB, still up | exit 0 |
| 07:01 | the hub launched (layer 1's watch), then `await-game` | **exit 0, ready after 38.5 s, with no input.** Connect showed blank, one unknown frame, then **its launch splash, recognized**, gone at 20.5 s. GRB's splash at 23 s, not handed over. The main window, 1584×861, at 38.5 s (pid 24644) |
| 07:01–07:03 | `launch-to-charselect-pad.json` (M3a again, with the phase fix) | **Pad A passed the title**; connecting, loading; **character select read `charselect`**, and the pad-mode frames were saved. Then `hover-check` pointed at the card and **the popup never showed**: `did_not_arrive`, nothing clicked |
| 07:04–07:57 | probes at character select (below) | none gave the list focus. One seek tripped the guard on our own events (`guard_lost`) |
| 08:05 | one gated left click on the card | **character select, then connecting, loading.** During the loading the maintainer nudged the mouse, and the guard stopped the run (`real_input`, pad unplugged). GRB went on into the world by itself |
| 08:08–08:10 | `prepare`, `kilt-motion`, `quit`, back to back on one GRB (M4) | **all three exit 0** (below) |

The probes, each with the maintainer's go, each gated on character select, with no retries. Del was
never sent (it deletes the character).
- **Mouse moves, absolute and relative** (`probe_mouse`). GRB's own cursor follows ours: the
  maintainer saw it move. Nothing took focus.
- **The pad: d-pad, then A gated on character select, then the stick** (`probe_pad`, `gated_a`,
  `probe_pad2`). Nothing. Pad A, which passes the title, does nothing here.
- **Arrow keys** (`keys_probe`). Nothing. The maintainer: the list takes WASD and the arrows only after
  a mouse has been over it ("this is the only section where it seems to work").
- **A seek with relative moves** (`seek`, `seek2`). Windows accelerates relative `SendInput` moves and
  doesn't confine them, so the seek swept above the card, and once the cursor ended on another
  monitor. The first seek stopped `guard_lost`: the mouse hook had seen 168 of our 169 events.
- **An absolute point onto the card, then a 3 px jiggle** (`point`). GRB's cursor sat on the card (the
  maintainer: "it wound up on the character select its just that it didnt have focus"), and no popup
  showed.

The maintainer's tip settled it: "you gotta get the selection to here and then either click it or
press space". **One left click on the card selected the character.**

M4, back to back on one GRB (each step plugs its own pad and stands 3 s):
- **`prepare`: exit 0.** World, HUD, daylight and the pad acting were observed; the camera set behind.
  **The stance was set by the sprint route**: walk 2.88 px/s, sprint 4.75 px/s on the minimap,
  **1.65×** (line 1.25). Third person is flagged as not checked on that route (GRB's default camera is
  third person). She was standing already, so standing up *from a crouch* rests on the 05:12 window
  (§1.15).
- **`kilt-motion`: exit 0, moved** (change ratio 8.21, line 2.0), 180 frames, `phases` on the wall
  clock.
- **`quit`: exit 0.** GRB exited 3.0 s after `WM_CLOSE`.

> **Verified (live):**
> - `await-game` lets Connect's launch splash pass and hands over GRB's main window in 38.5 s.
> - Character select reads `charselect` live, after the phase fix.
> - **GRB never registers our pointer as a hover.** Its own cursor follows our pointer, but no popup
>   and no list focus came from an absolute move, a relative jiggle or a slow seek.
> - **One injected left click on the card selects the character**: gated on character select and on
>   GRB's window being under the point, then loading and the world.
> - At character select, neither the pad (d-pad, stick, A) nor the arrow keys act without list focus.
> - **M4 works on the pad**: `prepare`, `kilt-motion` and `quit` back to back, all exit 0.

> **Inferred:**
> - Why GRB takes our click but not our hover isn't known.
> - **Crouch may be B after all.** GRB's own on-screen hint names B for crouch. The B presses of §1.15
>   that changed nothing ran while Steam Input was still on for GRB, when no button reached GRB at all.
>   So the crouch route was never tried fairly. The sprint route doesn't need it.

**Decided after the window: the character step is one gated click.** The hover gate (from the
review, above) is replaced, on the live evidence and the maintainer's observation.
- **`launch-to-world-pad.json`:** the `character` step waits 1.5 s, then sends
  `click:0.209,0.159`.
  - It is gated right before the button goes down: the screen must be character select (`charsel`:
    plain, or with the popup), and GRB's window must be under the point (else `click_blocked`).
  - It waits for loading or the world. One retry, which clicks again only while character select
    still shows.
  - The pointing during loading and the `select` step are gone. Loading is pad-only again.
- **M3a's `launch-to-charselect-pad.json`** drops `hover-check`: it stops at character select with
  nothing pressed there.
- **`charselect_hover` stays** as a reference screen. A real mouse resting on the card shows the
  popup, and that screen is still character select.
- **The review's point 6 is back.** A light dimming overlay that leaves the three labels readable
  would pass the gate. A modal over the card would take the click itself; the step then times out and
  the run stops. Accepted on the live evidence.
- **The guard's heartbeat** (`865fff1`) tolerates a lone dropped event of our own: a deficit of up to
  one in 100 (at least one) passes, more trips `guard_lost` as before. Real input still stops the run
  at once (`real_input`).

> **Verified (offline, after the window):**
> - **Selftest:** 33 passed, 1 skipped.
> - **`replay_record.py`**: 10 of 10 (~4 min). Its cases follow the click: no `select` step, and
>   `pointer_ignored` is a GRB that doesn't follow the pointer (two clicks that land off the card,
>   then the run stops).
> - **S1a's replay:** 7 of 7.

**M3b and M4, live (2026-12-04, 08:21–08:30, SylDesk, vanilla install, Steam Input off for GRB).** The
maintainer said "go for M3b, im ready" with GRB closed, then "Yes, run M4" once it was in the world. The
hub launched through layer 1's watch (`--launch steam`, no kill). Nobody touched the machine during
either run. Run dir `D:\GRB_Backups\harness-runs\20261204-082141_m3b`.

| Time | Step | Result |
| --- | --- | --- |
| 08:21:53 | `await-game`, then the hub's launch | **exit 0, ready after 44.5 s** (pid 35616). Connect: blank, one unknown frame, its splash (19–20 s), gone at 25 s. GRB's splash at 27.5 s, not handed over; the main window at 44.5 s |
| 08:22:37–08:24:26 | `launch-to-world-pad.json` | **exit 0, all six steps `ok`.** The title at 08:22:50; pad A; connecting at 08:22:53 (with dark frames between); the title back and loading at 08:23:14; character select at 08:23:23; loading at 08:24:00; the world at 08:24:19. The pad was unplugged at the end. The maintainer: "you got in game properly" |
| 08:27:50–08:30:04 | `prepare`, `kilt-motion`, `quit` (M4, the same chain as 08:08) | **all three exit 0.** `prepare`: world, HUD, day, input (2.16), camera behind, the stance set by a sprint at 2.43× the walk (walk 1.83 px/s from one pair, sprint 4.44 px/s). `kilt-motion`: moved 3.41 (line 2.0), 180 frames (17 duplicates). `quit`: GRB exited 3.5 s after `WM_CLOSE` |

The maintainer moved the mouse a little after the path had ended. The guard watches the mouse for the
whole run and never tripped.

**Character select starts busy, and the first click went into that.** Loading came 37 s after
character select first showed, past the character step's 30 s timeout. After the 08:05 click it had come
within 10 s (connecting at 3 s). So the step's first click most likely did nothing, and its one retry
loaded the character.
- Character select's first frame (`seen_10_charselect.png`) shows two spinners mid-screen and no
  operator model. The three menu labels are already there, so it reads `charselect`.
- In the 04:28 record, the spinners show for 3.7 s (frames 00141–00151, 90.3–93.7 s). The centre then
  fills with the operator's model: the centre's median brightness goes from 1 to 33–41.
- The first click came ~3 s after character select showed: two looks to arrive, two to settle, then
  1.5 s.

> **Verified (live):**
> - **The whole launch path works from a Steam launch, with no input from anyone:** `await-game`, then
>   `launch-to-world-pad.json` from the title to the world (M3b).
> - **M4 works again on a fresh launch:** `prepare`, `kilt-motion`, `quit`, all exit 0.
> - Between them, the steps of the unattended run all ran live, in two goes with one go between them.
>   Only the orchestrator that runs them as one command is missing (M5).
> - Character select shows busy spinners for its first seconds (frames, live and recorded).

> **Inferred:** GRB ignores a click while character select is busy. The timing says so (above), but the
> run JSON then didn't say how many clicks went out.

**Fixed after the window (offline):**
- **The character step** waits 5 s before its first click, then makes up to 3 more clicks, 17 s apart.
  - Each click is gated as before: on character select, and on GRB's window being under the point.
  - A click that lands may show the connecting dialog first (08:05), so the step takes `connecting` as
    arrival too, and `load-world` expects `connecting` or `loading`.
  - A click into the busy screen is harmless: GRB ignores it, and the retry clicks the same card.
  - Gating on the spinners instead was weighed and left out. Their look turns with the animation, and
    the model that replaces them changes with the operator's outfit, which the kilt tests change.
- **A path step's JSON now says what happened:** `attempts`, `sent_s` (each send's start, in seconds
  from the path's start) and `at_s` (arrival), in the log, `run.json` and stdout.

> **Verified (offline):**
> - **Selftest:** 33 passed, 1 skipped. The runner's check now covers `attempts` and `sent_s`.
> - **`replay_record.py`:** 12 of 12 (~5.5 min). S1a's replay: 7 of 7. New cases:
>   - `busy`: character select ignores clicks for its first 12 grabs, on the record's spinner
>     frames, and the second click lands.
>   - `click_connecting`: a landed click shows the connecting dialog before loading.
>   - `click_dead` and `pointer_ignored` now stop after four clicks.

Next: **M5**, the integrator's orchestrator, with the interface above: layer 1's launch, `await-game`,
`launch-to-world-pad.json`, `prepare`, `kilt-motion`, `quit`, one report. Then the done run.

**The maintainer's decision on driving without focus (2026-12-04, after M4).** `test-harness.md` §8 had
left open how layer 2 may drive GRB. Asked "May the harness take focus and own the machine for the whole
run?", the maintainer answered "Yes, it owns it". The harness may pull GRB to the front
(`--take-focus`) and drive it by the virtual pad and the gated click for the whole run, about 5 min,
with nobody at the machine. Recording it in §8 is the integrator's.

**What the orchestrator lacks for M5 (read on `test-harness` at `eae4ade`).** `tools/grb_harness.py`
runs a spec, and `s1a-pad.run.json` drives with layer 2 pinned at `050fa24`. Sent to the hub for the
integrator:
1. **No menu drive.** After the launch it waits for layer 1's world, so a person would click through
   the title and character select. It needs `await-game`, then `launch-to-world-pad.json` with
   `--take-focus`, bounded at 10 min or more (two 300 s load timeouts).
2. **No `prepare`** before the probe and the drive.
3. **The drive waits for the maintainer's click** (`--wait-focus 45` and a cue). It needs
   `--take-focus`, and no cues.
4. **The pin:** layer 2 at `3abfccf` or later, once merged.

**A second reader's review before the merge (2026-12-04).** The hub had the guard and click code at the
branch's tip read by a read-only reviewer. No blockers. It confirmed:
- every attempt is re-gated;
- Delete is unreachable;
- no human event passes as ours;
- an abort releases, neutralises and unplugs.

Two should-fix findings, both fixed:
1. **The click's window check wasn't the last thing before the down.** The order was: the move, 50 ms,
   `WindowFromPoint`, then the gate (a grab and a classify, the slow part), then the down. The down
   event carries no position. So a toast that appeared during the gate, or a nudge under the guard's
   3-event threshold, could take or move the click.
   - **Now:** inside the press, after the gate and right before the last `check()`, the pointer must
     still be within 2 px of where its move landed, and GRB's window must be under it. Else
     `click_blocked`, with nothing clicked or held.
   - The 2 px allow for a game nudging its own cursor. They can't leave the ~430 px card.
2. **The heartbeat couldn't catch a deaf mouse hook before the first click.** Its slack lets 1 sent and
   0 seen pass.
   - **Now:** before any click, the guard's count of our mouse events must pass where it stood before
     the move, within 0.3 s. Else `guard_lost`.
   - An older lone loss elsewhere in the run doesn't trip it.

Two of the nits are taken too:
- the heartbeat's slack stops at 3 events, however long the run;
- `path_check` refuses bad step numbers (`settle_s`, `timeout_s`, `retries`, `stable`), which the run
  used to read only after the pad was plugged.

The rest are left as noted:
- a retry 12 s after a landed click could click a busy character select again (GRB ignores a click
  there, inferred from M3b);
- the label-only character select gate under a dimming dialog (above);
- another process sending our input mark would count as ours.

> **Verified (offline):** selftest 37 passed, 1 skipped. New cases:
> - 1 sent and 0 seen pass the heartbeat but stop the click;
> - a pointer moved 6 px, or a window over the point, during the gate's look stops the down with
>   nothing held, while 2 px passes;
> - 996 seen of 1000 sent trips the capped slack;
> - a string, a fractional `retries` and `stable` 0 are refused.
>
> The window checks themselves need a real desktop. They are reached through overridable
> `_cursor()`/`_root_at()`, which the selftest stands in for.

**The done run (live, 2026-12-04, 09:21–09:28, SylDesk, from main `4834176`).** The integrator's
orchestrator ran `tools/harness/vanilla-pad.run.json` on the maintainer's "Go, done run", relayed to
the hub. GRB was closed, and nobody touched the machine. **Outcome `completed`: all 12 steps exit 0,
verdict `hangs-normally`** (vanilla, as expected). Run dir
`C:\Users\<user>\grb_harness\runs\20261204-092125_vanilla-pad`.

| Layer 2's step | Time | Result |
| --- | --- | --- |
| `await-game` | 43.8 s | exit 0 |
| `launch-to-world-pad.json` | 100.8 s | exit 0. Attempts per step: title 1, connect 1, load 1, **character 2**, world 1, settle 1 |
| `prepare` | 42.8 s | exit 0; standing by a sprint at 1.61× the walk; daylight; camera behind |
| `kilt-motion` | 79.2 s | exit 0; moved 9.59. After the turn the camera stayed off to the side (`settle2` unusable for the camera metric) |
| `quit` | 8.9 s | exit 0; GRB gone 4.6 s after `WM_CLOSE` |

> **Verified (live):** the unattended run works end to end, from GRB closed to the report, with no
> human input.

**The first click at character select did nothing again.** It went out at ~8 s into character select;
the retry, 18 s later, loaded the character. This is the second pad-route run in a row where the first
click didn't take (M3b's went out at ~3 s). By 8 s the record's 3.7 s of busy spinners are long over,
so they don't explain it alone. `click_at` already moves the pointer absolutely ~0.3 s before every
down, and that didn't help either.

The one click that took at once (08:05) came after the 07:57 probe, which had woken GRB's cursor with
small relative moves.

> **Inferred:** after pad A at the title, GRB is in gamepad mode. It wakes its mouse mode on relative
> motion (raw input deltas), not on an absolute move, and the first click otherwise only switches the
> mode.

**Changed after the run (offline):**
- **The character step** now sends
  `wait:4000 point:0.209,0.159 wait:200 mouse:4,0 wait:100 mouse:-4,0 wait:700 click:0.209,0.159`:
  the pointer onto the card, a 4 px relative wiggle there, then the click, gated as before.
- **`path_check`** lets a mouse step send relative moves of up to 20 px (`MOUSE_STEP_NUDGE`), still with
  no keys or buttons beyond the click. Windows accelerates relative moves and doesn't confine them, so
  a big one is refused.
- **Each click attempt's gate frame is kept** as `<n>_<step>_click<k>.png`, so the next run shows what
  GRB looked like (its cursor, its spinners) at each click.
- **The record replay** gets a `pad_mode` case: after a pad press, the fake GRB swallows the first click
  unless a relative move came first, and with the wiggle one click lands. Its `ReplayKeys` now
  overrides `Keys.mouse`, which would otherwise have moved the real cursor.
- **Both changes touch pinned files** (`grb_drive.py`, `launch-to-world-pad.json`). The integrator's
  specs need a re-pin.

> **Verified (offline):** selftest 38 passed, 1 skipped. A click's gate keeps one frame per attempt,
> and a mouse step's 200 px move is refused. Record replay: 13 of 13 (`pad_mode`: one click). S1a's replay: 7 of 7.
> **Not yet live:** whether the wiggle makes the first click land.

**S1a-pad, stopped by a touch (live, 2026-12-04, 10:31–10:35).** The maintainer gave the go in the hub.
Run dir `C:\Users\<user>\grb_harness\runs\20261204-103148_S1a-pad-full`.
- **What ran:** the put-in, the launch, `await-game` (33.4 s) and the path (exit 0, 95.8 s).
- **Where it stopped:** `prepare`, after 26.1 s in its nudge: `real_input`. The maintainer: "i touched
  the mouse". The guard handed control back, so the probe and the drive were skipped.
- **The clean-up:** `quit` (8.0 s), the take-out (14.6 s) and the end checks all passed. The install is
  vanilla and in sync; the run is unjudged.

**The click, seen at last.** The character step took 2 attempts again, with the wiggle. Its kept gate
frames show why:
- `03_character_click1.png`, ~7 s into character select: the operator model is up, but **a loading
  spinner still turns mid-screen**. GRB is busy and ignores the click.
- `03_character_click2.png`, ~25 s in: no spinner, and **the card's hover popup (Select, Delete
  character) shows**, the first time our pointer has drawn it. That click loaded.

My scan of the record's centre (§ above) measured brightness, which the model's arrival raises even
while a spinner still turns over it. So character select stays busy for 7 s or more on a fresh launch,
not 3.7 s.

> **Inferred:** busy spinners explain the first click better than gamepad mode. Whether the wiggle drew
> the popup, or the time that passed did, isn't known.

The retry has loaded on attempt 2 in all three runs. A gate on the spinner being gone, or on the popup,
is the next change, kept out of S1a's rerun.

**The guard's events never reached `prepare`'s `run.json`** (`abort_detail: {}`), so the touch's device,
place and time were lost.
- **The cause:** `burst()`'s input thread kept an abort's code, reason and kind, and dropped its details.
  `prepare` and `kilt-motion` both drive through `burst()`; paths and `quit` don't, and kept theirs.
- **Now:** `burst()` keeps them, and both scripts re-raise with them (`_abort_from`). The guard's own
  record of the first real events fills in when an error carries none.
- **Each tripping event** now has an `epoch` (wall clock), beside its device, message and key or
  position.

> **Verified (offline):** selftest 39 passed, 1 skipped. A dry burst with a guard that has seen a hand
> on the mouse aborts `real_input` with the guard's events in the abort's details.

**The rerun (10:41) stopped in the path's character step** (`real_input`), and the maintainer said "Yes,
that was me". The path's `run.json` did keep the trip, in `abort_detail`. Paths never drive through
`burst()`, so only the scripts above had lost theirs. The trip was two injected key events, `vk` 176
(Media Next Track), down and up, without our mark: a media key from a keyboard, an app or a headset.

**Each trip record now says how the event was sent:**
- `flags`: for a key, 0x10 injected and 0x80 up; for a mouse event, 0x01 injected;
- `extra`: the sender's mark (ours is `MARK`);
- for a mouse event, `from_ours_px`: how far it was from where our own last marked mouse event was;
- as above, an `epoch`.

So the next trip explains itself without asking anyone.

**Not covered yet:**
- **Night.** `prepare` flags night, and `--need-day` stops on it. Setting the time of day would mean
  a bivouac menu path (deploy the bivouac, then change the time). That needs its own recording and
  is left out of the done run unless the maintainer wants it.

### 3.4 A background route: runs while the maintainer works (design, offline, 2026-12-04)

**Why.** The unattended run (§3.3) owns SylDesk for ~6 min: GRB in front, the pad, a guard that stops
on any touch. The maintainer is rarely away from the machine for that long, and they wanted the
harness "to run in the background". Asked about the sketch below, they said "okay"; the hub asked for
this design and a window plan. Building waits for that review. (A second machine, SylG5, is the other
answer. It waits for a session opened on G5 itself.)

**What already rules out a plain background run (verified):**
- GRB reads our pad only while it's in front (§1.8).
- Posted activation messages bring up GRB's "Input device connected." toast, but the character doesn't
  move (§1.10).

**What already works in the background (verified):**
- GRB keeps rendering behind other windows; `printwindow` reads its own surface (§2, run A).
- `WM_CLOSE` quits it with nothing in front (§5, run Q).
- Layer 3 reads memory, with no input at all.

So focus is needed only for the presses.

**The route.**

| Step | Focus | What happens |
| --- | --- | --- |
| launch, `await-game` | none (see the focus keeper) | as today, read-only |
| plug the pad | none | right after `await-game`, so GRB has seen it long before the first press (whether GRB registers a pad while unfocused: check W3) |
| the title | **blip 1** | pad A, as today |
| connecting, loading | none | the screen read from `printwindow` frames of the covered window |
| character select | **blip 2** | the click: the pointer onto the card, the 4 px wiggle, the click, every gate as today |
| loading, the world | none | the world read from the minimap, through `printwindow` |
| a known start | none | `prepare`, observe-only: world, HUD, light, read from frames. No walking or sprinting. The stance isn't set: she was seen spawning standing after the 08:05 click; whether she always does, W5's frames show |
| the measurement | none | layer 3's probe, 60 s, with GRB behind the maintainer's windows. Unfocused, GRB drops to `BackgroundFpsLimit=20` (§2); whether the cloth still simulates the same is check W5 |
| quit | none | `WM_CLOSE` |

No `kilt-motion`: the verdict is layer 3's standing median, and reversed gravity should float the hem
standing still. The camera cross-check (§4) can't run without the camera behind her, so it's left out.

**A blip, step by step.** A blip is one press with focus borrowed for it:
1. **Wait for a quiet gap:** no real keyboard or mouse input for `BLIP_QUIET_S` = 2 s, by the guard's
   `last_real` (with `GetLastInputInfo` as a cross-check). A gap that never comes within the step's
   timeout is `did_not_arrive`, as today.
2. **Note what to give back:** the foreground window (`prev`) and the cursor position.
3. **Swallow mode on** (proposed; decision D1): the guard's hooks hold back every real keyboard and
   mouse event, so it reaches neither GRB nor any other window, and the first one aborts the blip.
   - The mode carries its own deadline, checked inside the hook: past `BLIP_MAX_S` = 3 s it lets
     everything through again, even if this process hangs.
   - Windows also drops a hook that stops answering (`LowLevelHooksTimeout`). So nothing can hold the
     maintainer's input longer than that.
4. **Take the focus** with `take_focus()`: the AttachThreadInput route, nothing injected. GRB must be in
   front within 0.3 s.
5. **Settle** `QUIET_S` = 0.5 s for GRB's input to re-acquire, as `_arm` does today.
6. **The gate,** as today: a fresh frame must show the step's screen.
7. **The press:**
   - blip 1: pad A, 150 ms;
   - blip 2: the click sequence, with the guard's heard check, the 2 px spot check and the window under
     the point, right before the down.

   Every event goes through `check()`, which needs GRB in front right before it goes out.
8. **Give back:** `take_focus(prev)` by the same route, and, after a click, the cursor back where it
   was (one marked absolute move). The foreground must be `prev` again.
9. **Swallow mode off.**

A blip should hold the front about 1 s for pad A and about 2 s for the click (its wiggle waits),
check W2.

**If the maintainer types, clicks or moves the mouse mid-blip:**
- The guard swallows that event: it reaches no window. One or two keystrokes are lost, not typed into
  GRB.
- The blip aborts at once:
  - nothing more is pressed;
  - what's down is let go (pad neutral; a button up, at the click point, which is still GRB's);
  - focus and the cursor go back to the maintainer within ~0.1 s;
  - swallow mode ends.
- **Nothing is ever pressed into the maintainer's window.** Every injected event needs GRB in front
  right before it goes out, and after the give-back no injected event leaves that blip.
- The step logs `blip_aborted`, with the trip, and **retries at the next quiet gap**: at most
  `BLIP_TRIES` = 5 per step, then `did_not_arrive`. One touch costs a few seconds, not the run.

**What the guard watches during a blip:** everything it watches today, made stricter:
- **any** real key, mouse button or wheel;
- **a single** real mouse move (`MOVE_TRIP` is 3 events in 0.25 s outside a blip);
- any other pad's input;
- the heartbeat of our own events, and the hooks' health;
- the foreground leaving GRB before the give-back.

Outside blips it watches as today. It never stops a background wait, so the maintainer can type
freely between blips.

**The focus keeper.** While a background run is up, GRB and Ubisoft Connect windows (the launch, the
splash, GRB's main window) may take the front by themselves. When one does without a real click or
key right before it, the keeper gives the front back to the window that had it, within ~0.2 s. When
the maintainer brings GRB forward themself, the keeper backs off, and blips wait until GRB is no
longer in front and a quiet gap follows. The keeper is rate-limited (at most once a second) so it can
never fight the maintainer.

**Capture.** The screen gates read `printwindow` frames (GRB's own surface, verified in the
background, not yet verified covered). `wgc` is the fallback once it has run live (§2). `dxgi` and
`bitblt` read the screen, so they would see the maintainer's windows.

**To build, after review.** In `grb_drive.py`:
- swallow mode in the guard's hooks, deadline-bounded;
- `blip()`, wrapping a step's send;
- a path step key `"focus": "blip"`;
- `run --background`: no `--take-focus`, `printwindow` capture, the pad plugged at the start, the
  focus keeper;
- `prepare --observe-only`;
- selftests for each: a fake guard swallowing and aborting mid-blip, the give-back order, swallow mode
  timing out.
- **The hub's requirement: prove swallow mode can never stick.** Three selftests, each ending with input
  flowing again:
  - the process killed (`TerminateProcess`) mid-swallow: Windows drops a dead thread's hooks, shown,
    not assumed;
  - the hook thread stalled past the 3 s deadline;
  - an exception raised inside the blip.

  They need a real desktop: a child process holds the hooks, and a harmless key (F24, which no app
  binds) goes to a test window of the tool's own. So they belong to the selftest's window round, run
  in a granted window. The second reader reviews exactly this.

Elsewhere: the integrator's spec without a drive (`background-pad.run.json`), and layer 3's read of a
background GRB.

**Decisions for the maintainer:**
- **D1, swallow mode: decided yes** (2026-12-04; asked "Swallow your keystrokes during a blip?", the
  maintainer: "Yes, swallow them"). Their one or two keystrokes during a blip are lost rather than typed
  into GRB. (At character select, Del deletes the character; the card's popup says so.)
- **D2, the pointer.** Blip 2 moves their pointer onto GRB's card and back, for about 2 s.
- **D3, launch steals.** GRB's and Connect's windows will pop to the front during the launch, given
  back within ~0.2 s by the focus keeper.

**The live checks: one window, W.** About 15 min; the maintainer at the machine, using it lightly. The
hub launches GRB; layer 3 joins for W5. Each check stops on anything unexpected.

| Check | What | Passes when |
| --- | --- | --- |
| W1 | `capture --method printwindow` (and `wgc`) with GRB at the title, covered by another window | GRB's title, not the cover; `where` reads `title` |
| W2 | focus round-trips with nothing sent: `take_focus(GRB)`, then back to the previous window, ×5 | back each time, ≤ 0.3 s each way |
| W3 | the pad plugged while GRB is in the background; ≥ 3 s later, blip 1 at the title (1 s; if not, 2 s) | the title passes (connecting shows); focus given back |
| W4 | blip 2 at character select | the character loads; focus and pointer given back |
| W5 | in the world, GRB behind other windows for 60 s, then 60 s in front, with nothing sent; layer 3 probes both | the background half's hem is a live reading in a plausible range, close to the front half's; and no pause menu in the frames |
| W6 | a deliberate key tap mid-blip (the maintainer, on cue), with swallow mode on | the tap reaches no window; the blip aborts; focus comes back; a retry at the next gap passes |
| W7 | `quit` with GRB in the background | GRB exits |

W1, W2 and W7 need no new code. W3, W4 and W6 need the blip built. W5 needs only the probe and
frames.

**Window W, its no-code half (live, 2026-12-04, 11:03–11:24, SylDesk, vanilla).** The maintainer said
"Yes, schedule W"; the hub launched GRB (pid 56288), which sat at the title. Run dir
`D:\GRB_Backups\harness-runs\20261204-110428_W`.

| Check | Result |
| --- | --- |
| W1 | **Passed.** The maintainer's window didn't overlap GRB, so a cover of our own lay over GRB's whole client area: a `STATIC` popup with `WS_EX_NOACTIVATE`, shown with `SW_SHOWNOACTIVATE`. The foreground stayed the maintainer's throughout. `dxgi` (the screen) read the cover, `unknown` ×3; `printwindow` and `wgc` read GRB's own surface, `title` ×3 each. **`wgc`'s first live run, and it works.** (An earlier try with the selftest's `TestWindow`, which is created visible and topmost, took the focus for ~2 s. Windows gave it back when it closed; nothing was typed anywhere.) |
| W2 | **Passed:** 5 of 5 focus round-trips, the maintainer's window → GRB → back, each after a 2 s quiet gap, 47–76 ms each way, nothing injected |
| (path) | to get to the world: `launch-to-world-pad.json`, exit 0, with the maintainer hands off. The character step took 2 attempts again, and its click frames repeat 10:41's: a spinner at the first click, the card's popup at the second |
| W5 | **Passed.** Background minute (11:16–11:17), with the maintainer working: layer 3 saw the sim change on 588 of 599 ticks, ratio 0.944. Layer 2's 75 `printwindow` frames: GRB in front in none, the HUD in all 75, no two alike (rendering live), no pause menu, and her standing at the spawn. Front minutes (11:19–11:23, hands off): 581 of 599 ticks, the same pinning, ratio 0.921 (the stance; the done run in front read 0.947) |
| W7 | **Passed:** `quit` with the maintainer's window in front: GRB exited 7.0 s after `WM_CLOSE` (3.0–4.6 s in front; plausibly the 20 fps background limit) |

> **Verified (live):** with GRB behind the maintainer's windows, the cloth simulates as it does in
> front. GRB doesn't pause, keeps rendering, can be read through covering windows, and quits on
> `WM_CLOSE`. Focus round-trips are fast and clean. **The background route holds.** Still to build and
> check: the blips (W3, W4, W6).

**The click, again:** at its first attempt character select is still busy (a spinner mid-screen, no
popup). At its second the popup shows and the click loads. That's two runs alike (10:41, 11:13).
**Next for the click:** after the wiggle, wait for `charselect_hover` (the popup) before the button goes
down, instead of a fixed wait.

**Built (offline, 2026-12-04, after window W; the hub's go, D1 yes, D2/D3 as designed).** Nothing here
has run live yet.
- **Swallow mode in the guard** (`Guard.swallow`/`unswallow`/`swallowing`, `SWALLOW_MAX_S` = 3 s).
  - While it's on, the hooks hold back (return 1, so the event reaches no window): every real key-down,
    mouse button-down, wheel and mouse move, and everything injected by anyone else.
  - Each held-back event trips the guard, a single move included.
  - Ups always pass, so no key or button is left stuck down anywhere.
  - Our own marked events pass.
  - The deadline is read inside the hook on every event, so nothing outside the hook can stretch it.
- **`Keys.blip(press)`**: the nine steps of the design.
  - It waits for a `BLIP_QUIET_S` = 2 s gap (the guard's `last_real` and `GetLastInputInfo`). If GRB is
    already in front with nobody at the machine, it doesn't wait for GRB to go behind.
  - It notes the front window and the pointer, turns swallow mode on and takes the focus (0.3 s).
  - It settles `QUIET_S`, then calls `press()`, where every event passes `check()`: GRB in front, and
    inside the swallow window (else `deadline_blip`).
  - Then it lets go of everything, puts the pointer back (one marked absolute move), gives the front back,
    and turns swallow mode off.
  - A touch (`real_input`), a lost front (`focus_lost`), a toast under the click (`click_blocked`) or the
    swallow window ending (`deadline_blip`) ends the blip as `blip_aborted`, with the trip.
- **Background mode in `Keys`** (`background`): between blips `check_guard` forgives the maintainer's
  input (it stops nothing), and `check()` **refuses any outgoing event** (kind `internal`). A wait
  (`sleep`) is not an event and goes on.
- **The focus keeper** (`_keep_focus`, its own thread every 50 ms, `keeper_start`).
  - When GRB takes the front by itself, the front goes back to the maintainer's last window at once, at
    most once a second.
  - It stands back only after a real **click, Alt, Win or Tab** within the last second (`last_switch`).
    Typing alone brings no window forward, so a GRB that pops up mid-sentence is sent back rather than
    receiving the rest of the sentence.
- **`await-game --background`**: the launch's windows (Connect's, GRB's splash and main window) each have
  the front given back the first time they take it. A window brought forward again later is left alone.
- **The path engine.**
  - A step's `"focus": "blip"` runs its send inside a blip (in background mode). A `blip_aborted` is
    tried again at the next gap, up to `BLIP_TRIES` = 5.
  - **A step's `"press_on"`** makes its button presses wait for those screens: a frame still on the
    step's screen but not ready is `not_ready`, nothing is pressed, and the send is tried again after
    `ready_wait_s`, up to `ready_tries`. Past that, `did_not_arrive`.
  - `run.json` carries each step's `not_ready`, `blip_aborted` and the `trips`.
  - `path_check` refuses, in background mode, a sending step without `"focus": "blip"`.
- **The paths.**
  - `launch-to-world-pad.json` (the foreground route): the character step clicks only on the card's popup,
    `press_on: ["charselect_hover"]`. The pointer and wiggle go again every 1.5 s, up to 15 times, so the
    busy spinner no longer costs a wasted click. **Pinned file changed: re-pin.**
  - **`launch-to-world-bg.json`** (new): the background route's path. `pass-title` is a blip (pad A). The
    character step is a blip, sized to fit the 3 s swallow window (~2 s): the pointer, the wiggle, the
    click on the popup, up to 20 not-ready tries 2 s apart.
- **`run --background`**: for a path JSON. It arms the guard without taking focus, captures through
  `printwindow`, plugs the pad, starts the keeper, and gives the step budget room for gaps.
  `kilt-motion` is refused with it, since driving needs the front.
- **`prepare --observe-only`** (implied by `--background`): the world, HUD and light read from GRB's own
  frames, with nothing sent, no guard and no focus. Input, camera, stance and third person are flagged
  (she has been seen spawning standing).

> **Verified (offline):**
> - **Selftest 41 passed, 1 skipped.** New:
>   - a blip borrows the front (GRB in front, swallow on, `in_blip`) and gives it back;
>   - a touch aborts it as `blip_aborted`, given back with swallow off;
>   - outlasting the swallow window aborts it;
>   - between blips an event is refused and a wait is not;
>   - the launch keeper gives the front back once per new window;
>   - `press_on` waits through two not-ready looks and presses once;
>   - a path retries an aborted blip.
> - **Record replay: 14 of 14** (`busy` one click, `pointer_ignored` no click, `bg_path` one click). **S1a's replay:** 7 of 7.

**Written, not yet run: the hub's never-stick checks**, in the selftest's window round (`_never_stick`).
With the tool's own test window in front, an unmarked F24 is held back while a guard swallows. It must
reach the window again:
- **kill:** after the swallowing child process is killed (`TerminateProcess`);
- **stall:** while the child's hook stalls 1.5 s, past `LowLevelHooksTimeout`, so Windows lets it through
  despite swallow mode;
- **blip:** after an exception raised inside a blip.

They need a real desktop: `--selftest` without `--no-window`, in a granted window, with the maintainer's
keys held back for under 3 s each. Then W3, W4 and W6 live.

**The second reader's review of `687b6c2`, and the fixes.**

It confirmed that swallow mode can't stick:
- the deadline is checked per event inside the hook;
- process death removes the hooks;
- a stalled hook times out and passes the event;
- `unswallow` sits in the `finally`;
- no injected down goes out between blips;
- Delete is unreachable;
- clicks can't land outside GRB.

Four should-fix findings, all fixed:
1. **The focus keeper fought the maintainer.** "Chosen" lasted only 1 s after a click or Alt/Tab/Win.
   Releasing Alt late counted as nothing. Minimising their window brought GRB up, and the keeper then
   restored the window they had just minimised. `_fg_mine` could be the taskbar or the Alt-Tab switcher.
   - **Now:** a choice (a click, Alt or Win down **or up**, Tab down within 1 s before GRB came up) is
     remembered until the front leaves GRB, and blips wait meanwhile.
   - A minimised (or gone) window is never given the front back: GRB is left in front.
   - Shell windows (`SHELL_CLASSES`) are never "theirs".
2. **The give-back had no deadline or fallback.** A main thread late past 3 s would leave GRB holding the
   keyboard after the swallow window ended. A refused `take_focus(prev)` went unnoticed.
   - **Now:** a watchdog on the keeper thread (`_blip_watch`) halts the run (`blip_overrun`) and gives the
     front back when a blip outlasts its swallow window.
   - The give-back is checked (`_give_back`): refused, or `prev` minimised or gone, means GRB is pushed to
     the bottom without activation (`SWP_NOACTIVATE`) and the run stops (`give_back_failed`).
3. **A blip could start with a mouse button held** (a held button sends no events, so the gap passed
   mid-drag). **Now** a blip needs every mouse button and modifier up (`GetAsyncKeyState`: L, R, M, X1,
   X2, Shift, Ctrl, Alt, Win).
4. **A held-back down's up still passed:** a lone left-up at the card, a lone Del-up, would reach GRB.
   - **Now** (`Guard._hold`) the up of a down that swallow mode held back is held back too, even after
     the window.
   - A later down of the same key or button that passes clears the mark.
   - It can't stick: the system never saw that down.

The nits, also fixed:
- the quiet gap is re-checked under the keeper's lock before the blip starts;
- `path_check(background=True)` refuses a popup dismissed by a press;
- the never-stick blip case leaves the pointer alone;
- each step attempt has its own `not_ready` and blip budget (the tally keeps the totals).

> **Verified (offline):**
> - **Selftest 44 passed, 1 skipped**, new:
>   - the up of a held-back down held back, unrelated ups passing, the mark cleared;
>   - the keeper's memory of a choice, the self-raised GRB sent back, the taskbar never adopted, a
>     minimised window never restored;
>   - the watchdog's halt and give-back; a refused give-back pushing GRB behind; a held button blocking a
>     blip;
>   - a popup with a press refused in background mode.
> - Record replay: 14 of 14. S1a's replay: 7 of 7.

**The reader's re-check of `d034f01`.** All four defects were fixed in substance, and the nits too. Two
fixes had brought new problems; those, one hardening and the small items are now fixed as well:
- **A, "chosen" was too sticky.** Any click anywhere, any Tab, or Alt/Win (AltGr typing included) within
  1 s counted. GRB grabbing the front right after a click in the maintainer's editor would have kept the
  keyboard, and blips would have waited forever.
  - **Now a choice is only one of three things:**
    - a click that **landed on GRB**, or on the taskbar (its button);
    - **Alt+Tab** (Tab down with Alt held);
    - the front coming **from a shell window** (the taskbar, the Alt-Tab switcher, task view).
  - Where a click landed is read by `_top_at`: a z-order walk over window rects, which sends no
    `WM_NCHITTEST` (so a hung window can't block it), within 50 ms of the click.
  - AltGr typing is no choice.
- **B, pushing GRB to the bottom left it active,** with the keyboard; and `SetWindowPos` on a hung GRB
  could block while holding the keeper's lock.
  - **Now a refused give-back minimises GRB** (`ShowWindowAsync`, `SW_MINIMIZE`: never blocks), so the
    next window takes the keyboard, and the run stops.
  - The keeper decides under its lock and makes every call into another thread's window outside it. A
    blip's give-back also runs outside the lock.
- **C, hardening: sticking is now impossible.** `_hold` never holds back an up the system has down
  (`GetAsyncKeyState`): a down a re-hooked guard missed still gets its up.
- **The watchdog** gives the front back at most once a second, so a deliberate click on GRB isn't yanked
  back every 50 ms while the main thread is stuck.
- **No front window at a blip's start** (`prev` 0): GRB is minimised on give-back.
- **A `blip_overrun` halts the run**, it doesn't retry. That's on purpose: a main thread that late is a
  problem to look at, not to repeat.

> **Verified (offline):** selftest 44 passed, 1 skipped. The keeper's check now covers:
> - a click in their own window, then GRB coming up by itself, sends GRB back;
> - a click on GRB, Alt+Tab, and the switcher in front are each a choice, remembered until they leave;
> - the taskbar is never "theirs";
> - a minimised window is never restored;
> - the watchdog gives back once within the second and halts;
> - a refused give-back, or none to give to, minimises GRB;
> - a held button blocks a blip;
> - an up the system has down passes.
> - Replays: record 14 of 14, S1a 7 of 7.

**The reader's last look at `6949180`: "Safe for the never-stick live window: yes."** A, B and C are fixed,
nothing new is safety-critical, and swallowing can't stick. One should-fix and three nits, all taken:
- **A choice now needs a window picker** (`PICKER_CLASSES`: taskbar buttons, Alt-Tab, task view;
  `_is_picker`). The came-from-shell rule and the click rule count only those. The desktop
  (`Progman`, `WorkerW`) and Start/Search (`Windows.UI.Core.CoreWindow`) are shell but no picker, so a
  desktop click, Win+D or an open Start, followed by GRB raising itself, sends GRB back. That keeps the
  maintainer's Start-search typing out of GRB. `_is_shell` still keeps them all out of `_fg_mine`.
- **No window in front at a blip's start:** GRB is minimised and the run halts cleanly, rather than
  failing later on black frames.
- **`_top_at`** reads the visible frame (`DWMWA_EXTENDED_FRAME_BOUNDS`), not `GetWindowRect`'s invisible
  ~7 px border.
- **`_sys_down`** maps the hook's left and right buttons to the physical ones when the buttons are swapped
  (`SM_SWAPBUTTON`).

> **Verified (offline):** selftest 44 passed, 1 skipped. The keeper's check now tests each rule on its own:
> the switcher as a picker, Alt+Tab, and the desktop then a GRB self-raise sent back. With no window to give
> back to, GRB is minimised and the run halted. The replays don't touch the keeper and weren't re-run.

**The never-stick window (live, 2026-12-04, 12:32, SylDesk, GRB closed).** The maintainer said "Run
never-stick", and the hub gave the go. `--selftest` with the window round, on `d865acf`: **56 passed, 0
failed, 0 skipped.**

| Check | Result |
| --- | --- |
| kill | the child's guard swallowing; F24 #1 held back; the child killed (`TerminateProcess`); F24 #2 reached the test window. Keydowns: 1 |
| stall | the child's hook sleeping 1.5 s per event inside a 3 s swallow window: Windows timed it out and passed both F24s on. Keydowns: 2 |
| blip | a real blip on the test window: F24 #1 inside the press held back; an exception in `press()`; afterwards not swallowing, and F24 #2 reached the window. Keydowns: 1 |

> **Verified (live):** swallow mode can't stick. Input flows again after the swallowing process is killed,
> while its hook is hung, and after an exception inside a blip. The hold times follow from the test's own
> waits (~0.3 s kill, ~0.7 s blip, the stalled hook's timeout per event); they weren't clocked.

Next: W3, W4 and W6, with GRB, in the background.

**The blip checks (live, 2026-12-04, 12:34–12:38, SylDesk, vanilla; on `d865acf`).** The maintainer said
"Run the blip checks"; the hub launched GRB (pid 45348) through layer 1's watch. Run dir
`D:\GRB_Backups\harness-runs\20261204-123435_blips`, with a read-only foreground log (20 ms) beside it.

| Check | Result |
| --- | --- |
| launch (D3) | `await-game --background` gave the front back to the maintainer's window for Connect's window (0.19 s) and for GRB's splash. **Then GRB's main window held the front for 53 s** (until the maintainer clicked into their window) |
| **W3** | **Passed:** blip 1 at the title held the front 1.0 s; pad A passed the title (connecting followed) |
| **W4** | **Failed, a finding:** 20 blips at character select, each 1.7–2.8 s, ~4 s apart, ~80 s in all. **The busy spinner never cleared:** the click frames show it still turning at click 20, and the card's popup never showed, so nothing was pressed and the step ran out of ready tries (`did_not_arrive`) |
| W6 | **Not done:** the maintainer's one Shift tap (on the beep cue) fell inside those 53 s, not inside a blip |

> **Verified (live):**
> - a blip with pad A passes the title. **But** the pad was plugged (the run's start, ~756.1 on the
>   epoch clock) and the title came up (~756.5) while GRB held the front (728.99–782.35), so this run
>   doesn't show that either works with GRB behind;
> - with only short blips of focus, character select doesn't finish loading. With GRB in front
>   continuously (11:13) the spinner was gone within ~25 s; here it was still turning after ~80 s of 2 s
>   blips.

> **Inferred:** character select's loading needs GRB focused, continuously or for longer than a blip. It
> doesn't progress, or starts over, while GRB is in the background.

**A flaw in the focus keepers (layer 2's).** Verified from the foreground log and await's `index.jsonl`:
- GRB's main window is its own window (`ScimitarEngineWindowClass`), apart from its two splash windows
  (`ScimitarSplashScreenWindow`). It took the front 20 s after the splash.
- `await-game --background`'s keeper tried once, about 0.2 s later, and was refused: the front went to
  no window for 0.2 s, then back to GRB. It had marked the window as handled before trying, so it never
  tried again. await-game ended on "ready" 0.5 s later. (The old notes' "the splash, resized" was wrong.)
- Nothing kept the front for the ~26 s between await-game's end and the run's start.
- The run's keeper then started with GRB already in front, had no window of the maintainer's to return
  to, and treated that as their choice. So blips waited, and anything typed in those 53 s went to GRB.
  Only one Shift tap went there, at the title, and nothing came of it.

**The fix (built).**
- The launch keeper is now the run's own keeper (`Keys._keep_decide`), on its own 50 ms thread, with a
  guard that only listens. Every time a launch window takes the front by itself it's sent back, and a
  refused give-back is tried again each second. A click on a launch window or on a window picker,
  Alt+Tab, or the front coming from a picker is the maintainer's choice, left alone until they leave it.
- Neither keeper takes a GRB or Connect window for the maintainer's (`_game_window`). The keeper thread
  can see a new launch window a tick before await-game tells it the window is one of the launch's.
- A run that starts with GRB in front sends it back to the maintainer's topmost app window
  (`_their_window`: the z-order, filtered roughly as Alt-Tab lists windows). GRB in front at the start
  is no choice the run can see, so it's sent back once; a click on it afterwards is their choice.
  A read-only look on SylDesk, with GRB up behind: it skipped 25 overlay and tool windows above the
  maintainer's window and picked theirs.
- Selftest `--no-window`: 44 passed, 1 skipped (the background check now covers both keepers).

**The second reader on the fix** (a read-only review subagent, given the code; all fixed):
- **Confirmed: blind before any launch window.** With nothing listed yet, the launch keeper didn't follow
  the maintainer's window at all, so it could give the front to a window they had left. Now it follows
  their window from the start.
- **Confirmed: a choice dropped on GRB's next window.** await-game lists windows every 0.5 s and the
  keeper looks every 50 ms. When GRB's main window took the front from a splash the maintainer had
  clicked, the keeper saw an unlisted window, forgot the choice, and sent GRB back. Now any GRB window
  counts as GRB (`_grb_window`), for a choice and for a click. Connect's windows don't: the maintainer
  may be using one.
- **Plausible: give-backs with no limit.** Give-backs that GRB undoes now back off to 2, 4, then 8 s
  apart, and reset after a quiet spell.
- **Confirmed: their window gone.** When the window the keeper would give back to is gone (a dialog that
  closed, say), it now falls back to their topmost window instead of leaving GRB in front. A minimised
  window of theirs still leaves GRB there, as designed.
- **The pick.** `_app_window` now skips off-screen windows, and skips owned popups only when the owner is
  shown. A window disabled under a modal dialog gives the front to that dialog.
- **The tail.** await-game's keeper keeps on 5 s after "ready", and the await loop no longer waits on a
  give-back.
- **The selftest** now runs the run's wiring through `_keeper_arm`, and tests a refused give-back and the
  back-off. Four mutations, each putting back one old line, all fail the check.

**To check at the next live window** (inferred risks, not seen yet). With the fix, GRB stays behind
from its main window on:
- does the title still come up with GRB behind? (Character select doesn't load there.)
- does GRB take a pad plugged while it's behind?

**Open, with the hub and the maintainer:** how character select is crossed in the background route.
- **A:** one announced foreground hold there (≤ ~30 s, the maintainer hands off).
- **B:** a probe of what holds the loading.
- **C:** the background route stops before character select.

**Probe B (live, 2026-12-04, ~12:55, SylDesk, on `2d0b0d5`).** The maintainer said "do (b) now" (via the
hub) and went hands off. Same GRB (pid 45348), at character select, behind the maintainer's window since
W4 (~16 min). Run dir `D:\GRB_Backups\harness-runs\20261204-hold-b`: `hold.json`, the frames, and the
path's run under `path\`.
- **The probe** (a scratch script; nothing new in `grb_drive.py`):
  - one frame with GRB still behind;
  - `acquire()` (foreground mode, the guard first, nothing injected), then a hold of up to 45 s, a frame
    every 0.5 s;
  - once the spinner was clear, the foreground path's `character`, `load-world` and `settle` steps,
    with all their gates (`grb_drive.py run`);
  - the front back to the maintainer's window unless the world loaded.
- **The spinner** is read as the count of cyan pixels in its ring, mid-screen (0.47–0.53, 0.44–0.56 of
  the client area). Calibrated on the earlier frames: busy 274–303, ready 0.

| What | Result |
| --- | --- |
| before the front | **character select had finished loading in the background**: no spinner (cyan 0; checked by eye), the operator model up, GRB at 20 fps (its background limit) |
| the hold | clear at the first look (0.21 s after the front came), so it ended there |
| the character step | 10 gate looks over ~41 s, each with the pointer on the card and the 4 px wiggle. **The card's popup never showed**, so nothing was clicked (`not_ready` each time). In W and in the done run it showed by the second look |
| the stop | `real_input`: **one mouse move, not injected** (`flags` 0, `extra` 0), **at exactly our pointer** (`from_ours_px` 0.0), with no movement |
| after | no world; the front went back to the maintainer's window; GRB still at character select, behind |

> **Verified (live):** character select finishes loading with GRB in the background, given time: not
> within W4's ~80 s of blips, but within ~16 min. W4's "never clears" holds for those 80 s only.

> **Inferred, not checked:**
> - **The popup.** Why it never showed is open. GRB had sat behind for ~16 min, its pad was unplugged
>   at the end of the blip checks, and it was given the front by `take_focus` alone. Each of those
>   differs from W and the done run.
> - **The zero-movement move.** Either GRB warping its cursor (SetCursorPos) or a tiny bump of the
>   mouse; nothing here tells which. The guard counts any unmarked event as a touch, which is as
>   designed.

**Then:**
- the maintainer, in this session, said "Yes, one click": one click gated on the spinner, not on the popup;
- the hub then relayed the maintainer's later "build the spinner gate and leave GRB parked" and "build the
  guard exception too".

The click was never run. GRB 45348 stays parked at character select, untouched.

**The spinner gate (built, offline).** A step's `"press_when"` names ready checks (`READY_CHECKS`); the
character steps of `launch-to-world-pad.json` and `launch-to-world-bg.json` use `["charsel_loaded"]`
instead of `"press_on": ["charselect_hover"]`.
- **`charsel_loaded`** (`charsel_busy()`) needs two things on each look:
  - **no cyan spinner ring:** 0 px with g > 150, b > 150, r < 110 in `SPINNER_BOX` (0.47–0.53, 0.44–0.56);
  - **the operator model up:** at least 30 % of `MODEL_BOX` (0.44–0.56, 0.12–0.40) lit, meaning luma above 40.

  Both are needed because two busy looks are on record:

  | Frames | Ring px | Model lit |
  | --- | --- | --- |
  | the 04:28 record's busy (00141–00151) | **0** | **0.0** (no model) |
  | M3b, the 07:00 m3a, W (first look) | 268–303 | 0.0 |
  | W click 1, the blip checks (20 frames) | 274–308 | ~0.53 |
  | every loaded frame (the record's plain and hover frames, W click 2, probe B, the 07:00 windows) | **0** | **0.51–0.64** |

  The cyan count alone would have passed the record's busy look.
- **Held:** `READY_HOLD` (3) looks in a row, `READY_HOLD_GAP_S` (0.15 s) apart.
- **Before each try, looks only.** Each try first waits up to `"ready_wait_s"` for that, with looks only:
  nothing is sent, and in the background route there's no blip, so GRB loads behind the maintainer's
  window without a single focus grab. A try that isn't ready sends nothing; after `"ready_tries"` the
  step stops (`did_not_arrive`, "never ready").
- **The gate re-checks.** It looks 3 more times right before the button goes down. The other gates on the
  click stay as before: the guard saw the move, the spot re-check, GRB's window under the point, the
  heartbeat. The retries stay too.
- **The budgets:**
  - the pad path: 15 tries × 4 s (~60 s);
  - the background path: 20 tries × 15 s (~5 min; loading behind is slow);
  - a run's input deadline now counts ready waits.
- **Not the popup:** GRB's hover follows its own cursor; probe B never saw it on a loaded screen, and the
  click never needed it (08:05, M3b, the done run).
- **Tested (offline):**
  - **Selftest** `--no-window`: 46 passed, 1 skipped. `charsel_busy` on synthetic frames, plus the engine:
    3 ready looks in a row, then the gate's 3; one ready frame between busy ones isn't enough; busy again
    at the gate is tried again; never ready sends nothing.
  - **`replay_record.py --today`: 17/17**, with three new cases on today's frames:
    - `today_busy`: busy, then loaded with no popup; 1 click;
    - `today_bg`: the same on the background path; 1 click;
    - `today_stuck`: busy throughout; never ready, 0 clicks.

    Each busy case must also show that the gate waited (`not_ready` > 0).
  - **`pointer_ignored`** now clicks 3 times and stops, since the click no longer needs the popup.
  - **`replay_s1a.py`:** 7/7.
  - **The fake's frame size.** Today's frames are served at full size: halved, today's busy frames read
    `unknown`, so a first run passed `today_busy` without the gate ever seeing busy.

**The zero-move guard exception (built, offline; to be reviewed before any live run).**
- **The rule.** One unmarked mouse event is ignored, and kept as `ignored_warp`, only when all of these
  hold:
  - it's a move, not injected and not marked;
  - its point is the last point the mouse hook saw, so it moves nothing;
  - that point is exactly our own last marked mouse point;
  - it comes within `WARP_WINDOW_S` (5 s) of our last marked mouse event.

  An ignored warp isn't counted toward `MOVE_TRIP`. Past `WARP_CAP` (20) in a guard's life, which is one
  run, each one trips (`mouse-warp-cap`). A run's output carries `ignored_warps` (the count and the first
  ten).
- **Why 5 s.** Probe B's trip: the last gate frame at 942.76, so our last marked move, the wiggle back, was
  ~941.8–942.0; the trip at 945.439; our next move was due ~945.8. That's ~3.5 s after our last move, so a
  2 s window wouldn't have covered it.
- **What it lets through:** zero-movement moves at our point, within 5 s of our own move. Live, that is GRB
  (inferred) or a mouse reporting a move without motion. They move nothing, so they can't move the cursor
  away from our point. A hand that actually moves the mouse moves the cursor, and trips as before.
- **What it doesn't:** buttons, the wheel, keys, injected events, any move that moves the cursor, a
  zero-move anywhere else, or later than 5 s. In a blip, a warp is still held back like any move, but it
  doesn't trip.
- **Note on probe B's trip.** The guard trips on the third unmarked move within 0.25 s (`MOVE_TRIP`), so
  probe B's trip was at least three such moves; the record keeps only the third.
- **Tested (offline):**
  - **Selftest** `--no-window`: 47 passed, 1 skipped. The new check feeds the hook made-up events:
    - three zero-moves at our point are ignored;
    - 1 px moves at and around it trip;
    - zero-moves elsewhere trip, and so do zero-moves 6 s late;
    - a button, the wheel and a key trip;
    - the 21st warp trips;
    - in a blip, a warp is held back but doesn't trip;
    - a foreign injected move isn't a warp.
  - **Mutations:** switching off the exception, the window, the zero-move test or the cap each fails the
    check.
- **The second reader** (a read-only review subagent, given the code): "nothing serious". Their reading of
  the worst case: across a run, a real hand can have at most 20 mouse events go uncounted (~20 ms of motion
  at 1000 Hz, ~160 ms at 125 Hz), then the run trips. Their suggestions, all taken:
  - **The real cursor too.** "Moves nothing" was judged by the hook's last point alone, which can be stale
    after events the hook missed, or pinned by a game. Now the cursor (`GetCursorPos`) must also be at the
    point. For hardware input the hook runs before the cursor moves. The process is per-monitor-v2 DPI
    aware (`set_dpi_aware`), so both are physical pixels.
  - **The evidence.** Probe B's trip record kept only the third of at least three moves, and
    `from_ours_px` is the distance from our point, not from the previous event. So it doesn't prove all
    three moved nothing. Trip records now carry `from_last_px`, how far the event moved the cursor, and a
    `MOVE_TRIP` carries all its moves (`moves`), so the next live trip answers that.
  - **Every command reports.** Every command's output, not only `run`'s, now carries `ignored_warps`
    (`emit`, from every guard of the process).
  - **Background mode.** Between blips the exception is off (`warp_ok`): after a blip we put the pointer
    back with a marked move, and the maintainer's own zero-moves there would otherwise use up the cap.
    It's on only inside a blip.
  - **Left as is.** An ignored warp still reaches GRB, and doesn't count as the maintainer's input for the
    quiet gap (`blip()` also checks `idle_s()`); the cap bounds both.
- **Re-tested:** selftest 47 passed, 1 skipped, with two more cases (the cursor elsewhere; switched off)
  and the blip and `_keeper_arm` switching it. Seven mutations each fail the check: the exception, the
  window, the cursor check, the zero-move test, `warp_ok`, the blip's switch-off, the cap.
- **Not yet:** any live run. It waits for the maintainer's go.

**The character-select retest (live, 2026-12-04, ~13:51, SylDesk, on `08fae9b`).** The maintainer said "Yes,
hands off" in this session. Same parked GRB (pid 45348); the probe script as before, with the committed
path's character step (`press_when charsel_loaded`) set to **one** click (`retries` 0), then `load-world`
and `settle`. Run dir `D:\GRB_Backups\harness-runs\20261204-retest-gate`.

| What | Result |
| --- | --- |
| the gate | passed at once: loaded (cyan 0, the model up), 0.26 s after the front came |
| the click | one click on the card (gate frame `00_character_click1.png`, epoch ~670.1); nothing tripped, no ignored warps |
| after it | **character select stayed 12 s** (`did_not_arrive`). The stuck frame (~683.7) shows **the card highlighted and its popup open** (Select, Delete character) |
| after | the front back to the maintainer's window; GRB at character select with the popup open |

> **Verified (live):** the spinner gate let the click through on a loaded screen; our click landed on the
> card. A first click on the card only highlighted it and opened its popup.

> **Inferred:** loading the character takes a second click (or Select) once the card is highlighted. That
> fits every earlier run:
> - the done run needed 2 attempts;
> - at 11:13, the "first click on the spinner" plus a second loaded;
> - at 08:05, one click loaded, plausibly because the card was already highlighted by the maintainer's
>   real mouse resting there.
>
> The popup was never a sign that GRB was ready. It's the card's selected state.

- **The classifier.** It read the stuck frame, popup open, as plain `charselect`, not `charselect_hover`, so
  the reference for the popup doesn't match today's popup (its position or look differs from the record's).
  A two-click step that waits for the popup needs a reference or a detector for it.
- **A stray toast.** The click frame shows a desktop notification (the Claude app's) at GRB's bottom-right.
  It was nowhere near the card. One over the click spot would have blocked the click (`click_blocked`),
  as designed.

**The second click (live, ~13:56).** The maintainer said "Yes, one more click"; the same probe, one click.
Run dir `D:\GRB_Backups\harness-runs\20261204-retest-click2`.
- No world again. The front went back to the maintainer's window, and GRB is at character select with
  the popup open.
- But the second click wasn't tested: **the popup had closed while GRB was behind.** The frame before the
  front was taken (GRB behind, 20 fps) shows no popup and no highlight, and so does the click's gate
  frame. Our click was a first click again: the stuck frame 12 s later shows the card highlighted and the
  popup open, as at 13:51. Nothing tripped; no ignored warps.

> **Verified (live):** the card's selection (the highlight and its popup) resets when GRB loses the front.

> **Inferred, still to test:** a second click within the same stretch in front loads the character. The
> test: the click, ~1.5 s for the popup, the click again, in one hold (or one blip). The same toast sat at
> GRB's bottom-right again, away from the card.

**Two clicks in one hold (live, ~13:58).** The maintainer said "Yes, two clicks". The same probe, with the
character step's send ending `click:0.209,0.159 wait:1500 click:0.209,0.159`, each click through every
gate, no retry. Run dir `D:\GRB_Backups\harness-runs\20261204-retest-2clicks`.

| What | Result |
| --- | --- |
| click 1 | its gate frame (~063.1) shows **the popup already open** and the card highlighted. This time the selection had lasted the ~1.5 min behind |
| then | connecting by the second click's gate (~066.3): **click 1 loaded the character** |
| click 2 | refused by its gate (`screen_changed`: "connecting" before the button): nothing pressed, as designed |
| after | the probe gave the front back (it only knew "world or not"). A read-only printwindow look (nothing sent) found GRB **in the world by ~120.3, loaded with GRB behind**, in under a minute from the click. GRB 45348 stays in the world, behind |

> **Verified (live):**
> - a click on the card **loads** when the card's popup is open at click time, and **only opens it**
>   otherwise (13:51, 13:56; here);
> - **the world loads with GRB in the background**, in under a minute from the click.

> **Inferred:** whether the selection lasts while GRB is behind varies (closed after ~4.5 min at 13:56,
> open after ~1.5 min here). Perhaps it's GRB's own cursor, which the hover follows, still on the card or
> moved off. A path can't count on either.

**What the character step needs (a proposal, not built):**
- **Two clicks in one hold, one blip in the background route:** click, ~1.5 s, click again. Whichever
  click finds the popup open loads.
- **Arrival on the gate:** if the screen has already moved on to one of the step's `until` screens
  (connecting, loading), the gate should count that as arrival, not stop the run (`screen_changed`).
- **Kept:** the spinner gate and every click gate. The step's retries, each a new hold or blip, stay as
  the fallback.

**The two-click step (built, offline; the maintainer: "Yes, build it").** Built from the proposal above,
with one finding that reshaped it.
- **`classify` costs ~0.8 s per full-size frame** (timed on 2026-12-04's frames; `charsel_busy` ~24 ms).
  That's most of a blip's 1.7–2.8 s (the blip checks).
  - **A bug, caught before any live background run:** the spinner gate's in-blip check took 3 looks
    (~2.7 s), which would have overrun the blip's 3 s swallow window every time.
  - **Two gated clicks don't fit in one blip** (~0.5 s settle + ~0.4 s of moves + 2 × ~0.9 s gates is
    ~2.7 s before any pause).
- **The gate's hold:** one look, not three, when the step's ready wait (3 looks from behind, nothing
  sent) passed within `READY_FRESH_S` (5 s), and always inside a blip. Otherwise three, as before.
- **Arrival:** a gate that finds the screen already on one of the step's `until` screens (connecting,
  loading) presses nothing and counts it as arrival (kind `arrived`, `arrived_early` in the step's log). The
  step then looks for its goal as usual.
- **Moved on (found by the replays):** right after a click that loads, the first frame is a fade
  (`unknown`; the record's 00209, with `loading` from 00210). If an earlier press of the same try already
  went out, a gate that sees the screen changed presses nothing and leaves it to the step's look for its
  goal (kind `moved_on`). The first press of a try still stops on a changed screen, as before.
- **A ready run finishes (found by the replays):** a look costs ~0.8 s, so 3 ready looks in a row may not
  fit a try's window, and the count started over each try, so a ready screen could miss forever. A run in
  progress now finishes past the window (at most 2 more looks).
- **`launch-to-world-pad.json`:** two clicks on the card in one hold, `click … wait:1500 click`. Whichever
  click finds the popup open loads.
- **`launch-to-world-bg.json`:** one click per blip. The next try, a new blip, comes after 6 s
  (`timeout_s`, was 12) and clicks again while the popup is likely still open. That it stays open for 6 s
  behind is **inferred** (it lasted ~1.5 min once and not ~4.5 min once); the live background run will tell.
- **Tested (offline):**
  - **Selftest:** 47 passed, 1 skipped. The press_when check covers:
    - the one-look gate; the 3-look gate when the wait is stale; one look in a blip;
    - two clicks while the screen stays;
    - arrival when the first click already loaded;
    - `moved_on` after a fade;
    - a ready run finishing past a short window.
  - **Mutations:** arrival, the fresh shortcut, the in-blip shortcut, `moved_on` and the run finishing each
    fail the check.
  - **Replays:** `replay_record.py --today` 18/18 (the second click refused by `moved_on` where the record
    fades); `replay_s1a.py` 7/7.
  - **The replays' fake GRB** now has today's two-click card (`two_click`, today's popup frames). The
    cases:
    - `today_busy`: busy, then two clicks in one hold; loads;
    - `today_selected`: the popup already open; one click loads, and the second's gate arrives;
    - `today_bg`: two blips, one click each (after the fast gate below: two clicks in one blip);
    - on the record's one-click card, the second click's gate arrives (`happy` checks it);
    - `click_dead` and `pointer_ignored`: three tries of two clicks.

**The fast in-blip gate: two clicks in one blip after all (built, offline).** The hub pointed out a problem
with one click per blip: the selection did reset behind (13:56), so each blip's click could just reopen the
popup, forever. It asked for both clicks in one blip within the existing 3 s.
- **Measured** (2026-12-04's frames; the CPU at 96–100 % load from GRB in the world and the other sessions):

  | What | ms |
  | --- | --- |
  | `classify`, full size | ~150–250 (the earlier ~0.8 s was under heavier load) |
  | `classify`, half size | **~35–45** |
  | `charsel_busy` | ~7–24 |
  | printwindow grab (GRB) | ~20–28 |
  | PNG write, a full-size frame | ~110–130 |

- **Half scale is the references' own scale** (they come from the record's half-size frames). There it
  reads every screen right (loaded, the popup open, connecting, loading, the world, the title) except
  busy character select, which reads `unknown`. A third or a quarter of the scale is unreliable.
- **The gate in a blip** classifies at half scale and keeps that answer only when it is one of the step's
  own screens or goals. `unknown` and `gone` are never decided at half scale: any other answer gets the
  full-size look, as before. Busy, for instance, gets the full look and then `not_ready`.
- **Frames kept during a blip** (the click frames, the `seen_` frames) are held in memory and written after
  the blip, at the end of the step's send. Nothing is lost.
- **`launch-to-world-bg.json`:** two clicks in one blip again, `point … wait:100 mouse:4,0 wait:80
  mouse:-4,0 wait:300 click … wait:1000 click`.
- **The in-blip time,** through the real `run_path` gate code on today's frames (loaded, then the popup,
  then connecting), with each grab padded by 22 ms, at 100 % CPU:
  - the press: **1.69–1.72 s** (3 runs, both clicks out, the step `ok`);
  - with the blip's 0.5 s settle and take_focus: **~2.27–2.30 s of the 3.0 s window**.

  `SWALLOW_MAX_S` stays 3 s.
- **Tested (offline):**
  - **Selftest:** 48 passed, 1 skipped. The new check covers the trusted half-scale answer, the full look
    when the half-scale answer isn't one the gate may decide, and no frame written before the button in a
    blip.
  - **Mutations:** no half-scale look, `unknown` trusted, and no deferral each fail the check.
  - **Replays:** 18/18 with `--today` (`today_bg`: two clicks in one try), S1a 7/7.
  - **Inferred, not seen live:** that the second click 1 s after the first finds the card selected. Today's
    clicks were 1.5 s apart (13:58); GRB is in the world, and nothing was sent today to measure it.

**The modded install's first look (live, read-only, 2026-12-05, SylDesk).** From 2026-12-05 layer 2 runs
on the **modded** install (184 mods, build 25349072): the maintainer restored their mods to play and
dropped the kilt-specific tests. So everything calibrated on vanilla needs a re-check: the reference
screens, `charsel_busy` (the cyan ring box and the model-lit box were fitted on the vanilla operator) and
the world detector. With the maintainer's go, a read-only watcher rode along. It sent nothing and took no
focus; it used printwindow grabs only.
- **The plan:** ten looks at the GRB already running (the maintainer playing, GRB in front), then the
  maintainer's next launch from the title to the world, with each look classified at full and half scale
  and the spinner gate's marks on character select.
- **What it got:** only the first part.
  - The running GRB read `world` on all 10 looks, at both scales.
  - GRB closed about 27 min after the watch began.
  - No new launch came within the watch's 4 h, so the title, character select and loading on modded
    are **not yet seen**. Neither is `charsel_busy` on the modded operator.
- **The world detector on modded: it passes, but the arrow's margin is thin.** The frame is a night
  scene, the operator prone in jungle with the HUD on. The minimap's three cues, against the floors
  (ring ≥ 0.40, arrow ≥ 0.02, around ≤ 0.05):

  | Frame | Scale | ring | arrow | around |
  | --- | --- | --- | --- | --- |
  | modded, night (2026-12-05) | full | 0.812 | **0.040** | 0.0 |
  | modded, night | half | 0.479 | **0.035** | 0.0 |
  | vanilla, day (2026-12-04, 13:58 retest) | full | 0.823 | 0.216 | 0.0 |
  | vanilla, day | half | 0.573 | 0.235 | 0.0 |

  Every other reference screen fails by far (corr ≤ 0.10 on both frames).
- **Why the arrow reads low (verified from pixels; the cause behind it is inferred).**
  - The player arrow on this frame points up-left, not up: the map turns with the camera, and the
    arrow shows the operator's own facing. A prone operator looking around isn't facing the camera's way.
  - Most of the arrow is a darker blue that fails the test's `B > 140`. Only its bright core passes.
  - In the same box, a relaxed test (`B > 110`, `B > R + 60`, `G > R + 20`) reads 0.132 full and 0.142
    half; the vanilla frame reads 0.251 and 0.266.
  - Whether night, a mod's HUD or a post-process makes the arrow darker isn't known from one frame. A
    fine checker pattern lies over the whole modded frame.
- **What it means for the gates:** nothing breaks today. The fast in-blip gate keeps a half-scale answer
  only when it is a screen it may decide. A world frame that misses at half scale gets the full-size look.
  A miss at both scales would read "not world" (fails closed): a run would wait or time out, not press
  wrongly.
- **Not changed:** the detector's colour test. Two frames are too few to retune it, and `around` uses
  the same test, so loosening it could let blue water on the map through. Next: keep modded world frames
  (day and night, several facings) on the next window, then retune with the `around` check alongside.
- **Run dir:** `D:\GRB_Backups\harness-runs\20261205-modded-watch` (`watch.json`, the first world frame).

**The modded install's first launch, watched (live, read-only, 2026-12-06, SylDesk).** The watch was re-armed
on the maintainer's go and caught their next launch. They clicked through themselves. The watcher sent
nothing and took no focus; it used printwindow grabs only.
- **The ride:** GRB pid 35296.
  - The main window was found, and the first look came at 99 s into the watch.
  - The title came at 113 s and the world at 187 s, so about 74 s from the title to the world.
  - The watcher then took 20 world samples, one a minute, over ~19 min of play, until GRB closed.
- **Run dir:** `D:\GRB_Backups\harness-runs\20261206-modded-watch2`. The frames show the character
  name and stay out of the repo.
- **Every screen reads the same at full and half scale** (the launch's 58 looks):

  | Screen | Looks | Reads |
  | --- | --- | --- |
  | before the title (ReShade's compile screen, black) | 16 | `unknown` |
  | the title | 13 | `title` |
  | connecting | 2 | `connecting` |
  | loading | 18 | `loading` |
  | character select | 4 | `charselect` |
  | the world | 5 | `world` |

  The modded title, connecting and loading screens match the vanilla references as they are. Nothing new
  is needed there.
- **ReShade 6.6.2 is on the modded install (verified).** Its banner is on the first frames: "Compiling
  (123 effects remaining)", with an update notice. Its effects are in every printwindow frame. The fine
  checker pattern noted on 2026-12-05 is most likely ReShade's (**inferred**).
  - The harness never sends Home, ReShade's overlay key.
  - The compile adds about 10 s of `unknown` before the title.
- **Character select: the spinner gate would have stalled on the modded operator (found, fixed offline).**
  - The maintainer clicked within ~5 s, so there are 4 looks.
  - **The busy look** shows no model, and a grey ring at about (0.50, 0.62). That ring is outside
    `SPINNER_BOX`, so ring_px reads 0. Vanilla's 04:28 record shows the same grey ring with no model: this
    is not new.
  - **The model cue caught the busy look** (lit 0.0).
  - **The loaded looks read lit 0.25, then 0.31** at the old luma > 40. The modded operator wears a black
    mask and a dark top. Under the old floor of 0.30, the first loaded look read busy. With the 3-look
    hold, a run could have waited out its tries on a ready screen (**inferred**; nothing was clicked).
  - **The fix:** "lit" is now luma > 12 (`MODEL_LUMA`), with a floor of 0.10. The cue values, per group:

    | Character select frames | n | lit (> 40) | lit (> 12) | luma SD |
    | --- | --- | --- | --- | --- |
    | busy, no model (vanilla 04:28, blip click 1, modded t157) | many | 0.0 | 0.0 | ~0.7 (box max luma 5) |
    | vanilla loaded (probe B, the retests, the record's) | 69 | 0.52–0.64 | 0.58–0.70 | 62–74 |
    | modded loaded (t160) | 1 | 0.249 | 0.486 | 29.4 |

  - **The 0.03–0.07 frames.** The record has frames between those (lit 0.03–0.07), but they are the title
    and a loading screen with hints. The check only judges frames classified as character select
    (`wait_ready`), so they never count.
  - **The cyan ring cue stays:** busy with the model up (M3b, W, the blips) is only seen by it.
- **The world on modded: 23 world frames, all `world` at both scales.**
  - **Minimap ring:** 0.82–0.97 full and 0.63–0.87 half.
  - **Around:** ≤ 0.015.
  - **Arrow:** 0.042–0.296 full and 0.048–0.325 half. Two samples read under 0.07 (0.042/0.048 and
    0.067/0.066), each with the arrow turned off upright, as on 2026-12-05 (0.040/0.035).
  - **Off-world (55 looks):** two samples were GRB's in-game Options menu, read `unknown` (correct). The
    ring reaches 0.30 at half scale on a loading screen (the docstring said ≤ 0.23), the arrow is 0
    everywhere, and the minimap is never seen.
  - The arrow's darker blue, turned, is likely ReShade's (**inferred**). Its floor of 0.02 holds on all
    24 modded world frames, with a minimum of 0.035. It is not retuned.
- **Tested (offline):**
  - **Selftest:** 50 passed, 1 skipped. Two new checks:
    - a dark outfit (luma ~24) reads ready, and an empty box at luma 5 reads busy;
    - a dark model filling a quarter of the box reads ready, which pins the floor below 0.25.

    Without the second check, every frame on hand reads 0.0 or ≥ 0.48 at luma > 12, and no test told 0.10
    from 0.30.
  - **Mutations:** each of these, in a copy, fails the selftest:
    - the old floor (0.30) alone;
    - the old luma (40) alone;
    - both together, which is the old check. This one also fails the replay on the real modded loaded
      frame (`charsel_busy says {'model_lit': 0.25}, expected loaded`).
  - **`replay_record.py --today`:** 18/18. It now also checks the two modded frames (t157 busy, t160
    loaded) when present: `modded_frames_checked: 2`.
  - **`replay_s1a.py`:** 7/7.
- **The watcher** is `watch_launch2.py` (the session's scratch). It waits for a GRB main window, then
  takes a look a second to the world. Each look gets full and half classify, the minimap at both scales,
  and the gate marks on character select. Then one world sample a minute, rewriting `watch.json` after
  each saved frame.

## 4. The hem metric (v2)

The memory probe (layer 3) measures the hem directly, and its `ratio_to_rest` is the harness's
verdict. This metric is the cross-check, read from frames. A disagreement between the two is
reported, not resolved. Its one unforgivable failure is a confident `hangs` on a hem that rose,
because that would "confirm" a wrong "no change".

### 4.1 Method

1. **Calibrate once on vanilla**, from frames of the same size the runs will have. The simplest way
   is `run --script kilt-motion` without `--baseline`, then
   `hem --frames <run>/motion --roi x,y,w,h --sample x,y,w,h [--bg x,y,w,h] --save-baseline base.json`.
   - The **ROI** covers the character from the shoulders to the feet.
   - The **sample** box sits in the middle of the kilt.
   - The **bg** box defaults to the bottom 15 % of the ROI.
2. **Colour model.** A 16×16×16 RGB table, built first from the sample box against the bg box. It
   is then rebuilt on the kilt that first model finds, against everything else in a search window
   (the ROI widened by half its width each side). That second pass drops the trouser- and
   torso-coloured bins, which is what fooled v1.
3. **Finding the kilt.** The kilt is the most rectangle-like stack of wide rows near where vanilla's
   was. Legs, grass blades, HUD slivers and a same-coloured background blob are cut away by width
   and by robust edges. It is re-centred on every frame.
4. **Per frame:**
   - the top and hem rows, and the waist width;
   - **drop** = (hem − top) / width, which holds still when the camera moves sideways or changes
     distance;
   - the registered band coverage, the colours just under the hem, and the flare (a skirt is widest
     at its free edge);
   - the frame-difference energy around the hem.
5. **Settled frames only.** Position statistics come from the static phases (everything but walk,
   sprint, move, run and the camera `turn`, and since §4.4 also `stop` and `settle`, where GRB's camera
   is still catching up). Within those, only frames whose hem energy is near the
   burst's calmest quarter count, so a sway still dying down doesn't widen the threshold.
6. **Lighting.** A run's change in brightness and colour temperature is undone by a per-run channel
   gain, found by search and checked against the kilt's shape.
7. **Verdict.**
   - `rides_up`: the drop is shorter than vanilla's by more than max(5 %, 2.5 × vanilla's sway); or
     the hem sits higher in the ROI by more than max(0.04, 2.5 × sway) plus the scale change; or
     under half of vanilla's hem band is still covered.
   - `hangs`: none of that.
   - `unclear`: for example, the whole kilt moved up with its length and shape intact, which is a
     camera pitch or a full float that no flare cue tells apart.
   - `indeterminate`: one of these:
     - the kilt wasn't found;
     - it is cut by the frame edge;
     - the hem sits on the ROI's bottom edge;
     - the camera distance is off by more than 30 %;
     - the hem is raised over something that isn't what vanilla had under it (grass, a prop);
     - since §4.4, instead of a `hangs`: the kilt's top sits on the ROI's top edge where vanilla's was
       inside it (the torso or the pack may be in the mask).
8. **Exit codes.** `hem` exits 0 on `hangs` or `rides_up` and 1 otherwise. In
   `run --script kilt-motion` the verdict sits in `metric.verdict` and does not set the exit code. A
   v1 baseline is refused (exit 2): recalibrate.

### 4.2 What it has been checked on (synthetic only)

> **Verified (synthetic):** a subagent drew 53 stress cases across nine groups: shift and scale,
> lighting, kilt colour, occluders, ride and float, sway, edges, camera pitch, a tall ROI. A second
> seed gives the same totals.
>
> | | v1 | v2 |
> | --- | ---: | ---: |
> | right verdict | 33 | 50 |
> | no verdict (`unclear` / `indeterminate`) | 10 | 3 |
> | **confident wrong verdict** | **10** | **0** |
>
> v1's wrong verdicts included a `hangs` on a 15 % ride when the kilt's colour was close to the
> trousers', or black. A drab kilt over drab trousers is the most likely real look. They also
> included a `rides_up` from a ±25 % lighting change, and a `rides_up` from a camera pitched 12 px
> higher.

> **Verified (synthetic), the boxes:** v1 calibrated with ROI and sample boxes that missed the drawn
> kilt passed its own two-halves check, then read a ridden-up burst as `hangs`. v2 on the same wrong
> boxes still passes the self-check. It then answers `indeterminate` for a vanilla burst and
> `unclear` for the ridden-up one, both exit 1. Wrong boxes now give "can't tell", not a wrong
> answer. Check `hem_mask.png` after calibrating all the same.

Still missed by v2:
- Cool, dim light plus a float gives no verdict, because most of the flipped cloth sits above the
  ROI.
- A camera pitched 12 px higher reads `unclear`, and from frames alone it can't be told apart from
  a full float. This is why the camera pitch must be pinned.

Speed: about 19 ms a frame at step 2 on a 300×500 ROI, so about 3 s for a 160-frame burst.

### 4.3 How robust it is (inferred until real vanilla bursts)

Every threshold is a first guess fitted on drawn frames. So is the frame model: flat shading, no
motion blur or TAA, and lighting as a simple gain. The first live vanilla bursts should give:

1. **A fixed protocol:**
   - the HUD off;
   - the camera pitch pinned before `#stand` by a saturating mouse move
     (`mouse:0,3000 wait:300 mouse:0,-600`);
   - one time of day;
   - one flat spot with a contrasting background.
2. **Three vanilla bursts back to back, and one from another session.** Their spread of `drop`,
   `hem_rel`, `band_cov` and `below_sim` is the real noise floor to set the thresholds from.
3. **`hem_mask.png` at stand, mid-sprint and late settle**, to see that the mask is the kilt alone.
   Add `--per-frame`, to see what the real kilt's flare looks like. Near 0 means the
   float-vs-pitch rule can't help.
4. **One burst with a deliberate camera change and one at another time of day**, to test the scale
   and lighting corrections on real frames.
5. **Layer 3's hem height for the same frames**, so an on-screen drop maps to a real rise.

### 4.4 Calibrated on real vanilla bursts (offline, 2026-12-04)

The day's pad runs filmed the operator in the Tactical Kilt in daylight, on the vanilla install. Of
the full `kilt-motion` bursts, only one shows her standing with the whole kilt in view:

| Burst | Session | What the frames show | Use |
| --- | --- | --- | --- |
| **B**, 08:28 (M4 after M3b) | 3 | standing, open ground, the whole kilt in view in every phase | **the baseline** |
| 05:12, the sprint probe (§1.15) | 1 | crouched until the sprint, then standing in `settle` and `settle2`; fog, darker | the other session |
| A, 08:08 (the first chain) | 2 | the camera pulled in close (a slope behind her); the kilt half below the frame | a framing check |
| D1–D3, 2026-12-03 (§1.12) | 0 | kneeling (crouched) throughout | a stance check |

**The baseline:** ROI `205,236,140,184` (waist to feet; half-size frames, 792×430), sample
`255,275,40,40`, the default bg. It's saved outside the repo as
`D:\GRB_Backups\harness-runs\hem-baselines\20261204-0828_standing-day.json`, with its mask.

**Found on the real frames:**
- **GRB's camera is still moving in `stop` and early `settle`.** In B, the hem's place in the ROI ran
  0.42–0.98 in `stop`, against 0.55–0.58 in `stand`. `settle` is off for its first ~15 frames, while
  the camera returns from the sprint view. Calibrated over the default static phases of the time, the
  drop spread 1.50–2.18 (p10–p90). **Now `stop` and `settle` aren't static by default** (`HEM_SKIP`).
  On `stand` and `settle2` the spread is 1.52–1.87, median 1.71, with the hem at 0.55–0.60.
- **The pack is the kilt's colour.** The colour model takes the backpack's coyote brown with the
  kilt's. A ROI from the shoulders lets the pack in as the kilt's "top". The ROI now starts at the
  waist.
- **A camera pulled in gave a confident wrong-reason `hangs`.** In A, with the kilt half below the
  frame, the mask's top sat on the ROI's top edge (0.01, against vanilla's 0.14). It measured the torso,
  got a vanilla-like drop, and answered `hangs` with exit 0. Right here by luck; in a modded run with that
  framing it would be the failure §4 can't afford. **Now a `hangs` needs the kilt's top seen inside the
  ROI**, else `indeterminate`. A `rides_up` is still allowed there, since a float pushes cloth upwards.

> **Verified (offline, on the real frames):**
>
> | Judged against B | Verdict | Why |
> | --- | --- | --- |
> | B itself, two halves | `hangs`, `hangs` | drop −7 % and +4 %; thresholds: drop 26 % shorter, or the hem 0.09 of the ROI higher |
> | B with the hem cut ~13 % shorter | `unclear` | drop −12 %; band coverage 0.63, under 0.7: no `hangs` |
> | B with the hem cut ~26 % shorter | `rides_up` | drop −24 %, rise 0.11 over 0.07, band coverage 0.21 |
> | B with the hem cut ~47 % shorter | `rides_up` | drop −49 %, band coverage 0 |
> | 05:12, `settle2` (another session) | `unclear` | "kilt longer than vanilla's": in the fog the mask runs into the legs and ground |
> | A, 08:08 (camera pulled in) | `indeterminate` | the kilt's top at the ROI's top edge (was `hangs` before the rule) |
> | D1, D3 (crouched) | `rides_up` | drop −33 %, −36 %, band coverage 0 |
>
> The cut hems are crude: the kilt's lower rows painted over with what lies just under the hem, in
> the static frames. They test the measurement on real textures, not real cloth.

What it means:
- **No confident wrong call** in these cases, and no `hangs` on a hem that rose, even by ~13 %.
- **A baseline holds for its own place and light.** Another session in fog read `unclear`, so the
  cross-check needs a vanilla burst from the same spot and light as the run it judges, ideally the same
  session. The harness's verdict is layer 3's either way.
- **A crouch reads as a ride**, the same direction as layer 3's crouch held (0.303). `prepare`'s
  standing check is what keeps it out of a run.
- **Inferred, for the integrator:** `stop` and `settle` follow a walk and a sprint, so the cloth may
  still swing there too. Layer 3's vanilla numbers differ for idle (0.758) and standing after moving
  (0.970). A standing median over `stand` and `settle2` alone might be the calmer one.

## 5. Live window log

**The window.** 2026-12-03, 13:43–14:00, SylDesk, granted by the hub with the maintainer's yes to
input.
- **The game:** GRB pid 55120 (DX11, windowed, 1584×861 client). A female operator in the Tactical
  Kilt, third person, in a jungle spot.
- **The maintainer** sat at the machine, hands off except where noted.
- **Frames** were at half size. Change is the mean absolute difference of a pixel sample (0–255)
  against the burst's first frame. A standing burst sits at about 8–12; a walk climbs to 29–41.

| Run | Time | Sent | GRB in front? | Result |
| --- | --- | --- | --- | --- |
| A | 13:43 | nothing: 5 frames each with `dxgi`, `bitblt`, `printwindow` | no | All three read GRB, with no repeats |
| B1, first try | 13:44 | nothing | taken | The guard thread died on its first 1 s re-hook tick: it read `msg.hwnd`, but ctypes names the field `hWnd`. The input side saw `guard_lost` and refused. Fixed in `b97a288`; a hooks-only check then held, with 3 re-hooks in 3.6 s |
| B1 | 13:45 | scan-code Esc ×2 (60 ms taps) | yes, taken | No menu. At 4.4 s the guard handed control back on real mouse moves (the maintainer tabbing out) |
| B2 | 13:48 | vk:Esc (120 ms) | yes, taken | No menu. The guard handed back at 2.7 s (the maintainer again) |
| B3 | 13:50 | W 1.5 s, Shift+W 2 s, mouse +300/−300 | yes, taken | No movement and no camera turn: change ≤ 10.6 |
| B4 | 13:52 | W 1.5 s, about 1 s after the maintainer's own click on the title bar | yes, clicked | **Walked**: change up to 29 |
| C1 | 13:53 | nothing: GRB not in front within 60 s, exit 5 `not_in_front` | no | Layer 3 sampled a standing operator |
| C1b | 13:55 | the full `kilt-motion`, about 20 s after a title-bar click | yes | **No movement**: change ≤ 15. Layer 3's buffer was flat for 40 s (ratio 0.859–0.865) |
| B5 | 13:57 | W 1.2 s, no click, cursor inside GRB's picture | yes | **Walked**: change up to 41 |
| B6 | 13:58 | `WM_KEYDOWN`/`WM_KEYUP` W posted to the window for 1.5 s; PrintWindow frames | no | No movement: change ≤ 10 |
| Q | 14:00 | `run --script quit --wait-exit 90`: `WM_CLOSE` | no | GRB exited after 3.0 s, with no dialog |

**Not run:**
- C2 and C3, and with them the vanilla hem baseline: it needs motion that lands.
- The selftest's window round, WGC, and the draft menu paths.

**The guard.** It did what it is for. Twice it handed control back on a real hand at the mouse, and
it never let an event out while its hooks were down.

**The frames** stayed outside the repo (in the session's scratch space). Layer 3's two samples are in
its own notes.

**A second window** the same afternoon (14:27–14:53, GRB pid 50792) tried a virtual pad. Its log is in
§1.8.

## 6. A slip to record

On 2026-12-03 between 12:00:31 and about 12:05:40, offline selftest and debug runs of this tool
popped a small topmost window and took focus about seven times, 2–5 s each. They overlapped a GRB
session that had started at 12:00:25. Every key went to the tool's own window, each one
focus-checked; nothing was sent to or captured from GRB. The hub was told at once. Since then the
selftest skips its window parts while any GRB process exists (`--force-window` overrides), and
`--selftest --no-window` runs only the logic checks, for a desktop someone else is using.

## 7. When the maintainer steps away

An unattended run is one the maintainer starts and then leaves alone: launch, then the path to the
world (§3.1), `prepare` (§1.14), `kilt-motion`, and `quit`. The guard stays as it is. Any real
keyboard, mouse or pad input stops the run at once, by design. That is how the maintainer takes
control back, and it is also why the machine has to be left alone while a run is going.

**How long.** About 2½ minutes, typically. Every step is bounded.

| Step | Typical | Bound |
| --- | --- | --- |
| launch → title | +30 s (S1a) | the path's first wait, 180 s |
| title → world (A, connecting, loading) | world at +93 s (S1a) | the path's step timeouts; its input deadline is their sum plus 60 s, ~13 min for `title-to-world-pad.json` |
| `prepare` | ~14 s standing, ~25 s prone | 100 s input deadline |
| `kilt-motion` | 17.3 s of motion, ~5 s saving | ~33 s with the 10 s focus wait |
| `quit` | 3.0 s (verified) | `--wait-exit`, 90 s |

**What to leave alone, and why:**
- **The keyboard, the mouse, and any other pad.** A key, a button, a wheel turn, or a few mouse moves
  in a row trip the guard (`real_input`). So does a bumped desk that nudges the mouse. A second
  pad's XInput slot counts too.
- **The front window.** GRB reads the pad only while it is in front (§1.8). Each input checks focus
  first, and anything that takes the front stops the run (`focus_lost`). That includes a launcher
  update or a UAC prompt.
- **GRB's client area.** The default capture, DXGI duplication, reads the screen. A window, a toast
  or an overlay over GRB is what the frames show. Windows' and Steam's notifications land at the
  bottom right, right over the minimap. There they hide the world check, and the run stops with
  `not_in_world` or `unknown_screen`. That fails closed, but the run is lost. **Do Not Disturb on**
  for the run avoids it (the maintainer's setting to change, not ours).
- **The window itself.** The capture rectangle is read once, when capture opens. A window moved or
  resized mid-command captures the wrong pixels (from the code: `open_grabber` keeps
  `target["client"]`).
- **The HUD stays on.** The path's last screen and every `prepare` press need the minimap.
- **The install and the saves** are never written by any of this, as always.

**Focus at the start.** Without `--take-focus`, each command waits up to 10 s (`--wait-focus`) for
GRB to be in front, then refuses (exit 5, `not_in_front`) with nothing sent. With it, the tool pulls
GRB to the front itself, but only when nobody has touched the keyboard or mouse for 2 s
(`IDLE_BEFORE_TAKE_S`). If someone is mid-sentence in another window, it waits for a click instead.
An unattended chain should pass `--take-focus`. GRB takes the front when it launches, but a
launcher or a toast may have taken it since.

> **Inferred, a gap for the integrator:** the display's sleep timer. A pad from the ViGEm bus
> probably doesn't count as user activity for Windows' idle timers, and whether GRB holds the
> display on is unknown. If the display turns off mid-run, DXGI capture fails (`capture_failed`),
> and that fails closed. A 2½-minute run fits under the usual timeouts. A whole unattended chain
> with repacking around it may not. The orchestrator, which owns the whole span, could hold the
> display on for that span (`SetThreadExecutionState(ES_CONTINUOUS | ES_DISPLAY_REQUIRED)`; it ends
> when the process ends), or the maintainer can raise the timeout. Not built here: one tool
> command is too short a span to be the right owner.
