# -*- coding: utf-8 -*-
"""
Module: clean_reviews.py
Muc dich: Lam sach toan dien du lieu da an danh va chia tap Train/Val/Test 70/15/15.
Dau vao:  data/app_reviews_anonymized.csv, data/label_overrides.csv
Dau ra:   data/app_reviews_cleaned.(csv|xlsx), data/{train,val,test}.(csv|xlsx)
Chay:     python src/anonymize_pii.py && python src/clean_reviews.py
"""

import os
import re
import sys
import unicodedata

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aspect_rules import classify_7_aspects

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

TEENCODE = {
    'k': 'không', 'ko': 'không', 'khong': 'không', 'hok': 'không', 'kh': 'không',
    'hk': 'không', 'khum': 'không', 'kg': 'không', 'khg': 'không',
    'dc': 'được', 'đc': 'được', 'duoc': 'được',
    'app': 'ứng dụng', 'ad': 'quản trị viên', 'sp': 'sản phẩm',
    'acc': 'tài khoản', 'tk': 'tài khoản', 'fb': 'facebook', 'ib': 'nhắn tin',
    'mik': 'mình', 'mk': 'mình', 'ae': 'anh em', 'mn': 'mọi người',
    'dt': 'điện thoại', 'đt': 'điện thoại', 'sdt': 'số điện thoại', 'sđt': 'số điện thoại',
    'ck': 'chuyển khoản', 'nv': 'nhân viên',
    'tot': 'tốt', 'ok': 'tốt', 'oke': 'tốt', 'okela': 'tốt',
    'j': 'gì', 'vs': 'với', 'ntn': 'như thế nào', 'r': 'rồi', 'trc': 'trước',
    'cx': 'cũng', 'ngta': 'người ta', 'nma': 'nhưng mà', 'nhma': 'nhưng mà',
}

VOWELS = re.compile(r'[aeiouyăâêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]')

# Quang cao ma gioi thieu / cho vay dang len duoi dang danh gia 4-5 sao
SPAM_PATTERN = re.compile(
    r'\[LINK\]|\bMBAT\b|tinchac|πhập|(?-i:\bK Vay\b)'
    r'|\b(?:vô|vào|gõ)(?: đúng| chính xác)? trang (?:cái )?(?:tên )?(?:mình|t|tui|em)\b|trang tên mình'
    r'|(?:nhập|điền|thêm)(?: ngay)? (?:mã|ma|mả)(?: ngay)? (?:ở |phía |bên )+trên'
    r'|\[SDT\].*(?:nhập|nhận|vay|xin tiền|chia|bsbndnd)|(?:nhập|nhận|mã|vay|lh).*\[SDT\]',
    re.IGNORECASE | re.DOTALL
)
NON_VIETNAMESE = re.compile(r'[぀-ヿ一-鿿가-힯]')


def normalize_content(text: str) -> str:
    """Chuan hoa van ban goc: Unicode NFC, bo ky tu an, gom khoang trang."""
    text = unicodedata.normalize('NFC', str(text))
    text = ''.join(ch for ch in text if unicodedata.category(ch) != 'Cf' or ch == '‍')
    return re.sub(r'\s+', ' ', text).strip()


def collapse_elongation(token: str) -> str:
    """'tốttttt' -> 'tốt'. Bo qua tu khong co nguyen am (cccd, vcl...) de khong pha tu viet tat."""
    if not VOWELS.search(token):
        return token
    return re.sub(r'(\w)\1{2,}', r'\1', token)


def preprocess_text(text: str) -> str:
    """Van ban dua vao mo hinh. Dung chung cho huan luyen va du doan."""
    # NFKC: gop dau to hop (tranh vo 'tuyệt' -> 'tuyê t') va dua chu kieu cach ve chu thuong
    text = unicodedata.normalize('NFKC', str(text))
    text = re.sub(r'\[(?:SDT|EMAIL|LINK)\]|https?://\S+|www\.\S+', ' ', text)
    text = re.sub(r'\bKH\b', 'khách hàng', text)
    text = unicodedata.normalize('NFC', text.lower())
    # '0k' dung lam 'ok'; '500k' la nghin dong, KHONG phai 'không'
    text = re.sub(r'(?:(?<=^)|(?<=[.!?] ))0k(?= |$)', 'ok', text)
    text = re.sub(r'(?<=\d)k(?![^\W\d_])', ' nghìn ', text)
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'[\d_]', ' ', text)
    tokens = (collapse_elongation(w) for w in text.split())
    return ' '.join(TEENCODE.get(w, w) for w in tokens)


def near_duplicate_key(text: str) -> str:
    """Khoa so gan trung: bo dau, khoang trang; 'X X' (tieu de lap noi dung) coi nhu 'X'."""
    key = unicodedata.normalize('NFD', text.lower().replace('đ', 'd'))
    key = re.sub(r'[^a-z]', '', key)
    half = len(key) // 2
    return key[:half] if key and key[:half] == key[half:] else key


