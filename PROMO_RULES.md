# Go Fellow 홍보 자동화 규칙서 (PROMO_RULES.md)

> 최종 갱신: 2026-12-28 — 릴스 스택/규칙 통일(`remotion` 제외), `links.html` 고정 바이오 허브, `$10` 맞춤 PDF 2쪽 티저, 8개 채널 유지, `r/baduk` 제재 방어 원칙 반영. **최종 확정: `0–48h delivery · $10 Launch Price` 무제한 접수, `promo/YYYY-MM-DD/` 전체 생성은 앤티그래비티·`마케팅팀장`(메타 뮤즈)은 읽기 전용, `$10` PDF 주문 실행은 에디터 우선·뮤즈는 지시 시에만 보조.**

## 1. 기본 원칙
- **브랜드 표기**: 본문·캡션·자막은 `Go Fellow`로 통일 (`돌벗`은 로고 이미지 외 텍스트 노출 금지).
- **폴더 원칙 (홍보는 날짜별 전용 폴더)**: 모든 홍보 산출물(영상·이미지·캐러셀 포함)은 호수 폴더 안이 아니라 저장소 최상위의 별도 홍보 폴더 **`promo/YYYY-MM-DD/`**에 날짜별로 보관한다. (`샘플/` 안에는 절대 넣지 않는다.)
  - 경로: `promo/YYYY-MM-DD/` (예: `promo/2027-01-01/`)
  - 원본 호수 폴더(`샘플/서브스택/데일리-제N호/`, 실제 발행 호수 폴더 등)는 **읽기 전용 소스**로만 사용하고 수정·이동하지 않는다.
- **담당 (2026-12-31 확정 — 뮤즈는 읽기 전용 + 영문 Substack Draft 담당)**: **앤티그래비티**가 `promo/YYYY-MM-DD/` 폴더 **전체 생성**(`reel_today.mp4`, `reel_comic.mp4`, `carousel/`, `card_static.png`, `pdf_teaser_2p.png`, `READY_TO_POST.md`, `check_log.txt`)·`links.json` 갱신·Substack 원클릭 복붙 전용 HTML(`substack-paste-issue-NN-en.html`) 생성을 전담한다. **`마케팅팀장`(메타 뮤즈 맥 앱: IG·Threads·Gmail 직접 연동 + Mac Chrome 로그인)**은 **로컬/저장소 쓰기 권한 없음(오직 읽기 전용)** — ① 영문 Substack 새 글 에디터에 `substack-paste-issue-NN-en.html` 복붙 + 네이티브 `+ Poll` 1개 추가 후 **`Draft(초안)` 저장**(임의 `Publish` 금지, 최종 `Publish`는 에디터 확인 후 클릭) ② `promo/YYYY-MM-DD/` 완성 파일·카피를 읽어 **8개 채널 업로드 준비/실행**을 담당한다. **국문 블로그는 에디터(사용자)가 직접 올리며 뮤즈에게 국문 블로그 지시를 하지 않는다.** Reddit·OGS·X 새 계정은 초반 며칠 마지막 게시 버튼만 사용자가 누른다.
- **8개 채널 체제 유지 (2026-12-28 확정)**: 3채널로 축소하지 않고 **8개 채널 그대로 유지**한다 — Substack · Patreon · Reddit · OGS · Instagram · Threads · X · Discord (+ Gmail 발송).
- **작업 경계**: 원고 원본(`01_facts.md`~`03_review.md`, `issue-*.html`, `substack-*.md`) 수정 금지. `git add .`·자동 푸시·외부 자동 발송 금지.
- **노출 금지 항목**: `tools/...` 등 내부 경로, 편집 메모, 사활 원본 SGF 파일명·ID, 한국식 급수 병기, 광고성 표현(`Subscribe now!`, `Check out my newsletter!`, 과도한 이모지).
- **공식 문의·스폰서·푸터 이메일**: **`editor@thegofellow.com`** (내부적으로 `editor.gofellow@gmail.com` 수신함으로 전달; 구 개인 메일 사용 금지).
- **릴스 규칙 통일 (2026-12-28 확정 — `AGENTS.md`·`GO_FELLOW_GUIDE.md`·본 문서 3문서 일치)**: **일간 자동 릴스(`promo/`)는 사활·다음 한 수·4컷 만화 전용(AI 승률 낭독 금지), 명국·월간지 특집 릴스만 별도 수동 기획 예외**. 승률 수치나 AI 해설을 읽는 자동 릴스는 만들지 않는다. 복기 승부처는 정지 비교 PNG + 인터랙티브 복기판 딥링크로만 배포한다.
- **일간지 사진 1장+ 의무 → 4컷 만화 → 성우 릴스 연계 (2026-12-31 확정)**: 매 호 일간지에는 1차 출처 현장 보도사진을 **최소 1장 이상** 수록(`Photo: 원출처` 1줄 크레딧 필수)하고, 그 사진과 연결된 화제 뉴스를 **`바둑 만화경` 4컷 만화 소재**로 삼아 **[뉴스 사진 오프닝 카드 → 4컷 만화 캐릭터별 성우 연기(`build_promo_reel.py comic --dialogue-json`) → CTA]** 릴스로 연계한다. **안전장치 2원칙**: ① 언론사 보도사진은 무료 일간지·무료 SNS 릴스에만 사용하고 유료 월간지(Amazon KDP·Patreon)에는 전면 제외(자체 생성 4컷 만화만 수록) ② 휴무일·비수기 등 당일 보도사진이 없는 날은 AI 실사 사진 날조 금지 → 48~72시간 내 1차 출처 사진 우선 탐색, 정 없을 때만 자체 기보·고정 캐릭터 기원 일상 에피소드로 폴백.

