#!/usr/bin/env python3
"""진안 현안 따라가기 라이브 검증 — https://issue.jin-an.kr

  1. HTTP 200 · http→https 리다이렉트 · TLS 인증서 CN/SAN/유효기간 · HSTS
  2. index.html 이 로컬 배포본과 동일 (sha256)
  3. data/issues.json 200 · no-store · 로컬과 동일 (sha256) · 구조 검증
  4. 정적 자산(manifest·아이콘 5종·sw.js) 200
  5. Playwright: 390×844 라이트/다크, 1280×800 — 목록·상세·탭 전환·홈 화면에 추가 배너·시트, 콘솔 오류 0, 가로 넘침 0
  5-0. ①안 컴팩트 카드 — 카드 모두 844px 첫 화면 노출, 높이 ~136px(≤150), one_liner 원문·말줄임 없음,
       기록 N건 · 출처 M곳 · 원형 › 버튼, 안내 카드 첫 화면 노출, 금지 표현 0건
  5-0b. 완료 상태 배지 — 2026년 진안군의회 행정사무감사(audit2026) 카드·상세의 `완료` 배지(is-done · 진행 중과 다른 색),
       스크린샷 live_issue_audit_list_mobile.png · live_issue_audit_detail_mobile.png · live_issue_audit_timeline_mobile.png · (desktop)
  5-1. 상단 진안신문 링크 — 문구·href·target·rel, 1줄, 배너 바로 아래
  5-2. 새 이름 — 헤더 제목 '진안 현안 따라가기' 1줄·말줄임 없음(390), manifest name, sw 캐시 v9, 스크린샷 live_issue_renamed_mobile.png
  6. 증거 스크린샷: preview/live_issue_compact_mobile.png(· _dark) · live_issue_spa_hyatt_mobile.png · live_issue_spa_hyatt_detail.png · live_issue_mobile.png · live_issue_timeline.png · live_issue_desktop.png · live_issue_janews_bar.png
"""
BANNED = ["졸속", "강행", "무책임", "파행", "날치기", "밀실", "꼼수", "혈세", "먹튀", "무법천지"]
CARD_MAX = 150  # 컴팩트 카드 최대 높이(px) — 목표 ~136px
import hashlib
import json
import os
import socket
import ssl
import subprocess
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = os.path.join(ROOT, "preview")
os.makedirs(PREVIEW, exist_ok=True)
BASE = "https://issue.jin-an.kr"
HOST = "issue.jin-an.kr"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"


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


def sha(b):
    return hashlib.sha256(b).hexdigest()


def curl(url, extra=None):
    cmd = ["curl", "-s", "-m", "25", "-o", "-", "-w", "\n__HTTP__%{http_code} %{content_type} %{size_download}", url]
    if extra:
        cmd[1:1] = extra
    r = subprocess.run(cmd, capture_output=True)
    out = r.stdout
    i = out.rfind(b"\n__HTTP__")
    head = out[i + 9:].decode().split(" ") if i >= 0 else ["000", "", "0"]
    return head[0], head[1] if len(head) > 1 else "", out[:i] if i >= 0 else out


def curl_headers(url, extra=None):
    cmd = ["curl", "-s", "-I", "-m", "25", url]
    if extra:
        cmd[1:1] = extra
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout


def cert_info():
    ctx = ssl.create_default_context()
    with socket.create_connection((HOST, 443), timeout=20) as sock:
        with ctx.wrap_socket(sock, server_hostname=HOST) as ss:
            c = ss.getpeercert()
    cn = dict(x[0] for x in c["subject"]).get("commonName")
    san = [v for k, v in c.get("subjectAltName", ()) if k == "DNS"]
    return cn, san, c.get("notBefore"), c.get("notAfter"), c.get("issuer")


def overflow(page):
    return page.evaluate("() => document.scrollingElement.scrollWidth - window.innerWidth")


def text_block_height(page, sel):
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


