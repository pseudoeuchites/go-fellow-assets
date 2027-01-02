# Go Fellow 홍보 자동화 규칙서 (PROMO_RULES.md)

> 최종 갱신: 2027-01-01 — **홍보 도구 `바둑 만화경`(4컷 만화) 전면 폐기(사활 + 프로의 다음 한 수 전용), 홍보글 마크다운 `**` 절대 금지 & 탈-AI(Anti-Slop) 사람 말투 의무화**, BMC 링크 엄격 분리, `해설집/` 주문·제작·발송완료 5일 보관 흐름, 웹 독자 투표 1회 클릭 잠금, 배포 완료 자산(`links.html`, `custom-review.html`, `patreon_issue_NN_card.jpg`, `bmc_shop_cover.jpg`), 전 페이지 스폰서 배너 옵션 ③ 반영.

## 1. 기본 원칙
- **브랜드 표기**: 본문·캡션·자막은 `Go Fellow`로 통일 (`돌벗`은 로고 이미지 외 텍스트 노출 금지, 글로벌 SEO 태그라인: **`Daily Go · Baduk · Weiqi journal`**).
- **폴더 원칙 (홍보는 날짜별 전용 폴더)**: 모든 홍보 산출물(영상·이미지·캐러셀 포함)은 호수 폴더 안이 아니라 저장소 최상위의 별도 홍보 폴더 **`promo/YYYY-MM-DD/`**에 날짜별로 보관한다. (`샘플/` 안에는 절대 넣지 않는다.)
  - 경로: `promo/YYYY-MM-DD/` (예: `promo/2027-01-01/`)
  - 원본 호수 폴더(`샘플/서브스택/데일리-제N호/`, 실제 발행 호수 폴더 등)는 **읽기 전용 소스**로만 사용하고 수정·이동하지 않는다.
- **담당 (2026-12-31 확정 · 2027-01-01 갱신)**: **앤티그래비티**가 `promo/YYYY-MM-DD/` 폴더 **전체 생성**(`reel_YYYY-MM-DD_issueNN_tsumego.mp4` / `nextmove.mp4`, `card_static.png`, `pdf_teaser_2p.png`, `patreon_issue_NN_card.jpg`, `READY_TO_POST.md`, `MUSE_PROMPT.md`, `check_log.txt`)·`links.json` 갱신·Substack 원클릭 복붙 전용 HTML(`substack-paste-issue-NN-en.html`) 생성을 전담한다. **`마케팅팀장`(메타 뮤즈 맥 앱: IG·Threads·Gmail 직접 연동 + Mac Chrome 로그인)**은 **웹/코드·Git 본체 파일 쓰기 권한 없음(읽기 전용)** — ① 영문 Substack 새 글 에디터에 `substack-paste-issue-NN-en.html` 복붙 + 웹 에디션 배너 `Add link` + 네이티브 `+ Poll`(선택지 35자 이하) 1개 추가 + `Preview` 5대 링크 확인 후 **`Draft(초안)` 저장**(임의 `Publish` 금지, 최종 `Publish`는 에디터 확인 후 클릭) ② `promo/YYYY-MM-DD/` 완성 파일·카피를 읽어 **8개 채널 업로드 준비/실행**을 담당한다. **국문 블로그는 에디터(사용자)가 직접 올리며 뮤즈에게 국문 블로그 지시를 하지 않는다.** *(예외: 오직 `해설집/` 주문·제작·발송완료 폴더 정리만 허용.)* Reddit·OGS·X 새 계정은 초반 며칠 마지막 게시 버튼만 사용자가 누른다.
- **8개 채널 체제 유지 (2026-12-28 확정)**: 3채널로 축소하지 않고 **8개 채널 그대로 유지**한다 — Substack · Patreon · Reddit · OGS · Instagram · Threads · X · Discord (+ Gmail 발송).
- **작업 경계**: 원고 원본(`01_facts.md`~`03_review.md`, `issue-*.html`, `substack-*.md`) 수정 금지. `git add .`·자동 푸시·외부 자동 발송 금지.
- **노출 금지 항목 & 탈-AI(Anti-Slop) 홍보글 철칙 (2027-01-01 확정)**:
  - **마크다운 `**`(별표 두 개) 절대 금지**: IG·Threads·X·Reddit·OGS·Discord·Substack Notes·Patreon·Gmail 모든 실제 게시 본문에 `**`가 단 1개도 들어가면 안 된다(`tools/preflight_issue_qa.py` 자동 차단).
  - **AI티(AI slop) 문체 절대 금지**: em-dash(`—`) 남발, 불릿 포인트 홍보 템플릿(`- Featured Game: ...`), `"designed as a crisp 5-minute morning brief"`, `"zero logins required"`, `"Official launch day:"`, `"Subscribe now!"`, `"Check out my newsletter!"`, 과도한 이모지·감탄사 전부 금지. **실제 바둑 동호인이 커뮤니티에 직접 쓴 것처럼 짧고 담백한 사람 평서문**(국면·사활 수읽기 얘기 중심)으로만 작성한다.
  - 내부 경로(`tools/...`), 편집 메모, 사활 원본 SGF 파일명·ID, 한국식 급수 병기 금지.
