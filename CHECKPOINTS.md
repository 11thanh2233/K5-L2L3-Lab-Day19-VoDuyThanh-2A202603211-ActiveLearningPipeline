# Checkpoint Day 19

Các mốc là phút tính từ lúc bắt đầu. Lớp có 35 phút dự phòng cho tải ZIP, chờ GPU hoặc gán nhãn thêm. Xem lệnh và thao tác chi tiết trong [README](README.md).

| Mốc | Cần làm xong | Cần hiểu | Dấu hiệu để tự kiểm |
|---|---|---|---|
| Phút 20 · Setup | Giải nén kit, tạo repo cá nhân và push kit | Kit chứa đề và dữ liệu. Repo cá nhân lưu các commit của bạn. | `python3 tools/al.py --help` chạy được. GitHub hiện commit đầu tiên trong repo của bạn. |
| Phút 65 · Chốt test | Gán và duyệt đủ 30 ảnh. Import để tạo mã băm, rồi commit và push | Khóa test trước khi train để các vòng được đo trên cùng một bộ ảnh và nhãn. | `labels/test.xml` và `labels/test.sha256` nằm trong commit chốt test trước khi có kết quả model. |
| Phút 95 · Vòng 0 | Chọn 20 ảnh từ pool, gán từ đầu, import và push | Chọn ảnh từ nhiều đoạn để tập train đầu có nhiều tình huống hơn. | `selections/round0.txt` có 20 ảnh hợp lệ. `labels/round0.xml` chứa các ảnh đã duyệt. |
| Phút 105 · Baseline và vòng 0 | Chạy notebook với `ROUND = "round0"`, tải ZIP kết quả và unpack | Baseline là kết quả trước khi train trên nhãn của bạn. | Có `results/baseline/metrics.json` và `results/round0/metrics.json`. Danh sách và nhãn gợi ý vòng 1 đã nằm trong repo trên laptop. |
| Phút 140 · Vòng 1 | Soát nhãn gợi ý vòng 1, import, push, train và unpack kết quả | Model ưu tiên ảnh có dự đoán kém chắc chắn. Bạn vẫn cần rà cả ảnh. | Có nhãn, thống kê chỉnh sửa, `results/round1/metrics.json` và các tệp model sinh cho vòng 2. |
| Phút 175 · Vòng 2 | Soát nhãn gợi ý vòng 2, import, push, train và unpack kết quả | Dùng kết quả trên cùng bộ test để so các vòng. mAP có thể tăng hoặc giảm. | Có nhãn, thống kê chỉnh sửa và `results/round2/metrics.json`. |
| Phút 205 · Hoàn thiện | Tạo summary, chép model cuối, điền báo cáo, chạy `check` và push | Bảng tổng hợp lấy số liệu từ các vòng đã chạy. Model nộp lấy từ vòng cuối. | Có `results/summary.md`, `models/final.pt` và báo cáo đã điền. Nộp URL repo trên LMS. |

Vòng 1 và 2 dùng tối đa 15 ảnh mỗi vòng. Tính mức hoàn thành trên số ảnh model thực sự chọn. Nếu còn thời gian và có thêm ảnh để gán, có thể thực hiện vòng 3.

Khi sắp hết giờ, giữ commit chốt test, lưu nhãn và kết quả đã có, rồi làm theo [hướng dẫn nộp phần đã hoàn thành](SUBMISSION.md#nộp-phần-đã-hoàn-thành).
