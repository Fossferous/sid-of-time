"""
Complete 82-Track Ocarina of Time -> Commodore 64 MOS 6581/8580 SID Compiler & Auto-Orchestrator.

Combines our 9 hand-tuned V2 flagship remixes (`remix_arranger.build_all_9_tracks`) with a
piecewise-tempo-map-exact, clash-free 3-voice C64 SID auto-orchestrator for the remaining
73 official OST tracks extracted directly from the N64 ROM sequences.
"""

import math
import os
from sid_chip import PAL_FPS, midi_to_sid_freq
from remix_arranger import (
    parse_midi_file,
    clamp_bass_register,
    fold_pitch_range,
    build_all_9_tracks,
)
from ost_catalog import OST_82_CATALOG


# ---------------------------------------------------------------------------
# Sound Design Profiles for the 82-Track C64 SID OST
# ---------------------------------------------------------------------------

SID_PROFILES: dict[str, dict] = {
    "heroic_brass_6581": {
        "v1_attack_wf": 0x21, "v1_wf": 0x41, "v1_ad": 0x08, "v1_sr": 0xE7,
        "v1_pw_range": (0x0380, 0x0A80), "v1_pwm_speed": 0.065, "vib_depth": 0.18,
        "legato_glide": False,
        "v2_wf": 0x40, "v2_ad": 0x06, "v2_sr": 0x56, "v2_arp_speed": 1,
        "v2_min_pitch": 48, "v2_max_pitch": 74,
        "v3_bass_wf": 0x21, "v3_ad": 0x05, "v3_sr": 0xA6, "bass_min": 36, "bass_max": 49,
        "filter_style": "sunrise_sweep", "filter_res_route": 0x52, "filter_mode_vol": 0x1F,
        "techniques": ["6581 Saw->PWM Brass", "50Hz Heroic Chord Arps", "1-Frame Hard-Restart", "N64 March Percussion"],
    },
    "pastoral_woodwind_8580": {
        "v1_attack_wf": 0x51, "v1_wf": 0x41, "v1_ad": 0x08, "v1_sr": 0xE7,
        "v1_pw_range": (0x0480, 0x0B00), "v1_pwm_speed": 0.055, "vib_depth": 0.16,
        "legato_glide": True,
        "v2_wf": 0x40, "v2_ad": 0x06, "v2_sr": 0x56, "v2_arp_speed": 2,
        "v2_min_pitch": 48, "v2_max_pitch": 75,
        "v3_bass_wf": 0x41, "v3_ad": 0x06, "v3_sr": 0x96, "bass_min": 36, "bass_max": 50,
        "filter_style": "crystal_silk", "filter_res_route": 0x42, "filter_mode_vol": 0x1F,
        "techniques": ["8580 $51 Flute Breath", "Silky Filtered Harp", "Portamento Woodwind", "Warm Pulse Bass"],
    },
    "rustic_folk_6581": {
        "v1_attack_wf": 0x21, "v1_wf": 0x41, "v1_ad": 0x06, "v1_sr": 0xE6,
        "v1_pw_range": (0x0380, 0x0A00), "v1_pwm_speed": 0.070, "vib_depth": 0.17,
        "legato_glide": False,
        "v2_wf": 0x40, "v2_ad": 0x05, "v2_sr": 0x45, "v2_arp_speed": 1,
        "v2_min_pitch": 48, "v2_max_pitch": 73,
        "v3_bass_wf": 0x21, "v3_ad": 0x04, "v3_sr": 0xA5, "bass_min": 36, "bass_max": 49,
        "filter_style": "flamenco_bite", "filter_res_route": 0x52, "filter_mode_vol": 0x1F,
        "techniques": ["Plucked C64 Guitar/Banjo", "Snappy Folk PWM Lead", "Walking Sawtooth Bass", "Crisp Snare/Brush"],
    },
    "ocarina_pedestal_8580": {
        "v1_attack_wf": 0x51, "v1_wf": 0x41, "v1_ad": 0x18, "v1_sr": 0xE8,
        "v1_pw_range": (0x0500, 0x0B00), "v1_pwm_speed": 0.045, "vib_depth": 0.15,
        "legato_glide": True,
        "v2_wf": 0x40, "v2_ad": 0x18, "v2_sr": 0x47, "v2_arp_speed": 2,
        "v2_min_pitch": 48, "v2_max_pitch": 76,
        "v3_bass_wf": 0x41, "v3_ad": 0x08, "v3_sr": 0x97, "bass_min": 36, "bass_max": 50,
        "filter_style": "canyon_echo", "filter_res_route": 0x42, "filter_mode_vol": 0x1F,
        "techniques": ["Pure 8580 $51 Ocarina", "180ms Filtered SID Echo", "Smooth Legato Glide", "Delayed Vibrato"],
    },
    "sacred_warp_duet_8580": {
        "v1_attack_wf": 0x51, "v1_wf": 0x41, "v1_ad": 0x09, "v1_sr": 0xE8,
        "v1_pw_range": (0x0480, 0x0B00), "v1_pwm_speed": 0.050, "vib_depth": 0.16,
        "legato_glide": True,
        "v2_wf": 0x40, "v2_ad": 0x07, "v2_sr": 0x57, "v2_arp_speed": 2,
        "v2_min_pitch": 48, "v2_max_pitch": 76,
        "v3_bass_wf": 0x41, "v3_ad": 0x08, "v3_sr": 0x97, "bass_min": 38, "bass_max": 50,
        "filter_style": "crystal_silk", "filter_res_route": 0x42, "filter_mode_vol": 0x1F,
        "techniques": ["Sheikah Lyre & Ocarina", "Crystal 8580 Harp Rolls", "Sacred Pedal Bass", "Velvet Low-Pass Silk"],
    },
    "mystic_dungeon_6581": {
        "v1_attack_wf": None, "v1_wf": 0x41, "v1_ad": 0x19, "v1_sr": 0xD8,
        "v1_pw_range": (0x0280, 0x0800), "v1_pwm_speed": 0.042, "vib_depth": 0.20,
        "legato_glide": True,
        "v2_wf": 0x20, "v2_ad": 0x08, "v2_sr": 0x57, "v2_arp_speed": 2,
        "v2_min_pitch": 46, "v2_max_pitch": 73,
        "v3_bass_wf": 0x41, "v3_ad": 0x08, "v3_sr": 0xA7, "bass_min": 35, "bass_max": 48,
        "filter_style": "dungeon_crawl", "filter_res_route": 0x62, "filter_mode_vol": 0x1F,
        "techniques": ["Hollow Narrow-PWM Lead", "Resonant 6581 Filter Sweep", "Cavernous Sub-Drone", "Ritual Dungeon Perc"],
    },
    "pipe_organ_cathedral_6581": {
        "v1_attack_wf": 0x21, "v1_wf": 0x41, "v1_ad": 0x09, "v1_sr": 0xE8,
        "v1_pw_range": (0x0380, 0x0980), "v1_pwm_speed": 0.055, "vib_depth": 0.14,
        "legato_glide": False,
        "v2_wf": 0x20, "v2_ad": 0x07, "v2_sr": 0x67, "v2_arp_speed": 1,
        "v2_min_pitch": 46, "v2_max_pitch": 74,
        "v3_bass_wf": 0x21, "v3_ad": 0x06, "v3_sr": 0xB7, "bass_min": 35, "bass_max": 48,
        "filter_style": "overdrive_climb", "filter_res_route": 0x62, "filter_mode_vol": 0x1F,
        "techniques": ["6581 Gothic Pipe Organ", "Filtered Sawtooth Ranks", "16-Foot Pedal Bass", "Cathedral Filter Climb"],
    },
    "battle_overdrive_6581": {
        "v1_attack_wf": 0x21, "v1_wf": 0x41, "v1_ad": 0x05, "v1_sr": 0xE6,
        "v1_pw_range": (0x0300, 0x0A80), "v1_pwm_speed": 0.085, "vib_depth": 0.20,
        "legato_glide": False,
        "v2_wf": 0x20, "v2_ad": 0x04, "v2_sr": 0x55, "v2_arp_speed": 1,
        "v2_min_pitch": 48, "v2_max_pitch": 74,
        "v3_bass_wf": 0x21, "v3_ad": 0x04, "v3_sr": 0xA6, "bass_min": 36, "bass_max": 49,
        "filter_style": "flamenco_bite", "filter_res_route": 0x62, "filter_mode_vol": 0x1F,
        "techniques": ["Hubbard Saw->PWM Brass", "50Hz Combat Ostinato Arps", "Driving Sawtooth Bass", "Timpani & Snare Multiplex"],
    },
    "fanfare_jingle": {
        "v1_attack_wf": 0x21, "v1_wf": 0x41, "v1_ad": 0x05, "v1_sr": 0xE7,
        "v1_pw_range": (0x0400, 0x0A80), "v1_pwm_speed": 0.070, "vib_depth": 0.15,
        "legato_glide": False,
        "v2_wf": 0x40, "v2_ad": 0x05, "v2_sr": 0x66, "v2_arp_speed": 1,
        "v2_min_pitch": 48, "v2_max_pitch": 76,
        "v3_bass_wf": 0x21, "v3_ad": 0x05, "v3_sr": 0xA6, "bass_min": 36, "bass_max": 50,
        "filter_style": "steady_warm", "filter_res_route": 0x42, "filter_mode_vol": 0x1F,
        "techniques": ["Crisp Fanfare Brass/Chime", "50Hz Triumph Triad Arps", "Harmonic Root Pedal", "Exact N64 Tempo Curve"],
    },
}