- **공식 문의·스폰서·푸터 이메일**: **`editor@thegofellow.com`** (내부적으로 `editor.gofellow@gmail.com` 수신함으로 전달; 구 개인 메일 사용 금지).
- **홍보 도구 `바둑 만화경`(4컷 만화) 전면 폐기 & 릴스 규칙 통일 (2027-01-01 확정 — `AGENTS.md`·`GO_FELLOW_GUIDE.md`·본 문서 3문서 일치)**:
  - 영미권 바둑 커뮤니티(`r/baduk` 등)에서 AI 생성 만화 홍보가 `AI slop`으로 강한 반발을 유발하므로, **SNS·릴스·커뮤니티 홍보 도구로 `바둑 만화경`(4컷 만화 JPG·만화 릴스·만화 캐러셀·AI 일러스트) 활용을 전면 폐기**한다.
  - **일간 자동 릴스(`promo/`)는 오직 `오늘의 사활` + `프로의 다음 한 수(Next Move)` 2종 전용(AI 승률 낭독 금지)**으로만 제작한다(명국·월간지 특집 릴스만 별도 수동 기획 예외). 복기 승부처는 정지 비교 PNG + 인터랙티브 복기판 딥링크로만 배포한다.

## 2. 공식 채널 및 UTM 규격
- 기본 URL:
  - Substack: `https://gofellow.substack.com`
  - GitHub Pages: `https://thegofellow.com/`
  - **고정 바이오 링크 허브 (`links.html`, 배포 완료)**: `https://thegofellow.com/links.html` (`links.json` 매일 자동 동기화) — ① 오늘의 무료 일간지 ② 오늘의 복기판 ③ 오늘의 사활판 ④ `나만의 기보 해설집 만들기`(`30수 단위 정밀 분석 / 친절한 해설 / 인터랙티브 바둑판 제공` → `custom-review.html`) ⑤ `Buy Me a Coffee`(`지속 가능한 Go Fellow를 위해 후원하기` → 후원 홈 전용 `https://www.buymeacoffee.com/editorgofellow`). 모든 채널의 `link in bio`는 이 페이지 하나로 통일한다.
  - **프로의 다음 한 수 · 사활 · 복기판 영문 짧은 직행 주소 (`nextmove/`, `tsumego/`, `review/index.html`) — 대문 링크 금지 철칙 (2027-01-02 확정)**:
    - **프로의 다음 한 수·사활·복기 승부처를 홍보 자료로 쓸 때는 절대 대문(`https://thegofellow.com/`)을 걸지 말고, 반드시 사용자가 방금 본 문제를 바로 눌러 풀 수 있는 해당 인터랙티브 바둑판으로 직행하는 링크를 건다!** (대문으로 보내면 문제를 풀려는 흐름이 끊겨 유입·전환 효과가 0이 된다.)
    - 매 호 발행 시 3개 짧은 고정 리다이렉트를 최신 보드로 동기화한다(`?utm_source=...`·`&move=N` 쿼리 자동 보존, `lang` 미지정 시 영문 `lang=en` 기본 연결):
      - 프로의 다음 한 수 홍보 → **`https://thegofellow.com/nextmove/?utm_source=...`** (`nextmove/index.html`)
      - 사활 문제 홍보 → **`https://thegofellow.com/tsumego/?utm_source=...`** (`tsumego/index.html`)
      - 복기 승부처 홍보 → **`https://thegofellow.com/review/?utm_source=...`** (`review/index.html`)
    - *(클릭 링크를 본문에 못 넣는 Instagram Reels만 `links.html` 바이오 허브 경유 예외 — 이 경우에도 `links.json` 최상단에 당일 사활판/다음 한 수 보드가 바로 보이게 유지한다.)*
  - **BMC 링크 엄격 분리 (2027-01-01 확정)**:
    - **후원 홈 전용** (`links.html` Card 05 & 일간지 웹 `.bmc-support-bar`): `https://www.buymeacoffee.com/editorgofellow` (`Stripe Express` 한국 정산 연결 완료)
    - **맞춤 기보 해설집 Shop 직접 결제 전용** (`custom-review.html` CTA): `https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5` — 일반 CTA 버튼 `$10` 미표기, `custom-review.html` 내 단일 **`$10 Launch Price`** 스펙 배지로만 가격 표기, **`12쪽`/`12-page`·범용 `AI` 표기 금지**(`KataGo` + 자연스러운 편집 문구), **`0–48h delivery`** 무제한 접수(폭주 시에만 신규 주문 버튼 `Pause` 또는 `$15+` 인상). Shop 접수 규격 **`19×19 SGF · even or handicap up to 9 stones`** + 3항목 안내(① Color/ID ② Rank (optional) ③ Buyer name). 보조 접수 이메일 `editor@thegofellow.com`.
  - **맞춤 기보 해설집 주문 워크플로우 (`해설집/`, 2027-01-01 확정)**: `해설집/주문/`(에디터가 결제 확인된 SGF 배치) → `해설집/제작/<수령이메일>/GoFellow_Review_<바둑ID>.pdf`(앤티그래비티가 **Modal T4 + `go-commentary-master` + `build_review_pdf.py`**로 생성; 고객 QR 인터랙티브 보드는 별도 웹 폴더 `custom-boards/`에 호스팅) → 에디터 확인 후 지시 시 **뮤즈가 Gmail 발송(`To:` = 폴더명) + 구글 시트 `🟢 발송완료` 표기 + `해설집/발송완료/` 이동 + 이동 후 5일 경과 폴더 휴지통 삭제**. *(웹/코드·Git 본체 파일은 여전히 뮤즈 쓰기 금지·읽기 전용 유지 — 오직 `해설집/` 폴더 정리만 예외 허용!)*
