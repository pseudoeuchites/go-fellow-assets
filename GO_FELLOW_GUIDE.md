# Go Fellow · 돌벗 — 프로젝트 정리본 (Antigravity 작업용 브리프)

> 이 문서는 AI 코딩·라이팅 에이전트(Antigravity)가 `Go Fellow · 돌벗` 프로젝트의 현황을 바로 파악하고, 아래 5장 현행 작업 기준과 8장 제작 파이프라인을 즉시 수행할 수 있도록 확정된 내용만 모은 정리본이다.
> 작성 기준일: 2026-12-05 (확정 사항 기준) · 업데이트: 2026-12-26 (제3호 확정 영구 규칙: 4:1 수묵 타이틀롤·섹션명·아이콘·주요 대국 Tier·BesoGo+LizziePlayer+Colab KataGo 복기판·인터랙티브 사활판·뉴스 원소스 기준 반영) · 업데이트: 2026-12-27 (EchoGo 자연어 해설 스택·`kgteach` 라이선스 정정·맞춤 AI 기보 분석 PDF 상품·`Buy Me a Coffee` 후원 배너·4컷 콘티 사전 승인 규칙 반영) · 업데이트: 2026-12-28 (`EchoGo` 메인 제외 → `KataGo` 2-pass + 자체 Python 룰 엔진 + `SabakiHQ/boardmatcher`·`easygo` 8대칭 태그 + `Gemini Neon (사고수준 High)` 직접 영·한 집필 + `moku` 자동 검증 가드, 스토리텔링 훅(B)+실측 팩트·AI 대조(A) 3단 하이브리드 문체·적용 범위 3곳 확정) · 업데이트: 2026-12-28 (최신 AI 신정석 DB `yusaaki/JosekiExtraction` + 자체 `ai_joseki_names.json` 정석 이름 태깅 + 초반 30수 정석/탈선 감지 규칙 추가) · 업데이트: 2026-12-28 (최종 확정 규칙 일괄 반영: `3.5단계` 복기 해설 파이프라인·배너 2슬롯 상한제·`Buy Me a Coffee` 라이브 URL `https://www.buymeacoffee.com/editorgofellow`·`$10` PDF 운영 규칙(`Kaggle`/`Modal`, `0–48h delivery · $10 Launch Price`, 주간·일일 수량 제한 없이 무제한 접수)·`editor@thegofellow.com` 통일·`links.html` 링크 허브·`remotion` 제외 ffmpeg 릴스 스택·핵심 구축 대상 명시) · 업데이트: 2026-12-28 (최종 규칙 확정: 정적 PDF·월간지 3단 표기 우선순위, 아마추어 초반 정석 탈선 폴백, 화·목 `Next Move` 5지 선다 객관식, 정식 SGF 파서·접수 규격 `19×19 SGF · even or handicap up to 9 stones`, `바둑 만화경` 고정 화풍 프리셋·콘티 검수, 뮤즈 읽기 전용·에디터 우선 PDF 실행, `0–48h delivery` 무제한 접수). 표시가 없는 항목은 모두 사용자·팀이 확정한 내용이다.

---

## 1. 프로젝트 개요 (Overview)

- **이름**: `Go Fellow` *(본문 표기는 `Go Fellow`로 통일. `돌벗`은 로고에만 사용, 글로벌 SEO 태그라인: **`Daily Go · Baduk · Weiqi journal`**)*
- **창간일**: **2027-01-01**
- **수익·운영 모델 (2026-12-26 최종 확정 — 주간지 계획 공식 폐기 → 무료 일간지 + 월간 종합 매거진 투트랙)**:
  - **무료 일간지**: **한글 블로그 무료 / 영문 직접 영업 스폰서 배너 광고 모델**
    - 구글 애드센스 자동 광고가 아니라, **미국권 바둑 관련 업체 직접 영업**으로 받은 **배너 이미지 + 클릭 링크**(`utm_source=gofellow` 등 클릭 추적 꼬리표 활용)를 게재한다. *(실제 스폰서 계약 전 기본 **옵션 ③**: `SPONSOR · Go Fellow와 함께할 바둑 파트너를 기다립니다 · 제휴 문의 →` / `SPONSOR · Partner with Go Fellow to reach global Go players · Inquire →`; 옛 `"미국권 바둑 업체 이미지+링크"` 자리표시자 금지.)*
    - **Substack (`https://gofellow.substack.com`)**: 영문판 **풀 본문 발행** + 구독자·회원관리 본진(요약본 별도 제작 금지). 에이전트가 **원클릭 복붙 전용 클린 HTML(`substack-paste-issue-NN-en.html`·`blog-paste-issue-NN-ko.html`) + MD 패키지(파이프 표 깨짐 방지를 위해 결과·일정은 구조화 불릿 리스트 사용, 영문 보드 링크는 `?lang=en`·승부처는 `?move=N` 딥링크 포함)**를 동시 생성한다. **발행 역할 분담 (2026-12-31 확정)**: 영문 Substack은 **`마케팅팀장(뮤즈)`**이 맥 Chrome으로 `substack-paste-issue-NN-en.html`을 열어 복사·붙여넣기 + 하단 네이티브 `+ Poll` 블록 1개 추가 후 **`Draft(초안)` 저장**까지 담당하고(**임의 `Publish` 금지**, 최종 `Publish`는 사용자가 확인 후 클릭), **국문 블로그는 에디터(사용자)가 직접 올린다(뮤즈에게 국문 블로그 지시 금지)**. *(GitHub Pages 자체 웹진으로 구독자·회원관리를 직접 떠안는 구조는 배제.)*
    - **일간지 웹 레이아웃 고정 구조 (2027-01-01 확정)**: ① **Section 02(`세계 바둑 브리핑` / `Global Go Briefing`) 직하단**: 독립 `Buy Me a Coffee` 후원 바(`.bmc-support-bar`, 후원 홈 전용 `https://www.buymeacoffee.com/editorgofellow`) ② **하단**: 맞춤 기보 해설집 단독 카드(`custom-review.html` 연결, `Buy Me a Coffee` 제거) + 스폰서 배너(**옵션 ③**) ③ **네비게이션 & 모바일**: 6개 섹션 헤더 우측 `↑ 목차`/`↑ Contents` 링크 + 우하단 플로팅 탑(`↑`) 버튼 + 모바일 상단 안내(`PC로 보시면 보다 편하게 보실 수 있습니다`).
    - **GitHub Pages (`https://thegofellow.com/`)**: Substack 안에 못 넣는 **이미지 · 인터랙티브 복기판 · 인터랙티브 사활판 · 고정 바이오 링크 허브 · 맞춤 기보 해설집 랜딩 호스팅 전용**. 모든 상대경로를 GitHub Pages 절대경로로 교체한다. **복기판·사활판(외부 비구독자 유입용)**: 하단 **고대비 `#171614` 무료 구독 바 + 스폰서 1곳(옵션 ③)**까지만 배치(사활판은 정답 도달 영역 포함)하고, 복기판 우측 상단 **`[무료 구독 →]` 다크 잉크 필 버튼** + 우측 해설 하단 **인주색 포인트 맞춤 기보 해설집 카드**(버튼 `$10` 미표기, `plain-English` 미사용, `custom-review.html` 연결)를 둔다. **`Buy Me a Coffee`는 보드에서 제거**해 품격을 유지한다.
    - **고정 바이오 링크 허브 `links.html` (배포 완료)**: GitHub Pages 고정 1페이지(`links.json`으로 매일 자동 동기화) — ① 오늘의 무료 일간지 ② 오늘의 복기판 ③ 오늘의 사활판 ④ `나만의 기보 해설집 만들기`(`30수 단위 정밀 분석 / 친절한 해설 / 인터랙티브 바둑판 제공` → `custom-review.html`) ⑤ `Buy Me a Coffee`(`지속 가능한 Go Fellow를 위해 후원하기` → 후원 홈 전용 `https://www.buymeacoffee.com/editorgofellow`). 모든 채널의 `link in bio`는 이 페이지로 통일한다.
    - **배너 슬롯 & 번들 영업**: Substack 일간지 배너 + GitHub Pages 복기판/사활판 배너 + 월간 종이잡지 전면 지면 광고를 묶은 통합 스폰서 패키지 영업을 지원한다.
  - **월간 종합 매거진 (분량 미확정 · 제작 후 결정, `8.5"×11"` 대판)**:
    - **Amazon KDP**: 종이책(POD, 스탠다드 컬러 $17.99 우선 검토) + **일반 Kindle 전자책**($5.99, **KDP Select / KU 독점 가입 절대 금지** — Patreon 디지털 PDF 병행 판매 보장을 위해 필수)
    - **Patreon (`https://www.patreon.com/gofellow`, `GoFellow`)**: 유료 **월간 디지털 PDF 구독** 병행 — **개설·연동 완료**(Instagram `editor.gofellow`·X `@EditorGoFellow` 연동, 이메일 인증 완료 2026-12-28 확인). 한국 정산 가능, 최종 가격은 사용자가 결정
    - **저작권 분리 (필수)**: 아마존·패트리온 유료 월간지에는 **언론사 보도사진 전면 제외** (자체 생성 기보·승부처 비교도·사활·만화만 사용)
  - **맞춤 기보 해설집 PDF (신규 3번째 수익원, 2026-12-27 확정 · 2027-01-01 갱신)**: 독자의 실제 기보를 KataGo·친절한 해설 스택으로 분석한 개인 맞춤 기보 해설집 PDF 상품.
    - **상품·가격 (2026-12-28 최종 · 2027-01-01 카피 통일)**: **단품 1판 `$10` 고정** — `custom-review.html` 내 단일 **`$10 Launch Price`** 스펙 배지로만 표기(**일반 CTA 버튼에는 `$10` 미표기**, 독자 화면에 `12쪽`/`12-page`·범용 `AI` 금지 → `KataGo` 엔진명 + 자연스러운 편집 문구 사용), **`0–48h delivery`**, **주간·일일 수량 제한 없이 무제한 접수**(`Weekly cap` 두지 않음) — **기존 결제 주문은 약속한 `0–48h` 내 반드시 발송**하고, 추후 주문 폭주 시에만 **신규 주문 버튼만 `Pause`하거나 가격 인상(`$15+`)** — 월 4회 묶음·구독 번들은 초반 관리 부담 때문에 보류하고, 단품 판매 후 추후 재검토
    - **판매 창구·접수 (BMC 링크 엄격 분리)**:
      - **후원 홈 전용** (`links.html` Card 05 & 일간지 웹 `.bmc-support-bar`): **`https://www.buymeacoffee.com/editorgofellow`** (`Stripe Express` 한국 정산 연결 완료)
      - **맞춤 기보 해설집 Shop 직접 결제 전용** (`custom-review.html` CTA): **`https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5`** (상호 혼용 금지)
      - **SGF 접수·폼 보안**: 비공개 Google Form(`https://docs.google.com/forms/d/e/1FAIpQLSdimhEhJxOc0mgTI6WVIh7lAOGLFOki4jZgOBSPes_VZRI01g/viewform`)은 **공개 웹(`custom-review.html`)에 노출하지 않고 BMC 결제 완료 화면(`Confirmation message`)에서만 비공개 안내**(`창을 닫지 말고 반드시 링크 클릭` 굵은 긴급 SGF 업로드 경고 포함)하며, Google Form에는 국·영문 **스팸/정크 메일함 확인 안내(`editor.gofellow@gmail.com` 발송)**를 포함한다. 구글 계정 없는 독자는 **`editor@thegofellow.com`** 보조 접수(내부적으로 `editor.gofellow@gmail.com` 전달), Shop 접수 규격: **`19×19 SGF · even or handicap up to 9 stones`** + 3항목 기재 안내(① Color/ID ② Rank (optional) ③ Buyer name).
    - **GPU 기본 백엔드 (2026-12-30 확정 — Modal 전환)**: **`editor-gofellow` 워크스페이스 결제 인증·월 `$30` 무료 크레딧·사용 한도 잠금 완료** → **일간지 대국 및 맞춤 기보 해설집 PDF 주문 KataGo 분석의 기본 백엔드는 Modal T4 GPU(`.venv-modal/bin/modal run tools/modal_katago.py`, `2-pass + includeOwnership: True`, `min_containers=0`·`single_use_containers=True` 즉시 종료)**다. 반드시 **월 `$30` 무료 크레딧 범위 안에서만 실행**하고 완료 후 유휴 컨테이너 0개를 확인한다. (Google Colab·Kaggle 노트북은 보조/백업 경로로 유지.)
    - **공개 샘플 PDF (제작·배포 완료)**: `custom-review.html` 국·영문 플립북 동적 전환(**국문 `_v2.pdf`+`pages/` & 순수 영문 `_v2_en.pdf`+`pages-en/`, 영문 `bmc_shop_cover.jpg`**) 제작·배포 완료. *(월간 Print PDF 자동 조판 템플릿(분량 유동)만 창간 후 월간 1호 제작 시 완성 대상.)*
    - **분량·단위**: **30수 단위**로 끊어 보통 **300수 기준 10쪽 이상**, 변화도·참고도 PNG + **정적 PDF 3단 표기 우선순위(수순 번호 → 도면 기호 → 좌표)를 따른 친절한 해설** + 맞춤 표지 + QR 인터랙티브 복기판
    - **영구 조판·편집 규격**:
      - **제목·기준**: 국문 `<당신만을 위한 Go Fellow 복기 해설>` / 영문 `Your Personal Go Review Book` (상단 제목 중복 금지), **대국자 급수/단수 표기 필수**, **승률 그래프·해설 문장 모두 의뢰인(흑 또는 백) 기준**으로 작성.
      - **가독성·페이지 구성**: 핵심 바둑 용어(대마·활로·빈삼각 등) **굵은 글씨 또는 인주색 강조**, **승부처 색인 클릭 시 해당 페이지 내부 이동 링크**, 문단·덩어리 간 간격을 넉넉히 확보해 하단 여백 최소화(초반 정석 변화도 + 중반 행마 격언·수순 해설 + 후반 마무리 격려·칭찬·질책·비전 제시 + 끝내기 순서 안내).
      - **도면 마커 & 장별 QR 포털**: 추천수 원 크기 확대, 핵심 수순 돌 테두리는 **굵은 단일 빨간색 테두리**로 통일(다색 혼용 금지), **빨간 삼각형(`▲`)·빨간 `A` 마커 뒤 흰 원 배경 절대 금지**. 각 장(30수 단위, 예: 1~30수·31~60수) 하단에 해당 수순 직행(`?move=N`) **평면 바둑판 입체 그래픽 + QR 코드 카드** 배치.
    - **정적 PDF·월간지 표기 3단 우선순위 (2026-12-28 확정 — 좌표 무조건 금지 폐기)**: ① **1순위**: 돌 위에 찍힌 **수순 번호**(`116`, `117` 등)로 설명 가능하면 수순 번호 사용 ② **2순위**: 수순 번호가 없는 자리(후보수·요처)는 도면 위 **기호**(`▲`, `A`, `B` — **빨간 마커 뒤에 흰 원 배경 금지**) 사용 ③ **3순위**: 말로 참고도·변화도 수순을 풀거나 기호가 많아 난잡해질 때는 **좌표**(`Q18`, `S15` 등) 사용 (※ 도면에 없는 가짜 기호 `'B位'`만 금지 / 30초 릴스 영상만 좌표 낭독 금지 유지)
    - **구간별 해설 구성**:
      - **초반(포석·정석 구간)**: 1~30수 귀 모양을 `JosekiExtraction` 10×10 8대칭 매칭으로 정석/탈선 지점·AI 출현율·승률 통계를 먼저 감지한 뒤 정석 변화 위주로 설명하고 **변화도(참고도)** 수록 (상세 워크플로우는 8-3 참고)
      - **중·종반**: **승률 변동 기준**으로 승부처를 짚어 주고 **참고 변화도** 수록
    - **2단계 하이브리드 KataGo 분석 깊이**:
      - **1차 전체 스캔**: **200~400 visits**(`AI Sensei` Basic~Dan급)로 전체 승률 흐름 및 주요 승부처·실수 빠르게 선별
      - **2차 정밀 재분석**: 핵심 승부처 **15~20국면**만 **1,000~2,000 visits**로 깊게 재분석해 사활·변화도 확정 (기본값, 필요 시 상향 가능)
      - 이후: **`KataGo` 2-pass + 자체 Python 룰 엔진 + `Gemini Neon (사고수준 High)` 직접 영·한 집필 + `moku` 검증 가드** + `tools/verify_commentary.py` 자동 검증 + `tools/build_review_pdf.py`로 PDF 생성 → 에디터 확인 후 지시 시 **뮤즈가 Gmail 발송(`To:` = 폴더명) + 시트 `🟢 발송완료` 표기 + `해설집/발송완료/` 이동(5일 보관 후 삭제)** — `EchoGo` 제외, 상세 스택·3단 문체는 8-3 참고
    - **품질 게이트**: 품질 안전망은 **`tools/verify_commentary.py` 자동 검증**으로 막고, 에디터(사용자)는 최종 PDF를 **가볍게 훑어본 뒤 발송 지시**한다 (오류율 6~7% 방지)
    - **포지셔닝**: `AI Sensei`는 Dan($11.95/월)·Pro($27.95/월)에도 자연어 해설이 없으므로, *숫자 나열이 아닌 정적 3단 표기(수순 번호·도면 기호·좌표) 친절한 해설 + 변화도 + QR 인터랙티브 보드 + PDF*로 차별화
    - **유입**: 일간지 본문 하단 **맞춤 기보 해설집 단독 카드**(`custom-review.html` 연결, `Buy Me a Coffee` 제거) + 복기판 우측 해설 하단 **인주색 포인트 맞춤 기보 해설집 카드**(버튼 `$10` 미표기)
  - **무료 일간지 후원 (`Buy Me a Coffee`, 2026-12-28 라이브)**: 후원 홈 전용 **`https://www.buymeacoffee.com/editorgofellow`** — 계정 **라이브 개설 완료**, `Stripe Express` 한국 정산 연결 완료(2026-12-28). 배치: 일간지 웹 **Section 02(`세계 바둑 브리핑` / `Global Go Briefing`) 직하단 독립 `.bmc-support-bar`** + `links.html` Card 05에만 노출하고, **하단 해설집 카드·복기판·사활판에서는 제거**한다.
