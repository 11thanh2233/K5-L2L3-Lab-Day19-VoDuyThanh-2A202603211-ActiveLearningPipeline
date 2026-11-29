# Hướng dẫn thực hành Day 19

Chạy lệnh tại thư mục có `scripts`, `data` và `submission`. Chọn cột theo hệ điều hành. Chạy các lệnh trong từng khối theo thứ tự. Khi có nhiều cách làm, chọn một khối. Phần trong dấu nháy là đường dẫn hoặc giá trị cần giữ nguyên, trừ chỗ được ghi rõ là cần thay.

## 1. Chuẩn bị và vào thư mục bài

Lấy bộ cài từ trang chính thức của Python hoặc Git trước giờ học. Cài Python 3.12 nếu chưa có. Cài Git nếu muốn clone. Bản ZIP của lớp chỉ cần Python và trình duyệt. Mở lại PowerShell hoặc Terminal sau khi cài.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 --version` | `python3 --version` |
| `python --version` nếu thiếu `py` | `python3.12 --version` nếu `python3` trỏ tới phiên bản khác |
| `git --version` nếu clone | `git --version` nếu clone |

Các lệnh tiếp theo dùng `py -3.12` trên Windows và `python3` trên macOS. Nếu lệnh khác trong bảng báo đúng Python 3.12, dùng lệnh đó thay ở mọi bước. Với Python 3.11, dùng `py -3.11` hoặc lệnh đã kiểm tra báo 3.11. 

**Clone.** URL repo lớp: https://github.com/VinUni-AI20k/K5-L2L3-Lab-Day19-ActiveLearning-Pipeline.git. Các lệnh dưới đây lưu thư mục `day19` vào Downloads.

| Windows PowerShell | macOS Terminal |
|---|---|
| `cd "$HOME/Downloads"` | `cd "$HOME/Downloads"` |
| `git clone "https://github.com/VinUni-AI20k/K5-L2L3-Lab-Day19-ActiveLearning-Pipeline.git" day19` | `git clone "https://github.com/VinUni-AI20k/K5-L2L3-Lab-Day19-ActiveLearning-Pipeline.git" day19` |
| `cd day19` | `cd day19` |
| `Get-ChildItem` | `ls` |

**Bản ZIP.** Nếu clone gặp lỗi, lấy ZIP lớp từ LMS hoặc USB của TA. Giải nén bằng Explorer hoặc Finder. Tìm thư mục trực tiếp chứa `scripts` và `data`. Đổi tên thư mục đó thành `day19` và đặt vào Downloads nếu muốn dùng lệnh bên dưới. Nếu thư mục mang tên khác, thay cả đường dẫn bằng vị trí thực tế.

Cũng có thể giải nén bằng lệnh dưới đây. Đặt ZIP vào Downloads và thay `day19-kit.zip` bằng tên tệp đã tải. Sau khi giải nén, chuyển thư mục trực tiếp chứa `scripts` và `data` thành `Downloads/day19` hoặc dùng đường dẫn thực tế ở bước mở lại terminal.

| Windows PowerShell | macOS Terminal |
|---|---|
| `Expand-Archive -LiteralPath "$HOME/Downloads/day19-kit.zip" -DestinationPath "$HOME/Downloads/day19-kit"` | `unzip "$HOME/Downloads/day19-kit.zip" -d "$HOME/Downloads/day19-kit"` |

**Mở lại terminal.** Mở cửa sổ mới và chạy hai lệnh ở cột tương ứng. Nếu kit nằm ở chỗ khác, thay cả đường dẫn trong dấu nháy. Nếu thấy thư mục bao ngoài, mở tiếp thư mục bên trong đến khi thấy `scripts`, `data` và `submission`. Dùng lại lệnh Python đã kiểm tra phiên bản ở đầu mục này.

| Windows PowerShell | macOS Terminal |
|---|---|
| `cd "$HOME/Downloads/day19"` | `cd "$HOME/Downloads/day19"` |
| `Get-ChildItem` | `ls` |

**Commit tự chọn trong bản clone.** Bỏ qua mục này nếu mở kit bằng ZIP. Bài nộp qua LMS dùng ZIP do script tạo. Đặt bí danh và địa chỉ noreply theo hướng dẫn lớp. Thay hai giá trị mẫu trước khi chạy. Cấu hình áp dụng trong repo hiện tại. Kiểm tra kết quả `git var`. Không ghi tên thật, email cá nhân hay mã sinh viên vào bài nộp.

| Windows PowerShell | macOS Terminal |
|---|---|
| `git config --local user.name "BI_DANH_LOP"` | `git config --local user.name "BI_DANH_LOP"` |
| `git config --local user.email "DIA_CHI_NOREPLY"` | `git config --local user.email "DIA_CHI_NOREPLY"` |
| `git var GIT_AUTHOR_IDENT` | `git var GIT_AUTHOR_IDENT` |

Sau khi điền TODO và chạy split, có thể lưu thay đổi đó bằng các lệnh sau. Dùng cùng lệnh trong PowerShell và Terminal. Xem `git status --short` để kiểm tra tệp sẽ được commit.

```sh
git add scripts/student_split.py
git status --short
```

Khi đã kiểm tra phạm vi thay đổi, tạo commit.

```sh
git commit -m "Hoàn thành phần chia ảnh Day 19"
```

## 2. Chia ảnh theo recording

Mở `scripts/student_split.py` trong trình soạn thảo. Đọc ví dụ, điền TODO trong hàm `assign_roles` và lưu tệp dưới dạng UTF-8. Dùng thuộc tính `.recording` của mỗi ảnh để tra vai trò trong `recordings`. Các ảnh cùng đoạn ghi hình có cùng vai trò. Các đoạn ngoài các nhóm đã cho thuộc pool.

Chạy lệnh dưới đây để tạo danh sách chia ảnh. Nếu báo lỗi trong `scripts/student_split.py`, mở dòng được báo, sửa rồi chạy lại lệnh.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/split.py` | `python3 scripts/split.py` |

