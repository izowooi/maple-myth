# Wikimedia content collector

이 도구는 오늘의 신화 앱을 위한 **research-only** roster와 자유 라이선스 이미지를 만듭니다. Wikipedia intro는 앱의 최종 `easy/detail` 문안이 아닙니다.

```bash
python3 -m pip install -r tools/requirements.txt
python3 tools/collect_content.py
python3 tools/validate_content.py --write-report
```

수집기는 다음 공식 endpoint만 사용합니다.

- Wikidata Query Service: 지정 class 후보를 sitelink 수로 정렬
- Wikidata Action API: QID, label, alias, description, sitelink, P18
- English/Korean Wikipedia Action API: intro, page URL, revision, `pilicense=free` page image
- Wikimedia Commons Action API: `imageinfo`와 `extmetadata`, 자유 라이선스 fallback search

모든 API GET은 `tools/.cache/wikimedia/`에 캐시되며, descriptive User-Agent, 재시도, timeout, 요청 간격을 적용합니다. 이미지는 Commons가 반환한 `upload.wikimedia.org` URL에서만 내려받고 20 MB download/2.5 MB output 제한 후 `cwebp -q 78`로 최대 약 960 px 폭의 WebP를 `shared/app-assets/images/`에 생성합니다. 캐시를 갱신할 때만 `--refresh-cache`를 사용하세요.

Curated 인물은 이미지가 없다는 이유로 다른 인물로 교체하지 않습니다. direct P18/page image가 없으면 해당 인물의 Wikipedia article image, Commons 검색 결과, 같은 cycle의 고전 장면 순서로 찾고 이를 `relatedArtworkFallback`으로 표시합니다. 같은 장면을 피할 수 없을 때만 마지막 단계에서 `duplicateImageFallback`을 명시합니다.
