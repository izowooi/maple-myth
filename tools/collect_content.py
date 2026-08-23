#!/usr/bin/env python3
"""Collect a 365-person Greek/Roman mythology research roster.

Network policy: this program talks only to the official Wikidata Query Service,
Wikidata Action API, English/Korean Wikipedia Action APIs, and Wikimedia Commons
Action API/media hosts returned by imageinfo.  All API responses are cached locally;
the cache is deliberately ignored by Git because the curated research export retains
the source and revision metadata needed by the app project.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import quote, urlparse

from roster_requirements import ALL_REQUIRED, REQUIRED_BY_STORY, WIKIDATA_CLASSES
from wikimedia_client import DEFAULT_USER_AGENT, WikimediaClient, chunks, html_text


WIKIDATA_API = "https://www.wikidata.org/w/api.php"
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"
EN_WIKIPEDIA_API = "https://en.wikipedia.org/w/api.php"
KO_WIKIPEDIA_API = "https://ko.wikipedia.org/w/api.php"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"

ROMAN_EQUIVALENTS = {
    "Zeus": "Jupiter",
    "Hera": "Juno",
    "Poseidon": "Neptune",
    "Demeter": "Ceres",
    "Athena": "Minerva",
    "Apollo": "Apollo",
    "Artemis": "Diana",
    "Ares": "Mars",
    "Aphrodite": "Venus",
    "Hephaestus": "Vulcan",
    "Hermes": "Mercury",
    "Dionysus": "Bacchus",
    "Hestia": "Vesta",
    "Hades": "Pluto",
    "Persephone": "Proserpina",
    "Cronus": "Saturn",
    "Rhea": "Ops",
    "Eros": "Cupid",
    "Nike": "Victoria",
    "Tyche": "Fortuna",
    "Eos": "Aurora",
    "Selene": "Luna",
    "Helios": "Sol",
    "Pan": "Faunus",
    "Asclepius": "Aesculapius",
    "Heracles": "Hercules",
    "Odysseus": "Ulysses",
}

LICENSE_REJECT_MARKERS = (
    "CC BY-NC",
    "CC-BY-NC",
    "CC BY-ND",
    "CC-BY-ND",
    "NONCOMMERCIAL",
    "NO DERIVATIVES",
    "ALL RIGHTS RESERVED",
)

FORBIDDEN_INSTANCE_QIDS = {
    "Q26214208",  # set of mythological Greek characters
    "Q15623926",  # Wikimedia set index article
    "Q4167410",  # Wikimedia disambiguation page
    "Q13406463",  # Wikimedia list article
}

SOURCE_POLICY = {
    "wikidata": WIKIDATA_API,
    "wikidataSparql": WIKIDATA_SPARQL,
    "englishWikipedia": EN_WIKIPEDIA_API,
    "koreanWikipedia": KO_WIKIPEDIA_API,
    "commons": COMMONS_API,
    "allowedHosts": [
        "www.wikidata.org",
        "query.wikidata.org",
        "en.wikipedia.org",
        "ko.wikipedia.org",
        "commons.wikimedia.org",
        "upload.wikimedia.org",
    ],
}


def iso_now() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    moment = datetime.fromtimestamp(int(epoch), tz=timezone.utc) if epoch else datetime.now(timezone.utc)
    return moment.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def simplify_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def strip_html(value: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", value or "")
    return simplify_whitespace(html.unescape(without_tags))


def slugify(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_value = decomposed.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value.lower()).strip("-")
    return slug or hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def canonical_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]", "", value.lower())


def load_seed(path: Path, target_count: int) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("characters", data) if isinstance(data, dict) else data
    if not isinstance(entries, list):
        raise ValueError(f"Expected a JSON list or {{characters: []}} in {path}")
    if len(entries) != target_count:
        raise ValueError(f"Seed must contain exactly {target_count} rows; found {len(entries)}")
    required_keys = {"titleEn", "nameKo", "nameEn", "category", "storyTags", "mandatory"}
    for index, entry in enumerate(entries, start=1):
        missing = required_keys - entry.keys()
        if missing:
            raise ValueError(f"Seed row {index} is missing {sorted(missing)}")
        if not isinstance(entry["storyTags"], list):
            raise ValueError(f"Seed row {index} storyTags must be a list")
    titles = [canonical_name(entry["titleEn"]) for entry in entries]
    if len(set(titles)) != len(titles):
        duplicates = [name for name, count in Counter(titles).items() if count > 1]
        for duplicate in duplicates:
            shared_rows = [
                entry for entry in entries if canonical_name(entry["titleEn"]) == duplicate
            ]
            if not all(
                entry.get("sharedEnwikiPageQid")
                and entry.get("sharedEnwikiTitle") == entry["titleEn"]
                for entry in shared_rows
            ):
                raise ValueError(
                    "Duplicate English titles are allowed only for explicit substantive "
                    f"shared-article exceptions: {duplicates}"
                )
    return entries


def query_wikidata_candidates(client: WikimediaClient, limit_per_class: int) -> list[dict[str, Any]]:
    merged: dict[str, dict[str, Any]] = {}
    for class_qid in WIKIDATA_CLASSES:
        query = f"""
