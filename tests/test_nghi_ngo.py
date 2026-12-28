"""Kiem tra Logistic Regression tu viet va phan may biet nghi ngo."""
import json
import os
import sys

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))
import nghi_ngo  # noqa: E402
from logistic_tu_viet import fit  # noqa: E402


def test_numpy_logistic_matches_library():
    rng = np.random.default_rng(0)
    X = rng.random((200, 5))
    y = (X[:, 0] - X[:, 1] + rng.normal(0, .3, 200) > .2).astype(int)
    w, b = fit(csr_matrix(X), y, C=1.0, steps=5000)
    lib = LogisticRegression(C=1.0, class_weight='balanced', tol=1e-8, max_iter=5000).fit(X, y)
    assert np.allclose(w, lib.coef_[0], atol=0.02)
    assert abs(b - lib.intercept_[0]) < 0.02


def test_threshold_comes_from_validation():
    with open(os.path.join(ROOT, 'reports', 'nghi_ngo.json'), encoding='utf-8') as f:
        saved = json.load(f)
    val = nghi_ngo.load('val')
    assert abs(val['m'].abs().quantile(nghi_ngo.TY_LE) - saved['nguong_visobert']) < 1e-9
