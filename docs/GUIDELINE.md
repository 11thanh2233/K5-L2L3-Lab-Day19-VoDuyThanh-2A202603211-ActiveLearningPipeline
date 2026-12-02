# Guideline gán nhãn

Đọc hết trang này **trước khi gán ảnh đầu tiên**. Áp dụng giống nhau cho bộ test và mọi vòng train. Nếu đổi cách hiểu giữa chừng, model sẽ học một kiểu còn test chấm theo kiểu khác.

## 1. Ba lớp

| Lớp | Gán | Không gán |
|---|---|---|
| `car` | Xe con chở người: sedan, hatchback, SUV, crossover, minivan, **pickup** (kể cả có giá nóc hoặc thùng chở đồ), taxi, xe cảnh sát, van chở người có cửa kính dọc thân | Xe golf, xe máy, ATV |
| `truck` | Xe chở hàng hoặc chuyên dụng: xe tải thùng kín hoặc thùng hở, đầu kéo (có hoặc không có thùng), box truck, van giao hàng thân kín không cửa kính bên, pickup đã lắp thùng chuyên dụng cao hơn cabin, xe rác, xe cứu hỏa, xe bồn | Xe buýt, rơ-moóc đứng riêng |
| `pedestrian` | Người đang đứng, đi, chạy hoặc ngồi ở ngoài xe: trên vỉa hè, lòng đường, vạch qua đường. Người đang **dắt** xe đạp. Người đẩy xe nôi | Người ngồi trong xe, người đang đạp xe hoặc đi xe máy, tượng, người trên biển quảng cáo |

**Bỏ hẳn:** xe buýt, xe đạp, xe máy, đèn giao thông, biển báo, rơ-moóc, và nắp capo của xe đang ghi hình (dải sát đáy ảnh có chữ màu xanh).

## 2. Cách vẽ box

1. Một vật, một box. Không gộp hai xe vào một box.
2. Box ôm sát **phần nhìn thấy**. Không đoán phần bị che. Không tính bóng đổ.
3. Tính cả gương, cản và bánh xe nếu nhìn thấy. Bỏ anten.
4. Vật bị cắt ở mép ảnh: box dừng đúng ở mép.
5. **Ngưỡng kích thước:** chỉ gán khi box cao từ **16 px** trên ảnh gốc 480 × 300. Thấp hơn thì bỏ. Editor tô màu cam box thấp hơn ngưỡng.
6. Phóng to để kéo cạnh box sát mép vật, lệch khoảng 2 px trở xuống. IoU (Intersection over Union) là diện tích phần giao chia cho diện tích phần hợp của hai box. Vật càng nhỏ, lệch vài pixel càng ảnh hưởng đến IoU.

## 3. Trường hợp khó