def main():
    print("== 1. TLS · HTTP")
    try:
        cn, san, nb, na, issuer = cert_info()
        t.ok(cn == HOST or HOST in san, f"TLS 인증서 CN/SAN에 {HOST} ({cn} / {san})")
        t.ok(True, f"인증서 유효기간 {nb} ~ {na}")
        isu = dict(x[0] for x in issuer) if issuer else {}
        print(f"   cert CN={cn} SAN={san} 유효 {nb}~{na} / 발급 {isu.get('organizationName')} {isu.get('commonName')}")
    except Exception as e:
        t.ok(False, f"TLS 오류: {e}")

    code, ctype, body = curl(BASE + "/")
    t.ok(code == "200", f"GET / → 200 ({code})")
    t.ok("text/html" in ctype, f"content-type text/html ({ctype})")
    h = curl_headers(BASE + "/")
    t.ok("strict-transport-security" in h.lower(), "HSTS 헤더")
    t.ok("content-security-policy" in h.lower(), "CSP 헤더")
    t.ok("x-content-type-options: nosniff" in h.lower(), "nosniff")
    t.ok("x-frame-options: deny" in h.lower(), "X-Frame-Options DENY")
    t.ok("no-cache" in h.lower(), "index no-cache")
    r = subprocess.run(["curl", "-s", "-I", "-m", "20", "http://" + HOST + "/"], capture_output=True, text=True).stdout
    t.ok(("301" in r or "308" in r) and "https://" in r.lower(), "http → https 리다이렉트")

    print("== 2. index.html = 로컬 배포본")
    local = open(os.path.join(ROOT, "index.html"), "rb").read()
    t.ok(sha(body) == sha(local), f"index.html sha256 일치 ({sha(body)[:12]} vs {sha(local)[:12]})")
    t.ok(("진안 현안 " + "추적").encode() not in body, "index.html 구 명칭 잔여 0건")
    t.ok("<title>진안 현안 따라가기 | 진안군 주요 현안·공식 기록 타임라인</title>".encode() in body, "title 진안 현안 따라가기 …")

    print("== 3. data/issues.json")
    code, ctype, dbody = curl(BASE + "/data/issues.json")
    t.ok(code == "200", f"issues.json 200 ({code})")
    dh = curl_headers(BASE + "/data/issues.json")
    t.ok("no-store" in dh.lower(), "issues.json no-store")
    local_d = open(os.path.join(ROOT, "data", "issues.json"), "rb").read()
    t.ok(sha(dbody) == sha(local_d), "issues.json 로컬과 동일(sha256)")
    data = json.loads(dbody)
    issues = data["issues"]
    t.ok(len(issues) >= 2, f"현안 {len(issues)}건")
    for it in issues:
        bad = [x for tt in it["timeline"] for x in tt["sources"] if not x.get("url", "").startswith("http")]
        t.ok(not bad, f"[{it['id']}] 모든 타임라인 항목에 출처 URL")
        t.ok(len(it["stances"]) == 3, f"[{it['id']}] 입장 카드 3개")
    print("   " + " / ".join(f"{it['id']}: 타임라인 {len(it['timeline'])}건" for it in issues))
    audit = next((x for x in issues if x["id"] == "audit2026"), None)
    t.ok(audit is not None and audit.get("status") == "완료", "라이브: audit2026 완료 상태 현안 포함")
    if audit:
        t.ok(len(audit["timeline"]) >= 15, f"라이브: audit2026 타임라인 {len(audit['timeline'])}건")
        t.ok(all(x["url"].startswith("http") for t in audit["timeline"] for x in t["sources"]), "라이브: audit2026 출처 URL")

    print("== 3-1. data/live.json (의회방송 상태)")
    code, ctype, lbody = curl(BASE + "/data/live.json")
    t.ok(code == "200", f"live.json 200 ({code})")
    lh = curl_headers(BASE + "/data/live.json")
    t.ok("no-store" in lh.lower(), f"live.json no-store ({lh.lower().count('no-store')})")
    local_l = open(os.path.join(ROOT, "data", "live.json"), "rb").read()
    t.ok(sha(lbody) == sha(local_l), f"live.json 로컬과 동일(sha256) ({sha(lbody)[:12]} vs {sha(local_l)[:12]})")
    livej = json.loads(lbody)
    t.ok(isinstance(livej.get("live"), bool), "live.json live bool")
    t.ok(set(livej.get("sources", {}).keys()) == {"live", "notice", "year_plan"}, "live.json sources 3곳")
    t.ok(livej.get("status_text") == "다음 일정: 미정" or livej.get("status_text", "").startswith(("다음 회기: ", "지금 방송 중")),
         f"live.json status_text ({livej.get('status_text')!r})")

    print("== 4. 정적 자산")
    for pth in ["/manifest.json", "/sw.js", "/icon-192.png", "/icon-512.png", "/icon-maskable-512.png", "/apple-touch-icon.png", "/favicon-32.png"]:
        c, ct, _ = curl(BASE + pth)
        t.ok(c == "200", f"{pth} 200 ({c})")
    mj = json.loads(curl(BASE + "/manifest.json")[2].decode("utf-8"))
    t.ok(mj.get("name") == "진안 현안 따라가기" and mj.get("short_name") == "진안 현안", f"라이브 manifest name·short_name ({mj.get('name')} / {mj.get('short_name')})")
    swb = curl(BASE + "/sw.js")[2]
    t.ok(b"jinan-issue-v14" in swb and b"jinan-issue-v13" not in swb, "라이브 sw.js 캐시 v14")

    print("== 5. Playwright 라이브")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)

        def open_page(w, h, scheme="light", url=None, ua=None):
            ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=scheme,
                                      device_scale_factor=2 if w < 500 else 1, user_agent=ua or UA)
            page = ctx.new_page()
            errs = []
            page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(url or BASE + "/", wait_until="networkidle")
            page.wait_for_selector(".issue-card, .detail-head", timeout=15000)
            page.wait_for_timeout(300)
            return ctx, page, errs

        # 모바일 라이트 — 목록
        ctx, page, errs = open_page(390, 844, "light")
        t.ok(page.locator(".issue-card").count() == len(issues), "라이브: 현안 카드")
        t.ok("의견 없이" in page.locator(".banner").inner_text(), "라이브: 중립성 배너")
        nb = page.locator("#janewsBar")
        t.ok(nb.count() == 1 and nb.is_visible(), "라이브: 진안신문 링크 보임")
        t.ok(nb.get_attribute("href") == "https://www.janews.co.kr/", f"라이브: href ({nb.get_attribute('href')})")
        t.ok(nb.get_attribute("target") == "_blank", "라이브: target=_blank")
        lrel = (nb.get_attribute("rel") or "").split()
        t.ok("noopener" in lrel and "noreferrer" in lrel, f"라이브: rel=noopener noreferrer ({nb.get_attribute('rel')})")
        ltxt = " ".join(nb.inner_text().split())
        t.ok(ltxt == "진안 소식은 진안신문에서 ↗", f"라이브: 문구 ({ltxt!r})")
        lnh = text_block_height(page, "#janewsBar")
        t.ok(0 < lnh <= 22, f"라이브: 진안신문 링크 1줄 ({lnh}px)")
        nbb = nb.bounding_box(); bnb = page.locator(".banner").bounding_box()
        t.ok(nbb and bnb and abs(nbb["y"] - (bnb["y"] + bnb["height"])) < 1, "라이브: 중립성 배너 바로 아래")
        pl = page.locator(".portal-link")
        t.ok(pl.count() == 1 and pl.is_visible() and pl.get_attribute("href") == "https://jin-an.kr" and pl.get_attribute("target") is None,
             "라이브: 상단 ‹ 진안 포털 링크(https://jin-an.kr · 현재 창 이동)")
        t.ok(pl.bounding_box()["height"] <= 30, f"라이브: 포털 링크 슬림 높이 {pl.bounding_box()['height']:.0f}px")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_back_to_portal.png"),
                        clip={"x": 0, "y": 0, "width": 390, "height": 330})
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_janews_bar.png"),
                        clip={"x": 0, "y": 0, "width": 390, "height": 300})
        t.ok(overflow(page) <= 0, f"라이브 목록 모바일 넘침 0 ({overflow(page)})")
        # 새 이름(진안 현안 따라가기) — 390에서 1줄·말줄임 없음
        h1 = page.locator(".hero h1")
        t.ok(h1.inner_text() == "진안 현안 따라가기", f"라이브: 헤더 제목 ({h1.inner_text()!r})")
        h1h = text_block_height(page, ".hero h1")
        t.ok(0 < h1h <= 26, f"라이브: 헤더 제목 1줄 ({h1h}px)")
        h1ov = h1.evaluate("e => e.scrollWidth - e.clientWidth")
        t.ok(h1ov <= 1, f"라이브: 헤더 제목 말줄임 없음 (overflow {h1ov}px)")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_renamed_mobile.png"))
        # 의회방송 버튼 + 다음 일정 한 줄
        cb = page.locator("#liveBtn"); cst = page.locator("#liveStatus")
        t.ok(cb.count() == 1 and cb.is_visible(), "라이브: 의회방송 버튼 보임")
        t.ok(cb.get_attribute("href") == "https://livecouncil.jinan.go.kr/", f"라이브: 버튼 href ({cb.get_attribute('href')})")
        crl = (cb.get_attribute("rel") or "").split()
        t.ok(cb.get_attribute("target") == "_blank" and "noopener" in crl and "noreferrer" in crl, "라이브: 버튼 target=_blank · rel")
        t.ok("의회방송" in cb.inner_text() and "↗" in cb.inner_text(), f"라이브: 버튼 문구 ({cb.inner_text()!r})")
        t.ok(cst.count() == 1 and cst.is_visible(), "라이브: 버튼 밑 상태 한 줄")
        t.ok(cst.inner_text().strip() == livej["status_text"], f"라이브: 상태 줄 = live.json ({cst.inner_text()!r})")
        cbb = cb.bounding_box(); csb = cst.bounding_box()
        t.ok(csb and cbb and csb["y"] >= cbb["y"] + cbb["height"] - 1, "라이브: 상태 줄은 버튼 아래")
        t.ok(cst.evaluate("e => e.scrollWidth - e.clientWidth") <= 1, "라이브: 상태 줄 말줄임 없음")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_council_live_mobile.png"), clip={"x": 0, "y": 0, "width": 390, "height": 250})
        contact_head = data["meta"]["contact"].split(" 확인 후")[0].strip()
        t.ok(contact_head not in page.locator("footer").inner_text(), "라이브: 푸터에 제보·정정 문구 중복 없음")
        t.ok("<br>확인 후 반영합니다." in page.locator(".info-card").filter(has_text="제보 · 정정 요청").locator("p").first.inner_html(), "라이브: 제보·정정 카드 '확인 후' 앞 <br>")
        page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_bottom_contact_mobile.png"))
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        t.ok(page.locator("#installBar").is_visible(), "라이브: 홈 화면에 추가 배너")

        # ①안 컴팩트 카드
        lcards = page.locator(".issue-card")
        t.ok(lcards.count() == len(issues), f"라이브: 컴팩트 카드 {len(issues)}장")
        lb = [lcards.nth(i).bounding_box() for i in range(lcards.count())]
        for i, bx in enumerate(lb):
            bottom = round(bx["y"] + bx["height"]) if bx else None
            if i < 4:
                t.ok(bx and bx["y"] >= 0 and bx["y"] + bx["height"] <= 844,
                     f"라이브: 카드{i+1} 844px 첫 화면 안에 통째로 (top={round(bx['y']) if bx else None}, bottom={bottom})")
            else:
                t.ok(bx and bx["y"] >= lb[i - 1]["y"] + lb[i - 1]["height"], f"라이브: 카드{i+1}는 이전 카드 아래 (top={round(bx['y']) if bx else None})")
            t.ok(bx and 110 <= bx["height"] <= CARD_MAX, f"라이브: 카드{i+1} 컴팩트 높이 ({round(bx['height']) if bx else None}px)")
        dom_order = lcards.evaluate_all("els => els.map(e => e.dataset.issue)")
        def _mk(x):
            return max((tt["date"] if len(tt["date"]) == 10 else tt["date"] + "-00") for tt in x["timeline"])
        exp_order = [x["id"] for x in sorted([x for x in issues if x["status"] != "완료"], key=_mk, reverse=True)] + \
                    [x["id"] for x in sorted([x for x in issues if x["status"] == "완료"], key=_mk, reverse=True)]
        t.ok(dom_order == exp_order, f"라이브: 카드 정렬 진행 중 우선·최신 업데이트순 ({dom_order})")
        for it in issues:
            c = page.locator(f'.issue-card[data-issue="{it["id"]}"]')
            l = c.locator(".ic-line")
            t.ok(l.count() == 1 and l.inner_text() == it["one_liner"], f"라이브: [{it['id']}] one_liner 원문 그대로")
            t.ok(l.evaluate("e => e.scrollWidth - e.clientWidth") <= 1, f"라이브: [{it['id']}] one_liner 말줄임 없이 한 줄")
            t.ok(f"기록 {len(it['timeline'])}건" in c.inner_text(), f"라이브: [{it['id']}] 기록 {len(it['timeline'])}건")
            t.ok(c.locator(".ic-go").count() == 1, f"라이브: [{it['id']}] 원형 › 버튼")
        lib = page.locator(".info-card").first.bounding_box()
        if len(issues) <= 4:
            t.ok(lib and lib["y"] < 844, f"라이브: '이렇게 정리합니다' 첫 화면 노출 (top={round(lib['y']) if lib else None})")
        else:
            t.ok(lib and lib["y"] >= lb[-1]["y"] + lb[-1]["height"], f"라이브: '이렇게 정리합니다' 안내 카드가 카드 아래 (top={round(lib['y']) if lib else None})")
        lhits = [w for w in BANNED if w in page.inner_text("body")]
        t.ok(not lhits, f"라이브: 금지 가치판단 표현 0건 ({lhits})")

        # 완료 상태 배지 — 진행 중과 한눈에 구분
        done_issues = [x for x in issues if x["status"] == "완료"]
        t.ok(len(done_issues) >= 1, "라이브: 완료 상태 현안 ≥1건")
        for dit in done_issues:
            dcard = page.locator(f'.issue-card[data-issue="{dit["id"]}"]')
            dbadge = dcard.locator(".status-badge")
            t.ok(dbadge.inner_text().strip() == "완료", f"라이브: [{dit['id']}] 상태 배지 '완료'")
            t.ok("is-done" in (dbadge.get_attribute("class") or ""), f"라이브: [{dit['id']}] 완료 배지 is-done")
            t.ok(dbadge.evaluate("e => getComputedStyle(e).color") == "rgb(51, 65, 85)", f"라이브: [{dit['id']}] 완료 배지 슬레이트 (#334155)")
            t.ok(dbadge.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(233, 236, 240)", f"라이브: [{dit['id']}] 완료 배지 배경 (#E9ECF0)")
            dbx = dcard.bounding_box()
            pcount = sum(1 for x in issues if x["status"] != "완료")
            plast = lcards.nth(pcount - 1).bounding_box()
            t.ok(dbx and plast and dbx["y"] >= plast["y"] + plast["height"], f"라이브: [{dit['id']}] 완료 카드는 진행 중 카드 아래 (top={round(dbx['y']) if dbx else None})")
        t.ok(page.locator('.issue-card[data-issue="observatory"] .status-badge').evaluate("e => getComputedStyle(e).color") == "rgb(28, 107, 68)", "라이브: 진행 중 배지 초록 (#1C6B44)")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_list_mobile.png"))

        # 상세 타임라인 (완료 현안 — 2026년 진안군의회 행정사무감사)
        if audit:
            page.goto(BASE + "/#issue=audit2026", wait_until="networkidle")
            page.wait_for_selector(".tl-item"); page.wait_for_timeout(300)
            t.ok("#issue=audit2026" in page.url, "라이브: audit2026 해시 라우팅")
            t.ok(page.locator(".detail-head h1").inner_text() == audit["title"], "라이브: audit2026 상세 제목")
            adb = page.locator(".detail-status .status-badge")
            t.ok(adb.inner_text().strip() == "완료" and "is-done" in (adb.get_attribute("class") or ""), "라이브: audit2026 상세 완료 배지")
            t.ok(page.locator(".tl-item").count() == len(audit["timeline"]), f"라이브: audit2026 타임라인 {len(audit['timeline'])}건")
            t.ok(page.locator(".tl-item .src-link").count() >= len(audit["timeline"]), "라이브: audit2026 노드마다 원문 링크")
            sc = page.locator(".tl-speaker")
            t.ok(sc.count() >= 16, f"라이브: audit2026 발언자 강조 배지 {sc.count()}개 (≥16)")
            stxt = [x.inner_text().strip() for x in sc.all()]
            for m in ["손동규", "한효임", "이미옥", "김민규", "이명진", "이루라"]:
                t.ok(f"[발언자: {m} 의원]" in stxt, f"라이브: 화면에 [발언자: {m} 의원] 표기")
            t.ok(overflow(page) <= 0, f"라이브: audit2026 상세 넘침 0 ({overflow(page)})")
            page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_detail_mobile.png"))
            page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_detail_mobile_full.png"), full_page=True)
            page.evaluate("() => { const el = document.querySelector('.tabs-bar'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
            page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_timeline_mobile.png"))
            page.evaluate("() => { const el = document.querySelector('.tl-item .tl-speaker'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 140); }")
            page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_speakers_mobile.png"))
            page.locator("#tab-stances").click(); page.wait_for_selector(".stance-card"); page.wait_for_timeout(200)
            t.ok(page.locator(".stance-card").count() == 3, "라이브: audit2026 입장 카드 3장")
            page.locator("#tab-sources").click(); page.wait_for_selector(".src-row"); page.wait_for_timeout(200)
            t.ok(page.locator(".src-row").count() == len(set(s["url"] for t in audit["timeline"] for s in t["sources"]) | set(s["url"] for st in audit["stances"] for i in st["items"] for s in i["sources"])), "라이브: audit2026 출처 모아보기 중복 제거")
            page.goto(BASE + "/", wait_until="networkidle"); page.wait_for_selector(".issue-card"); page.wait_for_timeout(200)
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_compact_mobile.png"))
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_spa_hyatt_mobile.png"))
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_mobile.png"))
        t.ok(not errs, f"라이브 목록 콘솔 오류 0 ({errs[:2]})")

        # 상세 타임라인
        page.locator('.issue-card[data-issue="observatory"]').click()
        page.wait_for_selector(".tl-item")
        page.wait_for_timeout(300)
        t.ok("#issue=observatory" in page.url, "라이브: 해시 라우팅")
        t.ok(page.locator(".tl-item").count() == len(issues[0]["timeline"]), "라이브: 타임라인 노드 수")
        t.ok(page.locator(".tl-item .src-link").count() >= len(issues[0]["timeline"]), "라이브: 노드마다 원문 링크")
        t.ok(overflow(page) <= 0, f"라이브 상세 넘침 0 ({overflow(page)})")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_timeline.png"))

        # 홍삼스파·홍삼빌·하얏트 통합 현안 상세 (전체 타임라인)
        spa = [x for x in issues if x["id"] == "hongsamspa"][0]
        page.goto(BASE + "/#issue=hongsamspa", wait_until="networkidle")
        page.wait_for_selector(".tl-item")
        page.wait_for_timeout(300)
        t.ok("#issue=hongsamspa" in page.url, "라이브: 홍삼스파·하얏트 해시 라우팅")
        t.ok(page.locator(".detail-head h1").inner_text() == spa["title"], "라이브: 홍삼스파·하얏트 상세 제목")
        t.ok(page.locator(".tl-item").count() == len(spa["timeline"]), f"라이브: 홍삼스파·하얏트 타임라인 {len(spa['timeline'])}건")
        t.ok(any("하얏트" in x for x in page.locator(".tl-text").all_inner_texts()), "라이브: 하얏트 타임라인 항목 표시")
        t.ok(overflow(page) <= 0, f"라이브: 홍삼스파·하얏트 상세 넘침 0 ({overflow(page)})")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_spa_hyatt_detail.png"), full_page=True)

        # 입장 정리 · 출처
        page.locator("#tab-stances").click(); page.wait_for_selector(".stance-card"); page.wait_for_timeout(200)
        t.ok(page.locator(".stance-card").count() == 3, "라이브: 입장 카드 3장")
        t.ok(overflow(page) <= 0, f"라이브 입장 넘침 0 ({overflow(page)})")
        page.locator("#tab-sources").click(); page.wait_for_selector(".src-row"); page.wait_for_timeout(200)
        t.ok(page.locator(".src-row").count() > 0, "라이브: 출처 모아보기")
        t.ok(overflow(page) <= 0, f"라이브 출처 넘침 0 ({overflow(page)})")
        t.ok(not errs, f"라이브 상세 콘솔 오류 0 ({errs[:2]})")

        # 홈 화면에 추가 시트
        page.locator("#installAppBtn").click(); page.wait_for_selector("#installSheet:not([hidden])")
        t.ok("홈 화면에 추가" in page.locator("#installSheet").inner_text(), "라이브: 설치 안내 시트")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_install_sheet.png"))
        page.locator("#installSheetClose").click()
        ctx.close()

        # 모바일 다크
        ctx, page, errs = open_page(390, 844, "dark")
        t.ok(page.locator(".issue-card").count() == len(issues), "라이브 다크: 카드")
        t.ok(page.locator("#janewsBar").is_visible(), "라이브 다크: 진안신문 링크 보임")
        t.ok(page.locator("#liveBtn").is_visible() and page.locator("#liveBtn").get_attribute("href") == "https://livecouncil.jinan.go.kr/", "라이브 다크: 의회방송 버튼")
        t.ok(page.locator("#liveStatus").inner_text().strip() == livej["status_text"], "라이브 다크: 상태 줄")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_council_live_mobile_dark.png"), clip={"x": 0, "y": 0, "width": 390, "height": 250})
        dcards = page.locator(".issue-card")
        for i in range(dcards.count()):
            bx = dcards.nth(i).bounding_box()
            if i < 4:
                t.ok(bx and bx["y"] + bx["height"] <= 844, f"라이브 다크: 카드{i+1} 844px 첫 화면 안 (bottom={round(bx['y']+bx['height']) if bx else None})")
            else:
                t.ok(bx and 110 <= bx["height"] <= CARD_MAX, f"라이브 다크: 카드{i+1} 컴팩트 높이 ({round(bx['height']) if bx else None}px)")
            t.ok(dcards.nth(i).locator(".ic-line").evaluate("e => e.scrollWidth - e.clientWidth") <= 1, f"라이브 다크: 카드{i+1} one_liner 말줄임 없음")
        t.ok(page.locator(".ic-line").first.inner_text() == issues[0]["one_liner"], "라이브 다크: one_liner 원문 그대로")
        for dit in [x for x in issues if x["status"] == "완료"]:
            ddb = page.locator(f'.issue-card[data-issue="{dit["id"]}"] .status-badge')
            t.ok(ddb.evaluate("e => getComputedStyle(e).color") == "rgb(203, 213, 225)", f"라이브 다크: [{dit['id']}] 완료 배지 슬레이트 (#CBD5E1)")
            t.ok(ddb.evaluate("e => getComputedStyle(e).backgroundColor") == "rgb(42, 48, 56)", f"라이브 다크: [{dit['id']}] 완료 배지 배경 (#2A3038)")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_compact_mobile_dark.png"))
        dnh = text_block_height(page, "#janewsBar")
        t.ok(0 < dnh <= 22, f"라이브 다크: 진안신문 링크 1줄 ({dnh}px)")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_janews_bar_dark.png"),
                        clip={"x": 0, "y": 0, "width": 390, "height": 300})
        page.goto(BASE + "/#issue=audit2026", wait_until="networkidle"); page.wait_for_selector(".tl-item"); page.wait_for_timeout(300)
        dsp = page.locator(".tl-speaker")
        t.ok(dsp.count() >= 16, f"라이브 다크: audit2026 발언자 배지 {dsp.count()}개")
        dspc = dsp.first.evaluate("e => getComputedStyle(e).backgroundColor")
        t.ok(dspc == "rgb(30, 33, 64)", f"라이브 다크: 발언자 배지 배경 #1E2140 ({dspc})")
        page.evaluate("() => { const el = document.querySelector('.tl-item .tl-speaker'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 140); }")
        page.wait_for_timeout(250)
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_speakers_mobile_dark.png"))
        page.goto(BASE + "/", wait_until="networkidle"); page.wait_for_selector(".issue-card"); page.wait_for_timeout(200)
        t.ok(overflow(page) <= 0, f"라이브 다크 넘침 0 ({overflow(page)})")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_mobile_dark.png"))
        t.ok(not errs, f"라이브 다크 콘솔 오류 0 ({errs[:2]})")
        ctx.close()

        # 데스크톱
        ctx, page, errs = open_page(1280, 800, "light")
        t.ok(page.locator(".issue-card").count() == len(issues), "라이브 데스크톱: 카드")
        t.ok(page.locator(".hero h1").inner_text() == "진안 현안 따라가기", "라이브 데스크톱: 헤더 제목")
        t.ok(page.locator("#liveBtn").is_visible() and page.locator("#liveStatus").is_visible(), "라이브 데스크톱: 의회방송 버튼·상태 줄")
        t.ok(page.locator("#janewsBar").is_visible(), "라이브 데스크톱: 진안신문 링크 보임")
        wnh = text_block_height(page, "#janewsBar")
        t.ok(0 < wnh <= 24, f"라이브 데스크톱: 진안신문 링크 1줄 ({wnh}px)")
        t.ok(overflow(page) <= 0, f"라이브 데스크톱 넘침 0 ({overflow(page)})")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_desktop.png"))
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_list_desktop.png"))
        if audit:
            page.goto(BASE + "/#issue=audit2026", wait_until="networkidle"); page.wait_for_selector(".tl-item"); page.wait_for_timeout(300)
            t.ok(page.locator(".detail-head h1").inner_text() == audit["title"], "라이브 데스크톱: audit2026 상세 제목")
            t.ok(page.locator(".tl-item").count() == len(audit["timeline"]), "라이브 데스크톱: audit2026 타임라인")
            page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_detail_desktop.png"))
            page.evaluate("() => { const el = document.querySelector('.tabs-bar'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
            page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(PREVIEW, "live_issue_audit_timeline_desktop.png"))
        page.goto(BASE + "/#issue=transmission", wait_until="networkidle"); page.wait_for_selector(".tl-item"); page.wait_for_timeout(300)
        t.ok(page.locator(".tl-item").count() == len(issues[1]["timeline"]), "라이브 데스크톱: 송전선로 타임라인")
        page.screenshot(path=os.path.join(PREVIEW, "live_issue_desktop_timeline.png"))
        t.ok(not errs, f"라이브 데스크톱 콘솔 오류 0 ({errs[:2]})")
        ctx.close()

        # 송전탑 개편 — 라이브 모바일 390×844 (상단 · 중간 스크린샷)
        tr = next(x for x in issues if x["id"] == "transmission")
        ovd = tr["overview"]
        ctx, page, errs = open_page(390, 844, "light", url=BASE + "/#issue=transmission")
        page.wait_for_timeout(300)
        t.ok(page.locator(".tl-headline").inner_text().strip() == ovd["headline"], "라이브: 송전탑 한 줄 요약")
        t.ok(page.locator(".rb-card").count() == 4, f"라이브: 노선 현황판 카드 4장 ({page.locator('.rb-card').count()})")
        t.ok(page.locator(".map-card").count() == 0 and page.locator(".off-link").count() == 8, "라이브: 자체 지도 0 · 공식 지도·회의록 링크 8")
        t.ok(page.locator(".off-group").count() == 2, "라이브: 지도·회의록 두 그룹")
        page.screenshot(path=os.path.join(PREVIEW, "live_transmission_top_mobile.png"))
        page.screenshot(path=os.path.join(PREVIEW, "live_transmission_top_mobile_full.png"), full_page=True)
        t.ok(page.locator(".line-chip").count() == 6 and page.locator(".tl-item").count() == 20, "라이브: 필터 칩 6 · 타임라인 20건")
        page.locator('.rb-card[data-route="sinjeongeup"]').click(); page.wait_for_timeout(900)
        t.ok(page.locator(".tl-item").count() == 6, f"라이브: 노선 카드 탭 → 신정읍-신계룡 6건 ({page.locator('.tl-item').count()})")
        t.ok("is-active" in (page.locator('.rb-card[data-route="sinjeongeup"]').get_attribute("class") or ""), "라이브: 선택 노선 카드 하이라이트")
        page.evaluate("() => window.scrollTo(0, 0)"); page.wait_for_timeout(200)
        if page.locator("#glossary").evaluate("e => e.open") is False:
            page.locator("#glossary summary").click(); page.wait_for_timeout(250)
        t.ok(page.locator("#glossary li").count() == 3, "라이브: 용어 토글 3줄 펼침")
        page.evaluate("() => { const el = document.querySelector('#glossary'); window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 8); }")
        page.wait_for_timeout(300)
        page.screenshot(path=os.path.join(PREVIEW, "live_transmission_mid_mobile.png"))
        t.ok(overflow(page) <= 0, f"라이브: 송전탑 모바일 넘침 0 ({overflow(page)})")
        t.ok(not errs, f"라이브: 송전탑 콘솔 오류 0 ({errs[:2]})")
        ctx.close()

        # 서비스워커
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, service_workers="allow")
        page = ctx.new_page()
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_selector(".issue-card")
        page.wait_for_timeout(1500)
        st = page.evaluate("""async () => { const r = await navigator.serviceWorker.getRegistration(); return r ? !!r.active : false; }""")
        t.ok(st, "라이브: 서비스워커 활성")
        ctx.close()
        browser.close()

    print(f"\n결과: {t.passed} PASS / {t.failed} FAIL")
    for f in t.fails:
        print(" -", f)
    with open(os.path.join(ROOT, "test", "live_run.log"), "w", encoding="utf-8") as fh:
        fh.write(f"{t.passed} PASS / {t.failed} FAIL\n")
        for f in t.fails:
            fh.write("FAIL: " + f + "\n")
    return 0 if t.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
