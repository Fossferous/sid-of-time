"""
Studio-Grade Register-Level MOS 6581 / 8580 SID Chip Synthesizer (Pure Python Stdlib).

Upgraded V2 Audio Engine:
  - PolyBLEP Band-Limited Variable Pulse & Sawtooth oscillators (eliminates digital Nyquist
    aliasing at 44.1/48 kHz so high notes sound as creamy and warm as a real 985 kHz SID!)
  - True 23-bit SID LFSR Noise generator (`bit22 ^ bit17`) clocked on bit-19 transitions
  - Hard Oscillator Sync ($02), Ring Modulation ($04), and combined waveforms ($30, $50, $60, $70)
  - Hardware-accurate MOS 6581/8580 ADSR rate tables
  - 2x-oversampled Chamberlin Two-Integrator Loop State-Variable Resonant Filter (LP, BP, HP)
  - Authentic C64 Motherboard Analog Output Stage (~12.5 kHz warm 1-pole capacitor roll-off)
"""

from array import array
import math
import wave

PAL_CLOCK = 985248.0
NTSC_CLOCK = 1022727.0
PAL_FPS = 50.124542
NTSC_FPS = 60.098814

ATTACK_TIMES = [
    0.002, 0.008, 0.016, 0.024, 0.038, 0.056, 0.068, 0.080,
    0.100, 0.250, 0.500, 0.800, 1.000, 3.000, 5.000, 8.000,
]
DECAY_RELEASE_TIMES = [
    0.006, 0.024, 0.048, 0.072, 0.114, 0.168, 0.204, 0.240,
    0.300, 0.750, 1.500, 2.400, 3.000, 9.000, 15.000, 24.000,
]


def midi_to_sid_freq(midi_note: float, clock: float = PAL_CLOCK) -> int:
    """Convert fractional MIDI note number to 16-bit SID frequency register ($0000-$FFFF)."""
    if midi_note <= 0:
        return 0
    hz = 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))
    val = int(round(hz * 16777216.0 / clock))
    return max(0, min(65535, val))


