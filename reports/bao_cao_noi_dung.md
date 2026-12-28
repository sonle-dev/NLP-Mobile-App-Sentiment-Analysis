# Lời mở đầu

Mỗi ngày, các ứng dụng di động phổ biến ở Việt Nam nhận thêm rất nhiều đánh giá trên Google Play và App Store. Những đánh giá này cho biết người dùng đang hài lòng hay gặp vấn đề gì, nhưng số lượng quá lớn khiến việc đọc thủ công không khả thi. Số sao chỉ cho biết mức độ hài lòng chung và đôi khi không khớp với nội dung người dùng viết.

Trong bài tập này, Nhóm 12 xây dựng một chương trình tự động phân loại đánh giá tiếng Việt thành hai lớp Tiêu cực và Tích cực, kết hợp các thuật toán đã học trong môn Học máy với ba mô hình ngôn ngữ tiền huấn luyện cho tiếng Việt. Nhóm thực hiện đủ quy trình của một bài toán học máy: thu thập dữ liệu thật, làm sạch, khám phá dữ liệu, huấn luyện và so sánh bảy mô hình, đánh giá, phân tích lỗi và dự đoán trên dữ liệu mới. Nhóm còn bổ sung một bước: giúp mô hình nhận ra câu nào mình không chắc để chuyển cho người đọc.

Báo cáo gồm bốn phần. Phần 1 nêu bài toán. Phần 2 trình bày bộ dữ liệu và các bước tiền xử lý. Phần 3 mô tả cách biểu diễn văn bản, các mô hình và quy trình huấn luyện. Phần 4 trình bày kết quả, phân tích lỗi và thảo luận những điểm còn hạn chế.

Nhóm xin cảm ơn cô Hà Thị Thanh đã hướng dẫn nhóm trong quá trình thực hiện.

# 1. Nêu bài toán

## 1.1. Giới thiệu về phân tích quan điểm

### 1.1.1. Bối cảnh

Phân tích quan điểm (Sentiment Analysis) là bài toán xác định thái độ của người viết đối với một đối tượng thông qua văn bản [1]. Với đánh giá ứng dụng di động, đối tượng là chính ứng dụng hoặc dịch vụ đi kèm: tài xế, giao hàng, chuyển tiền, đăng nhập.

Đề tài tập trung vào 8 ứng dụng phổ biến tại Việt Nam, thuộc 4 lĩnh vực: thương mại điện tử và giao đồ ăn (Shopee, ShopeeFood), di chuyển (Grab), ngân hàng và ví điện tử (MB Bank, Agribank, MoMo, ZaloPay), mạng xã hội (TikTok).

### 1.1.2. Ý nghĩa thực tiễn

Khi phân loại được tự động, đơn vị phát triển ứng dụng có thể:

- Theo dõi tỷ lệ phản hồi tiêu cực theo thời gian, nhất là sau mỗi bản cập nhật.
- Ưu tiên xử lý các phản hồi tiêu cực thay vì đọc lần lượt toàn bộ.
- Biết phản hồi tiêu cực tập trung vào nhóm vấn đề nào khi kết hợp với phân loại theo khía cạnh.

## 1.2. Phát biểu bài toán

Đây là bài toán học có giám sát, dạng phân loại văn bản nhị phân.

- **Đầu vào:** nội dung một đánh giá viết bằng tiếng Việt, có thể không dấu, viết tắt hoặc chứa biểu tượng cảm xúc.
- **Đầu ra:** nhãn 0 (Tiêu cực) hoặc 1 (Tích cực).
- **Nhãn huấn luyện:** suy ra từ số sao. Đánh giá 1 đến 3 sao là Tiêu cực, 4 đến 5 sao là Tích cực. Một số trường hợp nội dung trái ngược rõ ràng với số sao được sửa tay (mục 2.2.3).

Mức 3 sao được xếp vào lớp Tiêu cực vì người dùng chấm mức này thường còn điểm chưa hài lòng, và nhóm này chỉ chiếm 4,0% dữ liệu nên không đủ để học thành một lớp Trung tính riêng.

Ngoài bài toán chính, nhóm thử nghiệm thêm việc phân loại mỗi đánh giá vào 1 trong 7 khía cạnh nghiệp vụ. Phần này là mở rộng, được trình bày ở mục 4.5.

**Thước đo chính** là Macro F1, vì dữ liệu lệch về lớp Tiêu cực. Một mô hình luôn đoán Tiêu cực vẫn đạt Accuracy 74,01% trên tập Test nhưng Macro F1 chỉ 42,53%. Đây là mốc thấp nhất mà các mô hình phải vượt qua.

## 1.3. Các khó khăn của bài toán

- **Ngôn ngữ không chuẩn:** viết tắt ("ko", "đc", "kh"), không dấu, kéo dài chữ ("tốttttt"), sai chính tả.
- **Nhãn có nhiễu:** người dùng cho 5 sao nhưng viết lời chê, hoặc ngược lại.
- **Lệch lớp:** số đánh giá Tiêu cực gấp khoảng 2,8 lần Tích cực.
- **Phủ định và đối lập:** "không tốt" ngược nghĩa với "tốt"; "tốt nhưng hay lỗi" có cả hai chiều.
- **Nội dung quảng cáo:** một số đánh giá 5 sao thực chất là quảng cáo mã giới thiệu hoặc dịch vụ cho vay.

## 1.4. Quy trình thực hiện

Nhóm thực hiện theo 8 bước như Hình 1.1. Mỗi bước tạo ra dữ liệu hoặc mô hình dùng cho bước sau, và có thể chạy lại bằng mã nguồn đi kèm.

![Hình 1.1. Quy trình giải quyết bài toán|quy_trinh|15]

# 2. Bộ dữ liệu

## 2.1. Thu thập dữ liệu

### 2.1.1. Nguồn và cách thu thập

Nhóm tự viết một công cụ bằng Python, có giao diện, để lấy đánh giá công khai từ hai nguồn:

- **Google Play:** qua thư viện `google-play-scraper`, với ngôn ngữ tiếng Việt và khu vực Việt Nam.
- **App Store:** qua các địa chỉ cung cấp đánh giá công khai của Apple, cũng tại khu vực Việt Nam.

Công cụ có khoảng nghỉ giữa các lần gọi để tránh gây tải cho máy chủ. Kết quả thu được **15.541 đánh giá**, được viết trong giai đoạn từ 2017 đến 2026, trong đó 78% thuộc năm 2026.

### 2.1.2. Cấu trúc dữ liệu

Mỗi dòng dữ liệu là một đánh giá, với các trường chính trong Bảng 2.1.

Bảng 2.1. Các trường chính của bộ dữ liệu

| Trường | Ý nghĩa | Ghi chú |
|---|---|---|
| `review_id` | Mã đánh giá | Dùng để kiểm tra trùng |
| `app_name`, `platform` | Tên ứng dụng, nền tảng | 8 ứng dụng, 2 nền tảng |
| `rating` | Số sao | Từ 1 đến 5 |
| `content` | Nội dung gốc | Đã che số điện thoại, email |
| `cleaned_content` | Nội dung sau chuẩn hóa | Đầu vào của mô hình |
| `label` | Nhãn quan điểm | 0: Tiêu cực, 1: Tích cực |
| `aspect_category` | Khía cạnh nghiệp vụ | 7 nhóm, sinh từ luật từ khóa |
| `review_date` | Ngày đánh giá | Dùng cho thống kê |

