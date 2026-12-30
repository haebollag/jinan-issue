# 진안 현안 따라가기 — issue.jin-an.kr

진안의 주요 현안을 **의견 없이 공식 기록과 보도 출처만 시간순으로** 정리한 타임라인 웹앱(PWA)입니다.
비용 0원(무료 GitHub 저장소 · Azure Static Web Apps Free)으로 돌아갑니다.

- 주소: <https://issue.jin-an.kr>
- 저장소: <https://github.com/haebollag/jinan-issue>
- 만든 곳: 지역청년문화 사회적협동조합 해볼락

## 중립성 4원칙 (화면에 그대로 적혀 있습니다)

1. **의견·해석·감정어 배제** — 중립적 사실 문장만 적습니다. 가치판단 표현은 데이터 검증기(`scripts/validate_data.py`)가 기계적으로 걸러냅니다.
2. **모든 타임라인 항목에 팩트 + 출처 링크** — 실제 웹 검색으로 확인한 출처만 등록합니다. 지어낸 날짜·인용·추측은 0건입니다.
3. **찬성 / 반대 / 행정(군청·군의회) 입장 병기** — 각 현안마다 확인된 공식 입장만 나란히 둡니다. 항목마다 출처 링크가 붙습니다.
4. **진안신문(`janews.co.kr`) 페이월 준수** — 본문을 옮기지 않고 **제목 + 날짜 + 원문 링크 + `구독자 전용` 배지**만 씁니다. 무료 공개 기사와 공공 1차 기록(군청 공지·나라장터·군의회 회의록)을 뼈대로 삼았습니다.

## 수록 현안 (2026-12-30 기준)

| id | 현안 | 상태 | 타임라인 | 출처(중복 제거) | 최신 기록 |
|---|---|---|---|---|---|
| `observatory` | 마이산 목조전망대 추진 (진안고원 친환경 목조전망대) | 진행 중 | 17건 | 20곳 | 2026-12-23 |
| `transmission` | 진안 송전탑(초고압 송전선로) 건설 갈등 | 진행 중 | 20건 | 29곳 | 2026-12-17 |
| `studentwelfare` | 진안학생복지회관·수학체험센터 건립 재검토 | 진행 중 | 12건 | 17곳 | 2026-12-07 |
| `hongsamspa` | 홍삼스파·홍삼빌과 하얏트 유치 | 진행 중 | 17건 | 29곳 | 2026-11-18 |
| `audit2026` | 2026년 진안군의회 행정사무감사 (제310회 제2차 정례회) | 완료 | 36건 | 69곳 | 2026-12-27 |

**카드 배치(정렬) 규칙** — `data/issues.json` 의 배열 순서와 무관하게 `index.html` 의 `sortedIssues()` 가 목록을 그릴 때 동적으로 정렬한다.
① **진행 중** 현안이 **완료** 현안보다 항상 위. ② 같은 묶음 안에서는 **마지막 업데이트(타임라인 최신 날짜) 내림차순** — 최신 업데이트가 위로 온다. ③ 날짜가 같으면 데이터 순서 유지.
2026-12-30 표시 순서: ① `observatory`(진행 중 · 2026.12.23) → ② `transmission`(진행 중 · 2026.12.17) → ③ `studentwelfare`(진행 중 · 2026.12.07) → ④ `hongsamspa`(진행 중 · 2026.11.18) → ⑤ `audit2026`(완료 · 2026.12.27).

출처 유형 배지: `공공`(군청·나라장터 등) / `의회`(진안군의회 회의록·방송) / `언론` / `구독자 전용`(진안신문).
상태 배지: `진행 중`(초록) / `완료`(슬레이트 `is-done` — 진행 중 현안과 한눈에 구분).
`audit2026` 은 공개 보도·의회 회의록·진안군의회 인터넷방송 기준으로 정리했으며, 시정 44·개선 219·검토 203 466건의 전체 목록이 담긴 결과보고서 원문(PDF·HWP)과 행정사무감사특별위원회 회의록(11.9~17)은 공개 자료에서 확인되지 않았다(2026-12-27 확인, 진안군의회 홈페이지 ‘행정사무감사 조치결과’ 게시판 등록글 없음 · 인터넷방송 ‘회의록 준비중’).

`audit2026` 의 **의원별 발언 균형 표기**: 행감특위 6명(손동규·한효임·이미옥·김민규·이명진·이루라)의 5분 자유발언·감사 질의·회의록 발언 중 공개 보도·회의록·인터넷방송에서 확인된 것만 타임라인 본문 앞머리에 **`[발언자: ○○○ 의원]`** 형식으로 표시한다(화면에서는 `.tl-speaker` 인디고 배지로 강조). 특정 의원만 부각되지 않도록 6명 전원에게 표기를 두었고, 확인되지 않은 부서별 질의는 지어내지 않았다.

**진안신문 행감 보도(구독자 전용, 2026-12-27 보강)**: 진안신문 자체 검색(`행정사무감사`·`이루라`·`진안군의회`·`홍삼스파`)으로 찾은 2026년 11~12월 행정사무감사 보도 9건(2026.11.15·11.23 지면)을 timeline 에 추가했다 — **본문·인용 0자**, 제목·게재일·원문 링크와 `[발언자: ○○○ 의원]` 표기만. 진안신문은 회원전용(로그인 필요)이라 원문 본문은 확인하지 않았고, 검색 결과에 공개된 제목·날짜·기사에 이름이 드러난 발언자만 표기했다. 이루라 의원이 진안신문에 보도된 행감 지적(11.9 기획홍보실·사회복지과, 11.11 민원봉사과·문화체육과, 11.12 농축산유통과, 11.13 농촌활력과·산림과)의 다수를 차지해 표기 수가 늘었고, 같은 지면에 보도된 한효임·이명진·이미옥·김민규 의원의 지적도 함께 넣었다. 이미 다른 매체로 수록된 11.17 관광과 홍삼스파 질의(진안신문 54791)는 같은 사건이라 중복 수록하지 않았다.

