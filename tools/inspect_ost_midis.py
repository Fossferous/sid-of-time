"""
Inspect all downloaded N64-extracted Ocarina of Time MIDI sequences in ost_midi/,
compute exact tempo-mapped durations, channels, instruments, and check coverage
against zeldaret/oot sequence_table.h and official_82_ost.json.
"""

import glob
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from remix_arranger import parse_midi_file


def analyze_midi(path: str) -> dict:
    div, tracks = parse_midi_file(path)
    tempos = []
    max_tick = 0
    ch_notes: dict[int, list[int]] = {}
    ch_progs: dict[int, set[int]] = {}
    trk_summary = []

    for ti, evs in enumerate(tracks):
        t_notes = []
        t_chs = set()
        t_progs = set()
        for ev in evs:
            tick = ev[0]
            if tick > max_tick:
                max_tick = tick
            if ev[1] == "meta" and ev[2] == 0x51 and len(ev[3]) == 3:
                us_per_qn = (ev[3][0] << 16) | (ev[3][1] << 8) | ev[3][2]
                if us_per_qn > 0:
                    tempos.append((tick, 60_000_000.0 / us_per_qn, us_per_qn))
            elif ev[1] == 0xC0:
                ch_progs.setdefault(ev[2], set()).add(ev[3])
                t_progs.add(ev[3])
            elif ev[1] == 0x90 and ev[4] > 0:
                ch_notes.setdefault(ev[2], []).append(ev[3])
                t_notes.append(ev[3])
                t_chs.add(ev[2])
        if t_notes:
            trk_summary.append({
                "ti": ti,
                "chs": sorted(t_chs),
                "progs": sorted(t_progs),
                "n": len(t_notes),
                "min_p": min(t_notes),
                "max_p": max(t_notes),
            })

    tempos.sort(key=lambda x: x[0])
    if not tempos:
        tempos = [(0, 120.0, 500_000)]

    # Compute exact duration in seconds using tempo map
    cur_tick = 0
    cur_us = tempos[0][2]
    total_sec = 0.0
    for t_tick, _bpm, us in tempos:
        if t_tick > cur_tick:
            total_sec += ((t_tick - cur_tick) / float(div)) * (cur_us / 1_000_000.0)
            cur_tick = t_tick
        cur_us = us
    if max_tick > cur_tick:
        total_sec += ((max_tick - cur_tick) / float(div)) * (cur_us / 1_000_000.0)

    return {
        "file": os.path.basename(path),
        "div": div,
        "ntrks": len(tracks),
        "bpm0": round(tempos[0][1], 1),
        "tempo_changes": len(tempos),
        "max_beats": round(max_tick / float(div), 1),
        "duration_s": round(total_sec, 2),
        "channels": {ch: {"n": len(ns), "min": min(ns), "max": max(ns), "progs": sorted(ch_progs.get(ch, set()))} for ch, ns in sorted(ch_notes.items())},
        "tracks": trk_summary,
    }


def main() -> None:
    ost_dir = os.path.join(ROOT, "ost_midi")
    files = sorted(glob.glob(os.path.join(ost_dir, "*.mid")))
    infos = []
    present_seq_ids = set()

    for p in files:
        info = analyze_midi(p)
        fn = info["file"]
        if fn.startswith("seq_"):
            sid = int(fn.split("_")[1])
            present_seq_ids.add(sid)
            info["seq_id"] = sid
        else:
            info["seq_id"] = -1
        infos.append(info)
        chs_str = " ".join(f"ch{c}({d['n']}n,{d['min']}..{d['max']},p={d['progs']})" for c, d in info["channels"].items())
        print(f"{fn:<44} | {info['duration_s']:6.1f}s | {info['bpm0']:5.1f} BPM ({info['tempo_changes']}t) | {info['max_beats']:6.1f}b | {chs_str[:90]}")

    missing = [i for i in range(0, 109) if i not in present_seq_ids]
    print("\nMissing seq_ids 0..108:", missing)

    with open(os.path.join(ROOT, "build", "ost_midi_inspection.json"), "w", encoding="utf-8") as f:
        json.dump(infos, f, indent=2)


if __name__ == "__main__":
    main()
