# -*- coding: utf-8 -*-
"""Ve cac hinh dung trong bao cao tu du lieu va ket qua hien tai -> reports/figures/bao_cao/."""
import json
import os

import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'reports', 'figures', 'bao_cao')
NEG, POS, BLUE, GRAY = '#c0504d', '#4a9a6c', '#2f5f8f', '#8a8f98'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.axisbelow': True})


def vn(x, d=0):
    return f'{x:,.{d}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name + '.png'), dpi=200)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    read = lambda n: pd.read_csv(os.path.join(ROOT, 'data', n + '.csv'))
    df, test = read('du_lieu_sach'), read('test')
    metrics = json.load(open(os.path.join(ROOT, 'reports', 'ket_qua_chung.json'), encoding='utf-8'))
    cv = pd.read_csv(os.path.join(ROOT, 'reports', 'thu_tham_so.csv'))
    bench = pd.read_csv(os.path.join(ROOT, 'reports', 'diem_4_mo_hinh.csv'))

    with open(os.path.join(ROOT, 'reports', 'transformers', 'visobert.json'), encoding='utf-8') as f:
        viso = json.load(f)
    with open(os.path.join(ROOT, 'reports', 'transformers', 'bamibert.json'), encoding='utf-8') as f:
        bami = json.load(f)
    with open(os.path.join(ROOT, 'reports', 'transformers', 'phobert.json'), encoding='utf-8') as f:
        pho = json.load(f)
    logits = pd.read_csv(os.path.join(ROOT, 'reports', 'transformers', 'visobert_test_logits.csv'))
    assert (logits['review_id'].astype(str).values == test['review_id'].astype(str).values).all()

    # Quy trinh
    steps = ['Thu thập\ndữ liệu', 'Ẩn danh,\nlàm sạch', 'Khám phá\ndữ liệu', 'Chia tập\n70/15/15',
             'Biểu diễn\nvăn bản', 'Huấn luyện,\ntinh chỉnh', 'Đánh giá,\nphân tích lỗi', 'Dự đoán\ndữ liệu mới']
    fig, ax = plt.subplots(figsize=(9, 3.4))
    for i, s in enumerate(steps):
        r, c = divmod(i, 4)
        c = c if r == 0 else 3 - c
        x, y = c * 2.3, 1.6 - r * 1.6
        ax.add_patch(plt.Rectangle((x, y), 1.7, 1, fc='#eaf0f6', ec=BLUE, lw=1.4))
        ax.text(x + .85, y + .5, s, ha='center', va='center')
        arrow = dict(arrowstyle='->', color=BLUE, lw=1.6)
        if i < 3:
            ax.annotate('', (x + 2.3, y + .5), (x + 1.7, y + .5), arrowprops=arrow)
        elif i == 3:
            ax.annotate('', (x + .85, 1), (x + .85, y), arrowprops=arrow)
        elif i < 7:
            ax.annotate('', (x - .6, y + .5), (x, y + .5), arrowprops=arrow)
    ax.set_xlim(-.1, 8.7); ax.set_ylim(-.1, 2.7); ax.axis('off')
    save(fig, 'quy_trinh')

    # So sao
    n = df['rating'].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    bars = ax.bar(n.index.astype(str) + ' sao', n, color=[NEG] * 3 + [POS] * 2)
    ax.bar_label(bars, [f'{vn(v)}\n({vn(v / len(df) * 100, 1)}%)' for v in n], padding=2)
    ax.set_ylim(0, n.max() * 1.2); ax.set_ylabel('Số đánh giá')
    ax.yaxis.set_major_formatter(lambda v, _: vn(v))
    save(fig, 'so_sao')

    # Ty le tich cuc theo ung dung
    t = df.groupby('app_name')['label'].agg(['mean', 'size']).sort_values('mean')
    fig, ax = plt.subplots(figsize=(7.5, 3.9))
    names = [f'{a} (n = {vn(s)})' for a, s in zip(t.index, t['size'])]
    ax.barh(names, 100 - t['mean'] * 100, color=NEG, label='Tiêu cực')
    ax.barh(names, t['mean'] * 100, left=100 - t['mean'] * 100, color=POS, label='Tích cực')
    for i, m in enumerate(t['mean'] * 100):
        ax.text((100 - m) / 2, i, vn(100 - m, 1), color='white', ha='center', va='center')
        ax.text(100 - m / 2, i, vn(m, 1), color='white', ha='center', va='center')
    ax.set_xlabel('Tỷ lệ (%)'); ax.legend(ncol=2, loc='lower center', bbox_to_anchor=(.5, 1), frameon=False)
    save(fig, 'ung_dung')

    # Moi ung dung bi che ve van de gi (chi tinh cau che co nhac van de cu the)
    names = {'Van_chuyen_Va_Dat_xe': 'Vận chuyển,\nđặt xe', 'Giao_dich_Thanh_toan': 'Giao dịch,\nthanh toán',
             'Bao_mat_Va_Xac_thuc': 'Bảo mật,\nxác thực', 'Hieu_nang_Va_Loi_Ky_thuat': 'Lỗi\nkỹ thuật',
             'Dich_vu_Va_CSKH': 'Dịch vụ,\nCSKH', 'Quang_cao_Va_Thong_bao': 'Quảng cáo,\nthông báo'}
    d = df[(df['label'] == 0) & df['aspect_category'].isin(names)]
    t = pd.crosstab(d['app_name'], d['aspect_category'], normalize='index')[list(names)] * 100
    t = t.loc[['ShopeeFood', 'Grab', 'Shopee', 'ZaloPay', 'Agribank', 'MoMo', 'MB Bank', 'TikTok']]
    size = d['app_name'].value_counts()
    fig, ax = plt.subplots(figsize=(8.4, 4.1))
    ax.imshow(t, cmap='Reds', vmin=0, vmax=90, aspect='auto')
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            v = t.iat[i, j]
            ax.text(j, i, vn(v, 1), ha='center', va='center', color='white' if v > 50 else '#222222',
                    fontweight='bold' if v == t.iloc[i].max() else 'normal')
    ax.set_xticks(range(len(names)), names.values(), fontsize=10)
    ax.set_yticks(range(len(t)), [f'{k} (n = {vn(size[k])})' for k in t.index])
    ax.xaxis.tick_top(); ax.tick_params(length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    save(fig, 'van_de')

    # Do dai
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    b = np.arange(1, 82, 4)
    for l, c, name in ((0, NEG, 'Tiêu cực'), (1, POS, 'Tích cực')):
        w = df.loc[df['label'] == l, 'word_count']
        ax.hist(w, bins=b, weights=np.full(len(w), 100 / len(w)), alpha=.6, color=c,
                label=f'{name} (trung vị {vn(w.median())} từ)')
    ax.set(xlabel='Số từ trong đánh giá (không vẽ phần trên 80 từ)', ylabel='Tỷ lệ trong lớp (%)')
    ax.legend(frameon=False)
    save(fig, 'do_dai')

    # Khia canh
    asp_names = {'Trai_nghiem_Tong_the': 'Trải nghiệm tổng thể', 'Van_chuyen_Va_Dat_xe': 'Vận chuyển và đặt xe',
                 'Giao_dich_Thanh_toan': 'Giao dịch, thanh toán', 'Hieu_nang_Va_Loi_Ky_thuat': 'Hiệu năng, lỗi kỹ thuật',
                 'Bao_mat_Va_Xac_thuc': 'Bảo mật, xác thực', 'Dich_vu_Va_CSKH': 'Dịch vụ, CSKH',
                 'Quang_cao_Va_Thong_bao': 'Quảng cáo, thông báo'}
    t = pd.crosstab(df['aspect_category'].map(asp_names), df['label'])
    t = t.loc[t.sum(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    ax.barh(t.index, t[0], color=NEG, label='Tiêu cực')
    ax.barh(t.index, t[1], left=t[0], color=POS, label='Tích cực')
    for i, s in enumerate(t.sum(axis=1)):
        ax.text(s + 60, i, f'{vn(s)} ({vn(s / len(df) * 100, 1)}%)', va='center')
    ax.set_xlim(0, 8300); ax.xaxis.set_major_formatter(lambda v, _: vn(v)); ax.set_xlabel('Số đánh giá'); ax.legend(frameon=False, loc='lower right')
    save(fig, 'khia_canh')

    # Duong cong C
    cv['p'] = cv['Params'].map(json.loads)
    fig, ax = plt.subplots(figsize=(7.5, 3.5))
    for model, c in (('Linear SVM (LinearSVC)', BLUE), ('Logistic Regression', '#c98a2b')):
        for w, ls in ((None, '--'), ('balanced', '-')):
            s = cv[(cv['Model'] == model) & cv['p'].map(lambda p: p.get('class_weight') == w)].copy()
            s['C'] = s['p'].map(lambda p: p['C']); s = s.sort_values('C')
            ax.plot(s['C'], s['CV Macro F1'] * 100, ls, marker='o', color=c,
                    label=f"{'LinearSVC' if 'SVM' in model else 'Logistic Regression'}, {'có' if w else 'không'} cân bằng lớp")
    ax.set_xscale('log'); ax.set_xticks([.1, .5, 1, 2, 5], ['0,1', '0,5', '1', '2', '5']); ax.minorticks_off()
    ax.set(xlabel='Tham số C (thang log)', ylabel='Macro F1 trung bình 5-fold (%)')
    ax.yaxis.set_major_formatter(lambda v, _: vn(v, 1))
    ax.grid(axis='y', alpha=.3); ax.legend(frameon=False, fontsize=9)
    save(fig, 'tham_so_c')

    # So sanh mo hinh
    short = ['Naive Bayes', 'Logistic\nRegression', 'LinearSVC', 'Random\nForest', 'BamiBERT', 'PhoBERT', 'ViSoBERT']
    values = {'Val Macro F1': [*bench['Val Macro F1'], bami['val']['Macro F1'], pho['val']['Macro F1'], viso['val']['Macro F1']], 'Macro F1': [*bench['Macro F1'], bami['test']['Macro F1'], pho['test']['Macro F1'], viso['test']['Macro F1']]}
    fig, ax = plt.subplots(figsize=(7.5, 3.7))
    for i, (col, name, c) in enumerate((('Val Macro F1', 'Validation', GRAY), ('Macro F1', 'Test', BLUE))):
        bars = ax.bar(np.arange(7) + (i - .5) * .44, np.array(values[col]) * 100, .44, color=c, label=name)
        ax.bar_label(bars, [vn(v * 100, 2) for v in values[col]], padding=2, fontsize=7.5)
    ax.set_xticks(range(7), short); ax.set_ylim(80, 96); ax.set_ylabel('Macro F1 (%), trục từ 80')
    ax.legend(frameon=False, ncol=2, loc='upper left')
    save(fig, 'so_sanh')

    # Ma tran nham lan
    lab = ['Tiêu cực', 'Tích cực']
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.9))
    for ax, name, cm in ((axes[0], 'Logistic Regression', metrics['confusion_matrix']), (axes[1], 'ViSoBERT', viso['confusion_matrix'])):
        cm = np.array(cm)
        pct = cm / cm.sum(axis=1, keepdims=True) * 100
        ax.imshow(pct, cmap='Blues', vmin=0, vmax=100)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f'{vn(cm[i, j])}\n({vn(pct[i, j], 1)}%)', ha='center', va='center',
                        color='white' if pct[i, j] > 50 else 'black', fontsize=13)
        ax.set_xticks([0, 1], lab); ax.set_yticks([0, 1], lab)
        ax.set(xlabel='Nhãn dự đoán', ylabel='Nhãn thực tế', title=name)
    save(fig, 'nham_lan')

    # Trong so tu
    vec = joblib.load(os.path.join(ROOT, 'models', 'doi_chu_thanh_so.joblib'))
    clf = joblib.load(os.path.join(ROOT, 'models', 'mo_hinh_khen_che.joblib'))
    words, coef = vec.get_feature_names_out(), clf.coef_[0]
    o = np.argsort(coef)
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 4))
    for ax, idx, c, title in ((axes[0], o[:12][::-1], NEG, 'Nghiêng về Tiêu cực'), (axes[1], o[-12:], POS, 'Nghiêng về Tích cực')):
        ax.barh(words[idx], np.abs(coef[idx]), color=c); ax.set_title(title, fontsize=11); ax.set_xlabel('|trọng số|')
    save(fig, 'trong_so')

    # Ty le loi theo so sao
    pred = clf.predict(vec.transform(test['cleaned_content']))
    fig, ax = plt.subplots(figsize=(8, 3.7))
    viso_pred = (logits['logit_pos'] > logits['logit_neg']).astype(int).values
    for i, (name, p, c) in enumerate((('Logistic Regression', pred, GRAY), ('ViSoBERT', viso_pred, BLUE))):
        e = (p != test['label']).groupby(test['rating']).agg(['mean', 'sum', 'size'])
        bars = ax.bar(np.arange(5) + (i - .5) * .42, e['mean'] * 100, .42, color=c, label=name)
        ax.bar_label(bars, [f'{vn(m * 100, 1)}%' for m in e['mean']], padding=2, fontsize=10)
    ax.set_xticks(range(5), [f'{r} sao\n(n = {vn(k)})' for r, k in e['size'].items()])
    ax.set_ylim(0, 56); ax.set_ylabel('Tỷ lệ dự đoán sai (%)'); ax.legend(frameon=False, loc='upper left')
    save(fig, 'loi_theo_sao')


if __name__ == '__main__':
    main()