Xem `out/split/summary.json` hoặc kết quả trong terminal. Chép số cặp bị chia cắt ở cả hai cách vào `submission/REPORT.md`. Giải thích bằng một câu vì sao hai frame gần nhau ở hai phía train/test có thể gây leakage. Dùng kết quả của lần chạy.

### Thuật ngữ

| Từ | Nghĩa trong bài |
|---|---|
| Recording | Một đoạn ghi hình liên tục có nhiều frame |
| Leakage | Thông tin từ test lọt vào quá trình train. Ví dụ hai frame gần như giống nhau nằm ở hai tập |
| IoU | Diện tích giao của hai box chia cho diện tích hợp |
| SHA-256 | Mã băm của tệp. Dùng để kiểm tra nội dung test có giữ nguyên hay không |
| Seed validation | Phần seed dùng để theo dõi model khi train. Tách riêng theo recording |

## 3. Gán và chốt test trước

Tạo lô. Chạy lệnh mở editor nếu dùng HTML.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py batch test` | `python3 scripts/lab.py batch test` |
| `Start-Process "out/batches/test/test.html"` | `open "out/batches/test/test.html"` |

### Duyệt trong HTML

Có thể bấm đúp tệp `out/batches/test/test.html`. Duyệt từ ảnh đầu đến ảnh cuối. Bấm **Ẩn box** để rà vật chưa có nhãn. Hiện lại box, rồi kiểm theo [guideline](docs/GUIDELINE.md). Nếu giữ nguyên pre-label sai trong test chốt, điểm M0 có thể cao giả tạo và che mất cải thiện.

- Bấm box để chọn. Kéo box để di chuyển hoặc kéo góc để siết biên. Chọn lại **Lớp** khi sai.
- Kéo vùng trống để vẽ box. Dùng **Vẽ box** nếu cần vẽ đè. Dùng **Xóa box** và **Hoàn tác** khi cần.
- Đánh dấu **Đã duyệt**, rồi bấm **Sau**. Giữ cả ảnh đã xem và có 0 box.
- Bấm **Tải XML**. Chép XML từ Downloads vào `out` và đổi tên thành `test-edit.xml`. Dùng tệp mới nhất nếu trình duyệt thêm hậu tố vào tên.
- Khi mở lại, bấm **Mở XML** và chọn XML tải từ editor có đủ ảnh của lô. XML tải từ editor giữ cả nhãn và dấu đã duyệt. Tệp do QC tạo chỉ chứa phần đầu đã duyệt. Tệp đó dùng để chấm hoặc tạo pack nếu lô đủ điều kiện train.

Các lô sau thao tác giống vậy. Lưu XML trong `out` theo tên `seed-edit.xml`, `r1-edit.xml`, `r2-edit.xml` hoặc `r3-edit.xml`.

Nếu dùng lệnh để chép bản test đã tải, kiểm tra tên tệp thực tế trong Downloads rồi chạy dòng tương ứng.

| Windows PowerShell | macOS Terminal |
|---|---|
| `Copy-Item -LiteralPath "$HOME/Downloads/test.xml" -Destination "out/test-edit.xml"` | `cp "$HOME/Downloads/test.xml" "out/test-edit.xml"` |

### Dùng CVAT local nếu đã sẵn sàng

Đến phút 55, chuyển sang HTML nếu CVAT chưa chạy. Mỗi lô dùng một task ảnh riêng. Trong **Create a new task**, nhập labels từ `cvat/labels.json` qua chế độ **Raw**. Chọn JPEG trong `out/batches/<lô>/images`. Tạo task rồi dùng **Upload annotations**, chọn **CVAT 1.1** và tệp `prelabels.xml` cùng lô.

Mở job và duyệt theo ID tăng dần. Tạo **Rectangle** cho vật bị bỏ sót. Chỉnh lớp và tọa độ, xóa box thừa và lưu bằng **Save**. Xuất từ **Export task dataset** ở định dạng **CVAT for images 1.1**. Tắt **Save images**, lấy ZIP trong **Requests**, rồi chép vào `out`. Giữ ZIP nguyên vẹn với một tệp `annotations.xml`. Đặt tên `test-cvat.zip` trong `out` cho lô test.

### Chạy QC, xem lại ảnh mẫu và ghi quyết định

**Nếu dùng editor HTML**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py qc test out/test-edit.xml --fill-batches` | `python3 scripts/lab.py qc test out/test-edit.xml --fill-batches` |

