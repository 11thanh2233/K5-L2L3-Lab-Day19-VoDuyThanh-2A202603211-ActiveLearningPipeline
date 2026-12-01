"""Lệnh chạy trên laptop: tạo lô gán nhãn, nhập nhãn, nhận kết quả Colab, tổng hợp, kiểm bài."""
import argparse
import base64
import json
import random
import sys
import zipfile
from pathlib import Path, PurePosixPath

from core import (BUDGET, CLASSES, HEIGHT, ROOT, ROUNDS, TEST_SIZE, WIDTH, LabError, box_errors,
                  file_sha256, frozen_test, image_path, iou, load_frames, load_labels, read_ids,
                  read_xml, split_names, too_close, write_text, xml_text)

BATCHES = ("test", *ROUNDS)
SLOT = "/*__DAY19_DATA__*/null"


def batch_names(batch):
    if batch == "test":
        return split_names("test")
    path = ROOT / "selections" / f"{batch}.txt"
    if not path.is_file():
        hint = "al.py init" if batch == "round0" else "al.py unpack <ZIP từ Colab>"
        raise LabError(f"Chưa có selections/{batch}.txt. Chạy {hint} trước.")
    names = read_ids(path)
    check_selection(batch, names)
    return sorted(names)


def check_selection(batch, names):
    frames = load_frames()
    bad = [n for n in names if n not in frames or frames[n][2] != "pool"]
    if bad:
        raise LabError(f"{batch}: ảnh không thuộc pool: {', '.join(bad[:5])}")
    seen = []
    for earlier in ROUNDS[:ROUNDS.index(batch)]:
        path = ROOT / "selections" / f"{earlier}.txt"
        if path.is_file():
            seen += read_ids(path)
    for name in names:
        if name in seen or too_close(frames, name, seen):
            raise LabError(f"{batch}: {name} trùng hoặc cách ảnh đã chọn dưới 3 giây trong cùng đoạn ghi.")
        seen.append(name)


def init_round0(n, seed, force):
    path = ROOT / "selections/round0.txt"
    if path.exists() and not force:
        raise LabError("Đã có selections/round0.txt. Sửa trực tiếp, hoặc thêm --force để tạo lại.")
    frames = load_frames()
    groups = {}
    for name in split_names("pool"):
        groups.setdefault(frames[name][0], []).append(name)
    rng = random.Random(seed)
    for names in groups.values():
        rng.shuffle(names)
    picked = []
    while len(picked) < n and any(groups.values()):
        for recording in sorted(groups):
            while groups[recording] and len(picked) < n:
                name = groups[recording].pop()
                if not too_close(frames, name, picked):
                    picked.append(name)
                    break
    write_text(path, "".join(f"{x}\n" for x in sorted(picked)))
    print(f"Đã gợi ý {len(picked)} ảnh, trải đều các đoạn ghi (seed {seed}).")
    print("Xem ảnh trong data/pool/images. Được đổi ảnh trong selections/round0.txt, ghi lý do vào REPORT.md.")


def make_batch(batch):
    names = batch_names(batch)
    pre = ROOT / "prelabels" / f"{batch}.xml"
    saved = ROOT / "labels" / f"{batch}.xml"
    use_prelabels = batch not in ("test", "round0")
    if use_prelabels and not pre.is_file():
        raise LabError(f"Thiếu prelabels/{batch}.xml. Chạy al.py unpack với ZIP của vòng trước.")
    boxes = load_labels(pre) if use_prelabels else {}
    if saved.is_file():
        boxes.update(load_labels(saved))
    payload = [{"name": name, "width": WIDTH, "height": HEIGHT,
                "image": "data:image/jpeg;base64," + base64.b64encode(image_path(name).read_bytes()).decode(),
                "boxes": [dict(zip(("label", "x1", "y1", "x2", "y2"), box[:5])) for box in boxes.get(name, [])]}
               for name in names]
    template = (ROOT / "tools/editor.html").read_text(encoding="utf-8")
    data = json.dumps({"batch": batch, "classes": CLASSES, "frames": payload}).replace("</", "<\\/")
    out = ROOT / "out/label" / f"{batch}.html"
    write_text(out, template.replace(SLOT, data))
    print(f"Mở {out.relative_to(ROOT)} bằng trình duyệt ({len(names)} ảnh).")
    print("Gán xong bấm 'Tải XML', rồi chạy: al.py import", batch, "<đường dẫn XML>")