Sau khi làm sạch, bộ dữ liệu không có ô trống ở các trường dùng để huấn luyện.

### 2.1.3. Bảo vệ dữ liệu cá nhân và điều khoản sử dụng

- Cột tên người dùng bị loại khỏi dữ liệu dùng để phân tích và huấn luyện.
- Số điện thoại trong nội dung được thay bằng `[SDT]`, kể cả khi viết cách hoặc có dấu chấm; email được thay bằng `[EMAIL]`.
- Link giới thiệu, vốn có thể dẫn tới tài khoản cá nhân, được thay bằng `[LINK]`.
- Đánh giá là nội dung công khai nhưng vẫn thuộc về người viết và chịu điều khoản của hai kho ứng dụng. Nhóm chỉ dùng dữ liệu cho mục đích học tập, không dùng cho mục đích thương mại.

## 2.2. Làm sạch và tiền xử lý

### 2.2.1. Làm sạch dữ liệu

Dữ liệu được lọc qua 6 bước, còn lại **14.132 đánh giá** (Bảng 2.2).

Bảng 2.2. Số đánh giá còn lại sau từng bước làm sạch

| Bước | Số dòng bỏ | Còn lại |
|---|---|---|
| Dữ liệu ban đầu | | 15.541 |
| Bỏ dòng rỗng hoặc trùng nội dung gốc | 553 | 14.988 |
| Bỏ quảng cáo mã giới thiệu, cho vay, kiếm tiền | 174 | 14.814 |
| Bỏ đánh giá viết bằng chữ Trung, Nhật, Hàn | 6 | 14.808 |
| Bỏ dòng không còn chữ (chỉ có biểu tượng, số) | 81 | 14.727 |
| Bỏ dòng trùng hoặc mâu thuẫn nhãn sau chuẩn hóa | 449 | 14.278 |
| Gộp dòng gần trùng, cùng nhãn | 146 | 14.132 |

Bước lọc quảng cáo cần thiết vì hầu hết các nội dung này được chấm 4 đến 5 sao. Nếu giữ lại, mô hình sẽ học rằng các từ như "nhập mã", "nhận tiền" là dấu hiệu hài lòng. Ví dụ một đánh giá 5 sao bị loại: "Ai thích kiểu có nhiều chương trình để tự lựa thì thử TinChac nha, search đúng tên, tải về rồi xem hướng dẫn…".

Việc khử trùng lặp được làm **sau** khi chuẩn hóa văn bản và **trước** khi chia tập. Nếu chỉ khử trùng trên nội dung gốc, các câu như "Tốt", "tốt!!!", "tốttttt" vẫn được coi là khác nhau nhưng trở thành cùng một chuỗi sau chuẩn hóa, và có thể xuất hiện ở cả tập Train và Test. Bước cuối gộp thêm các câu chỉ khác nhau ở dấu thanh, khoảng trắng hoặc bị lặp lại nguyên câu.

### 2.2.2. Chuẩn hóa văn bản

Nội dung được chuẩn hóa để các cách viết khác nhau của cùng một từ trở về một dạng (Bảng 2.3).

Bảng 2.3. Các bước chuẩn hóa văn bản

| Bước | Trước | Sau |
|---|---|---|
| Chuẩn hóa Unicode, chữ thường | TUYỆT VỜI | tuyệt vời |
| Rút gọn chữ kéo dài | tốttttt | tốt |
| Đổi đơn vị nghìn | nhận 500k | nhận nghìn |
| Đổi từ viết tắt | app k dùng đc | ứng dụng không dùng được |
| Bỏ link, dấu câu, chữ số, biểu tượng | Lỗi!!! 😡 4 lần | lỗi lần |

Từ điển viết tắt gồm 42 mục thường gặp. Thứ tự các bước rất quan trọng. Ở phiên bản đầu, nhóm bỏ chữ số trước rồi mới đổi từ viết tắt, khiến "500k" còn lại "k" và bị đổi thành "không". Lỗi này ảnh hưởng 603 đánh giá và chèn thêm từ phủ định vào những câu vốn không có phủ định. Nhóm đã sửa bằng cách xử lý đơn vị nghìn trước, đồng thời viết kiểm thử tự động cho trường hợp này.

Nhóm giữ lại các từ như "không", "chưa", "nhưng" thay vì loại bỏ theo danh sách từ dừng, vì chúng quyết định chiều của quan điểm.

### 2.2.3. Gán nhãn và xử lý nhãn nghịch

Nhãn ban đầu được gán theo số sao, sau đó được rà soát hai lần để tìm các đánh giá có nội dung trái với số sao. Lần đầu lọc theo từ khóa khen, chê. Lần hai dùng một mô hình SVM để gợi ý 183 câu có nhãn đáng ngờ, sau đó đọc lại từng câu với sự hỗ trợ của công cụ AI và sửa 105 câu. Nhãn chỉ được sửa khi nội dung rõ ràng. Trong dữ liệu cuối có 196 nhãn đã sửa: 172 đánh giá 4 đến 5 sao chuyển thành Tiêu cực và 24 đánh giá 1 đến 3 sao chuyển thành Tích cực.

Bảng 2.4. Ví dụ các nhãn được sửa

| Số sao | Nội dung | Nhãn sau khi sửa |
|---|---|---|
| 5 | càng ngày càng tệ quá thất vọng | Tiêu cực |
| 5 | Grab rất tệ trong phần giải quyết vấn đề | Tiêu cực |
| 1 | shoppe hỗ trợ khách hàng rất tốt | Tích cực |
| 2 | cũng khá là tốt | Tích cực |

Các câu mơ hồ được giữ nguyên nhãn theo số sao. Việc sửa nhãn áp dụng cho cả tập Test, nên mục 4.1 báo cáo thêm kết quả khi chấm theo số sao gốc. Toàn bộ nhãn đã sửa được lưu trong tệp `data/nhan_da_sua.csv` để có thể kiểm tra lại.

## 2.3. Khám phá dữ liệu

### 2.3.1. Phân bố số sao và nhãn

Người dùng thường viết đánh giá khi rất không hài lòng hoặc rất hài lòng: riêng 1 sao và 5 sao đã chiếm 88,2% (Hình 2.1). Sau khi sửa nhãn, dữ liệu có 10.456 đánh giá Tiêu cực (74,0%) và 3.676 đánh giá Tích cực (26,0%). Mức lệch này được xử lý bằng trọng số lớp khi huấn luyện và bằng việc dùng Macro F1 khi đánh giá.

![Hình 2.1. Phân bố số sao (đỏ: 1-3 sao, xanh: 4-5 sao)|so_sao|9.5]

### 2.3.2. Phân bố theo ứng dụng

Tỷ lệ quan điểm khác nhau rõ rệt giữa các ứng dụng (Hình 2.2). Agribank và Grab có khoảng 88% đánh giá Tiêu cực, trong khi ZaloPay có 84,1% đánh giá Tích cực.

