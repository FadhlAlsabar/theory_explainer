# Studio Swarm Production Playbook (`swarm` Tool)

By default, `/theory-explainer` runs as a **mini Pixar x 3Blue1Brown Studio Swarm** via the native `swarm` tool. Instead of dedicating one agent solely to 3D, **every competing act owns the full film** on crisp `#000000` 2D ManimCE (`>= 90%`), while the `< 10%` 3D/Blender budget is centrally allocated in the Writer/Director contract.

## 1. Roster & Length-Based Scaling

**Language Gate First**: Before spawning any worker, ask the user whether they want the video in **Arabic (Fusha)**, **English**, **English visuals + Arabic voice** (`THEORY_LANG=en`, `THEORY_VOICE_LANG=ar_fusha`), or **Both** (unless they already explicitly specified the language in their prompt), and lock only the selected language(s) in `studio_contract.json` (`primary_draft_lang`, `voice_lang`, and `final_langs`).

Check requested target duration first (`<= 15 min` vs `> 15 min`):

| Role | Name | Model Tier | Target Duration | Workspace Ownership | Responsibility |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Director** | `@director` | Flagship (inherit) | Always | `director/` + `final/` | Editorial vision, creative roast, winner selection (`editorial_manifest.json`), transitions/bridges, final delivery. |
| **Writer** | `@writer` | Flagship reasoning for long/diacritized AR or exam math (lighter otherwise) | Always | `writer/` | Locks shared outline, chapter curiosity chain (`entry_hook_mode`, questions, naive tests, insights), symbol table, pacing budget, exam recipes + external problems, `silent_motion_windows`, and `< 10%` 3D hero slot in `studio_contract.json`. |
| **Sound** | `@sound` | Lighter/faster | Always | `sound/` + `final/` | Copies/curates Real CC0 SFX (`fetch_audio.py pack` + optional topic `sfx`), builds mood-matched Openverse documentary music bed (`fetch_audio.py music` -> `CREDITS.txt`), and runs final `master_film.py` vocal-pocket loudness/bloom mastering. |
| **Reviewer** | `@reviewer` | Flagship (inherit) | Always | Read-only + QA reports | Forensic 8-dimension QA ([`../reviewer.md`](../reviewer.md)), `review_scenes.py`, `inspect_film.py` Continuity Oracle, EN/AR math parity, strict `< 10%` 3D gate. |
| **Act 1** | `@act1` | Flagship (inherit) | Always | `act1/` | **Tactile Intuition & Living Simulation** lens (when `> 15 min`, also blends Real-World Systems & Edge Cases). |
| **Act 2** | `@act2` | Flagship (inherit) | Always | `act2/` | **Pure 3Blue1Brown Geometric Proof & Continuous Algebraic Morphs** lens (all carries/transforms crisp 2D). |
| **Act 3** | `@act3` | Flagship (inherit) | `<= 15 min` only | `act3/` | **Real-World Systems, Edge Cases & Visual Synthesis** lens. (Omitted when `> 15 min` to keep long films tight and token-efficient.) |
| **Monitor** | `@monitor` | Lighter/faster | Optional | Read-only board | Spawn only when `swarm_monitor` skill is installed to nudge stalled turns. |

**Tiered Model & Coordinator Discipline**:
- Query `swarm{action:"models"}` once before spawning (unless the user explicitly specified models).
- Pin **`@director`**, **`@reviewer`**, **`@writer`** (for long diacritized Arabic scripts & exam-heavy university lectures), and **`@act1`..`@act3`** (or `@act1`..`@act2` if `> 15 min`) to the **user's active flagship model** (omit `model` in `swarm{action:"add"}` to inherit; explicitly pin `Gemini Neon (XHigh)` when requested).
- Pin **`@sound`** and **`@monitor`** (and `@writer` on short simple English runs) to a **lighter/faster model** from `swarm{action:"models"}` to save quota.
- Never silently switch workers onto unrelated third-party quota if capacity is exhausted.
- Load `swarm_pane` before adding workers if available (`plan.json` + `open_board` at the end of the spawn turn).

## 2. Subject-Agnostic Differentiation & Strict `< 10%` 3D Rule

- **Shared Backbone, Distinct Lenses**: Every competing act follows the exact chapter numbering, variable names, sign conventions, and EN/AR phrasing in `writer/studio_contract.json` so `@director` can cherry-pick scenes seamlessly across acts without notation whiplash. Each act differentiates through its **visual carry metaphor**, **diagram geometry**, and **worked intuition**.
- **Pure 2D Default Across All Acts**: `>= 90%` of every film uses vector ManimCE on `#000000` with continuous `lib/motion.py` carries, path-locked physics, and `cue_mark` highlights.
- **Controlled `< 10%` 3D Hero Budget**:
  - No act spawns ad-hoc 3D scenes on its own.
  - `@writer` and `@director` **proactively decide** (without waiting for the user to ask for 3D) whether one explicit `"hero_3d_slot"` in `studio_contract.json` adds genuine spatial clarity (total 3D runtime strictly `< 10%`, typically `5%–8%`, optional `0%` when pure 2D is clearer).
  - Only the assigned act builds that single 3D hero beat (Blender Cycles / Manim 3D camera); all other chapters remain pure 2D.
  - `@reviewer` enforces `< 10%` 3D on **every individual act** AND on the **final merged cut**.

