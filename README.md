# sentryradar.github.io

**SentryRadar** 메인 허브 저장소(`https://sentryradar.github.io/`)입니다. Jekyll이나 Node 빌드 없이 정적 HTML/CSS/JS로 즉시 배포됩니다.

## 3단계 업로드 체크리스트 (GitHub 웹 UI)

1. `sentryradar` 조직(Organization)에 공개 저장소 `sentryradar.github.io`를 생성합니다.
2. **Add file → Upload files**에서 이 폴더 안의 모든 파일과 하위 폴더(`index.html`, `about.html`, `privacy.html`, `robots.txt`, `sitemap.xml`, `assets/`)를 드래그 앤 드롭하여 `main` 브랜치에 커밋합니다.
3. **Settings → Pages → Build and deployment**에서 Source를 `Deploy from a branch`, 브랜치를 `main` / `/ (root)`로 지정하고 **Save**를 누릅니다.

## 공개 전 확인 사항

- `about.html`, `privacy.html`의 `[contact-email]`을 실제 사용할 이메일 주소(또는 저장소 이슈 안내)로 교체하세요.
- Google AdSense 승인 후 `ads.txt`를 루트에 추가하고, 본문 하단/목록 하단 `.ad-slot`에 `is-active` 클래스를 추가한 뒤 주석 안의 `<ins>` 코드를 활성화하세요.
- `sitemap.xml`에는 허브 페이지, `macro` 샘플, AI 논문 3편의 URL이 모두 등록되어 있습니다.
