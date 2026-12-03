# A poncho on bones — the rig spec, generated

*2026-11-29. Lane 2B of [`meta/next-session.md`](../../meta/next-session.md): a NEW mesh that moves
like a garment, through Reflex3 bone physics instead of cloth. **The rig is checked against ATK's
own reader and writer; the placeholder mesh only up to ATK's in-memory import. Nothing has been
loaded in game.***

This folder turns the inferred poncho recipe into a spec, and the spec into a skeleton the game
could load. The rig is six strands of four links each — front, side and back, left and right —
hung under `Spine2` and generated **into a vanilla garment-body rig**, `Addon_body_samFisher`
(ClassID `1934180672076`). That rig's own 22 records are kept byte for byte. Why that donor, and
what the rig takes from it and what it does not:
[`reference/reflex3-chain-templates.md`](../../reference/reflex3-chain-templates.md#the-poncho-rig).

| File | What it is |
| --- | --- |
| [`make_spec.py`](make_spec.py) | Writes `rig.json` from a few readable numbers: anchor positions, panel lean, link lengths, and template 1's limits. Reads the donor only for `Spine2`'s bind transform. |
| [`rig.json`](rig.json) | The spec. `bones` feeds `skeleton_bones.py`, `records` feeds `reflex3_write.py --generate`, and the `_global` / `_spine2` keys feed the placeholder script. Both tools ignore keys they do not read. |
| [`placeholder_poncho.py`](placeholder_poncho.py) | Runs inside Blender through [`tools/blender/grbblend.py`](../../tools/blender/README.md). Builds six flat panels plus a yoke, weighted down the chains, in GRB's mesh space. It is a test object, not a garment. |

## Rebuild it from nothing

You need the two vanilla containers, read out of `DataPC.forge` with no unpack:

Run everything below from a scratch folder, not the install. `<repo>` is this repository's path.

```powershell
python -c "import sys; sys.path.insert(0, r'<repo>\tools'); import data_inspect as di; [open(f'{i}_-_{n}.data','wb').write(b) for i,n,b in di.forge_lookup(r'<install>\DataPC.forge', {'Addon_body_samFisher','Regular_Male_Body_Skl'})]"
```

Copy `oo2core_7_win64.dll` from the install into the scratch folder: `make_spec.py` only looks
next to the file and in its parent folders (`skeleton_bones.py` and `reflex3_write.py` also take
`--oodle`). Then:

```powershell
python <repo>\examples\poncho-rig\make_spec.py 1934180672076_-_Addon_body_samFisher.data | Out-File -Encoding ascii <repo>\examples\poncho-rig\rig.json
python <repo>\tools\skeleton_bones.py 1934180672076_-_Addon_body_samFisher.data --spec <repo>\examples\poncho-rig\rig.json --out bones.data
python <repo>\tools\reflex3_write.py bones.data --generate <repo>\examples\poncho-rig\rig.json --body 1536663479027_-_Regular_Male_Body_Skl.data --append --out 1_-_Addon_body_samFisher.data
```

(`Out-File -Encoding ascii` rather than `>`: in Windows PowerShell 5.1, `>` writes UTF-16, and
both tools read the spec as UTF-8.)

The build is deterministic. From the live SylDesk install on 2026-11-29 it gives
`1_-_Addon_body_samFisher.data`, 6,595 B, SHA-256 `8144d384…697220c`.

The placeholder mesh, and the pre-flight check on it:

```powershell
$env:PONCHO_SPEC = "<repo>\examples\poncho-rig\rig.json"; $env:PONCHO_OUT = "<scratch>\placeholder_poncho.glb"
python <repo>\tools\blender\grbblend.py run --script <repo>\examples\poncho-rig\placeholder_poncho.py
python <repo>\tools\rebind_check.py --skeleton 1_-_Addon_body_samFisher.data --mesh <scratch>\placeholder_poncho.glb --spec <repo>\examples\poncho-rig\rig.json
python <repo>\tools\atk_bridge.py 1881031560047_-_Tpri_Top_SamFisher_LOD0.data --import <scratch>\placeholder_poncho.glb
```

## What was checked (2026-11-29)

- **Bones.** ATK's reader accepts the file (`Failed = False`, 62 bones, every new parent and global
  position as specified). ATK's `Skeleton.Write` re-serialises it **byte for byte**, as it does
  vanilla samFisher and the kilt.
