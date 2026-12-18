# Go Fellow · 돌벗 — 프로젝트 정리본 (Antigravity 작업용 브리프)

> 이 문서는 AI 코딩·라이팅 에이전트(Antigravity)가 `Go Fellow · 돌벗` 프로젝트의 현황을 바로 파악하고, 아래 "앤티그래비티에게 바로 시킬 작업 목록"을 즉시 수행할 수 있도록 확정된 내용만 모은 정리본이다.
> 작성 기준일: 2026-12-05 (확정 사항 기준). 표시가 없는 항목은 모두 사용자·팀이 확정한 내용이다.

---

## 1. 프로젝트 개요 (Overview)

- **이름**: `Go Fellow · 돌벗`
- **목표**: 영미권 독자(주 타깃: **미국 40대 남성 바둑 팬층**)를 겨냥한 **바둑 데일리 뉴스레터 + 주간 유료 기보 분석 저널**
- **확정된 플랫폼 구성**: **무료 + 유료 2단뿐**이다.
  - **무료 데일리 뉴스레터** — Substack
    - 주소: `https://gofellow.substack.com`
    - 계정: `pseudo.euchites@gmail.com` (이메일 매직링크 로그인, 비밀번호 없음)
    - 로고·소개·`게임` 카테고리는 설정 완료. 레이아웃·소셜·가격·첫 포스트는 미설정.
  - **유료 주간 분석 (매주 월요일)** — Patreon
    - 주소: `patreon.com/gofellow` (페이지 개설 시점은 사용자가 추후 결정)
    - 잠정 가격: **$9.99/월** — 최종 가격 및 오픈 시점은 추후 결정 사항
- **폐기된 것들 (다시 제안하지 말 것)**:
  - 3단 티어, 라이브 방송, 90일 계획, KPI, 강의 판매, 기보 판매, `baduk.news` 필진 등록, 사업 철수 논의 등 — 모두 폐기됨. "그냥 무료판이랑 유료판 딱 2개"가 원칙이다.
- **역할 분담 참고**:
  - 콘텐츠 원고·초안: `@euchites23`(못) 쪽에서 작성, GitHub 호스팅·메일 발송·문체/품질 검수를 본체(섬)와 사용자가 담당.
  - 사용자는 **한글 검수본**을 읽고 고친 뒤 영문판 발행을 결정한다.
  - 수정 사항은 중간중간 보고하지 말고 **다 살핀 뒤 한 번에** 정리해 처리한다.

---

## 2. 확정된 콘텐츠 구성 규칙

### 2-1. 무료 데일리판 — 고정 5칸 레이아웃

매일 같은 순서로 다음 5칸을 고정한다.

1. **오늘의 결정적 대국**
2. **4권역 브리핑** — 한국 / 일본 / 중국 / 세계
3. **어제의 대국 결과**
4. **오늘의 대국 일정**
5. **오늘의 사활 / 다음 한 수** — 난이도는 **중·고급**

**+ '한 판 따라가기' (기보 총보)**
- **1수부터 마지막 수까지 단일 연속 표**로 전부 싣는다. **50수 단위 등으로 끊지 말 것.**
  - 예: 제1호 주장전은 **1~262수**를 한 표에 연속으로 수록.
- **SGF 다운로드 링크**와 **바둑판 PNG**를 첨부한다.
- 한글 검수본과 영문 발행본은 **구조와 내용이 동일**해야 한다. (한글판은 검수를 위한 대조용, 발행은 영문판.)

### 2-2. 유료 주간판 (Patreon) — 매주 월요일

**복기판 품질 기준 (전 복기판 필수):**
- 복기판마다 **수 해설 20개 이상**
- **승률 흐름** 제시
- **참고도(변화도)** 필수 포함

**배포 방식:**
- Patreon 글에는 HTML·iframe 복기판을 직접 넣을 수 없다.
- 따라서 **외부 대화형 복기판 HTML(GitHub Pages 호스팅) 링크**를 연결한다.
- **매주 바뀌는 비밀번호**를 그 주 유료 글에만 기재한다. (고정 비밀번호 금지 — 공유 방지 목적)

**소재 구성 (후보/연재):**
- 바둑TV 승리자 인터뷰 요약 — **자막/오디오 확인 필수**. 자막이 없고 오디오를 들을 수 없으면 지어내지 말고 한계를 명시한다. (다른 매체 인용으로 대체하지 않는다.)
- 이주의 기보 3판
- 이주의 기사·만화 컷
- `바둑의 역사` — **격주 연재**
- 바둑 판타지 소설 — **격주 연재**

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
- GitHub Pages 기본 URL: `https://pseudoeuchites.github.io/go-fellow-assets/`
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
- 공개 URL 형식: `https://pseudoeuchites.github.io/go-fellow-assets/issue-01/<파일명>`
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
- 공개 URL 형식: `https://pseudoeuchites.github.io/go-fellow-assets/patreon-01/<파일명>`
- 패트리온 1호 원고·검수 자료(워크스페이스 `downloads/`):
  - `patreon-01-ko-reviewed.md`, `patreon-01-en-reviewed.md`, `patreon-01-review-notes.md`
  - 4컷 만화 원본: `patron-01-comic-1-en.png`, `patron-01-comic-1-ko.png`, `patron-01-comic-2-en.png`, `patron-01-comic-2-ko.png`

