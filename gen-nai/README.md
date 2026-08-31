# NovelAI V5 image tool

이 도구는 오늘의 신화 365개 삽화를 `NovelAI Diffusion V5 Full`로 생성하기 위한 prompt plan과 resume ledger를 관리한다. Secret은 ignored `gen-nai/.env.local`의 `PERSISTENT_API_TOKEN`만 읽으며 출력하거나 다른 파일에 기록하지 않는다.

공식 API는 모든 generation request가 human action으로 시작되어야 하며 excessive-load automation을 금지한다. 따라서 이 도구는 의도적으로 batch loop를 제공하지 않고, `canary`와 `generate-one` 한 번당 `n_samples=1` API request 하나만 보낸다.

```bash
python3 gen-nai/nai_images.py auth-check
python3 gen-nai/nai_images.py plan
python3 gen-nai/nai_images.py canary --id zeus --human-action 'GENERATE zeus'
python3 gen-nai/nai_images.py promote-one --id zeus --source canary
python3 gen-nai/nai_images.py generate-one --id hera --human-action 'GENERATE hera'
python3 gen-nai/nai_images.py reconcile-one --id hera
python3 gen-nai/nai_images.py report
```

`report`는 같은 내용을 `gen-nai/generation-report.json`에도 저장해 현재 generated/promoted/failed/pending ID와 관측 cost 기준 잔액 부족 예상치를 다음 실행에 남긴다.

프로세스가 generation response를 받은 직후 중단되어 ledger가 `requesting`/`failed`인데 WebP가 남은 경우 `reconcile-one`으로 hash·dimensions·frozen plan을 검사해 `generated` 상태와 sidecar를 복구한다. Artifact가 없으면 중복 과금 위험 때문에 자동 retry하지 않는다.

## Local queue UI

각 NovelAI request를 실제 사람의 button click으로 시작하려면 localhost queue를 사용한다. `--port 0`은 사용 가능한 random port를 고르고 terminal에 URL을 출력한다.

```bash
python3 gen-nai/nai_queue_server.py --port 0
```

UI는 `127.0.0.1`에만 bind되고 exact `127.0.0.1:<port>` Host, process-local CSRF token, thread lock과 root별 OS file lock을 검증한다. `Generate exactly one` click 한 번은 현재 next ID의 `n_samples=1` request 하나만 보낸다. 결과 preview를 확인한 뒤 `Promote`를 눌러 builder와 validator까지 통과해야 다음 ID의 Generate button이 활성화된다. Failed/requesting/promotion_failed 상태는 자동으로 건너뛰거나 retry하지 않는다.

생성 전 `gen-nai/briefs/part-*.json` 365개 visual brief가 모두 있어야 한다. `plan`은 model·parameter·prompt·negative prompt·seed를 `gen-nai/prompts.json`에 동결한다. Charged 결과에는 자동 retry를 하지 않으며, 요청 전 `requesting` 상태를 `gen-nai/progress.json`에 원자적으로 기록한다.

기본 생성 설정은 앱 hero crop에 맞춘 `1024×1024`, 23 steps, guidance 7, `k_euler_ancestral`, `karras`, WebP다. V5 standard quality tag와 사용자가 제공한 10개 prompt의 안전한 medium·composition·lighting 요소만 사용한다. 제공 prompt에 artist tag는 없으므로 artist 이름을 임의로 추가하지 않는다.

공식 근거:

- API: <https://image.novelai.net/docs/index.html>
- V5 model: <https://docs.novelai.net/en/image/models/>
- V5 quality tags: <https://docs.novelai.net/en/image/qualitytags/>
- Terms: <https://novelai.net/terms>
