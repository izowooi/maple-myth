"""Small, reproducible client for the official Wikimedia APIs used by the collector."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Iterable

import requests


DEFAULT_USER_AGENT = (
    "MapleMythCollector/1.0 "
    "(https://github.com/izowooi/maple-myth; offline educational mobile app)"
)


class PermanentApiError(RuntimeError):
    """A syntactically valid API response that retries cannot repair."""


class WikimediaClient:
    """HTTP JSON client with an on-disk cache, throttling, and bounded retries."""

    def __init__(
        self,
        cache_dir: Path,
        user_agent: str = DEFAULT_USER_AGENT,
        min_interval_seconds: float = 0.2,
        retries: int = 5,
        timeout_seconds: int = 60,
        refresh: bool = False,
    ) -> None:
        if not user_agent.strip():
            raise ValueError("A descriptive User-Agent is required by Wikimedia policy")
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.min_interval_seconds = max(0.0, min_interval_seconds)
        self.retries = max(1, retries)
        self.timeout_seconds = timeout_seconds
        self.refresh = refresh
        self._last_request_at = 0.0
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": user_agent,
                "Accept": "application/json",
                "Accept-Encoding": "gzip, deflate",
            }
        )

    @staticmethod
    def _cache_key(url: str, params: dict[str, Any]) -> str:
        canonical = json.dumps(
            {"url": url, "params": sorted((key, str(value)) for key, value in params.items())},
            ensure_ascii=True,
            separators=(",", ":"),
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def get_json(self, url: str, params: dict[str, Any], namespace: str) -> dict[str, Any]:
        cache_path = self.cache_dir / namespace / f"{self._cache_key(url, params)}.json"
        if cache_path.exists() and not self.refresh:
            return json.loads(cache_path.read_text(encoding="utf-8"))

        last_error: Exception | None = None
        for attempt in range(self.retries):
            delay = self.min_interval_seconds - (time.monotonic() - self._last_request_at)
            if delay > 0:
                time.sleep(delay)
            try:
                response = self.session.get(url, params=params, timeout=self.timeout_seconds)
                self._last_request_at = time.monotonic()
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry_after = response.headers.get("Retry-After")
                    wait = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                    time.sleep(min(wait, 30))
                    continue
                response.raise_for_status()
                payload = response.json()
                if "error" in payload:
                    raise PermanentApiError(f"Wikimedia API error: {payload['error']}")
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                temporary = cache_path.with_suffix(".tmp")
                temporary.write_text(
                    json.dumps(payload, ensure_ascii=False, sort_keys=True), encoding="utf-8"
                )
                temporary.replace(cache_path)
                return payload
            except PermanentApiError:
                raise
            except (requests.RequestException, ValueError, RuntimeError) as error:
                last_error = error
                if attempt + 1 < self.retries:
                    time.sleep(min(2**attempt, 30))
        raise RuntimeError(f"Request failed after {self.retries} attempts: {url}") from last_error

    def download(
        self,
        url: str,
        destination: Path,
        max_bytes: int,
        min_interval_seconds: float | None = None,
    ) -> int:
        """Download a bounded media file atomically, returning its byte count."""

        destination.parent.mkdir(parents=True, exist_ok=True)
        interval = self.min_interval_seconds if min_interval_seconds is None else min_interval_seconds
        last_error: Exception | None = None
        for attempt in range(self.retries):
            delay = max(0.0, interval - (time.monotonic() - self._last_request_at))
            if delay > 0:
                time.sleep(delay)
            temporary = destination.with_suffix(destination.suffix + ".part")
            try:
                with self.session.get(url, stream=True, timeout=self.timeout_seconds) as response:
                    self._last_request_at = time.monotonic()
                    if response.status_code in {429, 500, 502, 503, 504}:
                        time.sleep(min(2**attempt, 30))
                        continue
                    response.raise_for_status()
                    expected = response.headers.get("Content-Length")
                    if expected and int(expected) > max_bytes:
                        raise ValueError(f"media exceeds {max_bytes} bytes: {expected}")
                    total = 0
                    digest = hashlib.sha256()
                    with temporary.open("wb") as output:
                        for chunk in response.iter_content(chunk_size=64 * 1024):
                            if not chunk:
                                continue
                            total += len(chunk)
                            if total > max_bytes:
                                raise ValueError(f"media exceeded {max_bytes} bytes while streaming")
                            digest.update(chunk)
                            output.write(chunk)
                    if total == 0:
                        raise ValueError("downloaded media is empty")
                    temporary.replace(destination)
                    return total
            except (requests.RequestException, OSError, ValueError) as error:
                last_error = error
                temporary.unlink(missing_ok=True)
                if attempt + 1 < self.retries:
                    time.sleep(min(2**attempt, 30))
        raise RuntimeError(f"Media download failed: {url}") from last_error


def chunks(values: Iterable[Any], size: int) -> Iterable[list[Any]]:
    batch: list[Any] = []
    for value in values:
        batch.append(value)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch


def html_text(value: Any) -> str:
    """Return an extmetadata value without making assumptions about missing keys."""

    if isinstance(value, dict):
        value = value.get("value", "")
    return str(value or "").strip()
