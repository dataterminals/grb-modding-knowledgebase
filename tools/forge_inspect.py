#!/usr/bin/env python3
"""
forge_inspect.py - inspect and diff GRB `.forge` archives by their real file IDs.

Reads only a forge's INDEX (no payload decompression, no full unpack), so it's
fast even on the 23 GB resources forge. Two uses:

  * Inspect one forge -> version, entry count, and a resource-type histogram.
        python forge_inspect.py DataPC_patch_01.forge
        python forge_inspect.py DataPC_Resources.forge --csv out.csv   # dump every entry

  * Diff two forges by real file ID -> shared IDs (overrides / mod CONFLICTS),
    and how many are unique to each. This is a mod-conflict / merge checker.
        python forge_inspect.py modA_patch_01.forge modB_patch_01.forge

  * Check ATK's unpack folder against the forge before repacking it: every entry
    must be in the folder byte for byte, with nothing extra. This one reads
    payloads, streamed one entry at a time; exit code 1 when out of sync.
        python forge_inspect.py DataPC_patch_01.forge --folder <install>\\Extracted\\DataPC_patch_01.forge

Why "real file ID": the number in an unpacked filename (`<N>_-_name.data`) is a
positional index, NOT the ID. The true 64-bit ID is `ForgeEntry.ID` in the forge
index (== the resource's embedded ClassID). See reference/resource-type-ids.md
and docs/06-game-load-and-reassembly.md.

Format (verified from ATK v1.3.1 ForgeFile.Deserialize27 / FileSet / ForgeEntry):
header has scimitar magic; at (HeaderSize+32) a uint32 FileSet count and int64
first-FileSet offset; each FileSet: uint32 count, +8 int64 offsetTable, +16 int64
next-FileSet (-1=last), +32 int64 infoTable; offset records are 20 bytes
{i64 Offset, u64 ID, i32 Len}; info records are 192 bytes (Extension @+16, Name @+44).
"""
import sys, struct, zlib

# resource type id = CRC32(typeName); resolve the common GRB ones. Extend freely.
_TYPE_NAMES = [
    "Mesh","HairMesh","CompiledMesh","MeshData","MeshPrimitive","SubMesh","Skeleton",
    "Bone","LODSelector","LODDescriptor","FacialSolverData","TextureMap","CompiledMip",
    "CompiledTextureMap","TextureSet","TextureMapSpec","Material","MaterialTemplate",
    "BuildTable","EntityBuilder","EntityGroupBuilder","Entity","LocalizationPackage",
    "Animation","Event","GlobalMetaFile","PrefetchingFileInfos",
    "Cloth","SoftBody","MotionSoftBody","ClothLOD","MotionClothLOD","SoftBodyLOD",
    "MotionSoftBodyLOD","ClothState","MotionClothState","SoftBodyState","MotionSoftBodyState",
    "ClothSettings","SoftBodySettings","ClothActionSettings","SoftBodyConstraint",
    "SoftBodyVertexMapping","FX","SplashFX","SceneData","TheaterData","DataLayer",
    "GameplayTag","WaveSpawner",
]
TYPE_BY_ID = {zlib.crc32(n.encode("ascii")): n for n in _TYPE_NAMES}
TYPE_BY_ID[0] = "(sidecar)"


def type_name(ext):
    return TYPE_BY_ID.get(ext, f"#{ext}")


def parse_forge_index(path, want_names=True):
    """Return (version, fileset_count, entries) where entries = [(id, ext, name), ...]."""
    with open(path, "rb") as f:
        if f.read(8) != b"scimitar":
            raise ValueError("not a .forge (missing 'scimitar' magic)")
        f.seek(9)
        version = struct.unpack("<I", f.read(4))[0]
        hdrsize = struct.unpack("<Q", f.read(8))[0]
        f.seek(hdrsize + 32)
        fileset_count = struct.unpack("<I", f.read(4))[0]
        pos = struct.unpack("<q", f.read(8))[0]
        entries, seen = [], 0
        while pos != -1 and seen < fileset_count:
            f.seek(pos)
            count = struct.unpack("<I", f.read(4))[0]
            f.read(4)                                    # const 2
            off_tbl = struct.unpack("<q", f.read(8))[0]
            nxt = struct.unpack("<q", f.read(8))[0]      # next fileset (-1 = last)
            f.read(8)                                    # 2x int32 index bookkeeping
            info_tbl = struct.unpack("<q", f.read(8))[0]
            f.seek(off_tbl); ob = f.read(count * 20)
            exts = [0] * count; names = [""] * count
            if want_names:
                f.seek(info_tbl); ib = f.read(count * 192)
                for r in range(count):
                    b = r * 192
                    exts[r] = struct.unpack_from("<I", ib, b + 16)[0]
                    nm = ib[b + 44:b + 44 + 128]
                    z = nm.find(b"\0")
                    names[r] = nm[:z if z >= 0 else 128].decode("latin-1", "replace")
            for r in range(count):
                entries.append((struct.unpack_from("<Q", ob, r * 20 + 8)[0], exts[r], names[r]))
            seen += 1; pos = nxt
    return version, fileset_count, entries