## 3. Shared Contract Schema (`writer/studio_contract.json`)

```json
{
  "topic": "string",
  "slug": "string",
  "target_minutes": 10,
  "entry_hook_mode": "problem_first | result_back_to_basics",
  "opening_payoff_hook": "Real-world value & clear takeaway promised smoothly at start (NO upfront chapter dump)",
  "finale_synthesis_map": true,
  "active_acts": ["act1", "act2", "act3"],
  "primary_draft_lang": "en",
  "final_langs": ["en", "ar_fusha"],
  "symbol_table": [
    {
      "symbol": "k",
      "meaning_en": "Number of original message/data bits (fixed design parameter we choose)",
      "meaning_ar": "عَدَدُ بِتَّاتِ البَيَانَاتِ الأَصْلِيَّةِ (عَدَدٌ ثَابِتٌ نَفْرِضُهُ نَحْنُ)",
      "role": "chosen_constant | input | output | matrix | probability | derived",
      "first_beat": "ch01_k_def"
    }
  ],
  "chapters": [
    {
      "id": "ch01_hook",
      "scene_file": "s01_hook.py",
      "title_en": "...",
      "opening_question": "Genuine curiosity question posed before the math lands?",
      "naive_attempt": "Primitive intuitive attempt shown failing or hitting friction on screen",
      "aha_insight": "Intuitive visual breakthrough that earns the equation",
      "target_sec": 60,
      "carry_anchor": "shared coordinate / symbol surviving into next chapter",
      "is_3d_hero": false
    }
  ],
  "hero_3d_slot": {
    "enabled": true,
    "chapter_id": "ch03_example",
    "assigned_act": "act1",
    "max_3d_pct": 9.0,
    "purpose": "Single physical intuition beat where 3D depth clarifies geometry"
  }
}
```

## 4. Four-Phase Choreography & Board Protocol

```text
Phase 1 (Contract & Prep)    @writer locks contract -> @sound builds sfx/ -> @director preps rubric
Phase 2 (Parallel Build)     @act1..@actN write single-codebase THEORY_LANG scenes -> 480p15 primary draft
Phase 3 (2-Round Roast)      @reviewer + @director run QA & roast (max 2 rounds unless [CRITICAL]) -> 0 crit / 0 maj
Phase 4 (Winners & Master)   @director picks winners -> Winners render 1080p60 EN+AR -> @sound masters -> done
```

### Phase 1 — Parallel Contract & Audio Setup
1. `@writer` authors `writer/studio_contract.json` (matching the `<= 15m` / `> 15m` act count, symbols, carry anchors, `silent_motion_windows`, exam recipes + verified external examples, and `hero_3d_slot` `< 10%`), runs `review_scenes.py` (`tashkeel >= 0.55`, 0 filler/verbose-math/digit warnings) + `prewarm_scripts` (built-in truncation & empty-WB guard), and posts `@all [contract-ready]`.
2. In parallel, `@sound` runs `fetch_audio.py pack --out sound/sfx/` (plus optional topic-specific `fetch_audio.py sfx --query ...`) and `fetch_audio.py music --mood <mood> --out sound/` to prepare `sound/music_bed.wav`, `sound/CREDITS.txt`, and `sound/mix_profile.json` (vocal-pocket ducking quiet **`-25.5 dB`**, `-24..-14 LUFS`, `-3.0 dBTP`), then posts `@director [sound-ready]`.
3. `@director` confirms the contract or asks `@writer` for tighter carry anchors before acts start coding scenes.

