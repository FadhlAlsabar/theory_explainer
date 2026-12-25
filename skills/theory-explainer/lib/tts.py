"""
Zero-SoX Edge-TTS integration for ManimCE with WordBoundary timestamps,
expressive emotion prosody, bilingual presets (English & Arabic Fusha),
and parallel prewarming.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

from manim import MovingCameraScene, Scene, ThreeDScene, config

try:
    import edge_tts
except ImportError:  # pragma: no cover
    edge_tts = None

try:
    from mutagen.mp3 import MP3
except ImportError:  # pragma: no cover
    MP3 = None

DEFAULT_VOICE = "en-US-BrianMultilingualNeural"
DEFAULT_RATE = "+0%"
DEFAULT_PITCH = "+0Hz"
DEFAULT_VOLUME = "+0%"

EMOTION_PROSODY: dict[str, tuple[str, str, str]] = {
    "board": ("-7%", "+0Hz", "+0%"),
    "warm": ("-4%", "+0Hz", "+0%"),
    "intimate": ("-8%", "-1Hz", "-5%"),
    "calm": ("-7%", "-1Hz", "-3%"),
    "thoughtful": ("-7%", "-1Hz", "-2%"),
    "inquisitive": ("-5%", "+2Hz", "+2%"),
    "skeptical": ("-6%", "+1Hz", "-1%"),
    "curious": ("-5%", "+2Hz", "+2%"),
    "wonder": ("-7%", "+1Hz", "-2%"),
    "revelation": ("-5%", "+1Hz", "+4%"),
    "excited": ("-1%", "+2Hz", "+5%"),
    "emphatic": ("-4%", "+1Hz", "+6%"),
    "dramatic": ("-6%", "+1Hz", "+4%"),
    "playful": ("-1%", "+2Hz", "+3%"),
}

VOICE_PRESETS: dict[str, str] = {
    "en": "en-US-BrianMultilingualNeural",
    "en-human": "en-US-BrianMultilingualNeural",
    "en-brian": "en-US-BrianMultilingualNeural",
    "en-andrew": "en-US-AndrewMultilingualNeural",
    "en-steffan": "en-US-SteffanNeural",
    "en-gb": "en-GB-OliverNeural",
    "en-christopher": "en-US-ChristopherNeural",
    "en-female": "en-US-AriaNeural",
    "ar": "ar-JO-TaimNeural",
    "ar-fusha": "ar-JO-TaimNeural",
    "ar-jo": "ar-JO-TaimNeural",
    "ar-sa": "ar-SA-HamedNeural",
    "ar-female": "ar-SA-ZariyahNeural",
    "ar-eg": "ar-EG-ShakirNeural",
    "ar-iq": "ar-IQ-BasselNeural",
}


def _strip_arabic_diacritics(s: str) -> str:
    return re.sub(r"[\u064b-\u065f\u0670\u0640]", "", s)


def _norm_word(s: str) -> str:
    return _strip_arabic_diacritics(s).lower().strip(".,!?;:\"'()[]{}—–-،؟؛«»")


def resolve_voice(voice: str | None = None, lang: str = "en") -> str:
    """Resolve a preset key ('en-human', 'ar-fusha', etc.) or full Edge-TTS voice ID."""
    if voice is None:
        return VOICE_PRESETS.get(lang.lower(), DEFAULT_VOICE)
    return VOICE_PRESETS.get(voice.lower(), voice)


@dataclass
class VoiceoverTracker:
    """Tracks voiceover audio duration, WordBoundary timings, and elapsed clip time."""

    duration: float
    audio_path: Path | None
    start_time: float
    scene: Scene
    words: list[dict] = field(default_factory=list)
    _last_cue_time: float = 0.0

    def get_remaining_duration(self, buff: float = 0.0) -> float:
        """Return remaining seconds until the audio clip finishes (plus optional buff)."""
        elapsed = float(self.scene.renderer.time) - self.start_time
        return max(0.0, self.duration - elapsed + buff)

    def time_of(
        self,
        patterns: str | list[str],
        after: float = 0.0,
        fallback_frac: float = 0.5,
    ) -> float:
        """Return timestamp (seconds from clip start) of first matching word >= `after`."""
        pats = [patterns] if isinstance(patterns, str) else list(patterns)
        norm_pats = [_norm_word(p) for p in pats if _norm_word(p)]
        for w in self.words:
            t = float(w.get("t", 0.0))
            if t < after:
                continue
            wn = _norm_word(str(w.get("text", "")))
            if not wn:
                continue
            for pat in norm_pats:
                if len(pat) <= 2 and pat.isalnum():
                    if wn == pat:
                        return t
                elif pat in wn:
                    return t
        return max(after, self.duration * fallback_frac)

    def wait_until_word(
        self,
        patterns: str | list[str],
        fallback_frac: float = 0.5,
        lead: float = 0.10,
        after: float = 0.0,
    ) -> float:
        """Wait until `patterns` is spoken (minus `lead` seconds), then return reached clip time."""
        elapsed = float(self.scene.renderer.time) - self.start_time
        target_t = self.time_of(patterns, after=after, fallback_frac=fallback_frac)
        wait_s = (target_t - lead) - elapsed
        if wait_s > 0.04:
            self.scene.wait(wait_s)
        return max(elapsed, target_t)


def _measure_mp3_duration(path: Path) -> float:
    if MP3 is not None:
        try:
            info = MP3(str(path)).info
            if info and info.length > 0:
                return float(info.length)
        except Exception:
            pass

    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(path),
            ],
            stderr=subprocess.STDOUT,
            text=True,
        ).strip()
        return max(0.1, float(out))
    except Exception:
        return 2.0


def _estimate_reading_duration(text: str, words_per_sec: float = 2.6) -> float:
    words = max(1, len(text.split()))
    return max(1.2, round(words / words_per_sec + 0.35, 2))


async def _synthesize_edge_tts(
    text: str,
    out_path: Path,
    voice: str,
    rate: str,
    pitch: str,
    volume: str = DEFAULT_VOLUME,
) -> list[dict]:
    if edge_tts is None:
        raise RuntimeError("edge-tts is not installed in the active Python environment.")
    communicate = edge_tts.Communicate(
        text=text, voice=voice, rate=rate, pitch=pitch, volume=volume, boundary="WordBoundary"
    )
    words: list[dict] = []
    with open(out_path, "wb") as f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                words.append(
                    {
                        "t": float(chunk.get("offset", 0)) / 10_000_000.0,
                        "d": float(chunk.get("duration", 0)) / 10_000_000.0,
                        "text": str(chunk.get("text", "")),
                    }
                )
    out_path.with_suffix(".words.json").write_text(
        json.dumps(words, ensure_ascii=False), encoding="utf-8"
    )
    return words


def load_word_timings(audio_path: Path | None) -> list[dict]:
    """Load cached WordBoundary JSON sidecar for `audio_path`, if present."""
    if audio_path is None:
        return []
    words_path = audio_path.with_suffix(".words.json")
    if not words_path.exists():
        return []
    try:
        data = json.loads(words_path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def synthesize_cached_voiceover(
    text: str,
    cache_dir: Path,
    voice: str = DEFAULT_VOICE,
    rate: str = DEFAULT_RATE,
    pitch: str = DEFAULT_PITCH,
    volume: str = DEFAULT_VOLUME,
    silent: bool = False,
) -> tuple[Path | None, float]:
    """Generate or load cached Edge-TTS MP3 + `.words.json` sidecar; falls back cleanly if offline."""
    if silent or os.environ.get("MANIM_VOICEOVER_SILENT", "").lower() in {"1", "true", "yes"}:
        return None, _estimate_reading_duration(text)

    cache_dir.mkdir(parents=True, exist_ok=True)
    payload: dict[str, str] = {
        "engine": "edge-tts",
        "text": text.strip(),
        "voice": voice,
        "rate": rate,
        "pitch": pitch,
    }
    if volume != DEFAULT_VOLUME:
        payload["volume"] = volume
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:20]
    mp3_path = cache_dir / f"vo_{digest}.mp3"
    words_path = mp3_path.with_suffix(".words.json")

    if not mp3_path.exists() or mp3_path.stat().st_size == 0 or not words_path.exists():
        backoffs = [1.5, 3.0, 6.0]
        last_exc: Exception | None = None
        for attempt in range(4):
            try:
                asyncio.run(_synthesize_edge_tts(text.strip(), mp3_path, voice, rate, pitch, volume))
                if mp3_path.exists() and mp3_path.stat().st_size > 0:
                    last_exc = None
                    break
            except Exception as exc:
                last_exc = exc
                if mp3_path.exists() and mp3_path.stat().st_size == 0:
                    mp3_path.unlink(missing_ok=True)
                if attempt < len(backoffs):
                    time.sleep(backoffs[attempt])
        if last_exc is not None or not mp3_path.exists() or mp3_path.stat().st_size == 0:
            print(f"[tts] Warning: edge-tts failed ({last_exc}); falling back to silent timing.")
            if mp3_path.exists() and mp3_path.stat().st_size == 0:
                mp3_path.unlink(missing_ok=True)
            return None, _estimate_reading_duration(text)

    return mp3_path, _measure_mp3_duration(mp3_path)


def prewarm_scripts(
    scripts: dict[str, dict],
    langs: list[str] | tuple[str, ...] = ("en", "ar_fusha"),
    cache_root: Path | None = None,
    workers: int = 6,
) -> dict[str, dict]:
    """
    Parallel pre-synthesis of all narration beats and WordBoundary JSON sidecars.
    `cache_root` contains `m_<lang>/voiceovers/` matching build_video.py defaults.
    """
    root = Path(cache_root) if cache_root else Path.cwd()
    jobs: list[tuple[str, str, str, Path, str, str, str, str]] = []

    for lang in langs:
        norm_lang = "ar_fusha" if lang in {"ar", "ar_fusha", "ar-fusha", "arabic"} else "en"
        voice = resolve_voice("ar-fusha" if norm_lang == "ar_fusha" else "en-human")
        media_slug = "m_ar" if norm_lang == "ar_fusha" else "m_en"
        cache_dir = root / media_slug / "voiceovers"

        for key, entry in scripts.items():
            if norm_lang not in entry:
                continue
            emo = str(entry.get("emotion", "warm")).lower()
            rate, pitch, volume = EMOTION_PROSODY.get(emo, (DEFAULT_RATE, DEFAULT_PITCH, DEFAULT_VOLUME))
            jobs.append((norm_lang, key, entry[norm_lang], cache_dir, voice, rate, pitch, volume))

    summary: dict[str, dict] = {
        ("ar_fusha" if l in {"ar", "ar_fusha", "ar-fusha", "arabic"} else "en"): {
            "beats": 0, "fails": 0, "empty_wb": 0, "duration_s": 0.0
        }
        for l in langs
    }

    def _run(job: tuple[str, str, str, Path, str, str, str, str]) -> tuple[str, str, float, int, bool]:
        norm_lang, key, text, cdir, voice, rate, pitch, vol = job
        mp3, dur = synthesize_cached_voiceover(
            text=text, cache_dir=cdir, voice=voice, rate=rate, pitch=pitch, volume=vol
        )
        wb = load_word_timings(mp3)
        return norm_lang, key, dur, len(wb), mp3 is not None

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = [pool.submit(_run, j) for j in jobs]
        for fut in as_completed(futs):
            norm_lang, _, dur, wb_n, ok = fut.result()
            st = summary[norm_lang]
            st["beats"] += 1
            st["duration_s"] += dur
            if not ok:
                st["fails"] += 1
            if wb_n == 0:
                st["empty_wb"] += 1

    for st in summary.values():
        st["duration_s"] = round(st["duration_s"], 2)
    return summary


class EdgeVoiceoverMixin:
    """Mixin adding zero-SoX WordBoundary Edge-TTS narration to any ManimCE Scene."""

    def setup(self) -> None:
        super().setup()
        self._vo_voice: str = DEFAULT_VOICE
        self._vo_rate: str = DEFAULT_RATE
        self._vo_pitch: str = DEFAULT_PITCH
        self._vo_volume: str = DEFAULT_VOLUME
        self._vo_silent: bool = False
        media_dir = Path(config.media_dir) if getattr(config, "media_dir", None) else Path("media")
        self._vo_cache_dir: Path = media_dir / "voiceovers"

    def set_speech_service(
        self,
        voice: str | None = None,
        lang: str = "en",
        rate: str = DEFAULT_RATE,
        pitch: str = DEFAULT_PITCH,
        volume: str = DEFAULT_VOLUME,
        silent: bool = False,
        cache_dir: str | Path | None = None,
    ) -> None:
        self._vo_voice = resolve_voice(voice, lang=lang)
        self._vo_rate = rate
        self._vo_pitch = pitch
        self._vo_volume = volume
        self._vo_silent = silent
        if cache_dir is not None:
            self._vo_cache_dir = Path(cache_dir)

    @contextmanager
    def voiceover(
        self,
        text: str,
        voice: str | None = None,
        rate: str | None = None,
        pitch: str | None = None,
        volume: str | None = None,
        emotion: str | None = None,
        post_wait: float = 0.15,
    ) -> Iterator[VoiceoverTracker]:
        emo_tuple = EMOTION_PROSODY.get(emotion.lower(), ()) if emotion else ()
        emo_rate = emo_tuple[0] if len(emo_tuple) >= 1 else None
        emo_pitch = emo_tuple[1] if len(emo_tuple) >= 2 else None
        emo_vol = emo_tuple[2] if len(emo_tuple) >= 3 else None

        audio_path, duration = synthesize_cached_voiceover(
            text=text,
            cache_dir=self._vo_cache_dir,
            voice=voice or self._vo_voice,
            rate=rate or emo_rate or self._vo_rate,
            pitch=pitch or emo_pitch or self._vo_pitch,
            volume=volume or emo_vol or self._vo_volume,
            silent=self._vo_silent,
        )
        start_time = float(self.renderer.time)
        if audio_path is not None:
            self.add_sound(str(audio_path))

        tracker = VoiceoverTracker(
            duration=duration,
            audio_path=audio_path,
            start_time=start_time,
            scene=self,
            words=load_word_timings(audio_path),
        )
        try:
            yield tracker
        finally:
            remaining = tracker.get_remaining_duration(buff=post_wait)
            if remaining > 0.02:
                self.wait(remaining)
            active = getattr(self, "_active_focus_cue", None)
            if isinstance(active, dict) and active.get("auto_release", False):
                from .stage import release_focus

                release_focus(self, run_time=0.20)


class EdgeVoiceoverScene(EdgeVoiceoverMixin, Scene):
    """Standard 2D Scene with Edge-TTS voiceover & WordBoundary support."""


class EdgeMovingCameraScene(EdgeVoiceoverMixin, MovingCameraScene):
    """MovingCameraScene with Edge-TTS voiceover & WordBoundary support."""


class EdgeThreeDVoiceoverScene(EdgeVoiceoverMixin, ThreeDScene):
    """ThreeDScene with Edge-TTS voiceover & WordBoundary support."""