SELECT DISTINCT ?item ?itemLabel ?itemDescription ?sitelinks WHERE {{
  ?item wdt:P31/wdt:P279* wd:{class_qid} ;
        wikibase:sitelinks ?sitelinks .
  FILTER(?sitelinks > 0)
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language \"en,ko\". }}
}}
ORDER BY DESC(?sitelinks) ?item
LIMIT {int(limit_per_class)}
""".strip()
        payload = client.get_json(
            WIKIDATA_SPARQL,
            {"query": query, "format": "json"},
            namespace="wikidata-sparql",
        )
        for binding in payload.get("results", {}).get("bindings", []):
            qid = binding.get("item", {}).get("value", "").rsplit("/", 1)[-1]
            if not re.fullmatch(r"Q\d+", qid):
                continue
            row = merged.setdefault(
                qid,
                {
                    "qid": qid,
                    "label": binding.get("itemLabel", {}).get("value", qid),
                    "description": binding.get("itemDescription", {}).get("value", ""),
                    "sitelinks": int(binding.get("sitelinks", {}).get("value", 0)),
                    "matchedClasses": [],
                },
            )
            row["matchedClasses"].append(class_qid)
            row["matchedClasses"] = sorted(set(row["matchedClasses"]))
    return sorted(merged.values(), key=lambda row: (-row["sitelinks"], row["qid"]))


def wikipedia_query_params(titles: Iterable[str]) -> dict[str, Any]:
    return {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "redirects": 1,
        "titles": "|".join(titles),
        "prop": "pageprops|info|extracts|pageimages|revisions|images",
        "inprop": "url",
        "exintro": 1,
        "explaintext": 1,
        "exsectionformat": "plain",
        "piprop": "name|thumbnail|original",
        "pithumbsize": 960,
        "pilicense": "free",
        "rvprop": "ids|timestamp",
        "imnamespace": 6,
        "imlimit": 10,
    }


def page_map_for_inputs(payload: dict[str, Any], inputs: list[str]) -> dict[str, dict[str, Any] | None]:
    query = payload.get("query", {})
    title_map = {value: value for value in inputs}
    for normalized in query.get("normalized", []):
        for key, value in list(title_map.items()):
            if value == normalized.get("from"):
                title_map[key] = normalized.get("to", value)
    for redirect in query.get("redirects", []):
        for key, value in list(title_map.items()):
            if value == redirect.get("from"):
                title_map[key] = redirect.get("to", value)
    pages = {page.get("title", ""): page for page in query.get("pages", []) if not page.get("missing")}
    return {input_title: pages.get(resolved) for input_title, resolved in title_map.items()}


def fetch_wikipedia_pages(
    client: WikimediaClient,
    api_url: str,
    titles: list[str],
    namespace: str,
) -> dict[str, dict[str, Any] | None]:
    result: dict[str, dict[str, Any] | None] = {}
    # TextExtracts returns extracts for at most 20 queried pages to ordinary clients.
    # Keeping the batch at 20 prevents the silent half-empty intro failure that occurs
    # when a 40-title batch otherwise succeeds only partially.
    for batch in chunks(titles, 20):
        payload = client.get_json(api_url, wikipedia_query_params(batch), namespace=namespace)
        result.update(page_map_for_inputs(payload, batch))
    missing_intro = [
        title for title in titles if result.get(title) and not result[title].get("extract")
    ]
    for title in missing_intro:
        payload = client.get_json(api_url, wikipedia_query_params([title]), namespace=namespace)
        result[title] = page_map_for_inputs(payload, [title]).get(title)
    return result


def search_english_wikipedia(client: WikimediaClient, query: str) -> dict[str, Any] | None:
    payload = client.get_json(
        EN_WIKIPEDIA_API,
        {
            "action": "query",
            "format": "json",
            "formatversion": 2,
            "list": "search",
            "srsearch": f'intitle:"{query}" Greek mythology',
            "srnamespace": 0,
            "srlimit": 5,
            "srprop": "",
        },
        namespace="enwiki-search",
    )
    hits = payload.get("query", {}).get("search", [])
    if not hits:
        return None
    title = hits[0]["title"]
    return fetch_wikipedia_pages(client, EN_WIKIPEDIA_API, [title], "enwiki-page").get(title)


def fetch_wikidata_entities(
    client: WikimediaClient, qids: list[str]
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for batch in chunks(qids, 25):
        payload = client.get_json(
            WIKIDATA_API,
            {
                "action": "wbgetentities",
                "format": "json",
                "formatversion": 2,
                "ids": "|".join(batch),
                "props": "labels|descriptions|aliases|sitelinks|claims",
                "languages": "en|ko",
                "sitefilter": "enwiki|kowiki|commonswiki",
                "languagefallback": 1,
            },
            namespace="wikidata-entities",
        )
        for qid, entity in payload.get("entities", {}).items():
            if not entity.get("missing"):
                result[qid] = entity
    return result


def statement_entity_ids(entity: dict[str, Any], property_id: str) -> list[str]:
    values: list[str] = []
    for statement in entity.get("claims", {}).get(property_id, []):
        try:
            value = statement["mainsnak"]["datavalue"]["value"]["id"]
        except (KeyError, TypeError):
            continue
        if isinstance(value, str) and re.fullmatch(r"Q\d+", value):
            values.append(value)
    return sorted(set(values))


def query_seed_class_membership(
    client: WikimediaClient, qids: list[str]
) -> dict[str, list[str]]:
    """Prove class membership for every seed QID without relying on the ranked LIMIT."""

    matches: dict[str, set[str]] = defaultdict(set)
    class_values = " ".join(f"wd:{qid}" for qid in WIKIDATA_CLASSES)
    for batch in chunks(qids, 75):
        item_values = " ".join(f"wd:{qid}" for qid in batch)
        query = f"""
