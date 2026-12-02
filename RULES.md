# Quy tắc Day 19

- Đây là bài cá nhân. Tự gán bộ test và vòng 0. Từ vòng 1, bạn dùng nhãn gợi ý do model của mình tạo, rồi tự soát, sửa và duyệt từng ảnh. Tự phân tích kết quả trong báo cáo. Với các cách dùng AI khác, làm theo hướng dẫn của lớp.
- Gán và duyệt đủ 30 ảnh test, rồi commit nhãn và mã SHA-256 trước khi chạy baseline hoặc train. Sau khi thấy kết quả, giữ nguyên bộ test. Chỉ dùng ảnh trong pool để train.
- Dùng cùng [hướng dẫn gán nhãn](docs/GUIDELINE.md) cho test và mọi vòng train. Ảnh không có vật đạt tiêu chí vẫn có thể được duyệt với 0 box. Cả bộ test phải có ít nhất một box hợp lệ.
- Vòng 0 chọn 20 ảnh từ pool. Ở các vòng sau, dùng nguyên danh sách model chọn. Ghi rõ số ảnh đã duyệt và số ảnh được chọn nếu nộp một vòng chưa hoàn thành.
- Giữ số liệu do công cụ sinh ra. Giải thích kết quả trong báo cáo, kể cả khi mAP giảm. Dùng cùng bộ test, weight khởi tạo và cấu hình để so sánh các vòng.
- Bảo vệ thông tin cá nhân, giữ giấy phép và ghi nguồn ảnh. Dùng repo private mặc định.

## Nộp đúng hạn

Xem hạn nộp trong [SUBMISSION.md](SUBMISSION.md). Theo quy định chung, bài nộp sau hạn bị trừ điểm. Giữ nguyên bản đã nộp sau khi hết hạn. [Quy định chung AI20K](https://docs.google.com/document/d/1B8_fm3z2rF3puF3ehDucY5ZThoDqWEu2QV7tPaaq13g/edit)

Các tiêu chí, số điểm và cách xử lý vi phạm khi làm bài nằm trong [rubric](RUBRIC.md).