def forge_entries(path):
    """Yield (id, ext, name, offset, length) for EVERY entry in a forge.

    `parse_forge_index` above answers "what is in here" and deliberately drops
    the offset/length, because inspecting and diffing never need to touch a
    payload. This one keeps them, so a caller can read one container's bytes
    straight out of the forge without unpacking it - which is how `rig_census.py`
    reaches a mesh in the 23 GB resources forge. Same walk, same record layout;
    `skeleton_reflex.skeleton_entries` is the Skeleton-only version of it."""
    with open(path, "rb") as f:
        if f.read(8) != b"scimitar":
            raise ValueError("not a .forge (missing 'scimitar' magic)")
        f.seek(9)
        struct.unpack("<I", f.read(4))                   # version
        hdrsize = struct.unpack("<Q", f.read(8))[0]
        f.seek(hdrsize + 32)
        fileset_count = struct.unpack("<I", f.read(4))[0]
        pos, seen = struct.unpack("<q", f.read(8))[0], 0
        while pos != -1 and seen < fileset_count:
            f.seek(pos)
            count = struct.unpack("<I", f.read(4))[0]
            f.read(4)                                    # const 2
            off_tbl = struct.unpack("<q", f.read(8))[0]
            nxt = struct.unpack("<q", f.read(8))[0]
            f.read(8)
            info_tbl = struct.unpack("<q", f.read(8))[0]
            f.seek(off_tbl); ob = f.read(count * 20)
            f.seek(info_tbl); ib = f.read(count * 192)
            for r in range(count):
                offset, fid, ln = struct.unpack_from("<qQi", ob, r * 20)
                b = r * 192
                ext = struct.unpack_from("<I", ib, b + 16)[0]
                nm = ib[b + 44:b + 44 + 128]
                z = nm.find(0)          # bytes.find takes an int; no NUL literal needed
                yield (fid, ext, nm[:z if z >= 0 else 128].decode("latin-1", "replace"),
                       offset, ln)
            seen += 1; pos = nxt


def summary(path):
    v, fc, entries = parse_forge_index(path)
    ids = [e[0] for e in entries]
    dup = len(ids) - len(set(ids))
    hist = {}
    for _, ext, _ in entries:
        t = type_name(ext); hist[t] = hist.get(t, 0) + 1
    L = ["=" * 66, f"FORGE: {path.split(chr(92))[-1].split('/')[-1]}",
         f"  version={v}  filesets={fc}  entries={len(ids)}  duplicate IDs={dup}",
         "  resource types (by count):"]
    for t, c in sorted(hist.items(), key=lambda kv: -kv[1])[:25]:
        L.append(f"    {t:28} {c}")
    if len(hist) > 25:
        L.append(f"    ... and {len(hist)-25} more types")
    return "\n".join(L) + "\n"


def diff(path_a, path_b):
    _, _, ea = parse_forge_index(path_a)
    _, _, eb = parse_forge_index(path_b)
    a = {i: n for i, _, n in ea}
    b = {i: n for i, _, n in eb}
    shared = set(a) & set(b)
    shared_real = {i for i in shared if i not in (16, 145)}  # ignore reserved sidecars
    same = sum(1 for i in shared_real if a[i] == b[i])
    diffn = len(shared_real) - same
    L = ["=" * 66, "FORGE DIFF (by real file ID)",
         f"  A = {path_a.split('/')[-1]}  ({len(a)} entries)",
         f"  B = {path_b.split('/')[-1]}  ({len(b)} entries)",
         "",
         f"  shared IDs (excluding reserved sidecars 16/145): {len(shared_real)}",
         f"    - same name  (A replaces/updates the same resource): {same}",
         f"    - diff name  (same ID reused for different content): {diffn}",
         f"  unique to A: {len(set(a)-set(b))}    unique to B: {len(set(b)-set(a))}",
         ""]
    if shared_real:
        L.append("  >> If A and B are two mods, these shared IDs are CONFLICTS")
        L.append("     (only one can win). If B is a patch of A, they are overrides.")
        L.append("  sample shared IDs:")
        for i in list(shared_real)[:12]:
            tag = "same" if a[i] == b[i] else "DIFF"
            L.append(f"    {tag} id={i}: {a[i][:34]!r} | {b[i][:34]!r}")
    else:
        L.append("  No shared content IDs - these forges don't conflict.")
    return "\n".join(L) + "\n"


