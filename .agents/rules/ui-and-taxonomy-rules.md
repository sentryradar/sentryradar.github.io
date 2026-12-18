# SENTRYRADAR UI, Layout, and Content Taxonomy Rules

Apply these standards consistently across `sentryradar.github.io`, `macro`, `ai-news`, and any future tabs:

## 1. Branch & Release Workflow
- Always create feature branches (`feat/*`, `fix/*`, `docs/*`, `chore/*`) off `develop` and open Pull Requests targeting `develop`.
- Verify all changes on the local preview server (`http://127.0.0.1:4173/`) before merging `develop -> main`.

## 2. Unified Header, Page Transitions & Hero Graphic Standard
- **2-Row Header**: Top row has `SENTRYRADAR` logo (left) + theme switch (right); second row directly underneath has `거시경제 | AI 산업` (`.header-subnav`). Keep `운영 원칙` in footer only, not top navigation.
- **Page Transitions**: Enable `@view-transition { navigation: auto; }` with smooth crossfade/slide and JS fallback for older browsers.
- **PC (`> 860px`)**: Use a full-stage background canvas (`.hero-globe-bg`, `width: min(1240px, 100%)`, `height: 100%`, `z-index: 0`, `opacity: 0.72`) inside `.hero-stage--home`, aligned vertically with the hero stage (`radius = min(height * 0.46, width * 0.22, 195)`, `cx = width * 0.75`, `cy = height * 0.50`).
- **Mobile (`<= 860px`)**: Place the background graphic strictly **below** the hero title and `.lead` text (`opacity: 0.48`) so hero text remains 100% legible without dot overlap.

## 3. Unified Layout, Container Width & Pill Buttons
- PC container max width: `--max-w: 1200px`.
- Unified pill button sizing across all tabs:
  - Standard `.pill`: `font-size: 0.88rem; padding: 0.48rem 0.92rem;`
  - Compact `.pill--sm`: `font-size: 0.82rem; padding: 0.36rem 0.72rem;`
- On briefing tabs (`macro`, `ai-news`, and future briefing tabs), place the full-width search bar (`.archive-search-row`, `width: 100%`) directly between the filter pills and the first card.
- Disable mobile pinch-zoom and horizontal drag on market charts (`touch-action: pan-y;` + `handleScroll: false`, `handleScale: false`).

## 4. Terminology & Copy
- Use **"브리핑"** instead of "아카이브" in headings, descriptions, and UI copy.
- Use **"—"** (em dash) instead of "미집계" when consensus forecast is unavailable.
- Use **"제공"** instead of "기준" for market data provider attribution.

## 5. Content, Source & Tag Taxonomy Rules
- **Official vs News Badge**: Every briefing card must display `공식` or `뉴스` between the country/company badge and the topic tag.
- **Macro Bilingual Titles**: Official releases use Korean titles only; non-official foreign-language news displays Korean translated title on top and original headline directly below.
- **AI Industry Tag Dictionary (`ai-news/data/topic_tags.json`)**: Never combine tags with `/` (e.g., use `"인프라"`, `"AI 규제"`). Normalize incoming tags against `topic_tags.json` and auto-register valid new single tags.
- **AI Industry Summary Length**: PC cards must contain 2–5 lines of summary (`120–520` chars) + 1-line takeaway.
- **Nvidia Scope**: In `ai-news`, include Nvidia AI models, software, and AI platform news only; exclude chip/GPU/semiconductor hardware news (reserved for future Semiconductor tab).