**observatory 의원별 찬반·우려 표기**: 목조전망대 관련 의원 발언을 `[발언자: ○○○ 의원]` 으로 표기한다 — 찬성 표결(김명갑·김민규·손동규 의원, 2025-06-17), 반대 표결·절차 지적(이루라·이명진 의원), 사전절차·주민의견 수렴·수익성·중복 우려(손동규·이루라·이명진 의원), 2026-11-13 산림과 행감의 이루라 의원 '전면 중단' 요구(진안신문). 확인된 발언이 없는 한효임·이미옥 의원은 넣지 않았다.

**진안신문 칼럼·기고 보강(2026-12-30)**: `studentwelfare` 에 진안신문 회원 전용 기사 3건을 타임라인에 추가하고 기존 54724 보도를 보강했다 — ① 2024-10-14 류영우 기자 「마이종합학습장에 '(가칭)진안학생복지회관' 설립」 (마이종합학습장=진안읍 전진로 3202-30, 시설비 183억·비품비 16억 등 199억여 원 투자) ② 2026-11-30 이성미 진안동부새마을금고 독자기고 「아이들의 시간은 기다려주지 않는다」 ③ 2026-12-07 이상훈 진안문화원 부원장 칼럼 「‘진안학생복지관’ 학생 안전과 접근성이 먼저」. 기존 2026-11-09 류영우 기자 「지금 져야 VS 접근성 재고해야」(10.31 포럼 보도, 54724)는 이미 10.31 포럼 항목 출처·찬성 입장에 있어 중복 항목을 만들지 않고, 확인한 부제·공개 발췌(전용태 도의원과 학부모 “이 시기를 놓치면 아이들은 떠난다” 조속 추진 요구)로 보강했다. 진안신문 54698(2026-11-09 윤일호 안천초 교사, 「아이들이 참된 행복을 누리는 공간이기를」)은 공개된 제목·부제·발췌가 교실 토론문화 이야기로 학생복지회관 언급이 없고 본문이 회원 전용이라 관련성을 확인할 수 없어 제외했다. 세 기사 모두 본문은 회원 전용이라 제목·부제·공개 발췌·원문 링크만 수록했다.

**위치 지도 카드(2026-12-30)**: 상세 화면 상단(탭 위)에 Leaflet 1.9.4(로컬 `assets/leaflet/`, CDN 없음) + OpenStreetMap 타일(`tile.openstreetmap.org`, `_headers` CSP img-src 허용) 지도 카드를 `studentwelfare`·`observatory`·`transmission` 3개 현안에 추가했다. 좌표는 추측하지 않고 Kakao Map·Google Maps 지오코딩/장소 검색으로 확인했다 — ① `studentwelfare`: 예정 부지(마이종합학습장·진안영어체험학습센터, 진안읍 전진로 3203-30 / 지번 정곡리 16-8) 35.783688,127.413027 (Kakao·Google 장소 '마이종합학습장'), 비교 기준점 진안초등학교(35.790966,127.423591)·진안군청(35.791772,127.424865)·진안중학교(35.800677,127.418479) — 직선거리 각 약 1.25km·1.4km·1.95km. 도로명주소는 공공데이터·학교 공식 주소가 3203-30이며 진안신문 기사 표기(3202-30)와 다르다는 사실을 지도 카드에 명시했다. ② `observatory`: 설계공모 공고(진안군 공고 제2026-1146호)의 사업 대지 군하리 253-8·단양리 252-1(월랑공원·성뫼산, 19,878㎡) 두 필지 중심 35.786839,127.425108에 확정 핀 + 면적 등가 원(반경 약 80m). ③ `transmission`: 노선(선)은 그리지 않고, 미확정 검토 대역을 리·면 중심 반경 약 2.5km 반투명 원으로만 표시 — 신정읍-신계룡 345kV는 부귀면 오룡·궁항·봉암·황금·거석, 정천면 봉학리, 주천면 대불·무릉리 8개 리(한전 2024-08-29 설명회 기준, Kakao 지오코딩), 신장수-무주영동 345kV는 최적경과대역 '장수-금산안'의 동향면·안천면·진안읍 3개 읍면(2026-12-17 입지선정위원회, 세부 리 미공개)으로 읍면 중심 표시, 신임실-신계룡은 2026-10 기준 진안군 전역 포함·마을 미정이라 지도 영역 없이 범례 한 줄로만 표시. 각 카드에 확정/예정/미확정 배지, 주의 문구, 범례, 카카오맵·네이버지도 크게 보기 링크(새 창 + rel=noopener noreferrer), 좌표 출처를 넣었다. 타일 로드 실패 시 안내 문구(`#mapTileWarn`)와 Leaflet 미로드 시 fallback(`#mapFallback`)을 표시한다. sw 캐시 v10→v11.