### 4-3. `webtoon/` — `바둑의 역사` 웹툰 10장(40컷)
- 전체 **10장(40컷)**으로 완결. (9번 장 2컷 문구가 약간 다른 것은 샘플 단계라 넘어간 사항.)
- 저장소 `webtoon/` 폴더에는 뒤쪽 장 이미지 `panel-7.png` ~ `panel-10.png`가 호스팅되어 있다. 앞쪽 `panel-1.webp` ~ `panel-6.webp`는 아직 저장소에 올라가 있지 않으므로(2026-12-05 확인 기준) 워크스페이스 로컬 `downloads/webtoon/`에 있다. 웹툰 전체를 쓰려면 `panel-1`~`panel-6`을 같은 `webtoon/` 폴더에 올려야 한다.
- 공개 URL 형식: `https://pseudoeuchites.github.io/go-fellow-assets/webtoon/<파일명>`

---

## 5. 앤티그래비티(Antigravity)에게 바로 시킬 작업 목록

아래 작업을 순서대로 처리한다. 모든 한글·영문 쌍은 **1:1 대응**을 유지한다.

### 작업 1 — `issue-01` 본문 전면 리라이트
- `issue-01` 한글 검수본과 영문 발행본 본문을 **영미권 웹진·신문기사체 톤**으로 전면 리라이트한다.
- 한글 검수본 + 영문 발행본이 **1:1 대응**(구조·내용 동일)하도록 맞춘다.
- 수식어·번역투 제거, 사실 위주 간결한 문장.
- 고정 5칸 레이아웃과 5개 항목명, '한 판 따라가기' 단일 연속 표(1~262수), SGF 링크·바둑판 PNG 첨부를 유지한다.
- 불필요한 한국식 급수 병기를 제거한다.
- 사진·문제 자료에 출처 한 줄을 표기한다.

### 작업 2 — `patreon-01` 본문 전면 리라이트
- `patreon-01` 한글·영문 본문을 영미권 웹진 톤으로 전면 리라이트한다(한글 검수본 + 영문 발행본 1:1 대응).
- 바둑TV 승리자 인터뷰 요약은 자막/오디오 확인 가능한 내용만 쓰고, 확인 불가 부분은 지어내지 말고 한계를 명시한다.
- 외부 대화형 복기판 HTML 링크 + 그 주 전용 비밀번호 안내를 유지한다.
- `바둑의 역사` 격주 연재, 바둑 판타지 소설 격주 연재, 이주의 기보 3판, 이주의 기사·만화 컷 구성을 반영한다.

### 작업 3 — 편집자 내부 메모·중복 문구 제거
- 두 호의 모든 원고에서 편집자용 내부 코멘트/메모(예: 인용 지침성 문구)와 중복 문구를 찾아 전부 제거한다.
- 독자가 읽는 본문에는 발행용 문장만 남긴다.

### 작업 4 — 패트리온 1호 복기판 4종 기준 충족 점검
대상: `patreon-01/index.html`, `review-01-park-iji.html`, `review-02-fukuoka-ichiriki.html`, `review-03-ocheongwon.html`
- [ ] 복기판마다 **수 해설 20개 이상**인지 확인
- [ ] **승률 흐름**이 표시되는지 확인
- [ ] **참고도(변화도)**가 포함되어 있는지 확인
- [ ] **`182수 백 T4` 좌표**가 맞는지 확인
- 부족한 항목은 보강하고, 점검 결과를 표로 정리한다.

### 작업 5 — Substack 제1호 발행용 최종 파일 패키지 정리
- Substack 제1호(영문 발행본)에 바로 붙여넣을 수 있는 최종 파일 패키지를 정리한다.
- 포함: 최종 영문 본문(HTML/마크다운), 대응 한글 검수본, 사용 이미지 목록과 공개 URL, SGF 다운로드 링크, 사활 문제 링크, 출처 표기.
- 이미지가 GitHub Pages 공개 URL을 쓰는지, 깨진 `cid:` 참조가 남지 않았는지 확인한다.

---

## 6. 빠른 체크리스트 (발행 전 공통)

- [ ] 발행본에 내부 편집 메모·중복 문구가 없다
- [ ] 문체가 신문기사체/영미권 웹진 톤이다 (수식어·번역투 없음)
- [ ] 영문판은 직역이 아니라 웹진 톤으로 리라이트됐다
- [ ] 한글 검수본과 영문 발행본이 구조·내용 1:1 대응이다
- [ ] 무료판: 5칸 레이아웃(결정적 대국 / 4권역 브리핑 / 어제 결과 / 오늘 일정 / 사활·다음 한 수) 순서 유지
- [ ] 무료판: 총보가 1수~마지막 수 단일 연속 표 (50수 단위 분할 없음) + SGF 링크 + 바둑판 PNG
- [ ] 유료판: 복기판마다 수 해설 20개 이상 + 승률 흐름 + 참고도
- [ ] 유료판: 외부 복기판 HTML 링크 + 매주 바뀌는 비밀번호(그 주 글에만)
- [ ] 불필요한 한국식 급수 병기 없음
- [ ] 사진·문제 자료에 출처 한 줄 표기
- [ ] 인터뷰 영상 자막/오디오 확인, 확인 불가 내용은 지어내지 않고 한계 명시
- [ ] 이미지 URL이 `https://pseudoeuchites.github.io/go-fellow-assets/...` 공개 URL로 정상 작동

---

## 7. 참고 링크·경로

- Substack: `https://gofellow.substack.com`
- Patreon: `patreon.com/gofellow` (미개설, 개설 시점 미정)
- 자산 저장소: `https://github.com/pseudoeuchites/go-fellow-assets`
- GitHub Pages: `https://pseudoeuchites.github.io/go-fellow-assets/`
- 저장소 내 자산 폴더: `issue-01/`, `patreon-01/`, `webtoon/`
