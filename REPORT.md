# Báo cáo Day 19 · Active learning

Giữ các đề mục và điền nội dung vào từng chỗ trống. Nếu chưa có dữ liệu, điền `N/A` và lý do. Giữ thông tin cá nhân ngoài báo cáo.

## 1. Dữ liệu

- **Weight khởi tạo** `yolo26n.pt` (YOLO26n pretrained COCO), train bằng `tools/train.py` mặc định: 50 epoch, imgsz 640, `freeze=23` (chỉ học lại head).
- **Số ảnh test và số box theo từng lớp** (`car`, `truck`, `pedestrian`) 30 ảnh test, 99 box: `car` 81, `truck` 7, `pedestrian` 11. Có 4 ảnh không có đối tượng nào đạt chuẩn (d19_035, d19_068, d19_139, d19_267).
- **Cách tôi chọn 20 ảnh vòng 0 và lý do** Tôi bắt đầu từ `init --seed 42` rồi thay vài ảnh bằng cảnh đông, có `truck` và `pedestrian` (d19_008, d19_093, d19_151, d19_250), vì hai lớp này hiếm trong pool và baseline COCO yếu ở `truck`. Danh sách giữ đủ 7 đoạn ghi (R01, R02, R03, R07, R08, R09, R10), tôn trọng khoảng cách 3 giây giữa các frame, có đủ ngược sáng, bóng râm, ngã tư và vài ảnh gần như trống (d19_155, d19_195) để model học cả trường hợp không có vật thể. Danh sách cuối: 007, 008, 028, 056, 064, 093, 116, 137, 151, 155, 156, 165, 180, 195, 197, 234, 235, 247, 249, 250.
- **Quy ước tôi tự thêm khi gán nhãn** (kèm ID ảnh nếu có)
  - Xe thùng (box truck) và xe tải tiện ích lớn màu tối là `truck`, mép trên ôm sát thùng (d19_047, d19_119, d19_258).
  - Bán tải trắng thùng tiêu chuẩn tính là `car` (d19_151, d19_258).
  - Công nhân mặc áo phản quang là `pedestrian` (d19_180).
  - Người đẩy xe nôi: một box `pedestrian` bao cả người và xe nôi (d19_206).
  - Xe bị hàng rào cây che, phần thấy được cao dưới 16 px: bỏ qua (d19_207).
  - Cụm xe đỗ ở rất xa, không tách được từng xe: bỏ qua (d19_141, phần xa).
  - Vết bẩn trên kính chắn gió bị model gợi ý là vật thể: xóa (d19_101).

## 2. Kết quả từng phase

Dán bảng từ `results/summary.md` sau khi chạy `python3 tools/al.py summary`.

