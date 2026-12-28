"""Chay thu demo Streamlit khong can trinh duyet."""
import os

from streamlit.testing.v1 import AppTest

APP = os.path.join(os.path.dirname(__file__), '..', 'app.py')


def run(text=None):
    at = AppTest.from_file(APP, default_timeout=60).run()
    if text is not None:
        at.text_area[0].set_value(text).run()
    assert not at.exception, at.exception
    return at


def test_demo_classifies_complaint_and_praise():
    assert run('App quá tệ, lỗi liên tục').metric[0].value == 'Tiêu cực'
    assert run('App rất tốt, dễ dùng').metric[0].value == 'Tích cực'


def test_demo_handles_empty_and_unknown_text():
    assert any('Nhập một đánh giá' in i.value for i in run('   ').info)
    assert any('không đủ thông tin' in w.value for w in run('qwzxj 😡 123').warning)


def test_example_button_fills_text():
    at = run()
    at.button(key='ex0').click().run()
    assert not at.exception
    assert at.metric[0].value == 'Tích cực'


def test_demo_asks_human_when_unsure_and_flags_star_conflict():
    at = run('App tốt nhưng dạo này hay bị lỗi, vào không được')
    assert any('Cần người đọc' in w.value for w in at.warning)
    at = run('App quá tệ, lỗi liên tục')
    at.radio[0].set_value(5).run()
    assert any('không khớp' in e.value for e in at.error)
    at.radio[0].set_value(1).run()
    assert not at.error


def test_doubt_tab_matches_saved_report():
    at = run()
    values = {m.label: m.value for m in at.metric}
    assert values['Tỷ lệ máy trả lời sai'] == '2,38%'
    assert values['Số lỗi chặn được'] == '70/115'
    for name in ('Máy nhờ người đọc', 'Máy trả lời nhưng vẫn sai', 'Sao và chữ trái nhau'):
        at.radio[1].set_value(name).run()
        assert not at.exception