- **목표**: 영미권 독자(주 타깃: **미국 40대 남성 바둑 팬층**)를 겨냥한 **무료 바둑 데일리 뉴스레터 + 인터랙티브 웹 복기/사활판 + 월간 종합 매거진**
- **폴더 원칙**: **한 호 = 한 폴더**로 본문·이미지·복기판·만화 자산을 함께 관리한다(`샘플/서브스택/데일리-제N호/`, 월간 매거진 `샘플/월간-제N호/`).
- **폐기된 것들 (다시 제안하지 말 것)**:
  - **유료 주간지(Patreon 주간 분석)**, 3단 티어, 라이브 방송, 90일 계획, KPI, 강의 판매, 기보 판매, `baduk.news` 필진 등록, 사업 철수 논의 등 — 모두 폐기됨. **"무료 일간지 + 유료 월간 종합 매거진(Amazon KDP + Patreon PDF)"** 투트랙이 원칙이다.
- **역할 분담 참고**:
  - 콘텐츠 원고·초안: `@euchites23`(못) 쪽에서 작성, GitHub 호스팅·메일 발송·문체/품질 검수를 본체(섬)와 사용자가 담당.
  - 사용자는 **한글 검수본**을 읽고 고친 뒤 영문판 발행을 결정한다.
  - 수정 사항은 중간중간 보고하지 말고 **다 살핀 뒤 한 번에** 정리해 처리한다.

---

## 2. 확정된 콘텐츠 구성 규칙

### 2-1. 무료 데일리판 — 고정 6칸 레이아웃 & 제3호 확정 영구 양식 (2026-12-26)

매일 같은 순서로 다음 **6칸**을 고정한다. **발행 주기는 평일 주 5회(월~금 발행, 토·일 휴간)**이며, **월요일판은 금·토·일 3일치 주말 소식(한국바둑리그 주말 연전·일본 NHK배·중국 주말 기전·EGF/AGA 주말 오픈전 결과)을 담는 '월요일 주말 확장판(Monday Weekend Recap · 평소 대비 1.2~1.5배 분량)'**으로 편성한다. 구독 바 문구는 국문 `평일(월~금) 아침 5분` / 영문 `Every weekday (Mon–Fri)`로 통일한다. (**본문 사활 정답지 섹션은 제거** — 인터랙티브 사활판에서 직접 풀이·정답·변화도 확인.)

1. **오늘의 결정적 대국**
2. **세계 바둑 브리핑** — 한국(🇰🇷) / 일본(🇯🇵) / 중국(🇨🇳) / 세계(🌐)
3. **어제의 주요 대국 결과**
4. **오늘의 주요 대국 일정**
5. **오늘의 사활 / 프로의 다음 한 수 / 〈어떻게 될까?〉 (`2-2-1` 체제)** — **월·수: 오늘의 사활**(생사 사활 5수+) / **화·목: 프로의 다음 한 수(`Next Move`)**(보드 **`A/B/C/D/E` 5지 선다**) / **금: 〈어떻게 될까?〉(`What If?`)**(커뮤니티 실전 국면 질문 베스트 1건 심층 해설 + 정지 비교 PNG), 좌표 없는 한 줄 힌트 + GitHub Pages 인터랙티브 보드 링크 (**본문 정답지 없음**)
6. **바둑 만화경** — 한·영 4컷 컬러 만화 각 1장 (500KB 이하 WebP/JPG 압축; **고정 화풍 프리셋** + 비인물 날 **고정 캐릭터**)
- **일간지 사진 1장+ 의무 (2026-12-31 확정 · 2027-01-01 갱신)**: 매 호 일간지에는 1차 출처 현장 보도사진을 **최소 1장 이상** 수록한다(`Photo: 원출처` 1줄 크레딧 필수). **안전장치 2원칙**: ① 언론사 보도사진은 무료 일간지에만 사용하고 유료 월간지(Amazon KDP·Patreon)에는 전면 제외 ② 휴무일·비수기 등 당일 보도사진이 없는 날은 AI 실사 사진 날조 금지 → 48~72시간 내 1차 출처 사진 우선 탐색, 정 없을 때만 자체 기보로 폴백. *(※ 2027-01-01 폐기: `바둑 만화경` 4컷 만화·성우 릴스의 외부 홍보 활용은 AI slop 반발로 전면 폐기.)*
- **독자용 마케팅·카드 문구 원칙 (2026-12-31 확정 · 2027-01-01 보강)**: 독자 화면·카드·결제 안내문에서는 로봇·엔지니어링 용어(`자연어 해설`, `소장용 PDF`, `2단계 정밀 분석`, `2-pass`, `plain-English`) 및 **`12쪽`/`12-page`·범용 `AI` 표기** 대신 **`KataGo` 엔진명 + 자연스러운 편집 문구**(`친절한 해설`, `나만의 기보 해설집`, `최대 2,000 visits 심층 분석, 참고도 내장 인터랙티브 보드, PDF 파일로 소장`, `SGF 파일 접수 후 최대 48시간 이내 발송됩니다`, `내 기보 해설 만들기 →`)를 사용한다. **일반 CTA 버튼에는 `$10` 미표기**(`custom-review.html` 내 단일 **`$10 Launch Price`** 스펙 배지로만 표기).
- **+ 독자 투표 (웹 1회 잠금 & Substack Poll, 2027-01-01 확정)**:
  - **웹 일간지 (`index.html`, `issue-NN-ko/en.html`)**: 클릭형 `<button>` 독자 투표를 GA4 `poll_vote` 이벤트로 추적하되, **1회 클릭 후 즉시 영구 잠금**(`hasVoted` 가드 + `disabled` + `pointer-events: none` + `localStorage` 새로고침 유지)해 투표 변경 및 중복 GA4 집계를 방지한다.
  - **Substack 복붙 패키지**: 하단 네이티브 `+ Poll` 1줄(난이도 체감·빅매치 승부 예측 등) 기본 포함(**선택지는 공백 포함 최대 35자 제한이므로 반드시 35자 이하(권장 25~32자)로 작성**). `substack-paste-issue-NN-en.html`·`blog-paste-issue-NN-ko.html` 상단에는 **`[📋 원클릭 서식+이미지 복사]` 버튼**(`ClipboardItem` + `file://` `Range` 폴백)을 기본 탑재한다.

**+ 확정 영구 양식 (2026-12-26 반영):**
- **브랜드 디자인 시스템 (`v3.1` 한지 수묵 통일, 2026-12-29 확정)**:
  - **공통 컬러 토큰**: 한지 캔버스 `#F2ECE0` · 카드 `#FBF8F1` · 보조/호버 `#EAE2D2` · 먹선 `#171614` · 본문 차콜 `#4A4945` · 보조 회색 `#76746E` · 헤어라인 `#D5CEBE` · 트랙 `#DFD8C8` · 바둑판 외곽 `#3A3229`
  - **단일 인주(붉은 도장) 포인트**: `#A83226` (호버 `#8D281E`, 배경 `#F7EBE8`, 테두리 `#DFB9B3`) — 오직 `주목`/`HEADLINE` 좌측 바·배지와 오답/함정수 표시에만 절제 사용. **청록(`#2B6E68`, `#1B5E5A`, `#EEF5F4`, `#CFE0DD`), 남색, 금색/브론즈 UI 크롬 전면 금지**
  - **마스트헤드 블렌딩**: 수묵 시안 **`4:1` 비율 보정(`1360×340`)** 이미지에 `mix-blend-mode: multiply; filter: brightness(1.04) contrast(1.05);` 적용으로 `#F2ECE0` 한지 배경과 경계 없이 완전 통일. `4컷 만화` 고정 화풍 프리셋도 `#F2ECE0` 한지 톤에 맞춘다.
  - 섹션명: **`세계 바둑 브리핑`** / **`바둑 만화경`**
  - 권역 아이콘: Substack SVG 차단 대비 **PNG 또는 이모지(`🇰🇷 🇯🇵 🇨🇳 🌐`)** 사용
- **공용 바둑판·돌·효과음 품질 기준**:
  - **세로 나뭇결 비자나무 바둑판** + **좌상단 광택·부드러운 음영의 3D 입체 바둑돌** + **KaTrain(MIT) 44.1kHz 스테레오 무손실 WAV 돌소리(`stone1~5.wav`) + 따냄 소리(`capturing.wav`)** (`assets/sounds/` 공용 관리, Web Audio API 선디코딩 + `12ms` 페이드아웃 무잡음 재생, `file://`용 preloaded `HTMLAudioElement` 폴백, 전자음·저음질 MP3·클릭 시 `new Audio()` 생성 금지)
  - 인터랙티브 복기판·사활판·정적 총보 이미지에 공통 적용