def import_labels(batch, source, partial):
    names = batch_names(batch)
    if batch == "test" and any((ROOT / "results").glob("*/metrics.json")):
        raise LabError("Đã có kết quả model nên không được sửa test nữa.")
    images = read_xml(source)
    if set(images) - set(names):
        raise LabError("XML có ảnh ngoài lô. Chọn đúng tệp của lô này.")
    done = [n for n in names if n in images and images[n][0]]
    missing = [n for n in names if n not in done]
    if missing and (batch == "test" or not partial):
        extra = "" if batch == "test" else " Hết giờ thì thêm --partial."
        raise LabError(f"Còn {len(missing)} ảnh chưa đánh dấu Đã duyệt, đầu tiên là {missing[0]}.{extra}")
    if not done:
        raise LabError("Chưa có ảnh nào được đánh dấu Đã duyệt.")
    errors = [f"{n}: {e}" for n in done for e in box_errors(images[n][1])]
    if errors:
        raise LabError("Sửa các lỗi sau rồi tải lại XML:\n  " + "\n  ".join(errors))
    labels = {n: images[n][1] for n in done}
    target = ROOT / "labels" / f"{batch}.xml"
    write_text(target, xml_text(labels))
    if batch == "test":
        write_text(ROOT / "labels/test.sha256", file_sha256(target) + "\n")
    counts = {c: sum(b.label == c for bs in labels.values() for b in bs) for c in CLASSES}
    print(f"Đã lưu labels/{batch}.xml: {len(done)} ảnh, " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    if batch == "test":
        print("Test đã chốt. Commit labels/test.xml và labels/test.sha256 NGAY, trước khi train.")
    pre = ROOT / "prelabels" / f"{batch}.xml"
    if batch not in ("test", "round0") and pre.is_file():
        stats = edit_stats(load_labels(pre), labels)
        write_text(ROOT / "labels" / f"{batch}.edits.json", json.dumps(stats, indent=2) + "\n")
        print("So với pre-label: giữ nguyên {kept}, chỉnh {adjusted}, đổi lớp {relabeled}, "
              "thêm {added}, xóa {deleted}.".format(**stats))


def edit_stats(before, after):
    stats = dict.fromkeys(("kept", "adjusted", "relabeled", "added", "deleted"), 0)
    for name, boxes in after.items():
        old = list(before.get(name, []))
        for box in boxes:
            best = max(old, key=lambda o: iou(box, o), default=None)
            if best is None or iou(box, best) < 0.5:
                stats["added"] += 1
                continue
            old.remove(best)
            if box.label != best.label:
                stats["relabeled"] += 1
            elif max(abs(a - b) for a, b in zip(box[1:5], best[1:5])) <= 1:
                stats["kept"] += 1
            else:
                stats["adjusted"] += 1
        stats["deleted"] += len(old)
    return stats


def unpack(source):
    allowed = ("results", "selections", "prelabels")
    with zipfile.ZipFile(source) as archive:
        count = 0
        for item in archive.infolist():
            parts = PurePosixPath(item.filename).parts
            if item.is_dir() or len(parts) < 2 or parts[0] not in allowed or ".." in parts:
                continue
            target = ROOT.joinpath(*parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(item))
            count += 1
    if not count:
        raise LabError("ZIP không có kết quả. Dùng ZIP do notebook tải xuống.")
    print(f"Đã giải nén {count} tệp vào results/, selections/, prelabels/.")


def fmt(value):
    return "–" if value is None else f"{value:.3f}"


def summary():
    rows = []
    for name in ("baseline", *ROUNDS):
        path = ROOT / "results" / name / "metrics.json"
        if path.is_file():
            rows.append((name, json.loads(path.read_text(encoding="utf-8"))))
    if not rows:
        raise LabError("Chưa có kết quả trong results/.")
    lines = ["| Model | Ảnh train | mAP50 | Precision | Recall | F1 | AP50 car | AP50 truck | AP50 pedestrian |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name, m in rows:
        values = [m["map50"], m["precision"], m["recall"], m["f1"], *(m["classes"][c]["ap50"] for c in CLASSES)]
        lines.append(f"| {name} | {m['train_images']} | " + " | ".join(map(fmt, values)) + " |")
    table = "\n".join(lines) + "\n"
    write_text(ROOT / "results/summary.md", table)
    print(table)


def check():
    problems = []
    try:
        truth, digest = frozen_test()
        if len(truth) != TEST_SIZE:
            problems.append(f"Test cần đủ {TEST_SIZE} ảnh.")
    except LabError as error:
        problems.append(str(error))
        digest = None
    if not (ROOT / "results/baseline/metrics.json").is_file():
        problems.append("Thiếu results/baseline/metrics.json.")
    for batch in ROUNDS:
        required = batch != "round3"
        labels = ROOT / "labels" / f"{batch}.xml"
        metrics = ROOT / "results" / batch / "metrics.json"
        if not required and not labels.exists():
            continue
        if not labels.is_file():
            problems.append(f"Thiếu labels/{batch}.xml.")
            continue
        try:
            selected = set(batch_names(batch))
            done = load_labels(labels)
            if set(done) - selected:
                problems.append(f"labels/{batch}.xml có ảnh ngoài danh sách đã chọn.")
            if len(done) < BUDGET[batch]:
                print(f"Lưu ý: {batch} có {len(done)}/{BUDGET[batch]} ảnh. Ghi lý do vào REPORT.md.")
        except LabError as error:
            problems.append(str(error))
        if not metrics.is_file():
            problems.append(f"Thiếu results/{batch}/metrics.json.")
    for path in (ROOT / "results").glob("*/metrics.json"):
        if digest and json.loads(path.read_text(encoding="utf-8")).get("test_sha256") != digest:
            problems.append(f"{path.parent.name} được đo trên bản test khác.")
    report = ROOT / "REPORT.md"
    if not report.is_file() or "…" in report.read_text(encoding="utf-8"):
        problems.append("REPORT.md còn dấu … chưa điền.")
    if not (ROOT / "results/summary.md").is_file():
        problems.append("Thiếu results/summary.md. Chạy al.py summary.")
    if not (ROOT / "models/final.pt").is_file():
        problems.append("Thiếu models/final.pt (chép model.pt của vòng cuối).")
    if problems:
        raise LabError("Còn thiếu hoặc sai:\n  - " + "\n  - ".join(problems))
    print("Đạt. Commit, push, rồi nộp URL repo public lên LMS.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="Gợi ý ảnh cho vòng 0")
    init.add_argument("--n", type=int, default=BUDGET["round0"])
    init.add_argument("--seed", type=int, required=True, help="Số bất kỳ do bạn chọn")
    init.add_argument("--force", action="store_true")
    sub.add_parser("batch", help="Tạo trang gán nhãn").add_argument("name", choices=BATCHES)
    load = sub.add_parser("import", help="Nhập XML đã gán")
    load.add_argument("name", choices=BATCHES)
    load.add_argument("xml", type=Path)
    load.add_argument("--partial", action="store_true")
    sub.add_parser("unpack", help="Nhận ZIP kết quả từ Colab").add_argument("zip", type=Path)
    sub.add_parser("summary", help="Bảng so sánh các vòng")
    sub.add_parser("check", help="Kiểm trước khi nộp")
    args = parser.parse_args()
    try:
        if args.command == "init":
            init_round0(args.n, args.seed, args.force)
        elif args.command == "batch":
            make_batch(args.name)
        elif args.command == "import":
            import_labels(args.name, args.xml.expanduser(), args.partial)
        elif args.command == "unpack":
            unpack(args.zip.expanduser())
        elif args.command == "summary":
            summary()
        else:
            check()
    except LabError as error:
        sys.exit(f"Lỗi. {error}")
    except (FileNotFoundError, zipfile.BadZipFile) as error:
        sys.exit(f"Lỗi. Không đọc được tệp: {error}")


if __name__ == "__main__":
    main()
