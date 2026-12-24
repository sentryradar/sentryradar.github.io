# SentryRadar 정시 크론 디스패처 (Cloudflare Worker + GitHub App)

GitHub Actions 무료 `schedule` 트리거의 4~7시간 지연 및 드롭 문제를 해결하기 위해, Cloudflare Workers 무료 Cron Trigger로 정시에 `workflow_dispatch` API를 호출하는 독립 Worker다.

- 외부 npm 패키지 0개(Web Crypto RS256 서명 내장).
- PKCS#1(`BEGIN RSA PRIVATE KEY`) 및 PKCS#8(`BEGIN PRIVATE KEY`) PEM 형식을 모두 자동 처리하므로 `openssl` 변환이 필요 없다.
- 기존 방문자 카운터 Worker(`../worker/`)와 분리되어 있으며, 같은 개인 Cloudflare 무료 계정에서 그대로 운영할 수 있다.

## 크론 매핑
| Cron (UTC) | 실행 대상 | 워크플로우 |
| :--- | :--- | :--- |
| `17 * * * *` | `sentryradar/frontier-ai` | `auto-draft-ai-news.yml` (`ref: main`) |
| `37 * * * *` | `sentryradar/macro` | `auto-draft-macro.yml` (`ref: main`) |

---

## 1회 초기 설정 절차 (약 3분)

### 1단계. GitHub App 생성 및 Private Key 발급
1. GitHub 우측 상단 프로필 → `Settings` → `Developer settings` → `GitHub Apps` → `New GitHub App`.
2. 입력 항목:
   - **GitHub App name:** `sentryradar-cron-dispatcher` (중복 시 숫자 추가)
   - **Homepage URL:** `https://sentryradar.github.io`
   - **Webhook:** `Active` 체크 해제
   - **Repository permissions:** `Actions` → `Read and write` (다른 권한은 설정하지 않음)
   - **Where can this GitHub App be installed?:** `Only on this account`
3. `Create GitHub App` 클릭 후 생성된 페이지에서 **`App ID`** 숫자를 메모한다.
4. 페이지 하단 `Private keys` → `Generate a private key`를 클릭해 `.pem` 파일을 내려받는다.

### 2단계. 대상 저장소 2곳에만 App 설치
1. 같은 App 설정 페이지 왼쪽 메뉴 `Install App` 클릭 → 본인 계정(`sentryradar`) 옆 `Install`.
2. `Only select repositories` 선택 → **`frontier-ai`** 와 **`macro`** 두 저장소만 고르고 `Install` 클릭.
3. 설치 직후 브라우저 주소창 끝의 숫자(`.../installations/12345678`)가 **`Installation ID`** 다.

### 3단계. 기존 개인 Cloudflare 계정에 Worker 생성 및 시크릿 등록
1. Cloudflare Dashboard → `Workers & Pages` → `Create` → `Create Worker` → 이름 `sentryradar-cron-dispatcher` → `Deploy`.
2. `Edit code`를 열고 이 폴더의 `index.js` 전체 코드를 붙여 넣은 뒤 `Deploy` 클릭.
3. Worker의 `Settings` → `Variables and Secrets`에서 아래 3개를 모두 **Secret**으로 등록한다.
   - `GH_APP_ID`: 1단계에서 메모한 숫자
   - `GH_APP_INSTALLATION_ID`: 2단계 주소창 끝의 숫자
   - `GH_APP_PRIVATE_KEY`: 내려받은 `.pem` 파일 전체 텍스트 (첫 줄 `-----BEGIN ...-----`부터 마지막 줄 `-----END ...-----`까지)
4. Worker의 `Settings` → `Trigger Events` (또는 `Triggers`) → `Cron Triggers`에서 아래 2개를 추가한다.
   - `17 * * * *`
   - `37 * * * *`

*(로컬 PC는 설정 완료 후 꺼 두거나 포맷해도 무방하다. 키가 Cloudflare 서버 Secret에 저장되므로 Cloudflare와 GitHub 서버끼리만 통신한다.)*

---

## 동작 확인
1. **헬스체크:** 브라우저에서 `https://<worker-subdomain>.workers.dev/health` 접속 시 `{"ok":true,...}` 응답 확인.
2. **정시 실행 확인:** 다음 매시 17분(`frontier-ai`) 및 37분(`macro`) 이후 GitHub Actions 탭에서 이벤트가 `workflow_dispatch`로 표시되며 정상 실행되는지 확인.
3. 기존 GitHub Actions `schedule`은 백업으로 유지되며, 두 워크플로우 모두 `concurrency` 그룹(`cancel-in-progress: false`)이 걸려 있어 중복 충돌 없이 동작한다.
