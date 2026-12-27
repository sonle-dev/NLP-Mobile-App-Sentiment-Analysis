# -*- coding: utf-8 -*-
"""Demo: phan tich quan diem danh gia ung dung di dong (Nhom 12).

Chay: streamlit run app.py
Moi xu ly dien ra tren may nay, khong gui noi dung di dau.
"""
import json
import os
import sys

import altair as alt
import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import nghi_ngo  # noqa: E402
from clean_reviews import normalize_content, preprocess_text  # noqa: E402

NEG, POS, UNK = 'Tiêu cực', 'Tích cực', 'Không đủ thông tin'
COLOR = {NEG: '#c0504d', POS: '#3d8b5f', UNK: '#9aa0a8'}
ASPECTS = {'Trai_nghiem_Tong_the': 'Trải nghiệm tổng thể', 'Van_chuyen_Va_Dat_xe': 'Vận chuyển, đặt xe',
           'Giao_dich_Thanh_toan': 'Giao dịch, thanh toán', 'Hieu_nang_Va_Loi_Ky_thuat': 'Hiệu năng, lỗi kỹ thuật',
           'Bao_mat_Va_Xac_thuc': 'Bảo mật, xác thực', 'Dich_vu_Va_CSKH': 'Dịch vụ, CSKH',
           'Quang_cao_Va_Thong_bao': 'Quảng cáo, thông báo'}
EXAMPLES = ['App chuyển tiền rất nhanh, giao diện mới mượt mà dễ dùng lắm!',
            'Bị trừ tiền 500k mà bên kia ko nhận đc, gọi tổng đài mãi k ai bắt máy',
            'Tài xế giao hàng quá lâu, đồ ăn nguội ngắt',
            'App tốt nhưng dạo này hay bị lỗi, vào không được']
MAX_ROWS = 20000


def vn(x, digits=0):
    return f'{x:,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def scale(values):
    shown = [k for k in COLOR if k in set(values)]
    return alt.Scale(domain=shown, range=[COLOR[k] for k in shown])


@st.cache_resource
def load_models():
    load = lambda n: joblib.load(os.path.join(ROOT, 'models', n + '.joblib'))
    return load('tfidf_vectorizer'), load('best_sentiment_model'), load('best_aspect_model')


@st.cache_data
def load_data():
    df = pd.read_csv(os.path.join(ROOT, 'data', 'app_reviews_cleaned.csv'))
    df['Quan điểm'] = df['label'].map({0: NEG, 1: POS})
    df['Khía cạnh'] = df['aspect_category'].map(ASPECTS)
    return df


@st.cache_data
def load_results():
    with open(os.path.join(ROOT, 'reports', 'metrics.json'), encoding='utf-8') as f:
        metrics = json.load(f)
    return metrics, pd.read_csv(os.path.join(ROOT, 'reports', 'model_benchmark_results.csv'))


@st.cache_data
def load_doubt():
    with open(os.path.join(ROOT, 'reports', 'nghi_ngo.json'), encoding='utf-8') as f:
        info = json.load(f)
    df = nghi_ngo.load('test')
    df['Độ chắc'] = df['m'].abs()
    df['Máy đoán'] = np.where(df['m'] > 0, POS, NEG)
    df['Nhãn'] = df['label'].map({0: NEG, 1: POS})
    return info, df


@st.cache_data(show_spinner='Đang phân tích…')
def predict(texts):
    vec, clf, asp = load_models()
    clean = [preprocess_text(normalize_content(str(t))) for t in texts]
    x = vec.transform(clean)
    score = clf.decision_function(x)
    known = np.asarray(x.getnnz(axis=1)) > 0
    label = np.where(score > 0, POS, NEG)
    return pd.DataFrame({'Nội dung': list(texts), 'Quan điểm': np.where(known, label, UNK),
                         'Khía cạnh': np.where(known, [ASPECTS[a] for a in asp.predict(x)], UNK),
                         'Điểm': np.where(known, score.round(2), 0.0), 'Sau chuẩn hóa': clean})


