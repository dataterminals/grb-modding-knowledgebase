# Reflex3 chain templates — how vanilla builds a bone-physics chain

*Written 2026-09-20 from the physics record decode of that day. Every number here was read out
of the install's skeleton resources with [`tools/reflex3.py`](../tools/reflex3.py); nothing was
written or launched. Format background: [`skeleton-reflex3-physics.md`](skeleton-reflex3-physics.md).*

> **Why this page exists.** There is no vanilla garment that flows on bones alone (2026-09-16):
> every flowing coat, cape and kilt is cloth, and bone physics swings *danglers* — hair, straps,
> zipper pulls, backpacks. A poncho on bones is therefore a **new, hand-authored chain rig**, and
> this page is the set of vanilla recipes to copy from. Hair is the closest thing the game has to a
> hanging panel: a strand is a chain of four or six physics records, stiff and heavy at the root,
> loose and light at the tip, and only allowed to swing *away* from the body.

---

## What one physics record says

A type-21 record drives **one bone**. The fields an author sets (full layout on the format page):

| Field | Unit | What vanilla does with it |
| --- | --- | --- |
| `BoneID`, `ParentBoneID` | CRC32 of the bone names | the driven bone and what it hangs from |
| swing 1 `[min, max]` | degrees (stored as radians) | side-to-side limit; symmetric on hair |
| swing 2 `[min, max]` | degrees | fore-and-aft limit; **one-sided** wherever the body is on one side |
| slide X / Y / Z | metres | off on every garment and hair record; only weapons use it (≤ 2.5 mm) |
| mass\* | — | `0.2` default; `0.4 → 0.1` down a hair strand; `5.0` for a whole backpack |
| spring\* | — | `0` on hair and garments; `25` on backpacks (spring-returned to rest); `20` with slide |
| slide damping\* | — | `0` unless slide is on (then `0.95` / `0.98`) |
| `p3` | — | `0` default; `0.6` on hair strands, `0.8` ponytail, `1.0` backpacks — **meaning unresolved** (swing damping or centre of mass; both fit) |
| gravity | m/s² | `9.8` everywhere |
| gravity factor\*, wind factor\* | — | `1.0`, `1.0`; wind `0` on knives and one backpack |

\* inferred name, from value distributions and ATK's Mirage field list. The five matrices of a
physics record are derived, not authored: local bind twice, the parent's character-space frame, and the swing
rest frame twice (equal to the local bind in 1,194 of 1,362 records). See the format page for how
the character-space frame is computed.

> **Verified:** the layout and every value below. **Inferred:** the field names marked \*, the
> swing-axis reading under *The frame*, and every design choice under *The poncho rig*. Template 8
> and the poncho rig were added 2026-11-29.

---

## Template 1 — a hair strand (`Tsec_Herzog_Hair_Skeleton`, 28 records)

Six strands of four bones and two of two, all hanging from bones the rig parents under `Head`.
Segment length ≈ 5 cm. Read root to tip:

| depth | swing 1 | swing 2 | mass\* | `p3` | link length |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | ±10° | 0 … +25° | 0.4 | 0.6 | 0.048 m |
| 2 | ±15° | −1 … +30° | 0.3 | 0.6 | 0.051 m |
| 3 | ±20° | −3 … +35° | 0.2 | 0.6 | 0.051 m |
| 4 (tip) | ±25° | −5 … +40° | 0.1 | 0.6 | — |

The shorter strands taper the same way from a tighter start (±5° / 0 … +15°, mass 0.4) to ±20° /
−5 … +40° (mass 0.1). The two-bone strands sit at ±5° / −3 … +5° (mass 0.3, `p3` 0.25) then ±10° /
−3 … +10° (mass 0.2, `p3` 0.1).

**The pattern:** limits widen by 5° per link, mass falls by 0.1 per link, fore-aft swing is
one-sided at the root and opens up by a few degrees toward the tip. The strand can swing *out* from
the head freely and *into* it hardly at all. **That one-sided limit is the collision proxy** — no
record on any hair rig carries a collision shape.

`Tpri_Hair_Addon_Rosa` is the same 28-record rig with different bone names.

## Template 2 — a long chain and a tuft (`FTP_Casper_Hair_Skeleton`, 8 records)

Two chains straight off `Head`. The six-bone chain is the deepest physics chain on any garment-like
rig in the game:

