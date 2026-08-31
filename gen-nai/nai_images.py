#!/usr/bin/env python3
"""Plan and generate one NovelAI V5 Maple Myth image per explicit invocation."""

from __future__ import annotations

import argparse
import base64
import contextlib
import fcntl
import hashlib
import io
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


GENERATION_VERSION = "maple-myth-nai-v5-v1"
MODEL = "nai-diffusion-5-full"
API_ROOT = "https://image.novelai.net"
GENERATION_URL = f"{API_ROOT}/ai/generate-image"
SUBSCRIPTION_URL = f"{API_ROOT}/user/subscription"
INFORMATION_URL = f"{API_ROOT}/user/information"
MODEL_PROBE_URL = f"{API_ROOT}/ai/generate-image/suggest-tags"
GENERATED_SOURCE_URL = "https://novelai.net/image"
GENERATED_RIGHTS_URL = "https://docs.novelai.net/en/faq/"
EXPECTED_COUNT = 365
WIDTH = 1024
HEIGHT = 1024
STEPS = 23
SCALE = 7.0
SAMPLER = "k_euler_ancestral"
NOISE_SCHEDULE = "karras"
STYLE_IDS = {
    "regal_classical",
    "celestial_symmetry",
    "graphic_myth",
    "lyrical_watercolor",
    "intimate_portrait",
    "ominous_regal",
    "epic_warrior",
    "kinetic_game_cg",
}

STYLE_PRESETS: dict[str, dict[str, Any]] = {
    "regal_classical": {
        "sourcePromptIndexes": [1, 4],
        "tags": [
            "traditional media",
            "painterly",
            "exquisite ancient clothing",
            "dynamic angle",
            "gold jewelry",
            "muted colors",
        ],
    },
    "celestial_symmetry": {
        "sourcePromptIndexes": [2],
        "tags": [
            "celestial atmosphere",
            "symmetrical composition",
            "reflection",
            "bloom",
            "glowing light",
            "floating fabric",
        ],
    },
    "graphic_myth": {
        "sourcePromptIndexes": [3],
        "tags": [
            "flat color",
            "graphic myth illustration",
            "cinematic lighting",
            "detailed background",
            "lens flare",
        ],
    },
    "lyrical_watercolor": {
        "sourcePromptIndexes": [5, 9],
        "tags": [
            "watercolor pencil (medium)",
            "artbook",
            "soft sunlight",
            "muted pastel colors",
            "flowers and drifting petals",
            "cinematic lighting",
        ],
    },
    "intimate_portrait": {
        "sourcePromptIndexes": [6],
        "tags": [
            "portrait",
            "three-quarter view",
            "quiet expression",
            "soft detailed background",
            "upper body",
        ],
    },
    "ominous_regal": {
        "sourcePromptIndexes": [7],
        "tags": [
            "ominous royal atmosphere",
            "from below",
            "dutch angle",
            "glint",
            "diffraction spikes",
            "dramatic interior",
        ],
    },
    "epic_warrior": {
        "sourcePromptIndexes": [8],
        "tags": [
            "heroic ancient armor",
            "dramatic action pose",
            "from below",
            "stormy sky",
            "moonlight",
            "high contrast",
        ],
    },
    "kinetic_game_cg": {
        "sourcePromptIndexes": [10],
        "tags": [
            "game cg",
            "dynamic pose",
            "perspective",
            "motion blur",
            "attack trail",
            "dramatic battle lighting",
        ],
    },
}

COMMON_NEGATIVE = [
    "worst quality",
    "low quality",
    "lowres",
    "blurry",
    "jpeg artifacts",
    "artistic error",
    "text",
    "letters",
    "logo",
    "watermark",
    "signature",
    "UI",
    "border",
    "frame",
    "cropped face",
    "out of frame",
    "duplicate",
    "cloned face",
    "multiple views",
    "character sheet",
    "modern clothing",
    "firearm",
    "car",
    "electric appliance",
    "nsfw",
    "suggestive",
    "nudity",
]
HUMAN_NEGATIVE = [
    "bad anatomy",
    "bad hands",
    "malformed hands",
    "extra fingers",
    "missing fingers",
    "fused fingers",
    "extra arms",
    "extra legs",
    "disconnected limbs",
    "bad proportions",
    "cross-eyed",
]
FORBIDDEN_PROMPT_TERMS = {
    "latex gloves",
    "black pantyhose",
    "bikini armor",
    "large breasts",
    "huge breasts",
    "text logo",
    "cyborg",
    "energy sword",
    "modern nurse uniform",
    "year 2020",
    "year 2024",
}


class NaiToolError(RuntimeError):
    pass


class OperationBusyError(NaiToolError):
    pass


def repository_root() -> Path:
    return Path(__file__).resolve().parents[1]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise NaiToolError(f"Required file is missing: {path}") from error
    except json.JSONDecodeError as error:
        raise NaiToolError(f"Invalid JSON: {path}:{error.lineno}:{error.colno}") from error


def atomic_write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temporary = Path(handle.name)
    os.replace(temporary, path)


@contextlib.contextmanager
def operation_file_lock(root: Path):
    lock_path = root.resolve() / "gen-nai" / ".queue-operation.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_RDWR | os.O_CREAT
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(lock_path, flags, 0o600)
    handle = os.fdopen(descriptor, "a+")
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise OperationBusyError("Another NovelAI queue operation is already running") from error
        yield
    finally:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def load_token(env_path: Path) -> str:
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError as error:
        raise NaiToolError(f"Token file is missing: {env_path}") from error
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() != "PERSISTENT_API_TOKEN":
            continue
        token = value.strip()
        if len(token) >= 2 and token[0] == token[-1] and token[0] in {"'", '"'}:
            token = token[1:-1]
        if not token:
            break
        return token
    raise NaiToolError("PERSISTENT_API_TOKEN is missing or empty")


