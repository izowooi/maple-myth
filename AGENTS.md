# Repository AGENTS.md

이 문서는 오늘의 신화 repository 전체에 적용되는 작업 지침이다(Layer 2).
상위 지침은 `../AGENTS.md`(L1, `/Users/izowooi/git/AGENTS.md`)를 따르고, 하위 폴더에 `AGENTS.md`가 있으면 그 지침을 우선한다.

## 저장소 목적

Wikimedia Commons 등 자유 라이선스 자료를 앱에 로컬 bundling해, 날짜별로 매핑된 365명의 신화 인물을 Android와 iOS에서 제공하는 offline-first 멀티플랫폼 앱 저장소다.
공통 콘텐츠·출처·검증 pipeline을 공유하고 각 native 앱은 독립적으로 구현한다.

## 구조

- `android/`: Jetpack Compose 기반 Android 앱과 unit·instrumentation test를 관리한다.
- `ios/`: SwiftUI 기반 iOS 앱과 unit·UI test, Xcode project·shared scheme을 관리한다.
- `shared/`: canonical roster, 원고, 연구 metadata, 라이선스 manifest, app-ready JSON·WebP와 branding asset을 관리한다.
- `tools/`: Wikimedia research collector와 content invariant validator를 관리한다.
- `scripts/`: 검토된 source artifact를 shipping JSON으로 만드는 build script를 관리한다.
- `docs/`: `docs/index.md`를 canonical 진입점으로 사용하는 제품·architecture·content·platform·quality·security 문서를 관리한다.

## 공통 작업 원칙

- `android/`와 `ios/`의 구현 및 runtime dependency는 각각 독립적으로 관리한다.
- 공통 계약은 `shared/`의 JSON schema, 날짜 배정, image asset, source·license metadata와 root content pipeline에 둔다.
- Platform source 안에 shipping JSON이나 365개 image를 복제하거나 직접 수정하지 않는다.
- `shared/app-assets/content/myth_figures.json`은 generated artifact다. `shared/content/`의 roster·원고·license source를 수정한 뒤 root build script로 다시 생성한다.
- 공통 코드 추출은 Android와 iOS 양쪽에 실제 사용 사례가 생긴 뒤 검토한다.
- Runtime content는 bundled asset에서 읽으며 Firebase, CDN 또는 다른 network API에 의존시키지 않는다.
- 구현을 변경하면 `docs/index.md`의 문서 동기화 표에 따라 관련 leaf 문서를 같은 변경에서 갱신한다.

## 작업 전 확인

1. 작업 대상 하위 폴더의 `AGENTS.md`를 먼저 확인한다.
2. 작업 대상 하위 폴더의 `README.md`와 Gradle 또는 Xcode 설정을 확인한다.
3. `docs/index.md`와 변경 영역의 leaf 문서를 확인한다.
4. 공통 데이터 변경이면 `docs/architecture/content-schema.md`와 `docs/content/sourcing-and-attribution.md`를 확인한다.
5. `shared/` 또는 bundle wiring 변경이면 Android와 iOS 양쪽 영향과 기존 test를 확인한다.

## 공통 명령어

검토된 roster·원고·license metadata에서 shipping JSON을 생성한다.

```bash
python3 scripts/build_app_content.py
```

Roster, 날짜, image, source, attribution, license invariant를 검사한다.

```bash
python3 tools/validate_content.py
```

검증 결과를 collection report에도 기록해야 할 때만 다음 명령을 사용한다.

```bash
python3 tools/validate_content.py --write-report
```

Wikimedia 자료의 명시적인 전체 재수집 작업에서만 collector를 실행한다.
Collector는 network와 `cwebp`를 요구하며 `shared/research/`, `shared/content/`, `shared/app-assets/images/`를 다시 쓰고 generated manifest에 없는 stale WebP를 삭제한다.
실행 전 해당 경로의 기존 변경을 확인하고, 실행 후 source·image diff를 검토한 뒤 builder와 validator를 연속 실행한다.

