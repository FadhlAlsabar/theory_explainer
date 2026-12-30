# One-Take Motion Craft & Reference Deconstruction

Loaded on demand when planning open-ended concepts, designing continuous beat-to-beat carries, or matching a reference clip's pacing.

## 1. Conditional 3-Concept Pitch (Open-Ended Prompts Only)

When the prompt is open-ended (no fixed PDF/handout structure and no "just make it" instruction), pitch **3 genuinely different visual concepts** before scripting—never 3 copies of one card template:

| Concept Field | What to Specify |
| :--- | :--- |
| **Central Visual Idea** | One sentence about the *picture* (e.g., *one vector unfolds into the whole proof*, *one zoom from single qubit to gate array*, *causal chain where every collision triggers the next equation*). |
| **Hook Frame** | Opening visual on `#000000` obsidian in the first 3 seconds. |
| **Carry Thread** | The exact graphic element or anchor surviving from beat to beat and across scene boundaries. |
| **Obsidian Mood** | `classic` (Cyan/Gold), `ember` (Amber/Coral), `cyber` (Mint/Violet), or `thermal` (Red/Yellow) via `get_palette(mood)`. |
| **What It Rules Out** | What clichés this concept explicitly bans (e.g., "no card grids", "no axis swaps"). |

## 2. Curiosity-Driven Inquiry & Visual Questioning

Never recite theorems or definitions like a textbook or machine. Build every film as an active investigation that sparks genuine human curiosity:

- **Flexible Mystery-First Arc**: Open from either a **real problem/friction** (e.g., noisy transmission lines corrupting bits -> naive repetition breaks down -> *"How much information is actually inside a signal?"* -> *Surprise* -> *Entropy*) or an **intriguing final result unpacked backward** to first principles—climbing question-by-question so every formula arrives as an earned answer.
- **Socratic Visual Loop (`Question -> Naive Attempt -> Friction -> Intuition -> Formula`)**:
  1. **Spark (`inquisitive` / `curious`)**: Pose a sharp question (`?` / `؟`) while the canvas stages the puzzle visibly (dashed target silhouette, pulsing `?` probe, anomaly highlight, or unresolved symmetry).
  2. **Test (`skeptical` / `thoughtful`)**: Animate the naive/primitive attempt live so the viewer *sees* why it breaks or stalls—never skip straight to the final law.
  3. **Click (`wonder` / `revelation`)**: Morph the failing geometry continuously (`carry_morph` / `carry_iris`) into the core intuition, letting `MathTex` emerge *after* the visual insight clicks.
