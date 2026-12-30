#!/usr/bin/env python3
"""진안 현안 따라가기 로컬 검증 — 로컬 HTTP 서버 + Playwright.

검증 항목
  1. 데이터: issues.json 중립성·출처 원칙 (scripts/validate_data.py)
  2. 390×844 라이트/다크, 1280×800 — 목록 렌더, 콘솔/페이지 오류 0, 가로 넘침 0px
  2-0. ①안 컴팩트 카드 — 카드 모두 844px 첫 화면 노출, 한 장 높이 ~136px(≤150),
       상태 배지·업데이트·제목·one_liner(1줄 말줄임 없음)·기록 N건·출처 M곳·원형 ›,
       완료 상태 배지(is-done · 진행 중과 다른 색), one_liner 없을 때 summary 1줄 말줄임 폴백,
       '이렇게 정리합니다' 첫 화면 노출, 금지 표현 0건
  2-1. 상단 진안신문 링크 — 중립성 배너 바로 아래 1줄, 문구·href·target·rel,
       모바일 라이트/다크·PC 1줄 유지, 배경·강조색(인디고), 상세에서도 유지
  3. 상세(#issue=<id>) — 타임라인 노드·날짜·유형 배지·사실 문장·원문 링크, 최신 노드 강조
  4. 탭 전환 — 타임라인 | 입장 정리(찬성·반대·행정 3카드) | 출처 모아보기(유형별 묶음·중복 제거)
  5. 정렬 전환 — 최신순/과거순
  6. 해시 라우팅 — #issue=<id>&tab=stances 직접 진입, 뒤로가기, 목록 카드 3건 모두 상세 정상
  7. 홈 화면에 추가 — 하단 슬림 배너(닫기·저장), standalone 숨김, beforeinstallprompt 1탭 설치,
     iPhone Safari UA 2단계 안내 시트, 시트 닫기(버튼·바깥·Escape)
  8. PWA — manifest·아이콘 5종 200, 서비스워커 등록·활성
"""
import functools
import json
import os
import re
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "preview")
os.makedirs(PREVIEW, exist_ok=True)
PORT = 8137
BASE = f"http://127.0.0.1:{PORT}"
DATA = json.load(open(os.path.join(ROOT, "data", "issues.json"), encoding="utf-8"))
ISSUES = DATA["issues"]
BANNED = ["졸속", "강행", "무책임", "파행", "날치기", "밀실", "꼼수", "혈세", "먹튀", "무법천지"]
CARD_MAX = 150  # 컴팩트 카드 최대 높이(px) — 목표 ~136px


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    h = functools.partial(Quiet, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class T:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.fails = []

    def ok(self, cond, msg):
        if cond:
            self.passed += 1
        else:
            self.failed += 1
            self.fails.append(msg)
            print("  FAIL:", msg)


t = T()


def open_page(browser, w=390, h=844, scheme="light", ua=None, init=None, url=None, sw=False):
    ctx = browser.new_context(
        viewport={"width": w, "height": h}, color_scheme=scheme,
        device_scale_factor=2 if w < 500 else 1,
        user_agent=ua or None, service_workers="allow" if sw else "block",
    )
    if init:
        ctx.add_init_script(init)
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url or BASE + "/", wait_until="networkidle")
    page.wait_for_selector(".issue-card, .detail-head", timeout=8000)
    page.wait_for_timeout(250)
    return ctx, page, errors


def overflow(page):
    return page.evaluate("() => document.scrollingElement.scrollWidth - window.innerWidth")


def text_block_height(page, sel):
    """요소 안 텍스트가 차지하는 세로 범위(px) — 한 줄이면 글자 높이 정도(≤ 22px)"""
    return page.evaluate("""(sel) => {
        const el = document.querySelector(sel);
        if (!el) return -1;
        const r = document.createRange();
        r.selectNodeContents(el);
        let top = Infinity, bottom = -Infinity;
        for (const rect of r.getClientRects()) {
            if (rect.width > 0 && rect.height > 0) { top = Math.min(top, rect.top); bottom = Math.max(bottom, rect.bottom); }
        }
        return bottom > top ? Math.round(bottom - top) : 0;
    }""", sel)


def shot(page, name):
    page.screenshot(path=os.path.join(PREVIEW, name))


