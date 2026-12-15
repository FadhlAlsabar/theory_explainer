"""
Procedural 48kHz stereo sound design and felt-piano scoring for theory-explainer.

Generates:
  - Subtle tactile SFX pack (pop, whoosh, tick, chime, chalk, noise_burst)
  - Minimalist felt-piano ambient score tailored to film duration
  - Sidechain-ducked studio voice mastering via FFmpeg
"""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter

SAMPLE_RATE = 48000


def _write_stereo_wav(path: Path, left: np.ndarray, right: np.ndarray) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    stereo = np.clip(np.stack([left, right], axis=1), -0.98, 0.98)
    pcm = (stereo * 32767.0).astype(np.int16)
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


def make_varispeed_wav(src_wav: Path, out_wav: Path, ratio: float = 1.0) -> Path:
    """Resample a stereo/mono 16-bit WAV by `ratio` (e.g. 0.96..1.04) to prevent robotic lockstep."""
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
    pcm = (stereo * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def generate_sfx_pack(out_dir: Path, custom_sfx_dir: Path | None = None) -> dict[str, Path]:
    """
    Create or load cached 48kHz stereo tactile SFX WAVs.
    If `custom_sfx_dir` is provided, matching recorded CC0 WAVs there override synthesis.
    All synthesized SFX share a warm soft stereo room and are high-passed (>= 260 Hz)
    so foley stays crisp without muddying low-end music/voice.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    paths: dict[str, Path] = {}

    pop_p = out_dir / "pop.wav"
    if not pop_p.exists():
        t = np.linspace(0, 0.12, int(SAMPLE_RATE * 0.12), endpoint=False)
        freq = 440.0 + 180.0 * np.exp(-t / 0.012)
        phase = 2.0 * np.pi * np.cumsum(freq) / SAMPLE_RATE
        sig = (np.sin(phase) + 0.22 * np.sin(2.0 * phase)) * np.exp(-t / 0.024)
        sig = _highpass(sig * np.minimum(1.0, t / 0.003) * 0.24, 260.0)
        l, r = _reverb_stereo(sig, wet=0.14)
        _write_stereo_wav(pop_p, l, r)
    paths["pop"] = pop_p

    whoosh_p = out_dir / "whoosh.wav"
    if not whoosh_p.exists():
        n = int(SAMPLE_RATE * 0.38)
        t = np.linspace(0, 0.38, n, endpoint=False)
        noise = rng.normal(0, 1, n)
        low = _bandpass(noise, 260.0, 820.0, order=2)
        mid = _bandpass(noise, 360.0, 1600.0, order=2)
        env = np.sin(np.pi * t / 0.38) ** 1.7
        sig = (0.70 * low + 0.35 * mid) * env * 0.16
        l, r = _reverb_stereo(sig, wet=0.18)
        _write_stereo_wav(whoosh_p, l, np.roll(r, int(0.006 * SAMPLE_RATE)) * 0.95)
    paths["whoosh"] = whoosh_p

    tick_p = out_dir / "tick.wav"
    if not tick_p.exists():
        t = np.linspace(0, 0.055, int(SAMPLE_RATE * 0.055), endpoint=False)
        body = np.sin(2.0 * np.pi * 1180.0 * t) * np.exp(-t / 0.007)
        click = _bandpass(rng.normal(0, 1, len(t)), 900.0, 2600.0) * np.exp(-t / 0.004)
        sig = _highpass((0.75 * body + 0.25 * click) * np.minimum(1.0, t / 0.001) * 0.20, 280.0)
        l, r = _reverb_stereo(sig, wet=0.12)
        _write_stereo_wav(tick_p, l, r)
    paths["tick"] = tick_p

    chime_p = out_dir / "chime.wav"
    if not chime_p.exists():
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
        _write_stereo_wav(chime_p, l, r)
    paths["chime"] = chime_p

    chalk_p = out_dir / "chalk.wav"
    if not chalk_p.exists():
        n = int(SAMPLE_RATE * 0.50)
        t = np.linspace(0, 0.50, n, endpoint=False)
        noise = _bandpass(rng.normal(0, 1, n), 700.0, 2100.0, order=2)
        tone = np.sin(2.0 * np.pi * 587.33 * t) * 0.15
        env = np.sin(np.pi * t / 0.50) ** 1.5
        sig = _highpass((noise * 0.07 + tone * 0.06) * env, 260.0)
        l, r = _reverb_stereo(sig, wet=0.22)
        _write_stereo_wav(chalk_p, l, r)
    paths["chalk"] = chalk_p

    noise_p = out_dir / "noise_burst.wav"
    if not noise_p.exists():
        dur = 1.8
        n = int(SAMPLE_RATE * dur)
        t = np.linspace(0, dur, n, endpoint=False)
        white = rng.normal(0, 1, n)
        pink = _bandpass(white, 260.0, 2400.0, order=1)
        env = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (dur - t) / 0.35)
        sig_l = pink * env * 0.11
        sig_r = np.roll(pink, 19) * env * 0.11
        _write_stereo_wav(noise_p, sig_l, sig_r)
    paths["noise_burst"] = noise_p

    if custom_sfx_dir is not None and Path(custom_sfx_dir).exists():
        cdir = Path(custom_sfx_dir)
        for name in list(paths.keys()):
            override = cdir / f"{name}.wav"
            if override.exists():
                paths[name] = override

    return paths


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


def generate_ambient_piano_score(duration_s: float, out_wav: Path) -> Path:
    """Synthesize a soft felt-piano ambient score (D minor / F major) matching `duration_s`."""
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

    return _write_stereo_wav(out_wav, rev_l, rev_r)


def master_video_with_ambient_score(
    video_mp4: Path,
    out_mp4: Path,
    score_wav: Path,
    music_db: float = -20.5,
) -> None:
    """Apply warm vocal EQ + sidechain-ducked ambient score onto `video_mp4` (stream-copy video)."""
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    filter_complex = (
        "[0:a]highpass=f=70,"
        "equalizer=f=185:width_type=o:width=1.4:g=2.1,"
        "equalizer=f=3200:width_type=o:width=1.2:g=1.3,"
        "asplit=2[voice_main][voice_sc];"
        f"[1:a]volume={music_db}dB[music_lvl];"
        "[music_lvl][voice_sc]sidechaincompress=threshold=0.016:ratio=4.8:attack=30:release=480[music_ducked];"
        "[voice_main][music_ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]"
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(video_mp4),
        "-i", str(score_wav),
        "-filter_complex", filter_complex,
        "-map", "0:v:0",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
