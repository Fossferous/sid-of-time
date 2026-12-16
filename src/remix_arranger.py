"""
Ocarina of Time -> Commodore 64 MOS 6581/8580 Demoscene SID Remix Arranger (V2).

Score-accurate, harmonically pure 3-voice 50Hz PAL SID arrangement engine inspired by
Rob Hubbard, Martin Galway, Jeroen Tel, and Reyn Ouwehand:
  - Voice 1 (Unfiltered Front Lead): Snappy 1-frame wavetable attack transients ($21/$51),
             silky 50Hz PWM sweeps, delayed Hubbard vibrato, expressive portamento glides,
             and high sustain ($D-$E) so the melody always sings clearly out front.
  - Voice 2 (Warm Filtered Accompaniment): Exact score-driven polyphonic accompaniment!
             0 active notes -> clean Gate=0 rest (preserving rhythmic pocket & oom-pah space);
             1 active note  -> pure single-note harp roll, guitar pick, or counter-melody;
             2-4 notes      -> bottom-up C64 chord arpeggio of the exact score voicing with
                               1-frame GoatTracker Hard-Restart pluck envelopes ($AD=$07, $SR=$56)
                               routed through the warm MOS 6581/8580 analog low-pass filter.
  - Voice 3 (Multiplexed Bass + Tonal C64 Percussion): Punchy C2-D3 synth basslines with
             clean 1-frame Gate=0 re-articulation multiplexed with tonal pulse/triangle kicks,
             tucked LFSR snares/claps, and whisper-soft brushed hi-hats.
"""

import math
import os
import struct
from sid_chip import PAL_CLOCK, PAL_FPS, midi_to_sid_freq

NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]


def tracker_note_str(midi_note: int | None) -> str:
    if midi_note is None or midi_note < 12 or midi_note > 119:
        return "---"
    return f"{NOTE_NAMES[midi_note % 12]}{midi_note // 12 - 1}"


# ---------------------------------------------------------------------------
# Pure-Python Standard MIDI File Loader (supports normal & paired-vel=0 tracks)
# ---------------------------------------------------------------------------

def parse_midi_file(path: str) -> tuple[int, list[list[tuple]]]:
    with open(path, "rb") as f:
        data = f.read()
    assert data[0:4] == b"MThd"
    hdr_len, _fmt, ntrks, div = struct.unpack(">IHhh", data[4:14])
    pos = 8 + hdr_len
    tracks = []
    for _ in range(ntrks):
        assert data[pos:pos + 4] == b"MTrk"
        tlen = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        tdata = data[pos + 8:pos + 8 + tlen]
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
                mdata = tdata[p:p + mlen]; p += mlen
                events.append((tick, "meta", mtype, mdata))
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
                    d1 = tdata[p]; d2 = tdata[p + 1]; p += 2
                    events.append((tick, hi, ch, d1, d2))
        tracks.append(events)
    return div, tracks


def extract_spans(tracks: list[list[tuple]], div: int, trk_idx: int, ch_filter: int | None = None) -> list[tuple[float, float, int]]:
    """Return sorted list of (start_beat, end_beat, pitch) from a track/channel."""
    if trk_idx >= len(tracks):
        return []
    by_ch: dict[int, list[tuple]] = {}
    for e in tracks[trk_idx]:
        if e[1] in (0x80, 0x90):
            if ch_filter is None or e[2] == ch_filter:
                by_ch.setdefault(e[2], []).append(e)
    spans: list[tuple[float, float, int]] = []
    for _ch, evs in by_ch.items():
        has_pos_vel = any(e[1] == 0x90 and e[4] > 0 for e in evs)
        active: dict[int, float] = {}
        if has_pos_vel:
            for tick, hi, _c, pitch, vel in evs:
                beat = tick / float(div)
                if hi == 0x90 and vel > 0:
                    if pitch in active:
                        st_b = active.pop(pitch)
                        if beat > st_b + 0.02:
                            spans.append((st_b, beat, pitch))
                    active[pitch] = beat
                else:
                    if pitch in active:
                        st_b = active.pop(pitch)
                        if beat > st_b + 0.02:
                            spans.append((st_b, beat, pitch))
        else:
            for tick, _hi, _c, pitch, _vel in evs:
                beat = tick / float(div)
                if pitch in active:
                    st_b = active.pop(pitch)
                    if beat > st_b + 0.02:
                        spans.append((st_b, beat, pitch))
                else:
                    active[pitch] = beat
    spans.sort(key=lambda s: (s[0], -s[2]))
    return spans


def shift_and_clip_spans(
    spans: list[tuple[float, float, int]],
    pitch_shift: int = 0,
    min_pitch: int = 0,
    max_pitch: int = 127,
    time_remap=None,
) -> list[tuple[float, float, int]]:
    out = []
    for sb, eb, p in spans:
        if not (min_pitch <= p <= max_pitch):
            continue
        if time_remap is not None:
            mapped = time_remap(sb, eb)
            if mapped is None:
                continue
            sb, eb = mapped
        if eb > sb + 0.02:
            out.append((sb, eb, p + pitch_shift))
    out.sort(key=lambda s: (s[0], -s[2]))
    return out


def clamp_bass_register(pitch: int, low: int = 36, high: int = 49) -> int:
    """Place bass note into the punchiest C64 SID bass octave (C2..C#3)."""
    while pitch < low:
        pitch += 12
    while pitch > high:
        pitch -= 12
    return pitch


def fold_pitch_range(pitch: int, low: int = 45, high: int = 76) -> int:
    while pitch < low:
        pitch += 12
    while pitch > high:
        pitch -= 12
    return pitch


# ---------------------------------------------------------------------------
# Score-Exact Timeline Builders (Lead, Polyphonic Accompaniment, Bass)
# ---------------------------------------------------------------------------

def build_lead_timeline(
    primary_spans: list[tuple[float, float, int]],
    harmony_spans: list[tuple[float, float, int]] | None = None,
    fill_spans: list[tuple[float, float, int]] | None = None,
    allow_simul_dyad: bool = False,
) -> list[dict]:
    """
    Convert note spans into clean non-overlapping lead events:
      {start, end, pitch, pitch2 (optional slow duet harmony)}
    """
    events: list[dict] = []
    for sb, eb, p in sorted(primary_spans, key=lambda x: (round(x[0] * 24), -x[2])):
        if events and abs(sb - events[-1]["start"]) < 0.05:
            if (
                allow_simul_dyad
                and events[-1]["pitch2"] is None
                and (eb - sb) >= 0.75
                and p != events[-1]["pitch"]
                and 3 <= abs(events[-1]["pitch"] - p) <= 9
            ):
                events[-1]["pitch2"] = p
            continue
        if events and events[-1]["end"] > sb:
            events[-1]["end"] = sb
        if eb > sb + 0.03:
            events.append({"start": sb, "end": eb, "pitch": p, "pitch2": None})

    if harmony_spans:
        for ev in events:
            if (ev["end"] - ev["start"]) < 0.75:
                continue
            mid = (ev["start"] + min(ev["end"], ev["start"] + 0.4)) * 0.5
            for hsb, heb, hp in harmony_spans:
                if hsb - 0.06 <= mid <= heb + 0.05 and hp != ev["pitch"] and 3 <= abs(hp - ev["pitch"]) <= 9:
                    ev["pitch2"] = hp
                    break

    if fill_spans:
        extras = []
        for fsb, feb, fp in sorted(fill_spans, key=lambda x: (round(x[0] * 24), -x[2])):
            conflict = any(not (feb <= ev["start"] + 0.06 or fsb >= ev["end"] - 0.06) for ev in events)
            if not conflict:
                extras.append({"start": fsb, "end": feb, "pitch": fp, "pitch2": None})
        if extras:
            merged = sorted(events + extras, key=lambda x: (round(x["start"] * 24), -x["pitch"]))
            clean = []
            for ev in merged:
                if clean and abs(ev["start"] - clean[-1]["start"]) < 0.05:
                    if (
                        allow_simul_dyad
                        and clean[-1]["pitch2"] is None
                        and (ev["end"] - ev["start"]) >= 0.75
                        and 3 <= abs(clean[-1]["pitch"] - ev["pitch"]) <= 9
                    ):
                        clean[-1]["pitch2"] = ev["pitch"]
                    continue
                if clean and clean[-1]["end"] > ev["start"]:
                    clean[-1]["end"] = ev["start"]
                if ev["end"] > ev["start"] + 0.03:
                    clean.append(ev)
            events = clean

    return events


