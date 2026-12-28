# -*- coding: utf-8 -*-
"""Tao bao cao Word tu mau bia cua giang vien va reports/bao_cao_noi_dung.md.

Chay: python scripts/ve_hinh_bao_cao.py, roi python scripts/tao_bao_cao.py
Muc luc la truong cua Word: mo tep, Ctrl+A roi F9 de cap nhat.
"""
import copy
import os
import re
import subprocess
import tempfile

import docx
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, 'reports', 'figures', 'bao_cao')
OUT = os.path.join(ROOT, 'reports', 'BAO_CAO_HOC_MAY_NHOM_12.docx')
TITLE = 'PHÂN TÍCH QUAN ĐIỂM PHẢN HỒI CỦA NGƯỜI DÙNG VỀ ỨNG DỤNG DI ĐỘNG'
MEMBERS = [('DTC235200647', 'Lê Hồng Sơn', 'Tiền xử lý dữ liệu, lựa chọn mô hình (nhóm trưởng)'),
           ('DTC235200483', 'Lưu Thị Khánh Ly', 'Thu thập dữ liệu, khám phá dữ liệu (EDA)'),
           ('DTC235200645', 'Ngô Thị Sinh', 'Đánh giá mô hình'),
           ('DTC235200811', 'Nguyễn Thanh Tùng', 'Triển khai bài toán')]
WIDTH = 15.5  # cm, be rong vung chu cua mau


def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(k.replace('_', ':')), str(v))
    return e


def text_of(p):
    return ''.join(t.text or '' for t in p.iter(qn('w:t')))


def set_text(p, text):
    """Thay chu trong doan, giu dinh dang cua run dau tien co chu."""
    ts = list(p.iter(qn('w:t')))
    ts[0].text = text
    ts[0].set(qn('xml:space'), 'preserve')
    for t in ts[1:]:
        t.text = ''


def resize(p, pt):
    for tag in ('w:sz', 'w:szCs'):
        for s in p.iter(qn(tag)):
            s.set(qn('w:val'), str(pt * 2))


def fill_covers(doc):
    # Bo o ghi chu "Mau 1/2/3"
    for pict in list(doc.element.body.iter(qn('w:pict'))):
        box = pict.find('.//' + qn('w:txbxContent'))
        if box is not None and re.fullmatch(r'\s*Mẫu \d\s*', text_of(box)):
            pict.getparent().remove(pict)
    # Bia ngoai nam trong text box
    box = next(b for b in doc.element.body.iter(qn('w:txbxContent')) if 'TÊN ĐỀ TÀI' in text_of(b))
    blanks = [p for p in box.findall(qn('w:p')) if not text_of(p).strip()]
    for p in blanks[-len(MEMBERS) - 1:]:  # bu cho cac dong ten them vao
        box.remove(p)
    for p in box.findall(qn('w:p')):
        s = text_of(p)
        if 'BÁO CÁO BÀI TẬP' in s:
            pr = p.get_or_add_pPr()
            for j in pr.findall(qn('w:jc')) + pr.findall(qn('w:ind')):
                pr.remove(j)
            pr.jc_val = AL.CENTER
            set_text(p, 'BÁO CÁO KẾT THÚC HỌC PHẦN')
        if 'TÊN SINH VIÊN' in s:
            last = p
            for j, m in enumerate(MEMBERS):
                q = p if j == 0 else copy.deepcopy(p)
                set_text(q, m[1].upper())
                if j:
                    last.addnext(q)
                last = q
        elif 'TÊN ĐỀ TÀI' in s:
            set_text(p, TITLE)
            resize(p, 20)
        elif 'MÔN:' in s:
            set_text(p, 'MÔN: HỌC MÁY')
        elif 'THÁI NGUYÊN, NĂM' in s:
            set_text(p, 'THÁI NGUYÊN, NĂM 2026')
    # Bia trong
    def find(s):
        return next(p for p in doc.paragraphs if s in p.text)
    set_text(find('KHOA …')._p, 'KHOA CÔNG NGHỆ THÔNG TIN')
    set_text(find('Ngành')._p, 'Ngành Công nghệ thông tin')
    title = find('Đề tài:')
    ps = doc.paragraphs
    k = next(i for i, p in enumerate(ps) if 'Đề tài:' in p.text)
    title = next(p for p in ps[k + 1:] if p.text.strip())
    set_text(title._p, TITLE)
    resize(title._p, 18)
    set_text(find('Thái Nguyên, năm')._p, 'Thái Nguyên, năm 2026')
    old = [find('Sinh viên thực hiện'), find('Lớp'), find('Giảng viên hướng dẫn')]
    rows = [('Sinh viên thực hiện:', MEMBERS[0][1].upper())] + [('', m[1].upper()) for m in MEMBERS[1:]] + \
           [('Nhóm:', '12'), ('Lớp:', 'CNTT K22B'), ('Giảng viên hướng dẫn:', 'HÀ THỊ THANH')]
    for left, right in rows:
        q = old[0].insert_paragraph_before(style='Normal')
        q._p.remove(q._p.pPr)
        q._p.insert(0, copy.deepcopy(old[0]._p.pPr))  # giu khung vien (vien doan) cua mau
        for x in q._p.pPr.findall(qn('w:tabs')):
            q._p.pPr.remove(x)
        q.alignment = AL.LEFT
        q.paragraph_format.first_line_indent = Cm(0)
        for x in (2.5, 7.5):
            q.paragraph_format.tab_stops.add_tab_stop(Cm(x))
        r = q.add_run(f'\t{left}\t{right}')
        r.font.name, r.font.size = 'Times New Roman', Pt(13)
    for p in old:
        p._p.getparent().remove(p._p)
    # Bot dong trong de bia trong nam gon mot trang
    ps = doc.paragraphs
    a = next(i for i, p in enumerate(ps) if 'BÁO CÁO BÀI TẬP NHÓM' in p.text)
    b = next(i for i, p in enumerate(ps) if 'Thái Nguyên, năm' in p.text)
    s = next(i for i, p in enumerate(ps) if 'Sinh viên thực hiện' in p.text)
    for group in (ps[a:s], ps[s:b]):
        for p in [x for x in group if not x.text.strip()][-3:]:
            p._p.getparent().remove(p._p)
    # Ten loai bao cao tren bia trong, tach hai dong
    kind = find('BÁO CÁO BÀI TẬP NHÓM')._p
    second = copy.deepcopy(kind)
    set_text(kind, 'BÁO CÁO KẾT THÚC HỌC PHẦN')
    set_text(second, 'HỌC MÁY')
    kind.addnext(second)