# ATK 1.3.1's shipped IgnoredExtensions setting: files a repack skips.
_IGNORED = {".dependency", ".bak", ".dds", ".obj", ".glb", ".xml", ".ignored"}


def folder_sync(path, folder):
    """Is ATK's unpack folder still the forge? Byte check, entry by entry.

    ATK repacks a forge from its unpack folder, so a folder that has fallen
    behind the forge silently reverts whatever it missed. Every entry must have
    a packable file named `<N>_-_<entry name>.data` with the entry's exact bytes,
    and no packable file may be left over. Streams: one entry and one file in
    memory at a time. This is a byte check, not a replay of ATK's
    ForgeFile.Serialize, and it is the stricter of the two. Any top-level file
    outside ATK's IgnoredExtensions counts, while the forge repack packs only a
    whitelist (.data .metafile .prefetchinfo .193 .4090 .4088 .rawmip
    .deletedfilesmanifest .prefetchingmanifest, read from ATK 1.3.1's
    ForgeFile.Serialize, 2026-11-30).
    So a stray .txt makes this say NOT IN SYNC though a repack would skip it.
    Subfolders (ATK's nested Extracted\\) are not read. See meta/research-log.md
    2026-11-30."""
    import os, hashlib
    shown = folder
    folder = os.path.abspath(folder)
    if os.name == "nt" and not folder.startswith("\\\\?\\"):
        folder = "\\\\?\\" + folder              # entry names can push paths past MAX_PATH
    by_stem = {}
    for n in os.listdir(folder):
        p = os.path.join(folder, n)
        if not os.path.isfile(p) or os.path.splitext(n)[1].lower() in _IGNORED:
            continue
        by_stem.setdefault(os.path.splitext(n)[0].split("_-_", 1)[-1], []).append(n)

    def sha(fh, n):
        h = hashlib.sha256()
        while n > 0:
            b = fh.read(min(n, 8 << 20))
            if not b:
                break
            h.update(b); n -= len(b)
        return h.digest()

    same, differ, missing, used, blamed = 0, [], [], set(), set()
    with open(path, "rb") as f:
        for fid, _ext, name, off, ln in forge_entries(path):
            cands = by_stem.get(name, [])
            if not cands:
                missing.append(f"{fid} {name}")
                continue
            f.seek(off)
            want = sha(f, ln)
            hit = None
            for n in cands:
                if n in used:
                    continue
                p = os.path.join(folder, n)
                if os.path.getsize(p) == ln:
                    with open(p, "rb") as g:
                        if sha(g, ln) == want:
                            hit = n
                            break
            if hit:
                used.add(hit); same += 1
            else:
                differ.append(f"{fid} {name} ({', '.join(cands)})")
                blamed.update(cands)
    extra = sorted(n for ns in by_stem.values() for n in ns if n not in used and n not in blamed)
    total = same + len(differ) + len(missing)
    L = ["=" * 66, f"FOLDER SYNC  {os.path.basename(path)}  <->  {shown}",
         f"  entries {total:,} | byte-identical file {same:,} | file differs {len(differ)} | "
         f"no file {len(missing)} | packable files left over {len(extra)}"]
    for label, lst in (("differs", differ), ("no file", missing), ("left over", extra)):
        for x in lst[:20]:
            L.append(f"    {label}: {x}")
    ok = same == total and not extra
    L.append("IN SYNC - every entry is in the folder byte for byte, and nothing else would be packed"
             if ok else
             "NOT IN SYNC - a repack of this folder would change the entries above; unpack fresh")
    return "\n".join(L) + "\n", ok


def to_csv(path, csv_path):
    _, _, entries = parse_forge_index(path)
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        f.write("id,type,name\n")
        for i, ext, n in entries:
            f.write(f'{i},{type_name(ext)},"{n}"\n')
    return f"wrote {len(entries)} rows to {csv_path}"


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if "-h" in argv[1:] or "--help" in argv[1:]:   # before any flag eats it as a value
        print(__doc__)
        return
    csv_path = None
    if "--csv" in argv:
        k = argv.index("--csv"); csv_path = argv[k + 1]; del argv[k:k + 2]
    if "--folder" in argv:
        k = argv.index("--folder"); folder = argv[k + 1]; del argv[k:k + 2]
        text, ok = folder_sync(argv[1], folder)
        print(text)
        sys.exit(0 if ok else 1)
    args = argv[1:]
    if len(args) == 1:
        print(summary(args[0]))
        if csv_path:
            print(to_csv(args[0], csv_path))
    elif len(args) >= 2:
        print(diff(args[0], args[1]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