## 2. 공식 채널 및 UTM 규격
- 기본 URL:
  - Substack: `https://gofellow.substack.com`
  - GitHub Pages: `https://thegofellow.com/`
  - **고정 바이오 링크 허브 (`links.html`, 구축 대상)**: `https://thegofellow.com/links.html` — ① 오늘의 무료 일간지 ② 오늘의 복기판 ③ 오늘의 사활판 ④ `$10` 맞춤 AI 기보 분석 PDF 주문 ⑤ `Buy Me a Coffee` 후원(`https://www.buymeacoffee.com/editorgofellow`). 모든 채널의 `link in bio`는 이 페이지 하나로 통일한다.
  - **`$10` 맞춤 AI 기보 분석 PDF 판매 창구**: `https://www.buymeacoffee.com/editorgofellow` (라이브 개설 완료, `Stripe Express` 한국 정산 연결 완료) — 표기 문구 **`0–48h delivery · $10 Launch Price`**(주간·일일 수량 제한 없이 무제한 접수, 기존 결제 주문은 `0–48h` 내 반드시 발송, 폭주 시에만 신규 주문 버튼만 `Pause` 또는 `$15+` 인상), SGF 접수 `editor@thegofellow.com`, Shop 상품 설명 접수 규격 **`19×19 SGF · even or handicap up to 9 stones`** + 메일 발송 시 3항목 기재 안내(① Color/ID ② Rank (optional) ③ Buyer name · 보낸 메일로 PDF 회신, 다른 주소로 받으려면 수령 이메일 함께 기재)
  - **`$10` 맞춤 PDF 주문 실행 주체 (중요 — 유저 명시 정정)**: **기본은 에디터(사용자)가 직접 실행**하고, **뮤즈는 에디터가 시킬 때만** Mac Chrome 브라우저로 `Kaggle`/`Modal` 노트북 업로드·실행·JSON 다운로드를 보조한다. 최종 PDF 확인·발송도 에디터가 한다.
- 영문 보드 링크는 반드시 `?lang=en` 포함 (승부처 직행 시 `&move=N` 추가).
- 채널별 UTM 꼬리표:
  - Instagram (`editor.gofellow`): `utm_source=instagram&utm_medium=social`
  - Threads (`editor.gofellow` — Instagram과 동일 핸들): `utm_source=threads&utm_medium=social`
  - X (`@EditorGoFellow`): `utm_source=x&utm_medium=social`
  - Reddit (`u/Editor_GoFellow`): `utm_source=reddit&utm_medium=community`
  - OGS (`editorgofellow`): `utm_source=ogs&utm_medium=community`
  - Discord (`editor.gofellow`): `utm_source=discord&utm_medium=community`

## 3. 옵션 B 매일 릴스 규격 (9:16 세로형 · `v3.1` 한지 수묵, `ffmpeg`+Python, `remotion` 제외)
- **생성 스택 (`v3.1` 확정, 2026-12-29)**: **`remotion` 제외** — **`brew install ffmpeg` + Python(`tools/build_promo_reel.py`) + 기존 `KaTrain` WAV 돌소리 + `edge-tts` 영문 보이스오버** 사용(2019 인텔 아이맥 최적화).
- **비주얼 톤 (`v3.1` Warm Hanji Sumi-e)**: 배경 `#F2ECE0` · 카드 `#FBF8F1` · 먹선 `#171614` · 차콜 `#4A4945` · 회색 `#76746E` · 헤어라인 `#D5CEBE` · 단일 인주색 `#A83226`(함정/오답 배지 전용). 마스트헤드 `mix-blend-mode: multiply; filter: brightness(1.04) contrast(1.05);` 적용. **하단 워터마크 금지**, 하단 중앙 Hero 자막(`lower-third`).
- **규칙**: 일간 자동 릴스(`promo/`)는 사활·다음 한 수·4컷 만화 전용(AI 승률 낭독 금지), 명국·월간지 특집 릴스만 별도 수동 기획 예외.
- **공통 규칙**:
  - 음원은 `assets/sounds/`의 KaTrain 무손실 WAV(`stone1~5.wav`, `capturing.wav`) + `edge-tts` 영문 보이스오버 사용.
  - **좌표 낭독 금지 (2026-12-28 유지)**: 릴스 영상은 `Q18`, `S15` 같은 좌표를 읽지 않고 원리·이야기로만 푼다. (정적 PDF·월간지는 `AGENTS.md`의 표기 3단 우선순위대로 좌표 허용.)
  - **사활 라이선스 분리 (2026-12-29 확정)**: 무료 일간지·릴스 사활은 비상업(NC) 표시 구분 없이 사용 가능(`Go Game Guru 420` 등 해설 포함 SGF 활용 가능). 유료 월간 매거진(Amazon KDP·Patreon)은 기존대로 상업 안전(MIT·퍼블릭 도메인·CC BY)만 엄격히 분리 사용.
  - 렌더링 오류·싱크 밀림 발생 시 수정하느라 시간 쓰지 말고 즉시 중단, 해당 날짜는 정지 PNG(`fallback_static.png`)로 대체 보고.