SELECT DISTINCT ?item ?class WHERE {{
  VALUES ?item {{ {item_values} }}
  VALUES ?class {{ {class_values} }}
  ?item wdt:P31/wdt:P279* ?class .
}}
""".strip()
        payload = client.get_json(
            WIKIDATA_SPARQL,
            {"query": query, "format": "json"},
            namespace="wikidata-seed-class-gate",
        )
        for binding in payload.get("results", {}).get("bindings", []):
            item = binding.get("item", {}).get("value", "").rsplit("/", 1)[-1]
            class_qid = binding.get("class", {}).get("value", "").rsplit("/", 1)[-1]
            if re.fullmatch(r"Q\d+", item) and class_qid in WIKIDATA_CLASSES:
                matches[item].add(class_qid)
    return {qid: sorted(values) for qid, values in matches.items()}


def statement_file_names(entity: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for statement in entity.get("claims", {}).get("P18", []):
        try:
            value = statement["mainsnak"]["datavalue"]["value"]
        except (KeyError, TypeError):
            continue
        if isinstance(value, str) and value.strip():
            names.append(value.strip())
    return names


def label_value(entity: dict[str, Any], language: str) -> str:
    return entity.get("labels", {}).get(language, {}).get("value", "")


def description_value(entity: dict[str, Any], language: str) -> str:
    return entity.get("descriptions", {}).get(language, {}).get("value", "")


def alias_values(entity: dict[str, Any], language: str) -> list[str]:
    return sorted(
        {
            simplify_whitespace(alias.get("value", ""))
            for alias in entity.get("aliases", {}).get(language, [])
            if simplify_whitespace(alias.get("value", ""))
        },
        key=str.casefold,
    )


def sitelink_title(entity: dict[str, Any], site: str) -> str:
    return entity.get("sitelinks", {}).get(site, {}).get("title", "")


def page_research(page: dict[str, Any] | None) -> dict[str, Any] | None:
    if not page:
        return None
    revision = (page.get("revisions") or [{}])[0]
    return {
        "title": page.get("title", ""),
        "url": page.get("fullurl", ""),
        "intro": simplify_whitespace(page.get("extract", "")),
        "revisionId": revision.get("revid"),
        "parentRevisionId": revision.get("parentid"),
        "revisionTimestamp": revision.get("timestamp"),
        "pageImage": page.get("pageimage", ""),
        "articleImages": [
            image.get("title", "")
            for image in page.get("images", [])
            if image.get("title")
        ],
    }


def file_title(value: str) -> str:
    return value if value.lower().startswith("file:") else f"File:{value}"


def commons_metadata_params(titles: Iterable[str]) -> dict[str, Any]:
    return {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "redirects": 1,
        "titles": "|".join(titles),
        "prop": "imageinfo",
        "iiprop": "url|sha1|extmetadata|mime|size|mediatype",
        "iiurlwidth": 960,
    }


def extract_commons_pages(payload: dict[str, Any]) -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    for page in payload.get("query", {}).get("pages", []):
        if page.get("missing") or not page.get("imageinfo"):
            continue
        info = page["imageinfo"][0]
        info["_fileTitle"] = page.get("title", "")
        pages.append(info)
    return pages


def fetch_commons_metadata(
    client: WikimediaClient, titles: list[str]
) -> dict[str, dict[str, Any]]:
    metadata: dict[str, dict[str, Any]] = {}
    for batch in chunks(list(dict.fromkeys(titles)), 40):
        payload = client.get_json(COMMONS_API, commons_metadata_params(batch), "commons-imageinfo")
        batch_metadata: dict[str, dict[str, Any]] = {}
        for info in extract_commons_pages(payload):
            batch_metadata[info["_fileTitle"].casefold()] = info
        metadata.update(batch_metadata)
        aliases = {title: title for title in batch}
        for normalized in payload.get("query", {}).get("normalized", []):
            for source, target in list(aliases.items()):
                if target == normalized.get("from"):
                    aliases[source] = normalized.get("to", target)
        for redirect in payload.get("query", {}).get("redirects", []):
            for source, target in list(aliases.items()):
                if target == redirect.get("from"):
                    aliases[source] = redirect.get("to", target)
        for source, target in aliases.items():
            if target.casefold() in batch_metadata:
                metadata[source.casefold()] = batch_metadata[target.casefold()]
    return metadata


def accepted_license(info: dict[str, Any]) -> bool:
    ext = info.get("extmetadata", {})
    license_name = simplify_whitespace(html_text(ext.get("LicenseShortName"))).upper()
    usage_terms = simplify_whitespace(html_text(ext.get("UsageTerms"))).upper()
    combined = f"{license_name} {usage_terms}"
    if any(marker in combined for marker in LICENSE_REJECT_MARKERS):
        return False
    if "PUBLIC DOMAIN" in combined or "CC0" in combined:
        return True
    return bool(re.search(r"\bCC[- ]BY(?:[- ]SA)?(?:\b|[- ]\d)", combined))


def metadata_value(info: dict[str, Any], key: str) -> str:
    return html_text(info.get("extmetadata", {}).get(key))


def valid_image_info(info: dict[str, Any]) -> bool:
    mime = str(info.get("mime", ""))
    media_type = str(info.get("mediatype", ""))
    source = info.get("thumburl") or info.get("url")
    return bool(
        accepted_license(info)
        and source
        and urlparse(source).hostname == "upload.wikimedia.org"
        and (mime.startswith("image/") or media_type in {"BITMAP", "DRAWING"})
    )


def commons_search(
    client: WikimediaClient, query: str, limit: int = 10
) -> list[dict[str, Any]]:
    payload = client.get_json(
        COMMONS_API,
        {
            "action": "query",
            "format": "json",
            "formatversion": 2,
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": 6,
            "gsrlimit": limit,
            "gsrwhat": "text",
            "prop": "imageinfo",
            "iiprop": "url|sha1|extmetadata|mime|size|mediatype",
            "iiurlwidth": 960,
        },
        namespace="commons-search",
    )
    return [info for info in extract_commons_pages(payload) if valid_image_info(info)]


def image_candidates_for_record(record: dict[str, Any]) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    for name in record["wikidataImageFiles"]:
        candidates.append({"fileTitle": file_title(name), "provenance": "wikidata:P18"})
    for language in ("en", "ko"):
        research = record["wikipedia"].get(language)
        if research and research.get("pageImage"):
            candidates.append(
                {
                    "fileTitle": file_title(research["pageImage"]),
                    "provenance": f"{language}wiki:pageimage(pilicense=free)",
                }
            )
        if research:
            for article_image in research.get("articleImages", []):
                lowered = article_image.casefold()
                if any(
                    marker in lowered
                    for marker in (
                        "commons-logo",
                        "disambig",
                        "edit-clear",
                        "question_book",
                        "wiktionary",
                        "wikiquote",
                        "wikisource",
                        "symbol category",
                    )
                ):
                    continue
                candidates.append(
                    {
                        "fileTitle": file_title(article_image),
                        "provenance": f"{language}wiki:article-image-related",
                    }
                )
    unique: list[dict[str, str]] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = candidate["fileTitle"].casefold()
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def search_queries(record: dict[str, Any]) -> list[tuple[str, bool]]:
    name = record["nameEn"]
    title = record.get("titleEn") or name
    queries: list[tuple[str, bool]] = [
        (f'intitle:"{name}" Greek mythology', False),
        (f'"{name}" Greek mythology', False),
        (f'"{name}" ancient Greek art', False),
    ]
    if title != name:
        queries.extend(
            [
                (f'intitle:"{title}" mythology', False),
                (f'"{title}" mythology art', False),
            ]
        )
    tags = set(record.get("tags", []))
    if "trojan-war" in tags:
        queries.append((f'"{name}" Iliad', True))
    if "odyssey" in tags:
        queries.append((f'"{name}" Odyssey', True))
    related_story_queries = {
        "origins-and-titans": 'Titans Greek mythology classical art',
        "titans": 'Titans Greek mythology classical art',
        "primordial": 'Greek primordial deities classical art',
        "oceanids": 'Oceanids Greek mythology art',
        "pleiades": 'Pleiades Greek mythology art',
        "heracles-cycle": 'Heracles labours classical art',
        "perseus-cycle": 'Perseus Greek mythology classical art',
        "theseus-cycle": 'Theseus Greek mythology classical art',
        "argonautica": 'Argonauts Greek mythology classical art',
        "orpheus-cycle": 'Orpheus and Eurydice classical art',
        "calydonian-hunt": 'Calydonian boar hunt classical art',
        "theban-cycle": 'Seven against Thebes classical art',
        "house-of-atreus": 'House of Atreus Greek tragedy art',
        "aeneid": 'Aeneid classical art',
        "roman-myth": 'Roman mythology classical art',
        "underworld": 'Greek underworld classical art',
        "muses": 'Muses classical art',
        "amazons": 'Amazons Greek mythology classical art',
        "fates": 'Moirai Fates classical art',
    }
    for tag in record.get("tags", []):
        if tag in related_story_queries:
            queries.append((related_story_queries[tag], True))
    queries.append((f'"{name}" classical mythology painting', True))
    return list(dict.fromkeys(queries))


def attribution_record(
    record: dict[str, Any],
    info: dict[str, Any],
    provenance: str,
    search_query: str | None,
    related_artwork: bool,
    duplicate_image_fallback: bool,
    asset_name: str,
    file_sha256: str,
    retrieved_at: str,
) -> dict[str, Any]:
    file_page_url = info.get("descriptionurl") or (
        "https://commons.wikimedia.org/wiki/" + quote(info.get("_fileTitle", "").replace(" ", "_"))
    )
    license_name = simplify_whitespace(metadata_value(info, "LicenseShortName"))
    license_url = simplify_whitespace(metadata_value(info, "LicenseUrl"))
    license_url_source = "commons-extmetadata"
    if license_url.startswith("http://"):
        license_url = "https://" + license_url.removeprefix("http://")
        license_url_source = "commons-extmetadata-normalized-https"
    elif license_url.startswith("//"):
        license_url = "https:" + license_url
        license_url_source = "commons-extmetadata-normalized-https"
    if not license_url and "public domain" in license_name.casefold():
        license_url = "https://creativecommons.org/publicdomain/mark/1.0/"
        license_url_source = "canonical-public-domain-mark-after-commons-extmetadata"
    artist_html = metadata_value(info, "Artist")
    credit_html = metadata_value(info, "Credit")
    attribution_html = metadata_value(info, "Attribution")
    artist = strip_html(artist_html) or "Unknown creator"
    credit = strip_html(credit_html)
    explicit_attribution = strip_html(attribution_html)
    display_attribution = explicit_attribution or f"{artist} · {license_name} · Wikimedia Commons"
    source_url = info.get("url", "")
    thumbnail_url = info.get("thumburl") or source_url
    return {
        "characterId": record["id"],
        "qid": record["qid"],
        "asset": asset_name,
        "fileSha256": file_sha256,
        "commonsSha1": info.get("sha1", ""),
        "fileTitle": info.get("_fileTitle", ""),
        "filePageUrl": file_page_url,
        "sourceUrl": source_url,
        "downloadUrl": thumbnail_url,
        "licenseShortName": license_name,
        "licenseUrl": license_url,
        "licenseUrlSource": license_url_source,
        "copyrighted": simplify_whitespace(metadata_value(info, "Copyrighted")),
        "usageTerms": simplify_whitespace(metadata_value(info, "UsageTerms")),
        "artist": artist,
        "artistHtml": artist_html,
        "credit": credit,
        "creditHtml": credit_html,
        "attribution": display_attribution,
        "attributionHtml": attribution_html,
        "imageDescription": strip_html(metadata_value(info, "ImageDescription")),
        "selectionProvenance": provenance,
        "fallbackSearchQuery": search_query,
        "relatedArtworkFallback": related_artwork,
        "duplicateImageFallback": duplicate_image_fallback,
        "retrievedAt": retrieved_at,
    }


def convert_to_webp(
    client: WikimediaClient,
    info: dict[str, Any],
    output: Path,
    cwebp: str,
    quality: int,
    max_download_bytes: int,
    max_webp_bytes: int,
) -> str:
    source_url = info.get("thumburl") or info.get("url")
    if not source_url:
        raise ValueError("Commons imageinfo did not provide a media URL")
    if urlparse(source_url).hostname != "upload.wikimedia.org":
        raise ValueError(f"Refusing non-Wikimedia media host: {source_url}")
    with tempfile.TemporaryDirectory(prefix="maple-myth-image-") as temporary_dir:
        source = Path(temporary_dir) / "source-media"
        client.download(source_url, source, max_bytes=max_download_bytes)
        command = [cwebp, "-quiet", "-mt", "-q", str(quality)]
        if not info.get("thumburl") and int(info.get("width") or 0) > 960:
            command.extend(["-resize", "960", "0"])
        command.extend([str(source), "-o", str(output)])
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            output.unlink(missing_ok=True)
            raise RuntimeError(f"cwebp failed: {simplify_whitespace(result.stderr)}")
    content = output.read_bytes()
    if len(content) < 16 or content[:4] != b"RIFF" or content[8:12] != b"WEBP":
        output.unlink(missing_ok=True)
        raise RuntimeError(f"cwebp produced an invalid WebP: {output}")
    if len(content) > max_webp_bytes:
        output.unlink(missing_ok=True)
        raise RuntimeError(
            f"converted WebP exceeds {max_webp_bytes} bytes ({len(content)}): {output.name}"
        )
    return hashlib.sha256(content).hexdigest()


def resolve_seed(
    client: WikimediaClient, seed: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    requested_titles = [row["titleEn"] for row in seed]
    en_pages = fetch_wikipedia_pages(client, EN_WIKIPEDIA_API, requested_titles, "enwiki-page")

    qids: list[str] = []
    resolved_rows: list[dict[str, Any]] = []
    for row in seed:
        page = en_pages.get(row["titleEn"])
        page_qid = (page or {}).get("pageprops", {}).get("wikibase_item")
        seed_qid = row.get("qid")
        shared_page_qid = row.get("sharedEnwikiPageQid")
        shared_page_title = row.get("sharedEnwikiTitle")
        if not page:
            raise RuntimeError(f"Curated title is not an English Wikipedia page: {row['titleEn']}")
        is_valid_shared_page = bool(
            shared_page_qid
            and shared_page_title
            and page_qid == shared_page_qid
            and page.get("title") == shared_page_title
            and shared_page_qid != seed_qid
        )
        if page.get("title") != row["titleEn"] and not is_valid_shared_page:
            raise RuntimeError(
                f"Curated title is not canonical: {row['titleEn']} -> {page.get('title')}"
            )
        if "disambiguation" in page.get("pageprops", {}):
            raise RuntimeError(f"Curated title is a disambiguation page: {row['titleEn']}")
        if not seed_qid or not re.fullmatch(r"Q\d+", seed_qid):
            raise RuntimeError(f"Curated row has no valid QID: {row['titleEn']}")
        if page_qid != seed_qid and not is_valid_shared_page:
            raise RuntimeError(
                f"Curated QID/title mismatch: {row['titleEn']} has {page_qid}, seed has {seed_qid}"
            )
        qid = seed_qid
        copy = dict(row)
        copy["mandatory"] = bool(
            row["mandatory"]
            or canonical_name(row["nameEn"])
            in {canonical_name(value) for value in ALL_REQUIRED}
            or canonical_name(row["titleEn"])
            in {canonical_name(value) for value in ALL_REQUIRED}
        )
        copy["qid"] = qid
        copy["resolvedTitleEn"] = (page or {}).get("title", row["titleEn"])
        copy["seedQid"] = seed_qid
        if is_valid_shared_page:
            copy["qidResolution"] = "curated-individual-qid-with-substantive-shared-enwiki-source"
            copy["sharedEnwikiPageQid"] = shared_page_qid
            copy["sharedEnwikiTitle"] = shared_page_title
        else:
            copy["qidResolution"] = "curated-seed-confirmed-by-enwiki-pageprops"
        resolved_rows.append(copy)
        qids.append(qid)

    duplicate_qids = [qid for qid, count in Counter(qids).items() if count > 1]
    if duplicate_qids:
        collisions = defaultdict(list)
        for row in resolved_rows:
            if row["qid"] in duplicate_qids:
                collisions[row["qid"]].append(row["titleEn"])
        raise RuntimeError(f"Resolved duplicate Wikidata entities: {dict(collisions)}")
    return resolved_rows, {title: page for title, page in en_pages.items() if page}


def build_research_records(
    client: WikimediaClient,
    rows: list[dict[str, Any]],
    seed_en_pages: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    entities = fetch_wikidata_entities(client, [row["qid"] for row in rows])
    if len(entities) != len(rows):
        missing = sorted({row["qid"] for row in rows} - entities.keys())
        raise RuntimeError(f"Missing Wikidata entities: {missing}")

    canonical_en_titles = [sitelink_title(entities[row["qid"]], "enwiki") for row in rows]
    canonical_en_titles = [title for title in canonical_en_titles if title]
    canonical_en_pages = fetch_wikipedia_pages(
        client, EN_WIKIPEDIA_API, canonical_en_titles, "enwiki-page"
    )
    ko_titles = [sitelink_title(entities[row["qid"]], "kowiki") for row in rows]
    ko_titles = [title for title in ko_titles if title]
    ko_pages = fetch_wikipedia_pages(client, KO_WIKIPEDIA_API, ko_titles, "kowiki-page")

    records: list[dict[str, Any]] = []
    used_slugs: set[str] = set()
    for day_index, row in enumerate(rows, start=1):
        entity = entities[row["qid"]]
        title_en = sitelink_title(entity, "enwiki") or row["resolvedTitleEn"]
        title_ko = sitelink_title(entity, "kowiki")
        en_page = canonical_en_pages.get(title_en) or seed_en_pages.get(row["titleEn"])
        ko_page = ko_pages.get(title_ko) if title_ko else None
        name_en = simplify_whitespace(row.get("nameEn") or label_value(entity, "en") or title_en)
        name_ko = simplify_whitespace(row.get("nameKo") or label_value(entity, "ko") or name_en)
        base_slug = slugify(name_en)
        slug = base_slug
        suffix = 2
        while slug in used_slugs:
            slug = f"{base_slug}-{suffix}"
            suffix += 1
        used_slugs.add(slug)
        aliases_en = set(alias_values(entity, "en"))
        aliases_ko = set(alias_values(entity, "ko"))
        aliases_en.update(row.get("aliasesEn", []))
        aliases_ko.update(row.get("aliasesKo", []))
        if row.get("romanName"):
            aliases_en.add(row["romanName"])
        roman_name = row.get("romanName") or ROMAN_EQUIVALENTS.get(name_en)
        if roman_name:
            aliases_en.add(roman_name)
        if (
            "sirens" in {canonical_name(value) for value in row.get("aliasesEn", [])}
            or "sirens" in row.get("storyTags", [])
            or "required odyssey alias: sirens" in str(row.get("notes", "")).casefold()
        ):
            aliases_en.add("Sirens")
        aliases_en.discard(name_en)
        aliases_ko.discard(name_ko)
        tags = list(dict.fromkeys(row.get("storyTags", [])))
        required_keys = {canonical_name(value) for value in ALL_REQUIRED}
        is_required = bool(
            row["mandatory"]
            or required_keys
            & {
                canonical_name(name_en),
                canonical_name(row["titleEn"]),
                *(canonical_name(value) for value in aliases_en),
            }
        )
        record = {
            "id": slug,
            "slug": slug,
            "dayIndex": day_index,
            "qid": row["qid"],
            "nameKo": name_ko,
            "nameEn": name_en,
            "titleEn": title_en,
            "titleKo": title_ko or None,
            "romanName": roman_name,
            "aliases": sorted(aliases_en | aliases_ko, key=str.casefold),
            "aliasesByLanguage": {
                "ko": sorted(aliases_ko, key=str.casefold),
                "en": sorted(aliases_en, key=str.casefold),
            },
            "category": row["category"],
            "tags": tags,
            "mandatory": is_required,
            "curationNotes": row.get("notes"),
            "wikidataDescription": {
                "ko": description_value(entity, "ko"),
                "en": description_value(entity, "en"),
            },
            "wikipedia": {
                "ko": page_research(ko_page),
                "en": page_research(en_page),
            },
            "wikidataImageFiles": statement_file_names(entity),
            "sourceMetadata": {
                "wikidataUrl": f"https://www.wikidata.org/wiki/{row['qid']}",
                "qidResolution": row["qidResolution"],
                "seedQid": row.get("seedQid"),
                "sharedEnwikiPageQid": row.get("sharedEnwikiPageQid"),
                "sharedEnwikiTitle": row.get("sharedEnwikiTitle"),
                "seedTitleEn": row["titleEn"],
                "instanceOfQids": statement_entity_ids(entity, "P31"),
            },
        }
        records.append(record)
    return records


def check_semantic_scope(
    records: list[dict[str, Any]], class_membership: dict[str, list[str]]
) -> None:
    """Reject title/QID drift, set-index entities, and non-mythological homonyms."""

    errors: list[str] = []
    for record in records:
        source = record["sourceMetadata"]
        instances = set(source.get("instanceOfQids", []))
        matched_classes = class_membership.get(record["qid"], [])
        source["matchedWikidataClasses"] = matched_classes
        shared_page_qid = source.get("sharedEnwikiPageQid")
        shared_page_title = source.get("sharedEnwikiTitle")
        uses_shared_page = bool(shared_page_qid or shared_page_title)
        if uses_shared_page:
            if (
                source.get("qidResolution")
                != "curated-individual-qid-with-substantive-shared-enwiki-source"
                or not re.fullmatch(r"Q\d+", shared_page_qid or "")
                or not shared_page_title
                or shared_page_qid == record["qid"]
            ):
                errors.append(f"{record['id']}: invalid shared English source exception")
        if source.get("seedTitleEn") != record.get("titleEn"):
            errors.append(
                f"{record['id']}: seed/enwiki sitelink mismatch "
                f"({source.get('seedTitleEn')} != {record.get('titleEn')})"
            )
        en_page = record.get("wikipedia", {}).get("en") or {}
        expected_page_title = shared_page_title if uses_shared_page else record.get("titleEn")
        if en_page.get("title") != expected_page_title:
            errors.append(
                f"{record['id']}: English page title does not match its declared source"
            )
        if len(en_page.get("intro", "")) < 80:
            errors.append(f"{record['id']}: English Wikipedia intro is missing or too short")
        if not instances:
            errors.append(f"{record['id']}: Wikidata P31 is empty")
        forbidden_instances = sorted(instances & FORBIDDEN_INSTANCE_QIDS)
        if forbidden_instances:
            errors.append(f"{record['id']}: forbidden set/list/disambiguation P31 {forbidden_instances}")
        description = record.get("wikidataDescription", {}).get("en", "").casefold()
        if any(
            marker in description
            for marker in (
                "set of mythological",
                "various figures in",
                "figures in greek mythology",
                "wikimedia disambiguation",
                "greek painter",
                "ancient greek painter",
            )
        ):
            errors.append(f"{record['id']}: set-index or historical Wikidata description")
        # Argos is a mythological animal rather than an instance of the three person/deity
        # classes.  Other exceptions are accepted only when Wikidata explicitly describes
        # the entity as mythological; this keeps the gate evidence-based and narrow.
        scope_evidence = f"{description} {en_page.get('intro', '').casefold()}"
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
            errors.append(
                f"{record['id']}: lacks mythological class/description/article evidence"
            )
    if errors:
        raise RuntimeError("Semantic roster gate failed:\n- " + "\n- ".join(errors))


def check_required_roster(records: list[dict[str, Any]]) -> None:
    searchable: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        values = [record["nameEn"], record["titleEn"], *record["aliasesByLanguage"]["en"]]
        for value in values:
            searchable[canonical_name(value)].append(record)
    missing = [required for required in ALL_REQUIRED if canonical_name(required) not in searchable]
    if missing:
        raise RuntimeError(f"Curated seed is missing required figures: {missing}")
    story_errors: list[str] = []
    for tag, required_names in REQUIRED_BY_STORY.items():
        for required in required_names:
            matches = searchable[canonical_name(required)]
            if not any(tag in match["tags"] for match in matches):
                story_errors.append(f"{required} lacks {tag}")
    if story_errors:
        raise RuntimeError("Required story tags are missing: " + "; ".join(story_errors))


def attach_images(
    client: WikimediaClient,
    records: list[dict[str, Any]],
    images_dir: Path,
    cwebp: str,
    quality: int,
    max_download_bytes: int,
    max_webp_bytes: int,
    retrieved_at: str,
    used_commons_sha1: set[str] | None = None,
    reusable_licenses: dict[str, dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    images_dir.mkdir(parents=True, exist_ok=True)
    primary_by_id = {record["id"]: image_candidates_for_record(record) for record in records}
    primary_titles = [
        candidate["fileTitle"] for candidates in primary_by_id.values() for candidate in candidates
    ]
    primary_metadata = fetch_commons_metadata(client, primary_titles)
    if used_commons_sha1 is None:
        used_commons_sha1 = set()
    if reusable_licenses is None:
        reusable_licenses = {}
    manifest: list[dict[str, Any]] = []
    stats = Counter()
    failures: list[dict[str, Any]] = []

    for index, record in enumerate(records, start=1):
        options: list[tuple[dict[str, Any], str, str | None, bool]] = []
        for candidate in primary_by_id[record["id"]]:
            info = primary_metadata.get(candidate["fileTitle"].casefold())
            if info and valid_image_info(info):
                options.append((info, candidate["provenance"], None, False))

        errors: list[str] = []
        output = images_dir / f"{record['slug']}.webp"
        duplicate_fallback_options: list[tuple[dict[str, Any], str, str | None, bool]] = []

        def try_options(
            attempts: list[tuple[dict[str, Any], str, str | None, bool]],
            duplicate_stat: str,
            allow_duplicate: bool = False,
        ) -> bool:
            for info, provenance, search_query, related_artwork in attempts:
                sha1 = info.get("sha1", "")
                if sha1 and sha1 in used_commons_sha1 and not allow_duplicate:
                    stats[duplicate_stat] += 1
                    duplicate_fallback_options.append(
                        (
                            info,
                            provenance + ":duplicate-related-fallback",
                            search_query,
                            True,
                        )
                    )
                    continue
                reusable = reusable_licenses.get(record["id"], {})
                file_sha256 = ""
                if (
                    output.is_file()
                    and reusable.get("commonsSha1") == sha1
                    and reusable.get("asset") == output.name
                ):
                    existing = output.read_bytes()
                    existing_sha256 = hashlib.sha256(existing).hexdigest()
                    if (
                        len(existing) >= 16
                        and len(existing) <= max_webp_bytes
                        and existing[:4] == b"RIFF"
                        and existing[8:12] == b"WEBP"
                        and existing_sha256 == reusable.get("fileSha256")
                    ):
                        file_sha256 = existing_sha256
                        stats["reused-existing"] += 1
                if not file_sha256:
                    try:
                        file_sha256 = convert_to_webp(
                            client,
                            info,
                            output,
                            cwebp,
                            quality,
                            max_download_bytes,
                            max_webp_bytes,
                        )
                    except (RuntimeError, ValueError, OSError) as error:
                        errors.append(str(error))
                        stats["download-or-convert-failure"] += 1
                        continue
                if sha1:
                    used_commons_sha1.add(sha1)
                license_row = attribution_record(
                    record,
                    info,
                    provenance,
                    search_query,
                    related_artwork,
                    allow_duplicate,
                    output.name,
                    file_sha256,
                    retrieved_at,
                )
                manifest.append(license_row)
                record["imageAsset"] = output.name
                record["image"] = {
                    "asset": output.name,
                    "filePageUrl": license_row["filePageUrl"],
                    "sourceUrl": license_row["sourceUrl"],
                    "attribution": license_row["attribution"],
                    "licenseShortName": license_row["licenseShortName"],
                    "licenseUrl": license_row["licenseUrl"],
                    "commonsSha1": license_row["commonsSha1"],
                    "selectionProvenance": provenance,
                    "relatedArtworkFallback": related_artwork,
                    "duplicateImageFallback": allow_duplicate,
                }
                stats["fallback-search" if search_query else "primary"] += 1
                if related_artwork:
                    stats["related-artwork-fallback"] += 1
                print(
                    f"[{index:03d}/{len(records)}] {record['nameEn']} -> {output.name} "
                    f"({license_row['licenseShortName']}, {provenance})"
                )
                return True
            return False

        converted = try_options(options, "duplicate-primary-skipped")
        if not converted:
            for query, related_artwork in search_queries(record):
                try:
                    search_results = commons_search(client, query)
                except RuntimeError as error:
                    errors.append(str(error))
                    continue
                search_options = [
                    (info, "commons-search:imageinfo", query, related_artwork)
                    for info in search_results
                ]
                if try_options(search_options, "duplicate-search-skipped"):
                    converted = True
                    break
        if not converted and duplicate_fallback_options:
            unique_duplicate_options = []
            seen_duplicate_keys: set[str] = set()
            for option in duplicate_fallback_options:
                key = option[0].get("sha1") or option[0].get("_fileTitle", "")
                if key in seen_duplicate_keys:
                    continue
                seen_duplicate_keys.add(key)
                unique_duplicate_options.append(option)
            converted = try_options(
                unique_duplicate_options,
                "duplicate-image-fallback",
                allow_duplicate=True,
            )
            if converted:
                stats["duplicate-image-fallback"] += 1
        if not converted:
            failures.append(
                {
                    "id": record["id"],
                    "nameEn": record["nameEn"],
                    "mandatory": record["mandatory"],
                    "errors": errors,
                }
            )
            print(f"[{index:03d}/{len(records)}] no accepted Commons image: {record['nameEn']}")

    return manifest, {"counts": dict(stats), "failures": failures}


def public_roster_item(record: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": record["id"],
        "slug": record["slug"],
        "dayIndex": record["dayIndex"],
        "qid": record["qid"],
        "nameKo": record["nameKo"],
        "nameEn": record["nameEn"],
        "romanName": record["romanName"],
        "aliases": record["aliases"],
        "aliasesByLanguage": record["aliasesByLanguage"],
        "category": record["category"],
        "tags": record["tags"],
        "mandatory": record["mandatory"],
        "wikidataDescription": record["wikidataDescription"],
        "wikipedia": record["wikipedia"],
        "curationNotes": record["curationNotes"],
        "imageAsset": record.get("imageAsset"),
        "image": record.get("image"),
        "contentStatus": "research-only-not-final-app-copy",
        "sourceMetadata": record["sourceMetadata"],
    }


def build_report(
    records: list[dict[str, Any]],
    manifest: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
    image_stats: dict[str, Any],
    images_dir: Path,
    generated_at: str,
) -> str:
    total_bytes = sum((images_dir / row["asset"]).stat().st_size for row in manifest)
    licenses = Counter(row["licenseShortName"] for row in manifest)
    categories = Counter(record["category"] for record in records)
    missing_ko = sum(1 for record in records if not record["wikipedia"].get("ko"))
    missing_en = sum(1 for record in records if not record["wikipedia"].get("en"))
    related = [row["characterId"] for row in manifest if row["relatedArtworkFallback"]]
    failures = image_stats["failures"]
    replacements = image_stats.get("replacements", [])
    lines = [
        "# Wikimedia collection report",
        "",
        f"Generated: `{generated_at}`",
        "",
        "> 이 데이터는 앱 문안 작성을 위한 research cache입니다. Wikipedia intro를 최종 easy/detail 콘텐츠로 간주하지 않습니다.",
        "",
        "## Result",
        "",
        f"- Roster rows: **{len(records)}**",
        f"- Unique dayIndex values: **{len({row['dayIndex'] for row in records})}** (`1...{len(records)}`)",
        f"- Downloaded WebP images: **{len(manifest)}**",
        f"- Total WebP size: **{total_bytes:,} bytes** ({total_bytes / 1024 / 1024:.2f} MiB)",
        f"- Wikidata SPARQL candidates retained: **{len(candidates)}**",
        f"- Missing Korean Wikipedia pages: **{missing_ko}**",
        f"- Missing English Wikipedia pages: **{missing_en}**",
        f"- Related-artwork fallback images: **{len(related)}**",
        f"- Curated-person substitutions caused by image availability: **{len(replacements)}**",
        f"- Missing/failed images: **{len(failures)}**",
        "",
        "## Image selection",
        "",
    ]
    for name, count in sorted(image_stats["counts"].items()):
        lines.append(f"- {name}: {count}")
    lines.extend(["", "## License families", ""])
    for name, count in sorted(licenses.items()):
        lines.append(f"- {name}: {count}")
    lines.extend(["", "## Categories", ""])
    for name, count in sorted(categories.items()):
        lines.append(f"- {name}: {count}")
    lines.extend(["", "## Fallback/missing details", ""])
    lines.append("- Related artwork: " + (", ".join(related) if related else "none"))
    if replacements:
        for replacement in replacements:
            lines.append(
                "- Replaced "
                f"`{replacement['replacedId']}` with `{replacement['replacementId']}` "
                f"({replacement['replacementQid']}, {replacement['candidateSitelinks']} sitelinks)"
            )
    else:
        lines.append("- Curated-person substitutions: none (image availability never changes the roster)")
    if failures:
        for failure in failures:
            lines.append(
                f"- Missing `{failure['id']}` ({failure['nameEn']}, mandatory={failure['mandatory']})"
            )
    else:
        lines.append("- Missing images: none")
    lines.extend(
        [
            "",
            "## Source policy",
            "",
            "Only official Wikidata, English/Korean Wikipedia, and Wikimedia Commons APIs were queried. Every request used a descriptive User-Agent, cached GET responses, bounded retries, and an inter-request delay. Wikipedia page-image queries set `pilicense=free`; every selected Commons file was then independently checked through `imageinfo` + `extmetadata`. Image availability never substitutes a curated person; related/duplicate scene fallbacks are explicitly tagged.",
            "",
            "The validator result is appended by `tools/validate_content.py --write-report`.",
            "",
        ]
    )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    repository = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--seed",
        type=Path,
        default=repository / "tools/data/curated_roster_seed.json",
    )
    parser.add_argument("--target-count", type=int, default=365)
    parser.add_argument("--cache-dir", type=Path, default=repository / "tools/.cache/wikimedia")
    parser.add_argument("--shared-dir", type=Path, default=repository / "shared")
    parser.add_argument("--user-agent", default=DEFAULT_USER_AGENT)
    parser.add_argument("--request-interval", type=float, default=0.2)
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--refresh-cache", action="store_true")
    parser.add_argument("--candidate-limit", type=int, default=1200)
    parser.add_argument("--quality", type=int, default=78)
    parser.add_argument("--max-download-bytes", type=int, default=20_000_000)
    parser.add_argument("--max-webp-bytes", type=int, default=2_500_000)
    parser.add_argument("--cwebp", default=shutil.which("cwebp"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.cwebp:
        raise SystemExit("cwebp is required (install libwebp and retry)")
    if not 0 <= args.quality <= 100:
        raise SystemExit("--quality must be between 0 and 100")
    seed = load_seed(args.seed, args.target_count)
    generated_at = iso_now()
    client = WikimediaClient(
        args.cache_dir,
        user_agent=args.user_agent,
        min_interval_seconds=args.request_interval,
        retries=args.retries,
        refresh=args.refresh_cache,
    )

    research_dir = args.shared_dir / "research"
    content_dir = args.shared_dir / "content"
    images_dir = args.shared_dir / "app-assets" / "images"
    candidates = query_wikidata_candidates(client, args.candidate_limit)
    rows, seed_en_pages = resolve_seed(client, seed)
    records = build_research_records(client, rows, seed_en_pages)
    class_membership = query_seed_class_membership(client, [record["qid"] for record in records])
    check_semantic_scope(records, class_membership)
    check_required_roster(records)
    previous_manifest_path = content_dir / "image_licenses.json"
    reusable_licenses: dict[str, dict[str, Any]] = {}
    if previous_manifest_path.is_file():
        try:
            previous_manifest = json.loads(previous_manifest_path.read_text(encoding="utf-8"))
            reusable_licenses = {
                row["characterId"]: row
                for row in previous_manifest.get("images", [])
                if row.get("characterId")
            }
        except (OSError, json.JSONDecodeError):
            reusable_licenses = {}
    manifest, image_stats = attach_images(
        client,
        records,
        images_dir,
        args.cwebp,
        args.quality,
        args.max_download_bytes,
        args.max_webp_bytes,
        generated_at,
        reusable_licenses=reusable_licenses,
    )
    expected_assets = {row["asset"] for row in manifest}
    stale_assets = [path for path in images_dir.glob("*.webp") if path.name not in expected_assets]
    for stale_asset in stale_assets:
        stale_asset.unlink()
    image_stats["counts"]["stale-assets-removed"] = len(stale_assets)

    curated_output = {
        "schemaVersion": 1,
        "generatedAt": generated_at,
        "contentStatus": "curated-research-roster",
        "targetCount": args.target_count,
        "selectionPolicy": {
            "mandatoryFirst": True,
            "preferIndividuals": True,
            "excludeModernCopyrightCharacters": True,
            "wikidataCandidateClasses": list(WIKIDATA_CLASSES),
            "candidateOrdering": "descending sitelink count, then QID",
            "imageFailurePolicy": (
                "retain curated person; use clearly tagged related artwork or a "
                "duplicate scene only after unique direct/search candidates fail"
            ),
        },
        "sourcePolicy": SOURCE_POLICY,
        "characters": rows,
    }
    raw_output = {
        "schemaVersion": 1,
        "generatedAt": generated_at,
        "contentStatus": "research-only-not-final-app-copy",
        "contentLicenseNotice": "See shared/content/LICENSES.md; preserve page URLs and revision metadata when adapting extracts.",
        "sourcePolicy": SOURCE_POLICY,
        "wikidataCandidateQuery": {
            "classes": list(WIKIDATA_CLASSES),
            "order": "wikibase:sitelinks DESC",
            "results": candidates,
        },
        "wikidataSeedClassMembership": class_membership,
        "characters": records,
    }
    roster_output = {
        "schemaVersion": 1,
        "generatedAt": generated_at,
        "contentStatus": "research-only-not-final-app-copy",
        "count": len(records),
        "characters": [public_roster_item(record) for record in records],
    }
    manifest_output = {
        "schemaVersion": 1,
        "generatedAt": generated_at,
        "acceptedLicensePolicy": ["Public Domain", "CC0", "CC BY", "CC BY-SA"],
        "conversion": {
            "tool": "cwebp",
            "quality": args.quality,
            "targetWidthPixels": 960,
            "maxDownloadBytes": args.max_download_bytes,
            "maxWebpBytes": args.max_webp_bytes,
        },
        "count": len(manifest),
        "images": manifest,
    }
    assignments_output = {
        "schemaVersion": 1,
        "generatedAt": generated_at,
        "calendar": "non-leap-year day-of-year",
        "count": len(records),
        "assignments": [
            {"dayIndex": record["dayIndex"], "characterId": record["id"]}
            for record in records
        ],
    }

    write_json(research_dir / "curated_characters.json", curated_output)
    write_json(research_dir / "wikimedia_raw.json", raw_output)
    write_json(content_dir / "roster.json", roster_output)
    write_json(content_dir / "image_licenses.json", manifest_output)
    write_json(content_dir / "daily_assignments.json", assignments_output)
    report = build_report(records, manifest, candidates, image_stats, images_dir, generated_at)
    (content_dir / "collection_report.md").write_text(report, encoding="utf-8")

    if len(manifest) != len(records):
        print(
            f"Collection incomplete: {len(records) - len(manifest)} characters lack accepted images",
            file=sys.stderr,
        )
        return 2
    print(f"Collected {len(records)} figures and {len(manifest)} licensed WebP images")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
