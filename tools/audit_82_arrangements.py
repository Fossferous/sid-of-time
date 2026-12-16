"""
Fast 82-Track Musicality, Voice Activity, C64 RAM & Gzip Payload Dry-Run Audit.
Checks every single one of the 82 OST tracks before rendering WAV/MP3 masters.
"""

import gzip
import math
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from sid_chip import PAL_CLOCK
from psid_compiler import encode_sid_stream, build_psid_file, MAX_C64_ADDR
from ost_arranger import build_complete_82_ost


def sid_freq_to_midi(freq_word: int) -> float | None:
    if freq_word <= 20:
        return None
    hz = freq_word * PAL_CLOCK / 16777216.0
    if hz < 18.0:
        return None
    return 69.0 + 12.0 * math.log2(hz / 440.0)


def main() -> None:
    vg_tree = os.path.join(ROOT, "build", "vg_Tree.mid")
    dest_tree = os.path.join(ROOT, "ost_midi", "seq_028_0x1C_Inside_the_Deku_Tree.mid")
    if os.path.exists(vg_tree):
        shutil.copyfile(vg_tree, dest_tree)

    t0 = time.time()
    tracks = build_complete_82_ost(
        os.path.join(ROOT, "ref_midi"),
        os.path.join(ROOT, "ost_midi"),
    )
    dt = time.time() - t0
    print(f"Compiled {len(tracks)} OST tracks into 50Hz PAL SID frames in {dt:.2f}s!\n")

    concat_streams = bytearray()
    total_dur = 0.0
    warnings = []

    print(f"{'#':>2} | {'Title':<32} | {'Chip':<4} | {'Dur':>6} | {'SID KB':>7} | {'EndAddr':>7} | {'V1%':>4} {'V2%':>4} {'V3%':>4} | {'Clash%':>6}")
    print("-" * 102)

    for t in tracks:
        frames = t["frames"]
        n_f = len(frames)
        total_dur += t["duration_s"]

        stream, loop_off = encode_sid_stream(frames, loop_frame=t["loop_frame"])
        psid = build_psid_file(frames, title=f"{t['num']}. {t['title']}", model=t["model"], loop_frame=t["loop_frame"])
        end_addr = 0x1000 + (len(psid) - 0x7C - 2)
        concat_streams.extend(stream)

        # Replay register state to check voice gate activity and V1/V2 minor-2nd clash rate
        regs = [0] * 25
        v1_act = v2_act = v3_act = 0
        both_v1_v2 = 0
        clashes = 0

        for fw in frames:
            for r, v in fw:
                if 0 <= r < 25:
                    regs[r] = v & 0xFF
            g1 = bool(regs[4] & 1)
            g2 = bool(regs[11] & 1)
            g3 = bool(regs[18] & 1)
            if g1:
                v1_act += 1
            if g2:
                v2_act += 1
            if g3:
                v3_act += 1
            if g1 and g2:
                m1 = sid_freq_to_midi(regs[0] | (regs[1] << 8))
                m2 = sid_freq_to_midi(regs[7] | (regs[8] << 8))
                if m1 is not None and m2 is not None:
                    both_v1_v2 += 1
                    diff = abs(round(m1) - round(m2))
                    if (diff % 12) in (1, 11) and diff <= 13:
                        clashes += 1

        p1 = 100.0 * v1_act / max(1, n_f)
        p2 = 100.0 * v2_act / max(1, n_f)
        p3 = 100.0 * v3_act / max(1, n_f)
        clash_pct = 100.0 * clashes / max(1, both_v1_v2)

        print(
            f"{t['num']:>2} | {t['title'][:32]:<32} | {t['model']:<4} | {t['duration_s']:5.1f}s | "
            f"{len(psid)/1024:5.1f}KB |  ${end_addr:04X}  | {p1:3.0f}% {p2:3.0f}% {p3:3.0f}% | {clash_pct:5.2f}%"
        )

        if end_addr > MAX_C64_ADDR:
            warnings.append(f"RAM OVERFLOW on {t['num']} {t['title']}: ${end_addr:04X}")
        if p1 < 5.0:
            warnings.append(f"LOW V1 LEAD ({p1:.1f}%) on {t['num']} {t['title']}")
        if p2 < 2.0 and p3 < 2.0:
            warnings.append(f"SPARSE BACKING (V2={p2:.1f}%, V3={p3:.1f}%) on {t['num']} {t['title']}")
        if clash_pct > 5.0:
            warnings.append(f"HIGH CLASH ({clash_pct:.2f}%) on {t['num']} {t['title']}")

    gz = gzip.compress(bytes(concat_streams), compresslevel=9)
    print("-" * 102)
    print(
        f"TOTAL OST DURATION: {total_dur/60.0:.1f} minutes ({total_dur:.0f}s) across {len(tracks)} tracks!\n"
        f"TOTAL RAW STREAMS:  {len(concat_streams)/1024:.1f} KB -> GZIPPED: {len(gz)/1024:.1f} KB!"
    )
    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print("  !", w)
    else:
        print("\nZERO WARNINGS — ALL 82 TRACKS PASSED RAM, VOICE & HARMONY CHECKS!")


if __name__ == "__main__":
    main()