| Tình huống | Cách xử lý |
|---|---|
| **Bị che một phần** | Còn nhận ra lớp thì gán, box chỉ ôm phần thấy |
| **Bị che gần hết** (chỉ thấy một mảng nóc, một bánh) | Bỏ nếu không chắc đó là vật gì nếu chỉ nhìn ảnh này |
| **Vật bị cột đèn hoặc cây chia đôi** | Một box bao cả hai phần nhìn thấy |
| **Dãy xe đỗ chồng nhau** | Gán từng xe còn phân biệt được và cao ≥ 16 px. Phần xa hòa thành một khối thì bỏ khối đó |
| **Xe đỗ, xe làn ngược chiều, xe trong bãi** | Vẫn gán. Lớp không phụ thuộc xe có chạy hay không |
| **Xe cắt ở mép ảnh** | Gán nếu còn nhận ra lớp. Mảnh nhỏ không rõ thì bỏ |
| **Xe kéo rơ-moóc** | Box chỉ ôm xe kéo. Rơ-moóc không gán, kể cả khi nó to hơn xe |
| **Rơ-moóc che xe kéo** (nhìn từ sau chỉ thấy khung lưới, thùng kéo) | Không gán rơ-moóc. Chỉ gán xe kéo nếu thấy đủ để nhận ra lớp |
| **Xe được chở trên xe khác** | Chỉ gán xe chở (`truck`) |
| **Pickup hay truck?** | Thùng thấp chuẩn của pickup, kể cả có giá → `car`. Thùng chuyên dụng, hộp dụng cụ cao, thùng kín lắp thêm → `truck` |
| **Van** | Có kính dọc thân hoặc kiểu gia đình → `car`. Thân kín chở hàng → `truck`. Chỉ thấy đuôi, không rõ → `car` |
| **Xe buýt, xe shuttle cỡ lớn** | Bỏ. Không đổi thành `truck` |
| **Xe quá xa** | Chỉ xét chiều cao ≥ 16 px. Đạt ngưỡng nhưng chỉ là chấm tối không rõ hình xe → bỏ |
| **Ngược sáng, bóng râm đậm** | Phóng to. Gán nếu thấy rõ hình dạng hoặc cặp đèn hậu đủ để biết là xe |
| **Ảnh phản chiếu trên kính lái** (hình mờ giữa phía dưới ảnh) | Bỏ |
| **Bóng phản chiếu trên capo hoặc cửa kính** | Bỏ |
| **Người sau cột, sau xe** | Gán phần thấy nếu thấy được thân người, không chỉ một bàn chân |
| **Nhóm người đi sát nhau** | Mỗi người một box nếu tách được. Box được phép chồng nhau |
| **Người đứng cạnh xe đạp** | Đứng hoặc dắt → `pedestrian`. Đang ngồi trên yên → bỏ |
| **Người mang đồ, balo, dù** | Box ôm người và đồ mang sát người. Dù che đầu thì không kéo box theo mép dù |
| **Ảnh không có vật nào** | Không vẽ gì, vẫn đánh dấu **Đã duyệt** |
| **Ảnh gần như giống nhau** (xe đứng chờ đèn đỏ) | Gán đầy đủ và **nhất quán** giữa các ảnh |

Với trường hợp ngoài bảng, ghi ID ảnh và quyết định vào mục **Quy ước tôi tự thêm khi gán nhãn** trong [báo cáo](../REPORT.md). Áp dụng cùng cách cho các ảnh tương tự.

## 4. Gán, kiểm và xuất XML

Trong editor, kéo ở vùng trống để tạo box. Dùng **Vẽ box** để vẽ chồng lên box khác. Chọn box rồi dùng mục **Lớp** hoặc kéo góc để chỉnh. Dùng **+** để phóng to và **−** để thu nhỏ.

Với mỗi ảnh, làm theo các bước sau.

1. Bấm **Ẩn box**, nhìn ảnh từ trái sang phải để tìm vật bị sót. Chú ý vùng xa, mép ảnh và bóng râm.
2. Hiện box, kiểm lớp từng box.
3. Phóng to, kiểm bốn cạnh.
4. Xóa box trùng.
5. Đánh dấu **Đã duyệt**. Nếu chỉnh box sau khi duyệt, kiểm lại ảnh và đánh dấu lần nữa.

Kiểm bộ đếm ảnh đã duyệt trước khi bấm **Tải XML**. Bộ test cần đủ 30 ảnh đã duyệt. Một ảnh có thể không có vật nào cần gán nhưng cả bộ test phải có ít nhất một box hợp lệ. Khi chạy lại `batch`, trang gán nhãn giữ dấu **Đã duyệt** của các ảnh đã import. Để tiếp tục phần đã tải XML nhưng chưa import, dùng **Mở XML** trong đúng lô và chọn bản XML mới nhất.

## 5. Khi sửa pre-label (từ vòng 1)

Pre-label là các box do model của bạn gợi ý. Một ảnh được chọn có thể có 0 box gợi ý. Vẫn kiểm cả ảnh, vẽ box cho vật đạt tiêu chí và đánh dấu **Đã duyệt**. Với ảnh đã có box, soát các lỗi sau.

- **Sót vật:** lỗi dễ bỏ qua nhất khi chỉ nhìn các box có sẵn. Luôn ẩn box rà một lượt.
- **Box thừa** trên phản chiếu, biển báo, xe buýt, rơ-moóc.
- **Sai lớp** giữa `car` và `truck`.
- **Box lỏng** hoặc hai box trên một vật.

Giữ các box đúng và sửa các box sai trước khi đánh dấu **Đã duyệt**. Sau khi import, dùng tệp `labels/roundN.edits.json` để báo cáo số box giữ nguyên, chỉnh, đổi lớp, thêm và xóa.
