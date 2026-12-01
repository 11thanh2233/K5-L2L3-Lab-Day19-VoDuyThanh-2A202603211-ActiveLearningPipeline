# Rubric · 100 điểm

Giá trị mAP cao hay thấp **không** tính điểm. Điểm dựa trên chất lượng nhãn, quy trình đúng và khả năng đọc kết quả.

| Mục | Điểm | Bằng chứng và cách chấm |
|---|---:|---|
| Bộ test | 25 | 5: đủ 30 ảnh, SHA-256 khớp. 5: commit chốt test có trước mọi kết quả (xem lịch sử git). 15: chất lượng nhãn (lớp, đủ vật, box sát, ngưỡng 16 px) |
| Vòng 0 | 15 | 3: danh sách chọn hợp lệ và có lý do. 12: chất lượng nhãn |
| Vòng 1 | 15 | 3: dùng đúng ảnh model chọn. 9: chất lượng nhãn, có sửa pre-label thật. 3: commit riêng và số liệu chỉnh sửa |
| Vòng 2 | 15 | Như vòng 1 |
| Kết quả từng phase | 10 | `results/` có baseline, round0, round1, round2 đo trên cùng một test; bảng `summary.md`; `models/final.pt` |
| Báo cáo | 15 | 5: so sánh theo lớp bằng số liệu. 5: lỗi cụ thể theo ID và giả thuyết. 5: nhận xét về active learning và giới hạn của phép đo |
| Repo | 5 | Public, mở được, lịch sử commit theo phase, không có thông tin cá nhân hay token, giữ giấy phép dữ liệu |
| **Tổng** | **100** | |

Vòng 3 tự chọn, không cộng điểm.

**Bị trừ nặng:** sửa test sau khi thấy kết quả, dùng ảnh test để train, sửa tay số liệu trong `results/`, nộp nhãn của người khác. Mục liên quan nhận 0 điểm.

Làm dở vẫn được chấm theo phần đã có.
