import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from anonymize_pii import mask_sensitive_patterns
from clean_reviews import preprocess_text as clean_vietnamese_text

def test_lowercase_conversion():
    raw = "Ứng Dụng Rất Tuyệt Vời"
    cleaned = clean_vietnamese_text(raw)
    assert cleaned == "ứng dụng rất tuyệt vời"

def test_teencode_standardization():
    raw = "app k dùng dc tot"
    cleaned = clean_vietnamese_text(raw)
    assert "không" in cleaned
    assert "được" in cleaned
    assert "tốt" in cleaned

def test_special_characters_removal():
    raw = "Shopee tệ quá!!! 😡😡😡 Đơ suốt ngày... $$$ 123"
    cleaned = clean_vietnamese_text(raw)
    assert "!" not in cleaned
    assert "$" not in cleaned
    assert "123" not in cleaned

def test_thousand_suffix_is_not_negation():
    assert clean_vietnamese_text("nhận 500k") == "nhận nghìn"
    assert "không" not in clean_vietnamese_text("0k tốt")

def test_decomposed_unicode_is_preserved():
    import unicodedata
    assert clean_vietnamese_text(unicodedata.normalize("NFD", "Tuyệt vời")) == "tuyệt vời"

def test_elongated_letters():
    assert clean_vietnamese_text("tốttttt") == "tốt"
    assert clean_vietnamese_text("cccd") == "cccd"

def test_phone_numbers_masked():
    for fake in ("0900000000", "090.000.00.00", "090 0000000", "01200000000", "+84 900000000"):
        assert mask_sensitive_patterns(f"gọi {fake} nhé") == "gọi [SDT] nhé"
    assert mask_sensitive_patterns("hotline 1900545441") == "hotline 1900545441"
