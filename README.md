# Phân tích quan điểm phản hồi của người dùng về ứng dụng di động

Bài tập lớn học phần **Học máy**, Khoa Công nghệ Thông tin, Trường Đại học Công nghệ Thông tin và Truyền thông (ICTU).
Giảng viên hướng dẫn: **Hà Thị Thanh**. Thực hiện: **Nhóm 12**.

Chương trình đọc một đánh giá ứng dụng bằng tiếng Việt và cho biết người viết **Tích cực** hay **Tiêu cực**. Phần mở rộng gợi ý đánh giá đó nói về khía cạnh nào, ví dụ thanh toán, giao hàng hay lỗi kỹ thuật.

![Giao diện demo](reports/figures/bao_cao/demo.png)

## Kết quả chính

- Dữ liệu: **14.132 đánh giá** đã làm sạch, từ 15.541 đánh giá thu thập trên Google Play và App Store.
- So sánh **7 mô hình** trên cùng một cách chia dữ liệu.
- Mô hình được chọn: **ViSoBERT**, Macro F1 **92,90%** và Accuracy **94,58%** trên tập Test.

| Mô hình | Macro F1 (Validation) | Accuracy (Test) | Macro F1 (Test) |
|---|---:|---:|---:|
| Multinomial Naive Bayes | 87,78% | 90,61% | 86,67% |
| Random Forest | 88,37% | 92,22% | 89,41% |
| Logistic Regression | 91,33% | 92,78% | 90,64% |
| LinearSVC | 91,25% | 93,30% | 91,08% |
| BamiBERT | 91,37% | 93,25% | 91,22% |
| PhoBERT | 92,58% | 93,92% | 91,99% |
| **ViSoBERT** | **93,11%** | **94,58%** | **92,90%** |

Mô hình được chọn theo Macro F1 trên tập Validation ở lần chạy chính (hạt giống 42). Tập Test chỉ dùng để báo cáo.

Ba mô hình tiền huấn luyện được chạy thêm với hai hạt giống khác. Trung bình trên Validation, ViSoBERT (92,92%) và PhoBERT (92,95%) ngang nhau; trên Test, ViSoBERT cao hơn ở cả 3 lần chạy (trung bình 92,62% so với 91,95%).

## Máy biết khi nào không chắc chắn

Mô hình chuyển những câu khó nhất cho người đọc thay vì đoán bừa. Ngưỡng được chọn trên tập Validation rồi áp dụng lên tập Test.

| | Bắt mô hình trả lời hết | Chuyển khoảng 10% câu khó |
|---|---:|---:|
| Số câu chuyển cho người đọc | 0 | 233 (11,0%) |
| Tỷ lệ sai của phần mô hình trả lời | 5,42% | **2,38%** |
| Số lỗi chặn được | 0/115 | **70/115** |

![Trang máy biết nghi ngờ](reports/figures/bao_cao/demo_nghi_ngo.png)

Nhóm cũng tự viết Logistic Regression bằng NumPy để kiểm tra cách thuật toán học: kết quả giống scikit-learn ở 2.117/2.120 câu Test.

```bash
python src/nghi_ngo.py                  # Tính lại bảng trên
python src/logistic_tu_viet.py          # Logistic Regression tự viết
```

## Dữ liệu

- **8 ứng dụng:** Shopee, ShopeeFood, Grab, MB Bank, Agribank, MoMo, ZaloPay, TikTok.
- **Nhãn:** 1 đến 3 sao là Tiêu cực, 4 đến 5 sao là Tích cực. Một số nhãn trái rõ ràng với nội dung đã được sửa, có dùng công cụ AI hỗ trợ rà soát. Danh sách nằm trong `data/nhan_da_sua.csv`.
- **Phân bố:** 74,0% Tiêu cực, 26,0% Tích cực. Vì hai lớp lệch nhau nên bài dùng Macro F1 làm độ đo chính.
- **Chia tập (70/15/15):** Train 9.892, Validation 2.120, Test 2.120.
- **Làm sạch:** ẩn danh thông tin cá nhân, bỏ quảng cáo, bỏ nội dung trùng và gần trùng trước khi chia tập.

## Cài đặt

Cần Python 3.11 trở lên. Các lệnh dưới đây dùng cho Windows.

```bash
git clone https://github.com/sonle-dev/NLP-Mobile-App-Sentiment-Analysis.git
cd NLP-Mobile-App-Sentiment-Analysis
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Chạy demo

```bash
python -m streamlit run app.py
```

Mở `http://localhost:8501`. Demo có 5 trang: thử một câu, máy biết nghi ngờ, phân tích cả tệp, xem dữ liệu 8 ứng dụng và kết quả mô hình.