- **템플릿 A — `reel_quiz.mp4` (`v3.1` 완결 해설 아크, 월·화·수·목, 30–40초)**
  - 대상: 월·수 `오늘의 사활`(검증된 외부 SGF 원본 분기만 사용, 임의 연장 금지) / 화·목 `프로의 다음 한 수(Next Move)`(보드와 동일한 `A/B/C/D/E` 5지 선다 보기 — 상세 기준은 `AGENTS.md`).
  - 구성: ① 문제 국면 + 카운트다운 → ② 흔한 함정수 착수(인주색 `#A83226` 배지) → ③ 클린 리셋 → ④ 정답 수순 전체 재생(먹색 `#171614` 배지 + 2초 정지) → ⑤ 한지 클로징 CTA(`Play the full interactive board free — link in bio`).
- **템플릿 B — `reel_comic.mp4` (금·토·일, 16–18초)**
  - 대상: 금요일은 당일 `issue-NN-comic-4panel-en.jpg`, 토·일은 이번 주(월~목) 영문 4컷 만화 중 베스트 2편을 금요일에 일괄 렌더링(`reel_comic_sat.mp4`, `reel_comic_sun.mp4`).
  - 구성: 1~4컷을 컷당 3.5초씩 순차 전환(2× 슈퍼샘플 켄 번즈, `#F2ECE0` 한지 배경·먹선 프레임) + 마지막 3.7초 `Free daily Go brief — Go Fellow (link in bio)`. 5장 캐러셀 PNG 동시 생성.

## 4. `promo/YYYY-MM-DD/` 필수 출력 파일 목록
앤티그래비티는 발행본 조립 완료 직후 아래 파일을 `promo/YYYY-MM-DD/`(그 날짜 폴더)에 일괄 생성한다(카피 `READY_TO_POST.md`·검수 `check_log.txt` 포함). **`마케팅팀장`(메타 뮤즈)은 로컬/저장소 쓰기 권한 없이 이 폴더를 읽기 전용으로만 읽어** 8개 채널 업로드 준비/실행을 담당한다.
1. `READY_TO_POST.md` — 채널별 영문 본문·캡션·해시태그·UTM 링크 통합본 (미국 매거진·커뮤니티 네이티브 톤, 직역 금지)
2. `reel_today.mp4` — 당일 릴스 (금요일은 `reel_comic_sat.mp4`, `reel_comic_sun.mp4` 추가)
3. `carousel/` — 금요일 4컷 만화 5장 분할 PNG (`01.png`~`04.png` 각 1컷 + `05_cta.png` 고정 안내 카드)
4. `card_static.png` — X·Reddit·OGS·폴백용 정지 이미지 (승부처 비교 PNG 또는 사활 문제 PNG)
5. `pdf_teaser_2p.png` — **`$10` 맞춤 AI 기보 분석 PDF 샘플 2쪽 티저** (공개 샘플 PDF 1부(12쪽)에서 발췌, 카피: `0–48h delivery · $10 Launch Price`)
6. `check_log.txt` — 자동 1차 검수 결과 (`돌벗` 텍스트 0건, 내부 경로 0건, SGF ID 0건, `?lang=en`·UTM 정상 여부, `$10` PDF 표기 `0–48h delivery · $10 Launch Price`·BMC URL `https://www.buymeacoffee.com/editorgofellow` 정상 여부)
7. `links.json` — 매일 자동 갱신(오늘의 무료 일간지·오늘의 복기판·오늘의 사활판·`$10` 맞춤 PDF 주문·`Buy Me a Coffee` 링크). **`links.html`은 고정 템플릿**이며 매일 `links.json`만 자동 갱신한다.

