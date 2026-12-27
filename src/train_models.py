# -*- coding: utf-8 -*-
"""
Module: train_models.py
Muc dich: Huan luyen va danh gia mo hinh phan loai quan diem va 7 khia canh.
Nguyen tac: sieu tham so chon bang 5-fold CV tren Train, thuat toan chon tren Validation,
            tap Test chi dung mot lan de bao cao.
Chay: python src/train_models.py  (sau khi da chay src/clean_reviews.py)
"""

import json
import os
import sys
import time

import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C_GRID = [0.1, 0.5, 1.0, 2.0, 5.0]

CANDIDATES = {
    'Multinomial Naive Bayes': (MultinomialNB(), {'clf__alpha': [0.1, 0.5, 1.0]}),
    'Logistic Regression': (LogisticRegression(max_iter=1000, random_state=42),
                            {'clf__C': C_GRID, 'clf__class_weight': [None, 'balanced']}),
    'Linear SVM (LinearSVC)': (LinearSVC(max_iter=5000, random_state=42),
                               {'clf__C': C_GRID, 'clf__class_weight': [None, 'balanced']}),
    'Random Forest': (RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
                      {'clf__max_depth': [30, None]}),
}


def make_vectorizer():
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True)


def load_splits(data_dir):
    return {n: pd.read_csv(os.path.join(data_dir, f'{n}.csv')) for n in ('train', 'val', 'test')}


def scores(y, pred):
    return {'Accuracy': accuracy_score(y, pred),
            'Precision': precision_score(y, pred, average='macro', zero_division=0),
            'Recall': recall_score(y, pred, average='macro', zero_division=0),
            'Macro F1': f1_score(y, pred, average='macro')}