- **본문 표기 & 폴더**: `Go Fellow`로 통일(`돌벗`은 로고에만 사용), **한 호 = 한 폴더**, 무료 정책 표기, 스폰서 배너 슬롯 포함, 중복 버튼·중복 기사 정리
- **주요 대국 정의 (지면 통제)**:
  - **Tier 1 (필수)**: 메이저 세계대회 본선(32강~결승), 국제 단체전
  - **Tier 2 (우선)**: 한·중·일 국내 타이틀전 본선(8강~결승·도전기), 1부 프로리그 핵심 경기
  - **Tier 3 (여유 시)**: 여자·시니어·신예 결승/도전기, 랭킹 Top 10 출전 본선
  - **제외**: 예선 1~3회전, 하부 리그, 비공식 이벤트전
  - **상한선**: 결정적 대국 **1판**(Tier 1→2 순), 어제의 결과·오늘의 일정 각 **최대 8~10판**(대회명 칼럼 필수, 초과 시 `"외 N국"` 요약)
- **오늘의 결정적 대국 & 인터랙티브 복기판**:
  - 실제 대국 사진(1차 출처 확인 가능한 경우 한 줄 출처 표기, 미확인 시 임의 대체 금지) + 정적 총보(한·영 언어별 분리, 각 돌 위 수순 번호 표기) + **KataGo 핵심 승부처 `실전 vs AI 참고도(1~6수)` 비교 PNG(최대 승부처 + 핵심 2장면)** + 바로 아래 **`인터랙티브 바둑판 바로가기 / Open Interactive Board`** 배너 배치
  - **복기판 영구 UX 기준(가독성·가시성 최우선)**:
    - **AI 추천수**: 흑 차례 = **반투명 검은 원(흑 승률%)**, 백 차례 = **반투명 흰 원(백 승률%)** 단일 규칙(초록·파랑·회색 혼용 금지). 1순위는 높은 불투명도+얇은 링, 2~3순위는 더 옅은 반투명으로 위계 구분. 반상 추천수 호버/클릭 시 즉시 PV 미리보기, `추천수 ON/OFF` 토글 제공.
    - **승률·형세 시각화**: 상단 **실시간 흑·백 분할 형세 바(Tug-of-War)** + `50%` 기준 **흑(먹색 음영)/백(상아색 음영) 2톤 영역 그래프** + 좌측 `● 흑 / 50% / ○ 백`·하단 수순 눈금 + **승부처 클릭 점** + 호버 툴팁 + **승률(%) ↔ 집차(집) 전환 탭**.
    - **AI 참고도(PV) 시점 & 단계 재생**: 현재 수(`curMove`)에서 **`이 수의 AI 대안`** 버튼 클릭 시 반드시 **`curMove - 1` 국면 기준 AI 최선 수순**을 정확히 표시하고, 3D 흑·백 돌(`opacity 0.85`, 청록/민트 금지)로 **한 수씩(`◀/▶`) 또는 전체 재생** 지원.
    - **해설 & 레이아웃**: 슬림 1줄 헤더 + 우측 상단 **`[무료 구독 →]` 다크 잉크 필 버튼**(좌측 버튼들과 크기 통일) + 우측 해설 하단 **인주색 포인트 맞춤 기보 해설집 카드**(버튼 `$10` 미표기, `plain-English` 미사용, `custom-review.html` 연결) + 하단 **고대비 `#171614` 무료 구독 바**(`Buy Me a Coffee` 제거) + 바둑판 상단 **실시간 차례·사석 현황 바** + 정돈된 2단 조작 바(승부처 눈금 슬라이더) + 전 수순 자동 **`실전 vs AI 최선` 2칸 비교 카드** + 스캔 가능한 **승부처 타임라인 리스트** + **`직접 두어보기(자유 놓아보기)`** 모드 + **실제 다음 착수점은 빨간색 테두리 반투명 원, 나머지 AI 추천수는 투명/반투명 원으로 표시(다음 수·AI 후보 동시 가시성 확보)** + **빨간 `▲`/`A` 마커(흰 원 배경 금지)**. PC 1화면 집중형·모바일(`overflow-x: hidden`, 40~44px 터치 타깃) 완전 대응.
  - 분석 파이프라인(가짜 승률 절대 금지): **Modal T4 GPU 기본**(`.venv-modal/bin/modal run tools/modal_katago.py`, `2-pass + includeOwnership: True`) + JSON 자동 주입 스크립트(`tools/inject_katago_review.py`); Colab·Kaggle 노트북(`tools/katago_colab_analyze.ipynb`)은 보조/백업. 분석 미주입 예외 시 **독자 화면에 `tools/...` 등 개발자 내부 경로·작업 지시문을 절대 노출하지 않는다**(승률 섹션 숨김 또는 독자용 한 줄 안내만 허용).
  - **자연어 해설 엔진 스택 (2026-12-28 확정 — `EchoGo` 제외 · 2027-01-01 도구 구축 완료)**: `KataGo` 2-pass(`tools/modal_katago.py`) + `KaTrain` `ScoreLoss` → 자체 Python 룰 엔진(`tools/go_rules_facts.py`) + `SabakiHQ/boardmatcher`·`cbelsole/easygo` 8대칭 기형·정석 태그(+ 최신 AI 신정석 DB `yusaaki/JosekiExtraction`·`tools/joseki_match.py`·`tools/go_knowledge/`·초반 30수 정석/탈선 감지) → **`Gemini Neon (사고수준 High)` 직접 영·한 집필**(중국어→영어 2단 번역 없음) → `tools/verify_commentary.py`(`moku` 방식 환각 자동 차단 가드). 문체는 스토리텔링 훅(B) + 실측 팩트·AI 대조(A) 3단 하이브리드. 상세 스택·적용 범위·문체 규칙은 8-3 참고.
- **오늘의 사활 / 프로의 다음 한 수 & 턴제 인터랙티브 보드**:
  - 요일 변주 (`2-2-1` 체제, 2027-01-02 확정): **월·수 = 오늘의 사활**(5수+) / **화·목 = 프로의 다음 한 수(`Next Move`)** / **금 = 〈어떻게 될까?〉(`What If?`, 커뮤니티 실전 국면 질문 베스트 1건 심층 해설 + 수시 답변본 `whatif-archive.json` 누적)**
  - **사활 라이선스 분리 (2026-12-29 확정)**: **무료 일간지 및 릴스 사활은 비상업(NC) 표시 구분 없이 사용 가능(`Go Game Guru 420` 등 해설 포함 SGF 활용 가능)**. 단, **유료 월간 매거진(Amazon KDP·Patreon)은 기존대로 상업 안전(MIT·퍼블릭 도메인·CC BY)만 엄격히 분리 사용**.
  - **화·목 `프로의 다음 한 수(Next Move)` 보드 기준 (2026-12-28 확정 — 5지 선다 객관식)**: 빈 판 찍기 금지 → 바둑판 위에 **`A/B/C/D/E` 5개 후보 보기**를 표시하는 **5지 선다 객관식** 방식. 5개 후보 모두 **실제 사람이 둘 법한 자리**(`KataGo` 후보 수·주변 요처·그럴듯한 속수/착각수)에서만 선정(**엉뚱한 빈 구석 절대 금지**). 선택 직후 **5개 전부의 5단계 순위**(① 정답 수 ② 차순위 수 ③ 그저 그런 수 ④ 차악 수 ⑤ 최악 수)와 **집차·AI 3~5수 참고도**를 공개하고, 최소 **① 정답 수가 왜 최선인지**와 **⑤ 최악 수가 왜 가장 안 좋은지**를 `Gemini Neon (High)` 자연어 해설로 명확히 설명한다.
  - **사활 원본·판정 영구 규칙 (절대 금지 사항)**:
    - AI가 사활 문제를 자체 제작하거나 정답·응수 수순을 임의로 생성·연장(돌을 다 딸 때까지 진행)하는 것 **절대 금지**.
    - 반드시 `opentsumego`·`Go Game Guru 420`(무료 일간지·릴스 한정) 등 검증된 외부 SGF 문제집 DB에 이미 수록된 **SGF 정답·변화도·함정수 분기 트리 원본**을 그대로 파싱해 턴제 사활판에 바인딩할 것. (유료 월간지는 상업 안전 MIT·퍼블릭 도메인·CC BY만 엄격 분리.)
    - 정답 판정은 "돌을 다 따냈는가"가 아니라 **SGF 분기 노드의 정답/오답 도달 여부**로만 처리할 것.
    - 출처 파일명·ID는 **독자 화면에 절대 노출하지 말고 `01_facts.md`에만 내부 기록**할 것.
  - 메일 본문엔 고급 비자나무·3D 돌 정적 문제 이미지 + **좌표 없는 한 줄 힌트**만 수록(**본문 정답지 섹션 제거**), 클릭 시 GitHub Pages 인터랙티브 보드로 이동해 직접 풀이
  - 사활판 UX: **동시 착수 금지**(사용자 클릭 → 흑 착수 + 소리 + 링 → **약 0.45초 텀** → 백 자동 응수 + 소리 + 사석 제거), **오답 반격 수순 재생 속도 `950ms/move`**, 정답 **초록 링**·오답 **빨간 링**, 오답(함정수) 시 **자동 롤백 금지**(백 반격 수순 유지 + `한 수 무르기` 주색 강조로 실패 이유 납득), 정답(`✓`)·실패(`✕`) 확정 시 **바둑판 상단 2.4초 자동 소멸 플로팅 토스트(`pointer-events: none`)** + 절제된 어쿠스틱 피드백음(전자 부저음 금지), 하단 **`정답` / `다른 응수` / `함정수`** 패널은 **초기 스포일러 잠금**(정답 도달 시 자동 열림 + `정답 바로 보기` 보조 버튼, `▶ 한 수씩 재생`), 정답·실패·열람 후 우측 **`계속 두어보기(자유 놓아보기 / Play Out)`** 모드(흑·백 번갈아 직접 착수·`한 수 쉼(Pass)`·실제 따냄/자충/패 룰·`풀이로 복귀`), **지난 사활 동적 아카이브(`tsumego-archive.json`)**, 하단 **구독 CTA 바(`Buy Me a Coffee` 제거)** 기본 지원
- **뉴스 원소스 범위·선별 & 신문식 2단 시각 위계**:
  - 범위(총량 유지): **한국(4+)** 한국기원·사이버오로·타이젬 / **일본(3+)** 일본기원·간사이 기원 / **중국(3+)** 시나바둑(新浪围棋)·예후바둑(FoxWQ) / **세계·영미권(2+)** 유럽바둑연맹(EGF)·AGA E-Journal·OGS 공지·커뮤니티
  - **2단 시각 위계 (5분 스캔 설계)**: 뉴스 총량은 줄이지 않고, **주요 뉴스(`주목`/`HEADLINE`, 권역별 핵심 1건 · 전체 2~4건)**는 큰 굵은 제목(`18.5~19px`) + 좌측 굵은 포인트 컬러 바(`4px`) + 강조 배경 + 영미권 독자용 **`Why it matters` 한 줄 요약**으로 시선을 끌고, 나머지 일반 뉴스는 가벼운 컴팩트 카드로 대비한다. 영문판은 낯선 기전·규칙 첫 등장 시 짧은 괄호 맥락 설명을 붙인다.
  - 기준: **세계대회 최우선 가중치** → 직전 24~48시간(주말·큰 이슈 72시간) → 1차 출처 우선(`baduk.news` 재인용·루머 제외) → 타이틀전·랭킹/규정·기전 신설·바둑 AI 이슈 우선 → 중복 제거·교차확인 → 원문 링크 및 사진·기보 출처 한 줄 표기
  - 항목 형식: `대회명 + 4줄 이상`, 제목에 건수 표기 금지
- **한·영 이미지 & 대응**: 총보·만화·사활 이미지는 한·영 언어별 분리, 한글 검수본과 영문 발행본은 구조·내용 1:1 대응. (본문에는 긴 수순표를 생략하고 정적 총보 PNG + 인터랙티브 복기판 배너 + SGF 다운로드 링크로 제공.)

### 2-2. 유료 월간 종합 매거진 (`Go Fellow Monthly` · 분량 미확정 대판) — 주간지 계획 공식 폐기

**유통·가격·저작권 원칙 (확정):**
- **Amazon KDP 종이책(POD)**: `8.5"×11"` 대판, 스탠다드 컬러 $17.99 우선 검토 (흑백 $14.99 대안 가능) — 쪽수 확정 전 임시 참고
- **Amazon 일반 Kindle 전자책**: $5.99 — **KDP Select / Kindle Unlimited(KU) 독점 가입 절대 금지**
- **Patreon 유료 월간 디지털 PDF 구독 병행** (한국 정산 가능, 페이지별 QR로 GitHub Pages 인터랙티브 복기판·사활판 연동)
- **광고 번들**: 일간지 배너 + 복기판/사활판 배너 + 월간 종이잡지 전면 지면 광고 통합 패키지 지원
- **저작권 분리 (필수)**: 유료 월간지에는 **언론사 보도사진 전면 제외** (자체 생성 기보 총보·KataGo 승부처 비교도·사활·만화만 수록)

**기본 편성 예시 (분량 미확정 · 제작 후 결정):**
- **표지 · 목차 · 편집장의 편지 (4p)**
- **01. 세계 바둑 총정리 (10p)**: 월간 판도 타임라인 + 메이저 대진표/결과 + Top 10 랭킹 변동표
- **02. 이달의 명국 심층 복기 4선 (24p · 6p×4)**: 메이저 타이틀전·전투 명국·AI 포석국 + **1국은 중·고급 독자 눈높이 해설** (핵심 15~25국면 KataGo `1,000+ visits`, `ownership` + Human SL 정밀 분석 + 승률 그래프 + 인터랙티브 복기판 QR)
- **03. KataGo AI 정석사전 (14p)**: 월 핵심 정석 2~3개 해부 (구정석 vs AI 신정석, 함정수·응징, 급수별 실전 팁)
- **04. 인터뷰 / 인물 포커스 (6p)**: **직접 서면 인터뷰** 또는 **자체 집필 인물 프로필** (**외부 기사 번역 전재 금지**)
- **05. 사활 12 + 프로의 다음 한 수 8 워크북 (18p)**: 앞쪽 문제지 + 뒤쪽 상세 정답·함정수 해설 + QR 사활판 연동
- **06. 바둑 만화경 스페셜 + `바둑의 역사` 연재 (10p)**: 일간 4컷 베스트 + `바둑의 역사` 연재 1화
- **07. 에세이 · 도구/책 리뷰 · 스폰서 전면 광고 · 부록 (10p)**

