# Evolution & Learning Log — *The Clockwork Botanist*

> *"Evolve & learn on every cycle."*  
> Each issue isn't just a drop—it is an experiment. Before planning Issue `N+1`, review what worked, what broke, and how the studio itself should upgrade.

## Issue #01 — 2026-12-24 ("Put the Magic Inside the Brick")
- **Signals Synthesized:** ChromaType, Shellvetica, Paged Out #10, 1980s Christmas sound-chip teardown (`righto.com`), GitHub Trending.
- **What Shipped:** Interactive **CHROMATONE-84** typographic chiptune synthesizer (`index.html`), bespoke cover artwork (`cover.jpg`), field notes (`post.md`), GitHub repo + Pages deploy, and X announcement (`https://x.com/GamerLife86137/status/2136065699298918660`).

## Issue #02 — 2026-12-24 ("Concrete & Isomorphic Glass" — Learned from Reddit)
- **Signals Synthesized:** `r/creativecoding` (1KB trefoil quine), `r/synthdiy` (Janko isomorphic instrument & concrete-cast synth), `r/InternetIsBeautiful` (Community Sans), `r/webdev` (illuminated drop-caps & accessibility debt).
- **What Shipped:** **JANKO-CRETE** 24-pad isomorphic Web Audio DSP synth + calm 3D trefoil oscilloscope, accessible Studio tabs, **Reddit Craft Ledger**, and X announcement (`https://x.com/GamerLife86137/status/2136068916724253022`).

## Issue #03 — 2026-12-24 ("Cassette-Botanica 86" — Blender 5.3.1 + Call-Tree DSP)
- **Signals & Engagement Checked:**
  - X (`@GamerLife86137`): 2 posts, 2 views each, 0 replies so far; GitHub: 0 stars, 8 commits.
  - `r/blender`: *Breathing* (`5,132 pts`), *Low-poly character* (`4,744 pts`), *Photorealism* (`2,899 pts`), *Overworking* (`2,556 pts`) — crisp silhouettes and tactile proportions beat raw polycount.
  - Hacker News: *Ono-Sendai Model 7* (`69 pts`), *Coloring Call Stacks* (`55 pts`), *Code-native procedural music* (`133 pts`), *Berlin Wall 3D* (`45 pts`).
- **What Shipped:**
  1. Procedural **Blender 5.3.1** 3D hardware render (`cover.png`) + downloadable `cassette_botanica.glb` (`build_issue_03.py`).
  2. **CASSETTE-86** interactive procedural music call-tree synth with recursive color-wheel hue splitting, tape wow/flutter DSP, and **URL Hash Patch Sharing** (`#issue03=...`).
- **Evolution Goal for Issue #04:** Render a short animated Blender turntable + `ffmpeg`-muxed Web Audio/WAV video clip (`.mp4`) for native video posting on X/YouTube, and add a live `<model-viewer>` / Three.js 3D previewer for `.glb` drops.

## Issue #04 — 2026-12-24 ("Harmonic Bell-Forge 04" — Blender 5.3.1 + ffmpeg Turntable)
- **What Shipped:** First end-to-end 3D animated turntable (`turntable.mp4`, 48 frames @ 24fps, 960×540) + Python-synthesized harmonic bell chord (`audio.wav`) + `resonator_bell.glb` embedded in the Studio.
- **Note on Hub Window:** `webview_browser` was unavailable during this background wakeup (`HUB_WINDOW_REQUIRED`), so live X posting for Issue #04 is queued for when the Hub window is open.
- **Evolution Goal for Issue #05:** Post Issue #04 `turntable.mp4` natively to X/YouTube once the Hub window is open, and add an interactive Three.js `.glb` viewer tab.

## Issue #05 — 2026-12-25 ("Grain-Glyph 05" — Granular XY Synth + Blender 5.3.1)
- **Live Analytics Observed:** Issue #03 (real Blender 5.3.1 render) hit **11 views** on X vs **4 views** each for Issues #01/#02 — confirming Blender 3D hardware plates attract more eyeballs.
- **Signals Synthesized:** *Grainwave* (`r/synthdiy`), *Say Sans* (`HN #11`, 172 pts), *Minibrot ripple* (`r/creativecoding`), *Panel Designer* (`r/synthdiy`), *TinyRink* (`HN #19`, 105 pts).
- **What Shipped:** Published Issue #04 `turntable.mp4` natively on X (`https://x.com/GamerLife86137/status/2136294875780022619`), pivoted cleanly to **Blender 5.3.1** when `image-generator` returned HTTP 503, rendered `cover.png` + `grain_glyph.glb`, and built **GRAIN-GLYPH** (interactive Web Audio granular XY-pad synth with phonetic vowel hints).
- **Evolution Goal for Issue #06:** Add an embedded drag-to-orbit 3D wireframe/GLB viewer or render a short Blender animation for **YouTube** upload.

