#!/usr/bin/env python3
"""Build the one canonical, app-ready mythology catalog from reviewed artifacts."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


EXPECTED_COUNT = 365
MIN_TARGET_WIDTH_PIXELS = 1
MAX_TARGET_WIDTH_PIXELS = 8_192
TEXT_LIMITS = {
    "oneLine": (12, 90),
    "simpleDescription": (100, 360),
    "detailedDescription": (380, 1_600),
    "imageAltKo": (8, 160),
}
PLACEHOLDER_PATTERNS = (
    "TODO",
    "TBD",
    "추가 조사",
    "내용을 입력",
    "설명 준비",
    "placeholder",
)


class ContentBuildError(ValueError):
    pass


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ContentBuildError(f"필수 파일이 없습니다: {path}") from error
    except json.JSONDecodeError as error:
        raise ContentBuildError(f"JSON 형식 오류: {path}:{error.lineno}:{error.colno}") from error


def require_list(document: Any, key: str, path: Path) -> list[dict[str, Any]]:
    value = document.get(key) if isinstance(document, dict) else None
    if not isinstance(value, list):
        raise ContentBuildError(f"{path}의 `{key}`가 array가 아닙니다.")
    if not all(isinstance(row, dict) for row in value):
        raise ContentBuildError(f"{path}의 `{key}`에는 object만 허용됩니다.")
    return value


def require_conversion(document: Any, path: Path) -> dict[str, int | str]:
    conversion = document.get("conversion") if isinstance(document, dict) else None
    if not isinstance(conversion, dict):
        raise ContentBuildError(f"{path}의 `conversion`이 object가 아닙니다.")

    tool = conversion.get("tool")
    if tool != "cwebp":
        raise ContentBuildError(f"{path}의 `conversion.tool`은 정확히 `cwebp`여야 합니다.")

    quality = conversion.get("quality")
    if isinstance(quality, bool) or not isinstance(quality, int):
        raise ContentBuildError(f"{path}의 `conversion.quality`는 정수여야 합니다.")
    if not 0 <= quality <= 100:
        raise ContentBuildError(f"{path}의 `conversion.quality`는 0...100 범위여야 합니다.")

    target_width = conversion.get("targetWidthPixels")
    if isinstance(target_width, bool) or not isinstance(target_width, int):
        raise ContentBuildError(f"{path}의 `conversion.targetWidthPixels`는 정수여야 합니다.")
    if not MIN_TARGET_WIDTH_PIXELS <= target_width <= MAX_TARGET_WIDTH_PIXELS:
        raise ContentBuildError(
            f"{path}의 `conversion.targetWidthPixels`는 "
            f"{MIN_TARGET_WIDTH_PIXELS}...{MAX_TARGET_WIDTH_PIXELS} 범위여야 합니다."
        )

    return {"tool": tool, "quality": quality, "targetWidthPixels": target_width}


def image_modification_notice(conversion: dict[str, int | str]) -> str:
    return (
        "오늘의 신화에서 Wikimedia Commons 원본을 필요 시 최대 "
        f"{conversion['targetWidthPixels']} px 폭으로 축소하고 "
        f"{conversion['tool']} 품질 {conversion['quality']}로 WebP 재인코딩했습니다."
    )


def generated_image_notice(row: dict[str, Any], identity: str) -> str:
    generation = row.get("generation")
    if not isinstance(generation, dict):
        raise ContentBuildError(f"{identity}: generated image metadata가 object가 아닙니다.")
    provider = normalized(str(generation.get("provider") or ""))
    model = normalized(str(generation.get("modelName") or generation.get("model") or ""))
    width = generation.get("width")
    height = generation.get("height")
    if provider != "NovelAI" or generation.get("model") != "nai-diffusion-5-full":
        raise ContentBuildError(f"{identity}: generated image provider/model이 올바르지 않습니다.")
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        raise ContentBuildError(f"{identity}: generated image 크기가 올바르지 않습니다.")
    display_name = model if model.casefold().startswith(provider.casefold()) else f"{provider} {model}"
    return f"{display_name}에서 {width}×{height} WebP로 생성했습니다."


def normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def validate_unique(rows: list[dict[str, Any]], field: str, label: str) -> None:
    values = [row.get(field) for row in rows]
    duplicates = sorted({value for value in values if values.count(value) > 1}, key=str)
    if duplicates:
        raise ContentBuildError(f"중복 {label}: {duplicates[:12]}")


def choose_source(row: dict[str, Any]) -> tuple[str, dict[str, str]]:
    wikipedia = row.get("wikipedia") or {}
    ko = wikipedia.get("ko") or {}
    en = wikipedia.get("en") or {}
    ko_url = normalized(str(ko.get("url") or ""))
    en_url = normalized(str(en.get("url") or ""))
    wikidata_url = normalized(str((row.get("sourceMetadata") or {}).get("wikidataUrl") or ""))
    source_url = ko_url or en_url
    if not source_url.startswith("https://") or not en_url.startswith("https://"):
        raise ContentBuildError(f"{row.get('id')}: 유효한 HTTPS Wikipedia source가 없습니다.")
    return source_url, {
        "wikidata": wikidata_url,
        "wikipediaKo": ko_url,
        "wikipediaEn": en_url,
    }


def validate_copy(copy: dict[str, Any], source_row: dict[str, Any]) -> None:
    identity = f"day {copy.get('dayIndex')} / {copy.get('nameEn')}"
    for field, (minimum, maximum) in TEXT_LIMITS.items():
        value = copy.get(field)
        if not isinstance(value, str):
            raise ContentBuildError(f"{identity}: {field}가 문자열이 아닙니다.")
        clean = normalized(value)
        if not minimum <= len(clean) <= maximum:
            raise ContentBuildError(
                f"{identity}: {field} 길이 {len(clean)}가 허용 범위 {minimum}..{maximum} 밖입니다."
            )
        if any(token.casefold() in clean.casefold() for token in PLACEHOLDER_PATTERNS):
            raise ContentBuildError(f"{identity}: {field}에 placeholder 문구가 있습니다.")

    easy = normalized(copy["simpleDescription"])
    detail = normalized(copy["detailedDescription"])
    if easy == detail or easy in detail:
        raise ContentBuildError(f"{identity}: 쉬운 설명과 상세 설명이 독립적인 원고가 아닙니다.")

    korean_intro = normalized(str(((source_row.get("wikipedia") or {}).get("ko") or {}).get("intro") or ""))
    for field in ("simpleDescription", "detailedDescription"):
        candidate = normalized(copy[field])
        if len(candidate) >= 80 and candidate in korean_intro:
            raise ContentBuildError(f"{identity}: {field}가 Korean Wikipedia extract와 동일합니다.")


def resolve_image_directory(shared: Path) -> Path:
    app_assets = shared / "app-assets" / "images"
    collected = shared / "images"
    return app_assets if app_assets.is_dir() else collected


def build(root: Path) -> Path:
    shared = root / "shared"
    content = shared / "content"
    roster_path = content / "roster.json"
    licenses_path = content / "image_licenses.json"
    roster = require_list(load_json(roster_path), "characters", roster_path)
    license_document = load_json(licenses_path)
    licenses = require_list(license_document, "images", licenses_path)
    conversion = require_conversion(license_document, licenses_path)
    wikimedia_modification_notice = image_modification_notice(conversion)

    draft_paths = sorted((content / "drafts").glob("part-*.json"))
    if not draft_paths:
        raise ContentBuildError("원고 draft가 없습니다: shared/content/drafts/part-*.json")
    copies: list[dict[str, Any]] = []
    for path in draft_paths:
        document = load_json(path)
        if not isinstance(document, list) or not all(isinstance(row, dict) for row in document):
            raise ContentBuildError(f"{path}는 object의 JSON array여야 합니다.")
        copies.extend(document)

    for label, rows in (("roster", roster), ("image license", licenses), ("copy", copies)):
        if len(rows) != EXPECTED_COUNT:
            raise ContentBuildError(f"{label} row는 정확히 {EXPECTED_COUNT}개여야 합니다: {len(rows)}")

    for rows, fields in (
        (roster, ("id", "slug", "dayIndex", "qid")),
        (licenses, ("characterId", "asset")),
        (copies, ("dayIndex",)),
    ):
        for field in fields:
            validate_unique(rows, field, field)

    expected_days = set(range(1, EXPECTED_COUNT + 1))
    for label, rows in (("roster", roster), ("copy", copies)):
        actual_days = {row.get("dayIndex") for row in rows}
        if actual_days != expected_days:
            raise ContentBuildError(f"{label} dayIndex가 1...365와 일치하지 않습니다.")

    copy_by_day = {int(row["dayIndex"]): row for row in copies}
    license_by_id = {str(row["characterId"]): row for row in licenses}
    image_directory = resolve_image_directory(shared)
    figures: list[dict[str, Any]] = []

    for source_row in sorted(roster, key=lambda row: int(row["dayIndex"])):
        day_index = int(source_row["dayIndex"])
        identity = str(source_row["id"])
        draft = copy_by_day[day_index]
        if draft.get("nameEn") != source_row.get("nameEn"):
            raise ContentBuildError(
                f"day {day_index}: draft nameEn={draft.get('nameEn')!r}, roster={source_row.get('nameEn')!r}"
            )
        validate_copy(draft, source_row)

        license_row = license_by_id.get(identity)
        if license_row is None:
            raise ContentBuildError(f"{identity}: image license record가 없습니다.")
        image_asset = normalized(str(source_row.get("imageAsset") or license_row.get("asset") or ""))
        if image_asset != license_row.get("asset"):
            raise ContentBuildError(f"{identity}: roster/license image asset이 다릅니다.")
        if not re.fullmatch(r"[a-z0-9]+(?:[-_][a-z0-9]+)*\.(?:webp|png|jpe?g)", image_asset):
            raise ContentBuildError(f"{identity}: 안전하지 않은 image asset 이름입니다: {image_asset}")
        if not (image_directory / image_asset).is_file():
            raise ContentBuildError(f"{identity}: image file이 없습니다: {image_directory / image_asset}")

        source_type = normalized(str(license_row.get("sourceType") or "wikimedia"))
        if source_type not in {"wikimedia", "generated"}:
            raise ContentBuildError(f"{identity}: 지원하지 않는 image sourceType입니다: {source_type}")
        attribution = normalized(str(license_row.get("attribution") or ""))
        license_name = normalized(str(license_row.get("licenseShortName") or ""))
        file_page_url = normalized(str(license_row.get("filePageUrl") or ""))
        license_url = normalized(str(license_row.get("licenseUrl") or ""))
        file_sha256 = normalized(str(license_row.get("fileSha256") or ""))
        if not attribution or not license_name:
            raise ContentBuildError(f"{identity}: attribution/license가 비어 있습니다.")
        if source_type == "wikimedia":
            if not file_page_url.startswith("https://commons.wikimedia.org/"):
                raise ContentBuildError(f"{identity}: Commons file page URL이 올바르지 않습니다.")
            modification_notice = wikimedia_modification_notice
            generator_name = ""
        else:
            if file_page_url != "https://novelai.net/image":
                raise ContentBuildError(f"{identity}: NovelAI source URL이 올바르지 않습니다.")
            modification_notice = generated_image_notice(license_row, identity)
            generator_name = normalized(
                str((license_row.get("generation") or {}).get("modelName") or "")
            )
        if not license_url.startswith("https://"):
            raise ContentBuildError(f"{identity}: image license URL이 HTTPS가 아닙니다.")
        if not re.fullmatch(r"[0-9a-f]{64}", file_sha256):
            raise ContentBuildError(f"{identity}: bundled image SHA-256이 올바르지 않습니다.")

        source_url, source_urls = choose_source(source_row)
        figures.append(
            {
                "id": identity,
                "slug": str(source_row["slug"]),
                "dayIndex": day_index,
                "nameKo": str(source_row["nameKo"]),
                "nameEn": str(source_row["nameEn"]),
                "romanName": str(source_row.get("romanName") or ""),
                "category": str(source_row["category"]),
                "oneLine": normalized(draft["oneLine"]),
                "simpleDescription": normalized(draft["simpleDescription"]),
                "detailedDescription": draft["detailedDescription"].strip(),
                "imageAsset": image_asset,
                "imageAltKo": normalized(draft["imageAltKo"]),
                "aliases": sorted({normalized(str(item)) for item in source_row.get("aliases", []) if normalized(str(item))}),
                "tags": list(dict.fromkeys(str(item) for item in source_row.get("tags", []) if str(item))),
                "sourceUrl": source_url,
                "sourceUrls": source_urls,
                "wikidataId": str(source_row["qid"]),
                "imageSourceUrl": file_page_url,
                "imageSourceType": source_type,
                "imageGenerator": generator_name,
                "imageAttribution": attribution,
                "imageLicense": license_name,
                "imageLicenseUrl": license_url,
                "imageModification": modification_notice,
                "imageSha256": file_sha256,
            }
        )

    for field in ("oneLine", "simpleDescription", "detailedDescription"):
        values = [normalized(str(row[field])) for row in figures]
        duplicates = sorted({value for value in values if values.count(value) > 1})
        if duplicates:
            raise ContentBuildError(f"중복 {field} 원고가 있습니다: {duplicates[:3]}")

    output = shared / "app-assets" / "content" / "myth_figures.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps({"version": 1, "count": EXPECTED_COUNT, "figures": figures}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    return parser.parse_args()


def main() -> int:
    try:
        output = build(parse_args().root.resolve())
    except ContentBuildError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Wrote {output} ({EXPECTED_COUNT} figures)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