- **Zero Enumerated / Bulleted Lists**: Never turn an explanation into bullet points (`•`), numbered items (`1.`, `1)`, `Step 1:`), or checklist prose (*"first... second... third..."*). Weave ideas together continuously through cause-and-effect visuals and natural spoken transitions.
- **Human Non-Robotic Voice Delivery (EN & Arabic)**: Vary `emotion` presets across beats (`inquisitive`, `curious`, `skeptical`, `thoughtful`, `wonder`, `revelation`, `warm`) at a calm, unhurried pace (`-11%` to `-14%`, `post_wait=0.55s`) instead of fast flat lecturing. Use natural wondering bridges—English (*"Wait—why did that fail?"*, *"What happens if we push this to the limit?"*) and Arabic (*"لحظة... ليش فشل هذا الحل؟"* or *"طيب، لماذا لم ينجح هذا؟"*, *"ماذا لو جرّبنا...؟"*).
- **Simple, Calm, Fully Diacritized & Expressive Arabic (`ar-KW-FahedNeural`, `AR_EMOTION_PROSODY`)**: Write **full, accurate Arabic diacritics (التشكيل: `measure_tashkeel_ratio >= 0.55` floor, target `~0.80`)** on every spoken line so speech sounds warm, natural, and interactive rather than flat/stiff (`LOW_ARABIC_TASHKEEL`). Keep **zero raw digits or Latin words** (`AR_RAW_LATIN_OR_DIGIT`). Keep every scientific and engineering term exact (never water down terminology). Simplify only the surrounding Arabic prose into short, plain, direct sentences that any student understands immediately. Avoid stacked praise adjectives (never *"جميل ورائع وأنيق"*), poetic/dramatic metaphors (*"تهمس"*, *"اللعنة"*, *"مفاجأة صادمة"*), and literal English-to-Arabic translationese (*"بلا أدنى شك"*, *"من الجدير بالذكر"*).
- **Exam Problem-Solving & External Worked Examples**: For university lectures, explicitly teach *how* to solve every exam question type step by step (what to check first, fast shortcuts, verification sanity checks like `H c^T = 0`), transparently clarify any typos in source slides so students don't lose marks, and add Python-verified external worked problems alongside the lecturer's examples.
- **Visual-First Summarized Math & Bitstring Narration (EN & AR)**: Because the viewer can already read the screen clearly, never recite long bitstrings (`11011100111`), full matrix rows, long decimal lists, or repetitive multi-term arithmetic/log expansions symbol-by-symbol aloud. Frame/shade the item steadily (`cue_mark`) and either read just the opening 2–3 entries/first term (*"word A, starting with one-zero-one and so on"* / *"الكلمة إيه تبدأ بواحد صفر واحد وباقي البتات على الشاشة"*, *"نبدأ بالحد الأول ونكمل باقي الحدود بالطريقة نفسها"*) OR jump straight to highlighting and stating the difference or final result.
- **Explain Every Letter & Variable on First Appearance**: Never drop letters, symbols, or variables (`k`, `n`, `r`, `C`, `D`, `G`, `H`, `p`, etc.) assuming the viewer already remembers what they stand for. The very first time each symbol enters the scene, say its **plain meaning AND its role** (chosen constant, input, output, matrix, probability, or derived value) AND show a short label beside it on screen — for example in plain Arabic: *«الحَرْفُ كِي هُنَا عَدَدٌ ثَابِتٌ نَفْرِضُهُ نَحْنُ، يُمَثِّلُ عَدَدَ بِتَّاتِ البَيَانَاتِ الأَصْلِيَّةِ؛ وَآر هُوَ عَدَدُ بِتَّاتِ التَّكَافُؤِ المُضَافَةِ»* — and add a quick 2–3 word reminder whenever that symbol comes back in a later chapter.

## 3. Connected Wide-Canvas & Steady Focus (`lib/motion.py`, `lib/stage.py`)

When ideas, diagrams, or derivation steps are **genuinely connected**, park only the *related* pieces neatly on the wide `16:9` canvas — left, right, or top — in clean 3B1B composition (5–10 compact linked steps or 2–4 related visuals), and steer attention with **strictly ONE steady, non-flashing focus mode** at a time:
- **Mode A (`dim_shade` — Dim Background + Steady Soft Shade)**: `cue_mark(..., peers=..., focus_mode="dim_shade")` or `spotlight_focus(scene, active, peers, dim_opacity=0.22, scale_focus=1.0)`. Smoothly dims non-active linked diagrams/steps (preserving hollow shapes) while resting a quiet borderless shade on `active` at normal brightness.
- **Mode B (`bright_frame` — Un-Dimmed Background + Steady Brighten & Frame)**: `cue_mark(..., focus_mode="bright_frame", brighten=True)`. Leaves the surrounding canvas at full brightness while placing a steady outline/frame (and optional steady tint boost) on `active`.
- **Banned — Periodic Flashing / Pop-Forward Pulses**: **NEVER** combine both modes with flashing light, and **NEVER** fire `Indicate`, `Flash`, `ShowPassingFlash`, `Circumscribe`, or periodic 3–4s glowing sweeps/pop-forward jumps on equations or text.
- **`tuck_and_reveal(scene, existing, incoming, tuck_shift=UP*1.4, tuck_scale=0.82, tuck_opacity=0.32)`**: Lifts, shrinks, and dims completed *related* blocks upward or aside (left/right/top) while revealing the next step cleanly in the freed space.
- **When moving to a fresh, unrelated idea**: Do **not** force unrelated clutter onto one screen. Let old visuals exit naturally via smooth 3B1B animations and continuous carries (`carry_morph`, `carry_iris`, `carry_zoom_through`, `carry_gather_seal`, `camera_glide`).