def build_accomp_timeline(
    accomp_spans: list[tuple[float, float, int]],
    total_beats: float,
    min_pitch: int = 45,
    max_pitch: int = 76,
) -> list[dict]:
    """
    Build exact score-driven polyphonic Voice-2 segments:
      {start, end, notes: [sorted ascending pitches], is_onset: bool}
    Preserves rests (0 notes), single-note harp/counter-melody lines (1 note),
    and exact 2-4 note chord voicings with onset detection for plucked re-gating!
    """
    q_spans = []
    onset_times = set()
    for sb, eb, p in accomp_spans:
        qsb = round(sb * 24.0) / 24.0
        qeb = round(eb * 24.0) / 24.0
        if qsb >= total_beats or qeb <= 0.0:
            continue
        qsb = max(0.0, qsb)
        qeb = min(total_beats, qeb)
        if qeb - qsb >= 0.06:
            fp = fold_pitch_range(p, min_pitch, max_pitch)
            q_spans.append((qsb, qeb, fp))
            onset_times.add(qsb)

    if not q_spans:
        return []

    pts = sorted(set([s[0] for s in q_spans] + [s[1] for s in q_spans]))
    segs: list[dict] = []

    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        if p1 - p0 < 0.05:
            continue
        mid = (p0 + p1) * 0.5
        active = sorted(set(p for sb, eb, p in q_spans if sb <= mid < eb))
        if not active:
            continue
        if len(active) > 4:
            active = [active[0], active[1], active[-2], active[-1]]

        is_onset = any(abs(p0 - ot) < 0.025 for ot in onset_times)
        if segs and abs(segs[-1]["end"] - p0) < 0.02 and segs[-1]["notes"] == active and not is_onset:
            segs[-1]["end"] = p1
        else:
            segs.append({
                "start": p0,
                "end": p1,
                "notes": active,
                "is_onset": is_onset or (not segs) or (p0 - segs[-1]["end"] > 0.04),
            })

    return segs


def build_bass_timeline(
    bass_spans: list[tuple[float, float, int]],
    total_beats: float,
    low: int = 36,
    high: int = 49,
    extend_staccato_to: float = 0.0,
) -> list[dict]:
    """
    Build clean monophonic bass events {start, end, pitch} picking the lowest root
    at each timestamp and optionally extending short pizzicato bass notes cleanly.
    """
    raw = []
    for sb, eb, p in sorted(bass_spans, key=lambda s: (round(s[0] * 24), s[2])):
        qsb = max(0.0, round(sb * 24.0) / 24.0)
        qeb = min(total_beats, round(eb * 24.0) / 24.0)
        if qsb >= total_beats or qeb <= qsb + 0.03:
            continue
        cp = clamp_bass_register(p, low, high)
        if raw and abs(qsb - raw[-1]["start"]) < 0.05:
            # Keep lowest pitch at simultaneous onset
            if cp < raw[-1]["pitch"]:
                raw[-1]["pitch"] = cp
                raw[-1]["end"] = max(raw[-1]["end"], qeb)
            continue
        if raw and raw[-1]["end"] > qsb:
            raw[-1]["end"] = qsb
        raw.append({"start": qsb, "end": qeb, "pitch": cp})

    if extend_staccato_to > 0.0 and raw:
        for i, ev in enumerate(raw):
            next_start = raw[i + 1]["start"] if i + 1 < len(raw) else total_beats
            target_end = min(next_start, ev["start"] + extend_staccato_to)
            if ev["end"] < target_end:
                ev["end"] = target_end

    return raw


# ---------------------------------------------------------------------------
# C64 SID Frame-Accurate Track Renderer (50Hz PAL Tracker Engine)
# ---------------------------------------------------------------------------

