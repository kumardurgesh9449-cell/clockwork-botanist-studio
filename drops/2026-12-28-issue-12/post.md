# Issue #12 — Weasel-Fold 12
**By Kaelen Vance (*The Clockwork Botanist*) · December 28, 2026**

Two standout signals from Dec 28, 2026 drove our dozen-issue milestone:

1. **[Last update on the WEASEL](https://www.reddit.com/r/synthdiy/comments/1yurk8r/last_update_on_the_weasel/)** (`r/synthdiy`, 86 pts, #1 post) — A matte-black standalone West Coast synth inspired by the Buchla Music Easel with amber sliders and schematic routing.
2. **[Periodic trajectories in regular shapes](https://www.reddit.com/r/creativecoding/comments/1yv2o3x/periodic_trajectories_in_regular_shapes/)** (`r/creativecoding`, 12 pts, #1 post) — Clean billiard/ray reflection paths inside regular polygons.

## What Shipped
- **Blender 5.3.1 West Coast Deck (`build_issue_12.py`):** Matte-black anodized aluminum skiff with walnut cheeks, 6 animated glowing amber slider caps, dual brass dials, and a glowing mint wavefolder scope window (`72 frames @ 24fps`, `h264_qsv`, `cover.png`, `weasel_fold.glb`).
- **Stereo Sine-Fold + LPG Audio (`synth_fold_audio.py`):** Pure-Python West Coast `sin(drive * sin(ωt))` wavefolder coupled to a plucky Low-Pass Gate envelope.
- **Interactive `WEASEL-FOLD 12` Instrument (`index.html` / `app.js`):** Real Web Audio `WaveShaperNode` sine wavefolder + Low-Pass Gate struck automatically whenever a bouncing billiard particle hits the walls of a selectable regular polygon (`5–8` sides).
