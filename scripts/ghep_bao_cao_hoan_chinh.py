"""Nối Chương 5 đến 11 vào sau Chương 4 của báo cáo gốc (Word), thành một tệp hoàn chỉnh.

Chạy tại gốc repo:  .venv/bin/python scripts/ghep_bao_cao_hoan_chinh.py [đường dẫn báo cáo gốc .docx]
Không sửa báo cáo gốc: đọc tệp gốc, chèn nội dung mới TRƯỚC mục "Tài liệu tham khảo", ghi ra
docs/report/Bao_cao_Mini_Project_BI_hoan_chinh.docx. Chương 1 đến 4 giữ nguyên từng byte của phần thân.
Nội dung chèn: docs/report/chuong_5_tv1.md (bỏ hậu tố "bản nháp TV1" ở tiêu đề) và chuong_6.md ... chuong_11.md.
"""
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dung_word_chuong_6_11 as W  # noqa: E402

BC = GOC / "docs/report"
GOC_DOCX = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / "Downloads/Bao_cao_Mini_Project_BI_hoan_thien (4).docx"
RA = BC / "Bao_cao_Mini_Project_BI_hoan_chinh.docx"
NGUON = [BC / "chuong_5_tv1.md"] + [BC / f"chuong_{i}.md" for i in range(6, 12)]

# kiểu thiếu trong báo cáo gốc (Google Docs); thân chữ ghi rõ Times New Roman 11 vì Normal của bản gốc để trống
BODY_RPR = f"<w:rPr>{W.TNR}<w:sz w:val=\"22\"/><w:szCs w:val=\"22\"/></w:rPr>"
KIEU_THEM = dict(W.STYLES)
KIEU_THEM["BodyText"] = ('<w:style w:type="paragraph" w:styleId="BodyText"><w:name w:val="Body Text"/><w:basedOn w:val="Normal"/><w:qFormat/>'
                         f'<w:pPr><w:spacing w:before="0" w:after="120" w:line="300" w:lineRule="auto"/></w:pPr>{BODY_RPR}</w:style>')
for k in ("Normal", "Heading1", "Heading2", "Heading3"):   # giữ nguyên các kiểu của báo cáo gốc
    KIEU_THEM.pop(k)
KIEU_THEM["Compact"] = KIEU_THEM["Compact"].replace("<w:rPr>", f"<w:rPr>{W.TNR}", 1)
KIEU_THEM["Caption"] = KIEU_THEM["Caption"].replace("<w:rPr>", f"<w:rPr>{W.TNR}", 1)
KIEU_THEM["SourceCode"] = KIEU_THEM["SourceCode"]


SUA_CHUONG_1 = [
    ("được đối chiếu với số tính độc lập từ kho dữ liệu bằng SQL",
     "được bộ kiểm chứng tự động đối chiếu với các số do truy vấn DAX lấy về; các số này được đối chiếu độc lập với số tính bằng pandas từ các tệp CSV gốc (386 giá trị, 0 giá trị lệch)"),
    ("(ít nhất 81% ở mọi ngưỡng đã thử; với ngưỡng hiện tại",
     "(ít nhất 81% ở mọi cặp ngưỡng đã thử, khi đổi cả ngưỡng hủy và ngưỡng đúng giờ; với ngưỡng hiện tại"),
]


def dung_phan_moi(tmp: Path) -> Path:
    md = []
    for f in NGUON:
        t = f.read_text(encoding="utf-8").strip()
        if f.name == "chuong_5_tv1.md":
            t = t.replace("# Chương 5. Nạp dữ liệu staging bằng SSIS — bản nháp TV1", "# Chương 5. Nạp dữ liệu staging bằng SSIS", 1)
        md.append(t)
    noi = W.dat_do_rong_cot("\n\n".join(md) + "\n")
    (tmp / "phan_moi.md").write_text(noi, encoding="utf-8")
    ref = W.dung_tham_chieu(tmp)
    ra = tmp / "phan_moi.docx"
    subprocess.run(["pandoc", str(tmp / "phan_moi.md"), "-f", "markdown-smart-auto_identifiers", "-t", "docx", "--reference-doc", str(ref),
                    "--resource-path", str(BC), "--syntax-highlighting=none", "-o", str(ra)], check=True)
    return ra