## 4. Continuous Carry Transitions (`lib/motion.py`)

Never solve a beat change inside a scene with `FadeOut(*self.mobjects)` -> `FadeIn(next)`. Carry something live from the outgoing beat into the incoming one:

- **`carry_morph(scene, src, dst)`**: Transform a surviving symbol, shape, or sub-diagram directly into the next form (`whip_expo_in_out`).
- **`carry_iris(scene, anchor, next_group)`**: Expand the new diagram outward from an existing anchor's position (`snap_expo_out`).
- **`carry_zoom_through(scene, target, next_group)`**: Push `MovingCameraScene` straight through `target` into a deeper scale (`whip_expo_in_out` -> `snap_expo_out`).
- **`carry_gather_seal(scene, cast_group, final_mobj)`**: Collapse active diagram pieces cleanly into the concluding law or badge.
- **`carry_bracket_swap(scene, left_br, right_br, old_expr, new_expr)`**: Hold parentheses/brackets stationary while swapping expressions inside.

**Cross-Scene Anchor Handoff (Modular Scenes)**: End scene `s0N` with a crisp anchor positioned at clear coordinates (e.g., an isolated equation or glowing vector node at `ORIGIN`), and open `s0N+1` from that **exact same object/coordinate** so `master_film.py` crossfades feel like one unbroken take.

## 4. Measured Curves & Restrained 3B1B Camera

- Ban uniform `smooth` everywhere: use **`snap_expo_out`** (`t80 ~= 0.23`), **`whip_expo_in_out`**, **`spring_rate(...)`**, and **`gsap_ease(...)`** (`"expo.in"` for slow x-axis creep into exponential takeoff, `"slow(0.5, 0.7)"` for inflection pauses, `make_curve_tracer`, directional `stagger_play`, and `make_interactive_slider` — see [gsap-motion.md](./gsap-motion.md)).
- **Restrained 3B1B Camera**: Glide cleanly with `camera_glide(...)` / `camera_snap_to(...)` **only** when focus genuinely shifts scale or zone. **Zero** camera shake, **zero** handheld drift, and **zero** metronome left-right alternating reframing.
- **Smart Stillness, Silent-Motion Discovery Windows & Unhurried Pacing**: Do not rush from topic to topic. Give dense ideas generous **steady `2.0–8.0s` reading holds** (`inspect_film.py` allows up to `8.0s` before flagging `FREEZE`), AND weave **3–5 intentional Silent-Motion Visual Discovery Windows (`silent_motion_beat`, `2.0–4.0s`) per chapter** — after a short inviting spoken cue finishes, keep meaningful animation moving smoothly over quiet `-25.5 dB` piano so viewers observe and deduce the pattern themselves. **NEVER** inject fake periodic 3–4s light sweeps, header glints, or `Indicate` pulses just to trick freeze detectors!

## 5. Anti-Clip-Art & Hybrid Sound Restraint

- **No Stock Clip-Art**: Never represent concepts with generic clip-art (sprocket cards, confetti specks, lightbulbs, dollar signs, gears, play icons). Show the living subject itself (real phase space, vector fields, true waveforms, actual signal packets).
- **Sound Restraint & Quiet Music Default**: Use fewer SFX than beats; prefer the bundled 12-cue Real CC0 SFX pack (`assets/sfx/`, or topic-specific CC0 WAVs via `fetch_audio.py sfx` in `custom_sfx_dir`) with auto micro-varispeed (`play_sfx(self, "chalk")`), Openverse mood-matched documentary music at quiet **`--music-db -25.5`** (`~20 dB` quieter than speech during silent windows so music stays gentle and unobtrusive), and master below `-3.0 dBTP` (`alimiter=limit=0.68:level=false`).

## 6. Reference Video Deconstruction (`analyze_ref.py`)

Only when the user supplies a reference video or URL:
```powershell
python "<skill_dir>/scripts/analyze_ref.py" ref.mp4 --out ana/
```
Inspect `ana/ref_report.txt` + `ana/ref_sheet_00.png` to extract its stillness %, cut spacing, `cadence_ratio`, and accent palette, then mirror those timing dynamics inside `#000000` ManimCE scenes.