QC lấy số dấu **Đã duyệt** liên tiếp từ đầu lô theo ID. Nếu bỏ qua một frame rồi đánh dấu frame sau, QC chỉ tính phần đầu liên tiếp. Quay lại ID mà QC báo để duyệt tiếp. Nếu chưa duyệt frame nào, QC sẽ báo frame đầu cần duyệt. Có thể thêm `--reviewed N` để giữ ít frame hơn số dấu liên tiếp.

**Nếu dùng CVAT**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py qc test out/test-cvat.zip --reviewed 20 --fill-batches` | `python3 scripts/lab.py qc test out/test-cvat.zip --reviewed 20 --fill-batches` |

Thay `20` bằng số frame đã duyệt liên tiếp từ đầu lô. Luôn ghi `--reviewed N` với XML hoặc ZIP CVAT, kể cả khi đã duyệt đủ. Với các lô sau, thay đường dẫn XML bằng đường dẫn ZIP CVAT của lô và thêm `--reviewed N`.

1. Đóng `BATCHES.csv` trong Excel trước khi chạy `--fill-batches`. Tùy chọn này cập nhật các ô số liệu và nguồn. Quyết định, ID ví dụ và lý do vẫn do người làm ghi.
2. Sửa mọi frame bị gắn cờ. Dùng các ID ở dòng `Xem lại các frame` để rà mẫu. Nếu có lỗi, xuất XML mới và chạy lại QC. Cả hai tầng QC cần đạt trước khi ghi Release. Ghi lỗi đã gặp trong lý do. [Hai tầng QC](docs/GUIDELINE.md#qc-hai-tầng)
3. Ghi quyết định, lý do và ID ví dụ trong `submission/BATCHES.csv`. Ghi số test đã duyệt và một ví dụ QC trong báo cáo.
4. QC đạt lưu `out/frozen/test.xml` và `test.sha256`. Nếu cần chốt lại ít ảnh hơn, thêm `--allow-shrink` trước khi tạo pack, chọn ảnh hoặc đánh giá. Sau các bước đó, giữ nguyên bản test đã chốt cho mọi model. Nếu báo sai SHA-256, khôi phục hai tệp của bản chốt ban đầu. Chờ đến bước đánh giá để xem dự đoán test.

## 4. Sửa seed và chuẩn bị M0

Tạo lô. Chạy lệnh mở editor nếu dùng HTML.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py batch seed` | `python3 scripts/lab.py batch seed` |
| `Start-Process "out/batches/seed/seed.html"` | `open "out/batches/seed/seed.html"` |

Duyệt 18 ảnh seed. Tải XML và lưu thành `out/seed-edit.xml`.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py qc seed out/seed-edit.xml --fill-batches` | `python3 scripts/lab.py qc seed out/seed-edit.xml --fill-batches` |

Rà ảnh mẫu và ghi quyết định QC. Split chuẩn có 12 ảnh seed train và 6 ảnh seed validation. Ghi số ảnh đủ điều kiện train và validation từ phần seed đã qua QC và có quyết định Release.

Nếu dùng Colab, seed cần Release và có ảnh đã duyệt ở cả hai tập. Nếu chưa đủ điều kiện, tiếp tục bằng replay ở mục 5.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py pack --model M0` | `python3 scripts/lab.py pack --model M0` |