![Hình 2.2. Tỷ lệ quan điểm theo từng ứng dụng|ung_dung|10.5]

Hai điểm cần lưu ý:

- Đây là tỷ lệ trong **mẫu thu thập được**, không đại diện cho mức độ hài lòng của toàn bộ người dùng.
- Mô hình có thể học tên ứng dụng như một dấu hiệu của quan điểm. Mục 4.2 cho thấy điều này xảy ra với từ "grab".

Theo nền tảng, dữ liệu khá cân bằng: App Store có 7.410 đánh giá (52,4%) và Google Play có 6.722 đánh giá (47,6%).

### 2.3.3. Độ dài đánh giá

Đánh giá Tiêu cực dài hơn hẳn: trung vị 19 từ so với 6 từ của đánh giá Tích cực. Người dùng khi phàn nàn thường kể lại sự việc, còn khi khen thường chỉ viết vài từ. Một nửa số đánh giá có không quá 15 từ và 95% không quá 68 từ. Đánh giá dài nhất có 467 từ; nhóm giữ lại các đánh giá dài vì đó là phản hồi thật, và việc chuẩn hóa độ dài vector ở bước TF-IDF đã hạn chế ảnh hưởng của chúng.

### 2.3.4. Khía cạnh được nhắc đến

Nhóm trải nghiệm tổng thể chiếm 46,9% số đánh giá, tức là không nhắc rõ một vấn đề cụ thể. Trong số còn lại, nhóm vận chuyển, đặt xe (16,9%) và nhóm giao dịch, thanh toán (15,7%) được nhắc nhiều nhất. Ở sáu khía cạnh cụ thể, từ 86% đến 97% là phản hồi Tiêu cực, phù hợp với nhận xét ở mục 2.3.3: người dùng nêu chi tiết chủ yếu khi gặp vấn đề.

Hình 2.3 cho biết mỗi ứng dụng bị chê về vấn đề gì, tính trên 6.700 đánh giá Tiêu cực có nhắc đến một khía cạnh cụ thể.

![Hình 2.3. Tỷ lệ (%) các vấn đề bị chê ở từng ứng dụng|van_de|12]

Vấn đề bị chê nhiều nhất phù hợp với dịch vụ của từng ứng dụng. ShopeeFood (76,8%) và Grab (76,2%) bị chê chủ yếu về vận chuyển, đặt xe. Bốn ứng dụng ngân hàng và ví điện tử bị chê nhiều nhất về giao dịch, thanh toán, từ 42,7% ở MB Bank đến 70,1% ở ZaloPay. TikTok bị chê nhiều nhất về lỗi kỹ thuật (54,7%). Riêng Shopee có phản hồi trải đều hơn: vận chuyển dẫn đầu nhưng chỉ chiếm 38,3%. Nhờ vậy, đơn vị phát triển biết nên ưu tiên xử lý vấn đề nào trước.

Các tỷ lệ này chỉ nên xem là xu hướng, vì khía cạnh được xác định bằng từ khóa và chưa có người kiểm chứng (mục 4.5). ZaloPay chỉ có 107 đánh giá trong nhóm này nên kém chắc chắn hơn.

## 2.4. Chia tập dữ liệu

Dữ liệu được chia phân tầng theo nhãn với tỷ lệ 70/15/15, hạt giống ngẫu nhiên cố định là 42 (Bảng 2.5).

Bảng 2.5. Kích thước các tập dữ liệu

| Tập | Tiêu cực | Tích cực | Tổng | Vai trò |
|---|---|---|---|---|
| Train | 7.319 | 2.573 | 9.892 | Huấn luyện, chọn siêu tham số |
| Validation | 1.568 | 552 | 2.120 | Chọn thuật toán |
| Test | 1.569 | 551 | 2.120 | Báo cáo kết quả cuối |

Kiểm thử tự động xác nhận không có nội dung nào, kể cả dạng gần trùng theo quy tắc ở mục 2.2.1, xuất hiện ở hai tập khác nhau.

# 3. Mô hình

## 3.1. Biểu diễn văn bản bằng TF-IDF

Các thuật toán học máy cần đầu vào dạng số. Với bốn mô hình truyền thống, nhóm dùng TF-IDF: một từ có trọng số cao khi xuất hiện nhiều trong đánh giá đang xét nhưng hiếm trong toàn bộ dữ liệu [2]. Với từ t trong văn bản d, trọng số được tính như sau:

$$w(t,d)=\left(1+\ln tf(t,d)\right)\cdot\left(\ln\frac{1+N}{1+df(t)}+1\right)$$

Trong đó tf(t, d) là số lần t xuất hiện trong d, df(t) là số văn bản chứa t và N là tổng số văn bản trong tập huấn luyện. Dạng logarit của tf giúp một từ lặp lại nhiều lần không lấn át các từ khác. Sau đó mỗi vector được chia cho độ dài của nó để đánh giá ngắn và dài có thể so sánh được.

Bảng 3.1. Thiết lập TF-IDF

| Tham số | Giá trị | Lý do |
|---|---|---|
| `ngram_range` | (1, 2) | Cặp từ giúp nhận ra "không tốt", "quá tệ" |
| `min_df` | 2 | Bỏ từ chỉ có trong một văn bản, thường là lỗi gõ |
| `max_df` | 0,9 | Bỏ từ có ở hơn 90% văn bản |
| `sublinear_tf` | True | Dùng dạng logarit của tf |

Kết quả là 24.439 đặc trưng. Ma trận rất thưa: 99,87% phần tử bằng 0.

**Lựa chọn cách tách từ.** Tiếng Việt có nhiều từ ghép, nên nhóm so sánh văn bản tách theo khoảng trắng với văn bản đã tách từ bằng `underthesea` [9], cùng dùng LinearSVC và kiểm định chéo 5-fold trên tập Train.

Bảng 3.2. Ảnh hưởng của cách tách từ và n-gram

| Văn bản | Đặc trưng | Macro F1 (trung bình ± độ lệch chuẩn) |
|---|---|---|
| Tách theo khoảng trắng | Từ đơn | 89,26% ± 0,40% |
| **Tách theo khoảng trắng** | **Từ đơn và cặp từ** | **90,30% ± 0,44%** |
| Tách theo khoảng trắng | Từ đơn, cặp và bộ ba từ | 90,17% ± 0,32% |
| Tách bằng underthesea | Từ đơn | 88,51% ± 0,47% |
| Tách bằng underthesea | Từ đơn và cặp từ | 89,32% ± 0,47% |

Thêm cặp từ giúp tăng khoảng 1 điểm phần trăm, còn bộ ba từ không cải thiện thêm. Tách từ không có lợi trong trường hợp này. Nguyên nhân có thể là cặp từ đã nắm được phần lớn từ ghép hai tiếng, trong khi công cụ tách từ dễ sai với văn bản viết tắt, không dấu. Vì vậy nhóm chọn tách theo khoảng trắng, kết hợp từ đơn và cặp từ.

## 3.2. Các thuật toán được so sánh

### 3.2.1. Multinomial Naive Bayes (mô hình cơ sở)

Naive Bayes tính xác suất mỗi lớp dựa trên định lý Bayes, với giả định các từ độc lập với nhau khi đã biết lớp [3]:

$$\hat{y}=\arg\max_{c}\left(\ln P(c)+\sum_{t}w(t,d)\,\ln P(t\mid c)\right)$$

Mô hình huấn luyện rất nhanh và thường được dùng làm mốc so sánh cho phân loại văn bản. Hạn chế là giả định độc lập không đúng với ngôn ngữ tự nhiên. Siêu tham số cần chọn là hệ số làm trơn alpha.

### 3.2.2. Logistic Regression

Logistic Regression ước lượng xác suất một đánh giá thuộc lớp Tích cực bằng hàm sigmoid của tổ hợp tuyến tính các đặc trưng:

$$P(y=1\mid x)=\frac{1}{1+e^{-(w^{T}x+b)}}$$

Trọng số w được học bằng cách cực tiểu hóa hàm mất mát entropy chéo kết hợp điều chuẩn L2. Tham số C điều khiển mức điều chuẩn: C càng nhỏ, điều chuẩn càng mạnh. Để kiểm tra lại cách hiểu thuật toán, nhóm tự viết phần huấn luyện bằng NumPy theo phương pháp hạ dốc (`src/logistic_tu_viet.py`). Bản tự viết đạt Macro F1 90,58% trên Test, so với 90,64% của scikit-learn, và cho cùng kết quả ở 2.117 trên 2.120 câu.

### 3.2.3. Linear Support Vector Machine (LinearSVC)

SVM tìm siêu phẳng phân tách hai lớp với lề lớn nhất [4]. Với nhãn quy ước là -1 và +1, LinearSVC giải bài toán:

$$\min_{w,b}\;\frac{1}{2}\lVert w\rVert^{2}+C\sum_{i=1}^{n}\max\left(0,\,1-y_{i}(w^{T}x_{i}+b)\right)^{2}$$

SVM tuyến tính thường hiệu quả với văn bản vì dữ liệu có số chiều lớn, thưa và nhiều đặc trưng cùng mang thông tin [5].

### 3.2.4. Random Forest

Random Forest kết hợp nhiều cây quyết định, mỗi cây học trên một mẫu bootstrap và chỉ xét một tập con đặc trưng ngẫu nhiên tại mỗi nút [6]. Mô hình bắt được quan hệ phi tuyến, nhưng với dữ liệu thưa hàng chục nghìn chiều, nhiều đặc trưng được chọn ngẫu nhiên không mang thông tin.

### 3.2.5. ViSoBERT, PhoBERT và BamiBERT

Bốn mô hình trên chỉ xét từ và cặp từ, không hiểu ngữ cảnh của cả câu. Vì vậy nhóm so sánh thêm với ViSoBERT [10], một mô hình ngôn ngữ dựa trên kiến trúc Transformer [11]. Trong Transformer, biểu diễn của mỗi từ được tính từ các từ khác trong câu bằng cơ chế chú ý:

$$Attention(Q,K,V)=softmax\left(\frac{QK^{T}}{\sqrt{d_{k}}}\right)V$$

Trong đó Q, K, V là các ma trận truy vấn, khóa và giá trị được tính từ biểu diễn của các từ, $d_k$ là số chiều của khóa. Nhờ vậy từ "lag" trong "hết lag" và trong "quá lag" có thể có biểu diễn khác nhau.

Nhóm chọn ViSoBERT vì ba lý do:

- Mô hình được tiền huấn luyện trên bình luận tiếng Việt từ Facebook, TikTok và YouTube, gần với cách viết trong đánh giá ứng dụng.
- Bộ tách từ của mô hình được xây dựng riêng cho văn bản mạng xã hội, nên đọc được nội dung gốc, kể cả biểu tượng cảm xúc, mà không cần chuẩn hóa.
- Mô hình có khoảng 97 triệu tham số, vừa với GPU 4 GB của nhóm.

Nhóm so sánh thêm với PhoBERT [7], từng đạt Accuracy 92,74% trên đánh giá điện thoại tiếng Việt [12], và BamiBERT [13], công bố tháng 7/2026. Cả hai học từ văn bản tổng quát; riêng PhoBERT cần tách từ bằng underthesea trước. Ba mô hình được tinh chỉnh (fine-tune) như nhau: thêm lớp phân loại hai nhãn, rồi huấn luyện tiếp toàn bộ tham số trên tập Train.

## 3.3. Xử lý lệch lớp

Với Logistic Regression và LinearSVC, nhóm thử thêm lựa chọn cân bằng lớp (tham số `class_weight`). Khi đó lỗi trên lớp c được nhân với trọng số:

$$\alpha_{c}=\frac{n}{2\,n_{c}}$$

với n là số mẫu huấn luyện và $n_c$ là số mẫu của lớp c. Lớp Tích cực ít mẫu hơn nên mỗi lỗi ở lớp này bị phạt nặng hơn. Cách này không tạo thêm mẫu giả và không cần thay đổi dữ liệu. Ba mô hình tiền huấn luyện cũng dùng trọng số này.

## 3.4. Quy trình huấn luyện và chọn mô hình

Bốn mô hình truyền thống được cài đặt bằng scikit-learn [8], còn ba mô hình tiền huấn luyện bằng PyTorch và thư viện Transformers. Nhóm tách riêng ba việc để kết quả trên tập Test không bị lạc quan quá mức:

1. **Chọn siêu tham số:** với bốn mô hình truyền thống, dùng `GridSearchCV` với kiểm định chéo phân tầng 5-fold trên tập Train, theo Macro F1. TF-IDF nằm trong `Pipeline`, nên ở mỗi fold từ điển chỉ được học từ phần huấn luyện của fold đó.
2. **Chọn thuật toán:** so sánh Macro F1 của bảy mô hình trên tập Validation ở lần huấn luyện đầu (hạt giống 42).
3. **Báo cáo:** tính các chỉ số trên tập Test. Kết quả Test không được dùng để chọn mô hình.

Bảng 3.3 liệt kê các giá trị đã thử và lựa chọn tốt nhất của từng mô hình truyền thống.

Bảng 3.3. Không gian siêu tham số và giá trị tốt nhất

| Mô hình | Giá trị thử | Tốt nhất | Macro F1 (CV) |
|---|---|---|---|
| Naive Bayes | alpha: 0,1; 0,5; 1 | alpha = 0,1 | 86,79% |
| Logistic Regression | C: 0,1; 0,5; 1; 2; 5. Cân bằng lớp: có, không | C = 5, có cân bằng | 90,06% |
| LinearSVC | C: 0,1; 0,5; 1; 2; 5. Cân bằng lớp: có, không | C = 1, không cân bằng | 90,30% |
| Random Forest | Độ sâu tối đa: 30; không giới hạn (100 cây) | Không giới hạn | 87,66% |

Kết quả trên lưới cho thấy LinearSVC ít nhạy với C trong khoảng 0,5 đến 2. Cân bằng lớp có tác dụng rõ nhất khi C nhỏ: với C = 0,1 và không cân bằng lớp, Logistic Regression chỉ đạt 71,8%.

