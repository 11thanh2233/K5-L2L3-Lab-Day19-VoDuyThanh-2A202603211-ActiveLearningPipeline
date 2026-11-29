# Mốc phút trong lớp

| Phút | Thời lượng | Điểm | Việc | Tệp hoặc kết quả tự kiểm |
|---|---:|---:|---|---|
| 0–45 | 45 | 0 | Giảng bài và demo một frame | Nắm luồng split, test-first, chọn mẫu, QC và recall |
| 45–55 | 10 | 0 | Mở kit và kiểm Python | Thấy `scripts/`, `data/`, `submission/`. Nếu clone lỗi, giải nén ZIP của lớp. Nếu CVAT chưa chạy, dùng HTML |
| 55–65 | 10 | 10 | Điền TODO trong `scripts/student_split.py` và chạy `scripts/split.py` | Có bốn TXT và `summary.json` trong `out/split/`. Ghi số cặp và giải thích leakage |
| 65–105 | 40 | 25 | Duyệt và QC 30 test | Có `out/frozen/test.xml` và `test.sha256`. Chốt phần đầu đã duyệt theo ID trước khi mở dự đoán |
| 105–130 | 25 | 15 | Duyệt và QC 18 seed | Có `out/labels/seed.xml` khi QC đạt. Ghi quyết định và số frame đủ điều kiện train/validation |
| 130–140 | 10 | 0 | Nghỉ, chuẩn bị Colab hoặc replay | Nếu dùng Colab, có `out/pack_M0.zip`. Chờ GPU tối đa 8 phút, hoặc chuyển sang replay ngay sau lần lỗi đầu |
| 140–170 | 30 | 20 | R1 với M0 | Có `out/rounds/r1/picked.txt`, kết quả QC và quyết định |
| 170–200 | 30 | 20 | R2 với M1 | Có `out/rounds/r2/picked.txt`, kết quả QC, nguồn model và số frame đủ điều kiện train |
| 200–224 | 24 | 10 | Dừng gán, đo với cả ba model | Có `out/evaluation.csv` và báo cáo một trang. Xem box lỗi trong `out/errors.html` |
| 224–240 | 16 | 0 | Kiểm, tạo ZIP và nộp LMS | Có `out/submission_day19.zip`. Dùng `--partial` nếu còn mốc chưa xong |
| **Tổng** | **240** | **100** | | |

Lô R1 và R2 mặc định 16 frame. Nếu TA thông báo 12, dùng 12 cho cả hai vòng. Khi thiếu giờ, giữ phần đầu đã duyệt theo ID, ghi số thiếu và làm tiếp đủ hai vòng. Dùng cùng phần test đã chốt cho mọi model. [Hướng dẫn](GUIDE.md) · [Nộp bài](SUBMISSION.md)