### Colab có GPU

| Mốc | ZIP tải lên | ZIP model tải xuống và đặt vào `out` |
|---|---|---|
| Trước R1 | `out/pack_M0.zip` | `M0.zip` |
| Trước R2 | `out/pack_M1.zip` | `M1.zip` |
| Sau R2 | `out/pack_M2.zip` | `M2.zip` |

Trong Colab, chọn **File → Upload notebook** và mở `notebooks/Day19_AL_Colab.ipynb`. Chọn **Runtime → Change runtime type**, chọn GPU có sẵn. Chạy từng cell theo thứ tự và theo hướng dẫn trong notebook. Tải đúng pack từ bảng khi ô upload mở hộp chọn tệp. Nếu lớp dùng 12 frame mỗi vòng, đặt `R1_BUDGET` và `R2_BUDGET` bằng 12. Chép ZIP tải về vào `out/`. Laptop chạy bước chọn để giữ khoảng cách với các vòng trước. ZIP train có ảnh để inference và nhãn train/validation đã Release. Giữ nhãn test riêng đến bước cuối. Có thể đánh giá trên laptop hoặc tải `out/frozen/test.xml` lên ô **Evaluate** của Colab khi cả ba ZIP model đã có trong cùng runtime. Nếu dùng ô đó, lưu `evaluation.csv`, `errors.csv` và `errors.html` tải về vào `out/`.

Nếu đợi GPU quá 8 phút hoặc lần chạy đầu gặp lỗi, chuyển ngay sang replay. Khi chuyển một vòng, giữ nguyên `picked.txt` của các vòng đã làm.

## 5. Chọn và sửa R1, R2

Script ưu tiên frame có điểm `1 − max(conf)` cao hơn. Confidence đủ ngưỡng từ 0,25. Các frame hòa điểm xếp theo ID. Xét tối đa hai frame không có detection đủ ngưỡng ở lượt đầu, theo ID. Dùng frame có detection để điền các chỗ còn lại. Nếu vẫn thiếu, xét tiếp frame không có detection theo ID và giữ khoảng cách 3 giây. Rà ảnh thiếu thông tin trước khi duyệt lô.

Ví dụ minh họa với recording giả. Nếu đã chọn ảnh ở 10,0 giây, ảnh cùng recording ở 12,8 giây bị loại. Ảnh ở 13,0 giây đủ khoảng cách. Ảnh ở recording khác được xét riêng. Quy tắc này cũng áp dụng với ảnh đã chọn ở vòng trước.

### R1 dùng M0

Mặc định chọn 16 ảnh. Nếu TA thông báo ngân sách 12, thêm `--n 12` ở cả hai vòng. Giữ ngân sách khi chọn bù.

**Pick bằng replay**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/pick.py --round r1` | `python3 scripts/pick.py --round r1` |

**Pick bằng Colab**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/pick.py out/M0.zip --round r1` | `python3 scripts/pick.py out/M0.zip --round r1` |

Xem `out/rounds/r1/picked.txt`, `scores.csv` và `rejects.csv`. Trong `rejects.csv`, `gap_previous` và `gap_current` chỉ ảnh quá gần ảnh trong cột `near_frame`. Nếu cần bỏ ảnh mất thông tin, tạo `out/exclude_r1.csv` với hàng đầu `frame,reason` và mỗi ảnh một dòng. Chạy lại lệnh pick đã dùng và thêm `--exclude out/exclude_r1.csv` trước QC. Ghi lý do loại trong báo cáo nếu có.

Tạo lô. Chạy lệnh mở editor nếu dùng HTML.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py batch r1` | `python3 scripts/lab.py batch r1` |
| `Start-Process "out/batches/r1/r1.html"` | `open "out/batches/r1/r1.html"` |

Duyệt, tải XML và lưu thành `out/r1-edit.xml`. Nếu thiếu thời gian, đánh dấu phần đầu theo ID. Giữ danh sách đã chọn của cả lô.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py qc r1 out/r1-edit.xml --fill-batches` | `python3 scripts/lab.py qc r1 out/r1-edit.xml --fill-batches` |

Rà ảnh mẫu, ghi quyết định và lý do. Ghi số ảnh đã duyệt và số đủ điều kiện train. Nếu dùng Colab cho M1, tạo pack sau khi ghi quyết định.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py pack --model M1` | `python3 scripts/lab.py pack --model M1` |

### R2 dùng M1

Dùng cùng ngân sách với R1.

**Pick bằng replay**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/pick.py --round r2` | `python3 scripts/pick.py --round r2` |

