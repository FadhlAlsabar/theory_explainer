"""
Studio 48kHz stereo sound design, Real CC0 SFX cleaning, Openverse documentary music beds,
and sidechain-ducked vocal-pocket mastering for theory-explainer.

Exports (100% backward-compatible with v2.0 + new v2.2 Openverse/Real-SFX API):
  - Real SFX: REAL_SFX_CUES, clean_real_sfx, fetch_real_sfx, generate_sfx_pack, make_varispeed_wav
  - Music Beds: prepare_music_bed, generate_documentary_score, resolve_music_bed, generate_ambient_piano_score
  - Mastering: build_master_audio_filter, master_video_with_ambient_score
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import numpy as np
from scipy.signal import butter, lfilter, sosfiltfilt

SAMPLE_RATE = 48000
SKILL_DIR = Path(__file__).resolve().parents[1]
BUNDLED_SFX_DIR = SKILL_DIR / "assets" / "sfx"

REAL_SFX_CUES: tuple[str, ...] = (
    "pop",
    "whoosh",
    "tick",
    "chime",
    "chalk",
    "noise_burst",
    "swell",
    "pulse_hit",
    "click_soft",
    "scribble",
    "spark",
    "page_turn",
)

# Default mood music parameters for rhythmic documentary offline fallback
_DOC_MOOD_PRESETS: dict[str, dict[str, Any]] = {
    "classic": {
        "bpm": 88.0,
        "chords": [
            (146.83, [220.00, 261.63, 329.63, 349.23, 440.00]),  # Dm9
            (116.54, [220.00, 293.66, 349.23, 440.00, 523.25]),  # Bbmaj9
            (174.61, [261.63, 329.63, 440.00, 523.25, 659.25]),  # Fmaj9
            (130.81, [220.00, 293.66, 392.00, 440.00, 587.33]),  # C6/9
        ],
        "pad_lp_hz": 1250.0,
        "motif_brightness": 0.22,
        "pulse_gain": 0.20,
        "shaker_gain": 0.022,
    },
    "ember": {
        "bpm": 84.0,
        "chords": [
            (110.00, [164.81, 220.00, 246.94, 329.63, 392.00]),  # Am9
            (87.31,  [174.61, 220.00, 261.63, 329.63, 440.00]),  # Fmaj7
            (130.81, [196.00, 246.94, 293.66, 392.00, 493.88]),  # Cmaj9
            (98.00,  [196.00, 246.94, 293.66, 329.63, 440.00]),  # G6
        ],
        "pad_lp_hz": 1050.0,
        "motif_brightness": 0.16,
        "pulse_gain": 0.18,
        "shaker_gain": 0.018,
    },
    "cyber": {
        "bpm": 96.0,
        "chords": [
            (110.00, [220.00, 261.63, 329.63, 392.00, 493.88]),  # Am9
            (130.81, [246.94, 293.66, 329.63, 392.00, 523.25]),  # Cmaj9
            (98.00,  [196.00, 246.94, 293.66, 392.00, 493.88]),  # G6/9
            (87.31,  [174.61, 220.00, 261.63, 329.63, 440.00]),  # Fmaj9
        ],
        "pad_lp_hz": 1550.0,
        "motif_brightness": 0.30,
        "pulse_gain": 0.24,
        "shaker_gain": 0.028,
    },
    "thermal": {
        "bpm": 92.0,
        "chords": [
            (146.83, [220.00, 261.63, 293.66, 349.23, 440.00]),  # Dm7
            (130.81, [196.00, 261.63, 293.66, 392.00, 440.00]),  # Csus2
            (116.54, [174.61, 233.08, 293.66, 349.23, 440.00]),  # Bbmaj7
            (110.00, [164.81, 220.00, 261.63, 329.63, 392.00]),  # Am7
        ],
        "pad_lp_hz": 1180.0,
        "motif_brightness": 0.20,
        "pulse_gain": 0.25,
        "shaker_gain": 0.024,
    },
}


# ---------------------------------------------------------------------------
# Core DSP Helpers
# ---------------------------------------------------------------------------
def _write_stereo_wav(path: Path, left: np.ndarray, right: np.ndarray) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    stereo = np.clip(np.stack([left, right], axis=1), -0.98, 0.98)
    pcm = np.round(stereo * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())
    return path


def _lowpass(sig: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    b, a = butter(order, min(0.95, cutoff_hz / (SAMPLE_RATE / 2.0)), btype="low")
    return lfilter(b, a, sig)


def _highpass(sig: np.ndarray, cutoff_hz: float = 260.0, order: int = 2) -> np.ndarray:
    b, a = butter(order, max(0.001, cutoff_hz / (SAMPLE_RATE / 2.0)), btype="high")
    return lfilter(b, a, sig)


def _bandpass(sig: np.ndarray, low_hz: float, high_hz: float, order: int = 2) -> np.ndarray:
    nyq = SAMPLE_RATE / 2.0
    b, a = butter(order, [max(0.001, low_hz / nyq), min(0.95, high_hz / nyq)], btype="band")
    return lfilter(b, a, sig)


def _sos_highpass(sig: np.ndarray, cutoff_hz: float = 260.0, order: int = 4) -> np.ndarray:
    if len(sig) < 32 or cutoff_hz <= 0:
        return sig
    sos = butter(order, max(0.0005, min(0.95, cutoff_hz / (SAMPLE_RATE / 2.0))), btype="highpass", output="sos")
    padlen = min(len(sig) - 1, 3 * (2 * len(sos) + 1))
    return sosfiltfilt(sos, sig, padlen=padlen)


def _sos_lowpass(sig: np.ndarray, cutoff_hz: float = 11000.0, order: int = 3) -> np.ndarray:
    if len(sig) < 32 or cutoff_hz >= SAMPLE_RATE / 2.0 - 100.0:
        return sig
    sos = butter(order, max(0.005, min(0.95, cutoff_hz / (SAMPLE_RATE / 2.0))), btype="lowpass", output="sos")
    padlen = min(len(sig) - 1, 3 * (2 * len(sos) + 1))
    return sosfiltfilt(sos, sig, padlen=padlen)


def _reverb_stereo(sig: np.ndarray, wet: float = 0.25) -> tuple[np.ndarray, np.ndarray]:
    taps_l = [(0.023, 0.42), (0.047, 0.31), (0.089, 0.22), (0.143, 0.14)]
    taps_r = [(0.029, 0.40), (0.053, 0.30), (0.097, 0.20), (0.157, 0.13)]
    out_l = sig.copy()
    out_r = sig.copy()
    for delay_s, g in taps_l:
        d = int(delay_s * SAMPLE_RATE)
        if d < len(sig):
            out_l[d:] += sig[:-d] * g * wet
    for delay_s, g in taps_r:
        d = int(delay_s * SAMPLE_RATE)
        if d < len(sig):
            out_r[d:] += sig[:-d] * g * wet
    return out_l, out_r


def _reverb_stereo_pair(left: np.ndarray, right: np.ndarray, wet: float = 0.16) -> tuple[np.ndarray, np.ndarray]:
    """Apply subtle unified obsidian early-reflection stereo room to a stereo pair."""
    if wet <= 0.0:
        return left.copy(), right.copy()
    taps_l = [(0.019, 0.38), (0.041, 0.27), (0.079, 0.18), (0.127, 0.11)]
    taps_r = [(0.024, 0.36), (0.049, 0.26), (0.088, 0.17), (0.139, 0.10)]
    out_l = left.copy()
    out_r = right.copy()
    n = len(left)
    for delay_s, g in taps_l:
        d = int(round(delay_s * SAMPLE_RATE))
        if d < n:
            out_l[d:] += (0.78 * left[:-d] + 0.22 * right[:-d]) * (g * wet)
    for delay_s, g in taps_r:
        d = int(round(delay_s * SAMPLE_RATE))
        if d < n:
            out_r[d:] += (0.78 * right[:-d] + 0.22 * left[:-d]) * (g * wet)
    return out_l, out_r


def _soft_fade_edges(sig: np.ndarray, attack_ms: float = 3.0, release_ms: float = 25.0) -> np.ndarray:
    out = sig.copy()
    n = len(out)
    if n < 16:
        return out
    n_att = min(n // 3, max(4, int(round(SAMPLE_RATE * attack_ms / 1000.0))))
    n_rel = min(n // 2, max(8, int(round(SAMPLE_RATE * release_ms / 1000.0))))
    out[:n_att] *= 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, n_att)))
    out[-n_rel:] *= 0.5 * (1.0 + np.cos(np.pi * np.linspace(0.0, 1.0, n_rel)))
    return out


def _decode_stereo_f64(src_audio: Path, max_seconds: float | None = None) -> np.ndarray:
    """Decode any FFmpeg-readable audio file into (N, 2) float64 @ 48 kHz."""
    cmd = ["ffmpeg", "-v", "error", "-i", str(src_audio)]
    if max_seconds is not None and max_seconds > 0:
        cmd += ["-t", f"{max_seconds:.3f}"]
    cmd += ["-f", "f32le", "-ac", "2", "-ar", str(SAMPLE_RATE), "pipe:1"]
    raw = subprocess.check_output(cmd)
    if not raw:
        raise RuntimeError(f"FFmpeg decoded 0 samples from {src_audio}")
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def _measure_lufs(audio_path: Path) -> float | None:
    """Measure integrated EBU R128 loudness (LUFS) via FFmpeg."""
    proc = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", str(audio_path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True,
        text=True,
        errors="replace",
    )
    matches = re.findall(r"I:\s+(-?[\d.]+)\s+LUFS", proc.stderr)
    return float(matches[-1]) if matches else None


def _equal_power_join(a: np.ndarray, b: np.ndarray, xfade_n: int) -> np.ndarray:
    """Join two (N, 2) arrays with an equal-power cos/sin crossfade of `xfade_n` samples."""
    x = max(0, min(int(xfade_n), len(a) // 2, len(b) // 2))
    if x == 0:
        return np.concatenate([a, b], axis=0)
    theta = np.linspace(0.0, np.pi / 2.0, x, endpoint=False)[:, None]
    seam = a[-x:] * np.cos(theta) + b[:x] * np.sin(theta)
    return np.concatenate([a[:-x], seam, b[x:]], axis=0)


def _close_loop_equal_power(buf: np.ndarray, xfade_n: int) -> np.ndarray:
    """Fold tail `buf[-xfade_n:]` into head `buf[:xfade_n]` for a click-free seamless loop."""
    x = max(0, min(int(xfade_n), len(buf) // 4))
    if x == 0:
        return buf
    core_len = len(buf) - x
    theta = np.linspace(0.0, np.pi / 2.0, x, endpoint=False)[:, None]
    out = buf[:core_len].copy()
    tail = buf[core_len : core_len + x]
    out[:x] = tail * np.cos(theta) + out[:x] * np.sin(theta)
    return out


# ---------------------------------------------------------------------------
# Varispeed & Real CC0 SFX Cleaning / Fetching / Pack Loading
# ---------------------------------------------------------------------------
def make_varispeed_wav(src_wav: Path, out_wav: Path, ratio: float = 1.0) -> Path:
    """Resample a stereo/mono 16-bit WAV by `ratio` (e.g. 0.96..1.04) to prevent robotic lockstep."""
    out_wav = Path(out_wav)
    if out_wav.exists():
        return out_wav
    with wave.open(str(src_wav), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32767.0
    if ch == 2:
        data = data.reshape(-1, 2)
    else:
        data = np.stack([data, data], axis=1)
    n_in = len(data)
    r = max(0.75, min(1.35, float(ratio)))
    n_out = max(16, int(round(n_in / r)))
    x_old = np.linspace(0.0, 1.0, n_in)
    x_new = np.linspace(0.0, 1.0, n_out)
    left = np.interp(x_new, x_old, data[:, 0])
    right = np.interp(x_new, x_old, data[:, 1])
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    stereo = np.clip(np.stack([left, right], axis=1), -0.98, 0.98)
    pcm = np.round(stereo * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def _select_best_window(stereo: np.ndarray, target_n: int) -> np.ndarray:
    """Choose the cleanest, most evenly active `target_n`-sample window from a long foley recording."""
    n = len(stereo)
    if n <= target_n:
        return stereo
    mono = 0.5 * (stereo[:, 0] + stereo[:, 1])
    win = max(256, SAMPLE_RATE // 40)  # 25ms energy frames
    n_frames = n // win
    if n_frames < 8:
        return stereo[:target_n]
    rms = np.sqrt(np.mean(mono[: n_frames * win].reshape(n_frames, win) ** 2, axis=1))
    seg_frames = max(1, target_n // win)
    best_score = -1.0
    best_start = 0
    for f0 in range(0, max(1, n_frames - seg_frames + 1)):
        chunk = rms[f0 : f0 + seg_frames]
        mean_e = float(np.mean(chunk))
        if mean_e <= 1e-6:
            continue
        # Favor steady, active texture without dead gaps or isolated pops
        cv = float(np.std(chunk) / mean_e)
        score = mean_e / (0.65 + cv)
        if score > best_score:
            best_score = score
            best_start = f0 * win
    return stereo[best_start : best_start + target_n]


def clean_real_sfx(
    src_audio: Path,
    out_wav: Path,
    *,
    max_dur_s: float = 1.6,
    highpass_hz: float = 260.0,
    lowpass_hz: float = 11000.0,
    target_peak_dbfs: float = -13.5,
    room_wet: float = 0.14,
    trim_silence: bool = True,
    extract_best_window: bool = False,
    attack_ms: float = 3.0,
    release_ms: float = 40.0,
    pitch_ratio: float = 1.0,
) -> Path:
    """
    Studio-clean a recorded CC0 audio file into a crisp 48kHz stereo 16-bit WAV:
      - optional best-window extraction for long foley recordings (e.g. chalk)
      - silence trimming (< -40 dB rel peak) + hard cap to max_dur_s
      - optional varispeed/pitch_ratio shaping
      - zero-phase sosfiltfilt HPF + gentle LPF
      - unified subtle obsidian stereo room
      - DC removal + exact peak normalization (zero clipping)
    """
    stereo = _decode_stereo_f64(Path(src_audio))
    if abs(float(pitch_ratio) - 1.0) > 1e-3:
        r = max(0.5, min(2.0, float(pitch_ratio)))
        n_in = len(stereo)
        n_out = max(64, int(round(n_in / r)))
        xo = np.linspace(0.0, 1.0, n_in)
        xn = np.linspace(0.0, 1.0, n_out)
        stereo = np.stack([np.interp(xn, xo, stereo[:, 0]), np.interp(xn, xo, stereo[:, 1])], axis=1)

    max_n = max(int(0.04 * SAMPLE_RATE), int(round(max_dur_s * SAMPLE_RATE)))

    if extract_best_window and len(stereo) > max_n:
        stereo = _select_best_window(stereo, max_n)
    else:
        if trim_silence and len(stereo) > 256:
            peak_env = np.max(np.abs(stereo), axis=1)
            max_pk = float(np.max(peak_env))
            if max_pk > 1e-7:
                thresh = max_pk * 0.01  # -40 dB relative to peak
                idx = np.flatnonzero(peak_env >= thresh)
                if len(idx) > 0:
                    pad_head = int(0.004 * SAMPLE_RATE)
                    pad_tail = int(0.025 * SAMPLE_RATE)
                    s0 = max(0, int(idx[0]) - pad_head)
                    s1 = min(len(stereo), int(idx[-1]) + pad_tail)
                    if s1 - s0 >= int(0.03 * SAMPLE_RATE):
                        stereo = stereo[s0:s1]
        if len(stereo) > max_n:
            stereo = stereo[:max_n]

    # Ensure minimum 40ms length for click-free fade & playback
    min_n = int(0.045 * SAMPLE_RATE)
    if len(stereo) < min_n:
        pad = np.zeros((min_n - len(stereo), 2), dtype=np.float64)
        stereo = np.concatenate([stereo, pad], axis=0)

    left = stereo[:, 0] - np.mean(stereo[:, 0])
    right = stereo[:, 1] - np.mean(stereo[:, 1])

    left = _sos_highpass(left, highpass_hz, order=4)
    right = _sos_highpass(right, highpass_hz, order=4)
    left = _sos_lowpass(left, lowpass_hz, order=3)
    right = _sos_lowpass(right, lowpass_hz, order=3)

    left = _soft_fade_edges(left, attack_ms=attack_ms, release_ms=release_ms)
    right = _soft_fade_edges(right, attack_ms=attack_ms, release_ms=release_ms)

    left, right = _reverb_stereo_pair(left, right, wet=room_wet)

    # Post-room high-pass prevents low-end mud from early reflections
    left = _sos_highpass(left - np.mean(left), highpass_hz, order=2)
    right = _sos_highpass(right - np.mean(right), highpass_hz, order=2)
    left = _soft_fade_edges(left, attack_ms=min(attack_ms, 4.0), release_ms=min(release_ms, 60.0))
    right = _soft_fade_edges(right, attack_ms=min(attack_ms, 4.0), release_ms=min(release_ms, 60.0))

    peak = float(max(np.max(np.abs(left)), np.max(np.abs(right))))
    if peak > 1e-8:
        target_lin = 10.0 ** (float(target_peak_dbfs) / 20.0)
        gain = target_lin / peak
        left *= gain
        right *= gain

    return _write_stereo_wav(Path(out_wav), left, right)


def fetch_real_sfx(
    query: str,
    name: str,
    out_dir: Path,
    *,
    max_dur_s: float = 1.6,
    highpass_hz: float = 260.0,
    target_peak_dbfs: float = -13.5,
    room_wet: float = 0.14,
    extract_best_window: bool = False,
) -> tuple[Path, dict[str, Any]]:
    """Fetch a CC0 real SFX from Openverse (Freesound), clean it to 48kHz stereo WAV, and return (path, credit)."""
    from .openverse import download_openverse_audio, search_openverse_audio

    hits = search_openverse_audio(query, kind="sfx", license_filter="cc0", source="freesound", page_size=8)
    if not hits:
        raise RuntimeError(f"No Openverse CC0 SFX found for query: {query!r}")
    last_exc: Exception | None = None
    for item in hits:
        try:
            raw_path = download_openverse_audio(item)
            out_wav = Path(out_dir) / f"{name}.wav"
            clean_real_sfx(
                raw_path,
                out_wav,
                max_dur_s=max_dur_s,
                highpass_hz=highpass_hz,
                target_peak_dbfs=target_peak_dbfs,
                room_wet=room_wet,
                extract_best_window=extract_best_window,
            )
            credit = dict(item)
            credit["role"] = f"sfx:{name}"
            return out_wav, credit
        except Exception as exc:
            last_exc = exc
    raise RuntimeError(f"Failed fetching/cleaning real SFX for {query!r}: {last_exc}")


def _synthesize_procedural_sfx_cue(name: str, out_path: Path, rng: np.random.Generator) -> Path:
    """High-passed (>=260 Hz, >=120 Hz for pulse_hit) procedural fallback for any missing cue."""
    if name == "pop":
        t = np.linspace(0, 0.12, int(SAMPLE_RATE * 0.12), endpoint=False)
        freq = 440.0 + 180.0 * np.exp(-t / 0.012)
        phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
        sig = (np.sin(phase) + 0.22 * np.sin(2.0 * phase)) * np.exp(-t / 0.024)
        sig = _highpass(sig * np.minimum(1.0, t / 0.003) * 0.24, 260.0)
        l, r = _reverb_stereo(sig, wet=0.14)
        return _write_stereo_wav(out_path, l, r)

    if name == "whoosh":
        n = int(SAMPLE_RATE * 0.38)
        t = np.linspace(0, 0.38, n, endpoint=False)
        noise = rng.normal(0, 1, n)
        low = _bandpass(noise, 260.0, 820.0, order=2)
        mid = _bandpass(noise, 360.0, 1600.0, order=2)
        env = np.sin(np.pi * t / 0.38) ** 1.7
        sig = (0.70 * low + 0.35 * mid) * env * 0.16
        l, r = _reverb_stereo(sig, wet=0.18)
        return _write_stereo_wav(out_path, l, np.roll(r, int(0.006 * SAMPLE_RATE)) * 0.95)

    if name == "tick":
        t = np.linspace(0, 0.055, int(SAMPLE_RATE * 0.055), endpoint=False)
        body = np.sin(2.0 * np.pi * 1180.0 * t) * np.exp(-t / 0.007)
        click = _bandpass(rng.normal(0, 1, len(t)), 900.0, 2600.0) * np.exp(-t / 0.004)
        sig = _highpass((0.75 * body + 0.25 * click) * np.minimum(1.0, t / 0.001) * 0.20, 280.0)
        l, r = _reverb_stereo(sig, wet=0.12)
        return _write_stereo_wav(out_path, l, r)

    if name == "click_soft":
        t = np.linspace(0, 0.08, int(SAMPLE_RATE * 0.08), endpoint=False)
        body = np.sin(2.0 * np.pi * 760.0 * t) * np.exp(-t / 0.011)
        sig = _highpass(body * np.minimum(1.0, t / 0.002) * 0.18, 260.0)
        l, r = _reverb_stereo(sig, wet=0.14)
        return _write_stereo_wav(out_path, l, r)

    if name == "chime":
        dur = 1.45
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        freqs = [293.66, 440.00, 659.25, 739.99]
        sig = np.zeros_like(t)
        for idx, f in enumerate(freqs):
            delay = idx * 0.028
            mask = t >= delay
            tau = np.maximum(0.0, t - delay)
            tone = np.sin(2.0 * np.pi * f * tau) + 0.18 * np.sin(4.0 * np.pi * f * tau)
            env = np.exp(-tau / 0.42) * np.minimum(1.0, tau / 0.012)
            sig[mask] += tone[mask] * env[mask] * 0.08
        sig = _highpass(_lowpass(sig, 2600.0, order=2), 260.0)
        l, r = _reverb_stereo(sig, wet=0.30)
        return _write_stereo_wav(out_path, l, r)

    if name == "spark":
        dur = 0.85
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        sig = np.zeros_like(t)
        for idx, f in enumerate([659.25, 880.00, 1174.66]):
            tau = np.maximum(0.0, t - idx * 0.04)
            mask = t >= idx * 0.04
            sig[mask] += np.sin(2.0 * np.pi * f * tau[mask]) * np.exp(-tau[mask] / 0.25) * 0.06
        sig = _highpass(sig * np.minimum(1.0, t / 0.01), 280.0)
        l, r = _reverb_stereo(sig, wet=0.32)
        return _write_stereo_wav(out_path, l, r)

    if name in {"chalk", "scribble"}:
        dur = 0.55 if name == "chalk" else 0.72
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        noise = _bandpass(rng.normal(0, 1, n), 700.0, 2600.0 if name == "chalk" else 3400.0, order=2)
        mod = 0.65 + 0.35 * np.sin(2.0 * np.pi * (9.0 if name == "chalk" else 13.0) * t)
        env = np.sin(np.pi * t / dur) ** 1.4
        sig = _highpass(noise * mod * env * 0.10, 260.0)
        l, r = _reverb_stereo(sig, wet=0.20)
        return _write_stereo_wav(out_path, l, r)

    if name == "swell":
        dur = 1.45
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        air = _bandpass(rng.normal(0, 1, n), 260.0, 1800.0, order=2)
        env = (t / dur) ** 2.2 * np.minimum(1.0, (dur - t) / 0.12)
        sig = _highpass(air * env * 0.18, 260.0)
        l, r = _reverb_stereo(sig, wet=0.28)
        return _write_stereo_wav(out_path, l, r)

    if name == "pulse_hit":
        dur = 0.55
        t = np.linspace(0, dur, int(SAMPLE_RATE * dur), endpoint=False)
        freq = 128.0 + 70.0 * np.exp(-t / 0.025)
        phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
        sig = np.sin(phase) * np.exp(-t / 0.14) * np.minimum(1.0, t / 0.006) * 0.24
        sig = _sos_highpass(sig, 110.0, order=2)
        l, r = _reverb_stereo(sig, wet=0.18)
        return _write_stereo_wav(out_path, l, r)

    if name == "page_turn":
        dur = 0.36
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        paper = _bandpass(rng.normal(0, 1, n), 1200.0, 6200.0, order=2)
        env = np.sin(np.pi * t / dur) ** 1.8
        sig = _highpass(paper * env * 0.14, 300.0)
        l, r = _reverb_stereo(sig, wet=0.14)
        return _write_stereo_wav(out_path, l, r)

    # noise_burst default
    dur = 1.1
    n = int(SAMPLE_RATE * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    pink = _bandpass(rng.normal(0, 1, n), 260.0, 2600.0, order=1)
    env = np.minimum(1.0, t / 0.16) * np.minimum(1.0, (dur - t) / 0.26)
    sig_l = pink * env * 0.11
    sig_r = np.roll(pink, 19) * env * 0.11
    return _write_stereo_wav(out_path, sig_l, sig_r)


def generate_sfx_pack(
    out_dir: Path,
    custom_sfx_dir: Path | None = None,
    prefer_real: bool = True,
) -> dict[str, Path]:
    """
    Resolve 48kHz stereo tactile SFX WAVs with priority:
      1. `custom_sfx_dir/<name>.wav` (plus any extra custom *.wav files there)
      2. Bundled Real CC0 SFX pack (`assets/sfx/<name>.wav`) when `prefer_real=True`
      3. Procedural high-passed synthesis fallback in `out_dir/<name>.wav`
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    paths: dict[str, Path] = {}
    cdir = Path(custom_sfx_dir) if (custom_sfx_dir is not None and Path(custom_sfx_dir).exists()) else None

    for name in REAL_SFX_CUES:
        if cdir is not None:
            custom_p = cdir / f"{name}.wav"
            if custom_p.exists():
                paths[name] = custom_p
                continue

        if prefer_real:
            bundled_p = BUNDLED_SFX_DIR / f"{name}.wav"
            if bundled_p.exists():
                paths[name] = bundled_p
                continue

        synth_p = out_dir / f"{name}.wav"
        if not synth_p.exists():
            _synthesize_procedural_sfx_cue(name, synth_p, rng)
        paths[name] = synth_p

    # Auto-register any extra topic-specific *.wav placed in custom_sfx_dir
    if cdir is not None:
        for wav in sorted(cdir.glob("*.wav")):
            if wav.stem not in paths:
                paths[wav.stem] = wav

    return paths


