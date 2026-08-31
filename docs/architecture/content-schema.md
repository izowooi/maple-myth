# Content schema

## Canonical artifact

최종 app content는 `shared/app-assets/content/myth_figures.json`이다. Android와 iOS가 이 폴더를 각각 asset/resource root로 직접 package하므로 platform별 복사본을 만들지 않는다. Research extract와 편집 중간 산출물은 `shared/research/`, `shared/content/`에 두어 최종 원고와 구분한다.

최상위 object는 다음 계약을 따른다.

```json
{
  "version": 1,
  "count": 365,
  "figures": []
}
```

## Figure field

| Field | 의미 |
|---|---|
| `id`, `slug` | 안정적이고 file-safe한 unique key |
| `dayIndex` | 평년의 `1...365`, 중복 없음 |
| `nameKo`, `nameEn`, `romanName` | 표시 이름과 로마식 대응 이름 |
| `category` | `deity`, `hero`, `mortal`, `monster`, `animal`, `spirit` |
| `oneLine` | card에 보이는 한 줄 hook |
| `simpleDescription` | 초등학생이 읽을 수 있는 쉬운 설명 |
| `detailedDescription` | 관계·사건·이본 맥락을 담은 성인용 설명 |
| `imageAsset`, `imageAltKo` | `images/` 아래 bundled image 파일명과 한국어 대체 설명 |
| `aliases`, `tags` | 검색용 별칭과 `trojan-war`, `odyssey` 등 story tag |
| `sourceUrl`, `sourceUrls`, `wikidataId` | 인물 사실 확인 source |
| `imageSourceUrl` | Wikimedia Commons file page 또는 AI provider 생성 화면 |
| `imageSourceType`, `imageGenerator` | `wikimedia`/`generated` 구분과 생성 model 표시 |
| `imageAttribution` | creator/credit을 포함한 attribution |
| `imageLicense`, `imageLicenseUrl` | 재배포 license 또는 AI 생성물 이용 조건과 link |
| `imageModification` | 원본 변환 또는 AI 생성 model·크기 고지 |
| `imageSha256` | bundle image 무결성 hash |

App decoder는 현재 UI에 필요한 field를 읽고, provenance field는 JSON에 그대로 보존한다.

## 분리된 artifact

- `shared/content/roster.json`: 365명 선정과 identity/source metadata
- `shared/content/daily_assignments.json`: `dayIndex` 1...365와 인물의 1:1 mapping
- `shared/content/image_licenses.json`: file page, original URL, creator, license, attribution, 변환 metadata, hash
- `shared/content/drafts/part-*.json`: 검수 대상인 한국어 원고
- `shared/app-assets/content/myth_figures.json`: app이 읽는 generated canonical catalog
- `shared/app-assets/images/*.webp`: Android/iOS가 공유하는 365개 image

## Invariant

- `id`, `slug`, `dayIndex`, Wikidata QID는 모두 unique하다.
- `dayIndex` 집합은 `1...365`와 정확히 같다.
- 쉬운 설명과 상세 설명은 비어 있지 않으며 같은 문장의 단순 복사가 아니다.
- 모든 `imageAsset`은 실제 WebP와 연결되고 SHA-256이 manifest와 일치한다.
- Wikimedia image는 허용된 재배포 license, attribution, HTTPS source를 갖는다.
- AI 생성 image는 `sourceType: generated`, provider/model, prompt hash, negative prompt hash, seed, 생성 parameter, HTTPS source·rights link를 갖는다.
- `image_licenses.json`의 `conversion`은 `tool: "cwebp"`, 정수 `quality`(`0...100`), 정수 `targetWidthPixels`(`1...8192`)를 반드시 갖는다.
- 모든 figure는 source type에 맞는 사람이 읽을 수 있는 `imageModification` 고지를 갖는다.
- 한 인물이 여러 전승을 가질 때 단정 대신 “전승에 따라”라고 차이를 설명한다.

`python3 scripts/build_app_content.py`는 위 중간 산출물을 결합하고 길이·중복·source·license·image 계약을 검사한 뒤 canonical catalog를 생성한다.
