# -*- coding: utf-8 -*-
"""Danh gia bang nguoi: tao phieu cham 200 cau va tinh do dong thuan.

Tao phieu:  python -X utf8 scripts/human_eval.py tao
Tinh diem:  python -X utf8 scripts/human_eval.py cham
"""
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'cham_tay')
KEY = os.path.join(OUT, 'ma_cau.csv')
N, SEED = 200, 2026
VIEWS = ['Khen', 'Chê', 'Không rõ']
ASPECTS = [
    ('Trải nghiệm tổng thể', 'Trai_nghiem_Tong_the', 'Khen chê chung chung, không nêu rõ vấn đề cụ thể', 'App quá tệ; Rất tốt'),
    ('Vận chuyển, đặt xe', 'Van_chuyen_Va_Dat_xe', 'Tài xế, shipper, giao hàng, ghép đơn, đặt xe', 'Giao hàng quá lâu'),
    ('Giao dịch, thanh toán', 'Giao_dich_Thanh_toan', 'Chuyển tiền, trừ tiền, hoàn tiền, phí, giá, mã giảm giá', 'Bị trừ tiền mà không nhận được'),
    ('Hiệu năng, lỗi kỹ thuật', 'Hieu_nang_Va_Loi_Ky_thuat', 'Lag, văng, treo, lỗi sau cập nhật, tốn pin', 'Vào app là bị văng ra'),
    ('Bảo mật, xác thực', 'Bao_mat_Va_Xac_thuc', 'Đăng nhập, OTP, căn cước, khuôn mặt, khóa tài khoản', 'Không nhận được mã OTP'),
    ('Dịch vụ, CSKH', 'Dich_vu_Va_CSKH', 'Tổng đài, nhân viên hỗ trợ, giải quyết khiếu nại', 'Gọi tổng đài không ai nghe'),
    ('Quảng cáo, thông báo', 'Quang_cao_Va_Thong_bao', 'Quảng cáo, thông báo làm phiền', 'Quảng cáo nhảy ra liên tục'),
]


