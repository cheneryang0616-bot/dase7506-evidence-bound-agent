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
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(os.environ.get("MODEL_CONFIG", str(ROOT / "configs" / "model.json")))
if not CONFIG.is_absolute():
    CONFIG = ROOT / CONFIG
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
_TRACE: ContextVar[list | None] = ContextVar("llm_trace", default=None)


@contextmanager
def trace_requests():
    records = []
    token = _TRACE.set(records)
    try:
        yield records
    finally:
        _TRACE.reset(token)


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
    override_fields = {k: v for k, v in overrides.items() if v is not None}
    if cfg.get("use_configured_budget"):
        override_fields.pop("max_tokens", None)
    cfg.update(override_fields)
    request = {
        "model": cfg["model"],
        "messages": messages,
        "temperature": cfg.get("temperature", 0),
        "max_tokens": cfg.get("max_tokens", 512),
    }
    for key in ("thinking", "reasoning_effort", "response_format"):
        if key in cfg:
            request[key] = cfg[key]
    path = _cache_path(cfg, request)
    request_trace = {"request_hash": path.stem, "model": cfg["model"], "max_tokens": request["max_tokens"]}
    trace = _TRACE.get()
    if trace is not None:
        trace.append(request_trace)
    if path.exists() and not live:
        entry = json.loads(path.read_text(encoding="utf-8"))
        request_trace.update({k: entry.get(k) for k in ("finish_reason", "response_model", "usage", "created_at", "duration_s")})
        request_trace["status"] = "cache_hit"
        return entry["content"]
    if not live and (cfg.get("strict_replay") or os.environ.get("STRICT_LLM_REPLAY") == "1"):
        request_trace["status"] = "cache_miss"
        raise RuntimeError(f"strict replay cache miss: {path.stem}")

    _load_dotenv()
    key = os.environ.get(cfg["api_key_env"], "").strip()
    if not key:
        request_trace["status"] = "missing_api_key"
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
    started = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=cfg.get("timeout_s", 90)) as resp:
            data = json.load(resp)
    except urllib.error.HTTPError as exc:
        request_trace.update(status="http_error", http_status=exc.code)
        detail = exc.read().decode("utf-8", "replace").replace(key, "[REDACTED]")[:500]
        raise RuntimeError(f"LLM HTTP {exc.code}: {detail}") from exc
    except (OSError, ValueError):
        request_trace["status"] = "transport_error"
        raise
    choice = data["choices"][0]
    content = choice["message"].get("content") or ""
    entry = {
        "content": content, "model": cfg["model"], "request_hash": path.stem,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "usage": data.get("usage", {}), "response_model": data.get("model"),
        "finish_reason": choice.get("finish_reason"), "duration_s": round(time.monotonic() - started, 3),
    }
    request_trace.update({k: v for k, v in entry.items() if k != "content"}, status="live")
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        try:
            json.dump(entry, tmp, ensure_ascii=False, indent=2)
            tmp.close()
            Path(tmp.name).replace(path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    return content
