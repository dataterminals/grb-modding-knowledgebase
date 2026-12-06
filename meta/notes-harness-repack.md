# Notes — Headless unpack and repack through ATK 1.3.1's own engine (test harness, layer 4)

Working notes for the GRB test harness, 2026-12-03, SylDesk. The harness has four layers: launch
and watch, input and capture, a memory probe, and this one, which removes the GUI repack step.
Today every in-game test starts with the maintainer repacking in ATK's GUI. The tool here does that
step from a command line, through ATK's own code, and checks the result against an expected forge.
Companion tool: [`tools/atk_repack.py`](../tools/atk_repack.py), built to the harness interface
contract v1 ([`test-harness.md`](test-harness.md) §10). Background:
[`docs/02-forge-file-format.md`](../docs/02-forge-file-format.md),
[`docs/04-anvil-toolkit.md`](../docs/04-anvil-toolkit.md), and
[`toolkit-design.md`](toolkit-design.md) (its notes on ATK's non-reproducible repack).

**No install read or write.** Every forge here is a copy outside the install. ATK's folder was
loaded, never written: a snapshot before and after matches. No ATK GUI ran and the game didn't
launch.

## Summary

- **Headless unpack works.** `atk_repack.py unpack` calls ATK's own `ForgeFile.Deserialize`. On
  copies of the two vanilla patch forges, `forge_inspect --folder` reports **IN SYNC: 2,409 and 115
  entries**. Both PrefetchInfo files hash to the README's `A3CCBF46…20B3` and `EC888557…1A14`.
- **Headless repack works.** The S1 test went into copies of those folders exactly as the lane 2A
  README puts it in. `atk_repack.py repack` then called ATK's own `ForgeFile.Serialize`. Results:
  - **IN SYNC: 2,411 and 117.**
  - `prefetch_inspect` shows both kilt records in both forges, `[040000]`.
  - The output sizes equal the GUI's to the byte: 831,913,984 and 44,105,728.
- **Every differing byte is explained.** Against the two forges the maintainer repacked in the GUI
  (`S1_repacked\`), three things differ:
  - each index record's **`TimeStamp`**: the repack time;
  - each record's **`UMACHash`**: ATK's CRC64 of the file's absolute path;
  - in `Bootstrap_Split` only, the **order of the three files that share the number `1_-_`**.
    ATK sorts by that number, and files with the same number come out in whatever order its
    parallel directory listing produced.

  Nothing else differs.
- **Fed all three, ATK's engine gives the GUI's forges byte for byte.** Inputs: the GUI's timestamp,
  the GUI's path, and the GUI's tie order. Outputs: `69B41D46…5BA5` and `EBAFF45E…7AB4`, the
  `S1_repacked` hashes.
- **`compare` checks a staging forge by structure.** It matches entries by ID and ignores what ATK
  varies per run. Against `S1_repacked\`:
  - our default-engine forges are **equivalent**;
  - `DataPC_patch_01`'s differs only inside `TimeStamp` and `UMACHash` bytes;
  - `Bootstrap_Split`'s has its three tied entries in another order, which only
    `--strict-order` counts;
  - the pinned forges are **byte-identical**.

  The vanilla forges are **not equivalent**: the two kilt records are missing and the PrefetchInfo
  differs.
- **Nothing is written into `E:\Anvil Toolkit\`.** ATK's backup is an **unpack** step, and it
  writes beside the forge, not in ATK's folder. The tool switches it off in memory and checks
  afterwards that no `Backups\` appeared.
- **Found on the way:**
  - ATK's Oodle loader isn't thread-safe. A cold headless repack of a big folder failed once, so
    the tool now loads Oodle first, as the GUI does when a game is opened.
  - Headless, ATK runs on its compiled-in setting defaults, not the GUI's `Settings.xml`.
  - The maintainer's `Settings.xml` had `EnableCompression = False` and `CompressionRatio = 0`
    when the S1 GUI repack ran. The maintainer has since turned compression back on (decision
    point 4, resolved 2026-12-03).
  - ATK writes `SCCStatusData = 2`, `SCCStatusAttributes = 2` and `IsHidden = 1` into every index
    record. Ubisoft's forges carry `4`, `4` and `0`.

## Using it

```powershell
python tools\atk_repack.py unpack <forge> [--out <new folder>] [--run-dir <run>]
python tools\atk_repack.py repack <folder> [--out <forge>] [--run-dir <run>] [--force]
python tools\atk_repack.py repack <folder> ... --pin [--timestamp N] [--umac-root PATH] [--ties-like FORGE]
python tools\atk_repack.py compare <forge> --expected <forge> [--strict-order]
python tools\atk_repack.py unpack-data <container.data> [--out <new folder>] [--run-dir <run>]
python tools\atk_repack.py repack-data <records folder> [--out <.data>] [--original <.data>] [--force]
python tools\atk_repack.py --selftest [--run-dir <run>]
```

`unpack-data` and `repack-data` work on a container `.data` (a DB container, a mesh's `.data`)
the way ATK's GUI unpacks and repacks one, through ATK's own `DataFile`. See
[Containers](#containers-unpack-data-and-repack-data). Their defaults under `--run-dir` are
`<run>\unpacked\<container name>` and `<run>\staging\<folder name>.data`.

Options shared by every command:

- `--run-dir <dir>`: every file the tool writes goes under it, and the tool creates it.
  - A relative `--out` resolves there.
  - The default `--out` is `<run>\unpacked\<forge name>` for an unpack and
    `<run>\staging\<folder name>.forge` for a repack.
  - An `--out` outside it is a usage error.
  - The selftest works in `<run>\selftest` and keeps it.

  Without `--run-dir`, `--out` is required.
- `--max-seconds N`: the bound on the whole command, 1,800 by default. When it runs out, the
  tool prints its JSON with exit 1, `timed_out` and `left_behind` (a `.partial` forge or an
  unpack's stage folder), and stops.
- `--granted <text>`: echoed in the JSON. Nothing here needs it, because nothing here writes the
  install.
- `--atk <dir>`: the ATK folder. The default is `atk_bridge`'s search.
- `--oodle <dll or dir>`: the default is `$GRB_OODLE`, then a walk up from the input, then a GRB
  install.
- `--mem-mb N`: a Job Object cap, 1,536 by default (the contract's 1.5 GB).
- `--no-verify` (unpack, repack): skips the byte check.

**Output: harness contract v1.** stdout carries exactly one JSON object, printed last, also on
failure. Progress goes to stderr, and on exit 4 so does the traceback. Every object has the
contract's common keys:

| key | value here |
| --- | --- |
| `tool`, `cmd`, `contract` | `atk_repack`; `unpack`, `repack`, `compare` or `selftest`; `1` |
| `ok`, `error` | true exactly when the exit code is 0; one line when it isn't |
| `pid` | always `null`: no game process is involved |
| `run_dir`, `granted` | as given, absolute |

Each command adds its own fields, and every object also has `exit` and `peak_mb`.

| command | main fields |
| --- | --- |
| `repack` | `forge_out`, `sha256`, `size`, `entries`, `in_sync`, `folder_sync`, `engine`, `packed_files`, `skipped_files`, `subfolders_ignored`, `dropped`, `ties`, `tie_order_in_forge`, `timestamp`, `umac_root`, `atk`, `atk_log`, `seconds` |
| `unpack` | `folder_out`, `forge_sha256`, `files`, `entries`, `in_sync`, `folder_sync`, `backups_beside_forge`, `atk`, `atk_log`, `seconds` |
| `compare` | `equivalent`, `byte_identical`, `identical_except_run_fields`, `entries`, `differences`, `difference_counts`, `order`, `run_fields`, `ignored`, `seconds` |
| `--selftest` | `checks` (name, ok, details), `failed` (the names of the checks that failed), `work`, `kept`, `atk` |

**Exit codes:**

| code | meaning |
| --- | --- |
| `0` | done, and the result is positive: IN SYNC; `compare` found the forges equivalent; every selftest check passed |
| `1` | ran, and the result is negative: NOT IN SYNC; a dropped duplicate ID, with or without `--no-verify`; `compare` found differences or can't read the forge it checks; a selftest check failed; or `--max-seconds` ran out (`left_behind` names what's on disk). A repack's forge is deleted; an unpack's folder is kept for inspection |
| `2` | usage error, nothing done: bad arguments (including `--max-seconds` outside 0 to `threading.TIMEOUT_MAX`), a missing input, not a forge, an `--expected` or `--ties-like` that can't be read as one, an `--oodle` that isn't there, an `--out` outside `--run-dir` |
| `4` | internal error: ATK failed or wrote where it shouldn't, no ATK, no pythonnet or .NET 9 |
| `5` | refused by a guard, nothing done: an output inside a GRB install or an ATK folder; an output spelled as a UNC, device or stream path; a folder the tool may delete that holds a protected root; or an existing output (repack without `--force`, which also covers a stale `<out>.partial`; an existing unpack folder; an existing selftest `--work` folder) |

Code 3 belongs to the tools that look at a GRB process; this one never does.

**What `compare` checks.** It splits each forge into its entries and its **skeleton**. The
skeleton is every byte that no entry's data, offset row or info row covers: the header, the
FileSet records, the folder table, reserved space and padding. The forges are **equivalent**
when all of these hold:

- the same IDs are there. Duplicate IDs pair up in index order, and a different number of them is
  a difference;
- each entry has the same name, type (`Extension`), length and data bytes (SHA-256 per entry);
- each info record has the same bytes, apart from:
  - `TimeStamp` and `UMACHash`;
  - the two position fields at `+28` and `+32`, the next and previous entry's position;
- the skeleton sits in the same places (otherwise `layout`) and matches byte for byte:
  `header_bytes` below offset 1,094, `other_bytes` after it;
- the file sizes are the same.

Two ATK runs give the same skeleton byte for byte. Checked with the skeleton check on both S1
forges:
- our default-engine `DataPC_patch_01` and `Bootstrap_Split` are still equivalent to
  `S1_repacked`;
- `DataPC_patch_01` is still identical except for the run fields;
- the pinned forges are still byte-identical.

Re-run on 2026-12-03, after the review.

Entry order is reported (`order.moved`) but ignored unless `--strict-order`, because ATK's tie
order varies by run. On top of the verdict, the JSON reports two things:

- `byte_identical`;
- `identical_except_run_fields`: the files differ only inside `TimeStamp` and `UMACHash` bytes,
  with the same order.

`differences` lists up to 50 items per kind, and `difference_counts` has the totals.

> **Comparing against a Ubisoft-built forge** flags every record under `index_fields`, at info
> bytes `+172`, `+184` and `+188`. Those are `SCCStatusData`, `SCCStatusAttributes` and
> `IsHidden`, and ATK writes its own constants there (below). It also reports `layout`: ATK
> reserves 880,000 bytes after its index, and Ubisoft's forges lay that space out differently.
> The harness's expected forges are ATK repacks, so this doesn't touch it.

**Run times and memory (SylDesk, check included):**

| step | forge | seconds |
| --- | --- | ---: |
| unpack | `DataPC_patch_01` (832 MB) | 43 |
| unpack | `Bootstrap_Split` | 2 |
| repack | `DataPC_patch_01` | 20 |
| repack | `Bootstrap_Split` | 1.5 |
| compare | `DataPC_patch_01` | 5–13, or 96 with a cold file cache |
| compare | `Bootstrap_Split` | under 1 |

Measured peaks:

| step | commit (MB) | working set (MB) |
| --- | ---: | ---: |
| unpack or repack, `DataPC_patch_01` | 182–243 | 234–287 |
| compare, `DataPC_patch_01` | 37–54 | 47–64 |
| selftest | 79 | 120 |

ATK streams the forge one entry at a time in both directions. Run one heavy job at a time anyway,
as the contract asks.

**Unpack layout.** `--out` is the folder to create, and it must not exist. ATK itself always
unpacks into `<parent>\<forge file name>\`. So the tool unpacks into `<out>.atk-unpack\` and renames
the result onto `<out>`.

## Method

The tool loads `AnvilToolkit.dll` through [`tools/atk_bridge.py`](../tools/atk_bridge.py): `start()`
and `arm()`, which handle the `Libs\` probing, the class reader and `ActiveGame`. `atk_bridge`
itself stays read-only; nothing was added to it. What the GUI would otherwise supply, the tool
sets up:

1. **Settings, in memory.** Headless, `Settings.Default` reads its compiled-in defaults (checked
   with a probe). It doesn't read the GUI's `Settings.xml`: only GUI code calls
   `DataStorage.ReadSettingsFile`, namely `MainWindow`'s constructor and the Settings window's close
   handler. That function opens `Settings.xml` by a **relative** path, so the GUI reads and writes
   the copy in its working directory: ATK's folder when it is started from there. Nor does it read
   ATK's own `user.config`; that comes from the probe, since .NET's settings provider decides it,
   not ATK's code. The tool sets the following and never calls `Settings.Save()`:

   | setting | value | why |
   | --- | --- | --- |
   | `CreateBackups` | `False` | stops the unpack backup (next section) |
   | `CreateDataBackups`, `CreateFileBackups` | `False` | belt and braces |
   | `DisableAsyncDataFileWriting` | `True` | the default; unpack writes each entry before it returns |
   | `EnableCompression` | `True` | as GRB needs |
   | `ForceConvert32BitIDsTo64Bit` | `False` | when on, ATK's `ReadClassID` reads 4 bytes for every game. That would misread GRB's 8-byte class IDs, among them `MetaFileKey` in each index record, and shift the fields after it |
   | `VerboseLogging`, `ForceBigEndianReader` | `False` | the defaults |

   **A forge repack never compresses anything.** Each file's bytes are copied verbatim
   (`File.ReadAllBytes`, in `FileSet.WriteToFile27`), so `EnableCompression` only matters to
   `DataFile` and `DataBlock` writes.
2. **Oodle.** ATK reads each `.data` entry's ID by decompressing the first block of its files
   region (`DataFile.CreateForgeEntry`). So the tool points `DataStorage.OodleLocation` at the
   **folder** holding `oo2core_7_win64.dll`; ATK appends the file name, with version 7 for GRB from
   `DataStorage.OodleVersions`. The GUI sets the same field to the game exe's folder when a game is
   opened. Then the tool touches `Manager.Oodle` once, on its own thread, before ATK runs; the
   next section explains why.
3. **ATK's console** is captured: ATK prints progress and swallowed errors with `Console.WriteLine`.
   Both methods catch their own exceptions, so success is ATK's "Finished" line, plus the output on
   disk, plus `forge_inspect`'s byte check. An absent exception proves nothing.
4. **Atomic output.** `Serialize` opens its target with `FileMode.Create`. The tool hands it
   `<out>.partial`, checks the result, and only then renames it onto `<out>`.
5. **The check** is [`forge_inspect.folder_sync`](../tools/forge_inspect.py), the same function as
   `forge_inspect --folder`, so "IN SYNC" means the same in the tool as in every README. It's
   stricter than ATK: a stray `.txt` in the folder fails it, though ATK would skip the file. The
   JSON lists `skipped_files`, so the reason shows.
6. **Mapping records back to files.** Every record's `UMACHash` is the CRC64 of
   `<folder>\<file name>`. Hashing each file's path with ATK's own `CRC64` therefore says which file
   each record came from, with no guessing by name. That's how `dropped` and `tie_order_in_forge`
   are reported.

### Two engines

- **`atk-serialize`, the default.** ATK's public `ForgeFile.Serialize`, exactly as the GUI's
  Repack calls it. Its output is ATK's, run-dependent fields included.
- **`pinned`** (`--pin`, or implied by `--timestamp`, `--umac-root` or `--ties-like`). ATK's own
  code still does the format work:
  - `DataFile.CreateForgeEntry` reads each file's headers and first block, for its ID, type and
    length;
  - ATK's private `ForgeFile.Serialize27`, invoked by reflection, writes the forge through the
    public `FileSet.WriteToFile27`, which reads each file's full bytes.

  Only the glue `Serialize` puts between them is replayed in Python, about fifteen lines of logic:

  - sort by the number before `_-_`;
  - keep the first file per ID;
  - chain each entry's offset onto the previous one;
  - one FileSet;
  - `EntriesCount` = the number of files listed.

  The three run-dependent inputs are fed in instead of taken from the run. The tie default is file
  name order.

  The selftest proves the replay is faithful. Given ATK's own run's timestamp and the real folder,
  `pinned` reproduces `atk-serialize`'s output byte for byte.

## The byte diff, explained

Our default-engine repacks against the maintainer's GUI repacks in `S1_repacked\`. Each differing
byte is classified by where it sits in the oracle's layout (a scratch differ, numpy, 8 MB chunks).

**`DataPC_patch_01.forge`: 23,975 differing bytes. Entry order is the same.**

| where | bytes | why |
| --- | ---: | --- |
| info record `UMACHash` | 19,153 | all 2,411 records. The GUI hashed `H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint\Extracted\DataPC_patch_01.forge\<file>`, and we hashed a scratch path. The other 135 of the 19,288 bytes agree by chance (below). |
| info record `TimeStamp` | 4,822 | 2,411 × the two low bytes: GUI `1796315183` (16:26:23 UTC), ours `1796316953`, 1,770 s later, so the high bytes agree |

**`DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge`: 302,019 differing bytes.**

| where | bytes | why |
| --- | ---: | --- |
| info record `UMACHash` | 936 | all 117 records × 8 |
| info record `TimeStamp` | 234 | 117 × 2. GUI `1796315188`: it repacked this forge 5 s after `DataPC_patch_01` |
| entry data in positions 1 and 2 | 300,762 | **tie order.** The GUI wrote `1_-_TP_Hair_PunkForHelmetGoggles` (vanilla's own entry 1) first, then `1_-_Cloth_FTP_Kilt`. Our run wrote them the other way round. The kilt's bytes (300,353 differ) and the hair's (409) sit at each other's offsets |
| offset table, those two rows | 19 | ID 10, Length 6, Offset 3. Position 3 (`1_-_Cloth_0X193A6210EB9`) starts at the same offset either way |
| info records, those two rows | 68 | Name 54, Extension 8, LengthOnDisk 6 |

**With all three fed in, nothing differs.** The pinned engine was run with the GUI's timestamp,
`--umac-root H:\SteamLibrary\steamapps\common\Ghost Recon Breakpoint\Extracted\<forge>`, and
`--ties-like` the GUI's forge. Both outputs are **byte-identical** to `S1_repacked`: SHA-256
`69B41D460EA3F79F0957BD3C74F4B7ACA2FC74AEAE4FFA580D51737765565BA5` and
`EBAFF45EA4337259089FD14AD0D5B59BE8B3546C6982851281C2082AB2F47AB4`.

**The path is exact, case and all.** Every one of the GUI's records maps to a file under that
folder string (2,411 of 2,411, and 117 of 117). Lower-casing the path, or adding a trailing
backslash, maps none. ATK hashes the folder string it is handed, `+ "\" +` the file name, in
ASCII. It doesn't normalise that string, so a caller's relative path or trailing backslash ends up
in the hash. The GUI's forge action hands it `DirectoryInfo.FullName`, and so does this tool.

**Why 135 `UMACHash` bytes agree.** This CRC64 is affine. For two paths that share a tail (the file
name), the XOR of their CRCs depends only on the tail's length. Checked: the 2,411 files have 81
name lengths, and each length gives a single XOR value. The zero bytes in those XORs add up to
exactly 135.

**ATK's tie order is usually stable, not guaranteed.** `Serialize` gathers the file list with
`Parallel.ForEach` into a `ConcurrentBag`, then does a stable sort on the leading number, so files
that share a number keep whatever order the bag gave. Observed:

- 7 default runs on the S1 `Bootstrap_Split` folder: the first gave Kilt, Hair, 0X193A; the next
  six gave the GUI's Hair, Kilt, 0X193A.
- The selftest's two tied duplicates kept the copy in one run and the original in the next.
- `DataPC_patch_01`'s tie (`DBContainerEntry`, Kilt, 0X193A) came out in the GUI's order on our
  one default run.

## ATK's backup, and how it's kept from firing

- **Where it is.** In ATK 1.3.1, `ForgeFile.Serialize` (repack) makes **no** backup.
  `ForgeFile.Deserialize` (unpack) does:
  - When `CreateBackups` is on (the default), it copies the forge being unpacked into
    `<that forge's folder>\Backups\<name>.forge`.
  - With `AddDateToBackups` off (the default), it copies only when no backup exists yet: copy-once.
  - It's the forge's folder, not ATK's. On the maintainer's GUI flow that is the install's
    `Backups\`.
  - `DataFile.CreateBackup` does the same for a `.data`, under `CreateDataBackups`. It isn't on
    either path here.
- **Control (verified).** A scratch copy of the selftest forge was unpacked through the same call
  with `CreateBackups` left on. ATK printed "Creating backup of control.forge…" and wrote
  `Backups\control.forge` beside it, byte-identical to the forge. ATK's folder was unchanged.
- **What the tool does.**
  - It sets `CreateBackups` (and both data-backup switches) to `False` in memory before any call.
  - It never saves the settings.
  - It refuses to run if the switch didn't take.
  - After an unpack, it compares the `Backups\` beside the input forge with its state before the
    run. A new or grown backup is exit code 4.
- **Checked after all runs:**
  - `E:\Anvil Toolkit\` matches its pre-run snapshot: 138 entries, names, sizes and write times.
    It has no `Backups\`.
  - ATK's own `user.config` (`%LOCALAPPDATA%\AnvilToolkit\…\1.3.1.0\user.config`) is unchanged.
  - No new folder appeared under `%LOCALAPPDATA%`. The settings provider would place a headless
    `Save()` under a `DefaultDomain_Path_…` folder there, and none exists.
  - No `Backups\` exists anywhere in the scratch work tree.

## ATK quirks this surfaced

- **The Oodle loader race.** `ForgeFile.Serialize` reads its files in parallel chunks of 500 to
  5,000 (a tenth of the count, clamped): 5 chunks for 2,411 files, 1 for 117. Every Oodle use
  goes through `Manager.Oodle`, which calls `OodleDllResolver.TryResolveFrom`. Until a version is
  initialised, that checks a "resolver set" flag, then sets the resolver, with no lock. Two chunks'
  first decompresses can both pass the check, and the second
  `NativeLibrary.SetDllImportResolver` throws "A resolver is already set for the assembly". ATK
  prints "Failed to read 0_-_Game Bootstrap Settings.data." and abandons the repack.
  - *Verified:* it happened on the first headless repack of `DataPC_patch_01` in a fresh process,
    while the 117-entry forge (one chunk) went through. Loading Oodle once up front fixed it.
  - *Verified from the decompile, a second-reader review on 2026-12-03:* **the GUI doesn't hit
    it.** Opening a game in `MainWindow` sets `ActiveGame` and `OodleLocation` first. Then
    `GameExplorer`'s constructor runs `new Manager(initialize: true)`, which resolves Oodle on the
    UI thread before any forge action can run. The race is headless-only, and the tool's warm-up
    does what the GUI already does. One exception: if that warm-up fails, because the DLL is not
    found and `InitializeAll` swallows the error, the flag stays unset.
- **The GUI's own settings.** `E:\Anvil Toolkit\Settings.xml` was dated 2026-12-03 11:01 local
  time, 25 minutes before the S1 GUI repack: that ran at 11:26 local, and the forges' `TimeStamp`
  is 16:26:23 UTC. ATK rewrites `Settings.xml` from its in-memory settings at launch (`MainWindow`)
  and on some `GameExplorer` and `FileHandler` events. So 11:01 is the last time ATK wrote its
  settings before the repack, most likely when it started. That makes it all but certain that
  **the S1 GUI repack ran under the old settings**, `EnableCompression = False` and
  `CompressionRatio = 0`. Either one alone
  makes ATK write uncompressed blocks: `Oodle.Compress` keeps its output only when it is smaller
  than `ratio × input`. This doesn't touch a forge repack, so the S1 forges are unaffected. It does
  touch any GUI `.data` write: a mesh or texture import, a `.data` repack. The KB's advice is
  compression on (docs/02, "Compression"). **Since changed:** the maintainer turned compression
  back on later on 2026-12-03 (decision point 4, resolved).
- **ATK's own index constants.** ATK's `ForgeEntry` reads four fields after `Name`:
  `SCCStatusData` (`+172`), `MetaFileKey` (`+176`), `SCCStatusAttributes` (`+184`) and `IsHidden`
  (`+188`). It also reads two int32s at `+28` and `+32` and discards them.
  - The two int32s are the next and previous entry's position. Ubisoft ends that chain with `-1`
    at both ends. ATK writes the entry count as the last entry's "next": 117 in a 117-entry forge.
  - In every record of the GUI's `S1_repacked` forges and of ours, the three status fields are
    `2`, `2` and `1`. In every record of the two vanilla patch forges, they are `4`, `4` and `0`.
  - So an ATK repack marks every entry `IsHidden = 1`. Mods are ATK repacks and they load, so the
    game evidently doesn't act on that field.

## Containers: unpack-data and repack-data

Added 2026-12-04, for lane 4. Its test edits one record inside the DB container
`1_-_DBContainerEntry_0X104634F921.data`. In ATK's GUI that means four steps: unpack the
container, drop the edit in, repack the container, then repack the forge. The two new commands
do the container half through ATK's own `DataFile`, the class behind the GUI's "unpack/repack
data file".

**How they call ATK** (1.3.1, decompiled; described, not copied):
- **`unpack-data`** makes a bare `DataFile(Game)`, the constructor that starts no `Task` and
  touches no window. By reflection it sets the private `ExtractFolder` to the GUI's layout,
  `<stage>\Extracted\<container name>`, so side files such as `.PrefetchData` and `.FilterTable`
  get the GUI's names. Then it calls `Deserialize(path)`, which runs synchronously and returns
  `(HasFailed, Message)`. It moves the folder to `--out`, and checks that no `Backups\` appeared
  beside the container.
- **`repack-data`** calls `Serialize(stream, folder, oldMetaData)` into `<out>.partial`.
  `oldMetaData` is `GetMetaData` of `--original`, read the way the GUI reads the container it
  is about to overwrite. It checks the result, then renames it onto `<out>`.

**What the GUI supplies that headless doesn't, all filled in by the tool:**
- **The ignored extensions.** `MainWindow` replaces `DataStorage.IgnoredExtensions` at startup
  with `CheckIgnoredExtensions(Settings.IgnoredExtensions)`. Headless, ATK keeps a different
  hard-coded list, so a container repack would **pack `.dds`, `.obj`, `.glb` and `.xml` files**
  the GUI skips. The tool calls `CheckIgnoredExtensions` with the shipped default,
  `dependency;bak;dds;obj;glb;xml;ignored`. That is also the GUI's `Settings.xml` value on SylDesk
  and `db_patch.py`'s list.
- **The name lists.** A record's file extension is its type name, from
  `HashedData.GetHashedString`. `HashedData.CheckStrings()` loads that dictionary on a
  `Task.Run` and returns at once, so the first headless unpack failed with "Object reference not
  set to an instance of an object". The tool loads it, and the game file list (for records with
  no name), through `atk_bridge.prime_hashes` and `prime_filelist`. It fails if either count
  comes up short, because a half-loaded dictionary would quietly give a record a number for an
  extension instead of a name. Together they cost about 450 MB.
- **`CreateDataBackups`** is off in memory, as `CreateBackups` already was. The GUI's
  `Settings.xml` has it on, so a GUI container unpack copies the container into a `Backups\`
  beside it, once.

**Why a container repack is never byte-identical to another, the GUI's included** (verified
from the decompile, 2026-12-04):
- `DataFile.Serialize` always adds a `SignatureBlock` to the container's metadata, the first of
  its two compressed blocks. The block holds ATK's name and version, `Date` (`DateTime.Now.Ticks`
  at write time, since nothing sets it) and `Settings.UserName` with its CRC64.
- It keeps earlier signatures only from other named users. With `UserName` empty, as on SylDesk,
  a container carries just the latest signature.
- *Correction:* the 2026-12-04 feasibility note quoted a "Repacked using AnvilToolkit … on
  <date>" text. That is `DataFile.GetFileSignature`, which an IL scan shows has **no caller**. The
  live stamp is the `SignatureBlock` above.
- So the check is **by record**:
  - `db_patch.py --sync` after both commands: the records the folder would pack are exactly the
    container's;
  - `repack-data` also reports `db_compare(--original, out)`: added, removed and changed records,
    with the changed byte range.
- The selftest checks that two repacks of one folder differ **only inside the metadata block**:
  the files block, which holds every record, is byte-identical. On lane 4's real container, two
  untouched repacks differ in 17 bytes, all inside the metadata block; the 13.6 MB files block
  is identical.

**ATK's unpack loses 317 record names, so a repack renames them** (found 2026-12-04, on a scratch
copy of the vanilla DB container `D0C9A3A7…`). ATK's `Deserialize` names each file
`<k>_-_<name>.<type>` through `Path.GetFileNameWithoutExtension(name)`, and `Serialize` takes the
name back from the file name. Two kinds of record lose their name on that trip:
- **308 records have an empty name** in Ubisoft's container. The unpack gives each one a made-up
  name from ATK's game file list, such as `98C814C505D00000`, and the repack writes it in.
- **9 names contain a dot,** and lose everything after their last dot:
  `DBSensorShapeCylinder_1.5_10` becomes `DBSensorShapeCylinder_1`, `DBAmmoTypeUIConfig_.45`
  becomes `DBAmmoTypeUIConfig_`, and `5.11_ Flag Bearer Cap` becomes `5`. Four of the cut names
  are now shared by two records.

Measured: an untouched ATK unpack and repack, which is the GUI's route, gives `changed 317`,
every one in the name and none in the payload. *Verified from the code:* the GUI calls the same
`Deserialize`, so it renames the same 317 records. *Inferred:* the game doesn't read DB record
names. Every ATK-repacked DB mod carries these renames, SylG5's modded container among them, and
they load. That is also why `db_patch --sync` was IN SYNC on SylG5 (2026-09-23): its container
had already been through ATK. The 2026-11-30 "ATK-style unpack" behind lane 4's proof was a
Python imitation that kept the full names, so it didn't show this.

**What it means for lane 4.** Its runbook's GUI route would stop at step 3: `--sync` gives
`differ 317`, not IN SYNC. And step 5's container would carry the edit plus 317 renames, not one
change. `unpack-data --keep-names` gives the names back: each lossy file is renamed to
`<k>_-_<full name>.<type>`, or `<k>_-_unnamed.<type>` for an empty name, which `Serialize` reads
back as empty. The check runs in the same pass. Verified on the real container in lane 4's build: 317 of 317
restored, IN SYNC with the vanilla container. The GUI has no such option. `lane4.stage.json` uses `keep_names: true`, so its container
changes only the edit.

**Each pass over a fresh folder of 61,462 files is slow on SylDesk.** The first read of a newly
written file costs about 30 ms (2,000-file samples; a second read in the same process costs
1 ms), and it isn't cached across processes for this many files. That's 10 to 30 minutes for
every pass that opens all the records. The commands keep those passes to a minimum:
- `unpack-data --keep-names` restores the names and checks the records in one pass;
- `repack-data --original` checks by comparing the two containers instead of re-reading the
  folder.

## Pre-repacked steps: stage_repack.py

[`tools/stage_repack.py`](../tools/stage_repack.py) (2026-12-04) builds the forges a harness
put-in copies in, from a vanilla forge copy plus a step's staged files. Each step leaves
`<lane>\<step>_repacked\` holding:
- the forge;
- the repacked container, for container steps;
- `stage.json`, the step's full report;
- `SHA256SUMS.txt`.

Nothing is written anywhere else in the lane, or anywhere in an install or an ATK folder. A spec
per lane lives in `tools/harness/<lane>.stage.json`: `lane4.stage.json`, `lane2b.stage.json`.

- **`plan SPEC`** is the pre-flight: hashes, drop-ins, refusals. It loads no ATK and writes
  nothing.
- **`run SPEC [--step …]`**, in order:
  1. unpack the vanilla copy once, and the container once if a step edits it;
  2. make one pinned **baseline** repack of the untouched folder;
  3. for each step, hard-link a copy of the folder, drop the files in (each hash-checked), and
     repack the container, then the forge, pinned with the spec's timestamp and the GUI's unpack
     path.
- **The checks per step:**
  - the forge is IN SYNC with its folder;
  - against the baseline, the entry-level differences are **exactly** the IDs the drop-ins
    account for. Skeleton differences (size, layout, header, order) are expected when entries
    change, and are reported only;
  - container steps: the record change equals the spec's (for lane 4, changed 1,
    `SC_TGT_Rifleman_Marks1`), and `db_compare(new container, step forge)` gives 0 changes,
    which shows the edit is in the forge.
- **Refusals:**
  - for one step only: a drop-in that doesn't exist yet or has no `sha256`;
  - for the whole run: a wrong hash, an existing output without `--force`, a protected path.
- **Reproducibility.** Forge-only steps rebuild to the same bytes, which the selftest's `--force`
  rebuild checks. Container steps can't, because of the `SignatureBlock`.
- **The selftest** passes 32 checks on synthetic data. It was written by a subagent and reviewed
  here.

**Several forges per step (`stage_repack/2`, for lane 2A).** A `/2` spec lists `forges`, each
with its own vanilla copy, `umac_root`, `timestamp` and optional `ties_like`. Each drop-in names
its forge, and a step may set its own timestamps. The step folder holds every forge it touches at
the top. It also holds a `<label>\` folder per forge with the files a put-in copies into that
forge's unpack folder, mirroring S1's staging layout. `--lane DIR` sends a run's outputs to a
scratch folder while it still reads the spec's staged inputs.

**The S1 proof, then T1 (2026-12-04, lane 2A, `lane2a.stage.json`):**
- **S1 through the wrapper, into scratch** with the GUI's timestamps (1796315183, 1796315188), its
  unpack path and `S1_repacked`'s tie order: **byte-identical to `S1_repacked`**, `69B41D46…5BA5`
  and `EBAFF45E…7AB4`. A headless build is the GUI's, given those three inputs.
- **T1, built into `D:\GRB_Backups\2026-11-30_lane2a\T1_repacked\`** after its four inputs matched
  `T1_maxdist\SHA256SUMS.txt`. Pinned at 1796342400 (2026-12-04T00:00:00Z), with the same path
  and tie order. The checks:
  - IN SYNC, 2,411 and 117 entries;
  - against the baseline, exactly the two cloth IDs and 145 differ;
  - both kilt records `[040000]` in both forges;
  - against `S1_repacked`, only `Cloth_FTP_Kilt`'s content differs, with the same order and the
    same UMACHash.

  `DataPC_patch_01.forge` is 831,913,984 B, `BBF604C4…0551`.
  `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge` is 44,105,728 B, `93466483…C877`. The
  full hashes are in the folder's `SHA256SUMS.txt`.

**T1 on the modded baseline, built 2026-12-05** (`lane2a-modded.stage.json`). Since 2026-12-05
SylDesk keeps its modded install. The source is the modded profile's `DataPC_patch_01`
(`D:\GRB_Profiles\modded\`, `D4AB3374…1CB9`, 2,484 entries). Bootstrap is vanilla in both
profiles.
- **Before anything was added:** the modded forge carries neither kilt cloth ID, as an entry or as
  a prefetch record.
- **Its PrefetchingFileInfos table holds no mod records.** It is vanilla's 145 table byte for
  byte, 2,407 records. The mods added 75 entries and no records, because an ATK repack keeps the
  old table. So the PrefetchInfo rebuilt from the modded forge's own table equals S1's
  (`33669BF5…2E9C`): `prefetch_write.py`, modded table plus both kilt records, donor
  `T1_repacked`'s forge, no install read. It is staged at
  `lane2a\prefetch_modded\DataPC_patch_01\2408_-_PrefetchingFileInfos.PrefetchInfo`.
- **The modded layout differs.** A fresh ATK unpack puts the PrefetchInfo at `2477_-_`, because
  6 mod entries sit after the sidecars. Entry 1 is a mod's `WI_HDG_Glock19G5_Receiver_LOD0`, which
  T1's `1_-_` cloths tie with (by name, with no `ties_like`). The hub's verified unpack folder,
  `D:\GRB_Profiles\build\patch01\build\`, names its PrefetchInfo `2408_-_`. A drop-in's new
  **`copy_as`** names the step folder's copy for that folder, because a second ID-145 file there
  would make ATK's next repack keep the stale one.
- **The checks:**
  - the modded forge IN SYNC with its fresh unpack, 2,486 entries;
  - against a pinned modded baseline, exactly `0x91` and the two cloth IDs differ;
  - both kilt records `[040000]`;
  - **by ID, the hub's verified folder plus the put-in files equals the forge**: 2,486 IDs, none
    doubled, every entry byte for byte. This is a read-only check, with the overlay in memory;
  - Bootstrap byte-identical to `T1_repacked`'s.

  | file in `T1_modded_repacked\` | size | SHA-256 |
  | --- | ---: | --- |
  | `DataPC_patch_01.forge` | 1,403,060,224 | `7CC7C3BE7F2A04C001857DCA583CB2820A4E808EA4CD3B21DF34F29EC102E23C` |
  | `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge` | 44,105,728 | `93466483C537E9737B13A463E52D79D2404F338257DD1847957F5FF119D2C877` |

**T1′ on the modded baseline, built 2026-12-06** (`lane2a-t1prime-modded.stage.json`). T1′ is
layer 3's discriminating test. Its spec is in `meta/notes-harness-memory.md`, "T1′, the test that
discriminates" (commit `22355ef`, branch `claude/memprobe-atk137-473e1e`, not on main when this
was written). It is S1 plus two changes to the female kilt's LOD0 and LOD1:
- **MaxDistance** (§4365 buffer 4): 0 for the top 20% of rest height, then linear to 0.5 m at
  80% depth;
- **kind 0** (the gravity factor): 1.0 wherever MaxDistance is above 0.

- **The `.data` files** are in `lane2a\T1prime\`, with the builder, its log and a README.
  - `build_t1prime.py` is layer 3's reference implementation (`t1prime-spec-2026-12-06.py`, a dry
    run in memory), applied to both forges' S1 copies. It packs each into its S1 container with
    `clothwrap.py --pack`, T1_maxdist's route.
  - **784 payload bytes differ from S1 in each copy**, all inside the six spec regions. That's
    the same count as layer 3's dry run. The packed payload is the edited one, byte for byte.
  - **Decoded back through motioncloth's section walk** (not the offsets that wrote it), every
    clause holds:
    - MaxDistance: each byte the spec's, monotone from waist to hem, 0.5 m at the hem, and 80
      and 42 particles at 0;
    - kind 0: only 0 or 1.0, and 0 exactly where MaxDistance is 0;
    - kind 2, §4357, §4398, the stretching data and every other section: S1's bytes;
    - gravity sign bytes `41` ×4 per LOD.
- **`DataPC_patch_01`'s base is `T1_modded_repacked`'s forge**, not the modded profile's. The
  hub ruled out reading `D:\GRB_Profiles\modded\` for this build.
  - T1's male cloth and 145 table are already in that forge, byte for byte the files T1′ uses. So
    the step swaps only the female kilt: the wrapper refuses a drop-in that changes nothing.
  - The step folder's `DataPC_patch_01\` copy therefore holds the female kilt only. A GUI put-in
    onto the hub's folder lays `T1_modded_repacked\DataPC_patch_01\` down first, then this one.
  - Bootstrap is built from vanilla with T1's pins.
- **The wrapper's checks** (24 s):
  - both forges IN SYNC, at 2,486 and 117 entries;
  - DataPC against its base: exactly `0x193A621768E` (`Cloth_FTP_Kilt`) differs, in the same
    order and at the same size;
  - Bootstrap against vanilla: exactly `0x91` and the two cloth IDs differ.
- **The read-back** (a separate read-only script, `T1prime\readback_modded.py` and its log):
  - **by ID, the hub's verified modded folder** (`D:\GRB_Profiles\build\patch01\build\`) with
    `T1_modded_repacked\DataPC_patch_01\`, then `T1prime_modded_repacked\DataPC_patch_01\`, laid
    over it in memory **equals the forge**: 2,486 IDs, none doubled, none missing or extra, every
    entry byte for byte;
  - **forge against forge:** DataPC against `T1_modded`'s, and Bootstrap against `T1_repacked`'s.
    Each has the same IDs in the same order with the same names, and only `Cloth_FTP_Kilt`'s
    content differs;
  - in both forges, the kilt entries are `T1prime\`'s files byte for byte. The 145 table equals
    T1's (2,409 and 115 records), both kilt records `[040000]` included.

  | file in `T1prime_modded_repacked\` | size | SHA-256 |
  | --- | ---: | --- |
  | `DataPC_patch_01.forge` | 1,403,060,224 | `8864A18F1F08454AFCE2FEDA8D92A2D9315B57A25B84995DB08B204EC201D59D` |
  | `DataPC_TGT_WorldMap_Bootstrap_Split_patch_01.forge` | 44,105,728 | `B2D140B12CB2DDA5C9E89F94E5796B4C850C5B3704821EE43ACCF064235CEC8E` |

  Both sizes equal T1's. The female file grew by 308 B, and the padding at the forge's end
  absorbed it.

**Lane 2B's H_hill and R1, built 2026-12-04** (`lane2b.stage.json`). The source is the hub's
vanilla backup, `live_backup\DataPC_Resources_patch_01.forge`, `8C295AFD…`. Pinned at 1796342400
with the GUI's unpack path. The forge is small, so the whole run took 55 s.

| step folder | forge (176,455,680 B) | the one new entry |
| --- | --- | --- |
| `H_hill_repacked\` | `2FA5794A53F2BA3B0809075A3CB560E7AA32DF1A9D16D57CE8D552D6A4BA33A0` | `0x1C621E19A48` `BP_wStraps_Hill_MEDIUMVEST` |
| `R1_rig_repacked\` | `882DBE8498765EEEDC0987B827165E24C814FB028AE86D32E7F4FA03D60D1C30` | `0x1C25626E24C` `Addon_body_samFisher` |

Both are IN SYNC at 1,438 entries (vanilla's 1,437 plus one), and against the baseline exactly that
ID differs. They are `/1` specs, so the step folders hold no unpack-folder copies. A put-in that
keeps `Extracted\DataPC_Resources_patch_01.forge\` in step copies the staged file from `H_hill\`
or `R1_rig\`, as the runbook does. R2 is refused until its mesh `.data` exists.

**Lane 4's omniscience step, built 2026-12-04** (`lane4.stage.json`, 1,468 s, peak 1,025 MB
commit). The source is lane 2A's vanilla `live_backup\DataPC_patch_01.forge`, `754F960E…`. The
container went through `unpack-data --keep-names`, the edit was dropped in, and the container was
repacked against the vanilla one. Then the forge was pinned at 1796342400 with the GUI's unpack
path.
- **The container:** 61,461 records identical, **changed 1**, `SC_TGT_Rifleman_Marks1`, 5 bytes
  at @75..@79. Added 0, removed 0, no renames. That is the one change the lane was designed
  around, which the GUI route can't give.
- **The forge:** IN SYNC, 2,409 entries. Against the baseline, exactly the container's ID
  `0x104634F921` differs. `db_compare` of the new container against the forge gives changed 0,
  so it is the one inside.
- **In `omniscience_repacked\`:**

  | file | size | SHA-256 |
  | --- | ---: | --- |
  | `DataPC_patch_01.forge` | 831,291,392 | `FB88AABC807F5B5B6A53AE0ABAD7E66587A7E2248DAF602431FF8981178C9658` |
  | `1_-_DBContainerEntry_0X104634F921.data` | 13,908,173 | `07797A2EAA6C33D34B7FE5995D85387C5F2931226A9A1D9B35B2838C0144E8F3` |

  The container, and so the forge, carries this build's `SignatureBlock` date, so a rebuild
  gives other hashes with the same records.

**Staged for lane 2B's R2 (2026-12-04): its prefetch record.** `prefetch_write.py` built it from
two inputs:
- the 145 table of the hub's vanilla backup, `live_backup\DataPC_Resources_patch_01.forge`
  (`8C295AFD…`, 1,435 records);
- `Tpri_Top_SamFisher_LOD0`'s record (`1881031560047`) from the install's `DataPC_Resources.forge`,
  read index-only and read-shared.

The result is `R2_mesh\PrefetchingFileInfos.PrefetchInfo`: 1,436 records, 13,518 B, SHA-256
`E893FBFD…C5E1`. It keeps every vanilla record byte for byte and adds a record equal to the
base's: 125 B, 11 texture items, tails `01 00 00`. R2 still waits on the mesh `.data` from ATK's
GUI import.

## Verified / inferred

> **Verified (tool output, 2026-12-03, SylDesk, copies only):** everything in the Summary, the two
> diff tables, the byte-identical pinned outputs, the backup control, the untouched ATK folder,
> the Oodle race and its fix, and the selftest's 21 checks:
> - the guards;
> - IDs, names and hashes;
> - pinned = Serialize;
> - parity determinism;
> - `compare`: equivalent, `--strict-order`, a changed data byte caught, and a changed byte
>   outside every entry caught;
> - the unpack round trip;
> - the skip;
> - duplicate drops under both engines.
>
> The contract runs, called as the orchestrator would:
> - a repack of the S1 `Bootstrap_Split` folder with `--run-dir`;
> - `compare` of every staging and pinned forge against `S1_repacked\`, and of vanilla against
>   it;
> - the install refusal (exit 5), an `--out` outside `--run-dir` (exit 2), and a `--max-seconds`
>   timeout (exit 1, with the `.partial` it left named).
>
> **Second-reader code review (2026-12-03).** A read-only subagent probed the tool on fake roots
> and synthetic forges. It found two real safety holes, fixed the same day:
> - **`--selftest --work <existing folder>` deleted that folder at the end.** Because the guard
>   only asked whether a path was inside a protected root, `--work H:\SteamLibrary` would have
>   deleted the install. Now an existing `--work` is refused, and a folder the tool may delete is
>   refused whenever a protected root sits inside it.
> - **`\\?\` and `\\localhost\C$` spellings passed the guard.** Now such spellings are refused
>   outright, and "inside" is also tested by volume serial and file ID.
>
> Smaller fixes from the same review:
> - a dropped duplicate under `--no-verify` exited 0;
> - a timeout after the rename named nothing left behind;
> - an `_emit` failure could hang the process;
> - `compare` never read the FileSet records, the reserved space or the padding;
> - `--run-dir` was created before a usage error;
> - `--max-seconds` values above `TIMEOUT_MAX`, or NaN, silently removed the bound;
> - some exit codes, the `header_bytes` count, a duplicate ID failing against itself, and a
>   silent `--oodle` fallback.
>
> A probe re-ran every finding against the fixed tool: 26 of 26 pass, plus `--no-verify` and a
> real timeout. No probe touched an install or ATK.
>
> Also verified: the index constants above. The field names come from the decompile. The values
> were read from every record of seven forges:
> - the two vanilla patch forges, 2,409 + 115 records: `4, 4, 0`;
> - the GUI's two `S1_repacked` forges, 2,411 + 117: `2, 2, 1`;
> - our two default-engine repacks: `2, 2, 1`;
> - the contract run's staging `Bootstrap_Split`: `2, 2, 1`.

> **Verified from ATK 1.3.1's decompiled source** (`ilspycmd`; described, not copied):
> `ForgeFile.Serialize` / `Serialize27` / `Deserialize`, `FileSet.WriteToFile27` and its
> constructor, `DataFile.CreateForgeEntry`, `CRC64`, `OodleDllResolver`, `Manager.Oodle`,
> `DataStorage.ReadSettingsFile`, and `FileHandler`'s forge actions. Those actions are how the GUI
> forms the paths it passes: the unpack folder is `<forge's folder>\Extracted\<forge file name>`.
>
> **Second-reader review (2026-12-03).** A subagent with no stake in these conclusions
> decompiled 20 types and scanned the IL of all 13,950 methods for callers, then checked nine
> claims on this page. Six held, three were partly right, and one inference was contradicted:
> - **Contradicted:** the GUI Oodle race; corrected above, re-checked here.
> - **Partly:** the UMACHash input is the folder string as handed, which the GUI makes
>   `FullName`.
> - **Partly:** `ReadSettingsFile` has two GUI callers.
> - **Partly:** "both methods catch their own exceptions" holds for `Serialize` only.
>   `Deserialize` has three gaps, none of which can fool this tool, which checks the output on
>   disk:
> - its backup step sits outside its own try, so a failed copy throws;
> - an existing unpack folder makes it print "Found unpacked folder, skipping unpacking." and
>   skip both the backup and any Finished line;
> - it prints "Finished unpacking" even for a missing forge.

> **Inferred:**
> - The game doesn't care about entry order inside a forge, so ATK's varying tie order is harmless
>   in game. Identity is the ID, and the GUI's own repacks already vary this way. Not tested in
>   game.
> - The game ignores `UMACHash` and `TimeStamp`. ATK writes path hashes and repack times, and
>   ATK-repacked forges load. Not isolated.
> - The game ignores `IsHidden` and the two SCC status fields, for the same reason: ATK writes `1`,
>   `2`, `2` where Ubisoft writes `0`, `4`, `4`, and modded forges load. Not isolated either.

## Decision points for the maintainer

These are written down, not decided.

1. **May the harness ever write a live forge?** Today the tool refuses every output inside a GRB
   install or an ATK folder. It refuses the SylDesk paths and whatever `atk_bridge`'s search finds.
   "Inside" is tested by spelling, after junctions are resolved, and by volume and file ID. UNC,
   device and stream spellings are refused outright. There is no override. Options:
   - **a. Never.** The harness repacks to staging. The maintainer copies the forge in, with a hash
     check, as the lane 2A README already does for `S1_repacked`. Safest; keeps a human on every
     install write.
   - **b. A separate install step.** A different tool does the swap: verified backup, hash-checked
     apply, and a restore that proves the original hash. That is the `install backup/apply/restore`
     layer sketched in [`toolkit-design.md`](toolkit-design.md) §6 (`tbf_patch apply/revert` is the
     model). `atk_repack.py` would keep refusing.
   - **c. An opt-in in this tool.** An explicit flag or environment variable that allows install
     paths, but only behind a verified backup made by the tool itself. Fastest; it moves the safety
     rails into the same process that writes.
2. **Which engine the harness uses.** `atk-serialize` is the GUI's own call, but each run's bytes
   differ: time, path and tie order. `pinned` is reproducible, so the same inputs give the same
   hash and a test state can be named by it. It replays about fifteen lines of ATK's glue,
   checked equal to `Serialize` on every selftest run. A middle way: the default engine for repacks
   that go in game, pinned for regression checks.
3. **How put-in files are numbered.** The lane 2A put-in names new entries `1_-_…`, which ties them
   with vanilla's own `1_-_` entry. The number never reaches the forge (the index stores only the
   text after `_-_`), so a harness could give new entries numbers of their own and make ATK's
   order fully determined. That changes the path hash, which the game is inferred to ignore. Or
   keep `1_-_` and accept the varying order, or use `pinned`.
4. **The GUI's compression settings. Resolved, the maintainer's choice, 2026-12-03:** "turn
   compression back on in ATK".
   - The hub session edited `E:\Anvil Toolkit\Settings.xml` with ATK closed: `EnableCompression =
     True` and `CompressionRatio = 1`, the `dll.config` defaults.
   - The pre-change copy is `D:\GRB_Backups\atk-settings\Settings.xml.2026-12-03_before-compression-on`,
     SHA-256 `FB0D65A3…5067`.
   - *Verified (read-only, after the change):* the file reads `True` and `1`. Against the backup,
     only those two lines differ. Both copies are UTF-16 LE with a BOM and 55 CRLF line endings.
     The backup's hash matches.
   - The S1 GUI repack ran under the old settings (`False`, `0`). A forge repack copies containers
     verbatim, so that doesn't change the S1 forges. GUI `.data` writes from now on compress.
5. **Where Oodle comes from.** By default the tool finds `oo2core_7_win64.dll` in the GRB install:
   a read of the install, loading a DLL. The GUI does the same: it loads Oodle from the game exe's
   folder. Alternatively, keep a hash-checked copy beside the harness. These runs used a copy, `ABC990AA…BDEF`, identical in three earlier sessions' scratch
   folders.
6. **Where unpack folders live.** The GUI keeps them in the install's `Extracted\`. The harness can
   keep its own in staging (`D:\GRB_Backups\<date>_<label>\` on SylDesk), so the install never
   holds harness files.
7. **How strict the harness's check is.** Three levels, all in one `compare` call's JSON:
   - `equivalent`, the default and the exit code: same entries and bytes, any order;
   - `--strict-order`: also the same order. A default-engine repack fails it whenever the tie
     order flips;
   - `byte_identical`: only reachable with `pinned` and the expected forge's own timestamp, path
     and order.

   The default suits "did the repack produce the intended content". The stricter two suit "is this
   the exact forge the maintainer tested", and those go with decision point 2.

## Not done / open

- Nothing went in game. The S1 forges are still unlaunched.
- `atk_repack.py` repacks forges only. It doesn't repack a `.data` from unpacked resources
  (`DataFile`) and doesn't edit prefetch tables; [`tools/prefetch_write.py`](../tools/prefetch_write.py)
  does that.
- Both inferences above, about entry order and the two index fields, would be settled by one
  in-game launch of a pinned repack whose order differs from the GUI's. That could be a harness
  test of its own.
