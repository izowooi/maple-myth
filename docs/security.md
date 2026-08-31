# Security

## Repository에 넣지 않는 파일

- `.env`, `.env.*` 실제 값
- `google-services.json`
- `GoogleService-Info.plist`
- `*.key`, `*.pem`, `*.p8`, `*.p12`, `*.cer`, `*.mobileprovision`
- keystore와 signing credential
- IDE user state와 local build property

Sample file은 실제 identifier/key를 제거한 명시적 template만 허용한다.

## Firebase bootstrap

- Firebase config가 bundle/build에 주입된 경우에만 초기화한다.
- Preview, unit/UI test, clean clone에서 config가 없어도 crash하지 않는다.
- Messaging opt-in은 OS notification permission과 app 설정을 모두 존중한다.
- 설정 끄기는 topic 구독 해제가 성공했을 때만 완료한다. 실패하면 기존 활성 상태를 유지해 실제 server 상태와 UI가 어긋나지 않게 한다.
- Android는 FCM 25.1의 `onRegistered()` callback에서 DataStore opt-in을 다시 확인한 뒤에만 topic을 복원한다.
- FCM token, Firebase Installation ID, APNs token은 log·문서·별도 backend로 전송하지 않는다.
- Content 읽기와 날짜 선택은 Firebase 장애나 network 상태와 무관하게 동작한다.

## NovelAI image generation

- Persistent token은 ignored `gen-nai/.env.local`의 `PERSISTENT_API_TOKEN`으로만 제공한다.
- Tool output, prompt plan, progress ledger, image metadata, source manifest와 error log에는 token·Authorization header를 기록하지 않는다.
- `auth-check`는 account identifier를 출력하지 않고 token validity, model ID, subscription 상태와 Anlas 합계만 출력한다.
- Generation 전에 `requesting` checkpoint를 원자적으로 기록하고, 결과가 불명확한 request를 자동 retry하지 않는다.
- 공식 API의 human-action 요구에 따라 figure ID와 일치하는 `--human-action 'GENERATE <id>'`를 요구하고, `canary`/`generate-one` 한 번당 `n_samples=1` request 하나만 허용하며 unattended batch loop를 제공하지 않는다.
- Local queue UI는 numeric loopback `127.0.0.1`에만 bind하고 exact loopback Host, process-local CSRF token, no-store/CSP header, exact next-ID allowlist와 nonblocking thread/OS file lock을 적용한다.
- UI는 API/auth exception 원문, request header와 token을 HTML 또는 access log에 노출하지 않으며, generated preview를 promote하기 전에는 다음 generation을 차단한다. Corrupt request record와 stale generated file은 fail-closed 처리한다.

## Commit 전 gate

1. stage 대상 file을 명시적으로 확인한다.
2. `.gitignore`에 secret pattern이 있는지 확인한다.
3. `git diff --staged`에서 token, key, password, private URL, unintended binary를 검사한다.
4. Firebase config와 signing artifact가 `git ls-files`에 없는지 확인한다.
5. 공개 저장소에 허용되지 않은 personal/IDE metadata가 없는지 확인한다.