---

## 3. 문체·품질·출처 원칙 (필수 준수)

### 3-1. 문체
- **신문기사체 / 영미권 웹진 톤**. 수식어·번역투를 걷어내고 **사실 위주로 간결하게** 쓴다.
- 영문판은 한글판을 **직역하지 말고**, 한글 검수 후 **영미권 웹진 톤으로 새로 리라이트**한다.
- 제미나이 등에 맡길 때도 오타·단어 교정이 아니라 **웹진 톤으로 처음부터 다시 쓰게** 한다.
- 발행본에 **불필요한 한국식 급수 병기는 제외**한다.

### 3-2. 편집 메모 잔존 금지
- 본문에 **편집자용 내부 코멘트/메모가 절대 남지 않도록** 검수한다.
  - 예: "인용하실 때는 한 매체를 골라 쓰시는 편이 안전합니다" 같은 문구가 독자용 본문에 남았던 사례가 있었다.
- 중복 문구도 제거한다.

### 3-3. 출처 표기
- 사이버오로·타이젬 등 사진·문제 자료를 사용할 때는 **출처 한 줄 표기**를 붙인다.
- 자료 사용 자체는 허용된 것으로 정리되어 있다(사용자가 사이버오로에 확인했다고 전달).

### 3-4. 인터뷰·자료 검증
- 바둑TV 인터뷰 등 영상 자료는 **자막(CC) 유무를 먼저 확인**한다.
- 자막·오디오가 없어 확인할 수 없는 내용은 **지어내지 말고 "확인 불가" 한계를 먼저 밝힌다.**

---

## 4. 현재 자산 위치 — `pseudoeuchites/go-fellow-assets` GitHub 저장소

- 저장소: `pseudoeuchites/go-fellow-assets` (공개 저장소, GitHub Pages 활성화)
- GitHub Pages 기본 URL: `https://thegofellow.com/`
- 저장소 루트 구성: `README.md`, `issue-01/`, `patreon-01/`, `webtoon/`

### 4-1. `issue-01/` — 제1호 한·영 자료 및 총보 PNG 12장
- 숫자 총보 PNG 12장:
  - `league_r1g1_park_iji.png`
  - `league_r1g2_kang_kim.png`
  - `league_r1g3_ahn_kim.png`
  - `league_r1g4_kim_yun.png`
  - `ocheongwon_r24_1_yujin_rochwue.png`
  - `ocheongwon_r24_2_yezimeng_tangjiawen.png`
  - `ocheongwon_r24_3_liting_xuhaizhe.png`
  - `ocheongwon_r24_4_lijiaxin_fangruoxi.png`
  - `ocheongwon_r24_5_ruinaiwei_lisixuan.png`
  - `ocheongwon_r24_6_oh_yujin_luza.png`
  - `ocheongwon_r24_7_lihe_wangchenxing.png`
  - `ocheongwon_r24_8_luminquan_luzihan.png`
- 본문 삽입용 이미지:
  - `masthead_logo.jpg` (마스트헤드)
  - `league_venue.jpg` (리그 경기장)
  - `league_opening_yna.jpg` (한국 브리핑)
  - `oqy_venue_sina.jpg` (중국 브리핑)
  - `oza_game4_nikkei.jpg` (왕좌전 4국)
  - `board_park_iji_move262_en.png` (주장전 262수 총보 — 영문판)
  - `board_park_iji_move262.png` (주장전 262수 총보 — 한글판)
  - `D-xuanxuan-0130-problem.png` (오늘의 사활 문제)
- 공개 URL 형식: `https://thegofellow.com/issue-01/<파일명>`
- 제1호 관련 확인된 메일·문서 산출물(워크스페이스 `downloads/`):
  - `go-fellow-issue-01-ko.md`, `go-fellow-issue-01-en.md`
  - `go-fellow-issue-01-ko-standalone.html`, `go-fellow-issue-01-en-standalone.html` (이미지 공개 URL 치환한 독립형 HTML)
  - 관련 메일 ID(참고): 한글 `돌벗 · 제1호` `1a2417aaf482472c`, 영문 `Go Fellow · Issue 1` `1a24196d68a32a21`

### 4-2. `patreon-01/` — 패트리온 1호 패키지
- **대화형 복기판 HTML 4종**:
  - `index.html`
  - `review-01-park-iji.html`
  - `review-02-fukuoka-ichiriki.html`
  - `review-03-ocheongwon.html`
- **이미지 8종 + 4컷 만화 4파일(영문 2편·한글 2편) = `patreon-01/images/` 12개 파일**:
  - 4컷 만화: `comic-1-en.jpg`, `comic-1-ko.jpg`, `comic-2-en.jpg`, `comic-2-ko.jpg`
  - 이미지 8종: `league-opening.jpg`, `league-venue.jpg`, `manga-fukuoka-portrait.jpg`, `manga-history-origin.jpg`, `manga-league-board.jpg`, `manga-oza-scene.jpg`, `yt-league-1r1g.jpg`, `yt-oh-yujin.jpg`
- 공개 URL 형식: `https://thegofellow.com/patreon-01/<파일명>`
- 패트리온 1호 원고·검수 자료(워크스페이스 `downloads/`):
  - `patreon-01-ko-reviewed.md`, `patreon-01-en-reviewed.md`, `patreon-01-review-notes.md`
  - 4컷 만화 원본: `patron-01-comic-1-en.png`, `patron-01-comic-1-ko.png`, `patron-01-comic-2-en.png`, `patron-01-comic-2-ko.png`

### 4-3. `webtoon/` — `바둑의 역사` 웹툰 10장(40컷)
- 전체 **10장(40컷)**으로 완결. (9번 장 2컷 문구가 약간 다른 것은 샘플 단계라 넘어간 사항.)
- 저장소 `webtoon/` 폴더에는 뒤쪽 장 이미지 `panel-7.png` ~ `panel-10.png`가 호스팅되어 있다. 앞쪽 `panel-1.webp` ~ `panel-6.webp`는 아직 저장소에 올라가 있지 않으므로(2026-12-05 확인 기준) 워크스페이스 로컬 `downloads/webtoon/`에 있다. 웹툰 전체를 쓰려면 `panel-1`~`panel-6`을 같은 `webtoon/` 폴더에 올려야 한다.
- 공개 URL 형식: `https://thegofellow.com/webtoon/<파일명>`

---

## 5. 앤티그래비티(Antigravity) 현행 작업 기준

> 2026-12-05 제1호 시점의 작업 목록(고정 5칸 레이아웃, `issue-01`·`patreon-01` 본문 전면 리라이트, `바둑의 역사` 격주 연재, 이주의 기보 3판, 바둑 판타지 소설 격주 연재 등)은 **폐기된 구버전**이다. 현행 기준은 아래와 같다.

- **레이아웃**: **고정 6칸**(2-1)과 확정 영구 양식을 따른다. 구버전 `5칸`·`한 판 따라가기 단일 연속 표`·`5개 항목명`은 폐기.
- **발행 모델**: **주간지 계획 공식 폐기**(2026-12-26) → **무료 일간지(Substack) + 월간 종합 매거진(분량 미확정 · 제작 후 결정, Amazon KDP 종이책·일반 Kindle + Patreon 월간 PDF)** 투트랙. 구버전 `패트리온 주간 분석`·`3단 티어`·`격주 연재`는 폐기.
- **호수 제작**: 8-1 파이프라인(1 수집 → 2 초안(+4컷 글 콘티) → 3 검수 → ★ Stop Gate → **3.5단계 복기 해설** → 4 주입·조립 → 5 최종 확인)을 따른다. 4컷 콘티는 `02_draft` 단계에서 함께 만들어 Stop Gate 1회로 통합한다.
- **핵심 구축 현황**: 8-5 참고 — 핵심 도구·스킬·웹 자산은 **2027-01-01 기준 구축 완료**됐다(월간 Print PDF 자동 조판 템플릿만 창간 후 월간 1호 제작 시 완성). 없는 코드를 있는 것처럼 보고하지 않는다.
- **동결 산출물**: 제3호 산출물(`2d0707d`/`1b007d0` HTML·복기판)은 **수정 금지**. 제3호 제작·수정 기록은 [AGENTS.md](AGENTS.md) 및 8장 참고.
- **연락처·스폰서·푸터 이메일**: 공개 문서 전체 **`editor@thegofellow.com`**으로 통일(내부적으로 `editor.gofellow@gmail.com` 수신함으로 전달; 구 개인 메일 사용 금지).
- **홍보·수익화 규칙**: 외부 스폰서 1곳 + 내부 모듈 분리 규격(일간지·복기판 가로 와이드 `1200×250` 원본 / `600×125` 표시 — 복기판은 좌측 바둑판 조작 바 아래 배치 · 사활판 우측 패널 `600×500` 원본 / `300×250` 표시 IAB Medium Rectangle · 텍스트 플레이스홀더 `min-height` 완화 + 실이미지 삽입 시 `.has-banner` 클래스로 패딩·점선 제거 및 비율 고정 · `links.html`/`custom-review.html` 광고 0개)·`links.html`·`remotion` 제외 ffmpeg 릴스·`r/baduk` 댓글 규칙·`$10` PDF 운영 규칙은 1장·7-1·8-3 및 [PROMO_RULES.md](PROMO_RULES.md) 참고.
- **발행 전 확인**: 6장 체크리스트를 적용한다.

---

## 6. 빠른 체크리스트 (발행 전 공통)

