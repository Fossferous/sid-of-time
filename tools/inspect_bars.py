import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from remix_arranger import parse_midi_file, extract_spans, tracker_note_str

base = os.path.join(ROOT, "ref_midi")

def show_song(fn, bar_beats, max_bars=12):
    div, trks = parse_midi_file(os.path.join(base, fn))
    print(f"\n================ {fn} (bar={bar_beats} beats) ================")
    for ti in range(len(trks)):
        chs = sorted({e[2] for e in trks[ti] if e[1] in (0x80, 0x90)})
        for ch in chs:
            sp = extract_spans(trks, div, ti, ch_filter=ch)
            if not sp:
                continue
            print(f"  [Trk {ti} Ch {ch}] ({len(sp)} notes):")
            for bi in range(max_bars):
                b0 = bi * bar_beats
                b1 = b0 + bar_beats
                in_bar = [s for s in sp if b0 - 0.05 <= s[0] < b1 - 0.05]
                if in_bar:
                    notes_str = " ".join(f"{s[0]-b0:.2f}:{tracker_note_str(s[2])}({s[1]-s[0]:.2f})" for s in in_bar[:10])
                    print(f"    Bar {bi:2d} [{b0:5.1f}..{b1:5.1f}]: {notes_str}")

if __name__ == "__main__":
    show_song("Title Theme_edited.mid", 6.0, 10)
    show_song("Greudo Valley_edited.mid", 8.0, 16)
    show_song("Windmill Hut_edited.mid", 3.0, 14)
    show_song("Saria's Song_edited.mid", 4.0, 12)
    show_song("Fairy Fountain_edited.mid", 4.0, 10)
    show_song("Zelda's Theme_edited.mid", 3.0, 12)
    show_song("Song Of Time_edited.mid", 4.0, 12)
    show_song("Lon Lon Rance_edited.mid", 3.0, 12)
    show_song("Bolero Of Fire_edited.mid", 4.0, 10)