- 영문 보드 링크는 반드시 `?lang=en` 포함 (승부처 직행 시 `&move=N` 추가).
- **GA4 (`G-2G2YHFNX1R`) ↔ Search Console 연결 & 이벤트 데이터 보관 `14개월` 완료 (2027-01-01)**. `2027-01-02`부터 `READY_TO_POST.md` 및 모든 홍보 스크립트의 `thegofellow.com` 링크에는 아래 **채널별 UTM 꼬리표**를 빠짐없이 자동 부착한다(누락 시 GA4에서 `(direct)`로 섞임):
  - **Reddit (`u/Editor_GoFellow`)**: `?utm_source=reddit&utm_medium=community`
  - **Discord (Go Magic)**: `?utm_source=discord&utm_medium=community&utm_campaign=gomagic`
  - **Discord (BenKyo)**: `?utm_source=discord&utm_medium=community&utm_campaign=benkyo`
  - **Discord (OSR)**: `?utm_source=discord&utm_medium=community&utm_campaign=osr`
  - **Threads (`editor.gofellow`)**: `?utm_source=threads&utm_medium=social`
  - **X (`@EditorGoFellow`)**: `?utm_source=x&utm_medium=social`
  - **Instagram (`editor.gofellow`)**: `?utm_source=instagram&utm_medium=social`
  - **OGS (`editorgofellow`)**: `?utm_source=ogs&utm_medium=community`
  - **Substack 웹 배너**: `?utm_source=substack&utm_medium=web_banner`
  - **Substack Notes**: `?utm_source=substack&utm_medium=notes`
  - *(기존 쿼리 파라미터 `?lang=en` 등이 있으면 `&utm_source=...`로 연결. UI/화면 개선 시 `github.com/anthropics/skills`의 `Frontend Design` 가이드의 의도적 타이포·고급 재질감·Anti-Slop 원칙 참고.)*