- **Physics.** ATK's reader and writer give the same result on the final file, and on a
  physics-only variant (no `--append`). `reflex3.py` reads 46 records with 0 errors. The first
  21,381 B are samFisher's blob exactly, and the 24 new records are the physics-only body exactly.
- **Placeholder.** 482 vertices in Blender, every one weighted, at most two influences. The GLB
  holds 514, because glTF splits vertices at seams (482 unique positions), so `rebind_check`
  reports 514. `rebind_check --spec` passes: **24 of 24** chain bones present and painted. ATK's importer resolves all 31 bone names
  to the CRC32 hashes the skeleton carries, and would write the donor top's exact vertex format
  (stride 48, `MATCHES DONOR True`). It drops the bone table from 87 to 31. Whether GRB minds a
  shorter bone table is untested.
- **Space.** ATK takes GLB coordinates as they are, with no y-up turn. GRB's mesh space is the
  character frame: x = left, y = back, z = height above the ground, in metres. The samFisher
  top's `LocalExtent` is x −0.53…+0.54, y −0.14…+0.20, z 1.04…1.67. The placeholder lands at
  x ±0.55, y −0.26…+0.29, z 0.97…1.56.

## Which `rebind_check` scope to use (2026-12-03)

Check a new chain with **`--spec`**. Adding `--donor <the vanilla samFisher top>` gives FAIL on
seven bones, and that FAIL is expected. The seven are samFisher's own type-24 back units, the
bones that deform the vanilla top's back (26 % of its LOD0 skin weight). The placeholder replaces
that top, so it has nothing to paint there, and painting it would blur R2's readout. Details in the
[2026-12-03 research-log entry](../../meta/research-log.md#lane2b-preflight-2026-12-03).

## Where the built files are

On SylDesk, outside the install and the repo: `D:\GRB_Backups\2026-11-29_poncho-rig\`, with
`SHA256SUMS.txt`.

| Folder | Contents |
| --- | --- |
| `R1_rig\` | `1_-_Addon_body_samFisher.data`: the rig, for the first in-game test |
| `R2_mesh\` | `placeholder_poncho.glb`, and a vanilla copy of `Tpri_Top_SamFisher_LOD0.data` to import it into with ATK |
| `H_hill\` | `1_-_BP_wStraps_Hill_MEDIUMVEST.data`: the Hill single-edit test, built from the **vanilla** rig (see below) |
| `reference\` | the vanilla donors, the bones-only and physics-only intermediates, `rig.json` |

The game data in those files stays on the maintainer's disk. Only the spec and scripts are in this
repo.

## The in-game tests

The order, the forge, the backup and what to look for are in
[`meta/next-session.md`](../../meta/next-session.md), lane 2B step 2: **Hill first, then R1 (rig
only), then R2 (rig + placeholder)**. None of them has been run.

**Prefetch (2026-12-03).** Every file here goes into `DataPC_Resources_patch_01` as a new entry, and
ATK repacks that forge's prefetch table (145) unchanged, so none of them gets a record.
- The two skeletons need none: Ubisoft's record for every skeleton is empty.
- The R2 mesh's base record lists 11 textures, and Ubisoft gives every mesh override in that patch a
  record. A step that copies it in with [`prefetch_write.py`](../../tools/prefetch_write.py) is
  proposed and not yet staged.

The [research-log entry](../../meta/research-log.md#lane2b-preflight-2026-12-03) has the reads.