def setup_styles(doc):
    names = {s.name for s in doc.styles}

    def style(name, size, bold=False, italic=False, before=0, after=6, line=1.4, align=AL.JUSTIFY, indent=0, keep=False):
        s = doc.styles[name] if name in names else doc.styles.add_style(name, 1)
        s.font.name, s.font.size, s.font.bold, s.font.italic = 'Times New Roman', Pt(size), bold, italic
        s.font.color.rgb = RGBColor(0, 0, 0)
        s.font.all_caps = False
        rf = s.element.get_or_add_rPr().find(qn('w:rFonts'))
        for k in list(rf.attrib):
            if 'heme' in k:
                del rf.attrib[k]
        for a in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
            rf.set(qn(a), 'Times New Roman')
        f = s.paragraph_format
        f.space_before, f.space_after, f.line_spacing, f.alignment = Pt(before), Pt(after), line, align
        f.first_line_indent, f.left_indent, f.keep_with_next = Cm(indent), Cm(0), keep
        return s

    style('Heading 1', 15, True, before=6, after=10, align=AL.LEFT, keep=True, line=1.2)
    style('Heading 2', 14, True, before=12, after=6, align=AL.LEFT, keep=True, line=1.2)
    style('Heading 3', 13, True, True, before=8, after=4, align=AL.LEFT, keep=True, line=1.2)
    style('NoiDung', 13, indent=1)
    style('DanhSach', 13, after=3)
    style('ChuBang', 11, after=2, line=1.1, align=AL.LEFT)
    style('TenBang', 12, True, before=8, after=4, line=1.1, align=AL.CENTER, keep=True)
    style('TenHinh', 12, False, True, before=2, after=10, line=1.1, align=AL.CENTER)
    style('Hinh', 13, before=6, after=2, line=1.0, align=AL.CENTER, keep=True)
    style('TaiLieu', 13, after=4, line=1.15, align=AL.LEFT)
    for name, left in (('toc 1', 0), ('toc 2', .8), ('toc 3', 1.6)):
        s = style(name, 12, name == 'toc 1', after=0, line=1.0, align=AL.LEFT)
        s.paragraph_format.left_indent = Cm(left)
        s.paragraph_format.tab_stops.clear_all()
        s.paragraph_format.tab_stops.add_tab_stop(Cm(WIDTH), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)


