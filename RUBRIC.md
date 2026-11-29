# Rubric Day 19 · 100 điểm

Cùng tiêu chí cho HTML, CVAT, Colab và replay. Điểm dựa vào bằng chứng, chất lượng nhãn và cách đọc kết quả. Giá trị precision, recall, miss rate và mức tăng giữa model không tính điểm.

| Mục | Điểm | Bằng chứng |
|---|---:|---|
| Split | 10 | 6 điểm cho bốn danh sách đúng vai trò, đủ ảnh và tách theo recording. 2 điểm cho `summary.json` khớp danh sách. 2 điểm cho hai số cặp trong báo cáo và giải thích leakage |
| Test | 25 | 7 điểm cho XML test chốt, SHA-256 và QC khớp. 3 điểm theo số frame duyệt trên 30. 10 điểm cho chất lượng nhãn qua xem ảnh. 5 điểm cho số đã duyệt, quyết định QC và ví dụ theo ID |
| Seed | 15 | 2 điểm cho XML và QC khớp. 3 điểm theo số frame duyệt trên 18. 6 điểm cho chất lượng nhãn qua xem ảnh. 4 điểm cho quyết định, lý do QC và số frame đủ điều kiện train/validation |
| R1 | 20 | 6 điểm chọn mẫu, 9 điểm nhãn, 5 điểm QC và liên kết train |
| R2 | 20 | 6 điểm chọn mẫu, 9 điểm nhãn, 5 điểm QC và liên kết train |
| Báo cáo | 10 | Mỗi model có đủ dòng hợp lệ trên cùng test đã chốt được 1 điểm. Dòng replay cần khớp kết quả tính lại từ cache và test đã nộp. Dòng Colab được kiểm định dạng và test. Thêm 1 điểm nếu đủ ba model hợp lệ và nguồn M0/R1, M1/R2 nhất quán. 6 điểm cho báo cáo một trang có số frame, nguồn, precision/recall, một lỗi theo ID và lý do dừng |
| **Tổng** | **100** | |

## Mỗi vòng R1 và R2

- **Chọn mẫu (6).** 4 điểm khi `picked.txt` hợp lệ, gồm ảnh pool mới và giữ 3 giây trong cùng recording, kể cả với vòng trước. 2 điểm theo số đã chọn trên ngân sách vòng.
- **Nhãn (9).** 3 điểm cho XML khớp phần đầu đã duyệt và QC. 3 điểm theo số đã duyệt trên ngân sách vòng. 3 điểm cho chất lượng nhãn qua xem ảnh.
- **QC và liên kết train (5).** 2 điểm cho dòng CSV khớp lô, QC và điều kiện train. 3 điểm cho lý do quyết định, nguồn model và số frame đủ điều kiện train trong báo cáo. Điểm liên kết dựa vào bằng chứng của chính vòng đó.

Điểm theo số frame dùng tỷ lệ đã hoàn thành, làm tròn xuống ở từng mục. Frame đã duyệt có bằng chứng QC vẫn được tính tỷ lệ duyệt khi lô cần Rework hoặc Hold. Ngân sách vòng là 16 hoặc 12 nếu TA thông báo trước cho cả lớp. Điểm chất lượng dựa trên lớp đúng, đủ box, box sát phần nhìn thấy và đúng ngưỡng. TA xem một số frame trong mỗi lô, rồi mở rộng nếu thấy lỗi lặp. Vòng 3 tự chọn, 0 điểm.