- [x] **핵심 도구·스킬·웹 자산 구축 완료** (`modal_katago.py`, `go_rules_facts.py`, `joseki_match.py`, `verify_commentary.py`, `build_promo_reel.py`, `build_review_pdf.py`, `go-commentary-master`, `links.html`, `custom-review.html`, `tsumego-archive.json`, `해설집/` 등 — 월간 Print PDF 자동 조판 템플릿만 향후 구축)
- [ ] 본문 표기가 `Go Fellow`로 통일됐고 `돌벗`은 로고에만 사용됐다
- [ ] 한 호 = 한 폴더 원칙으로 파일이 정리됐다
- [ ] 브리핑 항목이 총량(한국4+·일본3+·중국3+·세계2+)과 `대회명 + 4줄 이상`을 지키며, 주요 뉴스(`주목`/`HEADLINE` + `Why it matters`)와 일반 뉴스의 2단 시각 위계가 구분됐다
- [ ] 결정적 대국에 정적 총보(돌 위 수순 번호) + KataGo 핵심 승부처 1장면(부분 확대도 + 3줄 해설) + 바로 아래 인터랙티브 바둑판 배너가 포함됐다
- [ ] 월·수·금 사활(5수+) / 화·목 프로의 다음 한 수(`Next Move`) 배정, 좌표 없는 한 줄 힌트, 본문 정답지 제거, **웹 클릭형 GA4(`poll_vote`) 독자 투표 1회 클릭 후 영구 잠금**(`localStorage` 유지) 및 Substack 하단 `+ Poll`(선택지 35자 이하)이 반영됐다
- [ ] 화·목 `프로의 다음 한 수(Next Move)` 보드는 **`A/B/C/D/E` 5지 선다 객관식**이며, 5개 후보 모두 실제 사람이 둘 법한 자리(KataGo 후보 수·주변 요처·그럴듯한 속수/착각수 — 엉뚱한 빈 구석 금지)이고, 선택 직후 5단계 순위(① 정답 수 ② 차순위 수 ③ 그저 그런 수 ④ 차악 수 ⑤ 최악 수)·집차·AI 3~5수 참고도와 함께 ① 정답 수가 왜 최선인지·⑤ 최악 수가 왜 가장 안 좋은지를 `Gemini Neon (High)` 해설로 설명한다
- [ ] 한·영 4컷 컬러 만화 각 1장, 정적 총보 돌 위 수순 번호, 인터랙티브 바둑판 배너가 포함됐다
- [ ] 발행본에 내부 편집 메모·중복 문구가 없다
- [ ] 문체가 신문기사체/영미권 웹진 톤이다 (수식어·번역투 없음)
- [ ] 영문판은 직역이 아니라 웹진 톤으로 리라이트됐다
- [ ] 한글 검수본과 영문 발행본이 구조·내용 1:1 대응이다
- [ ] 무료판: **고정 6칸**(결정적 대국 / 세계 바둑 브리핑 / 어제 결과 / 오늘 일정 / 오늘의 사활 / 바둑 만화경) 순서 유지 (**본문 사활 정답지 없음**)
- [ ] 무료판: 정적 총보 PNG(돌 위 수순 번호) + 바로 아래 인터랙티브 바둑판 배너 + SGF 링크 (긴 수순표 생략)
- [ ] 복기판·사활판: 비자나무 결 + 3D 입체 돌 + 실제 녹음 바둑돌 소리(`assets/sounds/`), 사활판 턴제 0.45초 텀·함정수 반격·초록/빨간 링 적용
- [ ] 독자 화면(본문·복기판·사활판)에 `tools/...` 같은 개발자 내부 경로·작업 지시문·편집 메모가 없다
- [ ] 유료 월간지(분량 미확정 · 제작 후 결정): 심층 복기 4선(6p×4, 1국은 중·고급 눈높이) + KataGo 정밀 분석 + AI 정석사전 + 사활12/다음한수8 + 직접 서면 인터뷰 or 자체 프로필
- [ ] 유료 월간지 저작권·유통: 언론사 보도사진 전면 제외, Amazon KDP 일반 Kindle(KDP Select/KU 독점 금지) + 종이책 POD + Patreon 월간 PDF 병행, QR 인터랙티브 보드 연동
- [ ] 불필요한 한국식 급수 병기 없음
- [ ] **일간지 레이아웃·BMC 분리·스폰서 옵션 ③**: Section 02 직하단 독립 `Buy Me a Coffee` 후원 바(`.bmc-support-bar`, 후원 홈 `https://www.buymeacoffee.com/editorgofellow`) · 하단 맞춤 기보 해설집 단독 카드(`custom-review.html`, `Buy Me a Coffee` 제거) · 전 페이지 스폰서 배너 **옵션 ③**(`Go Fellow와 함께할 바둑 파트너를 기다립니다` / `Partner with Go Fellow to reach global Go players`) · 6개 섹션 우측 `↑ 목차`/`↑ Contents` + 우하단 플로팅 탑(`↑`) 버튼 + 모바일 상단 안내(`PC로 보시면 보다 편하게 보실 수 있습니다`)가 반영됐다
- [ ] **복기판·사활판 UX 기준**: 복기판 우측 상단 `[무료 구독 →]` 다크 잉크 필 버튼 · 우측 해설 하단 인주색 포인트 해설집 카드(버튼 `$10` 미표기, `plain-English` 미사용) · 하단 `#171614` 구독 바 · `직접 두어보기` 모드 · 다음 수 반투명 빨간 링 원+AI 후보 반투명 원 · 빨간 `▲`/`A` 마커 흰 원 배경 없음 / 사활판 오답 반격 `950ms/move` · `tsumego-archive.json` 동적 아카이브 · **보드에 `Buy Me a Coffee` 없음**
- [ ] **맞춤 기보 해설집 운영·보안·카피**: `0–48h delivery`(무제한 접수, `custom-review.html` 단일 `$10 Launch Price` 스펙 배지로만 가격 표기, 일반 CTA 버튼 `$10` 미표기, `12쪽`/`12-page`·범용 `AI` 금지), Shop 직접 결제 URL(`https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5`)과 후원 홈 URL 분리, 비공개 Google Form은 BMC `Confirmation message`에만 안내(긴급 SGF 업로드 경고 + 스팸함 안내 포함), GPU 기본은 **Modal T4**(`tools/modal_katago.py`, 유휴 0 확인), 제작 완료 시 `해설집/제작/<수령이메일>/GoFellow_Review_<바둑ID>.pdf` → 뮤즈 Gmail 발송·시트 완료·`해설집/발송완료/` 이동(5일 보관 후 삭제)
- [ ] 홍보물·문의·스폰서·푸터 이메일이 **`editor@thegofellow.com`**으로 통일됐다
- [ ] 홍보 릴스·SNS·커뮤니티는 **4컷 만화 전면 제외, 오직 `오늘의 사활` + `프로의 다음 한 수` (+ 복기 기보 PNG) 전용(AI 승률 낭독 금지)**이며, 모든 홍보 본문에 **마크다운 `**` 0건 · AI 홍보체 0건**을 지켰다
- [ ] `r/baduk` 게시는 **일반 바둑 글 댓글 선행 + 홍보 링크는 본문이 아니라 댓글 1줄 절제**를 지킨다
- [ ] `link in bio`는 고정 허브 `links.html`(① 오늘의 무료 일간지 ② 오늘의 복기판 ③ 오늘의 사활판 ④ `나만의 기보 해설집 만들기` → `custom-review.html` ⑤ `Buy Me a Coffee` 후원 홈)로 연결된다
- [ ] 맞춤 기보 해설집 PDF는 **단품 1판 $10 고정**·**30수 단위(300수 기준 10쪽 이상)** 구성, 초반 정석 변화도 + 중·종반 승률 변동 승부처·참고 변화도, 2단계 KataGo 분석(1차 전체 200~400 visits → 핵심 15~20국면 **1,000~2,000 visits**, 기본값·필요 시 상향 가능) 기준을 지켰다
- [ ] 4컷 컬러 만화(`바둑 만화경`)는 **글 콘티**(컷별 상황·인물·표정·한/영 대사 + **인물 외형 특징: 연령대·헤어·안경·인상 등**)를 먼저 사용자 승인받은 뒤에만 `image-generator`로 생성했다(실제 기사 등장 시 해당 선수를 닮게); 평소에는 Stop Gate 때 **글 콘티 10초 검수 → 그림 1회 생성**(리롤 금지로 토큰 절약), 바쁜 날에는 에디터 지시 시 앤티그래비티가 자체 검수 후 즉시 생성하며, **고정 화풍 프리셋**(한지 미색 배경·동일 잉크 수채 톤·2×2 컷 비율·빈 말풍선 여백)과 비인물 날 **고정 캐릭터(사범: 40대 잘생긴 동양인 남자 / 제자: 10대 예쁜 미국 소녀)**를 적용했다
- [ ] 자연어 해설은 `KataGo` 2-pass + 자체 Python 룰 엔진 + `SabakiHQ/boardmatcher`·`easygo` 8대칭 태그로 계산한 실측 팩트를 **`Gemini Neon (사고수준 High)`가 직접 영·한 집필**(중국어→영어 2단 번역·`EchoGo` 제외)했고, `moku` 방식 자동 검증 가드(엔진/계산기가 주지 않은 좌표·숫자·흑백 혼동·합법성 불일치 자동 폐기 및 최대 2회 재생성)를 통과했으며, 맞춤 AI 기보 분석 PDF는 발송 전 `tools/verify_commentary.py` 자동 검증을 거치고 에디터가 최종 PDF를 가볍게 훑어본 뒤 발송한다
- [ ] 해설 문체는 스토리텔링 훅(B)+실측 팩트·AI 대조(A) 3단 하이브리드(`RapaceGo` 구조 — ① 역설 훅 첫 문장 ② 실측 팩트·이유(좌표 남발 금지) ③ `KataGo` 최선 대안·집수 차이·다음 국면 전환)를 지켰고, 팩트 없는 스토리텔링·딱딱한 수치 나열 단독 서술이 없다
- [ ] 초반 1~30수 정석 해설은 `JosekiExtraction` 10×10 8대칭 매칭으로 정석/탈선 지점·AI 출현율·승률 통계를 먼저 감지하고 `ai_joseki_names.json`/`Sabaki` 태그를 붙였으며, 이름 없는 드문 AI 신정석은 고유 이름을 억지 생성하지 않고 모양·의도 중심으로 설명했다(탈선·갈림길은 실제 판 문맥의 `KataGo` 정밀 분석이 최종 심판; `JosekiExtraction` 매칭이 초반 30수 내 일찍 끊기면 "정석 탈선" 한 줄로 끝내지 않고 즉시 `KataGo` 초반 집차 변동 + `Sabaki/boardmatcher` 기본 행마 태그(날일자·붙임·젖힘·끊음·호구)로 자동 폴백해 해설)
- [ ] 정적 PDF·월간지 표기는 **3단 우선순위**(① 수순 번호 → ② 도면 위 기호 `▲`/`A`/`B` → ③ 좌표 `Q18`/`S15`)를 따랐고, 도면에 없는 가짜 기호(`B位`)를 쓰지 않았으며, 30초 릴스 영상은 좌표 낭독을 하지 않는다
- [ ] 정석 DB 라이선스: `JosekiExtraction`·`boardmatcher`(MIT) 출처 표기, `pachi`(`josekifix.sgf`·`fusekifix.sgf`)는 내부 점검 참고용만(외부 배포 금지), `OGS Joseki Explorer`·`JosekiSage`·`Josekipedia`·`Sensei's Library`·`Kogo(2014)` 해설 원문은 미사용·미복사
- [ ] 사진·문제 자료에 출처 한 줄 표기
- [ ] 인터뷰 영상 자막/오디오 확인, 확인 불가 내용은 지어내지 않고 한계 명시
- [ ] 이미지 URL이 `https://thegofellow.com/...` 공개 URL로 정상 작동

---

## 7. 참고 링크·경로

- Substack: `https://gofellow.substack.com`
- Patreon: `https://www.patreon.com/gofellow` (`GoFellow` — 개설·연동 완료, 2026-12-28 기준)
- Buy Me a Coffee (후원 홈 전용): `https://www.buymeacoffee.com/editorgofellow` (라이브 개설 완료, `Stripe Express` 한국 정산 연결 완료 2026-12-28)
- Buy Me a Coffee (맞춤 기보 해설집 Shop 직접 결제 전용): `https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5` (`custom-review.html` CTA 전용 — 후원 홈과 엄격 분리)
- 루트 영문 일간지 1면: `https://thegofellow.com/` (`index.html` — 최신호 영문 일간지 1면, 매 호 동기화)
- 고정 바이오 링크 허브: `https://thegofellow.com/links.html` (배포 완료, `links.json` 매일 자동 동기화 — 오늘의 무료 일간지·복기판·사활판·`나만의 기보 해설집 만들기`·`Buy Me a Coffee` 후원 홈)
- 나만의 기보 해설집 샘플·결제 랜딩 페이지: `https://thegofellow.com/custom-review.html` (배포 완료 — 국·영문 플립북 동적 전환 `_v2.pdf`+`pages/` & `_v2_en.pdf`+`pages-en/`, 영문 `bmc_shop_cover.jpg`, **Google Form 링크 비공개**)
- 검색엔진 SEO: `https://thegofellow.com/robots.txt` · `https://thegofellow.com/sitemap.xml` (매 호 갱신)
- **디자인·전환 QA 3원칙 (`impeccable`·`marketingskills` 선별 도입, 2026-12-31)**: ① `Anti-slop` 불필요한 카드 중첩 금지 ② `P0~P3` 심각도 분류 검수 ③ `Harden` 한·영 다국어 문장 길이 초과 및 모바일 `390px` 엣지케이스 점검 (+ 한·영 양방향 `hreflang` 기본 삽입).
- 지난 사활 동적 아카이브: `https://thegofellow.com/tsumego-archive.json` (배포 완료)
- **GA4 측정 ID**: `G-2G2YHFNX1R` (모든 `thegofellow.com` HTML 페이지 `<head>` 기본 삽입 — `substack-paste-*`·`blog-paste-*` 제외)
- **맞춤 PDF 주문 접수 폼 & 관리 시트**: 비공개 Google Form(`https://docs.google.com/forms/d/e/1FAIpQLSdimhEhJxOc0mgTI6WVIh7lAOGLFOki4jZgOBSPes_VZRI01g/viewform`) URL은 **공개 웹(`custom-review.html`)에 노출하지 않고 Buy Me a Coffee 결제 완료 화면(`Confirmation message`)에서만 비공개 안내**(`창을 닫지 말고 반드시 링크 클릭` 굵은 긴급 SGF 업로드 경고 포함)하며, Google Form에는 국·영문 **스팸/정크 메일함 확인 안내(`editor.gofellow@gmail.com` 발송)**를 포함한다. 접수 시 BMC 결제 내역과 1:1 대조 (구글 계정 없는 독자는 `editor@thegofellow.com` 보조 접수) / Google Sheets `https://docs.google.com/spreadsheets/d/14DpvlG5yzQG2_P61SjOZTkTLtYErD6HatxuftQtk24k/edit`
- **공용 수묵 웹 에디션 배너**: `assets/banners/web_edition_banner_en.jpg` · `assets/banners/web_edition_banner_ko.jpg` (매 호 `substack-paste-*`·`blog-paste-*`·`substack-issue-*` 최상단 마스트헤드 바로 아래에 클릭 링크 이미지로 기본 삽입; 책 이모지 금지, `"이 페이지는 웹으로 보다 더 편리하게 보실 수 있습니다 / Thegofellow.com 웹 에디션으로 읽어보세요"` 문구 수묵 이미지에 클릭 링크 적용)
- **일간지 고정 인트로 & Substack 테마 고정값**: 일간지 최상단 고정 인트로 `"세계 바둑 소식을 5분 남짓한 시간으로 만나보세요. 대국 해설과 사활 풀이도 당신을 기다립니다."` (영문 1:1 대응). Substack 영문판 테마: 배경 `#F2ECE0` · 강조 `#A83226` · 폰트 `Lora`.
- 자산 저장소: `https://github.com/pseudoeuchites/go-fellow-assets`
- GitHub Pages: `https://thegofellow.com/`
- 저장소 내 자산 폴더: `issue-01/`, `patreon-01/`, `webtoon/`
- 로컬 작업 폴더 구조:
  - 데일리 샘플: `샘플/서브스택/데일리-제1호/`, `샘플/서브스택/데일리-제2호/`
  - 유료 샘플: `샘플/패트론/patreon-01/`
  - 웹툰 샘플: `샘플/샘플웹툰/`
- GitHub 로컬 연동 메모: `origin` = `https://github.com/pseudoeuchites/go-fellow-assets.git` (`main` 추적, `user.name = pseudoeuchites`, `user.email = editor@thegofellow.com` — 공개 저장소 연락처·커밋 주소는 공식 주소 `editor@thegofellow.com`으로 통일; 내부 Gmail 로그인은 `editor.gofellow@gmail.com`). 이미지 포함 푸시 시 `HTTP 400` 방지용으로 로컬 `http.postBuffer = 524288000`, `http.version = HTTP/1.1` 설정 적용됨.

### 7-1. 공식 채널 및 홍보 계정