| depth | swing 1 | swing 2 | mass\* | `p3` |
| ---: | --- | --- | ---: | ---: |
| 1 | ±3° | ±3° | 0.2 | 0 |
| 2 | ±5° | −145 … +4° | 0.2 | 0 |
| 3 | ±10° | ±10° | 0.2 | 0 |
| 4 | ±10° | ±10° | 0.2 | 0 |
| 5 | ±15° | ±15° | 0.2 | 0 |
| 6 | ±15° | ±15° | 0.2 | 0 |

The two-bone tuft: [−10, +2°] / ±170° then [−15, +5°] / ±15°, mass 0.2, `p3` 1.0. Link lengths
5–10 cm. Note the second link's −145° fore-aft limit: one link is allowed to fold almost flat while
the rest are held tight.

## Template 3 — a ponytail that swings back only (`Tter_ponytail_layla`, 4 records)

Four links of 7–8 cm, every one `[0, +90°]` / `[−45, +45°]`, mass 0.2, `p3` 0.8. No taper: the
whole tail may swing 90° backward and not at all forward, and ±45° sideways.

## Template 4 — a single hanging panel (`Player_Kilt_Addon`, 1 record)

One bone, **45.5 cm** long, hanging from a bone parented under `Hips`: ±15° / ±5°, mass 0.2,
`p3` 0, gravity 9.8. The kilt also has a cloth; this record sits beside it. Like the trench rig, it
moves no mesh (0 weight on its bone across the kilt's meshes, 2026-09-16), but it shows a panel can
be one long bone rather than a chain.

## Template 5 — straps, pulls and the pack itself (`BP_wStraps_Hill_MEDIUMVEST`, 6 physics records of 22)

| bone hangs from | swing 1 | swing 2 | mass\* | `p3` | what it is |
| --- | --- | --- | ---: | ---: | --- |
| `RFX_BackPack` | ±2° | −1 … +2° | **5.0** | 1.0 | the whole pack: heavy, barely moves |
| `T_Strap01`, `T_Strap02` | 0 … +10° | ±20° | 0.2 | 0 | shoulder straps |
| `T_Strap03` | 0 … +5° | 0 … +20° | 0.2 | 0 | |
| `T_Zipper01`, `T_Zipper02` | ±30°, ±60° | −5 … +19°, −5 … +26° | 0.2 | 0 | zipper pulls |

The `T_` bones are static anchor bones the physics bones hang from — the same grammar as the trench
coat's `T_SpineTrenchCoat`. The 2026-09-16 check found the backpack meshes weighted to these driven
bones, so this is a rig that demonstrably moves geometry.

## Template 6 — what the trench coat's bones actually do (`Tsec_Trench_AddonSkeleton`)

Ten physics records with **swing 1 off** and swing 2 one-sided, `[−20°, 0]` on five and `[0, +20°]`
on five — panels allowed to fold one way — mass 0.2, `p3` 0. Their parents are the twelve bones a
pose-driven orientation record (type 9) hangs under `Spine2` and the shoulders. Beside them sit 36
hinge records (type 6), each blending a bone 50 % toward `T_SpineTrenchCoat` or one other bone. The
coat mesh carries no weight on the 48 record-head bones (2026-09-16); the 22 further bones of the
type-9 records were not checked, and what the rig moves is still open. But as
a *grammar* for a hanging garment it is the closest thing in the game: anchor bones under the spine,
one-sided fore-aft limits, no side swing.

## Template 7 — the slide record (`WI_LMG_MK48`, 4 records)

Weapon parts that translate rather than swing: slide on X and Y (one on Z too), limits ±0.5 mm to
2.5 mm, spring 20, slide damping 0.95–0.98, mass 0.4–0.8. Not a garment pattern; listed so the slide
fields have a worked example.

## Template 8 — a garment body on bones (`Addon_body_samFisher`, 22 records)

*Read 2026-11-29 with `reflex3.py`, the top's LOD0 through ATK, and a per-bone weight tally.*

The 2026-09-17 census put this rig at the top of the shortlist for a garment *body*: 22 constrained
bones driving the torso of `Tpri_Top_SamFisher_LOD0`, with 0 weight on parents. **It has no type-21
record at all.** It is seven identical three-bone units up the **back** of the torso, on the centre
line, from 13 cm to 41 cm above `Hips` (the body rig's +x is forward, so the drivers' x of −0.13 to
−0.19 m is the back surface):

| unit bone | record | what it does | weight on the top |
| --- | --- | --- | ---: |
| driver (under `Spine` / `Spine1` / `Spine2`) | **type 19**, by-name targets | follows a weighted blend of the spine — e.g. `Hips` 0.60 + `Spine` 0.32 + `Spine1` 0.08 at the bottom, `Spine1` 0.12 + `Spine2` 0.88 near the top | 0 |
| aim helper (child, zero offset) | **type 7** `LookAt` | aims the unit | 0 |
| moving bone (child, zero offset) | **type 24**, target = the aim helper | a ball joint with its cone limit switched **off** | **5,105** over the seven |

The seven type-24 bones, bottom to top, are `3017F5E8`, `A91EA452`, `DE1994C4` (drivers under
`Spine`), `407D0167`, `377A31F1`, `AE73604B` (under `Spine1`) and `D97450DD` (under `Spine2`). No
name dictionary has them. They are the seven bones `rebind_check --donor` flags on a new mesh for
this top; see the [2026-12-03 research-log entry](../meta/research-log.md#lane2b-preflight-2026-12-03).

An eighth driver at 48 cm, under `Spine2` and blended `Spine2` 0.8 + `LeftShoulder` 0.1 + `RightShoulder` 0.1,
carries no physics of its own, but its zero-offset child `49cb4d4c` holds **2,052** weight entries —
a follow-only bone the census counts nowhere, because no record names it. A ninth driver at 56 cm
has no record. The moving bones point **up** the spine (local X ≈ +z), not down a hem.

Type 24 is the scarf's record too, so the two can be set side by side. samFisher's seven are 677 B
each; the scarf's five open with the same layout:

| | `TP_HunterScarf_A_Skeleton` (5) | `Addon_body_samFisher` (7) |
| --- | --- | --- |
| target | `Neck`, by name | the unit's own aim helper |
| first vec4 | (θ, ≈0, 30–42°, 0), θ = 0, ±90°, ±130° around the neck | (0, 0, 0, 0) |
| byte after the target | `01` | `00` |
| three angle pairs | ±180° each | ±180° each |
| trailing `u32` | 0 | 2 |

*Inferred:* the vec4 is a cone (direction θ, then a min–max angle) behind a gate byte; the scarf
keeps each bone inside a 30–42° cone around the neck, and samFisher leaves its cone open. No
type-24 record in either rig contains the float 9.8 anywhere (verified), so *inferred*: whatever it
simulates is not gravity swing.

**Where the top's skin really goes** (37,901 weight entries on 78 bones, LOD0):

| rig | weight entries |
| --- | ---: |
| `Regular_Male_Reflex_SklAdd` — the character's own helper rig | 16,276 (43 %) |
| `addon_collar_samFisher` — 11 **type-20** records round the collar | 8,786 (23 %) |
| `Addon_body_samFisher` — 7 moving bones + the follow bone | 7,157 (19 %) |
| `Regular_Male_Body_Skl` — plain body bones | 4,157 (11 %) |
| four bones in none of these | 1,525 (4 %) |

So vanilla's soft torso is a **deformation rig**: bones that ride a smoothed blend of the spine and
jiggle on unlimited ball joints, painted under a top that is mostly skinned through the
character's corrective rig. It is not a hanging garment, and it has no chain deeper than one bone.

> **Verified:** every count, blend weight, offset and byte above. **Inferred:** "deformation rig",
> the cone reading of the vec4, and that type 24 carries no gravity term.

---

## The poncho rig

*2026-11-29: a real spec, generated onto a real donor, checked by ATK. **Nothing has been loaded in
game.** Files: [`examples/poncho-rig/`](../examples/poncho-rig/README.md).*

### What it borrows from samFisher, and what it changes

The 2026-09-20 recipe was drafted without Template 8. Set against it:

**Borrowed**

1. **The donor itself.** The rig goes *into* `Addon_body_samFisher` (ClassID `1934180672076`): a
   vanilla garment-body rig, rooted at `Reference`, already carrying `Spine2` at the body's bind
   pose, and assigned by five vanilla tops (`TP_Top_SamFisherIcon`, `…_ForHeavyVest`,
   `TP_Top_4thEchelon`, `…_NoBackBone`, `TP_Top_Echelon`). Overriding it by ID needs no build-table
   edit, and no fake body bones are added.
2. **Its records, untouched.** `reflex3_write.py --append` keeps samFisher's 22 records byte for
   byte (21,381 B) and adds the poncho's after them, so the tops it serves keep their back motion.
3. **Paint only what moves.** samFisher puts 0 weight on drivers and aim helpers. The poncho's
   anchors take only the 8 cm yoke above the first pivot. Everything that should swing goes on the
   links.
4. **Skin the yoke like a top.** 54 % of the top's skin is on body and corrective bones, and only
   19 % on samFisher's back rig. A real poncho mesh should take the shoulder yoke from a vanilla top
   (`grbblend.py transfer-weights`) and paint only the hanging part onto the chain. The placeholder
   does not do this; it is a test object.

**Changed — kept from the hair, not from samFisher**

1. **Type 21, not type 24.** Type 21 is the record with gravity, mass and one-sided limits. It is
   fully decoded, and the generator has reproduced vanilla rigs from it to the float. samFisher's
   type 24 has an open cone and no 9.8, and nothing can write type 19, 7 or 24 yet.
2. **Chains, not single bones.** samFisher's depth is one. A hem needs four links.
3. **The anchor is `Spine2` alone.** samFisher's drivers follow blends (`Spine2` 0.8 + shoulders
   0.1/0.1 at the shoulder line). Writing a type-19 blend is the upgrade path. Until then the
   poncho's yoke will not follow a shrug, and the side panels will not follow a raised arm.

### The frame (inferred, and it replaces the old "mirror the sign" step)

On all six four-link `Tsec_Herzog_Hair_Skeleton` strands, the root link's local **X** runs down the
strand, local **+Y** points out of the head (2–25° from the outward direction, against a rough
skull centre), and the strand's rest curvature bends about local **Z** (−0.76 to −1.00 of the bend
axis). With swing 2 one-sided
at `[0, +25°]`, the reading is: **swing 2 turns the link about Z, and its positive side tilts the
link toward +Y, away from the body.** So every poncho strand is built with X down the panel, +Y out
of the body and Z = X × Y. Then one set of limits serves all six strands, and no sign needs
mirroring for the back panels. The kilt fits the same reading (X down, swing ±15° / ±5°).

