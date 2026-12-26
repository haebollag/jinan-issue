#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""진안군의회 인터넷방송 생방송 상태 · 다음 회기 자동 감지 → data/live.json

0원 자동 감지(외부 라이브러리 없음, urllib 만 사용). 조회하는 곳 3곳:

  1) https://livecouncil.jinan.go.kr/            — '오늘의 생방송'에 오늘 일정이 있으면 live=true
  2) https://council.jinan.go.kr/kr/noticeBBS.do — 최신 '회기 개최' 공고(회기 기간 파싱)
  3) https://council.jinan.go.kr/kr/activity/yearPlanCnts.do — 연간 회기 일정표(향후 회기)

안전 원칙
  - 어느 한 곳의 조회·파싱이 실패해도 기존 data/live.json 의 값(live·status_text·next_session)을
    망가뜨리지 않는다. 실패한 출처가 담당하는 값은 직전 값을 그대로 유지하고,
    sources[..].ok=false 와 error 를 남긴다. checked_at 은 항상 갱신한다.
  - 파싱 결과는 '확인된 것'만 적는다. 확인되지 않으면 '다음 일정: 미정'.

출력(data/live.json)
  {
    "live": false,
    "live_title": null,
    "status_text": "다음 일정: 미정",
    "next_session": null | {"start","end","label","text","source","title"},
    "checked_at": "2026-12-27T09:05:00+09:00",
    "degraded": false,
    "sources": {
      "live": {"url","ok","note"},
      "notice": {"url","ok","note"},
      "year_plan": {"url","ok","note"}
    }
  }
"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "live.json"

URL_LIVE = "https://livecouncil.jinan.go.kr/"
URL_NOTICE = "https://council.jinan.go.kr/kr/noticeBBS.do"
URL_YEARPLAN = "https://council.jinan.go.kr/kr/activity/yearPlanCnts.do"

KST = timezone(timedelta(hours=9))
UA = ("Mozilla/5.0 (compatible; jinan-issue-live-check/1.0; "
      "+https://issue.jin-an.kr)")

STATUS_NONE = "다음 일정: 미정"
STATUS_LIVE = "지금 방송 중"


def now_kst():
    return datetime.now(KST)


def fetch(url, timeout=25):
    req = Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "ko-KR,ko;q=0.9",
        "Cache-Control": "no-cache",
    })
    with urlopen(req, timeout=timeout) as res:
        raw = res.read()
    return raw.decode("utf-8", errors="replace")


def strip_tags(html_text):
    import html as _html
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html_text, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = _html.unescape(t)
    return re.sub(r"\s+", " ", t).strip()


def clean(text):
    import html as _html
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


# ── 1) livecouncil.jinan.go.kr — 오늘의 생방송 ────────────────────────────
def parse_live(html_text):
    """오늘의 생방송 목록에서 방송이 예정된 위원회를 찾는다.

    반환: (live: bool, live_title: str|None, note: str)
    - '오늘의 생방송' 섹션을 찾지 못하면 ValueError(파싱 실패) → 호출부에서 직전 값 유지.
    """
    m = re.search(r'<section[^>]*class="[^"]*todayOnair[^"]*"[^>]*>(.*?)</section>',
                  html_text, re.S | re.I)
    if not m:
        raise ValueError("'오늘의 생방송' 섹션을 찾지 못했습니다")
    sec = m.group(1)
    dm = re.search(r'<div[^>]*class="[^"]*date[^"]*"[^>]*>(.*?)</div>', sec, re.S | re.I)
    day_text = clean(dm.group(1)) if dm else ""
    items = re.findall(r"<li[^>]*>(.*?)</li>", sec, re.S | re.I)
    if not items:
        raise ValueError("'오늘의 생방송' 목록 항목이 없습니다")
    onair = []
    for it in items:
        if "생방송 일정이 없습니다" in it:
            continue
        bm = re.search(r'<b[^>]*class="[^"]*type[^"]*"[^>]*>(.*?)</b>', it, re.S | re.I)
        pm = re.search(r"<p[^>]*>(.*?)</p>", it, re.S | re.I)
        name = clean(bm.group(1)) if bm else ""
        detail = clean(pm.group(1)) if pm else ""
        if detail == "생방송 일정이 없습니다":
            continue
        onair.append((name, detail))
    if onair:
        name, detail = onair[0]
        title = name or detail or None
        more = f" 외 {len(onair) - 1}건" if len(onair) > 1 else ""
        note = f"{day_text} · 생방송 일정 {len(onair)}건({name or detail}){more}"
        return True, title, note
    note = f"{day_text} · 오늘의 생방송 일정 없음".strip(" ·")
    return False, None, note