# ---------------------------------------------------------------------------
# Documentary Music Beds (Openverse Loop Assembly + Rhythmic Fallback)
# ---------------------------------------------------------------------------
def _felt_piano_note(freq: float, dur: float, amp: float) -> np.ndarray:
    n = int(SAMPLE_RATE * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    attack = np.minimum(1.0, t / 0.018)
    decay = np.exp(-t / max(0.6, dur * 0.45))
    sig = (
        0.78 * np.sin(2.0 * np.pi * freq * t)
        + 0.18 * np.sin(4.0 * np.pi * freq * t) * np.exp(-t / 0.35)
        + 0.04 * np.sin(6.0 * np.pi * freq * t) * np.exp(-t / 0.18)
    )
    return sig * attack * decay * amp


def _normalize_track_array(stereo: np.ndarray, src_path: Path, target_lufs: float = -16.0) -> np.ndarray:
    """Trim dead head/tail silence (< -46 dBFS) and normalize smoothly toward `target_lufs`."""
    if len(stereo) > SAMPLE_RATE:
        peak_env = np.max(np.abs(stereo), axis=1)
        idx = np.flatnonzero(peak_env >= 0.005)  # ~ -46 dBFS
        if len(idx) > 0:
            s0 = max(0, int(idx[0]) - int(0.05 * SAMPLE_RATE))
            s1 = min(len(stereo), int(idx[-1]) + int(0.15 * SAMPLE_RATE))
            if s1 - s0 >= int(4.0 * SAMPLE_RATE):
                stereo = stereo[s0:s1]

    stereo = stereo - np.mean(stereo, axis=0, keepdims=True)
    lufs = _measure_lufs(src_path)
    if lufs is not None and -60.0 < lufs < 0.0:
        gain_db = target_lufs - lufs
    else:
        rms = float(np.sqrt(np.mean(stereo ** 2)))
        rms_db = 20.0 * math.log10(max(1e-9, rms))
        gain_db = (target_lufs - 2.0) - rms_db
    gain_db = max(-18.0, min(16.0, gain_db))
    out = stereo * (10.0 ** (gain_db / 20.0))

    # Peak safety ceiling (-1.5 dBFS) so loop seams never clip
    peak = float(np.max(np.abs(out)))
    max_lin = 10.0 ** (-1.5 / 20.0)
    if peak > max_lin:
        out *= max_lin / peak
    return out


def prepare_music_bed(
    tracks: list[Path],
    duration_s: float,
    out_wav: Path,
    *,
    target_lufs: float = -16.0,
    xfade_s: float = 3.2,
    max_cycle_s: float = 240.0,
) -> Path:
    """
    Build a compact seamless equal-power-crossfaded 48kHz stereo loopable WAV.
    Loops effortlessly in O(1) RAM via FFmpeg `-stream_loop -1` even for 45-min films.
    """
    if not tracks:
        raise ValueError("prepare_music_bed requires at least 1 audio track.")

    out_wav = Path(out_wav)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    xfade_n = int(round(max(0.5, xfade_s) * SAMPLE_RATE))

    arrays: list[np.ndarray] = []
    per_track_cap_s = max(25.0, min(max_cycle_s, max_cycle_s / max(1, len(tracks)) + xfade_s))
    for p in tracks:
        arr = _decode_stereo_f64(Path(p), max_seconds=per_track_cap_s)
        arr = _normalize_track_array(arr, Path(p), target_lufs=target_lufs)
        arrays.append(arr)

    combined = arrays[0]
    for nxt in arrays[1:]:
        combined = _equal_power_join(combined, nxt, xfade_n)

    # Cap total seamless loop length so memory & disk stay compact
    cap_n = int(round(max_cycle_s * SAMPLE_RATE)) + xfade_n
    if len(combined) > cap_n:
        combined = combined[:cap_n]

    # Fold tail back into head for a click-free loop seam
    loop_buf = _close_loop_equal_power(combined, min(xfade_n, len(combined) // 4))

    # Gentle warm peak guard
    peak = float(np.max(np.abs(loop_buf)))
    if peak > 0.89:
        loop_buf *= 0.89 / peak

    return _write_stereo_wav(out_wav, loop_buf[:, 0], loop_buf[:, 1])


def generate_documentary_score(
    duration_s: float,
    out_wav: Path,
    mood: str = "classic",
    seed: int = 11,
) -> Path:
    """
    Rhythmic documentary ambient-pulse fallback (3Blue1Brown / Veritasium aesthetic).
    Renders a compact 16-bar seamless crossfaded 48kHz stereo loop tailored to `mood`
    (warm evolving pads, soft muted pulse, brushed shaker, sub-bass root, and keys motif).
    """
    preset = _DOC_MOOD_PRESETS.get((mood or "classic").strip().lower(), _DOC_MOOD_PRESETS["classic"])
    bpm = float(preset["bpm"])
    beat_s = 60.0 / bpm
    bar_s = 4.0 * beat_s
    n_bars = 16  # 4 full 4-chord cycles (~40-46s) — compact & O(1) RAM looped
    loop_s = n_bars * bar_s
    xfade_s = 2.4
    n_loop = int(round(loop_s * SAMPLE_RATE))
    n_xfade = int(round(xfade_s * SAMPLE_RATE))
    n_total = n_loop + n_xfade

    left = np.zeros(n_total, dtype=np.float64)
    right = np.zeros(n_total, dtype=np.float64)
    rng = np.random.default_rng(seed)
    chords = preset["chords"]

    def _add_mono(buf_l: np.ndarray, buf_r: np.ndarray, wave_1d: np.ndarray, start_s: float, pan: float = 0.5) -> None:
        s0 = int(round(start_s * SAMPLE_RATE))
        if s0 >= n_total or s0 < 0:
            return
        s1 = min(n_total, s0 + len(wave_1d))
        ln = s1 - s0
        if ln <= 0:
            return
        gl = math.cos(pan * math.pi / 2.0) * 1.414
        gr = math.sin(pan * math.pi / 2.0) * 1.414
        buf_l[s0:s1] += wave_1d[:ln] * gl
        buf_r[s0:s1] += wave_1d[:ln] * gr

    for bar_i in range(n_bars):
        t0 = bar_i * bar_s
        bass_f, notes = chords[bar_i % len(chords)]
        # Smooth organic build across the 16-bar loop
        arch = 0.78 + 0.24 * math.sin(math.pi * (bar_i + 0.5) / n_bars)
        bar_pad_dur = bar_s + 1.8
        n_pad = int(round(bar_pad_dur * SAMPLE_RATE))
        tp = np.linspace(0.0, bar_pad_dur, n_pad, endpoint=False)

        # Warm stereo evolving pad (gentle detune across L/R)
        env_pad = np.minimum(1.0, tp / 0.85) * np.minimum(1.0, (bar_pad_dur - tp) / 1.4)
        pad_l = np.zeros(n_pad, dtype=np.float64)
        pad_r = np.zeros(n_pad, dtype=np.float64)
        for ni, nf in enumerate(notes[:4]):
            det = 1.0 + (0.0022 if ni % 2 == 0 else -0.0022)
            lfo = 0.90 + 0.10 * np.sin(2.0 * np.pi * 0.25 * tp + ni * 1.3)
            pad_l += (np.sin(2.0 * np.pi * nf * tp) + 0.22 * np.sin(2.0 * np.pi * nf * 2.0 * tp)) * lfo
            pad_r += (np.sin(2.0 * np.pi * nf * det * tp) + 0.22 * np.sin(2.0 * np.pi * nf * 2.0 * det * tp)) * lfo
        pad_l *= env_pad * 0.036 * arch
        pad_r *= env_pad * 0.036 * arch
        s0 = int(round(t0 * SAMPLE_RATE))
        s1 = min(n_total, s0 + n_pad)
        left[s0:s1] += pad_l[: s1 - s0]
        right[s0:s1] += pad_r[: s1 - s0]

        # Clean warm sub-bass root anchor (gentle breathing swell)
        sub_f = bass_f * 0.5 if bass_f >= 130.0 else bass_f
        sub_wave = (0.85 * np.sin(2.0 * np.pi * sub_f * tp) + 0.15 * np.sin(2.0 * np.pi * bass_f * tp)) * env_pad * 0.11 * arch
        _add_mono(left, right, sub_wave, t0, pan=0.50)

        # Soft muted documentary pulse kick on beats 1 & 3 (plus ghost on 4.5 every 2nd bar)
        pulse_beats = [0.0, 2.0] + ([3.5] if bar_i % 2 == 1 and bar_i >= 2 else [])
        for pb in pulse_beats:
            n_k = int(0.32 * SAMPLE_RATE)
            tk = np.linspace(0.0, 0.32, n_k, endpoint=False)
            fk = 58.0 + 42.0 * np.exp(-tk / 0.028)
            ph = 2.0 * np.pi * np.cumsum(fk) / SAMPLE_RATE
            gain_k = preset["pulse_gain"] * (1.0 if pb == 0.0 else 0.72) * arch
            kick = np.sin(ph) * np.exp(-tk / 0.105) * np.minimum(1.0, tk / 0.008) * gain_k
            kick = _sos_lowpass(kick, 220.0, order=2)
            _add_mono(left, right, kick, t0 + pb * beat_s, pan=0.50)

        # Subtle high-passed brushed shaker rhythm on eighth notes
        for step8 in range(8):
            if step8 % 2 == 0 and bar_i < 2:
                continue
            n_sh = int(0.065 * SAMPLE_RATE)
            t_sh = np.linspace(0.0, 0.065, n_sh, endpoint=False)
            sh = _bandpass(rng.normal(0.0, 1.0, n_sh), 3800.0, 9200.0, order=2)
            accent = 1.0 if step8 in {2, 6} else 0.55
            sh *= np.sin(np.pi * t_sh / 0.065) ** 2.0 * preset["shaker_gain"] * accent * arch
            _add_mono(left, right, sh, t0 + step8 * (beat_s * 0.5) + float(rng.uniform(-0.006, 0.006)), pan=0.38 if step8 % 2 == 0 else 0.62)

        # Expressive felt-keys / plucked motif synced to beat grid
        motif_steps = [(0.0, 0), (1.0, 2), (1.5, 4), (2.5, 3), (3.0, 1)]
        if bar_i % 4 == 3:
            motif_steps = [(0.0, 0), (1.5, 3), (2.5, 4), (3.25, 2)]
        for beat_off, note_idx in motif_steps:
            nf = notes[note_idx % len(notes)]
            note_dur = min(2.4, beat_s * 2.6)
            nt = t0 + beat_off * beat_s + float(rng.uniform(-0.012, 0.012))
            if nt >= loop_s + 0.1:
                continue
            tn = np.linspace(0.0, note_dur, int(SAMPLE_RATE * note_dur), endpoint=False)
            br = preset["motif_brightness"]
            vel = float(rng.uniform(0.060, 0.092)) * arch
            wv = (
                0.78 * np.sin(2.0 * np.pi * nf * tn)
                + br * np.sin(4.0 * np.pi * nf * tn) * np.exp(-tn / 0.32)
                + 0.06 * np.sin(6.0 * np.pi * nf * tn) * np.exp(-tn / 0.16)
            ) * np.minimum(1.0, tn / 0.014) * np.exp(-tn / (note_dur * 0.44)) * vel
            _add_mono(left, right, wv, nt, pan=0.36 + 0.28 * ((note_idx % 4) / 3.0))

    # Warm documentary EQ + cohesive stereo hall reverb
    left = _sos_lowpass(_sos_highpass(left, 38.0, order=2), preset["pad_lp_hz"] + 1600.0, order=2)
    right = _sos_lowpass(_sos_highpass(right, 38.0, order=2), preset["pad_lp_hz"] + 1600.0, order=2)
    rev_l, rev_r = _reverb_stereo_pair(left, right, wet=0.34)

    stereo = _close_loop_equal_power(np.stack([rev_l, rev_r], axis=1), n_xfade)
    # Normalize smoothly to -16.0 LUFS target (RMS fallback ~ -18.0 dBFS)
    rms = float(np.sqrt(np.mean(stereo ** 2)))
    target_rms = 10.0 ** (-18.0 / 20.0)
    if rms > 1e-7:
        stereo *= target_rms / rms
    peak = float(np.max(np.abs(stereo)))
    max_lin = 10.0 ** (-1.5 / 20.0)
    if peak > max_lin:
        stereo *= max_lin / peak

    return _write_stereo_wav(Path(out_wav), stereo[:, 0], stereo[:, 1])


def generate_ambient_piano_score(duration_s: float, out_wav: Path) -> Path:
    """Legacy minimalist felt-piano ambient score (D minor / F major) matching `duration_s`."""
    total_samples = int(SAMPLE_RATE * (duration_s + 1.0))
    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)
    rng = np.random.default_rng(7)

    chords = [
        (146.83, [220.00, 261.63, 329.63, 349.23, 440.00]),
        (116.54, [220.00, 293.66, 349.23, 440.00, 523.25]),
        (174.61, [261.63, 329.63, 440.00, 523.25, 659.25]),
        (130.81, [220.00, 293.66, 392.00, 440.00, 587.33]),
    ]

    bar_len = 4.0
    t_cursor = 0.5
    chord_idx = 0
    while t_cursor < duration_s - 1.5:
        bass_f, arp = chords[chord_idx % len(chords)]
        bass_wave = _felt_piano_note(bass_f, min(4.6, duration_s - t_cursor), 0.14)
        s0 = int(t_cursor * SAMPLE_RATE)
        s1 = min(total_samples, s0 + len(bass_wave))
        left[s0:s1] += bass_wave[: s1 - s0] * 0.9
        right[s0:s1] += bass_wave[: s1 - s0] * 0.9

        for step_i, off in enumerate([0.0, 0.75, 1.5, 2.25, 3.1]):
            note_t = t_cursor + off + float(rng.uniform(-0.02, 0.02))
            if note_t >= duration_s - 0.8:
                break
            freq = arp[step_i % len(arp)]
            vel = float(rng.uniform(0.065, 0.095))
            wave_n = _felt_piano_note(freq, min(2.8, duration_s - note_t), vel)
            ns0 = int(note_t * SAMPLE_RATE)
            ns1 = min(total_samples, ns0 + len(wave_n))
            pan = 0.42 + 0.16 * ((step_i % 3) / 2.0)
            left[ns0:ns1] += wave_n[: ns1 - ns0] * (1.0 - pan * 0.35)
            right[ns0:ns1] += wave_n[: ns1 - ns0] * (0.65 + pan * 0.35)

        t_cursor += bar_len
        chord_idx += 1

    left = _lowpass(left, 2100.0, order=2)
    right = _lowpass(right, 2100.0, order=2)
    rev_l, _ = _reverb_stereo(left, wet=0.4)
    _, rev_r = _reverb_stereo(right, wet=0.4)

    fade_in_n = min(total_samples, int(2.0 * SAMPLE_RATE))
    fade_out_n = min(total_samples, int(3.5 * SAMPLE_RATE))
    rev_l[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n)
    rev_r[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n)
    rev_l[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)
    rev_r[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n)

    return _write_stereo_wav(Path(out_wav), rev_l, rev_r)


def resolve_music_bed(
    duration_s: float,
    work_dir: Path,
    *,
    mood: str = "classic",
    music_source: str = "openverse",
    custom_music: Path | None = None,
    music_query: str | None = None,
    target_lufs: float = -16.0,
) -> tuple[Path, list[dict[str, Any]]]:
    """
    Resolve & build a loopable 48kHz stereo music bed WAV and return `(wav_path, credits)`.
    Modes:
      - `custom_music` provided -> prepares that file cleanly
      - `music_source="openverse"` -> vetted Openverse CC0/CC-BY track(s), falling back to documentary score
      - `music_source in {"documentary", "procedural"}` -> rhythmic documentary ambient-pulse fallback
      - `music_source="piano"` -> legacy felt-piano ambient score
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    bed_wav = work_dir / "music_bed_loop.wav"

    if custom_music is not None:
        cm = Path(custom_music).resolve()
        if not cm.exists():
            raise FileNotFoundError(f"Custom music track not found: {cm}")
        prepare_music_bed([cm], duration_s, bed_wav, target_lufs=target_lufs)
        return bed_wav, []

    src = (music_source or "openverse").strip().lower()
    if src == "openverse":
        try:
            from .openverse import select_openverse_music

            n_tracks = 2 if duration_s >= 360.0 else 1
            picked = select_openverse_music(mood=mood, query=music_query, count=n_tracks)
            if picked:
                paths = [p for p, _ in picked]
                credits = []
                for _, meta in picked:
                    c = dict(meta)
                    c["role"] = f"music:{mood}"
                    credits.append(c)
                prepare_music_bed(paths, duration_s, bed_wav, target_lufs=target_lufs)
                return bed_wav, credits
            print("[audio] No Openverse tracks downloaded; falling back to documentary pulse score.", flush=True)
        except Exception as exc:
            print(f"[audio] Openverse music unavailable ({exc}); falling back to documentary pulse score.", flush=True)
        generate_documentary_score(duration_s, bed_wav, mood=mood)
        return bed_wav, []

    if src in {"documentary", "procedural"}:
        generate_documentary_score(duration_s, bed_wav, mood=mood)
        return bed_wav, []

    if src == "piano":
        piano_wav = work_dir / "ambient_felt_piano.wav"
        generate_ambient_piano_score(duration_s + 2.0, piano_wav)
        return piano_wav, []

    raise ValueError(f"Unknown music_source: {music_source!r} (expected openverse, documentary, piano, or none)")


# ---------------------------------------------------------------------------
# Studio Vocal-Pocket Sidechain Mastering Filtergraph
# ---------------------------------------------------------------------------
def build_master_audio_filter(
    voice_label: str,
    music_label: str | None,
    duration_s: float,
    music_db: float | None = -25.5,
) -> list[str]:
    """
    Build the shared FFmpeg filtergraph clauses producing `[a_final]`:
      - Warm clear vocal EQ (gentle 185Hz body, 3.2kHz presence, 6.8kHz de-sibilance)
      - Vocal-pocket music carve (-2.8 dB @ 2.4 kHz + 42Hz HPF + 13.5kHz LPF)
      - Smooth sidechain ducking (threshold=0.018, ratio=3.4, attack=25ms, release=650ms)
      - Headroom-safe limiter: `alimiter=limit=0.68:level=false:attack=5:release=50`
        (`level=false` disables FFmpeg auto-gain boost so AAC true peak stays <= -3.0 dBTP!)
    """
    voice_eq = (
        f"{voice_label}highpass=f=70,"
        "equalizer=f=185:width_type=o:width=1.4:g=1.9,"
        "equalizer=f=3200:width_type=o:width=1.2:g=1.2,"
        "equalizer=f=6800:width_type=o:width=1.5:g=-0.8"
    )
    if music_label is None or music_db is None:
        return [f"{voice_eq},alimiter=limit=0.68:level=false:attack=5:release=50[a_final]"]

    fade_out_st = max(0.0, float(duration_s) - 3.8)
    trim_dur = max(0.5, float(duration_s) + 0.5)
    return [
        f"{voice_eq},asplit=2[voice_main][voice_sc]",
        (
            f"{music_label}aformat=sample_rates=48000:channel_layouts=stereo,"
            f"atrim=0:{trim_dur:.3f},asetpts=PTS-STARTPTS,"
            "highpass=f=42,lowpass=f=13500,"
            "equalizer=f=2400:width_type=o:width=1.6:g=-2.8,"
            f"afade=t=in:st=0:d=1.8,afade=t=out:st={fade_out_st:.3f}:d=3.6,"
            f"volume={float(music_db):.1f}dB[music_lvl]"
        ),
        "[music_lvl][voice_sc]sidechaincompress=threshold=0.018:ratio=3.4:attack=25:release=650:makeup=1[music_ducked]",
        "[voice_main][music_ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.68:level=false:attack=5:release=50[a_final]",
    ]


def master_video_with_ambient_score(
    video_mp4: Path,
    out_mp4: Path,
    score_wav: Path,
    music_db: float = -25.5,
) -> None:
    """Apply warm vocal EQ + sidechain-ducked looped music bed onto `video_mp4` (stream-copy video)."""
    out_mp4 = Path(out_mp4)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    dur_str = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(video_mp4)],
        text=True,
    ).strip()
    dur_s = float(dur_str) if dur_str else 60.0
    filter_complex = ";".join(build_master_audio_filter("[0:a]", "[1:a]", dur_s, music_db=music_db))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(video_mp4),
        "-stream_loop", "-1", "-i", str(score_wav),
        "-filter_complex", filter_complex,
        "-map", "0:v:0",
        "-map", "[a_final]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