## 3. 옵션 B 매일 릴스 규격 (9:16 세로형 · `v3.1` 한지 수묵, `ffmpeg`+Python, `remotion` 제외 — 사활 & 프로의 다음 한 수 전용)
- **생성 스택 (`v3.1` 확정, 2027-01-02 개정)**: **`remotion` 제외** — **`brew install ffmpeg` + Python(`tools/build_promo_reel.py` [월·수 사활] + `tools/build_nextmove_reel.py` [화·목 프로의 다음 한 수 5지선다 비교], 구축 완료) + 기존 `KaTrain` WAV 돌소리 + 간결한 자막/보이스오버** 사용(2019 인텔 아이맥 최적화). **4컷 만화 릴스·만화 캐러셀·성우 만화 릴스는 전면 폐기.**
- **비주얼 톤 (`v3.1` Warm Hanji Sumi-e)**: 배경 `#F2ECE0` · 카드 `#FBF8F1` · 먹선 `#171614` · 차콜 `#4A4945` · 회색 `#76746E` · 헤어라인 `#D5CEBE` · 단일 인주색 `#A83226`(함정/오답 배지 전용). 마스트헤드 `mix-blend-mode: multiply; filter: brightness(1.04) contrast(1.05);` 적용. **하단 워터마크 금지**, 하단 중앙 Hero 자막(`lower-third`).
- **규칙**: 일간 자동 릴스(`promo/`)는 **오직 `오늘의 사활` + `프로의 다음 한 수(Next Move)` 2종 전용**(4컷 만화 홍보 폐기, AI 승률 낭독 금지), 명국·월간지 특집 릴스만 별도 수동 기획 예외.
- **공통 규칙**:
  - 음원은 `assets/sounds/`의 KaTrain 무손실 WAV(`stone1~5.wav`, `capturing.wav`) + 간결한 영문 보이스오버/자막 사용. **보이스오버 포함 릴스 제작 시에는 반드시 좌표 없는 영문 대본을 발행인에게 먼저 제시해 단일 MP3/WAV 음성 추출물을 요청·수령한 뒤 `silencedetect`로 구간 분할·믹싱한다.**
  - **좌표 낭독 금지 (2026-12-28 유지)**: 릴스 영상은 `Q18`, `S15` 같은 좌표를 읽지 않고 원리·이야기로만 푼다. (정적 PDF·월간지는 `AGENTS.md`의 표기 3단 우선순위대로 좌표 허용.)
  - **사활 라이선스 분리 (2026-12-29 확정)**: 무료 일간지·릴스 사활은 비상업(NC) 표시 구분 없이 사용 가능(`Go Game Guru 420` 등 해설 포함 SGF 활용 가능). 유료 월간 매거진(Amazon KDP·Patreon)은 기존대로 상업 안전(MIT·퍼블릭 도메인·CC BY)만 엄격히 분리 사용.
  - 렌더링 오류·싱크 밀림 발생 시 수정하느라 시간 쓰지 말고 즉시 중단, 해당 날짜는 정지 PNG(`fallback_static.png`)로 대체 보고.
- **주 5회 `2-2-1` 요일 편성표 (`v3.1`, 평일 월~금, 2027-01-02 확정)**:
  - **월·수 (주 2회)**: `오늘의 사활` (`reel_YYYY-MM-DD_issueNN_tsumego.mp4`, `tools/build_promo_reel.py`, 검증된 외부 SGF 원본 분기만 사용, 임의 연장 금지) — ① 문제 국면 + 카운트다운 → ② 흔한 함정수 착수(인주색 `#A83226` 배지) → ③ 클린 리셋 → ④ 정답 수순 전체 재생(먹색 `#171614` 배지 + 2초 정지) → ⑤ 한지 클로징 CTA
  - **화·목 (주 2회)**: `프로의 다음 한 수(Next Move)` 5지 선다 비교 (`reel_YYYY-MM-DD_issueNN_nextmove.mp4`, `tools/build_nextmove_reel.py`, 보드와 동일한 `A/B/C/D/E` 5개 보기) — ① Hook(원 없는 빨간 `A–E` + 3-2-1 카운트다운) → ② 오답 4개 → 정답 6수 순차 재생(수순 진행 시 `A–E` 숨김 + KaTrain 돌소리 믹싱) → ③ 5개 최종 순위 CTA 카드(`Play all 5 lines free at thegofellow.com — Link in bio`)
  - **금 (주 1회)**: `〈어떻게 될까?〉` (`What If?`, 그 주 `r/baduk`·OGS·디스코드 커뮤니티 실전 국면 질문 베스트 1건 심층 해설, 평일 중 수시 답변본도 `whatif-archive.json` 누적 + 금요일 일간지 공식 연재 + 금요일 `r/baduk` 정지 비교 PNG 투입)

