# -*- coding: utf-8 -*-
"""May biet nghi ngo: cau nao khong chac thi chuyen cho nguoi doc.

- Do khong chac = khoang cach toi ranh gioi giua khen va che.
- Nguong va cach do deu chon tren Validation, Test chi de bao cao.
- Khong huan luyen lai mo hinh, chi dung diem so da luu.
Chay: python src/nghi_ngo.py
"""
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TY_LE = 0.10  # chuyen khoang 10% so cau kho nhat cho nguoi doc


def load(split):
    df = pd.read_csv(os.path.join(ROOT, 'data', f'{split}.csv'), dtype={'review_id': str})
    for col, name in (('m', 'visobert'), ('m1', 'visobert_seed1'), ('m2', 'visobert_seed2')):
        g = pd.read_csv(os.path.join(ROOT, 'reports', 'transformers', f'{name}_{split}_logits.csv'), dtype={'review_id': str})
        g[col] = g['logit_pos'] - g['logit_neg']
        df = df.merge(g[['review_id', col]], on='review_id', validate='1:1')
    vec, lr = (joblib.load(os.path.join(ROOT, 'models', n + '.joblib')) for n in ('tfidf_vectorizer', 'best_sentiment_model'))
    df['lr'] = lr.decision_function(vec.transform(df['cleaned_content']))
    df['doan'] = (df['m'] > 0).astype(int)
    df['sai'] = df['doan'] != df['label']
    return df


def signals(df):
    """Cac cach do muc chac chan; so cang lon cang chac."""
    huong = np.where(df['m'] > 0, 1, -1)
    return {'Câu càng ngắn càng nghi ngờ': df['cleaned_content'].str.split().str.len().astype(float),
            'Khoảng cách tới ranh giới': df['m'].abs(),
            'Ba lần huấn luyện có đồng ý không': huong * (df['m'] + df['m1'] + df['m2']) / 3,
            'Mô hình thứ hai có đồng ý không': huong * df['lr']}


def measure(df, conf, t):
    keep = conf >= t
    k = df[keep]
    return {'ty_le_may_tra_loi': keep.mean(), 'so_cau_nguoi_doc': int((~keep).sum()),
            'ty_le_sai': k['sai'].mean(), 'f1': f1_score(k['label'], k['doan'], average='macro'),
            'loi_bat_duoc': int(df['sai'][~keep].sum()), 'tong_loi': int(df['sai'].sum())}


def main():
    val, test = load('val'), load('test')
    sv, st = signals(val), signals(test)
    ways = [{'cach': n, 'nguong': float(sv[n].quantile(TY_LE)),
             **{f'val_{k}': v for k, v in measure(val, sv[n], sv[n].quantile(TY_LE)).items()},
             **{f'test_{k}': v for k, v in measure(test, st[n], sv[n].quantile(TY_LE)).items()}} for n in sv]
    levels = []
    base = 'Khoảng cách tới ranh giới'
    for q in (0, .05, .10, .15, .20):
        t = 0.0 if q == 0 else float(sv[base].quantile(q))
        levels.append({'muc': q, 'nguong': t, **measure(test, st[base], t)})
    t = levels[2]['nguong']
    rng, boot = np.random.default_rng(42), []
    keep, wrong = (st[base] >= t).to_numpy(), test['sai'].to_numpy()
    for _ in range(2000):
        i = rng.integers(0, len(test), len(test))
        boot.append(wrong[i].mean() - wrong[i][keep[i]].mean())
    lr_val = val['lr'].abs()
    t_lr = float(lr_val.quantile(TY_LE))
    lr_wrong = (test['lr'] > 0).astype(int) != test['label']
    lr_keep = test['lr'].abs() >= t_lr
    sao = (test['rating'] >= 4).astype(int)
    lech = test['doan'] != sao
    out = {'cac_cach_do': ways, 'cac_muc': levels, 'nguong_visobert': t,
           'giam_ty_le_sai_KTC95': [float(x) for x in np.percentile(boot, [2.5, 97.5])],
           'logistic': {'nguong': t_lr, 'ty_le_may_tra_loi': float(lr_keep.mean()), 'ty_le_sai_truoc': float(lr_wrong.mean()),
                        'ty_le_sai_sau': float(lr_wrong[lr_keep].mean()), 'loi_bat_duoc': int(lr_wrong[~lr_keep].sum()),
                        'tong_loi': int(lr_wrong.sum())},
           'sao_lech_chu': {'tong': int(lech.sum()), '5_sao_noi_che': int(((test['rating'] == 5) & (test['doan'] == 0)).sum()),
                            'so_cau_5_sao': int((test['rating'] == 5).sum()),
                            'nhan_da_sua_trong_so_do': int((lech & (sao != test['label'])).sum())}}
    with open(os.path.join(ROOT, 'reports', 'nghi_ngo.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(pd.DataFrame(ways).round(4).T.to_string(), pd.DataFrame(levels).round(4).to_string(), sep='\n\n')
    print(json.dumps({k: out[k] for k in ('giam_ty_le_sai_KTC95', 'logistic', 'sao_lech_chu')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    main()