# ---------------------------------------------------------------------------
# Piecewise MIDI Tempo-Map Parser -> Exact Real-Time Seconds
# ---------------------------------------------------------------------------

def extract_timed_midi_segment(
    path: str,
    clip_start_s: float = 0.0,
    clip_end_s: float = 9999.0,
) -> tuple[list[tuple[float, float, int, int]], list[tuple[float, int]], float, int]:
    """
    Parse a MIDI file using its exact `FF 51 03` piecewise tempo map.
    Returns (melodic_spans, drum_hits, seg_duration, display_bpm).
    """
    div, tracks = parse_midi_file(path)

    raw_tempos: list[tuple[int, int]] = []
    max_tick = 0
    for evs in tracks:
        for ev in evs:
            if ev[0] > max_tick:
                max_tick = ev[0]
            if ev[1] == "meta" and ev[2] == 0x51 and len(ev[3]) == 3:
                us = (ev[3][0] << 16) | (ev[3][1] << 8) | ev[3][2]
                if us > 0:
                    raw_tempos.append((ev[0], us))

    raw_tempos.sort(key=lambda x: x[0])
    tempos_dedup: list[tuple[int, int]] = []
    for tk, us in raw_tempos:
        if tempos_dedup and tempos_dedup[-1][0] == tk:
            tempos_dedup[-1] = (tk, us)
        else:
            tempos_dedup.append((tk, us))
    if not tempos_dedup or tempos_dedup[0][0] > 0:
        init_us = tempos_dedup[0][1] if tempos_dedup else 500_000
        tempos_dedup.insert(0, (0, init_us))

    pw_table: list[tuple[int, float, int]] = []
    acc_sec = 0.0
    for i, (tk, us) in enumerate(tempos_dedup):
        if i > 0:
            prev_tk, _, prev_us = pw_table[-1]
            acc_sec += ((tk - prev_tk) / float(div)) * (prev_us / 1_000_000.0)
        pw_table.append((tk, acc_sec, us))

    def tick_to_sec(tick: int) -> float:
        lo, hi = 0, len(pw_table) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if pw_table[mid][0] <= tick:
                lo = mid
            else:
                hi = mid - 1
        tk0, sec0, us0 = pw_table[lo]
        return sec0 + ((tick - tk0) / float(div)) * (us0 / 1_000_000.0)

    total_raw_sec = tick_to_sec(max_tick)

    weighted_us = 0.0
    total_w = 0.0
    for i, (_tk0, sec0, us0) in enumerate(pw_table):
        sec1 = pw_table[i + 1][1] if i + 1 < len(pw_table) else total_raw_sec
        w = max(0.0, sec1 - sec0)
        weighted_us += us0 * w
        total_w += w
    avg_us = (weighted_us / total_w) if total_w > 0 else pw_table[0][2]
    display_bpm = int(round(60_000_000.0 / max(1.0, avg_us)))

    melodic_spans: list[tuple[float, float, int, int]] = []
    drum_hits: list[tuple[float, int]] = []

    for evs in tracks:
        by_ch: dict[int, list[tuple]] = {}
        for e in evs:
            if e[1] in (0x80, 0x90):
                by_ch.setdefault(e[2], []).append(e)

        for ch, cevs in by_ch.items():
            has_pos_vel = any(e[1] == 0x90 and e[4] > 0 for e in cevs)
            if ch == 9:
                for tick, hi, _c, pitch, vel in cevs:
                    if (has_pos_vel and hi == 0x90 and vel > 0) or (not has_pos_vel and hi == 0x90):
                        ts = tick_to_sec(tick)
                        if clip_start_s <= ts < clip_end_s:
                            drum_hits.append((ts - clip_start_s, pitch))
                continue

            active: dict[int, float] = {}
            if has_pos_vel:
                for tick, hi, _c, pitch, vel in cevs:
                    ts = tick_to_sec(tick)
                    if hi == 0x90 and vel > 0:
                        if pitch in active:
                            s0 = active.pop(pitch)
                            if ts > s0 + 0.018:
                                melodic_spans.append((s0, ts, pitch, ch))
                        active[pitch] = ts
                    else:
                        if pitch in active:
                            s0 = active.pop(pitch)
                            if ts > s0 + 0.018:
                                melodic_spans.append((s0, ts, pitch, ch))
            else:
                for tick, _hi, _c, pitch, _vel in cevs:
                    ts = tick_to_sec(tick)
                    if pitch in active:
                        s0 = active.pop(pitch)
                        if ts > s0 + 0.018:
                            melodic_spans.append((s0, ts, pitch, ch))
                    else:
                        active[pitch] = ts
            for pitch, s0 in active.items():
                if total_raw_sec > s0 + 0.018:
                    melodic_spans.append((s0, total_raw_sec, pitch, ch))

    actual_end = min(total_raw_sec, clip_end_s)
    seg_dur = max(0.2, actual_end - clip_start_s)

    clipped_mel: list[tuple[float, float, int, int]] = []
    for s0, s1, p, ch in melodic_spans:
        if s1 <= clip_start_s + 0.01 or s0 >= actual_end - 0.01:
            continue
        cs0 = max(0.0, s0 - clip_start_s)
        cs1 = min(seg_dur, s1 - clip_start_s)
        if cs1 - cs0 >= 0.018:
            clipped_mel.append((cs0, cs1, p, ch))

    return clipped_mel, drum_hits, seg_dur, display_bpm