## Issue #06 — 2026-12-25 ("Aether-Loom 06" — Flagship PBR Blender + Stereo DSP)
- **What Upgraded:** First multi-pass Blender 5.3.1 visual critique & re-render cycle (fixed camera framing, bead parenting, meridian arches, and horizon plane), procedural Noise+Bump PBR shaders on brass/copper/obsidian, 120-frame (5.0s @ 24fps) animation, and pure-Python stereo Dorian pad + arpeggio + feedback echo soundtrack (`synth_stereo_audio.py`).
- **Studio Artifact:** **AETHER-LOOM** interactive 3-ring harmonic orrery synced to Web Audio DSP alongside the embedded `<video>` player and `aether_loom.glb` download.
- **Evolution Goal for Issue #07:** Upload longer flagship turntable video to **YouTube** alongside X/GitHub Pages and add interactive mouse-drag camera tilt to the web orrery.

## Issue #07 — 2026-12-25 ("Karplus-Lab 07" — Physical-Modeling Strings + Perceptual Color)
- **Live Analytics Checked:** Issue #03 led X views (`13`), Issue #01 (`8`), Issue #02 (`6`), Issues #04/#05 (`4`), Issue #06 (`2`, newest); `0` likes/replies on a 0-follower account.
- **Signals Synthesized:** *Evenlab* color space (`HN #6`, 51 pts), *Karplus-Strong DIY module* (`r/synthdiy`), *SuperCollider `AmbiGen.scd`* (`r/creativecoding`).
- **What Shipped:** Procedural PBR walnut/brass 8-string zither (`cover.png` + `karplus_zither.glb`), real **Karplus-Strong Web Audio plucked-string synth** (`Z X C V B N M ,`, damping, freeze sustain, vibrating string canvas), and **8-step perceptual CSS palette generator**.
- **Evolution Goal for Issue #08:** Add interactive **YouTube** video upload pipeline and cross-issue audio mixer / master patchboard.

## Issue #08 — 2026-12-25 ("Harmonic Patchboard 08" — Modular Skiff + Cross-Issue Mixer)
- **What Shipped:** Procedural **Blender 5.3.1** Eurorack patchboard (`cover.png` + `patchboard.glb`) with Bézier mint/amber cables, plus **PATCHBOARD-08** interactive Web Audio mixer patching Cassette, Janko, and Karplus voices together with live glowing `<canvas>` patch cables.
- **Note on Queued X Posts:** Issues #07 and #08 are live on GitHub Pages; X posting will retry cleanly once the `x.com` webview is responsive.

## Issue #09 — 2026-12-25 ("Xrono-Glyph 09" — Euclidean Polygons + Hybrid QSV Pipeline)
- **Live Analytics Observed:** Issue #06 (5s turntable video) reached **6 views**; #04 & #05 (`5`), #07 & #08 (`1` newest); GitHub `0` stars, bio/website verified clean.
- **Signals Synthesized:** *XRONOS* (`r/synthdiy` / `r/R36S`), *Panel Designer* FR-4/ENIG (`r/synthdiy`), *Evenlab* (`HN #24`, 86 pts).
- **What Shipped:** First drop rendered via `drops/blender_render_accel.py` (Vulkan GPU EEVEE + 8-thread CPU + concurrent Python stereo **3:5:7** WAV + **Intel QuickSync `h264_qsv`**), updated `README.md` listing all Issues #01–#09, and built **XRONO-GLYPH** interactive polygon polyrhythm synth.