**AP50** đo chất lượng phát hiện của từng lớp ở ngưỡng [IoU](docs/GUIDELINE.md#2-cách-vẽ-box) 0,50. **mAP50** là trung bình AP50 của các lớp có nhãn trong bộ test. Dấu `–` nghĩa là chỉ số chưa xác định, chẳng hạn AP50 của một lớp không có nhãn test.

| Model | Ảnh train | mAP50 | Precision | Recall | F1 | AP50 car | AP50 truck | AP50 pedestrian |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 0 | 0.736 | 0.806 | 0.798 | 0.802 | 0.864 | 0.465 | 0.877 |
| round0 | 20 | 0.778 | 0.863 | 0.828 | 0.845 | 0.933 | 0.687 | 0.715 |
| round1 | 35 | 0.825 | 0.829 | 0.879 | 0.853 | 0.921 | 0.799 | 0.754 |
| round2 | 50 | 0.841 | 0.821 | 0.879 | 0.849 | 0.909 | 0.801 | 0.812 |

mAP50 tăng đều qua từng vòng (0.736 → 0.841). F1 gần như đứng yên từ round0 (0.845 → 0.849), nên phần cải thiện chủ yếu nằm ở thứ hạng độ tin cậy và lớp `truck`, không phải ở số box đúng tại ngưỡng 0,25.

## 3. Từng vòng active learning

Dùng số ảnh trong `selections/roundN.txt` làm mẫu số. Lấy số box từ `labels/roundN.edits.json`. Nếu còn ảnh chưa duyệt, ghi lý do.

| Vòng | Số ảnh đã duyệt / số ảnh được chọn | Số box giữ / chỉnh / đổi lớp / thêm / xóa | ID ảnh bất định tiêu biểu và vì sao model phân vân |
|---|---:|---|---|
| round1 | 15 / 15 | 62 / 4 / 0 / 3 / 3 | d19_086 (score 0.925, 10 box): hàng xe đỗ sát nhau, box chồng lấn. d19_119 (0.905): xe tải lẫn giữa các xe con, model ra hai box `car`/`truck` trùng trên cùng một bán tải, tôi xóa box thừa. d19_177 (0.903): xe đỗ trong bóng râm, model bỏ sót một xe, tôi thêm vào. |
| round2 | 15 / 15 | 26 / 2 / 0 / 3 / 3 | d19_193 (0.700): một box gộp hai xe, tôi tách thành hai. d19_019 (0.657): hai box trùng trên một xe minivan. d19_141 (0.607): bỏ sót một xe đỏ đỗ bên đường. d19_036, d19_039 có 0 box (score mặc định 0.5), tôi xác nhận ảnh trống. |

Score vòng 2 (0.42–0.70) thấp hơn hẳn vòng 1 (0.80–0.93): sau 35 ảnh train model đã tự tin hơn. Tuy vậy tỉ lệ box gợi ý phải sửa không giảm: vòng 1 là 7/69 box gợi ý (chỉnh + xóa) cộng 3 box thêm, vòng 2 là 5/31 cộng 3 box thêm. Vòng 2 có ít box hơn vì model chọn cả ảnh thưa và ảnh trống. Độ tự tin cao hơn không có nghĩa là nhãn gợi ý đúng hơn.

Tôi dừng ở vòng 2. `selections/round3.txt` (15 ảnh) và `prelabels/round3.xml` được giữ lại nhưng chưa duyệt, nên không có dòng round3.

## 4. Phân tích

- **So sánh model sau train với baseline COCO** (dùng AP50 theo từng lớp nếu có) mAP50 tăng từ 0.736 lên 0.841 (+0.105). `truck` tăng mạnh nhất: 0.465 → 0.801. `car` tăng 0.864 → 0.909. `pedestrian` giảm 0.877 → 0.812 (riêng round0 tụt xuống 0.715, sau đó hồi dần).
- Lớp nào cải thiện nhiều nhất, lớp nào kém nhất và vì sao?
  - Cải thiện nhiều nhất là `truck`. COCO gọi SUV lớn, bán tải và van là "truck", nên baseline có 9 FP `truck` (ví dụ d19_037 xe con bị đoán `truck` 0.89, d19_220, d19_184, d19_049, d19_280, d19_084). Sau khi học theo quy ước của bộ này (bán tải, SUV là `car`), FP giảm còn 6 và vẫn tìm đủ 7/7 `truck`.
  - Kém nhất là `pedestrian`: recall round2 chỉ 6/11 (fn 5). Pool có rất ít người đi bộ, người trong ảnh nhỏ (nhiều box cao 20–45 px) và thường đứng sát/chồng lên xe. Fine-tune head trên 50 ảnh ít người làm model kém tự tin hơn baseline ở lớp này, nên AP50 vẫn thấp hơn baseline.
- **Lỗi theo ID ảnh** (một ví dụ bỏ sót và một ví dụ nhận nhầm nếu có, kèm giả thuyết cho từng lỗi)
  - Bỏ sót (FN): d19_266, `pedestrian` tại (278,146)–(298,190). Người đứng chồng lên một xe con, giữa một nhóm người. Giả thuyết: đặc trưng người bị trộn với thân xe phía sau, NMS hoặc độ tin cậy thấp làm mất box. Các FN khác: d19_024 người rất nhỏ ở mép trái (5,152)–(13,174); d19_115 xe bị che một phần (234,128)–(259,163); xe nhỏ cao ~17 px ở d19_145, d19_168, d19_170.
  - Nhận nhầm (FP): d19_024, model đoán `car` 0.69 trên chiếc xe thùng có nhãn `truck` (IoU 0.92). Đây là nhầm lớp `car`/`truck` ở xe thùng nhỏ nhìn từ xa, đúng ranh giới tôi đã phải tự đặt quy ước. Ngoài ra d19_037 vẫn còn `truck` 0.33 trên một xe con lớn.
  - Hai FP có thể là lỗi nhãn test: d19_266 `car` 0.83 tại (95,150)–(119,167). Phóng to thấy một hông xe tối màu. d19_253 `pedestrian` 0.68 tại (440,123)–(465,178), có dáng người tối trong bóng cây. Bộ test đã chốt hash nên tôi không sửa, chỉ ghi lại ở mục giới hạn.
- Ảnh model chọn khác gì so với ảnh tôi tự chọn ở vòng 0?
  - Tôi chọn để phủ đủ 7 đoạn ghi và ưu tiên cảnh có `truck`/`pedestrian`.
  - Model chọn theo độ bất định nên dồn vào cảnh nhiều xe đỗ sát nhau, box chồng lấn (d19_086, d19_119, d19_193) và ảnh không có dự đoán nào (d19_036, d19_039, score 0.5).
  - Vòng 2 có nhiều frame liền nhau từ cùng một đoạn (d19_014, 015, 016, 017, 019, 022), nên dữ liệu kém đa dạng hơn bộ tôi chọn tay.
  - Model hầu như không chọn ảnh vì lý do `pedestrian`, nên lớp yếu nhất ít được bổ sung.

Tìm dự đoán theo ID trong `results/roundN/test_predictions.csv`. Trong `preview.jpg`, box xanh là nhãn test và box đỏ là dự đoán. CSV và preview chỉ hiện dự đoán có độ tin cậy từ 0,25. AP50 còn tính dự đoán dưới ngưỡng này.

Nếu `fn = 0` (bỏ sót) hoặc `fp = 0` (nhận nhầm) trong `metrics.json`, ghi `N/A` cho loại lỗi tương ứng, ví dụ `N/A (FP = 0)`.

## 5. Giới hạn

- Bộ test 30 ảnh từ ba đoạn ghi giới hạn cách tôi diễn giải kết quả như thế nào?
  - `truck` chỉ có 7 box và `pedestrian` 11 box, nên một box đúng/sai đổi AP50 của lớp vài điểm. Ví dụ `pedestrian` tăng 0.754 → 0.812 ở round2 dù tp vẫn là 6/11.
  - Ba đoạn ghi có cùng kiểu đường phố và ánh sáng ban ngày, nên kết quả không nói được gì về đêm, mưa hay đường cao tốc.
  - Mỗi cấu hình chỉ train một seed, chưa đo phương sai. Chênh lệch nhỏ như F1 0.845 → 0.849 nằm trong mức nhiễu.
  - Nhãn test có thể thiếu box (d19_266, d19_253 ở trên), làm precision bị tính thấp hơn thực tế.
- Tôi dừng ở vòng nào, vì sao và sẽ làm gì nếu có thêm hai giờ?
  - Tôi dừng sau vòng 2 (50 ảnh train) vì train chạy trên CPU, mỗi vòng mất khá lâu. Mức tăng mAP50 cũng đã chậm lại (+0.047 rồi +0.016).
  - Nếu có thêm hai giờ, tôi sẽ duyệt 15 ảnh vòng 3 đã chọn và train round3.
  - Tôi cũng sẽ thêm thủ công vài ảnh nhiều `pedestrian` vào tập train, vì độ bất định không tự chọn chúng.
  - Cuối cùng tôi sẽ thử bỏ `freeze=23` (mở thêm backbone) hoặc train 2–3 seed để biết mức cải thiện có ổn định không.
