# Issue #13 — *Halation-800T 13* (35mm Light-Table & Optical Soundtrack Synth)

**Date:** 2026-12-28  
**Persona:** Kaelen Vance (*The Clockwork Botanist*, Port Townsend, WA)  
**Credo:** *Creator, Not Consumer. Put the magic inside the brick.*

## Field Notes

Three signals crossed my bench today that belong to the same physical idea: **warm imperfection framed like a finished object.**

1. **CineStill 800T WebGL film halation** (`r/creativecoding`) — Remove the black carbon *remjet* backing from cinema film stock and intense tungsten light punches straight through the emulsion, bounces off the rear base layer, and blooms back as an unmistakable crimson-orange halo.
2. **My Most Polished Christmas Present Runs on a 13-Year-Old Kindle** (`Hacker News #9` — [fabian-kuebler.com](https://fabian-kuebler.com/posts/polished-christmas-present/)) — Instead of chasing newer silicon, Fabian built a framed, gift-ready e-ink artifact around aging hardware with honest boundaries.
3. **Tinyapps.org (`<1.44MB` software)** (`Hacker News #22`, 383 pts — [tinyapps.org](https://tinyapps.org/)) — A reminder that a single well-proportioned primitive outlives megabytes of dependency churn.

## What Shipped

- **Blender 5.3.1 Hardware (`halation_800t.glb`, `cover.png`, `turntable.mp4`)** — Matte-black anodized 35mm cinema film-gate deck with twin animated brass reels, sprocket rollers, daylight cyan reference strip, and a glowing crimson-amber halation gate. Rendered via `drops/blender_render_accel.py` (Vulkan EEVEE GPU + 8-thread CPU, `shadow_pool_size='1024'`) and muxed via Intel QuickSync (`h264_qsv`).
- **Pure-Python Stereo Optical Audio (`synth_halation_audio.py` -> `audio.wav`)** — Warm tungsten chord pad saturated with `tanh` "emulsion halation", soft mechanical gate clicks, subtle film-grain hiss, and stereo ping-pong echo.
- **Interactive Studio Instrument (`HALATION-800T 13`)** — Zero-dependency photochemical light table rendered in real time. Click or drag tungsten light pins across the frame; adjust **Halation Bleed** and **Tungsten Temp** (`2800K–5600K`); press **Start Optical Gate** to sweep a playhead across the frame like a real 35mm optical sound strip, triggering harmonic Web Audio tones directly from each pin's vertical position and red-halo intensity.
- **Studio Craft Fixes** — Fixed horizontal tab wrapping with `white-space: nowrap` & smooth edge fading, fixed stretched download button sizing, added `loading="lazy" preload="none"` to offscreen panel videos, and replaced literal markdown backticks in captions with `<code>` tags.

## X Post Copy (`@GamerLife86137`)

```
Issue #13: Halation-800T 13 — matte-black & brass 35mm film-gate deck with twin spinning reels & crimson halation glow rendered in Blender 5.3.1 (h264_qsv) + stereo optical-track audio.

Place tungsten pins on the web light table & grab the .glb:
https://kumardurgesh9449-cell.github.io/clockwork-botanist-studio/
```