# ── 2) council.jinan.go.kr — 최신 회기 개최 공고 ─────────────────────────
def parse_notice_list(html_text):
    """공지사항 목록에서 최신 '개최' 공고 1건을 고른다. (title, uid, written_date)"""
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", html_text, re.S | re.I)
    for row in rows:
        am = re.search(r'href="[^"]*noticeBBSview\.do\?[^"]*uid=([0-9A-Fa-f]+)[^"]*"[^>]*>(.*?)</a>',
                       row, re.S | re.I)
        if not am:
            continue
        title = clean(am.group(2))
        if "개최" not in title:
            continue
        if not re.search(r"제\s*\d+\s*회", title):
            continue
        cells = [clean(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]
        wdate = next((c for c in cells if re.match(r"^\d{4}-\d{2}-\d{2}$", c)), "")
        return title, am.group(1), wdate
    return None


def parse_notice_range(text):
    """'◎ 회 기 : 2026. 11.5 ~ 12.18(44일간)' → (start_date, end_date)"""
    m = re.search(r"회\s*기\s*[:：]\s*(\d{4})\s*\.\s*(\d{1,2})\s*\.\s*(\d{1,2})"
                  r"\s*[~∼\-]\s*(?:(\d{4})\s*\.\s*)?(\d{1,2})\s*\.\s*(\d{1,2})", text)
    if not m:
        return None
    y1, m1, d1 = int(m.group(1)), int(m.group(2)), int(m.group(3))
    y2 = int(m.group(4)) if m.group(4) else y1
    m2, d2 = int(m.group(5)), int(m.group(6))
    if m2 < m1 and not m.group(4):
        y2 = y1 + 1
    try:
        return date(y1, m1, d1), date(y2, m2, d2)
    except ValueError:
        return None


def session_label(start, end):
    """'다음 회기: M.D~M.D' (하루면 'M.D 예정') 형식."""
    if start == end:
        return f"{start.month}.{start.day} 예정"
    return f"{start.month}.{start.day}~{end.month}.{end.day}"


def make_session(start, end, title, source):
    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "label": session_label(start, end),
        "text": "다음 회기: " + session_label(start, end),
        "source": source,
        "title": title,
    }


def check_notice(today):
    """최신 개최 공고를 조회해 회기 기간이 오늘 이후까지면 후보로 돌려준다."""
    html_text = fetch(URL_NOTICE)
    found = parse_notice_list(html_text)
    if not found:
        return None, "개최 공고 없음"
    title, uid, wdate = found
    view_url = f"https://council.jinan.go.kr/kr/noticeBBSview.do?uid={uid}"
    view_html = fetch(view_url)
    rng = parse_notice_range(strip_tags(view_html))
    if not rng:
        raise ValueError(f"공고 '{title}' 에서 회기 기간을 찾지 못했습니다")
    start, end = rng
    note = (f"최신 개최 공고: {title} ({wdate}) · 회기 {start.isoformat()}~{end.isoformat()}")
    if end < today:
        return None, note + " · 종료"
    return make_session(start, end, title, "notice"), note


# ── 3) council.jinan.go.kr — 연간 회기 일정표 ────────────────────────────
def parse_year_plan(html_text):
    """연간 회기 일정표에서 (plan_year, sessions[]) 를 뽑는다.

    sessions: [{title, start, end}] — 표의 '회기기간' 칸을 그 해 기준 날짜로 변환.
    """
    text = strip_tags(html_text)
    ym = re.search(r"(\d{4})\s*년도\s*의회운영계획", text)
    if not ym:
        ym = re.search(r"대상기간\s*[:：]\s*(\d{4})\s*년", text)
    if not ym:
        raise ValueError("연간 회기 일정표 연도를 찾지 못했습니다")
    year = int(ym.group(1))
    sessions = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", html_text, re.S | re.I):
        cells = [clean(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S | re.I)]
        if len(cells) < 3:
            continue
        hm = re.match(r"^제\s*(\d+)\s*회", cells[0])
        if not hm:
            continue
        joined = " ".join(cells)
        dm = re.search(r"(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*\([^)]*\)\s*[~∼\-]\s*"
                       r"(\d{1,2})\s*\.\s*(\d{1,2})\s*\.\s*\([^)]*\)", joined)
        if not dm:
            continue
        m1, d1, m2, d2 = (int(x) for x in dm.groups())
        y1 = year
        y2 = year + 1 if (m2 < m1) else year
        try:
            start = date(y1, m1, d1)
            end = date(y2, m2, d2)
        except ValueError:
            continue
        title = cells[0]
        sessions.append({"title": title, "start": start, "end": end})
    return year, sessions


def check_year_plan(today):
    html_text = fetch(URL_YEARPLAN)
    year, sessions = parse_year_plan(html_text)
    upcoming = [s for s in sessions if s["end"] >= today]
    upcoming.sort(key=lambda s: (s["start"], s["end"]))
    note = f"{year}년도 연간 회기 일정표 · 전체 {len(sessions)}개 회기 · 향후 {len(upcoming)}건"
    if not upcoming:
        return [], note
    return [make_session(s["start"], s["end"], s["title"], "year_plan") for s in upcoming], note


