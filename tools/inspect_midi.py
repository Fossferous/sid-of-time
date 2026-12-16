import os
import struct

def parse_midi(path):
    with open(path, 'rb') as f:
        data = f.read()
    pos = 0
    assert data[0:4] == b'MThd'
    hdr_len, fmt, ntrks, div = struct.unpack('>IHhh', data[4:14])
    pos = 8 + hdr_len
    tracks = []
    for _ in range(ntrks):
        assert data[pos:pos+4] == b'MTrk'
        tlen = struct.unpack('>I', data[pos+4:pos+8])[0]
        tdata = data[pos+8:pos+8+tlen]
        pos += 8 + tlen
        p = 0
        tick = 0
        running = 0
        events = []
        while p < len(tdata):
            dt = 0
            while True:
                b = tdata[p]; p += 1
                dt = (dt << 7) | (b & 0x7F)
                if not (b & 0x80):
                    break
            tick += dt
            st = tdata[p]
            if st >= 0x80:
                p += 1
                if st < 0xF0:
                    running = st
            else:
                st = running
            if st == 0xFF:
                mtype = tdata[p]; p += 1
                mlen = 0
                while True:
                    b = tdata[p]; p += 1
                    mlen = (mlen << 7) | (b & 0x7F)
                    if not (b & 0x80):
                        break
                mdata = tdata[p:p+mlen]; p += mlen
                events.append((tick, 'meta', mtype, mdata))
            elif st in (0xF0, 0xF7):
                mlen = 0
                while True:
                    b = tdata[p]; p += 1
                    mlen = (mlen << 7) | (b & 0x7F)
                    if not (b & 0x80):
                        break
                p += mlen
            else:
                hi = st & 0xF0
                ch = st & 0x0F
                if hi in (0xC0, 0xD0):
                    d1 = tdata[p]; p += 1
                    events.append((tick, hi, ch, d1, 0))
                else:
                    d1 = tdata[p]; d2 = tdata[p+1]; p += 2
                    events.append((tick, hi, ch, d1, d2))
        tracks.append(events)
    return fmt, div, tracks

NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
def nname(n):
    return f"{NAMES[n % 12]}{n // 12 - 1}"

if __name__ == '__main__':
    base = r'C:\Users\zeuso\.gemini\antigravity\scratch\oot-c64-sid\ref_midi'
    for fn in sorted(os.listdir(base)):
        if not fn.endswith('.mid'):
            continue
        fmt, div, tracks = parse_midi(os.path.join(base, fn))
        tempos = []
        tsigs = []
        max_tick = 0
        ch_notes = {}
        ch_prog = {}
        t_names = {}
        for ti, tr in enumerate(tracks):
            for ev in tr:
                max_tick = max(max_tick, ev[0])
                if ev[1] == 'meta':
                    if ev[2] == 0x51:
                        us = int.from_bytes(ev[3], 'big')
                        tempos.append((ev[0], round(60_000_000 / us, 1)))
                    elif ev[2] == 0x58:
                        tsigs.append((ev[0], f"{ev[3][0]}/{2**ev[3][1]}"))
                    elif ev[2] == 0x03:
                        t_names[ti] = ev[3].decode('latin1', errors='replace').strip()
                elif ev[1] == 0xC0:
                    ch_prog[(ti, ev[2])] = ev[3]
                elif ev[1] == 0x90 and ev[4] > 0:
                    ch_notes.setdefault((ti, ev[2]), []).append((ev[0], ev[3], ev[4]))
        bpm = tempos[0][1] if tempos else 120.0
        dur_s = (max_tick / div) * (60.0 / bpm)
        print(f"=== {fn} | fmt={fmt} div={div} bpm={tempos[:3]} tsig={tsigs[:2]} dur={dur_s:.1f}s ===")
        for (ti, ch), ns in sorted(ch_notes.items()):
            pitches = [n[1] for n in ns]
            sample = ' '.join(nname(n[1]) for n in ns[:12])
            prog = ch_prog.get((ti, ch), '?')
            tn = t_names.get(ti, '')
            print(f"  Trk {ti:2d} ({tn:16s}) Ch {ch:2d} (prog {str(prog):3s}): {len(ns):4d} notes, {nname(min(pitches)):4s}..{nname(max(pitches)):4s} | {sample}")