## 4. `promo/YYYY-MM-DD/` 필수 출력 파일 목록
앤티그래비티는 발행본 조립 완료 직후 아래 파일을 `promo/YYYY-MM-DD/`(그 날짜 폴더)에 일괄 생성한다(카피 `READY_TO_POST.md`·`MUSE_PROMPT.md`·검수 `check_log.txt` 포함). **`마케팅팀장`(메타 뮤즈)은 웹/코드·Git 본체 쓰기 권한 없이 이 폴더를 읽기 전용으로만 읽어** 8개 채널 업로드 준비/실행을 담당한다. *(예외: 오직 `해설집/` 폴더 정리만 허용.)*
1. `READY_TO_POST.md` & `MUSE_PROMPT.md` — 채널별 영문 본문·캡션·해시태그·UTM 링크 통합본 (**마크다운 `**` 0건, AI 홍보체 0건, 실제 바둑 동호인이 쓴 담백한 사람 말투, 4컷 만화 언급·첨부 0건**)
2. `reel_YYYY-MM-DD_issueNN_tsumego.mp4` 또는 `reel_YYYY-MM-DD_issueNN_nextmove.mp4` (또는 `_quiz.mp4`) — **날짜·호수·유형 명시 당일 릴스** (`reel_today.mp4` 및 `*_comic*.mp4` 사용 금지)
3. `board_YYYY-MM-DD_issueNN_nextmove.png` / `card_static.png` — **Reddit(`r/baduk`) · Discord(Go Magic·BenKyo·OSR) · OGS 전용 정지 바둑판 PNG** (실제 바둑판 승부처 비교 PNG 또는 사활/다음 한 수 `A–E` 정지 바둑판 PNG — 4컷 만화 금지, 9:16 릴스 MP4는 Instagram·Threads·X 전용)
4. `pdf_teaser_2p.png` — **맞춤 기보 해설집 샘플 2쪽 티저** (배포 완료 샘플에서 발췌, `12쪽`/`12-page`·범용 `AI` 금지, `KataGo` + 자연스러운 편집 문구 사용)
5. `patreon_issue_NN_card.jpg` — **Patreon 시각 요약 카드** (100% 자체 에셋 기반, 언론사 보도사진 제외)
6. `check_log.txt` — 자동 1차 검수 결과 (`돌벗` 텍스트 0건, `**` 0건, AI slop 표현 0건, 4컷 만화 홍보 첨부 0건, 내부 경로 0건, SGF ID 0건, `?lang=en`·UTM 정상 여부, `12쪽`/`12-page`·범용 `AI` 0건, BMC 후원 홈 vs Shop 직접 결제 URL 분리 정상 여부, `custom-review.html` 단일 `$10 Launch Price` 배지 정상 여부)
7. `links.json` — 매일 자동 갱신(오늘의 무료 일간지·오늘의 복기판·오늘의 사활판·`나만의 기보 해설집 만들기`→`custom-review.html`·`Buy Me a Coffee` 후원 홈). **`links.html`은 배포 완료 고정 템플릿**이며 매일 `links.json`만 자동 갱신한다.
- *(공용 Shop 커버 자산: 영문 `bmc_shop_cover.jpg` 제작·배포 완료.)*

## 5. 채널별 톤 & 요일 투입 기준
- **Instagram (`editor.gofellow`) + Threads (`editor.gofellow`)**: 매일 사활 또는 프로의 다음 한 수 릴스 1건 (`마케팅팀장` 뮤즈가 승인 후 직접 업로드). 4컷 만화·캐러셀 업로드 금지. 짧고 담백한 사람 말투 1~2줄(`**` 금지) + 해시태그 5개(`#baduk #weiqi #gogame #tsumego #gofellow`).
- **Substack (`gofellow.substack.com`)**: 평일(월~금, 토·일 휴간; 월요일은 금·토·일 주말 소식 1.2~1.5배 확장판) 풀 본문 발행 + Notes 1건(당일 핵심 대국 승부처 또는 사활 한 줄 — 4컷 만화 금지, `**` 금지). 구독 안내 문구는 국문 `평일(월~금) 아침 5분` / 영문 `Every weekday (Mon–Fri)` 통일. 테마 고정값: 배경 `#F2ECE0` · 강조 `#A83226` · 폰트 `Lora`. 최상단 고정 인트로 `"세계 바둑 소식을 5분 남짓한 시간으로 만나보세요. 대국 해설과 사활 풀이도 당신을 기다립니다."`(영문 1:1 대응) 및 공용 수묵 웹 에디션 배너(`assets/banners/web_edition_banner_en/ko.jpg`, 책 이모지 금지, 배너 아래 독립 텍스트 링크 병기 + `Add link` 수동 연결).
- **X (`@EditorGoFellow`)**: 평일 1~2트윗 (담백한 바둑 얘기 1~2줄 + 사활/다음 한 수 릴스 또는 승부처 바둑판 PNG + UTM 링크, `**` 금지).
- **채널별 미디어 규격 고정 (2027-01-02 확정)**: **9:16 릴스 MP4 (`reel_YYYY-MM-DD_issueNN_*.mp4`)** = **Instagram · Threads · X 전용** / **정지 바둑판 PNG (`board_YYYY-MM-DD_issueNN_*.png` 또는 `card_static.png`, 홍보 크롬 없는 깔끔한 바둑판)** = **Reddit(`r/baduk`) · Discord(Go Magic·BenKyo·OSR) · OGS 전용** (Reddit·Discord에는 9:16 릴스 영상 업로드 금지).
- **Reddit (`u/Editor_GoFellow`, `r/baduk`)**: 화요일(빅매치 승부처 또는 프로의 다음 한 수 정지 바둑판 PNG + 복기판/보드 링크는 댓글 1줄), 금요일(오늘의 사활 정지 바둑판 PNG + 풀이 링크는 댓글 1줄). **9:16 릴스 영상·4컷 만화·AI 일러스트 절대 업로드 금지! 광고 톤 최대한 배제(제목·본문에 뉴스레터·구독·사이트 홍보 문구·`**`·em-dash(`—`)·불릿 홍보문 금지, 순수 바둑 수읽기 공유 톤만 유지).**
  - **`r/baduk` 제재 방어 원칙 (2026-12-28 확정)**: 스팸 밴 방지를 위해 **일반 바둑 글 댓글 선행 + 홍보 링크는 본문이 아니라 댓글 1줄 절제**.
