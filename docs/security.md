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

## Commit 전 gate

1. stage 대상 file을 명시적으로 확인한다.
2. `.gitignore`에 secret pattern이 있는지 확인한다.
3. `git diff --staged`에서 token, key, password, private URL, unintended binary를 검사한다.
4. Firebase config와 signing artifact가 `git ls-files`에 없는지 확인한다.
5. 공개 저장소에 허용되지 않은 personal/IDE metadata가 없는지 확인한다.