## 5. 채널별 톤 & 요일 투입 기준
- **Instagram (`editor.gofellow`) + Threads (`editor.gofellow`)**: 매일 릴스 1건 (`마케팅팀장` 뮤즈가 승인 후 직접 업로드). 짧은 영문 2~3줄 + 해시태그 5개(`#baduk #weiqi #gogame #tsumego #gofellow`). 금요일은 5장 캐러셀 병행 가능.
- **Substack (`gofellow.substack.com`)**: 평일 풀 본문 발행 + Notes 1건(당일 `HEADLINE`의 `Why it matters` 2줄 또는 4컷 만화).
- **X (`@EditorGoFellow`)**: 평일 1~2트윗 (2줄 요약 + 정지 PNG 또는 릴스 + UTM 링크).
- **Reddit (`u/Editor_GoFellow`, `r/baduk`)**: 화요일(빅매치 승부처 PNG + 복기판 딥링크, 숫자 나열 대신 대국 배경 2줄 + "로그인 없이 브라우저 복기 가능" 담백 톤), 금요일(4컷 만화 원본 JPG + 댓글에 원문 링크 1줄).
  - **`r/baduk` 제재 방어 원칙 (2026-12-28 확정)**: 스팸 밴 방지를 위해 **일반 바둑 글 댓글 선행 + 홍보 링크는 본문이 아니라 댓글 1줄 절제**.
- **OGS (`editorgofellow`, `forums.online-go.com`)**: 수요일 1건 (무료 턴제 사활판 + 좌표 없는 한 줄 힌트).
- **Discord (`editor.gofellow`)**: 화요일(복기판), 수요일(사활판) — 각 서버 지정 채널 규정 준수.
- **Gmail (발신: 당분간 `editor.gofellow@gmail.com` 유지 — `Send mail as` 및 `FRESH15` 해제는 2027-01-14 이후 / 공식 수신·표기: `editor@thegofellow.com`)**: 목요일 주 1회 3~5통 발송 (구독자 1,000명 전은 유튜버·AGA 클럽·Substack 상호추천 중심, 이후 바둑 업체 스폰서 영업).
- **Patreon (`GoFellow`)**: 월 1회 월간지 PDF 업로드 (연동된 IG·X 자동 노출). 게시물에는 반드시 자체 에셋 기반 시각 요약 카드(`patreon_issue_NN_card.jpg`, 언론사 보도사진 제외)를 첨부한다.
- **루트·SEO·폼 보안 원칙 (2026-12-31 확정)**: `index.html` = 최신호 영문 일간지 1면(매 호 동기화), `links.html` = SNS 바이오 허브, `robots.txt`/`sitemap.xml`은 매 호 갱신한다. 구글 폼 링크는 공개 웹(`custom-review.html`)에 노출하지 않고 **Buy Me a Coffee 결제 완료 화면(`Confirmation message`)에서만 비공개 안내**하며 BMC 결제 내역과 1:1 대조한다.

## 2027-01-01 확정 영구 운영 규칙
- **BMC 링크 엄격 분리**: 후원 홈 `https://www.buymeacoffee.com/editorgofellow`는 후원 바·바이오 허브 05번에만, Shop 직접 결제 `https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5`는 맞춤 기보 해설집 결제 CTA에만 사용한다.
- **맞춤 해설집 주문 폴더 운영**: `해설집/주문/`(에디터가 결제 확인된 SGF 배치) → `해설집/제작/<수령이메일>/GoFellow_Review_<ID>.pdf`(앤티그래비티가 PDF 생성; 고객 QR 복기판 HTML은 별도 웹 폴더 `custom-boards/`에 호스팅) → **뮤즈가 Gmail 발송 + 구글 시트 완료 표기 + 발송된 파일을 `해설집/발송완료/`로 이동(5일 보관 후 뮤즈가 5일 경과 파일 삭제)**. *(※ 단, 웹/코드·Git 저장소 본체 파일은 여전히 뮤즈 쓰기 금지·읽기 전용 유지 — 오직 `해설집/` 주문·제작·발송완료 폴더 정리만 예외 허용!)*
- **카피 & 배너 통일**: `12쪽`/`12-page`·범용 `AI` 표기 금지(`KataGo` + 자연 문구), 일반 CTA 버튼 `$10` 미표기(`custom-review.html` 단일 `$10 Launch Price` 스펙 배지 유지), 전 페이지 스폰서 배너 옵션 ③ 적용(`Go Fellow와 함께할 바둑 파트너를 기다립니다` / `Partner with Go Fellow to reach global Go players`), 일간지 웹 Section 02 직하단 독립 `Buy Me a Coffee` 후원 바·클릭형 GA4 투표·6개 섹션 `↑ 목차`/`↑ Contents` + 플로팅 탑 버튼 적용.
