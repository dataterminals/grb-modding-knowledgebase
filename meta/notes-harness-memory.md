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
(layers 1–4, the orchestrator, the interface contract v1) is described in `meta/test-harness.md`,
which the integrator owns.

> **Status (2026-12-03):** working on vanilla.
> - The selftest passes 32/32.
> - One live session on SylDesk, with the maintainer in game, found the kilt's particle buffer,
>   read it while the character stood, walked and crouched, and built three locators.
> - `kilt --seconds 10 --pid P` runs in about 32 s end to end.
> - **Not yet checked:** that the locator survives a relaunch (live step 6). The male kilt has
>   not been seen live either; only the female one was worn.

## The number

```
hem_drop(t) = mean_z(waist particles) − mean_z(hem particles)      metres, +Z up
ratio(t)    = hem_drop(t) / hem_drop(rest pose)
```

- **Hanging** hem: ratio near 1. Standing on vanilla read 0.76–0.95, depending on the idle pose.
- **Riding** hem: ratio falls well below that.
- **Above the waist**: ratio goes negative once the hem passes the waist.

`kilt --seconds N` samples at `--hz` (default 10) and prints, for each of `hem_drop_m` and
`ratio_to_rest`, the mean, median, min, max, p10 and p90. `--samples` adds every
`[t, hem_z, waist_z]` to the JSON. `--run-dir` always writes them to `memprobe_kilt.json`.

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

One launch: SylDesk, `GRB.exe` (DX11), build ChangeList 7793716 (`E450_1.24`), vanilla install,
female Ghost in the kilt, solo. Every read was read-only.

> **Verified (live):**
> - **Access.** `OpenProcess(VM_READ | QUERY_INFORMATION)` works. The process had 10.15 GB of
>   private read-write memory, 3.5–3.9 GB of it resident.
> - **The particle buffer is `Vector4[]` (AoS, 16 B), in cloth-local space, Z up, metres.**
>   - Walking does not translate it; a crouch lowers the waist by about 0.3 m.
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
> - That the RVA and the header flag `0x13` survive a relaunch (step 6, not yet run).

## How the probe finds the buffer

The probe never relies on an absolute address. It runs one pass over GRB's resident, private,
read-write memory, searching for three needles at once:

1. **L0, the cloth-instance vtable.** It looks for the qword `GRB.exe base + 0x4B28850`. The
   default `kilt` only does so after a guard passes: that address must be in a read-only image
   page, and its first four slots must point into GRB.exe's executable pages. A different build
   fails the guard, and L0 is skipped. Each hit whose `V` matches a fingerprint offers its slot
   buffers. **Slot 0 is the preferred locator.**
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
  first live run, before L0 and L2 existed, but took 172 s.

By default `kilt` tries only the LOD0 fingerprints (`male0`, `female0`; `--lod all` for every LOD).
`male0` and `female0` share their sizes, so one search covers both.

**Measured on the live game:**

| Version | Locate time | Notes |
| --- | ---: | --- |
| First version: L1 + L3, all four fingerprints | 322 s | |
| L2 only, LOD0 | 12.6 s | |
| L0 + L2, LOD0 | 21–22 s | `bytes.find` ≈ 1.1 GB/s per needle |
| End to end, `kilt --seconds 10` | 32 s | |

## Vanilla readings

These come from the live session, female LOD0, on the slot-0 buffer or its copies. They are a
first look, not a baseline: the baseline must use layer 2's walk script.

| Stretch | hem_drop (m) | ratio_to_rest | Notes |
| --- | --- | --- | --- |
| Standing idle, 25 s | 0.444 – 0.447 | 0.756 – 0.760 | waist Z 0.9357 constant |
| Standing, later (3 runs, 10–20 s each) | 0.548 – 0.564 | 0.93 – 0.96 | another idle pose |
| Walking and crouching, 25 s | 0.103 – 0.552 | 0.18 – 0.94 | walking 0.59–0.92; crouches push it down to ~0.18 |

> **Take-away for the thresholds:** vanilla standing already varies between 0.76 and 0.95, and a
> crouch drags the ratio down to ~0.2. A STEP 1 reading means something only against a vanilla
> run with the same script, without crouching.

## Live recon: done and left

| Step | What | State |
| --- | --- | --- |
| 1 | Access works (`regions`) | ✅ 2026-12-03 |
| 2 | Locate the buffer | ✅ found by L3, then by L0 and L2 |
| 3 | Read it while standing, walking, crouching | ✅ the numbers track the motion |
| 4 | Vanilla baseline for the thresholds | ⏳ partly; needs layer 2's walk script and the orchestrator |
| 5 | Stable locator | ✅ L0 (vtable + slot 0) and L2 (header) |
| 6 | Second launch: L0 and L2 still find it | ⏳ not run |
| — | Male kilt seen live | ⏳ not run; its fingerprint shares the female's sizes |

## What's left

- [ ] **Step 6:** relaunch, then `kilt --locate-only --pretty`. Check that `vtable.check` is true,
      the locator is `vtable:slot0`, and the `header:*` counts are non-zero. If the header flag has
      changed, L0 still works; if the RVA has changed, L2 does.
- [ ] Step 4 with the harness: a vanilla run under the same walk script as S1a.
- [ ] A male character in the kilt, to confirm the male LOD0 instance looks the same (V = 262).
- [ ] What slots 1–4 hold. Not needed for the number.
- [ ] Generalise beyond the kilt. `kilt` is the cloth locator with the kilt's fingerprints; any
      cloth `.data` works with `--cloth`, for example the coat for the poncho goal. The cloth
      instances list (`cloth_instances` in the JSON) already shows every simulated cloth's V and
      buffers.
- [ ] The Vulkan exe (`GRB_vulkan.exe`) has no RVA. L2 and L3 still apply there.
