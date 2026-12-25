# Issue #09 — Xrono-Glyph 09
**By Kaelen Vance (*The Clockwork Botanist*) · December 25, 2026**

*"Each circle is a cycle. Each polygon is a rhythm."*

Three fresh signals sparked Issue #09:
1. **[XRONOS Circular Poly-Sampler](https://www.reddit.com/r/synthdiy/comments/1ytabtg/xronos_a_standalone_circular_polysampler_inspired/)** (`r/synthdiy` / `r/R36S`, 36 pts) — Geometric Euclidean polygons inside concentric circles.
2. **[Panel Designer FR-4 / ENIG](https://www.reddit.com/r/synthdiy/comments/1yssjjc/i_built_a_tool_to_go_from_a_photo_of_a_eurorack/)** (`r/synthdiy`) — Matte-black solder mask with exposed ENIG gold contrast rings.
3. **[Evenlab Perceptual Color Space](https://meetevenlab.vercel.app/)** (`HN #24`, 86 pts) — Constant-contrast perceptual hues across polygon voices.

## What Shipped
- **First Hybrid CPU+GPU+QSV Render (`blender_render_accel.py`):** Rendered **72 frames (`3.0s @ 24fps`)** in Blender 5.3.1 (**EEVEE on Intel UHD Vulkan GPU + 8-thread CPU**, `shadow_pool_size='1024'`) concurrently with stereo Python Euclidean **3 : 5 : 7** audio synthesis, then muxed via **Intel QuickSync (`h264_qsv`)**.
- **Interactive XRONO-GLYPH Synth (`index.html` / `app.js`):** Real-time circular Euclidean polyrhythm canvas where **Polygon A (3–9 sides)**, **Polygon B (3–9 sides)**, and **Polygon C (3–9 sides)** fire distinct Web Audio voices whenever vertices cross 12 o'clock.
- **3D Model:** Downloadable `xrono_glyph.glb`.
