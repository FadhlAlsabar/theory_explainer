# GSAP-Inspired 3Blue1Brown Motion Playbook (`lib/motion.py`)

Bridges the expressiveness of `greensock/gsap-skills` directly into **pure `#000000` 3Blue1Brown ManimCE**—giving math curves, dot probes, vector fields, equations, and UI readouts fluid, purposeful, physical motion without gimmicks.

## 1. Easing Cheat-Sheet for 3Blue1Brown (`gsap_ease`)

Resolve any string or callable with `gsap_ease(spec)`:

| Ease Spec | Physical Feel | Best 3B1B Use |
| :--- | :--- | :--- |
| `"expo.in"` | Creeps softly near x-axis, then launches steeply upward | Exponential curve trace (`e^x`, compounding, chain reaction) |
| `"expo.out"` | Fast arrival settling crisply into focus | Arrivals, graph trace completions, `snap_expo_out` |
| `"expo.inOut"` | Symmetric exponential whip S-curve | Camera glides (`camera_glide`), proof morphs |
| `"power2.out"` / `"power3.inOut"` | Balanced acceleration & deceleration | General transitions, `flip_layout`, parameter sweeps |
| `"slow(0.5, 0.7)"` | Fast entry -> slow-motion hover -> crisp exit | Sweeping a slider past a resonance peak or critical point |
| `"back.out(1.4)"` | Gentle restrained overshoot settle | Physical needle / dial / slider landing |
| `"cubic-bezier(x1,y1,x2,y2)"` | Custom `CustomEase` curve | Custom dramatic ramp-to-launch curve (`0.75, 0, 0.95, 0.15`) |
| `"spring"` | Underdamped harmonic oscillator (`spring_rate`) | Physical mass-spring, RLC settle, switch bounce |

**Ban on Serious Math**: Zero screen shake (`CustomWiggle`), zero glitchy `ScrambleText`, zero cartoonish `bounce`, zero floating camera drift.

## 2. Pattern 1 — Exponential Takeoff Curve + Accelerating Dot (`make_curve_tracer`)

Make a curve trace organically—hugging the x-axis gently at first, then rocketing upward while its dot, drop lines, and tangent slope steepen together:

```python
ax = make_axes(x_range=[0, 4, 1], y_range=[0, 6, 1], x_length=6.4, y_length=3.6)
tracer = make_curve_tracer(
    ax,
    lambda x: 0.12 * math.exp(0.95 * x),
    x_range=(0.0, 4.0),
    color=CYAN,
    dot_color=GOLD,
    show_drop_lines=True,
    show_tangent=True,
)
self.add(ax, tracer["group"])
play_curve_trace(self, tracer, target_u=1.0, run_time=2.6, ease="expo.in")
# Inspect inflection / knee carefully later:
play_curve_trace(self, tracer, target_u=0.55, run_time=1.4, ease="slow(0.5, 0.7)")
tracer["cleanup"]()  # Always clear updaters before removing
```

## 3. Pattern 2 — Interactive Parameter Slider (`make_interactive_slider`)

Drive graphs, vectors, and live formulas from a single `ValueTracker` slider:

```python
k_val = ValueTracker(0.5)
slider = make_interactive_slider("Growth rate k", k_val, 0.2, 2.5, unit="/s", color=CYAN, accent=GOLD)
slider["group"].to_corner(UR, buff=0.45)

live_curve = always_redraw(lambda: ax.plot(lambda x: 0.2 * math.exp(k_val.get_value() * x), x_range=[0, 2.5], color=CYAN))
self.add(slider["group"], live_curve)

# Cruise slowly across the critical threshold (gsap SlowMo)
self.play(k_val.animate.set_value(2.2), run_time=2.4, rate_func=gsap_ease("slow(0.5, 0.7)"))
live_curve.clear_updaters()
slider["cleanup"]()
```

## 4. Pattern 3 — Center-Out Stagger, DrawSVG Pulse, Tangent Path & Layout FLIP

- **Directional Stagger (`stagger_play`)**: Ripple Fourier bars, matrix rows, or tree leaves outward from the middle (`from_mode="center"` or `"edges"`):
  ```python
  stagger_play(self, bars, lambda b: GrowFromEdge(b, DOWN), from_mode="center", total_stagger=0.40, ease="power3.out")
  ```
- **Travel Stroke Slice (`draw_stroke_segment`)**: Sweep a glowing highlight slice `(0, 0.22) -> (0.78, 1.0)` or progressively draw a curve `(0, 0) -> (0, 1)`:
  ```python
  self.play(draw_stroke_segment(curve_hi, from_start=0.0, from_end=0.18, start=0.82, end=1.0, ease="expo.in"))
  ```
- **Tangent-Locked Path Rider (`animate_along_path`)**: Rotate an arrow/probe cleanly along any curve:
  ```python
  self.play(animate_along_path(probe_arrow, curve, auto_rotate=True, run_time=1.8, ease="expo.in"))
  ```
- **Smooth Layout Reorder (`flip_layout`)**: Re-arrange surviving objects (`flip_layout(self, cards, [(pos1, 0.85), (pos2, 0.85)], ease="power3.inOut", from_mode="start")`) with zero slide-wipe resets.
- **Range Mapping (`remap`)**: Normalized GSAP `mapRange` (`remap(0, 100, -3.0, 3.0, clamp_out=True)` returns a reusable mapper function when `value=None`).

## 5. Mandatory Cleanup

Before removing any `make_curve_tracer`, `make_interactive_slider`, or `always_redraw` mobject, invoke `rig["cleanup"]()` / `mob.clear_updaters()` so `review_scenes.py` (`UNCLEANED_DECIMAL_UPDATER`) and render teardown stay completely clean.
