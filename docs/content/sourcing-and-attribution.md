# 자료 수집과 attribution

## Source 원칙

- Identity와 관계의 structured fact는 Wikidata를 우선한다.
- 설명 연구는 Korean/English Wikipedia intro와 고전 신화의 널리 합의된 사실을 사용한다.
- 최종 `easy`/`detail`은 그대로 복사한 extract가 아니라 source를 바탕으로 새로 쓴 한국어 문장이다.
- 서로 다른 전승은 하나를 임의로 정답 처리하지 않고 차이를 명시한다.

## Image 원칙

대표 image는 Wikimedia Commons에서 수집한다. MediaWiki `pageimages`는 free image만 요청하고, `imageinfo`의 extended metadata를 별도로 저장한다. 검증된 365개 WebP는 `shared/app-assets/images/`에 두어 두 platform에 같이 bundle한다.

허용 대상은 Public Domain, CC0, CC BY, CC BY-SA처럼 app binary 안에서 재배포할 수 있고 attribution 의무를 이행할 수 있는 file이다. License가 없거나 모호한 image는 사용하지 않는다.

각 image record에 다음을 보존한다.

- Commons file page와 original/thumbnail URL
- creator, credit 또는 지정 attribution
- `LicenseShortName`, license URL, usage terms
- source file SHA-1과 bundled file SHA-256
- 연결된 인물 ID와 local filename
- top-level `conversion`: `tool: "cwebp"`, 정수 `quality`(`0...100`), 정수 `targetWidthPixels`(`1...8192`)

Build script는 top-level conversion metadata를 검증한 뒤 모든 shipping figure에 사람이 읽을 수 있는 `imageModification`을 생성한다. 현재 고지는 “오늘의 신화에서 Wikimedia Commons 원본을 필요 시 최대 960 px 폭으로 축소하고 cwebp 품질 78로 WebP 재인코딩했습니다.”이다. 앱의 출처 화면은 이 고지와 함께 원작자·license·link를 보여 준다. Network link가 열리지 않아도 본문과 image 열람에는 영향이 없다.

## 자동 검증

Collector는 respectful User-Agent, cache, retry와 request 간격을 사용한다. Validator는 conversion metadata의 필수 key·타입·범위와 365개 image의 존재·format·non-zero size·허용 license·attribution·source URL을 모두 검사하고 하나라도 실패하면 non-zero로 종료한다.

공식 API 기준은 MediaWiki PageImages, Imageinfo/CommonsMetadata와 Wikidata Query Service 문서를 따른다.

현재 manifest의 license 분포는 Public Domain 253개, CC0 12개, CC BY 34개, CC BY-SA 66개다. 직접 초상을 찾지 못한 14개는 관련 고전 장면임을 manifest에 명시했고, 그중 같은 장면을 공유하는 11개는 duplicate fallback으로 별도 표시했다.