Với ba mô hình tiền huấn luyện, nhóm dùng các giá trị thông dụng thay vì tìm trên lưới vì mỗi lần huấn luyện khá lâu (Bảng 3.4). Số epoch được chọn bằng tập Validation. Với ViSoBERT, Macro F1 sau ba epoch là 92,62%, 93,11% và 93,11%, gần như không tăng ở epoch cuối.

Bảng 3.4. Thiết lập tinh chỉnh các mô hình tiền huấn luyện

| Thiết lập | Giá trị |
|---|---|
| Đầu vào | Nội dung gốc (PhoBERT: đã tách từ), tối đa 128 token |
| Bộ tối ưu | AdamW, tốc độ học 0,00002, weight decay 0,01 |
| Lịch tốc độ học | Tăng dần trong 10% số bước đầu, sau đó giảm tuyến tính |
| Kích thước batch, số epoch | 16 mẫu, 3 epoch |
| Phần cứng | GPU AMD Radeon RX 6550M 4 GB |
| Thời gian mỗi lần | ViSoBERT 14-17, BamiBERT 17-25, PhoBERT 34-36 phút |

## 3.5. Các độ đo đánh giá

Với mỗi lớp, Precision là tỷ lệ đúng trong số mẫu được dự đoán thuộc lớp đó, Recall là tỷ lệ mẫu của lớp được tìm ra, và F1 là trung bình điều hòa của hai giá trị:

$$F_{1}=\frac{2\cdot Precision\cdot Recall}{Precision+Recall}$$

Macro F1 là trung bình cộng F1 của hai lớp, bất kể số mẫu.

# 4. Kết quả và thảo luận

## 4.1. So sánh các mô hình

Bảng 4.1. Kết quả bảy mô hình (Precision, Recall, F1 tính trung bình macro)

| Mô hình | F1 (Val) | Accuracy (Test) | Precision (Test) | Recall (Test) | F1 (Test) |
|---|---|---|---|---|---|
| Naive Bayes | 87,78% | 90,61% | 91,25% | 83,83% | 86,67% |
| Logistic Regression | 91,33% | 92,78% | 90,57% | 90,71% | 90,64% |
| LinearSVC | 91,25% | 93,30% | 92,18% | 90,12% | 91,08% |
| Random Forest | 88,37% | 92,22% | 91,56% | 87,74% | 89,41% |
| BamiBERT | 91,37% | 93,25% | 91,29% | 91,14% | 91,22% |
| PhoBERT | 92,58% | 93,92% | 92,55% | 91,47% | 91,99% |
| **ViSoBERT** | **93,11%** | **94,58%** | **93,24%** | **92,57%** | **92,90%** |

![Hình 4.1. Macro F1 trên tập Validation và Test|so_sanh|11.5]

Ở lần huấn luyện đầu, ViSoBERT có Macro F1 cao nhất trên Validation nên được chọn theo quy trình ở mục 3.4. Một số nhận xét:

- Cả bảy mô hình đều vượt xa mốc 42,53% của cách đoán toàn bộ là Tiêu cực.
- **ViSoBERT tốt hơn rõ so với các mô hình truyền thống.** Trên Test, mô hình hơn Logistic Regression 2,26 điểm phần trăm. Khoảng tin cậy 95% của chênh lệch (bootstrap 2.000 lần) là từ 0,90 đến 3,64 điểm; so với LinearSVC là từ 0,49 đến 3,12 điểm.
- **ViSoBERT và PhoBERT ngang nhau trên Validation.** Qua ba lần huấn luyện với hạt giống khác nhau, Macro F1 trung bình của ViSoBERT, PhoBERT và BamiBERT trên Validation là 92,92 ± 0,18, 92,95 ± 0,33 và 91,17 ± 0,22. ViSoBERT chỉ cao hơn PhoBERT ở lần đầu. Nhóm vẫn giữ ViSoBERT vì huấn luyện nhanh hơn gấp đôi và không cần tách từ. Trên Test, các giá trị là 92,62 ± 0,26, 91,95 ± 0,11 và 91,30 ± 0,09. Chênh lệch với PhoBERT trong Bảng 4.1 là 0,90 điểm, khoảng tin cậy 95% từ -0,16 đến 1,96 có chứa 0 nên chưa thể khẳng định ViSoBERT tốt hơn hẳn.
- **Logistic Regression và LinearSVC gần như tương đương.** Khoảng tin cậy 95% của chênh lệch trên Test là từ -0,34 đến 1,20 điểm. Logistic Regression cao hơn trên Validation nên được dùng làm mốc so sánh.

Khoảng tin cậy 95% cho Macro F1 của ViSoBERT trên Test là từ 91,58% đến 94,13%. Nếu chấm theo số sao gốc, không dùng các nhãn đã sửa, ViSoBERT đạt 91,21% và Logistic Regression đạt 89,00%. Thứ tự không đổi.

ViSoBERT cần nhiều tài nguyên hơn: 14-17 phút huấn luyện trên GPU và 375 MB lưu trữ, còn Logistic Regression chưa đến 1 giây nên hợp với máy yếu.

## 4.2. Kết quả chi tiết của mô hình được chọn

Bảng 4.2. Kết quả theo từng lớp của ViSoBERT trên tập Test

| Lớp | Precision | Recall | F1 | Số mẫu |
|---|---|---|---|---|
| Tiêu cực | 95,95% | 96,75% | 96,35% | 1.569 |
| Tích cực | 90,52% | 88,38% | 89,44% | 551 |
| **Trung bình macro** | **93,24%** | **92,57%** | **92,90%** | **2.120** |

![Hình 4.2. Ma trận nhầm lẫn của Logistic Regression và ViSoBERT trên tập Test|nham_lan|12]

ViSoBERT dự đoán đúng 2.005 trên 2.120 đánh giá. Số lần đoán sai giảm từ 153 của Logistic Regression xuống 115, ở cả hai chiều nhầm lẫn. Lớp Tiêu cực được nhận diện tốt hơn, một phần vì có nhiều dữ liệu hơn. Với mục tiêu phát hiện phản hồi xấu, mô hình tìm được 96,75% số đánh giá Tiêu cực.

**Các từ ảnh hưởng đến dự đoán.** ViSoBERT không có trọng số riêng cho từng từ, nên nhóm dùng Logistic Regression để xem dữ liệu chứa những dấu hiệu nào (Hình 4.3).

![Hình 4.3. Các từ, cụm từ có trọng số lớn nhất trong Logistic Regression|trong_so|12.5]

Phần lớn các từ đều hợp lý: "tệ", "lỗi", "chán", "chậm" ở phía Tiêu cực và "tốt", "nhanh", "tuyệt", "dễ" ở phía Tích cực. Hai điểm đáng chú ý:

- **"grab"** có trọng số nghiêng về Tiêu cực, trong khi 88,4% đánh giá Grab trong dữ liệu là Tiêu cực. Đây là thiên lệch từ dữ liệu: một câu trung tính có chữ "grab" sẽ bị kéo về phía Tiêu cực.
- **"hơi lag"** và **"mong"** nghiêng về Tích cực, vì hay gặp trong đánh giá 4 đến 5 sao có góp ý nhẹ. Mô hình học đúng theo số sao, nhưng khác với cách con người hiểu câu chữ.

## 4.3. Phân tích lỗi