**Pick bằng Colab**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/pick.py out/M1.zip --round r2` | `python3 scripts/pick.py out/M1.zip --round r2` |

Xem các tệp trong `out/rounds/r2/`. Nếu cần chọn bù, thêm `--exclude out/exclude_r2.csv` vào lệnh pick tương ứng trước QC. Dùng cùng định dạng CSV như R1.

Tạo lô. Chạy lệnh mở editor nếu dùng HTML.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py batch r2` | `python3 scripts/lab.py batch r2` |
| `Start-Process "out/batches/r2/r2.html"` | `open "out/batches/r2/r2.html"` |

Duyệt, tải XML và lưu thành `out/r2-edit.xml`.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py qc r2 out/r2-edit.xml --fill-batches` | `python3 scripts/lab.py qc r2 out/r2-edit.xml --fill-batches` |

Rà ảnh mẫu. Ghi nguồn, quyết định và số ảnh đủ điều kiện train. Nếu dùng Colab cho M2, tạo pack sau khi ghi quyết định. Pack dùng seed và phần R1/R2 đã qua QC và được Release.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py pack --model M2` | `python3 scripts/lab.py pack --model M2` |

### R3 tự chọn

R3 cần `out/M2.zip` có dự đoán pool. Đặt `M2_SCORE_POOL = True` ở ô M2 trong Colab trước khi chạy. M2 trong cache replay của lớp chỉ có dự đoán test.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/pick.py out/M2.zip --round r3` | `python3 scripts/pick.py out/M2.zip --round r3` |
| `py -3.12 scripts/lab.py batch r3` | `python3 scripts/lab.py batch r3` |
| `Start-Process "out/batches/r3/r3.html"` | `open "out/batches/r3/r3.html"` |

Duyệt, tải XML và lưu thành `out/r3-edit.xml`.

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py qc r3 out/r3-edit.xml --fill-batches` | `python3 scripts/lab.py qc r3 out/r3-edit.xml --fill-batches` |

Rà ảnh mẫu và ghi quyết định nếu hoàn thành R3.

## 6. Đánh giá và nộp

**Cả ba model dùng replay**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py evaluate` | `python3 scripts/lab.py evaluate` |

**Cả ba model dùng Colab**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py evaluate --m0 out/M0.zip --m1 out/M1.zip --m2 out/M2.zip` | `python3 scripts/lab.py evaluate --m0 out/M0.zip --m1 out/M1.zip --m2 out/M2.zip` |

**Trộn nguồn, ví dụ chỉ M1 dùng Colab**

| Windows PowerShell | macOS Terminal |
|---|---|
| `py -3.12 scripts/lab.py evaluate --m1 out/M1.zip` | `python3 scripts/lab.py evaluate --m1 out/M1.zip` |

Chỉ thêm cờ `--m0`, `--m1`, `--m2` cho ZIP Colab đã dùng. Các mốc còn lại lấy từ replay. Dùng cùng nguồn model đã dùng khi chọn lô. Model replay đã được train từ trước bằng nhãn draft và các lô tham chiếu. Với replay, ghi số ảnh đủ điều kiện train từ lô đã sửa. Ghi nguồn từng model và diễn giải từng kết quả theo nguồn.

Mở `out/evaluation.csv`. Đọc các dòng cùng lớp. Script ghép từng box dự đoán với tối đa một box cùng lớp ở IoU từ 0,50, theo confidence giảm dần và ngưỡng 0,25. TP là số box ghép đúng, FP là số dự đoán dư, FN là số box nhãn bị bỏ sót.

Ví dụ số minh họa. Nếu nhãn có 10 vật và model tìm đúng 8, recall là 0,80 và miss rate là 0,20. Nếu có thêm 2 dự đoán dư, precision là 0,80. `N/A` nghĩa là mẫu số bằng 0. Mở `out/errors.html` bằng trình duyệt, kể cả khi offline. Tìm ID trong `fp_examples` hoặc `fn_examples` bằng Ctrl+F hoặc ⌘F. Xem đúng model. Box nhãn test có nét liền xanh lá, FP có nét đứt đỏ, FN có nét chấm xanh dương. Dùng `out/errors.csv` để xem tọa độ từng box lỗi. Ghi ID, model và lỗi quan sát được. Nếu không có ID lỗi, ghi tình huống quan sát ở một ID đã duyệt và ghi rõ lượt đo không báo FP/FN.

Điền báo cáo tối đa một trang và làm theo [hướng dẫn nộp ZIP](SUBMISSION.md).
