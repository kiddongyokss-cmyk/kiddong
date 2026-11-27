#!/usr/bin/env python3
"""1단계: 배합기준서(PDF) 자체 검증 (기획서 7.1, 6.4).

- PDF 표에서 원재료명·배합비 열을 찾아 전체 합계가 100%인지 확인
- 위반 위치에 빨간 테두리 + 빨간 굵은 글씨 주석(판정 등급, 지적 내용, 대체 문구, 근거)을 달아
  `파일명_검토.pdf`로 저장 (원본 보존). PDF 본문 글자는 바꿀 수 없어 주석으로 표시한다.
- 식품유형 값을 추출해 JSON으로 출력 (분류 적합성은 스킬이 법령 조회 후 판단)

사용: check_formulation.py <배합기준서.pdf>
종료코드: 0 = 위반 없음, 1 = 위반 있음(이후 단계 중단), 2 = 판독 불가(확인필요)
"""
import json
import re
import sys
from pathlib import Path

import pymupdf

TOL = 0.01  # 합계 허용 오차(%p). 사내 기준에 맞게 조정
RATIO_KEYS = ("배합비", "배합률", "함량", "비율")
NAME_KEYS = ("원재료", "원료", "품명")
CAT_KEYS = ("구분", "카테고리", "분류")
SKIP_NAMES = ("합계", "총계", "계", "total")
BASIS = "배합기준서 내부 정합성 (기획서 7.1·8장, 법령 조항 아님)"
NUM = re.compile(r"^-?\d+(?:\.\d+)?%?$")
RED = (1, 0, 0)


def lines_of(page):
    """단어를 y좌표로 묶어 줄 단위 [(y, [(x0, x1, text, rect)])] 로 만든다."""
    rows = {}
    for x0, y0, x1, y1, w, *_ in page.get_text("words"):
        key = round((y0 + y1) / 2 / 3)  # 3pt 단위로 같은 줄 판정
        rows.setdefault(key, []).append((x0, x1, w, pymupdf.Rect(x0, y0, x1, y1)))
    return [(k, sorted(v)) for k, v in sorted(rows.items())]


def col_of(x, cols):
    """x좌표가 가장 가까운 헤더 열 이름."""
    return min(cols, key=lambda c: abs(cols[c] - x))


FONT_CANDIDATES = [  # 한글 굵은 글꼴 (환경변수 KR_FONT 로 지정 가능)
    "C:/Windows/Fonts/malgunbd.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
]


def kr_font():
    import os
    for f in [os.environ.get("KR_FONT")] + FONT_CANDIDATES:
        if f and Path(f).exists():
            return f
    sys.exit("한글 글꼴을 찾지 못함: 환경변수 KR_FONT 에 글꼴 파일 경로를 지정하세요")


def annotate(page, rect, text):
    """사본 페이지에 빨간 테두리 + 빨간 굵은 글씨 메모를 그리고, 팝업 메모도 남긴다."""
    page.draw_rect(rect + (-2, -2, 2, 2), color=RED, width=1.5)
    note = pymupdf.Rect(rect.x1 + 10, rect.y0 - 4, min(rect.x1 + 280, page.rect.x1 - 5), rect.y0 + 50)
    if note.width < 150:  # 오른쪽 공간이 없으면 아래쪽에
        note = pymupdf.Rect(rect.x0, rect.y1 + 4, rect.x0 + 270, rect.y1 + 58)
    page.draw_rect(note, color=RED, fill=(1, 1, 0.9), width=0.8)
    page.insert_textbox(note + (3, 3, -3, -3), text, fontname="kr", fontfile=kr_font(),
                        fontsize=7, color=RED, render_mode=2, border_width=0.02)  # 2 = 채움+윤곽 → 굵게
    page.add_text_annot(pymupdf.Point(note.x1 - 2, note.y0 - 16), text).set_info(title="표시검토Agent")


def main(path):
    src = Path(path)
    doc = pymupdf.open(src)
    if not any(p.get_text().strip() for p in doc):
        print(json.dumps({"status": "확인필요", "reason": "텍스트 없는 PDF(스캔본). 원본 텍스트 PDF 요청"},
                         ensure_ascii=False))
        return 2

    cols, total, cats, items, food_type, last_cat = None, 0.0, {}, [], None, "(구분 없음)"
    ratio_rects = []
    for pno, page in enumerate(doc):
        for _, words in lines_of(page):
            text = " ".join(w for _, _, w, _ in words)
            if food_type is None and "식품유형" in text:
                food_type = {"페이지": pno + 1,
                             "값": re.sub(r".*식품유형\s*[:：]?\s*", "", text).strip() or None}
                continue
            if cols is None:
                found = {}
                for x0, x1, w, _ in words:
                    cx = (x0 + x1) / 2
                    if any(k in w for k in RATIO_KEYS): found.setdefault("ratio", cx)
                    elif any(k in w for k in NAME_KEYS): found.setdefault("name", cx)
                    elif any(k in w for k in CAT_KEYS): found.setdefault("cat", cx)
                if {"ratio", "name"} <= found.keys():
                    cols = found
                continue
            cells = {}
            for x0, x1, w, r in words:
                cells.setdefault(col_of((x0 + x1) / 2, cols), []).append((w, r))
            ratio = cells.get("ratio")
            name = " ".join(w for w, _ in cells.get("name", []))
            if not ratio or not name or not NUM.match(ratio[-1][0]):
                continue
            if any(s == name.strip().lower() or name.startswith(s) for s in SKIP_NAMES):
                continue  # 기재된 합계 행 제외
            if cells.get("cat"):
                last_cat = " ".join(w for w, _ in cells["cat"])
            v = float(ratio[-1][0].rstrip("%"))
            total += v
            cats[last_cat] = cats.get(last_cat, 0.0) + v
            items.append({"구분": last_cat, "원재료명": name, "배합비": v})
            ratio_rects.append((pno, ratio[-1][1]))

    if cols is None or not items:
        print(json.dumps({"status": "확인필요", "reason": "원재료명/배합비 열을 찾지 못함"}, ensure_ascii=False))
        return 2

    findings = []
    if abs(total - 100) > TOL:
        msg = f"[위반] 배합비 전체 합계 {total:.2f}% (100%여야 함)"
        findings.append({"등급": "위반", "항목": "배합비 전체 합계", "값": round(total, 4),
                         "지적": msg[5:], "대체": "배합비 재산정 후 100%로 수정", "근거": BASIS})
        pno, last = ratio_rects[-1]  # 마지막 배합비 셀(합계 바로 위) 위치에 표시
        annotate(doc[pno], last, f"{msg}\n대체: 배합비 재산정 후 100%로 수정\n근거: {BASIS}")
    if not food_type or not food_type["값"]:
        findings.append({"등급": "확인필요", "항목": "식품유형", "지적": "식품유형 기재를 찾지 못함",
                         "근거": "식품의 기준 및 규격"})

    out = src.with_name(src.stem + "_검토.pdf")
    doc.save(out)
    result = {
        "status": "위반" if any(f["등급"] == "위반" for f in findings) else "통과(1단계)",
        "출력파일": str(out),
        "원재료": items,
        "카테고리합계": {k: round(v, 4) for k, v in cats.items()},
        "전체합계": round(total, 4),
        "식품유형": food_type,
        "지적사항": findings,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "위반" else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
