import os
import sys
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "app_reviews_cleaned.csv")

def test_dataset_exists():
    assert os.path.exists(DATA_PATH), f"Tập dữ liệu đã làm sạch không tồn tại tại {DATA_PATH}"

def test_pii_removed():
    """Kiểm tra tuân thủ đạo đức dữ liệu: Cột user_name tuyệt đối không được có trong file sạch."""
    df = pd.read_csv(DATA_PATH)
    assert "user_name" not in df.columns, "Lỗi bảo mật PII: Vẫn còn cột user_name trong tập dữ liệu!"

def test_labels_validity():
    """Kiểm tra tính hợp lệ của nhãn cảm xúc (Tiêu cực, Tích cực, Trung tính)."""
    df = pd.read_csv(DATA_PATH)
    valid_labels = {"Tiêu cực", "Trung tính", "Tích cực", "negative", "neutral", "positive"}
    actual_labels = set(df["sentiment"].dropna().unique())
    assert actual_labels.issubset(valid_labels), f"Nhãn không hợp lệ phát hiện: {actual_labels - valid_labels}"

def test_no_empty_reviews():
    """Kiểm tra không có đánh giá nào bị rỗng nội dung sau khi làm sạch."""
    df = pd.read_csv(DATA_PATH)
    content_col = "cleaned_content" if "cleaned_content" in df.columns else "clean_content"
    null_count = df[content_col].isnull().sum()
    assert null_count == 0, f"Có {null_count} bản ghi có nội dung văn bản bị rỗng!"

def test_dataset_size():
    """Kiểm tra quy mô dữ liệu đạt chuẩn yêu cầu giảng viên (> 10.000 mẫu)."""
    df = pd.read_csv(DATA_PATH)
    assert len(df) >= 10000, f"Dung lượng dữ liệu quá nhỏ ({len(df)} mẫu), yêu cầu tối thiểu 10.000 mẫu!"

def _split(name):
    return pd.read_csv(os.path.join(os.path.dirname(DATA_PATH), f"{name}.csv"))

def test_no_text_shared_between_splits():
    """Không có nội dung trùng giữa Train, Validation và Test."""
    texts = [set(_split(n)["cleaned_content"]) for n in ("train", "val", "test")]
    assert not (texts[0] & texts[1] or texts[0] & texts[2] or texts[1] & texts[2])

def test_no_phone_numbers_left():
    from anonymize_pii import PHONE_PATTERN
    df = pd.read_csv(DATA_PATH)
    assert not df["content"].str.contains(PHONE_PATTERN).any()


def test_no_near_duplicates_across_splits():
    """Cau chi khac dau / khoang trang va cung nhan khong duoc nam o hai tap."""
    from clean_reviews import near_duplicate_key
    seen = {}
    for name in ('train', 'val', 'test'):
        part = pd.read_csv(os.path.join(os.path.dirname(DATA_PATH), f'{name}.csv'))
        for text, label in zip(part['cleaned_content'], part['label']):
            key = (near_duplicate_key(text) or text, label)
            assert seen.setdefault(key, name) == name, f'{text!r} nam o {seen[key]} va {name}'