### Phase 2 — Single-Codebase Build & Fast `480p15` Drafts
Once `[contract-ready]` lands, `@act1`, `@act2`, and (if `<= 15m`) `@act3` work strictly inside their own directories (`act1/`, `act2/`, `act3/`):
1. Write clean single-codebase scenes driven by `THEORY_LANG` (and optional `THEORY_VOICE_LANG=ar_fusha` for English visuals + Arabic voice), prewarm Edge-TTS narration with `--prewarm` (built-in truncation & zero-word guard), and attach the shared `sound/sfx/` cues lightly (`sfx < beat_count`). Weave **3–5 intentional `silent_motion_beat` discovery windows (`2.0–4.0s`) per chapter** where voice finishes cleanly while motion continues unfolding over quiet `-25.5 dB` piano. Open `ch01` smoothly with a **real-world payoff hook** and close the final chapter by zooming out via `make_chapter_map` + `zoom_back_to_chapter_map`. For derivations and worked examples (including step-by-step exam recipes & verified external problems), use **`lib/handwriting.py`** (`ScrollingBlackboard`, `show_pen=False`, keep `&`/`:`/raw `->`/subscripts out of `write_line()`, set `hdr.set_z_index(15)` on `layout="custom"`), highlighting with `board.box_result` or **steady, non-flashing** `cue_mark(..., hold=True)` (`dim_shade` OR `bright_frame`). Enforce **zero bullet/numbered lists**, unhurried pacing, plain everyday English (`en-US-BrianMultilingualNeural`), and **fully diacritized (`>= 0.55` floor, `~0.80` target), expressive (`AR_EMOTION_PROSODY`), simple filler-free Arabic** (`ar-KW-FahedNeural`, zero raw digits/Latin words, zero literal EN→AR calques) so `review_scenes.py` emits zero `MONOTONE_LECTURE`, `FLAT_EMOTION_DELIVERY`, `AI_HYPE_PROSE`, `AR_FILLER_HYPE_PROSE`, `VERBOSE_MATH_RECITATION`, `LOW_ARABIC_TASHKEEL`, `AR_RAW_LATIN_OR_DIGIT`, `VISIBLE_PEN_NIB`, `FLASH_PULSE_FOCUS`, `ENUMERATED_LIST`, or `ENUMERATED_NARRATION` warnings.
2. Run headless static audit (`review_scenes.py`) before rendering.
3. Render fast drafts into **isolated per-scene `--media_dir`** folders (`actN/m_draft_sXX` — prevents MiKTeX `.dvi` lock collisions during parallel builds!) at `-ql --fps 15 --disable_caching` (~`480p15`).
4. Run `inspect_film.py` (`--fps 8` Continuity Oracle + contact sheets + `read_file` inspection) to self-verify before posting `@director @reviewer [draft-ready] <act_id> <manifest_path>`.

### Phase 3 — Bounded 2-Round Review & Roast Loop
On each `[draft-ready]`:
1. `@reviewer` runs the full 8-dimension audit ([`../reviewer.md`](../reviewer.md)) on contact sheets, `inspect_film.py` telemetry, math signs/subscripts, EN/AR parity, and `< 10%` 3D compliance, tagging every issue `[CRITICAL]`, `[MAJOR]`, or `[MINOR]` with exact `file:line @ timestamp`.
2. `@director` watches the contact sheets and `inspect_film.py` continuity output in parallel and adds creative direction notes (weak carry transitions, lifeless framing, missing visual anchors, rushed payoff).
3. `@director` sends one combined `@<act_id> [roast]` message merging forensic defects and creative notes.
4. The act fixes flagged items (addressing all `[CRITICAL]`/`[MAJOR]` items and polishing `[MINOR]` notes), re-runs `review_scenes.py`, re-renders touched scenes at `480p15` (`--disable_caching`), re-inspects via `inspect_film.py`, and posts `@director @reviewer [draft-ready]`.
5. **Bounded 2-Round Cap**: Every act gets at least 1 combined roast and is capped at **max 2 revision rounds** unless a `[CRITICAL]` defect remains (which always blocks shipping even beyond 2 rounds), until `@reviewer` + `@director` sign off `@<act_id> [approved] (0 critical, 0 major)`.

### Phase 4 — Winner Selection, Bilingual `1080p60` Render & Final Master
1. `@director` scores approved chapters across acts, writes `director/editorial_manifest.json` picking the strongest chapter cuts, renders any tiny visual bridge clips in `director/` (if needed to preserve unbroken object carry across selected cuts), and posts `@reviewer [manifest-check]` + `@all [render-winners]` listing **only the selected winning chapter IDs per act**.
2. **Winning-Scenes-Only High-Res Render**: Only acts with selected chapters render **their winning scenes** into isolated per-scene dirs (`actN/m_1080p_sXX` -> copy to canonical `m_ar_1080p/`) at `1080p60` (or `4K` with `--4k`, `--disable_caching`). If a single Cairo 3D hero scene (`EdgeThreeDVoiceoverScene`) projects `> 60 min` at native 60fps, render native `1920x1080 @ 20fps` and conform cleanly to `60/1 fps` (`ffmpeg -vf fps=60 -c:v libx264 -crf 15`). Post `@sound @reviewer [winners-rendered]`.
3. `@sound` assembles and masters via `master_film.py` (`--bloom 0.05`, `--music-source openverse`, `--mood <mood>`, quiet **`--music-db -25.5`**, `-3.0 dBTP`) into `final/`, carrying `CREDITS.txt` + `audio_credits.json`, then posts `@reviewer @director [master-ready]`.
4. `@reviewer` performs final release verification on `final/` (`ffprobe`, Beat-1 audio, `inspect_film.py` contact sheets via `read_file`, `< 10%` 3D share) and posts `VERDICT: PASS (0 critical, 0 major)`.
5. `@director` delivers paths + verification metrics to `@coordinator [done]`.
