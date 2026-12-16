import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from inspect_midi import parse_midi, nname

def extract_note_spans(track_events, div):
    """Extract (start_beat, end_beat, pitch, vel, ch) handling both normal MIDI and paired vel=0 toggles."""
    by_ch = {}
    for e in track_events:
        if e[1] in (0x80, 0x90):
            by_ch.setdefault(e[2], []).append(e)
    spans = []
    for ch, evs in by_ch.items():
        has_pos_vel = any(e[1] == 0x90 and e[4] > 0 for e in evs)
        has_80 = any(e[1] == 0x80 for e in evs)
        active = {}
        if has_pos_vel:
            for tick, hi, c, pitch, vel in evs:
                beat = tick / div
                if hi == 0x90 and vel > 0:
                    if pitch in active:
                        st_b, st_v = active.pop(pitch)
                        if beat > st_b:
                            spans.append((st_b, beat, pitch, st_v, ch))
                    active[pitch] = (beat, vel)
                else:
                    if pitch in active:
                        st_b, st_v = active.pop(pitch)
                        if beat > st_b:
                            spans.append((st_b, beat, pitch, st_v, ch))
        else:
            # Paired 0x90 vel=0 toggles
            for tick, hi, c, pitch, vel in evs:
                beat = tick / div
                if pitch in active:
                    st_b, st_v = active.pop(pitch)
                    if beat > st_b:
                        spans.append((st_b, beat, pitch, 100, ch))
                else:
                    active[pitch] = (beat, 100)
    spans.sort(key=lambda x: (x[0], -x[2]))
    return spans

if __name__ == '__main__':
    base = r'C:\Users\zeuso\.gemini\antigravity\scratch\oot-c64-sid\ref_midi'
    targets = [
        'Title Theme_edited.mid',
        'Greudo Valley_edited.mid',
        'Windmill Hut_edited.mid',
        "Saria's Song_edited.mid",
        'Fairy Fountain_edited.mid',
        "Zelda's Theme_edited.mid",
        'Song Of Time_edited.mid',
        'Lon Lon Rance_edited.mid',
        'Bolero Of Fire_edited.mid',
    ]
    for fn in targets:
        fmt, div, tracks = parse_midi(os.path.join(base, fn))
        tempos = []
        tsigs = []
        for tr in tracks:
            for e in tr:
                if e[1] == 'meta' and e[2] == 0x51:
                    tempos.append((round(e[0]/div, 2), round(60_000_000 / int.from_bytes(e[3], 'big'), 1)))
                elif e[1] == 'meta' and e[2] == 0x58:
                    tsigs.append((round(e[0]/div, 2), f"{e[3][0]}/{2**e[3][1]}"))
        print(f"\n==================== {fn} (div={div}, bpm={tempos[:3]}, tsig={tsigs[:3]}) ====================")
        for ti, tr in enumerate(tracks):
            spans = extract_note_spans(tr, div)
            if not spans:
                continue
            by_c = {}
            for s in spans:
                by_c.setdefault(s[4], []).append(s)
            for ch, cs in sorted(by_c.items()):
                min_b = min(s[0] for s in cs)
                max_b = max(s[1] for s in cs)
                pitches = [s[2] for s in cs]
                # check polyphony
                poly = sum(1 for i in range(min(40, len(cs)-1)) if abs(cs[i][0] - cs[i+1][0]) < 0.05)
                preview = ', '.join(f"{s[0]:.2f}:{nname(s[2])}({s[1]-s[0]:.2f})" for s in cs[:8])
                print(f"  Trk {ti} Ch {ch}: {len(cs):4d} spans, beats {min_b:5.1f}..{max_b:5.1f}, pitch {nname(min(pitches)):4s}..{nname(max(pitches)):4s}, chordy={poly:2d} | {preview}")
