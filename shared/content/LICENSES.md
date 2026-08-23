# 콘텐츠와 이미지 라이선스

`shared/research/`와 `roster.json`의 Wikipedia intro는 최종 앱 문안이 아닌 조사 자료입니다. English/Korean Wikipedia 텍스트를 각 페이지의 URL·revision 정보와 함께 보존하며, 재사용 시 [Wikipedia 저작권 안내](https://en.wikipedia.org/wiki/Wikipedia:Copyrights)에 따른 CC BY-SA 조건과 attribution을 지켜야 합니다. Wikidata의 구조화 데이터는 [CC0](https://www.wikidata.org/wiki/Wikidata:Copyright)입니다.

`shared/app-assets/images/*.webp`는 Wikimedia Commons 원본을 최대 약 960 px 폭의 WebP로 변환한 것입니다. 각 파일의 정확한 creator, credit, attribution, Commons file page, 원본 URL, SHA-1, 변환 파일 SHA-256, license 이름과 URL은 `image_licenses.json`에 있습니다. 수집기는 Public Domain/CC0/CC BY/CC BY-SA만 허용하고 NC/ND/All Rights Reserved 자료는 거부합니다. Commons `extmetadata`가 `LicenseShortName=Public domain`, `Copyrighted=False`, 유효한 file page를 제공하지만 `LicenseUrl`만 비운 경우에는 canonical [Public Domain Mark](https://creativecommons.org/publicdomain/mark/1.0/) URL을 기록하고 `licenseUrlSource`로 그 결정을 표시합니다. 기존 `http` license URL은 같은 host/path의 `https` URL로 정규화합니다. 앱이나 배포물에서는 해당 manifest의 attribution과 license link를 노출하거나 함께 제공해야 합니다.

일부 필수 인물은 본인만의 초상 대신 해당 서사 장면을 묘사한 고전 작품을 사용할 수 있습니다. 이런 경우 `relatedArtworkFallback: true`, 검색어와 provenance가 manifest에 명시됩니다.
