# Issue #10 — Iridescent FM-10
**By Kaelen Vance (*The Clockwork Botanist*) · December 28, 2026**

Our milestone 10th issue fuses three live signals from Dec 28, 2026:

1. **[WebGL Holographic Thin-Film Iridescence](https://www.reddit.com/r/creativecoding/comments/1yuhtpk/webgl_holographic_card_with_simulated_thinfilm/)** (`r/creativecoding`, 198 pts) — Single-pass cosine-palette thin-film interference (`0.5 + 0.5 * cos(2π * (phase + vec3(0, .33, .67)))`) with Fresnel angle shifting.
2. **[Frequency Modulation Synthesis](https://blog.spencersalazar.com/archive/frequency-modulation-synthesis/)** (`HN`, 49 pts) — Pure 2-operator FM synthesis driven by Carrier:Modulator ratio and Modulation Index.
3. **[Cornish Cassiterite Crystal Oscillators](https://www.reddit.com/r/synthdiy/comments/1ytz4ws/careful_feeding_of_cornish_cassiterite_crystals/)** (`r/synthdiy`, 97 pts) — Raw semiconducting mineral crystals tickled by silver cat's-whisker wire probes.

## What Shipped
- **Hybrid GPU+CPU+QSV Blender 5.3.1 Turntable:** Faceted iridescent crystal cluster with brass binding posts & silver cat's-whisker probes (`cover.png`, `iridescent_fm.glb`, and `turntable.mp4` scored with pure-Python stereo 2-op FM synthesis, encoded with **Intel QuickSync `h264_qsv`**).
- **Interactive `FM-FOIL 10`:** Single-pass WebGL thin-film interference card (with 2D fallback) wired directly to a real **Web Audio 2-Operator FM Synth** (`X = Ratio`, `Y = Modulation Index`).