def word_weights(clean):
    vec, clf, _ = load_models()
    x = vec.transform([clean])
    w = x.data * clf.coef_[0][x.indices]
    t = pd.DataFrame({'Từ': vec.get_feature_names_out()[x.indices], 'Đóng góp': w})
    t = t.reindex(t['Đóng góp'].abs().sort_values(ascending=False).index).head(10)
    return t.assign(**{'Quan điểm': np.where(t['Đóng góp'] > 0, POS, NEG)})


def aspect_chart(df):
    n = df.groupby(['Khía cạnh', 'Quan điểm']).size().reset_index(name='Số đánh giá')
    return alt.Chart(n).mark_bar().encode(
        x=alt.X('Số đánh giá:Q', title='Số đánh giá', axis=alt.Axis(tickCount=6, labelExpr="replace(datum.label, ',', '.')")), y=alt.Y('Khía cạnh:N', sort='-x', title=None, axis=alt.Axis(labelLimit=220, labelOverlap=False)),
        color=alt.Color('Quan điểm:N', scale=scale(n['Quan điểm']), legend=alt.Legend(orient='top', title=None)),
        tooltip=['Khía cạnh', 'Quan điểm', 'Số đánh giá']).properties(height=70 + 34 * n['Khía cạnh'].nunique())


def summary(df):
    known = df[df['Quan điểm'] != UNK]
    neg = known[known['Quan điểm'] == NEG]
    a, b, c = st.columns(3)
    a.metric('Số đánh giá', vn(len(df)))
    b.metric('Tỷ lệ tiêu cực', f'{vn(len(neg) / max(len(known), 1) * 100, 1)}%')
    specific = neg[neg['Khía cạnh'] != ASPECTS['Trai_nghiem_Tong_the']]
    c.metric('Vấn đề bị chê nhiều nhất', specific['Khía cạnh'].mode().iat[0] if len(specific) else 'Chưa có')
    st.altair_chart(aspect_chart(df), width='stretch')


def tab_single():
    if 'text' not in st.session_state:
        st.session_state.text = EXAMPLES[1]
    st.caption('Chọn câu mẫu hoặc tự nhập một đánh giá:')
    cols = st.columns(len(EXAMPLES))
    for i, (col, ex) in enumerate(zip(cols, EXAMPLES)):
        if col.button(ex, key=f'ex{i}', width='stretch'):
            st.session_state.text = ex
    text = st.text_area('Nội dung đánh giá', key='text', height=100, max_chars=3000)
    if not text.strip():
        st.info('Nhập một đánh giá để xem kết quả.')
        return
    r = predict([text]).iloc[0]
    if r['Quan điểm'] == UNK:
        st.warning('Mô hình chưa từng gặp các từ trong câu này nên không đủ thông tin để phân loại.')
        return
    a, b = st.columns(2)
    a.metric('Quan điểm', r['Quan điểm'])
    b.metric('Vấn đề được nhắc đến', r['Khía cạnh'])
    if abs(r['Điểm']) < load_doubt()[0]['logistic']['nguong']:
        st.warning('**Cần người đọc.** Câu này nằm gần ranh giới giữa khen và chê nên máy không chắc.')
    star = st.radio('Người dùng chấm mấy sao? (không bắt buộc)', ['Không nhập', 1, 2, 3, 4, 5], horizontal=True)
    if star != 'Không nhập' and (star >= 4) != (r['Quan điểm'] == POS):
        st.error(f'**Sao và chữ không khớp.** Người dùng chấm {star} sao nhưng máy đọc nội dung thấy {r["Quan điểm"].lower()}. Nên xem lại.')
    st.subheader('Vì sao mô hình kết luận như vậy?')
    words = word_weights(r['Sau chuẩn hóa'])
    st.altair_chart(alt.Chart(words).mark_bar().encode(
        x=alt.X('Đóng góp:Q', title='← nghiêng về Tiêu cực      |      nghiêng về Tích cực →'),
        y=alt.Y('Từ:N', sort=None, title=None, axis=alt.Axis(labelLimit=220)),
        color=alt.Color('Quan điểm:N', scale=scale(words['Quan điểm']), legend=None),
        tooltip=['Từ', alt.Tooltip('Đóng góp:Q', format='.2f')]).properties(height=300), width='stretch')
    st.caption(f'Văn bản sau chuẩn hóa: {r["Sau chuẩn hóa"]}')


