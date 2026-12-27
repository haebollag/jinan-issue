#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data/issues.json 검증 — 중립성·출처 원칙을 기계적으로 확인한다.

- 모든 타임라인 항목에 날짜·유형 배지·사실 문장·출처 링크(https?://) 1개 이상
- 날짜는 YYYY-MM 또는 YYYY-MM-DD, 타임라인은 시간 오름차순
- 유형 배지는 공공/언론/의회/구독자 전용 중 하나
- 입장 카드 3개(pro/con/admin)와 각 항목 출처 링크
- 금지된 가치판단 표현(예: 강행, 졸속, 무책임, 파행 등)이 사실 문장에 없는지
- 중복 출처 집계
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "issues.json"
TYPES = {"공공", "언론", "의회", "구독자 전용"}
DATE_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?$")
BANNED = ["졸속", "강행", "무책임", "파행", "날치기", "밀실", "꼼수", "혈세", "먹튀", "무법천지"]


def main():
    j = json.loads(DATA.read_text(encoding="utf-8"))
    errors, warnings = [], []
    meta = j.get("meta", {})
    if not meta.get("banner"):
        errors.append("meta.banner 없음")
    issues = j.get("issues", [])
    if len(issues) < 2:
        errors.append("현안 2건 미만")
    ids = set()
    report = []
    for it in issues:
        iid = it.get("id")
        if not iid or iid in ids:
            errors.append(f"잘못된/중복 id: {iid}")
        ids.add(iid)
        for k in ("title", "subtitle", "status", "summary", "one_liner", "timeline", "stances", "facts"):
            if not it.get(k):
                errors.append(f"[{iid}] {k} 없음")
        ol = it.get("one_liner") or ""
        if ol:
            # 목록 컴팩트 카드의 한 줄 요약 — 짧고 중립적인 사실 문장만.
            if "\n" in ol:
                errors.append(f"[{iid}] one_liner 는 한 줄이어야 함")
            if len(ol) > 40:
                errors.append(f"[{iid}] one_liner 가 길다({len(ol)}자 > 40)")
            if ol.endswith("."):
                errors.append(f"[{iid}] one_liner 끝에 마침표 없이")
            for b in BANNED:
                if b in ol:
                    errors.append(f"[{iid}] one_liner 가치판단 표현 '{b}' 포함")
        tl = it.get("timeline", [])
        dates = []
        urls = set()
        type_count = {}
        for n, t in enumerate(tl):
            tag = f"[{iid}] timeline#{n+1}"
            d = t.get("date", "")
            if not DATE_RE.match(d):
                errors.append(f"{tag} 날짜 형식 오류: {d}")
            dates.append(d)
            if t.get("type") not in TYPES:
                errors.append(f"{tag} 유형 배지 오류: {t.get('type')}")
            type_count[t.get("type")] = type_count.get(t.get("type"), 0) + 1
            if not t.get("text") or len(t.get("text", "")) < 10:
                errors.append(f"{tag} 사실 문장 없음")
            srcs = t.get("sources") or []
            if not srcs:
                errors.append(f"{tag} 출처 링크 없음")
            for s in srcs:
                u = s.get("url", "")
                if urlparse(u).scheme not in ("http", "https"):
                    errors.append(f"{tag} 잘못된 URL: {u}")
                for k in ("publisher", "title", "date"):
                    if not s.get(k):
                        errors.append(f"{tag} 출처 {k} 없음")
                if s.get("date") and not DATE_RE.match(s["date"]):
                    errors.append(f"{tag} 출처 날짜 형식 오류: {s['date']}")
                urls.add(u)
            if t.get("type") == "구독자 전용":
                # 진안신문(페이월) — 제목·날짜·링크만. 본문 문장은 짧은 사실 서술 1줄로 제한.
                # 한 기사에 여러 의원이 나오면 [발언자: …] 표기만큼은 길이에서 제외한다.
                n_tags = t.get("text", "").count("[발언자: ")
                limit = 90 + 16 * max(0, n_tags - 1)
                if len(t.get("text", "")) > limit:
                    warnings.append(f"{tag} 구독자 전용 항목 문장이 김({len(t['text'])}자 > {limit})")
                for s in srcs:
                    if "janews.co.kr" not in s.get("url", ""):
                        errors.append(f"{tag} 구독자 전용 배지인데 진안신문 링크가 아님")
            for b in BANNED:
                if b in t.get("text", ""):
                    errors.append(f"{tag} 가치판단 표현 '{b}' 포함")
        # 시간 오름차순 확인 (YYYY-MM 이면 해당 월 '00'으로 비교)
        norm = [d + ("-00" if len(d) == 7 else "") for d in dates]
        if norm != sorted(norm):
            errors.append(f"[{iid}] 타임라인이 시간 오름차순이 아님")
        # stance
        st = it.get("stances") or []
        keys = [s.get("key") for s in st]
        if keys != ["pro", "con", "admin"]:
            errors.append(f"[{iid}] 입장 카드가 pro/con/admin 순서가 아님: {keys}")
        stance_items = 0
        for s in st:
            if not s.get("label"):
                errors.append(f"[{iid}] 입장 카드 라벨 없음")
            for m, item in enumerate(s.get("items") or []):
                stance_items += 1
                tag = f"[{iid}] {s.get('key')}#{m+1}"
                if not item.get("text"):
                    errors.append(f"{tag} 문장 없음")
                if not item.get("sources"):
                    errors.append(f"{tag} 출처 링크 없음")
                for src in item.get("sources") or []:
                    if urlparse(src.get("url", "")).scheme not in ("http", "https"):
                        errors.append(f"{tag} 잘못된 URL: {src.get('url')}")
                    urls.add(src.get("url"))
                for b in BANNED:
                    if b in item.get("text", ""):
                        errors.append(f"{tag} 가치판단 표현 '{b}' 포함")
        latest = max(norm) if norm else ""
        report.append({
            "id": iid, "title": it["title"], "timeline": len(tl),
            "types": type_count, "sources_unique": len(urls),
            "stance_items": stance_items, "latest": it.get("latest") or latest,
        })
    print(json.dumps({"ok": not errors, "issues": report, "warnings": warnings, "errors": errors},
                     ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
