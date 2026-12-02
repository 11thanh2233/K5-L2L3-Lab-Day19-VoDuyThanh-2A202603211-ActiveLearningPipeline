# Nộp bài Day 19

Đây là bài cá nhân dành cho K5 L2. Nộp URL repo GitHub của bạn theo hướng dẫn Day 19 trên LMS. Hạn mặc định là **23:59 ngày làm lab, giờ Việt Nam (UTC+7)**. Nếu Key Coach thông báo hạn khác, dùng mốc đã công bố. [Quy định chung AI20K](https://docs.google.com/document/d/1B8_fm3z2rF3puF3ehDucY5ZThoDqWEu2QV7tPaaq13g/edit)

## Tên repo

Tạo repo **private** theo mẫu `K5-L2-DAY19-HoVaTen-MSSV-ActiveLearningPipeline`.

Thay `HoVaTen` bằng họ tên không dấu, không khoảng trắng và thay `MSSV` bằng mã sinh viên của bạn. Dùng bí danh và email noreply cho commit. Giữ thông tin cá nhân ngoài báo cáo và tệp bài làm.

Chỉ dùng repo public nếu Key Coach xác nhận ngoại lệ và hướng dẫn cách đặt tên bằng bí danh. Với ngoại lệ này, loại họ tên thật, MSSV, token và thông tin cá nhân khỏi tên, nội dung và lịch sử repo trước khi công khai.

## Repo cần có

| Đường dẫn | Nội dung |
|---|---|
| `labels/test.xml`, `labels/test.sha256` | Nhãn của đủ 30 ảnh test và mã băm do lệnh import tạo |
| `data/test/images/`, `data/pool/images/`, `data/frames.csv` | Dữ liệu từ kit và danh sách ảnh |
| `selections/round0.txt`, `selections/round1.txt`, `selections/round2.txt` | 20 ảnh đã chọn cho vòng 0 và danh sách ảnh do model chọn cho vòng 1, 2 |
| `labels/round0.xml`, `labels/round1.xml`, `labels/round2.xml` | Nhãn train đã duyệt |
| `prelabels/round1.xml`, `prelabels/round2.xml` | Nhãn model gợi ý cho vòng 1, 2 |
| `labels/round1.edits.json`, `labels/round2.edits.json` | Số box giữ nguyên, chỉnh, đổi lớp, thêm và xóa |
| `results/baseline/`, `results/round0/`, `results/round1/`, `results/round2/` | `metrics.json`, `test_predictions.csv`, `preview.jpg` và `scores.csv` ở các vòng có chọn ảnh |
| `results/summary.md` | Bảng so sánh do `al.py summary` tạo. Chạy lại lệnh sau khi nhập ZIP kết quả mới. |
| `models/final.pt` | Bản sao model của vòng cuối đã train và giải nén kết quả |
| `REPORT.md` | Báo cáo cá nhân. Giữ tệp ở thư mục gốc của Day 19 để checker đọc. |
| `data/ATTRIBUTION.md`, `data/LICENSE-UDACITY.txt` | Nguồn và giấy phép ảnh |

Giữ `selections/round3.txt` và `prelabels/round3.xml` do vòng 2 tạo khi unpack. Bạn có thể dừng sau vòng 2 và nộp các tệp này cùng kết quả vòng 2.

Giữ model từng vòng và các ZIP tải từ Colab trên máy. Repo chỉ theo dõi weight cuối ở `models/final.pt`.

## Nộp phần đã hoàn thành

Bài làm dở vẫn được chấm theo bằng chứng có trong [rubric](RUBRIC.md). Chốt đủ 30 ảnh test trước khi đo.

Nếu chưa duyệt hết ảnh trong một vòng train, dùng `--partial` khi import, ví dụ `python3 tools/al.py import round1 ~/Downloads/round1.xml --partial`. Lệnh lưu các ảnh đã đánh dấu **Đã duyệt**. Nếu còn giờ và tập train có ít nhất một box, bạn có thể train vòng này với toàn bộ ảnh đã duyệt đến lúc đó rồi làm tiếp vòng sau. Các ảnh đã chọn mà chưa duyệt sẽ không được chọn lại ở các vòng sau.

Ghi số ảnh đã duyệt trên số ảnh được chọn và lý do nếu còn ảnh chưa duyệt. Khi model chọn dưới 15 ảnh mà bạn duyệt hết, ghi số lượng thực tế. Nếu model không chọn thêm ảnh, dừng ở vòng vừa hoàn thành và ghi lý do.

Nếu còn kết quả của vòng đã train, tạo bảng từ các kết quả có sẵn và dùng weight của vòng cuối đã train và giải nén. Điền `N/A` vào mục báo cáo thiếu dữ liệu, kèm lý do. Chạy `check` để xem còn thiếu những gì và nộp phần đã hoàn thành.

## Trước khi nộp

1. Chạy `python3 tools/al.py check` (trên Windows dùng `py` hoặc `python`). Công cụ kiểm cấu trúc và tệp của bài đầy đủ. Nếu báo dữ liệu thiếu, sai hoặc không khớp ảnh gốc, lấy lại đúng tệp từ kit Day 19. Coach chấm chất lượng và quy trình theo rubric.
2. Kiểm kết quả, commit và push. Xem `git status` để chắc chắn không còn thay đổi chưa lưu. Mở trang GitHub và kiểm tra commit cuối đã xuất hiện.
3. Với repo public đã được chấp thuận, kiểm tra URL bằng cửa sổ ẩn danh.
4. Nộp URL dạng `https://github.com/<tài khoản>/<repo>` trên LMS và kiểm tra LMS đã ghi nhận. Giữ nguyên bản bài nộp sau hạn.