ViSoBERT dự đoán sai 115 đánh giá (5,42%), gồm 51 trường hợp Tiêu cực bị đoán thành Tích cực và 64 trường hợp ngược lại. So với Logistic Regression, ViSoBERT sửa được 83 câu nhưng lại đoán sai 45 câu mà Logistic Regression đoán đúng; 70 câu cả hai cùng sai.

### 4.3.1. Lỗi tập trung ở đâu

Tỷ lệ sai cao nhất ở các mức sao trung gian (Hình 4.4). Với đánh giá 4 sao, ViSoBERT vẫn sai 41,5%, trong khi với 1 sao chỉ sai 1,7%. Đánh giá 3 và 4 sao thường vừa khen vừa chê, còn nhãn chỉ có hai giá trị. Như vậy một phần lỗi đến từ cách định nghĩa nhãn chứ không chỉ từ mô hình.

![Hình 4.4. Tỷ lệ dự đoán sai theo số sao|loi_theo_sao|11.5]

Bảng 4.3. Tỷ lệ dự đoán sai theo ứng dụng, nền tảng và kiểu câu trên tập Test

| Nhóm | Số mẫu | Logistic Regression | ViSoBERT |
|---|---|---|---|
| ZaloPay | 147 | 3,4% | 1,4% |
| Agribank | 244 | 4,9% | 2,5% |
| ShopeeFood | 244 | 2,9% | 2,9% |
| Grab | 241 | 6,2% | 2,9% |
| MoMo | 260 | 8,5% | 6,2% |
| Shopee | 536 | 7,8% | 6,3% |
| MB Bank | 225 | 9,3% | 8,9% |
| TikTok | 223 | 13,0% | 10,3% |
| App Store | 1.105 | 4,8% | 3,3% |
| Google Play | 1.015 | 9,9% | 7,8% |
| Câu có từ "nhưng" | 166 | 7,2% | 4,2% |
| Câu có từ phủ định | 912 | 5,4% | 3,4% |

ViSoBERT có tỷ lệ sai thấp hơn hoặc bằng Logistic Regression ở mọi nhóm. TikTok có tỷ lệ sai cao nhất ở cả hai mô hình; các mẫu sai của ứng dụng này có nhiều tiếng lóng và nội dung không nói về ứng dụng. Mỗi ứng dụng chỉ có 147 đến 536 mẫu, nên chênh lệch nhỏ giữa các ứng dụng chưa chắc có ý nghĩa.

**Ứng dụng chưa từng học.** Vì dữ liệu gộp từ 8 ứng dụng khác nhau, nhóm thử bỏ hẳn một ứng dụng khỏi tập Train rồi dự đoán chính ứng dụng đó, lặp lại cho cả 8, dùng Logistic Regression. Accuracy chung chỉ giảm từ 92,78% xuống 92,03%, cho thấy phần lớn dấu hiệu khen, chê là chung giữa các ứng dụng.

### 4.3.2. ViSoBERT cải thiện được gì

Bảng 4.4 là các câu trong tập Test mà Logistic Regression đoán sai nhưng ViSoBERT đoán đúng.

Bảng 4.4. Ví dụ ViSoBERT đoán đúng, Logistic Regression đoán sai

| Nội dung | Sao | Nhãn đúng | Đặc điểm |
|---|---|---|---|
| hết lag em quay lại đánh 5 sao🥰 | 5 | Tích cực | "hết lag" ngược nghĩa với "lag" |
| không thể chê được vào đâu | 5 | Tích cực | Phủ định của từ chê |
| tui hông hài lòng với cái app nầy rồi nha | 1 | Tiêu cực | Phủ định viết theo tiếng địa phương |
| shipper nói chuyện cộc cằn | 1 | Tiêu cực | Từ chê ít gặp |
| Toàn bị crash app. Toàn bị crash app | 1 | Tiêu cực | Từ tiếng Anh |

### 4.3.3. Các nhóm nguyên nhân còn lại

Từ danh sách các mẫu ViSoBERT đoán sai, nhóm rút ra năm nguyên nhân thường gặp. Các ví dụ dưới đây được lấy nguyên văn từ tập Test.

Bảng 4.5. Ví dụ ViSoBERT dự đoán sai và nguyên nhân

| Nội dung | Sao | Thực tế → Dự đoán | Nguyên nhân |
|---|---|---|---|
| Chuyển chậm. Chuyển chậm | 4 | Tích cực → Tiêu cực | Nhãn nhiễu: số sao không khớp nội dung |
| dep | 1 | Tiêu cực → Tích cực | Nhãn nhiễu, không dấu |
| ứng dụng hơi lag và tự động thoát khi vào app | 4 | Tích cực → Tiêu cực | Đánh giá 4 sao kèm phàn nàn |
| Nhiều đồ đẹp nhưng hơi đắt | 3 | Tiêu cực → Tích cực | Vừa khen vừa chê |
| Cũng được nhưng mà tải hơi lâu | 2 | Tiêu cực → Tích cực | Vừa khen vừa chê |
| chinh sach nên tốt hơn cho nguoi lao dong | 1 | Tiêu cực → Tích cực | Góp ý, không dấu, chứa từ "tốt" |
| b. cho hỏi thẻ viettel pay có liên kết với mbbank ko ạ | 3 | Tiêu cực → Tích cực | Câu hỏi, không khen chê |
| giao dịch quá dễ | 5 | Tích cực → Tiêu cực | Mô hình hiểu sai từ "quá" |
| quá nhiều đồ rẻ | 5 | Tích cực → Tiêu cực | Mô hình hiểu sai từ "quá" |

1. **Nhãn nhiễu.** Nội dung trái với số sao nhưng chưa được phát hiện khi sửa nhãn. Trong các trường hợp này, dự đoán của mô hình thường hợp lý hơn nhãn.
2. **Vừa khen vừa chê.** Hai lớp không đủ để mô tả các câu này, và nhãn phụ thuộc vào số sao người viết chọn.
3. **Góp ý, câu hỏi.** Nội dung không thể hiện khen chê nhưng vẫn bị gán một trong hai nhãn.
4. **Câu vô nghĩa hoặc quá ngắn.** Mô hình gần như không có thông tin để quyết định.
5. **Mô hình hiểu sai.** Một số câu đơn giản vẫn bị đoán sai, có thể do từ như "quá" hay đi với lời chê trong tập Train.

### 4.3.4. Hướng khắc phục

Từ các nguyên nhân trên, những việc có thể cải thiện kết quả gồm: gán nhãn thủ công cho nhóm 3 và 4 sao thay vì dựa vào số sao; thêm lớp Trung tính hoặc Lẫn lộn; và bổ sung các câu khen có từ phủ định hoặc từ "quá" vào tập Train.

## 4.4. Ảnh hưởng của việc làm sạch dữ liệu

Nhóm so sánh kết quả trước và sau khi làm sạch lại dữ liệu. Các giá trị dưới đây là Macro F1 trung bình của kiểm định chéo 5-fold, lặp lại với 3 cách chia khác nhau, cùng dùng LinearSVC với C = 0,5 và có cân bằng lớp.

Bảng 4.6. Đóng góp của từng bước làm sạch

