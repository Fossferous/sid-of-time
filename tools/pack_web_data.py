"""
Pack all 82 SID bytecode streams + metadata + 6502 driver template into a single
compact gzip+base64 payload for self-contained Generative UI HTML artifacts,
and verify 82/82 byte-for-byte PSID v2 reconstruction fidelity.
"""

import base64
import gzip
import json
import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def reconstruct_psid(driver_prefix: bytes, stream: bytes, loop_off: int, title: str, model: str) -> bytes:
    prg = bytearray(driver_prefix) + bytearray(stream)
    data_addr = 0x1000 + (len(driver_prefix) - 2)
    loop_addr = data_addr + loop_off
    prg[2 + 7] = data_addr & 0xFF
    prg[2 + 8] = (data_addr >> 8) & 0xFF
    prg[2 + 9] = loop_addr & 0xFF
    prg[2 + 10] = (loop_addr >> 8) & 0xFF

    def pad32(s: str) -> bytes:
        b = s.encode("ascii", errors="replace")[:31]
        return b + b"\x00" * (32 - len(b))

    flags = 0x0004 | (0x10 if model == "6581" else 0x20)
    hdr = struct.pack(
        ">4sHHHHHHHI32s32s32sHI",
        b"PSID", 2, 0x007C, 0x0000, 0x1000, 0x1003, 1, 1, 0,
        pad32(title[:31]),
        pad32("Koji Kondo / CBM64 SID Remix"),
        pad32("2026 Hyrule Demoscene"),
        flags, 0,
    )
    return hdr + bytes(prg)


def main() -> None:
    bundle_path = os.path.join(ROOT, "build", "web_bundle.json")
    with open(bundle_path, "r", encoding="utf-8") as f:
        bdata = json.load(f)

    driver_prefix = base64.b64decode(bdata["driver_prg_prefix_b64"])
    concat_streams = bytearray()
    tracks_meta = []

    for t in bdata["tracks"]:
        raw_stream = base64.b64decode(t["stream_b64"])
        rebuilt = reconstruct_psid(driver_prefix, raw_stream, t["loop_byte_offset"], t["title"], t["model"])
        disk_sid_path = os.path.join(ROOT, "sid", t["sid_file"])
        with open(disk_sid_path, "rb") as sf:
            disk_sid = sf.read()
        assert rebuilt == disk_sid, f"PSID mismatch on {t['sid_file']}!"

        offset = len(concat_streams)
        concat_streams.extend(raw_stream)
        tracks_meta.append({
            "num": t["num"],
            "id": t["id"],
            "title": t["title"],
            "category": t["category"],
            "oot_source": t["oot_source"],
            "subtitle": t["subtitle"],
            "model": t["model"],
            "bpm": t["display_bpm"],
            "time_sig": t["time_sig"],
            "duration_s": t["duration_s"],
            "total_frames": t["total_frames"],
            "loop_frame": t["loop_frame"],
            "sid_file": t["sid_file"],
            "wav_file": t["wav_file"],
            "c64_ram": t["c64_ram_range"],
            "sid_bytes": t["sid_bytes"],
            "techniques": t["techniques"],
            "description": t["description"],
            "stream_offset": offset,
            "stream_length": len(raw_stream),
            "loop_byte_offset": t["loop_byte_offset"],
        })

    meta_bytes = json.dumps(tracks_meta, separators=(",", ":")).encode("utf-8")
    blob = bytearray()
    blob.extend(struct.pack("<I", len(meta_bytes)))
    blob.extend(meta_bytes)
    blob.extend(struct.pack("<H", len(driver_prefix)))
    blob.extend(driver_prefix)
    blob.extend(concat_streams)

    gz = gzip.compress(bytes(blob), compresslevel=9)
    gz_b64 = base64.b64encode(gz).decode("ascii")

    out_path = os.path.join(ROOT, "build", "packed_payload.b64")
    with open(out_path, "w", encoding="ascii") as f:
        f.write(gz_b64)

    n = len(tracks_meta)
    print(
        f"Verified {n}/{n} byte-identical PSID reconstructions! "
        f"Raw binary={len(blob)/1024:.1f} KB -> Gzip={len(gz)/1024:.1f} KB -> Base64={len(gz_b64)/1024:.1f} KB"
    )


if __name__ == "__main__":
    main()
