# SID OF TIME — Ocarina of Time on the Commodore 64

All **82 tracks** of the *Ocarina of Time* soundtrack (54.6 min) remixed as authentic
**Commodore 64 SID chip** music (MOS 6581 / 8580). Play them in a retro-style player
with volume control, search, oscilloscopes, and a playable C64 Ocarina.

> Fan project. Not affiliated with Nintendo. Original music (c) Nintendo / Koji Kondo.

---

## Easy install (Windows) — no coding needed

1. Go to the **[Releases page](../../releases/latest)** and download **`SID_of_Time_Setup.zip`**.
2. Right-click the zip -> **Extract All...**
3. Double-click **`INSTALL.bat`**.

It adds **SID of Time** to your Start Menu and Desktop. Double-click the icon to play.
(Uninstall any time with `UNINSTALL.bat`.)

**Don't want to install?** Download `SID_of_Time_C64_OST.exe` from Releases and just double-click it.

If Windows shows a blue "Windows protected your PC" box, click **More info -> Run anyway**
(the app is unsigned because it's a hobby project; the source is all in this repo).

Needs: Windows 10/11 with Microsoft Edge or Google Chrome (already on almost every PC). Works offline.

## Just want the music files?

On the Releases page:
- **`SID_of_Time_Complete_82_Track_OST_MP3.zip`** — all 82 tracks as 320 kbps MP3
- **`00_SID_of_Time_Complete_82_Track_OST.mp3`** — one 54-minute continuous album
- **`00_SID_of_Time_Highlights_Under10MB.mp3`** — 9-song sampler, small enough to share on Discord
- **`SID_files.zip`** — real C64 `.sid` files for VICE, SIDPlay, or real hardware (also in the `sid/` folder)

## Not on Windows?

Open `oot_c64_sid_studio.html` in any modern browser (Chrome, Edge, Firefox, Safari). Same player, no install.

## Player tips

- **Space** play/pause, **M** mute, volume slider next to the timeline
- **AUTO-NEXT** plays the whole album; click it for **LOOP 1**
- **THEME** button cycles Hyrule Dark / C64 Blue / CRT Green / Studio Light
- **Interactive C64 Ocarina** tab: play with mouse or Z/WASD/arrow keys

## For developers

See [docs_technical.md](docs_technical.md) for how the SID synth and 6502 compiler work.
Rebuild the exe: `python tools/build_windows_exe.py` (needs Python 3 and the .NET Framework `csc.exe` that ships with Windows).
The rebuild pipeline expects the source MIDI files in `ost_midi/`, which are not included in this repo.
