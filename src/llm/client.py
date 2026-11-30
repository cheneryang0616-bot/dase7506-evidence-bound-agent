"""Minimal OpenAI-compatible client with an on-disk replay cache.

The course reproduction agent must be able to rerun the reported results
without an API key.  `chat(..., live=False)` therefore reads a cached
response keyed by a hash of the full request; `live=True` calls the API and
writes a new cache entry.  No key is ever stored in the repository.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(os.environ.get("MODEL_CONFIG", str(ROOT / "configs" / "model.json")))
if not CONFIG.is_absolute():
    CONFIG = ROOT / CONFIG
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def _load_dotenv() -> None:
    """Load KEY=VALUE lines from .env if present; never override real env vars."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _cache_path(cfg: dict, request: dict) -> Path:
    payload = json.dumps(
        {"request": request, "provider": cfg.get("provider"), "base_url": cfg.get("base_url")},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
    return ROOT / cfg.get("cache_dir", "artifacts/llm_cache") / f"{digest}.json"


def chat(messages: list[dict], *, live: bool = False, **overrides) -> str:
    """Return the assistant text for `messages`.

    Cached by default.  Set live=True (and export the key named in the
    config) to regenerate.  Extra keyword arguments override config values.
    """
    cfg = load_config()
    cfg.update({k: v for k, v in overrides.items() if v is not None})
    request = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": cfg.get("temperature", 0),
        "max_tokens": cfg.get("max_tokens", 512),
    }
    path = _cache_path(cfg, request)
    if path.exists() and not live:
        return json.loads(path.read_text(encoding="utf-8"))["content"]

    _load_dotenv()
    key = os.environ.get(cfg["api_key_env"], "").strip()
    if not key:
        raise RuntimeError(
            f"{cfg['api_key_env']} is not set and no cache hit was found at {path}. "
            "Run once with live=True to create the cache."
        )
    body = json.dumps(request).encode("utf-8")
    req = urllib.request.Request(
        cfg["base_url"].rstrip("/") + "/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": UA,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"LLM HTTP {exc.code}: {detail}") from exc
    content = data["choices"][0]["message"]["content"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "content": content,
                "model": cfg["model"],
                "request_hash": path.stem,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "usage": data.get("usage", {}),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return content
