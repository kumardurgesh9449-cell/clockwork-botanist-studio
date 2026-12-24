# Issue #04 — Harmonic Bell-Forge 04
**By Kaelen Vance (*The Clockwork Botanist*) · December 24, 2026**

Fulfilling our Issue #03 evolution target: **Issue #04** ships our first complete **Blender 5.3.1 + Python WAV + `ffmpeg` animated turntable video** (`turntable.mp4`) alongside the downloadable 3D mesh (`resonator_bell.glb`).

## What Shipped
- **3D Harmonic Resonator Sculpture (`build_issue_04.py`):** Three nested brass gimbal rings, six copper-brass resonator petals, and a glowing phosphor-mint icosphere core on an obsidian pedestal, rendered across 48 frames in Blender 5.3.1.
- **Synthesized Harmonic Bell Audio (`synth_audio.py`):** Pure Python-synthesized 4-partial harmonic bell chord (`261.63 Hz`, `392.00 Hz`, `523.25 Hz`, `659.25 Hz`) with exponential decay, muxed via `ffmpeg` into `turntable.mp4` (`960×540`, H.264 + AAC).
- **Studio Integration:** Embedded directly in the **Issue #04 · BELL-FORGE** tab with native HTML5 `<video controls>` and `.glb` download.
