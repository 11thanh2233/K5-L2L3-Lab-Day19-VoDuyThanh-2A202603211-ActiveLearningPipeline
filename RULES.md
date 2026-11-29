# Quy tắc thực hành

- Điền TODO trong `scripts/student_split.py`. Giữ nguyên bộ ảnh, mã đoạn ghi hình, cấu hình chia ảnh và ngưỡng kiểm.
- Duyệt và chốt test trước khi mở dự đoán. Giữ nhãn test riêng. Dùng cùng bản chốt cho M0, M1 và M2.
- Chọn hai vòng trong pool. Giữ khoảng cách ít nhất 3 giây giữa các frame cùng recording, kể cả frame ở vòng trước. Duyệt nhãn theo thứ tự ID tăng dần.
- Đánh dấu Đã duyệt theo ID trong editor. Với CVAT, ghi số frame đã duyệt liên tiếp khi chạy QC. Giữ ảnh đã duyệt có 0 box.
- Kiểm hai tầng cho từng lô. Phần đã duyệt, đạt QC và có quyết định Release đủ điều kiện train nếu thuộc seed hoặc vòng AL. Replay dùng model đã train từ trước.
- Ghi rõ nguồn `own` hoặc `reference` cho từng vòng và từng dòng model. Ghi đúng phần đã hoàn thành, quyết định QC và số frame thiếu.
- Giữ bằng chứng trong `out/` và `submission/`. Dùng ID ảnh để mô tả lỗi. Bỏ tên, mã sinh viên, thông tin đăng nhập và đường dẫn máy khỏi bài.
- Dùng ảnh cho bài thực hành theo phạm vi lớp đã công bố. Xem [nguồn dữ liệu](data/ATTRIBUTION.md).