- **OGS (`editorgofellow`, `forums.online-go.com`)**: 수요일 1건 (정지 바둑판 PNG + 무료 턴제 사활판 + 좌표 없는 한 줄 힌트).
- **Discord (`editor.gofellow`)**: 화요일(복기판/프로의 다음 한 수 **정지 바둑판 PNG** + 1줄 링크), 수요일(사활판 **정지 바둑판 PNG** + 1줄 링크) — 9:16 릴스 영상 대신 정지 PNG만 사용, 각 서버 지정 채널 규정 준수.
- **Gmail (발신: 당분간 `editor.gofellow@gmail.com` 유지 — `Send mail as` 및 `FRESH15` 해제는 2027-01-14 이후 / 공식 수신·표기: `editor@thegofellow.com`)**: 목요일 주 1회 3~5통 발송 (구독자 1,000명 전은 유튜버·AGA 클럽·Substack 상호추천·`세계바둑(baduk.life)` 등 비영어권 바둑 DB 제작자 정식 영문권 교류/상호 링크 협업 중심, 이후 바둑 업체 스폰서 영업). *(※ `baduk.life` 등 외부 DB 사이트는 무단 크롤링·스크래핑 절대 금지, 1차 확인·UI 벤치마킹·정식 협업 제안용으로만 활용.)*
- **Patreon (`GoFellow`)**: 월 1회 월간지 PDF 업로드 (연동된 IG·X 자동 노출). 게시물에는 반드시 자체 에셋 기반 시각 요약 카드(`patreon_issue_NN_card.jpg`, 언론사 보도사진 제외)를 첨부한다.
- **루트·SEO·폼 보안 원칙 (2026-12-31 확정 · 2027-01-01 갱신)**: `index.html` = 최신호 영문 일간지 1면(매 호 동기화), `links.html` = 배포 완료 SNS 바이오 허브, `robots.txt`/`sitemap.xml`은 매 호 갱신한다. 비공개 구글 폼(`https://docs.google.com/forms/d/e/1FAIpQLSdimhEhJxOc0mgTI6WVIh7lAOGLFOki4jZgOBSPes_VZRI01g/viewform`) 링크는 공개 웹(`custom-review.html`)에 절대 노출하지 않고 **Buy Me a Coffee 결제 완료 화면(`Confirmation message`)에서만 비공개 안내**(`창을 닫지 말고 반드시 링크 클릭` 굵은 긴급 SGF 업로드 경고 포함)하며, Google Form에는 국·영문 **스팸/정크 메일함 확인 안내(`editor.gofellow@gmail.com` 발송)**를 포함한다. 접수 시 BMC 결제 내역과 1:1 대조한다.

