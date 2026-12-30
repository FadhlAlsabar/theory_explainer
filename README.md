<div align="center">

# Theory Explainer

**Turn any math, physics, CS, or engineering concept into a cinema-grade `1080p60` (or `4K60`) 3Blue1Brown-style explainer video — in English, Arabic (Fusha), or both.**

[![Style: 3Blue1Brown](https://img.shields.io/badge/style-3Blue1Brown%20on%20%23000000-58C4DD?style=flat-square)](#core-features)
[![Derivations: PlaypenSans](https://img.shields.io/badge/derivations-pen--free%20handwritten-F59E0B?style=flat-square)](#pen-free-handwritten-derivations)
[![Languages: EN + AR](https://img.shields.io/badge/languages-English%20%2B%20Arabic%20Fusha-34D399?style=flat-square)](#how-to-use)
[![Output: 1080p60 / 4K60](https://img.shields.io/badge/output-1080p60%20%2F%204K60-A78BFA?style=flat-square)](#quick-start)
[![Release: v2.2.0](https://img.shields.io/badge/release-v2.2.0-58C4DD?style=flat-square)](https://github.com/FadhlAlsabar/theory_explainer/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-64748B?style=flat-square)](LICENSE)

<br/>

<a href="docs/theory_explainer_showcase.mp4">
  <img src="docs/preview.gif" alt="Theory Explainer animated showcase: 3Blue1Brown spotlight panels, pen-free PlaypenSans derivations, and quick start" width="880"/>
</a>

**[Watch the full narrated showcase video (`51s`, `720p30` with audio)](docs/theory_explainer_showcase.mp4)**

</div>

---

## Why Theory Explainer?

Most AI-generated explainer videos degrade into sparse PowerPoint slides with robotic voices, drifting arrows, and disconnected cuts. **Theory Explainer** keeps the entire film on one **pure `#000000` obsidian canvas** with **dense wide-canvas storytelling** — multiple living diagrams and **5–10 steps** share a single continuous frame, shifting focus smoothly with **dim-and-spotlight (`spotlight_focus`)** and **lift-and-tuck (`tuck_and_reveal`)** instead of wiping between slides.

## Core Features

| Capability | How It Works |
| :--- | :--- |
| **3Blue1Brown Core Identity** | Conceptual intuition, curves, phasors, circuits, fields, and live sliders stay strictly 3B1B-style on `#000000` (`MathTex`, `--bloom 0.05`, zero scatter dots or glare). |
| **Connected Wide-Canvas & Steady Focus** | Zero bullet/numbered lists; related diagrams and prior steps stay neatly parked left, right, or top (`tuck_and_reveal`), using strictly ONE steady non-flashing focus mode per moment (`dim_shade` OR `bright_frame`), paired with natural 3B1B carries and intentional `silent_motion_beat` visual discovery windows (`2.0–4.0s`) over quiet music. |
| **Pen-Free Handwritten Derivations** | Used **specifically for derivations & worked numerical examples**: neat vectorized **`PlaypenSans.ttf`** strokes (`show_pen=False`, proper handwritten `1`, upright serif `I`, dotted `i`/`j`) inside a 2-column `ScrollingBlackboard`, aligned on `=` and synced token-by-token to voice. |
| **Continuous Carries & GSAP Motion** | `carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `carry_bracket_swap`, plus `expo.in` curve tracers, `slow_mo`, `spring_rate`, staggers, and interactive `ValueTracker` sliders. |
| **Path-Locked Living Physics** | `make_path_flow`, `make_path_wave`, and `make_signal_packets` travel strictly along exact wire/curve geometry. |
| **Single-Codebase Bilingual (EN + AR)** | One `narration.py` + `bi_text` + `make_header` source renders calm everyday English (`en-US-BrianMultilingualNeural`) and expressive fully diacritized Arabic (`ar-KW-FahedNeural`, `AR_EMOTION_PROSODY`, `tashkeel >= 0.55`), supports **English visuals + Arabic voice** (`--voice-lang ar_fusha`), visual-first summarized math/bitstring narration, and explicit first-appearance symbol/variable definitions. |
| **6-Role Studio Swarm (Default)** | `@director`, `@writer`, `@reviewer`, `@sound` + competing 2D-first acts (`@act1`–`@act3` `<=15m`, `@act1`–`@act2` `>15m`), with 2-round visual QA roast before winning scenes render at `1080p60`. (`single-agent` mode on request.) |
| **Openverse Music & Real CC0 SFX** | Mood-matched cinematic documentary tracks from Openverse (`classic`, `ember`, `cyber`, `thermal`, auto `CREDITS.txt` + offline rhythmic pulse fallback), bundled 12-cue Real CC0 SFX pack (`assets/sfx/` + `fetch_audio.py`), auto micro-varispeed, and vocal-pocket sidechain ducking (`-25.5 dB`, `-3.0 dBTP` ceiling). |
| **Token-Lean Skill Design** | Trimmed `SKILL.md` (`59` lines) with on-demand `references/` playbooks and zero bloated binary cutouts. |

## Preview

<p align="center">
  <img src="docs/hero_preview.png" alt="3Blue1Brown 3-panel connected wide canvas with curve tracer, flowing circuit, and rotating phasor" width="32%"/>
  <img src="docs/pipeline_preview.png" alt="6-role Studio Swarm architecture with flowing signal packets and 4 capability pills" width="32%"/>
  <img src="docs/install_preview.png" alt="Quick Start: install once, prompt any topic, and customize style.json" width="32%"/>
</p>

## Quick Start

### 1. Install globally

Paste into **Antigravity**, **Claude Code**, or any compatible coding agent:

```text
Install the /theory-explainer skill globally from https://github.com/FadhlAlsabar/theory_explainer
```

Or install directly via CLI:

```sh
npx skills add FadhlAlsabar/theory_explainer --skill theory-explainer --global --yes
```

### 2. Prerequisites

Checked automatically by `skills/theory-explainer/scripts/check_env.py`:

- **Python 3.10+** with [`requirements.txt`](requirements.txt) (`manim`, `edge-tts`, `mutagen`, `numpy`, `scipy`, `pillow`).
- **FFmpeg & FFprobe** for mastering, optical bloom, Beat-1 audio checks, and LUFS loudness verification.
- **Optional:** LaTeX + `dvisvgm` (MiKTeX / TeX Live) for full `MathTex`, **Blender** for sparing `<10%` 3D hero shots, and **yt-dlp** for analyzing reference URLs.

### 3. Prompt your video

```text
/theory-explainer explain Shannon entropy in English and Arabic with deep intuition
```

```text
/theory-explainer explain single-line-to-ground fault derivation with a worked example in English (single-agent)
```

Before building, the agent confirms your language choice (**Arabic**, **English**, **English visuals + Arabic voice**, or **Both**) if not already stated, then runs the pipeline:
1. Prewarms Edge-TTS voiceovers & `WordBoundary` timings (with automatic truncation & empty-boundary guards).
2. Audits scenes with `review_scenes.py` (`0` errors, no slide wipes, no flashing focus pulses, no bullet/numbered lists, Arabic diacritics/filler/verbose-math checks, and `studio_contract.json` symbol checks).
3. Drafts at `480p15`, inspects `inspect_film.py` contact sheets & continuity (`>= 0.50` carry), and runs the 8-dimension reviewer rubric.
4. Masters the final `1080p60` (or `--4k`) cut with `--bloom 0.05`, bundled Real CC0 SFX, and vocal-pocket ducked Openverse documentary music (`-25.5 dB`, `-3.0 dBTP` ceiling, auto `CREDITS.txt`).

## Customize (`~/.config/theory-explainer/style.json`)

```json
{
  "mood": "classic",
  "music_source": "openverse",
  "sfx_mode": "real",
  "voice_en": "en-human",
  "voice_ar": "ar-fusha",
  "bloom_opacity": 0.05,
  "music_db": -25.5,
  "hand_dir": ""
}
```

Moods: `classic` (Cyan/Gold), `ember` (Amber/Coral), `cyber` (Mint/Violet), `thermal` (Red/Yellow) — always on pure `#000000`. Set `hand_dir` to override the bundled `PlaypenSans.ttf` handwriting vectors with your own stroke pack.

## Repository Layout

```text
theory_explainer/
├── docs/                                # GitHub showcase MP4, GIF & preview stills
├── requirements.txt
└── skills/theory-explainer/
    ├── SKILL.md                         # Lean core rules, pipeline & swarm summary (~6.5 KB)
    ├── reference.md                     # lib/ API, CLI flags & style.json schema
    ├── reviewer.md · eval.md            # 8-dimension QA rubric & pass thresholds
    ├── assets/
    │   ├── fonts/PlaypenSans.ttf        # Bundled neat handwriting font
    │   ├── hands/user-hand/             # Pre-baked vector strokes (fallback_strokes.json)
    │   └── sfx/                         # Bundled 12-cue Real CC0 SFX pack (48kHz stereo)
    ├── lib/
    │   ├── motion.py                    # Carries, GSAP eases, silent_motion_beat, spotlight_focus, tuck_and_reveal
    │   ├── handwriting.py               # Pen-free PlaypenSans & ScrollingBlackboard (columns=2)
    │   ├── pen.py                       # Sketch helpers & finale chapter map
    │   ├── stage.py                     # Pure #000000 stage, path-locked flow, cue_mark, bi_text
    │   ├── openverse.py                 # Openverse catalog, cached API search, atomic download, credits
    │   ├── tts.py · audio.py            # Edge-TTS AR_EMOTION_PROSODY & truncation guard, quiet -25.5 dB mastering
    ├── references/                      # On-demand playbooks (loaded only when needed)
    └── scripts/                         # check_env, fetch_audio, analyze_ref, build_hand_vectors,
                                         # review_scenes, build_video, inspect_film, master_film
```

## Releases & Changelog

Every previous version (`v1.0.0` – `v2.2.0`) is preserved in [GitHub Releases](https://github.com/FadhlAlsabar/theory_explainer/releases). See [`CHANGELOG.md`](CHANGELOG.md) for detailed release notes across all milestones.

## License

[MIT](LICENSE)
