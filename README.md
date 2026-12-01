# Day 19 · Active learning: tự xây model phát hiện xe và người

**240 phút · 100 điểm · nộp URL repo GitHub public trên LMS**

Bạn làm trọn vai người huấn luyện model: tự gán bộ test, chọn dữ liệu, gán nhãn, train YOLO26, đo, rồi để model chỉ ra ảnh nào nên gán tiếp.

```
gán TEST (chốt) → chọn 20 ảnh → gán → train → đo
                                      ↑         ↓
                             gán thêm 15 ← chọn ảnh bất định   (2 vòng, vòng 3 tự chọn)
```

Sau cùng bạn có: một model, một tập dữ liệu đã gán, một bộ test và báo cáo so sánh từng phase.

## Cần có

- Python 3.10 trở lên và trình duyệt trên laptop. Phần laptop không cần cài thêm thư viện.
- Tài khoản GitHub và Google Colab (GPU T4).

Trên Windows thay `python3` bằng `py`. Giữ nguyên `~/Downloads/...` trong các lệnh `al.py`; nếu trình duyệt lưu tệp ở chỗ khác thì thay bằng đường dẫn thật.

## Bước 0 · Tạo repo của bạn (20 phút)

1. Tạo repo **public** rỗng trên GitHub.
2. Lấy kit: mở [repo lớp](https://github.com/VinUni-AI20k/K5-L2L3-Lab-Day19-ActiveLearning-Pipeline), chọn **Code → Download ZIP**, giải nén và mở terminal trong thư mục vừa giải nén.
3. Đẩy kit lên repo của bạn (thay URL):

```bash
git init -b main
```

Đặt bí danh và email noreply **trước commit đầu tiên**, để email cá nhân không xuất hiện trên repo public. Email noreply của bạn nằm ở GitHub → **Settings → Emails**. Thay hai giá trị mẫu:

```bash
git config user.name "BI_DANH"
git config user.email "ID+TEN_TAI_KHOAN@users.noreply.github.com"
git var GIT_AUTHOR_IDENT
```

Dòng cuối phải hiện đúng bí danh và email noreply.

```bash
git add -A
git commit -m "Kit Day 19"
```

```bash
git remote add origin https://github.com/TEN_TAI_KHOAN/TEN_REPO.git
git push -u origin main
```

4. Đọc [guideline gán nhãn](docs/GUIDELINE.md).

Repo public ai cũng xem được. Dùng bí danh và email noreply cho commit; không đưa mã sinh viên, token hay thông tin cá nhân vào repo.

## Bước 1 · Gán bộ test và chốt (45 phút)

30 ảnh trong `data/test/images`. Gán **từ ảnh trống**, không có gợi ý của model.

```bash
python3 tools/al.py batch test
```

Mở `out/label/test.html`, gán từng ảnh, đánh dấu **Đã duyệt**, bấm **Tải XML**.

```bash
python3 tools/al.py import test ~/Downloads/test.xml
```

```bash
git add labels/test.xml labels/test.sha256
git commit -m "Chot bo test"
git push
```

Commit này phải có **trước** mọi kết quả model. Sau khi đã có kết quả thì không sửa test nữa.

## Bước 2 · Chọn và gán vòng 0 (30 phút)

Chọn 20 ảnh đầu tiên từ pool. Lệnh dưới gợi ý danh sách trải đều các đoạn ghi; thay `42` bằng số bạn thích.

```bash
python3 tools/al.py init --seed 42
```

Xem ảnh trong `data/pool/images`. Bạn được đổi ảnh trong `selections/round0.txt` (ví dụ để có thêm `truck`, người đi bộ, ngược sáng). Ghi cách chọn vào báo cáo.

```bash
python3 tools/al.py batch round0
```

Gán trong `out/label/round0.html`, tải XML, rồi:

```bash
python3 tools/al.py import round0 ~/Downloads/round0.xml
```

```bash
git add selections labels
git commit -m "Nhan vong 0"
git push
```

## Bước 3 · Train trên Colab (10 phút)

1. Vào Colab → **File → Upload notebook** → `notebooks/Day19_ActiveLearning.ipynb`.
2. Chọn GPU. Điền `REPO_URL`, đặt `ROUND = "round0"`.
3. Chạy hết các ô. Tải về `round0_results.zip`.

```bash
python3 tools/al.py unpack ~/Downloads/round0_results.zip
```

Notebook đã làm bốn việc: đo baseline (YOLO26 COCO chưa train), train, đo trên test của bạn, chấm điểm bất định trên pool và chọn 15 ảnh cho vòng sau kèm pre-label.

## Bước 4 · Vòng lặp active learning (2 × 35 phút)

Làm với `round1`, rồi `round2`:

```bash
python3 tools/al.py batch round1
```

Sửa pre-label trong `out/label/round1.html` ([mục 5 guideline](docs/GUIDELINE.md)), tải XML.

```bash
python3 tools/al.py import round1 ~/Downloads/round1.xml
```

```bash
git add labels selections prelabels results
git commit -m "Vong 1"
git push
```

Trên Colab đặt `ROUND = "round1"`, chạy lại, tải ZIP và `unpack`.

Vòng 3 không bắt buộc: lặp lại với `round3` nếu còn giờ. Danh sách vòng 3 có thể ít hơn 15 ảnh vì pool đã cạn ảnh đủ khác nhau.

Cấu hình train giữ nguyên giữa các vòng: 50 epoch, ảnh 640, `freeze=23` (chỉ train đầu phát hiện, vì vài chục ảnh chưa đủ để train sâu hơn). Bạn được thử cấu hình khác để học thêm, nhưng đừng chọn cấu hình theo điểm test rồi coi đó là kết quả khách quan.

### Ảnh được chọn thế nào

- Mỗi box có độ bất định `1 − |2c − 1|`, cao nhất khi confidence `c = 0,5`.
- Điểm ảnh là trung bình 3 box bất định nhất. Ảnh không có box nào nhận 0,5, tối đa 2 ảnh loại này mỗi vòng.
- Bỏ ảnh cách ảnh đã dùng dưới 3 giây trong cùng đoạn ghi, và ảnh gần như trùng hình.

Mã nằm ở `uncertainty` và `select_uncertain` trong [tools/core.py](tools/core.py). Bảng điểm mỗi vòng ở `results/<vòng>/scores.csv`.

## Bước 5 · Báo cáo và nộp (30 phút)

```bash
python3 tools/al.py summary
```

1. Chép model vòng cuối thành `models/final.pt` (đổi `round2` nếu vòng cuối của bạn khác).

```bash
cp results/round2/model.pt models/final.pt
```

2. Điền [REPORT.md](REPORT.md).
3. Kiểm và push.

```bash
python3 tools/al.py check
```

```bash
git add -A
git commit -m "Nop bai Day 19"
git push
```

4. Mở repo ở cửa sổ ẩn danh để chắc chắn là public, rồi nộp URL trên LMS. Xem [SUBMISSION.md](SUBMISSION.md) và [RUBRIC.md](RUBRIC.md).

## Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Colab báo thiếu `labels/...` | Chưa push. Push rồi chạy lại ô 1 |
| `test.xml đã bị sửa sau khi chốt` | `git checkout labels/test.xml` |
| Hết lượt GPU Colab | Đổi tài khoản hoặc dùng GPU lớp cung cấp. Chạy `python tools/train.py <vòng>` ở bất kỳ máy có `ultralytics` |
| Không kịp gán hết vòng | `import <vòng> <xml> --partial`, ghi số ảnh vào báo cáo |
| Chỉ số vòng sau thấp hơn vòng trước | Bình thường với dữ liệu ít. Phân tích trong báo cáo, không sửa test |