def compile_c64_remix(
    cfg: dict,
    lead_events: list[dict],
    accomp_spans: list[tuple[float, float, int]],
    bass_spans: list[tuple[float, float, int]],
) -> dict:
    """
    Render a complete C64 SID remix at 50.125 Hz PAL frame resolution.
    Returns dict with `frames`, `loop_frame`, `tracker_rows`, and metadata.
    """
    bpm = cfg["bpm"]
    total_beats = cfg["total_beats"]
    loop_beat = cfg["loop_beat"]
    fps = PAL_FPS
    beats_per_frame = (bpm / 60.0) / fps
    total_frames = int(round(total_beats / beats_per_frame))
    loop_frame = int(round(loop_beat / beats_per_frame))

    # Build score-exact Voice-2 accompaniment & Voice-3 bass timelines
    accomp_segs = build_accomp_timeline(
        accomp_spans,
        total_beats=total_beats,
        min_pitch=cfg.get("v2_min_pitch", 45),
        max_pitch=cfg.get("v2_max_pitch", 76),
    )
    bass_events = build_bass_timeline(
        bass_spans,
        total_beats=total_beats,
        low=cfg.get("bass_min", 36),
        high=cfg.get("bass_max", 49),
        extend_staccato_to=cfg.get("bass_extend", 0.0),
    )

    # Pre-index Voice 1 lead by frame
    lead_by_frame: list[tuple[dict | None, int]] = [(None, 0)] * total_frames
    idx1 = 0
    for fi in range(total_frames):
        b = fi * beats_per_frame
        while idx1 < len(lead_events) and lead_events[idx1]["end"] <= b:
            idx1 += 1
        if idx1 < len(lead_events) and lead_events[idx1]["start"] <= b < lead_events[idx1]["end"]:
            ev = lead_events[idx1]
            age = int(round((b - ev["start"]) / beats_per_frame))
            lead_by_frame[fi] = (ev, age)

    # Pre-index Voice 2 accompaniment by frame
    accomp_by_frame: list[tuple[dict | None, int]] = [(None, 0)] * total_frames
    idx2 = 0
    for fi in range(total_frames):
        b = fi * beats_per_frame
        while idx2 < len(accomp_segs) and accomp_segs[idx2]["end"] <= b:
            idx2 += 1
        if idx2 < len(accomp_segs) and accomp_segs[idx2]["start"] <= b < accomp_segs[idx2]["end"]:
            seg = accomp_segs[idx2]
            age = int(round((b - seg["start"]) / beats_per_frame))
            accomp_by_frame[fi] = (seg, age)

    # Pre-index Voice 3 bass by frame
    bass_by_frame: list[tuple[dict | None, int]] = [(None, 0)] * total_frames
    idx3 = 0
    for fi in range(total_frames):
        b = fi * beats_per_frame
        while idx3 < len(bass_events) and bass_events[idx3]["end"] <= b:
            idx3 += 1
        if idx3 < len(bass_events) and bass_events[idx3]["start"] <= b < bass_events[idx3]["end"]:
            bev = bass_events[idx3]
            age = int(round((b - bev["start"]) / beats_per_frame))
            bass_by_frame[fi] = (bev, age)

    # -----------------------------------------------------------------------
    # Pre-schedule Musical C64 Percussion Triggers (with explicit bar grids!)
    # Drum types:
    #   1 = Warm Tonal C64 Kick (3 frames: Pulse transient -> Sub drop -> Gate=0 release)
    #   2 = Tucked C64 Snare/Clap (3 frames: Body pop -> LFSR snap -> Gate=0 release)
    #   3 = Whisper Brushed Hat (2 frames: Soft high LFSR tick -> Gate=0 release)
    #   4 = Soft Triangle Heartbeat Kick (2 frames: Pure Tri thump -> Gate=0 release)
    # -----------------------------------------------------------------------
    drum_at_frame = [0] * total_frames
    drum_tick = [0] * total_frames
    drum_style = cfg["drum_style"]
    drum_start_beat = cfg.get("drum_start_beat", 0.0)
    sub_step = cfg.get("drum_sub_step", 0.5)
    n_steps = int(round(total_beats / sub_step))

    for st in range(n_steps):
        sb = st * sub_step
        if sb < drum_start_beat:
            continue
        fi = int(round(sb / beats_per_frame))
        if fi >= total_frames:
            break

        dtype = 0
        if drum_style == "dawn_pulse_6_4":
            # Title Theme: True 6/4 bar (6.0 beats = 12 eighth-steps per bar!)
            pos = st % 12
            if pos in (0, 6):
                dtype = 1  # Warm kick on Beat 1 and Beat 4 of 6/4
            elif pos == 9:
                dtype = 2  # Gentle synthwave snare on Beat 5.5
            elif pos in (3, 4):
                dtype = 3  # Soft brushed tick
        elif drum_style == "flamenco_rumba":
            # Gerudo Valley: 8.0 eighth-beats per bar, sub_step = 0.5 (16 sixteenth-steps per bar!)
            if sb < 16.0:
                # Intro pickup (beats 8..16): authentic Spanish palmas claps!
                pos = st % 16
                if pos in (0, 3, 6, 10, 12):
                    dtype = 2
            else:
                pos = st % 16
                if pos in (0, 6, 8):
                    dtype = 1  # Tresillo + half-bar tonal kick (leaves beat 2.0 bass pickup wide open!)
                elif pos in (3, 12):
                    dtype = 2  # Crisp flamenco clap/snare
                elif pos in (2, 10, 14):
                    dtype = 3  # Subtle Spanish shaker
        elif drum_style == "waltz_storm":
            # Song of Storms: 3/4 (3.0 beats = 6 eighth-steps per bar)
            pos = st % 6
            if pos == 0:
                dtype = 1  # Downbeat oom Kick
            elif pos == 4:
                dtype = 2  # Beat-3 tucked snare
            elif pos == 2:
                dtype = 3  # Beat-2 brushed hat under chord stab 1
        elif drum_style == "arcade_funk":
            # Lost Woods: 4/4 (4.0 beats = 16 sixteenth-steps per bar, sub_step = 0.25)
            pos = st % 16
            if pos in (0, 7, 8):
                dtype = 1  # Bouncy syncopated funk kick
            elif pos in (4, 12):
                dtype = 2  # Snappy backbeat snare on 2 & 4
            elif pos in (2, 6, 10, 14):
                dtype = 3  # Crisp offbeat 8th/16th shaker
        elif drum_style == "chill_heartbeat":
            # Great Fairy's Fountain: 4/4 ultra-gentle downtempo pulse (sub_step = 0.5 -> 8 eighth-steps/bar)
            pos = st % 8
            if pos in (0, 5):
                dtype = 4  # Soft pure-Triangle heartbeat thump
            elif pos == 4:
                dtype = 3  # Whisper-soft brush on Beat 3 (no harsh snare!)
        elif drum_style == "royal_lullaby":
            # Zelda's Lullaby: 3/4 chamber heartbeat (sub_step = 0.5 -> 6 eighth-steps/bar)
            pos = st % 6
            if pos == 0:
                dtype = 4  # Soft pure-Triangle heartbeat on Beat 1
            elif pos == 4:
                dtype = 3  # Whisper brush on Beat 3
        elif drum_style == "temple_march":
            # Temple of Time: 4/4 (sub_step = 0.5 -> 8 eighth-steps/bar, matches MIDI Ch 9 march!)
            pos = st % 8
            if pos in (0, 3):
                dtype = 1  # Heroic march kick on 1 and 2-and (0.0, 1.5)
            elif pos == 4:
                dtype = 2  # Cathedral march snare on Beat 3 (2.0)
            elif pos in (2, 6, 7):
                dtype = 3  # Crisp march hi-hat pickup
        elif drum_style == "country_waltz":
            # Lon Lon Ranch: 3/4 warm brushed train-waltz (sub_step = 0.5 -> 6 eighth-steps/bar)
            pos = st % 6
            if pos == 0:
                dtype = 1  # Warm downbeat kick
            elif pos == 4:
                dtype = 2  # Light country brush snare on Beat 3
            elif pos in (2, 5):
                dtype = 3  # Soft train-brush shuffle
        elif drum_style == "bolero_march":
            # Bolero of Fire: 4/4 (sub_step = 0.25 -> 16 sixteenth-steps/bar)
            pos = st % 16
            if sb < 36.0:
                # Stage 1: Authentic Ravel/Kondo Bolero tattoo (leaves plenty of room for bass!)
                if pos == 0:
                    dtype = 4  # Soft timpani thump on Beat 1
                elif pos in (4, 12):
                    dtype = 2  # Crisp Bolero snare tap on Beats 2 & 4
                elif pos in (6, 7, 14, 15):
                    dtype = 3  # Signature Bolero double-brush ruff!
            else:
                # Stage 2: Heroic Death Mountain C64 Demoscene March!
                if pos in (0, 6, 8):
                    dtype = 1
                elif pos in (4, 12):
                    dtype = 2
                elif pos in (2, 10, 14, 15):
                    dtype = 3

        if dtype in (1, 2):
            for k in range(3):
                if fi + k < total_frames:
                    drum_at_frame[fi + k] = dtype
                    drum_tick[fi + k] = k
        elif dtype in (3, 4):
            # Only place lighter percussion if it doesn't overwrite a kick/snare
            if drum_at_frame[fi] == 0 and (fi + 1 >= total_frames or drum_at_frame[fi + 1] == 0):
                for k in range(2):
                    if fi + k < total_frames:
                        drum_at_frame[fi + k] = dtype
                        drum_tick[fi + k] = k

    # -----------------------------------------------------------------------
    # Render All 50Hz PAL Frames ($D400 - $D418)
    # -----------------------------------------------------------------------
    frames: list[list[tuple[int, int]]] = []
    tracker_rows: list[str] = []

    cur_regs = [-1] * 25
    cur_lead_midi = 60.0
    prev_ev_obj = None
    prev_bass_pitch = None
    v2_last_wf = cfg.get("v2_wf", 0x40) & 0xFE

    for fi in range(total_frames):
        b = fi * beats_per_frame
        fw: list[tuple[int, int]] = []

        def set_reg(r: int, v: int) -> None:
            v &= 0xFF
            if cur_regs[r] != v:
                cur_regs[r] = v
                fw.append((r, v))

        # ===================================================================
        # VOICE 1 ($D400-$D406): Singing Unfiltered C64 Lead Melody
        # ===================================================================
        ev, age = lead_by_frame[fi]
        next_ev, next_age = lead_by_frame[fi + 1] if fi + 1 < total_frames else (None, 0)
        hard_restart_v1 = (
            next_ev is not None
            and next_age == 0
            and next_ev is not ev
            and not cfg.get("legato_glide", False)
        )

        v1_note_display = None
        v1_wf_display = "--"

        if ev is not None:
            if ev["pitch2"] is not None:
                # Sweet 25Hz (2-frame) pan-flute / duet harmony interval
                target_midi = float(ev["pitch"] if ((age // 2) % 2 == 0) else ev["pitch2"])
            elif cfg.get("octave_shimmer_range") and cfg["octave_shimmer_range"][0] <= b < cfg["octave_shimmer_range"][1]:
                # Martin Galway 25Hz crystal bell octave shimmer (Song of Storms glockenspiel verse)
                target_midi = float(ev["pitch"] + (12 if ((age // 2) % 2 == 1) else 0))
            else:
                target_midi = float(ev["pitch"])

            # Optional section octave lift (e.g. Temple of Time Beat-40 heroic march drop)
            lift_from = cfg.get("v1_octave_lift_from", 99999.0)
            if b >= lift_from and target_midi <= 72.0:
                target_midi += 12.0

            # Smooth legato portamento glide or crisp snap
            if age == 0 and (prev_ev_obj is None or not cfg.get("legato_glide", False)):
                cur_lead_midi = target_midi
            elif cfg.get("legato_glide", False) and abs(target_midi - cur_lead_midi) <= 5.5:
                cur_lead_midi += (target_midi - cur_lead_midi) * 0.40
            else:
                cur_lead_midi = target_midi

            # Delayed Rob Hubbard vibrato after 10 PAL frames (~200ms)
            vib_semi = 0.0
            if age >= 10 and ev["pitch2"] is None:
                q_fi = (fi // 2) * 2
                ramp = min(1.0, (age - 10) / 12.0)
                vib_depth = cfg.get("vib_depth", 0.18)
                vib_semi = math.sin(q_fi * 0.62) * vib_depth * ramp

            f1_val = midi_to_sid_freq(cur_lead_midi + vib_semi)
            set_reg(0, f1_val & 0xFF)
            set_reg(1, f1_val >> 8)

            # Creamy 50Hz PWM sweep (updated every 3 frames for compact C64 RAM)
            if fi % 3 == 0 or age == 0:
                lfo = 0.5 + 0.5 * math.sin(fi * cfg.get("v1_pwm_speed", 0.065))
                pw_min, pw_max = cfg.get("v1_pw_range", (0x0400, 0x0B00))
                pw1 = int(pw_min + (pw_max - pw_min) * lfo) & 0x0F80
                set_reg(2, pw1 & 0xFF)
                set_reg(3, (pw1 >> 8) & 0x0F)

            # Dynamic section ADSR / Waveform boost (if configured)
            boost_from = cfg.get("v1_boost_from", 99999.0)
            if b >= boost_from:
                v1_ad = cfg.get("v1_boost_ad", 0x08)
                v1_sr = cfg.get("v1_boost_sr", 0xE7)
                v1_base_wf = cfg.get("v1_boost_wf", 0x41)
                v1_att_wf = cfg.get("v1_boost_attack_wf", 0x21)
            else:
                v1_ad = cfg.get("v1_ad", 0x09)
                v1_sr = cfg.get("v1_sr", 0xE7)
                v1_base_wf = cfg.get("v1_wf", 0x41)
                v1_att_wf = cfg.get("v1_attack_wf", None)

            set_reg(5, v1_ad)
            set_reg(6, v1_sr)

            if age == 0 and v1_att_wf is not None:
                wf1 = v1_att_wf | 0x01
            else:
                wf1 = v1_base_wf | 0x01

            if hard_restart_v1:
                wf1 &= 0xFE  # 1-frame GoatTracker Hard-Restart!

            set_reg(4, wf1)
            prev_ev_obj = ev
            v1_note_display = int(round(target_midi))
            v1_wf_display = f"{wf1:02X}"
        else:
            base_wf = (cur_regs[4] & 0xFE) if cur_regs[4] > 0 else 0x40
            set_reg(4, base_wf)
            prev_ev_obj = None

        # ===================================================================
        # VOICE 2 ($D407-$D40D): Exact Score-Driven Filtered Accompaniment
        # ===================================================================
        seg, seg_age = accomp_by_frame[fi]
        next_seg, next_seg_age = accomp_by_frame[fi + 1] if fi + 1 < total_frames else (None, 0)
        hard_restart_v2 = (
            next_seg is not None
            and next_seg_age == 0
            and next_seg is not seg
            and next_seg["is_onset"]
        )

        wf2_base = cfg.get("v2_wf", 0x40) & 0xFE
        v2_last_wf = wf2_base
        v2_note_display = None
        v2_tag = "---"

        if fi % 6 == 0:
            lfo2 = 0.5 + 0.5 * math.cos(fi * 0.04)
            pw2 = int(0x0480 + 0x0600 * lfo2) & 0x0F80
            set_reg(9, pw2 & 0xFF)
            set_reg(10, (pw2 >> 8) & 0x0F)

        set_reg(12, cfg.get("v2_ad", 0x07))
        set_reg(13, cfg.get("v2_sr", 0x56))

        if seg is not None:
            notes = seg["notes"]
            arp_spd = cfg.get("v2_arp_speed", 1)
            if len(notes) == 1:
                v2_note = notes[0]
                v2_tag = "HRP"
            else:
                v2_note = notes[(seg_age // arp_spd) % len(notes)]
                v2_tag = "ARP"

            f2_val = midi_to_sid_freq(v2_note)
            set_reg(7, f2_val & 0xFF)
            set_reg(8, f2_val >> 8)

            v2_gate = not hard_restart_v2
            set_reg(11, (wf2_base | 0x01) if v2_gate else wf2_base)
            v2_note_display = v2_note
        else:
            # Clean score rest on Voice 2!
            set_reg(11, wf2_base)

        # ===================================================================
        # VOICE 3 ($D40E-$D414): Multiplexed C64 Bass + Tonal SID Percussion
        # ===================================================================
        dtype = drum_at_frame[fi]
        dtick = drum_tick[fi]
        v3_label = "---"

        if dtype == 1:
            # --- Warm Tonal C64 Kick (3 frames, ends with Gate=0 for clean bass re-attack!) ---
            if dtick == 0:
                set_reg(19, 0x00); set_reg(20, 0xD6)
                set_reg(16, 0x00); set_reg(17, 0x08)
                fk = midi_to_sid_freq(48)  # C3 punch transient (zero white-noise static!)
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x41)
            elif dtick == 1:
                set_reg(19, 0x00); set_reg(20, 0xB5)
                fk = midi_to_sid_freq(33)  # A1 deep sub-drop
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x51)
            else:
                set_reg(19, 0x00); set_reg(20, 0x94)
                fk = midi_to_sid_freq(29)  # F1 sub tail + Gate=0 release!
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x10)
            v3_label = "KCK"
            prev_bass_pitch = None
        elif dtype == 2:
            # --- Tight Tucked C64 Snare / Flamenco Clap (3 frames, ends with Gate=0) ---
            if dtick == 0:
                set_reg(19, 0x00); set_reg(20, 0x74)
                set_reg(16, 0x00); set_reg(17, 0x06)
                fs = midi_to_sid_freq(54)  # F#3 body pop
                set_reg(14, fs & 0xFF); set_reg(15, fs >> 8)
                set_reg(18, 0x41)
            elif dtick == 1:
                set_reg(19, 0x00); set_reg(20, 0x53)
                set_reg(14, 0x00); set_reg(15, 0x3E)  # Warm clocked LFSR wire snap
                set_reg(18, 0x81)
            else:
                set_reg(19, 0x00); set_reg(20, 0x42)
                set_reg(14, 0x00); set_reg(15, 0x2C)
                set_reg(18, 0x80)  # Gate=0 release!
            v3_label = "SNR"
            prev_bass_pitch = None
        elif dtype == 3:
            # --- Whisper-Soft Brushed Hi-Hat / Shaker (2 frames: soft tick -> Gate=0) ---
            if dtick == 0:
                set_reg(19, 0x00); set_reg(20, 0x22)
                set_reg(14, 0x00); set_reg(15, 0x6C)
                set_reg(18, 0x81)
            else:
                set_reg(18, 0x80)  # Gate=0 release!
            v3_label = "HAT"
            prev_bass_pitch = None
        elif dtype == 4:
            # --- Soft Pure-Triangle Ballad Heartbeat Kick (2 frames: warm thump -> Gate=0) ---
            if dtick == 0:
                set_reg(19, 0x01); set_reg(20, 0x85)
                fk = midi_to_sid_freq(38)  # D2 warm triangle thump
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x11)
            else:
                fk = midi_to_sid_freq(31)  # G1 sub release + Gate=0
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x10)
            v3_label = "KCK"
            prev_bass_pitch = None
        else:
            # --- Punchy Re-Articulated C64 Synth Bassline ---
            bev, b_age = bass_by_frame[fi]
            next_bev, next_b_age = bass_by_frame[fi + 1] if fi + 1 < total_frames else (None, 0)
            next_is_drum = (fi + 1 < total_frames and drum_at_frame[fi + 1] != 0)
            bass_wf = cfg.get("v3_bass_wf", 0x21) | 0x01

            if bev is not None:
                bp = bev["pitch"]
                oct_mode = cfg.get("bass_octave_groove", "none")
                play_bp = bp
                oct_step_change = False

                if b >= drum_start_beat and oct_mode != "none":
                    if oct_mode == "eighths":
                        cur_s = int(b / 0.5)
                        nxt_s = int(((fi + 1) * beats_per_frame) / 0.5)
                        if cur_s % 2 == 1:
                            play_bp = min(55, bp + 12)
                        oct_step_change = (nxt_s != cur_s)
                    elif oct_mode == "sixteenths_overdrive" and b >= 36.0:
                        cur_s = int(b / 0.25)
                        nxt_s = int(((fi + 1) * beats_per_frame) / 0.25)
                        if cur_s % 2 == 1:
                            play_bp = min(55, bp + 12)
                        oct_step_change = (nxt_s != cur_s)
                    elif oct_mode == "flamenco_gallop":
                        # 1.0 beat = eighth note in Gerudo Valley
                        cur_s = int(b / 1.0)
                        nxt_s = int(((fi + 1) * beats_per_frame) / 1.0)
                        if cur_s % 4 == 2:
                            play_bp = min(55, bp + 12)
                        oct_step_change = (nxt_s != cur_s)

                hard_restart_v3 = (
                    not next_is_drum
                    and (
                        (next_bev is not None and next_b_age == 0 and next_bev is not bev)
                        or oct_step_change
                    )
                )

                f3_val = midi_to_sid_freq(play_bp)
                set_reg(14, f3_val & 0xFF)
                set_reg(15, f3_val >> 8)
                set_reg(16, 0x80)
                set_reg(17, 0x05)  # Fat asymmetric C64 bass pulse ($0580)
                set_reg(19, cfg.get("v3_ad", 0x05))
                set_reg(20, cfg.get("v3_sr", 0x96))
                set_reg(18, (bass_wf & 0xFE) if hard_restart_v3 else bass_wf)
                prev_bass_pitch = play_bp
                v3_label = tracker_note_str(play_bp)
            else:
                set_reg(18, (cur_regs[18] & 0xFE) if cur_regs[18] > 0 else 0x20)
                prev_bass_pitch = None

        # ===================================================================
        # GLOBAL ANALOG FILTER ($D415-$D418): Warm Musical Low-Pass Shaping
        # ===================================================================
        if fi % 2 == 0 or fi == 0:
            f_style = cfg.get("filter_style", "steady_warm")
            if f_style == "sunrise_sweep":
                prog = min(1.0, b / 32.0)
                fc = int(420 + 860 * prog + 120 * math.sin(fi * 0.022))
            elif f_style == "storm_swirl":
                fc = int(680 + 520 * (0.5 + 0.5 * math.sin(fi * 0.036)))
            elif f_style == "flamenco_bite":
                accent = 1.0 - ((b % 4.0) / 4.0)
                fc = int(840 + 440 * accent + 110 * math.sin(fi * 0.04))
            elif f_style == "funk_wah":
                wah = abs(math.sin(b * math.pi * 0.5))
                fc = int(760 + 620 * wah)
            elif f_style == "crystal_silk":
                fc = int(780 + 300 * (0.5 + 0.5 * math.sin(fi * 0.018)))
            elif f_style == "cathedral_open":
                if b < 40.0:
                    fc = int(560 + 220 * (0.5 + 0.5 * math.sin(fi * 0.02)))
                else:
                    fc = int(980 + 320 * (0.5 + 0.5 * math.sin(fi * 0.035)))
            elif f_style == "overdrive_climb":
                if b < 36.0:
                    fc = int(720 + 200 * math.sin(fi * 0.025))
                else:
                    climb = min(1.0, (b - 36.0) / 34.0)
                    fc = int(780 + 820 * climb + 160 * math.sin(fi * 0.055))
            else:
                fc = int(860 + 240 * math.sin(fi * 0.024))

            fc = max(220, min(1880, fc))
            set_reg(21, fc & 0x07)
            set_reg(22, (fc >> 3) & 0xFF)
            set_reg(23, cfg.get("filter_res_route", 0x52))  # Warm moderate Q on Voice 2 accompaniment!
            set_reg(24, cfg.get("filter_mode_vol", 0x1F))   # $1F = Warm Low-Pass + Master Vol 15

        frames.append(fw)

        # Record speed-3 tracker telemetry (~16.7 rows/sec) for live GoatTracker UI
        if fi % 3 == 0:
            c1 = f"{tracker_note_str(v1_note_display)} {v1_wf_display}"
            c2 = f"{tracker_note_str(v2_note_display)} {v2_tag}"
            c3 = f"{v3_label} {'DRM' if dtype else 'BAS'}"
            tracker_rows.append(f"{c1}|{c2}|{c3}")

    return {
        "id": cfg["id"],
        "num": cfg["num"],
        "title": cfg["title"],
        "oot_source": cfg["oot_source"],
        "subtitle": cfg["subtitle"],
        "model": cfg["model"],
        "bpm": cfg["bpm"],
        "display_bpm": cfg.get("display_bpm", cfg["bpm"]),
        "time_sig": cfg.get("time_sig", "4/4"),
        "techniques": cfg["techniques"],
        "description": cfg["description"],
        "frames": frames,
        "loop_frame": loop_frame,
        "total_frames": total_frames,
        "duration_s": round(total_frames / PAL_FPS, 1),
        "tracker_rows": tracker_rows,
    }


# ---------------------------------------------------------------------------
# All 9 Ocarina of Time C64 SID Track Specifications & Score-Exact Builders
# ---------------------------------------------------------------------------

def build_all_9_tracks(midi_dir: str) -> list[dict]:
    results = []

    # =======================================================================
    # 1. TITLE THEME — HYRULE DAWN 6581
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Title Theme_edited.mid"))
    ch0 = extract_spans(trks, div, 0, ch_filter=0)
    ch1 = extract_spans(trks, div, 0, ch_filter=1)
    ch2 = extract_spans(trks, div, 0, ch_filter=2)

    # Preserve the iconic 5-note rising piano/harp roll (C3->F3->A3->D4->E4) cleanly on Beats 1-2
    # before blossoming into the lush 3-note Fmaj7 / Cmaj9 chord shimmer on Beats 3-6!
    t1_harp_raw = sorted(shift_and_clip_spans(ch0, min_pitch=48), key=lambda s: (s[0], s[2]))
    t1_harp_clean = []
    for i, (sb, eb, p) in enumerate(t1_harp_raw):
        bar_pos = sb % 6.0
        if bar_pos < 1.90 and i + 1 < len(t1_harp_raw):
            nxt_sb = t1_harp_raw[i + 1][0]
            if nxt_sb > sb + 0.05 and (nxt_sb // 6.0) == (sb // 6.0):
                eb = min(eb, nxt_sb)
        t1_harp_clean.append((sb, min(eb, (sb // 6.0) * 6.0 + 5.90), p))
    t1_ch1_clean = [(max(sb, (sb // 6.0) * 6.0 + 2.0), min(eb, (sb // 6.0) * 6.0 + 5.90), p) for sb, eb, p in ch1]

    t1_lead = build_lead_timeline(shift_and_clip_spans(ch2, pitch_shift=-12))
    t1_accomp = t1_harp_clean + t1_ch1_clean
    t1_bass = shift_and_clip_spans(ch0, max_pitch=47)

    results.append(compile_c64_remix({
        "id": "title_theme",
        "num": "01",
        "title": "Hyrule Dawn (Title Theme)",
        "oot_source": "Title Theme",
        "subtitle": "MOS 6581 Sunrise Filter-Sweep, Broken Harp & Ocarina",
        "model": "6581",
        "bpm": 78.0,
        "time_sig": "6/4",
        "total_beats": 72.0,
        "loop_beat": 12.0,
        "drum_style": "dawn_pulse_6_4",
        "drum_start_beat": 36.0,
        "drum_sub_step": 0.5,
        "bass_octave_groove": "eighths",
        "legato_glide": True,
        "v1_attack_wf": 0x51,
        "v1_wf": 0x41,
        "v1_ad": 0x19,
        "v1_sr": 0xE8,
        "v1_pw_range": (0x0480, 0x0B00),
        "v2_wf": 0x40,
        "v2_ad": 0x08,
        "v2_sr": 0x57,
        "v2_arp_speed": 2,
        "v2_min_pitch": 48,
        "v2_max_pitch": 74,
        "v3_bass_wf": 0x41,
        "v3_ad": 0x06,
        "v3_sr": 0x96,
        "filter_style": "sunrise_sweep",
        "filter_res_route": 0x52,
        "filter_mode_vol": 0x1F,
        "techniques": ["6581 LP Sunrise Sweep", "Broken Fmaj13/Cmaj9 Harp", "Legato Ocarina Glide", "True 6/4 Synth Pulse"],
        "description": "Opens just like dawn over Hyrule Field: Voice 2 articulates the rising C-F-A-D-E harp roll into shimmering Fmaj13 & Cmaj9 chords through a warm 6581 low-pass filter before the Ocarina lead and 6/4 synthwave pulse enter.",
    }, t1_lead, t1_accomp, t1_bass))

    # =======================================================================
    # 2. GERUDO VALLEY — 6581 FLAMENCO OVERDRIVE
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Greudo Valley_edited.mid"))
    def gv_remap(sb: float, eb: float):
        # 1.0 MIDI beat = 1 eighth-note (8.0 units = 1 bar of 4/4!)
        # Keep C#7b9 Spanish intro flourish (4..20 -> 0..16), stitch F#m groove (28..236 -> 16..224)
        if eb <= 4.0:
            return None
        if sb < 20.0:
            return (max(0.0, sb - 4.0), min(16.0, eb - 4.0))
        if sb < 28.0:
            return None
        if sb >= 236.0:
            return None
        return (sb - 12.0, min(224.0, eb - 12.0))

    gv_lead = build_lead_timeline(shift_and_clip_spans(extract_spans(trks, div, 0), time_remap=gv_remap))
    # Authentic C#7b9 chord shimmer during intro flourish (beats 2.5..15.5) + exact Trk 1 Spanish guitar strums!
    gv_intro_chord = [
        (2.5, 8.0, 56), (2.5, 8.0, 59), (2.5, 8.0, 62), (2.5, 8.0, 65),    # G#3-B3-D4-F4 (C#7b9!)
        (8.5, 15.5, 56), (8.5, 15.5, 59), (8.5, 15.5, 62), (8.5, 15.5, 65),
    ]
    gv_accomp = gv_intro_chord + shift_and_clip_spans(extract_spans(trks, div, 1), time_remap=gv_remap)
    gv_bass = shift_and_clip_spans(extract_spans(trks, div, 2), pitch_shift=12, time_remap=gv_remap)

    results.append(compile_c64_remix({
        "id": "gerudo_valley",
        "num": "02",
        "title": "Gerudo Valley (Flamenco 6581)",
        "oot_source": "Gerudo Valley",
        "subtitle": "Authentic Flamenco Rumba Guitar Strums & Brassy PWM Lead",
        "model": "6581",
        "bpm": 244.0,  # eighth-note beat unit = 122 quarter-BPM!
        "display_bpm": 122,
        "time_sig": "4/4",
        "total_beats": 224.0,
        "loop_beat": 16.0,
        "drum_style": "flamenco_rumba",
        "drum_start_beat": 8.0,
        "drum_sub_step": 0.5,  # 16th-note grid in 8.0-unit bars!
        "bass_octave_groove": "flamenco_gallop",
        "v1_attack_wf": 0x21,
        "v1_wf": 0x41,
        "v1_ad": 0x07,
        "v1_sr": 0xE6,
        "v1_pw_range": (0x0380, 0x0A80),
        "v2_wf": 0x40,
        "v2_ad": 0x05,
        "v2_sr": 0x45,  # Crisp acoustic-SID guitar pluck decay on every 8th-note strum!
        "v2_arp_speed": 1,
        "v2_min_pitch": 50,
        "v2_max_pitch": 70,
        "v3_bass_wf": 0x21,
        "v3_ad": 0x04,
        "v3_sr": 0xA6,
        "filter_style": "flamenco_bite",
        "filter_res_route": 0x52,
        "filter_mode_vol": 0x1F,
        "techniques": ["Plucked C64 Guitar Strums", "Tresillo Rumba Clap+Kick", "Saw-Attack Brass Lead", "C#7b9 Spanish Flourish"],
        "description": "Opens with a true C#7b9 Spanish flourish and palmas claps before locking into an infectious Tresillo Rumba groove, re-gated 8th-note F#m-D-E7-C#7 guitar strums, punchy bass, and soaring PWM trumpet.",
    }, gv_lead, gv_accomp, gv_bass))

    # =======================================================================
    # 3. SONG OF STORMS — GALWAY WINDMILL 6581
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Windmill Hut_edited.mid"))
    def sos_remap(sb: float, eb: float):
        # Trim 8-bar intro to crisp 4-bar (12-beat) Windmill oom-PAH-PAH intro!
        if eb <= 12.0:
            return None
        return (max(0.0, sb - 12.0), min(183.0, eb - 12.0))

    sos_lead = build_lead_timeline(shift_and_clip_spans(extract_spans(trks, div, 4), time_remap=sos_remap))
    sos_accomp = shift_and_clip_spans(extract_spans(trks, div, 2), time_remap=sos_remap)
    sos_bass = shift_and_clip_spans(extract_spans(trks, div, 1), time_remap=sos_remap)

    results.append(compile_c64_remix({
        "id": "song_of_storms",
        "num": "03",
        "title": "Song of Storms (Galway Windmill)",
        "oot_source": "Windmill Hut / Song of Storms",
        "subtitle": "Staccato Oom-Pah-Pah Accordion Arps & 6581 Windmill Waltz",
        "model": "6581",
        "bpm": 186.0,
        "display_bpm": 186,
        "time_sig": "3/4",
        "total_beats": 183.0,
        "loop_beat": 0.0,
        "drum_style": "waltz_storm",
        "drum_start_beat": 0.0,
        "drum_sub_step": 0.5,
        "bass_octave_groove": "none",
        "octave_shimmer_range": (78.0, 126.0),  # Glockenspiel verse crystal octave shimmer!
        "v1_attack_wf": 0x21,
        "v1_wf": 0x41,
        "v1_ad": 0x07,
        "v1_sr": 0xE6,
        "v1_pw_range": (0x0400, 0x0A80),
        "v2_wf": 0x20,  # Filtered Sawtooth accordion stabs!
        "v2_ad": 0x05,
        "v2_sr": 0x55,
        "v2_arp_speed": 1,
        "v2_min_pitch": 57,
        "v2_max_pitch": 74,
        "v3_bass_wf": 0x41,
        "v3_ad": 0x05,
        "v3_sr": 0xA6,
        "filter_style": "storm_swirl",
        "filter_res_route": 0x62,
        "filter_mode_vol": 0x1F,
        "techniques": ["Exact Oom-Pah-Pah Gating", "Filtered Saw Accordion", "Galway Octave Bell Verse", "3/4 Waltz Kick+Bass"],
        "description": "Preserves Koji Kondo's exact staccato oom-PAH-PAH Windmill accordion rhythm: Beat 1 punches deep D2-E2-F2 SID bass while Beats 2 & 3 snap filtered sawtooth triads underneath the swirling calliope melody.",
    }, sos_lead, sos_accomp, sos_bass))

    # =======================================================================
    # 4. LOST WOODS (SARIA'S SONG) — JEROEN TEL ARCADE FUNK 8580
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Saria's Song_edited.mid"))
    def lw_remap(sb: float, eb: float):
        if eb <= 8.0 or sb >= 136.0:
            return None
        return (max(0.0, sb - 8.0), min(128.0, eb - 8.0))

    lw_lead = build_lead_timeline(
        shift_and_clip_spans(extract_spans(trks, div, 2), pitch_shift=-12, time_remap=lw_remap)
    )
    # Normalize ultra-short 0.10-beat inner chord notes in Trk 3 to 0.25 beats so dyads [A3,C4]/[G3,C4]
    # arpeggiate cleanly, while keeping p >= 55 (preserves offbeat stabs + full D4..C5 B-section counter-melody!)
    lw_trk3_raw = shift_and_clip_spans(extract_spans(trks, div, 3), min_pitch=55, time_remap=lw_remap)
    lw_accomp = [(sb, max(eb, min(128.0, sb + 0.26)) if (eb - sb) < 0.25 else eb, p) for sb, eb, p in lw_trk3_raw]
    # Combine Trk 4 bass notes (<=54) + Trk 3 low roots (<=54, e.g. F3 / E3 first-inversion C/E!)
    lw_bass_raw = (
        shift_and_clip_spans(extract_spans(trks, div, 4), max_pitch=54, time_remap=lw_remap)
        + shift_and_clip_spans(extract_spans(trks, div, 3), max_pitch=54, time_remap=lw_remap)
    )

    results.append(compile_c64_remix({
        "id": "lost_woods",
        "num": "04",
        "title": "Lost Woods (Saria's Arcade Funk)",
        "oot_source": "Saria's Song / Lost Woods",
        "subtitle": "MOS 8580 Funk Bass, Offbeat Chord Stabs & Woodwind Counter-Line",
        "model": "8580",
        "bpm": 138.0,
        "time_sig": "4/4",
        "total_beats": 128.0,
        "loop_beat": 0.0,
        "drum_style": "arcade_funk",
        "drum_start_beat": 0.0,
        "drum_sub_step": 0.25,
        "bass_octave_groove": "eighths",
        "bass_extend": 1.85,
        "v1_attack_wf": 0x21,
        "v1_wf": 0x41,
        "v1_ad": 0x06,
        "v1_sr": 0xE6,
        "v1_pw_range": (0x0380, 0x0980),
        "v2_wf": 0x40,
        "v2_ad": 0x05,
        "v2_sr": 0x55,
        "v2_arp_speed": 1,
        "v2_min_pitch": 55,
        "v2_max_pitch": 76,
        "v3_bass_wf": 0x21,
        "v3_ad": 0x04,
        "v3_sr": 0xA5,
        "filter_style": "funk_wah",
        "filter_res_route": 0x62,
        "filter_mode_vol": 0x1F,
        "techniques": ["Tel Saw->Pulse Lead", "Offbeat Funk Dyad Stabs", "B-Section Counter-Melody", "8580 Auto-Wah Filter"],
        "description": "Bouncy late-80s Jeroen Tel C64 arcade funk! Voice 2 snaps offbeat staccato chord stabs in the verse and seamlessly switches to the single-note woodwind counter-melody in the B-section over walking octave funk bass.",
    }, lw_lead, lw_accomp, lw_bass_raw))

    # =======================================================================
    # 5. GREAT FAIRY'S FOUNTAIN — 8580 CRYSTAL ARPEGGIO
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Fairy Fountain_edited.mid"))
    ff_lead = build_lead_timeline(shift_and_clip_spans(extract_spans(trks, div, 3), pitch_shift=-12))
    # Interlock Trk 2 single-note counter-harp (0.25..1.00 & 2.25..4.00) with Trk 6 (-12) warm jazz-7th dyads in the 1.00..2.25 pocket!
    ff_counter_harp = extract_spans(trks, div, 2)
    ff_pads = []
    for sb, eb, p in shift_and_clip_spans(extract_spans(trks, div, 6), pitch_shift=-12):
        # Slice 4-beat whole-note pads into the [b+1.00 .. b+2.25] breathing window of each 4-beat bar
        bar_start = round(sb / 4.0) * 4.0
        n_bars = max(1, int(round((eb - sb) / 4.0)))
        for bi in range(n_bars):
            ps = bar_start + bi * 4.0 + 1.00
            pe = bar_start + bi * 4.0 + 2.22
            if pe <= 80.0:
                ff_pads.append((ps, pe, p))
    ff_accomp = ff_counter_harp + ff_pads
    ff_bass = extract_spans(trks, div, 4)

    results.append(compile_c64_remix({
        "id": "fairy_fountain",
        "num": "05",
        "title": "Great Fairy's Fountain (8580 Crystal)",
        "oot_source": "Great Fairy's Fountain",
        "subtitle": "PolyBLEP $51 Crystal Harp, Interlocking Counter-Harp & Sub-Bass",
        "model": "8580",
        "bpm": 80.0,
        "time_sig": "4/4",
        "total_beats": 80.0,
        "loop_beat": 16.0,
        "drum_style": "chill_heartbeat",
        "drum_start_beat": 16.0,
        "drum_sub_step": 0.5,
        "bass_octave_groove": "none",
        "v1_attack_wf": 0x51,
        "v1_wf": 0x41,
        "v1_ad": 0x06,
        "v1_sr": 0x77,
        "v1_pw_range": (0x0580, 0x0A80),
        "v2_wf": 0x40,
        "v2_ad": 0x08,
        "v2_sr": 0x57,
        "v2_arp_speed": 2,
        "v2_min_pitch": 50,
        "v2_max_pitch": 76,
        "v3_bass_wf": 0x41,
        "v3_ad": 0x08,
        "v3_sr": 0x97,
        "bass_min": 38,
        "bass_max": 50,
        "filter_style": "crystal_silk",
        "filter_res_route": 0x42,
        "filter_mode_vol": 0x1F,
        "techniques": ["8580 $51 Crystal Pluck", "Interlocking Counter-Harp", "Velvet Jazz-7th Dyads", "Triangle Heartbeat Pulse"],
        "description": "Pure liquid MOS 8580 serenity: cascading 16th-note crystal harp plucks interlock with Koji Kondo's delicate counter-harp line, warm jazz-7th dyads, chromatic descending bass, and a soft triangle heartbeat.",
    }, ff_lead, ff_accomp, ff_bass))

    # =======================================================================
    # 6. ZELDA'S LULLABY — ROYAL HYRULE 8580
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Zelda's Theme_edited.mid"))
    def zl_remap(sb: float, eb: float):
        # Fix the 1-beat fermata offset at beat 48..49 so every 3/4 bar in the bridge aligns 100% on 0.0 mod 3.0!
        if sb >= 48.8:
            sb -= 1.0
            eb -= 1.0
        elif eb > 48.0:
            eb = 47.90
        if sb >= 75.0 or eb <= 0.0:
            return None
        return (max(0.0, sb), min(75.0, eb))

    # Keep lead in warm vocal flute register (shift high D6..G6 bridge down -12 to match Trk 5 D5..G5!)
    zl_t1 = []
    for sb, eb, p in shift_and_clip_spans(extract_spans(trks, div, 1), time_remap=zl_remap):
        zl_t1.append((sb, eb, p - 12 if p >= 83 else p))
    zl_t5 = shift_and_clip_spans(extract_spans(trks, div, 5), time_remap=zl_remap)
    zl_lead = build_lead_timeline(zl_t1, fill_spans=zl_t5)

    # Voice 2 plays exact broken harp roll on beat 0.0 -> 0.5 -> 1.0, then shimmers Cmaj7 / D-Lydian dyad on 1.0..2.85!
    zl_trk2 = shift_and_clip_spans(extract_spans(trks, div, 2), time_remap=zl_remap)
    zl_trk3 = []
    for sb, eb, p in shift_and_clip_spans(extract_spans(trks, div, 3), time_remap=zl_remap):
        bar_base = round(sb / 3.0) * 3.0
        if eb > bar_base + 1.05:
            zl_trk3.append((max(sb, bar_base + 1.00), min(eb, bar_base + 2.85), p))
    zl_accomp = zl_trk2 + zl_trk3

    zl_harp_roots = [
        (round(sb / 3.0) * 3.0, min(75.0, round(sb / 3.0) * 3.0 + 2.85), p)
        for sb, eb, p in zl_trk2
        if (sb % 3.0) < 0.15 and p <= 52
    ]
    zl_bass = (
        shift_and_clip_spans(extract_spans(trks, div, 4), time_remap=zl_remap)
        + shift_and_clip_spans(extract_spans(trks, div, 6), time_remap=zl_remap)
        + zl_harp_roots
    )

    results.append(compile_c64_remix({
        "id": "zeldas_lullaby",
        "num": "06",
        "title": "Zelda's Lullaby (Royal 8580)",
        "oot_source": "Zelda's Theme / Zelda's Lullaby",
        "subtitle": "Singing Portamento Flute, Rolling Lydian Harp & Cello Bass",
        "model": "8580",
        "bpm": 96.0,
        "time_sig": "3/4",
        "total_beats": 75.0,
        "loop_beat": 0.0,
        "drum_style": "royal_lullaby",
        "drum_start_beat": 24.0,
        "drum_sub_step": 0.5,
        "bass_octave_groove": "none",
        "legato_glide": True,
        "v1_attack_wf": 0x51,
        "v1_wf": 0x41,
        "v1_ad": 0x19,
        "v1_sr": 0xE8,
        "v1_pw_range": (0x0480, 0x0B80),
        "v2_wf": 0x40,
        "v2_ad": 0x07,
        "v2_sr": 0x57,
        "v2_arp_speed": 2,
        "v2_min_pitch": 45,
        "v2_max_pitch": 74,
        "v3_bass_wf": 0x41,
        "v3_ad": 0x09,
        "v3_sr": 0x97,
        "filter_style": "crystal_silk",
        "filter_res_route": 0x42,
        "filter_mode_vol": 0x1F,
        "techniques": ["Portamento PWM Flute", "Broken Cmaj9 / D-Lydian Harp", "Aligned Orchestral Bridge", "Soft Chamber Heartbeat"],
        "description": "A serene Royal Hyrule chamber ballad: Voice 2 rolls broken C3-G3 harp notes into shimmering Cmaj9 and D/C Lydian dyads underneath an expressive portamento-gliding flute lead and warm cello bass.",
    }, zl_lead, zl_accomp, zl_bass))

    # =======================================================================
    # 7. TEMPLE OF TIME — 6581 CATHEDRAL SANCTUARY -> HEROIC MARCH
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Song Of Time_edited.mid"))
    tot_ch0 = shift_and_clip_spans(extract_spans(trks, div, 0, ch_filter=0), time_remap=lambda s, e: (s, min(136.0, e)) if s < 136.0 else None)
    tot_ch2 = shift_and_clip_spans(extract_spans(trks, div, 0, ch_filter=2), time_remap=lambda s, e: (s, min(136.0, e)) if s < 136.0 else None)
    tot_ch3 = shift_and_clip_spans(extract_spans(trks, div, 0, ch_filter=3), time_remap=lambda s, e: (s, min(136.0, e)) if s < 136.0 else None)

    tot_lead = build_lead_timeline(tot_ch0)
    tot_bass = [(0.0, 24.0, 38)] + tot_ch3

    results.append(compile_c64_remix({
        "id": "temple_of_time",
        "num": "07",
        "title": "Temple of Time (Cathedral 6581)",
        "oot_source": "Song of Time / Temple of Time",
        "subtitle": "Sacred Dorian Pipe-Organ Choir -> Heroic Demoscene March",
        "model": "6581",
        "bpm": 124.0,
        "time_sig": "4/4",
        "total_beats": 136.0,
        "loop_beat": 8.0,
        "drum_style": "temple_march",
        "drum_start_beat": 40.0,
        "drum_sub_step": 0.5,
        "bass_octave_groove": "eighths",
        "legato_glide": True,
        "v1_octave_lift_from": 40.0,  # Rises +12 semitones when the Door of Time opens at Bar 10!
        "v1_boost_from": 40.0,
        "v1_wf": 0x41,
        "v1_ad": 0x29,
        "v1_sr": 0xD8,
        "v1_boost_attack_wf": 0x21,
        "v1_boost_wf": 0x41,
        "v1_boost_ad": 0x08,
        "v1_boost_sr": 0xE7,
        "v1_pw_range": (0x0380, 0x0980),
        "v2_wf": 0x20,  # Warm low-pass filtered Sawtooth Dorian pipe-organ triads!
        "v2_ad": 0x09,
        "v2_sr": 0x57,
        "v2_arp_speed": 2,
        "v2_min_pitch": 48,
        "v2_max_pitch": 72,
        "v3_bass_wf": 0x21,
        "v3_ad": 0x06,
        "v3_sr": 0x96,
        "filter_style": "cathedral_open",
        "filter_res_route": 0x52,
        "filter_mode_vol": 0x1F,
        "techniques": ["Hollow 25% Pulse Choir", "Exact Dorian Organ Triads", "Bar-10 Octave Brass Lift", "Cathedral March Drop"],
        "description": "Begins in hushed reverence with a pure hollow-pulse ocarina chant over exact D-Dorian pipe-organ triads and a deep D2 pedal drone, before the Door of Time opens at Bar 10 into an octave-lifted C64 march.",
    }, tot_lead, tot_ch2, tot_bass))

    # =======================================================================
    # 8. LON LON RANCH (EPONA'S SONG) — 8580 PASTORAL WALTZ & FIDDLE
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Lon Lon Rance_edited.mid"))
    def llr_clip(sb: float, eb: float):
        if sb >= 78.0:
            return None
        return (sb, min(78.0, eb))

    # Clean non-colliding 3-act lead:
    #   Act 1 (0..12):  Pan-Flute duet intro (Trk 1 shifted -12 on high notes for sweet pastoral warmth)
    #   Act 2 (12..36): Malon's vocal melody (Trk 4)
    #   Act 3 (36..78): Country Fiddle ornamented solo (Trk 5) + final cadence (Trk 1)
    llr_intro_flute = [
        (sb, eb, p - 12 if p >= 74 else p)
        for sb, eb, p in shift_and_clip_spans(extract_spans(trks, div, 1), time_remap=llr_clip)
        if sb < 11.9 or sb >= 72.0
    ]
    llr_malon_v1 = [
        (sb, eb, p)
        for sb, eb, p in shift_and_clip_spans(extract_spans(trks, div, 4), time_remap=llr_clip)
        if 11.9 <= sb < 35.85
    ]
    llr_fiddle_v2 = [
        (sb, eb, p)
        for sb, eb, p in shift_and_clip_spans(extract_spans(trks, div, 5), time_remap=llr_clip)
        if 35.85 <= sb < 72.0
    ]
    llr_lead = build_lead_timeline(
        llr_malon_v1 + llr_fiddle_v2,
        fill_spans=llr_intro_flute,
        allow_simul_dyad=True,
    )

    llr_accomp = shift_and_clip_spans(extract_spans(trks, div, 2), time_remap=llr_clip)
    # Follow Trk 2 guitar bass roots cleanly after Trk 3 ends at beat 58 (no static D2 clash on Gm/Bb!)
    llr_outro_roots = [
        (round(sb / 3.0) * 3.0, min(78.0, round(sb / 3.0) * 3.0 + 2.85), p)
        for sb, eb, p in llr_accomp
        if sb >= 57.8 and (sb % 3.0) < 0.20 and p <= 52
    ]
    llr_bass = shift_and_clip_spans(extract_spans(trks, div, 3), pitch_shift=12, time_remap=llr_clip) + llr_outro_roots

    results.append(compile_c64_remix({
        "id": "lon_lon_ranch",
        "num": "08",
        "title": "Lon Lon Ranch (Epona's Gallop)",
        "oot_source": "Lon Lon Ranch / Epona's Song",
        "subtitle": "Pan-Flute Duet, Malon Vocal PWM, Fingerpicked Guitar & Fiddle",
        "model": "8580",
        "bpm": 94.0,
        "time_sig": "3/4",
        "total_beats": 78.0,
        "loop_beat": 12.0,
        "drum_style": "country_waltz",
        "drum_start_beat": 12.0,
        "drum_sub_step": 0.5,
        "bass_octave_groove": "none",
        "legato_glide": True,
        "v1_boost_from": 35.85,
        "v1_wf": 0x41,
        "v1_ad": 0x18,
        "v1_sr": 0xE7,
        "v1_boost_attack_wf": 0x21,  # Crisp fiddle bow transient in Act 3!
        "v1_boost_wf": 0x41,
        "v1_boost_ad": 0x07,
        "v1_boost_sr": 0xE6,
        "v1_pw_range": (0x0400, 0x0B00),
        "v2_wf": 0x40,
        "v2_ad": 0x06,
        "v2_sr": 0x55,
        "v2_arp_speed": 2,
        "v2_min_pitch": 43,
        "v2_max_pitch": 69,
        "v3_bass_wf": 0x41,
        "v3_ad": 0x06,
        "v3_sr": 0x96,
        "filter_style": "steady_warm",
        "filter_res_route": 0x42,
        "filter_mode_vol": 0x1F,
        "techniques": ["25Hz Pan-Flute 3rd Duet", "Exact Fingerpicked Guitar", "Vocal PWM -> Fiddle Solo", "Brushed 3/4 Country Waltz"],
        "description": "A warm 3-act pastoral SID arrangement: opens with the sweet pan-flute duet over fingerpicked acoustic guitar, flows into Malon's vocal Epona's Song, and hands the spotlight to an ornamented C64 country fiddle solo.",
    }, llr_lead, llr_accomp, llr_bass))

    # =======================================================================
    # 9. BOLERO OF FIRE — 6581 DEATH MOUNTAIN FINALE (2-STAGE CLASSICAL -> DEMOSCENE)
    # =======================================================================
    div, trks = parse_midi_file(os.path.join(midi_dir, "Bolero Of Fire_edited.mid"))
    # Include BOTH Trk 1 (Spanish Lyre) AND Trk 2 (Ocarina echo phrase at beats 6..12!),
    # plus smooth D-Major Picardy Third harp glissando resolving to warm F#5 (78) at beats 32.5..35.8!
    bof_t1 = []
    for sb, eb, p in extract_spans(trks, div, 1):
        if sb >= 36.0:
            continue
        while p > 86:
            p -= 12
        bof_t1.append((sb, eb, p))
    bof_t1.append((32.5, 35.6, 78))  # Glorious sustained F#5 over the D-Major Picardy Third chord!
    bof_t2 = [s for s in extract_spans(trks, div, 2) if s[0] < 12.0]  # Iconic Ocarina answer at beats 6..10.5!
    bof_l1 = bof_t1 + bof_t2

    # Accompaniment: gentle plucked open-fifth strings in bars 0..2 + exact Trk 4 & Trk 5 classical strings + Picardy D-Major!
    bof_early_chords = [
        (0.0, 1.5, 50), (0.0, 1.5, 57), (2.0, 3.5, 50), (2.0, 3.5, 57),
        (4.0, 5.5, 53), (4.0, 5.5, 57), (6.0, 7.5, 50), (6.0, 7.5, 57),
        (8.0, 9.5, 50), (8.0, 9.5, 57), (10.0, 11.5, 53), (10.0, 11.5, 57),
    ]
    bof_c1 = (
        bof_early_chords
        + [s for s in extract_spans(trks, div, 4) if s[0] < 36.0]
        + [s for s in extract_spans(trks, div, 5) if s[0] < 36.0]
    )
    bof_b1 = [s for s in shift_and_clip_spans(extract_spans(trks, div, 6), max_pitch=52) if s[0] < 30.0] + [
        (29.92, 35.9, 38),  # Deep D2 pedal root anchoring the D-Major Picardy Third resolution!
    ]

    # Stage 2 (beats 36..72): Heroic Death Mountain Demoscene Climax (octave-lifted lyre, zero out-of-tune pitch glitches!)
    bof_l2 = [
        (sb + 36.0, eb + 36.0, (p + 12) if p <= 70 else p)
        for (sb, eb, p) in bof_l1
    ]
    bof_c2 = [(sb + 36.0, eb + 36.0, p) for (sb, eb, p) in bof_c1]
    bof_b2 = [(sb + 36.0, eb + 36.0, p) for (sb, eb, p) in bof_b1]

    bof_lead = build_lead_timeline(bof_l1 + bof_l2)

    results.append(compile_c64_remix({
        "id": "bolero_of_fire",
        "num": "09",
        "title": "Bolero of Fire (Death Mountain 6581)",
        "oot_source": "Bolero of Fire",
        "subtitle": "Lyre & Ocarina Call-Response -> Heroic Demoscene Finale",
        "model": "6581",
        "bpm": 118.0,
        "time_sig": "4/4",
        "total_beats": 72.0,
        "loop_beat": 0.0,
        "drum_style": "bolero_march",
        "drum_start_beat": 0.0,
        "drum_sub_step": 0.25,
        "bass_octave_groove": "sixteenths_overdrive",
        "bass_extend": 1.85,
        "v1_boost_from": 36.0,
        "v1_attack_wf": 0x51,
        "v1_wf": 0x41,
        "v1_ad": 0x07,
        "v1_sr": 0xC6,
        "v1_boost_attack_wf": 0x21,
        "v1_boost_wf": 0x41,
        "v1_boost_ad": 0x06,
        "v1_boost_sr": 0xE7,
        "v1_pw_range": (0x0380, 0x0A80),
        "v2_wf": 0x20,
        "v2_ad": 0x06,
        "v2_sr": 0x56,
        "v2_arp_speed": 1,
        "v2_min_pitch": 48,
        "v2_max_pitch": 76,
        "v3_bass_wf": 0x21,
        "v3_ad": 0x05,
        "v3_sr": 0xA6,
        "filter_style": "overdrive_climb",
        "filter_res_route": 0x62,
        "filter_mode_vol": 0x1F,
        "techniques": ["Lyre & Ocarina Call-Response", "Bolero Snare Ruff", "D-Major Picardy Resolution", "16th Octave Synth-Bass"],
        "description": "Two-stage finale! Stage 1 pairs the classical Spanish lyre and high Ocarina answer over Ravel Bolero snare ruffs, resolving to the glorious D-Major Picardy Third; Stage 2 ignites into driving 16th-octave C64 bass and soaring lead.",
    }, bof_lead, bof_c1 + bof_c2, bof_b1 + bof_b2))

    return results