def segment_vietnamese(text: str) -> str:
    from underthesea import word_tokenize
    return word_tokenize(text, format='text')


def clean_dataset(df: pd.DataFrame, overrides: pd.DataFrame) -> pd.DataFrame:
    def log(step, before, after):
        print(f"  - {step}: bo {before - after:,} dong, con {after:,}")

    n = len(df)
    df = df.dropna(subset=['content']).copy()
    df['review_id'] = df['review_id'].astype(str)
    df['content'] = df['content'].map(normalize_content)
    df = df.drop_duplicates('content')
    log('Rong / trung noi dung goc', n, len(df))

    n = len(df)
    df = df[~((df['rating'] >= 4) & df['content'].str.contains(SPAM_PATTERN))]
    log('Spam ma gioi thieu / cho vay', n, len(df))

    n = len(df)
    df = df[~df['content'].str.contains(NON_VIETNAMESE)]
    log('Tieng Trung / Nhat / Han', n, len(df))

    n = len(df)
    df['cleaned_content'] = df['content'].map(preprocess_text)
    df = df[df['cleaned_content'].str.len() > 1].copy()
    log('Khong con chu sau lam sach', n, len(df))

    # Nhan: 1-3 sao = 0, 4-5 sao = 1, sau do ap bang sua tay
    df['label'] = (df['rating'] >= 4).astype(int)
    df['label_audit_type'] = df['label'].map({0: 'Chuan_1_3_sao', 1: 'Chuan_4_5_sao'})
    fix = df['review_id'].map(overrides.set_index('review_id')['label'])
    df.loc[fix.notna(), 'label'] = fix.dropna().astype(int)
    df.loc[fix == 0, 'label_audit_type'] = 'Nghich_nhan_5sao_che'
    df.loc[fix == 1, 'label_audit_type'] = 'Nghich_nhan_1sao_khen'

    # Trung sau lam sach: giu 1 dong theo nhan da so; hoa thi bo ca nhom
    n = len(df)
    share = df.groupby('cleaned_content')['label'].transform('mean')
    df = df[(share != 0.5) & (df['label'] == (share > 0.5).astype(int))]
    df = df.drop_duplicates('cleaned_content').reset_index(drop=True)
    log('Trung / mau thuan nhan sau lam sach', n, len(df))

    # Gan trung (chi khac dau / khoang trang / lap lai) va cung nhan: giu cach viet pho bien nhat
    n = len(df)
    freq = df['cleaned_content'].str.split().explode().value_counts()
    common = df['cleaned_content'].map(lambda s: sum(freq[w] for w in s.split()) / len(s.split()))
    key = df['cleaned_content'].map(near_duplicate_key)
    key = key.where(key != '', df['cleaned_content']) + '|' + df['label'].astype(str)
    keep = common.groupby(key).idxmax()
    df = df.loc[sorted(keep)].reset_index(drop=True)
    log('Gan trung, cung nhan', n, len(df))

    df['sentiment'] = df['label'].map({0: 'Tiêu cực', 1: 'Tích cực'})
    df['word_count'] = df['content'].str.split().str.len()
    df['aspect_category'] = [classify_7_aspects(c, a) for c, a in zip(df['content'], df['app_name'])]
    df['segmented_content'] = df['cleaned_content'].map(segment_vietnamese)
    return df[['review_id', 'app_name', 'platform', 'rating', 'sentiment', 'content', 'thumbs_up',
               'review_date', 'word_count', 'cleaned_content', 'aspect_category', 'label',
               'label_audit_type', 'segmented_content']]


def main():
    from sklearn.model_selection import train_test_split

    df = pd.read_csv(os.path.join(DATA_DIR, 'app_reviews_anonymized.csv'))
    overrides = pd.read_csv(os.path.join(DATA_DIR, 'label_overrides.csv'), dtype={'review_id': str})
    print(f"[*] Dau vao: {len(df):,} dong")
    clean = clean_dataset(df, overrides)

    train, temp = train_test_split(clean, test_size=0.30, random_state=42, stratify=clean['label'])
    val, test = train_test_split(temp, test_size=0.50, random_state=42, stratify=temp['label'])
    for name, part in {'app_reviews_cleaned': clean, 'train': train, 'val': val, 'test': test}.items():
        part.to_csv(os.path.join(DATA_DIR, f'{name}.csv'), index=False, encoding='utf-8-sig')
        part.to_excel(os.path.join(DATA_DIR, f'{name}.xlsx'), index=False)
        print(f"[v] {name}: {len(part):,} dong, nhan {part['label'].value_counts().sort_index().to_dict()}")


if __name__ == "__main__":
    if sys.platform == 'win32':
        sys.stdout.reconfigure(encoding='utf-8')
    main()