def main():
    if not GOC_DOCX.exists():
        sys.exit(f"không thấy báo cáo gốc: {GOC_DOCX}")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        zp = zipfile.ZipFile(dung_phan_moi(tmp))
        zg = zipfile.ZipFile(GOC_DOCX)

        # ---- thân phần mới (bỏ sectPr cuối), ngắt trang trước mỗi tiêu đề chương
        dp = zp.read("word/document.xml").decode("utf-8")
        than = re.search(r"<w:body>(.*)</w:body>", dp, re.S).group(1)
        than = re.sub(r"<w:sectPr>.*?</w:sectPr>\s*$", "", than.rstrip(), flags=re.S)
        than = W.hau_xu_ly(than)
        than = than.replace('<w:pStyle w:val="Heading1" />', '<w:pStyle w:val="Heading1" /><w:pageBreakBefore />')

        # ---- quan hệ (ảnh) của phần mới: đổi mã, chép tệp
        rels_p = zp.read("word/_rels/document.xml.rels").decode("utf-8")
        rels_g = zg.read("word/_rels/document.xml.rels").decode("utf-8")
        them_rel, them_tep, anh_xa = [], {}, {}
        for m in re.finditer(r"<Relationship [^>]*/>", rels_p):
            r = m.group(0)
            rid = re.search(r'Id="([^"]+)"', r).group(1)
            dich = re.search(r'Target="([^"]+)"', r).group(1)
            if "/image" in r or "/hyperlink" in r:
                moi = "rIdGhep" + rid.replace("rId", "")
                anh_xa[rid] = moi
                if "/image" in r:
                    ten = "media/ghep_" + dich.split("/")[-1]
                    them_tep["word/" + ten] = zp.read("word/" + dich)
                    r = r.replace(f'Target="{dich}"', f'Target="{ten}"')
                them_rel.append(r.replace(f'Id="{rid}"', f'Id="{moi}"'))
        for cu, moi in sorted(anh_xa.items(), key=lambda x: -len(x[0])):
            than = re.sub(r'(r:(?:embed|id)=")%s(")' % re.escape(cu), r"\g<1>%s\g<2>" % moi, than)
        # mã duy nhất cho hình và dấu trang
        dem = iter(range(90000, 99999))
        than = re.sub(r'(<wp:docPr id=")\d+(")', lambda m: m.group(1) + str(next(dem)) + m.group(2), than)
        than = re.sub(r'(<w:bookmark(?:Start|End) [^>]*w:id=")(\d+)(")', lambda m: m.group(1) + str(int(m.group(2)) + 80000) + m.group(3), than)

        # ---- chèn vào thân gốc, trước mục "Tài liệu tham khảo"
        dg = zg.read("word/document.xml").decode("utf-8")
        vi_tri = dg.rindex("Tài liệu tham khảo</w:t>")
        bat_dau = dg.rindex("<w:p ", 0, vi_tri)
        dg_moi = dg[:bat_dau] + than + dg[bat_dau:]
        # ---- hai chỗ sửa ở Chương 1 (xem docs/report/sua_chuong_1.md); đoạn chữ nằm gọn trong một run nên thay trực tiếp được
        for cu, moi in SUA_CHUONG_1:
            assert dg_moi.count(cu) == 1, cu
            dg_moi = dg_moi.replace(cu, moi)

        # ---- kiểu, nội dung, quan hệ, cài đặt
        sg = zg.read("word/styles.xml").decode("utf-8")
        co = set(re.findall(r'w:styleId="([^"]+)"', sg))
        add = "".join(v for k, v in KIEU_THEM.items() if k not in co)
        sg = sg.replace("</w:styles>", add + "</w:styles>")
        ct = zg.read("[Content_Types].xml").decode("utf-8")
        if 'Extension="png"' not in ct:
            ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
        rels_g = rels_g.replace("</Relationships>", "".join(them_rel) + "</Relationships>")
        st = zg.read("word/settings.xml").decode("utf-8")
        if "w:updateFields" not in st:
            m = re.search(r"<w:(hdrShapeDefaults|footnotePr|endnotePr|compat)\b", st)   # updateFields phải đứng trước các phần tử này theo lược đồ
            st = st[:m.start()] + '<w:updateFields w:val="true"/>' + st[m.start():]

        thay = {"word/document.xml": dg_moi, "word/styles.xml": sg, "[Content_Types].xml": ct, "word/_rels/document.xml.rels": rels_g, "word/settings.xml": st}
        with zipfile.ZipFile(RA, "w", zipfile.ZIP_DEFLATED) as zo:
            for it in zg.infolist():
                zo.writestr(it, thay[it.filename].encode("utf-8") if it.filename in thay else zg.read(it.filename))
            for ten, nd in them_tep.items():
                zo.writestr(ten, nd)
    print("đã ghi", RA.relative_to(GOC), f"({RA.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