# ─────────────────────────────────────────────────────────────
def main():
    print("== 1. 데이터 중립성·출처 점검")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "validate_data.py")],
                       capture_output=True, text=True)
    t.ok(r.returncode == 0, "validate_data.py 통과")
    if r.returncode != 0:
        print(r.stdout[-2000:], r.stderr[-2000:])
    t.ok(len(ISSUES) >= 2, f"현안 2건 이상 ({len(ISSUES)}건)")
    for it in ISSUES:
        t.ok(all((s.get("url", "").startswith("http")) for tt in it["timeline"] for s in tt["sources"]),
             f"[{it['id']}] 모든 타임라인 항목 출처 URL")
        t.ok(len(it["stances"]) == 3, f"[{it['id']}] 입장 카드 3개")

    # ── 1-1. audit2026 위원별 발언자 표기 균형 ───────────────────────
    print("== 1-1. audit2026 위원별 발언자 표기 균형")
    audit = next(x for x in ISSUES if x["id"] == "audit2026")
    MEMBERS = ["손동규", "한효임", "이미옥", "김민규", "이명진", "이루라"]
    allowed = {m + " 의원" for m in MEMBERS}
    counts = {m: 0 for m in MEMBERS}
    bad_tags, tagged, head_tagged = [], 0, 0
    for tt in audit["timeline"]:
        tags = re.findall(r"\[발언자: ([^\]]+)\]", tt["text"])
        for tag in tags:
            if tag not in allowed:
                bad_tags.append(tag)
        if tags:
            tagged += 1
            if tt["text"].lstrip().startswith("[발언자: "):
                head_tagged += 1
        for m in MEMBERS:
            counts[m] += tt["text"].count(f"[발언자: {m} 의원]")
    t.ok(not bad_tags, f"발언자 표기는 '[발언자: ○○○ 의원]' 형식만 ({bad_tags[:3]})")
    t.ok(tagged >= 13, f"발언자 표기 타임라인 항목 {tagged}건 (≥13)")
    t.ok(head_tagged >= 10, f"본문 앞머리 [발언자: …] 표기 {head_tagged}건 (≥10)")
    for m in MEMBERS:
        t.ok(counts[m] >= 1, f"[audit2026] {m} 의원 발언 표기 {counts[m]}건 (≥1)")
    tot = sum(counts.values())
    t.ok(max(counts.values()) <= -(-tot // 3),
         f"[audit2026] 위원별 발언 표기 쏠림 없음 (최다 {max(counts.values())} / 전체 {tot} ≤ 1/3): {counts}")
    janews_audit = [tt for tt in audit["timeline"] if any("janews.co.kr" in s.get("url", "") for s in tt.get("sources", []))]
    t.ok(len(janews_audit) >= 9, f"[audit2026] 진안신문(구독자 전용) 행감 보도 항목 {len(janews_audit)}건 (≥9)")
    for it in ISSUES:
        if it["id"] in ("transmission", "hongsamspa"):
            t.ok(not any("[발언자: " in tt["text"] for tt in it["timeline"]), f"[{it['id']}] 기존 현안 타임라인 불변(발언자 표기 없음)")
    obs = next(x for x in ISSUES if x["id"] == "observatory")
    obs_tags = re.findall(r"\[발언자: ([^\]]+)\]", " ".join(tt["text"] for tt in obs["timeline"]))
    t.ok(len(obs_tags) >= 8, f"[observatory] 목조전망대 의원 발언 표기 {len(obs_tags)}개 (≥8)")
    for m in ["손동규 의원", "이명진 의원", "이루라 의원", "김명갑 의원", "김민규 의원"]:
        t.ok(m in obs_tags, f"[observatory] '{m}' 찬반/우려 표기")
    t.ok("한효임" not in obs_tags and "이미옥" not in obs_tags, "[observatory] 확인되지 않은 의원 발언은 넣지 않음")
    t.ok(any(tt["type"] == "구독자 전용" and "janews.co.kr" in tt["sources"][0]["url"] for tt in obs["timeline"]),
         "[observatory] 진안신문 구독자 전용 항목")
    sw_ = next(x for x in ISSUES if x["id"] == "studentwelfare")
    t.ok(sw_["status"] == "진행 중", "[studentwelfare] 상태 진행 중")
    t.ok(len(sw_["timeline"]) == 12 and sw_["timeline"][-1]["date"] == "2026-12-07",
         f"[studentwelfare] 타임라인 12건 · 최신 2026-12-07 ({len(sw_['timeline'])})")
    sw_urls = [s["url"] for tt in sw_["timeline"] for s in tt["sources"]]
    for idx in ("51146", "54814", "54836"):
        t.ok(any(u.endswith("idxno=" + idx) for u in sw_urls), f"[studentwelfare] 진안신문 {idx} 수록")
    sw_types = {tt["type"] for tt in sw_["timeline"]}
    t.ok("구독자 전용" in sw_types, "[studentwelfare] 진안신문 구독자 전용 배지 사용")
    t.ok(any("한정수 도의원" in tt["text"] for tt in sw_["timeline"]) and any("전용태 도의원" in tt["text"] for tt in sw_["timeline"]),
         "[studentwelfare] 도의원 발언자 표기(한정수·전용태)")
    t.ok(any("janews.co.kr" in s["url"] for tt in sw_["timeline"] for s in tt["sources"]), "[studentwelfare] 진안신문 기사 출처 포함")
    for k in ("199억~226억", "4,360.5", "4억", "8억 9,422만", "2026-10-31", "2027년"):
        t.ok(k in json.dumps(sw_, ensure_ascii=False), f"[studentwelfare] 필수 사실 '{k}' 수록")
    t.ok("발언자: ○○○ 의원" in audit["summary"] and "확인된 것만" in audit["summary"], "summary에 발언자 표기·확인된 발언만 수록 명시")
    t.ok("발언자 표기" in [f["label"] for f in audit["facts"]], "facts에 발언자 표기 항목")
    t.ok(all(k in audit["timeline"][-1]["text"] for k in ["회의록", "확인된 것만", "466건 전체"]),
         "최신(12.27) 항목에 미확인 한계 메모")
    t.ok(any("회의록" in f["value"] and "미확인" in f["value"] for f in audit["facts"]), "facts 자료 범위에 회의록 미확인 명시")

    # ── 1-2. data/live.json ─────────────────────────────────────────
    print("== 1-2. data/live.json (의회방송 상태)")
    live_p = os.path.join(ROOT, "data", "live.json")
    t.ok(os.path.exists(live_p), "data/live.json 존재")
    lj = json.load(open(live_p, encoding="utf-8"))
    for k in ("live", "live_title", "status_text", "next_session", "checked_at", "sources"):
        t.ok(k in lj, f"live.json 필드 {k}")
    t.ok(isinstance(lj["live"], bool), "live.json live 는 bool")
    t.ok(lj["status_text"] == "다음 일정: 미정" or lj["status_text"].startswith("다음 회기: ") or lj["status_text"].startswith("지금 방송 중"),
         f"live.json status_text 형식 ({lj['status_text']!r})")
    if lj["live"]:
        t.ok(lj["status_text"].startswith("지금 방송 중"), "live=true 면 status_text '지금 방송 중…'")
    elif lj["next_session"]:
        t.ok(lj["status_text"] == lj["next_session"]["text"], "다음 회기 있으면 status_text = next_session.text")
    else:
        t.ok(lj["status_text"] == "다음 일정: 미정", "다음 회기 없으면 status_text '다음 일정: 미정'")
    srcs = lj.get("sources", {})
    t.ok(set(srcs.keys()) == {"live", "notice", "year_plan"}, f"live.json sources 3곳 ({sorted(srcs.keys())})")
    t.ok(srcs["live"]["url"] == "https://livecouncil.jinan.go.kr/", "live 출처 URL")
    t.ok(srcs["notice"]["url"] == "https://council.jinan.go.kr/kr/noticeBBS.do", "notice 출처 URL")
    t.ok(srcs["year_plan"]["url"] == "https://council.jinan.go.kr/kr/activity/yearPlanCnts.do", "year_plan 출처 URL")
    t.ok(bool(re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+09:00$", lj.get("checked_at", ""))), f"checked_at KST ISO ({lj.get('checked_at')})")

    srv = serve()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        # ── 2. 목록 화면 (모바일 라이트) ─────────────────────────
        print("== 2. 목록 화면 390×844 라이트")
        ctx, page, errors = open_page(browser, 390, 844, "light")
        t.ok(page.locator(".issue-card").count() == len(ISSUES), f"현안 카드 {len(ISSUES)}장")
        t.ok("의견 없이" in page.locator(".banner").inner_text() and "공식 기록" in page.locator(".banner").inner_text(),
             "상단 중립성 배너 문구")
        t.ok("진안 현안 따라가기" in page.locator(".hero h1").inner_text(), "헤더 제목")
        # 상단 ‹ 진안 포털 링크
        pl = page.locator(".portal-link")
        t.ok(pl.count() == 1 and pl.is_visible(), "상단 진안 포털 링크 있음")
        t.ok(pl.get_attribute("href") == "https://jin-an.kr", "포털 링크 href=https://jin-an.kr")
        t.ok(pl.get_attribute("target") is None, "포털 링크는 현재 창 이동(target 없음)")
        t.ok("진안 포털" in pl.inner_text(), "포털 링크 문구")
        plb = pl.bounding_box()
        t.ok(plb and plb["height"] <= 30, f"포털 링크 슬림 (높이 {round(plb['height']) if plb else None}px)")
        t.ok(pl.evaluate("el => el.getBoundingClientRect().bottom <= document.querySelector('.hero').getBoundingClientRect().top + 1"),
             "포털 링크는 헤더 위")
        t.ok(pl.evaluate("el => { const r = el.getBoundingClientRect(); return r.left < 40 && r.top < 160; }"),
             "포털 링크는 상단 좌측")
        for it in ISSUES:
            card = page.locator(f'.issue-card[data-issue="{it["id"]}"]')
            t.ok(card.count() == 1, f"카드 존재 {it['id']}")
            txt = card.inner_text()
            t.ok(it["title"] in txt, f"카드 제목 {it['id']}")
            t.ok(it["status"] in txt, f"상태 배지 {it['id']}")
            t.ok(f"기록 {len(it['timeline'])}건" in txt, f"기록 건수 {it['id']}")
            t.ok("출처" in txt and "곳" in txt, f"출처 수 {it['id']}")
            t.ok("업데이트 " + it["timeline"][-1]["date"].replace("-", ".") in txt, f"업데이트일 {it['id']}")
            ln = card.locator(".ic-line")
            t.ok(ln.count() == 1 and ln.inner_text() == it["one_liner"], f"one_liner 원문 그대로 {it['id']}")
            t.ok(card.locator(".ic-sub, .ic-sum, .ic-latest").count() == 0, f"컴팩트 카드: 부제·긴 요약·최근 1줄 미리보기 없음 {it['id']}")
            t.ok(card.locator(".ic-go").count() == 1 and card.locator(".ic-go svg").count() == 1, f"원형 › 버튼 {it['id']}")
            b = card.bounding_box()
            t.ok(b and 110 <= b["height"] <= CARD_MAX, f"컴팩트 카드 높이 ~136px ({round(b['height']) if b else None}px) {it['id']}")
        t.ok("제보" in page.inner_text("body") and "정정" in page.inner_text("body"), "제보·정정 안내")

        # ── 2-0a. 카드 정렬 규칙: 진행 중이 완료보다 위 · 같은 묶음은 마지막 업데이트 내림차순 ──
        print("== 2-0a. 현안 카드 정렬 규칙 (진행 중 우선 · 최신 업데이트순)")
        def mkey(x):
            return max((tt["date"] if len(tt["date"]) == 10 else tt["date"] + "-00") for tt in x["timeline"])
        exp_order = [x["id"] for x in sorted([x for x in ISSUES if x["status"] != "완료"], key=mkey, reverse=True)] + \
                    [x["id"] for x in sorted([x for x in ISSUES if x["status"] == "완료"], key=mkey, reverse=True)]
        dom_order = page.locator(".issue-card").evaluate_all("els => els.map(e => e.dataset.issue)")
        t.ok(dom_order == exp_order, f"카드 정렬 순서 = {exp_order} (화면: {dom_order})")
        t.ok(all(x["status"] == "완료" for x in ISSUES if dom_order.index(x["id"]) >= sum(1 for y in ISSUES if y["status"] != "완료")),
             "완료 현안은 모두 진행 중 현안 아래")
        t.ok(len(dom_order) == 5 and len(set(dom_order)) == 5, f"현안 카드 5장 ({dom_order})")

        # ── 2-0. ①안 컴팩트 카드 — 첫 화면 노출 · 구조 · 중립성 ────
        print(f"== 2-0. 컴팩트 카드 {len(ISSUES)}장 첫 화면(844px) 노출")
        cards = page.locator(".issue-card")
        t.ok(cards.count() == len(ISSUES), f"컴팩트 카드 {len(ISSUES)}장")
        boxes = [cards.nth(i).bounding_box() for i in range(cards.count())]
        for i, bx in enumerate(boxes):
            bottom = round(bx["y"] + bx["height"]) if bx else None
            if i < 4:
                t.ok(bx and bx["y"] >= 0 and bx["y"] + bx["height"] <= 844,
                     f"카드{i+1}가 844px 첫 화면 안에 통째로 (top={round(bx['y']) if bx else None}, bottom={bottom})")
            else:
                t.ok(bx and bx["y"] >= boxes[i - 1]["y"] + boxes[i - 1]["height"],
                     f"카드{i+1}는 이전 카드 아래 (top={round(bx['y']) if bx else None})")
        t.ok(all(boxes[i]["y"] + boxes[i]["height"] <= boxes[i + 1]["y"] + 0.5 for i in range(len(boxes) - 1)),
             "카드 세로 겹침 없음")
        t.ok(abs(boxes[0]["x"] - boxes[1]["x"]) < 0.5 and abs(boxes[0]["width"] - boxes[1]["width"]) < 0.5, "카드 폭 동일")
        for i in range(cards.count()):
            c = cards.nth(i)
            cb = c.bounding_box()
            line = c.locator(".ic-line")
            lbox = line.bounding_box()
            t.ok(line.evaluate("e => e.scrollWidth - e.clientWidth") <= 1, f"카드{i+1} one_liner 말줄임 없이 한 줄에 다 보임")
            t.ok(lbox and lbox["height"] <= 22, f"카드{i+1} one_liner 1줄 ({round(lbox['height']) if lbox else None}px)")
            go = c.locator(".ic-go").bounding_box()
            t.ok(abs(go["width"] - go["height"]) < 0.6, f"카드{i+1} › 버튼 원형 ({round(go['width'])}×{round(go['height'])})")
            t.ok(abs((go["x"] + go["width"]) - (cb["x"] + cb["width"])) <= 16, f"카드{i+1} › 버튼 우측 정렬")
            mb = c.locator(".ic-meta").bounding_box()
            t.ok(mb["x"] + mb["width"] >= go["x"] and mb["y"] <= go["y"] and go["y"] + go["height"] <= cb["y"] + cb["height"], f"카드{i+1} › 버튼이 하단 메타 줄 안")
            bd = c.locator(".status-badge").bounding_box(); ub = c.locator(".ic-upd").bounding_box()
            t.ok(bd["x"] < cb["x"] + cb["width"] / 2 and ub["x"] + ub["width"] > cb["x"] + cb["width"] / 2, f"카드{i+1} 배지 왼쪽 · 업데이트 오른쪽")
            t.ok(abs((bd["y"] + bd["height"] / 2) - (ub["y"] + ub["height"] / 2)) <= 3, f"카드{i+1} 배지·업데이트 같은 줄")
            t.ok(c.locator(".ic-title").bounding_box()["y"] >= bd["y"] + bd["height"], f"카드{i+1} 제목은 배지 아래")
            t.ok(lbox["y"] >= c.locator(".ic-title").bounding_box()["y"] + c.locator(".ic-title").bounding_box()["height"], f"카드{i+1} one_liner 는 제목 아래")
        ib = page.locator(".info-card").first.bounding_box()
        if len(ISSUES) <= 4:
            t.ok(ib and ib["y"] < 844, f"'이렇게 정리합니다' 안내 카드 첫 화면 노출 (top={round(ib['y']) if ib else None})")
        else:
            t.ok(ib and ib["y"] >= boxes[-1]["y"] + boxes[-1]["height"],
                 f"'이렇게 정리합니다' 안내 카드가 카드 아래 (top={round(ib['y']) if ib else None})")
        t.ok(page.locator(".info-card").first.locator("h2").inner_text() == "이렇게 정리합니다", "안내 카드 제목")
        t.ok("의견·해석·평가 없이" in page.locator(".info-card").first.inner_text(), "안내 카드 문구")

        # 완료 상태 배지 — 진행 중 현안과 한눈에 구분
        print("== 2-0b. 완료 상태 배지 (진행 중과 구분)")
        done_issues = [x for x in ISSUES if x["status"] == "완료"]
        t.ok(len(done_issues) >= 1, "완료 상태 현안 ≥1건")
        for dit in done_issues:
            dcard = page.locator(f'.issue-card[data-issue="{dit["id"]}"]')
            dbadge = dcard.locator(".status-badge")
            t.ok(dbadge.inner_text().strip() == "완료", f"[{dit['id']}] 상태 배지 '완료' ({dbadge.inner_text().strip()!r})")
            t.ok("is-done" in (dbadge.get_attribute("class") or ""), f"[{dit['id']}] 완료 배지 is-done 클래스")
            t.ok(dbadge.evaluate("e => getComputedStyle(e).color") == "rgb(51, 65, 85)", f"[{dit['id']}] 라이트 완료 배지 슬레이트 (#334155) ({dbadge.evaluate('e => getComputedStyle(e).color')})")
            t.ok(dbadge.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(233, 236, 240)", f"[{dit['id']}] 라이트 완료 배지 배경 (#E9ECF0) ({dbadge.evaluate('e => getComputedStyle(e).backgroundColor')})")
            dbx = dcard.bounding_box()
            pcount = sum(1 for x in ISSUES if x["status"] != "완료")
            plast = page.locator(".issue-card").nth(pcount - 1).bounding_box()
            t.ok(dbx and plast and dbx["y"] >= plast["y"] + plast["height"], f"[{dit['id']}] 완료 카드는 진행 중 카드 아래 (top={round(dbx['y']) if dbx else None})")
        for pit in ISSUES:
            if pit["status"] == "완료":
                continue
            pbadge = page.locator(f'.issue-card[data-issue="{pit["id"]}"] .status-badge')
            t.ok("is-done" not in (pbadge.get_attribute("class") or ""), f"[{pit['id']}] 진행 중 배지는 is-done 아님")
            t.ok(pbadge.evaluate("e => getComputedStyle(e).color") == "rgb(28, 107, 68)", f"[{pit['id']}] 라이트 진행 중 배지 초록 (#1C6B44)")
            t.ok(pbadge.evaluate("e => getComputedStyle(e).color") != page.locator('.issue-card[data-issue="' + done_issues[0]["id"] + '"] .status-badge').evaluate("e => getComputedStyle(e).color") if done_issues else True, f"[{pit['id']}] 진행 중·완료 배지 색 구분")
        body_txt = page.inner_text("body")
        hits = [w for w in BANNED if w in body_txt]
        t.ok(not hits, f"화면 금지 가치판단 표현 0건 ({hits})")
        for it in ISSUES:
            t.ok(it["one_liner"] in body_txt, f"one_liner 화면 노출 {it['id']}")
            t.ok(not any(w in it["one_liner"] for w in BANNED), f"one_liner 금지 표현 0건 {it['id']}")

        # ── 2-1. 상단 진안신문 링크 (모바일 라이트) ────────────
        print("== 2-1. 상단 진안신문 링크")
        nb = page.locator("#janewsBar")
        t.ok(nb.count() == 1, "진안신문 링크 1개")
        t.ok(nb.is_visible(), "진안신문 링크 보임")
        t.ok(nb.get_attribute("href") == "https://www.janews.co.kr/", f"href https://www.janews.co.kr/ ({nb.get_attribute('href')})")
        t.ok(nb.get_attribute("target") == "_blank", "target=_blank")
        nrel = (nb.get_attribute("rel") or "").split()
        t.ok("noopener" in nrel and "noreferrer" in nrel, f"rel=noopener noreferrer ({nb.get_attribute('rel')})")
        ntxt = " ".join(nb.inner_text().split())
        t.ok(ntxt == "진안 소식은 진안신문에서 ↗", f"문구 '진안 소식은 진안신문에서 ↗' ({ntxt!r})")
        nh = text_block_height(page, "#janewsBar")
        t.ok(0 < nh <= 22, f"모바일 390: 1줄 ({nh}px)")
        bb = nb.bounding_box(); bn = page.locator(".banner").bounding_box()
        t.ok(bb and bn and abs(bb["y"] - (bn["y"] + bn["height"])) < 1, "중립성 배너 바로 아래")
        t.ok(bb and bb["height"] <= 36, f"슬림 높이 ({bb['height']:.1f}px <= 36)")
        t.ok(bb and bb["width"] == 390, f"가로 꽉 채움 ({bb['width']}px)")
        nbg = nb.evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(nbg == "rgb(255, 255, 255)", f"라이트 배경 화이트 (#FFFFFF) ({nbg})")
        ncol = nb.locator("b").evaluate("e => getComputedStyle(e).color")
        t.ok(ncol == "rgb(59, 52, 196)", f"진안신문 강조 인디고 (#3B34C4) ({ncol})")
        nfs = nb.evaluate("e => parseFloat(getComputedStyle(e).fontSize)")
        t.ok(nfs <= 13, f"작은 글자 ({nfs}px)")

        # ── 2-2. 의회방송 버튼 · 다음 일정 한 줄 ──────────────────
        print("== 2-2. 의회방송 버튼 + 다음 일정 한 줄")
        lbx = page.locator("#liveBox"); lbtn = page.locator("#liveBtn"); ls = page.locator("#liveStatus")
        t.ok(lbx.count() == 1 and lbtn.count() == 1 and lbtn.is_visible(), "의회방송 버튼 존재·보임")
        t.ok(lbtn.get_attribute("href") == "https://livecouncil.jinan.go.kr/", f"href https://livecouncil.jinan.go.kr/ ({lbtn.get_attribute('href')})")
        t.ok(lbtn.get_attribute("target") == "_blank", "target=_blank")
        lrel2 = (lbtn.get_attribute("rel") or "").split()
        t.ok("noopener" in lrel2 and "noreferrer" in lrel2, f"rel=noopener noreferrer ({lbtn.get_attribute('rel')})")
        t.ok("의회방송" in lbtn.inner_text() and "↗" in lbtn.inner_text(), f"버튼 문구 '의회방송 ↗' ({lbtn.inner_text()!r})")
        lj2 = json.load(open(os.path.join(ROOT, "data", "live.json"), encoding="utf-8"))
        hxb = page.locator(".hero h1").bounding_box(); btnb = lbtn.bounding_box(); wrapb = page.locator(".wrap").bounding_box()
        t.ok(btnb and hxb and btnb["x"] >= hxb["x"] + hxb["width"] - 1, "버튼은 타이틀 행 우측(제목 오른쪽)")
        t.ok(btnb and abs((btnb["x"] + btnb["width"]) - (wrapb["x"] + wrapb["width"] - 16)) <= 2.5, "버튼 우측 정렬")
        t.ok(btnb and hxb and abs((btnb["y"] + btnb["height"] / 2) - (hxb["y"] + hxb["height"] / 2)) <= 14, "버튼은 타이틀 행 안(세로 가운데 근처)")
        t.ok(ls.count() == 1 and ls.is_visible(), "버튼 밑 상태 한 줄 보임")
        t.ok(ls.inner_text().strip() == lj2["status_text"], f"상태 줄 = data/live.json status_text ({ls.inner_text()!r})")
        lsb = ls.bounding_box()
        t.ok(lsb and btnb and lsb["y"] >= btnb["y"] + btnb["height"] - 1, "상태 줄은 버튼 아래")
        t.ok(lsb and lsb["x"] >= 0 and lsb["x"] + lsb["width"] <= 390, f"상태 줄 화면 안 ({round(lsb['width']) if lsb else None}px)")
        t.ok(ls.evaluate("e => e.scrollWidth - e.clientWidth") <= 1, "상태 줄 말줄임 없음")
        t.ok(page.locator(".banner").count() == 1, "상단 배너는 중립성 배너 1개뿐(라이브 띠·배너 없음)")
        t.ok("is-live" not in (lbx.get_attribute("class") or ""), "평소에는 is-live 아님")
        t.ok(lbx.locator(".live-dot").is_hidden(), "평소에는 빨간 점 숨김")

        # ── 2-3. 하단 문구: 제보·정정 요청은 카드에만 · 푸터 중복 제거 · 줄바꿈 ──
        print("== 2-3. 제보·정정 요청 줄바꿈 · 푸터 중복 제거")
        contact = DATA["meta"]["contact"]
        ccard = page.locator(".info-card").filter(has_text="제보 · 정정 요청")
        t.ok(ccard.count() == 1, "제보·정정 요청 카드 1개")
        cpt = ccard.locator("p").first
        t.ok(contact.split(" 확인 후")[0] in cpt.inner_text(), "제보·정정 요청 카드 안내 문장 유지")
        t.ok("<br>확인 후 반영합니다." in cpt.inner_html(), "카드: '확인 후' 앞 <br> 줄바꿈")
        clines = [l.strip() for l in cpt.inner_text().split("\n") if l.strip()]
        t.ok(len(clines) == 2 and clines[0].endswith("알려 주세요.") and clines[1] == "확인 후 반영합니다.", f"카드 2줄: 첫 줄 '…알려 주세요.' / 둘째 줄 '확인 후 반영합니다.' ({clines})")
        foot_txt = page.locator("footer").inner_text()
        t.ok(contact.split(" 확인 후")[0].strip() not in foot_txt, "푸터에 제보·정정 문장 중복 없음")
        t.ok(page.locator("#footNotice").count() == 0, "푸터 중복 문구 요소(#footNotice) 없음")
        t.ok("진안 현안 따라가기 · issue.jin-an.kr" in foot_txt and "마지막 정리" in foot_txt, "푸터 제목·마지막 정리 유지")
        t.ok("해볼락 홈페이지" in foot_txt and "↗" in foot_txt, "푸터 해볼락 홈페이지 링크 유지")
        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(200)
        shot(page, "local_bottom_contact_mobile.png")
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(150)

        t.ok(overflow(page) <= 0, f"모바일 목록 가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"모바일 목록 콘솔 오류 0 ({errors[:2]})")
        shot(page, "local_list_mobile.png")
        t.ok(page.locator("#installBar").is_visible(), "하단 홈 화면에 추가 배너 표시")
        t.ok(page.locator("#backBtn").is_hidden(), "목록에서는 뒤로 버튼 숨김")

        # ── 2-4. 라이브 방송 중(모의 data/live.json) — 빨간 점 + LIVE 의회방송 ──
        print("== 2-4. 라이브 방송 중 상태(모의 live.json)")
        ctxl = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="light", device_scale_factor=2)
        plv = ctxl.new_page()
        plv_err = []
        plv.on("console", lambda m: plv_err.append(m.text) if m.type == "error" else None)
        plv.on("pageerror", lambda e: plv_err.append(str(e)))
        mock_live = {"live": True, "live_title": "본회의", "status_text": "지금 방송 중 · 본회의", "next_session": None,
                     "checked_at": "2026-12-27T10:00:00+09:00", "degraded": False, "sources": {}}
        plv.route("**/data/live.json", lambda route: route.fulfill(status=200, content_type="application/json",
                                                                   body=json.dumps(mock_live, ensure_ascii=False)))
        plv.goto(BASE + "/", wait_until="networkidle"); plv.wait_for_selector(".issue-card"); plv.wait_for_timeout(200)
        t.ok("is-live" in (plv.locator("#liveBox").get_attribute("class") or ""), "라이브: #liveBox.is-live")
        t.ok("LIVE 의회방송" in plv.locator("#liveBtn").inner_text(), f"라이브: 버튼 'LIVE 의회방송' ({plv.locator('#liveBtn').inner_text()!r})")
        t.ok(plv.locator("#liveStatus").inner_text().strip() == "지금 방송 중 · 본회의", f"라이브: 상태 줄 ({plv.locator('#liveStatus').inner_text()!r})")
        t.ok(plv.locator(".live-dot").is_visible(), "라이브: 빨간 점 표시")
        dotc = plv.locator(".live-dot").evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(dotc == "rgb(229, 72, 77)", f"라이브: 빨간 점 #E5484D ({dotc})")
        lvc = plv.locator("#liveStatus").evaluate("e => getComputedStyle(e).color")
        t.ok(lvc == "rgb(180, 35, 24)", f"라이브: 상태 줄 빨강 (#B42318) ({lvc})")
        t.ok(overflow(plv) <= 0, f"라이브 모의 목록 넘침 0 ({overflow(plv)})")
        plv.screenshot(path=os.path.join(PREVIEW, "local_live_state_mobile.png"))
        t.ok(not plv_err, f"라이브 모의 콘솔 오류 0 ({plv_err[:2]})")
        ctxl.close()

        # ── 3. 상세: 타임라인 (모바일 라이트) ───────────────────
        print("== 3. 상세 타임라인 390×844 라이트")
        page.locator('.issue-card[data-issue="observatory"]').click()
        page.wait_for_selector(".detail-head")
        page.wait_for_timeout(200)
        t.ok("#issue=observatory" in page.url, "해시 라우팅 #issue=observatory")
        t.ok("마이산 목조전망대 추진" in page.locator(".detail-head h1").inner_text(), "상세 제목")
        t.ok(page.locator("#janewsBar").is_visible(), "상세에서도 상단 진안신문 링크 유지")
        tl = ISSUES[0]["timeline"]
        t.ok(page.locator(".tl-item").count() == len(tl), f"타임라인 노드 {len(tl)}개")
        first = page.locator(".tl-item").first
        t.ok("is-latest" in (first.get_attribute("class") or ""), "첫 노드(최신) 강조")
        t.ok(tl[-1]["label"] in first.inner_text(), "최신 날짜가 맨 위")
        t.ok(page.locator(".tl-item .tl-card .badge").count() >= len(tl), "노드마다 유형 배지")
        t.ok(page.locator(".tl-item .tl-text").count() == len(tl), "노드마다 사실 문장")
        links = page.locator(".tl-item .src-link")
        t.ok(links.count() >= len(tl), "노드마다 원문 링크 ≥1")
        t.ok(links.first.get_attribute("target") == "_blank", "원문 링크 새 창")
        t.ok("원문 보기" in links.first.inner_text() and "↗" in links.first.inner_text(), "원문 보기 ↗ 문구")
        t.ok(page.locator(".tabs .tab").count() == 3, "탭 3개")
        t.ok(page.locator('#tab-timeline').get_attribute("aria-selected") == "true", "기본 탭 = 타임라인")
        t.ok(overflow(page) <= 0, f"상세 타임라인 가로 넘침 0px ({overflow(page)})")
        t.ok(not errors, f"상세 콘솔 오류 0 ({errors[:2]})")
        shot(page, "local_detail_timeline.png")
        t.ok(page.locator("#backBtn").is_visible(), "상세에서 뒤로 버튼 표시")

        # 정렬 전환
        print("== 4. 정렬 · 탭 전환")
        page.locator('.seg button[data-sort="asc"]').click()
        page.wait_for_timeout(150)
        t.ok(tl[0]["label"] in page.locator(".tl-item").first.inner_text(), "과거순: 첫 노드 = 가장 오래된 날짜")
        page.locator('.seg button[data-sort="desc"]').click()
        page.wait_for_timeout(150)
        t.ok(tl[-1]["label"] in page.locator(".tl-item").first.inner_text(), "최신순 복귀")

        page.locator('#tab-stances').click()
        page.wait_for_selector(".stance-card")
        page.wait_for_timeout(200)
        t.ok("tab=stances" in page.url, "탭 해시 tab=stances")
        t.ok(page.locator(".stance-card").count() == 3, "입장 카드 3장")
        labels = page.locator(".stance-title").all_inner_texts()
        t.ok(labels == [s["label"] for s in ISSUES[0]["stances"]], f"입장 카드 라벨 {labels}")
        t.ok(page.locator(".stance-card").first.get_attribute("data-key") == "pro", "첫 카드 pro")
        t.ok(page.locator(".stance-item").count() == sum(len(s["items"]) for s in ISSUES[0]["stances"]), "입장 항목 수")
        t.ok(page.locator(".stance-item .src-link").count() >= page.locator(".stance-item").count(), "입장 항목마다 출처 링크")
        t.ok(overflow(page) <= 0, f"입장 정리 가로 넘침 0px ({overflow(page)})")
        shot(page, "local_detail_stances.png")

        page.locator('#tab-sources').click()
        page.wait_for_selector(".src-group")
        page.wait_for_timeout(200)
        t.ok("tab=sources" in page.url, "탭 해시 tab=sources")
        rows = page.locator(".src-row")
        uniq = set()
        for tt in ISSUES[0]["timeline"]:
            for s in tt["sources"]:
                uniq.add(s["url"])
        for st in ISSUES[0]["stances"]:
            for item in st["items"]:
                for s in item["sources"]:
                    uniq.add(s["url"])
        t.ok(rows.count() == len(uniq), f"출처 모아보기 중복 제거 {rows.count()} == {len(uniq)}")
        t.ok(page.locator(".src-group").count() >= 2, "출처 유형별 묶음")
        t.ok(overflow(page) <= 0, f"출처 탭 가로 넘침 0px ({overflow(page)})")
        shot(page, "local_detail_sources.png")

        page.locator('#tab-timeline').click()
        page.wait_for_selector(".tl-item")
        t.ok("tab=" not in page.url, "타임라인 탭 해시 정리")
        t.ok(page.locator(".tl-item").count() == len(tl), "타임라인 복귀")

        # 뒤로 버튼
        page.locator("#backBtn").click()
        page.wait_for_selector(".issue-card")
        t.ok(page.locator(".issue-card").count() == len(ISSUES), "뒤로 → 목록")

        # ── 4-1. 카드 3건 모두 클릭 → 해당 타임라인 상세로 이동 ────────
        print(f"== 4-1. 카드 클릭 → 상세 이동 ({len(ISSUES)}건)")
        for it in ISSUES:
            page.locator(f'.issue-card[data-issue="{it["id"]}"]').click()
            page.wait_for_selector(".detail-head h1")
            page.wait_for_timeout(150)
            t.ok(page.url.endswith("#issue=" + it["id"]), f"[{it['id']}] 카드 클릭 → #issue 해시")
            t.ok(page.locator(".detail-head h1").inner_text() == it["title"], f"[{it['id']}] 카드 클릭 → 상세 제목")
            t.ok(page.locator(".tl-item").count() == len(it["timeline"]), f"[{it['id']}] 카드 클릭 → 타임라인 {len(it['timeline'])}건")
            t.ok(page.locator('#tab-timeline').get_attribute("aria-selected") == "true", f"[{it['id']}] 카드 클릭 → 기본 타임라인 탭")
            t.ok(page.locator("#backBtn").is_visible(), f"[{it['id']}] 상세 뒤로 버튼")
            page.locator("#backBtn").click()
            page.wait_for_selector(".issue-card")
            page.wait_for_timeout(150)
            t.ok(page.locator(".issue-card").count() == len(ISSUES), f"[{it['id']}] 뒤로 → 목록 복귀")
            t.ok(page.locator(".issue-card").first.locator(".ic-line").is_visible(), f"[{it['id']}] 목록 복귀 후 컴팩트 카드")

        # ── 5. 나머지 현안 2건: 직접 진입 + 모든 탭 ──────────────
        print("== 5. 모든 현안 상세 (직접 해시 진입)")
        for it in ISSUES:
            ctx2, p2, err2 = open_page(browser, 390, 844, "light", url=BASE + "/#issue=" + it["id"])
            t.ok(it["title"] in p2.locator(".detail-head h1").inner_text(), f"[{it['id']}] 직접 진입 제목")
            t.ok(p2.locator(".detail-status .status-badge").inner_text().strip() == it["status"], f"[{it['id']}] 상세 상태 배지 {it['status']}")
            if it["status"] == "완료":
                t.ok("is-done" in (p2.locator(".detail-status .status-badge").get_attribute("class") or ""), f"[{it['id']}] 상세 완료 배지 is-done")
            if it.get("map"):
                p2.wait_for_selector(".map-card .leaflet-container", timeout=10000)
                p2.wait_for_timeout(300)
                t.ok(p2.locator(".map-card").count() == 1, f"[{it['id']}] 지도 카드 존재")
                t.ok(p2.locator(".map-card .leaflet-container").is_visible(), f"[{it['id']}] Leaflet 지도 렌더")
                dbg = p2.evaluate("() => window.__issueMapDebug || null")
                t.ok(bool(dbg) and dbg.get("ready") is True and dbg.get("id") == it["id"], f"[{it['id']}] 지도 초기화 ready ({dbg})")
                t.ok(bool(dbg) and isinstance(dbg.get("zoom"), int), f"[{it['id']}] 지도 렌더 줌 기록 ({dbg.get('zoom') if dbg else None})")
                if it["id"] == "observatory":
                    t.ok(dbg.get("zoom") == 15, f"[observatory] 지도 줌 15 — 기존 17에서 2단계 줌아웃 ({dbg.get('zoom')})")
                    t.ok(dbg.get("center") and abs(dbg["center"][0] - it["map"]["center"][0]) < 5e-5 and abs(dbg["center"][1] - it["map"]["center"][1]) < 5e-5,
                         f"[observatory] 지도 중심 좌표 유지 ({dbg.get('center')})")
                exp_m = len(it["map"].get("markers", []))
                exp_c = sum(len(g.get("areas", [])) for g in it["map"].get("groups", []))
                t.ok(bool(dbg) and dbg.get("markers") == exp_m and dbg.get("circles") == exp_c,
                     f"[{it['id']}] 지도 마커 {exp_m}·원 {exp_c} ({dbg})")
                mb = p2.locator(".map-card").bounding_box(); tb = p2.locator(".tabs-bar").bounding_box()
                t.ok(mb and tb and mb["y"] < tb["y"], f"[{it['id']}] 지도 카드는 탭 위(상단)")
                t.ok(p2.locator(".map-card .map-badge").inner_text().strip() == it["map"]["badge"], f"[{it['id']}] 지도 배지 '{it['map']['badge']}'")
                t.ok("주의" in p2.locator(".map-card .map-note").inner_text(), f"[{it['id']}] 지도 주의 문구")
                ml = p2.locator(".map-card .map-link")
                t.ok(ml.count() == 2, f"[{it['id']}] 카카오맵·네이버지도 링크 2개")
                mlinks = ml.evaluate_all("els => els.map(e => ({href:e.getAttribute('href'), target:e.getAttribute('target'), rel:e.getAttribute('rel')}))")
                t.ok(all(x["target"] == "_blank" and "noopener" in (x["rel"] or "") and "noreferrer" in (x["rel"] or "") for x in mlinks), f"[{it['id']}] 지도 링크 새 창·rel")
                t.ok(all(x["href"].startswith("https://map.") for x in mlinks), f"[{it['id']}] 지도 링크 도메인")
                t.ok(p2.locator(".map-card .map-src").count() == 1 and p2.locator(".map-card .map-src").inner_text().strip().startswith("좌표:"), f"[{it['id']}] 좌표 출처 표기")
                t.ok(p2.locator(".map-card .map-fallback").is_hidden(), f"[{it['id']}] 지도 fallback 숨김(정상 렌더)")
                if it["id"] == "studentwelfare":
                    t.ok(p2.locator(".map-card .map-pin.site").count() == 1, "[studentwelfare] 예정 부지 핀 1개")
                    t.ok(p2.locator(".map-card .leaflet-marker-icon").count() == 4, "[studentwelfare] 비교 기준점 포함 마커 4개")
                    t.ok("3203-30" in p2.locator(".map-card .map-note").inner_text(), "[studentwelfare] 공공데이터 주소 3203-30 표기")
                if it["id"] == "observatory":
                    t.ok(p2.locator(".map-card .leaflet-overlay-pane path").count() == 1, "[observatory] 사업 대지 원 1개")
                    t.ok("253-8" in p2.locator(".map-card").inner_text(), "[observatory] 군하리 253-8 지번 표기")
            else:
                t.ok(p2.locator(".map-card").count() == 0, f"[{it['id']}] 지도 카드 없음")
            t.ok(p2.locator(".tl-item").count() == len(it["timeline"]), f"[{it['id']}] 타임라인 {len(it['timeline'])}개")
            p2.locator('#tab-stances').click(); p2.wait_for_selector(".stance-card"); p2.wait_for_timeout(120)
            t.ok(p2.locator(".stance-card").count() == 3, f"[{it['id']}] 입장 카드 3장")
            t.ok(overflow(p2) <= 0, f"[{it['id']}] 입장 탭 넘침 0 ({overflow(p2)})")
            p2.locator('#tab-sources').click(); p2.wait_for_selector(".src-row"); p2.wait_for_timeout(120)
            t.ok(p2.locator(".src-row").count() > 0, f"[{it['id']}] 출처 목록")
            t.ok(overflow(p2) <= 0, f"[{it['id']}] 출처 탭 넘침 0 ({overflow(p2)})")
            t.ok(not err2, f"[{it['id']}] 콘솔 오류 0 ({err2[:2]})")
            if it["id"] == "transmission":
                # ── 5-2. 송전탑 대개편: 한 줄 요약 · 4개 노선 현황판 · 공식 지도/회의록 · 용어 토글 · 노선 필터 ──
                print("== 5-2. 송전탑 개편 (요약·현황판·공식 링크·용어·필터)")
                ovd = it["overview"]
                norm = lambda s: " ".join(s.split())
                t.ok("map" not in it, "[transmission] 자체 반투명 원 지도 데이터(map) 제거")
                t.ok(p2.locator(".map-card").count() == 0 and p2.locator(".leaflet-container").count() == 0,
                     "[transmission] 상단 자체 Leaflet 지도 0")
                p2.evaluate("() => window.scrollTo(0, 0)"); p2.wait_for_timeout(200)
                shot(p2, "local_transmission_top_mobile.png")

                # ① 한 줄 요약
                hl = p2.locator(".tl-headline")
                t.ok(hl.count() == 1 and hl.inner_text().strip() == ovd["headline"], f"[transmission] 한 줄 요약 문구 ({hl.inner_text().strip()[:30]!r})")
                t.ok("신설 3개" in hl.inner_text() and "증설 1개" in hl.inner_text(), "[transmission] 한 줄 요약 = 신설 3 + 증설 1")
                hb = hl.bounding_box(); h1b = p2.locator(".detail-head h1").bounding_box(); bb = p2.locator(".route-board").bounding_box()
                t.ok(hb and h1b and bb and h1b["y"] < hb["y"] < bb["y"], "[transmission] 순서: 제목 → 한 줄 요약 → 현황판")
                t.ok(hb and hb["y"] + hb["height"] <= 844, f"[transmission] 한 줄 요약이 첫 화면 안 (bottom={round(hb['y']+hb['height']) if hb else None})")

                # ② 4개 노선 현황판
                cards = p2.locator(".route-board .rb-card")
                t.ok(cards.count() == 4, f"[transmission] 노선 현황판 카드 4장 ({cards.count()})")
                t.ok(all(c.evaluate("e => e.tagName") == "BUTTON" for c in cards.all()), "[transmission] 노선 카드는 버튼(탭 가능)")
                names = [norm(x) for x in p2.locator(".rb-name").all_inner_texts()]
                t.ok(names == ["신정읍-신계룡 345kV", "신임실-신계룡 345kV", "신장수-무주영동 345kV", "신장수-신옥천 345kV"], f"[transmission] 카드 노선명 4개 ({names})")
                flags = [norm(x) for x in p2.locator(".rb-flag").all_inner_texts()]
                t.ok(flags == ["9차 전기본 · 가장 빠름", "10차 전기본 · 진행 중", "10차 전기본 · 진행 중", "11차 전기본 · 증설"], f"[transmission] 전기본 차수·구분 배지 ({flags})")
                targets = [norm(x) for x in p2.locator(".rb-target").all_inner_texts()]
                t.ok(targets == ["목표 2029", "목표 2030", "목표 2031", "목표 2031"], f"[transmission] 목표 연도 ({targets})")
                rb = lambda i: p2.locator(".rb-card").nth(i)
                steps0 = [norm(x) for x in rb(0).locator(".rb-step").all_inner_texts()]
                t.ok(len(steps0) == 4 and all(k in steps0[0] for k in ["대역"]) and "후보노선" in steps0[1] and "최적경과지(안)" in steps0[2] and "착공" in steps0[3], f"[transmission] 신정읍-신계룡 단계 ({steps0})")
                st_cls = lambda i: [s.get_attribute("class") for s in rb(i).locator(".rb-step").all()]
                t.ok(st_cls(0) == ["rb-step done", "rb-step done", "rb-step current", "rb-step todo"], f"[transmission] 신정읍-신계룡 진도(● ● ◉ ○) ({st_cls(0)})")
                t.ok("◉" in rb(0).locator(".rb-steps").inner_text() and "○" in rb(0).locator(".rb-steps").inner_text() and "●" in rb(0).locator(".rb-steps").inner_text(), "[transmission] 진도 기호 ● ◉ ○ 표시")
                steps1 = [norm(x) for x in rb(1).locator(".rb-step").all_inner_texts()]
                t.ok(len(steps1) == 4 and "후보경과대역" in steps1[1] and st_cls(1) == ["rb-step done", "rb-step current", "rb-step todo", "rb-step todo"], f"[transmission] 신임실-신계룡 단계·진도 ({steps1} / {st_cls(1)})")
                steps2 = [norm(x) for x in rb(2).locator(".rb-step").all_inner_texts()]
                t.ok(len(steps2) == 4 and "최적경과대역" in steps2[1] and "후보경과지" in steps2[2] and st_cls(2) == ["rb-step done", "rb-step current", "rb-step todo", "rb-step todo"], f"[transmission] 신장수-무주영동 단계·진도 ({steps2} / {st_cls(2)})")
                t.ok(rb(3).locator(".rb-step").count() == 0 and "기존 선로 용량 증대" in rb(3).locator(".rb-desc").inner_text() and "신규 철탑 신설 아님" in rb(3).locator(".rb-desc").inner_text(), "[transmission] 신장수-신옥천 증설 설명")
                l0, l1, l2, l3 = [norm(rb(i).locator(".rb-local").inner_text()) for i in range(4)]
                t.ok("부귀" in l0 and "주천" in l0 and "10/27" in l0, f"[transmission] 신정읍-신계룡 진안 관련 ({l0})")
                t.ok("11개 읍·면 전역" in l1 and "12/24" in l1, f"[transmission] 신임실-신계룡 진안 관련 ({l1})")
                t.ok("동향" in l2 and "안천" in l2 and "진안읍" in l2 and "세부 리" in l2, f"[transmission] 신장수-무주영동 진안 관련 ({l2})")
                t.ok("진안" in l3 and "안천" in l3 and "동향" in l3, f"[transmission] 신장수-신옥천 진안 관련 ({l3})")

                # ③ 공식 지도 · 회의록 바로가기
                off = p2.locator(".official")
                t.ok(off.count() == 1 and off.locator(".off-group").count() == 2, "[transmission] 공식 카드 · 두 소그룹")
                gm = off.locator('.off-group[data-group="map"]')
                gn = off.locator('.off-group[data-group="minutes"]')
                t.ok("지도" in gm.locator(".off-glabel").inner_text() and "사업자료" in gm.locator(".off-glabel").inner_text(), f"[transmission] 그룹1 라벨 ({norm(gm.locator('.off-glabel').inner_text())})")
                t.ok("회의록" in gn.locator(".off-glabel").inner_text() and "결과" in gn.locator(".off-glabel").inner_text(), f"[transmission] 그룹2 라벨 ({norm(gn.locator('.off-glabel').inner_text())})")
                exp_links = sum(len(g["items"]) for g in ovd["official"]["groups"])
                links = off.locator(".off-link")
                t.ok(exp_links == 8 and links.count() == exp_links, f"[transmission] 공식 링크 {exp_links}개")
                t.ok(gm.locator(".off-tag.map").count() == gm.locator(".off-link").count() and gn.locator(".off-tag.minutes").count() == gn.locator(".off-link").count(), "[transmission] 그룹별 다른 배지 색(지도=인디고 / 회의록=블루)")
                t.ok(gm.locator(".off-tag.map").first.evaluate("e => getComputedStyle(e).color") != gn.locator(".off-tag.minutes").first.evaluate("e => getComputedStyle(e).color"), "[transmission] 지도·회의록 배지 색 구분")
                linfo = links.evaluate_all("els => els.map(e => ({href: e.getAttribute('href'), target: e.getAttribute('target'), rel: e.getAttribute('rel') || ''}))")
                t.ok(all(x["target"] == "_blank" and "noopener" in x["rel"] and "noreferrer" in x["rel"] for x in linfo), "[transmission] 공식 링크 새 창 · rel=noopener noreferrer")
                t.ok(all(x["href"].startswith("https://") for x in linfo), "[transmission] 공식 링크 https")
                hrefs = [x["href"] for x in linfo]
                for must, lab in [("dataSid=217300", "진안군청 11/06 최적경과지(안) 결정 결과"), ("dataSid=216279", "진안군청 09/30 주민보고회 자료 PDF"),
                                  ("k-gridinfo.kr", "한전 전력망 계통도"), ("geumsan.go.kr/kr/html/sub05/050413.html", "금산군청 송전선로 게시판"),
                                  ("wanju.go.kr", "완주군청 9차 회의 결과 알림"), ("BBS_0000235", "진안군청 송전선로 게시판")]:
                    t.ok(any(must in u for u in hrefs), f"[transmission] 공식 링크 포함: {lab}")
                maptxt = gm.inner_text()
                t.ok("최적경과지(안)" in maptxt and "주민보고회" in maptxt and "계통도" in maptxt, "[transmission] 지도·사업자료 3개 항목")
                mntxt = gn.inner_text()
                t.ok("31쪽" in mntxt and "금산군청" in mntxt, "[transmission] 금산군청 회의록 31쪽 안내")
                t.ok("28건" in mntxt and "회의록 첨부 0건" in mntxt, "[transmission] 진안군청 게시판 사실 표기(28건 확인 · 회의록 첨부 0건)")
                t.ok("HTTP 416" in mntxt and "직접 확인" in mntxt, "[transmission] 완주군청 접근 제한 안내")
                t.ok("9차 회의 결과" in mntxt and "2026.12.24" in mntxt, "[transmission] 완주군청 9차 회의 결과 알림(12/24)")
                nt = norm(off.locator(".off-notice").inner_text())
                t.ok("자유이용 불가" in nt and "복제하지 않고" in nt and "공식 원문 링크" in nt, f"[transmission] 저작권 안내 문구 ({nt})")
                t.ok(off.locator("img, iframe, embed, object").count() == 0, "[transmission] 공식 지도·PDF 원문 임베드·복제 없음(링크만)")
                t.ok(p2.locator(".official").count() == 1, "[transmission] 공식 카드 1개")

                # ④ 쉬운 용어 3줄 (접이식 · 기본 닫힘)
                gl = p2.locator("#glossary")
                t.ok(gl.count() == 1 and gl.evaluate("e => e.tagName") == "DETAILS", "[transmission] 용어 토글 details")
                t.ok(gl.evaluate("e => e.open") is False, "[transmission] 용어 토글 기본 닫힘")
                t.ok(gl.locator("li").first.is_hidden(), "[transmission] 닫힘 상태에서 용어 본문 숨김")
                gsum = norm(gl.locator("summary").inner_text())
                t.ok("9·10·11차" in gsum and "경과대역" in gsum and "경과지" in gsum and "뭔가요" in gsum, f"[transmission] 용어 토글 버튼 문구 ({gsum})")
                gl.locator("summary").click(); p2.wait_for_timeout(200)
                t.ok(gl.evaluate("e => e.open") is True, "[transmission] 용어 토글 클릭 → 열림")
                gitems = [norm(x) for x in gl.locator("li").all_inner_texts()]
                t.ok(len(gitems) == 3 and all(gl.locator("li").nth(i).is_visible() for i in range(3)), f"[transmission] 용어 3줄 ({len(gitems)})")
                t.ok("전력수급기본계획" in gitems[0] and "전기본" in gitems[0], "[transmission] 용어1: 9·10·11차 = 전기본 회차")
                t.ok("대역" in gitems[1] and "경과지" in gitems[1], "[transmission] 용어2: 경과대역 → 경과지")
                t.ok("입지선정위" in gitems[2] and "회의체" in gitems[2], "[transmission] 용어3: 입지선정위")

                # ⑤ 탭 & 노선별 필터 칩 (타임라인)
                p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(200)
                chips = p2.locator(".line-chips .line-chip")
                t.ok(chips.count() == 6, f"[transmission] 필터 칩 6개 ({chips.count()})")
                ctexts = [norm(x) for x in chips.all_inner_texts()]
                t.ok(ctexts == ["전체 20", "신정읍-신계룡 6", "신임실-신계룡 2", "신장수-무주영동 3", "증설 1", "공통/대책위 11"], f"[transmission] 필터 칩 이름·건수 ({ctexts})")
                lines_data = [tt.get("lines", []) for tt in it["timeline"]]
                t.ok(all(len(x) >= 1 for x in lines_data), "[transmission] 모든 타임라인 항목에 노선 태그 ≥1")
                keys = {"sinjeongeup", "sinimsil", "sinjangsu", "increase", "common"}
                t.ok(all(set(x) <= keys for x in lines_data), "[transmission] 노선 태그는 정해진 키만")
                t.ok(sum(1 for x in lines_data if "sinjeongeup" in x) == 6 and sum(1 for x in lines_data if "sinimsil" in x) == 2 and sum(1 for x in lines_data if "sinjangsu" in x) == 3 and sum(1 for x in lines_data if "increase" in x) == 1 and sum(1 for x in lines_data if "common" in x) == 11, "[transmission] 노선 태그 데이터 건수 일치")
                t.ok(p2.locator(".tl-item").count() == 20 and "기록 20건" in norm(p2.locator(".tl-count").inner_text()), "[transmission] 전체 20건")
                t.ok(p2.locator(".tl-item .badge.line").count() >= 20, f"[transmission] 타임라인 카드 노선 배지 ({p2.locator('.tl-item .badge.line').count()})")
                t.ok(chips.nth(0).get_attribute("aria-pressed") == "true", "[transmission] 기본 선택 = 전체")
                p2.evaluate("() => { const el = document.querySelector('#tabsBar'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 2); }")
                p2.wait_for_timeout(200)

                # 칩 클릭 → 신정읍-신계룡 6건
                p2.locator('.line-chip[data-line="sinjeongeup"]').click(); p2.wait_for_timeout(200)
                t.ok(p2.locator(".tl-item").count() == 6, f"[transmission] 칩 신정읍-신계룡 → 6건 ({p2.locator('.tl-item').count()})")
                t.ok(all("sinjeongeup" in (x.get_attribute("data-line") or "") for x in p2.locator(".tl-item").all()), "[transmission] 필터된 항목 모두 신정읍-신계룡 태그")
                tcount = norm(p2.locator(".tl-count").inner_text())
                t.ok("기록 6건" in tcount and "전체 20건" in tcount, f"[transmission] 필터 건수 표시 ({tcount})")
                t.ok(p2.locator('.line-chip[data-line="sinjeongeup"]').get_attribute("aria-pressed") == "true" and p2.locator('.line-chip[data-line="all"]').get_attribute("aria-pressed") == "false", "[transmission] 선택 칩 aria-pressed 전환")
                t.ok("is-active" in (p2.locator('.rb-card[data-route="sinjeongeup"]').get_attribute("class") or "") and p2.locator(".rb-card.is-active").count() == 1, "[transmission] 선택 노선 카드 하이라이트")
                shot(p2, "local_transmission_filter_mobile.png")

                # 노선 카드 탭 → 타임라인 필터 자동 전환 + 부드럽게 스크롤
                p2.evaluate("() => window.scrollTo(0, 0)"); p2.wait_for_timeout(150)
                p2.locator('.rb-card[data-route="sinjangsu"]').click(); p2.wait_for_timeout(900)
                t.ok(p2.locator(".tl-item").count() == 3, f"[transmission] 노선 카드 탭 → 신장수-무주영동 3건 ({p2.locator('.tl-item').count()})")
                t.ok(p2.locator('.line-chip[data-line="sinjangsu"]').get_attribute("aria-pressed") == "true", "[transmission] 카드 탭 → 칩 자동 전환")
                t.ok("is-active" in (p2.locator('.rb-card[data-route="sinjangsu"]').get_attribute("class") or "") and p2.locator(".rb-card.is-active").count() == 1, "[transmission] 카드 탭 → 카드 하이라이트 전환")
                t.ok(p2.evaluate("window.scrollY") > 500, f"[transmission] 카드 탭 → 타임라인으로 스크롤 ({round(p2.evaluate('window.scrollY'))})")
                tb = p2.locator("#tabsBar").bounding_box()
                t.ok(tb and abs(tb["y"]) <= 6, f"[transmission] 스크롤 후 탭 바가 화면 맨 위 ({round(tb['y']) if tb else None})")

                # 증설 1건 · 공통/대책위 11건 · 전체 복귀
                p2.locator('.line-chip[data-line="increase"]').click(); p2.wait_for_timeout(200)
                t.ok(p2.locator(".tl-item").count() == 1 and "2026.09.29" in p2.locator(".tl-item .tl-date").first.inner_text(), "[transmission] 증설 1건(2026.09.29 주민보고회)")
                t.ok(p2.locator(".rb-card.is-active").count() == 1 and "increase" in (p2.locator(".rb-card.is-active").get_attribute("data-route") or ""), "[transmission] 증설 칩 → 증설 카드 하이라이트")
                p2.locator('.line-chip[data-line="common"]').click(); p2.wait_for_timeout(200)
                t.ok(p2.locator(".tl-item").count() == 11, f"[transmission] 공통/대책위 11건 ({p2.locator('.tl-item').count()})")
                t.ok(p2.locator(".rb-card.is-active").count() == 0, "[transmission] 공통/대책위는 노선 카드 하이라이트 없음")
                p2.locator('.line-chip[data-line="all"]').click(); p2.wait_for_timeout(200)
                t.ok(p2.locator(".tl-item").count() == 20 and "기록 20건" in norm(p2.locator(".tl-count").inner_text()), "[transmission] 전체 복귀 20건")
                t.ok(p2.locator(".badge.paid").count() >= 1, "진안신문 [구독자 전용] 배지 표시")
                t.ok(overflow(p2) <= 0, f"[transmission] 타임라인 가로 넘침 0 ({overflow(p2)})")
                shot(p2, "local_detail_transmission.png")

                # 출처 모아보기에도 노선 필터 적용
                p2.locator('#tab-sources').click(); p2.wait_for_selector(".src-row"); p2.wait_for_timeout(200)
                t.ok(p2.locator(".line-chips .line-chip").count() == 6, "[transmission] 출처 탭에도 노선 필터 칩")
                t.ok(p2.locator(".src-row").count() == 29 and "29" in p2.locator(".src-filter-count").inner_text(), f"[transmission] 출처 전체 29곳 ({p2.locator('.src-row').count()})")
                p2.locator('.line-chip[data-line="sinjeongeup"]').click(); p2.wait_for_timeout(200)
                exp_src = len(set(s["url"] for tt in it["timeline"] if "sinjeongeup" in tt.get("lines", []) for s in tt["sources"]))
                sfc = norm(p2.locator(".src-filter-count").inner_text())
                t.ok(p2.locator(".src-row").count() == exp_src, f"[transmission] 출처 필터 신정읍-신계룡 {exp_src}곳 ({p2.locator('.src-row').count()})")
                t.ok(f"{exp_src}" in sfc and "전체 29곳" in sfc, f"[transmission] 출처 필터 건수 표시 ({sfc})")
                t.ok(overflow(p2) <= 0, f"[transmission] 출처 탭(필터) 가로 넘침 0 ({overflow(p2)})")
                p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(150)
                t.ok(p2.locator(".tl-item").count() == 6, "[transmission] 출처에서 되돌아온 타임라인 필터 유지")
                t.ok(not err2, f"[transmission] 콘솔 오류 0 ({err2[:2]})")
                # 중간 화면 스크린샷: 용어 토글 펼침 + 필터 칩 + 타임라인(신정읍-신계룡)
                p2.locator("#glossary summary").click(); p2.wait_for_timeout(200)
                t.ok(p2.locator("#glossary").evaluate("e => e.open") is True, "[transmission] 타임라인 탭에서 용어 토글 열림(재확인)")
                p2.evaluate("() => { const el = document.querySelector('#glossary'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
                p2.wait_for_timeout(250)
                shot(p2, "local_transmission_mid_mobile.png")
                t.ok(overflow(p2) <= 0, f"[transmission] 중간 화면 넘침 0 ({overflow(p2)})")

                # 다른 현안은 기존 화면 유지(요약·핵심사실·지도)
                for oid in ("studentwelfare", "observatory"):
                    _, po, eo = open_page(browser, 390, 844, "light", url=BASE + "/#issue=" + oid)
                    t.ok(po.locator(".tl-headline").count() == 0 and po.locator(".route-board").count() == 0 and po.locator(".official").count() == 0 and po.locator(".line-chips").count() == 0, f"[{oid}] 송전탑 전용 블록 없음(기존 화면 유지)")
                    t.ok(po.locator(".detail-sum").is_visible() and po.locator(".facts").is_visible(), f"[{oid}] 요약·핵심사실 유지")
                    po.wait_for_selector(".map-card .leaflet-container", timeout=10000); po.wait_for_timeout(200)
                    t.ok(po.locator(".map-card .leaflet-container").is_visible(), f"[{oid}] 위치 지도 유지")
                    t.ok(not eo, f"[{oid}] 콘솔 오류 0")
                    po.context.close()
            if it["id"] == "audit2026":
                p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(200)
                sp = p2.locator(".tl-speaker")
                exp_sp = sum(len(re.findall(r"\[발언자: [^\]]+\]", tt["text"])) for tt in it["timeline"])
                t.ok(sp.count() == exp_sp and exp_sp >= 16, f"[audit2026] 발언자 강조 배지 {sp.count()}개 (== 표기 {exp_sp}개)")
                sptxt = [x.inner_text().strip() for x in sp.all()]
                for m in ["손동규", "한효임", "이미옥", "김민규", "이명진", "이루라"]:
                    t.ok(f"[발언자: {m} 의원]" in sptxt, f"[audit2026] 화면에 '[발언자: {m} 의원]' 표기")
                sbc = sp.first.evaluate("e => getComputedStyle(e).backgroundColor")
                t.ok(sbc == "rgb(238, 240, 254)", f"[audit2026] 발언자 배지 배경 인디고 소프트 #EEF0FE ({sbc})")
                t.ok(sp.first.evaluate("e => e.scrollWidth - e.clientWidth") <= 1, "[audit2026] 발언자 배지 말줄임 없음")
                t.ok(p2.locator(".tl-item .tl-text .tl-speaker").count() == exp_sp, "[audit2026] 타임라인 본문 안 발언자 배지")
                # 5분 자유발언에도 발언자 표기
                sp_speech = [x for x in sptxt if x in ["[발언자: 이미옥 의원]", "[발언자: 김민규 의원]", "[발언자: 이루라 의원]", "[발언자: 한효임 의원]", "[발언자: 손동규 의원]", "[발언자: 이명진 의원]"]]
                t.ok(len(sp_speech) >= 8, f"[audit2026] 6명 모두 발언자 배지 포함 ({len(sp_speech)})")
                p2.locator('#tab-stances').click(); p2.wait_for_selector(".stance-card"); p2.wait_for_timeout(150)
                t.ok(p2.locator(".stance-item .tl-speaker").count() >= 2, "[audit2026] 입장 정리에 발언자 표기 유지")
                p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(200)
                p2.evaluate("() => { const el = document.querySelector('.tl-item .tl-speaker'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 150); }")
                p2.wait_for_timeout(200)
                shot(p2, "local_audit_speakers_mobile.png")
            if it["id"] == "observatory":
                p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(200)
                osp = p2.locator(".tl-speaker")
                exp_osp = sum(len(re.findall(r"\[발언자: [^\]]+\]", tt["text"])) for tt in it["timeline"])
                t.ok(osp.count() == exp_osp and exp_osp >= 8, f"[observatory] 발언자 강조 배지 {osp.count()}개 (== 표기 {exp_osp}개)")
                t.ok(overflow(p2) <= 0, f"[observatory] 발언자 배지 가로 넘침 0 ({overflow(p2)})")
                shot(p2, "local_observatory_speakers_mobile.png")
            if it["id"] == "studentwelfare":
                p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(200)
                t.ok(p2.locator(".tl-speaker").count() >= 2, "[studentwelfare] 도의원 발언자 배지 표시")
                t.ok(p2.locator(".badge").count() >= 4, "[studentwelfare] 유형 배지 표시")
                shot(p2, "local_studentwelfare_timeline_mobile.png")
            if it.get("map"):
                if it["id"] != "studentwelfare":
                    p2.locator('#tab-timeline').click(); p2.wait_for_selector(".tl-item"); p2.wait_for_timeout(150)
                p2.locator(".map-card").scroll_into_view_if_needed(); p2.wait_for_timeout(250)
                shot(p2, f"local_map_{it['id']}_mobile.png")
            ctx2.close()

        # ── 5-1. one_liner 없는 현안 → summary 1줄 말줄임 폴백 ──────
        print("== 5-1. one_liner 없음 → summary 1줄 말줄임 폴백")
        ctx3 = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="light", device_scale_factor=2, service_workers="block")
        p3 = ctx3.new_page()
        noliner = json.loads(json.dumps(DATA))
        for x in noliner["issues"]:
            x.pop("one_liner", None)
        p3.route("**/data/issues.json", lambda route: route.fulfill(
            status=200, content_type="application/json; charset=utf-8", body=json.dumps(noliner, ensure_ascii=False)))
        p3.goto(BASE + "/", wait_until="networkidle")
        p3.wait_for_selector(".issue-card")
        p3.wait_for_timeout(200)
        for it in ISSUES:
            c = p3.locator(f'.issue-card[data-issue="{it["id"]}"]')
            l = c.locator(".ic-line")
            t.ok(l.inner_text().strip() == it["summary"].strip(), f"[{it['id']}] one_liner 없으면 summary 폴백")
            t.ok(l.evaluate("e => e.scrollWidth > e.clientWidth"), f"[{it['id']}] 긴 summary 는 한 줄 말줄임")
            t.ok(l.bounding_box()["height"] <= 22, f"[{it['id']}] 폴백도 한 줄")
            t.ok(c.bounding_box()["height"] <= CARD_MAX, f"[{it['id']}] 폴백 카드 높이 유지 ({round(c.bounding_box()['height'])}px)")
        t.ok(overflow(p3) <= 0, f"폴백 목록 가로 넘침 0 ({overflow(p3)})")
        p3.screenshot(path=os.path.join(PREVIEW, "local_list_fallback_mobile.png"))
        ctx3.close()

        # ── 6. 다크 모드 · 데스크톱 ─────────────────────────────
        print("== 6. 다크 모드 390×844 · 데스크톱 1280×800")
        ctxd, pd, errd = open_page(browser, 390, 844, "dark")
        t.ok(pd.locator(".issue-card").count() == len(ISSUES), "다크: 카드 3장")
        t.ok(overflow(pd) <= 0, f"다크 목록 넘침 0 ({overflow(pd)})")
        bg = pd.evaluate("() => getComputedStyle(document.body).backgroundColor")
        t.ok(bg == "rgb(16, 18, 22)", f"다크 배경 #101216 ({bg})")
        dcards = pd.locator(".issue-card")
        for i in range(dcards.count()):
            bx = dcards.nth(i).bounding_box()
            if i < 4:
                t.ok(bx and bx["y"] + bx["height"] <= 844, f"다크: 카드{i+1} 844px 첫 화면 안 (bottom={round(bx['y']+bx['height']) if bx else None})")
            else:
                t.ok(bx and 110 <= bx["height"] <= CARD_MAX, f"다크: 카드{i+1} 컴팩트 높이 ({round(bx['height']) if bx else None}px)")
            t.ok(dcards.nth(i).locator(".ic-line").evaluate("e => e.scrollWidth - e.clientWidth") <= 1, f"다크: 카드{i+1} one_liner 말줄임 없음")
        dlc = pd.locator(".ic-line").first.evaluate("e => getComputedStyle(e).color")
        t.ok(dlc == "rgb(203, 213, 225)", f"다크: one_liner 슬레이트 (#CBD5E1) ({dlc})")
        dgc = pd.locator(".ic-go").first.evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(dgc == "rgb(31, 35, 42)", f"다크: › 버튼 칩 배경 (#1F232A) ({dgc})")
        t.ok(pd.locator(".status-badge").first.evaluate("e => getComputedStyle(e).color") == "rgb(95, 208, 143)", "다크: 상태 배지 초록 (#5FD08F)")
        for dit in [x for x in ISSUES if x["status"] == "완료"]:
            ddb = pd.locator(f'.issue-card[data-issue="{dit["id"]}"] .status-badge')
            t.ok(ddb.evaluate("e => getComputedStyle(e).color") == "rgb(203, 213, 225)", f"다크: [{dit['id']}] 완료 배지 슬레이트 (#CBD5E1) ({ddb.evaluate('e => getComputedStyle(e).color')})")
            t.ok(ddb.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(42, 48, 56)", f"다크: [{dit['id']}] 완료 배지 배경 (#2A3038) ({ddb.evaluate('e => getComputedStyle(e).backgroundColor')})")
        t.ok(pd.locator(".info-card").first.locator("h2").is_visible(), "다크: 안내 카드")
        t.ok(pd.locator("#janewsBar").is_visible(), "다크: 진안신문 링크 보임")
        dnh = text_block_height(pd, "#janewsBar")
        t.ok(0 < dnh <= 22, f"다크: 진안신문 링크 1줄 ({dnh}px)")
        dbg = pd.locator("#janewsBar").evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(dbg == "rgb(25, 28, 34)", f"다크 배경 표면색 (#191C22) ({dbg})")
        dcol = pd.locator("#janewsBar b").evaluate("e => getComputedStyle(e).color")
        t.ok(dcol == "rgb(165, 180, 252)", f"다크 강조 인디고 (#A5B4FC) ({dcol})")
        shot(pd, "local_list_mobile_dark.png")
        pd.goto(BASE + "/#issue=observatory", wait_until="networkidle"); pd.wait_for_selector(".tl-item"); pd.wait_for_timeout(200)
        t.ok(overflow(pd) <= 0, f"다크 상세 넘침 0 ({overflow(pd)})")
        pd.wait_for_selector(".map-card .leaflet-container", timeout=10000); pd.wait_for_timeout(200)
        t.ok(pd.locator(".map-card .leaflet-container").is_visible(), "다크: 지도 렌더")
        t.ok(pd.locator(".map-badge").evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(20, 38, 27)", "다크: 확정 부지 배지 배경 (#14261B)")
        pd.locator(".map-card").scroll_into_view_if_needed(); pd.wait_for_timeout(200)
        shot(pd, "local_map_observatory_dark.png")
        shot(pd, "local_detail_mobile_dark.png")
        t.ok(not errd, f"다크 콘솔 오류 0 ({errd[:2]})")
        ctxd.close()

        ctxw, pw_, errw = open_page(browser, 1280, 800, "light")
        t.ok(pw_.locator(".issue-card").count() == len(ISSUES), "데스크톱: 카드 3장")
        t.ok(pw_.locator("#janewsBar").is_visible(), "데스크톱: 진안신문 링크 보임")
        wnh = text_block_height(pw_, "#janewsBar")
        t.ok(0 < wnh <= 24, f"데스크톱: 진안신문 링크 1줄 ({wnh}px)")
        t.ok(pw_.locator("#janewsBar").get_attribute("href") == "https://www.janews.co.kr/", "데스크톱: href")
        wbb = pw_.locator("#janewsBar").bounding_box()
        t.ok(wbb and abs((wbb["x"] + wbb["width"] / 2) - 640) < 1, "데스크톱: 가로 가운데 정렬")
        t.ok(overflow(pw_) <= 0, f"데스크톱 목록 넘침 0 ({overflow(pw_)})")
        wcards = pw_.locator(".issue-card")
        for i in range(wcards.count()):
            t.ok(wcards.nth(i).bounding_box()["height"] <= CARD_MAX, f"데스크톱: 카드{i+1} 컴팩트 높이 ({round(wcards.nth(i).bounding_box()['height'])}px)")
            t.ok(wcards.nth(i).locator(".ic-line").evaluate("e => e.scrollWidth - e.clientWidth") <= 1, f"데스크톱: 카드{i+1} one_liner 말줄임 없음")
        shot(pw_, "local_list_desktop.png")
        pw_.goto(BASE + "/#issue=observatory", wait_until="networkidle"); pw_.wait_for_selector(".tl-item"); pw_.wait_for_timeout(200)
        shot(pw_, "local_detail_desktop.png")
        pw_.locator('#tab-stances').click(); pw_.wait_for_selector(".stance-card"); pw_.wait_for_timeout(200)
        t.ok(overflow(pw_) <= 0, f"데스크톱 입장 넘침 0 ({overflow(pw_)})")
        cols = pw_.evaluate("() => getComputedStyle(document.querySelector('.stances')).gridTemplateColumns.split(' ').length")
        t.ok(cols == 3, f"데스크톱 입장 카드 3열 ({cols})")
        shot(pw_, "local_detail_stances_desktop.png")
        t.ok(not errw, f"데스크톱 콘솔 오류 0 ({errw[:2]})")
        ctxw.close()
        ctx.close()

        # ── 7. 홈 화면에 추가 ───────────────────────────────────
        print("== 7. 홈 화면에 추가 (배너 · 시트 · beforeinstallprompt · standalone)")
        # 7-1 기본(안드로이드/데스크톱처럼 프롬프트 없는 상태) → 버튼 누르면 안내 시트
        ctx, page, errors = open_page(browser, 390, 844, "light")
        t.ok(page.locator("#installBar").is_visible(), "설치 배너 보임")
        t.ok("홈 화면에 추가" in page.locator("#installAppBtn").inner_text(), "버튼 라벨")
        b = page.locator("#installBar").bounding_box()
        t.ok(b and b["y"] + b["height"] <= 844 + 1, "배너가 화면 안(하단)")
        t.ok(page.evaluate("() => document.body.classList.contains('has-install-bar')"), "본문 아래 여백 확보")
        shot(page, "local_install_bar.png")
        page.locator("#installAppBtn").click()
        page.wait_for_selector("#installSheet:not([hidden])")
        t.ok(page.locator("#installSheet").is_visible(), "프롬프트 없으면 안내 시트 열림")
        t.ok(page.locator("#installSheet .is-steps li").count() == 2, "2단계 안내")
        stxt = page.locator("#installSheet").inner_text()
        t.ok("공유" in stxt and "홈 화면에 추가" in stxt, "공유 → 홈 화면에 추가 안내")
        t.ok(overflow(page) <= 0, f"설치 시트 넘침 0 ({overflow(page)})")
        shot(page, "local_install_sheet.png")
        page.locator("#installSheetClose").click()
        page.wait_for_timeout(120)
        t.ok(page.locator("#installSheet").is_hidden(), "확인했어요 → 시트 닫힘")
        # Escape · 바깥 클릭
        page.locator("#installAppBtn").click(); page.wait_for_timeout(80)
        page.keyboard.press("Escape"); page.wait_for_timeout(80)
        t.ok(page.locator("#installSheet").is_hidden(), "Escape → 시트 닫힘")
        page.locator("#installAppBtn").click(); page.wait_for_timeout(80)
        page.locator(".install-sheet-backdrop").click(position={"x": 20, "y": 20}); page.wait_for_timeout(80)
        t.ok(page.locator("#installSheet").is_hidden(), "바깥 딤 → 시트 닫힘")
        # 닫기 → 다시 안 뜸(저장)
        page.locator("#installBarClose").click(); page.wait_for_timeout(120)
        t.ok(page.locator("#installBar").is_hidden(), "✕ → 배너 숨김")
        t.ok(not page.evaluate("() => document.body.classList.contains('has-install-bar')"), "숨김 시 본문 여백 해제")
        page.reload(wait_until="networkidle"); page.wait_for_selector(".issue-card"); page.wait_for_timeout(200)
        t.ok(page.locator("#installBar").is_hidden(), "새로고침 후에도 닫힘 유지")
        t.ok(page.locator("#footerInstallBtn").is_visible(), "푸터의 홈 화면에 추가 버튼은 남음")
        page.locator("#footerInstallBtn").click(); page.wait_for_timeout(100)
        t.ok(page.locator("#installSheet").is_visible(), "푸터 버튼 → 안내 시트")
        page.keyboard.press("Escape")
        ctx.close()

        # 7-2 beforeinstallprompt → 클릭 1번으로 OS 설치 프롬프트
        init_prompt = """
        window.__promptCalled = 0; window.__prevented = false;
        window.addEventListener('DOMContentLoaded', function(){});
        """
        ctx, page, errors = open_page(browser, 390, 844, "light", init=init_prompt)
        page.evaluate("""() => {
            const e = new Event('beforeinstallprompt', { cancelable: true });
            e.prompt = function(){ window.__promptCalled++; return Promise.resolve(); };
            e.userChoice = Promise.resolve({ outcome: 'accepted' });
            window.dispatchEvent(e);
        }""")
        page.locator("#installAppBtn").click()
        page.wait_for_timeout(120)
        t.ok(page.evaluate("() => window.__promptCalled") == 1, "beforeinstallprompt → prompt() 1회 호출")
        t.ok(page.locator("#installSheet").is_hidden(), "프롬프트 있을 때는 시트 대신 OS 설치 창")
        ctx.close()

        # 7-3 iPhone Safari UA → 사파리 2단계 문구
        IOS_SAFARI = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_SAFARI)
        page.locator("#installAppBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installSheet").inner_text()
        t.ok("아이폰 사파리" in st and "화면 아래" in st and "📤" in st, "iPhone Safari: 화면 아래 📤 공유 안내")
        t.ok("메뉴에서" in st and "홈 화면에 추가" in st, "iPhone Safari: 2단계 메뉴 안내")
        t.ok("오른쪽 위" not in st, "iPhone Safari: 크롬용 안내 없음")
        ctx.close()

        # 7-4 iPhone Chrome(CriOS) UA → 크롬 2단계 문구
        IOS_CHROME = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/125.0.6422.80 Mobile/15E148 Safari/604.1"
        ctx, page, errors = open_page(browser, 390, 844, "light", ua=IOS_CHROME)
        page.locator("#installAppBtn").click(); page.wait_for_timeout(100)
        st = page.locator("#installSheet").inner_text()
        t.ok("아이폰 크롬" in st and "오른쪽 위" in st and "공유" in st, "iPhone Chrome: 주소창 옆 공유 안내")
        t.ok("아래로 내려" in st, "iPhone Chrome: 메뉴 아래로 안내")
        ctx.close()

        # 7-5 standalone(홈 화면 앱으로 실행) → 배너·푸터 버튼 자동 숨김
        init_standalone = """
        (function(){
          const orig = window.matchMedia ? window.matchMedia.bind(window) : null;
          window.matchMedia = function(q){
            if (q && q.indexOf('display-mode: standalone') >= 0) return { matches: true, media: q, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){} };
            return orig ? orig(q) : { matches: false, media: q, addListener(){}, removeListener(){}, addEventListener(){}, removeEventListener(){} };
          };
        })();
        """
        ctx, page, errors = open_page(browser, 390, 844, "light", init=init_standalone)
        t.ok(page.locator("#installBar").is_hidden(), "standalone: 설치 배너 숨김")
        t.ok(page.locator("#footerInstallBtn").is_hidden(), "standalone: 푸터 설치 버튼 숨김")
        ctx.close()

        # ── 8. PWA ────────────────────────────────────────────
        print("== 8. PWA (manifest · 아이콘 · 서비스워커)")
        ctx, page, errors = open_page(browser, 390, 844, "light", sw=True)
        for pth in ["/manifest.json", "/icon-192.png", "/icon-512.png", "/icon-maskable-512.png", "/apple-touch-icon.png", "/favicon-32.png", "/sw.js"]:
            r = page.request.get(BASE + pth)
            t.ok(r.status == 200, f"{pth} 200 ({r.status})")
        mf = page.request.get(BASE + "/manifest.json").json()
        t.ok(mf["name"] == "진안 현안 따라가기" and mf["display"] == "standalone", "manifest 이름·standalone")
        t.ok(len(mf["icons"]) == 3, "manifest 아이콘 3종(any 2 + maskable)")
        swtxt = page.request.get(BASE + "/sw.js").text()
        t.ok("jinan-issue-v14" in swtxt and "jinan-issue-v13" not in swtxt, "서비스워커 캐시 버전 v14 (v13 문자열 없음)")
        page.wait_for_timeout(1200)
        sw_state = page.evaluate("""async () => {
            const reg = await navigator.serviceWorker.getRegistration();
            return reg ? { active: !!(reg.active), scope: reg.scope } : null;
        }""")
        t.ok(sw_state and sw_state["active"], f"서비스워커 활성 ({sw_state})")
        t.ok(not errors, f"PWA 콘솔 오류 0 ({errors[:2]})")
        ctx.close()

        browser.close()
    srv.shutdown()

    print(f"\n결과: {t.passed} PASS / {t.failed} FAIL")
    if t.failed:
        for f in t.fails:
            print(" -", f)
    with open(os.path.join(ROOT, "test", "local_run.log"), "w", encoding="utf-8") as fh:
        fh.write(f"{t.passed} PASS / {t.failed} FAIL\n")
        for f in t.fails:
            fh.write("FAIL: " + f + "\n")
    return 0 if t.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
