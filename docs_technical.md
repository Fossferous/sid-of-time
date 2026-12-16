# SID OF TIME // Ocarina of Time CBM-64 SID Remix Suite

Authentic **Commodore 64 (MOS 6581 / 8580)** chiptune/demoscene remixes of Koji Kondo's *The Legend of Zelda: Ocarina of Time* (1998) soundtrack — compiled into **real, hardware-executable 6502 `.sid` (PSID v2) binaries** and sample-accurate **44.1 kHz `.wav` renders**.

---

## Tracklist (PAL 50.125 Hz)

| # | Remix Title | Chip | Tempo | Key C64 Demoscene Techniques |
|---|-------------|------|-------|------------------------------|
| **01** | **Hyrule Dawn (Title Theme)** | `MOS 6581` | 76 BPM (6/4) | Sunrise 6581 analog LP filter sweep, `$15` Ring-Mod intro bells, 50Hz `Fmaj13`/`Cmaj9` rolling arps, legato portamento Warp-Whistle lead, mid-song synthwave beat drop |
| **02** | **Gerudo Valley (Flamenco 6581)** | `MOS 6581` | 124 BPM (4/4) | `C#7b9` Spanish flourish, 50Hz `F#m-D-E-C#7` strumming arpeggios, 50Hz dual-trumpet 3rd-harmony shimmer, Voice-3 multiplexed gallop bass + flamenco claps |
| **03** | **Song of Storms (Galway Windmill)** | `MOS 6581` | 204 BPM (3/4) | High-Q 6581 swirling storm-wind filter LFO, Martin Galway 50Hz octave crystal shimmer, sawtooth hurdy-gurdy arps, 3/4 waltz drum+bass multiplex |
| **04** | **Lost Woods (Saria's Arcade Funk)** | `MOS 8580` | 144 BPM (4/4) | Jeroen Tel saw-to-pulse attack wavetable, 8580 auto-wah resonant filter, staccato 50Hz 7th-chord funk stabs, octave-slap bass + arcade percussion |
| **05** | **Great Fairy's Fountain (8580 Crystal)** | `MOS 8580` | 82 BPM (4/4) | Combined `$51` (`Tri+Pulse`) crystal harp plucks, velvet 50Hz jazz-7th SID pads, descending chromatic sub-bass, downtempo C64 breakbeat drop |
| **06** | **Zelda's Lullaby (Royal 8580)** | `MOS 8580` | 102 BPM (3/4) | Expressive portamento-gliding PWM lead (with full orchestral B-section bridge), 50Hz `Cmaj7`/`D` harp arpeggios, delayed Hubbard vibrato |
| **07** | **Temple of Time (Ring-Mod Sanctuary)** | `MOS 6581` | 132 BPM (4/4) | True hardware `$15` Ring Modulation choir bells against a `D2` carrier, `LP+BP` (`$30`) cathedral organ resonator, Bar-10 demoscene march drop |
| **08** | **Lon Lon Ranch (Epona's Gallop)** | `MOS 8580` | 96 BPM (3/4) | 50Hz dual-note pan-flute intro, formant-PWM Malon vocal melody, saw-attack C64 country fiddle solo, brushed LFSR train-beat snare |
| **09** | **Bolero of Fire (Death Mountain 6581)** | `MOS 6581` | 126 BPM (4/4) | Extended 2-stage finale: Stage 1 LFSR Bolero snare tattoo & classical duet -> Stage 2 16th-note cyber-bass, acid filter climb, and `$23` Hard-Sync scream |

---

## Hardware Architecture

### 1. Real 6502 PSID v2 Binaries (`sid/*.sid`)
Every `.sid` file in `sid/` is a standards-compliant **PSID v2** file (`PAL 50Hz`, load address `$1000`, `INIT = $1000`, `PLAY = $1003`) containing a native **6502 machine-code playroutine** and delta/word-packed `$D400–$D418` register stream fitting comfortably below `$A000` Basic ROM (`$1000–$7FFF`).

- Compatible with **VICE (`x64sc`)**, **sidplayfp**, **Droidsound-E**, **AudioOverload**, **Foobar2000 (`foo_sid`)**, **WebSID**, and real Commodore 64 hardware (**Ultimate 64**, **1541 Ultimate-II+**, **Kung Fu Flash**).
- Every compiled `.sid` binary is automatically executed and verified instruction-by-instruction by `Mini6502Verifier` in `src/psid_compiler.py` across the entire song and loop boundary.

### 2. Sample-Accurate MOS 6581 / 8580 DSP (`src/sid_chip.py`)
Pure-Python zero-dependency synthesizer modeling:
- 24-bit phase accumulators clocked at `985,248 Hz` (PAL) / `1,022,727 Hz` (NTSC)
- True 23-bit SID LFSR noise generator (`bit22 ^ bit17`) clocked on bit-19 transitions
- Hard Oscillator Sync (`$02`), Ring Modulation (`$04`), and combined waveforms (`$30`, `$50`, `$60`, `$70`)
- Hardware-timed MOS 6581/8580 ADSR rate tables + 1-frame GoatTracker hard-restart envelopes
- 2x-oversampled Chamberlin Two-Integrator Loop State-Variable Filter (`LP`, `BP`, `HP`) with nonlinear **6581 FET drive** and clean **8580 liquid resonance**

---

## Rebuilding Everything

Requires only standard Python 3.10+ (zero external packages needed):

```bash
python build_all.py
```

