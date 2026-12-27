# -*- coding: utf-8 -*-
"""Anh huong cua viec gop 8 ung dung: diem theo tung app, va khi app do bi loai khoi tap Train.

Chi dung de phan tich, khong dung de chon mo hinh.
"""
import os

import joblib
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import accuracy_score, f1_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
read = lambda n: pd.read_csv(os.path.join(ROOT, 'data', n + '.csv')).assign(cleaned_content=lambda d: d['cleaned_content'].fillna(''))
load = lambda n: joblib.load(os.path.join(ROOT, 'models', n + '.joblib'))


def main():
    train, test = read('train'), read('test')
    vec, clf = load('tfidf_vectorizer'), load('best_sentiment_model')
    rows = []
    for app, t in test.groupby('app_name'):
        rest = train[train['app_name'] != app]
        v = clone(vec)
        m = clone(clf).fit(v.fit_transform(rest['cleaned_content']), rest['label'])
        full, unseen = clf.predict(vec.transform(t['cleaned_content'])), m.predict(v.transform(t['cleaned_content']))
        f1 = lambda p: f1_score(t['label'], p, average='macro')
        rows.append({'app': app, 'so_train': int((train['app_name'] == app).sum()), 'so_test': len(t), 'ty_le_che': (t['label'] == 0).mean(),
                     'acc_hoc_chung': accuracy_score(t['label'], full), 'f1_hoc_chung': f1(full),
                     'acc_app_la': accuracy_score(t['label'], unseen), 'f1_app_la': f1(unseen)})
    r = pd.DataFrame(rows).sort_values('f1_hoc_chung', ascending=False).round(4)
    r.to_csv(os.path.join(ROOT, 'reports', 'ket_qua_theo_app.csv'), index=False, encoding='utf-8-sig')
    print(r.to_string(index=False))
    w = r['so_test'] / r['so_test'].sum()
    print('Trung binh theo so cau: hoc chung', round((r.acc_hoc_chung * w).sum(), 4), '| app la', round((r.acc_app_la * w).sum(), 4))


if __name__ == '__main__':
    main()
