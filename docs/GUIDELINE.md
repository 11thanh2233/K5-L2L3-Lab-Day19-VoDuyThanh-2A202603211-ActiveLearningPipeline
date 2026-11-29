# Guideline gán nhãn

| Lớp | Vật cần gán |
|---|---|
| `car` (0) | Xe chở người như sedan, SUV, minivan và pickup. Tính cả xe đỗ nếu nhìn đủ rõ |
| `truck` (1) | Xe tải thân lớn chở hàng, có thùng hoặc thân xe chuyên chở dễ nhận ra |
| `pedestrian` (2) | Người đi bộ đang đứng hoặc di chuyển, kể cả trên vỉa hè |

Bỏ bus, xe đạp, người đang đạp xe, đèn giao thông, rơ-moóc kéo theo và phần xe ghi hình nằm sát đáy ảnh. Nếu thiếu quy tắc để xác định lớp, ghi ID để hỏi TA.

## Bounding box

- Vẽ một box cho mỗi vật. Ôm sát phần thật sự nhìn thấy. Bỏ bóng đổ và nền thừa.
- Với vật bị che, dùng phần còn nhìn thấy. Với vật cắt biên, clip box vào ảnh. Chỉ gán khi vẫn nhận ra lớp.
- Đo ở ảnh gốc. Chiều cao sau clip phải từ **16 px**. Ví dụ giả, box từ `y = 284` đến mép `y = 300` cao 16 px và đủ ngưỡng.
- Nếu ảnh đã duyệt có 0 vật đạt quy tắc, giữ ảnh đó trong XML. Thêm box bị thiếu, xóa box thừa, sửa lớp và siết box lỏng.

## QC hai tầng

1. **Tự động.** Chạy `lab.py qc`. Script kiểm ID lô, phần đầu đã duyệt, kích thước ảnh, lớp, box xoay, tọa độ, biên và chiều cao. QC gắn cờ box trùng hoặc gần trùng khi IoU > 0,90, kể cả khác lớp. Xem ảnh để quyết định cách sửa cặp box.
2. **Bằng mắt.** Duyệt lại mọi ảnh bị cờ. Dùng các ID được in trong dòng `Xem lại các frame:` để rà mẫu đầu, giữa và cuối trong phần còn lại. Rà ảnh gốc, thử ẩn box để tìm vật bỏ sót, rồi bật box để kiểm lớp và biên. Nếu thấy lỗi lặp, mở rộng lượt rà.

| Quyết định | Dùng khi |
|---|---|
| Release | QC tự động đạt và lượt rà bằng mắt đã đạt. Phần đã duyệt đủ điều kiện train nếu thuộc seed hoặc vòng AL |
| Rework | Có lỗi thấy được. Sửa, xuất lại XML và chạy lại cả hai tầng QC |
| Hold | Thiếu quy tắc hoặc ảnh thiếu thông tin để kết luận. Ghi ID, lý do và hỏi TA |

Ghi số ảnh đã duyệt, số ảnh có lỗi, quyết định và một ID minh họa trong `submission/BATCHES.csv`.