class SIDChip:
    """Sample-accurate, PolyBLEP band-limited MOS 6581 / 8580 SID synthesizer."""

    def __init__(self, sample_rate: int = 44100, model: str = "6581", clock: float = PAL_CLOCK):
        self.sample_rate = sample_rate
        self.model = model
        self.clock = clock
        self.clk_per_sample = clock / float(sample_rate)
        self.regs = [0] * 25
        self.voice_mask = [True, True, True]

        # Per-voice state
        self.phase = [0.0, 0.0, 0.0]
        self.lfsr = [0x7FFFF8, 0x7FFFF8, 0x7FFFF8]
        self.noise_out = [0.0, 0.0, 0.0]
        self.prev_bit19 = [0, 0, 0]
        self.env_level = [0.0, 0.0, 0.0]
        self.env_state = [0, 0, 0]
        self.prev_gate = [0, 0, 0]

        self.att_step = [1.0 / max(1.0, t * sample_rate) for t in ATTACK_TIMES]
        self.dec_mul = [math.exp(-4.2 / max(1.0, t * sample_rate)) for t in DECAY_RELEASE_TIMES]

        # Filter & analog output stage state
        self.lp = 0.0
        self.bp = 0.0
        self.out_lp = 0.0
        self.dc_x = 0.0
        self.dc_y = 0.0

        # C64 motherboard external RC output low-pass coefficient (~12.5 kHz)
        rc_cut = min(12500.0, sample_rate * 0.42)
        self.out_lp_alpha = 1.0 - math.exp(-2.0 * math.pi * rc_cut / sample_rate)

        # Subtle C64 studio room air: 2-tap prime early reflections (~23ms & ~39ms) with 3.5kHz LP damping
        self.tap1_delay = max(1, int(0.023 * sample_rate))
        self.echo_len = max(self.tap1_delay + 2, int(0.039 * sample_rate))
        self.echo_buf = [0.0] * self.echo_len
        self.echo_pos = 0
        self.echo_lp = 0.0
        self.enable_room_air = True

    def write_reg(self, reg: int, val: int) -> None:
        if 0 <= reg < 25:
            self.regs[reg] = val & 0xFF
            if reg in (4, 11, 18):
                v = reg // 7
                gate = val & 0x01
                if gate and not self.prev_gate[v]:
                    self.env_state[v] = 1
                elif not gate and self.prev_gate[v]:
                    self.env_state[v] = 0
                self.prev_gate[v] = gate
                if val & 0x08:
                    self.phase[v] = 0.0
                    self.lfsr[v] = 0x7FFFF8

    @staticmethod
    def _eval_voice_blep(ctrl: int, phn: float, dt: float, ip_self: int, ip_mod: int, pw: float, n_out: float) -> float:
        wf = ctrl & 0xF0
        if not wf:
            return 0.0

        s = 0.0
        acc = 1.0
        active = False

        if wf & 0x10:
            if ctrl & 0x04:
                msb = ((ip_self ^ ip_mod) >> 23) & 1
                tri = (2.0 * ((phn * 2.0) % 1.0) - 1.0) * (1.0 if msb else -1.0)
            else:
                ramp = (phn * 2.0) if phn < 0.5 else (2.0 - phn * 2.0)
                tri = ramp * 2.0 - 1.0
            s = tri
            acc = (tri + 1.0) * 0.5
            active = True

        if wf & 0x20:
            saw = 2.0 * phn - 1.0
            if dt > 1e-9:
                if phn < dt:
                    x = phn / dt
                    saw -= (x + x - x * x - 1.0)
                elif phn > 1.0 - dt:
                    x = (phn - 1.0) / dt
                    saw -= (x * x + x + x + 1.0)
            if active:
                acc *= max(0.0, min(1.0, (saw + 1.0) * 0.5))
                s = acc * 2.0 - 1.0
            else:
                s = saw
                acc = max(0.0, min(1.0, (saw + 1.0) * 0.5))
                active = True

        if wf & 0x40:
            pul = 1.0 if phn >= pw else -1.0
            if dt > 1e-9:
                # Falling edge at phn == 0/1
                if phn < dt:
                    x = phn / dt
                    pul -= (x + x - x * x - 1.0)
                elif phn > 1.0 - dt:
                    x = (phn - 1.0) / dt
                    pul -= (x * x + x + x + 1.0)
                # Rising edge at phn == pw
                tpw = phn - pw
                if tpw < 0.0:
                    tpw += 1.0
                if tpw < dt:
                    x = tpw / dt
                    pul += (x + x - x * x - 1.0)
                elif tpw > 1.0 - dt:
                    x = (tpw - 1.0) / dt
                    pul += (x * x + x + x + 1.0)
            if active:
                # Smooth combined waveform (e.g. $50 Tri+Pulse crystal harp!)
                gate_lvl = max(0.0, min(1.0, (pul + 1.0) * 0.5))
                s = (acc * gate_lvl) * 2.0 - 1.0
            else:
                s = pul
                active = True

        if wf & 0x80:
            s = (s * n_out) if active else n_out

        return s

    def render_samples(self, num_samples: int, out_buf: array) -> None:
        regs = self.regs
        sr = self.sample_rate
        cps = self.clk_per_sample
        is_6581 = (self.model == "6581")
        inv_24 = 1.0 / 16777216.0

        f0 = (regs[0] | (regs[1] << 8)) * cps
        f1 = (regs[7] | (regs[8] << 8)) * cps
        f2 = (regs[14] | (regs[15] << 8)) * cps
        dt0, dt1, dt2 = f0 * inv_24, f1 * inv_24, f2 * inv_24

        pw0 = max(0.03, min(0.97, (regs[2] | ((regs[3] & 0x0F) << 8)) / 4096.0))
        pw1 = max(0.03, min(0.97, (regs[9] | ((regs[10] & 0x0F) << 8)) / 4096.0))
        pw2 = max(0.03, min(0.97, (regs[16] | ((regs[17] & 0x0F) << 8)) / 4096.0))

        c0, c1, c2 = regs[4], regs[11], regs[18]

        att0 = self.att_step[(regs[5] >> 4) & 0x0F]
        dec0 = self.dec_mul[regs[5] & 0x0F]
        sus0 = ((regs[6] >> 4) & 0x0F) / 15.0
        rel0 = self.dec_mul[regs[6] & 0x0F]

        att1 = self.att_step[(regs[12] >> 4) & 0x0F]
        dec1 = self.dec_mul[regs[12] & 0x0F]
        sus1 = ((regs[13] >> 4) & 0x0F) / 15.0
        rel1 = self.dec_mul[regs[13] & 0x0F]

        att2 = self.att_step[(regs[19] >> 4) & 0x0F]
        dec2 = self.dec_mul[regs[19] & 0x0F]
        sus2 = ((regs[20] >> 4) & 0x0F) / 15.0
        rel2 = self.dec_mul[regs[20] & 0x0F]

        fc_raw = (regs[21] & 0x07) | (regs[22] << 3)
        fc_norm = fc_raw / 2047.0
        if is_6581:
            s_curve = 0.5 - 0.5 * math.cos(math.pi * (fc_norm ** 1.15))
            cutoff_hz = 55.0 + 10500.0 * s_curve
        else:
            cutoff_hz = 35.0 + 11500.0 * (fc_norm ** 1.40)

        svf_f = 2.0 * math.sin(math.pi * min(cutoff_hz, sr * 0.40) / (sr * 2.0))
        res_nib = (regs[23] >> 4) & 0x0F
        # Musical resonance damping so high Q sings warmly without piercing whistle
        if is_6581:
            svf_q = max(0.32, 1.40 - (res_nib / 15.0) * 1.02)
        else:
            svf_q = max(0.24, 1.35 - (res_nib / 15.0) * 1.06)

        filt_v0 = bool(regs[23] & 0x01)
        filt_v1 = bool(regs[23] & 0x02)
        filt_v2 = bool(regs[23] & 0x04)

        mode_lp = bool(regs[24] & 0x10)
        mode_bp = bool(regs[24] & 0x20)
        mode_hp = bool(regs[24] & 0x40)
        v3_mute = bool(regs[24] & 0x80)
        master_vol = (regs[24] & 0x0F) / 15.0

        en0, en1, en2 = self.voice_mask
        p0, p1, p2 = self.phase
        lfsr0, lfsr1, lfsr2 = self.lfsr
        nout0, nout1, nout2 = self.noise_out
        pb0, pb1, pb2 = self.prev_bit19
        e0, e1, e2 = self.env_level
        es0, es1, es2 = self.env_state
        lp, bp = self.lp, self.bp
        out_lp = self.out_lp
        out_alpha = self.out_lp_alpha
        dc_x, dc_y = self.dc_x, self.dc_y
        echo_buf = self.echo_buf
        echo_len = self.echo_len
        tap1_off = echo_len - self.tap1_delay
        echo_pos = self.echo_pos
        echo_lp = self.echo_lp
        room_on = self.enable_room_air
        eval_blep = self._eval_voice_blep

        for _ in range(num_samples):
            p0 += f0
            wrap0 = False
            if p0 >= 16777216.0:
                p0 -= 16777216.0 * int(p0 * inv_24)
                wrap0 = True

            p1 += f1
            wrap1 = False
            if p1 >= 16777216.0:
                p1 -= 16777216.0 * int(p1 * inv_24)
                wrap1 = True

            p2 += f2
            wrap2 = False
            if p2 >= 16777216.0:
                p2 -= 16777216.0 * int(p2 * inv_24)
                wrap2 = True

            if wrap2 and (c0 & 0x02):
                p0 = 0.0
            if wrap0 and (c1 & 0x02):
                p1 = 0.0
            if wrap1 and (c2 & 0x02):
                p2 = 0.0

            ip0, ip1, ip2 = int(p0), int(p1), int(p2)

            b19_0 = (ip0 >> 19) & 1
            if b19_0 and not pb0:
                bit = ((lfsr0 >> 22) ^ (lfsr0 >> 17)) & 1
                lfsr0 = ((lfsr0 << 1) | bit) & 0x7FFFFF
                nval = ((((lfsr0 >> 20) & 1) << 7) | (((lfsr0 >> 18) & 1) << 6) | (((lfsr0 >> 14) & 1) << 5) |
                        (((lfsr0 >> 11) & 1) << 4) | (((lfsr0 >> 9) & 1) << 3) | (((lfsr0 >> 5) & 1) << 2) |
                        (((lfsr0 >> 2) & 1) << 1) | (lfsr0 & 1))
                nout0 = (nval / 127.5) - 1.0
            pb0 = b19_0

            b19_1 = (ip1 >> 19) & 1
            if b19_1 and not pb1:
                bit = ((lfsr1 >> 22) ^ (lfsr1 >> 17)) & 1
                lfsr1 = ((lfsr1 << 1) | bit) & 0x7FFFFF
                nval = ((((lfsr1 >> 20) & 1) << 7) | (((lfsr1 >> 18) & 1) << 6) | (((lfsr1 >> 14) & 1) << 5) |
                        (((lfsr1 >> 11) & 1) << 4) | (((lfsr1 >> 9) & 1) << 3) | (((lfsr1 >> 5) & 1) << 2) |
                        (((lfsr1 >> 2) & 1) << 1) | (lfsr1 & 1))
                nout1 = (nval / 127.5) - 1.0
            pb1 = b19_1

            b19_2 = (ip2 >> 19) & 1
            if b19_2 and not pb2:
                bit = ((lfsr2 >> 22) ^ (lfsr2 >> 17)) & 1
                lfsr2 = ((lfsr2 << 1) | bit) & 0x7FFFFF
                nval = ((((lfsr2 >> 20) & 1) << 7) | (((lfsr2 >> 18) & 1) << 6) | (((lfsr2 >> 14) & 1) << 5) |
                        (((lfsr2 >> 11) & 1) << 4) | (((lfsr2 >> 9) & 1) << 3) | (((lfsr2 >> 5) & 1) << 2) |
                        (((lfsr2 >> 2) & 1) << 1) | (lfsr2 & 1))
                nout2 = (nval / 127.5) - 1.0
            pb2 = b19_2

            if es0 == 1:
                e0 += att0
                if e0 >= 1.0:
                    e0 = 1.0; es0 = 2
            elif es0 == 2:
                e0 = sus0 + (e0 - sus0) * dec0
            else:
                e0 *= rel0

            if es1 == 1:
                e1 += att1
                if e1 >= 1.0:
                    e1 = 1.0; es1 = 2
            elif es1 == 2:
                e1 = sus1 + (e1 - sus1) * dec1
            else:
                e1 *= rel1

            if es2 == 1:
                e2 += att2
                if e2 >= 1.0:
                    e2 = 1.0; es2 = 2
            elif es2 == 2:
                e2 = sus2 + (e2 - sus2) * dec2
            else:
                e2 *= rel2

            s0 = eval_blep(c0, p0 * inv_24, dt0, ip0, ip2, pw0, nout0) * e0 if en0 else 0.0
            s1 = eval_blep(c1, p1 * inv_24, dt1, ip1, ip0, pw1, nout1) * e1 if en1 else 0.0
            s2 = eval_blep(c2, p2 * inv_24, dt2, ip2, ip1, pw2, nout2) * e2 if en2 else 0.0

            f_in = 0.0
            dry = 0.0
            if filt_v0:
                f_in += s0
            else:
                dry += s0
            if filt_v1:
                f_in += s1
            else:
                dry += s1
            if filt_v2:
                f_in += s2
            elif not v3_mute:
                dry += s2

            if is_6581:
                f_in = math.tanh(f_in * 0.58 + 0.025) * 1.45

            hp = f_in - lp - svf_q * bp
            bp += svf_f * hp
            lp += svf_f * bp
            if bp > 2.8:
                bp = 2.8
            elif bp < -2.8:
                bp = -2.8

            hp = f_in - lp - svf_q * bp
            bp += svf_f * hp
            lp += svf_f * bp

            f_out = 0.0
            if mode_lp:
                f_out += lp
            if mode_bp:
                f_out += bp
            if mode_hp:
                f_out += hp

            raw_mix = (dry + f_out) * master_vol * 0.25

            # C64 motherboard output capacitor warm 12.5 kHz analog roll-off
            out_lp += out_alpha * (raw_mix - out_lp)

            # Subtle warm 2-tap damped studio room air (zero slapback on hi-hats, warm CRT console depth)
            if room_on:
                t2 = echo_buf[echo_pos]
                t1_idx = echo_pos + tap1_off
                if t1_idx >= echo_len:
                    t1_idx -= echo_len
                t1 = echo_buf[t1_idx]
                echo_lp += 0.30 * ((out_lp + t2 * 0.22) - echo_lp)
                echo_buf[echo_pos] = echo_lp
                echo_pos += 1
                if echo_pos >= echo_len:
                    echo_pos = 0
                voiced = out_lp + (t1 * 0.065 + t2 * 0.055)
            else:
                voiced = out_lp

            if is_6581:
                mix = math.tanh(voiced * 1.12) * 0.92
            else:
                mix = math.tanh(voiced * 0.98)

            y = mix - dc_x + 0.997 * dc_y
            dc_x = mix
            dc_y = y

            out_buf.append(int(max(-32767.0, min(32767.0, y * 29500.0))))

        self.phase = [p0, p1, p2]
        self.lfsr = [lfsr0, lfsr1, lfsr2]
        self.noise_out = [nout0, nout1, nout2]
        self.prev_bit19 = [pb0, pb1, pb2]
        self.env_level = [e0, e1, e2]
        self.env_state = [es0, es1, es2]
        self.lp, self.bp = lp, bp
        self.out_lp = out_lp
        self.dc_x, self.dc_y = dc_x, dc_y
        self.echo_pos = echo_pos
        self.echo_lp = echo_lp