def tab_file():
    st.write('Tải lên tệp CSV hoặc Excel có một cột chứa nội dung đánh giá. Dữ liệu chỉ được xử lý trên máy này.')
    up = st.file_uploader('Tệp đánh giá', type=['csv', 'xlsx'])
    if up is None:
        sample = load_data()[['app_name', 'content']].sample(200, random_state=42)
        st.download_button('Tải tệp mẫu (200 đánh giá)', sample.to_csv(index=False).encode('utf-8-sig'), 'danh_gia_mau.csv', 'text/csv')
        return
    try:
        df = pd.read_csv(up) if up.name.lower().endswith('.csv') else pd.read_excel(up)
    except Exception:
        st.error('Không đọc được tệp. Hãy kiểm tra tệp là CSV (UTF-8) hoặc Excel hợp lệ.')
        return
    cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
    if df.empty or not cols:
        st.error('Tệp không có cột văn bản nào.')
        return
    guess = next((i for i, c in enumerate(cols) if str(c).lower() in ('content', 'review', 'nội dung', 'noi_dung', 'text')), 0)
    col = st.selectbox('Cột chứa nội dung', cols, index=guess)
    texts = df[col].dropna().astype(str)
    texts = texts[texts.str.strip() != '']
    if texts.empty:
        st.error('Cột này không có nội dung.')
        return
    if len(texts) > MAX_ROWS:
        st.warning(f'Tệp có {vn(len(texts))} dòng, demo chỉ phân tích {vn(MAX_ROWS)} dòng đầu.')
        texts = texts.head(MAX_ROWS)
    out = predict(texts.tolist())
    summary(out)
    st.subheader('Nên đọc trước: chê rõ nhất')
    top = out[out['Quan điểm'] == NEG].sort_values('Điểm').head(20)
    st.dataframe(top[['Nội dung', 'Khía cạnh', 'Điểm']], hide_index=True, width='stretch')
    st.download_button('Tải kết quả (CSV)', out.drop(columns='Sau chuẩn hóa').to_csv(index=False).encode('utf-8-sig'),
                       'ket_qua_phan_tich.csv', 'text/csv')


def tab_data():
    df = load_data()
    app = st.selectbox('Ứng dụng', ['Tất cả'] + sorted(df['app_name'].unique()))
    part = df if app == 'Tất cả' else df[df['app_name'] == app]
    summary(part)
    st.caption('Đây là tỷ lệ trong mẫu nhóm thu thập, không đại diện cho toàn bộ người dùng của ứng dụng.')
    asp = st.selectbox('Đọc đánh giá tiêu cực về', sorted(part['Khía cạnh'].unique()))
    rows = part[(part['Khía cạnh'] == asp) & (part['label'] == 0)].sort_values('review_date', ascending=False).head(50)
    st.dataframe(rows[['app_name', 'rating', 'content']].rename(columns={'app_name': 'Ứng dụng', 'rating': 'Số sao', 'content': 'Nội dung'}),
                 hide_index=True, width='stretch')


