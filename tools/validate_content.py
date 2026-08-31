#!/usr/bin/env python3
"""Fail-fast integrity and licensing validator for collected Maple Myth content."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from roster_requirements import (
    ALL_REQUIRED,
    OUT_OF_SCOPE_NAMES,
    REQUIRED_BY_STORY,
    WIKIDATA_CLASSES,
)


EXPECTED_COUNT = 365
MAX_WEBP_BYTES = 2_500_000
MIN_TARGET_WIDTH_PIXELS = 1
MAX_TARGET_WIDTH_PIXELS = 8_192
GENERATED_MODEL = "nai-diffusion-5-full"
GENERATED_MODEL_NAME = "NovelAI Diffusion V5 Full"
GENERATED_VERSION = "maple-myth-nai-v5-v1"
GENERATED_STYLE_PRESETS = {
    "regal_classical",
    "celestial_symmetry",
    "graphic_myth",
    "lyrical_watercolor",
    "intimate_portrait",
    "ominous_regal",
    "epic_warrior",
    "kinetic_game_cg",
}
GENERATED_SOURCE_URL = "https://novelai.net/image"
GENERATED_RIGHTS_URL = "https://docs.novelai.net/en/faq/"
ALLOWED_CATEGORIES = {"deity", "hero", "mortal", "monster", "animal", "spirit"}
FORBIDDEN_INSTANCE_QIDS = {"Q26214208", "Q15623926", "Q4167410", "Q13406463"}
VALIDATOR_MARKER_BEGIN = "<!-- validator-result:begin -->"
VALIDATOR_MARKER_END = "<!-- validator-result:end -->"


def canonical_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", value.lower())


def read_json(path: Path, errors: list[str]) -> dict[str, Any]:
    if not path.is_file():
        errors.append(f"missing JSON file: {path}")
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        errors.append(f"invalid JSON {path}: {error}")
        return {}
    if not isinstance(value, dict):
        errors.append(f"root must be an object: {path}")
        return {}
    return value


def duplicate_values(values: list[Any]) -> list[Any]:
    return sorted(value for value, count in Counter(values).items() if count > 1)


def valid_http_url(value: Any, hosts: set[str] | None = None) -> bool:
    if not isinstance(value, str) or not value:
        return False
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.hostname:
        return False
    return hosts is None or parsed.hostname in hosts


def license_is_accepted(value: str) -> bool:
    normalized = re.sub(r"\s+", " ", value.upper()).strip()
    if any(marker in normalized for marker in ("NC", "ND", "NONCOMMERCIAL", "NO DERIVATIVES")):
        return False
    if "PUBLIC DOMAIN" in normalized or "CC0" in normalized:
        return True
    return bool(re.search(r"\bCC[- ]BY(?:[- ]SA)?(?:\b|[- ]\d)", normalized))


def validate_conversion_metadata(document: dict[str, Any], errors: list[str]) -> None:
    conversion = document.get("conversion")
    if not isinstance(conversion, dict):
        errors.append("image_licenses.conversion must be an object")
        return

    if conversion.get("tool") != "cwebp":
        errors.append("image_licenses.conversion.tool must be exactly 'cwebp'")
    quality = conversion.get("quality")
    if isinstance(quality, bool) or not isinstance(quality, int):
        errors.append("image_licenses.conversion.quality must be an integer")
    elif not 0 <= quality <= 100:
        errors.append("image_licenses.conversion.quality must be between 0 and 100")
    target_width = conversion.get("targetWidthPixels")
    if isinstance(target_width, bool) or not isinstance(target_width, int):
        errors.append("image_licenses.conversion.targetWidthPixels must be an integer")
    elif not MIN_TARGET_WIDTH_PIXELS <= target_width <= MAX_TARGET_WIDTH_PIXELS:
        errors.append(
            "image_licenses.conversion.targetWidthPixels must be between "
            f"{MIN_TARGET_WIDTH_PIXELS} and {MAX_TARGET_WIDTH_PIXELS}"
        )


def validate(shared_dir: Path) -> tuple[list[str], dict[str, Any]]:
    errors: list[str] = []
    research_dir = shared_dir / "research"
    content_dir = shared_dir / "content"
    images_dir = shared_dir / "app-assets" / "images"
    curated = read_json(research_dir / "curated_characters.json", errors)
    raw = read_json(research_dir / "wikimedia_raw.json", errors)
    roster = read_json(content_dir / "roster.json", errors)
    licenses = read_json(content_dir / "image_licenses.json", errors)
    assignments = read_json(content_dir / "daily_assignments.json", errors)

    figures = roster.get("characters", [])
    raw_figures = raw.get("characters", [])
    curated_figures = curated.get("characters", [])
    image_rows = licenses.get("images", [])
    assignment_rows = assignments.get("assignments", [])
    for label, rows in (
        ("roster.characters", figures),
        ("wikimedia_raw.characters", raw_figures),
        ("curated_characters.characters", curated_figures),
        ("image_licenses.images", image_rows),
        ("daily_assignments.assignments", assignment_rows),
    ):
        if not isinstance(rows, list):
            errors.append(f"{label} must be an array")

    if errors:
        return errors, {}

    validate_conversion_metadata(licenses, errors)

    expected_days = set(range(1, EXPECTED_COUNT + 1))
    for label, rows in (
        ("roster", figures),
        ("raw research", raw_figures),
        ("curated research", curated_figures),
        ("image licenses", image_rows),
        ("daily assignments", assignment_rows),
    ):
        if len(rows) != EXPECTED_COUNT:
            errors.append(f"{label} count must be {EXPECTED_COUNT}; found {len(rows)}")

    for document_name, document, rows in (
        ("roster", roster, figures),
        ("image licenses", licenses, image_rows),
        ("daily assignments", assignments, assignment_rows),
    ):
        if document.get("count") != len(rows):
            errors.append(
                f"{document_name}.count={document.get('count')!r} does not match {len(rows)} rows"
            )

    ids = [row.get("id") for row in figures]
    slugs = [row.get("slug") for row in figures]
    qids = [row.get("qid") for row in figures]
    days = [row.get("dayIndex") for row in figures]
    for label, values in (("id", ids), ("slug", slugs), ("QID", qids), ("dayIndex", days)):
        if any(value in (None, "") for value in values):
            errors.append(f"roster has an empty {label}")
        duplicates = duplicate_values(values)
        if duplicates:
            errors.append(f"duplicate roster {label}: {duplicates[:10]}")
    for label, values in (
        ("English name", [row.get("nameEn") for row in figures]),
        ("Korean name", [row.get("nameKo") for row in figures]),
    ):
        duplicates = duplicate_values(values)
        if duplicates:
            errors.append(f"duplicate roster {label}: {duplicates[:10]}")
    if set(days) != expected_days:
        missing = sorted(expected_days - set(value for value in days if isinstance(value, int)))
        extra = sorted(set(value for value in days if isinstance(value, int)) - expected_days)
        errors.append(f"dayIndex must cover 1...365 (missing={missing}, extra={extra})")
    for qid in qids:
        if not isinstance(qid, str) or not re.fullmatch(r"Q\d+", qid):
            errors.append(f"invalid QID: {qid!r}")

    searchable: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in figures:
        required_fields = (
            "id",
            "slug",
            "dayIndex",
            "qid",
            "nameKo",
            "nameEn",
            "category",
            "tags",
            "aliases",
            "wikidataDescription",
            "wikipedia",
            "sourceMetadata",
            "imageAsset",
            "image",
        )
        missing_fields = [field for field in required_fields if field not in row]
        if missing_fields:
            errors.append(f"{row.get('id', '<unknown>')} missing fields: {missing_fields}")
            continue
        if row.get("contentStatus") != "research-only-not-final-app-copy":
            errors.append(f"{row['id']} must be explicitly marked research-only")
        if not row["nameKo"].strip() or not row["nameEn"].strip():
            errors.append(f"{row['id']} has an empty Korean/English name")
        if row.get("category") not in ALLOWED_CATEGORIES:
            errors.append(f"{row['id']} has unsupported category: {row.get('category')!r}")
        if not isinstance(row["aliases"], list) or not isinstance(row["tags"], list):
            errors.append(f"{row['id']} aliases/tags must be arrays")
            continue
        aliases_en = row.get("aliasesByLanguage", {}).get("en", [])
        for value in [row["nameEn"], *aliases_en]:
            searchable[canonical_name(value)].append(row)
        title_en = row.get("wikipedia", {}).get("en") or {}
        if title_en.get("title"):
            searchable[canonical_name(title_en["title"])].append(row)
        source = row.get("sourceMetadata", {})
        if not valid_http_url(source.get("wikidataUrl"), {"www.wikidata.org"}):
            errors.append(f"{row['id']} has invalid Wikidata source URL")
        shared_qid = source.get("sharedEnwikiPageQid")
        shared_title = source.get("sharedEnwikiTitle")
        en_title = row.get("wikipedia", {}).get("en", {}).get("title")
        if shared_qid or shared_title:
            if (
                source.get("qidResolution")
                != "curated-individual-qid-with-substantive-shared-enwiki-source"
                or not re.fullmatch(r"Q\d+", shared_qid or "")
                or not shared_title
                or shared_qid == row.get("qid")
                or shared_title != en_title
            ):
                errors.append(f"{row['id']} has an invalid substantive shared-page exception")
        else:
            if source.get("qidResolution") != "curated-seed-confirmed-by-enwiki-pageprops":
                errors.append(f"{row['id']} was not confirmed by exact enwiki pageprops")
            if source.get("seedTitleEn") != en_title:
                errors.append(f"{row['id']} seed title does not match English Wikipedia title")
        instance_qids = set(source.get("instanceOfQids", []))
        if not instance_qids:
            errors.append(f"{row['id']} has no Wikidata P31 instance evidence")
        forbidden_instances = sorted(instance_qids & FORBIDDEN_INSTANCE_QIDS)
        if forbidden_instances:
            errors.append(f"{row['id']} is a set/list/disambiguation entity: {forbidden_instances}")
        matched_classes = set(source.get("matchedWikidataClasses", []))
        if not matched_classes.issubset(set(WIKIDATA_CLASSES)):
            errors.append(f"{row['id']} has unexpected semantic class evidence")
        description_en = row.get("wikidataDescription", {}).get("en", "")
        scope_evidence = (
            description_en + " " + (row.get("wikipedia", {}).get("en") or {}).get("intro", "")
        ).casefold()
        scope_terms = (
            "myth",
            "legend",
            "deity",
            "goddess",
            " god ",
            "monster",
            "creature",
            "homer",
            "iliad",
            "odyssey",
            "aeneid",
            "virgil",
        )
        if not matched_classes and not any(term in scope_evidence for term in scope_terms):
            errors.append(f"{row['id']} lacks mythological class/description evidence")
        for language in ("en", "ko"):
            page = row.get("wikipedia", {}).get(language)
            if not page:
                continue
            expected_host = f"{language}.wikipedia.org"
            if not valid_http_url(page.get("url"), {expected_host}):
                errors.append(f"{row['id']} has invalid {language} Wikipedia URL")
            if not page.get("revisionId") or not page.get("revisionTimestamp"):
                errors.append(f"{row['id']} lacks {language} Wikipedia revision metadata")
            if language == "en" and len(page.get("intro", "")) < 80:
                errors.append(f"{row['id']} English Wikipedia intro is missing or too short")

    curated_qids = {row.get("qid") for row in curated_figures}
    raw_qids = {row.get("qid") for row in raw_figures}
    if curated_qids != set(qids) or raw_qids != set(qids):
        errors.append("curated/raw/roster QID sets must match exactly; figure substitution is forbidden")

    missing_required = [name for name in ALL_REQUIRED if canonical_name(name) not in searchable]
    if missing_required:
        errors.append(f"missing required titles/aliases: {missing_required}")
    for tag, required_names in REQUIRED_BY_STORY.items():
        for name in required_names:
            rows = searchable.get(canonical_name(name), [])
            if not any(tag in row.get("tags", []) for row in rows):
                errors.append(f"required story character {name!r} lacks tag {tag!r}")
    present_names = set(searchable)
    forbidden = sorted(name for name in OUT_OF_SCOPE_NAMES if canonical_name(name) in present_names)
    if forbidden:
        errors.append(f"out-of-scope figures present: {forbidden}")

    assignment_days = [row.get("dayIndex") for row in assignment_rows]
    assignment_ids = [row.get("characterId") for row in assignment_rows]
    if set(assignment_days) != expected_days or duplicate_values(assignment_days):
        errors.append("daily assignments must cover every dayIndex 1...365 exactly once")
    if set(assignment_ids) != set(ids) or duplicate_values(assignment_ids):
        errors.append("daily assignments must map one-to-one to every roster id")
    roster_day_by_id = {row.get("id"): row.get("dayIndex") for row in figures}
    for assignment in assignment_rows:
        if roster_day_by_id.get(assignment.get("characterId")) != assignment.get("dayIndex"):
            errors.append(f"assignment disagrees with roster: {assignment}")

    license_by_id: dict[str, dict[str, Any]] = {}
    commons_sha1_values: list[str] = []
    generated_sha256_values: list[str] = []
    source_type_counts: Counter[str] = Counter()
    total_image_bytes = 0
    for row in image_rows:
        character_id = row.get("characterId")
        if character_id in license_by_id:
            errors.append(f"duplicate image license characterId: {character_id}")
        license_by_id[character_id] = row
        source_type = row.get("sourceType") or "wikimedia"
        source_type_counts[source_type] += 1
        common_required_fields = (
            "asset",
            "fileSha256",
            "filePageUrl",
            "sourceUrl",
            "licenseShortName",
            "licenseUrl",
            "licenseUrlSource",
            "attribution",
            "artist",
            "copyrighted",
            "selectionProvenance",
        )
        if source_type == "wikimedia":
            required_fields = (*common_required_fields, "commonsSha1", "fileTitle")
        elif source_type == "generated":
            required_fields = (*common_required_fields, "generation")
        else:
            errors.append(f"unsupported image sourceType for {character_id}: {source_type!r}")
            continue
        missing_fields = [field for field in required_fields if not row.get(field)]
        if missing_fields:
            errors.append(f"image license {character_id!r} missing values: {missing_fields}")
            continue
        if source_type == "wikimedia":
            if not license_is_accepted(row["licenseShortName"]):
                errors.append(f"unaccepted image license for {character_id}: {row['licenseShortName']}")
            if not valid_http_url(row["licenseUrl"]):
                errors.append(f"invalid license URL for {character_id}")
            if row["licenseUrlSource"] == "canonical-public-domain-mark-after-commons-extmetadata":
                if "public domain" not in row["licenseShortName"].casefold():
                    errors.append(f"derived Public Domain Mark used for non-PD file: {character_id}")
                if row.get("copyrighted", "").casefold() not in {"false", "no"}:
                    errors.append(f"derived Public Domain Mark lacks Copyrighted=False: {character_id}")
            if not valid_http_url(row["filePageUrl"], {"commons.wikimedia.org"}):
                errors.append(f"invalid Commons file page URL for {character_id}")
            if not valid_http_url(row["sourceUrl"], {"upload.wikimedia.org"}):
                errors.append(f"invalid Commons media source URL for {character_id}")
            commons_sha1_values.append(row["commonsSha1"])
        else:
            generation = row.get("generation")
            if not isinstance(generation, dict):
                errors.append(f"generated image metadata must be an object: {character_id}")
            else:
                expected_generation = {
                    "provider": "NovelAI",
                    "model": GENERATED_MODEL,
                    "modelName": GENERATED_MODEL_NAME,
                    "generationVersion": GENERATED_VERSION,
                    "paramsVersion": 4,
                    "sampler": "k_euler_ancestral",
                    "noiseSchedule": "karras",
                    "width": 1024,
                    "height": 1024,
                    "steps": 23,
                }
                for field, expected in expected_generation.items():
                    if generation.get(field) != expected:
                        errors.append(
                            f"generated image {character_id} has invalid {field}: "
                            f"{generation.get(field)!r}"
                        )
                for field in ("generatedAt", "promptSha256", "negativePromptSha256"):
                    if not isinstance(generation.get(field), str) or not generation[field]:
                        errors.append(f"generated image {character_id} lacks {field}")
                for field in ("seed", "width", "height", "steps"):
                    if isinstance(generation.get(field), bool) or not isinstance(generation.get(field), int):
                        errors.append(f"generated image {character_id} has invalid {field}")
                if not isinstance(generation.get("seed"), int) or not 1 <= generation["seed"] <= 2_147_483_646:
                    errors.append(f"generated image {character_id} has out-of-range seed")
                response_seed = generation.get("responseSeed")
                if response_seed is not None and response_seed != generation.get("seed"):
                    errors.append(f"generated image {character_id} response seed disagrees")
                if generation.get("scale") != 7.0:
                    errors.append(f"generated image {character_id} has invalid scale")
                if generation.get("stylePreset") not in GENERATED_STYLE_PRESETS:
                    errors.append(f"generated image {character_id} has invalid stylePreset")
                source_indexes = generation.get("sourcePromptIndexes")
                if (
                    not isinstance(source_indexes, list)
                    or not source_indexes
                    or any(
                        isinstance(index, bool) or not isinstance(index, int) or not 1 <= index <= 10
                        for index in source_indexes
                    )
                ):
                    errors.append(f"generated image {character_id} has invalid sourcePromptIndexes")
                for field in ("promptSha256", "negativePromptSha256"):
                    if not re.fullmatch(r"[0-9a-f]{64}", str(generation.get(field) or "")):
                        errors.append(f"generated image {character_id} has invalid {field}")
            if row.get("filePageUrl") != GENERATED_SOURCE_URL or row.get("sourceUrl") != GENERATED_SOURCE_URL:
                errors.append(f"generated image {character_id} has invalid NovelAI source URL")
            if row.get("licenseUrl") != GENERATED_RIGHTS_URL:
                errors.append(f"generated image {character_id} has invalid rights URL")
            if row.get("licenseUrlSource") != "novelai-official-faq":
                errors.append(f"generated image {character_id} has invalid rights source")
            generated_sha256_values.append(row["fileSha256"])
        image_path = images_dir / row["asset"]
        if not image_path.is_file():
            errors.append(f"missing image asset for {character_id}: {image_path}")
            continue
        content = image_path.read_bytes()
        total_image_bytes += len(content)
        if len(content) < 16:
            errors.append(f"empty/truncated image asset: {image_path}")
        elif len(content) > MAX_WEBP_BYTES:
            errors.append(
                f"image asset exceeds {MAX_WEBP_BYTES} bytes: {image_path} ({len(content)})"
            )
        elif content[:4] != b"RIFF" or content[8:12] != b"WEBP":
            errors.append(f"asset is not WebP: {image_path}")
        actual_sha256 = hashlib.sha256(content).hexdigest()
        if actual_sha256 != row["fileSha256"]:
            errors.append(f"SHA-256 mismatch for {image_path}")
    duplicate_sha1 = duplicate_values(commons_sha1_values)
    for sha1 in duplicate_sha1:
        rows = [row for row in image_rows if row.get("commonsSha1") == sha1]
        flagged = [row for row in rows if row.get("duplicateImageFallback")]
        if len(flagged) < len(rows) - 1:
            errors.append(f"duplicate Commons image lacks explicit fallback provenance: {sha1}")
        for row in flagged:
            if not row.get("relatedArtworkFallback"):
                errors.append(
                    f"duplicate image fallback is not marked related artwork: {row.get('characterId')}"
                )
    duplicate_generated_sha256 = duplicate_values(generated_sha256_values)
    if duplicate_generated_sha256:
        errors.append(
            "generated images must have unique file SHA-256 values: "
            f"{duplicate_generated_sha256[:10]}"
        )
    if set(license_by_id) != set(ids):
        errors.append(
            "image license ids do not exactly match roster ids "
            f"(missing={sorted(set(ids) - set(license_by_id))}, extra={sorted(set(license_by_id) - set(ids))})"
        )
    for row in figures:
        license_row = license_by_id.get(row.get("id"))
        if license_row and row.get("imageAsset") != license_row.get("asset"):
            errors.append(f"roster imageAsset disagrees with license manifest: {row.get('id')}")

    webp_files = sorted(images_dir.glob("*.webp")) if images_dir.is_dir() else []
    manifest_assets = {row.get("asset") for row in image_rows}
    unexpected_assets = [path.name for path in webp_files if path.name not in manifest_assets]
    if unexpected_assets:
        errors.append(f"unreferenced WebP files: {unexpected_assets}")

    statistics = {
        "rosterCount": len(figures),
        "assignmentCount": len(assignment_rows),
        "imageCount": len(image_rows),
        "uniqueQids": len(set(qids)),
        "totalImageBytes": total_image_bytes,
        "totalImageMiB": round(total_image_bytes / 1024 / 1024, 2),
        "relatedArtworkFallbacks": sum(
            1 for row in image_rows if row.get("relatedArtworkFallback")
        ),
        "duplicateImageFallbacks": sum(
            1 for row in image_rows if row.get("duplicateImageFallback")
        ),
        "imageSourceTypeCounts": dict(sorted(source_type_counts.items())),
        "licenseCounts": dict(sorted(Counter(row.get("licenseShortName") for row in image_rows).items())),
    }
    return errors, statistics


def append_report(report_path: Path, errors: list[str], statistics: dict[str, Any]) -> None:
    if not report_path.is_file():
        return
    original = report_path.read_text(encoding="utf-8")
    block_pattern = re.compile(
        re.escape(VALIDATOR_MARKER_BEGIN) + r".*?" + re.escape(VALIDATOR_MARKER_END), re.DOTALL
    )
    original = block_pattern.sub("", original).rstrip()
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    status = "PASS" if not errors else "FAIL"
    lines = [
        VALIDATOR_MARKER_BEGIN,
        "",
        "## Validator",
        "",
        f"- Result: **{status}**",
        f"- Checked at: `{generated_at}`",
    ]
    if statistics:
        lines.extend(
            [
                f"- Roster/day/image rows: **{statistics['rosterCount']} / {statistics['assignmentCount']} / {statistics['imageCount']}**",
                f"- Unique QIDs: **{statistics['uniqueQids']}**",
                f"- Verified image bytes: **{statistics['totalImageBytes']:,}** ({statistics['totalImageMiB']:.2f} MiB)",
                f"- Related-artwork fallbacks: **{statistics['relatedArtworkFallbacks']}**",
                f"- Explicit duplicate-scene fallbacks: **{statistics['duplicateImageFallbacks']}**",
                "- Image source types: **"
                + ", ".join(
                    f"{key}={value}"
                    for key, value in statistics["imageSourceTypeCounts"].items()
                )
                + "**",
            ]
        )
    if errors:
        lines.append(f"- Errors: **{len(errors)}**")
        lines.extend(f"  - {error}" for error in errors)
    else:
        lines.append("- All count, identity, required-roster, story-tag, WebP, source, attribution, and license checks passed.")
    lines.extend(["", VALIDATOR_MARKER_END, ""])
    report_path.write_text(original + "\n\n" + "\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    repository = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shared-dir", type=Path, default=repository / "shared")
    parser.add_argument("--write-report", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    errors, statistics = validate(args.shared_dir)
    if args.write_report:
        append_report(args.shared_dir / "content/collection_report.md", errors, statistics)
    if errors:
        print(f"FAIL: {len(errors)} validation error(s)", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("PASS: all content, roster, image, attribution, and license invariants hold")
    print(json.dumps(statistics, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
