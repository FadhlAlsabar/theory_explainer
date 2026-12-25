# Theory Explainer

Turn any math, physics, computer science, or engineering theory into a crisp continuous-take `1080p60` (or optional `4K60`) narrated explainer video in **English**, **Arabic (Fusha)**, or **both from one codebase** using Claude, Gemini, or your favorite coding agent.

## Problem

AI explainers often fall apart into disconnected slide decks with robotic voices, off-path animations, broken equations, and distracting visual noise. Deep technical intuition demands continuous visual carries where every beat grows out of the last, living physical motion locked onto true geometry, pure `#000000` obsidian restraint, and sustained highlights locked to every spoken term.

## What theory explainer can do

`/theory-explainer` renders crisp 16:9 `1080p60` (or `--4k`) videos from a single bilingual codebase across 3 modes:

1. **6-Role 2D-First Studio Swarm (default):** Spawns **`@director`**, **`@writer`**, **`@reviewer`**, and **`@sound`** plus competing full-film acts (**`@act1`–`@act3`** for `<= 15m`; **`@act1`–`@act2`** for `> 15m`), with flagship models pinned on `@director`/`@reviewer`/`@act*` and lighter models on `@writer`/`@sound`/`@monitor` (plus a Director-allocated `< 10%` 3D hero slot; `single-agent` mode available on request).
2. **Continuous Cinema 2D (`>= 90%`) & GSAP-Inspired 3B1B Motion:** Pure `#000000` obsidian canvas (4 opt-in moods: `classic`, `ember`, `cyber`, `thermal`), continuous carry transitions (`carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `carry_bracket_swap`), GSAP-compatible curves (`expo.in` slow-creep exponential curve takeoffs, `slow_mo` inflection hovers, `cubic_bezier`, `spring_rate`), reactive curve tracers (`make_curve_tracer`), directional staggers, `flip_layout`, and live interactive parameter sliders.
3. **Path-Locked Living Physics & Autonomous `< 10%` 3D/Blender:** Charge/current carriers (`make_path_flow`), traveling/standing AC waves (`make_path_wave`), and 90°-bending information packets (`make_signal_packets`) locked onto true geometry—plus optional `< 10%` `ThreeDScene` / Blender hero shots chosen automatically whenever spatial depth clarifies intuition (no user prompt needed).

Every video includes automatically:

- **Curiosity-Driven Socratic Storytelling & Human Prosody:** Opens from real engineering problems or surprising results back to first principles, staging visual questions and broken naive tests before equations emerge, voiced with varied human emotion presets (`inquisitive`, `curious`, `skeptical`, `wonder`, `revelation`)—zero robotic lecturing.
- **Sustained topic-locked visual pointers (`cue_mark` / `cue_focus`):** Highlights, underlines, circles, arrows, and braces driven by `WordBoundary` timestamps that hold onto each explained symbol until narration moves on.
- **Pen-on-Blackboard Derivations, Payoff Hook & Finale Synthesis Map (`lib/pen.py`):** Opens smoothly with the real-world meaning and takeaway (no upfront all-chapters dump), writes derivations/examples stroke-by-stroke on `#000000` with a minimal pen nib (**no hand image, no pointing arrows — 3B1B `cue_mark` shading**), and zooms out **at the finale** to merge every connected branch with a simple recap.
- **Single-codebase bilingual narration (`THEORY_LANG`, `bi_text`, `make_header`):** Calm, everyday English (`en-US-BrianMultilingualNeural`, guarded against AI-hype clichés via `AI_HYPE_PROSE`) and diacritized Arabic Fusha blending English technical terms (`ar-JO-TaimNeural`), generated free with Edge-TTS and calibrated prosody (`board`, `inquisitive`, `curious`, `thoughtful`, `wonder`).
- **Continuity Oracle, Cadence Check & Independent Reviewer (`review_scenes.py` + `inspect_film.py` + `reviewer.md`):** Measures per-boundary carry scores (`>= 0.50`), beat cadence contrast (`>= 2.5–3x`), smart stillness (`1.5–3.5s` calm reading holds vs `>= 3.5s` accidental freezes), `>= 16pt` legibility, Beat-1 audio, and 8-dimension defect checks via single-image contact sheets.
- **Reference Deconstructor (`analyze_ref.py`) & Hybrid Mastering (`master_film.py`):** Deconstructs any reference clip (or YouTube URL via optional `yt-dlp`) for pacing, stillness, and accent palette; masters with `--bloom 0.05`, optional `--shutter` motion blur, optional `--4k`, `--music <track>` or built-in sidechain-ducked felt piano, shared-room `>= 260 Hz` high-passed SFX with micro-varispeed, and `-3.0 dBTP` peak headroom.

## How to install theory explainer

Paste this into Antigravity, Claude Code, or your coding agent:

```text
Install the /theory-explainer skill globally from https://github.com/FadhlAlsabar/theory_explainer
```

Or install it with `npx`:

```sh
npx skills add FadhlAlsabar/theory_explainer --skill theory-explainer --global --yes
```

Prerequisites checked automatically by `scripts/check_env.py`:

- **[Python](https://www.python.org) 3.10+** with packages in `requirements.txt` (`manim`, `edge-tts`, `mutagen`, `numpy`, `scipy`, `pillow`).
- **[FFmpeg](https://ffmpeg.org) & FFprobe** for crossfades, optical bloom, optional shutter blur, Beat-1/LUFS checks, and mastering.
- **Optional:** LaTeX + `dvisvgm` (MiKTeX / TeX Live) for full `MathTex` equations, **[Blender](https://www.blender.org)** for sparing `< 10%` 3D hero shots, and **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** for downloading reference URLs in `analyze_ref.py`.

## How to use theory explainer

1. **Install.** Add the skill globally once.
2. **Prompt.** Give your agent any theory, lecture notes, paper, codebase, or reference video:

   ```text
   /theory-explainer explain Shannon entropy in English and Arabic with deep intuition
   ```

3. **Language Gate & Contract-First Swarm Build (default):** Before starting, the agent confirms whether you want **Arabic (Fusha)**, **English**, or **Both** (if not stated in your prompt). Then `@writer` locks `writer/studio_contract.json` while `@sound` pre-builds `sound/sfx/`; competing 2D-first acts (`@act1`–`@act3` for `<= 15m`, `@act1`–`@act2` for `> 15m`; or `single-agent` on request) write single-codebase `THEORY_LANG` scenes, prewarm audio (`--prewarm`), and clear `scripts/review_scenes.py` (`0` errors).
4. **Parallel QA & Bounded 2-Round Roast (`reviewer.md`):** Each act renders fast `480p15` primary-language drafts (`--disable_caching`), while `@reviewer` (8-dimension QA + per-act `< 10%` 3D gate) and `@director` (8 Hz continuity carry `>= 0.50` + creative framing roast) iterate for up to 2 roast rounds (longer only if `[CRITICAL]`) until `0` `[CRITICAL]` / `[MAJOR]` issues remain.
5. **Winning-Scenes-Only `1080p60` Render & Master (`master_film.py`):** `@director` picks winning cuts in `director/editorial_manifest.json` + bridges; only winning acts render selected scenes at `1080p60` (or `--4k`) in BOTH EN + AR; `@sound` masters `final/` (`--bloom 0.05`, ducked audio) and `@reviewer` signs off final contact sheets + `ffprobe` streams.

## Make it yours

Override obsidian `mood` (`classic`, `ember`, `cyber`, `thermal`), `custom_sfx_dir`, `bloom_opacity`, optional `bottom_wave`, `music_db`, or default voices in `~/.config/theory-explainer/style.json`. Every key is documented in [`reference.md`](skills/theory-explainer/reference.md).

## What's inside

- [`SKILL.md`](skills/theory-explainer/SKILL.md) — Default 6-role Studio Swarm workflow, core bilingual craft rules, and 6-stage pipeline.
- [`references/studio-swarm.md`](skills/theory-explainer/references/studio-swarm.md) — 6-role roster (`<= 15m`/`> 15m` act scaling), tiered models, `studio_contract.json` schema, and 4-phase choreography.
- [`references/onetake-craft.md`](skills/theory-explainer/references/onetake-craft.md) — Curiosity-driven Socratic inquiry, continuous carry transitions, cadence contrast, and reference deconstruction.
- [`references/gsap-motion.md`](skills/theory-explainer/references/gsap-motion.md) — GSAP-inspired ManimCE motion engine (`expo.in` curve tracers, `slow_mo`, `cubic_bezier`, staggers, `flip_layout`, interactive sliders).
- [`references/pen-and-chapter-map.md`](skills/theory-explainer/references/pen-and-chapter-map.md) — Arrow-free pen derivations (3B1B shading, no hand image), payoff-first hook, finale synthesis map, autonomous `< 10%` 3D option, and calm English voice.
- [`reference.md`](skills/theory-explainer/reference.md) — `lib/motion.py` + `lib/stage.py` API, obsidian moods, path-locked motion, sustained `cue_mark`, and `style.json` schema.
- [`reviewer.md`](skills/theory-explainer/reviewer.md) — 8-dimension Independent Video Reviewer rubric and mandatory defect fix-loop.
- [`eval.md`](skills/theory-explainer/eval.md) — Continuity oracle, smart stillness, cadence contrast, AST gates, and contact-sheet inspection rubric.
- [`lib/`](skills/theory-explainer/lib) — Reusable ManimCE modules (`motion.py`, `tts.py`, `stage.py`, `audio.py`).
- [`scripts/`](skills/theory-explainer/scripts) — Setup (`check_env.py`), reference analyzer (`analyze_ref.py`), AST auditor (`review_scenes.py`), bilingual builder (`build_video.py`), 8 Hz continuity/Beat-1 inspector (`inspect_film.py`), and cinema mastering pipeline (`master_film.py`).

## License

MIT.