- **공식 문의 이메일**: 수신·외부 표기용 `editor@thegofellow.com` (`editor.gofellow@gmail.com` 무료 포워딩 완료; 발신 연결 `Send mail as` 및 신규 도메인 `FRESH15` 스팸 해제는 **2027-01-14 이후 진행 예정**이므로 당분간 발신 주소는 `editor.gofellow@gmail.com` 유지)
- **Substack (무료 일간 뉴스레터 본진)**: `https://gofellow.substack.com`
- **Patreon (월간 PDF 유료 멤버십)**: `GoFellow` (Instagram `editor.gofellow`, X `@EditorGoFellow` 연동 완료)
- **Reddit**: `u/Editor_GoFellow`
- **OGS (`online-go.com` / `forums.online-go.com`)**: `editorgofellow`
- **Instagram (프로페셔널 · 크리에이터 계정)**: `editor.gofellow`
- **X (Twitter)**: `@EditorGoFellow`
- **Discord**: `editor.gofellow`
- **Buy Me a Coffee (후원 홈 전용)**: `https://www.buymeacoffee.com/editorgofellow` (라이브, `Stripe Express` 한국 정산 연결 완료)
- **Buy Me a Coffee (맞춤 기보 해설집 Shop 직접 결제 전용)**: `https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5` (`custom-review.html` CTA 전용)
- 참고: Patreon·OGS·Discord 인증 메일 3건 모두 읽음(인증 완료) 확인(2026-12-28).
- **홍보 전담**: **`promo/YYYY-MM-DD/` 폴더 전체 생성**(파일·카피·로그)과 `links.json` 갱신은 **앤티그래비티**가 전담하고, **`마케팅팀장`(메타 뮤즈 맥 앱: IG·Threads·Gmail 직접 연동 + Mac Chrome 로그인)**은 **웹/코드·Git 본체 파일 쓰기 권한 없음(읽기 전용)** — 완성 파일·카피를 읽어 8개 채널 업로드 준비/실행 + Substack `Draft` 저장만 담당한다. *(예외: 오직 `해설집/` 주문·제작·발송완료 폴더 정리만 허용.)* Reddit·OGS·X 새 계정은 초반 며칠 마지막 게시 버튼만 사용자가 누른다.
- **맞춤 기보 해설집 주문 워크플로우 (`해설집/`, 2027-01-01 확정)**: `해설집/주문/`(에디터가 결제 확인된 SGF 배치) → `해설집/제작/<수령이메일>/GoFellow_Review_<바둑ID>.pdf`(앤티그래비티가 Modal T4 + `go-commentary-master` + `build_review_pdf.py`로 PDF 생성; 고객 QR 인터랙티브 보드는 별도 웹 폴더 `custom-boards/`에 호스팅) → 에디터 확인 후 지시 시 **뮤즈가 Gmail 발송(`To:` = 폴더명) + 구글 시트 `🟢 발송완료` 표기 + `해설집/발송완료/` 이동 + 이동 후 5일 경과 폴더 휴지통 삭제**. *(웹/코드·Git 본체 파일은 여전히 뮤즈 쓰기 금지·읽기 전용 유지 — 오직 `해설집/` 폴더 정리만 예외 허용!)*
- **8개 채널 체제 유지**(3채널 축소 금지) — Substack · Patreon · Reddit · OGS · Instagram · Threads · X · Discord (+ Gmail 발송).
- **`r/baduk` 제재 방어**: 스팸 밴 방지를 위해 **일반 바둑 글 댓글 선행 + 홍보 링크는 본문이 아니라 댓글 1줄 절제**.

---

## 8. 제작 파이프라인 · 모델 분담 · 토큰 운영 원칙 (2026-12-26 확정)

### 8-1. 자동 파이프라인 · 역할 분담 강제 & 필수 멈춤 지점 (Stop Gate)

호수당 **새 대화창 1개**(`Gemini Helium`으로 시작 권장)를 열어 *"제N호 만들어 줘"*라고 지시하면, 에이전트는 아래 분담 규칙을 강제 실행한다. 일괄 푸시 지시가 있더라도 **3단계 검수 통과 직후 반드시 1회 멈추고** 클로드 퇴고·Colab KataGo 분석 입력을 받는다.

- **Stop Gate 전(클로드 퇴고)**: **뉴스·개황 본문만** 담당한다(복기 해설 미작업 → 클로드 퇴고와 중복 0).
- **Stop Gate 직후 `3.5단계` 신설(2026-12-28)**: `KataGo` 팩트 추출(+ 룰 엔진 + 신정석 매칭) → `Gemini Neon (사고수준 High)` 3단 하이브리드 복기 해설 집필 + `moku` 검증.
- **4단계**: 검증 통과한 해설을 **`Gemini Helium`이 HTML·복기판에 주입·조립만** 담당한다.
- **병목 해결 (2026-12-28)**: ① 일간지 복기 `Gemini Neon (High)` 호출은 **1턴에 핵심 3~5장면 묶음 작성**으로 제한해 쿼터를 절약한다. ② 4컷 만화 글 콘티는 **`02_draft` 초안 단계에서 함께 생성**해 `Stop Gate` 1회로 통합한다.

| 순서 | 바통 파일명 | 담당 모델 (강제 분리) | 통과 조건 (Gate) |
| --- | --- | --- | --- |
| **1. 수집** | `01_facts.md` | **`Gemini Helium` (`Low`/`Medium`)** | 1차 출처 URL·날짜·수치 포함, Tier 1→2 기준. 미확인은 `"미확인"` |
| **2. 초안** | `02_draft_ko.md` / `02_draft_en.md` (+ `바둑 만화경` 4컷 글 콘티) | **`Gemini Helium` (`Medium`)** | 고정 6칸 + 확정 영구 양식 준수, 한·영 1:1 대응, 창작 금지. 4컷 글 콘티(컷별 상황·인물·표정·한/영 대사·인물 외형 특징)도 이 단계에서 함께 생성 |
| **3. 검수** | `03_review.md` | **`Gemini Neon (High)`** *(작성자와 분리)* | 팩트·없는 수/승률·출처·편집 메모·한/영 대조. `PASS`/`FAIL` 판정 |
| **★ 멈춤** | **Stop Gate (필수 1회)** | **사용자 개입 지점** | 에이전트가 **① 클로드용 순수 본문(뉴스·개황 본문만 — 복기 해설 미작업 → 중복 0) + ② `02_draft`에서 미리 만든 `바둑 만화경` 4컷 글 콘티(컷별 상황·인물·표정·한/영 대사·인물 외형 특징)** 전달 후 대기 (KataGo 분석은 Modal T4 GPU 기본 실행, 필요 시 Colab/Kaggle 백업 SGF 제공) → 사용자가 **클로드 퇴고본 + 콘티 승인**(+ 백업 시 `katago_analysis.json`) 반환. **콘티 승인 전 `image-generator` 실행 금지** |
| **3.5. 복기 해설 (Stop Gate 직후 신설)** | 복기 해설 초안(팩트 JSON + 해설) | **`KataGo` 팩트 추출(+ 룰 엔진 + 신정석 매칭) → `Gemini Neon (사고수준 High)`** | 3단 하이브리드 복기 해설 집필 + `moku` 검증. **일간지 복기는 1턴에 핵심 3~5장면 묶음 작성으로 제한해 쿼터 절약** |
| **4. 주입·조립** | `issue-NN-ko/en.html`, `substack-NN.md`, 복기판·사활판 | **`Gemini Helium` (`Low`/`Medium`)** | **검증 통과한 해설을 HTML·복기판에 주입·조립만** 담당. `inject_katago_review.py` 주입, `cid:` 없음, 공개 URL·배너·만화·총보 점검 |
| **5. 최종 확인·보고** | 채팅 최종 요약 1건 | 메인 에이전트 | **단계별 실제 사용 모델 명시** + PC/모바일 확인 결과 + `미확인` 항목 보고 (승인 시 푸시) |

- **역할 분담 강제**: 메인 창 모델이 `Neon`이어도 수집·초안·HTML 조립은 반드시 `Gemini Helium` 서브에이전트에 위임하고, 최종 보고에 각 단계 실제 사용 모델을 표기한다.
- **Claude 퇴고 규칙 (일간·월간 모두 적용)**: `Claude`는 자동 호출 불가이므로 Stop Gate에서 **HTML·표·출처 URL·수순표를 뺀 순수 본문만** 추출해 전달한다 — **뉴스·개황 본문만** 담당하며 복기 해설은 3.5단계에서 새로 집필하므로 겹치는 부분이 없다. 사용자는 새 창 1턴 단발로 퇴고해 돌려준다.
- **3.5단계 상세(2026-12-28 신설)**: Stop Gate에서 돌아온 클로드 퇴고본 + `katago_analysis.json` + 콘티 승인을 받은 뒤, `KataGo` 팩트 추출(+ 룰 엔진 + 신정석 매칭) → `Gemini Neon (사고수준 High)` 3단 하이브리드 복기 해설 집필 → `moku` 검증을 수행한다. 일간지 복기는 **1턴에 핵심 3~5장면 묶음**으로 요청한다.
- **병목 해결(2026-12-28)**: 4컷 만화 글 콘티는 `02_draft` 초안 단계에서 함께 생성해 Stop Gate 1회로 통합한다(`02_draft` ↔ Stop Gate 사이 추가 왕복 없음).
- **4컷 컬러 만화(`바둑 만화경`) 글 콘티 사전 검수 필수·실패 처리**: `image-generator`로 그림을 생성하기 **전에** 반드시 **글로 된 4컷 콘티**(컷별 상황·인물·표정·한/영 대사 + **등장인물 외형 특징: 연령대·헤어·안경·인상 등**)를 먼저 사용자에게 보여 주고 **승인을 받은 뒤에만** 이미지 생성을 실행한다. 실제 기사·선수가 등장하면 생성 캐릭터는 **그 선수를 닮아야 한다**(연령대·헤어스타일·안경·체형·알아볼 수 있는 특징 — 무관한 얼굴 금지, 스타일화 일러스트/캐리커처). 초상·저작권 안전을 위해 외형은 **텍스트로만** 깔끔히 기술하고 유료 월간지에는 언론사 보도사진을 넣지 않는다. 승인 후 `image-generator`로 **빈 말풍선 그림 1장 생성 → 한·영 대사 코드 후처리** → WebP/JPG 500KB 이하 압축한다. **`image-generator`가 503 용량 초과 등으로 실패하면 임의로 SVG/코드 그림으로 대체하지 말고 즉시 멈춰서 사용자에게 보고한다.** **고정 화풍 프리셋 (2026-12-28 확정)**: 호수마다 화풍이 흔들리지 않도록 **한지 미색 배경 · 동일 잉크 수채 톤 · 2×2 컷 비율 · 빈 말풍선 여백**을 1개 프리셋으로 고정하고, 실존 기사가 없는 비인물 날은 **고정 캐릭터(사범: 40대 잘생긴 동양인 남자 / 제자: 10대 예쁜 미국 소녀)**를 활용해 연재 느낌을 살린다. **콘티 검수·생성 흐름**: 평소에는 Stop Gate 때 **글 콘티 10초 검수 → 그림 1회 생성**(리롤 금지로 토큰 절약), 바쁜 날에는 에디터 지시 시 앤티그래비티가 자체 검수 후 즉시 생성한다.
- **자동 반려**: `03_review.md`가 `FAIL`이면 Stop Gate로 넘어가지 않고 최대 2회 자동 수정·재검수한다. 확인되지 않은 수순·승률·인터뷰는 지어내지 않고 `"미확인"`으로 남긴다.
- **웹 제미나이**: 파일·도구 연결이 없어 1회성 보조용으로만 사용한다.
- **쿼터 참고**: **Google AI Pro** 이상에서 역할 분담 시 주 5회 일간 + 월 1회 월간 종합 매거진 발행 감당 가능(**Ultra** 여유). 남은 쿼터는 **Settings > Models & Usage**에서 확인한다.

### 8-2. 대화창·기억·토큰 절약 원칙

- 새 대화창은 이전 대화 내용을 기억하지 못하지만, **`AGENTS.md`는 매 새 창에 자동 적용**되고 `.agents/skills/`와 프로젝트 파일들은 그대로 유지된다.
- 따라서 **한 대화창에 여러 호수를 이어 쓰지 않고, 호수별 1창**으로 운영하며 중간 결과물을 파일(`01`~`05`)로 넘긴다.

### 8-3. 설치된 로컬 스킬 & 인터랙티브 복기 해설판 스택

