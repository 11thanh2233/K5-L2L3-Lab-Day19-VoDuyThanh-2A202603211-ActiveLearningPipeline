# Nộp bài

Nộp **URL repo GitHub public** trên LMS, dạng `https://github.com/<tài khoản>/<repo>`.

## Repo cần có

| Đường dẫn | Nội dung |
|---|---|
| `labels/test.xml`, `labels/test.sha256` | Bộ test bạn tự gán |
| `data/test/images/` | Ảnh test |
| `selections/round0.txt` … `round2.txt` | Ảnh bạn chọn (vòng 0) và model chọn (vòng 1, 2) |
| `labels/round0.xml` … `round2.xml` | Nhãn train của bạn |
| `data/pool/images/` | Kho ảnh |
| `results/baseline/`, `results/round*/` | `metrics.json`, dự đoán, ảnh minh họa, điểm bất định |
| `results/summary.md` | Bảng so sánh |
| `models/final.pt` | Model cuối |
| `REPORT.md` | Báo cáo |
| `data/ATTRIBUTION.md`, `data/LICENSE-UDACITY.txt` | Nguồn và giấy phép ảnh |

## Trước khi nộp

- `python3 tools/al.py check` báo Đạt.
- `git status` sạch và đã push.
- Mở URL ở cửa sổ ẩn danh thấy được repo.
- Không đổi repo sau hạn nộp. TA đối chiếu theo thời gian commit.
