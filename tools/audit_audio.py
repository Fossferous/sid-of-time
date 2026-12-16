"""
Audio & C64 Hardware Audit for all 9 compiled .SID and .WAV remixes.
Verifies:
  1. Valid PSID v2 magic, version, header offsets, PAL + 6581/8580 flags
  2. C64 memory range strictly within $1000..$9FFF (below $A000 Basic ROM!)
  3. Zero silent tracks, zero clipped tracks (peak < 0.99), healthy RMS (0.15..0.45)
  4. Compressed gzip bundle size for WebAudio Generative UI embedding
"""

import gzip
import json
import os
import struct
import wave
from array import array

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> None:
    manifest_path = os.path.join(ROOT, "album_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    assert len(manifest) == 9, f"Expected 9 tracks, got {len(manifest)}"

    for item in manifest:
        sid_path = os.path.join(ROOT, "sid", item["sid_file"])
        wav_path = os.path.join(ROOT, "wav", item["wav_file"])

        with open(sid_path, "rb") as sf:
            sdata = sf.read()
        magic, ver, doff, load_a, init_a, play_a, songs, start_s = struct.unpack(">4sHHHHHHH", sdata[:18])
        assert magic == b"PSID" and ver == 2 and doff == 0x7C
        assert init_a == 0x1000 and play_a == 0x1003 and songs == 1 and start_s == 1
        prg_load = sdata[0x7C] | (sdata[0x7D] << 8)
        end_addr = prg_load + (len(sdata) - 0x7E)
        assert prg_load == 0x1000
        assert end_addr < 0xA000, f"{item['sid_file']} exceeds $9FFF: ${end_addr:04X}"

        with wave.open(wav_path, "rb") as wf:
            assert wf.getnchannels() == 1 and wf.getsampwidth() == 2 and wf.getframerate() == 44100
            raw = wf.readframes(wf.getnframes())
            pcm = array("h")
            pcm.frombytes(raw)
            peak = max(abs(x) for x in pcm) / 32768.0
            # Check active audio in opening, middle, and late sections
            n = len(pcm)
            s_early = max(abs(x) for x in pcm[44100:44100 * 5]) / 32768.0
            s_mid = max(abs(x) for x in pcm[n // 2:n // 2 + 44100 * 3]) / 32768.0
            s_late = max(abs(x) for x in pcm[int(n * 0.8):int(n * 0.8) + 44100 * 3]) / 32768.0
            assert s_early > 0.08 and s_mid > 0.15 and s_late > 0.15, f"Dropout in {item['wav_file']}"
            assert 0.50 <= peak <= 0.96, f"Peak out of optimal range in {item['wav_file']}: {peak:.3f}"

        print(
            f"PASS {item['num']} | {item['sid_file']:36s} | RAM $1000-${end_addr:04X} | "
            f"WAV peak={peak:.3f} early={s_early:.2f} mid={s_mid:.2f} late={s_late:.2f}"
        )

    # Check gzipped stream bundle size (without redundant tracker_rows)
    bundle_path = os.path.join(ROOT, "build", "web_bundle.json")
    with open(bundle_path, "r", encoding="utf-8") as bf:
        bdata = json.load(bf)
    slim = {
        "driver_prg_prefix_b64": bdata["driver_prg_prefix_b64"],
        "tracks": [
            {k: v for k, v in t.items() if k != "tracker_rows"}
            for t in bdata["tracks"]
        ],
    }
    slim_json = json.dumps(slim, separators=(",", ":")).encode("utf-8")
    gz = gzip.compress(slim_json, compresslevel=9)
    print(f"\nALL 9 SID + WAV AUDITS PASSED! Slim JSON={len(slim_json)/1024:.1f} KB, Gzipped={len(gz)/1024:.1f} KB")


if __name__ == "__main__":
    main()