- 설치된 스킬(`.agents/skills/`): `go-commentary-master`(복기 해설 표준 파이프라인), `ui-ux-pro-max`(웹 UI), `ai-motion-studio`(CPU 전용, FFmpeg 계열), `sepia`(탈 AI 문체).
- **홍보 릴스 생성 스택 (`v3.1` 확정, 2027-01-01 개정)**: **`remotion` 제외** — **`/usr/local/bin/ffmpeg` + Python(`tools/build_promo_reel.py` [월·수·금 사활 3회] + `tools/build_nextmove_reel.py` [화·목 프로의 다음 한 수 5지선다 2회], 구축 완료) + 기존 `KaTrain` WAV 돌소리 + 간결한 자막/보이스오버** 사용(2019 인텔 아이맥 최적화). **주 5회 릴스 편성표 = 사활 3회(월·수·금) + 프로의 다음 한 수 2회(화·목)** (**4컷 만화 릴스 전면 폐기**). 하단 워터마크 없음.
- 인터랙티브 복기 해설판 기준 스택(상세 기준은 [AGENTS.md](AGENTS.md) 참고):
  - 독자용 웹 복기판: **`yewang/besogo`**(기보 뷰어) + **`yzyray/LizziePlayer`**(승률 그래프) + **`deebloo/go-board`**(돌 효과음) + 검증된 해설/변화도 (GitHub Pages 호환)
  - 분석 엔진: `SGF → KataGo` 2-pass(**Modal T4 GPU 기본** `tools/modal_katago.py` / Colab·Kaggle 백업) + `KaTrain`(MIT) `ScoreLoss` 실수 자동 선별 (`KaiQin04/kgteach` MCP/검증 참고)
  - **자연어 해설 엔진 스택 (2026-12-28 확정 — `EchoGo` 메인 제외 · 2027-01-01 도구 구축 완료)**:
    - **1단계 (수치·변화도 심판):** `KataGo` 2-pass(`tools/modal_katago.py` 기본, `2-pass + includeOwnership: True` / `tools/katago_colab_analyze.ipynb` 백업) + `KaTrain`(MIT) `ScoreLoss` 실수 자동 선별
    - **2단계 (결정론적 팩트 계산기):** 자체 Python 룰 엔진(`tools/go_rules_facts.py` — **구축 완료**, 활로·단수·따냄·연결·패·합법성 검증 + 정식 SGF 파서 내장) + `SabakiHQ/boardmatcher`(MIT)·`cbelsole/easygo`(MIT) 8대칭 기형·정석 태그 (`Kogo` 정석사전 영어 해설 원문은 상업 사용 금지, 수순 태그만 허용)
    - **최신 AI 신정석 DB & 정석 이름 태깅 (2단계 보강, 2026-12-28):**
      - **최신 AI 신정석 통계 DB:** `yusaaki/JosekiExtraction`(MIT) — `katago_training_joseki.sgf` 6,000+ / `katago_rating_joseki.sgf` 5,000+ 코너 정석 트리(10×10 코너 범위, `<45수`, 출현율 `≥1%`·`≥10회` 가지만 유지, 각 노드 `count`/`b_win`/`w_win`·`tenuki`(손 빼기) 포함; `katagoarchive.org` 최신 날짜로 재추출 가능)
      - **정석 이름 태깅:** `tools/joseki_match.py` + `tools/go_knowledge/`(**구축 완료**; `ai_joseki_names.json` 8대칭+흑백 반전 매칭, 한·영 명칭) + `SabakiHQ/boardmatcher`(MIT) 보조
      - **이름 없는 드문 AI 신정석 처리:** 고유 이름을 억지로 만들지 말고 *"AI 실전에 자주 나오는 삼삼 침입 변화"* 등 **모양·의도 중심의 평이한 설명**으로 풀기
      - **내부 누락 체크 참고:** `pasky/pachi`(`josekifix.sgf`, `fusekifix.sgf`, GPL-2.0)는 외부 배포가 아닌 **내부 점검용 참고 목록**으로만 사용
      - **제외/복사 금지:** `OGS Joseki Explorer`(공식 덤프 없음·상업 재배포 라이선스 없음), `JosekiSage`(CC BY-NC-SA 4.0 비상업), `Josekipedia`·`Sensei's Library`·`Kogo(2014)` 해설 원문 복사 금지
    - **초반 30수 정석 해설 워크플로우 (`$10` 맞춤 AI 기보 분석 PDF & 일간·월간 복기 공통):** 초반 1~30수 귀 모양을 `JosekiExtraction` 10×10 8대칭 매칭 → ① 어디까지 정석이고 몇 번째 수에서 벗어났는지 감지 + AI 출현율·승률 통계 병기 → ② `ai_joseki_names.json`/`Sabaki` 태그 부여 → ③ 탈선·선택 갈림길은 실제 전체 판 문맥 기반 `KataGo` 정밀 분석(PV·집수 차이)을 최종 심판으로 삼아 변화도 PNG + `Gemini Neon (High)` 하이브리드 3단 해설 작성. **아마추어 초반 조기 정석 탈선 폴백**: `yusaaki/JosekiExtraction` 매칭이 초반 30수 내 일찍 끊기면 *"정석 탈선"* 한 줄로 끝내지 말고, **즉시 `KataGo` 초반 집차 변동 + `Sabaki/boardmatcher` 기본 행마 태그(날일자·붙임·젖힘·끊음·호구)**로 자동 폴백해 *"왜 이 초반 행마가 느슨하거나 무리였는지"*를 해설한다
    - **3단계 (자연어 직접 집필 — 모델 강제):** 중국어→영어 2단 번역 없이 **`Gemini Neon (사고수준 High)`**가 계산된 팩트 JSON + 보드 정보를 바탕으로 **영·한 자연어 해설을 직접 작성** (수집·HTML 조립·파일 저장은 기존처럼 **`Gemini Helium`** 유지, 앤티 한도 절약 필요 시 계산된 팩트 텍스트를 웹 **`Gemini Hydrogen`**에 1회 복붙해 대체 가능)
    - **4단계 (환각 자동 차단 가드):** `misty-step/moku` 방식 자동 검증 가드(`tools/verify_commentary.py` — **구축 완료**; 엔진/계산기가 주지 않은 좌표·숫자 언급, 흑백 혼동, 합법성 불일치 자동 폐기 및 최대 2회 재생성)
    - **적용 범위(3곳 공통):** ① 일간지 결정적 대국 복기판 — 핵심 전환점 **3~5장면**(1턴 묶음 작성), `KataGo` 빠른 2-pass ② 월간지 심층 복기 4선 — 핵심 **15~25국면**, `KataGo` **`1,000+ visits`**, `ownership` + Human SL ③ **`$10` 맞춤 AI 기보 분석 PDF** — 30수 단위 10쪽+, 초반 정석 변화도 + 중·종반 승률 변동 승부처·참고 변화도, 1차 200~400 → 핵심 15~20국면 **`1,000~2,000 visits`**(기본, 필요 시 상향 가능), 발송 전 `tools/verify_commentary.py` 자동 검증 + 에디터가 가볍게 훑어본 뒤 발송
    - **확정 해설 문체 — 스토리텔링 훅(B) + 실측 팩트·AI 대조(A) 하이브리드(`RapaceGo` 3단 구조):** *"팩트가 하나도 없는 스토리텔링만은 금지(재미만 있음)"*, *"딱딱한 팩트·수치 나열만도 금지(재미없음)"*
      1. **첫 문장 (역설 훅·생동감):** 장면의 핵심 아이러니·긴장감을 한 문장으로 먼저 잡기 (예: *"단수를 잡는 수처럼 보이지만, 오히려 제 발등을 찍은 역습의 출발점이었습니다."*)
      2. **중간 (실측 팩트 + 이유):** 수순·최소 좌표·돌 개수/활로/단수·승률/집차 변화 등 **검증된 핵심 팩트**로 *"왜 이 수가 문제/묘수인가"*를 명확히 설명 (정적 PDF·월간지는 위 「정적 PDF·월간지 표기 3단 우선순위」 적용 — 수순 번호 우선, 좌표 남발 금지)
      3. **마무리 (AI 대조):** `KataGo` 최선 대안 + 집수 차이·다음 국면 전환으로 명쾌하게 맺기
    - **`EchoGo` 처리:** 실제 Colab 무료 T4 테스트에서 JSON 되풀이 딱딱한 로봇 요약체·보드 미표시 `B位` 착각·8GB 다운로드 부담 확인 → **메인 해설 파이프라인에서 공식 제외**(과거 테스트 기록/교훈으로만 간략 명시)
    - **보강 아키텍처:** **`KaiQin04/kgteach`** (stdio MCP·수순 합법성 검증·Human SL 기풍 비교·지식카드 훅 — MCP/검증 참고용 유지), **`wimi321/GoAgent`** 참고 (바둑판 스크린샷 + 지식카드 + 해설 밀도 조절 `minimal`/`branch`/`detailed`/`caution`), **`nebulaeyes1456/GoCoachAI`** 참고 (국소 사활 판정 — 무조건 삶 / 패 / 빅 / 죽음 / 손 빼기 `tenuki`)
    - **데이터셋 라이선스 메모:** `LoGos`(CC BY-NC 4.0)·`PAGE`(CC BY-NC-SA 4.0)·`Go Game Guru`(Other)는 비상업/주의로 배제, `kgteach`(`MITNC-1.0`, Anthropic 외 제3자 상업 사용 가능)는 MCP/검증 참고용 유지. `Kogo` 정석사전 영어 해설 원문은 상업 사용 금지(수순 태그만 허용). `yusaaki/JosekiExtraction`·`SabakiHQ/boardmatcher`는 MIT(출처 표기). `pasky/pachi`(`josekifix.sgf`·`fusekifix.sgf`, GPL-2.0)는 외부 배포 없이 내부 누락 점검 참고용으로만 사용. `OGS Joseki Explorer`(공식 덤프 없음·상업 재배포 라이선스 없음)·`JosekiSage`(CC BY-NC-SA 4.0 비상업)는 제외, `Josekipedia`·`Sensei's Library`·`Kogo(2014)` 해설 원문은 복사 금지.
    - **릴스 규칙 통일 (2027-01-01 개정 — `PROMO_RULES.md`·`AGENTS.md`와 3문서 일치)**: **4컷 만화 홍보 전면 폐기(`AI slop` 반발 방지)** → **일간 자동 릴스(`promo/`)는 오직 `오늘의 사활` + `프로의 다음 한 수(Next Move)` 2종 전용(AI 승률 낭독 금지)**, 명국·월간지 특집 릴스만 별도 수동 기획 예외.
  - 사활 보조: `yanshuran/opentsumego` + 무료 일간지·릴스 한정 `Go Game Guru 420`(유료 월간지는 MIT·퍼블릭 도메인·CC BY만 엄격 분리; `kgteach`는 `MITNC-1.0`('No Claude' — Anthropic 외 제3자의 상업 사용 가능) 참고)

### 8-4. 실행 안전 원칙

- 요청 없는 선실행, 기존 파일 덮어쓰기, 이메일 발송(Gmail 플러그인 연결: `editor.gofellow@gmail.com`), GitHub 푸시는 **사용자가 명시적으로 요청한 경우에만 실행**한다.

### 8-5. 도구·스킬·웹 자산 구축 현황 (2027-01-01 기준)

- **스킬 (구축 완료)**: `.agents/skills/go-commentary-master/`, `ui-ux-pro-max`, `ai-motion-studio`, `sepia`
- **도구 (구축 완료)**:
  - `tools/modal_katago.py` — **Modal T4 GPU 기본 2-pass KataGo 백엔드**(`includeOwnership: True`, `min_containers=0`·`single_use_containers=True`)
  - `tools/go_rules_facts.py` — 자체 Python 바둑 룰 엔진(활로·단수·따냄·패 팩트 JSON) + 정식 SGF 메인 브랜치 파서 내장
  - `tools/joseki_match.py` + `tools/go_knowledge/` — `yusaaki/JosekiExtraction` 10×10 8대칭 매칭 + 현대 신정석 DB
  - `tools/verify_commentary.py` — `moku` 방식 환각 자동 차단
  - `tools/build_promo_reel.py` — `ffmpeg` 기반 월·수·금 `오늘의 사활` 9:16 홍보 릴스 생성기 (`remotion` 제외)
  - `tools/build_nextmove_reel.py` — `ffmpeg` 기반 화·목 `프로의 다음 한 수` 5지선다 비교 9:16 홍보 릴스 표준 생성기 (`nextmove-*.json` + 보이스오버 MP3/WAV + KaTrain WAV 돌소리 자동 믹싱)
  - `tools/build_review_pdf.py` — 맞춤 기보 해설집 PDF 생성 스크립트
  - `tools/nextmove_template.html`, `tools/inject_katago_review.py`
- **웹·운영 자산 (구축·배포 완료)**:
  - `index.html`, `links.html`, `links.json`, `custom-review.html` (국·영문 플립북 동적 전환 `_v2.pdf`+`pages/` & `_v2_en.pdf`+`pages-en/`, 영문 `bmc_shop_cover.jpg`), `tsumego-archive.json`, `robots.txt`, `sitemap.xml`, `assets/banners/web_edition_banner_en.jpg` & `ko.jpg`, `해설집/{주문,제작,발송완료}/`
- **향후 구축 대상 (잔여 1건)**:
  - 월간 Print PDF 자동 조판 템플릿(분량 유동 — 창간 후 월간 1호 제작 시 완성)

