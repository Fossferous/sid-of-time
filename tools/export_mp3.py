"""
Parallel FFmpeg MP3 Encoder for the Complete 82-Track Ocarina of Time CBM-64 SID OST.

Produces:
  1. 82 individual 320 kbps stereo ID3v2.3-tagged MP3 files (`01_...mp3` .. `82_...mp3`)
  2. `00_SID_of_Time_Complete_82_Track_OST.mp3` (full 55-minute continuous OST album)
  3. `00_SID_of_Time_Discord_Highlights_Under10MB.mp3` (<10 MB 9-track sampler for instant chat upload)
  4. `SID_of_Time_Complete_82_Track_OST_MP3.zip` (all 82 320 kbps MP3s in one archive)
"""

from concurrent.futures import ThreadPoolExecutor
import glob
import json
import os
import shutil
import subprocess
import tempfile
import time
import wave
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WAV_DIR = os.path.join(ROOT, "wav")
MP3_DIR = os.path.join(ROOT, "mp3")


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if not exe:
        fallback = r"C:\Users\zeuso\scoop\shims\ffmpeg.exe"
        if os.path.exists(fallback):
            return fallback
        raise RuntimeError("ffmpeg not found on PATH.")
    return exe


def encode_mp3(ffmpeg: str, wav_path: str, mp3_path: str, quality_args: list[str], meta: dict[str, str]) -> None:
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", wav_path,
        "-ac", "2",
        "-ar", "44100",
        "-codec:a", "libmp3lame",
        *quality_args,
        "-id3v2_version", "3",
    ]
    for k, v in meta.items():
        cmd.extend(["-metadata", f"{k}={v}"])
    cmd.append(mp3_path)
    subprocess.run(cmd, check=True)


def concat_wavs_to_mp3(
    ffmpeg: str,
    track_list: list[dict],
    out_mp3_path: str,
    gap_sec: float,
    quality_args: list[str],
    meta: dict[str, str],
) -> float:
    gap_bytes = b"\x00\x00" * int(gap_sec * 44100)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_wav = tmp.name
    try:
        with wave.open(tmp_wav, "wb") as out_wf:
            out_wf.setnchannels(1)
            out_wf.setsampwidth(2)
            out_wf.setframerate(44100)
            for idx, t in enumerate(track_list):
                with wave.open(os.path.join(WAV_DIR, t["wav_file"]), "rb") as in_wf:
                    out_wf.writeframes(in_wf.readframes(in_wf.getnframes()))
                if idx < len(track_list) - 1:
                    out_wf.writeframes(gap_bytes)
        encode_mp3(ffmpeg, tmp_wav, out_mp3_path, quality_args, meta)
    finally:
        if os.path.exists(tmp_wav):
            os.remove(tmp_wav)
    return os.path.getsize(out_mp3_path) / (1024 * 1024)


def main() -> None:
    t0 = time.time()
    ffmpeg = find_ffmpeg()
    os.makedirs(MP3_DIR, exist_ok=True)

    # Clean stale MP3 / ZIP files from earlier 9-track run
    for old_f in glob.glob(os.path.join(MP3_DIR, "*.mp3")) + glob.glob(os.path.join(MP3_DIR, "*.zip")):
        os.remove(old_f)

    manifest_path = os.path.join(ROOT, "album_manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        tracks = json.load(f)

    album_name = "SID of Time - Ocarina of Time Complete CBM-64 OST"
    artist_name = "Koji Kondo (CBM-64 SID Remix)"
    total_n = len(tracks)

    print(f"Encoding all {total_n} OST tracks to 320 kbps MP3 in parallel via {ffmpeg}...")

    def _encode_one(item: tuple[int, dict]) -> tuple[str, str, float]:
        idx, t = item
        wav_path = os.path.join(WAV_DIR, t["wav_file"])
        mp3_name = os.path.splitext(t["wav_file"])[0] + ".mp3"
        mp3_path = os.path.join(MP3_DIR, mp3_name)
        encode_mp3(
            ffmpeg=ffmpeg,
            wav_path=wav_path,
            mp3_path=mp3_path,
            quality_args=["-b:a", "320k"],
            meta={
                "title": t["title"],
                "artist": artist_name,
                "album": album_name,
                "track": f"{idx}/{total_n}",
                "date": "2026",
                "genre": "Chiptune",
                "comment": f"MOS {t['model']} SID | {t['category']} | {t['subtitle']}",
            },
        )
        return t["num"], mp3_path, os.path.getsize(mp3_path) / (1024 * 1024)

    mp3_paths: list[str] = []
    max_workers = min(os.cpu_count() or 4, 12)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for num, mp3_path, mb in pool.map(_encode_one, enumerate(tracks, start=1)):
            mp3_paths.append(mp3_path)
            print(f"  [{num}] {os.path.basename(mp3_path):<44} | 320 kbps | {mb:5.2f} MB")

    # 2. Complete 82-Track Continuous OST Mix MP3 (~55 min)
    full_ost_mp3 = os.path.join(MP3_DIR, "00_SID_of_Time_Complete_82_Track_OST.mp3")
    full_mb = concat_wavs_to_mp3(
        ffmpeg=ffmpeg,
        track_list=tracks,
        out_mp3_path=full_ost_mp3,
        gap_sec=0.65,
        quality_args=["-q:a", "3"],
        meta={
            "title": "Ocarina of Time - Complete 82-Track CBM-64 SID OST",
            "artist": artist_name,
            "album": album_name,
            "track": "1/1",
            "date": "2026",
            "genre": "Chiptune",
            "comment": "Complete 82-track MOS 6581/8580 SID Original Sound Track (55 min)",
        },
    )
    print(f"  [OST] {os.path.basename(full_ost_mp3):<44} | Full Mix | {full_mb:5.2f} MB")

    # 3. <10 MB 9-Flagship Discord / Chat Sampler Mix MP3
    highlight_nums = {"01", "26", "28", "35", "40", "44", "57", "60", "68"}
    highlights = [t for t in tracks if t["num"] in highlight_nums]
    chat_mp3 = os.path.join(MP3_DIR, "00_SID_of_Time_Highlights_Under10MB.mp3")
    chat_mb = concat_wavs_to_mp3(
        ffmpeg=ffmpeg,
        track_list=highlights,
        out_mp3_path=chat_mp3,
        gap_sec=0.80,
        quality_args=["-q:a", "4"],
        meta={
            "title": "SID of Time - 9 Flagship Highlights (CBM-64 Mix)",
            "artist": artist_name,
            "album": album_name,
            "track": "1/1",
            "date": "2026",
            "genre": "Chiptune",
            "comment": "9 Flagship Ocarina of Time C64 SID Remixes (<10 MB chat mix)",
        },
    )
    print(f"  [MIX] {os.path.basename(chat_mp3):<44} | <10MB Mx | {chat_mb:5.2f} MB")

    # 4. Complete 82-Track ZIP Archive
    zip_path = os.path.join(MP3_DIR, "SID_of_Time_Complete_82_Track_OST_MP3.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in mp3_paths:
            zf.write(p, arcname=os.path.basename(p))
    zip_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"  [ZIP] {os.path.basename(zip_path):<44} | 82 MP3s  | {zip_mb:5.2f} MB")
    print(f"\nCompleted all 82 MP3s + mixes + ZIP in {time.time() - t0:.2f}s!")


if __name__ == "__main__":
    main()