# ── 상태 조합 ────────────────────────────────────────────────────────────
def load_prev(path):
    try:
        prev = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(prev, dict):
            return prev
    except Exception:
        pass
    return {}


def pick_next(candidates, prev_next, today, degraded_next):
    """후보 중 가장 이른 회기를 고르고, 실패로 확인이 빠진 경우 직전 값을 지킨다."""
    cands = sorted([c for c in candidates if c],
                   key=lambda c: (c["start"], c["source"] != "year_plan"))
    seen = {}
    for c in cands:
        key = (c["start"], c["end"])
        if key not in seen or c["source"] == "year_plan":
            seen[key] = c
    if seen:
        return sorted(seen.values(), key=lambda c: (c["start"], c["end"]))[0]
    if degraded_next and prev_next:
        try:
            end = date.fromisoformat(prev_next.get("end", ""))
            if end >= today:
                return prev_next
        except Exception:
            pass
    return None


def build_status(live, live_title, next_session):
    if live:
        text = STATUS_LIVE
        if live_title and len(live_title) <= 12:
            text = f"{STATUS_LIVE} · {live_title}"
        return text
    if next_session and next_session.get("text"):
        return next_session["text"]
    return STATUS_NONE


def run(out_path, now=None, fetchers=None):
    now_dt = now or now_kst()
    today = now_dt.date()
    fetchers = fetchers or {}
    f_live = fetchers.get("live", lambda: parse_live(fetch(URL_LIVE)))
    f_notice = fetchers.get("notice", lambda: check_notice(today))
    f_year = fetchers.get("year", lambda: check_year_plan(today))

    prev = load_prev(out_path)
    sources = {}

    # 1) 오늘의 생방송
    live_ok, live, live_title, live_note = False, None, None, ""
    try:
        live, live_title, live_note = f_live()
        live_ok = True
        sources["live"] = {"url": URL_LIVE, "ok": True, "note": live_note}
    except Exception as e:
        sources["live"] = {"url": URL_LIVE, "ok": False,
                           "note": f"조회·파싱 실패: {type(e).__name__}: {e}".strip()}
        if "live" in prev:
            live = bool(prev.get("live"))
            live_title = prev.get("live_title")
            live_note = prev.get("sources", {}).get("live", {}).get("note", "")
            sources["live"]["note"] += " · 직전 값 유지"
        else:
            live, live_title = False, None

    # 2) 최신 회기 개최 공고
    notice_ok, notice_note = False, ""
    notice_session = None
    try:
        notice_session, notice_note = f_notice()
        notice_ok = True
        sources["notice"] = {"url": URL_NOTICE, "ok": True, "note": notice_note}
    except Exception as e:
        sources["notice"] = {"url": URL_NOTICE, "ok": False,
                             "note": f"조회·파싱 실패: {type(e).__name__}: {e}".strip()}

    # 3) 연간 회기 일정표
    year_ok, year_sessions, year_note = False, [], ""
    try:
        year_sessions, year_note = f_year()
        year_ok = True
        sources["year_plan"] = {"url": URL_YEARPLAN, "ok": True, "note": year_note}
    except Exception as e:
        sources["year_plan"] = {"url": URL_YEARPLAN, "ok": False,
                                "note": f"조회·파싱 실패: {type(e).__name__}: {e}".strip()}

    degraded_next = (not notice_ok) or (not year_ok)
    candidates = ([notice_session] if notice_ok and notice_session else []) + \
                 (year_sessions if year_ok else [])
    next_session = pick_next(candidates, prev.get("next_session"), today, degraded_next)

    status_text = build_status(live, live_title, next_session)
    degraded = not (live_ok and notice_ok and year_ok)

    out = {
        "live": bool(live),
        "live_title": live_title if live else None,
        "status_text": status_text,
        "next_session": next_session,
        "checked_at": now_dt.astimezone(KST).replace(microsecond=0).isoformat(),
        "degraded": degraded,
        "sources": sources,
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description="진안군의회 생방송 상태 · 다음 회기 감지 → data/live.json")
    ap.add_argument("--out", default=str(OUT), help="출력 파일 (기본 data/live.json)")
    ap.add_argument("--now", default=None, help="테스트용 기준 시각 ISO8601 (예: 2026-12-27T09:00:00+09:00)")
    args = ap.parse_args()
    now = datetime.fromisoformat(args.now) if args.now else None
    if now and now.tzinfo is None:
        now = now.replace(tzinfo=KST)
    out = run(args.out, now=now)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if out["degraded"]:
        print("WARN: 일부 출처 조회·파싱 실패 — 해당 값은 직전 값 유지", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
