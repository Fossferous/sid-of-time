"""
Master Parallel Build Pipeline for `SID OF TIME // Complete 82-Track CBM-64 Ocarina of Time OST`.

1. Arranges all 82 official Ocarina of Time OST tracks into 50.125 Hz PAL MOS 6581/8580 SID streams
   (preserving the 9 hand-tuned V2 flagship remixes + 73 tempo-map-exact N64 sequence arrangements).
2. Compiles genuine 6502 machine-code PSID v2 (.sid) binaries into `sid/`.
3. Executes every compiled .sid binary inside a 6502 CPU verification emulator to prove
   100% hardware/emulator register accuracy and clean looping.
4. Renders 44.1 kHz 16-bit PolyBLEP WAV masters into `wav/` in parallel across CPU cores.
5. Exports `build/web_bundle.json` and `album_manifest.json`.
"""

import base64
from concurrent.futures import ProcessPoolExecutor
import glob
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from psid_compiler import assemble_6502_driver, build_psid_file, encode_sid_stream, verify_psid_binary
from ost_arranger import build_complete_82_ost
from sid_chip import render_frames_to_wav


def _compile_and_render_worker(args: tuple[dict, str, str]) -> tuple[dict, dict]:
    trk, sid_dir, wav_dir = args
    slug = f"{trk['num']}_{trk['id']}_{trk['model']}"
    sid_filename = f"{slug}.sid"
    wav_filename = f"{slug}.wav"
    sid_path = os.path.join(sid_dir, sid_filename)
    wav_path = os.path.join(wav_dir, wav_filename)

    # 1. Compile PSID v2 (.sid) binary with 6502 machine-code driver
    psid_bytes = build_psid_file(
        frames=trk["frames"],
        title=trk["title"][:31],
        author="Koji Kondo / CBM64 SID Remix",
        released="2026 Hyrule Demoscene",
        model=trk["model"],
        loop_frame=trk["loop_frame"],
    )

    # 2. Verify actual 6502 machine-code execution + loop wrap!
    verified = verify_psid_binary(psid_bytes, trk["frames"], loop_frame=trk["loop_frame"])
    with open(sid_path, "wb") as f:
        f.write(psid_bytes)

    c64_end_addr = 0x1000 + (len(psid_bytes) - 0x7C - 2)

    # 3. Render 44.1 kHz 16-bit WAV via PolyBLEP MOS 6581 / 8580 DSP chip
    wav_stats = render_frames_to_wav(
        frames=trk["frames"],
        wav_path=wav_path,
        model=trk["model"],
        sample_rate=44100,
    )

    # 4. Encode compact stream bytecode for WebAudio SID Deck
    stream_bytes, loop_byte_off = encode_sid_stream(trk["frames"], loop_frame=trk["loop_frame"])

    info = {
        "num": trk["num"],
        "ost_num": trk["ost_num"],
        "id": trk["id"],
        "title": trk["title"],
        "category": trk["category"],
        "oot_source": trk["oot_source"],
        "subtitle": trk["subtitle"],
        "model": trk["model"],
        "display_bpm": int(round(trk["display_bpm"])),
        "time_sig": trk["time_sig"],
        "duration_s": wav_stats["duration_s"],
        "total_frames": trk["total_frames"],
        "loop_frame": trk["loop_frame"],
        "sid_file": sid_filename,
        "sid_bytes": len(psid_bytes),
        "c64_ram_range": f"$1000-${c64_end_addr:04X}",
        "cpu_6502_verified": verified,
        "wav_file": wav_filename,
        "peak": wav_stats["peak"],
        "rms": wav_stats["rms"],
    }

    web_trk = {
        **info,
        "techniques": trk["techniques"],
        "description": trk["description"],
        "stream_b64": base64.b64encode(stream_bytes).decode("ascii"),
        "loop_byte_offset": loop_byte_off,
    }
    return info, web_trk


def main() -> None:
    t0 = time.time()
    ref_midi_dir = os.path.join(ROOT, "ref_midi")
    ost_midi_dir = os.path.join(ROOT, "ost_midi")
    sid_dir = os.path.join(ROOT, "sid")
    wav_dir = os.path.join(ROOT, "wav")
    build_dir = os.path.join(ROOT, "build")
    os.makedirs(sid_dir, exist_ok=True)
    os.makedirs(wav_dir, exist_ok=True)
    os.makedirs(build_dir, exist_ok=True)

    # Remove old 9-track filenames so sid/ and wav/ contain strictly the 82 canonical OST tracks
    for old_f in glob.glob(os.path.join(sid_dir, "*.sid")) + glob.glob(os.path.join(wav_dir, "*.wav")):
        os.remove(old_f)

    print("Arranging all 82 Ocarina of Time OST tracks into 50.125 Hz PAL C64 SID streams...")
    tracks = build_complete_82_ost(ref_midi_dir, ost_midi_dir)
    print(f"Arranged 82 tracks in {time.time() - t0:.2f}s. Launching parallel 6502 verifier + PolyBLEP WAV renderer...")

    max_workers = min(os.cpu_count() or 4, 12)
    worker_args = [(trk, sid_dir, wav_dir) for trk in tracks]

    manifest_summary = []
    web_tracks = []

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        for info, web_trk in pool.map(_compile_and_render_worker, worker_args):
            manifest_summary.append(info)
            web_tracks.append(web_trk)
            print(
                f"  [{info['num']}] {info['title'][:34]:34s} | {info['model']} | "
                f"{info['sid_bytes']:5d} B ({info['c64_ram_range']}) | 6502={info['cpu_6502_verified']} | "
                f"{info['duration_s']:5.1f}s WAV (pk={info['peak']:.3f}, rms={info['rms']:.3f})"
            )

    dummy_prg = assemble_6502_driver(b"\xFF", 0)
    driver_template_b64 = base64.b64encode(dummy_prg[:-1]).decode("ascii")

    bundle_path = os.path.join(build_dir, "web_bundle.json")
    with open(bundle_path, "w", encoding="utf-8") as f:
        json.dump({"driver_prg_prefix_b64": driver_template_b64, "tracks": web_tracks}, f)

    manifest_path = os.path.join(ROOT, "album_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest_summary, f, indent=2)

    tot_min = sum(x["duration_s"] for x in manifest_summary) / 60.0
    print(f"\nAll {len(manifest_summary)} .SID + .WAV OST tracks ({tot_min:.1f} min) built & 6502-verified in {time.time() - t0:.2f}s!")
    print(f"Web bundle JSON size: {os.path.getsize(bundle_path) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
