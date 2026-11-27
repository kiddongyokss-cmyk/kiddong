"""가상 샘플 배합기준서 PDF 생성 (실제 회사 데이터 아님): 합계 100% / 합계 오류 두 건."""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

pdfmetrics.registerFont(TTFont("KR", "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", subfontIndex=0))


def make(path, rows):
    c = canvas.Canvas(path, pagesize=A4); c.setFont("KR", 11)
    c.drawString(60, 790, "배합기준서 (가상 샘플)")
    c.drawString(60, 765, "식품유형: 커피(액상커피)")
    y = 730
    for cat, name, r in [("구분", "원재료명", "배합비(%)")] + rows + [("", "합계", "")]:
        c.drawString(60, y, cat); c.drawString(160, y, name); c.drawRightString(380, y, str(r)); y -= 20
    c.save()


base = [("주원료", "정제수", 80.0), ("주원료", "커피추출액", 15.0), ("부원료", "설탕", 4.5), ("부원료", "향료", 0.5)]
make(sys.argv[1] + "/sample_ok.pdf", base)
make(sys.argv[1] + "/sample_bad.pdf", base[:-1] + [("부원료", "향료", 0.8)])
