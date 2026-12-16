"""
Fetch the official 82-track Ocarina of Time Original Sound Track catalog from
MusicBrainz and download all N64 ROM-extracted MIDI sequences from Archive.org
into ost_midi/ for inspection and C64 SID compilation.
"""

import concurrent.futures
import json
import os
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OST_MIDI_DIR = os.path.join(ROOT, "ost_midi")
os.makedirs(OST_MIDI_DIR, exist_ok=True)

HEADERS = {"User-Agent": "OoT-C64-SID-Compiler/2.0"}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    # 1. Fetch official 82-track OST list from MusicBrainz
    q_url = "https://musicbrainz.org/ws/2/release/?query=release:%22Ocarina+of+Time+Original+Sound+Track%22+AND+tracks:82&fmt=json"
    mb_search = fetch_json(q_url)
    releases = mb_search.get("releases", [])
    print(f"Found {len(releases)} 82-track MusicBrainz releases.")
    best_rel = None
    for rel in releases:
        # Prefer US / English title release if available
        if rel.get("country") in ("US", "XW") or "Original Sound Track" in rel.get("title", ""):
            best_rel = rel
            if rel.get("country") == "US":
                break
    if not best_rel and releases:
        best_rel = releases[0]

    ost_tracks = []
    if best_rel:
        rid = best_rel["id"]
        rel_data = fetch_json(f"https://musicbrainz.org/ws/2/release/{rid}?inc=recordings&fmt=json")
        pos = 1
        for medium in rel_data.get("media", []):
            for t in medium.get("tracks", []):
                dur_s = round((t.get("length") or 0) / 1000.0, 1)
                ost_tracks.append({
                    "ost_num": pos,
                    "title": t["title"],
                    "official_duration_s": dur_s,
                })
                pos += 1
        with open(os.path.join(ROOT, "build", "official_82_ost.json"), "w", encoding="utf-8") as f:
            json.dump(ost_tracks, f, indent=2)
        print(f"Saved {len(ost_tracks)} official OST tracks to build/official_82_ost.json:")
        for t in ost_tracks:
            print(f"  {t['ost_num']:02d}. {t['title']} ({t['official_duration_s']}s)")

    # 2. Download all .mid files from Archive.org legend-of-zelda-the-ocarina-of-time-midi
    ia_meta = fetch_json("https://archive.org/metadata/legend-of-zelda-the-ocarina-of-time-midi")
    mid_files = [f for f in ia_meta.get("files", []) if f["name"].lower().endswith(".mid")]
    print(f"\nDownloading {len(mid_files)} N64-extracted .mid files to ost_midi/...")

    def dl_one(fobj: dict) -> tuple[str, int]:
        name = fobj["name"]
        # Clean local filename: e.g. seq_0x1E_Introduction.mid
        if "00A62D40 " in name:
            parts = name.split("00A62D40 ")
            hex_part = parts[0].strip().split()[-1]
            seq_id = int(hex_part, 16)
            label = parts[1][:-4]
            safe_label = "".join(c if c.isalnum() or c in " _-()" else "_" for c in label).strip()
            local_name = f"seq_{seq_id:03d}_0x{seq_id:02X}_{safe_label}.mid"
        else:
            local_name = name
        dest = os.path.join(OST_MIDI_DIR, local_name)
        if os.path.exists(dest) and os.path.getsize(dest) > 100:
            return (local_name, os.path.getsize(dest))
        url = "https://archive.org/download/legend-of-zelda-the-ocarina-of-time-midi/" + urllib.parse.quote(name)
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        with open(dest, "wb") as out:
            out.write(data)
        return (local_name, len(data))

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(dl_one, mid_files))

    print(f"Downloaded {len(results)} MIDI files ({sum(sz for _, sz in results)/1024:.1f} KB total).")


if __name__ == "__main__":
    main()
