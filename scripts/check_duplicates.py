#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""data/issues.json 중복 전수 점검 — '같은 사건을 두 번 적은 항목'을 찾는다.

두 종류를 구분한다.
1) 진짜 중복 (오류): 같은 현안 안에서 같은 날짜(또는 같은 달)에 같은 출처를 쓰면서 내용도 사실상 같은 항목,
   또는 현안을 가로질러 문장이 사실상 같은 항목.
2) 정당한 공유 출처 (유지): 한 기사·한 회차 VOD 가 서로 다른 날짜·다른 사건/발언을 다뤄 함께 인용된 경우.

판정에 쓰는 유사도는 [발언자: …] 표기와 진안신문 고지 문구 같은 공통 서식를 걷어낸 본문으로 계산한다.
"""
import difflib
import itertools
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "issues.json"

DUP_SAME_ISSUE_SIM = 0.85   # 같은 현안: 거의 같은 문장 → 중복
DUP_SAME_DATE_SIM = 0.60    # 같은 현안·같은 날짜·같은 출처 + 비슷한 문장 → 중복
DUP_CROSS_ISSUE_SIM = 0.85  # 현안을 가로질러 거의 같은 문장 → 중복
SHARED_LEGIT_MAX = 0.60     # 공유 출처인데 문장이 이보다 비슷하면 재검토 필요


def norm(s):
    s = re.sub(r"\[발언자: [^\]]+\]", "", s or "")
    s = s.replace("진안신문 기사 (본문은 원문에서 확인)", "")
    return re.sub(r"\s+", " ", s).strip()


def sim(a, b):
    return difflib.SequenceMatcher(None, a, b).ratio()


def main():
    j = json.loads(DATA.read_text(encoding="utf-8"))
    issues = j.get("issues", [])
    entries = []
    for it in issues:
        for i, t in enumerate(it.get("timeline", []), 1):
            entries.append({"issue": it["id"], "n": i, "date": t.get("date", ""),
                            "text": t.get("text", ""), "norm": norm(t.get("text", "")),
                            "urls": [s.get("url", "") for s in t.get("sources", [])]})

    duplicates, shared_within, shared_cross = [], [], []

    # 1) 같은 현안 안의 문장 유사도
    for a, b in itertools.combinations(entries, 2):
        if a["issue"] != b["issue"]:
            continue
        r = sim(a["norm"], b["norm"])
        same_url = bool(set(a["urls"]) & set(b["urls"]))
        same_date = a["date"][:7] == b["date"][:7]
        if r >= DUP_SAME_ISSUE_SIM or (same_url and same_date and r >= DUP_SAME_DATE_SIM):
            duplicates.append({"kind": "same-issue", "issue": a["issue"],
                               "a": a["n"], "b": b["n"], "date_a": a["date"], "date_b": b["date"],
                               "similarity": round(r, 2), "shared_url": sorted(set(a["urls"]) & set(b["urls"]))})

    # 2) 현안을 가로지른 거의 같은 문장
    for a, b in itertools.combinations(entries, 2):
        if a["issue"] == b["issue"]:
            continue
        r = sim(a["norm"], b["norm"])
        if r >= DUP_CROSS_ISSUE_SIM:
            duplicates.append({"kind": "cross-issue", "a_issue": a["issue"], "a": a["n"],
                               "b_issue": b["issue"], "b": b["n"], "similarity": round(r, 2)})

    # 3) 공유 출처 목록 — 같은 현안 / 현안 간
    by_url = defaultdict(list)
    for e in entries:
        for u in e["urls"]:
            by_url[u].append(e)
    for u, occ in by_url.items():
        uniq = {(o["issue"], o["n"]): o for o in occ}
        occ = list(uniq.values())
        if len(occ) < 2:
            continue
        for a, b in itertools.combinations(occ, 2):
            r = sim(a["norm"], b["norm"])
            row = {"url": u, "a": f'{a["issue"]}#{a["n"]} ({a["date"]})', "b": f'{b["issue"]}#{b["n"]} ({b["date"]})',
                   "similarity": round(r, 2)}
            if a["issue"] == b["issue"]:
                row["verdict"] = "정당 유지(다른 날짜·다른 사건/발언)" if r < SHARED_LEGIT_MAX else "재검토(문장 유사)"
                shared_within.append(row)
            else:
                row["verdict"] = "정당 유지(현안 간 교차 인용 — 다른 사실)" if r < SHARED_LEGIT_MAX else "재검토(문장 유사)"
                shared_cross.append(row)

    bad_domains = [e for e in entries for u in e["urls"] if urlparse(u).scheme not in ("http", "https")]
    out = {
        "ok": not duplicates and not bad_domains,
        "issues": len(issues),
        "timeline_entries": len(entries),
        "real_duplicates": len(duplicates),
        "duplicates": duplicates,
        "shared_sources_within_issue": len(shared_within),
        "shared_sources_cross_issue": len(shared_cross),
        "shared_within": shared_within,
        "shared_cross": shared_cross,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