def render_frames_to_wav(
    frames: list[list[tuple[int, int]]],
    wav_path: str,
    model: str = "6581",
    sample_rate: int = 44100,
    fps: float = PAL_FPS,
    fade_out_seconds: float = 1.8,
) -> dict:
    chip = SIDChip(sample_rate=sample_rate, model=model, clock=PAL_CLOCK)
    samples_per_frame = sample_rate / fps
    buf = array("h")
    acc_samples = 0.0

    for frame_writes in frames:
        for reg, val in frame_writes:
            chip.write_reg(reg, val)
        acc_samples += samples_per_frame
        n = int(acc_samples)
        acc_samples -= n
        chip.render_samples(n, buf)

    fade_n = min(len(buf), int(fade_out_seconds * sample_rate))
    start_fade = len(buf) - fade_n
    for i in range(fade_n):
        gain = 1.0 - (i / float(fade_n))
        buf[start_fade + i] = int(buf[start_fade + i] * gain)

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(buf.tobytes())

    peak = max((abs(x) for x in buf), default=0) / 32768.0
    sum_sq = sum(float(x) * float(x) for x in buf[::8])
    count_sq = max(1, len(buf[::8]))
    rms = math.sqrt(sum_sq / count_sq) / 32768.0
    return {
        "duration_s": round(len(buf) / float(sample_rate), 2),
        "peak": round(peak, 4),
        "rms": round(rms, 4),
        "samples": len(buf),
    }