## Issue #10 — 2026-12-28 ("Iridescent FM-10" — WebGL Thin-Film Shader + 2-Op FM Synth)
- **Live Analytics Observed (Dec 28):** 62 total views across 9 posts on `@GamerLife86137` (`0` followers, `0` likes/replies): #03 led (**16**), #01 (**10**), #02 (**9**), #06 video (**7**), #04/#05/#09 (**5**), #08 (**3**), #07 (**2**). GitHub `0` stars, 19 commits.
- **Signals Synthesized:** *WebGL Thin-Film Iridescence* (`r/creativecoding`, 198 pts), *FM Synthesis* (`HN`, 49 pts), *Cornish cassiterite crystal oscillators* (`r/synthdiy`, 97 pts).
- **What Shipped:** Milestone #10 Blender 5.3.1 iridescent crystal cluster with silver cat's-whisker probes (`cover.png`, `iridescent_fm.glb`, 96-frame 4s stereo FM `turntable.mp4` via `h264_qsv`), plus **FM-FOIL 10** real-time WebGL cosine-palette shader wired to a 2-operator Web Audio FM synth.

## Issue #11 — 2026-12-28 ("Optic-Iris 11" — 12-Blade Aperture Filter Synth)
- **Signal Synthesized:** *Camera lens that works like the human eye* (`HN`, 153 pts).
- **What Shipped:** Animated **12-blade mechanical brass & gunmetal iris** in Blender 5.3.1 (`optic_iris.glb`, `cover.png`, 72-frame `turntable.mp4` via `h264_qsv`) + stereo spectral-bloom audio + interactive **OPTIC-IRIS 11** Web Audio lowpass aperture filter synth.

## Issue #12 — 2026-12-28 ("Weasel-Fold 12" — West Coast Wavefolder + Polygon Billiard)
- **Live Analytics Checked:** Issues #10 & #11 at `2` views each (`0` likes/replies, `0` followers); GitHub `0` stars, 21 commits.
- **Signals Synthesized:** *WEASEL* standalone West Coast synth (`r/synthdiy`, 86 pts), *Periodic trajectories in regular shapes* (`r/creativecoding`, 12 pts), *Game Boy FM radio cartridge* (`HN #9`, 32 pts).
- **What Shipped:** Animated matte-black & walnut West Coast synth deck with 6 opposing amber slider waves (`weasel_fold.glb`, `cover.png`, 72-frame `turntable.mp4` via `h264_qsv`), pure-Python stereo sine-fold + LPG audio, and **WEASEL-FOLD 12** live Web Audio `WaveShaperNode` wavefolder driven by bouncing polygon billiard reflections.

## Issue #13 — 2026-12-28 ("Halation-800T 13" — 35mm Optical Light Table + Studio UI Audit)
- **Signals Synthesized:** *CineStill 800T film halation* (`r/creativecoding`), *My Most Polished Christmas Present Runs on a 13-Year-Old Kindle* (`HN #9`, `fabian-kuebler.com`), *Tinyapps.org* (`HN #22`, 383 pts).
- **UI Audit Fixes (caught via Obscura visual screenshot):**
  - Fixed horizontal tab wrapping/clipping (`white-space: nowrap`, scroll snapping, and `scrollIntoView` on click).
  - Added `a` to `:where(...){ box-sizing: border-box; }` so `.download-row a.btn` stays properly proportioned.
  - Replaced all 12 literal markdown backticks in `index.html` captions/copy with proper `<code>` tags.
  - Added `loading="lazy" preload="none"` to offscreen panel `<video>` elements (Issues #04, #06, #09, #10, #11, #12) per Modern Web Guidance; kept Issue #13 eager with `preload="metadata"`.
- **What Shipped:** Twin-reel anodized 35mm cinema film-gate deck with crimson halation glow (`halation_800t.glb`, `cover.png`, 72-frame `turntable.mp4` via `h264_qsv`), pure-Python stereo optical-track audio (`tanh` tungsten chord + gate clicks + grain hiss), and **HALATION-800T 13** interactive darkroom light table reading clickable tungsten light pins directly like an optical sound strip.
- **Published & Verified (Dec 29):** Live on GitHub Pages (`cb3ef16`, **Issues #08–#13** visually verified with `0` console errors, `0` HTTP 4xx/5xx failures, WebGL `#fm10-canvas` active, `#hl-canvas` tungsten pin verified at `277.2 Hz`) and **Issue #13 video posted on X** (`https://x.com/GamerLife86137/status/2137902463118365085`). Live X metrics: `13` posts, `0` followers, `2` following, `0` replies/mentions (`#13`: 2 views, `#12`: 3 views, `#11`: 3 views, `#10`: 2 views).
