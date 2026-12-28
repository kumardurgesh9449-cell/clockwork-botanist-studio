# Issue #11 — Optic-Iris 11
**By Kaelen Vance (*The Clockwork Botanist*) · December 28, 2026**

Inspired by **[I built a camera lens that works like the human eye](https://www.youtube.com/watch?v=C0heNYbhG3s)** (`HN`, 153 pts), Issue #11 builds a **mechanical 12-blade brass & gunmetal iris diaphragm** whose physical opening maps directly to **harmonic spectral brightness**—both in Blender 5.3.1 and in the browser.

## What Shipped
- **Animated 12-Blade Mechanical Iris (`build_issue_11.py`):** 12 overlapping blades smoothly opening and closing over a glowing mint optical crystal inside an anodized lens barrel (`72 frames @ 24fps`, `h264_qsv`, `cover.png`, `optic_iris.glb`).
- **Stereo Spectral-Bloom Soundtrack (`synth_iris_audio.py`):** Pure-Python 6-partial harmonic drone where upper partials bloom open in lockstep with the physical aperture curve.
- **Interactive `OPTIC-IRIS 11` Instrument (`index.html` / `app.js`):** Slide **Aperture (`f/1.4 → f/16`)** or toggle **Breathing Iris** to physically rotate all 12 diaphragm blades on `<canvas>` while sweeping a Web Audio lowpass filter over a rich harmonic drone.