| Dữ liệu | Số mẫu | Macro F1 |
|---|---|---|
| Phiên bản cũ, còn quảng cáo và nội dung trùng | 14.910 | 89,84% |
| Bỏ quảng cáo và nội dung trùng | 14.278 | 89,00% |
| Thêm sửa lỗi chuẩn hóa văn bản | 14.278 | 89,14% |
| Thêm sửa nhãn nghịch, lần 1 | 14.278 | 89,64% |
| Thêm sửa nhãn lần 2 và gộp câu gần trùng | 14.132 | 90,53% |

Điểm giảm khi bỏ quảng cáo và nội dung trùng vì đây là những mẫu dễ đoán: các câu quảng cáo giống nhau, còn các câu trùng có thể đã xuất hiện trong phần huấn luyện. Điểm cao hơn của phiên bản cũ vì vậy không có nghĩa là mô hình cũ tốt hơn. Sửa lỗi văn bản và sửa nhãn làm điểm tăng trở lại. Một phần mức tăng ở hai bước cuối là do nhãn dùng để chấm điểm cũng đã được sửa. Riêng ở lần 2, các câu cần xem lại do một mô hình SVM gợi ý, nên kết quả có thể thuận lợi hơn cho các mô hình tuyến tính.

## 4.5. Mở rộng: phân loại khía cạnh

Nhóm huấn luyện thêm một mô hình LinearSVC để xếp đánh giá vào 7 khía cạnh, dùng cùng đặc trưng TF-IDF.

Bảng 4.7. Kết quả phân loại khía cạnh trên tập Test

| Khía cạnh | Precision | Recall | F1 | Số mẫu |
|---|---|---|---|---|
| Trải nghiệm tổng thể | 94,51% | 97,65% | 96,05% | 1.022 |
| Vận chuyển và đặt xe | 95,74% | 94,93% | 95,33% | 355 |
| Giao dịch, thanh toán | 92,06% | 93,55% | 92,80% | 310 |
| Bảo mật, xác thực | 93,96% | 91,50% | 92,72% | 153 |
| Quảng cáo, thông báo | 93,18% | 89,13% | 91,11% | 46 |
| Hiệu năng, lỗi kỹ thuật | 94,70% | 84,62% | 89,38% | 169 |
| Dịch vụ, CSKH | 96,23% | 78,46% | 86,44% | 65 |
| **Trung bình macro** | **94,34%** | **89,98%** | **91,98%** | **2.120** |

Kết quả này cần được hiểu đúng: nhãn khía cạnh được sinh từ bộ luật từ khóa, nên điểm số chỉ cho biết mô hình **học lại bộ luật** tốt đến đâu, chưa chứng minh mô hình phân loại đúng theo cách hiểu của con người. Để đánh giá thật sự, cần một tập mẫu được gán khía cạnh bằng tay.

## 4.6. Dự đoán trên dữ liệu mới

Bảng 4.8 so sánh hai mô hình trên các câu tự viết. Với Logistic Regression, điểm dương ứng với Tích cực, điểm âm ứng với Tiêu cực. Với ViSoBERT, số trong ngoặc là xác suất mô hình gán cho nhãn đã chọn. Cột khía cạnh lấy từ mô hình ở mục 4.5.

Bảng 4.8. Dự đoán trên các câu tự viết

| Câu đầu vào | Logistic Regression | ViSoBERT | Khía cạnh |
|---|---|---|---|
| App chuyển tiền rất nhanh, giao diện mới mượt mà dễ dùng lắm! | Tích cực (+3,71) | Tích cực (99,95%) | Giao dịch, thanh toán |
| Tài xế giao hàng quá lâu, đồ ăn bị nguội ngắt thái độ lại cọc cằn. | Tiêu cực (-3,45) | Tiêu cực (99,98%) | Vận chuyển và đặt xe |
| Bị trừ tiền 500k mà tài khoản bên kia không nhận được, gọi tổng đài mãi không ai bắt máy. | Tiêu cực (-5,96) | Tiêu cực (99,98%) | Giao dịch, thanh toán |
| App tốt nhưng dạo này hay bị lỗi, vào không được | Tiêu cực (-0,20) | **Tích cực (79,18%)** | Trải nghiệm tổng thể |
| ko tệ chút nào | **Tiêu cực (-5,07)** | **Tiêu cực (72,73%)** | Trải nghiệm tổng thể |
| App này không hề tệ như mọi người nói | **Tiêu cực (-3,70)** | **Tiêu cực (99,97%)** | Trải nghiệm tổng thể |

Ba câu đầu có quan điểm rõ ràng và cả hai mô hình đều đúng. Ba câu sau được chọn để thử giới hạn; các ô in đậm là dự đoán không hợp lý. Cả hai mô hình đều chưa hiểu "không tệ" là lời khen, và ViSoBERT còn sai với xác suất rất cao. Vì vậy xác suất của mô hình không nên được hiểu là mức độ chắc chắn đúng.

**Chương trình demo.** Nhóm xây dựng giao diện web bằng Streamlit (Hình 4.5), cho phép nhập một đánh giá để xem quan điểm, khía cạnh và các từ ảnh hưởng đến dự đoán; tải lên tệp CSV hoặc Excel để phân tích hàng loạt; và xem thống kê theo từng ứng dụng. Phần nhập câu dùng Logistic Regression vì chạy nhanh, không cần GPU và giải thích được từng dự đoán.

![Hình 4.5. Giao diện demo khi phân tích một đánh giá|demo|9.5]

## 4.7. Nhận biết khi nào mô hình không chắc chắn

Các mô hình trên luôn trả lời, kể cả khi đang phân vân, và người dùng không biết 5,42% câu sai nằm ở đâu. Mục 4.3 cho thấy tỷ lệ lỗi cao hẳn ở những câu khó, nên nhóm áp dụng phân loại có quyền từ chối (selective classification) [14]: câu nào mô hình không chắc thì chuyển cho người đọc.

Độ chắc chắn được đo bằng khoảng cách tới ranh giới, tức là chênh lệch tuyệt đối giữa hai điểm số ViSoBERT gán cho lớp Tích cực và Tiêu cực. Cách này không cần huấn luyện lại. Ngưỡng được chọn trên Validation sao cho 10% câu gần ranh giới nhất bị chuyển, rồi giữ nguyên khi áp dụng lên Test.

Bảng 4.9. Kết quả trên tập Test khi chuyển câu khó cho người đọc

| Mức chọn trên Validation | Số câu chuyển | Mô hình trả lời | Tỷ lệ sai của phần trả lời | Lỗi chặn được |
|---|---|---|---|---|
| 0% | 0 | 100% | 5,42% | 0/115 |
| 5% | 106 | 95,0% | 3,72% | 40/115 |
| **10%** | **233** | **89,0%** | **2,38%** | **70/115** |
| 15% | 324 | 84,7% | 1,67% | 85/115 |
| 20% | 422 | 80,1% | 1,06% | 97/115 |

Nếu chuyển ngẫu nhiên, tỷ lệ sai trung bình vẫn là 5,42%. Ở mức 10%, khoảng tin cậy 95% của mức giảm là từ 2,31 đến 3,80 điểm phần trăm. Trong 233 câu bị chuyển, mô hình đoán sai 30%, và có tới 34 trên 65 câu 4 sao của tập Test. Ngưỡng tìm được ứng với xác suất khoảng 99,5%, cho thấy mô hình thường tự tin quá mức và không thể đặt ngưỡng theo cảm tính.