**송전탑(`transmission`) 대개편(2026-12-30)** — 와이어플로우 v1 + 회의록 보기 요청 반영. 상단의 자체 반투명 원 11개 Leaflet 지도(`transmission.map`)는 제거하고, ① 헤더 + 한 줄 요약(`overview.headline` "진안엔 송전선로 1개가 아니라 신설 3개 + 증설 1개가 동시에 진행 중이에요.") → ② **4개 노선 한눈 현황판**(`overview.routes` 4장: 9차 신정읍-신계룡 목표 2029 `● 대역 → ● 후보노선 → ◉ 최적경과지(안) → ○ 착공`·부귀·주천 / 10차 신임실-신계룡 목표 2030 `● 대역 → ◉ 후보경과대역 → ○ 경과지 → ○ 착공`·11개 읍·면 전역 / 10차 신장수-무주영동 목표 2031 `● 대역 → ◉ 최적경과대역 → ○ 후보경과지 → ○ 착공`·동향·안천·진안읍 3개 읍면 10개 리 / 11차 신장수-신옥천 목표 2031 증설 = 기존 선로 용량 증대·진안·안천·동향 3개 읍면) → ③ **공식 지도 · 회의록 바로가기**(`overview.official` 두 소그룹: 🗺️ 지도·사업자료 3개 = 진안군청 11/06 최적경과지(안) 결정 결과 dataSid=217300 · 진안군청 09/30 주민보고회 자료 PDF dataSid=216279 · 한전 국가기간전력망(k-gridinfo.kr) / 📋 입지선정위원회 회의록·결과 5개 = 금산군청 송전선로 게시판 050413 · 금산군청 신정읍-신계룡 회의록(31쪽)·2구간 확대지도 게시물 · 금산군청 신임실-신계룡 회의록·후보경과대역 게시물 · 완주군청 9차 회의 결과 알림(2026-12-24, 외부 확인 HTTP 416 → 직접 확인 안내) · 진안군청 송전선로 게시판 BBS_0000235("공지 28건 확인 기준 회의록 첨부 0건")) → ④ 쉬운 용어 3줄(`<details id="glossary">` 기본 닫힘) → ⑤ 탭 + 노선별 필터 칩 6개(`overview.filters`: 전체 20 · 신정읍-신계룡 6 · 신임실-신계룡 2 · 신장수-무주영동 3 · 증설 1 · 공통/대책위 11). 타임라인 20건에 `lines` 태그(다중 가능)를 달고 카드마다 노선 배지를 붙였으며, 노선 카드·칩을 누르면 타임라인이 그 노선으로 필터되고(건수 `기록 N건 / 전체 20건`), 노선 카드 탭 시 타임라인 탭으로 자동 전환·탭 바 위치로 스크롤한다. 출처 모아보기에도 같은 노선 필터를 적용(선택 노선 기록의 출처만). 공식 자료는 자유이용 불가·한전 출처라 **파일을 복제·임베드하지 않고 공식 원문 링크(새 창 + rel=noopener noreferrer)로만** 연결하고 하단에 안내 문구를 달았다. `overview`가 있는 현안은 상세 상단에서 기존 `summary`·`facts` 대신 한 줄 요약·현황판을 보여 준다(데이터는 유지). sw 캐시 v13→**v14**.

**중복 전수 점검(`scripts/check_duplicates.py`)**: 5개 현안 102개 타임라인 항목을 내용·날짜·출처로 전수 비교한다. 같은 사건을 두 번 적은 **진짜 중복 0건**. 한 기사·한 회차 VOD 를 서로 다른 날짜·다른 사건/발언에 함께 인용한 **공유 출처 26쌍**(같은 현안)과 1쌍(현안 간)은 정당하므로 유지한다. 2026-12-27 정리: ① `hongsamspa` 의 2026-11-17 이루라 의원 질책 항목과 2026-12-18 폐회·466건 항목은 각각 `audit2026` #17·#26 과 같은 사건이라 `hongsamspa` 에서 제거(→ `audit2026` 에만 수록), ② `hongsamspa` 2025-05 공모 선정 항목의 '4억 원·4개월 새단장' 문장은 2025-10-24 재개장 항목과 겹쳐 제거.

## 구조

```
index.html                 단일 페이지 앱 (인라인 CSS/JS, 외부 의존성 0)
manifest.json · sw.js      PWA (네트워크 우선, data/*.json 은 no-store, 캐시 jinan-issue-v14)
data/live.json             의회방송 상태 (live · status_text · next_session · checked_at · sources 3곳)
scripts/check_council_live.py  0원 자동 감지 — livecouncil.jinan.go.kr(오늘의 생방송) · council.jinan.go.kr 공지(최신 회기 공고) · 연간 회기 일정표 → data/live.json
.github/workflows/council-live.yml  평일 09:00~18:00 KST 15분 간격 실행 · 상태값이 바뀔 때만 커밋·푸시
staticwebapp.config.json   CSP · HSTS · nosniff · X-Frame-Options DENY · 캐시 규칙
icons (5종)                scripts/make_icons.py 로 Pillow 직접 렌더링
data/issues.json           현안·타임라인·입장·출처 데이터 (여기만 고치면 화면이 바뀝니다)
scripts/validate_data.py   데이터 검증 (날짜 형식·출처 링크·입장 카드 3개·금지 표현)
scripts/check_duplicates.py  중복 전수 점검 (같은 사건 중복 0건 · 정당한 공유 출처 목록)
test/test_verify.py        로컬 HTTP + Playwright 검증
test/verify_live.py        라이브 주소 검증
preview/                   검증 스크린샷
```

