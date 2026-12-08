"""Dựng docs/report/Bao_cao_chuong_6_den_11.docx từ docs/report/chuong_6.md ... chuong_11.md bằng pandoc.

Chạy tại gốc repo:  .venv/bin/python scripts/dung_word_chuong_6_11.py
Không sửa các tệp .md. Kiểu chữ theo báo cáo gốc: thân Times New Roman 11 pt giãn dòng 1,25; tiêu đề Arial đậm màu xanh
đậm; bảng có viền đen, hàng tiêu đề tô e8eef7; dấu [CẦN BỔ SUNG ...] tô đỏ. Cần pandoc.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
BC = GOC / "docs/report"
RA = BC / "Bao_cao_chuong_6_den_11.docx"
CHUONG = [BC / f"chuong_{i}.md" for i in range(6, 12)]

TNR = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'
ARIAL = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial" w:eastAsia="Arial"/>'
CONSOLAS = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'


def heading(sid, ten, ben, outline, sz, mau, truoc, sau, ngat_trang=False):
    return (f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{ten}"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:uiPriority w:val="9"/><w:qFormat/>'
            f'<w:pPr><w:keepNext/><w:keepLines/>{"<w:pageBreakBefore/>" if ngat_trang else ""}<w:spacing w:before="{truoc}" w:after="{sau}"/><w:outlineLvl w:val="{outline}"/></w:pPr>'
            f'<w:rPr>{ARIAL}<w:b/><w:bCs/><w:color w:val="{mau}"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr></w:style>')


STYLES = {
    "Normal": f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:after="120" w:line="300" w:lineRule="auto"/></w:pPr><w:rPr>{TNR}<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="vi-VN"/></w:rPr></w:style>',
    "BodyText": '<w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="0" w:after="120" w:line="300" w:lineRule="auto"/></w:pPr></w:style>',
    "FirstParagraph": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="FirstParagraph"><w:name w:val="First Paragraph"/><w:basedOn w:val="BodyText"/><w:next w:val="BodyText"/><w:qFormat/></w:style>',
    "Compact": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Compact"><w:name w:val="Compact"/><w:basedOn w:val="BodyText"/><w:qFormat/><w:pPr><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr></w:style>',
    "Heading1": heading("Heading1", "heading 1", None, 0, 32, "1f3864", 240, 200, ngat_trang=True),
    "Heading2": heading("Heading2", "heading 2", None, 1, 28, "1f3864", 300, 140),
    "Heading3": heading("Heading3", "heading 3", None, 2, 24, "2f5496", 240, 120),
    "Heading4": heading("Heading4", "heading 4", None, 3, 22, "2f5496", 200, 100),
    "Caption": f'<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="Caption"/><w:basedOn w:val="Normal"/><w:qFormat/><w:pPr><w:spacing w:before="0" w:after="200" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr><w:rPr><w:i/><w:iCs/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>',
    "ImageCaption": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="ImageCaption"><w:name w:val="Image Caption"/><w:basedOn w:val="Caption"/></w:style>',
    "CaptionedFigure": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="CaptionedFigure"><w:name w:val="Captioned Figure"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/></w:pPr></w:style>',
    "Figure": '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Figure"><w:name w:val="Figure"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="120" w:after="60"/><w:jc w:val="center"/></w:pPr></w:style>',
    "VerbatimChar": f'<w:style w:type="character" w:customStyle="1" w:styleId="VerbatimChar"><w:name w:val="Verbatim Char"/><w:rPr>{CONSOLAS}<w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr></w:style>',
    "SourceCode": f'<w:style w:type="paragraph" w:customStyle="1" w:styleId="SourceCode"><w:name w:val="Source Code"/><w:basedOn w:val="Normal"/><w:pPr><w:shd w:val="clear" w:fill="F2F2F2"/><w:spacing w:before="60" w:after="160" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr>{CONSOLAS}<w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr></w:style>',
    "BlockText": '<w:style w:type="paragraph" w:styleId="BlockText"><w:name w:val="Block Text"/><w:basedOn w:val="BodyText"/><w:next w:val="BodyText"/><w:qFormat/><w:pPr><w:pBdr><w:left w:val="single" w:sz="12" w:space="8" w:color="9FB3D1"/></w:pBdr><w:spacing w:before="60" w:after="160"/><w:ind w:left="480" w:right="240"/></w:pPr><w:rPr><w:i/><w:iCs/></w:rPr></w:style>',
    "Table": ('<w:style w:type="table" w:default="1" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/><w:qFormat/>'
              '<w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/><w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
              '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/><w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
              '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/></w:tblBorders><w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'),
}


def thay_kieu(xml, sid, moi):
    mau = re.compile(r'<w:style [^>]*w:styleId="%s"[^>]*>.*?</w:style>' % sid, re.S)
    if mau.search(xml):
        return mau.sub(lambda m: moi, xml, count=1)
    return xml.replace("</w:styles>", moi + "</w:styles>")


def dung_tham_chieu(thu_muc: Path) -> Path:
    """Tạo reference.docx từ mẫu mặc định của pandoc: đổi kiểu chữ và khổ A4 (lề 2,5 cm) cho giống báo cáo gốc."""
    mac_dinh = thu_muc / "mac_dinh.docx"
    mac_dinh.write_bytes(subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], check=True, capture_output=True).stdout)
    ra = thu_muc / "tham_chieu.docx"
    with zipfile.ZipFile(mac_dinh) as zin, zipfile.ZipFile(ra, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            nd = zin.read(it.filename)
            if it.filename == "word/styles.xml":
                s = nd.decode("utf-8")
                s = re.sub(r"<w:docDefaults>.*?</w:docDefaults>", f'<w:docDefaults><w:rPrDefault><w:rPr>{TNR}<w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="vi-VN" w:eastAsia="vi-VN" w:bidi="ar-SA"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>', s, flags=re.S)
                for sid, moi in STYLES.items():
                    s = thay_kieu(s, sid, moi)
                nd = s.encode("utf-8")
            elif it.filename == "word/document.xml":
                d = nd.decode("utf-8")
                sect = ('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>')
                d = re.sub(r"<w:sectPr>.*?</w:sectPr>", sect, d, flags=re.S)
                nd = d.encode("utf-8")
            zout.writestr(it, nd)
    return ra


# ---------------------------------------------------------------- chia độ rộng cột bảng theo độ dài nội dung
def dat_do_rong_cot(md: str) -> str:
    """pandoc lấy độ rộng cột từ số dấu gạch ở dòng phân cách; ghi lại số dấu gạch tỷ lệ với độ dài nội dung."""
    dong = md.split("\n")
    kq, i = [], 0
    tach = lambda s: [c.strip() for c in re.split(r"(?<!\\)\|", s.strip().strip("|"))]
    while i < len(dong):
        if dong[i].startswith("|") and i + 1 < len(dong) and re.match(r"^\|[\s:|-]+\|$", dong[i + 1]):
            j = i + 2
            while j < len(dong) and dong[j].startswith("|"):
                j += 1
            khoi = dong[i:i + 1] + dong[i + 2:j]
            hang = [tach(x) for x in khoi]
            soc = len(hang[0])
            can = [("---:" in c) for c in tach(dong[i + 1])] + [False] * soc
            tl = []
            for c in range(soc):
                do_dai = [len(h[c]) if c < len(h) else 0 for h in hang]
                tb, mx = sum(do_dai) / len(do_dai), max(do_dai)
                tu_dai = max((len(t) for h in hang for t in (h[c].replace('`', '').split() if c < len(h) else [])), default=0)
                tl.append(max(6.0, 0.5 * tb + 0.5 * min(mx, 90), 2.2 * min(tu_dai, 22)))
            tong = sum(tl)
            sep = "|" + "|".join(("-" * max(3, round(40 * t / tong)) + (":" if can[c] else "")) for c, t in enumerate(tl)) + "|"
            kq += [dong[i], sep] + dong[i + 2:j]
            i = j
        else:
            kq.append(dong[i])
            i += 1
    return "\n".join(kq)


# ---------------------------------------------------------------- hậu xử lý document.xml
def hau_xu_ly(d: str) -> str:
    def hang_tieu_de(m):
        h = m.group(0)
        h = h.replace("<w:tcPr />", '<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="E8EEF7"/></w:tcPr>')
        h = h.replace('<w:rPr><w:rStyle w:val="VerbatimChar" /></w:rPr>', '<w:rPr><w:rStyle w:val="VerbatimChar" /><w:b /></w:rPr>')
        h = re.sub(r"<w:r><w:t", "<w:r><w:rPr><w:b /></w:rPr><w:t", h)
        h = h.replace('<w:pStyle w:val="Compact" />', '<w:pStyle w:val="Compact" /><w:keepNext />')
        return h
    d = re.sub(r"<w:tr><w:trPr><w:tblHeader.*?</w:tr>", hang_tieu_de, d, flags=re.S)
    d = d.replace("<w:tr><w:tc>", "<w:tr><w:trPr><w:cantSplit /></w:trPr><w:tc>")   # không cắt đôi một dòng bảng giữa hai trang
    d = d.replace("</w:tbl>", '</w:tbl><w:p><w:pPr><w:spacing w:before="0" w:after="60" w:line="120" w:lineRule="exact"/></w:pPr></w:p>')
    # dấu [CẦN BỔ SUNG ...] tô đỏ, giữ đậm
    d = re.sub(r"(<w:r><w:rPr>)((?:(?!</w:rPr>).)*?)(</w:rPr><w:t[^>]*>\[CẦN BỔ SUNG)", lambda m: m.group(1) + m.group(2) + '<w:color w:val="C00000"/>' + m.group(3), d, flags=re.S)
    d = re.sub(r"(<w:r>)(<w:t[^>]*>\[CẦN BỔ SUNG)", r'\1<w:rPr><w:b /><w:color w:val="C00000"/></w:rPr>\2', d)
    return d


def main():
    thieu = [c.name for c in CHUONG if not c.exists()]
    if thieu:
        sys.exit(f"thiếu tệp: {thieu}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        tham_chieu = dung_tham_chieu(tmp)
        md = "\n\n".join(c.read_text(encoding="utf-8").strip() for c in CHUONG) + "\n"
        md = dat_do_rong_cot(md)
        (tmp / "tong.md").write_text(md, encoding="utf-8")
        tho = tmp / "tho.docx"
        subprocess.run(["pandoc", str(tmp / "tong.md"), "-f", "markdown-smart-auto_identifiers", "-t", "docx", "--reference-doc", str(tham_chieu),
                        "--resource-path", str(BC), "--syntax-highlighting=none", "-o", str(tho)], check=True)
        with zipfile.ZipFile(tho) as zin, zipfile.ZipFile(RA, "w", zipfile.ZIP_DEFLATED) as zout:
            for it in zin.infolist():
                nd = zin.read(it.filename)
                if it.filename == "word/document.xml":
                    nd = hau_xu_ly(nd.decode("utf-8")).encode("utf-8")
                elif it.filename == "[Content_Types].xml" and b'Extension="png"' not in nd:   # khai báo kiểu PNG mặc định (pandoc chỉ khai báo từng tệp)
                    nd = nd.replace(b"<Default Extension=\"xml\"", b'<Default Extension="png" ContentType="image/png" /><Default Extension="xml"', 1)
                zout.writestr(it, nd)
    print("đã ghi", RA.relative_to(GOC), f"({RA.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