Bảng 4.10. So sánh các cách đo độ chắc chắn, cùng chuyển khoảng 10% số câu

| Cách đo | Tỷ lệ sai (Val) | Tỷ lệ sai (Test) |
|---|---|---|
| Độ dài câu | 5,16% | 5,24% |
| So với Logistic Regression | 2,52% | 2,83% |
| **Khoảng cách tới ranh giới** | **2,46%** | **2,38%** |
| Trung bình ba lần huấn luyện | 2,20% | 2,11% |

Trung bình ba lần huấn luyện tốt hơn một chút nhưng cần chạy ba mô hình, nên nhóm chọn cách đơn giản hơn. Mức 10% là sự cân bằng giữa công sức người đọc và tỷ lệ sai, có thể điều chỉnh trong demo (Hình 4.6).

![Hình 4.6. Demo cho phép chọn mức chuyển câu khó cho người đọc|demo_nghi_ngo|9.5]

Demo cũng cảnh báo khi số sao trái với nội dung. Trong 507 đánh giá 5 sao của tập Test, ViSoBERT xếp 51 câu là Tiêu cực. Đây là gợi ý để xem lại, vì có câu mô hình đoán nhầm.

Cách làm này còn ba giới hạn. Tỷ lệ 2,38% chỉ tính trên phần mô hình trả lời. Vẫn có 45 câu mô hình rất chắc nhưng sai. Bước này được bổ sung sau khi nhóm đã xem kết quả Test, nên cần kiểm tra lại trên dữ liệu mới.

## 4.8. Thảo luận

**Những điểm đạt được.** Nhóm đã xây dựng bộ dữ liệu thật gồm 14.132 đánh giá đã làm sạch, so sánh bảy mô hình theo cùng một cách chia tập, và đạt Macro F1 92,90% trên tập Test. Khi chuyển 11,0% số câu khó cho người đọc, tỷ lệ sai của phần còn lại giảm từ 5,42% xuống 2,38%. Các bước làm sạch, huấn luyện đều có thể chạy lại với hạt giống ngẫu nhiên cố định và có kiểm thử tự động đi kèm.

**Những hạn chế.**

- Nhãn dựa chủ yếu vào số sao nên còn nhiễu, đặc biệt ở mức 3 và 4 sao. Việc sửa nhãn chưa phát hiện hết, và các nhãn đã sửa chưa được nhiều người kiểm chứng độc lập.
- Mẫu thu thập không đại diện cho toàn bộ người dùng, và tỷ lệ quan điểm khác nhau nhiều giữa các ứng dụng khiến mô hình học cả tên ứng dụng.
- Các mô hình tiền huấn luyện mới được thử với một bộ siêu tham số. ViSoBERT vẫn sai với một số câu phủ định mang nghĩa khen.
- Dữ liệu không có thông tin giới tính, độ tuổi hay vùng miền, nên nhóm chưa kiểm tra được thiên lệch theo các thuộc tính này.
- Demo chạy trên máy cá nhân; ViSoBERT mới hiển thị kết quả đã lưu, chưa dự đoán trực tiếp câu mới.

# Kết luận

Bài tập đã giải quyết bài toán phân tích quan điểm đánh giá ứng dụng di động tiếng Việt theo đầy đủ quy trình học máy. Trong bảy mô hình, nhóm chọn ViSoBERT, với Accuracy 94,58% và Macro F1 92,90% trên 2.120 đánh giá chưa dùng trong huấn luyện. Logistic Regression kết hợp TF-IDF đạt Macro F1 90,64%, thấp hơn nhưng nhẹ và dễ giải thích hơn, nên phù hợp cho demo. PhoBERT ngang ViSoBERT trên Validation khi tính trung bình ba lần huấn luyện, nhưng cần thời gian huấn luyện gấp hơn hai lần. Mô hình còn nhận ra được phần lớn câu mình dễ sai để nhờ người đọc, thay vì luôn đưa ra câu trả lời.

Bài học quan trọng nhất là phải kiểm tra kỹ dữ liệu trước khi tin vào điểm số. Những lỗi nhỏ trong chuẩn hóa văn bản, quảng cáo trá hình và nội dung trùng giữa các tập đều có thể làm sai lệch kết quả mà điểm số không cho thấy ngay.

Hướng phát triển tiếp theo là gán nhãn tay cho nhóm đánh giá 3 và 4 sao và cho ViSoBERT dự đoán trực tiếp trong demo.

# Tài liệu tham khảo

[1] B. Pang and L. Lee, "Opinion Mining and Sentiment Analysis," Foundations and Trends in Information Retrieval, vol. 2, no. 1-2, pp. 1-135, 2008.

[2] G. Salton and C. Buckley, "Term-weighting approaches in automatic text retrieval," Information Processing & Management, vol. 24, no. 5, pp. 513-523, 1988.

[3] A. McCallum and K. Nigam, "A Comparison of Event Models for Naive Bayes Text Classification," in AAAI-98 Workshop on Learning for Text Categorization, 1998, pp. 41-48.

[4] C. Cortes and V. Vapnik, "Support-vector networks," Machine Learning, vol. 20, no. 3, pp. 273-297, 1995.

[5] T. Joachims, "Text categorization with Support Vector Machines: Learning with many relevant features," in European Conference on Machine Learning (ECML), 1998, pp. 137-142.

[6] L. Breiman, "Random Forests," Machine Learning, vol. 45, no. 1, pp. 5-32, 2001.

[7] D. Q. Nguyen and A. T. Nguyen, "PhoBERT: Pre-trained language models for Vietnamese," in Findings of the Association for Computational Linguistics: EMNLP 2020, 2020, pp. 1037-1042.

[8] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," Journal of Machine Learning Research, vol. 12, pp. 2825-2830, 2011.

[9] Underthesea, "Vietnamese NLP Toolkit." [Trực tuyến]. Địa chỉ: https://github.com/undertheseanlp/underthesea.

[10] Q.-N. Nguyen, T. C. Phan, D.-V. Nguyen, and K. V. Nguyen, "ViSoBERT: A Pre-Trained Language Model for Vietnamese Social Media Text Processing," in Proceedings of EMNLP 2023. arXiv:2310.11166.

[11] A. Vaswani et al., "Attention Is All You Need," in Advances in Neural Information Processing Systems, vol. 30, 2017.

[12] N. M. Tan, N. B. Hung, and S. V. Valerievich, "Fine-tuned PhoBERT for sentiment analysis of Vietnamese phone reviews," CTU Journal of Innovation and Sustainable Development, vol. 16, Special Issue on ISDS, pp. 52-57, 2024.

[13] D. Q. Nguyen, T. Pham, C. Tran, and L. T. Nguyen, "BamiBERT: A New BERT-based Language Model for Vietnamese," arXiv:2607.02259, 2026.

[14] Y. Geifman and R. El-Yaniv, "Selective Classification for Deep Neural Networks," in Advances in Neural Information Processing Systems, vol. 30, 2017.