def inline(p, text, bold=False):
    for part in re.split(r'(\*\*.+?\*\*|`.+?`|\$.+?\$)', text):
        if part.startswith('**'):
            inline(p, part[2:-2], True)
        elif part.startswith('$'):
            base, sub = part.strip('$').split('_')
            p.add_run(base)
            p.add_run(sub).font.subscript = True
        elif part:
            code = part.startswith('`')
            r = p.add_run(part.strip('`'))
            r.bold = bold or None
            if code:
                r.font.name = 'Consolas'
                r.font.size = Pt(p.style.font.size.pt - 1.5)
    return p


def field(p, code, placeholder=''):
    for kind in ('begin', None, 'separate', 'text', 'end'):
        r = p.add_run(placeholder if kind == 'text' else '')
        if kind in ('begin', 'separate', 'end'):
            r._r.append(el('w:fldChar', w_fldCharType=kind))
        elif kind is None:
            t = el('w:instrText')
            t.set(qn('xml:space'), 'preserve')
            t.text = code
            r._r.append(t)


def make_table(doc, rows, weights=None):
    cols = len(rows[0])
    if weights is None:
        weights = []
        for c in range(cols):
            cells = [re.sub(r'[*`]', '', r[c]) for r in rows]
            word = max((len(w) for x in cells for w in x.split()), default=1)
            weights.append(max(min(max(map(len, cells)), 60), 2 * word, 11) ** .75)
    widths = [WIDTH * w / sum(weights) for w in weights]
    t = doc.add_table(rows=len(rows), cols=cols)
    borders = el('w:tblBorders')
    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        borders.append(el(f'w:{side}', w_val='single', w_sz=4, w_space=0, w_color='808080'))
    layout = t._tbl.tblPr.find(qn('w:tblLayout'))
    t._tbl.tblPr.append(borders) if layout is None else layout.addprevious(borders)
    t.alignment, t.autofit = 1, False
    numeric = [all(re.fullmatch(r'[-+\d.,%± ]*', r[c].replace('*', '')) for r in rows[1:]) for c in range(cols)]
    for i, row in enumerate(rows):
        pr = t.rows[i]._tr.get_or_add_trPr()
        pr.append(el('w:cantSplit'))
        if i == 0:
            pr.append(el('w:tblHeader'))
        for c, value in enumerate(row):
            cell = t.cell(i, c)
            cell.width = Cm(widths[c])
            if i == 0:
                cell._tc.get_or_add_tcPr().append(el('w:shd', w_val='clear', w_color='auto', w_fill='E7ECF2'))
            cell.vertical_alignment = 1
            p = cell.paragraphs[0]
            p.style = doc.styles['ChuBang']
            p.paragraph_format.space_before = Pt(2)
            inline(p, value, bold=i == 0)
            if i == 0 or numeric[c]:
                p.alignment = AL.CENTER
            if i < len(rows) - 1:
                p.paragraph_format.keep_with_next = True
    for c, w in enumerate(widths):
        t.columns[c].width = Cm(w)
    doc.add_paragraph(style='ChuBang')
    return t


def formulas(items):
    """LaTeX -> cong thuc Word (OMML) qua pandoc."""
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, 'f.md'), os.path.join(d, 'f.docx')
        with open(src, 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(f'$${x}$$' for x in items))
        subprocess.run(['pandoc', src, '-o', out], check=True)
        return [copy.deepcopy(m) for m in docx.Document(out).element.body.iter(qn('m:oMathPara'))]


