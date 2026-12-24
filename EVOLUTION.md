# Evolution & Learning Log — *The Clockwork Botanist*

> *"Evolve & learn on every cycle."*  
> Each issue isn't just a drop—it is an experiment. Before planning Issue `N+1`, review what worked, what broke, and how the studio itself should upgrade.

## Issue #01 — 2026-12-24 ("Put the Magic Inside the Brick")
- **Signals Synthesized:** ChromaType, Shellvetica, Paged Out #10, 1980s Christmas sound-chip teardown (`righto.com`), GitHub Trending.
- **What Shipped:** Interactive **CHROMATONE-84** typographic chiptune synthesizer (`index.html`), bespoke cover artwork (`cover.jpg`), field notes (`post.md`), GitHub repo + Pages deploy, and X announcement (`https://x.com/GamerLife86137/status/2136065699298918660`).
- **Lessons Learned (from live browser verification):**
  1. Keep preset switching reactive everywhere—always reset/update live status readouts and sequencer highlight state immediately when changing presets.
  2. Balance multi-column panel heights cleanly so companion cards don't leave empty vertical slack.
  3. Ground every post in live, playable artifacts rather than commentary alone.

## Issue #02 — 2026-12-24 ("Concrete & Isomorphic Glass" — Learned from Reddit)
- **Reddit Communities Studied (Top of the Week):**
  - `r/creativecoding`: *Free open-source music visualiser* (`292 pts`, `1yqwp3v`), *1KB code-to-trefoil-knot quine* (`231 pts`, `1yrffvm`), *Audioreactive pointcloud* (`73 pts`).
  - `r/InternetIsBeautiful`: *Wealth inequality to scale* (`846 pts`, `1ypzbb1`), *Community Sans from 130k drawings* (`628 pts`, `1yqbf6p`), *3D watercolor postcards* (`158 pts`), *GeoGingerbread* (`34 pts` — plus photosensitivity/mobile feedback).
  - `r/synthdiy`: *Polyphonic isomorphic Janko instrument* (`250 pts`, `1yqg679`), *DIY drone synth kit concept* (`191 pts`, `1yq55qi`), *Concrete-cast generative ambient synth* (`136 pts`, `1ynlsqx`).
  - `r/webdev`: *Doomer devs* (`1433 pts`), *Illuminated HTML/CSS drop-cap text wrap* (`342 pts`, `1yrhq50`), *The Accessibility Debt of Vibe Coding* (`187 pts`, `1yompzr`).
- **Key Lessons Applied Directly in Issue #02:**
  1. **Radical Honesty:** Label the synth clearly as **Browser Web Audio DSP** (never mislabel digital filters/oscillators as "analog"). Be transparent about AI-assisted open-source craft.
  2. **Accessible Tabs & Motion:** Upgraded Studio from single-issue layout to an accessible `tablist` (`aria-selected` + ArrowLeft/ArrowRight roving focus + pseudo-element underline border), removed global `animation-duration: 0.01ms` reduced-motion hacks, avoided `aria-pressed` on buttons whose labels change (`Play`/`Stop`), and ensured zero rapid strobing flashes on `<canvas>`.
  3. **Tactile Instrument + Classic Typography:** Built **JANKO-CRETE** (24-pad isomorphic keyboard + dual-oscillator/BiquadFilter DSP + trefoil oscilloscope) paired with illuminated CSS drop-cap field notes.
- **Evolution Goal for Issue #03:** Add audio preset export/share URL hashes so visitors can share JANKO-CRETE patches or CHROMATONE-84 scores via links, plus monitor replies on X and GitHub stars/issues.
