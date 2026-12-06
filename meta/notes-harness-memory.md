# Notes: the harness memory probe — a cloth test's outcome as a number (2026-12-03)

Working notes for **layer 3** of the in-game test harness. Its job is to turn a cloth test into a
number instead of a judgement by eye. For the worn Tactical Kilt, the probe reads the cloth
simulation's particle positions from the running game and reports how far the hem hangs below
the waist, over time. The first customer is lane 2A STEP 1, which reverses the kilt's gravity.
STEP 1 asks one question: does the hem hang, or ride up?

The tool is [`tools/grb_memprobe.py`](../tools/grb_memprobe.py) (stdlib + ctypes). Its runtime
background is [`docs/15-runtime-and-photo-mode.md`](../docs/15-runtime-and-photo-mode.md):
BattlEye has been gone since 2023, and lane 5 has a Cheat Engine recon plan. The cloth background
is [`docs/11-cloth-and-physics.md`](../docs/11-cloth-and-physics.md) and
[`reference/cloth-section-types.md`](../reference/cloth-section-types.md). The harness as a whole
(layers 1–4, the orchestrator, the interface contract v1) is described in [`test-harness.md`](test-harness.md),
which the integrator owns.

> **Status (2026-12-03):** working on vanilla, verified across two launches.
> - The selftest passes 52/52, including the `asset` and `slots` commands (see
>   [Which cloth data did the game load?](#which-cloth-data-did-the-game-load-s1-and-beyond)).
> - **First launch** (SylDesk, the maintainer in game). The probe found the kilt's particle buffer,
>   read it while the character stood, walked and crouched, and built three locators.
> - **Second launch**, a fresh process the same day. The locator held:
>   - same ChangeList, read from the process;
>   - same vtable RVA;
>   - header signature found again.
>
>   A 90 s run then calibrated vanilla stand / walk / crouch (see
>   [Vanilla readings](#vanilla-readings)).
> - `kilt --seconds 10 --pid P` runs in about 32 s end to end. Locating takes 19–22 s.
> - An independent code review was run before the second launch, and its findings are fixed.
>   The most important: **no read ever touches a guard page** (see
>   [Reading safely](#reading-safely)).
> - **Not yet seen live:** the male kilt. Only the female one was worn.

## The number

```
hem_drop(t) = mean_z(waist particles) − mean_z(hem particles)      metres, +Z up
ratio(t)    = hem_drop(t) / hem_drop(rest pose)
```

- **Hanging** hem: ratio near 1. Standing on vanilla read 0.76 or 0.97, depending on the stance.
- **Riding** hem: ratio falls well below that.
- **Above the waist**: ratio goes negative once the hem passes the waist.

`kilt --seconds N` samples at `--hz` (default 10) and prints, for each of `hem_drop_m` and
`ratio_to_rest`, the mean, median, min, max, p10 and p90. `--samples` adds every
`[t, hem_z, waist_z]` to the JSON. `--run-dir` always writes them to `memprobe_kilt.json`.

For lining the samples up with other layers:
- `samples_file` is that file's absolute path, or null without `--run-dir`.
- `samples_t0_epoch` is the sampling loop's start; a row's epoch is `samples_t0_epoch + t`.
- A row whose sample wasn't valid has null `hem_z` and `waist_z`. So medians over the rows use
  exactly the samples behind `stats`.
- `rest.axis`, `rest.sign` and `rest.ratio` state the formula. With the default `--up z`, `sign`
  is +1 and `ratio = (waist_z − hem_z) / rest.hem_drop_m`.

The probe reports numbers only. The hang/ride-up threshold lives in the harness's run spec,
calibrated on a vanilla run with the same walk script (see [Vanilla readings](#vanilla-readings)).

**Which particles count.**

| Set | Male cloth | Female cloth |
| --- | --- | --- |
| Waist | the particles the rest file flags with `w = −1` | the top `max(6, V/10)` by rest Z (they carry no flags) |
| Hem | the bottom `max(6, V/10)` by rest Z | the same |

Using the cloth's own waist as the reference means the probe needs no skeleton read.

> **Verified (live):** the waist particles move as a rigid set. In every sample their mutual
> distances matched the rest pose (rigid score 1.0), standing, walking and crouching.

A sample counts as **valid** while that holds (±15 %, for 72 % of the pairs), which confirms the
buffer still holds this cloth. The hem is never constrained, so a hem flipped over the waist still
reads.

## The kilt's fingerprint (verified offline)

Decoded with [`motioncloth.py`](../tools/motioncloth.py) from SylDesk's staged vanilla cloths
(`D:\GRB_Backups\2026-11-30_lane2a\source\DataPC.forge\`). `python tools/grb_memprobe.py
fingerprint --pretty` prints it.

| Key | Resource | Body (§513) | V (§4354) | Tris (§4371) | §4363 w-flags | Rest Z range | Rest hem drop |
| --- | --- | --- | ---: | ---: | --- | --- | ---: |
| `male0` | `1733659004601` | `Sim_TP_Pants_Tactical_Kilt_LOD0_0x193A6210EBC_0` | 262 | 482 | 32 × `−1.0`, 230 × `0.0` | 0.465 – 1.110 m | 0.582 m |
| `male1` | `1733659004601` | `Sim_TP_Pants_Tactical_Kilt_LOD1_0x193A6210EBF_1` | 79 | 135 | 16 × `−1.0`, 63 × `0.0` | 0.479 – 1.105 m | 0.553 m |
| `female0` | `1733659031182` | `Sim_FTP_Pants_Tactical_Kilt_LOD0_0x193A6217691_0` | 262 | 482 | all `0.0` | 0.465 – 1.097 m | 0.588 m |
| `female1` | `1733659031182` | `Sim_FTP_Pants_Tactical_Kilt_LOD1_0x193A6217694_1` | 120 | 210 | all `0.0` | 0.478 – 1.095 m | 0.590 m |

> **Verified (bytes):**
> - §4363 `ClothVerticesCurrentPosition` is `Vector4[]`, padded to a multiple of 16 (272 for
>   V = 262, 80 for 79, 128 for 120). The padding entries are all zero.
> - The male `w = −1` particles are the top of the garment: Z 0.975–1.110 m on LOD0, 0.969–1.105 m
>   on LOD1.
> - Gravity is `(0, 0, −10)` in all four bodies, in all four copies (§4357 ×2, §4398 ×2).
> - `BodyTransform` (§3083) is the identity.
> - The rest pose is in model space, Z up, metres.
> - The six per-particle paint arrays (stored bare before each `ClothPackage`, see docs/11) hold
>   only `0` and `255`, except the sixth (Friction?), which holds a few in-between values.
> - Male LOD0's MaxDistance paint has 111 zeros, not 32. So the `w` flag is **not** the
>   MaxDistance paint.
> - The female LOD0 `ClothAABox` spans about ±1.2 m and Z −0.54 to 2.11 m, much larger than its
>   particles. Not explained.
> - **The STEP 1 cloths have the same fingerprint.** The eight staged `S1_gravity\…\1_-_Cloth_*.data`
>   files hold the vanilla rest pose and triangles, byte for byte, in all four LODs. Gravity is
>   `(0, 0, +10)` in all four copies. So the same locator measures both the vanilla run and the
>   STEP 1 run.
> - Each cloth resource's header carries its 64-bit file ID at byte 1
>   (`b9 0e 21 a6 93 01 00 00` = `0x193A6210EB9`). The probe reads the ID there, so it names a
>   positionally-named copy correctly.

## What GRB's memory holds (verified live, 2026-12-03)

Two launches, the same day: SylDesk, `GRB.exe` (DX11), vanilla install, female Ghost in the kilt,
solo. Every read was read-only. Most of the detail below is from the first launch; the second
launch confirmed the locator and gave the calibration.

> **Verified (live, second launch, a fresh process):**
> - **The build, read from the process itself.** The image's `ChangeList:7793716;Version:E450_1.24;`
>   string sits at RVA `0x50AA990`. The probe gets there by mapping docs/15's file offset
>   `0x50A8F90` through the PE section table.
>   - The PE header reads TimeDateStamp `0x64FF3174` (2023-09-11 15:25:40 UTC, matching the link
>     date in docs/06) and SizeOfImage `0x2038E000`.
> - **The locator survives a relaunch.**
>   - The vtable is still at GRB.exe+0x4B28850 (ASLR moved the base). Its guard passes, and the
>     ChangeList gate passes too.
>   - The `size + 0x13` header signature matched 52 and 81 times.
>   - The locator is again `vtable:slot0` on female LOD0.
>   - Ten cloth instances again, a different mix: V = 262, 120, 368 ×3, 168 ×3, 319, 88.
> - **The frame is root-anchored, not pelvis-anchored.** The waist's Z changes with stance:
>   - 0.936 m in the spawn idle;
>   - 1.056 m standing after moving;
>   - 0.472 m in a held crouch.
>
>   The hem stays at about 0.49 m in both standing stances.
> - **Single-frame spikes.** About one sample in 800 (one per run in both runs) shows the waist
>   0.47 m higher for one frame. The hem is unchanged, and the rigid check still passes. Medians and
>   p10/p90 ignore it; min and max don't.

> **Verified (live):**
> - **Access.** `OpenProcess(VM_READ | QUERY_INFORMATION)` works. The process had 10.15 GB of
>   private read-write memory, 3.5–3.9 GB of it resident.
> - **The particle buffer is `Vector4[]` (AoS, 16 B), in cloth-local space, Z up, metres.**
>   - Walking does not translate it, but a crouch lowers the waist (see the root-anchored frame above).
>   - The `w` lanes are `0.0`, like the female rest file's. The padding entries are zero.
>   - Five live copies of female LOD0 exist. Their hem drops agree within 5–8 mm on average
>     (means within 3.5 mm). The sizes are 272 or 262 entries.
> - **Each simulated cloth is an object** whose first qword is a pointer to **GRB.exe+0x4B28850**.
>   That address sits in a read-only image section and holds pointers into GRB.exe's code: a
>   vtable. The object's layout:
>   - `+0x08`: `u32 1`, `u32 V`;
>   - from `+0x10`: five `{u64 ptr, u32 count}` slots, 16 bytes apart. Three have count `Vpad` (V
>     rounded up to 16), two have count `V`.
>
>   In this launch, 10 such objects:
>   - the kilt's LOD0 (V = 262) and LOD1 (V = 120);
>   - others with V = 368 ×2, 319 ×2, 168 ×2 and 88 ×2, the other simulated cloths nearby.
>
>   **Slot 0 is the particle buffer.** It stayed on one address for 1,111 reads over 3 s, and all
>   samples were read through it. Slots 3 and 4 briefly pointed at other buffers in 5 of the 1,111
>   reads.
> - **Allocation header.** The `u64` just before each buffer was its byte size + `0x13`: `0x1113`
>   for 272 × 16, `0x1073` for 262 × 16. This held for 5/5 buffers.
> - **Only LOD0 moves.** The LOD1 instance's buffers stayed static the whole session (third-person
>   camera, close).
> - **Only the worn gender's cloth is loaded.** The `FTP_` body names and rest-pose bytes were in
>   memory; the male cloth's were not.
> - **Male signature noise.** The male `w`-lane signature (L1) matched 1,061 and 2,012 times on
>   unrelated memory: every one was junk. The w-lane test is not a usable locator for GRB.
>
> **Inferred:**
> - "vtable" and "allocation header" are readings of the structure. The probe uses both as byte
>   patterns, guarded by the shape check.
> - What slots 1–4 hold (previous positions? predicted? the mapping's copy?). Two of the five live
>   copies are referenced from a second table (around `0x…85152f8` that launch), not from the
>   instance.
> - That *every* simulated cloth uses this object. Seen so far: ten per launch, in two launches.
> - The single-frame spike is a read that lands while the solver uses the buffer as scratch space.
>   A pelvis can't jump 0.47 m and back within 0.1 s.

## How the probe finds the buffer

The probe never relies on an absolute address. It runs one pass over GRB's resident, private,
read-write memory, searching for three needles at once:

1. **L0, the cloth-instance vtable.** It looks for the qword `GRB.exe base + 0x4B28850`. The
   default `kilt` does so only after two guards pass:
   - **The build gate.** The running image's own `ChangeList:` string must read 7793716, the
     build the RVA was read from. The report's `build` key shows it. If the string can't be found,
     the report says `build_gate: structural only`.
   - **The structural guard.** The address must be in a read-only image page, and its first four
     slots must point into GRB.exe's executable pages.

   If either guard fails, L0 is skipped. Each hit whose `V` matches a fingerprint offers its slot
   buffers. **Slot 0 is the preferred locator.** Sampling re-checks the instance's vtable qword
   every sample. If the instance is gone, or its slot reads 0, the sample counts as
   `instance_lost`, not as valid.
2. **L2, the allocation header.** A `u64` of `V × 16 + 0x13` or `Vpad × 16 + 0x13`, 16-byte
   aligned, directly before the buffer. It works without the RVA.
3. Each hit is then checked for **shape**:
   - the waist pairs within ±15 % of rest;
   - 85 % of the mesh edges within 0.4–1.6 × rest.

   The test doesn't depend on translation or rotation, so world-space, local-space and folded
   cloths all pass.
4. **Classify.** Each candidate is read twice, 0.12 s apart: `live` (changing), `static`, or
   `rest_copy` (its bytes equal the file's rest pose).
5. **Sample.** Sampling goes through the instance's slot-0 pointer when L0 found it, re-reading
   that pointer each sample. `stats.reseated` counts how often it moved. Otherwise sampling stays
   on the fixed address.

**Fallbacks**, used only when nothing live is found:
- **L1, the `w`-lane regex** (`--wlane`): useless in GRB (see above), kept for offline tests.
- **L3, geometry over pages that keep changing** (`--geometric`): layout-agnostic (`aos16`,
  `soa8x4`, `soa4x4`; `aos12` and `soa8x3` with `--layouts`). It found the female buffers on the
  first live run, before L0 and L2 existed, but took 172 s. `--locate-timeout` (default 60 s) now
  bounds the whole locate; past it, L3 is skipped.

If only static copies turn up (a paused game, or a sim that stopped), `kilt` exits 1 rather than
sample a frozen buffer that would read as "hangs". `--allow-static` overrides that. `stats.unchanged`
counts samples byte-identical to the one before.

For the orchestrator, `--ready-file PATH` is written atomically once the buffer is found and one
valid sample is read. It is never written after a failed locate.

## Reading safely

Read-only access (`PROCESS_VM_READ | PROCESS_QUERY_INFORMATION`, nothing else) is necessary but not
enough. **Reading a `PAGE_GUARD` page from outside the process can clear the guard.** If that page
is a thread's stack guard, the thread crashes the next time its stack grows. Cheat Engine skips
guard pages for the same reason.

The first version's L3 pass read a window around each hot run without checking what the window
covered. Since the review, every read first walks the regions it spans with `VirtualQueryEx`. It
refuses any uncommitted, unreadable or guard page. Scans also stay on resident pages, so the probe
never forces the game to page memory back in, and they read in 8 MB chunks under a Job Object cap.

> **Inferred, not tested:** the guard-clearing effect. It comes from how guard pages work and from
> Cheat Engine's default; the probe makes sure it never has to find out.

By default `kilt` tries only the LOD0 fingerprints (`male0`, `female0`; `--lod all` for every LOD).
`male0` and `female0` share their sizes, so one search covers both.

**Measured on the live game:**

| Version | Locate time | Notes |
| --- | ---: | --- |
| First version: L1 + L3, all four fingerprints | 322 s | |
| L2 only, LOD0 | 12.6 s | |
| L0 + L2, LOD0 | 21–22 s | `bytes.find` ≈ 1.1 GB/s per needle |
| End to end, `kilt --seconds 10` | 32 s | |
| Second launch, fresh process, L0 + L2 + build gate | 18.8 s | 2.8 GB read; the `--ready-file` fired at 22.4 s in the sampled run |
| `--addr` on a known buffer | under 1 s | no locate pass |

## Vanilla readings

### Calibration run (second launch, female LOD0, slot 0, rest hem drop 0.5875 m)

The maintainer drove the operator at her own pace through stand, walk, crouch, stand, while the
probe sampled 90 s at 10 Hz. That was 900 samples, 899 valid: 0 reseated, 0 instance lost, 2
unchanged. Phases were split from the motion itself (the hem's spread and the waist height), with
the transitions left out. The one single-frame spike was dropped.

| Phase | Samples | ratio_to_rest median (p10–p90) | min – max | hem_drop median (m) | waist Z (m) | hem Z (m) |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| Stand, spawn idle | 150 | 0.758 (0.757–0.760) | 0.755 – 0.862 | 0.445 | 0.936 | 0.490 |
| Walk | 205 | 0.836 (0.721–0.893) | 0.512 – 0.933 | 0.491 | 0.953 | 0.464 |
| Crouch, held | 85 | 0.303 (0.295–0.319) | 0.281 – 0.324 | 0.178 | 0.472 | 0.296 |
| Stand, after the crouch | 384 | 0.970 (0.964–0.976) | 0.953 – 0.979 | 0.570 | 1.056 | 0.487 |

The data: `live2/redo.json` and `redo_phases.json` in the session scratchpad (not kept). The
numbers above are the record.

> **Verified (live):**
> - The spawn-idle reading is reproducible across launches. It was 0.756–0.760 at noon and 0.758
>   in the second launch.
> - Two standing stances showed in this run, 0.76 and 0.97. The hem sits at the same height in
>   both; the waist is 12 cm higher in the second.

### Harness part C (second launch, later): a third standing stance

Layer 2 tried to drive kilt-motion with injected keys while this probe sampled at the known
address (`--addr`). Two runs, C1 and C1b, went ahead before layer 2 cancelled part C: GRB ignored
the keys, so the operator stood still both times. Layer 2 diagnosed that; the C1 run also didn't
have GRB in front. Both samples are therefore standing samples. Each was 40 s, 399 of 400 valid,
with the ready file 0.15–0.22 s after the cue:

| Run | ratio_to_rest median (p10–p90) | waist Z (m) | hem Z (m) | hem spread per 2 s |
| --- | --- | ---: | ---: | --- |
| C1 | 0.862 (0.860–0.864) | 0.996 | 0.490 | ≤ 1.8 mm |
| C1b | 0.862 (0.860–0.864) | 0.995–0.998, a slow idle rock | 0.490 | 0.4–1.2 mm |

> **Verified (live):** a third standing stance, with the waist at 0.996 m. Vanilla standing has now
> read 0.76, 0.86 and 0.97. The hem stayed at about 0.49 m in every one.

### Harness part A (third launch): the locator holds again; the sample missed the motion

The third launch was a fresh `GRB.exe`. Layer 2 drove kilt-motion with a virtual pad, and its
frames show the operator moved: the scene and the minimap changed. This probe was cued at the
same time and ran a full locate, because a new launch has no known address.

- **The locator held on a third launch.** ChangeList 7793716; `vtable:slot0`; the `size + 0x13`
  header matched 47 and 71 times.
- **But the locate took 30.9 s**, slower than the 19–22 s of the second launch. Layer 2's motion
  (about 18 s) had already finished when sampling began. The sample started 11.8 s after settle2
  ended.
- **So A1 is a post-motion standing sample.** 40 s, 400 of 400 valid, ratio 0.952 (p10–p90
  0.947–0.959). The waist was at 1.055 m and the hem at 0.496 m, with a hem spread of at most
  2.7 mm per 2 s.
  - The waist height is that of the standing-after-moving stance (1.056 m). The hem sits about
    1 cm higher than the 0.487 m measured in that stance, which gives 0.95 instead of 0.97.
  - **Inferred:** the same stance, read 12–52 s after a sprint rather than after a crouch.

> **Lesson, for the orchestrator:** the waiting side must not count its timeout from a chat
> message. That message took about 29 s to reach this session, and the locate then took about
> 31 s. Start the probe directly from the orchestrator (no message hop), and wait on the ready
> file for at least 60 s. Or locate first and only then start the motion; that's what the ready
> file is for.

### First look (first launch)

| Stretch | hem_drop (m) | ratio_to_rest | Notes |
| --- | --- | --- | --- |
| Standing idle, 25 s | 0.444 – 0.447 | 0.756 – 0.760 | waist Z 0.9357 constant |
| Standing, later (3 runs, 10–20 s each) | 0.548 – 0.564 | 0.93 – 0.96 | the second stance |
| Walking and crouching, 25 s | 0.103 – 0.552 | 0.18 – 0.94 | walking 0.59–0.92; crouches push it down to ~0.18 |

> **Take-away for the thresholds** (they sit in the harness's run spec, not here):
> - A vanilla crouch reads ~0.30, so crouching doesn't belong in a kilt-motion script, or it gets
>   its own threshold.
> - Vanilla standing never read below 0.75, in any of the three stances seen.
> - A STEP 1 hem that rides up should push the *standing* median toward 0 or below. That's the
>   cleanest test.
> - Use medians or p10/p90, never min/max alone (the single-frame spikes).

## Live recon: done and left

| Step | What | State |
| --- | --- | --- |
| 1 | Access works (`regions`) | ✅ 2026-12-03 |
| 2 | Locate the buffer | ✅ found by L3, then by L0 and L2 |
| 3 | Read it while standing, walking, crouching | ✅ the numbers track the motion |
| 4 | Vanilla baseline for the thresholds | ✅ human-driven calibration (above); the scripted run with layer 2 is still to do |
| 5 | Stable locator | ✅ L0 (vtable + slot 0) and L2 (header) |
| 6 | Second launch: L0 and L2 still find it | ✅ 2026-12-03, fresh process, ChangeList read live |
| — | Male kilt seen live | ⏳ not run; its fingerprint shares the female's sizes |

## Which cloth data did the game load? (S1 and beyond)

STEP 1 (S1a, 2026-12-03) put gravity `(0, 0, +10)` in the kilt's cloths in both patch forges. The
probe then read a standing ratio of 0.953, inside vanilla's standing-after-moving range, so the hem
hung. That leaves two readings:
- the game never read our copy; or
- it read it, and the authored gravity doesn't drive the runtime sim.

There's also a third possibility: gravity *is* applied, but the constraints (MaxDistance, skinning)
hold the hem in place anyway.

> **Verified (offline, staged files):** S1 differs from vanilla in exactly **8 bytes per cloth
> file**.
> - Each is the sign byte of gravity's Z, `c1` → `41` (−10 → +10).
> - They sit at §4357 `+13` and §4398 `+11`, two copies of each, in LOD0 and in LOD1.
> - The same holds for the male and female cloths, in `DataPC_patch_01` and
>   `Bootstrap_Split_patch_01`. Nothing else changed.
>
> **Verified (the first launch's `--anchors` capture, with offline arithmetic): the decompressed
> cloth package is resident in memory as raw bytes.**
> - The female LOD0 body name and a rest-pose hit sat 121,219 bytes apart in memory, exactly
>   their distance in the decompressed payload (129,774 − 8,555).
> - For LOD1 both distances are 48,704 bytes.
> - That rest hit sits at an odd address: serialized bytes, not an aligned C++ array.
> - One copy per LOD; each LOD's package sits in its own block.

**So the probe can tell whether the game loaded our copy.** It finds the body name, then reads the
sign bytes at fixed offsets from it: `c1` means vanilla data was loaded, `41` means our S1 data was.

| Cloth | Sign bytes, relative to the body name string |
| --- | --- |
| female LOD0 | +692, +822, +120151, +120281 |
| female LOD1 | +421, +551, +47924, +48054 |
| male LOD0 | +686, +816, +114876, +115006 |
| male LOD1 | +686, +816, +72027, +72157 |

More generally, the probe can diff the whole resident package against a reference `.data`. That
works for any cloth mod, not just S1.

### The `asset` command (built offline 2026-12-03; run live on vanilla and on S1, below)

```
python tools/grb_memprobe.py asset --pid P --run-dir <run>\layer3            # the staged vanilla kilt
python tools/grb_memprobe.py asset --pid P --cloth <S1 cloth .data> --lod all   # any reference cloth
python tools/grb_memprobe.py asset --pid P --instance --run-dir <run>\layer3   # + the instance dump
```

What it does, in one pass over resident private read-write memory (`--wide` adds mapped and
read-only memory):

1. **Find.** For each cloth LOD of the reference, search for its body name (section 513, with
   its NUL), for example `Sim_FTP_Pants_Tactical_Kilt_LOD0_0x193A6217691_0`.
2. **Diff.** Around each name hit, read the package's full length, resident pages only. Compare
   it with the reference byte by byte, then list every differing byte range by section, for
   example `body0 §4357 +13`, with the reference and memory bytes.
3. **Gravity.** Read every gravity field: §4357 at +2 and §4398 at +0, two of each per LOD. Report
   each field's value, its sign byte, and the reference's. `c1` means (0, 0, −10), vanilla;
   `41` means (0, 0, +10), S1.
4. **Framing.** A copy counts as a package only when every count, body length and 8-byte section
   header matches the reference (`framed`). A bare name string, or a freed fragment after one, is
   listed but kept out of `summary.gravity_sign_bytes`.

With `--instance`, it also finds the cloth-instance objects through the verified vtable, keeping
those whose V matches a reference. For each one it dumps the first 0x200 bytes, and 0x100 bytes at
every private-memory pointer among them (one level deep), into the run file. It lists the
gravity-like float triples it finds: two lanes near 0, one between 5 and 50 in magnitude. That
dump is a starting point for finding where the solver keeps its own gravity.

Output follows contract v1:
- `references`, `packages[].copies[]` (`framed`, `identical`, `diff_bytes`, `diff_ranges`,
  `gravity`), `summary` and `instances`;
- exit 0 when a framed copy is found;
- exit 1 when none is, and the error says whether the name was there at all.

> **Verified (offline):**
> - The selftest passes **43/43**. A child process holds a synthetic package twice: once as the
>   reference and once with gravity flipped.
>   - The reference copy reads identical.
>   - The flipped copy reads exactly 4 differing bytes: `body0 §4357 +13` and `body0 §4398 +11`,
>     twice each, every one `c1` → `41`.
>   - A bare name hit reads unframed.
>   - A name the child never held gives nothing.
>   - The instance dump finds (0, 0, −10) one pointer from the object.
> - On the real kilt cloths (vanilla and S1, from the lane 2A backups), the reference packages
>   walk cleanly:
>   - their sizes match (139,529, 57,138, 132,590 and 77,739 B);
>   - the sign-byte offsets from the body name match the table above, for all four LODs;
>   - S1 vs vanilla is the same 4 bytes per LOD.
>
> **Run on GRB:** once, on vanilla (next section). The S1 run still needs its own window.

### First run: vanilla, a fresh launch (2026-12-03)

The run was on SylDesk: `GRB.exe`, pid 49816, the vanilla install (S1 removed), with the
maintainer in the world wearing the kilt, female operator. It was one read-only
`asset --instance` run under a 768 MB cap, in a window granted through the hub. It took 51 s, of
which the search was 48 s: 4.8 GB read of 10.1 GB private read-write memory, non-resident pages
skipped.
The run file is `live-2026-12-03\V1-asset\layer3\memprobe_asset.json` in the session notes
folder.

> **Verified (live):** on a fresh launch the decompressed cloth package is still resident as raw
> bytes, one framed copy per LOD that is in use.
>
> | LOD | Package at | Bytes read | Differ from vanilla | Gravity sign bytes |
> | --- | --- | ---: | ---: | --- |
> | female LOD0 | `0x2D2277B2200` | 139,529 / 139,529 | 0 | `c1` ×4 |
> | female LOD1 | `0x2D1D75055D0` | 57,138 / 57,138 | 0 | `c1` ×4 |
> | male LOD0, LOD1 | not resident (the operator is female) | | | |
>
> - The reference was the base-forge vanilla kilt. Offline, it is byte-identical to the vanilla
>   copies in `DataPC_patch_01` and `Bootstrap_Split_patch_01` for all four LODs, so a 0-byte
>   diff can't hide which forge was read.
> - The build gate passed again: ChangeList 7793716, with the vtable at GRB.exe+0x4B28850.

> **Verified (live): the cloth-instance object holds its own gravity, inline at `+0x180`.** Two
> kilt instances were dumped:
>
> | Instance | Object | Gravity at `obj+0x180` | `obj+0xBC` |
> | --- | --- | --- | --- |
> | female LOD0 (V = 262) | `0x2D183011D30` | (0, 0, −10), `c1` at `obj+0x18B` | 1.0082 |
> | female LOD1 (V = 120) | `0x2D2289C45A0` | (0, 0, −10), `c1` at `obj+0x18B` | 1.0161 |
>
> - `obj+0xBC` is each LOD's own §4357 value at payload +26: 1.0082 for LOD0, 1.0161 for LOD1.
>   So the object carries per-LOD values from its cloth data.
> - Other §4357 constants sit nearby: 0.5, 0.01, 1000, 1.1 and π.
> - The gravity copy is in the object, at a different address from the raw package. None of the
>   11 pointers followed (6 + 5) held a gravity-like triple.
>
> **Inferred, not verified:**
> - That `obj+0x180` is the gravity the solver steps with. In vanilla, every gravity the asset
>   holds is −10, so this run can't tell a copy of §4357/§4398 from an engine default of −10.
>
> **The next S1 launch separates the readings.** Run `asset --instance`, then read two bytes:
> the package's sign bytes, and the instance's `obj+0x18B`.
> - **Package `c1`:** our copy wasn't loaded.
> - **Package `41`, instance `c1`:** the authored gravity is ignored; the instance takes −10 from
>   elsewhere.
> - **Package `41`, instance `41`, hem still hangs:** gravity is applied, but held by constraints
>   or overridden later in the step.

### Second run: S1, the decisive read (2026-12-04)

This run was on SylDesk: `GRB.exe`, pid 56328, with S1 put in (STEP 1 run again through the
harness). The maintainer was in the world in the kilt, female operator. The orchestrator's kilt
probe ran first and read a standing ratio median of 0.955: the hem hung.

Then came one read-only `asset --instance` pass, against the vanilla and the S1 kilt cloths
together, under a 768 MB cap. It took 45 s. Before the window, both staged S1 copies
(`DataPC_patch_01` and `Bootstrap_Split_patch_01`) were checked offline: they are byte-identical
per LOD, and each differs from vanilla in its 4 sign bytes only.
The run file is `live-2026-12-04\S1-asset\layer3\memprobe_asset.json`.

> **Verified (live): the game loaded our S1 copy, and the instance took its gravity.**
>
> | | female LOD0 | female LOD1 |
> | --- | --- | --- |
> | Package sign bytes | `41` ×4, z = +10 | `41` ×4, z = +10 |
> | Bytes read | 139,529 / 139,529 | 57,138 / 57,138 |
> | Differ from vanilla | 4 (§4357 +13, §4398 +11, twice each, `c1` → `41`) | 4, the same |
> | Differ from S1 | 0 | 0 |
> | Instance | `0x2144D8AF030` (V 262; `obj+0xBC` 1.0082) | `0x214A0BA5440` (V 120; 1.0161) |
> | `obj+0x180` | (0, 0, **+10**), `41` at `obj+0x18B` | (0, 0, **+10**), `41` |
>
> - The male LODs are not resident (female operator).
> - The two instances are the ones the orchestrator's kilt probe found.
> - The build gate passed (CL 7793716).
> - Compared with the vanilla dump, the configured constants around the gravity vector are
>   unchanged: 0.5, 0.6, the per-LOD 1.0082 / 1.0161, 1000, 0.01, 5, 32, 10, 8, 12, 14, 24, 1.1
>   and π. Gravity's Z flipped from −10 to +10. The other dwords that differ are pointers, or
>   words that differ between LODs in vanilla too (runtime state or padding).
>
> **The reading: the third case.** The authored gravity reaches the cloth instance, and the hem
> still hangs (ratio 0.955, in the vanilla standing range).
>
> **Inferred, not verified:**
> - That the solver steps with `obj+0x180`. If it does, the hem's position isn't driven by this
>   gravity: something holds it, such as the cloth's MaxDistance/skinning constraints, or a later
>   stage of the step.
> - If it doesn't, the solver's gravity lives somewhere this dump didn't reach.

> **Tool note:** with two references for the same cloth (vanilla and S1), `summary` counts each
> copy once per reference (`gravity_sign_bytes` read `{"41": 16}` for 8 fields). The per-copy
> entries are exact. Pair them by index with `references`.

> **Settled by the vanilla run (above):**
> - The raw package is still resident on a fresh launch.
> - The instance holds a gravity vector inline at `obj+0x180`.
>
> **Settled by the S1 run (above):** the game loads our copy, and the instance takes its gravity
> (+10). The hem still hangs.
>
> **Still open:**
> - Whether the solver steps with `obj+0x180`. If it does, what holds the hem.

## The unattended vanilla-pad run, read offline (2026-12-04)

This was the harness's first unattended run on SylDesk: vanilla install, female operator, the pad
driving kilt-motion. Every step exited 0, and the verdict was hangs-normally (standing median
0.9469, n 49). Layer 3's part, read afterwards from the run folder (`grb_memprobe\memprobe_kilt.json`,
the drive's `run.json` phases, and its 180 frames), had three surprises and one bug.

**1. The locate ran into its own 60 s limit.**

> **Verified (run file):**
> - Pass 1 reported `timed_out`. It had read 2.69 GB and skipped 3.35 GB as non-resident: 6 of
>   10.2 GB.
> - That's about 100 MB/s of address space. The second launch did a full pass in 18.8 s, about
>   530 MB/s.
> - It saw 1 cloth instance where launches usually show 10.
> - The ready file came at +60.82 s. The run spec's `ready_timeout` is 60 s, so the drive started
>   at +60.1 s without it.
>
> **Inferred:** contention for CPU or RAM. Vintage Story was open. The hub's S1 run that morning
> also took 57.5 s, against 19–31 s on 2026-12-03. Nothing sampled system RAM or CPU during the
> probe, so this isn't verified.
>
> **By construction**, a locate that runs to its limit always misses a ready timeout equal to that
> limit.

**2. n 49 is expected; the stand phase wasn't clipped.**

> **Verified:**
> - Sampling began 0.37 s before the drive's stand phase. Stand has all 30 rows (28 after the
>   0.5 s skip), and settle2 has 22 (21).
> - Only stand and settle2 count toward the verdict: about 5 s at 10 Hz.

**3. settle2's 0.65 is a held lower stance, not swing.**

> **Verified:**
> - Phase medians:
>
>   | Phase | Ratio median |
>   | --- | ---: |
>   | stand | 0.948 |
>   | walk | 0.878 |
>   | stop | 0.927 |
>   | sprint | 0.816 (min 0.32) |
>   | settle | 0.727 |
>   | turn | 0.653 |
>   | settle2 | 0.653 |
>
> - About 1.5 s into settle (t 11.5–12.5 s), the waist dropped from 0.90 to 0.61 m and the hem
>   from 0.47 to 0.23 m. Both then held to ±3 mm for the remaining 47 s, long after the drive
>   ended.
> - A swing would oscillate and decay.
> - Layer 2's frames show the character lower beside a boulder than in the upright sprint frame.
>
> **Not settled here:** crouch, cover or slope. Layer 2's input log decides.
>
> **Suggested to the integrator:** count standing by the cloth's own waist height (rows with waist
> ≥ 0.85 m; standing has read 0.936–1.06, a held crouch 0.47, this stance 0.61) rather than by
> phase name. Or have kilt-motion re-check standing before settle2. Counting stand alone, the median
> is 0.9486, and the verdict doesn't change.

**4. The bug: this run sampled slot 3, not slot 0.**

> **Verified:**
> - The locator was `vtable:slot3`.
> - The instance's slot 0 (and slot 1) classified `static`; slot 3 classified `live`.
>
> **Inferred:** the sim rests when the character stands still, while slot 3, the animated target,
> still moves with the idle animation. The old ranking preferred slot 0 only within the same kind,
> so a resting slot 0 lost to a live slot 3.
>
> For the pinned vanilla kilt, slot 3 sits within about 1.5 cm of slot 0, so this run's ratios are
> close. In T1 it would read the target instead of a freed hem.

> **Fixed (offline, selftest 51/51):**
> - A shape-valid `vtable:slot0` is the live buffer even when it reads static (`resting: true`).
>   Slots 1–4 rank below every other live candidate. The vanilla-pad candidates are now a
>   regression check.
> - Pass 1 stops early (`stopped_early`) once the vtable path finds an instance with a kilt V
>   whose slot 0 passes the shape check. `--no-early-stop` scans everything. `--anchors`,
>   `--wlane`, `--geometric` and `--all-buffers` always do.

## Window W5: GRB in the background vs in front (2026-12-04)

The window was granted through the hub ("Yes, schedule W"), vanilla install, female operator
standing in the world, pid 56288. Two read-only `kilt --slots` reads of 60 s each:
- **BG:** GRB behind the maintainer's window, the PC in light use;
- **FG:** GRB in front, hands off.

Nothing was sent to GRB. The run files are `live-2026-12-04\W5-bg` and `W5-fg` in the session
notes folder. `slots` now counts the ticks on which slot 0 (the sim) and slot 3 (the animated
target) change. A paused game loop would freeze both; a resting sim freezes only slot 0.

> **Verified (live):**
>
> | | BG | FG |
> | --- | --- | --- |
> | Locate | 16.3 s, `vtable:slot0` | 49.5 s, `vtable:slot0` |
> | Valid samples | 598/600 | 600/600 |
> | Slot 0 changed on | 588/599 ticks | 581/599 ticks |
> | Slot 3 changed on | 588/599 ticks | 580/599 ticks |
> | Hem Z median, s.d. | 0.5015 m, 2.5 mm | 0.5098 m, 2.3 mm |
> | Hem step median | 0.2 mm | 0.2 mm |
> | Waist Z median, s.d. | 1.0551 m, 3.4 mm | 1.0492 m, 8.9 mm |
> | Ratio median (p10–p90) | 0.944 (0.938–0.951) | 0.921 (0.890–0.932) |
> | Mean slot 0 → slot 3 per particle, p50 / p90 / max | 4.8 / 14.5 / 31.9 mm | 4.5 / 16.2 / 32.0 mm |
> | Largest slot 0 → slot 3 per particle | up to 1.59 m (a few glitch ticks) | 32 mm |
>
> - **GRB keeps simulating in the background.** Both slots change on nearly every tick, at the
>   same rate as in front, and the hem stays live.
> - The ratio difference comes from the stance (waist and hem heights), not the cloth.
> - FG's height bands rise cleanly from 0.8 mm at the waist to 19 mm at the hem: the pinned
>   profile, standing.
>
> **Inferred, not verified:**
> - BG's glitch ticks are reads landing while the solver rewrites its buffers, like the
>   single-frame waist spikes seen before. In the background they hit slots 1 and 3 as well.
> - The slower FG locate is contention from GRB rendering at full rate in front.
>
> **Consequence for the tool:** the per-particle maximum is fragile against single glitch ticks.
> A percentile over time would be the sturdier statistic.

**Glitch-proof statistics (offline, the same day).** What W5's background read shows about the
glitches:
- **Slot 0 was the torn read.** Per particle, the largest slot-0 → slot-1 and slot-0 → slot-3
  distances match at every quantile: 0.270 vs 0.279 m median, 1.588 vs 1.588 m max. Both
  comparisons share only slot 0.
- **It hit the whole buffer.** 103 of 262 particles exceeded 0.5 m at their maximum, so the median
  particle was about 0.27 m off on a glitch tick.
- **It was brief.** The per-particle means stayed at 4.8 mm.
- **Clean reads stay small.** In the front half, no particle moved more than 15.5 mm from slot 1,
  nor 32 mm from slot 3, in 600 ticks.

A gate on the slot-3 distance would be wrong, because a freed hem (T1) is legitimately far from
its target. So `slots` (and `kilt --slots`) now does two things:
1. **Drops torn reads** (`glitch_ticks`). The test is the median particle more than 0.10 m from
   **both** slot 1 and the last good tick. Real fast motion still agrees with slot 1, and a bad
   slot 1 alone leaves slot 0 agreeing with the last good tick. Without slot 1, the last good
   tick alone decides, at 0.25 m.
2. **Reports the two-tick-confirmed maximum** as `per_particle_max` (and in `by_height`, `by_kind`
   and the file's `max03`): what two consecutive good ticks both reached. `per_particle_max_raw`
   keeps the plain maximum for diagnosis.

Selftest 57/57. A scripted process injects:
- a whole-buffer tear, which is dropped;
- a partial tear (4 of 20 particles 1.5 m off), which reaches only the raw max;
- a T1-like cloth 0.6 m from its target for two ticks, which is kept at 0.6 m;
- the slot-1-less fallback.

The child's garbage slot 1 never trips the gate.

## What holds the hem? (offline, 2026-12-04)

S1 showed that gravity +10 reaches the kilt's cloth instance, and the hem still hangs. This section
is offline only. It draws on:
- the vanilla and S1 run files already captured;
- the kilt cloth files from the lane 2A backups;
- ATK's own `Read` methods (decompiled with `ilspycmd -t`).

Nothing new was read from the game.

### The live evidence: the female LOD0 particles track a target, whatever gravity does

The `--instance` dumps of both windows hold 0x100 bytes (16 particles) at each of the instance's
five buffer slots. The 16 particles span rest Z 0.50–0.99 m; particles 0 and 1 belong to the hem
set.

> **Verified (both run files):**
> - **Slot 1** equals slot 0 to under 1 mm: most likely the previous frame's positions.
> - **Slot 3** (V entries) sits 0.7–14 mm from slot 0. The gap grows toward the hem and is
>   mostly horizontal.
> - **Slots 2 and 4** hold positions 0.7–1.2 m away: another frame, not decoded.
> - **Between vanilla (gravity −10) and S1 (+10), the slot 0 − slot 3 offset vectors are the same
>   to 0.2–1.6 mm per particle, and their Z to under 0.6 mm.** The particles themselves moved
>   2–5 cm between the two captures, because the poses differ.
>   - Particle 0, rest Z 0.500, is a hem particle. Its offset Z is −1.6 mm in both launches.
> - **The hem doesn't move either.** In the same stance (vanilla A1: waist 1.0551 m, hem
>   0.4963 m; S1: waist 1.0548 m, hem 0.4941 m), the S1 hem is 2 mm *lower*.
>   - Across all standing captures the hem sits at 0.49–0.50 m, however high the waist is.
>
> **Inferred:**
> - Slot 3 is the skinned (animated) target of each particle.
> - The female LOD0 kilt follows that target within about 1.5 cm, so gravity of either sign has no
>   visible say.
> - The residual offset, growing toward the legs, looks like collision against the body
>   primitives (`UseCollisionAgainstPrimitive` = 1).

### The cloth file: per-vertex data in the body, decoded

Each body's §4529 `ClothPerVertexDataDefinition` is ATK's `bool[6] UsePerVertexProperties`. The
data sits in §4531: one 272-byte channel per enabled kind, in kind order, identical to the
preset's §4445 copies. §4532 holds one `{i32 blocks, SIMDF8}` per kind. ATK's `SIMDF8` is
`(Scale, Offset, MagicValue)`: value = byte × Scale + Offset, and MagicValue is 254.5 × Scale +
Offset.

> **Verified (bytes):**
>
> | Cloth | Kinds on | Kind 0 (waist → hem) | Kind 2 (waist → hem) | §4357 +26 (copy 1, copy 2) |
> | --- | --- | --- | --- | --- |
> | female LOD0 (simulated up close) | 0, 2 | **0 for all 262**, Scale 2^20 (degenerate) | 1.0 → 0.02 | 1.0082, 0.02 |
> | female LOD1 | 0, 2 | 0 → 0.99 | 1.0 → 0.02 | 1.0161, 0.02 |
> | male LOD0 | 0 | 0.99 → 0 | not present | 0.01, 0.01 |
> | male LOD1 | 0 | 1.0 → 0 | not present | 0.01, 0.01 |
>
> - §4357 +26 is the scalar that kind 2 paints: copy 1 holds kind 2's maximum, copy 2 its Offset.
>   The live instance holds copy 1's value at `obj+0xBC`.
> - §4356 `ClothDefinition` (ATK's field order): BackStop, MaxDistance and Blend constraints are
>   all on, as are wind and collision against primitives.
> - ATK's §4357 field order only fits GRB's bytes through about +34: gravity +2, Damping +14 =
>   0.5, SkinWidth +30 = 0.01. Past that, the values make no sense under ATK's order, so GRB's
>   layout diverges there.
> - The 6·V bytes just before each package (before its `i32` length) hold only 0 and 255. The KB
>   calls them the bare paint arrays (docs/11). Their positional match to the particles is weak,
>   as docs/11 notes.
>
> **Inferred:** the six kinds follow ATK's `MotionSoftBodyLOD` paint order: MaxDistance,
> BackStop, GravityScale, Damping, SkinWidth, Friction. That would make kind 0 **MaxDistance**
> and kind 2 **GravityScale**.
> - The female LOD0 kilt would then have MaxDistance 0 on every particle, pinned to its skinned
>   pose. That is the live behaviour.
> - Its hem would also carry a gravity scale of 0.02.
> - Female LOD1 would have the classic shape (pinned waist, free hem).
> - The male cloths have no per-vertex gravity scale. If §4357 +26 is the scalar GravityScale,
>   theirs is 0.01.

### The candidates, ranked

| # | Candidate | Evidence | Status |
| --- | --- | --- | --- |
| 1 | **MaxDistance 0 everywhere** (per-vertex kind 0, female LOD0) | Live: gravity-invariant tracking of slot 3. File: kind 0 = 0 on all 262 particles, in this LOD only. | **Leading**. "Pinned" is verified; that kind 0 is MaxDistance is inferred. |
| 2 | **Per-vertex gravity scale** (kind 2, female: 0.02 at the hem) | Shaped like a scale, but particle 0 carries 0.67 and still didn't respond. | Can't be the only cause. Matters once 1 is freed. |
| 3 | **Inverse mass** (w lanes) | w = 0 in the rest pose and in slots 0/1/3, both launches. If w were inverse mass, 0 would mean kinematic. The male rest file's w = −1 says it's a flag there. | Open. A memory read settles what w means. |
| 4 | **Solver gravity elsewhere** (`obj+0x180` a copy) | Can't be seen on a pinned cloth. | Moot until a cloth is free. |
| 5 | **Damping** (§4357 +14 = 0.5) | Damping slows motion; it doesn't hold a hem against 20 m/s² for 40 s. | Unlikely. |

July's "MaxDistance → 255" null (research log, 2026-07-03) edited the **bare** pre-package
arrays. The in-body per-vertex data (§4531 and the preset's §4445, quantizers in §4532/§4444)
has **never been edited**.

### The ranking, revisited with W5 and both windows (2026-12-04, "start 2")

This supersedes the table above. It's offline only: the S1 window, the vanilla window, W5's
`slots` reads, the vanilla-pad run, the hub's S1 kilt probe and the cloth files.

**Five new offline checks:**

> **Verified (captures, files):**
> - **(a) Live w lanes.** 0 in slots 0 and 3 throughout W5 (`w_nonzero` null in both halves).
> - **(b) Render mapping.** Female LOD0's sim maps to `FTP_Pants_Tactical_Kilt_LOD0_VIS_…` (§4386),
>   and LOD1's to `…_LOD1_VIS_…`. A second mapping block per LOD (120 and 262 records) looks like
>   the sim-LOD hand-over.
> - **(c) §4357 +34** (BlendFactor in ATK's field order): `00000080` = −0.0 in both copies of
>   both female LODs. Damping is 0.5 and SkinWidth 0.01. §4356 turns on BackStop, MaxDistance and
>   Blend.
> - **(d) No creep.** The hem drifts the same way under +10 as under −10. Linear slope over the
>   whole read:
>
>   | Run | Gravity | Hem slope | Change |
>   | --- | --- | ---: | ---: |
>   | S1 | +10 | −0.085 mm/s | −2.4 mm over 40 s |
>   | vanilla A1 | −10 | −0.078 mm/s | −2.1 mm |
>   | vanilla W5-fg | −10 | −0.070 mm/s | −2.8 mm over 60 s |
>
> - **(e) The residual.** W5-fg's per-particle mean slot 0 → slot 3 grows smoothly from waist to
>   hem: 0.6, 3.0, 5.8, 11.3, 17.5 mm by band. Spearman against depth is 0.95; against kind 2 it's
>   −0.89, since kind 2 is high at the waist. Against the six bare 0/255 paint arrays, |Spearman| is
>   below 0.09 for all of them.

**The sharpest constraint.** A particle with any free range sits at the edge of that range, in
gravity's direction. Flipping gravity −10 → +10 would flip the Z of its offset from slot 3 by up to
twice that range.
- Measured: the offset vectors matched between the vanilla and S1 windows to 0.2–1.6 mm, and their
  Z to under 0.6 mm.
- So either the hem's free range is under about 0.3 mm (it's pinned), or the solver doesn't apply
  this gravity at all. The 0.6–17.5 mm residual doesn't depend on gravity: a static push such as
  collision, BackStop or skin width (inferred).

| Rank | Hypothesis | For | Against | Decided offline? | What decides the rest |
| ---: | --- | --- | --- | --- | --- |
| 1 | **MaxDistance 0.** Per-vertex kind 0 is MaxDistance, and it's 0 on every particle of the simulated LOD | Kind 0 is 0 on all 262 particles of female LOD0 only (the other LODs carry real gradients). §4356 MaxDistance is on. The gravity-invariant pin. | The kind's name comes from ATK's paint order (inferred). The residual isn't 0 (but it doesn't depend on gravity). | Not killed; the leading cause | **T1** (kind 0 freed) |
| 2 | **Gravity isn't applied from this field** (the solver uses another gravity, or none) | No creep under +10 (d), even though `obj+0x180` = +10 | Can't be told from a pin on a pinned cloth | No: moot while pinned | **T1**: once the hem is free, which way does it go? |
| 3 | **Inverse mass 0.** w = 0 makes every particle kinematic | w = 0 everywhere, live and in the rest file (a). It would pin just like rank 1. | The male rest file's w = −1 on the waistband reads as a flag, not a mass | No | **R2**: a visibly free cloth's w. If T1 frees the hem with w still 0, w isn't the pin |
| 4 | **The bare 6×V paint arrays** are the live MaxDistance, not §4531 | July edited only those (confounded). Female LOD0's bare "MaxDistance" is 208 × 255 | No relation to the live residual (e) | No | A T1 null, then **T2**: edit the bare arrays |
| 5 | **Blend or skinning override**: kind 2 as a blend weight, or §4357 BlendFactor | §4356 Blend is on; kind 2 runs 1.0 at the waist → 0.02 at the hem | BlendFactor reads −0.0 (if ATK's order holds at +34). With "1 = follow the skin", the hem at 0.02 would be free, so it can't be what holds the hem. Only an *inverted* blend (0 = skin) could. | Mostly: only the inverted reading survives | **T1** sets kind 2 = 1.0 everywhere. An inverted blend would free the waistband too |
| 6 | **Gravity scaled or damped** (kind 2 as GravityScale, Damping 0.5, the +26 scalar) | Kind 2 is 0.02 at the hem | Scaling and damping change how fast a free particle moves, not where a pinned one sits. Hem particle 0 (kind 2 = 0.67) didn't respond either. | **Killed** as the cause; may still shape T1's magnitude | T1 sets kind 2 = 1.0 to remove it |
| 7 | **The sim LOD isn't the visible LOD** | — | The hem we measure *is* the simulated buffer (slot 0), and it hangs. LOD0's sim drives LOD0's VIS mesh (b), and only LOD0 moved live. | **Killed** | — |
| 8 | **Collision, BackStop, or stretch/bend stiffness alone** | Collision against primitives is on; the residual grows toward the legs | None of them anchors a hem against an upward pull: a skirt in an updraft still lifts | **Killed** as the cause; likely the source of the residual (inferred) | — |

### What T1 should show under each hypothesis (one unattended run)

T1 is S1 (+10 in all four copies). Female LOD0's kind 0 becomes a height gradient: the top 20%
(80 of 262 particles) stays at 0, rising to 1.0. Kind 2 is 1.0 on both LODs. The probe call
(`kilt --slots --asset-cloth T1F --asset-cloth S1F`) gives:
- `asset`: did T1 load?
- `stats`: the hem ratio, which is the verdict;
- `slots[female0]`: `by_height`, the two-tick-confirmed maximum per band; `gravity_obj180`.

**Caution:** don't use `by_kind`'s Spearman as a discriminator here. Vanilla's residual already
grows with depth (Spearman 0.95), and so does T1's kind-0 gradient, so the correlation comes out
positive whatever happens. Judge by magnitudes. Vanilla's lower bands (3–4) read means of
11–18 mm, with confirmed maxima of at most 32 mm. So **"freed" means bands 3–4 with a confirmed
maximum above 50 mm**.

| Outcome | `asset` | Bands 3–4 (confirmed max) | Band 0 (waist) | Hem ratio (`stats`) | Reading |
| --- | --- | --- | --- | --- | --- |
| **O1** | T1 identical | > 50 mm, offset upward | ≤ ~10 mm | falls, ≤ 0.3 (`rides-up`), maybe negative | **Rank 1 confirmed** (kind 0 = MaxDistance, 0 = pinned), and the solver uses this gravity |
| **O2** | T1 identical | > 50 mm, swinging with the drive, settling low | ≤ ~10 mm | hangs, ≥ 0.9 (a free hem hangs straighter: toward 1.0) | Rank 1 confirmed for the pin; **rank 2**: the solver's gravity isn't this field. Next: find the solver's gravity |
| **O3** | T1 identical | ≤ ~32 mm, as in vanilla | ≤ ~10 mm | as vanilla, ~0.95 | Kind 0 isn't the pin, or §4531/§4445 aren't read. Next: **R2** (w), then **T2** (the bare arrays) |
| **O4** | T1 identical | > 50 mm | **> 50 mm**; the kilt's rigid-waist check may drop samples | unclear | **Rank 5, inverted**: kind 2 is a blend toward the skin with 0 = follow. T1's 1.0 everywhere freed the waistband too |
| **O5** | not T1 (S1 or vanilla) | — | — | — | `not-loaded`: the put-in failed. Redo it; no conclusion |

`gravity_obj180` should read +10 in O1–O4. If it reads −10 with T1 identical, the instance didn't
take the asset's gravity this time. That's new, and it would change rank 2.

### Polarity risk (2026-12-06): is kind 0 MaxDistance (0 = pinned) or rigidity (1 = pinned)?

> **Superseded the same day** by "MaxDistance lives in §4365", two sections down. Per ATK 1.3.7's
> builder, MaxDistance isn't a per-vertex kind at all; it's §4365 buffer 4. In all 108 bodies it
> reads 0 = pinned. Kind 0 is the gravity factor. The census and table below are kept for the
> record.

**The source** is the ATK author's wiki, cloned locally (`AnvilToolkit-Resources.wiki`, head
`a7ee3e0`), page `Creating-Custom-Cloth.md` §4.1–4.2 and §7, dated 2026-08-01/02. It is written for
Unity, Syndicate and Origins and never mentions GRB, so for us all of it is **inferred**. What it
says:
- **Color 0 is rigidity.** White (1) = pinned, black (0) = free, and unpainted counts as pinned. It
  advises not going below 0.05, because fully free points go unstable.
- **Colors 1–4** are BackStop, Damping, SkinWidthScale and Friction.
- **Gravity scale is one global value**, not painted per point.
- ATK 1.3.7's changelog adds "Fixed Unity+ cloth colors being read incorrectly". Our "kind 0 =
  VertexMaxDistance" came from ATK 1.3.1's paint order, which may be the part that was wrong.

**A census of every cloth body, offline.** 108 bodies in the 61 cloth containers of the base forge's
ATK unpack, `Extracted\DataPC.forge\` (SylDesk). File reads only; GRB was not touched.

> **Verified (bytes):**
> - **Per-vertex data is rare: 9 of 108 bodies.**
>   - the Arcturus ghillie jacket's Body02 and its HeavyVest variant, LOD0 and LOD1: kind 0 only;
>   - the male kilt, two LODs: kind 0 only;
>   - the female kilt, two LODs: kinds 0 and 2;
>   - a kid's DressA: kind 2 only, degenerate.
> - **The w flags mark attachment rows.** 101 of 108 bodies carry w = −1 or −2 flags. In every body
>   inspected, the flagged particles sit at the top of the garment (relative height 0.8–1.0). The
>   flags pin those rows themselves, so kind 0 *on* a flagged row tells us nothing about polarity.
> - **At the free bottom end** (the lowest 10% by rest Z):
>   - kind 0 ≈ 1 in the Arcturus jacket (4 bodies) and in female LOD1;
>   - kind 0 ≈ 0 in the male kilt (2 bodies).
>
>   Female LOD1's direction is confirmed by band: 0.000 at the top band (Z 1.05–1.09) to 0.992 at
>   the hem band (Z 0.48–0.51).
> - **7 bodies have no w flags:** the female kilt (both LODs), FTciv Skirt B (both LODs), the
>   Hunter coat (LOD0) and the Hunter hood (both LODs). Of these, only the female kilt carries
>   per-vertex data. Something else holds the skirt, coat and hood.
> - **The bare 6×V arrays** show no height structure in any of those bodies (|Spearman| ≤ 0.27),
>   consistent with docs/11's "different vertex order".
> - **§4357 +34 is a zero byte in all 108 bodies**, not ATK's BlendFactor; GRB's layout shifts
>   there. The float at +35 reads 1.05 (70 bodies), 1.0 (30), 1.06 (6) or 2.0 (2). The female
>   kilt's 1.0 is shared with 29 other bodies.
> - **§4357 +26** is 0.0–0.1, with equal copies, in 106 of 108 bodies: a length, if anything, not a
>   gravity scale (0 would leave 48 cloths without gravity). Only the two female kilt LODs read
>   1.008 / 1.016 in copy 1 (copy 2: 0.02).
> - T1 changes neither +26 nor +35.
>
> - **The corpus is vanilla.** 59 containers date from the unpack (2026-07-02). The two kilt
>   containers date from 2026-07-03 03:12, July's restore, and are byte-identical (SHA-256) to the
>   staged vanilla kilt in `D:\GRB_Backups\2026-11-30_lane2a\source\DataPC.forge\`. The modded
>   profile (2026-12-05) didn't touch this folder.
>
> **Not done:** the 192 B SoftBodySettings diff. It needs the resource located in each container.

**What the census says about polarity** (inferred):
- **A, MaxDistance (0 = pinned):**
  - natural for 5 bodies (the Arcturus jacket ×4, female LOD1: pinned top, free bottom);
  - explains female LOD0's all-zero kind 0 as "pinned everywhere", which is exactly the live
    measurement;
  - odd for the male kilt: its hem would be pinned. That may be deliberate, to keep a kilt's hem on
    the legs.
- **B, rigidity (1 = pinned):**
  - natural for the male kilt (2 bodies);
  - odd for the 5 others: their free bottoms would be glued;
  - female LOD0's all-zero kind 0 would mean "free everywhere", contradicting the measured pin,
    unless a degenerate channel (Scale 2^20) counts as unpainted, which the wiki says is pinned.
- **Lean: A, weakly. Not settled.**
- **A new risk, C: kind 2 as a pin weight.** The wiki's Color 2 is Damping, but the female kilt's
  kind 2 has a pin's shape: 1.0 at the waist, 0.02 at the hem. The cloth runs 17 engine steps per
  frame (§4361). At that rate, a blend toward the skinned pose of even 0.02 per step would hold sag
  under about 0.5 mm. T1 sets kind 2 = 1.0 everywhere. Under C, that pins the whole kilt and gives
  a false "unchanged".

### T1's outcome table, amended for polarity

T1 as staged: female LOD0's kind 0 is 0 for the top 20% (80 particles), rising to 1.0 at the hem;
kind 2 = 1.0 on both LODs; gravity +10. The bands are `slots[female0].by_height`, two-tick-confirmed
maxima. Vanilla (W5) band means run 0.6 / 3.0 / 5.8 / 11.3 / 17.5 mm, with a confirmed max of at
most 32 mm. "Free" means a confirmed max over 50 mm.

| Pattern in T1 (with `asset` = T1) | Under A (kind 0 = MaxDistance) | Under B (kind 0 = rigidity) | Under C (kind 2 a pin weight) |
| --- | --- | --- | --- |
| **Hem bands 3–4 free, offset up, waist ≤ 10 mm, ratio ≤ 0.3** | **O1**: kind 0 was the pin, and the solver uses this gravity | not expected (T1's hem is 1.0, pinned) | not expected |
| **Hem bands 3–4 free, but the hem hangs (ratio ≥ 0.9)** | **O2**: kind 0 was the pin; the solver's gravity isn't this field | not expected | not expected |
| **Waist band 0 free; hem bands at or below vanilla; the kilt's rigid-waist check drops samples** | not expected (T1's top 20% stays 0, pinned) | **O4B**: T1 freed the waist (0) and pinned the hem (1.0). Kind 0 is rigidity. Rebuild with the gradient flipped (T1-B) | not expected |
| **Every band at or below vanilla, the means unchanged (≈ 11/18 mm in bands 3–4)** | **O3**: kind 0 isn't the pin, or §4531/§4445 aren't read. Next: R2, T2 | **O3** as well (B with a pinned waist: nothing freed) | — |
| **Every band below vanilla: bands 3–4 means clearly under 11/18 mm** | — | — | **O3C**: kind 2 pins, and T1's 1.0 tightened it. Rebuild with kind 2 as authored |
| **Every band free, waist included** | **O4**: an inverted kind-2 blend freed everything | possible if a degenerate kind 0 was the only pin | — |
| **Jitter or blow-up:** `glitch_ticks` over 10% of ticks, `bad` > 0 (non-finite), the kilt valid under 80%, or a band's confirmed max over 1 m | an unstable 1.0 m free hem: the large bands are 3–4 | the most likely case: the wiki's "below 0.05" warning, with T1's top 20% at 0. The large band is 0 | — |
| **`asset` not T1** | **O5**: not loaded. Redo the put-in; no conclusion | | |

`by_kind`'s Spearman stays out of it: vanilla's residual already follows depth. The waist-versus-hem
split separates A from B, and the band means against vanilla separate C from O3.

**Settling polarity before T1, ranked:**
1. **Decompile ATK 1.3.7's MotionCloth converter.** It needs the maintainer's download yes. It
   shows how ATK maps Color 0 to a per-vertex index, with which polarity. That's format-level truth
   (ATK is authoritative for formats), though written for Unity-era MotionCloth: GRB may differ.
   Cheapest once allowed.
2. **R3, a read-only male window with motion.** It needs a male Ghost. Male LOD0's kind 0 runs 0.99
   at the top → 0 at the hem.
   - Under A, the male hem stays pinned (tight, like the female's).
   - Under B, it's free: well over 50 mm under motion.

   This is GRB's own engine answering. Medium cost.
3. **The offline census** (done above) leans A 5:2 by garment logic. Not decisive.

T1 as staged still separates A from B (which end frees), so it isn't wasted under B. But under B
its zero-valued waist risks a blow-up. **Offered, not built:** a T1-B with kind 0 running 1.0 at
the top → 0.05 at the hem and kind 2 as authored. It's the natural paint under B, and it removes
C. A T1 null under B or C could then be followed up without another round of design.

### MaxDistance lives in §4365, and the kilt's is the tightest of all 108 bodies (2026-12-06)

**The source: ATK 1.3.7, decompiled.** It was downloaded and decompiled with the maintainer's yes,
into `D:\ATK\v1.3.7\` on SylDesk. Nothing was executed. I read the code myself:
`MotionClothGenerator.cs` 70–100 and 190–203; `MotionClothPackageBuilder.cs` 96–214, 286–304 and
505–557; `MotionClothCooker.cs` (`QuantizeValues`, `PackPerVertexDataBuffer`,
`BuildStretchingConstraints`).

> **Verified (ATK's code):**
> - **Per sim vertex**, Colour 0's luminance ≥ 0.999 marks a pinned vertex. For a free vertex:
>   - MaxDistance = (1 − lum) × `ScaleMaxDistance` (default 0.5);
>   - BackStop = −Colour1 × `ScaleBackstop`;
>   - gravity factor = `GravityScale`.
>
>   A pinned vertex gets MaxDistance 0 and gravity 0.
> - **The per-vertex channels** (§4529 / §4531 / §4532) are
>   `{gravity factor, –, Colour3 = skin-width scale, –, –, –}`. That's channels 0 and 2: the
>   pair the female kilt enables.
> - **§4365 `ClothConstraints`** is six quantized buffers, concatenated:
>   `[structural, shearing, bending rest lengths, BackStop, MaxDistance, stretching rest lengths]`.
>   Then come the stretching anchors: a `short` per vertex, the nearest MaxDistance-0 vertex,
>   padded 0xFF to 16 B.
>   - §4364 holds the six sizes, in 16 B units.
>   - §4366 holds six `(Scale, Offset, Magic)` float triples.
>   - The quantizer: `Scale = (max − min)/254`, `Offset = min`, value = byte × Scale + Offset.
> - ATK still gates GRB out: `SoftBody.SupportedGames` adds only Origins.

**Decoded from GRB's bytes, verified:**

> **Verified (vanilla, the staged source cloths):**
>
> | Body | §4364 sizes | MaxDistance (buffer 4), max and by band (waist → hem) | BackStop (buffer 3) | Stretching |
> | --- | --- | --- | --- | --- |
> | female LOD0 | 32, 30, 31, 17, 17, 17 + 272 anchors = 2,848 B exactly | **0.032 m**; 0.4 / 3.0 / 5.9 / 12.0 / 20.4 mm; 27 at 0 | 5 mm everywhere | identity anchors, rest 0 |
> | female LOD1 | 15, 14, 14, 8, 8, 8 + 128 = 1,328 B | 0.049 m; 0.0 / 3.7 / 24.8 / 24.9 / 40.4 mm | 5 mm | identity, rest 0 |
> | male LOD0 | 32, 30, 31, 17, 17, 0, no anchors = 2,032 B | 0.060 m; 0.5 / 5.8 / 25.4 / 43.3 / 58.0 mm; the 32 w-flagged at 0 | 0–15 mm | none |
> | male LOD1 | 10, 9, 10, 5, 5, 0 = 624 B | 0.060 m; 0.4 / 1.2 / 14.6 / 36.8 / 59.6 mm; the 16 flagged at 0 | 0–15 mm | none |
>
> - **The layout fits all 108 bodies** in the base forge's unpack.
> - **In 101 of 101 bodies with w flags, the attachment rows read MaxDistance 0.** The top 10%
>   reads lower than the bottom 10% in 105 of 108.
> - **So MaxDistance is buffer 4, 0 = pinned.** The polarity question is closed for MaxDistance.
> - **Across bodies, the largest MaxDistance** has a median of **0.30 m** and runs up to 2.0 m.
>   **Female kilt LOD0's 0.032 m is the smallest of all 108.** The four kilt bodies are the only
>   ones at or under 0.06 m.
> - **The live particles sit at their cap.** Per particle, W5-fg's mean slot 0 → slot 3 distance
>   against female LOD0's MaxDistance: **Spearman 0.989, median difference +0.02 mm**. No particle
>   is more than 2 mm past its cap. The MaxDistance-0 particles read 0.14 mm. (W5-bg, with its
>   glitch ticks: Spearman 0.91.)
> - **Female LOD0's stretching is inert.** Its anchors are identity with zero rest lengths, and the
>   live residual reaches MaxDistance, which a zero-slack pin wouldn't allow.

**The census, re-read with kind 0 as the gravity factor and kind 2 as the skin-width scale**
(inferred; ATK's convention is pinned → gravity 0, free → GravityScale):
- **Fits:** the Arcturus jacket ×4 (0 on the flagged top, ≈ 1 on the free bottom) and female LOD1
  (0 at the waist, where MaxDistance is 0; 0.99 at the hem).
- **Doesn't fit:**
  - the male kilt ×2: 0.99 on the pinned waist, **0 on the free hem**;
  - female LOD0: **0 on every particle**, a degenerate channel.

  So the two kilts' close-up LODs both give their free hem **no gravity**.
- **Kind 2 as a skin-width scale:**
  - female kilt: 1.0 at the waist → 0.02 at the hem (padding at the hips, almost none at the hem);
  - DressA: a constant 0.025.

  §4357 +26, a 0–0.1 m length in 106 bodies, would be the base skin width it scales.

**The hem hypotheses, re-ranked:**

| Rank | Hypothesis | Status |
| ---: | --- | --- |
| 1 | **MaxDistance caps the hem at about 2 cm** (§4365 buffer 4: hem band 20.4 mm, largest 32 mm, the smallest of 108 bodies) | **Verified**: the particles sit at their caps (Spearman 0.989). The hem "hangs" because it can't go anywhere. |
| 2 | **No particle of female LOD0 feels gravity** (kind 0 = gravity factor = 0 everywhere) | **Inferred, strongly.** It's ATK 1.3.7's channel 0. It fits the offsets not flipping between −10 and +10, and the absence of creep. Something else (collision against the body, skin width, BackStop 5 mm) presses the particles to their caps; that part is inferred. |
| — | **Kind 0 is MaxDistance; the polarity of kind 0** | **Superseded.** Kind 0 isn't MaxDistance; buffer 4 is. |
| — | w = inverse mass; the bare 6×V arrays | Not needed to explain the kilt. The bare arrays match ATK's `MotionClothLOD` editor arrays (`VertexMaxDistance` …), so most likely editor data. Inferred. |
| — | Sim LOD isn't the visible LOD; scaling or damping alone; collision alone | Killed earlier. Collision is now the likely push to the cap. |

**What T1 as staged actually tests** (inferred). T1 raises kind 0 (the gravity factor) from 0 up
to 1.0 on the lower 80%, and sets kind 2 (the skin-width scale) to 1.0 everywhere. It leaves
MaxDistance alone, which caps the hem at about 2–3 cm.
- If kind 0 is the gravity factor and the solver uses +10, the lower particles move to the *top* of
  their caps. The hem lifts by at most about 2–3 cm, and the ratio drops by at most about 0.05.
- The slots bands stay under about 32 mm, so the verdict reads "hangs" either way.
- That lift sits inside the stance noise (hem 0.49–0.51 m), and `slots` reports distances, not
  signed offsets. T1 is a weak test of the gravity factor and no test of MaxDistance.
- Kind 2 = 1.0 may push the hem off the legs by up to about 2 cm, also capped.

**T1′, the test that discriminates. Bytes specified, not built.** Layer 4 builds once the
maintainer says go. It's S1 (+10 in all four copies), plus female LOD0 and LOD1:
- **§4365 buffer 4 (MaxDistance):** 0 for the top 20% of rest height, then linear to **0.5 m** at
  80% depth and below. That gives 80 of 262 and 42 of 120 particles at byte 0. 0.5 m is ATK's
  default `ScaleMaxDistance` and near the 0.30 m median.
  - §4366 entry 4 (12 B at +48) = `(0.5/254, 0, 254.5·0.5/254)` as three f32.
  - Bytes = round(value / Scale), V of them; the padding stays.
- **Kind 0 (the gravity factor):** byte 254 = 1.0 wherever the *quantized* MaxDistance byte is
  above 0, else 0 (ATK's convention).
  - In §4531 channel 0 and §4445 #0.
  - Quantizer §4532 / §4444 entry 0 = `(blocks kept, 1/254, 0, 254.5/254)`.
- **Unchanged:** kind 2, §4357, §4398 and the stretching data.

> **Verified (a dry run in memory, no file written):** 784 bytes change from S1. It decodes back
> to MaxDistance 0–0.5 m, kind 0 0/1.0, kind 0 = 0 exactly where MaxDistance = 0, and gravity sign
> bytes `41` ×4 per LOD. The reference implementation is `t1prime-spec-2026-12-06.py` in the
> session notes folder. Its payload offsets are for S1's `DataPC_patch_01` copy (the packages are
> identical across both forges).

**T1′'s outcomes** (`slots` bands are two-tick-confirmed maxima; "free" means above 50 mm):

| Outcome | What it shows | Reading |
| --- | --- | --- |
| **O1′** | the hem rides up (ratio ≤ 0.3, maybe below 0); bands 3–4 well over 50 mm, up to 0.5 m | MaxDistance was the cap, kind 0 is the gravity factor, and the solver uses this gravity |
| **O2′** | bands 3–4 free, but the hem hangs or swings low (ratio ≥ 0.9) | MaxDistance was the cap; the gravity comes from elsewhere, or kind 0 isn't the factor. A T1′ built on vanilla (−10) would separate the two |
| **O3′** | bands ≤ 32 mm, unchanged | buffer 4 isn't what the runtime caps with. Unlikely after the per-particle match |
| **Blow-up** | `glitch_ticks` over 10%, `bad` > 0, valid under 80%, or a band over 1 m | unstable at 0.5 m under +10. Rebuild with a smaller cap |
| **O5** | `asset` not T1′ | not loaded |

### What a read could settle, and what needs a cloth edit

Memory reads (read-only, a vanilla window, the maintainer moving):
- **R1: full-buffer tracking.** Read slots 0, 1 and 3 of the female LOD0 instance (262
  particles, about 13 KB per sample) at 10–20 Hz while the character walks, turns and stops. Take
  each particle's maximum |slot 0 − slot 3|.
  - **Pinned:** everything stays within about 1.5 cm, with no lag or overshoot on stopping.
  - **Free:** a hem free to swing shows several centimetres, then settles.
  - Needs a small `slots` mode in `grb_memprobe.py`.
- **R2: every cloth instance.** The same read for all ten simulated cloths of a launch, plus
  their w lanes. A cloth that visibly swings is the positive control. If its w ≠ 0, w is
  inverse mass.
- **R3: a male operator in the vanilla kilt.** Male LOD0's kind 0 runs 0.99 → 0 with height.
  Correlate each particle's |slot 0 − slot 3| with its kind 0 value. That maps kind 0 to freedom
  read-only, the cleanest test of "kind 0 = MaxDistance" without editing anything.

A cloth edit (lane 2A, a launch through the hub):
- **T1: the decisive one.** Female kilt, gravity +10, with **kind 0 freed** (§4531 channel 0 and
  §4445 #0 → 255, quantizer §4532/§4444 entry 0 → Scale 1/255, Offset 0) **and kind 2 set to
  1.0**, in both patch forges like S1.
  - Prediction if both inferences hold: the hem rides up (ratio well below 1).
  - Freeing only kind 0 would leave the hem with 2% of gravity, if kind 2 is GravityScale.
  - `asset --instance` confirms the load, and `kilt` reads the hem.

### Built for it, offline (2026-12-04): `slots` and the T1 files

**`grb_memprobe.py slots`** (read-only, the same 0x410 access mask) is the tool for R1–R3:

```
python tools/grb_memprobe.py slots --pid P --seconds 30 --run-dir <run>\layer3            # R1 + R2: every cloth
python tools/grb_memprobe.py slots --pid P --v 262,120 --seconds 30 --run-dir <run>\layer3
python tools/grb_memprobe.py slots --pid P --instance 0x… --cloth <cloth .data>            # one object, no search
```

- **Finding instances.** It finds every cloth instance through the verified vtable (one pass
  over resident private read-write memory), or takes `--instance` addresses.
- **Sampling.** At `--hz` (default 10) it re-reads each instance's header, then reads slots 0, 1
  and 3 (V × 16 B each). For each particle it keeps the largest and the mean |slot 0 − slot 3|,
  and the largest |slot 0 − slot 1|. It also lists every non-zero w lane it sees in slots 0
  and 3.
- **Matching a reference cloth.** With one (`--cloth`, default the staged vanilla kilt), it pairs
  each instance with a cloth LOD: by V, then, when V is shared, by the scalar at `obj+0xBC`.
  Offline, that tells male LOD0 (0.01) from female LOD0 (1.0082). It then reports:
  - `by_height`: five rest-height bands from the waist (0) to the hem (4), with the mean and
    largest per-particle distance from slot 3;
  - `by_kind`: each per-vertex kind's range and its Spearman correlation with that distance (R3).
- **Output.** Per-particle arrays go to the run file. Exit 0 when at least one instance sampled
  validly.
- **Selftest 47/47.** The child process now holds a static "skinned target" at its fake
  instance's slot 3.
  - Particles above the fold read 0.0 from it; hem particles read ≥ 0.59 m.
  - The pinned ring's w = −1 is reported.
  - The height bands rise toward the hem.
  - The synthetic kind 0 correlates at Spearman 0.93.

**T1 is staged** in `D:\GRB_Backups\2026-11-30_lane2a\T1_maxdist\` on SylDesk: both patch forges,
a README, `SHA256SUMS.txt` and the builder. Nothing is installed.
- The female kilt is S1, plus:
  - LOD0 kind 0: a gradient by rest height. 0 for the top 20% (80 of 262 particles stay pinned),
    then linear up to 1.0 at 80% depth.
  - Kind 2: 1.0 on every particle of both LODs.
- The male file is S1's.

> **Verified (offline):**
> - Each file was packed with `clothwrap.py --pack` into its own S1 container. The packed payload
>   is byte-identical to the edited one.
> - 1,128 bytes differ from S1, all inside the cloth packages.
> - The packages are identical across the two forges.
> - Decoded back:
>   - kind 0 runs 0–1.0 (LOD0) and 0–0.99 (LOD1);
>   - kind 2 is 1.0005 (LOD0) and 1.0004 (LOD1);
>   - the gravity sign bytes are `41` ×4 per LOD.

The T1 window (the hub installs; a female operator in the kilt):
1. `asset --instance`, against both T1 and S1. Expected: 0 bytes of difference from T1.
2. `kilt --seconds 40`.
3. `slots --v 262,120 --cloth <T1 female .data>`.

If kind 0 is MaxDistance:
- the hem rides up (the ratio falls well below vanilla's 0.76–0.97);
- the lower height bands stray from slot 3 by far more than 1.5 cm.

If nothing changes, kind 0 isn't the pin, or GRB doesn't read this per-vertex data.

**Added the same day, for the unattended route:**
- `slots --instances-from <memprobe_kilt.json>` reuses the `cloth_instances` that a `kilt` run
  on the same pid found, so sampling starts within a second instead of after a ~45 s search.
  It refuses (exit 2) a JSON from another pid.
- `slots --ready-file` is written once a sample is valid. A stale one is removed at start, as
  for `kilt`.
- The selftest passes 49/49.

### The windows R1–R3 and T1 need (for the unattended route, 2026-12-04)

These are written against [`test-harness.md` §11.1](test-harness.md#111-the-unattended-route-m5-2026-12-04).
Each window keeps `kilt` as the run's `probe`, so the verdict path (`stats.ratio_to_rest.median`
over kilt-motion's standing phases) doesn't change. Layer 3's extra reads come **after** the
drive, on the same pid. All of them are read-only and run under `--mem-mb 768`.

**What the orchestrator would need: a list of extra in-world steps after the drive.** Each step
is either a read-only layer-3 call, or a layer-3 call with its own ready file followed by a second
kilt-motion drive. Today `in_world` has one `probe` and one `drive`. The extras are the
integrator's call. Without them, the fallback is noted per window.

| Window | Install | Operator | In world, in order | Adds | Settles |
| --- | --- | --- | --- | --- | --- |
| **A: R1 + R2** | vanilla (`vanilla-pad`, no put-in) | female, in the kilt | prepare → `kilt --seconds 60` probe → kilt-motion → **extra:** `slots --instances-from <run>\layer3\memprobe_kilt.json --seconds 40 --ready-file <run>\layer3\slots.ready` → kilt-motion again, gated on `slots.ready` (written within 1 s) | about 60 s | R1: how far each height band of female LOD0 strays from slot 3 through walk, stop, sprint, settle and turn. R2: every other cloth instance's numbers and w lanes |
| **B: R3** | vanilla | **male**, in the kilt | the same as A | about 60 s | R3: `by_kind` for male LOD0. Does freedom from slot 3 follow kind 0 (Spearman)? |
| **C: T1** | put in `T1_maxdist\` (4 files, both patch forges, like S1) | female, in the kilt | prepare → `kilt --seconds 60` probe → kilt-motion → **extra:** `asset --instance --cloth <T1 female .data> --cloth <S1 female .data>` (about 50 s, no motion needed) → **extra:** `slots --instances-from … --v 262,120 --cloth <T1 female .data> --seconds 40 --ready-file …` → kilt-motion again → take-out | about 2 min | Whether T1 loaded (`asset`: 0 bytes of difference from T1). Whether the hem rides up (the verdict). Whether the lower bands come free (`slots`) |

**What each window reads, and what would count.**
- **A (vanilla):**
  - Expected if the female kilt is pinned: every height band's largest distance from slot 3 stays
    within about 2 cm, with no overshoot on stopping.
  - If the lower bands stray by 5 cm or more and settle after a stop, it is partly free. That
    would contradict the windows' 16-particle reading.
  - The same run gives the scripted vanilla kilt baseline the verdict still lacks.
- **B (male, vanilla):**
  - Male LOD0's kind 0 runs 0.99 at the waistband down to 0 at the hem. Its waistband is also
    w-flagged.
  - If kind 0 is MaxDistance, the free particles are the ones with high kind 0 (outside the
    flagged waist), and `by_kind["0"].spearman_vs_max03` comes out clearly positive.
  - Only the male cloth's slot-3 distances say this; the kilt ratio won't.
- **C (T1):**
  - First `asset`: female LOD0 and LOD1 framed, with 0 bytes of difference from T1 and 1,128
    from S1 across the two packages.
  - If T1 didn't load, everything after it is moot. Call it `not-loaded`, not a null.
  - If T1 loaded and kind 0 is MaxDistance: the hem rides up (the existing rule, standing median
    ≤ 0.3, says `rides-up`), and `slots` shows bands 3–4 straying far beyond 2 cm.
  - If T1 loaded and nothing changes: kind 0 isn't the pin, or GRB doesn't step with this
    per-vertex data.

**Without extra steps.**
- **A:** run `slots --seconds 60 --ready-file` **as** the probe, with `ready_timeout` 120. The
  vtable search takes about 45 s before the first sample. This loses that run's kilt ratio.
- **C:** don't run it without the `asset` read. A T1 null without proof of loading would repeat
  July's ambiguity.

**Priority:** C first (the decisive one), then A (it's also the vanilla baseline), then B. B needs
a male Ghost at character select. The path clicks "the character card", so the maintainer sets
that up once.

### The windows as run specs (2026-12-04, after M5; supersedes the extra-steps plan above)

The orchestrator's `in_world` has three roles: prepare, probe and drive. So layer 3 now delivers
every read from its **one probe call**:
- `kilt --slots` samples slots 0, 1 and 3 of the instances its locate found, on the same ticks as
  the hem. That gives a `slots` block, the same as the `slots` command's.
- `kilt --asset-cloth F` (repeatable) runs the which-data-loaded diff after sampling. That gives an
  `asset` block, which stops once every reference has a framed copy.

The verdict path (`stats.ratio_to_rest.median`) and the ready-file semantics are unchanged. The
probe just runs longer: locate (up to the limit), then the 60 s of samples, then the asset read
(up to 60 s), so its `bound` grows. Selftest 52/52.

Paths below are SylDesk's. `T1F` is `D:\GRB_Backups\2026-11-30_lane2a\T1_maxdist\DataPC_patch_01\1_-_Cloth_FTP_Kilt.data`,
and `S1F` is `D:\GRB_Backups\2026-11-30_lane2a\S1_gravity\DataPC_patch_01\1_-_Cloth_FTP_Kilt.data`.

| Window | Install | Spec to copy | `in_world.probe` | Reads (in the probe's JSON) |
| --- | --- | --- | --- | --- |
| **C: T1** (first) | **put-in**: T1 in both patch forges | `s1a-pad.run.json` → `t1-pad.run.json`, hooks `lane2a-t1.hooks.json` | `args: ["--mem-mb","1024","kilt","--seconds","60","--hz","10","--cloth",T1F,"--slots","--asset-cloth",T1F,"--asset-cloth",S1F]`, `ready_timeout: 75`, `bound: 240` | `asset.packages`: female LOD0 and LOD1 against T1 should be `identical` (0 bytes); against S1, 1,128 bytes over the two packages. Then the verdict. Then `slots[female0].by_height` (bands 3–4) and `by_kind` |
| **A: R1 + R2 + vanilla baseline** | vanilla | `vanilla-pad.run.json` | `args: ["--mem-mb","1024","kilt","--seconds","60","--hz","10","--slots","--no-early-stop","--locate-timeout","75"]`, `ready_timeout: 90`, `bound: 240` | `stats` (the scripted vanilla baseline); `slots[female0].by_height` (R1); every other `slots[]` entry's distances, `slot0_to_slot1_m` and `w_nonzero` (R2) |
| **B: R3** | vanilla | `vanilla-pad.run.json` (a copy, e.g. `vanilla-pad-male.run.json`) | `args: ["--mem-mb","1024","kilt","--seconds","60","--hz","10","--slots"]`, `ready_timeout: 75`, `bound: 200` | `slots[male0].by_kind["0"].spearman_vs_max03` and `by_height` |

**What each needs first.**
- **C:**
  - **The maintainer repacks T1 with ATK**, as was done for S1 (`S1_repacked`). The harness copies
    already-repacked forges and never runs ATK.
  - That gives a `T1_repacked\` folder with a README block, "T1, already repacked by ATK", like
    S1's.
  - Then `lane2a-t1.hooks.json`: `lane2a-s1.hooks.json` with the put-in pointing at that block and
    the `launch` checks set to T1's forge hashes. The start and end checks (vanilla) are unchanged.
  - Back up before the repack (CLAUDE.md rule 1). This is the hub's lane.
- **A:** nothing; it runs as `vanilla-pad`.
  - `--no-early-stop` makes pass 1 collect every cloth instance for R2. That costs locate time
    (20–60+ s), hence the 75/90 s.
  - Under contention it may stop at 75 s with a partial list. R1 and the baseline don't need the
    rest.
- **B:** a male Ghost the path can pick at character select (it clicks "the character card"). The
  maintainer sets that up once.

**What counts.**
- **C:**
  - **Not loaded:** `asset` shows no framed copy identical to T1. That's `not-loaded`, not a null.
  - **Loaded, hem rides up:** the verdict says `rides-up`, and the lower bands stray far beyond
    2 cm. That makes kind 0 MaxDistance (0 = pinned): the hem was held.
  - **Loaded, hem still hangs:** kind 0 isn't the pin, or GRB doesn't step with this per-vertex
    data.
  - In both loaded cases, `by_kind` within T1 also says whether freedom follows kind 0.
- **A:** every band of female LOD0 within about 2 cm of slot 3, with no overshoot after stops,
  means pinned in vanilla too. Any other cloth with large distances is R2's positive control. Its
  w values say whether w is inverse mass.
- **B:** a clearly positive Spearman for male LOD0 kind 0. Kind 0 runs 0.99 at the waist → 0 at the
  hem, and the waistband is w-flagged.

**Still the integrator's call, from the vanilla-pad run:** count standing rows by waist height
(≥ 0.85 m) rather than by phase name. In that run, settle2 sat in a held lower stance (waist
0.61 m).

**S1a-pad with the full read** (the maintainer's next run, put-in of S1):

```
--mem-mb 1024 kilt --seconds 60 --hz 10 --slots --no-early-stop --locate-timeout 75
  --asset-cloth D:\GRB_Backups\2026-11-30_lane2a\source\DataPC.forge\1733659031182_-_Cloth_FTP_Kilt.data
  --asset-cloth D:\GRB_Backups\2026-11-30_lane2a\S1_gravity\DataPC_patch_01\1_-_Cloth_FTP_Kilt.data
```

This is one `args` list. Use `ready_timeout` 90 and `bound` 240.
- **Asset references: female only.** The scan stops once every reference has a framed copy. A male
  reference never resident would keep it running to `--asset-timeout`.
- **Without R2,** drop `--no-early-stop --locate-timeout 75` and keep `ready_timeout` 60. The
  locate then usually ends in 15–40 s.

Reads:
- the verdict (`stats`);
- `asset.packages`: the female LODs against vanilla read 4 bytes each (the sign bytes, `41`);
  against S1 they read `identical`;
- `slots[female0]`: `gravity_obj180` should read +10 again, with `gravity_sign_byte` `41`;
  `by_height` is R1 under S1;
- the other `slots[]` entries are R2.

The `slots` block now reports each instance's `gravity_obj180` and `gravity_sign_byte`, read from
the header it re-reads every tick anyway.

**Run time:**
- locate: up to 75 s (15–40 s with the early stop);
- sampling: 60 s;
- asset: 10–45 s, capped at 60 s;
- JSON: about 1 s.

Worst case about 200 s, so the bound is 240 s. The ready file still comes right after the first
valid hem sample: after the locate, before the slots and asset work.

**Correction, on the vanilla-pad run's p10 of 0.653.** The slot-3 pick doesn't explain it: on
the pinned kilt, slot 3 sits within about 1.5 cm of slot 0, about 0.03 in ratio. The 0.65 is the
held lower stance. It began about 1.5 s into settle and lasted the remaining 47 s of the 60 s
sampling, so about 79% of the rows sit at 0.65.

## What's left

- [x] **Step 6:** relaunch check. Done on the second launch (see above).
- [ ] Step 4 with the harness: a vanilla run under the same walk script as S1a, through the
      orchestrator (`--ready-file`, then layer 2's kilt-motion).
- [ ] A male character in the kilt, to confirm the male LOD0 instance looks the same (V = 262).
- [ ] What slots 1–4 hold. Not needed for the number.
- [ ] Generalise beyond the kilt. `kilt` is the cloth locator with the kilt's fingerprints; any
      cloth `.data` works with `--cloth`, for example the coat for the poncho goal. The cloth
      instances list (`cloth_instances` in the JSON) already shows every simulated cloth's V and
      buffers.
- [ ] The Vulkan exe (`GRB_vulkan.exe`) has no RVA. L2 and L3 still apply there.
- [x] **Which data loaded** (see the section above). Vanilla: the package is resident, 0 bytes
      differ, and the instance holds (0, 0, −10). S1 (2026-12-04): the package is our copy and the
      instance holds (0, 0, +10), yet the hem hangs. That's the third case.
- [ ] What holds the hem under +10 gravity. The offline analysis is done (see above). The female
      LOD0 kilt is pinned to its target, and the leading cause is per-vertex kind 0 = 0
      (MaxDistance, inferred). `slots` (for R1–R3) is built, and T1 is staged in
      `T1_maxdist\`. Both need windows: a vanilla one for R1/R2 (R3 needs a male operator), and
      a T1 launch.
