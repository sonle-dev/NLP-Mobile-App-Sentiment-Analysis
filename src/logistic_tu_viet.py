# -*- coding: utf-8 -*-
"""Logistic Regression tu viet bang NumPy, doi chieu voi scikit-learn.

Ham mat mat: 1/2 * ||w||^2 + C * tong( trong_so_lop * entropy_cheo )
Chay: python src/logistic_tu_viet.py
"""
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sigmoid(z):
    return 1 / (1 + np.exp(-np.clip(z, -500, 500)))


def fit(X, y, C=5.0, steps=3000, log=None):
    """Ha doc: doan, tinh sai so, chinh trong so, lap lai."""
    n = len(y)
    s = np.where(y == 1, n / (2 * (y == 1).sum()), n / (2 * (y == 0).sum()))  # can bang lop
    w, b = np.zeros(X.shape[1]), 0.0
    v = np.ones(X.shape[1])                       # uoc luong do cong lon nhat de chon buoc nhay an toan
    for _ in range(30):
        v = X.T @ (X @ v)
        top = np.linalg.norm(v)
        v /= top
    lr_w = 1 / (1 + C * s.max() * 0.25 * top * 2)
    lr_b = 1 / (C * s.max() * 0.25 * n * 2)
    for i in range(steps + 1):
        p = sigmoid(X @ w + b)                    # 1. doan xac suat khen
        if log is not None and i in (0, 10, 100, 1000, steps):
            q = np.clip(p, 1e-12, 1 - 1e-12)
            loss = 0.5 * w @ w + C * np.sum(-s * (y * np.log(q) + (1 - y) * np.log(1 - q)))
            log.append({'buoc': i, 'mat_mat': round(float(loss), 2)})
        e = s * (p - y)                           # 2. sai bao nhieu
        w -= lr_w * (w + C * (X.T @ e))           # 3. chinh trong so tung tu
        b -= lr_b * C * e.sum()
    return w, b


def main():
    vec = joblib.load(os.path.join(ROOT, 'models', 'doi_chu_thanh_so.joblib'))
    lib = joblib.load(os.path.join(ROOT, 'models', 'mo_hinh_khen_che.joblib'))
    tr, te = (pd.read_csv(os.path.join(ROOT, 'data', f'{n}.csv')) for n in ('train', 'test'))
    X, Xt = vec.transform(tr['cleaned_content']), vec.transform(te['cleaned_content'])
    log = []
    w, b = fit(X, tr['label'].to_numpy(), C=lib.C, log=log)
    mine, ref = (Xt @ w + b > 0).astype(int), lib.predict(Xt)
    out = {'qua_trinh_hoc': log,
           'f1_tu_viet': f1_score(te['label'], mine, average='macro'),
           'f1_scikit_learn': f1_score(te['label'], ref, average='macro'),
           'so_cau_giong_nhau': int((mine == ref).sum()), 'so_cau': len(te),
           'tuong_quan_trong_so': float(np.corrcoef(w, lib.coef_[0])[0, 1])}
    with open(os.path.join(ROOT, 'reports', 'logistic_tu_viet.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    main()
