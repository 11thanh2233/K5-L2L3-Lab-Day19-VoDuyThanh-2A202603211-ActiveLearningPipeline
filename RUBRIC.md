# Rubric · 100 điểm

Điểm dựa trên chất lượng nhãn, quy trình và khả năng đọc kết quả. mAP được dùng làm bằng chứng để phân tích.

| Mục | Điểm | Bằng chứng và cách chấm |
|---|---:|---|
| Bộ test | 25 | 5 điểm cho đủ 30 ảnh và SHA-256 khớp. 5 điểm cho commit chốt test có trước mọi kết quả. 15 điểm cho chất lượng nhãn (đúng lớp, đủ vật, box sát, ngưỡng 16 px). |
| Vòng 0 | 15 | 3 điểm cho danh sách 20 ảnh hợp lệ và có lý do chọn. 12 điểm cho chất lượng nhãn. |
| Vòng 1 | 15 | 3 điểm cho đúng danh sách ảnh model chọn. 9 điểm cho chất lượng nhãn và việc soát, sửa pre-label khi cần. 3 điểm cho commit riêng và thống kê chỉnh sửa. |
| Vòng 2 | 15 | Dùng cùng tiêu chí như vòng 1. |
| Kết quả từng phase | 10 | `results/` có baseline, round0, round1 và round2 đo trên cùng bộ test. Có bảng `summary.md` và `models/final.pt`. |
| Báo cáo | 15 | 5 điểm cho so sánh theo lớp bằng số liệu. 5 điểm cho ví dụ bỏ sót và nhận nhầm theo ID kèm giả thuyết. Nếu một loại lỗi không xuất hiện, ghi `N/A` kèm chỉ số cho loại đó. 5 điểm cho nhận xét về active learning và giới hạn phép đo. |
| Repo | 5 | Có lịch sử commit theo phase, bảo vệ thông tin cá nhân, không có token và giữ giấy phép dữ liệu. |
| **Tổng** | **100** | |

Ở vòng 1 và 2, chấm theo danh sách model thực sự chọn, có thể dưới 15 ảnh. Vòng 3 tự chọn và không cộng điểm. Phần làm dở được chấm theo bằng chứng đã nộp.

Mục liên quan nhận 0 điểm nếu sửa test sau khi thấy kết quả, dùng ảnh test để train, sửa tay số liệu trong `results/` hoặc nộp nhãn của người khác. [Quy tắc Day 19](RULES.md)