## 화면 (A안 화이트 미니멀 패밀리 룩 + issue 차별화)

- 팔레트: 라이트 `#F7F8FA` / 카드 `#FFFFFF` / 테두리 `#E9ECF0` / 본문 `#191F28` / 보조 `#6B7684` — 다크 자동 `#101216` / `#191C22` / `#272B33` / `#F2F4F7` / `#9AA1AC`
- 포인트: 딥 슬레이트 `#334155` · 인디고 `#4F46E5` (찬성/반대/행정은 차분한 배지 톤으로 균형 유지 — 자극적인 빨강·파랑 없음)
- **상단 ‹ 진안 포털 링크**: 헤더 위 왼쪽의 높이 26px 슬림 링크 `‹ 진안 포털` → <https://jin-an.kr> (현재 창에서 이동, 다크모드 대응)
- **의회방송 버튼 + 다음 일정 한 줄 (타이틀 행 우측)**: `‹ 진안 포털` 아래 타이틀 행 오른쪽 빈 공간에 **`의회방송 ↗`** 버튼(→ <https://livecouncil.jinan.go.kr/>, 새 창 `target="_blank" rel="noopener noreferrer"`). 버튼 밑 한 줄은 `data/live.json` 을 `fetch('./data/live.json', {cache:'no-store'})` 로 읽어 표시한다 — 평소 `다음 일정: 미정` / 향후 회기 있으면 `다음 회기: M.D~M.D`(하루면 `M.D 예정`) / 라이브 중이면 버튼이 빨간 점 **`● LIVE 의회방송`**(`.live-box.is-live`, 점 `#E5484D`)으로 바뀌고 한 줄은 `지금 방송 중`(위원회명이 파싱되면 `· 본회의`처럼 덧붙임). 빨간 라이브 안내 띠·배너·푸시 알림은 두지 않는다.
- **상단 중립성 배너(초슬림 1줄)**: “의견 없이 **공식 기록과 보도 출처**만 시간순으로 정리합니다.”
- **상단 진안신문 링크(배너 바로 아래 초슬림 1줄)**: “진안 소식은 **진안신문**에서 ↗” → <https://www.janews.co.kr/> (새 창, `target="_blank" rel="noopener noreferrer"`) — 흰 표면 + 인디고 강조, 호버 시 연한 인디고. 모바일 390·PC 1280 모두 1줄, 목록·상세 상시 노출
- **메인 화면 (①안 컴팩트 요약 카드 5장)**: 한 장 높이 약 136px의 얇은 카드 — 상태 배지(`● 진행 중` 초록 / `● 완료` 슬레이트 `is-done`) + `업데이트 YYYY.MM.DD` → 현안 제목 → **`one_liner` 한 줄 요약** → `기록 N건 · 출처 M곳` + 원형 `›` 버튼. 카드 순서는 `sortedIssues()` 가 **진행 중 위 · 완료 아래**, 같은 묶음 안에서는 **마지막 업데이트 내림차순**으로 동적 정렬한다. 390×844 첫 화면에는 진행 중 카드 4장이 들어오고, 5번째(완료) 카드는 스크롤 아래에 이어집니다. `one_liner` 이 없으면 `summary` 를 한 줄 말줄임으로 대신합니다. 카드를 누르면 `#issue=<id>` 타임라인 상세로 이동합니다.
- **현안 상세** (`#issue=<id>`, 모바일 390×844 우선): 탭 **`타임라인`(기본) | `입장 정리` | `출처 모아보기`**
  - 타임라인: 왼쪽 세로 연결선(2px) + 날짜 노드 점(최신은 인디고) · `날짜` · `출처 유형 배지` · `사실 1~2줄`(문장 앞머리의 `[발언자: ○○○ 의원]` 는 인디고 소프트 배지 `.tl-speaker` 로 강조) · `원문 보기 ↗` · 최신순/과거순 전환
  - 입장 정리: 3카드(찬성·추진 측 / 반대·우려 측 / 행정·의회). PC(≥960px)에서는 3열 균등 배치. 각 항목에 출처 링크
  - 출처 모아보기: 유형별 묶음, 중복 제거, 제목 링크 + 발행처 · 날짜
- **하단 제보·정정 요청 카드**: `meta.contact` 문장을 카드에만 표시하고 `확인 후` 앞에서 `<br>` 로 줄을 바꾼다(`…알려 주세요.<br>확인 후 반영합니다.`). 푸터에는 같은 문장을 중복 표시하지 않는다(푸터: `진안 현안 따라가기 · issue.jin-an.kr` · `마지막 정리` · `홈 화면에 추가` · `해볼락 홈페이지 ↗`).
- **홈 화면에 추가**(PWA 설치): 하단 슬림 배너(닫기 가능 · 닫으면 다시 안 뜸 · standalone 실행 중 자동 숨김) + 푸터의 `홈 화면에 추가` 버튼
  - Android Chrome/Edge/Samsung Internet: `beforeinstallprompt` 이벤트가 있으면 버튼 클릭 1번으로 OS 설치 창 호출
  - iPhone/iPad Safari·Chrome: 클릭하면 `📤 공유 → 홈 화면에 추가` 2컷 안내 시트 (카카오톡 인앱 브라우저는 ‘Safari로 열기’ 안내)

## 새 현안 · 타임라인 추가하기

`data/issues.json` 의 `issues` 배열에 항목을 하나 더 넣고 `python3 scripts/validate_data.py` 를 통과시키면 끝입니다.

```json
{
  "id": "새-현안",
  "title": "제목", "subtitle": "부제", "status": "진행 중", "one_liner": "짧은 한 줄 요약", "summary": "핵심 1줄 요약",
  "facts": [ { "label": "사업비", "value": "…" } ],
  "timeline": [
    { "date": "2026-12-01", "label": "2026.12.01", "type": "공공",
      "text": "확인된 사실 1~2줄.",
      "sources": [ { "publisher": "진안군청", "title": "공지 제목", "date": "2026-12-01", "url": "https://…" } ] }
  ],
  "stances": [
    { "key": "pro", "label": "찬성·추진 측", "note": "…", "items": [ { "text": "…", "sources": [ … ] } ] },
    { "key": "con", "label": "반대·우려 측", "note": "…", "items": [ … ] },
    { "key": "admin", "label": "행정·의회", "note": "…", "items": [ … ] }
  ]
}
```

- `one_liner` 은 목록 컴팩트 카드에 나오는 짧은 사실 요약(40자 이하, 마침표·가치판단 표현 없이). 없으면 목록은 `summary` 첫 줄 말줄임으로 대신합니다.
- `status` 는 `진행 중` 또는 `완료`. `완료` 면 목록·상세 상태 배지가 슬레이트색 `.status-badge.is-done` 으로 표시됩니다.
- `type` 은 `공공` / `의회` / `언론` / `구독자 전용` 중 하나. `구독자 전용` 은 진안신문 링크에만 쓰고 문장은 1줄(제목 수준)로 둡니다.
- `meta.updated_at` 을 고치면 목록 위 ‘마지막 정리’ 날짜가 바뀝니다.

## 의회방송 상태 자동 갱신 (`data/live.json`)

```bash
python3 scripts/check_council_live.py          # 3곳 조회 → data/live.json (표준 라이브러리만 사용, 비용 0원)
python3 scripts/check_council_live.py --now 2026-11-10T10:00:00+09:00   # 기준 시각 지정(테스트)
```

- 조회 3곳: ① `livecouncil.jinan.go.kr` 의 `오늘의 생방송`(‘생방송 일정이 없습니다’가 아니면 `live=true` 후보) ② `council.jinan.go.kr/kr/noticeBBS.do` 최신 회기 개최 공고(상세의 `◎ 회 기 : …` 기간 파싱) ③ `council.jinan.go.kr/kr/activity/yearPlanCnts.do` 연간 회기 일정표(연도·회기별 기간 파싱, 2027년이 올라오면 자동 반영).
- 상태값: `live`(bool) · `live_title` · `status_text`(버튼 밑 한 줄) · `next_session`(`{start,end,label,text,source,title}` 또는 null) · `checked_at`(KST ISO) · `degraded` · `sources{live,notice,year_plan}`(각 `ok`·`note`).
- **실패해도 기존 값을 망가뜨리지 않는다**: 어느 출처가 조회·파싱에 실패하면 그 출처가 담당하는 값(`live` 또는 `next_session`)은 직전 `data/live.json` 값을 유지하고 `sources[..].ok=false`·`error` 를 남기며 `checked_at` 만 갱신한다(값이 없으면 안전 기본값 `live=false` / `다음 일정: 미정`).
- 워크플로 `.github/workflows/council-live.yml`: 평일 09:00~18:00 KST(= 00:00~09:00 UTC) 동안 15분 간격(`*/15 0-8 * * 1-5`) + `workflow_dispatch`. `data/live.json` 을 다시 만든 뒤 **`live`·`live_title`·`status_text`·`next_session` 이 바뀐 경우에만** 커밋·푸시한다(`checked_at` 만 바뀐 실행은 `git checkout` 으로 되돌리고 종료 → Azure 배포가 불필요하게 도배되지 않음).

## 로컬에서 돌려 보기

```bash
python3 -m http.server 8000          # 저장소 루트에서 → http://localhost:8000
python3 scripts/validate_data.py     # 데이터 검증
python3 scripts/check_duplicates.py # 중복 전수 점검 (real_duplicates 0)
LD_LIBRARY_PATH=/workspace/.local/sysroot/usr/lib/x86_64-linux-gnu \
  python3 test/test_verify.py        # Playwright 로컬 검증
python3 test/verify_live.py          # https://issue.jin-an.kr 라이브 검증
```

## 검증 결과 (2026-12-30)

- **송전탑 페이지 대개편 · 회의록 바로가기(2026-12-30)**: `transmission` 상세를 와이어플로우 v1대로 개편하고 노선별 필터 칩·공식 지도/회의록 링크 카드·접이식 용어 토글을 추가했다(자체 원 11개 Leaflet 지도 제거, `transmission.map` 삭제). sw 캐시 v13→**v14**. `validate_data.py` ok · `check_duplicates.py` real_duplicates 0 · 로컬 `test_verify.py` **622 PASS / 0 FAIL**(신규 5-2 섹션: 한 줄 요약·노선 카드 4장·단계/진도◉○●·진안 관련 문구·공식 링크 8개 새 창/rel·그룹 배지 색 구분·저작권 안내·임베드 0·용어 토글 기본 닫힘→열림 3줄·칩 6개 건수·필터 6/2/3/1/11건·노선 카드 탭→필터 전환·스크롤·하이라이트·출처 탭 필터 7곳·studentwelfare/observatory 기존 요약·핵심사실·지도 유지). 커밋 `2cf8624` → GitHub Actions **52647928395 · Deploy to Cloudflare Pages success** → 라이브 `verify_live.py` **186 PASS / 0 FAIL**(index.html sha256 로컬=라이브 `3f46569b…`, issues.json sha256 일치, sw v14, 라이브 모바일 390에서 한 줄 요약·노선 카드 4·공식 링크 8·칩 6·타임라인 20→신정읍-신계룡 6 필터·용어 토글 3줄·넘침 0·콘솔 오류 0). 라이브 스크린샷 `preview/live_transmission_top_mobile.png`(상단) · `preview/live_transmission_mid_mobile.png`(중간: 용어 토글 펼침 + 필터 칩 + 타임라인) · `preview/live_transmission_top_mobile_full.png` · 로컬 `preview/local_transmission_top_mobile.png` · `local_transmission_filter_mobile.png` · `local_transmission_mid_mobile.png` · `local_detail_transmission.png`.
- **송전탑 타임라인 2건 추가(2026-12-30)**: `transmission` 18→**20건**·출처 26→**29곳** — ① 2026-10-27 대둔산호텔 제6차 입지선정위원회에서 ‘신정읍-신계룡’ 2구간 최적경과지(안) 후보 3개 안 중 제1안 결정(진안군청 2026-11-06 공지, dataSid=217300) ② 2026-11-09 ‘신임실-신계룡’ 제8차 입지선정위원회 후보 경과대역 결정(계룡시청 2026-11-20 공지 — 전국 10개 시·군·구 53개 읍·면·동, 진안군은 11개 읍·면 전역 포함)과 2026-12-01 진안 주민설명회 안내(진안군청 2026-11-30 공지, dataSid=217831). sw 캐시 v12→**v13**. `validate_data.py` ok · `check_duplicates.py` 5개 현안 102개 항목 real_duplicates 0건(공유 출처 26쌍+1쌍 유지) · 로컬 `test_verify.py` **544 PASS / 0 FAIL** · 라이브 `verify_live.py` **176 PASS / 0 FAIL**(라이브 transmission 타임라인 20건·sw v13 확인, 데이터 sha256 일치). 지도 카드(기존 원 지도 11개)는 그대로 유지.

- **목조전망대 지도 줌아웃(2026-12-30)**: `observatory.map` 은 `fit: true`+`maxZoom: 17`이라 `zoom: 16` 필드가 안 쓰이고 fitBounds가 **실제 줌 17**에 붙어 있었음(390·1280 동일). 사용자 지시로 `fit: false`·`zoom: 15`·중심 `[35.786839,127.425108]` 유지 → **실제 렌더 줌 17→15**(요청 1단계 아웃 16 반영 후 추가로 15; 좌표·대지 원(반경 80m)·주의 문구·범례·링크 그대로). `index.html` `window.__issueMapDebug`에 `zoom`·`center` 추가, `test_verify.py`에 observatory 줌 15·중심 유지 단언 추가, sw 캐시 v11→v12. 로컬 `test_verify.py` **544 PASS / 0 FAIL** · `validate_data.py` ok · `check_duplicates.py` 중복 0건 · 라이브 `verify_live.py` **176 PASS / 0 FAIL** · 라이브 observatory 지도 zoom 15 · 타일 3 · tileErrors 0 · 콘솔 오류 0(라이트/다크) · 스크린샷 `preview/live_map_observatory_mobile.png`(+`_full` · `_dark`). 송전탑(`transmission`) 지도 카드는 사용자 확정 전까지 기존 자체 원 지도(11개 원) 유지.

- **위치 지도 카드 3개 현안 추가(2026-12-30)**: `studentwelfare`·`observatory`·`transmission` 상세 상단에 Leaflet+OSM 지도 카드(로컬 `assets/leaflet/`, CSP `img-src https://tile.openstreetmap.org`). 로컬 `test_verify.py` **539 PASS / 0 FAIL** — 지도 카드 존재·Leaflet 초기화 ready·마커/원 개수(studentwelfare 마커 4, observatory 원 1, transmission 원 11)·탭 위 배치·확정/예정/미확정 배지·주의 문구·카카오맵/네이버지도 링크 2개(target=_blank·rel)·좌표 출처 표기·fallback 숨김·다크 모드 확인 포함. feat `3681a49` · Actions `52626823167` 성공(Cloudflare Pages 배포) · 라이브 `verify_live.py` **176 PASS / 0 FAIL** · 라이브 지도 렌더 검증(studentwelfare 마커 4·타일 6, observatory 마커 1·원 1·타일 4, transmission 원 11·타일 4, 셋 다 tileErrors 0·콘솔 오류 0·가로 넘침 0·링크 2개·`#mapTileWarn`/`#mapFallback` 숨김) · 스크린샷 `preview/live_map_studentwelfare_mobile.png` · `preview/live_map_observatory_mobile.png` · `preview/live_map_transmission_mobile.png` (+ `_full` · `live_map_observatory_mobile_dark.png`).
- **진안신문 칼럼·기고 3건 반영(2026-12-30)**: `studentwelfare` 9→**12건**·출처 14→**17곳**·최신 2026-12-07 (진안신문 구독자 전용 3건: 51146·54814·54836). 입장 정리 8→**11항목** — 찬성에 이성미 독자기고(54814) 1건 추가·54724 발췌 보강, 우려에 이상훈 칼럼(54836) 1건 추가, 행정에 2024-10-14 진안교육지원청 보도(51146) 1건 추가. `validate_data.py` ok · `check_duplicates.py` 5개 현안 100개 항목 real_duplicates 0건(공유 출처 26쌍+1쌍 유지) · 로컬 `test_verify.py` **491 PASS / 0 FAIL**.
- **진안신문 행감 보강 · 목조전망대 의원 발언 · 중복 정리 · `studentwelfare` 추가 · 카드 정렬(2026-12-27 11:55)**: `audit2026` 27→**36건**·출처 60→**69곳** — 진안신문 행감 보도 9건(구독자 전용: 2026.11.15·11.23 지면, 제목·날짜·링크만) 추가, `[발언자: ○○○ 의원]` 16→**31개** (손동규 3 · 한효임 7 · 이미옥 2 · 김민규 4 · 이명진 5 · 이루라 10 — 전체의 32%). `observatory` 14→**17건**·출처 17→**20곳** — 의원별 찬반·우려 표기: 김명갑·김민규·손동규(2025-06-17 찬성 표결) · 이루라·이명진(반대·절차 지적) · 손동규(사전 절차) · 이루라(수익성·주민 의견·2026-11-13 산림과 행감 ‘전면 중단’) · 이명진(관리·중복·경제성) — 확인된 발언이 없는 한효임·이미옥 의원은 넣지 않음. `hongsamspa` 19→**17건**·출처 30→**29곳** — 현안 간 중복 2건(11.17 이루라 질책 = `audit2026` #17, 12.18 폐회·466건 = `audit2026` #26)을 `hongsamspa` 에서 제거하고, 2025-05 항목의 ‘4억·4개월 새단장’ 중복 문장 삭제. `studentwelfare` 신규(진행 중 · 9건 · 14곳 · 최신 2026-11-26; 진안신문 54724 는 10.31 포럼 항목의 출처로만 사용). 중복 전수 점검 `scripts/check_duplicates.py`: 5개 현안 97개 항목 → **real_duplicates 0건** · 정당한 공유 출처(같은 현안) 26쌍 + 현안 간 1쌍. 카드 정렬 `sortedIssues()`: 진행 중 위·완료 아래, 같은 묶음 최신 업데이트 내림차순 → 표시 순서 **① observatory(2026.12.23) ② transmission(2026.12.17) ③ studentwelfare(2026.11.26) ④ hongsamspa(2026.11.18) ⑤ audit2026(완료 · 2026.12.27)**. sw 캐시 v8→**v9**. feat `a4ad1f6` · Actions `52047250485` 성공 · 로컬 **487 PASS / 0 FAIL** · 라이브 **176 PASS / 0 FAIL**
- 로컬 (`test/test_verify.py`): **487 PASS / 0 FAIL** — 390×844 라이트·다크, 1280×800, 가로 넘침 0px, 콘솔 오류 0, ①안 컴팩트 카드(카드 5장 · 진행 중 4장은 844px 첫 화면 노출 · 완료 카드는 아래 · 높이 약 134px · one_liner 말줄임 없음 · 기록/출처 · 원형 › · summary 폴백 · 카드 클릭 5건 상세 이동 · 금지 가치판단 표현 0건), **카드 정렬 규칙**(진행 중 우선 · 같은 묶음 최신 업데이트 내림차순 · 완료는 항상 아래), 완료 상태 배지(`is-done` 슬레이트 `#334155`/`#E9ECF0`, 라이트·다크, 진행 중 초록 `#1C6B44`/`#5FD08F`와 구분), 상단 진안신문 링크(문구·href·target·rel·1줄·배너 바로 아래), 상단 ‹ 진안 포털 링크, **의회방송 버튼**(타이틀 행 우측 · `https://livecouncil.jinan.go.kr/` 새 창 · `↗`)·**상태 한 줄**(data/live.json `status_text` · 버튼 아래 · 말줄임 없음 · 라이브 모의 응답에서 `● LIVE 의회방송`·빨간 점 `#E5484D`·`지금 방송 중 · 본회의`), **하단 문구**(제보·정정 요청 카드 `확인 후` 앞 `<br>` 2줄 · 푸터 중복 없음 · 푸터 버튼 유지), **audit2026 발언자 표기 균형**(`[발언자: ○○○ 의원]` 31곳 · 6명 전원 ≥1 · 최다 10/전체 31 ≤ 1/3 · 화면 `.tl-speaker` 배지 `#EEF0FE` · 입장 정리에도 유지 · 진안신문 구독자 전용 항목 9건), **observatory 의원 발언 표기**(`.tl-speaker` 배지 · 5명 · 확인되지 않은 의원은 미수록), **studentwelfare**(타임라인 9건 · 도의원 발언자 표기 · 필수 사실 수록), 탭·정렬·해시 라우팅, 홈 화면에 추가(배너·시트·beforeinstallprompt·standalone), 서비스워커(캐시 v9)
- 라이브 (`test/verify_live.py`): **176 PASS / 0 FAIL** — TLS `CN=issue.jin-an.kr`(DigiCert/GeoTrust, 2026-12-25~2027-06-25), HTTP 200, HSTS·CSP·nosniff·X-Frame-Options DENY, `index.html`·`data/issues.json`·`data/live.json` sha256 로컬과 일치·`no-store`, 라이브 컴팩트 카드 5장·one_liner 원문·금지어 0건·카드 정렬(진행 중 우선 · 최신 업데이트순), `audit2026` 완료 배지(라이트·다크, 진행 중 카드 아래)와 상세 타임라인 **36건**·출처 모아보기 **69곳**·발언자 배지 31곳(6명 전원, 다크 `#1E2140`), `observatory` 17건, `studentwelfare` 9건, 의회방송 버튼·상태 줄(`다음 일정: 미정`), 하단 제보·정정 2줄·푸터 중복 없음, 헤더 제목 `진안 현안 따라가기` 390에서 1줄·말줄임 없음, manifest `name`/`short_name`, sw 캐시 v9, index.html 구 명칭 0건
- 증거: `preview/live_issue_audit_updated.png`(라이브 · 모바일 · 진안신문 행감 보강 항목과 발언자 배지) · `preview/live_issue_list_5cards_mobile.png`(라이브 · 카드 5장 정렬) · `preview/local_observatory_speakers_mobile.png` · `preview/local_studentwelfare_timeline_mobile.png` · `preview/local_audit_janews_multi_mobile.png` · `preview/live_issue_audit_speakers_mobile.png` · `preview/live_issue_audit_speakers_mobile_dark.png` · `preview/live_issue_council_live_mobile.png` · `preview/live_issue_council_live_mobile_dark.png` · `preview/live_issue_bottom_contact_mobile.png` · `preview/local_live_state_mobile.png` · `preview/local_audit_speakers_mobile.png` · `preview/local_bottom_contact_mobile.png` · `preview/live_issue_audit_timeline_mobile.png` · `preview/live_issue_audit_detail_desktop.png` · `preview/live_issue_audit_list_mobile.png` (외 기존 스크린샷·`preview/local_*.png` 갱신)
- 의회방송 자동 갱신: `scripts/check_council_live.py` 실제 실행 결과(2026-12-27 08:43 KST) `live=false` · `live_title=null` · `status_text="다음 일정: 미정"` · `next_session=null` · `degraded=false` · sources 3곳 모두 `ok=true` — 오늘의 생방송 일정 없음(2026년 12월 27일 일) · 최신 개최 공고 제310회 제2차정례회(2026-11-05~12-18, 종료) · 2026년 연간 회기 7개 중 향후 0건. 워크플로 `.github/workflows/council-live.yml`(평일 `*/15 0-8 * * 1-5` · 상태값 변경 시에만 커밋)도 `764f84a` 로 main 에 반영됨.
- 미확인 한계: 시정 44·개선 219·검토 203, 466건의 전체 목록이 담긴 결과보고서 원문(PDF·HWP)은 공개 자료에서 확인되지 않음(진안군의회 홈페이지 `행정사무감사 조치결과` 게시판, 2026-12-27 기준 등록글 없음). 진안군의회 인터넷방송의 행정사무감사특별위원회 회의록(11.9~17)도 ‘준비 중’으로 표시돼 원문 미확인. 진안신문 행감 기사 9건은 회원전용(로그인 필요)이라 본문은 확인하지 못했고 제목·게재일·링크와 검색 결과에 공개된 발언자 이름만 표기했다. 그래서 의원별 발언은 공개 보도·의회 회의록(09.07·09.09)·인터넷방송(진행순서·VOD)·5분 자유발언 보도자료 기준으로 **확인된 것만** 발언자를 표시해 수록했고, 확인되지 않은 부서별 개별 질의는 지어내지 않았다.
- `observatory` 찬반 의견: 찬성 표결을 확인한 김명갑·김민규·손동규 의원과 반대·우려를 밝힌 이루라·이명진·손동규 의원만 표기했다(한효임·이미옥 의원은 목조전망대 관련 발언이 확인되지 않아 미수록).
- `studentwelfare` 미확인 한계: 2026-10-31 재검토 포럼 이후 전북교육청 본청의 최종 결정(원안 착공 또는 부지 이전 등)과 2027년도 추가 사업비 편성 결과는 2026-12-27 확인 기준 공개 자료에서 확인되지 않음.
- 2026년 진안군의회 행정사무감사 추가(2026-12-27): `audit2026` 완료 현안 — feat `6dfd1d8` · Actions `52023139246` 성공 · 당시 타임라인 19건 · 고유 출처 35곳 · 로컬 336 PASS / 라이브 137 PASS
- 이름 통일(2026-12-26): 앱 이름을 **`진안 현안 따라가기`**로 바꿈(index.html 헤더 h1·푸터·`document.title`, manifest `name`; `short_name`은 `진안 현안` 유지) · sw 캐시 **v6** · feat `dc2e6bc` · Actions `51866963577` 성공 · 당시 로컬 268 PASS / 라이브 105 PASS · 스크린샷 `preview/live_issue_renamed_mobile.png`. 2026-12-26 이후 SEO 커밋(`<title>진안 현안 따라가기 | 진안군 주요 현안·공식 기록 타임라인`, canonical·OG·JSON-LD, robots.txt·sitemap.xml, Google·Naver Site Verification)이 main에 반영돼 있음.

## 배포

- GitHub `haebollag/jinan-issue` (public, `main`) → Azure Static Web Apps `jinan-issue` (Free, centralus)
- Azure가 추가한 워크플로 `.github/workflows/azure-static-web-apps-*.yml` 이 `main` 푸시마다 배포
- 가비아 DNS(`jin-an.kr`): `CNAME issue → <azure-default-host>` 1건만 추가 (기존 `bus`·`pay`·`calendar`·`apply`·apex 불변)
- Azure 사용자 지정 도메인 `issue.jin-an.kr` + SSL 인증서 자동 발급
