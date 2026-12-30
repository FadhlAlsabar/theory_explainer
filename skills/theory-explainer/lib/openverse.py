"""
Openverse audio library, vetted CC0/CC-BY catalog, and attribution manager for theory-explainer.

Stdlib-only (zero extra pip dependencies):
  - Curated documentary/cinematic mood tracks (direct CDN download, zero anonymous search quota cost)
  - Curated CC0 Freesound real SFX catalog
  - Cached live Openverse API search (7-day TTL, optional OAuth2 client_credentials support)
  - Atomic downloads validated with ffprobe + sidecar `.meta.json`
  - Deduplicated attribution writer (`audio_credits.json` + `CREDITS.txt`)
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

OPENVERSE_API_BASE = "https://api.openverse.org/v1"
USER_AGENT = "theory-explainer/2.2 (educational-explainer-audio; https://github.com/FadhlAlsabar/theory_explainer)"
SEARCH_CACHE_TTL_S = 7 * 24 * 3600
DEFAULT_DOWNLOAD_TIMEOUT_S = 90


def _load_style_json() -> dict[str, Any]:
    cfg_path = Path.home() / ".config" / "theory-explainer" / "style.json"
    if cfg_path.exists():
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def get_openverse_cache_dir() -> Path:
    """Return persistent Openverse cache root (overridable via env or style.json)."""
    env_dir = os.environ.get("THEORY_OPENVERSE_CACHE", "").strip()
    if env_dir:
        root = Path(env_dir)
    else:
        style_dir = str(_load_style_json().get("openverse_cache_dir", "")).strip()
        root = Path(style_dir) if style_dir else (Path.home() / ".cache" / "theory-explainer" / "openverse")
    (root / "media").mkdir(parents=True, exist_ok=True)
    return root


def _build_attribution(title: str, creator: str | None, lic: str, lic_ver: str | None, source: str, landing_url: str | None) -> str:
    lic_u = (lic or "").upper()
    ver = f" {lic_ver}" if lic_ver else ""
    by = f" by {creator}" if creator else ""
    src = f" via {source}" if source else ""
    if lic_u == "CC0":
        return f'"{title}"{by} — CC0 1.0 Public Domain{src}' + (f" ({landing_url})" if landing_url else "")
    if lic_u == "PDM":
        return f'"{title}"{by} — Public Domain Mark{src}' + (f" ({landing_url})" if landing_url else "")
    return f'"{title}"{by} — licensed under CC {lic_u}{ver}{src}' + (f" ({landing_url})" if landing_url else "")


def _make_entry(
    *,
    entry_id: str,
    title: str,
    creator: str,
    lic: str,
    lic_ver: str,
    source: str,
    url: str,
    foreign_landing_url: str,
    duration_s: float,
    moods: list[str],
    energy: str,
    tags: list[str],
    attribution: str | None = None,
) -> dict[str, Any]:
    return {
        "id": entry_id,
        "title": title,
        "creator": creator,
        "license": lic,
        "license_version": lic_ver,
        "source": source,
        "url": url,
        "foreign_landing_url": foreign_landing_url,
        "attribution": attribution or _build_attribution(title, creator, lic, lic_ver, source, foreign_landing_url),
        "duration_s": float(duration_s),
        "moods": list(moods),
        "energy": energy,
        "tags": list(tags),
    }


# ---------------------------------------------------------------------------
# Vetted Curated Openverse Music Catalog (CC0 / CC-BY, Documentary-Appropriate)
# Ordered warmest/cleanest first per mood. Direct CDN URLs bypass search quota.
# ---------------------------------------------------------------------------
CURATED_OPENVERSE_MUSIC: dict[str, list[dict[str, Any]]] = {
    "classic": [
        _make_entry(
            entry_id="fs-353156",
            title="Soundscape - Last 31 - Cinematic Piano",
            creator="Tri-Tachyon",
            lic="by",
            lic_ver="3.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/353/353156_3492460-hq.mp3",
            foreign_landing_url="https://freesound.org/people/Tri-Tachyon/sounds/353156/",
            duration_s=36.5,
            moods=["classic", "ember"],
            energy="low-mid",
            tags=["piano", "cinematic", "ambient", "documentary", "minimal"],
        ),
        _make_entry(
            entry_id="jamendo-2323647",
            title="Dieu N'est Pas Numérique (Violin Ambient Duet Mix)",
            creator="Jamendo Artist (track 2323647)",
            lic="by",
            lic_ver="3.0",
            source="jamendo",
            url="https://prod-1.storage.jamendo.com/?trackid=2323647&format=mp32",
            foreign_landing_url="https://www.jamendo.com/track/2323647",
            duration_s=248.4,
            moods=["classic", "ember"],
            energy="mid",
            tags=["violin", "ambient", "cinematic", "documentary", "pulse"],
        ),
        _make_entry(
            entry_id="fs-587892",
            title="Calm relaxing loop",
            creator="BloodPixelHero",
            lic="by",
            lic_ver="4.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/587/587892_10182789-hq.mp3",
            foreign_landing_url="https://freesound.org/people/BloodPixelHero/sounds/587892/",
            duration_s=198.4,
            moods=["classic", "cyber"],
            energy="low-mid",
            tags=["calm", "ambient", "loop", "relaxing", "background"],
        ),
        _make_entry(
            entry_id="fs-632109",
            title="Cinematic Ambient ,Bart.wav",
            creator="Freesound user 11993891",
            lic="cc0",
            lic_ver="1.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/632/632109_11993891-hq.mp3",
            foreign_landing_url="https://freesound.org/s/632109/",
            duration_s=160.0,
            moods=["classic", "thermal"],
            energy="low-mid",
            tags=["cinematic", "ambient", "atmospheric", "documentary"],
        ),
        _make_entry(
            entry_id="fs-572186",
            title="A moment of blessed calm",
            creator="BloodPixelHero",
            lic="by",
            lic_ver="4.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/572/572186_10182789-hq.mp3",
            foreign_landing_url="https://freesound.org/people/BloodPixelHero/sounds/572186/",
            duration_s=140.0,
            moods=["classic", "ember"],
            energy="low",
            tags=["calm", "ambient", "warm", "background"],
        ),
    ],
    "ember": [
        _make_entry(
            entry_id="jamendo-2323647",
            title="Dieu N'est Pas Numérique (Violin Ambient Duet Mix)",
            creator="Jamendo Artist (track 2323647)",
            lic="by",
            lic_ver="3.0",
            source="jamendo",
            url="https://prod-1.storage.jamendo.com/?trackid=2323647&format=mp32",
            foreign_landing_url="https://www.jamendo.com/track/2323647",
            duration_s=248.4,
            moods=["ember", "classic"],
            energy="mid",
            tags=["violin", "warm", "ambient", "cinematic", "documentary"],
        ),
        _make_entry(
            entry_id="jamendo-2323648",
            title="Dieu N'est Pas Numérique (Romantic Ambient Mix)",
            creator="Jamendo Artist (track 2323648)",
            lic="by",
            lic_ver="3.0",
            source="jamendo",
            url="https://prod-1.storage.jamendo.com/?trackid=2323648&format=mp32",
            foreign_landing_url="https://www.jamendo.com/track/2323648",
            duration_s=62.0,
            moods=["ember", "classic"],
            energy="low-mid",
            tags=["warm", "romantic", "ambient", "cinematic"],
        ),
        _make_entry(
            entry_id="fs-572186",
            title="A moment of blessed calm",
            creator="BloodPixelHero",
            lic="by",
            lic_ver="4.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/572/572186_10182789-hq.mp3",
            foreign_landing_url="https://freesound.org/people/BloodPixelHero/sounds/572186/",
            duration_s=140.0,
            moods=["ember", "classic"],
            energy="low",
            tags=["calm", "warm", "ambient"],
        ),
        _make_entry(
            entry_id="fs-609657",
            title="Slow Sad Mood Orchestral Strings Choir Cinematic Ambient Atmo Music Surround.wav",
            creator="Freesound user 2282212",
            lic="cc0",
            lic_ver="1.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/609/609657_2282212-hq.mp3",
            foreign_landing_url="https://freesound.org/s/609657/",
            duration_s=82.0,
            moods=["ember", "thermal"],
            energy="low",
            tags=["orchestral", "strings", "cinematic", "ambient", "atmospheric"],
        ),
    ],
    "cyber": [
        _make_entry(
            entry_id="fs-581809",
            title="Ambient rise PAD.wav",
            creator="Johnnie_Holiday",
            lic="cc0",
            lic_ver="1.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/581/581809_4819210-hq.mp3",
            foreign_landing_url="https://freesound.org/people/Johnnie_Holiday/sounds/581809/",
            duration_s=32.0,
            moods=["cyber"],
            energy="low-mid",
            tags=["ambient", "pad", "synth", "calm", "electronic"],
        ),
        _make_entry(
            entry_id="fs-587892",
            title="Calm relaxing loop",
            creator="BloodPixelHero",
            lic="by",
            lic_ver="4.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/587/587892_10182789-hq.mp3",
            foreign_landing_url="https://freesound.org/people/BloodPixelHero/sounds/587892/",
            duration_s=198.4,
            moods=["cyber", "classic"],
            energy="low-mid",
            tags=["calm", "ambient", "loop", "electronic"],
        ),
        _make_entry(
            entry_id="fs-590140",
            title="Atmosphere Trance (Naden style music).mp3",
            creator="Johnnie_Holiday",
            lic="cc0",
            lic_ver="1.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/590/590140_4819210-hq.mp3",
            foreign_landing_url="https://freesound.org/people/Johnnie_Holiday/sounds/590140/",
            duration_s=34.6,
            moods=["cyber"],
            energy="mid-high",
            tags=["atmosphere", "electronic", "pulse", "synth"],
        ),
    ],
    "thermal": [
        _make_entry(
            entry_id="fs-609657",
            title="Slow Sad Mood Orchestral Strings Choir Cinematic Ambient Atmo Music Surround.wav",
            creator="Freesound user 2282212",
            lic="cc0",
            lic_ver="1.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/609/609657_2282212-hq.mp3",
            foreign_landing_url="https://freesound.org/s/609657/",
            duration_s=82.0,
            moods=["thermal", "ember"],
            energy="low",
            tags=["orchestral", "strings", "atmospheric", "tension"],
        ),
        _make_entry(
            entry_id="fs-572268",
            title="Emotional charge",
            creator="BloodPixelHero",
            lic="by",
            lic_ver="4.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/572/572268_10182789-hq.mp3",
            foreign_landing_url="https://freesound.org/people/BloodPixelHero/sounds/572268/",
            duration_s=217.6,
            moods=["thermal"],
            energy="mid",
            tags=["emotional", "cinematic", "pulse", "ambient"],
        ),
        _make_entry(
            entry_id="fs-795808",
            title="Cinematic Ambient",
            creator="Freesound user 16936704",
            lic="by",
            lic_ver="4.0",
            source="freesound",
            url="https://cdn.freesound.org/previews/795/795808_16936704-hq.mp3",
            foreign_landing_url="https://freesound.org/s/795808/",
            duration_s=415.7,
            moods=["thermal", "classic"],
            energy="low-mid",
            tags=["cinematic", "ambient", "atmospheric", "documentary"],
        ),
    ],
}

# Verified CC0 Freesound Real SFX catalog (indexed by Openverse)
CURATED_OPENVERSE_SFX: dict[str, dict[str, Any]] = {
    "whoosh": _make_entry(
        entry_id="fs-60007",
        title="Swipe Whoosh",
        creator="qubodup",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/60/60007_71257-hq.mp3",
        foreign_landing_url="https://freesound.org/s/60007/",
        duration_s=0.45,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="mid",
        tags=["whoosh", "swipe", "air", "transition"],
    ),
    "whoosh_air": _make_entry(
        entry_id="fs-60026",
        title="Swosh swoosh whoosh air sound, free, high quality",
        creator="qubodup",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/60/60026_71257-hq.mp3",
        foreign_landing_url="https://freesound.org/s/60026/",
        duration_s=0.49,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low-mid",
        tags=["whoosh", "swoosh", "air", "soft", "transition"],
    ),
    "swell": _make_entry(
        entry_id="fs-351256",
        title="Deep Whoosh #1",
        creator="Freesound user 2247456",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/351/351256_2247456-hq.mp3",
        foreign_landing_url="https://freesound.org/s/351256/",
        duration_s=3.16,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="mid",
        tags=["swell", "deep", "whoosh", "riser", "cinematic"],
    ),
    "chalk": _make_entry(
        entry_id="fs-619018",
        title="Chalk writing on board.mp3",
        creator="Freesound user 781461",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/619/619018_781461-hq.mp3",
        foreign_landing_url="https://freesound.org/s/619018/",
        duration_s=6.11,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low",
        tags=["chalk", "blackboard", "writing", "board", "foley"],
    ),
    "scribble": _make_entry(
        entry_id="fs-210319",
        title="20131209_writing on a blackboard_OlympusLS10_xy.wav",
        creator="Freesound user 3844637",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/210/210319_3844637-hq.mp3",
        foreign_landing_url="https://freesound.org/s/210319/",
        duration_s=7.32,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low",
        tags=["scribble", "chalk", "blackboard", "writing", "sketch"],
    ),
    "tick": _make_entry(
        entry_id="fs-640020",
        title="Basic Mouse Click UI",
        creator="Freesound user 11135759",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/640/640020_11135759-hq.mp3",
        foreign_landing_url="https://freesound.org/s/640020/",
        duration_s=0.04,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low",
        tags=["tick", "click", "ui", "mechanical", "switch"],
    ),
    "click_soft": _make_entry(
        entry_id="fs-253168",
        title="SFX UI Button Click",
        creator="Freesound user 4404552",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/253/253168_4404552-hq.mp3",
        foreign_landing_url="https://freesound.org/s/253168/",
        duration_s=0.16,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low",
        tags=["click", "soft", "button", "ui", "tap"],
    ),
    "chime": _make_entry(
        entry_id="fs-215415",
        title="Ping!",
        creator="Freesound user 1038806",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/215/215415_1038806-hq.mp3",
        foreign_landing_url="https://freesound.org/s/215415/",
        duration_s=6.04,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low-mid",
        tags=["chime", "ping", "bell", "glass", "reveal"],
    ),
    "spark": _make_entry(
        entry_id="fs-561287",
        title="Magic Wings - Soft",
        creator="Freesound user 245685",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/561/561287_245685-hq.mp3",
        foreign_landing_url="https://freesound.org/s/561287/",
        duration_s=5.06,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low",
        tags=["spark", "shimmer", "soft", "reveal", "insight"],
    ),
    "bell_pad": _make_entry(
        entry_id="fs-198416",
        title="ambientBell.wav",
        creator="Freesound user 3581173",
        lic="cc0",
        lic_ver="1.0",
        source="freesound",
        url="https://cdn.freesound.org/previews/198/198416_3581173-hq.mp3",
        foreign_landing_url="https://freesound.org/s/198416/",
        duration_s=20.0,
        moods=["classic", "ember", "cyber", "thermal"],
        energy="low",
        tags=["bell", "ambient", "pad", "chime", "warm"],
    ),
}

_BAD_MUSIC_TITLE_RE = re.compile(
    r"\b(vocal|singing|lyrics|podcast|interview|speech|talking|comedy|scream|horror|metal|punk|rap|dubstep|alarm|siren)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Optional Openverse OAuth2 Authentication
# ---------------------------------------------------------------------------
def register_openverse_app(name: str, description: str, email: str) -> dict[str, Any]:
    """Register an Openverse API app to lift anonymous 10/day search limits to 10,000/day."""
    payload = json.dumps({"name": name, "description": description, "email": email}).encode("utf-8")
    req = urllib.request.Request(
        f"{OPENVERSE_API_BASE}/auth_tokens/register/",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_oauth_token(client_id: str | None = None, client_secret: str | None = None) -> str | None:
    """Exchange client_credentials for a cached Openverse Bearer token if configured."""
    style = _load_style_json()
    cid = (client_id or os.environ.get("OPENVERSE_CLIENT_ID") or style.get("openverse_client_id") or "").strip()
    csec = (client_secret or os.environ.get("OPENVERSE_CLIENT_SECRET") or style.get("openverse_client_secret") or "").strip()
    if not cid or not csec:
        return None

    cache_dir = get_openverse_cache_dir()
    tok_path = cache_dir / "token_cache.json"
    now = time.time()
    if tok_path.exists():
        try:
            cached = json.loads(tok_path.read_text(encoding="utf-8"))
            if cached.get("client_id") == cid and float(cached.get("expires_at", 0)) > now + 60.0 and cached.get("access_token"):
                return str(cached["access_token"])
        except Exception:
            pass

    body = urllib.parse.urlencode(
        {"client_id": cid, "client_secret": csec, "grant_type": "client_credentials"}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{OPENVERSE_API_BASE}/auth_tokens/token/",
        data=body,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        token = data.get("access_token")
        expires_in = float(data.get("expires_in", 36000))
        if token:
            tok_path.write_text(
                json.dumps({"client_id": cid, "access_token": token, "expires_at": now + expires_in}, indent=2),
                encoding="utf-8",
            )
            return str(token)
    except Exception as exc:
        print(f"[openverse] OAuth token fetch skipped ({exc}); using anonymous/curated mode.", flush=True)
    return None


def _has_oauth_configured() -> bool:
    style = _load_style_json()
    cid = (os.environ.get("OPENVERSE_CLIENT_ID") or style.get("openverse_client_id") or "").strip()
    csec = (os.environ.get("OPENVERSE_CLIENT_SECRET") or style.get("openverse_client_secret") or "").strip()
    return bool(cid and csec)


# ---------------------------------------------------------------------------
# Search Cache & Curated Fallback
# ---------------------------------------------------------------------------
def _load_search_cache(cache_dir: Path) -> dict[str, Any]:
    p = cache_dir / "search_cache.json"
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {}


def _save_search_cache(cache_dir: Path, cache: dict[str, Any]) -> None:
    p = cache_dir / "search_cache.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def _curated_fallback(query: str, kind: str) -> list[dict[str, Any]]:
    tokens = {t for t in re.findall(r"[a-z0-9]+", (query or "").lower()) if len(t) >= 2}
    if kind == "sfx":
        pool = list(CURATED_OPENVERSE_SFX.values())
    else:
        seen: set[str] = set()
        pool = []
        for items in CURATED_OPENVERSE_MUSIC.values():
            for it in items:
                if it["id"] not in seen:
                    seen.add(it["id"])
                    pool.append(it)

    def _score(it: dict[str, Any]) -> int:
        hay = " ".join([it.get("title", ""), " ".join(it.get("tags", [])), " ".join(it.get("moods", []))]).lower()
        return sum(1 for t in tokens if t in hay)

    ranked = sorted(pool, key=_score, reverse=True)
    return ranked


def _normalize_api_result(raw: dict[str, Any], kind: str) -> dict[str, Any] | None:
    url = raw.get("url") or raw.get("file_url")
    if not url:
        return None
    lic = str(raw.get("license") or "").lower()
    if any(bad in lic for bad in ("nc", "nd")):
        return None
    dur_ms = raw.get("duration")
    dur_s = float(dur_ms) / 1000.0 if isinstance(dur_ms, (int, float)) else 0.0
    title = str(raw.get("title") or "Untitled").strip()
    creator = str(raw.get("creator") or "").strip()
    lic_ver = str(raw.get("license_version") or "").strip()
    source = str(raw.get("source") or "").strip()
    landing = str(raw.get("foreign_landing_url") or raw.get("foreignLandingUrl") or "").strip()
    attr = str(raw.get("attribution") or "").strip() or _build_attribution(title, creator, lic, lic_ver, source, landing)
    tags_raw = raw.get("tags") or []
    tags = [str(t.get("name") if isinstance(t, dict) else t) for t in tags_raw][:12]
    return {
        "id": str(raw.get("id") or hashlib.sha1(url.encode("utf-8")).hexdigest()[:12]),
        "title": title,
        "creator": creator,
        "license": lic,
        "license_version": lic_ver,
        "source": source,
        "url": url,
        "foreign_landing_url": landing,
        "attribution": attr,
        "duration_s": round(dur_s, 3),
        "moods": [],
        "energy": "auto",
        "tags": tags,
        "kind": kind,
    }


def search_openverse_audio(
    query: str,
    kind: str = "music",
    license_filter: str | None = None,
    source: str | None = None,
    min_duration_s: float | None = None,
    max_duration_s: float | None = None,
    page_size: int = 12,
    use_cache: bool = True,
) -> list[dict[str, Any]]:
    """
    Search Openverse audio API with 7-day cache & curated fallback on 429/offline.

    Pitfall guard: Freesound SFX entries in Openverse carry `category=None`, so we
    never pass `category=sound_effect` for `kind="sfx"`; instead we filter by
    `source="freesound"`, `license="cc0"`, and duration bounds.
    """
    norm_kind = "sfx" if kind.strip().lower() in {"sfx", "sound_effect", "foley"} else "music"
    eff_license = license_filter or ("cc0" if norm_kind == "sfx" else "cc0,pdm,by,by-sa")
    eff_source = source if source is not None else ("freesound" if norm_kind == "sfx" else None)
    eff_min_dur = min_duration_s if min_duration_s is not None else (0.04 if norm_kind == "sfx" else 25.0)
    eff_max_dur = max_duration_s if max_duration_s is not None else (15.0 if norm_kind == "sfx" else None)

    params: dict[str, Any] = {
        "q": query.strip(),
        "license": eff_license,
        "page_size": max(1, min(20, int(page_size))),
    }
    if eff_source:
        params["source"] = eff_source

    cache_dir = get_openverse_cache_dir()
    cache_key = hashlib.sha256(
        json.dumps({"kind": norm_kind, "params": params, "min": eff_min_dur, "max": eff_max_dur}, sort_keys=True).encode("utf-8")
    ).hexdigest()[:20]

    cache = _load_search_cache(cache_dir) if use_cache else {}
    if use_cache and cache_key in cache:
        rec = cache[cache_key]
        if (time.time() - float(rec.get("ts", 0))) < SEARCH_CACHE_TTL_S and isinstance(rec.get("results"), list):
            return rec["results"]

    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    token = get_oauth_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"{OPENVERSE_API_BASE}/audio/?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw_results = data.get("results") or []
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            print(
                "[openverse] Anonymous search limit reached (10/day); set OPENVERSE_CLIENT_ID/"
                "OPENVERSE_CLIENT_SECRET for 10k/day — using vetted curated catalog.",
                flush=True,
            )
        else:
            print(f"[openverse] HTTP {exc.code} searching '{query}'; using vetted curated catalog.", flush=True)
        return _curated_fallback(query, norm_kind)
    except Exception as exc:
        print(f"[openverse] Offline/error searching '{query}' ({exc}); using vetted curated catalog.", flush=True)
        return _curated_fallback(query, norm_kind)

    cleaned: list[tuple[int, dict[str, Any]]] = []
    for raw in raw_results:
        item = _normalize_api_result(raw, norm_kind)
        if item is None:
            continue
        dur = float(item.get("duration_s", 0.0))
        if eff_min_dur is not None and dur > 0.0 and dur < eff_min_dur:
            continue
        if eff_max_dur is not None and dur > eff_max_dur:
            continue
        if norm_kind == "music" and _BAD_MUSIC_TITLE_RE.search(item.get("title", "")):
            continue
        score = 0
        if item["license"] == "cc0":
            score += 3
        elif item["license"] in {"pdm", "by"}:
            score += 2
        if norm_kind == "music" and dur >= 60.0:
            score += 2
        if norm_kind == "sfx" and 0.08 <= dur <= 4.5:
            score += 2
        cleaned.append((score, item))

    cleaned.sort(key=lambda pair: pair[0], reverse=True)
    results = [it for _, it in cleaned]
    if not results:
        return _curated_fallback(query, norm_kind)

    if use_cache:
        cache[cache_key] = {"ts": time.time(), "query": query, "results": results}
        _save_search_cache(cache_dir, cache)
    return results


# ---------------------------------------------------------------------------
# Atomic Download + ffprobe Verification
# ---------------------------------------------------------------------------
def _probe_audio_ok(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 1024:
        return False
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-select_streams", "a:0",
                "-show_entries", "stream=codec_type,duration",
                "-of", "csv=p=0", str(path),
            ],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=15,
        ).strip()
        return "audio" in out
    except Exception:
        return False


def _ext_from_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    suffix = Path(parsed.path).suffix.lower()
    if suffix in {".mp3", ".wav", ".ogg", ".flac", ".m4a"}:
        return suffix
    qs = urllib.parse.parse_qs(parsed.query)
    fmt = (qs.get("format") or [""])[0].lower()
    if "mp3" in fmt:
        return ".mp3"
    if "ogg" in fmt:
        return ".ogg"
    if "flac" in fmt:
        return ".flac"
    return ".mp3"


def download_openverse_audio(
    item: dict[str, Any],
    cache_dir: Path | None = None,
    timeout_s: int = DEFAULT_DOWNLOAD_TIMEOUT_S,
) -> Path:
    """
    Download an Openverse audio item atomically into the persistent cache.
    Uses `timeout_s >= 90` by default because Freesound CDN throttles streams past ~1.13 MB.
    """
    url = str(item["url"])
    root = cache_dir if cache_dir is not None else get_openverse_cache_dir()
    media_dir = root / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    safe_id = re.sub(r"[^A-Za-z0-9._-]+", "_", str(item.get("id") or "track"))[:36]
    url_hash = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    ext = _ext_from_url(url)
    out_path = media_dir / f"{safe_id}_{url_hash}{ext}"
    meta_path = out_path.with_suffix(".meta.json")

    if out_path.exists() and _probe_audio_ok(out_path):
        if not meta_path.exists():
            meta_path.write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
        return out_path

    tmp_path = out_path.with_suffix(out_path.suffix + ".tmp")
    tmp_path.unlink(missing_ok=True)

    # Prefer curl.exe if available on Windows for rock-solid CDN streaming & timeout control;
    # otherwise use stdlib urllib with chunked copy.
    curl_exe = shutil.which("curl") or shutil.which("curl.exe")
    last_err: Exception | None = None
    if curl_exe:
        try:
            subprocess.run(
                [curl_exe, "-sSLf", "-m", str(int(timeout_s)), "-A", USER_AGENT, "-o", str(tmp_path), url],
                check=True,
                timeout=timeout_s + 10,
            )
        except Exception as exc:
            last_err = exc
            tmp_path.unlink(missing_ok=True)

    if not tmp_path.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout_s) as resp, open(tmp_path, "wb") as wf:
                shutil.copyfileobj(resp, wf, length=65536)
            last_err = None
        except Exception as exc:
            last_err = exc
            tmp_path.unlink(missing_ok=True)

    if last_err is not None or not tmp_path.exists():
        raise RuntimeError(f"Failed downloading {url}: {last_err}")

    if not _probe_audio_ok(tmp_path):
        tmp_path.unlink(missing_ok=True)
        raise RuntimeError(f"Downloaded file failed ffprobe audio check: {url}")

    tmp_path.replace(out_path)
    meta_path.write_text(json.dumps(item, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# High-Level Music Selector & Attribution Writers
# ---------------------------------------------------------------------------
def select_openverse_music(
    mood: str = "classic",
    query: str | None = None,
    count: int = 1,
    prefer_live: bool = False,
    seed: int = 0,
) -> list[tuple[Path, dict[str, Any]]]:
    """
    Select & download `count` unique documentary-friendly Openverse music tracks.
    Defaults to vetted CURATED_OPENVERSE_MUSIC[mood] (zero search-quota usage).
    """
    mood_k = (mood or "classic").strip().lower()
    if query or prefer_live:
        q = query or {
            "classic": "ambient piano minimal cinematic",
            "ember": "warm acoustic ambient cinematic",
            "cyber": "minimal synth ambient pulse",
            "thermal": "atmospheric electronic ambient",
        }.get(mood_k, "cinematic ambient")
        candidates = search_openverse_audio(q, kind="music", page_size=12)
    else:
        base = list(CURATED_OPENVERSE_MUSIC.get(mood_k, CURATED_OPENVERSE_MUSIC["classic"]))
        if seed and len(base) > 1:
            rot = int(seed) % len(base)
            candidates = base[rot:] + base[:rot]
        else:
            candidates = base

    picked: list[tuple[Path, dict[str, Any]]] = []
    seen_ids: set[str] = set()
    for item in candidates:
        if len(picked) >= max(1, int(count)):
            break
        iid = str(item.get("id") or item.get("url"))
        if iid in seen_ids:
            continue
        try:
            local_p = download_openverse_audio(item)
            picked.append((local_p, item))
            seen_ids.add(iid)
        except Exception as exc:
            print(f"[openverse] Skipping track {item.get('title')!r}: {exc}", flush=True)
    return picked


def write_audio_credits(
    items: list[dict[str, Any]],
    out_dir: Path,
    slug: str | None = None,
) -> tuple[Path, Path]:
    """Write deduplicated `audio_credits.json` and human-readable `CREDITS.txt`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "audio_credits.json"
    txt_path = out_dir / "CREDITS.txt"

    dedup: dict[str, dict[str, Any]] = {}
    # Preserve existing credits when appending new topic SFX/music
    if json_path.exists():
        try:
            prev = json.loads(json_path.read_text(encoding="utf-8"))
            for entry in prev.get("items", []):
                key = str(entry.get("id") or entry.get("url") or entry.get("title"))
                if key:
                    dedup[key] = entry
        except Exception:
            pass

    for item in items:
        key = str(item.get("id") or item.get("url") or item.get("title"))
        if key:
            dedup[key] = {
                "id": item.get("id"),
                "role": item.get("role", "audio"),
                "title": item.get("title"),
                "creator": item.get("creator"),
                "license": item.get("license"),
                "license_version": item.get("license_version"),
                "source": item.get("source"),
                "url": item.get("url"),
                "foreign_landing_url": item.get("foreign_landing_url"),
                "attribution": item.get("attribution")
                or _build_attribution(
                    str(item.get("title") or "Untitled"),
                    item.get("creator"),
                    str(item.get("license") or ""),
                    item.get("license_version"),
                    str(item.get("source") or ""),
                    item.get("foreign_landing_url"),
                ),
            }

    final_items = list(dedup.values())
    payload = {
        "project": slug or out_dir.name,
        "generated_by": "theory-explainer/lib/openverse.py",
        "items": final_items,
    }
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        f"Audio Credits — {payload['project']}",
        "=" * 48,
        "",
    ]
    by_items = [x for x in final_items if str(x.get("license", "")).lower() not in {"cc0", "pdm"}]
    cc0_items = [x for x in final_items if str(x.get("license", "")).lower() in {"cc0", "pdm"}]
    if by_items:
        lines.append("Attribution Required (CC-BY / CC-BY-SA):")
        for x in by_items:
            lines.append(f"  - [{x.get('role', 'audio')}] {x['attribution']}")
        lines.append("")
    if cc0_items:
        lines.append("Public Domain / CC0 (Attribution Appreciated):")
        for x in cc0_items:
            lines.append(f"  - [{x.get('role', 'audio')}] {x['attribution']}")
        lines.append("")
    if not final_items:
        lines.append("  (No external Openverse tracks recorded.)")
    txt_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return json_path, txt_path