def tune_sentiment_models(train):
    """Grid Search 5-fold; TF-IDF nam trong Pipeline nen khong ro ri giua cac fold."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    fitted, cv_rows = {}, []
    for name, (clf, grid) in CANDIDATES.items():
        search = GridSearchCV(Pipeline([('tfidf', make_vectorizer()), ('clf', clf)]),
                              grid, cv=cv, scoring='f1_macro', n_jobs=-1)
        search.fit(train['cleaned_content'], train['label'])
        fitted[name] = search
        r = search.cv_results_
        for p, m, s in zip(r['params'], r['mean_test_score'], r['std_test_score']):
            cv_rows.append({'Model': name, 'Params': json.dumps({k[5:]: v for k, v in p.items()}),
                            'CV Macro F1': m, 'Std': s})
    return fitted, pd.DataFrame(cv_rows).sort_values('CV Macro F1', ascending=False)


def plot_figures(bench, best_name, cm, pipe, full, fig_dir):
    sns.set_theme(style='whitegrid')
    plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']
    os.makedirs(fig_dir, exist_ok=True)

    def save(fig, *names):
        fig.tight_layout()
        for n in names:
            fig.savefig(os.path.join(fig_dir, n), dpi=200)
        plt.close(fig)

    metrics = ['Accuracy', 'Precision', 'Recall', 'Macro F1']
    fig, ax = plt.subplots(figsize=(11, 6))
    for i, m in enumerate(metrics):
        bars = ax.bar(np.arange(len(bench)) + i * 0.2, bench[m], 0.2, label=m)
        ax.bar_label(bars, fmt='%.3f', fontsize=8, padding=2)
    ax.set_xticks(np.arange(len(bench)) + 0.3, bench['Model'])
    ax.set_ylim(0.6, 1.0)
    ax.set_title('So sánh 4 mô hình trên tập Test (trục tung bắt đầu từ 0.6)', fontweight='bold')
    ax.legend(loc='lower right')
    save(fig, 'model_comparison.png')

    fig, ax = plt.subplots(figsize=(7, 6))
    labels = ['Tiêu cực (0)', 'Tích cực (1)']
    sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', cbar=False, xticklabels=labels,
                yticklabels=labels, annot_kws={'size': 14}, ax=ax)
    ax.set(title=f'Ma trận nhầm lẫn - {best_name} (Test: {cm.sum():,} mẫu)',
           xlabel='Dự đoán', ylabel='Thực tế')
    save(fig, 'confusion_matrix_best_model.png')

    clf = pipe.named_steps['clf']
    if hasattr(clf, 'coef_'):
        words, coef = pipe.named_steps['tfidf'].get_feature_names_out(), clf.coef_[0]
        order = np.argsort(coef)
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        for ax, idx, color, title in ((axes[0], order[:15][::-1], '#e74c3c', 'TIÊU CỰC'),
                                      (axes[1], order[-15:], '#2ecc71', 'TÍCH CỰC')):
            ax.barh(words[idx], np.abs(coef[idx]), color=color)
            ax.set(title=f'Top 15 từ/cụm từ {title}', xlabel='Độ lớn trọng số')
        save(fig, 'top_features.png', 'top_features_weights.png')

    table = pd.crosstab(full['aspect_category'], full['sentiment'])
    table = table.loc[table.sum(axis=1).sort_values().index, ['Tiêu cực', 'Tích cực']]
    table.index = table.index.str.replace('_', ' ')
    fig, ax = plt.subplots(figsize=(11, 6))
    table.plot(kind='barh', stacked=True, color=['#e74c3c', '#2ecc71'], ax=ax)
    for i, total in enumerate(table.sum(axis=1)):
        ax.text(total + 40, i, f'{total:,} ({total / len(full) * 100:.1f}%)', va='center')
    ax.set(title='Phân bố 7 khía cạnh theo cảm xúc', xlabel='Số đánh giá', ylabel='')
    ax.set_xlim(0, table.sum(axis=1).max() * 1.18)
    ax.legend(title='', loc='lower right')
    save(fig, 'aspect_overview_7groups.png')


def main():
    data = load_splits(os.path.join(BASE_DIR, 'data'))
    train, val, test = data['train'], data['val'], data['test']
    print(f"[*] Train {len(train):,} | Val {len(val):,} | Test {len(test):,}")

    fitted, cv_table = tune_sentiment_models(train)
    rows = []
    for name, search in fitted.items():
        t0 = time.perf_counter()
        pred = search.predict(test['cleaned_content'])
        latency = (time.perf_counter() - t0) / len(test) * 1000
        rows.append({'Model': name, **scores(test['label'], pred),
                     'Val Macro F1': f1_score(val['label'], search.predict(val['cleaned_content']), average='macro'),
                     'CV Macro F1': search.best_score_,
                     'Best Params': json.dumps({k[5:]: v for k, v in search.best_params_.items()}),
                     'Train Time (s)': search.refit_time_, 'Latency (ms)': latency})
    bench = pd.DataFrame(rows)
    best_name = bench.loc[bench['Val Macro F1'].idxmax(), 'Model']
    pipe = fitted[best_name].best_estimator_
    pred = pipe.predict(test['cleaned_content'])
    cm = confusion_matrix(test['label'], pred)
    print(bench.round(4).to_string(index=False))
    print(f"\n[*] Chon theo Validation: {best_name}\n{cm}")
    print(classification_report(test['label'], pred, target_names=['Tiêu cực', 'Tích cực'], digits=4))

    # Doi chung: cham cung du doan do voi nhan sao goc, khong dung bang sua tay
    star = (test['rating'] >= 4).astype(int)
    print(f"[*] Macro F1 neu cham theo so sao goc: {f1_score(star, pred, average='macro'):.4f}")

    vec = pipe.named_steps['tfidf']
    aspect = LinearSVC(C=1.0, random_state=42).fit(vec.transform(train['cleaned_content']), train['aspect_category'])
    aspect_pred = aspect.predict(vec.transform(test['cleaned_content']))
    aspect_report = classification_report(test['aspect_category'], aspect_pred, digits=4, output_dict=True)
    print(classification_report(test['aspect_category'], aspect_pred, digits=4))

    model_dir, report_dir = os.path.join(BASE_DIR, 'models'), os.path.join(BASE_DIR, 'reports')
    os.makedirs(model_dir, exist_ok=True)
    joblib.dump(pipe.named_steps['clf'], os.path.join(model_dir, 'best_sentiment_model.joblib'))
    joblib.dump(vec, os.path.join(model_dir, 'tfidf_vectorizer.joblib'))
    joblib.dump(aspect, os.path.join(model_dir, 'best_aspect_model.joblib'))

    bench.to_csv(os.path.join(report_dir, 'model_benchmark_results.csv'), index=False)
    cv_table.to_csv(os.path.join(report_dir, 'gridsearch_cv_results.csv'), index=False)
    errors = test.assign(pred=pred).query('pred != label')
    errors[['review_id', 'app_name', 'rating', 'content', 'label', 'pred', 'aspect_category']].to_csv(
        os.path.join(report_dir, 'test_errors.csv'), index=False, encoding='utf-8-sig')
    with open(os.path.join(report_dir, 'metrics.json'), 'w', encoding='utf-8') as f:
        json.dump({'best_model': best_name, 'params': fitted[best_name].best_params_,
                   'n_features': len(vec.vocabulary_), 'sizes': {k: len(v) for k, v in data.items()},
                   'test': scores(test['label'], pred), 'confusion_matrix': cm.tolist(),
                   'aspect': aspect_report}, f, ensure_ascii=False, indent=2)
    plot_figures(bench, best_name, cm, pipe, pd.concat(data.values()), os.path.join(report_dir, 'figures'))


if __name__ == '__main__':
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    main()
