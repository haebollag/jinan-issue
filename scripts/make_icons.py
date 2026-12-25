#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""진안 현안 따라가기 PWA 아이콘 5종을 Pillow로 직접 렌더링 (외부 이미지 API 사용 안 함).

디자인: 딥 슬레이트(#334155 → #1E293B) 바탕 위에 흰 기사 지면(카드)과
세로 타임라인(2px 선 + 인디고 최신 노드 + 슬레이트 노드), 기사 줄.
"""
from PIL import Image, ImageDraw

BG_TOP = (51, 65, 85)     # #334155 딥 슬레이트
BG_BOT = (24, 34, 52)     # #182234
PAPER = (255, 255, 255)
LINE = (203, 213, 225)    # slate-300
INK = (148, 163, 184)     # slate-400
NODE = (148, 163, 184)
INDIGO = (129, 140, 248)  # #818CF8


def render(size, maskable=False, apple=False):
    S = size * 4
    k = 0.78 if maskable else 0.90
    radius = 0 if (maskable or apple) else int(S * 0.225)

    grad = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        t = y / (S - 1)
        c = tuple(int(BG_TOP[i] * (1 - t) + BG_BOT[i] * t) for i in range(3))
        gd.line([(0, y), (S, y)], fill=c + (255,))

    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, S - 1, S - 1], radius=radius, fill=255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    def P(v):
        return int((512 + (v - 512) * k) * S / 1024)

    def box(x0, y0, x1, y1):
        return [P(x0), P(y0), P(x1), P(y1)]

    # 기사 지면 카드
    d.rounded_rectangle(box(232, 196, 792, 828), radius=P(232 + 76) - P(232), fill=PAPER)

    # 세로 타임라인 선
    lw = max(2, S // 260)
    d.rounded_rectangle(box(318 - 3, 292, 318 + 3, 744), radius=P(6), fill=LINE)

    # 타임라인 노드 3개 (맨 아래 = 최신, 인디고)
    nodes = [(318, 340, NODE), (318, 520, NODE), (318, 700, INDIGO)]
    for cx, cy, col in nodes:
        r = P(cx + 30) - P(cx)
        d.ellipse(box(cx - 30, cy - 30, cx + 30, cy + 30), fill=col)
        if col == INDIGO:
            r2 = P(cx + 13) - P(cx)
            d.ellipse(box(cx - 13, cy - 13, cx + 13, cy + 13), fill=PAPER)

    # 기사 줄 (제목 굵은 줄 + 본문 두 줄)
    for cy in (340, 520, 700):
        d.rounded_rectangle(box(392, cy - 30, 716, cy - 8), radius=P(22) // 2, fill=INK)
        d.rounded_rectangle(box(392, cy + 4, 690, cy + 18), radius=P(14) // 2, fill=LINE)
        d.rounded_rectangle(box(392, cy + 26, 620, cy + 40), radius=P(14) // 2, fill=LINE)

    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    render(192).save(os.path.join(root, "icon-192.png"))
    render(512).save(os.path.join(root, "icon-512.png"))
    render(512, maskable=True).save(os.path.join(root, "icon-maskable-512.png"))
    render(180, apple=True).convert("RGB").save(os.path.join(root, "apple-touch-icon.png"))
    render(32).save(os.path.join(root, "favicon-32.png"))
    print("icons done")