## 2027-01-01 확정 영구 운영 규칙
- **BMC 링크 엄격 분리**: 후원 홈 `https://www.buymeacoffee.com/editorgofellow`는 후원 바·바이오 허브 05번에만, Shop 직접 결제 `https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5`는 맞춤 기보 해설집 결제 CTA에만 사용한다.
- **맞춤 해설집 주문 폴더 운영**: `해설집/주문/`(에디터가 결제 확인된 SGF 배치) → `해설집/제작/<수령이메일>/GoFellow_Review_<바둑ID>.pdf`(앤티그래비티가 Modal T4 + `go-commentary-master` + `build_review_pdf.py`로 PDF 생성; 고객 QR 복기판 HTML은 별도 웹 폴더 `custom-boards/`에 호스팅) → 에디터 확인 후 지시 시 **뮤즈가 Gmail 발송(`To:` = 폴더명) + 구글 시트 `🟢 발송완료` 표기 + `해설집/발송완료/` 이동(이동 후 5일 경과 폴더 휴지통 삭제)**. *(※ 단, 웹/코드·Git 저장소 본체 파일은 여전히 뮤즈 쓰기 금지·읽기 전용 유지 — 오직 `해설집/` 주문·제작·발송완료 폴더 정리만 예외 허용!)*
- **카피 & 배너 통일**: `12쪽`/`12-page`·범용 `AI` 표기 금지(`KataGo` + 자연 문구), 일반 CTA 버튼 `$10` 미표기(`custom-review.html` 단일 `$10 Launch Price` 스펙 배지 유지), 외부 스폰서 3자리 반응형 규격 통일(**일간지·복기판: `1200×250` 원본 / `600×125` 표시, 복기판은 좌측 바둑판 조작 바 아래 · 사활판: `600×500` 원본 / `300×250` 표시, 우측 패널 하단 · `links.html`/`custom-review.html` 광고 0개 · 텍스트 플레이스홀더 `min-height` 완화 & 실이미지 삽입 시 `.has-banner` 전용 클래스 적용**), 전 페이지 스폰서 배너 **옵션 ③** 적용(`SPONSOR · Go Fellow와 함께할 바둑 파트너를 기다립니다 · 제휴 문의 →` / `SPONSOR · Partner with Go Fellow to reach global Go players · Inquire →`), 일간지 웹 Section 02 직하단 독립 `Buy Me a Coffee` 후원 바(`.bmc-support-bar`)·클릭형 `<button>` GA4(`poll_vote`) **1회 클릭 후 영구 잠금**(`hasVoted` 가드 + `disabled` + `pointer-events: none` + `localStorage` 새로고침 유지)·6개 섹션 `↑ 목차`/`↑ Contents` + 우하단 플로팅 탑(`↑`) 버튼 + 모바일 상단 안내(`PC로 보시면 보다 편하게 보실 수 있습니다`) 적용.
- **4컷 만화 캐릭터 표정·포즈 변화 강제 규칙**: 4컷 만화(특히 고정 남성 캐릭터 사범)가 4컷 내내 같은 미소·정면 포즈로 반복되지 않도록, 콘티 및 `image-generator` 프롬프트에 4컷 각각의 뚜렷한 표정·시선·포즈 변화를 강제 명시하고 생성 직후 육안 검수한다(표정 고정 시 재생성).
- **홍보 도구 `바둑 만화경`(4컷 만화) 전면 폐기 & 홍보글 `**` 금지·탈-AI 원칙**: SNS·릴스·커뮤니티 홍보에서 AI 4컷 만화(만화 릴스, 만화 캐러셀, Reddit 만화 업로드)를 **전면 폐기**하고 **오직 주 5회 `2-2-1` 편성(`월·수 오늘의 사활` 2회 + `화·목 프로의 다음 한 수` 2회 + `금 〈어떻게 될까?〉` 1회) + 실제 기보 PNG**만 사용한다. 모든 홍보 본문에서 **마크다운 `**` 절대 금지**, em-dash 남발·불릿 홍보 템플릿·AI 마케팅 어투 금지 — 실제 바둑인이 담백하게 적은 짧은 사람 말투로만 작성한다.
- **호수 완료 시 `마케팅팀장(뮤즈)` 초정밀 지시 스크립트 작성 의무 (모호함 0% 원칙)**: 매 호 제작·푸시 완료의 **필수 마지막 단계**로, 뮤즈가 헤매지 않도록 **완전 자기완결형 초정밀 스크립트**(`promo/YYYY-MM-DD/MUSE_PROMPT.md` 저장 + 채팅 출력)를 작성한다. ① `"READY_TO_POST.md 참고"` 금지 — **모든 채널의 제목·본문·캡션·댓글·URL을 인라인 전문 기재** ② `"A 또는 B"`, `"(선택)"` 금지 — **채널당 단일 절대 파일 경로·영상 길이·정체 명시** ③ 접속 URL·입력 칸·클릭 순서·멈춤 버튼(`Draft 저장` / `게시 직전 대기`)·금지 사항(이전 날짜 폴더 금지, 국문 블로그 금지, 저장소 수정 금지)을 사소한 것까지 번호로 지시 ④ **교체·수정 지시 시 "반드시 기존 본문·게시물·첨부 파일을 먼저 완전히 삭제(비워짐 확인)한 뒤 새로 넣기 — 이어 붙이기·중복 게시 절대 금지"**를 최상단 경고와 각 단계에 필수 명시한다.
- **릴스 파일명 날짜·호수·유형 명시 강제 + 뮤즈 안전 규칙 2줄 (`reel_today.mp4`·`*_comic*.mp4` 폐기)**: 모든 홍보 미디어 파일명에 **발행 날짜·호수·유형**을 반드시 포함한다(`promo/YYYY-MM-DD/reel_YYYY-MM-DD_issueNN_tsumego.mp4` 또는 `reel_YYYY-MM-DD_issueNN_nextmove.mp4` / `_quiz.mp4`; 제2호부터 만화 릴스 금지). 또한 `MUSE_PROMPT.md` 및 본 규칙서에 아래 2줄 안전 규칙을 상시 명시한다:
  - **Substack에서 `Continue / Publish / Send` 클릭 절대 금지 (`Draft saved` 화면 캡처 후 무조건 정지) + 웹 에디션 배너 이미지 `⋯` → `Add link`(`https://thegofellow.com/?utm_source=substack&utm_medium=web_banner`) 수동 연결 및 `Preview` 5대 핵심 링크 작동 확인 필수** *(HTML 복붙 패키지에도 배너 바로 아래 독립 텍스트 링크를 자동 병기해 이미지 링크 증발 시에도 이동 불가 사고 원천 차단)*
  - **파일 업로드 전 `YYYY-MM-DD` 날짜 폴더 전체 경로 확인 + 인스타 비율(`원본`/`9:16`) 미리보기 캡처 필수**