### The numbers ([`rig.json`](../examples/poncho-rig/rig.json), written by `make_spec.py`)

| strand | anchor `T_Poncho_*` (body frame, m) | panel lean | links `RFX_Poncho_*_01…04` |
| --- | --- | --- | --- |
| FL / FR | (+0.14, ±0.10, 0.56) | 12° forward | first pivot 8 cm below the anchor, then 12 cm apart |
| SL / SR | (−0.02, ±0.22, 0.58) | 35° outward, over the A-posed arm (~38°) | same |
| BL / BR | (−0.19, ±0.10, 0.56) | 10° backward | same |

Per link, template 1 exactly: ±10° / 0…+25°, mass 0.4 → ±15° / −1…+30°, 0.3 → ±20° / −3…+35°,
0.2 → ±25° / −5…+40°, 0.1; `p3` 0.6, gravity 9.8, factors 1.0, slide off. 30 bones, 24 records,
9,264 B of physics (the Hill backpack is 50,587 B). The hem sits about 0.55 m below the anchors,
at hip height.

### Built and checked (2026-11-29)

```
python examples/poncho-rig/make_spec.py <Addon_body_samFisher.data> > examples/poncho-rig/rig.json
python tools/skeleton_bones.py <Addon_body_samFisher.data> --spec examples/poncho-rig/rig.json --out bones.data
python tools/reflex3_write.py bones.data --generate examples/poncho-rig/rig.json --body <Regular_Male_Body_Skl.data> --append --out 1_-_Addon_body_samFisher.data
```

- **ATK's reader** accepts the bones-only file, the final file and a physics-only variant
  (`Failed = False`, 62 bones, every parent and global position as specified, subtree counts
  recomputed). **ATK's `Skeleton.Write` re-serialises all three byte for byte**, as it does vanilla
  samFisher (25,220 B) and the kilt (957 B).
- `reflex3.py` reads the spliced blob as 46 records with 0 errors. The first 21,381 B are
  samFisher's blob exactly, and the 24 new records are the physics-only blob's body exactly.
- The character-space frame `m2` is the same quantity for a `Reference`-rooted rig as for a
  `Spine2`-rooted one. The formula regenerates the Spine2-rooted Hill backpack to 0.0001.
- The build is deterministic: the same inputs give the same SHA-256.

### What this still does not give you

Collision (the limits are all there is), wind, the meaning of `p3`, a blended anchor. Above all: **a
blob the game did not compile has never been loaded.** That is the Hill test, and it gates this
rig's first launch. The order is in [`meta/next-session.md`](../meta/next-session.md), lane 2B
step 2.
