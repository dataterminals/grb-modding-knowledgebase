"""Rebuild grb-launch-screens.json from a `record` of a launch done by hand: no game, reads PNGs only.

    python tools/paths/build_launch_screens.py --record <run dir>/record [--out tools/paths/grb-launch-screens.json]

The set is made at the record's scale (half size, 792x430 on SylDesk). classify() decimates a live frame
to that scale first (to_ref_scale), so a path run on full-size frames compares like with like. Built
from the 2026-12-04 04:28 record (notes §3.3); the frames listed below are that run's. Regions:
  title       the words 'Press' and 'to start' (not the key glyph, which changes with the device; not
              the account name at the top left), as in grb-screens.json
  connecting  the dialog's heading and message, as in grb-screens.json
  loading     the words BROWSE HINTS, as in grb-screens.json
  charselect  the static menu labels UBISOFT CONNECT, OPTIONS and QUIT TO DESKTOP, away from the
              character card (it shows the character's name) and the news tiles (they change)
  charselect_hover  character select with the pointer on the character card: charselect's labels plus
              the hover popup's SELECT / DELETE CHARACTER block (not its header, which shows the name).
              GRB shows the popup only while the pointer rests on the card, so this state proves where
              the pointer is: the path's click is gated on it (the second reader's finding, notes §3.3)
  world       the minimap detector (no samples)
It also writes connect-screens.json, for `await-game`: Ubisoft Connect's launch splash (its window,
714x454 on SylDesk, half size here), from the same record's Connect frames. Regions: the title bar's
UBISOFT CONNECT and GRB's logo in the key art, not the line under it ("Synchronizing your
Achievements / save games with the cloud" changes). Connect is only watched, never clicked.
stdlib only. Memory is capped at 1.5 GB."""
import argparse
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import grb_drive as gd  # noqa: E402

STATES = {
    "title": ([[0.4577, 0.7154, 0.0278, 0.0279], [0.5063, 0.7166, 0.036, 0.0267]],
              ["00025", "00055", "00085", "00120"]),
    "connecting": ([[0.4545, 0.4286, 0.0909, 0.0337], [0.3845, 0.5076, 0.2304, 0.0279]],
                   ["00094", "00104", "00116"]),
    "loading": ([[0.1793, 0.8537, 0.0619, 0.0244]], ["00126", "00132", "00213", "00230"]),
    "charselect": ([[0.065, 0.655, 0.16, 0.04], [0.06, 0.73, 0.11, 0.04], [0.275, 0.872, 0.09, 0.035]],
                   ["00160", "00180", "00200", "00206"]),
    "charselect_hover": ([[0.065, 0.655, 0.16, 0.04], [0.06, 0.73, 0.11, 0.04], [0.275, 0.872, 0.09, 0.035],
                          [0.235, 0.345, 0.17, 0.06]], ["00205", "00206", "00207", "00208"]),
}
CONNECT = {"splash": ([[0.017, 0.015, 0.19, 0.04], [0.27, 0.31, 0.47, 0.24]], ["00002", "00007", "00012"])}
ABOUT_CONNECT = ("Ubisoft Connect's launch splash, for `grb_drive.py await-game`, which only watches Connect and "
                 "never clicks it. Made at half size from the 2026-12-04 04:28 record on SylDesk (notes §3.3) by "
                 "tools/paths/build_launch_screens.py.")
ABOUT = ("GRB's launch screens from title to world, for tools/paths/launch-to-world-pad.json. Made at half "
         "size (792x430) from the `record` of a launch by hand on SylDesk (2026-12-04 04:28; notes §3.3); "
         "classify() decimates full-size frames to this scale. Rebuilt by tools/paths/build_launch_screens.py, "
         "which lists the frames and the regions and why.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--record", required=True, help="the record folder (with frames/ and index.jsonl)")
    ap.add_argument("--out", default=os.path.join(HERE, "grb-launch-screens.json"))
    ap.add_argument("--out-connect", default=os.path.join(HERE, "connect-screens.json"))
    a = ap.parse_args()
    gd.memory_cap(1500)
    refs = {"about": ABOUT, "version": 1, "tool": "grb_drive", "states": {}}
    for name, (regions, frames) in STATES.items():
        for fid in frames:
            hits = glob.glob(os.path.join(a.record, "frames", fid + "_*_grb.png"))
            if len(hits) != 1:
                sys.exit(f"{name}: frame {fid} not found once in {a.record}")
            gd.ref_add(refs, name, gd.png_read(hits[0]), regions, (32, 18), 0.85, 0.1)
    refs["states"]["world"] = {"detector": "minimap"}
    gd.refs_save(a.out, refs)
    print(f"wrote {a.out}: " + ", ".join(f"{n} {len(s.get('samples', []))}" for n, s in refs["states"].items()))
    con = {"about": ABOUT_CONNECT, "version": 1, "tool": "grb_drive", "states": {}}
    for name, (regions, frames) in CONNECT.items():
        for fid in frames:
            hits = glob.glob(os.path.join(a.record, "frames", fid + "_*_upc.png"))
            if len(hits) != 1:
                sys.exit(f"connect {name}: frame {fid} not found once in {a.record}")
            gd.ref_add(con, name, gd.png_read(hits[0]), regions, (32, 18), 0.85, 0.1)
    gd.refs_save(a.out_connect, con)
    print(f"wrote {a.out_connect}: " + ", ".join(f"{n} {len(s['samples'])}" for n, s in con["states"].items()))


if __name__ == "__main__":
    main()