def create():
    from openpyxl import Workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    os.makedirs(OUT, exist_ok=True)
    paths = [os.path.join(OUT, f'phieu_cham_nguoi_{k}.xlsx') for k in (1, 2)]
    if any(os.path.exists(p) for p in paths):
        sys.exit('Phieu da ton tai, khong ghi de (co the nhom da cham). Doi ten hoac xoa phieu cu truoc.')
    test = pd.read_csv(os.path.join(ROOT, 'data', 'test.csv'), dtype={'review_id': str})
    s = test.sample(N, random_state=SEED).reset_index(drop=True)
    pd.DataFrame({'STT': range(1, N + 1), 'review_id': s['review_id']}).to_csv(KEY, index=False)

    head = PatternFill('solid', fgColor='2F5F8F')
    entry = PatternFill('solid', fgColor='FFF8E1')
    line = Border(*[Side(style='thin', color='C8CDD3')] * 4)
    wrap = Alignment(wrap_text=True, vertical='top')
    mid = Alignment(horizontal='center', vertical='top', wrap_text=True)
    for k, path in enumerate(paths, 1):
        wb = Workbook()
        g = wb.active
        g.title = 'Hướng dẫn'
        g.column_dimensions['A'].width, g.column_dimensions['B'].width, g.column_dimensions['C'].width = 28, 58, 36
        rows = [('PHIẾU CHẤM TAY – NGƯỜI ' + str(k),), ('Họ tên người chấm:', ''), ('Đã chấm quan điểm:', f"=COUNTA('Chấm điểm'!D2:D{N + 1})&\"/{N}\""),
                ('Đã chấm khía cạnh:', f"=COUNTA('Chấm điểm'!E2:E{N + 1})&\"/{N}\""), (),
                ('CÁCH CHẤM',), ('1. Chỉ đọc nội dung',  'Không tra số sao, không chạy thử trên demo.'),
                ('2. Chấm độc lập', 'Không trao đổi với bạn chấm phiếu còn lại cho tới khi cả hai xong.'),
                ('3. Chọn từ danh sách', 'Sang trang "Chấm điểm", bấm vào ô màu vàng rồi chọn. Điền đủ cả hai cột.'), (),
                ('QUAN ĐIỂM', 'Khi nào chọn'), ('Khen', 'Nhìn chung người viết hài lòng, kể cả có góp ý nhỏ'),
                ('Chê', 'Nhìn chung người viết không hài lòng, hoặc chỉ phàn nàn, báo lỗi'),
                ('Không rõ', 'Khen chê ngang nhau, câu vô nghĩa, hoặc chỉ hỏi hay đề xuất mà không khen chê'), (),
                ('KHÍA CẠNH', 'Chọn vấn đề chính được nhắc tới', 'Ví dụ')] + [(a, d, e) for a, _, d, e in ASPECTS]
        for r in rows:
            g.append(list(r))
        for row in g.iter_rows():
            for c in row:
                c.alignment = wrap
                if c.column == 1:
                    c.font = Font(bold=True)
        g['A1'].font = Font(bold=True, size=15)
        g['B2'].fill = entry
        for r in range(1, g.max_row + 1):
            if g.cell(r, 1).value in ('CÁCH CHẤM', 'QUAN ĐIỂM', 'KHÍA CẠNH'):
                for c in range(1, 4):
                    g.cell(r, c).fill, g.cell(r, c).font = head, Font(bold=True, color='FFFFFF')

        w = wb.create_sheet('Chấm điểm')
        w.append(['STT', 'Ứng dụng', 'Nội dung đánh giá', 'Quan điểm', 'Khía cạnh', 'Ghi chú'])
        for i, (app, text) in enumerate(zip(s['app_name'], s['content']), 1):
            w.append([i, app, None, None, None, None])
            cell = w.cell(i + 1, 3)
            cell.value, cell.data_type = str(text), 's'  # khong de Excel hieu nham thanh cong thuc
            lines = sum(len(p) // 62 + 1 for p in str(text).split('\n'))
            w.row_dimensions[i + 1].height = min(max(20, 15.5 * lines + 4), 400)
        for col, width in zip('ABCDEF', (6, 13, 68, 14, 26, 26)):
            w.column_dimensions[col].width = width
        for row in w.iter_rows(min_row=1, max_row=N + 1, max_col=6):
            for c in row:
                c.border, c.alignment = line, wrap if c.column in (3, 6) else mid
                if c.row == 1:
                    c.fill, c.font = head, Font(bold=True, color='FFFFFF')
                elif c.column in (4, 5):
                    c.fill = entry
        for col, formula in (('D', '"' + ','.join(VIEWS) + '"'), ('E', f"'Hướng dẫn'!$A${g.max_row - 6}:$A${g.max_row}")):
            dv = DataValidation(type='list', formula1=formula, allow_blank=True, showErrorMessage=True,
                                errorTitle='Chọn từ danh sách', error='Hãy chọn một giá trị trong danh sách.')
            w.add_data_validation(dv)
            dv.add(f'{col}2:{col}{N + 1}')
        w.conditional_formatting.add(f'D2:E{N + 1}', FormulaRule(formula=['D2<>""'], fill=PatternFill('solid', bgColor='E3F1E7')))
        w.freeze_panes = 'D2'
        w.page_setup.orientation, w.page_setup.fitToWidth, w.page_setup.fitToHeight = 'landscape', 1, 0
        w.sheet_properties.pageSetUpPr.fitToPage = True
        w.print_title_rows = '1:1'
        wb.save(path)
        print('Da tao', path)


def score():
    import joblib
    from sklearn.metrics import cohen_kappa_score

    key = pd.read_csv(KEY, dtype={'review_id': str})
    test = pd.read_csv(os.path.join(ROOT, 'data', 'test.csv'), dtype={'review_id': str})
    d = key.merge(test, on='review_id', how='left', validate='1:1')
    if d['label'].isna().any():
        sys.exit('Tap Test da thay doi so voi luc tao phieu, can tao lai phieu.')
    for k in (1, 2):
        p = pd.read_excel(os.path.join(OUT, f'phieu_cham_nguoi_{k}.xlsx'), sheet_name='Chấm điểm')
        assert (p['STT'] == d['STT']).all(), f'Phieu {k} bi doi thu tu dong'
        d[f'v{k}'], d[f'a{k}'] = p['Quan điểm'], p['Khía cạnh']
        for c, allowed in ((f'v{k}', VIEWS), (f'a{k}', [a[0] for a in ASPECTS])):
            bad = d[~d[c].isin(allowed)]
            if len(bad):
                sys.exit(f"Phieu {k}, cot {c}: con {len(bad)} cau trong hoac sai gia tri, STT {bad['STT'].head(10).tolist()}")

    load = lambda n: joblib.load(os.path.join(ROOT, 'models', n + '.joblib'))
    x = load('tfidf_vectorizer').transform(d['cleaned_content'])
    name = {0: 'Chê', 1: 'Khen'}
    d['mo_hinh'] = [name[i] for i in load('best_sentiment_model').predict(x)]
    d['nhan'] = d['label'].map(name)
    d['mo_hinh_kc'] = pd.Series(load('best_aspect_model').predict(x)).map({c: a for a, c, *_ in ASPECTS})
    d['luat_kc'] = d['aspect_category'].map({c: a for a, c, *_ in ASPECTS})

    def agree(a, b):
        return {'n': len(a), 'dong_y': round(float((a == b).mean()), 4) if len(a) else None}

    # Dap an nguoi: cau ca hai cung chon khen hoac cung chon che
    clear = d[(d['v1'] == d['v2']) & (d['v1'] != 'Không rõ')]
    same = d[d['a1'] == d['a2']]
    res = {
        'quan_diem': {'hai_nguoi': {**agree(d['v1'], d['v2']), 'kappa': round(cohen_kappa_score(d['v1'], d['v2']), 4)},
                      'so_cau_khong_ro': int(((d['v1'] == 'Không rõ') | (d['v2'] == 'Không rõ')).sum()),
                      'mo_hinh_voi_nguoi': agree(clear['mo_hinh'], clear['v1']),
                      'nhan_du_lieu_voi_nguoi': agree(clear['nhan'], clear['v1'])},
        'khia_canh': {'hai_nguoi': {**agree(d['a1'], d['a2']), 'kappa': round(cohen_kappa_score(d['a1'], d['a2']), 4)},
                      'mo_hinh_voi_nguoi': agree(same['mo_hinh_kc'], same['a1']),
                      'luat_tu_khoa_voi_nguoi': agree(same['luat_kc'], same['a1'])}}
    with open(os.path.join(ROOT, 'reports', 'danh_gia_nguoi.json'), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    {'tao': create, 'cham': score}.get(sys.argv[1] if len(sys.argv) > 1 else '', lambda: sys.exit(__doc__))()