# ---------------------------------------------------------------------------
# Smart 3-Voice C64 Auto-Orchestrator (Lead + Clash-Free Accomp + Bass/Perc)
# ---------------------------------------------------------------------------

def map_gm_drum_to_sid(pitch: int) -> int:
    if pitch in (35, 36, 41, 43, 45):
        return 1  # Warm Tonal C64 Kick
    if pitch in (37, 38, 39, 40, 60, 61, 62, 65, 66):
        return 2  # Tucked C64 Snare / Rim / Clap
    if pitch in (47, 48, 50, 63, 64, 67, 68):
        return 4  # Soft Pure-Triangle Tom / Timpani
    return 3      # Whisper Brushed Hi-Hat / Cymbal / Shaker


def orchestrate_and_render_ost_entry(entry: dict, ost_midi_dir: str) -> dict:
    profile_name = entry["profile"]
    prof = SID_PROFILES[profile_name]

    all_mel: list[tuple[float, float, int, int]] = []
    all_drums: list[tuple[float, int]] = []
    cur_offset = 0.0
    bpms = []

    for fn, s_start, s_end in entry["sources"]:
        path = os.path.join(ost_midi_dir, fn)
        mel, drm, seg_dur, bpm = extract_timed_midi_segment(path, s_start, s_end)
        for s0, s1, p, ch in mel:
            all_mel.append((s0 + cur_offset, s1 + cur_offset, p, ch))
        for ds, dp in drm:
            all_drums.append((ds + cur_offset, dp))
        cur_offset += seg_dur
        bpms.append(bpm)

    repeat_count = entry.get("repeat_count", 1)
    if repeat_count > 1 and cur_offset > 0.5:
        base_mel = list(all_mel)
        base_drm = list(all_drums)
        single_dur = cur_offset
        for r in range(1, repeat_count):
            off = r * single_dur
            for s0, s1, p, ch in base_mel:
                all_mel.append((s0 + off, s1 + off, p, ch))
            for ds, dp in base_drm:
                all_drums.append((ds + off, dp))
        cur_offset = single_dur * repeat_count

    last_note_end = max((s1 for _, s1, _, _ in all_mel), default=cur_offset)
    if cur_offset < 25.0:
        total_sec = min(cur_offset + 0.25, last_note_end + 0.30)
    else:
        total_sec = min(cur_offset, last_note_end + 0.15)
    total_sec = max(1.5, total_sec)

    fps = PAL_FPS
    total_frames = max(30, int(round(total_sec * fps)))
    loop_sec = entry.get("loop_sec", 0.0)
    loop_frame = max(0, min(total_frames - 1, int(round(loop_sec * fps))))
    display_bpm = bpms[0] if bpms else 120

    # Deduplicate identical (f0, f1, pitch) spans across unison-doubled MIDI channels
    dedup_map: dict[tuple[int, int, int], int] = {}
    for s0, s1, p, ch in sorted(all_mel, key=lambda x: x[3]):
        f0 = max(0, int(round(s0 * fps)))
        f1 = min(total_frames, int(round(s1 * fps)))
        if f1 > f0:
            key = (f0, f1, p)
            if key not in dedup_map:
                dedup_map[key] = ch

    by_ch: dict[int, list[tuple[int, int, int]]] = {}
    all_fspans: list[tuple[int, int, int, int]] = []
    for (f0, f1, p), ch in dedup_map.items():
        by_ch.setdefault(ch, []).append((f0, f1, p))
        all_fspans.append((f0, f1, p, ch))
    for ch in by_ch:
        by_ch[ch].sort(key=lambda x: (x[0], -x[2]))
    all_fspans.sort(key=lambda x: (x[0], -x[2]))

    # Analyze each channel's musical role
    ch_stats: dict[int, dict] = {}
    for ch, sps in by_ch.items():
        pitches = [p for _, _, p in sps]
        sorted_p = sorted(pitches)
        med_p = sorted_p[len(sorted_p) // 2]
        uniq_p = len(set(pitches))

        # Union frame coverage + polyphony ratio
        intervals = sorted((f0, f1) for f0, f1, _ in sps)
        cov_frames = 0
        cur_end = -1
        for f0, f1 in intervals:
            if f1 > cur_end:
                cov_frames += f1 - max(f0, cur_end)
                cur_end = f1

        overlaps = 0
        for i, (f0, f1, _p) in enumerate(sps):
            if i + 1 < len(sps):
                nf0, nf1, _np = sps[i + 1]
                ov = min(f1, nf1) - max(f0, nf0)
                if ov > 0.45 * min(max(1, f1 - f0), max(1, nf1 - nf0)):
                    overlaps += 1
        poly_ratio = overlaps / float(max(1, len(sps)))

        trill_hits = 0
        if len(pitches) >= 8:
            for i in range(3, len(pitches)):
                if len(set(pitches[i - 3:i + 1])) <= 2:
                    trill_hits += 1
            trill_ratio = trill_hits / float(len(pitches) - 3)
        else:
            trill_ratio = 0.0

        ch_stats[ch] = {
            "n": len(sps),
            "med_p": med_p,
            "max_p": sorted_p[-1],
            "uniq_p": uniq_p,
            "poly_ratio": poly_ratio,
            "trill_ratio": trill_ratio,
            "coverage": cov_frames / float(max(1, total_frames)),
        }

    is_solo_monophonic = (
        len(by_ch) == 1
        and next(iter(ch_stats.values()))["poly_ratio"] < 0.08
        and len(all_drums) == 0
    )

    # -----------------------------------------------------------------------
    # 1. Build Voice 1 Lead Frame Timeline (with Chord-Top & Gap Skyline Fill!)
    # -----------------------------------------------------------------------
    max_cov = max((st["coverage"] for st in ch_stats.values()), default=0.0)
    min_req_cov = 0.16 if max_cov >= 0.25 else 0.02

    lead_candidates = []
    for ch, st in ch_stats.items():
        if (
            st["med_p"] >= 53
            and st["coverage"] >= min_req_cov
            and st["poly_ratio"] <= 0.72
            and (st["uniq_p"] >= 3 or len(by_ch) == 1)
            and (st["trill_ratio"] < 0.72 or len(by_ch) == 1)
        ):
            score = (
                st["coverage"] * 48.0
                + min(st["uniq_p"], 16) * 2.2
                + (1.0 - st["poly_ratio"]) * 20.0
                + (10.0 if 58 <= st["med_p"] <= 83 else 0.0)
                + (5.0 if ch in (0, 1, 5, 6, 10, 14) else 0.0)
            )
            lead_candidates.append((score, ch))
    lead_candidates.sort(reverse=True)

    def fold_lead_pitch(p: int) -> int:
        while p >= 86:
            p -= 12
        while p < 52 and not is_solo_monophonic and profile_name != "mystic_dungeon_6581":
            p += 12
        return p

    # Track per-frame raw Voice 1 assignment: (raw_pitch, ch, onset_frame)
    v1_frame_raw: list[tuple[int, int, int] | None] = [None] * total_frames

    for rank_idx, (_sc, ch) in enumerate(lead_candidates):
        # Extract monophonic top contour of this candidate channel
        ch_top: list[tuple[int, int] | None] = [None] * total_frames
        for f0, f1, p in by_ch[ch]:
            for fi in range(f0, f1):
                cur = ch_top[fi]
                if cur is None or p > cur[0]:
                    ch_top[fi] = (p, f0)
        if rank_idx == 0:
            for fi in range(total_frames):
                if ch_top[fi] is not None:
                    v1_frame_raw[fi] = (ch_top[fi][0], ch, ch_top[fi][1])
        else:
            # Fill contiguous gaps >= 8 frames where Voice 1 is currently silent
            fi = 0
            while fi < total_frames:
                if v1_frame_raw[fi] is not None or ch_top[fi] is None:
                    fi += 1
                    continue
                fj = fi
                while fj < total_frames and v1_frame_raw[fj] is None:
                    fj += 1
                if fj - fi >= 8:
                    for fk in range(fi + 1, max(fi + 1, fj - 1)):
                        if ch_top[fk] is not None:
                            v1_frame_raw[fk] = (ch_top[fk][0], ch, ch_top[fk][1])
                fi = fj

    # Skyline fallback for any remaining silent sections >= 12 frames (or full stacked-pad/organ tracks!)
    click_or_trill_chs = {
        ch for ch, st in ch_stats.items()
        if (st["uniq_p"] <= 2 and st["n"] >= 25 and len(by_ch) >= 2)
    }
    sky_top: list[tuple[int, int, int] | None] = [None] * total_frames
    for f0, f1, p, ch in all_fspans:
        if ch in click_or_trill_chs:
            continue
        if p < 50 and any(st["max_p"] >= 55 for st in ch_stats.values()):
            continue
        for fi in range(f0, f1):
            cur = sky_top[fi]
            if cur is None or p > cur[0]:
                sky_top[fi] = (p, ch, f0)

    fi = 0
    while fi < total_frames:
        if v1_frame_raw[fi] is not None:
            fi += 1
            continue
        fj = fi
        while fj < total_frames and v1_frame_raw[fj] is None:
            fj += 1
        if fj - fi >= 12 or not lead_candidates:
            pad = 0 if not lead_candidates else 2
            for fk in range(fi + pad, max(fi + pad, fj - pad)):
                if sky_top[fk] is not None:
                    v1_frame_raw[fk] = sky_top[fk]
        fi = fj

    # Consolidate `v1_frame_raw` into discrete `lead_evs`: {f0, f1, pitch, raw_p}
    lead_evs: list[dict] = []
    fi = 0
    while fi < total_frames:
        cell = v1_frame_raw[fi]
        if cell is None:
            fi += 1
            continue
        rp0, ch0, on0 = cell
        fj = fi + 1
        while fj < total_frames and v1_frame_raw[fj] is not None:
            rp1, _ch1, on1 = v1_frame_raw[fj]
            if rp1 != rp0 or (on1 != on0 and on1 == fj):
                break
            fj += 1
        if fj - fi >= 1:
            lead_evs.append({"f0": fi, "f1": fj, "pitch": fold_lead_pitch(rp0), "raw_p": rp0, "ch": ch0})
        fi = fj

    lead_by_frame: list[tuple[dict | None, int]] = [(None, 0)] * total_frames
    for ev in lead_evs:
        for fk in range(ev["f0"], ev["f1"]):
            lead_by_frame[fk] = (ev, fk - ev["f0"])

    # Disable slow portamento glide if melody has rapid fluttering notes (< 13 frames avg)
    avg_lead_frames = (sum(e["f1"] - e["f0"] for e in lead_evs) / float(len(lead_evs))) if lead_evs else 25.0
    use_legato_glide = prof["legato_glide"] and (avg_lead_frames >= 13.0 or is_solo_monophonic)

    # -----------------------------------------------------------------------
    # 2. Build Voice 3 Bass Frame Timeline (Frame-Exact Lowest Root Extraction!)
    # -----------------------------------------------------------------------
    bass_min = prof["bass_min"]
    bass_max = prof["bass_max"]
    bass_by_frame: list[tuple[int | None, bool]] = [(None, False)] * total_frames
    v3_raw_pitch_at_f: list[int | None] = [None] * total_frames

    if not is_solo_monophonic:
        bass_chs = {
            ch for ch, st in ch_stats.items()
            if st["med_p"] <= 52 and st["poly_ratio"] <= 0.48 and len(by_ch) > 1
        }
        low_at_f: list[int | None] = [None] * total_frames
        onset_at_f: list[bool] = [False] * total_frames

        # Priority 1: Dedicated bass channels
        for ch in bass_chs:
            for f0, f1, p in by_ch[ch]:
                for fk in range(f0, f1):
                    v1_ev, _ = lead_by_frame[fk]
                    if v1_ev is not None and v1_ev["raw_p"] == p and v1_ev["ch"] == ch:
                        continue
                    if low_at_f[fk] is None or p < low_at_f[fk]:
                        low_at_f[fk] = p
                        if fk == f0:
                            onset_at_f[fk] = True

        # Priority 2: Lowest sounding non-V1 harmony/root note <= 64 whenever dedicated bass is silent
        # (ensures harp/chamber tracks like Legend of Hyrule, Zora's Domain & Chamber of Sages have warm bass!)
        non_v1_at_f: list[list[tuple[int, int]]] = [[] for _ in range(total_frames)]
        for f0, f1, p, ch in all_fspans:
            if ch in bass_chs or ch in click_or_trill_chs:
                continue
            for fk in range(f0, f1):
                v1_ev, _ = lead_by_frame[fk]
                if v1_ev is not None and v1_ev["raw_p"] == p:
                    continue
                non_v1_at_f[fk].append((p, f0))

        for fk in range(total_frames):
            if low_at_f[fk] is None and non_v1_at_f[fk]:
                lowest_p, lowest_f0 = min(non_v1_at_f[fk], key=lambda x: x[0])
                # Use as bass root if <= 56, OR if <= 65 and there is still another harmony note for Voice 2!
                distinct_ps = {x[0] for x in non_v1_at_f[fk]}
                if lowest_p <= 56 or (lowest_p <= 65 and len(distinct_ps) >= 2):
                    low_at_f[fk] = lowest_p
                    if fk == lowest_f0:
                        onset_at_f[fk] = True

        prev_bp = None
        for fk in range(total_frames):
            raw_bp = low_at_f[fk]
            if raw_bp is not None:
                v3_raw_pitch_at_f[fk] = raw_bp
                cbp = clamp_bass_register(raw_bp, bass_min, bass_max)
                is_new = onset_at_f[fk] or (cbp != prev_bp)
                bass_by_frame[fk] = (cbp, is_new)
                prev_bp = cbp
            else:
                prev_bp = None

    # -----------------------------------------------------------------------
    # 3. Build Clash-Free Voice 2 Filtered Polyphonic Accompaniment Timeline
    # -----------------------------------------------------------------------
    v2_min = prof["v2_min_pitch"]
    v2_max = prof["v2_max_pitch"]
    arp_spd = prof["v2_arp_speed"]

    v2_notes_at_f: list[list[int]] = [[] for _ in range(total_frames)]
    v2_onset_at_f: list[bool] = [False] * total_frames

    if is_solo_monophonic:
        echo_delay = 9
        for ev in lead_evs:
            ef0 = ev["f0"] + echo_delay
            ef1 = min(total_frames, ev["f1"] + echo_delay + 4)
            ep = fold_pitch_range(ev["pitch"], v2_min, v2_max)
            if ef0 < total_frames:
                v2_onset_at_f[ef0] = True
                for fk in range(ef0, ef1):
                    cur_v1, _ = lead_by_frame[fk]
                    if cur_v1 is not None:
                        if (abs(ep - cur_v1["pitch"]) % 12) in (1, 11):
                            break
                    v2_notes_at_f[fk] = [ep]
    else:
        click_chs = {
            ch for ch, st in ch_stats.items()
            if st["uniq_p"] == 1 and st["n"] >= 30 and len(by_ch) >= 3
        }
        bass_chs_strict = {
            ch for ch, st in ch_stats.items()
            if st["med_p"] <= 49 and st["poly_ratio"] <= 0.25 and len(by_ch) >= 3
        }

        for f0, f1, p, ch in all_fspans:
            if ch in click_chs or ch in bass_chs_strict:
                continue
            fp = fold_pitch_range(p, v2_min, v2_max)
            placed_first = False
            for fk in range(f0, f1):
                cur_v1, _ = lead_by_frame[fk]
                # Skip if this exact raw pitch is currently being played by Voice 1!
                if cur_v1 is not None and cur_v1["raw_p"] == p:
                    continue
                # Skip if this single low note is already Voice 3's bass note and p <= 52
                if p <= 52 and v3_raw_pitch_at_f[fk] == p:
                    continue

                use_p = fp
                if cur_v1 is not None:
                    lp = cur_v1["pitch"]
                    if use_p == lp:
                        continue
                    if (abs(use_p - lp) % 12) in (1, 11) and abs(use_p - lp) <= 14:
                        if use_p - 12 >= 45 and abs((use_p - 12) - lp) > 14:
                            use_p = use_p - 12
                        else:
                            continue

                bucket = v2_notes_at_f[fk]
                if use_p not in bucket:
                    bucket.append(use_p)
                    if not placed_first and fk == f0:
                        v2_onset_at_f[fk] = True
                    placed_first = True

        for fk in range(total_frames):
            if v2_notes_at_f[fk]:
                s_notes = sorted(v2_notes_at_f[fk])
                if len(s_notes) > 4:
                    s_notes = [s_notes[0], s_notes[1], s_notes[-2], s_notes[-1]]
                v2_notes_at_f[fk] = s_notes

    # -----------------------------------------------------------------------
    # 4. Schedule Musical N64 Channel 9 Percussion on Voice 3
    # -----------------------------------------------------------------------
    drum_at_frame = [0] * total_frames
    drum_tick = [0] * total_frames

    if all_drums and profile_name != "ocarina_pedestal_8580":
        is_short_cue = (total_sec < 18.0) or (profile_name in ("fanfare_jingle", "sacred_warp_duet_8580"))
        min_gap = 14 if is_short_cue else 6

        prio = {1: 4, 2: 4, 4: 2, 3: 1}
        raw_df: dict[int, int] = {}
        for ds, dp in all_drums:
            fi = max(0, min(total_frames - 3, int(round(ds * fps))))
            dt = map_gm_drum_to_sid(dp)
            if is_short_cue and dt == 3:
                continue
            if fi not in raw_df or prio[dt] > prio[raw_df[fi]]:
                raw_df[fi] = dt

        last_drum_f = -999
        for fi in sorted(raw_df.keys()):
            dt = raw_df[fi]
            req_gap = min_gap if dt in (1, 2) else max(5, min_gap - 1)
            if fi - last_drum_f < req_gap:
                if not (dt in (1, 2) and fi - last_drum_f >= 4 and drum_at_frame[fi] == 0):
                    continue
            dur_f = 3 if dt in (1, 2) else 2
            for k in range(dur_f):
                if fi + k < total_frames:
                    drum_at_frame[fi + k] = dt
                    drum_tick[fi + k] = k
            last_drum_f = fi

    # -----------------------------------------------------------------------
    # 5. Render All 50.125 Hz PAL SID Register Frames ($D400 - $D418)
    # -----------------------------------------------------------------------
    frames: list[list[tuple[int, int]]] = []
    cur_regs = [-1] * 25
    cur_lead_midi = 60.0
    prev_ev_obj = None
    v2_seg_age = 0
    prev_v2_notes: list[int] = []

    for fi in range(total_frames):
        fw: list[tuple[int, int]] = []

        def set_reg(r: int, v: int) -> None:
            v &= 0xFF
            if cur_regs[r] != v:
                cur_regs[r] = v
                fw.append((r, v))

        # --- VOICE 1 ($D400-$D406): Lead Melody ---
        ev, age = lead_by_frame[fi]
        next_ev, next_age = lead_by_frame[fi + 1] if fi + 1 < total_frames else (None, 0)
        hard_restart_v1 = (
            next_ev is not None
            and next_age == 0
            and next_ev is not ev
            and not use_legato_glide
        )

        if ev is not None:
            target_midi = float(ev["pitch"])
            if age == 0 and (prev_ev_obj is None or not use_legato_glide):
                cur_lead_midi = target_midi
            elif use_legato_glide and abs(target_midi - cur_lead_midi) <= 5.5:
                cur_lead_midi += (target_midi - cur_lead_midi) * 0.42
            else:
                cur_lead_midi = target_midi

            vib_semi = 0.0
            if age >= 10:
                q_fi = (fi // 2) * 2
                ramp = min(1.0, (age - 10) / 12.0)
                vib_semi = math.sin(q_fi * 0.62) * prof["vib_depth"] * ramp

            f1_val = midi_to_sid_freq(cur_lead_midi + vib_semi)
            set_reg(0, f1_val & 0xFF)
            set_reg(1, f1_val >> 8)

            if fi % 3 == 0 or age == 0:
                lfo = 0.5 + 0.5 * math.sin(fi * prof["v1_pwm_speed"])
                pw_min, pw_max = prof["v1_pw_range"]
                pw1 = int(pw_min + (pw_max - pw_min) * lfo) & 0x0F80
                set_reg(2, pw1 & 0xFF)
                set_reg(3, (pw1 >> 8) & 0x0F)

            set_reg(5, prof["v1_ad"])
            set_reg(6, prof["v1_sr"])

            if age == 0 and prof["v1_attack_wf"] is not None:
                wf1 = prof["v1_attack_wf"] | 0x01
            else:
                wf1 = prof["v1_wf"] | 0x01
            if hard_restart_v1:
                wf1 &= 0xFE

            set_reg(4, wf1)
            prev_ev_obj = ev
        else:
            base_wf = (cur_regs[4] & 0xFE) if cur_regs[4] > 0 else 0x40
            set_reg(4, base_wf)
            prev_ev_obj = None

        # --- VOICE 2 ($D407-$D40D): Filtered Polyphonic Accompaniment ---
        wf2_base = prof["v2_wf"] & 0xFE
        if fi % 6 == 0:
            lfo2 = 0.5 + 0.5 * math.cos(fi * 0.04)
            pw2 = int(0x0480 + 0x0600 * lfo2) & 0x0F80
            set_reg(9, pw2 & 0xFF)
            set_reg(10, (pw2 >> 8) & 0x0F)

        set_reg(12, prof["v2_ad"])
        set_reg(13, prof["v2_sr"])

        notes2 = v2_notes_at_f[fi]
        next_notes2 = v2_notes_at_f[fi + 1] if fi + 1 < total_frames else []
        next_v2_onset = (
            bool(next_notes2)
            and ((fi + 1 < total_frames and v2_onset_at_f[fi + 1]) or next_notes2 != notes2)
        )

        if notes2:
            if notes2 != prev_v2_notes or v2_onset_at_f[fi]:
                v2_seg_age = 0
            else:
                v2_seg_age += 1
            prev_v2_notes = notes2

            if len(notes2) == 1:
                v2_note = notes2[0]
            else:
                v2_note = notes2[(v2_seg_age // arp_spd) % len(notes2)]

            f2_val = midi_to_sid_freq(v2_note)
            set_reg(7, f2_val & 0xFF)
            set_reg(8, f2_val >> 8)
            set_reg(11, wf2_base if next_v2_onset else (wf2_base | 0x01))
        else:
            set_reg(11, wf2_base)
            prev_v2_notes = []
            v2_seg_age = 0

        # --- VOICE 3 ($D40E-$D414): Multiplexed Bass + Tonal C64 Percussion ---
        dtype = drum_at_frame[fi]
        dtick = drum_tick[fi]

        if dtype == 1:
            if dtick == 0:
                set_reg(19, 0x00); set_reg(20, 0xD6)
                set_reg(16, 0x00); set_reg(17, 0x08)
                fk = midi_to_sid_freq(48)
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x41)
            elif dtick == 1:
                set_reg(19, 0x00); set_reg(20, 0xB5)
                fk = midi_to_sid_freq(33)
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x51)
            else:
                set_reg(19, 0x00); set_reg(20, 0x94)
                fk = midi_to_sid_freq(29)
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x10)
        elif dtype == 2:
            if dtick == 0:
                set_reg(19, 0x00); set_reg(20, 0x74)
                set_reg(16, 0x00); set_reg(17, 0x06)
                fs = midi_to_sid_freq(54)
                set_reg(14, fs & 0xFF); set_reg(15, fs >> 8)
                set_reg(18, 0x41)
            elif dtick == 1:
                set_reg(19, 0x00); set_reg(20, 0x53)
                set_reg(14, 0x00); set_reg(15, 0x3E)
                set_reg(18, 0x81)
            else:
                set_reg(19, 0x00); set_reg(20, 0x42)
                set_reg(14, 0x00); set_reg(15, 0x2C)
                set_reg(18, 0x80)
        elif dtype == 3:
            if dtick == 0:
                set_reg(19, 0x00); set_reg(20, 0x22)
                set_reg(14, 0x00); set_reg(15, 0x6C)
                set_reg(18, 0x81)
            else:
                set_reg(18, 0x80)
        elif dtype == 4:
            if dtick == 0:
                set_reg(19, 0x01); set_reg(20, 0x85)
                fk = midi_to_sid_freq(38)
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x11)
            else:
                fk = midi_to_sid_freq(31)
                set_reg(14, fk & 0xFF); set_reg(15, fk >> 8)
                set_reg(18, 0x10)
        else:
            bp, _is_new = bass_by_frame[fi]
            next_bp, next_is_new = bass_by_frame[fi + 1] if fi + 1 < total_frames else (None, False)
            next_is_drum = (fi + 1 < total_frames and drum_at_frame[fi + 1] != 0)
            bass_wf = prof["v3_bass_wf"] | 0x01

            if bp is not None:
                hard_restart_v3 = (not next_is_drum) and (next_bp is not None) and next_is_new
                f3_val = midi_to_sid_freq(bp)
                set_reg(14, f3_val & 0xFF)
                set_reg(15, f3_val >> 8)
                set_reg(16, 0x80)
                set_reg(17, 0x05)
                set_reg(19, prof["v3_ad"])
                set_reg(20, prof["v3_sr"])
                set_reg(18, (bass_wf & 0xFE) if hard_restart_v3 else bass_wf)
            else:
                set_reg(18, (cur_regs[18] & 0xFE) if cur_regs[18] > 0 else 0x20)

        # --- GLOBAL ANALOG FILTER ($D415-$D418): Updated Every 3 Frames ---
        if fi % 3 == 0 or fi == 0:
            f_style = prof["filter_style"]
            sec_now = fi / fps
            if f_style == "sunrise_sweep":
                prog = min(1.0, sec_now / 18.0)
                fc = int(460 + 820 * prog + 130 * math.sin(fi * 0.022))
            elif f_style == "dungeon_crawl":
                fc = int(440 + 540 * (0.5 + 0.5 * math.sin(fi * 0.024)))
            elif f_style == "canyon_echo":
                fc = int(480 + 180 * (0.5 + 0.5 * math.sin(fi * 0.020)))
            elif f_style == "flamenco_bite":
                accent = 0.5 + 0.5 * math.cos(fi * 0.12)
                fc = int(800 + 420 * accent)
            elif f_style == "crystal_silk":
                fc = int(780 + 300 * (0.5 + 0.5 * math.sin(fi * 0.018)))
            elif f_style == "overdrive_climb":
                prog = min(1.0, sec_now / max(10.0, total_sec * 0.75))
                fc = int(640 + 820 * prog + 160 * math.sin(fi * 0.042))
            else:
                fc = int(860 + 220 * math.sin(fi * 0.024))

            fc = max(220, min(1880, fc))
            set_reg(21, fc & 0x07)
            set_reg(22, (fc >> 3) & 0xFF)
            set_reg(23, prof["filter_res_route"])
            set_reg(24, prof["filter_mode_vol"])

        frames.append(fw)

    num_str = f"{entry['ost_num']:02d}"
    chip_str = f"MOS {entry['model']}"
    desc = entry.get(
        "description",
        f"Official OST Track {num_str} ({entry['title']}) rendered on {chip_str} at 50.125 Hz PAL: "
        f"{entry['subtitle']}. Compiled directly from Koji Kondo's N64 sequence tempo map into 3-voice 6502 PSID v2.",
    )

    return {
        "id": entry["slug"],
        "num": num_str,
        "ost_num": entry["ost_num"],
        "title": entry["title"],
        "category": entry["category"],
        "oot_source": entry["title"],
        "subtitle": entry["subtitle"],
        "model": entry["model"],
        "bpm": float(display_bpm),
        "display_bpm": display_bpm,
        "time_sig": "4/4",
        "techniques": prof["techniques"],
        "description": desc,
        "frames": frames,
        "loop_frame": loop_frame,
        "total_frames": total_frames,
        "duration_s": round(total_frames / PAL_FPS, 1),
    }


def build_complete_82_ost(ref_midi_dir: str, ost_midi_dir: str) -> list[dict]:
    flagships = {t["id"]: t for t in build_all_9_tracks(ref_midi_dir)}
    all_tracks: list[dict] = []

    for entry in OST_82_CATALOG:
        num_str = f"{entry['ost_num']:02d}"
        if entry["profile"] == "v2_flagship":
            base = dict(flagships[entry["flagship_id"]])
            base["num"] = num_str
            base["ost_num"] = entry["ost_num"]
            base["id"] = entry["slug"]
            base["category"] = entry["category"]
            v2_flavor = base["title"]
            base["title"] = entry["title"]
            if v2_flavor != entry["title"] and "(" in v2_flavor:
                tag = v2_flavor[v2_flavor.find("("):]
                base["subtitle"] = f"{tag} — {base['subtitle']}"
            all_tracks.append(base)
        else:
            all_tracks.append(orchestrate_and_render_ost_entry(entry, ost_midi_dir))

    return all_tracks