## 2027-01-01 확정 영구 운영 규칙
- **BMC 링크 엄격 분리**: 후원 홈(`https://www.buymeacoffee.com/editorgofellow`)과 맞춤 기보 해설집 Shop 직접 결제(`https://buymeacoffee.com/editorgofellow/extras/checkout/a3963931-d8aa-4279-8a9c-2f12766a75a5`)를 엄격히 분리해 사용한다.
- **맞춤 해설집 주문 폴더 흐름**: `해설집/주문/`(에디터가 결제 확인된 SGF 배치) → `해설집/제작/<수령이메일>/GoFellow_Review_<바둑ID>.pdf`(앤티그래비티가 Modal T4 + `go-commentary-master` + `build_review_pdf.py`로 PDF 생성; 고객 QR 복기판 HTML은 별도 웹 폴더 `custom-boards/`에 호스팅) → 에디터 확인 후 지시 시 **뮤즈가 Gmail 발송(`To:` = 폴더명) + 구글 시트 `🟢 발송완료` 표기 + `해설집/발송완료/` 이동(이동 후 5일 경과 폴더 휴지통 삭제)**. *(※ 단, 웹/코드·Git 저장소 본체 파일은 여전히 뮤즈 쓰기 금지·읽기 전용 유지 — 오직 `해설집/` 주문·제작·발송완료 폴더 정리만 예외 허용!)*
- **맞춤 해설집 카피 원칙**: `12쪽`/`12-page` 및 범용 `AI` 표현을 금지하고 `KataGo` + 자연스러운 편집 문구만 사용한다. CTA 버튼에서는 `$10`을 빼고, `custom-review.html` 내 단일 `$10 Launch Price` 스펙 배지로만 가격을 표기한다.
- **일간지 웹 UX 표준**: Section 02 직하단 독립 `Buy Me a Coffee` 후원 바(`.bmc-support-bar`, 하단 해설집 카드에서 제거), 클릭형 `<button>` GA4(`poll_vote`) 웹 독자 투표 **1회 클릭 후 영구 잠금**(`hasVoted` 가드 + `disabled` + `pointer-events: none` + `localStorage` 새로고침 유지), 6개 섹션 우측 `↑ 목차`/`↑ Contents` 링크 + 우하단 플로팅 탑(`↑`) 버튼 + 모바일 상단 안내(`PC로 보시면 보다 편하게 보실 수 있습니다`), 전 페이지 스폰서 배너 **옵션 ③**(`SPONSOR · Go Fellow와 함께할 바둑 파트너를 기다립니다 · 제휴 문의 →` / `SPONSOR · Partner with Go Fellow to reach global Go players · Inquire →`).
- **4컷 만화 캐릭터 표정·포즈 변화 강제 규칙**: 고정 남성 캐릭터(사범)가 4컷 내내 같은 '온화한 미소'·동일 정면 포즈로 굳어 있지 않도록, 콘티(`02_comic_storyboard.md`)와 `image-generator` 프롬프트에 **4컷 각각의 뚜렷하게 다른 표정(호기심·활짝 웃음·황당/식은땀 난감·능청스러운 반미소 등)·시선·고개 각도·손동작 변화**를 명시적으로 차별화해 지시한다(**동일 표정 반복 금지**). 생성 직후 4컷 표정 변화를 육안 검수해 표정이 고정돼 있으면 재생성한다.
- **홍보 도구 `바둑 만화경`(4컷 만화) 전면 폐기 & 홍보글 `**` 금지·탈-AI 원칙 (2027-01-01 확정)**: SNS·릴스·커뮤니티(Reddit·OGS·Discord·IG·Threads·X·Substack Notes)에서 AI 생성 4컷 만화가 `AI slop`으로 역효과를 내므로 **홍보 도구로 바둑 만화경(만화 릴스·만화 캐러셀·만화 JPG 업로드) 활용을 전면 폐기**하고 **오직 `오늘의 사활` + `프로의 다음 한 수` (+ 복기 기보 PNG)**만 사용한다. 모든 홍보글 본문에서 **마크다운 `**` 전면 금지**, em-dash(`—`) 남발·불릿 홍보 템플릿·AI 마케팅 어투를 금지하고 실제 바둑인이 직접 쓴 담백하고 짧은 사람 문체로만 작성한다.
- **호수 완료 시 `마케팅팀장(뮤즈)` 초정밀 지시 스크립트 작성 의무 (모호함 0% 원칙)**: 매 호 제작 및 GitHub Pages 푸시 완료의 **필수 마지막 단계**로, 뮤즈가 사소한 부분에서도 헤매거나 헷갈리지 않도록 **완전 자기완결형 초정밀 실행 스크립트**(`promo/YYYY-MM-DD/MUSE_PROMPT.md` 저장 + 채팅 복붙 블록 출력)를 작성한다. ① `"READY_TO_POST.md 참고"` 같은 간접 참조 금지 — **채널별 제목·본문·캡션·댓글·UTM URL을 스크립트 안에 100% 인라인 기재** ② `"A 또는 B"`, `"(선택)"` 금지 — **채널당 단일 절대 파일 경로·내용·길이(초) 지정** ③ 접속 URL·입력 칸 이름·클릭 순서·멈춤 지점(`Draft 저장` / `게시 직전 대기`)·금지 경계를 단계 번호로 명시 ④ **교체·수정 지시 시 "반드시 기존 본문·게시물·첨부 파일을 먼저 완전히 삭제(비워짐 확인)한 뒤 새로 넣기 — 이어 붙이기·중복 게시 절대 금지"**를 최상단과 각 단계에 필수 명시한다.
- **릴스 파일명 날짜·호수·유형 명시 강제 규칙 (`reel_today.mp4` 폐기)**: 뮤즈 혼동 방지를 위해 모든 홍보 미디어 파일명에 **발행 날짜·호수·유형**을 포함한다(`promo/YYYY-MM-DD/reel_YYYY-MM-DD_issueNN_tsumego.mp4` 또는 `reel_YYYY-MM-DD_issueNN_nextmove.mp4` / `_quiz.mp4`; **제2호부터 `*_comic*.mp4` 전면 금지**). `MUSE_PROMPT.md`에는 ① **Substack `Continue / Publish / Send` 클릭 절대 금지 (`Draft saved` 화면 캡처 후 무조건 정지)** ② **업로드 전 `YYYY-MM-DD` 날짜 폴더 전체 경로 확인 + 인스타 비율(`원본`/`9:16`) 미리보기 캡처 필수** ③ **홍보 본문 `**` 0건 및 탈-AI 사람 말투**를 반드시 지킨다.
- **3중 재발 방지 QA 게이트 & 마스트헤드·스폰서 고정 규칙 (2027-01-01 확정)**:
  - **공식 마스트헤드**: 모든 일간지 웹·복붙 HTML·MD 상단 배너는 반드시 정식 4:1 풀블리드 **`https://thegofellow.com/assets/banners/masthead_banner_4x1.jpg`**만 사용한다 (`go-fellow-banner-reddit-4x1-3.png` 사용 금지).
  - **Substack·블로그 스폰서 광고 자리 & 이미지 링크 증발 방지 3중 잠금**: `substack-paste-*`·`blog-paste-*` 하단에 전용 `data-sponsor-slot="daily-wide"` (`600×125`, `SPONSOR_AD_SLOT` 마커)를 배치하고, Substack 에디터가 복붙 시 `<a href><img></a>` 링크를 지우는 문제를 원천 차단하기 위해 ① 웹 에디션 배너 이미지 바로 아래 **독립 텍스트 링크(`utm_medium=web_banner`)**를 필수 병기(`preflight_issue_qa.py` 자동 검사) ② `MUSE_PROMPT.md`에 배너 이미지 `⋯` → **`Add link`** 수동 연결 단계 고정 ③ **`Preview`에서 5대 핵심 링크 작동 확인** 후 `Draft saved` 정지를 강제한다.
  - **1차 통합 검증(`tools/preflight_issue_qa.py`) + 2차 Git `pre-push` 자동 차단 훅(`.githooks/pre-push`) + 3차 푸시 후 라이브 `HTTP 200` 확인(`--check-live`)**: 에셋 Git 추적·로고 `https://thegofellow.com/`·푸터 `Published by Euchites · Seoul`·사활판/복기판 인터랙션·스폰서 3자리 규격·날짜+호수 릴스·`MUSE_PROMPT.md` 안전 2줄을 기계적으로 통과해야만 푸시 및 뮤즈 전달을 허용한다.
- **사활판·복기판 인터랙션 자동 검증 의무 (`tools/verify_tsumego_board.py` + `tools/verify_review_board.py` 통과 필수)**: 이전 호 HTML 복제 잔재(오답 폴백 좌표·`alt`/`trap` 키 하드코딩 크래시·`viewBox` 잘림·옛 수순 번호 잔재)를 원천 차단하기 위해 단순 페이지 로드 확인만으로 통과 처리 금지 — 매 호 발행·푸시 전 반드시 `tools/verify_tsumego_board.py`, `tools/verify_review_board.py`, `tools/verify_html_assets.py` 3종 모두 **`PASS`**를 확인한 뒤에만 발행·푸시한다.
- **외부 참고 사이트 & 향후 협업 후보 — `세계바둑` (`https://baduk.life`, 소개: `https://damoang.net/made/2`, 2026-12-30 공개)**:
  - **개요**: 1939년~현재 한·중·일·대만 프로 대국 34만+건, 기보 10만+건, 기사 2,600+명, 상대전적·통합 랭킹·사활 2,165개·시대 지도·뉴스를 무료·무로그인 제공하는 바둑 DB (`한국어·중국어·일본어` 지원, **영어 미지원**).
  - **포지션 & 활용 원칙**: 기록·DB 아카이브(`baduk.life`) vs 영미권 일간 저널·KataGo 해설·스토리·4컷 만화(`thegofellow.com`)로 역할이 완전히 상호보완적. **무단 크롤링·스크래핑·데이터 추출 절대 금지** — 1차 팩트 교차확인 및 UI·정보 구조·모바일 UX 벤치마킹 참고용으로만 사용하고, 추후 제작자에게 **정식 영문권 교류·상호 링크 협업** 제안 후보로 관리한다.
  - **UI·모바일 UX 벤치마킹 메모 (2027-01-01 확인)**: ① 무거운 카드 그림자 대신 1px 헤어라인·타이포 중심의 브로드시트 신문형 레이아웃 + `"오늘의 바둑사"` 위젯 ② 모바일 사활판에서 문제 제목·차례(`흑선/백 차례`)를 바둑판 **위**에 배치하고 바둑판을 가로 풀폭으로 키워 터치 정확도 확보 + `시점 돌리기`(8대칭) 기능 ③ 글자 크기 토글(`가`), 가로 스크롤 서브 탭·하단 고정 탭 바 및 표 가로 스크롤 래퍼로 `390px` 오버플로 방지.
- **발행 시각·푸터·구독 바 카피 & `Pro's Next Move` 파이프라인 (2027-01-01 최종 확정)**:
  - **발행 시각**: 평일(월~금) 오전 8시(미국 동부 기준, `8:00 AM ET`). 푸터 표준: **`Published by Euchites · Seoul`**.
  - **구독 바 확정 카피**: 일간지 `세계 바둑 소식을 메일로 받아 5분 동안 읽어보세요` / `Read Global Go News in 5 Minutes — Straight in Your Inbox` (`사활·행마` 명시). 보드·링크 허브 `Go Fellow는 평일(월~금) 오전 8시(미국 동부 기준), 5분으로 간추린 세계 바둑 소식을 전해 드립니다.` / `Go Fellow delivers a 5-minute global Go brief every weekday at 8:00 AM ET.`.
  - **재사용 `Pro's Next Move` 파이프라인**: `tools/modal_nextmove.py` (2-phase 6수 화면 내 로컬 롤아웃) + `tools/nextmove_template.html` (실사 SVG + `assets/sounds/katrain_embedded_mp3.json` 내장 오디오, `pvStep > 0` 시 A~E 마커 숨김, **바둑판 위 후보수 `A~E` 기호에 원(circle)·채움 배경 자체 전면 금지 → 원 없이 빨간색(`#A83226`) 굵은 알파벳(`A~E`)만 직접 표기**, PC 스폰서 좌측 바둑판 하단 와이드 배치) + `tools/build_nextmove_page.py` + `tools/verify_nextmove_board.py` (`<circle>` 0개 자동 검증 강제).
  - **`〈어떻게 될까?〉` (`What If?`) & 3종 아카이브 슬라이더 표준 (2027-01-02 확정)**: 금요일 정규 연재 및 수시 답변본을 `whatif-archive.json`에 누적(상단 순수 해설 + 하단 표준 아카이브/구독/해설집/스폰서 배치). 3종 보드 하단은 모두 **좌/우(`‹` `›`) 화살표 가로 카드 슬라이더**로 통일(`tsumego-archive.json` · `nextmove-archive.json` · `whatif-archive.json`).
  - **순수 귀/변 사활·침입(`<어떻게 될까?>` / `What If?`) KataGo 분석 철칙 (2027-01-02 확정)**: 절대로 빈 19×19 판에 5점만 올려놓고 분석하지 말 것(빈판 사석 탈출·외곽 `tenuki`로 오답 발생). 반드시 바깥이 정리된 중반 정착판 + 순수 귀 사활 봉쇄판으로 `includeOwnership: true` 교차 검증해 실제 생사(`own(C17)` 부호)와 순수 국부 수순을 확인한 뒤에만 해설·도면을 제작한다. **인접선(`H`선 등)에 화면에 보이지 않는 가짜 흑벽 설치 절대 금지 — 반드시 바깥 먼 거리(`K`선/8선 밖)만 정착시켜 대상 귀·변(`A..J, 10..19`)을 완전히 개방한 19×19 판에서 뽑고, 최종 수순은 육안으로 탈출구(`E17`/`G16` 등)·인간적 타당성을 검수한다.** **모든 `What If?` 보드에는 어느 수순에서나 자유롭게 이어 두어볼 수 있는 `Play Out / 직접 두어보기`(따냄·자충·단순패 검사 + Undo/Pass/복귀) 모드를 기본 탑재한다.**
  - **전 페이지 기본 언어 영문(`en`) 고정 (2027-01-02 확정)**: 모든 웹 페이지·인터랙티브 보드는 별도 쿼리 없이 열면 항상 영문(`en`)이 먼저 표시되고 `<html lang="en">`·영문 `<title>`을 기본으로 사용한다. 국문은 `?lang=ko` 또는 우측 상단 `KO` 토글로 전환한다(국문 일간지·블로그 보드 링크에는 `?lang=ko` 부착).
  - **3종 인터랙티브 보드 공통 KaTrain 내장 오디오 표준**: 복기판·사활판·프로의 다음 한 수 모두 `<script id="katrain-audio-b64">` 내장 MP3 + `ctx.resume().then(...)` 비동기 대기 + 전역 `pointerdown`/`keydown`/`touchstart` `unlock()` 적용 (`tools/verify_html_assets.py` 자동 검증 강제).
  - **홍보 링크 직행 딥링크 철칙 (대문 링크 금지, 2027-01-02 확정)**: 프로의 다음 한 수·사활·복기 승부처 홍보 시 절대 대문(`thegofellow.com/`)을 걸지 말고 반드시 해당 바둑판 직행 짧은 영문 주소(`https://thegofellow.com/nextmove/?utm_source=...`, `/tsumego/?utm_source=...`, `/review/?utm_source=...`)를 걸어 사용자가 문제를 풀며 바로 유입되게 한다(매 호 `nextmove/index.html`·`tsumego/index.html`·`review/index.html` 동기화).