def body(doc, md):
    blocks = [b.strip() for b in re.split(r'\n\s*\n', md.strip())]
    tex = [b[2:-2] for b in blocks if b.startswith('$$')]
    maths = formulas(tex)
    assert len(maths) == len(tex)
    maths = iter(maths)
    first, refs = True, False
    for b in blocks:
        if b.startswith('#'):
            n = len(b) - len(b.lstrip('#'))
            title = b.lstrip('# ')
            refs = title == 'Tài liệu tham khảo'
            p = doc.add_paragraph(title.upper() if refs else title, style=f'Heading {n}')
            p.paragraph_format.page_break_before = n == 1 and not first and title != 'Kết luận'
            if title == 'Kết luận':
                p.paragraph_format.space_before = Pt(16)
            first = False
        elif b.startswith('!['):
            cap, name, w = b[2:-1].split('|')
            p = doc.add_paragraph(style='Hinh')
            p.add_run().add_picture(os.path.join(FIG, name + '.png'), width=Cm(float(w)))
            p._p.find('.//' + qn('wp:docPr')).set('descr', cap)
            doc.add_paragraph(cap, style='TenHinh')
        elif b.startswith('$$'):
            p = doc.add_paragraph(style='Hinh')
            p.paragraph_format.keep_with_next = False
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(12)
            p._p.append(next(maths))
        elif b.startswith('|'):
            make_table(doc, [[c.strip() for c in l.strip()[1:-1].split('|')]
                             for l in b.split('\n') if not re.match(r'^\|[-|]+\|$', l.strip())])
        elif re.match(r'Bảng \d\.\d+\. ', b):
            doc.add_paragraph(b, style='TenBang')
        elif re.match(r'(- |\d\. )', b):
            for l in b.split('\n'):
                num = re.match(r'(\d\.) (.*)', l)
                p = doc.add_paragraph(style='DanhSach')
                p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(1.3), Cm(-.6)
                p.paragraph_format.tab_stops.add_tab_stop(Cm(1.3))
                inline(p, f'{num[1]}\t{num[2]}' if num else '–\t' + l[2:])
        else:
            p = inline(doc.add_paragraph(style='TaiLieu' if refs else 'NoiDung'), b)
            p.paragraph_format.keep_with_next = b.endswith(('**', ':')) or None


def main():
    doc = docx.Document(os.path.join(ROOT, 'reports', 'mau', 'mau_bia_bao_cao.docx'))
    fill_covers(doc)
    setup_styles(doc)
    # Giu tieu de muc luc cua mau, thay cac dong vi du bang muc luc tu dong
    ps = doc.paragraphs
    i = next(k for k, p in enumerate(ps) if p.text.strip() == 'Trang')
    for p in ps[i + 1:]:
        p._p.getparent().remove(p._p)
    field(doc.add_paragraph(style='toc 1'), r'TOC \o "1-3" \h \z \b NoiDung', 'Nhấn Ctrl+A rồi F9 để cập nhật mục lục')

    p = doc.add_paragraph('BẢNG PHÂN CÔNG NHIỆM VỤ', style='TenBang')
    p.paragraph_format.page_break_before = True
    t = make_table(doc, [['STT', 'Mã sinh viên', 'Họ và tên', 'Nhiệm vụ', 'Mức độ hoàn thành (%)', 'Ký xác nhận']] +
                   [[str(k), *m, '100', m[1]] for k, m in enumerate(MEMBERS, 1)], weights=[1.2, 3.2, 3.2, 3.9, 2, 2])
    for row in t.rows[1:]:
        row.height = Cm(1.4)

    # Phan noi dung danh so trang tu 1; bia va muc luc khong danh so
    sec = doc.add_section(WD_SECTION.NEW_PAGE)
    sec.footer.is_linked_to_previous = False
    for f in (doc.sections[0].footer, sec.footer):
        for child in list(f._element):
            f._element.remove(child)
        f.add_paragraph()
    fp = sec.footer.paragraphs[0]
    fp.alignment = AL.CENTER
    field(fp, 'PAGE', '1')
    for r in fp.runs:
        r.font.name, r.font.size = 'Times New Roman', Pt(12)
    for old in sec._sectPr.findall(qn('w:pgNumType')):
        sec._sectPr.remove(old)
    num, cols = el('w:pgNumType', w_start=1), sec._sectPr.find(qn('w:cols'))
    if cols is None:
        sec._sectPr.append(num)
    else:
        cols.addprevious(num)

    with open(os.path.join(ROOT, 'reports', 'bao_cao_noi_dung.md'), encoding='utf-8') as f:
        n = len(doc.paragraphs)
        body(doc, f.read())
    # Muc luc chi lay phan noi dung, khong lay tieu de tren bia
    ps = doc.paragraphs
    ps[n]._p.insert(1, el('w:bookmarkStart', w_id=900, w_name='NoiDung'))
    ps[-1]._p.append(el('w:bookmarkEnd', w_id=900))
    doc.core_properties.title, doc.core_properties.author = TITLE, 'Nhóm 12'
    doc.save(OUT)
    print('Da luu', OUT)


if __name__ == '__main__':
    main()
