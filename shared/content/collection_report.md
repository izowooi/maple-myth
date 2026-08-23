# Wikimedia collection report

Generated: `2026-08-23T05:58:32Z`

> 이 데이터는 앱 문안 작성을 위한 research cache입니다. Wikipedia intro를 최종 easy/detail 콘텐츠로 간주하지 않습니다.

## Result

- Roster rows: **365**
- Unique dayIndex values: **365** (`1...365`)
- Downloaded WebP images: **365**
- Total WebP size: **54,185,540 bytes** (51.68 MiB)
- Wikidata SPARQL candidates retained: **2017**
- Missing Korean Wikipedia pages: **59**
- Missing English Wikipedia pages: **0**
- Related-artwork fallback images: **14**
- Curated-person substitutions caused by image availability: **0**
- Missing/failed images: **0**

## Image selection

- download-or-convert-failure: 9
- duplicate-image-fallback: 11
- duplicate-primary-skipped: 21
- duplicate-search-skipped: 25
- fallback-search: 46
- primary: 319
- related-artwork-fallback: 14
- reused-existing: 310
- stale-assets-removed: 34

## License families

- CC BY 2.0: 5
- CC BY 2.5: 22
- CC BY 3.0: 5
- CC BY 4.0: 2
- CC BY-SA 2.0: 10
- CC BY-SA 2.5: 3
- CC BY-SA 3.0: 23
- CC BY-SA 4.0: 30
- CC0: 12
- Public domain: 253

## Categories

- animal: 1
- deity: 105
- hero: 93
- monster: 27
- mortal: 137
- spirit: 2

## Fallback/missing details

- Related artwork: perses, antenor, eumaeus, megapenthes, electryon, pittheus, cocalus, tyro, pheres, amythaon, erginus-the-argonaut, iphitus-of-oechalia, ialmenus, labdacus
- Curated-person substitutions: none (image availability never changes the roster)
- Missing images: none

## Source policy

Only official Wikidata, English/Korean Wikipedia, and Wikimedia Commons APIs were queried. Every request used a descriptive User-Agent, cached GET responses, bounded retries, and an inter-request delay. Wikipedia page-image queries set `pilicense=free`; every selected Commons file was then independently checked through `imageinfo` + `extmetadata`. Image availability never substitutes a curated person; related/duplicate scene fallbacks are explicitly tagged.

The validator result is appended by `tools/validate_content.py --write-report`.

<!-- validator-result:begin -->

## Validator

- Result: **PASS**
- Checked at: `2026-08-23T08:22:42Z`
- Roster/day/image rows: **365 / 365 / 365**
- Unique QIDs: **365**
- Verified image bytes: **54,185,540** (51.68 MiB)
- Related-artwork fallbacks: **14**
- Explicit duplicate-scene fallbacks: **11**
- All count, identity, required-roster, story-tag, WebP, source, attribution, and license checks passed.

<!-- validator-result:end -->