Khi nhập câu mới, demo dùng **Logistic Regression**, vì mô hình này nhẹ và chạy được ngay trên CPU. Trang "Máy biết nghi ngờ" dùng kết quả đã lưu của ViSoBERT trên tập Test; ViSoBERT chưa dự đoán trực tiếp câu mới.

## Chạy lại từ đầu

Dữ liệu và mô hình đã có sẵn, nên chỉ cần chạy phần này khi muốn tạo lại kết quả. Các lệnh sẽ ghi đè kết quả cũ.

```bash
python src/an_danh.py                   # 1. Ẩn danh dữ liệu thô
python src/lam_sach.py                  # 2. Làm sạch, gán nhãn, chia tập
python src/ve_bieu_do_du_lieu.py        # 3. Vẽ biểu đồ khám phá dữ liệu
python src/huan_luyen_4_mo_hinh.py      # 4. Huấn luyện 4 mô hình truyền thống
```

Có thể xem toàn bộ quy trình kèm kết quả trong [notebook của dự án](du_an_hoc_may_nhom_12.ipynb).

**Mô hình tiền huấn luyện** (`visobert`, `phobert`, `bamibert`) cần thêm `torch` và `transformers`. Nhóm chạy trên GPU AMD bằng `torch-directml`, trong một môi trường Python 3.12 riêng:

```bash
python src/huan_luyen_3_mo_hinh_ngon_ngu.py visobert --device dml
```

Không có GPU thì thay `dml` bằng `cpu`, nhưng sẽ chậm hơn nhiều. PhoBERT cần được tải trước vào `.venv_dml/phobert`. Trọng số đã huấn luyện không có trong kho mã vì quá nặng; kết quả từng lần chạy nằm trong `reports/transformers/`.

## Kiểm thử

```bash
python -m pytest tests/ -v
```

22 ca kiểm thử bao gồm ẩn danh, xử lý văn bản, chạy thử demo, chọn ngưỡng nghi ngờ và kiểm tra không có nội dung trùng giữa các tập.

## Cấu trúc thư mục

```text
├── app.py                        Demo Streamlit
├── du_an_hoc_may_nhom_12.ipynb   Notebook chính, đủ các bước kèm kết quả
├── data/                         Dữ liệu thô, đã ẩn danh, đã làm sạch và 3 tập Train/Val/Test
│   └── cham_tay/                 Phiếu 200 câu để chấm tay (chưa chấm)
├── src/                          Mã nguồn chính: ẩn danh, làm sạch, EDA, huấn luyện, nhận biết câu không chắc
├── models/                       Mô hình truyền thống đã huấn luyện và bộ TF-IDF
├── reports/                      Nội dung báo cáo, bảng số liệu, hình vẽ
│   └── transformers/             Kết quả ViSoBERT, PhoBERT, BamiBERT
├── scripts/                      Tạo báo cáo, phân tích theo ứng dụng, tạo phiếu chấm tay
├── tests/                        Kiểm thử tự động
├── tools/                        Công cụ thu thập dữ liệu
└── notebooks/                    Notebook của các giai đoạn trước
```

Nội dung báo cáo: [reports/bao_cao_noi_dung.md](reports/bao_cao_noi_dung.md).

## Hạn chế

- Nhãn chủ yếu suy ra từ số sao nên còn nhiễu, nhất là ở mức 3 và 4 sao.
- Bài chỉ có hai lớp, nên các câu vừa khen vừa chê hoặc chỉ hỏi vẫn bị xếp vào một trong hai.
- Nhãn khía cạnh được sinh từ bộ luật từ khóa. Điểm của mô hình khía cạnh chỉ cho biết mô hình học lại bộ luật tốt đến đâu, chưa phải độ chính xác theo cách hiểu của con người.

## Thành viên Nhóm 12

| Họ và tên | Mã sinh viên | GitHub | Phụ trách |
|---|---|---|---|
| Lê Hồng Sơn (nhóm trưởng) | DTC235200647 | [@sonle-dev](https://github.com/sonle-dev) | Tiền xử lý dữ liệu, lựa chọn mô hình |
| Lưu Thị Khánh Ly | DTC235200483 | [@luuthily34-lab](https://github.com/luuthily34-lab) | Thu thập dữ liệu, khám phá dữ liệu (EDA) |
| Ngô Thị Sinh | DTC235200645 | [@sinhnt-dev](https://github.com/sinhnt-dev) | Đánh giá mô hình |
| Nguyễn Thanh Tùng | DTC235200811 | [@NguyenThanhTung812](https://github.com/NguyenThanhTung812) | Triển khai bài toán |