def normalized_phrase(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" ,")


def deterministic_seed(identity: str, retry: int = 0) -> int:
    suffix = f":retry:{retry}" if retry else ""
    payload = f"{GENERATION_VERSION}:{identity}{suffix}".encode("utf-8")
    return 1 + (int(hashlib.sha256(payload).hexdigest()[:16], 16) % 2_147_483_646)


def expected_plan_parameters() -> dict[str, Any]:
    return {
        "width": WIDTH,
        "height": HEIGHT,
        "steps": STEPS,
        "scale": SCALE,
        "sampler": SAMPLER,
        "noiseSchedule": NOISE_SCHEDULE,
        "paramsVersion": 4,
        "nSamples": 1,
        "imageFormat": "webp",
    }


def roster_plan_sha256(figures: list[dict[str, Any]]) -> str:
    stable_rows = [
        {
            "id": row.get("id"),
            "slug": row.get("slug"),
            "dayIndex": row.get("dayIndex"),
            "nameKo": row.get("nameKo"),
            "nameEn": row.get("nameEn"),
            "category": row.get("category"),
            "tags": row.get("tags"),
            "wikidataDescription": row.get("wikidataDescription"),
        }
        for row in figures
    ]
    payload = json.dumps(stable_rows, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return sha256_bytes(payload)


def load_visual_briefs(root: Path) -> list[dict[str, Any]]:
    brief_paths = sorted((root / "gen-nai" / "briefs").glob("part-*.json"))
    if not brief_paths:
        raise NaiToolError("Visual briefs are not ready: gen-nai/briefs/part-*.json")
    rows: list[dict[str, Any]] = []
    for path in brief_paths:
        value = read_json(path)
        if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
            raise NaiToolError(f"Visual brief part must be an object array: {path}")
        rows.extend(value)
    if len(rows) != EXPECTED_COUNT:
        raise NaiToolError(f"Visual briefs must contain {EXPECTED_COUNT} rows; found {len(rows)}")
    ids = [row.get("id") for row in rows]
    days = [row.get("dayIndex") for row in rows]
    if len(set(ids)) != EXPECTED_COUNT or set(days) != set(range(1, EXPECTED_COUNT + 1)):
        raise NaiToolError("Visual brief id/dayIndex coverage is invalid")
    for row in rows:
        required = {
            "id",
            "dayIndex",
            "primarySubject",
            "presentation",
            "iconicAttributes",
            "clothing",
            "action",
            "environment",
            "palette",
            "mood",
            "styleEligible",
        }
        missing = sorted(required - set(row))
        if missing:
            raise NaiToolError(f"{row.get('id')}: visual brief missing {missing}")
        if not isinstance(row["iconicAttributes"], list) or not 2 <= len(row["iconicAttributes"]) <= 4:
            raise NaiToolError(f"{row['id']}: iconicAttributes must contain 2..4 values")
        if not isinstance(row["clothing"], list) or len(row["clothing"]) > 3:
            raise NaiToolError(f"{row['id']}: clothing must contain 0..3 values")
        styles = row["styleEligible"]
        if not isinstance(styles, list) or not styles or not set(styles).issubset(STYLE_IDS):
            raise NaiToolError(f"{row['id']}: invalid styleEligible")
    return sorted(rows, key=lambda row: int(row["dayIndex"]))


def choose_style(brief: dict[str, Any]) -> str:
    eligible = list(brief["styleEligible"])
    digest = hashlib.sha256(f"{GENERATION_VERSION}:style:{brief['id']}".encode()).digest()
    return eligible[int.from_bytes(digest[:4], "big") % len(eligible)]


def is_human_presentation(value: str) -> bool:
    lowered = value.casefold()
    if any(marker in lowered for marker in ("no humans", "monster focus", "animal focus")):
        return False
    markers = ("man", "woman", "person", "human", "god", "goddess", "hero", "queen", "king")
    return any(re.search(rf"\b{re.escape(marker)}\b", lowered) for marker in markers)


def compose_prompt(brief: dict[str, Any]) -> tuple[str, str, str]:
    style_id = choose_style(brief)
    style = STYLE_PRESETS[style_id]
    positive_parts = [
        "rating:general",
        normalized_phrase(str(brief["presentation"])),
        normalized_phrase(str(brief["primarySubject"])),
        "Greek and Roman mythology",
        *[normalized_phrase(str(item)) for item in brief["clothing"]],
        *[normalized_phrase(str(item)) for item in brief["iconicAttributes"]],
        normalized_phrase(str(brief["action"])),
        normalized_phrase(str(brief["environment"])),
        "primary subject centered in the middle 70 percent safe zone",
        normalized_phrase(str(brief["palette"])),
        normalized_phrase(str(brief["mood"])),
        *style["tags"],
        "mythological illustration",
        "masterpiece",
        "best quality",
        "very aesthetic",
        "absurdres",
        "no text",
    ]
    positive = ", ".join(part for part in positive_parts if part)
    lowered = positive.casefold()
    forbidden = sorted(term for term in FORBIDDEN_PROMPT_TERMS if term in lowered)
    if forbidden:
        raise NaiToolError(f"{brief['id']}: forbidden prompt terms: {forbidden}")
    negative_parts = list(COMMON_NEGATIVE)
    if is_human_presentation(str(brief["presentation"])):
        negative_parts.extend(HUMAN_NEGATIVE)
    negative = ", ".join(negative_parts)
    return positive, negative, style_id


def build_plan(root: Path) -> dict[str, Any]:
    roster_path = root / "shared" / "content" / "roster.json"
    prompt_path = root / "gen-nai" / "prompt.txt"
    roster_document = read_json(roster_path)
    figures = roster_document.get("characters") if isinstance(roster_document, dict) else None
    if not isinstance(figures, list) or len(figures) != EXPECTED_COUNT:
        raise NaiToolError("Roster must contain exactly 365 characters")
    briefs = load_visual_briefs(root)
    figure_by_id = {str(row["id"]): row for row in figures}
    entries: list[dict[str, Any]] = []
    for brief in briefs:
        identity = str(brief["id"])
        figure = figure_by_id.get(identity)
        if figure is None or figure.get("dayIndex") != brief.get("dayIndex"):
            raise NaiToolError(f"{identity}: visual brief does not match roster")
        positive, negative, style_id = compose_prompt(brief)
        brief_bytes = json.dumps(brief, ensure_ascii=False, sort_keys=True).encode("utf-8")
        entries.append(
            {
                "id": identity,
                "slug": str(figure["slug"]),
                "dayIndex": int(figure["dayIndex"]),
                "nameKo": str(figure["nameKo"]),
                "nameEn": str(figure["nameEn"]),
                "asset": f"{figure['slug']}.webp",
                "visualBriefHash": sha256_bytes(brief_bytes),
                "stylePreset": style_id,
                "sourcePromptIndexes": STYLE_PRESETS[style_id]["sourcePromptIndexes"],
                "prompt": positive,
                "negativePrompt": negative,
                "seed": deterministic_seed(identity),
            }
        )
    prompts = [entry["prompt"] for entry in entries]
    if len(set(prompts)) != EXPECTED_COUNT:
        raise NaiToolError("Generated prompts are not unique")
    return {
        "schemaVersion": 1,
        "generationVersion": GENERATION_VERSION,
        "createdAt": utc_now(),
        "model": MODEL,
        "parameters": expected_plan_parameters(),
        "rosterPlanSha256": roster_plan_sha256(figures),
        "sourcePromptSha256": sha256_file(prompt_path),
        "count": len(entries),
        "entries": entries,
    }


def load_plan(root: Path) -> dict[str, Any]:
    plan = read_json(root / "gen-nai" / "prompts.json")
    if not isinstance(plan, dict) or plan.get("generationVersion") != GENERATION_VERSION:
        raise NaiToolError("Prompt plan is missing or uses a different generation version")
    entries = plan.get("entries")
    if not isinstance(entries, list) or len(entries) != EXPECTED_COUNT:
        raise NaiToolError("Prompt plan must contain exactly 365 entries")
    if plan.get("model") != MODEL or plan.get("parameters") != expected_plan_parameters():
        raise NaiToolError("Prompt plan model/parameters drifted from the tool contract")
    roster_document = read_json(root / "shared" / "content" / "roster.json")
    figures = roster_document.get("characters") if isinstance(roster_document, dict) else None
    if not isinstance(figures, list) or len(figures) != EXPECTED_COUNT:
        raise NaiToolError("Current roster must contain exactly 365 characters")
    if plan.get("rosterPlanSha256") != roster_plan_sha256(figures):
        raise NaiToolError("Prompt plan does not match the current stable roster facts")
    prompt_path = root / "gen-nai" / "prompt.txt"
    if plan.get("sourcePromptSha256") != sha256_file(prompt_path):
        raise NaiToolError("Prompt plan does not match the current source prompt file")
    briefs = {str(row["id"]): row for row in load_visual_briefs(root)}
    if len({entry.get("id") for entry in entries}) != EXPECTED_COUNT:
        raise NaiToolError("Prompt plan IDs are not unique")
    for entry in entries:
        identity = str(entry.get("id") or "")
        brief = briefs.get(identity)
        if brief is None or entry.get("dayIndex") != brief.get("dayIndex"):
            raise NaiToolError(f"{identity}: prompt plan does not match its visual brief")
        positive, negative, style_id = compose_prompt(brief)
        brief_hash = sha256_bytes(
            json.dumps(brief, ensure_ascii=False, sort_keys=True).encode("utf-8")
        )
        expected_entry = {
            "prompt": positive,
            "negativePrompt": negative,
            "stylePreset": style_id,
            "seed": deterministic_seed(identity),
            "visualBriefHash": brief_hash,
        }
        for field, expected in expected_entry.items():
            if entry.get(field) != expected:
                raise NaiToolError(f"{identity}: prompt plan field drifted: {field}")
    return plan


def load_progress(root: Path) -> dict[str, Any]:
    path = root / "gen-nai" / "progress.json"
    if not path.is_file():
        return {
            "schemaVersion": 1,
            "generationVersion": GENERATION_VERSION,
            "createdAt": utc_now(),
            "updatedAt": utc_now(),
            "requests": {},
        }
    value = read_json(path)
    if not isinstance(value, dict) or value.get("generationVersion") != GENERATION_VERSION:
        raise NaiToolError("Progress ledger uses a different generation version")
    if not isinstance(value.get("requests"), dict):
        raise NaiToolError("Progress ledger requests must be an object")
    return value


def save_progress(root: Path, progress: dict[str, Any]) -> None:
    progress["updatedAt"] = utc_now()
    atomic_write_json(root / "gen-nai" / "progress.json", progress)


def safe_error_message(raw: bytes) -> str:
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return "non-JSON NovelAI API error"
    if isinstance(value, dict):
        message = value.get("message") or value.get("error") or "NovelAI API error"
        return normalized_phrase(str(message))[:500]
    return "NovelAI API error"


def api_request(
    token: str,
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    accept: str = "application/json",
    timeout: int = 30,
) -> tuple[bytes, str, int]:
    data = None if payload is None else json.dumps(payload, separators=(",", ":")).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": accept,
        "User-Agent": "MapleMythNovelAIImageTool/1.0",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    if url == GENERATION_URL:
        headers["x-correlation-id"] = secrets.token_urlsafe(6)[:6]
        headers["x-initiated-at"] = utc_now()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(), response.headers.get("Content-Type", ""), response.status
    except urllib.error.HTTPError as error:
        raw = error.read()
        raise NaiToolError(f"NovelAI HTTP {error.code}: {safe_error_message(raw)}") from error
    except urllib.error.URLError as error:
        raise NaiToolError(f"NovelAI connection failed: {error.reason}") from error


def subscription_balance(token: str) -> dict[str, Any]:
    raw, _, _ = api_request(token, SUBSCRIPTION_URL)
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise NaiToolError("NovelAI subscription response was not valid JSON") from error
    if not isinstance(value, dict):
        raise NaiToolError("NovelAI subscription response was not an object")
    steps = value.get("trainingStepsLeft") or {}
    fixed = int(steps.get("fixedTrainingStepsLeft") or 0)
    purchased = int(steps.get("purchasedTrainingSteps") or 0)
    return {
        "active": bool(value.get("active")),
        "tier": int(value.get("tier") or 0),
        "fixedAnlas": fixed,
        "purchasedAnlas": purchased,
        "totalAnlas": fixed + purchased,
    }


def check_auth_and_model(token: str) -> dict[str, Any]:
    api_request(token, INFORMATION_URL)
    balance = subscription_balance(token)
    query = urllib.parse.urlencode({"model": MODEL, "prompt": "greek myth"})
    raw, _, _ = api_request(token, f"{MODEL_PROBE_URL}?{query}")
    try:
        json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise NaiToolError("NovelAI model probe response was not valid JSON") from error
    return balance


def generation_payload(entry: dict[str, Any]) -> dict[str, Any]:
    prompt = str(entry["prompt"])
    negative = str(entry["negativePrompt"])
    parameters = {
        "params_version": 4,
        "width": WIDTH,
        "height": HEIGHT,
        "scale": SCALE,
        "sampler": SAMPLER,
        "steps": STEPS,
        "seed": int(entry["seed"]),
        "n_samples": 1,
        "prompt": prompt,
        "negative_prompt": negative,
        "qualityToggle": False,
        "sm": False,
        "sm_dyn": False,
        "dynamic_thresholding": False,
        "controlnet_strength": 1.0,
        "legacy": False,
        "add_original_image": True,
        "cfg_rescale": 0.0,
        "noise_schedule": NOISE_SCHEDULE,
        "legacy_v3_extend": False,
        "skip_cfg_above_sigma": None,
        "image_format": "webp",
        "v4_prompt": {
            "caption": {"base_caption": prompt, "char_captions": []},
            "use_coords": False,
            "use_order": True,
        },
        "v4_negative_prompt": {
            "caption": {"base_caption": negative, "char_captions": []},
            "use_coords": False,
            "use_order": False,
            "legacy_uc": False,
        },
    }
    return {"input": prompt, "model": MODEL, "action": "generate", "parameters": parameters}


def extract_generated_image(raw: bytes, content_type: str) -> tuple[bytes, int | None]:
    if "json" in content_type.casefold() or raw.lstrip().startswith(b"{"):
        try:
            value = json.loads(raw.decode("utf-8"))
            images = value.get("images") if isinstance(value, dict) else None
            if not isinstance(images, list) or len(images) != 1 or not isinstance(images[0], dict):
                raise ValueError("images must contain exactly one item")
            image_bytes = base64.b64decode(images[0]["image"], validate=True)
            seed = images[0].get("seed")
            return image_bytes, int(seed) if seed is not None else None
        except (KeyError, TypeError, ValueError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise NaiToolError("NovelAI JSON image response was invalid") from error
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = [
                name
                for name in archive.namelist()
                if name.startswith("image_") and name.casefold().endswith((".webp", ".png"))
            ]
            if len(names) != 1:
                raise NaiToolError(f"NovelAI ZIP contained {len(names)} generated images")
            return archive.read(names[0]), None
    except zipfile.BadZipFile as error:
        raise NaiToolError("NovelAI response was neither JSON nor ZIP") from error


def is_webp(content: bytes) -> bool:
    return len(content) >= 16 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"


def webp_dimensions(content: bytes) -> tuple[int, int]:
    if not is_webp(content):
        raise NaiToolError("Content is not a WebP image")
    offset = 12
    while offset + 8 <= len(content):
        chunk_type = content[offset : offset + 4]
        chunk_size = int.from_bytes(content[offset + 4 : offset + 8], "little")
        payload = offset + 8
        if payload + chunk_size > len(content):
            raise NaiToolError("WebP contains a truncated chunk")
        if chunk_type == b"VP8X" and chunk_size >= 10:
            width = 1 + int.from_bytes(content[payload + 4 : payload + 7], "little")
            height = 1 + int.from_bytes(content[payload + 7 : payload + 10], "little")
            return width, height
        if chunk_type == b"VP8 " and chunk_size >= 10:
            if content[payload + 3 : payload + 6] != b"\x9d\x01\x2a":
                raise NaiToolError("WebP VP8 frame header is invalid")
            width = int.from_bytes(content[payload + 6 : payload + 8], "little") & 0x3FFF
            height = int.from_bytes(content[payload + 8 : payload + 10], "little") & 0x3FFF
            return width, height
        if chunk_type == b"VP8L" and chunk_size >= 5:
            if content[payload] != 0x2F:
                raise NaiToolError("WebP VP8L frame header is invalid")
            bits = int.from_bytes(content[payload + 1 : payload + 5], "little")
            return 1 + (bits & 0x3FFF), 1 + ((bits >> 14) & 0x3FFF)
        offset = payload + chunk_size + (chunk_size % 2)
    raise NaiToolError("WebP dimensions were not found")


def validate_human_action(identity: str, human_action: str) -> None:
    if human_action != f"GENERATE {identity}":
        raise NaiToolError(
            f"Generation requires --human-action 'GENERATE {identity}' for one explicit request"
        )


def generation_sidecar(
    plan: dict[str, Any],
    entry: dict[str, Any],
    request_record: dict[str, Any],
    image_bytes: bytes,
    *,
    response_seed: int | None,
    generated_at: str,
) -> dict[str, Any]:
    return {
        "schemaVersion": 1,
        "generationVersion": GENERATION_VERSION,
        "id": entry["id"],
        "dayIndex": entry["dayIndex"],
        "asset": entry["asset"],
        "model": MODEL,
        "prompt": entry["prompt"],
        "negativePrompt": entry["negativePrompt"],
        "stylePreset": entry["stylePreset"],
        "sourcePromptIndexes": entry["sourcePromptIndexes"],
        "seed": entry["seed"],
        "responseSeed": response_seed,
        "parameters": plan["parameters"],
        "generatedAt": generated_at,
        "outputSha256": sha256_bytes(image_bytes),
        "outputBytes": len(image_bytes),
        "anlasBefore": request_record.get("anlasBefore"),
        "anlasAfter": request_record.get("anlasAfter"),
        "anlasSpent": request_record.get("anlasSpent"),
    }


def generate_one(root: Path, identity: str, kind: str, human_action: str) -> Path:
    validate_human_action(identity, human_action)
    with operation_file_lock(root):
        return _generate_one_locked(root, identity, kind)


def _generate_one_locked(root: Path, identity: str, kind: str) -> Path:
    plan = load_plan(root)
    entry = next((row for row in plan["entries"] if row.get("id") == identity), None)
    if entry is None:
        raise NaiToolError(f"Unknown figure id: {identity}")
    progress = load_progress(root)
    previous = progress["requests"].get(identity)
    if previous:
        raise NaiToolError(
            f"{identity} already has request state {previous.get('status')!r}; "
            "automatic or ambiguous retry is forbidden"
        )
    token = load_token(root / "gen-nai" / ".env.local")
    before = check_auth_and_model(token)
    request_record = {
        "id": identity,
        "dayIndex": entry["dayIndex"],
        "kind": kind,
        "status": "requesting",
        "requestedAt": utc_now(),
        "model": MODEL,
        "seed": entry["seed"],
        "promptSha256": sha256_bytes(entry["prompt"].encode("utf-8")),
        "negativePromptSha256": sha256_bytes(entry["negativePrompt"].encode("utf-8")),
        "anlasBefore": before["totalAnlas"],
    }
    progress["requests"][identity] = request_record
    save_progress(root, progress)
    try:
        raw, content_type, http_status = api_request(
            token,
            GENERATION_URL,
            method="POST",
            payload=generation_payload(entry),
            accept="application/json",
            timeout=180,
        )
        image_bytes, response_seed = extract_generated_image(raw, content_type)
        dimensions = webp_dimensions(image_bytes)
        if dimensions != (WIDTH, HEIGHT):
            raise NaiToolError(
                f"NovelAI returned unexpected dimensions {dimensions[0]}x{dimensions[1]}"
            )
        output_dir = root / "gen-nai" / ("canary" if kind == "canary" else "generated")
        output_dir.mkdir(parents=True, exist_ok=True)
        output = output_dir / str(entry["asset"])
        completed_at = utc_now()
        request_record.update(
            {
                "status": "generated",
                "completedAt": completed_at,
                "httpStatus": http_status,
                "contentType": content_type,
                "responseSeed": response_seed,
                "output": str(output.relative_to(root)),
                "outputSha256": sha256_bytes(image_bytes),
                "outputBytes": len(image_bytes),
                "width": dimensions[0],
                "height": dimensions[1],
                "anlasAfter": None,
                "anlasSpent": None,
            }
        )
        sidecar = generation_sidecar(
            plan,
            entry,
            request_record,
            image_bytes,
            response_seed=response_seed,
            generated_at=completed_at,
        )
        atomic_write_bytes(output, image_bytes)
        atomic_write_json(output.with_suffix(".json"), sidecar)
        save_progress(root, progress)
        try:
            after = subscription_balance(token)
        except NaiToolError as balance_error:
            request_record["postBalanceError"] = str(balance_error)
            sidecar["postBalanceError"] = str(balance_error)
        else:
            request_record["anlasAfter"] = after["totalAnlas"]
            request_record["anlasSpent"] = max(
                0, before["totalAnlas"] - after["totalAnlas"]
            )
            sidecar["anlasAfter"] = request_record["anlasAfter"]
            sidecar["anlasSpent"] = request_record["anlasSpent"]
        atomic_write_json(output.with_suffix(".json"), sidecar)
        save_progress(root, progress)
        return output
    except NaiToolError as error:
        request_record.update({"status": "failed", "failedAt": utc_now(), "error": str(error)})
        save_progress(root, progress)
        raise
    finally:
        token = ""


def ai_alt_text(name_ko: str, one_line: str) -> str:
    return normalized_phrase(f"{name_ko}: {one_line}을 표현한 NovelAI 생성 신화 삽화")


def atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        handle.write(content)
        temporary = Path(handle.name)
    os.replace(temporary, path)


def reconcile_one(root: Path, identity: str) -> Path:
    with operation_file_lock(root):
        return _reconcile_one_locked(root, identity)


def _reconcile_one_locked(root: Path, identity: str) -> Path:
    plan = load_plan(root)
    entry = next((row for row in plan["entries"] if row.get("id") == identity), None)
    if entry is None:
        raise NaiToolError(f"Unknown figure id: {identity}")
    progress = load_progress(root)
    request_record = progress["requests"].get(identity)
    if not isinstance(request_record, dict):
        raise NaiToolError(f"Progress request record is missing for {identity}")
    if request_record.get("status") not in {"requesting", "failed"}:
        raise NaiToolError(
            f"{identity} does not need reconciliation from state "
            f"{request_record.get('status')!r}"
        )
    kind = request_record.get("kind")
    output_dir = root / "gen-nai" / ("canary" if kind == "canary" else "generated")
    output = output_dir / str(entry["asset"])
    if not output.is_file():
        raise NaiToolError(
            f"No generated artifact exists for {identity}; resolve charge status before retrying"
        )
    image_bytes = output.read_bytes()
    if webp_dimensions(image_bytes) != (WIDTH, HEIGHT):
        raise NaiToolError(f"Reconciliation artifact has invalid dimensions: {output}")
    sidecar_path = output.with_suffix(".json")
    existing_sidecar: dict[str, Any] = {}
    if sidecar_path.is_file():
        value = read_json(sidecar_path)
        if not isinstance(value, dict):
            raise NaiToolError(f"Reconciliation sidecar is invalid: {sidecar_path}")
        existing_sidecar = value
        if value.get("id") != identity or value.get("outputSha256") not in {
            None,
            sha256_bytes(image_bytes),
        }:
            raise NaiToolError(f"Reconciliation sidecar does not match {identity}")
    reconciled_at = utc_now()
    sidecar = generation_sidecar(
        plan,
        entry,
        request_record,
        image_bytes,
        response_seed=existing_sidecar.get("responseSeed"),
        generated_at=str(existing_sidecar.get("generatedAt") or reconciled_at),
    )
    sidecar["reconciledAt"] = reconciled_at
    sidecar["balanceReconciliationRequired"] = request_record.get("anlasAfter") is None
    request_record.update(
        {
            "status": "generated",
            "reconciledAt": reconciled_at,
            "output": str(output.relative_to(root)),
            "outputSha256": sidecar["outputSha256"],
            "outputBytes": sidecar["outputBytes"],
            "balanceReconciliationRequired": sidecar["balanceReconciliationRequired"],
        }
    )
    atomic_write_json(sidecar_path, sidecar)
    save_progress(root, progress)
    return output


def promote_one(root: Path, identity: str, source_kind: str) -> Path:
    with operation_file_lock(root):
        return _promote_one_locked(root, identity, source_kind)


def _promote_one_locked(root: Path, identity: str, source_kind: str) -> Path:
    plan = load_plan(root)
    entry = next((row for row in plan["entries"] if row.get("id") == identity), None)
    if entry is None:
        raise NaiToolError(f"Unknown figure id: {identity}")
    progress = load_progress(root)
    request_record = progress["requests"].get(identity)
    if not isinstance(request_record, dict):
        raise NaiToolError(f"Progress request record is missing for {identity}")
    if request_record.get("status") not in {"generated", "promoting", "promotion_failed"}:
        raise NaiToolError(
            f"{identity} cannot be promoted from state {request_record.get('status')!r}"
        )
    source_dir = root / "gen-nai" / ("canary" if source_kind == "canary" else "generated")
    source_image = source_dir / str(entry["asset"])
    source_metadata = source_image.with_suffix(".json")
    if not source_image.is_file() or not source_metadata.is_file():
        raise NaiToolError(f"Generated image/metadata is missing for {identity} in {source_dir}")
    image_bytes = source_image.read_bytes()
    if webp_dimensions(image_bytes) != (WIDTH, HEIGHT):
        raise NaiToolError(f"Generated file has invalid WebP dimensions: {source_image}")
    metadata = read_json(source_metadata)
    if not isinstance(metadata, dict) or metadata.get("id") != identity:
        raise NaiToolError(f"Generated metadata does not match {identity}")
    image_sha256 = sha256_bytes(image_bytes)
    if metadata.get("outputSha256") != image_sha256:
        raise NaiToolError(f"Generated image SHA-256 mismatch for {identity}")
    metadata_expectations = {
        "generationVersion": GENERATION_VERSION,
        "id": identity,
        "dayIndex": entry["dayIndex"],
        "asset": entry["asset"],
        "model": MODEL,
        "prompt": entry["prompt"],
        "negativePrompt": entry["negativePrompt"],
        "stylePreset": entry["stylePreset"],
        "sourcePromptIndexes": entry["sourcePromptIndexes"],
        "seed": entry["seed"],
        "parameters": plan["parameters"],
    }
    for field, expected in metadata_expectations.items():
        if metadata.get(field) != expected:
            raise NaiToolError(f"{identity}: generated metadata drifted from plan: {field}")
    if request_record.get("outputSha256") != image_sha256:
        raise NaiToolError(f"{identity}: progress SHA-256 does not match generated image")
    if request_record.get("promptSha256") != sha256_bytes(entry["prompt"].encode("utf-8")):
        raise NaiToolError(f"{identity}: progress prompt hash does not match plan")
    if request_record.get("negativePromptSha256") != sha256_bytes(
        entry["negativePrompt"].encode("utf-8")
    ):
        raise NaiToolError(f"{identity}: progress negative prompt hash does not match plan")

    roster_path = root / "shared" / "content" / "roster.json"
    licenses_path = root / "shared" / "content" / "image_licenses.json"
    roster_document = read_json(roster_path)
    licenses_document = read_json(licenses_path)
    characters = roster_document.get("characters") if isinstance(roster_document, dict) else None
    license_rows = licenses_document.get("images") if isinstance(licenses_document, dict) else None
    if not isinstance(characters, list) or not isinstance(license_rows, list):
        raise NaiToolError("Roster or image manifest has an invalid shape")
    character = next((row for row in characters if row.get("id") == identity), None)
    old_license = next((row for row in license_rows if row.get("characterId") == identity), None)
    if character is None or old_license is None:
        raise NaiToolError(f"Roster/image manifest row is missing for {identity}")

    prompt_sha256 = sha256_bytes(str(metadata["prompt"]).encode("utf-8"))
    negative_sha256 = sha256_bytes(str(metadata["negativePrompt"]).encode("utf-8"))
    parameters = metadata.get("parameters") or {}
    generated_at = str(metadata.get("generatedAt") or utc_now())
    generation = {
        "provider": "NovelAI",
        "model": MODEL,
        "modelName": "NovelAI Diffusion V5 Full",
        "generationVersion": GENERATION_VERSION,
        "generatedAt": generated_at,
        "promptSha256": prompt_sha256,
        "negativePromptSha256": negative_sha256,
        "seed": int(metadata["seed"]),
        "responseSeed": metadata.get("responseSeed"),
        "width": int(parameters["width"]),
        "height": int(parameters["height"]),
        "steps": int(parameters["steps"]),
        "scale": float(parameters["scale"]),
        "sampler": str(parameters["sampler"]),
        "noiseSchedule": str(parameters["noiseSchedule"]),
        "paramsVersion": int(parameters["paramsVersion"]),
        "stylePreset": str(metadata["stylePreset"]),
        "sourcePromptIndexes": list(metadata["sourcePromptIndexes"]),
    }
    generated_license = {
        "sourceType": "generated",
        "characterId": identity,
        "qid": str(character["qid"]),
        "asset": str(entry["asset"]),
        "fileSha256": image_sha256,
        "filePageUrl": GENERATED_SOURCE_URL,
        "sourceUrl": GENERATED_SOURCE_URL,
        "licenseShortName": "User-generated AI image",
        "licenseUrl": GENERATED_RIGHTS_URL,
        "licenseUrlSource": "novelai-official-faq",
        "copyrighted": "Undetermined",
        "usageTerms": (
            "NovelAI does not claim ownership; the user is responsible for reviewing external use."
        ),
        "artist": "NovelAI Diffusion V5 Full",
        "credit": "Generated for 오늘의 신화",
        "attribution": "Generated with NovelAI Diffusion V5 Full for 오늘의 신화",
        "selectionProvenance": GENERATION_VERSION,
        "relatedArtworkFallback": False,
        "duplicateImageFallback": False,
        "generation": generation,
    }
    license_index = license_rows.index(old_license)
    license_rows[license_index] = generated_license
    licenses_document["generatedAt"] = utc_now()

    character["image"] = {
        "sourceType": "generated",
        "asset": str(entry["asset"]),
        "filePageUrl": GENERATED_SOURCE_URL,
        "sourceUrl": GENERATED_SOURCE_URL,
        "attribution": generated_license["attribution"],
        "licenseShortName": generated_license["licenseShortName"],
        "licenseUrl": GENERATED_RIGHTS_URL,
        "selectionProvenance": GENERATION_VERSION,
        "relatedArtworkFallback": False,
        "duplicateImageFallback": False,
        "generation": generation,
    }
    roster_document["generatedAt"] = utc_now()

    draft_paths = sorted((root / "shared" / "content" / "drafts").glob("part-*.json"))
    draft_path: Path | None = None
    draft_document: list[dict[str, Any]] | None = None
    for candidate in draft_paths:
        value = read_json(candidate)
        if not isinstance(value, list):
            raise NaiToolError(f"Draft must be an array: {candidate}")
        draft = next((row for row in value if row.get("dayIndex") == entry["dayIndex"]), None)
        if draft is not None:
            draft["imageAltKo"] = ai_alt_text(str(character["nameKo"]), str(draft["oneLine"]))
            draft_path = candidate
            draft_document = value
            break
    if draft_path is None or draft_document is None:
        raise NaiToolError(f"Draft row is missing for {identity}")

    destination = root / "shared" / "app-assets" / "images" / str(entry["asset"])
    request_record.update({"status": "promoting", "promotionStartedAt": utc_now()})
    save_progress(root, progress)
    atomic_write_bytes(destination, image_bytes)
    atomic_write_json(licenses_path, licenses_document)
    atomic_write_json(roster_path, roster_document)
    atomic_write_json(draft_path, draft_document)
    try:
        for command in (
            [sys.executable, "scripts/build_app_content.py"],
            [sys.executable, "tools/validate_content.py"],
        ):
            completed = subprocess.run(
                command,
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )
            if completed.returncode != 0:
                detail = normalized_phrase(completed.stderr or completed.stdout or "validation failed")
                raise NaiToolError(
                    f"Promotion gate failed ({' '.join(command)}): {detail[:800]}"
                )
    except NaiToolError as error:
        request_record.update(
            {"status": "promotion_failed", "promotionFailedAt": utc_now(), "promotionError": str(error)}
        )
        save_progress(root, progress)
        raise
    request_record.update(
        {
            "status": "promoted",
            "promotedAt": utc_now(),
            "installedAsset": str(destination.relative_to(root)),
            "installedSha256": image_sha256,
        }
    )
    save_progress(root, progress)
    return destination


def command_plan(root: Path, force: bool) -> None:
    output = root / "gen-nai" / "prompts.json"
    if output.exists() and not force:
        raise NaiToolError(f"Prompt plan already exists; pass --force to replace it: {output}")
    plan = build_plan(root)
    if output.exists() and (root / "gen-nai" / "progress.json").exists():
        progress = load_progress(root)
        if progress["requests"]:
            previous = read_json(output)
            fields = (
                "generationVersion",
                "model",
                "parameters",
                "sourcePromptSha256",
                "entries",
            )
            roster_digest_drift = (
                isinstance(previous, dict)
                and previous.get("rosterPlanSha256") is not None
                and previous.get("rosterPlanSha256") != plan.get("rosterPlanSha256")
            )
            if (
                not isinstance(previous, dict)
                or any(previous.get(field) != plan.get(field) for field in fields)
                or roster_digest_drift
            ):
                raise NaiToolError(
                    "Cannot replace a drifted prompt plan after generation requests exist"
                )
            plan["createdAt"] = previous.get("createdAt") or plan["createdAt"]
    atomic_write_json(output, plan)
    print(f"planned={plan['count']} model={plan['model']} output={output}")


def command_auth_check(root: Path) -> None:
    token = load_token(root / "gen-nai" / ".env.local")
    try:
        balance = check_auth_and_model(token)
    finally:
        token = ""
    print(
        "token_valid=true "
        f"model={MODEL} subscription_active={str(balance['active']).lower()} "
        f"tier={balance['tier']} total_anlas={balance['totalAnlas']}"
    )


def command_report(root: Path) -> None:
    plan = load_plan(root)
    progress = load_progress(root)
    requests = progress["requests"]
    generated_statuses = {"generated", "promoting", "promotion_failed", "promoted"}
    generated = sorted(
        identity for identity, row in requests.items() if row.get("status") in generated_statuses
    )
    promoted = sorted(identity for identity, row in requests.items() if row.get("status") == "promoted")
    failed = sorted(identity for identity, row in requests.items() if row.get("status") == "failed")
    requesting = sorted(
        identity for identity, row in requests.items() if row.get("status") == "requesting"
    )
    promotion_failed = sorted(
        identity for identity, row in requests.items() if row.get("status") == "promotion_failed"
    )
    requested_ids = set(requests)
    pending = [entry["id"] for entry in plan["entries"] if entry["id"] not in requested_ids]
    last_balances = [
        row.get("anlasAfter")
        for row in requests.values()
        if isinstance(row.get("anlasAfter"), int)
    ]
    observed_costs = [
        row.get("anlasSpent")
        for row in requests.values()
        if isinstance(row.get("anlasSpent"), int) and row.get("anlasSpent") > 0
    ]
    last_balance = last_balances[-1] if last_balances else None
    observed_cost = observed_costs[-1] if observed_costs else None
    affordable = (
        min(len(pending), last_balance // observed_cost)
        if isinstance(last_balance, int) and isinstance(observed_cost, int)
        else None
    )
    report = {
        "schemaVersion": 1,
        "generationVersion": GENERATION_VERSION,
        "updatedAt": progress.get("updatedAt") or plan.get("createdAt") or utc_now(),
        "planned": len(plan["entries"]),
        "generated": len(generated),
        "promoted": len(promoted),
        "failed": len(failed),
        "requesting": len(requesting),
        "promotionFailed": len(promotion_failed),
        "pending": len(pending),
        "lastAnlas": last_balance,
        "observedAnlasPerImage": observed_cost,
        "projectedAffordablePending": affordable,
        "projectedMissingAfterBalance": (
            len(pending) - affordable if isinstance(affordable, int) else None
        ),
        "projectedUnfundedIds": (
            pending[affordable:] if isinstance(affordable, int) else []
        ),
        "generatedIds": generated,
        "promotedIds": promoted,
        "failedIds": failed,
        "requestingIds": requesting,
        "promotionFailedIds": promotion_failed,
        "pendingIds": pending,
    }
    atomic_write_json(root / "gen-nai" / "generation-report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=repository_root())
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("auth-check", help="Validate the token, model ID, and Anlas balance")
    plan_parser = subparsers.add_parser("plan", help="Freeze 365 prompts and deterministic seeds")
    plan_parser.add_argument("--force", action="store_true")
    canary_parser = subparsers.add_parser("canary", help="Generate exactly one canary image")
    canary_parser.add_argument("--id", required=True)
    canary_parser.add_argument("--human-action", required=True)
    one_parser = subparsers.add_parser("generate-one", help="Generate exactly one planned image")
    one_parser.add_argument("--id", required=True)
    one_parser.add_argument("--human-action", required=True)
    promote_parser = subparsers.add_parser(
        "promote-one", help="Install one reviewed generated image into shared app assets"
    )
    promote_parser.add_argument("--id", required=True)
    promote_parser.add_argument("--source", choices=("canary", "generated"), required=True)
    reconcile_parser = subparsers.add_parser(
        "reconcile-one", help="Recover one charged image left in requesting/failed state"
    )
    reconcile_parser.add_argument("--id", required=True)
    subparsers.add_parser("report", help="Report generated, failed, and pending IDs")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    try:
        if args.command == "auth-check":
            command_auth_check(root)
        elif args.command == "plan":
            command_plan(root, args.force)
        elif args.command == "canary":
            output = generate_one(root, args.id, "canary", args.human_action)
            print(f"generated_one=true kind=canary id={args.id} output={output}")
        elif args.command == "generate-one":
            output = generate_one(root, args.id, "primary", args.human_action)
            print(f"generated_one=true kind=primary id={args.id} output={output}")
        elif args.command == "promote-one":
            output = promote_one(root, args.id, args.source)
            print(f"promoted_one=true id={args.id} output={output}")
        elif args.command == "reconcile-one":
            output = reconcile_one(root, args.id)
            print(f"reconciled_one=true id={args.id} output={output}")
        elif args.command == "report":
            command_report(root)
        else:
            raise NaiToolError(f"Unknown command: {args.command}")
    except NaiToolError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