```bash
python3 -m pip install -r tools/requirements.txt
command -v cwebp
python3 tools/collect_content.py
python3 scripts/build_app_content.py
python3 tools/validate_content.py
```

## 검증 기준

- `shared/content/`, `shared/research/`, image 또는 build script를 수정하면 content builder와 validator를 모두 실행한다.
- Source roster의 `id`, `slug`, `qid`, `dayIndex`와 shipping catalog의 `id`, `slug`, `wikidataId`, `dayIndex`가 각각 unique하며 `dayIndex`가 `1...365`를 완전히 덮는지 확인한다.
- 모든 image file이 manifest와 일치하고 source, attribution, 허용 license, SHA-256 및 변환 고지가 완전한지 확인한다.
- `shared/app-assets/` 또는 platform bundle wiring을 수정하면 Android와 iOS의 package에 같은 shipping JSON과 365개 image가 포함되는지 각각 확인한다.
- 특정 platform만 수정했다면 해당 L4 문서의 test·build gate를 수행한다.
- 공통 schema나 runtime 동작을 수정했다면 두 platform의 parser·date resolver 관련 test를 수행한다.
- 새 CI/CD pipeline을 추가하면 content validation과 Android/iOS build·test 중 적용되는 gate를 문서화한다.
- Device 또는 호환 simulator runtime이 없어 runtime test를 실행하지 못했다면 source compile 성공과 runtime 미검증을 구분해 기록한다.

## 루트 설정 변경 기준

다음 영역은 repository 전체에 영향을 줄 수 있으므로 수정 전 Android, iOS, generated artifact와 license 영향을 확인한다.

- `.gitignore`: Firebase config, signing artifact, local build output 보호 규칙
- `shared/content/`: roster, 날짜 배정, 원고, image license와 collection report
- `shared/research/`: research-only Wikimedia metadata와 curated character source
- `shared/app-assets/`: 두 앱이 직접 package하는 shipping JSON과 image
- `tools/`: content 수집·검증 규약과 Python dependency
- `scripts/`: shipping content 생성 규약
- `docs/index.md`: canonical 문서 topology와 동기화 규칙
- Android Gradle·iOS Xcode의 `shared/app-assets/` bundle wiring

Schema field를 추가·변경할 때는 generator, validator, 두 platform model/parser, test와 관련 문서를 한 변경에서 맞춘다.

## 새 서브 프로젝트 추가 기준

새 서브 프로젝트를 추가할 때는 다음을 확인한다.

1. 기존 폴더와 목적이 겹치지 않는가
2. lowercase 기반 naming convention과 현재 root topology가 유지되는가
3. 공통 content 계약과 bundle wiring이 필요한가
4. 독립 README와 하위 `AGENTS.md`가 필요한가
5. runtime dependency와 source code가 기존 platform에 불필요하게 결합되지 않는가
6. 실행·test·build 방법과 `docs/index.md` 갱신 범위가 명확한가

정형 workspace manifest는 현재 없으므로 새 project를 임의의 root workspace에 등록하지 않는다.

## 주의사항

- 365명 roster, 날짜 매핑, 원고, image와 license manifest의 행을 독립적으로 바꾸지 않는다.
- Wikipedia extract는 research 자료이며 shipping 원고로 그대로 복사하지 않는다.
- 인물의 direct image가 없을 때는 관련 고전 작품 fallback을 명시하고, 같은 image를 재사용하면 duplicate fallback provenance를 남긴다.
- 허용 license와 Commons source를 확인할 수 없는 image는 bundle에 추가하지 않는다.
- `android/app/google-services.json`과 `ios/maplemyth/GoogleService-Info.plist`는 local ignored config다. 내용이나 identifier를 문서·log·fixture에 옮기지 않는다.
- Firebase가 없어도 clean clone build와 앱의 offline content 기능이 동작해야 한다.
- Production signing, Play Console 제출, App Store 제출 절차는 현재 정의되지 않았다. 별도 사용자 지시와 검증된 절차 없이 실행하거나 추정해 추가하지 않는다.