def tab_doubt():
    info, df = load_doubt()
    st.write(f'ViSoBERT trên {vn(len(df))} đánh giá của tập Test, là những câu mô hình chưa từng học. '
             'Câu nào máy không chắc thì chuyển cho người đọc.')
    levels = {f"{round(x['muc'] * 100)}%": x for x in info['cac_muc']}
    pick = st.select_slider('Chuyển khoảng bao nhiêu phần trăm câu khó nhất cho người đọc?', list(levels), value='10%')
    now, base = levels[pick], levels['0%']
    keep = df['Độ chắc'] >= now['nguong']
    a, b, c, d = st.columns(4)
    a.metric('Máy tự trả lời', f"{vn(keep.mean() * 100, 1)}%")
    b.metric('Người đọc', f'{vn((~keep).sum())} câu')
    c.metric('Tỷ lệ máy trả lời sai', f"{vn(df['sai'][keep].mean() * 100, 2)}%",
             None if pick == '0%' else f"{vn((now['ty_le_sai'] - base['ty_le_sai']) * 100, 2)} điểm %", delta_color='inverse')
    d.metric('Số lỗi chặn được', f"{(df['sai'] & ~keep).sum()}/{df['sai'].sum()}")
    lech = (df['rating'] >= 4) != (df['m'] > 0)
    groups = {'Bốc ngẫu nhiên 10 câu': pd.Series(True, index=df.index), 'Máy nhờ người đọc': ~keep,
              'Máy trả lời nhưng vẫn sai': keep & df['sai'], 'Sao và chữ trái nhau': lech}
    name = st.radio('Xem các câu', list(groups), horizontal=True)
    rows = df[groups[name]].assign(**{'Kết quả': np.where(~keep, 'Nhờ người đọc', np.where(df['sai'], 'Sai', 'Đúng'))[groups[name]]})
    if name.startswith('Bốc'):
        if st.button('Bốc 10 câu khác'):
            st.session_state.seed = st.session_state.get('seed', 0) + 1
        rows = rows.sample(10, random_state=st.session_state.get('seed', 0))
    else:
        rows = rows.sort_values('Độ chắc', ascending=name == 'Máy nhờ người đọc')
        st.caption(f'{vn(len(rows))} câu')
    st.dataframe(rows[['content', 'rating', 'Nhãn', 'Máy đoán', 'Độ chắc', 'Kết quả']].rename(columns={'content': 'Nội dung', 'rating': 'Số sao'}),
                 hide_index=True, width='stretch', column_config={'Độ chắc': st.column_config.NumberColumn(format='%.1f')})
    st.caption('Ngưỡng được chọn trên tập Validation. Tỷ lệ sai chỉ tính trên những câu máy tự trả lời. '
               'Độ chắc cao không có nghĩa là luôn đúng: vẫn có câu máy rất chắc mà sai.')


def tab_model():
    m, bench = load_results()
    a, b, c = st.columns(3)
    a.metric('Mô hình đang dùng', m['best_model'])
    b.metric('Accuracy (Test)', f"{vn(m['test']['Accuracy'] * 100, 2)}%")
    c.metric('Macro F1 (Test)', f"{vn(m['test']['Macro F1'] * 100, 2)}%")
    t = bench[['Model', 'Val Macro F1', 'Accuracy', 'Precision', 'Recall', 'Macro F1']].copy()
    for k in t.columns[1:]:
        t[k] = t[k].map(lambda v: f'{vn(v * 100, 2)}%')
    t.columns = ['Mô hình', 'Macro F1 (Validation)', 'Accuracy (Test)', 'Precision (Test)', 'Recall (Test)', 'Macro F1 (Test)']
    st.dataframe(t, hide_index=True, width='stretch')
    st.markdown('''**Giới hạn cần biết**
- Mô hình được chọn bằng tập Validation; tập Test chỉ dùng để báo cáo.
- Nhãn lấy chủ yếu từ số sao nên còn nhiễu, nhất là ở mức 3 và 4 sao.
- Câu vừa khen vừa chê, phủ định phức tạp hoặc mỉa mai vẫn dễ bị đoán sai.
- Khía cạnh được học từ luật từ khóa, chưa được người kiểm chứng.''')


def main():
    st.set_page_config(page_title='Phân tích đánh giá ứng dụng', page_icon='💬', layout='wide')
    st.title('Phân tích quan điểm đánh giá ứng dụng di động')
    st.caption('Nhóm 12 · Môn Học máy · Trường Đại học Công nghệ Thông tin và Truyền thông')
    tabs = st.tabs(['Thử một câu', 'Máy biết nghi ngờ', 'Phân tích cả tệp', 'Dữ liệu 8 ứng dụng', 'Kết quả mô hình'])
    for tab, show in zip(tabs, (tab_single, tab_doubt, tab_file, tab_data, tab_model)):
        with tab:
            show()


if __name__ == '__main__':
    main()