- **3중 재발 방지 QA 게이트 (`tools/preflight_issue_qa.py` + `.githooks/pre-push` + `--check-live`)**: 모든 HTML `<img src>` 로컬 실존·Git 추적, 공식 4:1 마스트헤드(`assets/banners/masthead_banner_4x1.jpg`) 고정, Substack 전용 `SPONSOR_AD_SLOT` 배치, 보드 로고 `https://thegofellow.com/`, 푸터 `Published by Euchites · Seoul`, 사활판·복기판 전 인터랙션, 날짜+호수 릴스 파일명, `MUSE_PROMPT.md` 인라인·안전 2줄을 **기계적 게이트로 전원 `PASS` 통과 + 푸시 후 라이브 `HTTP 200` 확인** 후에만 뮤즈 전달을 허용한다.
- **발행 시각·구독 바 카피 & `Pro's Next Move` · `What If?` · 3종 아카이브 슬라이더 표준 (2027-01-02 확정)**: 발행 시각은 **평일(월~금) 오전 8시(미국 동부 기준, 8:00 AM ET)**, 푸터는 **`Published by Euchites · Seoul`**, 구독 바는 일간지(`5분 동안`, `사활·행마`) / 보드·링크 허브(`8:00 AM ET`) 확정 문구로 통일한다. `Pro's Next Move` 5지선다 보드는 `tools/modal_nextmove.py` + `tools/nextmove_template.html` (`katrain_embedded_mp3.json` 내장 오디오, 수순 진행 시 A~E 마커 숨김, **바둑판 위 후보수 `A~E` 기호에 원(circle)·채움 배경 자체 전면 금지 → 원 없이 빨간색(`#A83226`) 굵은 알파벳(`A~E`)만 직접 표기**, PC 스폰서 좌측 바둑판 하단 와이드 배치) + `tools/build_nextmove_page.py` + `tools/verify_nextmove_board.py` (`<circle>` 0개 검증 강제) 파이프라인으로 제작·검증한다. 3종 보드 하단은 모두 **좌/우(`‹` `›`) 화살표 가로 카드 슬라이더**(`tsumego-archive.json` · `nextmove-archive.json` · `whatif-archive.json`)로 통일한다.
- **전 페이지 기본 언어 영문(`en`) 고정 (2027-01-02 확정)**: 모든 웹 페이지·인터랙티브 보드는 별도 쿼리 없이 열면 항상 영문(`en`)이 먼저 표시되고 `<html lang="en">`·영문 `<title>`을 기본으로 사용한다. 국문은 `?lang=ko` 파라미터 또는 우측 상단 `KO` 토글로 전환한다(국문 일간지·블로그 보드 링크에는 `?lang=ko` 부착).
