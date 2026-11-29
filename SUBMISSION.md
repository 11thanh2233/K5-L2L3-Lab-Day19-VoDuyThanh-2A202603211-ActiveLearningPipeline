# Nộp bài Day 19

## Điền hai tệp bằng chứng

Viết `submission/REPORT.md` tối đa một trang. Giữ các đề mục của mẫu và thay từng dấu `…` bằng câu trả lời. Lưu UTF-8. Ghi số frame đã hoàn thành, hai số cặp leakage, quyết định QC, nguồn model, precision/recall, một lỗi theo ID và lý do dừng. Ghi số frame thiếu nếu hết giờ.

Mở `submission/BATCHES.csv` bằng trình soạn thảo hoặc Excel. Lưu dạng CSV UTF-8, giữ nguyên tên cột. Dùng dấu phẩy hoặc chấm phẩy theo cách Excel lưu. Đóng tệp trước khi chạy lệnh có `--fill-batches`.

| Cột | Nội dung |
|---|---|
| `batch` | Giữ tên lô `test`, `seed`, `r1`, `r2`, `r3`. Để trống các ô kết quả R3 nếu bỏ vòng tự chọn |
| `frames_selected` | Số ảnh trong lô |
| `frames_reviewed` | Số ảnh đã duyệt theo thứ tự ID, kể cả ảnh rỗng |
| `flagged_frames` | Số ảnh trong phần đã duyệt có cờ ở lần QC hiện tại. Có thể cộng ảnh có lỗi khi rà bằng mắt. Tính mỗi ảnh một lần |
| `model_source` | `coco` cho test/seed, `own` cho Colab hoặc `reference` cho replay |
| `decision` | `Release`, `Rework` hoặc `Hold` |
| `example_frame` | ID trong phần đầu đã duyệt, kèm đuôi `.jpg`. Có thể dùng một ảnh mẫu nếu mọi ảnh đều đạt |
| `reason` | Lý do quyết định. Mô tả lỗi hoặc nội dung QC ở ID ví dụ nếu có |

Mỗi lần chạy `qc --fill-batches`, các ô số liệu và nguồn được cập nhật theo QC. Bổ sung phát hiện khi rà bằng mắt sau lần cập nhật cuối. Với Rework/Hold, ghi 0 frame đủ điều kiện train. Với Release ở seed hoặc vòng AL, ghi số frame đã duyệt đủ điều kiện train. Nhãn test luôn được giữ riêng. Nếu bỏ dở vòng R3 tự chọn, để trống quyết định R3.

## Kiểm và tải ZIP lên LMS

Nếu lệnh kiểm báo lỗi trong `scripts/student_split.py`, sửa dòng được báo và chạy lại `scripts/split.py` trước khi kiểm bài.

| Việc | Windows PowerShell | macOS Terminal |
|---|---|---|
| Kiểm bài | `py -3.12 scripts/lab.py check` | `python3 scripts/lab.py check` |
| Tạo ZIP | `py -3.12 scripts/lab.py zip` | `python3 scripts/lab.py zip` |

Khi hết giờ và còn thiếu mốc, dùng khối sau.

| Việc | Windows PowerShell | macOS Terminal |
|---|---|---|
| Kiểm phần đã xong | `py -3.12 scripts/lab.py check --partial` | `python3 scripts/lab.py check --partial` |
| Tạo ZIP khi thiếu mốc | `py -3.12 scripts/lab.py zip --partial` | `python3 scripts/lab.py zip --partial` |

Nếu terminal báo `Còn thiếu:`, làm mục được nhắc hoặc dùng `--partial` khi hết giờ. Nếu có lỗi định dạng, sửa theo thông báo rồi chạy lại. `--partial` cho phép thiếu mốc. Các tệp có mặt vẫn cần hợp lệ. Ghi phần đã làm và phần còn thiếu trong báo cáo.

Khi thấy `Đã tạo out/submission_day19.zip.`, chọn đúng ZIP đó để nộp LMS. ZIP giữ split, test chốt, nhãn đã duyệt và QC, danh sách vòng, pre-label dùng để đối chiếu khi có, kết quả đánh giá và hai tệp bằng chứng, tùy phần đã hoàn thành. Dùng `errors.html` và `errors.csv` trên máy để viết báo cáo. Chỉ nộp ZIP do script tạo. Kiểm tra LMS đã nhận tệp trước phút 240.
