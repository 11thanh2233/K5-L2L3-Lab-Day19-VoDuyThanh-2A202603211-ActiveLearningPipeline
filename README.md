# Day 19 · Active learning cho ảnh đường phố

Bài thực hành trên lớp ngày **03/12/2026** · **240 phút** · **100 điểm**

Chia ảnh theo recording. Gán và chốt test trước. Sửa seed, chạy hai vòng chọn và sửa pre-label. Cuối buổi, đo M0, M1, M2 trên cùng bản test và nộp một ZIP qua LMS.

- Mở [hướng dẫn từng bước](GUIDE.md) để chuẩn bị Python 3.12, lấy kit và chạy lệnh trên Windows hoặc macOS.
- Điền TODO trong `scripts/student_split.py` rồi chạy `py -3.12 scripts/split.py` trên Windows hoặc `python3 scripts/split.py` trên macOS để chia ảnh.
- Dùng HTML để gán nhãn trên trình duyệt. CVAT local là lựa chọn nếu đã chạy được trên máy.
- Dùng replay để chọn ảnh và đánh giá ngay cả khi mất mạng. Colab là lựa chọn huấn luyện có GPU.
- Theo dõi [mốc phút](CHECKPOINTS.md), [checklist](CHECKLIST.md) và [rubric](RUBRIC.md). Đọc [quy tắc](RULES.md) và [guideline gán nhãn](docs/GUIDELINE.md).
- Kiểm tra và nộp `out/submission_day19.zip` theo [hướng dẫn nộp bài](SUBMISSION.md).

Laptop cần Python 3.12 và trình duyệt. Có thể dùng Python 3.11. Các script trên laptop dùng thư viện có sẵn của Python. Chuẩn bị kit từ LMS trước giờ học.

## Từ slide sang bài thực hành

Bài được chấm hôm nay là ZIP của lab này. Phần so chéo ở cuối slide là hoạt động minh họa.

| Ví dụ trong slide | Quy tắc của lab |
|---|---|
| Schema cabin | Ba lớp `car`, `truck`, `pedestrian` |
| Diện tích chuẩn hóa 0,0002 | Chiều cao box sau clip từ 16 px |
| Gộp bằng Max | Điểm chọn là `1 - max(conf)` |
| Khoảng cách tính bằng số frame | Tối thiểu 3 giây trong cùng recording |
| Release khi lỗi ≤ 2% | Release sau khi đạt QC tự động và lượt rà bằng mắt |
